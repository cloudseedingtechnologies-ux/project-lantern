"""Public zero-seed interface checks and integer interval verification."""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from struct import iter_unpack

from generator import generate

S = 1 << 384
UNIT = F(1, 1 << 133)


def ceil_div(a, b):
    return -(-a // b)


@lru_cache(None)
def exp_bounds(x):
    """Enclose S * exp(x / 512) using only integer operations."""
    assert abs(x) <= 2048
    if x < 0:
        a, b = exp_bounds(-x)
        return S*S // b, ceil_div(S*S, a)
    term_lo = term_hi = lo = hi = S
    for n in range(1, 161):
        term_lo = term_lo * x // (512 * n)
        term_hi = ceil_div(term_hi * x, 512 * n)
        lo += term_lo
        hi += term_hi
    # All remaining term ratios are at most 4/161.
    return lo, hi + ceil_div(4 * term_hi, 157)


def nearest(y):
    """Exact BF16 nearest-even for rationals of magnitude at most two."""
    if not y:
        return F(0), False
    a = abs(y)
    assert a <= 2
    e = a.numerator.bit_length() - a.denominator.bit_length()
    e -= a < F(2)**e
    spacing = F(2)**max(-133, e - 7)
    n, r = divmod(a, spacing)
    if 2*r > spacing or (2*r == spacing and n % 2):
        n += 1
    return (1 if y > 0 else -1) * n * spacing, 2*r == spacing


def ratios(bins, q):
    bounds = [exp_bounds(k*q) for k in bins]
    counts, *columns = zip(*bins.values())
    d0, d1 = (128 * sum(n * pair[i] for n, pair in zip(counts, bounds))
              for i in (0, 1))
    for col in columns:
        if all(a * counts[0] == col[0] * n for a, n in zip(col, counts)):
            exact = F(col[0], 128 * counts[0])
            yield exact, exact
            continue
        u = sum(a * pair[a < 0] for a, pair in zip(col, bounds))
        v = sum(a * pair[a >= 0] for a, pair in zip(col, bounds))
        yield F(u, d1 if u >= 0 else d0), F(v, d0 if v >= 0 else d1)


def squares(lo, hi):
    return (0 if lo <= 0 <= hi else min(lo*lo, hi*hi), max(lo*lo, hi*hi))


def assess(bins, q):
    err_lo = err_hi = norm_lo = norm_hi = F(0)
    ties = 0
    rounded = []
    for lo, hi in ratios(bins, q):
        assert lo <= hi
        y, tie = nearest(lo)
        assert (y, tie) == nearest(hi)
        assert not tie or lo == hi
        ties += tie
        rounded.append(y)
        a, b = squares(lo-y, hi-y)
        c, d = squares(lo, hi)
        err_lo += a
        err_hi += b
        norm_lo += c
        norm_hi += d
    if not norm_hi:
        assert not any(rounded)
        return "zero", ties, rounded, None
    assert norm_lo > 0
    lower = 100 * err_lo / norm_hi
    upper = 100 * err_hi / norm_lo
    assert upper <= 1 or lower > 1, (q, float(lower), float(upper))
    ok = upper <= 1
    if ok:
        assert any(rounded)
    return "within" if ok else "outside", ties, rounded, (lower - 1, upper - 1)


def check_nearest():
    def decode(bits):
        exponent, mantissa = divmod(bits, 128)
        return (128 * bool(exponent) + mantissa) * F(2)**(max(1, exponent) - 134)

    for i in range(0x3f80):
        a, b = decode(i), decode(i + 1)
        for sign in (1, -1):
            assert nearest(sign * a) == (sign * a, False)
            assert nearest(sign * (a + b) / 2) == (sign * (b if i & 1 else a), True)


def main():
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    check_nearest()
    assert nearest(UNIT / 2) == (0, True)
    assert nearest(-UNIT * 3 / 2) == (-2 * UNIT, True)
    assert nearest(F(257, 512)) == (F(1, 2), True)
    assert nearest(F(259, 512)) == (F(65, 128), True)
    trials = list(generate(bytes(32)))
    assert len(trials) == 64 and trials == list(generate(bytes(32)))
    names, stats, grids = set(), Counter(), Counter()
    permutations = {}
    for i, t in enumerate(trials):
        assert type(t) is tuple and len(t) == 7
        tag, name, family, m, raw, qs, reuse = t
        assert tag == "trial" and type(name) is str and name and name not in names
        assert type(family) is str and family
        names.add(name)
        assert type(m) is int and m in (6, 7) and type(reuse) is int and reuse == 4
        assert type(qs) is tuple and len(qs) == len(set(qs)) == 4
        assert all(type(q) is int and 1 <= abs(q) <= 16 for q in qs)
        assert type(raw) is bytes and len(raw) == 20480
        rows = list(iter_unpack("<5h", raw))
        assert len(rows) == 2048
        assert all(abs(x) <= 128 and x % (1 << (7 - m)) == 0 for row in rows for x in row)
        grids[m] += 1
        if i >= 56:
            same = (m, qs, sorted(rows))
            assert permutations.setdefault(i // 4, same) == same
            assert all(raw != t2[4] for t2 in trials[i - i % 4:i])
        bins = {}
        for k, *v in rows:
            entry = bins.setdefault(k, [0] * 5)
            for j, x in enumerate((1, *v)):
                entry[j] += x
        for q in qs:
            status, tie_count, rounded, margin = assess(bins, q)
            stats[status] += 1
            stats["ties"] += tie_count
            if status == "within" and max(map(abs, rounded)) == UNIT:
                stats["within_one_unit"] += 1
            if i in (40, 41) and q == 1:
                assert status == ("within" if i == 40 else "outside")
                assert sum(map(abs, rounded)) == UNIT
                assert max(map(abs, margin)) < F(1, 10**20)
                print("trial", i, "q=1, 100*relative_error^2 - 1 approx", f"{float(margin[0]):.9e}")
            if i in (42, 43) and q == 1:
                assert sum(map(abs, rounded)) == (UNIT if i == 42 else 0)
    assert set(grids) == {6, 7}
    assert stats["within"] + stats["outside"] + stats["zero"] == 256
    assert all(stats[key] for key in ("within", "outside", "zero", "ties", "within_one_unit"))
    print("public seed = bytes(32)")
    print("trials by m", dict(grids))
    print("query outcomes and component ties", dict(stats))
    print("PASS")


if __name__ == "__main__":
    main()
