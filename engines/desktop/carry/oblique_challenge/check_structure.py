"""Public structural checks only. No test of numerical responses or algorithms."""
from collections import Counter, defaultdict
from hashlib import sha256
import importlib.util
from math import factorial, gcd
import os
from pathlib import Path
import sys

SEED = b"public-geometry-test-only/v1"
PATH = Path(__file__).resolve().with_name("generator.py")
spec = importlib.util.spec_from_file_location("oblique_public", PATH)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def static_checks():
    """Check the finite geometry and the rational margins used in design.md."""
    def projection(q, u):
        return abs(q[0]*u[0]+q[1]*u[1])
    for u in g._U:
        near = [q for q in g._Q if projection(q, u) == 1]
        assert near and len(g._Q) == 240
        for v in g._U:
            if max(map(abs, u+v)) <= 5 and u[0]*v[1] != u[1]*v[0]:
                assert any(projection(q, v) for q in near)
                assert sum(bool(projection(q, u) and projection(q, v))
                           for q in g._Q) >= 10
    for copies in (1, 2):
        # Independent dense convolution versus sparse stencil construction.
        p = [1]
        for d in range(1, 19):
            k = (d-1)//copies+1
            p = [x-y for x, y in zip(p+[0]*k, [0]*k+p)]
            got = g._shape((1, -1), g._steps(d, copies))
            assert got == tuple((i, -i, c) for i, c in enumerate(p) if c)
    assert 24*factorial(8)**2 > 5*13*2**29
    assert 13*32*factorial(8)**2*10**37 < 2*2**162
    assert 2*3*4096*factorial(7)**2*8*factorial(9)*2**164 < 2**225


def hull(points):
    """Extreme vertices only, using an integer monotone chain."""
    def half(seq):
        v = []
        for x, y in seq:
            while len(v) >= 2:
                a, b = v[-2]
                c, d = v[-1]
                if (c-a)*(y-b) > (d-b)*(x-a):
                    break
                v.pop()
            v.append((x, y))
        return v[:-1]
    p = sorted(points)
    return half(p) + half(reversed(p))


def check_mesh(active, qs, tiny):
    # Infer the primitive axes and degrees from raw key geometry alone.
    corners = hull(active)
    assert len(corners) == 4
    a, b = qs[0]
    if tiny:
        assert abs(a)+abs(b) <= 5
    spans = []
    for (x, y), (z, t) in zip(corners, corners[1:]+corners[:1]):
        d = gcd(z-x, t-y)
        spans.append(d)
        assert abs(a*(z-x) + b*(t-y)) == d
        assert all(c*(z-x) + e*(t-y) != 0 for c, e in qs)
        assert all(24 <= abs(v) <= 32 if tiny else 1 <= abs(v) <= 3
                   for v in active[x, y])
    expected = {625: [36]*4} if tiny else {1568: [45, 45, 56, 56],
                                          1920: [45, 45, 64, 64]}
    assert sorted(spans) == expected[len(active)]


def digest_and_check():
    seen, families, counts = set(), Counter(), []
    zero, below, feasible = set(), set(), set()
    h = sha256()
    for name, family, rows, qs in g.generate(SEED):
        assert name not in seen and name.isascii()
        assert family.isascii() and family.replace("_", "").isalpha()
        assert name == f"b{families[family]:02d}_{family}"
        seen.add(name)
        families[family] += 1
        assert type(rows) is tuple and len(rows) == 2048
        assert type(qs) is tuple and len(qs) == len(set(qs)) == 4
        for q in qs:
            assert type(q) is tuple and len(q) == 2
            assert all(type(t) is int and t for t in q)
            assert 1 <= sum(map(abs, q)) <= 16
            assert tuple(-t for t in q) not in qs
        accum = defaultdict(lambda: [0]*4)
        for row in rows:
            assert type(row) is tuple and len(row) == 6
            assert all(type(t) is int and -128 <= t <= 128 for t in row)
            v = accum[row[:2]]
            for j, c in enumerate(row[2:]):
                v[j] += c
        active = {k: v for k, v in accum.items() if any(v)}
        assert len(active) > 550
        counts.append(len(active))
        if family == "strong_field":
            assert all(row[2] >= 48 for row in rows)
        if family == "projected_zero":
            zero.update((name, q) for q in qs)
        if family == "below_floor":
            check_mesh(active, qs, False)
            below.add((name, qs[0]))
        if family == "tiny_feasible":
            check_mesh(active, qs, True)
            feasible.add((name, qs[0]))
        h.update((repr((name, family, rows, qs))+"\n").encode("ascii"))
    assert len(seen) == 128 and len(families) == 16
    assert families == Counter({k: 8 for k in g.FAMILIES})
    assert len(zero) == 32 and len(below) == len(feasible) == 8
    for label, expected in [(g.ZERO_REQUESTS, zero), (g.BELOW_FLOOR, below),
                            (g.TINY_FEASIBLE, feasible)]:
        assert type(label) is frozenset and label == expected
    return h.hexdigest(), min(counts), max(counts)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("structural checks require assertions")
    print(sys.version.split()[0], "CPU affinity", sorted(os.sched_getaffinity(0)))
    static_checks()
    a = digest_and_check()
    assert a[0] == "c14fd0fb2f21d709b7419c8812748b5dfb24118147fb396fe96e0357f83fd8b4"
    assert digest_and_check() == a
    print("PASS 2 identical public traversals, 128 cases, 512 requests per traversal")
    print("aggregated active-key range", a[1], a[2])
    print("public geometry SHA-256", a[0])
