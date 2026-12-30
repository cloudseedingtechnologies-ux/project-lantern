import sys,math,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stride'))
import trial as t
from receiver import algebra as a
def hadamard(s):
    return ((1,1,1,s),(1,-1,1,-s),(1,1,-1,-s),(1,-1,-1,s))
def project(P,H):
    parts=[{}for _ in H]
    for k,v in P.items():
        for h,part in zip(H,parts):
            value=sum(x*y for x,y in zip(v,h))
            d=sum(x*x for x in h)
            u,rem=divmod(value,d)
            if rem:return []
            if u:part[k]=tuple(y*u for y in h)
    return [p for p in parts if p]
def main():
    gen,seed=t.matrix('new')
    for nm,fam,rows,q in gen.generate(seed):
        P=a.coalesce(rows)
        if fam not in ('plain','split','weave','crossing','forty','rational'):continue
        print(nm,len(P),len(a.colors((*k,*v)for k,v in P.items())))
        eye=tuple(tuple(int(i==j)for i in range(4))for j in range(4))
        for name,H in zip(['eye','even','odd','col'],[eye,hadamard(1),hadamard(-1),None]):
            ps=project(P,H) if H else a.colors((*k,*v)for k,v in P.items())
            if not ps or len(ps)>80:continue
            ess=[a.reduce(p)[:2] for p in ps]
            joined=a.merge(ess)
            print(name,len(ps),'groups',len(joined),'terms',sum(len(p)for _,p in joined),'factors',sum(len(K)for K,_ in joined),
                'quote',t.r.cost_bound(joined),t.r.allowed(joined),flush=True)
        if fam=='forty':break
if __name__=='__main__':main()
