from test_routing import tiny
from src.followed_traffic import route_advisories,samples
import src.followed_traffic as f

def test_proximity_and_no_metro(monkeypatch):
    n=tiny()
    monkeypatch.setattr(f,'leg_geometry',lambda n,k,a,b: ([(21,105.8),(21,105.81)],'source_shape'))
    event={'id':'near','points':[[21,105.805]],'description':'event','category':6,'delay_seconds':30}
    far={**event,'id':'far','points':[[21.08,105.85]]}
    rows=route_advisories(n,['A','C'],[event,far]);assert len(rows)==2
    assert rows[0]['checked'] and [e['id'] for e in rows[0]['events']]==['near']
    assert not rows[1]['checked'] and not rows[1]['events']

def test_fallback_shape_not_used(monkeypatch):
    monkeypatch.setattr(f,'leg_geometry',lambda *a: ([(21,105.8),(21,105.81)],'stop_lines'))
    assert not route_advisories(tiny(),['A'],[])[0]['checked']

def test_densifies_line():
    assert len(samples([(21,105.8),(21,105.81)]))>30
