"""Row-wise packet builder for independent Lens32 control inputs."""

from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "finite_audit"))
from test_verify import QUERIES, WEIGHT, ROM as BASE_ROM, raw, difference, mutate, random_rows
from edge_witness import witness as old_witness

with localcontext() as ctx:
    ctx.prec = 220
    INC = int((Decimal(1) / 512).exp() * 2**480)
ROM = (BASE_ROM[:69410] + INC.to_bytes(61, "little")).ljust(69649, b"\0")


def geometry(a, n):
    j = [0, 3, 5, 8, 10][a]
    w = max((w for w in range(1, 43) if 35 + (32 - n) * j + n * a * w <= 512),
            default=0) if n else 0
    return j, w


def row_weights(keys, q, high):
    if not high:
        return [WEIGHT[q * k] for k in keys]
    step = 2**480
    for _ in range(abs(q)):
        step = step * INC // 2**480
    origin = min(keys) if q > 0 else max(keys)
    bins = [2**480]
    for _ in range(max(keys) - min(keys)):
        bins.append(bins[-1] * step // 2**480)
    return [bins[abs(k - origin)] for k in keys]


def values_for(keys, cols, q, high):
    weights = row_weights(keys, q, high)
    return tuple(Fraction(2**126 * sum(x * w for x, w in zip(col, weights)), sum(weights))
                 for col in cols)


def small(values, stride):
    bits = 0
    for x in reversed(values):
        z = abs(x) * 16
        h = 0
        while z >= 4096:
            z /= 2
            h += 1
        mant = int(z)
        if z != mant and mant % 2 == 0:
            mant += 1
        code = 2**19 * (x < 0) + 4096 * h + mant
        bits = bits * 2**20 + code
    return bits.to_bytes(stride, "little")


def big(values, width):
    frac = min(330, 8 * width - (5 if width < 14 else 6))
    return b"".join((v * 2**frac // 1).to_bytes(width, "little", signed=True)
                    for v in values)


def pack(rows):
    keys, *cols = zip(*rows)
    mask = sum(1 << i for i, col in enumerate(cols) if all(
        sum(x for x, key in zip(col, keys) if key == k) == 0 for k in set(keys)))
    active = [col for i, col in enumerate(cols) if not mask & (1 << i)]
    ordinary, marks, tags = [], [], []
    for q in QUERIES:
        vals = values_for(keys, active, q, False)
        if Fraction(1, 4) <= max(map(abs, vals), default=0) < 16:
            tags.append(32 + len(marks))
            marks.append((q, vals))
        else:
            tags.append(len(ordinary))
            ordinary.append(vals)
    n = len(marks)
    j, w = geometry(len(active), n)
    data = bytes([n, w, mask, *tags]) + b"".join(small(v, j) for v in ordinary)
    for q, vals in marks:
        if w >= 14:
            vals = values_for(keys, active, q, True)
        data += big(vals, w)
    return data.ljust(15872, b"\0")
