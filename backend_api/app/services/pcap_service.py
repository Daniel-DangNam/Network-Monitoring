import os
import sys
import tempfile
import threading
import time
import uuid
from collections import Counter
from typing import Dict, Any, List, Callable, Optional


class PcapService:
    _cached_model = None
    _jobs: Dict[str, Dict[str, Any]] = {}
    _jobs_lock = threading.Lock()

    @classmethod
    def create_job(cls, filename: str) -> str:
        job_id = uuid.uuid4().hex
        now = time.time()
        with cls._jobs_lock:
            cls._jobs[job_id] = {
                "job_id": job_id,
                "filename": filename,
                "status": "processing",
                "progress": 2,
                "stage": "Đang khởi tạo phân tích...",
                "started_at": now,
                "elapsed_seconds": 0.0,
                "eta_seconds": None,
                "result": None,
                "error": None,
            }
        return job_id

    @classmethod
    def _update_job(
        cls,
        job_id: str,
        progress: float,
        stage: str,
        eta_seconds: Optional[float] = None,
        status: Optional[str] = None,
        result: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
    ) -> None:
        with cls._jobs_lock:
            job = cls._jobs.get(job_id)
            if not job:
                return
            p = max(0, min(100, int(round(progress))))
            elapsed = max(0.0, time.time() - job["started_at"])
            job["progress"] = p
            job["stage"] = stage
            job["elapsed_seconds"] = round(elapsed, 1)
            if eta_seconds is not None:
                job["eta_seconds"] = max(0, int(round(eta_seconds)))
            elif p >= 5 and p < 100:
                job["eta_seconds"] = max(0, int(round(elapsed * (100 - p) / p)))
            elif p >= 100:
                job["eta_seconds"] = 0
            if status is not None:
                job["status"] = status
            if result is not None:
                job["result"] = result
            if error is not None:
                job["error"] = error

    @classmethod
    def get_job(cls, job_id: str) -> Optional[Dict[str, Any]]:
        with cls._jobs_lock:
            job = cls._jobs.get(job_id)
            if not job:
                return None
            out = dict(job)
            if out["status"] == "processing":
                elapsed = max(0.0, time.time() - out["started_at"])
                out["elapsed_seconds"] = round(elapsed, 1)
            out.pop("started_at", None)
            return out

    @classmethod
    def start_parse_job(cls, file_path: str, filename: str) -> str:
        job_id = cls.create_job(filename)

        def _worker():
            try:
                def _cb(progress: float, stage: str, eta: Optional[float] = None):
                    cls._update_job(job_id, progress, stage, eta_seconds=eta)

                result = cls.parse_pcap_file(file_path, progress_cb=_cb)
                result["filename"] = filename
                cls._update_job(
                    job_id,
                    100,
                    "Hoàn tất phân tích!",
                    eta_seconds=0,
                    status="done",
                    result=result,
                )
            except Exception as e:
                cls._update_job(
                    job_id,
                    100,
                    "Đã xảy ra lỗi khi phân tích.",
                    eta_seconds=0,
                    status="error",
                    error=str(e),
                )

        threading.Thread(target=_worker, daemon=True).start()
        return job_id

    @classmethod
    def _get_agent_dir(cls) -> str:
        backend_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        return os.path.join(backend_root, "network_agent")

    @classmethod
    def _get_ai_model(cls):
        if cls._cached_model is not None:
            return cls._cached_model
        agent_dir = cls._get_agent_dir()
        if agent_dir not in sys.path:
            sys.path.insert(0, agent_dir)
        from ai_core import load_ai_model
        model_candidates = [
            os.path.join(agent_dir, "models", "resnet18_5class_v3.pth"),
            os.path.join(agent_dir, "models", "resnet18_5class_v2.pth"),
            os.path.join(agent_dir, "models", "resnet18_5class_clean.pth"),
            os.path.join(agent_dir, "model_final_Application_Label.pth"),
            os.path.join(agent_dir, "models", "model_final_Application_Label.pth"),
        ]
        model_path = next((p for p in model_candidates if os.path.exists(p)), model_candidates[-1])
        cls._cached_model = load_ai_model(model_path)
        return cls._cached_model

    @classmethod
    def parse_pcap_file(
        cls,
        file_path: str,
        progress_cb: Optional[Callable[[float, str, Optional[float]], None]] = None,
    ) -> Dict[str, Any]:
        """Bóc tách thông tin 5-Tuple, tên miền và chạy AI-Fusion phân loại tệp PCAP."""
        def _report(pct: float, stage: str, eta: Optional[float] = None):
            if progress_cb is not None:
                progress_cb(pct, stage, eta)

        try:
            from scapy.all import rdpcap, IP, TCP, UDP, DNS, DNSRR, Raw

            agent_dir = cls._get_agent_dir()
            if agent_dir not in sys.path:
                sys.path.insert(0, agent_dir)

            file_size = os.path.getsize(file_path)
            _report(6, "Đang đọc các gói tin từ tệp PCAP...")
            packets = rdpcap(file_path)
            total_packets = len(packets)
            _report(15, f"Đã đọc {total_packets:,} gói tin. Đang quét tên miền & 5-tuple...")

            flows = set()
            src_ip = "N/A"
            dst_ip = "N/A"
            protocol = "Other"
            client_ips: List[str] = []
            seen_clients = set()
            ip_domain_map: Dict[str, str] = {}
            all_domains: List[str] = []
            seen_domains = set()

            try:
                from live_pipeline import BLACKLIST_KEYWORDS, extract_tls_sni
            except Exception:
                BLACKLIST_KEYWORDS = ()
                extract_tls_sni = None

            def _record_domain(dom: str, *ips: str):
                d = (dom or "").strip(".").lower()
                if not d or any(b in d for b in BLACKLIST_KEYWORDS):
                    return
                if d not in seen_domains:
                    seen_domains.add(d)
                    all_domains.append(d)
                for ip_addr in ips:
                    if ip_addr and ip_addr not in ip_domain_map:
                        ip_domain_map[ip_addr] = d

            scan_step = max(1, total_packets // 25) if total_packets > 0 else 1
            for pkt_idx, pkt in enumerate(packets):
                if total_packets > 0 and (pkt_idx % scan_step == 0 or pkt_idx == total_packets - 1):
                    pct = 15 + (25.0 * (pkt_idx + 1) / total_packets)
                    _report(pct, f"Đang quét gói tin & tên miền ({pkt_idx + 1:,}/{total_packets:,} gói)...")
                if pkt.haslayer(IP):
                    p_src = pkt[IP].src
                    p_dst = pkt[IP].dst
                    if src_ip == "N/A":
                        src_ip = p_src
                        dst_ip = p_dst
                        if pkt.haslayer(TCP):
                            protocol = "TCP"
                        elif pkt.haslayer(UDP):
                            protocol = "UDP"

                    if p_src not in seen_clients and not p_src.startswith(("127.", "224.", "239.", "255.")):
                        seen_clients.add(p_src)
                        if p_src.startswith(("10.", "192.168.", "172.")):
                            client_ips.append(p_src)

                    if pkt.haslayer(DNS) and pkt[DNS].qr == 1 and pkt[DNS].an:
                        ans = pkt[DNS].an
                        while ans is not None and hasattr(ans, "rrname"):
                            if getattr(ans, "type", None) == 1 and hasattr(ans, "rdata"):
                                rname = ans.rrname.decode(errors="ignore") if isinstance(ans.rrname, bytes) else str(ans.rrname)
                                _record_domain(rname, str(ans.rdata))
                            ans = ans.payload if hasattr(ans, "payload") else None

                    if extract_tls_sni is not None and pkt.haslayer(TCP) and pkt.haslayer(Raw):
                        sni = extract_tls_sni(bytes(pkt[Raw].load))
                        if sni:
                            _record_domain(sni, p_dst)

                    sport = pkt[TCP].sport if pkt.haslayer(TCP) else (pkt[UDP].sport if pkt.haslayer(UDP) else 0)
                    dport = pkt[TCP].dport if pkt.haslayer(TCP) else (pkt[UDP].dport if pkt.haslayer(UDP) else 0)
                    proto = "TCP" if pkt.haslayer(TCP) else ("UDP" if pkt.haslayer(UDP) else "OTHER")
                    flows.add((p_src, p_dst, sport, dport, proto))

            # 1. Trích xuất tên miền TLS SNI & DNS
            websites: List[str] = list(all_domains[:20])
            if not websites:
                try:
                    from live_pipeline import extract_domains_from_packets
                    websites = extract_domains_from_packets(packets)
                except Exception:
                    websites = []

            # 2. Chạy CICFlowMeter + AI-Fusion nếu có đủ luồng hợp lệ
            _report(45, "Đang bóc tách luồng 5-tuple bằng CICFlowMeter...")
            predicted_labels: List[str] = []
            primary_domain = websites[0] if websites else "Unknown"

            fd, tmp_csv = tempfile.mkstemp(suffix=".csv")
            os.close(fd)
            try:
                from cicflowmeter.sniffer import create_sniffer
                import pandas as pd
                import numpy as np
                from ai_core import features_to_tensor, parallel_fusion_predict
                from live_pipeline import KAGGLE_COLUMNS

                sniffer_obj, session = create_sniffer(
                    input_file=os.path.abspath(file_path),
                    input_interface=None,
                    output_mode="csv",
                    output=tmp_csv,
                    input_directory=None,
                    fields=None,
                    verbose=False,
                )
                sniffer_obj.start()
                sniffer_obj.join()
                if hasattr(session, "_gc_stop"):
                    session._gc_stop.set()
                    session._gc_thread.join(timeout=2.0)
                session.flush_flows()

                _report(65, "Đang nạp mô hình AI phân loại...")
                if os.path.exists(tmp_csv) and os.path.getsize(tmp_csv) > 0:
                    df = pd.read_csv(tmp_csv).replace([np.inf, -np.inf], np.nan).dropna()
                    if not df.empty:
                        model = cls._get_ai_model()
                        df_ordered = pd.DataFrame()
                        for col in KAGGLE_COLUMNS:
                            df_ordered[col] = df[col] if col in df.columns else 0.0
                        total_df_flows = len(df_ordered)
                        ai_start = time.time()
                        for pos, (idx, row) in enumerate(df_ordered.astype(float).iterrows()):
                            proto_val = int(row["protocol"]) if "protocol" in row else 6
                            dport_val = int(row["dst_port"]) if "dst_port" in row else 0
                            flow_src = str(df.at[idx, "src_ip"]) if "src_ip" in df.columns else ""
                            flow_dst = str(df.at[idx, "dst_ip"]) if "dst_ip" in df.columns else ""
                            flow_domain = ip_domain_map.get(flow_dst) or ip_domain_map.get(flow_src) or "Unknown"
                            tensor_data = features_to_tensor(row)
                            label = parallel_fusion_predict(model, tensor_data, flow_domain, proto_val, dport_val)
                            if label and label not in ("IGNORED", "Unknown"):
                                predicted_labels.append(label)
                            if total_df_flows > 0 and (pos % max(1, total_df_flows // 25) == 0 or pos == total_df_flows - 1):
                                pct = 70 + (28.0 * (pos + 1) / total_df_flows)
                                ai_elapsed = time.time() - ai_start
                                ai_eta = (ai_elapsed * (total_df_flows - pos - 1) / (pos + 1)) if pos >= 0 else None
                                _report(pct, f"Đang phân loại luồng mạng bằng AI ({pos + 1:,}/{total_df_flows:,} luồng)...", ai_eta)
            except Exception as cic_err:
                print(f"[PcapService] CICFlowMeter/AI error: {cic_err}")
            finally:
                if os.path.exists(tmp_csv):
                    os.remove(tmp_csv)

            # Fallback sang Rule-based cho TOÀN BỘ tên miền phát hiện được nếu CICFlowMeter chưa trích xuất được luồng
            if not predicted_labels and websites:
                try:
                    from ai.fusion_engine import _match_domain_rule
                    for dom in websites:
                        lbl = _match_domain_rule(dom.lower().strip(), False, 6, 443)
                        if lbl and lbl not in ("IGNORED", "Unknown"):
                            predicted_labels.append(lbl)
                except Exception as rule_err:
                    print(f"[PcapService] Rule fallback error: {rule_err}")

            summary_label = Counter(predicted_labels).most_common(1)[0][0] if predicted_labels else None
            unique_labels = list(dict.fromkeys(predicted_labels))

            return {
                "file_size_bytes": file_size,
                "total_packets": total_packets,
                "total_flows": len(flows),
                "src_ip": src_ip,
                "dst_ip": dst_ip,
                "protocol": protocol,
                "summary_label": summary_label,
                "predicted_labels": unique_labels,
                "websites": websites,
                "client_ips": client_ips[:10],
            }
        except Exception as e:
            return {
                "file_size_bytes": 0,
                "total_packets": 0,
                "total_flows": 0,
                "src_ip": "N/A",
                "dst_ip": "N/A",
                "protocol": "N/A",
                "summary_label": "Unknown",
                "predicted_labels": [],
                "websites": [],
                "client_ips": [],
                "error": str(e),
            }


pcap_service = PcapService()
