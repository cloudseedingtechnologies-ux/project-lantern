"""Independent Split packet and vote checker. Supply a certified Quartz stream."""
from collections import Counter
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
C = run_path(str(ROOT / 'carry_review/verify.py'))
QUERIES, need, P, H, T = (C[k] for k in ('QUERIES', 'need', 'P', 'H', 'T'))
verify_truth, _tables = C['verify_truth'], C['_tables']


def _format(n):
    """Return wire marker, high bytes per lane, fractional bits and slots."""
    width, frac, slots = C['_format'](n)
    return (65, 64, 522, 2) if 1 <= n <= 38 else (width, width, frac, slots)


def layout(rows, quartz, packet, rom):
    """Return {q: (header_or_None, tail_or_None, mask0)} or raise ValueError."""
    need(type(rows) in (tuple, list) and len(rows) == 2048, 'rows')
    T['_project'](rows, QUERIES[0])
    for wire, size in ((quartz, 15872), (packet, 15872), (rom, 69649)):
        need(type(wire) in (bytes, bytearray) and len(wire) == size, 'wire buffers')
    canonical, weights, steps = _tables()
    need(rom == canonical, 'public ROM')
    old = []
    for i in range(len(QUERIES)):
        k = 512 * (i // 18) + 28 * (i % 18)
        old.append(P['_entry'](quartz[k:k+28]))
    n = sum(flag for _, _, flag in old)
    marker, width, frac, slots = _format(n)
    mode = packet[509]
    allowed = (0,) if not n else (3,) if n <= 57 else (0, 1, 2)
    need(mode in allowed, 'mode for screened count')
    counts = Counter(rows)
    result, spare, r = {}, bytearray(packet), 0
    for i, q in enumerate(QUERIES):
        page, col = divmod(i, 46)
        if not col:
            prefix = r
            footer = 512*page + 506
            expected = bytes((marker, prefix % 256, prefix // 256, mode, 0, 0))
            need(packet[footer:footer+6] == expected, 'page metadata')
            spare[footer:footer+6] = bytes(6)
        a = page*512 + 11*col
        base, mask, flagged = old[i]
        tag = 16 + r - prefix if flagged else mask
        need(packet[a+10] == tag, 'mask or local ordinal')
        low = packet[a:a+10]
        spare[a:a+11] = bytes(11)
        if not flagged:
            result[q] = H['_header'](base, mask, low), None, mask
            continue
        u = (12 + r // slots)*512 + (r % slots)*4*width
        v = u + 4*width
        need(v <= len(packet), 'out of range')
        groups = T['_project'](rows, q)
        if mode == 3:
            total = C['_shifted'](groups, steps)
        else:
            total = P['_totals'](counts, q, weights, mode)
        tail = C['_tail'](total, low, packet[u:v], width, frac)
        H['_physical'](T['_prepared'](groups), tail)
        result[q] = None, tail, 0
        spare[u:v] = bytes(4*width)
        r += 1
    need(r == n and not any(spare), 'padding or unaddressed payload')
    return result


def _decision(box):
    # A flagged address is proven nonzero by the certified Quartz screen.
    # Every possible nearest BF16 number is in [-33,33] subnormal units.
    # Use direct endpoint polynomials, no squaring decomposition or rounding
    # routine from the candidate. Negative proof minimizes interval distance.
    need(len(box) == 5, 'tail box')
    d, upper = box[0]
    need(d == upper and d > 0 and d & (d-1) == 0, 'denominator')
    f = d.bit_length()-134
    need(f in (496, 522) or (44 <= f <= 348 and f % 8 == 4), 'tail precision')
    K = 1 << f
    words = []
    worst = lower = upper = 0
    tiny = True
    lattice = range(-33, 34)
    for l, h in box[1:]:
        need(h-l == 512 and l % 128 == 0, 'radius-two grid')
        a, b = l//128, h//128
        need(2*max(abs(a), abs(b)) < 65*K, 'outside screen')
        k = min(lattice, key=lambda i: (abs(2*K*i-a-b), i % 2))
        words.append(abs(k) + (32768 if k < 0 else 0))
        worst += max(100*(y-k*K)**2 - y*y for y in (a, b))
        gap = min(max(0, a-i*K, i*K-b) for i in lattice)
        size = max(abs(a), abs(b))
        lower += 100*gap*gap
        upper += size*size
        tiny &= 2*size <= K
    return tuple(words), worst <= 0, tiny or lower > upper


def gate(box):
    """Return (proposed BF16 words, inclusive positive gate) for a decoded tail."""
    words, ok, _ = _decision(box)
    return words, ok


def vote(box):
    """Return (proposed BF16 words, verdict string) for a screened nonzero tail."""
    words, ok, excluded = _decision(box)
    return words, ('YES' if ok else 'IMPOSSIBLE' if excluded else 'HOLD')
