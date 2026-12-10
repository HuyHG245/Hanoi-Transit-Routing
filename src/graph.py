"""Implicit directed state graph: off-board, on-board pattern position, virtual endpoints."""
from dataclasses import dataclass
from collections import defaultdict
from pathlib import Path
import json, math
from .integrate import distance

START=(3,); GOAL=(2,)
PERIOD_HOUR={'AM':8,'MD':12,'PM':17}

@dataclass(frozen=True)
class Edge:
    target: tuple
    kind: str
    u: int | None = None
    v: int | None = None
    pattern: int | None = None
    ride: float = 0
    wait: float = 0
    walk: float = 0
    fare: float | None = 0
    transfers: int = 0
    stops: int = 0
    @property
    def seconds(self): return self.ride+self.wait+self.walk

class Network:
    def __init__(self,data):
        if data.get('schema')!=1: raise ValueError('Unsupported network schema')
        self.data=data; self.stops=data['stops']; self.routes=data['routes']; self.patterns=data['patterns']
        self.coords=[(s['lat'],s['lon']) for s in self.stops]
        self.board=defaultdict(list); self.walks=defaultdict(list)
        for k,p in enumerate(self.patterns):
            for i,s in enumerate(p['stops'][:-1]): self.board[s].append((k,i))
        for u,v,t,*_ in data['walks']:
            self.walks[u].append((v,t));self.walks[v].append((u,t))
        self.active=set(self.board)|{p['stops'][-1] for p in self.patterns}
    @classmethod
    def load(cls,path=None):
        path=Path(path) if path else Path(__file__).resolve().parents[1]/'data/processed/network.json'
        return cls(json.loads(path.read_text(encoding='utf-8')))
    def nearby(self,point,radius,limit=20,active=None):
        hits=[]
        for i in self.active if active is None else active:
            d=distance(point,self.coords[i])
            if d<=radius: hits.append((d,i))
        return sorted(hits)[:limit]

class Graph:
    def __init__(self,network,origin,destination,period='MD',day=0,radius=500,mode='all',hour=None,blocked_patterns=()):
        self.net=network;self.period=period;self.mode=mode;self.origin=origin;self.destination=destination
        active={i for p in network.patterns if mode=='all' or network.routes[p['route']]['mode']==mode for i in p['stops']}
        self.starts=network.nearby(origin,radius,active=active);self.ends=dict((i,d) for d,i in network.nearby(destination,radius,active=active))
        self.waits={}; self.allowed=set()
        clock=(PERIOD_HOUR[period] if hour is None else hour)*3600
        # Static representative departure-time snapshot, not time-dependent routing.
        for k,p in enumerate(network.patterns):
            if k in blocked_patterns:continue
            r=network.routes[p['route']]
            if mode!='all' and r['mode']!=mode: continue
            offset=0
            for i,t in enumerate(p['times'][period]):
                head=[s['headway'] for s in p['schedule'] if s['days'][day]=='1' and s['start']+offset<=clock<=s['end']+offset]
                if head: self.waits[k,i]=min(head)/2;self.allowed.add(k)
                offset+=t
    @staticmethod
    def walk_time(m):return 0 if m<1 else 1.3*m/1.25
    def fare_for(self,route,start,end):
        levels=route.get('fare_levels')
        if levels: return levels[min(max(end-start-1,0),len(levels)-1)]
        return route['fare']
    def successors(self,state):
        n=self.net;kind=state[0]
        if kind==3:
            for d,i in self.starts: yield Edge((0,i,False),'access',v=i,walk=self.walk_time(d))
        elif kind==0:
            _,u,boarded=state
            if boarded and u in self.ends:yield Edge(GOAL,'egress',u=u,walk=self.walk_time(self.ends[u]))
            for v,t in n.walks.get(u,()):yield Edge((0,v,boarded),'walk',u,v,walk=t)
            for k,i in n.board.get(u,()):
                if (k,i) not in self.waits:continue
                p=n.patterns[k];r=n.routes[p['route']];v=p['stops'][i+1]
                metro=r['mode']=='metro';fare=self.fare_for(r,i,i+1)
                yield Edge((1,k,i+1,i if metro else -1),'board',u,v,k,ride=p['times'][self.period][i],wait=self.waits[k,i],fare=fare,transfers=int(boarded),stops=1)
        elif kind==1:
            _,k,i,start=state;p=n.patterns[k];r=n.routes[p['route']];u=p['stops'][i]
            yield Edge((0,u,True),'alight',u,u,k)
            if i+1<len(p['stops']):
                v=p['stops'][i+1];fare=0
                if start>=0 and r.get('fare_levels'):fare=self.fare_for(r,start,i+1)-self.fare_for(r,start,i)
                yield Edge((1,k,i+1,start),'ride',u,v,k,ride=p['times'][self.period][i],fare=fare,stops=1)


class ScheduleGraph(Graph):
    """FIFO earliest-arrival graph, fixed ride durations and a bounded absolute horizon."""
    def __init__(self,network,origin,destination,period='MD',day=0,radius=500,mode='all',hour=None,blocked_patterns=()):
        from .vehicle_schedule import Timetable
        super().__init__(network,origin,destination,period,day,radius,mode,hour,blocked_patterns)
        self.clock=(PERIOD_HOUR[period] if hour is None else hour)*3600
        self.horizon=self.clock+6*3600
        self.tables={};self.waits={}
        for k,p in enumerate(network.patterns):
            if k in blocked_patterns or (mode!='all' and network.routes[p['route']]['mode']!=mode):continue
            table=Timetable(p,period,day);self.tables[k]=table
            for i in range(len(p['stops'])-1):self.waits[k,i]=0
    def successors_at(self,state,elapsed_seconds):
        from dataclasses import replace
        now=self.clock+elapsed_seconds
        for e in super().successors(state):
            if e.kind=='board':
                i=e.target[2]-1
                arrivals=self.tables[e.pattern].next_arrivals(i,now,1,horizon=max(0,self.horizon-now))
                if not arrivals:continue
                e=replace(e,wait=max(0,arrivals[0][1]-now))
            if now+e.seconds<=self.horizon+1e-7:yield e
