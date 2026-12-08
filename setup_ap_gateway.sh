#!/bin/bash
set -e

echo "=================================================="
echo " 🌐 CẤU HÌNH UBUNTU LÀM GATEWAY CHO FPT AX3000CV"
echo "=================================================="

# 1. Xác định card mạng Internet đầu vào (WAN - mặc định ens33)
WAN_IFACE=$(ip route show default | awk '/default/ {print $5; exit}')
if [ -z "$WAN_IFACE" ]; then
    echo "❌ Không tìm thấy card mạng có Internet (Default Gateway)!"
    exit 1
fi

# 2. Xác định card mạng nối ra FPT AX3000CV (truyền qua tham số hoặc tự dò card thứ 2)
AP_IFACE="$1"
if [ -z "$AP_IFACE" ]; then
    for dev in /sys/class/net/*; do
        name=$(basename "$dev")
        if [ "$name" != "lo" ] && [ "$name" != "$WAN_IFACE" ] && [[ "$name" != docker* ]] && [[ "$name" != veth* ]] && [[ "$name" != br-* ]]; then
            AP_IFACE="$name"
            break
        fi
    done
fi

if [ -z "$AP_IFACE" ]; then
    echo "❌ Không tìm thấy card mạng thứ 2 để nối với Access Point FPT AX3000CV!"
    echo "👉 Hãy tắt máy ảo, vào VMware: VM -> Settings -> Add -> Network Adapter -> Bridged,"
    echo "   sau đó vào Virtual Network Editor trỏ VMnet0 vào đúng cổng Ethernet của Laptop."
    exit 1
fi

echo "📡 Card Internet đầu vào (WAN): $WAN_IFACE"
echo "📶 Card nối ra Access Point (AP): $AP_IFACE"

# 3. Cài đặt dnsmasq và iptables nếu chưa có
if ! command -v dnsmasq &> /dev/null || ! command -v iptables &> /dev/null; then
    echo "📦 Đang cài đặt dnsmasq và iptables..."
    sudo apt-get update
    sudo apt-get install -y dnsmasq iptables
fi

# 4. Ngăn NetworkManager ghi đè IP tĩnh trên card AP (nếu có nmcli)
if command -v nmcli &> /dev/null; then
    sudo nmcli device set "$AP_IFACE" managed no 2>/dev/null || true
fi

# 5. Gán IP tĩnh 192.168.50.1/24 cho card AP (và giữ luôn .3, .4 để tránh cục FPT cấp trùng)
echo "🔧 Đang cấu hình IP tĩnh 192.168.50.1/24 cho $AP_IFACE..."
sudo ip addr flush dev "$AP_IFACE"
sudo ip addr add 192.168.50.1/24 dev "$AP_IFACE"
sudo ip addr add 192.168.50.3/24 dev "$AP_IFACE" 2>/dev/null || true
sudo ip addr add 192.168.50.4/24 dev "$AP_IFACE" 2>/dev/null || true
sudo ip link set "$AP_IFACE" up

# 6. Bật IP Forwarding & NAT (không thêm trùng luật nếu chạy nhiều lần)
echo "🔀 Đang bật IP Forwarding & NAT ($AP_IFACE -> $WAN_IFACE)..."
sudo sysctl -w net.ipv4.ip_forward=1 > /dev/null

sudo iptables -t nat -C POSTROUTING -o "$WAN_IFACE" -j MASQUERADE 2>/dev/null || \
    sudo iptables -t nat -A POSTROUTING -o "$WAN_IFACE" -j MASQUERADE

sudo iptables -C FORWARD -i "$AP_IFACE" -o "$WAN_IFACE" -j ACCEPT 2>/dev/null || \
    sudo iptables -A FORWARD -i "$AP_IFACE" -o "$WAN_IFACE" -j ACCEPT

sudo iptables -C FORWARD -i "$WAN_IFACE" -o "$AP_IFACE" -m state --state RELATED,ESTABLISHED -j ACCEPT 2>/dev/null || \
    sudo iptables -A FORWARD -i "$WAN_IFACE" -o "$AP_IFACE" -m state --state RELATED,ESTABLISHED -j ACCEPT

# Tối ưu MTU (TCPMSS) & tắt TSO/GSO/GRO offload trên card ảo VMware (giữ nguyên tx/rx checksum)
sudo iptables -t mangle -C FORWARD -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu 2>/dev/null || \
    sudo iptables -t mangle -A FORWARD -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu

if command -v ethtool &> /dev/null; then
    sudo ethtool -K "$AP_IFACE" tso off gso off gro off 2>/dev/null || true
    sudo ethtool -K "$WAN_IFACE" tso off gso off gro off 2>/dev/null || true
fi

# 7. Cấu hình DHCP Server qua dnsmasq
echo "📋 Đang cấu hình DHCP Server cấp dải 192.168.50.10 - 192.168.50.100..."
sudo bash -c "cat > /etc/dnsmasq.d/ap_hotspot.conf << EOF
interface=$AP_IFACE
bind-interfaces
dhcp-range=192.168.50.10,192.168.50.100,255.255.255.0,12h
dhcp-option=3,192.168.50.1
dhcp-option=6,8.8.8.8,1.1.1.1
EOF"

sudo systemctl enable dnsmasq 2>/dev/null || true
sudo systemctl restart dnsmasq

echo ""
echo "=================================================="
echo " ✅ CẤU HÌNH GATEWAY THÀNH CÔNG!"
echo " 👉 Gateway IP ($AP_IFACE): 192.168.50.1"
echo " 👉 Dải IP cấp cho điện thoại/laptop: 192.168.50.10 - .100"
echo ""
echo " 💡 BƯỚC TIẾP THEO:"
echo "    1. Chạy ./start_all.sh"
echo "    2. Mở Dashboard -> Mục Card chọn '$AP_IFACE' -> Start Sniffing"
echo "=================================================="
