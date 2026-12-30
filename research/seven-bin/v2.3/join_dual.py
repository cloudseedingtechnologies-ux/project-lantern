"""One table for the 385 prior deferrals. Decimal percentages have unit 1e-13%."""
import sys,csv
from pathlib import Path
def pct(value):
    p,q=divmod(int(value),10**13)
    return '%d.%013d'%(p,q)
def need(x):
    if not x:raise ArithmeticError('join')
with Path(sys.argv[1]).open() as f,Path(sys.argv[2]).open() as g:
    dual={x['receipt_line']:x for x in csv.DictReader(g)}
    need(len(dual)==1728)
    records=csv.DictReader(f)
    fields=records.fieldnames[:8]+['lo_pct','hi_pct','decision','route','terms','trials','sum_terms_over_trials','old_first','mixed_first','contrast_first']
    out=csv.DictWriter(sys.stdout,fieldnames=fields,lineterminator='\n')
    out.writeheader()
    for i,w in enumerate(records,1):
        d=dual[w['receipt_line']]
        need(all(w[t]==d[t] for t in fields[:7]+['route']))
        need((d['status']=='PASS' and w['certificate']=='PASS' and d['terms']==w['selected_terms_at_pass']) or
             (d['status']=='MISS' and w['certificate']=='DEFER' and int(d['dual_slack_doubled'])>0))
        out.writerow(dict({k:w[k] for k in fields if k in w},lo_pct=pct(w['lower_1e15']),hi_pct=pct(w['upper_1e15']),
                     decision=d['status'],terms=d['terms'],trials=1+int(d['rung_index']),sum_terms_over_trials=d['cost']))
    need(i==385)
