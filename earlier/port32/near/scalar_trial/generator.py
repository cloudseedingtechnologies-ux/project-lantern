"""Version 1. Independent 2048-row scalar softmax challenge, stdlib only."""
from hashlib import shake_256
from math import comb
from struct import Struct, iter_unpack

_N = 2048
_ROW = Struct("<5h")
_FAMILIES = ("scatter", "thin", "paired", "moments",
             "floor", "threshold", "midpoints", "permutations")


class _Stream:
    """A bounded stream of 32-bit little-endian words, one per choice."""

    def __init__(self, seed, index):
        domain = b"scalar-trial-v1\0" + bytes([index]) + seed
        self.words = iter_unpack("<I", shake_256(domain).digest(65536))

    def draw(self, size):
        return next(self.words)[0] % size

    def tick(self, step=1):
        return self.draw(256 // step + 1) * step - 128

    def shuffle(self, a):
        for i in range(len(a) - 1, 0, -1):
            j = self.draw(i + 1)
            a[i], a[j] = a[j], a[i]


def _scatter(r, j, step):
    rows = []
    for i in range(_N):
        k = (-128 + 256 * i) if i < 2 else r.tick(step)
        a, b, c, d = (r.tick(step) for _ in range(4))
        if j == 1:
            a, b = k, -k
        elif j == 2:
            a, c = (128 if k >= 0 else -128), abs(k) - 64
        elif j == 3:
            k = (-128 if k < 0 else 128) if i % 3 else k
            a, b, d = (128 if x >= 0 else -128 for x in (a, b, d))
        elif j == 4:
            a, b, c = (k, -k, 0) if i % 7 else (a, b, c)
        elif j == 5:
            a, b, c = (k * k // 64 - 128, -k, k)
        elif j == 6:
            a, b, d = (a, -a, 0) if i % 31 else (0, 0, d)
        elif j == 7:
            a, b, c, d = (x % 5 - 2 for x in (a, b, c, d))
        rows.append((k, a, b, c, d))
    return rows


def _thin(r, j, step):
    keys = ((r.tick(),), (-128, 128), (-128, -127, -126, 127, 128),
            (124, 126, 128), tuple(range(-4, 5)), (-128, -127),
            (-128, 0, 128), (-128, -2, 0, 2, 128))[j]
    rows = []
    for i in range(_N):
        k = keys[i % len(keys)]
        if j in (1, 2, 6) and i >= (1, 5, 11)[(1, 2, 6).index(j)]:
            k = keys[-1]
        a, b, c, d = (r.tick(step) for _ in range(4))
        if j in (1, 6) and i >= (1 if j == 1 else 11):
            a, b, c, d = (0, 0, 0, 0)
        elif j == 3:
            a, b = (128, -128) if k == 126 else (-64, 64)
        elif j == 4 and i % 67:
            a, b, d = 0, 0, 0
        elif j == 5:
            a, b, c = 128, -128, 1
        elif j == 7 and i >= 5:
            k, c, d = 0, 0, 0
        rows.append((k, a, b, c, d))
    return rows


def _pad(rows, r, lo=-128, hi=128, step=1):
    """Fill unused rows with exact, potentially large, cancelling pairs."""
    if len(rows) > _N:
        raise ValueError("row budget exceeded")
    if len(rows) % 2:
        rows.append((lo, 0, 0, 0, 0))
    while len(rows) < _N:
        k = lo + step * r.draw((hi - lo) // step + 1)
        v = tuple(r.tick(step) for _ in range(4))
        rows.append((k, *v))
        rows.append((k, *(-x for x in v)))
    return rows


def _paired(r, j, step):
    lone = (1, -1, 1, -1)
    v = (128, 127, -127, -128)
    minus = tuple(-x for x in v)
    defects = (
        [],
        [(-128, *lone)],
        [(128, *lone), (-128, *lone)],
        [(0, *v), (1, *minus)],
        [(-128, *v), (-127, *minus), (128, 0, 0, 0, 1)],
        [(0, 1, -1, 0, 0), (1, -1, 1, 0, 0)],
        [(128, *v), (127, *minus), (-128, *minus), (-127, *v)],
        [(k, *v) if k & 1 else (k, *minus) for k in range(-8, 8)],
    )[j]
    return _pad(defects, r, step=step)


def _split(k, totals, n, step=1):
    parts = [divmod(v // step, n) for v in totals]
    return [(k, *(step * (q + (i < rem)) for q, rem in parts))
            for i in range(n)]


def _diff(steps, anchor, amplitudes):
    """Represent integer coefficients by a minimal count of rows per key."""
    coeffs = {anchor: 1}
    for s in steps:
        out = {}
        for k, a in coeffs.items():
            out[k] = out.get(k, 0) - a
            out[k+s] = out.get(k+s, 0) + a
        coeffs = out
    rows = []
    for k, a in sorted(coeffs.items()):
        vector = tuple(a * amp for amp in amplitudes)
        n = (max(map(abs, vector)) + 127) // 128
        if n:
            rows.extend(_split(k, vector, n))
    return rows


def _moments(r, j):
    n = (5, 7, 8, 9, 10, 11, 12, 14)[j]
    scale = (97, 64, 31, 15, 12, 9, 5, 2)[j]
    steps = [1 + r.draw(1 + (7 - j) // 2) for _ in range(n)]
    anchor = -sum(steps) // 2 + r.draw(141) - 70
    rows = _diff(steps, anchor, (scale, -scale, 0, 1))
    rows += _diff([1] * (n + 1), -anchor - n, (0, 0, 1, -1))
    return _pad(rows, r)


def _floor(r, j):
    amps = ((1, 0, 0, 0), (3, -1, 2, 0), (4, 0, 0, 0), (4, 4, -4, -4),
            (5, 0, 0, 0), (8, -4, 1, 0), (12, -9, 4, -1), (24, 13, -21, 9))[j]
    center = r.draw(161) - 80
    return _pad(_diff([1] * 13, center - 6, amps), r, center - 16, center + 16)


def _bracket(r, high):
    # Fixed denominator construction. The second occupancy vector differs
    # from the first by the coefficients of x**61 * (x-1)**7.
    counts = {48: 1, 52: 2, 54: 1, 55: 2, 56: 3, 57: 6, 58: 19, 59: 20,
              60: 898, 61: 45, 62: 80, 63: 167, 64: 141, 65: 125, 66: 92,
              67: 90, 68: 45, 69: 11, 70: 15, 71: 13, 72: 6, 76: 1, 80: 1}
    if high:
        for i in range(8):
            counts[61+i] += (-1)**(7-i) * comb(7, i)
    offset = r.draw(160) - 120
    rows = _diff([1] * 13, offset, (4, 0, 0, 0))
    for k, count in counts.items():
        rows.extend([(k + offset, 0, 0, 0, 0)] * count)
    return rows


def _threshold(r, j):
    if j < 2:
        return _bracket(r, j)
    if j < 4:
        rows = _diff([1] * 13, 0, (2, 0, 0, 0))
        a = 6 if j == 2 else 5
        filler = (_N - len(rows)) // 2
        for k in (a, 13-a):
            rows.extend([(k, 0, 0, 0, 0)] * filler)
        return rows
    steps = ([1] * 14 + [32], [1] * 14 + [3, 4],
             [1] * 16 + [16], list(range(1, 23)))[j-4]
    amp = ((1, 0, 0, 0), (1, -1, 0, 0), (1, -1, -1, 1), (1, 0, -1, 0))[j-4]
    return _pad(_diff(steps, -(sum(steps) // 2), amp), r, -8, 8)


def _midpoints(r, j, step):
    if j in (2, 3):
        n = _N
        totals = (514, -518, 0, 526) if j == 2 else (257, -259, 261, -263)
    else:
        n = 4 * step
        totals = tuple(step * v for v in (257, 259, -261, -263))
    rows = []
    for i in range(_N // n):
        k = r.tick(step)
        if j in (4, 5, 6, 7) and i < 2:
            k = (-128, 128)[i]
        rows.extend(_split(k, totals, n, step))
    if j >= 4:
        delta = (1, -1, step, 1)[j-4]
        for index, sign in ((0, 1), (n, -1)):
            k, a, b, c, d = rows[index]
            change = delta * sign
            rows[index] = (k, a + change, b - change, c,
                           d + (change if j == 7 else 0))
            if j == 4:
                break
    return rows


def _orient(rows, r):
    axes = [1, 2, 3, 4]
    r.shuffle(axes)
    signs = [1 - 2 * r.draw(2) for _ in axes]
    return [(row[0], *(s * row[a] for a, s in zip(axes, signs))) for row in rows]


def generate(seed: bytes):
    """Yield 64 independent-format trial records in stable ordinal order."""
    if not isinstance(seed, bytes) or len(seed) != 32:
        raise ValueError("expected a 32-byte seed")
    for index in range(64):
        family, j = divmod(index, 8)
        source = index if family != 7 else index - j % 4
        if index in (41, 43):
            source = index - 1
        r = _Stream(seed, source)
        m = 6 if source in (0, 4, 9, 11, 15, 16, 48, 50, 54, 56) else 7
        step = 1 << (7 - m)
        qs = [1, -1, 16, -16] if j % 2 else [1, -1, 2, -2]
        if family in (0, 1, 2, 6):
            qs = [1 + r.draw(4), -5 - r.draw(5), 10 + r.draw(7), -16]
        if family == 5:
            qs = [1, -1, 2, -2] if j < 4 else [1, -1, j-2, 2-j]
        if family == 7:
            qs = [1, -1, 16, -16]
        if m == 6:
            qs = [2, -4, 14, -16]
        r.shuffle(qs)
        if family == 0:
            rows = _scatter(r, j, step)
        elif family == 1:
            rows = _thin(r, j, step)
        elif family == 2:
            rows = _paired(r, j, step)
        elif family == 3:
            rows = _moments(r, j)
        elif family == 4:
            rows = _floor(r, j)
        elif family == 5:
            rows = _threshold(r, j)
        elif family == 6:
            rows = _midpoints(r, j, step)
        else:
            rows = _scatter(r, 0, step) if j < 4 else _floor(r, 3)
        rows = _orient(rows, r)
        if len(rows) != _N:
            raise ValueError(f"unexpected row count at {index}: {len(rows)}")
        if family < 7 or j % 4 == 2:
            r.shuffle(rows)
        elif j % 4 == 1:
            rows.reverse()
        elif j % 4 == 3:
            rows.sort()
        raw = b"".join(_ROW.pack(*row) for row in rows)
        yield "trial", f"scalar{index:02d}", _FAMILIES[family], m, raw, tuple(qs), 4
