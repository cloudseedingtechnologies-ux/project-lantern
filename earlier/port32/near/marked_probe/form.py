"""Generate two four-lane legal inputs. No query scores needed."""
from pathlib import Path
import sys,struct
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lens_audit'))
from lens_edge import FACTORS, witness
def streams():
    main=witness(1)
    p=[1]
    co=[0]*256
    fixes=dict(enumerate([(62,13,1),(1,0,1),(69,56,-1),(1,0,1),(62,17,-2),(28,1,-1),(0,0,1),(26,6,1),(1,0,-1)],30))
    for n,f in enumerate(FACTORS,1):
        p=[u-v for u,v in zip([0]*f+p,p+[0]*f)]
        if n==30:co[:len(p)]=[5*x for x in p]
        if n in fixes:
            a,b,m=fixes[n]
            for i,x in enumerate(p):co[i+a]+=x*m;co[i+b]-=x*m
        if n==38:tail=[u-v for u,v in zip([0]+p,p+[0])]
        if n==40:aux=p+[0]*(256-len(p))
    def lane(v,i):return v//8+(i%8<v%8)
    for s in range(2):
        y=co.copy()
        for i,x in enumerate(tail):y[i]+=x*s
        yield b''.join(struct.pack('<5h',k,x,lane(y[i//8],i),lane(aux[i//8],i),lane(aux[i//8],i))
                   for i,(k,x,*rest)in enumerate(main))
