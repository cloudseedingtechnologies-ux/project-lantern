"""v2.6 refinement order. Retain all eight shards as usual, use their signed sums first."""
import reader25
from reader26 import function,Meter,need,CAP,Halt,engine
def read(t,rom,q,cap=CAP):
    need(type(q)is int and 1<=abs(q)<=16 and 0<=cap<=CAP,'request')
    met=Meter(cap,rom);f=function(met)
    cols=list(reader25.fields(t[:512]))
    trace=[];seen=[1];selection=0;orders=()
    def vote(box,scale):
        words,ok=f.compact(box)
        trace.append(dict(words=words,box=box,scale=scale,cost=met.cost,ok=ok))
        return words if ok else ()
    def finish(reason,words=()):
        return dict(reason=reason,credits=met.cost,units=met.t,words=words,trace=trace,visits=seen,selection=selection,orders=orders)
    def entries():
        for j in range(8):
            seen.append(j+8)
            yield from engine.unpack_shard(t[(j+7)*512:(j+8)*512],j)
    try:
        if f.exactzero(cols):
            box=[(1,112640),(0,0),(0,0),(0,0),(0,0)]
            return finish('zero',vote(box,1))
        if f.fastlarge(q):
            plan,M=f.fixed(cols,q)
            retry=False
        else:
            plan,M,retry=f.prepare(cols,q,f.narrow)
        selection=met.cost
        orders=tuple(v[0]for v in plan)
        w=vote(*f.shared(met.fetch,cols,q,plan,M))
        if w:return finish('root',w)
        if f.tiny(trace[-1]['box'],trace[-1]['words']):return finish('tiny')
        counts,raw=f.signed(met.fetch,entries(),q,cols)
        last=trace[-1]
        w=vote(f.hybrid(raw,last['box'][0],last['scale']),last['scale'])
        if w:return finish('mixed',w)
        if f.tiny(trace[-1]['box'],trace[-1]['words']):return finish('tiny')
        raw[0]=f.mass(met.fetch,counts,q)
        w=vote(raw,1<<128)
        if w:return finish('detail',w)
        if retry:
            plan,M=f.fixed(cols,q)
            w=vote(*f.shared(met.fetch,cols,q,plan,M))
            if w:return finish('late18',w)
            if f.tiny(trace[-1]['box'],trace[-1]['words']):return finish('tiny')
        return finish('hold')
    except Halt:return finish('budget')

