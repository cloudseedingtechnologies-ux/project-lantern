"""Development search for an amplified near-margin decomposition.
Related to earlier marked_probe/higher/search4.py. No reader or scoring.
"""
import math,json,itertools,bisect,functools
from pathlib import Path
from decimal import Decimal as Dec,getcontext
getcontext().prec=240
F=(1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13,5,2,1,8,10,11,9,2,3,1,7)
x,y=json.loads(Path(__file__).with_name('side.json').read_bytes())
S=1<<700
W=[round(S*(Dec(i)/512).exp())for i in range(256)]
def value(c):return sum(w*k for w,k in zip(W,c))
D=sum(W)*8
X=value(x)<<126;Y=value(y)<<126
slack=X*X-100*(X-D)**2-99*Y*Y
def log(G):return round(math.log2(abs(G))-2*math.log2(D),3)
def aim(G):return math.isqrt(G//99)>>126
def gap(G,t):return G-99*(t<<126)**2
@functools.lru_cache(8192)
def base(n,extra=()):
 p=[1]
 for h in F[:n]+extra:
  p=[a-b for a,b in zip([0]*h+p,p+[0]*h)]
 return p
def extensions(span,r,cap,minimum=1):
 if r:
  for i in range(minimum,min(cap,span//r)+1):
   for rest in extensions(span-i,r-1,cap//i,i):yield(i,*rest)
 else:yield ()
def terms(n,r,limit):
 p=base(n)
 z=value(p)
 span=256-len(p)
 rows=[]
 for extra in extensions(span,r,limit):
  f=z
  for i in extra:f=f*(W[i]-S)>>700
  for j in range(span-sum(extra)+1):rows.append((f*W[j]>>700,extra,j))
 rows.sort()
 return rows
def nearest(tab,v,count):
 k=bisect.bisect_left(tab,(abs(v),))
 for i in range(count):
  for a in [k+i,k-1-i]:
   if 0<=a<len(tab):yield (*tab[a],1 if v>=0 else -1)
def apply(c,n,extra,k,s,limits):
 p=base(n,extra)
 for j,u in enumerate(p,k):
  if abs(c[j]+s*u)>limits[j]:return
 a=c[:]
 for j,u in enumerate(p,k):a[j]+=s*u
 return a
def solve(G,limits,n,r,end,width=100,step=28,first=500,limit=512):
 g=aim(G)
 beams=[(g,[0]*256,())]
 for i in range(r,end+1):
  tab=terms(n,i,limit)
  found=[]
  for v,c,seq in beams:
   if seq:found.append((v,c,seq))
   if abs(v)>tab[-1][0]*2:continue
   for h,p,k,m in nearest(tab,v,step if seq else first):
    t=v-m*h
    if abs(t)>=abs(v):continue
    a=apply(c,n,p,k,m,limits)
    if a is None:continue
    found.append((t,a,seq+((p,k,m),)))
  if not found:break
  beams=sorted(found,key=lambda z:abs(z[0]))[:width]
  print(n,i,len(found),log(gap(G,value(beams[0][1]))),beams[0][0]>0,flush=True)
 return [(gap(G,value(c)),q,c) for _,c,q in beams if q]
if __name__=='__main__':
 print(log(slack),math.log2(aim(slack))+126-math.log2(D))
 for n in range(30,44):print(n,round(math.log2(value(base(n)))+126-math.log2(D),2))
