"""Independent dense re-evaluation of the reserved challenge. No search modules."""
from pathlib import Path
import sys, gzip, os, csv, io
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'independent'))
from oracle import *
def linefile(p):
    return list(map(parse,p.read_bytes().splitlines()))
def unique_rows(data):
    index={typed(d['key']):d for d in data}
    need(len(index)==len(data),'duplicate')
    return index
def corpus():
    specs=parse((ROOT/'confirm/streams.json').read_bytes())
    need(len({v['row_seed'] for v in specs})==len(specs)==32,'recipes')
    for item in specs:
        name=item['kind'];seed=item['row_seed'];n=item['n']
        family={'signed':'signed','coherent':'coherent'}.get(name,'paired')
        rows=rows_for(seed,family,transfer=name in ('tiers','dominant'))[:n]
        block=densify(rows,'two_cell' if name=='dominant' else 'initial')
        if name=='tiers':
            for i,m in enumerate((64,64,8,8)):
                block[i]=(*block[i][:-1],m)
        if name=='imbalanced':block[0]=(*block[0][:-1],2)
        data=list(draws(item['offset'],n))
        for tag in ('original','permuted'):
            if tag=='permuted':
                reordered=list(range(n));Random(item['shuffle']).shuffle(reordered)
                block=[block[j] for j in reordered]
            yield name,(tag,seed,n),block,data
def bound(records):
    new=[e['upper_ppq'] for e in records if e['action']=='replaced']
    med=sorted(new)
    return dict(n=len(records),original=dict(Counter(e['truth'] for e in records)),
        action=dict(Counter(e['action'] for e in records)),
        classifications=dict(Counter(e['classification'] for e in records)),
        delivered_status=dict(Counter(e['status'] for e in records)),
        bad_claims=sum(e['bad_claim'] for e in records),wrong_changes=sum(e['wrong_change'] for e in records),
        above_half_percent=sum(t*200>10**15 for t in new),
        max_changed_upper_ppq=max(new,default=None),
        median_changed_upper_half_ppq=med[len(med)//2]+med[(len(med)-1)//2] if new else None,
        no_terms=sum(not e['terms'] for e in records),
        peak=max((e['terms'] for e in records),default=None),
        final=sum(e['terms'] for e in records),attempted=sum(e['attempted'] for e in records),
        variants=dict(Counter(e['arm'] for e in records)))
def validate(arch,base,target):
    v=base/'decisions.jsonl';s=base/'states.jsonl';z=base/'witness.jsonl.gz'
    lock=parse((base/'decision_lock.json').read_bytes())
    traces=gzip.decompress(z.read_bytes())
    need(dict(decisions=sha(v.read_bytes()),witness_uncompressed=sha(traces),states=sha(s.read_bytes()),records=4608)==lock,'decision lock')
    cand=unique_rows(linefile(v))
    proofs={u[0]:u[1:] for u in map(parse,traces.splitlines())}
    need(len(proofs)==len(traces.splitlines()) and len(cand)==4608,'coverage')
    states={tuple(k['key']):k for k in linefile(s)}
    need(len(states)==len(linefile(s))==64,'summaries')
    poly=poly_grid(files_from(arch)['v22/poly.json'])
    results=[];matches={};identical=0;boxes=0
    for fam,head,block,qs in corpus():
        caps=states[head];arm=caps['arm']
        need(arm==('angular' if caps['matrix_count']==1 else 'precision200'),'dispatch')
        need(caps['multiplicity']==sum(t[-1] for t in block) and caps['physical_rows']==len(block),'mass')
        for query in qs:
            key=(*head,*query[:3]);r=cand[key]
            need(r['seal']==caps['seal'],'mixed seal')
            rows,orig=problem(block,query,poly)
            need(orig==r['old_hex'],'original changed')
            box=summed(rows);a=judge(box,orig)
            need(a['status'] in ('PASS','FAIL'),'unresolved reference')
            h=r['hex'];tag=r['original'];truth=a['status']
            action='HOLD' if h is None else 'kept' if h==orig else 'replaced'
            b=judge(box,h) if h is not None else dict(status='NONE',lower_ppq=None,upper_ppq=None)
            need((r['method']=='HOLD')==(h is None),'refusal identity')
            wrong=(action=='kept' and (truth!='PASS' or tag!='PASS')) or (action=='replaced' and (truth!='FAIL' or tag!='MISS'))
            bad=tag!='HOLD' and tag!=('PASS' if truth=='PASS' else 'MISS')
            report=dict(key=key,family=fam,action=action,arm=arm,truth=truth,classification=tag,bad_claim=bad,wrong_change=wrong,
                        original_ppq=[a['lower_ppq'],a['upper_ppq']],terms=r['terms'],attempted=r['attempted'],**b)
            results.append(report)
            proof=proofs.pop(r['id'],None)
            need((proof is not None)==(arm=='angular' or r['rungs']>0),'proof missing')
            same=(r['seal'],orig,h,r['method'],tag,r['terms'],r['attempted'],proof,box)
            if head[0]=='original':matches[key[1:]]=same
            else:
                first=matches.pop(key[1:])
                identical+=int(first==same)
                boxes+=int(first[-1]==box)
    need(len(results)==4608 and not matches and not proofs,'unfinished evidence')
    main=[r for r in results if r['key'][0]=='original']
    by={k:bound([r for r in main if r['family']==k]) for k in sorted({v['family'] for v in main})}
    overall=bound(main)
    summary=dict(lock=lock,paired_identity=identical,paired_targets=boxes,unit='relative error scaled by 1e15. Divide the median numerator by 2e15.',
        all_orders=bound(results),distinct=overall,by_kind=by,seeds=sha((ROOT/'confirm/streams.json').read_bytes()),
        verdict='review' if identical!=2304 or any(overall[t] for t in ('wrong_changes','bad_claims','above_half_percent'))
            or overall['delivered_status']!={'PASS':2304} else 'verified within panel')
    target.mkdir(mode=0o700)
    store(target/'scores.json',(json.dumps(summary,indent=2,sort_keys=True)+'\n').encode())
    store(target/'rows.jsonl',b''.join(map(record,results)))
    rows=io.StringIO()
    fields=['kind','seed','rows','draw','T','gain','arm','truth','classification','action','status','old_lo_ppq','old_hi_ppq','final_lo_ppq','final_hi_ppq','final_terms','attempted_terms']
    writer=csv.writer(rows,lineterminator='\n');writer.writerow(fields)
    for v in main:
        writer.writerow([v['family'],*v['key'][1:],v['arm'],v['truth'],v['classification'],v['action'],v['status'],*v['original_ppq'],v['lower_ppq'],v['upper_ppq'],v['terms'],v['attempted']])
    store(target/'cases.csv',rows.getvalue().encode())
    print(summary['verdict'],overall,identical)
if __name__=='__main__':
    os.umask(0o077);validate(*map(Path,sys.argv[1:4]))
