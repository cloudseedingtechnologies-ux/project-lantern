"""Primal search and exact convex infeasibility witnesses for the boundary batch."""
from geometry import *
import math
def terms(inp):
    # All cases passed to this routine are the ordinary-range dyadic synthetic tests.
    b,ed,r=inp
    for signs in itertools.product((-1,1),repeat=len(b)):
        x=[w+h*t for (w,h,v),t in zip(b,signs)]
        m=tuple(sum(u*v[j] for u,(_,_,v) in zip(x,b)) for j in range(len(b[0][-1])))
        for e in (-ed,ed) if ed else (0,):
            yield tuple(a/(sum(x)+e) for a in m),r/(sum(x)+e)
def round_mode(x,mode):
    if not x:return F(0)
    if mode==0:return F(x)
    # Input x is a binary64 search proposal. Quantize directly into requested format.
    exponent=math.frexp(abs(x))[1]-1
    quantum=F(2)**(max(exponent,-126)-(23 if mode==1 else 7))
    y=round(F(x)/quantum)*quantum
    require(abs(y)<F(2)**128,'format')
    return y
def vote(inp,mode,verts,maxiter=512):
    # Search in binary64; any conclusion must pass separate rational tests.
    verts64=[([float(x) for x in m],float(r)) for m,r in verts]
    z=[float(x) for x in centroid(inp)]
    # Initialize with exact target at zero displacement.
    x0=centroid(inp)
    loss=-.01*sq(z); weights={(-1,()):1.}
    def prove():
        # Replace approximate mixture weights by exact integers.
        pts=[];witness=[]
        for (i,v),a in weights.items():
            h=round(a*(1<<60))
            if not h:continue
            if i<0:p=x0
            else:
                m,r=verts[i];require(sq(v)<=(1<<104),'unit vector')
                p=tuple(y+r*w/(1<<52) for y,w in zip(m,v))
            pts.append((h,p));witness.append([h,i,list(v)])
        mass=sum(h for h,p in pts)
        avg=tuple(sum(h*p[j] for h,p in pts) for j in range(len(z)))
        if 99*mass*sum(h*sq(p) for h,p in pts)>100*sq(avg):return witness
    seen=set()
    for it in range(maxiter):
        if loss>0:
            l=prove()
            if l:return 'dual',it,l
        v=tuple(round_mode(x,mode) for x in z)
        if v not in seen:
            seen.add(v)
            data=prepare(inp,v)
            ok,_=exact(data)
            if ok:return 'accept',it,v
        worst=-math.inf
        for i,(m,r) in enumerate(verts64):
            d=[.99*a-b for a,b in zip(m,z)]
            length=math.sqrt(sq(d))
            g=sq([a-b for a,b in zip(m,z)])-.01*sq(m)+2*r*length+.99*r*r
            if g>worst:
                worst=g;which=i;u=d;ell=length
        m,r=verts64[which]
        v=tuple(int((1<<52)*(1-2**-40)*t/ell) for t in u) if ell else (1<<52,)+(0,)*(len(z)-1)
        p=[a+r*w/(1<<52) for a,w in zip(m,v)]
        d2=sq([a-b for a,b in zip(p,z)])
        if not d2:break
        slope=d2-.01*sq(p)-loss
        h=max(0.,min(1.,slope/(2*d2)))
        loss+=h*(slope-h*d2)
        weights={k:a*(1-h) for k,a in weights.items()}
        key=(which,v)
        weights[key]=weights.get(key,0.)+h
        z=[(1-h)*a+h*b for a,b in zip(z,p)]
    return 'open',it,z
