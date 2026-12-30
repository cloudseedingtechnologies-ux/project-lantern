"""Reconcile actual dispatched queries with their independently scored component arms."""
from pathlib import Path
import sys,json,os,csv,io
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'study'))
from post_eval import *
def review(d,follow,output):
    all_scored=read(follow/'rows.jsonl')
    lut={(x['variant'],tuple(x['key'])):x for x in all_scored}
    states=index(read(d/'states.jsonl'))
    decisions=index(read(d/'decisions.jsonl'))
    need(len(lut)==8064 and len(decisions)==4032 and len(states)==56,'set')
    result=[];receipts=[];matching={}
    for k,row in decisions.items():
        arm=states[k[:3]]
        need(arm['seal']==row['seal'],'seal')
        name='angular' if arm['matrix_count']==1 else 'posthoc'
        raw=lut[name,k]
        need(all(raw[t]==v for t,v in row.items()),'dispatch mismatch')
        result.append(raw)
        if k[0]=='original':matching[k[1:]]=row['hex']
        if k[0]=='permuted':need(matching[k[1:]]==row['hex'],'order check')
        if 'improves' in raw:receipts.append(raw)
    unit=[v for v in result if v['sample']!='repeat']
    need(len(unit)==2880 and len(receipts)==50,'coverage')
    ref_cost=sum(t['rebuilt_terms'] for t in receipts)
    a=sorted(t['rebuilt_interval'][1] for t in receipts)
    n={k:sum(t['terms']>t['rebuilt_terms'] if k=='more' else t['terms']==t['rebuilt_terms'] if k=='equal' else t['terms']<t['rebuilt_terms'] for t in receipts) for k in ('more','equal','less')}
    f=io.StringIO()
    w=csv.writer(f,lineterminator='\n')
    columns=['batch','family','prefix','draw','radius','gain','method','Cobalt_rebuilt_low_ppq','Cobalt_rebuilt_high_ppq','new_low_ppq','new_high_ppq','Cobalt_terms','new_terms','new_attempts','strict_improvement']
    w.writerow(columns)
    for t in receipts:w.writerow([*t['key'],t['variant'],*t['rebuilt_interval'],t['lower_ppq'],t['upper_ppq'],t['rebuilt_terms'],t['terms'],t['attempted'],t['improves']])
    report=dict(scope='post hoc reuse of known and first extension results',distinct=summary(unit),
        matched50=dict(summary(receipts),improved=sum(t['improves'] for t in receipts),column_changes=n,
              reference_final=ref_cost,reference_max=max(t['rebuilt_terms'] for t in receipts),
              reference_median_upper_half_ppq=a[24]+a[25],reference_max_upper_ppq=a[-1]),
        same_order=len(matching),decision_digest=digest(d/'decisions.jsonl'))
    output.mkdir(mode=0o700)
    save(output/'summary.json',report)
    with (output/'same50.csv').open('xb') as file:file.write(f.getvalue().encode())
    print(report)
if __name__=='__main__':
    os.umask(0o077);review(*map(Path,sys.argv[1:4]))
