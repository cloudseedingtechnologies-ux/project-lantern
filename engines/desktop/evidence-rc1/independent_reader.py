"""Independent 407 readback. Usage: python3 -IBS independent_reader.py RAW_TXT

An integer BF16 quantum is 2^-133. Thus all logits have a common exact
denominator 2^266. Subtract the maximum and enclose each weight with integer
endpoints on a 2^-1536 grid. For a huge positive gap g, 0 < exp(-g) < 2^-1536
since e > 2. For the moderate gaps use a positive Taylor sum, invert and square.

Collect weight intervals by distinct V coordinate value. The real average
lies between the corner averages of this box. In fact the true masses are a
convex combination of all corners with strictly positive coefficients (ignore
fixed dimensions). Rescaling those coefficients by each corner denominator
and normalizing gives the same property for the average. Hence unequal
endpoints are BOTH strict. This preserves a nonzero tail after cancellation.

In binary64 quanta each squared-error test is a convex quadratic in that one
unknown coordinate. Its constant includes every observed coordinate. Check
the endpoints, then use monotonicity or the global minimum to certify failure.
All comparisons are exact. An unresolved interval aborts the readback.
"""
import struct
import sys
from fractions import Fraction
from functools import lru_cache
from itertools import product

T, D = 132, 64
GRID = 1 << 1536
FORMATS = ("FP64", "FP32", "BF16")


def units(word, bits, frac):
    """Finite IEEE value in units of its least positive subnormal."""
    exponent = (word & ((1 << (bits - 1)) - 1)) >> frac
    if exponent == (1 << (bits - frac - 1)) - 1:
        raise ValueError("nonfinite word")
    mantissa = word & ((1 << frac) - 1)
    if exponent:
        mantissa = (mantissa + (1 << frac)) << (exponent - 1)
    return -mantissa if word >> (bits - 1) else mantissa


@lru_cache(None)
def weight(gap):
    if gap == 0:
        return GRID, GRID
    if gap > (65535 << 266):
        return 0, 1
    if not 0 < gap < (1024 << 266):
        raise ValueError("unexpected logit gap")
    x = Fraction(gap, 1 << 276)  # gap / 2^266 / 1024
    term = partial = Fraction(1)
    for k in range(1, 97):
        term *= x / k
        partial += term
    # Successive omitted terms have ratio < 1/2 since 0 < x < 1.
    upper = partial + 2 * term * x / 97
    lo, hi = GRID // upper, -(-GRID // partial)
    for _ in range(10):
        lo, hi = lo * lo // GRID, -(-(hi * hi) // GRID)
    return lo, hi


def reference(encoded):
    words = struct.unpack(f"<{(1 + 2*T)*D}H", bytes.fromhex(encoded))
    data = [units(w, 16, 7) for w in words]
    q, keys, values = data[:D], data[D:(T+1)*D], data[(T+1)*D:]
    axes = {j % D for j, v in enumerate(values) if v}
    if len(axes) > 1:
        raise ValueError("multiple active axes")
    axis = next(iter(axes), 0)
    scores = [sum(a*b for a, b in zip(q, keys[j:j+D]))
              for j in range(0, T*D, D)]
    peak = max(scores)
    masses = {}
    for v, s in zip(values[axis::D], scores):
        low, high = weight(peak - s)
        old_l, old_h = masses.get(v, (0, 0))
        masses[v] = old_l + low, old_h + high
    if len(masses) > 3:
        raise ValueError("unexpected number of distinct values")
    corners = []
    for m in product(*masses.values()):
        num = sum(v*w for v, w in zip(masses, m))
        corners.append(Fraction(num << (1074 - 133), sum(m)))
    return axis, min(corners), max(corners)


def verdict(target, encoded, radius=None):
    axis, low, high = target
    z = [units(w, 64, 52) for w in struct.unpack("<64Q", bytes.fromhex(encoded))]
    norm2 = sum(v*v for v in z)
    if radius is None:
        a, b, c = 99, 100*z[axis], 100*norm2
    else:
        if radius < 0:
            raise ValueError("negative radius")
        a, b, c = 1, z[axis], norm2 - radius*radius
    def residual(y):
        return (a*y - 2*b)*y + c
    left, right = residual(low), residual(high)
    if max(left, right) <= 0:
        return "PASS"
    if (low == high or a*c > b*b or
            (left >= 0 and a*low >= b) or (right >= 0 and a*high <= b)):
        return "FAIL"
    raise ArithmeticError("unresolved squared-error comparison")


def readback(stream):
    for i in range(618):
        def record(tag, *fields):
            row = stream.readline().split()
            prefix = [tag, str(i), *map(str, fields)]
            if row[:len(prefix)] != prefix:
                raise ValueError(f"expected {prefix}")
            return row
        target = reference(record("I")[3])
        for j in range(8):
            record("P", j)
        for mode, name in enumerate(FORMATS):
            for fb in (1, 0):
                r = record("R", mode, fb)
                if len(r) != 21:
                    raise ValueError(f"bad R length at {i}")
                if r[9] == "1":  # uncertified_refused_heads
                    print(i, name, fb, "NA", "NA")
                    continue
                if r[4] != "1" or r[9] != "0":
                    raise ValueError(f"ambiguous delivery at {i} {name} {fb}")
                budget = struct.unpack("<6Q", bytes.fromhex(r[17]))
                delivery = verdict(target, r[20])
                proxy = verdict(target, r[19], units(budget[5], 64, 52))
                print(i, name, fb, delivery, proxy)
        record("W")
        for start in range(0, T, D):
            record("U", start)
    if stream.readline():
        raise ValueError("trailing transcript data")


if __name__ == "__main__":
    with open(sys.argv[1], encoding="ascii") as transcript:
        readback(transcript)
