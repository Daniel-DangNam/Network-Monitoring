import os
import pickle
import warnings
import torch
import torch.nn as nn
import torchvision.models as models
import numpy as np

_ACTIVE_PREPROCESSOR = None


def _prepare_preprocessor(raw_bundle: dict) -> dict:
    """Chuyển MinMaxScaler sang mảng NumPy thuần để inference nhanh và không lệ thuộc phiên bản sklearn."""
    scaler = raw_bundle["scaler"]
    data_min = np.asarray(scaler.data_min_, dtype=np.float64)
    data_range = np.asarray(scaler.data_range_, dtype=np.float64)
    safe_range = np.where(data_range == 0.0, 1.0, data_range)
    return {
        "raw_cols": list(raw_bundle["raw_cols"]),
        "b256_spec": dict(raw_bundle["b256_spec"]),
        "col_order_idx": np.asarray(raw_bundle["col_order_idx"], dtype=np.int64),
        "classes": list(raw_bundle["classes"]),
        "data_min": data_min,
        "safe_range": safe_range,
        "imagenet_mean": np.asarray(raw_bundle.get("imagenet_mean", [0.485, 0.456, 0.406]), dtype=np.float32).reshape(3, 1, 1),
        "imagenet_std": np.asarray(raw_bundle.get("imagenet_std", [0.229, 0.224, 0.225]), dtype=np.float32).reshape(3, 1, 1),
    }


def _find_default_preprocessor(model_path: str) -> str | None:
    model_dir = os.path.dirname(os.path.abspath(model_path))
    stem = os.path.splitext(os.path.basename(model_path))[0]
    mapped = stem.replace("resnet18_", "preprocessor_") + ".pkl"
    candidates = [
        os.path.join(model_dir, mapped),
        os.path.join(model_dir, "models", mapped),
        os.path.join(model_dir, "preprocessor_5class_v3.pkl"),
        os.path.join(model_dir, "preprocessor_5class_v2.pkl"),
        os.path.join(model_dir, "preprocessor_5class_clean.pkl"),
        os.path.join(model_dir, "models", "preprocessor_5class_v3.pkl"),
        os.path.join(model_dir, "models", "preprocessor_5class_v2.pkl"),
        os.path.join(model_dir, "models", "preprocessor_5class_clean.pkl"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def load_ai_model(model_path, preprocessor_path=None):
    global _ACTIVE_PREPROCESSOR
    print(f"[AI] Đang nạp cấu trúc ResNet-18 từ {model_path}...")
    checkpoint = torch.load(model_path, map_location=torch.device("cpu"))
    is_meta = isinstance(checkpoint, dict) and "model_state_dict" in checkpoint
    state_dict = checkpoint["model_state_dict"] if is_meta else checkpoint

    arch = checkpoint.get("arch") if is_meta else None
    num_classes = int(checkpoint.get("num_classes", 11)) if is_meta else 11
    dropout_p = float(checkpoint.get("dropout", 0.4 if arch == "resnet18_cifar10" else 0.5)) if is_meta else 0.5
    classes = list(checkpoint["classes"]) if (is_meta and "classes" in checkpoint) else None

    if "fc.1.weight" in state_dict:
        num_classes = int(state_dict["fc.1.weight"].shape[0])

    model = models.resnet18(weights=None)
    model.conv1 = nn.Conv2d(3, 64, kernel_size=3, stride=1, padding=1, bias=False)
    if arch == "resnet18_cifar10" or num_classes == 5:
        model.maxpool = nn.Identity()

    num_ftrs = model.fc.in_features
    model.fc = nn.Sequential(
        nn.Dropout(dropout_p),
        nn.Linear(num_ftrs, num_classes),
    )
    model.load_state_dict(state_dict)
    model.eval()

    # Tự động nạp preprocessor_5class_clean.pkl nếu là model 32x32 mới
    prep = None
    prep_file = preprocessor_path or (_find_default_preprocessor(model_path) if (arch == "resnet18_cifar10" or num_classes == 5) else None)
    if prep_file and os.path.exists(prep_file):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with open(prep_file, "rb") as f:
                prep = _prepare_preprocessor(pickle.load(f))
        _ACTIVE_PREPROCESSOR = prep
        if classes is None:
            classes = prep["classes"]
        print(f"[AI] Đã nạp pipeline 32x32 (base-256 + MinMax + RF 256 cột) từ {prep_file} ({len(classes)} lớp: {classes})")
    else:
        _ACTIVE_PREPROCESSOR = None

    model._classes = classes
    model._preprocessor = prep
    return model


def _row_to_feature_dict(features_input, raw_cols: list[str]) -> dict[str, float]:
    if isinstance(features_input, dict):
        return features_input
    if hasattr(features_input, "to_dict"):
        return features_input.to_dict()
    # Fallback nếu truyền list theo thứ tự raw_cols hoặc KAGGLE_COLUMNS
    vals = list(features_input)
    if len(vals) == len(raw_cols):
        return {c: vals[i] for i, c in enumerate(raw_cols)}
    try:
        from live_pipeline import KAGGLE_COLUMNS
    except ImportError:
        try:
            from network_agent.live_pipeline import KAGGLE_COLUMNS
        except ImportError:
            KAGGLE_COLUMNS = raw_cols
    mapped = {}
    for i, col in enumerate(KAGGLE_COLUMNS):
        if i < len(vals) and col not in mapped:
            mapped[col] = vals[i]
    return mapped


def features_to_tensor(features_input, preprocessor=None):
    prep = preprocessor if preprocessor is not None else _ACTIVE_PREPROCESSOR
    if prep is not None:
        row_map = _row_to_feature_dict(features_input, prep["raw_cols"])
        b256_vals = []
        b256_spec = prep["b256_spec"]
        for col in prep["raw_cols"]:
            raw_v = row_map.get(col, 0.0)
            try:
                v = float(raw_v)
            except (TypeError, ValueError):
                v = 0.0
            if not np.isfinite(v):
                v = 0.0
            n_digits = b256_spec[col]
            if n_digits > 0:
                v_int = int(np.clip(v, 0.0, float(256**n_digits - 1)))
                for d in range(n_digits):
                    b256_vals.append(float((v_int // (256**d)) % 256))
            else:
                b256_vals.append(v)

        arr = np.asarray(b256_vals, dtype=np.float64)
        scaled = np.clip((arr - prep["data_min"]) / prep["safe_range"], 0.0, 1.0).astype(np.float32)
        img_16 = scaled[prep["col_order_idx"]].reshape(16, 16)
        img_32 = np.tile(img_16, (2, 2))
        img_rgb = np.stack([img_32, img_32, img_32], axis=0)
        img_norm = (img_rgb - prep["imagenet_mean"]) / prep["imagenet_std"]
        return torch.from_numpy(img_norm[None, ...]).float()

    # Fallback cho model 11 lớp 9x9 cũ
    features_81 = list(features_input.values()) if isinstance(features_input, dict) else (
        features_input.tolist() if hasattr(features_input, "tolist") else list(features_input)
    )
    if len(features_81) < 81:
        features_81.extend([0.0] * (81 - len(features_81)))
    elif len(features_81) > 81:
        features_81 = features_81[:81]

    arr = np.array(features_81, dtype=np.float32)
    arr = np.nan_to_num(arr, nan=0.0, posinf=1.0, neginf=0.0)
    arr_min, arr_max = np.min(arr), np.max(arr)
    arr_normalized = (arr - arr_min) / (arr_max - arr_min) if arr_max != arr_min else (arr - arr_min)
    image_9x9 = arr_normalized.reshape(9, 9)
    image_rgb = np.stack([image_9x9, image_9x9, image_9x9], axis=0)
    return torch.tensor(np.expand_dims(image_rgb, axis=0), dtype=torch.float32)


def extract_deep_embedding(model, tensor_input):
    """Chạy ResNet-18 một lượt duy nhất: trả về (embedding 512 chiều, nhãn dự đoán, độ tự tin)."""
    classes = getattr(model, "_classes", None)
    if not classes:
        try:
            from ai.rules import CLASS_NAMES
        except ImportError:
            from network_agent.ai.rules import CLASS_NAMES
        classes = CLASS_NAMES

    with torch.no_grad():
        x = model.conv1(tensor_input)
        x = model.bn1(x)
        x = model.relu(x)
        x = model.maxpool(x)
        x = model.layer1(x)
        x = model.layer2(x)
        x = model.layer3(x)
        x = model.layer4(x)
        pooled = model.avgpool(x)
        flat = torch.flatten(pooled, 1)
        logits = model.fc(flat)
        probs = torch.softmax(logits, dim=1)
        conf, idx = torch.max(probs, 1)

    return flat.squeeze(0).cpu().numpy().astype(np.float64), classes[idx.item()], float(conf.item())
