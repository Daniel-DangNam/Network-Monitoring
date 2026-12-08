# Hướng dẫn Cập nhật Nội dung Báo cáo ĐATN (`BCBV_E22.docx`)

Tài liệu này liệt kê **chỉ những chương/mục cần sửa hoặc bổ sung** từ **Chương I đến hết Danh mục Tài liệu tham khảo** của `D:\DATN\BCBV_E22.docx` để phản ánh đúng phiên bản hệ thống đã cải tiến (**Deep-Online Fusion: ResNet-18 512-d Embedding + MLPClassifier**, **Gateway FPT AX3000CV đa thiết bị**, **bầu chọn trọng số gói tin**, **PCAP Analyzer** và **kết quả thực nghiệm 1.500 luồng thực tế**).

> **Quy ước:** Các mục **không được liệt kê** trong tài liệu này (ví dụ `1.4`, `1.6.1`–`1.6.5`, `2.1.1`–`2.1.3`, `2.2.1`, `2.3`, `3.1`, `3.6`, `4.2.1`...) có nội dung đã phù hợp và được **giữ nguyên**.

---

## CHƯƠNG I: GIỚI THIỆU ĐỀ TÀI

### 1.1 Lý do chọn đề tài *(Sửa đoạn 2)*
**Nội dung mới thay thế đoạn 2:**
> Để giải quyết bài toán này, phương pháp tiếp cận hiện đại dựa trên Học sâu (Deep Learning) kết hợp Học máy trực tuyến (Online Machine Learning) đang chứng minh được tính ưu việt nhờ khả năng phân tích đặc trưng thống kê của luồng mạng mà không cần đọc nội dung gói tin, đồng thời tự thích nghi khi môi trường mạng thay đổi (Concept Drift). Thực nghiệm cho thấy mô hình học sâu huấn luyện tĩnh ngoại tuyến (ResNet-18) dù đạt độ chính xác cao trên tập dữ liệu phòng thí nghiệm nhưng suy giảm nghiêm trọng khi triển khai trực tiếp trên mạng Wi-Fi di động thực tế (`12.00%` khi ẩn tên miền). Xuất phát từ nhu cầu thực tiễn đó, đề tài **“Xây dựng hệ thống phân loại lưu lượng mạng thời gian thực sử dụng Online Machine Learning”** đã được lựa chọn nghiên cứu và phát triển.

### 1.2 Đối tượng và phạm vi nghiên cứu *(Cập nhật Đối tượng & Phạm vi)*
**Nội dung mới thay thế:**
- **Đối tượng nghiên cứu:**
  - Bài toán phân loại lưu lượng mạng và các đặc trưng của lưu lượng mạng (đặc trưng thống kê luồng và đặc trưng gói tin/tên miền).
  - Kiến trúc mạng nơ-ron sâu (**ResNet-18**) kết hợp **Học máy trực tuyến (Online Learning – `MLPClassifier` với `partial_fit`)** theo cơ chế **Teacher–Student** để chống suy giảm mô hình (Concept Drift).
  - Kiến trúc hệ thống giám sát phân tán thời gian thực qua mô hình Gateway đa thiết bị (`client_ip` isolation).
- **Phạm vi nghiên cứu:**
  - **Về công cụ và công nghệ:** Sử dụng thư viện `Scapy` và `CICFlowMeter` để bắt gói tin và trích xuất vector đặc trưng luồng mạng; Python với `PyTorch` và `Scikit-learn` để triển khai lõi Deep-Online Fusion; `FastAPI` xây dựng Backend API bất đồng bộ và phân tích tệp PCAP ngoại tuyến; `ReactJS` (`Vite`) phát triển Dashboard thời gian thực; và `PostgreSQL` để lưu trữ lịch sử.
  - **Về hạ tầng và bài toán ứng dụng:** Triển khai máy ảo Ubuntu làm **Gateway/AP cho Router Wi-Fi FPT AX3000CV** để thu thập lưu lượng thực tế từ nhiều thiết bị đầu cuối (tách biệt theo `client_ip`), phân loại thành 5 nhóm hành vi cốt lõi (**Streaming, VoIP, Chat, Email, File Transfer**), lọc bỏ lưu lượng VPN/telemetry rác và hiển thị kết quả theo thời gian thực.

### 1.3 Mục tiêu nghiên cứu *(Sửa ý 1 và bổ sung ý 4)*
**Nội dung mới thay thế:**
1. Xây dựng trạm tác vụ mạng (**Network Agent**) có khả năng chọn động giao diện mạng (`ens37`, `eth0`, `wlan0`...), cấu hình chu kỳ thu thập linh hoạt (`10s / 15s / 30s / 60s`), tách biệt lưu lượng theo từng thiết bị (`client_ip`), trích xuất đặc trưng và suy luận thời gian thực bằng lõi **Deep-Online Fusion (Rule-Based + ResNet-18 + Online MLPClassifier)**.
2. Phát triển Backend Server hiệu năng cao bằng FastAPI, tiếp nhận log đa thiết bị từ Agent, lưu trữ vào PostgreSQL, bảo mật bằng JWT, đồng thời cung cấp tính năng **phân tích tệp PCAP ngoại tuyến** bằng chung một lõi AI.
3. Thiết kế và phát triển hệ thống Dashboard bằng ReactJS cho phép theo dõi trực tiếp theo từng thiết bị qua WebSockets với độ trễ thấp, lọc lịch sử đa tiêu chí (nhãn, IP thiết bị, từ khóa), quản lý tài khoản và cài đặt hệ thống.

### 1.5 Phương pháp nghiên cứu *(Sửa lỗi dính chữ ở đoạn 2 & 3)*
**Nội dung mới thay thế 2 ý cuối:**
- Xây dựng mô hình AI và đánh giá hiệu năng theo chuẩn **Hold-out 80/20** trên dữ liệu thu thập thực tế dựa trên các chỉ số: `Accuracy`, `Precision`, `Recall`, `F1-Score`, `Log-Loss` và `Confusion Matrix`.
- **Phương pháp phân tích và thiết kế hệ thống:** Thiết kế kiến trúc phần mềm, cơ sở dữ liệu và luồng tương tác khép kín (`Network Agent → RESTful API → WebSockets → React Dashboard`) để tích hợp thành một hệ thống hoàn chỉnh.

### 1.7 Đóng góp đề tài *(Cập nhật phần Khoa học & Thực tiễn)*
**Nội dung mới thay thế:**
- **Về mặt khoa học:**
  - Hệ thống hóa cơ sở lý thuyết về phân loại lưu lượng mạng mã hóa và hiện tượng **Concept Drift** khi chuyển mô hình học sâu từ dữ liệu phòng thí nghiệm sang môi trường mạng di động thực tế.
  - Đề xuất và kiểm chứng thành công kiến trúc **Deep-Online Fusion 3 trụ cột** (Rule-Based + ResNet-18 trích xuất 512-d Deep Embedding + Online `MLPClassifier` tự học theo cơ chế Teacher–Student), giúp nâng độ chính xác phân loại từng luồng khi mất tên miền từ `12.00%` (ResNet-18 thuần) lên `64.00%` (`Macro F1 = 0.6811`) trên tập kiểm thử thực tế.
- **Về mặt thực tiễn:**
  - Xây dựng thành công hệ thống giám sát phân tán hoàn chỉnh kết hợp phần cứng **Router Wi-Fi FPT AX3000CV** qua Ubuntu Gateway (`setup_ap_gateway.sh`), hỗ trợ cô lập và giám sát đồng thời nhiều thiết bị đầu cuối theo `client_ip`.
  - Hoàn thiện chuỗi xử lý thời gian thực (`Agent Sniffing → Deep-Online Inference → Packet-Weighted Voting → API POST → WebSocket Broadcast → React Dashboard`) kèm công cụ phân tích PCAP ngoại tuyến và bảo mật JWT.

---

## CHƯƠNG II: CƠ SỞ LÝ THUYẾT

### 2.1.4 Phương pháp tiếp cận hiện đại dựa trên Học sâu và Học trực tuyến *(Sửa tiêu đề và bổ sung Online Learning)*
**Nội dung mới thay thế:**
> Để khắc phục triệt để hạn chế của các phương pháp truyền thống, giải pháp hiện đại kết hợp giữa **Học sâu (Deep Learning)**, **Học máy trực tuyến (Online Machine Learning)** và **Bộ lọc quy tắc (Rule-Based)** được nghiên cứu ứng dụng. Mô hình học sâu (`ResNet-18`) đóng vai trò trích xuất biểu diễn đặc trưng bậc cao (512-d Deep Embedding) từ các đặc trưng thống kê luồng mà không can thiệp vào nội dung payload, đảm bảo quyền riêng tư và vượt qua rào cản mã hóa.
>
> Tuy nhiên, khi triển khai trên mạng thực tế với sự đa dạng của thiết bị di động và giao thức mới (QUIC/HTTP3), phân bố dữ liệu thay đổi so với tập huấn luyện ban đầu (**Concept Drift**). Do đó, hệ thống bổ sung lớp **Online Machine Learning (`MLPClassifier` sử dụng `partial_fit`)** học gia tăng liên tục từ các luồng bắt được tên miền sạch (Teacher–Student), giúp mô hình tự thích nghi với đặc trưng riêng của từng hạ tầng mạng để nhận diện chính xác 5 nhóm hành vi cốt lõi (`Streaming`, `VoIP`, `chat`, `email`, `file_transfer`) và lọc bỏ lưu lượng ẩn danh/VPN.

### 2.2.2 Công cụ trích xuất đặc trưng mạng (Scapy & CICFlowMeter) *(Cập nhật chi tiết kỹ thuật)*
**Nội dung mới thay thế 2 mục liệt kê:**
- **Thư viện Scapy:** Hoạt động ở tầng mạng cấp thấp ở chế độ hỗn tạp (Promiscuous Mode), lắng nghe và tách gói tin theo từng địa chỉ `client_ip`. Scapy trích xuất trường Server Name Indication (SNI) từ bản tin TLS Client Hello và truy vấn/phản hồi DNS (`DNSQR`/`DNSRR`). Hệ thống áp dụng bộ lọc `BLACKLIST_KEYWORDS` (loại bỏ quảng cáo, SDK chống bot/telemetry như `datadome.co`, `graph.facebook`, `scontent.`, `chrome.cloudflare-dns.com`) kết hợp `PRIORITY_KEYWORDS` để giữ lại tên miền dịch vụ sạch đại diện cho chu kỳ. Với các luồng UDP/WebRTC ẩn danh, Scapy ghi nhận cổng dịch vụ (`3478`, `>= 10000`) để nhận diện VoIP.
- **Công cụ CICFlowMeter:** Gom cụm các gói tin theo 5-Tuple thành các luồng (Flows) và trích xuất **78 đặc trưng thống kê luồng chuẩn** (tương ứng tập `KAGGLE_COLUMNS`: thời gian IAT, độ dài gói tin, thông lượng, cờ TCP, tỷ lệ Up/Down...) trước khi chuẩn hóa đưa vào ResNet-18 (đệm thành ma trận `9x9`) và Online `MLPClassifier` (`590` chiều gồm `512-d` embedding + `78` đặc trưng `log1p`).

### 2.4 Nền tảng công nghệ xây dựng hệ thống phân tán *(Sửa đoạn 1)*
**Nội dung mới thay thế đoạn `Ngôn ngữ lập trình Python và PyTorch (Network Agent)`:**
> **Ngôn ngữ lập trình Python, PyTorch và Scikit-learn (Network Agent):** Python là nền tảng cốt lõi phía Agent thu thập dữ liệu. Hệ thống vận hành theo kiến trúc **Deep-Online Fusion**: vừa bóc tách tên miền SNI/DNS và cổng dịch vụ qua Scapy, vừa đưa 78 đặc trưng từ CICFlowMeter vào `ResNet-18` (PyTorch) để trích xuất vector `512-d` Deep Embedding và kết hợp với `78` đặc trưng biến đổi `log1p` nạp vào mô hình `MLPClassifier` (Scikit-learn) học gia tăng. Trọng tài dung hợp chốt hạ nhãn hành vi chủ đạo theo trọng số số gói tin, đóng gói JSON kèm `client_ip` và gửi lên Backend qua HTTP POST.

---

## CHƯƠNG III: PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

### 3.2 Quy trình xử lý và Trích xuất đặc trưng *(Sửa cả 3 bước)*
**Nội dung mới thay thế:**
1. **Thu thập, Cô lập đa thiết bị và Trích xuất định danh (`Sniffing & Domain Extraction`):** Thư viện Scapy lắng nghe trên card mạng cấu hình (mặc định tự động dò hoặc chọn từ giao diện, ví dụ `ens37`). Cơ chế khống chế bộ nhớ sử dụng ngưỡng kép: thời gian chu kỳ tùy chỉnh (`10s / 15s / 30s(mặc định) / 60s`) và giới hạn **`10.000` gói tin/chu kỳ** để tránh tràn RAM. Gói tin sau thu thập được tách riêng theo từng `client_ip` (`identify_client_ip`, tự động loại bỏ IP của Gateway chính, DNS thượng nguồn và IP hạ tầng ảo `.254`). Tiếp theo, hệ thống trích xuất tên miền từ TLS SNI và DNS, áp dụng `BLACKLIST_KEYWORDS` để lọc nhiễu và `PRIORITY_KEYWORDS` để chọn tên miền sạch đại diện cho từng thiết bị.
2. **Trích xuất đặc trưng thống kê (`Flow-based Extraction`):** Chạy `CICFlowMeter` độc lập trên tệp PCAP của từng thiết bị để xuất vector **78 đặc trưng thống kê luồng** (`KAGGLE_COLUMNS`).
3. **Biến đổi đặc trưng kép (`Dual Feature Transformation`):**
   - *Nhánh ResNet-18:* Vector 78 đặc trưng được đệm về 81 phần tử, khử `NaN/Inf`, chuẩn hóa Min-Max về `[0, 1]`, định hình lại thành ma trận `9x9` và nhân bản 3 kênh tạo Tensor `(1, 3, 9, 9)`.
   - *Nhánh Deep-Online MLP:* Trích xuất `512-d` Deep Embedding từ lớp trước `fc` của ResNet-18 (trong cùng một lượt forward), ghép nối với `78` đặc trưng biến đổi `np.sign(x) * np.log1p(|x|)` tạo thành vector **`590` chiều (`float64`)** và chuẩn hóa qua `StandardScaler` trước khi đưa vào `MLPClassifier`.

### 3.3 Thiết kế Trạm tác vụ mạng (Network Agent) *(Sửa toàn bộ mục)*
**Nội dung mới thay thế:**
> Trạm tác vụ mạng vận hành theo kiến trúc **Deep-Online Fusion 3 trụ cột** (`ai/fusion_engine.py`, `ai/online_learner.py`, `ai/rules.py`):
>
> - **Trụ cột 1 — Rule-Based Engine (`rules.py`):** Đối chiếu tên miền sạch qua `SNI_RULES_ADVANCED` (bao gồm các CDN video/nhạc sạch như `googlevideo.com`, `tiktokcdn.com`, `video-*.fbcdn.net`, `scdn.co`, `zmdcdn.me`, `sndcdn.com`, `nixcdn.com`; nhóm chat `chat.zalo.me`, `zadn.vn`, `telegram`, `messenger`, `chat-e2ee.facebook`, `discord`; nhóm email `mail.google.com`, `inbox.google.com`, `outlook.live.com`, `substrate.office.com`; nhóm truyền tệp `drive.google.com`, `dropbox.com`...) và nhận diện UDP VoIP tại cổng STUN/RTP (`3478` hoặc `>= 10000`). Hệ thống **không** ép mù toàn bộ UDP/443 sang VoIP để tránh nhận nhầm luồng QUIC của YouTube/TikTok.
> - **Trụ cột 2 — Lõi Deep Learning ResNet-18 (`resnet_model.py`):** Tiếp nhận Tensor `(1, 3, 9, 9)` nạp từ `model_final_Application_Label.pth`, trả về đồng thời vector **512-d Deep Embedding**, nhãn dự đoán gốc và độ tự tin.
> - **Trụ cột 3 — Teacher–Student Deep-Online ML (`online_learner.py`):** Sử dụng `MLPClassifier(hidden_layer_sizes=(128, 64), activation='relu', alpha=0.01)` hỗ trợ `partial_fit`. Khi khởi động lần đầu chưa có checkpoint, hệ thống tự chạy `warm_start_from_csv()` (`30 epochs`) trên 5 tệp CSV mẫu (`01..05*.csv`) và lưu trạng thái tại `models/online_learner_state.pkl`. Khi vận hành trực tuyến, những luồng có tên miền rõ ràng hợp lệ (`Streaming`, `VoIP`, `chat`, `email`, `file_transfer`) được dùng làm **Teacher** để cập nhật trực tiếp cho **Student** (`MLPClassifier`), đồng thời theo dõi `Prequential Accuracy` và phát hiện trôi dữ liệu (`DRIFT`).
> - **Khối Trọng tài Dung hợp 6 luật (`parallel_fusion_predict`):**
>   - *Luật 1 (Lọc VPN/Ẩn danh thông minh):* Nếu luồng ẩn danh và ResNet-18 dự đoán chứa `VPN`, hệ thống vẫn kiểm tra `Online ML` trước; chỉ trả về `IGNORED` nếu `Online ML` chưa đủ tự tin (`< 0.45`).
>   - *Luật 2 (Đồng thuận tuyệt đối):* Chốt trực tiếp khi Rule-Based và ResNet-18 trùng khớp.
>   - *Luật 3 (Phân xử hệ sinh thái Google CDN):* Tách `googleusercontent.com` thành `email` (tiền tố `ci`, `lh`, `mail`) hoặc nhờ AI phân tách `file_transfer`/`email`.
>   - *Luật 4 (Phân tách Chat vs Gọi thoại):* Chuyển `chat` sang `VoIP` khi giao thức là UDP/3478 hoặc ResNet-18 dự đoán `VoIP` với độ tin cậy `> 0.50`.
>   - *Luật 5 (Xử lý luồng ẩn danh / tên miền mới `UNKNOWN`):* Ưu tiên hỏi **Deep-Online MLP** (chấp nhận nếu độ tự tin `>= 0.45`); nếu chưa đạt ngưỡng mới xét ResNet-18 (`> 0.50`), ngược lại trả về `Unknown`.
>   - *Luật 6 (Bảo toàn định danh cứng):* Giữ kết quả Rule-Based cho các tên miền định danh rõ ràng.
> - **Bầu chọn theo trọng số số gói tin (`select_dominant_label`):** Trong một chu kỳ 30s của một thiết bị, thay vì đếm ngang bằng mọi luồng, hệ thống tính tổng trọng số theo `tot_fwd_pkts + tot_bwd_pkts` của từng luồng để chọn nhãn hành vi chủ đạo, tránh việc hàng chục luồng nền 3–5 gói tin lật kèo luồng media chính (`VoIP`, `Streaming`, `file_transfer`).

### 3.4 Thiết kế Máy chủ Trung tâm (Backend Server) *(Bổ sung tính năng mới)*
**Nội dung mới bổ sung thêm đoạn cuối:**
> Ngoài chức năng nhận log thời gian thực (`/api/v1/save-log`) và xác thực JWT, Backend còn cung cấp:
> - **Quản lý Agent & Giao diện mạng động:** API `/api/v1/network-interfaces` dò danh sách card mạng khả dụng trên máy chủ và cho phép truyền tham số `interface` cùng chu kỳ thu thập `duration` (`10s–60s`) khi khởi chạy `live_pipeline.py`.
> - **Phân tích PCAP ngoại tuyến (`pcap_service.py`):** Cho phép người dùng tải lên tệp `.pcap`/`.pcapng`, tự động trích xuất đặc trưng bằng CICFlowMeter và phân loại qua cùng lõi **AI-Fusion** của hệ thống.
> - **Tự động nâng cấp Schema:** Tự động kiểm tra và bổ sung cột `client_ip` vào bảng `classification_history` khi khởi động nếu cơ sở dữ liệu cũ chưa có.

### 3.5.2 Từ điển dữ liệu (Data Dictionary) *(Bổ sung `client_ip` ở mục 2)*
**Nội dung mới bổ sung vào danh sách trường của `classification_history`:**
- `client_ip` (`String`): Địa chỉ IP của thiết bị đầu cuối phát sinh lưu lượng (ví dụ `192.168.50.10`), hỗ trợ giám sát và lọc lịch sử theo từng thiết bị.

---

## CHƯƠNG IV: TRIỂN KHAI HỆ THỐNG

### 4.1 Môi trường triển khai thực nghiệm *(Cập nhật hạ tầng 2 card mạng & FPT AX3000CV)*
**Nội dung mới thay thế:**
- **Môi trường Hệ điều hành và Hạ tầng Mạng (Gateway Mode):** Máy ảo **Linux Ubuntu 64-bit** được cấu hình với 2 giao diện mạng: card WAN (`ens33` nhận Internet qua VMware NAT) và card AP (`ens37` chế độ Bridged nối trực tiếp với Router Wi-Fi **FPT AX3000CV** ở chế độ Access Point). Kịch bản `setup_ap_gateway.sh` tự động gán IP tĩnh `192.168.50.1/24` cho `ens37`, chạy DHCP Server (`dnsmasq`) cấp dải `192.168.50.10–.100`, bật NAT `iptables`, ép chuẩn MTU (`TCPMSS --clamp-mss-to-pmtu`) và tắt `TSO/GSO/GRO` offload qua `ethtool` (giữ nguyên `tx/rx` checksum) để tối ưu tốc độ truyền tải cho thiết bị di động (**Xiaomi 11T 5G** tại IP `192.168.50.10`).
- **Lõi Xử lý & Trí tuệ Nhân tạo (Backend & AI Core):** Triển khai bằng Python trong môi trường ảo hóa `venv`, kết hợp `FastAPI`, `PyTorch` (nạp `model_final_Application_Label.pth`), `Scikit-learn` (`OnlineTrafficClassifier` lưu tại `online_learner_state.pkl`), `Scapy` và `CICFlowMeter`.
- **Hệ quản trị Cơ sở dữ liệu & Giao diện:** Giữ nguyên PostgreSQL (`network_db`) và ReactJS SPA đóng gói bằng Vite, cấu hình URL API/WebSocket động theo `window.location.hostname` để truy cập được từ nhiều thiết bị trong mạng LAN.

### 4.2.2 Giao diện Bảng điều khiển thời gian thực (Real-time Dashboard) *(Cập nhật 4 khu vực)*
**Nội dung mới thay thế các đoạn mô tả chi tiết:**
- **Thanh điều khiển thu thập (`Network Capture Control Center`):** Cho phép chọn động **Card mạng lắng nghe** (`ens37`, `ens33`...), chọn **Chu kỳ thu thập** (`10s / 15s / 30s / 60s`), xem trạng thái WebSocket và điều khiển `Start Sniffing` / `Stop Sniffing`.
- **Biểu đồ biến thiên lưu lượng (`Real-time Network Traffic`):** Đồ thị đường hiển thị biến động `Packet Count` theo từng chu kỳ cập nhật thời gian thực.
- **Biểu đồ phân phối nhãn AI (`AI Prediction Distribution`):** Biểu đồ tròn thống kê tỷ lệ 5 nhóm hành vi cốt lõi (`Streaming`, `VoIP`, `chat`, `email`, `file_transfer`) và `Unknown` theo bảng màu riêng biệt.
- **Bảng nhật ký luồng gói tin trực tiếp (`Live Packet Log Stream`):** Hiển thị tức thời qua WebSocket gồm: **Timestamp, Client IP (Thiết bị), Packet Count, AI Prediction Label, Destination / Websites**.

### 4.2.3 Giao diện Lịch sử lưu lượng (Traffic History Archive) *(Cập nhật bộ lọc)*
**Nội dung mới thay thế:**
- Bổ sung cột **`Client IP`** trong bảng lịch sử `classification_history` kèm phân trang.
- **Bộ lọc đa tiêu chí hoạt động đồng thời:** Hỗ trợ lọc kết hợp theo **Nhãn AI**, **Client IP thiết bị** và **Tìm kiếm từ khóa tên miền/IP**.
- **Xuất báo cáo CSV:** Cho phép xuất dữ liệu đã lọc ra tệp `.csv`.

### 4.2.4 Giao diện Phân tích PCAP, Cài đặt và Quản lý Tài khoản *(Mục mới bổ sung)*
**Nội dung mới:**
- **Phân tích tệp PCAP (`PcapAnalysis`):** Cho phép quản trị viên tải lên các tệp `.pcap` / `.pcapng` có sẵn để trích xuất đặc trưng và phân loại hành vi trực tiếp bằng lõi Deep-Online AI-Fusion ngay trên giao diện web.
- **Trang Cài đặt (`Settings`) & Tài khoản (`Account`):** Cung cấp cấu hình giao diện, thông tin trạng thái Agent/Backend và quản lý thông tin tài khoản người dùng đang đăng nhập.

### 4.3 Kết quả Đánh giá Thực nghiệm Mô hình *(Mục mới bổ sung — số liệu chính thức)*
**Nội dung mới (chèn kèm 2 hình `Loss_Curve_Deep_Online.png` và `Confusion_Matrix_Deep_Online.png`):**
- **Thiết lập dữ liệu thực nghiệm (Hold-out 80/20):** Tổng cộng **1.500 luồng sạch** thu thập trực tiếp từ thiết bị **Xiaomi 11T 5G (`192.168.50.10`)** qua Router **FPT AX3000CV** gồm 5 nhãn: `Streaming` (`400`), `file_transfer` (`221`), `email` (`403`), `VoIP` (`110`), `chat` (`366`); chia theo tỷ lệ phân tầng (`stratify=y, random_state=42`): **Train 80% (`1.200` luồng)** và **Test ẩn 20% (`300` luồng)**.
- **So sánh hiệu năng khi mù hoàn toàn tên miền (cấp từng luồng đơn lẻ trên Test 20%):**
  - **ResNet-18 thuần (Offline):** `12.00%` Accuracy (suy giảm mạnh do Concept Drift).
  - **Deep-Online MLP `(128, 64)` (`30 epochs`, `alpha=0.01`):** **`64.00%` Accuracy**, **`Macro F1 = 0.6811`**, **`Weighted F1 = 0.6363`** (**gấp 5.33 lần** mô hình ResNet-18 thuần).
- **Bảng chỉ số chi tiết trên Test 20% (`300` luồng ẩn):**
  - `VoIP`: Precision `0.8696` | Recall `0.9091` | F1 `0.8889` (`22` mẫu)
  - `file_transfer`: Precision `0.7000` | Recall `0.7955` | F1 `0.7447` (`44` mẫu)
  - `Streaming`: Precision `0.5876` | Recall `0.7125` | F1 `0.6441` (`80` mẫu)
  - `email`: Precision `0.7069` | Recall `0.5062` | F1 `0.5899` (`81` mẫu)
  - `chat`: Precision `0.5417` | Recall `0.5342` | F1 `0.5379` (`73` mẫu)
- **Biểu đồ & Ma trận nhầm lẫn:** Chèn hình `network_agent/evaluation/Loss_Curve_Deep_Online.png` (Log-Loss giảm từ `~0.99` xuống `~0.59` trên Train và ổn định ở `0.91–1.01` trên Test) và `network_agent/evaluation/Confusion_Matrix_Deep_Online.png` (`Streaming: 57/80`, `VoIP: 20/22`, `chat: 39/73`, `email: 41/81`, `file_transfer: 35/44`).

---

## CHƯƠNG V: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

### 5.1 Kết luận *(Cập nhật theo hệ thống cải tiến)*
**Nội dung mới thay thế các đoạn cần chỉnh:**
- **Tên đề tài đoạn mở đầu:** Đổi thành *“Xây dựng hệ thống phân loại lưu lượng mạng thời gian thực sử dụng Online Machine Learning”* cho đồng bộ với trang bìa.
- **Về mặt lý thuyết và phương pháp luận (ý 3):** Đổi thành đề xuất và chứng minh hiệu quả của **Kiến trúc Deep-Online Fusion 3 trụ cột** (Rule-Based + ResNet-18 512-d Embedding + Online `MLPClassifier`), giải quyết bài toán Concept Drift khi triển khai thực tế trên mạng di động (nâng Accuracy mù tên miền cấp từng luồng từ `12.00%` lên `64.00%`), kết hợp **bầu chọn có trọng số số gói tin** để chốt hành vi chuẩn xác theo từng chu kỳ thiết bị.
- **Về mặt kỹ thuật (ý 1, 2, 3):** Bổ sung việc triển khai Gateway đa thiết bị (`setup_ap_gateway.sh` với `ens37` nối FPT AX3000CV, tách riêng theo `client_ip`), cơ chế tự học Teacher–Student lưu trạng thái `online_learner_state.pkl`, phân tích tệp PCAP ngoại tuyến, và bộ lọc lịch sử đa tiêu chí trên React Dashboard.
- **Hạn chế còn tồn tại:**
  1. Cập nhật giới hạn chu kỳ thành `10–60s` và `10.000` gói tin/chu kỳ (Scapy vẫn có thể chịu áp lực CPU nếu lưu lượng tăng đột biến như tấn công DDoS).
  2. Các ứng dụng di động hiện đại thường dùng **DNS over HTTPS (DoH) nội bộ**, **QUIC (HTTP/3)** hoặc tái sử dụng kết nối nền khiến một số chu kỳ không thu được SNI/DNS (`websites: []`).
  3. Khi hoàn toàn mất tên miền ở cấp từng luồng HTTPS nhỏ lẻ, các hành vi `chat` và `email` vẫn có sự giao thoa nhất định (`64.00%` từng luồng), đòi hỏi kết hợp bầu chọn trọng số gói tin theo chu kỳ 30s.

### 5.2 Hướng phát triển trong tương lai *(Cập nhật mục AI Core)*
**Nội dung mới thay thế phần `Nâng cấp Mô hình Trí tuệ Nhân tạo (AI Core)`:**
- Tích hợp bộ phát hiện trôi dữ liệu thống kê **ADWIN** (thư viện `river`) kết hợp bộ nhớ phát lại cân bằng (Experience Replay) để chống quên nhãn cũ khi người dùng chỉ chạy một hành vi đơn lẻ trong thời gian dài.
- Nghiên cứu bóc tách định danh SNI trực tiếp từ gói tin **QUIC Initial (HTTP/3)** trên cổng UDP `443` và áp dụng các kiến trúc chuỗi thời gian (**CNN-LSTM / Transformer**) để nâng cao độ phân tách giữa `chat` và `email` khi ẩn tên miền.
- Nghiên cứu cơ chế **Học liên kết (Federated Learning)** cho phép nhiều Network Agent phân tán cập nhật trọng số `MLPClassifier` mà không cần gửi dữ liệu lưu lượng thô về máy chủ.

---

## DANH MỤC TÀI LIỆU THAM KHẢO *(Giữ nguyên 1–15, bổ sung 16–18)*
**Nội dung bổ sung thêm vào cuối danh sách:**
> 16. J. Gama, I. Žliobaitė, A. Bifet, M. Pechenizkiy, and A. Bouchachia, “A survey on concept drift adaptation,” *ACM Computing Surveys (CSUR)*, vol. 46, no. 4, pp. 1–37, 2014.
> 17. K. He, X. Zhang, S. Ren, and J. Sun, “Deep Residual Learning for Image Recognition,” in *Proc. IEEE Conference on Computer Vision and Pattern Recognition (CVPR)*, 2016, pp. 770–778.
> 18. Canadian Institute for Cybersecurity (CIC), “CICFlowMeter: Network Traffic Flow Generator and Analyzer,” University of New Brunswick, accessed in 2026.
