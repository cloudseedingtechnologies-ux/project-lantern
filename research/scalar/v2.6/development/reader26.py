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
    need(type(q)is int and 1<=abs(q)<=16 and 0<=cap<=CAP and method in ('fixed','radius','adaptive'),'request')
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
        if method!='fixed':
            plan,M=f.prepare(cols,q,1 if method=='adaptive' else 2)
            selection=met.cost
            orders=tuple(v[0]for v in plan)
            w=vote(*f.shared(met.fetch,cols,q,plan,M))
            if w:return finish('root',w)
        plan,M=f.fixed(cols,q)
        if method=='fixed':
            selection=met.cost
            orders=tuple(v[0]for v in plan)
        w=vote(*f.shared(met.fetch,cols,q,plan,M))
        if w:return finish('retry' if method!='fixed' else 'root',w)
        w=vote(f.fine(met.fetch,entries(),q),1<<128)
        return finish('detail' if w else 'hold',w)
    except Halt:return finish('budget')
def bind(raw,m,t,rom,method):
    need(rom==meter.table(),'ROM')
    tb=seal25.validate(raw,m,t,'weighted')
    return lambda q:read_checked(tb,rom,q,method)

