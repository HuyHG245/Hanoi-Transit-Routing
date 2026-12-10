"""Foreground ETA and optional transfer preview, based on a bounded traffic snapshot.
No passenger GPS coordinates are sent to the provider; only source route geometry.
"""
import copy
import math
from datetime import datetime, timedelta
from .graph import Network
from .geometry import leg_geometry
from .providers import ProviderError
from .route import _point, find_route
from .smart_routing import factor_for, scheduled_path_minutes, signature
from .vehicle_schedule import VN, local_clock, period_for


def validate_leg(network, item):
    k, a, b = (item[x] for x in ('pattern', 'start_index', 'end_index'))
    if any(type(x) is not int for x in (k,a,b)) or not 0 <= k < len(network.patterns) or not 0 <= a < b < len(network.patterns[k]['stops']):
        raise ValueError('Chặng hoặc chỉ số trạm không hợp lệ')
    return k,a,b


def edges_for(network, segments):
    for s in segments:
        if s.get('pattern') is None: continue
        k,a,b=validate_leg(network,s)
        r=network.routes[network.patterns[k]['route']]
        if r['mode']=='bus' and not str(r['code']).upper().startswith('BRT'):
            yield from ((k,i) for i in range(a,b))


def pick_edges(edges, budget):
    edges=list(dict.fromkeys(edges))
    if len(edges)<=budget: return edges
    if budget<=0: return []
    return [edges[int((i+.5)*len(edges)/budget)] for i in range(budget)]


def refresh_journey(network, provider, req, now=None):
    now=(now or datetime.now(VN)).astimezone(VN)
    _,clock=local_clock(now);period=period_for(clock)
    k,a,b=validate_leg(network,req['leg'])
    progress=req['progress'];fraction=float(req.get('fraction',0))
    if type(progress) is not int or not 0<=progress<=b-a or not math.isfinite(fraction) or not 0<=fraction<=1 or (progress==b-a and fraction!=0):
        raise ValueError('Tiến độ không hợp lệ')
    start=a+progress; remaining=req.get('remaining',[])
    if not isinstance(remaining,list) or len(remaining)>80:raise ValueError('Danh sách chặng không hợp lệ')
    for s in remaining:
        if s.get('pattern') is None:
            w=float(s['walk_s'])
            if not math.isfinite(w) or not 0<=w<=21600:raise ValueError('Thời gian đi bộ không hợp lệ')
        else:validate_leg(network,s)
    dest=_point(req['destination']);mode=req.get('mode','all');radius=float(req.get('radius',500))
    if mode not in ('all','bus','metro') or not 50<=radius<=2000:raise ValueError('Thiết lập tìm đường không hợp lệ')
    meta={'status':'baseline','sampled':0,'matched':0,'budget':6,'checked_at':now.isoformat(),'period':period,'samples':[]}
    data=copy.deepcopy(network.data);seen=set();failed=False
    for pattern in data['patterns']:pattern['times'][period]=list(pattern['times'][period])
    def sample(edges,budget):
        nonlocal failed
        if not req.get('live') or not provider.key or failed:return
        for p,i in pick_edges((e for e in edges if e not in seen),budget):
            if meta['sampled']>=meta['budget']:break
            seen.add((p,i));coords,source=leg_geometry(network,p,i,i+1)
            if source!='source_shape' or len(coords)<2:continue
            j=(len(coords)-1)//2;u,v=coords[j:j+2];mid=((u[0]+v[0])/2,(u[1]+v[1])/2)
            meta['sampled']+=1
            try:factor=factor_for(provider.flow(mid),u,v,mid)
            except ProviderError as exc:meta['error']=str(exc);failed=True;break
            if factor is None:continue
            meta['matched']+=1;meta['samples'].append({'pattern':p,'edge':i,'factor':round(factor,3)})
            data['patterns'][p]['times'][period][i]*=factor
    current={'pattern':k,'start_index':start,'end_index':b}
    if start<b:sample(edges_for(network,[current]),3)
    def ride_left():
        times=data['patterns'][k]['times'][period]
        return max(0,sum(times[start:b])-(times[start]*fraction if start<b else 0))
    anchor=network.stops[network.patterns[k]['stops'][b]]
    def context(n):
        when=now+timedelta(seconds=ride_left());day,sec=local_clock(when)
        return when,dict(network=n,period=period,day=day,hour=sec/3600,mode=mode,walk_radius_m=radius,schedule_aware=True)
    has_next=any(s.get('pattern') is not None for s in remaining)
    proposal=None
    # Compare from planned alighting stop, never offer an impossible onboard diversion.
    if req.get('preview') and has_next:
        snap=Network(data);_,kwargs=context(snap)
        candidate=find_route((anchor['lat'],anchor['lon']),dest,criterion='time',**kwargs)
        # Prioritize the existing and candidate itinerary, same immutable snapshot for comparison.
        sample(edges_for(network,remaining+candidate.get('segments',[])),6-meta['sampled'])
        snap=Network(data);when,kwargs=context(snap)
        candidate=find_route((anchor['lat'],anchor['lon']),dest,criterion='time',**kwargs)
        old=scheduled_path_minutes({'segments':remaining},snap,kwargs)
        if candidate['found']:
            gain=None if old is None else old-candidate['total_time']
            different=signature({'segments':remaining})!=signature(candidate)
            recommend=different and (old is None or (gain>=5 and gain>=.1*old))
            proposal={'recommend':recommend,'old_minutes':old,'new_minutes':candidate['total_time'],'saved_minutes':None if gain is None else round(gain,2),'old_feasible':old is not None,'anchor':anchor,'anchor_eta':when.isoformat(),'candidate':candidate if recommend else None}
    meta['status']='partial_live' if meta['matched'] else 'baseline'
    meta['note']='Ảnh chụp theo khung giờ hiện tại; chỉ hiệu chỉnh đoạn khớp, không có GPS xe thật.'
    times=data['patterns'][k]['times'][period][a:b]
    return {'pattern':k,'start_index':a,'end_index':b,'edge_seconds':times,'remaining_seconds':round(ride_left(),2),'alight_eta':(now+timedelta(seconds=ride_left())).isoformat(),'traffic':meta,'proposal':proposal}
