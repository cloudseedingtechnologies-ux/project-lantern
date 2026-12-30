"""Held-out synthetic construction. CPU stdlib. No reader, oracle or label inputs."""
from hashlib import sha256
from math import comb
from struct import unpack

PAIRED = (20, 23, 24, 25, 30, 31, 32, 34)
OTHER = (21, 22, 26, 27, 28, 29, 33, 35)
SHIFT = (1, 2, 3, 7, 8, 9, 13, 15)
ORDER = (8, 9, 10, 11, 12, 13, 13, 12)
FAMILIES = ('near_same', 'near_split', 'unequal', 'curvature',
            'alternating', 'opposed', 'edge_tick', 'high_order')


class Draw:
    def __init__(self, seed, block, tag):
        self.key = f'EE24/new/{block}/{tag}/'.encode() + seed.encode()
        self.count = 0
        self.left = []

    def pick(self, n):
        if not 1 <= n <= 65536:
            raise ValueError('modulus')
        while True:
            if not self.left:
                h = sha256(self.key + self.count.to_bytes(8, 'big')).digest()
                self.count += 1
                self.left = list(unpack('>16H', h))
            x = self.left.pop()
            if x < 65536 - 65536 % n:
                return x % n

    def shuffle(self, a):
        for i in range(len(a)-1, 0, -1):
            j = self.pick(i+1)
            a[i], a[j] = a[j], a[i]

    def v(self, bound):
        return (1+self.pick(bound),) + tuple((1+self.pick(bound))*(1-2*self.pick(2))
                                             for _ in range(3))


def expand(rng, keys, n):
    a = list(keys)
    a.extend(keys[rng.pick(len(keys))] for _ in range(n-len(keys)))
    rng.shuffle(a)
    return a


def record(k, v, sign=1):
    return (k, *(sign*t for t in v))


def spread(K):
    # Disjoint adjacent-key pairs, sharing exactly one endpoint when K is odd.
    base = [-128 + (255*j)//(K//2-1) for j in range(K//2)]
    return base + ([-127] if K % 2 else [])


def place(a, b, shift):
    rows = []
    for p in range(16):
        s = (p-shift) % 16
        rows.extend(a[64*p:64*(p+1)])
        rows.extend(b[64*s:64*(s+1)])
    return rows


def paired(rng, j):
    a, b = [], []
    for k in expand(rng, spread(PAIRED[j]), 1024):
        v = rng.v(128)
        a.append(record(k, v))
        b.append(record(k+1, v, -1))
    return place(a,b,0), place(a,b,SHIFT[j])


def unequal(rng, j):
    a, b = [], []
    for k in expand(rng, spread(OTHER[j]), 512):
        v = rng.v(42)
        if j%2:
            a.extend([record(k,v)]*3)
            b.append(record(k+1,v,-3))
        else:
            a.append(record(k,v,3))
            b.extend([record(k+1,v,-1)]*3)
    rng.shuffle(a)
    rng.shuffle(b)
    return a+b


def curvature(rng, j):
    n = OTHER[j]
    start = -128 if j%2 == 0 else 129-n
    rows = []
    for k in expand(rng, range(start,start+n-2), 512):
        v = rng.v(128)
        rows.extend((record(k,v), record(k+1,v,-1), record(k+1,v,-1), record(k+2,v)))
    rng.shuffle(rows)
    return rows


def alternating(rng, j):
    a, b = [], []
    for k in expand(rng, range(-128,128), 1024):
        v = rng.v(128)
        s = 1 - 2*((k+j) % 2)
        a.append(record(k,v,s))
        b.append(record(k+1,v,-s))
    return place(a,b,SHIFT[j])


def opposed(rng, j):
    a, b = [], []
    for k in expand(rng, range(-128,128), 512):
        v = rng.v(128)
        a.extend((record(k,v), record(k+1,v,-1)))
        b.extend((record(k,v,-1), record(k+1,v)))
    rows = a+b
    moved = list(rows)
    # The first coordinate is positive. Move one tick of value across one key.
    i = 2*rng.pick(512)
    k,x,y,z,t = moved[i]
    moved[i] = k,x-1,y,z,t
    k,x,y,z,t = moved[i+1]
    moved[i+1] = k,x+1,y,z,t
    return rows, moved


def high(rng, j):
    p = ORDER[j]
    a = -128 if j%2 == 0 else 128-p
    v = (25, *rng.v(25)[1:])
    rows = []
    for b in range(p+1):
        rem = [(-1)**(p-b)*comb(p,b)*x for x in v]
        while any(rem):
            col = tuple(max(-128,min(128,t)) for t in rem)
            rows.append((a+b,*col))
            rem = [x-y for x,y in zip(rem,col)]
    if len(rows)>2048-257:
        raise ValueError('too many nonzero rows')
    rows.extend((k,0,0,0,0) for k in expand(rng,range(-128,129),2048-len(rows)))
    rng.shuffle(rows)
    return rows


def streams(seed):
    if not isinstance(seed,str):
        raise TypeError('seed must be text')
    for j in range(8):
        def draw(tag):
            return Draw(seed,j,tag)
        near, moved = paired(draw('paired'),j)
        zero, tick = opposed(draw('opposed'),j)
        panel = (near,moved,unequal(draw('unequal'),j),curvature(draw('curvature'),j),
                 alternating(draw('alternating'),j),zero,tick,high(draw('high'),j))
        q = tuple((1 if j<4 else -1)*x for x in (1,-2,7,-16))
        for family,rows in zip(FAMILIES,panel,strict=True):
            yield f'{family}_{j:02}', family, 6+j%2, rows, q
