"""Prepare fixed development templates. No random draw and no candidate reader.
Control search is deliberately fitted to the older geometry. See README.md.
"""
import json,sys,math,itertools
from pathlib import Path
from hashlib import sha256
from decimal import Decimal as B, getcontext
h=Path(__file__).resolve().parent
sys.path.insert(0,str(h))
from pilot import F,base,apply,log
def require(ok,text):
 if not ok:raise ValueError(text)
def load(p):
 return json.loads(p.read_bytes())
def packet_basis():
 path=h.parent/'marked_probe'/'candidate.json'
 require(sha256(path.read_bytes()).hexdigest()=='b9a88244e9372de36d9a16573e6ab1eb89626d1a7ae02e0d1c0196e13e7ba040','prior')
 d,e,(x,y,_,_)=load(path)
 a=[128*min(i,j)-abs(k)for i,j,k in zip(d,e,x)]
 correction=[(40,9,-1),(42,3,-1),(40,16,1)]
 for n,k,s in correction:
  for i,u in enumerate(base(n),k):y[i]+=s*u
 rem=[u-abs(v)for u,v in zip(a,y)]
 require(min(rem)==48,'headroom')
 options={}
 for j in (34,35,36):
  for k in range(257-len(base(j))):
   vec=apply([0]*256,j,(),k,1,rem)
   if vec is not None:options[j,k]=vec
 pairs=[(s,t)for s,t in itertools.combinations(options,2) if all(abs(i)+abs(j)<=r for i,j,r in zip(options[s],options[t],rem))]
 # Development alias filters. One prior F226 projection alone, no actual candidate or grade.
 S=1<<480; w=[S];step=int(B(S)*(B(1)/512).exp())
 for k in range(255):w.append(w[-1]*step>>480)
 def value(c):
  return tuple(sum(a*b for a,b in zip(c,t))for t in (w,w[::-1]))
 a,b,x0,y0=map(value,[d,e,x,y])
 v={t:value(vec)for t,vec in options.items()}
 def same(s,t):
  for j in range(2):
   for m,n,o in itertools.product([1,-1],repeat=3):
    z=(x0[j]+m*y0[j]+n*v[s][j]+o*v[t][j])<<352
    if z//a[j]!=z//b[j]or -z//a[j]!=-z//b[j]:return False
  return True
 aliases=[i for i,p in enumerate(pairs)if same(*p)]
 require(len(pairs)==4906 and len(aliases)==719,'counts')
 return dict(counts=[d,e],coordinates=[x,y],choices=pairs,aligned=aliases)
def contact_basis():
 Z=load(h/'z.json');W=load(h/'w.json')
 X,Y=load(h/'side.json')
 def col(n,seq,limits):
  c=[0]*256
  for extra,k,s in seq:
   c=apply(c,n,tuple(extra),k,s,limits)
   require(c is not None,'matching capacity')
  return c
 def same_sign(a,b):return (a>0)==(b>0)
 groups={}
 for i in [0,2]:
  _,zg,n=Z[i]
  z=col(n,zg,[1024-abs(k)for k in X])
  viewed=set();choices=[[],[]]
  for mag,test,seq,w0,src in W:
   if src!=i or log(mag)>-342 or len(choices[int(test)])>=16:continue
   c=col(w0,seq,[1024-abs(k)for k in Y])
   if tuple(c)in viewed:continue
   viewed.add(tuple(c))
   choices[int(test)].append([w0,seq])
  require(min(map(len,choices))>=10,'selection count')
  groups[i]=dict(third=[n,zg],fourth=choices)
 return dict(coordinates=[X,Y],classes=list(groups.values()))
def main():
 b=json.dumps(dict(F=F,packet=packet_basis(),contact=contact_basis()),sort_keys=True,separators=(',',':')).encode()+b'\n'
 if sys.argv[1:]==['--write']:
  with (h/'data.json').open('xb')as out:out.write(b)
 require((h/'data.json').read_bytes()==b,'replay')
 print(sha256(b).hexdigest(),len(b))
if __name__=='__main__':main()
