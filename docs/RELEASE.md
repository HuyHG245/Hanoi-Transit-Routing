# Windows desktop GUI update

The new build uses pywebview / Edge WebView2 and PyInstaller --windowed. Run build_windows.bat, then extract the new Windows-x64 ZIP and open the EXE (not run_app.bat). WebView2 Evergreen Runtime must be installed. The packaged self-test checks local HTTP/API, not actual GUI rendering. Close the window to stop the backend. The browser/PWA path remains available via run_app.bat.

# Build and release (Windows + mobile PWA)

## 1. Local Windows x64 build
Use Python 3.12 x64. From the Full Demo project root, double-click `build_windows.bat`. It creates a separate `.venv-build`, installs PyInstaller, pywebview and dependencies, runs regression tests, freezes the desktop launcher and checks the resulting EXE by invoking `--self-test`. It does not alter `.venv` or the system PATH. The script packages the EXE and an empty configuration template into `release/Hanoi-Transit-Routing-Windows-x64.zip` plus a SHA-256 file. The EXE includes the network and frontend; it opens the web UI on a local loopback backend. No Python install is required on the target Windows machine. This is a portable GUI application with an embedded WebView2 frontend, not a fully native-control GUI or MSI installer. The build is unsigned.

For a public release without transit data, run `build_windows.bat --no-bundle-network` from CMD with the local network present for verification. The generated `Hanoi-Transit-Routing-Windows-x64-NoData.zip` does not contain the network; users must place their authorized `network.json` at `data/processed/network.json` beside the EXE. The full demo build still works as before.

## 2. Mobile
Use the same responsive PWA via a running HTTPS backend. See `DEPLOYMENT.md`. For testing, on the PC running the EXE, run `tailscale serve --bg 8765` and open the returned HTTPS URL on the phone in the same authorized tailnet. Install from Chrome/Safari. For a public release usable without the developer PC, deploy the backend on a properly secured server (authentication, HTTPS, API quota controls). GitHub Pages and GitHub Releases alone cannot execute Python backend code. No APK/iOS native binary is included; foreground GPS limitations remain.

## 3. Source repository
Keep the source tree, tests, docs, notebooks and build scripts in Git. Never commit `.env`, `.venv`, `.venv-build`, `build`, `dist`, `release` or cached data. Use a clean Git checkout and review `git status` / `git diff --cached` before commit. Do not force push. `.gitignore` does not remove data or keys previously committed.

## 4. GitHub Releases
After building and testing on Windows, go to https://github.com/HuyHG245/Hanoi-Transit-Routing/releases/new . Choose a new tag (e.g. `v2.8.3-pwa-desktop`), target `main`, describe features and limitations, save as draft. Attach the portable Windows ZIP and its SHA-256 file **only if redistribution of the bundled transit dataset is permitted**. The Full Demo source/data/report archive is for local teaching and should only be attached publicly after confirming all data redistribution rights. World Bank, toidi-data, Timbus and OSM attribution and license requirements must be checked; the existing docs do not establish permission for all datasets. If not authorized, publish source-only and have users acquire the datasets and build the network locally. Publish after reviewing attachments. Release assets are not Git commits.

## 5. Verification status
The launcher and its local HTTP smoke test can run with source Python. The EXE build and packaged EXE smoke test must be executed on Windows x64 (PyInstaller is not a cross-compiler). No Windows binary is claimed until the build actually completes. Mobile must be tested on a real device and a working HTTPS backend.

## Personal configured build
If a local `.env` contains TOMTOM_API_KEY, build_windows.bat copies only that setting beside the executable in `dist/desktop/` and creates an additional `*-Personal.zip` with the key. Use that ZIP privately. The standard Windows-x64 ZIP and GitHub source package remain key-free; never upload the Personal ZIP to Releases.
