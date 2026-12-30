"""Online v2.11 arithmetic. All data-dependent quotients are BF16 divmods."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'v210'))
from reader210 import require,p,weights as wideweights,wide
from cofactor import cofactor
lane=p.lane
GATE=1<<296
STRIDE=1<<512
HALF=STRIDE>>1
def selector(t):
    return (22,2448,280,2472) if t<=1<<34 else (27,2366,224,2394)
def direct(t,k,prec,rom):
    # Same ROM as Wide. Coefficients of degrees 0,1,2 are dyadic.
    # Length walk and endpoint extraction use byte indexing only.
    pos=120
    for i in range(56,2,-1):
        a=8+2*(56-i);end=pos+int.from_bytes(rom[a:a+2],'big')
        if i<=k:
            c=int.from_bytes(rom[pos:end],'big')<<(prec-2240+35*i)
            v=c if i==k else lane(c+(lane(v*t)>>149))
        pos=end
    for i in (2,1,0):
        v=lane((1<<(prec-int(i==2)))+(lane(v*t)>>149))
    return v
def make(t,rom):
    k,g,b,prec=selector(t)
    x=direct(t,k,prec,rom)
    coeff=[];f=1
    for i in range(k,0,-1):
        f*=i;coeff.append(f)
    W=[f<<g]
    for j in range(1,7):
        y=1<<g;a=t*j
        for c in coeff:y=lane((lane(y*a)>>149)+(c<<g))
        W.append(y)
    return W,b,x,prec
def unpack(x):
    v=lane(x+HALF)
    return (v&(STRIDE-1))-HALF,v>>512
def tags(cert,lo,hi,sq,cf,tan):
    if not cert:return ('HOLD',)*3
    pos=lo>=0;neg=hi<0 or sq
    require(not((pos or cf==1) and (neg or cf==-1 or tan)),'conflict')
    a='YES' if pos else 'NO' if neg else 'HOLD'
    b='YES' if cf==1 else 'NO' if cf==-1 else a
    return a,b,'NO' if tan else b
def run(bank,t,rom):
    require(type(t)==int and abs(t)<=1<<149,'tick')
    if t==0 or abs(t)>1<<60:
        w,v,n,l,h=wide(bank,t,rom)
        return w,(v if n else 'HOLD',)*3,int(n),l,h,0,-1,0,0,0,0,0,0
    W,b,x,prec=make(abs(t),rom)
    H=[w>>b for w in W];L=[w&((1<<b)-1) for w in W]
    bank=bank if t>=0 else bank[::-1];d=[r[0]for r in bank]
    den=lane(sum(lane(a*g)for a,g in zip(d,H)))
    require(den>1<<2200 and not L[0],'mass')
    gram=[[0]*(j+1)for j in range(7)]
    packed=0;nz=[0]*7;words=[];cert=True;best=None;pick=-1;flips=active=0
    strict_move=False
    for r in range(1,65):
        n=[row[r]for row in bank]
        num=lane(sum(lane(a*y)for a,y in zip(n,H)))
        k=p.round_index(num,den);z=p.unit(k)
        l=z+p.unit(k-1);h=z+p.unit(k+1)
        g0=lane((num<<1)-lane(l*den));g1=lane(lane(h*den)-(num<<1))
        require(min(g0,g1)>=0 and max(g0,g1)>=den,'slacks')
        left=g0<=g1
        s=l if left else h;gap=min(g0,g1)
        c=[lane((a<<1)-s*y) for a,y in zip(n,d)]
        side=1 if left else -1;flip=False
        ident=not any(c)
        if not ident:
            if gap<=GATE:
                active|=1<<(r-1)
                u=lane(((gap if left else -gap)<<b)+sum(lane(c[j]*L[j])for j in range(1,7)))
                side=1 if u>0 else -1
                if abs(u)<=GATE:cert=False
                elif (u<0)==left:
                    k+=-1 if left else 1
                    flip=True;flips|=1<<(r-1)
            if best is None or gap<best[0]:best=(gap,c,side);pick=r-1
        else:require(k%2==0 and gap==0,'tie')
        require(abs(k)<=0x3f80,'range')
        z=p.unit(k);words.append(k if k>=0 else 32768-k)
        # An odd sum of adjacent BF16 words means their spacing is one.
        at_edge=(s&1) and (gap<<1)<=den
        delta=(-1 if left!=flip else 1) if at_edge else 0
        strict_move |= bool(at_edge and not ident)
        value=z+(delta<<512)
        for j,y in enumerate(n):
            nz[j]=lane(nz[j]+lane(y*value))
            for i in range(j+1):gram[j][i]+=y*n[i]
        packed=lane(packed+lane(value*value))
    nz0,nd=zip(*(unpack(v)for v in nz))
    norm=packed&(STRIDE-1)
    twice,kdelta=unpack(packed>>512)
    u=[100*v-50*a*norm for v,a in zip(nz0,d)]
    f=[0]*13
    for j in range(7):
        for i in range(j+1):
            h=-99*gram[j][i]+d[j]*u[i]+d[i]*u[j]
            f[j+i]+=h<<(i!=j)
    require(sum(map(abs,f))<1<<601,'height')
    lo,hi=p.local(f,x,t,160,prec,2)
    sq=False;cf=0;tan=False
    if cert and best:
        gap,c,side=best
        v=[0]*13
        for j in range(7):
            for i in range(j+1):v[j+i]+=(c[i]*c[j])<<(i!=j)
        a=next(i for i,g in enumerate(v)if g)
        sq=v[a]>0 and f[a]<0 and all(lane(f[j]*v[a])==lane(f[a]*v[j]) for j in range(13))
        cf=cofactor(f,c,d,v,side,gap,den)
    if cert and (norm<<2)+(twice<<1)==99*kdelta:
        partial=[(v<<2)-198*w+100*twice*y for v,w,y in zip(nz0,nd,d)]
        tan=max(partial)<=0 and (strict_move or min(partial)<0)
    return tuple(words),tags(cert,lo,hi,sq,cf,tan),int(cert),lo,hi,flips,pick,int(sq),active,int(cf),int(tan),x,prec
