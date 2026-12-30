"""Independent reconstruction of the polynomial, mixed-root, and Tab32 records.

Only the local referee's integer Padé enclosure is shared. No production code
is imported. The Mix codec's three tree slots and suffix ROM are out of scope.
"""
from bisect import bisect_left
from collections import namedtuple
from fractions import Fraction
from functools import lru_cache
from math import comb, factorial, prod
from pathlib import Path
from runpy import run_path
from struct import iter_unpack

_weight = run_path(str(Path(__file__).resolve().parents[1] / "referee" / "truth.py"))["_weight"]
_SIGNED = ("U13", "U9", "A9", "G9", "L9", "A13")
_MIX = {"Mix": "A", "MixU": "U", "MixG": "G", "MixL": "L"}
TAGS = _SIGNED + tuple(_MIX) + ("Tab32",)
_KEYS = tuple(range(-128, 129))
_TICKS = tuple(q for q in range(-16, 17) if q)
_GRID = 1 << 344
_ROM = 69649
_NODES = {
    9: (-126, -114, -91, -58, -20, 20, 58, 91, 114, 126),
    13: (-127, -121, -108, -91, -68, -42, -14, 14, 42, 68, 91, 108, 121, 127)
}


def _need(ok, message):
    if not ok:
        raise ValueError(message)


def _basis(k, j):
    # First j central nodes are consecutive, hence the normalized product is
    # an integer, also for negative k. No recursive basis evaluations.
    top = k + (j - 1) // 2
    return prod(range(top-j+1, top+1)) // factorial(j)


_BASIS = tuple(tuple(_basis(k, j) for j in range(14)) for k in _KEYS)
_PEAK = tuple(max(map(abs, col)) for col in zip(*_BASIS))
_WIDTHS = tuple(tuple(((m * v).bit_length() + 8) // 8 for v in _PEAK)
                for m in (2048, 262144))


def _bytes(x, n, signed=False):
    return x.to_bytes(n, "little", signed=signed)


@lru_cache(maxsize=4097)
def _floor(t):
    for precision in (384, 768, 1536, 3072, 4096):
        lo, hi = _weight(t, precision)
        if lo >> (precision-344) == hi >> (precision-344):
            return lo >> (precision-344)
    raise ValueError("unresolved Q344 exponential floor")


@lru_cache(maxsize=1)
def _common():
    values = [_floor(i * 64) for i in range(-32, 33)] + [_floor(i) for i in range(64)]
    # Validate all split addresses, including those absent from one stream.
    centers = []
    for t in range(-2048, 2049):
        coarse, fine = divmod(t, 64)
        x = values[coarse+32] * values[fine+65] // _GRID + 29
        lo, hi = _weight(t, 384)
        _need((x-29) << 40 <= lo and hi <= (x+29) << 40, "unsafe split ROM")
        centers.append(x)
    return b"".join(_bytes(y, 44) for y in values), tuple(centers)


def _nearest(f):
    q, r = divmod(f.numerator, f.denominator)
    return q + int(2*r > f.denominator or (2*r == f.denominator and q % 2))


def _coefficients(d, q):
    # Rational Newton divided differences at the fixed interpolation nodes.
    # The j-th central basis coefficient is a j-th forward difference on
    # [-floor(j/2), ceil(j/2)]. Higher basis functions vanish at these sites.
    nodes = _NODES[d]
    col = [Fraction(_floor(q * x)) for x in nodes]
    dd = [col[0]]
    for j in range(1, d+1):
        col = [(v-u) / (nodes[i+j]-nodes[i]) for i,(u,v) in enumerate(zip(col,col[1:]))]
        dd.append(col[0])
    at = {}
    for x in range(-(d//2), d+1-d//2):
        y = dd[-1]
        for j in reversed(range(d)):
            y = y*(x-nodes[j]) + dd[j]
        at[x] = y
    return tuple(_nearest(sum((-1)**(j-i) * comb(j,i) * at[i-j//2] for i in range(j+1)))
                 for j in range(d+1))


@lru_cache(maxsize=2)
def _poly(d):
    # Rebuild node and adjacent-edge envelopes for all 32 queries. The
    # positive denominator margin is checked after taking maxima across q.
    A = [0]*257
    B = [0]*256
    payload = bytearray()
    panels = []
    for q in _TICKS:
        c = _coefficients(d, q)
        p = tuple(sum(x*y for x,y in zip(row, c)) for row in _BASIS)
        lo = tuple(_floor(k*q)-v for k,v in zip(_KEYS,p))
        hi = tuple(x+int(k != 0) for k,x in zip(_KEYS,lo))
        radii = [max(abs(x),abs(y)) for x,y in zip(lo,hi)]
        step = (max(radii)+16382)//16383
        _need(0 < 16383*step < _GRID//4, "invalid step")
        for i,r in enumerate(radii):
            A[i] = max(A[i], -(-r // step))
        for i in range(256):
            jump = max(abs(hi[i+1]-lo[i]), abs(lo[i+1]-hi[i]))
            B[i] = max(B[i], -(-jump // step))
        panels.append((p,step))
        payload.extend(b"".join(_bytes(x,44,True) for x in (*c,step)))
    _need(max(A) <= 16383 and max(B) <= 32766, "price field overflow")
    lower = min(v - a*t for p,t in panels for v,a in zip(p,A))
    _need(lower > 0, "nonpositive projected mass bound")
    body = _common()[0] + b"".join(_bytes(x,2) for x in A+B) + payload
    return body, tuple(A), tuple(B), lower


@lru_cache(maxsize=8)
def _table(d, mixed, buf):
    body = _poly(d)[0] if d else _common()[0]
    end = 30000 if mixed else _ROM
    _need(buf[:end] == body.ljust(end, b"\0"), "ROM bytes or ROM padding disagree")


def _transport(s, A, B):
    """Maximize s dot z on the bounded Lipschitz path, then prove equality
    by reconstructing a feasible primal route from complementary slackness."""
    n = len(s)
    _need(n and len(A) == n and len(B) == n-1, "path dimensions")
    # Concave DP in the *last dual potential*. Track segment lengths and
    # slopes prefix-key over the feasible dual interval [-radius, radius].
    keys, lengths, peaks = [], [], []
    radius = prefix = 0
    for i,x in enumerate(s):
        b = B[i-1] if i else A[0]
        if b:
            # Sliding maximum dilates the plateau by 2b. All other slopes
            # stay fixed. Add s_i z_i only after restricting the interval.
            at = bisect_left(keys, prefix)
            if at < len(keys) and keys[at] == prefix:
                lengths[at] += 2*b
            else:
                lengths.insert(at, 2*b)
                keys.insert(at, prefix)
            radius += b
        if radius > A[i]:
            for end in (0, -1):
                cut = radius - A[i]
                while cut:
                    if lengths[end] > cut:
                        lengths[end] -= cut
                        break
                    cut -= lengths.pop(end)
                    keys.pop(end)
            radius = A[i]
        prefix += x
        peaks.append(sum(lengths[:bisect_left(keys, prefix)]) - radius)
    z = peaks
    for i in range(n-2, -1, -1):
        z[i] = min(z[i+1]+B[i], max(z[i+1]-B[i], z[i]))

    # Verify dual feasibility, then propagate all feasible integer flow
    # intervals compatible with equality at every site and every edge.
    limit = sum(map(abs, s))
    ranges = [(0,0)]
    for i,(x,a,u) in enumerate(zip(s,A,z)):
        _need(abs(u) <= a, "dual site constraint")
        lo, hi = ranges[-1]
        lo -= x + (limit if u == -a else 0)
        hi += (limit if u == a else 0) - x
        if i == n-1:
            lo, hi = max(lo,0), min(hi,0)
        else:
            diff, b = z[i+1]-u, B[i]
            _need(abs(diff) <= b, "dual edge constraint")
            lo = max(lo, -limit if diff == -b else 0)
            hi = min(hi, limit if diff == b else 0)
        _need(lo <= hi, "no complementary integer path")
        ranges.append((lo,hi))

    right = primal = 0
    for i in range(n-1, -1, -1):
        lo, hi = ranges[i]
        left = max(lo, s[i]+right-(limit if z[i] == A[i] else 0))
        _need(left <= hi, "invalid primal path")
        primal += A[i]*abs(s[i]-left+right)
        if i:
            primal += B[i-1]*abs(left)
        right = left
    _need(right == 0 and primal == sum(x*y for x,y in zip(s,z)), "primal/dual gap")
    return primal


@lru_cache(maxsize=128)
def _price(col, d, policy):
    _, A, B, _ = _poly(d)
    direct = sum(abs(x)*a for x,a in zip(col,A))
    if policy == "U" or min(col) >= 0 or max(col) <= 0:
        return direct
    if policy == "A":
        return _transport(col,A,B)
    if policy == "G":
        saved = 0
        carry = col[0]
        for i,right in enumerate(col[1:]):
            gain = A[i]+A[i+1]-B[i]
            if gain > 0 and carry*right < 0:
                match = min(abs(carry), abs(right))
                saved += gain*match
                right += -match if right > 0 else match
            carry = right
        return direct-saved
    if policy == "L":
        net = sum(col)
        prefix = 0
        price = A[128]*abs(net)
        for i,rate in enumerate(B):
            prefix += col[i]
            price += rate*abs((net if i >= 128 else 0) - prefix)
        return min(direct, price)
    raise ValueError("unknown residual policy")


_Stats = namedtuple("_Stats", "keys active cols moments charges cancel")


@lru_cache(maxsize=4)
def _summarize(raw):
    columns = [[0]*257 for _ in range(5)]
    for k,u,v,w,y in iter_unpack("<5h", raw):
        _need(-128 <= k <= 128 and -128 <= u <= 128 and -128 <= v <= 128
              and -128 <= w <= 128 and -128 <= y <= 128, "tick outside [-128,128]")
        i = 128+k
        columns[0][i] += 1
        columns[1][i] += u
        columns[2][i] += v
        columns[3][i] += w
        columns[4][i] += y
    cols = tuple(tuple(c) for c in columns)
    keys = tuple(i for i,x in enumerate(cols[0]) if x)
    active = tuple(i for i in keys if any(c[i] for c in cols[1:]))
    charges = tuple(29*sum(map(abs,c)) for c in cols)
    moments = tuple(tuple(sum(c[i]*_BASIS[i][j] for i in keys)
                          for j in range(14)) for c in cols)
    cancel = all(m[0] == 0 and m[1] == 0 for m in moments[1:])
    return _Stats(keys,active,cols,moments,charges,cancel)


def _charges(stats):
    return b"".join(_bytes(x, 3) for x in stats.charges)


@lru_cache(maxsize=8)
def _listing(stats, active_only):
    result = bytearray()
    for i in (stats.active if active_only else stats.keys):
        result.extend(_bytes(i-128, 2, True))
        if not active_only:
            result.extend(_bytes(stats.cols[0][i], 2))
        # Two adjacent 20-bit two's-complement fields form a 5-byte pair.
        for j in (1,3):
            low = stats.cols[j][i] % 1048576
            high = stats.cols[j+1][i] % 1048576
            result.extend(_bytes(low + 1048576*high, 5))
    return bytes(result)


@lru_cache(maxsize=16)
def _moment_fields(stats, d, count_only):
    end = 1 if count_only else 5
    return b"".join(_bytes(stats.moments[i][j], _WIDTHS[int(i != 0)][j], True)
                    for i in range(end) for j in range(d+1))


def _projection(stats, d, policy):
    prices = b"".join(_bytes(_price(col, d, policy), 4) for col in stats.cols)
    return prices + _moment_fields(stats, d, False)


def _plain_tree(stats, d, policy):
    n = len(stats.keys)
    head = _bytes(n,2) + _charges(stats)
    listing = _listing(stats, False)
    if n <= 13:
        return head + listing
    first = head + _projection(stats, d, policy)
    _need(len(first) <= 512, "projection exceeds slot")
    return first.ljust(512, b"\0") + listing


def _mixed_root(stats, policy):
    n, u = len(stats.keys), len(stats.active)
    count = n
    if u == 0:
        mode, count, tail = 0, 0, b""
    elif n <= (35 if stats.cancel else 8):
        mode, tail = 1, _listing(stats, False)
    elif u <= (33 if stats.cancel else 4):
        mode, count = 3, u
        mass = _bytes(_price(stats.cols[0],13,"U"),4)
        tail = mass + _moment_fields(stats,13,True) + _listing(stats, True)
    else:
        mode, tail = 2, _projection(stats,13,policy)
    fields = _bytes(count,2) + _charges(stats) + tail
    _need(len(fields) <= 511, "mixed root exceeds slot")
    return fields.ljust(511,b"\0") + bytes([mode])


@lru_cache(maxsize=4)
def _bank(stats):
    tab = _common()[1]
    data = bytearray()
    radii = _charges(stats)
    for q in _TICKS:
        centers = tuple(tab[2048 + (i-128)*q] for i in stats.keys)
        for c in stats.cols:
            field = sum(c[i]*w for i,w in zip(stats.keys,centers))
            data.extend(_bytes(field, 47, True))
        data.extend(radii)
        data.extend(bytes(6))
    return bytes(data)


def verify(raw: bytes, tag: str, tree: bytes, table: bytes) -> bool:
    """Require canonical record bytes and padding. Return True or raise ValueError.

    For Mix, MixU, MixG and MixL the separate codec review covers tree slots
    2, 3 and 4, and ROM bytes starting at 30000. Those bytes are skipped here.
    """
    _need(type(tag) is str and tag in TAGS, "unknown method")
    for obj,size,name in ((raw,20480,"raw"), (tree,15872,"tree"), (table,_ROM,"ROM")):
        _need(type(obj) is bytes and len(obj) == size, "bad " + name + " type or length")
    mixed = tag in _MIX
    d = 13 if mixed else 0 if tag == "Tab32" else int(tag[1:])
    _table(d,mixed,table)
    stats = _summarize(raw)
    if mixed:
        _need(tree[:512] == _mixed_root(stats,_MIX[tag]), "mixed root, mode or padding")
        _need(tree[2048:] == bytes(15872-2048), "mixed tree tail padding")
    else:
        records = _bank(stats) if tag == "Tab32" else _plain_tree(stats,d,tag[0])
        _need(tree == records.ljust(15872,b"\0"), "root, detail, bank or padding")
    return True
