"""Score explicit deterministic queue models through v1.0.0's run and ranking routines.
Synthetic calibration with the release's fictional data generator. These are
new schedules, distinct from the tests with fixed observer records. No hardware.
"""
import json,sys,runpy,copy
from pathlib import Path
from collections import defaultdict
from types import SimpleNamespace
def score(src,n,slow,reps):
 mod=runpy.run_path(str(src/'auditor'/'exercise.py'))
 a=mod['A']
 plan,events,wit,runs=mod['make'](n=n,reps=reps,methods=('Dense','V72'),cache='resident')
 er=defaultdict(dict);wr=defaultdict(dict);headers={}
 for q in events:er[q['run_id']][q['query_id']]=q
 for w in wit:
  if w['record']=='query':wr[w['run_id']][w['query_id']]=w
  else:headers[w['run_id']]=w
 results=[]
 for pair in plan['pairs']:
  endplan=pair['duration_ns']
  for m,r in pair['runs'].items():
   rid=r['run_id'];run=next(x for x in runs if x['run_id']==rid)
   prev=0
   for i in range(n):
    qid='q'+str(i);q,w=er[rid][qid],wr[rid][qid]
    arrival=i*10**6+(0 if slow else 700000 if i<n//2 else 950000)
    begin=max(arrival,prev)
    prev=begin+(1000800 if slow else 100000)
    for rec in (q,w):rec.update(arrival_ns=arrival,start_ns=begin,finish_ns=prev)
    q.pop('busy_ns');q.pop('spans')
   run['end_ns']=headers[rid]['end_ns']=max(endplan,prev)
   pair['schedule_sha256']=a.schedule(wr[rid])
 design=a.plancheck(plan)
 for run in runs:
  rid=run['run_id'];pair,m,r=design[rid]
  results.append(a.audit_run(rid,plan,pair,m,r,run,headers[rid],er[rid],wr[rid]))
 comparisons,maximum=a.ranking(plan,results,design)
 for group in comparisons:
  if (2 in group['qualified_limits_ms'])!=(slow and n==1000):raise ArithmeticError(group)
 r=results[0]
 return dict(model='serial 1.0008 ms' if slow else 'phase 0.1000 ms',jobs=n,synthetic_pairs=reps,representative=r,summary=[{k:g[k] for k in ('method','qualified_limits_ms','holds')} for g in comparisons])
if __name__=='__main__':
 src=Path(sys.argv[1]).resolve()
 print(json.dumps([score(src,1000,True,6),score(src,10000,True,1),score(src,1000,False,6)],sort_keys=True,indent=2))
