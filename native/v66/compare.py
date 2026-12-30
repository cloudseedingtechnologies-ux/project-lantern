"""Actual read timing. Dense, full lossless and two certified formats. Times include ctypes."""
from transport import *
from test3 import pack3,unpack3
from timer import dense,filecall,old
import random
full=c.CDLL('./exact.so')
full.framecrc.argtypes=[ptr,num];full.framecrc.restype=num
full.fullexact.argtypes=dense.argtypes
def together(x):
 a,b=[pack3(q) for q in np.split(x,2)]
 check(np.array_equal(np.vstack([unpack3(a),unpack3(b)]),x))
 data=(a+b).ljust(23*PAGE-16,b'\0')
 check(len(data)==23*PAGE-16)
 return struct.pack('<4s3I',b'FULL',len(a),len(b),full.framecrc(data,len(data)))+data
def bench(direct):
 rng=random.Random(166)
 with tempfile.TemporaryDirectory(dir='.') as d,open('wall.csv','w') as log:
  wr=csv.writer(log);wr.writerow('label heads tier rep method us blocks calls'.split())
  path=d+'/packed'
  with open(path,'wb') as f:
   cases=[]
   for l,k,v,q in samples():
    x=raw(np.concatenate([k[4:516],v[4:516]]))
    B=[x.tobytes(),together(x)]+[seal(k[4:516],v[4:516],i) for i in (1,2)]
    B.extend([striped(B[m+1],m) for m in (1,2)])
    pos=[]
    for b in B:pos.append(f.tell());f.write(b)
    W=q.astype(float)@k.astype(float).T;W=np.exp(W-W.max(1)[:,None]);ref=W@v/W.sum(1)[:,None]
    arr=args(k,v,q);hk,hv,x,y,r=arr
    check(call(B[2],1,arr,10)==0);target=y.copy()
    zref=np.empty_like(q)
    check(dense(-1,0,hk.ctypes.data,hv.ctypes.data,len(hk),q.ctypes.data,len(q),zref.ctypes.data,B[0])==0)
    cases.append((l,pos,B,q,arr,ref,zref,target))
   f.flush();os.fsync(f.fileno())
  for tier in ['warm','cached']+(['direct'] if direct else []):
   fd=os.open(path,os.O_RDONLY|(os.O_DIRECT if tier=='direct' else 0)) if tier!='warm' else -1
   methods=['dense','full23','rans','palette']+(['taylor'] if fd<0 else ['r0','r5','r8','p5','p8'])
   for rep in range(12):
    rng.shuffle(cases)
    for l,pos,B,q,arr,ref,zref,target in cases:
     k,v,x,y,r=arr;z=np.empty_like(q)
     tr=np.zeros(9,'u4')
     cold=(k.ctypes.data,v.ctypes.data,len(k),x.ctypes.data,len(q),10,y.ctypes.data,tr.ctypes.data)
     rng.shuffle(methods)
     for name in methods:
      if name in ['dense','full23']:
       fptr=dense if name=='dense' else full.fullexact
       i=int(name=='full23')
       a=(fd,pos[i],k.ctypes.data,v.ctypes.data,len(k),q.ctypes.data,len(q),z.ctypes.data,B[i])
      elif name in ['rans','palette','taylor']:
       m=1+(name=='palette');i=m+1
       if fd>=0:fptr=filecall;a=(fd,pos[i],m,*cold)
       else:fptr=test if name!='taylor' else old;a=(B[i],len(B[i]),m,*cold)
      else:
       m=1+(name[0]=='p');i=m+3
       fptr=stream;a=(fd,pos[i],m,int(name[1:]),*cold)
      start=time.perf_counter_ns();rc=fptr(*a);us=(time.perf_counter_ns()-start)/1000
      check(rc==0)
      if i<2:
       check(np.array_equal(z.view('u4'),zref.view('u4')));w=z;blocks=len(B[i])//PAGE;calls=1
      else:
       check(name=='taylor' or np.array_equal(y,target));w=y/S
       if i>=4:blocks,calls=tr[7:9]
       else:
        blocks=tr[6];calls=1+np.count_nonzero(tr[:4]) if not tr[4] else 'multi'
      check((np.linalg.norm(w-ref,axis=1)<(.1 if i>=2 else .0001)*np.linalg.norm(ref,axis=1)).all())
      wr.writerow([l,len(q),tier,rep,name,us,blocks,calls if fd>=0 else 0])
   if fd>=0:os.close(fd)
def summarize():
 rows=list(csv.DictReader(open('wall.csv')))
 print('heads tier mode n median_us p95_us blocks_per_nine')
 for h in '13':
  for tier in ('warm','cached','direct'):
   for m in ('dense','full23','rans','palette','r0','r5','r8','p5','p8','taylor'):
    a=[x for x in rows if x['tier']==tier and x['heads']==h and x['method']==m]
    if not a:continue
    med,p95=np.percentile([float(x['us']) for x in a],[50,95])
    print(h,tier,m,len(a),round(med,2),round(p95,2),sum(int(x['blocks']) for x in a)//12)
if __name__=='__main__':
 import sys
 if '--stats' not in sys.argv:bench('--no-direct' not in sys.argv)
 summarize()
