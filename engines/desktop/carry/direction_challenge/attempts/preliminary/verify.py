"""Public row-level test of the designated queries, separate from synthesis."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import factorial, isqrt
from pathlib import Path
from platform import python_version
from runpy import run_path
import os

PUBLIC = b"public direction controls v1"
PATH = Path(__file__).with_name("generator.py")
Q, U, PRINT = 1 << 590, 1 << 410, 10**117
WIDTHS = {"arc": 62, "echo": 62, "twin": 4, "slant": 32, "tangent": 2}


@lru_cache(None)
def exponential(t):
    assert 0 <= t <= 4096
    p = total = Q
    for j in range(1, 257):
        p = p*t//(j*512)
        if p == 0:
            break
        total += p
    return total, total+256*3**8+1


def square(a, b):
    return 0 if a <= 0 <= b else min(a*a, b*b), max(a*a, b*b)


def check(rows, query):
    a, b = query
    # Group only by the literal projection for this query.
    columns = {}
    for x, y, s, t, u, v in rows:
        w = columns.setdefault(a*x+b*y, [0]*5)
        w[0] += 1
        w[1] += s
        w[2] += t
        w[3] += u
        w[4] += v
    anchor = min(columns)
    lo, hi = [0]*5, [0]*5
    for d, sums in columns.items():
        p, q = exponential(d-anchor)
        for j, t in enumerate(sums):
            lo[j] += t*(p if t >= 0 else q)
            hi[j] += t*(q if t >= 0 else p)
    assert 0 < lo[0] <= hi[0]
    norm_lo = norm_hi = err_lo = err_hi = 0
    nearest = []
    for a, b in zip(lo[1:], hi[1:]):
        x = (a*U << 126)//(hi[0] if a >= 0 else lo[0])
        y = -((-b*U << 126)//(lo[0] if b >= 0 else hi[0]))
        k = (2*x+U)//(2*U)
        assert abs(k) < 127
        assert (2*k-1)*U < 2*x <= 2*y < (2*k+1)*U
        nearest.append(k)
        L, H = square(x, y)
        norm_lo += L
        norm_hi += H
        L, H = square(x-k*U, y-k*U)
        err_lo += L
        err_hi += H
    assert 0 < norm_lo <= norm_hi
    left = isqrt(err_lo*PRINT**2//norm_hi)-PRINT//10
    right = isqrt(err_hi*PRINT**2//norm_lo)+1-PRINT//10
    assert left <= right and left*right > 0
    return left, right, tuple(nearest)


def inspect(rows):
    assert type(rows) is tuple and len(rows) == 2048
    assert all(type(r) is tuple and len(r) == 6 and
               all(type(v) is int and abs(v) <= 128 for v in r) for r in rows)
    keys = Counter((r[0], r[1]) for r in rows)
    # Each lattice line has at most 257 distinct sites in this box.
    assert len(keys) >= 408
    return keys


def main():
    assert __debug__ and 2*8**257*Q < factorial(257)
    code = run_path(str(PATH))
    data = list(code["generate"](PUBLIC))
    assert data == list(code["generate"](PUBLIC))
    assert len(data) == len({name for name, _, _ in data}) == 10
    print("Linux CPython", python_version(), "CPUs", sorted(os.sched_getaffinity(0)))
    print("generator.py", sha256(PATH.read_bytes()).hexdigest())
    print("public seed", repr(PUBLIC))
    print("Absolute offset from 0.1, endpoint units 1e-117")
    for j, (family, n) in enumerate(WIDTHS.items()):
        results, keys = [], []
        for name, tag, rows in data[2*j:2*j+2]:
            assert family == tag
            keys.append(inspect(rows))
            queries = tuple(code["targets"](name))
            assert len(queries) == len(set(queries)) == n
            assert all(0 < abs(a)+abs(b) <= 16 for a, b in queries)
            results.append({q: check(rows, q) for q in queries})
            answers = results[-1].values()
            yes = sum(hi < 0 for lo, hi, k in answers)
            bounds = [abs(t) for lo, hi, k in answers for t in (lo, hi)]
            print(name, "sites", len(keys[-1]), "feasible", yes, "impossible", n-yes,
                  "minimum_lower", min(bounds), "maximum_upper", max(bounds))
        assert keys[0] == keys[1]
        left, right = results
        assert left.keys() == right.keys()
        for q, (a, b, k) in left.items():
            c, d, l = right[q]
            assert a*c < 0 and k == l
    print("PASS repeat, legal grid and rows, identical paired keys, all 162",
          "opposite answers and 324 certified nearest vectors")


if __name__ == "__main__":
    main()
