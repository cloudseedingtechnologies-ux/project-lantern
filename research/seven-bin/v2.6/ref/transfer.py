"""Deterministic transfer cases for Lantern v2.6. No output, route or judge imports.

240 radical roots of X^d - n, d through 6, and 240 mixed quadratic
roots with repeated factors. 240 linear roots with denominators 29..239
and orders 1..6. Another 240 use the quadratic roots and a nonparallel
small residual on a separate key. The last 144 dense inputs have no
planted root. 96 subnormal cases test both 10% edges and tiny changes
in the unnormalized sums. No verdicts or anchor suggestions are returned.

All root neighborhoods are generated with directed integer arithmetic.
The query sign may reverse the exponents. This multiplies numerator and
denominator by the same positive factor. A seed is fixed for coordinates,
input order, and the dense controls. No reference to an existing case bank.
"""
from math import gcd, isqrt
from random import Random

A = 1 << 149
S = 1 << 256


def _require(ok):
    if not ok:
        raise ArithmeticError('transfer generation invariant')


def _ceil(n, d):
    return -((-n)//d)


def _tick(lo):
    # lo/S <= x <= (lo+1)/S. Enclose floor(A log x) via 2 atanh(z).
    _require(S < lo and lo+1 < 3*S)
    zl = (lo-S)*S // (lo+S)
    zu = _ceil((lo+1-S)*S, lo+1+S)
    _require(0 < zl <= zu <= S//2)
    u, v = zl, zu
    low, high = 0, 0
    for i in range(128):
        low += u // (2*i+1)
        high += _ceil(v, 2*i+1)
        u = (u*zl*zl) // (S*S)
        v = _ceil(v*zu*zu, S*S)
    # The omitted part of 2 atanh(z) is at most
    # 2*(1/2)^257 / (257*(1-1/4)) < 1/S.
    t = (2*low*A) // S
    _require(t == ((2*high+1)*A)//S and 0 < t < A)
    return t


def _radical(d, n):
    x = n * S**d
    l, h = S, 3*S
    while h-l > 1:
        m = (l+h)//2
        if m**d > x:
            h = m
        else:
            l = m
    _require(l**d < x < h**d)
    return _tick(l)


def _quadratic(a, b, c):
    k = b*b+4*a*c
    _require(isqrt(k)**2 < k)
    return _tick((b*S + isqrt(k*S*S)) // (2*a))


def _power(poly, r):
    out = [1]
    for _ in range(r):
        q = [0]*(len(out)+len(poly)-1)
        for i, x in enumerate(poly):
            for h, y in enumerate(out):
                q[i+h] += x*y
        out = q
    _require(len(out) <= 7)
    return out


def _prototype(rng):
    return tuple(rng.randrange(0x3d10, 0x3f80) + 32768*rng.randrange(2)
                 for _ in range(64))


def _rows(coeffs, prototype, bias):
    # Store the magnitude of each signed coefficient using base-64 digits.
    # Every coefficient shares a single power-of-two normalization. The
    # resulting denominator polynomial has the absolute coefficients.
    shift = -max(abs(x).bit_length() for x in coeffs)-bias
    neg = tuple(w ^ 32768 if w else 0 for w in prototype)
    rows = []
    for b, c in enumerate(coeffs):
        j, m = shift, abs(c)
        while m:
            m, n = divmod(m, 64)
            if n:
                rows.append((j, b, prototype if c > 0 else neg, n))
            j += 6
    return rows


def _probe(rng, t, coeffs, sign, extra=None):
    proto = list(_prototype(rng))
    residual = []
    if extra is not None:
        # A one-axis residual cannot cancel any base numerator coordinate.
        axis = rng.randrange(64)
        vec = [0]*64
        vec[axis] = proto[axis]
        proto[axis] = 0
        residual.append((-extra, rng.choice((1, 3, 5)), tuple(vec), 1))
    data = _rows(coeffs, tuple(proto), rng.randrange(1, 6)) + residual
    if sign < 0:
        data = [(j, 6-b, vec, n) for j,b,vec,n in data]
    rng.shuffle(data)
    _require(0 < t <= A)
    return sign*t, data


def _nearby(base, powers):
    # Paired points to either side of the irrational logarithm.
    for i, k in enumerate(powers):
        offset = 1 << (149-k)
        for side in (-1, 1):
            t = base + (offset if side > 0 else 1-offset)
            yield i, side, t


def cases():
    rng = Random(0x26DC39AD)
    radical = [(2, 2, 1), (2, 7, 2), (2, 5, 3), (2, 3, 3),
               (3, 4, 1), (3, 17, 1), (3, 3, 2), (3, 15, 2),
               (4, 11, 1), (5, 23, 1), (6, 53, 1), (6, 259, 1)]
    quad = [(1, 1, 1), (3, 2, 2), (5, 4, 3), (7, 8, 4), (4, 7, 3)]
    den = [(42, 29), (74, 43), (132, 61), (310, 127), (596, 239)]
    for h, (d, n, r) in enumerate(radical):
        base = _radical(d, n)
        p = _power([-n]+[0]*(d-1)+[1], r)
        for i, side, t in _nearby(base, (6, 11, 18, 29, 41, 58, 83, 110, 132, 149)):
            detail = f'radical-{h}-{i}-{side:+d}'
            yield 'transfer_radical', detail, *_probe(rng, t, p, (-1)**(h+i)*side)
    for h, (a,b,c) in enumerate(quad):
        base = _quadratic(a,b,c)
        for r in range(1, 4):
            p = _power([-c,-b,a], r)
            for i, side, t in _nearby(base, (4, 12, 21, 36, 56, 87, 125, 147)):
                detail = f'quadratic-{h}-{r}-{i}-{side:+d}'
                yield 'transfer_quadratic', detail, *_probe(rng, t, p, (-1)**(h+i+r)*side)
    for h, (a,b) in enumerate(den):
        _require(gcd(a,b) == 1)
        base = _tick((a*S)//b)
        for r in range(1,7):
            p = _power([-a,b], r)
            for i, k in enumerate((4, 10, 16, 25, 38, 60, 101, 139)):
                side = (-1)**(i+h+r)
                t = base + side*(1 << (149-k))
                detail = f'wide-{h}-{r}-{i}'
                yield 'transfer_wide', detail, *_probe(rng, t, p, (-1)**(h+r+i//2))
    for h, (a,b,c) in enumerate(quad):
        base = _quadratic(a,b,c)
        for r in range(1,4):
            p = _power([-c,-b,a], r)
            for i, side, t in _nearby(base, (8, 15, 26, 43, 64, 91, 129, 149)):
                extra = (17, 36, 53, 78, 97, 127, 136, 144)[(i+h+r+side)%8]
                detail = f'perturbed-{h}-{r}-{i}-{side:+d}'
                yield 'transfer_perturbed', detail, *_probe(rng, t, p, (-1)**(i+r)*side, extra)
    for h in range(144):
        rows = []
        for i in range(rng.randint(13, 23)):
            v = tuple(rng.randrange(0 if rng.randrange(3) == 0 else 0x3b81, 0x3f81)
                      + 32768*rng.randrange(2) for _ in range(64))
            rows.append((rng.randint(-144,0), (h+i)%7, v, rng.randint(1, 1000)))
        yield 'transfer_dense', f'dense-{h}', rng.randint(-A,A), rows
    for d in (9, 11):
        for m in range(1,5):
            for i, t in enumerate((0, -A, A//7, 1)):
                for perturb in (-1, 0, 1):
                    bits = [rng.randrange(2) for _ in range(64)]
                    def vec(v):
                        return tuple(v + sign*32768 for sign in bits)
                    b = (m+i)%7
                    rows = [(-7, b, vec(10*m), 1), (-7, b, vec(0), d-1)]
                    if perturb:
                        rows.append((-139, (b+3)%7, vec(9*m if perturb > 0 else 0), 1))
                    rng.shuffle(rows)
                    detail = f'edge-{d}-{m}-{i}-{perturb:+d}'
                    yield 'transfer_edge', detail, t, rows
