import os
import sys
import tempfile
import unittest
import numpy as np
import torch

AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)

from ai.resnet_model import load_ai_model, features_to_tensor
from ai.online_learner import OnlineTrafficClassifier
from ai.fusion_engine import parallel_fusion_predict


class TestDeepOnlineML(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        model_path = os.path.join(AGENT_DIR, "model_final_Application_Label.pth")
        cls.model = load_ai_model(model_path)

    def test_extract_deep_embedding_shape_and_probs(self):
        from ai.resnet_model import extract_deep_embedding
        vec = [1.0] * 78
        t = features_to_tensor(vec)
        emb, pred, conf = extract_deep_embedding(self.model, t)
        self.assertEqual(emb.shape, (512,))
        self.assertTrue(np.all(np.isfinite(emb)))
        self.assertIsInstance(pred, str)
        self.assertGreaterEqual(conf, 0.0)
        self.assertLessEqual(conf, 1.0)

    def test_online_classifier_handles_float32_and_scales_without_crash(self):
        clf = OnlineTrafficClassifier(n_features=78)
        rng = np.random.RandomState(0)
        for _ in range(10):
            x_stream = rng.uniform(1000, 1e6, size=78).astype(np.float32)
            emb_stream = rng.uniform(0, 1, size=512).astype(np.float32)
            clf.learn_one(x_stream, "Streaming", embedding=emb_stream)

            x_chat = rng.uniform(0, 50, size=78).astype(np.float32)
            emb_chat = rng.uniform(-1, 0, size=512).astype(np.float32)
            clf.learn_one(x_chat, "chat", embedding=emb_chat)

        pred, conf = clf.predict_one(
            rng.uniform(1000, 1e6, size=78).astype(np.float32),
            embedding=rng.uniform(0, 1, size=512).astype(np.float32),
        )
        self.assertIn(pred, clf.classes_)
        self.assertEqual(pred, "Streaming")
        self.assertGreater(conf, 0.5)
        self.assertTrue(clf.is_fitted)

    def test_online_classifier_persistence_roundtrip(self):
        clf = OnlineTrafficClassifier(n_features=78)
        x = np.ones(78, dtype=np.float32) * 100.0
        emb = np.ones(512, dtype=np.float32) * 0.5
        for _ in range(5):
            clf.learn_one(x, "Streaming", embedding=emb)
            clf.learn_one(np.zeros(78, dtype=np.float32), "chat", embedding=np.zeros(512, dtype=np.float32))

        with tempfile.TemporaryDirectory() as tmpdir:
            save_path = os.path.join(tmpdir, "online_state.pkl")
            clf.save(save_path)
            loaded = OnlineTrafficClassifier.load(save_path)
            self.assertEqual(loaded.samples_learned, clf.samples_learned)
            pred, _ = loaded.predict_one(x, embedding=emb)
            self.assertEqual(pred, "Streaming")

    def test_fusion_does_not_force_anonymous_udp_443_to_voip_when_online_predicts_streaming(self):
        from ai.resnet_model import extract_deep_embedding
        clf = OnlineTrafficClassifier(n_features=78)
        x_yt = [443.0, 17.0, 500000.0, 200.0, 800.0] + [1200.0] * 73
        t_yt = features_to_tensor(x_yt)
        emb_yt, _, _ = extract_deep_embedding(self.model, t_yt)

        x_chat = [443.0, 6.0, 10000.0, 5.0, 5.0] + [40.0] * 73
        t_chat = features_to_tensor(x_chat)
        emb_chat, _, _ = extract_deep_embedding(self.model, t_chat)

        for _ in range(12):
            clf.learn_one(x_yt, "Streaming", embedding=emb_yt)
            clf.learn_one(x_chat, "chat", embedding=emb_chat)

        # Anonymous QUIC flow (UDP port 443, no domain) -> must NOT blindly become VoIP
        res = parallel_fusion_predict(
            self.model, t_yt, "Unknown", protocol=17, dst_port=443,
            raw_features=x_yt, online_clf=clf
        )
        self.assertEqual(res, "Streaming")

    def test_fusion_teacher_student_learns_from_known_domain(self):
        clf = OnlineTrafficClassifier(n_features=78)
        x_yt = [443.0, 6.0, 500000.0, 100.0, 400.0] + [1000.0] * 73
        t_yt = features_to_tensor(x_yt)
        before = clf.samples_learned
        res = parallel_fusion_predict(
            self.model, t_yt, "rr1---sn-abc.googlevideo.com", protocol=6, dst_port=443,
            raw_features=x_yt, online_clf=clf
        )
        self.assertEqual(res, "Streaming")
        self.assertEqual(clf.samples_learned, before + 1)

    def test_fusion_backwards_compatible_5_args(self):
        x = [443.0, 6.0] + [100.0] * 76
        t = features_to_tensor(x)
        res = parallel_fusion_predict(self.model, t, "www.youtube.com", 6, 443)
        self.assertEqual(res, "Streaming")

    def test_streaming_cdn_rules_recognize_tiktok_fb_video_and_music(self):
        x = [443.0, 6.0] + [100.0] * 76
        t = features_to_tensor(x)
        for domain in [
            "v16-webapp-prime.tiktokcdn.com",
            "video-hkg4-1.xx.fbcdn.net",
            "audio-fa.scdn.co",
            "spotifycdn.com",
            "a128-z3.zmdcdn.me",
            "cf-media.sndcdn.com",
            "stream.nixcdn.com",
        ]:
            with self.subTest(domain=domain):
                self.assertEqual(parallel_fusion_predict(self.model, t, domain, 6, 443), "Streaming")

        # Social photo/feed CDN must NOT be hardcoded as Streaming
        res_feed = parallel_fusion_predict(self.model, t, "scontent.xx.fbcdn.net", 6, 443)
        self.assertNotEqual(res_feed, "Streaming")

    def test_extract_domains_filters_noise_and_picks_streaming_cdn(self):
        from scapy.all import IP, UDP, DNS, DNSQR
        from live_pipeline import extract_domains_from_packets

        def dns_pkt(qname):
            return IP(src="192.168.50.10", dst="8.8.8.8") / UDP(sport=50000, dport=53) / DNS(rd=1, qd=DNSQR(qname=qname))

        noisy_pkts = [
            dns_pkt("www.google.cn"),
            dns_pkt("events-api.soundcloud.com"),
            dns_pkt("log-va.tiktokv.com"),
            dns_pkt("mon.tiktokv.com"),
            dns_pkt("abtest-sg.tiktokv.com"),
        ]
        self.assertEqual(extract_domains_from_packets(noisy_pkts), [])

        mixed_pkts = noisy_pkts + [dns_pkt("v16.tiktokcdn.com")]
        self.assertEqual(extract_domains_from_packets(mixed_pkts), ["v16.tiktokcdn.com"])

    def test_extract_domains_blocks_fb_scontent_instagram_mmp_and_picks_messenger_or_fb_video(self):
        from scapy.all import IP, UDP, DNS, DNSQR
        from live_pipeline import extract_domains_from_packets

        def dns_pkt(qname):
            return IP(src="192.168.50.10", dst="8.8.8.8") / UDP(sport=50000, dport=53) / DNS(rd=1, qd=DNSQR(qname=qname))

        junk_only = [
            dns_pkt("scontent.xx.fbcdn.net"),
            dns_pkt("instagram.fsgn5-22.fna.fbcdn.net"),
            dns_pkt("mmp.shopee.vn"),
        ]
        self.assertEqual(extract_domains_from_packets(junk_only), [])

        messenger_pkts = junk_only + [dns_pkt("mqtt-mini.facebook.com")]
        self.assertEqual(extract_domains_from_packets(messenger_pkts), ["mqtt-mini.facebook.com"])

        fb_video_pkts = junk_only + [dns_pkt("video-hkg4-1.xx.fbcdn.net")]
        self.assertEqual(extract_domains_from_packets(fb_video_pkts), ["video-hkg4-1.xx.fbcdn.net"])

    def test_fusion_mqtt_mini_facebook_is_chat_and_identify_client_ignores_254(self):
        from scapy.all import IP, UDP
        from live_pipeline import identify_client_ip

        x = [443.0, 6.0] + [100.0] * 76
        t = features_to_tensor(x)
        self.assertEqual(parallel_fusion_predict(self.model, t, "mqtt-mini.facebook.com", 6, 443), "chat")

        pkt_254 = IP(src="192.168.99.254", dst="8.8.8.8") / UDP(sport=12345, dport=443)
        self.assertIsNone(identify_client_ip(pkt_254, {"192.168.50.1"}, {"192.168.50.2"}))

        pkt_phone = IP(src="192.168.50.10", dst="192.168.99.254") / UDP(sport=12345, dport=443)
        self.assertEqual(identify_client_ip(pkt_phone, {"192.168.50.1"}, {"192.168.50.2"}), "192.168.50.10")

    def test_chat_noise_blocked_and_clean_chat_domains_recognized(self):
        from scapy.all import IP, UDP, DNS, DNSQR
        from live_pipeline import extract_domains_from_packets

        def dns_pkt(qname):
            return IP(src="192.168.50.10", dst="8.8.8.8") / UDP(sport=50000, dport=53) / DNS(rd=1, qd=DNSQR(qname=qname))

        chat_junk = [
            dns_pkt("graph.facebook.com"),
            dns_pkt("b-graph.facebook.com"),
            dns_pkt("graph.instagram.com"),
            dns_pkt("log.zaloapp.com"),
            dns_pkt("stats.zaloapp.com"),
            dns_pkt("telemetry.discord.com"),
        ]
        self.assertEqual(extract_domains_from_packets(chat_junk), [])

        self.assertEqual(
            extract_domains_from_packets(chat_junk + [dns_pkt("chat-e2ee.facebook.com")]),
            ["chat-e2ee.facebook.com"],
        )
        self.assertEqual(
            extract_domains_from_packets(chat_junk + [dns_pkt("wpa.zaloapp.com")]),
            ["wpa.zaloapp.com"],
        )

        x = [443.0, 6.0] + [100.0] * 76
        t = features_to_tensor(x)
        self.assertEqual(parallel_fusion_predict(self.model, t, "chat-e2ee.facebook.com", 6, 443), "chat")
        self.assertEqual(parallel_fusion_predict(self.model, t, "wpa.zaloapp.com", 6, 443), "chat")

    def test_select_dominant_label_weights_by_packet_count(self):
        from live_pipeline import select_dominant_label

        preds = ["Streaming"] * 60 + ["VoIP"] * 5
        weights = [5.0] * 60 + [600.0] * 5
        dominant, counts = select_dominant_label(preds, weights)
        self.assertEqual(dominant, "VoIP")
        self.assertEqual(counts, {"Streaming": 60, "VoIP": 5})

    def test_extract_domains_does_not_block_mail_drive_meet_google_subdomains(self):
        from scapy.all import IP, UDP, DNS, DNSQR
        from live_pipeline import extract_domains_from_packets

        def dns_pkt(qname):
            return IP(src="192.168.50.10", dst="8.8.8.8") / UDP(sport=50000, dport=53) / DNS(rd=1, qd=DNSQR(qname=qname))

        self.assertEqual(extract_domains_from_packets([dns_pkt("www.google.com"), dns_pkt("www.google.com.vn")]), [])
        self.assertEqual(extract_domains_from_packets([dns_pkt("mail.google.com")]), ["mail.google.com"])
        self.assertEqual(extract_domains_from_packets([dns_pkt("drive.google.com")]), ["drive.google.com"])
        self.assertEqual(extract_domains_from_packets([dns_pkt("meet.google.com")]), ["meet.google.com"])

    def test_fusion_recognizes_inbox_google_and_gmail_as_email(self):
        x = [443.0, 6.0] + [100.0] * 76
        t = features_to_tensor(x)
        self.assertEqual(parallel_fusion_predict(self.model, t, "inbox.google.com", 6, 443), "email")
        self.assertEqual(parallel_fusion_predict(self.model, t, "gmail.com", 6, 443), "email")

    def test_outlook_and_microsoft_domains_not_blocked_while_telemetry_filtered(self):
        from scapy.all import IP, UDP, DNS, DNSQR
        from live_pipeline import extract_domains_from_packets

        def dns_pkt(qname):
            return IP(src="192.168.50.10", dst="8.8.8.8") / UDP(sport=50000, dport=53) / DNS(rd=1, qd=DNSQR(qname=qname))

        ms_junk = [dns_pkt("events.data.microsoft.com"), dns_pkt("mobile.pipe.aria.microsoft.com")]
        self.assertEqual(extract_domains_from_packets(ms_junk), [])
        self.assertEqual(extract_domains_from_packets(ms_junk + [dns_pkt("substrate.office.com")]), ["substrate.office.com"])

        x = [443.0, 6.0] + [100.0] * 76
        t = features_to_tensor(x)
        self.assertEqual(parallel_fusion_predict(self.model, t, "substrate.office.com", 6, 443), "email")
        self.assertEqual(parallel_fusion_predict(self.model, t, "outlook.office365.com", 6, 443), "email")

    def test_online_classifier_uses_mlp_and_warm_start_multi_epoch_learns_all_classes(self):
        import pandas as pd
        from sklearn.neural_network import MLPClassifier
        from ai.resnet_model import extract_deep_embedding

        clf = OnlineTrafficClassifier(n_features=78)
        self.assertIsInstance(clf._model, MLPClassifier)

        with tempfile.TemporaryDirectory() as tmpdir:
            cols = [
                "dst_port", "protocol", "flow_duration", "tot_fwd_pkts", "tot_bwd_pkts",
            ] + [f"f{i}" for i in range(73)]
            rows_stream = []
            rows_chat = []
            # Nonlinear XOR pattern on features 3 & 4 that a linear classifier cannot separate
            for _ in range(15):
                rows_stream.append([443.0, 6.0, 1000.0, 100.0, 100.0] + [10.0] * 73)
                rows_stream.append([443.0, 6.0, 1000.0, 1.0, 1.0] + [10.0] * 73)
                rows_chat.append([443.0, 6.0, 1000.0, 100.0, 1.0] + [10.0] * 73)
                rows_chat.append([443.0, 6.0, 1000.0, 1.0, 100.0] + [10.0] * 73)
            pd.DataFrame(rows_stream, columns=cols).to_csv(os.path.join(tmpdir, "01_Sreaming.csv"), index=False)
            pd.DataFrame(rows_chat, columns=cols).to_csv(os.path.join(tmpdir, "05_Chat.csv"), index=False)

            n = clf.warm_start_from_csv(tmpdir, self.model, features_to_tensor, extract_deep_embedding, epochs=15)
            self.assertEqual(n, 60)
            self.assertEqual(clf.samples_learned, 60)

            hits = 0
            for r in rows_stream:
                emb, _, _ = extract_deep_embedding(self.model, features_to_tensor(r))
                p, _ = clf.predict_one(r, embedding=emb)
                hits += int(p == "Streaming")
            for r in rows_chat:
                emb, _, _ = extract_deep_embedding(self.model, features_to_tensor(r))
                p, _ = clf.predict_one(r, embedding=emb)
                hits += int(p == "chat")
            self.assertGreaterEqual(hits / 60.0, 0.85)


if __name__ == "__main__":
    unittest.main()
