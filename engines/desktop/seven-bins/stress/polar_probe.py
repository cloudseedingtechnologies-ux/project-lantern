"""Boundary control via exact low-rank residuals."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe import *
from math import gcd
G=run_path(str(ROOT/'challenge3/design.py'))

def jet(k,r,index=0):
    v,q=G['contact'](3,r,2,r%2)
    a=q[index][1]
    p=[sum(z*(-1 if j<0 and (r+i)%2 else 1)<<(k*(2-i)) for z,(i,s) in zip(a,v) if s==abs(j)) for j in range(-3,4)]
    h=gcd(*p)
    return [x//h for x in p]

def geometric(k=131,rank=3):
    t=1<<(149-k)
    D=[9*((1<<156)//9)]*7
    F=[jet(k,20-j) for j in range(rank)]
    N=[[10*(d//9) for d in D]]+F
    rows=C['pack'](t,D,N,Fixed())
    dd,n=C['bank'](t,rows)
    bank=[[x,*y] for x,y in zip(dd,n)]
    image=wide.provision()
    z,status,sig,near,lo,hi,f,_,rule,pen=wide.decide(bank,t,image)
    need(f==tuple(-99*sum(a) for a in zip(*(prod(x,x) for x in F))),'exact sum of squares')
    need(z==(1,)+(0,)*63,'proposal')
    return dict(k=k,sgn=-1,t=t,F=F,rows=rows,key=C['key'](t,rows),D=D,
            f=f,z=z,status=status,sig=sig,near=near,lo=lo,hi=hi,rule=rule,pen=pen,
            count=sum(r[3] for r in rows),image_sha256=sha256(image).hexdigest())
if __name__=='__main__':
    for k in [129,130,131,132,133]:
        for rank in [1,2,3,4]:
            try:
                r=geometric(k,rank)
                print(k,rank,r['status'],r['sig'],r['rule'],r['count'],[max(abs(x).bit_length() for x in p) for p in r['F']])
            except ValueError as e:
                print(k,rank,e)
