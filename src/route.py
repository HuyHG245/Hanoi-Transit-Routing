"""Journey service: validate requests, invoke algorithms and summarize edges."""
import math
from .graph import Graph,ScheduleGraph,Network,PERIOD_HOUR
from .search import search,edge_cost
from .geometry import leg_geometry,length_m

def _point(value):
    if len(value)!=2:raise ValueError('Expected latitude, longitude')
    lat,lon=map(float,value)
    if not (math.isfinite(lat) and math.isfinite(lon) and -90<=lat<=90 and -180<=lon<=180):raise ValueError('Invalid coordinates')
    return lat,lon

def find_route(origin,destination,algorithm='ucs',criterion='time',period='MD',weights=None,max_depth=None,walk_radius_m=500,*,network=None,day=0,mode='all',max_expanded=None,blocked_patterns=(),hour=None,schedule_aware=False,retime=False):
    network=network or Network.load();origin,destination=_point(origin),_point(destination)
    if period not in PERIOD_HOUR or mode not in ('all','bus','metro') or not 0<=day<=6:raise ValueError('Invalid period, mode or weekday')
    if not 50<=walk_radius_m<=2000:raise ValueError('Walking radius must be 50–2000 m')
    weights=tuple(weights if weights is not None else (1,5,1))
    if hour is not None and not 0<=hour<24:raise ValueError("Invalid departure hour")
    graph=(ScheduleGraph if schedule_aware else Graph)(network,origin,destination,period,day,walk_radius_m,mode,hour=hour,blocked_patterns=blocked_patterns)
    result=search(graph,algorithm,criterion,weights,max_depth=30 if max_depth is None else max_depth,max_expanded=max_expanded if max_expanded is not None else (30000 if algorithm in ('ids','dfs') else 300000))
    edges=result.pop('edges');result.update(algorithm=algorithm,criterion=criterion if algorithm=='ucs' else 'steps',period=period,departure_seconds=round((PERIOD_HOUR[period] if hour is None else hour)*3600),weights=weights,origin=origin,destination=destination,near_origin=len(graph.starts),near_destination=len(graph.ends),wait_model="frequency_schedule" if schedule_aware else "half_headway_snapshot")
    if not result['found']:
        if not graph.starts or not graph.ends:result['status']='no_nearby_stop'
        result.update(path=[],segments=[],num_stops=None,num_transfers=None,ride_time=None,wait_time=None,walk_time=None,total_time=None,total_fare=None,total_cost=None)
        return result
    def loc(i,default):return network.stops[i] if i is not None else {'id':'virtual','name':default[0],'lat':default[1][0],'lon':default[1][1]}
    segments=[];path=[];unknown=False;est=False
    for e in edges:
        if e.kind=='alight':continue
        a=loc(e.u,('Điểm đi',origin));b=loc(e.v,('Điểm đến',destination));
        p=network.patterns[e.pattern] if e.pattern is not None else None;r=network.routes[p['route']] if p is not None else None
        if e.fare is None:unknown=True
        if r and r.get('fare_levels'):est=True
        # Consecutive on-board edges of the same vehicle form one displayed segment.
        merge=e.kind=='ride' and segments and segments[-1]['pattern']==e.pattern and segments[-1]['mode'] in ('bus','metro')
        if merge:
            seg=segments[-1];seg['to']=b;seg['points'].append(b);seg['ride_s']+=e.ride;seg['stops']+=e.stops
            seg['end_index']=e.target[2];seg['edge_seconds'].append(e.ride)
            seg['fare']=None if seg['fare'] is None or e.fare is None else seg['fare']+e.fare
        else:
            segments.append({'mode':r['mode'] if r else 'walk','kind':e.kind,'pattern':e.pattern,'route_code':r['code'] if r else None,'route_name':r['name'] if r else None,'headsign':p['headsign'] if p else None,'from':a,'to':b,'points':[a,b],'ride_s':e.ride,'wait_s':e.wait,'walk_s':e.walk,'fare':e.fare,'stops':e.stops,'fare_estimated':bool(r and r.get('fare_levels')),'start_index':e.target[2]-1 if p else None,'end_index':e.target[2] if p else None,'edge_seconds':[e.ride] if p else []})
        if not path:path.append(a)
        path.append(b)
    for seg in segments:
        if seg['pattern'] is not None:
            geometry,source=leg_geometry(network,seg['pattern'],seg['start_index'],seg['end_index'])
        else:
            geometry=[(x['lat'],x['lon']) for x in seg['points']];source='walk_straight_line'
        seg['geometry']=[{'lat':a,'lon':b} for a,b in geometry];seg['geometry_source']=source
        seg['distance_m']=round(length_m(geometry),1)
    # Re-evaluate non-time candidates with the same timetable as the pickup forecast.
    # The original UCS objective is still a static snapshot, not exact time-dependent multi-objective search.
    if retime and not schedule_aware:
        from .arrival_planning import retime_segments
        planned=retime_segments(segments,network,period,day,result['departure_seconds'])
        if planned is None:
            result.update(found=False,status='no_scheduled_candidate',path=[],segments=[],num_stops=None,num_transfers=None,ride_time=None,wait_time=None,walk_time=None,total_time=None,total_fare=None,total_cost=None)
            return result
        segments=planned
        result['wait_model']='retimed_candidate'
    # First boarding forecast uses the same network snapshot (including sampled traffic).
    from .vehicle_schedule import Timetable
    elapsed_walk=0
    for seg in segments:
        if seg['pattern'] is None:
            elapsed_walk+=seg['walk_s'];continue
        clock=result['departure_seconds'];table=Timetable(network.patterns[seg['pattern']],period,day)
        arrivals=table.next_arrivals(seg['start_index'],clock+elapsed_walk,3,horizon=21600)
        result['pickup']={'stop':seg['from']['name'],'route_code':seg['route_code'],'mode':seg['mode'],
            'walk_min':round(elapsed_walk/60,1),'source':'schedule_model','observed':False,
            'arrivals':[{'arrival_seconds':round(a,1),'minutes_from_departure':round((a-clock)/60,1),'wait_after_walk_min':round(max(0,a-clock-elapsed_walk)/60,1)} for _,a in arrivals],
            'consistent_with_total':schedule_aware or retime}
        break
    result['distance_km']=round(sum(s['distance_m'] for s in segments)/1000,2)
    ride=sum(e.ride for e in edges);wait=sum(e.wait for e in edges);walk=sum(e.walk for e in edges)
    if retime and not schedule_aware:
        wait=sum(s['wait_s'] for s in segments)
        ride=sum(s['ride_s'] for s in segments)
    fare=None if unknown else sum(e.fare or 0 for e in edges)
    costs=[edge_cost(e,criterion,weights) for e in edges] if algorithm=='ucs' else []
    cost=sum(c[0] for c in costs) if algorithm=='ucs' and all(c is not None for c in costs) else len(edges) if algorithm!='ucs' else None
    if retime and not schedule_aware:
        result['static_search_cost']=cost
        if criterion=='time':cost=(ride+wait+walk)/60
        elif criterion=='combined':cost=weights[0]*(ride+wait+walk)/60+weights[1]*sum(e.transfers for e in edges)+weights[2]*(fare or 0)/1000
    result.update(path=path,segments=segments,num_stops=sum(e.stops for e in edges),num_transfers=sum(e.transfers for e in edges),ride_time=round(ride/60,2),wait_time=round(wait/60,2),walk_time=round(walk/60,2),total_time=round((ride+wait+walk)/60,2),total_fare=fare,fare_estimated=est,total_cost=cost,graph_steps=len(edges),data_date=network.data.get('updated'))
    return result
