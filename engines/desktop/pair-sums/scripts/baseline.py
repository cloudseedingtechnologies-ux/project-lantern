"""Independent joins. Only run on sealed candidate outputs under new names."""
from collections import Counter
import sys,json,csv,gzip,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import sha,save,dump,need
from witness import jlines
CAPS=(0,1,2,4,8,16,32,48,64,96,128,160,192,256,320)
def read(p):return list(map(json.loads,p.read_bytes().splitlines()))
def counts(rows,name):
    m=[v['results'][name] for v in rows]
    return dict(n=len(m),outcomes=dict(Counter(v['status'] for v in m)),
        roles=dict(Counter(v['role'] for v in m)),
        pass_by_cap={str(t):sum(v['status']=='PASS' and v['terms']<=t for v in m) for t in CAPS},
        strict_miss_by_cap={str(t):sum(v['status']=='MISS' and v['terms']<=t for v in m) for t in CAPS},
        peak=max(v['terms'] for v in m),sum_last=sum(v['terms'] for v in m),sum_terms_attempted=sum(v['cumulative'] for v in m))
def stats(rows):return {name:counts(rows,name) for name in ('old','new','direct','blend')}
def gather(sr,main,sens,qr):
    ref=list(csv.DictReader((sr/'v23/results/reject.csv').read_text().splitlines()))
    need(len(ref)==len(main)==1728 and len(sens)==len(qr)==576,'row count')
    need(sha(b''.join(bytes.fromhex(r['old_hex']) for r in main))=='b90edc8de2ba3c9cacaa061be420a6dfc11a826a8b875518b83101c56eaae074','main BF16 pin')
    need(sha(b''.join(bytes.fromhex(r['old_hex']) for r in sens))=='7d99c99363fdd4778b7b9e28ebd75d83f59cbcb6bb70b831831202aa579f9c05','sensitivity BF16 pin')
    for a,b in zip(main,ref,strict=True):
        r=a['results']['old']
        need([str(x) for x in a['key']]==[b[x] for x in ('batch','family','prefix','draw','T','gain')],'main key')
        need((r['status'],r['terms'],r['cumulative'],r['gap'])==(b['status'],int(b['terms']),int(b['cost']),b['dual_slack_doubled']),'old terms')
        need(r['status']==a['results']['new']['status'],'original decision drift')
    prev=read(sr/'v23/results/sensitivity/votes.jsonl')
    for x,y,v in zip(sens,qr,prev,strict=True):
        need(x['key']==y['key']==v[0] and x['old_hex']==y['old_hex']==v[1],'sensitivity key')
        a=x['results']['old']
        need(x['paired']==bool(v[2]) and (a['terms'] if a['status']=='PASS' else None)==v[3],'sensitivity outcome')
    def pair(q):
        x={tuple(t['key'][1:]):t['results'] for t in q if t['key'][0]=='original'}
        y={tuple(t['key'][1:]):t['results'] for t in q if t['key'][0]=='permuted'}
        need(len(x)==len(y)==288 and x.keys()==y.keys(),'incomplete pairs')
        return {name:sum(x[k][name]==y[k][name] for k in x) for name in ('old','new','direct','blend')}
    n=pair(qr);need(set(n.values())=={288},'parity')
    co=sr/'v24/v24_experiments'
    baseline=json.loads((co/'expB_50_strict_misses_replacement.json').read_text())
    byidx={v['receipt_line']:v for v in baseline['records']}
    need(len(byidx)==50 and set(byidx)=={i for i,v in enumerate(main,1) if v['results']['old']['status']=='MISS'},'miss join')
    for i,x in byidx.items():
        v=main[i-1];rep=v['results']['direct']
        need(x['key']==v['key'] and x['old_bf16_hex']==v['old_hex'][:32]+'...' and
             x['new_bf16_hex']==rep['hex'][:32]+'...' and x['replacement_terms']==rep['terms'] and
             x['replacement_rung_cap']==rep['cap'],'historical replacement')
    group=[main[t-1] for t in byidx]
    focus=[main[int(t['receipt_line'])-1] for t in csv.DictReader((sr/'v23/Lantern_v2_3_TwoWay.csv').read_text().splitlines())]
    need(len(focus)==385,'deferred population')
    for q in ('direct','blend'):
        need(all(x['results'][q]['status']=='PASS' for x in main+sens+qr),'missing replacements')
    orig=[x for x in qr if x['key'][0]=='original']
    known=json.loads((co/'expB2_288_sensitivity_with_replacement.json').read_text())
    for k,t in counts(orig,'direct')['pass_by_cap'].items():
        if int(k) in (0,64,128):
            need(t==known['summary']['original']['rep_pass_by_'+k]==known['summary']['permuted']['rep_pass_by_'+k],'reconstructed comparison')
    return dict(main=stats(main),main_deferred=stats(focus),main_misses=stats(group),
        published_sensitivity=stats([x for x in sens if x['key'][0]=='original']),
        published_permuted=stats([x for x in sens if x['key'][0]=='permuted']),
        regenerated_GLOBAL=stats(orig),exact_decision_records_matched=1728,full_main_payload=True,
        pairs_equal_after_regeneration=n,pairs_equal_before_regeneration=pair(sens),
        replacement_prefixes_observed=50,words_observed_per_replacement=8,complete_historical_replacement_words_available=False)
def candidates(rows,prefix):
    return [dict(key=x['key'],hex=x['results'][name]['hex'],variant=prefix+'_'+name) for x in rows for name in ('direct','blend')]
def verify_join(sr,main,sens,qr,dense,tests,aliases=None):
    ordered={tuple(x['key']):x for x in dense}
    for x in main+sens+qr:
        key=tuple(x['key']);r=ordered[key]
        need(r['hex']==x['old_hex'],'word identity')
        for method in ('old','new'):
            z=x['results'][method]['status']
            need(z=='HOLD' or (r['status'],z) in [('PASS','PASS'),('FAIL','MISS')],'wrong old result')
        for method in ('direct','blend'):
            v=x['results'][method];t=tests[(method if aliases is None else aliases[id(x)]+method,key)]
            need(t['status']=='PASS' and v['hex']==t['hex'],'bad delivery')
    byidx=json.loads((sr/'v24/v24_experiments/expB_50_strict_misses_replacement.json').read_text())['records']
    for r in byidx:
        x=main[r['receipt_line']-1]
        t=tests[('direct' if aliases is None else aliases[id(x)]+'direct',tuple(r['key']))]
        need([t['lower_ppq'],t['upper_ppq']]==r['replacement_rel_err_interval'],'replacement interval')
    return True
