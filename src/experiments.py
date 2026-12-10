"""Reproducible comparison on 20 pairs of real stop coordinates (not live observations)."""
from pathlib import Path
from collections import Counter
import csv,json,statistics
from .graph import Network
from .route import find_route
ROOT=Path(__file__).resolve().parents[1]
NAMES=['Ga Cát Linh','Ga Yên Nghĩa','Ga Nhổn','Ga Cầu Giấy','BX Mỹ Đình','BX Giáp Bát','BX Gia Lâm','Bờ Hồ','Ga Hà Đông','Ga Văn Quán','Ga Thái Hà','Ga Láng','Ga La Thành','Ga Phùng Khoang']
PAIRS=[(0,1),(2,3),(0,12),(10,11),(1,8),(4,5),(5,6),(6,7),(4,7),(7,1),(0,4),(2,5),(3,8),(6,9),(7,10),(11,13),(8,2),(12,7),(1,6),(3,4)]
def main():
    n=Network.load();points={s['name']:(s['lat'],s['lon']) for s in reversed(n.stops)};rows=[]
    configurations=[('ucs','time'),('ucs','fare'),('ucs','transfers'),('ucs','stops'),('bfs','time'),('dfs','time'),('ids','time')]
    for i,(a,b) in enumerate(PAIRS,1):
        for alg,crit in configurations:
            r=find_route(points[NAMES[a]],points[NAMES[b]],algorithm=alg,criterion=crit,network=n,period='MD',max_expanded=30000 if alg in ('ids','dfs') else 300000)
            keys=['status','found','total_time','total_fare','num_stops','num_transfers','graph_steps','nodes_expanded','nodes_generated','max_frontier','runtime_ms','total_cost']
            rows.append({'pair':i,'origin':NAMES[a],'destination':NAMES[b],'algorithm':alg,'criterion':crit,**{k:r.get(k) for k in keys}})
    out=ROOT/'outputs';out.mkdir(exist_ok=True);target=out/'benchmark.csv'
    with target.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=[]
    for alg,crit in configurations:
        group=[r for r in rows if r['algorithm']==alg and r['criterion']==crit];found=[r for r in group if r['found']];summary.append({'algorithm':alg,'criterion':crit,'queries':len(group),'found':len(found),'statuses':dict(Counter(r['status'] for r in group)),'median_runtime_ms':round(statistics.median(r['runtime_ms'] for r in group),3),'median_nodes_expanded':statistics.median(r['nodes_expanded'] for r in group),'median_journey_minutes_found':round(statistics.median(r['total_time'] for r in found),2) if found else None})
    (out/'benchmark_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2));return rows
if __name__=='__main__':main()
