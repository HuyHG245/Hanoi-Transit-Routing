from pathlib import Path
from src.graph import Network
from src.route import find_route
from src.tram_dung import DanhMucTram
from src.cau_hinh_demo import doc_khoa_tomtom,nap_khoa_demo
from test_routing import tiny
import json,os
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import urlopen
from app.server import make_handler

def test_demo_key_config(tmp_path,monkeypatch):
    monkeypatch.setenv('TOMTOM_API_KEY','')
    (tmp_path/'.env').write_text('TOMTOM_API_KEY=short-demo-test\nOTHER=private')
    assert doc_khoa_tomtom(tmp_path)=='short-demo-test'
    f=tmp_path/'demo_tomtom_key.txt';f.write_text('short-demo-test')
    nap_khoa_demo(f);assert os.environ['TOMTOM_API_KEY']=='short-demo-test'
    monkeypatch.setenv('TOMTOM_API_KEY','override');nap_khoa_demo(f)
    assert os.environ['TOMTOM_API_KEY']=='override'

def test_stop_routes_index_and_endpoints():
    n=tiny();catalog=DanhMucTram(n);i=n.patterns[0]['stops'][-1]
    result=catalog.cac_tuyen_qua_tram(n.stops[i]['id'])
    assert result['stop']['id']==n.stops[i]['id'] and not result['observed']
    assert any(r['terminal_only'] for r in result['routes'])
    assert all(not r['arrivals_min'] for r in result['routes'] if r['terminal_only'])
    s=ThreadingHTTPServer(('127.0.0.1',0),make_handler(n));t=Thread(target=s.serve_forever,daemon=True);t.start()
    try:
        from urllib.parse import urlencode
        with urlopen(f'http://127.0.0.1:{s.server_port}/api/stop-routes?'+urlencode({'id':n.stops[i]['id']}),timeout=5) as resp:assert json.load(resp)['routes']
    finally:s.shutdown();s.server_close();t.join()

def test_metro_all_terminal_pairs():
    import pytest
    path=Path(__file__).resolve().parents[1]/'data/processed/network.json'
    if not path.exists():pytest.skip('network absent')
    n=Network.load(path);patterns=[p for p in n.patterns if n.routes[p['route']]['mode']=='metro']
    assert len(patterns)==4
    for p in patterns:
        a,b=p['stops'][0],p['stops'][-1];r=find_route(n.coords[a],n.coords[b],network=n,mode='metro',day=0,period='MD',hour=12,schedule_aware=True)
        assert r['found'] and r['num_transfers']==0 and any(s['mode']=='metro' for s in r['segments'])
