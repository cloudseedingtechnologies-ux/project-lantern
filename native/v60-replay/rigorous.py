from load import data
from extra import audit,F,dec
from joint import run
from lab import bf,check
import numpy as np,math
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
for precision in (16,32):
 for label,K,V,Q in data():
  if precision==16:K,V=bf(K),bf(V)
  K,V=K.astype(float),V.astype(float)
  for i,q in enumerate(Q.astype(float)):
   k,v=K[:544+i],V[:544+i]
   iv=[ref(k,v,x) for x in q]
   for bits in [8,10,12,14]:
    for t in [.1,.15]:
     for ratio in [.9,.78,.65]:
      row,y,u,st=run(k,v,q,bits,128,t,precision,ratio)
      for out,a,b in zip(y,iv,u):
       audit(out,a,b,t)
       if row[2]:
        check(sum(max(abs(F(float(x))-l),abs(F(float(x))-h))**2 for x,(l,h) in zip(out,a))<=F(float(b))**2)
      print(precision,label,i,bits,t,*row,'levels',*st,ratio)
