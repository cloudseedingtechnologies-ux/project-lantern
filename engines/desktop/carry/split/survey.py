"""Check every historical Carry request after revision. The new comparison is retrospective."""
from pathlib import Path
from collections import Counter
import sys,json,csv,lzma,runpy
HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE.parent/'carry/trial.py'))
sys.path.insert(0,str(HERE))
import prepare522 as s, visit522 as v,pricing
p,b,need,sha,lines,put=(T[x]for x in 'p b need sha lines put'.split())
def main(prior,out):
    source=json.loads((prior/'summary.json').read_bytes())
    need(source['status']=='PASS' and 'Carry'in source['methods']and
         all(sha((prior/k).read_bytes())==v for k,v in source['digests'].items()),'source')
    key=source['key'];rom=s.make()
    out.mkdir(mode=0o700)
    cuts=set();counts=Counter();n=0
    with (prior/'ledger.csv').open()as f,(prior/'builds.jsonl').open('rb')as g,\
         (out/'ledger.csv').open('x',newline='')as l,(out/'builds.jsonl').open('xb')as t,\
         lzma.open(out/'packets.bin.xz','xb',preset=2)as a,lzma.open(out/'events.jsonl.xz','xb',preset=2)as e:
        reader=csv.DictReader(f);writer=None
        for panel,name,family,rows,qs,targets in T['inputs'](key):
            src=next(g)
            old=json.loads(src)
            raw=p.reader.pack(rows)
            z,meta=b.build(rows,b.make())
            need(old['raw']==sha(raw) and old['name']==name and old['panel']==panel and
                 old['trees']['Quartz']==sha(z) and old['charges']['Quartz']==meta['credits'],'base')
            packet,info=s.extend(rows,rom,z)
            uncached,alt=s.extend(rows,rom,z,False)
            info['plain_estimate']=alt['extra_estimate']
            need(uncached==packet and info['plain_estimate']==old['build']['Carry']['plain_estimate'],'no sharing')
            if info['bits']==522:
                need(old['build']['Carry']['bits']==496,'share')
                need(info['extra_estimate']==old['build']['Carry']['extra_estimate'],'setup')
            else:need(sha(packet)==old['trees']['Carry']and info==old['build']['Carry'],'other formats')
            boxes=pricing.V['layout'](rows,z,packet,rom)
            a.write(raw+packet)
            trees=dict(**old['trees'],Split=sha(packet))
            seal=lines(t,dict(panel=panel,name=name,family=family,raw=old['raw'],trees=trees,prior=sha(src[:-1]),
                      charges=dict(**old['charges'],Split=meta['credits']+info['extra_estimate']),build=dict(Split=info),
                      queries=len(qs),targets=targets))
            for ix,q in enumerate(qs,1):
                r=next(reader);n+=1
                need(r['name']==name and r['raw']==old['raw']and r['seal']==sha(src[:-1])and
                    (int(r['index']),int(r['a']),int(r['b']),int(r['target']))==(ix,*q,int(q in targets)),'request')
                ref=p.s.oracle.reference(rows,q)
                need(r['feasible']==ref.feasibility and r['nearest']==p.s.words(ref.closest),'reference')
                vote=v.read(packet,rom,q)
                p.C['clean']('Split',ref,vote)
                pricing.V['verify_truth'](ref,boxes[q])
                need(pricing.check(T['bill'],vote,q,packet,boxes[q]),'meter')
                tr=vote['trace'][0];now=vote['outcome'];oldvote=r['Carry_vote'];words=p.s.words(vote['words'])
                need(oldvote=='HOLD'or oldvote==now,'prior decisive result lost')
                if tr['fraction']!=522:
                    need(oldvote==now and words==r['Carry_actual']and vote['credits']==int(r['Carry_cost'])+int(tr['action']=='carry'),'legacy')
                sig=now,tr['fraction'],bool(vote['units']['wide']),len(vote['visits'])
                if sig not in cuts:
                    cuts.add(sig);cost=vote['credits']
                    need(v.read(packet,rom,q,cost)==vote,'cap')
                    for cap in (0,cost//2,cost-1):
                        o=v.read(packet,rom,q,cap)
                        need(o['denied']and not o['words']and o['outcome']=='HOLD'and o['credits']<=cap,'denial')
                rec={k:r[k]for k in ('panel','name','family','raw','index','a','b','target','feasible','nearest')}
                rec.update(prior=r['event'],seal=seal)
                rec['event']=lines(e,dict(**rec,trees=trees,indices={'Split':0},body=[vote]))
                rec.update(Split_vote=now,Split_actual=words,Split_cost=vote['credits'],Split_visits=len(vote['visits']),
                        Split_rom=vote['rom_bytes'],Split_tries=vote['attempts'],Split_action=tr['action'],Split_bits=tr['fraction'],
                        Carry_vote=oldvote,Carry_actual=r['Carry_actual'],Carry_cost=r['Carry_cost'])
                if not writer:
                    writer=csv.DictWriter(l,fieldnames=list(rec));writer.writeheader()
                writer.writerow(rec)
                counts.update({now:1,'revised':int(tr['fraction']==522),'online':vote['credits'],
                    'visits':len(vote['visits']),'gain':int(now=='YES'and oldvote!='YES'),
                    'lost':int(oldvote=='YES'and now!='YES'),'added_exclusion':int(now=='IMPOSSIBLE'and oldvote=='HOLD'),
                    'changed':int(oldvote==now=='YES'and r['Carry_actual']!=words),
                    'changed_value':int(oldvote==now=='YES'and T['signed'](r['Carry_actual'])!=T['signed'](words)),
                    'nonnearest':int(now=='YES'and T['signed'](r['nearest'])!=T['signed'](words))})
                counts['peak']=max(counts['peak'],vote['credits'])
            print(key,name,n,info['bits'],flush=True)
        need(n==source['queries']and next(reader,None)is None and next(g,None)is None,'inventory')
    put(out/'summary.json',dict(status='PASS',key=key,methods=['Split'],archived=['Split'],streams=source['streams'],
        queries=n,prior=sha((prior/'summary.json').read_bytes()),counts=counts,controls=sorted(cuts),
        digests={p.name:sha(p.read_bytes())for p in out.iterdir()}))
    print('PASS',key,n,dict(counts))
if __name__=='__main__':
    need(__debug__ and sys.flags.isolated and sys.flags.no_site,'-IBS')
    main(*map(Path,sys.argv[1:]))
