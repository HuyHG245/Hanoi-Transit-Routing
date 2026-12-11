# V3.4 Beta – Unified Place Search

Bản cập nhật kế thừa Windows Location Update. Không đổi src/search.py, src/graph.py, Android, dữ liệu hay cấu hình TomTom. Không cần cài thêm pip.

## Cài đặt nhanh (Windows)
1. Tắt app Windows và backend đang chạy trước khi ghi đè.
2. Giải nén ZIP Update vào thư mục CHA chứa Hanoi-Transit-Routing (ví dụ C:\Users\hello\My_VSC), chọn ghi đè file trùng. Giữ nguyên .venv, .venv-build, .env, data và android. ZIP Update chứa cả bản vá Windows Location trước đó và phần tìm kiếm mới, không chứa khóa hoặc dữ liệu.
3. Nhấn đúp test_windows_location.bat để chạy cửa sổ Windows trực tiếp từ mã nguồn ở cổng 8766; không dùng EXE cũ để thử bản mới. Hoặc run_app.bat để chạy backend/web ở cổng 8765. Tailscale Serve vẫn giữ cấu hình cũ; khởi động lại backend 8765 để cập nhật Android/iOS web, rồi mở lại app/trang. Không cần build APK mới.
4. Nhập tên địa điểm (ít nhất 4 ký tự để tự gợi ý), ví dụ Đại học Việt Nhật, Lotte Mall Tây Hồ hoặc địa chỉ có dấu phẩy. Chọn đúng kết quả rồi tìm đường. Có thể tìm tên/địa chỉ bằng nút Tìm địa điểm hoặc Enter (từ 2 ký tự). Nếu dùng tọa độ, nhập dạng lat, lon. Tìm kiếm không bảo đảm mọi địa điểm có kết quả hoặc có trạm trong bán kính tìm đường.
5. Nếu muốn chỉ dùng dữ liệu nội bộ, bỏ tích “Gợi ý địa điểm TomTom tự động”. Lịch sử chỉ lưu khi bật mục tương ứng; có thể xóa. Không tự xin GPS, không ghi lịch sử GPS; khi có tọa độ đã lấy, gửi độ phân giải 0,01 độ làm thiên hướng tìm kiếm.

## Cơ chế
- /api/search?source=local|places|all trả stops, places, warning. API cũ vẫn tương thích.
- Trạm: 180 ms debounce, địa điểm: 900 ms debounce. Hủy fetch cũ ở client và bỏ kết quả đến muộn (không bảo đảm hủy được lượt đã tới TomTom). TomTom typeahead, cache RAM 180 giây, giới hạn 50 lượt Search API mỗi ngày UTC theo tiến trình, ngừng gợi ý tự động sau tổng 40 lượt để dành phần còn lại cho thao tác thủ công. Khởi động lại tiến trình sẽ reset bộ đếm. Không phải hạn mức tài khoản TomTom; Traffic/Reverse/Walking có giới hạn riêng như trước.
- Nếu TomTom lỗi/hết lượt/thiếu key, vẫn hiện trạm nội bộ. Không dùng TomTom để thay thế AI tìm tuyến. Không có GPS trực tiếp của xe.
- Cập nhật service worker cache htr-shell-v4-3, không cache API response trong service worker.

## Kiểm thử
95 pytest (92 cũ + 3 mới), 45 kiểm tra JS cũ, 8 tình huống UI mới mô phỏng DOM/HTTP. TomTom được mock, không gọi key thật. Chromium của môi trường kiểm thử chặn localhost (ERR_BLOCKED_BY_ADMINISTRATOR), nên chưa nghiệm thu giao diện thực tế, Windows GPS hay điện thoại. Thử trên máy cá nhân trước khi build EXE.
