from native_test import *
from decimal import Decimal,localcontext
import random
def validate():
 f=libn.probe66;f.argtypes=[c.c_uint64,c.c_uint64,ptr]
 z=np.empty(2,'u8');rng=random.Random(23766)
 gaps={0,1,1<<120}
 for i in range(77):
  for a in (-1,0,1):gaps.add((1<<i)+a)
 for i in range(13):
  for d in range(64):gaps.add(d<<(6*i))
 for i in range(2048):gaps.add(rng.randrange(1<<76))
 span=0
 with localcontext() as ctx:
  ctx.prec=190
  for gap in sorted(gaps):
   check(f(gap>>64,gap&((1<<64)-1),z.ctypes.data)==0)
   a,b=map(int,z)
   if gap>=64<<70:check((a,b)==(0,1))
   else:
    true=(-Decimal(gap)/Decimal(1<<70)).exp()*Decimal(1<<48)
    check(a<=true<=b)
   span=max(span,b-a)
 print('Q48 gap tests',len(gaps),'max width in units',span)
 n=0
 for i in range(1,31):
  for a in (0,1,-1):
   x=(((1<<32)-1)<<i)+a
   if x>((1<<32)-1)<<30:continue
   sh,p=upward(np.array([x],dtype='i8'));t=int(np.frombuffer(p,'<u4')[0])<<sh
   check(x<=t<x+(1<<sh));n+=1
 print('carry tests',n)
 r=np.zeros((128,64),'f4');r[1::2]=-0.
 for x in (r,r+.5,r+np.arange(64,dtype='f4')/32-1):
  h,p=seal_v(x);check(np.array_equal(restore(handle(h),p),raw(x)))
 for y in (np.nan,np.inf,32.,-32.,2**-34):
  a=r.copy();a[0,0]=y
  try:seal_v(a)
  except ValueError:continue
  raise RuntimeError('unsupported value accepted')
 print('zero signs and constant rows exact, invalid numbers rejected')
 corrupt=unused=0
 for l,k,v,q in list(samples())[::3]:
  arr=args(k,v,q)
  for m in (1,2):
   b=seal(k[4:516],v[4:516],m)
   check(call(b,m,arr,10)==0);expected=arr[-2].copy();state=arr[-1].copy()
   for i in range(12):
    pos=4096*(10+m+i)+7
    alt=b[:pos]+bytes([b[pos]^8])+b[pos+1:]
    code=call(alt,m,arr,10)
    if i%3<state[i//3]:check(code<0);corrupt+=1
    else:check(code==0 and np.array_equal(arr[-2],expected));unused+=1
 print('consumed corruption rejects',corrupt,'unused ignored',unused)
if __name__=='__main__':validate()
