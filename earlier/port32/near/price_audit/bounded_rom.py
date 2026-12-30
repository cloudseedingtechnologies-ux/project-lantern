"""Offline alternative construction. Uses no floating point or large integer powers."""

from collections import Counter
import json
import sys
from records import NEAR, QUERIES, check, digest

S = 1 << 504


def directed(t, bits, peaks):
    if not t:
        return 1 << bits
    lo = hi = S
    for j in range(192, 0, -1):
        small, large = (lo, hi) if t > 0 else (hi, lo)
        u, v = t * small, t * large
        inp = max(small.bit_length(), large.bit_length(), t.bit_length())
        out = max(u.bit_length(), v.bit_length())
        check(inp <= 511 and out <= 1023, 'table product width')
        peaks['mult_operand_bits'] = max(peaks['mult_operand_bits'], inp)
        peaks['mult_result_bits'] = max(peaks['mult_result_bits'], out)
        den = j << 9
        lo, hi = S + u // den, S - ((-v) // den)
        check(max(lo.bit_length(), hi.bit_length()) <= 511, 'Horner state')
    # The exact degree-192 remainder is strictly smaller than one Q504 unit.
    a = (lo - 1) >> (504 - bits)
    check(a == (hi + 1) >> (504 - bits), ('ambiguous bounded rounding', t))
    return a


def build():
    products = sorted({q*k for q in QUERIES for k in range(-128, 129)})
    ranks = {v: i for i, v in enumerate(products)}
    stats = Counter()
    table = bytearray()
    for t in range(-2048, 2049):
        table.extend(ranks.get(t, 65535).to_bytes(2, 'little'))
    for t in products:
        table.extend(directed(t, 250, stats).to_bytes(32, 'little'))
    base = bytes(table).ljust(69649, b'\0')
    table.extend(directed(1, 480, stats).to_bytes(61, 'little'))
    extended = bytes(table).ljust(69649, b'\0')
    direct = bytearray()
    for q in range(1, 17):
        for d in range(1, 65):
            direct.extend(directed(q*d, 480, stats).to_bytes(61, 'little'))
    return dict(base=base, extended=extended, Swift=bytes(direct).ljust(69649, b'\0')), stats


def original_widths():
    # Offline probes of the positive maximum arguments in the frozen formulas.
    sizes = {}
    for name, t, order, shift in [('finite', 2048, 192, 250), ('swift', 1024, 145, 480)]:
        n = d = 1
        for j in range(order, 0, -1):
            d *= 512*j
            n = t*n + d
        sizes[name] = ((n*512*(order+1) + 2*t**(order+1)) << shift).bit_length()
    n = 1
    for j in range(1, 65):
        n = n * 512 * j + 1
    sizes['lens_increment'] = ((n*65*512+2) << 480).bit_length()
    return sizes


if __name__ == '__main__':
    sys.path.insert(0, str(NEAR / 'paired'))
    import finite, lens, swift
    encoded, stats = build()
    for name, producer in [('base', finite.make), ('extended', lens.make), ('Swift', swift.make)]:
        check(encoded[name] == producer(), (name, 'different public bytes'))
    print(json.dumps(dict(bounded=stats, offline_numerator_bits=original_widths(),
                          sha256={k:digest(v) for k,v in encoded.items()}), indent=2, sort_keys=True))
