"""Exact public certificate of BF16 optimal errors on the prescribed bands."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from math import factorial, isqrt
import os
from pathlib import Path
import platform
from runpy import run_path

FILE = Path(__file__).resolve().parent / "generator.py"
PIN = "bacfa45ce8fcf148275bedf21d2f2f0887e255b7b1a7b942e52adbe5ed8ff92d"
SEED = b"public band structural v1"
S = 1 << 352
Y = 1 << 200
OUT = 10**32


@lru_cache(None)
def weight(d):
    # Floor each Taylor term separately at a shared binary scale.
    assert 0 <= d <= 4096
    assert 2*S*8**221 < factorial(221)
    lo, num, den = S, S, 1
    for i in range(1, 221):
        num *= d
        den *= 512*i
        lo += num//den
    return lo, lo+221


def squares(lo, hi):
    return (0 if lo <= 0 <= hi else min(lo*lo, hi*hi)), max(lo*lo, hi*hi)


def certify(field, q):
    a, b = q
    ref = min(a*x+b*y for x, y in field)
    d0 = d1 = 0
    n0, n1 = [0]*4, [0]*4
    for (x, y), (n, *v) in field.items():
        lo, hi = weight(a*x+b*y-ref)
        d0 += n*lo
        d1 += n*hi
        for i, c in enumerate(v):
            n0[i] += c*(lo if c >= 0 else hi)
            n1[i] += c*(hi if c >= 0 else lo)
    assert 0 < d0 <= d1
    norm0 = norm1 = error0 = error1 = 0
    for p, r in zip(n0, n1):
        lower = (p*Y << 126)//(d1 if p >= 0 else d0)
        upper = -((-r*Y << 126)//(d0 if r >= 0 else d1))
        k = (lower+Y//2)//Y
        assert abs(k) < 127
        assert (2*k-1)*Y < 2*lower <= 2*upper < (2*k+1)*Y
        e, f = squares(lower, upper)
        norm0 += e
        norm1 += f
        e, f = squares(lower-k*Y, upper-k*Y)
        error0 += e
        error1 += f
    assert 0 < norm0 <= norm1
    lo = isqrt(error0*OUT**2//norm1)-OUT//10
    hi = isqrt(error1*OUT**2//norm0)+1-OUT//10
    assert lo <= hi and lo*hi > 0
    assert max(abs(lo), abs(hi))*10**13 < OUT
    return lo, hi


def read_field(rows, family):
    assert type(rows) is tuple and len(rows) == 2048
    totals = defaultdict(lambda: [0]*5)
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(type(v) is int and -128 <= v <= 128 for v in row)
        site = totals[row[:2]]
        for j, c in enumerate((1,)+row[2:]):
            site[j] += c
    axis = 1 if family == "cross" else 0
    layers = Counter(row[axis] for row in rows)
    assert sorted(layers.values()) == [1024, 1024]
    counts = []
    for h in layers:
        pts = {p[1-axis]: n for p, (n, *_) in totals.items() if p[axis] == h}
        counts.append({x-min(pts): n for x, n in pts.items()})
    assert len(counts[0]) > 1 and counts[0] != counts[1]
    return totals


def main():
    if not __debug__:
        raise RuntimeError("assertions required")
    assert sha256(FILE.read_bytes()).hexdigest() == PIN
    generate = run_path(str(FILE))["generate"]
    data = list(generate(SEED))
    assert len(data) == 4 and len({r[0] for r in data}) == 4
    assert data == list(generate(SEED))
    grid = [(x, y) for x in range(-16, 17) for y in range(-16, 17)
            if 0 < abs(x)+abs(y) <= 16]
    assert len(grid) == 544
    print(platform.system(), platform.python_implementation(), platform.python_version(),
          "CPUs", sorted(os.sched_getaffinity(0)))
    print("generator.py SHA-256", PIN)
    print("seed", repr(SEED))
    print("absolute offset intervals in integer multiples of 1e-32")
    total = 0
    for i, family in enumerate(("cross", "parallel")):
        planned = [q for q in grid if abs(q[i]) == 1]
        assert len(planned) == 62
        outcomes = []
        for name, label, rows in data[2*i:2*i+2]:
            assert label == family
            field = read_field(rows, family)
            bounds = [certify(field, q) for q in planned]
            verdicts = [hi < 0 for lo, hi in bounds]
            outcomes.append(verdicts)
            lower = min(min(abs(lo), abs(hi)) for lo, hi in bounds)
            upper = max(max(abs(lo), abs(hi)) for lo, hi in bounds)
            print(name, "sites", len(field), "feasible", sum(verdicts),
                  "infeasible", len(verdicts)-sum(verdicts), "range", lower, upper)
            total += len(verdicts)
        assert all(a != b for a, b in zip(*outcomes))
    print("PASS replay, bounds, two distinct layers, exact strict offsets",
          total, "and opposite paired signs for all", total//2, "designated comparisons")


if __name__ == "__main__":
    main()
