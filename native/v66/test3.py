import ctypes as c
import numpy as np
from pathlib import Path
from time import perf_counter_ns
from keys66 import check
l3=c.CDLL(str(Path(__file__).resolve().with_name("palette3.so")))
ptr=c.c_void_p
l3.pack3.argtypes=[ptr,ptr,c.c_uint]
l3.unpack3.argtypes=[ptr,c.c_uint,ptr]
def pack3(a):
 a=np.ascontiguousarray(a);check(a.shape==(512,64) and a.dtype==np.dtype('<u2'))
 buf=c.create_string_buffer(80000)
 n=l3.pack3(a.ctypes.data,buf,len(buf))
 check(n>0)
 return buf.raw[:n]
def unpack3(b):
 b=bytes(b)
 a=np.empty((512,64),'<u2')
 check(l3.unpack3(b,len(b),a.ctypes.data)==0)
 return a
if __name__=='__main__':
 from replay66 import *
 for label,k,v,q in samples():
  x=old.raw(k[4:516]);b=pack3(x);a=unpack3(b)
  check(np.array_equal(a,x))
  size=len(b)+len(seal(k,v)[0])+20
  print(label,len(b),size,(size+B-1)//B)
