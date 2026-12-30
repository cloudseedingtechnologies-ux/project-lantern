"""Independent exhaustive-precision referee. No project-code imports.

solve(rows, T) -> (64 nearest-even BF16 words, feasibility, largest p visited)
The last field is the fractional grid exponent p, not arithmetic word size.
No comparisons use floating point. See FULL.md for the convergence proof.
"""
from bisect import bisect_left
from collections import Counter
from functools import lru_cache

A = 1 << 149
M = 0x3f80
RADIX_BITS = 608
PACK = 1 << RADIX_BITS
LAST = 1 << 2010  # theoretical ceiling only, never an allocation recommendation
POW_ERROR = 1 << 24


def _guard(valid, why):
    if not valid:
        raise ValueError(why)


def _magnitude(i):
    if i < 256:
        return i
    unit = 1 << ((i >> 7)-1)
    return (i % 128 + 128)*unit


def _decode(w):
    _guard(type(w) is int and 0 <= w <= 65535 and (w & 32767) <= M, 'BF16 value')
    return _magnitude(w) if w < 32768 else -_magnitude(w-32768)


def _word(i):
    j = i - M
    return 32768 - j if j < 0 else j


LEVEL = tuple(_decode(_word(i)) for i in range(2*M+1))
CUT = tuple(a+b for a,b in zip(LEVEL, LEVEL[1:]))


def _guess(n, d):
    # Search the doubled integer midpoints, then settle the sole possible tie.
    a, b = divmod(2*n, d)
    i = bisect_left(CUT, a)
    if i < len(CUT) and CUT[i] == a and (b or i & 1):
        i += 1
    return i


def _pack(v):
    y = 0
    for x in reversed(v):
        y = (y << RADIX_BITS) + x
    return y


def _digits(y):
    out = []
    for _ in range(13):
        q = (y + PACK//2) >> RADIX_BITS
        out.append(y - (q << RADIX_BITS))
        y = q
    _guard(y == 0 and sum(map(abs,out)) < 1 << 601, 'degree or height')
    return out


def _margin(weights, nums, cells):
    # Evaluate at a single integer base and recover 13 balanced coefficients.
    d = _pack(weights)
    total = 0
    for v, n, i in zip(nums, nums.values(), cells):
        a = _pack(v)
        r = a - LEVEL[i]*d
        total += n*(a*a - 100*r*r)
    return _digits(total)


@lru_cache(maxsize=1024)
def _powers(u, p):
    # Direct downward Horner with factorial tail. The one-sided error in
    # every rounded power is less than 2**24 ticks on the scale S.
    S = 1 << p
    if u == 0:
        return (S,)*13
    m, fac = 1, 2
    while fac < 2*S:
        m += 1
        fac *= m+1
    x = S
    for k in range(m,0,-1):
        x = S + (u*x // (k*A))
    y = [S,x]
    for _ in range(11):
        y.append((y[-1]*x) >> p)
    return tuple(y)


def _evaluate(v, powers):
    q = sum(x*y for x,y in zip(v,powers) if x)
    err = sum(abs(x) for x in v[1:])*POW_ERROR
    return q, err


def _nearest(weights, nums, powers):
    d, delta = _evaluate(weights,powers)
    cells = []
    for v in nums:
        n, eps = _evaluate(v, powers)
        i = _guess(n,d)
        for j in (i-1, i):
            if 0 <= j < len(CUT):
                h = CUT[j]
                if abs(2*n - h*d) <= 2*eps + abs(h)*delta:
                    if any(2*a != h*b for a,b in zip(v,weights)):
                        return None
                    _guard(i % 2 == 0, 'tie parity')
        cells.append(i)
    return cells


def _collect(rows, T):
    _guard(type(T) is int and abs(T) <= A, 'T')
    bins = 7 if T else 1
    weights = [0]*bins
    nums = [[0]*bins for _ in range(64)]
    count = 0
    for j, b, v, c in rows:
        _guard(type(j) is int and -144 <= j <= 0, 'j')
        _guard(type(b) is int and 0 <= b <= 6, 'b')
        _guard(type(c) is int and 1 <= c <= 65536, 'count')
        count += c
        _guard(count <= 65536 and len(v) == 64, 'capacity or dimension')
        index = 0 if not T else b if T > 0 else 6-b
        a = c << (j+144)
        weights[index] += a
        for col, word in zip(nums,v,strict=True):
            col[index] += _decode(word)*a
    _guard(count > 0,'empty')
    return tuple(weights), tuple(map(tuple,nums))


def solve(rows,T):
    """Nearest words for every request, including ones impossible in BF16."""
    weights, columns = _collect(rows,T)
    nums = Counter(columns)
    p = 192 if T else 0
    cells = None
    while True:
        powers = _powers(abs(T),p)
        if cells is None:
            cells = _nearest(weights, nums, powers)
            if cells is not None:
                by_column = {v:_word(i) for v,i in zip(nums,cells)}
                nearest = tuple(by_column[v] for v in columns)
                margin = _margin(weights,nums,cells)
                if not any(margin):
                    return nearest, True, p
        if cells is not None:
            v, err = _evaluate(margin,powers)
            if abs(v) > err:
                return nearest, v > 0, p
        if p == 0 or p >= LAST:
            raise ArithmeticError('unreachable precision bound')
        p = min(2*p,LAST)
