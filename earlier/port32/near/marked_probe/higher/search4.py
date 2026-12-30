"""Fixed finite products as signal corrections, sorted by amplitude."""
import sys,itertools,time,bisect,functools,math
sys.path.insert(0,'higher')
from plan import *
def allf(n,degree,p,m=1):
 if degree==0:
  yield ()
 else:
  for i in range(m,min(n//degree,p)+1):
   for u in allf(n-i,degree-1,p//i,i):yield(i,*u)
@functools.lru_cache(4096)
def base(j,k):
 p=ps[j][0]
 for f in k:p=[y-x for x,y in zip(p+[0]*f,[0]*f+p)]
 return p
def records(j,r,bound=1000):
 width=len(ps[j][1]);seed=ps[j][1][0]
 allrows=[]
 for vec in allf(width-1,r,bound):
  initial=seed
  for f in vec:initial=initial*(W[f]-W[0])>>480
  for k in range(width-sum(vec)):
   allrows.append((initial*W[k]>>480,vec,k))
 allrows.sort()
 return allrows
def near(tab,goal,width):
 left=bisect.bisect_left(tab,(abs(goal),))
 sign=1 if goal>=0 else -1
 for i in range(width):
  if left+i<len(tab):yield (*tab[left+i],sign)
  if left-i-1>=0:yield (*tab[left-i-1],sign)
limits=[128*n for n in d]
def plus(c,p,s,m):
 for i,x in enumerate(p):
  if abs(c[i+s]+m*x)>limits[i+s]:return None
 vec=c.copy()
 for i,x in enumerate(p):vec[i+s]+=m*x
 return vec
def solve(j,r,N=250,cap=48,maxord=7):
 terms={k:records(j,k)for k in range(r,maxord+1)}
 print('run',j,r,N,cap,flush=True)
 states=[(aim,[0]*256,())]
 start=time.monotonic()
 for order in range(r,maxord+1):
  best={}
  for residual,c,hist in states:
   if hist:best[hist]=residual,c,hist
   if hist and abs(residual)>terms[order][-1][0]:continue
   for val,vec,k,s in near(terms[order],residual,cap if hist else 5000):
    delta=residual-s*val
    if hist and abs(delta)>=abs(residual):continue
    if order<maxord and abs(delta)>terms[order+1][-1][0]:continue
    v=plus(c,base(j,vec),k,s)
    if v:
     h=hist+((vec,k,s),)
     best[h]=delta,v,h
  if not best:break
  states=sorted(best.values(),key=lambda v:abs(v[0]))[:N]
  delta,c,hist=states[0];slack=field(c)
  print('ord',order,len(best),round(log2(abs(slack))-2*log2(mass),3),slack>0,'time',round(time.monotonic()-start,2),'terms',hist,flush=True)
  for s in (0,1):
   for _,c,h in states:
    w=field(c)
    if (w>0)==bool(s) and abs(w)<<350 < mass*mass:
     print('FOUND',s,log2(abs(w))-2*log2(mass),h,flush=True)
     return c
if __name__=='__main__':
 for j,o in [(36,2),(37,1),(35,3),(34,3),(33,4)]:
  c=solve(j,o,700,90)
  if c:break
