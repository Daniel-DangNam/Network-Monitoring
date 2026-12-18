import os
import pickle
from collections import deque
import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

TARGET_CLASSES = ["Streaming", "VoIP", "chat", "email", "file_transfer"]


class OnlineTrafficClassifier:
    """
    Deep-Online Machine Learning Classifier: kết hợp 512-d Deep Embedding từ
    model_final_Application_Label.pth (ResNet-18) và đặc trưng thống kê log1p,
    học gia tăng qua partial_fit và tự lưu trạng thái.
    """

    def __init__(self, n_features: int = 78, embedding_dim: int = 512):
        self.n_features = n_features
        self.embedding_dim = embedding_dim
        self.classes_ = list(TARGET_CLASSES)
        self._scaler = StandardScaler()
        self._model = MLPClassifier(
            hidden_layer_sizes=(128, 64),
            activation="relu",
            alpha=1e-2,
            learning_rate_init=1e-3,
            random_state=42,
        )
        self.is_fitted = False
        self.samples_learned = 0
        self._seen_classes: set[str] = set()
        # shortcut: sliding-window drift check without river; upgrade to river.drift.ADWIN when river is installed on VM
        self._recent_hits: deque[int] = deque(maxlen=40)
        self._total_hits = 0
        self._total_eval = 0
        self.drift_detected = False
        # Balanced Experience Replay buffer (tối đa 50 mẫu/lớp chống quên lớp cũ khi chạy 1 app lâu)
        self._replay_buffer: dict[str, deque] = {c: deque(maxlen=50) for c in TARGET_CLASSES}
        self._rng = np.random.RandomState(42)

    def _prepare_vector(self, features, embedding=None) -> np.ndarray:
        arr = np.asarray(features, dtype=np.float64).ravel()
        if arr.size < self.n_features:
            arr = np.pad(arr, (0, self.n_features - arr.size))
        elif arr.size > self.n_features:
            arr = arr[: self.n_features]
        arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
        x_log = np.sign(arr) * np.log1p(np.abs(arr))

        if embedding is None:
            emb = np.zeros(self.embedding_dim, dtype=np.float64)
        else:
            emb = np.asarray(embedding, dtype=np.float64).ravel()
            if emb.size < self.embedding_dim:
                emb = np.pad(emb, (0, self.embedding_dim - emb.size))
            elif emb.size > self.embedding_dim:
                emb = emb[: self.embedding_dim]
            emb = np.nan_to_num(emb, nan=0.0, posinf=0.0, neginf=0.0)

        return np.concatenate([emb, x_log]).reshape(1, -1)

    @property
    def prequential_accuracy(self) -> float:
        return (self._total_hits / self._total_eval) if self._total_eval > 0 else 0.0

    def learn_one(self, features, label: str, embedding=None):
        """Test-then-train một mẫu dữ liệu luồng mạng mới (Incremental Fit)."""
        if label not in self.classes_:
            return
        x_raw = self._prepare_vector(features, embedding)

        # Prequential evaluation (đo trước khi học)
        if self.is_fitted:
            pred, _ = self.predict_one(features, embedding=embedding)
            hit = 1 if pred == label else 0
            self._recent_hits.append(hit)
            self._total_hits += hit
            self._total_eval += 1
            if len(self._recent_hits) >= 20:
                recent_acc = sum(self._recent_hits) / len(self._recent_hits)
                self.drift_detected = (self.prequential_accuracy - recent_acc) > 0.15

        self._scaler.partial_fit(x_raw)

        # Khởi tạo an toàn nếu nạp từ checkpoint cũ chưa có replay buffer
        if not hasattr(self, "_replay_buffer") or not isinstance(self._replay_buffer, dict):
            self._replay_buffer = {c: deque(maxlen=50) for c in self.classes_}
        if not hasattr(self, "_rng"):
            self._rng = np.random.RandomState(42)

        # Ghép mẫu mới với 1 mẫu đại diện từ mỗi lớp khác (Balanced Experience Replay)
        batch_x = [x_raw[0]]
        batch_y = [label]
        for other_c in self.classes_:
            if other_c == label:
                continue
            buf = self._replay_buffer.get(other_c)
            if buf:
                pick = buf[int(self._rng.randint(0, len(buf)))]
                batch_x.append(pick)
                batch_y.append(other_c)

        x_sc = self._scaler.transform(np.vstack(batch_x))
        if not self.is_fitted:
            self._model.partial_fit(x_sc, batch_y, classes=self.classes_)
            self.is_fitted = True
        else:
            self._model.partial_fit(x_sc, batch_y)
        self._replay_buffer[label].append(x_raw[0])
        self._seen_classes.update(batch_y)
        self.samples_learned += 1

    def predict_one(self, features, embedding=None) -> tuple[str, float]:
        """Dự đoán nhãn và độ tự tin từ vector đặc trưng + Deep Embedding."""
        if not self.is_fitted or not self._seen_classes:
            return ("Unknown", 0.0)
        x_raw = self._prepare_vector(features, embedding)
        x_sc = self._scaler.transform(x_raw)
        try:
            probs = np.asarray(self._model.predict_proba(x_sc)[0], dtype=np.float64).ravel()
            if probs.size == len(self.classes_):
                masked = np.array(
                    [probs[i] if self.classes_[i] in self._seen_classes else 0.0 for i in range(len(self.classes_))],
                    dtype=np.float64,
                )
                total_p = float(np.sum(masked))
                if total_p > 0.0:
                    masked /= total_p
                    max_idx = int(np.argmax(masked))
                    return (self.classes_[max_idx], float(masked[max_idx]))
            max_idx = int(np.argmax(probs))
            return (self.classes_[max_idx], float(probs[max_idx]))
        except Exception:
            pred = self._model.predict(x_sc)[0]
            return (str(pred), 0.5)

    def warm_start_from_csv(self, csv_dir: str, resnet_model, features_to_tensor_fn, extract_embedding_fn, epochs: int = 30) -> int:
        """Khởi động ấm đa vòng từ các tệp CSV mẫu đã gắn nhãn thực tế trong data/csv/."""
        import pandas as pd

        files_map = {
            "01_Sreaming.csv": "Streaming",
            "02_File-transfer.csv": "file_transfer",
            "03_Email.csv": "email",
            "04_VoIP.csv": "VoIP",
            "05_Chat.csv": "chat",
        }
        vectors = []
        raw_vecs = []
        labels = []
        for fname, label in files_map.items():
            fp = os.path.join(csv_dir, fname)
            if not os.path.exists(fp):
                continue
            df = pd.read_csv(fp).replace([np.inf, -np.inf], np.nan).dropna(subset=["flow_duration"])
            num_cols = [c for c in df.columns if c not in ["Destination / Websites", "AI_Prediction", "Client_IP"]]
            for _, row in df.iterrows():
                vec = [float(row[c]) if pd.notna(row[c]) else 0.0 for c in num_cols]
                emb, _, _ = extract_embedding_fn(resnet_model, features_to_tensor_fn(vec))
                vectors.append(self._prepare_vector(vec, emb)[0])
                raw_vecs.append((vec, emb))
                labels.append(label)

        if not vectors:
            return 0

        x_all = np.vstack(vectors)
        y_all = np.asarray(labels, dtype=object)
        # Ổn định mean/std của StandardScaler trước khi học để tránh quên các mẫu đầu
        self._scaler.partial_fit(x_all)

        rng = np.random.RandomState(42)
        for idx in rng.permutation(len(vectors)):
            vec, emb = raw_vecs[idx]
            self.learn_one(vec, labels[idx], embedding=emb)

        if epochs > 1:
            x_sc = self._scaler.transform(x_all)
            batch_size = 64
            for _ in range(epochs - 1):
                perm = rng.permutation(len(vectors))
                for start in range(0, len(vectors), batch_size):
                    b_idx = perm[start : start + batch_size]
                    self._model.partial_fit(x_sc[b_idx], y_all[b_idx])
        return len(vectors)

    def save(self, path: str):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(self, f)

    @classmethod
    def load(cls, path: str) -> "OnlineTrafficClassifier":
        with open(path, "rb") as f:
            obj = pickle.load(f)
        if not isinstance(obj, cls):
            raise TypeError("Invalid online classifier checkpoint")
        return obj


_default_classifier = None


def get_online_classifier(state_path: str | None = None) -> OnlineTrafficClassifier:
    global _default_classifier
    if _default_classifier is None:
        if state_path and os.path.exists(state_path):
            try:
                _default_classifier = OnlineTrafficClassifier.load(state_path)
                print(f"[Online ML] Đã nạp trạng thái đã học ({_default_classifier.samples_learned} mẫu) từ {state_path}")
                return _default_classifier
            except Exception as e:
                print(f"[Online ML] Không thể nạp trạng thái cũ ({e}), khởi tạo mới.")
        _default_classifier = OnlineTrafficClassifier()
    return _default_classifier
