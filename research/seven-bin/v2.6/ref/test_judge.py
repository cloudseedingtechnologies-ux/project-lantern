"""Deterministic checks for the offline v2.6 referee. No proposal imports."""
import hashlib
import json
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import judge as J

A = 1 << 149
C = (0,)*63
W = 0x3f80
M = 10**15


def must(ok):
    if not ok:
        raise ArithmeticError('referee self-test failed')


def exp_controls():
    # Separate non-reduced Taylor calculation directly at k*T/A,
    # with 160 extra fraction bits and strictly more terms than needed.
    tested = 0
    for T in [0, 1, -1, A//3, -(A//3), A//17, A-1, -A+1, A, -A]:
        for bits in (384, 832, 2048):
            S = 1 << (bits+160)
            for k, (lo, hi) in enumerate(J._powers(T, bits)):
                a = b = left = right = S
                u = k * abs(T)
                if not u:
                    must(lo == hi == 1 << bits)
                else:
                    for j in range(1, 651):
                        a = a*u // (j*A)
                        b = (b*u + j*A-1) // (j*A)
                        left += a
                        right += b
                    right += b  # all later ratios <= 12/651
                    if T < 0:
                        left, right = S*S // right, (S*S + left - 1) // left
                    must((lo << 160) <= left <= right <= (hi << 160))
                tested += 1
    return tested


def lattice_controls():
    target = 0
    for w in range(W+1):
        if w:
            target += 1 << max(0, (w-1)//128-1)
        for sign in (1, -1):
            idx = W + sign*w
            must(J.LEVEL[idx] == sign*target)
            must(J._nearest_index(sign*target, 1) == idx)
            if w:
                t = J.LEVEL[idx] + J.LEVEL[idx-sign]
                must(J._nearest_index(t, 2) == idx - sign*(w&1))
    must(target == (1 << 133))
    return dict(levels=2*W+1, ties=2*W)


def exact_controls():
    tests = 0
    for t in (-A, -1, 0, 1, A):
        for sign in (0, 32768):
            # Every score group has the same average. The exact ppq boundary
            # survives arbitrary weighting by exp(t) and exp(6t).
            def pack(i):
                return C + (i+sign,)
            for i, n, near, feasible in [(10, 3, 3, True), (17, 5, 3, False),
                                          (1, 2, 0, False), (7, 2, 4, False),
                                          (13, 2, 6, True), (0, 2, 0, True)]:
                rows = [(j, b, pack(r), c)
                        for j,b in [(0, 0), (-144, 1), (-71, 6)]
                        for r,c in [(i, 1), (0, n-1)]]
                pred = J.classify(rows, t)
                must(pred.nearest == (pack(near) if near else C+(0,)))
                must(pred.feasible == feasible)
                if (i, n) == (10, 3):
                    must(pred.evaluate(pack(near)) == ('good', 10**14))
                if i == 0:
                    must(pred.evaluate(pack(0)) == ('good', 0))
                tests += 1
            match = J.classify([(0, 1, pack(10), 3), (-31, 5, pack(10), 2)], t)
            for i in range(8, 13):
                test = ('good', abs(i-10)*10**14) if i in (9, 10, 11) else ('bad', None)
                must(match.evaluate(pack(i)) == test)
                tests += 1
    return tests


def magnitude_controls():
    tests = 0
    for T in (1, -1, 1 << 31, -(1 << 31), A, -A):
        for sign in (0, 32768):
            for j, ok in [(-132, True), (-133, False)]:
                records = [(0, 2, C+(W,), 1), (0, 2, C+(W+32768,), 1),
                           (j, 2, C+(W+sign,), 1)]
                result = J.classify(records, T)
                must(result.feasible == ok)
                must(result.evaluate(C+(0,)) == ('bad', None))
                tests += 1
    # Smallest dyadic query gives a positive sixth-order signal.
    # Zero is wrong even though every coordinate rounds to zero.
    data = [(-144, b, (W + 32768*(b%2),)*64, comb(6,b)) for b in range(7)]
    for t in (-1, 1):
        tiny = J.classify(data, t)
        must(not tiny.feasible and tiny.nearest == (0,)*64)
        must(tiny.evaluate((0,)*64) == ('bad', None))
        tests += 1
    exact = J.classify(data, 0)
    must(exact.evaluate((0,)*64) == ('good', 0))
    must(exact.evaluate(C+(1,)) == ('bad', None))
    return tests + 1


def random_rational_controls():
    # Binary-search the exact relative-error ceiling independently.
    seed = Random(260126)
    full = [(0,)*64, (0xbf7f,)*64]
    digest = hashlib.sha256()
    checked = 0
    for _ in range(96):
        raw = []
        mass = 0
        nom = [0]*64
        for b in range(7):
            c, j = seed.randint(1, 100), seed.randint(-144, 0)
            vec = tuple(seed.randint(0, W) + 32768*seed.randrange(2) for _ in range(64))
            raw.append((j,b,vec,c))
            m = c << (144+j)
            mass += m
            for i, w in enumerate(vec):
                nom[i] += m * J.LEVEL[W - w%32768 if w >= 32768 else W + w]
        ref = J.classify(raw, 0)
        denom = sum(u*u for u in nom)
        must(ref.feasible and denom > 0)
        for vector in full + [ref.nearest]:
            err = sum((u-mass*J._units(w))**2 for u,w in zip(nom,vector))
            if err*100 > denom:
                expected = 'bad', None
            else:
                low, high = -1, M//10
                while low+1 < high:
                    mid = (low+high)//2
                    if denom*mid**2 < err*M**2:
                        low = mid
                    else:
                        high = mid
                expected = 'good', high
            must(ref.evaluate(vector) == expected)
            digest.update(str(expected).encode('ascii'))
            checked += 1
    return checked, digest.hexdigest()


def invalid_controls():
    z = (0,)*64
    good = [(0, 0, z, 1)]
    invalid = [([], 0), (good, True), (good, A+1), (good, -A-1),
               (good + [(0, 1, z, 65536)], 0)]
    invalid.extend(([(j,b,v,n)], 0) for j,b,v,n in [
        (1,0,z,1),(-145,0,z,1),(0,-1,z,1),(0,7,z,1),
        (0,0,z,0),(0,0,z,65537),(0,0,C,1),(0,0,z,True)])
    invalid.extend(([(0, 0, C+(v,), 1)], 0) for v in
                   (True,-1,65536,0x3f81,0xbf81,0x7f80,0x7fc0,0xff80))
    tests = 0
    for rows, t in invalid:
        try:
            J.classify(rows, t)
        except ValueError:
            tests += 1
    valid = J.classify(good, 0)
    bad_outputs = [C] + [C+(v,) for v in (-1, 65536, 0x7f80, 0xff80, 0x7fc1, True)]
    for v in bad_outputs:
        try:
            valid.evaluate(v)
        except ValueError:
            tests += 1
    must(tests == len(invalid) + len(bad_outputs))
    return tests


if __name__ == '__main__':
    report = dict(exponential_brackets=exp_controls(), signed_grid=lattice_controls(),
                  boundary_and_midpoint=exact_controls(), extremes=magnitude_controls(),
                  rejected=invalid_controls(), dyadic_checks=random_rational_controls(),
                  integer_tolerance='1/10')
    print(json.dumps(report, indent=2, sort_keys=True))
