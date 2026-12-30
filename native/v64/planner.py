"""Shared page selection. Costs in bits per coordinate summed over pages.
The float dual is diagnostic only. Post-check every selected state separately."""
import numpy as np
from time import perf_counter
def choose(C,limit,st,exact12):
 h,p,L=C.shape
 cost=np.tile([0.,4,6,8,12,16],(p,1))
 cost[np.asarray(exact12,dtype=bool),5]=12
 cost[np.arange(6)<np.broadcast_to(st,(p,))[:,None]]=1e15
 # For positive budgets target sum of normalized charges <=1 for each sibling.
 if np.any(limit<=0):return np.full(p,5),0.
 D=np.minimum(C/limit[:,None,None],1e6)
 zz=np.arange(p)
 best=np.full(p,5);price=cost[:,5].sum();lower=0.
 # Joint feasibility and a lower cost estimate from separable relaxed subproblems
 for step in range(2):
  weight=np.ones(h)/h if step==0 else weight_next/weight_next.sum()
  weighted=(D*weight[:,None,None]).sum(axis=0)
  lo=0.;hi=16.*p
  for _ in range(12):
   mid=(lo+hi)*.5
   J=cost+mid*weighted
   s=J.argmin(1)
   lower=max(lower,J[zz,s].sum()-mid*weight.sum())
   g=D[:,zz,s].sum(1)
   if g.max()<=1:
    hi=mid
    val=cost[zz,s].sum()
    if val<price:price=val;best=s.copy()
   else:lo=mid
  # adapt next ray to the limiting heads
  if step==0:
   limiting=D[:,zz,best].sum(1)
   # unused for a single sibling
   if h==1:break
   weight_next=np.maximum(limiting,.05)**2
 # Restore slack one page at a time without exceeding the budget
 slack=1-D[:,zz,best].sum(1)
 for j in range(p):
  old=best[j];new=int(np.argmax((D[:,j]<= (slack+D[:,j,old])[:,None]).all(0)&(cost[j]<1e14)))
  if cost[j,new]<=cost[j,old] and np.all(D[:,j,new]-D[:,j,old]<=slack):
   best[j]=new;slack-=D[:,j,new]-D[:,j,old]
 if np.any(C[:,zz,best].sum(1)>limit):best.fill(5)
 return best,lower
