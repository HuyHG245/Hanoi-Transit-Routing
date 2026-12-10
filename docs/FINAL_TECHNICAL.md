# Hanoi Transit Routing — thiết kế và bảo vệ mini project (thiết kế nền V1; xem CODE_GUIDE.md cho V2.8.3 PWA)

## Bài toán AI (L2 và L3)

Tác tử dựa trên mục tiêu: nhận vị trí đi/đến, tiêu chí và khung giờ; lập kế hoạch bằng tìm kiếm không có thông tin; trả về các hành động tiếp theo. PEAS: Performance = thời gian, giá vé, chuyển tuyến; Environment = mạng buýt/metro tĩnh theo snapshot; Actuators = đề xuất lộ trình; Sensors = dữ liệu nguồn và tọa độ người dùng. Đây là mô hình xác định, quan sát được trong phạm vi dữ liệu; giao thông thực tế là môi trường động và không quan sát hoàn toàn.

## Dữ liệu (bước 3)

- Toidi-data 2026-09-27 cung cấp 5.038 điểm, 167 tuyến (165 bus + 2 metro), mỗi tuyến hai pattern. Loại mã test 701, 6969. Còn 165 tuyến, 330 pattern, 12.270 cạnh đi xe, 1.117 cặp ứng viên đi bộ. Giữ nguyên dữ liệu thô.
- GTFS: AM 314 trip cách ly thuộc 31 route-direction; MD 6.713 và PM 3.301 trip được giữ. Ghép theo mã tuyến đã chuẩn hóa và hai đầu cạnh có hướng trong bán kính 100 m; bỏ kết quả gần đồng hạng nhưng khác thời gian. Khớp 3.966 cạnh MD. Dùng t_toidi × t_WB(period)/t_WB(MD), chỉ khi cùng cặp stop_id lịch sử và tỷ số 0,5–2; 3.386 AM và 3.966 PM. Các cạnh còn lại giữ thời gian toidi. GTFS cũ không được đưa vào topology hiện đại. Đây là hiệu chỉnh theo thời gian lịch sử, không chứng minh độ chính xác thực tế.
- Timbus: 150 mã, đối chiếu 147 tuyến buýt của toidi, 142 giá vé dương khớp, 290 pattern có giãn cách trong khoảng ghi ở Timbus. Nếu xung đột ưu tiên snapshot toidi, giữ thông tin xung đột. Tuyến 67/105/106/110/E11 chưa biết giá vé. Giá vé buýt thu mỗi lần lên xe, không có vé tháng hay vé liên thông. Metro dùng fare_levels theo số đoạn giữa ga, là mô hình ước lượng chứ không phải biểu giá đã xác minh.
- 9 lần lặp liên tiếp cùng chỉ số trạm được bỏ; 26 thời gian đoạn bằng 0 được thay bằng lịch sử MD khớp hoặc khoảng cách / tốc độ giả định. Không gộp các trạm đối diện hoặc hai điểm cùng tên. Các cặp `walks` từ JSON được hiểu là ứng viên liên kết không hướng; trường thứ ba không có tài liệu xác nhận nên lưu nguyên, tính thời gian riêng theo khoảng cách Haversine × 1,3 / 1,25 m/s + 15 s (tối thiểu 15 s), loại liên kết dài hơn 500 m. Không bảo đảm có lối đi thực tế. Đi từ/đến trạm dùng tối đa 20 ứng viên trong bán kính cấu hình, mặc định 500 m. Việc giới hạn ứng viên có thể bỏ qua phương án tốt hơn ngoài tập.
- Khung giờ tĩnh: AM 8h, MD 12h, PM 17h; kiểm tra ngày và giờ đại diện với schedule + offset tại trạm; chờ bằng nửa headway. Không mô phỏng lịch đến/rời theo thời điểm thực tế tại từng lần chuyển xe; không đảm bảo tuyến còn hoạt động khi đến trạm chuyển.

## Đồ thị trạng thái (bước 4)

START/GOAL ảo; trạng thái ngoài xe `(0, stop_index, has_boarded)`, trên xe `(1, pattern_index, position, metro_board_position)`; bus dùng -1 ở trường cuối. Thứ tự điểm dừng giữ theo chiều, không tự đảo tuyến. Cạnh access, board (gộp lên xe và đi đoạn đầu), ride, alight, walk, egress. `has_boarded` đếm số lần lên xe sau lần đầu là chuyển tuyến, kể cả lên lại cùng tuyến. Đích yêu cầu đã đi ít nhất một đoạn trên phương tiện. Đồ thị được sinh lười bằng successors, không cần lưu mọi trạng thái; pattern + position hỗ trợ tuyến lặp. Giá metro tăng dần theo số đoạn; giữ vị trí lên xe để có trạng thái đủ thông tin. Không có chi phí âm.

## Thuật toán (bước 5)

| Thuật toán | Frontier | Mục tiêu |
|---|---|---|
| BFS | FIFO deque | ít cạnh đồ thị, không nhất thiết ít trạm |
| UCS | min-heap | chi phí tích lũy nhỏ nhất, kiểm tra đích lúc pop |
| DFS | LIFO stack | lời giải đầu tiên, không tối ưu |
| IDS | DLS lặp | ít cạnh nếu tìm thấy trước giới hạn; path-local cycle check |

UCS dùng tuple chi phí cộng được, sắp xếp từ trái sang phải: thời gian (phút, chuyển tuyến), vé (VND, thời gian), chuyển tuyến (số lần, thời gian), stops (số đoạn xe, thời gian), combined = w_time×phút + w_transfer×chuyển + w_fare×VND/1000 (tie-break thời gian). Giá chưa rõ: UCS fare và combined có w_fare>0 bỏ cạnh boarding; tiêu chí khác giữ và trả giá `null`. UCS tối ưu đối với chính đồ thị và cost này, không khẳng định tối ưu mạng thực tế. BFS/DFS/IDS không sử dụng trọng số. DFS/IDS mặc định giới hạn 30.000 nút, IDS độ sâu 30; trả status limit/depth_limit riêng, không đánh đồng không có đường. Frontier peak của IDS là độ dài stack đường đi, không hoàn toàn tương đương kích thước queue/heap. BFS/DFS O(V+E) trên đồ thị hữu hạn; UCS min-heap O((V+E) log E) với heap lazy duplicates; IDS O(b^d) thời gian, O(bd) bộ nhớ trong lý thuyết; thực tế path stack và generator. So sánh runtime phụ thuộc máy, không phải thời gian cả UI.

## Đầu vào/đầu ra và UI (bước 6–8)

`find_route(origin, destination, algorithm='ucs', criterion='time', period='MD', weights=None, max_depth=None, walk_radius_m=500, network=None, day=0, mode='all', max_expanded=None)` nhận tọa độ lat/lon, trả dict found/status, path, segments, num_stops, num_transfers, total_time, ride_time/wait_time/walk_time, total_fare, total_cost, nodes_expanded/generated, max_frontier, runtime_ms. `num_stops` là số đoạn đi xe giữa hai trạm. `total_cost` phụ thuộc tiêu chí; không so trực tiếp cost khác đơn vị. Server HTTP chỉ bind loopback 127.0.0.1; giao diện không cần package mới. Phương án so sánh là chạy UCS độc lập theo các tiêu chí, có thể cùng đường đi. Không phải k-shortest-path. UI không gọi API chỉ đường bên ngoài.

## Thực nghiệm và kiểm thử (bước 7–9)

Chạy `python -m src.experiments` trên `.venv` sau khi xây dữ liệu. 20 cặp điểm theo tên trạm thật, MD, thứ Hai, bán kính 500m; 140 truy vấn với bảy cấu hình. Dùng median và tỷ lệ tìm được lời giải, không so thời gian hành trình IDS trực tiếp vì 5/20 cặp thành công là tập con. So sánh UCS với NetworkX Dijkstra trên mạng nhỏ để xác minh, NetworkX không được dùng trong thuật toán sản phẩm. Bài kiểm tra dữ liệu thật xác nhận Cát Linh–Yên Nghĩa có lời giải chỉ metro. Thử nghiệm HTTP xác nhận các endpoint. JS được kiểm tra cú pháp. Kiểm thử trình duyệt localhost trong môi trường tạo mã bị chặn bởi quản trị; cần chạy demo trên Windows để kiểm tra Leaflet và các thao tác. Kiểm thử Python tại môi trường tạo mã là 3.13.5; dự án thiết kế cho 3.12, chưa chạy trực tiếp trên Windows.

## Bước 10 (mở rộng)

Có chế độ mô phỏng một tuyến buýt thông thường bị nhân thời gian 1–3, tìm lại UCS và hiển thị trước/sau. Không tác động metro/BRT, không lưu thay đổi. Không gọi TomTom thật, không có dữ liệu giao thông trực tiếp. Muốn tích hợp API thật cần xác minh điều khoản, độ phủ, quota và API key của nhóm; không hardcode key hoặc đưa lên GitHub. Chỉ nên làm nếu yêu cầu môn học cần.

## Câu hỏi bảo vệ

- Vì sao cần pattern/position thay vì mỗi trạm một đỉnh? Để phân biệt hướng, tuyến, trạng thái trên xe và tính tiền/chuyển tuyến đúng.
- Vì sao dùng heap? UCS lấy trạng thái có chi phí tích lũy nhỏ nhất, không phải nút sinh sớm nhất. Không kết thúc lúc sinh đích.
- Vì sao không gộp cả ba danh sách tuyến? Mã tuyến, thời điểm và lộ trình có thể khác; lấy cấu trúc mới hơn, ghép cạnh có hướng để đối chiếu lịch sử.
- BFS và IDS tối ưu gì? Số cạnh đồ thị có đơn giá bằng nhau, không phải thời gian hoặc số trạm thực tế.
- Vì sao DFS/IDS không phải thuật toán sản phẩm? DFS có thể đi vòng rất xa; IDS lặp tìm kiếm gây bùng nổ số nút trên mạng lớn.
- Vì sao giá vé chưa rõ trả null? Không có căn cứ xác nhận miễn phí; tối ưu fare loại phương án thiếu chi phí, kết quả chỉ tối ưu trong mạng có giá.
- Ứng dụng có giống Google Maps không? Đề tài chỉ dùng dữ liệu và thuật toán nhóm tự cài; bản đồ là lớp hiển thị, không có live routing.
