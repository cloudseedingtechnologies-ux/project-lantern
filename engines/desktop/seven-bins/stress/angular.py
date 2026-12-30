import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe import *
from math import comb
def trans(poly):
 n=len(poly)-1
 out=[0]*(n+1)
 for j,x in enumerate(poly):
  for i,c in enumerate(prod(B['power']([1,1],j),B['power']([1,-1],n-j))):
   out[i]+=x*c
 return out
p=[u[0] for u in B['coeffs']((3,)*13,0)]
if __name__=='__main__':
 print(trans(p))
 print(trans([64,1,64,1,64,1,64]))
 for k in [133,134,135,136,137]:
  X=B['pencil'](1<<(149-k),[3]*13)
  H=[1<<(151-6*(j%2)) for j in range(7)]
  for z in [1,2,3]:
   M=trans([6400*z*z*x+2*r for x,r in zip(prod(H,H),X)])
   print(k,z,[round(v/2**324,3) for v in M[::2]])
