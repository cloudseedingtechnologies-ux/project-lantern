"""Post-hoc mosaic replication v1. Eight physical inputs, four exact matched pairs."""
from collections import defaultdict
from math import gcd
import random

_N=2048
_ZERO=(0,0,0,0)
_X,_Y,_D,_A=(1,0),(0,1),(1,1),(1,-1)


def _normals(r):
    return tuple((a,b) for a in range(r+1) for b in range(-r,r+1)
                 if a+abs(b)<=r and gcd(a,b)==1 and (a or b>0))


def _product(normals,change=None,pitch=1):
    # Convolve signed pairs. Center the integer support, with a common
    # half-tick offset preserved for odd-pitch variants of one product.
    table={(0,0):1}
    for n in normals:
        a,b=n
        h=pitch if n==change else 1
        out=table.copy()
        for (x,y),c in table.items():
            k=x-b*h,y+a*h
            out[k]=out.get(k,0)-c
        table={k:c for k,c in out.items() if c}
    cx,cy=((min(k[j] for k in table)+max(k[j] for k in table))//2 for j in (0,1))
    return tuple((x-cx,y-cy,c) for (x,y),c in sorted(table.items()))


def _offset(r,size):
    return r.randint(-size,size),r.randint(-size,size)


def _times(m,v):
    return tuple(m*x for x in v)


def _terms(pattern,center,scale,v):
    a,b=center
    return [(a+scale*x,b+scale*y,*_times(c,v)) for x,y,c in pattern]


def _carriers(r,axes,step):
    p=[1]
    for h in range(1,17):
        p=[a-b for a,b in zip(p+[0]*h,[0]*h+p)]
    out=[]
    for (dx,dy),v in zip(axes,((4,-2,1,3),(3,1,-2,4))):
        x,y=_offset(r,11)
        for i,c in enumerate(p):
            if c:
                a,b=x+(i-68)*dx,y+(i-68)*dy
                out.append((a,b,*_times(c,v)))
                out.append((a+step[0],b+step[1],*_times(-c,v)))
    return out


def _translations(r):
    # Same ten scalar products, vectors, scales and weak carriers. Move
    # only the product centers between the two underlying cases.
    specs=[]
    for normal in _normals(3)+(None,None):
        scale=2 if len(specs)==9 else 1
        v=(r.randint(1,42),*(r.randint(-42,42) for _ in range(3)))
        specs.append((_product(_normals(4),normal,3),scale,v))
    weak=_carriers(r,(_X,_Y),_A)
    spread=[(x+r.randint(-2,2),y+r.randint(-2,2))
            for y in (-12,12) for x in (-30,-15,0,15,30)]
    dense=r.sample([(x,y) for x in range(-1,3) for y in range(-1,3)],len(specs))
    streams=[]
    for centers in (spread,dense):
        rows=weak.copy()
        for (stencil,scale,v),k in zip(specs,centers):
            rows.extend(_terms(stencil,k,scale,v))
        streams.append(rows)
    # Same neutral-padding positions by contribution index across both cases.
    source=r.sample(range(len(streams[0])),_N-len(streams[0]))
    for rows in streams:
        rows.extend(rows[j][:2]+_ZERO for j in source)
    return streams


def _branches(r):
    # Independent invertible mixing of families with eight shared normals.
    vectors=((3,3,2,2),(3,2,3,2),(-1,-1,-1,-1),(-2,-2,-1,0))
    anchors=((-13,-13),(13,-13),(-13,13),(13,13))
    rows=_carriers(r,(_D,_A),_Y)
    for (a,b),v,(x,y) in zip(((1,3),(3,1),(2,3),(3,2)),vectors,anchors):
        stencil=_product(_normals(3)+((a,b),(a,-b)))
        for j,(i,k) in enumerate(r.sample([(i,k) for i in range(-3,4) for k in range(-3,4)],4)):
            rows.extend(_terms(stencil,(x+i,y+k),1+j%3,_times(r.randint(1,24),v)))
    return rows


def _combination(r):
    # A centered, signed combination of three odd pitches removes two
    # lower terms. Sum the overlapping arrays before splitting into ticks.
    table=defaultdict(lambda:[0]*4)
    centers=r.sample([(x,y) for x in range(-3,4) for y in range(-3,4)],36)
    for n in (_X,_Y,_D,_A):
        stencils=[(_product(_normals(4),n,h),factor) for h,factor in ((1,10),(3,-5),(5,1))]
        for _ in range(9):
            k=centers.pop()
            v=(r.randint(1,2),*(r.randint(-2,2) for _ in range(3)))
            for stencil,m in stencils:
                for x,y,*payload in _terms(stencil,k,1,_times(m,v)):
                    dest=table[x,y]
                    for j,c in enumerate(payload):
                        dest[j]+=c
    rows=_carriers(r,(_X,_Y),_D)
    for k,v in sorted(table.items()):
        if any(v):
            m=(max(map(abs,v))+127)//128
            rows.extend(k+tuple((c+i)//m for c in v) for i in range(m))
    return rows


def _pair(r,rows):
    if len(rows)>_N:
        raise ValueError("row capacity")
    base=len(rows)
    rows.extend(rows[r.randrange(base)][:2]+_ZERO for _ in range(_N-base))
    grouped=defaultdict(list)
    for x,y,*v in rows:
        grouped[x,y].append(v)
    other=[]
    for k,parts in sorted(grouped.items()):
        total=list(map(sum,zip(*parts)))
        for left in range(len(parts)-1,-1,-1):
            # Reserve enough capacity for all remaining rows in each lane.
            u=tuple(r.randint(max(-128,s-128*left),min(128,s+128*left)) for s in total)
            other.append(k+u)
            total=[s-v for s,v in zip(total,u)]
        assert not any(total)
    r.shuffle(rows)
    r.shuffle(other)
    return tuple(rows),tuple(other)


def generate(seed_bytes):
    """Yield (name, family, physical). Consecutive even/odd indices are twins."""
    r=random.Random(b"replicate-v1/"+seed_bytes)
    groups=(*_translations(r),_branches(r),_combination(r))
    for i,(family,rows) in enumerate(zip(("spread","dense","branches","combination"),groups)):
        for j,stream in enumerate(_pair(r,rows)):
            yield f"s{2*i+j:02d}_{family}",family,stream
