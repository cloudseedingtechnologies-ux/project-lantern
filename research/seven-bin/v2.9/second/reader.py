"""Independent, unbounded integer reference for Lantern. See METHOD.md."""
from collections import Counter
from functools import lru_cache

A = 1 << 149
ONE = 0x3f80
SIGN = 0x8000
WIDTH = 64


def _decode(word):
    if type(word) is not int or not 0 <= word <= 0xffff:
        raise ValueError('expected an unsigned BF16 word')
    mag = word & 0x7fff
    if mag > ONE:
        raise ValueError('BF16 value outside [-1,1] or nonfinite')
    exp, frac = divmod(mag, 128)
    value = ((128 + frac) << (exp - 1)) if exp else frac
    return -value if word & SIGN else value


def _vector(words):
    if len(words) != WIDTH:
        raise ValueError('expected 64 BF16 words')
    return tuple(map(_decode, words))


def _round(num, den):
    """Nearest-even BF16 for num/den in minimum-subnormal units. Clamp bounds."""
    mag = abs(num)
    if mag >= den << 133:
        code = ONE
    else:
        shift = max(0, (mag // den).bit_length() - 8)
        divisor = den << shift
        base, rem = divmod(mag, divisor)
        code = (shift << 7) + base
        if 2 * rem > divisor or (2 * rem == divisor and base & 1):
            code += 1
    return code | SIGN if code and num < 0 else code


def _bins(T, rows):
    mass = [0] * 7
    values = [[0] * WIDTH for _ in range(7)]
    total = 0
    for exponent, slope, words, count in rows:
        if type(exponent) is not int or not -144 <= exponent <= 0:
            raise ValueError('bad row exponent')
        if type(slope) is not int or not 0 <= slope <= 6:
            raise ValueError('bad slope')
        if type(count) is not int or not 1 <= count <= 65536 - total:
            raise ValueError('bad multiplicity or too many tokens')
        total += count
        j = 6 - slope if T < 0 else slope
        weight = count << (144 + exponent)
        mass[j] += weight
        dest = values[j]
        for i, v in enumerate(_vector(words)):
            if v:
                dest[i] += weight * v
    if not total:
        raise ValueError('empty bank')
    return tuple(mass), tuple(zip(*values))


@lru_cache(maxsize=128)
def _exp_bounds(tick, p):
    """Euler product bounds, using only shifts, division and squaring."""
    # t=tick/A, R=2**n. (1+t/R)**R <= exp(t) <= (1-t/R)**(-R).
    n = p + 5
    bits = p + n + 12
    unit = 1 << bits
    d = A << n
    lower = unit + unit * tick // d
    upper = -((-unit * d) // (d - tick))
    for _ in range(n):
        lower = (lower * lower) >> bits
        upper = -((-upper * upper) >> bits)
    extra = bits - p
    return lower >> extra, -((-upper) >> extra)


def _range(poly, x):
    """Exact interval Horner numerators with common denominator 2**(degree*p)."""
    low, high, p = x
    left = right = poly[-1]
    shift = 0
    for coeff in poly[-2::-1]:
        shift += p
        term = coeff << shift
        left = left * (high if left < 0 else low) + term
        right = right * (low if right < 0 else high) + term
    return left, right


def _nearest(mass, columns, x):
    d_lo, d_hi = _range(mass, x)
    pivot = next(i for i, m in enumerate(mass) if m)
    chosen = {}
    for col in dict.fromkeys(columns):
        n_lo, n_hi = _range(col, x)
        left = _round(n_lo, d_lo if n_lo < 0 else d_hi)
        right = _round(n_hi, d_hi if n_hi < 0 else d_lo)
        if left != right:
            # At a true midpoint with t>0 the ratio must be constant.
            a, b = col[pivot], mass[pivot]
            if any(v * b != m * a for v, m in zip(col, mass)):
                return None
            left = _round(a, b)
        chosen[col] = left
    return tuple(chosen[c] for c in columns)


def _poly(mass, columns, answer):
    # Coefficients of sum_i (N_i^2 - 100*(N_i - D*Z_i)^2).
    out = [0] * 13
    for (col, z), count in Counter(zip(columns, answer)).items():
        nz = [(j, n, 10 * (n - z*d)) for j, (n, d) in enumerate(zip(col, mass))
              if n or (z and d)]
        for k, (j, a, b) in enumerate(nz):
            out[j+j] += count * (a*a - b*b)
            for h, u, v in nz[:k]:
                out[j+h] += 2 * count * (a*u - b*v)
    return tuple(out)


def _passes(poly, x):
    lo, hi = _range(poly, x)
    if lo >= 0:
        return True
    if hi < 0:
        return False
    return None


def check(T, rows, proposed):
    """Return (nearest_words, feasible, proposed_accurate, exp_bits, P_coeffs)."""
    if type(T) is not int or abs(T) > A:
        raise ValueError('bad query tick')
    answer = _vector(proposed)
    mass, columns = _bins(T, rows)
    margin = _poly(mass, columns, answer)
    p = 192 if T else 0
    nearest = None
    while True:
        x = (*_exp_bounds(abs(T), p), p) if T else (1, 1, 0)
        if nearest is None:
            nearest = _nearest(mass, columns, x)
            if nearest is not None:
                z = _vector(nearest)
                best = margin if z == answer else _poly(mass, columns, z)
        if nearest is not None:
            good = _passes(margin, x)
            feasible = good if best == margin else _passes(best, x)
            if good is not None and feasible is not None:
                return nearest, feasible, good, p, margin
        # At T=0 both endpoints are exact and coincident, so this cannot occur.
        if not p:
            raise ArithmeticError('inconsistent exact evaluation at zero')
        p *= 2
