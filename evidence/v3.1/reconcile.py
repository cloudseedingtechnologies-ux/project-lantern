"""Check cohort totals against an independent reconstruction and all six size/horizon combinations."""
from pathlib import Path
import csv,json,sys,collections,struct
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
import engine as E
d=json.loads((R/'audit31/result.json').read_text())
rows=list(csv.DictReader((R/'costs.csv').read_text().splitlines()))
keys=set()
S=(1,2,4,8,16,32)
seen=set()
n=0
for r in rows:
    panel,m,o,p=(r[k]for k in ('panel','method','order','policy'))
    b,h=int(r['block']),int(r['horizon'])
    k=panel,m,o,p,b,h
    E.need(k not in keys,'duplicate')
    keys.add(k)
    if o=='draw' and p!='fill':
        a=d['uncached']['cohorts'][panel]['prefixes'][m+'_total'][h-1]
        E.need(a==int(r['cold_credits']),'independent prefix')
    if p=='lazy':
        E.need(int(r['with_cache_over'])==0 and int(r['max_cache'])<=428,'limits')
        seen.add((b,h))
    if b and h==32 and panel!='all':
        w=d['schedules']['/'.join((panel,m,o,str(b),p))]
        for key,other in [('cold_credits','cold_with_extra'),('miss','misses'),('final_bytes','final_bytes'),('source_over','over_page_cap_with_extra'),('calls_over','over_cap_with_extra'),('source_bytes','backing_read_bytes'),('div','div'),('fills','fills')]:
            E.need(int(r[key])==w[other],(k,key))
            n+=1
E.need(len(rows)==1404 and len(seen)==36,'grid')
N=collections.Counter()
for panel,name,u,raw,perm in E.inputs():
    keys={k for k,*v in struct.iter_unpack('<5h',raw)}
    diff=d['uncached']['per_stream'][name]['branch_minus_eager'][-1]
    N['ties']+=diff==0
    N['correct']+=((len(keys)>=64)==(diff>0))and diff!=0
    N['fee']+=515
    N['regret']+=515+(max(-diff,0)if len(keys)>=64 else max(diff,0))
print(json.dumps(dict(grid=sorted(seen),checks=n,retrospective=N),sort_keys=True))
