"""Synthetic controls and integer checks for the signed-direction review.

No reader imports or external inputs. rows('below') and rows('above') each
return 2,048 tuples (x, y, v0, v1, v2, v3) for query (1, 15).
"""
from collections import Counter, defaultdict
from fractions import Fraction as R
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import comb, factorial
from pathlib import Path
import json
import os
import sys


Q = 1 << 344
C = 1 << 126
PREC = 460
B = 1 << PREC
ED = 56 * 2048 * (1 << 110) + 1
EN = 56 * 262144 * (1 << 110) + 1
ET = 1 << 22
EV = 1 << 29
TIERS = ((16, 172, 128), (32, 192, 176))
DIRECTION = (1, -1, 0, 0)
CHECKS = Counter()
MASS_TICKS = {
    "below": (
        -874, -842, -816, -810, -750, -748, -705, -655,
        -621, -601, -552, -548, -508, -482, -454, -452,
        -429, -379, -365, -362, -348, -329, -294, -272,
        -266, -238, -219, -99, -95, -81, -71, 9,
    ),
    "above": (
        -847, -816, -801, -792, -787, -746, -698, -663,
        -650, -572, -538, -514, -508, -485, -471, -467,
        -441, -439, -427, -414, -410, -392, -326, -250,
        -203, -195, -125, -94, -83, -73, -49, -30,
    ),
}


def need(label, condition):
    if not condition:
        raise ArithmeticError(label)
    CHECKS[label] += 1


def rows(kind):
    """Return a synthetic stream for q=(1,15) as flat six-tick tuples."""
    out = []
    for a, sign in zip((-99, -78, -30, 87, -117, -114, -31, -124),
                       (1, -1, 1, -1, 1, 1, 1, -1)):
        for j in range(14):
            count = comb(13, j)
            while count:
                u = min(count, 128) * sign * (-1)**(13-j)
                out.append((a+j, 0, u, -u, 0, 0))
                count -= abs(u)
    out += [(111, -85, 0, -128, 0, 0)] * 512
    out += [(126, -86, 0, 128, 0, 0)] * 512
    for tick in (-390,) * 400 + MASS_TICKS[kind]:
        y = (tick+7)//15
        out.append((tick-15*y, y, 0, 0, 0, 0))
    return out


def ceildiv(a, b):
    return -((-a)//b)


@lru_cache(None)
def exp_interval(t):
    """Closed integer bounds for B*exp(t/512) by directed Horner."""
    need("supported_tick", abs(t) <= 2048)
    lo = hi = B
    for j in range(160, 0, -1):
        lo = B + abs(t)*lo//(512*j)
        hi = B + ceildiv(abs(t)*hi, 512*j)
    hi += 1  # positive Taylor remainder, below one B-scaled unit
    if t < 0:
        return B*B//hi, ceildiv(B*B, lo)
    return lo, hi


@lru_cache(None)
def weight(t, bits):
    lo, hi = exp_interval(t)
    shift = PREC-bits
    need("unique_floor", lo >> shift == hi >> shift)
    return lo >> shift


@lru_cache(None)
def direct(t):
    v = weight(-2048, 344) if t < 0 else Q
    k = t+2048 if t < 0 else t
    for j in range(12):
        if k >> j & 1:
            v = (v * weight(1 << j, 344)) >> 344
    lo, hi = exp_interval(t)
    need("direct_error", B*v <= Q*lo <= Q*hi < B*(v+1265))
    return v


def constants(n, f, b):
    v = R(EN+EV, 1 << (183-n))
    w = R(ED+ET, 1 << (310-n))
    m0 = 1 << (39+n)
    lift = (1 << (f+6))*(2+v+w)/(m0-w)
    need("lift_bound", v < R(1, 65536) and w < R(1, 65536) and
         lift < 3*R(1 << (f+6), m0) < 1 << (b-1))
    need("direction_error", 127*3*2 < (1 << (38+n))-1)
    need("correction_error", 2*v < R(1, 127))
    need("field_bits", 4*(40+n) == 32+8+40+n+b)
    corner = (1 << (126+f)) * R(EV+128*ET, (1 << 349))
    need("corner_budget", corner <= R(1, 2))
    radius = R(256, 1 << f)
    gap = 4*radius
    need("coarse_gap", R(22, 10)*radius*4 < R(1, 9)-R(1, 10))
    need("tiny", R(1, 4)+2*radius < R(1, 2))
    m = R(9, 10)
    need("positive", (R(1, 10)-gap)*m+2*radius <= (m-2*radius)/10)
    need("negative", (R(1, 10)+gap)*m-2*radius > (m+2*radius)/10)
    radial = (127+corner)*R(11, 9)
    need("collinear_gap", R(11, 10)*(radial+256/m) < 512)
    need("forced_direction", 127*(255+381) < (1 << (38+n))-4)
    return dict(n=n, F=f, low_bits=b, lift_upper=str(lift),
                corner_upper=str(corner), sufficient_power=f-10,
                proportional_power=f-9)


def centers(physical, direction=DIRECTION):
    groups = defaultdict(lambda: [0]*5)
    axis = [0]*5
    need("legal", len(physical) == 2048 and
         all(len(row) == 6 and max(map(abs, row)) <= 128 for row in physical))
    for x, y, *values in physical:
        tick = x + 15*y
        pair = weight(x, 234)*weight(15*y, 234)
        for j, v in enumerate([1]+values):
            groups[tick][j] += v
            axis[j] += pair*v
    need("projected", all(v[i+1]*direction[0] == v[1]*direction[i]
                          for v in groups.values() for i in range(4))
         and any(v[1] for v in groups.values()))
    base = [v >> 124 for v in axis]
    deep = [0]*5
    lo, hi = [0]*5, [0]*5
    for tick, coeffs in groups.items():
        u, w = exp_interval(tick)
        for j, v in enumerate(coeffs):
            deep[j] += direct(tick)*v
            lo[j] += min(u*v, w*v)
            hi[j] += max(u*v, w*v)
    for j in range(5):
        for value, allowance in ((deep[j], EV if j else ET), (base[j], EN if j else ED)):
            need("center_error", (value-allowance)*B <= lo[j]*Q <= hi[j]*Q <= (value+allowance)*B)
    if direction != DIRECTION:
        return base, deep, None
    need("opposite", deep[1] == -deep[2] > 0 and deep[3:] == [0, 0])
    need("nearest", 2*C*lo[1] > hi[0] and C*hi[1] < lo[0])
    bounds = (R(lo[0], C*hi[1])-R(11, 10), R(hi[0], C*lo[1])-R(11, 10))
    return base, deep, bounds


def ordinary(base, deep, p, t, n):
    D, *N = base
    T, *V = deep
    u = 1 << (p-n)
    v = 1 << (t-n)
    m = D//v
    M = [entry//u for entry in N]
    # Strictly opposite outcomes in the same independent-coordinate box.
    boundary = 11*C*V[0]//10
    for d in (boundary-1, boundary+1):
        need("mass_in_box", m*v-ED <= d <= (m+1)*v-1+ED)
        need("optimal_word", C*V[0] < d < 2*C*V[0])
        need("opposite_feasibility", (10*d <= 11*C*V[0]) == (d < boundary))
    for val, q in zip(V, M):
        need("numerator_in_box", q*u-EN <= val <= (q+1)*u-1+EN)
    need("floor_opposite", M[0] + M[1] == (-2 if n else -1))
    return m, M


def nearest(a, b):
    if b < 0:
        a, b = -a, -b
    q, r = divmod(a, b)
    need("strict_nearest", 2*r != b)
    return q + int(2*r > b)


def recover(m, M, deep, p, t, n, f, b, expected):
    T, *V = deep
    k = max(range(4), key=lambda j: abs(M[j]))
    for h in range(1, 128):
        raw = [nearest(x*h, M[k]) for x in M]
        s = max(range(4), key=lambda j: abs(raw[j]))
        d = tuple(x if raw[s] > 0 else -x for x in raw)
        pred = [M[s]*x//d[s] for x in d]
        delta = [x-y for x, y in zip(M, pred)]
        if all(-2 <= z <= 1 for z in delta):
            break
    need("canonical", d == expected and h == d[s] and s == 0)
    need("two_bit", all(-2 <= z <= 1 for z in delta))
    if expected == DIRECTION:
        need("reselect", k == 1 and delta == [0, -2, 0, 0])
    scale = 1 << (126+f)
    A = (scale*V[s])//(d[s]*T)
    for j in range(4):
        for u, v in product((-EV, EV), (-ET, ET)):
            need("four_corners", (A*d[j]-128)*(T+v) <= scale*(V[j]+u) <= (A*d[j]+128)*(T+v))
    estimate = (M[s] << (126+f+p-t))//(m*d[s])
    low = A % (1 << b)
    restored = low + (nearest(estimate-low, 1 << b) << b)
    need("lift", restored == A)
    return dict(n=n, m=m, M=M, delta=delta, A=A, low=low, lift_error=A-estimate)


def coded(base, deep, p, t, n, f, b, kind):
    m, M = ordinary(base, deep, p, t, n)
    d = DIRECTION
    result = recover(m, M, deep, p, t, n, f, b, d)
    A = result["A"]
    R0 = 1 << f
    x = [A*d[j] for j in range(4)]
    r = [128, 128, 0, 0]
    # In units of one BF16 subnormal the endpoint coordinates are (x +/- r)/R0.
    for corner in product(*[(a-u, a+u) if u else (0,) for a, u in zip(x, r)]):
        need("nearest_all_corners", R0 < 2*corner[0] < 2*R0 and R0 < -2*corner[1] < 2*R0)
        yes = 100*sum((a-z*R0)**2 for a, z in zip(corner, d)) <= sum(a*a for a in corner)
        need("positive_gate", yes == (kind == "below"))
    lower = sum(max(0, abs(a-z*R0)-u)**2 for a, z, u in zip(x, d, r))
    upper = sum((abs(a)+u)**2 for a, u in zip(x, r))
    need("strict_exclusion", (100*lower > upper) == (kind == "above"))
    return dict(result, box_result="YES" if kind == "below" else "IMPOSSIBLE")


def signed_record():
    direction = (31, -30, 1, 0)
    physical = []
    for j in range(14):
        remaining = [z*comb(13, j)*(-1)**j for z in direction]
        while any(remaining):
            chunk = [max(-128, min(128, z)) for z in remaining]
            physical.append((j, 0, *chunk))
            remaining = [z-y for z, y in zip(remaining, chunk)]
    physical += [(111, -85, 0, 0, 0, -1), (126, -86, 0, 0, 0, 1)]
    physical += [(0,)*6]*(2048-len(physical))
    base, deep, _ = centers(physical, direction)
    t = base[0].bit_length()-40
    p = max(map(abs, base[1:])).bit_length()-39
    need("signed_screen", -2 <= p-t+125 <= 5)
    out = []
    for n, f, b in TIERS:
        m = base[0] >> (t-n)
        M = [v >> (p-n) for v in base[1:]]
        result = recover(m, M, deep, p, t, n, f, b, direction)
        need("signed_mask", result["A"] < 0 and M[3] == -1 and deep[4] == 0)
        out.append(result)
    return dict(p=p, t=t, direction=direction, tiers=out)


def no_fit():
    """Two columns differ by a one-tick translation with ratio exp(1/512)."""
    physical = []
    for lane in (0, 1):
        for j in range(14):
            remaining = 4*comb(13, j)
            while remaining:
                values = [0]*4
                values[lane] = min(128, remaining)*(-1)**(13-j)
                physical.append((j+lane, 0, *values))
                remaining -= abs(values[lane])
    physical += [(0,)*6]*(2048-len(physical))
    need("no_fit_legal", len(physical) == 2048 and
         all(max(map(abs, row)) <= 128 for row in physical))
    D, *N = [sum(weight(row[0], 234)*(row[k] if k else 1) for row in physical) << 110
             for k in (0, 2, 3, 4, 5)]
    t = D.bit_length()-40
    p = max(map(abs, N)).bit_length()-39
    need("no_fit_screen", -2 <= p-t+125 <= 5)
    out = []
    for n, _, _ in TIERS:
        a, b, u, v = [z >> (p-n) for z in N]
        need("no_fit_ratio", u == v == 0 and b > a+3 > 6 and 127*(a-3) > 126*b)
        out.append(dict(n=n, M=[a, b, u, v]))
    return dict(p=p, t=t, tiers=out)


def run():
    need("taylor", 2*4**161*B < factorial(161))
    need("exp4", exp_interval(2048)[1] < 55*B)
    need("mass_floor", R(2048*Q, 55)-2*ET > 1 << 349)
    tiers = [constants(*tier) for tier in TIERS]
    results = {}
    for kind in MASS_TICKS:
        physical = rows(kind)
        base, deep, bounds = centers(physical)
        t = base[0].bit_length()-40
        p = max(map(abs, base[1:])).bit_length()-39
        need("screen", (t, p) == (314, 189) and -2 <= p-t+125 <= 5)
        need("residue", base[1] % (1 << 174) == (1 << 174)-(65307 << 110))
        need("mismatch", -(84000 << 110) < base[1]+base[2] < -(83000 << 110))
        signed = bounds if kind == "above" else (-bounds[1], -bounds[0])
        need("side", R(1, 1 << 89) < signed[0] <= signed[1] < R(1, 1 << 87))
        m, M = ordinary(base, deep, p, t, 0)
        refinements = [coded(base, deep, p, t, *tier, kind) for tier in TIERS]
        results[kind] = dict(t=t, p=p, m=m, M=M, signed_gap=list(map(str, bounds)),
                         approx=list(map(float, bounds)), base=base, direct=deep, tiers=refinements,
                         rows_sha256=sha256(json.dumps(physical, separators=(',', ':')).encode()).hexdigest())
    a, b = results.values()
    need("ordinary_fields", (a["m"], a["M"]) == (b["m"], b["M"]))
    for u, v in zip(a["tiers"], b["tiers"]):
        need("suffix_fields", (u["m"], u["M"]) == (v["m"], v["M"]))
        need("distinct_low", u["low"] != v["low"])
    negative = no_fit()
    signed = signed_record()
    print(json.dumps(dict(result="PASS", tiers=tiers, controls=results,
                       no_fit=negative, signed=signed, checks=dict(CHECKS),
                       count=sum(CHECKS.values()), runtime=dict(python=sys.version,
                       optimize=sys.flags.optimize, affinity=sorted(os.sched_getaffinity(0))),
                       source_sha256=sha256(Path(__file__).read_bytes()).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    run()
