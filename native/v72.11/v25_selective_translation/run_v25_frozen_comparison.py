"""Astra v2.5 Pre-Registered 500-Byte Selective Translation Frozen Comparison.

Single-core CPU script (run with `nice -n 19 python3 -B`). Zero GPU, zero writes
outside v25_selective_translation/. Strictly adheres to PREREGISTRATION_V25.md
(single unseen seed "202612287211", zero rerolls, zero post-hoc edits).
"""
from collections import Counter, defaultdict
from hashlib import sha256
from math import comb, factorial, isqrt
from pathlib import Path
from struct import unpack
import ast
import csv
import json
import os
import platform
import statistics
import sys
import time

HERE = Path(__file__).resolve().parent
INTAKE = HERE.parent / 'intake_astra_v2_4' / 'unpacked'
sys.path.insert(0, str(INTAKE))
os.environ['ASTRA_V22_DIR'] = str(INTAKE / 'old')

import compare as c24
import abel
import local as local24
import independent23
from engine import (
    CAP, GATES, KERNEL, NODE, NODES, PRICE, Halt, Meter,
    build, digest, meter, need, unpack_shard, wire,
)
from study import referee

PREREG_PATH = HERE / 'PREREGISTRATION_V25.md'
POLY_V25_PATH = HERE / 'poly_v25.py'
UNSEEN_SEED = '202612287211'
METHODS = ('A13', 'never-shift', 'always-shift', 'selective-shift')

# Exact query-blind worst-case allowance A_max(b) = 28 + max_{1<=|q|<=16} T(q, b).
A_MAX = {0: 29, 1: 29, 2: 29, 3: 29, 4: 29, 5: 29, 6: 30, 7: 776446}


def compile_poly_v25():
    src = ast.parse(POLY_V25_PATH.read_bytes())
    for i, n in enumerate(src.body):
        if isinstance(n, ast.FunctionDef):
            src.body[i] = meter.Instrument().visit(n)
    return compile(ast.fix_missing_locations(src), 'poly_v25.py', 'exec')


CODE_V25 = compile_poly_v25()


def choose_anchor_b(ks, policy):
    """Query-blind per-column shift decision using ONLY sealed support ks."""
    kmin, kmax = ks[0], ks[-1]
    r0 = max(abs(kmin), abs(kmax))
    b0 = (max(1, r0) - 1).bit_length()
    h = (kmin + kmax) // 2
    rs = max(kmax - h, h - kmin)
    bs = (max(1, rs) - 1).bit_length()
    if policy == 'never-shift':
        return 0, b0, b0, bs
    if policy == 'always-shift':
        return h, bs, b0, bs
    if policy == 'selective-shift':
        # Shift iff worst-case query-blind Taylor allowance drops by >= 2x (b0==7 and bs<=6).
        if A_MAX[b0] >= 2 * A_MAX[bs]:
            return h, bs, b0, bs
        return 0, b0, b0, bs
    raise ValueError(f'unknown policy: {policy}')


def pack_v25(col, policy, layers=13):
    e, v = abel.prefix(col, layers)
    if not v:
        return b'\xff' + bytes(99), dict(e=255, a=0, anchor=0, b=0, b0=-1, bs=-1, shifted=False)
    a = (sum(map(abs, v)) - 1).bit_length()
    need(0 <= a <= 30, 'exponent')
    raw_terms = [(k, x) for k, x in enumerate(v, -128) if x]
    ks = [k for k, _ in raw_terms]
    anchor, bpow, b0, bs = choose_anchor_b(ks, policy)
    need(-128 <= anchor <= 128 and 0 <= bpow <= 7, 'anchor/b range')
    terms = [(k - anchor, x) for k, x in raw_terms]
    buf = bytearray((e, a))
    for j in range(19):
        s = sum(x for _, x in terms)
        buf.extend((((s << 39) + (1 << (a + 7 * j))) >> (a + 7 * j + 1)).to_bytes(5, 'little', signed=True))
        terms = [(k, k * x) for k, x in terms]
    buf.extend(anchor.to_bytes(2, 'little', signed=True))
    buf.append(bpow)
    need(len(buf) == 100, 'column size')
    meta = dict(e=e, a=a, anchor=anchor, b=bpow, b0=b0, bs=bs, shifted=(anchor != 0))
    return bytes(buf), meta


def unpack_v25(b):
    need(len(b) == 512 and not any(b[500:]), 'root dimensions/padding')
    for j in range(5):
        p = 100 * j
        e, a = b[p:p + 2]
        if e == 255:
            need(not any(b[p + 1:p + 100]), 'canonical zero column')
            yield 255, 0, [0] * 19, 0, 0
        else:
            need(0 <= e <= 13 and 0 <= a <= 30, 'e/a range')
            anchor = int.from_bytes(b[p + 97:p + 99], 'little', signed=True)
            bpow = b[p + 99]
            need(-128 <= anchor <= 128 and 0 <= bpow <= 7, 'anchor/b decode')
            coeffs = [int.from_bytes(b[k:k + 5], 'little', signed=True) for k in range(p + 2, p + 97, 5)]
            yield e, a, coeffs, anchor, bpow


def seal_v25(original, policy, layers=13):
    need(len(original) == 31 * 512, 'tree length')
    cols = [x for s in range(8) for _, x in unpack_shard(original[(s + 7) * 512:(s + 8) * 512], s)]
    parts = []
    metas = []
    for c in zip(*cols):
        rec, m = pack_v25(list(c), policy, layers)
        parts.append(rec)
        metas.append(m)
    root = b''.join(parts)
    need(len(root) == 500, '500-byte layout')
    return root.ljust(512, b'\0') + original[512:], metas


def read_v25(t, rom, q, detail=True, cap=CAP):
    need(len(t) == 31 * NODE and 0 < abs(q) <= 16 and type(q) is int and 0 <= cap <= CAP, 'card')
    met = Meter(cap, rom)
    f = met.fn
    exec(CODE_V25, f.__dict__)
    exec(KERNEL, f.__dict__)
    rec = []
    slots = []
    attempts = 0

    def consume(i):
        need(1 <= i <= 15 and i not in slots and len(slots) < NODES, 'slots')
        slots.append(i)
        return t[(i - 1) * 512:i * 512]

    def vote(box, path, bits):
        nonlocal attempts
        attempts += 1
        need(attempts <= GATES, 'attempts')
        w, ok = f.gate(box)
        rec.append(dict(box=box, action=path, words=w, ok=ok, bits=bits, cost=met.cost,
                        div_at_end=met.t['FloorDiv']))
        return w if ok else ()

    def done(reason, w=()):
        need(met.cost <= cap and sum(met.t[k] * PRICE[k] for k in PRICE) == met.cost, 'cost')
        return dict(
            status='YES' if w else 'HOLD',
            words=w,
            reason=reason,
            credits=met.cost,
            trace=rec,
            units=dict(met.t),
            attempts=attempts,
            visits=slots,
            opens=[],
            denied=met.denied,
        )

    def groups():
        for s in range(8):
            yield from unpack_shard(consume(8 + s), s)

    try:
        w = vote(f.poly(met.fetch, unpack_v25(consume(1)), q), 'poly', 192)
        if w:
            return done('root', w)
        if detail:
            w = vote(f.fine(met.fetch, groups(), q), 'detail', 128)
            if w:
                return done('detail', w)
        return done('hold')
    except Halt:
        return done('budget')


def verify_v25_root(t, rows, policy, layers=13):
    """Independent physical-row audit of a 500-byte v2.5 root record."""
    if len(t) != 31 * 512 or any(t[500:512]):
        raise ValueError('root length or trailing 12-byte padding nonzero')
    agg = [[0] * 257 for _ in range(5)]
    for k, *v in rows:
        agg[0][k + 128] += 1
        for i, x in enumerate(v, 1):
            agg[i][k + 128] += x
    for i, col in enumerate(agg):
        buf = t[100 * i:100 * i + 100]
        if not any(col):
            if buf != bytes([255]) + bytes(99):
                raise ValueError('non-canonical zero column')
            continue
        p, a = buf[0], buf[1]
        if not (0 <= p <= layers and 0 <= a <= 30):
            raise ValueError('invalid e or a')
        # Binomial inverse convolution: solve (1 - X)^p u = col
        u = list(col)
        kernel = [(-1) ** m * comb(p, m) for m in range(1, p + 1)]
        for j in range(257):
            u[j] -= sum(w * u[j - m] for m, w in enumerate(kernel, 1) if j >= m)
        if p and any(u[-p:]):
            raise ValueError('nonzero boundary remainder')
        norm = sum(map(abs, u))
        if not (norm > 0 and (1 << a) >= norm and (1 << a) < 2 * norm):
            raise ValueError('scale exponent mismatch')
        pts = [(j - 128, val) for j, val in enumerate(u) if val]
        ks = [k for k, _ in pts]
        exp_h, exp_b, _, _ = choose_anchor_b(ks, policy)
        h = int.from_bytes(buf[97:99], 'little', signed=True)
        b = buf[99]
        if h != exp_h or b != exp_b:
            raise ValueError(f'policy mismatch: got ({h},{b}), expected ({exp_h},{exp_b})')
        rad = max(1, max(abs(k - h) for k in ks))
        if not ((1 << b) >= rad and (b == 0 or (1 << (b - 1)) < rad)):
            raise ValueError('radius bound mismatch')
        for r in range(19):
            den = 1 << (a + 7 * r)
            val = int.from_bytes(buf[2 + 5 * r:7 + 5 * r], 'little', signed=True)
            num = sum(val_k * ((k - h) ** r) for k, val_k in pts) << 38
            if not (-den <= 2 * (num - val * den) < den):
                raise ValueError(f'quantized moment mismatch col={i} r={r}')
    return True


def verify_taylor_theorem():
    """Exhaustive exact-integer verification of the closed-form Taylor tail theorem."""
    W = (4 ** 18) * factorial(18)
    checked = 0
    for b in range(8):
        max_t = 0
        for q in range(1, 17):
            num = (5 * (q ** 19)) << 38
            den = (304 * W) << (19 * (7 - b))
            exact_tail = -((-num) // den)
            if exact_tail > max_t:
                max_t = exact_tail
            if b <= 5:
                need(exact_tail == 1, f'b={b} q={q} tail!=1')
            elif b == 6:
                need(exact_tail == (2 if q == 16 else 1), f'b=6 q={q} mismatch')
            checked += 1
        need(28 + max_t == A_MAX[b], f'A_MAX mismatch at b={b}')
    return dict(pairs_checked=checked, exact_A_max=dict(A_MAX), status='PASS')


# -------------------- Fresh Unseen Multi-Regime Challenge (v2.5) --------------------

class Draw25:
    """Independent SHA-256 rejection-sampling RNG. No reader or oracle inputs."""
    def __init__(self, seed, block, tag):
        self.key = f'EE25/v25/{block}/{tag}/'.encode() + seed.encode()
        self.count = 0
        self.left = []

    def pick(self, n):
        if not 1 <= n <= 65536:
            raise ValueError('modulus')
        while True:
            if not self.left:
                h = sha256(self.key + self.count.to_bytes(8, 'big')).digest()
                self.count += 1
                self.left = list(unpack('>16H', h))
            x = self.left.pop()
            if x < 65536 - 65536 % n:
                return x % n

    def shuffle(self, a):
        for i in range(len(a) - 1, 0, -1):
            j = self.pick(i + 1)
            a[i], a[j] = a[j], a[i]

    def signed(self, lo, hi):
        val = lo + self.pick(hi - lo + 1)
        return val if self.pick(2) == 0 else -val


def expand25(rng, keys, n):
    a = list(keys)
    a.extend(keys[rng.pick(len(keys))] for _ in range(n - len(keys)))
    rng.shuffle(a)
    return a


def emit_binomial(start, p, vec):
    rows = []
    for b in range(p + 1):
        rem = [((-1) ** (p - b)) * comb(p, b) * x for x in vec]
        while any(rem):
            col = tuple(max(-128, min(128, t)) for t in rem)
            rows.append((start + b, *col))
            rem = [x - y for x, y in zip(rem, col)]
    return rows


def gen_broad_sym(rng, j):
    keys = expand25(rng, list(range(-128, 128)), 1024)
    rows = []
    for idx, k in enumerate(keys):
        v1 = rng.signed(1, 120)
        v2 = rng.signed(1, 120)
        v3 = rng.signed(1, 120)
        v4 = rng.signed(1, 120)
        d2 = 1 if idx < 16 else 0
        d4 = -1 if idx < 16 else 0
        rows.append((k, v1, v2 + d2, v3, v4 + d4))
        rows.append((k + 1, -v1, -v2, -v3, -v4))
    rng.shuffle(rows)
    return rows


def gen_broad_asym(rng, j):
    if j % 2 == 0:
        lo, hi = -128, 8 + 10 * j
        k_end, k_other = lo, hi - 1
    else:
        lo, hi = -(8 + 10 * j), 128
        k_end, k_other = hi - 1, lo
    u1, v1 = (65, -63) if j < 4 else (-63, 65)
    u3, v3 = (-63, 65) if j < 4 else (65, -63)
    rows = []
    for _ in range(512):
        u2 = rng.signed(1, 64)
        u4 = rng.signed(1, 64)
        rows.append((k_end, u1, u2, u3, u4))
        rows.append((k_end + 1, v1, -u2, v3, -u4))
    bg_keys = expand25(rng, list(range(lo, hi)), 512)
    placed_edge = False
    for k in bg_keys:
        c2 = rng.signed(1, 32)
        c3 = rng.signed(1, 16)
        c4 = rng.signed(1, 32)
        if not placed_edge and k == k_other:
            placed_edge = True
            rows.append((k, 1, c2, c3, c4))
            rows.append((k + 1, -1, -c2, -c3, -c4))
        else:
            rows.append((k, 0, c2, c3, c4))
            rows.append((k + 1, 0, -c2, -c3, -c4))
    need(placed_edge, 'broad_asym edge')
    rng.shuffle(rows)
    return rows


def gen_distant_low_mass(rng, j):
    k_bulk = -128 if j % 2 == 0 else 127
    u1, v1 = (65, -63) if j < 4 else (-63, 65)
    u3, v3 = (-63, 65) if j < 4 else (65, -63)
    rows = []
    for _ in range(256):
        u2 = rng.signed(1, 64)
        u4 = rng.signed(1, 60)
        v4 = -u4 + (1 if j % 2 == 0 else -1)
        rows.append((k_bulk, u1, u2, u3, u4))
        rows.append((k_bulk + 1, v1, -u2, v3, v4))
    if j == 0:
        far = (128, 0, 0, 0, 0)
    elif j == 1:
        far = (-128, 0, 0, 0, 0)
    elif j == 2:
        far = (0, 1, 0, 0, 0)
    elif j == 3:
        far = (0, -1, 0, 0, 0)
    elif j == 4:
        far = (1, 1, 0, 0, 0)
    elif j == 5:
        far = (-1, -1, 0, 0, 0)
    elif j == 6:
        far = (128, 1, 0, 0, 0)
    else:
        far = (-128, -1, 0, 0, 0)
    rows.append(far)
    rows.extend([(k_bulk, 0, 0, 0, 0)] * (2048 - len(rows)))
    rng.shuffle(rows)
    return rows


def gen_unequal_edge(rng, j):
    k0 = (-128, 120, -112, 104, -96, 88, -80, 72)[j]
    u1, v1 = (65, -63) if j < 4 else (-63, 65)
    u4, v4 = (98, -95) if j % 2 == 0 else (-95, 98)
    rows = []
    for k in expand25(rng, list(range(k0, k0 + 7)), 128):
        x2 = rng.signed(1, 40)
        x3 = rng.signed(1, 40)
        if j % 2 == 0:
            rows.append((k, 0, 3 * x2, 3 * x3, 0))
            rows.extend([(k + 1, 0, -x2, -x3, 0)] * 3)
        else:
            rows.extend([(k, 0, x2, x3, 0)] * 3)
            rows.append((k + 1, 0, -3 * x2, -3 * x3, 0))
    for _ in range(256):
        rows.append((k0, u1, 0, 0, u4))
        rows.append((k0 + 1, v1, 0, 0, v4))
    rem = 2048 - len(rows)
    if j % 2 == 0:
        rows.extend([(k0, 0, 0, 0, 0)] * rem)
    else:
        rows.extend((k, 0, 0, 0, 0) for k in expand25(rng, list(range(-128, 129)), rem))
    rng.shuffle(rows)
    return rows


def gen_unequal_center(rng, j):
    k0 = (-64, -56, -32, -8, 0, 16, 48, 62)[j]
    u1, v1 = (65, -63) if j < 4 else (-63, 65)
    u2, v2 = (-63, 65) if j < 4 else (65, -63)
    u3, v3 = (127, -123) if j < 4 else (-123, 127)
    rows = []
    for _ in range(256):
        u4 = rng.signed(1, 64)
        rows.append((k0, u1, u2, u3, u4))
        rows.append((k0 + 1, v1, v2, v3, -u4))
    rem = 2048 - len(rows)
    if j % 2 == 0:
        rows.extend([(k0, 0, 0, 0, 0)] * rem)
    else:
        rows.extend((k, 0, 0, 0, 0) for k in expand25(rng, list(range(-32, 33)), rem))
    rng.shuffle(rows)
    return rows


def gen_rep_diff(rng, j):
    p = (2, 3, 5, 7, 9, 11, 12, 13)[j]
    rows = []
    if j < 4:
        w = 20 + 6 * j
        starts = list(range(-128, -128 + w)) if j % 2 == 0 else list(range(128 - p - w + 1, 129 - p))
        bound = (40, 25, 10, 4)[j]
        for s in starts:
            vec = (1 + rng.pick(bound), *(rng.signed(1, bound) for _ in range(3)))
            rows.extend(emit_binomial(s, p, vec))
        rem = 2048 - len(rows)
        need(rem >= 257, f'rep_diff low room j={j}')
        if j % 2 == 0:
            rows.extend([(starts[0], 0, 0, 0, 0)] * rem)
        else:
            rows.extend((k, 0, 0, 0, 0) for k in expand25(rng, list(range(-128, 129)), rem))
    else:
        a = -128 if j % 2 == 0 else 128 - p
        vec = (25, *(rng.signed(1, 25) for _ in range(3)))
        rows.extend(emit_binomial(a, p, vec))
        rem = 2048 - len(rows)
        need(rem >= 257, f'rep_diff high room j={j}')
        rows.extend((k, 0, 0, 0, 0) for k in expand25(rng, list(range(-128, 129)), rem))
    rng.shuffle(rows)
    return rows


def gen_perm_split(rng, base_rows, j):
    # Cyclic cross-page interleaving + independent Fisher-Yates shuffle.
    shift = (1, 3, 5, 7, 9, 11, 13, 15)[j]
    out = []
    for p in range(16):
        src_p = (p * shift + 1) % 16
        out.extend(base_rows[128 * src_p:128 * (src_p + 1)])
    rng.shuffle(out)
    need(len(out) == 2048 and sorted(out) == sorted(base_rows), 'perm multiset')
    return out


def gen_impossible_subnormal(rng, j):
    p = 15 if j < 4 else 16
    a = (0, -128, 128 - p, 64)[j % 4]
    rows = emit_binomial(a, p, (1, 0, 0, 0))
    rem = 2048 - len(rows)
    need(rem >= 257, 'impossible padding room')
    if j < 4:
        rows.extend([(0, 0, 0, 0, 0)] * rem)
    else:
        rows.extend((k, 0, 0, 0, 0) for k in expand25(rng, list(range(-128, 129)), rem))
    rng.shuffle(rows)
    return rows


V25_FAMILIES = (
    'broad_sym', 'broad_asym', 'distant_low_mass', 'unequal_edge',
    'unequal_center', 'rep_diff', 'perm_split', 'impossible_subnormal',
)


def v25_streams(seed):
    need(isinstance(seed, str), 'seed text')
    for j in range(8):
        def d(tag):
            return Draw25(seed, j, tag)
        b_sym = gen_broad_sym(d('broad_sym'), j)
        b_asym = gen_broad_asym(d('broad_asym'), j)
        dist = gen_distant_low_mass(d('distant'), j)
        ue = gen_unequal_edge(d('unequal_edge'), j)
        uc = gen_unequal_center(d('unequal_center'), j)
        rd = gen_rep_diff(d('rep_diff'), j)
        perm_src = ue if j % 2 == 0 else dist
        ps = gen_perm_split(d('perm_split'), perm_src, j)
        imp = gen_impossible_subnormal(d('impossible'), j)
        qs = tuple((1 if j < 4 else -1) * x for x in (1, -2, 7, -16))
        m = 6 + (j % 2)
        panel = (b_sym, b_asym, dist, ue, uc, rd, ps, imp)
        for fam, rows in zip(V25_FAMILIES, panel, strict=True):
            need(len(rows) == 2048, f'{fam}_{j:02} row count')
            for r in rows:
                need(len(r) == 5 and all(type(x) is int and -128 <= x <= 128 for x in r), 'row bounds')
            yield f'{fam}_{j:02}', fam, m, rows, qs


def check_subnormal_impossibility(rows, q):
    """Independent high-precision proof of BF16 impossibility for single-coord binomial rows."""
    ref = referee.reference(rows, q)
    if ref.zero:
        return 'ZERO'
    # Check whether 0 < |y_1| < (10/11) * 2^-133 and y_2 = y_3 = y_4 = 0.
    for bits in (256, 512, 1024, 2048):
        _, interval = ref._data(bits)
        dlo, dhi = interval[0]
        n1_lo, n1_hi = interval[1]
        others_zero = all(lo == 0 and hi == 0 for lo, hi in interval[2:])
        if not others_zero:
            return 'MULTI_COORD'
        # |y_1| = |N_1| / (128 * D). Impossible iff 0 < |N_1| and 11 * 2^133 * |N_1| < 10 * 128 * D.
        min_abs_n1 = n1_lo if n1_lo > 0 else (-n1_hi if n1_hi < 0 else 0)
        max_abs_n1 = max(abs(n1_lo), abs(n1_hi))
        if min_abs_n1 > 0 and (11 * (max_abs_n1 << 133)) < (10 * 128 * dlo):
            # Confirm both 0 and smallest subnormal 0x0001 / 0x8001 fail referee.check
            v0, _ = ref.check((0, 0, 0, 0))
            vp, _ = ref.check((0x0001, 0, 0, 0))
            vn, _ = ref.check((0x8001, 0, 0, 0))
            need(v0 == 'NO' and vp == 'NO' and vn == 'NO', 'impossible check mismatch')
            return 'PROVABLY_IMPOSSIBLE'
        # Check if clearly above smallest subnormal threshold
        if (11 * (min_abs_n1 << 133)) >= (10 * 128 * dhi):
            return 'FEASIBLE_MAGNITUDE'
    return 'UNRESOLVED_AT_2048'


# -------------------- Controls --------------------

def run_controls(rom):
    taylor_ok = verify_taylor_theorem()
    counts = dict(
        taylor_pairs_checked=taylor_ok['pairs_checked'],
        corruptions_rejected=0,
        budget_halts_verified=0,
        negative_impossible_holds=0,
        canonical_zero_rejects=0,
        padding_rejects=0,
    )
    control_inputs = [
        c24.study.witness(),
        [(k % 257 - 128, 128, -128, -1, 1) for k in range(2048)],
        [(0, 0, 0, 0, 0)] * 2048,
        [(-128, 65, 0, 0, 0), (-127, -63, 0, 0, 0)] + [(0, 0, 0, 0, 0)] * 2046,
    ]
    for rows in control_inputs:
        t, _ = build(wire(rows), 7)
        for pol in ('never-shift', 'always-shift', 'selective-shift'):
            buf, _ = seal_v25(t, pol)
            verify_v25_root(buf, rows, pol)
            # Corrupt e, a, coeff, anchor, b, and trailing 12-byte padding
            for off in (0, 1, 5, 97, 99, 100, 197, 199, 500, 511):
                bad = bytearray(buf)
                bad[off] ^= 1
                try:
                    verify_v25_root(bytes(bad), rows, pol)
                except ValueError:
                    counts['corruptions_rejected'] += 1
                    if off >= 500:
                        counts['padding_rejects'] += 1
                else:
                    raise AssertionError(f'missed corruption at off={off} pol={pol}')
        # Canonical zero-column trailing byte corruption check on all-zero stream
        if rows[0] == (0, 0, 0, 0, 0) and rows[-1] == (0, 0, 0, 0, 0):
            buf, _ = seal_v25(t, 'selective-shift')
            for off in (197, 198, 199):  # col 1 is zero (e==255), bytes 97..99 are anchor/b
                bad = bytearray(buf)
                bad[off] ^= 1
                try:
                    list(unpack_v25(bytes(bad[:512])))
                except (ValueError, ArithmeticError):
                    counts['canonical_zero_rejects'] += 1
                else:
                    raise AssertionError(f'unpack_v25 allowed nonzero trailing bytes on zero col at {off}')
        # Strict credits - 1 budget halt across all 4 methods
        for q in (1, 16, -1, -16):
            ref = referee.reference(rows, q)
            for meth in METHODS:
                if meth == 'A13':
                    tr = abel.seal(t, 13)
                    z = abel.read(tr, rom, q, True)
                    c24.check(z, ref)
                    z_low = abel.read(tr, rom, q, True, z['credits'] - 1)
                else:
                    tr, _ = seal_v25(t, meth)
                    z = read_v25(tr, rom, q, True)
                    c24.check(z, ref)
                    z_low = read_v25(tr, rom, q, True, z['credits'] - 1)
                need(z_low['reason'] == 'budget' and z_low['status'] == 'HOLD', 'budget halt')
                counts['budget_halts_verified'] += 1
                if rows[0][1] == -1 and q == 1:
                    need(z['reason'] == 'hold' and z['status'] == 'HOLD', 'order15 impossible hold')
                    counts['negative_impossible_holds'] += 1
    need(counts['negative_impossible_holds'] == 4, 'order15 impossible holds')
    need(counts['canonical_zero_rejects'] == 3, 'zero col rejects')
    return counts


# -------------------- Unified Evaluation Harness --------------------

def summarize_records(records, ref_method='A13'):
    """Aggregate all required metrics honestly across a list of per-(stream,q,method) records."""
    by_m = defaultdict(list)
    by_key = defaultdict(dict)
    for r in records:
        by_m[r['method']].append(r)
        by_key[(r['panel'], r['name'], r['q'])][r['method']] = r

    out = {}
    for meth in METHODS:
        rs = by_m[meth]
        n = len(rs)
        stages = Counter(r['stage'] for r in rs)
        yes_n = sum(r['yes'] for r in rs)
        fb = [r for r in rs if r['stage'] in ('detail', 'hold')]
        det = [r for r in rs if r['stage'] == 'detail']
        holds = [r for r in rs if r['stage'] == 'hold']
        # Compare against A13 and against always-shift
        lost_vs_a13 = 0
        gained_vs_a13 = 0
        word_chg_vs_a13 = 0
        lost_vs_always = 0
        gained_vs_always = 0
        word_chg_vs_always = 0
        for r in rs:
            k = (r['panel'], r['name'], r['q'])
            ra = by_key[k]['A13']
            rl = by_key[k]['always-shift']
            if ra['yes'] and not r['yes']:
                lost_vs_a13 += 1
            if r['yes'] and not ra['yes']:
                gained_vs_a13 += 1
            if ra['yes'] and r['yes'] and ra['words'] != r['words']:
                word_chg_vs_a13 += 1
            if rl['yes'] and not r['yes']:
                lost_vs_always += 1
            if r['yes'] and not rl['yes']:
                gained_vs_always += 1
            if rl['yes'] and r['yes'] and rl['words'] != r['words']:
                word_chg_vs_always += 1

        uppers = [r['upper'] for r in rs if r['yes'] and r['upper'] is not None]
        creds = [r['credits'] for r in rs]
        divs = [r['div'] for r in rs]
        qns = [r['query_ns'] for r in rs]
        out[meth] = dict(
            requests=n,
            certified_yes=yes_n,
            root_certified=stages['root'],
            detail_certified=stages['detail'],
            holds=stages['hold'],
            budget_halts=stages['budget'],
            lost_accurate_vs_A13=lost_vs_a13,
            gained_accurate_vs_A13=gained_vs_a13,
            word_changes_vs_A13=word_chg_vs_a13,
            lost_accurate_vs_always=lost_vs_always,
            gained_accurate_vs_always=gained_vs_always,
            word_changes_vs_always=word_chg_vs_always,
            raw_page_reads_total=sum(r['opens'] for r in rs),
            raw_page_reads_max=max((r['opens'] for r in rs), default=0),
            summary_visits_total=sum(r['visits'] for r in rs),
            summary_visits_max=max((r['visits'] for r in rs), default=0),
            fallback_invocations=len(fb),
            fallback_detail_successes=len(det),
            fallback_holds=len(holds),
            fallback_total_credits=sum(r['credits'] for r in fb),
            fallback_extra_credits=sum(r['fallback_extra_credits'] for r in fb),
            fallback_total_divs=sum(r['div'] for r in fb),
            fallback_extra_divs=sum(r['fallback_extra_divs'] for r in fb),
            credits_total=sum(creds),
            credits_median=int(statistics.median(creds)) if creds else 0,
            credits_max=max(creds, default=0),
            divs_total=sum(divs),
            divs_max=max(divs, default=0),
            rom_reads_total=sum(r['rom'] for r in rs),
            wide_ops_total=sum(r['wide'] for r in rs),
            max_upper_rel_err=max(uppers, default=0.0),
            query_ns_median=int(statistics.median(qns)) if qns else 0,
            query_ns_total=sum(qns),
        )
    return out


def evaluate_suite(suite_name, stream_items, rom, verify_seals=True):
    """Evaluate all 4 frozen methods on a list of (panel, name, family, m, rows, qs)."""
    clock = time.perf_counter_ns
    records = []
    seal_stats = {m: dict(ns_list=[], shifted_cols=0, total_nonzero_cols=0, b_lt7_cols=0,
                          b7_cols=0, zero_cols=0) for m in METHODS}
    tree_hashes = {}

    for i, (panel, name, family, m, rows, qs) in enumerate(stream_items):
        raw = wire(rows)
        t0 = clock()
        base_tree, nkeys = build(raw, m)
        build_ns = clock() - t0

        trees = {}
        for meth in METHODS:
            ts = clock()
            if meth == 'A13':
                tr = abel.seal(base_tree, 13)
                seal_ns = build_ns + (clock() - ts)
                if verify_seals:
                    c24.checkroot.check(tr, rows, 13)
                # Count nonzero cols for A13
                for ci in range(5):
                    e_val = tr[97 * ci]
                    if e_val == 255:
                        seal_stats[meth]['zero_cols'] += 1
                    else:
                        seal_stats[meth]['total_nonzero_cols'] += 1
                        seal_stats[meth]['b7_cols'] += 1
            else:
                tr, metas = seal_v25(base_tree, meth, 13)
                seal_ns = build_ns + (clock() - ts)
                if verify_seals:
                    verify_v25_root(tr, rows, meth, 13)
                for mt in metas:
                    if mt['e'] == 255:
                        seal_stats[meth]['zero_cols'] += 1
                    else:
                        seal_stats[meth]['total_nonzero_cols'] += 1
                        if mt['shifted']:
                            seal_stats[meth]['shifted_cols'] += 1
                        if mt['b'] == 7:
                            seal_stats[meth]['b7_cols'] += 1
                        else:
                            seal_stats[meth]['b_lt7_cols'] += 1
            need(len(tr) == 15872, 'tree bytes')
            trees[meth] = tr
            seal_stats[meth]['ns_list'].append(seal_ns)
            tree_hashes[(panel, name, meth)] = (digest(raw), digest(tr), digest(tr[:512]))

        for j, q in enumerate(qs):
            ref = referee.reference(rows, q)
            shift = (4 * i + j) % len(METHODS)
            order = METHODS[shift:] + METHODS[:shift]
            for meth in order:
                tq = clock()
                if meth == 'A13':
                    z = abel.read(trees[meth], rom, q, True)
                else:
                    z = read_v25(trees[meth], rom, q, True)
                q_ns = clock() - tq
                c24.check(z, ref)
                need(z['reason'] != 'budget' and not z['opens'], 'cap/raw violation')

                # Compute fallback extra credits & divs cleanly from trace
                if len(z['trace']) >= 2:
                    root_cost = z['trace'][0]['cost']
                    fb_extra_cred = z['credits'] - root_cost
                    if 'div_at_end' in z['trace'][0]:
                        fb_extra_div = z['units']['FloorDiv'] - z['trace'][0]['div_at_end']
                    else:
                        # For A13, fine.py does 0 FloorDivs; only the 2nd gate adds FloorDivs (at most 4).
                        # Measure exact root divs by subtracting detail gate divs if needed or computing directly.
                        z_root_only = abel.read(trees[meth], rom, q, False)
                        fb_extra_div = z['units']['FloorDiv'] - z_root_only['units']['FloorDiv']
                else:
                    fb_extra_cred = 0
                    fb_extra_div = 0

                records.append(dict(
                    suite=suite_name,
                    panel=panel,
                    name=name,
                    family=family,
                    m=m,
                    q=q,
                    method=meth,
                    raw=digest(raw),
                    tree=tree_hashes[(panel, name, meth)][1],
                    root=tree_hashes[(panel, name, meth)][2],
                    yes=int(bool(z['words'])),
                    zero=int(ref.zero),
                    stage=z['reason'],
                    words=' '.join('%04x' % w for w in z['words']),
                    upper=z['trace'][-1]['upper'] if z['words'] else None,
                    visits=len(z['visits']),
                    opens=len(z['opens']),
                    attempts=z['attempts'],
                    credits=z['credits'],
                    fallback_extra_credits=fb_extra_cred,
                    div=z['units']['FloorDiv'],
                    fallback_extra_divs=fb_extra_div,
                    rom=z['units']['rom'],
                    wide=z['units']['wide'],
                    query_ns=q_ns,
                ))

    seal_summary = {}
    for meth in METHODS:
        st = seal_stats[meth]
        seal_summary[meth] = dict(
            streams=len(st['ns_list']),
            root_payload_bytes=485 if meth == 'A13' else 500,
            root_padding_bytes=27 if meth == 'A13' else 12,
            logical_bytes_reserved=171665,
            seal_ns_median=int(statistics.median(st['ns_list'])),
            seal_ns_total=sum(st['ns_list']),
            shifted_cols=st['shifted_cols'],
            total_nonzero_cols=st['total_nonzero_cols'],
            b_lt7_cols=st['b_lt7_cols'],
            b7_cols=st['b7_cols'],
            zero_cols=st['zero_cols'],
        )
    return records, seal_summary, tree_hashes


def collect_diffs(records):
    """Collect every query where methods differ in stage, delivery, or words, plus always-vs-selective audit."""
    by_key = defaultdict(dict)
    for r in records:
        by_key[(r['panel'], r['name'], r['family'], r['q'])][r['method']] = r

    stage_diffs = []
    word_diffs = []
    always_vs_sel_diffs = []
    for key in sorted(by_key):
        d = by_key[key]
        stages = {d[m]['stage'] for m in METHODS}
        words = {d[m]['words'] for m in METHODS}
        if len(stages) > 1:
            stage_diffs.append(dict(
                panel=key[0], name=key[1], family=key[2], q=key[3],
                stages={m: d[m]['stage'] for m in METHODS},
                credits={m: d[m]['credits'] for m in METHODS},
                divs={m: d[m]['div'] for m in METHODS},
                words={m: d[m]['words'] for m in METHODS},
            ))
        if len(words) > 1:
            word_diffs.append(dict(
                panel=key[0], name=key[1], family=key[2], q=key[3],
                stages={m: d[m]['stage'] for m in METHODS},
                words={m: d[m]['words'] for m in METHODS},
                uppers={m: d[m]['upper'] for m in METHODS},
            ))
        da, ds = d['always-shift'], d['selective-shift']
        if da['stage'] != ds['stage'] or da['words'] != ds['words'] or da['div'] != ds['div']:
            always_vs_sel_diffs.append(dict(
                panel=key[0], name=key[1], family=key[2], q=key[3],
                always_stage=da['stage'], sel_stage=ds['stage'],
                always_words=da['words'], sel_words=ds['words'],
                always_div=da['div'], sel_div=ds['div'],
                always_credits=da['credits'], sel_credits=ds['credits'],
                credit_delta_sel_minus_always=ds['credits'] - da['credits'],
                always_upper=da['upper'], sel_upper=ds['upper'],
            ))
    return dict(
        stage_diff_count=len(stage_diffs),
        word_diff_count=len(word_diffs),
        always_vs_sel_diff_count=len(always_vs_sel_diffs),
        stage_diffs=stage_diffs,
        word_diffs=word_diffs,
        always_vs_sel_diffs=always_vs_sel_diffs,
    )


def main():
    t_start = time.perf_counter_ns()
    need(PREREG_PATH.exists(), 'PREREGISTRATION_V25.md must exist before drawing unseen seed')
    prereg_sha = digest(PREREG_PATH.read_bytes())
    poly_sha = digest(POLY_V25_PATH.read_bytes())

    rom = meter.table()
    controls = run_controls(rom)
    print('[controls] PASS:', json.dumps(controls, sort_keys=True), flush=True)

    # 1. Historical Astra v2.4 six panels (416 streams, 1,664 requests)
    seed24 = json.loads((INTAKE / 'draw24.json').read_bytes())['seed']
    v24_items = c24.inputs(seed24)
    need(len(v24_items) == 416, 'v2.4 panel stream count')
    rec_v24, seal_v24, hashes_v24 = evaluate_suite('v24_historical_6panels', v24_items, rom, verify_seals=True)
    sum_v24 = summarize_records(rec_v24)

    # Exact parity audit against frozen v2.4 measured/ledger.csv and local.csv
    with (INTAKE / 'measured/ledger.csv').open() as f:
        a13_ref = {(r['panel'], r['name'], int(r['q'])): r for r in csv.DictReader(f) if r['method'] == 'A13'}
    with (INTAKE / 'local.csv').open() as f:
        loc_ref = {(r['panel'], r['name'], int(r['q'])): r for r in csv.DictReader(f)}

    v24_a13_exact = 0
    v24_always_root_parity = 0
    v24_always_word_parity = 0
    for r in rec_v24:
        k = (r['panel'], r['name'], r['q'])
        if r['method'] == 'A13':
            ref_row = a13_ref[k]
            need(r['raw'] == ref_row['raw'] and r['tree'] == ref_row['tree'], 'A13 hash parity')
            need(r['words'] == ref_row['words'] and r['stage'] == ref_row['stage'], 'A13 decision parity')
            need(r['credits'] == int(ref_row['credits']) and r['div'] == int(ref_row['div']), 'A13 cost parity')
            v24_a13_exact += 1
        elif r['method'] == 'always-shift':
            lrow = loc_ref[k]
            need(r['tree'] == lrow['tree'], 'always-shift v2.4 local tree byte parity')
            need(r['words'] == lrow['words'] and r['stage'] == lrow['stage'], 'always-shift v2.4 local decision parity')
            v24_always_root_parity += 1
            v24_always_word_parity += 1
    need(v24_a13_exact == 1664 and v24_always_root_parity == 1664, 'v2.4 parity complete')
    v24_local_unshared_ref = dict(
        requests=len(loc_ref),
        root_certified=sum(1 for r in loc_ref.values() if r['stage'] == 'root'),
        divs_total=sum(int(r['div']) for r in loc_ref.values()),
        divs_max=max(int(r['div']) for r in loc_ref.values()),
        credits_total=sum(int(r['credits']) for r in loc_ref.values()),
        credits_max=max(int(r['credits']) for r in loc_ref.values()),
    )
    print('[v24_historical] 1,664 reqs verified; parity 1664/1664 A13 & local.py roots', flush=True)

    # 2. Historical Astra v2.4 translation stress sweep (512 streams/requests)
    trans_items = []
    for q in (-16, 16):
        u, v = (65, -63) if q > 0 else (-63, 65)
        for k in range(-128, 128):
            rows = [(k, u, 0, 0, 0), (k + 1, v, 0, 0, 0)] + [(0, 0, 0, 0, 0)] * 2046
            trans_items.append(('v24_translation', f'k{k:+04d}_q{q:+03d}', 'translation_pair', 7, rows, (q,)))
    rec_trans, seal_trans, _ = evaluate_suite('v24_translation_512', trans_items, rom, verify_seals=True)
    sum_trans = summarize_records(rec_trans)

    # Parity check against translation.csv
    with (INTAKE / 'translation.csv').open() as f:
        tr_ref = {(int(r['k']), int(r['q'])): r for r in csv.DictReader(f)}
    for r in rec_trans:
        k_val = int(r['name'].split('_')[0][1:])
        ref_row = tr_ref[(k_val, r['q'])]
        if r['method'] == 'A13':
            need(r['words'] == ref_row['A_words'] and r['stage'] == ref_row['A_stage'], 'trans A13 parity')
            need(r['credits'] == int(ref_row['A_credits']) and r['div'] == int(ref_row['A_div']), 'trans A13 cost')
        elif r['method'] == 'always-shift':
            need(r['words'] == ref_row['local_words'] and r['stage'] == ref_row['local_stage'], 'trans local parity')
    trans_local_unshared_ref = dict(
        requests=len(tr_ref),
        root_certified=sum(1 for r in tr_ref.values() if r['local_stage'] == 'root'),
        divs_total=sum(int(r['local_div']) for r in tr_ref.values()),
        divs_max=max(int(r['local_div']) for r in tr_ref.values()),
        credits_total=sum(int(r['local_credits']) for r in tr_ref.values()),
        credits_max=max(int(r['local_credits']) for r in tr_ref.values()),
    )
    print('[v24_translation] 512 reqs verified; parity 512/512', flush=True)

    # 3. Fresh unseen multi-regime challenge (drawn ONCE with seed = "202612287211")
    unseen_raw_streams = list(v25_streams(UNSEEN_SEED))
    need(len(unseen_raw_streams) == 64, '64 unseen streams')
    unseen_items = [('v25_unseen', name, fam, m, rows, qs) for name, fam, m, rows, qs in unseen_raw_streams]
    rec_unseen, seal_unseen, hashes_unseen = evaluate_suite('v25_unseen_256', unseen_items, rom, verify_seals=True)
    sum_unseen = summarize_records(rec_unseen)

    # Per-family breakdown on unseen challenge
    by_fam_unseen = {}
    for fam in V25_FAMILIES:
        fam_recs = [r for r in rec_unseen if r['family'] == fam]
        by_fam_unseen[fam] = summarize_records(fam_recs)

    # Strict row-permutation invariance check across all 8 perm_split pairs
    perm_checks = []
    by_name_q_m = {(r['name'], r['q'], r['method']): r for r in rec_unseen}
    for j in range(8):
        src_name = f'unequal_edge_{j:02}' if j % 2 == 0 else f'distant_low_mass_{j:02}'
        dst_name = f'perm_split_{j:02}'
        qs = tuple((1 if j < 4 else -1) * x for x in (1, -2, 7, -16))
        for meth in METHODS:
            h_src = hashes_unseen[('v25_unseen', src_name, meth)]
            h_dst = hashes_unseen[('v25_unseen', dst_name, meth)]
            need(h_src[0] != h_dst[0], 'perm must differ in physical order')
            need(h_src[2] == h_dst[2], f'root byte invariance failed for {dst_name} {meth}')
            for q in qs:
                rs = by_name_q_m[(src_name, q, meth)]
                rd = by_name_q_m[(dst_name, q, meth)]
                for field in ('words', 'stage', 'credits', 'div', 'visits', 'opens', 'rom', 'wide'):
                    need(rs[field] == rd[field], f'perm mismatch {dst_name} q={q} {meth} {field}')
        perm_checks.append(dict(block=j, source=src_name, permuted=dst_name, status='EXACT_INVARIANT'))

    # Independent impossibility/feasibility audit on all 32 impossible_subnormal requests
    imp_audit = []
    imp_counts = Counter()
    for name, fam, m, rows, qs in unseen_raw_streams:
        if fam != 'impossible_subnormal':
            continue
        for q in qs:
            verdict = check_subnormal_impossibility(rows, q)
            imp_counts[verdict] += 1
            meth_stages = {meth: by_name_q_m[(name, q, meth)]['stage'] for meth in METHODS}
            if verdict == 'PROVABLY_IMPOSSIBLE':
                for meth, st in meth_stages.items():
                    need(st == 'hold', f'false approval on provably impossible {name} q={q} {meth}')
            imp_audit.append(dict(name=name, q=q, feasibility=verdict, stages=meth_stages))

    # Diffs & tradeoff logs
    diffs_v24 = collect_diffs(rec_v24)
    diffs_trans = collect_diffs(rec_trans)
    diffs_unseen = collect_diffs(rec_unseen)

    # Save unseen ledger CSV for full auditability
    ledger_path = HERE / 'v25_unseen_ledger.csv'
    fieldnames = list(rec_unseen[0].keys())
    with ledger_path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator='\n')
        w.writeheader()
        w.writerows(rec_unseen)

    elapsed_s = (time.perf_counter_ns() - t_start) / 1e9
    receipt = dict(
        experiment='Astra v2.5 Pre-Registered 500-Byte Selective Translation Comparison',
        date='2026-12-28',
        guardrails=dict(
            real_v72='HOLD',
            quarantined_407='ZERO_PATHS',
            issue_426='PAUSED',
            gpu_used=False,
            single_core_cpu_only=True,
            rerolls=0,
        ),
        preregistration=dict(
            file=str(PREREG_PATH.name),
            sha256=prereg_sha,
            poly_v25_sha256=poly_sha,
            unseen_seed=UNSEEN_SEED,
            format_bytes=500,
            padding_headroom_bytes=12,
            logical_bytes_budget=171665,
            credit_cap=24576,
            structural_limits=dict(max_visits=15, max_raw_opens=2, max_gate_attempts=10, max_int_bits=1023),
            gate='exact inclusive 1/10 L2 on delivered BF16 words (100*||y-z||^2 <= ||y||^2)',
        ),
        host=dict(
            python=platform.python_version(),
            elapsed_seconds=round(elapsed_s, 3),
        ),
        controls=controls,
        v24_historical_6panels=dict(
            streams=416,
            requests=1664,
            parity=dict(a13_exact_matches=v24_a13_exact, always_shift_local_root_matches=v24_always_root_parity),
            v24_local_unshared_reference=v24_local_unshared_ref,
            summary=sum_v24,
            sealing=seal_v24,
            diffs=dict(
                stage_diff_count=diffs_v24['stage_diff_count'],
                word_diff_count=diffs_v24['word_diff_count'],
                always_vs_sel_diff_count=diffs_v24['always_vs_sel_diff_count'],
                word_diffs=diffs_v24['word_diffs'],
                always_vs_sel_diffs=diffs_v24['always_vs_sel_diffs'],
            ),
        ),
        v24_translation_512=dict(
            streams=512,
            requests=512,
            v24_local_unshared_reference=trans_local_unshared_ref,
            summary=sum_trans,
            sealing=seal_trans,
            diffs=dict(
                stage_diff_count=diffs_trans['stage_diff_count'],
                word_diff_count=diffs_trans['word_diff_count'],
                always_vs_sel_diff_count=diffs_trans['always_vs_sel_diff_count'],
                always_vs_sel_diffs=diffs_trans['always_vs_sel_diffs'][:40],
            ),
        ),
        v25_unseen_challenge=dict(
            seed=UNSEEN_SEED,
            streams=64,
            requests=256,
            unseen_ledger_csv=str(ledger_path.name),
            unseen_ledger_sha256=digest(ledger_path.read_bytes()),
            summary=sum_unseen,
            by_family=by_fam_unseen,
            sealing=seal_unseen,
            permutation_invariance=dict(pairs_checked=len(perm_checks), all_exact_invariant=True, pairs=perm_checks),
            impossible_subnormal_audit=dict(counts=dict(imp_counts), details=imp_audit),
            diffs=diffs_unseen,
        ),
    )

    receipt_path = HERE / 'v25_results_receipt.json'
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
    print(f'[DONE] elapsed={elapsed_s:.2f}s receipt={receipt_path} sha256={digest(receipt_path.read_bytes())}', flush=True)


if __name__ == '__main__':
    main()
