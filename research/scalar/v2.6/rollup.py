"""Make one table with explicit prospective vs retrospective roles."""
import sys,csv,json
from pathlib import Path
B=Path(__file__).resolve().parent
def get(p):return json.loads((B/p).read_bytes())['all']
with (B/'Lantern_v26_Scores.csv').open()as source, Path(sys.argv[1]).open('x',newline='')as output:
    r=csv.DictReader(source)
    w=csv.DictWriter(output,fieldnames=['role',*r.fieldnames,'degree18_repeats','saving_vs_reuse_pct'],extrasaction='ignore',restval='NA')
    w.writeheader()
    for a in r:
        p=a['panel'];m=a['method']
        v=get(p+'/results.json')
        if m not in ('shared18','legacy','screen','fixed','reuse'):
            n=sum(int(b['again'])>0 for b in csv.DictReader((B/p/'ledger.csv').open())if b['method']==m)
        else:n=0
        w.writerow(dict(a,role='regression'if p=='history'else 'prospective',degree18_repeats=n,saving_vs_reuse_pct=round(100*(1-int(a['credits'])/v['reuse']['credits']),5)))
    for p,f in [('ridge','ridge/results.json'),('order','order/order.json'),('fresh','order/fresh.json'),('balanced','order/balanced.json'),('ridge','order/ridge.json')]:
        v=get(f)
        retro=f.startswith('order/') and p!='order'
        for m,z in v.items():
            if retro and m!='late':continue
            w.writerow(dict(z,role='post-hoc' if retro else 'prospective',panel=p,method=m,checked_intervals=z['intervals'],
                degree18_repeats=z['repeats'],saves_vs_fixed_pct=round(100*(1-z['credits']/v['fixed']['credits']),5),
                saving_vs_reuse_pct=round(100*(1-z['credits']/v['reuse']['credits']),5)))

