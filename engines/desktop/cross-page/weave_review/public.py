"""Only test adapters for public arithmetic, the grouped builder and handmade rows."""
import sys, types
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from math import comb
ROOT=Path(__file__).resolve().parent.parent
def load(name,path):
    spec=spec_from_file_location(name,ROOT/path)
    mod=module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

# The prior review's self-contained arithmetic adapters. No tests run on import.
arith=load('_weave_test_arithmetic','stride_review/checks.py')
r,c=arith.receiver,arith.candidate
a=r.algebra
sys.modules['trial']=types.SimpleNamespace(r=r,c=c,s=None,reader=c.reader,need=c.need)
s=load('_weave_grouped','weave/sealer.py')
b=s.b
F=((1,1,0,0),(1,3,0,0),b.EYE[2],b.EYE[3])

def diff(origin,d,w,amount=1,order=2):
    for j in range(order+1):
        yield (origin[0]+j*d[0],origin[1]+j*d[1],*(amount*(-1)**j*comb(order,j)*v for v in w))

def lattice(mixed=True):
    yield from diff((-80,-80),(1,0),F[0])
    yield from diff((55,115),(0,1),F[1])
    if mixed:
        for j in range(2):
            yield from diff((-120+j,120),(0,1),b.EYE[0],(-1)**j,1)

def volume():
    for side,w in enumerate(((1,1,0,0),(1,0,0,0))):
        y=40*side
        for i in range(391):
            yield from diff((0,y),(4,0),w,128 if i<390 else 80,1)
        for j in range(5):
            yield from diff((11+j*j,y+2+j),(1,0),w,1,1)

def threshold():
    for j in range(5):
        yield from diff((-100,-80+2*j),(1,0),F[0],1+j,4)
        yield from diff((45+3*j,50),(0,1),F[1],2+j,4)

def pad(rows,dense=True):
    rows=list(rows)
    if dense:
        rows.extend((i-128,-127,0,0,0,0)for i in range(129))
    assert len(rows)<=2048 and all(len(row)==6 and max(map(abs,row))<=128 for row in rows)
    return tuple(rows)+((0,0,0,0,0,0),)*(2048-len(rows))

def repartition():
    plain=[]
    for i in range(40):
        plain.extend(diff((-125,-126+i),(7,0),F[0],1+i%4,4))
        plain.extend(diff((40+i,35),(0,7),F[1],1+(i+1)%4,4))
    A,B=[],[]
    for j,(x,y,h,k,_,__) in enumerate(plain):
        a,d=1+j%100,1+j//100
        A.extend([(x,y,h,k,0,0),(x,y,0,0,0,0)])
        B.extend([(x,y,h,k,-a,-d),(x,y,0,0,a,d)])
    return pad(A,False),pad(B[::-1],False)

def mixed(first=False):
    # Disjoint tiles. Each projected rank-one part is easy to factor.
    m=1 if first else 2
    for i in range(72 if first else 64):
        x,y=-110+i%8*23,-100+i//8*24
        for j in range(3):
            for k in range(m+1):
                a=1+(7*i*i+5*i+7*k+i*k)%16
                d=1+(11*i+3*i*i+5*j+3*i*j)%15
                h=(-1)**j*comb(2,j)*a
                g=(-1)**k*comb(m,k)*d
                yield x+j,y+k,h+g,h+3*g,0,0
