"""Independent Prism packet and physical tail review given certified Quartz."""
from collections import Counter
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
H = run_path(str(ROOT / 'halo_review/verify.py'))
QUERIES, T, need = H['QUERIES'], H['T'], H['need']
verify_truth = H['verify_truth']


def _entry(raw):
    box, mask, _ = H['_base'](raw)
    numerator_drop = int.from_bytes(raw[25:27], 'little')
    mass_drop = 310 + (raw[27] >> 4)
    screened = mask != 15 and mass_drop-126 <= numerator_drop <= mass_drop-121
    return box, mask, screened


def _format(n):
    # Search all allowed widths, taking the largest that fits nineteen pages.
    width = max(w for w in range(1, 43) if 19 * (512 // (4*w)) >= n)
    return width, min(326, 8*width-8), 512 // (4*width)


def _totals(rows, q, weights, mode):
    # Count only identical full rows together. Equal dot products can have
    # distinct factor pairs and must stay separate in modes 1 and 2.
    a, b = q
    total = [0]*5
    for (x, y, *v), count in rows.items():
        if mode == 0:
            product = weights[2048 + a*x + b*y]
        else:
            product = weights[2048 + a*x] * weights[2048 + b*y]
        w = count * product
        total[0] += w
        for j, lane in enumerate(v, 1):
            total[j] += lane * w
    return [s // H['S'] for s in total] if mode else total


def _tail(total, raw, width, frac):
    mass, *values = total
    need(mass > 0 and len(raw) == 4*width, 'tail size or mass')
    d = 1 << (133+frac)
    box = [(d, d)]
    for j, v in enumerate(values):
        mu = int.from_bytes(raw[j*width:(j+1)*width], 'little', signed=True)
        need(mu * mass <= v << (126+frac) < (mu+1) * mass, 'tail signed floor')
        box.append((128*(mu-2), 128*(mu+2)))
    return box


def layout(rows, quartz, packet, rom):
    """Return {q: (header, tail_or_None, mask0)} or raise ValueError."""
    need(type(rows) in (tuple, list) and len(rows) == 2048, 'rows')
    T['_project'](rows, QUERIES[0])
    for wire, size in ((quartz, 15872), (packet, 15872), (rom, 69649)):
        need(type(wire) in (bytes, bytearray) and len(wire) == size, 'wire buffers')
    canonical, weights = H['_tables']()
    need(rom == canonical, 'public ROM')
    entries = []
    for i, q in enumerate(QUERIES):
        at = 512*(i//18) + 28*(i%18)
        entries.append((q, *_entry(quartz[at:at+28])))
    n = sum(e[3] for e in entries)
    width, frac, slots = _format(n)
    mode = packet[509]
    need(mode in (0, 1, 2) and (n or mode == 0), 'mode')
    counts = Counter(rows)
    result = {}
    unused = bytearray(packet)
    ordinal = 0
    for page in range(12):
        prefix = ordinal
        meta = page*512 + 506
        expected = bytes([width]) + prefix.to_bytes(2, 'little') + bytes([mode, 0, 0])
        need(packet[meta:meta+6] == expected, 'page metadata')
        unused[meta:meta+6] = bytes(6)
        for col, (q, old, mask, screened) in enumerate(entries[46*page:46*(page+1)]):
            k = 512*page + 11*col
            tag = 16 + ordinal - prefix if screened else mask
            need(packet[k+10] == tag, 'mask or local ordinal')
            mask0 = 0 if screened else mask
            header = H['_header'](old, mask0, packet[k:k+10])
            unused[k:k+11] = bytes(11)
            tail = None
            if screened:
                p, c = divmod(ordinal, slots)
                start = 512*(12+p) + 4*width*c
                end = start + 4*width
                total = _totals(counts, q, weights, mode)
                tail = _tail(total, packet[start:end], width, frac)
                H['_physical'](T['reference'](rows, q), tail)
                unused[start:end] = bytes(4*width)
                ordinal += 1
            result[q] = header, tail, mask0
    need(ordinal == n and not any(unused), 'padding or unaddressed payload')
    return result
