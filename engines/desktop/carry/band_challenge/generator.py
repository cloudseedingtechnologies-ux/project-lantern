"""Band v1. Four synthetic two-plane streams, independent of any reader."""
from collections import Counter
from decimal import Context, Decimal as D, localcontext
from random import Random


_QUADRATIC = [((8, 9), 3), ((4, 5), 3), ((2, 3), 3), ((1, 2), 3)]
_QUARTIC = [((t, t, t, t+1), n) for t, n in
            ((22, 2), (16, 3), (12, 3), (10, 2), (8, 2), (6, 3),
             (5, 2), (4, 2), (3, 2), (2, 4))]
_QUARTIC += [((1, 2, 2, 2), 3), ((1, 1, 1, 2), 4)]
_SEXTIC = [((7, 8, 8, 8, 8, 8), 2), ((6, 7, 7, 7, 7, 7), 3)]


def _poly(steps):
    # Center all stencils at -1/2. Even orders are symmetric, odd ones odd.
    assert sum(steps) % 2
    p = {-(sum(steps)+1)//2: 1}
    for h in steps:
        q = Counter()
        for x, u in p.items():
            q[x+h] += u
            q[x] -= u
        p = {x: u for x, u in q.items() if u}
    return p


def _larger_root(v, k):
    a = D("0.99")*sum(u*u for u in v)
    b = D(sum(u*t for u, t in zip(v, k)))
    c = D(sum(t*t for t in k))
    return (b+(b*b-a*c).sqrt())/a


def _counts(cross, layer, side, v, k):
    source = _poly((1,)*13)
    counts = Counter({x: (max(map(abs, v))*abs(c)+127)//128 for x, c in source.items()})
    odd = {}
    specs = _QUADRATIC+_QUARTIC
    if cross:
        odd = _poly((1, 2, 4, 8, 32 if layer == 0 else 16))
        counts.update({x: abs(c) for x, c in odd.items()})
        specs += _SEXTIC
    else:
        anchor = (16, 41)[layer]
        counts.update((anchor, -anchor-1))
        specs[-1] = (specs[-1][0], specs[-1][1]+1)

    with localcontext(Context(prec=115)):
        z = (D(1)/512).exp()
        e = {x: z**(D(x)+D("0.5")) for x in range(-128, 128)}
        steps = []
        for spacings, budget in specs:
            move = _poly(spacings)
            counts.update({x: budget*max(0, -c) for x, c in move.items()})
            steps.append((move, budget, sum(e[x]*c for x, c in move.items())))

        target = 2**126*(z-1)**13*z**D("-6.5")/_larger_root(v, k)
        # In the crossed case round the symmetric part to nearest. The two
        # separate odd exchanges then decide the side of the threshold.
        target += steps[-1][2]*(D("0.5") if cross else D(side)/10)
        spare = 1024-counts.total()
        assert spare > 0 and spare % 2 == 0
        pairs = spare//2
        left = target-sum(e[x]*n for x, n in counts.items())
        mass = [e[x]+e[-x-1] for x in range(128)]
        j = max(i for i, w in enumerate(mass) if pairs*w <= left)
        amount = int((left-pairs*mass[j])/(mass[j+1]-mass[j]))
        for x, n in ((j, pairs-amount), (j+1, amount)):
            counts[x] += n
            counts[-x-1] += n
            left -= n*mass[x]
        for move, budget, delta in steps:
            n = int(left/delta)
            if not 0 <= n <= budget:
                raise ArithmeticError("exchange capacity")
            counts.update({x: n*c for x, c in move.items()})
            left -= n*delta
        if cross:
            sign = side*(1-2*layer)
            counts.update({x: sign*c for x, c in odd.items()})
        elif side > 0:
            counts.update(steps[-1][0])
    if counts.total() != 1024 or min(counts.values()) < 0:
        raise ArithmeticError("layer capacity")
    return {x: n for x, n in counts.items() if n}, source


def _build(r, cross):
    if cross:
        v, k = (7, -4, 4, 4), (3, -2, 2, 2)
        shifts = [(r.randint(-3, 3), -r.randint(115, 119)),
                  (r.randint(-3, 3), r.randint(115, 119))]
    else:
        v, k = (5, -8, 2, 2), (2, -4, 1, 1)
        shifts = [(r.randint(-10, 10), -r.randint(71, 124)),
                  (r.randint(-10, 10), r.randint(71, 124))]
    perm = [(i, r.choice((-1, 1))) for i in r.sample(range(4), 4)]
    signs = [-1, 1]
    r.shuffle(signs)
    for side in signs:
        rows = []
        for layer, (dx, dy) in enumerate(shifts):
            counts, source = _counts(cross, layer, side, v, k)
            for x, n in sorted(counts.items()):
                sums = [source.get(x, 0)*s*v[i] for i, s in perm]
                key = (x+dx, dy) if cross else (dy, x+dx)
                for left in reversed(range(n)):
                    row = tuple(r.randint(max(-128, t-128*left), min(128, t+128*left))
                                for t in sums)
                    rows.append(key+row)
                    sums = [t-c for t, c in zip(sums, row)]
        r.shuffle(rows)
        yield tuple(rows)


def generate(seed_bytes):
    """Yield four (name, family, physical) triples in two consecutive pairs."""
    for index, family in enumerate(("cross", "parallel")):
        r = Random(b"band-v1/"+family.encode("ascii")+b"/"+seed_bytes)
        for j, rows in enumerate(_build(r, index == 0)):
            yield f"b{2*index+j:02d}_{family}", family, rows
