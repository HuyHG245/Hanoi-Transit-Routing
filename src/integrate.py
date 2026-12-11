"""Build one versioned network from all three local sources. No raw files are changed."""
from pathlib import Path
from collections import defaultdict, Counter
import csv, gzip, json, math, hashlib

ROOT = Path(__file__).resolve().parents[1]
PERIODS = ('AM','MD','PM')
TEST_CODES = {'701','6969'}

def distance(a,b):
    lat,lon,lat2,lon2 = map(math.radians, (*a,*b))
    h=math.sin((lat2-lat)/2)**2+math.cos(lat)*math.cos(lat2)*math.sin((lon2-lon)/2)**2
    return 12742000*math.asin(min(1,math.sqrt(h)))

def canonical(code):
    import re
    m=re.fullmatch(r'0*(\d+)([A-Z]*)',str(code).strip().upper())
    return str(int(m[1]))+m[2] if m else str(code).strip().upper()

def historical_index(frames):
    coords={r.stop_id:(r.stop_lat,r.stop_lon) for r in frames['stops'].itertuples()}
    routes={r.route_id:canonical(r.route_code) for r in frames['routes'].itertuples()}
    index=defaultdict(list)
    for r in frames['ride_edges'].itertuples():
        if r.ride_median_s>0:
            index[routes[r.route_id]].append((coords[r.from_stop_id],coords[r.to_stop_id],float(r.ride_median_s),r.route_id,r.sample_count,r.from_stop_id,r.to_stop_id))
    return index

def match(index,code,a,b,radius=100):
    hits=[]
    for u,v,t,rid,n,uid,vid in index.get(canonical(code),[]):
        da=distance(a,u)
        if da>radius: continue
        db=distance(b,v)
        if db<=radius: hits.append((da+db,t,rid,int(n),uid,vid))
    hits.sort()
    # Disallow nearly tied matches with conflicting directions/segments.
    if not hits or (len(hits)>1 and hits[1][0]-hits[0][0]<10 and hits[1][1]!=hits[0][1]): return None
    return hits[0]

def build(raw,output,report_path):
    from .gtfs_prepare import prepare
    from .timbus_extract import extract
    raw,output,report_path=map(Path,(raw,output,report_path))
    source_paths=[raw/f'hanoi_gtfs_{p.lower()}.zip' for p in PERIODS]+[raw/'hanoi-transit.json.gz',raw/'manifest.json',raw/'timbus.pdf']
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
    with gzip.open(source_paths[3],'rt',encoding='utf-8') as f: data=json.load(f)
    manifest=json.loads(source_paths[4].read_text(encoding='utf-8'))
    tb={canonical(r['route_code']):r for r in extract(source_paths[5])}
    hist={}; gtfs_report={}
    for p,path in zip(PERIODS,source_paths):
        frames,gtfs_report[p]=prepare(path,p);hist[p]=historical_index(frames)
    stops=[]
    for i,row in enumerate(data['stops']):
        sid,name,lat,lon,*extra=row
        if not (-90<=lat<=90 and -180<=lon<=180): raise ValueError(f'Invalid stop {i}')
        stops.append({'id':str(sid),'name':str(name),'lat':lat,'lon':lon})
    if len({s['id'] for s in stops})!=len(stops): raise ValueError('Duplicate stop ids')
    coords=[(s['lat'],s['lon']) for s in stops]
    routes=[];patterns=[];counts=Counter();conflicts=[];matched=[];excluded=[]
    for r in data['routes']:
        code=str(r['no']);mode='metro' if r['type']==1 else 'bus'
        if mode=='bus' and code in TEST_CODES: excluded.append(code); continue
        if r['type'] not in (1,3): raise ValueError('Unsupported route type')
        meta=tb.get(canonical(code)) if mode=='bus' else None
        fare=r.get('fare');fare=fare if isinstance(fare,(int,float)) and fare>0 else None
        tf=meta.get('fare_usable_vnd') if meta else None
        if meta: counts['timbus_matched_bus_routes']+=1
        if fare is not None and tf is not None and fare!=tf:
            conflicts.append({'code':code,'toidi':fare,'timbus':tf,'selected':'toidi_snapshot'});counts['fare_conflicts']+=1
        fare_source='toidi' if fare is not None else 'unknown'
        if fare is not None and fare==tf: fare_source='toidi+timbus';counts['fare_confirmed_by_timbus']+=1
        if fare is None and tf is not None: fare=tf;fare_source='timbus';counts['timbus_fare_fallback']+=1
        levels=r.get('fare_levels') if mode=='metro' else None
        if levels and (any(not isinstance(v,(int,float)) or v<0 for v in levels) or any(a>b for a,b in zip(levels,levels[1:]))): raise ValueError('Invalid fare levels')
        ri=len(routes);routes.append({'id':r['id'],'code':code,'name':r['name'],'mode':mode,'fare':fare,'fare_source':fare_source,'fare_levels':levels,'timbus_fare':tf,'timbus_headway_min':meta.get('headway_min_minutes') if meta else None,'timbus_headway_max':meta.get('headway_max_minutes') if meta else None,'timbus_service_hours':meta.get('service_hours_raw') if meta else None})
        if fare is None: counts['unknown_fare_routes']+=1
        for p in r['patterns']:
            ids=p['stops'];ts=p['t']
            if len(ids)!=len(ts) or len(ids)<2 or any(not isinstance(i,int) or not 0<=i<len(stops) for i in ids): raise ValueError(f'Invalid pattern {code}')
            # Drop consecutive duplicate stop references, preserve nonconsecutive loops.
            seq=[];times=[]
            for i,t in zip(ids,ts):
                if seq and i==seq[-1]: counts['consecutive_duplicate_stops']+=1;continue
                seq.append(i);times.append(t)
            if len(seq)<2: continue
            # Source snapshot 2026-09-27: H2920 is a foreign stop reference in B64 outbound.
            # Raw timestamps of H3124 and H2920 are equal. Remove only that occurrence;
            # the genuine H2920 stop remains available on route 06E.
            if code=='64' and p['dir']==0:
                for j in range(len(seq)-2,0,-1):
                    if [stops[i]['id'] for i in seq[j-1:j+2]]==['H3124','H2920','H3002'] and times[j]==times[j-1] and distance(coords[seq[j-1]],coords[seq[j]])>20000 and distance(coords[seq[j]],coords[seq[j+1]])>20000:
                        del seq[j];del times[j];counts['invalid_route64_stop_reference_removed']+=1
            durations={k:[] for k in PERIODS};sources={k:[] for k in PERIODS}
            for i,(u,v) in enumerate(zip(seq,seq[1:])):
                a,b=coords[u],coords[v];base=times[i+1]-times[i]
                if base<0: raise ValueError(f'Negative time {code}')
                hits={k:match(hist[k],code,a,b) if mode=='bus' else None for k in PERIODS}
                if hits['MD']: counts['historical_md_matched_edges']+=1
                # Preserve modern baseline. Use matched historical ratios for period sensitivity only.
                if base<=0:
                    base=hits['MD'][1] if hits['MD'] else max(30,distance(a,b)/5)
                    counts['zero_time_repaired']+=1; base_src='historical_md' if hits['MD'] else 'distance_estimate'
                else: base_src='toidi'
                for k in PERIODS:
                    t=base;src=base_src
                    if k!='MD' and hits[k] and hits['MD'] and hits[k][2]==hits['MD'][2] and hits[k][4:]==hits['MD'][4:]:
                        ratio=hits[k][1]/hits['MD'][1]
                        if .5<=ratio<=2:
                            t=base*ratio;src=base_src+'+gtfs_period_ratio';counts[f'{k}_ratio_edges']+=1
                        else: counts[f'{k}_ratio_rejected']+=1
                    durations[k].append(round(max(1,t),2));sources[k].append(src)
                if hits['MD']: matched.append({'route':code,'dir':p['dir'],'from':u,'to':v,'wb_route':hits['MD'][2],'distance_sum_m':round(hits['MD'][0],1),'historical_md_s':hits['MD'][1],'toidi_s':times[i+1]-times[i]})
            sched=[]
            for s in p.get('sched',[]):
                if len(s['days'])==7 and s['headway']>0 and s['end']>=s['start']: sched.append(s)
            if sched and meta and meta.get('headway_min_minutes') and meta.get('headway_max_minutes'):
                counts['timbus_headway_compared_patterns']+=1
                if any(not meta['headway_min_minutes']*60<=s['headway']<=meta['headway_max_minutes']*60 for s in sched): counts['timbus_headway_disagreement_patterns']+=1
            if not sched:
                # Do not invent operating hours. No service windows -> unavailable.
                counts['missing_schedule']+=1
            patterns.append({'route':ri,'dir':p['dir'],'headsign':p['headsign'],'stops':seq,'times':durations,'time_sources':sources,'schedule':sched,'shape':p.get('shape','')})
    walks=[];seen=set();raw_walks=data.get('walks',[])
    if len(raw_walks)%3: raise ValueError('Unexpected flattened walk schema')
    for u,v,raw_cost in zip(raw_walks[::3],raw_walks[1::3],raw_walks[2::3]):
        if not (isinstance(u,int) and isinstance(v,int) and 0<=u<len(stops) and 0<=v<len(stops)) or u==v: raise ValueError('Invalid walk reference')
        key=tuple(sorted((u,v)));d=distance(coords[u],coords[v])
        if key in seen or d>500: counts['walk_excluded']+=1;continue
        seen.add(key)
        # Source links define candidate topology; estimate seconds independently (third field undocumented).
        walks.append([u,v,round(max(15,1.3*d/1.25+15),2),raw_cost])
    network={'schema':1,'updated':data['updated'],'manifest_tag':manifest.get('tag'),'stops':stops,'routes':routes,'patterns':patterns,'walks':walks,'source_hashes':hashes}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(network,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    report={'stops':len(stops),'routes':len(routes),'bus_routes':sum(r['mode']=='bus' for r in routes),'metro_routes':sum(r['mode']=='metro' for r in routes),'patterns':len(patterns),'ride_edges':sum(len(p['stops'])-1 for p in patterns),'walk_pairs':len(walks),'excluded_test_codes':excluded,'counts':dict(counts),'fare_conflicts':conflicts,'gtfs':gtfs_report,'source_hashes':hashes,'assumptions':['toidi topology; Timbus positive fares as fallback, conflicts retained','historical matched directional endpoints <=100m, ratio 0.5–2; AM quarantined routes not matched','walk pairs inferred bidirectional, <=500m; distance-based time, source third field retained but not interpreted','metro fare ladder estimated by number of traversed stop intervals; not verified tariff table']}
    report_path.parent.mkdir(parents=True,exist_ok=True);report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    with (report_path.parent/'historical_matches.csv').open('w',encoding='utf-8-sig',newline='') as f:
        fields=['route','dir','from','to','wb_route','distance_sum_m','historical_md_s','toidi_s'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(matched)
    return report

def main():
    from .transit_update import active_raw
    report=build(active_raw(),ROOT/'data/processed/network.json',ROOT/'outputs/integration_report.json')
    print(json.dumps({k:v for k,v in report.items() if k not in ('gtfs','source_hashes','fare_conflicts','assumptions')},ensure_ascii=False,indent=2))
if __name__=='__main__': main()
