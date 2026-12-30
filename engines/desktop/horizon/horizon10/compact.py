"""Count classes, construction, and a structural decoder for grouped planar wires."""
from pathlib import Path
from collections import namedtuple
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from spectrum import need,old,sha,Meter
SIZE=15872
RAW=20480
HEADER=32
MAX=1024
CAP=24576
Seal=namedtuple('Seal','packet raw digest n used screen extra light counts fixed')
# Every read form has a fixed count code, field boundaries and sign extensions.
# Width and offsets are structural. Class t means 2^t <= count < 2^(t+1).
def serialize(groups,n,counts,fixed):
    header=n|sum(v<<(11+11*i) for i,v in enumerate(counts))|(fixed<<55)
    buf=bytearray(header.to_bytes(8,'little'))
    buf.extend(b''.join(len(g).to_bytes(2,'little')for g in groups))
    need(len(buf)==HEADER,'header')
    register=nb=0
    for t,section in enumerate(groups):
        width=9+t
        for x,y,(c,*v)in section:
            assert c.bit_length()==t+1 and all(abs(i)<=128*c and -(1<<(width-1))<=i<1<<(width-1)for i in v)
            w=(x&511)|((y&511)<<9)|((c&((1<<t)-1))<<18)
            for k,a in enumerate(v):
                w|=(a&((1<<width)-1))<<(18+t+k*width)
            register|=w<<nb;nb+=54+5*t
            b=nb//8;nb-=b*8
            buf.extend((register&((1<<(8*b))-1)).to_bytes(b,'little'));register>>=b*8
    if nb:buf.append(register)
    need(len(buf)<=15*512,'layout')
    return bytes(buf).ljust(SIZE,b'\0'),len(buf)
def header(p):
    n=int.from_bytes(p[:8],'little')
    return n&2047,tuple(n>>(11+11*i)&2047 for i in range(4)),(n>>55)&15
def decode(p):
    at=HEADER+6*(p[7]>>3);reg=nb=0
    for t in range(12):
        size=54+5*t;wid=9+t;mask=(1<<wid)-1
        c0=int.from_bytes(p[8+2*t:10+2*t],'little')
        for _ in range(c0):
            b=(size-nb+7)//8
            reg|=int.from_bytes(p[at:at+b],'little')<<nb
            nb+=8*b;at+=b
            c=(1<<t)|((reg>>18)&((1<<t)-1))
            yield old.signed(reg&511,9),old.signed((reg>>9)&511,9),(c,*(old.signed((reg>>(18+t+j*wid))&mask,wid)for j in range(4)))
            reg>>=size;nb-=size
def screening(raw):
    items=old.combine(old.unpack(raw))
    j=len(items)
    # Count the smaller axis support in the two existing counting sorts.
    light=min(len({x for x,_,_ in items}),len({y for _,y,_ in items}))
    # A full scan debits two tests and possible increments over the 257 bins,
    # plus 12 credits for the min, capacity and forecast comparisons.
    return items,light,old.estimate(j)+1040
def finish(raw,sites,light,screen):
    j=len(sites)
    need(1<=j<=MAX,'capacity')
    groups=[[]for i in range(12)]
    zero=[0]*4;fixed=[True]*4
    ref=sites[0][2]
    m=Meter(200000);op=m.op
    for x,y,v in sites:
        t=op('Sub',op('bit_length',v[0]),1)
        groups[t].append((x,y,v));op('Add',len(groups[t])-1,1)
        for i in range(4):
            z=v[i+1]
            if op('NotEq',z,0):zero[i]=op('Add',zero[i],1)
            if fixed[i] and op('NotEq',op('Mult',ref[0],z),op('Mult',v[0],ref[i+1])):fixed[i]=False
    fixed=sum(1<<i for i,r in enumerate(fixed)if r)
    packet,used=serialize(groups,j,zero,fixed)
    return Seal(packet,sha(raw),sha(packet),j,used,screen,m.credits,light,tuple(zero),fixed)
def make(raw):
    items,light,bill=screening(raw)
    if len(items)>MAX:return None
    return finish(raw,items,light,bill)
def eligible(j,light,H):
    need(0<j<=2048 and 0<light<=257 and type(H)is int and 1<=H<=544,'plan input')
    return j<=MAX and H*j<=544*(light+100)
def summary(s):
    return dict(sites=s.n,light=s.light,packet=s.digest,raw=s.raw,summary=s.used,counts=s.counts,fixed=s.fixed,
        setup=s.screen+s.extra,screen=s.screen,extra=s.extra)
