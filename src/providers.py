"""Optional TomTom integration. Keys stay server-side; no implicit paid calls."""
import os, json, math, threading, time
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
from .integrate import distance

ROOT=Path(__file__).resolve().parents[1]

def key_from_env():
    key=os.environ.get('TOMTOM_API_KEY','').strip()
    if key and key not in ('YOUR_API_KEY','API_KEY_CUA_BAN'):return key
    path=ROOT/'.env'
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if line.strip().startswith('TOMTOM_API_KEY='):
                return line.split('=',1)[1].strip().strip('"\'')
    return ''

class ProviderError(RuntimeError):pass

class TomTom:
    def __init__(self,key=None,transport=None):
        self.key=key_from_env() if key is None else key
        self.transport=transport or self._http
        self.lock=threading.Lock();self.search_lock=threading.Lock();self.cache={};self.calls={'search':0,'traffic':0,'incidents':0,'reverse':0,'walking':0};self.day=time.strftime('%Y-%m-%d',time.gmtime())
    def _http(self,path,params):
        url='https://api.tomtom.com'+path+'?'+urlencode({**params,'key':self.key})
        try:
            with urlopen(url,timeout=4) as response:return json.load(response)
        except HTTPError as e:raise ProviderError(f'TomTom HTTP {e.code}') from None
        except (URLError,TimeoutError,ValueError,OSError):raise ProviderError('TomTom không phản hồi hoặc dữ liệu không hợp lệ') from None
    def request(self,kind,path,params,cache_key,ttl,*,automatic=False):
        if not self.key:raise ProviderError('Chưa cấu hình TOMTOM_API_KEY')
        with self.lock:
            day=time.strftime('%Y-%m-%d',time.gmtime())
            if day!=self.day:self.day=day;self.calls={'search':0,'traffic':0,'incidents':0,'reverse':0,'walking':0};self.cache.clear()
            now=time.monotonic();self.cache={k:v for k,v in self.cache.items() if v[0]>now}
            if cache_key in self.cache:return self.cache[cache_key][1]
            # local per-process guard, NOT provider account quota
            if kind=='search' and automatic and self.calls[kind]>=40:raise ProviderError('Đã hết lượt gợi ý tự động; dùng nút Tìm địa điểm (còn hạn mức thủ công nếu chưa hết 50 lượt).')
            if self.calls[kind]>={'search':50,'traffic':120,'incidents':30,'reverse':40,'walking':20}[kind]:raise ProviderError('Đã chạm giới hạn gọi API cục bộ trong ngày')
            self.calls[kind]+=1
        data=self.transport(path,params)
        if not isinstance(data,dict):raise ProviderError('Phản hồi không hợp lệ')
        with self.lock:self.cache[cache_key]=(time.monotonic()+ttl,data)
        return data
    def places(self,q,near=None,*,automatic=False):
        q=' '.join(q.split())
        if not (4 if automatic else 2)<=len(q)<=120:raise ValueError('Tên địa điểm cần 4–120 ký tự khi gợi ý tự động, 2–120 khi tìm thủ công')
        # Coarse location bias only; do not forward precise device GPS to Search.
        near=near if near and 20.5<=near[0]<=21.5 and 105<=near[1]<=106.5 else (21.028,105.82)
        near=tuple(round(v,2) for v in near)
        params={'countrySet':'VN','limit':8,'lat':near[0],'lon':near[1],'radius':50000,'language':'vi-VN','typeahead':'true' if automatic else 'false'}
        # Serialize place requests so identical concurrent queries share the cache.
        # A busy provider must not block all HTTP server workers indefinitely.
        if not self.search_lock.acquire(timeout=5):raise ProviderError('Tìm địa điểm đang bận; thử lại sau.')
        try:
            data=self.request('search','/search/2/search/'+quote(q,safe='')+'.json',params,('search',q.casefold(),near,automatic),180,automatic=automatic)
        finally:self.search_lock.release()
        rows=data.get('results')
        if not isinstance(rows,list):raise ProviderError('TomTom Search: phản hồi không hợp lệ')
        result=[];seen=set()
        for x in rows:
            if not isinstance(x,dict):continue
            p=x.get('position');address=x.get('address');poi=x.get('poi')
            p=p if isinstance(p,dict) else {};address=address if isinstance(address,dict) else {};poi=poi if isinstance(poi,dict) else {}
            lat,lon=p.get('lat'),p.get('lon');addr=address.get('freeformAddress') or '';name=poi.get('name') or addr
            if not isinstance(name,str) or not name.strip() or not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)) or not (20.5<=lat<=21.5 and 105.0<=lon<=106.5):continue
            name=name.strip()[:300];addr=addr[:300] if isinstance(addr,str) else ''
            k=(name.casefold(),round(lat,5),round(lon,5))
            if k in seen:continue
            seen.add(k)
            result.append({'id':str(x.get('id','')),'name':name,'address':addr,'lat':lat,'lon':lon,'kind':'place','place_type':str(x.get('type',''))[:50],'source':'TomTom'})
            if len(result)>=8:break
        return result
    def flow(self,p):
        data=self.request('traffic','/traffic/services/4/flowSegmentData/absolute/10/json',{'point':f'{p[0]:.6f},{p[1]:.6f}','unit':'KMPH'},('flow',round(p[0],5),round(p[1],5)),90)
        flow=data.get('flowSegmentData',{})
        if not isinstance(flow,dict):raise ProviderError('TomTom Traffic Flow: phản hồi không đúng cấu trúc')
        return flow

    def incidents(self,bbox):
        """Current incidents in a bounded Hanoi viewport, longitude/latitude order."""
        try: west,south,east,north=map(float,bbox)
        except (TypeError,ValueError):raise ValueError('Invalid bounding box') from None
        if not (105<=west<east<=106.5 and 20.5<=south<north<=21.5 and east-west<=.6 and north-south<=.6):
            raise ValueError('Thu phóng bản đồ vào khu vực Hà Nội (khung tối đa 0,6 độ).')
        bounds=tuple(round(v,4) for v in (west,south,east,north))
        data=self.request('incidents','/traffic/services/5/incidentDetails',{
            'bbox':','.join(map(str,bounds)), 'language':'en-GB','timeValidityFilter':'present',
            'fields':'{incidents{type,geometry{type,coordinates},properties{id,iconCategory,magnitudeOfDelay,events{description},from,to,delay,length}}}'
        },('incidents',bounds),60)
        if not isinstance(data.get('incidents'),list):raise ProviderError('TomTom Incident Details: phản hồi không đúng cấu trúc')
        from .traffic_diagnostics import normalize_incidents
        return normalize_incidents(data['incidents'])

    def reverse(self,lat,lon):
        if not (math.isfinite(lat) and math.isfinite(lon) and -90<=lat<=90 and -180<=lon<=180):raise ValueError('Tọa độ không hợp lệ')
        # No coordinate caching for this personal-location operation.
        data=self.request('reverse',f'/search/2/reverseGeocode/{lat:.6f},{lon:.6f}.json',{'radius':100},('reverse',lat,lon),0)
        rows=data.get('addresses')
        if not isinstance(rows,list):raise ProviderError('Reverse Geocoding: phản hồi không hợp lệ')
        for row in rows:
            if not isinstance(row,dict) or not isinstance(row.get('address'),dict):continue
            name=row['address'].get('freeformAddress')
            if isinstance(name,str) and name.strip():return name.strip()[:300]
        return None

    def walking(self, origin, destination):
        """Explicit pedestrian-only preview, never replaces the AI transit search."""
        from .route import _point
        a,b=_point(origin),_point(destination)
        if not all(20.5<=p[0]<=21.5 and 105<=p[1]<=106.5 for p in (a,b)) or distance(a,b)>5000:
            raise ValueError('Chặng đi bộ phải trong vùng Hà Nội và không quá 5 km đường thẳng.')
        if distance(a,b)<1:return {'points':[{'lat':p[0],'lon':p[1]} for p in (a,b)],'distance_m':0,'seconds':0,'source':'same_point'}
        path=f'/routing/1/calculateRoute/{a[0]:.6f},{a[1]:.6f}:{b[0]:.6f},{b[1]:.6f}/json'
        data=self.request('walking',path,{'travelMode':'pedestrian','traffic':'false','routeRepresentation':'polyline','routeType':'fastest'},('walk',a,b),0)
        try:
            route=data['routes'][0]; summary=route['summary']
            points=[{'lat':float(p['latitude']),'lon':float(p['longitude'])} for l in route['legs'] for p in l['points']]
            length=float(summary['lengthInMeters']); seconds=float(summary['travelTimeInSeconds'])
            if not 2<=len(points)<=20000 or not all(math.isfinite(v) and v>=0 for v in (length,seconds)) or not all(20.5<=p['lat']<=21.5 and 105<=p['lon']<=106.5 for p in points):raise ValueError()
            return {'points':points,'distance_m':length,'seconds':seconds,'source':'TomTom_pedestrian'}
        except (KeyError,IndexError,TypeError,ValueError,OverflowError):raise ProviderError('Không có đường đi bộ hợp lệ.') from None
