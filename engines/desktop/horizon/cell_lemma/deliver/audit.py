"""Exact, synthetic four-lane BF16 cell audit. Stdlib only, no project imports."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import combinations_with_replacement, product
from functools import lru_cache
import json
from math import comb, factorial, prod
from pathlib import Path

N, TAU, H = 2048, 1 << 126, 1 << 160
GRID = [(5, 307, 29), (32, 41150521332, 3904515723)]
MAX_N = 15
# Inward-rounded peak bands. 1 and 2 certify impossibility, 9 certifies delivery.
BANDS = {5: {1: (39, 56), 2: (78, 82), 9: (283, 299)},
         32: {1: (5206020965, 7528881875), 2: (10412041930, 11026970317),
              9: (37857645140, 40232669333)}}


def check(condition, detail):
    if not condition:
        raise ArithmeticError(detail)


def grid_and_algebra():
    check(4 * (N * 128)**2 == 1 << 38, 'coefficient norm')
    check(2 * N**2 * 2**38 * 2**66 == 2 * TAU, 'divisibility')
    check(256**2 * 257**2 < 513 * 2**24, 'nearest norm')
    check(3 * 257**2 < 4 * 255**2, 'contact upper bound')
    gaps = Counter()
    for e, f in combinations_with_replacement(range(7, 65), 2):
        a, b = max([(7, e), (e, f), (f, 64)], key=lambda x: x[1] - x[0])
        modulus = 1 << (2*b - 14)
        check(3 * 257**2 * 2**(2*a + 2) < modulus <= 2**115, (e, f, a, b))
        gaps[b-a] += 1
    result = {}
    for bits, high, low in GRID:
        d = 2**bits
        def peak(t, s):
            # 4s^2 times the worst gate at this peak on [9.5,10.5].
            return 396*t*t - 8000*t*s + 40297*s*s
        check(19*d < 2*high <= 21*d, bits)
        check(11*low < 10*d < 11*(low+1), bits)
        check(peak(high-1, d) > 0, bits)
        for t, s in [(high, d), (21, 2)]:
            r = 2**104
            check(peak(t, s)*r*r + 4*s*s*(476*r+396) < 0, bits)
        for k, (l, h) in BANDS[bits].items():
            if k == 9:
                check(17*d < 2*l < 2*h < 19*d, bits)
                for t in [l, h]:
                    # 4 times the gate including the worst three other lanes.
                    g = 4*(99*t*t - 1800*t*d + 8100*d*d) + 297*d*d
                    check(g*r*r + 4*d*d*(476*r+396) < 0, bits)
            else:
                x, y = l*(r//d) - 1, h*(r//d) + 1
                check(40*k*r < 33*x and 2*x < (2*k+1)*r < 2*y, (k, bits))
                diff = 100*(k+1)*r - 99*y
                check(diff > 0 and diff**2 > 100*((k+1)**2+3*k*k)*r*r, (k, bits))
        result[str(bits)] = {'big': high, 'tiny': low, 'bands': BANDS[bits],
                             '4_grid_squared_times_gate_high': peak(high, d),
                             '4_grid_squared_times_gate_one_lower': peak(high-1, d)}
    return {'occupied_exponent_pairs_with_padding': sum(gaps.values()),
            'smallest_largest_gap': min(gaps), 'dyadic_numerators': result}


def cells():
    names = ('orbits', 'ordered_magnitudes', 'signed_values', 'word_patterns')
    sums = {}
    direct = Counter()
    qmax, qmin, upper = 0, 10**4, -10**12
    for n in combinations_with_replacement(range(MAX_N + 1), 4):
        q, length = sum(a*a for a in n), sum(n)
        s = q - length
        closed = max(sum(100 - (2*a+b)**2 for a, b in zip(n, signs))
                     for signs in product((-1, 1), repeat=4))
        check(closed == 4*(99-s) and s % 2 == 0, n)
        if s >= 100:
            qmin = min(qmin, q)
            upper = max(upper, (99-s)*512**2 + (396+2*length)*512 + 396)
        else:
            qmax = max(qmax, q)
            check((99-s)*512**2 - (396+2*length)*512 + 396 > 0, n)
        mult = factorial(4)//prod(factorial(v) for v in Counter(n).values())
        for family in ['all', 'mixed_or_zero' if s < 100 else 'uniform_pass',
                       *([str(s)] if s in (98, 100) else [])]:
            c = sums.setdefault(family, Counter())
            c.update(dict(zip(names, [1, mult, mult*2**(4-n.count(0)), mult*16])))
    for n in product(range(MAX_N + 1), repeat=4):
        if sum(a*(a-1) for a in n) <= 98:
            direct.update({'ordered_magnitudes': 1,
                           'signed_values': 2**(4-n.count(0)), 'word_patterns': 16})
    check(all(sums['mixed_or_zero'][k] == v for k, v in direct.items()), direct)
    check([sums['all'][k] for k in names] == [comb(19, 4), 16**4, 31**4, 32**4], sums)
    check(qmax == 119 and qmin == 116, (qmax, qmin))
    check(upper == -512**2 + 440*512 + 396 < 0 < -256**2 + 440*256 + 396, upper)
    return {'counts': sums, 'max_square_mixed': qmax, 'min_square_uniform': qmin,
            'worst_expanded_gate_times_512_squared': upper,
            'strict_pass_and_strict_impossible_word_patterns': direct['word_patterns'] - 16}


def multiply(p, q):
    out = Counter()
    for a, x in p.items():
        for b, y in q.items():
            out[a+b] += x*y
    return out


W = multiply({j: (-1)**(13-j)*comb(13, j) for j in range(14)}, {0: 1, 1: 1})
R = multiply(W, {0: -1, 1: 1})


def template(n, corner):
    a, b = ((2*n-1, 1) if n else (1, -1)) if corner else ((2*n, 0) if n else (0, 1))
    return Counter({j: a*W[j] + b*R[j] for j in range(16)})


def required(vectors):
    return Counter({j: (max(abs(v[j]) for v in vectors)+127)//128
                    for j in set().union(*(v.keys() for v in vectors))})


def split_rows(counts, vectors):
    for j, count in sorted(counts.items()):
        for h in range(count):
            ticks = [v[j]//count + int(h < v[j] % count) for v in vectors]
            yield j, 0, *ticks


def pack(rows):
    wire = bytearray()
    for row in rows:
        check(len(row) == 6 and all(-128 <= v <= 128 for v in row), row)
        value = sum((x+128) << (9*i) for i, x in enumerate(row))
        wire.extend(value.to_bytes(7, 'little'))
    check(len(wire) == 7*N, 'row count')
    return bytes(wire).ljust(20480, b'\x00')


def read(wire, a, b):
    check(len(wire) == 20480 and not any(wire[7*N:]) and 1 <= abs(a)+abs(b) <= 16, 'wire')
    d, v = Counter(), [Counter() for _ in range(4)]
    for pos in range(0, 7*N, 7):
        bits = int.from_bytes(wire[pos:pos+7], 'little')
        row = []
        for _ in range(6):
            bits, x = divmod(bits, 512)
            row.append(x-128)
        check(bits == 0 and max(row) <= 128, row)
        j = a*row[0] + b*row[1]
        d[j] += 1
        for p, t in zip(v, row[2:]):
            p[j] += t
    return d, v


DEG = 180
DEN = 512**(DEG+1)*factorial(DEG+1)
COEFF = [DEN // (512**k*factorial(k)) for k in range(DEG+1)]


@lru_cache(None)
def exp_box(j):
    # The tail after degree 180 is at most two first-omitted terms.
    check(abs(j) <= 2048, j)
    center = 0
    for v in reversed(COEFF):
        center = center*j + v
    pad = 2*abs(j)**(DEG+1)
    check(center > pad, j)
    return center-pad, center+pad


def bounds(poly):
    lo = hi = 0
    for j, v in poly.items():
        u, w = exp_box(j)
        lo += v*(u if v >= 0 else w)
        hi += v*(w if v >= 0 else u)
    return lo, hi


def target(d, v):
    l, h = bounds(d)
    check(l > 0, 'D')
    q, r = bounds(v)
    return q*TAU*H//(l if q < 0 else h), -((-r)*TAU*H//(l if r >= 0 else h))


def independent_boxes(wire, query):
    # A second decoder uses bit slices. Shift the least score to 0 and enclose
    # positive powers of a single T by outward 512-fractional-bit products.
    rows = []
    for j in range(N):
        bits = ''.join(format(b, '08b')[::-1] for b in wire[7*j:7*j+7])
        x, y, *v = [int(bits[k:k+9][::-1], 2)-128 for k in range(0, 54, 9)]
        rows.append((x*query[0]+y*query[1], v))
    first, last = min(r[0] for r in rows), max(r[0] for r in rows)
    scale = 1 << 512
    # Each term is rounded down separately. The omitted tail is < 1 unit.
    base = sum(scale // (factorial(i) << (9*i)) for i in range(61))
    check(2*scale < factorial(61) << (9*61), 'positive tail')
    powers = [(scale, scale)]
    for _ in range(last-first):
        l, h = powers[-1]
        powers.append((l*base//scale, -(-h*(base+62)//scale)))
    d0 = d1 = 0
    v0, v1 = [0]*4, [0]*4
    for k, v in rows:
        l, h = powers[k-first]
        d0 += l
        d1 += h
        for i, a in enumerate(v):
            v0[i] += min(a*l, a*h)
            v1[i] += max(a*l, a*h)
    return [(min((u << 286)//den for den in (d0, d1)),
             max(-((-w << 286)//den) for den in (d0, d1))) for u, w in zip(v0, v1)]


def code(x, minus=False):
    k = abs(x)
    shift = max(k.bit_length()-8, 0)
    check(k % 2**shift == 0 and shift <= 253, x)
    return ((x < 0 or (minus and x == 0)) << 15) | (shift*128 + (k >> shift))


def mag(bits):
    e, m = divmod(bits, 128)
    return (m+128) << (e-1) if e else m


def closest(box, word):
    l, h = box
    raw = word & 32767
    check((l >= 0 if word < 32768 else h < 0), (box, word))
    l, h = (l, h) if l >= 0 else (-h, -l)
    lower = (mag(raw-1) + mag(raw))*H if raw else -1
    upper = (mag(raw+1) + mag(raw))*H
    check(lower <= 2*l <= 2*h <= upper, (box, word))
    check(raw % 2 == 0 or (lower < 2*l and 2*h < upper), 'ties')


def square(l, h):
    return (0 if l <= 0 <= h else min(l*l, h*h)), max(l*l, h*h)


def test(boxes, proposed, verdict, nearest=False):
    lower = upper = 0
    words = []
    for box, n in zip(boxes, proposed):
        l, h = box
        w = code(n, h < 0)
        words.append(f'{w:04x}')
        check(mag(w & 32767) == abs(n), n)
        if nearest:
            closest(box, w)
        u, v = square(l - n*H, h - n*H)
        a, b = square(l, h)
        lower += 100*u - b
        upper += 100*v - a
    check({'pass': upper < 0, 'fail': lower > 0, 'zero': lower == upper == 0,
           'identity': lower <= 0 <= upper}[verdict], (lower, upper, verdict))
    return dict(words=words, nearest_checked=nearest, gate=verdict,
                gate_x_2_320=[lower, upper])


def identity(d, vec, z):
    gate = Counter()
    for v, n in zip(vec, z):
        e = {k: v[k]*TAU - n*d[k] for k in d}
        gate.update({k: 100*t for k, t in multiply(e, e).items()})
        gate.subtract({k: TAU**2*t for k, t in multiply(v, v).items()})
    return not any(gate.values())


# Multipliers of W for the last three coordinates and the first coordinate,
# extra rows, expected nearest magnitudes, and the strict sign of their gate.
AUXILIARY = {'1': {5: 2, -63: -1, -3: -1, -38: 1, -26: 1},
             '2': {5: 4, -60: -1, -28: -1, -52: 1, -35: 1},
             '9': {0: 1}}
PEAK_TESTS = [
    ('big', {3: 19, -40: -1, -35: -1, -10: -1, -61: 1, -9: 1, 10: 1},
     {0: 66, 1: 145, 2: 151, 3: 34, 4: 7, 5: 6, 6: 21, 7: 2,
      9: 161, 10: 625, 32: 24, 33: 60, 34: 23, 35: 9}, [10, 1, 1, 1], 'fail'),
    ('tiny', {-46: 2, -1: -1, 0: -1, 21: -1, -8: 1, 9: 1, 14: 1},
     {0: 65, 1: 187, 2: 80, 3: 63, 4: 10, 6: 27, 7: 397, 8: 909,
      32: 22, 33: 47, 34: 46, 35: 1}, [1, 0, 0, 0], 'pass'),
    ('1lo', {98: 2, -21: -1, -8: -1, -5: -1, -28: 1, -25: 1, 19: 1},
     {0: 90, 1: 112, 2: 154, 3: 40, 4: 672, 5: 481, 6: 9, 7: 6,
      32: 19, 33: 58, 34: 33, 35: 6}, [1, 1, 1, 1], 'pass'),
    ('1hi', {-68: 4, -36: -1, -23: -1, -6: -1, -52: 1, -46: 1, 31: 1},
     {0: 65, 1: 161, 2: 119, 3: 50, 4: 8, 5: 6, 6: 21, 7: 2,
      17: 1011, 18: 72, 32: 37, 33: 34, 34: 40, 35: 5}, [2, 1, 1, 1], 'pass'),
    ('2lo', {-16: 5, -52: -1, -46: -1, 55: -1, -58: 1, -5: 1, 25: 1},
     {0: 79, 1: 124, 2: 158, 3: 32, 4: 11, 5: 3, 6: 24, 7: 1,
      11: 413, 12: 579, 32: 28, 33: 50, 34: 30, 35: 8}, [2, 2, 2, 2], 'pass'),
    ('2hi', {14: 5, -57: -1, -53: -1, 55: -1, -63: 1, 0: 1, 11: 1},
     {0: 66, 1: 164, 2: 113, 3: 52, 4: 10, 6: 27, 8: 503, 9: 535,
      32: 31, 33: 47, 34: 29, 35: 9}, [3, 2, 2, 2], 'pass'),
    ('9lo', {-11: 18, -49: -1, 4: -1, 58: -1, -35: 1, 8: 1, 48: 1},
     {0: 84, 1: 117, 2: 160, 3: 34, 4: 6, 5: 12, 6: 15, 7: 4,
      11: 776, 12: 20, 32: 19, 33: 66, 34: 20, 35: 11}, [9, 1, 1, 1], 'fail'),
    ('9hi', {-7: 19, -61: -1, -50: -1, 7: -1, -57: 1, -26: 1, -23: 1},
     {0: 49, 1: 216, 2: 67, 3: 61, 4: 12, 6: 27, 16: 4, 17: 798,
      32: 30, 33: 38, 34: 45, 35: 3}, [9, 1, 1, 1], 'fail')]


def witnesses(directory):
    records = {}

    def sample(name, rows, query=(1, 0), expected=None):
        wire = pack(rows)
        if directory is not None:
            path = directory / (name + '.bin')
            with path.open('xb') as out:
                out.write(wire)
            check(path.read_bytes() == wire, 'stored bytes')
        d, vec = read(wire, *query)
        if expected is not None:
            check(expected == (d, vec), 'round trip')
        boxes = [target(d, v) for v in vec]
        check(boxes == independent_boxes(wire, query), ('independent boxes', name))
        records[name] = dict(second_decoder_and_power_bounds_agree=True, sha256=sha256(wire).hexdigest(), q=query, x_2_160=boxes, checks=[])
        return d, vec, boxes, records[name]['checks']

    templates = [template(n, corner) for n in range(16) for corner in (False, True)]
    counts = required(templates)
    counts.update({6: 11, 7: 1220})
    check(sum(counts.values()) == N, counts)
    for n in range(16):
        l, h = target(counts, template(n, False))
        check(l > 0 and n*H-H//512 < l <= h < n*H+H//512, (n, l, h))
        l, h = target(counts, template(n, True))
        p = max(n*H-H//2, H//2)
        check(p < l <= h < p+H//512 if n else p-H//512 < l <= h < p, (n, l, h))

    for corner in (False, True):
        for start in (0, 4, 8, 12):
            ns = list(range(start, start+4))
            vec = [template(n, corner) for n in ns]
            for i in [0, 2]:
                vec[i] = Counter({j: -t for j, t in vec[i].items()})
            _, _, boxes, checks = sample(('inward' if corner else 'center')+str(start),
                                          split_rows(counts, vec), expected=(counts, vec))
            proposal = [-ns[0], ns[1], -ns[2], ns[3]]
            s = sum(n*(n-1) for n in ns)
            checks.append(test(boxes, proposal, 'fail' if corner and s < 100 else 'pass', True))

    _, _, boxes, checks = sample('all_underflow', split_rows(counts, [R]*4), expected=(counts, [R]*4))
    checks.append(test(boxes, [0]*4, 'fail', True))

    for name, f, ballast, ns, sign in PEAK_TESTS:
        other = AUXILIARY.get(name[0], {0: 1} if name == 'big' else {})
        vec = [multiply(f, W)] + [multiply(W, other)]*3
        counts = required(vec)
        counts.update(ballast)
        rows = ((j+t, t, *v) for i, (j, _, *v) in enumerate(split_rows(counts, vec))
                for t in [1 if i % 2 else -1])
        _, _, boxes, checks = sample(name, rows, (1, -1), (counts, vec))
        l, h = boxes[0]
        check(all(max(abs(a), abs(b)) < l for a, b in boxes[1:]), name)
        for bits, high, low in GRID:
            if name == 'big':
                start = high - 1
            elif name == 'tiny':
                start = low
            else:
                a, b = BANDS[bits][int(name[0])]
                start = a - 1 if name.endswith('lo') else b
            scale = H >> bits
            # Include worst center displacement, and +2 for the original tiny guard.
            check(start*scale < l-2**56 <= h+2**57 < (start+1)*scale, (name, bits))
        checks.append(test(boxes, ns, sign, True))

    zero = [0]*4
    _, _, boxes, checks = sample('zero', [(0, 0, *zero)]*N)
    checks.append(test(boxes, zero, 'zero', True))
    checks.append(test(boxes, [1, 0, 0, 0], 'fail'))
    d, vec, boxes, checks = sample('normal_endpoint',
                                  [(0, 0, 64, 0, 0, 0)]*1536 + [(0, 0, 65, 0, 0, 0)]*512)
    check(boxes[0] == (257*TAU*H//4,)*2, 'endpoint')
    checks.append(test(boxes, [64*TAU, 0, 0, 0], 'pass', True))

    rows = [(-128, 0, 57, 49, 57, 49)]*1280 + [(0, 0, 55, 35, 55, 35)]*512
    rows += [(128, 0, 45, 45, 45, 45)]*256
    for name, data, z in [('constant', [(0, 0, 10, 0, 0, 0)]*N, [9*TAU, 0, 0, 0]),
                          ('variable', rows, [99*TAU//2]*4)]:
        d, vec, boxes, checks = sample(name, data)
        for delta, verdict in [(0, 'identity'), (1, 'pass'), (-1, 'fail')]:
            proposal = z.copy()
            proposal[0] += delta << (z[0].bit_length()-8)
            check(identity(d, vec, proposal) == (delta == 0), name)
            checks.append(test(boxes, proposal, verdict))
    return records


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--wires', type=Path, help='emit synthetic wires to a new directory')
    args = parser.parse_args()
    if args.wires is not None:
        args.wires.mkdir(mode=0o700)
    print(json.dumps(dict(checks=grid_and_algebra(), cells=cells(), wires=witnesses(args.wires)),
                     sort_keys=True, indent=2))
