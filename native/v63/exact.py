from wire import *
import ctypes as c
def pack(a):
 z=raw(a).ravel().astype(int)
 e=(z>>7)&255
 n=np.bincount(e,minlength=256)
 best=np.argsort(-n,kind='stable')[:7]
 mapping=np.full(256,7);mapping[best]=np.arange(7)
 codes=mapping[e];exc=e[codes==7].astype('u1').tobytes()
 buf=best.astype('u1').tobytes()+struct.pack('<H',len(exc))
 hi=np.packbits(codes>>2,bitorder='little').tobytes()
 lo=((codes.reshape(-1,4)&3)<<np.arange(0,8,2)).sum(1).astype('u1').tobytes()
 sm=((z&127)|((z>>8)&128)).astype('u1').tobytes()
 b=buf.ljust(64,b'\0')+sm+lo+hi+exc
 return b.ljust((len(b)+63)//64*64,b'\0')
def unpack(b):
 e=np.frombuffer(b,'u1',7)
 count=struct.unpack_from('<H',b,7)[0]
 a=np.frombuffer(b,'u1',8192,64).astype(int)
 codes=((np.frombuffer(b,'u1',2048,8256)[:,None]>>np.arange(0,8,2))&3).ravel()
 codes+=np.unpackbits(np.frombuffer(b,'u1',1024,10304),bitorder='little')*4
 check((codes==7).sum()==count)
 exp=np.append(e,0)[codes]
 exp[codes==7]=np.frombuffer(b,'u1',count,11328)
 return ((a&127)|((a&128)<<8)|(exp<<7)).astype('<u2').reshape(128,64)
if __name__=='__main__':
 total=0;size=0;counts=[0]*3
 for l,k,x,q in samples():
  total+=len(k)*256;size+=(len(k)-512)*256
  for a in (k,x):
   for i in range(4,516,128):
    p=a[i:i+128]
    b=pack(p);z=keypack(p)
    check(np.array_equal(unpack(b),raw(p)))
    check(np.array_equal(keyunpack(z),raw(p)))
    opts=[len(b),len(z),16384];counts[np.argmin(opts)]+=1
    size+=min(opts)
  size+=4*64
 print('pages dictionary/offset/raw',counts,'total',total,'exact bytes incl directory',size,'savings',100*(1-size/total))
 for v in range(0,65536,8192):
  a=np.arange(v,v+8192).astype('u2').reshape(128,64)
  a[(a&32640)==32640]=0
  check(np.array_equal(unpack(pack(val(a).astype('f'))),a))
 print('all finite BF16 encodings incl signed zeros pass')
