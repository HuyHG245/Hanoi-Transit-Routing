from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlencode
from urllib.request import urlopen
import json
import pytest
from src.providers import TomTom, ProviderError
from app import server as api
from test_routing import tiny


def fixture_rows():
    return {'results':[{'id':'p1','type':'POI','position':{'lat':21.04,'lon':105.79},'poi':{'name':'Trường thử nghiệm'},'address':{'freeformAddress':'12 Phố A, Hà Nội'}}, {'id':'bad','position':{'lat':0,'lon':0},'poi':{'name':'Outside'}},None,{'position':None}]}


def test_predictive_cache_and_coarse_bias():
    calls=[]
    def transport(path,params):
        calls.append((path,params));return fixture_rows()
    p=TomTom('mock',transport)
    results=p.places('Trường thử', (21.04123,105.79123),automatic=True)
    assert len(results)==1 and results[0]['kind']=='place' and results[0]['place_type']=='POI'
    assert calls[0][1]['typeahead']=='true' and calls[0][1]['lat']==21.04 and calls[0][1]['lon']==105.79
    assert p.places(' Trường  thử ',(21.042,105.792),automatic=True)==results and len(calls)==1
    p.places('Trường thử',automatic=False);assert len(calls)==2 and calls[-1][1]['typeahead']=='false'
    with pytest.raises(ValueError):p.places('ab',automatic=True)


def test_manual_reservation_and_cached_results():
    p=TomTom('mock',lambda *_:fixture_rows())
    p.calls['search']=39
    p.places('Trường thử',automatic=True)
    assert p.calls['search']==40
    assert p.places('Trường thử',automatic=True)
    with pytest.raises(ProviderError,match='tự động'):p.places('Địa điểm khác',automatic=True)
    assert p.places('Địa điểm khác') and p.calls['search']==41
    p.calls['search']=50
    with pytest.raises(ProviderError,match='giới hạn'):p.places('Nhà khác')


def test_unified_api(monkeypatch):
    n=tiny();n.stops[0]['name']='Trường thử nghiệm'
    calls=[]
    def transport(path,params):
        calls.append(path);return fixture_rows()
    p=TomTom('mock',transport)
    monkeypatch.setattr(api,'TomTom',lambda:p)
    server=ThreadingHTTPServer(('127.0.0.1',0),api.make_handler(n));thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    def search(**params):
        with urlopen(f'http://127.0.0.1:{server.server_port}/api/search?'+urlencode(params),timeout=8) as r:return json.load(r)
    try:
        local=search(q='Trường thử',source='local');assert local['stops'] and not local['places'] and not calls
        remote=search(q='Trường thử',source='places',auto=1);assert remote['places'] and not remote['stops'] and len(calls)==1
        both=search(q='Trường thử',auto=1);assert both['stops'] and both['places'] and len(calls)==1
        p.key='';fallback=search(q='Trường thử');assert fallback['stops'] and not fallback['places'] and fallback['warning']
        assert not search(q='ab',source='places',auto=1)['warning']
        with urlopen(f'http://127.0.0.1:{server.server_port}/place-search.js') as r:assert b'HtrSearchCancel' in r.read()
    finally:server.shutdown();server.server_close();thread.join()
