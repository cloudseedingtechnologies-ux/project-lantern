from itertools import combinations_with_replacement
for v in combinations_with_replacement(range(5),4):
  n=sum(t*t for t in v)
  if not n: continue
  for k in combinations_with_replacement(range(11),4):
    kn=sum(t*t for t in k)
    if not kn or kn>=99: continue
    d=sum(a*b for a,b in zip(v,k))
    if 100*d*d!=99*n*kn: continue
    if all(2*abs(t*kn-s*d)<=d for t,s in zip(v,k)):
       print(v,k,kn,d,kn/d)
