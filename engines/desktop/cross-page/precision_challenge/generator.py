"""Precision v1. Eight synthetic BF16 threshold controls, no reader inputs."""
from collections import Counter
from decimal import Context, Decimal as D, localcontext
from math import comb
from random import Random


# name, per-layer count, final pitch, lane vector, nearest lattice vector,
# mass refinement order, right endpoint, empty central radius, hidden slopes
_SPECS = (
    ("ascent", 2048, 2, (2, -4, 5, 6), (1, -2, 2, 3), 7, 64, -1, ()),
    ("descent", 2048, 1, (1, 4, -8, 12), (0, 1, -2, 3), 6, 74, -1, ()),
    ("fan", 256, 1, (1, -1, -1, 1), (2, -2, -2, 2), 4, 98, 6, tuple(range(-3, 4))),
    ("tilt", 512, 1, (1, 2, -2, 1), (1, 2, -2, 1), 5, 94, 7, (-6, -1, 5)),
)


def _dot(u, v):
    return sum(a*b for a, b in zip(u, v))


def _alpha(v, k):
    a = D("0.99")*_dot(v, v)
    b = D(_dot(v, k))
    c = D(_dot(k, k))
    return (b-(b*b-a*c).sqrt())/a


def _stencil(steps):
    p = {(0, 0): 1}
    for dx, dy in steps:
        q = Counter()
        for (x, y), c in p.items():
            q[x+dx, y+dy] += c
            q[x, y] -= c
        p = {key: c for key, c in q.items() if c}
    return p


def _layer(spec, side):
    # Make a low or high denominator by positive exchanges at a common right edge.
    _, length, h, v, k, order, edge, radius, _ = spec
    with localcontext(Context(prec=120)):
        z = (D(1)/512).exp()
        weights = {i: z**i for i in range(-128, 129)}
        field = _stencil([(1, 0)]*12+[(h, 0)])
        signed = {x-7: tuple(c*a for a in v) for (x, _), c in field.items()}
        counts = Counter({x: (max(map(abs, u))+127)//128 for x, u in signed.items()})
        counts.update(range(-radius, radius+1))
        final_delta = z**edge*(1-1/z)**order
        goal = 2**126*z**(-7)*(z-1)**12*(z**h-1)/_alpha(v, k)
        goal += side*final_delta/50

        exchanges = []
        for j in range(2, order+1):
            for m in (128, 64, 32, 16, 8, 4, 2, 1):
                budget = 4 if m == 128 else 1
                if j == order and m == 1:
                    budget += 1
                move = Counter()
                for i in range(j):
                    c = (-1)**i*comb(j-1, i)
                    move[edge-i] += c
                    move[edge-i-m] -= c
                for x, c in move.items():
                    counts[x] += budget*max(0, -c)
                exchanges.append((move, budget, z**edge*(1-1/z)**(j-1)*(1-z**(-m))))

        spare = length-counts.total()
        remain = goal-sum(weights[x]*n for x, n in counts.items())
        base = max(x for x, w in weights.items() if w*spare <= remain)
        if not (spare > 0 and base < edge):
            raise ArithmeticError("coarse range")
        step = weights[base+1]-weights[base]
        moved = int((remain-spare*weights[base])/step)
        counts[base] += spare-moved
        counts[base+1] += moved
        remain -= spare*weights[base]+moved*step
        for move, budget, delta in exchanges:
            amount = int(remain/delta)
            if not 0 <= amount <= budget:
                raise ArithmeticError("exchange range")
            for x, c in move.items():
                counts[x] += c*amount
            remain -= amount*delta
        if side > 0:
            counts.update(exchanges[-1][0])
        if counts.total() != length or min(counts.values()) < 0:
            raise ArithmeticError("multiplicity")
        return counts, signed


def _stream(r, spec, side):
    family, _, _, _, _, _, _, _, slopes = spec
    counts, signed = _layer(spec, side)
    perturb = _stencil([(-j, 1) for j in slopes]) if slopes else {}
    contrast = (r.randint(1, 7), *(r.randint(-7, 7) for _ in range(3)))
    perm = [(j, r.choice((-1, 1))) for j in r.sample(range(4), 4)]
    ox, oy = r.randint(-20, 20), r.randint(-20, 20)
    rows = []
    for y in range(len(slopes)+1):
        for x, n in sorted(counts.items()):
            if not n:
                continue
            bump = perturb.get((x, y), 0)
            w = signed.get(x, (0, 0, 0, 0))
            total = [s*(w[j]+bump*contrast[j]) for j, s in perm]
            a, b = {"ascent": (x, x), "descent": (x, -x),
                    "fan": (x, y), "tilt": (-y, x)}[family]
            for left in reversed(range(n)):
                part = tuple(r.randint(max(-128, t-128*left), min(128, t+128*left))
                             for t in total)
                rows.append((a+ox, b+oy)+part)
                total = [t-p for t, p in zip(total, part)]
    r.shuffle(rows)
    return tuple(rows)


def generate(seed_bytes):
    """Yield eight unique (name, family, rows) triples in a fixed design order."""
    for index, spec in enumerate(_SPECS):
        family = spec[0]
        r = Random(b"precision-v1/"+family.encode("ascii")+b"/"+seed_bytes)
        sides = [-1, 1]
        r.shuffle(sides)
        for j, side in enumerate(sides):
            yield f"p{2*index+j:02d}_{family}", family, _stream(r, spec, side)
