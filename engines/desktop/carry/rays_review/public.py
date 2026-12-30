"""Public numerical adapters. No scored or experiment module is executed."""
import sys,time,types
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
from math import comb

ROOT=Path(__file__).resolve().parent.parent

def load(name,path):
    spec=spec_from_file_location(name,ROOT/path)
    mod=module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

audit=load('_rays_checker','rays_review/audit.py')
p=load('_public_weave_arithmetic','weave_review/public.py')
r,c,s=p.r,p.c,p.s
sys.modules['sealer']=s
sys.modules['run_all']=types.SimpleNamespace(s=None,r=r,c=c,reader=c.reader,w=s,
    build=lambda rows,t:s.build(t,rows),need=c.need,clock=time.perf_counter_ns,digest=p.arith.packed.digest)
x=load('_rays_ext','rays/extension.py')
sys.modules['extension']=x
bank=load('_rays_bank','rays/bank.py')
need=audit.need

def masked(order=13,multiplier=3,bkg=450):
    rows=[]
    for j in range(bkg):
        h,k=j%257-128,2*(j//257)-128
        a,b,d,e=1,1+j%119,1+(j//119),-128
        rows.extend([(h,k,a,b,d,e),(h,k+1,-a,-b,-d,-e)])
    for j in range(order+1):
        z=multiplier*comb(order,j)*(-1)**j
        while z:
            h=max(-128,min(z,128))
            rows.append((j,114,h,-h,0,h))
            z-=h
    return p.pad(rows,False)

def tree_for(t,rows,buf):
    return bank.build(rows,buf) if t=='RayBank' else x.build(rows,t)

def call(t,tree,buf,q,cap=24576,stats=True):
    return (bank.read if t=='RayBank' else x.read)(tree,buf,q,cap,stats)

def seven():
    # Lowest visible homogeneous term has seven distinct zeros. Every one
    # is lifted by a separate eighth-order term in a generic direction.
    from collections import Counter
    product={(0,0):1}
    for i,j in [(1,0),(0,1),(1,1),(1,-1),(2,1),(1,2),(1,-2)]:
        t=Counter(product)
        for (x,y),v in product.items():t[x+i,y+j]-=v
        product={k:v for k,v in t.items() if v}
    z=[]
    for k in range(400//len(product)+1):
        for (x,y),v in product.items():
            z.append((-120+15*(k%8)+x,-114+16*(k//8)+y,v,0,0,0))
    for j in range(9):
        z.append((40+5*j,50+7*j,(-1)**j*comb(8,j),0,0,0))
    return p.pad(z,False)

def large():
    # 22 disjoint blocks of thirteen differences, alternating signs.
    # Expose a full eight-slot body for primitive query (1,1).
    z=[]
    for i in range(100):
        z.extend([(-128+i,80,1,0,0,0),(-127+i,79,-1,0,0,0)])
    for k in range(22):
        for j in range(14):
            z0=comb(13,j)*(-1)**(j+k)
            t=-154+14*k+j
            while z0:
                v=max(-128,min(128,z0))
                z.append((t//2,t-t//2,v,0,0,0))
                z0-=v
    return p.pad(z,False)
