"""A narrow CPU synthetic proof receiver. All decisions after capture use integers.
No dependencies outside Python. Command in README. The deterministic recipe
defines the input, including the post-dot-product scores in units of 1/64."""
from pathlib import Path
from math import isqrt, factorial
from hashlib import sha256
from fractions import Fraction as F
from functools import lru_cache
from collections import Counter
import json,struct,sys
L=1<<149                         # every finite binary32 is an integer in these units
S=1<<144                         # scale of exp interval endpoints
T=64
n=60
def need(x,msg):
    if not x:raise ValueError(msg)
def ceildiv(a,b):return -(-a//b)
def upperroot(x):
    a=isqrt(x);return a+(a*a<x)
def n2(v):return sum(x*x for x in v)
def normup(v):return upperroot(n2(v))
def sub(x,y):return [a-b for a,b in zip(x,y,strict=True)]
def f32vec(raw):
    need(len(raw)==256,'one head required')
    out=[]
    for a in struct.unpack('<64I',raw):
        sign=(-1 if a>>31 else 1);e=(a>>23)&255;m=a&0x7fffff
        need(e!=255,'nonfinite')
        out.append(sign*(m if e==0 else ((1<<23)+m)<<(e-1)))
    return out
def fixture(k):
    # Ten tokens, eight promoted. All exact scores and values are dyadic.
    # First eight have an alternative lower-precision score and value.
    seed=(k+1)*2654435761
    def draw(m):
        nonlocal seed
        seed=(1664525*seed+1013904223)&0xffffffff
        return (seed*m)>>32
    def quant(v,p):return p*((v+p//2)//p)
    s=[draw(161)-80 for i in range(8)]+[-(512,256,96,0,768)[k%5]+draw(25) for i in range(2)]
    v=[[draw(129)-64+(k%3)*24 for j in range(64)] for i in range(10)]
    p=(1,2,4,8)[(k//5)%4]
    t=[quant(x,p) for x in s[:8]]
    u=[[quant(x,p) for x in row] for row in v[:8]]
    return s,v,t,u
@lru_cache(None)
def exp_bounds(i):
    # e^(-i/64) = (e^(-i/2048))^32. Terms decrease for i <= 1024.
    need(0<=i<=1024,'exp domain')
    x=F(-i,2048)
    low=sum((x**j/factorial(j) for j in range(32)),F(0))
    high=low+x**32/factorial(32)
    a=(S*low.numerator)//low.denominator;b=ceildiv(S*high.numerator,high.denominator)
    need(0<a<=b<=S,'Taylor endpoints')
    for k in range(5):a,b=a*a//S,ceildiv(b*b,S)
    need(0<a<=b<=S,'positive mass')
    return a,b
def weights(s):
    return [exp_bounds(max(s)-x) for x in s]
def box(W,V):
    lo=[];hi=[]
    for col in zip(*V,strict=True):
        lo.append(sum((a if x>=0 else b)*x for x,(a,b) in zip(col,W,strict=True)))
        hi.append(sum((b if x>=0 else a)*x for x,(a,b) in zip(col,W,strict=True)))
    lower=sum((0 if x<=0<=y else min(abs(x),abs(y)))**2 for x,y in zip(lo,hi))
    upper=sum(max(abs(x),abs(y))**2 for x,y in zip(lo,hi))
    return lower,upper
def casedata(k):
    s,v,t,u=fixture(k)
    convert=lambda vv:[[x*(L//64) for x in row] for row in vv]
    return s,convert(v),t,convert(u)
def bucket(x):
    # Exact number of 2^-149 units in a nonnegative bound.
    return str(x)
def split_gate(groups,h):
    # q in integer mass units. Rounding q changes tightness only, because
    # the vector sum and both endpoint penalties use the SAME q.
    hn=isqrt(n2(h));offset=0;combined=[0]*T
    for lo,hi,c,r in groups:
        x=[99*v-100*y for v,y in zip(c,h)]
        s=normup(x);t=99*r-10*hn
        q=0 if s==0 else min(hi,max(lo,((lo+hi)*s+(hi-lo)*t)//(2*s)))
        offset+=max(abs(lo-q)*s+lo*t,abs(hi-q)*s+hi*t)
        combined=[v+q*y for v,y in zip(combined,x)]
    return normup(combined)+offset
def inspect(k,raw):
    h=f32vec(raw);s,V,t,U=casedata(k)
    w=weights(s);wt=weights(t)
    A=sum(a for a,b in w[:8]);O=sum(b for a,b in w[8:])
    # Split chain via ideal approximate active mean b. No assumption
    # about the precision of the computation which delivered h.
    den_min=sum(a for a,b in wt)
    _,ru=box(wt,[sub(row,h) for row in U])
    rho=ceildiv(upperroot(ru),den_min)
    eta=max(normup(sub(x,y)) for x,y in zip(V[:8],U))
    diam=max(normup(sub(x,y)) for x in V for y in V)
    da=max(normup(sub(x,y)) for x in V[:8] for y in V[:8])
    diff=sub(t,s[:8])
    score=ceildiv(da*(max(diff)-min(diff)),256)
    omission=ceildiv(diam*O,A+O)
    e=score+eta+rho+omission
    h2=n2(h)
    # Direct exact-model check, independent of the active decomposition.
    # Bound 100*||N-Dh||^2 - ||N||^2 over rational exp enclosures.
    nlo,nhi=box(w,V);rlo,rhi=box(w,[sub(row,h) for row in V])
    lo,hi=100*rlo-nhi,100*rhi-nlo
    direct='pass' if hi<=0 else 'fail' if lo>0 else 'hold'
    # Conditional V72 support on exact active mean using the same rho.
    # tau=.1; clear the factor 100. Use a LOWER norm bound for positive credit.
    hn=isqrt(h2);delta=99*(score+eta+rho)+upperroot(h2)
    debt=sum(b*max(0,normup([99*x-100*y for x,y in zip(row,h)])-10*hn)
             for (a,b),row in zip(w[8:],V[8:]))
    v72=delta<=10*hn and debt<=A*(10*hn-delta)
    simple=121*e*e<=h2
    active=(A,sum(b for a,b in w[:8]),h,score+eta+rho)
    pages=[(l,u,row,0) for (l,u),row in zip(w[8:],V[8:])]
    margin=split_gate([active]+pages,h)
    split=margin<=0
    need(not (simple or v72 or split) or direct!='fail','contradiction')
    record=dict(trial=k,contract='T10-A8-D64-f32le-L2-1over10-v1',
                input_id=sha256(json.dumps(fixture(k),separators=(',',':')).encode()).hexdigest(),
                returned_id=sha256(raw).hexdigest(),L_exp=149,S_exp=144,
                upper_units={label:bucket(a) for label,a in zip(('score','eta','rho','omission','total'),(score,eta,rho,omission,e))},
                signed_deficit=[str(lo),str(hi)],direct=direct,
                split_budget=simple,conditional_gate=v72,combined_centers=split,combined_margin=str(margin))
    return record
def evaluate(data):
    need(len(data)==256*n,'incomplete output roster')
    rows=[inspect(k,data[256*k:256*k+256]) for k in range(n)]
    stat=Counter(r['direct'] for r in rows)
    for key in ('split_budget','conditional_gate','combined_centers'):
        stat[key]=sum(r[key] for r in rows)
        stat[key+'_unconfirmed']=sum(r[key] and r['direct']!='pass' for r in rows)
    return dict(scope='synthetic replay only',counts=dict(stat),proofs=rows)
def verify(data,proof):
    need(evaluate(data)==proof,'stale or incorrect numerical object')
if __name__=='__main__':
    path=Path(sys.argv[1])
    data=(path/'returns.f32le').read_bytes()
    report=evaluate(data)
    print(json.dumps(report,indent=2,sort_keys=True))
