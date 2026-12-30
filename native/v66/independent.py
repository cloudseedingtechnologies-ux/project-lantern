"""Sqrt-free independent mass certificate. Exact arithmetic on a rational grid."""
from fractions import Fraction as F
from itertools import product
def check(x):
 if not x:raise ArithmeticError('identity failed')
def fixed(M,L,U,t):
 return 2*(1-t*t)*M/((1+t)*L+(1-t)*U)
def solve():
 trials=accepted=rescues=mis=0
 for L,k,t,r in product([F(1,97),F(1),F(13,5)],(F(i,16) for i in range(16,65)),[F(i,20) for i in range(1,20)],[F(i,20) for i in range(21)]):
  M=F(5);E=M*r;U=L*k;A=U+L;B=U-L
  q=B/A;x=fixed(M,L,U,t)
  target=(r+q)/(1+r*q)
  check((t>=target)==(t*A>=B and E**2*(A-t*B)**2<=M**2*(t*A-B)**2))
  def passes(z):return z>0 and all(abs((1-t*t)*M-d*z)+(1-t*t)*E<=t*d*z for d in (L,U))
  check(passes(x)==(target<=t))
  if r<1:
   p=(M-E)/U;s=(M+E)/L
   z=2*(1-r*r)*M/(L*(1-r)+U*(1+r))
   check(fixed(M,L,U,target)==z==2*p*s/(p+s))
   check((s-z)/s==(z-p)/p==target)
  trials+=1
  if target<=t:
   accepted+=1;rescues+=int(not passes(M/L))
   # Stress coarse quantization. A proof for a real target cannot be used after casting.
   mis+=int(not passes(F(round(x*8),8)))
 print('exact grid',trials,'feasible',accepted,'rescued vs M/L',rescues,'Q3 needs recheck',mis)
if __name__=='__main__':solve()
