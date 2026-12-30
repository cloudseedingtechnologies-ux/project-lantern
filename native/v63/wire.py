"""CPU research replay. The decoder only receives serialized bytes and Q."""
import numpy as np,runpy,itertools,struct,zlib,csv
from load import data
from pathlib import Path
v=runpy.run_path('384.py')
bf=v['bf16_rne_f32']
def samples():
 for i,(m,k,x,q) in enumerate(v['unpack_embedded_heldout_traces']()):
  yield '384_'+m['model']+str(i),bf(k),bf(x),q
 for label,k,x,Q in data():
  for j,q in enumerate(Q):yield '379_'+label[:4]+label.split('_L')[1].split('_')[0]+'_'+str(j),bf(k[:544+j]),bf(x[:544+j]),q
def check(b):
 if not b:raise ValueError()
def raw(z):return (z.view('<u4')>>16).astype('<u2')
def val(z):return (z.astype('<u4')<<16).view('<f4').astype(float)
norm=lambda x: np.linalg.norm(x,axis=-1)
lev=np.array([0,4,6,8,12,16])
def decode(code,l,m,top,lut,exc):
 if l>=6 and exc:
  code=code.copy()
  for j,b in exc:code.flat[j]|=b
 if l==0:return np.broadcast_to(m,(128,64))
 if l==4:d=lut[code>>12]
 else:
  e=((code>>12)&7)|((code>>8)&8)|((code&15)<<4)
  a=((code>>4)&127)
  if l<16:
   # missing fraction bits midpoint
   u=max(0,12-int(l))
   if u:a=a+(1<<(u-1))
  d=val((code&32768)|(((top-e)&255)<<7)|a)
  if l==16 or (l==12 and exc is not None):return d
 return m+(d-d.mean(0))
def keypack(k):
 z=raw(k).astype(int);e=(z>>7)&255
 r=e.max()-e
 exc=np.flatnonzero(r>15)
 if len(exc)>20:return raw(k).tobytes()
 b=struct.pack('<BB',int(e.max()),len(exc))
 for i in exc:b+=struct.pack('<HB',int(i),int(r.flat[i]>>4))
 # 8 sign+fraction bits per coordinate plus packed 4-bit exponent offsets
 return b.ljust(64,b'\0')+((z>>8&128)|(z&127)).astype('u1').tobytes()+((r[:,::2]&15)|((r[:,1::2]&15)<<4)).astype('u1').tobytes()
def keyunpack(b):
 if len(b)==16384:return np.frombuffer(b,'<u2').reshape(128,64)
 check(len(b)==12352 and b[1]<=20)
 z=np.frombuffer(b,'u1',8192,64).astype(int)
 d=np.frombuffer(b,'u1',4096,8256).astype(int)
 r=np.stack([d&15,d>>4],1).ravel()
 for i in range(b[1]):
  j,v=struct.unpack_from('<HB',b,2+3*i);r[j]|=v<<4
 check(r.max()<=b[0])
 return (((z&128)<<8)|((b[0]-r)<<7)|(z&127)).astype('<u2').reshape(128,64)
def seal(k,x):
 def hx(z):return raw(np.concatenate((z[:4],z[516:]))).tobytes()
 packets=[hx(k)+hx(x)]
 for start in range(4,516,128):
  a=x[start:start+128].astype(float)
  z=raw(x[start:start+128]).astype(int);e=(z>>7)&255;top=int(e.max());r=top-e
  c=(z&32768)|((r&7)<<12)|((r&8)<<8)|((z&127)<<4)|(r>>4)
  lut=np.array([a[c>>12==i].mean() if (c>>12==i).any() else 0 for i in range(16)])
  exc=[(int(i),int(c.flat[i]&15)) for i in np.flatnonzero(c&15)]
  if len(exc)>8:exc=None
  m=a.mean(0);caps=[]
  for l in lev:
   partial=(c>>int(16-l))<<int(16-l)
   E=a-decode(partial,l,m,top,lut,exc)
   if l==16:check((E==0).all())
   caps.append([np.sqrt(abs(E@E.T).sum(1).max()),norm(E).max(),norm(E.sum(0))])
  parts=[keypack(k[start:start+128])]
  check(np.array_equal(keyunpack(parts[0]),raw(k[start:start+128])))
  planes=((c.ravel()[None,:]>>np.arange(15,-1,-1)[:,None])&1)
  for i,j in zip(lev,lev[1:]):parts.append(np.packbits(planes[i:j]).tobytes())
  if exc is not None:parts[-1]=b''
  header=struct.pack('<BB6I',top,255 if exc is None else len(exc),*map(zlib.crc32,parts))+np.concatenate((m,lut,np.ravel(caps[:5]))).astype('<f8').tobytes()
  for j,b in (exc or []):header+=struct.pack('<HB',j,b)
  check(len(header)<=828)
  header=header.ljust(828,b'\0')
  header+=struct.pack('<I',zlib.crc32(header))
  packets.extend([header.ljust(832,b'\0')]+parts)
 return packets
class Link:
 def __init__(self,packets):
  self.packets=packets;self.seen=set();self.bytes=0
 def get(self,i):
  check(i not in self.seen);self.seen.add(i)
  b=memoryview(self.packets[i]).tobytes()
  self.bytes+=len(b);return b
def route(link,q,t,ratio=.78):
 h=val(np.frombuffer(link.get(0),'<u2')).reshape(2,-1,64)
 pages=[];keys=[];cache={};q=q.astype(float)
 def fetch(p,s):
  b=link.get(2+p*7+s);check(zlib.crc32(b)==pages[p][1][s]);return b
 for p in range(4):
  b=link.get(1+p*7)
  check(len(b)==832 and zlib.crc32(b[:828])==struct.unpack_from('<I',b,828)[0])
  top,nexc,*crc=struct.unpack_from('<BB6I',b)
  check(nexc<=8 or nexc==255)
  exc=None if nexc==255 else [struct.unpack_from('<HB',b,786+3*i) for i in range(nexc)]
  z=np.frombuffer(b,'<f8',95,26)
  pages.append((top,crc,z[:64],z[64:80],np.vstack((z[80:].reshape(5,3),np.zeros(3))),exc))
  keys.append(val(keyunpack(fetch(p,0))))
 k=np.vstack([h[0],*keys])
 z=q@k.T;w=np.exp(z-z.max(1,keepdims=True));w/=w.sum(1,keepdims=True)
 hot=w[:,:h.shape[1]]@h[1];W=w[:,h.shape[1]:].reshape(len(q),4,128)
 C=[];base=hot.copy()
 for p,(_,_,m,_,caps,exc) in enumerate(pages):
  a=W[:,p];base+=a.sum(1)[:,None]*m
  u=a.mean(1)[:,None];v=np.median(a,axis=1)[:,None]
  C.append(np.minimum(norm(a-u)[:,None]*caps[:,0]+u*caps[:,2],abs(a-v).sum(1)[:,None]*caps[:,1]+v*caps[:,2]))
 C=np.stack(C,1)
 # metadata-only exhaustive planner over 1296 routes for this four-page experiment
 states=np.array(list(itertools.product(range(6),repeat=4)))
 costs=lev[states].sum(1)
 bounds=sum(C[:,p,states[:,p]] for p in range(4))
 def choose(limit,st):
  good=(bounds<=limit[:,None]).all(0)&(states>=st).all(1)
  return states[np.argmin(np.where(good,costs,999))]
 st=choose(ratio*t*norm(base),0);first=st.copy();steps=0
 code=np.zeros((4,128,64),int);prev=np.zeros(4,int)
 while True:
  y=hot.copy()
  for p,(top,_,m,lut,_,exc) in enumerate(pages):
   for s in range(prev[p]+1,st[p]+1):
    if s==5 and exc is not None:continue
    bits=np.unpackbits(np.frombuffer(fetch(p,s),'u1')).reshape(-1,128,64)
    for j,bit in enumerate(bits):code[p]|=bit.astype(int)<<(15-int(lev[s-1])-j)
   y+=W[:,p]@decode(code[p],lev[st[p]],m,top,lut,exc)
  B=sum(C[:,p,st[p]] for p in range(4))
  if (B<=norm(y)*t/(1+t)).all():break
  prev=st;st=choose(.8*t*norm(y)/(1+t),prev)
  if (prev==st).all() or steps>=1:st=np.full(4,5)
  steps+=1
 return y,B,lev[first],lev[st],steps
