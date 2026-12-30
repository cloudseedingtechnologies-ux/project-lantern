"""Small standard-library receiver for the bounded scalar challenge.

Import with its three sibling Python modules. The default entry point is
Receiver(raw_bytes).ask(q). A fresh Receiver re-seals the 2,048 original
rows. Receiver(raw_bytes, archived_packet) also verifies every packet byte.
No reader consumes a stand-alone, unauthenticated packet. Usage is restricted
to the full-budget experimental contract. The offline research archive
separately checks every debit, short budget, proof and reference enclosure.
"""
from dataclasses import dataclass
import struct
import compact
import kernels
import arithmetic

_BUFFER=15872
_HALF=(1<<328)-1

def _group(raw):
    if type(raw)is not bytes or len(raw)!=20480:
        raise ValueError('supply exactly 2,048 packed little-endian <5h rows')
    group=[[0,0,0,0,0] for _ in range(257)]
    for k,x,y,z,w in struct.iter_unpack('<5h',raw):
        if not(-128<=k<=128 and -128<=x<=128 and -128<=y<=128 and -128<=z<=128 and -128<=w<=128):
            raise ValueError('scalar key or value tick outside -128..128')
        p=group[k+128]
        p[0]+=1
        p[1]+=x
        p[2]+=y
        p[3]+=z
        p[4]+=w
    return group

def _pair(g):
    for i in range(1,129):
        p=g[128+i]
        n=g[128-i]
        if p[0] or n[0]:
            yield (i,*(x+y for x,y in zip(p,n)),*(x-y for x,y in zip(p,n)))

def _both(v,pairs,base):
    d,a,b,c,r=base
    e,z,t,y,u=0,0,0,0,0
    for i,m,a0,b0,c0,r0,n,z0,t0,y0,u0 in pairs:
        p=v[128+i]
        l=v[128-i]
        s=p+l
        h=p-l
        d+=m*s
        a+=a0*s
        b+=b0*s
        c+=c0*s
        r+=r0*s
        e+=n*h
        z+=z0*h
        t+=t0*h
        y+=y0*h
        u+=u0*h
    return (d-e,(a-z,b-t,c-y,r-u)),(d+e,(a+z,b+t,c+y,r+u))

def _ratio(x,d):
    v=x<<312
    k=v//d
    r=v-(((k*(d>>328))<<328)+k*(d&_HALF))
    return (k<<312)+((r<<312)//d)

def _precise(g,inc,sign):
    """A single pair of running limbs including all empty transitions."""
    u=inc>>328
    v=inc&_HALF
    h=1<<328
    l=0
    d=a=b=c=r=e=z=t=y=w=0
    for k in range(257):
        if k:
            ztmp=h*u+((h*v+l*u+((l*v)>>328))>>328)
            h=ztmp>>328
            l=ztmp&_HALF
        m,xx,yy,zz,ww=g[k if sign>0 else 256-k]
        if m:
            d+=h*m
            a+=h*xx
            b+=h*yy
            c+=h*zz
            r+=h*ww
            e+=l*m
            z+=l*xx
            t+=l*yy
            y+=l*zz
            w+=l*ww
    D=(d<<328)+e
    return tuple(_ratio((s<<328)+p,D) for s,p in ((a,z),(b,t),(c,y),(r,w)))

def _seal(raw):
    g=_group(raw)
    mask=sum(1<<i for i in range(4) if not any(row[i+1] for row in g))
    result=bytearray(_BUFFER)
    if mask==15:
        for j in range(0,8192,256):
            result[j]=15
        return bytes(result)
    steps=compact.steps()
    pairs=list(_pair(g))
    base=tuple(x<<251 for x in g[128])
    for m,inc in enumerate(steps,1):
        v=compact.row(m,inc)
        values=_both(v,pairs,base)
        del v
        for sign,(d,num) in zip((-1,1),values):
            peak=max(map(abs,num))
            marked=d<=(peak<<128) and (peak<<126)<(d<<4)
            if marked:
                centers=_precise(g,inc,sign)
            else:
                centers=tuple((x<<228)//d for x in num)
            off=(m-1)*512+256*(sign>0)
            result[off]=mask
            result[off+1]=marked
            for i,x in enumerate(centers):
                j=off+2+63*i
                result[j:j+63]=x.to_bytes(63,'little',signed=True)
    return bytes(result)

@dataclass(frozen=True)
class Answer:
    outcome:str
    words:tuple
    route:str

@dataclass(frozen=True,init=False)
class Receiver:
    packet:bytes
    def __init__(self,raw,archived_packet=None):
        checked=_seal(raw)
        if archived_packet is not None and (type(archived_packet)is not bytes or archived_packet!=checked):
            raise ValueError('archive and original input disagree')
        object.__setattr__(self,'packet',checked)
    def ask(self,q):
        if type(q)is not int or not 1<=abs(q)<=16:
            raise ValueError('q must be an integer tick in ±1 through ±16')
        off=512*(abs(q)-1)
        p=self.packet[off:off+512]
        i=256*(q>0)
        mask,mark=p[i:i+2]
        x=tuple(int.from_bytes(p[j:j+63],'little',signed=True) for j in range(i+2,i+254,63))
        rule='factor' if mark else 'ordinary'
        outcome,words,_=getattr(kernels,rule)(x,mask)
        if outcome!='MORE':
            return Answer(outcome,words if outcome=='YES' else (),rule)
        F=498 if mark else 102
        words,yes,terms=arithmetic.positive(x,F,2,mask)
        if yes:
            return Answer('YES',tuple(words),'fallback')
        if arithmetic.negative(terms,F,2):
            return Answer('IMPOSSIBLE',(),'fallback')
        return Answer('HOLD',(),'uncertain')
