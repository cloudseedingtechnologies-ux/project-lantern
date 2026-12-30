"""Planar BF16 stress streams. Only the Python 3.12 standard library is needed.

Call generate(seed) once, score all 544 queries per stream, and use targets(name)
to identify the pre-designated subset. This module neither reads files nor
computes labels. All calibration is frozen in the coefficient recipes below.
"""
from collections import Counter
from functools import lru_cache
from random import Random


_STEPS = {
    'tie': (
        (7, 4, 2, 4, 10, 30), (8, 5, 2, 7, 8, 32), (-8, 5, 2, 1, 1, 3),
        (-9, 5, 3, 2, 11, 34), (-10, 6, 3, 4, 8, 25), (11, 6, 4, 14, 19, 23),
        (-12, 7, 4, 14, 18, 43), (13, 8, 4, 13, 28, 59), (-13, 8, 4, 1, 2, 13),
        (-14, 8, 5, 2, 17, 48), (15, 9, 5, 10, 10, 15), (16, 10, 5, 7, 11, 41),
        (-17, 10, 6, 2, 14, 60), (-18, 11, 6, 6, 17, 26), (19, 11, 7, 9, 13, 63),
        (-20, 12, 7, 1, 37, 45), (-21, 13, 7, 3, 8, 42), (-23, 14, 8, 1, 18, 37),
        (-24, 14, 9, 2, 18, 57), (-25, 15, 9, 4, 14, 33), (-27, 16, 10, 15, 20, 97),
        (-28, 17, 10, 1, 11, 101), (28, 17, 12, 2, 38, 62),
    ),
    'root': (
        (6, 3, 2, 1, 1, 3), (-7, 4, 2, 11, 14, 33), (8, 5, 2, 2, 13, 28),
        (-8, 5, 2, 1, 1, 3), (9, 5, 3, 11, 11, 25), (10, 6, 3, 1, 3, 41),
        (-11, 6, 4, 8, 19, 25), (12, 7, 4, 15, 24, 24), (-13, 8, 4, 9, 12, 49),
        (-14, 8, 5, 8, 16, 19), (15, 9, 5, 7, 27, 39), (16, 10, 5, 1, 9, 63),
        (17, 10, 6, 7, 19, 36), (19, 11, 7, 20, 24, 79), (-20, 12, 7, 2, 22, 73),
        (21, 13, 7, 1, 22, 72), (-22, 13, 8, 4, 4, 25), (-24, 14, 9, 17, 23, 65),
        (-25, 15, 9, 1, 17, 21), (-26, 16, 9, 2, 7, 42), (27, 16, 10, 2, 22, 22),
        (28, 17, 10, 1, 25, 25), (29, 18, 10, 1, 43, 44), (30, 18, 11, 3, 19, 33),
    ),
    'count105': (
        (7, 4, 2, 9, 16, 17), (-8, 5, 2, 13, 18, 38), (-8, 5, 2, 3, 9, 33),
        (-8, 5, 2, 1, 1, 3), (9, 5, 3, 12, 16, 33), (9, 5, 3, 1, 2, 10),
        (10, 6, 3, 3, 4, 28), (11, 6, 4, 5, 7, 36), (12, 7, 4, 8, 15, 48),
        (-13, 8, 4, 14, 14, 22), (14, 8, 5, 9, 22, 46), (15, 9, 5, 5, 17, 25),
        (16, 10, 5, 3, 7, 13), (-17, 10, 6, 1, 11, 34), (-18, 11, 6, 1, 37, 45),
        (-19, 11, 7, 1, 21, 51), (-20, 12, 7, 8, 20, 23), (21, 13, 7, 1, 11, 59),
        (22, 13, 8, 11, 16, 28), (-23, 14, 8, 12, 17, 23), (24, 14, 9, 1, 37, 69),
        (-25, 15, 9, 1, 16, 72), (-26, 16, 9, 1, 11, 37), (27, 16, 10, 1, 51, 64),
        (-28, 17, 10, 10, 18, 27), (27, 18, 10, 1, 1, 25), (-28, 18, 11, 1, 19, 28),
    ),
    'count175': (
        (7, 4, 2, 8, 16, 32), (-7, 4, 2, 1, 1, 18), (-8, 5, 2, 13, 13, 37),
        (-8, 5, 2, 1, 2, 10), (-9, 5, 3, 3, 13, 33), (9, 5, 3, 1, 1, 5),
        (-10, 6, 3, 4, 7, 36), (-11, 6, 4, 7, 14, 45), (-12, 7, 4, 5, 21, 33),
        (-13, 8, 4, 6, 19, 27), (14, 8, 5, 6, 8, 57), (15, 9, 5, 6, 10, 65),
        (16, 10, 5, 7, 28, 40), (-17, 10, 6, 1, 16, 19), (18, 11, 6, 1, 9, 73),
        (-19, 11, 7, 4, 22, 29), (20, 12, 7, 3, 17, 57), (21, 13, 7, 1, 10, 28),
        (22, 13, 8, 3, 16, 48), (23, 14, 8, 2, 42, 62), (24, 14, 9, 15, 18, 26),
        (25, 15, 9, 2, 11, 86), (26, 16, 9, 1, 17, 89), (27, 16, 10, 17, 19, 22),
        (-28, 17, 10, 15, 18, 30), (27, 17, 11, 1, 5, 6), (28, 19, 10, 2, 8, 12),
    ),
    'sieve1': (
        (7, 4, 2, 3, 8, 13), (-8, 5, 2, 10, 14, 27), (9, 5, 3, 14, 20, 43),
        (9, 5, 3, 7, 20, 40), (9, 5, 3, 1, 1, 7), (10, 6, 3, 2, 7, 26),
        (11, 6, 4, 1, 15, 44), (12, 7, 4, 13, 19, 29), (-13, 8, 4, 15, 25, 28),
        (13, 8, 4, 1, 1, 20), (14, 8, 5, 3, 27, 37), (-15, 9, 5, 3, 17, 25),
        (15, 9, 5, 1, 1, 7), (-16, 10, 5, 2, 18, 21), (-17, 9, 5, 1, 1, 8),
        (15, 9, 7, 1, 2, 5), (-17, 10, 6, 2, 4, 8),
    ),
    'sieve4': (
        (7, 4, 2, 6, 8, 26), (-7, 4, 2, 1, 1, 2), (-8, 5, 2, 6, 15, 30),
        (-9, 5, 3, 14, 20, 43), (-9, 5, 3, 14, 15, 30), (-9, 5, 3, 1, 1, 39),
        (10, 6, 3, 4, 21, 32), (-11, 6, 4, 12, 23, 47), (-12, 7, 4, 15, 23, 39),
        (13, 8, 4, 15, 24, 31), (-14, 8, 5, 16, 26, 31), (14, 8, 5, 1, 1, 13),
        (15, 9, 5, 1, 6, 58), (16, 10, 5, 3, 6, 40), (15, 9, 7, 1, 2, 13),
        (-16, 10, 7, 5, 11, 20),
    ),
    'orbit': (
        (9, 5, 3, 2, 4, 6), (-10, 6, 3, 2, 7, 29), (11, 6, 4, 1, 7, 43),
        (-12, 7, 4, 2, 8, 22), (13, 8, 4, 1, 5, 41), (-14, 8, 5, 1, 9, 38),
        (-15, 9, 5, 1, 10, 53), (-16, 10, 5, 1, 17, 28), (-17, 10, 6, 2, 4, 13),
        (16, 9, 8, 1, 1, 1), (17, 10, 8, 2, 2, 2),
    ),
    'zenith250': (
        (7, 4, 2, 8, 12, 34), (-8, 5, 2, 13, 18, 39), (-8, 5, 2, 1, 4, 33),
        (-9, 5, 3, 14, 20, 43), (-9, 5, 3, 7, 15, 37), (-10, 6, 3, 1, 10, 17),
        (11, 6, 4, 11, 14, 41), (-12, 7, 4, 12, 25, 49), (13, 8, 4, 18, 22, 38),
        (14, 8, 5, 19, 30, 63), (14, 8, 5, 2, 7, 27), (-15, 9, 5, 4, 12, 37),
        (-16, 10, 5, 1, 11, 71), (-17, 10, 6, 2, 24, 58), (-18, 11, 6, 7, 13, 37),
        (-19, 11, 7, 5, 12, 68), (-20, 12, 7, 4, 38, 39), (-21, 13, 7, 1, 11, 31),
        (22, 13, 8, 1, 16, 74), (-23, 14, 8, 1, 1, 16),
    ),
    'zenith175': (
        (7, 4, 2, 11, 13, 16), (-7, 4, 2, 1, 1, 4), (8, 5, 2, 4, 18, 24),
        (8, 5, 2, 1, 1, 4), (-9, 5, 3, 13, 19, 43), (10, 6, 3, 8, 12, 24),
        (-11, 6, 4, 16, 19, 35), (-11, 6, 4, 2, 4, 4), (-12, 7, 4, 5, 16, 39),
        (13, 8, 4, 11, 13, 50), (-14, 8, 5, 14, 17, 29), (15, 9, 5, 19, 27, 65),
        (15, 9, 5, 1, 9, 11), (16, 10, 5, 3, 6, 14), (-17, 10, 6, 1, 29, 36),
        (18, 11, 6, 3, 35, 59), (19, 11, 7, 8, 23, 80), (20, 12, 7, 8, 22, 65),
        (21, 13, 7, 13, 20, 32), (23, 13, 7, 1, 27, 28), (21, 13, 9, 1, 2, 25),
        (-24, 14, 7, 1, 9, 26),
    ),
}


def _runs(*lengths):
    return tuple(h for n in lengths for h in range(1, n+1))


def _product(pitches):
    p = (1,)
    for h in pitches:
        z = (0,)*h
        p = tuple(a-b for a, b in zip(z+p, p+z))
    return p


def _place(width, p, shift=0):
    gap = width-len(p)
    left = gap//2+shift
    if not 0 <= left <= gap:
        raise ArithmeticError("profile exceeds grid")
    return (0,)*left+p+(0,)*(gap-left)


@lru_cache(None)
def _profile(width, label):
    p = [0]*width
    for a, b, c, u, v, h in _STEPS[label]:
        m = abs(a)
        pitches = _runs(m, b, c)
        if label.startswith("zenith") and m < 15:
            # Keep a multiple of fifteen after removing one unit difference.
            pitches = pitches[:m-1]+(15,)+pitches[m:]
        term = _product(pitches+(u, v, h))
        if (width-len(term)) % 2:
            raise ArithmeticError("off center")
        sign = 1 if a > 0 else -1
        for i, w in enumerate(_place(width, term)):
            p[i] += sign*w
    return tuple(p)


def _fiber(a, b, t):
    return [(x, (t-a*x)//b) for x in range(-128, 129)
            if (t-a*x) % b == 0 and abs(t-a*x) <= 128*b]


_ZERO = (0, 0, 0, 0)


# A group contains physical keys, four nominal sums, their signed change
# and a signed multiplicity change. Only Ballast uses the last field.
def _prism(r):
    f = _profile(762, "tie")
    g = _profile(762, "root")
    p = _place(762, _product(_runs(29, 18, 11, 1)))
    q = _place(762, _product(_runs(29, 19, 12, 1)))
    for i, (x, y) in enumerate(zip(f, g)):
        n = 2+(abs(2*i-761) < 524)
        keys = tuple(r.sample(_fiber(9, 7, i-381), n))
        yield keys, (x, x, x, y), (p[i], q[i], q[-1-i], p[i]), 0


def _ballast(r):
    f = _profile(704, "count105")
    g = _profile(704, "count175")
    p = _place(704, _product(_runs(23, 12, 2)))
    for i, (x, y) in enumerate(zip(f, g)):
        dist = abs(2*i-703)
        n = 1+(dist < 370)+(dist < 240)
        key = r.choice(_fiber(-5, 11, i-352))
        yield (key,)*n, (x, x, x, y), _ZERO, p[i]


def _sieve(r):
    f = _profile(256, "sieve1")
    g = _profile(256, "sieve4")
    stencil = _product(_runs(15, 8, 5))
    start = (256-len(stencil))//2
    terms = {(start+i, 0): w for i, w in enumerate(stencil) if w}
    # Multiply by the seven linear factors Y-X^j.
    for j in range(-12, 13, 4):
        nxt = Counter()
        for (x, y), w in terms.items():
            nxt[x, y+1] += w
            nxt[x+j, y] -= w
        terms = nxt
    x0, y0 = r.choice((-128, -127)), r.randint(-128, 121)
    for j in range(8):
        for i, (x, y) in enumerate(zip(f, g)):
            w = terms[i, j]
            yield ((x0+i, y0+j),), (x, y, y, x), (-w, w, w, w), 0


def _hex(a, b):
    return sorted((abs(a), abs(b), abs(a+b))) == [1, 2, 3]


def _null_pattern():
    positions = {(3, 6): 1}
    for a in range(1, 4):
        for b in range(-3, 4):
            if not _hex(a, b):
                continue
            nxt = Counter()
            for (x, y), w in positions.items():
                nxt[x+b, y-a] += w
                nxt[x, y] -= w
            positions = nxt
    return tuple((x, y, w) for (x, y), w in sorted(positions.items()) if w)


def _orbit(r):
    f = _profile(255, "orbit")
    p = _place(255, _product(_runs(16, 11, 6, 3, 1)))
    arms = (((1, 0), (1, 1, 1, -1)), ((0, 1), (1, -1, -1, -1)),
            ((1, 1), (-1, 1, 1, 1)))
    x0, y0 = r.randint(-1, 1), r.randint(-1, 1)
    for t, (u, v) in enumerate(zip(f, p), -127):
        n = 2+(0 < abs(t) <= 14)
        for (a, b), direction in arms:
            key = x0+t*a, y0+t*b
            yield (key,)*n, (u,)*4, tuple(v*z for z in direction), 0
    yield ((x0, y0),)*2, _ZERO, _ZERO, 0
    pattern = _null_pattern()
    x, y = 89, 23
    for _ in range(6):
        for a, b in ((x, y), (y, x)):
            lanes = tuple(r.randint(-128, 128) for _ in range(4))
            for i, j, w in pattern:
                key = x0+a+i, y0+b+j
                yield (key,), tuple(w*t for t in lanes), _ZERO, 0
        x, y = x-y, x


def _lift(p):
    # Write p=(Z-1)R, place R at t=15u+v with -8<=v<=6, then difference in v.
    lifted = Counter()
    c = 0
    for t, w in enumerate(p[:-1], -len(p)//2):
        c -= w
        u, v = divmod(t+8, 15)
        lifted[u, v-7] += c
        lifted[u, v-8] -= c
    if c != p[-1]:
        raise ArithmeticError("nonzero constant projection")
    return lifted


def _zenith(r):
    f = _lift(_profile(490, "zenith250"))
    g = _lift(_profile(490, "zenith175"))
    e = _lift(_place(1382, _product(_runs(33, 19, 3)), 255))
    h = _lift(_product(_runs(41, 27, 16, 3)))
    # Equal counts under (x,y) -> (-x,-1-y), with room for the central sums.
    keys = sorted((15*x+y, x, y) for x, y in h if 15*x+y >= 0)
    x0, y0 = r.randint(-78, 78), r.randint(-119, 119)
    for j, (_, x, y) in enumerate(keys):
        n = max(1+(j < 205), (abs(h[x, y])+127)//128)+(j < 69)
        for k in ((x, y), (-x, -1-y)):
            key = k[0]+x0, k[1]+y0
            u, v, t = f[k], g[k], e[k]
            yield (key,)*n, (v, v+t, u+v+t, u-v), (h[k], 0, 0, 0), 0


_BUILDERS = (("sieve", _sieve), ("orbit", _orbit), ("ballast", _ballast),
             ("prism", _prism), ("zenith", _zenith))


def targets(name):
    """The designated subset. All 544 legal queries are in scope for each stream."""
    family = name.split("_", 1)[1]
    if family == "sieve":
        return tuple((s, j) for s in (-1, 1) for j in range(-15, 16) if j % 4)
    if family == "orbit":
        return tuple((a, b) for a in range(-3, 4) for b in range(-3, 4) if _hex(a, b))
    if family == "ballast":
        return ((-5, 11), (5, -11))
    if family == "prism":
        return ((9, 7), (-9, -7))
    if family == "zenith":
        return ((15, 1), (-15, -1))
    raise KeyError(name)


def _split(r, keys, sums):
    n = len(keys)
    if max(map(abs, sums)) > 128*n:
        raise ArithmeticError("physical row capacity")
    for j, key in enumerate(keys):
        room = 128*(n-j-1)
        part = tuple(r.randint(max(-128, v-room), min(128, v+room))
                     for v in sums) if room else tuple(sums)
        yield key+part
        sums = [v-u for v, u in zip(sums, part)]


def generate(seed: bytes):
    """Yield ten (name, family, rows) triples, two adjacent members per family."""
    for j, (family, builder) in enumerate(_BUILDERS):
        r = Random(b"halo-challenge-v1/"+family.encode("ascii")+b"/"+seed)
        groups = tuple(builder(r))
        lanes = [(i, r.choice((-1, 1))) for i in r.sample(range(4), 4)]
        sides = [-1, 1]
        r.shuffle(sides)
        for index, side in enumerate(sides):
            rows = []
            for keys, nominal, change, count in groups:
                sums = [sign*(nominal[i]+side*change[i]) for i, sign in lanes]
                physical = keys+(keys[0],)*max(0, side*count)
                rows.extend(_split(r, physical, sums))
            r.shuffle(rows)
            if len(rows) != 2048:
                raise ArithmeticError("incorrect stream length")
            yield f"h{2*j+index:02d}_{family}", family, tuple(rows)
