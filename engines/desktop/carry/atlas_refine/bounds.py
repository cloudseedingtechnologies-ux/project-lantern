"""Exact finite checks and sufficient constants for the normalized comparator."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
from math import factorial
import os
from pathlib import Path
from runpy import run_path

HERE=Path(__file__).resolve().parent
HOME=HERE.parent
B=run_path(str(HERE/"bench.py"))
T=run_path(str(HOME/"plane_truth"/"oracle.py"))
U=1<<133
S=1<<344


def need(ok,detail):
    if not ok:
        raise ArithmeticError(detail)


def check_rom(buf):
    words=[int.from_bytes(buf[i:i+44],"little")for i in range(0,5676,44)]
    for t,w in zip([j*64 for j in range(-32,33)]+list(range(64)),words,strict=True):
        lo,hi=T["_weight"](t,384)
        need(lo>>40==w==hi>>40,"split floor")
    values=[]
    for t in range(-2048,2049):
        p,r=divmod(t,64)
        c=(words[p+32]*words[65+r])//S+29
        lo,hi=T["_weight"](t,384)
        need((c-29)<<40<=lo<=hi<=(c+29)<<40,"split center")
        values.append(c)
    return values


def finite():
    tail=F(2*4**161,factorial(161))
    need(tail<F(1,1<<440) and sum(F(4**k,factorial(k))for k in range(161))+tail<55,
         "exponential bound")
    need(29*56+F(29**2,S)<1625,"separable error")
    ED,EN=1625*2048+1,1625*262144+1
    need(B["MASS_ERR"]==ED and B["VALUE_ERR"]==EN,"arithmetic constants")
    d0=2048*S//55-ED
    d1=2048*55*S+ED
    err=F(EN+128*ED,128*d0)
    guard=err*(1<<187)
    need(guard<F(1,1<<32),"normalization allowance")
    # Rounding to the nearest integer needs strictly less than 2^53-1/2
    # before rounding, to preserve the zero sentinel.
    threshold=(1<<53)-F(1,2)
    need((1+err)*(1<<52)<threshold,"minimum exponent always usable")
    radius=F(1,2)+F(1,1<<32)
    need((1<<52)+guard<threshold,"tiny exponent")
    need(F(1,4)+2*radius*F(U,1<<187)<F(1,2),"tiny exclusion")
    norm_floor=threshold/2-guard
    r=2*radius/norm_floor
    cutoff=F(11,5)*r
    separation=F(5,10**16)
    need(cutoff<separation,"classification diameter")
    raw=262144*S*S*55*55
    need((262144*S*55).bit_length()<=511 and raw.bit_length()<=1023,"sealing widths")
    # A failed trial exponent satisfies largest<<shift < 2*(d<<54).
    # The final rounded numerator satisfies abs((n<<shift)+d) < d<<54.
    setup=(d1<<55)
    need(setup.bit_length()<=511,"normalization width")
    scale=1<<219
    endpoint=((1<<53)-1)*(1<<32)+(1<<31)+1
    X=endpoint*U
    # The nearest proposal does no worse than zero. Hence |z*scale|<=2*X.
    delta=10*3*X
    total=4*(delta*delta+X*X)
    need((U*scale).bit_length()<511 and max(delta,scale).bit_length()<=255,"gate inputs")
    need(total.bit_length()<=511,"gate outputs")
    return dict(mass_error=ED,numerator_error=EN,physical_center_error=str(err),
                guard_in_quantum_units=str(guard),max_exponent=187,min_exponent=52,
                relative_radius=str(r),cutoff_exact=str(cutoff),cutoff_approx=float(cutoff),
                sufficient_separation=str(separation),normalization_max_bits=setup.bit_length(),
                seal_input_bits=(262144*S*55).bit_length(),seal_accumulation_bits=raw.bit_length(),
                online_max_square_operand_bits=delta.bit_length(),online_max_gap_bits=total.bit_length(),
                max_nearest_clip_bits=(U*scale).bit_length())


def accounting():
    price=B["_METER"].PRICE
    def cost(m):
        return sum(n*price[k] for k,n in m.items())
    normal=Counter(Add=13,Sub=5,LShift=15,abs=4,bit_length=2,max=3,
                   min=1,FloorDiv=4,BitAnd=4,Compare=1)
    need(cost(normal)==80,"normalization price")
    C=Counter(rom=1,Add=5,LShift=5,Sub=8,BitAnd=4,RShift=4,Compare=4)
    lift=Counter(BitAnd=2,Compare=3,Add=1,LShift=1,RShift=1,Sub=1,USub=1)
    for _ in range(4):
        C.update(Add=1,LShift=1,Mult=1,abs=1,min=1,Compare=1)
        C.update(bit_length=2,Sub=4,max=2,LShift=2,FloorDiv=1,Mult=3,Add=3,Compare=5,BitAnd=1)
        C.update(lift)
        C.update(Mult=7,LShift=2,Sub=4,Add=1,max=1)
    C.update(Compare=1)
    gate=cost(C)
    C.update(Compare=2)
    for _ in range(4):
        C.update(lift)
        C.update(abs=3,max=2,LShift=4,Compare=1,Add=2,Sub=4,Mult=4)
    need(cost(C)<=24576,"query limit")
    return dict(normalization_low=80*544,normalization_high=81*544,
                original_base=9010910,retired_fields=20*544,
                setup_lower=9010910+60*544,setup_upper=9010910+160*26632+544+61*544,
                gate_including_unpack=gate,query_including_exclusion=cost(C),
                upper_units={k:C[k]for k in price})


if __name__=="__main__":
    buf=B["make"]()
    weights=check_rom(buf)
    pins={s:sha256((HOME/s).read_bytes()).hexdigest() for s in
          ("atlas_refine/bench.py","atlas_refine/bounds.py","plane_truth/oracle.py","referee/truth.py")}
    print(json.dumps(dict(result="PASS",split_centers=len(weights),
            normalized=finite(),tariff=accounting(),source_sha256={**B["PINS"],**pins},
            cpu_affinity=sorted(os.sched_getaffinity(0)),rom_sha256=sha256(buf).hexdigest()),
            indent=2,sort_keys=True))
