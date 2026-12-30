"""Horizon 1.3.1 secondary base-64 homogeneous outer-product proof.
All data arithmetic through the original reader tariff. Integer-only Python.
"""
from pathlib import Path
from functools import lru_cache
import sys
D=Path(__file__).resolve().parent
R=D.parent
sys.path[:0]=[str(D),str(R/'meridian12')]
import reader12 as base
from arc import ck,hy,need,sha,reach,Meter,Stop
from spectrum import power
from reach import scatter as sc

B=408;F=2*B;MASK=(1<<B)-1
E=1<<154
TOL=1<<194
def split(op,z,k=B,mask=MASK):
    return op('RShift',z,k),op('BitAnd',z,mask)
def mul(op,h,l,u,v,k=B):
    """Floor of ((h 2^k+l)(u 2^k+v))/2^(2k). No normalization required."""
    xy=op('Add',op('Mult',h,v),op('Mult',l,u))
    xy=op('Add',xy,op('RShift',op('Mult',l,v),k))
    return op('Add',op('Mult',h,u),op('RShift',xy,k))
def build():
    # Direct progression to the 64 residues. Coarser blocks by squaring a unit step.
    m=Meter(50000);op=m.op
    k=480
    mask=op('Sub',op('LShift',1,k),1)
    unit=op('LShift',1,960)
    def seed(sign):
        u=unit
        for i in range(96,0,-1):
            p=op('LShift',i,9)
            u=op('Add' if sign>0 else 'Sub',unit,op('FloorDiv',u,p))
        return u
    def limb(n):return split(op,n,k,mask)
    def out(n):
        t=op('RShift',n,144)
        return t.to_bytes(103,'little')
    x=seed(1)
    inner=[unit,x]
    fixed=limb(x)
    for i in range(2,64):inner.append(mul(op,*limb(inner[-1]),*fixed,k))
    group={0:unit}
    for sign,z in [(1,x),(-1,seed(-1))]:
        for _ in range(6):
            e=limb(z);z=mul(op,*e,*e,k)
        group[sign]=z;f=limb(z)
        for j in range(2,33):
            z=mul(op,*limb(z),*f,k)
            group[j*sign]=z
    seq=[out(i)for i in inner]+[out(group[j])for j in range(-32,33)]
    rom=b''.join(i[:83]for i in seq)+b''.join(i[83:]for i in seq)
    a=hy.startup()
    constants=[op('Sub',op('LShift',1,B),1),op('LShift',1,154),op('LShift',1,155),
        op('LShift',1,194),op('USub',TOL)]
    need(constants==[MASK,E,2*E,TOL,-TOL]and len(rom)==129*103,'constants')
    size=a['size']+len(rom)+sum((abs(n).bit_length()+7)//8 for n in constants)
    need(size<=69649 and m.width<=1023 and m.mul_width<=511,'setup widths')
    return rom,dict(public=size,increment=m.credits,price=m.credits+a['rich'],old=a['rich'],
        width=m.width,mult=m.mul_width,loads=dict(m.units),digest=sha(rom),extra=len(rom))
@lru_cache(maxsize=1)
def public():return build()[0]
class Factors(power.Lookup):
    def get(self,i):
        if i not in self.entries:
            g=i>>2
            rest=self.block(129+g,129*83+80*g,20 if g==32 else 80)
            at=20*(i&3)
            z=self.block(i,83*i,83)+rest[at:at+20]
            self.entries[i]=int.from_bytes(z[51:],'little'),int.from_bytes(z[:51],'little')
        return self.entries[i]
def grouped(op,bins,rom,axes):
    # A high limb and a low limb for each of five signed sums in each live block.
    hit=[True,False,False,False,False]
    parts={}
    for s,v in bins:
        j=op('RShift',s,6);i=op('BitAnd',s,63)
        u,w=rom.get(i)
        if j not in parts:parts[j]=([0]*5,[0]*5)
        H,L=parts[j]
        for k in axes:
            c=v[k]
            if not hit[k]:
                if op('Eq',c,0):continue
                hit[k]=True
            H[k]=op('Add',H[k],op('Mult',u,c))
            L[k]=op('Add',L[k],op('Mult',w,c))
    t=[0]*5
    for j,(H,L)in parts.items():
        u,w=rom.get(j+96)
        for k in axes:t[k]=op('Add',t[k],mul(op,H[k],L[k],u,w))
    return tuple(t),tuple(hit[1:]),len(parts)

def lane(op,signed,D,dh,dl,active,fixed):
    """Round |2^126 V| / D in least-subnormal units. Verify both adjacent contacts."""
    if not active:return 0,0,False,0,0
    u=op('LShift',op('abs',signed),126)
    p=op('FloorDiv',u,D)
    h=op('max',0,op('Sub',op('bit_length',p),8))
    n=op('RShift',p,h)
    step=op('LShift',D,h)
    dn=op('Add',op('LShift',op('Mult',n,dh),B),op('Mult',n,dl))
    level=op('LShift',dn,h)
    gap=op('Sub',op('LShift',op('Sub',u,level),1),step)
    zero=op('LtE',u,E)
    touch=op('LtE',op('abs',gap),2*E)
    negative=op('Lt',signed,0)
    center=0
    if touch:
        k=op('Add',op('LShift',n,1),1)
        center=op('LShift',k,op('Add',F-1,h))
        if negative:center=op('USub',center)
        if fixed:gap=0
    if op('Gt',gap,0) or (op('Eq',gap,0)and op('BitAnd',n,1)):
        n=op('Add',n,1)
        level=op('Add',level,step)
    word=op('Add',op('LShift',h,7),n)
    if negative:word=op('Add',word,32768)
    return word,center,(zero or touch)and not fixed,u,level

def decide(op,t,hit,fixed):
    D=t[0];dh,dl=split(op,D)
    words=[];contacts=[];res=[];mask=0;peak=0
    for j,z in enumerate(t[1:]):
        w,boundary,risk,u,k=lane(op,z,D,dh,dl,hit[j],fixed&(1<<j))
        words.append(w);contacts.append(boundary)
        peak=op('max',peak,u)
        if risk:mask|=1<<j
        res.append((u,k))
    G=None
    if not any(hit):y='YES';why='zero'
    elif op('GtE',peak,op('Sub',op('LShift',D,4),D)):y='YES';why='large'
    elif op('LtE',op('LShift',op('Add',peak,E),1),D):y='IMPOSSIBLE';why='tiny'
    else:
        G=0
        for u,k in res:
            d=op('Sub',u,k)
            e=op('Add',op('LShift',d,3),op('LShift',d,1))
            G=op('Add',G,mul(op,*split(op,op('Sub',e,u)),*split(op,op('Add',e,u))))
        if op('LtE',G,-TOL):y='YES';why='margin'
        elif op('GtE',G,TOL):y='IMPOSSIBLE';why='exclusion'
        else:y='HOLD';why='overlap'
    return tuple(contacts),y,tuple(words)if y=='YES'else(),why,mask if y=='YES'else 0,G
