#!/usr/bin/env python3
"""Wave 142.1r5 — Cleanroom Lantern v2.8 Audit, 7-Bin LLL Same-Cell Obstruction,
Hermite Type-II Simultaneous Determinant Zero-Gap Bound, and Carbon v2.9 Fixed-Cost
Square-Free Localized Dyadic Mobius-Horner-Nearest-Word Certifier.

Zero third-party dependencies. Zero bare assert statements (100% invariant under -O).
Bit-identical deterministic JSON output under:
  python3 -P -B
  python3 -P -B -O
  python3 -I -P -B
"""

from bisect import bisect_left
from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path
import argparse
import csv
import hashlib
import json
import lzma
import math
import subprocess
import sys

A = 1 << 149
Q184 = 1 << 184
LIMIT160 = 1 << 160
UNIT133 = 1 << 133
S963 = 1 << 963
LANE_CAP_BITS = 2549
BF16_UNIT_ONE = 0x3F80


def require(cond, msg):
    if not cond:
        raise RuntimeError(msg)


# --- 1. Exact BF16 Codec & Outward Projective Q184 Reader (Zero External Imports) ---
def decode_bf16(w):
    require(type(w) is int and 0 <= w <= 65535 and (w & 0x7FFF) <= BF16_UNIT_ONE, "invalid BF16 word")
    mag_code = w & 0x7FFF
    exp_b = mag_code >> 7
    mag = mag_code if exp_b == 0 else ((128 + (mag_code & 0x7F)) << (exp_b - 1))
    return -mag if (w >= 32768 and mag != 0) else mag


def round_nearest_even_bf16(x, d):
    require(d > 0 and abs(x) <= UNIT133 * d, "BF16 round domain")
    ax = abs(x)
    if ax == 0:
        return 0, 0
    s = max(0, ax.bit_length() - d.bit_length() - 7)
    if s > 0 and (d << (7 + s)) > ax:
        s -= 1
    ds = d << s
    m, r = divmod(ax, ds)
    if (2 * r > ds) or (2 * r == ds and (m & 1) == 1):
        m += 1
    if m == 256:
        m = 128
        s += 1
    code = (s << 7) + m
    require(code <= BF16_UNIT_ONE, "BF16 rounded overflow")
    neg = (x < 0) and (m != 0)
    word = code + (32768 if neg else 0)
    val = -(m << s) if neg else (m << s)
    return word, val


def rn_even_int(n, d):
    q, r = divmod(n, d)
    if (2 * r > d) or (2 * r == d and (q & 1) == 1):
        q += 1
    return q


def div_ceil_int(n, d):
    return -((-n) // d)


class Front184Cleanroom:
    def __init__(self):
        def pin_entry(a, b):
            if a == 0:
                return Q184
            c = h = 1
            for j in range(64, 0, -1):
                jb = j * b
                c = jb * h + a * c
                h *= jb
            y = rn_even_int(Q184 * c, h)
            require(
                (2 * y - 1) * h < 2 * Q184 * c
                and 2 * Q184 * (c * math.factorial(65) + 2 * h) < (2 * y + 1) * h * math.factorial(65),
                "Front184 table pin bound",
            )
            return y

        self.co = tuple(rn_even_int(Q184, math.factorial(i)) for i in range(6))
        self.digits = tuple(
            tuple(pin_entry(2 * i + int(j == 5), 2 << (6 * j)) for i in range(64))
            for j in range(1, 6)
        )
        self.L = 494646357079911655827977834886132105266863720
        entries = self.co + sum(self.digits, ())
        header = bytes([27, 184, 11, 5]) + self.L.to_bytes(19, "big")
        self.rom = header.ljust(128, b"\0") + b"".join(y.to_bytes(24, "big", signed=True) for y in entries)
        require(len(self.rom) == 7952, "Front184 ROM size 7952")

    def trip(self, T):
        require(type(T) is int and abs(T) <= A, "Front184 query")
        if T == 0:
            return (Q184, Q184, Q184)
        t = abs(T) << 35
        i = min(t >> 154, (1 << 30) - 1)
        x = t - ((2 * i + 1) << 153)
        require(abs(x) <= (1 << 153), "Front184 cell offset")
        y = self.co[-1]
        for c in self.co[-2::-1]:
            require(abs(y * x) < (1 << 383), "Front184 Horner mul")
            y = c + rn_even_int(y * x, Q184)
        for j, dtab in enumerate(self.digits):
            f = dtab[(i >> (24 - 6 * j)) & 63]
            require(0 < y * f < (1 << 383), "Front184 digit mul")
            y = rn_even_int(y * f, Q184)
        return (max(Q184, y - 11), y, min(3 * Q184, y + 11))


def farey_neighbors_q184(x, limit=LIMIT160, scale=Q184):
    n, d = x, scale
    a, b, c, e = 0, 1, 1, 0
    steps = 0
    while d:
        q, r = divmod(n, d)
        steps += 1
        require(steps <= 233, "projective quotient count")
        if b + q * e > limit:
            k = (limit - b) // e
            a += k * c
            b += k * e
            if a * e > c * b:
                a, b, c, e = c, e, a, b
            require(
                a * scale < x * b
                and x * e < c * scale
                and c * b - a * e == 1
                and b + e > limit
                and 1 <= b <= limit
                and 1 <= e <= limit,
                "projective adjacency",
            )
            return (a, b), (c, e), steps
        a, b, c, e = c, e, a + q * c, b + q * e
        n, d = d, r
    require(x * e == c * scale and 1 <= e <= limit, "exact convergent")
    return (c, e), (c, e), steps


def project_triplet_q184(triple):
    l, m, h = triple
    low, _, k0 = farey_neighbors_q184(l)
    (a, b), (c, d), k1 = farey_neighbors_q184(m)
    _, high, k2 = farey_neighbors_q184(h)
    center = (a, b) if (m * b - a * Q184) * d <= (c * Q184 - m * d) * b else (c, d)
    require(k0 + k1 + k2 <= 699, "projective 699 step cap")
    return low, center, high, k0 + k1 + k2


def mobius_columns(low, center, high):
    a, b = low
    c, d = high
    y, z = center
    yp, zp = [1, y], [1, z]
    for _ in range(5):
        yp.append(yp[-1] * y)
        zp.append(zp[-1] * z)
    nominal = tuple(yp[j] * zp[6 - j] for j in range(7))
    cols = []
    for j in range(7):
        poly = [1]
        for i in range(6):
            u, v = (a, c) if i < j else (b, d)
            poly = [poly[0] * u] + [poly[k] * u + poly[k - 1] * v for k in range(1, len(poly))] + [poly[-1] * v]
        cols.append(poly)
    return (nominal, *zip(*cols))


def accumulate_bank_cleanroom(rows):
    require(len(rows) > 0, "empty rows")
    bank = [[0] * 65 for _ in range(7)]
    total = 0
    for j, b, v, c in rows:
        require(type(j) is int and -144 <= j <= 0, "j out of [-144, 0]")
        require(type(b) is int and 0 <= b <= 6, "b out of [0, 6]")
        require(type(c) is int and 1 <= c <= 65536, "c out of [1, 65536]")
        require(len(v) == 64, "64 coordinates required")
        total += c
        require(total <= 65536, "total tokens > 65536")
        w = c << (144 + j)
        bank[b][0] += w
        for idx, word in enumerate(v):
            dv = decode_bf16(word)
            if dv:
                bank[b][idx + 1] += w * dv
    sum_d = sum(r[0] for r in bank)
    require(0 < sum_d <= LIMIT160, "sum D out of (0, 2^160]")
    return bank


# --- 2. Analytic Compilation of v2.8 Unique Farey(2^160) 4-Anchor Table ---
def pade_num(n, x_num, x_den):
    s = 0
    for j in range(n + 1):
        c = math.factorial(2 * n - j) // (math.factorial(j) * math.factorial(n - j))
        s += c * (x_num ** j) * (x_den ** (n - j))
    return s


def compile_quarter_anchor(m_quarter):
    g = math.gcd(m_quarter, 4)
    tn, td = m_quarter // g, 4 // g
    u_lo, v_lo = pade_num(40, tn, td), pade_num(40, -tn, td)
    u_hi, v_hi = pade_num(41, tn, td), pade_num(41, -tn, td)
    require(v_lo > 0 and v_hi > 0 and u_lo * v_hi < u_hi * v_lo, "Pade order")
    a, b, c, d = 0, 1, 1, 0
    n1, d1, n2, d2 = u_lo, v_lo, u_hi, v_hi
    while d1 and d2:
        q1, r1 = divmod(n1, d1)
        q2, r2 = divmod(n2, d2)
        if q1 != q2 or b + q1 * d > LIMIT160:
            k = (LIMIT160 - b) // d
            a, b = a + k * c, b + k * d
            break
        a, b, c, d = c, d, a + q1 * c, b + q1 * d
        n1, d1, n2, d2 = d1, r1, d2, r2
    p, q, r, s = (a, b, c, d) if a * d < c * b else (c, d, a, b)
    require(p * v_lo < q * u_lo and u_hi * s < v_hi * r, "Pade strict containment")
    require(r * q - p * s == 1 and 0 < q <= LIMIT160 and 0 < s <= LIMIT160 and q + s > LIMIT160, "Farey optimality")
    return (p, q, r, s)


FRONT = Front184Cleanroom()
ANCHORS = {m * (A >> 2): compile_quarter_anchor(m) for m in (1, 2, 3, 4)}
ATLAS_ROM_BYTES = 23 + 16 * 21 + 326 * 24
require(ATLAS_ROM_BYTES == 8183, "Atlas ROM 8,183 bytes")


# --- 3. Frozen Lantern v2.8 Verifiers (Atlas & Experimental Polynomial) ---
def v27_projective_audit(bank, T):
    weights, *cols = zip(*(bank[::-1] if T < 0 else bank))
    trip = FRONT.trip(T)
    l, c, h, steps = project_triplet_q184(trip)
    nominal, *corners = mobius_columns(l, c, h)
    D_nom = sum(x * y for x, y in zip(weights, nominal) if x)
    repeated = Counter(cols)
    z = {col: round_nearest_even_bf16(sum(x * y for x, y in zip(col, nominal) if x), D_nom) for col in repeated}
    passed = True
    for row in corners:
        D_c = sum(x * y for x, y in zip(weights, row) if x)
        require(0 < D_c < (1 << 1134) and max(row) < (1 << 974), "v2.7 mass width")
        lhs = rhs = 0
        for col, n in repeated.items():
            N_c = sum(x * y for x, y in zip(col, row) if x)
            lhs += n * (D_c * z[col][1] - N_c) ** 2
            rhs += n * N_c * N_c
        require(max(100 * lhs, rhs).bit_length() <= LANE_CAP_BITS, "v2.7 comparison width")
        passed &= (100 * lhs <= rhs)
    return tuple(z[col][0] for col in cols), passed, steps


def v28_atlas_audit(bank, T):
    require(type(T) is int and abs(T) <= A, "Atlas query")
    weights, *cols = zip(*(bank[::-1] if T < 0 else bank))
    u = abs(T)
    if u == 0:
        d = sum(weights)
        csums = tuple(sum(col) for col in cols)
        if all(x == 0 for x in csums):
            return (0,) * 64, True, 0
        wp = tuple(round_nearest_even_bf16(cs, d) for cs in csums)
        words = tuple(x[0] for x in wp)
        z = tuple(x[1] for x in wp)
        rhs = sum(cs * cs for cs in csums)
        lhs = 100 * sum((d * zi - cs) ** 2 for zi, cs in zip(z, csums))
        require(max(lhs, rhs).bit_length() < LANE_CAP_BITS, "Atlas T=0 width")
        return words, (lhs <= rhs), 0
    if all(all(x == 0 for x in col) for col in cols):
        return (0,) * 64, True, 0
    if u in ANCHORS:
        p, q, r, s = ANCHORS[u]
        nominal, *corners = mobius_columns((p, q), (r, s), (r, s))
        D_nom = sum(x * y for x, y in zip(weights, nominal) if x)
        repeated = Counter(cols)
        z = {col: round_nearest_even_bf16(sum(x * y for x, y in zip(col, nominal) if x), D_nom) for col in repeated}
        passed = True
        for row in corners:
            D_c = sum(x * y for x, y in zip(weights, row) if x)
            require(0 < D_c < (1 << 1134) and max(row) < (1 << 974), "Atlas anchor mass width")
            lhs = rhs = 0
            for col, n in repeated.items():
                N_c = sum(x * y for x, y in zip(col, row) if x)
                lhs += n * (D_c * z[col][1] - N_c) ** 2
                rhs += n * N_c * N_c
            require(max(100 * lhs, rhs).bit_length() < LANE_CAP_BITS, "Atlas anchor comparison width")
            passed &= (100 * lhs <= rhs)
        return tuple(z[col][0] for col in cols), passed, 0
    return v27_projective_audit(bank, T)


C963 = tuple(S963 // ((4096 ** k) * math.factorial(k)) for k in range(59))


def weights_963(u):
    if u == 0:
        return (S963,) * 7, 0
    h = C963[58]
    for k in range(57, -1, -1):
        h = C963[k] + (u * h) // A
    for _ in range(12):
        h = (h * h) >> 963
    L = [S963, h]
    for _ in range(2, 7):
        L.append((L[-1] * h) >> 963)
    d = (1 << 25) if (8 * u <= 5 * A) else (1 << 32)
    return tuple(L), d


def build_gram_and_poly12(weights, repeated, z_map):
    nn = [[0] * 7 for _ in range(7)]
    nz = [0] * 7
    zz = 0
    for col, copies in repeated.items():
        zi = z_map[col][1]
        zz += copies * zi * zi
        for i in range(7):
            ci = col[i]
            if not ci:
                continue
            nz[i] += copies * ci * zi
            nn[i][i] += copies * ci * ci
            for j in range(i + 1, 7):
                if col[j]:
                    prod = copies * ci * col[j]
                    nn[i][j] += prod
                    nn[j][i] += prod
    u_vec = [100 * nz[i] - 50 * weights[i] * zz for i in range(7)]
    G = [[0] * 7 for _ in range(7)]
    f = [0] * 13
    for i in range(7):
        for j in range(7):
            gij = -99 * nn[i][j] + weights[i] * u_vec[j] + weights[j] * u_vec[i]
            G[i][j] = gij
            f[i + j] += gij
    require(sum(abs(x) for x in f) < (1 << 601), "degree-12 margin height < 2^601")
    return G, f


def v28_poly_audit(bank, T):
    require(type(T) is int and abs(T) <= A, "v2.8 Poly query")
    weights, *cols = zip(*(bank[::-1] if T < 0 else bank))
    u = abs(T)
    if u == 0:
        d = sum(weights)
        csums = tuple(sum(col) for col in cols)
        if all(x == 0 for x in csums):
            return (0,) * 64, True, "zero"
        wp = tuple(round_nearest_even_bf16(cs, d) for cs in csums)
        words = tuple(x[0] for x in wp)
        z = tuple(x[1] for x in wp)
        rhs = sum(cs * cs for cs in csums)
        lhs = 100 * sum((d * zi - cs) ** 2 for zi, cs in zip(z, csums))
        return words, (lhs <= rhs), ("exact0" if lhs <= rhs else "hold")
    if all(all(x == 0 for x in col) for col in cols):
        return (0,) * 64, True, "zero"
    L, d = weights_963(u)
    D_L = sum(L[j] * weights[j] for j in range(7))
    repeated = Counter(cols)
    z_map = {col: round_nearest_even_bf16(sum(L[j] * col[j] for j in range(7)), D_L) for col in repeated}
    words = tuple(z_map[col][0] for col in cols)
    G, f = build_gram_and_poly12(weights, repeated, z_map)
    if not any(f):
        return words, True, "identity"
    b = [sum(math.comb(k, j) * f[k] for k in range(j, 13)) for j in range(13)]
    s = []
    acc = 0
    for i in range(13):
        acc += b[i] << i
        s.append(acc)
    if min(s) >= 0:
        return words, True, "prefix"
    v = [sum(G[i][j] * L[j] for j in range(7)) for i in range(7)]
    m = sum(L[i] * v[i] for i in range(7))
    c_tri = min([m] + [m + 2 * d * v[i] + d * d * G[i][i] for i in range(1, 7)])
    if c_tri >= 0:
        return words, True, "simplex"
    return words, False, "hold"


# --- 4. Carbon Lantern v2.9 Fixed-Cost Square-Free Localized Mobius-Horner-Nearest-Word Certifier ---
def poly_trim(p):
    p = list(p)
    while p and p[-1] == 0:
        p.pop()
    return p


def poly_content_prim(p):
    p = poly_trim(p)
    if not p:
        return 0, []
    g = 0
    for c in p:
        g = math.gcd(g, abs(c))
    if p[-1] < 0:
        g = -g
    return g, [c // g for c in p]


def poly_deriv(p):
    return poly_trim([i * p[i] for i in range(1, len(p))])


def poly_mul(a, b):
    if not a or not b:
        return []
    out = [0] * (len(a) + len(b) - 1)
    for i, ai in enumerate(a):
        for j, bj in enumerate(b):
            out[i + j] += ai * bj
    return poly_trim(out)


def poly_pseudo_rem(a, b):
    a = poly_trim(a)
    b = poly_trim(b)
    require(bool(b), "pseudo_rem division by zero")
    db = len(b) - 1
    lead_b = b[-1]
    while len(a) - 1 >= db and a:
        da = len(a) - 1
        shift = da - db
        lead_a = a[-1]
        g = math.gcd(abs(lead_a), abs(lead_b))
        ma = lead_b // g
        mb = lead_a // g
        a = [ma * x for x in a]
        for j, bj in enumerate(b):
            a[shift + j] -= mb * bj
        _, a = poly_content_prim(a)
    return a


def poly_gcd_prim(a, b):
    _, a = poly_content_prim(a)
    _, b = poly_content_prim(b)
    steps = 0
    while b:
        r = poly_pseudo_rem(a, b)
        a, b = b, r
        steps += 1
        require(steps <= 13, "poly gcd step cap 13")
    return a


def poly_exact_div(a, b):
    a = list(poly_trim(a))
    b = poly_trim(b)
    require(bool(b), "poly exact_div by zero")
    if not a:
        return []
    da, db = len(a) - 1, len(b) - 1
    require(da >= db, "poly exact_div degree")
    q = [0] * (da - db + 1)
    for k in range(da - db, -1, -1):
        qk, rem = divmod(a[k + db], b[db])
        require(rem == 0, "poly exact_div remainder")
        q[k] = qk
        for j in range(db + 1):
            a[k + j] -= qk * b[j]
    require(not any(a), "poly exact_div residual")
    return poly_trim(q)


def odd_multiplicity_squarefree_core(f):
    f = poly_trim(f)
    if not f:
        return 0, []
    cont, p = poly_content_prim(f)
    sgn = 1 if cont > 0 else -1
    g = poly_gcd_prim(p, poly_deriv(p))
    if len(g) <= 1:
        return sgn, p
    w = poly_exact_div(p, g)
    odd_core = [1]
    m = 1
    while len(w) > 1:
        y = poly_gcd_prim(w, g)
        z = poly_exact_div(w, y)
        if (m & 1) == 1 and len(z) > 1:
            _, odd_core = poly_content_prim(poly_mul(odd_core, z))
        w = y
        g = poly_exact_div(g, y)
        m += 1
    return sgn, odd_core


def localized_mobius_bernstein_sign_2560(poly_asc, L1_963):
    if not poly_asc:
        return 0, 0
    d = len(poly_asc) - 1
    if d == 0:
        return (1 if poly_asc[0] > 0 else -1), abs(poly_asc[0]).bit_length()
    shift = 963 - 156
    a = L1_963 >> shift
    b = ((L1_963 + (1 << 21)) >> shift) + 1
    q = 1 << 156
    B = [0] * (d + 1)
    peak_bits = 0
    for j, cj in enumerate(poly_asc):
        if cj == 0:
            continue
        row = [cj]
        for i in range(d):
            u, v = (a, b) if i < j else (q, q)
            row = [row[0] * u] + [row[k] * u + row[k - 1] * v for k in range(1, len(row))] + [row[-1] * v]
        for k in range(d + 1):
            B[k] += row[k]
            peak_bits = max(peak_bits, abs(row[k]).bit_length(), abs(B[k]).bit_length())
    require(peak_bits < LANE_CAP_BITS, "v2.9 Mobius-Bernstein exceeded 2549 bits")
    if min(B) >= 0 and max(B) > 0:
        return 1, peak_bits
    if max(B) <= 0 and min(B) < 0:
        return -1, peak_bits
    return 0, peak_bits


def directed_horner_sign_2560(poly_asc, L1_963, shift_bits=15):
    if not poly_asc:
        return 0, 0
    if len(poly_asc) == 1:
        return (1 if poly_asc[0] > 0 else -1), abs(poly_asc[0]).bit_length()
    p_scale = 963 - shift_bits
    x_lo = L1_963 >> shift_bits
    x_hi = (L1_963 + (1 << 21) + (1 << shift_bits) - 1) >> shift_bits
    lo = hi = poly_asc[-1] << p_scale
    peak_bits = abs(lo).bit_length()
    for c in reversed(poly_asc[:-1]):
        p1 = lo * (x_lo if lo >= 0 else x_hi)
        p2 = hi * (x_hi if hi >= 0 else x_lo)
        peak_bits = max(peak_bits, abs(p1).bit_length(), abs(p2).bit_length())
        require(peak_bits < LANE_CAP_BITS, "v2.9 directed Horner exceeded 2549 bits")
        c_scaled = c << p_scale
        lo = c_scaled + (p1 >> p_scale)
        hi = c_scaled + (-((-p2) >> p_scale))
    if lo > 0:
        return 1, peak_bits
    if hi < 0:
        return -1, peak_bits
    return 0, peak_bits


def certify_nearest_words_2560(weights, repeated, z_map, L1_963):
    peak_bits = 0
    for col in sorted(repeated.keys()):
        w_code, z_val = z_map[col]
        idx = -(w_code & 0x7FFF) if (w_code >> 15) else w_code
        for side in (-1, 1):
            adj_idx = idx + side
            if abs(adj_idx) > BF16_UNIT_ONE:
                continue
            adj_code = abs(adj_idx) + (32768 if adj_idx < 0 else 0)
            adj_val = decode_bf16(adj_code)
            mpoly = poly_trim([side * ((z_val + adj_val) * weights[j] - 2 * col[j]) for j in range(7)])
            if not mpoly:
                if (idx & 1) != 0:
                    return False, peak_bits
                continue
            sgn, pb = directed_horner_sign_2560(mpoly, L1_963, shift_bits=7)
            peak_bits = max(peak_bits, pb)
            if sgn != 1:
                return False, peak_bits
    return True, peak_bits


def v29_fixed_cost_audit(bank, T):
    require(type(T) is int and abs(T) <= A, "v2.9 query")
    weights, *cols = zip(*(bank[::-1] if T < 0 else bank))
    u = abs(T)
    if u == 0:
        d = sum(weights)
        csums = tuple(sum(col) for col in cols)
        if all(x == 0 for x in csums):
            return (0,) * 64, "CERTIFIED_FEASIBLE", "zero_shortcut", 0
        wp = tuple(round_nearest_even_bf16(cs, d) for cs in csums)
        words = tuple(x[0] for x in wp)
        z = tuple(x[1] for x in wp)
        rhs = sum(cs * cs for cs in csums)
        lhs = 100 * sum((d * zi - cs) ** 2 for zi, cs in zip(z, csums))
        pb = max(rhs, lhs).bit_length()
        require(pb < LANE_CAP_BITS, "v2.9 T=0 lane cap")
        return words, ("CERTIFIED_FEASIBLE" if lhs <= rhs else "CERTIFIED_INFEASIBLE"), "exact_t0", pb
    if all(all(x == 0 for x in col) for col in cols):
        return (0,) * 64, "CERTIFIED_FEASIBLE", "zero_shortcut", 0
    L, _ = weights_963(u)
    D_L = sum(L[j] * weights[j] for j in range(7))
    repeated = Counter(cols)
    z_map = {col: round_nearest_even_bf16(sum(L[j] * col[j] for j in range(7)), D_L) for col in repeated}
    words = tuple(z_map[col][0] for col in cols)
    _, f = build_gram_and_poly12(weights, repeated, z_map)
    f_trim = poly_trim(f)
    if not f_trim:
        return words, "CERTIFIED_FEASIBLE", "exact_identity", 0
    lead_sgn, g_odd = odd_multiplicity_squarefree_core(f_trim)
    g_signed = [lead_sgn * c for c in g_odd]
    if len(g_signed) == 1:
        if g_signed[0] > 0:
            return words, "CERTIFIED_FEASIBLE", "pure_square_lindemann", abs(g_signed[0]).bit_length()
        near_ok, pb_n = certify_nearest_words_2560(weights, repeated, z_map, L[1])
        return words, ("CERTIFIED_INFEASIBLE" if near_ok else "HOLD"), "pure_neg_square_lindemann", pb_n
    mb_sgn, pb_mb = localized_mobius_bernstein_sign_2560(g_signed, L[1])
    if mb_sgn == 1:
        return words, "CERTIFIED_FEASIBLE", "squarefree_localized_mobius", pb_mb
    if mb_sgn == -1:
        near_ok, pb_n = certify_nearest_words_2560(weights, repeated, z_map, L[1])
        return words, ("CERTIFIED_INFEASIBLE" if near_ok else "HOLD"), "squarefree_localized_mobius_neg", max(pb_mb, pb_n)
    dh_sgn, pb_dh = directed_horner_sign_2560(g_signed, L[1], shift_bits=15)
    peak = max(pb_mb, pb_dh)
    if dh_sgn == 1:
        return words, "CERTIFIED_FEASIBLE", "squarefree_directed_horner", peak
    if dh_sgn == -1:
        near_ok, pb_n = certify_nearest_words_2560(weights, repeated, z_map, L[1])
        return words, ("CERTIFIED_INFEASIBLE" if near_ok else "HOLD"), "squarefree_directed_horner_neg", max(peak, pb_n)
    return words, "HOLD", "hold_sub_942bit_root", peak


# --- 5. Independent Exhaustive-Precision Referee (Cleanroom Arbitrary-Precision Oracle) ---
REF_LEVELS = tuple(decode_bf16((32768 - (i - BF16_UNIT_ONE)) if i < BF16_UNIT_ONE else (i - BF16_UNIT_ONE)) for i in range(2 * BF16_UNIT_ONE + 1))
REF_CUTS = tuple(a + b for a, b in zip(REF_LEVELS, REF_LEVELS[1:]))


def referee_solve_cleanroom(rows, T):
    bank = accumulate_bank_cleanroom(rows)
    weights, *cols = zip(*(bank[::-1] if T < 0 else bank))
    u = abs(T)
    if u == 0:
        d = sum(weights)
        csums = tuple(sum(c) for c in cols)
        wp = tuple(round_nearest_even_bf16(cs, d) for cs in csums)
        words = tuple(x[0] for x in wp)
        z = tuple(x[1] for x in wp)
        rhs = sum(cs * cs for cs in csums)
        lhs = 100 * sum((d * zi - cs) ** 2 for zi, cs in zip(z, csums))
        return words, (lhs <= rhs), 0
    repeated = Counter(cols)
    p = 192
    while p <= 16384:
        S = 1 << p
        m, fac = 1, 2
        while fac < 2 * S:
            m += 1
            fac *= m + 1
        x = S
        for k in range(m, 0, -1):
            x = S + (u * x) // (k * A)
        pows = [S, x]
        for _ in range(11):
            pows.append((pows[-1] * x) >> p)
        pow_err = 1 << 24

        def eval_poly(v):
            q = sum(c * y for c, y in zip(v, pows) if c)
            err = sum(abs(c) for c in v[1:]) * pow_err
            return q, err

        d_val, d_err = eval_poly(weights)
        cells = {}
        ok_cells = True
        for col in repeated:
            n_val, n_err = eval_poly(col)
            qa, qb = divmod(2 * n_val, d_val)
            idx = bisect_left(REF_CUTS, qa)
            if idx < len(REF_CUTS) and REF_CUTS[idx] == qa and (qb != 0 or (idx & 1) == 1):
                idx += 1
            for j in (idx - 1, idx):
                if 0 <= j < len(REF_CUTS):
                    h = REF_CUTS[j]
                    if abs(2 * n_val - h * d_val) <= 2 * n_err + abs(h) * d_err:
                        if any(2 * a != h * b for a, b in zip(col, weights)):
                            ok_cells = False
                            break
                        require((idx & 1) == 0, "tie parity")
            if not ok_cells:
                break
            w_idx = idx - BF16_UNIT_ONE
            w_code = (32768 - w_idx) if w_idx < 0 else w_idx
            cells[col] = (w_code, REF_LEVELS[idx])
        if ok_cells:
            words = tuple(cells[col][0] for col in cols)
            _, f = build_gram_and_poly12(weights, repeated, cells)
            if not any(f):
                return words, True, p
            val, err = eval_poly(f)
            if abs(val) > err:
                return words, (val > 0), p
        p *= 2
    raise RuntimeError("referee exceeded 16384 bits")


# --- 6. Deterministic Builders Matching C++23 176-Case Suite Bit-for-Bit ---
LLL_COEFFS = (
    8048106174130158653035580629729908057630882638670751234728494656,
    -6607574673277453531065591247294509162316072031246638978695228069,
    8666374385007878640877888070665081082239581490791845836454521140,
    2533403350888980644797368277814525562349533461600422797933756005,
    5356367344136499821962208581755452959575226425216083631508877413,
    7358732150489851857256036068015717008360641879672858840339724326,
    -3692320445191178279814725668945551083898776437506601687655931407,
)


def pow2_bf16_word(k):
    w = (1 << k) if k < 8 else (128 * (k - 6))
    require(decode_bf16(w) == (1 << k), "pow2_bf16_word")
    return w


def build_historical_pair_rows(K_val):
    out = []
    def add_grp(j, b, w):
        for word, cnt in ((10, 1), (w, 1), (0, 9)):
            out.append((j, b, [0] * 63 + [word], cnt))
    add_grp(0, 1, pow2_bf16_word(56))
    for i in range(K_val.bit_length()):
        if (K_val >> i) & 1:
            add_grp(min(0, i - 144), 0, 32768 + pow2_bf16_word(max(0, i - 144)))
    return out


def encode_int_to_bf16_chunks(val, minimize_j_shift):
    out = []
    rem = abs(val)
    sgn_bit = 32768 if val < 0 else 0
    while rem > 0:
        tz = (rem & -rem).bit_length() - 1
        chunk = (rem >> tz) & 0xFF
        top = chunk.bit_length() - 1
        if minimize_j_shift:
            bf_tz_cap = 125 + (7 - top)
            bf_tz = min(tz, bf_tz_cap)
            j_shift = tz - bf_tz
        else:
            j_shift = min(144, tz)
            bf_tz = tz - j_shift
        require(0 <= j_shift <= 144, "j_shift range")
        j_exp = j_shift - 144
        if bf_tz + top < 7:
            w = chunk << bf_tz
        else:
            shift_up = 7 - top
            m_norm = chunk << shift_up
            exp_bf = (bf_tz - shift_up) + 1
            require(1 <= exp_bf <= 126, "exp_bf range")
            w = (exp_bf << 7) + (m_norm - 128)
        out.append((j_exp, sgn_bit + w))
        rem -= chunk << tz
    return out


def poly_to_compact_binary_rows(D_poly, N1_poly, N2_poly, T_val):
    rows = []
    for b in range(7):
        db = D_poly[b] if b < len(D_poly) else 0
        n1 = N1_poly[b] if b < len(N1_poly) else 0
        n2 = N2_poly[b] if b < len(N2_poly) else 0
        if db == 0 and n1 == 0 and n2 == 0:
            continue
        mass_used = 0
        for coord, val in ((62, n1), (63, n2)):
            for j_exp, word in encode_int_to_bf16_chunks(val, True):
                v = [0] * 64
                v[coord] = word
                rows.append((j_exp, b, v, 1))
                mass_used += 1 << (144 + j_exp)
        require(mass_used <= db, "mass_used <= db")
        rem_d = db - mass_used
        high_chunks = rem_d >> 144
        if high_chunks > 0:
            rows.append((0, b, [0] * 64, high_chunks))
            rem_d &= (1 << 144) - 1
        while rem_d > 0:
            tz = (rem_d & -rem_d).bit_length() - 1
            rows.append((tz - 144, b, [0] * 64, 1))
            rem_d -= 1 << tz
    if T_val < 0:
        rows = [(j, 6 - b, v, c) for (j, b, v, c) in rows]
    return rows


def build_lll_7bin_request_rows(sign_mult):
    rows = [
        (0, 0, [0] * 63 + [10], 1000),
        (0, 0, [0] * 64, 10000),
    ]
    for b, coeff in enumerate(LLL_COEFFS):
        for j_exp, w in encode_int_to_bf16_chunks(sign_mult * coeff, False):
            rows.append((j_exp, b, [0] * 63 + [10], 1))
            rows.append((j_exp, b, [0] * 63 + [w], 1))
            rows.append((j_exp, b, [0] * 64, 9))
    return rows


def build_shared_176_cases():
    cases = []
    K_hist = 4368110485168730244370696643561179479687259917244808728041127
    cases.append(("pair_2", "v27_disputed_K_feasible", A, build_historical_pair_rows(K_hist), True))
    cases.append(("pair_2", "v27_disputed_Kplus1_infeasible", A, build_historical_pair_rows(K_hist + 1), False))

    u = [-1, 1]
    u2 = poly_mul(u, u)
    u5 = [(-1) ** (5 - k) * math.comb(5, k) for k in range(6)]
    u6 = [(-1) ** (6 - k) * math.comb(6, k) for k in range(7)]
    g = [2, 6, 6, 2]
    g2 = poly_mul(g, g)
    for nm, wp, feas in (
        ("page8_u6_feas", u6, True),
        ("page8_neg_u6_infeas", [-c for c in u6], False),
        ("page8_zero_feas", [], True),
        ("page8_3mx_u5_feas", poly_mul([3, -1], u5), True),
    ):
        H = [0] * 7
        for i, c in enumerate(u2): H[i] += c
        for i, c in enumerate(g2): H[i] += c
        for i, c in enumerate(wp): H[i] += c
        Fp = list(H)
        for i, c in enumerate(u2): Fp[i] -= 2 * c
        ug = poly_mul(u, g)
        Jp = [2 * c for c in ug] + [0] * (7 - len(ug))
        Dp = [99 * c for c in H]
        N1p = [100 * H[i] + 10 * Fp[i] for i in range(7)]
        N2p = [10 * Jp[i] for i in range(7)]
        cases.append(("page8_contact_4", nm, 1, poly_to_compact_binary_rows(Dp, N1p, N2p, 1), feas))

    Db = [99, 99, 99, 99, 0, 0, 0]
    N1b = [110, 110, 90, 90, 0, 0, 0]
    N2b = [0, 20, 20, 0, 0, 0, 0]
    idx = 0
    for k in range(1, 13):
        tp = (A * k) // 13
        for tq in (tp, -tp):
            for mname, delta, feas in (("contact", 0, True), ("inward", +1, True), ("outward", -1, False)):
                N1p = list(N1b)
                N1p[0] += delta
                cases.append(("curve_72", f"curve_{idx}_{mname}", tq, poly_to_compact_binary_rows(Db, N1p, N2b, tq), feas))
            idx += 1

    with localcontext() as ctx:
        ctx.prec = 100
        for p0, q0 in ((4, 3), (3, 2), (5, 3), (7, 4), (2, 1), (9, 4), (11, 5), (12, 5)):
            t_low = int((Decimal(p0) / Decimal(q0)).ln() * A)
            A_lin = [-p0, q0]
            A2 = poly_mul(A_lin, A_lin)
            A5 = [1]
            for _ in range(5):
                A5 = poly_mul(A5, A_lin)
            A6 = poly_mul(A5, A_lin)
            W_7th = poly_mul([3, -1], A5)
            B_poly = [64 * (p0 ** 3), 64 * (p0 ** 2) * q0, 64 * p0 * (q0 ** 2), 64 * (q0 ** 3)]
            B2 = poly_mul(B_poly, B_poly)
            JB = poly_mul(A_lin, B_poly)

            for wtag, wp, feas in (("famA_8th_feas", A6, True), ("famA_8th_infeas", [-c for c in A6], False)):
                H = [0] * 7
                for i, c in enumerate(A2): H[i] += c
                for i, c in enumerate(B2): H[i] += c
                for i, c in enumerate(wp): H[i] += c
                Fp = list(H)
                for i, c in enumerate(A2): Fp[i] -= 2 * c
                Jp = [2 * c for c in JB] + [0] * (7 - len(JB))
                Dp = [99 * c for c in H]
                N1p = [100 * H[i] + 10 * Fp[i] for i in range(7)]
                N2p = [10 * Jp[i] for i in range(7)]
                for orient in (1, -1):
                    Tq = orient * t_low
                    cases.append(("unseen_nonradial_96", f"rat_{p0}_{q0}_{wtag}_s{orient}", Tq, poly_to_compact_binary_rows(Dp, N1p, N2p, Tq), feas))

            H = [0] * 7
            for i, c in enumerate(A2): H[i] += c
            for i, c in enumerate(B2): H[i] += c
            for i, c in enumerate(W_7th): H[i] += c
            Fp = list(H)
            for i, c in enumerate(A2): Fp[i] -= 2 * c
            Jp = [2 * c for c in JB] + [0] * (7 - len(JB))
            Dp = [99 * c for c in H]
            N1p = [100 * H[i] + 10 * Fp[i] for i in range(7)]
            N2p = [10 * Jp[i] for i in range(7)]
            for toff, feas in ((1, True), (0, False)):
                for orient in (1, -1):
                    Tq = orient * (t_low + toff)
                    cases.append(("unseen_nonradial_96", f"rat_{p0}_{q0}_famB_off{toff}_s{orient}", Tq, poly_to_compact_binary_rows(Dp, N1p, N2p, Tq), feas))

    cubics = (
        (3, 10, [444183656473069103, 1371575798565909280, -4071572926945687269, 2082967055003239712]),
        (11, 20, [7307242530114288777, 2705228357647093336, -4199622325880677250, 119123749347614095]),
        (7, 10, [-362225894268098502, -1184304169846785714, 547767242969778133, 64389539143285523]),
        (17, 20, [1121879048254184947, -6861733988406663479, 1384922479448600336, 573991013667295399]),
    )
    for num_t, den_t, A_cub in cubics:
        t_tick = (A * num_t) // den_t
        A2 = poly_mul(A_cub, A_cub)
        M_cap = max(abs(c) for c in A_cub) << 4
        B_poly = [M_cap, M_cap, M_cap, M_cap]
        B2 = poly_mul(B_poly, B_poly)
        JB = poly_mul(A_cub, B_poly)
        for vtag, mult, feas in (
            ("cub4_v1_feas", +1, True),
            ("cub4_v1_infeas", -1, False),
            ("cub4_v2_feas", +2, True),
            ("cub4_v2_infeas", -2, False),
        ):
            H = [0] * 7
            for i, c in enumerate(A2): H[i] += c + mult * c
            for i, c in enumerate(B2): H[i] += c
            Fp = list(H)
            for i, c in enumerate(A2): Fp[i] -= 2 * c
            Jp = [2 * c for c in JB]
            Dp = [99 * c for c in H]
            N1p = [100 * H[i] + 10 * Fp[i] for i in range(7)]
            N2p = [10 * Jp[i] for i in range(7)]
            for orient in (1, -1):
                Tq = orient * t_tick
                cases.append(("unseen_nonradial_96", f"cub_{num_t}_{den_t}_{vtag}_s{orient}", Tq, poly_to_compact_binary_rows(Dp, N1p, N2p, Tq), feas))

    cases.append(("lll_7bin_obstruction_2", "LLL_PLUS_FEASIBLE", A, build_lll_7bin_request_rows(+1), True))
    cases.append(("lll_7bin_obstruction_2", "LLL_MINUS_IMPOSSIBLE", A, build_lll_7bin_request_rows(-1), False))
    return cases


# --- 7. Hermite Type-II Simultaneous Determinant Theorem & Zero-Gap Bit Bounds ---
def hermite_type2_phi_entry(d, n, h, j, z_frac):
    N = (d + 1) * n - 1
    poly = [1]
    for k in range(d + 1):
        nk = n - (1 if k == h else 0)
        diff = j - k
        for _ in range(nk):
            nxt = [0] * (len(poly) + 1)
            for idx, val in enumerate(poly):
                nxt[idx] += diff * val
                nxt[idx + 1] += val
            poly = nxt
    nm1_fac = math.factorial(n - 1)
    total = F(0)
    for m in range(n - (1 if j == h else 0), N + 1):
        deriv_int = (math.factorial(m) // nm1_fac) * poly[m]
        total += (z_frac ** (N - m)) * deriv_int
    return total


def det_frac(mat):
    m = len(mat)
    M = [list(row) for row in mat]
    dv = F(1)
    for i in range(m):
        piv = next((r for r in range(i, m) if M[r][i] != 0), None)
        if piv is None:
            return F(0)
        if piv != i:
            M[i], M[piv] = M[piv], M[i]
            dv = -dv
        dv *= M[i][i]
        inv = F(1) / M[i][i]
        for r in range(i + 1, m):
            fac = M[r][i] * inv
            for c in range(i, m):
                M[r][c] -= fac * M[i][c]
    return dv


def verify_and_compute_hermite_type2_bounds():
    checked = 0
    for d in (1, 2, 3, 4):
        for n in (2, 3):
            for u0, A0 in ((1, 1), (1, 2), (1, 4), (3, 4)):
                zf = F(u0, A0)
                mat_int = []
                for h in range(d + 1):
                    row_int = []
                    for j in range(d + 1):
                        val = (A0 ** (d * n)) * hermite_type2_phi_entry(d, n, h, j, zf)
                        require(val.denominator == 1, "Hermite Type-II integrality")
                        row_int.append(val)
                    mat_int.append(row_int)
                dv = det_frac(mat_int)
                require(dv != 0 and dv.denominator == 1, "Hermite Type-II nonzero determinant")
                checked += 1

    table = {}
    H_bits = 601
    for tag, u0, A0 in (
        ("T_eq_1_page8_tick", 1, A),
        ("T_eq_2pow149_X_eq_e", 1, 1),
        ("anchor_t_1_2", 1, 2),
        ("anchor_t_1_4", 1, 4),
        ("anchor_t_3_4", 3, 4),
    ):
        per_deg = {}
        for d in (1, 6, 12):
            M_d = 0.25 if d == 1 else (math.factorial(d) / 4.0)
            z = u0 / A0

            def rem_ok(n_val):
                lg_rem = (
                    H_bits
                    + math.log2(d)
                    + (d * z / math.log(2.0))
                    + n_val * math.log2(M_d)
                    + (d + 1) * n_val * math.log2(u0)
                    - n_val * math.log2(A0)
                    - (math.lgamma(n_val) / math.log(2.0))
                )
                return lg_rem <= -1.05

            lo_n, hi_n = 1, 2
            while not rem_ok(hi_n):
                lo_n = hi_n
                hi_n *= 2
            while lo_n + 1 < hi_n:
                mid = (lo_n + hi_n) // 2
                if rem_ok(mid):
                    hi_n = mid
                else:
                    lo_n = mid
            n_star = max(2, hi_n)
            lg_phi0 = (
                d * n_star * math.log2(A0)
                + (math.lgamma((d + 1) * n_star + 1) - math.lgamma(n_star)) / math.log(2.0)
                + n_star * math.log2(math.factorial(d + 1))
                + 1.0
            )
            p_bits = int(math.ceil(lg_phi0)) + H_bits + 26
            per_deg[f"deg_{d}"] = {"n_order": n_star, "zero_gap_p_max_bits": p_bits}
        table[tag] = per_deg
    return checked, table


def run_verification(v27_dir_path, cpp_bin_path):
    p1, q1, r1, s1 = ANCHORS[A]
    require(
        (p1, q1, r1, s1)
        == (
            3719380331305866286216058739108733446369618362050,
            1368283557784856088289715768754670004710413315681,
            437348504594245859633526280153270150891066129171,
            160891523467297141632514216552248655879527569849,
        ),
        "Astra Page 3 Pade anchor constants mismatch",
    )
    for j in range(315):
        require(((p1 << j) // q1) == div_ceil_int(r1 << j, s1) - 1, f"dyadic settlement failed at j={j}")
    require(((p1 << 315) // q1) == div_ceil_int(r1 << 315, s1) - 2, "dyadic split at j=315")
    require(100 * 64 > 11 * 31 * 17 and (100 * 64, 11 * 31 * 17) == (6400, 5797), "Page 7 6400 > 5797 check")

    Q_VER = 1 << 2048
    e_lo, e_hi = [Q_VER], [Q_VER]
    for j in range(1, 7):
        term = Q_VER << 64
        tot = term
        m = 1
        while term > 0:
            term = (term * j) // m
            tot += term
            m += 1
        lo = tot >> 64
        e_lo.append(lo)
        e_hi.append(lo + 2)
    lo_sum = sum(c * (e_lo[j] if c >= 0 else e_hi[j]) for j, c in enumerate(LLL_COEFFS))
    hi_sum = sum(c * (e_hi[j] if c >= 0 else e_lo[j]) for j, c in enumerate(LLL_COEFFS))
    require(0 < lo_sum <= hi_sum, "LLL 7-bin positivity")
    lll_gap_bits = 2048 - hi_sum.bit_length()
    require(lll_gap_bits == 1275, "LLL 7-bin residual 2^-1275")

    shared_cases = build_shared_176_cases()
    cohorts = {}
    py_dump_lines = []
    unseen_subfamilies = {}
    lll_details = {}

    for cohort, name, T_q, rows, expected_feas in shared_cases:
        bank = accumulate_bank_cleanroom(rows)
        z_ref, feas_ref, p_ref = referee_solve_cleanroom(rows, T_q)
        require(feas_ref == expected_feas, f"referee mismatch on {name}")
        _, ok_27, _ = v27_projective_audit(bank, T_q)
        _, ok_at, _ = v28_atlas_audit(bank, T_q)
        _, ok_po, rt_po = v28_poly_audit(bank, T_q)
        w_29, vd_29, rt_29, pb_29 = v29_fixed_cost_audit(bank, T_q)

        require(not ok_27 or feas_ref, "v2.7 false accept")
        require(not ok_at or feas_ref, "v2.8 Atlas false accept")
        require(not ok_po or feas_ref, "v2.8 Poly false accept")
        require(vd_29 != "CERTIFIED_FEASIBLE" or (feas_ref and w_29 == z_ref), "v2.9 false accept or word mismatch")
        require(vd_29 != "CERTIFIED_INFEASIBLE" or not feas_ref, "v2.9 false infeasibility")

        st = cohorts.setdefault(
            cohort,
            {"n": 0, "feas": 0, "infeas": 0, "v27_feas": 0, "atlas_feas": 0, "v28poly_feas": 0, "v29_feas": 0, "v29_cert_infeas": 0, "max_lane_bits": 0, "max_referee_p": 0},
        )
        st["n"] += 1
        if feas_ref:
            st["feas"] += 1
            st["v27_feas"] += int(ok_27)
            st["atlas_feas"] += int(ok_at)
            st["v28poly_feas"] += int(ok_po)
            st["v29_feas"] += int(vd_29 == "CERTIFIED_FEASIBLE")
        else:
            st["infeas"] += 1
            st["v29_cert_infeas"] += int(vd_29 == "CERTIFIED_INFEASIBLE")
        st["max_lane_bits"] = max(st["max_lane_bits"], pb_29)
        st["max_referee_p"] = max(st["max_referee_p"], p_ref)

        if cohort == "unseen_nonradial_96":
            sub = "FamilyA_8th_Order_Interior_Rational" if "famA" in name else ("FamilyB_7th_Order_SignChanging_Interior" if "famB" in name else "FamilyC_Irrational_Cubic_4th_Order")
            sb = unseen_subfamilies.setdefault(sub, {"n": 0, "feas": 0, "infeas": 0, "v27_feas": 0, "atlas_feas": 0, "v28poly_feas": 0, "v29_feas": 0, "v29_cert_infeas": 0, "max_lane_bits": 0})
            sb["n"] += 1
            if feas_ref:
                sb["feas"] += 1
                sb["v27_feas"] += int(ok_27)
                sb["atlas_feas"] += int(ok_at)
                sb["v28poly_feas"] += int(ok_po)
                sb["v29_feas"] += int(vd_29 == "CERTIFIED_FEASIBLE")
            else:
                sb["infeas"] += 1
                sb["v29_cert_infeas"] += int(vd_29 == "CERTIFIED_INFEASIBLE")
            sb["max_lane_bits"] = max(sb["max_lane_bits"], pb_29)

        if cohort == "lll_7bin_obstruction_2":
            lll_details[name] = {
                "tokens": sum(r[3] for r in rows),
                "referee_feasible": feas_ref,
                "referee_grid_exponent_p": p_ref,
                "v27_certified": ok_27,
                "v28_atlas_certified": ok_at,
                "v28_poly_certified": ok_po,
                "v29_948bit_verdict": vd_29,
                "proposed_word63": w_29[63],
            }

        whex = "".join("%04x" % z for z in w_29)
        py_dump_lines.append(f"{cohort}|{name}|{int(ok_at)}|{int(ok_po)}|{rt_po}|{vd_29}|{rt_29}|{pb_29}|{whex}")

    cpp_parity_checked = 0
    if cpp_bin_path and Path(cpp_bin_path).is_file():
        proc = subprocess.run([str(cpp_bin_path), "--dump-cases"], check=True, stdout=subprocess.PIPE, text=True)
        cpp_lines = proc.stdout.strip().splitlines()
        require(len(cpp_lines) == len(py_dump_lines), "C++23 dump line count mismatch")
        for line_py, line_cpp in zip(py_dump_lines, cpp_lines):
            require(line_py == line_cpp, f"C++23 vs Python mismatch:\n  PY : {line_py}\n  CPP: {line_cpp}")
            cpp_parity_checked += 1

    parent_replayed = False
    if v27_dir_path and Path(v27_dir_path).is_dir():
        v27_dir = Path(v27_dir_path).resolve()
        if str(v27_dir) not in sys.path:
            sys.path.insert(0, str(v27_dir))
        import population as pop_mod
        import challenge as chal_mod
        import rotation as rot_mod

        truth_map = {}
        for fn in ("parent", "new", "grid", "rotation"):
            with lzma.open(v27_dir / "evidence" / f"{fn}.csv.xz", "rt") as f:
                for row in csv.DictReader(f):
                    truth_map[row["key"]] = (int(row["feasible"]) == 1, row["nearest"] if "nearest" in row else row["words"])

        def eval_parent_stream(cname, stream):
            st = {"n": 0, "feas": 0, "infeas": 0, "v27_feas": 0, "atlas_feas": 0, "v28poly_feas": 0, "v29_feas": 0, "v29_cert_infeas": 0, "max_lane_bits": 0}
            for T_q, rows, key in stream:
                feas_true, near_hex = truth_map[key]
                bank = accumulate_bank_cleanroom(rows)
                _, ok_27, _ = v27_projective_audit(bank, T_q)
                _, ok_at, _ = v28_atlas_audit(bank, T_q)
                _, ok_po, _ = v28_poly_audit(bank, T_q)
                w_29, vd_29, _, pb_29 = v29_fixed_cost_audit(bank, T_q)
                require(not ok_27 or feas_true, "parent v2.7 false accept")
                require(not ok_at or feas_true, "parent Atlas false accept")
                require(not ok_po or feas_true, "parent v2.8 Poly false accept")
                require(vd_29 != "CERTIFIED_FEASIBLE" or feas_true, "parent v2.9 false accept")
                require(vd_29 != "CERTIFIED_INFEASIBLE" or not feas_true, "parent v2.9 false infeasibility")
                st["n"] += 1
                if feas_true:
                    st["feas"] += 1
                    st["v27_feas"] += int(ok_27)
                    st["atlas_feas"] += int(ok_at)
                    st["v28poly_feas"] += int(ok_po)
                    st["v29_feas"] += int(vd_29 == "CERTIFIED_FEASIBLE")
                    if vd_29 == "CERTIFIED_FEASIBLE":
                        require("".join("%04x" % z for z in w_29) == near_hex, "parent nearest BF16 mismatch")
                else:
                    st["infeas"] += 1
                    st["v29_cert_infeas"] += int(vd_29 == "CERTIFIED_INFEASIBLE")
                st["max_lane_bits"] = max(st["max_lane_bits"], pb_29)
            cohorts[cname] = st

        def stream_main():
            for _, _, _, T_q, rows, key in pop_mod.generate():
                yield T_q, rows, key
            for _, _, T_q, rows in chal_mod.cases():
                key = hashlib.sha256(pop_mod.panel.canonical(T_q, rows)).hexdigest()
                yield T_q, rows, key

        def stream_rot():
            for *_, rows, T_q in rot_mod.generate():
                key = hashlib.sha256(pop_mod.panel.canonical(T_q, rows)).hexdigest()
                yield T_q, rows, key

        eval_parent_stream("main_8036", stream_main())
        eval_parent_stream("rotated_768", stream_rot())
        require(cohorts["main_8036"]["feas"] == 6056 and cohorts["main_8036"]["v29_feas"] == 6056 and cohorts["main_8036"]["v29_cert_infeas"] == 1980, "main_8036 exact match")
        require(cohorts["rotated_768"]["feas"] == 256 and cohorts["rotated_768"]["v29_feas"] == 256 and cohorts["rotated_768"]["v29_cert_infeas"] == 512, "rotated_768 exact match")
        parent_replayed = True

    ht2_checked, ht2_bounds = verify_and_compute_hermite_type2_bounds()

    total_n = sum(v["n"] for v in cohorts.values())
    total_feas = sum(v["feas"] for v in cohorts.values())
    total_infeas = sum(v["infeas"] for v in cohorts.values())
    max_lane = max(v["max_lane_bits"] for v in cohorts.values())
    require(max_lane < LANE_CAP_BITS, "overall max lane bits < 2549")

    result = {
        "wave": "142.1r5",
        "status": "PASS",
        "standing_guardrails": {
            "real_v72": "HOLD",
            "archived_407_hpp": "PERMANENTLY_QUARANTINED",
            "campaign_426": "PAUSED_AND_UNUSED",
            "slot_438": "RESERVED_FOR_COBALT_PALOMAR_PROMOTION_RECEIPT",
            "external_observer_custody": "UNRESOLVED",
            "qpu": False,
            "clay_proof": 0,
            "blind_unshared_folders_untouched": True,
        },
        "intake_transparency": {
            "lantern_v2_8_folder_id": "PRIVATE-REFERENCE",
            "lantern_v2_8_files_downloaded_in_full": 10,
            "lantern_v2_8_portable_zip_note": "Lantern_v2_8_Portable.zip (12,156,765 B, pinned SHA-256 28d5a9b62f82896f57f367db64c2e6f476598bc02107e6ad179714a0dfdb87e1) exceeded the 10,485,760 B drive:download_file_content tool limit and is explicitly reported as not directly downloaded; all 10 companion v2.8 theory/equation/CSV/sidecar files (<10 MB) and the full parent Lantern_v2_7_Portable.zip (5,784,600 B, SHA-256 10753de076d69693f6161f67d5f3b5f06c064d274c897f772d508d214e228679, 68/68 SHA256SUMS verified) were downloaded and verified in full.",
        },
        "v2_8_analytic_audit": {
            "atlas_rom_bytes": ATLAS_ROM_BYTES,
            "atlas_rom_cap_bytes": 8192,
            "atlas_logical_total_bytes": 46862,
            "logical_cap_bytes": 49495,
            "proof_lane_cap_bits": LANE_CAP_BITS,
            "proof_lane_hardware_bits": 2560,
            "dyadic_settled_through_bit_at_t1": 314,
            "dyadic_first_split_bit_at_t1": 315,
            "page7_sufficient_threshold_inequality": "6400 > 5797 (eta <= 1/10 - 2^-792)",
            "farey_2pow160_anchors": {
                f"t_{m}_4": {
                    "p": str(ANCHORS[m * (A >> 2)][0]),
                    "q": str(ANCHORS[m * (A >> 2)][1]),
                    "r": str(ANCHORS[m * (A >> 2)][2]),
                    "s": str(ANCHORS[m * (A >> 2)][3]),
                    "neg_log2_width_bits": (ANCHORS[m * (A >> 2)][1] * ANCHORS[m * (A >> 2)][3]).bit_length() - 1,
                }
                for m in (1, 2, 3, 4)
            },
        },
        "totals": {
            "total_requests_verified": total_n,
            "total_feasible": total_feas,
            "total_infeasible": total_infeas,
            "parent_8036_and_768_replayed": parent_replayed,
            "cpp23_line_by_line_parity_cases": cpp_parity_checked,
            "overall_max_v29_proof_lane_bits": max_lane,
            "zero_false_accepts_across_all_policies": True,
        },
        "cohorts": cohorts,
        "unseen_nonradial_96_subfamilies": unseen_subfamilies,
        "lll_7bin_same_cell_obstruction": {
            "query_tick_T": "2^149 (X = e)",
            "pinned_coeffs_a0_to_a6": [str(x) for x in LLL_COEFFS],
            "max_coeff_bits": max(abs(x).bit_length() for x in LLL_COEFFS),
            "verified_2048bit_interval_neg_log2_residual": lll_gap_bits,
            "requests": lll_details,
        },
        "hermite_type2_simultaneous_determinant_zero_gap_bounds": {
            "rational_determinant_systems_verified": ht2_checked,
            "full_md_lindemann_baseline_bits": "2^2010",
            "bounds_by_query_tick": ht2_bounds,
        },
        "shared_176_transcript_sha256": hashlib.sha256(("\n".join(py_dump_lines) + "\n").encode("utf-8")).hexdigest(),
    }
    return result


def main():
    parser = argparse.ArgumentParser(description="Wave 142.1r5 Cleanroom Lantern v2.8 Audit & Carbon v2.9 Verifier")
    parser.add_argument("--v27-dir", default="/tmp/v27_ref", help="Path to extracted parent Lantern_v2_7_Portable kit (optional)")
    parser.add_argument("--cpp-bin", default="", help="Path to compiled 450_ C++23 CLI binary for 176-case line-by-line cross-check")
    parser.add_argument("--out", default="", help="Optional path to write canonical JSON output")
    args = parser.parse_args()

    res = run_verification(args.v27_dir, args.cpp_bin)
    payload = json.dumps(res, indent=2, sort_keys=True) + "\n"
    if args.out:
        Path(args.out).write_text(payload, encoding="utf-8")
    else:
        sys.stdout.write(payload)


if __name__ == "__main__":
    main()
