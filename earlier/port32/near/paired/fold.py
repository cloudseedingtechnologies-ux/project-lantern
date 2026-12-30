"""Fold32. Pack ordinary addresses at 10 bytes and reuse all remaining space
for hard addresses, including the bytes that would have held their ordinary values.
"""
from pathlib import Path
from finite import TICKS,raw_bins,meter,need,fetch,CODE
def encode(x,s):
    a=abs(x)<<130
    y=a//s
    h=max(0,y.bit_length()-12)
    m=y>>h
    if a!=((m*s)<<h):m|=1
    need(h<128 and m<4096,'jammed field')
    return (int(x<0)<<19)+(h<<12)+m
def build(raw,rom):
    groups=raw_bins(raw)
    mask=sum((1<<i)for i in range(4)if all(not s[i+1]for k,s in groups))
    tags=[];normal=bytearray();hard=[]
    for q in TICKS:
        s=u=v=x=y=0
        if mask!=15:
            for k,(a,b,c,d,e)in groups:
                z=fetch(rom,k*q)
                s+=a*z;u+=b*z;v+=c*z;x+=d*z;y+=e*z
        w=max(abs(u),abs(v),abs(x),abs(y))
        if s and s<=(w<<128) and (w<<126)<(s<<4):
            tags.append(32+len(hard));hard.append((s,(u,v,x,y)))
        else:
            tags.append(len(normal)//10)
            code=sum(encode(m,s)<<(20*j)for j,m in enumerate((u,v,x,y))if not mask>>j&1)
            normal.extend(code.to_bytes(10,'little'))
    n=len(hard)
    W=min(14,(157+10*n)//(4*n))if n else 0
    out=bytearray((n,W,mask,*tags))+normal
    for d,cols in hard:
        f=min(102,8*W-5)
        for y in cols:
            z=(y<<(f+126))//d
            need((y<<(f+126)).bit_length()<=511,'width')
            out.extend(z.to_bytes(W,'little',signed=True))
    need(len(out)<=512,'one record')
    return bytes(out).ljust(15872,b'\0')
def setup(meta,tree):
    n=tree[0];m=meta['active']
    # Same four-address setup tariff as finite, less the marked addresses.
    # Use exact increments to the estimate. Include scale comparisons and
    # allocation arithmetic even in cases where branches can exit early.
    c=meta['units'].copy()
    for k,v in dict(abs=1,LShift=2,FloorDiv=1,max=1,Sub=2,bit_length=1,RShift=1,
             Mult=1,Compare=2,BitAnd=1).items():c[k]-=n*m*v
    c.update(abs=128,max=96,LShift=96+4*n,Compare=96,FloorDiv=4*n+1,min=1+n,Add=1,
             Sub=n,Mult=n+2)
    return dict(**{k:v for k,v in meta.items()if k not in ('estimate','units')},
                marks=n,width=tree[1],units=c,estimate=sum(meter.PRICE[k]*v for k,v in c.items()))
def read(tree,rom,q,cap=24576):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'card')
    need(len(tree)==15872 and len(rom)==69649,'packet')
    m=meter.Meter(cap,rom);op=m.op
    fun=m.fn;exec(CODE,fun.__dict__)
    traces=[];visits=[1];why=None;calls=0
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES'if words else'HOLD',reason=reason,words=tuple(words),
              trace=traces,negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,
              visits=visits,opens=[],table_bytes=0)
    try:
        base=tree[:512];n,w,mask=base[:3];tag=base[3+TICKS.index(q)]
        X=[]
        if op('GtE',tag,32):
            need(0<=tag-32<n and 3<=w<=14,'mark')
            start=35+10*(32-n)+4*w*(tag-32)
            need(start+4*w<=512,'address')
            f=op('min',102,op('Sub',op('Mult',8,w),5))
            for j in range(4):
                off=start+w*j
                X.append(int.from_bytes(base[off:off+w],'little',signed=True))
            r=2;label='refined'
        else:
            need(tag<32-n,'ordinary')
            h=0
            bits=int.from_bytes(base[35+10*tag:45+10*tag],'little')
            for j in range(4):
                a=(bits>>(20*j))&1048575
                shift=(a>>12)&127
                v=op('LShift',op('BitAnd',a,4095),shift)
                if op('GtE',a,524288):v=op('USub',v)
                h=op('max',h,shift);X.append(v)
            f=4;r=op('LShift',2,h);label='ordinary'
        calls=1
        words,ok,terms=fun.positive(X,f,r,mask)
        traces.append(dict(action=label,centers=tuple(X),radius=r,fraction=f,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return finish('YES',label,words)
        need(mask!=15,'zero')
        no=fun.negative(terms,f,r)
        why=dict(rule='least words or distance',impossible=no,cost=m.cost)
        traces[-1]['negative']=why
        return finish('IMPOSSIBLE',label)if no else finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')
