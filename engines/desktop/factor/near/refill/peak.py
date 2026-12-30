"""Single-pass marked precision as a competing method. See PEAK.md."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import refill as ref
from refill import mirror,need,trim,slim,TICKS,meter,CODE
from slim import port
BITS=499
def weighted(groups,q,powers):
    base=groups[0][0]if q>0 else groups[-1][0]
    mass=x=y=z=u=0
    for k,(n,a,b,c,d)in groups:
        w=powers[abs(k-base)]
        mass+=n*w;x+=a*w;y+=b*w;z+=c*w;u+=d*w
    return mass,(x,y,z,u)
def full_values(g,table,hard,active,high):
    top=354 if high else 99
    result={}
    if high:
        sq={x[0]for x in hard}
        for j in sorted({abs(q)for q in sq}):
            pos=ref.loc+83*(j-1)
            step=int.from_bytes(table[pos:pos+83],'little')>>(656-BITS)
            W=[1<<BITS]
            for _ in range(g[-1][0]-g[0][0]):
                W.append(W[-1]*step>>BITS)
            need(W[-1].bit_length()<=511,'step')
            for k in (j,-j):
                if k in sq:result[k]=weighted(g,k,W)
    out=[]
    for q,d,x in hard:
        if high:d,x=result[q]
        for lane in active:
            num=x[lane]<<(126+top)
            need(num.bit_length()<=1023,'width')
            out.append(num//d)
    return out

def marked(xs,room,high):
    bound=45 if high else 13
    m=len(xs)
    w=min(bound,room//m)
    need(3<=w<=bound,'fixed')
    buf=bytearray()
    if w<bound:
        sizes=[trim.width(x) for x in xs]
        need(max(sizes)<=bound,'max field')
        for more in range(bound,w,-1):
            trial=[max(1,b+more-bound)for b in sizes]
            if sum(trial)+m<=room:
                buf.extend(trial)
                w=more
                break
    var=bool(buf)
    widths=list(buf)if var else [w]*m
    for x,b in zip(xs,widths,strict=True):
        buf.extend((x>>(8*(bound-w))).to_bytes(b,'little',signed=True))
    need(len(buf)<=room,'payload')
    return w,var,buf

def first(g,table,quick):
    mask=sum(1<<i for i in range(4)if not any(t[i+1]for _,t in g))
    flags,plain,hard=mirror.paired(g,mask,table)
    lanes=[i for i in range(4)if not mask>>i&1]
    n=len(hard);a=len(lanes);step=(18*a+7)//8
    codes=[port.encode(v[i],d)for q,d,v in plain for i in lanes]
    block=slim.pack(codes)if n else b''
    sparse=bool(n and len(block)<step*len(plain))
    if not sparse:
        plain_bytes=bytearray()
        if a:
            for j in range(0,len(codes),a):
                x=sum(z<<(18*i)for i,z in enumerate(codes[j:j+a]))
                plain_bytes.extend(x.to_bytes(step,'little'))
        block=bytes(plain_bytes)
    w=0;var=high=False;field=b''
    if n:
        need(a>0,'marked')
        room=505-len(block)
        high=not quick and room>=14*n*a
        xs=full_values(g,table,hard,lanes,high)
        w,var,field=marked(xs,room,high)
    header=bytes([n+128*sparse+64*var,w,mask+16*high])+flags.to_bytes(4,'little')
    buf=header+block+field
    need(len(buf)<=512,'compact')
    return buf.ljust(15872,b'\0')

def build(raw,table,quick=False,cold=False):
    g=mirror.grouped(raw)
    p=first(g,table,quick)
    return ref.packet(p,g)if cold else p

def read_one(head,table,q,cap):
    k,w,mx=head[:3]
    flags=int.from_bytes(head[3:7],'little')
    n=k&63;mask=mx&15
    active=[i for i in range(4)if not mask>>i&1]
    a=len(active);M=a*n;stride=(18*a+7)//8
    i=TICKS.index(q)
    rank=(flags&((1<<i)-1)).bit_count()
    if k&128:
        u=(32-n)*a
        z=(u+7)//8
        small=int.from_bytes(head[7:7+z],'little')
        signs=int.from_bytes(head[7+z:7+2*z],'little')
        start=7+2*z+((u-small.bit_count())*17+7)//8
    else:start=7+(32-n)*stride
    if not flags>>i&1:
        clean=bytearray(head);clean[0]=n;clean[2]=mask
        if k&128:
            restored=slim.restore(head,i-rank,7+2*z,a,small,signs)
            off=7+(i-rank)*stride
            clean[off:off+stride]=restored.to_bytes(stride,'little')
        return port.read(trim.View(clean),table,q,cap)
    widths=head[start:start+M]if k&64 else (w,)*M
    p=start+(M if k&64 else 0)+sum(widths[:rank*a])
    x=[0]*4
    for j,b in zip(active,widths[rank*a:rank*a+a],strict=True):
        need(1<=b<=w and p+b<=512,'mark')
        x[j]=int.from_bytes(head[p:p+b],'little',signed=True)
        p+=b
    m=meter.Meter(cap,table)
    op=m.op;fun=m.fn;exec(CODE,fun.__dict__)
    traces=[];why=None;calls=0
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES'if words else'HOLD',reason=reason,words=tuple(words),trace=traces,
              negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,visits=[1],opens=[],table_bytes=0)
    try:
        f=op('Sub',op('Mult',w,8),6 if mx&16 else 5)
        calls+=1
        words,ok,terms=fun.positive(x,f,2,mask)
        traces.append(dict(action='marked',centers=tuple(x),radius=2,fraction=f,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return finish('YES','marked',words)
        no=fun.negative(terms,f,2)
        why=dict(rule='least words or distance',impossible=no,cost=m.cost)
        traces[-1]['negative']=why
        return finish('IMPOSSIBLE','marked')if no else finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')
def read(tree,table,q,cap=24576,cold=False):
    need(len(tree)==15872 and len(table)==69649 and type(q)is int and 1<=abs(q)<=16 and
         type(cap)is int and 0<=cap<=24576,'input')
    page=tree[:512]
    z=read_one(page,table,q,cap)
    if z['outcome']!='HOLD'or z['denied']or not cold:return z
    return ref.extra(tree,table,q,cap,z,page)
