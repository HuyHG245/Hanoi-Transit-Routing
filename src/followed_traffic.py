"""Proximity advisories for followed bus routes, never verified route closures."""
import math
from scipy.spatial import cKDTree
from .geometry import leg_geometry
from .traffic_diagnostics import HANOI_BOX

# Approximate local projection around Hanoi, in meters.
def xy(p):
    return ((p[1]-105.8)*111195*math.cos(math.radians(21)),(p[0]-21)*111195)

def samples(points,step=25):
    a=[xy(p) for p in points]
    if not a:return []
    out=[a[0]]
    for u,v in zip(a,a[1:]):
        count=max(1,math.ceil(math.dist(u,v)/step))
        # Guard malformed geometries and excessive work.
        if count>4000:return []
        out.extend((u[0]+(v[0]-u[0])*i/count,u[1]+(v[1]-u[1])*i/count) for i in range(1,count+1))
    return out

def route_advisories(network,ids,incidents):
    wanted=set(ids);routes=[];index={}
    for k,p in enumerate(network.patterns):
        r=network.routes[p['route']]
        if r['id'] not in wanted or r['mode']!='bus':continue
        geom,source=leg_geometry(network,k,0,len(p['stops'])-1)
        if source!='source_shape':continue
        index.setdefault(r['id'],[]).extend(samples(geom))
    items=[]
    for e in incidents:
        # Point events imply proximity only; no inferred direction or route impact.
        if not e.get('id') or not e.get('points'):continue
        coords=samples(e['points'])
        if coords:items.append((e,cKDTree(coords)))
    west,south,east,north=HANOI_BOX
    low,high=xy((south,west)),xy((north,east))
    for r in network.routes:
        if r['id'] not in wanted:continue
        pts=index.get(r['id'],[])
        inside=[p for p in pts if low[0]<=p[0]<=high[0] and low[1]<=p[1]<=high[1]]
        events=[]
        for e,tree in items:
            if not inside:break
            # Densified points <=25m apart; conservative 35m proximity.
            distances,_=tree.query(inside,distance_upper_bound=35)
            if any(math.isfinite(d) for d in distances):
                events.append({k:e.get(k) for k in ('id','category','description','delay_seconds')})
        routes.append({'id':r['id'],'code':r['code'],'mode':r['mode'],'checked':bool(inside),'coverage':'partial' if inside else 'unavailable','events':events})
    return routes
