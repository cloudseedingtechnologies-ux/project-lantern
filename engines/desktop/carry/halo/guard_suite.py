"""Secondary frozen direction guard, independently replayed against Prism."""
from pathlib import Path
import sys,runpy,lzma,csv,json,os
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import witness,guard
from witness import need,sha,h,store,visit,prism,prices,RG
def main(which,prior,out):
    info=json.loads((prior/'summary.json').read_bytes())
    need(info['key']==which and info['status']=='PASS','source')
    need(all(sha((prior/k).read_bytes())==v for k,v in info['digests'].items()),'source binding')
    buf=store.make();n=0
    counts=Counter();cuts=set();out.mkdir(mode=0o700)
    with (prior/'ledger.csv').open()as rows_f,(prior/'builds.jsonl').open('rb')as zf,\
       (out/'builds.jsonl').open('xb')as m,(out/'ledger.csv').open('x',newline='')as l,\
       lzma.open(out/'events.jsonl.xz','xb',preset=2)as f,lzma.open(out/'packets.bin.xz','xb',preset=2)as data:
        ledger=csv.DictReader(rows_f);writer=None
        for panel,name,family,rows,queries,targets in h.inputs(which):
            old=next(zf);oldhash=sha(old[:-1]);build=json.loads(old)
            raw=h.reader.pack(rows)
            z,base=h.b.build(rows,h.b.make());pkt,pm=prism.extend(rows,buf,z)
            need((name,panel,sha(raw),sha(z),sha(pkt))==(build['name'],build['panel'],build['raw'],
                 build['trees']['Quartz'],build['trees']['Prism']),'packet identity')
            need(pm==build['build']['Prism']and
                 pm['extra_estimate']+base['credits']==build['charges']['Prism'],'seal cost')
            gp,meta=guard.add(rows,pkt,pm['tails']);boxes,d=RG['layout'](rows,z,gp,buf)
            need(d==meta['direction'],'primitive')
            data.write(gp)
            counts['with_direction']+=int(bool(d));counts['streams']+=1
            newseal=h.lines(m,dict(name=name,panel=panel,family=family,raw=sha(raw),prior=oldhash,build=meta,
                            estimate=build['charges']['Prism']+meta['extra_estimate'],tree=sha(gp),queries=len(queries)))
            for i,q in enumerate(queries,1):
                n+=1;r=next(ledger)
                need((name,oldhash,i,*q)==(r['name'],r['seal'],int(r['index']),int(r['a']),int(r['b'])),'query')
                ref=h.s.oracle.reference(rows,q);V=visit.read(pkt,buf,q,jump=True,prism=True)
                prices.verify(V,boxes[q],q,pkt,'Prism')
                need((ref.feasibility,V['outcome'],h.s.words(V['words']),V['credits'])==
                     (r['feasible'],r['Prism_vote'],r['Prism_actual'],int(r['Prism_cost'])),'prior verdict')
                v=witness.verify_guard(ref,gp,buf,q,boxes,d,V,cuts)
                need(V['outcome']=='HOLD'or v==V,'older change')
                key=v['outcome'];new=key!=V['outcome']
                counts.update({key:1,'calls':1,'rescued_exclusions':int(new),'online':v['credits'],
                       'extra_cost':v['credits']-V['credits'],'line_calls':int(v['trace'][-1]['action']=='line')})
                counts['peak']=max(counts['peak'],v['credits'])
                item=dict(panel=panel,name=name,family=family,raw=r['raw'],index=i,a=q[0],b=q[1],prior=r['event'],
                          seal=newseal,feasible=r['feasible'],verdict=key,actual=h.s.words(v['words']),cost=v['credits'])
                item['event']=h.lines(f,dict(**item,body=v))
                if not writer:writer=csv.DictWriter(l,fieldnames=tuple(item));writer.writeheader()
                writer.writerow(item)
        need(next(ledger,None)is None and next(zf,None)is None and n==info['queries'],'inventory')
    h.put(out/'summary.json',dict(status='PASS',key=which,queries=n,counts=counts,controls=sorted(cuts),
           prior=sha((prior/'summary.json').read_bytes()),digests={p.name:sha(p.read_bytes())for p in out.iterdir()}))
    print('PASS',which,dict(counts),flush=True)
if __name__=='__main__':
    need(__debug__ and sys.flags.isolated and sys.flags.no_site,'-IBS')
    main(sys.argv[1],*map(Path,sys.argv[2:]))
