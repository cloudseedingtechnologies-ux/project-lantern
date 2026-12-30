from exact import *
lib=c.CDLL('./native.so')
lib.dictbench.restype=c.c_double
def checkpage(p):
 b=pack(p);out=np.empty((128,64),'<u2')
 check(lib.dictdecode(b,len(b),c.c_void_p(out.ctypes.data))==0)
 check(np.array_equal(out,raw(p)))
 return lib.dictbench(b,len(b))
t=[]
for l,k,x,q in samples():
 for a in (k,x):
  for i in range(4,516,128):t.append(checkpage(a[i:i+128]))
print('native verified',len(t),'page medians p10/50/90 us',np.percentile(t,[10,50,90]))
for v in range(0,65536,8192):
 a=np.arange(v,v+8192).astype('u2').reshape(128,64)
 a[(a&32640)==32640]=0
 checkpage(val(a).astype('f'))
print('all finite patterns passed')
