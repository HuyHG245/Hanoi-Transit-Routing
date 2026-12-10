# Cài PWA trên PC và mobile

## Kiến trúc
Một backend Python trên máy chủ; desktop và mobile đều dùng HTML/JS/CSS và các API cùng origin. Manifest `display: standalone`, icon 192/512, service worker thông báo + trang báo mất kết nối. Không có APK/EXE native, không tính đường khi backend tắt. Mobile có bố cục một cột, thanh điều hướng cố định, nút tối thiểu 44px, chiều cao bản đồ thích ứng và vùng an toàn màn hình. Desktop giữ hai cột. PWA không bảo đảm theo dõi GPS nền khi khóa màn hình.

## Windows
Chạy `run_app.bat`, mở Chrome/Edge tại `http://127.0.0.1:8765`. Menu Chrome → Cast, save and share / Install page as app (tên có thể khác theo phiên bản) hoặc nút cài ở thanh địa chỉ; Edge → Apps → Install this site as an app. Cho phép Location và Notifications. Khi mở app lần sau, server Python phải đang chạy. Không cần build lại backend khi cài PWA.

## Android/iOS — truy cập qua HTTPS riêng tư
Khuyến nghị **Tailscale Serve** để giữ backend bind `127.0.0.1`, không public API key quota. Cài Tailscale trên PC và điện thoại, đăng nhập/cấp quyền trong tailnet của nhóm, bật MagicDNS/HTTPS certificates nếu được yêu cầu. Trên PC, chạy server như trên, mở CMD khác:
```
tailscale serve --bg 8765
tailscale serve status
```
Mở URL HTTPS chính xác được lệnh trả về trên điện thoại đang kết nối tailnet. Không dùng Funnel hoặc port forwarding công khai. Nếu lệnh chưa có, cài/đăng nhập Tailscale và mở CMD mới; nếu thiếu HTTPS, làm theo hướng dẫn của CLI. Giữ PC thức và backend chạy khi thử nghiệm. Tắt chia sẻ bằng `tailscale serve reset` (chú ý lệnh xóa toàn bộ cấu hình Serve của máy; chỉ dùng nếu máy không có dịch vụ khác). Giới hạn truy cập tailnet cho các thành viên được phép. Không dùng địa chỉ HTTP LAN cho GPS; localhost trên điện thoại không trỏ tới PC.

- Android: Chrome → menu ⋮ → Install app / Add to Home screen, xác nhận cài đặt. Mở icon từ màn hình chính.
- iOS: Safari → Share → Add to Home Screen (Open as Web App nếu có). Web Push/notification và GPS phụ thuộc phiên bản hệ điều hành, quyền, và app đang hoạt động; cần nghiệm thu.
- Truy cập công khai sau này: triển khai backend trên máy chủ phù hợp, HTTPS và xác thực/rate limit, kiểm soát API quota. Không dùng `http.server` trực tiếp như server production công khai. Chưa triển khai hosting trong bản ZIP này.

Nguồn hướng dẫn: https://tailscale.com/docs/reference/tailscale-cli/serve ; https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable ; https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Installing .

## Nghiệm thu giao diện
DevTools Responsive: 320×700, 390×844, 768×1024; desktop 1440×900. Không tràn ngang, các nút và dropdown không bị che, thanh dưới đi tới form/map/results/tracking. Thử tìm đường, chọn phương án, kéo ghim và quyền GPS; thử mất mạng (thông báo mất server). Trên máy Android thực tế: cài icon, mở standalone, thử cảnh báo 10/5 phút khi đi xe với màn hình đang hoạt động. Nếu không có vị trí sau 25 giây, kiểm tra quyền và chọn điểm thủ công; không giả định vị trí IP là vị trí thật. Không cam kết thông báo khi màn hình khóa.
