from bench import *
import tempfile,mmap,hashlib,gc
# One contiguous record. Sidecar header and BF16 tail are included.
def record(k,v,i,m):
 h,p=build(k,v,m)
 info=struct.pack('<4sIIII',b'LT64',i,len(k),len(h),len(p))
 body=info+h+p
 total=(len(body)+4+4095)//4096*4096
 return body+struct.pack('<I',zlib.crc32(body))+bytes(total-len(body)-4)
def consume(mem,idx,q,verify):
 mv=memoryview(mem)
 magic,i,t,dh,sz=struct.unpack_from('<4sIIII',mv)
 check(magic==b'LT64' and i==idx and t in [544,545] and dh==512)
 end=20+dh+sz
 check(end+4<=len(mv) and (end+4099)//4096*4096==len(mv))
 h=bytes(mv[20:20+dh])
 check(all(h[j+17] in (0,1) and h[j+16]<=14 for j in range(0,512,64)))
 check(sz==(t-512)*256+sum(16384-4096*h[j+17] for j in range(0,512,64)))
 if verify:check(zlib.crc32(mv[:end])==struct.unpack_from('<I',mv,end)[0])
 addr=ptr(c.addressof(c.c_char.from_buffer(mem))+20+dh)
 return call(h,addr,q,t-512)[0]
def trial():
 with tempfile.TemporaryDirectory(dir='.') as tmp:
  fn=tmp+'/pages'
  pairs=[];costs=[]
  with open(fn,'wb') as f:
   for i,(_,k,v,q) in enumerate(samples()):
    ref=call(*build(k,v,'raw'),q,len(k)-512)[0]
    entries=[]
    for mode in ['raw','pal']:
     t0=time.perf_counter_ns()
     b=record(k,v,i,mode)
     costs.append((mode,(time.perf_counter_ns()-t0)*.001))
     entries.append((f.tell(),len(b)));f.write(b)
    pairs.append((q,ref,entries))
   f.flush();os.fsync(f.fileno())
  del k,v,ref,b
  gc.collect()
  print('one-time Python assembly medians us',*[np.median([x for m,x in costs if m==a]) for a in ['raw','pal']])
  with open('file.csv','w') as f:
   w=csv.writer(f);w.writerow('io pair case g mode bytes read_us total_us'.split())
   for kind in ['cached','direct']:
    try:fd=os.open(fn,os.O_RDONLY|(os.O_DIRECT if kind=='direct' else 0))
    except OSError:
     print('direct unavailable');continue
    buf=mmap.mmap(-1,147456)
    for rep in range(34):
     ids=list(range(len(pairs)));random.Random(1364+rep).shuffle(ids)
     for i in ids:
      q,ref,entries=pairs[i]
      for m in [0,1][::(-1 if (i+rep)%2 else 1)]:
       off,n=entries[m];b=memoryview(buf)[:n]
       t0=time.perf_counter_ns();got=os.preadv(fd,[b],off);t1=time.perf_counter_ns()
       check(got==n)
       a=consume(b,i,q,True)
       t2=time.perf_counter_ns()
       check(a.tobytes()==ref.tobytes())
       if rep>=2:w.writerow([kind,rep,i,len(q),m,n,(t1-t0)*.001,(t2-t0)*.001])
       b.release()
    os.close(fd);buf.close()
if __name__=='__main__':trial()
