"""Matched rational conic identities. Only the decomposition of the same signed margin changes."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from polar_probe import *

def twins(k=132,rank=3,turn=False):
    t=1<<(149-k)
    L=[1<<149]*5
    D=[99*x for x in prod([1,0,1],L)]
    H=prod([1,0,1],L)
    F=[jet(k,20-j) for j in range(rank)]
    a0=prod([1,0,-1],L) if turn else H
    a1=prod([0,2,0],L) if turn else [0]*7
    N=[[100*h+10*x for h,x in zip(H,a0)],[10*y for y in a1]]+F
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
    for k in (130,132):
        for r in (1,2,3):
            for t in (False,True):
                try:
                    z=twins(k,r,t)
                    print(k,r,t,z['status'],z['rule'],z['near'],z['count'],z['key'])
                except ValueError as e:
                    print(k,r,t,e)
