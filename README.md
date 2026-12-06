# REAL-TIME NETWORK TRAFFIC CLASSIFICATION SYSTEM USING ONLINE MACHINE LEARNING
## Hệ Thống Phân Loại Lưu Lượng Mạng Thời Gian Thực Sử Dụng Online Machine Learning

---

## 1. Giới Thiệu Đề Tài & Bối Cảnh Nghiên Cứu

Trong kỷ nguyên chuyển đổi số và bùng nổ hạ tầng Internet, lưu lượng mạng máy tính không ngừng gia tăng cả về quy mô lẫn độ phức tạp. Việc giám sát và phân loại lưu lượng mạng (Network Traffic Classification) đóng vai trò sống còn trong quản trị hệ thống, tối ưu chất lượng dịch vụ (QoS), kiểm soát băng thông và phát hiện sớm các nguy cơ an ninh mạng.

### 1.1. Hạn chế của các phương pháp truyền thống
* **Phương pháp dựa vào cổng (Port-based Classification):** Đối chiếu số hiệu cổng mạng (Port) với danh mục IANA. Phương pháp này không còn hiệu quả do các ứng dụng hiện đại sử dụng cơ chế cấp phát cổng động (Dynamic Ports) hoặc dùng chung cổng 443 (HTTPS/QUIC).
* **Phương pháp thanh tra gói tin sâu (Deep Packet Inspection - DPI):** Quét phần nội dung (Payload) để tìm chuỗi nhận dạng đặc trưng. Phương pháp này tiêu tốn rất lớn tài nguyên xử lý (CPU/RAM) và không thể đọc được dữ liệu khi hơn 90% lưu lượng hiện nay đã được mã hóa đầu cuối (TLS 1.3, HTTPS, QUIC, VPN).

### 1.2. Hướng tiếp cận hiện đại
Hệ thống không giải mã nội dung Payload của người dùng, mà kết hợp:
* **Phân tích 81 đặc trưng thống kê luồng (Flow-level Statistical Features)** chuẩn CICFlowMeter với mô hình học sâu **ResNet-18**.
* **Bóc tách tên miền tầng sâu (TLS SNI & DNS)** kết hợp cơ chế dung hợp quyết định (**Decision-Level Fusion**).
* **Cô lập lưu lượng theo từng thiết bị (Multi-Device Client IP Isolation)** giúp giám sát đồng thời nhiều điện thoại/laptop kết nối qua trạm phát Wi-Fi / Gateway.
* **Nền tảng Online Machine Learning** (`SGDClassifier` hỗ trợ `partial_fit`) và `FlowAggregator` chuẩn 5-Tuple được tích hợp sẵn cấu trúc để mở rộng học gia tăng theo thời gian thực.

---

## 2. Kiến Trúc Hệ Thống Tổng Thể

```
+-----------------------------------------------------------------------------------+
|                                  NGUỒN DỮ LIỆU                                    |
|        Card mạng trực tiếp (ens33 / wlan0 / any)   |   Tệp tin PCAP/PCAPNG        |
+-----------------------------------------+-----------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                        PHÂN HỆ TRẠM TÁC VỤ (NETWORK AGENT)                        |
|  * Packet Sniffer (Scapy) với chu kỳ tùy chỉnh (10s / 15s / 30s / 60s)            |
|  * Multi-Device Client IP Isolation (tách theo từng IP, lọc Gateway/DNS)          |
|  * Feature Extractor (CICFlowMeter - 81 đặc trưng thống kê luồng 5-Tuple)         |
|  * Lõi AI: Hybrid Decision-Level Fusion (Rule-based SNI/DNS + ResNet-18)          |
+-----------------------------------------+-----------------------------------------+
                                          | HTTP POST (JSON Log)
                                          v
+-----------------------------------------------------------------------------------+
|                     PHÂN HỆ MÁY CHỦ TRUNG TÂM (BACKEND SERVER)                    |
|  * Framework: FastAPI + Uvicorn ASGI (bất đồng bộ hiệu năng cao)                  |
|  * Bảo mật: Xác thực JWT (HS256) & băm mật khẩu bcrypt                            |
|  * Cơ sở dữ liệu: PostgreSQL (tự động Fallback sang SQLite nếu chưa cài Postgres)  |
|  * Real-time Engine: WebSocket Broadcast (/ws/realtime)                           |
|  * PCAP Processor: Phân tích 5-Tuple + AI-Fusion cho tệp .pcap/.pcapng tải lên    |
+-----------------------------------------+-----------------------------------------+
                                          | WebSocket / REST API
                                          v
+-----------------------------------------------------------------------------------+
|                    PHÂN HỆ GIAO DIỆN NGƯỜI DÙNG (FRONTEND DASHBOARD)               |
|  * Công nghệ: ReactJS, Vite, Recharts, jsPDF, Lucide-react                        |
|  * ControlPanel: Chọn Card mạng, chọn Chu kỳ, Start/Stop Agent từ xa              |
|  * Live Dashboard: Biểu đồ Area, Donut 5 màu, bảng Live Packet Log Stream         |
|  * Phân tích PCAP, Tra cứu Lịch sử (lọc Nhãn/Client IP/Domain, xuất CSV/PDF)      |
|  * Quản lý tài khoản (Account) & Chẩn đoán hệ thống (Settings)                    |
+-----------------------------------------------------------------------------------+
```

---

## 3. Các Tính Năng Chính Hiện Có

1. **Giám sát & Phân loại thời gian thực (5 nhóm hành vi):** `Streaming`, `VoIP`, `Chat`, `Email`, `File Transfer` (kèm nhận diện/loại bỏ lưu lượng nền/VPN ẩn danh).
2. **Hỗ trợ đa thiết bị qua Module Wi-Fi / Hotspot:** Tách riêng gói tin, tên miền và kết quả dự đoán AI theo từng địa chỉ `Client IP` của điện thoại Android, iPhone, laptop Windows kết nối qua máy chủ Ubuntu.
3. **Điều khiển trực tiếp trên Web:** Cho phép chọn **Card mạng** (`auto`, `ens33`, `wlan0`, `any`), chọn **Chu kỳ** (`10s`, `15s`, `30s`, `60s`) và bấm **Start/Stop Sniffing** ngay trên trình duyệt.
4. **Phân tích tệp PCAP ngoại tuyến:** Kéo thả tệp `.pcap`/`.pcapng`/`.cap` để bóc tách 5-Tuple, tên miền SNI/DNS và phân loại bằng AI-Fusion.
5. **Tra cứu Lịch sử & Xuất báo cáo:** Lọc theo Nhãn AI, lọc theo Client IP, tìm theo tên miền và xuất báo cáo CSV / PDF.

---

## 4. Hướng Dẫn Cài Đặt Dự Án Từ Đầu (Trên Máy Ảo Ubuntu Mới — Làm 1 Lần)

Hướng dẫn dành cho máy ảo **Ubuntu (22.04 / 24.04)** mới trên VMware hoặc VirtualBox:

### Bước 1: Clone mã nguồn từ GitHub
```bash
git clone https://github.com/Daniel-DangNam/Network-Monitoring.git
cd Network-Monitoring
git checkout main
```

### Bước 2: Cài đặt toàn bộ môi trường & thư viện Python
Dự án đã có sẵn [`setup_ubuntu.sh`](setup_ubuntu.sh) để tự động cài đặt gói hệ thống (`python3-venv`, `libpcap-dev`, `postgresql`, `nodejs`, `npm`), tạo database `network_db`, cài PyTorch CPU nhẹ (~180MB), Scapy, `cryptography`, CICFlowMeter, FastAPI, `dnsmasq` và cấp quyền `CAP_NET_RAW` cho Python:

```bash
chmod +x *.sh
./setup_ubuntu.sh
sudo apt-get install -y dnsmasq iptables
```

### Bước 3: Cài đặt thư viện giao diện Frontend
```bash
cd frontend-dashboard
npm install
cd ..
```

---

## 5. Hướng Dẫn Cấu Hình Mạng Đa Thiết Bị Với Router FPT AX3000CV (Làm 1 Lần)

Nếu chỉ test trên **1 máy Ubuntu**, bạn có thể bỏ qua mục này và chuyển thẳng sang **Mục 6**.  
Nếu muốn dùng **Router / Access Point FPT AX3000CV** để bắt gói tin từ **nhiều điện thoại, laptop, TV khác**, thực hiện đúng 4 bước sau (chi tiết xem thêm tại [`docs/HUONG_DAN_CAU_HINH_ROUTER_FPT_AX3000CV.md`](docs/HUONG_DAN_CAU_HINH_ROUTER_FPT_AX3000CV.md)):

1. **Đấu nối dây mạng:**
   * Laptop Windows bắt **Wi-Fi nhà/trường** để có Internet.
   * Cắm **1 sợi dây mạng LAN** từ cổng LAN Laptop vào cổng **`LAN1`** của cục FPT AX3000CV (**không** cắm cổng WAN).
2. **Tránh mất mạng Windows khi cắm dây LAN:**
   * Bấm `Win + R` $\rightarrow$ gõ `ncpa.cpl` $\rightarrow$ Chuột phải **`Ethernet` (`Realtek PCIe GbE...`)** $\rightarrow$ **Properties**.
   * **Bỏ tích** `IPv4` và `IPv6`, chỉ **giữ nguyên dấu tích** ở **`VMware Bridge Protocol`** $\rightarrow$ **OK**.
3. **Cấu hình 2 Card mạng trên VMware:**
   * **Network Adapter 1:** `NAT` (trở thành `ens33` lấy Internet).
   * **Network Adapter 2:** `Bridged` $\rightarrow$ Vào **Edit $\rightarrow$ Virtual Network Editor $\rightarrow$ `VMnet0 (Bridged)`** chọn đích danh card dây **`Realtek PCIe GbE Family Controller`** (không để *Automatic*) $\rightarrow$ **Apply / OK** (trở thành `ens37`).
4. **Cấu hình cục FPT (`192.168.100.1`) & Điện thoại kết nối:**
   * Vào trang quản trị FPT $\rightarrow$ **Network $\rightarrow$ LAN $\rightarrow$ LAN**, đặt:
     * `Router LAN IPv4 Address`: **`192.168.50.2`**
     * `DHCP start`: **`192.168.50.3`** | `DHCP end`: **`192.168.50.4`** | `Define custom servers`: **`Disable`** $\rightarrow$ **Apply**.
   * Trên từng điện thoại/laptop kết nối Wi-Fi của cục FPT, vào phần **Cài đặt IP** đổi `DHCP` thành **`Tĩnh` (Static)**:
     * **Thiết bị 1:** IP `192.168.50.10` | Gateway **`192.168.50.1`** | Tiền tố `24` | DNS `8.8.8.8`
     * **Thiết bị 2:** IP `192.168.50.11` | Gateway **`192.168.50.1`** | Tiền tố `24` | DNS `8.8.8.8`

---

## 6. Hướng Dẫn Khởi Động & Vận Hành Hàng Ngày (1 Lệnh Duy Nhất)

Mỗi lần mở máy ảo Ubuntu lên để chạy đồ án hoặc đi bảo vệ, chỉ cần chạy tại thư mục `Network-Monitoring`:

```bash
./start_all.sh
```

Lệnh `./start_all.sh` sẽ tự động thực hiện toàn bộ:
1. Cấp quyền bắt gói tin card mạng cho Python (nhập mật khẩu `sudo` 1 lần).
2. Nếu phát hiện card mạng thứ 2 (`ens37`), tự động chạy [`setup_ap_gateway.sh`](setup_ap_gateway.sh) để bật Gateway `192.168.50.1`, tách `ens37` khỏi NetworkManager và bật NAT Internet cho các thiết bị Wi-Fi.
3. Khởi động **Backend FastAPI** (cổng `8000`) và **React Dashboard** (cổng `5173`).

### Sử dụng trên trình duyệt:
1. Mở **`http://localhost:5173`** (hoặc IP LAN của Ubuntu từ máy Windows thật, ví dụ `http://192.168.102.128:5173`).
2. Đăng nhập mặc định: **`admin`** / **`123456`**.
3. Tại thanh **Network Capture Control Center**:
   * Ô **Card**: chọn **`ens37`** nếu bắt đa thiết bị qua cục FPT AX3000CV *(hoặc `ens33` nếu chỉ test 1 mình máy Ubuntu)*.
   * Ô **Chu kỳ**: chọn **`30 giây`** $\rightarrow$ bấm **Start Sniffing**.
4. Khi muốn tắt toàn bộ hệ thống, quay lại Terminal và bấm **`Ctrl + C`**.

### Xử lý nhanh nếu Ubuntu bị mất mạng (`git pull` timeout) khi gắn 2 card:
```bash
sudo nmcli device set ens37 managed no
sudo ip route del default dev ens37
echo "nameserver 8.8.8.8" | sudo tee /etc/resolv.conf
```

---

## 7. Hướng Dẫn Cài Đặt Thủ Công (Khi Cần Tách Terminal Riêng)

### 7.1. Cài gói hệ thống & PostgreSQL
```bash
sudo apt-get update
sudo apt-get install -y python3-dev python3-venv python3-pip libpcap-dev tcpdump curl postgresql postgresql-contrib libpq-dev nodejs npm dnsmasq iptables
sudo systemctl enable postgresql && sudo systemctl start postgresql

sudo -u postgres psql -c "CREATE USER hoanganh WITH PASSWORD '123456';"
sudo -u postgres psql -c "CREATE DATABASE network_db OWNER hoanganh;"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE network_db TO hoanganh;"
```
*(Nếu không cài PostgreSQL, Backend vẫn tự động Fallback sang SQLite cục bộ `backend_api/network_db.sqlite3`).*

### 7.2. Tạo môi trường ảo `venv` & cài toàn bộ thư viện Python
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r backend_api/requirements.txt
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install scapy cryptography pandas numpy cicflowmeter scikit-learn requests
sudo setcap cap_net_raw,cap_net_admin=eip "$(readlink -f $(which python3))"
```

### 7.3. Chạy từng thành phần thủ công (3 Terminal riêng)
* **Terminal 1 (Backend):**
  ```bash
  source venv/bin/activate && cd backend_api
  python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000
  ```
* **Terminal 2 (Frontend):**
  ```bash
  cd frontend-dashboard && npm install && npm run dev -- --host
  ```
* **Terminal 3 (Agent thủ công nếu không bấm nút Start trên Web):**
  ```bash
  source venv/bin/activate && cd network_agent
  python3 live_pipeline.py
  ```

---

## 8. Cấu Trúc Thư Mục Dự Án

```
Network-Monitoring/
├── README.md                           # Hướng dẫn cài đặt, cấu hình mạng và vận hành
├── setup_ubuntu.sh                     # Script cài đặt toàn bộ môi trường Ubuntu tự động
├── setup_ap_gateway.sh                 # Script cấu hình Gateway + NAT cho Router FPT AX3000CV
├── start_all.sh                        # Script chạy đồng bộ Gateway + Backend + Frontend (1 lệnh)
├── docs/                               # Tài liệu đồ án & hướng dẫn cấu hình Router FPT AX3000CV
│
├── backend_api/                        # MÁY CHỦ TRUNG TÂM (FASTAPI)
│   ├── requirements.txt
│   └── app/
│       ├── main.py                     # Khởi tạo FastAPI, WebSocket, auto-migration DB
│       ├── core/                       # config.py, database.py (Postgres/SQLite), security.py
│       ├── models/                     # user.py, traffic.py (có cột client_ip)
│       ├── schemas/                    # auth.py, traffic.py, pcap.py
│       ├── services/                   # agent_service.py, traffic_service.py, pcap_service.py
│       └── api/v1/endpoints/           # auth.py, agent.py, traffic.py, pcap.py, websocket.py
│
├── network_agent/                      # TRẠM THU THẬP & AI (PYTHON)
│   ├── requirements.txt
│   ├── live_pipeline.py                # Luồng bắt gói, cô lập Client IP, lọc Gateway, AI-Fusion
│   ├── main.py                         # CLI (--mode live / --mode pcap)
│   ├── ai_core.py
│   ├── model_final_Application_Label.pth # Trọng số ResNet-18 đã huấn luyện
│   ├── core/                           # config.py, flow_aggregator.py (5-Tuple)
│   ├── ai/                             # rules.py, resnet_model.py, fusion_engine.py, online_learner.py
│   ├── data/                           # csv/ và pcaps/ (sample_traffic.pcap)
│   └── evaluation/                     # Evaluate_Model.ipynb, test_model.py, Confusion Matrix
│
└── frontend-dashboard/                 # GIAO DIỆN WEB (REACTJS + VITE)
    ├── package.json
    └── src/
        ├── services/api.js             # Tự động nhận diện IP máy chủ & WebSocket URL
        ├── utils/predictionColors.js   # Bảng màu phân biệt 5 nhóm ứng dụng
        ├── components/ControlPanel.jsx # Chọn Card mạng, Chu kỳ, Start/Stop Agent
        └── pages/                      # Dashboard, PcapAnalysis, History, Account, Settings, Login
```
