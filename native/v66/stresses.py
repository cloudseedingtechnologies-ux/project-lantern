"""Post-design query shifts on the archived K,V, plus an exact cancellation witness."""
from native_test import *
def fuzz():
 rng=np.random.default_rng(666670)
 count=0
 with open('shift.csv','w') as f:
  wr=csv.writer(f);wr.writerow("label heads variant status blocks maxrelative".split())
  for l,k,v,q in samples():
   b=seal(k[4:516],v[4:516])
   d=rng.normal(size=q.shape);d=d*np.linalg.norm(q,axis=1,keepdims=True)/np.linalg.norm(d,axis=1,keepdims=True)
   for label,x in [('zero',q*0),('cool',q*.25),('sharp',q*2.),('extreme',q*8.),('other',d)]:
    # Exact Q40 queries. Only input is rounded, and reference uses that same input.
    x=np.rint(x.astype(float)*Q)/Q;arr=args(k,v,x)
    check(abs(x).max()<32)
    st=call(b,1,arr,10);check(st in (0,1))
    if not st:
     refs=[ref(k.astype(float),v.astype(float),a) for a in x]
     check(np.max(np.abs(arr[-2]))<2**53)
     err=exact_err(arr[-2]/S,refs,.10);count+=len(q)
     wr.writerow([l,len(q),label,st,arr[-1][-1],round(err,10)])
    else:wr.writerow([l,len(q),label,st,23,''])
 print("checked shifted heads",count)
 # Generate zero output even with valid keys, every V page has paired values.
 l,k,v,q=next(samples());v=np.zeros_like(v);v[4:516:2]=1;v[5:516:2]=-1
 b=seal(k[4:516],v[4:516]);arr=args(k,v,q*0)
 check(call(b,1,arr,10)==1)
 print("exact cancellation abstains")
if __name__=='__main__':fuzz()
