"""After the two main draws. Test cutoff 5 in one new concentrated draw."""
import ast,sys,tempfile,csv,json,math
from pathlib import Path
from collections import Counter
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from run26 import read,pin,need,boot,Ref,canon,sha,words,save
from inputs26 import unpack
from ridgegen import panel,FAMILIES
def summary(rows):
    out={}
    for m in sorted({r['method'] for r in rows}):
        s=[r for r in rows if r['method']==m]
        v=sorted(r['credits'] for r in s)
        d={k:sum(r[k] for r in s) for k in ('credits','div','repeats','changed','delivered','impossible','corners','intervals','visits','gates','less','more')}
        d.update(n=len(v),peak=v[-1],max_ppq=max(r['ppq']for r in s),
             p50=v[math.ceil(.5*len(s))-1],p95=v[math.ceil(.95*len(s))-1],p99=v[math.ceil(.99*len(s))-1])
        out[m]=d
    return out
def run(tmp,dest):
    for f,h in read(B/'ridge_lock.json').items():need(pin(B/f)==h,f)
    draw=read(B/'ridge_seed.json')
    need(draw['freeze']==pin(B/'ridge_lock.json'),'draw')
    boot(unpack(tmp/'inputs'))
    import engine,reader25,reader26,seal25
    rom=engine.meter.table()
    codes={7:reader26.CODE}
    raw=(B/'kernel26.py').read_text()
    for k in [4,5]:
        need(raw.count('abs(q)>7')==1,'single dispatch constant')
        mod=ast.parse(raw.replace('abs(q)>7','abs(q)>'+str(k)))
        for j,node in enumerate(mod.body):
            if isinstance(node,ast.FunctionDef):mod.body[j]=engine.meter.Instrument().visit(node)
        codes[k]=compile(ast.fix_missing_locations(mod),'cutoff'+str(k),'exec')
    seen={r['raw'] for bank in ['fresh','balanced','history']for r in csv.DictReader((B/bank/'streams.csv').open())}
    out=[];freq=Counter();dest.mkdir()
    with (dest/'ledger.csv').open('x',newline='')as handle:
        for i,(family,index,m,rows,qs) in enumerate(panel(draw['seed'])):
            v=engine.wire(rows);key=sha(v)
            need(key not in seen and len(set(qs))==4,'new')
            seen.add(key)
            t=seal25.validate(v,m,reader25.seal(engine.build(v,m)[0],'weighted'),'weighted')
            ref=Ref(rows)
            for j,q in enumerate(qs):
                freq[q]+=1
                for label,k in [('fixed',7),('reuse',7),('joint7',7),('joint5',5),('joint4',4)]:
                    reader26.CODE=codes[k]
                    z=reader26.read_checked(t,rom,q,label[:5])
                    reader26.CODE=codes[7]
                    need(z['credits']==sum(engine.PRICE[u]*w for u,w in z['units'].items())<=24576,'credits')
                    need(z['reason']!='budget' and z['visits'] in ([1],[1,*range(8,16)]) and 1<=len(z['trace'])<=4,'cap')
                    a=ref.check(q,z)
                    if label=='fixed':base=z
                    need(not base['words']or z['words'],'lost')
                    need(z['reason']!='tiny'or a['impossible'],'lattice')
                    short=any(0<x<18 for x in z['orders'])
                    repeat=int(short and len(z['trace'])>1)
                    if repeat:need(z['trace'][1]['box']==base['trace'][0]['box'],'retry')
                    r=dict(stream=i,family=family,query=4*i+j,q=q,raw=key,tree=sha(t),method=label,stage=z['reason'],
                           delivered=int(a['delivered']),impossible=int(a['impossible']),words=words(z),changed=int(words(base)!=words(z)),
                           ppq=a['upper_ppq']or 0,credits=z['credits'],div=z['units']['FloorDiv'],repeats=repeat,
                           less=int(z['credits']<base['credits']),more=int(z['credits']>base['credits']),visits=len(z['visits']),
                           gates=len(z['trace']),corners=a['corners'],intervals=a['boxes'],degrees=z['orders'],trace=sha(canon(z)),
                           **{'op_'+u:w for u,w in z['units'].items()})
                    if not out:
                        writer=csv.DictWriter(handle,fieldnames=list(r))
                        writer.writeheader()
                    writer.writerow(r);out.append(r)
    need(len(out)==5120 and freq==Counter({sg*q:128 for sg in (-1,1)for q in range(4,8)}),'census')
    summary_all=summary(out)
    save(dest/'results.json',dict(all=summary_all,by_family={f:summary([r for r in out if r['family']==f]) for f in FAMILIES},
              by_magnitude={q:summary([r for r in out if abs(r['q'])==q])for q in range(4,8)}))
    print({m:(r['credits'],r['peak'],r['repeats'],r['delivered']) for m,r in summary_all.items()})
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)
        if len(sys.argv)==1:
            run(stage,stage/'check')
            for name in ('ledger.csv','results.json'):need(pin(stage/'check'/name)==pin(B/'ridge'/name),name)
            print('PASS ridge')
        else:run(stage,Path(sys.argv[1]))

