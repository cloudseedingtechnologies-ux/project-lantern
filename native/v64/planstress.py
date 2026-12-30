import csv,itertools,numpy as np
from planner import choose
rng=np.random.default_rng(139)
cost=np.array([0,4,6,8,12,16])
states=np.array(list(itertools.product(range(6),repeat=4)))
wins=0;excess=[];long=0
for p in [4,32,128,512]:
 for it in range(400 if p==4 else 30):
  h=1+2*(it%2);C=rng.integers(0,1024,(h,p,6))
  C[:,:,-1]=0
  if it%3:C=np.maximum.accumulate(C[:,:,::-1],axis=2)[:,:,::-1]
  limit=rng.integers(1,500*p,h)
  s,dual=choose(C,limit,0,np.zeros(p,bool))
  if not np.all(C[:,np.arange(p),s].sum(1)<=limit):raise ValueError()
  if p==4:
   feasible=(sum(C[:,i,states[:,i]] for i in range(p))<=limit[:,None]).all(0)
   opt=cost[states[feasible]].sum(1).min()
   value=cost[s].sum()
   if value<opt or dual>opt+1e-8:raise ValueError()
   wins+=value==opt;excess.append(value-opt)
  else:long+=1
print('synthetic exact cost matches, mean and max extra bits summed over pages, feasible long tests',wins,np.mean(excess),max(excess),long)
a=list(csv.DictReader(open('plan.csv')));b=list(csv.DictReader(open('old.csv')))
if len(a)!=54 or len(a)!=len(b):raise ValueError()
for x,y in zip(a,b):
 if x['sample']!=y['sample'] or x['tau']!=y['tau']:raise ValueError()
print('matched bytes',sum(x['reads']==y['reads'] for x,y in zip(a,b)), 'new old total',*[sum(int(x['reads']) for x in col) for col in [a,b]])
