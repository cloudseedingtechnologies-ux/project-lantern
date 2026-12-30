"""Independent finite experiment using a shared basis of finite differences."""
import sys,itertools
sys.path.insert(0,'../lens_audit')
from explore import *
from math import isqrt,exp
ps=basis(factors(13))
def accum(c):return sum(x*w for x,w in zip(c,W))
def opposite(c):return sum(x*w for x,w in zip(c,reversed(W)))
def active_remainder(v,sign=1):
 return v.bit_length() if v else 0
def grow(p,shift):
 return [0]*shift+p+[0]*(256-len(p)-shift)
def counts(j,shift,seed):
 p=grow(ps[j][0],shift)
 q=2048-sum(map(abs,p))//2
 base=[q//256]*256
 extra=q%256
 lo=(256-extra)*seed//10
 for i in range(lo,lo+extra):base[i]+=1
 return [x+max(-y,0) for x,y in zip(base,p)], [x+max(y,0) for x,y in zip(base,p)],base

def gen(target,first,last,idx=0,only_pos=False):
 p,v=ps[first]
 base=(target+v[idx]//2)//v[idx]
 delta=target-base*v[idx]
 c=[x*base for x in grow(p,idx)]
 hist=[]
 for j in range(first,last+1):
  p,v=ps[j]
  b,a,m=correction(v,delta)
  if only_pos and m*(v[a]-v[b])>delta and j==last:
   if m>0:a-=1
   else:a+=1
   if a<0 or a>=len(v):break
  for i,z in enumerate(p):c[i+a]+=z*m;c[i+b]-=z*m
  delta-=m*(v[a]-v[b])
  hist.append((a,b,m))
  if m and max(map(abs,c))>2000:break
 return c,hist
def solve(d0,d1,low):
 d=accum(d0);diff=accum(d1)-d
 target=(10*d)//(11<<126)
 cap=[v*128 for v in low]
 def ok(c):return all(abs(x)<=l for x,l in zip(c,cap))
 def score(c):
  V=accum(c)<<126
  return d*d+2*d*(V-d)-99*(V-d)**2
 for end in [37,36,35,34,38,39]:
  for st in [17,18]:
   for idx in range(0,len(ps[st][1]),5):
    co,hist=gen(target,st,end,idx)
    v=accum(co)<<126
    if 11*v-10*d<=0 or not ok(co):continue
    neg=(opposite(co)<<126)/opposite(d0)
    if not 0.3<abs(neg)<14:continue
    if ((v<<226)//d)!=((v<<226)//(d+diff)):continue
    if ((opposite(co)<<352)//opposite(d0))!=((opposite(co)<<352)//opposite(d1)):continue
    goal=score(co)-diff*d*9
    if goal<=0:continue
    print('P',st,idx,end,'max',max(map(abs,co)), 'gap',log2(goal)-2*log2(d), 'opp',neg)
    sides=[]
    for lane in range(3):
     aim=isqrt(goal//99)>>126
     best=None
     js=next((ix for ix,(p,v) in enumerate(ps) if v[0]<aim),len(ps)-1)
     for j in range(max(1,js-2),min(len(ps),js+1)):
      for idx2 in range(0,len(ps[j][1]),4):
       if aim//ps[j][1][idx2]>10:continue
       for end2 in range(38,min(44,len(ps))):
        ca,hs=gen(aim,j,end2,idx2)
        res=goal-99*(accum(ca)<<126)**2
        if ok(ca)and res>0 and (not best or res<best[0]):best=res,ca,(j,end2,idx2)
     if not best:break
     goal,side,tag=best
     print(' side',tag,'gap',log2(goal)-2*log2(d),'max',max(map(abs,side)))
     sides.append(side)
     if goal<diff*d:
      for i in range(2-lane):sides.append(grow(ps[39][0],i))
      chk=99*sum((accum(c)<<126)**2 for c in sides)
      if score(co)-chk>0 and (d+diff)**2+2*(d+diff)*(v-d-diff)-99*(v-d-diff)**2-chk<0:
       return [co,*sides]
if __name__=='__main__':
 import json
 for s in [4,5,3,2,1,0,6,7,8,9,10]:
  d0,d1,low=counts(32,35,s)
  print('try',s,'delta',log2(accum(d1)-accum(d0))-log2(accum(d0)),flush=True)
  result=solve(d0,d1,low)
  if result:
   with open('candidate.json','x') as f:json.dump([d0,d1,result],f)
   break
