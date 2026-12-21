"""Vẽ lại 2 sơ đồ sạch, đúng bố cục, không clip biên, không ghi '2 luật' hay 'bỏ qua im lặng VPN/rác'."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "charts")
os.makedirs(OUT_DIR, exist_ok=True)


def draw_box(ax, x, y, w, h, title, subtitle="", fc="#eff6ff", ec="#3b82f6", tc="#1e3a8a", sc="#334155", fs_t=10.2, fs_s=8.3):
    box = FancyBboxPatch(
        (x - w / 2, y - h / 2), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.025",
        facecolor=fc, edgecolor=ec, linewidth=1.6, zorder=3,
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(x, y + h * 0.16, title, ha="center", va="center", fontsize=fs_t, fontweight="bold", color=tc, zorder=4)
        ax.text(x, y - h * 0.18, subtitle, ha="center", va="center", fontsize=fs_s, color=sc, zorder=4, linespacing=1.32)
    else:
        ax.text(x, y, title, ha="center", va="center", fontsize=fs_t, fontweight="bold", color=tc, zorder=4)


def arrow(ax, x1, y1, x2, y2, color="#475569", ls="-", label="", lx=None, ly=None):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=6,head_width=4",
        color=color, linewidth=1.5, linestyle=ls, zorder=2,
        mutation_scale=1.1,
    )
    ax.add_patch(arr)
    if label:
        ax.text(
            lx if lx is not None else (x1 + x2) / 2,
            ly if ly is not None else (y1 + y2) / 2,
            label, ha="center", va="center", fontsize=8.3, color="#334155",
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.95), zorder=5,
        )


def make_workflow_diagram():
    fig, ax = plt.subplots(figsize=(9.6, 8.8), dpi=180)
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.02, 1.01)
    ax.axis("off")

    ax.text(0.5, 0.968, "Sơ đồ Kiến trúc & Quy trình Tổng thể Hệ thống", ha="center", va="center",
            fontsize=13.5, fontweight="bold", color="#0f172a")

    draw_box(ax, 0.5, 0.895, 0.72, 0.068,
             "Thiết bị đầu cuối (Client Devices)",
             "Điện thoại  •  Laptop  •  Thiết bị IoT  (DHCP: 192.168.50.10 – 192.168.50.100)",
             fc="#f8fafc", ec="#64748b", tc="#0f172a")
    arrow(ax, 0.5, 0.848, 0.5, 0.808, label="Wi-Fi", lx=0.56, ly=0.828)

    draw_box(ax, 0.5, 0.768, 0.72, 0.064,
             "Router Wi-Fi FPT AX3000CV (AP Mode)",
             "192.168.50.2  •  Kết nối Bridged vào card mạng ens37",
             fc="#f1f5f9", ec="#64748b", tc="#0f172a")
    arrow(ax, 0.5, 0.723, 0.5, 0.683, label="ens37 (Bridged)", lx=0.60, ly=0.703)

    draw_box(ax, 0.5, 0.642, 0.78, 0.066,
             "Ubuntu Gateway (192.168.50.1)",
             "dnsmasq (DHCP/DNS)  •  iptables NAT  •  ens33 → Internet",
             fc="#eef2ff", ec="#6366f1", tc="#312e81")
    arrow(ax, 0.5, 0.596, 0.5, 0.556)

    # Outer box for Network Agent
    agent_bg = FancyBboxPatch((0.06, 0.258), 0.88, 0.292,
                              boxstyle="round,pad=0.01,rounding_size=0.025",
                              facecolor="#f0fdf4", edgecolor="#22c55e", linewidth=1.4, linestyle="--", zorder=1)
    ax.add_patch(agent_bg)
    ax.text(0.5, 0.526, "Network Agent (Chu kỳ 30s, đa thiết bị theo Client IP)",
            ha="center", va="center", fontsize=10.2, fontweight="bold", color="#166534")

    draw_box(ax, 0.265, 0.435, 0.32, 0.095,
             "1. Bắt gói & Tách thiết bị",
             "Scapy (TCP/UDP, tối đa 10k gói)\nPhân tách theo Client IP",
             fc="#eff6ff", ec="#3b82f6", tc="#1e3a8a", fs_t=9.6, fs_s=8.1)
    draw_box(ax, 0.735, 0.435, 0.32, 0.095,
             "2. Tên miền & Luồng",
             "Scapy (DNS/TLS) + tshark (QUIC SNI)\nCICFlowMeter (78 thuộc tính)",
             fc="#fefce8", ec="#eab308", tc="#854d0e", fs_t=9.6, fs_s=8.0)

    arrow(ax, 0.438, 0.435, 0.562, 0.435)
    ax.plot([0.735, 0.735, 0.50], [0.375, 0.358, 0.358], color="#475569", lw=1.5)
    arrow(ax, 0.50, 0.358, 0.50, 0.342)

    draw_box(ax, 0.50, 0.305, 0.80, 0.068,
             "3. Lõi Phân loại Kết hợp & Packet-Weighted Voting",
             "Rule-based + ResNet-18 v2 (32×32×3) + Online MLP  →  5 nhãn: Streaming, VoIP, Chat, Email, File Transfer",
             fc="#dcfce7", ec="#16a34a", tc="#14532d", fs_t=9.6, fs_s=7.9)

    arrow(ax, 0.5, 0.246, 0.5, 0.206, label="HTTP POST /api/v1/save-log", lx=0.66, ly=0.226)

    draw_box(ax, 0.34, 0.162, 0.48, 0.068,
             "Backend Server (FastAPI + Uvicorn)",
             "REST API  •  JWT/bcrypt  •  Phân tích PCAP",
             fc="#f8fafc", ec="#475569", tc="#0f172a", fs_t=9.9)
    draw_box(ax, 0.785, 0.162, 0.25, 0.068,
             "PostgreSQL",
             "users  •  classification_history",
             fc="#f0f9ff", ec="#0284c7", tc="#0c4a6e", fs_t=9.8, fs_s=7.7)
    arrow(ax, 0.592, 0.162, 0.648, 0.162)
    arrow(ax, 0.648, 0.162, 0.592, 0.162)

    arrow(ax, 0.5, 0.116, 0.5, 0.076, label="WebSocket /ws/realtime  &  REST API", lx=0.69, ly=0.096)

    draw_box(ax, 0.5, 0.036, 0.70, 0.062,
             "Frontend Dashboard (ReactJS + Vite)",
             "Live Stream  •  Biểu đồ 5 nhóm hành vi  •  Lịch sử & Xuất CSV  •  Upload PCAP",
             fc="#faf5ff", ec="#9333ea", tc="#581c87", fs_t=9.9, fs_s=8.1)

    out_path = os.path.join(OUT_DIR, "diagram_workflow_system.png")
    fig.tight_layout(pad=0.6)
    fig.savefig(out_path, bbox_inches="tight", facecolor="white", pad_inches=0.18)
    plt.close(fig)
    print("Saved:", out_path)


def make_ai_pipeline_diagram():
    fig, ax = plt.subplots(figsize=(10.2, 9.6), dpi=180)
    ax.set_xlim(0, 1.03)
    ax.set_ylim(-0.02, 1.01)
    ax.axis("off")

    ax.text(0.50, 0.968, "Pipeline Lõi Phân loại Deep-Online Fusion (ResNet-18 32×32×3 v2)",
            ha="center", va="center", fontsize=13.2, fontweight="bold", color="#0f172a")

    draw_box(ax, 0.50, 0.898, 0.56, 0.062,
             "Dữ liệu luồng mạng (5-Tuple Flow)",
             "Đã tách theo Client IP  •  Loại bỏ Src IP / Dst IP / src_port / timestamp",
             fc="#e2e8f0", ec="#64748b", tc="#0f172a", fs_t=10.1, fs_s=8.1)

    ax.plot([0.50, 0.50], [0.855, 0.828], color="#475569", lw=1.5)
    ax.plot([0.21, 0.67], [0.828, 0.828], color="#475569", lw=1.5)
    arrow(ax, 0.21, 0.828, 0.21, 0.795)
    arrow(ax, 0.67, 0.828, 0.67, 0.795)

    # LEFT BRANCH: Rule-Based
    draw_box(ax, 0.21, 0.742, 0.34, 0.088,
             "Trích xuất tên miền & cổng",
             "Scapy (DNS / TLS SNI)\n+ tshark (QUIC UDP/443 SNI)\nLọc theo BLACKLIST đã rà soát",
             fc="#fef9c3", ec="#ca8a04", tc="#713f12", fs_t=9.5, fs_s=7.8)
    arrow(ax, 0.21, 0.686, 0.21, 0.648)
    draw_box(ax, 0.21, 0.602, 0.34, 0.074,
             "Rule-Based Engine (Teacher)",
             "Ánh xạ domain → 5 nhãn\n+ Cổng VoIP UDP (3478, 4200, ≥10000)",
             fc="#fef3c7", ec="#d97706", tc="#78350f", fs_t=9.5, fs_s=7.8)

    # RIGHT BRANCH: CICFlowMeter -> ResNet-18 32x32 v2
    draw_box(ax, 0.67, 0.742, 0.44, 0.088,
             "CICFlowMeter (78 thuộc tính số)",
             "Thời lượng, kích thước gói, IAT, cờ TCP, tốc độ\n(bỏ Src IP, Dst IP, src_port, timestamp)",
             fc="#dbeafe", ec="#2563eb", tc="#1e3a8a", fs_t=9.5, fs_s=7.8)
    arrow(ax, 0.67, 0.686, 0.67, 0.648)

    draw_box(ax, 0.67, 0.594, 0.44, 0.090,
             "Tiền xử lý ảnh 32×32×3 (preprocessor_v2.pkl)",
             "Base-256 (138 cột) → MinMaxScaler [0, 1]\n→ RF 200 cây bù đủ 256 cột → 16×16\n→ np.tile(2×2) → chuẩn hóa ImageNet",
             fc="#eff6ff", ec="#3b82f6", tc="#1e40af", fs_t=9.3, fs_s=7.6)
    arrow(ax, 0.67, 0.537, 0.67, 0.502)

    draw_box(ax, 0.67, 0.456, 0.44, 0.076,
             "ResNet-18 v2 (resnet18_5class_v2.pth)",
             "Tensor (1, 3, 32, 32)  •  conv1 3×3  •  Bỏ MaxPool\nDropout 0.4  •  5 lớp Non-VPN (Pretrained ImageNet)",
             fc="#dbeafe", ec="#1d4ed8", tc="#1e3a8a", fs_t=9.4, fs_s=7.7)

    arrow(ax, 0.67, 0.406, 0.67, 0.372, color="#0d9488", label="512-d", lx=0.725, ly=0.391)

    # 78-d bypass arrow on the right
    ax.plot([0.902, 0.945, 0.945], [0.742, 0.742, 0.332], color="#0d9488", lw=1.4)
    arrow(ax, 0.945, 0.332, 0.865, 0.332, color="#0d9488")
    ax.text(0.968, 0.545, "78 thuộc tính\nsign·ln(1+|x|)", ha="center", va="center", fontsize=7.5, color="#0f766e", rotation=90)

    draw_box(ax, 0.67, 0.332, 0.37, 0.064,
             "Ghép nối đặc trưng (Feature Fusion)",
             "512-d (ResNet-18) + 78 (Thống kê) = 590 chiều",
             fc="#d1fae5", ec="#059669", tc="#064e3b", fs_t=9.3, fs_s=7.8)
    arrow(ax, 0.67, 0.288, 0.67, 0.262)

    # Pseudo-label arrow from Rule-Based to Online MLP
    ax.plot([0.28, 0.28], [0.553, 0.222], color="#d97706", lw=1.4, ls="--")
    arrow(ax, 0.28, 0.222, 0.473, 0.222, color="#d97706", ls="--", label="Nhãn giả (Pseudo-label)", lx=0.378, ly=0.246)

    draw_box(ax, 0.67, 0.222, 0.37, 0.068,
             "Online MLP — Student",
             "StandardScaler + MLP (590 → 128 → 64 → 5)\npartial_fit()  •  Cảnh báo Concept Drift",
             fc="#f3e8ff", ec="#9333ea", tc="#581c87", fs_t=9.4, fs_s=7.7)

    # Inputs into Decision Fusion block
    ax.plot([0.13, 0.13], [0.553, 0.128], color="#d97706", lw=1.5)
    arrow(ax, 0.13, 0.128, 0.195, 0.128, color="#d97706")
    arrow(ax, 0.67, 0.176, 0.67, 0.162, color="#7e22ce")
    ax.plot([0.902, 0.992, 0.992], [0.456, 0.456, 0.128], color="#2563eb", lw=1.3, ls="-.")
    arrow(ax, 0.992, 0.128, 0.805, 0.128, color="#2563eb", ls="-.")

    draw_box(ax, 0.50, 0.122, 0.59, 0.068,
             "Bộ Tổng hợp Kết quả (Decision Fusion)",
             "• Có domain / cổng VoIP rõ → chọn nhãn Rule-based\n• Không có domain → ưu tiên Online MLP, dự phòng ResNet-18 v2",
             fc="#f1f5f9", ec="#475569", tc="#0f172a", fs_t=9.6, fs_s=7.9)

    arrow(ax, 0.50, 0.076, 0.50, 0.058)

    draw_box(ax, 0.50, 0.026, 0.64, 0.054,
             "Packet-Weighted Voting (theo chu kỳ 30s / Client IP)",
             "5 nhóm hành vi: Streaming  •  VoIP  •  Chat  •  Email  •  File Transfer",
             fc="#dcfce7", ec="#16a34a", tc="#14532d", fs_t=9.4, fs_s=8.0)

    out_path = os.path.join(OUT_DIR, "diagram_pipeline_ai_core.png")
    fig.tight_layout(pad=0.6)
    fig.savefig(out_path, bbox_inches="tight", facecolor="white", pad_inches=0.22)
    plt.close(fig)
    print("Saved:", out_path)


if __name__ == "__main__":
    make_workflow_diagram()
    make_ai_pipeline_diagram()
