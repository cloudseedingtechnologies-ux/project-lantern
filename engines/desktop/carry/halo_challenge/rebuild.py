"""Optional CPU-only replay of the nine frozen profile fits.

The approximate search chooses integers. Verification of the emitted rows is
separate and does not call this module. Nothing here is run by the generator.
"""
from bisect import bisect_left
from collections import Counter
from decimal import Context, Decimal, localcontext
from functools import lru_cache
from itertools import combinations
from math import isqrt
from pathlib import Path
from runpy import run_path


api = run_path(str(Path(__file__).with_name("generator.py")))
runs, product, place, lift = (api[k] for k in ("_runs", "_product", "_place", "_lift"))
Q = 1 << 820
with localcontext(Context(prec=280)):
    z = (Decimal(1)/1024).exp()
    S, C = [0], [2*Q]
    for j in range(1, 1601):
        a = z**j
        S.append(int((a-1/a)*Q))
        C.append(int((a+1/a)*Q))
S3 = S[::3]


def measure(p):
    n = len(p)
    assert p == p[::-1]
    return sum(u*C[n-1-2*i] for i, u in enumerate(p[:n//2]))+(n%2)*p[n//2]*Q


def mass(seq, scale=1):
    value = Q
    for h in seq:
        value = value*S[scale*h]//Q
    return value


def order(m, variant=0):
    j = (618*m+500)//1000
    a = m-1+(variant%3-1 if variant else 0)
    b = j-1+(((variant-1)//3)%3-1 if variant else 0)
    return a, b, 2*m-3-a-b


def pitches(abc, lifted):
    seq = runs(*abc)
    a = abc[0]
    return seq[:a-1]+(15,)+seq[a:] if lifted and a < 15 else seq


@lru_cache(None)
def prefix(abc, lifted):
    return product(pitches(abc, lifted))


def polynomial(width, recipe, lifted):
    p = prefix(recipe[:3], lifted)
    for h in recipe[3:]:
        zero = (0,)*h
        p = tuple(a-b for a, b in zip(zero+p, p+zero))
    assert (width-len(p)) % 2 == 0
    return place(width, p)


@lru_cache(maxsize=100)
def entries(width, m, variant, lifted, scale):
    abc = order(m, variant)
    seq = pitches(abc, lifted)
    room = width-1-sum(seq)
    base = mass(seq, scale)
    out = []
    for u in range(1, min(1+room//3, m+5)):
        for v in range(u, min(2*m+1, 1+(room-u)//2)):
            lo = v+(room-u)%2
            hi = min(room-u-v, 4*m+3)
            hi -= (hi-lo)%2
            if hi >= lo:
                w = base*S[scale*u]*S[scale*v]//(Q*Q)
                out.append((w*S[scale*lo]//Q, w*S[scale*hi]//Q, w, lo, hi, abc+(u, v)))
    return out


def nearest(width, target, variant, lifted, scale):
    out = []
    weights = S3 if scale == 3 else S
    for m in range(6, 55):
        estimate = mass(pitches(order(m), lifted), scale)
        if estimate*8 > target << 30:
            continue
        if estimate < target*3:
            break
        e = entries(width, m, variant, lifted, scale)
        if not e:
            break
        if e[0][0] > 2*target:
            continue
        lower = upper = None
        for b, d, w, lo, hi, lead in e:
            if d < target:
                if lower is None or d > lower[1]:
                    lower = target-d, d, lead+(hi,)
            elif b > target:
                if upper is None or b < upper[1]:
                    upper = b-target, b, lead+(lo,)
            else:
                t = bisect_left(weights, target*Q//w, lo, hi+1)
                t += (t-lo)%2
                for k in (t-2, t):
                    if k >= lo:
                        g = w*weights[k]//Q
                        out.append((abs(target-g), g, lead+(k,)))
        if upper:
            out.append(upper)
        if lower:
            out.append(lower)
        if lower and lower[1]*1000 < target and not upper:
            break
    out.sort()
    if scale == 3:
        # The third pitch dominates. Rerank shortlisted proposals by all three.
        corrected = []
        for _, _, recipe in out[:32]:
            seq = runs(*recipe[:3])+recipe[3:]
            g = sum(mass(seq, j) for j in (1, 2, 3))
            corrected.append((abs(target-g), g, recipe))
        return sorted(corrected)
    return out


def fit(width, cap, residual, exponent, scale=1, keys=()):
    lifted = bool(keys)
    limits = cap if lifted else cap[:(width+1)//2]
    current = (0,)*len(limits)
    steps = []
    top, bonus, weight, factor = (36, 9, 8, 80) if lifted else (45, 12, 9, 100)
    while abs(residual) > Q >> exponent and len(steps) < 60:
        sign = 1 if residual > 0 else -1
        target = abs(residual)
        options = []
        for variant in (0, 2, 3, 5, 6, 7, 9):
            for i, (err, g, recipe) in enumerate(nearest(width, target, variant, lifted, scale)):
                if i > top or (options and i > bonus):
                    break
                if options and err*factor > target and err*3 > options[0][1]*5:
                    break
                if err*10 > 9*target:
                    break
                p = polynomial(width, recipe, lifted)
                if lifted:
                    field = lift(p)
                    p = tuple(field[k] for k in keys)
                trial = tuple(a+sign*b for a, b in zip(current, p))
                if any(abs(x) > lim for x, lim in zip(trial, limits)):
                    continue
                load = max(1024*abs(x)//lim for x, lim in zip(trial, limits))
                options.append((load+i*weight, err, 0 if lifted else load, g, trial, recipe))
            if options:
                break
        if not options:
            break
        _, _, _, g, current, recipe = min(options)
        residual -= sign*g
        steps.append((sign*recipe[0],)+recipe[1:])
    return tuple(steps), current


def sieve_cap():
    roots = tuple(range(-12, 13, 4))
    p = product(runs(15, 8, 5))
    x0 = (256-len(p))//2
    layers = []
    for n in range(8):
        coeff = Counter()
        for subset in combinations(roots, n):
            delta = x0+sum(subset)
            for i, w in enumerate(p):
                coeff[i+delta] += w
        layers.append(coeff)
    caps = tuple(128-max(abs(c[i]) for c in layers) for i in range(256))
    return tuple(map(min, caps, reversed(caps)))


def orbit_denominator():
    counts = Counter({0: 2})
    for j in range(-127, 128):
        for pitch in (1, 2, 3):
            counts[pitch*j] += 2+(0 < abs(j) <= 14)
    x, y = 89, 23
    for _ in range(6):
        for a, b in ((x, y), (y, x)):
            for u, v, _ in api["_null_pattern"]():
                counts[a+u+2*(b+v)] += 1
        x, y = x-y, x
    radius = max(counts)
    return measure(tuple(counts[i] for i in range(-radius, radius+1)))


def recipes():
    cap = sieve_cap()
    D = measure((1,)*256)
    for k in (1, 4):
        yield f"sieve{k}", fit(256, cap, D*10*k//9 >> 126, 241)[0]
    p = place(255, product(runs(16, 11, 6, 3, 1)))
    cap = tuple(128*(2+(0 < abs(t) <= 14))-abs(u) for t, u in enumerate(p, -127))
    D = orbit_denominator()
    yield "orbit", fit(255, cap, D*10//9 >> 126, 200, scale=3)[0]
    counts = tuple(1+(abs(2*i-703) < 370)+(abs(2*i-703) < 240) for i in range(704))
    p = place(704, product(runs(23, 12, 2)))
    D = measure(counts)+measure(tuple(map(abs, p)))//2
    for u in (105, 175):
        cap = tuple(128*n for n in counts)
        yield f"count{u}", fit(704, cap, D*u//99 >> 126, 362)[0]
    counts = tuple(2+(abs(2*i-761) < 524) for i in range(762))
    D = measure(counts)
    p = place(762, product(runs(29, 18, 11, 1)))
    q = place(762, product(runs(29, 19, 12, 1)))
    cap = tuple(128*n-max(abs(u), abs(v)) for n, u, v in zip(counts, p, q))
    yield "tie", fit(762, cap, D >> 127, 377)[0]
    target = ((1000*D-isqrt(10597*D*D)//2)//99) >> 126
    cap = tuple(128*n-abs(u) for n, u in zip(counts, p))
    yield "root", fit(762, cap, target, 367)[0]
    h = lift(product(runs(41, 27, 16, 3)))
    sites = sorted((15*x+y, x, y) for x, y in h if 15*x+y >= 0)
    counts = { (x, y): max(1+(j < 205), (abs(h[x, y])+127)//128)+(j < 69)
               for j, (t, x, y) in enumerate(sites) }
    D = sum(counts[x, y]*C[2*t+1] for t, x, y in sites)
    keys = tuple((x, y) for t, x, y in sites if 2*t+1 < 490)
    cap = tuple(128*counts[k] for k in keys)
    steps, f = fit(490, cap, D*250//99 >> 126, 303, keys=keys)
    yield "zenith250", steps
    cap = tuple(128*counts[k]-max(abs(u), abs(h[k])) for k, u in zip(keys, f))
    yield "zenith175", fit(490, cap, D*175//99 >> 126, 303, keys=keys)[0]


if __name__ == "__main__":
    assert __debug__
    table = dict(recipes())
    for key, value in table.items():
        assert value == api["_STEPS"][key], key
    assert table == api["_STEPS"]
    print("PASS", len(table), "frozen profile recipes")
