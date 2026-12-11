from pathlib import Path
import json
import pytest
from src.graph import Network
from src.geometry import leg_geometry,length_m
from src.route import find_route

ROOT=Path(__file__).resolve().parents[1]
def test_b64_outbound_source_reference_repaired():
    path=ROOT/'data/processed/network.json'
    if not path.exists():pytest.skip('network not present')
    n=Network.load(path)
    k,p=next((k,p) for k,p in enumerate(n.patterns) if n.routes[p['route']]['code']=='64' and p['dir']==0)
    ids=[n.stops[i]['id'] for i in p['stops']]
    assert 'H2920' not in ids
    j=ids.index('H3124');assert ids[j+1]=='H3002'
    for period in ('AM','MD','PM'):
        assert len(p['times'][period])==len(ids)-1
        assert len(p['time_sources'][period])==len(ids)-1
        assert p['times'][period][j]<1000
    assert p['times']['MD'][j]==416
    g,source=leg_geometry(n,k,0,len(ids)-1)
    assert source=='source_shape' and 40000<length_m(g)<45000
    assert n.routes[p['route']]['fare']==20000
    assert any(n.routes[x['route']]['code']=='06E' and any(n.stops[i]['id']=='H2920' for i in x['stops']) for x in n.patterns)
    r=find_route(n.coords[p['stops'][0]],n.coords[p['stops'][-1]],network=n,period='MD',day=0,hour=8.25,criterion='transfers',retime=True)
    assert r['found'] and r['num_transfers']==0 and r['total_fare']==20000
    assert 140<r['total_time']<190 and 40<r['distance_km']<45

def test_rider_default_and_traffic_overlay_hooks():
    html=(ROOT/'app/index.html').read_text(); js=(ROOT/'app/traffic-v281.js').read_text();css=(ROOT/'app/responsive.css').read_text()
    import re
    assert re.search(r'<input[^>]*id="useTraffic"[^>]*checked[^>]*>',html)
    assert "r.traffic_samples=" in html and 'routeSlowSamples(r)' in js and '/api/incidents' not in js
    assert "body:not(.academic-mode) .technical" in css
    assert "Thử riêng định vị Windows" not in (ROOT/'app/mobile-v3.js').read_text()
