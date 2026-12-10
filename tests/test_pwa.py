"""PWA static resources and server routing, no external APIs required."""
from pathlib import Path
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import urlopen
import json, struct
from app.server import make_handler
from test_routing import tiny

ROOT=Path(__file__).resolve().parents[1]/'app'

def test_manifest_icons():
    m=json.loads((ROOT/'manifest.webmanifest').read_text(encoding="utf-8"))
    assert m['display']=='standalone' and m['start_url']=='/' and m['scope']=='/'
    for icon in m['icons']:
        data=(ROOT/icon['src'].lstrip('/')).read_bytes()
        assert data[:8]==b'\x89PNG\r\n\x1a\n'
        w,h=struct.unpack('>II',data[16:24]);assert icon['sizes']==f'{w}x{h}'
    assert {i['sizes'] for i in m['icons']}=={'192x192','512x512'}

def test_mobile_entry_points():
    html=(ROOT/'index.html').read_text(encoding="utf-8");css=(ROOT/'responsive.css').read_text(encoding="utf-8")
    assert 'viewport-fit=cover' in html and 'href="/manifest.webmanifest"' in html
    for name in ('planner','mapPanel','results','tracking'):
        assert f'data-jump="{name}"' in html
    assert '@media(max-width:800px)' in css and 'safe-area-inset-bottom' in css
    assert '/pwa.js' in html

def test_http_pwa_resources():
    # HTTP integration test uses the same production handler on loopback.
    server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(tiny()))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        url=f'http://127.0.0.1:{server.server_port}'
        for name,mime in [('/','text/html'),('/manifest.webmanifest','application/manifest+json'),('/responsive.css','text/css'),('/pwa.js','text/javascript'),('/icon-192.png','image/png'),('/icon-512.png','image/png'),('/notification-sw.js','text/javascript')]:
            with urlopen(url+name,timeout=5) as r:
                assert r.status==200 and r.headers.get_content_type()==mime and r.read()
    finally:
        server.shutdown();server.server_close();thread.join(timeout=5)
