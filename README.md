# Hanoi Transit Routing — V1.2 Standalone Demo

Mini project CSE3050 (Trí tuệ nhân tạo), nhóm 11. Tìm lộ trình xe buýt và metro Hà Nội bằng BFS, UCS, DFS, IDS tự cài đặt.

## Cách tải cho từng nền tảng
- **Windows:** build EXE V1.2 hoặc tải file EXE V1.2 khi được đăng tại [Releases](https://github.com/HuyHG245/Hanoi-Transit-Routing/releases). Engine Python chạy trong máy người dùng; không cần Tailscale. Windows x64 và WebView2 Runtime được yêu cầu.
- **Android:** build APK V1.2 bằng Android Studio hoặc tải APK V1.2 khi được đăng tại Releases. Chaquopy đóng gói Python và dữ liệu cùng APK; không cần nhập URL máy chủ hoặc kết nối Tailscale.
- **iOS:** tạm hoãn bản độc lập. Hướng dẫn PWA cũ nằm trong [DEPLOYMENT.md](docs/DEPLOYMENT.md).

V1.2 là mã nguồn thử nghiệm; EXE và APK mới cần build, kiểm tra trên thiết bị thật trước khi phát hành. File cài đặt V1.1 không tự cập nhật. Xem [hướng dẫn V1.2](docs/PHIEN_BAN_V12.md).

## Cài đặt / cập nhật
- Tắt app/server cũ. Giữ .venv, .venv-build, .env, dữ liệu và cấu hình Android Studio hiện có; không chép .git hoặc môi trường ảo giữa các thư mục.
- Nếu cài mới: chạy `setup_windows.bat` với Python 3.12. Tải dữ liệu bằng `.venv\Scripts\python.exe -m src.download_data`, chuẩn bị `data/raw/timbus.pdf` theo [nguồn dữ liệu](docs/data_sources.md), sau đó chạy `build_data.bat` để tạo `data/processed/network.json`.
- Tạo `.env` từ `.env.example` và điền khóa TomTom cá nhân, không commit khóa. Bản demo nhúng khóa lúc build; người nhận file cài đặt không cần .env. Khóa có thể bị trích xuất, cần thu hồi sau demo. Tất cả thiết bị dùng chung hạn mức tài khoản.
- Windows: `build_windows.bat` tạo `dist/desktop/Hanoi-Transit-Routing.exe`; tùy chọn `--no-embed-key` để build không nhúng khóa. Kiểm tra EXE trong thư mục trống, không có .env. Kiểm tra quyền phân phối dữ liệu trước khi đưa binary có dữ liệu lên Releases.
- Android: mở thư mục `android` trong Android Studio (JDK 17, Gradle 8.9, SDK 35); sync Chaquopy 16.1.0, build APK. Tắt Tailscale và backend PC để kiểm tra. Tùy chọn `-PnoEmbedKey=true` để không nhúng khóa.
- Có thể chạy `test_windows_location.bat` để thử giao diện desktop từ mã nguồn; `run_app.bat` chạy backend web tại http://127.0.0.1:8765. `verify_final.bat` nghiệm thu; `update_transit.bat` cập nhật dữ liệu khi server dừng.

## Mã nguồn thuật toán
| Thuật toán | File |
|---|---|
| BFS | [tim_kiem_bfs.py](src/thuat_toan/tim_kiem_bfs.py) |
| UCS | [tim_kiem_ucs.py](src/thuat_toan/tim_kiem_ucs.py) |
| DFS | [tim_kiem_dfs.py](src/thuat_toan/tim_kiem_dfs.py) |
| IDS | [tim_kiem_ids.py](src/thuat_toan/tim_kiem_ids.py) |

`src/search.py` điều phối thuật toán; `src/thuat_toan/dung_chung.py` chứa hàm chi phí, truy vết, thống kê; `src/graph.py`, `src/route.py`, `src/smart_routing.py` xây dựng đồ thị và lộ trình; `src/tram_dung.py` tra cứu tuyến qua trạm. `app/` chứa giao diện và HTTP API; `android/` chứa mã native và backend cục bộ; `tests/` chứa kiểm thử.

## Tài liệu và giới hạn
- [V1.2](docs/PHIEN_BAN_V12.md): hướng dẫn build, mã nguồn và kết quả kiểm thử mới nhất. Các tài liệu V3.x và CODE_GUIDE.md trong docs là mốc lịch sử, số dòng thuật toán cũ không còn phù hợp V1.2.
- Dữ liệu nguồn: Toidi-data snapshot 2026-09-27, World Bank GTFS lịch sử, Timbus/Transerco, © OpenStreetMap contributors. ETA và giá vé là ước lượng; không có GPS xe/tàu trực tiếp. TomTom cung cấp tìm kiếm địa điểm, reverse geocoding và mẫu giao thông; các thuật toán AI của nhóm tự tìm tuyến. Internet vẫn cần cho dịch vụ TomTom và bản đồ nền.
- Mã nguồn public không chứa API key, dữ liệu raw/processed, file build hoặc ZIP Personal. Không force push. Lịch sử V1.1 được giữ trong Git.
