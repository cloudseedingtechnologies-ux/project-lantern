"""Re-score the historical proposal reconstructions and full-row comparators."""
from pathlib import Path
import sys,os,gzip,json,statistics,itertools,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from baseline import *
from direct import direct_reference

def prepare(src,h,direct,dst):
    dst.mkdir(mode=0o700)
    m,s,q=[read(h/k/'decisions.jsonl') for k in ('main','sensitivity','canonical')]
    dump(dst/'frozen.json',gather(src,m,s,q))
    base=candidates(m+s,'adj')+candidates(q,'canon')
    for tag in ('raw_keep','raw_new'):
        base.extend(dict(key=r['key'],variant=tag,hex=r['hex']) for r in read(direct/(tag+'.jsonl')))
    save(dst/'candidates.jsonl',jlines(base))

def join(src,h,direct,checked,selected,dst):
    dst.mkdir(mode=0o700)
    m,s,q=[read(h/k/'decisions.jsonl') for k in ('main','sensitivity','canonical')]
    o=read(checked/'original.jsonl')
    d={tuple(v['key']):v for v in o}
    t=read(checked/'checked.jsonl')
    tests={(v['variant'],tuple(v['key'])):v for v in t}
    need(len(tests)==len(t)==13824 and len(d)==4032,'baseline counts')
    need(verify_join(src,m,s,q,o,tests,{**{id(x):'adj_' for x in m+s},**{id(x):'canon_' for x in q}}),'unmatched')
    changed={};payloads={};words={}
    for tag in ('raw_keep','raw_new'):
        raw=read(direct/(tag+'.jsonl'))
        need(len(raw)==len(d) and set(tuple(x['key']) for x in raw)==set(d),'raw missing')
        for r in raw:
            key=tuple(r['key']);result=tests[tag,key]
            need(r['hex']==result['hex'] and result['status']=='PASS','raw differences')
            if tag=='raw_keep':
                need(r['old_hex']==d[key]['hex'] and r['original']==('PASS' if d[key]['status']=='PASS' else 'MISS')
                       and result['changed']==(r['original']=='MISS'),'raw retention')
            if result['changed'] or tag=='raw_new':
                need(200*result['upper_ppq']<=10**15,'raw 0.5% check')
        payloads[tag]={tuple(r['key']):r['hex'] for r in raw}
    a={tuple(x['key']):x for x in read(selected/'primary/decisions.jsonl')}
    report={}
    for variant in sorted(set(x[0] for x in tests)):
        z=[(k,v) for (arm,k),v in tests.items() if arm==variant and k[0]!='permuted']
        vals=[v for _,v in z]
        both=[k for k,v in z if k[0]=='original']
        info=dict(count=len(z),PASS=sum(x['status']=='PASS' for x in vals),witnessed_changes=sum(x['changed'] for x in vals),
                  changed_correct=sum(v['changed'] and d[k]['status']=='PASS' for k,v in z),
                  all_output_bytes_equal_to_primary=sum(v['hex']==a[k]['hex'] for k,v in z),
                  matched_pairs=len(both),shuffle_words_changed=sum(tests[variant,k]['hex']!=tests[variant,('permuted',*k[1:])]['hex'] for k in both),
                  maximum_delivered_upper_ppq=max(v['upper_ppq'] for v in vals),
                  max_changed_upper_ppq=max(v['upper_ppq'] for v in vals if v['changed']))
        need(info['PASS']==info['count'],'baseline false positive')
        report[variant]=info
    records=[]
    primary_tests={tuple(t['key']):t for t in read(selected.parent/'dense'/'checked.jsonl') if t['variant']=='primary'}
    for i,u in enumerate(m,1):
        k=tuple(u['key'])
        if d[k]['status']!='FAIL':continue
        old=d[k];co=tests['adj_direct',k];new=primary_tests[k]
        need(co['changed'] and new['changed'],'miss changed')
        records.append(dict(key=k,receipt_line=i,old=d[k]['hex'],old_interval=[old['lower_ppq'],old['upper_ppq']],
                        rebuilt=co['hex'],rebuilt_interval=[co['lower_ppq'],co['upper_ppq']],
                        rebuilt_terms=u['results']['direct']['terms'],primary=new['hex'],primary_interval=[new['lower_ppq'],new['upper_ppq']],
                        primary_terms=a[k]['terms'],verified_prefix_words=8))
    need(len(records)==50,'No 50-way linkage')
    s50={}
    for key in ('old','rebuilt','primary'):
        series=sorted(y[key+'_interval'][1] for y in records)
        s50[key]=dict(double_median_upper_ppq=series[24]+series[25],max_upper_ppq=series[-1],min_upper_ppq=series[0])
    for key in ('rebuilt','primary'):
        w=[r[key+'_terms'] for r in records]
        s50[key].update(sum_final_terms=sum(w),max_terms=max(w),by_128=sum(x<=128 for x in w))
    s50['strictly_smaller_error']=sum(r['primary_interval'][1]<r['rebuilt_interval'][0] for r in records)
    save(dst/'same50.jsonl',jlines(records))
    dump(dst/'history.json',dict(methods=report,main_comparison=s50))
    print('paired comparison',s50)

if __name__=='__main__':
    os.umask(0o077)
    (prepare if sys.argv[1]=='prepare' else join)(*map(Path,sys.argv[2:]))
