"""Breakwater 1.0. Deterministic synthetic wires. Public API is cases(seed)."""
from functools import lru_cache
from hashlib import shake_256
from itertools import accumulate


def check(condition, message):
    if not condition:
        raise ValueError(message)


class Draw:
    def __init__(self, seed, number):
        self.domain = b'Breakwater1' + seed + bytes([number])
        self.data = b''
        self.block = 0

    def pick(self, n):
        check(0 < n < 2**32, 'draw size')
        if not self.data:
            src = self.domain + self.block.to_bytes(4, 'little')
            self.data = shake_256(src).digest(1024)
            self.block += 1
        v = int.from_bytes(self.data[:4], 'little')
        self.data = self.data[4:]
        return (v * n) >> 32

    def mix(self, items):
        a = list(items)
        for j in range(len(a) - 1, 0, -1):
            k = self.pick(j + 1)
            a[k], a[j] = a[j], a[k]
        return a

    def sign(self):
        return 1 - 2 * self.pick(2)


# Arc 1.0 signed profiles in ascending powers. No external runtime inputs.

X = (
    2,15,63,-44,56,-13,-93,14,-53,63,-2,-19,-51,-7,-6,44,-95,19,-30,-18,
    70,-36,-92,-7,50,40,0,3,26,-14,16,37,38,-1,-21,-21,-29,-98,-43,-50,
    -20,87,48,-28,1,16,14,20,41,2,42,-1,36,11,-84,16,-19,-25,-22,23,
    -26,-20,16,-48,47,17,-60,0,76,48,24,4,16,60,97,47,-34,-47,-60,24,
    83,66,-3,31,59,4,-53,-25,38,89,14,-113,-12,-63,-91,10,-48,-6,64,3,
    63,-61,-16,-40,-23,-14,-23,-22,16,7,51,71,49,-84,-17,26,-34,20,-19,-53,
    47,11,-11,26,1,-46,-26,0,
)
H = (
    25,10,-11,51,16,2,-43,5,-49,-43,14,17,44,-18,-31,-24,24,21,-8,25,
    -21,-34,59,-20,-26,13,23,26,6,0,46,31,63,23,5,-4,3,4,14,16,
    11,-20,2,-41,-36,29,-14,22,-44,46,-48,-44,-61,-13,-2,-22,-17,39,9,-16,
    20,30,1,-10,-15,49,-19,-88,10,15,-11,-4,54,-14,-7,23,19,-36,-10,-12,
    6,15,-9,19,10,-25,-30,20,31,-1,-26,-25,-19,-30,58,13,26,-26,-30,-29,
    -28,-18,12,-26,7,-8,-10,10,-1,40,-9,-11,-51,17,5,32,38,0,9,48,
    -68,-11,-3,40,-14,-1,42,-9,
)
L = (
    -66,34,-44,-12,53,15,-47,18,24,-49,8,42,52,-11,-35,-59,56,20,29,12,
    1,-19,-18,-14,39,-7,39,96,-9,-31,-32,-49,-21,-41,77,-24,-22,28,71,11,
    50,-79,-45,-31,-8,-1,-17,47,33,-31,-28,32,-17,-50,-49,-29,31,-19,53,-24,
    -77,-11,42,51,-34,-74,-7,13,63,-39,-2,33,11,-47,-28,-17,24,55,47,16,
    -39,-6,30,-7,41,-4,25,-99,-47,-40,2,0,11,56,19,-28,30,-36,2,-26,
    65,9,-12,-28,-25,-21,49,-15,-6,6,-12,-13,40,44,-31,6,-39,-7,38,7,
    28,-36,53,-48,14,45,30,9,
)
B = (
    -4,-5,-3,2,6,-7,-6,4,1,-3,7,6,-2,-3,5,-9,-3,1,5,9,
    3,-6,4,-1,0,7,0,-3,-3,0,5,-3,1,7,5,2,-3,0,-4,-1,
    2,0,4,-9,-3,-2,-1,-2,0,10,-1,-4,2,4,-2,-9,-3,4,-3,-2,
    -4,-9,7,-4,0,2,-2,-2,6,1,-1,11,-2,4,4,-2,4,7,-5,-4,
    -2,-4,3,2,-4,0,-1,-1,-1,0,0,0,1,0,-1,0,0,0,0,0,
    0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,
    0,0,0,0,0,0,0,0,
)
R = (
    1,12,-3,4,4,-2,1,-8,11,-8,12,2,-2,2,6,-12,-8,3,8,-6,
    8,1,4,-10,0,-6,2,3,-3,-6,2,12,-3,-1,-7,0,-3,-12,-9,-5,
    -2,-1,-9,0,-3,1,-13,1,17,-1,-9,10,6,0,4,13,-12,-2,2,-6,
    3,1,11,1,9,2,-8,-5,-3,-1,4,6,-10,-6,8,15,0,2,0,-5,
    -1,2,-5,-2,3,-6,-2,-6,2,0,5,1,2,0,3,0,0,0,0,0,
    0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
    0,0,0,0,0,0,0,0,
)
W = (
    49,-15,-11,-23,28,24,6,27,-20,-36,22,-24,22,-17,-20,-10,28,30,52,48,
    65,-33,16,-13,-28,-14,-63,-30,41,-46,-58,-2,-1,-38,-25,21,39,8,2,-47,
    -41,-45,-32,19,2,-1,-15,6,-37,21,18,56,-53,-22,35,33,-10,15,30,70,
    7,18,-9,52,-36,-60,-3,23,-13,12,-23,1,-16,0,21,-65,-43,35,44,24,
    -1,-19,-11,-1,5,6,28,-31,7,-18,44,23,44,20,-7,16,12,-2,13,-13,
    12,-51,6,-55,-7,22,-33,19,-12,25,-41,-9,0,-15,31,4,-32,32,-9,24,
    -8,-16,-21,16,6,9,4,10,
)
HALF = (
    -31,35,24,-67,-2,-70,86,-70,-32,76,16,-41,0,5,73,-64,-71,-16,6,69,
    -26,97,-21,113,-35,-42,-49,31,-75,99,47,-51,67,-100,22,47,2,24,-27,79,
    -28,-21,-11,-48,-39,-64,-4,-18,8,80,10,17,15,-5,-10,4,-7,39,32,28,
    -16,57,55,-112,-37,8,-50,-26,-64,-23,-50,79,-68,28,6,11,5,-80,4,-14,
    46,-32,8,50,37,-38,35,100,-53,-59,-35,-42,-58,33,75,45,27,-66,-9,87,
    11,62,-54,51,55,-20,23,41,-59,71,-86,96,-8,-62,15,-68,39,-2,-20,-37,
    -82,30,52,-80,-3,-8,76,-7,
)
UP = (
    -104,21,-10,51,50,7,-48,51,-42,-110,55,-29,17,18,8,-134,5,9,-26,26,
    -66,-25,68,-85,-12,-7,65,7,93,-25,-60,-16,-9,74,-27,-31,10,19,48,13,
    100,-29,-6,-7,32,36,-40,-24,44,22,17,11,-21,38,19,57,16,-58,-42,-82,
    58,38,31,-9,74,-14,14,30,-54,-42,0,-72,-28,-64,23,36,15,39,0,-42,
    -37,117,-28,46,-66,12,37,-24,42,-8,-20,28,87,-1,-48,-9,-7,11,51,-13,
    -14,-22,-36,-100,-44,-53,47,-32,31,28,17,-29,0,-3,-39,77,-17,68,-54,-21,
    5,9,18,-10,-56,32,23,30,
)
DOWN = (
    81,-25,6,47,-32,-16,-37,-78,12,31,-84,27,-20,-60,13,29,27,17,-111,59,
    -39,-81,-63,-69,-28,-17,-71,8,7,41,-8,32,-31,32,-9,26,-106,-43,41,-88,
    23,50,9,-50,-110,17,65,-54,53,-11,-48,7,99,-42,49,36,33,-49,32,8,
    -86,-35,112,-23,-27,99,-90,9,14,12,5,61,-1,-4,3,97,30,68,-37,-16,
    74,9,13,65,93,-4,-102,22,2,9,-45,-119,55,-45,10,17,-2,83,35,-8,
    -32,-19,48,13,-73,49,6,-37,10,14,-75,-16,17,41,-9,7,-78,81,-17,-28,
    55,15,37,-27,75,-21,-21,34,
)
SUB = (
    115,-65,33,-54,34,-45,-30,-66,43,101,-96,82,-37,-37,12,12,16,-10,-12,-18,
    36,-38,0,4,49,80,-104,-28,-77,-70,45,48,-15,-54,-8,12,-64,-75,-46,-51,
    39,78,40,59,43,-38,31,52,-113,-58,-19,42,63,-77,51,29,-8,100,37,160,
    -59,-18,21,-25,-97,-11,5,11,90,32,-18,83,56,-4,-60,-43,-38,39,-6,12,
    98,-150,-21,44,33,6,-9,-98,-81,10,52,-73,-79,1,-19,-62,-24,29,-13,-11,
    -22,59,56,117,40,58,-66,7,-22,-58,-20,97,-25,-15,20,-48,1,-36,7,-7,
    108,-13,-64,42,69,-37,-7,11,
)
LOW = (
    -23,18,-11,39,15,82,16,27,-4,-42,57,-46,86,-53,43,-14,-29,-24,-19,29,
    16,46,-76,-163,33,-35,91,-19,65,-49,-61,18,74,50,-50,20,47,101,10,6,
    62,11,-19,-42,-94,-162,-64,40,109,-63,-73,19,-40,68,-84,-101,33,-41,78,-18,
    -85,32,13,-30,20,136,-48,-23,-4,-118,-17,27,66,-19,70,-14,155,-28,-94,0,
    14,111,-12,6,34,-24,102,29,24,17,20,-11,-53,24,-75,31,40,41,12,-20,
    -61,-31,-9,-111,-28,-67,3,-26,-4,-1,-36,48,-65,89,41,59,-8,18,-45,53,
    -88,34,43,-12,-12,27,-31,-9,
)
HIGH = (
    37,35,-42,18,-27,88,-16,8,7,8,98,-23,33,-71,13,-38,22,60,-16,-58,
    27,-117,36,18,69,-63,38,54,40,-35,-91,16,0,44,-102,9,-56,-27,-28,-110,
    -11,0,31,69,-129,-33,39,-6,-23,-4,4,-48,54,92,-52,-95,27,7,0,8,
    -56,-8,1,-64,-26,0,-7,-52,55,8,5,-77,-11,57,86,-6,30,-30,24,25,
    -98,-28,-45,-18,-66,-6,-3,18,-54,6,51,-37,-58,58,-34,18,28,28,-45,78,
    49,-81,12,79,26,10,5,77,101,-5,-14,8,35,85,1,7,-9,-63,43,76,
    -39,-11,-16,12,43,-10,23,-18,
)


def product(a, b):
    out = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def bits(p):
    return sum((x & 1) << i for i, x in enumerate(p))


def divide(p, q):
    # Binary polynomial quotient and remainder.
    z = 0
    while p.bit_length() >= q.bit_length():
        j = p.bit_length() - q.bit_length()
        z ^= 1 << j
        p ^= q << j
    return z, p


def times(p, q):
    z = 0
    while q:
        if q & 1:
            z ^= p
        p <<= 1
        q >>= 1
    return z


def inverse(p, q):
    u, v = 1, 0
    while q:
        a, r = divide(p, q)
        p, q = q, r
        u, v = v, u ^ times(v, a)
    check(p == 1, 'coprime profiles')
    return u


def balanced(v, r):
    out = []
    total = 0
    for x in v:
        if 2*x > r or (2*x == r and total > 0):
            x -= r
        out.append(x)
        total += x
    return out


@lru_cache(None)
def lift(profile, r):
    # P(1+T^128) + U H + V L must be divisible coefficientwise by r.
    p, q = bits(H), bits(L)
    inv = inverse(p, q)
    src = profile * 2
    rem = src
    U, V = [0] * 127, [0] * 129
    for j in range(r.bit_length() - 1):
        z = bits(rem)
        u = divide(times(inv, z), q)[1]
        v, rest = divide(z ^ times(u, p), q)
        check(not rest and v.bit_length() <= 129, 'binary lift')
        a = [(u >> i) & 1 for i in range(127)]
        b = [(v >> i) & 1 for i in range(129)]
        U = [x + (y << j) for x, y in zip(U, a)]
        V = [x + (y << j) for x, y in zip(V, b)]
        rem = [x+y+z for x, y, z in zip(rem, product(H, a)+[0, 0], product(L, b), strict=True)]
        check(not bits(rem), 'division by two')
        rem = [x//2 for x in rem]
    a = product(H, balanced(U, r)) + [0, 0]
    b = product(L, balanced(V, r))
    t = [x+y+z for x, y, z in zip(src, a, b, strict=True)]
    check(all(x % r == 0 for x in t), 'signed lift')
    return tuple(x//r for x in t)


def tune(profile, r, hs=(), ls=(), xs=()):
    # A signed j adds or subtracts one witness translated by |j|-1.
    a = list(lift(profile, r))
    for p, steps in ((H, hs), (L, ls), (X, xs)):
        for j in steps:
            for i, x in enumerate(p, abs(j)-1):
                a[i] += x if j > 0 else -x
    check(max(map(abs, a)) <= 2048//r, 'strip capacity')
    return a


def two(j, t):
    narrow = j not in (2, 3)
    first = [tune(HALF, 4, h, (-127,)) for h in ((), (-114, -116))]
    if j < 6:
        y = tune(UP, 4, (-101,) if narrow else ())
        z = tune(DOWN, 4, (-1, 14) if narrow else (), (73,))
        w = [list(W) + list(L), [-v for v in W] + [0]*128]
        return 'channel', [(first[c], y, z, w[c]) for c in range(2)]
    # Four different rounding boundaries, one on either side of the normal transition.
    h, k, l = 84+t.pick(8), 89+t.pick(7), 1+t.pick(4)
    return 'narrows', [
        (first[c], tune(SUB, 4, (-h,) if c else (), (-18,)),
         tune(LOW, 4, (-k,) if c else ()), tune(HIGH, 4, (-l, l+57) if c else ()))
        for c in range(2)]


def four(j, t):
    # Fixed local peak adjustments preserve each intended contact.
    a = tune(HALF, 8, (), (64,85,-71,39,-38,-110))
    b = tune(HALF, 8, (1,2), (64,55,85,-71,-38,17,-51,113,-104))
    c = tune(HALF, 8, (15,27), (39,-104,55,-110,30,-71), (-26,))
    if j < 14:
        y = tune(UP, 8, (), (68,-22,-79,-122,-58,98,-61,-76,121,99), (105,91))
        z = tune(DOWN, 8, (-1,-2), (-86,101,-29))
        p = ((a,b,b,a), (a,c,c,a), (a,b,c,a), (a,c,b,a))[j-10]
        d = (1,-2,-2,2)
        return 'shoal', [(x, y, z, [d[k]*v for v in W] + list(L)) for k, x in enumerate(p)]
    sub = (tune(SUB, 8, (), (-46,-112,31,39,-111,-24,70,-82)),
           tune(SUB, 8, (-110,-120), (-46,105,27,-82,31,-112,-111,70)))
    low = (tune(LOW, 8, (), (-76,31,-34,35)), tune(LOW, 8, (-1,), (31,-76,-34,35)))
    high = (tune(HIGH, 8, (), (-80,128,-113,-119,-12,5,-124,9,91,74,85,-34,-94)),
            tune(HIGH, 8, (1,), (-80,-34,121,-12,-47,-88,-123), (94,)))
    # Orient each lane independently. The weak high-side residual needs two end strips.
    pair = [(a, (b,c)[t.pick(2)]), sub, low, high]
    seq = [(0,1,0,1) if l != 3 and (j+l)%2 else (0,0,1,1) for l in range(4)]
    for l in range(4):
        if t.pick(2):
            seq[l] = seq[l][::-1]
    return 'shelf', [tuple(pair[l][seq[l][k]] for l in range(4)) for k in range(4)]


def split(t, n, amount):
    check(abs(amount) <= 128*n, 'tick capacity')
    v, r = divmod(amount, n)
    a = [v + int(i < r) for i in range(n)]
    for i in range(0, n-1, 2):
        x, y = a[i], a[i+1]
        lo, hi = max(-128-x, y-128), min(128-x, y+128)
        d = lo + t.pick(hi-lo+1)
        a[i], a[i+1] = x+d, y-d
    return t.mix(a)


def add(rows, t, sites, n, totals):
    columns = [split(t, n, z) for z in totals]
    rows.extend(sites[i % len(sites)] + v for i, v in enumerate(zip(*columns, strict=True)))


SLOPES = (-15,-12,-8,-5,-4,-3,-2,-1,0,1,2,3,4,5,9,15)
WIDE = (-15,-13,-11,-9,-7,-6,-4,-2,0,1,3,5,7,9,12,15)


def strips(j, t):
    diag = j in (4,5,6,7)
    if j < 10:
        family, profiles = two(j, t)
        dx = (-1 if diag else 1)*(j % 2)
        offsets = [(0,0), (dx, 163 if j in (2,3) else 1)]
        ks = range(-7,9) if diag else SLOPES
    else:
        family, profiles = four(j, t)
        d = (79,72,63,57)[(j-10)%4] + t.pick(6)
        offsets = [(t.pick(2), c*d + (t.pick(7) if j%2 else 0)) for c in range(4)]
        ks = WIDE
    qs = [(1-k if diag else 1,k) for k in ks]
    rows = []
    for (x,y), lanes in zip(offsets, profiles, strict=True):
        for i, v in enumerate(zip(*lanes, strict=True)):
            xy = (x+i, y+(i if diag else 0))
            add(rows, t, [xy], 8//len(offsets), v)
    dx = -128 + (0 if j < 10 else t.pick(257-max(r[0] for r in rows)))
    if diag:
        dx = -127
    dy = -128 + t.pick(257-max(r[1] for r in rows))
    rows = [(x+dx,y+dy,*v) for x,y,*v in rows]
    return family, rows, qs, None


GRID = tuple((a,b) for a in range(-16,17) for b in range(-16,17) if 1 <= abs(a)+abs(b) <= 16)
DEEP = (
    (L,X,R, 2,8,265, 1, 0,H, (9,7),1024),
    (X,L,R,18,8,265,-1,96,W, (7,5),1023),
    (L,L,B,25,4,261,-1,96,W, (11,5),795),
)


def soundings(j, t):
    left, right, q, step, r, m, sg, start, tilt, axis, target = DEEP[(j-18)//2]
    src = [sg*(x+y) for x,y in zip(left+(0,)*step, (0,)*step+right, strict=True)]
    p = product(src, list(accumulate(q))[:-1])
    inc = [0]*start + product(tilt, (1,-1))
    inc += [0]*(len(p)-len(inc))
    c = [x+y for x,y in zip(H,W)] + [0]*(len(p)-128)
    d = [0]*(len(p)-128) + [x+y for x,y in zip(H,L)]
    counts = []
    for v, z in zip(p, inc, strict=True):
        n = 1 + (-v*pow(m,-1,r)-1) % r
        while max(abs((m*n+v)//r), abs(((m-r)*n+v)//r) + abs(z)) > 128*n:
            n += r
        counts.append(n)
    used = sum(counts)
    check(used == (2000,1976,1444)[(j-18)//2], 'base counts')
    for _ in range((2048-used)//r):
        counts[t.pick(len(p))] += r
    a,b = axis
    base = -len(p)//2 + t.pick(33)-16
    pools = []
    for i,n in enumerate(counts):
        s = base+i
        choices = [(x,(s-a*x)//b) for x in range(-128,129)
                   if (s-a*x)%b == 0 and abs(s-a*x) <= 128*b]
        check(choices, 'site availability')
        pools.append(t.mix(choices)[:n])
    extra = t.mix(i for i, pool in enumerate(pools) for _ in range(len(pool)-1))
    check(len(extra) >= target-len(p), 'site count')
    sizes = [1]*len(p)
    for i in extra[:target-len(p)]:
        sizes[i] += 1
    rows = []
    for i,n in enumerate(counts):
        check((m*n+p[i]) % r == 0, 'residue')
        u = (m*n+p[i])//r
        v = u-n + (1-2*(j%2))*inc[i]
        add(rows, t, pools[i][:sizes[i]], n, (u,v,c[i],d[i]))
    fixed = [axis,(-a,-b),(a-1,b+1),(a+1,b-1), (a,-b), (-a,b)]
    qs = fixed + t.mix(q for q in GRID if q not in fixed)[:16-len(fixed)]
    return 'soundings', rows, qs, (axis,m,r)


def pack(rows):
    raw = b''.join(sum((x+128) << (9*i) for i,x in enumerate(row)).to_bytes(7,'little')
                   for row in rows)
    return raw.ljust(20480,b'\0')


def _draw(seed):
    check(type(seed) is bytes and len(seed) == 32, 'expected 32 bytes')
    seen = set()
    for i,j in enumerate(Draw(seed,255).mix(range(24))):
        t = Draw(seed, j if 10 <= j < 18 else j-j%2)
        name, rows, qs, special = strips(j,t) if j < 18 else soundings(j,t)
        sx, sy, swap = t.sign(), t.sign(), t.pick(2)
        def point(x,y):
            return (sy*y,sx*x) if swap else (sx*x,sy*y)
        order = t.mix(range(4))
        signs = [t.sign() for _ in order]
        qs = t.mix(point(*q) for q in qs)
        rows = t.mix(point(x,y) + tuple(signs[l]*v[l] for l in order) for x,y,*v in rows)
        check(len(rows)==2048 and all(len(v)==6 and max(map(abs,v))<=128 for v in rows), 'wire')
        check(len(qs)==len(set(qs))==16 and all(q in GRID for q in qs), 'queries')
        check(len({v[:2] for v in rows}) in (512,795,1023,1024), 'sites')
        wire = pack(rows)
        check(wire not in seen, 'duplicate wire')
        seen.add(wire)
        if special:
            q,m,r = special
            special = point(*q),m,r
        yield 'break%02d'%i, name, wire, qs, (j,order,signs,special)


def cases(seed):
    """Yield (identifier, family, 20480-byte wire, 16 signed query pairs)."""
    for uid,name,wire,qs,_ in _draw(seed):
        yield uid,name,wire,qs
