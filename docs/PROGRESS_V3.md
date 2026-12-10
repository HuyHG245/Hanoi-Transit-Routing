# Hanoi Transit Routing — V3.0 beta, Mobile First
**Ngày:** 10/12/2026 · Bản phát hành thử nghiệm, không phải bản production.

## Kết quả và phạm vi
Giữ toàn bộ dữ liệu, thuật toán AI BFS/DFS/IDS/UCS, mô hình đồ thị, luồng tìm nhiều phương án, TomTom, theo dõi tuyến, ETA, thông báo và Desktop EXE. V3 sửa luồng giao diện để khởi hành ngay, thêm dự báo điểm đón, GPS dự phòng Windows, mã nguồn Android, theo dõi nền chặng đang đi và hướng dẫn deploy HTTPS. Giao diện tham khảo tổ chức tìm đường của VinBus, thiết kế nhận diện riêng. Thay Capacitor bằng Android WebView native + Java foreground service để giảm phụ thuộc toolchain; dùng chung giao diện web, backend Python.

| Hạng mục | Trạng thái | Bằng chứng / điều kiện còn thiếu |
|---|---|---|
| V3.1 Định vị | Đã sửa code; chờ máy thật | JS deadline 12s, Windows fallback tối đa 10s; test fake clock/validation; Windows thực tế chưa kiểm chứng |
| V3.2 UI Mobile | Đã triển khai CSS/HTML/JS | Bố cục xanh, nút cảm ứng, thanh điều hướng, thẻ điểm đón, bỏ ngày/khung giờ; kiểm tra tham chiếu ID; Chromium bị chặn localhost |
| V3.3 Android | Mã nguồn Gradle + Java đã có, chưa build | SDK 35/JDK17/Gradle8.9; cần Android Studio, server HTTPS; chưa biên dịch Java Android |
| V3.4 Backend cloud | Có template deploy, chưa deploy | Docker Compose+Caddy TLS/authentication; cần host/DNS/quyền dữ liệu; Docker chưa chạy thử |
| V3.5 Background | Mã nguồn foreground service Android | Chỉ chặng xác nhận lên xe, xử lý GPS cục bộ, thời lượng snapshot, dừng theo yêu cầu/gần điểm xuống; chưa nghiệm thu khóa màn hình |
| V3.6 Notifications | Mã nguồn native thông báo xuống xe | Ngưỡng 10/5 phút/gần trạm, chống lặp trong một phiên; thông báo xe đến và tuyến yêu thích dùng cơ chế web hiện có; chưa xác thực trên điện thoại |
| V3.7 Offline | Đã triển khai app shell và lưu lộ trình | Cache tĩnh, lưu/xóa theo yêu cầu, ETA bản lưu đánh dấu cũ; chưa xác nhận browser offline thật; không tìm đường mới offline |
| V3.8 Tích hợp | Đã giữ chung API và giao diện | Python và JS tests; EXE, APK và giao diện cảm ứng chưa chạy trên thiết bị |
| V3.9 Release | ZIP mã nguồn đã đóng gói; chưa production | Build Windows/Android, GPS thực địa, TomTom thực tế, bảo mật & tải cloud, GitHub 403 cần giải quyết |
| ETA điểm đón | Đã cài đặt và kiểm thử backend | `src/route.py`: từ thời điểm tới trạm đầu tiên, lịch tần suất trên snapshot cùng mạng; hiển thị 3 chuyến; không phải GPS xe |
| Bỏ khung giờ/ngày | Đã triển khai và kiểm thử API | `depart_now=true`, giờ và thứ theo múi giờ Hà Nội từ backend, giữ tham số API cũ cho thực nghiệm |

## Kiểm thử thực hiện trong lần cập nhật
- `python -m pytest -q`: **80 passed** (75 cũ + 5 mới). Các test mới kiểm tra giờ hiện tại cho 5 tiêu chí, ETA đón xe sau khi đi bộ, tính nhất quán chế độ lịch, fallback Windows validation và UI/cache scope.
- Node: **36 assertions** ở 5 file kiểm thử hiện có. `node --check`: tất cả script app và JS nội tuyến. Kiểm tra các ID DOM được tham chiếu; không thiếu/trùng ID.
- `python desktop_launcher.py --self-test`: **PASS** trên Linux cho tài nguyên web, API và UCS với mạng lưới 5.038 điểm, 165 tuyến (không phải chạy EXE Windows thật).
- Mạng lưới thật, cặp tọa độ hai ga, metro, thứ Năm 12:00 mô phỏng: cả 5 tiêu chí tìm được đường và có dự báo xe tới ga Cát Linh. Thời gian mô hình: UCS time xét lịch 21,72 phút; các tiêu chí static 26,72 phút. Không phải kết quả đi thực địa, không gọi API TomTom thật.
- Browser Playwright: **BLOCKED** `net::ERR_BLOCKED_BY_ADMINISTRATOR` truy cập localhost. Không có kết quả UI/GPS end-to-end và không tạo ảnh chụp giả.
- Android SDK, Gradle, Docker không có trong môi trường chạy. APK, Windows EXE, Docker image và vận hành HTTPS chưa được build/kiểm chứng. Key cá nhân giữ nguyên trong ZIP riêng, chưa kiểm tra hạn mức/quyền API ngoài thực tế.

## Giới hạn cần hiểu đúng
* Toidi/World Bank/Timbus không cung cấp live GPS từng xe. Dự báo xe đến trạm là lịch tần suất + thời gian đi từ đầu tuyến, chọn chuyến có thể đón sau khi đi bộ. Chế độ nhanh nhất với lịch chạy: ETA đã tính thời gian chờ, không cộng thẻ đón xe lần nữa. Tiêu chí static dùng chờ trung bình, thẻ đón xe độc lập. Các mẫu TomTom chỉ hiệu chỉnh đoạn khớp, không bao phủ mọi đường. Kết quả dự báo phải tìm lại để cập nhật.
* Nền Android dùng dữ liệu chặng tại lúc bật, không tự chạy lại thuật toán dưới nền. Không đảm bảo hoạt động sau force-stop, thu hồi quyền hoặc tối ưu pin của nhà sản xuất. Không có APK iOS; dùng PWA.
* Tài liệu học thuật cũ vẫn dùng để giải thích thuật toán V2.8.3; một số dòng file route/server/UI đã thay đổi ở V3. Chưa cập nhật lại toàn bộ ảnh code và số dòng của Word cũ.
* Phần desktop cần WebView2 Runtime, build trên Windows. Mobile cần server HTTPS (pilot PC+Tailscale, hoặc máy chủ độc lập). GitHub không chạy Python. Bản private chứa key, không chia sẻ công khai. Public source không chứa dữ liệu chưa xác minh quyền tái phân phối.

## Việc còn lại phía người dùng
1. Giải nén release.zip vào thư mục cũ; giữ `.venv`, `.venv-build`, `.git`. Chạy `verify_final.bat`, `build_windows.bat`, mở EXE.
2. Thử PWA trên Android/iOS bằng HTTPS của Tailscale như `docs/MOBILE_V3.md`. Sau đó mở `android/` trong Android Studio, sync và build APK debug. Thiết lập URL HTTPS.
3. Nghiệm thu GPS, ETA, thông báo, route search, mạng yếu trên thiết bị thật. Triển khai server độc lập khi có host/domain hợp lệ; test Docker/TLS/auth, quota API, quyền dữ liệu.
4. Push source riêng khi có quyền ghi. Không push bản release.zip cá nhân hoặc APK/ZIP Personal chứa key.
