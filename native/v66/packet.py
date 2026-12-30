"""Lantern V66. Immutable 512-cold, four pages, 64 dimensions. LE only.
Internal research format. Reject unsupported packets and keep originals in integration.
"""
from wire import check
import numpy as np,struct,ctypes,zlib
from pathlib import Path
from keys66 import encode_keys,decode_keys
from math import prod
PAGE=4096
A=1<<30
S=1<<45
lib=ctypes.CDLL(str(Path(__file__).resolve().with_name('gram.so')))
lib.caps66.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
def val(u):return (u.astype('<u4')<<16).view('<f4')
def raw(x):
 x=np.asarray(x)
 check(x.dtype==np.dtype('<f4') and (x.view('<u4')&65535==0).all())
 return (x.view('<u4')>>16).astype('<u2')
def scaled(x):
 x=np.array(x,dtype=float)
 check(np.isfinite(x).all() and (abs(x)<32).all())
 u=(x*A).astype('i8')
 check((u==x*A).all())
 return u
def caps(E):
 x=np.ascontiguousarray(E,dtype='i8');out=np.zeros(3,'i8')
 check(x.shape==(128,64) and lib.caps66(x.ctypes.data,out.ctypes.data)==0)
 return out
def upward(a):
 # Store integer upper bounds in 32 bits with a shared power-of-two exponent per array.
 mx=int(a.max())
 check(a.min()>=0 and mx<=((1<<32)-1)<<30)
 bit=max(0,mx.bit_length()-32)
 if mx>((1<<32)-1)<<bit:bit+=1
 check(bit<=30)
 return bit,((a+(1<<bit)-1)>>bit).astype('<u4').tobytes()
# Finite grid members in [-32,32) ordered numerically. Keep both signed zeros.
u=np.arange(65536,dtype='<u2');u=u[((u>>7)&255)!=255]
flt=val(u).astype(float)
mask=(abs(flt)<32)&(flt*A==np.rint(flt*A))
WORDS=u[mask][np.argsort(flt[mask],kind='stable')];GRID=scaled(val(WORDS))
RANK=np.full(65536,-1,'i8');RANK[WORDS]=np.arange(len(GRID))
def bins(lo,hi,q):
 # half-open bin except at 255. Constants map to bin 0.
 width=hi-lo
 check((width>=0).all())
 L=lo+(q*width+255)//256
 U=np.where((q==255)|(width==0),hi+1,lo+((q+1)*width+255)//256)
 left=np.searchsorted(GRID,L);n=np.searchsorted(GRID,U)-left
 check((n>0).all() and ((q==0)|(width>0)).all())
 return left,n
def rankbytes(lo,hi,q,words=None,blob=None):
 left,n=bins(lo,hi,q)
 # Per-row mixed-radix packing, independent padding to the next byte.
 enc=words is not None;out=bytearray();offset=0
 if enc:
  ranks=RANK[words]-left;check(((ranks>=0)&(ranks<n)).all())
  ranks=ranks.tolist()
 else: ranks=np.zeros_like(n)
 for i,base in enumerate(n.tolist()):
  size=((prod(base)-1).bit_length()+7)//8
  if enc:
   acc=0
   for b,d in zip(base,ranks[i]):acc=acc*b+d
   out.extend(acc.to_bytes(size,'little'))
  else:
   acc=int.from_bytes(blob[offset:offset+size],'little')
   for j in range(63,-1,-1):acc,ranks[i,j]=divmod(acc,base[j])
   check(acc==0)
  offset+=size
 if enc:return bytes(out)
 check(offset==len(blob))
 return WORDS[left+ranks]
def join(u):return ((u[:,::2]<<4)|u[:,1::2]).astype('u1').tobytes()
def unpack(b):
 x=np.frombuffer(b,'u1').astype('i8')
 return np.stack([x>>4,x&15],1).reshape(128,64)
def estimate(mu,lo,hi,q,n):
 if n==0:return np.broadcast_to(mu,(128,64))
 return mu+(128*q-q.sum(0))*(hi-lo)*(16 if n==1 else 1)
def seal_v(v):
 x=scaled(v);lo=x.min(0);hi=x.max(0)
 q=np.minimum(255,(256*(x-lo))//np.maximum(hi-lo,1))
 shift0=max(0,int(abs(x.sum(0)).max()).bit_length()-14)
 mu0=(x.sum(0)+(1<<shift0)//2)>>shift0
 check(((mu0>=-32768)&(mu0<32768)).all())
 mu=mu0<<(8+shift0)
 a,b=join(q>>4),join(q&15)
 c=rankbytes(lo,hi,q,words=raw(v));check(len(c)<=PAGE)
 c=c.ljust(PAGE,b'\0')
 # compute true length again in reader from bin widths; zero-length possible
 left,n=bins(lo,hi,q)
 length=sum(((prod(base)-1).bit_length()+7)//8 for base in n.tolist())
 caps0=np.stack([caps((x<<15)-estimate(mu,lo,hi,Q,i)) for i,Q in enumerate([None,q>>4,q])])
 shift,ub=upward(caps0)
 s=raw(v.min(0)).tobytes()+raw(v.max(0)).tobytes()+mu0.astype('<i2').tobytes()+bytes([shift0])
 s+=struct.pack('<BH3I',shift,length,*map(zlib.crc32,(a,b,c)))+ub
 check(len(s)==436 and shift0<=30)
 return s,[a,b,c]
def handle(s):
 lo,hi=scaled(val(np.frombuffer(s,'<u2',128))).reshape(2,64)
 check(s[384]<=30)
 mu=np.frombuffer(s,'<i2',64,256).astype('i8')<<(8+s[384])
 shift,length,*hashes=struct.unpack_from('<BH3I',s,385)
 check(shift<=30 and length<=PAGE)
 caps0=np.frombuffer(s,'<u4',9,400).astype('i8').reshape(3,3)<<shift
 return mu,lo,hi,hashes,length,np.vstack([caps0,np.zeros(3,dtype='i8')])
def restore(meta,planes):
 mu,lo,hi,hashes,length,_=meta
 for h,b in zip(hashes,planes):check(len(b)==PAGE and zlib.crc32(b)==h)
 if not planes:return estimate(mu,lo,hi,None,0)
 q=unpack(planes[0])
 if len(planes)==1:return estimate(mu,lo,hi,q,1)
 q=q*16+unpack(planes[1])
 if len(planes)==2:return estimate(mu,lo,hi,q,2)
 check(len(planes)==3 and not any(planes[2][length:]))
 return rankbytes(lo,hi,q,blob=planes[2][:length])
def seal(k,v,method=1):
 check(k.shape==v.shape==(512,64));scaled(k)
 if method==1:
  import rc
  key=rc.enc(raw(k));check(key is not None)
 elif method==2:
  from test3 import pack3
  key=pack3(raw(k))
 else:
  check(method==0);key=encode_keys(raw(k))
 entries=[];payload=[]
 for p in range(4):
  h,b=seal_v(v[p*128:(p+1)*128]);entries.append(h);payload+=b
 data=struct.pack('<4sI',b'L66'+bytes([method]),len(key))+b''.join(entries)+key
 nblocks=11+int(method==2)
 check(len(data)<=nblocks*PAGE-4)
 data=data.ljust(nblocks*PAGE-4,b'\0')
 return data+struct.pack('<I',zlib.crc32(data))+b''.join(payload)
class Store:
 def __init__(self,reader,method=1):
  self.reader=reader;self.parts=[[] for _ in range(4)]
  self.n=11+int(method==2)
  d=self.reader(0,self.n)
  check(len(d)==self.n*PAGE and zlib.crc32(d[:-4])==struct.unpack('<I',d[-4:])[0])
  magic,n=struct.unpack_from('<4sI',d)
  check(magic==b'L66'+bytes([method]) and 1752+n<=len(d)-4 and not any(d[1752+n:-4]))
  if method==1:
   import rc
   decode=rc.dec
  elif method==2:
   from test3 import unpack3
   decode=unpack3
  else:
   check(method==0);decode=decode_keys
  self.k=val(decode(d[1752:1752+n]));scaled(self.k)
  self.meta=[handle(d[8+i*436:8+(i+1)*436]) for i in range(4)]
 def get(self,p,state):
  r=self.parts[p];check(len(r)<=state<=3)
  if state>len(r):
   n=state-len(r);s=self.reader(self.n+3*p+len(r),n)
   check(len(s)==PAGE*n)
   r.extend(s[i:i+PAGE] for i in range(0,len(s),PAGE))
  return restore(self.meta[p],r)
