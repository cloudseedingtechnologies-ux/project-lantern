"""Independent-seed test of delayed full-degree refinement and retrospective checks."""
import sys,os,csv,json,tempfile
from collections import Counter
from pathlib import Path
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from ridge import pin,need,read,save,canon,sha,words,boot,unpack,Ref,panel,summary,FAMILIES
import panels,checkpanel
def run(tmp,out,retro):
    for k,h in read(B/'order_lock.json').items():need(pin(B/k)==h,k)
    draw=read(B/'order_seed.json')
    need(draw['freeze']==pin(B/'order_lock.json'),'freeze')
    boot(unpack(tmp/'inputs'))
    import engine,reader25,reader26,seal25,late26
    rom=engine.meter.table()
    seen={r['raw'] for bank in ['fresh','balanced','history']for r in csv.DictReader((B/bank/'streams.csv').open())}
    seen.update(r['raw']for r in csv.DictReader((B/'ridge/ledger.csv').open()))
    out.mkdir()
    studies=[('order',panel,draw)]
    if retro:studies.extend([('fresh',panels.panel,read(B/'draw.json')),('balanced',checkpanel.panel,read(B/'balance_seed.json')),('ridge',panel,read(B/'ridge_seed.json'))])
    for name,gen,seed in studies:
        rowsout=[];freq=Counter();count=0
        if name!='order':
            old={int(r['query_number' if name!='ridge'else 'query']):r for r in csv.DictReader((B/name/'ledger.csv').open()) if r['method']==('joint7'if name=='ridge'else 'joint')}
        with (out/(name+'.csv')).open('x',newline='') as a:
            for i,(family,index,m,rows,queries) in enumerate(gen(seed['seed'])):
                v=engine.wire(rows);key=sha(v)
                if name=='order':need(key not in seen and len(set(queries))==4,'distinct')
                seen.add(key)
                t=seal25.validate(v,m,reader25.seal(engine.build(v,m)[0],'weighted'),'weighted')
                ref=Ref(rows)
                for q in queries:
                    freq[q]+=1
                    for label in ('fixed','reuse','joint','late'):
                        z=late26.read(t,rom,q) if label=='late'else reader26.read_checked(t,rom,q,label)
                        need(z['credits']==sum(engine.PRICE[u]*w for u,w in z['units'].items())<=24576,'tariff')
                        need(z['reason']!='budget' and z['visits'] in ([1],[1,*range(8,16)]) and 1<=len(z['trace'])<=4,'cap')
                        verdict=ref.check(q,z)
                        if label=='fixed':base=z
                        if label=='joint':
                            joint=z
                            if name!='order':
                                r=old[count];need((key,sha(t),q,z['credits'],words(z))==(r['raw'],r['tree'],int(r['q']),int(r['credits']),r['words']),'prior')
                        if label=='late':need(not joint['words']or z['words'],'joint loss')
                        need(not base['words'] or z['words'],'fixed loss')
                        need(z['reason']!='tiny' or verdict['impossible'],'exclusion')
                        short=any(0<d<18 for d in z['orders'])
                        rep=int(short and len(z['trace'])>=(4 if label=='late'else 2))
                        if rep:need(z['trace'][-1 if label=='late'else 1]['box']==base['trace'][0]['box'],'repeat')
                        row=dict(stream=i,family=family,query=count,q=q,raw=key,tree=sha(t),method=label,stage=z['reason'],
                           delivered=int(verdict['delivered']),impossible=int(verdict['impossible']),words=words(z),changed=int(words(base)!=words(z)),
                           ppq=verdict['upper_ppq']or 0,credits=z['credits'],div=z['units']['FloorDiv'],repeats=rep,
                           less=int(z['credits']<base['credits']),more=int(z['credits']>base['credits']),visits=len(z['visits']),
                           gates=len(z['trace']),corners=verdict['corners'],intervals=verdict['boxes'],degrees=z['orders'],trace=sha(canon(z)),
                           **{'op_'+u:w for u,w in z['units'].items()})
                        if not rowsout:
                            w=csv.DictWriter(a,fieldnames=list(row));w.writeheader()
                        w.writerow(row);rowsout.append(row)
                    count+=1
        if name=='order':need(freq==Counter({sg*q:128 for sg in (-1,1)for q in range(4,8)}),'queries')
        else:need(len(old)==count,'census')
        overall=summary(rowsout)
        save(out/(name+'.json'),dict(all=overall,by_family={f:summary([r for r in rowsout if r['family']==f]) for f in sorted(set(r['family']for r in rowsout))},
            stages={m:Counter(r['stage'] for r in rowsout if r['method']==m)for m in overall}))
        print(name,{m:(r['credits'],r['peak'],r['repeats'],r['delivered'],r['visits']) for m,r in overall.items()},flush=True)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        if len(sys.argv)>1 and sys.argv[1]=='--record':run(tmp,B/'order',True)
        else:
            out=tmp/'test';run(tmp,out,'--all'in sys.argv)
            for f in out.iterdir():need(pin(f)==pin(B/'order'/f.name),f.name)
            print('PASS order')

