"""Blind oblique challenge, v1.  Integer geometry only.  See design.md."""
from math import gcd
from random import Random

BLOCKS = 8
FAMILIES = (
    "strong_field", "rough_field", "projected_zero", "single_leak",
    "paired_leak", "parallel_stripes", "oblique_depth", "steep_depth",
    "interlocked", "mixed_slopes", "shared_wings", "broad_mesh",
    "correlated_mesh", "sparse_difference", "tiny_feasible", "below_floor",
)

# Updated as immutable sets at the end of each complete traversal.
ZERO_REQUESTS = frozenset()
BELOW_FLOOR = frozenset()
TINY_FEASIBLE = frozenset()

_N = 2048
_Q = tuple((a, b) for a in range(1, 16) for b in range(a-16, 17-a) if b)
_U = tuple((x, y) for x in range(1, 8) for y in range(-7, 8)
           if y and gcd(x, y) == 1)


def _dot(q, u):
    return q[0]*u[0] + q[1]*u[1]


def _times(k, u):
    return k*u[0], k*u[1]


def _unit(r):
    return r.choice((-1, 1))


def _rays(r, u=None, v=None, near_limit=16):
    """Four signed queries, no opposite duplicates. Favor one small projection."""
    if u is None:
        picks = r.sample(_Q, 4)
    else:
        valid = [q for q in _Q if _dot(q, u) and (v is None or _dot(q, v))]
        near = [q for q in valid if abs(_dot(q, u)) == 1 and sum(map(abs, q)) <= near_limit]
        if v is not None:
            best = min(abs(_dot(q, v)) for q in near)
            near = [q for q in near if abs(_dot(q, v)) == best]
        first = r.choice(near)
        valid.remove(first)
        r.shuffle(valid)
        valid.sort(key=lambda q: abs(_dot(q, u)))
        n = len(valid)
        picks = [first, r.choice(valid[:n//8]), r.choice(valid[n//8:n//2]),
                 r.choice(valid[n//2:])]
    return tuple(_times(_unit(r), q) for q in picks)


def _steps(order, copies=1):
    return tuple(i//copies+1 for i in range(order))


def _differences(steps):
    """Sparse coefficients of the product of (1 - Z^step), no exponentials."""
    p = {(0, 0): 1}
    for dx, dy in steps:
        new = p.copy()
        for (x, y), c in p.items():
            k = x+dx, y+dy
            new[k] = new.get(k, 0) - c
        p = {k: a for k, a in new.items() if a}
    return tuple((x, y, c) for (x, y), c in sorted(p.items()))


def _shape(u, a, v=None, b=()):
    return _differences([_times(i, u) for i in a] + [_times(j, v) for j in b])


def _scale(shape):
    return 128 // max(abs(c) for _, _, c in shape)


def _vector(r, limit, floor=1):
    return tuple(_unit(r)*r.randint(floor, limit) for _ in range(4))


def _paint(shape, vector, d=(0, 0)):
    v0, v1, v2, v3 = vector
    return tuple((x+d[0], y+d[1], c*v0, c*v1, c*v2, c*v3)
                 for x, y, c in shape)


def _directions(span, placements=8192):
    return [u for u in _U if max(map(abs, u))*span <= 256 and
            (257-u[0]*span)*(257-abs(u[1])*span) >= placements]


def _cross(u, v):
    return u[0]*v[1] - v[0]*u[1]


def _pairs(a, b, cap=5, unit=False):
    pool = [u for u in _U if max(map(abs, u)) <= cap]
    for u in pool:
        for v in pool:
            if not _cross(u, v):
                continue
            if any(abs(u[i])*sum(a) + abs(v[i])*sum(b) > 256 for i in range(2)):
                continue
            if unit and not any(abs(_dot(q, u)) == abs(_dot(q, v)) == 1 for q in _Q):
                continue
            yield u, v


class _Scene:
    """Bound key overlap by geometry. No weighted sums or target tests."""
    def __init__(self, rng):
        self.r = rng
        self.rows = []
        self.touched = set()

    def place(self, tile, div=4):
        keys = {(x, y) for x, y, *_ in tile}
        xs, ys = zip(*keys)
        x0, y0 = -128-min(xs), -128-min(ys)
        nx, ny = 257-max(xs)+min(xs), 257-max(ys)+min(ys)
        n = nx*ny
        if nx < 1 or ny < 1 or n <= div*len(self.touched):
            raise AssertionError("insufficient placements for geometric guarantee")
        # A complete cyclic scan is finite even for an unlucky starting point.
        start = self.r.randrange(n)
        jump = self.r.randrange(1, n+1)
        while gcd(jump, n) != 1:
            jump = jump % n + 1
        for i in range(n):
            a, b = divmod((start + i*jump) % n, ny)
            dx, dy = x0+a, y0+b
            moved = {(x+dx, y+dy) for x, y in keys}
            if len(moved & self.touched) <= len(keys)//div:
                self.touched.update(moved)
                self.rows.extend((x+dx, y+dy, *vals) for x, y, *vals in tile)
                return
        raise AssertionError("geometric overlap bound violated")

    def finish(self):
        if len(self.rows) > _N:
            raise AssertionError("row budget exceeded")
        # Padding affects the common denominator, never the numerator.
        for _ in range(_N-len(self.rows)):
            self.rows.append((self.r.randint(-128, 128), self.r.randint(-128, 128),
                              0, 0, 0, 0))
        self.r.shuffle(self.rows)
        return tuple(self.rows)


def _field(s, strong):
    r = s.r
    qs = _rays(r)
    normals = r.sample(_U, 4)
    for pos in r.sample(range(257*257), _N):
        a, b = divmod(pos, 257)
        x, y = a-128, b-128
        if strong:
            v = r.randint(48, 128), x, y, r.randint(-128, 128)
        else:
            v = tuple((1 if _dot(d, (x, y)) >= 0 else -1)*r.randint(8, 128)
                      for d in normals)
        s.rows.append((x, y, *v))
    return qs


def _zero_based(s, kind):
    r = s.r
    step = r.choice(_U)
    qs = _rays(r, step) if kind == "paired_leak" else _rays(r)
    reserve = {"projected_zero": 0, "single_leak": 1, "paired_leak": 2}[kind]
    # Each signed q has a perpendicular factor in every stencil.
    while True:
        shape = _differences(_times(r.randint(1, 2), (-b, a)) for a, b in qs)
        if len(s.rows) + len(shape) + reserve > _N:
            break
        s.place(_paint(shape, _vector(r, _scale(shape))))
    if reserve:
        j = r.randrange(4)
        v = tuple(_unit(r) if i == j else 0 for i in range(4))
        leak = ((0, 0, 1),) if reserve == 1 else _shape(step, (1,))
        s.place(_paint(leak, v))
    return qs


def _lines(s, kind):
    r = s.r
    lo, hi, copies = {
        "parallel_stripes": (6, 9, 1), "oblique_depth": (10, 13, 1),
        "steep_depth": (16, 18, 2), "interlocked": (12, 15, 2),
        "mixed_slopes": (9, 13, 2),
    }[kind]
    a = _steps(r.randint(lo, hi), copies)
    twin = kind == "interlocked"
    shift = r.randint(1, 3) if twin else 0
    pool = _directions(sum(a)+shift, 16384 if twin else 8192)
    axes = r.sample(pool, 4 if kind == "mixed_slopes" else 1)
    qs = _rays(r, axes[0])
    shapes = [_shape(u, a) for u in axes]
    size = len(shapes[0])*(1+int(twin))
    i = 0
    while len(s.rows) + size <= _N:
        shape = shapes[i % len(shapes)]
        v = _vector(r, _scale(shape))
        tile = _paint(shape, v)
        if twin:
            # The two channel vectors are independent at shared keys.
            w = v[0], -v[1], v[2], -v[3]
            tile += _paint(shape, w, _times(shift, axes[0]))
        s.place(tile, 8 if twin else 4)
        i += 1
    return qs


def _wings(s):
    r = s.r
    u = r.choice([d for d in _U if max(map(abs, d)) <= 2])
    arms = [d for d in _U if max(map(abs, d)) <= 3 and _cross(d, u)]
    a = _steps(r.randint(9, 10))
    qs = _rays(r, u)
    while True:
        shape = _shape(u, a, r.choice(arms), _steps(r.randint(3, 5)))
        if len(s.rows) + len(shape) > _N:
            break
        s.place(_paint(shape, _vector(r, _scale(shape))))
    return qs


def _mesh(s, kind):
    r = s.r
    if kind == "broad_mesh":
        a, b = _steps(r.randint(9, 10)), _steps(10)
    elif kind == "correlated_mesh":
        d = r.randint(7, 8)
        a, b = _steps(d), _steps(16-d)
    elif kind == "sparse_difference":
        a, b = _steps(12, 2), _steps(10)
    elif kind == "tiny_feasible":
        a, b = _steps(8), _steps(8)
    elif kind == "below_floor":
        a, b = _steps(r.randint(14, 15), 2), _steps(9)
    else:
        raise ValueError(kind)
    if kind == "tiny_feasible":
        # Keep the near query's l1 norm <= 5 for the lower bound.
        pairs = [(u, v) for u, v in _pairs(a, b, unit=True)
                 if any(abs(x)+abs(y) <= 5 and abs(_dot((x, y), u)) ==
                        abs(_dot((x, y), v)) == 1 for x, y in _Q)]
    else:
        pairs = tuple(_pairs(a, b, 2 if kind == "correlated_mesh" else 5,
                             unit=kind == "below_floor"))
    u, v = r.choice(pairs)
    qs = _rays(r, u, v, 5 if kind == "tiny_feasible" else 16)
    shape = _shape(u, a, v, b)
    floor = {"tiny_feasible": 24, "correlated_mesh": 8}.get(kind, 1)
    vector = _vector(r, _scale(shape), floor)
    s.place(_paint(shape, vector))
    if kind == "correlated_mesh":
        s.place(_paint(shape, tuple(-x for x in vector)))
        w = list(vector)
        j = r.randrange(4)
        w[j] += -1 if w[j] > 0 else 1
        s.place(_paint(shape, w))
    elif kind == "sparse_difference":
        d = r.randint(4, 10)
        residual = _shape(r.choice(_directions(sum(_steps(d)))), _steps(d))
        j = r.randrange(4)
        v = tuple(_unit(r) if i == j else 0 for i in range(4))
        s.place(_paint(residual, v))
    return qs


def generate(seed_bytes):
    """Yield (name, family, rows, qs). Consume fully before reading labels."""
    global ZERO_REQUESTS, BELOW_FLOOR, TINY_FEASIBLE
    if type(seed_bytes) is not bytes or not seed_bytes:
        raise ValueError("use a nonempty bytes seed")
    zero, below, feasible = set(), set(), set()
    for block in range(BLOCKS):
        for family in FAMILIES:
            name = f"b{block:02d}_{family}"
            tag = b"oblique-v1/" + name.encode("ascii") + b"/"
            s = _Scene(Random(int.from_bytes(tag + seed_bytes, "big")))
            if family in FAMILIES[:2]:
                qs = _field(s, family == "strong_field")
            elif family in FAMILIES[2:5]:
                qs = _zero_based(s, family)
            elif family in FAMILIES[5:10]:
                qs = _lines(s, family)
            elif family == "shared_wings":
                qs = _wings(s)
            else:
                qs = _mesh(s, family)
            if family == "projected_zero":
                zero.update((name, q) for q in qs)
            elif family == "tiny_feasible":
                feasible.add((name, qs[0]))
            elif family == "below_floor":
                below.add((name, qs[0]))
            yield name, family, s.finish(), qs
    ZERO_REQUESTS, BELOW_FLOOR, TINY_FEASIBLE = map(frozenset, (zero, below, feasible))
