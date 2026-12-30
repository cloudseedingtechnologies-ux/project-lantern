"""Constant bank for the two signed query paths. Logical numerical price includes startup."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import operator, runpy
HERE=Path(__file__).resolve().parent
TARIFF=HERE.parent/'demand6/charge_gate.py'
def need(x,k):
    if not x:raise ValueError(k)
def sha(b):return sha256(b).hexdigest()
need(sha(TARIFF.read_bytes())=='adb77d169b8234faecee1ed91d7c33cdc39b6101ce92c46ae1cda0c985b40b66','numerical tariff')
T=runpy.run_path(str(TARIFF))
T['OPS']['FloorDiv']=operator.floordiv
Meter,Stop=T['Meter'],T['Stop']
BASE='6b0fb3aa11c840d41a990e68f3f8dc131df0f5f4f844a8093d313ac49e2b909d'
HIGH=10965
LOW=4128
FP=532
FAST=108
def build():
    """Compute A and C once by a Q704 ladder and pack both projections in display order."""
    m=Meter(20000)
    g=m.op
    mask=g("Sub",g("LShift",1,352),1)
    unit=g("LShift",1,704)
    def seed(negative):
        y=unit
        for i in range(64,0,-1):
            z=g("LShift",i,9)
            if negative:z=g("USub",z)
            y=g("Add",unit,g("FloorDiv",y,z))
        return y
    def limb(x):return g("RShift",x,352),g("BitAnd",x,mask)
    def times(x,y):
        h,l=x;a,b=y
        carry=g("RShift",g("Mult",l,b),352)
        cross=g("Add",g("Mult",h,b),g("Mult",l,a))
        return g("Add",g("Mult",h,a),g("RShift",g("Add",cross,carry),352))
    table={0:unit}
    for sign in (1,-1):
        x=seed(sign<0)
        if sign==1:
            table[1]=x;p=limb(x)
            for j in range(2,65):
                x=times(limb(x),p)
                table[j]=x
        else:
            for _ in range(6):
                p=limb(x);x=times(p,p)
            table[-64]=x
        p=limb(x)
        for j in range(2,33):
            x=times(limb(x),p)
            table[sign*64*j]=x
    words={i:g('RShift',v,32).to_bytes(85,'little')for i,v in table.items()}
    items=[words[64*h]for h in range(-32,33)]+[words[u]for u in range(64)]
    high=b''.join(y[2:]for y in items)+b''.join(y[:2]for y in items)
    low=b''.join(y[53:]for y in items)
    need(len(high)==HIGH and len(low)==LOW and sha(high)==BASE and m.credits==7108,'powers')
    # Each Q248 floor is the high 32 bytes of a Q672 field. Byte extraction is structural.
    # Generate the fixed masks and thresholds used by the kernel. None are data-dependent.
    masks=[]
    for i in (336,266,532):
        masks.append(g("Sub",g("LShift",1,i),1))
    for f in (FP,FAST):
        masks.extend([g('LShift',1,f-1),g('LShift',15,f),g('LShift',1,f)])
    need(m.credits==7122,'constant initialization')
    return high+low,dict(start=m.credits,width=m.width,mult=m.mul_width,units=dict(m.units),power_sha=sha(high+low),mask_bytes=sum((x.bit_length()+7)//8 for x in masks))
@lru_cache(maxsize=1)
def public():return build()[0]

class Lookup:
    """One query stage at a time. No reuse across calls or precision changes."""
    __slots__=('bank','paid','count','size','seen','entries')
    def __init__(self,bank,paid):
        self.bank=bank;self.paid=paid;self.count=0;self.size=0
        self.begin()
    def begin(self):
        self.seen={}
        self.entries={}
    def block(self,i,start,n):
        d=self.seen
        if i not in d:
            if self.paid:self.paid.debit('rom')
            self.count+=1;self.size+=n
            d[i]=self.bank[start:start+n]
        return d[i]
    def small(self,i):
        b=self.block(133+i//2,HIGH+64*(i//2),64 if i<128 else 32)
        j=(i%2)*32
        return int.from_bytes(b[j:j+32],'little')
    def large(self,i):
        if i not in self.entries:
            u=self.block(i,83*i,83)
            j=i//33
            l=self.block(129+j,129*83+66*j,66 if j<3 else 60)
            p=2*(i%33)
            r=l[p:p+2]+u
            cut=53 if i<65 else 31
            self.entries[i]=int.from_bytes(r[cut:],'little'),int.from_bytes(r[:cut],'little')
        return self.entries[i]
