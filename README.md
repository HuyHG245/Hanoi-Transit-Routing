# Cách tải cho từng nền tảng:
1. IOS: Mở bằng trình duyệt mặc định -> Chia sẻ -> Thêm vào màn hình chính | Link Tailscale: https://desktop-rcj5jnb.tail9db7d3.ts.net
2. Android: Tải file .apk từ phần Releases | Link Tailscale: https://laptop-huyhoang.tail5d5630.ts.net/
3. Windows: Tải file .exe trực tiếp từ phần Releases 


> **V3.4 Beta** — xem `docs/PROGRESS_V34.md` cho chức năng mới, kiểm thử và các mốc nghiệm thu chưa hoàn thành.

# Hanoi Transit Routing — V2.8.3 PWA
Mini project CSE3050 (Trí tuệ nhân tạo), nhóm 5 người. Tìm đường xe buýt/metro Hà Nội bằng BFS, UCS, DFS, IDS tự cài đặt. Một backend Python dùng chung cho PC và mobile; PWA cài qua trình duyệt, không phải APK/EXE native.

## Cài đặt / cập nhật
**Đang có dự án:** tắt server, sao lưu dự án cũ. Giải nén ZIP vào thư mục mới hoặc dùng repository sạch đã clone; nếu thay thế mã nguồn trong thư mục cũ, giữ `.git`, `.venv`, `.env`, `data/raw`, `data/updates` và bản sao `data/processed`. Không xóa các thay đổi của nhóm chưa commit. Xóa thủ công các file lịch sử `upgrade_v*.bat`, `V*_UPDATE.md`, `STEP3_TIMBUS.md` và `docs/PROGRESS_V*.md` nếu không còn cần; ZIP sạch không chứa chúng. Nếu dùng thư mục mới, tạo `.venv` mới ở đó (venv Windows không nên di chuyển giữa các thư mục). Copy sáu file raw và `.env` từ bản cũ, không copy `.venv`/`.git` từ thư mục khác.

**Cài lần đầu:** chạy `setup_windows.bat` (Python 3.12, venv cục bộ, không thay PATH). Lệnh tương đương `python -m venv .venv` và `.venv\Scripts\python.exe -m pip install -r requirements.txt` nếu interpreter phù hợp. Tải dữ liệu:
```cmd
.venv\Scripts\python.exe -m src.download_data
```
Lưu PDF toàn bộ trang Timbus thành `data/raw/timbus.pdf`. Xem [nguồn](docs/data_sources.md). Nếu đã có 6 file raw thì không tải lại. File `.env` chứa `TOMTOM_API_KEY=...`; tạo từ `.env.example` nếu chưa có. Bật Search, Traffic, Reverse Geocoding trên MyTomTom. Không commit `.env`.

## Chạy và cài ứng dụng
1. Chạy `build_data.bat` (rebuild, tests và benchmark). `run_app.bat` khởi động server tại `http://127.0.0.1:8765`. `verify_final.bat` nghiệm thu tổng hợp, kiểm tra bốn API TomTom; Node.js là tùy chọn để chạy test JS. Nếu chỉ muốn kiểm tra code không cần API, chạy `.venv\Scripts\python.exe -m pytest -q`.
2. PC: Chrome/Edge mở URL, dùng biểu tượng cài app hoặc menu Install app. App mở cửa sổ riêng. Backend vẫn cần chạy.
3. Mobile: dùng HTTPS qua mạng riêng Tailscale Serve (hướng dẫn [DEPLOYMENT.md](docs/DEPLOYMENT.md)); cài từ menu trình duyệt. Không mở `127.0.0.1:8765` trên điện thoại (đó là loopback của điện thoại). Không mở cổng backend ra Internet. Thiết bị cấp quyền GPS/thông báo. GPS nền khi khóa màn hình không được đảm bảo.
4. `update_transit.bat` khi server đã dừng để kiểm tra bản dữ liệu mới; dùng `--apply` khi muốn áp dụng, `--rollback` để khôi phục.

## Mã nguồn
- `src/graph.py`, `src/search.py`, `src/route.py`: lõi AI. `src/smart_routing.py`, `src/vehicle_schedule.py`: tìm nhiều phương án, trọng số giao thông, lịch chạy.
- `src/integrate.py`: kết hợp dữ liệu; `src/gtfs_prepare.py`, `src/timbus_extract.py`, `src/data_prep.py`, `src/toidi_profile.py` xử lý nguồn.
- `src/providers.py`, `src/journey_live.py`, `src/followed_traffic.py`, `src/transit_update.py`: kết nối dịch vụ và cập nhật.
- `app/server.py`: HTTP API; `app/index.html`, `app/*.js`, `app/responsive.css`: giao diện. Manifest, icon và service worker hỗ trợ cài PWA.
- `tests/`, `src/experiments.py`, `notebooks/`: kiểm thử và thực nghiệm. Cài `requirements-notebooks.txt` nếu cần chạy notebook.
- [CODE_GUIDE.md](docs/CODE_GUIDE.md): bản đồ hàm/dòng code để bảo vệ. [FINAL_TECHNICAL.md](docs/FINAL_TECHNICAL.md): thiết kế nền V1. [FINAL_ACCEPTANCE.md](docs/FINAL_ACCEPTANCE.md): nghiệm thu bản phát hành.

## Push GitHub
ZIP chỉ chứa mã nguồn, kiểm thử, notebook và tài liệu cần thiết. Không chứa khóa, dữ liệu gốc, dữ liệu dẫn xuất, kết quả sinh tự động, môi trường Python hay lịch sử Git. `git add .` rồi `git status` kiểm tra trước khi commit; `git diff --cached` để rà soát. Nếu dữ liệu/khóa từng được track, `.gitignore` không tự bỏ chúng khỏi lịch sử. Không force push. Nhóm tự thêm mã nguồn vào repository đang quản lý.

## Giới hạn và nguồn
Toidi-data snapshot 2026-09-27, World Bank GTFS lịch sử, Timbus/Transerco, © OpenStreetMap contributors. Không dùng API chỉ đường bên ngoài; TomTom chỉ phục vụ tìm địa điểm, địa chỉ và giao thông. ETA theo lịch và mẫu giao thông hiện tại, không dự báo chính xác tương lai; chỉ các cạnh buýt có mẫu khớp được hiệu chỉnh. Metro không áp hệ số đường bộ. Đi bộ và giá metro là ước lượng, xe buýt trên bản đồ là mô hình theo lịch, không phải GPS phương tiện thật. PWA cần server đang chạy và kết nối mạng; offline không tính được đường mới. Vị trí được chia sẻ với TomTom khi người dùng yêu cầu tìm/đổi địa chỉ, không lưu lịch sử GPS mặc định. Dữ liệu Timbus và các nguồn khác không kèm ZIP để tránh tái phân phối chưa được kiểm tra.

## Build Windows EXE / GitHub Releases
Run `build_windows.bat` on Windows x64 with Python 3.12 and the prepared network. It uses an isolated `.venv-build`, runs tests, freezes `desktop_launcher.py` into a portable EXE and verifies the packed app before creating the ZIP and checksum under `release/`. The packaged EXE opens its own pywebview / Edge WebView2 window without CMD or a Chrome tab; WebView2 Runtime is required. Closing the window shuts down the local backend. The packaged API self-test does not certify GUI/GPS/notification behavior. See [release guide](docs/RELEASE.md). The mobile version remains a responsive installable PWA served by the running backend over HTTPS. This source bundle does not include a prebuilt EXE. Do not publish the full data bundle or data-bearing EXE until redistribution rights are confirmed.

## V3.0 Mobile First (beta)
Xem [hướng dẫn và nghiệm thu V3](docs/MOBILE_V3.md). Phiên bản mới tự lấy giờ Hà Nội, thêm ETA điểm đón và mã nguồn Android. EXE/APK và cloud cần nghiệm thu thực tế.
