"""EE3.7 independent fresh panel draws. No fixture-dependent sampling."""
import csv,hashlib,json,os,sys,types
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parent
P=R.parent/'base'/'previous'/'parent'/'paired'
def need(x,key):
    if not x:raise ValueError(key)
def h(data):return hashlib.sha256(data).hexdigest()
def enc(z):return (json.dumps(z,indent=2,sort_keys=True)+'\n').encode()
def write(f,b):
    with f.open('xb')as q:q.write(b)
def files():
    return {f.relative_to(R.parent).as_posix():h(f.read_bytes())for f in [
             R/'replay.py',R.parent/'PLAN.md',R.parent/'base'/'rapid'/'rapid.py',R.parent/'base'/'previous'/'fresh'/'draw.json',R.parent/'base'/'previous'/'SHA256SUMS',R.parent/'traces.py',R.parent/'base'/'SHA256SUMS',R.parent/'base'/'fresh'/'draw.json',R.parent/'Evidence_Engine_v3_6_Standby.py',P/'prior.txt',P/'freeze.json',P/'draw.json',P/'costs.csv',
             *sorted(P.rglob('*.py'))]}
def check_parent():
    a=(P/'freeze.json').read_bytes()
    need(h(a)==json.loads((P/'draw.json').read_bytes())['lock'],'parent lock')
    for f,x in json.loads(a).items():need(h((P/f).read_bytes())==x,f)
def rows(b):return list(csv.DictReader(b.decode().splitlines()))
def extend(p,seeds,known,fun):
    for s in seeds:
        for _,_,raw,_ in p.generate.streams(bytes.fromhex(s)):
            known.add(h(raw));fun.add(p.normalized(raw))
def main():
    mode=sys.argv[1:]
    need(mode in ([],['--lock'],['--draw'],['--generate']),'mode')
    check_parent()
    lock=enc(files())
    if mode==['--lock']:write(R/'freeze.json',lock)
    need((R/'freeze.json').read_bytes()==lock,'freeze')
    if mode==['--lock']:
        print('locked',h(lock));return
    if mode==['--draw']:
        need(not (R/'draw.json').exists(),'once only')
        write(R/'draw.json',enc(dict(freeze=h(lock),seeds=[os.urandom(32).hex()for _ in range(3)])))
        print('drawn',h((R/'draw.json').read_bytes()));return
    draw=json.loads((R/'draw.json').read_bytes())
    need(draw['freeze']==h(lock) and len(draw['seeds'])==3,'draw')
    sys.path.insert(0,str(P))
    import paired as p
    known,fun=p.prior()
    extend(p,[json.loads((P/'draw.json').read_bytes())['seed']],known,fun)
    need(all(x['raw']in known for x in rows((P/'costs.csv').read_bytes())),'parent identities')
    extend(p,json.loads((R.parent/'base'/'previous'/'fresh'/'draw.json').read_bytes())['seeds'],known,fun)
    extend(p,json.loads((R.parent/'base'/'fresh'/'draw.json').read_bytes())['seeds'],known,fun)
    hist=known.copy();histfun=fun.copy()
    batch=types.FunctionType(p.batch.__code__,dict(p.batch.__globals__,prior=lambda:(known,fun)))
    catalog=[];allstats=Counter();unique=Counter();cohort=Counter();both={}
    def put(path,buf):
        if mode==['--generate']:write(path,buf)
        need(path.read_bytes()==buf,path)
    for k,seed in enumerate(draw['seeds'],1):
        panel='new'+str(k)
        sub=R/panel
        if mode==['--generate']:sub.mkdir()
        products=batch(bytes.fromhex(seed),False)
        for name,b in sorted(products.items()):put(sub/name,b)
        costs=rows(products['costs.csv']);calls=rows(products['calls.csv'])
        need(len(costs)==96 and len(calls)==3072,'panel size')
        by={x['name']:x for x in costs}
        need(len(by)==96 and {(x['name'],int(x['q']))for x in calls}=={(i,q)for i in by for q in p.Q},'coverage')
        stats=json.loads(products['summary.json'])
        a=stats['reader']['all'];u=stats['reader']['distinct']
        need(a['YES']+a['IMPOSSIBLE']==3072,'unresolved')
        for x in calls:
            both.setdefault(x['words'],set()).add(x['result'])
            need(len(x['words'].split())==4 and x['result'] in ('YES','IMPOSSIBLE'),'row')
        for b,agg in [(a,allstats),(u,unique)]:
            agg.update({f:b[f]for f in ('n','YES','IMPOSSIBLE','prior','novel','distinct','flat','any')})
        catalog.append(dict(panel=panel,sha256={n:h(b)for n,b in products.items()},raw_prior=a['prior'],
                       old_function=96-a['novel'],first_new_class=u['n'],YES=a['YES'],IMPOSSIBLE=a['IMPOSSIBLE'],
                       dual_verdict_tuples=stats['both'],controls=stats['controls']))
        cohort.update(x['raw']for x in costs)
        extend(p,[seed],known,fun)
        need(all(x['raw']in known for x in costs),'raw')
        print('PASS',catalog[-1],flush=True)
    result=dict(catalog=catalog,combined=allstats,first_new_class=unique,raw_catalog=len(hist),
         raw_distinct=len(cohort),raw_historical_overlap=len(hist & cohort.keys()),historical_classes=len(histfun),
         new_classes=len(fun-histfun),dual_verdict_tuples=sum(len(z)>1 for z in both.values()))
    need(result['new_classes']==unique['n'],'class count')
    put(R/'summary.json',enc(result))
    print('PASS fresh panels',h(enc(result)),allstats,flush=True)
if __name__=='__main__':main()
