"""Exact all-outcome comparisons when the tail denominator is known."""
from fractions import Fraction as F
from itertools import product
from wire import check
def experiment(w,v,p,c):
 T=sum(w);Z=1+T
 y=sum(a*b for a,b in zip(w,v))/Z
 r=F();s=F();b=F();m=F()
 for i,j in product(range(len(w)),repeat=2):
  a=p[i]*p[j]
  mass=(w[i]/p[i]+w[j]/p[j])/2
  num=(w[i]*v[i]/p[i]+w[j]*v[j]/p[j])/2
  ratio=num/(1+mass)
  est=(num+c*(T-mass))/Z
  b+=a*ratio;m+=a*est
  r+=a*(ratio-y)**2;s+=a*(est-y)**2
 check(m==y)
 return y,b,m,r,s
w=[F(1),F(3)];v=[F(0),F(1)];p=[F(1,2)]*2
for c in [F(0),F(1,2),F(1),F(3,2),F(-1)]:
 print(c,*experiment(w,v,p,c))
check(experiment(w,v,p,F(3,2))[-1]==0)
k=wins=ties=0
for a,b,d in product(range(1,6),repeat=3):
 for v in product([F(-1),F(0),F(1)],repeat=3):
  w=list(map(F,(a,b,d)));p=[F(1,3)]*3
  y,_,_,r,s=experiment(w,v,p,sum(v)/3)
  k+=1;wins+=int(s<r);ties+=int(s==r)
print('centroid wins ties losses vs ratio',wins,ties,k-wins-ties)
