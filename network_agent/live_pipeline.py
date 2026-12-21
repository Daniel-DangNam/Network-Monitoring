import os
import time
import shutil
import subprocess
import pandas as pd
import numpy as np
import json 
import logging
import threading
import queue
import requests
import signal
import sys
import socket
import ipaddress
from datetime import datetime
from collections import Counter, defaultdict
from scapy.utils import PcapReader

logging.getLogger("scapy.runtime").setLevel(logging.ERROR)
from scapy.all import sniff, wrpcap, DNSQR, DNSRR, IP, conf
try:
    from scapy.layers.tls.all import TLS_Ext_ServerName
except Exception:
    TLS_Ext_ServerName = None 

# BỔ SUNG IMPORT HÀM DUNG HỢP & DEEP-ONLINE ML TỪ AI_CORE
from ai_core import (
    load_ai_model,
    features_to_tensor,
    extract_deep_embedding,
    parallel_fusion_predict,
    get_online_classifier,
)
from cicflowmeter.sniffer import create_sniffer

ONLINE_STATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "online_learner_state.pkl")

pcap_queue = queue.Queue()
is_running = True
print_lock = threading.Lock() 

# DUY TRÌ TRẠNG THÁI TÊN MIỀN RIÊNG BIỆT THEO TỪNG CLIENT IP
last_domain_by_client: dict[str, str] = {}

## ========================================================
# TẠO FOLDER LƯU TRỮ DỮ LIỆU ĐÁNH GIÁ (DATASETS)
# ========================================================
BASE_AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_AGENT_DIR, "data", "csv")
if not os.path.exists(DATASET_DIR):
    os.makedirs(DATASET_DIR)
    
current_session_time = datetime.now().strftime("%Y%m%d_%H%M%S")
CSV_OUT_PATH = os.path.join(DATASET_DIR, f"network_test_dataset_{current_session_time}.csv")

KAGGLE_COLUMNS = [
    'dst_port', 'protocol', 'flow_duration', 'tot_fwd_pkts', 'tot_bwd_pkts', 'totlen_fwd_pkts', 'totlen_bwd_pkts', 
    'fwd_pkt_len_max', 'fwd_pkt_len_min', 'fwd_pkt_len_mean', 'fwd_pkt_len_std', 
    'bwd_pkt_len_max', 'bwd_pkt_len_min', 'bwd_pkt_len_mean', 'bwd_pkt_len_std', 
    'flow_byts_s', 'flow_pkts_s', 'flow_iat_mean', 'flow_iat_std', 'flow_iat_max', 'flow_iat_min', 
    'fwd_iat_tot', 'fwd_iat_mean', 'fwd_iat_std', 'fwd_iat_max', 'fwd_iat_min', 
    'bwd_iat_tot', 'bwd_iat_mean', 'bwd_iat_std', 'bwd_iat_max', 'bwd_iat_min', 
    'fwd_psh_flags', 'bwd_psh_flags', 'fwd_urg_flags', 'bwd_urg_flags', 
    'fwd_header_len', 'bwd_header_len', 'fwd_pkts_s', 'bwd_pkts_s', 
    'pkt_len_min', 'pkt_len_max', 'pkt_len_mean', 'pkt_len_std', 'pkt_len_var', 
    'fin_flag_cnt', 'syn_flag_cnt', 'rst_flag_cnt', 'psh_flag_cnt', 'ack_flag_cnt', 
    'urg_flag_cnt', 'cwr_flag_count', 'ece_flag_cnt', 'down_up_ratio', 'pkt_size_avg', 
    'fwd_seg_size_avg', 'bwd_seg_size_avg', 'fwd_header_len', 
    'fwd_byts_b_avg', 'fwd_pkts_b_avg', 'fwd_blk_rate_avg', 
    'bwd_byts_b_avg', 'bwd_pkts_b_avg', 'bwd_blk_rate_avg', 
    'subflow_fwd_pkts', 'subflow_fwd_byts', 'subflow_bwd_pkts', 'subflow_bwd_byts', 
    'init_fwd_win_byts', 'init_bwd_win_byts', 'fwd_act_data_pkts', 'fwd_seg_size_min', 
    'active_mean', 'active_std', 'active_max', 'active_min', 
    'idle_mean', 'idle_std', 'idle_max', 'idle_min'
]

BACKEND_URL = "http://localhost:8000/api/v1/save-log"

def safe_print(message):
    with print_lock:
        print(message)

# ========================================================
# HÀM XỬ LÝ TÍN HIỆU TẮT AN TOÀN
# ========================================================
def shutdown_handler(signum, frame):
    global is_running
    signame = signal.Signals(signum).name
    safe_print(f"\n[HỆ THỐNG] Đã nhận lệnh tắt ({signame}). Đang dọn dẹp các luồng...")
    is_running = False
    
signal.signal(signal.SIGINT, shutdown_handler)
signal.signal(signal.SIGTERM, shutdown_handler)

def detect_active_interface():
    # 1. Biến môi trường (hỗ trợ 'any' hoặc tên card cụ thể như wlan0, ens33)
    env_iface = os.getenv("NETWORK_INTERFACE", "").strip()
    if env_iface and env_iface.lower() != "auto":
        return env_iface
        
    # 2. Dò tìm card mạng default gateway trên Linux qua lệnh 'ip route'
    if sys.platform != "win32":
        try:
            import subprocess
            out = subprocess.check_output(["ip", "route", "show", "default"], text=True, timeout=2)
            parts = out.strip().split()
            if "dev" in parts:
                dev_name = parts[parts.index("dev") + 1]
                if dev_name:
                    return dev_name
        except Exception:
            pass

    # 3. Lấy từ Scapy conf.iface nếu hợp lệ
    c_iface = getattr(conf, 'iface', None)
    if c_iface and str(c_iface) != 'lo':
        return str(c_iface)

    return None

def get_local_host_ips() -> set[str]:
    """Lấy toàn bộ địa chỉ IPv4 thuộc về máy chủ Gateway/VM hiện tại."""
    local_ips = {"127.0.0.1"}
    if sys.platform != "win32":
        try:
            import subprocess
            out = subprocess.check_output(["hostname", "-I"], text=True, timeout=2)
            for token in out.strip().split():
                if "." in token:
                    local_ips.add(token.strip())
        except Exception:
            pass
    else:
        try:
            _, _, ip_list = socket.gethostbyname_ex(socket.gethostname())
            local_ips.update(ip_list)
        except Exception:
            pass
    return local_ips

def get_gateway_and_dns_ips() -> set[str]:
    """Lấy IP của Default Gateway và DNS Server thượng nguồn (tránh nhận nhầm là thiết bị khách)."""
    infra_ips = set()
    if sys.platform != "win32":
        try:
            import subprocess
            out = subprocess.check_output(["ip", "route", "show", "default"], text=True, timeout=2)
            parts = out.strip().split()
            for idx, tok in enumerate(parts):
                if tok == "via" and idx + 1 < len(parts):
                    infra_ips.add(parts[idx + 1].strip())
        except Exception:
            pass
        try:
            if os.path.exists("/etc/resolv.conf"):
                with open("/etc/resolv.conf", "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("nameserver"):
                            parts = line.split()
                            if len(parts) >= 2:
                                infra_ips.add(parts[1].strip())
        except Exception:
            pass
    return infra_ips

def _is_ignored_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip_str)
        return (
            ip_obj.is_loopback
            or ip_obj.is_multicast
            or ip_obj.is_unspecified
            or ip_obj.is_link_local
            or ip_str == "255.255.255.255"
        )
    except ValueError:
        return True

def _is_private_ip(ip_str: str) -> bool:
    try:
        return ipaddress.ip_address(ip_str).is_private
    except ValueError:
        return False

def identify_client_ip(pkt, local_ips: set[str], gateway_ips: set[str] | None = None) -> str | None:
    """
    Xác định IP của thiết bị đầu cuối (Client Device) trong mạng Wi-Fi / LAN.
    Bỏ qua IP của Gateway/DNS thượng nguồn (ví dụ 192.168.142.2 của VMware NAT).
    """
    if not pkt.haslayer(IP):
        return None
    src_ip = pkt[IP].src
    dst_ip = pkt[IP].dst

    if _is_ignored_ip(src_ip) or _is_ignored_ip(dst_ip):
        return None

    infra = gateway_ips or set()
    is_src_infra = src_ip in infra or src_ip.endswith(".254")
    is_dst_infra = dst_ip in infra or dst_ip.endswith(".254")

    # 1. Thiết bị khách (Điện thoại/Laptop khác) kết nối qua Wi-Fi Hotspot
    if _is_private_ip(src_ip) and src_ip not in local_ips and not is_src_infra:
        return src_ip
    if _is_private_ip(dst_ip) and dst_ip not in local_ips and not is_dst_infra:
        return dst_ip

    # 2. Lưu lượng của chính máy trạm/VM hiện tại (bao gồm gói DNS/Gateway gửi tới infra)
    if src_ip in local_ips:
        return src_ip
    if dst_ip in local_ips:
        return dst_ip

    if _is_private_ip(src_ip) and not is_src_infra:
        return src_ip
    if _is_private_ip(dst_ip) and not is_dst_infra:
        return dst_ip
    return None

def capture_traffic_loop(duration=30):
    global is_running
    iface = detect_active_interface()
    if iface:
        safe_print(f"📡 [Luồng Thu Thập] Lắng nghe trên card mạng: {iface} (Chu kỳ: {duration}s)")
    else:
        current_iface = getattr(conf, 'iface', 'auto')
        safe_print(f"📡 [Luồng Thu Thập] Lắng nghe trên card mạng mặc định: {current_iface} (Chu kỳ: {duration}s)")

    while is_running:
        try:
            safe_print(f"\n[Luồng Thu Thập] Đang nghe lén mạng trong {duration} giây...")
            # Giữ count=10000 để bọc lót chống tràn RAM khi demo với chu kỳ dài hơn
            sniff_kwargs = {
                "timeout": duration,
                "filter": "tcp or udp",
                "count": 10000,
                "store": True
            }
            if iface:
                sniff_kwargs["iface"] = iface

            packets = sniff(**sniff_kwargs)
            
            if not is_running: break 
            
            pkt_count = len(packets)
            if pkt_count > 0:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                pcap_filename = f"traffic_{timestamp}.pcap"
                
                safe_print(f"-> [Luồng Thu Thập] Đã bắt được {pkt_count} gói tin. Chuyển sang hàng đợi...")
                wrpcap(pcap_filename, packets)
                pcap_queue.put((pcap_filename, pkt_count)) 
            else:
                safe_print("-> [Luồng Thu Thập] Không có luồng giao tiếp nào.")
        except Exception as e:
            if is_running: safe_print(f"Lỗi ở luồng bắt gói tin: {e}")

def _run_cicflowmeter(pcap_path: str, csv_out_path: str) -> bool:
    """Chạy CICFlowMeter trên một file PCAP và xuất ra CSV."""
    try:
        sniffer_obj, session = create_sniffer(
            input_file=pcap_path, input_interface=None, output_mode="csv",
            output=csv_out_path, input_directory=None, fields=None, verbose=False
        )
        sniffer_obj.start()
        sniffer_obj.join()

        if hasattr(session, '_gc_stop'):
            session._gc_stop.set()
            session._gc_thread.join(timeout=2.0)
        session.flush_flows()
        return os.path.exists(csv_out_path)
    except Exception as e:
        safe_print(f"-> [Lỗi Lõi CIC] Bỏ qua file do lỗi dịch: {e}")
        return False

def process_data_loop(model, online_clf=None):
    global is_running, last_domain_by_client
    local_ips = get_local_host_ips()
    gateway_ips = get_gateway_and_dns_ips()

    while is_running:
        try:
            queue_item = pcap_queue.get(timeout=5)
            pcap_filename, pkt_count = queue_item
            abs_pcap = os.path.abspath(pcap_filename)

            try:
                # Tách gói tin theo từng địa chỉ IP thiết bị khách (Multi-Device Isolation)
                client_buckets = defaultdict(list)
                with PcapReader(abs_pcap) as pcap_reader:
                    for pkt in pcap_reader:
                        c_ip = identify_client_ip(pkt, local_ips, gateway_ips)
                        if c_ip:
                            client_buckets[c_ip].append(pkt)

                if not client_buckets:
                    safe_print("-> [Bộ Lọc] Không có gói tin IP hợp lệ trong chu kỳ này.")
                else:
                    safe_print(f"📡 [Multi-Device] Phát hiện {len(client_buckets)} thiết bị hoạt động: {list(client_buckets.keys())}")

                for client_ip, client_pkts in client_buckets.items():
                    c_pkt_count = len(client_pkts)
                    if c_pkt_count < 5:
                        continue

                    visited_websites = extract_domains_from_packets(client_pkts)
                    # Lọc bỏ im lặng traffic nền lúc thiết bị nghỉ (<80 gói và không có tên miền dịch vụ)
                    if c_pkt_count < 80 and not visited_websites:
                        last_domain_by_client.pop(client_ip, None)
                        continue

                    safe_ip = client_ip.replace(":", "_").replace(".", "_")
                    client_pcap = f"{abs_pcap}.{safe_ip}.pcap"
                    client_csv = f"{abs_pcap}.{safe_ip}.csv"

                    try:
                        wrpcap(client_pcap, client_pkts)
                        if not visited_websites or not any(p in visited_websites[0] for p in PRIORITY_KEYWORDS):
                            quic_domains = _extract_quic_sni_with_tshark(client_pcap)
                            if quic_domains:
                                visited_websites = quic_domains
                        if not _run_cicflowmeter(client_pcap, client_csv):
                            continue

                        prediction_result = analyze_with_ai(model, client_csv, visited_websites, client_ip, online_clf=online_clf)

                        if not prediction_result or prediction_result in ("IGNORED", "Unknown"):
                            continue

                        cached_entry = last_domain_by_client.get(client_ip)
                        prev_domain = cached_entry[0] if isinstance(cached_entry, tuple) else (cached_entry or "Unknown")
                        display_websites = visited_websites if visited_websites else ([prev_domain] if prev_domain != "Unknown" else [])

                        log_data = {
                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "client_ip": client_ip,
                            "ai_prediction": prediction_result,
                            "packet_count": c_pkt_count,
                            "websites": display_websites
                        }

                        safe_print("\n" + "="*60)
                        safe_print(f"🟢 [BACKEND READY] THIẾT BỊ {client_ip} ({c_pkt_count} PACKETS):")
                        safe_print(json.dumps(log_data, indent=4, ensure_ascii=False))
                        safe_print("="*60)

                        try:
                            requests.post(BACKEND_URL, json=log_data, timeout=3)
                        except Exception as err:
                            safe_print(f"-> [Cảnh báo Web] Chưa thể đẩy dữ liệu lên Backend: {err}")
                    finally:
                        if os.path.exists(client_pcap):
                            os.remove(client_pcap)
                        if os.path.exists(client_csv):
                            os.remove(client_csv)
            finally:
                if os.path.exists(abs_pcap):
                    os.remove(abs_pcap)
                pcap_queue.task_done()

        except queue.Empty:
            continue
        except Exception as e:
            if is_running:
                safe_print(f"-> [Cảnh báo Luồng Xử Lý] Xảy ra lỗi ngoài ý muốn: {e}")

def select_dominant_label(predictions: list[str], flow_weights: list[float] | None = None) -> tuple[str | None, dict[str, int]]:
    """Chọn nhãn hành vi chủ đạo trong 5 lớp chuẩn theo tổng số gói tin của từng luồng."""
    valid = [(p, (flow_weights[i] if flow_weights and i < len(flow_weights) else 1.0))
             for i, p in enumerate(predictions) if p and p not in ("IGNORED", "Unknown")]
    if not valid:
        return None, {}
    counts = Counter(p for p, _ in valid)
    weighted_scores: dict[str, float] = defaultdict(float)
    for pred, weight in valid:
        weighted_scores[pred] += max(float(weight), 1.0)
    dominant = max(weighted_scores.items(), key=lambda item: item[1])[0]
    return dominant, dict(counts)

def analyze_with_ai(model, csv_filename, visited_websites, client_ip="Local", online_clf=None):
    global last_domain_by_client
    try:
        df = pd.read_csv(csv_filename)
        df = df.replace([np.inf, -np.inf], np.nan).dropna()
        if df.empty: return "IGNORED"
        
        df_ordered = pd.DataFrame()
        for col in KAGGLE_COLUMNS:
            if col in df.columns:
                df_ordered[col] = df[col]
            else:
                df_ordered[col] = 0.0
                
        df_numeric = df_ordered.astype(float)
        predictions = []
        flow_weights = []
        valid_features = []
        
        # Duy trì trạng thái tên miền riêng cho từng thiết bị (TTL = 1 chu kỳ để không dính tên miền cũ khi đổi app)
        if visited_websites and visited_websites[0] != "Unknown":
            primary_domain = visited_websites[0]
            last_domain_by_client[client_ip] = (primary_domain, 1)
        else:
            cached_entry = last_domain_by_client.get(client_ip)
            if isinstance(cached_entry, tuple) and cached_entry[1] > 0:
                primary_domain = cached_entry[0]
                last_domain_by_client[client_ip] = (primary_domain, cached_entry[1] - 1)
            else:
                last_domain_by_client.pop(client_ip, None)
                primary_domain = "Unknown"
        
        learned_before = online_clf.samples_learned if online_clf else 0
        for index, row in df_numeric.iterrows():
            try:
                protocol_val = 6
                if 'protocol' in row: protocol_val = int(row['protocol'])
                elif 'Protocol' in row: protocol_val = int(row['Protocol'])
                
                dst_port_val = 0
                if 'dst_port' in row: dst_port_val = int(row['dst_port'])
                elif 'Dst Port' in row: dst_port_val = int(row['Dst Port'])
                
                raw_vec = row.tolist()
                tensor_data = features_to_tensor(row)
                
                # GỌI HÀM DUNG HỢP 3 TRỤ CỘT (RULE + RESNET-18 + DEEP-ONLINE ML)
                result = parallel_fusion_predict(
                    model, tensor_data, primary_domain, protocol_val, dst_port_val,
                    raw_features=raw_vec, online_clf=online_clf
                )
                
                # CHỈ GIỮ 5 NHÃN HỢP LỆ (tự động bỏ qua im lặng VPN/rác/độ tin cậy thấp)
                if result and result not in ("IGNORED", "Unknown"):
                    pkt_weight = max(float(row.get('tot_fwd_pkts', 0.0)) + float(row.get('tot_bwd_pkts', 0.0)), 1.0)
                    predictions.append(result)
                    flow_weights.append(pkt_weight)
                    valid_features.append(raw_vec)
            except Exception: continue

        if online_clf is not None and online_clf.samples_learned > learned_before:
            try:
                online_clf.save(ONLINE_STATE_PATH)
            except Exception:
                pass
            drift_tag = " ⚠️ DRIFT" if online_clf.drift_detected else ""
            safe_print(
                f"🧠 [Online ML] Đã học {online_clf.samples_learned} mẫu | "
                f"Prequential Acc: {online_clf.prequential_accuracy*100:.1f}%{drift_tag}"
            )
                
        # Nếu toàn bộ luồng là VPN/nền/không rõ -> bỏ qua im lặng
        if not predictions: return None
        
        export_df = pd.DataFrame(valid_features, columns=df_ordered.columns)
        export_df['Client_IP'] = client_ip
        export_df['Destination / Websites'] = primary_domain
        export_df['AI_Prediction'] = predictions
        
        write_header = not os.path.exists(CSV_OUT_PATH)
        export_df.to_csv(CSV_OUT_PATH, mode='a', header=write_header, index=False)
        safe_print(f"💾 [DATASET] ({client_ip}) Đã lưu {len(predictions)} luồng hợp lệ vào {CSV_OUT_PATH}")
        
        most_common_label, label_counts = select_dominant_label(predictions, flow_weights)
        
        safe_print(f"🤖 [AI-FUSION] ({client_ip}) Hành vi chốt hạ: {most_common_label} (Chi tiết: {label_counts})")
        return most_common_label
    except Exception as e:
        safe_print(f"[AI] Lỗi phân tích ({client_ip}): {e}")
        return None

BLACKLIST_KEYWORDS = [
    'doubleclick', 'syndication', 'analytics', 'clarity.ms', 'adsafe',
    'adnxs', 'criteo', 'gstatic', 'cloudflareinsights', 'tracking',
    'telemetry', 'ggpht.com', 'adtraffic', 'adster', 'merino',
    'fastly', 'mozilla', 'ubuntu.com', 'ntp.org', 'canonical',
    'googleapis', '1e100.net', 'metrics', 'windowsupdate',
    'aria.microsoft', 'events.data.microsoft', 'telemetry.microsoft', 'vortex.data.microsoft',
    'bing', 'yandex', 'brave.com', 'pixel', 'ads', 'marketing',
    'logger', 'tracker', 'optimizely', 'scorecardresearch', 'taboola',
    'outbrain', 'amazon-adsystem', 'googletagmanager', 'cloudflareclient',
    'time.cloudflare', 'exp-tas.com', 'www.google.com.vn', 'www.google.com',
    'azathoth', 'local', 'lan', 'wpad', 'vscode', 'vscode-cdn',
    'px.dmp.', 'dmp.zaloapp', 'ads.zalo', 'stc-sp.zadn',
    'vietteltammi', 'connectivitycheck', 'captive.apple', 'miui.com',
    'xiaomi.com', 'heytap', 'coloros', 'samsungcloud', 'gvt1.com', 'gvt2.com',
    'app-measurement', 'crashlytics', 'branch.io', 'adjust.com', 'appsflyer',
    'www.google.cn', 'events-api.', 'log-', 'mon.', 'abtest',
    'pixel.facebook', 'an.facebook', 'connect.facebook',
    'scontent.', 'instagram.', 'mmp.',
    'graph.facebook', 'graph.instagram', 'log.zalo', 'stats.zalo', 'metrics.zalo',
    'frontier.tiktokv', 'tiktokv.com', 'onedscolprd', 'applicationinsights.azure',
    'locketcamera.com', 'push.apple.com', 'icloud.com', 'mtalk.google.com',
    'firebaseinstallations', 'ocsp.', 'safebrowsing.',
    'sentry.io', 'crl.', 'digicert', 'letsencrypt', 'time.apple.com',
    'time.google.com', 'play.googleapis.com', 'update.googleapis.com', 'mzstatic.com'
]

PRIORITY_KEYWORDS = [
    'meet.google', 'teams', 'discord', 'zoom', 'skype', 'webrtc', 'cloudapp.azure.com',
    'chat.zalo', 'zalo.me', 'zadn.vn', 'msg.zalo', 'zaloapp.com', 'telegram', 't.me',
    'messenger', 'edge-chat.messenger', 'mqtt-mini.facebook', 'chat-e2ee.facebook',
    'mail-attachment', 'mail.google', 'ci3.googleusercontent', 'lh3.googleusercontent',
    'lh4.googleusercontent', 'lh5.googleusercontent', 'lh6.googleusercontent', 'inbox.google', 'gmail.com',
    'outlook', 'substrate.office', 'smtp', 'imap', 'pop3',
    'drive.google', 'docs.google', 'drive-thirdparty', 'clients6.google', 'dropbox', 'onedrive', 'fbsbx', 'sharepoint',
    'mediafire', 'mega.nz',
    'youtube', 'googlevideo', 'ytimg', 'video.xx.fbcdn', 'video-',
    'nflxvideo', 'netflix', 'vimeocdn', 'ttvnw', 'tiktokcdn',
    'scdn.co', 'spotifycdn', 'spotify.com', 'zmdcdn.me', 'zingmp3.vn',
    'sndcdn.com', 'soundcloud.com', 'nixcdn.com', 'nhaccuatui.com'
]


def _pick_best_domain(domain_list):
    if not domain_list:
        return None
    counts = Counter(domain_list)
    for domain, _ in counts.most_common():
        if any(p in domain for p in PRIORITY_KEYWORDS):
            return domain
    return counts.most_common(1)[0][0]


def _extract_quic_sni_with_tshark(pcap_filename):
    """Bóc SNI bên trong gói QUIC (UDP 443) và TLS bằng tshark nếu máy đã cài."""
    tshark_bin = shutil.which("tshark")
    if not tshark_bin or not os.path.exists(pcap_filename):
        return []
    try:
        res = subprocess.run(
            [
                tshark_bin, "-n", "-r", pcap_filename,
                "-Y", "tls.handshake.extensions_server_name",
                "-T", "fields", "-e", "tls.handshake.extensions_server_name",
            ],
            capture_output=True, text=True, timeout=4, check=False,
        )
        if res.returncode != 0 or not res.stdout:
            return []
        domains = []
        for raw_line in res.stdout.splitlines():
            for item in raw_line.split(","):
                dom = item.strip().strip(".").lower()
                if dom and "." in dom and not any(junk in dom for junk in BLACKLIST_KEYWORDS):
                    domains.append(dom)
        best = _pick_best_domain(domains)
        return [best] if best else []
    except Exception:
        return []


def extract_domains_from_packets(packets):
    tls_domains = []
    dns_domains = []

    for pkt in packets:
        if TLS_Ext_ServerName and pkt.haslayer(TLS_Ext_ServerName):
            try:
                server_names = pkt[TLS_Ext_ServerName].servernames
                if server_names: 
                    sni_name = server_names[0].servername.decode('utf-8').lower()
                    if not any(junk in sni_name for junk in BLACKLIST_KEYWORDS) and '.' in sni_name:
                        tls_domains.append(sni_name)
            except Exception:
                pass
        
        elif pkt.haslayer(DNSQR):
            try:
                qname = pkt[DNSQR].qname.decode('utf-8').strip('.').lower()
                if not qname.endswith('.local') and not qname.endswith('.arpa') and '.' in qname:
                    if not any(junk in qname for junk in BLACKLIST_KEYWORDS):
                        dns_domains.append(qname)
            except Exception:
                pass

        elif pkt.haslayer(DNSRR):
            try:
                rrname = pkt[DNSRR].rrname.decode('utf-8').strip('.').lower()
                if not rrname.endswith('.local') and not rrname.endswith('.arpa') and '.' in rrname:
                    if not any(junk in rrname for junk in BLACKLIST_KEYWORDS):
                        dns_domains.append(rrname)
            except Exception:
                pass
    
    def get_priority_domain(domain_list):
        if not domain_list:
            return None
        counts = Counter(domain_list)
        for domain, _ in counts.most_common():
            if any(p in domain for p in PRIORITY_KEYWORDS):
                return domain
        return None

    # Ưu tiên tuyệt đối tên miền ứng dụng thật trên cả TLS lẫn DNS trước (tránh app dùng QUIC bị dịch vụ nền TCP TLS đè)
    best_prio_tls = get_priority_domain(tls_domains)
    if best_prio_tls:
        return [best_prio_tls]

    best_prio_dns = get_priority_domain(dns_domains)
    if best_prio_dns:
        return [best_prio_dns]

    if tls_domains:
        return [Counter(tls_domains).most_common(1)[0][0]]

    if dns_domains:
        return [Counter(dns_domains).most_common(1)[0][0]]

    return []

def extract_domains(pcap_filename):
    try:
        with PcapReader(pcap_filename) as pcap_reader:
            domains = extract_domains_from_packets(pcap_reader)
        if not domains or not any(p in domains[0] for p in PRIORITY_KEYWORDS):
            quic_domains = _extract_quic_sni_with_tshark(pcap_filename)
            if quic_domains:
                return quic_domains
        return domains
    except Exception:
        return []

def main():
    global is_running
    os.system('clear' if os.name == 'posix' else 'cls')
    print("🚀 KHỞI ĐỘNG HỆ THỐNG GIÁM SÁT MẠNG TỰ ĐỘNG (DEEP-ONLINE FUSION) 🚀")
    model_candidates = [
        os.path.join(BASE_AGENT_DIR, "models", "resnet18_5class_v3.pth"),
        os.path.join(BASE_AGENT_DIR, "models", "resnet18_5class_v2.pth"),
        os.path.join(BASE_AGENT_DIR, "models", "resnet18_5class_clean.pth"),
        os.path.join(BASE_AGENT_DIR, "model_final_Application_Label.pth"),
        os.path.join(BASE_AGENT_DIR, "models", "model_final_Application_Label.pth"),
    ]
    model_path = next((p for p in model_candidates if os.path.exists(p)), model_candidates[-1])
    model = load_ai_model(model_path)

    use_online_ml = os.getenv("ENABLE_ONLINE_ML", "0").strip().lower() in ("1", "true", "yes")
    online_clf = None
    if use_online_ml:
        online_clf = get_online_classifier(ONLINE_STATE_PATH)
        if not online_clf.is_fitted:
            warm_n = online_clf.warm_start_from_csv(DATASET_DIR, model, features_to_tensor, extract_deep_embedding)
            if warm_n > 0:
                online_clf.save(ONLINE_STATE_PATH)
                print(f"🧠 [Online ML] Khởi động ấm thành công {warm_n} luồng mẫu (Prequential Acc: {online_clf.prequential_accuracy*100:.1f}%)")
    else:
        print("🧠 [Online ML] Đang tắt (chạy Rule-based + ResNet-18 v2; đặt ENABLE_ONLINE_ML=1 để bật lại).")
    
    try:
        configured_duration = int(os.getenv("CAPTURE_DURATION", "30"))
    except (ValueError, TypeError):
        configured_duration = 30

    capture_thread = threading.Thread(target=capture_traffic_loop, args=(configured_duration,))
    capture_thread.daemon = True 
    process_thread = threading.Thread(target=process_data_loop, args=(model, online_clf))
    process_thread.daemon = True
    
    capture_thread.start()
    process_thread.start()
    
    while is_running: 
        time.sleep(1)
        
    print("\n[HỆ THỐNG] Đang chờ hoàn tất các luồng xử lý cuối cùng...")
    capture_thread.join(timeout=2)
    process_thread.join(timeout=2)
    if online_clf is not None and online_clf.is_fitted:
        try:
            online_clf.save(ONLINE_STATE_PATH)
        except Exception:
            pass
    print("Đã thoát an toàn!")
    sys.exit(0)

if __name__ == "__main__":
    main()