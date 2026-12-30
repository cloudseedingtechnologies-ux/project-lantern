"""Rebuild the two Hermite inequalities for each positive tick, using only integers and Fractions."""
import json
import sys
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from math import factorial, gcd, lcm

C = Fraction(2**64, 2**64 - 12)
C6 = Fraction(2**64, 2**64 - 6)
MIDPOINT_HEIGHT = 2**296
MARGIN_HEIGHT = 102 * 2**592


def require(test, message):
    if not test:
        raise ValueError(message)


def expand(roots, node):
    """Forward products in ascending powers of x, evaluated at node+x."""
    coeff = [1]
    for root in roots:
        factor = node - root
        new = [0] * (len(coeff) + 1)
        for i, c in enumerate(coeff):
            new[i] += factor * c
            new[i + 1] += c
        coeff = new
    return coeff


def primitive_at_nodes(coeff, d):
    """Evaluate the signed primitive based at zero, using one exact denominator."""
    scale = lcm(*range(1, len(coeff) + 1))
    poly = [c * (scale // i) for i, c in enumerate(coeff, 1)]
    for j in range(d + 1):
        value = 0
        for c in reversed(poly):
            value = j * (value + c)
        yield Fraction(value, scale)


@lru_cache(None)
def row(d, p, kind, index):
    """Build G from its linear factors and visit every node and derivative order."""
    mult = [p] * (d + 1)
    if kind == 'standard':
        mult[index] -= 1
        m = p - 1
    else:
        mult[6] += index
        m = p
    roots = [j for j, count in enumerate(mult) for _ in range(count)]
    n = len(roots)
    orders = [0] * (n + 1)
    for j, multiplicity in enumerate(mult):
        coeff = expand(roots, j)
        require(coeff[-1] == 1 and not any(coeff[:multiplicity])
                and coeff[multiplicity] != 0, 'bad expansion')
        if j == 0:
            levels = tuple(primitive_at_nodes(coeff, d))
        for r in range(m, n + 1):
            orders[r] = gcd(orders[r], coeff[r])

    # All zeros of G are nodes, so the primitive's extremal values occur there.
    weight = (max(levels) - min(levels)) / 2
    require(weight > 0 and orders[n] == 1, 'degenerate polynomial')
    return n, m, weight, tuple(orders)


@lru_cache(None)
def row_constants(d, p, kind, index, a):
    """Group gcd arguments by derivative order, then insert the exact common factors."""
    n, m, weight, orders = row(d, p, kind, index)
    divisor = 0
    ratio = 1
    for r in range(m, n + 1):
        if r > m:
            ratio *= r
        term = orders[r] * ratio * a**(n-r)
        divisor = gcd(divisor, term << (64 * (r-m)))
    den = factorial(m) * divisor
    require(den > 0 and (factorial(n) << (64 * (n-m))) % den == 0, 'bad gcd')
    height = MIDPOINT_HEIGHT if d == 6 else MARGIN_HEIGHT
    return n, m, C * height * a**(n+1) * weight / den, C * factorial(n) / den


def plan(record):
    require(type(record) is list and len(record) == 4, 'expected [a,k,p,omit]')
    a, k, p, omit = record
    require(all(type(x) is int for x in (a, k, p)), 'expected integer a,k,p')
    require(a > 0 and a % 2 == 1 and 64 <= k <= 149
            and a <= 1 << (k-64), 'invalid reduced tick')
    require(p >= 1, 'invalid multiplicity')
    require(type(omit) is list and all(type(i) is int and 0 <= i <= 12 for i in omit)
            and len(set(omit)) == len(omit), 'invalid omitted nodes')
    tick = a << (149-k)
    ell = (6 * a).bit_length()
    require(ell <= 41, 'outside centered branch')
    degree = min(168, 2 * (820 // ell))
    require(degree * ell <= 1640, 'invalid Taylor degree')
    threshold = (2 * MARGIN_HEIGHT * C6 * Fraction(1 << ell, 1 << k)**(degree+1)
                 / (factorial(degree) << (degree.bit_length()-1)))
    return tick, threshold


def basis(d, omit):
    for i in range(d+1):
        if i not in omit:
            yield 'standard', i
    for power in range(len(omit)):
        yield 'extra', power


def verify(data):
    require(type(data) is dict and type(data.get('proofs')) is list and data['proofs'],
            'expected a nonempty proofs list')
    # Basic arithmetic side conditions for the midpoint and mass bounds.
    require(5 * 2**(133+160) < MIDPOINT_HEIGHT and 2**(4800-4450) == 2 * 2**349,
            'midpoint guard')
    require((1 + 100 * (1 + 4 * (C6 - 1))) * 2**(2*136 + 2*160) < MARGIN_HEIGHT,
            'nearestness height')
    ticks = set()
    odd = set()
    counts = {d: {'standard': 0, 'extra': 0} for d in (6, 12)}
    peaks = {6: Fraction(0), 12: Fraction(0)}
    witnesses = {}
    for record in data['proofs']:
        tick, threshold = plan(record)
        require(tick not in ticks, 'duplicate positive tick')
        ticks.add(tick)
        a, k, p, omit = record
        odd.add(a)
        groups = ((6, 4, (), Fraction(1, 2**4450)), (12, p, omit, threshold))
        for d, mult, skipped, lam in groups:
            for kind, index in basis(d, skipped):
                n, m, e0, u0 = row_constants(d, mult, kind, index, a)
                e = e0 / (1 << (k*(m+1)))
                u = u0 * (1 << (k*(n-m)))
                lhs = e + lam * u
                require(lhs < 1, f'failed inequality at T={tick}, d={d}, p={mult}, {kind}={index}')
                counts[d][kind] += 1
                if lhs > peaks[d]:
                    peaks[d] = lhs
                    witnesses[d] = dict(tick=tick, a=a, k=k, p=mult, kind=kind, index=index)
    digest = sha256()
    for tick in sorted(ticks):
        digest.update(tick.to_bytes(19, 'big'))
    result = dict(status='PASS', scope='listed Hermite inequalities only',
                  distinct_odd_numerators=len(odd), positive_ticks=len(ticks),
                  signed_ticks_including_zero=2*len(ticks)+1,
                  positive_ticks_sha256=digest.hexdigest())
    for d, group in ((6, 'midpoint'), (12, 'margin')):
        total = sum(counts[d].values())
        require(total == (d+1)*len(ticks), 'incomplete checks')
        peak = peaks[d]
        result[group] = dict(rows=counts[d], checks=total, peak=witnesses[d],
                             maximum_ratio_ppm_ceiling=-((-10**6 * peak.numerator) // peak.denominator))
    return result


def main():
    try:
        require(len(sys.argv) == 2, 'usage: python3 -IBS verify.py FILE')
        with open(sys.argv[1], 'rb') as stream:
            result = verify(json.load(stream))
    except OSError:
        result = dict(status='FAIL', reason='could not read input')
    except ValueError as error:
        result = dict(status='FAIL', reason=str(error))
    print(json.dumps(result, sort_keys=True, indent=2))
    return int(result['status'] != 'PASS')


if __name__ == '__main__':
    sys.exit(main())
