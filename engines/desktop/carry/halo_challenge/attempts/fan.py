from runpy import run_path
from pathlib import Path
globals().update({k:v for k,v in run_path(str(Path(__file__).with_name('relative.py'))).items() if not k.startswith('__')})

def fan(runspec,roots,W):
    p=prod(runspec)
    lo=sum(min(h,0) for h in roots)
    hi=sum(max(h,0) for h in roots)+len(p)
    x0=(W-hi-lo)//2
    assert hi-lo<=W
    polys=[{x0+i:u for i,u in enumerate(p) if u}]
    for h in roots:
        nxt=[{} for _ in range(len(polys)+1)]
        for j,poly in enumerate(polys):
            for i,u in poly.items():
                nxt[j+1][i]=nxt[j+1].get(i,0)+u
                nxt[j][i+h]=nxt[j].get(i+h,0)-u
        polys=nxt
    return tuple(tuple(poly.get(i,0) for i in range(W)) for poly in polys)

def examples(h):
    from itertools import chain
    W=256
    roots=tuple(range(-3*h,3*h+1,h))
    scale=lambda b: sum(9-log2(abs(b-j)) for j in roots)
    ss=[scale(b) for b in range(-15,16) if b not in roots]
    print('roots',roots,'powers',min(ss),max(ss))
    for spec in ((17,9,1),(16,10,2),(15,9,4),(14,10,5),(15,8,5),(13,8,6,3),(15,9,3),(14,9,3),(16,8,3),(14,9,4),(14,10,3,1),(15,8,3,1),(17,9,2)):
        if len(prod(spec))+12*h>W: continue
        layers=fan(spec,roots,W)
        print(spec, round(820-log2(value(runs(*spec)))+max(ss),1), [max(map(abs,u)) for u in layers][:4])
def calibrate():
    for h in (1,3,4,5): examples(h)
if __name__=='__main__': calibrate()
