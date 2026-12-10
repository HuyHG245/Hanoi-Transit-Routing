# Bản đồ mã nguồn – V2.8.3 PWA

## Luồng gọi
`app/index.html` → POST `/api/route` (`app/server.py`) → `src/smart_routing.py` hoặc `src/route.py` → `src/graph.py` + `src/search.py` → JSON kết quả → giao diện. Với TomTom: `providers.py` → `smart_routing.live_routes` → cập nhật bản sao mạng → UCS chạy lại.

## Lõi Python (vị trí dòng theo bản ZIP này)

### `src/integrate.py` – Hợp nhất ba nguồn; lọc, ghép cặp có hướng và xây network.json

- `distance` — dòng 12–15.
- `canonical` — dòng 17–20.
- `historical_index` — dòng 22–29.
- `match` — dòng 31–41.
- `build` — dòng 43–132.
- `main` — dòng 134–137.

### `src/graph.py` – Mô hình trạng thái và hàm sinh cạnh; lịch chạy

- `Edge` — dòng 12–25.
  - `Edge.seconds` — 25–25.
- `Network` — dòng 27–47.
  - `Network.__init__` — 28–37.
  - `Network.load` — 39–41.
  - `Network.nearby` — 42–47.
- `Graph` — dòng 49–91.
  - `Graph.__init__` — 50–65.
  - `Graph.walk_time` — 67–67.
  - `Graph.fare_for` — 68–71.
  - `Graph.successors` — 72–91.
- `ScheduleGraph` — dòng 94–115.
  - `ScheduleGraph.__init__` — 96–105.
  - `ScheduleGraph.successors_at` — 106–115.

### `src/search.py` – Bốn thuật toán tìm kiếm và chi phí; code AI quan trọng nhất

- `edge_cost` — dòng 11–22.
- `search` — dòng 24–86.

### `src/route.py` – Kiểm tra đầu vào, gọi thuật toán, gộp chặng, tính ETA/giá

- `_point` — dòng 7–11.
- `find_route` — dòng 13–57.

### `src/smart_routing.py` – Tìm tối đa 10 phương án, xếp hạng, mẫu ùn tắc và chạy lại

- `signature` — dòng 10–11.
- `rank_key` — dòng 13–23.
- `alternatives` — dòng 25–51.
- `_near_line` — dòng 53–61.
- `factor_for` — dòng 63–77.
- `scheduled_path_minutes` — dòng 79–93.
- `live_routes` — dòng 95–143.

### `src/vehicle_schedule.py` – Tính lượt khởi hành, thời gian đến và vị trí xe ước lượng

- `local_clock` — dòng 12–16.
- `period_for` — dòng 18–20.
- `Timetable` — dòng 22–47.
  - `Timetable.__init__` — 26–39.
  - `Timetable.next_arrivals` — 40–42.
  - `Timetable.active` — 43–47.
- `interpolate` — dòng 49–57.
- `estimate_pattern` — dòng 59–67.
- `sample_pattern` — dòng 69–85.

### `src/providers.py` – TomTom Search, Flow, Incidents, Reverse; cache/hạn mức

- `key_from_env` — dòng 11–19.
- `ProviderError` — dòng 21–21.
- `TomTom` — dòng 23–90.
  - `TomTom.__init__` — 24–27.
  - `TomTom._http` — 28–33.
  - `TomTom.request` — 34–47.
  - `TomTom.places` — 48–58.
  - `TomTom.flow` — 59–63.
  - `TomTom.incidents` — 65–78.
  - `TomTom.reverse` — 80–90.

### `src/journey_live.py` – Tính lại ETA và hành trình nối tiếp theo tiến độ

- `validate_leg` — dòng 15–19.
- `edges_for` — dòng 22–28.
- `pick_edges` — dòng 31–35.
- `refresh_journey` — dòng 38–99.

### `src/location_search.py` – Chuẩn hóa tiếng Việt và xếp hạng gợi ý

- `normalize` — dòng 7–9.
- `expand` — dòng 10–12.
- `LocationIndex` — dòng 14–48.
  - `LocationIndex.__init__` — 15–19.
  - `LocationIndex.search` — 20–48.

### `src/geometry.py` – Giải mã shape, ghép và cắt hình dạng tuyến

- `decode_polyline` — dòng 7–23.
- `align_shape` — dòng 25–36.
- `leg_geometry` — dòng 38–47.
- `length_m` — dòng 49–49.

### `src/followed_traffic.py` – Sự cố gần tuyến yêu thích

- `xy` — dòng 8–9.
- `samples` — dòng 11–20.
- `route_advisories` — dòng 22–50.

### `src/transit_update.py` – Kiểm tra release, tải staging, validate, apply/rollback

- `fetch` — dòng 16–20.
- `latest_release` — dòng 22–30.
- `checked_assets` — dòng 32–40.
- `diff` — dòng 42–51.
- `validate_candidate` — dòng 53–61.
- `atomic_copy` — dòng 63–64.
- `active_raw` — dòng 66–73.
- `update` — dòng 75–90.
- `rollback` — dòng 92–93.
- `main` — dòng 95–99.

### `src/experiments.py` – 140 truy vấn benchmark

- `main` — dòng 10–25.

### `src/gtfs_prepare.py` – Cách ly chuyến lỗi, thời gian lịch sử

- `seconds` — dòng 18–22.
- `read_feed` — dòng 25–38.
- `prepare` — dòng 41–131.
- `main` — dòng 134–154.

### `src/timbus_extract.py` – Trích PDF Timbus

- `extract` — dòng 17–57.
- `main` — dòng 60–69.

### `src/data_prep.py` – Audit dữ liệu gốc

- `gtfs_seconds` — dòng 17–22.
- `audit_gtfs` — dòng 24–69.
- `json_shape` — dòng 71–74.
- `audit_all` — dòng 76–98.
- `main` — dòng 100–108.

### `src/download_data.py` – Tải dữ liệu nguồn có kiểm tra

- `validate` — dòng 21–32.
- `main` — dòng 34–55.

### `src/toidi_profile.py` – Khảo sát cấu trúc JSON

- `schema` — dòng 10–18.
- `profile` — dòng 21–42.
- `main` — dòng 45–52.

### `src/traffic_diagnostics.py` – Kiểm tra 4 dịch vụ TomTom

- `normalize_incidents` — dòng 9–28.
- `check_provider` — dòng 30–48.
- `main` — dòng 50–57.

## Giao diện và API
- `app/server.py`: `make_handler` cung cấp GET metadata, tìm trạm/địa điểm, tuyến/xe, sự cố và cấu hình; POST `/api/route`, `/api/reverse`, `/api/journey-refresh`; `main` chạy server loopback.
- `app/index.html`: `setPoint`, `invalidate`, `point`, `run`, `show`, `draw` xử lý điểm đi/đến, gọi API, hiển thị danh sách và bản đồ.
- `app/app-v2.js`: `startJourney`, `enableTracking`, `processFix`, `endJourney`, `loadLines`, `showLine` cho hành trình và tra cứu tuyến.
- `app/location-core.js` (`acquire`, `valid`), `location-v283.js` (`applyLocation`, `reverseOrigin`, `cancelLocate`): GPS, timeout, ghim kéo, xác nhận và chuyển địa chỉ.
- `app/journey-core.js` / `journey-live.js`: lọc GPS, tiến độ, cảnh báo, cập nhật ETA và gợi ý đường nối tiếp.
- `app/vehicle-v27.js` / `vehicle-alert-core.js`: xe theo lịch và nhắc xe dự kiến đến.
- `app/preferences-v283.js` / `followed-traffic.js`: lưu địa điểm, tìm kết hợp, theo dõi sự cố.
- `app/traffic-v281.js`: lớp sự cố và mẫu tốc độ.
- `app/responsive.css`, `pwa.js`, `manifest.webmanifest`, `notification-sw.js`, icons: mobile layout, cài PWA, thông báo foreground và offline fallback.

## Điểm trọng tâm khi bảo vệ
1. Giải thích trạng thái ngoài xe/trên xe, vì sao cần biết vị trí lên metro và đã từng lên xe.
2. `search.py`: BFS FIFO, DFS LIFO, UCS heap + best/closed, IDS depth-limited lặp. Đích kiểm tra khi pop trong UCS.
3. `edge_cost`: tuple ưu tiên từ trái sang phải, không cho vé thiếu thành miễn phí.
4. `ScheduleGraph.successors_at` tính chờ theo thời điểm tới trạm; `live_routes` chỉ thay đổi mẫu cạnh phù hợp trên bản sao.
5. Dữ liệu từ API hỗ trợ chi phí, không thay thuật toán tự viết. Không gọi TomTom Routing.
6. Thực nghiệm có giới hạn; benchmark không đo thời gian thực địa; không khẳng định mô hình vị trí xe là GPS thật.
