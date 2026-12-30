"""Algebra checks for the posted image. All arithmetic rational."""
from fractions import Fraction as Q
from itertools import product
from wire import check
def weights():
 # Exact hot weight=1, value=0. Cold weights=(1,3), values=(0,1)
 w=(1,3);V=(0,1);Z=5;y=Q(3,5)
 proposals=((Q(1,2),Q(1,2)),(Q(1,4),Q(3,4)))
 def terms(p):
  for i,j in product(range(2),repeat=2):
   q=proposals[0];r=p(i)
   d=1+(w[i]/q[i]+w[j]/r[j])/2
   n=(w[i]*V[i]/q[i]+w[j]*V[j]/r[j])/2
   yield (q[i]*r[j],d,n)
 for name,p in [('fixed',lambda i:proposals[0]),('adaptive',lambda i:proposals[i])]:
  cases=list(terms(p))
  expect=lambda f:sum(a*f(d,n) for a,d,n in cases)
  check(expect(lambda d,n:d)==Z and expect(lambda d,n:n)==3)
  check(expect(lambda d,n:n/d)!=y)
  var=expect(lambda d,n:(d/Z-1)**2)
  check(var==(Q(2,25) if name=='fixed' else Q(3,50)))
  print(name,'E ratio',expect(lambda d,n:n/d),'target',y,'E delta squared',var)
 # No proposal support on already removed entries. Uniform by remaining count.
 # Two blocks with one and two survivors. Keeping both old equal masses is wrong
 # when blocked tokens continue to take their original share.
 check(3*Q(1,4)!=1)
def balls():
 n=0
 for t in [Q(1,20),Q(1,10),Q(3,20),Q(1,2)]:
  for j in range(101):
   r=t*j/100
   for sign in [-1,1]:
    y=1+sign*r;z=1-r*r
    check(abs(z-y)==r*y);n+=1
   # Mass interval, numerator ball +/- r. Test fixed-output endpoints
   for D in [Q(4,5),Q(6,5)]:
    for z in [1,1-r*r,Q(3,4)]:
     robust=abs(1-t*t-D*z)+(1-t*t)*r<=t*D*abs(z)
     check(robust==all(abs(D*z-u)<=t*u for u in [1-r,1+r]))
 print(n,'endpoint equalities and',n*3,'mass-ball equivalences')
if __name__=='__main__':weights();balls()
