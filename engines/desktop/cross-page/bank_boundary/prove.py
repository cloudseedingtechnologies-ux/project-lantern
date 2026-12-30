"""Independent integer enclosures for the two binary fixtures. No reader imports."""
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
import json
from math import comb, factorial
import os
from pathlib import Path
import sys

assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
assert os.sched_getaffinity(0)=={1}
HERE=Path(__file__).resolve().parent
LABELS=("lower","upper")


def read(label):
    data=(HERE/(label+'.bin')).read_bytes()
    assert len(data)==20480 and not any(data[7*2048:])
    rows=[]
    for j in range(2048):
        raw=int.from_bytes(data[7*j:7*j+7],"little")
        assert not raw>>54
        row=tuple(((raw>>(9*i)) & 511)-128 for i in range(6))
        assert all(-128<=v<=128 for v in row)
        rows.append(row)
    return tuple(rows)


def taylor():
    # Absolute error in units 2^-320 is under 82.
    q=1<<320
    assert 2*q<4**81*factorial(81)
    den=[factorial(i)*512**i for i in range(81)]
    T={k:sum(q*k**j//d for j,d in enumerate(den)) for k in range(-128,129)}
    return q,T,82


def pade():
    # Independent diagonal [28/28] rational approximant.
    n=28
    q=1<<400
    assert 2*q*factorial(n)**2 < 4**(2*n+1)*factorial(2*n)*factorial(2*n+1)
    coeff=[comb(n,j)*factorial(2*n-j)*512**(n-j) for j in range(n+1)]
    def poly(k):
        a=0
        for c in reversed(coeff):
            a=a*k+c
        return a
    p={k:poly(k) for k in range(-128,129)}
    assert min(p.values())>0
    return q,{k:q*v//p[-k] for k,v in p.items()},2


def shape(rows):
    grouped=defaultdict(lambda:[0]*4)
    for x,y,*v in rows:
        for j,c in enumerate(v):
            grouped[x,y][j]+=c
    cols=defaultdict(lambda:[0]*4)
    for (x,y),v in grouped.items():
        for j,c in enumerate(v):
            cols[x][j]+=c
    expected={j-55:[4*(-1)**(13-j)*comb(13,j)]*4 for j in range(14)}
    assert {x:v for x,v in cols.items() if any(v)}==expected
    moment=[sum(y*v[j] for (x,y),v in grouped.items()) for j in range(4)]
    assert all(moment) and len(grouped)>=129 and sum(any(v) for v in grouped.values())>385
    return dict(grouped),moment


def inspect_pair(pair):
    lo,hi=pair
    assert lo[:2007]==hi[:2007]
    assert all(r[1:]==(128,0,0,0,0) for rows in pair for r in rows[2007:])
    assert shape(lo)==shape(hi)
    grouped,ym=shape(lo)
    c=Counter(x for x,*_ in hi)
    c.subtract(x for x,*_ in lo)
    assert sum(max(v,0) for v in c.values())==41
    assert all(sum(v*x**m for x,v in c.items())==0 for m in range(15))
    assert sum(v*x**15 for x,v in c.items())==factorial(15)*factorial(14)
    # Independently expand the exact denominator exchange.
    w={-59:1}
    for h in (1,*range(1,15)):
        u=defaultdict(int)
        for x,v in w.items():
            u[x+h]+=v
            u[x]-=v
        w=u
    assert {x:v for x,v in c.items() if v}=={x:v for x,v in w.items() if v}
    return dict(keys=len(grouped),active=sum(any(v) for v in grouped.values()),
                y_first=ym,changed_mass_rows=41,matching_moments_through=14)


def enclose(rows,method):
    Q,T,e=method
    d=sum(T[x] for x,y,*v in rows)
    V=[sum(T[row[0]]*row[j] for row in rows) for j in range(2,6)]
    assert len(set(V))==1
    n=V[0]
    # Total error over *physical* rows. No cancellation is assumed.
    dn=e*max(sum(abs(row[j]) for row in rows) for j in range(2,6))
    dd=e*len(rows)
    assert n>dn and d>dd
    return Q,d-dd,d+dd,n-dn,n+dn


def fmt(r):
    with localcontext() as ctx:
        ctx.prec=24
        return str(Decimal(r.numerator)/Decimal(r.denominator))


def certify(bounds,side):
    Q,dl,dh,nl,nh=bounds
    # In minimum-subnormal units, each exact component lies in (1/2,1).
    assert dl>nh<<126 and dh<nl<<127
    # The closest BF16 vector is exactly four minimum positive subnormals.
    gaplo=10*dl-11*(nh<<126)
    gaphi=10*dh-11*(nl<<126)
    assert (gaphi<0 if side<0 else gaplo>0)
    assert (dl<<83)//Q==(dh<<83)//Q
    # Relative error minus 1/10 = (10D-11*N*2^126)/(10*N*2^126).
    rlo=Fraction(gaplo,10*(nh<<126))
    rhi=Fraction(gaphi,10*(nl<<126))
    assert rlo<=rhi
    return dict(precision=Q.bit_length()-1,
                mass_floor_Q83=(dl<<83)//Q,
                exact_integer_enclosure_Q=[dl,dh,nl,nh],
                signed_threshold_gap_Q=[gaplo,gaphi],
                mass_minus_threshold_in_Q83_approx=fmt(Fraction((gaplo+gaphi)<<83,20*Q)),
                relative_error_minus_tenth_approx=fmt((rlo+rhi)/2),
                optimal_words=[1,1,1,1],feasible=side<0)


def report():
    pair=tuple(read(n) for n in LABELS)
    answer=dict(query=[1,0],pair=inspect_pair(pair))
    methods=[taylor(),pade()]
    for label,side,rows in zip(LABELS,(-1,1),pair):
        x,y=[enclose(rows,m) for m in methods]
        for i in (1,3):
            assert x[i]*y[0]<=y[i]*x[0] and x[i+1]*y[0]>=y[i+1]*x[0]
        answer[label]=dict(sha256=sha256((HERE/(label+'.bin')).read_bytes()).hexdigest(),
                           taylor=certify(x,side),pade=certify(y,side))
    assert len({answer[n][m]["mass_floor_Q83"] for n in LABELS for m in ("taylor","pade")})==1
    return answer


if __name__=="__main__":
    print(json.dumps(report(),indent=2))
