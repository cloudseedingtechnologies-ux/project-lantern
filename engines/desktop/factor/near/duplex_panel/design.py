"""Offline interpolation design using integer differences and high-precision exponentials."""
from decimal import Decimal as D,getcontext
from math import log2
from itertools import product
getcontext().prec=200
F=[1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13,5,2,1,8,10,11,9,2,3,1,7]
def mul(p,n):return [x-y for x,y in zip([0]*n+p,p+[0]*n)]
def poly(fs):
 p=[1]
 for v in fs:p=mul(p,v)
 return p
W={j:[(D(j*k)/512).exp()for k in range(257)]for j in range(1,9)}
def val(p,j):return sum(x*w for x,w in zip(p,W[j]))
def layout(f,q,T,N,lim=256,order=16,extra=[7,11,13,3,9,4,5,7,3],report=False):
 b=[0]*lim
 g=[D(t)*val(N,j)/(1<<126)for t,j in zip(T,q)]
 p=poly(f)
 trace=[]
 for i in range(order):
  left=lim-len(p)
  if left<3:break
  u,v=q
  a,c=W[u][left],W[v][left]
  lu,lv=val(p,u),val(p,v)
  r,s=g[0]/lu,g[1]/lv
  y=(s-r)/(c-a)
  x=r-a*y
  l,h=round(x),round(y)
  if max(abs(l),abs(h))>4096:break
  for k,m in enumerate(p):b[k]+=l*m;b[k+left]+=h*m
  g[0]-=lu*(l+h*a);g[1]-=lv*(l+h*c)
  trace.append((l,h))
  delta=[round(log2(abs(z*(1<<126)/val(N,j))),1) if z else 0 for z,j in zip(g,q)]
  if report:print(i,l,h,delta,sum(map(abs,b)),max(map(abs,b)),flush=True)
  yield b[:],delta,trace[:]
  p=mul(p,extra[i%len(extra)])
if __name__=='__main__':
 for q in [(2,3),(2,4),(3,4)]:
  print(q)
  list(layout(F[:17],q,[1,1],[8]*256,report=True))
