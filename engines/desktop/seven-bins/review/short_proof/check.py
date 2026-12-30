"""Exact arithmetic for the short-tick proof. Reads pins, never imports a reader."""
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from math import comb, factorial, gcd
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    "series.py": "25fb26fb57f7c69eb67262e1f7d2cdd76b8cfee37a392c16c8f817686905856f",
    "series.bin": "b6eb810dae68c3a1f0e2d6a3afc500aa2a03ff6ea3969ad1f970d7bda4eac5d6",
}
C = F(1<<64,(1<<64)-12)
EXPECTED = {1:115,3:129,5:139,7:146,9:149}


def need(v):
    if not v:
        raise ArithmeticError("Hermite review inequality failed")


@lru_cache(None)
def row(d,p,i):
    """Expand the unit-node polynomial about each integer node.

    Returns its exact integral 1-norm and derivative divisors grouped by order.
    """
    N = (d+1)*p-1
    by_order = [0]*(N+1)
    area = F(0)
    for j in range(d+1):
        # Coefficients in ascending powers of s for G_i(j+s).
        v = [1]
        for h in range(d+1):
            for _ in range(p-int(h==i)):
                v = [(j-h)*x+y for x,y in zip(v+[0],[0]+v)]
        need(len(v)==N+1 and v[N]==1)
        mult = p-int(j==i)
        need(not any(v[:mult]) and v[mult]!=0)
        for r,c in enumerate(v):
            by_order[r] = gcd(by_order[r],c)
        if j<d:
            # Between consecutive nodes, the sign cannot change.
            area += abs(sum(F(c,r+1) for r,c in enumerate(v)))
    need(by_order[p-1] == (factorial(i)*factorial(d-i))**p)
    need(0<area<=d*factorial(d)**p)
    terms = tuple((N-r,(by_order[r]*factorial(r)//factorial(p-1))<<(64*(r-p+1)))
                  for r in range(p-1,N+1) if by_order[r])
    return area,terms


def divisor(terms,a):
    return gcd(*(c*a**h for h,c in terms))


def thresholds(d,p,a,plain=False):
    """For each row, E = A/q^p and |F_i(0)| <= B*q^(dp) after dividing."""
    N = (d+1)*p-1
    b = {6:296,12:601}[d]
    out = []
    for i in range(d+1):
        area, terms = row(d,p,i)
        scale = divisor(terms,a)
        if plain:
            area,scale = d*factorial(d)**p,1
        den = factorial(p-1)*scale
        out.append((C*(1<<b)*a**(N+1)*area/den, C*factorial(N)/den))
    return out


def result(d,p,a,plain=False):
    params = thresholds(d,p,a,plain)
    ell = (12*a).bit_length()
    ratios = {}
    for k in range(64+(a-1).bit_length(),150):
        need(a <= 1<<(k-64) and k-ell>=60)
        # h is the required true magnitude. 2J < h in the margin case.
        h = F(1,1<<4450) if d==6 else F(1,factorial(80)<<(81*(k-ell)-596))
        u = h*(1<<(k*d*p))
        ratios[k] = max(A/(1<<(k*p))+u*B for A,B in params)
    ok = [k for k,r in ratios.items() if r<1]
    if not ok:
        return None
    need(ok==list(range(ok[0],150)))
    m = max(ratios[k] for k in ok)
    return dict(first=ok[0],count=len(ok),
                maximum_ratio_ppm_ceiling=(10**6*m.numerator+m.denominator-1)//m.denominator)


def search():
    # Narrow proof-method limit. No exclusion of better actual implementations.
    # p >= 7: q/a>=2^64, D_i <= a^(12p)*(12!)^p, and 2^ell > a.
    need(factorial(80)<1<<395 and factorial(12)<1<<29)
    need(596-395+64*(12*7-81)-29*7>0 and 64*12>29)
    survivors = {}
    for p in range(1,7):
        N = 13*p-1
        area, terms = row(12,p,5)
        # i=5 implies nu_2(5! 7!)=7. The final derivative bounds the odd part.
        z = factorial(5)*factorial(7)
        need((z&-z)==1<<7)
        cap = (1<<(7*p))*factorial(N)//factorial(p-1)
        # Even at k=149, for every odd a>=257 the error bound alone fails.
        need((1<<601)*area*257**(N+1) > (1<<(149*p))*factorial(p-1)*cap)
        for a in range(1,257,2):
            scale = divisor(terms,a)
            need(scale<=cap)
            if C*(1<<601)*area*a**(N+1) >= (1<<(149*p))*factorial(p-1)*scale:
                continue
            trial = result(12,p,a)
            if trial:
                survivors.setdefault(p,{})[a] = trial["first"]
    need(survivors=={5:{1:135,3:148},6:EXPECTED})
    return survivors


def main():
    for name,pin in PINS.items():
        need(sha256((ROOT/"scripts"/name).read_bytes()).hexdigest()==pin)
    need(5*(1<<(133+160)) < 1<<296)
    need(401*(1<<(2*136+320)) < 1<<601)
    need((1<<(4800-4450)) == 2*(1<<(42+11+136+160)))
    for d in (6,12):
        for r in range(d):
            need(factorial(r+1)*factorial(d-r)<=factorial(d))
            need(comb(d+1,r+1)>=d+1)
    need(all(result(d,p,1,True)["first"]<=130 for d,p in [(6,3),(12,6)]))
    final = {}
    ticks = set()
    for a,min_k in EXPECTED.items():
        mid = result(6,3,a)
        margin = result(12,6,a)
        need(mid["first"]<=min_k==margin["first"])
        for k in range(min_k,150):
            T = a<<(149-k)
            need(0<T<=1<<85 and a%2 and a<65536 and T not in ticks)
            ticks.add(T)
        final[a] = dict(midpoint=mid,margin=margin)
    need(len(ticks)==72)
    return dict(status="PASS",scope="proof inequalities and pins only",
                python=sys.version.split()[0],pins=PINS,ranges=final,
                positive_ticks=len(ticks),signed_ticks_including_zero=2*len(ticks)+1,
                uniform_p_margin_criterion=search())


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))
