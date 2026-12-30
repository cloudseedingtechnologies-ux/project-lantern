"""Materialize the 25-block layouts and replay their prefix reads in memory."""
from pilot import *
from stripe import blocks
import re
def layout(pages,paired):
 directory=b''.join(h+k[:64]+a[:64] for h,k,a,*_ in pages)
 data=[directory]+[k[i:i+4096] for h,k,*_ in pages for i in (64,4160,8256)]
 data.extend(p[2][64:] for p in pages)
 if paired:
  for j in (0,2):
   for t in (3,5,7,9):
    data.append(b''.join(x for p in pages[j:j+2] for x in p[t:t+2]))
 else:
  for p in pages:data.extend([b''.join(p[3:7]),b''.join(p[7:11])])
 check(len(data)==25 and all(len(x)==4096 for x in data))
 return b''.join(data)
def read(buf,L,paired):
 seen={}
 def get(i):
  if i not in seen:seen[i]=buf[4096*i:4096*(i+1)]
  return seen[i]
 pages=[]
 for j,l in enumerate(L):
  d=get(0)[1024*j:1024*j+1024];h=d[:896]
  check(zlib.crc32(h[:832])==struct.unpack_from('<I',h,832)[0])
  crc=struct.unpack_from('<10I',h,728)
  k=d[896:960]+b''.join(get(1+j*3+i) for i in range(3))
  p=[h,k]
  if l:p.append(d[960:]+get(13+j))
  for i in range(l-4):
   if paired:
    seg=get(17+4*(j//2)+i//2);o=2048*(j%2)+1024*(i%2)
   else:
    seg=get(17+j*2+i//4);o=1024*(i%4)
   p.append(seg[o:o+1024])
  for i,part in enumerate(p[1:]):check(zlib.crc32(part)==crc[i])
  pages.append(p)
 check(len(seen)==(blocks(L) if paired else 13+sum((x+3)//4 for x in L)))
 return pages,len(seen)
def test():
 rows=list(csv.DictReader(open('results.csv')))
 for paired in (False,True):
  counts=0;cases=0;ng=0
  for label,k,v,q in samples():
   pages=[seal(k[j:j+128],v[j:j+128]) for j in range(4,516,128)]
   buf=layout(pages,paired)
   check(read(buf,[12]*4,paired)[0]==pages)
   for i in range(25):
    bad=bytearray(buf);bad[4096*i]^=1
    try:read(bytes(bad),[12]*4,paired)
    except ValueError:ng+=1
    else:raise ValueError('corruption accepted')
   for x in rows:
    if x['label']==label and int(x['clip'])==3+paired:
     L=list(map(int,re.findall(r'\d+',x['levels'])))
     copied,n=read(buf,L,paired)
     check(all(a==p[:len(a)] for a,p in zip(copied,pages)))
     counts+=n;cases+=1
  print('paired',paired,'cases',cases,'blocks',counts,'corruptions rejected',ng)
if __name__=='__main__':test()
