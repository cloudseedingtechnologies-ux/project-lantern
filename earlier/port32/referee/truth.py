"""Offline scalar attention audit from exactly 2048 original little-endian rows.

No producer imports. Decisions use integers only. The optional floating-point
error bound is computed after a decision. See NOTE.md for the contracts and math.
"""

import math
import struct
from functools import lru_cache

_ROW = struct.Struct("<5h")
_COUNT = 2048
_PRECISIONS = (192, 384, 768, 1536, 3072, 4096)
_COORDS = range(4)
_TICK = 1 << 126  # one physical tick 1/128 in units of 2^-133


def _integer(x):
    if type(x) is not int:
        raise ValueError("expected an integer")
    return x


def _scale(x):
    if _integer(x) <= 0:
        raise ValueError("scale must be positive")
    return x


def _four(xs):
    if type(xs) not in (tuple, list) or len(xs) != 4:
        raise ValueError("expected four integers in a tuple or list")
    return tuple(_integer(x) for x in xs)


def _decode(word):
    """Finite BF16 pattern to signed count of 2^-133 units."""
    if not 0 <= word <= 65535 or (word & 0x7F80) == 0x7F80:
        raise ValueError("expected a finite unsigned 16-bit BF16 encoding")
    exponent = (word >> 7) & 255
    fraction = word & 127
    units = ((128 + fraction) << (exponent - 1)) if exponent else fraction
    return -units if word & 0x8000 else units


def _round_word(n, d):
    """Nearest even BF16 to a physical rational n/d near [-1,1], d positive."""
    sign = 0x8000 if n < 0 else 0
    n = abs(n) << 133
    # All subnormals and the first binade have unit spacing. At a binade
    # boundary the carry to the next exponent is part of the integer code.
    shift = max(0, (n // d).bit_length() - 8)
    divisor = d << shift
    mantissa, remainder = divmod(n, divisor)
    if 2 * remainder > divisor or (2 * remainder == divisor and mantissa & 1):
        mantissa += 1
    return sign | ((shift << 7) + mantissa)


@lru_cache(maxsize=8192)
def _weight(h, bits):
    """Integer floor/ceiling enclosure of exp(h/512) * 2^bits, |h| <= 2048.

    The diagonal Pade fractions at consecutive even and odd degrees bracket
    the exponential by the integral remainder. No logarithm or float is used.
    """
    scale = 1 << bits
    if h == 0:
        return scale, scale
    # plus, minus represent 512^m P_m(±h/512) for the current degree m.
    old_plus = old_minus = 1
    plus, minus = 1024 + h, 1024 - h
    h2 = h * h
    for m in range(2, bits + 8):
        a = (4 * m - 2) * 512
        old_plus, plus = plus, a * plus + h2 * old_plus
        old_minus, minus = minus, a * minus + h2 * old_minus
        if m < 3 or m % 2 == 0:
            continue
        # For h>0 the even degree m-1 gives the lower bound. Negative h
        # reverses the roles. Both denominators are positive from degree 2.
        if h > 0:
            nl, dl, nu, du = old_plus, old_minus, plus, minus
        else:
            nl, dl, nu, du = plus, minus, old_plus, old_minus
        # Skip large divisions while the exact adjacent gap is over one
        # grid unit. Its numerator in absolute value is 2*|h|^(2m-1).
        if (pow(abs(h), 2 * m - 1) << (bits + 1)) > dl * du:
            continue
        lo = (nl << bits) // dl
        hi = -((-nu << bits) // du)
        if not (0 < lo <= hi <= lo + 2):
            raise ArithmeticError("inconsistent exponential enclosure")
        return lo, hi
    raise ArithmeticError("exponential enclosure exhausted degree budget")


@lru_cache(maxsize=4)
def _grouped(raw):
    """Pool only equal keys. No raw input is held by the resulting truth."""
    bins = [[0, 0, 0, 0, 0] for _ in range(257)]
    for k, a, b, c, d in _ROW.iter_unpack(raw):
        if not (-128 <= k <= 128 and -128 <= a <= 128 and -128 <= b <= 128
                and -128 <= c <= 128 and -128 <= d <= 128):
            raise ValueError("raw key and value ticks must be in [-128,128]")
        bucket = bins[k + 128]
        bucket[0] += 1
        bucket[1] += a
        bucket[2] += b
        bucket[3] += c
        bucket[4] += d
    return tuple((i - 128, row[0], tuple(row[1:]))
                 for i, row in enumerate(bins) if row[0])


def _sums(groups, q, bits):
    dlo = dhi = 0
    nlo = [0] * 4
    nhi = [0] * 4
    for k, count, sums in groups:
        lo, hi = _weight(k * q, bits)
        dlo += count * lo
        dhi += count * hi
        for j in _COORDS:
            v = sums[j]
            nlo[j] += v * (lo if v >= 0 else hi)
            nhi[j] += v * (hi if v >= 0 else lo)
    return dlo, dhi, tuple(nlo), tuple(nhi)


def _squared(lo, hi):
    return (0 if lo <= 0 <= hi else min(lo * lo, hi * hi),
            max(lo * lo, hi * hi))


def _upper_sqrt(n, d):
    """Outward binary64 upper bound on sqrt(n/d) for nonnegative integers."""
    if d == 0:
        return math.inf
    if n == 0:
        return 0.0
    exponent = max(-1074, (n.bit_length() - d.bit_length()) // 2 - 52)
    if exponent < 0:
        n <<= -2 * exponent
    else:
        d <<= 2 * exponent
    a = math.isqrt(n // d)
    if a * a * d < n:
        a += 1
    # a <= 2^53, and the least possible step is exactly 2^-1074.
    try:
        return math.ldexp(float(a), exponent)
    except OverflowError:
        return math.inf


def _on_boundary(groups, z):
    """Prove a polynomial identity via a single exact integer evaluation.

    The evaluation radix exceeds the sum of absolute coefficient bounds.
    A nonzero result is never used to infer a sign at the actual argument.
    """
    # |A_j| coefficient 1-norm <= 2048*128*2^126. |D| norm is 2048.
    bound_a = (_COUNT * 128) << 126
    bound = sum(100 * (bound_a + abs(x) * _COUNT) ** 2 + bound_a**2 for x in z)
    width = bound.bit_length()
    origin = groups[0][0]
    d = 0
    a = [0] * 4
    for k, count, sums in groups:
        shift = width * (k - origin)
        d += count << shift
        for j in _COORDS:
            a[j] += sums[j] << (shift + 126)
    return sum(100 * (d * x - y) ** 2 - y**2 for x, y in zip(z, a)) == 0


def _inside(intervals):
    """Each item is (claim_low, claim_high, actual_low, actual_high) in one unit."""
    settled = True
    for lo, hi, left, right in intervals:
        if hi < lo or hi < left or right < lo:
            return False
        if lo > left or right > hi:
            settled = False
    return True if settled else None


class Truth:
    """Reusable audit for one input and query. Call reference() to construct."""

    __slots__ = ("_groups", "_q", "_fixed", "_zero", "_cache", "_nearest",
                 "_feasibility", "_last")

    def __init__(self, groups, q):
        self._groups = groups
        self._q = q
        _, count, sums = groups[0]
        self._fixed = tuple(
            (sums[j], 128 * count)
            if all(s[j] * count == sums[j] * c for _, c, s in groups) else None
            for j in _COORDS
        )
        self._zero = all(f is not None and f[0] == 0 for f in self._fixed)
        self._cache = {}
        self._nearest = self._feasibility = self._last = None

    def _levels(self):
        for bits in _PRECISIONS:
            if bits not in self._cache:
                self._cache[bits] = _sums(self._groups, self._q, bits)
            yield (1 << bits), self._cache[bits]

    def _component(self, j, sums):
        """Rational lower and upper endpoint of the physical target component."""
        f = self._fixed[j]
        if f is not None:
            return f[0], f[1], f[0], f[1]
        dl, dh, nl, nh = sums
        return (nl[j], 128 * (dh if nl[j] >= 0 else dl),
                nh[j], 128 * (dl if nh[j] >= 0 else dh))

    def _classify(self):
        if self._feasibility is not None:
            return
        for _, sums in self._levels():
            words = []
            for j in _COORDS:
                ln, ld, hn, hd = self._component(j, sums)
                word = _round_word(ln, ld)
                if word != _round_word(hn, hd):
                    break
                words.append(word)
            else:
                self._nearest = tuple(words)
                verdict, _ = self.check(self._nearest)
                self._feasibility = {"PASS": "POSSIBLE", "FAIL": "IMPOSSIBLE",
                                     "UNCERTAIN": "UNDECIDED"}[verdict]
                return
        self._feasibility = "UNDECIDED"

    @property
    def closest(self):
        """Four nearest-even BF16 words, or None if unresolved."""
        self._classify()
        return self._nearest

    @property
    def feasibility(self):
        """POSSIBLE, IMPOSSIBLE, or UNDECIDED for the inclusive norm gate."""
        self._classify()
        return self._feasibility

    def check(self, words):
        """Return (PASS/FAIL/UNCERTAIN, upper relative error or None)."""
        words = _four(words)
        if self._last is not None and self._last[0] == words:
            return self._last[1]
        z = tuple(_decode(x) for x in words)
        result = self._compare(z)
        self._last = words, result
        return result

    def _compare(self, z):
        if self._zero:
            return ("FAIL", None) if any(z) else ("PASS", 0.0)
        boundary_checked = False
        for _, (dl, dh, nl, nh) in self._levels():
            a_low = a_high = r_low = r_high = 0
            for j, x in enumerate(z):
                al, ah = nl[j] * _TICK, nh[j] * _TICK
                lo, hi = _squared(al, ah)
                a_low += lo
                a_high += hi
                fixed = self._fixed[j]
                if fixed is not None and fixed[0] << 133 == x * fixed[1]:
                    continue  # exactly represented coordinate at every key
                zl, zh = (x * dl, x * dh) if x >= 0 else (x * dh, x * dl)
                lo, hi = _squared(zl - ah, zh - al)
                r_low += lo
                r_high += hi
            if 100 * r_high <= a_low:
                return "PASS", _upper_sqrt(r_high, a_low)
            if 100 * r_low > a_high:
                return "FAIL", _upper_sqrt(r_high, a_low)
            if not boundary_checked:
                if _on_boundary(self._groups, z):
                    return "PASS", _upper_sqrt(1, 100)
                boundary_checked = True
        return "UNCERTAIN", None

    def verify(self, status, words=None):
        """HOLD means no delivery. A claimed PASS is checked on its actual words."""
        if type(status) is str:
            if status == "HOLD" and words is None:
                return "HOLD"
            if status == "PASS" and words is not None:
                return self.check(words)[0]
        raise ValueError("expected HOLD without words or PASS with four words")

    def contains(self, dlo, dhi, nlo, nhi, scale):
        """Closed intervals for D and four integer-tick numerators N, divided by scale."""
        _scale(scale)
        lows = (_integer(dlo),) + _four(nlo)
        highs = (_integer(dhi),) + _four(nhi)
        for grid, (dl, dh, nl, nh) in self._levels():
            result = _inside(
                (l * grid, h * grid, a * scale, b * scale)
                for l, h, a, b in zip(lows, highs, (dl,) + nl, (dh,) + nh)
            )
            if result is not None:
                return result
        raise ArithmeticError("unresolved D or N containment")

    def contains_y(self, lo, hi, scale=1):
        """Closed intervals lo/scale through hi/scale for all physical coordinates."""
        return self._contains_y(tuple(zip(_COORDS, _four(lo), _four(hi))), _scale(scale))

    def contains_y_at(self, j, lo, hi, scale=1):
        """Closed interval for physical component j, indexed from zero."""
        if _integer(j) not in _COORDS:
            raise ValueError("expected a component index from 0 to 3")
        return self._contains_y(((_integer(j), _integer(lo), _integer(hi)),), _scale(scale))

    def _contains_y(self, claims, scale):
        for _, sums in self._levels():
            settled = True
            for j, lo, hi in claims:
                ln, ld, hn, hd = self._component(j, sums)
                if hi < lo or hi * ld < ln * scale or lo * hd > hn * scale:
                    return False
                if lo * ld > ln * scale or hi * hd < hn * scale:
                    settled = False
            if settled:
                return True
        raise ArithmeticError("unresolved physical coordinate containment")


@lru_cache(maxsize=24)
def _reference(groups, q):
    return Truth(groups, q)


def reference(raw_bytes, q):
    """Prepare a truth object for 2048 contiguous <5h rows and q in ±1..16."""
    if type(raw_bytes) is not bytes or len(raw_bytes) != _COUNT * _ROW.size:
        raise ValueError("expected exactly 20480 bytes of little-endian <5h rows")
    if not 1 <= abs(_integer(q)) <= 16:
        raise ValueError("query must be a nonzero tick from -16 through 16")
    return _reference(_grouped(raw_bytes), q)
