"""IDS: tang dan gioi han do sau, chong chu trinh tren duong hien tai."""
from ..graph import START, GOAL
from .dung_chung import ThongKe

def tim_kiem_ids(do_thi, do_sau_toi_da, gioi_han_mo_rong):
    thong_ke=ThongKe();duong_di=[];tren_duong={START}
    def tim_kiem_gioi_han(trang_thai, do_sau):
        if trang_thai==GOAL:return 'found'
        if thong_ke.mo_rong>=gioi_han_mo_rong:return 'limit'
        if do_sau==0:return 'cutoff'
        thong_ke.mo_rong+=1;cat=False
        for canh in do_thi.successors(trang_thai):
            thong_ke.sinh+=1;ke=canh.target
            if ke in tren_duong:continue
            tren_duong.add(ke);duong_di.append(canh)
            thong_ke.frontier_max=max(thong_ke.frontier_max,len(duong_di)+1)
            trang_thai_con=tim_kiem_gioi_han(ke,do_sau-1)
            if trang_thai_con=='found':return trang_thai_con
            duong_di.pop();tren_duong.remove(ke)
            if trang_thai_con=='limit':return trang_thai_con
            if trang_thai_con=='cutoff':cat=True
        return 'cutoff' if cat else 'unreachable'
    for do_sau in range(do_sau_toi_da+1):
        ket_qua=tim_kiem_gioi_han(START,do_sau)
        if ket_qua=='found':return thong_ke.ket_qua(list(duong_di),'found')
        if ket_qua!='cutoff':return thong_ke.ket_qua(None,ket_qua)
    return thong_ke.ket_qua(None,'depth_limit')
