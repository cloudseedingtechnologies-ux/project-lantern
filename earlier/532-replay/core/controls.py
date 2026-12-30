"""A separate random corner evaluator, edge failures, real binary32 capture."""
from itertools import product
from random import Random
from pathlib import Path
from math import isqrt
import sys,json
from collections import Counter
base=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(base/k) for k in ('core','heads','stream')]
from gram import assess,split,pair,prepare
from count import count
from bands import bands
from stream import gate
import receiver as old
def need(z,msg='failed check'):
    if not z:raise ArithmeticError(msg)
def controls():
    rng=Random(25113)
    valid=Counter()
    for k in range(1000):
        d=rng.randrange(1,9)
        n=rng.randrange(0,10)
        p=[(1,1,tuple(rng.randint(-5,5) for _ in range(d)),rng.randrange(-2,51))]
        for _ in range(n):
            a=rng.randrange(0,3);b=rng.randint(a+1,4)
            p.append((a,b,tuple(rng.randint(-4,4) for _ in range(d)),rng.randint(-3,7)))
        worst=None;hmin=None
        for m in product((1,),*((l,u) for l,u,x,h in p[1:])):
            h=sum(v*row[3] for v,row in zip(m,p))
            r2=sum(sum(v*row[2][j] for v,row in zip(m,p))**2 for j in range(d))
            f=4*(r2-h*h)
            worst=f if worst is None else max(worst,f)
            hmin=h if hmin is None else min(hmin,h)
        good=hmin>=0 and worst<=0
        a=assess(p);b=assess(p,2);c=bands(p);e=count(p);s=split(p)
        if n<=2:need(pair(p)==good)
        data=prepare(p)
        stream=gate(*data[0],data[1:])
        if n<=2:need(stream==good)
        need(good or not(s or stream))
        need(a['guard']==2*hmin)
        if hmin<0:
            need(e is None and c is None and b['verdict']==a['verdict']=='HOLD')
        else:
            need(a['raw']>=a['upper']>=b['upper']>=worst)
            need(c['upper']>=worst and e>=worst)
            if n<=3:need(a['upper']==worst)
            if n<=5:need((b['upper']<=0)==good)
        valid.update(dict(tests=1,safe=good,negative_h=hmin<0,checked_upper=hmin>=0,
                          gram_pass=a['verdict']=='PASS',full_pair_cases=n<=2))
    # Two deliberate defects tested against the exact policy.
    neg=[(1,1,(0,),-1)]
    need(assess(neg)['guard']<0 and not pair(neg))
    scale=2**54
    def equality(u):return [(2*scale,2*scale,(-1,0),10),(0,u,(32,0),10),(0,scale,(0,-16),10)]
    need(float((scale+1)/scale)==1 and pair(equality(scale)) and not pair(equality(scale+1)))
    invalid=[[],[(0,1,(0,),2)],[(2,1,(0,),1)],[(1,1,(1,),0),(0,1,(1,2),1)],
             [(1,1,(0.5,),3)],[(1,1,(0,),False)],[(1,1,(),2)]]
    for v in invalid:
        try:assess(v)
        except ValueError:pass
        else:raise ArithmeticError('malformed input accepted')
    return dict(random=dict(valid),malformed=len(invalid),guard='held',binary64_loss='detected')
def heads():
    data=(base/'heads'/'returns.f32le').read_bytes()
    need(len(data)==60*256)
    out=Counter()
    for k in range(60):
        raw=data[k*256:k*256+256];row=old.inspect(k,raw)
        z=old.f32vec(raw)
        s,V,t,U=old.casedata(k)
        w=old.weights(s)
        a=sum(int(row['upper_units'][q]) for q in ('score','eta','rho'))
        p=[(sum(l for l,u in w[:8]),sum(u for l,u in w[:8]),z,a)]
        p+=[(l,u,x,0) for (l,u),x in zip(w[8:],V[8:])]
        def transform(p):
            return [(l,u,tuple(99*i-100*j for i,j in zip(x,z)),10*isqrt(old.n2(z))-99*r) for l,u,x,r in p]
        group=assess(transform(p))['verdict']=='PASS'
        allrows=assess(transform([(l,u,x,0) for (l,u),x in zip(w,V)]))['verdict']=='PASS'
        need(not group or row['direct']=='pass')
        need(allrows==(row['direct']=='pass'))
        need(group or not row['combined_centers'])
        out.update(dict(heads=1,old_group=row['combined_centers'],new_group=group,
                        added=group and not row['combined_centers'],all_ten_individual=allrows,
                        direct=row['direct']=='pass',direct_fail=row['direct']=='fail'))
    return dict(out)
if __name__=='__main__':print(json.dumps(dict(heads=heads(),controls=controls()),indent=2,sort_keys=True))
