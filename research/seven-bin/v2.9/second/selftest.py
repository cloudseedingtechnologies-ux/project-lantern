"""Run from the kit root with python3 -B -m second.selftest."""
from bisect import bisect_left
from math import factorial
from random import Random
if __package__:
    from . import reader as r
else:
    import reader as r


def need(value):
    if not value:
        raise AssertionError('selftest failed')


def rejected(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('invalid input accepted')


def lane(word):
    return (word,) + (0,)*63


def row(j, word, c=1):
    return (-144, j, lane(word), c)


def check_words():
    for w in range(65536):
        if (w & 32767) > 0x3f80:
            rejected(r._decode, w)
            continue
        v = r._decode(w)
        need(r._round(v, 1) == (w if w != 32768 else 0))
        if (w & 32767) < 0x3f80:
            u = r._decode(w + 1)
            tie = w + (w & 1)
            need(r._round(v + u, 2) == (tie if tie != 32768 else 0))
            need(r._round(2*v + u, 3) == (w if w != 32768 else 0))
            need(r._round(v + 2*u, 3) == w + 1)
    need(r._decode(0x3f80) == 1 << 133 and r._decode(0x8080) == -128)
    for invalid in (-1, 65536, 0x3f81, 0xbf81, 0xff80, 0x7fc0, False, 1.5):
        rejected(r.check, 1, [row(0, 1)], lane(invalid))
        rejected(r.check, 1, [row(0, invalid)], lane(1))


def check_bounds():
    # Direct rational positive series with a geometric majorant for its tail.
    f = factorial(100)
    for t in (1, (1 << 120) + 99, r.A // 3, r.A // 2, r.A - 1, r.A):
        den = f * r.A**100
        num = sum((f // factorial(i))*t**i*r.A**(100-i) for i in range(101))
        lo, hi = r._exp_bounds(t, 192)
        need(lo*den <= num << 192 < (num + t**100) << 192 <= hi*den)
        need(hi - lo <= 2)


def check_cases():
    for tick in (0, 1, -1, r.A, -r.A):
        at = r.check(tick, [row(6, 1, 10), row(6, 0)], lane(1))
        need(at[:3] == (lane(1), True, True) and at[4] == (0,)*13)
        need(r.check(tick, [row(1, 10)], lane(9))[:3] == (lane(10), True, True))
        zz = r.check(tick, [row(3, 0x8000)], lane(0x8000))
        need(zz[:3] == (lane(0), True, True))
        need(r.check(tick, [row(3, 0x8000)], lane(1))[1:3] == (True, False))
        need(r.check(tick, [row(1, 0x8001), row(1, 0x8002)], lane(0x8002))[0] == lane(0x8002))
        for j in range(7):
            p = r.check(tick, [row(j, 2)], lane(0))[4]
            expected = [0]*13
            expected[12-2*j if tick < 0 else 2*j] = -396
            need(tuple(expected) == p)
    rows = [row(0, 1), row(1, 0, 2), row(2, 1)]
    need(r.check(0, rows, lane(0))[:4] == (lane(0), False, False, 0))
    near = r.check(1, rows, lane(1))
    need(near[:3] == (lane(1), False, False) and near[3] > 192)
    rows[1] = row(1, 0x8001, 2)
    a = r.check(1, rows, lane(0))
    need(a[:3] == (lane(0), False, False) and a[3] > 384)
    need(a[4] == (-99, 396, -594, 396, -99) + (0,)*8)
    need(r.check(0, rows, lane(0))[:3] == (lane(0), True, True))
    need(r.check(-1, rows, lane(0))[4] == a[4][::-1])
    for rows in ([], [row(0, 1, 0)], [row(7, 1)], [row(0, 1, 65536), row(0, 0)]):
        rejected(r.check, 0, rows, lane(1))
    rejected(r.check, r.A + 1, [row(0, 1)], lane(1))
    rejected(r.check, 0, [row(0, 1)], (0,)*63)


def check_random():
    # External comparison at zero via binary search over a full BF16 table.
    rng = Random(299)
    table = [r._decode(i) for i in range(0x3f81)]
    def vec():
        return tuple(rng.randrange(0x3f81) + (rng.getrandbits(1) << 15) for _ in range(64))
    for _ in range(10):
        rows = [(rng.randint(-144, 0), j, vec(), rng.randint(1, 250)) for j in range(7)]
        proposal = vec()
        near, feasible, good, _, coeff = r.check(0, rows, proposal)
        def eval_at(x):
            m = [c * 2**(144+e) * x**j for e, j, _, c in rows]
            ns = [sum(m[k]*r._decode(rows[k][2][i]) for k in range(7)) for i in range(64)]
            return sum(m), ns
        def margin(d, ns, words):
            return sum(n*n - (10*(n - d*r._decode(w)))**2 for n, w in zip(ns, words))
        d, ns = eval_at(1)
        scaled = [d*u for u in table]
        for n, w in zip(ns, near):
            j = bisect_left(scaled, abs(n))
            k = min([max(j-1, 0), j], key=lambda i: (abs(scaled[i]-abs(n)), i % 2))
            need(w == k + (32768 if k and n < 0 else 0))
        need(feasible == (margin(d, ns, near) >= 0))
        need(good == (margin(d, ns, proposal) >= 0))
        # Degree <=12, so 13 distinct integer evaluations identify the polynomial.
        for x in range(1, 14):
            need(sum(c * x**j for j, c in enumerate(coeff)) == margin(*eval_at(x), proposal))


if __name__ == '__main__':
    check_words()
    check_bounds()
    check_cases()
    check_random()
    print('PASS second reference')
