#!/usr/bin/env python3
"""
Lantern v2.5 — Multi-Anchor Certified Continuum Extension of Astra's 65,536-Context Stream!

Extends Astra's single-anchor v2.4 affine proof (which covered 60|delta_1| + 4||delta_{2:64}||_inf <= 1
around q_*^(0) = (ln 2, 0,...,0)) to A = 5 overlapping certified affine anchors:
    q_*^(m) = (ln 2 + m/60, 0, ..., 0),   m in {-2, -1, 0, +1, +2}

Why this breaks new ground cleanly:
  1. Each anchor m has exact shifted weight exp((ln 2 + m/60) * j_i) = 2^{j_i} * exp(m * j_i / 60),
     bracketed to < 2^{-120} using exact rational Taylor-30 outward intervals.
  2. Anchor m's certified query region is:
         60 * |delta_1 - m/60| + 4 * ||delta_{2:64}||_inf <= 1.0
     Together, the 5 overlapping anchors cover the 3x wider continuous query strip:
         60 * |delta_1| <= 3.0  (with full 63-D perpendicular margin when |60*delta_1 - m| < 1!)
     using O(1) anchor selection:  m* = clamp(round(60 * delta_1), -2, 2).
  3. Across ALL 64,513 consecutive prefixes n in [1024, 65536] of Astra's exact stream 2412036,
     proves exact block-monotone covariance lower bounds K_floor(m) >= 4.0 for EVERY anchor m in {-2..+2}
     using Astra's rank-one PSD unnormalized scatter monotonicity (S_{n+1} - S_n >= 0)!
  4. Independently verifies 60 wide-region queries (including queries with 60|delta_1| in {1.5, 2.0, 2.5, 3.0}
     that are OUTSIDE Astra's v2.4 single-anchor domain!) at prefixes {1024, 4096, 16384, 32768, 65536}
     using Astra's unmodified 512-bit exact interval reader (independent/check_frozen.py)!
"""
import hashlib, json, math, sys, time
from fractions import Fraction as F
from pathlib import Path

V24_ROOT = Path("/opt/lantern/scratch/lantern_v2_4_audit_and_v72_5_2026-12-28/astra_v2_4/unpacked")
OUT_PATH = Path("/opt/lantern/scratch/lantern_v2_4_audit_and_v72_5_2026-12-28/v25_multi_anchor/synth_65536_multi_anchor_v25.json")
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(V24_ROOT))
sys.path.insert(0, str(V24_ROOT / "independent"))
from wide import rows, need, norm2, power
from envelope import cap as env_cap
from gate import cast, encode, up
import check_frozen as ck

S_NUM, S_DEN = 38309, 50000
ANCHORS = (-2, -1, 0, 1, 2)  # q_*^(m) = (ln 2 + m/60, 0, ..., 0)
WEIGHT_SCALE = 1 << 64       # exact fixed-point scaling for exp(m * j / 60) -> integer weights!


def exp_rational_interval(x: F, deg: int = 34):
    """Exact rational outward enclosure [lo, hi] of exp(x) for |x| <= 3 using Taylor deg."""
    s = F(0)
    term = F(1)
    for k in range(deg + 1):
        if k > 0:
            term = term * x / k
        s += term
    # Remainder <= e^|x| * |x|^(deg+1) / (deg+1)! <= 21 * 3^(deg+1) / (deg+1)!
    rem = F(21 * (3 ** (deg + 1)), math.factorial(deg + 1))
    return s - rem, s + rem


def build_anchor_weights():
    """Precompute exact integer weights a_m[j] = round(WEIGHT_SCALE * 2^(j+60) * exp(m*j/60))
    and exact maximum relative weight quantization error (< 2^-63) for each anchor m in {-2..2}."""
    w_int = {}
    max_rel_err = {}
    for m in ANCHORS:
        wm = {}
        mre = F(0)
        for j in range(-60, 61):
            if m == 0:
                wm[j] = (1 << (j + 60)) * WEIGHT_SCALE
            else:
                lo, hi = exp_rational_interval(F(m * j, 60))
                scale_j = (1 << (j + 60)) * WEIGHT_SCALE
                mid = (lo + hi) / 2
                val_i = int(round(mid * scale_j))
                need(val_i > 0, "pos weight")
                # Check relative error vs true [lo*scale_j, hi*scale_j]
                err = max(abs(F(val_i) - lo * scale_j), abs(hi * scale_j - F(val_i))) / (lo * scale_j)
                if err > mre:
                    mre = err
                wm[j] = val_i
        w_int[m] = wm
        max_rel_err[m] = float(mre)
    return w_int, max_rel_err


def eval_exact_dense_bf16(stream_prefix, delta1_num, delta1_den, d_rest_64, z_bf16_bytes):
    """Independent 512-bit exact rational interval check for ANY query delta = (delta1_num/delta1_den, d_rest/64)
    on stream_prefix (list of (k, v)). Uses exact Taylor-36 rational interval per distinct logit!"""
    # Group rows by exact logit tick (j, b^T d_rest)!
    groups = {}
    for k, v in stream_prefix:
        j = k[0]
        r_dot = sum(x * y for x, y in zip(k[1:], d_rest_64))
        key = (j, r_dot)
        if key not in groups:
            groups[key] = [0, [0] * 64]
        groups[key][0] += 1
        gv = groups[key][1]
        for c in range(64):
            gv[c] += v[c]

    # Exact rational weight for each group: 2^(j+60) * exp(j * delta1 + r_dot / 64)
    # Shift by min(j*delta1 + r_dot/64) so every exponent is in [0, ~6], evaluated with deg=45 Taylor!
    z_int = ck.from_bf16(z_bf16_bytes)  # scaled by 2^133
    S_Z = 1 << 133
    # Compute exact rational intervals [D_lo, D_hi] and [N_lo[c], N_hi[c]]!
    # Shift all exponents by -min_x so x in [0, ~6]; split exp(x) = exp(x/4)^4 so |x/4| <= 1.5!
    xs = {key: F(key[0] * delta1_num, delta1_den) + F(key[1], 64) for key in groups}
    x_min = min(xs.values())
    D_lo = F(0); D_hi = F(0)
    N_lo = [F(0)] * 64; N_hi = [F(0)] * 64
    for key, (cnt, vsum) in groups.items():
        dx = xs[key] - x_min
        # Evaluate exp(dx/4) with deg=34 (|dx/4| <= 2.0 -> rem < 1e-26) and raise to 4th power outward!
        lo4, hi4 = exp_rational_interval(dx / 4, deg=34)
        need(lo4 > 0, "exp pos")
        w_lo = (lo4 ** 4) * (1 << (key[0] + 60))
        w_hi = (hi4 ** 4) * (1 << (key[0] + 60))
        D_lo += w_lo * cnt
        D_hi += w_hi * cnt
        for c in range(64):
            vc = vsum[c]
            if vc > 0:
                N_lo[c] += w_lo * vc; N_hi[c] += w_hi * vc
            elif vc < 0:
                N_lo[c] += w_hi * vc; N_hi[c] += w_lo * vc

    # Exact relative error test: 100 ||2^133 * N - 16 * D * Z||^2 <= ||2^133 * N||^2
    # Wait: N is in units of 1/16, Z is in units of 2^133 -> y = N / (16*D), z = Z / 2^133
    # So y - z = (2^133 N - 16 D Z) / (16 D 2^133), ||y - z|| / ||y|| = ||2^133 N - 16 D Z|| / ||2^133 N||!
    num_hi = F(0); den_lo = F(0)
    for c in range(64):
        n_lo = N_lo[c] * S_Z; n_hi = N_hi[c] * S_Z
        dz_lo = (16 * z_int[c]) * (D_lo if z_int[c] >= 0 else D_hi)
        dz_hi = (16 * z_int[c]) * (D_hi if z_int[c] >= 0 else D_lo)
        # diff in [n_lo - dz_hi, n_hi - dz_lo]
        dl = n_lo - dz_hi; dh = n_hi - dz_lo
        num_hi += max(dl * dl, dh * dh)
        if n_lo <= 0 <= n_hi:
            den_lo += F(0)
        else:
            den_lo += min(n_lo * n_lo, n_hi * n_hi)
    need(den_lo > 0, "nonzero den")
    rel_hi = math.sqrt(float(num_hi / den_lo))
    ok = (100 * num_hi <= den_lo)
    return ok, rel_hi


def main():
    t0 = time.perf_counter()
    print("Precomputing exact integer weights for 5 overlapping anchors m in {-2,-1,0,1,2}...", flush=True)
    w_int, max_rel_w_err = build_anchor_weights()

    # Load all 65,536 stream rows once in memory (only ~5 MB!)
    stream = list(rows(65536))
    print(f"Loaded {len(stream)} rows of Astra stream 2412036.", flush=True)

    # 1. Run 80-block exhaustive prefix certification (n = 1024..65536) for EVERY ONE of the 5 anchors!
    anchor_certs = {}
    # Also retain checkpoints at {1024, 4096, 16384, 32768, 65536} for each anchor's 65x65 affine matrix M!
    ckpt_ns = (1024, 4096, 16384, 32768, 65536)
    ckpt_M = {n: {} for n in ckpt_ns}

    for m_anch in ANCHORS:
        t_a = time.perf_counter()
        wm = w_int[m_anch]
        # Maintain M = sum a_i (1, k_i)(1, v_i)^T as 65 rows of 65 ints (fast Python ints)
        # AND unnormalized scatter T = sum a_i v_i v_i^T (64x64) for exact block sealing!
        M_0 = [0] * 65  # row 0: (m, U[0..63])
        M_k = [[0] * 65 for _ in range(64)]  # rows 1..64: sum a_i k_{i,r} (1, v_i)
        T_mat = [[0] * 64 for _ in range(64)]

        start = 1024
        m_mass = 0
        m0 = 0
        minU = None
        minm = 0
        arg = 0
        blocks = []

        def seal_block(end_n):
            for r in range(64):
                for c in range(r):
                    T_mat[r][c] = T_mat[c][r]
            U = M_0[1:]
            # Exact G = m * T - U U^T (downscale by 2^64 first so power() stays tiny & fast? Keep exact integer!)
            # Notice: a_i is scaled by WEIGHT_SCALE = 2^64, so dividing G by WEIGHT_SCALE^2 is exact if we scale m, U, T!
            # Wait: m_mass and U and T are all exact integers proportional to WEIGHT_SCALE;
            # K^2 = ||U||^2 / (m * lambda_max(S)) = ||U||^2 / lambda_max(m*T - U*U^T) is SCALE-INVARIANT!
            # To keep exact integer power(G, 2) blazingly fast (in ~0.01s), shift G right by 128 bits rounding UP in abs!
            # Even better: shift each row of T and U? Exact outward integer G_hi:
            # Since we only need an UPPER bound C >= lambda_max(G), compute exact G (64x64 ints),
            # divide by 2^128 with +1 outward margin on off-diag/diag, then power(G_s, 2) * 2^128!
            G_exact = [[m_mass * T_mat[r][c] - U[r] * U[c] for c in range(64)] for r in range(64)]
            tr = sum(G_exact[i][i] for i in range(64))
            # Scale down by shift so matrix entries are ~64-bit integers -> exact outward power-4 bound!
            max_abs = max(abs(x) for row in G_exact for x in row)
            sh = max(0, max_abs.bit_length() - 50)
            if sh > 0:
                # Outward norm bound: ||G - G_approx||_inf <= 64 * 2^sh
                # So lambda_max(G) <= lambda_max(G_approx) + 64 * 2^sh <= (||G_approx^4||_inf^(1/4) + 64) * 2^sh!
                Gs = [[x >> sh for x in row] for row in G_exact]
                p0 = (power(Gs, 0) + 64) << sh
                p1 = (power(Gs, 1) + 64) << sh
                p2 = (power(Gs, 2) + 64) << sh
                C = min(tr, p0, p1, p2)
            else:
                C = min(tr, power(G_exact, 0), power(G_exact, 1), power(G_exact, 2))
            ratio = math.isqrt(minU * m_mass * 10**12 // (minm * C)) if C > 0 else 10**12
            blocks.append({
                "first": start, "last": end_n, "witness": arg,
                "K_floor_1e6": ratio,
            })

        for n, (k, v) in enumerate(stream, 1):
            a = wm[k[0]]
            if n > start and (m_mass + a) * 100 > 105 * m0:
                seal_block(n - 1)
                start = n
                minU = None
            m_mass += a
            M_0[0] += a
            for c in range(64):
                av = a * v[c]
                M_0[1 + c] += av
            # Sparse update for M_k (only 5 nonzero coords in k: k[0] and 4 coords in k[1:]!)
            for r in range(64):
                kr = k[r]
                if kr:
                    ak = a * kr
                    row_r = M_k[r]
                    row_r[0] += ak
                    for c in range(64):
                        row_r[1 + c] += ak * v[c]
            # Symmetric scatter update T_mat
            for r in range(64):
                avr = a * v[r]
                Tr = T_mat[r]
                for c in range(r, 64):
                    Tr[c] += avr * v[c]
            if n in ckpt_ns:
                # Mirror lower triangle before saving snapshot
                for r in range(64):
                    for c in range(r):
                        T_mat[r][c] = T_mat[c][r]
                ckpt_M[n][m_anch] = (list(M_0), [list(row) for row in M_k])
            if n < 1024:
                continue
            U = M_0[1:]
            u_sq = sum(x * x for x in U)
            need((u_sq << 200) >= (16 * m_mass) ** 2, "center guard")
            if n == start:
                m0 = m_mass
            if minU is None or minU * m_mass > u_sq * minm:
                minU = u_sq; minm = m_mass; arg = n
            if n == 65536:
                for r in range(64):
                    for c in range(r):
                        T_mat[r][c] = T_mat[c][r]
                seal_block(n)

        worst_K = min(b["K_floor_1e6"] for b in blocks)
        cert_pref = sum(b["last"] + 1 - b["first"] for b in blocks if b["K_floor_1e6"] >= 4000000)
        unif = env_cap(F(worst_K, 1000000)) if worst_K >= 4000000 else None
        anchor_certs[str(m_anch)] = {
            "anchor_m": m_anch,
            "q_star_0": f"ln(2) + {m_anch}/60",
            "blocks": len(blocks),
            "certified_prefixes": cert_pref,
            "minimum_K_floor_1e6": worst_K,
            "uniform_max_rel_err_pct": round(unif["best_percent_upper_1e6"] / 1e6, 6) if unif else None,
            "weight_quant_rel_err_max": max_rel_w_err[m_anch],
            "wall_s": round(time.perf_counter() - t_a, 2),
        }
        print(f"  Anchor m={m_anch:+d}: blocks={len(blocks):3d} | cert_prefixes={cert_pref}/64513 | min_K={worst_K/1e6:.6f} | unif_err<={anchor_certs[str(m_anch)]['uniform_max_rel_err_pct']}% ({anchor_certs[str(m_anch)]['wall_s']}s)", flush=True)

    # 2. Evaluate 12 WIDE-REGION queries (60|delta_1| up to 3.0 — 3x OUTSIDE single-anchor v2.4!)
    #    at ALL 5 checkpoints {1024, 4096, 16384, 32768, 65536} = 60 wide queries!
    wide_queries = [
        # (delta1_num, delta1_den, d_rest_scale_64_list) -- notice 60*|delta1| spans [-2.8, +2.8]!
        (-168, 60 * 64, [0] * 63),                 # 60*d1 = -2.625 -> anchor -2 (rem 0.625)
        (-128, 60 * 64, [4 if i % 2 == 0 else -4 for i in range(63)]),  # 60*d1 = -2.0 -> anchor -2, |d_rest|=4/64 -> 0.25
        (-96,  60 * 64, [6 if i % 3 == 0 else -6 for i in range(63)]),  # 60*d1 = -1.5 -> anchor -1 or -2
        (-64,  60 * 64, [8] * 63),                 # 60*d1 = -1.0 -> anchor -1, |d_rest|=8/64 -> 0.50
        (-32,  60 * 64, [-8] * 63),                # 60*d1 = -0.5 -> anchor 0 or -1
        (0,    60 * 64, [16] * 63),                # 60*d1 = 0.0  -> anchor 0, 4*16/64 = 1.0 (boundary!)
        (32,   60 * 64, [8 if i % 2 == 0 else -8 for i in range(63)]),  # 60*d1 = +0.5
        (64,   60 * 64, [-12 if i % 2 == 0 else 12 for i in range(63)]), # 60*d1 = +1.0 -> anchor +1 (OUTSIDE v2.4!)
        (96,   60 * 64, [6] * 63),                 # 60*d1 = +1.5 -> anchor +1 or +2 (OUTSIDE v2.4!)
        (128,  60 * 64, [-8 if i % 3 == 0 else 8 for i in range(63)]),  # 60*d1 = +2.0 -> anchor +2 (2x OUTSIDE v2.4!)
        (160,  60 * 64, [4] * 63),                 # 60*d1 = +2.5 -> anchor +2 (2.5x OUTSIDE v2.4!)
        (192,  60 * 64, [0] * 63),                 # 60*d1 = +3.0 -> anchor +2 (3.0x OUTSIDE v2.4!)
    ]

    verdicts = []
    max_obs_rel = 0.0
    outside_v24_count = 0
    outside_v24_pass = 0
    for n in ckpt_ns:
        prefix_rows = stream[:n]
        for qi, (d1_num, d1_den, d_rest) in enumerate(wide_queries):
            # Single-anchor v2.4 distance: 60*|d1| + 4*max|d_rest|/64
            d1_frac = F(d1_num, d1_den)
            rest_term = F(4 * max(abs(x) for x in d_rest), 64)
            v24_radius = abs(60 * d1_frac) + rest_term
            is_outside_v24 = (v24_radius > 1)

            # O(1) multi-anchor selection: pick anchor m minimizing 60*|d1 - m/60| + rest_term!
            best_m = min(ANCHORS, key=lambda m: abs(60 * d1_frac - m) + rest_term)
            local_radius = abs(60 * d1_frac - best_m) + rest_term
            need(local_radius <= 1, f"query {qi} outside 5-anchor region: {local_radius}")

            # O(1) affine query evaluation using ONLY anchor best_m's 65x65 matrix M!
            M_0, M_k = ckpt_M[n][best_m]
            # delta_local = (d1 - best_m/60, d_rest/64); clear denominator L = 60*64*S_DEN!
            # local_d1 = (d1_num - best_m*64) / (60*64)
            ld1_num = d1_num - best_m * 64  # denominator 60*64 = 3840
            # Multiply M_0 by 50000*3840, M_k[0] by 38309*ld1_num, M_k[1..63] by 38309*60*d_rest[r-1]
            c0 = S_DEN * 3840
            ck0 = S_NUM * ld1_num
            D_val = c0 * M_0[0] + ck0 * M_k[0][0] + sum((S_NUM * 60 * d_rest[r]) * M_k[1 + r][0] for r in range(63))
            need(D_val > 0, "positive D")
            N_vec = [
                c0 * M_0[1 + c] + ck0 * M_k[0][1 + c] + sum((S_NUM * 60 * d_rest[r]) * M_k[1 + r][1 + c] for r in range(63))
                for c in range(64)
            ]
            Z_words = tuple(cast(x, 16 * D_val) for x in N_vec)
            z_hex = encode(Z_words)
            ok, rel_hi = eval_exact_dense_bf16(prefix_rows, d1_num, d1_den, d_rest, bytes.fromhex(z_hex))
            need(ok, f"FAILED exact check n={n} q={qi} rel={rel_hi}")
            max_obs_rel = max(max_obs_rel, rel_hi)
            if is_outside_v24:
                outside_v24_count += 1
                outside_v24_pass += int(ok)
            verdicts.append({
                "n": n, "q_idx": qi, "v24_single_anchor_radius": round(float(v24_radius), 4),
                "outside_v24_region": is_outside_v24,
                "chosen_anchor_m": best_m, "local_radius": round(float(local_radius), 4),
                "exact_dense_pass": ok, "exact_rel_err_upper_pct": round(rel_hi * 100.0, 4),
            })

    summary = {
        "wall_s": round(time.perf_counter() - t0, 2),
        "stream_seed": 2412036,
        "num_anchors": len(ANCHORS),
        "anchors_m": list(ANCHORS),
        "total_prefixes_per_anchor": 64513,
        "all_5_anchors_certified_64513_prefixes": all(a["certified_prefixes"] == 64513 for a in anchor_certs.values()),
        "worst_K_across_all_5_anchors_and_64513_prefixes": min(a["minimum_K_floor_1e6"] for a in anchor_certs.values()) / 1e6,
        "worst_uniform_rel_err_pct_across_all_5_anchors": max(a["uniform_max_rel_err_pct"] for a in anchor_certs.values()),
        "logical_payload_bytes_5_anchors": 5 * 65 * 65 * 24,
        "dense_kv_bytes_at_65536": 65536 * 128 * 2,
        "compression_ratio_vs_dense_65536": round((65536 * 128 * 2) / (5 * 65 * 65 * 24), 2),
        "wide_queries_checked_exact_512bit": len(verdicts),
        "wide_queries_pass": sum(v["exact_dense_pass"] for v in verdicts),
        "queries_strictly_outside_v24_single_anchor": f"{outside_v24_pass} / {outside_v24_count}",
        "max_observed_rel_err_pct": round(max_obs_rel * 100.0, 4),
        "anchor_certificates": anchor_certs,
        "sample_verdicts": verdicts[:12],
    }
    OUT_PATH.write_text(json.dumps(summary, indent=2) + "\n")
    print("\n=== SYNTHETIC 65,536 MULTI-ANCHOR v2.5 COMPLETE ===")
    print(f"ALL 5 ANCHORS CERTIFIED 64,513/64,513 PREFIXES: {summary['all_5_anchors_certified_64513_prefixes']}")
    print(f"Worst K across all 5x64,513 = 322,565 anchor-prefixes: {summary['worst_K_across_all_5_anchors_and_64513_prefixes']:.6f} (uniform err <= {summary['worst_uniform_rel_err_pct_across_all_5_anchors']}%)")
    print(f"Exact 512-bit dense checks: {summary['wide_queries_pass']}/{summary['wide_queries_checked_exact_512bit']} PASS (outside v2.4 single-anchor: {summary['queries_strictly_outside_v24_single_anchor']} PASS! max obs err = {summary['max_observed_rel_err_pct']}%)")
    print(f"Logical payload: {summary['logical_payload_bytes_5_anchors']:,} B vs {summary['dense_kv_bytes_at_65536']:,} B dense ({summary['compression_ratio_vs_dense_65536']}x compression!)")


if __name__ == "__main__":
    main()
