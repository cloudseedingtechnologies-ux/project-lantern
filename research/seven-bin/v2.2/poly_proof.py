"""Lantern polynomial certificates. Run with python3 -IBS poly_proof.py.

Data are candidate coefficients in ascending power order over 2^32 and
an error limit over 10^8. The numerical fit is not trusted. All subsequent
work uses integers or exact fractions. Uniform bounds cover the continuum
and the lower bound is for every real polynomial of at most that degree.
"""
from fractions import Fraction as F
from math import isqrt
import json

SCALE = 2**32
ROOT = 2**60
REPORT = 10**15
BOUND = 10**8
DATA = (
    (1, (4411046283,4784073805,2015848280), 3974013),
    (1, (4279976240,4341368458,2314341478,680825379), 500389),
    (1, (4293369120,4286114205,2159933259,758002595,171639410), 50305),
    (1, (4295085701,4294267042,2144656936,718437472,187459254,34533717), 4210),
    (1, (4294977238,4295035340,2147299941,715178278,179406992,37217083,5781466), 302),
    (2, (5452002965,5603411810,1623323992), 27047197),
    (2, (4300951788,4901204824,2678110350,583864432), 7086758),
    (2, (4232959995,4246866032,2319849887,856159879,151271137), 1449613),
    (2, (4293496709,4262317580,2124360837,752800459,207992182,30998230), 245646),
    (2, (4296470685,4295534280,2138214291,709533005,185434161,40755272,5260847), 35563)
)


def need(ok, why):
    if not ok:
        raise ArithmeticError(why)


def exp_bounds(t):
    # Through t^36/36! inclusive. The tail from term 37 onward
    # has successive ratios at most t/38 for nonnegative t.
    need(isinstance(t, F) and -2 <= t <= 2, 'exp domain')
    if t < 0:
        a,b = exp_bounds(-t)
        return 1/b, 1/a
    w = p = F(1)
    for k in range(1,37):
        w *= t/k
        p += w
    return p, p + w*t/37/(1-t/38)


def scaled_interval(l, u, scale=REPORT):
    need(l <= u, 'interval order')
    return (l*scale//1, -((-u*scale)//1))


def corners(c, R):
    # The sign of d[p(t)e^(-t)]/dt equals that of Q=p'-p.
    # Isolate deg(Q) disjoint strict sign changes, exhausting all roots.
    d = len(c)-1
    q = [(h+1)*c[h+1]-c[h] for h in range(d)] + [-c[d]]
    need(q[-1] != 0, 'genuine degree')

    def test(j):
        # ROOT^d times (2^32 Q)(j/ROOT).
        val = q[-1]
        for k in range(d-1,-1,-1):
            val = val*j + q[k]*ROOT**(d-k)
        need(val != 0, 'unexpected dyadic root needs separate handling')
        return val

    cells = []
    step = ROOT//64
    for a in range(-R*ROOT, R*ROOT, step):
        b = a+step
        if test(a)*test(b) >= 0:
            continue
        while b-a > 1:
            mid = (a+b)//2
            if test(a)*test(mid) < 0:
                b = mid
            else:
                a = mid
        need(test(a)*test(b)<0, 'root bracket')
        cells.append((a,b))
    need(len(cells)==d, 'not all extrema isolated')
    out = [(-R*ROOT,)*2] + cells + [(R*ROOT,)*2]
    need(all(a[1]<b[0] for a,b in zip(out,out[1:])), 'corner overlap')
    return out


def deviation(c, A, B):
    # Interval Horner handles negative t and intervals crossing zero.
    a,b = F(A,ROOT), F(B,ROOT)
    lo = hi = F(c[-1], SCALE)
    for v in reversed(c[:-1]):
        products = (lo*a, lo*b, hi*a, hi*b)
        lo = F(v,SCALE) + min(products)
        hi = F(v,SCALE) + max(products)
    need(0<lo<=hi, 'nonpositive extremal value')
    return lo*exp_bounds(-b)[0]-1, hi*exp_bounds(-a)[1]-1


def prove(R, c, num):
    d = len(c)-1
    delta = F(num, BOUND)
    need(0<delta<1, 'positive ratio')
    pts = corners(c,R)
    bands = [scaled_interval(*deviation(c,*ab)) for ab in pts]
    maximum = max(max(abs(l),abs(u)) for l,u in bands)
    need(F(maximum,REPORT)<delta, 'failed uniform upper bound')
    # Alternation supplies a lower bound without invoking optimality of
    # the fitted polynomial. A competitor with smaller error than the
    # smallest certified amplitude would make the difference alternate
    # signs at d+2 ordered points, impossible for degree at most d.
    directions = [1 if l>0 else -1 if u<0 else 0 for l,u in bands]
    need(all(s*t==-1 for s,t in zip(directions,directions[1:])), 'alternation')
    lower = min(min(abs(l),abs(u)) for l,u in bands)
    need(0<lower<=maximum, 'minimax bracket')
    # Bounds for v2's cone and signed ball. rho is a *verified* cast
    # error budget relative to the appropriate unrounded candidate.
    beta = (1-delta**2)/(1+delta**2)
    eta = 2*delta/(1+delta**2)
    cone = eta+(1+eta)/128
    var = delta**2/(1-delta**2)
    # Require 11(ratio*sigma_factor+1/128) <= 127/128.
    cap2 = F(29,352)**2 / var
    cap = isqrt(cap2//1)
    need(cap**2<=cap2<(cap+1)**2, 'scatter limit')
    return dict(radius=R, degree=d, coefficients_Q32=list(c),
                delta_units_1e8=num, minimax_relative_interval_1e15=[lower,maximum],
                beta=str(beta), eta=str(eta), cone_bound_rho_1_128=str(cone),
                cone_proves_10_percent_at_rho_1_128=(10*cone<=1),
                signed_ball_factor_squared=str(var),
                sufficient_integer_sigma_over_yhat_at_rho_1_128=cap,
                extrema=[dict(s_units_2neg60=list(ab),deviation_units_1e15=list(v))
                         for ab,v in zip(pts,bands)])


def split_test():
    # Base v2 example. Keys +1,-1, x=1, values 1/8,-1.
    # Positive and negative parts have a common normalization.
    q = F(2605,2605+381)
    beta = F(2660,2669)
    pre = (beta*q/8, beta*(1-q))
    z = (F(223,2048), F(65,512))
    # All three results lie in the interior of BF16 binades.
    for true_center,out,step in zip(pre,z,(F(1,2048),F(1,1024))):
        need(128<out/step<255 and (out/step).denominator==1, 'BF16 binade')
        need(2*abs(out-true_center)<step, 'BF16 nearest')
        need(128*abs(out-true_center)<=true_center, 'cast budget')
    mag = z[1]-z[0]
    need(mag==F(37,2048) and mag*8192==148, 'exact BF16 difference')
    l,u = exp_bounds(F(2))
    need(1<l<=u<8, 'sign')
    plus = l/(8*(1+l)), u/(8*(1+u))
    minus = 1/(1+u), 1/(1+l)
    target_mag = (8-u)/(8*(1+u)), (8-l)/(8*(1+l))
    need(0<z[0]<plus[0] and z[1]>minus[1] and mag>target_mag[1]>0,
         'relative error directions')
    errors = [
        (1-z[0]/plus[0], 1-z[0]/plus[1]),
        (z[1]/minus[1]-1, z[1]/minus[0]-1),
        (mag/target_mag[1]-1, mag/target_mag[0]-1)]
    need(all(0<=a<=b<F(1,10) for a,b in errors[:2]), 'separate pass')
    need(F(98,100)<errors[2][0]<=errors[2][1], 'signed failure')
    return dict(beta=str(beta), q_high=str(q), BF16_parts=list(map(str,z)),
                BF16_signed=str(-mag), actual_signed_interval_1e15=scaled_interval(
                -target_mag[1],-target_mag[0]),
                relative_errors_1e15={a:scaled_interval(*b) for a,b in
                zip(('positive','negative_magnitude','signed'),errors)})


def main():
    results = [prove(*row) for row in DATA]
    need(len(results)==10, 'incomplete family')
    print(json.dumps(dict(polynomials=results, sign_split=split_test(),
                          tolerance='1/10', ratio='p(s) exp(-s) on [-radius,radius]',
                          ascending_coefficient_denominator=SCALE),
                     sort_keys=True, indent=2))


if __name__=='__main__':
    main()
