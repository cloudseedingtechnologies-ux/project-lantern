"""Offline independent verifier for Lantern v2.6. Standard library only.

verify(rows,T,triple,words,passed) raises ValueError on any disagreement.
Rows are (j,b,words,count). All 64 output words are checked even on refusals.
The triple consists of integers (low,proposal,high) in units of 2**-160.
"""
from functools import lru_cache
from math import factorial

A = 1 << 149
Q = 1 << 160
ONE = 1 << 133  # one in units of the minimum BF16 subnormal
DIM = 64


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _value(word):
    require(type(word) is int and 0 <= word <= 65535, "invalid word")
    code = word & 32767
    require(code <= 0x3f80, "input outside [-1,1]")
    magnitude = _unsigned(code)
    return -magnitude if word >= 32768 else magnitude


def _unsigned(code):
    # At and below biased exponent one, the positive codes are consecutive.
    return code if code < 256 else (128 + code % 128) << (code // 128 - 1)


def _round(numerator, denominator):
    # Search magnitudes including subnormals. Break ties by the word's low bit.
    distance = abs(numerator)
    require(denominator > 0 and distance <= denominator << 133, "invalid ratio")
    left, right = 0, 0x3f80
    while left < right:
        middle = (left + right + 1) // 2
        if denominator * _unsigned(middle) <= distance:
            left = middle
        else:
            right = middle - 1
    if left < 0x3f80:
        midpoint2 = denominator * (_unsigned(left) + _unsigned(left + 1))
        if 2 * distance > midpoint2 or (2 * distance == midpoint2 and left % 2):
            left += 1
    return left | (32768 if numerator < 0 and left else 0)


@lru_cache(maxsize=2048)
def _exp_grid(u, bits=320, degree=96):
    """Horner interval with integer divisions and a one-unit tail."""
    require(0 <= u <= A, "exponential domain")
    if u == 0:
        return Q, Q
    scale = 1 << bits
    require(bits >= 160 and factorial(degree + 1) >= 2 * scale, "Taylor budget")
    low = high = scale
    for j in range(degree, 0, -1):
        d = A * j
        low = scale + low * u // d
        high = scale + (high * u + d - 1) // d
    unit = 1 << (bits - 160)
    return low // unit, (high + 1 + unit - 1) // unit


def _enclosed(u, left, right):
    for bits, degree in ((320, 96), (768, 160), (1536, 256)):
        lower, upper = _exp_grid(u, bits, degree)
        if left <= lower and upper <= right:
            return
    raise ValueError("could not verify exponential bracket")


def _coefficients(left, middle, right):
    """Multiply six linear factors column by column, including constant ones."""
    columns = []
    center = [1 << 960]
    for i in range(6):
        center.append((center[-1] * middle) >> 160)
    for b in range(7):
        poly = [1]
        for i in range(6):
            x, y = (left, right) if i < b else (Q, Q)
            poly = [x * poly[0]] + [x * poly[k] + y * poly[k-1]
                                   for k in range(1, len(poly))] + [y * poly[-1]]
        columns.append(poly)
    require(max(map(max, columns)).bit_length() <= 974, "coefficient width")
    return tuple(center), tuple(zip(*columns))


def _compress(rows, reverse):
    # Reconstruct from all raw records. Share arithmetic across identical
    # columns, retaining a full coordinate map and exact multiplicity.
    total = 0
    matrix = [[0] * 7 for _ in range(DIM + 1)]
    for j, b, v, count in rows:
        require(type(j) is int and -144 <= j <= 0, "key exponent")
        require(type(b) is int and 0 <= b <= 6, "key slope")
        require(type(count) is int and 1 <= count <= 65536, "count")
        require(len(v) == DIM, "input dimension")
        total += count
        require(total <= 65536, "stream capacity")
        factor = count << (144 + j)
        offset = 6 - b if reverse else b
        matrix[0][offset] += factor
        for vector, w in zip(matrix[1:], v, strict=True):
            a = _value(w)
            if a:
                vector[offset] += a * factor
    require(total > 0, "empty stream")
    unique = {}
    counts = []
    indices = []
    for values in matrix[1:]:
        index = unique.setdefault(tuple(values), len(unique))
        if index == len(counts):
            counts.append(0)
        counts[index] += 1
        indices.append(index)
    return matrix[0], tuple(unique), counts, indices


def _dot(v, p):
    return (v[0] * p[0] + v[1] * p[1] + v[2] * p[2] + v[3] * p[3] +
            v[4] * p[4] + v[5] * p[5] + v[6] * p[6])


def _ball(D, numerators, delivered, counts):
    """Return ||N||^2 - 100 ||Dz-N||^2 via the equivalent target-space ball."""
    require(0 < D < (1 << 1134), "corner mass")
    left = right = 0
    for n, v, copies in zip(numerators, delivered, counts, strict=True):
        r = D * v
        require(abs(n) <= D << 133 and abs(r) <= D << 133, "corner value")
        left += copies * (99 * n - 100 * r)**2
        right += copies * r**2
    right *= 100
    require(left.bit_length() <= 2556 and right.bit_length() <= 2547, "width")
    margin, rest = divmod(right - left, 99)
    require(rest == 0 and abs(margin).bit_length() <= 2549, "margin")
    return margin


def reread(rows, T, triple):
    """Return (word tuple, seven signed numerator margins) for a checked triple."""
    require(type(T) is int and -A <= T <= A, "query")
    lo, mid, hi = triple
    require(all(type(x) is int for x in (lo, mid, hi)), "noninteger grid")
    require(Q <= lo <= mid <= hi <= 3 * Q, "grid order or range")
    _enclosed(abs(T), lo, hi)
    denominators, terms, counts, coord = _compress(rows, T < 0)
    center, basis = _coefficients(lo, mid, hi)
    d = _dot(denominators, center)
    rounded = [_round(_dot(v, center), d) for v in terms]
    decoded = [_value(w) for w in rounded]
    margins = tuple(_ball(_dot(denominators, p), (_dot(v, p) for v in terms),
                          decoded, counts) for p in basis)
    require(len(margins) == 7, "incomplete verification")
    return tuple(rounded[i] for i in coord), margins


def verify(rows, T, triple, words, passed):
    """Recheck even a failed proposal. A successful return is a consistency test."""
    require(type(passed) is bool, "expected Boolean verdict")
    reported = tuple(words)
    require(len(reported) == DIM and all(type(w) is int for w in reported),
            "expected 64 output words")
    actual, margins = reread(rows, T, triple)
    require(reported == actual, "delivered vector discrepancy")
    require(passed == (min(margins) >= 0), "certificate verdict discrepancy")
    return True


def selftest():
    ones = (0x3f80,) * DIM
    neg = (0xbf80,) * DIM
    zero = (0,) * DIM
    unit = (Q, Q, Q)
    def bad(*args):
        try:
            verify(*args)
        except ValueError:
            return
        raise ArithmeticError("invalid verification accepted")

    checked = 0
    for w in range(0x3f81):
        for sg in (-1, 1):
            n = _unsigned(w)
            sign = 32768 if sg < 0 else 0
            require(_round(sg * n, 1) == (sign | w if w else 0), "round trip")
            checked += 1
            if w > 0:
                expected = w - (w % 2)
                require(_round(sg * (n + _unsigned(w-1)), 2) ==
                        (sign | expected if expected else 0), "tie break")
                checked += 1
    for zz in range(8, 13):
        require((_ball(1, [10], [zz], [1]) >= 0) == (9 <= zz <= 11),
                "inclusive one tenth")
    require(_ball(1, [0], [0], [1]) == 0 and _ball(1, [0], [1], [1]) < 0,
            "exact zero")
    maximum = [(0, 6, ones, 65536)]
    verify(maximum, A, (Q, 3*Q, 3*Q), ones, True)
    verify([(0, 0, ones, 1), (0, 0, neg, 1)], 0, unit, zero, True)
    verify([(-144, 1, (32768,) * DIM, 1)], 0, unit, zero, True)
    # For T<0, signs interchange and X=2 gives y=-1/3.
    opposites = [(0, 0, neg, 1), (0, 1, ones, 1)]
    verify(opposites, -A, (Q, 2*Q, 3*Q), (0xbeab,)*DIM, False)
    verify(opposites, A, (Q, 2*Q, 3*Q), (0x3eab,)*DIM, False)
    verify(opposites, 0, (Q, Q, 3*Q), zero, False)
    # Stronger challenge: the two endpoint ratios are both 3/5, while
    # a degree-six interior coefficient ratio is outside the accepted ball.
    interior = [(0, 0, ones, 6), (0, 1, neg, 2), (0, 2, ones, 2)]
    output, gaps = reread(interior, 0, (Q, Q, 3*Q))
    require(gaps[0] > 0 and gaps[-1] > 0 and min(gaps) < 0, "interior check")
    verify(interior, 0, (Q, Q, 3*Q), output, False)
    bad(maximum, 0, unit, ones, False)
    bad(maximum, 0, unit, ones[:-1] + (0,), True)
    bad(maximum, 0, unit, ones, 1)
    bad(maximum, 0, unit, ones[:-1], True)
    bad(maximum, A, (Q, Q, 2*Q), ones, True)
    bad(maximum, 0, (Q+1, Q+1, 2*Q), ones, True)
    bad(maximum, 0, (Q, 2*Q, Q), ones, True)
    bad(maximum, A+1, unit, ones, True)
    bad(maximum * 2, 0, unit, ones, True)
    bad([(0, 0, (0x7fc0,)*DIM, 1)], 0, unit, ones, True)
    bad([], 0, unit, ones, True)
    print("PASS", checked, "signed round-trip and tie checks, 11 negative controls")


if __name__ == "__main__":
    selftest()
