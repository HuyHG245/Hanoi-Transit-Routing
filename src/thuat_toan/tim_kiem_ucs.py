"""UCS: hang doi uu tien theo chi phi tich luy."""
from heapq import heappush, heappop
from itertools import count
from ..graph import START, GOAL
from .dung_chung import ThongKe, truy_vet, chi_phi_canh

def tim_kiem_ucs(do_thi, tieu_chi, trong_so, gioi_han_mo_rong):
    thong_ke=ThongKe();cha={};da_dong=set();tot_nhat={START:(0,0)};thu_tu=count()
    hang_doi=[((0,0),next(thu_tu),START)]
    theo_lich=hasattr(do_thi,'successors_at')
    while hang_doi:
        chi_phi,_,trang_thai=heappop(hang_doi)
        if trang_thai in da_dong or tot_nhat.get(trang_thai)!=chi_phi:continue
        if trang_thai==GOAL:return thong_ke.ket_qua(truy_vet(cha,trang_thai),'found')
        if thong_ke.mo_rong>=gioi_han_mo_rong:return thong_ke.ket_qua(None,'limit')
        thong_ke.mo_rong+=1;da_dong.add(trang_thai)
        for canh in (do_thi.successors_at(trang_thai,chi_phi[0]*60) if theo_lich else do_thi.successors(trang_thai)):
            thong_ke.sinh+=1;ke=canh.target
            c=chi_phi_canh(canh,tieu_chi,trong_so)
            if c is None or ke in da_dong:continue
            moi=(chi_phi[0]+c[0],chi_phi[1]+c[1])
            if moi>=tot_nhat.get(ke,(float('inf'),float('inf'))):continue
            tot_nhat[ke]=moi;cha[ke]=(trang_thai,canh);heappush(hang_doi,(moi,next(thu_tu),ke))
        thong_ke.frontier_max=max(thong_ke.frontier_max,len(hang_doi))
    return thong_ke.ket_qua(None,'unreachable')
