"""Frequency-derived hypothetical trips, never observed vehicle positions."""
from bisect import bisect_left, bisect_right
from datetime import datetime, timedelta, timezone
from itertools import accumulate
import math
from .geometry import leg_geometry, length_m
from .integrate import distance
from .providers import ProviderError

DAY=86400
VN=timezone(timedelta(hours=7))
def local_clock(now=None):
    now=now or datetime.now(VN)
    if now.tzinfo is None: raise ValueError('Timezone required')
    now=now.astimezone(VN)
    return now.weekday(),now.hour*3600+now.minute*60+now.second

def period_for(sec):
    hour=(sec%DAY)/3600
    return 'AM' if hour<10 else 'MD' if hour<15 else 'PM'

class Timetable:
    """Fixed travel-time snapshot, service windows interpreted as terminal departures.
    The headway phase starts at each window start; no trip IDs from an operator.
    """
    def __init__(self,pattern,period,day,durations=None):
        if not 0<=day<=6: raise ValueError('Invalid weekday')
        self.durations=tuple(pattern['times'][period] if durations is None else durations)
        if len(self.durations)!=len(pattern['stops'])-1 or any(not math.isfinite(t) or t<=0 for t in self.durations):raise ValueError('Invalid travel durations')
        self.offsets=(0,*accumulate(self.durations))
        departures=set()
        # Include overnight journeys and next-day departures; service day, not calendar day of arrival.
        for shift in (-2,-1,0,1,2):
            for s in pattern['schedule']:
                if s['days'][(day+shift)%7]!='1':continue
                start,end,head=(s[k] for k in ('start','end','headway'))
                if not all(isinstance(x,int) for x in (start,end,head)) or not 0<=start<=end<=2*DAY or head<=0:raise ValueError('Invalid schedule')
                departures.update(range(start+shift*DAY,end+shift*DAY+1,head))
        self.departures=sorted(departures)
    def next_arrivals(self,index,clock,limit=3,horizon=DAY):
        offset=self.offsets[index];start=bisect_left(self.departures,clock-offset-1e-7)
        return [(d,d+offset) for d in self.departures[start:start+limit] if d+offset<=clock+horizon]
    def active(self,clock):
        a=bisect_right(self.departures,clock-self.offsets[-1]);b=bisect_right(self.departures,clock)
        for d in self.departures[a:b]:
            elapsed=clock-d;i=min(len(self.durations)-1,bisect_right(self.offsets,elapsed)-1)
            yield d,i,(elapsed-self.offsets[i])/self.durations[i]

def interpolate(coords,fraction):
    fraction=max(0,min(1,fraction));lens=[distance(a,b) for a,b in zip(coords,coords[1:])];total=sum(lens)
    if not total:return coords[0]
    remaining=total*fraction
    for a,b,l in zip(coords,coords[1:],lens):
        if l and remaining<=l:
            q=remaining/l;return a[0]+q*(b[0]-a[0]),a[1]+q*(b[1]-a[1])
        remaining-=l
    return coords[-1]

def estimate_pattern(network,k,index,day,clock,period,durations=None,limit=3):
    p=network.patterns[k];table=Timetable(p,period,day,durations)
    if not 0<=index<len(p['stops']):raise ValueError('Invalid stop index')
    vehicles=[]
    for d,i,f in table.active(clock):
        coords,source=leg_geometry(network,k,i,i+1);lat,lon=interpolate(coords,f)
        vehicles.append({'id':f'est-{k}-{d}','departure_seconds':d,'lat':lat,'lon':lon,'next_index':i+1,'fraction':round(f,3),'geometry_source':source})
    arrivals=[{'departure_seconds':d,'arrival_seconds':round(a,2),'wait_seconds':round(max(0,a-clock),2),'id':f'est-{k}-{d}'} for d,a in table.next_arrivals(index,clock,limit)]
    return {'pattern':k,'stop_index':index,'clock_seconds':clock,'day':day,'period':period,'vehicles':vehicles,'arrivals':arrivals,'source':'schedule_model','observed':False,'can_board':index<len(p['stops'])-1,'note':'Chuyến và vị trí giả định theo tần suất; không phải GPS xe thật. Không biết xe xuất phát muộn hoặc hủy chuyến.'}

def sample_pattern(network,k,period,provider,budget=6):
    # Explicit sampling only. No network calls during ordinary refresh.
    from .smart_routing import factor_for
    p=network.patterns[k];r=network.routes[p['route']];dur=list(p['times'][period]);meta={'sampled':0,'matched':0,'status':'baseline','note':'Chưa có hiệu chỉnh giao thông.'}
    if r['mode']!='bus' or str(r['code']).upper().startswith('BRT'):
        meta['note']='Không áp dụng giao thông đường bộ cho tuyến này.';return dur,meta
    if not provider.key:meta['note']='Chưa có TomTom API key; dùng lịch nguồn.';return dur,meta
    count=min(budget,len(dur))
    for i in sorted({int((j+.5)*len(dur)/count) for j in range(count)}):
        coords,source=leg_geometry(network,k,i,i+1)
        if source!='source_shape' or len(coords)<2:continue
        j=(len(coords)-1)//2;a,b=coords[j:j+2];mid=((a[0]+b[0])/2,(a[1]+b[1])/2);meta['sampled']+=1
        try:f=factor_for(provider.flow(mid),a,b,mid)
        except ProviderError as exc:meta['note']=str(exc);break
        if f is not None:dur[i]*=f;meta['matched']+=1
    if meta['matched']:meta.update(status='partial_live',note='Chỉ hiệu chỉnh đoạn có mẫu phù hợp; không phải ETA GPS xe.')
    return dur,meta
