"""A single packed record or eleven fixed-stride pages. Protocol in BEAM.md."""
from finite import TICKS,raw_bins,meter,need,fetch,CODE
from lens import extra,make
from collections import Counter
import finite
def fields(groups,rom,q):
    s=u=v=x=y=0
    for k,(mass,vu,vv,vx,vy)in groups:
        z=fetch(rom,k*q)
        s+=mass*z;u+=vu*z;v+=vv*z;x+=vx*z;y+=vy*z
    return s,(u,v,x,y)
def survey(groups,rom,mask):
    plain=[];hard=[];flags=0
    for i,q in enumerate(TICKS):
        s,vec=fields(groups,rom,q)if mask!=15 else (1,(0,0,0,0))
        h=max(map(abs,vec))
        if s<=(h<<128)and(h<<126)<(s<<4):
            flags+=1<<i
            hard.append((q,s,vec))
        else:plain.append((q,s,vec))
    return flags,plain,hard
def beam(rom,groups,mask,flags,plain,hard,rounded=False):
    n=len(hard)
    active=tuple(i for i in range(4)if not mask>>i&1)
    a=len(active);j=1+a
    w=min(42,(505-(32-n)*j)//(a*n))if n else 0
    page=bytearray([n,w,mask])+flags.to_bytes(4,'little')
    for _,mass,vec in plain:
        vals=[(abs(vec[k])<<130)//mass for k in active]
        h=max(0,max(vals,default=0).bit_length()-7)
        if rounded and h:
            if (max(vals)+(1<<(h-1)))>>h==128:h+=1
            vmag=[(v+(1<<(h-1)))>>h for v in vals]
        else:vmag=[v>>h for v in vals]
        page.append(h)
        for k,v in zip(active,vmag):page.append(v+128*(vec[k]<0))
    f=min(330,8*w-(6 if w>=14 else 5))
    if w>=14:inc=int.from_bytes(rom[69410:69471],'little')
    for q,mass,vec in hard:
        if w>=14:mass,vec=extra(groups,inc,q)
        for i in active:
            z=(vec[i]<<(126+f))//mass
            page.extend(z.to_bytes(w,'little',signed=True))
    need(len(page)==7+j*(32-n)+a*w*n<=512,'space')
    return bytes(page).ljust(15872,bytes(1))
def shelf(rom,groups,mask,flags,plain,hard):
    if hard:inc=int.from_bytes(rom[69410:69471],'little')
    out=bytearray(15872)
    for q,s,vec in plain+hard:
        i=TICKS.index(q)
        at=512*(i//3)+170*(i%3)
        mark=(flags>>i)&1
        if mark:s,vec=extra(groups,inc,q)
        scale=456 if mark else 228
        out[at:at+2]=bytes((mask,mark))
        for k,x in enumerate(vec):
            start=at+2+42*k
            out[start:start+42]=((x<<scale)//s).to_bytes(42,'little',signed=True)
    return bytes(out)
def build(raw,rom,label):
    groups=raw_bins(raw)
    mask=sum((1<<i)for i in range(4)if all(not s[i+1]for k,s in groups))
    if label=='Round32':return beam(rom,groups,mask,*survey(groups,rom,mask),rounded=True)
    encode={'Beam32':beam,'Shelf32':shelf}[label]
    return encode(rom,groups,mask,*survey(groups,rom,mask))
def account(raw,tree,label):
    g=raw_bins(raw)
    meta=finite.account(raw,'Root32')
    a=meta['active'];keys=len(g);rom=meta['rom_bytes']
    shelf=label=='Shelf32'
    if shelf:
        flags=sum((tree[512*(i//3)+170*(i%3)+1]<<i)for i in range(32))
        n=flags.bit_count();w=42;fields=4
    else:
        flags=int.from_bytes(tree[3:7],'little');n,w=tree[:2];fields=a
    times=32*keys*bool(a)
    c=Counter(Add=5*2048+5*times,Mult=6*times,rom=2*times,Compare=4*keys+32)
    c.update(abs=128,max=96,LShift=96+32*fields,Compare=99,FloorDiv=32*fields)
    if not shelf:
        cnt=32-n
        c.update(FloorDiv=1,min=2,Sub=4+cnt,Mult=4,Add=2,
                 abs=cnt*a,max=cnt*max(a,1),bit_length=cnt,RShift=cnt*a,Compare=cnt*a)
        if label=='Round32':
            J=1+a
            high=sum(tree[7+i*J]!=0 for i in range(cnt))
            c.update(Add=(2+a)*high,Compare=cnt+high,LShift=(1+a)*high,Sub=(1+a)*high,RShift=high)
    if n and w>=14:
        products=n*(g[-1][0]-g[0][0])+sum(abs(q)for i,q in enumerate(TICKS)if flags>>i&1)
        c.update(rom=1,Mult=products+5*keys*n,RShift=products,Sub=keys*n,abs=keys*n+n,
                 Add=5*keys*n,wide=2*products+n*fields)
        rom+=61
    return dict(keys=keys,active=a,bytes_used=512*(11 if shelf else 1),marks=n,width=w,
                raw_bytes=20480,rom_bytes=rom,units=c,estimate=sum(meter.PRICE[k]*v for k,v in c.items()))
def read(tree,rom,q,label,cap=24576):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'card')
    need(len(tree)==15872 and len(rom)==69649,'packet')
    m=meter.Meter(cap,rom);op=m.op
    fun=m.fn;exec(CODE,fun.__dict__)
    traces=[];visits=[];why=None;calls=0
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES'if words else'HOLD',reason=reason,words=tuple(words),
              trace=traces,negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,
              visits=visits,opens=[],table_bytes=0)
    try:
        i=TICKS.index(q)
        X=[0]*4
        if label=='Shelf32':
            p=i//3
            visits.append(1+p)
            off=512*p+170*(i%3)
            base=tree[off:off+170];mask,mark=base[:2]
            need(mark in (0,1),'mark')
            f=330 if mark else 102
            for k in range(4):
                off=2+42*k
                X[k]=int.from_bytes(base[off:off+42],'little',signed=True)
            r=2;action='refined'if mark else'ordinary'
        else:
            need(label in ('Beam32','Round32'),'method')
            visits.append(1)
            base=tree[:512];n,w,mask=base[:3]
            flags=int.from_bytes(base[3:7],'little')
            active=[k for k in range(4)if not mask>>k&1]
            a=len(active);J=1+a
            before=(flags&((1<<i)-1)).bit_count()
            if flags>>i&1:
                need(0<=before<n and 3<=w<=42 and a,'mark')
                start=7+J*(32-n)+a*w*before
                need(start+a*w<=512,'address')
                f=op('min',330,op('Sub',op('Mult',8,w),5 if op('Lt',w,14)else 6))
                for j,k in enumerate(active):
                    off=start+w*j
                    X[k]=int.from_bytes(base[off:off+w],'little',signed=True)
                r=2;action='refined'
            else:
                off=7+J*(i-before)
                h=base[off]
                hi=op('Gt',h,0)
                if hi:
                    half=op('LShift',1,op('Sub',h,1))
                    r=op('Add',1,half)
                else:r=2
                for j,k in enumerate(active):
                    field=base[off+1+j]
                    t=op('BitAnd',field,127)
                    if hi:
                        t=op('LShift',t,h)
                        if label=='Beam32':t=op('Add',t,half)
                    if op('GtE',field,128):t=op('USub',t)
                    X[k]=t
                f=4;action='ordinary'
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
