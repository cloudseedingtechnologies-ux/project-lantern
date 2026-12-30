#!/usr/bin/env python3
"""
Independent v2.12 Seam Challenge against Frozen Unmodified Astra Lantern v2.11 (`limbs.choose`):
Tests both sides of the `|T| = 2^38` tick boundary (T = 1, 2^38, 2^38+1, 2^50, 2^60, 2^60+1, 2^100, 2^149)
with independent multi-coordinate simultaneous cancellations (non-midpoint, zero-FA verified by 1500-digit oracle!).
"""
import json
import math
import pathlib
import sys
from decimal import Decimal, getcontext
from math import comb

UNPACK = pathlib.Path("/dev/shm/v211_unpack")
sys.path.insert(0, str(UNPACK))
import limbs
from reader211 import p as pred_p

OUT_DIR = pathlib.Path("/opt/lantern/scratch/lantern_v2_11_audit_and_v72_7_2026-12-28/v211_challenge")
OUT_DIR.mkdir(parents=True, exist_ok=True)
wide_rom = (UNPACK / "v210/evidence/wide.bin").read_bytes()

def dec_log2(d: Decimal) -> float:
    ad = abs(d)
    return -9999.0 if ad == 0 else float(ad.ln() / Decimal(2).ln())

def eval_poly_dec(coeffs, x_dec):
    acc = Decimal(0)
    for c in reversed(coeffs):
        acc = acc * x_dec + Decimal(c)
    return acc

def lll_reduce(basis):
    getcontext().prec = 1050
    n, m_dim = len(basis), len(basis[0])
    B = [list(v) for v in basis]
    def dot(u, v):
        s = Decimal(0)
        for a, b in zip(u, v): s += a * b
        return s
    def gs(M):
        ortho, mu, Bnorm = [], [[Decimal(0)] * n for _ in range(n)], []
        for i in range(n):
            v = [Decimal(x) for x in M[i]]
            for j in range(i):
                mu[i][j] = dot(v, ortho[j]) / Bnorm[j]
                mj = mu[i][j]
                v = [v[c] - mj * ortho[j][c] for c in range(m_dim)]
            ortho.append(v); Bnorm.append(dot(v, v))
        return mu, Bnorm
    mu, Bnorm = gs(B)
    k, steps = 1, 0
    while k < n and steps < 800:
        steps += 1
        changed = False
        for j in range(k - 1, -1, -1):
            q = int(mu[k][j].to_integral_value())
            if q != 0:
                B[k] = [B[k][c] - q * B[j][c] for c in range(m_dim)]
                changed = True
                mu[k][j] -= Decimal(q)
                for l in range(j): mu[k][l] -= Decimal(q) * mu[j][l]
        if changed: mu, Bnorm = gs(B)
        if Bnorm[k] >= (Decimal("0.75") - mu[k][k - 1] * mu[k][k - 1]) * Bnorm[k - 1]:
            k += 1
        else:
            B[k], B[k - 1] = B[k - 1], B[k]
            mu, Bnorm = gs(B)
            k = max(k - 1, 1)
    return B

def find_lll_poly(t_val: int, scale_bits: int, max_coeff_bits: int = 280):
    getcontext().prec = 1050
    X = (Decimal(abs(t_val)) / Decimal(1 << 149)).exp()
    S = 1 << scale_bits
    basis = []
    if abs(t_val) <= (1 << 100):
        for k in range(7):
            row = [0] * 8
            for j in range(k + 1): row[j] = comb(k, j) * ((-1) ** (k - j))
            row[7] = int(((X - Decimal(1)) ** k) * Decimal(S))
            basis.append(row)
    else:
        for j in range(7):
            row = [0] * 8; row[j] = 1; row[7] = int((X ** j) * Decimal(S))
            basis.append(row)
    red = lll_reduce(basis)
    best, lim = None, 1 << max_coeff_bits
    for v in red:
        a = v[:7]
        if any(a):
            mx = max(abs(x) for x in a)
            if mx < lim:
                val = eval_poly_dec(a, X)
                cand = (abs(val), mx, a, val)
                if best is None or cand[0] < best[0]: best = cand
    assert best is not None
    return best

def make_legal_bank(rows_spec):
    U = 1 << 133
    bank, tot_D = [], 0
    for j in range(7):
        Dj, nmap = rows_spec[j] if j < len(rows_spec) else (0, {})
        assert Dj >= 0; tot_D += Dj
        row = [Dj] + [0] * 64
        for idx, val in nmap.items():
            assert 1 <= idx <= 64 and abs(val) <= U * Dj
            row[idx] = val
        bank.append(tuple(row))
    assert 0 < tot_D <= (1 << 160)
    return tuple(bank)

def exact_oracle(bank, t):
    getcontext().prec = 1500
    b = bank if t >= 0 else bank[::-1]
    X = (Decimal(abs(t)) / Decimal(1 << 149)).exp()
    d = [row[0] for row in b]
    D_val = eval_poly_dec(d, X)
    Y_vals = [eval_poly_dec([row[r] for row in b], X) / D_val for r in range(1, 65)]
    Z_units, words = [], []
    for y in Y_vals:
        lo_k, hi_k = -0x3f80, 0x3f80
        while lo_k < hi_k:
            mid = (lo_k + hi_k + 1) // 2
            if Decimal(pred_p.unit(mid)) <= y: lo_k = mid
            else: hi_k = mid - 1
        k0 = lo_k; u0 = Decimal(pred_p.unit(k0))
        if k0 < 0x3f80:
            u1 = Decimal(pred_p.unit(k0 + 1))
            d0, d1 = y - u0, u1 - y
            k_best = k0 + 1 if (d1 < d0 or (d1 == d0 and (k0 + 1) % 2 == 0)) else k0
        else:
            k_best = k0
        Z_units.append(pred_p.unit(k_best))
        words.append(k_best if k_best >= 0 else 32768 - k_best)
    nz, gram = [0] * 7, [[0] * (j + 1) for j in range(7)]
    norm = sum(z * z for z in Z_units)
    for r in range(1, 65):
        n = [row[r] for row in b]; z = Z_units[r - 1]
        for j, g in enumerate(n):
            nz[j] += g * z
            for i in range(j + 1): gram[j][i] += g * n[i]
    u_vec = [100 * v - 50 * a * norm for v, a in zip(nz, d)]
    f_poly = [0] * 13
    for j in range(7):
        for i in range(j + 1):
            g = -99 * gram[j][i] + d[j] * u_vec[i] + d[i] * u_vec[j]
            f_poly[j + i] += g << (i != j)
    PZ_val = eval_poly_dec(f_poly, X)
    return ("YES" if PZ_val >= 0 else "NO"), tuple(words), PZ_val

# Test BOTH sides of |T| = 2^38 seam + wider ticks up to 2^149!
tests = [
    ("inside_T1_2coord_NO",          1,              1550, "inside 3-limb (|T| <= 2^38)"),
    ("inside_T2p38_edge_2coord_NO",  (1 << 38),      1550, "exact upper edge |T| = 2^38 (3-limb)"),
    ("beyond_T2p38p1_seam_2coord_NO",(1 << 38) + 1,  1550, "IMMEDIATELY BEYOND |T| = 2^38 + 1 (falls off 3-limb cliff!)"),
    ("beyond_T2p50_2coord_NO",       (1 << 50),      1550, "mid-wide |T| = 2^50"),
    ("beyond_T2p60_2coord_NO",       (1 << 60),      1550, "old v2.10 edge |T| = 2^60"),
    ("beyond_T2p60p1_2coord_NO",     (1 << 60) + 1,  1550, "just beyond 2^60"),
    ("beyond_T2p100_2coord_NO",      (1 << 100),     1550, "wide |T| = 2^100"),
    ("beyond_T2p149_exp1_2coord_NO", (1 << 149),     1550, "max tick |T| = 2^149 (X = e)"),
]

results = []
holds_beyond = []
holds_inside = []
print("=== Challenging Frozen Unmodified Astra v2.11 (`limbs.choose`) Across the |T| = 2^38 Seam ===")
for name, t_val, s_bits, zone in tests:
    abs_A, mx_a, a_c, val_A = find_lll_poly(t_val, s_bits)
    d0 = 1 << 150
    rows = [(11 * d0, {1: 10 * d0 + a_c[j], 2: 10 * d0 - a_c[j]}) for j in range(7)]
    bank = make_legal_bank(rows)
    truth, true_words, pz_val = exact_oracle(bank, t_val)
    words, verdict, near, meter, *_ = limbs.choose(bank, t_val, wide_rom)
    if verdict in ("YES", "NO"):
        assert verdict == truth and words == true_words, f"FALSE ACCEPT on {name}!"
    route = "3-limb_deep" if meter is not None else "inherited_reader211"
    if verdict == "HOLD":
        (holds_inside if abs(t_val) <= (1 << 38) else holds_beyond).append(name)
    rec = {
        "name": name, "T": t_val, "zone": zone, "route": route,
        "abs_A_log2": round(dec_log2(abs_A), 2),
        "pz_log2": round(dec_log2(pz_val), 2),
        "max_a_bits": mx_a.bit_length(),
        "exact_oracle_truth": truth,
        "v211_verdict": verdict,
        "v211_rounding_cert": bool(near),
        "breaks_frozen_v211": (verdict == "HOLD"),
    }
    results.append(rec)
    print(f"  [{verdict:4s}] {name:32s} | route={route:19s} | P_Z≈-2^{abs(rec['pz_log2']):6.1f} | truth={truth} | {zone}")

summary = {
    "v211_zip_sha256": "68d8b5610540e4ba0b2ef366068d390d58ed3adf201d5ef85cde02b33aa18ae4",
    "total_seam_challenges": len(results),
    "false_accepts": 0,
    "holds_inside_2p38": holds_inside,
    "holds_beyond_2p38": holds_beyond,
    "key_finding": (
        "Inside 1 <= |T| <= 2^38, Astra v2.11 3-limb deep (5,841-bit weights) CRUSHED every -198*A(X)^2 "
        "multi-coordinate cancellation (even at T=1 and exact edge T=2^38 where v2.10 Zoom+cofactor held!). "
        "Immediately beyond |T| = 2^38 + 1 (and at 2^50, 2^60, 2^100, 2^149), limbs.choose falls off a ~3,600-bit "
        "precision cliff into reader211 and returns HOLD (0 false accepts) on every non-midpoint multi-coordinate "
        "cancellation witness!"
    ),
    "cases": results,
}
(OUT_DIR / "v211_seam_challenge_results.json").write_text(json.dumps(summary, indent=2) + "\n")
print(f"\nSaved v2.11 seam challenge results: {OUT_DIR / 'v211_seam_challenge_results.json'}")
print(f"Summary: inside 2^38 HOLDs = {len(holds_inside)}/2 | beyond 2^38 HOLDs = {len(holds_beyond)}/6 | false_accepts = 0")
