from lab import *
import decimal as dec
from fractions import Fraction as F
def exact():
 # Scalar exhaustive independent check of two residual bounds and nested code prefixes
 ct=0
 for V in itertools.product(range(-2,3),repeat=4):
  m=F(sum(V),4);e=[x-m for x in V];k=max(map(abs,e))*sum(map(abs,e))
  for W in itertools.product(range(3),repeat=4):
   p=F(sum(W),4);y=sum(x*w for x,w in zip(e,W))
   if y*y>k*sum((w-p)**2 for w in W) or abs(y)>max(map(abs,e))*sum(abs(w-sorted(W)[1]) for w in W):raise ValueError()
   ct+=1
 print('fraction cases',ct)
 for x in range(256):
  check((((x>>6)<<2)|((x>>4)&3))<<4|(x&15)==x)
def ref(K,V,q):
 # true logits exact dyadic, decimal exp ±1 neighboring Decimal, then integer grid
 dot=[sum(F(float(a))*F(float(b)) for a,b in zip(row,q)) for row in K]
 S=10**50;T=1<<max(F(float(a)).denominator.bit_length()-1 for a in V.flat)
 ints=[[int(F(float(a))*T) for a in row] for row in V]
 with dec.localcontext() as ctx:
  ctx.prec=220
  E=[]
  for z in dot:
   u=z-max(dot);v=dec.Decimal(u.numerator)/dec.Decimal(u.denominator)
   check(F(v)==u)
   w=v.exp()
   E.append((math.floor(F(w.next_minus())*S),math.ceil(F(w.next_plus())*S)))
 lo,hi=map(sum,zip(*E))
 out=[]
 for vals in zip(*ints):
  a=sum(min(x*l,x*h) for x,(l,h) in zip(vals,E))
  b=sum(max(x*l,x*h) for x,(l,h) in zip(vals,E))
  out.append((F(a,T*(lo if a<0 else hi)),F(b,T*(hi if b<0 else lo))))
 return out
def audit(out,iv,b,t):
 err=sum(max(abs(F(float(x))-l),abs(F(float(x))-h))**2 for x,(l,h) in zip(out,iv))
 den=sum(0 if l<=0<=h else min(l*l,h*h) for l,h in iv)
 check(err<=den*F(str(t))**2)
 check(err<=(F(float(b))+F(1,10**10))**2)
def projection(out,Y,b,W):
 z=out@W.T;true=Y@W.T
 i=z.argmax(1);ok=np.arange(len(W))[None,:]!=i[:,None]
 gap=z.max(1)[:,None]-z
 a=norm(W[i,None]-W)*b[:,None]
 base=2*norm(W).max()*b[:,None]
 pass1=((gap>a)|~ok).all(1);pass0=((gap>base)|~ok).all(1)
 check(~pass1|(i==true.argmax(1)));check(~pass0|pass1)
 return np.array([len(i),pass0.sum(),pass1.sum(),(i==true.argmax(1)).sum()])
def temp(K,V,Q,B,theta):
 # reuse exact old probabilities within page, correct mean logit. floor all modified logits via TV
 A=K[4:68].reshape(-1,B,64)
 R=A-A.mean(1,keepdims=True)
 X,Y=Q
 Z=Y@K.T;P=soft(Z);target=P@V
 z=Z.copy();z[:,4:68]=X@K[4:68].T+np.repeat((Y-X)@A.mean(1).T,B,1)
 v=soft(z)@V;rad=norm(V-V.mean(0)).max()
 delta=norm(Y-X)[:,None]*norm(R).max(1)
 b=2*rad*np.tanh(delta.max(1)/2)
 check(norm(v-target)<=b+1e-10)
 return int((b<=theta*norm(v)/(1+theta)).sum())
def rot(x,sign=1):
 a=sign*100000**(-np.arange(0,64,2)/64)
 u,v=x[:,:32],x[:,32:];return np.hstack([u*np.cos(a)-v*np.sin(a),u*np.sin(a)+v*np.cos(a)])
if __name__=='__main__':
 exact()
 rng=np.random.default_rng(9136);W=rng.normal(size=(512,64))
 count=0;proj=np.zeros(4,int);temporal=np.zeros(4,int)
 for tag,K,V,Q in traces():
  # temporal reuse of pages 4:68 only, exact new hot tokens
  X=Q[0]
  for i,y in enumerate([Q[1],X,X+.000001,rot(X)]):temporal[i]+=temp(K,V,np.stack([X,y]),32,.1)
  for s,q in enumerate(Q):
   n=96+s;iv=[ref(K[:n],V[:n],x) for x in q]
   for B in [16,32,64]:
    for t in [.05,.1,.2]:
     a=[];evaluate(K[:n],V[:n],q,B,t,tag,output=a)
     _,_,_,out,b,Y,st=a[0]
     for x,y,r in zip(out,iv,b):audit(x,y,r,t);count+=1
     proj+=projection(out,Y,b+1e-10,W)
 print('real interval checked head configurations',count,'synthetic readout n,global,pair,actual',proj,'temporal actual,identity,tiny,rotated',temporal)
 print('pair tight example',projection(np.array([[1.,0.]]),np.array([[1.,.05]]),np.array([.1]),np.array([[1.,100.],[0.,100.]])))
