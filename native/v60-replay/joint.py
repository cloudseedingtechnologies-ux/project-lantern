"""FP64 simulation. Target is the stored input passed in, with 8-14 bit keys."""
from load import data
from lab import *
from collections import defaultdict
def run(K,V,Q,bits_k,B,tau,precision,ratio=.9):
 n,d=K.shape;h=len(Q);p=(n-32)//B;end=p*B+4
 k=K[4:end].reshape(p,B,d);v=V[4:end].reshape(p,B,d)
 mu=k.mean(1);r=k-mu[:,None]
 scale=2**np.ceil(np.log2(np.maximum(abs(r).max(1),2.**-100)))
 if bits_k==32:
  kh=k
 else:
  bins=2**bits_k
  kh=mu[:,None]+scale[:,None]*((np.clip(np.floor((1+r/scale[:,None])*bins/2),0,bins-1)+.5)*2/bins-1)
 # seal-time scalar per token, upper round to FP16
 def up(x):return np.nextafter(x.astype(np.float16),np.float16(np.inf)).astype(float)
 err=up(norm(k-kh)) if bits_k!=32 else np.zeros((p,B));rv=up(norm(v-v.mean(1,keepdims=True)))
 eta=norm(Q)[:,None,None]*err
 z=np.hstack((Q@K[:4].T,Q@kh.reshape(-1,d).T,Q@K[end:].T));w=soft(z)
 mass=w[:,4:end].reshape(h,p,B)
 lo=1-(mass*(-np.expm1(-eta))).sum((1,2))
 change=mass*np.expm1(eta)
 A,cap=seal(V,B)
 C=weights(w,B,p,cap)[0]
 hot=w[:,:4]@V[:4]+w[:,end:]@V[end:]
 def approx(st):return hot+w[:,4:end]@A[np.arange(p),st].reshape(-1,d)
 def charge(y):
  a=change.sum(2)*norm(v.mean(1)[None]-y[:,None,:])
  return (a.sum(1)+(change*rv).sum((1,2)))
 y0=approx(np.zeros(p,int));budget=ratio*tau*norm(y0)*lo-charge(y0)
 st=greedy(C,np.maximum(budget,0))
 y=approx(st);bound=(get(C,st)+charge(y))/lo
 true=soft(Q@K.T)@V
 check(norm(true-y)<=bound+1e-9)
 ok=bound<=norm(y)*tau/(1+tau)
 # FP32 originals require 32 bits for exact pages
 # logical value payload plus page metadata, include exponent bytes
 size=np.array([0,2,4,8,precision])
 cost=(precision//4)*(n-p*B)*d+p*(8*d+104)+int(size[st].sum())*B*d//8+int(((st>0)&(st<4)).sum())*d
 if bits_k!=32:cost+=p*(9*d+4*B)
 cost+=p*B*d*bits_k//8
 if not ok.all():
  cost+=int((st<4).sum())*B*d*(precision//8)
  if bits_k!=32:cost+=p*B*d*(precision//8)
 else:check(norm(true-y)<=tau*norm(true)+1e-9)
 return [cost,(precision//4)*n*d,int(ok.all()),len(ok),int(ok.sum())],(y if ok.all() else true),(bound if ok.all() else np.zeros(h)),st
