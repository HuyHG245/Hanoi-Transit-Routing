# V3.4 — Desktop Startup & Route Traffic

- `desktop_launcher.py`: keep the pywebview Window reference in `_window` rather than public `window`. Recursive JS API discovery must see only `windows_location` and `open_location_settings`. The local-page validation and native-location lock remain intact.
- `app/traffic-v281.js`: render only slow matched TomTom flow samples whose pattern/edge belong to a bus leg of the currently drawn itinerary. No viewport Incident Details requests from the planner. Clearing, changing input, changing alternatives or drawing a line clears old samples. Saved offline routes never render stale traffic. Followed-line advisories still exist separately.
- `app/index.html`: traffic controls apply to the selected route; disabled before an applicable route is drawn.
- `app/notification-sw.js`: increment app-shell cache version.

## Install
Close the old Windows test app; extract the cumulative Update ZIP into the parent of the existing Hanoi-Transit-Routing directory and overwrite matching files. Keep `.env`, `.venv`, `.venv-build` and Android project/build environment. Run `test_windows_location.bat` (port 8766), not the old executable. For mobile, restart the shared backend and reopen the app. No native Android changes.

## Verification
100 Python tests passed; 70 JavaScript assertions/scenarios passed (including 8 selected-route traffic scenarios); local UCS smoke test passed on the 165-route / 5038-stop dataset. API traffic is not live-tested here. Native WebView2 startup and GPS require actual Windows verification. Traffic coverage is sampled, not continuous; an uncolored road is not proof of free flow. No key in the update ZIP.
