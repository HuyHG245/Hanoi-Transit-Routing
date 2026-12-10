# Hanoi Transit Routing — V3.4 Beta

## Phạm vi và kết quả
- Giữ nguyên theo SHA-256 hai file `src/search.py`, `src/graph.py` từ V3.0. Không thay BFS/UCS/DFS/IDS bằng dịch vụ ngoài.
- `arrival_planning.py`: tìm tối đa 15 điểm dừng phù hợp trong 700 m, nhóm theo pattern và chiều tuyến, dự báo tối đa 3 chuyến trong 6 giờ theo lịch. Màn hình tự làm mới 60 giây khi mở và có mạng; không gọi TomTom tự động cho bảng này.
- `route.py`: retime ứng viên tĩnh theo lịch trước khi xếp hạng, loại hành trình không khả thi trong chân trời 6 giờ. `smart_routing.py`: xếp hạng lại theo số liệu sau hiệu chỉnh, không ép phương án tĩnh đầu đứng đầu. Đây là tập ứng viên hữu hạn, không tối ưu đa mục tiêu theo thời gian toàn cục.
- Tiêu chí nhanh nhất dùng UCS theo lịch FIFO. Các tiêu chí khác sinh ứng viên từ đồ thị tĩnh. Lịch mô hình có thời gian chạy cố định theo khung giờ bắt đầu; không có GPS xe thật.
- `nearby-v4.js`: tìm trạm, dự báo nhiều chuyến, xem đường đi bộ theo yêu cầu rõ ràng (TomTom Routing API), tìm lại đường khi người dùng xác nhận đã xuống/chưa lên xe, tên điểm dừng tiếp theo. Chỉ đường đi bộ là bản xem riêng, chưa thay ETA hay cấu trúc đồ thị. Không tự gửi tọa độ đến TomTom cho tính năng này nếu chưa xác nhận.
- `mobile-v3.js`: đếm ngược dự báo tại thời điểm tính, cảnh báo dữ liệu cũ. Bảng trạm gần tự tính lại mỗi phút; thẻ phương án cần tìm lại đường để dự báo mới. Không giả định thời gian xe thực.
- `.github/workflows/ci.yml`: CI Linux/Windows chạy regression và build debug APK bằng Gradle 8.9/JDK17/SDK35. Workflow mới chưa chạy trên GitHub. Không phát hành APK debug như bản production.
- Giữ chức năng PWA, Desktop GUI, Android native foreground service và cấu hình HTTPS từ V3.0. Không tự thay đổi cấu hình Windows. Không có backend public được triển khai.

## Kiểm thử đã thực hiện
- 86/86 pytest trên bản có dữ liệu (80 cũ + 6 mới), 36 assertions JavaScript cũ, cú pháp JS (bao gồm inline script), không có ID HTML trùng.
- 140 truy vấn benchmark chạy lại (20 cặp, 7 cấu hình), số liệu trong outputs/benchmark_summary.json. UCS/BFS/DFS: 20/20 mỗi cấu hình; IDS: 5/20, 15 chạm giới hạn.
- Thử 5 tiêu chí trên mạng thật tại thứ Hai 12h mô phỏng, từ Cát Linh tới Yên Nghĩa (tọa độ cố định): đều tìm được phương án; 15 điểm dừng gần điểm đi. Không phải thời gian đo đi xe ngoài thực tế.
- API mới `/api/nearby` qua HTTP, `/api/walking` với mock provider; không gọi Routing API thật và không kiểm tra hạn mức thật.
- Chromium từ môi trường này bị chặn localhost (ERR_BLOCKED_BY_ADMINISTRATOR). Chưa nghiệm thu giao diện trình duyệt, GPS, thông báo hoặc PWA offline bằng thiết bị thật.

## Việc còn lại để đạt V4.0
1. Windows: build lại `build_windows.bat`, mở EXE và thử vị trí Windows/browser, quyền Location. Không cần thay Python hệ thống. Chưa xác nhận định vị của máy bạn đã được sửa.
2. TomTom: nếu cần bản xem đường đi bộ, bật Routing API cho key; thử trên một chặng. Không cần bật nếu chỉ muốn dùng transit search. Không ghi key vào bản GitHub.
3. Máy chủ: cấu hình `deploy/.env` và DNS/HTTPS, xác minh quyền phân phối dữ liệu, chạy docker compose; hiện không có máy chủ/credential để deploy. Chỉ thử nhóm nhỏ với Basic Auth; trước khi public cần kiểm thử tải, giới hạn truy cập theo người dùng/IP, giám sát, ngân sách API và bảo mật. Tối ưu pin và độ bền dịch vụ nền chưa có phép đo.
4. Android: chạy `build_android.bat` trên máy có SDK/JDK/Gradle, hoặc CI sau khi push. Cài debug APK, cấu hình origin HTTPS đã tin cậy. Nghiệm thu quyền GPS, nền/khóa màn hình, thông báo, mất mạng và giao diện thật. Ký APK release riêng nếu phát hành.
5. Đo sai số ETA theo chuyến thật, tích hợp GPS xe nếu có nguồn được cấp quyền. Chỉ đường đi bộ chính xác tích hợp vào hàm chi phí chưa hoàn thành; bản xem hiện tại không đổi ETA.
6. GitHub: lần thử ghi trước bị 403; chưa push bản này. ZIP public không chứa dữ liệu, báo cáo hay key. Workflow cần có quyền ghi workflow nếu push bằng connector. Tạo release chỉ sau nghiệm thu và kiểm tra license dữ liệu.
7. Điền tên, MSSV và đóng góp của năm thành viên trong báo cáo. Tài liệu V3.4 ưu tiên kiến thức L2/L3 và code thật; tài liệu cũ nếu giữ lại chỉ có giá trị tra cứu nguyên lý.

Không gọi đây là V4.0 hoàn chỉnh: chưa có APK/EXE mới đã build, máy chủ chạy ngoài Internet hoặc kiểm thử thiết bị thật. Không có công việc đang chạy nền.
