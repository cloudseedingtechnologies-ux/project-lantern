"""Retrospective search for physical signed-residual controls only."""
from pathlib import Path
import sys,itertools
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import raw_cases
from scan import poly
from fixture import INC
from lens_edge import witness


def weights(bits):
    step=INC if bits==480 else raw_cases.constant(1)
    w=[1<<bits]
    for _ in range(255):
        w.append((w[-1]*step)>>bits)
    return w


def control(n,offsets):
    p=poly(n)
    a=[0]*256
    for signed in offsets:
        k=abs(signed)-1
        for i,v in enumerate(p):
            a[i+k]+=v if signed>0 else -v
    rows=[]
    for j,(k,x,*v) in enumerate(witness(1)):
        b,r=divmod(a[j//8],8)
        rows.append((k,x,b+(j%8<r),0,0))
    if not all(-128<=y<=128 for t in rows for y in t):raise ArithmeticError('tick')
    return raw_cases.raw(rows)


def sums(w,p):
    D=8*sum(w)
    return D,[sum(x*y for x,y in zip(p,w[i:]))<<456 for i in range(257-len(p))]


def search(n=34):
    p=poly(n)
    a,b=sums(weights(480),p)
    c,d=sums(weights(560),p)
    # Equal 4-shift multisets give many possible fractional remainders.
    checked=0
    for i,j,k,m in itertools.combinations_with_replacement(range(len(b)),4):
        x=b[i]+b[j]+b[k]+b[m]
        y=d[i]+d[j]+d[k]+d[m]
        checked+=1
        if x//a!=y//c:
            offset=tuple((t+1)*(1 if x//a>y//c else -1) for t in (i,j,k,m))
            return n,offset,checked
    return n,None,checked


if __name__=='__main__':
    for n in (34,33,32,31,30):
        r=search(n)
        print(r,flush=True)
        if r[1]:break
