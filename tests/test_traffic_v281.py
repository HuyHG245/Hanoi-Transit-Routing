import pytest
from src.providers import TomTom,ProviderError
from src.traffic_diagnostics import check_provider,normalize_incidents,HANOI_BOX
SAMPLE={'type':'Feature','geometry':{'type':'LineString','coordinates':[[105.8,21.02],[105.81,21.03]]},'properties':{'id':'one','iconCategory':6,'magnitudeOfDelay':3,'events':[{'description':'Queue'}],'delay':180}}
def test_incident_shape_and_cache():
    calls=[]
    def transport(path,params):
        calls.append((path,params));return {'incidents':[SAMPLE]}
    p=TomTom('fake',transport);r=p.incidents(HANOI_BOX)
    assert r[0]['points']==[[21.02,105.8],[21.03,105.81]] and r[0]['delay_seconds']==180
    assert p.incidents(HANOI_BOX)==r and len(calls)==1
    assert calls[0][0]=='/traffic/services/5/incidentDetails' and calls[0][1]['timeValidityFilter']=='present'
    assert calls[0][1]['bbox']=='105.76,20.98,105.91,21.09'
def test_invalid_bbox_no_request():
    p=TomTom('fake',lambda *x:pytest.fail('invalid request made'))
    for b in [(0,0,1,1),(105.8,21,105.7,21.1),(105,20.5,106,21.4),(float('nan'),21,106,21.1)]:
        with pytest.raises(ValueError):p.incidents(b)
def test_invalid_geometry():
    assert normalize_incidents([None,{'geometry':{'type':'LineString','coordinates':[[105,21]]}}, {'geometry':{'type':'Point','coordinates':[float('nan'),21]}}])==[]
    assert normalize_incidents([{'geometry':{'type':'Point','coordinates':[105.8,21.02]},'properties':{'delay':None}}])[0]['delay_seconds'] is None
def test_diagnostics_three_products():
    def transport(path,params):
        if 'incidentDetails' in path:return {'incidents':[]}
        if '/search/' in path:return {'results':[{'position':{'lat':21,'lon':105.8},'poi':{'name':'Hanoi'}}]}
        return {'flowSegmentData':{'currentSpeed':25,'freeFlowSpeed':40,'confidence':.9}}
    report=check_provider(TomTom('fake',transport));assert all(report[x].startswith('OK') for x in ('search','traffic','incidents'))
    assert report['incident_count']==0 and report['flow_sample']['currentSpeed']==25
def test_diagnostics_no_key_and_partial():
    assert not check_provider(TomTom(''))['configured']
    def transport(path,params):
        if 'incidentDetails' in path:raise ProviderError('TomTom HTTP 403')
        return {}
    r=check_provider(TomTom('fake',transport));assert r['incidents']=='TomTom HTTP 403' and not r['traffic'].startswith('OK')
def test_bad_response_and_quota():
    p=TomTom('fake',lambda *x:{'incidents':None})
    with pytest.raises(ProviderError):p.incidents(HANOI_BOX)
    p=TomTom('fake',lambda *x:pytest.fail('quota bypassed'));p.calls['incidents']=30
    with pytest.raises(ProviderError):p.incidents(HANOI_BOX)
