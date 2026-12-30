"""Diagnostics in float64, validated against exact stored-data attention separately."""
import numpy as np,itertools,json,math,time
from vdata import traces
norm=lambda a: np.linalg.norm(a,axis=-1)
bits=np.array([0,2,4,8,16])
def check(x):
 if not np.all(x): raise ValueError('failed check')
def bf(x):return (np.asarray(x,np.float32).view(np.uint32)&0xffff0000).view(np.float32).astype(float)
def soft(z):
 a=np.exp(z-z.max(-1,keepdims=True));return a/a.sum(-1,keepdims=True)
def seal(V,B):
 n,d=V.shape;p=(n-32)//B;end=4+B*p
 a=V[4:end].reshape(p,B,d)
 mu=a.mean(1,keepdims=True)
 r=a-mu
 # Symmetric power-of-two scale per channel so every prefix is dyadic
 scale=2.**np.ceil(np.log2(np.maximum(np.max(abs(r),1,keepdims=True),2**-100)))
 code=np.clip(np.floor(128*(1+r/scale)),0,255).astype(np.uint8)
 levels=[];caps=[]
 for l in bits[:-1]:
  x=(code>>(8-int(l))).astype(float)
  v=mu+(x-x.mean(1,keepdims=True))*scale*(2.**(1-int(l)))
  e=a-v
  check(abs(e.sum(1))<1e-9)
  g=e@e.transpose(0,2,1)
  k=np.sqrt(np.max(abs(g).sum(-1),-1))
  fro=norm(e.reshape(p,-1));radius=norm(e).max(1)
  caps.append(np.stack([k,fro,radius],1));levels.append(v)
 return np.stack(levels+[a],1),np.stack(caps,1)
def weights(P,B,p,caps):
 w=P[:,4:4+B*p].reshape(len(P),p,B)
 s=norm(w-w.mean(-1,keepdims=True))
 mad=abs(w-np.median(w,-1,keepdims=True)).sum(-1)
 k,f,r=caps.transpose(2,0,1)
 scatter=s[:,:,None]*f
 rad=w.sum(-1)[:,:,None]*r
 costs=np.minimum(s[:,:,None]*k,mad[:,:,None]*r)
 return [np.pad(x,((0,0),(0,0),(0,1))) for x in (costs,scatter,rad)]
def get(C,state):
 return C[:,np.arange(len(state)),state].sum(1)
def greedy(C,bud,allowed=(0,1,2,3,4),start=None):
 h,p,_=C.shape
 st=np.zeros(p,int) if start is None else start.copy()
 for i in range(4*p+1):
  old=C[:,np.arange(p),st]
  deficit=np.maximum(0,old.sum(1)-bud)
  if np.all(deficit<=1e-13):return st
  gain=np.minimum(old[:,:,None]-C,deficit[:,None,None])/np.maximum(bud[:,None,None],1e-14)
  gain=gain.sum(0)
  price=bits[None,:]-bits[st,None]
  gain=np.where((price>0)&np.isin(np.arange(5),allowed),gain/np.maximum(price,1),-np.inf)
  j,l=np.unravel_index(gain.argmax(),gain.shape)
  if gain[j,l]<=0: return np.full(p,4)
  st[j]=l
 raise ValueError('loop')
def evaluate(K,V,Q,B,tau,tag,oracle=False,output=None):
 n,d=K.shape;h=len(Q)
 A,caps=seal(V,B);p=len(A);end=4+B*p
 P=soft(Q@K.T);Y=P@V
 Cs=weights(P,B,p,caps);C=Cs[0]
 def y(st):
  return P[:,:4]@V[:4]+P[:,end:]@V[end:]+P[:,4:end]@A[np.arange(p),st].reshape(-1,d)
 z=np.zeros(p,int)
 # freeze guaranteed norm floor once for all routes
 floor=np.maximum(0,norm(y(z))-get(C,z))
 bud=tau*floor
 raw={}
 for name,c in zip(['joint','fro','radius'],Cs):
  raw[name]=greedy(c,bud)
 raw['binary']=greedy(C,bud,(0,4))
 solo=np.array([greedy(C[i:i+1],bud[i:i+1]) for i in range(h)])
 raw['union']=solo.max(0)
 # A higher level may have a worse bound, so allow an earlier prefix for each head.
 Cbest=np.minimum.accumulate(C,axis=2)
 raw['share']=greedy(Cbest,bud)
 if oracle:
  states=np.array(list(itertools.product(range(5),repeat=p)))
  val=np.stack([Cbest[:,j,states[:,j]] for j in range(p)]).sum(0)
  ok=(val<=bud[:,None]+1e-13).all(0)
  cost=bits[states].sum(1)
  raw['oracle']=states[np.where(ok,cost,10**9).argmin()]
 dense=4*n*d
 row=dict(tag=tag,h=h,B=B,n=n,d=d,tau=tau,p=p,dense=dense,zero_floor=int((floor==0).sum()))
 # plan reads all keys, hot V and per-page FP32 means, 12 caps and 8 byte tag.
 # channel exponent bytes only when a partial precision is used.
 for name,st in raw.items():
  mat=np.array([np.argmin(np.where(np.arange(5)[None,:]<=st[:,None],c,np.inf),axis=1) for c in C])
  out=np.stack([y(m)[i] for i,m in enumerate(mat)])
  b=np.array([get(C,m)[i] for i,m in enumerate(mat)])
  check(norm(out-Y)<=b+1e-9);check(b<=tau*norm(Y)+1e-9)
  if name=='share' and output is not None:output.append((tag,tau,B,out,b,Y,st))
  row[name]=int(bits[st].sum())
  row[name+'_bytes']=int(2*n*d+2*(n-p*B)*d+p*(4*d+56)+(B*d//8)*bits[st].sum()+d*((st>0)&(st<4)).sum())
  if name=='share':
   row['levels']=st.tolist();row['max_rel']=float(np.max(norm(out-Y)/np.maximum(norm(Y),1e-30)))
   row['all_exact']=bool((st==4).all())
 if oracle:check(row['oracle']<=min(row['union'],row['share']))
 return row
def synthetic(seed,N):
 rng=np.random.default_rng(seed)
 for i in range(N):
  B=(16,32,64)[i%3];d=(64,128)[i//3%2];n=(256,512,1024)[i//6%3]+32
  kind=i//18%4;h=(1,3,4)[(i+i//18)%3]
  K=rng.normal(size=(n,d));V=rng.normal(size=(n,d))
  Q=rng.normal(size=(h,d))/np.sqrt(d)
  if kind==0:V+=rng.normal(size=d)*1.5
  if kind==1:K[0]=Q.sum(0)*11
  if kind==2:Q*=3
  if kind==3:V=K+.2*V
  yield str(i)+'_'+['offset','sink','diffuse','coupled'][kind],bf(K),bf(V),Q,B
if __name__=='__main__':
 rows=[];outputs=[]
 for tag,K,V,Q in traces():
  for step,q in enumerate(Q):
   for B in [16,32,64]:
    for tau in [.05,.1,.2]:
     rows.append(evaluate(K[:96+step],V[:96+step],q,B,tau,tag+'_'+str(step),True,outputs))
 for seed in [135,9135]:
  for tag,K,V,Q,B in synthetic(seed,72):
   for tau in [.05,.1,.2]:
    rows.append(evaluate(K,V,Q,B,tau,str(seed)+'_'+tag,False))
 with open('ledger.json','w') as f:json.dump(rows,f,allow_nan=False)
 for prefix in ['smol','gpt','135_','9135_']:
  for t in [.05,.1,.2]:
   r=[v for v in rows if v['tag'].startswith(prefix) and v['tau']==t]
   print(prefix,t,len(r),{k:round(sum(v[k+'_bytes'] for v in r)/sum(v['dense'] for v in r),4) for k in ['radius','fro','binary','union','share','oracle'] if k in r[0]},'wins',sum(v['share_bytes']<v['dense'] for v in r))
