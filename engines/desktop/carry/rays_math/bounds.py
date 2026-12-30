"""Independent exact constants for the selected-ray half-width theorem."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from math import factorial,gcd
from pathlib import Path
from runpy import run_path
import json
import os

HERE=Path(__file__).resolve().parent
HOME=HERE.parent
Q=1<<344
U=1<<133
G=F(1,10)
ED=29*2048
EN=29*262144
B=1<<261
HALF=F(1,2)


def need(ok,name):
    if not ok:
        raise ArithmeticError(name)


def upper(h):
    # Positive Taylor expansion through degree 40, remaining terms majorized
    # by a geometric progression with common ratio (h/4)/42.
    x=F(h,4)
    return sum(x**j/factorial(j) for j in range(41))+x**41/factorial(41)/(1-x/42)


def panel(h,c):
    D=2048*Q/c
    M0=D/(1<<128)
    a=(B+ED)/D
    b=2*((1+EN)/M0+F(1,1<<98)*(1+EN/M0))
    need(0<a<HALF and 0<b<HALF,"half-width range")
    need(1+2*b<2*(1-2*a),"small branch")
    # The positive and negative *excesses* above exact 1/10. Use the
    # unsimplified expressions below as a separate check of the cutoffs.
    pos=(2*(1+G)*(a+b)-2*G*a*b)/(1+a)
    neg=(2*(1+G)*(a+b)+4/D)/(1-2*a)
    need(0<pos<neg,"negative test dominates")
    k=0
    while neg<F(1,1<<(k+1)):
        k+=1
    gap=F(1,1<<k)
    need(neg<gap and gap/2<=neg,"dyadic rounding")
    for eta in (G-gap,G-pos):
        P=(1+a)*eta+a+b
        midpoint_norm=(1+b+P)/(1-a)
        vertex=P+b+a*midpoint_norm
        need(vertex==(P+a+b)/(1-a),"positive algebra")
        need(vertex<=G*(1-2*b),"positive decision")
    gamma=a/(1-a)
    for eta in (G+gap,G+neg):
        P=(1-a)*eta-a-b
        lower=(1-gamma)*P-b-gamma*(1+b)-4/D
        need(lower==(1-2*a)*eta-2*(a+b)-4/D,"negative algebra")
        need((lower>G*(1+2*b)) if eta==G+gap else lower==G*(1+2*b),
             "strict decision")
    # Unit-band restrictions near 10% before and after recentering.
    mmax=1/(G-gap-F(1,256))
    need(mmax<128,"all target components subnormal")
    mmax=1/(G-gap)
    need(mmax*(1+b)/(1-a)<F(21,2),"word magnitude <= 10")
    return dict(norm=h,positive_approx=float(pos),strict_approx=float(neg),
            sufficient_power=k,ratio_to_dyadic_cutoff=float(neg/gap),
            a=str(a),b=str(b),positive=str(pos),strict=str(neg))


def original():
    # Test the submitted margin arithmetic against an independently chosen
    # rational bound for exp(4) and both upper-bound expressions.
    m=run_path(str(HOME/"rays"/"margins.py"))["proof"]()
    D=F(2048*Q,55)
    M0=D/(1<<128)
    A=2*(B+ED)/D
    C=4*((1+EN)/M0+F(1,1<<98)*(1+EN/M0))
    a=F(1,1<<87)
    b=F(1,1<<95)
    need(A<a and C<b and 1+b<2*(1-a),"submitted full widths")
    R=(a+b)/(1-a)
    positive=(3+G)*R
    negative=(1+G)*R+b/(2-2*a)+2*a*(1+R)+8/D
    need(A==F(m["mass_ratio_max"]) and C==F(m["numerator_ratio_max"]),"full widths")
    need(positive==F(m["positive"]) and negative==F(m["strict_negative"]),"submitted margins")
    need(max(positive,negative)<F(1,1<<85),"original claim")
    return dict(positive=float(positive),strict=float(negative),sufficient_power=85)


def fields():
    D0=2048*55*Q+ED
    N0=128*2048*55*Q+EN
    need(0<D0<1<<361 and 0<N0<1<<368,"center bounds")
    need(D0>>261<1<<100,"unsigned mass")
    # Worst positive and negative quotients, including exact signed minima.
    for j in range(369):
        shift=max(0,j-99)
        n=(1<<j)-1
        need(0<=shift<=269 and -1<<99<=((-n)>>shift)<=n>>shift<(1<<99),"signed packing")
        for v in (n,-n):
            need(((v>>shift)<<shift)<=v<((v>>shift)+1)<<shift,"floor direction")
    # Bounds for denominator and clipped numerator endpoints.
    D=D0+B+ED
    N=128*D
    A=2*(1<<126)*N
    k=100*D*U+99*N*(1<<126)
    penalty=2*A*2*(B+ED)
    need(max(k,10*A,2*A).bit_length()<=511,"multipliers")
    need(max(4*k*k,400*A*A,penalty).bit_length()<=1023,"outputs")
    return dict(center_D_bits=D0.bit_length(),center_N_bits=N0.bit_length(),
                max_shift=269,highest_field_bits=509,gate_gap_bits=k.bit_length(),
                gate_accumulator_bits=(4*k*k).bit_length(),strict_penalty_bits=penalty.bit_length())


def rays():
    groups=Counter()
    for a in range(-16,17):
        for b in range(-16,17):
            if 0<abs(a)+abs(b)<=16:
                d=gcd(a,b)
                if a<0 or (not a and b<0):
                    d=-d
                groups[a//d,b//d]+=1
    for (a,b),n in groups.items():
        need(n==2*(16//(abs(a)+abs(b))),"direction counts")
    sizes=sorted(groups.values(),reverse=True)
    need(len(sizes)==160 and sum(sizes)==544,"alphabet")
    need(sum(sizes[:7])==126 and sum(sizes[:8])==136,"tight header")
    return dict(rays=len(sizes),alphabet=sum(sizes),top_eight=sizes[:8],
                seven_bytes=64*sum(sizes[:7]),eight_bytes=64*sum(sizes[:8]))


def algebraic_band():
    # If eta >= 1/128, the BF16 nearest bound forces output and optimal
    # words to be tiny. For eta <= 1/2 the polynomial identity at 1 would
    # force a nonzero optimal vector to have macroscopic norm.
    target=1/(F(1,128)-F(1,256))
    word=2*target
    need(target==256 and (1<<18)*word/U<HALF,"identity contradiction")
    return dict(minimum_eta="1/128",maximum_eta="1/2",
                max_target_least_units=int(target),max_optimal_word_least_units=int(word),
                scaled_word_norm_upper=str((1<<18)*word/U))


def run():
    need(upper(16)<55,"exp(4)")
    panels=[panel(h,upper(h)) for h in range(1,17)]
    coarse=panel(16,F(55))
    need(min(row["sufficient_power"] for row in panels)==coarse["sufficient_power"]==87,
         "uniform strengthening")
    names=("rays/PROOF.md","rays/margins.py","rays/kernel.py","rays/bank.py","rays/extension.py",
           "rays_math/bounds.py")
    pins={name:sha256((HOME/name).read_bytes()).hexdigest() for name in names}
    print(json.dumps(dict(result="PASS",cpu_affinity=sorted(os.sched_getaffinity(0)),
          original=original(),uniform=coarse,by_norm=panels,fields=fields(),rays=rays(),
          algebraic_band=algebraic_band(),source_sha256=pins),sort_keys=True,indent=2))


if __name__=="__main__":
    run()
