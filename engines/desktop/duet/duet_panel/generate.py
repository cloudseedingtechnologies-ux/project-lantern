"""Seeded physical Duet panel. Standard Python only. No reader state."""
from hashlib import shake_256
from struct import Struct

ROW = Struct('<5h')
DOMAIN = [q for q in range(-16, 17) if q]


class Draw:
    def __init__(self, seed, tag):
        self.h = shake_256(b'duet/1\0' + seed + tag.encode('ascii'))
        self.data = self.h.digest(512)
        self.pos = 0

    def __call__(self, n):
        while True:
            if self.pos == len(self.data):
                self.data = self.h.digest(2 * self.pos)
            self.pos += 4
            x = int.from_bytes(self.data[self.pos-4:self.pos], 'little')
            if x >= (1 << 32) % n:
                return x % n

    def shuffled(self, seq):
        items = list(seq)
        for i in range(len(items)-1, 0, -1):
            j = self(i+1)
            items[i], items[j] = items[j], items[i]
        return items

    def sign(self):
        return 2 * self(2) - 1

    def axes(self, linked=False):
        p = self.shuffled(range(4))
        s = [self.sign() for _ in p]
        if linked:
            s[1] = s[0]
        return lambda v: tuple(s[i] * v[i] for i in p)


def counts(r, n, total):
    a = [1] * n
    for _ in range(total - n):
        a[r(n)] += 1
    return a


def split(k, h, v, axes):
    """Place exactly v on h rows. Integer quotients also handle negative totals."""
    parts = [divmod(x, h) for x in v]
    for j in range(h):
        yield (k, *axes([x + (j < t) for x, t in parts]))


def minimum(v):
    return max(1, (max(map(abs, v)) + 127) // 128)


def product(steps):
    p = [1]
    for j in steps:
        p = [a-b for a, b in zip([0]*j+p, p+[0]*j, strict=True)]
    return p


def nulls(r, i):
    # Keep the multiset of each scalar field but cycle one opposite among keys.
    n = (3, 23, 115, 257)[i]
    keys = sorted(r.shuffled(range(-128, 129))[:n])
    axes = r.axes()
    pool = []
    for t, (k, h) in enumerate(zip(keys, counts(r, n, 1024), strict=True)):
        for j in range(h):
            v = [r.sign()*(1+r(128)) for _ in range(4)]
            if not j:
                v[0] = k
            u = [-x for x in v]
            w = [(-keys[t-1] if not j else u[0]), *u[1:]]
            pool.append(((k, *axes(v)), (k, *axes(v))))
            pool.append(((k, *axes(u)), (k, *axes(w))))
    return zip(*r.shuffled(pool), strict=True)


def ballast(r, i):
    # At |q|=1 each active lane has approximately one least subnormal unit
    # before the mass transfer. All grouped signed numerators stay identical.
    steps = [1]*(13-i) + [2]*i if i < 3 else [1]*3 + [2]*11
    scale = 4 >> i if i < 3 else 1
    p = [scale*x for x in product(steps)]
    n = len(p) + i
    center, direction, far = r(31)-15, r.sign(), 100+r(13)
    key = lambda t: center + direction*t
    axes = r.axes()
    groups = {key(j-n//2): [p[j-a] if a <= i and 0 <= j-a < len(p) else 0
                             for a in range(4)] for j in range(n)}
    groups[key(far)] = [0]*4
    base = {k: minimum(v) for k, v in groups.items()}
    base[center] += 2048 - 1600 - sum(base.values())
    if base[center] < minimum(groups[center]):
        raise ValueError('insufficient central capacity')
    for moved in (center, key(far)):
        rows = []
        for k, v in groups.items():
            rows.extend(split(k, base[k] + 1600*(k == moved), v, axes))
        yield r.shuffled(rows)


def mirrors(r, i):
    # Preserve all signed sums, break reflection symmetry in counts only.
    n = (10, 36, 98, 200)[i]
    radii = [128] + r.shuffled(range(1, 128))[:n//2-1]
    mass = [512] + [4*u for u in counts(r, n//2-1, 128)]
    m = 257 + 4*r(30) + 2*(i % 2)
    axes, orientation = r.axes(), r.sign()
    bins = []
    for t, h in zip(radii, mass, strict=True):
        a, b = 4+r(37), 4+r(31)
        for s in (-1, 1):
            v = (m*h//4, s*a*h, b*h, (s*a+b)*h)
            bins.append((s*t, h, v))
    for skew in (0, orientation):
        rows = []
        for k, h, v in bins:
            rows.extend(split(k, h + skew*k*(abs(k) == 128), v, axes))
        yield r.shuffled(rows)


def shadow(r, i):
    n = (61, 91, 163, 256)[i]
    multiplicities = ((8,6,4,2), (7,7,7,2), (7,7,5,4), (7,7,6,4,3,3))[i]
    p = product([j for j, h in enumerate(multiplicities, 1) for _ in range(h)]
                + [1+r(3)])
    def c(j):
        return p[j] if 0 <= j < len(p) else 0
    d, g = 1+r(5), 6+r(6)
    origin = r(258-len(p)-g)-128
    groups = {origin+j: [c(j), -c(j-d), c(j)-c(j-g)] for j in range(len(p)+g)}
    unused = r.shuffled(k for k in range(-128, 129) if k not in groups)
    for k in unused[:n-len(groups)]:
        groups[k] = [0]*3
    mass = [minimum(v) for v in groups.values()]
    if sum(mass) > 2048:
        raise ValueError('polynomial capacity')
    for _ in range(2048-sum(mass)):
        mass[r(n)] += 1
    axes = r.axes(linked=True)
    for tag in (0, 1+r(120)):
        rows = []
        for (k, v), h in zip(groups.items(), mass, strict=True):
            rows.extend(split(k, h, [*v, h*tag], axes))
        yield r.shuffled(rows)


def fragments(r, i):
    n = (5, 9, 21, 39, 77, 121, 179, 251)[i]
    axes = r.axes()
    a, b = 4+r(16), 4+r(16)
    cutoff = max(2, n-2-n//(i+2))
    keys = sorted(r.shuffled(range(-128, 129))[:n])
    rows = []
    for j, (k, h) in enumerate(zip(keys, counts(r, n, 2048), strict=True)):
        t = b if j % 2 == 0 else -b
        v = [a, t, a+t, a-t]
        if j >= cutoff:
            v[2 + j%2] += 1
        s = r.sign()
        rows.extend(split(k, h, [x*s for x in v], axes))
    return [r.shuffled(rows)]


def dilation(r, i):
    n = (2, 11, 38, 103)[i]
    keys = [-60, 60] + r.shuffled(range(-59, 60))[:n-2]
    axes = r.axes()
    rows = []
    for k, h in zip(keys, counts(r, n, 2048), strict=True):
        for _ in range(h):
            v = (k, r(257)-128, r(257)-128, r(257)-128)
            rows.append((k, *axes(v)))
    rows = r.shuffled(rows)
    s, offset = 2*r.sign(), r(17)-8
    return rows, [(s*k+offset, *v) for k, *v in rows]


def cases(seed):
    """Yield (name, family, raw, order) for a 32-byte seed."""
    if type(seed) is not bytes or len(seed) != 32:
        raise ValueError('expected 32 bytes')
    seen = set()
    for make in (nulls, ballast, mirrors, shadow, fragments, dilation):
        for i in range(8 if make is fragments else 4):
            family = make.__name__
            for rows in make(Draw(seed, f'rows/{family}/{i}'), i):
                if len(rows) != 2048 or any(len(z)!=5 or max(map(abs, z))>128 for z in rows):
                    raise ValueError('physical rows')
                raw = b''.join(ROW.pack(*z) for z in rows)
                if raw in seen:
                    raise ValueError('duplicate stream')
                name = 'duet%02d' % len(seen)
                seen.add(raw)
                order = Draw(seed, 'queries/'+name).shuffled(DOMAIN)
                yield name, family, raw, order
    if len(seen) != 48:
        raise ValueError('stream count')
