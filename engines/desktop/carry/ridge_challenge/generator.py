"""Ridge v1. Small synthetic line-plus-exception boundary controls."""
from collections import Counter
from decimal import Context, Decimal as D, localcontext
from random import Random


# Local tangent, pitches, signed direction, nearest words, root sign,
# maximum exchange order, common right endpoint, off-line coefficients.
_CASES = (
    ("reed", (1, 0), (1,)*11+(2, 2), (1, -2, -3, 4), (1, -2, -3, 4),
     -1, 12, 104, (0,)),
    ("fir", (0, 1), (1,)*13, (1, -4, 8, 12), (0, -1, 2, 3),
     -1, 10, 101, (1, -1)),
    ("pine", (1, -1), (1,)*11+(2,)*4, (7, -4, 4, 4), (3, -2, 2, 2),
     1, 13, 52, (-1, 3, -3, 1)),
)


def _product(spacings):
    # Coefficients of the product of (t^s - 1).
    p = [1]
    for s in spacings:
        p = [a-b for a, b in zip([0]*s+p, p+[0]*s)]
    return p


def _alpha(v, k, sign):
    a = D("0.99")*sum(c*c for c in v)
    b = D(sum(c*d for c, d in zip(v, k)))
    d = D(sum(c*c for c in k))
    return (b+sign*(b*b-a*d).sqrt())/a


def _allocation(case):
    _, tangent, pitches, v, k, root, degree, edge, exceptions = case
    length = sum(pitches)
    origin = -(length//2)
    payload = {origin+i: c for i, c in enumerate(_product(pitches)) if c}
    per = max(map(abs, v))
    counts = Counter({x: (abs(c)*per+127)//128 for x, c in payload.items()})
    # Each displaced row projects to x=0 at the specified tangent query.
    counts[0] += len(exceptions)
    tau = sum(t*t for t in tangent)
    with localcontext(Context(prec=150)):
        z = (D(tau)/512).exp()
        target = 2**126*z**origin/_alpha(v, k, root)
        for h in pitches:
            target *= z**h-1
        moves = []
        for j in range(2, degree+1):
            spacings = [h for h in (128, 64, 32, 16, 8, 4) if h > j]+[j]
            for last in spacings:
                factors = tuple(range(1, j))+(last,)
                # Powers count down from edge, hence (1-t^-s) for each step.
                p = _product(factors)
                move = {edge-i: (-1)**j*c for i, c in enumerate(p) if c}
                cap = 4//tau if last == 128 else 1
                if j == degree and last == j:
                    cap += 1
                counts.update({x: cap*max(0, -c) for x, c in move.items()})
                mass = z**edge
                for h in factors:
                    mass *= 1-z**(-h)
                moves.append((move, mass, cap))

        spare = 2048-counts.total()
        left = target-sum(n*z**x for x, n in counts.items())
        base = max(x for x in range(-128, edge+1) if spare*z**x <= left)
        if not (spare > 0 and base < edge):
            raise ArithmeticError("coarse mass range")
        jump = z**(base+1)-z**base
        shifted = int((left-spare*z**base)/jump)
        counts[base] += spare-shifted
        counts[base+1] += shifted
        left -= spare*z**base+shifted*jump
        for move, mass, cap in moves:
            n = int(left/mass)
            if not 0 <= n <= cap:
                raise ArithmeticError("mass exchange capacity")
            counts.update({x: n*c for x, c in move.items()})
            left -= n*mass
        high = counts.copy()
        high.update(moves[-1][0])
    for c in (counts, high):
        if min(c.values()) < 0 or c.total() != 2048:
            raise ArithmeticError("invalid multiplicity")
        c[0] -= len(exceptions)
    return payload, [counts, high]


def _streams(case, r):
    label, (a, b), _, v, _, _, _, _, coefficients = case
    signed, choices = _allocation(case)
    r.shuffle(choices)
    perm = [(i, r.choice((-1, 1))) for i in r.sample(range(4), 4)]
    direction = tuple(sign*v[i] for i, sign in perm)
    displacement = r.choice((-1, 1))
    if label == "reed":
        offsets = (r.randint(15, 105),)
    elif label == "fir":
        offsets = (-r.randint(1, 12), r.randint(63, 107))
    else:
        step = r.randint(4, 14)
        offsets = tuple(j*step for j in (1, 2, 3, 4))
    center = 51 if label == "pine" else 0
    ox, oy = a*center+r.randint(-10, 10), b*center+r.randint(-10, 10)
    contrast = (r.randint(1, 42), *(r.randint(-42, 42) for _ in range(3)))
    exceptions = [(ox-b*h*displacement, oy+a*h*displacement,
                   *(m*t for t in contrast)) for h, m in zip(offsets, coefficients)]
    for counts in choices:
        rows = exceptions.copy()
        for x, n in sorted(counts.items()):
            remain = [signed.get(x, 0)*t for t in direction]
            for left in reversed(range(n)):
                part = tuple(r.randint(max(-128, t-128*left), min(128, t+128*left))
                             for t in remain)
                rows.append((ox+a*x, oy+b*x)+part)
                remain = [u-c for u, c in zip(remain, part)]
            if any(remain):
                raise ArithmeticError("payload capacity")
        r.shuffle(rows)
        yield tuple(rows)


def generate(seed_bytes):
    """Yield (unique name, family, rows) triples in three consecutive pairs."""
    for i, case in enumerate(_CASES):
        family = case[0]
        r = Random(b"ridge-v1/"+family.encode("ascii")+b"/"+seed_bytes)
        for j, rows in enumerate(_streams(case, r)):
            yield f"r{2*i+j:02d}_{family}", family, rows
