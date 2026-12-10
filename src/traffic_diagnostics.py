"""Opt-in live API diagnostics, no keys or complete request URLs in output."""
import json, math
from pathlib import Path
from datetime import datetime,timezone
from .providers import TomTom, ProviderError

HANOI_BOX=(105.76,20.98,105.91,21.09)

def normalize_incidents(rows):
    result=[]
    for x in rows:
        if not isinstance(x,dict):continue
        g=x.get('geometry') or {};p=x.get('properties') or {}
        if not isinstance(g,dict) or not isinstance(p,dict):continue
        kind=g.get('type');coords=g.get('coordinates')
        if kind not in ('Point','LineString') or not isinstance(coords,list):continue
        seq=[coords] if kind=='Point' else coords
        if len(seq)<(1 if kind=='Point' else 2) or len(seq)>10000:continue
        if not all(isinstance(c,list) and len(c)>=2 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in c[:2]) and -180<=c[0]<=180 and -90<=c[1]<=90 for c in seq):continue
        events=p.get('events') or []
        descriptions=[e['description'] for e in events if isinstance(e,dict) and isinstance(e.get('description'),str)] if isinstance(events,list) else []
        delay=p.get('delay');delay=delay if isinstance(delay,(int,float)) and math.isfinite(delay) and delay>=0 else None
        cat=p.get('iconCategory');mag=p.get('magnitudeOfDelay')
        result.append({'id':str(p.get('id','')),'geometry_type':kind,'points':[[c[1],c[0]] for c in seq],
                       'category':cat if isinstance(cat,int) else 0,'magnitude':mag if isinstance(mag,int) else None,
                       'description':'; '.join(descriptions)[:500],'from':str(p.get('from') or '')[:200],
                       'to':str(p.get('to') or '')[:200],'delay_seconds':delay})
    return result

def check_provider(provider):
    report={'configured':bool(provider.key),'checked_at':datetime.now(timezone.utc).isoformat()}
    if not provider.key:return {**report,'search':'Chưa có API key','traffic':'Chưa có API key','incidents':'Chưa có API key','reverse':'Chưa có API key'}
    try:
        places=provider.places('Hà Nội');report['search']=f'OK ({len(places)} địa điểm)' if places else 'Phản hồi hợp lệ, không có kết quả'
    except ProviderError as e:report['search']=str(e)
    try:
        # One sample; not a claim of coverage across the city.
        flow=provider.flow((21.028,105.854));ok=all(isinstance(flow.get(k),(int,float)) and math.isfinite(flow[k]) and flow[k]>=0 for k in ('currentSpeed','freeFlowSpeed')) and flow['freeFlowSpeed']>0
        report['traffic']='OK (có tốc độ tại điểm thử)' if ok else 'Không có tốc độ hợp lệ tại điểm thử'
        if ok:report['flow_sample']={k:v for k in ('currentSpeed','freeFlowSpeed','confidence','roadClosure') if isinstance(v:=flow.get(k),(int,float)) and math.isfinite(v)}
    except ProviderError as e:report['traffic']=str(e)
    try:
        incidents=provider.incidents(HANOI_BOX);report['incidents']=f'OK ({len(incidents)} sự cố trả về)';report['incident_count']=len(incidents)
    except ProviderError as e:report['incidents']=str(e)
    try:
        address=provider.reverse(21.028,105.854);report['reverse']='OK (có địa chỉ)' if address else 'Phản hồi hợp lệ, không có địa chỉ'
    except ProviderError as e:report['reverse']=str(e)
    return report

def main():
    r=check_provider(TomTom())
    out=Path(__file__).resolve().parents[1]/'outputs'/'tomtom_check.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    body=json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)
    out.write_text(body,encoding='utf-8')
    print(body);print('Report:',out)
    return int(not all(r.get(k,'').startswith('OK') for k in ('search','traffic','incidents','reverse')))

if __name__=='__main__':raise SystemExit(main())
