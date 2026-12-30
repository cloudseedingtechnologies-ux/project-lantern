"""Reflected interpolation and single-frequency corrections."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from deepen import *
def term(j,i,pm,n):
 p=base(j);r=n-len(p)
 return [(i,1),(r-i,pm*(-1)**j)]
def vec(j,i,pm,n):
 p=base(j)
 out=[0]*n
 for k,t in term(j,i,pm,n):
  for l,x in enumerate(p,k):out[l]+=t*x
 return out
def enumeration(pm,n):
 rows=[]
 for j in range(17,44):
  p=base(j);r=n-len(p)
  if r<1:continue
  fam=[vec(j,i,pm,n)for i in range((r+1)//2)]
  vals=[val(b,2)for b in fam]
  for i,v in enumerate(vals):
   for k in range(-1,i):
    for step in (1,2):
     z=(v-(vals[k]if k>=0 else 0))*step
     rows.append((abs(z),j,i,k,step if z>0 else -step))
 return sorted(rows)
def apply(c,p,pm,lim):
 v,j,i,k,m=p
 a=c[:]
 for h,t in [(i,m),(k,-m)]:
  if h<0:continue
  for e,z in term(j,h,pm,len(c)):
   for u,w in enumerate(base(j),e):a[u]+=z*t*w
 if all(abs(u)<=r for u,r in zip(a,lim)):return a
def trial(pm,n,N,table,a,r,limit):
 den=val(N,2)
 delta=(den*10)/(11*M)
 K=n-len(base(17));j=K//2
 i=round(K/2-256*math.acosh((a+r)/a))
 if i<0:return None
 b=[(a+r)*x-a*y for x,y in zip(vec(17,j,pm,n),vec(17,i,pm,n))]
 if any(abs(u)>t for u,t in zip(b,limit)):return None
 delta-=val(b,2)
 opts=[[],[]]
 for l in range(25):
  k=bisect.bisect_left(table,(abs(delta),));s=1 if delta>0 else -1
  items=sorted((abs(abs(delta)-t),(t,j,i,k,m*s))for t,j,i,k,m in table[max(0,k-200):k+200]if abs(abs(delta)-t)<abs(delta))
  best=None
  for err,p in items:
   x=apply(b,p,pm,limit)
   if x is None:continue
   if best is None:best=x,p
   if err*M/den<D(2)**-117:opts[int((delta-s*p[0])<0)].append((err,x))
   else:break
   if all(len(bucket)>2 for bucket in opts):break
  if best is None:break
  b,p=best
  delta-=s*p[0]
 if not all(opts):return None
 return [min(bucket)[1]for bucket in opts]
def main():
 out=[]
 for n in [256,257,248,242]:
  N=[8]*n
  z=2048-8*n
  if n%2:N[n//2]+=z
  else:
   for i in range(z//2):N[i]+=1;N[n-1-i]+=1
  limit=[v*128-35 for v in N]
  table=enumeration(-1,n)
  for a in range(20,85):
   pair=trial(-1,n,N,table,a,1,limit)
   if pair:
    digits=[round(log2(abs(11*val(c,2)*M/val(N,2)-10)),2)for c in pair]
    print(n,a,round(float(val(pair[0],1)*M/val(N,1)),4),digits,flush=True)
    out.append([N,pair])
    if sum(len(r[0])==n for r in out)>=5:break
  print(n,len(out),flush=True)
 with (H/'mirror.json').open('x')as f:json.dump(out,f)
if __name__=='__main__':main()
