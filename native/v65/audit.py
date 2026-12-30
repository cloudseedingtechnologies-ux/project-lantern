"""White-box offline verifier. Rebuild from raw pages. No trust in pilot caps."""
from pilot import *
from math import isqrt
from reference import grid
import decimal as dec
S=10**48
def upper(x,k=1):
 x=F(x)
 n=-((-x.numerator*(1<<100)**(2**k))//x.denominator)
 for _ in range(k):
  a=isqrt(n);n=a+int(a*a!=n)
 return F(n,1<<100)
def normup(x):
 return upper(sum(F(i)**2 for i in x))
def logits(k,x):
 sk,a=grid(k);sq,b=grid(x)
 z=[sum(u*y for u,y in zip(row,b)) for row in a];m=max(z)
 lo=[];hi=[]
 with dec.localcontext() as ctx:
  ctx.prec=190
  for j in z:
   d=dec.Decimal(j-m)/dec.Decimal(sk*sq)
   check(F(d)==F(j-m,sk*sq))
   w=d.exp()
   lo.append(int(F(w.next_minus())*S));hi.append(-((-F(w.next_plus())*S)//1))
 return lo,sum(hi)
def summary(v,a):
 sv,x=grid(v);sa,y=grid(a);s=max(sv,sa)
 E=np.array(x,object)*(s//sv)-np.array(y,object)*(s//sa)
 G=E.T@E;H=G@G
 spec=upper(F(int((H*H).sum()),s**8),3)
 row=upper(F(int((E*E).sum(1).max()),s*s))
 leak=normup(E.sum(0))/s
 return sa,np.array(y,object),spec,row,leak
def charge(w,sp,row,leak):
 s=sorted(w);m=s[64]
 best=sum(abs(i-m) for i in w)*row+m*leak
 for j in [0,1,2,4,8,16,32,64]:
  r=[min(i,s[-j-1]) for i in w]
  l=sum(r);a=F(l,128)
  best=min(best,(sum(w)-l)*row+upper(sum(i*i for i in r)-a*l)*sp+a*leak)
 return best
def verify(N,z,E,t,lo,hi):
 # Convex in D, test endpoints. z is the actual returned binary64 vector.
 z=[F(float(i)) for i in z];c=1-t*t;zz=sum(i*i for i in z)
 return zz>0 and all((normup([c*n-d*x for n,x in zip(N,z)])+c*E)**2<=t*t*d*d*zz for d in [lo,hi])
def audit(sector=False):
 passed=total=0
 for label,k,v,q in samples():
  h=lambda x:raw(np.vstack((x[:4],x[516:]))).tobytes()
  pages=[h(k)+h(v)]+[seal(k[j:j+128],v[j:j+128]) for j in range(4,516,128)]
  reorder=lambda a:np.vstack((a[:4],a[516:],a[4:516])).astype(float)
  V=reorder(v);K=reorder(k);n=len(k)-512
  sup=max(normup(row) for row in V)
  sv,hot=grid(V[:n]);cache={}
  logs=[logits(K,x.astype(float)) for x in q]
  for t in [.05,.10,.15]:
   _,out,_,_,L,_=run(pages,q,t,1,1,sector)
   for z,(w,hi) in zip(out,logs):
    lo=sum(w);E=(hi-lo)*sup
    N=np.array(w[:n],object)@np.array(hot,object)*F(1,sv)
    for j,l in enumerate(L):
     if (j,l) not in cache:
      x=V[n+j*128:n+(j+1)*128]
      a=decode(pages[1+j][2:2+int(np.flatnonzero(levels==l)[0])],x.mean(0),np.frombuffer(pages[1+j][0],"<f4",16,768))
      cache[j,l]=summary(x,a)
     sa,y,*caps=cache[j,l];b=w[n+j*128:n+(j+1)*128]
     N+=np.array(b,object)@y*F(1,sa)
     E+=charge(b,*caps)
    total+=1
    ok=verify(N,z,E,F(str(t)),lo,hi)
    if not ok:print('abstain',label,t,l)
    passed+=int(ok)
 print('offline verified',passed,'of',total)
 check(passed==total==108)
 check(not verify([F(1)],[1.5],F(0),F(1,10),1,1))
 check(not verify([F(1)],[1.0],F(0),F(1,10),1,2))
 check(not verify([F(0)],[0.0],F(0),F(1,10),1,1))
if __name__=='__main__':audit();audit(True);audit(2);audit(3)
