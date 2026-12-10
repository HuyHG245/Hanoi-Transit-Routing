from datetime import datetime, timezone
from copy import deepcopy
from pathlib import Path
import pytest
from src.vehicle_schedule import Timetable,local_clock,period_for,estimate_pattern,interpolate,sample_pattern
from src.graph import Network
from src.route import find_route
from src.providers import TomTom

def pattern(stops,t,start=0,end=3600,headway=600,days='1111111'):
    return {'route':0,'dir':0,'headsign':'end','stops':stops,'times':{p:t[:] for p in ('AM','MD','PM')},'schedule':[dict(days=days,start=start,end=end,headway=headway)]}

def network(patterns,walks=()):
    stops=[dict(id=str(i),name=str(i),lat=21.,lon=105.+.01*i) for i in range(4)]
    routes=[dict(id='A',code='A',name='A',mode='bus',fare=10000,fare_levels=None)]
    return Network(dict(schema=1,stops=stops,routes=routes,patterns=patterns,walks=list(walks),updated='test'))

def test_local_timezone_and_period():
    assert local_clock(datetime(2026,12,9,18,5,tzinfo=timezone.utc))==(3,3900)
    assert period_for(36000)=='MD' and period_for(54000)=='PM'

def test_phase_and_stop_offset():
    t=Timetable(pattern([0,1,2],[100,200]),'MD',0)
    assert t.next_arrivals(1,650,2)==[(600,700),(1200,1300)]
    assert list(t.active(650))==[(600,0,.5)]
    assert t.next_arrivals(1,700,1)==[(600,700)]

def test_overlapping_windows_deduplication():
    p=pattern([0,1],[100]);p['schedule']*=2
    t=Timetable(p,'MD',0);assert len(t.departures)==len(set(t.departures))

def test_overnight_service_day():
    p=pattern([0,1],[900],85800,85800,600,'1000000')
    t=Timetable(p,'MD',1)
    assert t.next_arrivals(1,0,1)==[(-600,300)]
    assert list(t.active(0))==[(-600,0,pytest.approx(2/3))]

def test_next_day_and_service_end():
    p=pattern([0,1],[60],3600,3600,600,'0100000')
    t=Timetable(p,'MD',0)
    assert t.next_arrivals(0,23*3600,1)==[(90000,90000)]
    assert not t.next_arrivals(0,0,1,horizon=3600)

def test_interpolation_and_label():
    n=network([pattern([0,1],[100])]);v=estimate_pattern(n,0,0,0,50,'MD')
    assert v['observed'] is False and v['source']=='schedule_model'
    assert v['vehicles'][0]['lon']==pytest.approx(105.005)
    assert v['arrivals'][0]['wait_seconds']==550
    assert estimate_pattern(n,0,1,0,50,'MD')['can_board'] is False
    assert interpolate([(21,105),(21,105)],.5)==(21,105)

def test_schedule_ucs_transfer_at_actual_time():
    n=network([pattern([0,1],[100],0,3600,600),pattern([1,3],[200],180,3600,600)])
    r=find_route(n.coords[0],n.coords[3],network=n,hour=0,schedule_aware=True)
    assert r['found'] and r['wait_time']==pytest.approx(80/60,abs=.01)
    assert r['total_time']==pytest.approx(380/60,abs=.01) and r['num_transfers']==1
    assert r['wait_model']=='frequency_schedule'

def test_schedule_ucs_misses_connection_and_chooses_other_route():
    n=network([pattern([0,1],[100],0,3600,600),pattern([1,3],[50],90,3600,600),pattern([0,3],[400],0,3600,600)])
    r=find_route(n.coords[0],n.coords[3],network=n,hour=0,schedule_aware=True)
    assert r['found'] and r['num_transfers']==0 and r['total_time']==pytest.approx(400/60,abs=.01)
    with pytest.raises(ValueError):find_route(n.coords[0],n.coords[3],network=n,schedule_aware=True,criterion='fare')

def test_schedule_horizon_and_no_key():
    n=network([pattern([0,3],[100],36000,36000)])
    assert not find_route(n.coords[0],n.coords[3],network=n,hour=0,schedule_aware=True)['found']
    before=deepcopy(n.data);d,meta=sample_pattern(n,0,'MD',TomTom(key=''))
    assert d==[100] and meta['status']=='baseline' and n.data==before

def test_traffic_mock_only_matching_segments(monkeypatch):
    import src.smart_routing as sr
    import src.vehicle_schedule as vs
    n=network([pattern([0,1,2],[100,200])]);before=deepcopy(n.data)
    monkeypatch.setattr(vs,'leg_geometry',lambda n,k,i,j:([n.coords[i],n.coords[j]],'source_shape'))
    monkeypatch.setattr(sr,'factor_for',lambda *args:1.5)
    provider=TomTom(key='fake',transport=lambda *args:{'flowSegmentData':{}})
    durations,meta=sample_pattern(n,0,'MD',provider,budget=1)
    assert meta['matched']==1 and meta['status']=='partial_live' and durations==[100,300]
    assert n.data==before
    n.routes[0]['mode']='metro';assert sample_pattern(n,0,'MD',provider)[1]['sampled']==0

def test_all_real_patterns():
    if not Path('data/processed/network.json').exists():pytest.skip('Build data first')
    n=Network.load()
    for p in n.patterns:
        t=Timetable(p,'MD',0);assert len(t.departures)>0
    r=find_route(n.coords[0],n.coords[11],network=n,mode='metro',period='AM',hour=8,schedule_aware=True)
    assert r['found'] and r['total_time']==pytest.approx(21.72,abs=.01)

def test_schedule_live_replay_and_reroute(monkeypatch):
    import src.smart_routing as sr
    n=network([pattern([0,3],[100]),pattern([0,1,3],[70,70])]);before=deepcopy(n.data)
    kwargs=dict(network=n,period='MD',hour=0,day=0,schedule_aware=True)
    base=find_route(n.coords[0],n.coords[3],**kwargs)
    assert sr.scheduled_path_minutes(base,n,kwargs)==pytest.approx(100/60)
    monkeypatch.setattr(sr,'leg_geometry',lambda net,k,i,j:([(21,105+k*.01),(21.001,105+k*.01)],'source_shape'))
    monkeypatch.setattr(sr,'factor_for',lambda flow,a,b,mid:2 if a[1]==105 else 1)
    provider=TomTom(key='fake',transport=lambda *args:{'flowSegmentData':{}})
    results,meta=sr.live_routes(n.coords[0],n.coords[3],kwargs,provider,'time')
    assert results[0]['found'] and sr.signature(results[0])!=sr.signature(base)
    assert results[0]['total_time']==pytest.approx(140/60,abs=.01)
    assert meta['status']=='partial_live' and meta['original_adjusted_min']==pytest.approx(200/60,abs=.01)
    assert n.data==before
