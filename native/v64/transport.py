"""Paired serial file reads. Arrays intentionally released before file replay."""
from filebench import *
def emit(k,v,q,mode,i):
 h=[];p=[]
 for x in (k,v):
  for a in raw(x).reshape(-1,128,64):
   e,b=enc(a,mode==0);h.append(e);p.append(b)
 h=b''.join(h);p=b''.join(p)
 y=call(h,p,q,0)[0]
 a=struct.pack('<4sIII',b'KV64',i,len(h),len(p))+h+p
 a+=struct.pack('<I',zlib.crc32(a))
 return a+bytes(-len(a)%4096),y
def create(fn):
 rng=np.random.default_rng(639);ids=[]
 with open(fn,'wb') as f:
  for label,k,v,q in samples():
   for n in (512,4096):
    def mix(a):
     a=a[4:516].reshape(4,128,64)
     # Repeat permuted archive pages. Throughput workloads only.
     return np.vstack([a[rng.permutation(4)].reshape(-1,64) for _ in range(n//512)])
    key,val=mix(k),mix(v);pair=[];ref=None
    for mode in (0,1):
     b,y=emit(key,val,q,mode,len(ids))
     if ref is not None:check(y.tobytes()==ref.tobytes())
     ref=y;pair.append((f.tell(),len(b)));f.write(b)
    ids.append((q,ref,pair,n))
  f.flush();os.fsync(f.fileno())
 return ids
def validate(b,i,crc):
 magic,j,h,p=struct.unpack_from('<4sIII',b)
 check(magic==b'KV64' and i==j and h in (512,4096))
 end=16+h+p
 check(end+4<=len(b) and (end+4099)//4096==len(b)//4096)
 a=b[16:16+h].tobytes()
 if crc:check(zlib.crc32(b[:end])==struct.unpack_from('<I',b,end)[0])
 for m in range(0,h,64):
  check(a[m+17]<2 and a[m+16]<=14)
  for x in range(m+18,m+18+3*a[m+16],3):check(a[x]<128 and a[x+1]<64)
 check(p==16384*(h//64)-4096*sum(a[17::64]))
 return a,ptr(c.addressof(c.c_char.from_buffer(b))+16+h)
def measure():
 with tempfile.TemporaryDirectory(dir='.') as tmp,open('transport.csv','w') as out:
  fn=tmp+'/test';ids=create(fn);gc.collect()
  w=csv.writer(out);w.writerow('kind n g crc round idx mode bytes io_us validation_us compute_us total_us'.split())
  for kind in ['cached','direct']:
   try:fd=os.open(fn,os.O_RDONLY|(os.O_DIRECT if kind=='direct' else 0))
   except OSError:print('no direct');continue
   buf=mmap.mmap(-1,2**21)
   for rep in range(18):
    order=list(itertools.product(range(len(ids)),[0,1]));random.Random(901+rep).shuffle(order)
    for i,crc in order:
     q,y,pair,n=ids[i]
     for m in [0,1][::1 if (i+rep+crc)%2 else -1]:
      off,l=pair[m];b=memoryview(buf)[:l]
      t=time.perf_counter_ns;u=t();got=os.preadv(fd,[b],off);r=t()
      check(got==l);h,p=validate(b,i,crc);v=t()
      a,_=call(h,p,q,0);z=t()
      check(a.tobytes()==y.tobytes())
      if rep>=2:w.writerow([kind,n,len(q),crc,rep,i,m,l,(r-u)/1000,(v-r)/1000,(z-v)/1000,(z-u)/1000])
      b.release()
   os.close(fd);buf.close()
if __name__=='__main__':measure()
