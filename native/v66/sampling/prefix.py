"""Shared-prefix diagnostic. Incorporate exact mean plus per-coordinate bound."""
import numpy as np,csv
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from planes import pack,read,samples,seal,norm,check,decode
from pilot import bound, partial

def box(p,w,m,prefix):
 # Read prefix directly. Decode row endpoints by zero/one padding.
 lo=partial(p+[b'\0'*1024]*(8-prefix))
 hi=partial(p+[b'\xff'*1024]*(8-prefix))
 l=np.minimum(lo,hi);d=abs(hi-lo);target=m*len(w)-l.sum(0)
 check(np.all(target>=0) and np.all(target<=d.sum(0)))
 def go(ix):
  t=d[ix];take=np.clip(target-np.cumsum(t,axis=0)+t,0,t)
  return w@l+w[ix]@take
 ix=np.argsort(w)
 return go(ix),go(ix[::-1])

def run():
 rows=[]
 for label,k,v,q in samples():
  buf=pack([seal(k[i:i+128],v[i:i+128]) for i in range(4,516,128)])
  hk=np.vstack([k[:4],k[516:]]).astype(float)
  hv=np.vstack([v[:4],v[516:]]).astype(float)
  w=q.astype(float)@k.astype(float).T
  w=np.exp(w-w.max(1,keepdims=True));w/=w.sum(1)[:,None]
  y=w@v.astype(float)
  for prefix in range(1,9):
    pages,W,z=read(buf,list(range(prefix)),q,hk,hv)
    B=np.zeros(len(q));low=z.copy();high=z.copy()
    for j,(m,p) in enumerate(pages):
      caps=np.frombuffer(buf,'<f8',27,1024*j+512).reshape(9,3)
      c=np.vstack((caps,np.zeros(3)))
      B+=bound(W[:,j],c,True)[:,prefix+1]
      z+=W[:,j]@decode(p,m)
      for h in range(len(q)):
       l,u=box(p,W[h,j],m,prefix);low[h]+=l;high[h]+=u
    check(np.all(norm(y-z)<=B+1e-10))
    check(np.all(low<=y+1e-10) and np.all(y<=high+1e-10))
    ratio=norm(high-low)/norm(high+low)
    rows.append([label,prefix+17,max(B/norm(z)),max(norm(z-y)/norm(y)),max(ratio),max(np.minimum(ratio,B/norm(z)))])
 with open('prefix.csv','w',newline='') as f:
  wr=csv.writer(f);wr.writerow('label blocks cap_ratio actual_ratio box_ratio best_ratio'.split())
  for row in rows:wr.writerow([row[0],row[1],*['%.9g'%i for i in row[2:]]])
 for t in [.05,.1,.15]:
    stop=[[min(r[1] for r in rows if r[0]==lab and r[col]<=t) for lab in sorted({r[0] for r in rows})] for col in (2,4,5)]
    print(t,*map(sum,stop))
if __name__=='__main__':run()
