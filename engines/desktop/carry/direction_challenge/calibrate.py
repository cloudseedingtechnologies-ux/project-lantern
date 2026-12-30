"""Optional reproduction of the integer recipes. Generation does not call this."""
from bisect import bisect_left
from decimal import Decimal, Context, localcontext
from functools import lru_cache
from pathlib import Path
from runpy import run_path


# Centered masses. Arithmetic here chooses integers and supplies no certificates.
Q = 1 << 535
with localcontext(Context(prec=177)):
    z = (Decimal(1)/1024).exp()
    S, C = [0], [2*Q]
    for d in range(1, 514):
        a, b = z**d, z**-d
        S.append(int((a-b)*Q))
        C.append(int((a+b)*Q))


def prefix(m):
    j = (618*m+500)//1000
    return tuple(h for k in (m-1, j-1, m-j-1) for h in range(1, k+1))


@lru_cache(None)
def poly(steps):
    if not steps:
        return (1,)
    p, pad = poly(steps[:-1]), (0,)*steps[-1]
    return tuple(a-b for a, b in zip(pad+p, p+pad))


@lru_cache(None)
def entries(width):
    """Cumulative products with a parity-constrained interval for the last pitch."""
    out = []
    for m in range(7, 36):
        seq = prefix(m)
        room = width-1-sum(seq)
        if room < 3:
            break
        mass = Q
        for h in seq:
            mass = mass*S[h]//Q
        for u in range(1, min(1+room//3, m+3)):
            for v in range(u, min(1+(room-u)//2, 2*m)):
                lo = v+(room-u)%2
                hi = min(room-u-v, 4*m-1)
                hi -= (hi-lo)%2
                if lo <= hi:
                    b = mass*S[u]*S[v]//(Q*Q)
                    out.append((b*S[lo]//Q, b*S[hi]//Q, lo, hi, b, (m, u, v)))
    return out


def nearest(width, target):
    near = []
    low = high = None
    for a, z, lo, hi, b, seq in entries(width):
        if target > z:
            if low is None or z > low[1]:
                low = (target-z, z, seq+(hi,))
        elif target < a:
            if high is None or a < high[1]:
                high = (a-target, a, seq+(lo,))
        else:
            h = bisect_left(S, target*Q//b, lo, hi+1)
            h += (h-lo)%2
            for j in (h-2, h):
                if j >= lo:
                    value = b*S[j]//Q
                    near.append((abs(target-value), value, seq+(j,)))
    if high:
        near.append(high)
    if low:
        near.append(low)
    return sorted(near)


def stencil(width, m, u, v, h):
    p = poly(prefix(m)+(u, v, h))
    n = width-len(p)
    assert n >= 0 and not n % 2
    pad = (0,)*(n//2)
    return pad+p+pad


def tune(width, residual, exponent, cap):
    """Greedy search balancing reduction in residual against peak coefficient."""
    main = (0,)*width
    steps = []
    while abs(residual) > Q >> exponent and len(steps) < 50:
        near = nearest(width, abs(residual))
        choices = []
        for i, (err, d, seq) in enumerate(near):
            if i > 10 and choices:
                break
            if d >= abs(residual)*2:
                continue
            if choices and err*70 > abs(residual) and err*2 > near[0][0]*3:
                break
            sign = 1 if residual > 0 else -1
            p = stencil(width, *seq)
            new = tuple(a+sign*b for a, b in zip(main, p))
            peak = max(map(abs, new))
            if peak <= cap:
                choices.append((peak+2*i, err, peak, sign, d, seq, new))
        if not choices:
            break
        _, _, _, sign, d, seq, main = min(choices)
        residual -= sign*d
        m, u, v, h = seq
        steps.append((sign*m, u, v, h))
    assert abs(residual) <= Q >> exponent
    return tuple(steps)


def mass(width):
    return sum(C[i] for i in range(1, width, 2))


def recipes():
    for g in (2, 4, 9, 11, 16, 18, 20, 22, 24):
        target = mass(256)*g*10//99
        yield g, tune(256, target >> 126, 227, 128 if g in (9, 11) else 180)

    # The other arm's representative has the same magnitude under negation.
    cross = sum(C[next(abs(v) for v in range(-5, 6, 2) if (2*i-v) % 5 == 0)]
                for i in range(1, 512, 2))
    yield "twin", tune(512, 2*(mass(512)+cross)*10//9 >> 126, 303, 180)
    yield "tangent", tune(400, (5*mass(400)+mass(48))*4//3 >> 126, 272, 160)
    yield "slant", tune(204, (5*mass(204)+mass(4))*4//3 >> 126, 201, 160)


if __name__ == "__main__":
    frozen = run_path(str(Path(__file__).with_name("generator.py")))["_STEPS"]
    assert __debug__ and dict(recipes()) == frozen
    print("PASS", len(frozen), "integer recipes")
