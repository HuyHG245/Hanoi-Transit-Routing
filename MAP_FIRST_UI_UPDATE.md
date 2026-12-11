# V3.4 – Map-first UI & GPS timer fix

- Default passenger view: full-window interactive Leaflet map. Search opens the left-side panel; small screens use a bottom sheet. Click/tap the map and choose origin/destination. Existing academic layout remains at `/?academic=1`.
- Route cards show duration, estimated fare, transit sequence and transfers; details remain expandable. Alternative routes use subdued blue lines and can be selected directly. The current route keeps its traffic overlay; alternative lines do not show unrelated traffic.
- Bus and metro boarding/alighting points use vehicle icons; overlapping identical stop coordinates are deduplicated.
- Fixed browser timer receiver (`Illegal invocation`) in location-core.js. This failure can occur before the Windows bridge is invoked. Browser smoke test with a simulated 55 m WinRT fix now places the origin successfully. Actual WinRT/WebView2 hardware validation is still required on Windows.
- Added a short wait for an initializing bridge and query-safe local-page URL validation. No API key change, native Android change or search-algorithm change.

Run `test_windows_location.bat` to test the source or `build_windows.bat` to package a fresh EXE. Keep `.venv` and `.venv-build`. Restart the shared backend for the Android/iOS web UI update. Existing APK is unchanged. The map still uses the existing Leaflet/OpenStreetMap raster tiles; building names are not individual selectable POIs.
