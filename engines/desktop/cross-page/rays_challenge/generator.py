"""Eight independent integer streams for the entire legal query sweep."""
from math import gcd
import random

_N = 2048


def _pt(r, d):
    return r.randint(-d,d), r.randint(-d,d)


def _times(c, v):
    return tuple(c*t for t in v)


def _vector(r, d):
    return (r.randint(1,d), *(r.randint(-d,d) for _ in range(3)))


def _finish(r, rows):
    m = _N-len(rows)
    if m < 0:
        raise ValueError("row budget")
    for _ in range(m//2):
        k, v = _pt(r,108), _vector(r,128)
        rows.extend((k+v, k+_times(-1,v)))
    if m%2:
        rows.append(_pt(r,108)+(0,0,0,0))
    return rows


def _p(hs, base=(1,)):
    p = list(base)
    for h in hs:
        p = [a-b for a,b in zip(p+[0]*h, [0]*h+p)]
    return p


def _line(p, u, v, center):
    out = []
    for i,c in enumerate(p):
        if c:
            t = i-(len(p)-1)//2
            k = center[0]+t*u[0], center[1]+t*u[1]
            z = _times(c,v)
            m = (max(map(abs,z))+127)//128
            out.extend(k+tuple((a+j)//m for a in z) for j in range(m))
    return out


def _product(steps):
    table = {(0,0):1}
    for dx,dy in steps:
        updated=table.copy()
        for (x,y),c in table.items():
            k=x+dx,y+dy
            updated[k]=updated.get(k,0)-c
        table={k:c for k,c in updated.items() if c}
    cx,cy = ((min(k[i] for k in table)+max(k[i] for k in table))//2 for i in (0,1))
    return [(x-cx,y-cy,c) for (x,y),c in sorted(table.items())]


def _stamp(rows, pattern, center, v, scale=1):
    rows.extend((center[0]+scale*x, center[1]+scale*y, *_times(c,v))
                for x,y,c in pattern)


def _mixed(r):
    rows=[]
    for i in range(_N):
        a,b,c,d = (r.randint(-30,30) for _ in range(4))
        rows.append((*_pt(r,128), 2*a+2*b+int(i==0), a-b+2*c, 3*c-d, a+b+c+d))
    return rows


def _fan(r, radius):
    normals = [(a,b) for a in range(radius+1) for b in range(-radius,radius+1)
               if a+abs(b)<=radius and gcd(a,b)==1 and (a>0 or b>0)]
    pattern = _product([(-b,a) for a,b in normals])
    rows = []
    if radius==4:
        for _ in range(21):
            _stamp(rows, pattern, _pt(r,94), _vector(r,100), r.randint(1,3))
        p=_p(range(1,19))
        rows.extend(_line(p,(1,0),(3,-2,1,4),_pt(r,36)))
        rows.extend(_line(p,(0,1),(-2,4,2,-1),_pt(r,36)))
    else:
        for _ in range(3):
            _stamp(rows, pattern, _pt(r,65), _vector(r,29), r.randint(1,3))
    return rows


def _switches(r):
    directions=((1,1),(1,2),(0,-1))
    pattern=_product(directions)
    rows=[]
    for _ in range(260):
        _stamp(rows,pattern,_pt(r,105),_vector(r,128),r.randint(1,6))
    vectors=((7,4,-2,3),(3,-6,1,5),(1,4,-3,5))
    p=_p((1, *range(1,15)))
    for i,v in enumerate(vectors):
        u=directions[(i+1)%3]
        w=directions[(i+2)%3]
        x,y=_pt(r,13)
        rows.extend(_line(p,u,v,(x,y)))
        rows.extend(_line(p,u,_times(-1,v),(x+w[0],y+w[1])))
    return rows


def _braid(r):
    # A random table with zero row and column sums on an oblique integer grid.
    s=r.sample(range(-40,41),40)
    t=r.sample(range(-40,41),42)
    latent=[[tuple(r.randint(-32,32) for _ in range(4)) for _ in t] for _ in s]
    rows=[]
    for i,a in enumerate(s):
        for j,b in enumerate(t):
            v=tuple(latent[i][j][k]-latent[i-1][j][k]-latent[i][j-1][k]+latent[i-1][j-1][k]
                    for k in range(4))
            rows.append((a+2*b,a-b,*v))
    p=_p(range(1,18))
    x,y=_pt(r,40)
    v=(8,-5,2,3)
    rows.extend(_line(p,(1,0),v,(x,y)))
    rows.extend(_line(p,(1,0),_times(-1,v),(x,y+1)))
    return rows


def _matched(r):
    rows=[]
    for _ in range(630):
        x=r.randint(-128,128)
        y,z,w=sorted(r.sample(range(-128,129),3))
        a,b=_vector(r,64),_vector(r,64)
        rows.extend(((x,y,*a),(x,z,*b),(x,w,*(-u-v for u,v in zip(a,b)))))
    tail=tuple(range(1,10))
    p=_p((1,10,12)+tail)
    q=_p((2,4,15)+tail)
    x,y=_pt(r,80)
    v=(12,9,-3,2)
    rows.extend(_line(p,(1,0),v,(x,y)))
    rows.extend(_line(q,(1,0),_times(-1,v),(x,y+1)))
    return rows


def _resonance(r):
    rows=[]
    for _ in range(110):
        steps=[]
        for u in (2,5,-4):
            h=r.randint(1,4)
            steps.append((h*u,h))
        _stamp(rows,_product(steps),_pt(r,74),_vector(r,128))
    d=(128,0,0,0,-1024,0,0,0,-12,0,0,0,1024,0,0,0,-128)
    rows.extend(_line(_p(range(1,13),d),(1,0),(1,-1,1,1),_pt(r,60)))
    return rows


def _tickets(r,n):
    p=_p(range(1,n+1))
    offset=r.randint(-30,30)-(len(p)-1)//2
    pos,neg=[],[]
    for i,c in enumerate(p):
        (pos if c>0 else neg).extend([offset+i]*abs(c))
    while len(pos)<256:
        k=r.randint(-125,125)
        pos.append(k)
        neg.append(k)
    assert len(pos)==len(neg)==256
    r.shuffle(pos)
    r.shuffle(neg)
    return pos,neg


def _coupling(r):
    rows=[]
    for v in ((3,2,5,-1),(2,7,-3,1),(5,1,3,6),(4,-2,-5,-1)):
        x1,x2=_tickets(r,18)
        y1,y2=_tickets(r,17)
        rows.extend((x,y,*v) for x,y in zip(x1,y1))
        rows.extend((x,y,*_times(-1,v)) for x,y in zip(x2,y2))
    return rows


def generate(seed_bytes):
    """Yield (name, family, physical). No query selection or response evaluation."""
    designs=(_mixed,lambda r:_fan(r,4),lambda r:_fan(r,5),_switches,
             _braid,_matched,_resonance,_coupling)
    labels=("mixed","mosaic","nulls","switches","braid","matched","resonance","coupling")
    for i,(family,build) in enumerate(zip(labels,designs)):
        r=random.Random(b"rays-v1/"+bytes([i])+seed_bytes)
        rows=_finish(r,build(r))
        lanes=list(range(4))
        r.shuffle(lanes)
        signs=tuple(r.choice((-1,1)) for _ in range(4))
        r.shuffle(rows)
        physical=tuple((x,y,*(s*v[j] for j,s in zip(lanes,signs))) for x,y,*v in rows)
        yield f"r{i:02d}_{family}", family, physical
