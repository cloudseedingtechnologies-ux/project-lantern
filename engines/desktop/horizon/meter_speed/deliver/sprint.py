"""Untrusted host evaluator for the pinned Shore and Ripple implementations.

Use prepared plans. Nothing is retained about a wire or a request between calls.
Same public constructors and caps as horizon13/turbo.py. See README.md for scope.
"""
from pathlib import Path
from types import SimpleNamespace
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "horizon13/turbo.py").is_file())
sys.path.insert(0, str(ROOT / "horizon13"))
import turbo
from turbo import Meter, base, ck, need, ripple, sc, shore
from fast import clone, price

S = turbo.S


def charge(m, **counts):
    total = 0
    for key, count in counts.items():
        total += price[key] * count
    need(m.credits + total <= m.cap, "bulk ceiling")
    m.credits += total
    units = m.units
    for key, count in counts.items():
        units[key] += count


# Facet records the largest multiplier *before* debiting the operation,
# including on a refused setup charge. Its max-arity rule also differs from
# the grouped reader. Keep an independent meter for this branch.
_facet = base.facet
_dense_ops = _facet.M.OPS
_dense_price = _facet.M.PRICE
_missing = object()


class DenseMeter(_facet.Meter):
    def op(self, key, a, b=_missing, *rest):
        if rest or a is None or b is None:
            args = (a,) if b is _missing else (a, b, *rest)
            return super().op(key, *args)
        i = a.bit_length()
        j = 0 if b is _missing else b.bit_length()
        n = i if i > j else j
        multiply = key == 'Mult'
        if multiply and n > self.maxmul:
            self.maxmul = n
            need(n <= 511, 'multiplier')
        k = key if key in _dense_price else 'Compare'
        new = self.cost + _dense_price[k]
        if new > self.cap:
            self.denied = k
            raise _facet.M.Halt()
        self.cost = new
        self.t[k] += 1
        if n > 511 or (multiply and i + j > 511):
            self.tick('wide')
        y = _dense_ops[key](a) if b is _missing else _dense_ops[key](a, b)
        width = y.bit_length()
        if width > 1023:
            raise OverflowError()
        if width > self.maxwidth:
            self.maxwidth = width
        return y


class DenseCells(base.facet_horner.Cells):
    __init__ = clone(_facet.Cells.__init__, Meter=DenseMeter)


def dense_prepare(raw):
    return base.wide.make(raw, cls=DenseCells, policy='Horner')


_dense_full = clone(base.facet_read.ask, Meter=DenseMeter)


def dense_ask(state, a, b, cap):
    if cap != ck.CAP:
        return base.facet_read.ask(state, a, b, cap)
    return _dense_full(state, a, b, cap)


def screening(raw):
    """Fused structural decode and first stable counting pass."""
    need(type(raw) is bytes and len(raw) == ck.RAW and not any(raw[14336:]), 'wire')
    by_y = [[] for _ in range(257)]
    by_x = [[] for _ in range(257)]
    get = int.from_bytes
    for i in range(0, 14336, 7):
        n = get(raw[i:i+7], 'little')
        x, y = n & 511, (n >> 9) & 511
        a, b, c, d = (n >> 18) & 511, (n >> 27) & 511, (n >> 36) & 511, (n >> 45) & 511
        need(not n >> 54 and max(x, y, a, b, c, d) <= 256, 'raw code')
        by_y[y].append((x, y-128, a-128, b-128, c-128, d-128))
    for bucket in by_y:
        for row in bucket:
            by_x[row[0]].append(row)
    light = min(sum(map(bool, by_y)), sum(map(bool, by_x)))
    sites = []
    for x, bucket in enumerate(by_x, -128):
        prior = None
        for _, y, a, b, c, d in bucket:
            if y != prior:
                vals = [1, a, b, c, d]
                sites.append((x, y, vals))
                prior = y
            else:
                vals[0] += 1
                vals[1] += a
                vals[2] += b
                vals[3] += c
                vals[4] += d
    return sites, light, ck.old.estimate(len(sites)) + 1040


def finish(raw, sites, light, screen):
    """Group exactly ck.finish's bounded integer operations."""
    n = len(sites)
    need(1 <= n <= ck.MAX, 'capacity')
    groups = [[] for _ in range(12)]
    zero, fixed = [0]*4, [True]*4
    ref = sites[0][2]
    tests = 0
    for x, y, v in sites:
        groups[v[0].bit_length()-1].append((x, y, v))
        for i in range(4):
            z = v[i+1]
            if z:
                zero[i] += 1
            if fixed[i]:
                tests += 1
                if ref[0] * z != v[0] * ref[i+1]:
                    fixed[i] = False
    # bit_length, Sub, bucket increment, four zero tests for each item.
    # A fixed-lane check pays two multiplications and a comparison.
    extra = 7*n + sum(zero) + 5*tests
    need(extra <= 200000, 'finish')
    mask = sum(1 << i for i, r in enumerate(fixed) if r)
    packet, used = ck.serialize(groups, n, zero, mask)
    return ck.Seal(packet, ck.sha(raw), ck.sha(packet), n, used, screen, extra, light, tuple(zero), mask)


def side(m, poly, n, tick):
    """Q96 outward Horner enclosure, with uninterrupted complete steps."""
    # Scalar prefix and suffix cost <64 including both uncached ROM reads.
    # Bulk steps are narrow by the coefficient and degree bounds in README.
    if 12*(n-1) + 64 > m.cap - m.credits:
        return S.side(m, poly, n, tick)
    op = m.op
    bank = S.spectrum.Reader(S.spectrum.public(), m)
    bank.start(105)
    h = op('Add', op('RShift', tick, 6), 32)
    q = op('Add', op('BitAnd', tick, 63), 65)
    w = op('Mult', bank.near(h), bank.near(q))
    low = op('RShift', w, 390)
    high = op('Add', low, 2)
    bias = op('Sub', op('LShift', 1, 96), 1)
    lo = hi = op('LShift', poly[n-1], 96)
    mult = 0
    peak = 0
    for i in range(n-2, -1, -1):
        c = poly[i] << 96
        a = high if lo < 0 else low
        b = low if hi < 0 else high
        mult = max(mult, lo.bit_length(), hi.bit_length(), a.bit_length(), b.bit_length())
        p, r = lo * a, hi * b
        t = bias + r
        lo, hi = c + (p >> 96), c + (t >> 96)
        peak = max(peak, c.bit_length(), p.bit_length(), r.bit_length(), t.bit_length(),
                   lo.bit_length(), hi.bit_length())
    need(mult + high.bit_length() <= 511 and peak <= 511, 'narrow interval')
    steps = n - 1
    charge(m, Add=3*steps, Mult=2*steps, Compare=2*steps, RShift=2*steps, LShift=steps)
    m.width = max(peak, m.width)
    m.mul_width = max(mult, m.mul_width)
    if op('Gt', lo, 0):
        return 1
    if op('Lt', hi, 0):
        return -1
    return 0


partition = clone(S.partition, side=side)


def polynomial(m, ss, u, v):
    """Same coefficient order, debit failures and stopping tests as sign12."""
    k = len(ss)
    if 7*k + 3 > m.cap - m.credits:
        return turbo.polynomial(m, ss, u, v)
    op = m.op
    lo, hi = 2048, -2048
    peak = m.width
    mult = max(m.mul_width, u.bit_length(), v.bit_length())
    for x, y, _ in ss:
        a, b = x*u, y*v
        s = a + b
        if s < lo:
            lo = s
        if s > hi:
            hi = s
        mult = max(mult, x.bit_length(), y.bit_length())
        peak = max(peak, s.bit_length(), a.bit_length(), b.bit_length())
    charge(m, Add=k, Mult=2*k, Compare=k, max=k)
    m.width, m.mul_width = peak, mult
    n = op('Add', op('Sub', hi, lo), 1)
    if op('Eq', n, 1):
        return (0, ()), 'identity'
    width = 256 if op('LtE', n, 1024) else 128 if op('LtE', n, 2048) else 64
    limit = op('LShift', 1, width-1)
    if n + 7*k <= m.cap - m.credits:
        # Both score passes use the same multipliers. Even the smallest
        # charged limit dominates all residual sums and score differences.
        a = [0]*n
        for x, y, r in ss:
            a[(x*u + y*v) - lo] += r
        charge(m, Mult=2*k, Add=n + 2*k, Sub=k)
    else:
        a = [op('Add', 0, 0) for _ in range(n)]
        for x, y, r in ss:
            i = op('Sub', op('Add', op('Mult', x, u), op('Mult', y, v)), lo)
            a[i] = op('Add', a[i], r)
    if n <= m.cap - m.credits:
        for i, r in enumerate(a, 1):
            if r:
                break
        charge(m, Compare=i)
        if not r:
            return (0, ()), 'identity'
    elif all(op('Eq', z, 0) for z in a):
        return (0, ()), 'identity'
    for j in range(128):
        total = 0
        if 3*n <= m.cap - m.credits:
            for i in range(n):
                total += a[i]
                if abs(total) >= limit:
                    charge(m, Add=i+1, abs=i+1, Compare=i+1)
                    m.width = max(m.width, total.bit_length())
                    return None, 'width'
                a[i] = total
            charge(m, Add=n, abs=n, Compare=n)
        else:
            for i in range(n):
                total = op('Add', total, a[i])
                if op('GtE', op('abs', total), limit):
                    return None, 'width'
                a[i] = total
        if op('Eq', total, 0):
            n = op('Sub', n, 1)
            continue
        if op('Lt', j, 2):
            return None, 'degree'
        positive = op('Gt', total, 0)
        sign = j if positive else op('USub', j)
        low, high = (0, total) if positive else (total, 0)
        if 2*n <= m.cap - m.credits:
            for i in range(n):
                if a[i] < low:
                    charge(m, Compare=2*i + 1)
                    break
                if a[i] > high:
                    charge(m, Compare=2*i + 2)
                    break
            else:
                charge(m, Compare=2*n)
                return (sign, ()), 'abel'
        elif all(op('GtE', a[i], low) and op('LtE', a[i], high) for i in range(n)):
            return (sign, ()), 'abel'
        t = partition(m, a, n, u, v, 1 if positive else -1)
        return ((sign, t), 'radial' if t else 'grid') if t is not None else (None, 'uncertain')
    return None, 'order'


def residual(op, co, j, total):
    return op('Sub', op('LShift', co[j+1], 11), op('Mult', co[0], total))


def centered(m, sites, j, total):
    """Retain the original index of the first nonzero centered coefficient."""
    n = len(sites)
    first = None
    ss = []
    if 5*n > m.cap - m.credits:
        op = m.op
        for i, (x, y, co) in enumerate(sites):
            r = residual(op, co, j, total)
            if op('NotEq', r, 0):
                if first is None:
                    first = i
                ss.append((x, y, r))
    else:
        peak = m.width
        mult = max(m.mul_width, total.bit_length())
        for i, (x, y, co) in enumerate(sites):
            a, b = co[j+1] << 11, co[0] * total
            r = a - b
            if r:
                if first is None:
                    first = i
                ss.append((x, y, r))
            mult = max(mult, co[0].bit_length())
            peak = max(peak, a.bit_length(), b.bit_length(), r.bit_length())
        charge(m, LShift=n, Mult=n, Sub=n, Compare=n)
        m.width, m.mul_width = peak, mult
    return ss, first


def matches(m, sites, j, total, old_r, peer, prior, z):
    if 13*len(sites) > m.cap - m.credits:
        op = m.op
        return all(op('Eq', op('Mult', residual(op, co, j, total), old_r),
                      op('Mult', residual(op, co, peer, prior), z)) for _, _, co in sites)
    # Both residual computations already contributed their exact peaks to m.
    # Recompute them and debit them again up through the first mismatch.
    mult = max(m.mul_width, old_r.bit_length(), z.bit_length())
    peak = m.width
    for i, (_, _, co) in enumerate(sites, 1):
        left = (co[j+1] << 11) - co[0]*total
        right = (co[peer+1] << 11) - co[0]*prior
        a, b = left*old_r, right*z
        mult = max(mult, left.bit_length(), right.bit_length())
        peak = max(peak, a.bit_length(), b.bit_length())
        if a != b:
            break
    charge(m, LShift=2*i, Mult=4*i, Sub=2*i, Compare=i)
    m.width, m.mul_width = peak, mult
    return a == b


def issue(m, sites, fixed, terms, notes):
    """Preserve sign12's candidate search, proof order and atomic term writes."""
    op = m.op
    prev = []
    for j in range(4):
        if fixed & (1 << j):
            continue
        total = 0
        if len(sites) <= m.cap - m.credits:
            peak = m.width
            for _, _, co in sites:
                total += co[j+1]
                if (bits := total.bit_length()) > peak:
                    peak = bits
            charge(m, Add=len(sites))
            m.width = peak
        else:
            for _, _, co in sites:
                total = op('Add', total, co[j+1])
        if not S.moment.boundary(op, total):
            continue
        exp = op('Sub', op('bit_length', op('abs', total)), 9) if op('NotEq', total, 0) else 0
        odd = op('RShift', total, exp)
        ss, first = centered(m, sites, j, total)
        need(ss, 'fixed site')
        data = []
        for peer, prior, index, old_r, old_terms in prev:
            if op('NotEq', first, index):
                continue
            z = ss[0][2]
            if matches(m, sites, j, total, old_r, peer, prior, z):
                flip = op('Lt', op('Mult', old_r, z), 0)
                for u, v, k, cuts in old_terms:
                    a = (u, v, op('USub', k) if flip else k, cuts)
                    for _ in range(8 + 5*len(cuts)):
                        m.debit('Add')
                    terms.append((j, odd, exp, *a))
                    notes.append([j, u, v, 'copy', peer])
                break
        else:
            rays, search = S.candidates(m, ss)
            for u, v in rays:
                info, reason = polynomial(m, ss, u, v)
                notes.append([j, u, v, reason, search])
                if info is not None:
                    a = (u, v, *info)
                    for _ in range(8 + 5*len(info[1])):
                        m.debit('Add')
                    terms.append((j, odd, exp, *a))
                    data.append(a)
                    if len(data) == 4:
                        break
            prev.append((j, total, first, ss[0][2], data))
        del ss


prepare = clone(S.prepare, Meter=Meter, issue=issue)


def engine_for(prepare):
    return clone(base.make,
                 ck=SimpleNamespace(**(vars(ck) | dict(screening=screening, finish=finish))),
                 arc=SimpleNamespace(witness=SimpleNamespace(prepare=prepare)),
                 facet_horner=SimpleNamespace(prepare=dense_prepare))


engine = engine_for(prepare)


def light(op, groups, rom, f, policy):
    """F105 only. Preserve positive and negative partial-sum peaks."""
    need(f == 105, "precision")
    m = op.__self__
    rom.start(105)
    entries = [0] * 129
    raw = rom.bank
    start = rom.count

    def near(i):
        # Each 64-byte block is shared by a pair of stored factors.
        j = i & ~1
        chunk = raw[32*j:32*j+64]
        entries[j] = int.from_bytes(chunk[:32], 'little')
        if j < 128:
            entries[j+1] = int.from_bytes(chunk[32:], 'little')
        rom.count += 1
        rom.size += len(chunk)
        return entries[i]
    weighted = []
    mass = mult = 0
    for s, co in groups:
        h = (s >> 6) + 32
        i = (s & 63) + 65
        a = entries[h]
        if not a:
            a = near(h)
        b = entries[i]
        if not b:
            b = near(i)
        w = a * b
        if (k := w.bit_length()) > mult:
            mult = k
        mass += w * co[0]
        weighted.append((w, co))
    # Every w is positive, larger than a, b or any coefficient. Thus mass
    # also bounds every denominator prefix and every individual w.
    peak = mass.bit_length()
    t = [mass, 0, 0, 0, 0]
    n = len(groups)
    slots = n
    tests = 0
    hit = []
    for j, code in enumerate(policy, 1):
        if code == 2:
            hit.append(False)
            continue
        value = used = 0
        for w, co in weighted:
            z = co[j]
            if (code or not used) and not z:
                continue
            product = w * z
            value += product
            if (k := product.bit_length()) > peak:
                peak = k
            if (k := value.bit_length()) > peak:
                peak = k
            used += 1
        # Class 0 stops checking at the first nonzero, class 1 never stops.
        tests += n if code or not used else n - used + 1
        slots += used
        t[j] = value
        hit.append(bool(used))
    charge(m, Mult=n + slots, Add=slots, Compare=tests, RShift=n, BitAnd=n, rom=rom.count-start)
    m.width = max(m.width, peak)
    m.mul_width = max(m.mul_width, mult)
    return t, hit


def factor_loader(bank, shift, middle):
    """Single-stage ROM view. Only cache blocks actually fetched for this request."""
    n = 129 if shift == 6 else 273
    entries = [None] * n
    raw = bank.bank
    if middle and shift == 6:
        def load_mid(i):
            at = 63*i
            block = raw[at:at+63]
            entries[i] = int.from_bytes(block[1:], 'little')
            bank.count += 1
            bank.size += 63
            return entries[i]
        return entries, load_mid

    tails = [None] * ((n+3) >> 2)
    offset = n * 83

    def load(i):
        g = i >> 2
        rest = tails[g]
        if rest is None:
            at = offset + 80*g
            rest = tails[g] = raw[at:at+80]  # last block contains only 20 bytes
            bank.count += 1
            bank.size += len(rest)
        at = 20*(i & 3)
        block = raw[83*i:83*i+83]
        bank.count += 1
        bank.size += 83
        tail = rest[at:at+20]
        if middle:
            entries[i] = int.from_bytes(block[41:] + tail, 'little')
        else:
            entries[i] = (int.from_bytes(block[51:] + tail, 'little'),
                          int.from_bytes(block[:51], 'little'))
        return entries[i]
    return entries, load


def outer_high(m, parts, fetch, offset, axes):
    """Meter Beam's four separate products for every signed block and axis."""
    t = [0] * 5
    peak, mult = m.width, m.mul_width
    wide = 0
    for j, (H, L) in parts.items():
        u, v = fetch(j + offset)
        nu, nv = u.bit_length(), v.bit_length()
        mult = max(mult, nu, nv)
        for k in axes:
            h, l = H[k], L[k]
            nh, nl = h.bit_length(), l.bit_length()
            mult = max(mult, nh, nl)
            wide += (nh + nv > 511) + (nl + nu > 511) + (nl + nv > 511) + (nh + nu > 511)
            p, q, r, z = h * v, l * u, l * v, h * u
            a = p + q
            b = a + (r >> 408)
            c = z + (b >> 408)
            value = t[k] + c
            np, nq, nr, nz = p.bit_length(), q.bit_length(), r.bit_length(), z.bit_length()
            na, nb, nc = a.bit_length(), b.bit_length(), c.bit_length()
            # r>>408 and b>>408 are narrow. Arithmetic shifts cannot increase
            # an absolute bit length, even when signed and rounded downward.
            wide += (np > 511 or nq > 511) + (nr > 511) + (na > 511) + (nb > 511)
            wide += (nz > 511) + (nc > 511 or t[k].bit_length() > 511)
            peak = max(peak, np, nq, nr, nz, na, nb, nc, value.bit_length())
            t[k] = value
    terms = len(parts) * len(axes)
    charge(m, Mult=4 * terms, Add=4 * terms, RShift=2 * terms, wide=wide)
    m.width, m.mul_width = peak, mult
    return tuple(t)


def grouped(shift, op, bins, rom, active):
    m = op.__self__
    mask = (1 << shift) - 1
    offset = (1 << shift) + (2048 >> shift)
    hit = [True, False, False, False, False]
    tests = slots = 0
    parts = {}
    start = rom.count
    entries, fetch = factor_loader(rom, shift, False)
    for s, row in bins:
        j = s >> shift
        i = s & mask
        u, v = entries[i] or fetch(i)
        if j not in parts:
            parts[j] = ([0]*5, [0]*5)
        h, l = parts[j]
        for k in active:
            z = row[k]
            if not hit[k]:
                tests += 1
                if not z:
                    continue
                hit[k] = True
            h[k] += u * z
            l[k] += v * z
            slots += 1
    charge(m, Add=2*slots, Mult=2*slots, Compare=tests, RShift=len(bins), BitAnd=len(bins))
    t = outer_high(m, parts, fetch, offset, active)
    charge(m, rom=rom.count-start)
    return t, tuple(hit[1:]), len(parts)


def medium(reader, shift, op, bins, bank, active, fixed):
    m = op.__self__
    small = shift == 6
    if small:
        bank.start(348)
    offset = 32 if small else 264
    index = 65 if small else 0
    mask = (1 << shift) - 1
    hit = [True, False, False, False, False]
    parts = {}
    tests = slots = 0
    start = bank.count
    entries, weight = factor_loader(bank, shift, True)
    for s, row in bins:
        j = s >> shift
        i = index + (s & mask)
        w = entries[i] or weight(i)
        if j not in parts:
            parts[j] = [0]*5
        v = parts[j]
        for k in active:
            z = row[k]
            if not hit[k]:
                tests += 1
                if not z:
                    continue
                hit[k] = True
            slots += 1
            v[k] += w * z
    t = [0]*5
    mult, peak = m.mul_width, m.width
    wide = 0
    for j, row in parts.items():
        u = weight(j + offset)
        nu = u.bit_length()
        if nu > mult:
            mult = nu
        for k in active:
            z = row[k]
            nz = z.bit_length()
            if nz > mult:
                mult = nz
            p = z * u
            np = p.bit_length()
            q = p >> 488
            wide += (nu + nz > 511) + (np > 511) + (q.bit_length() > 511 or t[k].bit_length() > 511)
            t[k] += q
            peak = max(peak, np, t[k].bit_length())
    terms = len(parts) * len(active)
    charge(m, Add=slots + terms, Mult=slots + terms, Compare=tests, RShift=len(bins) + terms,
           BitAnd=len(bins), wide=wide, rom=bank.count-start)
    m.width, m.mul_width = peak, mult
    if not any(hit[1:]):
        return (348, tuple(t), (0,)*4, tuple(hit[1:]), 'YES', (0,)*4, 'zero', 0), len(parts)
    a = sc.centers(op, t, 348)
    values = tuple(reader.snap(op, z) if fixed & (1 << j) else z for j, z in enumerate(a))
    flags = [z and not fixed & (1 << j) for j, z in enumerate(hit[1:])]
    y, w, why, risk = sc.decide(op, values, 348, flags, True)
    return (348, tuple(t), values, tuple(hit[1:]), y, w, why, int(risk)), len(parts)


def choose64(op, n, p, count, bins):
    # Every block counted once. The largest signed block index has 6 bits,
    # and the largest distinct count has 7. The charged constant 1900 below
    # already dominates both. Keep all subsequent schedule operations scalar.
    probe = op('LtE', p, 800)
    if probe:
        distinct = len({s >> 6 for s, _ in bins})
        charge(op.__self__, RShift=p, Compare=p, Add=distinct)
        a = op('Mult', 7, n)
        b = op('Mult', op('Sub', op('Mult', 6, count), 1), p)
        c = op('Add', 1900, op('Mult', op('Add', op('Mult', 34, count), 1), distinct))
        high = op('Add', op('Add', a, b), c)
        if op('LtE', high, ck.CAP):
            common = op('Add', 900, op('Mult', op('Add', 4, op('Mult', 3, count)), p))
            two = op('Add', high, common)
            if op('LtE', two, ck.CAP):
                both = op('Add', two, op('Mult', 20, p))
                if op('LtE', both, ck.CAP):
                    return (105, ripple.F), True, both
                return (105, ripple.F), False, two
            return (ripple.F,), False, high
    return (348,), False, 7*n + 12*p + 4700 + (2*p + 65 if probe else 0)


def specialize(reader, shift):
    bank = SimpleNamespace(**(vars(reader.beam) | dict(grouped=lambda *args: grouped(shift, *args))))
    fast = SimpleNamespace(project=turbo.fast.project, sums=light)
    run = clone(reader.core, Meter=Meter, beam=bank, fast=fast,
                choose=choose64 if shift == 6 else reader.choose,
                medium=lambda *args: medium(reader, shift, *args),
                stage=clone(reader.stage, fast=fast))

    def call(s, a, b, cap, rapid):
        if cap == ck.CAP:
            return run(s, a, b, cap, True)
        return reader.core(s, a, b, cap, False)

    make = clone(reader.make, base=SimpleNamespace(make=engine))
    ask = clone(reader.ask, core=call, base=SimpleNamespace(facet_read=SimpleNamespace(ask=dense_ask)))
    receive = clone(reader.receive, make=make)
    response = clone(reader.response, ask=ask)
    verify = clone(reader.verify, receive=receive, response=response)
    return SimpleNamespace(make=make, ask=ask, core=call, receipt=reader.receipt,
                           receive=receive, response=response, verify=verify)


Shore = specialize(shore, 8)
Ripple = specialize(ripple, 6)
