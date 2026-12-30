from fractions import Fraction as F
import numpy as np,ctypes as c,random
from read import run
lib=c.CDLL('./safe.so')
fn=lib.certify
fn.argtypes=[c.c_int,c.c_int,c.c_void_p,c.c_void_p,c.c_double,c.POINTER(c.c_int)]
def tryit(W,h,b):
 w=np.array(W,dtype=np.float32,order='C');x=np.array(h,dtype=np.float32,order='C')
 cnt=(c.c_int*2)()
 r=fn(*w.shape,w.ctypes.data,x.ctypes.data,b,cnt)
 return r,list(cnt)
if run('v62')[:4]!=(0,1,1,1):raise ValueError('old')
if tryit([[1,4],[0,8]],[2**-29,3*2**-32],0)[0]!=1:raise ValueError('new')
rng=random.Random(621)
n=ok=possible=blocks=close=0
for t in range(3000):
 d=rng.randrange(1,8);m=257 if t%200==0 else rng.randrange(2,7)
 def v():return F(rng.randrange(-64,65),1<<rng.choice([0,3,6,29,31,42,48,60,120]))
 W=[[v() for _ in range(d)] for _ in range(m)];h=[v() for _ in range(d)]
 b=rng.choice([F(0),F(1,8),F(1,2**30),F(1),F(1,2**49)])
 z=[sum(u*y for u,y in zip(row,h)) for row in W];i=z.index(max(z))
 gold=all(z[i]>z[j] and (z[i]-z[j])**2>b*b*sum((x-y)**2 for x,y in zip(W[i],W[j])) for j in range(m) if i!=j)
 r,cnt=tryit(W,h,b)
 if r==-2 or (r>=0 and (r!=i or not gold)):raise ValueError(t)
 n+=1;ok+=r>=0;possible+=gold;blocks+=cnt[0];close+=cnt[1]
for w,x,b in [([[float('nan')],[1]],[1],0),([[1],[2]],[1025],0),([[1],[2]],[1],-1)]:
 if tryit(w,x,b)[0]!=-2:raise ValueError('invalid')
print('trials,passed,possible,blocks,close',n,ok,possible,blocks,close)
