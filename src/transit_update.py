"""Stage, verify and activate a newer public toidi-data snapshot; never overwrite raw sources.
Run with the web server stopped. A restart loads the new immutable network.
"""
import argparse, hashlib, json, re, shutil, tempfile, os
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,urlopen
from .integrate import build, ROOT
from .graph import Network
from .route import find_route

REPO='mittohoa/toidi-data'
API=f'https://api.github.com/repos/{REPO}/releases?per_page=20'
TAG=re.compile(r'data-\d{8}-\d{4}')

def fetch(url,limit=20_000_000):
    with urlopen(Request(url,headers={'User-Agent':'HanoiTransitAcademic/2.8.3','Accept':'application/vnd.github+json' if 'api.github.com' in url else '*/*'}),timeout=30) as f:
        data=f.read(limit+1)
    if len(data)>limit:raise ValueError('File exceeds size limit')
    return data

def latest_release(rows):
    valid=[]
    for row in rows:
        tag=row.get('tag_name','')
        if not TAG.fullmatch(tag) or row.get('draft') or row.get('prerelease'):continue
        assets={a['name']:a for a in row.get('assets',[])}
        if {'manifest.json','hanoi-transit.json.gz'}<=assets.keys():valid.append((tag,assets))
    if not valid:raise ValueError('No compatible release found')
    return max(valid,key=lambda x:x[0])

def checked_assets(tag,assets,get=fetch):
    base=f'https://github.com/{REPO}/releases/download/{tag}/'
    for name in ('manifest.json','hanoi-transit.json.gz'):
        if assets[name].get('browser_download_url')!=base+name:raise ValueError('Unexpected release asset URL')
    manifest=get(base+'manifest.json');m=json.loads(manifest)
    if m.get('tag')!=tag:raise ValueError('Manifest tag mismatch')
    info=m['cities']['hanoi']['files']['transit'];data=get(base+'hanoi-transit.json.gz')
    if info.get('path')!='hanoi-transit.json.gz' or info.get('url')!=base+'hanoi-transit.json.gz' or info.get('bytes')!=len(data) or hashlib.sha256(data).hexdigest()!=info.get('sha256'):raise ValueError('Transit asset hash/size mismatch')
    return manifest,data

def diff(old,new):
    def routes(n):return {str(r['id']):r for r in n.routes}
    a,b=routes(old),routes(new)
    def patterns(n):
        d={}
        for p in n.patterns:
            d.setdefault(str(n.routes[p['route']]['id']),[]).append((p['dir'],[n.stops[i]['id'] for i in p['stops']],p['schedule'],p['times']))
        return d
    x,y=patterns(old),patterns(new)
    return {'old_tag':old.data.get('manifest_tag'),'new_tag':new.data.get('manifest_tag'),'old_stops':len(old.stops),'new_stops':len(new.stops),'old_routes':len(a),'new_routes':len(b),'added':sorted(b.keys()-a.keys()),'removed':sorted(a.keys()-b.keys()),'changed_routes':sorted(k for k in a.keys()&b.keys() if a[k]!=b[k] or x.get(k)!=y.get(k)),'fare_changes':sorted(k for k in a.keys()&b.keys() if (a[k].get('fare'),a[k].get('fare_levels'))!=(b[k].get('fare'),b[k].get('fare_levels')))}

def validate_candidate(old,new):
    if len(new.stops)<.8*len(old.stops) or len(new.routes)<.8*len(old.routes):raise ValueError('Network shrank by over 20%; manual review required')
    if not any(r['mode']=='metro' for r in new.routes):raise ValueError('Missing metro network')
    for p in new.patterns:
        if not p['schedule'] or any(len(t)!=len(p['stops'])-1 or any(not 0<v<86400 for v in t) for t in p['times'].values()):raise ValueError('Invalid durations/schedule')
    # Regression: two representative metro corridors must stay connected.
    for a,b in [('Ga Cát Linh','Ga Yên Nghĩa'),('Ga Nhổn','Ga Cầu Giấy')]:
        pts={s['name']:(s['lat'],s['lon']) for s in new.stops}
        if a not in pts or b not in pts or not find_route(pts[a],pts[b],network=new,mode='metro')['found']:raise ValueError('Metro regression: '+a+' -> '+b)

def atomic_copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True);tmp=dst.with_suffix(dst.suffix+'.part');shutil.copyfile(src,tmp);os.replace(tmp,dst)

def active_raw(root=ROOT):
    path=root/'data/processed/network.json'
    if path.exists():
        tag=Network.load(path).data.get('manifest_tag','')
        if isinstance(tag,str) and TAG.fullmatch(tag):
            staged=root/'data/updates'/tag/'raw'
            if staged.is_dir():return staged
    return root/'data/raw'

def update(root=ROOT,apply=False,get=fetch):
    root=Path(root);target=root/'data/processed/network.json';old=Network.load(target)
    tag,assets=latest_release(json.loads(get(API)))
    if tag<=str(old.data.get('manifest_tag') or ''):return {'status':'up_to_date','tag':tag}
    if not apply:return {'status':'available','tag':tag,'current':old.data.get('manifest_tag')}
    manifest,data=checked_assets(tag,assets,get);updates=root/'data/updates';updates.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=updates) as d:
        stage=Path(d);raw=stage/'raw';shutil.copytree(root/'data/raw',raw)
        (raw/'manifest.json').write_bytes(manifest);(raw/'hanoi-transit.json.gz').write_bytes(data)
        build(raw,stage/'network.json',stage/'integration_report.json');new=Network.load(stage/'network.json');validate_candidate(old,new)
        report=diff(old,new);report['status']='applied';report['checked_at']=datetime.now(timezone.utc).isoformat()
        dest=updates/tag
        if dest.exists():raise ValueError('Snapshot already staged; review before overwriting')
        (stage/'update_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        shutil.copytree(stage,dest);atomic_copy(target,updates/'previous-network.json');atomic_copy(dest/'network.json',target)
        return report

def rollback(root=ROOT):
    root=Path(root);prev=root/'data/updates/previous-network.json';target=root/'data/processed/network.json';Network.load(prev);atomic_copy(prev,target);return {'status':'rolled_back','tag':Network.load(target).data.get('manifest_tag')}

def main():
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group();g.add_argument('--apply',action='store_true');g.add_argument('--rollback',action='store_true');a=p.parse_args()
    try:r=rollback() if a.rollback else update(apply=a.apply);print(json.dumps(r,ensure_ascii=False,indent=2))
    except Exception as e:print('Update failed:',str(e));return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
