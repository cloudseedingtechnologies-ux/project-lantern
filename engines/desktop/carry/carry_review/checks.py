"""Private synthetic controls for Carry. No implementation or scored inputs."""
from collections import Counter
from decimal import Decimal, localcontext
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
V = run_path(str(HERE / 'verify.py'))
C = run_path(str(HERE.parent / 'halo_review/checks.py'))
need = V['need']
# Earlier mixed finite-difference mock parameters, Carry mode, screened count.
CASES = ((C['CASES'][0], 0, 0),
         ((8, 7, 4, 0, 56, 16, 42, 326, 3), 3, 38),
         ((8, 7, 4, -4, 60, 73, 32, 248, 4), 3, 39),
         ((12, 3, 1, 2, 63, 73, 32, 248, 4), 3, 57),
         ((9, 6, 2, 0, 72, 73, 32, 248, 4), 0, 58),
         ((12, 5, 1, 0, 122, 244, 4, 24, 32), 1, 87),
         ((10, 7, 1, 0, 138, 244, 4, 24, 32), 2, 105))


def tables():
    old, axis, direct = C['tables']()
    with localcontext() as ctx:
        ctx.prec = 260
        rho = int((Decimal(1)/512).exp() * (1 << 672))
    rom = old[:68850] + rho.to_bytes(85, 'little') + old[68850:68911] + old[69033:69643]
    rom = rom.ljust(69649, bytes(1))
    steps = [1 << 672]
    for _ in range(4096):
        steps.append((steps[-1]*rho) >> 672)
    wire, signed, ladder = V['_tables']()
    need(rom == wire and tuple(steps) == ladder, 'ROM and steps')
    need(all(direct[t] == signed[t+2048] for t in range(-2048, 2049)), 'Q480 powers')
    return rom, axis, direct, steps


def spec(n):
    w = min(64, 128//max(1, (n+18)//19))
    return w, min(496, 8*w+12), 128//w


def fixture(case, mode, n, axis, direct, steps):
    rows, old, halo, _ = C['mock'](case, axis, direct)
    mass, values = Counter(), Counter()
    for x, y, v, *_ in rows:
        mass[x,y] += 1
        values[x,y] += v
    data = bytearray(15872)
    w, f, slots = spec(n)
    pointers = []
    for i, (a, b) in enumerate(V['QUERIES']):
        r = len(pointers)
        if i%46 == 0:
            prefix = r
            at = 512*(i//46)+506
            data[at:at+4] = bytes([w, r%256, r//256, mode])
        off = 512*(i//18)+28*(i%18)
        h = int.from_bytes(old[off+25:off+28], 'little')
        mask, gap = (h >> 16) & 15, (h & 65535) - (h >> 20) - 185
        start = (i//46)*512 + 11*(i%46)
        if mask == 15 or not -1 <= gap <= 4:
            data[start:start+10] = halo[start:start+10]
            data[start+10] = mask
            continue
        data[start+10] = 16+r-prefix
        least = min(a*x+b*y for x,y in mass)
        def aggregate(coeffs, sign):
            if mode == 3:
                return sum(sign*c*steps[a*x+b*y-least] for (x,y), c in coeffs.items())
            if mode == 0:
                return sum(sign*c*direct[a*x+b*y] for (x,y), c in coeffs.items())
            grouped = Counter()
            for (x,y), c in coeffs.items():
                first, last = (a*x, b*y) if mode == 1 else (b*y, a*x)
                grouped[last] += sign*c*direct[first]
            return sum(c*direct[k] for k,c in grouped.items()) >> 480
        d = aggregate(mass, 1)
        pos = 6144 + (r//slots)*512 + (r%slots)*4*w
        pointers.append((start, pos))
        low = 0
        for j, sign in enumerate((1,-1)):
            mu = (aggregate(values, sign) << (126+f)) // d
            low |= (mu & 1048575) << (20*j)
            data[pos+w*j:pos+w*(j+1)] = (mu >> 20).to_bytes(w, 'little', signed=True)
        data[start:start+10] = low.to_bytes(10, 'little')
    need(len(pointers) == n, 'count')
    return rows, old, bytes(data), pointers


def main():
    rom, axis, direct, steps = tables()
    need(all(V['_format'](n) == spec(n) for n in range(545)), 'all widths')
    # Signed high-field boundaries, with distinct remainders in every lane.
    mu = (-1, -(1<<20), (1<<20)+2, -(1<<20)+3)
    lo = sum((m & 1048575) << (20*i) for i,m in enumerate(mu))
    hi = b''.join((m >> 20).to_bytes(4, 'little', signed=True) for m in mu)
    box = V['_tail']([1 << 170, *mu], lo.to_bytes(10, 'little'), hi, 4, 44)
    need([sum(x)//256 for x in box[1:]] == list(mu), 'signed boundary values')
    rows = ((-128,0,0,0,0,0), (128,0,1,-1,0,0))*1024
    total = V['_shifted'](V['T']['_project'](rows, (16,0)), steps)
    need(total == [1024*(steps[0]+steps[-1]), 1024*steps[-1], -1024*steps[-1], 0, 0],
         'physical minimum and maximum spread')
    cases, rejected = [], 0
    for case, mode, n in CASES:
        rows, old, packet, pointers = fixture(case, mode, n, axis, direct, steps)
        boxes = V['layout'](rows, old, packet, rom)
        need(len(boxes) == 544 and sum(x[0] is None for x in boxes.values()) == n, 'coverage')
        need(all((a is None) != (b is None) and (b is None or not m)
                 for a,b,m in boxes.values()), 'shape')
        q = (16,0)
        V['verify_truth'](V['T']['reference'](rows, q), boxes[q])
        if n == 0:
            for pos in (0, 68849, 68850, 68934, 68935, 69605, 69606, 69648):
                rejected += C['reject'](rom, pos, lambda r: V['layout'](rows, old, packet, r))
        if n == 38:
            k, p = pointers[0]
            for pos in (k, k+2, k+5, k+9, k+10, p, p+63, p+64, p+255, 506, 507, 510, 6143):
                rejected += C['reject'](packet, pos, lambda z: V['layout'](rows, old, z, rom))
        if n == 58:
            rejected += C['reject'](packet, 15871, lambda z: V['layout'](rows, old, z, rom))
        wrong = bytearray(packet)
        wrong[509:6144:512] = bytes([3 if mode != 3 else 0])*12
        try:
            V['layout'](rows, old, wrong, rom)
        except ValueError:
            rejected += 1
        else:
            raise AssertionError('incorrect common mode')
        w, f, _ = spec(n)
        cases.append(dict(mode=mode, n=n, width=w, frac=f, sha256=sha256(packet).hexdigest()))
    return dict(queries=544*len(cases), physical_tails=sum(t['n'] for t in cases),
                mutations_rejected=rejected, widths_checked=545, rom_sha256=sha256(rom).hexdigest(),
                cases=cases)


if __name__ == '__main__':
    print(json.dumps(main(), sort_keys=True, indent=2))
