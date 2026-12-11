"""Alternative transit routes; optional conservative traffic adjustment on sampled edges."""
import copy, math
from datetime import datetime,timezone
from .route import find_route
from .graph import Network
from .geometry import leg_geometry
from .integrate import distance
from .providers import ProviderError

def signature(r):
    return tuple((s['pattern'],s['start_index'],s['end_index']) for s in r.get('segments',[]) if s['pattern'] is not None)

def rank_key(r,criterion,weights=(1,5,1)):
    """Compare actual metrics, not total_cost computed under different objectives."""
    t=r['total_time']; fare=r['total_fare']; transfers=r['num_transfers']; stops=r['num_stops']
    f=float('inf') if fare is None else fare
    if criterion=='time': return (t,transfers,f,stops)
    if criterion=='fare': return (f,t,transfers,stops)
    if criterion=='transfers': return (transfers,t,f,stops)
    if criterion=='stops': return (stops,t,transfers,f)
    wt,wx,wf=weights
    cost=wt*t+wx*transfers+(wf*f/1000 if wf else 0)
    return (cost,t,transfers,f)

def alternatives(origin,destination,kwargs,criterion='time',limit=10):
    """Bounded diverse candidate search; not exhaustive enumeration of all walks."""
    kwargs={**kwargs};kwargs.pop('blocked_patterns',None)
    results=[];seen=set()
    def add(r):
        if r['found'] and signature(r) not in seen:
            seen.add(signature(r));results.append(r)
    first=find_route(origin,destination,criterion=criterion,**kwargs);add(first)
    for c in (() if kwargs.get('schedule_aware') else ('time','fare','transfers','stops','combined')):
        if c!=criterion:add(find_route(origin,destination,criterion=c,**kwargs))
    # Explore routes with different transit patterns; limit work even when no new result.
    blocked=set();attempts=0
    for r in list(results):
        for k in dict.fromkeys(s['pattern'] for s in r['segments'] if s['pattern'] is not None):
            if len(results)>=limit or attempts>=14:break
            if k in blocked:continue
            blocked.add(k);attempts+=1
            add(find_route(origin,destination,criterion=criterion,blocked_patterns={k},**kwargs))
        if len(results)>=limit or attempts>=14:break
    weights=kwargs.get('weights') or (1,5,1)
    for r in results:
        r['optimized_for']=r['criterion'];r['rank_criterion']=criterion
    results.sort(key=lambda r:rank_key(r,criterion,weights))
    # Preserve the actual optimal solution for the primary objective (rounded metrics may tie).
    if first['found'] and first in results and not kwargs.get('retime'):
        results.remove(first);results.insert(0,first)
    return results[:limit] or [first]

def _near_line(point,coords):
    # local projection and point-to-segment distance, meters
    scale=111195;factor=math.cos(math.radians(point[0]));best=float('inf')
    for a,b in zip(coords,coords[1:]):
        x=(a[1]-point[1])*factor*scale;y=(a[0]-point[0])*scale
        dx=(b[1]-a[1])*factor*scale;dy=(b[0]-a[0])*scale
        t=max(0,min(1,-(x*dx+y*dy)/(dx*dx+dy*dy))) if dx or dy else 0
        best=min(best,math.hypot(x+t*dx,y+t*dy))
    return best

def factor_for(flow,a,b,mid):
    """Require geometry proximity + reasonable orientation; no road closure invented."""
    try:
        speed=float(flow['currentSpeed']);free=float(flow['freeFlowSpeed']);conf=float(flow['confidence'])
        coords=[(float(x['latitude']),float(x['longitude'])) for x in flow['coordinates']['coordinate']]
        if not all(math.isfinite(x) for x in (speed,free,conf)) or speed<=0 or free<=0 or conf<.75 or flow.get('roadClosure') or len(coords)<2:return None
        if _near_line(mid,coords)>25:return None
        # Find local nearest segment and compare heading (absolute: direction not certified).
        nearest=min(zip(coords,coords[1:]),key=lambda ab:_near_line(mid,ab))
        def vec(u,v):return (v[0]-u[0],(v[1]-u[1])*math.cos(math.radians(mid[0])))
        x,y=vec(a,b),vec(*nearest);den=math.hypot(*x)*math.hypot(*y)
        if not den or abs(sum(u*v for u,v in zip(x,y))/den)<.75:return None
        # Model's base already includes ordinary traffic/dwell. Blend rather than multiply fully.
        return 1+.5*(max(1,min(3,free/speed))-1)
    except (KeyError,TypeError,ValueError,OverflowError):return None

def scheduled_path_minutes(result,network,kwargs):
    """Re-evaluate the same itinerary under one immutable timetable snapshot."""
    from .vehicle_schedule import Timetable
    from .graph import PERIOD_HOUR
    period=kwargs.get('period','MD');clock=(kwargs.get('hour') if kwargs.get('hour') is not None else PERIOD_HOUR[period])*3600
    elapsed=0
    for s in result['segments']:
        if s['pattern'] is None:elapsed+=s['walk_s'];continue
        table=Timetable(network.patterns[s['pattern']],period,kwargs.get('day',0))
        start,end=s['start_index'],s['end_index']
        a=table.next_arrivals(start,clock+elapsed,1,horizon=max(0,21600-elapsed))
        if not a:return None
        elapsed=max(elapsed,a[0][1]-clock)+table.offsets[end]-table.offsets[start]
        if elapsed>21600:return None
    return elapsed/60 if elapsed<=21600 else None

def live_routes(origin,destination,kwargs,provider,criterion='time',budget=12):
    n=kwargs['network'];baseline=alternatives(origin,destination,kwargs,criterion)
    meta={'status':'baseline','sampled':0,'matched':0,'budget':budget,'samples':[],'checked_at':datetime.now(timezone.utc).isoformat(),'note':'Chỉ hiệu chỉnh đoạn buýt có mẫu khớp; đoạn chưa đo giữ nguyên thời gian nguồn.'}
    for r in baseline:
        if r.get('found'):r['traffic_estimate']={'matched_edges':0,'bus_edges':sum(s['stops'] for s in r['segments'] if s['mode']=='bus'),'ride_delay_min':0,'source':'baseline'}
    if not provider.key:meta['note']='Chưa cấu hình TomTom; dùng dữ liệu lịch sử.';return baseline,meta
    # Choose distinct sampled segments from the candidate routes, capped per user request.
    candidates=[];seen=set()
    for r in baseline:
        for s in r.get('segments',[]):
            k=s['pattern']
            if s['mode']!='bus' or str(s['route_code']).upper().startswith('BRT'):continue
            for i in range(s['start_index'],s['end_index']):
                if (k,i) not in seen:seen.add((k,i));candidates.append((k,i))
    if len(candidates)>budget:
        primary={(s['pattern'],i) for s in baseline[0].get('segments',[]) if s['mode']=='bus' for i in range(s['start_index'],s['end_index'])}
        first=[e for e in candidates if e in primary];rest=[e for e in candidates if e not in primary]
        count=min(len(first),max(1,budget*2//3) if rest else budget)
        def spread(items,cap):
            return items if len(items)<=cap else [items[i*len(items)//cap] for i in range(cap)] if cap else []
        candidates=spread(first,count)+spread(rest,budget-count)
    data=copy.deepcopy(n.data);changed=[]
    for k,i in candidates:
        geometry,src=leg_geometry(n,k,i,i+1)
        if src!='source_shape' or len(geometry)<2:continue
        # midpoint of a local source-shape segment, not chord across an entire bus leg
        pairs=[(a,b) for a,b in zip(geometry,geometry[1:]) if distance(a,b)>1]
        if not pairs:continue
        a,b=pairs[len(pairs)//2];mid=((a[0]+b[0])/2,(a[1]+b[1])/2)
        meta['sampled']+=1
        try:factor=factor_for(provider.flow(mid),a,b,mid)
        except ProviderError as e:meta['error']=str(e);break
        if factor is None:continue
        meta['samples'].append({'points':[[a[0],a[1]],[b[0],b[1]]],'factor':round(factor,3),'pattern':k,'edge':i})
        meta['matched']+=1
        if factor>1:
            p=data['patterns'][k];period=kwargs.get('period','MD');p['times'][period][i]*=factor;changed.append((k,i))
    if not meta['matched']:return baseline,meta
    meta['status']='partial_live';meta['adjusted_edges']=len(changed)
    updated=Network(data);after=alternatives(origin,destination,{**kwargs,'network':updated},criterion)
    measured={(s['pattern'],s['edge']) for s in meta['samples']}
    period=kwargs.get('period','MD')
    for r in after:
        if not r.get('found'):continue
        edges=[(s['pattern'],i) for s in r['segments'] if s['mode']=='bus' for i in range(s['start_index'],s['end_index'])]
        delay=sum(updated.patterns[k]['times'][period][i]-n.patterns[k]['times'][period][i] for k,i in edges)
        r['traffic_estimate']={'matched_edges':sum(e in measured for e in edges),'bus_edges':len(edges),'ride_delay_min':round(delay/60,2),'source':'partial_live' if any(e in measured for e in edges) else 'baseline'}
    # Compare the original fastest itinerary under exactly the same sampled updates.
    old=baseline[0]
    if criterion=='time' and old.get('found') and after[0].get('found'):
        delay=sum(updated.patterns[k]['times'][kwargs.get('period','MD')][i]-n.patterns[k]['times'][kwargs.get('period','MD')][i] for k,start,end in signature(old) for i in range(start,end))/60
        old_adjusted=scheduled_path_minutes(old,updated,kwargs) if kwargs.get('schedule_aware') else old['total_time']+delay
        if old_adjusted is None:
            meta['note']+=' Phương án cũ không còn khả thi trong 6 giờ theo lịch mô hình.';return after,meta
        gain=old_adjusted-after[0]['total_time'];meta['original_adjusted_min']=round(old_adjusted,2);meta['saved_min']=round(gain,2)
        meta['recommend_change']=signature(old)!=signature(after[0]) and gain>=5 and gain>=.1*old_adjusted
    return after,meta
