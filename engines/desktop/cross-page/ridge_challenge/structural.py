"""Public physical-row certificate. Does not call allocation or formula helpers."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from math import factorial, isqrt
from pathlib import Path
from runpy import run_path
import os
import platform

PATH = Path(__file__).resolve().parent / "generator.py"
PIN = "48dce12886fcf98bd7041555100ef1048ae30532f517a6f7b7f8fb3ba0224297"
SEED = b"public ridge structural v1"
SCALE, UNIT, DEC = 1 << 400, 1 << 240, 10**46
SPECS = (("reed", (1, 0), 1, 12), ("fir", (0, 1), 2, 10),
         ("pine", (1, -1), 4, 13))


@lru_cache(None)
def weight(d):
    assert 0 <= d <= 4096
    p, den, lo = SCALE, 1, SCALE
    for n in range(1, 201):
        p *= d
        den *= 512*n
        lo += p//den
    return lo, lo+201


def enclose(field, q):
    a, b = q
    origin = min(a*x+b*y for x, y in field)
    low, high = [0]*5, [0]*5
    for (x, y), sums in field.items():
        lo, hi = weight(a*x+b*y-origin)
        for i, t in enumerate(sums):
            low[i] += t*(lo if t >= 0 else hi)
            high[i] += t*(hi if t >= 0 else lo)
    return low, high


def square(x, y):
    return (0 if x <= 0 <= y else min(x*x, y*y)), max(x*x, y*y)


def threshold(field, q):
    (d, *lower), (D, *upper) = enclose(field, q)
    assert 0 < d <= D
    r0 = r1 = n0 = n1 = 0
    nearest = []
    for p, t in zip(lower, upper):
        x = (p*UNIT << 126)//(D if p >= 0 else d)
        y = -((-t*UNIT << 126)//(d if t >= 0 else D))
        word = (x+UNIT//2)//UNIT
        assert abs(word) < 127
        assert (2*word-1)*UNIT < 2*x <= 2*y < (2*word+1)*UNIT
        nearest.append(word)
        a, b = square(x, y)
        n0 += a
        n1 += b
        a, b = square(x-word*UNIT, y-word*UNIT)
        r0 += a
        r1 += b
    assert 0 < n0 <= n1
    lo = isqrt(r0*DEC**2//n1)-DEC//10
    hi = isqrt(r1*DEC**2//n0)+1-DEC//10
    assert lo <= hi and lo*hi > 0 and max(abs(lo), abs(hi))*10**13 < DEC
    return lo, hi, tuple(nearest)


def table(rows):
    sites = defaultdict(lambda: [0]*5)
    for x, y, *v in rows:
        for j, t in enumerate([1]+v):
            sites[x, y][j] += t
    return dict(sites)


def inspect(rows, q, count):
    assert type(rows) is tuple and len(rows) == 2048
    assert all(type(r) is tuple and len(r) == 6 and
               all(type(v) is int and -128 <= v <= 128 for v in r) for r in rows)
    a, b = q
    line, hits = Counter(a*y-b*x for x, y, *_ in rows).most_common(1)[0]
    assert hits == 2048-count
    displaced = sorted(r for r in rows if a*r[1]-b*r[0] != line)
    assert len(displaced) == count and len(table(displaced)) == count
    assert len({a*x+b*y for x, y, *_ in displaced}) == 1
    assert not any(sum(lane) for lane in zip(*(r[2:] for r in displaced)))
    assert all(any(r[2:]) == (count > 1) for r in displaced)
    return table(rows), displaced


def check_off_line(displaced, q):
    a, b = q
    field = table(displaced)
    tested = nonzero = 0
    for x in range(-16, 17):
        for y in range(-16, 17):
            if not 0 < abs(x)+abs(y) <= 16:
                continue
            tested += 1
            if x*b == y*a:
                # All exception rows have identical projected weight.
                assert len({x*u+y*v for u, v in field}) == 1
            elif len(displaced) > 1:
                lo, hi = enclose(field, (x, y))
                assert lo[1]*hi[1] > 0
                nonzero += 1
    assert tested == 544
    return nonzero


def check_pair(left, right, q, degree):
    change = {}
    for point in left.keys() | right.keys():
        n, *u = left.get(point, [0]*5)
        m, *v = right.get(point, [0]*5)
        assert u == v
        if n != m:
            change[point] = n-m
    assert change
    a, b = q
    for j in range(degree+1):
        moment = sum(n*(a*x+b*y)**j for (x, y), n in change.items())
        assert (moment != 0) == (j == degree)
    return sum(max(0, n) for n in change.values())


def main():
    if not __debug__:
        raise RuntimeError("assertions required")
    assert 2*SCALE*8**201 < factorial(201)
    assert sha256(PATH.read_bytes()).hexdigest() == PIN
    generate = run_path(str(PATH))["generate"]
    data = list(generate(SEED))
    assert data == list(generate(SEED)) and len(data) == 6
    assert len({name for name, _, _ in data}) == 6
    print(platform.system(), platform.python_implementation(), platform.python_version(),
          "CPUs", sorted(os.sched_getaffinity(0)))
    print("generator.py SHA-256", PIN)
    print("seed", repr(SEED))
    print("signed offset endpoint units 1e-46")
    for i, (family, q, count, degree) in enumerate(SPECS):
        fields, off, answers = [], [], []
        for name, label, rows in data[2*i:2*i+2]:
            assert label == family
            field, displaced = inspect(rows, q, count)
            fields.append(field)
            off.append(displaced)
            lo, hi, nearest = threshold(field, q)
            answers.append((hi < 0, nearest))
            print(name, "q", q, "feasible" if hi < 0 else "infeasible", lo, hi,
                  "nearest ticks", nearest)
        assert off[0] == off[1]
        active = check_off_line(off[0], q)
        changed = check_pair(*fields, q, degree)
        assert answers[0][0] != answers[1][0] and answers[0][1] == answers[1][1]
        print(family, "exceptions", count, "nonzero exception sums", active, "of 544",
              "mass moved", changed, "first differing projected count moment", degree)
    print("PASS replay, bounds, line geometry, exception sums, paired signed fields",
          "and six strict threshold certificates")


if __name__ == "__main__":
    main()
