from datetime import datetime, timezone
from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer
from urllib.request import Request,urlopen
import json
from test_routing import tiny
from src.route import find_route
from src.windows_location import validated_fix
import app.server as server_module

ROOT=Path(__file__).resolve().parents[1]

def test_pickup_respects_access_walk_and_exact_schedule():
    n=tiny();a=(21.,105.001);b=n.coords[3]
    r=find_route(a,b,network=n,period='MD',day=0,hour=12,schedule_aware=True)
    p=r['pickup'];assert r['found'] and p['consistent_with_total'] and not p['observed']
    assert p['walk_min']>0 and p['arrivals'][0]['minutes_from_departure']>=p['walk_min']
    assert abs(p['arrivals'][0]['wait_after_walk_min']-r['wait_time'])<.15
    assert len(p['arrivals'])==3

def test_pickup_snapshot_is_explicitly_separate():
    n=tiny();r=find_route(n.coords[0],n.coords[3],network=n,criterion='fare')
    assert r['pickup']['source']=='schedule_model' and not r['pickup']['consistent_with_total']

def test_depart_now_api_all_criteria(monkeypatch):
    monkeypatch.setattr(server_module,'local_clock',lambda: (5, 11*3600+5*60))
    n=tiny();server=ThreadingHTTPServer(('127.0.0.1',0),server_module.make_handler(n));t=Thread(target=server.serve_forever,daemon=True);t.start()
    try:
        base=f'http://127.0.0.1:{server.server_port}'
        for criterion in ('time','fare','transfers','stops','combined'):
            data={'origin':n.coords[0],'destination':n.coords[3],'criterion':criterion,'depart_now':True,'period':'AM','day':0,'schedule_aware':criterion=='time'}
            req=Request(base+'/api/route',data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
            with urlopen(req,timeout=5) as res:r=json.load(res)['results'][0]
            assert r['found'] and r['period']=='MD' and r['departure_seconds']==39900 and r['pickup']['arrivals']
        with urlopen(base+'/mobile-v3.js',timeout=5) as res:assert res.status==200 and b'pickupCard' in res.read()
    finally:server.shutdown();server.server_close();t.join(timeout=5)

def test_windows_fix_validation():
    d={'lat':21.,'lon':105.,'accuracy':25,'timestamp':100000}
    assert validated_fix(d,100000)['ok']
    assert not validated_fix({**d,'accuracy':float('nan')},100000)['ok']
    assert not validated_fix({**d,'lat':95},100000)['ok']
    assert not validated_fix(d,200000)['ok']

def test_now_ui_and_offline_scope():
    html=(ROOT/'app/index.html').read_text(encoding='utf-8');sw=(ROOT/'app/notification-sw.js').read_text(encoding='utf-8')
    assert 'id="period"' not in html and 'id="day"' not in html and 'depart_now:true' in html
    assert 'id="saveTrip"' in html and 'mobile-v3.js' in html
    assert "!SHELL.includes(u.pathname)" in sw and "'/api/" not in sw
