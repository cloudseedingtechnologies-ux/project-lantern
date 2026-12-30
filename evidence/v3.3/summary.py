"""Report paired time and capacity comparisons with overload kept separate."""
from pathlib import Path
import csv,json,sys
R=Path(__file__).resolve().parent
def rows(path):return list(csv.DictReader((R/path).read_text().splitlines()))
def need(x):
    if not x:raise ValueError('summary check')
r=rows('data/bounded.csv')
def totals(q):
    add=lambda k:sum(int(i[k])for i in q)
    mx=lambda k:max(int(i[k])for i in q)
    return dict(configs=len(q),eligible=add('eligible'),rows=add('rows'),late=add('late'),bytes=add('external'),
        max_reserved=mx('reserved'),max_finish=mx('max_finish'),capacity_issues=len(q)-add('capacity_ok'))
t={}
for test in ['firefly','lantern','all']:
    a=[x for x in r if x['test']==test or test=='all']
    ids={}
    for x in a:
        need(ids.setdefault(x['trace'],x['output'])==x['output'])
        need(int(x['reserved'])<=10624 and int(x['max_batch'])<=(1 if x['mode']=='direct'else 1+int(x['mode'][1:])))
        need(int(x['eligible'])==int(int(x['capacity_ok']) and not int(x['late'])))
    q=[x for x in a if x['trace']!='overload']
    def keep(row):return tuple(row[k]for k in ('test','trace','width','policy'))+(row['mode'][1:],)
    sets=[{keep(z):z for z in q if z['mode'].startswith(k)}for k in 'tw']
    need(set(sets[0])==set(sets[1]) and len(q)==len(sets[0])*5//2)
    for key,x in sets[0].items():
        y=sets[1][key];need(all(x[k]==y[k]for k in ['reserved','queue','slots','output','rows']))
    t[test]={l:totals([x for x in q if x['mode'].startswith(k)]) for k,l in [('t','timer'),('w','count'),('d','immediate')]}
    if test!='lantern':t[test]['overload']=totals([x for x in a if x['trace']=='overload'])
w=rows('data/reserve.csv');r2={}
for p in ('slot','packed'):
    r2[p]={}
    for name in {x['trace']for x in w}:
        r2[p][name]={}
        for alg in ('count','distinct'):
            s=[v for v in w if v['policy']==p and v['trace']==name and v['rule']==alg]
            need(len(s)==3)
            r2[p][name][alg]=totals(s)
h=rows('control/upstream.csv')
doc=dict(primary_rows=len(rows('data/service.csv')),frozen_single_window_excess=sum(int(x['excess'])>0 for x in h),
         bounded=t,reserve=r2,storage=json.loads((R/'data/storage.json').read_text()),
         parent_hashes={k:__import__('hashlib').sha256((R/'parent'/k).read_bytes()).hexdigest()for k in ['slots.py','size_tree.py']})
print(json.dumps(doc,sort_keys=True,indent=2))
