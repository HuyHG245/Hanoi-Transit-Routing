from collections import defaultdict
import pytest
import networkx as nx
from src.graph import Network,Graph,START,GOAL,Edge
from src.search import search,edge_cost
from src.route import find_route
from src.integrate import canonical,match,distance

def tiny():
    stops=[{'id':str(i),'name':str(i),'lat':21.,'lon':105.+i*.01} for i in range(4)]
    routes=[{'id':'A','code':'A','name':'A','mode':'bus','fare':10000,'fare_levels':None}, {'id':'B','code':'B','name':'B','mode':'bus','fare':5000,'fare_levels':None},{'id':'C','code':'C','name':'C','mode':'metro','fare':9000,'fare_levels':[9000,11000]}]
    schedule=[{'days':'1111111','start':0,'end':86400,'headway':120}]
    def p(r,s,t):return {'route':r,'dir':0,'headsign':'end','stops':s,'times':{k:t for k in ['AM','MD','PM']},'schedule':schedule}
    return Network({'schema':1,'stops':stops,'routes':routes,'patterns':[p(0,[0,3],[60]),p(1,[0,1,3],[200,200]),p(2,[0,2,3],[100,100])],'walks':[],'updated':'test'})

def test_time_and_fare():
    n=tiny();a,b=n.coords[0],n.coords[3]
    t=find_route(a,b,network=n,criterion='time');f=find_route(a,b,network=n,criterion='fare')
    assert t['total_time']==2 and t['total_fare']==10000
    assert f['total_fare']==5000 and f['total_time']>t['total_time']
    assert t['num_transfers']==0 and t['num_stops']==1

def test_metro_incremental():
    n=tiny();r=find_route(n.coords[0],n.coords[3],network=n,mode='metro')
    assert r['found'] and r['total_fare']==11000 and r['fare_estimated'] and r['num_stops']==2

def test_unknown_fare_not_free():
    n=tiny();n.routes[0]['fare']=None
    r=find_route(n.coords[0],n.coords[3],network=n,criterion='time');assert r['total_fare'] is None
    r=find_route(n.coords[0],n.coords[3],network=n,criterion='fare');assert r['total_fare']==5000

def test_no_nearby():
    n=tiny();r=find_route((0,0),n.coords[3],network=n);assert not r['found'] and r['status']=='no_nearby_stop'

def test_bfs_ids_agree():
    n=tiny();a,b=n.coords[0],n.coords[3];x=find_route(a,b,algorithm='bfs',network=n);y=find_route(a,b,algorithm='ids',network=n,max_depth=12)
    assert x['found'] and y['found'] and x['graph_steps']==y['graph_steps']

def test_ids_limit():
    n=tiny();r=find_route(n.coords[0],n.coords[3],algorithm='ids',network=n,max_expanded=1);assert r['status']=='limit' and not r['found']

def test_ucs_goal_on_pop():
    class G:
        def successors(self,s):return {START:[Edge(GOAL,'ride',ride=100),Edge((9,),'ride',ride=1)],(9,):[Edge(GOAL,'ride',ride=1)]}.get(s,[])
    r=search(G());assert sum(e.ride for e in r['edges'])==2

def test_against_networkx():
    n=tiny();g=Graph(n,n.coords[0],n.coords[3]);oracle=nx.DiGraph();todo=[START];seen={START}
    while todo:
        s=todo.pop()
        for e in g.successors(s):
            w=edge_cost(e,'time',(1,5,1))[0]
            if not oracle.has_edge(s,e.target) or oracle[s][e.target]['weight']>w:oracle.add_edge(s,e.target,weight=w)
            if e.target not in seen:seen.add(e.target);todo.append(e.target)
    r=search(g);assert sum(e.seconds/60 for e in r['edges'])==pytest.approx(nx.shortest_path_length(oracle,START,GOAL,weight='weight'))

def test_match_direction_and_code():
    a,b=(21,105),(21.01,105)
    idx={'1':[(a,b,100,'01_1',4,'a','b')]}
    assert canonical('01')=='1' and match(idx,'01',a,b)[1]==100
    assert match(idx,'01',b,a) is None and match(idx,'02',a,b) is None

def test_invalid_weights():
    n=tiny()
    with pytest.raises(ValueError):find_route(n.coords[0],n.coords[3],network=n,weights=(-1,1,1))

def test_real_network_if_built():
    from pathlib import Path
    path=Path(__file__).resolve().parents[1]/'data/processed/network.json'
    if not path.exists():pytest.skip('Run src.integrate with the raw datasets first')
    n=Network.load(path)
    r=find_route((21.028157,105.827221),(20.949796,105.748407),mode='metro',network=n)
    assert r['found'] and r['num_transfers']==0 and any(s['mode']=='metro' for s in r['segments'])
    assert all(s['mode'] in ('metro','walk') for s in r['segments'])
    assert r['total_fare']==19000 and r['fare_estimated']

def test_transfer_and_walk():
    n=tiny()
    # Two disconnected vehicle legs, connected by an explicit pedestrian edge.
    n.patterns=[{**n.patterns[0],'stops':[0,1],'times':{k:[60] for k in ('AM','MD','PM')}},{**n.patterns[1],'stops':[2,3],'times':{k:[120] for k in ('AM','MD','PM')}}]
    n=Network({**n.data,'patterns':n.patterns,'walks':[[1,2,180,0]]})
    r=find_route(n.coords[0],n.coords[3],network=n)
    assert r['found'] and r['num_transfers']==1 and r['total_fare']==15000
    assert r['ride_time']==3 and r['wait_time']==2 and r['walk_time']==3 and r['total_time']==8

def test_schedule_day_and_mode():
    n=tiny()
    n.patterns[0]['schedule']=[{'days':'1111100','start':0,'end':86400,'headway':120}]
    r=find_route(n.coords[0],n.coords[3],network=n,day=6,mode='bus')
    assert r['found'] and r['total_fare']==5000

def test_combined_cost():
    n=tiny();r=find_route(n.coords[0],n.coords[3],network=n,criterion='combined',weights=(0,0,1))
    assert r['found'] and r['total_cost']==5 and r['total_fare']==5000
