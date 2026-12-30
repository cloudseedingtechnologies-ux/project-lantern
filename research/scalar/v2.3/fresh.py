"""Lantern v2.3 fresh challenge. No solver, referee, or label imports."""
from hashlib import sha256
from struct import unpack

DISTANCE = (1, 2, 4, 8, 8, 4, 2, 1)
ORDER = (8, 9, 11, 10, 9, 8, 10, 11)
HOT_KEY = (-128, 128, -127, 127, -1, 1, 0, 64)
FAMILIES = ('zero_same', 'zero_split', 'signal_same', 'signal_split',
            'neighbor', 'difference', 'cold', 'mass')


class Digits:
    """Rejection sampling on separately tagged little-endian digit streams."""
    def __init__(self, seed, block, tag):
        self.prefix = ('Lantern/cross-page/2.3/%02d/%s/' % (block, tag) + seed).encode('utf8')
        self.next = 0
        self.rest = []

    def take(self, n):
        if not 1 <= n <= 65536:
            raise ValueError('bad modulus')
        while True:
            if not self.rest:
                buf = sha256(self.prefix + self.next.to_bytes(8, 'big')).digest()
                self.next += 1
                self.rest = list(unpack('<16H', buf))
            u = self.rest.pop()
            if u < 65536 - 65536 % n:
                return u % n

    def shuffle(self, rows):
        for i in range(len(rows)-1, 0, -1):
            j = self.take(i+1)
            rows[i], rows[j] = rows[j], rows[i]

    def vector(self):
        # Nonzero in all four axes, one tick of headroom on each side.
        return tuple((1+self.take(127)) * (1-2*self.take(2)) for _ in range(4))


def queries(j):
    sign = 1 if j < 4 else -1
    return tuple(sign*q for q in (1, -3, 11, -16))


def layout(plus, minus, distance):
    # Each 128-token page holds 64 first members and 64 second members.
    rows = []
    for p in range(16):
        a = p*64
        b = (p ^ distance)*64
        rows.extend(plus[a:a+64])
        rows.extend(minus[b:b+64])
    return rows


def mirrored(rng, j, signal):
    # Pair 0 has key zero. A complete key alphabet remains beyond pair 0.
    keys = list(range(-128, 129)) + [-128]*j
    keys += [rng.take(256)-127 for _ in range(1023-len(keys))]
    rng.shuffle(keys)
    a, b = [], []
    for i, k in enumerate([0]+keys):
        v = rng.vector()
        u = [-t for t in v]
        if signal and not i:
            u[j%4] += 1 if j < 4 else -1
        a.append((k, *v))
        b.append((k, *u))
    return layout(a,b,0), layout(a,b,DISTANCE[j])


def difference(rng, j):
    # Popcount multiplicities realize an exact high-order finite difference.
    r = ORDER[j]
    start = -128 if j < 4 else 128-r
    v = rng.vector()
    rows = []
    for i in range(2048):
        b = (i % (1 << r)).bit_count()
        s = (-1)**(r-b)
        rows.append((start+b, *(s*t for t in v)))
    rng.shuffle(rows)
    return rows


def cold(rng, j):
    # At |q|=16 the residual sits at the low-weight end of an 8-logit span.
    hot = -128 if j < 4 else 128
    a, b = [], []
    for i in range(1024):
        k = hot if i else -hot
        v = rng.vector()
        u = [-t for t in v]
        if not i:
            u[j%4] += 1 if j < 4 else -1
        a.append((k, *v))
        b.append((k, *u))
    return layout(a,b,DISTANCE[j])


def mass(rng, j):
    k = HOT_KEY[j]
    rows = []
    for i in range(1024):
        u,v = rng.vector()[:2]
        rows.append((k, 128, -128, u, v))
        rows.append((k, 128, -128, -u+int(i==0), -v))
    rng.shuffle(rows)
    return rows


def streams(seed):
    """Yield (name, family, degree, ordered rows, query ticks) in block order."""
    if not isinstance(seed, str):
        raise TypeError('seed must be text')
    for j in range(8):
        def digits(tag):
            return Digits(seed,j,tag)
        z, zs = mirrored(digits('zero'),j,False)
        s, ss = mirrored(digits('signal'),j,True)
        near = list(zs)
        near[0] = (1,*near[0][1:])
        groups = (z,zs,s,ss,near,difference(digits('difference'),j),
                  cold(digits('cold'),j),mass(digits('mass'),j))
        for name, rows in zip(FAMILIES,groups,strict=True):
            yield f'{name}_{j:02}',name,6+j%2,rows,queries(j)
