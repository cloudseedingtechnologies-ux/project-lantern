"""Conditional constants for the 64, 128 and 256-byte signed-query records.

Only the fixed 64-byte format was executed by this review. Larger widths are
arithmetic projections under the assumptions in REVIEW.md.
"""
from fractions import Fraction as R
from hashlib import sha256
import json,os
from pathlib import Path
from runpy import run_path
HERE=Path(__file__).resolve().parent
BASE=run_path(str(HERE/"bounds.py"))
Q=1<<344
EN,ED=29*262144,29*2048
need=BASE["need"]


def rate(size,c,near=False):
    D=2048*Q/c
    M=D*R(9,10)/(1<<126) if near else D/(1<<128)
    Dmax=2048*55*Q+ED
    Nmax=128*2048*55*Q+EN
    if size==256:
        a=ED/D
        b=2*EN/M
        need(Dmax<(1<<375) and Nmax<(1<<375),"47 byte signed fields")
        bits=5*47*8
    else:
        w={64:100,128:200}[size]
        shift=361-w
        a=((1<<shift)+ED)/D
        b=2*((1+EN)/M+R(1,1<<(w-2))*(1+EN/M))
        maxp=368-(w-1)
        need(Dmax>>shift<(1<<w),"mass")
        need(maxp in (269,169),"maximum shift")
        for j in range(369):
            n=(1<<j)-1
            p=max(0,j-w+1)
            need(-(1<<(w-1))<=(-n)>>p<=n>>p<(1<<(w-1)),"signed field")
        bits=w*5+maxp.bit_length()
    need(bits<=8*size and 1+2*b<2*(1-2*a),"layout and tiny branch")
    # Positive and negative cutoffs, evaluated with no large subtraction.
    yes=(11*(a+b)-a*b)/(5*(1+a))
    no=(11*(a+b)/5+4/D)/(1-2*a)
    k=0
    while no<R(1,1<<(k+1)): k+=1
    margin=R(1,1<<k)
    need(0<yes<no<margin and margin/2<=no,"dyadic margin")
    # Independently substitute at the endpoints into the raw unsimplified tests.
    G=R(1,10)
    p=(1+a)*(G-margin)+a+b
    need(p+b+a*(1+b+p)/(1-a)<=G*(1-2*b),"positive")
    p=(1-a)*(G+margin)-a-b
    g=a/(1-a)
    need((1-g)*p-b-g*(1+b)-4/D>G*(1+2*b),"negative")
    return dict(bits=bits,a=str(a),b=str(b),yes=str(yes),no=str(no),power=k,cutoff=float(no))


def run():
    widths={}
    for size in (64,128,256):
        bins={h:rate(size,BASE["upper"](h)) for h in range(1,17)}
        coarse=rate(size,R(55))
        if size==64:
            need(all(v["power"]==BASE["panel"](h,BASE["upper"](h))["sufficient_power"] for h,v in bins.items()),"base consistency")
        # Whenever eta <= 1/9, any optimum has norm >=1 in least units.
        # Thus m >= 1/(1+eta) >= 9/10. Beyond 1/9 the coarse theorem
        # already classifies. Recompute b for the larger norm floor.
        need(R(1,90)>R(1,1<<coarse["power"]) and 1/(1+R(1,9))==R(9,10),"coarse bridge")
        narrow=rate(size,R(55),True)
        narrow_bins={h:rate(size,BASE["upper"](h),True)["power"] for h in range(1,17)}
        widths[size]=dict(uniform=coarse,by_norm={h:v["power"] for h,v in bins.items()},
                          strengthened=narrow,strengthened_by_norm=narrow_bins)
    for e in range(1,127):
        size=256 if e<=32 else 128 if e<=64 else 64
        need(e*size<=8192 and 512%size==0,"bank span")
        for n in range(e):
            need(16+n*size//512<=31 and (n*size)%512+size<=512,"record boundary")
    pins={p:sha256((HERE/p).read_bytes()).hexdigest() for p in ("bounds.py","widths.py")}
    print(json.dumps(dict(result="PASS",scope="conditional width arithmetic",
             width=widths,source_sha256=pins,cpu_affinity=sorted(os.sched_getaffinity(0))),
             indent=2,sort_keys=True))


if __name__=="__main__":
    run()
