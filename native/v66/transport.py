"""Interleave V planes from the newest page backwards. Meter every prefetched byte."""
from native_test import *
stream=libn.stream66
stream.argtypes=[c.c_int,c.c_long,num,num,*test.argtypes[3:]]
def striped(blob,m):
 h=(10+m)*PAGE
 return blob[:h]+b''.join(blob[h+j*PAGE:h+(j+1)*PAGE] for j in [3*p+l for l in range(3) for p in (3,2,1,0)])
def run():
 trials=0
 with tempfile.TemporaryFile() as f,open('transport.csv','w') as log:
  wr=csv.writer(log);wr.writerow('label heads t mode prefetch requests charged useful'.split())
  for l,k,v,q in samples():
   group=args(k,v,q);hk,hv,x,y,rep=group
   for m in (1,2):
    b=seal(k[4:516],v[4:516],m)
    f.seek(0);f.write(striped(b,m));f.flush()
    for t in (5,10,15):
     check(call(b,m,group,t)==0);res=y.copy()
     tr=np.zeros(9,'u4')
     for pf in range(13):
      y.fill(0);check(stream(f.fileno(),0,m,pf,hk.ctypes.data,hv.ctypes.data,len(hk),x.ctypes.data,len(q),t,y.ctypes.data,tr.ctypes.data)==0)
      check(np.array_equal(y,res) and np.array_equal(tr[:7],rep))
      n=10+m+max([pf]+[4*int(z)-j for j,z in enumerate(rep[:4]) if z])
      check(int(tr[7])==n and 1<=tr[8]<=4 and tr[7]>=rep[-1])
      wr.writerow([l,len(q),t,m,pf,tr[8],tr[7],tr[6]]);trials+=1
 print('prefix layout trials',trials)
if __name__=='__main__':run()
