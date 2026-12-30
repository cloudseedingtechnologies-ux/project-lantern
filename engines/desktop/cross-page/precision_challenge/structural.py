"""Exact interval checks of predeclared requests on one public seed."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from math import factorial, isqrt
from pathlib import Path
import os
import platform
from runpy import run_path

PATH = Path(__file__).resolve().parent / "generator.py"
PIN = "29313029decbc1d469cc93cc7eaecf108a38061d26c69c7cfb19d8f3cf683a41"
SEED = b"public precision structural v1"
EXP_SCALE, UNIT, DISPLAY = 1 << 352, 1 << 200, 10**34


@lru_cache(None)
def exponential(d):
    # Shift all physical dot products by their minimum at the chosen query.
    assert 0 <= d <= 256 and 2*EXP_SCALE < (1 << 81)*factorial(81)
    num, den, lo = EXP_SCALE, 1, EXP_SCALE
    for i in range(1, 81):
        num *= d
        den *= 512*i
        lo += num//den
    return lo, lo+81


def square(lo, hi):
    assert lo <= hi
    return (0 if lo <= 0 <= hi else min(lo*lo, hi*hi), max(lo*lo, hi*hi))


def certify(rows, query):
    a, b = query
    origin = min(x*a+y*b for x, y, *_ in rows)
    den_lo = den_hi = 0
    num_lo, num_hi = [0]*4, [0]*4
    for x, y, *v in rows:
        lower, upper = exponential(x*a+y*b-origin)
        den_lo += lower
        den_hi += upper
        for j, c in enumerate(v):
            num_lo[j] += c*(lower if c >= 0 else upper)
            num_hi[j] += c*(upper if c >= 0 else lower)
    assert 0 < den_lo <= den_hi
    norm_lo = norm_hi = err_lo = err_hi = 0
    for lower, upper in zip(num_lo, num_hi):
        low = (lower*UNIT << 126)//(den_hi if lower >= 0 else den_lo)
        high = -((-upper*UNIT << 126)//(den_lo if upper >= 0 else den_hi))
        k = (low+UNIT//2)//UNIT
        assert abs(k) < 127 and (2*k-1)*UNIT < 2*low <= 2*high < (2*k+1)*UNIT
        r, s = square(low, high)
        norm_lo += r
        norm_hi += s
        r, s = square(low-k*UNIT, high-k*UNIT)
        err_lo += r
        err_hi += s
    assert norm_lo > 0
    lo = isqrt(err_lo*DISPLAY**2//norm_hi)-DISPLAY//10
    hi = isqrt(err_hi*DISPLAY**2//norm_lo)+1-DISPLAY//10
    assert lo <= hi and lo*hi > 0 and max(abs(lo), abs(hi))*10**13 < DISPLAY
    return lo, hi


def geometry(rows, family):
    if family == "ascent":
        assert len({x-y for x, y, *_ in rows}) == 1
    elif family == "descent":
        assert len({x+y for x, y, *_ in rows}) == 1
    else:
        # Verify counts are layered while signed sums really change by layer.
        layers = defaultdict(lambda: defaultdict(lambda: [0]*5))
        for x, y, *v in rows:
            t, h = (x, y) if family == "fan" else (y, -x)
            site = layers[h][t]
            for j, c in enumerate([1]+v):
                site[j] += c
        assert len(layers) == (8 if family == "fan" else 4)
        counts = {tuple(sorted((x, s[0]) for x, s in sites.items()))
                  for sites in layers.values()}
        assert len(counts) == 1 and len(next(iter(counts))) > 1
        first = next(iter(layers.values()))
        assert any(sites != first for sites in layers.values())


def main():
    if not __debug__:
        raise RuntimeError("assertions required")
    assert sha256(PATH.read_bytes()).hexdigest() == PIN
    generate = run_path(str(PATH))["generate"]
    fixture = list(generate(SEED))
    assert len(fixture) == 8 and len({s[0] for s in fixture}) == 8
    assert fixture == list(generate(SEED))
    queries = [(a, b) for a in range(-16, 17) for b in range(-16, 17)
               if 0 < abs(a)+abs(b) <= 16]
    planned = {
        "ascent": [(a, b) for a, b in queries if a+b == 1],
        "descent": [(a, b) for a, b in queries if a-b == 1],
        "fan": [(1, b) for b in range(-3, 4)],
        "tilt": [(a, 1) for a in (6, 1, -5)],
    }
    assert len(queries) == 544 and all(q in queries for qs in planned.values() for q in qs)
    print(platform.system(), platform.python_implementation(), platform.python_version(),
          "CPUs", sorted(os.sched_getaffinity(0)))
    print("SHA-256", PIN)
    print("seed", repr(SEED))
    print("offset interval endpoints in units of 1e-34, joint over planned queries")
    tally = defaultdict(list)
    for name, family, rows in fixture:
        assert type(rows) is tuple and len(rows) == 2048
        assert all(type(row) is tuple and len(row) == 6 and
                   all(type(c) is int and -128 <= c <= 128 for c in row)
                   for row in rows)
        geometry(rows, family)
        intervals = [certify(rows, q) for q in planned[family]]
        lo = min(pair[0] for pair in intervals)
        hi = max(pair[1] for pair in intervals)
        assert lo*hi > 0
        tally[family].append(hi < 0)
        print(name, len(intervals), "feasible" if hi < 0 else "infeasible", lo, hi)
    assert all(sorted(tally[name]) == [False, True] for name in planned)
    print("PASS replay, bounds, geometry and", 2*sum(map(len, planned.values())),
          "strict designated threshold checks")


if __name__ == "__main__":
    main()
