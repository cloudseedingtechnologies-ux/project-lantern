"""Private synthetic streams spanning all six Halo precision boundaries."""
from decimal import Decimal, localcontext
from hashlib import sha256
from math import comb
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
V = run_path(str(HERE / 'verify.py'))
need = V['need']
# m, n, multiplier, padding key x=y, expected high count, pointer, width, F, records/page
CASES = ((0, 0, 262144, 0, 0, 16, 42, 326, 3),
         (10, 5, 2, 0, 57, 16, 42, 326, 3),
         (10, 4, 1, 0, 58, 73, 32, 248, 4),
         (9, 6, 1, 0, 76, 73, 32, 248, 4),
         (15, 1, 1, 0, 77, 149, 25, 192, 5),
         (10, 6, 2, 0, 95, 149, 25, 192, 5),
         (10, 6, 2, -10, 96, 244, 4, 24, 32))


def tables():
    rom, w = V['_tables']()
    with localcontext() as ctx:
        ctx.prec = 215
        def power(t, bits):
            return int((Decimal(t) / 512).exp() * (1 << bits))
        axis = {t: power(t, 234) for t in {a*x for a in range(17) for x in range(-128, 129)}}
        factors = [power(1 << j, 480) for j in range(12)]
        neg = power(-2048, 480)
    direct = {}
    for t in range(-2048, 2049):
        z, h = (neg, t+2048) if t < 0 else (1 << 480, t)
        for j, c in enumerate(factors):
            if (h >> j) & 1:
                z = (z*c) >> 480
        direct[t] = z
        need(z == w[t+2048], 'mock product')
    return rom, axis, direct


def pack_jam(num, den):
    x = min(abs(num), den << 137)
    s = max(0, (x // den).bit_length()-12)
    q, r = divmod(x, den << s)
    return ((num < 0) << 19) + (s << 11) + (q | bool(r))


def mock(case, axis, direct):
    m, n, k, pad, expected, tag, width, frac, count = case
    # N(t) is a separable mixed finite difference. Split coefficients into
    # legal rows and account for each resulting denominator multiplicity.
    terms, rows = [], []
    for x in range(m+1):
        for y in range(n+1):
            c = k * (-1)**(x+y) * comb(m, x) * comb(n, y)
            terms.append((x, y, c, (abs(c)+127)//128))
            while c:
                v = max(-128, min(128, c))
                rows.append((x, y, v, -v, 0, 0))
                c -= v
    missing = 2048-len(rows)
    need(missing >= 0, 'mock size')
    rows.extend([(pad, pad, 0, 0, 0, 0)] * missing)
    terms.append((pad, pad, 0, missing))

    quartz, packet = bytearray(15872), bytearray(15872)
    high = []
    for i, (a, b) in enumerate(V['QUERIES']):
        d = sum(h*axis[a*x]*axis[b*y] for x, y, _, h in terms) >> 124
        def diff(order, step):
            return sum((-1)**j * comb(order, j) * axis[step*j] for j in range(order+1))
        z = k * diff(m, a) * diff(n, b)
        nums = (z >> 124, -z >> 124, 0, 0)
        mask = 15 if (m and not a) or (n and not b) else 12
        p = max(0, max(map(abs, nums)).bit_length()-39)
        t = d.bit_length()-40
        body = (d >> t) + (p << 200) + (mask << 216) + ((t-310) << 220)
        body += sum(((v >> p) % (1 << 40)) << (40*j) for j, v in enumerate(nums, 1))
        off = 512*(i//18) + 28*(i%18)
        quartz[off:off+28] = body.to_bytes(28, 'little')

        den = (((d >> t)*2+1) << t)-1
        code = 0
        for j, v in enumerate(nums):
            num = 0 if (mask >> j) & 1 else ((((v >> p)*2+1) << p)-1)
            code += pack_jam(num << 130, den) << (20*j)
        start = (i//46)*512 + 11*(i%46)
        pointer = mask
        if mask != 15 and t-127 <= p <= t-120:
            r = i if tag == 244 else len(high)
            pointer = 244 if tag == 244 else tag+r
            addr = 6144 + (r//count)*512 + (r%count)*4*width
            mass = sum(h*direct[a*x+b*y] for x, y, _, h in terms)
            value = sum(c*direct[a*x+b*y] for x, y, c, _ in terms)
            for j, v in enumerate((value, -value, 0, 0)):
                mu = (v << (126+frac)) // mass
                packet[addr+width*j:addr+width*(j+1)] = mu.to_bytes(width, 'little', signed=True)
            high.append((start, addr))
        packet[start:start+11] = code.to_bytes(10, 'little') + bytes([pointer])
    need(len(high) == expected, 'profile mismatch')
    return tuple(rows), bytes(quartz), bytes(packet), high


def reject(data, pos, check):
    altered = bytearray(data)
    altered[pos] ^= 1
    try:
        check(bytes(altered))
    except ValueError:
        return 1
    raise AssertionError('undetected mutation')


def midpoint_checks():
    # Test each interior BF16 midpoint exactly and one third of a header
    # unit on either side. Include both signs and canonical zero.
    grid = V['G']['GRID']
    proposals = 0
    for i, (l, h) in enumerate(zip(grid, grid[1:])):
        for e in (-1, 0, 1):
            target = i + int(e > 0 or (e == 0 and i & 1))
            for sign in (-1, 1):
                num = sign * (24*(l+h)+e)
                lane = V['_jam'](num, 3)
                need(lane == pack_jam(num, 3), 'midpoint code')
                x = 128 * sign * V['_magnitude'](lane & 524287)
                box = [(1 << 137, 1 << 137), (x, x)]
                word, = V['_words'](box)
                expected = target + (32768 if target and sign < 0 else 0)
                need(word == expected, 'midpoint proposal')
                proposals += 1
    return proposals


def main():
    rom, axis, direct = tables()
    rejected, result = 0, {}
    for case in CASES:
        rows, old, packet, high = mock(case, axis, direct)
        boxes = V['layout'](rows, old, packet, rom)
        need(len(boxes) == 544 and sum(b[1] is not None for b in boxes.values()) == len(high),
             'coverage')
        for q, item in boxes.items():
            V['verify_truth'](V['T']['reference'](rows, q), item)
        if len(high) == 57:
            start, addr = high[0]
            for pos in (start, start+9, start+10, addr, addr+167, 511, 15871):
                rejected += reject(packet, pos, lambda p: V['layout'](rows, old, p, rom))
            for pos in (0, 68849, 68850, 69642, 69648):
                rejected += reject(rom, pos, lambda r: V['layout'](rows, old, packet, r))
        if len(high) == 96:
            rejected += reject(packet, 6144, lambda p: V['layout'](rows, old, p, rom))
        result[len(high)] = sha256(packet).hexdigest()
    return dict(midpoint_checks=midpoint_checks(), queries=544*len(CASES), physical_tails=sum(result), mutations_rejected=rejected,
                rom_sha256=sha256(rom).hexdigest(), weights=len(direct), packet_sha256=result)


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True, indent=2))
