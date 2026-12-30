"""Single-root polynomial and Abel routes. Entire build is query-blind."""
from pathlib import Path
import ast,sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from engine import *
def compile_poly():
    src=ast.parse((B/'localpoly.py').read_bytes())
    for i,n in enumerate(src.body):
        if isinstance(n,ast.FunctionDef):src.body[i]=meter.Instrument().visit(n)
    return compile(ast.fix_missing_locations(src),'localpoly.py','exec')
CODE=compile_poly()
def prefix(col,layers):
    if not any(col):return 255,[]
    t=0;best=(t,col);norm=sum(map(abs,col))
    while t<layers and sum(col)==0:
        b=[];s=0
        for x in col[:-1]:
            s+=x;b.append(s)
        t+=1;col=b;u=sum(map(abs,col))
        if u>1<<30:break
        if u<norm*31**(t-best[0]):best=(t,col);norm=u
    return best
def pack(c,layers):
    e,v=prefix(c,layers)
    if not v:return b'\xff'+bytes(99)
    a=(sum(map(abs,v))-1).bit_length()
    need(0<=a<=30,'exponent')
    b=bytearray((e,a))
    # Fixed moment j uses k^j with a single nearest-integer quantization, ties upward.
    terms=[(k,x) for k,x in enumerate(v,-128)if x]
    anchor=(terms[0][0]+terms[-1][0])//2
    terms=[(k-anchor,x)for k,x in terms]
    bpow=(max(1,max(abs(k)for k,x in terms))-1).bit_length()
    need(bpow<=7,'radius')
    for j in range(19):
        s=sum(x for k,x in terms)
        b.extend((((s<<(38+1))+(1<<(a+7*j)))>>(a+7*j+1)).to_bytes(5,'little',signed=True))
        terms=[(k,k*x)for k,x in terms]
    return bytes(b)+anchor.to_bytes(2,"little",signed=True)+bytes([bpow])
def unpack(b):
    need(len(b)==512 and not any(b[500:]),'root dimensions')
    for j in range(5):
        p=100*j;e,a=b[p:p+2]
        need((e<=13 and a<=30) or (e==255 and not any(b[p+1:p+97])),'field')
        yield e,a,[int.from_bytes(b[k:k+5],'little',signed=True)for k in range(p+2,p+97,5)],int.from_bytes(b[p+97:p+99],'little',signed=True),b[p+99]
def seal(original,layers):
    need(layers in (0,1,13) and len(original)==31*512,'mode')
    cols=[x for s in range(8) for k,x in unpack_shard(original[(s+7)*512:(s+8)*512],s)]
    root=b''.join(pack(list(c),layers)for c in zip(*cols))
    need(len(root)==500,'layout')
    return root.ljust(512,b'\0')+original[512:]
def read(t,rom,q,detail=False,cap=CAP):
    need(len(t)==31*NODE and 0<abs(q)<=16 and type(q)is int and 0<=cap<=CAP,'card')
    met=Meter(cap,rom);f=met.fn;exec(CODE,f.__dict__);exec(KERNEL,f.__dict__)
    rec=[];slots=[];attempts=0
    def consume(i):
        need(1<=i<=15 and i not in slots and len(slots)<NODES,'slots')
        slots.append(i)
        return t[(i-1)*512:i*512]
    def vote(box,path,bits):
        nonlocal attempts
        attempts+=1
        need(attempts<=GATES,'attempts')
        w,ok=f.gate(box)
        rec.append(dict(box=box,action=path,words=w,ok=ok,bits=bits,cost=met.cost))
        return w if ok else ()
    def done(reason,w=()):
        need(met.cost<=cap and sum(met.t[k]*PRICE[k]for k in PRICE)==met.cost,'cost')
        return dict(status='YES' if w else 'HOLD',words=w,reason=reason,credits=met.cost,
                    trace=rec,units=met.t,attempts=attempts,visits=slots,opens=[],denied=met.denied)
    def groups():
        for s in range(8):yield from unpack_shard(consume(8+s),s)
    try:
        w=vote(f.poly(met.fetch,unpack(consume(1)),q),'poly',192)
        if w:return done('root',w)
        if detail:
            w=vote(f.fine(met.fetch,groups(),q),'detail',128)
            if w:return done('detail',w)
        return done('hold')
    except Halt:return done('budget')
