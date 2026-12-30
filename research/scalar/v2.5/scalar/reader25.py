"""Astra scalar refinement. Public validation entry point in seal25.py."""
from pathlib import Path
import ast,math
import abel,engine
from engine import meter, Meter, Halt, CAP, KERNEL, unpack_shard, need
from seal25 import validate
W=4**18*math.factorial(18)
mod=ast.parse(Path(__file__).with_name('kernel25.py').read_bytes())
for i,n in enumerate(mod.body):
    if isinstance(n,ast.FunctionDef):mod.body[i]=meter.Instrument().visit(n)
CODE=compile(ast.fix_missing_locations(mod),'kernel25.py','exec')

def pack(c,mode):
    p,v=abel.prefix(c,13)
    if not v:return bytes([255])+bytes(99)
    o=(sum(map(abs,v))-1).bit_length()
    t=[(k,x) for k,x in enumerate(v,-128)if x]
    lo=t[0][0];hi=t[-1][0];mid=(lo+hi)//2
    h=mid if hi-mid<=64 and max(abs(lo),abs(hi))>64 else 0
    def loss(z):return sum(abs(x)*abs(k-z)**19 for k,x in t)
    if mode=='centered' and hi-lo>128:
        L=max(hi-128,lo);U=min(hi,lo+128)
        while U-L>3:
            i=L+(U-L)//3;j=U-(U-L)//3
            if loss(i)<=loss(j):U=j
            else:L=i+1
        h=min(range(L,U+1),key=loss)
    r=max(1,max(abs(k-h) for k,x in t))
    if mode=='coarse':r=1<<(r-1).bit_length()
    if mode in ('weighted','centered'):
        power=loss(h)
        lo=1
        while lo<r:
            mid=(lo+r)//2
            if (mid**19<<o)>=power:r=mid
            else:lo=mid+1
    b=bytearray((p,o))
    array=[(k-h,w)for k,w in t]
    for j in range(19):
        num=sum(w for k,w in array)
        b.extend((((num<<39)+(1<<(o+7*j)))>>(o+7*j+1)).to_bytes(5,'little',signed=True))
        array=[(k,k*w)for k,w in array]
    return bytes(b)+h.to_bytes(2,'little',signed=True)+bytes([r])
def seal(orig,mode):
    cols=[v for j in range(8) for k,v in unpack_shard(orig[(7+j)*512:(8+j)*512],j)]
    h=b''.join(pack(list(c),mode)for c in zip(*cols))
    return h+bytes(12)+orig[512:]
def fields(b):
    for j in range(5):
        v=b[100*j:100*j+100]
        yield v[0],v[1],[int.from_bytes(v[i:i+5],'little',signed=True) for i in range(2,97,5)],int.from_bytes(v[97:99],'little',signed=True),v[99]
def _read(t,rom,q,cap=CAP):
    # Internal only. Precondition: t is the immutable result of validate().
    need(type(q)is int and 1<=abs(q)<=16 and 0<=cap<=CAP,'request')
    met=Meter(cap,rom);f=met.fn;exec(CODE,f.__dict__);exec(KERNEL,f.__dict__)
    seen=[1];events=[]
    def vote(box,scale):
        z,ok=f.gate(box)
        events.append(dict(box=box,scale=scale,ok=ok,words=z,cost=met.cost))
        return z if ok else ()
    def done(r,w=()):
        return dict(reason=r,words=w,credits=met.cost,visits=seen,trace=events,units=met.t)
    def groups():
        for s in range(8):
            seen.append(8+s)
            yield from unpack_shard(t[(s+7)*512:(s+8)*512],s)
    try:
        z=vote(f.poly(met.fetch,fields(t[:512]),q),W<<192)
        if z:return done('root',z)
        z=vote(f.fine(met.fetch,groups(),q),1<<128)
        return done('detail'if z else'hold',z)
    except Halt:return done('budget')
def bind(raw,m,t,mode,rom):
    need(mode in ('coarse','support','weighted','centered'),'kernel')
    checked=validate(raw,m,t,mode)
    return lambda q:_read(checked,rom,q)
