from wire import *
import ctypes as c
lib=c.CDLL('./native.so')
def test(k):
 b=keypack(k);a=raw(k);out=np.empty_like(a)
 check(lib.unpack(b,len(b),c.c_void_p(out.ctypes.data))==0)
 check(np.array_equal(a,out) and np.array_equal(a,keyunpack(b)))
 return b
total=0;stored=0;checks=0;seen=0;times=[];exceptions=[]
for label,k,x,q in samples():
 stream=seal(k,x);stored+=sum(map(len,stream));total+=len(k)*256
 for j in range(4):
  a=k[4+j*128:132+j*128];b=test(a);seen+=1
  if len(b)==12352:
   exceptions.append(b[1]);u=raw(a);p=(c.c_double*2)()
   lib.bench(b,c.c_void_p(u.ctypes.data),p);times.append(list(p))
 for idx in [1,2]:
  z=stream.copy();z[idx]=bytes(len(z[idx]))
  try:route(Link(z),q,.1)
  except ValueError:checks+=1
  else:raise ValueError('missing header/key control')
 # Force full refinement, compare with direct attention and reject blank V plane
 link=Link(stream)
 y,B,_,last,_=route(link,q,0)
 w=q.astype(float)@k.astype(float).T;w=np.exp(w-w.max(1,keepdims=True));w/=w.sum(1,keepdims=True)
 check(np.max(abs(y-w@x))<1e-10)
 for idx in link.seen:
  if idx>=3 and (idx-3)%7<5:
   z=stream.copy();z[idx]=bytes(len(z[idx]))
   if z[idx]==stream[idx]:continue
   try:route(Link(z),q,0)
   except ValueError:checks+=1
   else:raise ValueError('missing value control')
   break
print('pages',seen,'packed',len(times),'max exceptions',max(exceptions),'controls',checks,'resident',stored,total,1-stored/total)
print('median of page medians us copy, decode',np.median(times,axis=0))
rng=np.random.default_rng(136)
for i in range(256):
 a=rng.integers(0,65536,(128,64),dtype=np.uint16)
 a[(a&32640)==32640]=0
 if i%2:
  a=(a&32895)|((rng.integers(0,16,(128,64),dtype=np.uint16)+i%239)<<7)
  a.flat[:i%21]=0
 test(val(a).astype('f'))
print('256 additional BF16 pages OK')
