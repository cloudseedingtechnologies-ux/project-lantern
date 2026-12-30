import numpy as np, struct,zlib,csv
from inputs import samples
from reference import ref,F
from wire import check
norm=lambda a:np.linalg.norm(a,axis=-1)
levels=np.array([0,4,5,6,7,8,9,10,11,12])
def raw(x):return (x.view('<u4')>>16).astype('<u2')
def val(x):return (x.astype('u4')<<16).view('f4').astype(float)
def pack(x):
 a=raw(x).ravel()
 hi=a>>8
 rank=np.bincount(hi,minlength=256)
 table=np.argsort(-rank,kind='stable')[:16].astype('u1')
 r=np.full(256,16);r[table]=np.arange(16)
 codes=r[hi];esc=np.flatnonzero(codes==16)
 if len(esc)>14:return None
 h=table.tobytes()+bytes([len(esc)])+b''.join(struct.pack('<HB',i,hi[i]) for i in esc)
 parts=[h.ljust(64,b'\0')+((codes[::2]%16)*16+codes[1::2]%16).astype('u1').tobytes()]
 parts.extend(np.packbits(((a>>i)&1)).tobytes() for i in reversed(range(8)))
 return parts
def partial(b):
 h=np.frombuffer(b[0],'u1')
 check(len(h)==4160 and h[16]<=14)
 a=np.empty(8192,'u2')
 a[::2]=h[h[64:]>>4];a[1::2]=h[h[64:]&15]
 for j in range(h[16]):
  idx,t=struct.unpack_from('<HB',b[0],17+3*j);a[idx]=t
 a<<=8
 for i,s in enumerate(b[1:]):a|=np.unpackbits(np.frombuffer(s,'u1')).astype('u2')<<(7-i)
 if len(b)==9:return val(a).reshape(128,64)
 # midpoint in value space, including the split exponent bit
 return ((val(a)+val(a+(2**(9-len(b))-1)))*.5).reshape(128,64)
def decode(b,m,lut=None):
 if not b:return np.broadcast_to(m,(128,64))
 v=partial(b)
 if len(b)==1 and lut is not None:
  idx=np.frombuffer(b[0],"u1",offset=64)
  v=np.array(lut,dtype=float)[np.stack([idx>>4,idx&15],1)].reshape(128,64)
 if len(b)==9:return v
 return m+(v-v.mean(0))
def seal(k,v):
 ks=pack(k);vs=pack(v)
 if ks is None or vs is None:raise ValueError('requires raw route')
 check(np.array_equal(partial(ks),k) and np.array_equal(partial(vs),v))
 m=v.astype(float).mean(0);caps=[]
 idx=np.frombuffer(vs[0],"u1",offset=64)
 ids=np.stack([idx>>4,idx&15],1).ravel()
 lut=np.array([v.ravel()[ids==i].astype(float).mean() if (ids==i).any() else 0 for i in range(16)],"<f4")
 for i in range(9):
  E=v-decode(vs[:i],m,lut)
  G=E.T@E;H=G@G
  caps.extend([np.linalg.norm(H)**.25,norm(E).max(),norm(E.sum(0))])
 h=np.array([*m,*caps],'<f8').tobytes()+struct.pack('<10I',*map(zlib.crc32,[b''.join(ks),*vs]))
 check(len(h)==768)
 h+=lut.tobytes()
 return [h+struct.pack('<I',zlib.crc32(h))+bytes(60),b''.join(ks),*vs]
def key(b):
 check(len(b)==12352)
 return partial([b[:4160]]+[b[i:i+1024] for i in range(4160,12352,1024)])
def bound(w,caps,clip):
 a=w.mean(1)[:,None];b=np.median(w,axis=1)[:,None]
 A=norm(w-a)[:,None]*caps[:,0]+a*caps[:,2]
 B=abs(w-b).sum(1)[:,None]*caps[:,1]+b*caps[:,2]
 U=np.minimum(A,B)
 if clip:
  for k in (1,2,4,8,16,32,64):
   r=np.minimum(w,np.sort(w)[:,[-1-k]])
   u=r.mean(1)[:,None]
   U=np.minimum(U,norm(r-u)[:,None]*caps[:,0]+u*caps[:,2]+(w-r).sum(1)[:,None]*caps[:,1])
 return U
def choose(C,limits,start,sector=False):
 # meet in the middle, exact for 4 discrete pages; final postcheck mandatory
 states=np.indices((10,10)).reshape(2,-1).T
 a,b=[states[(states>=start[i:i+2]).all(1)] for i in [0,2]]
 cost=levels*1024+64*(levels>0)
 if sector==3:
  from stripe import perpair
  x=perpair(levels[a])[:,None]+perpair(levels[b])[None,:]
 if sector==2:cost=((1024*levels+4095)//4096)*100000+cost
 elif sector:cost=((13248+cost+4095)//4096)*100000+cost
 good=np.ones((len(a),len(b)),bool)
 for c,t in zip(C,limits):
  good&=(c[0,a[:,0]]+c[1,a[:,1]])[:,None]+(c[2,b[:,0]]+c[3,b[:,1]])[None,:]<=t
 check(good.any())
 x=np.where(good,cost[a].sum(1)[:,None]+cost[b].sum(1)[None,:]+(100000*x if sector==3 else 0),10**9)
 i,j=np.unravel_index(x.argmin(),x.shape)
 return np.r_[a[i],b[j]]
def run(packets,q,t,clip,shrink,sector=False):
 h=val(np.frombuffer(packets[0],'<u2')).reshape(2,-1,64)
 m=[];caps=[];keys=[];reads=len(packets[0]);crcs=[]
 for page in packets[1:]:
  s=page[0];check(len(s)==896 and zlib.crc32(s[:832])==struct.unpack_from('<I',s,832)[0])
  crcs.append(struct.unpack_from('<10I',s,728));check(zlib.crc32(page[1])==crcs[-1][0])
  keys.append(key(page[1]));reads+=len(s)+len(page[1])
  v=np.frombuffer(s,'<f8',91);m.append(v[:64]);caps.append(np.vstack((v[64:].reshape(9,3),np.zeros(3))))
 z=q.astype(float)@np.vstack([h[0],*keys]).T
 w=np.exp(z-z.max(1)[:,None]);w/=w.sum(1)[:,None]
 hot=w[:,:len(h[0])]@h[1];W=w[:,len(h[0]):].reshape(len(q),4,128)
 C=np.stack([bound(W[:,p],caps[p],clip) for p in range(4)],axis=1)
 base=hot+W.sum(2)@np.array(m)
 target=t if shrink else t/(1+t)
 prev=np.zeros(4,int);parts=[[] for _ in prev]
 st=choose(C,.96*target*norm(base),prev,sector)
 for step in range(3):
  y=hot.copy()
  for p,l in enumerate(st):
   for i in range(prev[p],l):
    s=packets[p+1][i+2];check(zlib.crc32(s)==crcs[p][i+1]);reads+=len(s);parts[p].append(s)
   y+=W[:,p]@decode(parts[p],m[p],np.frombuffer(packets[p+1][0],"<f4",16,768))
  B=C[:,np.arange(4),st].sum(1)
  if np.any(norm(y)==0):raise ValueError('abstain')
  if (B<=target*norm(y)).all():
   r=B/norm(y)
   adjust=r>t/(1+t)
   out=y*(1-np.where(adjust,r*r,0))[:,None]
   return reads,out,step,adjust.sum(),levels[st],r
  prev=st;st=choose(C,.95*target*norm(y),prev,sector) if step==0 else np.full(4,9)
 raise ValueError()
def main():
 with open('results.csv','w') as f:
  wr=csv.writer(f);wr.writerow('label tau clip shrink dense bytes steps adjusted levels max_relative'.split())
  for label,k,v,q in samples():
   h=lambda x:raw(np.vstack((x[:4],x[516:]))).tobytes()
   packets=[h(k)+h(v)]+[seal(k[j:j+128],v[j:j+128]) for j in range(4,516,128)]
   iv=[ref(k.astype(float),v.astype(float),a.astype(float)) for a in q]
   for t in (.05,.10,.15):
    for clip in (0,1,2,3,4):
     for shrink in (0,1):
      if clip>=2 and shrink==0:continue
      b,out,step,n,L,r=run(packets,q,t,clip,shrink,max(0,clip-1))
      worst=0
      for z,row in zip(out,iv):
       err=sum(max(abs(F(float(u))-l),abs(F(float(u))-h))**2 for u,(l,h) in zip(z,row))
       den=sum(0 if l<=0<=h else min(l*l,h*h) for l,h in row)
       check(den>0 and err<=F(str(t))**2*den)
       worst=max(worst,float(err/den)**.5)
      wr.writerow([label,t,clip,shrink,len(k)*256,b,step,n,str(L),round(worst,9)])
if __name__=='__main__':main()
