# Ghi chú Tên miền Rác / Telemetry / SDK cần chặn bổ sung

Tài liệu ghi nhận các tên miền phụ/SDK/telemetry xuất hiện trong quá trình test thực tế trên thiết bị di động (`192.168.50.10`), làm che khuất tên miền nội dung chính (`Streaming`, `chat`, v.v.) trong cột `websites`.

## 1. Nhóm Streaming (Facebook, TikTok, SoundCloud)
- **SoundCloud:**
  - `api-sdk.datadome.co` (SDK chống bot của SoundCloud, lấn át `api-mobile.soundcloud.com` / `sndcdn.com`) → Đề xuất chặn từ khóa: `'datadome.co'`
- **Facebook / Meta:**
  - `lookaside.facebook.com` (dịch vụ phụ/API nền Facebook) → Đề xuất chặn: `'lookaside.facebook'`
  - `z-m-gateway.facebook.com` (gateway nền chung của Facebook app) → Cân nhắc chặn `'z-m-gateway.facebook'` nếu tiếp tục đè lên `video-*.fbcdn.net` hoặc `chat-e2ee.facebook.com`
- **TikTok:**
  - `libra32-normal-alisg.tiktokv.com` (dịch vụ A/B config của TikTok) → Đề xuất chặn: `'libra'` + `'tiktokv'` hoặc `'-normal-alisg.tiktokv'`
  - `mon16-normal-alisg.tiktokv.com` (telemetry/monitoring — cần kiểm tra lại `'mon.'` vì hiện tại chỉ khớp `mon.` có dấu chấm, không khớp `mon16-`) → Đề xuất chặn: `'mon16-'` hoặc `'.tiktokv.com'` nếu chỉ muốn giữ `tiktokcdn.com`
  - `oec-im-tt-sg.tiktokglobalshopv.com` (luồng quảng cáo/TikTok Shop khi lướt feed) → Đề xuất chặn: `'tiktokglobalshop'`

## 2. Lưu ý khi áp dụng vào `live_pipeline.py`
- Thêm các từ khóa trên vào `BLACKLIST_KEYWORDS` trong `network_agent/live_pipeline.py` sau khi hoàn tất thu thập bộ 5 file CSV sạch (`01..05*.csv`).
- Khi bổ sung vào `BLACKLIST_KEYWORDS`, viết thêm test trong `network_agent/tests/test_deep_online.py` trước theo quy trình TDD.
