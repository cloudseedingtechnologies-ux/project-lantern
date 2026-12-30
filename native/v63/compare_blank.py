from wire import *
import tempfile
s=list(samples());v=runpy.run_path('389.py')
jobs=[dict(ds_idx=i,seq_len=len(k),g_gqa=len(q),page_size=128,bits_k=32,fallback_policy=1,enable_preflight=0,tau_rel=t,planner_ratio=.78) for i,(_,k,x,q) in enumerate(s) for t in [.05,.10,.15]]
with tempfile.TemporaryDirectory(dir='.') as d:
 r=v['run_cpp_routed_batch_v62'](Path('v62').resolve(),Path(d),[a[1:] for a in s],jobs,'vs')
with tempfile.TemporaryDirectory(dir='.') as d:
 b=v['run_cpp_routed_batch_v62'](Path('blank').resolve(),Path(d),[a[1:] for a in s],jobs,'vs')
check(r==b)
print('Matched parsed replies including numerical outputs',len(r))
