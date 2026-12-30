"""Independent checks from physical rows. Uses no recipes, packet data or reader."""
from collections import Counter
from decimal import Context, Decimal, localcontext
from functools import lru_cache
from hashlib import sha256
from itertools import accumulate
from math import isqrt
import os
from pathlib import Path
from platform import python_version, python_implementation, system
from runpy import run_path
from struct import pack


PUBLIC = b"public halo challenge v1"
PATH = Path(__file__).with_name("generator.py")
GRID = {(a, b) for a in range(-16, 17) for b in range(-16, 17)
        if 1 <= abs(a)+abs(b) <= 16}
EXPECTED = {
    "sieve": {(a, b) for a, b in GRID if abs(a) == 1 and b % 4 != 0},
    "orbit": {(s*a, s*b) for s in (-1, 1) for a, b in
              ((1, -3), (1, 2), (2, -3), (2, 1), (3, -2), (3, -1))},
    "ballast": {(-5, 11), (5, -11)},
    "prism": {(9, 7), (-9, -7)},
    "zenith": {(15, 1), (-15, -1)},
}
ORDERS = {"sieve": 35, "orbit": 37, "ballast": 37, "prism": 59, "zenith": 87}
LIMITS = {"sieve": (4, 35), "orbit": (2, 24), "ballast": (2, 73),
          "prism": (2, 72), "zenith": (4, 111)}
Q, R, PRINT = 1 << 810, 1 << 590, 10**148


def ceildiv(u, v):
    return -((-u)//v)


def exp_bounds():
    # A/d is the exact degree-64 Taylor polynomial at 1/512.
    # The omitted tail is bounded by twice its first term.
    A = d = 1
    for j in range(1, 65):
        A = A*(512*j)+1
        d *= 512*j
    k = 512*65
    lo, hi = A*Q//d, ceildiv((A*k+2)*Q, d*k)
    assert Q < lo < hi <= lo+2
    out = [(Q, Q)]
    for _ in range(4096):
        u, v = out[-1]
        out.append((u*lo//Q, ceildiv(v*hi, Q)))
    return out


EXP = exp_bounds()


def buckets(rows, q):
    a, b = q
    out = {}
    for x, y, u, v, w, h in rows:
        s = out.setdefault(a*x+b*y, [0, 0, 0, 0, 0])
        s[0] += 1
        s[1] += u
        s[2] += v
        s[3] += w
        s[4] += h
    return out


def zero_projection(tab):
    return all(not any(s[1:]) for s in tab.values())


def squared(x, y):
    return (0 if x <= 0 <= y else min(x*x, y*y)), max(x*x, y*y)


def certify(tab):
    lo, hi = [0]*5, [0]*5
    start = min(tab)
    for t, sums in tab.items():
        w, z = EXP[t-start]
        for j, v in enumerate(sums):
            lo[j] += v*(w if v >= 0 else z)
            hi[j] += v*(z if v >= 0 else w)
    assert 0 < lo[0] <= hi[0]
    closest = []
    edge = []
    n0 = n1 = e0 = e1 = 0
    for i in range(1, 5):
        x = (lo[i]*R << 126)//(hi[0] if lo[i] >= 0 else lo[0])
        y = ceildiv(hi[i]*R << 126, lo[0] if hi[i] >= 0 else hi[0])
        k = (2*x+R)//(2*R)
        assert abs(k) < 127 and (2*k-1)*R < 2*x <= 2*y < (2*k+1)*R
        closest.append(k)
        a, b = squared(x, y)
        n0 += a
        n1 += b
        u, v = x-k*R, y-k*R
        a, b = squared(u, v)
        e0 += a
        e1 += b
        edge.append(R//2-(0 if u <= 0 <= v else min(abs(u), abs(v))))
    assert 0 < n0 <= n1
    L = isqrt(e0*PRINT**2//n1)-PRINT//10
    H = isqrt(e1*PRINT**2//n0)+1-PRINT//10
    assert L <= H and L*H > 0
    return L, H, tuple(closest), tuple(edge)


def difference_order(tabs):
    # Divide each nonzero projected coefficient difference by (1-Z)
    # as long as the division is exact. No exponential evaluation is used.
    left, right = tabs
    sites = left.keys() | right.keys()
    zero = (0, 0, 0, 0, 0)
    diffs = []
    for j in range(5):
        p = [left.get(t, zero)[j]-right.get(t, zero)[j]
             for t in range(min(sites), max(sites)+1)]
        if not any(p):
            continue
        order = 0
        while sum(p) == 0:
            p = list(accumulate(p))
            assert p.pop() == 0
            order += 1
        diffs.append(order)
    return min(diffs)


def inspect(rows):
    assert type(rows) is tuple and len(rows) == 2048
    assert all(type(row) is tuple and len(row) == 6 and
               all(type(x) is int and -128 <= x <= 128 for x in row) for row in rows)
    out = {}
    for row in rows:
        s = out.setdefault(row[:2], [0]*5)
        for i, x in enumerate((1,)+row[2:]):
            s[i] += x
    return out


def controls(family, pair, sites):
    assert sites[0].keys() == sites[1].keys() and len(sites[0]) > 257
    if family == "ballast":
        assert all(site[1:] == sites[1][k][1:] for k, site in sites[0].items())
        assert sites[0] != sites[1]
        return "all signed sums equal at every key"
    assert all(site[0] == sites[1][k][0] for k, site in sites[0].items())
    if family == "sieve":
        roots = {q for q in GRID if q[0] and q[1] in
                 {q[0]*i for i in (-12, -8, -4, 0, 4, 8, 12)}}
        assert len(roots) == 52
        for q in roots:
            assert buckets(pair[0], q) == buckets(pair[1], q)
        for rows in pair:
            assert zero_projection(buckets(rows, (0, 1)))
        return "52 identical projections, 32 additional exact zeros"
    if family == "orbit":
        center = max(sites[0], key=lambda k: sites[0][k][0])
        x, y = center
        for rows in pair:
            cloud = [r for r in rows if r[0] != x and r[1] != y and r[0]-x != r[1]-y]
            assert len(cloud) == 432
            counts = []
            for a, b in sorted(EXPECTED[family]):
                assert zero_projection(buckets(cloud, (a, b)))
                counts.append(Counter(a*(r[0]-x)+b*(r[1]-y) for r in rows))
            assert all(row == counts[0] for row in counts)
        return "identical centered counts, 432 off-axis rows cancel in each direction"
    if family == "zenith":
        for rows in pair:
            assert all(zero_projection(buckets(rows, q)) for q in ((0, 1), (1, 0)))
        return "64 exact zeros on the axes"
    return "three nearest words change"


@lru_cache(None)
def direct_exp(t):
    return (Decimal(t)/512).exp()


def crosscheck(rows, query, answer):
    # A second, approximate path from physical rows without projection buckets.
    # The integer enclosure above supplies the certificate.
    with localcontext(Context(prec=225)):
        a, b = query
        D = Decimal(0)
        N = [Decimal(0)]*4
        for x, y, *values in rows:
            w = direct_exp(a*x+b*y)
            D += w
            for j, v in enumerate(values):
                N[j] += v*w
        r = [x*2**126/D for x in N]
        k = tuple(round(x) for x in r)
        excess = sum((x-y)**2 for x, y in zip(r, k))/sum(x*x for x in r)
        delta = (excess.sqrt()-Decimal("0.1"))*PRINT
        assert k == answer[2] and answer[0] <= delta <= answer[1]


def sci(n, scale, upper=True):
    # Round outwards to three significant digits using integer arithmetic.
    shift = 2
    while n*10**shift < 100*scale:
        shift += 1
    v = ceildiv(n*10**shift, scale) if upper else n*10**shift//scale
    if v == 1000:
        v, shift = 100, shift-1
    return f"{v//100}.{v%100:02d}e-{shift-2}"


def main():
    assert __debug__ and len(GRID) == 544
    print(system(), python_implementation(), python_version(), "CPU", sorted(os.sched_getaffinity(0)))
    print("generator.py", sha256(PATH.read_bytes()).hexdigest(), "seed", repr(PUBLIC))
    api = run_path(str(PATH))
    data = list(api["generate"](PUBLIC))
    assert len(data) == len({name for name, _, _ in data}) == 10
    assert data == list(api["generate"](PUBLIC))
    total = 0
    row_digest = sha256()
    for j, (family, targets) in enumerate(EXPECTED.items()):
        records = data[2*j:2*j+2]
        sites, pair = [], []
        for name, tag, rows in records:
            assert tag == family
            q = api["targets"](name)
            assert type(q) is tuple and len(q) == len(targets) and set(q) == targets <= GRID
            sites.append(inspect(rows))
            for row in rows:
                row_digest.update(pack("<6h", *row))
            pair.append(rows)
        note = controls(family, pair, sites)
        feasible = [0, 0]
        margins, edges, signs = [], [], {}
        for q in sorted(targets):
            tabs = [buckets(rows, q) for rows in pair]
            order = difference_order(tabs)
            assert order == ORDERS[family], (q, order)
            answers = [certify(tab) for tab in tabs]
            assert answers[0][0]*answers[1][0] < 0, (q, answers)
            signs[q] = answers[0][0] > 0
            for rows, answer in zip(pair, answers):
                crosscheck(rows, q, answer)
            changes = [i for i, (u, v) in enumerate(zip(answers[0][2], answers[1][2])) if u != v]
            assert len(changes) == (3 if family == "prism" else 0)
            for m, (a, b, k, edge) in enumerate(answers):
                feasible[m] += b < 0
                margins.extend([abs(a), abs(b)])
                edges.extend(edge[i] for i in changes)
            total += 1
        assert all(signs[a, b] != signs[-a, -b] for a, b in targets)
        if family == "sieve":
            for a in (-1, 1):
                line = [signs[a, b] for b in range(-15, 16) if (a, b) in targets]
                assert sum(x != y for x, y in zip(line, line[1:])) == 7
        if edges:
            assert max(edges)*10**71 < 2*R
        bound, places = LIMITS[family]
        assert max(margins)*10**places < bound*PRINT
        print(family, "sites", len(sites[0]), "targets", len(targets), "feasible", feasible,
              "order", ORDERS[family], "absolute offset", sci(min(margins), PRINT, False),
              "to", sci(max(margins), PRINT))
        print(note, *(["half_distance_upper", sci(max(edges), R)] if edges else []))
    print("public rows SHA-256", row_digest.hexdigest())
    print("PASS", total, "opposite pairs,", 2*total, "nearest vectors, signs and decimal cross-checks")


if __name__ == "__main__":
    main()
