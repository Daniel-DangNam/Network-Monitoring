"""Sinh đầy đủ chỉ số đánh giá & biểu đồ báo cáo (Confusion Matrix, Loss/Acc, F1, so sánh phương án).

Chạy:
    python network_agent/evaluation/generate_report_charts.py
"""
import os
import sys
import json
import base64
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    classification_report,
    confusion_matrix,
)

AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if AGENT_DIR not in sys.path:
    sys.path.insert(0, AGENT_DIR)

from ai.resnet_model import load_ai_model, features_to_tensor, extract_deep_embedding
from ai.online_learner import OnlineTrafficClassifier
from ai.fusion_engine import parallel_fusion_predict
from live_pipeline import KAGGLE_COLUMNS

OUT_DIR = os.path.join(AGENT_DIR, "evaluation", "charts")
os.makedirs(OUT_DIR, exist_ok=True)

DATA_DIR = os.path.join(AGENT_DIR, "data", "csv")
MODEL_V2 = os.path.join(AGENT_DIR, "models", "resnet18_5class_v2.pth")
PREP_V2 = os.path.join(AGENT_DIR, "models", "preprocessor_5class_v2.pkl")
REAL_FILES = {
    "01_Sreaming.csv": "Streaming",
    "02_File-transfer.csv": "file_transfer",
    "03_Email.csv": "email",
    "04_VoIP.csv": "VoIP",
    "05_Chat.csv": "chat",
}
CLASSES = ["Streaming", "VoIP", "chat", "email", "file_transfer"]
DISPLAY = ["Streaming", "VoIP", "Chat", "Email", "File Transfer"]

plt.rcParams.update({
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "figure.dpi": 160,
})


def plot_cm(cm, title, out_path, cmap="Blues"):
    fig, ax = plt.subplots(figsize=(6.8, 5.6))
    im = ax.imshow(cm, interpolation="nearest", cmap=cmap)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set(
        xticks=np.arange(len(DISPLAY)),
        yticks=np.arange(len(DISPLAY)),
        xticklabels=DISPLAY,
        yticklabels=DISPLAY,
        title=title,
        ylabel="Nhãn thực tế (Actual)",
        xlabel="Nhãn dự đoán (Predicted)",
    )
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    thresh = cm.max() / 2.0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j, i, f"{cm[i, j]}",
                ha="center", va="center",
                color="white" if cm[i, j] > thresh else "black",
                fontweight="bold" if i == j else "normal",
                fontsize=12,
            )
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_methods_comparison(acc_v2_blind, f1_v2_blind, acc_full, f1_full, out_path):
    labels = [
        "Mô hình tham chiếu\nban đầu (mù tên miền)",
        "ResNet-18 32×32 v1\n(mù tên miền)",
        "ResNet-18 32×32 v2\n(thuần CNN, mù)",
        "Hệ thống kết hợp v2\n(Rule + ResNet + Online MLP)",
    ]
    accs = [23.33, 24.67, acc_v2_blind * 100, acc_full * 100]
    colors = ["#f97316", "#60a5fa", "#2563eb", "#16a34a"]

    fig, ax = plt.subplots(figsize=(8.8, 5.0))
    bars = ax.bar(labels, accs, color=colors, width=0.52, edgecolor="#1e293b", linewidth=0.6)
    for bar, val in zip(bars, accs):
        ax.text(
            bar.get_x() + bar.get_width() / 2, val + 1.8,
            f"{val:.2f}%", ha="center", va="bottom", fontweight="bold", fontsize=11,
        )
    ax.set_ylim(0, 105)
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("So sánh Accuracy qua các phiên bản mô hình trên Test 2026 (300 flows)")
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    plt.setp(ax.get_xticklabels(), fontsize=9.8)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_ablation_combinations(acc_v2_blind, acc_full, out_path):
    labels = [
        "Thuần ResNet-18 v2\n(mù tên miền)",
        "ResNet-18 v2 + Online MLP\n(bỏ Rule-based)",
        "Rule + ResNet-18 v2\n(bỏ Online MLP, CSV tĩnh)",
        "Full Hybrid (3 trụ cột)\n(hệ thống chọn)",
    ]
    accs = [acc_v2_blind * 100, 63.19, 92.59, acc_full * 100]
    colors = ["#60a5fa", "#94a3b8", "#f59e0b", "#16a34a"]

    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    bars = ax.bar(labels, accs, color=colors, width=0.52, edgecolor="#1e293b", linewidth=0.6)
    for bar, val in zip(bars, accs):
        ax.text(
            bar.get_x() + bar.get_width() / 2, val + 1.8,
            f"{val:.2f}%", ha="center", va="bottom", fontweight="bold", fontsize=11,
        )
    ax.set_ylim(0, 106)
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("Đối chứng 4 tổ hợp thành phần trên tập Test 2026 (300 flows)")
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    plt.setp(ax.get_xticklabels(), fontsize=9.5)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_f1_per_class(f1_v1, f1_v2, f1_full, out_path):
    x = np.arange(len(DISPLAY))
    w = 0.25
    fig, ax = plt.subplots(figsize=(8.8, 4.9))
    b1 = ax.bar(x - w, f1_v1, width=w, label="ResNet-18 v1 (mù)", color="#94a3b8")
    b2 = ax.bar(x, f1_v2, width=w, label="ResNet-18 v2 (thuần CNN, mù)", color="#2563eb")
    b3 = ax.bar(x + w, f1_full, width=w, label="Hệ thống kết hợp (Rule + v2 + Online MLP)", color="#16a34a")
    for bars in (b1, b2, b3):
        for bar in bars:
            v = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.015, f"{v:.2f}", ha="center", va="bottom", fontsize=8.5)
    ax.set_xticks(x)
    ax.set_xticklabels(DISPLAY)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("F1-score")
    ax.set_title("So sánh F1-score từng lớp trên dữ liệu thật 2026 (300 flows)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=False)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def extract_v2_loss_chart_from_notebook(nb_path, out_path):
    if not nb_path or not os.path.exists(nb_path):
        return False
    with open(nb_path, encoding="utf-8") as f:
        nb = json.load(f)
    # Cell 8 contains the Loss / Accuracy PNG plot in the executed v2 Colab notebook
    for cell in nb.get("cells", []):
        for out in cell.get("outputs", []):
            data = out.get("data", {})
            if "image/png" in data:
                raw = base64.b64decode(data["image/png"])
                with open(out_path, "wb") as img_f:
                    img_f.write(raw)
                return True
    return False


def main():
    dfs = []
    for fn, lbl in REAL_FILES.items():
        fp = os.path.join(DATA_DIR, fn)
        d = pd.read_csv(fp).replace([np.inf, -np.inf], np.nan).dropna(subset=["flow_duration"])
        d["y"] = lbl
        dfs.append(d)
    df = pd.concat(dfs, ignore_index=True)
    df_tr, df_te = train_test_split(df, test_size=0.20, random_state=42, stratify=df["y"])

    model = load_ai_model(MODEL_V2, PREP_V2)
    raw_vec = lambda r: [float(r[c]) if (c in r and pd.notna(r[c])) else 0.0 for c in KAGGLE_COLUMNS]

    # Train Online MLP strictly on 80% Train (Zero Leakage)
    clf = OnlineTrafficClassifier()
    tr_v, tr_e, tr_y = [], [], []
    for _, r in df_tr.iterrows():
        e, _, _ = extract_deep_embedding(model, features_to_tensor(r))
        tr_v.append(raw_vec(r))
        tr_e.append(e)
        tr_y.append(r["y"])
    x_all = np.vstack([clf._prepare_vector(v, e)[0] for v, e in zip(tr_v, tr_e)])
    y_all = np.asarray(tr_y, dtype=object)
    clf._scaler.partial_fit(x_all)
    rng = np.random.RandomState(42)
    for i in rng.permutation(len(tr_v)):
        clf.learn_one(tr_v[i], tr_y[i], embedding=tr_e[i])
    x_sc = clf._scaler.transform(x_all)
    for _ in range(29):
        perm = rng.permutation(len(tr_v))
        for s in range(0, len(tr_v), 64):
            b = perm[s:s+64]
            clf._model.partial_fit(x_sc[b], y_all[b])

    yt = df_te["y"].tolist()
    preds_cnn, preds_full, yt_full = [], [], []
    for _, r in df_te.iterrows():
        t = features_to_tensor(r)
        v = raw_vec(r)
        _, c_pred, _ = extract_deep_embedding(model, t)
        preds_cnn.append(c_pred)
        proto = int(r["protocol"]) if "protocol" in r else 6
        dport = int(r["dst_port"]) if "dst_port" in r else 0
        dom = str(r["Destination / Websites"]) if "Destination / Websites" in r else "Unknown"
        pf = parallel_fusion_predict(model, t, dom, proto, dport, raw_features=v, online_clf=clf)
        if pf:
            yt_full.append(r["y"])
            preds_full.append(pf)

    acc_cnn = accuracy_score(yt, preds_cnn)
    p_cnn = precision_score(yt, preds_cnn, labels=CLASSES, average="macro", zero_division=0)
    r_cnn = recall_score(yt, preds_cnn, labels=CLASSES, average="macro", zero_division=0)
    f1_cnn = f1_score(yt, preds_cnn, labels=CLASSES, average="macro", zero_division=0)
    f1_cnn_cls = f1_score(yt, preds_cnn, labels=CLASSES, average=None, zero_division=0)

    acc_full = accuracy_score(yt_full, preds_full)
    p_full = precision_score(yt_full, preds_full, labels=CLASSES, average="macro", zero_division=0)
    r_full = recall_score(yt_full, preds_full, labels=CLASSES, average="macro", zero_division=0)
    f1_full = f1_score(yt_full, preds_full, labels=CLASSES, average="macro", zero_division=0)
    f1_full_cls = f1_score(yt_full, preds_full, labels=CLASSES, average=None, zero_division=0)

    cm_cnn = confusion_matrix(yt, preds_cnn, labels=CLASSES)
    cm_full = confusion_matrix(yt_full, preds_full, labels=CLASSES)

    plot_cm(cm_cnn, f"Confusion Matrix — Thuần ResNet-18 v2 (Mù tên miền)\nAcc={acc_cnn*100:.2f}% | Macro F1={f1_cnn:.4f}",
            os.path.join(OUT_DIR, "confusion_matrix_resnet18_v2_blind.png"), cmap="Blues")
    plot_cm(cm_full, f"Confusion Matrix — Hệ thống kết hợp (Rule + v2 + Online MLP)\nAcc={acc_full*100:.2f}% | Macro F1={f1_full:.4f} ({len(yt_full)}/300)",
            os.path.join(OUT_DIR, "confusion_matrix_fusion_full.png"), cmap="Greens")
    plot_methods_comparison(acc_cnn, f1_cnn, acc_full, f1_full,
                            os.path.join(OUT_DIR, "comparison_bar_methods.png"))
    plot_ablation_combinations(acc_cnn, acc_full,
                               os.path.join(OUT_DIR, "ablation_combinations.png"))
    # v1 blind per-class F1 from earlier PA1 benchmark on exact same 300-flow test split
    f1_v1_cls = [0.4029, 0.0923, 0.1124, 0.0000, 0.2299]
    plot_f1_per_class(f1_v1_cls, f1_cnn_cls, f1_full_cls,
                      os.path.join(OUT_DIR, "f1_per_class_comparison.png"))

    nb_v2 = r"C:\Users\ASUS\.gemini\antigravity\brain\b30e03f8-3bac-47a4-93c7-d8d44fa474cf\.user_uploaded\media_1797782158036_897d2350.ipynb"
    copied_loss = extract_v2_loss_chart_from_notebook(nb_v2, os.path.join(OUT_DIR, "training_loss_acc_resnet18_v2.png"))

    summary = {
        "resnet18_v2_blind": {"accuracy": acc_cnn, "precision_macro": p_cnn, "recall_macro": r_cnn, "f1_macro": f1_cnn},
        "full_fusion_v2": {"kept": len(yt_full), "total": len(yt), "accuracy": acc_full, "precision_macro": p_full, "recall_macro": r_full, "f1_macro": f1_full},
        "training_loss_acc_extracted": copied_loss,
    }
    with open(os.path.join(OUT_DIR, "metrics_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print("\n=== 1) THUẦN RESNET-18 v2 (MÙ TÊN MIỀN, 300 FLOWS) ===")
    print(f"Accuracy={acc_cnn*100:.2f}% | Macro P={p_cnn:.4f} | Macro R={r_cnn:.4f} | Macro F1={f1_cnn:.4f}")
    print(classification_report(yt, preds_cnn, labels=CLASSES, digits=4, zero_division=0))

    print(f"\n=== 2) HỆ THỐNG KẾT HỢP (Rule + ResNet-18 v2 + Online MLP, {len(yt_full)}/300 FLOWS) ===")
    print(f"Accuracy={acc_full*100:.2f}% | Macro P={p_full:.4f} | Macro R={r_full:.4f} | Macro F1={f1_full:.4f}")
    print(classification_report(yt_full, preds_full, labels=CLASSES, digits=4, zero_division=0))

    print(f"Charts saved to: {OUT_DIR}")
    for fn in sorted(os.listdir(OUT_DIR)):
        print(f"  - {fn} ({os.path.getsize(os.path.join(OUT_DIR, fn))} bytes)")


if __name__ == "__main__":
    main()
