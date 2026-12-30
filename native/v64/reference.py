import numpy as np,decimal as dec,math
from fractions import Fraction as F
from wire import check
def grid(a):
 scale=max(float(x).as_integer_ratio()[1] for x in np.asarray(a).flat)
 def row(r):return [int(float(x)*scale) for x in r]
 return scale,([row(r) for r in a] if a.ndim==2 else row(a))
def ref(K,V,q):
 sk,k=grid(K);sv,v=grid(V);sq,x=grid(q)
 z=[sum(u*y for u,y in zip(row,x)) for row in k]
 m=max(z);E=[];S=10**48
 with dec.localcontext() as ctx:
  ctx.prec=190
  for a in z:
   y=dec.Decimal(a-m)/dec.Decimal(sk*sq)
   check(F(y)==F(a-m,sk*sq))
   w=y.exp();E.append((math.floor(F(w.next_minus())*S),math.ceil(F(w.next_plus())*S)))
 lo,hi=map(sum,zip(*E));iv=[]
 for row in zip(*v):
  a=sum(min(x*l,x*h) for x,(l,h) in zip(row,E))
  b=sum(max(x*l,x*h) for x,(l,h) in zip(row,E))
  iv.append((F(a,sv*(lo if a<0 else hi)),F(b,sv*(hi if b<0 else lo))))
 return iv
