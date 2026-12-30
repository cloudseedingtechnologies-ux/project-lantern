"""Integer certificate at read time. No true cold V or white-box oracle supplied."""
from packet import *
from math import isqrt
import itertools
from fractions import Fraction
def ceildiv(x,y):return -((-x)//y)
def root(x):
 a=isqrt(x);return a+int(a*a!=x)
def n2(v):return sum(a*a for a in v)
R=1<<96
P=1<<60
Q=1<<40
def expbox(x):
 # x is the nonnegative integer max-gap on grid 2^-70.
 check(x>=0)
 if x>=64<<70:return 0,1
 # degree 21 and 22 on [0,1/2], with directed recurrence
 L=U=a=b=R
 for j in range(1,23):
  den=j<<77
  a=a*x//den;b=ceildiv(b*x,den)
  if j%2:L-=b;U-=a
  else:
   if j!=22:L+=a
   U+=b
 L=max(0,L)
 for _ in range(7):
  L=L*L//R;U=ceildiv(U*U,R)
 return L>>36,ceildiv(U,1<<36)
def weights(k,q):
 x=q.astype(float)*Q
 check(np.isfinite(x).all() and (abs(x)<32*Q).all() and np.equal(x,np.rint(x)).all())
 scores=scaled(k).astype(object)@x.astype('i8').astype(object).T
 for row in scores.T:
  mx=max(row)
  lr=[expbox(int(mx-s)) for s in row]
  w=[a for a,b in lr];lo=sum(w);hi=sum(b for a,b in lr)
  check(lo>=P and all(0<=a<=b<=P+1 for a,b in lr))
  yield w,lo,hi
def charge(w,c):
 # Units S*P. Select any valid split. No approximate norm in acceptance.
 sp,row,leak=map(int,c)
 if not (sp or row or leak):return 0
 w=sorted(w);m=w[64]
 best=sum(abs(i-m) for i in w)*row+m*leak
 for j in (0,1,2,4,8,16,32,64):
  k=w[-j-1];v=w[:128-j]+[k]*j;l=sum(v)
  val=ceildiv(root((128*n2(v)-l*l)*128)*sp+l*leak,128)+(sum(w)-l)*row
  best=min(best,val)
 return best
def passes(M,z,E,t,lo,hi):
 # scale z to the same Q45 as M per unit mass, clearing its dyadic denominator
 check(0<lo<=hi and 0<t<1 and E>=0 and np.isfinite(z).all())
 zz=[float(a).as_integer_ratio() for a in z]
 g=max(d for a,d in zz)
 Z=[a*(g//d)*S for a,d in zz]
 if n2(Z)==0:return False
 b=t.denominator**2;c=t.numerator**2;a=b-c
 for d in (lo,hi):
  x=n2([a*g*i-b*d*j for i,j in zip(M,Z)])
  y=(a*g*E)**2
  H=b*c*d*d*n2(Z)-x-y
  if H<0 or H*H<4*x*y:return False
 return True
def propose(M,E,t,lo,hi):
 center=np.array(M,dtype=float)/(lo*S)
 if not np.isfinite(center).all() or n2(M)==0:return None
 # nominal first, then minimax correction for a ball about the nominal
 def ok(z):return passes(M,z,E,t,lo,hi)
 if ok(center):return center,0
 r=E/(n2(M)**.5)+(hi-lo)/lo
 if r<1:
  for a in (1-r*r,1-float(t)**2):
   z=center*a
   if ok(z):return z,1
 return None
def dot(w,A):
 return np.asarray(w,object)@A.astype(object)
states=np.array(list(itertools.product(range(4),repeat=4)))
order=np.argsort(states.sum(1),kind='stable')
states=states[order]
def route(store,k_hot,v_hot,q,t,policy='adjust',cap='clip'):
 t=Fraction(str(t))
 wt=list(weights(np.vstack([k_hot,store.k]),q))
 h=len(k_hot);w=np.array([r[0] for r in wt],object)
 hot=dot(w[:,:h],scaled(v_hot)<<15)
 W=w[:,h:].reshape(len(q),4,128)
 base=hot+W.sum(2)@np.array([p[0] for p in store.meta],object)
 def bound(a,c):
  if cap=='clip':return charge(a,c)
  sp,row,leak=map(int,c)
  return ceildiv(root((128*n2(a)-sum(a)**2)*128)*sp+sum(a)*leak,128)
 costs=np.array([[[bound(W[i,j].tolist(),c) for c in p[-1]] for j,p in enumerate(store.meta)] for i in range(len(q))],object)
 # Missing mass error for weights rounded down. True value norms <256.
 gaps=np.array([(hi-lo)*256*S for _,lo,hi in wt],object)
 tables=costs.transpose(1,2,0)[np.arange(4),states].sum(1)+gaps
 def pick(Y,s,margin):
  fac=float(t) if policy=='adjust' else float(t)/(1+float(t))
  ok=(states>=s).all(1)&(tables.astype(float)<=margin*fac*np.linalg.norm(Y.astype(float),axis=1)).all(1)
  return int(ok.argmax()) if ok.any() else len(states)-1
 idx=pick(base,0,.96)
 for stage in range(3):
  s=states[idx];Y=hot.copy()
  for j,l in enumerate(s):
   a=store.get(j,int(l))
   if l==3:a=scaled(val(a))<<15
   Y+=dot(W[:,j],a)
  out=[]
  for i,(_,lo,hi) in enumerate(wt):
   M=Y[i].tolist();E=tables[idx,i]
   choice=propose(M,E,t,lo,hi)
   if choice is None or (choice[1] and policy!='adjust'):break
   out.append(choice)
  if len(out)==len(q):return np.stack([x[0] for x in out]),s,stage,sum(x[1] for x in out)
  new=pick(Y,s,.95)
  idx=new if stage==0 and new!=idx else len(states)-1
 raise ValueError('No certificate. Defer to dense or abstain.')
