"""Offline BF16 referee for the seven-exponent family. Python standard library only.
Inputs are raw (j,b,64 words,multiplicity) rows and the signed T in T/2**149.
The reference calculation has its own precision budget. It is never a proposal.
"""
from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from math import isqrt

A = 1 << 149
PPQ = 10**15
TIERS = (384, 832, 2048, 4096, 8192)
MAXWORD = 0x3f80


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _units(word):
    # Integer multiples of 2**-133, including the implicit bit where present.
    _require(type(word) is int and 0 <= word < 65536, 'invalid word')
    s, raw = divmod(word, 32768)
    e, f = divmod(raw, 128)
    _require(e < 255, 'nonfinite word')
    return (1 - 2*s) * (f if e == 0 else (128 + f) * (1 << (e - 1)))


def _code(i):
    k = i - MAXWORD
    return k if k >= 0 else 32768 - k


# The true target is a convex average of vectors in [-1,1]^64.
LEVEL = tuple(_units(_code(i)) for i in range(2*MAXWORD + 1))


def _nearest_index(n, d):
    hi = bisect_right(LEVEL, n // d)
    if hi == 0:
        return 0
    if hi == len(LEVEL):
        return hi-1
    cmp = 2*n - (LEVEL[hi-1] + LEVEL[hi]) * d
    return hi if cmp > 0 or (cmp == 0 and hi % 2 == 0) else hi-1


def _up(a, b):
    return -((-a) // b)


@lru_cache(maxsize=512)
def _powers(T, bits):
    """Scaled bounds for exp(k*T/A), k=0..12. Arguments are signed."""
    S = 1 << bits
    if T == 0:
        return ((S, S),)*13
    # Taylor at |T|/(A*2**12), then twelve outward squarings.
    n, d = abs(T), A << 12
    a = b = lo = hi = S
    k = 0
    while b > 1:
        k += 1
        a = (a*n) // (k*d)
        b = _up(b*n, k*d)
        lo += a
        hi += b
    # The omitted sum is < the last summand by a geometric bound.
    hi += 1
    for _ in range(12):
        lo = lo*lo // S
        hi = _up(hi*hi, S)
    if T < 0:
        lo, hi = S*S // hi, _up(S*S, lo)
    out = [(S, S)]
    for _ in range(12):
        left, right = out[-1]
        out.append((left*lo // S, _up(right*hi, S)))
    return tuple(out)


def _bounds(poly, powers):
    left = right = 0
    for value, (a, b) in zip(poly, powers):
        if value > 0:
            left += a * value
            right += b * value
        elif value < 0:
            left += b * value
            right += a * value
    return left, right


def _product(a, b):
    out = [0]*(len(a)+len(b)-1)
    for i, x in enumerate(a):
        if x:
            for j, y in enumerate(b):
                if y:
                    out[i+j] += x*y
    return out


def _ceil_root(n, d):
    # Smallest k with k^2*d >= n*10^30. n >= 0 and d > 0.
    return 0 if n == 0 else 1 + isqrt((n*PPQ*PPQ - 1) // d)


class Reference:
    def __init__(self, rows, T):
        _require(type(T) is int and abs(T) <= A, 'invalid query')
        self._T = T
        m = 7 if T else 1
        D = [0]*m
        columns = [[0]*m for _ in range(64)]
        count = 0
        for j, b, values, repeats in rows:
            _require(type(j) is int and -144 <= j <= 0 and
                     type(b) is int and 0 <= b <= 6 and
                     type(repeats) is int and 1 <= repeats <= 65536 and
                     len(values) == 64, 'invalid row')
            count += repeats
            _require(count <= 65536, 'too many tokens')
            if T == 0:
                b = 0
            weight = repeats * (1 << (144 + j))
            D[b] += weight
            for c, w in enumerate(values):
                v = _units(w)
                _require(abs(v) <= 1 << 133, 'value out of range')
                columns[c][b] += v * weight
        _require(count > 0, 'no rows')
        self._D = tuple(D)
        self._columns = tuple(tuple(v) for v in columns)
        self._mass = {}
        self._square = {}
        self._cache = {}
        # S is the exact polynomial sum N_i^2. At zero query all
        # coefficients have already been combined into the constant term.
        S = [0]*(2*m-1)
        closest = {}
        for v, copies in Counter(self._columns).items():
            for j, s in enumerate(_product(v, v)):
                S[j] += copies * s
            closest[v] = self._round(v)
        self._S = tuple(S)
        self.nearest = tuple(closest[v] for v in self._columns)
        status, _ = self.evaluate(self.nearest)
        if status == 'unknown':
            raise ArithmeticError('inconclusive BF16 feasibility')
        self.feasible = status == 'good'

    def _round(self, v):
        if not any(v):
            return 0
        for bits in TIERS:
            powers = _powers(self._T, bits)
            if bits not in self._mass:
                self._mass[bits] = _bounds(self._D, powers)
            dl, dh = self._mass[bits]
            l, h = _bounds(v, powers)
            a = _nearest_index(l, dh if l >= 0 else dl)
            b = _nearest_index(h, dl if h >= 0 else dh)
            if a == b:
                return _code(a)
            if b == a + 1:
                midpoint = LEVEL[a] + LEVEL[b]
                if all(2*x == midpoint*y for x, y in zip(v, self._D)):
                    return _code(a if a%2 == 0 else b)
        raise ArithmeticError('inconclusive BF16 nearest neighbor')

    def evaluate(self, words):
        """Return (status, exact ceil of relative error times 10**15 if good).
        Malformed words raise. The oracle never infers a pass from an overlap.
        """
        words = tuple(words)
        _require(len(words) == 64, 'output shape')
        z = tuple(map(_units, words))
        if z not in self._cache:
            self._cache[z] = self._compare(z)
        return self._cache[z]

    def _compare(self, z):
        S = self._S
        if not any(S):
            return ('bad', None) if any(z) else ('good', 0)
        # W = sum_i (D*z_i - N_i)^2 = S + D*(D*||z||^2 - 2 <N,z>).
        q = sum(x*x for x in z)
        linear = [q*d for d in self._D]
        for x, v in zip(z, self._columns):
            if x:
                for j, c in enumerate(v):
                    linear[j] -= (2*x)*c
        W = tuple(s + r for s, r in zip(S, _product(self._D, linear)))
        for bits in TIERS:
            powers = _powers(self._T, bits)
            if bits not in self._square:
                self._square[bits] = _bounds(S, powers)
            sl, sh = self._square[bits]
            if sl <= 0:
                continue
            if not any(W):
                return 'good', 0
            wl, wh = _bounds(W, powers)
            if 100*wl > sh:
                return 'bad', None
            low = _ceil_root(max(0, wl), sh)
            high = _ceil_root(wh, sl)
            if high == low or (high == low + 1 and
                              all(w*PPQ**2 == s*low**2 for w, s in zip(W, S))):
                return ('good', low) if 10*low <= PPQ else ('bad', None)
        return 'unknown', None


def classify(rows, T):
    return Reference(rows, T)
