"""Exact scalar guards for the stated Lantern v2.3 attention geometry.

These routines consume independently validated Gram statistics. Checking input
bindings, the Gram identities and a safe spectral cap is the caller's job.
All arguments are Python integers. No floating point or input row access.
"""
from math import isqrt


def _natural(*args):
    if not all(type(x) is int and x >= 0 for x in args):
        raise ValueError("expected nonnegative integers")


def up(x):
    """Ceiling of a nonnegative square root."""
    y = isqrt(x)
    return y + (y*y < x)


def _div(a, b):
    return -(-a // b)


def split_twice(p, q, Lp, Lm, L, mplus, mminus, nE):
    """Give upper bounds for twice h and twice ell for the paired projections.

    p, q = squared norms of residual plus/minus modes, scaled by 2*n.
    They exclude the polynomial remainder. For equal-mass disjoint pairs,
    q=n*sum(m*(r_i-r_j)**2) and p=2*(n*sum(m*r_i**2)-a**2)-q.
    Lp, Lm, L bound lambda_max of G+, G-, G. mplus and mminus are exact
    B^T G+ B and B^T G- B respectively, excluding K. nE is n times E.
    """
    _natural(p,q,Lp,Lm,L,mplus,mminus,nE)
    if (not Lp and mplus) or (not Lm and mminus) or (not L and (mplus or mminus)):
        raise ValueError("zero spectral cap with nonzero quadratic form")
    T = min(2*L, Lp+Lm)
    lower, upper = max(0,T-Lm), min(T,Lp)
    if p*T < lower*(p+q):
        x = lower
    elif p*T > upper*(p+q):
        x = upper
    else:
        x = None
    twice_l = up((p+q)*T) if x is None else up(p*x)+up(q*(T-x))
    twice_h = up(p*mplus)+up(q*mminus)
    # Both modes share one remainder vector, with ||e|| <= sqrt(n)*E.
    return twice_h + up(2*nE*nE*(mplus+mminus)), twice_l + up(2*nE*nE*T)


def split_decision(b2,K,two_h,two_l,margin,hi):
    """Sufficient decisions with outward endpoints. HOLD means undecided.

    margin <= R_minus - M, hi >= R_plus + M. The caller may separately
    take the minimum of two_h and two_l against other valid bounds.
    """
    _natural(b2,K,two_h,two_l,hi)
    if type(margin) is not int or margin > hi:
        raise ValueError("ordered integer bounds required")
    ok = margin >= 0 and 4*b2+4*K*two_h+(K*two_l)**2 <= 4*margin**2
    diff = 2*b2-K*two_h
    miss = diff > 0 and diff**2 > 4*b2*hi**2
    if ok and miss:
        raise ValueError("contradictory decisions")
    return 'PASS' if ok else 'MISS' if miss else 'HOLD'


def _validate(b2,c,L,m1,m2):
    _natural(b2,c,L,m1,m2)
    if m1 > L*b2 or m2 > L*m1 or m1*m1 > b2*m2:
        raise ValueError("inconsistent moments")


def upper_sq(b2,c,L,m1,m2,steps=2):
    """Upper bound for ||B + sqrt(G) v||^2, ||v|| <= c, G PSD.

    Here c=K*A for the unsplit route. Inputs are b2=||B||^2,
    L>=lambda_max(G), m1=B^T G B, m2=||G B||^2.
    Compare the result with margin**2 only when margin >= 0.
    """
    _validate(b2,c,L,m1,m2)
    _natural(steps)
    if not c or not m1:
        return b2 + c*c*L
    # tau = L+d/c. Every positive d gives a valid bound, even if the
    # fixed-point tuning stops early. No numerical solver is trusted.
    d = up(m1)
    best = b2 + c*c*L + 2*c*d
    for _ in range(steps+1):
        den = L*c+d
        val = b2 + c*den + _div(c*(m1*d+c*m2), den*d)
        best = min(best, val)
        new_d = up(_div(m2*den*den+(L*m1-m2)*d*d, L*den*den))
        if new_d == d:
            break
        d = new_d
    return best


def _above_sum(u, left_sq, right_sq):
    """Strict u > sqrt(left_sq)+sqrt(right_sq) with ordered squaring."""
    delta = u*u-left_sq-right_sq
    return u > 0 and delta > 0 and delta*delta > 4*left_sq*right_sq


def strict_miss(b2,c,L,m1,m2,hi):
    """Separate the uncertainty ellipsoid from a ball of radius hi>=0."""
    _validate(b2,c,L,m1,m2)
    _natural(hi)
    if _above_sum(b2,c*c*m1,hi*hi*b2):
        return True
    if not c or not m1:
        return False
    # Choose directions d=(c*L+t)B-c*G B. Bound B^T G^3 B by L*m2.
    for t in (0,up(m1)):
        a = c*L+t
        dot = a*b2-c*m1
        d2 = a*a*b2-2*a*c*m1+c*c*m2
        quad = a*a*m1-2*a*c*m2+c*c*L*m2
        if _above_sum(dot,c*c*quad,hi*hi*d2):
            return True
    return False
