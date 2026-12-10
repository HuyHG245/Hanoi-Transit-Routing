"""Uninformed search algorithms implemented without a routing library."""
from collections import deque
from heapq import heappush,heappop
from itertools import count
from time import perf_counter
from math import isfinite
from .graph import START,GOAL

CRITERIA=('time','fare','transfers','stops','combined')

def edge_cost(e,criterion,weights):
    # Lexicographic ties: exact primary objective, then time (not weighted approximation).
    t=e.seconds/60
    if criterion=='time':return (t,e.transfers)
    if criterion=='fare':return None if e.fare is None else (e.fare,t)
    if criterion=='transfers':return (e.transfers,t)
    if criterion=='stops':return (e.stops,t)
    if criterion=='combined':
        wt,wx,wf=weights
        if wf>0 and e.fare is None:return None
        return (wt*t+wx*e.transfers+wf*(e.fare or 0)/1000,t)
    raise ValueError('Unknown criterion')

def search(graph,algorithm='ucs',criterion='time',weights=(1,5,1),max_depth=30,max_expanded=100000):
    if algorithm not in ('ucs','bfs','dfs','ids'):raise ValueError('Unknown algorithm')
    if criterion not in CRITERIA:raise ValueError('Unknown criterion')
    if len(weights)!=3 or any(not isfinite(w) or w<0 for w in weights) or not any(weights):raise ValueError('Weights must be nonnegative with at least one positive')
    if max_expanded<1 or not 0<=max_depth<=200:raise ValueError('Invalid search limit')
    timed=hasattr(graph,'successors_at')
    if timed and (algorithm!='ucs' or criterion!='time'):raise ValueError('Schedule routing requires UCS time')
    start=perf_counter();expanded=generated=0;peak=1;reason='unreachable';result=None
    def finish(edges,reason):
        return {'found':edges is not None,'edges':edges or [],'status':reason,'nodes_expanded':expanded,'nodes_generated':generated,'max_frontier':peak,'runtime_ms':round((perf_counter()-start)*1000,3)}
    def reconstruct(parent,state):
        path=[]
        while state!=START:
            state,e=parent[state];path.append(e)
        return list(reversed(path))
    if algorithm=='ids':
        # Path-local cycle detection; distinguish exhausted search, depth cutoff, work limit.
        path=[];onpath={START}
        def dls(s,depth):
            nonlocal expanded,generated,peak
            if s==GOAL:return 'found'
            if expanded>=max_expanded:return 'limit'
            if depth==0:return 'cutoff'
            expanded+=1;cut=False
            for e in graph.successors(s):
                generated+=1
                if e.target in onpath:continue
                onpath.add(e.target);path.append(e);peak=max(peak,len(path)+1)
                status=dls(e.target,depth-1)
                if status=='found':return status
                path.pop();onpath.remove(e.target)
                if status=='limit':return status
                if status=='cutoff':cut=True
            return 'cutoff' if cut else 'unreachable'
        for depth in range(max_depth+1):
            reason=dls(START,depth)
            if reason=='found':return finish(list(path),'found')
            if reason!='cutoff':return finish(None,reason)
        return finish(None,'depth_limit')
    parent={};closed=set();best={START:(0,0)};serial=count()
    if algorithm=='ucs':frontier=[((0,0),next(serial),START)]
    else:frontier=deque([START]);seen={START}
    while frontier:
        if algorithm=='ucs':
            g,_,s=heappop(frontier)
            if s in closed or best.get(s)!=g:continue
        else:s=frontier.popleft() if algorithm=='bfs' else frontier.pop()
        if s==GOAL:return finish(reconstruct(parent,s),'found')
        if expanded>=max_expanded:return finish(None,'limit')
        expanded+=1;closed.add(s)
        for e in (graph.successors_at(s,g[0]*60) if timed else graph.successors(s)):
            generated+=1;v=e.target
            if algorithm=='ucs':
                c=edge_cost(e,criterion,weights)
                if c is None or v in closed:continue
                ng=(g[0]+c[0],g[1]+c[1])
                if ng>=best.get(v,(float('inf'),float('inf'))):continue
                best[v]=ng;parent[v]=(s,e);heappush(frontier,(ng,next(serial),v))
            else:
                if v in seen:continue
                seen.add(v);parent[v]=(s,e);frontier.append(v)
        peak=max(peak,len(frontier))
    return finish(result,reason)
