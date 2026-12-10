import json,hashlib
import pytest
from src.providers import TomTom,ProviderError
from src.transit_update import latest_release,checked_assets,diff,validate_candidate,atomic_copy,active_raw
from src.graph import Network
from test_routing import tiny

def test_reverse_preserves_coords_and_validates():
    calls=[]
    def mock(path,params):calls.append((path,params));return {'addresses':[{'address':{'freeformAddress':'Test address'}}]}
    p=TomTom('fake',mock);assert p.reverse(21.1,105.8)=='Test address';assert calls[0][0]=='/search/2/reverseGeocode/21.100000,105.800000.json';p.reverse(21.1,105.8);assert len(calls)==2
    with pytest.raises(ValueError):p.reverse(float('nan'),105)
    with pytest.raises(ProviderError):TomTom('').reverse(21,105)

def test_reverse_failure():
    assert TomTom('fake',lambda *a:{'addresses':[]}).reverse(21,105) is None
    with pytest.raises(ProviderError):TomTom('fake',lambda *a:{}).reverse(21,105)

def release(tag):
    base=f'https://github.com/mittohoa/toidi-data/releases/download/{tag}/'
    return {'tag_name':tag,'assets':[{'name':n,'browser_download_url':base+n} for n in ('manifest.json','hanoi-transit.json.gz')]}

def test_latest_release_and_hash():
    tag='data-20261201-0000';row=release(tag);t,assets=latest_release([release('data-20260927-2251'),row,{'tag_name':'other'}]);assert t==tag
    raw=b'example';url=assets['hanoi-transit.json.gz']['browser_download_url'];m={'tag':tag,'cities':{'hanoi':{'files':{'transit':{'path':'hanoi-transit.json.gz','url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}}}}}
    def get(u):return json.dumps(m).encode() if u.endswith('manifest.json') else raw
    assert checked_assets(tag,assets,get)[1]==raw
    m['cities']['hanoi']['files']['transit']['sha256']='bad'
    with pytest.raises(ValueError):checked_assets(tag,assets,get)

def test_diff_and_shrink():
    old=tiny();new=tiny();new.routes[0]['fare']=5000;assert diff(old,new)['fare_changes']==['A']
    new.routes.pop()
    with pytest.raises(ValueError):validate_candidate(old,new)

def test_atomic_and_active_raw(tmp_path):
    a=tmp_path/'a';a.write_text('test',encoding='utf-8');b=tmp_path/'data'/'test';atomic_copy(a,b);assert b.read_text(encoding='utf-8')=='test';assert active_raw(tmp_path)==tmp_path/'data/raw'
