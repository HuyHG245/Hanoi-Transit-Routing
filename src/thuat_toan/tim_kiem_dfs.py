"""DFS: LIFO."""
from collections import deque
from ..graph import START, GOAL
from .dung_chung import ThongKe, truy_vet

def tim_kiem_dfs(do_thi, gioi_han_mo_rong):
    thong_ke=ThongKe();cha={};da_thay={START}
    ngan_xep=deque([START])
    while ngan_xep:
        trang_thai=ngan_xep.pop()
        if trang_thai==GOAL:return thong_ke.ket_qua(truy_vet(cha,trang_thai),'found')
        if thong_ke.mo_rong>=gioi_han_mo_rong:return thong_ke.ket_qua(None,'limit')
        thong_ke.mo_rong+=1
        for canh in do_thi.successors(trang_thai):
            thong_ke.sinh+=1;ke=canh.target
            if ke in da_thay:continue
            da_thay.add(ke);cha[ke]=(trang_thai,canh);ngan_xep.append(ke)
        thong_ke.frontier_max=max(thong_ke.frontier_max,len(ngan_xep))
    return thong_ke.ket_qua(None,'unreachable')
