"""Refine an adjacent-bin placement with levelled unit count moves."""
from pathlib import Path
from bisect import bisect_right
from functools import lru_cache
from math import comb
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import count_design as gen

def diff(step,n):
    a=[0]*257
    for j in range(n+1):
        v=comb(n,j)*(-1)**(n-j)
        a[j]-=v
        a[j+step]+=v
    return a

def price(row):
    return sum(max(x,0)for x in row)

def chips(q,degree):
    w=gen.weights(q)
    D=diff(1,degree-1)
    paid=gen.mass(D,w)
    out=[]
    for j in range(degree-1,0,-1):
        goal=gen.mass(diff(1,j-1),w)
        values=[gen.mass(diff(t,j),w)for t in range(1,257-j)]
        while paid<goal:
            step=bisect_right(values,paid)
            if not step:raise ArithmeticError((q,degree,j))
            v=values[step-1]
            out.append((v,diff(step,j)))
            paid+=v
    # Exchange adjacent keys for the final coarse step.
    big=[b-a for a,b in zip(w,w[1:])]
    while paid<big[-1]:
        k=bisect_right(big,paid)-1
        a=[0]*257
        a[k]=-1
        a[k+1]=1
        out.append((big[k],a))
        paid+=big[k]
    return D,out

def assemble(q,shape,degree,c,shift,base=1,padding=()):
    w=gen.weights(q)
    k0=(257-len(shape))//2+shift
    if k0<0 or k0+len(shape)>257:return None
    signal=[0]*k0+shape+[0]*(257-k0-len(shape))
    N=gen.mass(signal,w)<<126
    if N<=0:return None
    target=c*N//10
    delta,steps=chips(q,degree)
    low=[max(base,(abs(x)*4+127)//128)for x in signal]
    for k in padding:low[k]+=1
    for change in [delta]+[d for _,d in steps]:
        low=[a+max(-v,0)for a,v in zip(low,change)]
    n=2048-sum(low)
    slack=target-gen.mass(low,w)
    if n<=0 or not w[0]*n<slack<w[-1]*n:return None
    t=bisect_right(w,slack//n)-1
    u=slack-w[t]*n
    v=w[t+1]-w[t]
    a,res=divmod(u,v)
    low[t]+=n-a
    low[t+1]+=a
    for d,h in reversed(steps):
        if res>d:
            res-=d
            low=[x+y for x,y in zip(low,h)]
    high=[x+y for x,y in zip(low,delta)]
    U=gen.mass(low,w)
    V=gen.mass(high,w)
    assert U<target<V and sum(low)==sum(high)==2048 and min(low+high)>=base
    return dict(a=(target-U)/N,b=(V-target)/N,index=t-128,remaining=n)

choices=[(7,4,16),(18,1,22),(15,4,24),(11,10,24),(7,5,23),(13,1,29),
             (15,14,32),(15,14,33),(9,7,30),(9,8,31),(10,9,33),(10,9,34),(11,10,36)]
if __name__=='__main__':
    for q,key in enumerate(choices,1):
        p=gen.coeff(*key)
        for d in range(7,2,-1):
            c=(9 if q%2 else 11)
            result=assemble(q,p,d,c,0 if q<12 else -21)
            if result is not None:
                print(q,c,d,result);break
        else:
            print(q,'no result')
