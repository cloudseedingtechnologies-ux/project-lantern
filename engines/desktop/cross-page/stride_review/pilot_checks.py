"""Direct public controls, without reading any study or generator data."""
from pathlib import Path
import math, sys, time, types, ast, struct, json
from collections import Counter
from hashlib import sha256

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT/'input/old'),str(ROOT/'study'),str(ROOT/'oblique')]
import importlib.util
_spec = importlib.util.spec_from_file_location("_stride_checked",HERE/"audit.py")
audit=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(audit)
import meter, regulated, numeric, packed
sources=types.ModuleType('sources')
sources.__dict__.update(meter=meter,numeric=numeric,packed=packed,clock=time.perf_counter_ns,
                        HERE=ROOT/'study',a=None,c=None,need=packed.need,digest=packed.digest)
sys.modules['sources']=sources
# Only the two public interpolation grids, the ray order and the Horner evaluator.
bank=types.ModuleType('bank')
bank.ALL=audit.G.QUERIES
bank.RAYS=audit.G.DIRECTIONS
bank.ray=audit.G._ray
bank.NODES={10:(-2027,-1863,-1548,-1107,-577,0,577,1107,1548,1863,2027),
            14:(-2037,-1948,-1774,-1522,-1204,-833,-426,0,426,833,1204,1522,1774,1948,2037)}
def eval_int(c,x):
    return sum(v*x**i for i,v in enumerate(c))
bank.eval_int=eval_int
sys.modules['bank']=bank
reader=types.ModuleType('reader')
def table(rows):
    grouped={}
    for x,y,*v in rows:
        group=grouped.setdefault((x,y),[0]*5)
        for i,z in enumerate((1,*v)):
            group[i]+=z
    return grouped,None
reader.table=table
sys.modules['reader']=reader
import weights, seal, candidate
need=audit.need


# Route the collector's sole c reference to the arithmetic reader. No run code.
reader.unpack=lambda rows:iter(rows)
oblique=types.ModuleType("oblique")
oblique.study=types.SimpleNamespace(c=candidate)
sys.modules['oblique']=oblique
sys.path.insert(0,str(ROOT/'stride'))
import receiver

def pad(rows,dense=False):
    rows=list(rows)
    if dense:
        rows.extend((i-128,-123,0,0,0,0) for i in range(129))
    need(len(rows)<=2048 and all(len(r)==6 and max(map(abs,r))<=128 for r in rows),'public input')
    return tuple(rows)+((0,0,0,0,0,0),)*(2048-len(rows))

def difference(order,c=1,x=0,y=0,u=1,v=0,multi=True):
    for j in range(order+1):
        z=(-1)**j*math.comb(order,j)*c
        while z:
            w=max(-128,min(128,z))
            yield x+j*u,y+j*v,w,-w if multi else 0,0,w if multi else 0
            z-=w

def controls():
    yield 'empty',pad([])
    yield 'maximum',((128,-128,128,-128,128,-128),)*2048
    yield 'direct_cancel',pad([(2,-7,15,-128,0,7),(2,-7,-15,128,0,-7)])
    yield 'projection',pad([(-128,128,51,2,-1,-1),(-127,113,-51,-2,1,1)])
    for n in (128,129,386,387,2048):
        rows = [(i%257-128,i//257-128,-128,7,1+i%121,21) for i in range(n)]
        yield 'support'+str(n),tuple(rows)+((-128,-128,0,0,0,0),)*(2048-n)
    for dense in (False,True):
        for order,c in ((13,3),(13,4),(14,1),(17,1)):
            yield f'diff{order}_{c}_{int(dense)}',pad(difference(order,c),dense)
    for ux,uy in ((127,127),(127,-127),(0,127),(127,1)):
        yield f'long{ux}_{uy}',pad(difference(2,1,-ux,-uy,ux,uy),True)
    for ypad in (-72,-70,-67):
        rows=list(difference(13,4,-128,-127,0,1,False))
        rows += [(-127+i//20,-100+i%20,0,0,0,0) for i in range(129)]
        rows += [(-128,ypad,0,0,0,0)]*(2048-len(rows))
        yield f'early{ypad}',tuple(rows)
    for edge in (0,-128):
        rows=[]
        for i in range(1023):
            x,y=i%257-128,2*(i//257)-128
            rows.extend([(x,y,128,-128,128,-128),(x,y+1,-128,128,-128,128)])
        rows += [(edge,128,1,0,0,0),(0,0,0,0,0,0)]
        yield f'fallback{edge}',tuple(rows)
    for same in (False,True):
        rows=[]
        for i in range(72):
            rows.extend(difference(4,1+i%10,-125,-128+i,7,0))
            rows.extend(difference(4,1+(i+3)%9,i+11,60,0,9,same))
        yield ('axes' if same else 'colors'),pad(rows)

def trial():
    buf=weights.make()
    for label,rows in controls():
        for t in audit.TAGS:
            tree,meta=receiver.build(t,rows)
            logs=[]
            for q in ((1,0),(15,1),(16,0),(0,-16),(-3,-4),(7,9),(-16,0),(0,1)):
                z=receiver.read(t,tree,buf,q)
                r=audit.sequence(t,tree,buf,q)
                if (z['units']!=r.count or z['trace']!=r.trace or z['peak']!=r.peak or z['mult']!=r.mult):
                    print('Mismatch',label,t,q,z['credits'],r.paid,z['peak'],r.peak,z['mult'],r.mult,
                          {k:n-r.count[k] for k,n in z['units'].items() if n!=r.count[k]},flush=True)
                    raise ValueError
                try:
                    audit.verify(t,tree,buf,q,z,stats=True)
                except Exception:
                    print(label,t,meta,q,z,flush=True)
                    raise
                logs.append(str(z['attempts'])+z['reason'])
            if t in ('Lines','Early') or label in ('axes','colors'):
                print(label,t,tree[0],meta['groups'],meta['terms'],meta['depth'],meta['quote'],*logs,flush=True)
if __name__=='__main__':
    trial()
