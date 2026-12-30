import numpy as np,ctypes as c
lib=c.CDLL('./plan.so')
def choose(C,limit,st,exact12,reps=1):
 h,p,_=C.shape
 a=np.ascontiguousarray(C,float);b=np.ascontiguousarray(limit,float)
 s=np.ascontiguousarray(np.broadcast_to(st,(p,)),np.int32);e=np.ascontiguousarray(exact12,np.int32)
 out=np.zeros(p,np.int32)
 if a.shape!=(h,p,6) or b.shape!=(h,) or e.shape!=(p,):raise ValueError()
 rc=lib.plan(h,p,*(c.c_void_p(x.ctypes.data) for x in (a,b,s,e,out)),reps)
 if rc:raise ValueError(rc)
 return out,0.
