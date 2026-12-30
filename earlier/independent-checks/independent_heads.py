"""Reconstruct the deterministic ten-token inputs, recompute exact-target approximations
in Decimal and separately reconstruct scheduled float32 bytes. Does not import kit code.
Use with Lantern_Total_Error/numerics/returns.f32le. This is a high precision cross-check,
not a directed interval proof. Compare two working precisions. Python 3.12 or 3.13.
"""
from decimal import Decimal as D, localcontext
from pathlib import Path
from struct import pack,unpack
import sys,json,math,hashlib
def fp(x):
    return unpack('<f',pack('<f',x))[0]
def case(i):
    state=(2654435761*(i+1))%(2**32)
    def draw(n):
        nonlocal state
        state=(1664525*state+1013904223)%(2**32)
        return state*n//2**32
    s=[draw(161)-80 for _ in range(8)]+[draw(25)-[512,256,96,0,768][i%5] for _ in range(2)]
    v=[[draw(129)-64+(i%3)*24 for _ in range(64)] for _ in range(10)]
    return s,v
def check(i,b):
    s,v=case(i)
    step=2**((i//5)%4)
    def quant(x):return ((x+step//2)//step)*step
    t=list(map(quant,s[:8]))
    weights=[fp(math.exp((j-max(t))/64)) for j in t]
    den=0
    for w in weights:den=fp(den+w)
    raw=[]
    for col in zip(*v):
        accum=0
        for x,w in zip(col,weights):accum=fp(accum+fp(quant(x)*w/64))
        raw.append(fp(accum/den))
    actual=unpack('<64f',b)
    assert pack('<64f',*[y+(.25 if i%7==0 else 0) for y in raw])==b
    def judge(precision):
        with localcontext() as ctx:
            ctx.prec=precision
            e=[(D(j)/64).exp() for j in s]
            a=[sum(x*w for x,w in zip(col,e))/(sum(e)*64) for col in zip(*v)]
            def gap(vec):
                return sum((100*(D(x)-y)**2-y*y) for x,y in zip(vec,a))
            return [gap(values)<=0 for values in [raw,actual]]
    a=judge(75)
    assert a==judge(120)
    return dict(trial=i,offset=(i%7==0),base_ok=a[0],returned_ok=a[1])
data=Path(sys.argv[1]).read_bytes()
assert len(data)==60*256
rows=[check(i,data[i*256:i*256+256]) for i in range(60)]
print(json.dumps(dict(returns_sha256=hashlib.sha256(data).hexdigest(),correct=sum(r['returned_ok'] for r in rows),
    offset_failed=[r['trial'] for r in rows if r['offset'] and not r['returned_ok']],
    already_failed=[r['trial'] for r in rows if r['offset'] and not r['base_ok']],
    changed=[r['trial'] for r in rows if r['returned_ok']!=r['base_ok']],rows=rows),indent=2))
