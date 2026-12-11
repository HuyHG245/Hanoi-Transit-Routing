Hanoi Transit Routing - Windows x64 portable executable

Extract all files to a folder. Run Hanoi-Transit-Routing.exe.
No separate Python installation is needed to run the packaged EXE.
The EXE opens its own desktop window using Microsoft Edge WebView2.
Close the window to stop the backend. No Chrome tab or CMD is required.
Install Microsoft Edge WebView2 Evergreen Runtime if missing:
https://developer.microsoft.com/microsoft-edge/webview2/
Logs: %LOCALAPPDATA%\HanoiTransitRouting\desktop.log
GPS and system notifications in the embedded browser require device testing.

Personal packages already containing .env are ready to use; keep .env beside the EXE.
Demo EXE: if built with the embedded temporary key, no .env is required.
The key is recoverable from the executable; revoke it after the demo.
Optional TomTom override: copy .env.example to .env in the same folder as the EXE,
set TOMTOM_API_KEY to your own key, then restart. Never publish .env.
Without a key, routing still uses the bundled transit schedule.
The EXE includes the preprocessed Hanoi network. Data permissions must
be checked before redistributing it. See DATA-SOURCES.md.
The app requires network access for map tiles and live API services.
Unsigned executable: no publisher certificate is supplied.

Mobile: use the included responsive PWA via HTTPS, for example Tailscale
Serve on the PC. Keep the PC backend running. This is not a native APK.
GPS and notifications are foreground-only best effort.

Advanced: --no-browser, --port 8765, --self-test, --network PATH
