"""Halo and Prism study. Historical comparisons are exact joins. Fresh trials
run the original ten comparators, the new six readers and independent checks.
"""
from pathlib import Path
import sys,os,runpy,hashlib,math,lzma,csv,json
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import store,prism,visit,prices
from store import need
C=runpy.run_path(str(ROOT/'direction/campaign.py'))
V=prices.V
B=runpy.run_path(str(ROOT/'prism_review/verify.py'))
s,b,qa,sha,put,lines,reader=[C[k]for k in ('s','b','qa','sha','put','lines','reader')]
OLD=C['METHODS']
POLICIES={'Key480':'Direct','Axis480':'Axis','Prism':'Auto'}
METHODS=('Lite','Halo','Jump',*POLICIES)
ALL=(*OLD,*METHODS)
def inputs(which):
    if which!='blind':
        yield from C['inputs'](which)
        return
    from binding import seed
    key=seed()
    test=runpy.run_path(str(ROOT/'halo_challenge/generator.py'))
    for name,family,rows in test['generate'](key):
        yield 'blind',name,family,tuple(rows),tuple(store.Q),tuple(test['targets'](name))
def setup(rows,z,buf,base_cost):
    packets={};stats={};boxes={};cache={}
    data,m=store.extend(rows,buf,z)
    slow,m0=store.extend(rows,buf,z,'Direct')
    need(data==slow,'direct bytes')
    m['ungrouped_account']=m0
    lite,u=store.extend(rows,buf,z,'Lite')
    need(lite==prices.lite(data),'Lite')
    packets.update(Lite=lite,Halo=data,Jump=data);stats.update(Lite=u,Halo=m,Jump=m)
    h=V['layout'](rows,z,data,buf)
    boxes.update(Lite=h,Halo=h,Jump=h)
    for label,policy in POLICIES.items():
        d,a=prism.extend(rows,buf,z,policy)
        packets[label]=d;stats[label]=a
        if d not in cache:cache[d]=B['layout'](rows,z,d,buf)
        boxes[label]=cache[d]
    need(packets['Prism']in(packets['Axis480'],packets['Key480']),'choice')
    return packets,stats,{k:base_cost+v['extra_estimate']for k,v in stats.items()},boxes
def assess(q,ref,buf,packets,boxes,cuts):
    votes={}
    for name in METHODS:
        p=packets[name]
        rec=boxes[name][q]
        deep=name in POLICIES
        skip=deep or name=='Jump'
        ev=visit.read(p,buf,q,jump=skip,prism=deep)
        C['clean'](name,ref,ev)
        V['verify_truth'](ref,rec)
        need(prices.verify(ev,rec,q,p,name),'independent decision')
        if rec[1]is None:need(ev['outcome']!='HOLD','scale screen missed a hold')
        sig=(name,ev['outcome'],ev['trace'][-1]['fraction'],len(ev['visits']),ev['attempts'],bool(ev['units']['wide']))
        if sig not in cuts:
            bill=ev['credits']
            need(visit.read(p,buf,q,bill,skip,deep)==ev,'exact limit')
            for cap in (0,bill-1):
                no=visit.read(p,buf,q,cap,skip,deep)
                need(no['outcome']=='HOLD' and not no['words'] and no['denied']and no['credits']<=cap,'budget denial')
            cuts.add(sig)
        votes[name]=ev
    need(votes['Prism']in(votes['Key480'],votes['Axis480']),'policy decision')
    return votes
def old_join(prior,which):
    meta=json.loads((prior/'summary.json').read_text())
    need(meta['key']==which and meta['status']=='PASS'and meta['lock']==C['bound']()and
         meta['draw']==sha((ROOT/'direction/draw.json').read_bytes()),'prior header')
    need(all(sha((prior/f).read_bytes())==h for f,h in meta['digests'].items()),'prior digests')
    def build():
        with (prior/'builds.jsonl').open('rb')as f:
            for line in f:yield sha(line[:-1]),json.loads(line)
    def ledger():
        with (prior/'ledger.csv').open(newline='')as f:
            yield from csv.DictReader(f)
    return build(),ledger(),sha((prior/'summary.json').read_bytes())
def targets(ref):
    # Directed display of the optimal error margin. Arithmetic classification
    # always uses the physical verifier, never this display or a float.
    if ref._zero:return (0,0,1,'zero')
    S=10**124
    def sq(a,b):return (min(a*a,b*b)if a*b>0 else 0,max(a*a,b*b))
    for scale,(dl,dh,L,H)in ref._levels():
        if scale.bit_length()<769:continue
        lo=hi=e=f=0
        for w,x,y in zip(ref.closest,L,H,strict=True):
            z=C['unit'](w)
            a,b=sq(x<<126,y<<126);lo+=a;hi+=b
            a,b=sq((x<<126)-max(z*dl,z*dh),(y<<126)-min(z*dl,z*dh));e+=a;f+=b
        if not lo:continue
        l=math.isqrt(e*S*S//hi)-S//10
        r=math.isqrt(f*S*S//lo)+1-S//10
        need((l<=0 or ref.feasibility=='IMPOSSIBLE')and (r>=0 or ref.feasibility=='POSSIBLE'),'display inconsistency')
        return l,r,S,scale.bit_length()-1
    return 'unknown','','','underflow'
def main(which,out,prior=None):
    os.umask(0o077)
    blind=which=='blind'
    need(blind==(prior is None),'comparison source')
    if blind:
        from binding import seed,bound
        seed();proof=bound();prior_ref=None
    else:
        proof=None
        seals,ledger,prior_ref=old_join(prior,which)
    buf=store.make();core=b.make();oldbuf=C['r'].make()
    wt=qa['verify_rom'](core)
    out.mkdir(mode=0o700)
    counts=defaultdict(lambda:defaultdict(Counter))
    names=set();raws=set();cuts=set();oldcuts=set();nq=0
    archived=ALL if blind else METHODS
    with (out/'ledger.csv').open('x',newline='')as f,(out/'builds.jsonl').open('xb')as g,\
         lzma.open(out/'events.jsonl.xz','xb',preset=2)as events,lzma.open(out/'packets.bin.xz','xb',preset=2)as packets:
        writer=None
        for panel,name,family,rows,queries,designated in inputs(which):
            raw=reader.pack(rows);rawid=sha(raw)
            need((panel,name)not in names and len(queries)==len(set(queries))and set(queries)<=set(store.Q),'identity')
            need(len(set(designated))==len(designated)and set(designated)<=set(queries)and len(raw)==20480,'targets')
            names.add((panel,name));raws.add(rawid)
            base=dict(panel=panel,name=name,family=family,raw=rawid)
            if blind:
                orig,prev,charges,pt,bt,rt,data=C['prepare'](rows,core,oldbuf)
                z=orig['Quartz'];prevseal=None
            else:
                z,cost=b.build(rows,core)
                prevseal,build=next(seals)
                need(all(build[k]==v for k,v in base.items())and build['targets']==list(map(list,designated))
                     and build['trees']['Quartz']==sha(z)and build['build']['Quartz']==json.loads(json.dumps(cost)),'reconstructed old bytes')
                charges=build['charges']
                orig={};prev={}
            current,stats,extra,boxes=setup(rows,z,buf,charges['Quartz'])
            charges={**charges,**extra}
            trees={**(build['trees']if not blind else{k:sha(u)for k,u in orig.items()}),
                   **{k:sha(u)for k,u in current.items()}}
            seal=lines(g,dict(**base,trees=trees,prior=prevseal,build={**prev,**stats},charges=charges,
                              queries=len(queries),targets=designated))
            records={**orig,**current}
            packets.write(raw+b''.join(records[k]for k in archived))
            for i,q in enumerate(queries,1):
                nq+=1;targeted=q in designated
                if blind:
                    ref,votes=C['assess'](rows,q,orig,pt,bt,rt,data,core,oldbuf,wt,oldcuts)
                    ancestor=None
                else:
                    row=next(ledger)
                    ref=s.oracle.reference(rows,q)
                    need(all(row[k]==v for k,v in base.items())and row['seal']==prevseal and
                         (int(row['index']),int(row['a']),int(row['b']),int(row['target']))==(i,*q,int(targeted))
                         and row['feasible']==ref.feasibility and row['nearest']==s.words(ref.closest),'prior join')
                    votes={};ancestor=row['event']
                need(ref.feasibility in('POSSIBLE','IMPOSSIBLE'),'unknown reference')
                votes.update(assess(q,ref,buf,current,boxes, cuts))
                rec=dict(**base,index=i,a=q[0],b=q[1],target=int(targeted),seal=seal,prior=ancestor or '',
                      feasible=ref.feasibility,nearest=s.words(ref.closest))
                l,r,d,bits=targets(ref) if targeted else('','','','')
                rec.update(eta_delta_lower=l,eta_delta_upper=r,den=d,bits=bits)
                body=[];indices={};index={}
                for method in archived:
                    u=votes[method];k=s.dump(u)
                    if k not in index:index[k]=len(body);body.append(u)
                    indices[method]=index[k]
                rec['event']=lines(events,dict(**rec,trees=trees,indices=indices,body=body))
                fields=('vote','actual','cost','visits','rom','tries','action')
                for method in ALL:
                    if method not in votes:
                        for k in fields:rec[method+'_'+k]=row[method+'_'+k]
                    else:
                        ev=votes[method]
                        values=(ev['outcome'],s.words(ev['words']),ev['credits'],len(ev['visits']),
                                 ev['rom_bytes'],ev['attempts'],ev['trace'][-1]['action'])
                        for k,v in zip(fields,values,strict=True):rec[method+'_'+k]=v
                    if method in METHODS:
                        info=boxes[method][q]
                        rec[method+'_bits']=info[1][0][0].bit_length()-134 if info[1]and method!='Lite'else 0
                        rec[method+'_route']=stats[method].get('route','')
                for method in ALL:
                    for pool in (['all','target']if targeted else['all']):
                        stat=counts[pool][method]
                        old=rec['Wedge_vote'];v=rec[method+'_vote'];w=rec[method+'_actual']
                        bill=int(rec[method+'_cost']);vis=int(rec[method+'_visits'])
                        need(v in ('YES','HOLD','IMPOSSIBLE')and bool(w)==(v=='YES'),'word presence')
                        stat.update({v:1,'calls':1,'online':bill,'visits':vis,'attempts':int(rec[method+'_tries']),
                          'gain':int(old!='YES'and v=='YES'),'loss':int(old=='YES'and v!='YES'),
                          'changed':int(old==v=='YES'and w!=rec['Wedge_actual']),
                          'held_possible':int(v=='HOLD'and ref.feasibility=='POSSIBLE'),
                          'not_nearest':int(v=='YES'and w!=rec['nearest'])})
                        stat['peak']=max(stat['peak'],bill);stat['peak_slots']=max(stat['peak_slots'],vis)
                if writer is None:
                    writer=csv.DictWriter(f,fieldnames=list(rec));writer.writeheader()
                writer.writerow(rec)
            print(which,name,nq,stats['Halo']['tails'],stats['Prism']['tails'],stats['Prism']['route'],
                    charges['Halo'],charges['Prism'],flush=True)
    if blind:seed()
    else:need(next(seals,None)is next(ledger,None)is None,'remainder')
    expected={'history':30491,'controls':13600,'fresh':5440,'blind':5440}
    need(nq==expected[which],'campaign size')
    rec=dict(status='PASS',key=which,comparators=prior_ref,methods=ALL,archived=archived,counts=counts,queries=nq,
          streams=len(names),unique_inputs=len(raws),oldcuts=sorted(oldcuts),controls=sorted(cuts),lock=proof,
          rom=sha(buf),core=sha(core),draw=sha((HERE/'draw.json').read_bytes())if blind else None,
          digests={p.name:sha(p.read_bytes())for p in out.iterdir()})
    put(out/'summary.json',rec)
    print('PASS',which,nq,len(names),len(cuts),flush=True)
if __name__=='__main__':
    need(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,'use -IBS')
    main(sys.argv[1],*map(Path,sys.argv[2:]))
