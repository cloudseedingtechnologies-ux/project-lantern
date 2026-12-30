"""Independent branch-count formulas for every new reader. No producer imports."""

import json
import sys
import struct
from collections import Counter
from functools import cache

from records import NEAR, QUERIES, PRICE, NEW, check, fee
from physical import floor_weight, nearest, units

sys.path[:0] = [str(NEAR / path) for path in ('finite_audit', 'lens_audit', 'beam_audit', 'port_audit')]
import verify
import adaptive
import lens_ref
import beam_ref
import port_ref


@cache
def table(kind):
    products = sorted({q*k for q in QUERIES for k in range(-128, 129)})
    ranks = {v: i for i, v in enumerate(products)}
    if kind == 'Swift':
        body = b''.join((floor_weight(q*d) >> 160).to_bytes(61, 'little')
                        for q in range(1, 17) for d in range(1, 65))
    else:
        body = b''.join(ranks.get(t, 65535).to_bytes(2, 'little') for t in range(-2048, 2049))
        body += b''.join((floor_weight(t) >> 390).to_bytes(32, 'little') for t in products)
        if kind == 'extended':
            body += (floor_weight(1) >> 160).to_bytes(61, 'little')
    return body.ljust(69649, b'\0')


def rom_key(method):
    if method in ('Root32', 'Deep32', 'Fold32'):
        return 'base'
    return 'Swift' if method == 'Swift' else 'extended'


def boxes(method, stream):
    packet = stream.packets[method]
    args = stream.raw, packet, table(rom_key(method))
    if method == 'Port32':
        return port_ref.layout(*args)
    if method in ('Beam32', 'Round32', 'Shelf32'):
        return beam_ref.layout(*args, method)
    if method == 'Lens32':
        return lens_ref.layout(*args)
    if method == 'Fold32':
        return adaptive.layout(*args)
    if method in ('Root32', 'Deep32'):
        return verify.layout(*args, 4 if method == 'Root32' else 16)
    check(method == 'Swift', 'reader')
    groups = stream.groups
    mask = sum(1 << j for j in range(4) if all(v[j+1] == 0 for v in groups.values()))
    body = bytearray(len(groups).to_bytes(2, 'little') + bytes([mask]))
    for k, (mass, *v) in groups.items():
        body.extend(struct.pack('<hH', k, mass))
        packed = sum((x % (1 << 20)) << (20 * j) for j, x in enumerate(v))
        body.extend(packed.to_bytes(10, 'little'))
    check(packet == body.ljust(15872, b'\0'), 'Swift physical list')
    return {}


def square_add(v, total, counters):
    """The product-width predicate uses input lengths, not square length."""
    check(v.bit_length() <= 511, ('multiplication input', v.bit_length()))
    sq = v*v
    counters['wide'] += int(2 * v.bit_length() > 511)
    counters['wide'] += int(max(sq.bit_length(), total.bit_length()) > 511)
    check((total + sq).bit_length() <= 1023, 'square sum width')
    return total + sq


def gate(box):
    """Count executed operations in the normalized positive and negative tests."""
    center, frac, radius, mask = box
    pos = Counter(Mult=1, LShift=4, BitAnd=4, Compare=1)
    words, terms = [], []
    target = gap = 0
    for j, h in enumerate(center):
        if mask >> j & 1:
            words.append(0)
            continue
        x = abs(h)
        shift = max(frac, x.bit_length() - 8)
        whole, remainder = divmod(x, 1 << shift)
        half = 1 << (shift - 1)
        rounded = remainder > half or (remainder == half and bool(whole % 2))
        sign_set = h < 0 and bool(whole + int(rounded))
        pos.update(abs=2, bit_length=1, Sub=4, max=1, RShift=1, LShift=5, Mult=5,
                   Add=5 + int(rounded) + int(sign_set), BitAnd=int(remainder == half),
                   Compare=2 + int(remainder <= half) + int(h < 0))
        word = nearest(h, 1 << frac)
        z = abs(units(word)) << frac
        check(z == ((whole + int(rounded)) << shift), 'rounding carry')
        words.append(word)
        terms.append((x, z))
        gap = square_add(abs(99*x - 100*z) + 99*radius, gap, pos)
        target = square_add(10*z, target, pos)
    pos['wide'] += int(max(gap, target).bit_length() > 511)
    if gap <= target:
        return words, 'YES', pos, Counter()
    check(bool(terms), 'zero must pass')
    neg = Counter(LShift=1, Sub=1)
    left = right = 0
    for x, z in terms:
        neg.update(Sub=2, abs=1, max=1, Mult=3, Add=3, Compare=1)
        left = square_add(10 * max(0, abs(x-z)-radius), left, neg)
        right = square_add(x+radius, right, neg)
    tiny = max(x+radius for x, z in terms) <= 1 << (frac-1)
    if not tiny:
        neg['Compare'] += 1
        neg['wide'] += int(max(left, right).bit_length() > 511)
    return words, ('IMPOSSIBLE' if tiny or left > right else 'HOLD'), pos, neg


def swift(stream, q):
    """Independent list cost and integer value.

    A key contributes the gap computation, a final failed loop test, and one
    multiply/add per active scalar including mass. Each nonzero chunk adds
    a successful test, minimum, multiplication, shift and subtraction.
    """
    groups = stream.groups
    n = len(groups)
    mask = stream.packets['Swift'][2]
    a = 4 - mask.bit_count()
    if not a:
        return ((0, 0, 0, 0), 330, 2, 15), Counter(), [1]
    order = sorted(groups, key=lambda k: k*q)
    used, sums = set(), [0]*5
    power = 1 << 480
    chunks = 0
    for j, k in enumerate(order):
        if j:
            full, rest = divmod(abs(k - order[j-1]), 64)
            for d in [64]*full + ([rest] if rest else []):
                used.add(d)
                chunks += 1
                step = floor_weight(abs(q)*d) >> 160
                p = power * step
                check(max(power, step).bit_length() <= 511 and 511 < p.bit_length() <= 975,
                      'step width')
                power = p >> 480
        for i, v in enumerate(groups[k]):
            check(v.bit_length() + power.bit_length() <= 511, 'unexpected wide grouped product')
            sums[i] += v * power
            check(sums[i].bit_length() <= 510, 'sum width')
    centers = tuple((v << 456) // sums[0] for v in sums[1:])
    wide_div = sum((v << 456).bit_length() > 511 for v in sums[1:])
    counters = Counter(abs=n+1, Compare=n+1+chunks, Sub=n+chunks, min=chunks,
                       Mult=chunks+n*(1+a), RShift=chunks, Add=n*(1+a),
                       LShift=a, FloorDiv=a, rom=len(used), wide=2*chunks+wide_div)
    return (centers, 330, 2, mask), counters, list(range(1, 1 + (14*n+514)//512))


def prep(method, p, q, box):
    """Count the numerical unpacking and scale arithmetic outside the AST gate."""
    i = QUERIES.index(q)
    c, frac, r, mask = box
    a = 4 - mask.bit_count()
    nneg = sum(x < 0 for x in c)
    if method in ('Root32', 'Deep32'):
        pages = [1 if method == 'Root32' else 1 + i//8]
        return Counter(Compare=4+a, Add=4-a, LShift=5, BitAnd=a, max=a, USub=nneg), pages
    if method == 'Shelf32':
        return Counter(), [1+i//3]
    if method == 'Fold32':
        if frac > 4:
            return Counter(Compare=1, min=1, Mult=1, Sub=1), [1]
        return Counter(Compare=5, LShift=5, BitAnd=4, max=4, USub=nneg), [1]
    if frac > 4:
        return Counter(Compare=1+int(method == 'Lens32'), Mult=1, Sub=1, min=1), [1]
    if method in ('Lens32', 'Port32'):
        return Counter(Compare=a+int(method == 'Lens32'), max=a, BitAnd=a, LShift=1+a,
                       USub=nneg), [1]
    check(method in ('Beam32', 'Round32'), 'compact label')
    flags = int.from_bytes(p[3:7], 'little')
    ordinal = sum(not (flags >> j & 1) for j in range(i))
    at = 7 + (1+a)*ordinal
    high = int(p[at] > 0)
    sign_count = sum(bool(b & 128) for b in p[at+1:at+1+a])
    return Counter(Compare=1+a, BitAnd=a, LShift=high*(1+a), Sub=high,
                   Add=high*(1+a*int(method == 'Beam32')), USub=sign_count), [1]


def count_query(s, q, m, validated):
    z, p = s.events[q, m], s.packets[m]
    if m == 'Swift':
        box, start, pages = swift(s, q)
    else:
        box = validated[q]
        start, pages = prep(m, p, q, box)
    trace, = z['trace']
    check(box == (tuple(trace['centers']), trace['fraction'], trace['radius'], trace['mask']),
          'sealed coordinates')
    check(pages == z['visits'] and not z['opens'] and z['attempts'] == 1, 'traffic')
    words, outcome, pos, neg = gate(box)
    check(words == trace['words'] and outcome == z['outcome'], 'gate verdict')
    check(beam_ref.vote(*box) == (tuple(words), outcome), 'bounded literal gate')
    check(trace['cost'] == fee(start + pos), ('gate debit', start, pos, trace['cost']))
    units_count = start + pos + neg
    check(Counter(z['units']) == units_count,
          ('branch count', Counter(z['units'])-units_count, units_count-Counter(z['units'])))
    check(fee(units_count) == z['credits'], 'credits')
    check(z['table_bytes'] == 61 * start['rom'], 'ROM traffic')
    if neg:
        check(z['negative']['cost'] == z['credits'] and
              z['negative']['impossible'] == (outcome == 'IMPOSSIBLE'), 'negative debit')
    return start, pos, neg


if __name__ == '__main__':
    from records import read_trial
    stats = {m:Counter() for m in NEW}
    for stream in read_trial():
        for method in NEW:
            validated = boxes(method, stream)
            for q in stream.info['queries']:
                try:
                    a, b, c = count_query(stream, q, method, validated)
                    stats[method].update(calls=1, prep=fee(a), gate=fee(b), negative=fee(c),
                                         total=fee(a+b+c), wide=(a+b+c)['wide'])
                except Exception:
                    print(stream.info['name'], method, q)
                    raise
    print(json.dumps(stats, indent=2))
