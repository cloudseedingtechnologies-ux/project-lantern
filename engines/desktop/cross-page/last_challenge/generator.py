"""Independent challenge v1 for the public integer-tick softmax contract.

Traverse generate(seed_bytes) to the end before reading the control registries.
The schedules are fixed in canonical coordinates. No predictions are inputs.
"""
import random

ZERO_REQUESTS = frozenset()
BELOW_FLOOR = frozenset()
_N = 2048
_O = (0, 0, 0, 0)
_X, _Y, _D, _A = (1, 0), (0, 1), (1, 1), (1, -1)
_DIRS = (_X, _Y, _D, _A)
_H = ((1, 1, 1, 1), (1, -1, 1, -1), (1, 1, -1, -1), (1, -1, -1, 1))


def _v(r):
    return tuple(r.randint(-128, 128) for _ in range(4))


def _xy(r, radius=128):
    return (r.randint(-radius, radius), r.randint(-radius, radius))


def _diff(steps):
    """Ascending coefficients of product (1-X**h)."""
    p = [1]
    for h in steps:
        p = [a-b for a, b in zip(p + [0]*h, [0]*h + p)]
    return p


def _layers(g):
    return _diff(h for m in g for h in range(1, m+1))


def _line(p, u, w, origin=(0, 0)):
    x, y = origin
    a, b = u
    for i, c in enumerate(p):
        if c:
            j = i - (len(p)-1)//2
            yield (x+j*a, y+j*b, *(c*z for z in w))


def _pack(rows):
    out = []
    for x, y, *v in rows:
        m = (max(map(abs, v))+127)//128
        for i in range(m):
            out.append((x, y, *((c+i)//m for c in v)))
    return out


def _pad(r, rows, radius=128):
    remaining = _N - len(rows)
    if remaining < 0:
        raise ValueError("row budget")
    for _ in range(remaining//2):
        k, v = _xy(r, radius), _v(r)
        rows.extend((k+v, k+tuple(-c for c in v)))
    if remaining % 2:
        rows.append(_xy(r, radius)+_O)
    return rows


def _paired(r, projected):
    rows = []
    for _ in range(_N//2):
        x, y = _xy(r, 120)
        h = r.randint(1, 8) if projected else 1
        u = _A if projected else r.choice((_X, _Y))
        v = (r.randint(1, 128),) + _v(r)[1:]
        rows.append((x+h*u[0], y+h*u[1], *v))
        rows.append((x, y, *(-c for c in v)))
    return rows


def _boundary(r):
    # Identical nonzero terms. Move only one zero-valued row by one tick.
    rows = _pack(_line(_diff((1,)*12 + (4,)), _X, (1, 0, 0, 0)))
    assert len(rows) == 56
    for i in range(_N - 56):
        rows.append((51 if i < 214 else 50, r.randint(-128, 128), *_O))
    outside = rows.copy()
    outside[56+214] = (51,) + rows[56+214][1:]
    return rows, outside


def _twins(r):
    # Independent directions, order 37. Two physical rows per original key.
    layers = [(16, 12, 8, 1), (17, 11, 8, 1), (17, 10, 9, 1), (16, 13, 7, 1)]
    r.shuffle(layers)
    base = []
    for g, u, w in zip(layers, _DIRS, _H):
        base.extend(_line(_layers(g), u, w))
    assert len(base) <= _N//2
    base.extend(_xy(r)+_O for _ in range(_N//2 - len(base)))
    a, b = [], []
    for row in base:
        k, v = row[:2], row[2:]
        a.extend((row, k+_O))
        s = tuple(r.randint(max(-128, c-128), min(128, c+128)) for c in v)
        b.extend((k+s, k+tuple(c-z for c, z in zip(v, s))))
    return a, b


def _tensors(r, crossed):
    # All stencils use (1,2,3,4,5,1,2,3,4,h) in each local direction.
    # Last step differs by channel, in both coordinates. Coefficients <= 100.
    table = {}
    ox, oy = _xy(r, 42)
    hs, ks = list(range(1, 5)), list(range(1, 5))
    r.shuffle(hs)
    r.shuffle(ks)
    for lane, (h, k) in enumerate(zip(hs, ks)):
        u, v = (_D, _A) if crossed and lane >= 2 else (_X, _Y)
        dx, dy = _xy(r, 1 if crossed else 6)
        p = _diff((1, 2, 3, 4, 5, 1, 2, 3, 4, h))
        q = _diff((1, 2, 3, 4, 5, 1, 2, 3, 4, k))
        for i, a in enumerate(p):
            for j, b in enumerate(q):
                if a*b:
                    m, n = i-len(p)//2, j-len(q)//2
                    point = (ox+dx+u[0]*m+v[0]*n, oy+dy+u[1]*m+v[1]*n)
                    table.setdefault(point, [0]*4)[lane] = a*b
    return _pad(r, [k+tuple(v) for k, v in sorted(table.items())], 60)


def _correction(r):
    # (1025 - 1023 X) is small at X = exp(1/512), but nonzero at X = 1.
    p = _layers((14,))
    c = [1025*a-1023*b for a, b in zip(p+[0], [0]+p)]
    rows = []
    for u, w in zip((_X, _Y), _H):
        rows.extend(_pack(_line(c, u, w, _xy(r, 54))))
    return _pad(r, rows)


def _forty(r):
    groups = [(15, 12, 8, 5), (16, 10, 9, 5), (16, 11, 8, 5), (15, 12, 9, 4)]
    r.shuffle(groups)
    rows = []
    for u, w, g in zip(_DIRS, _H, groups):
        rows.extend(_pack(_line(_layers(g), u, tuple(4*c for c in w), _xy(r, 1))))
    return _pad(r, rows)


def _canonical(r):
    # family, rows, ordered requests, indices of zeros, indices below floor
    yield ("scatter", [_xy(r)+_v(r) for _ in range(_N)],
           ((1, 0), (1, -1), (-3, 6), (9, 7)), (), ())
    yield ("nearby", _paired(r, False),
           ((1, 1), (2, 7), (6, 5), (15, 1)), (), ())
    yield ("projection", _paired(r, True),
           ((1, 1), (-8, -8), (3, 4), (8, -7)), (0, 1), ())
    tiny = _pack(_line(_diff((1,)*16), _X, (1, 0, 0, 0)))
    yield ("tiny", _pad(r, tiny), ((1, 0), (2, 0), (5, -1), (16, 0)), (), (0, 1))
    a, b = _boundary(r)
    edge = ((1, 0), (2, 1), (-3, 4), (7, 9))
    yield ("lip_in", a, edge, (), ())
    yield ("lip_out", b, edge, (), (0,))
    a, b = _twins(r)
    twin = ((14, 0), (0, -14), (5, 9), (-5, 10))
    yield ("plain", a, twin, (), ())
    yield ("split", b, twin, (), ())
    yield ("weave", _tensors(r, False),
           ((0, 4), (5, -6), (-7, -7), (9, 7)), (0,), ())
    yield ("crossing", _tensors(r, True),
           ((6, 0), (0, -7), (5, 5), (9, -7)), (), ())
    yield ("rational", _correction(r),
           ((1, 1), (1, -1), (0, 1), (-8, 8)), (), ())
    yield ("forty", _forty(r), ((16, 0), (0, -16), (7, 9), (-8, 8)), (), ())


def generate(seed_bytes):
    """Yield exactly eight independent random blocks with a common design."""
    global ZERO_REQUESTS, BELOW_FLOOR
    ZERO_REQUESTS = BELOW_FLOOR = frozenset()
    zeros, floor = set(), set()
    for block in range(8):
        r = random.Random(b"challenge-v1/" + bytes([block]) + seed_bytes)
        sx, sy = r.choice((-1, 1)), r.choice((-1, 1))
        swap = r.randrange(2)
        def rotate(x, y):
            return (sy*y, sx*x) if swap else (sx*x, sy*y)
        perm = list(range(4))
        r.shuffle(perm)
        signs = [r.choice((-1, 1)) for _ in range(4)]
        for family, rows, queries, ze, bf in _canonical(r):
            name = f"z{block:02d}_{family}"
            qs = tuple(rotate(*q) for q in queries)
            zeros.update((name, qs[i]) for i in ze)
            floor.update((name, qs[i]) for i in bf)
            r.shuffle(rows)
            physical = tuple((*rotate(x, y), *(s*v[i] for s, i in zip(signs, perm)))
                             for x, y, *v in rows)
            yield name, family, physical, qs
    ZERO_REQUESTS, BELOW_FLOOR = frozenset(zeros), frozenset(floor)
