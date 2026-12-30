"""Single compact summary with a separate short scale in each ordinary lane."""
from finite import TICKS,raw_bins,meter,need,CODE
from lens import extra,make
from beam import survey
from collections import Counter
def encode(x,d):
    num=abs(x)<<129
    y=num//d
    h=max(0,y.bit_length()-10)
    z=y>>h
    if ((z*d)<<h)!=num:z|=1
    need(0<=h<128 and 0<=z<1024,'ordinary')
    return z+(h<<10)+((x<0)<<17)
def build(raw,rom):
    g=raw_bins(raw)
    mask=sum(1<<j for j in range(4)if all(not s[j+1]for k,s in g))
    flags,plain,hard=survey(g,rom,mask)
    n=len(hard);active=[i for i in range(4)if not mask>>i&1];a=len(active)
    stride=(a*18+7)//8
    w=min(42,(505-(32-n)*stride)//(a*n))if n else 0
    page=bytearray([n,w,mask])+flags.to_bytes(4,'little')
    for q,d,v in plain:
        bits=sum(encode(v[i],d)<<(j*18)for j,i in enumerate(active))
        page.extend(bits.to_bytes(stride,'little'))
    f=min(330,8*w-(6 if w>=14 else 5))
    if w>=14:inc=int.from_bytes(rom[69410:69471],'little')
    for q,d,v in hard:
        if w>=14:d,v=extra(g,inc,q)
        for i in active:
            z=(v[i]<<(126+f))//d
            page.extend(z.to_bytes(w,'little',signed=True))
    need(len(page)==7+stride*(32-n)+a*w*n<=512,'length')
    return bytes(page).ljust(15872,bytes(1))
def account(raw,p):
    import beam
    # Same survey and high path as Beam. Replace ordinary block shift model
    # with per-lane normalization and one sticky test per lane.
    info=beam.account(raw,p,'Beam32')
    a=info['active'];cnt=32-info['marks'];n=cnt*a
    c=info['units']
    c['max']-=cnt*max(a,1);c['Sub']-=cnt;c['bit_length']-=cnt
    c.update(max=n,Sub=n,bit_length=n,Mult=n,Compare=n,LShift=n,BitAnd=n)
    info['estimate']=sum(meter.PRICE[k]*v for k,v in c.items())
    return info
def read(tree,rom,q,cap=24576):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'card')
    need(len(tree)==15872 and len(rom)==69649,'packet')
    m=meter.Meter(cap,rom);op=m.op
    fun=m.fn;exec(CODE,fun.__dict__)
    traces=[];why=None;calls=0
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES'if words else'HOLD',reason=reason,words=tuple(words),
              trace=traces,negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,
              visits=[1],opens=[],table_bytes=0)
    try:
        i=TICKS.index(q)
        base=tree[:512]
        n,w,mask=base[:3]
        flags=int.from_bytes(base[3:7],'little')
        before=(flags&((1<<i)-1)).bit_count()
        active=[k for k in range(4)if not mask>>k&1]
        a=len(active);stride=(18*a+7)//8
        X=[0]*4
        if flags>>i&1:
            need(0<=before<n and 3<=w<=42 and a,'mark')
            start=7+stride*(32-n)+a*w*before
            need(start+a*w<=512,'address')
            f=op('min',330,op('Sub',op('Mult',8,w),5 if op('Lt',w,14)else 6))
            for j,k in enumerate(active):
                off=start+w*j
                X[k]=int.from_bytes(base[off:off+w],'little',signed=True)
            r=2;action='refined'
        else:
            off=7+stride*(i-before)
            field=int.from_bytes(base[off:off+stride],'little')
            h=0
            for j,k in enumerate(active):
                v=(field>>(18*j))&262143
                shift=(v>>10)&127
                h=op('max',h,shift)
                z=op('LShift',op('BitAnd',v,1023),shift)
                if op('GtE',v,131072):z=op('USub',z)
                X[k]=z
            r=op('LShift',2,h)
            f=3;action='ordinary'
        calls=1
        words,ok,terms=fun.positive(X,f,r,mask)
        traces.append(dict(action=action,centers=tuple(X),radius=r,fraction=f,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return finish('YES',action,words)
        need(mask!=15,'zero')
        no=fun.negative(terms,f,r)
        why=dict(rule='least words or distance',impossible=no,cost=m.cost)
        traces[-1]['negative']=why
        return finish('IMPOSSIBLE',action)if no else finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')
