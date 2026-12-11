"""Windows distributable entry point; supports a temporary embedded demo credential."""
import argparse
import json
import os
from pathlib import Path
import sys
import threading
from urllib.request import urlopen, Request
from urllib.parse import urlsplit
import traceback
from contextlib import redirect_stdout, redirect_stderr
from http.server import ThreadingHTTPServer
from app.server import make_handler
from src.graph import Network
from src.windows_location import windows_location
from src.cau_hinh_demo import nap_khoa_demo


def install_dir():
    return Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent


def load_local_key(root):
    # Environment has priority. Read only the one expected configuration item.
    if os.environ.get('TOMTOM_API_KEY', '').strip():
        return
    path = root / '.env'
    if path.is_file():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            name, sep, value = line.partition('=')
            if sep and name.strip() == 'TOMTOM_API_KEY':
                os.environ['TOMTOM_API_KEY'] = value.strip().strip('"\'')
                return


def smoke_test(network):
    """No TomTom/network calls; verify the packed UI assets and a local API route."""
    server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(network))
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        base = f'http://127.0.0.1:{server.server_port}'
        for path in ('/', '/manifest.webmanifest', '/responsive.css', '/pwa.js', '/icon-192.png', '/icon-512.png', '/notification-sw.js', '/location-v283.js', '/journey-live.js', '/map-first.js', '/map-first.css'):
            with urlopen(base + path, timeout=15) as response:
                if response.status != 200 or not response.read():
                    raise RuntimeError(f'Missing bundled asset: {path}')
        with urlopen(base + '/api/meta', timeout=15) as response:
            meta = json.load(response)
        if not meta['stops'] or not meta['routes']:
            raise RuntimeError('Empty network')
        # Known public metro endpoints for the supplied Hanoi dataset.
        req = {'origin': [21.028157, 105.827221], 'destination': [20.949796, 105.748407],
               'algorithm': 'ucs', 'criterion': 'time', 'period': 'MD', 'day': 0, 'mode': 'metro'}
        with urlopen(Request(base + '/api/route', data=json.dumps(req).encode(), headers={'Content-Type': 'application/json'}), timeout=30) as response:
            result = json.load(response)
        if not result['results'][0]['found']:
            raise RuntimeError('Hanoi metro smoke route not found')
        print(f"SELF-TEST OK: {meta['stops']} stops, {meta['routes']} routes; PWA assets and UCS API passed.", flush=True)
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=5)


def show_window(url, storage):
    """Run the embedded Edge WebView2 GUI on the main thread."""
    import webview
    storage.mkdir(parents=True, exist_ok=True)
    class DesktopLocation:
        # pywebview recursively inspects public js_api attributes at page load.
        # Never expose the Window object itself (it contains a reference to this API).
        _window = None
        _lock = threading.Lock()
        def _local(self):
            current = self._window.get_current_url() if self._window is not None else None
            if not isinstance(current, str):
                return False
            actual, expected = urlsplit(current), urlsplit(url)
            return (actual.scheme, actual.netloc, actual.path.rstrip('/')) == (expected.scheme, expected.netloc, expected.path.rstrip('/'))
        def windows_location(self):
            # Only the application's local page may invoke this narrow bridge.
            if not self._local():
                return {'ok':False,'message':'Chỉ hỗ trợ từ trang ứng dụng cục bộ.'}
            if not self._lock.acquire(blocking=False):
                return {'ok':False,'code':'busy','message':'Yêu cầu Windows trước vẫn đang xử lý. Thử lại sau vài giây.'}
            try:
                return windows_location()
            finally:
                self._lock.release()
        def open_location_settings(self):
            if not self._local() or sys.platform != 'win32':
                return False
            try:
                os.startfile('ms-settings:privacy-location')
                return True
            except OSError:
                return False
    bridge = DesktopLocation()
    bridge._window = webview.create_window('Hanoi Transit Routing', url, width=1280,
                          height=800, min_size=(420, 540), js_api=bridge)
    webview.start(gui='edgechromium', private_mode=False,
                  storage_path=str(storage), debug=False)


def main():
    parser = argparse.ArgumentParser(description='Hanoi Transit Routing desktop launcher')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--require-demo-key', action='store_true', help='Verify embedded demo credential without using it.')
    parser.add_argument('--network', type=Path, help='Optional local network.json override')
    args = parser.parse_args()
    root = install_dir()
    # A user may replace the data without rebuilding the executable.
    external = root / 'data' / 'processed' / 'network.json'
    bundled = Path(__file__).resolve().parent / 'data' / 'processed' / 'network.json'
    path = args.network or (external if external.is_file() else bundled)
    if not path.is_file():
        parser.exit(2, 'Missing data/processed/network.json. Use the Full Demo or build the network from authorized source files.\n')
    network = Network.load(path)
    if args.self_test:
        if args.require_demo_key and not (Path(__file__).resolve().parent / "demo_tomtom_key.txt").read_text(encoding="utf-8").strip():
            raise RuntimeError("Missing embedded demo credential")
        smoke_test(network)
        return
    load_local_key(root)
    nap_khoa_demo(Path(__file__).resolve().parent / "demo_tomtom_key.txt")
    try:
        server = ThreadingHTTPServer(('127.0.0.1', args.port), make_handler(network))
    except OSError:
        parser.exit(2, 'Cannot start server. Close the previous instance or use --port 8766.\n')
    url = f'http://127.0.0.1:{server.server_port}'
    print('Hanoi Transit Routing:', url, flush=True)
    if args.no_browser:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        storage = Path(os.environ.get('LOCALAPPDATA', str(root))) / 'HanoiTransitRouting' / 'webview'
        show_window(url, storage)
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=5)


def entrypoint():
    # Windowed PyInstaller processes may have no stdout or stderr.
    if sys.platform != 'win32' or not getattr(sys, 'frozen', False):
        return main()
    import ctypes
    logdir = Path(os.environ.get('LOCALAPPDATA', str(install_dir()))) / 'HanoiTransitRouting'
    try:
        logdir.mkdir(parents=True, exist_ok=True)
        with (logdir / 'desktop.log').open('a', encoding='utf-8', buffering=1) as stream:
            with redirect_stdout(stream), redirect_stderr(stream):
                try:
                    main()
                except BaseException:
                    traceback.print_exc()
                    raise
    except BaseException as exc:
        if not isinstance(exc, SystemExit) or exc.code not in (0, None):
            if '--self-test' not in sys.argv:
                ctypes.windll.user32.MessageBoxW(None,
                    f'Cannot start Hanoi Transit Routing. Check WebView2 Runtime, data and port 8765. Log: {logdir / "desktop.log"}',
                    'Hanoi Transit Routing', 0x10)
        raise


if __name__ == '__main__':
    entrypoint()
