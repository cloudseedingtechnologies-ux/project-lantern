"""One-record scalar extension. Integer centers only, full original proof is tried first."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'paired'),str(here.parent/'mirror')]
import port,lens,beam,mirror
from finite import need,CODE,meter,TICKS

def width(x):
    # Decode signed including the exact endpoints -128, -32768, ...
    return ((~x if x<0 else x).bit_length()+8)//8

def build(raw,rom,paired=False,hot=None):
    groups=mirror.grouped(raw)
    mask=sum(1<<j for j in range(4) if not any(v[j+1]for _,v in groups))
    if paired:
        flags,plain,hard=mirror.paired(groups,mask,rom,hot)
    else:
        flags,plain,hard=beam.survey(groups,rom,mask)
    n=len(hard)
    active=[j for j in range(4) if not mask>>j&1]
    a=len(active);M=n*a;stride=(18*a+7)//8
    W=min(42,(505-(32-n)*stride)//M) if n else 0
    head=bytearray([n,W,mask])+flags.to_bytes(4,'little')
    for q,s,v in plain:
        bits=sum(port.encode(v[j],s)<<(18*i)for i,j in enumerate(active))
        head.extend(bits.to_bytes(stride,'little'))
    if n:
        high=W>=14
        inc=int.from_bytes(rom[69410:69471],'little') if high else 0
        H=42 if high else 13
        growth=min(15,H-W)
        F=8*(W+growth)-(6 if high else 5)
        fields=[]
        for q,s,v in hard:
            if high:s,v=lens.extra(groups,inc,q)
            for j in active:
                num=v[j]<<(126+F)
                need(num.bit_length()<=1023 and s.bit_length()<=511,'sealed lanes')
                fields.append(num//s)
        sizes=[width(x>>(8*growth)) for x in fields]
        need(len(sizes)==M and all(1<=b<=W for b in sizes),'prefix')
        d=max(0,min(growth,(512-len(head)-M-sum(sizes))//M))
        if d:
            head[2]|=d<<4
            head.extend(sizes)
        else:
            sizes=[W]*M
        for x,b in zip(fields,sizes,strict=True):
            head.extend((x>>(8*(growth-d))).to_bytes(b+d,'little',signed=True))
    need(len(head)<=512 and mask<16,'capacity')
    return bytes(head).ljust(15872,b'\0')

def read(tree,rom,q,cap=24576):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'card')
    need(len(tree)==15872 and len(rom)==69649,'packet')
    base=tree[:512];n,w,fm=base[:3];mask=fm&15;d=fm>>4
    if not d:return port.read(tree,rom,q,cap)
    flags=int.from_bytes(base[3:7],'little')
    i=TICKS.index(q)
    if not(flags>>i&1):
        # Same payload positions. Normalize the header as part of field decoding.
        block=bytearray(base)
        block[2]=mask
        # Use the same ordinary decoder and exact meter, copying no other page.
        return port.read(View(block),rom,q,cap)
    before=(flags&((1<<i)-1)).bit_count()
    active=[k for k in range(4)if not mask>>k&1]
    a=len(active);stride=(18*a+7)//8
    need(0<=before<n<=32 and 3<=w and w+d<=(42 if w>=14 else 13) and a,'mark')
    start=7+stride*(32-n)
    sizes=base[start:start+a*n]
    first=a*before
    pos=start+a*n+sum(sizes[:first])+first*d
    offsets=[]
    for j in active:
        b=sizes[first+len(offsets)]
        need(1<=b<=w and pos+b+d<=512,'width')
        offsets.append((j,pos,pos+d,pos+d+b))
        pos+=d+b
    m=meter.Meter(cap,rom);op=m.op
    fun=m.fn;exec(CODE,fun.__dict__)
    traces=[];why=None;calls=0
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES' if words else 'HOLD',reason=reason,words=tuple(words),
                    trace=traces,negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,
                    visits=[1],opens=[],table_bytes=0)
    try:
        f=op('min',330,op('Sub',op('Mult',8,w),5 if op('Lt',w,14)else 6))
        for level in (0,1):
            if level:f=op('Add',f,op('Mult',8,d))
            X=[0]*4
            for j,lo,hi,end in offsets:
                X[j]=int.from_bytes(base[lo if level else hi:end],'little',signed=True)
            action='tail' if level else 'refined'
            calls+=1
            words,ok,terms=fun.positive(X,f,2,mask)
            traces.append(dict(action=action,centers=tuple(X),radius=2,fraction=f,mask=mask,words=words,ok=ok,cost=m.cost))
            if ok:return finish('YES',action,words)
            no=fun.negative(terms,f,2)
            why=dict(rule='least words or distance',impossible=no,cost=m.cost)
            traces[-1]['negative']=why
            if no:return finish('IMPOSSIBLE',action)
        return finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')

class View:
    """Logical tree with only its first record resident. Reject all other reads."""
    def __init__(self,page):self.p=page
    def __len__(self):return 15872
    def __getitem__(self,item):
        need(item==slice(None,512,None),'record')
        return self.p
