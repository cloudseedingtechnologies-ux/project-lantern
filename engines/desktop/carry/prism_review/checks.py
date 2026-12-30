"""Private synthetic Prism format controls. No producer imports."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
V = run_path(str(HERE / 'verify.py'))
C = run_path(str(HERE.parent / 'halo_review/checks.py'))
need = V['need']
CASES = ((C['CASES'][0], 0, 0), (C['CASES'][1], 0, 43), (C['CASES'][5], 1, 70),
         ((12, 5, 1, 0, 122, 244, 4, 24, 32), 2, 87),
         ((10, 7, 1, 0, 138, 244, 4, 24, 32), 1, 105))


def spec(n):
    w = min(42, 128//max(1, (n+18)//19))
    return w, min(326, 8*w-8), 128//w


def fixture(case, mode, n, axis, direct):
    rows, old, halo, _ = C['mock'](case, axis, direct)
    data = bytearray(15872)
    w, frac, slots = spec(n)
    mass, value = Counter(), Counter()
    for x, y, v, *_ in rows:
        mass[x, y] += 1
        value[x, y] += v
    r = 0
    for i, (a, b) in enumerate(V['QUERIES']):
        if i%46 == 0:
            prefix = r
            m = 512*(i//46)+506
            data[m:m+4] = bytes([w, r%256, r//256, mode])
        at = 512*(i//18)+28*(i%18)
        fields = int.from_bytes(old[at+25:at+28], 'little')
        mask = (fields >> 16) & 15
        diff = (fields & 65535) - (fields >> 20) - 185
        k = (i//46)*512 + 11*(i%46)
        data[k:k+10] = halo[k:k+10]
        data[k+10] = mask
        if mask == 15 or not -1 <= diff <= 4:
            continue
        data[k+10] = 16+r-prefix
        def sum_fields(coeffs, sign):
            if not mode:
                return sum(sign*c*direct[a*x+b*y] for (x,y), c in coeffs.items())
            columns = Counter()
            for (x,y), c in coeffs.items():
                first, last = (a*x, b*y) if mode == 1 else (b*y, a*x)
                columns[last] += sign*c*direct[first]
            return sum(c*direct[t] for t, c in columns.items()) >> 480
        d = sum_fields(mass, 1)
        off = 6144 + 512*(r//slots) + 4*w*(r%slots)
        for sign in (1, -1):
            mu = (sum_fields(value, sign) << (126+frac)) // d
            data[off:off+w] = mu.to_bytes(w, 'little', signed=True)
            off += w
        r += 1
    need(r == n, 'mock count')
    return rows, old, bytes(data)


def main():
    rom, axis, direct = C['tables']()
    need(all(V['_format'](n) == spec(n) for n in range(545)), 'all count widths')
    # Exact dot cancellation but separated factors have nonzero truncation
    # error. Opposite signed floors must sum to -1, never 0.
    sample = Counter({(1,-1,1,-1,0,0):1024, (0,0,-1,1,0,0):1024})
    weights = V['H']['_tables']()[1]
    totals = [V['_totals'](sample, (1,1), weights, m) for m in range(3)]
    need(totals[0] == [2048 << 480, 0, 0, 0, 0] and totals[1] == totals[2], 'modes')
    d, x, y, _, _ = totals[1]
    need(x+y == -1 and x < 0 and d == (1024*(direct[1]*direct[-1]) >> 480) + (1024 << 480),
         'whole-sum signed floors')
    tests = []
    rejected = 0
    for case, mode, n in CASES:
        rows, old, packet = fixture(case, mode, n, axis, direct)
        boxes = V['layout'](rows, old, packet, rom)
        need(len(boxes) == 544 and sum(item[1] is not None for item in boxes.values()) == n, 'queries')
        for q in ((16,0), (3,-9)):
            V['verify_truth'](V['T']['reference'](rows, q), boxes[q])
        if n == 0:
            for pos in (0, 10, 506, 507, 508, 509, 510, 511, 512+509, 6144, 15871):
                rejected += C['reject'](packet, pos, lambda p: V['layout'](rows, old, p, rom))
        if n == 105:
            for pos in (6144, 6227, 6144+511):
                rejected += C['reject'](packet, pos, lambda p: V['layout'](rows, old, p, rom))
        w, f, _ = spec(n)
        tests.append(dict(mode=mode, screened=n, width=w, fractional_bits=f, sha256=sha256(packet).hexdigest()))
    return dict(queries=len(tests)*544, physical_tails=sum(t['screened'] for t in tests),
                mutations_rejected=rejected, widths_checked=545, cases=tests)


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True, indent=2))
