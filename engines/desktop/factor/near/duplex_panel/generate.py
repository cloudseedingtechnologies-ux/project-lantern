"""Seeded physical inputs only. No model imports or verdict computations."""
import hashlib, json, struct
from math import comb
from pathlib import Path
PIN="78cd74ef4a30fb36ad48424576b9a4cce148f7e7734cbd6264ce91a6cb6d580a"
F=(1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13,5,2)
def need(v):
    if not v:raise ValueError("duplex synthetic panel")
class Draw:
    def __init__(self,s,i):
        self.g=struct.iter_unpack('<I',hashlib.shake_256(b'Lantern-transfers\0'+s+bytes([i])).digest(131072))
    def pick(self,n):return next(self.g)[0]%n
    def sign(self):return 1-2*self.pick(2)
    def mix(self,x):
        for i in range(len(x)-1,0,-1):
            j=self.pick(i+1)
            x[i],x[j]=x[j],x[i]
        return x
def tiny(n,draw):
    p=[1]
    for h in F[:n]:p=[a-b for a,b in zip([0]*h+p,p+[0]*h)]
    k=draw.pick(257-len(p))
    return [0]*k+p+[0]*(256-k-len(p))
def wire(rows):
    need(len(rows)==2048 and all(-128<=k<=128 for r in rows for k in r))
    return b''.join(struct.pack('<5h',*r)for r in rows)
def hard(d,n,pair,far):
    # Group sums, occupancy and query direction remain matched within a pair.
    step=d.sign();base=d.pick(258-len(n))-128
    signed=[d.sign()for _ in range(4)]
    order=d.mix([0,1,2,3])
    if far:
        a=tiny(33,d);b=tiny(34,d)
        shifts=[a,[-x for x in a],b,[-x for x in b]]
        qs=[1,2,far,-1]
    else:
        shifts=[[0]*len(n) for _ in range(4)]
        qs=[1,2,-1,-2]
    ticks=tuple(d.mix([step*q for q in qs]))
    for c in d.mix(pair):
        rows=[]
        for k,(z,m) in enumerate(zip(c,n,strict=True)):
            lanes=[divmod(s*(z+shifts[i][k]),m)for i,s in zip(order,signed)]
            for j in range(m):
                rows.append((step*(base+k),*(x+int(j<r) for x,r in lanes)))
        yield wire(d.mix(rows)),ticks
def easy(d,i):
    support=(2,5,7,15,21,45,62,63,64,127,190,257)[i]
    keys=d.mix(list(range(-128,129)))[:support]
    rows=[]
    if i in (0,7,9):
        for j in range(1024):
            u=[d.pick(257)-128 for _ in range(4)]
            for s in (1,-1):rows.append((keys[j%support],*(s*x for x in u)))
        family='balanced'
    elif i in (1,5,8):
        for j in range(512):
            for k in range(4):
                rows.append((keys[j%support],127+int(k==0),-65-int(k!=0),-109+int(k==0),69+int(k!=0)))
        family='ties'
    elif i in (3,4,10):
        n={3:14,4:16,10:17}[i]
        start=d.pick(258-support)-128
        for j in range(n+1):
            m=(comb(n,j)+127)//128
            x,r=divmod((-1)**j*comb(n,j),m)
            for k in range(m):
                u=x+int(k<r);rows.append((start+j,u,-u,0,0))
        rows.extend((start+j,0,0,0,0)for j in range(n+1,support))
        while len(rows)<2048:rows.append((start+d.pick(support),0,0,0,0))
        family='difference'
    else:
        for j in range(2048):
            a=128*d.sign();x=d.pick(257)-128
            rows.append((keys[j%support],a,x,-a,-x if i==11 else 0))
        family='ordinary'
    need(len(set(r[0]for r in rows))==support)
    s=d.sign()
    return family,wire(d.mix(rows)),tuple(d.mix([s,2*s,16*s,-s*(1+d.pick(16))]))
def cases(seed_bytes):
    need(type(seed_bytes)is bytes and len(seed_bytes)==32)
    b=Path(__file__).with_name('data.json').read_bytes()
    need(hashlib.sha256(b).hexdigest()==PIN)
    src=json.loads(b)
    rng=Draw(seed_bytes,200)
    i=0
    for far,pool in zip((3,4,5),src['three'],strict=True):
        for pair in rng.mix(pool)[:3]:
            for raw,qs in hard(Draw(seed_bytes,i),[8]*256,pair,far):
                yield f'duplex{i:02d}','triple'+str(far),raw,qs
                i+=1
    for n,pair in rng.mix(src['opposite']):
        for raw,qs in hard(Draw(seed_bytes,i),n,pair,0):
            yield f'duplex{i:02d}','reflection',raw,qs
            i+=1
    for j in range(12):
        label,raw,qs=easy(Draw(seed_bytes,i),j)
        yield f'duplex{i:02d}',label,raw,qs
        i+=1
    need(i==48)
