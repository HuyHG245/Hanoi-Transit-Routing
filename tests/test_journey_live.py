from datetime import datetime
import pytest
from test_routing import tiny
from src.journey_live import refresh_journey,pick_edges
from src.providers import TomTom
from src.vehicle_schedule import VN

NOW=datetime(2026,12,10,12,0,tzinfo=VN)
def request(n,**kw):
    return {'leg':{'pattern':1,'start_index':0,'end_index':2},'progress':0,'fraction':.5,'remaining':[],'destination':n.coords[3],**kw}
def test_eta_fraction_and_no_key():
    n=tiny();r=refresh_journey(n,TomTom(''),request(n,live=True),NOW)
    assert r['remaining_seconds']==300 and r['traffic']['status']=='baseline' and r['edge_seconds']==[200,200]
    assert n.patterns[1]['times']['MD']==[200,200]
def test_arrived_and_invalid_progress():
    n=tiny();p=TomTom('')
    assert refresh_journey(n,p,request(n,progress=2,fraction=0),NOW)['remaining_seconds']==0
    with pytest.raises(ValueError):refresh_journey(n,p,request(n,progress=3),NOW)
    with pytest.raises(ValueError):refresh_journey(n,p,request(n,fraction=float('nan')),NOW)
def test_budget_unique():
    assert len(pick_edges([(1,i) for i in range(20)],6))==6
    assert pick_edges([(1,0)]*9,6)==[(1,0)] and pick_edges([(1,0)],0)==[]
def test_live_changes_only_remaining(monkeypatch):
    import src.journey_live as m
    n=tiny();monkeypatch.setattr(m,'leg_geometry',lambda *args: ([(21,105),(21,105.01)],'source_shape'))
    monkeypatch.setattr(m,'factor_for',lambda *args:1.5)
    p=TomTom('fake',lambda *args:{'flowSegmentData':{}})
    r=refresh_journey(n,p,request(n,progress=1,fraction=.5,live=True),NOW)
    assert r['remaining_seconds']==150 and r['edge_seconds']==[200,300] and r['traffic']['matched']==1
    assert n.patterns[1]['times']['MD']==[200,200]
def test_metro_no_traffic():
    n=tiny();p=TomTom('fake',lambda *args:pytest.fail('metro traffic request'))
    r=refresh_journey(n,p,request(n,leg={'pattern':2,'start_index':0,'end_index':2},live=True),NOW)
    assert r['traffic']['sampled']==0

def test_preview_from_alight_and_only_when_beneficial():
    from src.graph import Network
    n=tiny()
    for p,stops,t in zip(n.patterns,([0,1],[1,3],[1,3]),([60],[1200],[60])):
        p['stops']=stops;p['times']={k:list(t) for k in ('AM','MD','PM')}
    n=Network(n.data)
    req=request(n,leg={'pattern':0,'start_index':0,'end_index':1},remaining=[{'pattern':1,'start_index':0,'end_index':1}],preview=True)
    p=refresh_journey(n,TomTom(''),req,NOW)['proposal']
    assert p['recommend'] and p['anchor']['id']=='1' and p['saved_minutes']>=5
    assert p['candidate']['origin']==n.coords[1] and p['candidate']['segments'][1]['pattern']==2
    req['remaining']=[{'pattern':2,'start_index':0,'end_index':1}]
    assert not refresh_journey(n,TomTom(''),req,NOW)['proposal']['recommend']

def test_error_falls_back(monkeypatch):
    import src.journey_live as m
    from src.providers import ProviderError
    n=tiny();monkeypatch.setattr(m,'leg_geometry',lambda *args: ([(21,105),(21,105.01)],'source_shape'))
    def fail(*args):raise ProviderError('TomTom HTTP 429')
    r=refresh_journey(n,TomTom('fake',fail),request(n,live=True),NOW)
    assert r['traffic']['status']=='baseline' and r['traffic']['error']=='TomTom HTTP 429' and r['remaining_seconds']==300
