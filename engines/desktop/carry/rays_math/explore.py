"""Search synthetic finite-difference controls for a prescribed mass precision."""
from itertools import combinations_with_replacement
from math import log2,expm1,exp,ceil
from collections import Counter
import json


def coeff(s):
    p=[1]
    for h in s:
        p=[a-b for a,b in zip([0]*h+p,p+[0]*h)]
    return p


def plan():
    best={}
    for n in range(2,13):
        for s in combinations_with_replacement(range(1,8),n):
            if sum(s)>64:
                continue
            z=sum(log2(expm1(x/512)) for x in s)
            if not -99<z<-9:continue
            t=62-sum(s)//2
            z+=log2(exp(t/512))
            v=round(64*z)
            w=(sum(map(abs,coeff(s)))//2,sum(s),s,t,z)
            if v not in best or w<best[v]:best[v]=w
    starts=[(log2(expm1(1/512)*exp(128/512)),0,[])]
    found={}
    for key in sorted(best,reverse=True):
        cost,L,s,t,z=best[key]
        options=[]
        for p,paid,history in reversed(starts):
            if p-z>5:break
            if p-z<=0:continue
            m=int(2**(p-z)+0.00001)
            total=paid+cost*m
            options.append((total,history+[(s,t,m,cost,z)]))
        if not options:continue
        paid,history=min(options)
        starts.append((z,paid,history))
        for target in (-84,-86,-88,-90,-92,-94,-96,-98):
            if z<target and (target not in found or found[target][0]>paid):
                found[target]=(paid,z,history)
    return found


if __name__=="__main__":
    print(json.dumps(plan(),indent=2))
