"""Separate post-panel hypothesis. One deployment, one vector, one sign polynomial.
The quotient on the high part gives a CELL INDEX internally. Low bits decide
which side of its nearest boundary to use before emitting any candidate.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reader210 import p,wide,require
K=27
G=2366
B=224
CUT=1<<60
GATE=1<<296
def weights(t):
    # F=27! is built once. Reuse its reverse factorial coefficients.
    require(0<t<=CUT,'split tick')
    coeff=[];f=1
    for i in range(K,0,-1):
        f*=i;coeff.append(f)
    J=f<<G
    W=[J]
    for j in range(1,7):
        y=1<<G;a=t*j
        for c in coeff:y=p.lane((p.lane(y*a)>>149)+(c<<G))
        W.append(y)
    x,r=divmod(W[1],f)
    return W,x
def square(f,c):
    # A strict nonzero boundary value was already proved for c.
    if c is None:return False
    v=[0]*13
    for j in range(7):
        for i in range(j+1):v[j+i]+=(c[i]*c[j])<<(i!=j)
    a=next(i for i,g in enumerate(v)if g)
    return v[a]>0 and f[a]<0 and all(p.lane(f[j]*v[a])==p.lane(f[a]*v[j]) for j in range(13))
def split(bank,t,rom):
    if t==0 or abs(t)>CUT:
        w,v,n,l,h=wide(bank,t,rom)
        return w,v if n else 'HOLD',n,l,h,0,-1,False,0
    W,x=weights(abs(t))
    H=[w>>B for w in W];L=[w% (1<<B) for w in W]
    b=bank if t>=0 else bank[::-1]
    d=[r[0]for r in b]
    den=p.lane(sum(p.lane(a*g) for a,g in zip(d,H)))
    require(den>1<<2200 and not L[0],'split')
    gram=[[0]*(j+1)for j in range(7)]
    norm=0;nz=[0]*7;words=[];cert=True;best=None;pick=-1;flips=active=0
    for r in range(1,65):
        n=[row[r] for row in b]
        num=p.lane(sum(p.lane(a*g) for a,g in zip(n,H)))
        k=p.round_index(num,den);z=p.unit(k)
        l=z+p.unit(k-1);h=z+p.unit(k+1)
        g0=p.lane((num<<1)-p.lane(l*den))
        g1=p.lane(p.lane(h*den)-(num<<1))
        require(min(g0,g1)>=0 and max(g0,g1)>=den,'slacks')
        left=g0<=g1
        edge=l if left else h
        gap=min(g0,g1)
        c=[p.lane(2*a-edge*g) for a,g in zip(n,d)]
        if any(c):
            if gap<=GATE:
                active|=1<<(r-1)
                # Both terms have the sign convention 2N - edge*D.
                u=p.lane(((gap if left else -gap)<<B)+sum(c[j]*L[j]for j in range(1,7)))
                if abs(u)<=GATE:cert=False
                elif (u<0)==left:
                    k+=-1 if left else 1
                    flips|=1<<(r-1)
            if best is None or gap<best[0]:best=(gap,c);pick=r-1
        else:require(k%2==0 and gap==0,'tie')
        require(abs(k)<=0x3f80,'word')
        z=p.unit(k)
        words.append(k if k>=0 else 32768-k)
        for j,g in enumerate(n):
            nz[j]+=g*z
            for i in range(j+1):gram[j][i]+=g*n[i]
        norm+=z*z
    u=[100*v-50*a*norm for v,a in zip(nz,d)]
    f=[0]*13
    for j in range(7):
        for i in range(j+1):
            g=-99*gram[j][i]+d[j]*u[i]+d[i]*u[j]
            f[j+i]+=g<<(i!=j)
    require(sum(map(abs,f))<1<<601,'height')
    lo,hi=p.local(f,x,t,160,G,2)
    sq=cert and square(f,best[1] if best else None)
    require(not sq or lo<0,'inconsistent')
    v=('YES' if lo>=0 else 'NO' if hi<0 or sq else 'HOLD') if cert else 'HOLD'
    return tuple(words),v,cert,lo,hi,flips,pick,sq,active
