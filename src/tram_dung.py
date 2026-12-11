"""Tra cuu tuyen qua diem dung theo ID, khong ghep nham hai ben duong."""
from collections import defaultdict
from .vehicle_schedule import Timetable,local_clock,period_for

class DanhMucTram:
    def __init__(self,mang):
        self.mang=mang;self.theo_id={s['id']:i for i,s in enumerate(mang.stops)}
        self.qua_tram=defaultdict(list)
        for k,p in enumerate(mang.patterns):
            for i,idx in enumerate(p['stops']):self.qua_tram[idx].append((k,i))
    def cac_tuyen_qua_tram(self,ma_tram):
        if ma_tram not in self.theo_id:raise ValueError('Không tìm thấy điểm dừng.')
        idx=self.theo_id[ma_tram];day,clock=local_clock();period=period_for(clock);ket_qua=[];seen=set()
        for k,i in self.qua_tram[idx]:
            p=self.mang.patterns[k];r=self.mang.routes[p['route']]
            end=i==len(p['stops'])-1
            key=(r['id'],p['dir'],p.get('headsign'),end)
            if key in seen:continue
            seen.add(key)
            arrivals=[] if end else Timetable(p,period,day).next_arrivals(i,clock,3,horizon=7200)
            ket_qua.append({'code':r['code'],'name':r['name'],'mode':r['mode'],'headsign':p.get('headsign',''),'direction':p['dir'],'terminal_only':end,'arrivals_min':[round(max(0,a-clock)/60) for _,a in arrivals]})
        ket_qua.sort(key=lambda r:(r['mode'],r['code'],r['direction']))
        return {'stop':self.mang.stops[idx],'routes':ket_qua,'source':'schedule_model','observed':False}
