"""Post-receipt audit. Exact finite Hermite row tests, basis shears and state counts."""
from math import factorial,gcd,lcm,comb
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import json
def check(value):
 if not value:raise ArithmeticError("check failed")
def conv(x,y):
 out=[0]*(len(x)+len(y)-1)
 for i,a in enumerate(x):
  for j,b in enumerate(y):out[i+j]+=a*b
 return out
def val(c,a):
 r=0
 for x in reversed(c):r=r*a+x
 return r
def div(c,a):
 ans=[c[-1]]
 for x in c[-2:0:-1]:ans.append(a*ans[-1]+x)
 return ans[::-1]
@lru_cache(None)
def poly(d,p):
 coeff=[1]
 for j in range(d+1):
  for _ in range(p):coeff=conv(coeff,[-j,1])
 return coeff
def rad(c,d,roots=()):
 D=lcm(*range(1,len(c)+1))
 v=[0]+[x*(D//(j+1))for j,x in enumerate(c)]
 r=[val(v,j)for j in (*range(d+1),*roots)]
 return F(max(r)-min(r))/(2*D)
@lru_cache(None)
def raw(d,p,i,extra):
 c=poly(d,p)
 if extra:
  for _ in range(i):c=conv(c,[-d//2,1])
 else:c=div(c,i)
 return c
@lru_cache(None)
def moments(d,p,i,extra):
 c=raw(d,p,i,extra)
 m=p-int(not extra);n=len(c)-1
 order=[0]*(n+1)
 for j in range(d+1):
  y=c[:]
  for h in range(n+1):
   order[h]=gcd(order[h],val(y,j)); y=div(y,j)
 if any(order[:m]) or not order[m]:raise ArithmeticError('multiplicity')
 return n,m,rad(c,d),[order[h]*factorial(h)//factorial(m)<<(64*(h-m))for h in range(m,n+1)]
@lru_cache(None)
def divisor(a,d,p,i,extra):
 n,m,R,c=moments(d,p,i,extra)
 D=0;u=1
 for v in c[::-1]:D=gcd(D,v*u);u*=a
 return D
@lru_cache(None)
def shape(i,h=3):
 c=[1];L=[1]
 for _ in range(h):
  c=conv(c,[-47,192,-16])
  L=conv(L,[529,0,-16])
 norm=val(c,i)
 Q=div(L,i-6)
 return rad(conv(c,raw(12,12,i,False)),12,[F(1,4),F(47,4)])/abs(norm),[F(q,norm)for q in Q]
C=1<<64
@lru_cache(maxsize=512)
def row(a,k,d,p,i,extra=False):
 n,m,R,c=moments(d,p,i,extra)
 den=(C-12)*factorial(m)*divisor(a,d,p,i,extra)
 coeff=(102<<592)if d==12 else 1<<296
 ell=(6*a).bit_length();mm=min(168,2*(820//ell))
 if d==6:lam=F(1,1<<4450)
 else:lam=F((2*coeff*C)<<((mm+1)*ell),((C-6)*factorial(mm))<<((mm+1)*k+(mm.bit_length()-1)))
 E=F(C*coeff*a**(n+1),den<<((m+1)*k))
 U=F(C*factorial(n)<<((n-m)*k),den)*lam
 return E*R+U,E,U,R

def rescue(a,k,i,h):
 # Replace a standard integer equation by itself plus integer multiples of
 # the first 2h auxiliary equations. The unscaled coefficientwise identity
 # is G_i L / L(i) = G_i + sum_j q_j W(u) (u-6)^j.
 _,A,U,_=row(a,k,12,12,i)
 area,qs=shape(i,h)
 value=A*area+U
 for j,q in enumerate(qs):
  _,b,u,r=row(a,k,12,12,j,True)
  z=round(q*A/b)
  # Use one anchor at the midpoint of the weighted primitive of the
  # shaped polynomial. At this anchor each residual error costs <=2r.
  value+=abs(b*z-q*A)*2*r+abs(z)*u
 return value

def qualifies(a,k):
 if any(row(a,k,6,4,i)[0]>=1 for i in range(7)):return None
 available=0
 for i in range(13):
  if row(a,k,12,12,i,True)[0]>=1:break
  available+=1
 missing=[];updates=[]
 for i in range(13):
  if row(a,k,12,12,i)[0]<1:continue
  h=min(available//2,3)
  if h and rescue(a,k,i,h)<1:updates.append([i,h])
  else:missing.append(i)
  if len(missing)>available:return None
 # Make room for every modified equation's auxiliary sources by omitting
 # further standard rows. This is harmless even for an already passing row.
 for i in range(13):
  if len(missing)>=available:break
  if i not in missing:
   missing.append(i);updates=[r for r in updates if r[0]!=i]
 return sorted(missing),updates

def check_basis(a,k,p,omit,updates):
 check(1<=a<=255 and a%2==1 and 64<=k<=149 and a <= (1<<(k-64)) and p==12)
 check(len(set(omit))==len(omit) and all(0<=i<=12 for i in omit))
 changed=dict(updates)
 check(len(changed)==len(updates) and all(i not in omit and 0<=i<=12 and 1<=h<=3 and 2*h<=len(omit) for i,h in updates))
 # Reversing the integer row additions leaves the usual full-rank basis.
 # A separate check on the unscaled unsheared matrix is performed modulo
 # a prime. Nonzero rational rescalings and determinant-one shears preserve rank.
 for d,m,skipped in [(6,4,[]),(12,p,omit)]:
  basis=[(i,False)for i in range(d+1) if i not in skipped]+[(j,True)for j in range(len(skipped))]
  check(len(basis)==d+1)
  mat=[]
  for i,extra in basis:
   if d==12 and not extra and i in changed:v=rescue(a,k,i,changed[i])
   else:v=row(a,k,d,m,i,extra)[0]
   check(0<v<1)
   mat.append(modular_row(d,m,i,extra,a,k))
  check(nonsingular(mat))
 return a<<(149-k)

P=1000000007
@lru_cache(None)
def derivatives(d,m,i,e):
 # G^(r)(j), ordered from constant through highest derivative.
 coeff=raw(d,m,i,e); cols=[]
 for _ in coeff:
  cols.append([val(coeff,j)%P for j in range(d+1)])
  coeff=[r*b%P for r,b in enumerate(coeff)if r]
 return list(zip(*cols))
def modular_row(d,m,i,e,a,k):
 t=a*pow(2,-k,P)%P
 out=[]
 for col in derivatives(d,m,i,e):
  v=0
  for b in col:v=(t*v+b)%P
  out.append(v)
 return out
def nonsingular(rows):
 for i in range(len(rows)):
  j=next((r for r in range(i,len(rows))if rows[r][i]),None)
  if j is None:return False
  rows[i],rows[j]=rows[j],rows[i]
  v=pow(rows[i][i],-1,P)
  for j in range(i+1,len(rows)):
   q=rows[j][i]*v%P
   rows[j]=[(y-q*x)%P for x,y in zip(rows[i],rows[j])]
 return True

def count_states():
 # Recurrence for Eulerian polynomials, independent realization of the
 # seven-slope weighted shell count and the extra-row mass polynomial.
 E=[1]
 for n in range(1,65):
  T=[0]*(n+1)
  for i,v in enumerate(E):
   T[i]+=v*i;T[i+1]+=v*(n-i)
  E=T
 g=h=[1]
 for _ in range(7):g=conv(g,E)
 for w,L in ((4,147),(5,84)):
  f=[comb(w,k)for k in range(1,w+1)];f[0]+=1
  for _ in range(L):h=conv(h,f)[:309]
 def total(k,p):
  w=[comb(p-k+7,7-j)for j in range(8)]
  # Recurrence over i for consecutive binomials.
  b=[comb(k+448,448+j)for j in range(8)]
  answer=0
  for i,c in enumerate(g):
   answer+=c*sum(x*y for x,y in zip(w,b))
   b=[x*(k-i-j)//(k-i+448)for j,x in enumerate(b)]
  return answer
 z=sum(h)*((1<<278)-(1<<160)+1)**448*(total(31919,32819)-total(16383,32819))
 check(1<<131079<z<1<<131080)
 return {'minimum_bits':(z-1).bit_length(),'whole_bytes':((z-1).bit_length()+7)//8,
         'multiple_of_16KiB_state_space_in_millionths_floor':(z*10**6)>>131072}

def digest(xs):return sha256(b''.join(n.to_bytes(19,'big')for n in sorted(xs))).hexdigest()
def main():
 data=Path(__file__).with_name('desktop_range.json').read_bytes()
 check(sha256(data).hexdigest()=='9a6caadc622b61c879d8bfe94988dc345ca07a5539a2a92ba7796da184ee503f')
 old=json.loads(data)
 base=set()
 for a,k,p,om in old['proofs']:base.add(check_basis(a,k,p,om,[]))
 check(len(base)==1452 and digest(base)==old['ticks_sha256'])
 gains={}
 for a in range(1,256,2):
  for k in range(149,85,-1):
   if a<<(149-k) in base:continue
   pair=qualifies(a,k)
   if pair is None:break # heuristic stopping rule, not monotonicity
   om,u=pair
   t=check_basis(a,k,12,om,u)
   check(t not in gains and t not in base)
   gains[t]=[a,k,om,u]
 final=base.union(gains)
 out={'original_positive':len(base),'added_positive':len(gains),'signed_ticks':len(final)*2+1,
      'first_missing':next(t for t in range(1,300)if t not in final),'positive_sha256':digest(final),
      'inequalities':20*len(final),'full_rank_matrices':2*len(final),'state':count_states(),
      'extra_schema':['positive_tick','odd','denominator_exponent','omitted_nodes','shaped_node_and_power'],
      'added':[[t,*gains[t]] for t in sorted(gains)]}
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
