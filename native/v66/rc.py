from packet import *
from inputs import samples
lib64=ctypes.CDLL(str(Path(__file__).resolve().with_name('rans.so')))
ptr=ctypes.c_void_p;num=ctypes.c_uint
lib64.rpack.argtypes=[ptr,ptr,ptr,ptr,num,ptr,num];lib64.rdecode.argtypes=[ptr,num,ptr]
lib64.rbench.argtypes=[ptr,num,ptr,num];lib64.rbench.restype=ctypes.c_double
def cluster(a,maxk=8):
 z,idx=np.unique(a>>7,return_inverse=True)
 H=np.stack([np.bincount(row,minlength=len(z)) for row in idx.reshape(512,64).T])
 P=H.sum(0,keepdims=True);index=np.zeros(64,int)
 selfcost=(H*np.log2(512/np.maximum(H,1))).sum(1)
 for i in range(maxk):
  if i:
   scores=(H*(-np.log2((P[index]+1)/(P[index].sum(1)[:,None]+len(z))))).sum(1)
   k=(scores-selfcost).argmax()
   P=np.vstack([P,H[k]])
   for _ in range(50):
    v=(-H@np.log2((P+1)/(P.sum(1)+len(z))[:,None]).T).argmin(1)
    if np.array_equal(index,v):break
    index=v
    P=np.zeros((i+1,len(z)),int);np.add.at(P,index,H)
   if (P.sum(1)==0).any() or len(P)!=i+1:break
  yield index.astype('u1'),z,P
def frequencies(p):
 f=np.maximum(p*1024//p.sum(1)[:,None],(p>0).astype(int))
 for a,b in zip(f,p):
  while a.sum()<1024:
   a[np.argmax(b*np.log1p(1/np.maximum(a,1)))]+=1
  while a.sum()>1024:
   a[np.argmin(np.where(a>1,b*np.log1p(1/np.maximum(a-1,1)),np.inf))]-=1
 return f.astype('<u2')
def enc(x):
 x=np.ascontiguousarray(x)
 check(x.dtype==np.dtype('<u2') and x.shape==(512,64) and (x&32640!=32640).all())
 low=np.packbits(((x.ravel()[:,None]>>np.arange(7))&1).astype('u1'),bitorder='little').tobytes()
 best=None
 for idx,z,P in cluster(x):
  f=frequencies(P)
  F=np.zeros((len(f),512),dtype='<u2');F[:,z]=f
  start=(F.cumsum(1)-F).astype('<u2')
  tmp=ctypes.create_string_buffer(66000)
  n=lib64.rpack(x.ctypes.data,idx.ctypes.data,start.ctypes.data,F.ctypes.data,len(f),tmp,len(tmp));check(n>0)
  if f.max()>=1024:continue
  data=np.packbits(((f.ravel()[:,None]>>np.arange(10))&1).astype('u1'),bitorder='little').tobytes()
  b=low+idx.tobytes()+struct.pack('<BH',len(f),len(z))+z.tobytes()+data+tmp.raw[-n:]
  if best is None or len(b)<len(best):best=b
 return best
def dec(b):
 out=np.empty((512,64),'<u2')
 check(lib64.rdecode(b,len(b),out.ctypes.data)==0)
 return out
if __name__=='__main__':
 for l,k,v,q in samples():
  x=raw(k[4:516]);b=enc(x);y=dec(b);check(np.array_equal(x,y))
  print(l,len(b),lib64.rbench(b,len(b),y.ctypes.data,30))
