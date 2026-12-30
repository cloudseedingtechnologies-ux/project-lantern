from itertools import combinations_with_replacement
from math import factorial
from bisect import bisect_left
W=1<<320
DEG=46
L=210
A=factorial(L)
co=[(A//factorial(i)) <<(9*(L-i))for i in range(L+1)]
def exp(s):
 if not s:return W
 t=0
 for c in reversed(co):
  t=-s*t+c
 return (t*W)//(A << (9*L))-1
def digest(q):
 w=[exp(i*q)for i in range(DEG+1)]
 a=sorted((w[i]+w[j]+w[k]+w[l],(i,j,k,l))for i,j,k,l in combinations_with_replacement(range(DEG+1),4))
 near=min((a[i][0]-a[i-1][0],i)for i in range(1,len(a)))
 levels={-1:(near[0],near[1]-1,near[1])}
 vals=[r[0] for r in a]
 for i in range(1,len(a)):
  v=vals[i]-vals[i-1]
  r=320-v.bit_length()
  if r not in levels:levels[r]=(v,i-1,i)
 for r in range(1,31):
  v=W>>r
  for i in range(0,len(a),242):
   j=bisect_left(vals,vals[i]+v)
   if j<len(a) and vals[j]-vals[i]<=v+v//3:
    levels[r]=(vals[j]-vals[i],i,j)
    break
 pick=[]
 for r in range(2,31,2):
  if r not in levels:continue
  v,i,j=levels[r]
  if v<=near[0]*2:continue
  pick.append([a[j][1],a[i][1]])
 v,i,j=levels[-1]
 pick.append([a[j][1],a[i][1]])
 return pick
def mul(a,b):
 out=[0]*(len(a)+len(b)-1)
 for i,u in enumerate(a):
  if u:
   for j,v in enumerate(b):out[i+j]+=u*v
 return out
def coeff(pair):
 out=[0]*(DEG+1)
 for i in pair[0]:out[i]+=1
 for i in pair[1]:out[i]-=1
 return out
def check(q,x):
 w=[exp(i*q) for i in range(257)]
 b=[1];prev=W;res=[0]*257;used=0
 for n in range(5):
  for pair in x:
   bb=mul(b,coeff(pair));t=sum(c*d for c,d in zip(bb,w)); z=(prev+t-1)//(2*t)
   if t<1 or t>prev:print('bad',q,n,t,prev);return
   used+=1
   for i,d in enumerate(bb):res[i]+=abs(d)*z
   prev=t
   if prev < (W>>121):return n+1,used,sum((d+127)//128 for d in res),320-t.bit_length()
  b=bb
for q in range(1,17):
 x=digest(q)
 print(q,check(q,x),flush=True)
 import json
 open(str(q)+'.json','w').write(json.dumps(x))
