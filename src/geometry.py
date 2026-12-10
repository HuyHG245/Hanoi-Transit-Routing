"""Decode source polyline, align ordered stops to source shape, conservative fallback."""
from bisect import bisect_left
from functools import lru_cache
from .integrate import distance

@lru_cache(maxsize=512)
def decode_polyline(encoded):
    if not encoded:return ()
    i=0; coords=[]; last=[0,0]
    while i<len(encoded):
        for j in range(2):
            value=shift=0
            while True:
                if i>=len(encoded) or shift>30:raise ValueError('Invalid polyline')
                b=ord(encoded[i])-63;i+=1
                if not 0<=b<=63:raise ValueError('Invalid polyline')
                value|=(b&31)<<shift;shift+=5
                if b<32:break
            last[j]+=~(value>>1) if value&1 else value>>1
        p=(last[0]/1e5,last[1]/1e5)
        if not (-90<=p[0]<=90 and -180<=p[1]<=180):raise ValueError('Invalid coordinates')
        coords.append(p)
    return tuple(coords)

def align_shape(coords,encoded,max_gap=180):
    """Greedy monotonic nearest vertex alignment. Reject any poorly aligned shape."""
    try:shape=decode_polyline(encoded)
    except (ValueError,TypeError):return None
    if len(shape)<2:return None
    positions=[];start=0
    for p in coords:
        j=min(range(start,len(shape)),key=lambda k:distance(p,shape[k]))
        if distance(p,shape[j])>max_gap:return None
        positions.append(j);start=j
    if positions[-1]<=positions[0]:return None
    return shape,positions

def leg_geometry(network,pattern,start,end):
    p=network.patterns[pattern]; coords=[network.coords[i] for i in p['stops'][start:end+1]]
    # align only once per network/pattern; do not mutate source data
    if not hasattr(network,'_shape_cache'):network._shape_cache={}
    cache=network._shape_cache
    if pattern not in cache:cache[pattern]=align_shape([network.coords[i] for i in p['stops']],p.get('shape',''))
    a=cache[pattern]
    if a and a[1][end]>a[1][start]:
        shape,idx=a;return [coords[0],*shape[idx[start]:idx[end]+1],coords[-1]],'source_shape'
    return coords,'stop_lines'

def length_m(coords):return sum(distance(a,b) for a,b in zip(coords,coords[1:]))
