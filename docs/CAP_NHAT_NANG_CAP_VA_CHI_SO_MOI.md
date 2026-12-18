# CẬP NHẬT NÂNG CẤP HỆ THỐNG, KẾT QUẢ CHỈ SỐ MỚI & CÁC MỤC CẦN SỬA TRONG BÁO CÁO

**So với bản báo cáo gần nhất:** `BCBV_E22.pdf` / `BCBV_E22_updated.docx`  
**Phạm vi cập nhật code đã push lên `main`:** `d76a4f5` $\rightarrow$ `0201ec1`

---

## 1. CÁC NÂNG CẤP KỸ THUẬT MỚI SO VỚI BÁO CÁO GẦN NHẤT

1. **Lọc traffic nền khi thiết bị nghỉ (`Idle Filter` — `network_agent/live_pipeline.py`):**
   - Trong chu kỳ thu thập 30s, nếu một thiết bị có tổng số gói tin **`< 80` gói VÀ không bắt được tên miền dịch vụ** (`not visited_websites`), Agent tự động bỏ qua (`💤 [IDLE]`), xóa cache tên miền cũ của thiết bị đó, không chạy CICFlowMeter/AI đoán bừa và không đẩy lên Dashboard.
2. **Giới hạn TTL = 1 chu kỳ cho `last_domain_by_client` & Mở rộng `BLACKLIST_KEYWORDS` (`network_agent/live_pipeline.py`):**
   - Tên miền đệm `last_domain_by_client` chỉ còn hiệu lực **1 chu kỳ** (thay vì giữ vô thời hạn), giúp tránh dính tên miền ứng dụng cũ khi người dùng đã tắt app hoặc chuyển sang màn hình chính.
   - Bổ sung vào `BLACKLIST_KEYWORDS` các dịch vụ push/telemetry chạy ngầm: `frontier.tiktokv`, `tiktokv.com`, `onedscolprd`, `applicationinsights.azure`.
3. **Mở rộng cổng VoIP ẩn danh & Siết ngưỡng tin cậy (`network_agent/ai/fusion_engine.py`):**
   - Bổ sung cổng UDP **`4200`** (Zalo Call) và **`8801, 8802`** (Zoom) vào điều kiện nhận diện VoIP ẩn danh bên cạnh `3478` và `>= 10000` (vẫn giữ nguyên quy tắc không ép UDP `443`).
   - Nâng ngưỡng tin cậy ở **Luật 1** và **Luật 5** từ `0,45` (`Online MLP`) / `0,50` (`ResNet-18`) lên **`>= 0,65`** (`Online MLP`) và **`> 0,70`** (`ResNet-18`) để các luồng nền mơ hồ trả về **`Unknown`** thay vì đoán bừa.
4. **Tích hợp Balanced Experience Replay chống Catastrophic Forgetting (`network_agent/ai/online_learner.py`):**
   - Trang bị bộ đệm cân bằng `_replay_buffer` lưu tối đa **50 mẫu/lớp** cho cả 5 lớp mục tiêu.
   - Trong mỗi lần `learn_one()`, hệ thống ghép mẫu mới với **1 mẫu đại diện ngẫu nhiên từ mỗi lớp còn lại** thành mini-batch cân bằng trước khi gọi `partial_fit()`, ngăn mô hình quên các lớp cũ khi người dùng chạy một dịch vụ (ví dụ TikTok/YouTube) trong thời gian dài.
5. **Ánh xạ tên miền theo từng luồng trong `PCAP Analyzer` (`backend_api/app/services/pcap_service.py`):**
   - Khắc phục lỗi lấy cứng `websites[0]` cho mọi luồng: xây dựng bảng `ip_domain_map` từ các bản ghi DNS `DNSRR` và `TLS SNI` để truyền đúng tên miền tương ứng cho từng luồng qua `parallel_fusion_predict`, giúp tệp `.pcap` chứa nhiều dịch vụ hiển thị đầy đủ các nhãn hành vi.

---

## 2. KẾT QUẢ CHỈ SỐ THỰC NGHIỆM MỚI NHẤT (ĐÃ CHẠY KIỂM CHỨNG TRÊN UBUNTU)

### 2.1. Hiệu năng trên 300 luồng Test mù tên miền (80/20 Stratified Hold-Out, 30 epochs, có Experience Replay)
- **Accuracy:** **62,67%** (so với ResNet-18 thuần 12,00%: tăng gấp **5,22 lần**)
- **Macro F1-score:** **0,6722** | **Weighted F1-score:** **0,6238**

| Lớp hành vi | Precision | Recall | F1-score | Support |
| :--- | :---: | :---: | :---: | :---: |
| **VoIP** | 0,8696 | 0,9091 | **0,8889** | 22 |
| **file_transfer** | 0,7234 | 0,7727 | **0,7473** | 44 |
| **Streaming** | 0,5567 | 0,6750 | **0,6102** | 80 |
| **email** | 0,6406 | 0,5062 | **0,5655** | 81 |
| **chat** | 0,5652 | 0,5342 | **0,5493** | 73 |
| **Macro Avg** | **0,6711** | **0,6794** | **0,6722** | **300** |
| **Weighted Avg** | **0,6288** | **0,6267** | **0,6238** | **300** |

### 2.2. Kết quả Stress-Test chống quên lớp cũ (Balanced Experience Replay)
- **Warm-start 1.500 mẫu (Epoch 1 Prequential Accuracy):** tăng từ `48,0%` lên **`54,1%`**.
- **Sau khi cho mô hình học dồn liên tiếp 200 luồng `Streaming`:**
  - `VoIP`: **37/40 (92,5%)**
  - `file_transfer`: **32/40 (80,0%)**
  - `email`: **27/40 (67,5%)**
  - `chat`: **21/40 (52,5%)**
  $\rightarrow$ Mô hình giữ vững khả năng nhận diện cả 4 lớp còn lại, khắc phục tình trạng thiên lệch sang `Streaming`.

### 2.3. Đối chứng vai trò 512-d Deep Embedding (78-d thuần vs. 590-d)
- Chạy cùng hàm chuẩn hóa `StandardScaler.fit` (30 epochs, 300 luồng Test mù tên miền):
  - **MLP thuần 78-d (bỏ ResNet-18):** Accuracy `58,33%` | Macro F1 `0,6277`
  - **Deep-Online MLP 590-d (có ResNet-18):** Accuracy **`60,00%`** | Macro F1 **`0,6522`**
  $\rightarrow$ Khẳng định 512-d deep embedding từ ResNet-18 giúp cải thiện rõ rệt cả Accuracy và Macro F1.

---

## 3. NHỮNG CHỖ CẦN SỬA TRONG BÁO CÁO (`BCBV_E22`) ĐỂ ĐỒNG BỘ VỚI CODE HIỆN TẠI

### A. Chương 3: Phân tích và Thiết kế Hệ thống
1. **Mục 3.2.1 (Thu thập & Tách thiết bị):**
   - Bổ sung quy tắc lọc gói nền lúc thiết bị nghỉ (`< 80` gói tin và không có tên miền hợp lệ sẽ bỏ qua).
   - Cập nhật cơ chế `last_domain_by_client` chỉ giữ **TTL = 1 chu kỳ** thay vì giữ vô thời hạn; bổ sung thêm các từ khóa lọc dịch vụ push/telemetry (`frontier.tiktokv`, `tiktokv.com`, `onedscolprd`, `applicationinsights.azure`) vào `BLACKLIST_KEYWORDS`.
2. **Mục 3.3.1 (Rule-Based Engine):**
   - Cập nhật danh sách cổng UDP hỗ trợ nhận diện VoIP ẩn danh: bổ sung cổng **`4200`** (Zalo Call) và **`8801, 8802`** (Zoom) bên cạnh `3478` và `>= 10000`.
3. **Mục 3.3.3 (Deep-Online MLP):**
   - Bổ sung cơ chế **Balanced Experience Replay** (bộ đệm tối đa 50 mẫu/lớp, ghép mẫu mới với 1 mẫu đại diện từ 4 lớp còn lại trong `learn_one`).
4. **Mục 3.3.4 (Thuật toán Decision-Level Fusion — Luật 1 & Luật 5):**
   - Sửa ngưỡng độ tự tin từ `0,45` (`Online MLP`) và `0,50` (`ResNet-18`) lên **`>= 0,65`** (`Online MLP`) và **`> 0,70`** (`ResNet-18`).
5. **Mục 3.4 (Backend — Phân tích PCAP ngoại tuyến):**
   - Cập nhật mô tả chế độ PCAP offline đã hỗ trợ ánh xạ tên miền theo từng luồng qua `ip_domain_map` (DNS/SNI) để trả về đầy đủ danh sách nhãn phát hiện thay vì áp 1 tên miền chung.

### B. Chương 4: Triển khai & Đánh giá (nếu cập nhật số liệu mới nhất)
1. **Mục 4.3.2 & 4.3.3 (Bảng 4.2 & Bảng 4.3):**
   - Nếu đồng bộ theo bản có Experience Replay: cập nhật `64,00%` $\rightarrow$ **`62,67%`**, Macro F1 `0,6811` $\rightarrow$ **`0,6722`**, Weighted F1 `0,6363` $\rightarrow$ **`0,6238`**, cùng các giá trị Precision/Recall/F1 từng lớp ở Mục 2.1 phía trên.
   - Có thể bổ sung thêm **1 bảng nhỏ (Bảng 4.4)** trình bày kết quả **Stress-test 200 luồng `Streaming`** và **đối chứng 78-d vs 590-d** (Mục 2.2 & 2.3) để tăng tính thuyết phục trước hội đồng.

### C. Chương 5: Kết luận & Hướng phát triển
1. **Mục 5.1 (Kết luận):**
   - Chuyển **Experience Replay** từ phần *Hướng phát triển* lên phần *Đóng góp / Kết quả đã đạt được* (đã cài đặt hoàn chỉnh và kiểm chứng bằng stress-test).
2. **Mục 5.2 (Hướng phát triển):**
   - Bỏ ý *"kết hợp Experience Replay"* (vì đã làm xong); giữ lại: tích hợp **ADWIN** (`river`), trích xuất SNI từ **QUIC Initial**, mô hình chuỗi thời gian **CNN-LSTM/Transformer**, **Federated Learning**, **eBPF/XDP**, và đồng bộ Online MLP vào PCAP Analyzer.

### D. Tài liệu tham khảo (References — Trang 65 `BCBV_E22.pdf`)
- Sửa lại link DOI chính xác cho các mục `[2]`–`[6]` (hiện tại trong PDF đang bị dán nhầm link `https://arxiv.org/abs/1810.07906` của `[1]`):
  - `[2]` `https://doi.org/10.1109/MNET.2012.6135854`
  - `[3]` `https://doi.org/10.1109/SURV.2008.080406`
  - `[4]` `https://doi.org/10.1145/1064212.1064220`
  - `[5]` `https://doi.org/10.1109/CVPR.2016.90`
  - `[6]` `https://doi.org/10.1145/2523813`
