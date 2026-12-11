# V1.2 — Độc lập Windows/Android, điểm dừng, tách thuật toán

Bản thử nghiệm từ V1.1 Map First. Chưa nghiệm thu EXE/APK trên thiết bị thật. Không cần Tailscale với hai bản build mới. iOS không sửa trong đợt này.

## Cách build
- Giải nén ZIP Personal vào thư mục cha, ghi đè mã nguồn; giữ .venv, .venv-build, .env, cấu hình Android Studio. Đóng app cũ.
- Windows: chạy build_windows.bat. Mặc định nhúng khóa TomTom ngắn hạn từ .env vào EXE (PyInstaller add-data). Người nhận EXE không cần .env, nhưng khóa có thể bị trích xuất. Nếu không muốn nhúng: build_windows.bat --no-embed-key. Kiểm thử EXE khi không có .env cạnh file. Bản build cần dữ liệu network.json; điều kiện cấp phép dữ liệu phải kiểm tra trước khi phân phối.
- Android: mở thư mục android trong Android Studio, Gradle Sync (AGP 8.7.3, Gradle 8.9, JDK 17, SDK 35). Plugin Chaquopy 16.1.0 tải runtime Python 3.12; sử dụng Python 3.12 sẵn có trên máy build. Nếu cần chỉ định Python: thêm buildPythonPath=C:/.../python.exe trong android/gradle.properties (đường dẫn máy cá nhân). Build > Generate APK(s) hoặc :app:assembleDebug. APK: android/app/build/outputs/apk/debug/app-debug.apk. APK dùng ABI arm64-v8a hoặc x86_64. Không nhập URL máy chủ. Tắt Tailscale và mở app khi PC tắt để nghiệm thu. Bản debug cùng chữ ký có thể cập nhật bản cũ; nếu chữ ký khác, cần gỡ bản cũ (mất dữ liệu thiết bị). Không nhúng key nếu build với -PnoEmbedKey=true.
- Backend Android chạy loopback 127.0.0.1:17654, giữ trạng thái trong tiến trình, giới hạn truy cập qua cookie phiên ngẫu nhiên, không mở cổng LAN. WebView, quyền vị trí, JourneyService còn cần kiểm thử thật. Internet vẫn cần cho TomTom và tải Leaflet/bản đồ nền. Không phải GPS trực tiếp của xe.
- Cảnh báo: EXE/APK demo chứa khóa có thể đọc được; mọi người dùng chung hạn mức tài khoản. Không push ZIP Personal, .env, demo_tomtom_key.txt hoặc binaries chứa khóa lên repo mã nguồn. Thu hồi/đổi khóa sau demo. Mỗi tiến trình có giới hạn gọi riêng, không phải hạn mức tổng.

## Mã nguồn để bảo vệ
- src/search.py: hàm search giữ giao diện cũ, xác thực tham số và điều phối bốn module.
- src/thuat_toan/tim_kiem_bfs.py: tim_kiem_bfs — hàng đợi FIFO, tìm theo số bước.
- src/thuat_toan/tim_kiem_dfs.py: tim_kiem_dfs — ngăn xếp LIFO, không đảm bảo tối ưu.
- src/thuat_toan/tim_kiem_ucs.py: tim_kiem_ucs — heap, ưu tiên tổng chi phí; kiểm tra đích khi lấy khỏi heap, hỗ trợ đồ thị theo lịch.
- src/thuat_toan/tim_kiem_ids.py: tim_kiem_ids — tăng giới hạn độ sâu, hàm tim_kiem_gioi_han đệ quy, chống chu trình trên đường hiện tại.
- src/thuat_toan/dung_chung.py: ThongKe, truy_vet, chi_phi_canh (giữ alias edge_cost để không phá code cũ).
- src/graph.py: Network, Graph, ScheduleGraph; mô hình trạng thái và cạnh.
- src/route.py: find_route; chuyển cạnh thành các chặng.
- src/tram_dung.py: DanhMucTram.cac_tuyen_qua_tram — tìm tất cả tuyến có ID trạm chính xác, chiều, ETA theo lịch, phân biệt trạm cuối không đón tiếp.
- app/server.py: GET /api/stop-routes?id=...; app/index.html: draw và stopPopup hiển thị điểm dừng dọc chặng đang chọn. Giữ biểu tượng lớn cho điểm lên/xuống/chuyển tuyến. Các tuyến thay thế không phủ toàn bộ trạm lên bản đồ. app/map-first.css: kiểu biểu tượng.
- packaging/build_windows.py, desktop_launcher.py, src/cau_hinh_demo.py: đóng gói/nạp khóa demo. android/app/build.gradle: tạo bundle dữ liệu và mã Python; backend_android.py: server cục bộ; MainActivity.java: khởi động WebView.

## Kết quả kiểm thử
- Python 103/103; JavaScript 71 kiểm tra/tình huống cũ; kiểm tra cú pháp JS toàn app.
- 135 phép đối chiếu thuật toán trước/sau tách (đường đi, trạng thái, số nút, frontier, không so runtime), dùng 15 cặp điểm mẫu và 5 tiêu chí UCS, tất cả trùng nhau.
- Metro: dữ liệu 2026-09-27, 2A (12 ga), tuyến 3 đoạn Nhổn–Cầu Giấy (8 ga). 188/188 cặp ga trong cùng tuyến có chặng metro trong kiểm thử giữa ngày thứ Hai. Có ví dụ kết hợp metro và buýt (Cát Linh → Tòa án Nhân dân quận Đống Đa, 2A + 104). Không có kết nối metro trực tiếp giữa 2 tuyến đang khai thác; có thể cần buýt/đi bộ. Không xác minh giá vé và giờ tàu hiện hành, không có GPS tàu trực tiếp.
- Backend Android chạy mô phỏng từ thư mục staging chỉ với thư viện chuẩn Python; /api/meta, /api/route và chặn yêu cầu không xác thực/cross-origin đạt. Chưa chạy Gradle/Android thật, chưa build Windows thật, chưa gọi TomTom bằng khóa thật. Tài liệu ôn tập V1.1 có số dòng thuật toán cũ; dùng hướng dẫn này thay cho phần đó.
