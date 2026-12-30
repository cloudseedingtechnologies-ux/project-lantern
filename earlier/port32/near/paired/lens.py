"""Lens32. A per-active-lane scalar summary. See LENS.md for the contract."""
from functools import lru_cache
from collections import Counter
import finite
from finite import TICKS,raw_bins,meter,need,fetch,CODE
from fold import encode
Q=1<<480
@lru_cache(1)
def make():
    # Taylor through 64 positive terms and twice the first omitted term.
    n=d=1
    for j in range(1,65):
        d*=512*j
        n=n*512*j+1
    coef=n*Q//d
    need(coef==(n*65*512+2)*Q//(d*65*512),'step pin')
    return (finite.make()[:69410]+coef.to_bytes(61,'little')).ljust(69649,b'\x00')
def extra(groups,inc,q):
    """Return the mass and four signed sums, relative to the least projection."""
    step=Q
    for _ in range(abs(q)):
        step=step*inc>>480
    weight=Q
    order=groups if q>0 else groups[::-1]
    k0=order[0][0]
    s=u=v=x=y=0
    for k,(a,b,c,d,e)in order:
        for _ in range(abs(k-k0)):
            weight=weight*step>>480
        s+=a*weight;u+=b*weight;v+=c*weight;x+=d*weight;y+=e*weight
        k0=k
    return s,(u,v,x,y)
def build(raw,rom):
    groups=raw_bins(raw)
    mask=sum((1<<i)for i in range(4)if all(not s[i+1]for k,s in groups))
    active=tuple(i for i in range(4)if not mask>>i&1)
    a=len(active);J=(20*a+7)//8
    tags=[];ordinary=bytearray();special=[]
    for q in TICKS:
        s=u=v=x=y=0
        if a:
            for k,(mass,vu,vv,vx,vy)in groups:
                z=fetch(rom,k*q)
                s+=mass*z;u+=vu*z;v+=vv*z;x+=vx*z;y+=vy*z
        h=max(abs(u),abs(v),abs(x),abs(y))
        vec=(u,v,x,y)
        if s and s<=(h<<128) and (h<<126)<(s<<4):
            tags.append(32+len(special))
            special.append((q,s,vec))
        else:
            tags.append(len(tags)-len(special))
            bits=sum(encode(vec[i],s)<<(20*j)for j,i in enumerate(active))
            ordinary.extend(bits.to_bytes(J,'little'))
    n=len(special)
    W=min(42,(477-len(ordinary))//(a*n))if n else 0
    out=bytearray((n,W,mask,*tags))+ordinary
    if W>=14:inc=int.from_bytes(rom[69410:69471],'little')
    f=min(330,8*W-(5 if W<14 else 6))
    for q,s,vec in special:
        if W>=14:s,vec=extra(groups,inc,q)
        for i in active:
            z=(vec[i]<<(126+f))//s
            need((vec[i]<<(126+f)).bit_length()<=1023,'scale')
            out.extend(z.to_bytes(W,'little',signed=True))
    need(len(out)<=512,'record capacity')
    return bytes(out).ljust(15872,b'\0')
def account(raw,tree):
    """Preparatory estimate. Include a conservative wide surcharge in the extra loop."""
    meta=finite.account(raw,'Root32')
    c=meta['units'].copy();a=meta['active'];n,W=tree[:2];keys=meta['keys']
    for k,v in dict(abs=1,LShift=2,FloorDiv=1,max=1,Sub=2,bit_length=1,RShift=1,
            Mult=1,Compare=2,BitAnd=1).items():c[k]-=n*a*v
    c.update(abs=128,max=96,LShift=96+n*a,Compare=99,FloorDiv=n*a+2,min=2,Add=2,Sub=3,Mult=4)
    rom=meta['rom_bytes']
    if W>=14:
        g=raw_bins(raw)
        span=g[-1][0]-g[0][0]
        marked=[q for i,q in enumerate(TICKS)if tree[3+i]>=32]
        products=n*span+sum(map(abs,marked))
        c.update(rom=1,Mult=products+5*keys*n,RShift=products,Sub=keys*n,abs=keys*n+n,
                 Add=5*keys*n,wide=2*products+n*a)
        rom+=61
    return dict(keys=keys,active=a,bytes_used=512,marks=n,width=W,raw_bytes=20480,rom_bytes=rom,
                units=c,estimate=sum(meter.PRICE[k]*v for k,v in c.items()))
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
        active=[i for i in range(4)if not mask>>i&1]
        a=len(active);J=(20*a+7)//8
        X=[0]*4
        if op('GtE',tag,32):
            need(0<=tag-32<n and 3<=w<=42 and a,'mark')
            start=35+J*(32-n)+a*w*(tag-32)
            need(start+a*w<=512,'address')
            f=op('min',330,op('Sub',op('Mult',8,w),5 if op('Lt',w,14)else 6))
            for j,i in enumerate(active):
                off=start+w*j
                X[i]=int.from_bytes(base[off:off+w],'little',signed=True)
            r=2;label='refined'
        else:
            need(tag<32-n,'ordinary')
            h=0
            bits=int.from_bytes(base[35+J*tag:35+J*(tag+1)],'little')
            for j,i in enumerate(active):
                field=(bits>>(20*j))&1048575
                shift=(field>>12)&127
                v=op('LShift',op('BitAnd',field,4095),shift)
                if op('GtE',field,524288):v=op('USub',v)
                h=op('max',h,shift);X[i]=v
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
