"""Standalone prospective 26 panel. Python 3.12, only public integer model parameters."""
from fractions import Fraction
from math import comb
from random import Random

FAMILIES=('zero','tiny','cloud','wide','translated','squared','cosh','contrast')
STREAMS=56

def shape(t):
    """Order 40 rational Taylor sum as a pattern generator only."""
    x=Fraction(t,512)
    y=1
    for j in range(40,0,-1):
        y=1+x*y/j
    return y

def panel(seed):
    if not isinstance(seed,str) or len(seed)!=64 or any(c not in '0123456789abcdefABCDEF' for c in seed):
        raise ValueError('expected 256-bit hex draw')
    rng=Random(int(seed,16))
    pick=rng.choice
    rand=rng.randint
    for i in range(STREAMS):
        for fam in FAMILIES:
            axes=[0,1,2,3]
            rng.shuffle(axes)
            signs=[pick((-1,1)) for _ in axes]
            mirror=pick((-1,1))
            a=6+i%11
            small=1+i%4
            far=rand(12,16)
            if far==a:far=15 if a==16 else 16
            qs=(a,-a,small,-far)
            coeff={}
            def add(k,j,x):
                if abs(k)>128:raise ValueError("key support")
                coeff.setdefault(k,[0]*4)[axes[j]]+=signs[j]*x
            def diff(k,d,step,j,amp):
                for l in range(d+1):
                    add(k+l*step,j,amp*(-1)**l*comb(d,l))
            def echo(j,d):
                diff(128-d-rand(0,6),d,1,j,pick((-1,1)))
            if fam=='zero':
                # Every key contributes exact opposite rows. No signed numerator remains.
                qs=(small,-small,far,-far)
            elif fam=='tiny':
                # Two nonzero axes, same degree and possibly different anchors.
                d=15+i%2
                for j in (0,1):
                    diff(rand(-128,128-d),d,1,j,1)
                qs=(1,-1,rand(7,11),-far)
            elif fam=='cloud':
                # Independent, dense, low-order signed differences in four columns.
                d=1+i%5
                for k in rng.sample(range(-128,129-d),20):
                    for j in range(4):
                        diff(k,d,1,j,rand(-32,32))
            elif fam=='wide':
                # Spaced differences with four distinct, partly overlapping footprints.
                for j in range(4):
                    step=rand(4,17)
                    d=3+(i+j)%6
                    for _ in range(3):
                        diff(rand(-128,128-step*d),d,step,j,rand(1,24))
            elif fam=='translated':
                # Near a simple root shared by translated copies in up to three axes.
                step=rand(1,12)
                f=shape(step*a).limit_denominator(rand(1000,23500))
                for j in range(1+i%3):
                    k=-128+rand(0,8)+17*j
                    add(k,j,f.numerator)
                    add(k+step,j,-f.denominator)
                    echo(j,rand(6,10))
            elif fam=='squared':
                # Repeated root. One or more vector entries can nearly graze zero.
                step=rand(1,12)
                f=shape(step*a).limit_denominator(rand(96,165))
                u,v=f.numerator,f.denominator
                k=rand(-128,-80)
                for ell,x in enumerate((u*u,-2*u*v,v*v)):
                    for j in range(1+i%4):
                        add(k+ell*step,j,x)
                if i%3!=0:echo(0,rand(8,12))
            elif fam=='cosh':
                # Two symmetric near contacts at opposite query signs.
                step=rand(11,52)
                f=(shape(step*a)+shape(-step*a)).limit_denominator(rand(4000,18000))
                k=rand(-54,54)
                for j in range(1+i%4):
                    add(k-step,j,f.denominator)
                    add(k,j,-f.numerator)
                    add(k+step,j,f.denominator)
                if i%2:echo(0,rand(7,11))
            elif fam=='contrast':
                # Opposite small-scale differences near each end, with a central defect.
                for j in range(4):
                    d=5+(i+2*j)%7
                    step=rand(1,5)
                    n=rand(1,6)
                    diff(rand(-128,-102),d,step,j,n)
                    diff(rand(102,128)-d*step,d,step,j,-n)
                diff(rand(-9,0),1+i%5,1,i%4,1)
                qs=(small,-small,far,-far)
            rows=[]
            for k,v in sorted(coeff.items()):
                while any(v):
                    w=[max(-128,min(128,x)) for x in v]
                    rows.append((mirror*k,*w))
                    v=[x-y for x,y in zip(v,w)]
            if len(rows)>2048:raise ValueError("row count")
            # Paired null rows affect the exact denominator. Use the remaining slots.
            pads=rng.sample(range(-128,129),rand(5,45))
            if len(rows)%2:rows.append((pick(pads),0,0,0,0))
            while len(rows)<2048:
                k=pick(pads)
                w=[rand(-128,128) for _ in range(4)]
                rows.extend([(k,*w),(k,*[-x for x in w])])
            # Five physical orders include a policy that separates opposite signs.
            rng.shuffle(rows)
            if i%5==0:rows.sort(key=lambda r:r[1+axes[0]])
            if i%5==1:rows.sort(key=lambda r:r[0])
            if i%5==2:rows.sort(key=lambda r:(abs(r[0]),r[0]))
            if i%5==3:rows.sort(key=lambda r:r[0]%16)
            queries=[mirror*q for q in qs]
            if len(set(queries))!=4 or not all(1<=abs(q)<=16 for q in queries):
                raise ValueError("query")
            yield fam,i,6+i%2,rows,queries
