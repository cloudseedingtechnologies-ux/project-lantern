from wire import *
import ctypes as c,os,time,random,statistics
lib=c.CDLL('./lantern.so')
ptr=c.c_void_p
lib.run.restype=c.c_double
def enc(a,force=0):
 a=np.ascontiguousarray(a,dtype='<u2')
 check(a.shape==(128,64))
 h=c.create_string_buffer(64);buf=c.create_string_buffer(16384)
 n=lib.encode(ptr(a.ctypes.data),h,buf,force)
 check(n in (12288,16384))
 return h.raw,buf.raw[:n]
def split(a):return np.vstack([a[4:516],a[:4],a[516:]])
def build(k,v,mode):
 d=[];p=[]
 for x in (k,v):
  x=raw(split(x))
  for a in x[:512].reshape(4,128,64):
   e,b=enc(a,mode=='raw');d.append(e);p.append(b)
  p.append(x[512:].tobytes())
 return b''.join(d),b''.join(p)
def call(h,p,q,n,mode=0,reps=1):
 check(q.flags.c_contiguous and q.dtype==np.float32)
 out=np.zeros_like(q)
 t=lib.run(h,p,len(h)//128,n,len(q),ptr(q.ctypes.data),ptr(out.ctypes.data),mode,reps)
 check(t>=0)
 return out,t
def testpage(x):
 h,p=enc(x);z=np.empty_like(x);y=np.empty(x.shape,'<f4')
 check(lib.verify(h,p,len(p))==1)
 lib.expand(h,p,ptr(z.ctypes.data));lib.unpack(h,p,ptr(y.ctypes.data))
 check(np.array_equal(x,z) and np.array_equal(y.view('u4'),x.astype('u4')<<16))
 for j in [0,len(p)//2,len(p)-1]:
  b=bytearray(p);b[j]^=1;check(lib.verify(h,bytes(b),len(p))==0)
 check(lib.verify(h,p,len(p)-1)==0)
 return h[16],h[17]
def test():
 counts=[];worst=0
 for label,k,v,q in samples():
  for a in (k,v):
   for x in raw(a[4:516]).reshape(4,128,64):counts.append(testpage(x))
  d=call(*build(k,v,'raw'),q,len(k)-512)[0]
  for m in range(3):
   a=call(*build(k,v,'pal'),q,len(k)-512,m)[0]
   check(d.tobytes()==a.tobytes())
  z=q.astype(float)@k.astype(float).T
  w=np.exp(z-z.max(1,keepdims=True));y=w@v/w.sum(1,keepdims=True)
  worst=max(worst,abs(d-y).max());check(np.allclose(d,y,rtol=1e-4,atol=1e-5))
 print('144 pages: max patches, packed count, max output abs error',max(counts)[0],sum(x[1] for x in counts),worst)
 for v in range(0,65536,8192):
  x=np.arange(v,v+8192).astype('u2').reshape(128,64);x[(x&32640)==32640]=0;testpage(x)
 rng=np.random.default_rng(641)
 for i in range(256):
  b=rng.choice(np.arange(1,120),16,replace=False)
  x=((rng.choice(b,(128,64))<<8)|rng.integers(256,size=(128,64))).astype('u2')
  x.ravel()[:i%16]=0
  check(testpage(x)[1]==int(i%16<=14))
 for b in [32640,32641,65535]:
  a=np.full((128,64),b,'u2')
  check(lib.encode(ptr(a.ctypes.data),c.create_string_buffer(64),c.create_string_buffer(16384),0)==-1)
 print('finite patterns, boundary pages, nonfinite checks passed')
def bench():
 with open('cpu.csv','w') as f:
  w=csv.writer(f);w.writerow(['sample','g','block','mode','us'])
  for label,k,v,q in samples():
   sets=[build(k,v,x) for x in ('raw','pal')]
   for block in range(16):
    seq=[0,1,2,3];random.Random(64+block//2).shuffle(seq)
    for m in seq[::1 if block%2==0 else -1]:
     a,t=call(*sets[int(m>0)],q,len(k)-512,max(0,m-1),80)
     w.writerow([label,len(q),block,['raw','fused','staged','checked'][m],t])
 for g in ['1','3']:
  rows=list(csv.DictReader(open('cpu.csv')))
  for m in ['raw','fused','staged','checked']:
   print(g,m,np.percentile([float(a['us']) for a in rows if a['g']==g and a['mode']==m],[50,95]))
if __name__=='__main__':
 test();bench()
