"""Independent legal near-threshold synthetic rows, created without candidate code.

rows(delta) targets an optimum eta=0.1+delta for q=(1,0), with a small
one-sided residual. Precision for the final classification comes from the
separate exact bounds, never from these Decimal construction estimates.
"""
from collections import Counter
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
from hashlib import sha256
import json
from math import comb
from pathlib import Path
from runpy import run_path

HERE=Path(__file__).resolve().parent
COEFFICIENTS=run_path(str(HERE/"explore.py"))["coeff"]
PLAN=json.loads((HERE/"explore.json").read_text())["-94"][-1]
SCALE=10**38


def need(ok,name):
    if not ok:
        raise ArithmeticError(name)


def scalar(delta):
    with localcontext() as ctx:
        ctx.prec=176
        ex={x:(D(x)/512).exp() for x in range(-128,129)}
        raw=[]
        for x in range(14):
            v=4*comb(13,x)
            raw.extend((x,(-1)**(13-x)*min(128,v-start)) for start in range(0,v,128))
        need(len(raw)==264,"degree-13 numerator")
        fund=Counter()
        ops=[]
        for strides,anchor,limit,cost,_ in PLAN:
            move=[(anchor+j,z) for j,z in enumerate(COEFFICIENTS(strides)) if z]
            need(sum(v for x,v in move)==0 and sum(abs(v) for x,v in move)==2*cost,"difference")
            for x,v in move:
                if v<0: fund[x]-=v*limit
            ops.append((move,limit))
        need(sum(fund.values())==1699,"reserved negatives")
        count=2048-len(raw)-sum(fund.values())
        n=4*(ex[1]-1)**13*(1<<126)
        goal=(D("1.1")+D(delta))*n
        base=sum(ex[x] for x,v in raw)
        def residue():
            return goal-base-sum(ex[x]*v for x,v in fund.items())
        rem=residue()
        low=max(x for x in ex if count*ex[x]<=rem)
        up=int((rem-count*ex[low])/(ex[low+1]-ex[low]))
        fund[low]+=count-up
        fund[low+1]+=up
        for move,budget in ops:
            gain=sum(v*ex[x] for x,v in move)
            need(gain>0,"directed gain")
            used=int(residue()/gain)
            need(0<=used<=budget,"move budget")
            for x,v in move:
                fund[x]+=v*used
            need(min(fund.values())>=0,"nonnegative counts")
        need(sum(fund.values())==1784 and 0<residue()/n<D("3e-32"),"precision")
        return tuple(raw),fund


def rows(delta):
    active,counts=scalar(delta)
    # The added channels cancel at each x. Spread pairs across y so the
    # first joint directional moment is nonzero but disappears on the x ray.
    out=[]
    for i,(x,v) in enumerate(active):
        y=((37*i+7*x)%257)-128
        out.append((x,y,v,0,0,0))
    for x,count in sorted(counts.items()):
        for j in range(count//2):
            p=17*x+13*j
            values=((p*p+15*j)%257-128,(p+31*j)%257-128,
                    (p*p*p+3*j)%257-128,(p*11+5*x*x)%257-128)
            ys=[((37*(2*j+k)+x*x)%257)-128 for k in range(2)]
            out.append((x,ys[0],*values))
            out.append((x,ys[1],*(-a for a in values)))
        if count%2:
            out.append((x,0,0,0,0,0))
    need(len(out)==2048 and all(-128<=v<=128 for t in out for v in t),"row domain")
    need(all(sum(t[j] for t in out)==0 for j in range(2,6)),"vanishing degree zero")
    need(all(sum(t[0]*t[j] for t in out)==0 for j in range(2,6)),"x root")
    need(sum(t[1]*t[2] for t in out)!=0,"simple root")
    return tuple(out)


def exact(rows,T):
    # Direct Padé enclosure at 384 bits, preserving the original signed rows.
    d=D0=n=N=0
    sums={}
    for x,y,v,w,z,h in rows:
        l,r=T["_weight"](x,384)
        d+=l
        D0+=r
        n+=min(l*v,r*v)
        N+=max(l*v,r*v)
        vec=sums.setdefault(x,[0,0,0])
        for i,q in enumerate((w,z,h)):
            vec[i]+=q
    need(not any(any(t) for t in sums.values()),"other columns")
    t0=F(n<<126,D0)
    t1=F(N<<126,d)
    need(F(1,2)<t0<=t1<1,"nearest subnormal")
    a=SCALE*(1/t1-F(11,10))
    b=SCALE*(1/t0-F(11,10))
    lower=a.numerator//a.denominator
    upper=-((-b.numerator)//b.denominator)
    need(0<lower*upper and 0<=upper-lower<=1,"offset accuracy")
    return lower,upper


if __name__=="__main__":
    t=run_path(str(HERE.parent/"plane_truth"/"oracle.py"))
    for delta in ("-1e-26","-1e-28","-1e-30","0","1e-30","1e-28","1e-26"):
        raw=rows(delta)
        r=exact(raw,t)
        print(delta,r,t["reference"](raw,(1,0)).feasibility)
