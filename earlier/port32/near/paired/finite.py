"""Precompute one set of ratio intervals for the full public scalar grid.
Methods Root32 (512-byte payload) and Deep32 (2048-byte payload). No stored
answers, verdicts, completed gates, or access to future query identities.
"""
from pathlib import Path
import ast,sys,math,struct
from collections import Counter
from functools import lru_cache
HOME=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(HOME/'study'))
from sources import meter,need
from device import raw_bins,compile_one
from rom import TICKS,CODES
CODE=compile_one(HOME/'halo/arithmetic.py')
BYTE={'Root32':4,'Deep32':16}
def weight(t):
    if t==0:return 1<<250
    # Direct exact Horner accumulation through order 192 and a two-tail guard.
    d=n=1
    for i in range(192,0,-1):
        d*=512*i
        n=t*n+d
    den=d*512*193
    z=n*512*193
    err=2*abs(t)**193
    low=((z-err)<<250)//den
    high=((z+err)<<250)//den
    need(0<low==high<1<<256,'ROM constant')
    return low
@lru_cache(1)
def make():
    ranks={t:j for j,t in enumerate(CODES)}
    front=struct.pack('<4097H',*(ranks.get(t,65535)for t in range(-2048,2049)))
    data=front+b''.join(weight(t).to_bytes(32,'little')for t in CODES)
    need(len(data)==69410,'ROM capacity')
    return data.ljust(69649,bytes(1))
def fetch(rom,t):
    i=4096+2*t
    addr=8194+32*int.from_bytes(rom[i:i+2],'little')
    need(8194<=addr<=69410-32,'offset')
    return int.from_bytes(rom[addr:addr+32],'little')
def code(x,t,w,f):
    bits=8*w-9
    n=abs(x)<<(126+f)
    v=n//t
    h=max(0,v.bit_length()-bits)
    m=v>>h
    remainder=n-((m*t)<<h)
    if remainder:m|=1
    need(0<=h<255 and 0<=m<1<<bits and 0<=remainder<t<<h and n.bit_length()<=511,'field')
    return (m+(int(x<0)<<bits)).to_bytes(w-1,'little')+bytes([h])
def build(raw,rom,label):
    w=BYTE[label];f=19 if w==4 else 102
    groups=raw_bins(raw)
    lanes=[any(s[j]for k,s in groups)for j in range(1,5)]
    out=bytearray()
    zero=bytes(w-1)+b'\xff'
    for q in TICKS:
        s=u=v=x=y=0
        if any(lanes):
            for k,(a,b,c,d,e)in groups:
                z=fetch(rom,k*q)
                s+=a*z;u+=b*z;v+=c*z;x+=d*z;y+=e*z
        for n,active in zip((u,v,x,y),lanes):
            out.extend(code(n,s,w,f)if active else zero)
    need(len(out)==128*w,'payload')
    return bytes(out).ljust(15872,bytes(1))
def account(raw,label):
    # Explicit estimate treating signs, conditionals, and the sticky low bit
    # as arithmetic and excluding bit-field serialization and address decoding.
    g=raw_bins(raw);n=len(g);l=sum(any(s[i]for k,s in g)for i in range(1,5))
    times=32*n*bool(l)
    c=Counter(Add=5*2048,Compare=4*n+32)
    c.update(Mult=6*times,rom=2*times,Add=5*times)
    count=32*l
    c.update(abs=count,LShift=2*count,FloorDiv=count,max=count,Sub=2*count,bit_length=count,RShift=count,
             Mult=count,Compare=2*count,BitAnd=count)
    return dict(keys=n,active=l,bytes_used=128*BYTE[label],raw_bytes=20480,rom_bytes=34*times,
                units=c,estimate=sum(meter.PRICE[k]*v for k,v in c.items()))
def read(tree,rom,q,label,cap=24576):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'card')
    need(len(tree)==15872 and len(rom)==69649,'packet')
    m=meter.Meter(cap,rom);op=m.op
    fun=m.fn;exec(CODE,fun.__dict__)
    traces=[];opens=[];visits=[];why=None;calls=0
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES'if words else'HOLD',reason=reason,words=tuple(words),
              trace=traces,negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,
              visits=visits,opens=opens,table_bytes=0)
    try:
        w=BYTE[label];f=19 if w==4 else 102;sb=1<<(8*w-9)
        page,index=divmod(4*w*TICKS.index(q),512)
        visits.append(page+1)
        buf=tree[512*page:512*(page+1)]
        X=[];mask=h=0
        for j in range(4):
            off=index+j*w
            a=int.from_bytes(buf[off:off+w-1],'little')
            shift=buf[off+w-1]
            if op('Eq',shift,255):
                need(a==0,'zero flag')
                mask=op('Add',mask,op('LShift',1,j))
                X.append(0)
            else:
                # Sign bit is decoded, its arithmetic negation is charged.
                v=op('LShift',op('BitAnd',a,sb-1),shift)
                if op('GtE',a,sb):v=op('USub',v)
                h=op('max',h,shift)
                X.append(v)
        r=op('LShift',2,h);calls=1
        words,ok,terms=fun.positive(X,f,r,mask)
        traces.append(dict(action=label,centers=tuple(X),radius=r,fraction=f,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return finish('YES','root',words)
        need(mask!=15,'zero contradiction')
        no=fun.negative(terms,f,r)
        why=dict(rule='least words or distance',impossible=no,cost=m.cost)
        traces[-1]['negative']=why
        return finish('IMPOSSIBLE','root')if no else finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')
