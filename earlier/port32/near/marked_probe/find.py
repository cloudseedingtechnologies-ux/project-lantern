"""Exploration only. Reuse Lens32 witness and finite-difference factors."""
import sys,math
sys.path.insert(0,'../lens_audit')
from lens_edge import witness
from explore import *
rows=witness(1)
co=[sum(row[1]for row in rows[8*i:8*i+8])for i in range(256)]
V=sum(c*w for c,w in zip(co,W))<<126
ps=basis(factors(13))
Z=sum(c*w for c,w in zip(ps[40][0],W))<<126
x=D**2-99*(V-D)**2+2*D*(V-D)-198*Z**2
target=math.isqrt(x//99)>>126
def y(index,end):
 p,v=ps[30]
 base=round(target/v[index])
 delta=target-base*v[index]
 c=[0]*256
 for i,z in enumerate(p):c[i+index]=base*z
 hist=[]
 for j in range(30,end+1):
  p,v=ps[j]
  b,a,m=correction(v,delta)
  for i,z in enumerate(p):c[i+a]+=z*m;c[i+b]-=z*m
  delta-=m*(v[a]-v[b])
  hist.append((a,b,m))
 return c,hist
def score(c):return x-99*(sum(u*w for u,w in zip(c,W))<<126)**2
def explore():
 for index in range(0,len(ps[30][1])):
  c,hist=y(index,38)
  if max(map(abs,c))>1024:continue
  for j in range(38,42):
   p,v=ps[j]
   best=[]
   for a in range(len(v)):
    for b in range(len(v)):
     d=c.copy()
     for i,z in enumerate(p):d[i+a]+=z;d[i+b]-=z
     if max(map(abs,d))>1024: continue
     w=score(d)
     if abs(w)<<226 < D*D:
      if not best:best.append((a,b,w))
      elif w*best[0][2]<0:
       print(index,hist,j,best[0][:2],(a,b),max(map(abs,c)))
       print('residual in 2^-226 units', (best[0][2]<<226)/(D*D), (w<<226)/(D*D))
       return
if __name__=='__main__':explore()
