from test_routing import tiny
from src.smart_routing import alternatives,rank_key,signature
from src.route import find_route
from src.graph import Network


def test_rank_all_criteria():
    n=tiny(); a,b=n.coords[0],n.coords[3]
    for c in ('time','fare','transfers','stops','combined'):
        results=alternatives(a,b,{'network':n},c)
        expected=find_route(a,b,network=n,criterion=c)
        assert signature(results[0])==signature(expected)
        assert all(r['rank_criterion']==c for r in results)
        assert len({signature(r) for r in results})==len(results)
        assert all(rank_key(x,c)<=rank_key(y,c) for x,y in zip(results[1:],results[2:]))


def test_unknown_fare_is_last_not_free():
    n=tiny();n.routes[0]['fare']=None
    rs=alternatives(n.coords[0],n.coords[3],{'network':n},'fare')
    assert rs[0]['total_fare']==5000 and rs[-1]['total_fare'] is None


def test_schedule_multiple_candidates():
    n=tiny();rs=alternatives(n.coords[0],n.coords[3],{'network':n,'hour':8,'schedule_aware':True},'time')
    assert len(rs)>=2 and all(r['wait_model']=='frequency_schedule' for r in rs)
    assert [r['total_time'] for r in rs]==sorted(r['total_time'] for r in rs)
