from math import gcd,isqrt
from itertools import combinations_with_replacement,product

def scan(H=13):
 keys={}
 for k in combinations_with_replacement(range(11),4):
  w=sum(u*u for u in k)
  if 0<w<=100:keys.setdefault(w,[]).append(k)
 for n in product(range(-H,H+1),repeat=4):
  if gcd(*n)!=1:continue
  d=sum(u*u for u in n)
  for a in range(1,isqrt(d)+1):
   w=100*a*a//d
   if w not in keys or w*d!=100*a*a:continue
   for k in keys[w]:
    if sum(i*j for i,j in zip(n,k))!=a:continue
    num=tuple(100*(d*y-a*x) for x,y in zip(n,k));den=99*d
    if any((t<0 or 2*abs(t-den*y)>den) for t,y in zip(num,k)):continue
    yield k,n,tuple(round(x/den,5) for x in num),sum(2*abs(t-den*y)==den for t,y in zip(num,k))
if __name__=='__main__':
 for row in scan():
  print(row)
