from src.place_relevance import ranked_places,provider_query,catalog_places,relevance

def item(name,lat=21.04,lon=105.79,address='Hà Nội'):
    return {'id':name,'name':name,'lat':lat,'lon':lon,'address':address,'kind':'place','source':'TomTom'}

def test_vju_wrong_names_filtered_and_offline_pin():
    rows=[item('Trung Tâm Ngoại Ngữ Tin Học Nhật Minh'),item('Phòng Chẩn Trị Y Học Cổ Truyền Nhật Tâm')]
    for q in ('đại học việt nhật','dai hoc viet nhat','Vietnam Japan University'):
        result=ranked_places(q,rows)
        assert len(result)==1 and result[0]['id']=='vju-my-dinh'
    assert not catalog_places('đại học việt nhật hòa lạc')
    assert provider_query('Đại học Việt Nhật Hòa Lạc').strip()=='Vietnam Japan University hoa lac'
    assert ranked_places('Đại học Việt Nhật Hòa Lạc',[item('Vietnam Japan University Hoa Lac',21.0,105.5)])[0]['name']=='Vietnam Japan University Hoa Lac'

def test_rank_and_address_and_missing():
    rows=[item('Lotte Center Hanoi'),item('Lotte Mall Tây Hồ'),item('Cửa hàng Tây Hồ')]
    assert [r['name'] for r in ranked_places('lotte mall tay ho',rows)]==['Lotte Mall Tây Hồ']
    assert relevance('54 lieu giai',item('Lotte Center',address='54 Liễu Giai, Hà Nội'))>0
    assert not ranked_places('địa điểm không tồn tại',rows)


def test_api_keeps_verified_place_when_provider_unavailable(monkeypatch):
    from app import server as api
    from src.providers import TomTom
    from test_routing import tiny
    from http.server import ThreadingHTTPServer
    from threading import Thread
    from urllib.parse import urlencode
    from urllib.request import urlopen
    import json
    monkeypatch.setattr(api,'TomTom',lambda:TomTom(''))
    server=ThreadingHTTPServer(('127.0.0.1',0),api.make_handler(tiny()))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        url=f'http://127.0.0.1:{server.server_port}/api/search?'+urlencode({'q':'đại học việt nhật','source':'places','auto':'1'})
        with urlopen(url,timeout=5) as r:result=json.load(r)
        assert result['places'][0]['id']=='vju-my-dinh' and result['warning']
        with urlopen(f'http://127.0.0.1:{server.server_port}/map-select.js',timeout=5) as r:assert b'contextmenu' in r.read()
    finally:server.shutdown();server.server_close();thread.join()


def test_offline_catalogue_search_is_returned_without_provider(monkeypatch):
    from src.providers import TomTom
    from src.place_relevance import catalog_places
    from app import server as api
    from test_routing import tiny
    from http.server import ThreadingHTTPServer
    from threading import Thread
    from urllib.parse import urlencode
    from urllib.request import urlopen
    import json
    calls=[]
    def no_network(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError('TomTom must not be called for local search')
    monkeypatch.setattr(api, 'TomTom', lambda: TomTom('mock', no_network))
    server=ThreadingHTTPServer(('127.0.0.1',0),api.make_handler(tiny()))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        url=f'http://127.0.0.1:{server.server_port}/api/search?'+urlencode({'q':'dai hoc viet nhat','source':'local'})
        with urlopen(url,timeout=5) as response: data=json.load(response)
        assert data['offline_places'][0]['id']=='vju-my-dinh'
        assert data['places']==[] and data['stops']==[] and calls==[]
    finally:
        server.shutdown();server.server_close();thread.join()


def test_offline_catalogue_conservative_typo_match():
    from src.place_relevance import catalog_places
    assert catalog_places('dai hoc viet nhat')
    assert catalog_places('dai hoc viet nhattt')
    assert not catalog_places('dai hoc viet nhat hoa lac')
