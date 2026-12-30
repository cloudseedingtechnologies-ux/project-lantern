"""Numerical ROM for Horizon. Compose the pinned Orbit bank and two shorter precision levels."""
from pathlib import Path
import sys,functools
D=Path(__file__).resolve().parent
O=D.parent/'orbit9'
sys.path.insert(0,str(O))
import powers as power
import reader as old, kernel as ok
from powers import Meter,Stop,sha,need
from collections import Counter
AXIS=33*514
RANGE=range(-128,129)
PREC=(105,348,532)
BANKS=(129*32,129*63,129*85)
def build():
    p,a=power.build()
    raw=p[:power.HIGH]
    rows=[];small=[];mid=[]
    m=Meter(20000);op=m.op
    for j in range(129):
        w=raw[83*129+j*2:83*129+j*2+2]+raw[83*j:83*j+83]
        v=int.from_bytes(w,'little')
        mid.append(w[22:])  # Q496 with 176 low bits removed
        small.append(op('RShift',v,429).to_bytes(32,'little'))
    for k in range(-16,17):
        v=[0]*257
        for i in range(1,129):
            v[128+i]=op('Add',v[127+i],k)
            v[128-i]=op('Sub',v[129-i],k)
        rows.append(b''.join(x.to_bytes(2,'little',signed=True) for x in v))
    # Orbit already accounted for F532 constants. Setup includes both low and middle constants.
    fixed=[]
    for f in PREC[:2]:
        fixed += [op('LShift',15,f),op('LShift',1,f),op('LShift',1,f-1)]
    bank=(b''.join(small),b''.join(mid),raw,b''.join(rows))
    need(tuple(map(len,bank))==(*BANKS,AXIS),'ROM shape')
    total=sum(map(len,bank))+a['mask_bytes']+sum((v.bit_length()+7)//8 for v in fixed)
    need(total<=69649,'public')
    counts=Counter(a['units']);counts.update(m.units)
    return bank,dict(price=m.credits+a['start'],units=dict(counts),public=total,
        program=[sha(x)for x in bank],mult=max(a['mult'],m.mul_width),width=max(a['width'],m.width))
@functools.lru_cache(maxsize=1)
def public():return build()[0]
class Reader(power.Lookup):
    def __init__(self,bank,m):
        self.choices=bank
        super().__init__(bank[2],m)
    def begin(self):
        super().begin()
    def axis(self,u):
        i=u+16;at=i*514
        self.bank=self.choices[3]
        # One power per possible value of the query coefficient, shared if a=b.
        return b''.join(self.block(7*i+j,at+82*j,82 if j<6 else 22)for j in range(7))
    def start(self,f):
        self.begin()
        self.bank=self.choices[PREC.index(f)]
    def near(self,i):
        p=i%2*32
        return int.from_bytes(self.block(i//2,64*(i//2),64 if i<128 else 32)[p:p+32],'little')
    def medium(self,i):
        return int.from_bytes(self.block(i,63*i,63),'little')
