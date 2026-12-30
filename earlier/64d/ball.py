"""Exact finite-BF16 output search for a Euclidean uncertainty ball.
Python 3.10+, standard library. See BALL.md. Self-test: python3 -IBS ball.py
"""
from bisect import bisect_left
from fractions import Fraction as Q
from heapq import heappop, heappush
from math import isqrt
from random import Random
from typing import NamedTuple


# All nonnegative finite codes, including subnormals. Identify the two zeros.
GRID = tuple(Q(i if i < 128 else (128 + i % 128) << (i // 128 - 1), 1 << 133)
             for i in range(0x7f80))


def exact(x):
    if not isinstance(x, (int, Q)) or isinstance(x, bool):
        raise TypeError("Use integers or Fraction objects")
    return Q(x)


def nearest(x, upper=False):
    """Code nearest a nonnegative rational, ties downward unless upper."""
    j = bisect_left(GRID, x)
    if j == len(GRID):
        return j - 1
    if j:
        diff = 2*x - GRID[j-1] - GRID[j]
        if diff < 0 or (diff == 0 and not upper):
            return j - 1
    return j


def smaller(p, q):
    """Strict comparison of a+sqrt(s) and b+sqrt(u), using rationals."""
    (a, s), (b, u) = p, q
    h = a - b
    if not h:
        return s < u
    if h > 0:
        v = u - s - h*h
        return v > 0 and v*v > 4*h*h*s
    v = s - u - h*h
    return v < 0 or v*v < 4*h*h*u


class Solution(NamedTuple):
    feasible: bool
    z: tuple
    candidates: int
    deficit: tuple  # a, s for the worst squared deficit a + sqrt(s)


def solve_ball(center, radius, t=Q(1, 10)):
    """Minimize worst squared deficit over all finite BF16 outputs."""
    c, r, t = tuple(map(exact, center)), exact(radius), exact(t)
    if not c or r < 0 or not 0 <= t < 1:
        raise ValueError("Need positive dimension, radius >= 0 and 0 <= t < 1")
    d = 1 - t*t
    # Reflect signs into the nonnegative orthant. Evaluate one endpoint
    # and each successive simultaneous crossing of BF16 midpoints.
    mags = tuple(map(abs, c))
    queue = []

    def schedule(i, j):
        x = mags[i]
        if x and j+1 < len(GRID):
            beta = (GRID[j] + GRID[j+1]) / (2*x)
            if beta <= 1:
                heappush(queue, (beta, i, j))

    a, b = d*r*r, Q(0)
    for i, x in enumerate(mags):
        j = nearest(d*x)
        a += (GRID[j]-x)**2 - t*t*x*x
        b += (GRID[j]-d*x)**2
        schedule(i, j)
    best, where, count = (a, 4*r*r*b), (d, False), 1
    while queue:
        beta = queue[0][0]
        while queue and queue[0][0] == beta:
            _, i, j = heappop(queue)
            v, w, x = GRID[j], GRID[j+1], mags[i]
            a += (w-v)*(w+v-2*x)
            b += (w-v)*(w+v-2*d*x)
            schedule(i, j+1)
        count += 1
        pair = a, 4*r*r*b
        if smaller(pair, best):
            best, where = pair, (beta, True)
    beta, upper = where
    z = tuple((-1 if x < 0 else 1)*GRID[nearest(beta*abs(x), upper)] for x in c)
    a, s = best
    return Solution(a <= 0 and a*a >= s, z, count, best)


def solve_box(intervals, t=Q(1, 10)):
    """Exact axis-aligned Cartesian box. Each scalar term is separable."""
    t = exact(t)
    z, deficit = [], Q(0)
    for lo, hi in intervals:
        lo, hi = exact(lo), exact(hi)
        x, = solve_ball([(lo+hi)/2], (hi-lo)/2, t).z
        deficit += max((x-v)**2 - t*t*v*v for v in (lo, hi))
        z.append(x)
    if not z:
        raise ValueError("Need positive dimension")
    return deficit <= 0, tuple(z), deficit


def check(ok, tag):
    if not ok:
        raise ArithmeticError(tag)


def self_test():
    passed, z, gap = solve_box([(27, 27), (10, 16)]*32)
    check(passed and z == (27, Q(103, 8))*32 and gap == -Q(39, 50), "box")
    print("64D box passes with (27,103/8) repeated 32 times, deficit", gap)

    r = Q(233, 4)
    c = Q(151, 2)
    ans = solve_ball([c]*64, r)
    def margin(x):
        return 8*abs(x-Q(99, 100)*c) + Q(99, 100)*r - 8*abs(x)/10
    naive = GRID[nearest(Q(99, 100)*c)]
    check(ans.feasible and ans.z == (75,)*64 and naive == Q(149, 2), "ball")
    check(margin(naive) == Q(11, 400) and margin(ans.z[0]) == -Q(117, 400), "margins")
    print("64D ball gaps, nearest vs sweep:", margin(naive), margin(ans.z[0]))
    check(solve_ball([0], 0, 0).feasible and not solve_ball([0], 1).feasible, "zero")
    check(solve_ball([GRID[1], -GRID[-1]], 0, 0).feasible, "finite endpoints")
    check(not solve_ball([2*GRID[-1]], 0).feasible, "above maximum")
    check(solve_ball([10], 1, Q(1, 10)).feasible is False, "real boundary unrepresentable")
    check(solve_ball([100], 10, Q(1, 10)).feasible, "closed boundary")
    check(not solve_ball([(GRID[1]+GRID[2])/2], 0, 0).feasible, "subnormal tie")

    # Independent integer oracle for all possibly feasible vectors, t=1/10.
    # Units of 1/1024. Since c is possible, any passing z must be within
    # 0.1||c|| of c. These boxes stay in the binade [1,2), stride 8.
    rng = Random(543234)
    feasible = rescued = 0
    for _ in range(1024):
        a, b = rng.randrange(1280, 1729), rng.randrange(1280, 1729)
        h = isqrt((a*a+b*b)//100)
        r = h + rng.randrange(-7, 3)
        check(min(a,b)-h > 1024 and max(a,b)+h < 2048, "binade")
        def accepts(x, y):
            # Recentered ball containment: sqrt(B) + 99r <= 10||z||.
            B = (100*x-99*a)**2 + (100*y-99*b)**2
            M = 100*(x*x+y*y) - B - (99*r)**2
            return M >= 0 and M*M >= 4*(99*r)**2*B
        def choices(v):
            return range(8*((v-h+7)//8), v+h+1, 8)
        oracle = any(accepts(x, y) for x in choices(a) for y in choices(b))
        s = solve_ball([Q(a,1024), Q(b,1024)], Q(r,1024))
        check(s.feasible == oracle == accepts(*(int(x*1024) for x in s.z)), (a,b,r))
        check(s.candidates <= 7, "candidate bound")
        feasible += oracle
        rescued += oracle and not accepts(8*round(Q(99*a,800)), 8*round(Q(99*b,800)))
    check((feasible, rescued) == (501, 1), "deterministic summary")
    print("BF16 sweep vs 1024 exhaustive 2D decisions: 501 feasible, 1 rounding rescue, 0 mismatches")


if __name__ == "__main__":
    self_test()
