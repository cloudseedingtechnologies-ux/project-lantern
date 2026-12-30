"""Sealed physical inputs. Python 3 standard library, no readers or score oracles."""

import hashlib

# (family, primitive first component, projected support, low J, high J,
#  construction, profile, order, extra factors)
# For an extra factor (u,v,d), multiply by u + v T**d.
PLAN = (
    ("mask_edge", 15, 221, 304, 305, "tie", 0, 0, ()),
    ("old_mask", 15, 238, 260, 261, "two_ties", 0, 0, ()),
    ("reserve_68", 15, 286, 304, 305, "tie", 0, 0, ()),
    ("old_63", 15, 308, 309, 310, "tie", 0, 0, ()),
    ("reserve_49", 15, 402, 404, 405, "tie", 0, 0, ()),
    ("reserve_38", 15, 496, 504, 505, "tie", 0, 0, ()),
    ("near_ties", 7, 512, 515, 516, "near", 24, 53, ()),
    ("full_cost", 15, 559, 559, 560, "mixed", 24, 60, ((1,1,8),)),
    ("old_33", 15, 559, 561, 562, "tiny", 24, 59, ((1,-1,19),)),
    ("reserve_19", 7, 895, 903, 904, "mixed", 38, 69, ()),
    ("max_single", 7, 897, 897, 898, "tiny", 38, 70, ()),
    ("capacity", 4, 1023, 1024, 1025, "mixed", 38, 74, ()),
    ("empty_scores", 7, 1024, 1200, 2048, "zero", 0, 0, ()),
    ("three_roots", 3, 915, 938, 940, "mixed", 24, 53,
     ((2,-1,180),(2,-1,123),(2,-1,91))),
    ("both_signs", 3, 947, 1000, 1001, "mixed", 24, 58,
     ((2,-1,208),(-1,2,179))),
    ("sparse_roots", 3, 1000, 1018, 1024, "sparse", 24, 60,
     ((2,-1,190),(2,-1,133))),
)

# Chosen using only integer coefficient mass. See README for construction.
STEPS = {
    0: (),
    24: (1,1,2,3,3,5,4,7,6,9,8,11,5,13,17,19,14,11,23,12,16,10,7,4,
         2,1,13,15,9,10,3,6,8,7,4,5,2,20,18,22,1,21,17,12,19,14,16,
         9,15,6,3,13,4,2,10,11,1,8,7,5),
    38: (1,1,2,3,3,5,4,7,6,9,8,11,5,13,17,19,14,11,23,29,10,7,4,15,
         25,1,31,27,2,13,16,12,18,26,1,3,15,9,12,27,21,33,6,14,2,10,
         8,22,9,17,5,7,19,37,4,23,11,13,20,6,32,10,24,21,3,16,17,15,
         11,5,7,4,28,18),
}


class Draw:
    def __init__(self, seed, index):
        self.prefix = b"scoped-roll-v1\0" + bytes([index]) + seed
        self.block = 0
        self.pool = b""

    def choose(self, n):
        limit = (1 << 32) // n * n
        while True:
            if not self.pool:
                self.pool = hashlib.shake_256(
                    self.prefix + self.block.to_bytes(8, "little")).digest(512)
                self.block += 1
            x = int.from_bytes(self.pool[:4], "little")
            self.pool = self.pool[4:]
            if x < limit:
                return x % n

    def signed(self):
        return 2 * self.choose(2) - 1

    def shuffle(self, xs):
        for i in range(len(xs)-1, 0, -1):
            j = self.choose(i+1)
            xs[i], xs[j] = xs[j], xs[i]


def _coeffs(profile, order, extras):
    if not order:
        return []
    factors = [(1,-1,d) for d in STEPS[profile][:order]]
    z = [1]
    for u,v,d in factors + list(extras):
        w = [0] * (len(z) + d)
        for i,c in enumerate(z):
            w[i] += u*c
            w[i+d] += v*c
        z = w
    return z


def _scores(rng, g, p, mode, z):
    # Keep at least two physical keys for each score even near the grid edge.
    top = 128*(g+1) - g
    start = rng.choose(2*top+2-len(z)) - top
    coeff = {start+i:c for i,c in enumerate(z) if c}
    fill = [i for i in range(-top,top+1) if i not in coeff]
    rng.shuffle(fill)
    if not len(coeff) <= p <= len(coeff)+len(fill):
        raise AssertionError("support")
    scores = list(coeff) + fill[:p-len(coeff)]
    rng.shuffle(scores)
    step = 4 if mode in ("tie","two_ties","near") else 2 if mode=="zero" else 1
    counts = {s:max(step,(abs(coeff.get(s,0))+127)//128) for s in scores}
    if step == 4 and max(counts.values()) != 4:
        raise AssertionError("lattice")
    # Fill singletons first so both members can realize their key counts.
    order = sorted(scores, key=lambda s: counts[s])
    remaining = 2048-sum(counts.values())
    if remaining<0 or remaining%step:
        raise AssertionError("row cost")
    for j in range(remaining//step):
        counts[order[j%p]] += step
    return counts, coeff


def _sums(mode, c, n, s):
    if mode=="zero":
        return (0,0,0,0)
    if mode in ("tie","two_ties","near"):
        m = n//4
        if mode=="two_ties":
            return (257*m, -259*m, 0, 0)
        return (257*m+c, -259*m, 383*m, -509*m)
    if mode=="tiny":
        return (c,-c,c,c)
    if mode=="mixed":
        return (c,96*n, -95*n+(s%5), (55+s%17)*n)
    if mode=="sparse":
        return (c,96*n,0,0)
    raise AssertionError("mode")


def _lanes(rng, mode, c, n, s):
    channels = []
    for target in _sums(mode,c,n,s):
        low, k = divmod(target,n)
        a = [low+1]*k + [low]*(n-k)
        rng.shuffle(a)
        if target==0 and n>1:
            a[0] = rng.signed()*(1+rng.choose(128))
            a[-1] = -a[0]
        if min(a) < -128 or max(a) > 128:
            raise AssertionError("lane")
        channels.append(a)
    return list(zip(*channels))


def _keys(rng, g, s):
    x0 = max(-128,-((128-s)//g))
    x1 = min(128,(s+128)//g)
    a = rng.choose(x1-x0+1)
    b = rng.choose(x1-x0)
    x, u = x0+a, x0+b+(b>=a)
    return (x,s-g*x),(u,s-g*u)


def _pair(rng, spec):
    family, g, p, j0, j1, mode, profile, order, extras = spec
    counts, coeff = _scores(rng, g, p, mode, _coeffs(profile,order,extras))
    eligible = [s for s,n in counts.items() if n>=2]
    rng.shuffle(eligible)
    if len(eligible)<j1-p:
        raise AssertionError("split")
    axes = (rng.signed(), rng.signed())
    swap = rng.choose(2)
    def transform(x,y):
        a,b = axes[0]*x,axes[1]*y
        return (b,a) if swap else (a,b)
    perm = list(range(4))
    rng.shuffle(perm)
    signs = [rng.signed() for _ in range(4)]
    def transform_lanes(v):
        return tuple(signs[i]*v[j] for i,j in enumerate(perm))

    q = [(t*g,t) for t in range(1, min(4,16//(g+1))+1)]
    q += [(1,0),(0,1)]
    more = [(g-1,1), (g,-1), (1,g), (g,0), (0,16), (15,-1)]
    rng.shuffle(more)
    for v in more:
        if len(q)<6 and v not in q:
            q.append(v)
    queries = [transform(h*a,h*b) for a,b in q for h in (1,-1)]

    blocks = []
    for s,n in counts.items():
        keys = tuple(transform(*k) for k in _keys(rng,g,s))
        lanes = [transform_lanes(v) for v in _lanes(rng,mode,coeff.get(s,0),n,s)]
        blocks.append((s,keys,lanes))
    for size in (j0,j1):
        split = set(eligible[:size-p])
        rows = [keys[int(i==0 and s in split)]+v
                for s,keys,vs in blocks for i,v in enumerate(vs)]
        rng.shuffle(rows)
        yield rows,list(queries)


def cases(seed_bytes):
    """Yield independent lists for every wire, with the marked ray first."""
    if type(seed_bytes) is not bytes or not seed_bytes:
        raise ValueError("supply nonempty bytes")
    for i, spec in enumerate(PLAN):
        for side, (rows, queries) in enumerate(_pair(Draw(seed_bytes,i),spec)):
            yield f"scoped_{2*i+side:02d}",spec[0],rows,queries
