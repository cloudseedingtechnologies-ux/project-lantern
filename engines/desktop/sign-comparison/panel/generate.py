"""Independent seven-bin test inputs. No candidate or grading dependencies."""
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from math import comb, factorial, gcd, lcm
from pathlib import Path


@lru_cache(maxsize=None)
def _weights(mults):
    """Confluent exponential divided difference at integer nodes 0,...,6."""
    entries = []
    for i, m in enumerate(mults):
        if not m:
            entries.append([])
            continue
        s = [1] + [0] * (m - 1)
        for j, n in enumerate(mults):
            if not n or i == j:
                continue
            b = [Fraction((-1)**d * comb(n+d-1, d), (i-j)**(n+d))
                 for d in range(m)]
            s = [sum(s[d-h]*b[h] for h in range(d+1)) for d in range(m)]
        entries.append([s[m-1-h] / factorial(h) for h in range(m)])
    scale = lcm(*(c.denominator for row in entries for c in row))
    ints = [[int(c*scale) for c in row] for row in entries]
    for deg in range(sum(mults)):
        check = sum(c * i**(deg-h) * (factorial(deg)//factorial(deg-h))
                    for i, row in enumerate(ints)
                    for h, c in enumerate(row) if deg >= h)
        assert check == (scale if deg + 1 == sum(mults) else 0)
    return ints


def _contact(mults, a, k):
    """Positive at exp(a/2**k), a > 0."""
    p = [sum((c * a**h) << (k*(max(mults)-1-h)) for h, c in enumerate(row))
         for row in _weights(mults)]
    scale = gcd(*p)
    return [v//scale for v in p]


class _Draw:
    """Separate integer draws for each serial, independent of Python RNG versions."""
    def __init__(self, seed, index):
        self.key = b'orbital-pairs/v1\0' + seed + index.to_bytes(2, 'big')
        self.n = 0

    def __call__(self, bound):
        # Uniform choices by rejection, with no floating point.
        while True:
            self.n += 1
            n = int.from_bytes(sha256(self.key + self.n.to_bytes(4, 'big')).digest(), 'big')
            if n < (1 << 256) - ((1 << 256) % bound):
                return n % bound


def _square(p):
    return [sum(u*v for i, u in enumerate(p) for j, v in enumerate(p) if i+j == t)
            for t in range(2*len(p)-1)]


def _mul(p, q):
    return [sum(u*v for i, u in enumerate(p) for j, v in enumerate(q) if i+j == t)
            for t in range(len(p)+len(q)-1)]


def _decode(w):
    w0 = w & 32767
    s = -1 if w >> 15 else 1
    e, m = divmod(w0, 128)
    return s * (m if e == 0 else (128 + m) << (e-1))


def _word(byte, shift, negative):
    """BF16 encoding of an unsigned byte times 2**shift, in 2**-133 units."""
    if not byte:
        return 0
    order = byte.bit_length() - 1
    e = order + shift
    w = byte << shift if e < 7 else (e-7)*128 + (byte << (7-order))
    assert w <= 0x3f80
    return w + (0x8000 if negative else 0)


def _encode(d, columns):
    """Pack exact integer numerators and pad to the prescribed slope mass."""
    rows = []
    for j, mass in enumerate(d):
        left = mass
        bank = [c[j] for c in columns]
        assert all(abs(v) < 1 << 288 for v in bank)
        for offset in range(0, 288, 8):
            shift = min(126 if offset == 280 else 125, offset)
            power = min(144, offset-shift)
            count = 1 << (offset-shift-power)
            words = [_word((abs(v) >> offset) & 255, shift, v < 0) for v in bank]
            if any(words):
                rows.append([power-144, j, words, count])
                left -= count << power
        assert left >= 0
        high, low = divmod(left, 1 << 144)
        if high:
            rows.append([0, j, [0]*64, high])
        # Five-bit digits limit row count while preserving the exact mass.
        for b in range(0,144,5):
            digit = (low >> b) & 31
            if digit:
                rows.append([b-144, j, [0]*64, digit])
    return rows


def _unpack(rows):
    mass = [0]*7
    columns = [[0]*7 for _ in range(64)]
    for e, j, words, count in rows:
        m = count << (144+e)
        mass[j] += m
        for col, w in zip(columns, words):
            col[j] += m * _decode(w)
    return mass, columns


def _poly(a, k, rng, alternate):
    # Use mixed node multiplicities in the upper range of dyadic denominators.
    shapes = [
        (3,3,3,3,3,3,3), (3,3,3,2,3,3,3),
        (3,3,2,3,2,3,3), (2,3,3,3,3,3,2),
        (2,3,3,2,3,3,2), (2,3,2,2,2,3,2),
        (2,2,2,2,2,2,2)]
    candidates = []
    for m in shapes:
        p = _contact(m, a, k)
        size = max(abs(v).bit_length() for v in p)
        if size <= 287:
            if not candidates or sum(m) >= candidates[0][0]-2:
                candidates.append((sum(m),p,size))
    if not candidates:
        raise ArithmeticError('No admissible shape')
    _,p,size = candidates[rng(len(candidates)) if alternate else 0]
    factor = 1 + rng(1 << min(14, 287-size))
    return [u*factor for u in p]


# p, z, residual lengths.  2*p*99**2 + (2*z)**2 + sum(t**2) = 400*(z**2+p).
_PAIRS = [
    (1, 7, [14, 2, 1, 1]), (2, 10, [34, 6, 2]),
    (3, 13, [96, 10, 1, 1]), (4, 14, [28, 4, 2, 2]),
    (5, 16, [73, 6, 1]), (7, 19, [92, 8, 3, 2, 1]),
    (8, 20, [69, 4, 2, 1, 1, 1])]


def _formal(i, a, k, rng):
    rotating = i >= 96
    exact = i >= 192
    K = (1 << 143) + (rng(1 << 39) << 90) + (i << 48)
    if rotating:
        pairs, z, rest = _PAIRS[(0, 3)[rng(2)]]
        U = [4 + rng(2) for _ in range(4)]
        V = [[-1,3,-3,1], [1,-1,-1,1], [-1,-1,1,1]][(i//2)%3]
        h = [K*(u+v) for u,v in zip(_square(U), _square(V))]
    else:
        pairs, z, rest = _PAIRS[rng(len(_PAIRS))]
        h = [K*(21+rng(32)) for _ in range(7)]
    d = [198*v for v in h]
    design = [z] + [0]*len(rest)
    f = [[r*v for v in h] for r in [-2*z]+rest]
    if rotating:
        assert rest[0] == 2*z
        f[1] = [2*z*K*(u-v) for u,v in zip(_square(U), _square(V))]
        f.append([4*z*K*u for u in _mul(U, V)])
        design.append(0)
    perturb = [[0]*7 if exact else _poly(a,k,rng,j%2) for j in range(pairs)]
    for p in perturb:
        f.extend([[99*t - u for t,u in zip(h,p)], [99*t + u for t,u in zip(h,p)]])
        design.extend([0,-1])
    direction = 1 if i % 2 == 0 else -1
    if rotating:
        for j in (0,1):
            f[j] = [t + direction*u for t,u in zip(f[j],perturb[0])]
    # Check the full projected polynomial, not only its value at X=1.
    expected = [-2*sum(x) for x in zip(*map(_square, perturb))]
    if rotating:
        q = perturb[0]
        expected = [e + direction*8*z*K*v - 2*w for e,v,w in
                    zip(expected,_mul(_square(V),q),_square(q))]
    columns = [[200*zi*t + u for t,u in zip(h,fi)] for zi,fi in zip(design,f)]
    margin = [0]*13
    for col,zi in zip(columns,design):
        err = [t-zi*m for t,m in zip(col,d)]
        margin = [s + n - 100*b for s,n,b in zip(margin,_square(col),_square(err))]
    assert margin == [99*v for v in expected]
    columns += [[0]*7 for _ in range(64-len(columns))]
    for j in range(63,0,-1):
        b = rng(j+1)
        columns[j],columns[b] = columns[b],columns[j]
    for j, col in enumerate(columns):
        if rng(2):
            columns[j] = [-t for t in col]
    rows = _encode(d,columns)
    assert _unpack(rows) == (d,columns)
    return rows


def _broad(i, rng):
    """Cancellation is exact at tick zero, even for widely mixed BF16 ranges."""
    rows = []
    special = [1, 127, 128, 129, 255, 256, 0x3f7f, 0x3f80]
    for j in range(4):
        e = -rng(145)
        count = 1+rng(8192)
        words = [(1+rng(0x3f80) if k>=8 else special[k]) + (rng(2)<<15)
                 for k in range(64)]
        rows.extend([[e,j,words,count], [e,6-j,[w ^ 0x8000 for w in words],count]])
    return rows


def cases(base: Path, seed: bytes):
    """Yield (family, global index, signed tick, physical rows). Base is unused."""
    if not isinstance(seed, bytes) or len(seed) != 32:
        raise ValueError('A 32-byte seed is required')
    for i in range(256):
        rng = _Draw(seed,i)
        if i < 192:
            family = 'paired_midpoints' if i < 96 else 'rotating_pairs'
            slot = i % 96
            if slot < 93:
                k = 110 + slot % 31
                width = (1, 3+rng(14), 18+rng(30))[slot//31]
                a = (1 << (width-1)) | rng(1 << width) | 1
            else:
                k = 149
                a = (1,3,9)[slot-93]
            tick = a << (149-k)
            rows = _formal(i,a,k,rng)
        elif i < 224:
            family = 'exact_rotation'
            tick = (0,1,1 << 149,1+rng(1 << 149))[i%4]
            rows = _formal(i,1,149,rng)
        else:
            family = 'odd_reflection'
            tick = (0,1,1 << 149,1+rng(1 << 149))[i%4]
            rows = _broad(i,rng)
        if rng(2):
            tick = -tick
            for row in rows:
                row[1] = 6-row[1]
        merged = {}
        for e,j,w,n in rows:
            key = (e,j,tuple(w))
            merged[key] = merged.get(key,0) + n
        rows = [[e,j,list(w),n] for (e,j,w),n in merged.items()]
        assert 1 <= sum(row[3] for row in rows) <= 65536
        yield family,i,tick,rows


def validate():
    """Zero-seed dry run only. No transcendental evaluation or solver calls."""
    from collections import Counter
    from json import dumps

    requests = set()
    banks = set()
    counts = []
    compressed = []
    families = Counter()
    ordered = sha256()

    def digest(item):
        return sha256(dumps(item,separators=(',',':')).encode('ascii')).digest()

    for name,i,tick,rows in cases(Path('.'),bytes(32)):
        assert type(i) is int and i == len(requests)
        assert type(tick) is int and abs(tick) <= (1 << 149)
        assert {r[1] for r in rows} == set(range(7))
        assert len(rows) == len({(e,j,tuple(w)) for e,j,w,n in rows})
        for e,j,words,n in rows:
            assert all(type(x) is int for x in (e,j,n))
            assert -144 <= e <= 0 and 0 <= j <= 6 and n > 0
            assert type(words) is list and len(words) == 64
            assert all(type(w) is int and 0 <= w < 65536 and
                       (w & 32767) <= 0x3f80 for w in words)
        counts.append(sum(r[3] for r in rows))
        compressed.append(len(rows))
        assert 1 <= counts[-1] <= 65536
        request = digest([tick,sorted(rows)])
        ordered.update(request)
        requests.add(request)
        mass,columns = _unpack(rows)
        def key(reverse):
            step = -1 if reverse else 1
            lanes = sorted(min(c[::step],[-t for t in c[::step]]) for c in columns)
            return [mass[::step],lanes]
        bank = digest([abs(tick),min(key(False),key(True))])
        banks.add(bank)
        families[name] += 1
        assert len(banks) == len(requests) == i+1
    assert len(banks) == 256
    return dict(families=dict(families), requests=len(requests), banks=len(banks),
                tokens=[min(counts),max(counts)], rows=sum(compressed),
                max_rows=max(compressed), ordered_sha256=ordered.hexdigest())


if __name__ == '__main__':
    print(validate())
