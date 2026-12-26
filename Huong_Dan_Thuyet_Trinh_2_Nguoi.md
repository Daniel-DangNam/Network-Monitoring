# Kịch Bản Thuyết Trình Bảo Vệ Đồ Án Tốt Nghiệp (2 Người Trình Bày)

- **Tài liệu đi kèm:** `Slide_Bao_Ve_DATN_VIE.pptx` (28 slide) & `BCBV_E22_VIE.docx`
- **Tổng thời lượng khuyến nghị:** **10 – 12 phút** (trung bình ~20–25 giây/slide; lướt nhanh các slide chuyển tiếp, tập trung vào phần Lõi AI và Thực nghiệm).
- **Phân công vai trò:**
  - **Người 1 (Slides 1 – 14 | ~5 phút):** Mở đầu, Đặt vấn đề (Chương 1), Cơ sở lý thuyết (Chương 2), Hạ tầng thu thập, Tiền xử lý ảnh `32×32×3` Zero Leakage & Trích xuất tên miền (nửa đầu Chương 3).
  - **Người 2 (Slides 15 – 28 | ~5–6 phút):** Lõi phân loại lai, Packet-Weighted Voting, Backend & Dashboard (nửa sau Chương 3), Thực nghiệm & Đánh giá Live (Chương 4), Kết luận & Hướng phát triển (Chương 5) + Chốt mời Hội đồng đặt câu hỏi.

> **Mẹo trình bày:** Không đọc nguyên văn chữ trên slide. Hãy nhìn về phía Hội đồng, dùng slide làm điểm tựa hình ảnh và chỉ nhấn mạnh các **con số chốt** (`64,67%`, `89,30%`, `0,8985`, `1.500 luồng`, `30 giây`).

---

## PHẦN 1: NGƯỜI 1 TRÌNH BÀY (SLIDES 1 – 14)

### Slide 1 & Slide 2 — Chào Hội đồng & Giới thiệu đề tài (20 giây)
> *"Kính thưa Quý Thầy Cô trong Hội đồng chấm đồ án tốt nghiệp. Em tên là [Tên Người 1], hôm nay em xin đại diện nhóm gồm bạn [Tên Người 2] và bạn [Tên còn lại], dưới sự hướng dẫn của Thầy ThS. Nguyễn Trung Hiếu, trình bày đề tài: **'Xây dựng hệ thống phân loại lưu lượng mạng theo thời gian thực sử dụng học máy trực tuyến'**."*

### Slide 3 — Nội dung trình bày (15 giây)
> *"Bài trình bày của nhóm em gồm 5 phần chính: (1) Giới thiệu đề tài, (2) Cơ sở lý thuyết và công nghệ, (3) Phân tích thiết kế hệ thống, (4) Thực nghiệm và đánh giá, và (5) Kết luận cùng hướng phát triển. Em xin phép bắt đầu với Chương 1."*

### Slide 4 — Bối cảnh & Lý do chọn đề tài (25 giây)
> *"Hiện nay, đa số ứng dụng đều mã hóa bằng TLS 1.3, QUIC và Private DNS, khiến kỹ thuật kiểm tra gói tin sâu truyền thống không còn đọc được nội dung bên trong. Bên cạnh đó, các mô hình học sâu huấn luyện trên tập dữ liệu cũ năm 2016 bị tụt độ chính xác rất mạnh khi đưa vào mạng Wi-Fi thực tế năm 2026 — đây là hiện tượng **Concept Drift**. Vì vậy, nhóm đặt ra mục tiêu xây dựng một hệ thống vừa giữ được độ chính xác khi tên miền bị che khuất, vừa tự thích nghi theo thời gian thực tại Gateway."*

### Slide 5 — Mục tiêu, Phạm vi & 5 Nhãn hành vi (25 giây)
> *"Đề tài tập trung giám sát đa thiết bị theo từng địa chỉ Client IP tại Gateway trong chu kỳ 30 giây, phân loại vào **5 nhóm hành vi Non-VPN chuẩn** gồm: `Streaming`, `VoIP`, `chat`, `email` và `file_transfer`. Toàn bộ đặc trưng học máy đều tuân thủ nguyên tắc **Zero Leakage** — tuyệt đối không dùng IP hay cổng nguồn để tránh mô hình học vẹt."*

### Slide 6 — Đóng góp chính của đồ án (25 giây)
> *"Nhóm em tóm tắt 4 đóng góp chính: Thứ nhất là chuẩn hóa bộ dữ liệu sạch 2026 không rò rỉ IP; Thứ hai là cải tiến pipeline biến đổi ảnh `32×32×3` dùng trọng số ImageNet nâng độ chính xác thuần mù tên miền lên `64,67%`; Thứ ba là kiến trúc lai Teacher–Student đạt `89,30%`; và Thứ tư là triển khai hệ thống chạy hoàn chỉnh End-to-End từ Gateway lên Web Dashboard."*

### Slide 7 — Cơ sở lý thuyết: Luồng mạng & ResNet-18 (25 giây)
> *"Sang Chương 2, mỗi kết nối mạng được gom thành luồng 5-tuple và trích xuất **78 thuộc tính thống kê** bằng CICFlowMeter như thời lượng, kích thước gói, khoảng cách thời gian giữa các gói và cờ TCP. Để ResNet-18 xử lý tốt ảnh lưu lượng kích thước nhỏ `32×32×3`, nhóm thay lớp tích chập đầu `7×7` thành `3×3`, bỏ lớp `MaxPool` đầu tiên để giữ chi tiết không gian, thêm `Dropout 0,4` và trích xuất ra vector đặc trưng ẩn **512 chiều**."*

### Slide 8 — Học máy trực tuyến & Concept Drift (25 giây)
> *"Để giải quyết Concept Drift, tầng Online MLP `(128, 64)` sử dụng cơ chế học tăng dần `partial_fit()` kết hợp bộ nhớ đệm cân bằng tối đa 50 mẫu mỗi lớp để chống quên thảm họa. Hệ thống giám sát cửa sổ trượt 40 mẫu và cảnh báo drift khi độ chính xác lệch quá `0,15`. Đặc biệt, việc ghép **512 chiều embedding** từ ResNet-18 với **78 thuộc tính thống kê** nén log tạo thành vector **590 chiều** giúp Online MLP phân tách hành vi tốt hơn hẳn."*

### Slide 9 — Cơ chế Teacher–Student & Hợp nhất quyết định (25 giây)
> *"Hệ thống vận hành theo cơ chế **Teacher–Student**: Khi thấy tên miền hoặc cổng VoIP rõ ràng, **Rule-based Engine (Teacher)** chốt ngay kết quả và sinh nhãn giả tin cậy cho **Online MLP (Student)** học ngầm. Ngược lại, khi tên miền bị ẩn hoặc kết nối dùng lại phiên cũ, nhánh Student sẽ đứng ra dự đoán thay thế."*

### Slide 10 — Công nghệ & Môi trường triển khai (20 giây)
> *"Về mặt triển khai thực tế, hệ thống chạy trên **Ubuntu Gateway** nối qua **Router Wi-Fi FPT AX3000CV**, bắt gói bằng `Scapy` và `Tshark`, trích xuất luồng bằng `CICFlowMeter`, lõi AI viết bằng `PyTorch` và `scikit-learn`, còn Backend và giao diện sử dụng `FastAPI`, `PostgreSQL`, `ReactJS` và `WebSocket`."*

### Slide 11 — Kiến trúc tổng thể hệ thống (25 giây) *(Chỉ tay vào sơ đồ Hình 3.1)*
> *"Chuyển sang Chương 3, Hình 3.1 mô tả luồng dữ liệu 4 tầng: Thiết bị đầu cuối kết nối Wi-Fi đi qua card `ens37` vào Ubuntu Gateway; tại đây Network Agent xử lý theo chu kỳ 30 giây, chạy lõi phân loại lai và bỏ phiếu theo trọng số gói tin; cuối cùng kết quả được gửi về FastAPI lưu xuống PostgreSQL và đẩy tức thời lên Dashboard qua WebSocket."*

### Slide 12 — Thu thập gói tin & Tách thiết bị (20 giây)
> *"Ở tầng thu thập, Agent hoạt động theo mô hình Producer–Consumer bất đồng bộ: cứ mỗi 30 giây hoặc tối đa 10.000 gói tin sẽ tách riêng file `.pcap` theo từng Client IP trong dải LAN `192.168.50.x`, sau đó đưa qua CICFlowMeter xuất 78 thuộc tính số mà không làm gián đoạn chu kỳ thu thập kế tiếp."*

### Slide 13 — Tiền xử lý ảnh `32×32×3` & Zero Leakage (25 giây)
> *"Để đảm bảo tính khách quan, nhóm xóa bỏ hoàn toàn `Src IP`, `Dst IP`, `src_port` và `timestamp`. 69 cột số sạch được mã hóa Base-256 thành 138 cột, chuẩn hóa MinMax về `[0, 1]`, dùng Random Forest 200 cây bù đủ 256 chiều xếp thành ma trận `16×16`, phóng đại `2×2` thành `32×32×3` và chuẩn hóa theo chuẩn ImageNet."*

### Slide 14 — Trích xuất tên miền đa tầng & Rule-based Engine (25 giây)
> *"Với các ứng dụng di động hiện đại như YouTube hay TikTok dùng giao thức QUIC trên UDP/443, chỉ bắt DNS và TLS truyền thống là không đủ. Nhóm bổ sung `tshark` để đọc tên miền từ gói QUIC Initial, kết hợp bộ lọc **Blacklist** loại bỏ tên miền nền hệ thống và nhận diện cổng UDP đặc thù của VoIP. Tuy nhiên, khi kết nối tái sử dụng phiên QUIC 0-RTT không có tên miền mới, hệ thống xử lý thế nào? Em xin mời bạn [Tên Người 2] trình bày tiếp phần Lõi AI lai và Kết quả thực nghiệm."*

---

## PHẦN 2: NGƯỜI 2 TRÌNH BÀY (SLIDES 15 – 28)

### Slide 15 — Lõi phân loại lai (Hybrid) (25 giây) *(Chỉ vào Hình 3.2)*
> *"Cảm ơn bạn [Tên Người 1]. Em là [Tên Người 2], em xin trình bày phần lõi AI và kết quả thực nghiệm. Như trên Hình 3.2, lõi phân loại chia 2 nhánh song song: Nhánh 1 ưu tiên Rule-based khi có tên miền sạch hoặc cổng VoIP và gửi nhãn giả cho Online MLP học. Nhánh 2 kích hoạt khi mù tên miền: ghép vector 590 chiều đưa vào Online MLP với ngưỡng tin cậy `0,45` cho chat/email và `0,55` cho các lớp còn lại; nếu chưa đủ tin cậy sẽ fallback về ResNet-18 v2."*

### Slide 16 — Bỏ phiếu trọng số gói tin (Packet-Weighted Voting) (25 giây)
> *"Một vấn đề thực tế là trong 30 giây xem video, điện thoại vẫn mở hàng chục luồng nền nhỏ chỉ vài gói tin dễ bị đoán nhầm sang `chat` hay `email`. Nếu đếm theo số luồng, các luồng rác này sẽ lấn át luồng video chính. Do đó, nhóm dùng **Packet-Weighted Voting** — lấy tổng số gói tin làm trọng số, giúp hành vi chính luôn chiến thắng và chốt ra 1 nhãn sạch duy nhất cho mỗi thiết bị."*

### Slide 17 & Slide 18 — Backend FastAPI, PostgreSQL & Dashboard (25 giây)
> *"Kết quả mỗi chu kỳ được gửi về Backend FastAPI qua REST API, lưu vào 2 bảng `users` và `classification_history` trong PostgreSQL, và phát trực tiếp qua WebSocket `/ws/realtime`. Giao diện ReactJS cho phép theo dõi trạng thái từng thiết bị theo thời gian thực, xem biểu đồ phân bố 5 nhãn, tra cứu xuất CSV và hỗ trợ tải lên file `.pcap` để phân tích ngoại tuyến."*

### Slide 19 — Đặc tả dữ liệu & Tạo tập kiểm thử 2026 (25 giây)
> *"Bước sang Chương 4 về Thực nghiệm: Nhóm kết hợp tập chuẩn nền `v0.zip` (ISCX-2016) với **1.500 luồng sạch** thu trực tiếp từ điện thoại tại Gateway năm 2026. Toàn bộ 1.500 luồng được chia phân tầng 80/20 thành **1.200 luồng Train** và **300 luồng Test mù hoàn toàn** không chứa thông tin tên miền."*

### Slide 20 — Quá trình tinh chỉnh mô hình (`Baseline → v1 → v2`) (25 giây)
> *"Bảng này cho thấy quá trình tinh chỉnh qua 3 thế hệ: Mô hình tham chiếu ban đầu chỉ đạt `23,33%` do lệch thứ tự cột thư viện `sklearn`; phiên bản `v1` (chỉ train dữ liệu 2016, không pretrained) đạt `65,07%` trên `v0.zip` nhưng tụt xuống `24,67%` khi sang mạng 2026. Đến phiên bản **`v2`** — bổ sung dữ liệu thực tế ×4, khởi tạo Pretrained ImageNet, Dropout `0,4` và Label Smoothing `0,05` — độ chính xác mù tên miền tăng vọt lên **`64,67%`** và Macro F1 đạt **`0,6848`**."*

### Slide 21 — Đường cong hội tụ Loss & Accuracy (`ResNet-18 v2`) (20 giây)
> *"Trên Hình 4.1, có thể thấy hàm Loss của `ResNet-18 v2` hội tụ rất mượt nhờ trọng số Pretrained ImageNet, Validation Loss ổn định quanh ngưỡng `0,93–0,95` và không bị hiện tượng quá khớp."*

### Slide 22 — Đối chứng 4 tổ hợp kiến trúc (Ablation Study) (30 giây) *(Slide rất quan trọng)*
> *"Hình 4.2 trả lời câu hỏi vì sao nhóm chọn kết hợp đủ cả 3 thành phần: Nếu chỉ dùng thuần `ResNet-18 v2` chỉ đạt `64,67%`; nếu bỏ Rule-based chỉ còn `63,19%` vì thiếu Teacher tạo nhãn giả; còn nếu bỏ Online MLP (`Rule + v2`), trên file CSV tĩnh đạt `92,59%` nhờ có sẵn tên miền, nhưng khi chạy Live thực tế trên YouTube bị ẩn tên miền thì tụt xuống chỉ đúng **2/5 chu kỳ**. Trong khi đó, **Full Hybrid** đạt **`89,30%`** trên tập Test và giữ vững **4/5 chu kỳ mù tên miền** khi chạy Live."*

### Slide 23 — So sánh 4 phiên bản trên tập Test 2026 (20 giây)
> *"Tổng hợp lại trên Hình 4.3, kiến trúc đề xuất đã cải thiện độ chính xác từ `23,33%` (Baseline) và `24,67%` (`v1`), lên `64,67%` (`v2` mù tên miền) và đạt đỉnh **`89,30%`** (Macro F1 = **`0,8985`**) ở hệ thống Full Hybrid."*

### Slide 24 — Hiệu năng chi tiết theo từng lớp hành vi (20 giây)
> *"Xét chi tiết từng lớp trên tập Test `299/300` luồng được giữ lại, cả 5 hành vi đều đạt F1-score trên `0,85`, cao nhất là `VoIP` (`0,9565`) và `email` (`0,9103`), `Streaming` (`0,8889`), `chat` (`0,8795`) và `file_transfer` (`0,8571`)."*

### Slide 25 — Phân tích Ma trận nhầm lẫn (25 giây) *(Chỉ vào 2 ma trận)*
> *"So sánh 2 ma trận nhầm lẫn ở Hình 4.5a và 4.5b: khi mù tên miền hoàn toàn, `ResNet-18 v2` vẫn còn nhầm 44 luồng `chat` và `email` sang `Streaming` do đều chạy trên HTTPS/QUIC. Khi kết hợp đầy đủ Full Hybrid, đường chéo chính trở nên sắc nét trên cả 5 lớp."*

### Slide 26 — Đánh giá vận hành thực tế trên Ubuntu Gateway (25 giây)
> *"Trong kiểm thử Live thực tế với TikTok và YouTube trên điện thoại qua card `ens37`, `tshark` bắt được rõ các tên miền QUIC như `tiktokcdn.com`, `www.youtube.com`, `i.ytimg.com`. Ở các chu kỳ nối tiếp bị ẩn tên miền (`websites: []`), Full Hybrid vẫn chốt đúng `6/8` chu kỳ tổng thể (`4/5` chu kỳ mù tên miền). Nhóm cũng chỉ ra 3 nguồn nhiễu thực tế gồm đồng bộ nền khi tắt màn hình, tái sử dụng phiên/Private DNS và cụm tải DASH video, đồng thời đã xử lý hiệu quả bằng Blacklist và Packet-Weighted Voting."*

### Slide 27 — Kết luận & Hướng phát triển (25 giây)
> *"Tổng kết lại ở Chương 5, đồ án đã hoàn thành mục tiêu xây dựng hệ thống phân loại lưu lượng mạng thời gian thực đa thiết bị, giải quyết hiệu quả bài toán Concept Drift với độ chính xác `89,30%` và vận hành ổn định End-to-End. Trong tương lai, nhóm định hướng mở rộng dữ liệu nhiều dòng thiết bị hơn, tối ưu tầng bắt gói bằng `eBPF/XDP` cho mạng băng thông cao và nghiên cứu thêm đặc trưng chuỗi gói tin để thích nghi với chuẩn Encrypted Client Hello."*

### Slide 28 — Cảm ơn & Mời hỏi đáp (10 giây)
> *"Bài trình bày của nhóm em đến đây là kết thúc. Chúng em xin trân trọng cảm ơn Quý Thầy Cô trong Hội đồng đã lắng nghe và rất mong nhận được những câu hỏi, góp ý từ Quý Thầy Cô ạ."*

---

## PHỤ LỤC: GỢI Ý TRẢ LỜI 5 CÂU HỎI PHẢN BIỆN THƯỜNG GẶP

1. **Tại sao không dùng luôn Random Forest hay XGBoost trên 78 cột mà phải biến đổi thành ảnh `32×32×3` cho ResNet-18?**
   - *Trả lời:* ResNet-18 ngoài việc phân loại còn giúp trích xuất **Deep Embedding 512 chiều** mang thông tin phi tuyến bậc cao (và tận dụng trọng số Pretrained ImageNet), kết hợp với 78 cột thống kê tạo thành vector 590 chiều cho Online MLP học trực tuyến mượt hơn khi gặp Concept Drift.
2. **Tại sao `Rule-based + ResNet-18 v2` (không Online MLP) đạt `92,59%` trên bảng mà nhóm lại chọn Full Hybrid `89,30%`?**
   - *Trả lời:* Con số `92,59%` đo trên file CSV tĩnh có sẵn cột tên miền; khi ra mạng thật (như YouTube/Gmail trên điện thoại dùng lại phiên QUIC 0-RTT hoặc Private DNS bị ẩn tên miền), bỏ Online MLP làm hệ thống tụt xuống chỉ đúng `2/5` chu kỳ Live, trong khi Full Hybrid nhờ Online MLP đã học từ Teacher nên vẫn đúng `4/5` chu kỳ mù tên miền.
3. **Khi điện thoại tắt màn hình không dùng gì mà vẫn bắt được gói tin và đoán ra nhãn thì sao?**
   - *Trả lời:* Khi tắt màn hình vẫn có dịch vụ đồng bộ nền (push notification, widget như `api.locketcamera.com`). Đặc điểm nhận diện là các luồng này phân tán đều qua nhiều nhãn (ví dụ Streaming 4, email 5, chat 7) và tổng gói tin nhỏ, khác với lúc người dùng thật vốn có 1 nhãn áp đảo rõ rệt; đồng thời hệ thống dùng Blacklist loại bỏ tên miền hệ thống.
4. **Làm sao chứng minh mô hình không bị "học vẹt" (Data Leakage)?**
   - *Trả lời:* Nhóm tuân thủ nguyên tắc **Zero Leakage**: xóa hoàn toàn `Src IP`, `Dst IP`, `src_port`, `timestamp` trước khi tiền xử lý, chia tập dữ liệu phân tầng 80/20 (`random_state=42`) và kiểm thử tách riêng trong điều kiện **mù hoàn toàn tên miền** (`300` luồng Test).
5. **Nếu trình duyệt hoặc điện thoại bật Private DNS (DoH) / ECH làm mất sạch tên miền ngay từ đầu thì hệ thống có hoạt động không?**
   - *Trả lời:* Có, khi không thấy tên miền sạch, nhánh 1 tự động bỏ qua và chuyển sang nhánh 2 (`Online MLP` → `ResNet-18 v2`) dựa hoàn toàn trên 78 đặc trưng thống kê luồng và 512 chiều embedding (với độ chính xác nền mù tên miền đạt `64,67%` và tăng thêm nhờ Online MLP khi đã được học trước đó).
