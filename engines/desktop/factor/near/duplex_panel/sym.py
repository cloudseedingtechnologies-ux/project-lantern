"""Symmetric and antisymmetric basis constructions for six simultaneous ticks."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from three import *
from math import isqrt
@lru_cache(None)
def mat(K,u,v,pm):
 xx=[]
 for i in range(0,K//5+1,2):
  for j in range(K//3,K//2,2):
   a,b,c,d=[float(W[q][k]+pm*W[q][K-k]) for q in [u,v] for k in [i,j]]
   den=a*d-b*c
   if den:xx.append((d/den,-b/den,-c/den,a/den,i,j,a,b,c,d))
 return xx
def symmetric(qs,N,anchor,middle,extra=OFF,fs=F[:16],amp=(1,1),lim=257,order=11,sign=1):
 u,v=qs
 coef=[D(a)*val(N,q)/(1<<126)for a,q in zip(amp,qs)]
 b=[0]*lim;trace=[]
 for j in range(order+1):
  p,d=source(tuple(fs+extra[:j]),lim,0)
  K=lim-len(p)
  pm=sign*(-1)**(len(fs)+j)
  if j==0:part=[(anchor,middle),(pm*anchor,K-middle)]
  else:part=[]
  w,z=[float(t/d[q]-sum(a*W[q][k]for a,k in part))for q,t in zip(qs,coef)]
  best=None
  for h,l,r,a,e,f,A,B,C,D0 in mat(K,u,v,pm):
   x=round(h*w+l*z);y=round(r*w+a*z)
   loss=abs(w-x*A-y*B)+abs(z-x*C-y*D0)
   score=(loss+1e-8)*(1+.05*(abs(x)+abs(y)))
   t=(score,((x,e),(pm*x,K-e),(y,f),(pm*y,K-f)))
   if best is None or t<best:best=t
  part+=list(best[1]);trace.append(part)
  for a,k in part:
   for i,x in enumerate(p,k):b[i]+=a*x
   coef[0]-=a*W[u][k]*d[u];coef[1]-=a*W[v][k]*d[v]
  digits=[round(log2(abs(t*(1<<126)/val(N,q))),2)if t else 0 for q,t in zip(qs,coef)]
  yield b[:],digits,trace[:]
if __name__=='__main__':
 for i in (16,15):
  for z in [-40,-160]:
   print(i,z,flush=True)
   for b,d,t in symmetric((2,3),[8]*257,z,36,fs=F[:i],sign=(-1)**i):
    print(len(t),d,round(float(val(b,1)*(1<<126)/val([8]*257,1)),6),max(map(abs,b)),sum((abs(x)+127)//128 for x in b))
