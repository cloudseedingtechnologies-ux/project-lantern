"""Frozen, fresh three-family comparison. No postselection on either route."""
from pathlib import Path
from random import Random
from itertools import islice
import json,sys,collections,hashlib
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import engine,ref26,late26,route27,seal25,reader25,checkpanel,ridgegen,tuned
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def material():
    return {str(p.relative_to(P)):sha(p.read_bytes()) for p in [*P.rglob('*.py'),P/'prior_digest.txt']}
def panels(seed):
    for name,gen in [('general',checkpanel.panel),('ridge',ridgegen.panel)]:
        for _,_,deg,rows,qs in islice(gen(sha((name+seed).encode())),96):
            yield name,deg,rows,qs
    rng=Random(int(seed,16)); exp=tuned.make_exp_cache()
    for i in range(96):
        q,k,u,d=[(5,118,38000,200),(6,98,34000,160),(7,84,26000,140),(4,98,34000,160),(6,65,36000,110),(7,56,32000,92),(5,22,46000,32),(5,118,38000,200)][i%8]
        mirror=rng.choice([-1,1]);salt=rng.randint(6,k-4)
        rows=tuned.build_tuned_rescue_rows(exp,q,k,u+rng.randint(0,5900),rng.randint(28900,33000)/100,d-rng.randint(0,12),4,i%8 in (2,5),-1 if i%8==7 else 1,mirror,salt)
        need(rows is not None,'oversize');rng.shuffle(rows)
        yield 'target_range',6+i%2,rows,[q*mirror,-q*mirror,*rng.sample([-3,-2,-1,1,2,3],2)]
def run(seed):
    ref26.selftest()
    rom=engine.meter.table();seen=set((P/'prior_digest.txt').read_text().splitlines())
    stats=collections.defaultdict(collections.Counter); rec=[]
    for name,deg,rows,qs in panels(seed):
        raw=engine.wire(rows); identity=sha(raw)
        need(identity not in seen,'duplicate');seen.add(identity)
        t=seal25.validate(raw,deg,reader25.seal(engine.build(raw,deg)[0],"weighted"),"weighted")
        ref=ref26.Ref(rows)
        for q in qs:
            outcomes={}
            for kind,fn in [('late26',late26.read),('route27',route27.read)]:
                z=fn(t,rom,q);co=z['credits'];n=len(z['visits']);v=ref.check(q,z)
                need(n in (1,9) and co==sum(engine.PRICE[k]*u for k,u in z['units'].items())<=24576,'tariff')
                adjusted=co+115+1285*(n==9)
                need(adjusted<=24576 and z['reason']!='budget','adjusted')
                need(z['reason']!='tiny' or v['impossible'],'false tiny')
                for tag in [name,'total']:
                    c=stats[tag+'/'+kind]
                    c.update(requests=1,delivery=int(v['delivered']),impossible=int(v['impossible']),credits=co,visits=n,bytes_read=n*512,integer_unpacks=adjusted-co,plus_one=adjusted,early_tried=int(z.get('early_tried',False)),early_wins=int(z['reason']=='early18'),corner_checks=v['corners'])
                    c['max_adjusted']=max(c['max_adjusted'],adjusted)
                outcomes[kind]=(v['delivered'],v['impossible'],z['words'],co,n,z['reason'])
            rec.append([name,identity,q,outcomes])
            a,b=outcomes.values()
            for tag in [name,'total']:
                stats[tag+'/pair'].update(lost=int(a[0] and not b[0]),gained=int(b[0] and not a[0]),word_differences=int(tuple(a[2])!=tuple(b[2])),route_lower=int(b[3]<a[3]),route_higher=int(b[3]>a[3]))
    need(len(rec)==1152,'N')
    return {'rows_hash':sha(json.dumps(rec,separators=(',',':')).encode()),'stats':dict(stats)}
lock=json.loads((P/'lock.json').read_bytes());need(material()==lock,'frozen files')
u=json.loads((P/'draw.json').read_text());need(sha((P/'lock.json').read_bytes())==u['lock'],'draw')
data=run(u['seed']);s=json.dumps(data,indent=2,sort_keys=True)+'\n'
if sys.argv[1:]==['--record']:
    with (P/'results.json').open('x') as o:o.write(s)
else:need(s==(P/'results.json').read_text(),'replay')
print('Router verified',data['rows_hash'],data['stats']['total/pair'])
