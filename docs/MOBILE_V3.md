# V3.0 beta — Mobile First: hướng dẫn chạy và nghiệm thu

## Thay đổi
- Giao diện nhận diện xanh, form ưu tiên điểm đi/đến, nút cảm ứng, thanh điều hướng dưới và thẻ điểm đón. Tham khảo cách tổ chức tìm đường VinBus, không sao chép tài sản/logo. https://vinbus.vn/vi/huong-dan-tim-kiem-lo-trinh-tra-cuu-thong-tin-buyt-va-quan-ly-the-thang-thuan-tien-tren-ung-dung-vinbus
- Không còn chọn ngày/khung giờ. UI gửi `depart_now=true`; backend dùng thứ và giờ thực tế tại Hà Nội. API cũ vẫn nhận period/day để tái lập benchmark. UCS nhanh nhất mặc định sử dụng lịch tần suất theo thời điểm đến trạm; các tiêu chí khác vẫn dùng snapshot chờ trung bình. Khi không có chuyến theo mô hình, không bịa ra tuyến đang hoạt động.
- Thẻ điểm đón: đi bộ đến trạm, giờ xe dự kiến đến (chọn chuyến từ lúc tới trạm), chờ sau khi đi bộ, hai chuyến kế tiếp. Thời gian được tính theo cùng snapshot mạng đã hiệu chỉnh TomTom khi có mẫu. Với chế độ không xét lịch, thẻ là dự báo độc lập, không cộng lần nữa vào tổng ETA. Không có dữ liệu GPS xe thực tế. Phải tìm lại đường để cập nhật dự báo lúc khác.
- GPS WebView/trình duyệt: deadline 12 giây khi trang đang hoạt động, giữ tọa độ đã nhận và kiểm tra sai số; Windows có nút Thử định vị Windows sử dụng GeoCoordinateWatcher (PowerShell/.NET Framework), chỉ khi người dùng bấm, tối đa 10 giây, không đổi quyền/dịch vụ hệ điều hành. Không đảm bảo thành công nếu Windows không có nguồn định vị.
- PWA cache app shell tĩnh, không cache API hoặc tọa độ tự động. Bấm Lưu lộ trình để lưu có chủ ý trên thiết bị. Mở lại bản lưu hiển thị rõ ETA cũ; xóa bản lưu khi không cần. Không có bản đồ nền ngoại tuyến, không tìm đường mới offline trên điện thoại.
- Android: dùng WebView native + foreground service riêng (thay cho Capacitor để tránh thêm toolchain Node). Hạn chế quyền và origin HTTPS. Chỉ theo dõi nền khi xác nhận đã lên xe, chọn chặng và bật nút; thời gian mô hình cố định tại lúc bật, không truy vấn TomTom dưới nền. Chuyển chặng thì bật lại; có thông báo dừng. Chưa nghiệm thu trên điện thoại. Các cảnh báo xe đến/tuyến yêu thích vẫn trong giao diện; hỗ trợ notification web tùy trình duyệt.

## PC
Giải nén release.zip, giữ `.venv`, `.venv-build`, `.git`. Chạy `build_windows.bat` để build EXE; bản cá nhân lấy key từ `.env`. Chạy EXE mới trong `dist/desktop`. `run_app.bat` vẫn là bản web. Không cần thay đổi Python dự án khác.

## Mobile thử nghiệm ngay (không cần APK)
1. Chạy `run_app.bat` trên PC. Cài Tailscale trên PC và điện thoại; vào cùng tailnet của nhóm. `tailscale serve --bg 8765`, lấy URL HTTPS bằng `tailscale serve status`. Không dùng Funnel/public trước khi xác minh quyền dữ liệu.
2. Điện thoại mở URL HTTPS, cấp quyền vị trí khi bấm Vị trí của tôi. Android Chrome: Install app; iOS Safari: Share > Add to Home Screen. Máy PC phải đang chạy và truy cập được; nếu PC tắt thì không thể tìm đường mới.
3. APK: xem `android/README.md`, dùng URL HTTPS trên. Mở thư mục android trong Android Studio, cài SDK 35, JDK 17, Gradle 8.9; sync, Build APK. Nếu Gradle đã có trong PATH, chạy `build_android.bat` hoặc `build_android.bat -PbackendUrl=https://your-trusted-domain`. Debug APK chỉ phục vụ test; signed APK dùng keystore riêng.

## Máy chủ độc lập (bản thử nghiệm có xác thực, không phải dịch vụ công cộng production)
Cần máy chủ Linux có Docker Compose, tên miền do nhóm sở hữu trỏ IP, cổng 80/443, quyền tái phân phối/khai thác dữ liệu đã xác minh và ngân sách API. Không thể dùng GitHub Pages để chạy Python. Docker/Caddy chưa được chạy trong môi trường xây dựng tài liệu.
- Dùng bản source sạch, tự đưa network.json được phép sử dụng vào `data/processed/`. Không đưa `.env` cá nhân hoặc data chưa được phép lên repository.
- Sao chép `deploy/.env.example` thành `deploy/.env`, cấu hình domain, username, TomTom key trên server, hash mật khẩu bằng `docker run --rm -it caddy:2.10 caddy hash-password` (nhập password theo prompt); đặt hash trong dấu nháy đơn. Cấu hình quyền đọc file mạng và `.env` chỉ cho người có trách nhiệm. Không commit mật khẩu hoặc key.
- Từ thư mục gốc chạy `docker compose --env-file deploy/.env -f deploy/compose.yml up -d --build`. Caddy cấp TLS khi DNS/cổng đúng; Python chỉ được expose trong mạng compose. Truy cập HTTPS và đăng nhập. Dừng `docker compose --env-file deploy/.env -f deploy/compose.yml down`.
- Chỉ pilot nhóm nhỏ. Giới hạn 3 POST đồng thời và guard quota TomTom cục bộ; cần reverse-proxy rate limiting, xác thực phù hợp, giám sát, kiểm soát chi phí và kiểm thử tải trước public release. Không lưu raw GPS; reverse geocoding/tìm đường gửi tọa độ cần thiết đến backend và TomTom theo thao tác. Không mở trực tiếp port Python ra Internet.

## Nghiệm thu một lần
- `verify_final.bat`, `build_windows.bat`; mở EXE test GPS, fallback Windows, kéo ghim; ETA có/không traffic.
- Test trên Android/PWA ở 360/390/430 px: không tràn ngang, nhập điểm, bản đồ, chọn nhiều phương án, điểm đón và giờ xe, trạm cuối, ngoài giờ chạy, qua nửa đêm.
- Android APK: GPS thật, cấp/từ chối quyền, sai số lớn, khóa màn hình, cảnh báo 10/5 phút/gần trạm, dừng foreground service, chuyển chặng, tiết kiệm pin. Kiểm tra khi offline và khi backend không hoạt động.
- Kiểm tra địa chỉ thật qua TomTom (không chỉ mock), so ETA hành trình thực địa. Dữ liệu tần suất không phải dữ liệu GPS/giờ xuất phát được nhà xe xác nhận.
- GitHub: source ZIP không có key, data hay bản cá nhân. Push bằng Git trên máy có quyền; kết nối ChatGPT trước đó bị 403. Không công khai bản Personal/Release có khóa.
