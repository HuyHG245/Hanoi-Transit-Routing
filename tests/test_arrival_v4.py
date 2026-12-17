from datetime import datetime
from test_routing import tiny
from src.arrival_planning import nearby_arrivals, retime_segments
from src.vehicle_schedule import VN
from src.route import find_route
from src.smart_routing import alternatives,rank_key
from src.providers import TomTom,ProviderError
import pytest

def test_nearby_sorted_direction_and_mode():
    n=tiny();r=nearby_arrivals(n,n.coords[0],700,'metro',datetime(2026,12,10,12,1,tzinfo=VN))
    assert not r['observed'] and r['stops'][0]['distance_m']==0
    lines=r['stops'][0]['lines'];assert len(lines)==1 and lines[0]['code']=='C'
    assert [a['in_seconds'] for a in lines[0]['arrivals']]==[60,180,300]

def test_retime_cost_and_pickup_consistent():
    n=tiny();r=find_route(n.coords[0],n.coords[3],network=n,hour=12,criterion='fare',retime=True)
    assert r['found'] and r['total_fare']==5000 and r['wait_time']==0
    assert r['pickup']['consistent_with_total'] and r['pickup']['arrivals'][0]['wait_after_walk_min']==0
    assert r['wait_model']=='retimed_candidate'
    assert r['total_time']==round(sum(s['ride_s']+s['wait_s']+s['walk_s'] for s in r['segments'])/60,2)

def test_retiming_rejects_impossible_boarding():
    n=tiny();r=find_route(n.coords[0],n.coords[3],network=n,criterion='fare')
    n.patterns[1]['schedule']=[]
    assert retime_segments(r['segments'],n,'MD',0,43200) is None

def test_retimed_candidates_ranked():
    n=tiny();rs=alternatives(n.coords[0],n.coords[3],dict(network=n,hour=12,retime=True),'combined')
    assert rs[0]['found'] and [rank_key(r,'combined') for r in rs]==sorted(rank_key(r,'combined') for r in rs)

def test_walking_mock_only():
    a,b=(21,105.8),(21.001,105.8)
    def fake(path,params):
        assert 'calculateRoute' in path and params['travelMode']=='pedestrian'
        return {'routes':[{'summary':{'lengthInMeters':150,'travelTimeInSeconds':120},'legs':[{'points':[{'latitude':p[0],'longitude':p[1]} for p in (a,b)]}]}]}
    p=TomTom(key='test',transport=fake)
    assert p.walking(a,b)['seconds']==120
    with pytest.raises(ValueError):p.walking(a,(0,0))
    with pytest.raises(ProviderError):TomTom(key='test',transport=lambda *_:{}).walking(a,b)

def test_nearby_http(monkeypatch):
    import json
    from threading import Thread
    from http.server import ThreadingHTTPServer
    from urllib.request import Request,urlopen
    from app.server import make_handler
    n=tiny();server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(n));thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        root=f'http://127.0.0.1:{server.server_port}'
        req=Request(root+'/api/nearby',data=json.dumps({'point':n.coords[0],'mode':'metro'}).encode(),headers={'Content-Type':'application/json'})
        with urlopen(req,timeout=5) as res:assert json.load(res)['stops'][0]['lines'][0]['code']=='C'
        with urlopen(root+'/nearby-v4.js',timeout=5) as res:assert b'walkingPreview' in res.read()
    finally:server.shutdown();server.server_close();thread.join(timeout=5)


def test_nearby_radius_matches_route_radius_limits():
    n=tiny()
    assert nearby_arrivals(n,n.coords[0],50,'all')['stops']
    assert nearby_arrivals(n,n.coords[0],2000,'all')['stops']
    for radius in (49,2001):
        with pytest.raises(ValueError):
            nearby_arrivals(n,n.coords[0],radius,'all')
