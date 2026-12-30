"""Recompute the fixed integer stencils. This optional step is outside generation."""
from bisect import bisect_left
from decimal import Decimal as D, Context, localcontext
from functools import lru_cache

from runpy import run_path
from pathlib import Path

Q=1<<535
with localcontext(Context(prec=177)):
    z=(D(1)/1024).exp()
    s=[0];c=[2*Q]
    for d in range(1,514):
        a,b=z**d,z**-d
        s.append(int((a-b)*Q))
        c.append(int((a+b)*Q))
def prefix(m):
    j=(618*m+500)//1000
    return tuple(h for k in (m-1,j-1,m-j-1) for h in range(1,k+1))
@lru_cache(None)
def poly(steps):
    if not steps:return (1,)
    p=poly(steps[:-1]);z=(0,)*steps[-1]
    return tuple(a-b for a,b in zip(z+p,p+z))
@lru_cache(None)
def entries(width):
    out=[]
    for m in range(7,36):
        seq=prefix(m)
        room=width-1-sum(seq)
        if room<3:break
        mass=Q
        for h in seq:mass=mass*s[h]//Q
        for u in range(1,min(1+room//3,m+3)):
            for v in range(u,min(1+(room-u)//2,2*m)):
                lo=v+(room-u)%2
                hi=min(room-u-v,4*m-1)
                hi-=(hi-lo)%2
                if lo>hi:continue
                b=mass*s[u]*s[v]//(Q*Q)
                out.append((b*s[lo]//Q,b*s[hi]//Q,lo,hi,b,(m,u,v)))
    return out
def nearest(width,t):
    near=[]
    best=0; low=None; high=None
    for a,z,lo,hi,b,seq in entries(width):
        if t>z:
            if z>best:
                best=z; low=(t-z,z,seq+(hi,))
        elif t<a:
            if high is None or a<high[1]:
                high=(a-t,a,seq+(lo,))
        else:
            h=bisect_left(s,(t*Q)//b,lo,hi+1)
            h+=(h-lo)%2
            for j in (h-2,h):
                if j>=lo:
                    a=b*s[j]//Q
                    near.append((abs(t-a),a,seq+(j,)))
    if high:near.append(high)
    if low:near.append(low)
    return sorted(near)
def stencil(width,m,u,v,h):
    p=poly(prefix(m)+(u,v,h))
    n=width-len(p)
    assert n>=0 and not n%2
    z=(0,)*(n//2)
    return z+p+z
def tune(width,t,exp,cap,N=10):
    main=(0,)*width
    count=0;steps=[]
    while abs(t)>Q>>exp and count<50:
        near=nearest(width,abs(t))
        choices=[]
        for i,(err,d,seq) in enumerate(near):
            if i>N and choices:break
            if d>=abs(t)*2:continue
            if choices and err*70>abs(t) and err*2>near[0][0]*3: break
            sgn=1 if t>0 else -1
            ps=stencil(width,*seq)
            new=tuple(a+sgn*b for a,b in zip(main,ps))
            peak=max(map(abs,new))
            if peak>cap:continue
            choices.append((peak+2*i,err,peak,sgn,d,seq,new))
        if not choices:break
        _,err,peak,sgn,d,seq,main=min(choices)
        t-=sgn*d
        m,u,v,h=seq
        steps.append((sgn*m,u,v,h));count+=1
    assert abs(t) <= Q >> exp
    return tuple(steps)

def H(w):return sum(c[i] for i in range(1,w,2))

def recipes():
    for g in (2,4,9,11,16,18,20,22,24):
        yield g, tune(256,H(256)*g*10//99>>126,227,128 if g in (9,11) else 180)
    yield "echo", tune(256,H(256)*10//11>>126,216,90)
    # The other arm's representative has the same absolute value under negation.
    arm=sum(c[next(abs(v) for v in range(-5,6,2) if (2*i-v)%5==0)]
            for i in range(1,512,2))
    yield "twin",tune(512,2*(H(512)+arm)*10//9>>126,303,180)
    yield "tangent",tune(400,(5*H(400)+H(48))*4//3>>126,272,160)
    yield "slant",tune(204,(5*H(204)+H(4))*4//3>>126,201,160)

if __name__=="__main__":
    frozen=run_path(str(Path(__file__).with_name("generator.py")))["_STEPS"]
    assert dict(recipes())==frozen
    print("PASS",len(frozen),"integer recipes")
