from wire import *
import tempfile
s=list(samples());v=runpy.run_path('389.py')
jobs=[dict(ds_idx=i,seq_len=len(k),g_gqa=len(q),page_size=128,bits_k=10 if 'gpt2' in l else 32,fallback_policy=int('smol' in l),enable_preflight=1,tau_rel=t,planner_ratio=(.78 if 'gpt2' in l else .85)) for i,(l,k,x,q) in enumerate(s) for t in [.05,.10,.15]]
with tempfile.TemporaryDirectory(dir='.') as d:
 r=v['run_cpp_routed_batch_v62'](Path('v62').resolve(),Path(d),[a[1:] for a in s],jobs,'policy')
rows=list(csv.DictReader(open('paired.csv')))
check(len(rows)==len(r))
for row,b in zip(rows,r):
 row.update(policy_bytes=b['measured_actual_arena_transfer_bytes'],policy_pass=b['group_certified'])
with open('policy.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for name in ['smol','gpt2']:
 for t in [.05,.1,.15]:
  sub=[x for x in rows if name in x['sample'] and float(x['tau'])==t]
  total=lambda k:sum(int(x[k]) for x in sub)
  print(name,t,len(sub),*[round(100*(1-total(k)/total('dense')),2) for k in ['policy_bytes','reads']],total('policy_pass'))
