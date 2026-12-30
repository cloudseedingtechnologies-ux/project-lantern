"""Self-constructed finite differences only, with arithmetic-only adapters."""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from itertools import product
from collections import Counter
from math import comb
import sys,types

ROOT=Path(__file__).resolve().parent.parent

def load(name,path):
    spec=spec_from_file_location(name,ROOT/path)
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

pub=load('_stamp_arithmetic','rays_review/public.py')
sys.modules['trial_grid']=types.SimpleNamespace(x=pub.x,s=None,w=pub.x.w,r=pub.r,c=pub.c,reader=pub.c.reader,need=pub.need)
m=load('_stamps','stamps/motifs.py')
x,r,a,c=m.x,m.r,m.a,m.c
s=pub.s
need=pub.need
K=((0,1),(1,0),(9,-2),(9,-1),(9,1),(9,2))
tag=(1,0,0,0)

def stencil(steps):
    coeff=Counter()
    for bits in product((0,1),repeat=len(steps)):
        x=sum(v[0]*t for v,t in zip(steps,bits,strict=True))
        y=sum(v[1]*t for v,t in zip(steps,bits,strict=True))
        coeff[x,y]+=(-1)**sum(bits)
    return {p:c for p,c in coeff.items() if c}

def labels(steps):
    return tuple(sorted(x.TABLE.index((v,-u) if v>0 else (-v,u)) for u,v in steps))

def example(overlap=False,odd=False,h=1):
    steps=K+(((9,4),) if odd else ())
    applied=tuple((9,0) if t==(1,0) and overlap else t for t in steps)
    applied=tuple((h*u,h*v)for u,v in applied)
    kernel=stencil(applied)
    step_y=sum(abs(v)for u,v in applied)+1
    total=1+390//len(kernel)
    starts=[(0,-120+step_y*j) for j in range(total)]
    rows=[]
    for i,(x0,y0)in enumerate(starts):
        for (u,v),t in kernel.items():
            rows.append((x0+u,y0+v,(1+(i%2))*t,0,0,0))
    shift=(9,5)
    corner=(54,60)
    for j in range(len(steps)+2):
        v=comb(len(steps)+1,j)*(-1)**j
        rows.append((corner[0]+9*j,corner[1]+5*j,v,0,0,0))
    rows=pub.p.pad(rows,False)
    expected=[(tuple(sorted((h*u,h*v)for u,v in steps)),{(x+k,y):(1+(i%2),0,0,0)for i,(x,y)in enumerate(starts)
                                   for k in range(9 if overlap else 1)}),
              ((shift,)*(len(steps)+1),{corner:tag})]
    return rows,expected
