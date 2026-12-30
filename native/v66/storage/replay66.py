"""Place beside V65 pilot.py, legacy.py, inputs.py and control.csv. CPU only."""
import csv,itertools,zlib,struct,os,tempfile
import numpy as np
from keys66 import encode_keys,decode_keys,check
from pilot import bound, norm, samples
import legacy as old
B=4096
MAGIC=b'L66A'
states=np.array(list(itertools.product(range(6),repeat=4)))
def reconstruct(h,p,l):
 top,n=struct.unpack_from('<BB',h)
 check(len(h)==832 and n<=8 and zlib.crc32(h[:828])==struct.unpack_from('<I',h,828)[0])
 exc=[struct.unpack_from('<HB',h,786+3*i) for i in range(n)]
 arr=np.frombuffer(h,'<f8',95,26)
 code=np.zeros((128,64),int)
 for j in range(1,l+1):
  if j==5:continue
  a=int(old.lev[j-1])*1024;b=int(old.lev[j])*1024
  check(zlib.crc32(p[a:b])==struct.unpack_from('<I',h,2+4*j)[0])
  for d,bit in enumerate(np.unpackbits(np.frombuffer(p[a:b],'u1')).reshape(-1,128,64)):
   code|=bit.astype(int)<<(15-int(old.lev[j-1])-d)
 return old.decode(code,old.lev[l],arr[:64],top,arr[64:80],exc)
def seal(k,v):
 parts=old.seal(k,v);headers=[];values=[]
 for j in range(4):
  h,key,*planes=parts[1+7*j:8+7*j]
  check(len(key)==12352 and not planes[-1])
  a=v[4+128*j:132+128*j];p=b''.join(planes)
  caps=[]
  for l in range(5):
   E=a-reconstruct(h,p,l);G=E.T@E
   caps.extend([np.linalg.norm(G@G)**.25,norm(E).max(),norm(E.sum(0))])
  check(np.array_equal(a,reconstruct(h,p,5)))
  h=h[:666]+np.array(caps,'<f8').tobytes()+h[786:828]
  headers.append(h+struct.pack('<I',zlib.crc32(h)))
  values.append(p)
 # Byte shuffle the numeric fields from each header for lossless compression.
 y=np.frombuffer(b''.join(headers),'u1').reshape(4,832)
 side=y[:,26:786].reshape(-1,8).T.tobytes()+y[:,:26].tobytes()+y[:,786:].tobytes()
 return zlib.compress(side,9),values
def shuffled(z):return np.ascontiguousarray(z).view('u1').reshape(-1,2).T.tobytes()
def duplicate(v):
 uniq,inv=np.unique(v,axis=0,return_inverse=True)
 if len(uniq)>256:return None
 return inv.astype('u1').tobytes()+zlib.compress(shuffled(uniq),9)
def frame(key,body,mode):
 x=struct.pack('<4sIII',MAGIC,len(key),len(body),mode)+key+body
 x+=struct.pack('<I',zlib.crc32(x))
 return x+bytes(-len(x)%B)
def open_frame(buf):
 magic,n,h,mode=struct.unpack_from('<4sIII',buf)
 end=16+n+h;check(magic==MAGIC and mode in (0,1) and end+4<=len(buf))
 check(zlib.crc32(buf[:end])==struct.unpack_from('<I',buf,end)[0] and not any(buf[end+4:]))
 k=decode_keys(buf[16:16+n]);m=buf[16+n:end]
 if mode:
  u=zlib.decompress(m[512:])
  check(len(u)%128==0 and 0<len(u)<=32768)
  words=np.frombuffer(u,'u1').reshape(2,-1).T.copy().view('<u2').reshape(-1,64)
  return k,words[np.frombuffer(m,'u1',512)]
 u=zlib.decompress(m);check(len(u)==3328)
 arr=np.frombuffer(u,'u1')
 side=arr[:3040].reshape(8,-1).T.reshape(4,760)
 z=np.column_stack((arr[3040:3144].reshape(4,-1),side,arr[3144:].reshape(4,-1)))
 return k,[a.tobytes() for a in z]
class Reader:
 def __init__(self,fd):self.f=fd;self.seen={}
 def get(self,i,n):
  for j in range(i,i+n):
   if j not in self.seen:
    self.seen[j]=os.pread(self.f,B,j*B);check(len(self.seen[j])==B)
  return b''.join(self.seen[j] for j in range(i,i+n))
 def start(self):
  _,n,m,mode=struct.unpack_from('<4sIII',self.get(0,1))
  self.offset=(20+n+m+B-1)//B
  return open_frame(self.get(0,self.offset))
def control(reader,k,v,q,t):
 key,headers=reader.start()
 check(np.array_equal(key,old.raw(k[4:516])))
 z=q.astype(float)@np.vstack((k[:4],old.val(key),k[516:])).T
 w=np.exp(z-z.max(1)[:,None]);w/=w.sum(1)[:,None]
 hot=w[:,:4]@v[:4]+w[:,516:]@v[516:]
 M=[];C=[];base=hot.copy()
 for j,h in enumerate(headers):
  W=w[:,4+j*128:132+j*128]
  d=np.frombuffer(h,'<f8',95,26);base+=W.sum(1)[:,None]*d[:64]
  C.append(bound(W,np.vstack((d[80:].reshape(5,3),np.zeros(3))),True))
  M.append(W)
 bounds=np.array(C).transpose(0,2,1)[np.arange(4),states].sum(1)
 cost=np.minimum(old.lev[states],12).sum(1)*1024
 charge=((old.lev[states]+3)//4).sum(1)
 s=np.zeros(4,int);y=base
 for step in range(3):
  valid=(states>=s).all(1)&(bounds<=t*norm(y)*(.96 if step==0 else .95)).all(1)
  a=np.argmin(np.where(valid,cost+charge*2000000,10**10)) if step<2 else -1
  s=states[a]
  Y=[]
  for j,l in enumerate(s):
   p=reader.get(reader.offset+j*3,min(3,(int(old.lev[l])+3)//4))
   Y.append(M[j]@reconstruct(headers[j],p,l))
  y=hot+np.array(Y).sum(0)
  if (bounds[a]<=t*norm(y)).all():break
 check((bounds[a]<=t*norm(y)).all())
 check(len(reader.seen)==reader.offset+charge[a])
 return 13+int(charge[a]),step,len(reader.seen),''.join(map(str,s))
def main(fast=False):
 global encode_keys,decode_keys,MAGIC
 MAGIC=b'L66P' if fast else b'L66A'
 from keys66 import encode_keys,decode_keys
 if fast:
  from test3 import pack3 as encode_keys, unpack3 as decode_keys
 oldrows=list(csv.DictReader(open('control.csv')))
 oldrows=[r for r in oldrows if r['sector']=='2']
 count=0;bad=0;tot=np.zeros(3,int);exact=0
 with open('fast66.csv' if fast else 'storage66.csv','w') as f:
  writer=csv.writer(f)
  writer.writerow('label tau keys_B side_B start_B baseline repacked duplicate_or_repacked stages code_indices'.split())
  for label,k,v,q in samples():
   key=encode_keys(old.raw(k[4:516]));side,planes=seal(k,v)
   head=frame(key,side,0);rows=old.raw(v[4:516]);d=duplicate(rows)
   use=d is not None and len(frame(key,d,1))<=(16+int(fast))*B
   blob=frame(key,d,1) if use else head+b''.join(planes)
   for x in [head]+([blob] if use else []):
    for j in range(0,len(x),B):
     u=bytearray(x);u[j+17]^=1
     try:open_frame(bytes(u))
     except ValueError:bad+=1
     else:raise ValueError('fault missed')
   with tempfile.TemporaryFile() as stream,tempfile.TemporaryFile() as alt:
    stream.write(head+b''.join(planes));stream.flush()
    if use:alt.write(blob);alt.flush()
    for t in [.05,.1,.15]:
     prev,step,reads,levels=control(Reader(stream.fileno()),k,v,q,t)
     r=oldrows[count];check(r['label']==label and float(r['tau'])==t and prev==int(r['blocks']) and step==int(r['steps']))
     count+=1
     if use:
      reader=Reader(alt.fileno());a,b=reader.start()
      check(np.array_equal(a,old.raw(k[4:516])) and np.array_equal(b,rows))
      new=len(reader.seen);exact+=1
     else:new=reads
     writer.writerow([label,t,len(key),len(side),20+len(key)+len(side),prev,reads,new,step,levels])
     tot+=[prev,reads,new]
 print('groups, exact-V bypasses, corruptions caught',count,exact,bad)
 print('baseline model / packed pread / duplicate-aware pread',*tot)
 check(count==54 and tot[0]==1055 and tot[1]<tot[0] and tot[2]<tot[1])
if __name__=='__main__':main();main(True)
