"""Public-seed checks. Run taskset -c 2 python3 -IBS structural.py"""
from collections import Counter, defaultdict
from fractions import Fraction as F
from importlib.util import module_from_spec, spec_from_file_location
import hashlib
from math import comb
import os
from pathlib import Path
import re
import sys

assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site
assert os.sched_getaffinity(0) == {2}
src = Path(__file__).with_name("generator.py")
spec = spec_from_file_location("challenge", src)
generator = module_from_spec(spec)
spec.loader.exec_module(generator)
SEED = b"public structural test only v1"

ORDER = {
    "scatter": 0, "nearby": 1, "projection": 1, "tiny": 16,
    "lip_in": 13, "lip_out": 13, "plain": 37, "split": 37,
    "weave": 20, "crossing": 20, "rational": 14, "forty": 40,
}


def key_sums(rows):
    d = defaultdict(lambda: [0]*5)
    for x, y, *v in rows:
        g = d[x, y]
        g[0] += 1
        for j, a in enumerate(v):
            g[j+1] += a
    return d


def projected_order(rows, q):
    a, b = q
    d = defaultdict(lambda: [0]*4)
    for x, y, *v in rows:
        g = d[a*x+b*y]
        for j, c in enumerate(v):
            g[j] += c
    v = [(i, g) for i, g in d.items() if any(g)]
    if not v:
        return None
    for m in range(41):
        sums = [0]*4
        for i, g in v:
            w = i**m
            for j, c in enumerate(g):
                sums[j] += w*c
        if any(sums):
            return m
    raise AssertionError("higher order than declared")


def exp_bounds(t):
    # Rational Taylor interval. Reciprocal for negative t avoids alternating tails.
    if t < 0:
        l, u = exp_bounds(-t)
        return 1/u, 1/l
    assert 0 <= t <= 1
    total = term = F(1)
    for i in range(1, 17):
        term *= t/i
        total += term
    return total, total + term*t/17/(1-t/18)


def edge_interval(count):
    low, high = exp_bounds(F(1, 512))
    # Bounds in units of 2**-133. Multiplicities follow directly from coefficients.
    mult = [1, 1, 1, 2, 4, 7, 7, 5]
    keys = Counter({50: 1992-count, 51: count})
    for i, n in enumerate(mult):
        keys[i-8] = keys[8-i] = n
    d = [sum(c*exp_bounds(F(j,512))[side] for j,c in keys.items()) for side in (0,1)]
    out = []
    for side, x in enumerate((low, high)):
        numerator = exp_bounds(F(-8,512))[side] * (x-1)**12 * (x**4-1)
        out.append(numerator * 2**126 / d[1-side])
    return out


def check_control_coefficients(rows, q, tiny):
    # Binomial identity independent of the generator's repeated shifts.
    d = defaultdict(lambda: [0]*4)
    for x, y, *v in rows:
        g = d[q[0]*x+q[1]*y]
        for j, c in enumerate(v):
            g[j] += c
    lead = d[-8]
    assert sum(map(abs, lead)) == 1
    for k in range(-128, 129):
        i = k+8
        if tiny:
            coeff = comb(16, i) if 0 <= i <= 16 else 0
        else:
            coeff = (comb(12, i) if 0 <= i <= 12 else 0) - (comb(12, i-4) if 4 <= i <= 16 else 0)
        if i % 2:
            coeff = -coeff
        assert d[k] == [c*coeff for c in lead]


def check_edges():
    lin, uin = edge_interval(214)
    lout, uout = edge_interval(215)
    assert F(9090902,10**7) < lout <= uout < F(10,11) < lin <= uin < F(9090912,10**7)
    for a in (1, 2):
        t = F(a,512)
        # (exp(t)-1)^16 e^(-8t) <= (e^t-1)^16. D >= 2048 exp(-128 t).
        assert (exp_bounds(t)[1]-1)**16 * 2**126 / (2048*exp_bounds(-128*t)[0]) < F(10,11)


def check():
    counts = Counter()
    seen, zeros, below, digests = set(), set(), set(), []
    for i, item in enumerate(generator.generate(SEED)):
        name, family, rows, qs = item
        assert re.fullmatch("[a-z]+(?:_[a-z]+)*", family)
        assert name == f"z{i//12:02d}_{family}" and name not in seen
        seen.add(name)
        counts[family] += 1
        digests.append(hashlib.sha256(repr(item).encode("ascii")).digest())
        assert type(rows) is tuple and len(rows) == 2048
        assert all(type(row) is tuple and len(row)==6 and
                   all(type(z) is int and -128 <= z <= 128 for z in row) for row in rows)
        assert type(qs) is tuple and len(qs) == len(set(qs)) == 4
        for j, q in enumerate(qs):
            assert type(q) is tuple and len(q)==2 and all(type(c) is int for c in q)
            assert 1 <= sum(map(abs,q)) <= 16
            order = projected_order(rows, q)
            if order is None:
                assert (family=="projection" and j<2) or (family=="weave" and j==0)
                zeros.add((name,q))
            else:
                assert order == ORDER[family], (name,q,order)
            if (family=="lip_out" and j==0) or (family=="tiny" and j<2):
                below.add((name,q))
        if family=="plain":
            original = key_sums(rows), qs
        if family=="split":
            assert original == (key_sums(rows), qs)
        if family=="lip_in":
            lip = Counter(rows), qs
        if family=="lip_out":
            assert lip[1] == qs
            before = list((lip[0]-Counter(rows)).elements())
            after = list((Counter(rows)-lip[0]).elements())
            assert len(before)==len(after)==1
            assert before[0][2:]==after[0][2:]==(0,)*4
            assert sum(abs(a-b) for a,b in zip(before[0],after[0]))==1
        if family in {"lip_in", "lip_out", "tiny"}:
            check_control_coefficients(rows, qs[0], family == "tiny")
        if family in {"lip_in", "lip_out"}:
            a,b=qs[0]
            d=Counter(a*x+b*y for x,y,*v in rows)
            assert d[51]==214+int(family=="lip_out") and d[50]+d[51]==1992
            assert [d[j] for j in range(-8,9)]==[1,1,1,2,4,7,7,5,0,5,7,7,4,2,1,1,1]
    assert counts==Counter({k:8 for k in ORDER}) and len(seen)==96
    assert type(generator.ZERO_REQUESTS) is type(generator.BELOW_FLOOR) is frozenset
    assert generator.ZERO_REQUESTS == zeros and generator.BELOW_FLOOR == below
    assert len(zeros)==24 and len(below)==24 and not zeros & below
    assert digests == [hashlib.sha256(repr(item).encode("ascii")).digest()
                       for item in generator.generate(SEED)]
    check_edges()
    print("PASS public structural checks and replay, 96 cases, 384 requests")
    print(hashlib.sha256(src.read_bytes()).hexdigest())


if __name__ == "__main__":
    check()
