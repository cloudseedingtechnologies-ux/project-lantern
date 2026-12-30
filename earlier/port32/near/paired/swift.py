"""Swift. Group once, evaluate only on demand. No query grid at stream setup.
Each gap uses steps of up to 64 keys. Relative weight computed from the smallest
projection, preserving at least Q480 minus nine bits before normalization.
"""
from functools import lru_cache
from collections import Counter
from finite import TICKS,raw_bins,meter,need,CODE
from device import list_code,decode_list
Q=1<<480
@lru_cache(1)
def term(i):
    # Public specification constants by exact polynomial. Error < 2 x next term.
    n=d=1
    for j in range(145,0,-1):
        d*=512*j
        n=n*i+d
    den=d*512*146
    lo=(n*512*146)*Q//den
    hi=(n*512*146+2*i**146)*Q//den
    need(lo==hi and lo.bit_length()<=488,'constant')
    return lo
@lru_cache(1)
def make():
    data=b''.join(term(q*j).to_bytes(61,'little')for q in range(1,17)for j in range(1,65))
    need(len(data)==62464,'table')
    return data.ljust(69649,bytes(1))
def build(raw,rom):
    g=raw_bins(raw)
    mask=sum(1<<j for j in range(4)if not any(r[j+1]for k,r in g))
    out=len(g).to_bytes(2,'little')+bytes([mask])+list_code(g)
    need(len(out)<=4096,'list')
    return out.ljust(15872,bytes(1))
def account(raw,tree):
    n=int.from_bytes(tree[:2],'little');mask=tree[2]
    # Count full-column zero inspection. No per-query prep at seal.
    c=Counter(Add=5*2048,Compare=4*n)
    return dict(keys=n,active=4-mask.bit_count(),bytes_used=512*((3+14*n+511)//512),
                raw_bytes=20480,rom_bytes=0,units=c,estimate=sum(meter.PRICE[k]*v for k,v in c.items()))
def read(tree,rom,q,cap=24576):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'card')
    need(len(tree)==15872 and len(rom)==69649,'packet')
    m=meter.Meter(cap,rom);op=m.op
    fun=m.fn;exec(CODE,fun.__dict__)
    traces=[];visits=[1];why=None;calls=0
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES'if words else'HOLD',reason=reason,words=tuple(words),
              trace=traces,negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,
              visits=visits,opens=[],table_bytes=61*m.t['rom'])
    try:
        n=int.from_bytes(tree[:2],'little');mask=tree[2]
        need(1<=n<=257 and mask<=15,'entries')
        f=330;r=2;X=[0]*4
        if mask!=15:
            pages=(3+14*n+511)//512
            visits.extend(range(2,pages+1))
            g=list(decode_list(tree[3:512*pages],n))
            aq=op('abs',q)
            if op('Lt',q,0):g.reverse()
            # Dictionary lookup binds a structural index. Charge the numerical
            # gap, comparison and repetition separately. At most 64 cached powers.
            cache={}
            last=g[0][0]
            active=[i+1 for i in range(4)if not mask>>i&1]
            s=[0]*5
            w=Q
            for k,vec in g:
                gap=op('abs',op('Sub',k,last))
                while op('Gt',gap,0):
                    d=op('min',gap,64)
                    if d not in cache:
                        m.tick('rom')
                        off=((aq-1)*64+d-1)*61
                        cache[d]=int.from_bytes(rom[off:off+61],'little')
                    w=op('RShift',op('Mult',w,cache[d]),480)
                    gap=op('Sub',gap,d)
                for i in [0]+active:
                    s[i]=op('Add',s[i],op('Mult',vec[i],w))
                last=k
            for i in active:
                X[i-1]=op('FloorDiv',op('LShift',s[i],456),s[0])
        calls=1
        words,ok,terms=fun.positive(X,f,r,mask)
        traces.append(dict(action='swift',centers=tuple(X),radius=r,fraction=f,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return finish('YES','swift',words)
        need(mask!=15,'zero')
        no=fun.negative(terms,f,r)
        why=dict(rule='least words or distance',impossible=no,cost=m.cost)
        traces[-1]['negative']=why
        return finish('IMPOSSIBLE','swift')if no else finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')
