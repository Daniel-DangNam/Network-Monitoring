# BÀI THUYẾT TRÌNH BẢO VỆ ĐỒ ÁN TỐT NGHIỆP (CHI TIẾT)

**Đề tài:** *Development of a Real-Time Network Traffic Classification System Using Online Machine Learning*  
*(Xây dựng hệ thống phân loại lưu lượng mạng thời gian thực sử dụng Học máy trực tuyến)*  
**Tài liệu tham chiếu:** `BCBV_E22.pdf`

---

## PHẦN 1: MỞ ĐẦU & GIỚI THIỆU ĐỀ TÀI (Chương 1)

### 1.1. Bối cảnh & Vấn đề thực tế
- Trên cùng một hạ tầng mạng, người dùng truy cập đồng thời nhiều dịch vụ: xem video (`Streaming`), gọi thoại (`VoIP`), nhắn tin (`chat`), gửi nhận thư (`email`) và truyền tải tệp (`file_transfer`).
- Hai phương pháp truyền thống gặp giới hạn lớn:
  - **Port-based (theo cổng):** Ứng dụng hiện đại dùng cổng động hoặc dùng chung cổng `443` (HTTPS/QUIC).
  - **DPI (Deep Packet Inspection):** Kiểm tra nội dung gói tin nhưng tốn tài nguyên CPU và mất tác dụng khi payload bị mã hóa (TLS/HTTPS, QUIC/HTTP3).
- **Hạn chế của Deep Learning tĩnh (Offline):** Các mô hình Deep Learning huấn luyện trên tập dữ liệu cũ khi đưa vào mạng thực tế sẽ bị suy giảm hiệu năng nghiêm trọng do hiện tượng **Concept Drift** (thay đổi phân phối dữ liệu theo giao thức mới, thiết bị mới và hành vi người dùng). Thực nghiệm trong đồ án cho thấy mô hình **ResNet-18 thuần (Offline)** chỉ đạt **12.00% Accuracy** khi đánh giá trên lưu lượng di động thực tế trong điều kiện mù tên miền.

### 1.2. Mục tiêu & Đóng góp chính
- Phân loại lưu lượng TCP/UDP thời gian thực thành **5 nhóm hành vi**: `Streaming`, `VoIP`, `chat`, `email`, `file_transfer` (cùng 2 trạng thái xử lý ngoại lệ là `Unknown` và `IGNORED`).
- Đề xuất kiến trúc **Deep-Online Fusion** kết hợp 3 trụ cột: **Rule-Based Engine + ResNet-18 (512-d Deep Embedding) + Online MLP (`partial_fit`)**.
- Triển khai hoàn chỉnh hệ thống 3 phân hệ theo mô hình Client–Server: **Network Agent** $\rightarrow$ **Backend Server (FastAPI + PostgreSQL)** $\rightarrow$ **Frontend Dashboard (ReactJS + WebSocket)**.

---

## PHẦN 2: CƠ SỞ LÝ THUYẾT & GIẢI THÍCH CHI TIẾT CÁC CÔNG THỨC (Chương 2)

### 2.1. Định danh gói tin và Luồng mạng hai chiều
- **5-Tuple:** Mỗi gói tin IP được định danh bằng bộ 5 thuộc tính:
  $$\text{5-Tuple} = (\text{Source IP},\ \text{Destination IP},\ \text{Source Port},\ \text{Destination Port},\ \text{Protocol})$$
- **Bidirectional Flow (Luồng hai chiều):** Các gói tin có cùng 5-Tuple (tính cả 2 chiều gửi–nhận giữa hai đầu cuối) trong một cửa sổ thời gian được gom thành 1 luồng mạng, tách thành chiều đi (**Forward**) và chiều về (**Backward**). Từ đó, công cụ `CICFlowMeter` trích xuất **78 đặc trưng thống kê** (thời lượng luồng, kích thước gói, khoảng thời gian giữa các gói `IAT`, tốc độ truyền `Flow Bytes/s`, cờ TCP `SYN/ACK/FIN/RST/PSH`, thời gian `Active/Idle`, tỷ lệ `Down/Up Ratio`) mà không cần giải mã payload.

### 2.2. Kiến trúc ResNet-18 & Công thức cốt lõi
1. **Khối Residual (Skip Connection):**
   Thay vì ép các lớp tích chập học trực tiếp ánh xạ $H(x)$, ResNet học phần dư $F(x) = H(x) - x$, từ đó đầu ra trước hàm kích hoạt là:
   $$H(x) = F(x) + x$$
   - $x$: vector/tensor đầu vào của khối residual (được nối tắt trực tiếp qua nhánh skip connection).
   - $F(x)$: phép biến đổi qua các lớp tích chập ở nhánh chính.
   - **Ý nghĩa:** Khi mạng sâu (18 lớp, chia 4 nhóm block với số kênh `64, 128, 256, 512`), đường nối tắt $+ x$ giúp gradient truyền ngược dễ dàng, tránh suy biến/triệt tiêu đạo hàm.

2. **Hàm Softmax (chuyển Logits thành xác suất):**
   $$p_k = \frac{\exp(z_k)}{\sum_{j=1}^{K} \exp(z_j)}$$
   - $z_k$: giá trị thô (logit) của lớp thứ $k$ trước khi chuẩn hóa.
   - $K$: tổng số lớp đầu ra (với ResNet-18 là $K = 11$ nhãn gốc; với Online MLP là $K = 5$ nhóm hành vi).
   - $\exp(\cdot)$: hàm mũ $e^{z_k}$ đảm bảo mọi giá trị đều dương; chia cho tổng $\sum_{j=1}^K \exp(z_j)$ giúp tổng xác suất các lớp $\sum_{k=1}^K p_k = 1$. Nhãn dự đoán là lớp có $p_k$ lớn nhất.
   - **Vai trò trong hệ thống:** ResNet-18 chạy ở chế độ `eval` với trọng số đóng băng (không train lại) để trả về **vector Deep Embedding 512 chiều**, nhãn thô và độ tin cậy Softmax.

### 2.3. Các công thức Tiền xử lý kép (Dual Feature Transformation)
Do 78 đặc trưng lưu lượng có đơn vị và dải giá trị chênh lệch rất lớn (từ vài mili-giây đến hàng triệu byte/s), hệ thống biến đổi song song cho 2 nhánh:

1. **Nhánh ResNet-18 — Chuẩn hóa Min-Max:**
   Đệm thêm 3 số `0` vào cuối vector 78 chiều để thành vector 81 phần tử, xử lý `NaN/Inf`, rồi chuẩn hóa:
   $$x_i' = \frac{x_i - x_{\min}}{x_{\max} - x_{\min}}$$
   - $x_i$: giá trị đặc trưng thứ $i$; $x_{\min}, x_{\max}$: giá trị nhỏ nhất và lớn nhất trong vector đang xét (nếu $x_{\max} = x_{\min}$ thì gán bằng vector 0 để tránh chia cho 0).
   - **Ý nghĩa:** Đưa toàn bộ giá trị về đoạn $[0, 1]$, sau đó reshape thành ma trận $9 \times 9$ và nhân bản thành 3 kênh giống nhau để khớp tensor đầu vào `(1, 3, 9, 9)` của ResNet-18.

2. **Nhánh Deep-Online MLP — Log-transform bảo toàn dấu & Ghép nối 590 chiều:**
   $$x_i' = \text{sign}(x_i) \times \ln(1 + |x_i|)$$
   - $\text{sign}(x_i)$: dấu của $x_i$ ($+1$, $-1$ hoặc $0$).
   - $\ln(1 + |x_i|)$: phép log tự nhiên cộng 1 để tránh $\ln(0)$ khi $x_i = 0$.
   - **Ý nghĩa:** Lưu lượng mạng thường lệch phải rất mạnh (heavy-tailed). Phép biến đổi này nén dải giá trị lớn về thang logarit mượt hơn nhưng **vẫn giữ nguyên dấu âm/dương** của dữ liệu gốc.
   - Tiếp theo, ghép nối vector đặc trưng sâu $e \in \mathbb{R}^{512}$ từ ResNet-18 với vector thống kê đã log-transform $x' \in \mathbb{R}^{78}$:
     $$z = [e;\ x'] \in \mathbb{R}^{590}$$

3. **Chuẩn hóa Z-score (`StandardScaler` hỗ trợ `partial_fit`):**
   $$z_i' = \frac{z_i - \mu_i}{\sigma_i}$$
   - $\mu_i, \sigma_i$: trung bình và độ lệch chuẩn của thuộc tính thứ $i$ trong vector 590 chiều (nếu $\sigma_i = 0$, scaler chia cho `1`).
   - **Ý nghĩa:** Đưa mọi chiều dữ liệu về phân phối có trung bình 0 và phương sai 1 giúp thuật toán tối ưu `Adam` của MLP hội tụ nhanh, đồng thời `StandardScaler.partial_fit()` cập nhật dần $\mu_i, \sigma_i$ khi có luồng dữ liệu mới mà không cần đọc lại dữ liệu cũ.

### 2.4. Mạng Online MLP & Cơ chế Học trực tuyến Teacher–Student
1. **Phép tính tầng ẩn MLP & Hàm kích hoạt ReLU:**
   $$a = \text{ReLU}(Wx + b), \qquad \text{ReLU}(x) = \max(0, x)$$
   - $W$: ma trận trọng số; $b$: vector độ lệch (bias); $x$: đầu vào tầng (đã chuẩn hóa `float64`).
   - Kiến trúc mạng MLP gồm `590 -> 128 -> 64 -> 5` (tối ưu `Adam`, hệ số điều chuẩn L2 `alpha = 0.01`, `lr = 0.001`).
   - Hỗ trợ cập nhật gia tăng từng mẫu/mini-batch qua `partial_fit`.

2. **Đánh giá Prequential (Test-then-Train) & Phát hiện Concept Drift:**
   - **Prequential Accuracy:** Mỗi mẫu mới đến (có nhãn giả từ Teacher `Rule-Based`) được dự đoán **trước** để chấm điểm, rồi mới dùng để học:
     $$A_T = \frac{1}{T} \sum_{t=1}^{T} I(\hat{y}_t = y_t)$$
     Trong đó $T$ là tổng số lượt đánh giá, $I(\hat{y}_t = y_t)$ là hàm chỉ thị nhận giá trị `1` nếu dự đoán $\hat{y}_t$ khớp nhãn tham chiếu $y_t$, và `0` nếu sai.
   - **Phát hiện Concept Drift:** Hệ thống duy trì cửa sổ trượt 40 mẫu gần nhất (kích hoạt kiểm tra khi có $\ge 20$ mẫu) và tính độ sụt giảm:
     $$\Delta A = A_{\text{total}} - A_{\text{recent}}$$
     Nếu $\Delta A > 0.15$ (độ chính xác gần đây tụt quá 15% so với tích lũy), hệ thống bật cờ `drift_detected` và ghi cảnh báo `DRIFT` vào log.

### 2.5. Các chỉ số đánh giá hiệu năng mô hình
Dựa trên 4 đại lượng trong Ma trận nhầm lẫn ($TP$: đoán đúng lớp mục tiêu, $TN$: đoán đúng không thuộc lớp mục tiêu, $FP$: đoán nhầm lớp khác thành lớp mục tiêu, $FN$: bỏ sót lớp mục tiêu):

- **Accuracy:** Tỷ lệ dự đoán đúng trên toàn bộ tập kiểm tra:
  $$\text{Accuracy} = \frac{\text{Số mẫu dự đoán đúng}}{\text{Tổng số mẫu}}$$
- **Precision (Độ chính xác dương):** Trong các mẫu mô hình *phán* là lớp $k$, có bao nhiêu % thực sự đúng là lớp $k$:
  $$\text{Precision} = \frac{TP}{TP + FP}$$
- **Recall (Độ phủ / Độ nhạy):** Trong tổng số mẫu *thực tế* của lớp $k$, mô hình bắt đúng được bao nhiêu %:
  $$\text{Recall} = \frac{TP}{TP + FN}$$
- **F1-score & Macro F1:** Trung bình điều hòa giữa Precision và Recall (cân bằng cả độ chắc và độ phủ):
  $$F_1 = \frac{2 \times \text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}}, \qquad F_{1,\text{macro}} = \frac{1}{K} \sum_{k=1}^{K} F_{1,k}$$
  - **Macro Avg** lấy trung bình cộng đều cho $K=5$ lớp (đánh giá công bằng cả lớp ít mẫu như `VoIP`).
  - **Weighted Avg** lấy trung bình có trọng số theo số mẫu (`Support`) của từng lớp.
- **Hàm mất mát Log-Loss (Cross-Entropy đa lớp):**
  $$\text{Log-Loss} = -\frac{1}{N} \sum_{i=1}^{N} \sum_{k=1}^{K} y_{ik} \ln(p_{ik})$$
  - $N$: số mẫu đánh giá; $y_{ik} \in \{0, 1\}$: nhãn thật dạng one-hot; $p_{ik}$: xác suất mô hình dự đoán mẫu $i$ thuộc lớp $k$.
  - **Ý nghĩa:** Nếu nhãn thật là $k$ ($y_{ik} = 1$) mà mô hình dự đoán xác suất $p_{ik}$ càng thấp thì $-\ln(p_{ik})$ phạt càng nặng. Log-Loss càng nhỏ chứng tỏ xác suất mô hình đưa ra càng sát thực tế và tự tin đúng chỗ.

---

## PHẦN 3: THIẾT KẾ HỆ THỐNG & QUY TRÌNH TỪ BẮT 1 GÓI TIN ĐẾN KẾT QUẢ (Chương 3)

### 3.1. Hạ tầng Gateway đa thiết bị
- Máy ảo Ubuntu đóng vai trò Gateway với 2 card mạng: `ens33` (NAT ra Internet) và `ens37` (Bridged nối trực tiếp Router Wi-Fi FPT AX3000CV ở chế độ Access Point).
- Script `setup_ap_gateway.sh` gán IP tĩnh `192.168.50.1/24` cho `ens37`, chạy DHCP (`dnsmasq`) cấp IP `192.168.50.10–.100`, bật IP Forwarding & NAT, kẹp MSS (`TCPMSS --clamp-mss-to-pmtu`) và tắt hardware offload (`TSO/GSO/GRO`) qua `ethtool` (giữ `tx/rx checksum`).
- **Lý do bắt tại `ens37`:** Nhìn thấy trực tiếp `client_ip` nội bộ của từng thiết bị trước khi bị NAT ra Internet.

### 3.2. Workflow End-to-End: Từ lúc bắt 1 gói tin đến khi ra kết quả dự đoán

```mermaid
flowchart TD
    A["1. Capture Thread (Scapy trên ens37)<br/>Chu kỳ 30s, tối đa 10,000 gói"] --> B["2. Processing Thread & Tách IP<br/>identify_client_ip() + Trích SNI/DNS"]
    B --> C["3. Gom luồng 5-Tuple (CICFlowMeter)<br/>Xuất 78 đặc trưng thống kê (KAGGLE_COLUMNS)"]
    C --> D1["Nhánh 1: Min-Max -> (1,3,9,9)<br/>ResNet-18 (eval) -> 512-d embedding + nhãn thô + Softmax"]
    C --> D2["Nhánh 2: Log-transform 78-d + ghép 512-d<br/>Vector 590-d -> StandardScaler -> Online MLP"]
    D1 --> E["4. Teacher-Student (learn_one)<br/>Nếu có domain hợp lệ: Test-then-Train -> partial_fit -> lưu .pkl"]
    D2 --> E
    D1 --> F["5. Decision-Level Fusion<br/>parallel_fusion_predict() - 6 luật ưu tiên"]
    D2 --> F
    B --> F
    F --> G["6. Packet-Weighted Voting<br/>w_i = max(N_fwd + N_bwd, 1) -> S(c) -> y_dominant"]
    G --> H["7. Backend & Dashboard<br/>POST /api/v1/save-log -> PostgreSQL -> WebSocket /ws/realtime"]
```

**Chi tiết từng bước xử lý:**

1. **Bước 1 — Bắt gói tin (`Capture Thread`):**
   - Thư viện `Scapy` lắng nghe lưu lượng TCP/UDP trên card `ens37` theo chu kỳ cấu hình (`10s / 15s / 30s / 60s`, mặc định `30s`), giới hạn tối đa `10,000` gói/chu kỳ để tránh tràn RAM.
   - Hết chu kỳ, gói tin được lưu thành file `.pcap` trung gian và đẩy vào hàng đợi (`Queue`) cho `Processing Thread`, giúp `Capture Thread` bắt tiếp chu kỳ mới mà không bị rớt gói.

2. **Bước 2 — Tách thiết bị & Trích xuất định danh (`identify_client_ip` + SNI/DNS):**
   - Tách gói theo từng IP thiết bị đầu cuối (`client_ip`), loại trừ IP Gateway, DNS upstream và các IP kết thúc bằng `.254`.
   - Trích tên miền từ trường **SNI** trong gói `TLS Client Hello` và các bản ghi **DNS**.
   - Lọc bỏ domain rác/quảng cáo/telemetry bằng `BLACKLIST_KEYWORDS` (như `doubleclick`, `analytics`, `telemetry`, `graph.facebook`, `scontent`) và ưu tiên domain dịch vụ mục tiêu qua `PRIORITY_KEYWORDS` (thứ tự ưu tiên: TLS SNI priority $\rightarrow$ DNS priority $\rightarrow$ TLS SNI phổ biến nhất $\rightarrow$ DNS phổ biến nhất). Có bộ nhớ đệm `last_domain_by_client` dùng hỗ trợ chu kỳ kế tiếp nếu chu kỳ hiện tại không bắt được domain mới.

3. **Bước 3 — Gom luồng & Trích xuất 78 đặc trưng (`CICFlowMeter`):**
   - Xuất PCAP riêng cho từng thiết bị, chạy `CICFlowMeter` để gom gói theo **5-Tuple** thành Bidirectional Flows và xuất CSV.
   - `pandas` xử lý `NaN/Inf`, sắp xếp đúng **78 cột** theo `KAGGLE_COLUMNS`.

4. **Bước 4 — Biến đổi kép & Suy luận song song:**
   - **ResNet-18** chạy 1 lượt forward pass (`extract_deep_embedding`) trả về: vector `512-d`, nhãn thô (11 lớp, có cả prefix `VPN`), và xác suất Softmax.
   - **Online MLP** nhận vector `590-d` (512-d embedding + 78-d log-transform) đã chuẩn hóa `StandardScaler` để dự đoán 5 lớp hành vi.

5. **Bước 5 — Tự học trực tuyến Teacher–Student (`learn_one`):**
   - Nếu luồng có domain hợp lệ và `Rule-Based` định danh được 1 trong 5 lớp mục tiêu: thực hiện **Test-then-Train** (dự đoán trước để cập nhật `Prequential Accuracy` và kiểm tra ngưỡng `DRIFT` $\Delta A > 0.15$), sau đó gọi `partial_fit` cập nhật cả `StandardScaler` lẫn `MLPClassifier`, lưu trạng thái ra `models/online_learner_state.pkl`.

6. **Bước 6 — Hợp nhất tầng quyết định (`parallel_fusion_predict` — 6 luật ưu tiên):**
   Thay vì lấy trung bình xác suất, hệ thống đánh giá tuần tự **6 luật trọng tài** cho từng luồng:
   - **Luật 1 (VPN / Ẩn danh):** Không có domain, Rule-Based không ra VoIP, ResNet-18 đoán nhãn chứa `VPN` $\rightarrow$ nếu MLP dự đoán hợp lệ với confidence $\ge 0.45$ thì lấy nhãn MLP, ngược lại trả `IGNORED`.
   - **Luật 2 (Đồng thuận):** Rule-Based khớp với nhãn thô hoặc nhãn gốc (đã bỏ prefix `VPN`) của ResNet-18 $\rightarrow$ chốt ngay kết quả Rule-Based.
   - **Luật 3 (Google CDN Ecosystem):** Domain `googleusercontent.com` chứa tiền tố `ci`, `lh` hoặc `mail` $\rightarrow$ chốt `Email`; các trường hợp `google_ecosystem` còn lại $\rightarrow$ lấy nhãn ResNet-18 nếu là `Email` hoặc `File Transfer`, ngược lại mặc định `File Transfer`.
   - **Luật 4 (Phân biệt Chat & VoIP):** Ứng dụng nhắn tin dùng UDP hoặc port `3478`: nếu Rule-Based ra `Chat` nhưng ResNet-18 đoán `VoIP` với confidence $> 0.50$ $\rightarrow$ ghi đè thành `VoIP`.
   - **Luật 5 (Xử lý Unknown khi mất domain):** Khi Rule-Based trả `UNKNOWN` $\rightarrow$ ưu tiên **Online MLP** nếu nhãn hợp lệ & confidence $\ge 0.45$; nếu không đạt mới xét **ResNet-18** với confidence $> 0.50$; vẫn không đạt $\rightarrow$ `Unknown`.
   - **Luật 6 (Bảo toàn Rule-Based):** Các domain đã nhận diện rõ còn lại $\rightarrow$ giữ nguyên kết quả Rule-Based.

7. **Bước 7 — Bầu chọn theo trọng số gói tin (`Packet-Weighted Voting`) & Đẩy Dashboard:**
   - Trọng số của luồng thứ $i$ là tổng số gói tin hai chiều:
     $$w_i = \max(N_{\text{fwd}, i} + N_{\text{bwd}, i},\ 1)$$
   - Điểm tổng hợp của nhãn $c$ (loại bỏ `IGNORED`, giữ `Unknown`):
     $$S(c) = \sum_{i} w_i \times I(\hat{y}_i = c)$$
   - Nhãn hành vi chủ đạo của thiết bị trong chu kỳ:
     $$y_{\text{dominant}} = \arg\max_{c} S(c)$$
   - *Ví dụ minh họa:* Trong 1 chu kỳ, nếu thiết bị có 2 luồng `Streaming` (tổng 300 gói) và 3 luồng `chat` chạy nền (tổng 20 gói), đếm số luồng đơn thuần sẽ chọn nhầm `chat`, nhưng **Packet-Weighted Voting** tính $S(\text{Streaming}) = 300 > S(\text{chat}) = 20$ nên chốt đúng `Streaming`.
   - Agent đóng gói JSON (`timestamp`, `client_ip`, `ai_prediction`, `packet_count`, `websites`) gửi `POST /api/v1/save-log` $\rightarrow$ Backend (FastAPI) lưu **PostgreSQL** (`classification_history`) và broadcast qua **WebSocket `/ws/realtime`** $\rightarrow$ **React Dashboard** cập nhật tức thì.

---

## PHẦN 4: THỰC NGHIỆM, BẢNG SỐ LIỆU & GIẢI THÍCH 2 BIỂU ĐỒ (Chương 4)

### 4.1. Bảng 4.1 — Phân bố bộ dữ liệu thực nghiệm (80/20 Stratified Hold-out)
Thu thập **1,500 luồng sạch** từ thiết bị di động (`192.168.50.10`) qua Ubuntu Gateway, chia theo tỷ lệ 80% Train (1,200 luồng) / 20% Test (300 luồng) giữ nguyên phân bố lớp (`stratify=y, random_state=42`):

| Lớp hành vi | Tổng số luồng | Tập Train (80%) | Tập Test (20%) | Tỷ lệ (%) |
| :--- | :---: | :---: | :---: | :---: |
| **Streaming** | 400 | 320 | 80 | 26.67% |
| **email** | 403 | 322 | 81 | 26.87% |
| **chat** | 366 | 293 | 73 | 24.40% |
| **file_transfer** | 221 | 177 | 44 | 14.73% |
| **VoIP** | 110 | 88 | 22 | 7.33% |
| **Tổng cộng** | **1,500** | **1,200** | **300** | **100.00%** |

### 4.2. Bảng 4.2 — So sánh hiệu năng trong điều kiện mù hoàn toàn tên miền
Thử nghiệm trên **300 luồng Test** ở mức **từng luồng đơn lẻ** và **che hoàn toàn SNI/DNS** (tắt Rule-Based):

| Mô hình đánh giá | Cấu hình chính | Accuracy | Macro F1 | Weighted F1 |
| :--- | :--- | :---: | :---: | :---: |
| **Standalone ResNet-18 (Offline)** | Trọng số pre-trained (không học trực tuyến) | **12.00%** | — | — |
| **Deep-Online MLP (128, 64)** | Vector 590-d, 30 epochs, `alpha = 0.01` | **64.00%** | **0.6811** | **0.6363** |

- **Nhận xét:** Deep-Online MLP nâng Accuracy từ **12.00% lên 64.00%** (**tăng gấp 5.33 lần**), chứng minh việc kết hợp deep embedding với đặc trưng thống kê qua MLP học gia tăng khắc phục hiệu quả Concept Drift ngay cả khi mất hoàn toàn thông tin tên miền.

### 4.3. Giải thích chi tiết Bảng 4.3 — Chỉ số từng lớp trên 300 luồng Test (mù tên miền)

| Lớp hành vi | Precision | Recall | F1-score | Support (Số mẫu Test) |
| :--- | :---: | :---: | :---: | :---: |
| **VoIP** | **0.8696** | **0.9091** | **0.8889** | 22 |
| **file_transfer** | **0.7000** | **0.7955** | **0.7447** | 44 |
| **Streaming** | 0.5876 | 0.7125 | 0.6441 | 80 |
| **email** | **0.7069** | 0.5062 | 0.5899 | 81 |
| **chat** | 0.5417 | 0.5342 | 0.5379 | 73 |
| **Accuracy** | — | — | **0.6400** | **300** |
| **Macro Avg** | **0.6812** | **0.6915** | **0.6811** | **300** |
| **Weighted Avg** | **0.6458** | **0.6400** | **0.6363** | **300** |

**Phân tích chi tiết từng dòng trong Bảng 4.3 (đối chiếu trực tiếp với Confusion Matrix):**
1. **`VoIP` (F1 = 0.8889 — cao nhất):**
   - `Recall = 0.9091` (bắt đúng **20/22** luồng thực tế) và `Precision = 0.8696` (trong 23 luồng mô hình đoán là VoIP thì đúng 20, chỉ nhầm 1 Streaming và 2 email sang).
   - **Lý do:** Cuộc gọi thoại thời gian thực có nhịp độ gửi gói (packet pacing) đều đặn và kích thước gói nhỏ rất đặc trưng, khác biệt rõ với các luồng web thông thường.
2. **`file_transfer` (F1 = 0.7447 — cao thứ hai):**
   - `Recall = 0.7955` (bắt đúng **35/44** luồng), `Precision = 0.7000`.
   - **Lý do:** Truyền tải tệp thường tạo ra các gói dữ liệu lớn chạm ngưỡng MTU và duy trì luồng truyền tải liên tục. 9 luồng bị sót chủ yếu rơi vào nhóm `chat` (do các luồng nhỏ/khởi tạo kết nối giống nhau).
3. **`Streaming` (F1 = 0.6441):**
   - `Recall = 0.7125` (đúng **57/80** luồng — độ phủ tốt), nhưng `Precision = 0.5876` thấp hơn do mô hình bị xu hướng kéo nhầm các luồng `email` (23 luồng) và `chat` (15 luồng) vào `Streaming`.
4. **`email` (F1 = 0.5899) — Điểm đáng chú ý:**
   - `Precision = 0.7069` khá cao (đoán 58 luồng là email thì đúng tới **41**), nhưng `Recall = 0.5062` (chỉ bắt được **41/81** luồng thực tế; 40 luồng còn lại bị nhầm sang `Streaming` 23 luồng và `chat` 13 luồng).
   - **Lý do:** Nhiều phiên HTTPS ngắn tải nội dung hoặc đính kèm nhỏ trong Gmail/Outlook có phân bố kích thước gói và thời lượng luồng tương đồng với `chat` hoặc đoạn tải media của `Streaming`.
5. **`chat` (F1 = 0.5379 — thấp nhất khi mù tên miền):**
   - `Precision = 0.5417`, `Recall = 0.5342` (đúng **39/73** luồng).
   - **Lý do:** Các phiên nhắn tin (Zalo/Telegram) dùng HTTPS/TLS ngắn, dung lượng nhỏ, rất dễ giao thoa về mặt thống kê với `email` (11 luồng) và `Streaming` (15 luồng) khi bị che hoàn toàn tên miền.
6. **Vì sao `Macro F1` (0.6811) cao hơn `Weighted F1` (0.6363)?**
   - Vì lớp `VoIP` (F1 = 0.8889) và `file_transfer` (F1 = 0.7447) có số mẫu ít (`support` = 22 và 44), khi tính **Macro Avg** (chia đều cho 5 lớp) thì hai lớp điểm cao này kéo điểm trung bình lên `0.6811`; còn **Weighted Avg** nhân theo số mẫu nên bị ảnh hưởng nhiều hơn bởi hai lớp đông mẫu là `email` (81) và `chat` (73).

### 4.4. Giải thích chi tiết 2 Biểu đồ đánh giá

1. **Biểu đồ 1 — Đường cong Log-Loss và Accuracy qua 30 Epochs (`Figure 4.7` trong PDF / `Figure 4.1` ở Mục lục hình):**
   - **Đường Train Log-Loss:** Giảm đều từ **~0.99** (epoch 1) xuống **~0.59** (epoch 30) $\rightarrow$ chứng minh mạng MLP học tốt và khai thác được thông tin hữu ích từ vector kết hợp 590 chiều.
   - **Đường Hold-out Test Log-Loss:** Dao động ổn định trong khoảng **0.91 – 1.01** xuyên suốt 30 epochs và **không có xu hướng tăng vọt ngược (không phân kỳ)** $\rightarrow$ chứng tỏ hệ số điều chuẩn L2 (`alpha = 0.01`) kiểm soát tốt hiện tượng **Overfitting** dù tập huấn luyện chỉ có 1,200 mẫu.

2. **Biểu đồ 2 — Ma trận nhầm lẫn Confusion Matrix trên 300 luồng Test (`Figure 4.8` trong PDF / `Figure 4.2` ở Mục lục hình):**
   - **Đường chéo chính (192/300 luồng đúng = 64.00%):** `VoIP` 20/22 (90.91%), `file_transfer` 35/44 (79.55%), `Streaming` 57/80 (71.25%), `email` 41/81 (50.62%), `chat` 39/73 (53.42%).
   - **Ý nghĩa thực tiễn:** Toàn bộ nhầm lẫn lớn nằm ở các phiên HTTPS ngắn giữa `chat` và `email` khi ép đánh giá ở mức **1 luồng đơn lẻ + mù hoàn toàn tên miền**. Trong vận hành thực tế, hệ thống khắc phục triệt để nhược điểm này bằng cách kết hợp **3 trụ cột Decision-Level Fusion** (tận dụng SNI/DNS khi có) và **Packet-Weighted Voting** trên toàn chu kỳ 30 giây, không để vài luồng HTTPS nhỏ làm sai lệch hành vi tổng thể của thiết bị.

---

## PHẦN 5: KẾT LUẬN & HƯỚNG PHÁT TRIỂN (Chương 5)

- **Kết luận:** Xây dựng thành công hệ thống giám sát và phân loại lưu lượng mạng thời gian thực đa thiết bị theo kiến trúc Deep-Online Fusion, giải quyết bài toán Concept Drift (tăng Accuracy mù tên miền từ 12% lên 64%), tích hợp tự học Teacher–Student lưu state qua `online_learner_state.pkl` và Dashboard trực quan.
- **3 Hạn chế & Hướng phát triển:**
  1. Tối ưu tầng bắt gói (chuyển từ Scapy sang `libpcap/C++` hoặc `eBPF/XDP`) để giảm tải CPU khi lưu lượng tăng đột biến.
  2. Nghiên cứu trích xuất SNI từ gói `QUIC Initial` (UDP/443) để khắc phục trường hợp DoH/HTTP3 làm trống danh sách tên miền.
  3. Tích hợp bộ phát hiện drift thống kê **ADWIN** + **Experience Replay** (chống Catastrophic Forgetting), dùng **CNN-LSTM / Transformer** cho chuỗi thời gian gói tin để tách bạch `chat` và `email`, và mở rộng **Federated Learning** cho nhiều Agent phân tán.
