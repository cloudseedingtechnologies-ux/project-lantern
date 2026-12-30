"""Deterministic synthetic test population. No proposal, certificate or feasibility imports."""
from pathlib import Path
from math import gcd,comb
import sys,json,hashlib,random
from fractions import Fraction as F
from functools import lru_cache
A=1<<149
E=(6,23,45,61,77,95,109,120,129,136)
@lru_cache(None)
def base(p,q):
    # Natural log via an independently rounded candidate series. Only defines a test query.
    a=F(p-q,p+q)
    return round(2*A*sum(a**(2*k+1)/(2*k+1) for k in range(90)))
def ratios():
    return [(p,q) for q in range(1,25) for p in range(q,3*q)
            if gcd(p,q)==1 and 1000*p<2718*q]
def sign(v):
    return [a^0x8000 if a&32767 else a for a in v]
def oriented(t,rows,flip):
    if flip:return -t,[(j,6-b,v,n) for j,b,v,n in rows]
    return t,rows
def build():
    rng=random.Random(261227)
    alphabet=[0,0x3f80,0x3f00,0x3e80,0xbf80,0xbe00,0xbfc0-128,0x3d40]
    def vector():return [rng.choice(alphabet) for _ in range(64)]
    for h,(p,q) in enumerate(ratios()):
        u=base(p,q)
        tclass='q01_08' if q<=8 else ('q09_16' if q<=16 else 'q17_24')
        for i,k in enumerate(E):
            v=vector();v[63]=0x3f80
            j=rng.randrange(-144,1)
            t=u+(-1 if h%2==i%2 else 1)*(1<<(149-k))
            if t>A:t=u-(1<<(149-k))
            t,rows=oriented(abs(t),[(j,0,sign(v),p),(j,1,v,q)],bool((i+h)%2))
            yield tclass,'%d/%d@%d'%(p,q,k),t,rows
    for p,q in ratios():
        for r in range(2,7):
            if (p+q)**r>65536:break
            v=vector();v[0]=0x3f80
            for k in (max(2,72//r),max(2,125//r)):
                t=base(p,q)+(1<<(149-k))
                if t>A:t=base(p,q)-(1<<(149-k))
                rows=[(-19,i,sign(v) if (r-i)%2 else v,comb(r,i)*q**i*p**(r-i)) for i in range(r+1)]
                t,rows=oriented(t,rows,(p+r+k)%2)
                yield 'power','%d/%d^%d@%d'%(p,q,r,k),t,rows
    for i in range(256):
        rows=[(-rng.randrange(0,14),b,vector(),rng.randint(1,53)) for b in range(7)]
        yield 'mix',str(i),rng.randint(-A,A),rows
    # y1=tanh((t-log(p/q))/2), closest nonzero BF16 is 2^-133.
    v=[0]*63+[0x3f80]
    for p,q in ratios():
        if q>16:continue
        for i in (-1,0,1):
            t=base(p,q)+round(F(20*2**16,11))+i
            yield 'edge','%d/%d:%d'%(p,q,i),t,[(-1,0,sign(v),p),(-1,1,v,q)]
def legacy():
    sys.path.insert(0,str(Path(__file__).resolve().parent/'prior'))
    import run
    for i,(label,t,rows) in enumerate(run.cases()):
        yield 'legacy',label+'-'+str(i),t,rows
def canonical(t,rows):
    return json.dumps([t,sorted(rows)],separators=(',',':')).encode('ascii')
def cases():
    seen=set()
    for fn in (build,legacy):
        for name,detail,t,rows in fn():
            digest=hashlib.sha256(canonical(t,rows)).hexdigest()
            if digest in seen or abs(t)>A or sum(row[3] for row in rows)>65536:raise ValueError((name,detail,'identity or shape'))
            seen.add(digest)
            yield name,detail,t,rows,digest
