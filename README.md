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

## 4. Hướng Dẫn Cài Đặt & Chạy Dự Án Từ Đầu (Dành Cho Máy Ảo Ubuntu Mới)

Hướng dẫn chi tiết từng bước dành cho người vừa `git clone` dự án về một máy ảo **Ubuntu (22.04 / 24.04)** mới trên VMware hoặc VirtualBox.

### Bước 1: Clone mã nguồn từ GitHub
Mở Terminal trên Ubuntu và chạy:
```bash
git clone https://github.com/Daniel-DangNam/Network-Monitoring.git
cd Network-Monitoring
git checkout main
```

### Bước 2: Cài đặt toàn bộ môi trường & thư viện (chỉ chạy 1 lần đầu)
Dự án đã có sẵn kịch bản [`setup_ubuntu.sh`](setup_ubuntu.sh) để tự động cài đặt toàn bộ gói hệ thống (`python3-venv`, `libpcap-dev`, `postgresql`, `nodejs`, `npm`), tạo database `network_db`, cài PyTorch bản CPU siêu nhẹ (~180MB tránh tràn ổ đĩa máy ảo), Scapy, `cryptography`, CICFlowMeter, FastAPI và cấp quyền `CAP_NET_RAW` cho Python:

```bash
chmod +x *.sh
./setup_ubuntu.sh
```
*(Nhập mật khẩu Ubuntu khi được hỏi quyền `sudo`, sau đó chờ khoảng 3–5 phút để cài đặt hoàn tất).*

### Bước 3: Cài đặt thư viện giao diện Frontend (chỉ chạy 1 lần đầu)
```bash
cd frontend-dashboard
npm install
cd ..
```

### Bước 4: Khởi chạy toàn bộ hệ thống bằng 1 lệnh duy nhất
Từ thư mục gốc `Network-Monitoring`, chạy:
```bash
./start_all.sh
```
Lệnh này sẽ tự động:
1. Cấp quyền bắt gói tin card mạng cho Python (nhập mật khẩu `sudo` 1 lần).
2. Khởi động **Backend FastAPI** ở cổng `8000` (chế độ chờ an toàn).
3. Khởi động **React Dashboard** ở cổng `5173`.

### Bước 5: Mở trình duyệt và sử dụng
1. Mở trình duyệt trên Ubuntu truy cập: **`http://localhost:5173`**  
   *(Hoặc mở từ trình duyệt trên máy thật Windows theo IP LAN của máy ảo, ví dụ: `http://192.168.142.128:5173`)*.
2. Đăng nhập bằng tài khoản quản trị mặc định:
   * **Username:** `admin`
   * **Password:** `123456`
3. Tại bảng **Network Capture Control Center**:
   * Chọn **Card mạng** (mặc định `Tự động`, hoặc chọn `ens33`, `wlan0`, `any`).
   * Chọn **Chu kỳ** (mặc định `30 giây`).
   * Bấm **Start Sniffing** để bắt đầu giám sát, bấm **Stop Sniffing** (chờ 2–3 giây) để dừng an toàn.
4. Khi muốn tắt toàn bộ server, quay lại Terminal và bấm **`Ctrl + C`**.

---

## 5. Hướng Dẫn Cài Đặt Thủ Công (Khi Cần Xử Lý Lỗi Riêng Lẻ)

Nếu không dùng `setup_ubuntu.sh` hoặc cần cài tay từng phần, làm theo các bước sau:

### 5.1. Cài gói hệ thống & PostgreSQL
```bash
sudo apt-get update
sudo apt-get install -y python3-dev python3-venv python3-pip libpcap-dev tcpdump curl postgresql postgresql-contrib libpq-dev nodejs npm
sudo systemctl enable postgresql && sudo systemctl start postgresql

sudo -u postgres psql -c "CREATE USER hoanganh WITH PASSWORD '123456';"
sudo -u postgres psql -c "CREATE DATABASE network_db OWNER hoanganh;"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE network_db TO hoanganh;"
```
*(Lưu ý: Nếu không cài PostgreSQL, Backend vẫn tự động chuyển sang dùng SQLite cục bộ `backend_api/network_db.sqlite3` để chạy thử nghiệm).*

### 5.2. Tạo môi trường ảo `venv` & cài toàn bộ thư viện Python
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip

# Cài Backend
pip install -r backend_api/requirements.txt

# Cài PyTorch bản CPU nhẹ (tránh tải 4GB CUDA gây đầy ổ cứng VM)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Cài Network Agent & giải mã TLS
pip install scapy cryptography pandas numpy cicflowmeter scikit-learn requests

# Cấp quyền bắt gói tin không cần sudo cho Python trong venv
sudo setcap cap_net_raw,cap_net_admin=eip "$(readlink -f $(which python3))"
```

### 5.3. Chạy từng thành phần thủ công (3 Terminal riêng)
* **Terminal 1 (Backend):**
  ```bash
  source venv/bin/activate
  cd backend_api
  python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000
  ```
* **Terminal 2 (Frontend):**
  ```bash
  cd frontend-dashboard
  npm install
  npm run dev -- --host
  ```
* **Terminal 3 (Chạy tay Agent nếu không bấm nút Start trên Web):**
  ```bash
  source venv/bin/activate
  cd network_agent
  python3 live_pipeline.py
  ```

---

## 6. Hướng Dẫn Bắt Gói Tin Từ Nhiều Thiết Bị Qua Module / Router Phát Wi-Fi

### Trường hợp A: Dùng Router / Access Point cắm dây LAN (như FPT AX3000CV)
1. Cắm dây mạng LAN từ cổng LAN Laptop vào cổng **LAN** của Access Point (đảm bảo Access Point đang ở chế độ AP/Bridge hoặc đã tắt DHCP).
2. Trên VMware, thêm **Network Adapter 2** ở chế độ **Bridged** (trỏ đúng card Ethernet của Laptop trong *Virtual Network Editor*).
3. Trên Ubuntu, chạy kịch bản cấu hình Gateway tự động:
   ```bash
   chmod +x setup_ap_gateway.sh
   ./setup_ap_gateway.sh
   ```
   *(Script tự động gán IP `192.168.50.1`, bật NAT và cấp DHCP dải `192.168.50.10–100` cho điện thoại/laptop kết nối vào Wi-Fi).*
4. Chạy `./start_all.sh`, trên Dashboard chọn đúng **Card** mạng thứ 2 (ví dụ `ens37`) rồi bấm **Start Sniffing**.

### Trường hợp B: Dùng USB Wi-Fi cắm trực tiếp vào Ubuntu
1. Cắm USB Wi-Fi vào máy tính $\rightarrow$ Trên VMware chọn **VM $\rightarrow$ Removable Devices $\rightarrow$ Chọn USB Wi-Fi $\rightarrow$ Connect**.
2. Vào **Settings $\rightarrow$ Wi-Fi** trên Ubuntu $\rightarrow$ Bật **Turn On Wi-Fi Hotspot...**.
3. Dùng điện thoại (Android/iOS) hoặc laptop (Windows) kết nối vào Wi-Fi vừa phát.
4. Trên giao diện Web Dashboard, bấm nút làm mới bên cạnh ô **Card**, chọn card Wi-Fi (ví dụ `wlan0` hoặc chọn `any (Tất cả card mạng)`), sau đó bấm **Start Sniffing**.
5. Hệ thống sẽ tự động tách từng địa chỉ `Client IP` thành các dòng riêng biệt trên Dashboard và lưu vào Lịch sử.

---

## 7. Cấu Trúc Thư Mục Dự Án

```
Network-Monitoring/
├── README.md                           # Hướng dẫn cài đặt, kiến trúc và vận hành
├── setup_ubuntu.sh                     # Script cài đặt toàn bộ môi trường Ubuntu tự động
├── start_all.sh                        # Script chạy đồng bộ Backend + Frontend (1 lệnh)
├── docs/                               # Tài liệu phân tích & lộ trình đồ án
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
