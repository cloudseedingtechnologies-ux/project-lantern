"""Exact rational checks for selected low-bit refinements of Quartz.

No candidate code, data, generator, or archived output is loaded.
"""
from collections import Counter
from fractions import Fraction as R
from hashlib import sha256
import json,os,sys
from math import factorial
from pathlib import Path

Q=1<<344
C=1<<126
ED=56*2048*(1<<110)+1
EN=56*262144*(1<<110)+1
H=R(1,10)
D=R(2048*Q,55)
checks=Counter()


def need(key,ok):
    if not ok:
        raise ArithmeticError(key)
    checks[key]+=1


def bin_test(value,drop,k,error):
    # Reverse the appended bit sequence by Euclidean division and compare
    # against a direct floor. This includes negative two's-complement inputs.
    unit=1<<(drop-k)
    top=value>>drop
    suffix=(value>>(drop-k))&((1<<k)-1)
    updated=top*(1<<k)+suffix
    need("recomposition",updated==value//unit)
    lo=updated*unit-error
    hi=(updated+1)*unit-1+error
    need("nested",top*(1<<drop)-error<=lo<=value-error<=value+error<=hi
         <=(top+1)*(1<<drop)-1+error)


def fields(k):
    pairs=[(d,d+s-125) for d in range(310,322) for s in range(-2,6)]
    need("screen",len(pairs)==96 and min(p for d,p in pairs)==183 and max(p for d,p in pairs)==201)
    for d,p in pairs:
        need("positive_shifts",d>k and p>k)
        need("mass_width",(1<<(d+40))-1 >> (d-k) < 1<<(40+k))
        for x in ((1<<(d+39)),(1<<(d+40))-1,(1<<(d+39))+(1<<d)-1):
            bin_test(x,d,k,ED)
        for x in (0,1,(1<<(p-k))-1,1<<(p-k),(1<<p)-1,1<<p,1<<(p+38),(1<<(p+39))-1):
            for sign in (-1,1):
                v=sign*x
                need("signed_width",-(1<<(39+k))<=v>>(p-k)<(1<<(39+k)))
                bin_test(v,p,k,EN)
    return dict(mass_shift=[310-k,321-k],numerator_shift=[183-k,201-k],
                extra_bytes=(5*k+7)//8)


def margin(k):
    # For m=C*||N||/D >= 1/4, these are half-width bounds relative
    # to D and ||N|| respectively. Below 1/4 use D/(4C) in place of ||N||.
    e=ED/D
    f=4*C*EN/D
    a=(1+e)/(1<<(40+k))+e
    b=(1+f)/(1<<(38+k))+2*f
    need("tiny",0<a<R(1,2) and 1+2*b<2*(1-2*a))
    g=a/(1-a)
    yes=(2*(1+H)*(a+b)-2*H*a*b)/(1+a)
    no=(2*(1+H)*(a+b)+4/D)/(1-2*a)
    gap=R(1,1<<(36+k))
    need("separation",0<yes<no<gap)
    need("slack",no*1000<688*gap)
    # Substitute back into the unsimplified endpoint and exclusion tests.
    for eta in (H-yes,H-gap):
        p=(1+a)*eta+a+b
        corner=p+b+a*(1+b+p)/(1-a)
        need("positive",corner<=H*(1-2*b))
        need("positive_cutoff",(corner==H*(1-2*b))==(eta==H-yes))
    for eta in (H+no,H+gap):
        p=(1-a)*eta-a-b
        lower=(1-g)*p-b-g*(1+b)-4/D
        need("strict",lower==(1-2*a)*eta-2*(a+b)-4/D)
        need("strict_cutoff",(lower>H*(1+2*b))==(eta==H+gap))
    return dict(bits=k,power=36+k,dyadic_gap=str(gap),a=str(a),b=str(b),
                positive=str(yes),strict=str(no),strict_approx=float(no),
                ratio_to_gap=float(no/gap))


def run():
    need("exp4",sum(R(4**i,factorial(i)) for i in range(41))+R(2*4**41,factorial(41))<55)
    need("mass_exponent",310<=(D.numerator//D.denominator-ED).bit_length()-40 and
         (2048*55*Q+ED).bit_length()-40<=321)
    rates=[margin(k) for k in range(33)]
    reports=[dict(rates[k],**fields(k)) for k in (16,24,32)]
    print(json.dumps(dict(result="PASS",tiers=reports,all_checked_extra_bit_counts=[0,32],
        checks=dict(checks),total=sum(checks.values()),mass_error=ED,numerator_error=EN,
        source_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        runtime=dict(cpu_affinity=sorted(os.sched_getaffinity(0)),optimize=sys.flags.optimize,
                     python=sys.version)),indent=2,sort_keys=True))


if __name__=="__main__":
    run()
