"""Thong ke, truy vet va ham chi phi dung chung."""
from time import perf_counter
from ..graph import START
class ThongKe:
    def __init__(self):
        self.bat_dau=perf_counter();self.mo_rong=0;self.sinh=0;self.frontier_max=1
    def ket_qua(self,duong_di,trang_thai):
        return {'found':duong_di is not None,'edges':duong_di or [],'status':trang_thai,'nodes_expanded':self.mo_rong,'nodes_generated':self.sinh,'max_frontier':self.frontier_max,'runtime_ms':round((perf_counter()-self.bat_dau)*1000,3)}
def truy_vet(cha,trang_thai):
    duong_di=[]
    while trang_thai!=START:
        trang_thai,canh=cha[trang_thai];duong_di.append(canh)
    return list(reversed(duong_di))

CRITERIA=('time','fare','transfers','stops','combined')

def chi_phi_canh(e,criterion,weights):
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

