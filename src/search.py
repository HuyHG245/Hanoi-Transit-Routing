"""Compatible entry point; dispatch to four algorithm modules."""
from math import isfinite
from .thuat_toan.dung_chung import CRITERIA, chi_phi_canh as edge_cost
from .thuat_toan.tim_kiem_bfs import tim_kiem_bfs
from .thuat_toan.tim_kiem_dfs import tim_kiem_dfs
from .thuat_toan.tim_kiem_ucs import tim_kiem_ucs
from .thuat_toan.tim_kiem_ids import tim_kiem_ids

def search(graph,algorithm='ucs',criterion='time',weights=(1,5,1),max_depth=30,max_expanded=100000):
    if algorithm not in ('ucs','bfs','dfs','ids'):raise ValueError('Unknown algorithm')
    if criterion not in CRITERIA:raise ValueError('Unknown criterion')
    if len(weights)!=3 or any(not isfinite(w) or w<0 for w in weights) or not any(weights):raise ValueError('Weights must be nonnegative with at least one positive')
    if max_expanded<1 or not 0<=max_depth<=200:raise ValueError('Invalid search limit')
    timed=hasattr(graph,'successors_at')
    if timed and (algorithm!='ucs' or criterion!='time'):raise ValueError('Schedule routing requires UCS time')
    if algorithm=='bfs':return tim_kiem_bfs(graph,max_expanded)
    if algorithm=='dfs':return tim_kiem_dfs(graph,max_expanded)
    if algorithm=='ids':return tim_kiem_ids(graph,max_depth,max_expanded)
    return tim_kiem_ucs(graph,criterion,weights,max_expanded)
