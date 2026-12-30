"""Read only after loading validated immutable bytes under parent's PYTHON path."""
from pathlib import Path
import ast,sys
import engine,reader25,seal25
from engine import meter, Meter, Halt, need, CAP
B=Path(__file__).resolve().parent
mod=ast.parse((B/'kernel26.py').read_bytes())
for i,n in enumerate(mod.body):
    if isinstance(n,ast.FunctionDef):mod.body[i]=meter.Instrument().visit(n)
CODE=compile(ast.fix_missing_locations(mod),'kernel26.py','exec')
def function(met):
    f=met.fn
    for C in (reader25.CODE,engine.KERNEL,CODE):exec(C,f.__dict__)
    return f
def read_checked(t,rom,q,method,cap=CAP):
    """Internal, method identified before the query. Trace fields are offline observations."""
    need(type(q)is int and 1<=abs(q)<=16 and 0<=cap<=CAP and method in ('fixed','adaptive','reuse','joint','radius','shared18'),'request')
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
        if method!='shared18' and f.exactzero(cols):
            box=[(1,112640),(0,0),(0,0),(0,0),(0,0)]
            return finish('zero',vote(box,1))
        again=True
        short=(method=='radius') or (method in ('adaptive','joint') and not f.fastlarge(q))
        if short:
            plan,M,again=f.prepare(cols,q,f.narrow)
            selection=met.cost
            orders=tuple(v[0]for v in plan)
            w=vote(*f.shared(met.fetch,cols,q,plan,M))
            if w:return finish('root',w)
            if method!='shared18' and f.tiny(trace[-1]['box'],trace[-1]['words']):return finish('tiny')
        if again:
            plan,M=f.fixed(cols,q)
            if not short:
                selection=met.cost
                orders=tuple(v[0]for v in plan)
            w=vote(*f.shared(met.fetch,cols,q,plan,M))
            if w:return finish('retry' if short else 'root',w)
            if method!='shared18' and f.tiny(trace[-1]['box'],trace[-1]['words']):return finish('tiny')
        if method in ('reuse','joint'):
            counts,raw=f.signed(met.fetch,entries(),q,cols)
            last=trace[-1]
            w=vote(f.hybrid(raw,last['box'][0],last['scale']),last['scale'])
            if w:return finish('mixed',w)
            if method!='shared18' and f.tiny(trace[-1]['box'],trace[-1]['words']):return finish('tiny')
            raw[0]=f.mass(met.fetch,counts,q)
        else:
            raw=(f.fine if method=='shared18' else f.direct)(met.fetch,entries(),q)
        w=vote(raw,1<<128)
        return finish('detail' if w else 'hold',w)
    except Halt:return finish('budget')
def bind(raw,m,t,rom,method):
    need(type(rom)is bytes and rom==meter.table(),'ROM')
    tb=seal25.validate(raw,m,t,'weighted')
    return lambda q:read_checked(tb,rom,q,method)

