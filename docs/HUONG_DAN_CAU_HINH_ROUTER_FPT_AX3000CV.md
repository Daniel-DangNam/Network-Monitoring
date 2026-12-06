# HƯỚNG DẪN ĐẤU NỐI VÀ CẤU HÌNH ROUTER FPT AX3000CV (ĐA THIẾT BỊ)

Tài liệu này ghi lại quy trình từng bước (kèm cách xử lý các lỗi thực tế đã gặp) để biến máy ảo **Ubuntu (VMware)** thành trạm cổng **Gateway** đứng giữa **Router/Access Point FPT AX3000CV** và **Internet**, giúp bắt và phân loại riêng từng IP của điện thoại, laptop, TV kết nối vào Wi-Fi.

---

## 1. Sơ Đồ Đấu Nối Chuẩn

```text
[Internet / Wi-Fi nhà]
        │
        ▼ (Wi-Fi)
[Laptop Windows] ──(NAT: VMnet8 -> ens33)──▶ [Máy ảo Ubuntu: Gateway 192.168.50.1]
        │                                               ▲
        └─(Cổng LAN Ethernet: VMware Bridge VMnet0)─────┘ (Card thứ 2: ens37)
                │ (1 sợi dây mạng LAN duy nhất)
                ▼ (Cắm vào cổng LAN1 của Router FPT, KHÔNG cắm cổng WAN)
        [FPT AX3000CV (192.168.50.2)]
                │ (Phát Wi-Fi: khanhvy)
        ┌───────┴────────┐
        ▼                ▼
[Điện thoại 1]     [Laptop / ĐT 2]
(192.168.50.10)    (192.168.50.11)
```

### Lưu ý quan trọng trên Windows & VMware (làm 1 lần):
1. **Không để Windows bị mất mạng khi cắm dây LAN:**
   * Bấm `Win + R` $\rightarrow$ gõ `ncpa.cpl` $\rightarrow$ Chuột phải vào **Ethernet (`Realtek PCIe GbE...`)** $\rightarrow$ **Properties**.
   * **Bỏ tích** `Internet Protocol Version 4 (TCP/IPv4)` và `Internet Protocol Version 6 (TCP/IPv6)`.
   * **Giữ nguyên dấu tích** ở **`VMware Bridge Protocol`** $\rightarrow$ bấm **OK**.
2. **Cấu hình 2 Card mạng trên VMware:**
   * **Network Adapter 1:** `NAT` (trở thành `ens33` trên Ubuntu để lấy Internet).
   * **Network Adapter 2:** `Bridged` (trỏ `VMnet0` trong *Virtual Network Editor* đích danh vào `Realtek PCIe GbE Family Controller`, **không** để *Automatic* — trở thành `ens37` trên Ubuntu).

---

## 2. Cấu Hình Trên Trang Quản Trị FPT AX3000CV (Từ Mục "Yêu Cầu Ủy Quyền")

Khi điện thoại hoặc laptop kết nối vào Wi-Fi của cục FPT (lúc chưa cấp mạng), thiết bị sẽ hiện thông báo **"Yêu cầu ủy quyền"** (hoặc tự mở trình duyệt tới `http://192.168.100.1`).

1. **Đăng nhập trang quản trị:**
   * Truy cập `http://192.168.100.1` và đăng nhập bằng `admin` + mật khẩu in ở mặt dưới cục FPT.
2. **Kiểm tra dây mạng đã thông chưa:**
   * Vào **Status $\rightarrow$ Ethernet Status**.
   * Đảm bảo cổng **`LAN1(eth1.5)`** báo **`Connected`** (nếu báo `Disconnected` tất cả cổng là do lỏng/hỏng sợi dây mạng LAN).
3. **Đổi dải IP và thu hẹp DHCP của cục FPT:**
   * Vào **Network $\rightarrow$ LAN $\rightarrow$ LAN**, chỉnh chính xác 4 mục sau rồi bấm **Apply / Save**:
     * `Router LAN IPv4 Address`: **`192.168.50.2`**
     * `Subnet mask`: **`255.255.255.0`**
     * `DHCP start address`: **`192.168.50.3`** *(cục FPT không cho trùng `.2` nên đặt từ `.3`)*
     * `DHCP end address`: **`192.168.50.4`** *(thu hẹp tối đa chỉ 2 số `.3`–`.4`)*
     * `Define custom servers`: giữ **`Disable`**.

*(Sau khi bấm Apply, cục FPT đổi IP sang `192.168.50.2` nên trang `192.168.100.1` sẽ ngắt — đây là bình thường).*

---

## 3. Khởi Động Gateway & Hệ Thống Trên Ubuntu

Mở Terminal tại thư mục `Network-Monitoring` và chạy:

```bash
chmod +x *.sh
./start_all.sh
```

Kịch bản `start_all.sh` tự động phát hiện card mạng thứ 2 (`ens37`) và chạy `setup_ap_gateway.sh` để:
* Tách `ens37` khỏi NetworkManager (`nmcli device set ens37 managed no`) tránh cướp đường mạng của `ens33`.
* Gán IP Gateway **`192.168.50.1/24`** (kèm `.3`, `.4`) cho `ens37`.
* Bật `ip_forward` và NAT (`MASQUERADE`) từ `ens37` ra `ens33`.
* Khởi động Backend FastAPI (cổng `8000`) và Frontend Dashboard (cổng `5173`).

### Xử lý nhanh nếu `ens33` bị mất mạng / `git pull` bị timeout:
Nếu trước khi chạy `./start_all.sh`, `ens37` lỡ chiếm đường mạng mặc định của Ubuntu, chạy 3 lệnh sau:
```bash
sudo nmcli device set ens37 managed no
sudo ip route del default dev ens37
echo "nameserver 8.8.8.8" | sudo tee /etc/resolv.conf
```

---

## 4. Chỉnh IP Tĩnh Trên Điện Thoại / Thiết Bị Khách (Khi Wi-Fi Hiện Dấu Chấm Than `!`)

### Tại sao điện thoại vẫn hiện "Yêu cầu ủy quyền" hoặc dấu `!`?
Vì một số firmware Router FPT khi chạy qua cổng LAN vẫn tự phản hồi DHCP nhanh hơn hoặc chặn gói tin DHCP từ cổng LAN đi ra Wi-Fi, khiến điện thoại nhận nhầm `Bộ định tuyến (Gateway)` là `192.168.50.2` (cục FPT) thay vì `192.168.50.1` (máy Ubuntu).

### Cách khắc phục dứt điểm trên từng thiết bị (chỉ mất 10 giây):
1. Trên điện thoại, vào mục **Cài đặt Wi-Fi** $\rightarrow$ bấm biểu tượng mũi tên **`>`** (hoặc bánh răng) bên cạnh tên Wi-Fi **`khanhvy`**.
2. Kéo xuống mục **Cài đặt IP**, đổi từ **`DHCP`** sang **`Tĩnh` (Static)** và nhập đúng thông số sau:

| Thiết bị demo | Địa chỉ IP | Bộ định tuyến (Gateway) | Tiền tố / Subnet | DNS 1 |
| :--- | :--- | :--- | :--- | :--- |
| **Điện thoại 1** | `192.168.50.10` | **`192.168.50.1`** | `24` (`255.255.255.0`) | `8.8.8.8` |
| **Điện thoại / Laptop 2** | `192.168.50.11` | **`192.168.50.1`** | `24` (`255.255.255.0`) | `8.8.8.8` |
| **Thiết bị 3 (TV / Tablet)** | `192.168.50.12` | **`192.168.50.1`** | `24` (`255.255.255.0`) | `8.8.8.8` |

3. Bấm dấu tích **✓** (Lưu). Điện thoại sẽ **mất dấu chấm than `!` và vào Internet (YouTube, Zalo, Web...) ngay lập tức**.

---

## 5. Bật Giám Sát Đa Thiết Bị Trên Web Dashboard

1. Mở trình duyệt truy cập **`http://localhost:5173`** (đăng nhập `admin` / `123456`).
2. Tại thanh **Network Capture Control Center**:
   * Ô **Card**: chọn **`ens37`** *(không chọn `ens33` hay `any`)*.
   * Ô **Chu kỳ**: chọn **`30 giây`**.
   * Bấm **Start Sniffing**.
3. Dùng các thiết bị (`.10`, `.11`, `.12`...) truy cập YouTube, Zalo, Google Meet. Sau mỗi chu kỳ, Dashboard sẽ hiển thị **từng dòng riêng biệt cho từng `Client IP`**, kèm nhãn AI và tên miền tương ứng của thiết bị đó.
