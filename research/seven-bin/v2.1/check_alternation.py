"""Lantern v2.1. BF16 forced-output alternation, all arithmetic over integers.

Run with python3 -IBS check_alternation.py. No model or native kernels.
The analytic route bounds a factored sign expression. The second route
encloses every raw exponential for the two signs and accumulates the five
actual numerator components and denominator, with four rows per logit.
The two routes only share the defined inputs and exact integer arithmetic.
"""
from fractions import Fraction as F
from math import isqrt
import json


def require(ok, message):
    if not ok:
        raise ArithmeticError(message)


def exponent_of_two(d):
    require(d > 0 and d & (d - 1) == 0, 'expected a positive power of two')
    return d.bit_length() - 1


def polynomial(m, M):
    # Ascending powers. Form each monic factor exactly.
    c = [F(1)]
    for h in range(1, m+1):
        root = 1 + F(h, M)
        c = [a - root*b for a, b in zip([F(0)]+c, c+[F(0)])]
    require(len(c) == m+1 and c[-1] == 1, 'degree')
    for h in range(1, m+1):
        t = 1 + F(h, M)
        value = F(0)
        for v in reversed(c):
            value = value*t + v
        require(value == 0, 'polynomial root')
    require(sum(map(abs, c)) <= 3**m, 'coefficient bound')
    return c


def analytic(m, M, delta, c, x):
    # A = sum_i exp(i*a) sinh(x*delta*c_i), a=x/(2m).
    # y_1/u - 9/2 = A / (2 sum_i exp(i*a) cosh(x*delta*c_i)).
    a = x / (2*m)
    require(0 < a < F(1, 2) and m*a < F(1, 2), 'analytic domain')
    # 1+a <= exp(a) <= 1+a+a^2 for a in [0,1/2], by bounding
    # the tail by a^2/(2(1-a)). Also exp(m*a) <= 1/(1-m*a) < 2.
    lo, hi = 1+a, 1+a+a*a
    gap = F(1, 4*M)
    sign = 1
    for h in range(1, m+1):
        root = 1 + F(h, M)
        if hi <= root - gap:
            sign = -sign
        else:
            require(lo >= root + gap, 'root separation')
    # |sinh(u)-u| <= |u|^3 on [-1,1], by the positive factorial tail.
    # sum |c_i|^3 <= (sum |c_i|)^3 <= 27^m.
    require(x*delta*max(map(abs, c)) < 1, 'sinh domain')
    leading = x*delta*gap**m
    tail = 2*(x*delta)**3 * 27**m
    require(0 <= tail < leading, 'undecided analytic sign')
    return sign


def exp_interval(x, bits):
    # Return integer bounds enclosing 2^bits * exp(x), 0 < x < 1 dyadic.
    # Evaluate a positive Taylor sum at x/2^s with directed rounding
    # on every term. The entire omitted tail is at most
    # 2^(1-s*(N+1)) <= 2^(-bits). Then square both bounds s times.
    require(0 < x < 1, 'exp input')
    K = 1 << bits
    s = isqrt(bits) + 1
    N = bits // s
    require(s*(N+1) >= bits+1, 'Taylor tail')
    shift = exponent_of_two(x.denominator) + s
    a = x.numerator
    tl = tu = low = high = K
    for h in range(1, N+1):
        tl = (tl*a >> shift) // h
        # Arithmetic right shift and // both round toward minus infinity.
        tu = -(((-tu*a) >> shift) // h)
        low += tl
        high += tu
    high += 1
    for _ in range(s):
        low = (low*low) >> bits
        high = -((-high*high) >> bits)
    require(K <= low <= high <= 3*K, 'exp interval')
    return low, high


def direct(blocks, x, bits):
    # Entries 0..5 are (denominator, five numerator components) in units
    # where the smallest positive BF16 subnormal is 1. All rows nonnegative.
    lower, upper = [0]*6, [0]*6
    for key, rows in blocks:
        lo, hi = exp_interval(x*key, bits)
        for row in rows:
            for h, v in enumerate((1,)+row):
                lower[h] += v*lo
                upper[h] += v*hi
    d0, d1 = lower[0], upper[0]
    require(0 < d0 <= d1, 'denominator')
    # Convert interval [Nlo/Dhi, Nhi/Dlo] to one integer scale.
    Q = d0*d1
    L = [a*d0 for a in lower[1:]]
    U = [a*d1 for a in upper[1:]]
    require(all(0 < a <= b for a, b in zip(L, U)), 'output interval')
    require(4*Q < L[0] and U[0] < 5*Q, 'first coordinate range')
    if 2*U[0] < 9*Q:
        first = 4
    else:
        require(2*L[0] > 9*Q, 'undecided first coordinate')
        first = 5
    # Every finite BF16 is an integer multiple of u=2^-133. On these
    # intervals, (4,3,1,1) minimizes error in the last four coordinates.
    fixed = [4, 3, 1, 1]
    for a, b, v in zip(L[1:], U[1:], fixed):
        require((2*v-1)*Q < 2*a <= 2*b < (2*v+1)*Q, 'nearest BF16')
    def min_dist_sq(v):
        return sum(max(a-t*Q, t*Q-b, 0)**2 for a, b, t in zip(L, U, v))
    def max_dist_sq(v):
        return sum(max(abs(a-t*Q), abs(b-t*Q))**2 for a, b, t in zip(L, U, v))
    # Across the entire box the closest alternative first coordinate
    # is 9-first. Check both the attainable and forbidden cases.
    require(100*max_dist_sq([first]+fixed) <= sum(a*a for a in L),
            'failed to certify the actual vector')
    require(100*min_dist_sq([9-first]+fixed) > sum(b*b for b in U),
            'failed to exclude a wrong first coordinate')
    return first


def check(m):
    M = 16*m*m
    delta = F(1, (64*M)**m)
    c = polynomial(m, M)
    blocks = []
    for i, v in enumerate(c):
        for sign, first in ((1, 5), (-1, 4)):
            key = F(1, 4) + F(i, 2*m) + sign*delta*v
            require(0 < key < 1, 'key range')
            rows = [(first,4,3,1,1)]*3 + [(first,5,4,0,0)]
            require(tuple(map(sum, zip(*rows))) == (4*first,17,13,3,3), 'values')
            blocks.append((key, rows))
    max_key_bits = max(exponent_of_two(k.denominator) for k, rows in blocks)
    # This is an independent interval grid, not an asserted implementation width.
    bits = m*(8 + 2*exponent_of_two(M)) + 128
    sequence = []
    for j in range(m+1):
        x = F(m*(2*j+1), M)
        exponent_of_two(x.denominator)
        require(0 < x < 1, 'query range')
        sign = analytic(m, M, delta, c, x)
        require(sign == (-1)**(m-j), 'parity')
        first = direct(blocks, x, bits)
        require(first == (5 if sign > 0 else 4), 'independent comparison')
        sequence.append(first)
    require(all(a != b for a, b in zip(sequence, sequence[1:])), 'no alternation')
    return dict(m=m, M=M, rows=4*len(blocks), queries=m+1, switches=m,
                key_fractional_bits=max_key_bits, interval_fractional_bits=bits,
                raw_exp_enclosures=(m+1)*len(blocks),
                forced_first_units=sequence)


def main():
    base = [F(i, 4) for i in (18,17,13,3,3)]
    require(sum(t*t for t in base) == 50, 'base norm')
    for g in (4,5):
        require(sum((t-v)**2 for t,v in zip(base,[g,4,3,1,1])) == F(1,2),
                'base tie')
    cases = [check(1 << s) for s in range(7)]
    total = sum(r['queries'] for r in cases)
    report = dict(cases=cases, tolerance='1/10', unit='2^-133',
                  input_model='dyadic variable-precision keys and queries, BF16 values',
                  output_model='finite BF16 with gradual underflow',
                  analytic_signs=total, independently_forced_outputs=total,
                  switches=sum(r['switches'] for r in cases),
                  raw_exp_enclosures=sum(r['raw_exp_enclosures'] for r in cases))
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
