from pilot import *
import legacy as old
import itertools
# Reprice V64 on its actual discrete choices using the same design as V65.
states=np.array(list(itertools.product(range(6),repeat=4)))
def trial(label,k,v,q):
 parts=old.seal(k,v)
 z=q.astype(float)@k.astype(float).T
 w=np.exp(z-z.max(1)[:,None]);w/=w.sum(1)[:,None]
 hot=w[:,:4]@v[:4]+w[:,516:]@v[516:]
 base=hot.copy();cost=[];C=[];Y=[]
 for j in range(4):
  h,key0,*planes=parts[1+7*j:8+7*j]
  top,n=struct.unpack_from('<BB',h)
  exc=None if n==255 else [struct.unpack_from('<HB',h,786+3*i) for i in range(n)]
  d=np.frombuffer(h,'<f8',80,26);m=d[:64];lut=d[64:]
  i=4+128*j; W=w[:,i:i+128];base+=W.sum(1)[:,None]*m
  code=np.zeros((128,64),int);y=[];caps=[];p=[len(h)+len(key0)]
  for l,t in enumerate(old.lev):
   if l:
    b=planes[l-1];p.append(p[-1]+len(b))
    if b:
     for a,bit in enumerate(np.unpackbits(np.frombuffer(b,'u1')).reshape(-1,128,64)):
      code|=bit.astype(int)<<(15-int(old.lev[l-1])-a)
   a=old.decode(code,t,m,top,lut,exc)
   E=v[i:i+128]-a;G=E.T@E
   caps.append([np.linalg.norm(G@G)**.25,norm(E).max(),norm(E.sum(0))])
   y.append(W@a)
  C.append(bound(W,np.array(caps),True));Y.append(y);cost.append(p)
 cost=np.array(cost)[np.arange(4),states].sum(1)
 blocks=(((np.array([832+len(parts[2+j*7])+np.cumsum([0]+list(map(len,parts[3+7*j:8+7*j]))) for j in range(4)])+4095)//4096)[np.arange(4),states]).sum(1)
 bounds=np.array(C).transpose(0,2,1)[np.arange(4),states].sum(1)
 for t in [.05,.10,.15]:
  for sector in (0,1,2,3):
   charge=blocks if sector!=2 else 13+((old.lev[states]+3)//4).sum(1)
   if sector==2:check(all(len(parts[2+j*7])==12352 and not parts[7+j*7] for j in range(4)))
   if sector==3:
    from stripe import membership
    bits=membership(old.lev[states].ravel()).reshape(-1,4,4)
    charge=13+np.array([int(i).bit_count() for i in np.bitwise_or.reduce(bits.diagonal(axis1=1,axis2=2),axis=1)])
   s=np.zeros(4,int);y=base
   for step in range(3):
    valid=(states>=s).all(1)&(bounds<=t*norm(y)*(.96 if step==0 else .95)).all(1)
    a=np.argmin(np.where(valid,cost+sector*charge*1000000,10**10)) if step<2 else -1
    s=states[a];y=hot+np.array(Y)[np.arange(4),s].sum(0)
    if (bounds[a]<=t*norm(y)).all():break
   check((bounds[a]<=t*norm(y)).all())
   yield label,t,sector,len(parts[0])+cost[a],charge[a],step
with open('control.csv','w') as f:
 wr=csv.writer(f);wr.writerow(['label','tau','sector','bytes','blocks','steps'])
 for row in samples():wr.writerows(trial(*row))
