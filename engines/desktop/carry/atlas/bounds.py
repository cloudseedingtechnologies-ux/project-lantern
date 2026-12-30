"""Finite bounds for Atlas. The proof in NOTE.md defines all symbols."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
from math import factorial
from pathlib import Path
from runpy import run_path
import os

HERE = Path(__file__).resolve().parent
B = run_path(str(HERE/"bench.py"))
M = 1 << 126
S = 1 << 344


def need(ok,what):
    if not ok:
        raise ArithmeticError(what)


def prices():
    # Distinct per-branch maxima give a safe, possibly unattainable, bound.
    # Two byte address, complete decode and all four nonzero coordinates.
    C=Counter(rom=1,Add=11,Sub=10,LShift=14,BitAnd=4)
    C.update(Compare=2,Add=1)
    for _ in range(4):
        C.update(Add=1,Mult=2,abs=1,min=1,Compare=1)
        C.update(bit_length=2,Sub=4,max=2,LShift=2,FloorDiv=1,Mult=3,Add=3,Compare=5,BitAnd=1)
        C.update(Compare=5,Mult=5,BitAnd=2,Add=1,RShift=1,LShift=1,Sub=1,USub=1)
    C.update(Mult=32,Sub=16,max=8,Add=16,Compare=2,wide=34)
    P=B["_METER"].PRICE
    gate=sum(P[k]*v for k,v in C.items())
    C.update(Compare=2,Add=1,Sub=1,wide=1)
    for _ in range(4):
        C.update(abs=4,max=2,LShift=4,Compare=4,Add=5,Sub=5,Mult=5,USub=3,
                 FloorDiv=1,BitAnd=2,RShift=1,wide=7)
    total=sum(P[k]*v for k,v in C.items())
    need(total <= 24576,"online budget")
    return dict(gate_including_address_and_decode=gate,total_including_exclusion=total,
                upper_units={k:C[k] for k in P})


def finite():
    # exp(4)<55, from the exact series with an elementary geometric tail.
    tail = F(2*4**161,factorial(161))
    need(tail < F(1,1<<440) and
         sum(F(4**j,factorial(j)) for j in range(161))+tail < 55,"exp bounds")
    E=1625
    need(29*56+F(29**2,S)<E,"separable product error")
    ED=2048*E+1
    EN=262144*E+1
    need((B["MASS_ERR"],B["VALUE_ERR"])==(ED,EN),"public errors")
    Dmin=2048*S//55
    Dmax=2048*S*55
    Nmax=128*Dmax
    need((Dmin-ED).bit_length()-40 >= 310 and
         (Dmax+ED).bit_length()-40 <= 321 and
         (Nmax+EN).bit_length()-39 <= 329,"shift codes")
    need(Dmax+(1<<321)+2*ED < (1<<361) and
         Nmax+(1<<329)+2*EN < (1<<368),"unpacked endpoints")
    need((1<<321)+2*ED < (1<<322),"mass width")
    Nmin=F(Dmin,4*M)
    need(3*ED < F(Dmin,1<<39) and 3*EN < Nmin/(1<<38),"relative truncation")
    a=F(1,1<<38)
    b=F(1,1<<37)
    e=2*b
    r=F(1,1<<35)
    need((1+b)/2 < 1-a,"tiny case")
    need(a+e < r and (a*(1+a+e)+e)/(1-a)<r,"radius")
    yes=F(11,5)*r
    no=F(11,10)*(r+e)+2*a*(1+r)+F(8,Dmin)
    margin=F(1,10**10)
    need(max(yes,no)<margin,"classification margins")
    # Every physical BF16 candidate is clipped to |z|<=2^133. Use strict
    # power-of-two endpoint bounds so this covers every legal input.
    D,N,U = 1<<361,1<<368,1<<133
    g = 100*D*U + 99*N*M
    center = 2*N*M
    p = center   # zero is one of the legal midpoint proposals
    penalty_n = (p+center)*(1<<322)
    need(max(g,10*p,p+center).bit_length()<=511,"multiplicand width")
    need(max(4*g*g,400*p*p,penalty_n).bit_length()<=1023,"gate width")
    return dict(yes_margin_exact=str(yes),no_margin_exact=str(no),
                yes_margin_approx=float(yes),no_margin_approx=float(no),
                sufficient_separation=str(margin),max_shift_D=321,max_shift_N=329,
                denominator_error=ED,numerator_error=EN,
                max_square_input_bits=max(g,10*p).bit_length(),
                max_gate_sum_bits=max(4*g*g,400*p*p).bit_length(),
                max_penalty_product_bits=penalty_n.bit_length(),
                seal_widest_product_operand_bits=(262144*S*55).bit_length(),
                seal_widest_accumulator_bits=(262144*S*S*55*55).bit_length())


if __name__ == "__main__":
    print(json.dumps(dict(result="PASS",bounds=finite(),tariff=prices(),
                          cpu_affinity=sorted(os.sched_getaffinity(0)),
                          source_sha256={k:sha256((HERE/k).read_bytes()).hexdigest()
                                         for k in ("bench.py","kernel.py","bounds.py")}),
                     sort_keys=True,indent=2))
