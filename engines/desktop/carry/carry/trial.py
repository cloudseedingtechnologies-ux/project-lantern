"""Fixed-cost Carry against previous methods. Every extra test is outside
the original Prism challenge. Refuse to pool development and new trials.
"""
from pathlib import Path
from collections import Counter,defaultdict
import sys,runpy,lzma,os,csv,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import centers672 as c,reader_v1 as read,bill
import panel as p
import guard,witness
from panel import need,b,qa,sha,put,reader,lines
ALL=(*p.ALL,'RayGuard','Carry')
BASES=('Quartz','Plus','Band','Ridge','Wedge','Halo','Jump','Prism')
def inputs(which):
    if which=='witness':
        for name,rows,x in witness.examples():
            yield which,name,name.rstrip('AB'),rows,tuple(c.Q),tuple(q for q in c.Q
                  if abs(q[0])==x and (name!='split'or q[1]==0))
    elif which=='quest':
        import commit_reader
        key=commit_reader.seed()
        gen=runpy.run_path(str(ROOT/'carry_challenge/generator.py'))
        for name,family,rows in gen['generate'](key):
            yield which,name,family,tuple(rows),tuple(c.Q),tuple(gen['targets'](name))
    else:yield from p.inputs(which)
def prep(rows,z,rom):
    packet,stats=c.extend(rows,rom,z)
    slow,extra=c.extend(rows,rom,z,False)
    need(packet==slow,'projection sharing changed a bit')
    stats['plain_estimate']=extra['extra_estimate']
    data=bill.R['layout'](rows,z,packet,rom)
    need(sum(a[1] is not None for a in data.values())==stats['tails'],'shape')
    return packet,stats,data
def review(pk,rom,q,ref,boxes,cuts):
    v=read.read(pk,rom,q)
    p.C['clean']('Carry',ref,v)
    bill.R['verify_truth'](ref,boxes[q])
    need(bill.verify(boxes[q],q,pk,v),'bill')
    if boxes[q][1]is None:need(v['outcome']!='HOLD','unscreened')
    sig=(v['outcome'],v['trace'][0]['fraction'],len(v['visits']),bool(v['units']['wide']))
    if sig not in cuts:
        cuts.add(sig)
        cost=v['credits']
        need(read.read(pk,rom,q,cost)==v,'budget replay')
        for cap in (0,cost//2,cost-1):
            w=read.read(pk,rom,q,cap)
            need(w['denied']and w['outcome']=='HOLD'and not w['words']and w['credits']<=cap,'partial result')
    return v
def load_old(src,which):
    ref=json.loads((src/'summary.json').read_bytes())
    need(ref['status']=='PASS'and ref['key']==which and list(p.ALL)==ref['methods'],'prior receipt')
    need(all(sha((src/k).read_bytes())==v for k,v in ref['digests'].items()),'prior bytes')
    def rows():
        with (src/'ledger.csv').open(newline='')as f:yield from csv.DictReader(f)
    def builds():
        with (src/'builds.jsonl').open('rb')as f:
            for line in f:yield json.loads(line),sha(line[:-1])
    return rows(),builds(),ref
def signed(words):
    return tuple(p.C['unit'](int(x,16))for x in words.split())
def main(which,out,prior=None):
    os.umask(0o077)
    new=which in ('witness','quest')
    need(new==(prior is None),'source mode')
    if not new:history,origbuild,source=load_old(prior,which)
    lock=draw=None
    if which=='quest':
        import commit_reader
        commit_reader.seed()
        lock=commit_reader.bound()
        draw=sha((HERE/'draw.json').read_bytes())
    rom=c.make();oldbuf=p.C['r'].make();buf=p.store.make()
    core=b.make();wt=qa['verify_rom'](core)
    archived=ALL if new else('Carry',)
    labels=ALL if new else(*BASES,'Carry')
    cuts=set();prev_cuts=set();guardcuts=set();ancestor=set();queries=0;keys=set();raws=set()
    report=defaultdict(lambda:defaultdict(Counter))
    out.mkdir(mode=0o700)
    with (out/'ledger.csv').open('x',newline='')as f,(out/'builds.jsonl').open('xb')as g,\
      lzma.open(out/'events.jsonl.xz','xb',preset=2)as event,lzma.open(out/'packets.bin.xz','xb',preset=2)as stream:
        writer=None
        for panel,name,family,rows,qs,targets in inputs(which):
            need((panel,name)not in keys and len(set(qs))==len(qs)and set(qs)<=set(c.Q),'identity')
            need(set(targets)<=set(qs)and len(set(targets))==len(targets),'targets')
            keys.add((panel,name))
            raw=reader.pack(rows);need(len(raw)==20480,'raw')
            rawid=sha(raw);raws.add(rawid)
            base=dict(panel=panel,name=name,family=family,raw=rawid)
            if new:
                original,build,charges,pt,bt,rt,data=p.C['prepare'](rows,core,oldbuf)
                z=original['Quartz']
                current,stats,extra,boxes=p.setup(rows,z,buf,charges['Quartz'])
                gp,gm=guard.add(rows,current['Prism'],stats['Prism']['tails'])
                gg,d=witness.RG['layout'](rows,z,gp,buf)
                need(gg==boxes['Prism']and d==gm['direction'],'guard direction')
                wires={**original,**current,'RayGuard':gp}
                trees={k:sha(w)for k,w in wires.items()}
                build={**build,**stats,'RayGuard':gm}
                charges={**charges,**extra,'RayGuard':extra['Prism']+gm['extra_estimate']}
                prev=''
            else:
                old,prev=next(origbuild)
                z,meta=b.build(rows,core)
                need(all(old[k]==v for k,v in base.items())and old['targets']==list(map(list,targets))and
                     old['trees']['Quartz']==sha(z) and old['charges']['Quartz']==meta['credits'],'input join')
                build={};wires={};charges=old['charges'].copy();trees=old['trees'].copy()
            pk,info,verified=prep(rows,z,rom)
            wires['Carry']=pk;build['Carry']=info;charges['Carry']=charges['Quartz']+info['extra_estimate']
            trees['Carry']=sha(pk)
            seal=lines(g,dict(**base,trees=trees,prior=prev,charges=charges,build=build,queries=len(qs),targets=targets))
            stream.write(raw+b''.join(wires[k]for k in archived))
            for index,q in enumerate(qs,1):
                queries+=1
                marked=q in targets
                if new:
                    ref,votes=p.C['assess'](rows,q,original,pt,bt,rt,data,core,oldbuf,wt,ancestor)
                    votes.update(p.assess(q,ref,buf,current,boxes,prev_cuts))
                    votes['RayGuard']=witness.verify_guard(ref,gp,buf,q,gg,d,votes['Prism'],guardcuts)
                    previous=''
                else:
                    r=next(history)
                    ref=p.s.oracle.reference(rows,q)
                    need(all(r[k]==v for k,v in base.items())and prev==r['seal']and
                         (int(r['index']),int(r['a']),int(r['b']),int(r['target']))==(index,*q,int(marked))
                         and r['feasible']==ref.feasibility and r['nearest']==p.s.words(ref.closest),'prior identity')
                    votes={};previous=r['event']
                need(ref.feasibility in('POSSIBLE','IMPOSSIBLE'),'physical reference')
                votes['Carry']=review(pk,rom,q,ref,verified,cuts)
                rec=dict(**base,index=index,a=q[0],b=q[1],target=int(marked),prior=previous,seal=seal,
                      feasible=ref.feasibility,nearest=p.s.words(ref.closest))
                if new and marked:lo,hi,den,bits=p.targets(ref)
                elif not new and marked:lo,hi,den,bits=(r[k]for k in('eta_delta_lower','eta_delta_upper','den','bits'))
                else:lo=hi=den=bits=''
                rec.update(eta_delta_lower=lo,eta_delta_upper=hi,den=den,bits=bits)
                body=[];lookup={};ix={}
                for label in archived:
                    u=votes[label];token=p.s.dump(u)
                    if token not in lookup:lookup[token]=len(body);body.append(u)
                    ix[label]=lookup[token]
                rec['event']=lines(event,dict(**rec,trees=trees,indices=ix,body=body))
                fields=('vote','actual','cost','visits','rom','tries','action')
                for k in labels:
                    if k in votes:
                        u=votes[k];vals=(u['outcome'],p.s.words(u['words']),u['credits'],len(u['visits']),u['rom_bytes'],
                                          u['attempts'],u['trace'][-1]['action'])
                    else:vals=tuple(r[k+'_'+f]for f in fields)
                    for key,val in zip(fields,vals,strict=True):rec[k+'_'+key]=val
                rec['Carry_bits']=votes['Carry']['trace'][0]['fraction']
                rec['Carry_route']=info['route']
                need(rec['Carry_bits']<92 or rec['Quartz_vote']=='HOLD'or rec['Quartz_vote']==rec['Carry_vote'],'sufficient no loss')
                for k in labels:
                    vote=rec[k+'_vote'];wx=rec[k+'_actual'];bill0=int(rec[k+'_cost'])
                    visits=int(rec[k+'_visits']);before=rec['Prism_vote'];bx=rec['Prism_actual']
                    for group in (('all','target')if marked else('all',)):
                        a=report[group][k]
                        a.update({vote:1,'calls':1,'online':bill0,'visits':visits,'attempts':int(rec[k+'_tries']),
                           'gain':int(vote=='YES'and before!='YES'),'loss':int(vote!='YES'and before=='YES'),
                           'changed':int(vote==before=='YES'and bx!=wx),
                           'changed_value':int(vote==before=='YES'and signed(bx)!=signed(wx)),
                           'held_possible':int(vote=='HOLD'and ref.feasibility=='POSSIBLE'),
                           'not_nearest_value':int(vote=='YES'and signed(wx)!=signed(rec['nearest'])),
                           'not_nearest_word':int(vote=='YES'and wx!=rec['nearest'])})
                        a['peak']=max(a['peak'],bill0);a['peak_slots']=max(a['peak_slots'],visits)
                if writer is None:
                    writer=csv.DictWriter(f,fieldnames=tuple(rec));writer.writeheader()
                writer.writerow(rec)
            print(which,name,queries,info['tails'],info['bits'],info['route'],info['reused'],
                  report['all']['Carry']['HOLD'],flush=True)
    if new:
        if which=='quest':
            commit_reader.seed()
            need(len(keys)==commit_reader.STREAMS,'challenge')
        else:need(len(keys)==6,'controls')
        need(queries==544*len(keys),'full alphabet')
    else:
        need(next(history,None)is None and next(origbuild,None)is None and queries==source['queries'],'unpaired')
    result=dict(status='PASS',key=which,lock=lock,draw=draw,streams=len(keys),unique_inputs=len(raws),
               prior=None if new else sha((prior/'summary.json').read_bytes()),queries=queries,counts=report,
               methods=labels,archived=archived,controls=sorted(cuts),previous=sorted(prev_cuts),old=sorted(ancestor),
               guard=sorted(guardcuts),rom=sha(rom),digests={p.name:sha(p.read_bytes())for p in out.iterdir()})
    put(out/'summary.json',result)
    print('PASS',which,queries,dict(report['all']['Carry']),flush=True)
if __name__=='__main__':
    need(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,'-IBS')
    main(sys.argv[1],*map(Path,sys.argv[2:]))
