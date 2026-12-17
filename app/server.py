"""Local web UI, no extra package or external routing API required."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse,parse_qs
import argparse,json,unicodedata,webbrowser,copy,time,threading,os
from datetime import datetime,timezone,timedelta
from src.graph import Network
from src.route import find_route
from src.location_search import LocationIndex
from src.place_relevance import provider_query, ranked_places, catalog_places
from src.tram_dung import DanhMucTram
from src.providers import TomTom,ProviderError
from src.traffic_diagnostics import check_provider
from src.smart_routing import alternatives,live_routes
from src.geometry import leg_geometry
from src.followed_traffic import route_advisories
from src.traffic_diagnostics import HANOI_BOX
from src.journey_live import refresh_journey
from src.vehicle_schedule import local_clock,period_for,estimate_pattern,sample_pattern

ROOT=Path(__file__).resolve().parent
REMOTE=os.environ.get("HTR_REMOTE")=="1"

def normalize(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.lower().replace('đ','d')) if unicodedata.category(c)!='Mn')

def make_handler(network):
    index=LocationIndex(network); tram= DanhMucTram(network); provider=TomTom(); snapshots={}; snapshot_lock=threading.Lock(); slots=threading.BoundedSemaphore(3)
    class Handler(BaseHTTPRequestHandler):
        def log_request(self, code="-", size="-"):
            self.log_message("%s %s %s", self.command, urlparse(self.path).path, str(code))
        def send_data(self,data,status=200,ctype='application/json; charset=utf-8'):
            body=json.dumps(data,ensure_ascii=False,allow_nan=False).encode() if ctype.startswith('application/json') else data
            self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        def setup(self):
            self.request.settimeout(15)
            super().setup()
        def do_GET(self):
            u=urlparse(self.path)
            if u.path=='/':return self.send_data((ROOT/'index.html').read_bytes(),ctype='text/html; charset=utf-8')
            static={'/manifest.webmanifest':'application/manifest+json','/responsive.css':'text/css; charset=utf-8','/map-first.css':'text/css; charset=utf-8','/pwa.js':'text/javascript; charset=utf-8','/mobile-v3.js':'text/javascript; charset=utf-8','/nearby-v4.js':'text/javascript; charset=utf-8','/icon-192.png':'image/png','/icon-512.png':'image/png'}
            if u.path in static:return self.send_data((ROOT/u.path[1:]).read_bytes(),ctype=static[u.path])
            if u.path=='/api/meta':return self.send_data({'date':network.data['updated'],'stops':len(network.stops),'routes':len(network.routes),'route_list':[{'code':r['code'],'name':r['name'],'mode':r['mode']} for r in network.routes]})
            if u.path in ('/app-v2.js','/journey-core.js','/vehicle-v27.js','/vehicle-alert-core.js','/notification-sw.js','/traffic-v281.js','/journey-live.js','/location-core.js','/location-v283.js','/preferences-v283.js','/followed-traffic.js','/place-search.js','/map-select.js','/map-first.js'):return self.send_data((ROOT/u.path[1:]).read_bytes(),ctype='text/javascript; charset=utf-8')
            if u.path=='/api/config':return self.send_data({'tomtom_configured':bool(provider.key),'vehicle_live':False})
            if u.path=='/api/provider-check':
                if REMOTE:return self.send_data({'error':'Kiểm tra API chỉ dành cho quản trị viên cục bộ.'},403)
                if not provider.key:return self.send_data({'error':'Chưa cấu hình TOMTOM_API_KEY trong .env'},400)
                return self.send_data(check_provider(provider))
            params=parse_qs(u.query)
            if u.path=='/api/followed-traffic':
                try:
                    ids=params.get('id',[])
                    if not ids or len(ids)>len(network.routes) or any(len(i)>100 for i in ids):raise ValueError('Danh sách tuyến không hợp lệ')
                    rows=route_advisories(network,ids,provider.incidents(HANOI_BOX))
                    return self.send_data({'routes':rows,'bbox':HANOI_BOX,'checked_at':datetime.now(timezone.utc).isoformat(),'note':'Chỉ kiểm tra vùng trung tâm Hà Nội và tuyến có shape; sự cố gần tuyến không xác nhận ảnh hưởng hay chiều chạy.'})
                except (ValueError,ProviderError) as e:return self.send_data({'error':str(e)},400)
            if u.path=='/api/incidents':
                try:
                    bbox=params['bbox'][0].split(',');items=provider.incidents(bbox)
                    return self.send_data({'incidents':items,'source':'TomTom','checked_at':datetime.now(timezone.utc).isoformat(),'note':'Sự cố được trả về, không khẳng định đường khác thông thoáng.'})
                except (ValueError,KeyError,ProviderError) as e:return self.send_data({'error':str(e)},400)
            if u.path=='/api/stop-routes':
                try:return self.send_data(tram.cac_tuyen_qua_tram(params['id'][0]))
                except (KeyError,ValueError,IndexError) as e:return self.send_data({'error':'Điểm dừng không hợp lệ.'},400)
            if u.path=='/api/search':
                try:
                    q=params.get('q',[''])[0].strip();source=params.get('source',['all'])[0]
                    if source not in ('all','local','places') or not 2<=len(q)<=120:raise ValueError('Truy vấn tìm kiếm không hợp lệ.')
                    auto=params.get('auto',['0'])[0]=='1';near=None
                    if 'lat' in params and 'lon' in params:
                        lat,lon=float(params['lat'][0]),float(params['lon'][0])
                        if 20.5<=lat<=21.5 and 105<=lon<=106.5:near=(lat,lon)
                    local=index.search(q,near) if source!='places' else []
                    offline_places=catalog_places(q) if source!='places' else []
                    places=[];warning=None
                    if source!='local' and (not auto or len(q)>=4):
                        try:places=provider.places(provider_query(q).strip(),near,automatic=auto)
                        except (ProviderError,ValueError) as e:warning=str(e)
                        places=ranked_places(q,places)
                    return self.send_data({'stops':local,'places':places,'offline_places':offline_places,'warning':warning})
                except ValueError as e:return self.send_data({'error':str(e)},400)
            if u.path in ('/api/stops','/api/places'):
                try:
                    q=params.get('q',[''])[0][:120];near=None
                    if 'lat' in params and 'lon' in params:
                        lat,lon=float(params['lat'][0]),float(params['lon'][0]);near=(lat,lon) if -90<=lat<=90 and -180<=lon<=180 else None
                    return self.send_data(index.search(q,near) if u.path=='/api/stops' else provider.places(q,near))
                except (ValueError,ProviderError) as e:return self.send_data({'error':str(e)},400)
            if u.path=='/api/vehicles':
                try:
                    k=int(params['pattern'][0]);i=int(params['stop'][0])
                    if not 0<=k<len(network.patterns) or not 0<=i<len(network.patterns[k]['stops']):raise ValueError('Tuyến hoặc trạm không hợp lệ')
                    now=datetime.now(timezone(timedelta(hours=7)));day,clock=local_clock(now);period=period_for(clock);key=(k,period)
                    if params.get('refresh',['0'])[0]=='1':
                        dur,meta=sample_pattern(network,k,period,provider)
                        with snapshot_lock:snapshots[key]=(time.monotonic()+90,dur,meta)
                    with snapshot_lock:
                        cached=snapshots.get(key)
                        if cached and cached[0]<=time.monotonic():snapshots.pop(key,None);cached=None
                    use=params.get('traffic',['0'])[0]=='1' and cached is not None
                    result=estimate_pattern(network,k,i,day,clock,period,cached[1] if use else None)
                    midnight=now.replace(hour=0,minute=0,second=0,microsecond=0)
                    for a in result['arrivals']:a['trip_key']=f'{k}:{int(midnight.timestamp()+a["departure_seconds"])}'
                    result['traffic']=cached[2] if use else {'status':'baseline','sampled':0,'matched':0,'note':'Lịch nguồn; chưa có mẫu giao thông còn hiệu lực.'}
                    return self.send_data(result)
                except (ValueError,KeyError,IndexError,TypeError) as e:return self.send_data({'error':str(e)},400)
            if u.path=='/api/lines':
                q=normalize(params.get('q',[''])[0]);return self.send_data([{'index':i,**r} for i,r in enumerate(network.routes) if q in normalize(r['code']+' '+r['name'])])
            if u.path=='/api/line':
                try:
                    i=int(params['index'][0]);assert 0<=i<len(network.routes)
                    patterns=[]
                    for k,p in enumerate(network.patterns):
                        if p['route']!=i:continue
                        geometry,source=leg_geometry(network,k,0,len(p['stops'])-1)
                        patterns.append({'index':k,'dir':p['dir'],'headsign':p['headsign'],'stops':[network.stops[j] for j in p['stops']],'times':p['times'],'schedule':p['schedule'],'geometry':[{'lat':a,'lon':b} for a,b in geometry],'geometry_source':source})
                    return self.send_data({'route':network.routes[i],'patterns':patterns})
                except (AssertionError,ValueError,KeyError,IndexError):return self.send_data({'error':'Tuyến không hợp lệ'},400)
            self.send_data({'error':'Not found'},404)
        def do_POST(self):
            if not slots.acquire(blocking=False):return self.send_data({'error':'Máy chủ đang bận; thử lại sau.'},503)
            try:return self.handle_post()
            finally:slots.release()
        def handle_post(self):
            if self.path not in ('/api/route','/api/journey-refresh','/api/reverse','/api/nearby','/api/walking'):return self.send_data({'error':'Not found'},404)
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=16384:raise ValueError('Invalid request size')
                if self.headers.get('Content-Type','').split(';')[0]!='application/json' and REMOTE:raise ValueError('JSON required')
                req=json.loads(self.rfile.read(size))
                if not isinstance(req,dict):raise ValueError('Invalid request')
                if self.path=='/api/walking':return self.send_data(provider.walking(req['origin'],req['destination']))
                if self.path=='/api/nearby':
                    from src.arrival_planning import nearby_arrivals
                    return self.send_data(nearby_arrivals(network,req['point'],float(req.get('radius',500)),req.get('mode','all')))
                if self.path=='/api/reverse':return self.send_data({'address':provider.reverse(float(req['lat']),float(req['lon'])),'source':'TomTom'})
                if self.path=='/api/journey-refresh':return self.send_data(refresh_journey(network,provider,req))
                origin=req['origin'];dest=req['destination']
                kwargs=dict(period=req.get('period','MD'),day=int(req.get('day',0)),mode=req.get('mode','all'),walk_radius_m=float(req.get('radius',500)),weights=tuple(float(x) for x in req.get('weights',[1,5,1])),network=network)
                alg=req.get('algorithm','ucs');crit=req.get('criterion','time')
                traffic=None; requested_at=datetime.now(timezone.utc).isoformat()
                if req.get('depart_now'):
                    day,clock=local_clock();kwargs.update(period=period_for(clock),day=day,hour=clock/3600)
                if req.get('retime_candidates') and req.get('alternatives') and not req.get('compare') and not req.get('scenario'):
                    kwargs['retime']=True
                if req.get('schedule_aware'):
                    day,clock=local_clock();kwargs.update(period=period_for(clock),day=day,hour=clock/3600,schedule_aware=True)
                    if req.get('compare') or req.get('scenario'):raise ValueError('Chế độ lịch chạy chỉ hỗ trợ UCS nhanh nhất')
                    if req.get('live'):results,traffic=live_routes(origin,dest,kwargs,provider,'time')
                    else:results=alternatives(origin,dest,kwargs,'time') if req.get('alternatives') else [find_route(origin,dest,algorithm='ucs',criterion='time',**kwargs)]
                elif req.get('live'):
                    day,clock=local_clock();kwargs.update(period=period_for(clock),day=day,hour=clock/3600)
                    results,traffic=live_routes(origin,dest,kwargs,provider,crit)
                elif req.get('compare'):
                    results=[find_route(origin,dest,algorithm=a,criterion=crit,**kwargs) for a in ('ucs','bfs','dfs','ids')]
                elif req.get('alternatives'):
                    results=alternatives(origin,dest,kwargs,crit)
                else:results=[find_route(origin,dest,algorithm=alg,criterion=crit,**kwargs)]
                # Optional reproducible traffic scenario; no claim of live traffic.
                scenario=req.get('scenario')
                if scenario:
                    code=str(scenario['route']);factor=float(scenario['factor'])
                    if not 1<=factor<=3:raise ValueError('Traffic multiplier must be 1–3')
                    data=copy.deepcopy(network.data);changed=0
                    for p in data['patterns']:
                        r=data['routes'][p['route']]
                        if r['mode']=='bus' and r['code']==code and code!='BRT01':
                            for period in p['times']:p['times'][period]=[t*factor for t in p['times'][period]]
                            changed+=1
                    if not changed:raise ValueError('Choose a regular bus route for the scenario')
                    before=find_route(origin,dest,algorithm='ucs',criterion='time',**kwargs)
                    modified={**kwargs,'network':Network(data)}
                    after=find_route(origin,dest,algorithm='ucs',criterion='time',**modified)
                    results=[before,after];before['scenario_label']='Mạng gốc';after['scenario_label']=f'Mô phỏng tuyến {code} × {factor:g}'
                self.send_data({'results':results,'traffic':traffic,'computed_at':requested_at})
            except (ValueError,KeyError,TypeError,OverflowError,ProviderError) as e:self.send_data({'error':str(e)},400)
            except Exception as e:self.send_data({'error':'Routing failed' if REMOTE else f'Routing failed: {e}'},500)
    return Handler

def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);p.add_argument('--no-browser',action='store_true');p.add_argument('--host',default='127.0.0.1');a=p.parse_args()
    try:n=Network.load()
    except FileNotFoundError:raise SystemExit('Run python -m src.integrate first (raw data required).')
    server=ThreadingHTTPServer((a.host,a.port),make_handler(n));url=f'http://127.0.0.1:{a.port}'
    print('Hanoi Transit Routing:',url,flush=True)
    if not a.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
