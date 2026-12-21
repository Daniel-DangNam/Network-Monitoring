"""Vẽ lại 2 sơ đồ chuẩn theo kiến trúc thực tế mới nhất (commit 580cc41):
1. diagram_workflow_system.png   (thay Hình 3.1)
2. diagram_pipeline_ai_core.png  (thay Hình 3.2)
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT_DIR, exist_ok=True)


def draw_box(ax, x, y, w, h, title, subtitle="", fc="#eff6ff", ec="#3b82f6", tc="#1e3a8a", sc="#334155", fs_t=10.5, fs_s=8.8):
    box = FancyBboxPatch(
        (x - w / 2, y - h / 2), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=fc, edgecolor=ec, linewidth=1.6, zorder=3,
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(x, y + h * 0.14, title, ha="center", va="center", fontsize=fs_t, fontweight="bold", color=tc, zorder=4)
        ax.text(x, y - h * 0.20, subtitle, ha="center", va="center", fontsize=fs_s, color=sc, zorder=4, linespacing=1.25)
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
            label, ha="center", va="center", fontsize=8.5, color="#334155",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9), zorder=5,
        )


def make_workflow_diagram():
    fig, ax = plt.subplots(figsize=(9.2, 8.2), dpi=180)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "Sơ đồ Kiến trúc & Quy trình Tổng thể Hệ thống", ha="center", va="center",
            fontsize=13.5, fontweight="bold", color="#0f172a")

    draw_box(ax, 0.5, 0.885, 0.68, 0.075,
             "Thiết bị đầu cuối (Client Devices)",
             "Điện thoại  •  Laptop  •  Thiết bị IoT  (DHCP: 192.168.50.10 – 192.168.50.100)",
             fc="#f8fafc", ec="#64748b", tc="#0f172a")

    arrow(ax, 0.5, 0.845, 0.5, 0.805, label="Wi-Fi", lx=0.55)

    draw_box(ax, 0.5, 0.765, 0.68, 0.068,
             "Router Wi-Fi FPT AX3000CV (AP Mode)",
             "192.168.50.2  •  Kết nối Bridged vào card mạng ens37",
             fc="#f1f5f9", ec="#64748b", tc="#0f172a")

    arrow(ax, 0.5, 0.728, 0.5, 0.688, label="ens37 (Bridged)", lx=0.59)

    draw_box(ax, 0.5, 0.648, 0.76, 0.072,
             "Ubuntu Gateway (192.168.50.1)",
             "dnsmasq (DHCP/DNS)  •  iptables NAT  •  ens33 → Internet",
             fc="#eef2ff", ec="#6366f1", tc="#312e81")

    arrow(ax, 0.5, 0.608, 0.5, 0.562)

    # Outer box for Network Agent
    agent_bg = FancyBboxPatch((0.08, 0.27), 0.84, 0.285,
                              boxstyle="round,pad=0.01,rounding_size=0.025",
                              facecolor="#f0fdf4", edgecolor="#22c55e", linewidth=1.4, linestyle="--", zorder=1)
    ax.add_patch(agent_bg)
    ax.text(0.5, 0.535, "Network Agent (Chu kỳ 30s, đa thiết bị theo Client IP)",
            ha="center", va="center", fontsize=10.2, fontweight="bold", color="#166534")

    draw_box(ax, 0.26, 0.445, 0.30, 0.095,
             "1. Bắt gói & Tách thiết bị",
             "Scapy (TCP/UDP, tối đa 10k gói)\nLọc theo Client IP",
             fc="#eff6ff", ec="#3b82f6", tc="#1e3a8a", fs_t=9.6, fs_s=8.2)
    draw_box(ax, 0.74, 0.445, 0.30, 0.095,
             "2. Tên miền & Luồng",
             "Scapy (DNS/TLS) + tshark (QUIC SNI)\nCICFlowMeter (78 thuộc tính)",
             fc="#fefce8", ec="#eab308", tc="#854d0e", fs_t=9.6, fs_s=8.0)

    arrow(ax, 0.415, 0.445, 0.585, 0.445)
    arrow(ax, 0.74, 0.395, 0.74, 0.365)
    arrow(ax, 0.74, 0.365, 0.50, 0.365)
    arrow(ax, 0.50, 0.365, 0.50, 0.355)

    draw_box(ax, 0.50, 0.322, 0.78, 0.072,
             "3. Lõi Phân loại Lai (2 luật) & Packet-Weighted Voting",
             "Rule-based + ResNet-18 v2 (32×32×3) + Online MLP  →  5 nhãn sạch (bỏ qua im lặng VPN/rác)",
             fc="#dcfce7", ec="#16a34a", tc="#14532d", fs_t=9.7, fs_s=8.0)

    arrow(ax, 0.5, 0.268, 0.5, 0.222, label="HTTP POST /api/v1/save-log", lx=0.65)

    draw_box(ax, 0.36, 0.175, 0.46, 0.075,
             "Backend Server (FastAPI + Uvicorn)",
             "REST API  •  JWT/bcrypt  •  Phân tích PCAP",
             fc="#f8fafc", ec="#475569", tc="#0f172a", fs_t=10.0)
    draw_box(ax, 0.77, 0.175, 0.24, 0.075,
             "PostgreSQL",
             "users  •  classification_history",
             fc="#f0f9ff", ec="#0284c7", tc="#0c4a6e", fs_t=9.8, fs_s=7.8)
    arrow(ax, 0.595, 0.175, 0.648, 0.175)
    arrow(ax, 0.648, 0.175, 0.595, 0.175)

    arrow(ax, 0.5, 0.135, 0.5, 0.095, label="WebSocket /ws/realtime  &  REST API", lx=0.69)

    draw_box(ax, 0.5, 0.055, 0.64, 0.068,
             "Frontend Dashboard (ReactJS + Vite)",
             "Live Stream  •  Biểu đồ 5 nhãn sạch  •  Lịch sử & Xuất CSV  •  Upload PCAP",
             fc="#faf5ff", ec="#9333ea", tc="#581c87", fs_t=10.0, fs_s=8.2)

    out_path = os.path.join(OUT_DIR, "diagram_workflow_system.png")
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved:", out_path)


def make_ai_pipeline_diagram():
    fig, ax = plt.subplots(figsize=(9.6, 8.8), dpi=180)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.96, "Pipeline Lõi Phân loại Deep-Online Fusion (ResNet-18 32×32×3 v2)",
            ha="center", va="center", fontsize=13.0, fontweight="bold", color="#0f172a")

    draw_box(ax, 0.5, 0.89, 0.54, 0.065,
             "Dữ liệu luồng mạng (5-Tuple Flow)",
             "Đã tách theo Client IP  •  Không dùng Src IP / Dst IP / src_port",
             fc="#e2e8f0", ec="#64748b", tc="#0f172a", fs_t=10.2, fs_s=8.2)

    # Split to 2 main branches
    ax.plot([0.5, 0.5], [0.855, 0.825], color="#475569", lw=1.5)
    ax.plot([0.21, 0.68], [0.825, 0.825], color="#475569", lw=1.5)
    arrow(ax, 0.21, 0.825, 0.21, 0.79)
    arrow(ax, 0.68, 0.825, 0.68, 0.79)

    # LEFT BRANCH: Rule-Based
    draw_box(ax, 0.21, 0.745, 0.34, 0.085,
             "Trích xuất tên miền & cổng",
             "Scapy (DNS / TLS SNI)\n+ tshark (QUIC UDP/443 SNI)\nĐã lọc sạch BLACKLIST",
             fc="#fef9c3", ec="#ca8a04", tc="#713f12", fs_t=9.6, fs_s=7.9)
    arrow(ax, 0.21, 0.70, 0.21, 0.655)
    draw_box(ax, 0.21, 0.615, 0.34, 0.075,
             "Rule-Based Engine (Teacher)",
             "Ánh xạ domain → 5 nhãn\n+ Cổng VoIP UDP (3478, 4200, ≥10000)",
             fc="#fef3c7", ec="#d97706", tc="#78350f", fs_t=9.6, fs_s=7.9)

    # RIGHT BRANCH: CICFlowMeter -> ResNet-18 32x32 v2
    draw_box(ax, 0.68, 0.745, 0.44, 0.085,
             "CICFlowMeter (78 thuộc tính số)",
             "Thời lượng, kích thước gói, IAT, cờ TCP, tốc độ\n(bỏ Src IP, Dst IP, src_port, timestamp)",
             fc="#dbeafe", ec="#2563eb", tc="#1e3a8a", fs_t=9.6, fs_s=7.9)
    arrow(ax, 0.68, 0.70, 0.68, 0.655)

    draw_box(ax, 0.68, 0.605, 0.44, 0.092,
             "Tiền xử lý ảnh 32×32×3 (preprocessor_v2.pkl)",
             "Base-256 (138 cột) → MinMaxScaler [0, 1]\n→ RF 200 cây bù đủ 256 cột → 16×16\n→ np.tile(2×2) → chuẩn hóa ImageNet",
             fc="#eff6ff", ec="#3b82f6", tc="#1e40af", fs_t=9.4, fs_s=7.7)
    arrow(ax, 0.68, 0.556, 0.68, 0.515)

    draw_box(ax, 0.68, 0.47, 0.44, 0.082,
             "ResNet-18 v2 (resnet18_5class_v2.pth)",
             "Tensor (1, 3, 32, 32) • conv1 3×3 • Bỏ MaxPool\nDropout 0.4 • 5 lớp Non-VPN (Pretrained ImageNet)",
             fc="#dbeafe", ec="#1d4ed8", tc="#1e3a8a", fs_t=9.5, fs_s=7.8)

    # Feature Fusion (512 + 78 = 590)
    arrow(ax, 0.68, 0.427, 0.68, 0.382, color="#0d9488", label="512-d", lx=0.73)
    # Bypass line for 78 raw features
    ax.plot([0.905, 0.945, 0.945], [0.745, 0.745, 0.345], color="#0d9488", lw=1.4)
    arrow(ax, 0.945, 0.345, 0.865, 0.345, color="#0d9488")
    ax.text(0.957, 0.55, "78\nsign·ln(1+|x|)", ha="center", va="center", fontsize=7.6, color="#0f766e", rotation=90)

    draw_box(ax, 0.68, 0.345, 0.36, 0.068,
             "Ghép nối đặc trưng (Feature Fusion)",
             "512-d (ResNet-18) + 78 (Thống kê) = 590 chiều",
             fc="#d1fae5", ec="#059669", tc="#064e3b", fs_t=9.4, fs_s=7.9)

    arrow(ax, 0.68, 0.308, 0.68, 0.272)

    # Pseudo-label arrow from Rule-Based to Online MLP
    ax.plot([0.28, 0.28], [0.575, 0.232], color="#d97706", lw=1.4, ls="--")
    arrow(ax, 0.28, 0.232, 0.495, 0.232, color="#d97706", ls="--", label="Nhãn giả (Pseudo-label)", lx=0.385, ly=0.255)

    draw_box(ax, 0.68, 0.232, 0.36, 0.075,
             "Online MLP — Student",
             "StandardScaler + MLP (590 → 128 → 64 → 5)\npartial_fit()  •  Cảnh báo Concept Drift",
             fc="#f3e8ff", ec="#9333ea", tc="#581c87", fs_t=9.5, fs_s=7.8)

    # Lines into 2-Rule Arbiter
    ax.plot([0.14, 0.14], [0.575, 0.148], color="#d97706", lw=1.5)
    arrow(ax, 0.14, 0.148, 0.20, 0.148, color="#d97706")
    arrow(ax, 0.68, 0.192, 0.68, 0.168, color="#7e22ce")
    ax.plot([0.905, 0.96, 0.96], [0.47, 0.47, 0.148], color="#2563eb", lw=1.3, ls="-.")
    arrow(ax, 0.96, 0.148, 0.805, 0.148, color="#2563eb", ls="-.")

    draw_box(ax, 0.50, 0.138, 0.60, 0.078,
             "Khối Quyết định Lai — 2 Luật Cốt lõi",
             "Luật 1: Có domain / cổng VoIP rõ → chốt ngay theo Rule-based\nLuật 2: Mù tên miền → Online MLP (≥0.45/0.55), fallback ResNet-18 v2 (≥0.45)",
             fc="#f1f5f9", ec="#475569", tc="#0f172a", fs_t=9.6, fs_s=7.8)

    arrow(ax, 0.50, 0.097, 0.50, 0.068)

    draw_box(ax, 0.50, 0.038, 0.60, 0.056,
             "Packet-Weighted Voting (theo chu kỳ 30s / Client IP)",
             "Chỉ xuất 5 nhãn sạch: Streaming • VoIP • chat • email • file_transfer  (bỏ qua im lặng VPN/rác)",
             fc="#dcfce7", ec="#16a34a", tc="#14532d", fs_t=9.4, fs_s=7.8)

    out_path = os.path.join(OUT_DIR, "diagram_pipeline_ai_core.png")
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved:", out_path)


if __name__ == "__main__":
    make_workflow_diagram()
    make_ai_pipeline_diagram()
