try:
    from ai.rules import SNI_RULES_ADVANCED
    from ai.resnet_model import extract_deep_embedding
except ImportError:
    from network_agent.ai.rules import SNI_RULES_ADVANCED
    from network_agent.ai.resnet_model import extract_deep_embedding

VALID_LABELS = {"Streaming", "VoIP", "chat", "email", "file_transfer"}


def _match_domain_rule(domain_lower: str, is_anonymous: bool, protocol: int, dst_port: int) -> str | None:
    """Trụ 1 (Rule-based): nhận diện nhanh theo tên miền TLS SNI/DNS hoặc cổng VoIP UDP."""
    if is_anonymous:
        if protocol == 17 and (dst_port in (3478, 4200, 8801, 8802) or dst_port >= 10000):
            return "VoIP"
        return None

    if "googleusercontent.com" in domain_lower:
        sub = domain_lower.split(".googleusercontent.com")[0]
        return "email" if (sub.startswith("ci") or "mail" in sub or sub.startswith("lh")) else "google_ecosystem"

    if any(app in domain_lower for app in ("meet.google", "zoom", "teams", "webex")):
        return "VoIP"

    if any(app in domain_lower for app in ("zalo", "zadn.vn", "telegram", "messenger", "mqtt-mini.facebook", "chat-e2ee.facebook", "discord", "skype")):
        return "VoIP" if (protocol == 17 or dst_port == 3478) else "chat"

    if "fbcdn.net" in domain_lower and "video" in domain_lower:
        return "Streaming"

    for key, label in SNI_RULES_ADVANCED.items():
        if key in domain_lower:
            return label

    return None


def parallel_fusion_predict(model, tensor_input, sni_domain, protocol, dst_port=0, raw_features=None, online_clf=None) -> str | None:
    """
    Hệ thống Dung hợp 3 trụ cột rút gọn còn 3 luật cốt lõi.
    Trả về 1 trong 5 nhãn chuẩn (Streaming, VoIP, chat, email, file_transfer)
    hoặc None để bỏ qua im lặng (VPN / gói nền / độ tin cậy thấp).
    """
    domain_lower = str(sni_domain).lower().strip() if sni_domain else ""
    is_anonymous = domain_lower in ("", "none", "unknown", "nan")

    # Trụ 1: Rule-based
    rule_pred = _match_domain_rule(domain_lower, is_anonymous, protocol, dst_port)

    # Trụ 2: ResNet-18 32x32 (embedding 512d + nhãn + độ tự tin)
    embedding_512, ai_pred, ai_conf = extract_deep_embedding(model, tensor_input)
    is_vpn = "VPN" in str(ai_pred)
    core_ai_pred = str(ai_pred).replace("VPN-", "")
    if core_ai_pred == "streaming":
        core_ai_pred = "Streaming"

    # Trụ 3: Teacher-Student Online MLP (học từ luồng có tên miền sạch)
    if not is_anonymous and rule_pred in VALID_LABELS and online_clf is not None and raw_features is not None:
        online_clf.learn_one(raw_features, rule_pred, embedding=embedding_512)

    # --- 3 LUẬT CỐT LÕI ---
    # Luật 1: Có tên miền hệ sinh thái Google mơ hồ -> để ResNet-18 phân xử file_transfer / email
    if rule_pred == "google_ecosystem":
        return core_ai_pred if core_ai_pred in ("file_transfer", "email") else "file_transfer"

    # Luật 2: Có tên miền / cổng VoIP rõ ràng -> chốt ngay theo Rule-based
    if rule_pred in VALID_LABELS:
        return rule_pred

    # Luật 3: Mù tên miền (QUIC / HTTPS ẩn) -> ưu tiên Online MLP, sau đó ResNet-18; bỏ qua im lặng nếu VPN/quá thấp
    if online_clf is not None and getattr(online_clf, "is_fitted", False) and raw_features is not None:
        on_pred, on_conf = online_clf.predict_one(raw_features, embedding=embedding_512)
        req_conf = 0.45 if on_pred in ("chat", "email") else 0.55
        if on_conf >= req_conf and on_pred in VALID_LABELS:
            return on_pred

    if not is_vpn and ai_conf >= 0.45 and core_ai_pred in VALID_LABELS:
        return core_ai_pred

    return None
