"""Synthetic Split controls only. No candidate code, scored inputs, or random seeds."""
from collections import Counter
from fractions import Fraction as R
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
V = run_path(str(HERE / 'verify.py'))
D = run_path(str(HERE.parent / 'carry_review/checks.py'))
need = V['need']
M, K, H = 1 << 672, 1 << 522, 1 << 261
peaks, tests = Counter(), Counter()


def check(name, cond):
    need(cond, name)
    tests[name] += 1


def track(name, x, bits=1023):
    n = abs(x).bit_length()
    need(n <= bits, name)
    peaks[name] = max(peaks[name], n)
    return x


def mul(a, b):
    return track('product', track('factor', a, 511) * track('factor', b, 511))


def divide(v, t):
    x = track('first dividend', v << 320)
    q = track('first quotient', x // t, 328)
    a, b = divmod(t, 1 << 336)
    r = x - track('reconstructed product', (mul(a,q) << 336) + mul(b,q))
    z = (q << 328) + track('second dividend', r << 328) // t
    check('signed floor', 0 <= r < t and z == (v << 648) // t)
    return z


def squares(values):
    # Accumulate paired halves with all low carries, then compare lexicographically.
    hi = lo = 0
    for v in values:
        a, b = divmod(abs(v), H)
        u, w = divmod(mul(b, b), H)
        mid = track('middle', (mul(a, b) << 1) + u)
        q, r = divmod(mid, H)
        carry, lo = divmod(track('low sum', lo + (r << 261) + w), K)
        hi = track('high sum', hi + mul(a, a) + q + carry)
        tests['low carries'] += carry
    check('square decomposition', (hi, lo) == divmod(sum(x*x for x in values), K))
    return hi, lo


def box(values, f=522):
    d = 1 << (133+f)
    return [(d,d)] + [(128*(m-2), 128*(m+2)) for m in values]


def compare(mu):
    # Exercise the bounded-width construction against literal endpoint and
    # lattice enumeration in verify.py and the earlier planar gate.
    a, b, c, d, words = [], [], [], [], []
    for v in mu:
        x = abs(v)
        m, r = divmod(x, K)
        if 2*r > K or (2*r == K and m % 2):
            m += 1
        words.append(m + (32768 if v < 0 and m else 0))
        z = m << 522
        diff = x-z
        term = track('linear form', (diff<<6)+(diff<<5)+(diff<<2)-x)
        a.append(abs(term)+198)
        b.append((z<<3)+(z<<1))
        residual = max(0,abs(diff)-2)
        c.append((residual<<3)+(residual<<1))
        d.append(x+2)
    ok = squares(a) <= squares(b)
    bad = max(d) <= K//2 or squares(c) > squares(d)
    verdict = 'YES' if ok else 'IMPOSSIBLE' if bad else 'HOLD'
    tail = box(mu)
    new = V['vote'](tail)
    check('direct vote', new == (tuple(words), verdict) and not (ok and bad))
    check('literal planar gate', V['H']['G']['gate'](tail)[:2] == (tuple(words),ok))
    old = V['vote'](box([v >> 26 for v in mu], 496))
    check('preservation', old[1] == 'HOLD' or old[1] == verdict)
    if old[0] != new[0] and old[1] != 'HOLD':
        tests['changed words on old '+old[1]] += 1
    tests[verdict] += 1


def arithmetic(steps):
    eps = R(8192 * (1 << 134) * K, M)
    alpha = R(11,10) * 2 * (3 + eps)
    check('sufficient gap', eps == R(1,8) and 5*alpha/K < R(9,10)
          and R(11,10)*alpha/(1-alpha/K) < R(7563,1000))
    delta = R(8192,M)
    lam = R(3063,1000*K)
    check('refined grid error', delta * K * ((1<<133)+34) < R(63,1000))
    check('near unit norm', 5*alpha/K < R(1,1000) and R(1101,1000)**2 < 2 and
          3*R(101,1000)**2 < R(18,100)**2 and R(118,100)+2*lam*R(1101,1000) < R(6,5))
    check('refined gap', R(212,100)*lam*K*R(1101,1000) < R(715,100))
    check('word change margin', 34*(1<<26) > 4*(4*83+R(99*4,K)))
    check('worst widths', 3025*M*2048 << 328 < 1 << 1023
          and 3025*M*262144 << 320 < 1 << 1022 and 33*K < 1 << 531)
    for t in (2048*M, M+2047*steps[-1], 2048*steps[-1], 3025*M*2048-1, (1 << 695)-1):
        for v in (0, 1, t-1, t, 128*t-1, 128*t):
            for sign in (-1,1):
                divide(sign*v,t)
    for i in range(32):
        for offset in (-1, 0, 1, (1<<26)-1, 1<<26):
            mid = i*K + K//2 + offset
            for sign in (-1,1):
                compare((sign*mid,0,0,0))
                compare((sign*mid,20*K,-20*K,1))
    for p,q in ((10,9),(10,11),(20,9),(20,11)):
        for j in (-4,-3,-2,-1,0,1,2,3,4):
            m = p*K//q+j
            compare((m,-m,m,-m))
    for m in (K//5+1, K//2-2, K//2, K, 31*K+K//2, 32*K, 32*K+(1<<443)):
        compare((m,m,-m,-m))
    for name in ('YES','IMPOSSIBLE','HOLD','changed words on old YES',
                 'changed words on old IMPOSSIBLE','low carries'):
        need(tests[name] > 0, name)


def packets(rom, axis, direct, steps):
    summaries = []
    for n in range(545):
        w, f, s = D['spec'](n)
        t = (65,64,522,2) if 0 < n <= 38 else (w,w,f,s)
        check('schedule', V['_format'](n) == t)
    for case, mode, n in D['CASES']:
        rows, quartz, old, pointers = D['fixture'](case, mode, n, axis, direct, steps)
        data = bytearray(old)
        if 1 <= n <= 38:
            data[506:6144:512] = bytes([65])*12
            for start, pos in pointers:
                i = 46*(start//512) + (start%512)//11
                a,b = V['QUERIES'][i]
                ts = [a*x+b*y for x,y,*_ in rows]
                base = min(ts)
                weights = [steps[t-base] for t in ts]
                low = 0
                for j in range(4):
                    z = sum(r[2+j]*w for r,w in zip(rows,weights))
                    mu = divide(z,sum(weights))
                    high, rem = divmod(mu,1<<20)
                    low += rem << (20*j)
                    p = pos+64*j
                    data[p:p+64] = high.to_bytes(64,'little',signed=True)
                data[start:start+10] = low.to_bytes(10,'little')
        boxes = V['layout'](rows, quartz, data, rom)
        check('coverage', len(boxes) == 544 and sum(b[1] is not None for b in boxes.values()) == n)
        for q, (header, tail, mask) in boxes.items():
            if tail is None:
                continue
            words, status = V['vote'](tail)
            real = V['T']['reference'](rows, q)
            if status == 'YES':
                check('real delivery', real.check(words)[0] == 'PASS')
            elif status == 'IMPOSSIBLE':
                check('real exclusion', real.feasibility == 'IMPOSSIBLE')
            if n <= 38:
                compare([(lo+hi)//256 for lo,hi in tail[1:]])
        altered = [506]
        if n == 38:
            start, pos = pointers[0]
            altered.extend([506+512*i for i in range(1,12)])
            altered.extend([start,start+2,start+9,start+10,pos,pos+63,pos+64,
                            pos+255,507,509,510,6143,15871])
        for off in altered:
            tests['packet mutations rejected'] += D['C']['reject'](data,off,
                lambda z: V['layout'](rows,quartz,z,rom))
        if n == 38:
            for api,wrong in ((V, old),(V['C'],data)):
                try:
                    api['layout'](rows,quartz,wrong,rom)
                except ValueError:
                    tests['cross-version rejection'] += 1
                else:
                    raise AssertionError('cross-version mismatch accepted')
        summaries.append(dict(n=n, marker=data[506], sha256=sha256(data).hexdigest()))
    return summaries


if __name__ == '__main__':
    rom, axis, direct, steps = D['tables']()
    arithmetic(steps)
    cases = packets(rom,axis,direct,steps)
    print(json.dumps(dict(tests=tests,peaks=peaks,cases=cases,rom_sha256=sha256(rom).hexdigest()),
                     sort_keys=True,indent=2))
