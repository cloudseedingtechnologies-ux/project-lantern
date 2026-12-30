"""512 by 64 finite BF16 key words, little endian. Outer caller must protect directory and bytes."""
import numpy as np
from pathlib import Path
import ctypes as c
lib=c.CDLL(str(Path(__file__).resolve().with_name("exp9.so")))
lib.encode9.argtypes=[c.c_void_p,c.c_void_p,c.c_uint]
lib.decode9.argtypes=[c.c_void_p,c.c_uint,c.c_void_p]
def check(a):
 if not a:raise ValueError('key framing or payload')
def encode_keys(words):
 a=np.asarray(words)
 check(a.shape==(512,64) and a.dtype==np.dtype('<u2'))
 x=np.ascontiguousarray(a)
 buf=c.create_string_buffer(131072)
 n=lib.encode9(x.ctypes.data,buf,len(buf))
 check(n>0)
 r=np.packbits(((x.ravel()[:,None]>>np.arange(6,-1,-1))&1).astype(np.uint8)).tobytes()
 return r+buf.raw[:n]
def decode_keys(data):
 data=bytes(data)
 check(28672<len(data)<170000)
 out=np.empty((512,64),dtype='<u2')
 check(lib.decode9(data[28672:],len(data)-28672,out.ctypes.data)==0)
 m=np.unpackbits(np.frombuffer(data,'u1',28672)).reshape(-1,7)
 out|=(m@(1<<np.arange(6,-1,-1))).astype('<u2').reshape(512,64)
 return out
