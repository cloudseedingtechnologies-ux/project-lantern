"""Far Hold 1. Deterministic, synthetic, signed, two-key fixtures.
Each tuple returned by cases(seed_bytes) has name, family, physical rows and queries.
The seed must be 32 bytes supplied by the caller. No reader or reference is involved.
"""
from hashlib import shake_256
from math import comb
from struct import unpack

def _check(ok):
    if not ok:raise ArithmeticError("construction invariant")

class Stream:
    def __init__(self,seed,pair):
        self.prefix=b"far-hold/v1\0"+seed+bytes((pair,))
        self.block=0
        self.buf=[]
    def draw(self,k):
        _check(0<k<2**32)
        limit=(2**32//k)*k
        while True:
            if not self.buf:
                b=shake_256(self.prefix+self.block.to_bytes(8,"little")).digest(4096)
                self.buf=list(unpack("<1024I",b))
                self.block+=1
            u=self.buf.pop()
            if u<limit:return u%k
    def perm(self,v):
        out=list(v)
        for i in range(len(out)-1,0,-1):
            j=self.draw(i+1)
            out[j],out[i]=out[i],out[j]
        return tuple(out)
    def vec(self,n=128):
        return tuple(self.draw(2*n+1)-n for _ in range(4))

GRID=tuple((a,b)for a in range(-16,17)for b in range(-16,17)if 0<abs(a)+abs(b)<=16)
S=(1,2,3,5,7,4,1,11,13,9,17,8,6,5,19,14,10,9,4,1,3,23,7,11,2,5,3,1,8,6,2,12,4,16,7,13,10,15,11,3,5)
L=(1,2,3,5,7,4,1,11,13,9,17,8,6,5,19,14,10,9,15,25,23,16,7,2,12,21,11,3,13,4,17,1,29,13,15,43,27,31,19,41,5,14,18,23,37,11,47,61)
# A tuple n,h,c contributes c z^h times the product using the first n steps.
N256=((18,111,1),(19,92,13),(21,68,18),(23,23,8),(25,58,-73),(26,0,-1),(27,19,43),
      (28,14,13),(29,0,-1),(30,35,14),(31,35,-1),(32,7,-18),(33,0,2),(34,3,-2))
N340=((18,195,1),(19,76,3),(20,190,-1),(22,112,-4),(24,33,-13),(25,104,1),(27,13,10),
      (29,76,14),(31,0,1),(32,93,-12),(33,0,-1),(34,11,6),(36,0,-3),(37,41,2),
      (39,31,-2),(40,15,-11),(41,0,1))
P512=((18,303,1),(21,228,-6),(23,246,-9),(24,221,1),(27,201,-11),(28,181,1),(30,46,1),
      (32,0,2),(33,0,-2),(34,0,1),(35,0,-2),(36,66,4),(38,0,-1),(39,20,2))
M512=((18,51,2),(20,0,-1),(21,0,1),(22,0,-1),(23,99,3),(25,153,-5),(27,67,-2),
      (29,97,1),(31,162,-3),(33,144,5),(35,0,2),(36,0,-3),(37,23,10),(39,20,2))
A1024=((18,748,3),(20,0,1),(21,611,-2),(23,594,2),(24,0,-1),(25,748,3),(27,342,1),
       (29,566,-3),(30,0,1),(31,698,-3),(32,502,2),(34,185,1),(38,256,-1),(41,480,7),
       (43,400,-1),(46,315,3))
B1024=((18,853,4),(20,416,1),(22,0,-1),(23,352,1),(25,738,3),(27,550,3),(28,0,-1),
       (29,471,1),(31,526,-2),(32,513,-1),(34,76,-1),(37,410,-2),(39,0,1),(40,304,-3),
       (42,367,-3),(44,267,1),(46,1,1))
P2048=((18,1354,1),(20,1041,1),(22,627,-1),(24,1060,1),(26,459,1),(28,1277,1),
       (30,1022,1),(32,1629,3),(33,62,1),(35,109,1),(38,699,1),(40,0,1),(41,1062,-1),
       (43,849,1),(45,127,1))
M2048=((18,1457,1),(20,646,1),(22,0,1),(23,1720,-1),(24,605,-1),(26,238,-1),(28,1039,1),
       (30,1247,-1),(32,0,-1),(33,664,1),(35,587,-1),(37,0,-1),(38,920,1),(40,173,1),
       (42,14,-1),(46,1365,-1))
FITS={256:(S,N256,(),34,3),340:(S,N340,(),41,0),512:(L,P512,M512,39,20),
      1024:(L,A1024,B1024,48,275),2048:(L,P2048,M2048,48,1299)}
FOCUS={256:(3,2),340:(1,3),512:(3,4),1024:(5,3),2048:(11,5)}

def polynomial(steps):
    a=[1]
    for t in steps:
        a=[y-x for x,y in zip(a+[0]*t,[0]*t+a)]
    return tuple(a)

def expand(width,steps,spec):
    out=[0]*width
    for n,j,d in spec:
        p=polynomial(steps[:n])
        _check(0<=j and j+len(p)<=width)
        for k,x in enumerate(p,j):out[k]+=x*d
    return tuple(out)

def scale(c,v):return tuple(c*x for x in v)
def split(t,n):
    # Exact per-site sums even for negative values.
    out=[]
    for s in t:
        q,m=divmod(s,n)
        _check(q>=-128 and q+int(m!=0)<=128)
        out.append((q+1,)*m+(q,)*(n-m))
    return tuple(zip(*out))

def _anchor(r):
    # Two different wires in one translation class. All rows are legal after both shifts.
    keys=((-27,-9),(15,5),(17,-21),(-25,-35))
    base=[]
    for k,(x,y)in enumerate(keys):
        u=(1,-1,1,-1)[k]
        z=(128,-128,64,-64)[k]
        base.extend((x,y)+t for t in split((257*128,-259*128,z*512,127*u),512))
    a,b=1+r.draw(48),1+r.draw(48)
    return ("translation",(base,[(x+a,y+b,*t)for x,y,*t in base]),((1,-3),(3,11),(16,0)))

def _fan(r):
    edges=((1,2),(2,-4),(4,6),(8,-12),(16,8),(32,-16),(64,0),(128,128))
    rows=[]
    for i in range(256):
        y=-80+sum(d for j,(c,d)in enumerate(edges)if i>>j&1)
        v=(1-2*(i.bit_count()%2))
        rows.extend([(i-128,y)+scale(v,(126,-123,8,-1))]*8)
    other=rows.copy()
    x,y,*v=other[0]
    other[0]=(x,y+1,*v)
    return ("fan",(rows,other),((2,-1),(2,1),(3,-2),(3,2),(1,-2),(1,2),(0,1),(1,-1),(1,0)))

def _sites(r,q,h,n):
    # All integer sites projecting to h at q=(a,b), b>0.
    a,b=q
    pts=[(x,(h-a*x)//b)for x in range(-128,129)if (h-a*x)%b==0 and -128*b<=h-a*x<=128*b]
    _check(len(pts)>=n)
    return r.perm(pts)[:n]

def _fit(r,width):
    steps,A,B,order,start=FITS[width]
    q=FOCUS[width]
    sig=expand(width,steps,A)
    other=expand(width,steps,B)
    tail=expand(width,steps,[(order,start,1)])
    n,m=divmod(2048,width)
    outs=([],[])
    for h,(x,y,e)in enumerate(zip(sig,other,tail,strict=True)):
        count=n+int(h<m)
        loc=_sites(r,q,h-width//2,2 if width==1024 and h%2 else 1)
        for side,buf in zip((-1,1),outs):
            if width<512:total=x+side*e,-x-side*e,e,0
            elif width==1024:total=x+side*e,-x-side*e,y+side*8*e,side*e
            else:total=x+side*e,-y+side*e,-e,0
            for j,v in enumerate(split(total,count)):
                buf.append(loc[j%len(loc)]+v)
    return ("fit"+str(width),outs,(q,(1,-1),(1,1),(1,0),(0,1),(7,-9),(8,8)))

def _mass(r):
    # Shift counts only. All signed coefficient sums and the support are unchanged.
    signal=[]
    for k in range(14):
        u=(-1)**(13-k)*comb(13,k)*4
        signal.extend((k,2*k)+s for s in split((u,-u,0,0),(abs(u)+127)//128))
    zero=r.perm(y for y in range(-128,129)if y!=0)
    ballast=[(0,y,0,0,0,0)for y in zero[:242]]
    left=(10,-1,0,0,0,0)
    right=(112,-1,0,0,0,0)
    base=signal+ballast+[left,right]
    return ("mass",tuple(base+[point]*(2048-len(base))for point in (left,right)),((1,0),(0,1),(2,-1),(3,-1)))

def _vanish(r,order):
    # Vandermonde product on 1,z,...,z^order, up to a monomial and sign.
    poly=polynomial([k for k in range(1,order+1)for _ in range(order+1-k)])
    counts=[]
    if order==8:
        counts=[4*max(1,(abs(a)+239)//240)for a in poly]
    else:counts=[max(1,(abs(a)+127)//128)for a in poly]
    _check(sum(counts)<=2048)
    step=4 if order==8 else 1
    extra,rem=divmod((2048-sum(counts))//step,len(poly))
    for j,i in enumerate(r.perm(range(len(poly)))):
        counts[i]+=(extra+int(j<rem))*step
    _check(sum(counts)==2048 and max(counts)<=257)
    unused=[n-1 for n in counts]
    sitecounts=[1]*len(poly)
    target=380 if order==8 else 559
    cap=r.perm(i for i,u in enumerate(unused)for _ in range(u))
    for i in cap[:target-len(poly)]:sitecounts[i]+=1
    outs=([],[])
    for i,(a,n,j)in enumerate(zip(poly,counts,sitecounts,strict=True)):
        ys=r.perm(range(-128,129))[:j]
        _check(len(ys)==j)
        for s,buf in zip((-1,1),outs):
            t=(257*n//4+s*a,-259*n//4,-a,a)if order==8 else (37*n,s*a,-s*a,0)
            buf.extend((i-len(poly)//2,ys[k%j])+v for k,v in enumerate(split(t,n)))
    return ("vanish"+str(order),outs,((1,0),(0,1),(2,0),(3,0),(4,0),(7,0),(16,0)))

def _square(r):
    edges=r.perm((a,b)for a in range(-11,11)for b in range(a+1,11))
    data=[]
    for a,b in edges:
        t=r.vec()
        data.extend([(a,b)+t,(b,a)+scale(-1,t)]*2)
    for k in range(-11,11):data.extend([(k,k,0,0,0,0)]*4)
    base=data[:4*180]+data[4*231:]
    return ("transpose",tuple(g+[(0,0,0,0,0,0)]*(2048-len(g))for g in (base,data)),
            tuple((i,i)for i in range(1,9))+((15,1),(1,15)))

def _seam(r):
    # A one-site relocation increases the projected support by one.
    q=(7,9)
    rows=[]
    for h in range(-170,171):
        pts=_sites(r,q,h,1+int(h>=-46))
        for pt in pts:rows.append(pt+r.vec())
    _check(len(rows)==558)
    rows.extend([rows[0]]*(2048-len(rows)))
    # h=170 is duplicated. Move its second site to h=171.
    other=rows.copy()
    pt=_sites(r,q,171,1)[0]
    other[557]=pt+other[557][2:]
    return ("seam",(rows,other),(q,(1,-1),(0,1),(15,1),(8,8),(1,0)))

def _arrange(r,pair,recipe,metadata):
    family,streams,focus=recipe
    # Signed isometry on keys + queries, permutation on output channels.
    sx=1-2*r.draw(2);sy=1-2*r.draw(2);swap=r.draw(2)
    def turn(x,y):return (sy*y,sx*x) if swap else (sx*x,sy*y)
    lane=r.perm(range(4))
    order=r.perm(range(2048))
    fixed=tuple(dict.fromkeys(turn(*scale(s,p))for p in focus for s in (1,-1)))
    _check(len(fixed)<=64 and set(fixed)<=set(GRID))
    extra=r.perm(q for q in GRID if q not in fixed)
    # First target and its opposite deliberately occupy the first and final quartiles.
    schedule=list(r.perm(fixed[2:]+extra[:64-len(fixed)]))
    schedule.insert(r.draw(16),fixed[0])
    schedule.insert(48+r.draw(16),fixed[1])
    if metadata is not None:metadata[family]=(tuple(map(lambda q:turn(*q),focus)),lane)
    for i,data in enumerate(streams):
        _check(len(data)==2048)
        rows=tuple(turn(*data[j][:2])+tuple(data[j][2+k]for k in lane)for j in order)
        yield (f"far{2*pair+i:02}", family, rows, tuple(schedule))

def _cases(seed_bytes,metadata):
    if type(seed_bytes)is not bytes or len(seed_bytes)!=32:raise ValueError("32 seed bytes required")
    for pair,key in enumerate(("translation","fan",256,"mass",340,"vanish8","transpose",512,"seam","vanish9",1024,2048)):
        rng=Stream(seed_bytes,pair)
        if isinstance(key,int):recipe=_fit(rng,key)
        elif key.startswith("vanish"):recipe=_vanish(rng,int(key[-1]))
        else:recipe={"translation":_anchor,"mass":_mass,"fan":_fan,"transpose":_square,"seam":_seam}[key](rng)
        yield from _arrange(rng,pair,recipe,metadata)


def cases(seed_bytes):
    yield from _cases(seed_bytes,None)
