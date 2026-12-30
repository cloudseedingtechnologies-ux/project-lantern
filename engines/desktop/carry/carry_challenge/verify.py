"""Independent physical-row verifier for the Carry public example.

This code consumes generate(seed) and targets(name) only. Its interval
calculations use integers. A separate Decimal summation checks marked requests.
"""
from collections import Counter
from decimal import Decimal, localcontext
from functools import lru_cache
from hashlib import sha256
from itertools import accumulate
from math import factorial, isqrt
import os
from pathlib import Path
from platform import machine, python_implementation, python_version, system
from runpy import run_path
from struct import pack


SEED = b"public carry challenge v1"
GENERATOR = Path(__file__).with_name("generator.py")
REQUESTS = tuple((a, b) for a in range(-16, 17) for b in range(-16, 17)
                 if 1 <= abs(a)+abs(b) <= 16)
EXPECTED = {
    "carry": ((11, -2), 1572, 102, 1, 0),
    "pivot": ((-7, 9), 2048, 71, 1, 0),
    "hinge": ((9, -2), 1162, 75, 3, 3),
}
E, R, REPORT = 1 << 1024, 1 << 850, 10**200
DEGREE = 132
EMPTY = (0, 0, 0, 0, 0)


def ceildiv(a, b):
    return -((-a)//b)


@lru_cache(None)
def weight(t):
    # Evaluate the exact rational Taylor polynomial of exp(t/65536).
    # The remainder costs less than 1/E. Then square outward seven times.
    assert 0 <= t <= 4096
    if not t:
        return E, E
    a = b = 1
    for j in range(DEGREE, 0, -1):
        b *= j << 16
        a = b+t*a
    u = E*a//b
    v = u+2
    for _ in range(7):
        u, v = u*u//E, ceildiv(v*v, E)
    return u, v


def projection(rows, q):
    a, b = q
    table = {}
    for x, y, i, j, k, l in rows:
        w = table.setdefault(a*x+b*y, [0, 0, 0, 0, 0])
        w[0] += 1
        w[1] += i
        w[2] += j
        w[3] += k
        w[4] += l
    return table


def order(poly):
    assert any(poly)
    n = 0
    while sum(poly) == 0:
        poly = list(accumulate(poly))
        assert poly.pop() == 0
        n += 1
    return n


def square(lo, hi):
    assert lo <= hi
    a, b = lo*lo, hi*hi
    return (0 if lo <= 0 <= hi else min(a, b)), max(a, b)


def nearest(lo, hi):
    # Unit here is 2^-133. Adjacent BF16 spacings are powers of two in units.
    assert lo <= hi
    spacing = 1 << max(0, (abs(lo)//R).bit_length()-8)
    a = ((2*abs(lo)+R*spacing)//(2*R*spacing))*spacing
    assert a <= 1 << 133
    above = 1 << max(0, a.bit_length()-8)
    below = 1 << max(0, (a-1).bit_length()-8)
    k, prev, nxt = a, a-below, a+above
    if lo < 0:
        prev, k, nxt = -nxt, -k, -prev
    assert (prev+k)*R < 2*lo <= 2*hi < (nxt+k)*R
    return k, prev, nxt


def bounds(tab):
    if all(not any(bucket[1:]) for bucket in tab.values()):
        return None
    lo, hi = [0]*5, [0]*5
    start = min(tab)
    for t, vec in tab.items():
        a, b = weight(t-start)
        for j, v in enumerate(vec):
            lo[j] += v*(b if v < 0 else a)
            hi[j] += v*(a if v < 0 else b)
    assert 0 < lo[0] <= hi[0]
    result = []
    for x, y in zip(lo[1:], hi[1:]):
        p = (x*R << 126)//(hi[0] if x >= 0 else lo[0])
        q = ceildiv(y*R << 126, lo[0] if y >= 0 else hi[0])
        result.append((p, q))
    return tuple(result)


def metrics(components, vector):
    n0 = n1 = d0 = d1 = 0
    for (p, q), k in zip(components, vector):
        l, h = square(p, q)
        n0 += l
        n1 += h
        l, h = square(p-k*R, q-k*R)
        d0 += l
        d1 += h
    assert 0 < n0 <= n1
    return n0, n1, d0, d1


def verdict(table, marked):
    c = bounds(table)
    if c is None:
        assert not marked
        return "ZERO", (0,)*4, None
    cells = [nearest(*pair) for pair in c]
    k = tuple(t[0] for t in cells)
    n0, n1, d0, d1 = metrics(c, k)
    if 100*d1 <= n0:
        status = "YES"
    else:
        assert 100*d0 > n1
        status = "IMPOSSIBLE"
    if not marked:
        return status, k, None
    if status == "YES":
        # Every other vector differs in at least one lane. Even its best
        # possible one-lane alternative fails the Euclidean threshold.
        for i, (_, prev, nxt) in enumerate(cells):
            for u in (prev, nxt):
                _, v, e, _ = metrics(c, k[:i]+(u,)+k[i+1:])
                assert 100*e > v
    lower = isqrt(d0*REPORT**2//n1)-REPORT//10
    upper = isqrt(d1*REPORT**2//n0)+1-REPORT//10
    assert lower*upper > 0 and upper-lower <= 2
    assert (upper < 0) == (status == "YES")
    return status, k, (c, lower, upper)


@lru_cache(None)
def decimal_weight(t):
    return (Decimal(t)/512).exp()


def direct(rows, q, k, certificate):
    # Independent diagnostic. Sum the unshifted physical rows directly.
    c, lower, upper = certificate
    with localcontext() as ctx:
        ctx.prec = 330
        denom, num = Decimal(0), [Decimal(0)]*4
        for x, y, *values in rows:
            w = decimal_weight(q[0]*x+q[1]*y)
            denom += w
            for j, value in enumerate(values):
                num[j] += value*w
        r = [v*2**126/denom for v in num]
        assert all(lo <= z*R <= hi for z, (lo, hi) in zip(r, c))
        assert all(abs(z) < 16 for z in r) and tuple(round(z) for z in r) == k
        d = sum((z-w)**2 for z, w in zip(r, k))
        n = sum(z*z for z in r)
        offset = ((d/n).sqrt()-Decimal("0.1"))*REPORT
        assert lower <= offset <= upper


def absolute(pair):
    p, q = pair
    assert p*q > 0
    return (min(abs(p), abs(q)), max(abs(p), abs(q)))


def verify_geometry(tag, tabs, results):
    t0, t1 = tabs
    assert t0.keys() == t1.keys()
    x = range(min(t0), max(t0)+1)
    assert all(t0.get(i, EMPTY)[0] == t1.get(i, EMPTY)[0] for i in x)
    ss, vectors, certs = zip(*results)
    assert set(ss) == {"YES", "IMPOSSIBLE"}
    lanes = [[tuple(tab.get(i, EMPTY)[j] for i in x) for j in range(1, 5)]
             for tab in tabs]
    changes = [j for j in range(4) if lanes[0][j] != lanes[1][j]]
    _, _, multiplicity, size, switches = EXPECTED[tag]
    assert len(changes) == size
    for j in changes:
        assert order([u-v for u, v in zip(lanes[0][j], lanes[1][j])]) == multiplicity
    assert sum(a != b for a, b in zip(*vectors)) == switches
    if tag == "carry":
        for status, k, columns in zip(ss, vectors, lanes):
            assert sorted(map(abs, k)) == [1, 2, 2, 4]
            # The unperturbed signed projections lie exactly in a tangent plane.
            signs = [(1 if u > 0 else -1)*(-1 if abs(u) == 4 else 1) for u in k]
            normal = [sum(a*b for a, b in zip(signs, z)) for z in zip(*columns)]
            if status == "IMPOSSIBLE":
                assert not any(normal)
            else:
                assert order(normal) == 102
    if tag == "pivot":
        for (_, _, _), k, (c, _, _), columns in zip(results, vectors, certs, lanes):
            assert sorted(map(abs, k)) == [1, 1, 3, 3] and abs(k[changes[0]]) == 3
            i, j = sorted((p for p, n in enumerate(k) if abs(n) == 1),
                          key=lambda p: abs(c[p][0]))
            assert order([2*k[i]*a-k[j]*b for a, b in zip(columns[i], columns[j])]) == 96
    if tag == "hinge":
        edges = []
        for k, (c, _, _), columns in zip(vectors, certs, lanes):
            assert sorted(map(abs, k)) in ([0, 0, 0, 9], [1, 1, 1, 9])
            sign = [1 if c[j][0] > 0 else -1 for j in changes]
            values = [tuple(s*t for t in columns[j]) for s, j in zip(sign, changes)]
            assert values[0] == values[1] == values[2]
            for j in changes:
                a, b = absolute(c[j])
                assert (2*a-R)*(2*b-R) > 0
                edges.extend([abs(a-R//2), abs(b-R//2)])
        assert max(edges)*10**89 < 9*R
        return f" half-distance below {ceildiv(max(edges)*10**93, R)}e-93 units"
    return ""


def inspect(rows):
    assert type(rows) is tuple and len(rows) == 2048
    assert all(type(r) is tuple and len(r) == 6 and
               all(type(x) is int and -128 <= x <= 128 for x in r) for r in rows)
    return len({r[:2] for r in rows})


def display(lo, hi):
    shift = 0
    while max(abs(lo), abs(hi))*10**shift < 10000*REPORT:
        shift += 1
    return f"[{(lo*10**shift)//REPORT},{ceildiv(hi*10**shift, REPORT)}]e-{shift}"


def main():
    assert __debug__ and len(REQUESTS) == 544
    assert 2*E < (16**(DEGREE+1))*factorial(DEGREE+1)
    print(system(), machine(), python_implementation(), python_version(),
          "CPU", sorted(os.sched_getaffinity(0)), "nice", os.nice(0))
    print("generator.py", sha256(GENERATOR.read_bytes()).hexdigest(), "seed", repr(SEED))
    api = run_path(str(GENERATOR))
    records = tuple(api["generate"](SEED))
    assert len(records) == 6 and records == tuple(api["generate"](SEED))
    assert len(set(tag for tag, _, _ in records)) == 6
    digest = sha256()
    reference = sha256()
    for pos, (tag, (q, sites, degree, lane_count, _)) in enumerate(EXPECTED.items()):
        entries = records[2*pos:2*pos+2]
        pair = []
        target = (q, tuple(-t for t in q))
        for name, group, rows in entries:
            assert group == tag and inspect(rows) == sites
            assert api["targets"](name) == target
            for row in rows:
                digest.update(pack("<6h", *row))
            pair.append(rows)
        assert all(a[:2] == b[:2] for a, b in zip(*pair))
        assert sum(any(a[j] != b[j] for a, b in zip(*pair)) for j in range(2, 6)) == lane_count
        print(tag, "sites", sites, "difference order", degree)
        totals = [Counter(), Counter()]
        zero_queries = [set(), set()]
        signs = []
        for query in REQUESTS:
            marked = query in target
            tabs = [projection(rows, query) for rows in pair]
            results = [verdict(tab, marked) for tab in tabs]
            for m, (status, k, cert) in enumerate(results):
                totals[m][status] += 1
                if status == "ZERO":
                    zero_queries[m].add(query)
                if marked:
                    direct(pair[m], query, k, cert)
                reference.update(f"{entries[m][0]} {query} {status} {k}\n".encode("ascii"))
            if marked:
                note = verify_geometry(tag, tabs, results)
                signs.append(results[0][0])
                print("mark", query, *(f"{status} {k} {display(*c[1:])}"
                                       for status, k, c in results), end=note+"\n")
        assert len(signs) == 2 and (signs[0] == signs[1]) == (tag == "carry")
        zeros = {p for p in REQUESTS if (tag == "carry" and p[0] == p[1])
                 or (tag == "hinge" and p[0] == 0)}
        assert zero_queries == [zeros, zeros]
        for (name, _, _), stats in zip(entries, totals):
            print(name, "nonzero YES", stats["YES"], "exact zero", stats["ZERO"],
                  "IMPOSSIBLE", stats["IMPOSSIBLE"])
    print("row digest", digest.hexdigest())
    print("reference digest", reference.hexdigest())
    print("PASS 3264 public verdicts, 12 marked Decimal checks, 6 opposite pairs")


if __name__ == "__main__":
    main()
