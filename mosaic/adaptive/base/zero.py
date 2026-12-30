"""Extra exact-zero controls. Projected cancellation from opposite nonzero sites."""
import hashlib
from fresh import Draw,pack
def cases(seedhex):
    seed=hashlib.sha256(b'zero/1'+bytes.fromhex(seedhex)).digest()
    for i in range(8):
        r=Draw(seed,i)
        ords=r.mix(range(-128,129)); ys=ords[:4]
        pairs=r.mix(range(128));moves={}
        for j in range(1<<(i%4)):
            k=2*pairs[j]; y=ys[r.pick(4)]
            for x in [k,k+1]:moves[x,y]=(k-128,ords[j+4])
        V=[]
        for _ in range(128):
            u=[r.sign()*(r.pick(189)+1) for _ in range(4)]
            V.extend([u,[-t for t in u]])
        rows=[]
        for y in ys:
            for k,t in enumerate(V):
                p=moves.get((k,y),(k-128,y))
                if i%2:p=p[::-1]
                a=[max(-128,z-128)+r.pick(257-abs(z)) for z in t]
                rows.extend([p+tuple(a),p+tuple(v-u for v,u in zip(t,a))])
        qs=[(0,j) for j in (-15,-9,-6,-1,1,6,9,15)]+[(1,j) for j in (-15,-7,-2,-1,1,2,7,15)]
        if i%2:qs=[q[::-1] for q in qs]
        yield 'zero%02d'%i,'zero',pack(r.mix(rows)),r.mix(qs)

