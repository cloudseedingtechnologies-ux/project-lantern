"""Joint interpolation of two frequencies with one fixed interior shift."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from design import *
from functools import lru_cache
from math import ceil
OFF=[7,1,4,3,9,6,2,8,4,5,1,11,7]
@lru_cache(None)
def sysmat(k,j,h):
 a,b=j,h
 out=[]
 for x in range(0,k//3+1,3):
  for y in range(2*k//3,k+1,3):
   A=float(W[a][x]);B=float(W[a][y]);C=float(W[b][x]);D0=float(W[b][y])
   den=A*D0-B*C
   out.append((D0/den,-B/den,-C/den,A/den,x,y,A,B,C,D0))
 return out
@lru_cache(None)
def source(fs,n,s):
 p=poly(fs)
 if len(p)+s<=n:
  return p,{q:val(p,q)for q in range(1,9)}
def correct(r,s,K,j,h):
 best=None
 for d,b,c,a,i,k,A,B,C,D0 in sysmat(K,j,h):
  x=round(d*r+b*s);y=round(c*r+a*s)
  u=abs(r-x*A-y*B);v=abs(s-x*C-y*D0)
  score=(u+v+1e-7)*(1+.04*(abs(x)+abs(y)))
  t=(score,((x,i),(y,k)))
  if best is None or t<best:best=t
 return best[1]
def fit(qs,N,anchor,middle,extra=OFF,fs=F[:17],amp=(1,1),lim=256,order=9):
 u,v=qs
 coef=[D(a)*val(N,q)/(1<<126)for a,q in zip(amp,qs)]
 b=[0]*lim;trace=[]
 for j in range(order+1):
  p,d=source(tuple(fs+extra[:j]),lim,0)
  if j==0:part=[(anchor,middle)]
  else:part=[]
  w,z=[float(t/d[q]-sum(a*W[q][k]for a,k in part))for q,t in zip(qs,coef)]
  part+=list(correct(w,z,lim-len(p),u,v))
  trace.append(part)
  for a,k in part:
   for i,x in enumerate(p,k):b[i]+=a*x
   coef[0]-=a*W[u][k]*d[u];coef[1]-=a*W[v][k]*d[v]
  digits=[round(log2(abs(t*(1<<126)/val(N,q))),2)if t else 0 for q,t in zip(qs,coef)]
  yield b[:],digits,trace[:]
if __name__=='__main__':
 for z in [-40,-80,-120]:
  print(z)
  for b,d,t in fit((2,3),[8]*256,z,78):
   print(len(t),t[-1],d,round(float(val(b,1)*(1<<126)/val([8]*256,1)),6),sum(map(abs,b)),max(map(abs,b)),sum((abs(x)+127)//128 for x in b))
