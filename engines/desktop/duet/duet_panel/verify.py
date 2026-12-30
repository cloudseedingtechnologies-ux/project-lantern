"""Duet offline reference. Exact Taylor polynomials and outward integer quotients."""
import argparse
from collections import Counter, defaultdict
from functools import cache
from hashlib import sha256
from itertools import permutations
import json
from math import factorial, prod
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate import cases

FULL = set(range(-16, 17)) - {0}
KIND = {f: 8 for f in ('nulls', 'ballast', 'mirrors', 'shadow', 'fragments', 'dilation')}
N, P, F = 208, 640, 400
DEN = factorial(N) << (9*N)


def need(condition, why):
    if not condition:
        raise ValueError(why)


def digest(b):
    return sha256(b).hexdigest()


def canon(obj):
    return json.dumps(obj, separators=(',', ':'), sort_keys=True)


def aggregate(b):
    need(type(b) is bytes and len(b) == 20480, 'wire')
    h = defaultdict(lambda: [0]*5)
    for k, *v in struct.iter_unpack('<5h', b):
        need(-128 <= k <= 128 and max(map(abs, v)) <= 128, 'range')
        z = h[k]
        z[0] += 1
        for a, t in enumerate(v, 1):
            z[a] += t
    fixed = {}
    for a in range(1, 5):
        total = sum(z[a] for z in h.values())
        if all(2048*z[a] == z[0]*total for z in h.values()):
            fixed[a] = total << (F+115)
    return dict(h), fixed


@cache
def envelope(j):
    # p / (t! 512^t) is the Taylor polynomial through t, evaluated at j/512.
    need(0 <= j <= 4096, 'exponent')
    if not j:
        return 1 << P, 1 << P
    p = power = 1
    for t in range(1, N+1):
        power *= j
        p = 512*t*p + power
    u = (p << P) // DEN
    return u, u+2


def intervals(h, fixed, q):
    lower, upper = [0]*5, [0]*5
    for k, row in h.items():
        a, b = envelope(2048+q*k)
        for i, x in enumerate(row):
            lower[i] += x * (a if x >= 0 else b)
            upper[i] += x * (b if x >= 0 else a)
    need(0 < lower[0] <= upper[0], 'denominator')
    out = []
    for i in range(1, 5):
        if i in fixed:
            a = b = fixed[i]
        else:
            a = (lower[i] << (126+F)) // (lower[0] if lower[i] < 0 else upper[0])
            b = -((-upper[i] << (126+F)) // (lower[0] if upper[i] > 0 else upper[0]))
            need(a > 0 or b < 0, 'ambiguous sign')
        need(a <= b, 'interval')
        out.append((a, b))
    return out


def nearest(x):
    # Strip the low bits below one BF16 spacing. At a binade transition,
    # significand 256 naturally becomes 128 in the next exponent field.
    shift = max(0, abs(x).bit_length()-F-8)
    unit = 1 << (F+shift)
    m, rem = divmod(abs(x), unit)
    tie = 2*rem == unit
    if 2*rem > unit or (tie and m % 2):
        m += 1
    unsigned = shift*128 + m
    need(unsigned <= 0x3f80, 'nearest magnitude')
    return unsigned | (0x8000 if x < 0 else 0), tie, m*unit*(-1 if x < 0 else 1)


def squared(a, b):
    return (0 if a <= 0 <= b else min(a*a, b*b)), max(a*a, b*b)


def certify(bounds):
    words = []
    ties = n0 = n1 = e0 = e1 = 0
    for a, b in bounds:
        w, tie, z = nearest(a)
        v, other, _ = nearest(b)
        need(w == v and (a == b or not (tie or other)), 'ambiguous rounding')
        words.append(w)
        ties += int(tie)
        lo, hi = squared(a, b)
        n0 += lo
        n1 += hi
        lo, hi = squared(a-z, b-z)
        e0 += lo
        e1 += hi
    if 100*e1 <= n0:
        verdict = 'YES'
    else:
        need(100*e0 > n1, 'ambiguous feasibility')
        verdict = 'IMPOSSIBLE'
    return dict(words=words, ties=ties, decision=verdict), (n0, n1, e0, e1)


def determinant(v):
    return sum((-1)**sum(p[i] > p[j] for i in range(4) for j in range(i+1, 4))
               * prod(row[a] for row, a in zip(v, p, strict=True))
               for p in permutations(range(4)))


def controls(material, hist, fixed, labels):
    def rec(i, q):
        return labels[i]['targets'][str(q)]

    def vectors(i):
        return {k: z[1:] for k, z in hist[i].items()}

    def edits(i):
        a, b = hist[i:i+2]
        need(vectors(i) == vectors(i+1), 'equal signed sums')
        return sorted(b[k][0] - a[k][0] for k in a if a[k][0] != b[k][0])

    for i in range(0, 8, 2):
        a, b = [list(struct.iter_unpack('<5h', o[2])) for o in material[i:i+2]]
        need([x[0] for x in a] == [x[0] for x in b], 'aligned keys')
        need(all(sorted(x[t] for x in a) == sorted(x[t] for x in b)
                 for t in range(1, 5)), 'marginal conservation')
        counts = Counter(a)
        need(all(counts[(k, -u, -v, -w, -x)] == m for (k,u,v,w,x),m in counts.items()),
             'opposing values')
        need(list(fixed[i].values()) == [0]*4 and list(fixed[i+1].values()) == [0]*3,
             'dormant lanes')
        for q in FULL:
            need(rec(i, q)['words'] == [0]*4 and rec(i, q)['decision'] == 'YES', 'zero')
            need(sum(bool(w & 32767) for w in rec(i+1, q)['words']) == 1, 'activated')

    for i in range(8, 16, 2):
        need(edits(i) == [-1600, 1600], 'mass transfer')
        for q in (-1, 1):
            a, b = rec(i, q), rec(i+1, q)
            want = [0]*((14-i)//2) + [1]*((i-6)//2)
            need(a['words'] == b['words'] and sorted(w & 32767 for w in a['words']) == want,
                 'matched subnormals')
            need((a['decision'], b['decision']) == ('YES', 'IMPOSSIBLE'), 'mass decision')

    for i in range(16, 24, 2):
        need(edits(i) == [-128, 128], 'skew')
        need(all(z[0] == hist[i][-k][0] for k,z in hist[i].items()), 'reflected counts')
        lane, = [j-1 for j,x in fixed[i].items() if nearest(x)[1]]
        for q in FULL:
            a, b = rec(i, q), rec(i+1, q)
            need(a['ties'] == 1 and a['words'][lane] != b['words'][lane], 'broken midpoint')
            need(a['words'][lane] % 2 == 0, 'nearest even')

    for i, order in zip(range(24, 32, 2), (21, 24, 24, 31), strict=True):
        h, g = hist[i:i+2]
        lane, = fixed[i]
        need(fixed[i][lane] == 0 and fixed[i+1][lane] != 0, 'mask change')
        need(h.keys() == g.keys() and all(z[j] == g[k][j] for k,z in h.items()
                 for j in range(5) if j != lane), 'only mask changed')
        for j in range(1,5):
            if j != lane:
                degree = next(t for t in range(order+2) if sum(k**t*z[j] for k,z in h.items()))
                need(degree in (order, order+1), 'moment order')
        for q in (-1, 1):
            a, b = rec(i, q), rec(i+1, q)
            signs = [w for j,w in enumerate(a['words'], 1) if j != lane]
            need(set(signs) == {0, 32768}, 'signed underflow')
            need(signs == [w for j,w in enumerate(b['words'], 1) if j != lane], 'same tiny lanes')
            need((a['decision'], b['decision']) == ('IMPOSSIBLE', 'YES'), 'masked decision')

    for i in range(32, 40):
        v = [hist[i][k][1:] for k in sorted(hist[i])]
        need(determinant(v[:2]+v[-2:]) != 0, 'four independent vectors')
        reps = {min(tuple(x), tuple(-a for a in x)) for x in v}
        need(len(reps) == 4 and len(v) > 4, 'partial repetition')

    for i in range(40, 48, 2):
        a, b = [list(struct.iter_unpack('<5h', o[2])) for o in material[i:i+2]]
        mapping = dict((x[0], y[0]) for x,y in zip(a,b,strict=True))
        delta = (mapping[60] - mapping[-60]) // 120
        t = mapping[60]-60*delta
        need(abs(delta) == 2 and all((delta*x[0]+t, *x[1:]) == y
                 for x,y in zip(a,b,strict=True)), 'affine map')
        for q in FULL:
            if abs(q) <= 8:
                need(rec(i, delta*q) == rec(i+1, q), 'address relation')


def challenge(seed):
    need((2 << P) * 8**(N+1) < factorial(N+1), 'Taylor remainder')
    material = list(cases(seed))
    need([o[1] for o in material] == [f for f in KIND for _ in range(8)], 'families')
    need(len({o[2] for o in material}) == len({o[0] for o in material}) == 48, 'identities')
    hist, fixed, labels = [], [], []
    counter = defaultdict(Counter)
    for name, family, b, order in material:
        need(len(order) == 32 and set(order) == FULL and all(type(q) is int for q in order),
             'query order')
        h, constants = aggregate(b)
        hist.append(h)
        fixed.append(constants)
        targets = {}
        for q in order:
            bounds = intervals(h, constants, q)
            record, limits = certify(bounds)
            targets[str(q)] = record
            c = counter[family]
            c[record['decision']] += 1
            c['negative_zero_nearest'] += record['words'].count(32768)
            c['exact_ties'] += record['ties']
            c['exact_zero'] += int(limits[1] == 0)
        labels.append(dict(name=name, family=family, raw=digest(b), order=order, targets=targets))
    controls(material, hist, fixed, labels)
    receipt = dict(seed=seed.hex(), rows=labels)
    compact = dict(seed=seed.hex(), streams=48, requests=1536, addresses=32,
                   groups=dict(counter), keys=list(map(len, hist)),
                   ordered_wire_sha256=digest(b''.join(o[2] for o in material)),
                   targets_sha256=digest((canon(receipt)+'\n').encode()))
    return compact, receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed', default='00'*32)
    parser.add_argument('--targets', action='store_true')
    args = parser.parse_args()
    print(canon(challenge(bytes.fromhex(args.seed))[int(args.targets)]))
