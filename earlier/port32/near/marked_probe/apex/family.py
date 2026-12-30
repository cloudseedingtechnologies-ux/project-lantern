"""Independent fixed Cartesian controls for finite-mark stress. Standard library."""
from pathlib import Path
import hashlib,json,struct
HERE=Path(__file__).resolve().parent
FACT=(1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13,5,2,1,8,10,11,9,2)
CASES=((36, (((5, 21), 2, 1), ((1, 11, 23), 18, 1), ((1, 2, 2, 4), 19, -1), ((1, 1, 1, 2, 3), 13, 1), ((1, 1, 2, 3, 4, 4), 20, 1), ((1, 1, 2, 3, 3, 4, 5), 13, -1))), (37, (((11,), 19, 1), ((16, 24), 0, -1), ((2, 4, 24), 1, 1), ((1, 1, 2, 3), 16, 1), ((1, 2, 2, 3, 14), 11, 1), ((1, 2, 2, 3, 4, 6), 6, -1))))
def polynomial(steps,shift):
    p=[1]
    for f in steps:p=[x-y for x,y in zip([0]*f+p,p+[0]*f)]
    if len(p)+shift>256:raise ValueError('support')
    return [0]*shift+p+[0]*(256-shift-len(p))
def add(c,p,k):
    return [x+k*y for x,y in zip(c,p,strict=True)]
def cases():
    b=(HERE.parent/'candidate.json').read_bytes()
    if hashlib.sha256(b).hexdigest()!='b9a88244e9372de36d9a16573e6ab1eb89626d1a7ae02e0d1c0196e13e7ba040':
        raise ValueError('source')
    d,_,(x,y,_u,_v)=json.loads(b)
    z=[3*h for h in polynomial(FACT[:34],36)]
    for n,(u,v,k)in enumerate([(59,14,3),(32,27,-1),(0,0,1),(24,11,1),(0,0,1),(17,0,1),(7,0,-1)],34):
        z=add(add(z,polynomial(FACT[:n],u),k),polynomial(FACT[:n],v),-k)
    for order,terms in CASES:
        w=[0]*256
        for seq,k,t in terms:w=add(w,polynomial(FACT[:order]+seq,k),t)
        rows=bytearray()
        for k,n in enumerate(d):
            lanes=[divmod(c[k],n)for c in [x,y,z,w]]
            for i in range(n):
                values=[a+int(i<r)for a,r in lanes]
                if max(map(abs,values))>128:raise ValueError('column')
                rows.extend(struct.pack('<5h',k-128,*values))
        yield bytes(rows)
