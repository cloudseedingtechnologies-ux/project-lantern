"""Separate offline integer truth enclosures. No producer or referee imports."""

from functools import cache
from itertools import product
from math import factorial
from records import check

RESOLUTION = 640
UNIT = 1 << RESOLUTION
TICK = 1 << 126
check((55 * 4**193 << 704) < factorial(193), 'Taylor tail')


@cache
def floor_weight(t):
    check(-2048 <= t <= 2048, 'product range')
    if t == 0:
        return UNIT
    scale = 1 << 704
    lo = hi = scale
    for j in range(192, 0, -1):
        a, b = (lo, hi) if t >= 0 else (hi, lo)
        lo = scale + a * t // (512 * j)
        hi = scale - ((-b * t) // (512 * j))
    floor = (lo - 1) >> 64
    check(floor == (hi + 1) >> 64, ('ambiguous floor', t))
    return floor


def units(word):
    check(type(word) is int and 0 <= word < 65536 and (word & 0x7F80) != 0x7F80, 'BF16')
    field = word & 32767
    exponent, mantissa = divmod(field, 128)
    amount = (128 + mantissa) << (exponent - 1) if exponent else mantissa
    return -amount if word & 32768 else amount


def nearest(num, den, signed_zero=False, clip=False):
    magnitude = abs(num)
    a, b = 0, 0x3f80 if clip else 0x7f7f
    while b > a + 1:
        t = (a + b) // 2
        if units(t) * den <= magnitude:
            a = t
        else:
            b = t
    best = min((a, b), key=lambda w: (abs(units(w) * den - magnitude), w % 2))
    return best | (0x8000 if num < 0 and (best or signed_zero) else 0)


def square_bounds(lo, hi):
    return (0 if lo <= 0 <= hi else min(lo*lo, hi*hi)), max(lo*lo, hi*hi)


class Truth:
    def __init__(self, groups, q):
        sums = [[0, 0] for _ in range(5)]
        for k, vals in groups.items():
            power = floor_weight(q * k)
            for x, out in zip(vals, sums):
                out[0] += power * x + (min(0, x) if k else 0)
                out[1] += power * x + (max(0, x) if k else 0)
        self.sums = sums
        dl, dh = sums[0]
        base = next(iter(groups.values()))
        self.box = []
        self.closest = []
        for i, (l, h) in enumerate(sums[1:], 1):
            if all(v[i] * base[0] == v[0] * base[i] for v in groups.values()):
                ln = hn = base[i] * TICK
                ld = hd = base[0]
            else:
                ln, hn = l * TICK, h * TICK
                ld = dh if l >= 0 else dl
                hd = dl if h >= 0 else dh
            low = nearest(ln, ld, True)
            check(low == nearest(hn, hd, True), 'ambiguous nearest')
            self.closest.append(low)
            self.box.append((ln, ld, hn, hd))
        self.feasible = self.passes(self.closest)

    def passes(self, words):
        check(len(words) == 4, 'word count')
        dl, dh = self.sums[0]
        el = eh = tl = th = 0
        for w, (l, h) in zip(words, self.sums[1:]):
            z = units(w)
            a, b = square_bounds(l * TICK, h * TICK)
            tl += a
            th += b
            a, b = square_bounds(l * TICK - max(z*dl, z*dh), h * TICK - min(z*dl, z*dh))
            el += a
            eh += b
        if 100 * eh <= tl:
            return True
        check(100 * el > th, 'ambiguous accuracy')
        return False

    def record(self, row, event):
        nearest_words = [int(x, 16) for x in row['nearest'].split()]
        check(nearest_words == self.closest, 'recorded nearest')
        check(row['feasible'] == ('POSSIBLE' if self.feasible else 'IMPOSSIBLE'), 'feasibility')
        if event['words']:
            check(self.feasible and self.passes(event['words']), 'failed delivery')
        if row['result'] == 'IMPOSSIBLE':
            check(not self.feasible, 'false exclusion')
        diff = bool(event['words']) and list(map(units, event['words'])) != list(map(units, self.closest))
        check(int(row['nonnearest']) == diff, 'nonnearest flag')
        check(int(row['zero_sign']) == (bool(event['words']) and not diff and
              event['words'] != self.closest), 'signed zero flag')

    def normalized(self, t):
        c, frac, radius, mask = t['centers'], t['fraction'], t['radius'], t['mask']
        for j, (ln, ld, hn, hd) in enumerate(self.box):
            r = 0 if mask & (1 << j) else radius
            check((c[j] - r) * ld <= ln << frac and hn << frac <= (c[j] + r) * hd,
                  'normalized enclosure')
        points = [units(w) << frac for w in t['words']]
        endpoints = [(0,) if mask >> i & 1 else (v-radius, v+radius) for i, v in enumerate(c)]
        ok = all(sum((10*(x-y))**2 for x, y in zip(corner, points)) <= sum(x*x for x in corner)
                 for corner in product(*endpoints))
        check(ok == t['ok'], 'normalized corner')

    def mass(self, t):
        box = t['box']
        scale = t.get('scale', 1 << t.get('bits', 128))
        check(len(box) == 5, 'mass box shape')
        for (l, h), (a, b) in zip(box, self.sums):
            check(l * UNIT <= a * scale and b * scale <= h * UNIT, 'mass enclosure')
        dl, dh = box[0]
        if dl <= 0:
            check(not t['words'] and not t['ok'], 'mass test')
            return
        words = [nearest((l+h) * TICK, dl+dh, clip=True) for l, h in box[1:]]
        check(t['words'] == words, 'box midpoint proposal')
        z = list(map(units, words))
        ok = True
        for d in (dl, dh):
            lhs = 0
            for (a, b), k in zip(box[1:], z):
                lhs += max((99*x*TICK - 100*d*k)**2 for x in (a, b))
            ok &= lhs <= sum((10*d*k)**2 for k in z)
        check(ok == t['ok'], 'mass corner')


if __name__ == '__main__':
    from records import read_trial
    from collections import Counter
    stats = Counter()
    for s in read_trial():
        for q in s.info['queries']:
            truth = Truth(s.groups, q)
            stats['feasible' if truth.feasible else 'impossible'] += 1
            for (qq, method), z in s.events.items():
                if qq != q:
                    continue
                try:
                    truth.record(s.records[qq, method], z)
                    for t in z['trace']:
                        if 'centers' in t:
                            truth.normalized(t)
                            stats['normalized'] += 1
                        else:
                            truth.mass(t)
                            stats['mass'] += 1
                except Exception:
                    print(s.info['name'], q, method)
                    raise
    print(stats)
