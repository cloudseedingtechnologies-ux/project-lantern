"""Independent Halo layout and enclosure audit, conditional on certified Quartz.

layout(rows, quartz, packet, rom) returns {q: (header_box, tail_box_or_None,
header_mask)}. verify_truth(truth, boxes) checks physical y for one entry.
Both raise ValueError on disagreement. No producer or reader imports.
"""
from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
Q = run_path(str(ROOT / 'quartz_review/audit.py'))
T, G, need = Q['T'], Q['G'], Q['need']
QUERIES = Q['QUERIES']
S = 1 << 480


@lru_cache(maxsize=1)
def _tables():
    # Padé bounds certify each Q480 floor, independently of table generation.
    base, _ = Q['_canonical']()
    floors = []
    for t in (-2048, *(1 << i for i in range(12))):
        lo, hi = T['_weight'](t, 576)
        need(lo >> 96 == hi >> 96, 'ambiguous Q480 floor')
        floors.append(lo >> 96)
    rom = base[:68850] + b''.join(v.to_bytes(61, 'little') for v in floors) + bytes(6)

    # Recur by removing the highest set bit. Smaller factors are already
    # present in their specified order, each product truncated separately.
    weights = [floors[0]] + [0] * 2047 + [S] + [0] * 2048
    for base_at, length in ((0, 2048), (2048, 2049)):
        for n in range(1, length):
            bits = n.bit_length()
            prev = base_at + n - (1 << (bits - 1))
            weights[base_at+n] = weights[prev] * floors[bits] // S
    return rom, tuple(weights)


def _base(raw):
    """Unpack one old 28-byte Quartz entry with inclusive right endpoints."""
    mass, *nums = (int.from_bytes(raw[k:k+5], 'little', signed=bool(k))
                   for k in range(0, 25, 5))
    p, t, mask = int.from_bytes(raw[25:27], 'little'), 310 + (raw[27] >> 4), raw[27] & 15
    need(mass.bit_length() == 40 and p <= 329 and t <= 321, 'Quartz fields')

    def interval(code, drop, error):
        start = code << drop
        return start - error, start + (1 << drop) - 1 + error

    box = [interval(mass, t, Q['DM'])]
    box.extend((0, 0) if mask & (1 << j) else interval(z, p, Q['DN'])
               for j, z in enumerate(nums))
    return box, mask, mask != 15 and -2 <= p - t + 125 <= 5


def _magnitude(code):
    # Positive codes are a contiguous lattice. The packed exponent includes
    # the top mantissa bit except on the lowest part of the lattice.
    e, frac = divmod(code, 2048)
    return frac if not e else (2048 + frac) << (e - 1)


def _jam(num, den):
    limit = 127 * 2048  # exactly 2**137 in this lattice
    mag = min(abs(num), den << 137)
    floor = bisect_right(range(limit + 1), mag // den, key=_magnitude) - 1
    if _magnitude(floor) * den != mag:
        floor |= 1
    return floor + ((num < 0) << 19)


def _words(box):
    # Nearest even from the explicit BF16 grid in the independent planar audit.
    return tuple(G['_proposal'](l, h, sum(box[0]), Counter()) for l, h in box[1:])


def _header(old, mask, raw):
    fields = int.from_bytes(raw, 'little')
    centers, steps = [], []
    for ends in old[1:]:
        fields, lane = divmod(fields, 1 << 20)
        need(lane == _jam(sum(ends) << 130, sum(old[0])), 'jammed field')
        sign, code = divmod(lane, 1 << 19)
        centers.append((-1 if sign else 1) * _magnitude(code))
        steps.append(1 << max(0, (code >> 11) - 1))
    r = 2 * max(steps)
    d = 1 << 137
    box = [(d, d)]
    for j, center in enumerate(centers):
        lo, hi = (0, 0) if mask & (1 << j) else (128 * (center-r), 128 * (center+r))
        # Stronger than checking just the true value. Transfer the entire
        # prior interval using endpoint products, including negative lanes.
        need(all(lo * den <= num * d <= hi * den
                 for den in old[0] for num in old[j+1]), 'Quartz interval transfer')
        box.append((lo, hi))
    need(_words(old) == _words(box), 'Quartz proposal changed')
    return box


def _format(n):
    # Pointer base, lanes' byte width, fractional bits, entries per page.
    if n <= 57:
        return 16, 42, 326, 3
    if n <= 76:
        return 73, 32, 248, 4
    if n <= 95:
        return 149, 25, 192, 5
    return 244, 4, 24, 32


def _physical(truth, box):
    d, upper = box[0]
    need(d == upper and d > 0, 'fixed denominator')
    lo, hi = zip(*box[1:])
    need(truth.contains_y(lo, hi, 128 * d), 'physical containment')


def verify_truth(truth, boxes):
    """Check physical y of both boxes for one mapping value. Return None."""
    header, tail, _ = boxes
    _physical(truth, header)
    if tail is not None:
        _physical(truth, tail)


def _tail(groups, weights, raw, width, frac):
    total = [0] * 5
    for t, count, sums in groups:
        for j, v in enumerate((count, *sums)):
            total[j] += v * weights[2048+t]
    d = 1 << (133 + frac)
    box = [(d, d)]
    for j, v in enumerate(total[1:]):
        mu = int.from_bytes(raw[j*width:(j+1)*width], 'little', signed=True)
        # Characterizes floor on both signs without reusing signed division.
        need(mu * total[0] <= v << (126+frac) < (mu+1) * total[0], 'tail floor')
        box.append((128 * (mu-2), 128 * (mu+2)))
    _physical(T['_prepared'](groups), box)
    return box


def layout(rows, quartz, packet, rom):
    """Check the whole packet, ROM, proposals and every high address."""
    need(type(rows) in (tuple, list) and len(rows) == 2048, 'rows')
    T['_project'](rows, QUERIES[0])  # validate ticks even for a header-only packet
    for data, size in ((quartz, 15872), (packet, 15872), (rom, 69649)):
        need(type(data) in (bytes, bytearray) and len(data) == size, 'wire buffers')
    canonical, weights = _tables()
    need(rom == canonical, 'public ROM')
    entries = []
    for i in range(len(QUERIES)):
        k = 512 * (i // 18) + 28 * (i % 18)
        entries.append(_base(quartz[k:k+28]))
    n = sum(high for _, _, high in entries)
    tag, width, frac, count = _format(n)

    unused = bytearray(packet)
    result = {}
    ordinal = 0
    for i, (q, (old, mask, high)) in enumerate(zip(QUERIES, entries, strict=True)):
        k = 512 * (i // 46) + 11 * (i % 46)
        mask0 = 0 if high else mask
        box0 = _header(old, mask0, packet[k:k+10])
        box1 = None
        pointer = mask
        if high:
            j = i if n > 95 else ordinal
            pointer = tag if n > 95 else tag + j
            page, col = divmod(j, count)
            start = 512 * (12 + page) + 4 * width * col
            end = start + 4 * width
            need(start >= 12*512 and end <= len(packet), 'address range')
            groups = T['_project'](rows, q)
            box1 = _tail(groups, weights, packet[start:end], width, frac)
            unused[start:end] = bytes(4 * width)
            ordinal += 1
        need(packet[k+10] == pointer, 'mask or pointer')
        unused[k:k+11] = bytes(11)
        result[q] = box0, box1, mask0
    need(not any(unused), 'nonzero padding or unaddressed record')
    return result
