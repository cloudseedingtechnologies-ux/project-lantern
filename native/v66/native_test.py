from exercise import *
import ctypes as c,time
ptr=c.c_void_p;num=c.c_uint
libn=c.CDLL('./native.so');test=libn.gate66
test.argtypes=[ptr,num,num,ptr,ptr,num,ptr,num,num,ptr,ptr]
def args(k,v,q):
 kh,vh=[raw(np.vstack((x[:4],x[516:]))) for x in [k,v]]
 x=q.astype(float)*Q
 check(np.array_equal(x,np.rint(x)))
 return kh,vh,x.astype('i8'),np.empty(x.shape,'i8'),np.zeros(7,'u4')
def call(blob,mode,arr,t):
 k,v,q,y,r=arr
 return test(blob,len(blob),mode,k.ctypes.data,v.ctypes.data,len(k),q.ctypes.data,len(q),t,y.ctypes.data,r.ctypes.data)
def checkread(k,v,q,t,blob,m,arr):
 kh,vh,x,y,r=arr
 slots,stage,moves,cnt=r[:4],*r[4:]
 check(11+int(m==2)+sum(int(j) for j in slots)==cnt)
 check(call(blob,m,arr,t)==0)
 st=Store(lambda j,n:blob[j*PAGE:(j+n)*PAGE],m)
 check(np.array_equal(raw(st.k),raw(k[4:516])))
 lohi=list(weights(np.vstack([val(kh),st.k]),q))
 hot=scaled(val(vh))<<15
 Y=[(st.get(j,int(i)),i) for j,i in enumerate(slots)]
 for i,(w,lo,hi) in enumerate(lohi):
  M=dot(w[:len(kh)],hot);E=(hi-lo)*256*S
  for j,(a,s) in enumerate(Y):
   t0=len(kh)+128*j;b=w[t0:t0+128]
   E+=charge(b,st.meta[j][-1][s]);M+=dot(b,a if s!=3 else scaled(val(a))<<15)
  check(passes(M.tolist(),y[i]/S,E,Fraction(t,100),lo,hi))
def run():
 changes=0;trials=0
 old=[x for x in csv.DictReader(open('decisions.csv')) if x['policy']=='adjust' and x['cap']=='clip']
 with open('native.csv','w') as out,open('timings.csv','w') as tm,open('test.dat','wb') as bins:
  write=csv.writer(out);write.writerow('label mode heads t a b c d stages adjusts blocks maxerr'.split())
  clock=csv.writer(tm);clock.writerow('label mode t rep us'.split())
  for ix,(l,k,v,q) in enumerate(samples()):
   arr=args(k,v,q)
   frames=[seal(k[4:516],v[4:516],m) for m in [1,2]]
   refs=[ref(k.astype(float),v.astype(float),a.astype(float)) for a in q]
   for m,blob in enumerate(frames,1):
    bins.write(struct.pack('<4I',m,len(blob),len(arr[0]),len(q))+blob+b''.join(a.tobytes() for a in arr[:3]))
   for it,t in enumerate([5,10,15]):
    answer=None
    for m,b in enumerate(frames,1):
     check(call(b,m,arr,t)==0)
     checkread(k,v,q,t,b,m,arr)
     if answer is None:answer=arr[3].copy()
     else:check(np.array_equal(arr[3],answer))
     err=exact_err(arr[3]/S,refs,t/100)
     r=arr[4];changes+=int(any(int(old[3*ix+it][a])!=r[i] for i,a in enumerate('abcd')))
     write.writerow([l,m,len(q),t,*r,round(err,10)])
     trials+=len(q)
    for rep in range(8):
     for m in ([1,2] if rep%2==0 else [2,1]):
      b=frames[m-1];start=time.perf_counter_ns()
      for _ in range(4):check(call(b,m,arr,t)==0)
      us=(time.perf_counter_ns()-start)/4000
      clock.writerow([l,m,t,rep,us])
 print('heads checked',trials,'changed group levels',changes)
if __name__=='__main__':run()
