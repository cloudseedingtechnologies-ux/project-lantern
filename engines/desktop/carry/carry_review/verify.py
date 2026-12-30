"""Independent Carry layout, ROM and enclosure review given certified Quartz."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
P = run_path(str(ROOT / 'prism_review/verify.py'))
T, H, QUERIES, need = P['T'], P['H'], P['QUERIES'], P['need']
S = 1 << 672
RADIX = 1 << 20


def _floor(t, bits):
    lo, hi = T['_weight'](t, 864)
    need(lo >> (864-bits) == hi >> (864-bits), 'unresolved ROM floor')
    return lo >> (864-bits)


@lru_cache(maxsize=1)
def _tables():
    old, weights = H['_tables']()
    rho = _floor(1, 672)
    derived = (rho >> 192, (rho*rho // S) >> 192)
    need(derived == (_floor(1, 480), _floor(2, 480)) == weights[2049:2051],
         'derived powers')
    ticks = (-2048, *(1 << i for i in range(2, 12)))
    factors = b''.join(_floor(t, 480).to_bytes(61, 'little') for t in ticks)
    rom = old[:68850] + rho.to_bytes(85, 'little') + factors + bytes(43)
    steps = [S]
    for _ in range(4096):
        steps.append(steps[-1] * rho // S)
    return rom, weights, tuple(steps)


def _format(n):
    width = max(w for w in range(1, 65) if 19*(128//w) >= n)
    return width, min(496, 8*width+12), 128//width


def _shifted(groups, steps):
    # Group by equal dot product. The sorted groups include every zero-value
    # row as well, so the first projection is the physical minimum.
    start = groups[0][0]
    total = [0]*5
    for t, count, values in groups:
        w = steps[t-start]
        for j, v in enumerate((count, *values)):
            total[j] += w*v
    return total


def _tail(total, low_bytes, high_bytes, width, frac):
    mass, *values = total
    need(mass > 0 and len(low_bytes) == 10 and len(high_bytes) == 4*width, 'tail shape')
    remainders = int.from_bytes(low_bytes, 'little')
    d = 1 << (133+frac)
    box = [(d, d)]
    for j, value in enumerate(values):
        remainders, low = divmod(remainders, RADIX)
        high = int.from_bytes(high_bytes[j*width:(j+1)*width], 'little', signed=True)
        mu = high*RADIX + low
        # Check the signed floor directly, including negative numbers with
        # nonzero positive low fields, using integer inequalities.
        need(mu*mass <= value << (126+frac) < (mu+1)*mass, 'split signed floor')
        box.append((128*(mu-2), 128*(mu+2)))
    return box


def verify_truth(truth, boxes):
    header, tail, _ = boxes
    need((header is None) != (tail is None), 'one enclosure required')
    H['_physical'](truth, tail if header is None else header)


def layout(rows, quartz, packet, rom):
    """Return {q: (header_or_None, tail_or_None, mask0)} or raise ValueError."""
    need(type(rows) in (tuple, list) and len(rows) == 2048, 'rows')
    T['_project'](rows, QUERIES[0])
    for wire, size in ((quartz, 15872), (packet, 15872), (rom, 69649)):
        need(type(wire) in (bytes, bytearray) and len(wire) == size, 'wire buffers')
    canonical, weights, steps = _tables()
    need(rom == canonical, 'public ROM')
    entries = []
    for i, q in enumerate(QUERIES):
        at = 512*(i//18) + 28*(i%18)
        entries.append((q, *P['_entry'](quartz[at:at+28])))
    n = sum(flag for _, _, _, flag in entries)
    width, frac, slots = _format(n)
    mode = packet[509]
    allowed = (0,) if not n else (3,) if n <= 57 else (0, 1, 2)
    need(mode in allowed, 'mode for screened count')
    counts = Counter(rows)
    result = {}
    unused = bytearray(packet)
    ordinal = 0
    for page in range(12):
        prefix = ordinal
        footer = 512*page + 506
        expected = bytes([width]) + prefix.to_bytes(2, 'little') + bytes([mode, 0, 0])
        need(packet[footer:footer+6] == expected, 'page metadata')
        unused[footer:footer+6] = bytes(6)
        for col, (q, old, mask, flag) in enumerate(entries[46*page:46*(page+1)]):
            at = 512*page + 11*col
            tag = 16 + ordinal - prefix if flag else mask
            need(packet[at+10] == tag, 'mask or local ordinal')
            raw = packet[at:at+10]
            unused[at:at+11] = bytes(11)
            if not flag:
                result[q] = H['_header'](old, mask, raw), None, mask
                continue
            p, c = divmod(ordinal, slots)
            start = 512*(12+p) + 4*width*c
            end = start + 4*width
            groups = T['_project'](rows, q)
            total = _shifted(groups, steps) if mode == 3 else P['_totals'](counts, q, weights, mode)
            tail = _tail(total, raw, packet[start:end], width, frac)
            H['_physical'](T['_prepared'](groups), tail)
            result[q] = None, tail, 0
            unused[start:end] = bytes(4*width)
            ordinal += 1
    need(ordinal == n and not any(unused), 'padding or unaddressed payload')
    return result
