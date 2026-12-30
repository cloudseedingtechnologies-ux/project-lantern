"""Join sealed full-word candidates and independent dense evidence by identity and method."""
from pathlib import Path
import json,sys,os,gzip,statistics,csv,io
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import *
from latent import readhex

def cohort(k):
    return ('main' if k[0] not in ('original','permuted') else
            'sensitivity' if k[1] in range(23301,23305) else 'extension')
def hist(rows,k):return dict(Counter(d[k] for d in rows))
def overhead(rows,k):
    x=[v[k] for v in rows]
    return dict(sum=sum(x),max=max(x,default=0),nonzero=sum(t>0 for t in x))
def error_bounds(rows):
    v=sorted(x['upper_ppq'] for x in rows if x['upper_ppq'] is not None)
    return dict(count=len(rows),finite_intervals=len(v),max_upper_ppq=max(v,default=None),
                double_median_upper_ppq=(v[(len(v)-1)//2]+v[len(v)//2]) if v else None)
def summary(rows):
    changes=[x for x in rows if x['changed']]
    fail=[x for x in rows if x['truth']=='FAIL']
    return dict(queries=len(rows),truth=hist(rows,'truth'),old_at_zero=hist(rows,'pre'),
                after_first=hist(rows,'initial'),old_proof=hist(rows,'original'),delivered=hist(rows,'delivered'),
                actions=hist(rows,'method'),old_errors=len(fail),
                recovered=sum(x['delivered']=='PASS' and x['changed'] for x in fail),
                changed_correct=sum(x['truth']=='PASS' for x in changes),unchanged_correct=sum(x['truth']=='PASS' and x['method']=='old' for x in rows),
                lost_correct=sum(x['truth']=='PASS' and x['delivered']!='PASS' for x in rows),
                replaced=error_bounds(changes),replaced_wrong=error_bounds([x for x in fail if x['changed']]),
                old_error=error_bounds([dict(upper_ppq=x['old_upper_ppq']) for x in fail]),delivered_error=error_bounds(rows),
                row_bound=hist(rows,'bound_denominator'),
                cost={k:overhead(rows,k) for k in ('terms','attempted','rungs','code_bytes','code_passes','gram_tests','rescue_tests','scratch_vector_bytes')},
                coverage={str(b):dict(delivered=sum(x['delivered']=='PASS' and x['terms']<=b for x in rows),
                                     unchanged=sum(x['method']=='old' and x['terms']<=b for x in rows),
                                     strict=sum(x['original']=='MISS' and x['terms']<=b for x in rows))
                          for b in (0,16,32,64,96,128,160,192,224,256)})
def work(dense,decisions,root,out):
    out.mkdir(mode=0o700)
    detail=[];scores={};seq=read(dense/'original.jsonl')
    orig={tuple(x['key']):x for x in seq}
    cand=read(dense/'checked.jsonl')
    compare={(tuple(x['key']),x['variant']):x for x in cand}
    need(len(orig)==len(seq)==4032 and len(cand)==len(compare),'oracle coverage')
    blocks={r['row_seed']:r['family'] for r in json.loads((root/'receipts/extension.json').read_text())}
    for a in ARMS:
        ds=decisions/a
        recs=read(ds/'decisions.jsonl')
        need(len(recs)==len(orig) and set(tuple(r['key']) for r in recs)==set(orig),'decisions')
        states={tuple(s['key']):s for s in read(ds/'states.jsonl')}
        need(len(states)==56,'state count')
        proofs={r[0]:r[1:] for r in map(json.loads,gzip.decompress((ds/'witness.jsonl.gz').read_bytes()).splitlines())}
        canonical={};proof_pair={};order=Counter()
        all_records=[]
        for d in recs:
            k=tuple(d['key']);old=orig[k]
            need(d['seal']==states[k[:3]]['seal'],'state binding')
            need(old['hex']==d['old_hex'] and old['status'] in ('PASS','FAIL'),'independent original')
            word=d['hex']
            if d['original']!='HOLD':
                need(d['original']==('PASS' if old['status']=='PASS' else 'MISS'),'original classification')
            if k[0] in ('original','permuted'):
                g=k[1:];sig={t:w for t,w in d.items() if t not in ('key','id')}
                sig['witness']=proofs.get(d['id'],[])
                if k[0]=='original':
                    need(g not in canonical,'duplicate order')
                    canonical[g]=sig;proof_pair[g]=old
                else:
                    x=proof_pair.pop(g)
                    need(sig==canonical.pop(g) and all(old[t]==x[t] for t in ('status','hex','lower_ppq','upper_ppq')),'permutation mismatch')
                    order[cohort(k)]+=1
            changed=bool(word and word!=d['old_hex'])
            if word:
                test=compare.pop((k,a));readhex(word)
                need(test['hex']==word and test['status']=='PASS' and test['changed']==changed,'invalid delivery')
                bound={'primary':200,'precision':100}.get(a,10) if changed else 10
                need(test['upper_ppq'] is not None and test['upper_ppq']*bound<=10**15,'numerical upper endpoint')
                if a!='quick':
                    need((old['status']=='FAIL')==changed and (d['original']=='MISS')==changed,'unjustified change')
            else:
                test=dict(status='REFUSED',lower_ppq=None,upper_ppq=None)
                bound=0
            if k[0]=='permuted':continue
            family=k[1] if k[0]!='original' else blocks.get(k[1],'paired')
            words=sum(d['old_hex'][i:i+4]!=word[i:i+4] for i in range(0,256,4)) if word else None
            r=dict(arm=a,key=k,group=cohort(k),family=family,truth=old['status'],old_upper_ppq=old['upper_ppq'],
                   changed=changed,changed_words=words,bound_denominator=bound,delivered=test['status'],
                   lower_ppq=test['lower_ppq'],upper_ppq=test['upper_ppq'],
                   **{h:d[h] for h in ('original','method','pre','initial','terms','attempted','rungs',
                         'code_bytes','code_passes','gram_tests','rescue_tests','scratch_vector_bytes','id','seal')})
            detail.append(r);all_records.append(r)
        need(not canonical and not proof_pair and order==Counter(sensitivity=288,extension=864),'pairs')
        def part(g):return [r for r in all_records if g=='total' or r['group']==g or (g=='known' and r['group']!='extension')]
        result={g:summary(part(g)) for g in ('main','sensitivity','extension','known','total')}
        result['shuffle_pairs_equal']=dict(order)
        result['by_extension_family']={f:summary([r for r in part('extension') if r['family']==f]) for f in ('signed','paired','coherent')}
        result['state_byte_maxima']={name:max(d['ordered_components'][name][0] for d in states.values())
                                 for name in next(iter(states.values()))['ordered_components']}
        scores[a]=result
    need(not compare,'unjoined candidates')
    dump(out/'scores.json',scores)
    save(out/'per_query.jsonl',jlines(detail))
    w=io.StringIO()
    c=csv.DictWriter(w,fieldnames=list(detail[0]),lineterminator='\n')
    c.writeheader()
    for row in detail:
        c.writerow(dict(row,key='/'.join(map(str,row['key']))))
    save(out/'per_query.csv',w.getvalue().encode())
    for arm,v in scores.items():
        for cohort_id in ('main','sensitivity','extension','total'):
            t=v[cohort_id]
            print(arm,cohort_id,t['delivered'],t['unchanged_correct'],t['recovered'],t['changed_correct'],
                  t['cost']['terms']['max'],t['cost']['attempted']['sum'],t['replaced_wrong']['max_upper_ppq'])
if __name__=='__main__':
    os.umask(0o077)
    work(*map(Path,sys.argv[1:5]))
