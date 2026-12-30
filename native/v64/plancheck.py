import nativeplan,numpy as np,time
from planner import choose
r=np.random.default_rng(643)
for p in (4,32,128,512):
 same=0;times=[]
 for i in range(60):
  c=r.uniform(size=(3,p,6));c[:,:,5]=0
  t=r.uniform(.01,.3,3)*p
  s=r.integers(0,2,p);b=r.integers(0,2,p).astype(bool)
  ref=choose(c,t,s,b)[0]
  a=nativeplan.choose(c,t,s,b)[0]
  same+=np.array_equal(ref,a)
  if (c[:,np.arange(p),a].sum(1)>t).any() or (a<s).any():raise ValueError()
  t0=time.perf_counter_ns();nativeplan.choose(c,t,s,b,32);times.append((time.perf_counter_ns()-t0)/32000)
 print(p,'pages, matches /60',same,'median us',np.median(times))
