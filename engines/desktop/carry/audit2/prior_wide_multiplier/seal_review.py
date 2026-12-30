"""Independent scalar Echo seal checker, with no producer imports.

check(raw, m, tag, tree) reconstructs the contract from physical rows and
validates every byte, including the spare records. Never use to supply hints.
"""
from functools import lru_cache
from math import comb, factorial, prod
from struct import iter_unpack

_CUTOFF = {'E0': 0, 'E23': 23, 'E31': 31, 'D128': 31, 'D344': 31}


def _require(test, why):
    if not test:
        raise ValueError(why)


def _signed_bytes(bound):
    w = 1
    while bound >= 1 << (8*w-1):
        w += 1
    return w


@lru_cache(maxsize=2)
def _basis(m):
    # Forward-difference radii are independent of q for legal nonzero queries.
    # Only degree six has a zero abscissa (at index 3), whose width vanishes.
    knots = tuple(32*j-16*m for j in range(m+1))
    d = factorial(m) * 32**m * prod(128-k for k in knots)
    delta = tuple((2**j-(comb(j,3) if m == 6 and j >= 3 else 0)) *
                  (d // (factorial(j)*32**j)) for j in range(m+1))
    basis = {k: tuple(prod(k-x for x in knots[:j]) for j in range(m+2))
             for k in range(-128,129)}
    maxima = tuple(max(map(abs, col)) for col in zip(*basis.values()))
    penalty = sum(delta[j]*maxima[j] for j in range(m+1))
    bounds = (*maxima[:-1], penalty, maxima[-1], maxima[-1])
    widths = tuple(_signed_bytes(2048*128*x) for x in bounds)
    _require(5*sum(widths) <= 480, 'insufficient space for folded root')
    return basis, delta, widths


def _group(raw):
    rows = {}
    for row in iter_unpack('<hhhhh', raw):
        _require(all(-128 <= x <= 128 for x in row), 'physical tick outside domain')
        k = row[0]
        if k not in rows:
            rows[k] = [0]*5
        counts = rows[k]
        counts[0] += 1
        for j in (1, 2, 3, 4):
            counts[j] += row[j]
    return rows


def _field(buf, at, width, expected, label, signed=False):
    value = int.from_bytes(buf[at:at+width], 'little', signed=signed)
    if value != expected:
        raise ValueError(f'{label} at byte {at} differs from raw rows')
    return at+width


def _details(buf, start, rows):
    at = start
    for key in sorted(rows):
        count, a, b, c, d = rows[key]
        at = _field(buf, at, 2, key, 'sorted key', True)
        at = _field(buf, at, 2, count, 'mass')
        # Decode two independent signed 20-bit values from each 5-byte lane.
        for expected in ((a,b), (c,d)):
            top, bottom = divmod(int.from_bytes(buf[at:at+5], 'little'), 1 << 20)
            pair = tuple(x if x < 524288 else x-1048576 for x in (bottom, top))
            _require(pair == expected, f'value sums at byte {at}')
            at += 5
    return at


def _folded(buf, start, rows, m):
    basis, delta, widths = _basis(m)
    at = start
    for axis in range(5):
        # Compute each column independently. Split residuals by sign before
        # deriving net and magnitude, as in the original signed-bucket form.
        moment = [sum(v[axis]*basis[k][j] for k,v in rows.items())
                  for j in range(m+1)]
        radius = sum(abs(x)*d for x,d in zip(moment, delta, strict=True))
        residuals = [v[axis]*basis[k][-1] for k,v in rows.items()]
        positive = sum(x for x in residuals if x > 0)
        negative = -sum(x for x in residuals if x < 0)
        fields = (*moment, radius, positive-negative, positive+negative)
        for i, (width, x) in enumerate(zip(widths, fields, strict=True)):
            at = _field(buf, at, width, x, f'axis {axis} field {i}', True)
    return at


def check(raw: bytes, m: int, tag: str, tree: bytes) -> bool:
    """Return True on exact equality. Reject invalid domains and any byte drift."""
    _require(isinstance(raw, (bytes, bytearray)) and len(raw) == 20480, 'raw size')
    _require(isinstance(tree, (bytes, bytearray)) and len(tree) == 15872, 'record allocation')
    _require(type(m) is int and m in (6, 7), 'degree')
    _require(type(tag) is str and tag in _CUTOFF, 'method')
    rows = _group(raw)
    n = len(rows)
    buf = memoryview(tree)
    at = _field(buf, 0, 2, n, 'distinct count')
    for high in (False, True):
        for axis in range(5):
            penalty = sum(abs(v[axis]) for k,v in rows.items() if high or k != 0)
            at = _field(buf, at, 3, (29 if high else 1)*penalty, 'radius')
    _require(at == 32, 'header')
    echo = tag[0] == 'E'
    if n <= _CUTOFF[tag]:
        at = _details(buf, at, rows)
        _require(at <= 512 and not any(buf[at:512]), 'inline list padding')
        at = _folded(buf, 512, rows, m) if echo else 512
    else:
        if echo:
            at = _folded(buf, at, rows, m)
        _require(at <= 512 and not any(buf[at:512]), 'root padding')
        at = _details(buf, 512, rows)
    _require(not any(buf[at:]), 'tail or unused records')
    return True
