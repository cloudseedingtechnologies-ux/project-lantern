"""Deterministic input-only boundary panel for the bounded seven-bin branch.

All row vectors contain raw unsigned BF16 words. No oracle, reader, result or
earlier input files are needed. See STRESS.md for the symbolic construction.
"""
from fractions import Fraction
from math import comb
from random import Random

A = 1 << 149
ZERO = (0,) * 64


def _tick_two():
    # 2*atanh(1/3). The positive remainder is bounded by a geometric sum.
    h = 112
    x = 2 * sum(Fraction(1, (2*j+1)*3**(2*j+1)) for j in range(h))
    tail = Fraction(9, 4*(2*h+1)*3**(2*h+1))
    if int(A*x) != int(A*(x+tail)):
        raise ArithmeticError("uncertain query tick")
    return int(A*x)


def _shape(rng, axis):
    s = [0] * 64
    nd = (1, 3, 11, 31, 63)[axis % 5]
    cols = rng.sample(range(64), nd + 1)
    for c in cols[:nd]:
        s[c] = rng.choice((-1, 1))
    p = [0] * 64
    p[cols[-1]] = rng.choice((-1, 1))
    return tuple(s), tuple(p)


def _small(v, coeff):
    # Magnitudes up to 40 units of 2^-133 are literal BF16 subnormal words.
    return tuple(abs(coeff*x) + (32768 if coeff*x < 0 else 0) for x in v)


def _make(rng, root, order, d, m, exponent, tick, flip, along, transverse,
          saturate, s, p, tag):
    # The oriented score variable is exp(tick/A), even for reversed requests.
    total = (root+1)**order
    pad = 65536//d-total if saturate else 5+(tag*23)%61
    bp = (tag*3+2) % 7
    delta = 65536-d*(pad+total) if saturate else 0
    core = _small(s, 10*m)
    v = p if transverse else s
    full = tuple(0x3f80 + 32768*rng.randrange(2) for _ in range(64))
    opp = tuple(w ^ 32768 for w in full)
    rows = []

    def group(j, b, count, displacement, split):
        if flip:
            b = 6-b
        rows.extend((j, b, x, count)
                    for x in (core, _small(v, displacement), full, opp))
        n = (d-4)*count
        if n <= split:
            raise ArithmeticError("invalid padding")
        rows.append((j, b, ZERO, n-split))
        if split:
            # Two half-weight zero rows replace one full-weight zero row.
            rows.append((j-1, b, ZERO, 2*split))

    group(0, bp, pad, 0, delta)
    for b in range(order+1):
        coeff = comb(order, b)*(-root)**(order-b)
        group(exponent, b, abs(coeff), along*(1 if coeff > 0 else -1), 0)
    rng.shuffle(rows)
    return (-tick if flip else tick), rows


def cases():
    """Yield (family, detail, signed integer tick, raw BF16 row tuples)."""
    rng = Random(0x27B07D39)
    base = _tick_two()
    origin = (1, -1, (1 << 17)+33, 1-(1 << 47), (1 << 78)-13,
              17-(1 << 104), (1 << 124)+73, 19-(1 << 140))
    shifted = tuple(base+i for i in (0, 1, 17, -37, 1 << 41,
                                     -(1 << 70), 1 << 101, -(1 << 138)))
    tag = 0
    for root, ticks in ((1, origin), (2, shifted)):
        for d in (9, 11):
            for r in range(1, 7):
                for i, t in enumerate(ticks):
                    for j in (-144, -(23+7*i)):
                        tag += 1
                        s, p = _shape(rng, tag)
                        m = 1+(tag+r+i) % 4
                        family = 'stress_origin' if root == 1 else 'stress_shifted'
                        for h in (-1, 1):
                            arg = _make(rng, root, r, d, m, j, t,
                                        bool((r+i+d+root) % 2), h, False,
                                        j == -144, s, p, tag)
                            yield family, f'line-{tag}-{h:+d}', *arg
                    if i < 4:
                        tag += 1
                        s, p = _shape(rng, tag)
                        for h in (-1, 1):
                            arg = _make(rng, root, r, d, 1+tag % 4, -144, t,
                                        bool(tag % 2), h, True, True, s, p, tag)
                            yield 'stress_transverse', f'cross-{tag}-{h:+d}', *arg
    for d in (9, 11):
        for r in range(1, 7):
            for i, t in enumerate((-A, 1, A//11, A)):
                for family, u, m, h in (
                    ('stress_equal', t, 1+i, 0),
                    ('stress_equal', 0, 1+i, 1),
                    ('stress_zero', t if i % 2 else 0, 0, 0 if i % 2 else 1),
                    ('stress_tiny', origin[i], 0, 1),
                ):
                    tag += 1
                    s, p = _shape(rng, tag)
                    arg = _make(rng, 1, r, d, m, -144, u, bool(tag % 2),
                                h, False, bool(r % 2), s, p, tag)
                    yield family, f'control-{tag}', *arg


def shape_check():
    """Verify dimensions, bounds and raw identities only."""
    from collections import Counter
    from hashlib import sha256
    import json
    seen = set()
    names = set()
    kinds = Counter()
    saturated = 0
    for family, detail, t, rows in cases():
        if detail in names or type(t) is not int or abs(t) > A:
            raise ValueError("name or tick")
        names.add(detail)
        kinds[family] += 1
        raw = json.dumps([t, sorted(rows)], separators=(',', ':')).encode()
        key = sha256(raw).hexdigest()
        if key in seen:
            raise ValueError("duplicate input")
        seen.add(key)
        for j,b,v,n in rows:
            if not (-144 <= j <= 0 and 0 <= b <= 6 and len(v)==64 and n > 0):
                raise ValueError("row shape")
            if any(type(k) is not int or not 0 <= k < 65536 or (k & 32767) > 0x3f80 for k in v):
                raise ValueError("BF16 word")
        count = sum(r[-1] for r in rows)
        if not 1 <= count <= 65536:
            raise ValueError("row count")
        saturated += int(count == 65536)
    if len(seen) != 1152:
        raise ValueError("population")
    return dict(cases=len(seen), saturated=saturated, families=dict(kinds))


if __name__ == '__main__':
    print(shape_check())
