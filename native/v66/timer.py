from native_test import *
from itertools import permutations
import random
old=c.CDLL('./taylor.so').gate66;old.argtypes=test.argtypes
filecall=libn.filegate66;filecall.argtypes=[c.c_int,c.c_long,*test.argtypes[2:]]
dense=c.CDLL('./dense.so').densefile;dense.argtypes=[c.c_int,c.c_long,ptr,ptr,num,ptr,num,ptr,ptr]
def bench(direct):
 rng=random.Random(6267)
 with tempfile.TemporaryDirectory(dir='.') as d,open('paired.csv','w') as log:
  wr=csv.writer(log);wr.writerow('label heads tier run method us blocks'.split())
  path=d+'/packed'
  with open(path,'wb') as f:
   cases=[]
   for l,k,v,q in samples():
    x=raw(np.concatenate([k[4:516],v[4:516]])).tobytes()
    B=[x]+[seal(k[4:516],v[4:516],i) for i in (1,2)]
    pos=[]
    for b in B:pos.append(f.tell());f.write(b)
    yy=q.astype(float)@k.astype(float).T;yy=np.exp(yy-yy.max(1)[:,None]);ref=yy@v/yy.sum(1)[:,None]
    cases.append((l,pos,B,q,args(k,v,q),ref))
   f.flush();os.fsync(f.fileno())
  for tier in ['warm','cached']+(['direct'] if direct else []):
   fd=os.open(path,os.O_RDONLY|(os.O_DIRECT if tier=='direct' else 0)) if tier!='warm' else -1
   for rep in range(12):
    rng.shuffle(cases)
    for l,pos,B,q,arr,ref in cases:
     k,v,x,y,r=arr;z=np.empty_like(q)
     cold=(k.ctypes.data,v.ctypes.data,len(k),x.ctypes.data,len(q),10,y.ctypes.data,r.ctypes.data)
     order=list(permutations([0,1,2]))[rep%6]
     if tier=='warm':order=order+(3,)
     for j in order:
      i=j if j<3 else 1
      if i==0:
       fn=dense;a=(fd,pos[0],k.ctypes.data,v.ctypes.data,len(k),q.ctypes.data,len(q),z.ctypes.data,B[0])
      elif fd>=0:
       fn=filecall;a=(fd,pos[i],i,*cold)
      else:
       fn=test if j!=3 else old;a=(B[i],len(B[i]),i,*cold)
      start=time.perf_counter_ns();rc=fn(*a);us=(time.perf_counter_ns()-start)/1000
      check(rc==0)
      estimated=z if not i else y/S
      check((np.linalg.norm(estimated-ref,axis=1)<(.1 if i else .0001)*np.linalg.norm(ref,axis=1)).all())
      wr.writerow([l,len(q),tier,rep,['dense','rans','palette','taylor'][j],us,32 if not i else r[-1]])
   if fd>=0:os.close(fd)
def summarize():
 import statistics as st
 rows=list(csv.DictReader(open('paired.csv')))
 for h in '13':
  for tier in ('warm','cached','direct'):
   for m in ('dense','rans','palette','taylor'):
    a=[x for x in rows if x['tier']==tier and x['heads']==h and x['method']==m]
    if not a:continue
    med,p95=np.percentile([float(x['us']) for x in a],[50,95])
    print(h,tier,m,len(a),round(med,2),round(p95,2),sum(int(x['blocks']) for x in a)//12)
if __name__=='__main__':
 import sys
 if '--stats' not in sys.argv:bench('--no-direct' not in sys.argv)
 summarize()
