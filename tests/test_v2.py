from test_routing import tiny
from src.location_search import LocationIndex,normalize
from src.geometry import decode_polyline,leg_geometry
from src.providers import TomTom,ProviderError
from src.smart_routing import alternatives,signature,factor_for,live_routes
from src.route import find_route
from src.graph import Network
import pytest

def test_normalize():
    assert normalize('ĐH Mỏ–Địa chất')=='dh mo dia chat'

def test_search_no_wrong_numeric_code():
    n=tiny();n.stops[0]['name']='Đại học Mỏ địa chất';n.stops[1]['name']='CT1B';n.stops[2]['name']='ĐH Mỏ'
    ix=LocationIndex(n)
    assert ix.search('dh mo')[0]['name']=='ĐH Mỏ'
    assert ix.search('CT1A')==[]
    assert ix.search('dai hoc mo dia chatt')[0]['name']=='Đại học Mỏ địa chất'

def test_decode():
    assert decode_polyline('_p~iF~ps|U_ulLnnqC_mqNvxq`@')==((38.5,-120.2),(40.7,-120.95),(43.252,-126.453))
    with pytest.raises(ValueError):decode_polyline('_')

def test_geometry_fallback_and_segment_indices():
    n=tiny();r=find_route(n.coords[0],n.coords[3],network=n)
    s=next(s for s in r['segments'] if s['mode']=='bus')
    assert s['start_index']==0 and s['end_index']==1 and s['edge_seconds']==[60]
    assert s['geometry_source']=='stop_lines' and r['distance_km']>0

def test_distinct_alternatives():
    n=tiny();r=alternatives(n.coords[0],n.coords[3],{'network':n})
    assert len(r)>=2 and len({signature(x) for x in r})==len(r)
    assert r[0]['total_time']==2

def test_places_mock_and_cache():
    calls=[]
    def transport(path,params):
        calls.append(path);return {'results':[{'id':'ct1a','position':{'lat':21.04,'lon':105.79},'poi':{'name':'CT1A'},'address':{'freeformAddress':'Hà Nội'}}]}
    p=TomTom('fake',transport);assert p.places('ct1a')[0]['name']=='CT1A';p.places('ct1a');assert len(calls)==1
    with pytest.raises(ProviderError):TomTom('').places('CT1A')

def flow(a,b):
    return {'currentSpeed':10,'freeFlowSpeed':40,'confidence':.9,'coordinates':{'coordinate':[{'latitude':p[0],'longitude':p[1]} for p in (a,b)]}}

def test_traffic_matching_rejects_wrong_road():
    a,b=(21.,105.),(21.,105.01);mid=(21.,105.005)
    assert factor_for(flow(a,b),a,b,mid)==2
    assert factor_for(flow((21.01,105),(21.01,105.01)),a,b,mid) is None
    assert factor_for({**flow(a,b),'confidence':.2},a,b,mid) is None
    assert factor_for({**flow(a,b),'roadClosure':True},a,b,mid) is None

def test_no_key_fallback():
    n=tiny();r,meta=live_routes(n.coords[0],n.coords[3],{'network':n},TomTom(''))
    assert r[0]['found'] and meta['status']=='baseline' and meta['sampled']==0

def test_real_source_geometry_if_built():
    from pathlib import Path
    if not Path('data/processed/network.json').exists():pytest.skip('build data first')
    n=Network.load();r=find_route((21.028157,105.827221),(20.949796,105.748407),network=n,mode='metro')
    assert r['found'] and any(s['geometry_source']=='source_shape' for s in r['segments'])

def test_live_replan_mock_and_metro_not_modified():
    # Two bus routes from A to B, one direct and another via a detour; metro is unaffected.
    n=tiny()
    def enc(coords):
        out=[];prev=[0,0]
        for point in coords:
            for j,x in enumerate(point):
                v=round(x*100000);d=v-prev[j];prev[j]=v;x=~(d<<1) if d<0 else d<<1
                while x>=32:out.append(chr(((x&31)|32)+63));x>>=5
                out.append(chr(x+63))
        return ''.join(out)
    # direct bus A 10 min; B 13 min; metro 20 min.
    n.stops[1]['lat']=21.02;n.stops[2]['lat']=21.01
    for k,p in enumerate(n.patterns):
        times=[[600],[400,400],[600,600]][k]
        p['times']={period:times[:] for period in ('AM','MD','PM')}
        p['shape']=enc([(n.stops[i]['lat'],n.stops[i]['lon']) for i in p['stops']])
    n=Network(n.data)
    class Provider:
        key='mock'
        def flow(self,mid):
            # only direct route at lat=21 is affected
            if abs(mid[0]-21)<.0001:return flow((21,105),(21,105.03))
            return {}
    r,meta=live_routes(n.coords[0],n.coords[3],{'network':n},Provider())
    assert meta['status']=='partial_live' and meta['matched']>=1
    assert r[0]['found'] and signature(r[0])[0][0]==1
    assert meta['recommend_change'] and meta['saved_min']>=5
    assert n.patterns[0]['times']['MD']==[600] # source immutable
