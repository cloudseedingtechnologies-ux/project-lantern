"""Deterministic offline stress search. Score by collisions first then occupied-count diversity."""
from random import Random
from collections import Counter
import json
R=Random(20261229)
P=[1]
for j in range(18):
    t=1+j%15
    P=[x-y for x,y in zip([0]*t+P,P+[0]*t)]
def counts(a):
    n=[max(1,(abs(x)+127)//128)for x in a]
    spare=2048-sum(n)
    if spare<0:return None
    used=set()
    pools=[]
    for i,s in enumerate(n):
        if s in used:pools.append((s,i))
        else:used.add(s)
    pools.sort()
    for k in range(1,100):
        if k in used:continue
        slot=next((i for i in range(len(pools)-1,-1,-1)if pools[i][0]<=k),None)
        if slot is None:continue
        s,i=pools.pop(slot)
        if k-s>spare:break
        n[i]=k
        spare-=k-s
    n[n.index(max(n))]+=spare
    return n
def score(a):
    n=counts(a)
    if not n:return -1
    return 4*(257-a.count(0)+2*len(set(a)-{0}))+257+2*len(set(n))
def poly(b):
    a=[0]*257
    for i,v in enumerate(b):
        for j,t in enumerate(P):a[i+j]+=v*t
    return a
def perturb(b,a):
    c=b.copy()
    d=a.copy()
    for _ in range(R.randint(1,3)):
        i=R.randrange(len(c))
        v=R.randint(-7,7)
        c[i]+=v
        for j,t in enumerate(P):d[i+j]+=v*t
    return c,d
v0=-1
for run in range(12):
    size=R.choice([26,38,49,57,60,70])
    b=[R.randint(-size,size)for _ in range(258-len(P))]
    while abs(sum(b))>80:b[R.randrange(len(b))]-=11*(1 if sum(b)>0 else -1)
    a=poly(b)
    cost=score(a)
    for h in range(1500):
        d,y=perturb(b,a)
        if not 8<=abs(sum(d))<=140:continue
        z=score(y)
        if z>=cost or (z>cost-8 and R.randrange(100)<7):
            b,a,cost=d,y,z
            if cost>v0:
                v0=cost
                best=dict(score=v0,trial=[run,h],b=b,n=counts(a),a=a)
        if v0>=3453:break
    if v0>=3453:break
print(json.dumps(best,separators=(',',':')))
