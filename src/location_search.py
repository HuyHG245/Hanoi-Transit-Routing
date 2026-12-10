"""Local Vietnamese place/stop search. External provider is optional and explicit."""
import re, unicodedata
from difflib import SequenceMatcher
from .integrate import distance

ALIASES={'dh':'dai hoc','dai hoc mo':'dai hoc mo dia chat','dh mo':'dai hoc mo dia chat','dh viet nhat':'dai hoc viet nhat','bv':'benh vien','bx':'ben xe','kdt':'khu do thi','cc':'chung cu','cv':'cong vien','hn':'ha noi'}
def normalize(s):
    s=unicodedata.normalize('NFD',str(s).casefold().replace('đ','d'))
    return ' '.join(re.findall(r'[a-z0-9]+',''.join(c for c in s if unicodedata.category(c)!='Mn')))
def expand(s):
    s=normalize(s)
    return ALIASES.get(s,' '.join(ALIASES.get(x,x) for x in s.split()))

class LocationIndex:
    def __init__(self,network):
        self.items=[]
        for i in sorted(network.active):
            s=network.stops[i]
            self.items.append(({**s,'kind':'stop','source':'Mạng lưới giao thông'},normalize(s['name']),normalize(s['id'])))
    def search(self,query,near=None,limit=12):
        q=normalize(query); expanded=expand(q)
        if len(q)<2:return []
        # Exact/token matches outrank approximations, which are only a fallback.
        def exact(n,sid,term):
            return 100 if term in (sid,n) else 92 if n.startswith(term+' ') else 82 if term in n else 72 if all(w in n.split() for w in term.split()) else 0
        terms={q,expanded}
        strict=[(item,n,sid,max(exact(n,sid,t) for t in terms)) for item,n,sid in self.items]
        direct=any(x[3] for x in strict)
        hits=[]
        for item,n,sid,strict_score in strict:
            if direct and not strict_score:continue
            score=0
            for term in {q,expanded}:
                if term==sid or term==n:val=100
                elif n.startswith(term+' '):val=92
                elif term in n:val=82
                elif all(w in n.split() for w in term.split()):val=72
                elif not direct and len(term)>=4 and any(c.isalpha() for c in term):
                    words=n.split(); nt=len(term.split()); candidates=[' '.join(words[i:i+nt]) for i in range(len(words))]
                    ratio=max((SequenceMatcher(None,term,x).ratio() for x in candidates if abs(len(x)-len(term))<=max(2,len(term)//3)),default=0)
                    # Never approximate a numeric building/stop code into unrelated codes.
                    val=55*ratio if ratio>=.78 and not any(c.isdigit() for c in term) else 0
                else:val=0
                score=max(score,val)
            if score:
                d=distance(near,(item['lat'],item['lon'])) if near else 0
                hits.append((-score,d,len(n),item['id'],item))
        return [x[-1] for x in sorted(hits)[:limit]]
