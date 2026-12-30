"""Factor498. Unmodified Duplex498 data. Metered short proof and full gate."""
from pathlib import Path
import sys
H=Path(__file__).resolve().parent;N=H.parent
sys.path.insert(0,str(N/'duplex'))
import reader_duo as duo
from reader_duo import need,meter,CODE
from device import compile_one
SHORT=compile_one(H/'kernels.py')

def gate(xs,F,mask,cap=24576,table=b'',address=1):
    m=meter.Meter(cap,table)
    fun=m.fn;exec(SHORT,fun.__dict__)
    traces=[];why=None;calls=0
    def finish(out,reason,words=()):
        return dict(outcome=out,status='YES' if out=='YES' else'HOLD',reason=reason,words=tuple(words),
              trace=traces,negative=why,units=m.t,credits=m.cost,denied=m.denied,attempts=calls,
              visits=[address],opens=[],table_bytes=0)
    try:
        calls=1
        rule='factor' if F==498 else 'ordinary'
        outcome,w,value=getattr(fun,rule)(xs,mask)
        traces.append(dict(action=rule,centers=tuple(xs),fraction=F,radius=2,mask=mask,words=w,
                            proof=value,verdict=outcome,cost=m.cost))
        if outcome!='MORE':
            return finish(outcome,rule,w if outcome=='YES'else ())
        calls=2
        exec(CODE,fun.__dict__)
        words,ok,terms=fun.positive(xs,F,2,mask)
        traces.append(dict(action='fallback',centers=tuple(xs),fraction=F,radius=2,mask=mask,words=words,ok=ok,cost=m.cost))
        if ok:return finish('YES','fallback',words)
        no=fun.negative(terms,F,2)
        why=dict(rule='least words or distance',impossible=no,cost=m.cost)
        traces[-1]['negative']=why
        return finish('IMPOSSIBLE','fallback')if no else finish('HOLD','uncertain')
    except meter.Halt:return finish('HOLD','budget')

def read(tree,table,q,cap=24576):
    need(type(q)is int and 1<=abs(q)<=16 and type(cap)is int and 0<=cap<=24576,'card')
    need(len(tree)==15872,'size')
    address=abs(q)
    page=tree[512*(address-1):512*address]
    pos=256*(q>0)
    mask,mark=page[pos:pos+2]
    need(mark in (0,1)and mask<=15,'type')
    xs=tuple(int.from_bytes(page[j:j+63],'little',signed=True)for j in range(pos+2,pos+254,63))
    return gate(xs,498 if mark else 102,mask,cap,table,address)
