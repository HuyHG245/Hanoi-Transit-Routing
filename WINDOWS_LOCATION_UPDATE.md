# V3.4 Windows Location Update

Bản cập nhật phục vụ kiểm thử định vị trên Windows 10/11, dựa trên release.zip V3.4.
Không thay đổi mã nguồn Android, dữ liệu, thuật toán BFS/DFS/UCS/IDS hoặc TomTom API.

## Cách thử nhanh (không build lại EXE)

1. Sao lưu các file mã nguồn cũ nếu đã sửa riêng. Giải nén bản đầy đủ hoặc bản cập nhật nhỏ vào thư mục dự án hiện có: `C:\Users\hello\My_VSC\Hanoi-Transit-Routing`.
   Bản ZIP chứa thư mục `Hanoi-Transit-Routing`; tránh tạo thư mục lồng trùng tên. Giữ nguyên `.venv`, `.venv-build`, `.env` hiện có. Bản cập nhật nhỏ không chứa `.env`.
2. Chạy `test_windows_location.bat`. Script dùng `.venv-build` đã có và mở WebView2 từ mã nguồn trên cổng 8766, không ảnh hưởng backend Tailscale 8765.
3. Bấm **Vị trí của tôi**. Chấp nhận quyền nếu được hỏi. WebView2 được thử trong 6 giây; nếu không có tọa độ phù hợp và không có từ chối quyền, Windows Location sẽ được thử (tối đa 34 giây). Windows sẽ thử WinRT trước và System.Device sau nếu không có kết quả hoặc gặp lỗi kỹ thuật. Nếu quyền bị từ chối hoặc dịch vụ bị vô hiệu hóa, không thử API khác để vượt quyền.
4. Nếu chưa lấy được tọa độ, nhấn **Mở cài đặt vị trí Windows**. Bật Location services và quyền vị trí cho ứng dụng desktop; kiểm tra Wi-Fi và không đặt mặc định một vị trí giả. Thử lại hoặc nhấn **Thử riêng định vị Windows** để tách WebView2 khỏi bài kiểm thử. Nếu vẫn lỗi, chạy `diagnose_windows_location.bat`, gửi mã lỗi và tên provider hiển thị. Script này không in tọa độ.
5. Nếu nhận vị trí sai số lớn hơn 150 m, cần xác nhận hoặc chỉnh ghim trước khi tìm đường. Nếu Windows không cung cấp vị trí, dùng tìm địa chỉ hoặc chọn điểm trên bản đồ. Không dùng IP geolocation và không tự thay tọa độ bằng một địa điểm tại Hà Nội.
6. Khi định vị thực tế đã ổn, mới chạy `build_windows.bat` để đóng gói EXE. EXE cũ không tự nhận code này.

## Giới hạn
- Máy Windows không có GPS hoặc không có dữ liệu định vị từ Wi-Fi có thể không cung cấp được vị trí. API WinRT và System.Device đều phụ thuộc dịch vụ định vị và quyền của Windows. Không đảm bảo mọi máy sẽ nhận được tọa độ.
- Đã kiểm thử Python/JavaScript, API UCS và tính toàn vẹn ZIP trong môi trường Linux. Chưa thể chạy PowerShell WinRT, WebView2 hoặc GPS thực tế trên Windows tại đây.
- Bản đầy đủ là bản cá nhân giữ cấu hình TomTom sẵn có từ release.zip gốc. Không public bản chứa .env lên GitHub. Bản cập nhật nhỏ không có thông tin xác thực.
- Android/iOS: chưa sửa lỗi định vị riêng trên các nền tảng này. JavaScript điều phối native Windows chỉ chạy khi có cầu nối pywebview; service worker được tăng version để cập nhật tài nguyên mới. Backend đang chạy ở 8765 có thể tiếp tục phục vụ điện thoại; khởi động lại khi muốn nó dùng source mới.

## Kiểm thử
- 92 bài pytest passed.
- 45 kiểm tra/tình huống JavaScript passed (9 tình huống định vị Windows).
- Self-test launcher: 5.038 điểm dừng, 165 tuyến, tài nguyên web và API UCS passed.
