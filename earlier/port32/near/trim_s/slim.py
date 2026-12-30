"""Post-transfer S layout. Lossless before additional precision is used."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'trim'))
import trim
from trim import need,lens,port,mirror,beam,meter,TICKS,CODE
def pack(ordinary):
    n=(len(ordinary)+7)//8
    small=sign=cursor=buf=bits=0
    blob=bytearray()
    for i,field in enumerate(ordinary):
        sign|=(field>>17)<<i
        x=field&131071
        if x==1:small|=1<<i
        else:
            buf|=x<<bits;bits+=17
            while bits>=8:
                blob.append(buf&255);buf>>=8;bits-=8
    if bits:blob.append(buf)
    need(len(blob)==(17*(len(ordinary)-small.bit_count())+7)//8,'short block')
    return small.to_bytes(n,'little')+sign.to_bytes(n,'little')+blob
def build(raw,rom,paired=True,hot=None):
    g=mirror.grouped(raw)
    mask=sum(1<<j for j in range(4)if not any(v[j+1]for k,v in g))
    flags,plain,hard=mirror.paired(g,mask,rom,hot)if paired else beam.survey(g,rom,mask)
    active=[j for j in range(4)if not mask>>j&1]
    n=len(hard);a=len(active);M=n*a
    stride=(18*a+7)//8
    L=7+(32-n)*stride
    W=min(42,(512-L)//M)if n else 0
    entries=[port.encode(v[j],d) for q,d,v in plain for j in active]
    header=bytearray((n,W,mask))+flags.to_bytes(4,'little')
    small=False;suffix=bytearray()
    if n:
        hi=W>=14
        inc=int.from_bytes(rom[69410:69471],'little') if hi else 0
        gain=min(15,(42 if hi else 13)-W)
        F=8*(W+gain)-(6 if hi else 5)
        xs=[]
        for q,d,v in hard:
            if hi:d,v=lens.extra(g,inc,q)
            for j in active:
                num=v[j]<<(126+F)
                need(num.bit_length()<=1023 and d.bit_length()<=511,'seal width')
                xs.append(num//d)
        # At most 128 active fields. No buffers proportional to the stream.
        widths=[trim.width(x>>(8*gain)) for x in xs]
        need(len(widths)==M and all(1<=b<=W for b in widths),'widths')
        available=512-M-sum(widths)
        d=max(0,min(gain,(available-L)//M))
        if d<gain:
            block=pack(entries)
            alt=min(gain,(available-7-len(block))//M)
            if alt>d:
                d=alt
                small=True
                header[0]|=128
        if d:
            header[2]|=d<<4
            suffix.extend(widths)
        else:widths=[W]*M
        for x,b in zip(xs,widths,strict=True):
            suffix.extend((x>>(8*(gain-d))).to_bytes(b+d,'little',signed=True))
    if small:header.extend(block)
    elif a:
        for j in range(0,len(entries),a):
            field=sum(k<<(18*i)for i,k in enumerate(entries[j:j+a]))
            header.extend(field.to_bytes(stride,'little'))
    header.extend(suffix)
    need(len(header)<=512,'record')
    return bytes(header).ljust(15872,b'\0')
def restore(base,i,start,a,small,sign):
    f=0
    for j in range(a):
        k=i*a+j
        if small>>k&1:v=1
        else:
            pos=(k-(small&((1<<k)-1)).bit_count())*17
            p=start+pos//8
            v=(int.from_bytes(base[p:p+3],'little')>>(pos%8))&131071
        f|=(v|(((sign>>k)&1)<<17))<<(18*j)
    return f
def read(tree,rom,q,cap=24576,guard=False):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'card')
    need(len(tree)==15872 and len(rom)==69649,'packet')
    v=tree[:512];k,w,mx=v[:3]
    mask=mx&15;d=mx>>4;n=k&63;special=k>>7
    if not special and (not guard or not d):return trim.read(tree,rom,q,cap)
    need(n<=32 and d and not k&64,'record')
    i=TICKS.index(q)
    flags=int.from_bytes(v[3:7],'little')
    before=(flags&((1<<i)-1)).bit_count()
    active=[j for j in range(4)if not mask>>j&1]
    a=len(active);U=(32-n)*a;stride=(18*a+7)//8;M=n*a
    L=7+(32-n)*stride
    start=L
    if special:
        z=(U+7)//8
        small=int.from_bytes(v[7:7+z],'little')
        signs=int.from_bytes(v[7+z:7+2*z],'little')
        start=7+2*z+((U-small.bit_count())*17+7)//8
    if not flags>>i&1:
        if not special:return trim.read(tree,rom,q,cap)
        group=restore(v,i-before,7+2*z,a,small,signs)
        temp=bytearray(512);temp[:7]=v[:7];temp[0]=n;temp[2]=mask
        off=7+(i-before)*stride
        temp[off:off+stride]=group.to_bytes(stride,'little')
        return port.read(trim.View(temp),rom,q,cap)
    widths=v[start:start+M]
    prior=max(0,min(d,(512-L-M-sum(widths))//M))
    pos=start+M+before*a*d+sum(widths[:before*a])
    need(n>before and 3<=w and w+d<=(42 if w>=14 else 13) and a,'mark')
    bounds=[]
    for j in active:
        b=widths[before*a+len(bounds)]
        need(1<=b<=w and pos+b+d<=512,'field')
        bounds.append((j,pos+d,pos+d+b))
        pos+=b+d
    def decode(extra):
        out=[0]*4
        for j,h,t in bounds:out[j]=int.from_bytes(v[h-extra:t],'little',signed=True)
        return tuple(out)
    meter0=meter.Meter(cap,rom);op=meter0.op
    fun=meter0.fn;exec(CODE,fun.__dict__)
    traces=[];why=None;calls=0;tie=None
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES'if words else'HOLD',reason=reason,words=tuple(words),trace=traces,
            negative=why,units=meter0.t,credits=meter0.cost,denied=meter0.denied,attempts=calls,
            visits=[1],opens=[],table_bytes=0,tie=tie)
    try:
        f0=op('min',330,op('Sub',op('Mult',8,w),5 if op('Lt',w,14)else 6))
        X0=decode(0)
        if guard:
            whole=op('LShift',1,f0)
            half=op('RShift',whole,1)
            low=op('Sub',whole,1)
            tie=False
            for j in active:
                if op('Eq',op('BitAnd',X0[j],low),half):tie=True
        sequence=(d,) if tie is False else ((0,prior,d) if 0<prior<d else(0,d))
        for extra in sequence:
            f=op('Add',f0,op('Mult',8,extra)) if extra else f0
            X=decode(extra) if extra else X0
            action='refined'if not extra else 'tail'if extra==prior else 'expanded'
            calls+=1
            words,ok,terms=fun.positive(X,f,2,mask)
            traces.append(dict(action=action,centers=X,radius=2,fraction=f,mask=mask,words=words,ok=ok,cost=meter0.cost))
            if ok:return finish('YES',action,words)
            no=fun.negative(terms,f,2)
            why=dict(rule='least words or distance',impossible=no,cost=meter0.cost)
            traces[-1]['negative']=why
            if no:return finish('IMPOSSIBLE',action)
        return finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')
