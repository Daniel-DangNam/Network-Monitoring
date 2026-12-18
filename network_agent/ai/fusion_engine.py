import torch

try:
    from ai.rules import CLASS_NAMES, SNI_RULES_ADVANCED
    from ai.resnet_model import extract_deep_embedding
except ImportError:
    from network_agent.ai.rules import CLASS_NAMES, SNI_RULES_ADVANCED
    from network_agent.ai.resnet_model import extract_deep_embedding

VALID_ONLINE_LABELS = {"Streaming", "VoIP", "chat", "email", "file_transfer"}

def parallel_fusion_predict(model, tensor_input, sni_domain, protocol, dst_port=0, raw_features=None, online_clf=None):
    """
    Hệ thống Dung hợp Quyết định 3 trụ cột (Rule-Based + ResNet-18 + Deep-Online ML).
    Tự học Teacher-Student từ luồng có tên miền và dự đoán luồng ẩn danh/QUIC bằng Online ML.
    """
    domain_lower = str(sni_domain).lower().strip() if sni_domain else ""
    is_anonymous = domain_lower in ['', 'none', 'unknown', 'nan']
    
    # ==========================================
    # BÁC SĨ 1: RULE-BASED (Khám bằng Tên miền)
    # ==========================================
    rule_pred = "UNKNOWN"
    
    # Chỉ ép VoIP ẩn danh cho cổng STUN/RTP/Zalo-Call/Zoom (3478, 4200, 8801-8802, >=10000); KHÔNG ép UDP 443 vì QUIC YouTube/Chrome dùng cổng 443
    if is_anonymous and protocol == 17 and (dst_port in (3478, 4200, 8801, 8802) or dst_port >= 10000):
        rule_pred = 'VoIP'
        
    # NẾU CÓ TÊN MIỀN RÕ RÀNG
    elif not is_anonymous:
        # Xử lý Cú lừa hệ sinh thái Google 
        if 'googleusercontent.com' in domain_lower:
            subdomain = domain_lower.split('.googleusercontent.com')[0]
            if subdomain.startswith('ci') or 'mail' in subdomain or subdomain.startswith('lh'):
                rule_pred = 'email'
            else:
                rule_pred = 'google_ecosystem'
                
        # ---> VÁ LỖI GOOGLE MEET VÀ HỌP TRỰC TUYẾN KHI BẮT ĐƯỢC TÊN MIỀN <---
        elif any(app in domain_lower for app in ['meet.google', 'zoom', 'teams', 'webex']):
            rule_pred = 'VoIP'
            
        # Ưu tiên các app có thể vừa Chat vừa Gọi điện (Zalo, Tele, Messenger)
        elif any(app in domain_lower for app in ['zalo', 'zadn.vn', 'telegram', 'messenger', 'mqtt-mini.facebook', 'chat-e2ee.facebook', 'discord', 'skype']):
            rule_pred = 'chat'
            if protocol == 17 or dst_port == 3478: 
                rule_pred = 'VoIP'

        # Facebook Video CDN theo vùng (video-hkg4-1.xx.fbcdn.net), không bắt nhầm scontent (ảnh/feed)
        elif 'fbcdn.net' in domain_lower and 'video' in domain_lower:
            rule_pred = 'Streaming'
                
        # Quét từ điển cứng
        else:
            for key, label in SNI_RULES_ADVANCED.items():
                if key in domain_lower:
                    rule_pred = label
                    break

    # ==========================================
    # BÁC SĨ 2: AI RESNET-18 (Embedding 512d + Dự đoán gốc)
    # ==========================================
    embedding_512, ai_pred, ai_conf = extract_deep_embedding(model, tensor_input)
        
    core_ai_pred = ai_pred.replace('VPN-', '')
    if core_ai_pred == 'streaming':
        core_ai_pred = 'Streaming'

    # ==========================================
    # BÁC SĨ 3: TEACHER-STUDENT DEEP-ONLINE ML
    # ==========================================
    if not is_anonymous and rule_pred in VALID_ONLINE_LABELS and online_clf is not None and raw_features is not None:
        online_clf.learn_one(raw_features, rule_pred, embedding=embedding_512)

    # ==========================================
    # TRỌNG TÀI DUNG HỢP (FUSION ENGINE) CHỐT HẠ KẾT QUẢ
    # ==========================================
    
    # LUẬT 1: THANH TRỪNG VPN / ẨN DANH HOÀN TOÀN (chỉ chặn khi Online ML chưa nhận diện chắc chắn)
    if is_anonymous and rule_pred != 'VoIP' and "VPN" in ai_pred:
        if online_clf is not None and getattr(online_clf, "is_fitted", False) and raw_features is not None:
            on_pred, on_conf = online_clf.predict_one(raw_features, embedding=embedding_512)
            if on_conf >= 0.65 and on_pred in VALID_ONLINE_LABELS:
                return on_pred
        return "IGNORED"

    # LUẬT 2: Đồng thuận tuyệt đối
    if rule_pred == ai_pred or rule_pred == core_ai_pred:
        return rule_pred

    # LUẬT 3: Trọng tài phân xử lỗi Google Drive
    if rule_pred == 'google_ecosystem':
        if core_ai_pred in ['file_transfer', 'email']:
            return core_ai_pred
        return 'file_transfer'

    # LUẬT 4: Trọng tài phân xử lỗi "Zalo Chat" vs "Zalo Gọi thoại"
    if rule_pred == 'chat' and core_ai_pred == 'VoIP' and ai_conf > 0.50:
        return 'VoIP'

    # LUẬT 5: Rule-based bị mù (QUIC / DoH / tên miền mới)
    # chat/email thường chia xác suất cho nhau trên phiên HTTPS ngắn -> ngưỡng 0.45; các lớp khác giữ >= 0.62 để tránh đoán bừa
    if rule_pred == 'UNKNOWN':
        if online_clf is not None and getattr(online_clf, "is_fitted", False) and raw_features is not None:
            on_pred, on_conf = online_clf.predict_one(raw_features, embedding=embedding_512)
            req_conf = 0.45 if on_pred in ("chat", "email") else 0.62
            if on_conf >= req_conf and on_pred in VALID_ONLINE_LABELS:
                return on_pred
        if ai_conf > 0.65 and core_ai_pred in VALID_ONLINE_LABELS:
            return core_ai_pred
        return "Unknown" 

    # LUẬT 6: Trọng tài tôn trọng định danh cứng
    if rule_pred != 'UNKNOWN':
        return rule_pred

    return "Unknown"
