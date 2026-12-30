"""Raw Walsh oracle for the imbalanced sub-cohorts. No search module is imported."""
import os,sys,math,statistics,gzip
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'confirm'),str(ROOT/'independent')]
from check import *
def panels(group):
    if group=='imbalance':
        yield from (x for x in corpus() if x[0]=='imbalanced')
    elif group=='external':
        specs=parse((ROOT/'weighted/challenge.json').read_bytes())
        need(len({v['seed'] for v in specs})==len(specs),'independent seeds')
        for rec in specs:
            name=rec['kind'];seed=rec['seed'];n=rec['rows']
            basis=rows_for(seed,'paired',transfer=rec['transfer'])[:n]
            block=densify(basis,'initial')
            for i,v in enumerate(block):
                block[i]=(*v[:-1],rec['masses'][i])
            data=list(draws(rec['query'],n))
            for order in ('original','permuted'):
                if order=='permuted':Random(rec['permutation']).shuffle(block)
                yield name,(order,seed,n),block,data
    else:raise ValueError(group)
def arm(base,expected):
    vals=(base/'decisions.jsonl').read_bytes()
    st=(base/'states.jsonl').read_bytes()
    tr=gzip.decompress((base/'witness.jsonl.gz').read_bytes())
    receipt=parse((base/'decision_lock.json').read_bytes())
    need(dict(decisions=sha(vals),witness_uncompressed=sha(tr),states=sha(st),records=expected)==receipt,'lock')
    pairs={tuple(x['key']):x for x in map(parse,st.splitlines())}
    records=unique_rows(list(map(parse,vals.splitlines())))
    proofs={x[0]:x[1:] for x in map(parse,tr.splitlines())}
    need(len(pairs)*72==expected==len(records)==len(proofs)==len(tr.splitlines()),'unique bindings')
    return pairs,records,proofs,receipt
def run(drive,group,out,paths):
    out.mkdir(mode=0o700)
    pg=poly_grid(files_from(drive)['v22/poly.json'])
    size=576 if group=='imbalance' else 2*72*len(parse((ROOT/'weighted/challenge.json').read_bytes()))
    arms={p.name:arm(p,size) for p in paths}
    need(len(arms)==len(paths),'ambiguous variants')
    old=unique_rows(linefile(ROOT/'confirm/new/decisions.jsonl')) if group=='imbalance' else {}
    datasets={name:[] for name in arms}
    identical=Counter();repeats={};seen=set()
    for name,head,block,qs in panels(group):
        for query in qs:
            key=(*head,*query[:3])
            need(key not in seen,'duplicate question')
            seen.add(key)
            data,original=problem(block,query,pg)
            box=summed(data);orig=judge(box,original)
            need(orig['status'] in ('PASS','FAIL'),'old status')
            for label,(states,cases,traces,receipt) in arms.items():
                state=states[head]
                r=cases[key];z=r['hex']
                ids,hist=traces.pop(r['id'])
                need(r['seal']==state['seal'] and original==r['old_hex'],'alignment')
                need(state['multiplicity']==sum(u[-1] for u in block),'wrong mass')
                need(len(ids)==r['terms'] and r['attempted']==sum(j for j,_ in hist)
                    and r['rungs']==len(hist) and len(ids)==len(set(ids)),'cost check')
                a=orig['status'];tag=r['original']
                check=judge(box,z) if z is not None else dict(status='NONE',lower_ppq=None,upper_ppq=None)
                action='HOLD' if z is None else 'kept' if z==original else 'replaced'
                need((r['method']=='HOLD')==(z is None),'refusal')
                bad=tag!='HOLD' and tag!=('MISS' if a=='FAIL' else 'PASS')
                wrong=(action=='kept' and (a!='PASS' or tag!='PASS')) or (action=='replaced' and (a!='FAIL' or tag!='MISS'))
                t=dict(key=key,family=name,truth=a,action=action,classification=tag,arm=state['arm'],bad_claim=bad,wrong_change=wrong,
                       original_ppq=[orig['lower_ppq'],orig['upper_ppq']],terms=r['terms'],attempted=r['attempted'],**check)
                if old:
                    prior=old[key]
                    need(prior['old_hex']==original,'old vector')
                    t.update(was_refused=prior['hex'] is None,lost=prior['hex'] is not None and z is None,
                             previous_terms=prior['terms'],different=prior['hex']!=z)
                paired=(state['seal'],original,z,tag,r['method'],box,ids,hist)
                if head[0]=='original':repeats[label,key[1:]]=paired
                else:identical[label]+=int(paired==repeats.pop((label,key[1:])))
                datasets[label].append(t)
    need(not repeats and size==len(seen),'population')
    final={'scope':group,'unit':'ppq is relative error times 10^15. Divide median numerator by 2e15.','arms':{}}
    for label,results in datasets.items():
        states,cases,traces,receipt=arms[label]
        need(not traces and len(results)==size,'unused proof')
        main=[t for t in results if t['key'][0]=='original']
        overall=bound(main)
        by={k:bound([t for t in main if t['family']==k]) for k in sorted({v['family'] for v in main})}
        n=sum(t['status']=='PASS' for t in main)
        problems=any(overall[t] for t in ('bad_claims','above_half_percent','wrong_changes')) or n+overall['action'].get('HOLD',0)!=len(main)
        all_orders=bound(results)
        summary=dict(distinct=overall,matched=identical[label],all_orders=all_orders,decision_lock=receipt,by_kind=by,
             inventory=dict(max_code_bytes=max(t['ordered_components']['coded'][0] for t in states.values()),
                max_matrix=max(t['ordered_components']['residual_matrix'][0] for t in states.values()),
                max_serialized=max(t['serialized_bytes'] for t in states.values())),
             outcome='review' if problems or len(main)!=identical[label] else 'complete' if n==len(main) else 'some refusals')
        if old:
            missing=[t for t in main if t['was_refused']]
            summary.update(previously_refused=bound(missing),losses=sum(t['lost'] for t in main),
                changed_other_deliveries=sum(t['different'] and not t['was_refused'] for t in main),
                prior_terms=sum(t['previous_terms'] for t in main))
        final['arms'][label]=summary
        store(out/(label+'.jsonl'),b''.join(map(record,results)))
        print(label,summary['outcome'],overall,flush=True)
    store(out/'summary.json',(json.dumps(final,sort_keys=True,indent=2)+'\n').encode())
if __name__=='__main__':
    os.umask(0o077)
    run(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),list(map(Path,sys.argv[4:])))
