"""Run the shared Python planner entirely inside Android, on an authenticated loopback."""
import json, secrets, threading, hmac
from pathlib import Path
from http.server import ThreadingHTTPServer
from http.cookies import SimpleCookie
from src.cau_hinh_demo import nap_khoa_demo
from src.graph import Network
from app.server import make_handler

ROOT=Path(__file__).resolve().parent
LOCK=threading.Lock()
server=None
session=None

def start():
    global server,session
    with LOCK:
        if server is not None:return json.dumps(session)
        nap_khoa_demo(ROOT/'demo_tomtom_key.txt')
        base=make_handler(Network.load(ROOT/'data/processed/network.json'))
        token=secrets.token_urlsafe(32)
        origin='http://127.0.0.1:17654'
        class PrivateHandler(base):
            def authorized(self):
                if self.headers.get('Host')!='127.0.0.1:17654':return False
                if self.headers.get('Origin') not in (None,origin):return False
                if self.headers.get('Sec-Fetch-Site')=='cross-site':return False
                if hmac.compare_digest(self.headers.get('X-HTR-Session',''),token) and self.path=='/':return True
                try:
                    c=SimpleCookie();c.load(self.headers.get('Cookie',''))
                    return 'htr_session' in c and hmac.compare_digest(c['htr_session'].value,token)
                except Exception:return False
            def end_headers(self):
                if self.path=='/' and hmac.compare_digest(self.headers.get('X-HTR-Session',''),token):
                    self.send_header('Set-Cookie',f'htr_session={token}; Path=/; HttpOnly; SameSite=Strict')
                super().end_headers()
            def do_GET(self):
                if not self.authorized():return self.send_error(403)
                return super().do_GET()
            def do_POST(self):
                if not self.authorized():return self.send_error(403)
                return super().do_POST()
        server=ThreadingHTTPServer(('127.0.0.1',17654),PrivateHandler)
        session={'origin':origin,'token':token}
        threading.Thread(target=server.serve_forever,daemon=True,name='htr-local-server').start()
        return json.dumps(session)
