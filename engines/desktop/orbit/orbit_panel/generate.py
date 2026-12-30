"""Orbit panel v1. A caller supplies exactly 32 bytes to cases or extensions.

No draws from the OS, solver feedback, floating-point fits or file input.
"""

from functools import lru_cache
from hashlib import shake_256
from math import comb
from struct import unpack


def _check(ok):
    if not ok:
        raise ArithmeticError("panel invariant failed")


class _Stream:
    def __init__(self, seed, label):
        self.prefix = b"Lantern/orbit-panel/1\0" + seed + label.encode("ascii") + b"\0"
        self.buf = []
        self.counter = 0

    def draw(self, limit):
        _check(0 < limit < 2**32)
        bound = 2**32 - 2**32 % limit
        while True:
            if not self.buf:
                digest = shake_256(self.prefix + self.counter.to_bytes(8, "big")).digest(4096)
                self.buf.extend(reversed(unpack("<1024I", digest)))
                self.counter += 1
            value = self.buf.pop()
            if value < bound:
                return value % limit

    def signed(self, m=128):
        return self.draw(2*m+1)-m

    def choose(self, xs):
        return xs[self.draw(len(xs))]

    def shuffle(self, values):
        a = list(values)
        for i in range(len(a)-1, 0, -1):
            j = self.draw(i+1)
            a[i], a[j] = a[j], a[i]
        return tuple(a)

    def vector(self):
        return tuple(self.signed() for _ in range(4))


def _scale(t, xs):
    return tuple(t*x for x in xs)


def _sites(r, n, exclude=()):
    taken = set(exclude)
    out = []
    while len(out) < n:
        p = r.signed(), r.signed()
        if p not in taken:
            taken.add(p)
            out.append(p)
    return out


def _axis(r):
    a, b = r.choose((-1, 1)), r.choose((-1, 1))
    if r.draw(2):
        return lambda x,y: (a*y, b*x)
    return lambda x,y: (a*x, b*y)


def _canon(q):
    return max(q, _scale(-1, q))


_GRID = tuple((x,y) for x in range(17) for y in range(-16,17)
              if 1 <= x+abs(y) <= 16 and (x > 0 or y > 0))


def _queries(r, focus):
    anchors = tuple(dict.fromkeys(_canon(pair) for pair in focus))
    _check(len(anchors) <= 16 and set(anchors) <= set(_GRID))
    others = r.shuffle([q for q in _GRID if q not in anchors])
    selected = anchors + others[:16-len(anchors)]
    return r.shuffle([_scale(t, u) for t in (-1,1) for u in selected])


def _emit(r, start, family, panels, focus=(), prefix="orb"):
    """Use the same signed permutation of axes, queries and physical layout in a group."""
    rot = _axis(r)
    schedule = tuple(rot(*q) for q in _queries(r, focus))
    order = r.shuffle(range(2048))
    for i, data in enumerate(panels):
        _check(len(data) == 2048)
        rows = tuple(rot(*data[j][:2]) + data[j][2:] for j in order)
        yield (f"{prefix}{start+i:02d}", family, rows, schedule)


def _cloud(r, n):
    points = _sites(r, n)
    return [p+r.vector() for p in points] + [
        r.choose(points)+r.vector() for _ in range(2048-n)]


def _skew(r, n):
    points = [(-128,-128), (128,128)] + _sites(r, n-2, ((-128,-128), (128,128)))
    ballast = (128, -128, 0, 1)
    return ([points[0]+ballast]*(2049-n) + [points[1]+_scale(-1, ballast)] +
            [p+r.vector() for p in points[2:]])


def _split(r, n, totals):
    """Independently split each signed integer sum into n bounded ticks."""
    columns = []
    for s in totals:
        _check(abs(s) <= n*128)
        low, extra = divmod(s, n)
        columns.append(r.shuffle([low]*(n-extra) + [low+1]*extra))
    return list(zip(*columns))


def _cancel(r):
    points = _sites(r, 257)
    first = [p+r.vector() for p in (points + [r.choose(points) for _ in range(767)])]
    return first + [row[:2]+_scale(-1, row[2:]) for row in first]


def _rectangle(r, double):
    """Distinct translates of one segment or one four-corner stencil."""
    h, g = ((1,-2), (2,1)) if double else ((5,7), (0,0))
    occupied = set()
    data = []
    for _ in range(64 if double else 128):
        while True:
            x, y = r.signed(64), r.signed(64)
            a = r.choose((-1, 1))*r.choose(range(1,10))
            b = r.choose((-1, 1))*r.choose(range(1,28))
            stencil = [(x+i*a*h[0]+j*b*g[0], y+i*a*h[1]+j*b*g[1], (-1)**(i+j))
                       for i in (0,1) for j in range(2 if double else 1)]
            if not any((u,v) in occupied for u,v,_ in stencil):
                break
        occupied.update((u,v) for u,v,_ in stencil)
        for _ in range(8):
            vec = (1+r.draw(126), r.signed(), r.signed(), r.signed())
            data.extend((u,v)+_scale(sign,vec) for u,v,sign in stencil)
    changed = data.copy()
    x,y,a,*tail = changed[0]
    changed[0] = ((x+1,y,a,*tail) if double else (x,y,a+1,*tail))
    return data, changed


@lru_cache(maxsize=12)
def _lines(q):
    by_h = {}
    for x in range(-128,129):
        for y in range(-128,129):
            h = q[0]*x+q[1]*y
            if abs(h) <= 128:
                by_h.setdefault(h, []).append((x,y))
    return by_h


def _crowd(r, q):
    fixed = ((0,0),(1,-1))
    small = fixed + r.shuffle([(x,y) for x in range(-8,9) for y in range(-8,9)
                               if (x,y) not in fixed])[:255]
    pool = {}
    dense, far = [], []
    for i,(x,y) in enumerate(small):
        index = x*q[0]+y*q[1]
        if index not in pool:
            pool[index] = list(r.shuffle([p for p in _lines(q)[index] if max(map(abs,p)) > 8]))
        p = pool[index].pop()
        for j in range(4 if 0 < i < 256 else 2):
            vec = r.vector()
            for sign in (1,-1):
                ticks = _scale(sign, vec)
                # A single very small residual at each of two sites.
                if i < 2 and j == 0:
                    ticks = (1-i if sign == 1 else -i, *ticks[1:])
                dense.append((x,y)+ticks)
                far.append(p+ticks)
    return dense, far


def _projection_ties(r, q):
    # 128 pairs of distinct sites plus a third site at h=0.
    # Their joint means at q are BF16 midpoints, with a nonconstant fourth coordinate.
    data = []
    for h in range(-64,64):
        sites = r.shuffle(_lines(q)[h])[:3 if h == 0 else 2]
        u = r.draw(20)+1
        for k in range(16):
            # 16 rows at each h, transferring one signed offset between the two halves.
            site = sites[2] if h == 0 and k == 0 else sites[k//8]
            data.append(site + (64+(k%4==0)+(u if k<8 else -u),
                                -65+(k%4==1), 127+(k%4!=0), r.signed()))
    changed = data.copy()
    x,y,a,b,c,d = changed[0]
    changed[0] = (x,y,a-1,b,c,d)
    return data, changed


def _mixed(r, order, vector, n=257):
    # q=(8,7) has unit dot product with each of (1,-1), (-6,7).
    a = (order+1)//2
    b = order-a
    sites = {}
    for i in range(a+1):
        for j in range(b+1):
            ix, iy = i-a//2, j-b//2
            key = ix-6*iy, -ix+7*iy
            s = (-1)**(order-i-j)*comb(a,i)*comb(b,j)
            sites[key] = _scale(s, vector)
    for key in _sites(r, n-len(sites), sites):
        sites[key] = (0,)*4
    data = []
    for key, totals in sites.items():
        count = max(1, (max(map(abs,totals))+127)//128)
        data.extend(key+v for v in _split(r,count,totals))
    _check(len(data) <= 2048)
    pool = tuple(sites)
    if len(data)%2:
        data.append(r.choose(pool)+(0,)*4)
    while len(data) < 2048:
        p = r.choose(pool)
        vec = r.vector()
        data.extend((p+vec,p+_scale(-1,vec)))
    return data


# Each string encodes multiplicities of (z^s-1), starting at s=1.
# Frozen recipes. The indicated real numbers are design targets, not referee inputs.
_A = (
    (1, -127, '211311211110101'), (-1, -44, '21212112111011101001'),
    (1, -82, '32121212111121001001'), (-1, -89, '4332222211101'),
    (-1, -106, '3332221231111101'), (1, -78, '4334323211011'),
    (1, -91, '4443322221111'), (-1, -32, '55444222111'),
    (-1, -109, '4433323222121111'), (-1, -120, '5543433221111'),
    (1, -89, '65453333121'), (-1, -57, '565443332111'),
    (1, -77, '665543322111'),
)
_S = (
    (1, -68, '22213101111101'), (-1, -103, '3322211210001'),
    (-1, -85, '21311121111111101101001'), (-1, -82, '3232222121111'),
    (-1, -126, '3232222212111101'), (1, -114, '33322222211111101'),
    (1, -114, '42344212212101'), (-1, -84, '3433323221211101'),
    (-1, -71, '544343222111'), (-1, -84, '435423332121101'),
    (1, -92, '44443333222111'), (-1, -34, '7654433211'),
)
_T = (
    (1, -66, '2121121210100201'), (1, -1, '222221121101101'),
    (-1, -75, '22222121111111101'), (1, -73, '232221212111110101'),
    (-1, -127, '32321221121111011001'), (1, -60, '332322222111111'),
    (-1, 0, '644423111'), (-1, -104, '43333422221101'),
    (1, -46, '544343222111'), (1, -117, '445233232212101'),
    (-1, -82, '6434433321111'), (-1, -114, '544443323211111'),
)
_E = ((1, -124, '554444323221111'),)
_F = ((1, -120, '544443323221111'),)
_U = ((1, -124, '66555343222111'),)
_V = ((1, -120, '65554343222111'),)


@lru_cache(None)
def _series(recipe):
    table = [0]*257
    for sign, base, code in recipe:
        p = [sign]
        for step, multiplicity in enumerate(code, 1):
            for _ in range(int(multiplicity)):
                p = [a-b for a,b in zip([0]*step+p, p+[0]*step)]
        start = base+128
        _check(0 <= start and start+len(p) <= 257)
        for i,x in enumerate(p, start):
            table[i] += x
    return tuple(table)


def _hard(r, q, kind, diagonal=False):
    ps = [_series(recipe) for recipe in (_A,_S,_T,_E,_F,_U,_V)]
    output = [], []
    lane = r.shuffle(range(4))
    for i,(a,s,t,e,f,u,v) in enumerate(zip(*ps)):
        h = i-128
        count = 4 if abs(h) == 128 else 8
        key = (h,h) if diagonal else r.choose(_lines(q)[h])
        for data, d in zip(output, (-1,1)):
            if kind == "deep":
                ticks = (u,-u,0,d*v)
            elif kind == "half":
                ticks = (s+d*f, -s-d*f, s+d*f, -s-d*f)
            elif kind == "edge":
                ticks = (a+d*e, -u, u, 0)
            elif kind == "corner":
                ticks = (-s-d*f, t+2*d*f, -u, 0)
            elif kind == "tie":
                ticks = (257*count//4+d*v, -259*count//4, u, -u)
            else:
                raise ValueError(kind)
            # Reuse the same split order in each lane of a matched pair.
            block = []
            for j in lane:
                low, extra = divmod(ticks[j],count)
                _check(-128 <= low and low+bool(extra) <= 128)
                block.append((low+1,)*extra+(low,)*(count-extra))
            data.extend(key+row for row in zip(*block))
    return output


def _require_seed(seed):
    if type(seed) is not bytes or len(seed) != 32:
        raise ValueError("seed_bytes must be a length-32 bytes object")


def cases(seed_bytes):
    """Yield 32 (name, family, rows, queries) records with 1..257 2-D sites."""
    _require_seed(seed_bytes)
    def rng(k):
        return _Stream(seed_bytes, f"in/{k}")
    for i,n in enumerate((17,113,251,257)):
        r = rng(i)
        yield from _emit(r, i, "cloud", [_cloud(r,n)], ((1,0),(0,1),(8,8),(16,0)))
    for i,n in enumerate((3,257), 4):
        r = rng(i)
        yield from _emit(r, i, "skew", [_skew(r,n)], ((8,8),(7,9),(1,-1),(1,1)))
    r = rng(6)
    site = (r.signed(), r.signed())
    fixed = [site+v for v in _split(r,2048,_scale(512,(257,-259,511,0)))]
    yield from _emit(r,6,"singleton",[fixed])
    r = rng(7)
    yield from _emit(r,7,"key_zero",[_cancel(r)])
    r = rng(8)
    yield from _emit(r,8,"segment",_rectangle(r,False),((7,-5),(4,-3),(3,-2)))
    r = rng(10)
    yield from _emit(r,10,"rectangle",_rectangle(r,True),
                     ((2,1),(1,-2),(6,3),(5,-10),(1,0)))
    r = rng(12)
    yield from _emit(r,12,"crowd",_crowd(r,(8,7)),((8,7),(7,8),(1,1),(1,-1)))
    r = rng(14)
    yield from _emit(r,14,"projection_tie",_projection_ties(r,(7,9)),((7,9),(1,0)))
    for i,(order,vec) in enumerate(((13,(4,-4,3,-2)),(13,(8,-8,4,-4)),
                                     (14,(-1,2,1,0)),(16,(1,-1,0,-1))),16):
        r = rng(i)
        yield from _emit(r,i,"mixed",[_mixed(r,order,vec)],
                         ((8,7),(1,1),(7,6),(1,0),(0,1),(1,-1)))
    for i,kind,q,diagonal in ((20,"deep",(7,9),False),(22,"half",(3,13),False),
                              (24,"edge",(11,-5),False),(26,"corner",(13,3),False),
                              (28,"corner",(1,0),True),(30,"tie",(4,11),False)):
        r = rng(i)
        focus = ((q,(1,0),(0,1),(1,-1),(8,8),(7,9)) if not diagonal else
                 tuple((x,1-x) for x in range(-3,5))+((1,-1),(7,-7),(1,1),(5,-3),(8,8)))
        yield from _emit(r,i,"diagonal" if diagonal else kind,_hard(r,q,kind,diagonal),focus)


def extensions(seed_bytes):
    """Four out-of-scope records with 258, 513, 1024 and 2048 sites in order."""
    _require_seed(seed_bytes)
    for i,n in enumerate((258,513,1024,2048)):
        r = _Stream(seed_bytes,f"out/{i}")
        kind = ("mixed", "skew", "cloud", "cloud")[i]
        rows = (_mixed(r,13,(4,-4,3,-2),n) if i==0 else
                _skew(r,n) if i==1 else _cloud(r,n))
        yield from _emit(r,i,kind,[rows],((8,7),(8,8),(7,6),(1,1),(1,0)),"ext")
