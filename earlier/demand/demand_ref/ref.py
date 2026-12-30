"""Independent offline packet and center check, synthetic scalar Branch102 / Line102.

Only assess(raw, branch_packet, line_packet) is required. No producer, stored
tables, private wire data or other local files are read. Exponential bounds
and direct products here use an unrestricted verification budget.
"""
from bisect import bisect_left
from functools import cache
from math import factorial
from struct import iter_unpack, unpack_from


def need(condition, *detail):
    if not condition:
        raise ValueError(detail)


@cache
def _floor(t):
    """Force the Q656 floor of exp(t/512) by a signed Taylor enclosure."""
    need(-2048 <= t <= 2048, 'exp argument')
    if not t:
        return 1 << 656
    one = 1 << 704
    a = b = one
    for j in range(192, 0, -1):
        d = 512*j
        if t < 0:
            a, b = b, a
        a, b = one + (a*t)//d, one - ((-b*t)//d)
    low, high = (a-1) >> 48, (b+1) >> 48
    need(low == high, 'ambiguous exponential floor', t)
    return low


@cache
def _tables():
    """Check every possible chain node. Return Q250, direct Q656, walked Q656."""
    need(2*4**193*(1 << 704) < factorial(193), 'Taylor remainder')
    tables = {}
    for m in range(1, 17):
        step = _floor(m)
        need(step.bit_length() == 657, 'high step width')
        rising = step >> 382
        falling = (1 << 548)//(rising+1)
        for sign, start in [(-1, falling), (1, rising)]:
            branch = [1 << 274, start]
            line = start
            for k in range(1, 129):
                if k > 1:
                    line = (line*start) >> 274
                    a, b = divmod(k, 2)
                    branch.append((branch[a]*branch[a+b]) >> 274)
                target = _floor(sign*m*k) >> 406
                need(branch[k] >> 24 == line >> 24 == target, 'power', m, sign, k)
                need(max(branch[k],line).bit_length() <= 280, 'low width')
        need((1 << 274) >> 24 == _floor(0) >> 406, 'center')
        w = [1 << 656]
        for j in range(256):
            w.append((w[-1]*step) >> 656)
        need(w[-1].bit_length() <= 668, 'high width')
        for q in (-m, m):
            direct = tuple(_floor(q*k) for k in range(-128,129))
            low = tuple(x >> 406 for x in direct)
            tables[q] = low, direct, tuple(w if q > 0 else reversed(w))
    return tables


def _raw(data):
    need(type(data) is bytes and len(data) == 20480, 'physical bytes')
    rows = {}
    for fields in iter_unpack('<5h', data):
        need(all(-128 <= i <= 128 for i in fields), 'physical range')
        k = fields[0]
        row = rows.setdefault(k, [0, 0, 0, 0, 0])
        row[0] += 1
        for i in range(1,5):
            row[i] += fields[i]
    return tuple((k, tuple(rows[k])) for k in sorted(rows))


def _masks(rows):
    zero = prop = 0
    for lane in range(1,5):
        total = sum(row[lane] for k,row in rows)
        if all(row[lane] == 0 for k,row in rows):
            zero |= 1 << (lane-1)
        if all(row[lane]*2048 == total*row[0] for k,row in rows):
            prop |= 1 << (lane-1)
    return zero, prop


def _nodes(rows, orientation):
    nodes = {}
    def expand(t):
        if t <= 1 or t in nodes:
            return
        i = t//2
        j = t-i
        nodes[t] = (t, i, j)
        expand(i)
        expand(j)
    for k, row in rows:
        expand(orientation*k)
    return [nodes[k] for k in sorted(nodes)]


def _packet(buf, rows, zero, prop, branch):
    kind = 'Branch' if branch else 'Line'
    need(type(buf) is bytes and len(buf) == 15872, kind, 'packet bytes')
    J, z, p, neg, pos = unpack_from('<H4B',buf)
    need((J,z,p) == (len(rows),zero,prop), kind, 'inventory or masks')
    offset = 6
    for sign, count in [(-1,neg), (1,pos)]:
        nodes = _nodes(rows,sign) if branch else []
        need(count == len(nodes), kind, 'node count', sign)
        for node in nodes:
            need(unpack_from('3B',buf,offset) == node, kind, 'node', sign, node)
            offset += 3
    # Each 101-bit item fits into a 14-byte window from its first byte.
    for index, (k, row) in enumerate(rows):
        byte, bit = divmod(index*101,8)
        i = offset+byte
        item = int.from_bytes(buf[i:i+14],'little') >> bit
        need((item & 511)-128 == k and (item >> 9) & 4095 == row[0], kind,'row',index)
        for j in range(4):
            num = (item >> (21+20*j)) & 1048575
            if num >= 524288:
                num -= 1048576
            need(num == row[j+1], kind, 'value', index, j)
    byte, bit = divmod(J*101,8)
    end = offset + byte
    if bit:
        need(buf[end] >> bit == 0, kind, 'final unused bits')
        end += 1
    need(end <= (4013 if branch else 3251) and not any(buf[end:]), kind, 'padding')
    return end


def _units(w):
    # Positive finite BF16 words from 0 through 1, in least subnormal units.
    level, sig = divmod(w,128)
    return sig if level == 0 else (128+sig) << (level-1)


# Twice the positive midpoints, built by summing neighboring exact BF16 values.
_MID = tuple(_units(i)+_units(i+1) for i in range(0x3f80))
_MID_X = tuple(t << 101 for t in _MID)


def _sign(x):
    return (x > 0) - (x < 0)


def _means(rows, table):
    d = a = b = c = e = 0
    for k, (count,s,t,u,v) in rows:
        w = table[k+128]
        d += count*w
        a += s*w
        b += t*w
        c += u*w
        e += v*w
    return d, (a,b,c,e)


def _ordinary(n,d,h,r,zero,prop):
    x = [(z << 228)//d for z in n]
    for i,v in enumerate(n):
        j = bisect_left(_MID_X,abs(x[i])-1)
        if j == len(_MID_X) or abs(_MID_X[j]-abs(x[i])) > 1:
            continue
        gap = (abs(v) << 127) - d*_MID[j]
        if abs(gap) << 109 > d:
            shift = _sign(gap)
        elif not gap and (prop >> i) & 1:
            shift = 0
        else:
            g = (abs(h[i]) << 127) - r*_MID[j]
            if abs(g) << 512 <= r:
                continue
            shift = _sign(g)
        x[i] = _sign(v)*(_MID_X[j]+shift)
    if max(map(abs,x)) >= (15 << 102):
        for i,v in enumerate(n):
            if (zero >> i) & 1 or abs(x[i]) > 1:
                continue
            if abs(v) << 236 > d:
                x[i] = _sign(v)
            elif abs(h[i]) << 639 > r:
                x[i] = _sign(h[i])
    return tuple(x)


def assess(raw, branch_packet, line_packet):
    """Verify all bytes and return {signed_q: (tuple_of_centers,F,zero_mask)}."""
    rows = _raw(raw)
    z, p = _masks(rows)
    _packet(branch_packet, rows, z, p, True)
    _packet(line_packet, rows, z, p, False)
    low_tail = [sum(min(row[i],0) for k,row in rows) for i in range(1,5)]
    high_tail = [sum(max(row[i],0) for k,row in rows) for i in range(1,5)]
    out = {}
    for q,(low,exact,high) in _tables().items():
        d, n = _means(rows,low)
        r, h = _means(rows,high)
        level = max(map(abs,n)) << 128
        if d <= level < 64*d:
            F = 498
            centers = tuple((i << 624)//r for i in h)
            need(max(map(abs,centers)) < (17 << 498),'marked center',q)
        else:
            F = 102
            centers = _ordinary(n,d,h,r,z,p)
        # Separate outward interval from exact Q656 floors at every signed product.
        D, N = _means(rows,exact)
        for i,x in enumerate(centers):
            lo = N[i] + low_tail[i]
            hi = N[i] + high_tail[i]
            need((x-2)*(D+2048 if lo >= 0 else D) <= (lo << (126+F)), 'lower',q,i)
            need((x+2)*(D if hi >= 0 else D+2048) >= (hi << (126+F)), 'upper',q,i)
            need(abs(x).bit_length() <= 503, 'stored width',q,i)
            if (p >> i) & 1:
                need(x == (low_tail[i]+high_tail[i]) << (115+F), 'constant',q,i)
            if (z >> i) & 1:
                need(x == 0, 'zero', q,i)
        out[q] = centers, F, z
    return out

