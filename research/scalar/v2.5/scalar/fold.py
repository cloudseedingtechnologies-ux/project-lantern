"""Exploratory same-root retry. python3 -IBS fold.py PARENT SWARM RESULTS"""
import sys,math,ast,csv,json
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
import replay as a
from replay import r,engine,seal25,require,parent
def prove():
    T=[2];U=[0,1]
    for _ in range(2,20):T,U=U,[x-y for x,y in zip([0]+U,T+[0,0])]
    require(U[1::2]==[-19,285,-1254,2508,-2717,1729,-665,152,-19,1] and not any(U[::2]),'Chebyshev')
    e=[F(1)]*19;d=[F(0)]*19
    for n in range(19,27):
        def weighted(arr):
            return sum(F(abs(c),1<<(19-j))*arr[n-19+j] for j,c in enumerate(U[:-1]))
        e.append(weighted(e));d.append(F(1,1<<18)+weighted(d))
    w=[F(4**i,math.factorial(i)) for i in range(28)]
    q=sum(x*y for x,y in zip(w,e))/2
    u=(1<<38)*sum(x*y for x,y in zip(w,d))
    tail=(1<<38)*F(5,4)*w[27]
    require(q+u+tail<32,'tail')
    return [str(v)for v in (q,u,tail)]
mod=ast.parse((B/'fold_kernel.py').read_bytes())
for j,f in enumerate(mod.body):
    if isinstance(f,ast.FunctionDef):mod.body[j]=engine.meter.Instrument().visit(f)
kernel=compile(ast.fix_missing_locations(mod),'fold_kernel.py','exec')
def retry(t,rom,q,ref):
    met=engine.Meter(24576,rom);f=met.fn
    exec(r.CODE,f.__dict__);exec(kernel,f.__dict__);exec(engine.KERNEL,f.__dict__)
    cols=tuple(r.fields(t[:512]))
    steps=[]
    def attempt(box,d,stage):
        z,ok=f.gate(box);steps.append(dict(box=box,scale=d,words=z,ok=ok))
        return z if ok else ()
    result=attempt(f.poly(met.fetch,cols,q),r.W<<192,'root')
    require(not result,'unexpected root pass')
    cost=met.cost
    result=attempt(f.fold(met.fetch,cols,q),(8**26*math.factorial(26))<<96,'fold')
    which='fold'
    if not result:
        groups=(w for j in range(8) for w in engine.unpack_shard(t[(7+j)*512:(8+j)*512],j))
        result=attempt(f.fine(met.fetch,groups,q),1<<128,'detail')
        which='detail'if result else'hold'
    z=dict(words=result,credits=met.cost,units=met.t,visits=[1]if which=='fold'else [1,*range(8,16)],reason=which,trace=steps[:2])
    if len(steps)>2:
        for p in steps:
            z.update(trace=[p],words=p['words']if p['ok']else())
            up=a.audit(z,ref)
    else:up=a.audit(z,ref)
    return dict(stage=which,credits=met.cost,div=met.t['FloorDiv'],base_credit=cost,words=' '.join('%04x'%u for u in result),upper=up)
def main():
    proof=prove();rom=engine.meter.table()
    rec=list(csv.DictReader((a.O/'paired.csv').open()))
    out=[]
    for tag in ('centered','weighted'):
        sel=[x for x in rec if x['method']==tag and x['stage']!='root']
        idx={(x['suite'],x['panel'],x['name'],int(x['q'])):x for x in sel}
        for s,it in a.groups():
            if s not in ('fresh','cobalt'):continue
            for p,n,f,m,rows,qs in it:
                for q in qs:
                    key=(s,p,n,q)
                    if key not in idx:continue
                    x=idx.pop(key);raw=engine.wire(rows)
                    t=seal25.validate(raw,m,r.seal(engine.build(raw,m)[0],tag),tag)
                    require(a.digest(raw)==x['raw'] and a.digest(t)==x['tree'],'binding')
                    y=retry(t,rom,q,parent.referee.reference(rows,q))
                    require((y['stage']=='hold')==(x['impossible']=='1'),'no regression')
                    y.update(tag=tag,suite=s,name=n,q=q,raw=x['raw'],changed=y['words']!=x['words'],delta=y['credits']-int(x['credits']),delta_div=y['div']-int(x['div']))
                    out.append(y)
        require(not idx,'missing')
    print(json.dumps(dict(proof=proof,results=out),indent=2,sort_keys=True))
if __name__=='__main__':main()
