# Kết quả Đánh giá Thực nghiệm Hệ thống Deep-Online Fusion

Tài liệu tổng hợp chỉ số đánh giá chính thức trên dữ liệu lưu lượng mạng thực tế thu thập qua **Router FPT AX3000CV** và thiết bị di động **Xiaomi 11T 5G (`192.168.50.10`)**.

---

## 1. Thiết lập Thực nghiệm & Phân chia Dữ liệu (Hold-out 80/20)
- **Tổng số mẫu sạch:** `1.500` luồng (5 nhãn hành vi ứng dụng, cân bằng thực tế):
  - `Streaming` (`01_Sreaming.csv`): `400` mẫu (Train `320` / Test `80`)
  - `file_transfer` (`02_File-transfer.csv`): `221` mẫu (Train `177` / Test `44`)
  - `email` (`03_Email.csv`): `403` mẫu (Train `322` / Test `81`)
  - `VoIP` (`04_VoIP.csv`): `110` mẫu (Train `88` / Test `22`)
  - `chat` (`05_Chat.csv`): `366` mẫu (Train `293` / Test `73`)
- **Phân chia Train / Test (`stratify=y, random_state=42`):**
  - **Tập Huấn luyện (Train 80%):** `1.200` luồng
  - **Tập Kiểm thử ẩn (Test 20%):** `300` luồng
- **Đặc trưng đầu vào:** Vector hợp nhất `590` chiều gồm `512-d` Deep Embedding trích từ `model_final_Application_Label.pth` (ResNet-18) + `78` đặc trưng thống kê luồng đã biến đổi `log1p` và chuẩn hóa `StandardScaler` trên tập Train.
- **Cấu hình mô hình Deep-Online MLP:** `MLPClassifier(hidden_layer_sizes=(128, 64), activation='relu', alpha=0.01, learning_rate_init=0.001)`, huấn luyện gia tăng `partial_fit` qua `30 epochs` (`batch_size=64`).
- **Điều kiện đánh giá:** **Mù hoàn toàn tên miền** (không sử dụng Rule-based hay cột `Destination / Websites`) ở cấp độ từng luồng đơn lẻ.

---

## 2. So sánh Hiệu năng trên Tập Test 20% (`300` luồng ẩn)

| Mô hình | Điều kiện kiểm thử | Accuracy | Ghi chú |
| :--- | :--- | :---: | :--- |
| **ResNet-18 thuần** (Offline) | Mù tên miền, từng luồng đơn lẻ | **12.00%** | Suy giảm nặng do Concept Drift giữa tập lab cũ và mạng di động thực tế |
| **Deep-Online MLP (128, 64)** | Mù tên miền, từng luồng đơn lẻ | **64.00%** | Tăng **+52.00%** (**gấp 5.33 lần** ResNet-18 thuần), `Macro F1 = 0.6811` |

*(Lưu ý: Khi vận hành thực tế trên `live_pipeline.py`, hệ thống kết hợp thêm **Rule-based** ở các luồng lộ tên miền và **bầu chọn có trọng số theo số gói tin** trên toàn chu kỳ 30 giây, giúp độ chính xác chốt hành vi cấp thiết bị cao hơn đáng kể so với mức phân loại từng luồng mù tên miền ở trên.)*

---

## 3. Chi tiết Chỉ số từng Nhãn — Deep-Online MLP (`Test 20% = 300 mẫu`)

| Nhãn hành vi | Precision | Recall | F1-score | Support |
| :--- | :---: | :---: | :---: | :---: |
| **Streaming** | 0.5876 | 0.7125 | 0.6441 | 80 |
| **VoIP** | 0.8696 | 0.9091 | 0.8889 | 22 |
| **chat** | 0.5417 | 0.5342 | 0.5379 | 73 |
| **email** | 0.7069 | 0.5062 | 0.5899 | 81 |
| **file_transfer** | 0.7000 | 0.7955 | 0.7447 | 44 |
| **Accuracy (Tổng)** | — | — | **0.6400 (64.00%)** | **300** |
| **Macro avg** | **0.6812** | **0.6915** | **0.6811** | **300** |
| **Weighted avg** | **0.6458** | **0.6400** | **0.6363** | **300** |

---

## 4. Ma trận Nhầm lẫn (Confusion Matrix — Test 20%)

*(Hàng: Nhãn thực tế | Cột: Nhãn dự đoán)*

| Thực tế \ Dự đoán | Streaming | VoIP | chat | email | file_transfer | Tổng (Support) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Streaming** | **57** | 1 | 11 | 6 | 5 | 80 |
| **VoIP** | 2 | **20** | 0 | 0 | 0 | 22 |
| **chat** | 15 | 0 | **39** | 11 | 8 | 73 |
| **email** | 23 | 2 | 13 | **41** | 2 | 81 |
| **file_transfer** | 0 | 0 | 9 | 0 | **35** | 44 |

---

## 5. Biểu đồ Trực quan đính kèm
- Biểu đồ Log-Loss & Accuracy qua 30 Epochs (Train 80% vs Test 20%): `network_agent/evaluation/Loss_Curve_Deep_Online.png`
- Heatmap Ma trận Nhầm lẫn 5x5: `network_agent/evaluation/Confusion_Matrix_Deep_Online.png`
- Notebook thực nghiệm: `network_agent/evaluation/Evaluate_Model.ipynb`
