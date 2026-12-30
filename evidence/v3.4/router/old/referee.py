"""Independent reference for scalar key, four-value attention. See referee.md.

The producer supplies rows, an integer query code, and (for auditing only)
word patterns or enclosing intervals. No producer routines or tables are used.
"""
from functools import lru_cache
from math import isqrt, ldexp, nextafter, inf

_PRECISIONS = (256, 512, 1024, 2048, 4096)
_UNIT = 1 << 126  # one raw value tick of 1/128 in BF16 subnormal units


def _require(flag, message):
    if not flag:
        raise ValueError(message)


def _ceil(a, b):
    return -((-a) // b)


@lru_cache(maxsize=8193)
def _weight(code, bits):
    """Outward integer endpoints for 2**bits * exp(code / 512)."""
    scale = 1 << bits
    if code == 0:
        return (scale, scale)
    if code < 0:
        lo, hi = _weight(-code, bits)
        return (scale * scale // hi, _ceil(scale * scale, lo))

    # x = code / 2**19 lies in (0, 1/256]. Exact rational Horner sum.
    # The remainder after degree n is at most 2*(1/256)**(n+1).
    n = bits // 8 + 1
    p = d = 1
    for j in range(n, 0, -1):
        d *= j << 19
        p = d + code * p
    lo = p * scale // d
    hi = lo + 2
    for _ in range(10):
        lo = lo * lo // scale
        hi = _ceil(hi * hi, scale)
    return lo, hi


def _decode(word):
    """Return the exact signed integer in units of 2**-133."""
    _require(type(word) is int and 0 <= word < 65536, "bad BF16 pattern")
    exp, fraction = divmod(word & 0x7fff, 128)
    _require(exp != 255, "nonfinite BF16")
    u = ((128 + fraction) << (exp - 1)) if exp else fraction
    return -u if word & 0x8000 else u


def _enclose(weights, terms):
    """An interval for each column. All weights have the same binary scale."""
    width = len(terms[0])
    lows = [0] * width
    highs = [0] * width
    for (a, b), row in zip(weights, terms, strict=True):
        for j, t in enumerate(row):
            if t >= 0:
                lows[j] += a * t
                highs[j] += b * t
            else:
                lows[j] += b * t
                highs[j] += a * t
    return tuple(zip(lows, highs))


def _norm2(box):
    lo = hi = 0
    for a, b in box:
        aa, bb = a * a, b * b
        if a > 0 or b < 0:
            lo += min(aa, bb)
        hi += max(aa, bb)
    return lo, hi


def _sqrt_upper(num, den):
    """Upward binary64 display bound checked with an integer inequality."""
    if num == 0:
        return 0.0
    # Normalize the exact square root to about 64 significant bits.
    shift = 64 + (den.bit_length() - num.bit_length()) // 2
    a = num << max(2 * shift, 0)
    b = den << max(-2 * shift, 0)
    try:
        out = ldexp(float(isqrt(a // b)), -shift)
    except OverflowError:
        return inf
    while out < inf:
        p, q = out.as_integer_ratio()
        if p * p * den >= num * q * q:
            break
        out = nextafter(out, inf)
    return out


def _threshold_identity(codes, terms):
    """Check 100||N - D*z||^2 - ||N||^2 as a Laurent polynomial."""
    coefficients = {}
    for i, x in enumerate(codes):
        left = terms[i]
        for j in range(i + 1):
            key = x + codes[j]
            right = terms[j]
            product = sum(100 * left[h + 4] * right[h + 4] -
                          left[h] * right[h] for h in range(4))
            coefficients[key] = coefficients.get(key, 0) + (1 if i == j else 2) * product
    return all(c == 0 for c in coefficients.values())


class _Reference:
    def __init__(self, rows, q):
        _require(type(q) is int and 1 <= abs(q) <= 16, "invalid query tick")
        grouped = {}
        count = 0
        for row in rows:
            count += 1
            _require(count <= 1 << 20 and len(row) == 5 and
                     all(type(t) is int and -128 <= t <= 128 for t in row),
                     "invalid row or length")
            k, a, b, c, d = row
            col = grouped.setdefault(q * k, [0, 0, 0, 0, 0])
            col[0] += 1
            col[1] += a
            col[2] += b
            col[3] += c
            col[4] += d
        _require(count, "empty input")
        self.codes = tuple(sorted(grouped))
        self.sums = tuple(tuple(grouped[t]) for t in self.codes)
        self.zero = all(not any(row[1:]) for row in self.sums)
        self._cache = {}

    def _data(self, bits):
        if bits not in self._cache:
            weights = tuple(_weight(t, bits) for t in self.codes)
            interval = _enclose(weights, self.sums)
            if interval[0][0] <= 0:
                raise ArithmeticError("nonpositive denominator lower bound")
            self._cache[bits] = (weights, interval)
        return self._cache[bits]

    def contains(self, dlo, dhi, nlo, nhi, scale):
        """Audit D and raw N. Raise ArithmeticError for unresolved overlap."""
        _require(len(nlo) == len(nhi) == 4 and type(scale) is int and scale > 0,
                 "invalid dimensions or scale")
        endpoints = tuple(zip((dlo, *nlo), (dhi, *nhi)))
        _require(all(type(a) is type(b) is int for a, b in endpoints),
                 "noninteger interval")
        if any(a > b for a, b in endpoints):
            return False
        for bits in _PRECISIONS:
            _, interval = self._data(bits)
            inside = True
            for (a, b), (l, h) in zip(endpoints, interval):
                if b << bits < l * scale or a << bits > h * scale:
                    return False
                if a << bits > l * scale or b << bits < h * scale:
                    inside = False
            if inside:
                return True
        raise ArithmeticError("unresolved containment at 4096 bits")

    def check(self, words):
        """Return an inclusive verdict and an outward relative L2 error bound."""
        _require(len(words) == 4, "wrong delivered dimension")
        z = tuple(_decode(w) for w in words)
        if self.zero:
            return ("NO", None) if any(z) else ("YES", 0.0)

        # Form the signed residual per key before interval evaluation. In
        # particular, a constant representable answer has exactly zero error.
        terms = []
        for c, *values in self.sums:
            y = tuple(t * _UNIT for t in values)
            terms.append(y + tuple(a - c * b for a, b in zip(y, z)))
        tested_identity = False
        upper = inf
        for bits in _PRECISIONS:
            weights, _ = self._data(bits)
            box = _enclose(weights, terms)
            ylo, yhi = _norm2(box[:4])
            rlo, rhi = _norm2(box[4:])
            if ylo > 0:
                upper = _sqrt_upper(rhi, ylo)
                if 100 * rhi <= ylo:
                    return "YES", upper
                if 100 * rlo > yhi:
                    return "NO", upper
            if not tested_identity:
                tested_identity = True
                if _threshold_identity(self.codes, terms):
                    return "YES", _sqrt_upper(1, 100)
        return "UNCERTAIN", upper


def reference(rows, q):
    return _Reference(rows, q)


def self_test():
    checked = 0

    def demand(ok):
        nonlocal checked
        if not ok:
            raise ArithmeticError("reference control failed at " + str(checked + 1))
        checked += 1

    z = (0, 0, 0, 0)
    r = reference([(0, 10, 0, 0, 0)], 1)
    demand(r.check((0x3db0, 0, 0, 0)) == ("YES", 0.1))
    demand(r.check((0x3db1, 0, 0, 0))[0] == "NO")
    demand(r.check((0x3daf, 0, 0, 0))[0] == "YES")
    demand(r.check((0x3da0, 0x3c00, 0, 0)) == ("YES", 0.1))
    demand(r.check((0x3da0, 0x3c01, 0, 0))[0] == "NO")
    demand(r.check((0x3da0, 0, 0, 0)) == ("YES", 0.0))
    demand(r.check(z) == ("NO", 1.0))
    demand(r.contains(7, 7, (70, 0, 0, 0), (70, 0, 0, 0), 7))
    demand(not r.contains(7, 7, (71, 0, 0, 0), (72, 0, 0, 0), 7))
    demand(not r.contains(7, 6, z, z, 7))
    # The target traces a circle. Every query is exactly on the boundary.
    rows = [(-128, 110, 0, 0, 0)] + [(0, 110, 10, 0, 0)] * 2 + [(128, 100, 10, 0, 0)] * 2
    for q in (-16, -1, 1, 16):
        for order in (rows, rows[::-1]):
            demand(reference(order, q).check((0x3f46, 0, 0, 0)) == ("YES", 0.1))
    r = reference([(-128, 0, 0, 0, -128), (128, 0, 0, 0, 128)], 16)
    demand(r.contains(54, 55, (0, 0, 0, 6000), (0, 0, 0, 7000), 1))
    demand(not r.contains(54, 55, (0, 0, 0, 6000), (0, 0, 0, 6900), 1))
    demand(not r.contains(0, 54, (0, 0, 0, 6000), (0, 0, 0, 7000), 1))
    demand(r.check((0, 0, 0, 0xbf80))[0] == "NO")
    demand(r.check((0, 0, 0, 0x3f80))[0] == "YES")
    r = reference([(5, 0, 0, 1, -1), (5, 0, 0, -1, 1)], -16)
    demand(r.contains(1, 2, z, z, 1))
    demand(r.check((0x8000, 0, 0, 0)) == ("YES", 0.0))
    demand(r.check((0, 0, 0, 1)) == ("NO", None))
    for w in (0x7f80, 0xff80, 0x7fc1, -1, True):
        try:
            r.check((0, 0, 0, w))
        except ValueError:
            demand(True)
        else:
            raise ArithmeticError("invalid pattern passed")
    demand(_decode(1) == 1 and _decode(0x8001) == -1)
    demand(_decode(0x7f7f) == (255 << 253))
    return checked


if __name__ == "__main__":
    print("Reference controls passed", self_test())
