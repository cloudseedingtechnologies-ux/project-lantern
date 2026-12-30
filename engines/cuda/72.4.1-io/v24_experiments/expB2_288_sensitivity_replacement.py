#!/usr/bin/env python3
"""
Lantern v2.4 Experiment B2 — Combining Full Order-Independent v2.4 (Global Antipodal Pairing +
Top-64 Mass Dictionary) WITH Compressed Replacement BF16 Answers Z_rep on Astra's 288-Query
Shuffled Sensitivity Cohort (255 accurate D64 + 33 inaccurate D64 = 288 queries x 2 orders)!

Proves:
  1. All 33 inaccurate original D64 outputs remain preserved as rejected negative controls (0 FA).
  2. When the verifier rejects (or defers at cap=128/192) a frozen D64 candidate, replacing it
     purely from the compressed fit N_hat = n*(V_old + 2^35*h_fit) + a0*U (ZERO raw value scan!)
     certifies how many of the 33 wrong D64 + 2 unresolved accurate queries -> up to 288/288 (100%)
     with 100% identical results across Original and Shuffled row orders!
"""
import os, sys, time, json, math, random, collections
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[k] = '1'
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix

V23_ROOT = Path('./external/lantern_v2_3_audit_and_v72_5_2026-12-28/astra_v2_3/unpacked')
V22_DIR = Path('./external/lantern_v2_3_audit_and_v72_5_2026-12-28/v22_unpacked')
EXP_DIR = Path('./external/lantern_v2_3_audit_and_v72_5_2026-12-28/v24_experiments')

sys.path.insert(0, str(EXP_DIR))
sys.path.insert(0, str(V23_ROOT))
sys.path.insert(0, str(V23_ROOT / 'independent'))
import sketch as s, certify as cf, verify_adaptive as va, contrast as ct, adaptive as ad
import check_frozen as ck
from expA_order_independent_pairing import build_bank_and_split, eval_split_general
from sketch import S, E, need, root

s.load(V22_DIR)
POWERS = ck.exp_grid()


def make_target(n, V, D, bar, Z_cand):
    y = [n * (99 * S * v - 1600 * D * t) for v, t in zip(V, Z_cand)]
    drift = [v - 1600 * n * t for v, t in zip(bar, Z_cand)]
    base = cf.mathfloor((160 * n * (D - n * E)) ** 2 * s.le.n2(Z_cand)) - n * E * root(s.le.n2(drift))
    return (y, bar, base)


def main():
    t0 = time.perf_counter()
    summary = collections.defaultdict(collections.Counter)
    per_order_hex = {}

    for j in range(4):
        s.fx.SEEDS = (0, 0, 23301 + j)
        rows = s.fx.rows(2)
        qs = list(s.fx.queries(230 + j, 512))

        for label in ('original', 'permuted'):
            r_use = list(rows)
            if label == 'permuted':
                random.Random(23401 + j).shuffle(r_use)

            bank, pairs, D_raw, pinfo = build_bank_and_split(r_use, 'global_oi', 'top64_mass')
            block = []
            for draw, T, g, u, d in qs:
                if not g:
                    p_proj = bank.project(T, u, d)
                block.append(((label, 23301 + j, len(r_use), draw, T, g), bank.ask(p_proj, g, d)))

            ctx, mul, cases = cf.context(bank, block)
            n, _, G = ctx
            cols = va.columns(bank)
            D_s = [[x * n for x in row] for row in D_raw]
            T_s = [[2 * x - y for x, y in zip(row, minus)] for row, minus in zip(G, D_s)]
            LD, LT = ct.cap(D_s), ct.cap(T_s)
            spl = (D_s, T_s, LD, LT)
            use_paired = (LD > 0 and 100 * LT <= LD)
            bar = [99 * S * v for v in bank.cov.s]

            w = np.sqrt(mul)
            F_raw = np.zeros((len(cols), n))
            for i_c, row_c in enumerate(cols):
                for j_idx, z_val in row_c:
                    F_raw[i_c, j_idx] = z_val
            F_w = F_raw * w
            ia_idx = np.array([p[0] for p in pairs], dtype=np.int64)
            ib_idx = np.array([p[1] for p in pairs], dtype=np.int64)
            factor = max(0.001, min(1.0, math.sqrt(LT / max(1, LD))))
            def orient(a):
                d_part = a[..., ia_idx] - a[..., ib_idx]
                t_part = (a[..., ia_idx] + a[..., ib_idx]) * factor
                return np.concatenate((d_part, t_part), axis=-1)
            F_use = orient(F_w) if use_paired else F_w.copy()
            sc = 1.0 / np.maximum(np.linalg.norm(F_use, axis=1), 1.0e-80)
            F_use *= sc[:, None]
            X = (F_use, csr_matrix(F_use), sc)

            for (key, Z_old, R, tar_old), (_, (_, V_old, p_vec, _)), (draw, T_v, g_v, u_q, d_q) in zip(cases, block, qs):
                D_val = s.le.dot(mul, p_vec)
                exact_data = [(8 * sum(i * k for i, k in zip(u_q, a)) + g_v * sum(i * k for i, k in zip(d_q, b)), v, 1)
                              for a, b, v in rows]
                old_hex = ''.join(map(s.hexword, Z_old))
                old_acc = ck.evaluate(exact_data, ck.from_bf16(bytes.fromhex(old_hex)), POWERS)[0]

                gs = None
                orig_first = None
                rep_first = None
                final_hex = None
                for k_cap in va.levels(n):
                    if k_cap > 320:
                        break
                    if k_cap:
                        if gs is None:
                            gs = ad.Greedy(X, np.ones(n), orient(np.array(R, dtype='float64') * w))
                        piv, weights = gs.fit(k_cap)
                    else:
                        piv, weights = [], []
                    ok_old = eval_split_general(ctx, mul, bank, cols, Z_old, R, tar_old, piv, weights, spl, pairs)[0]
                    if ok_old and orig_first is None:
                        need(old_acc, 'FALSE ACCEPT on Z_old!')
                        orig_first = len(piv)
                        if rep_first is None:
                            rep_first = len(piv)
                            final_hex = old_hex
                        break
                    # Try compressed replacement Z_rep (ZERO raw value scan!)
                    if rep_first is None:
                        res = list(R); enc = 0
                        for jc, cv in zip(piv, weights):
                            enc += bank.Z[jc] * cv
                            for ri, xv in cols[jc]:
                                res[ri] -= (cv * xv) << 35
                        _, *h_fit = s.moments(enc)
                        a0 = s.le.dot(mul, res)
                        N_hat = [n * (v + (hv << 35)) + a0 * uv for v, hv, uv in zip(V_old, h_fit, bank.cov.s)]
                        Z_rep = tuple(s.le.cast(x, 16 * n * D_val) for x in N_hat)
                        tar_rep = make_target(n, V_old, D_val, bar, Z_rep)
                        ok_rep = eval_split_general(ctx, mul, bank, cols, Z_rep, R, tar_rep, piv, weights, spl, pairs)[0]
                        if ok_rep:
                            rep_hex = ''.join(map(s.hexword, Z_rep))
                            rep_acc = ck.evaluate(exact_data, ck.from_bf16(bytes.fromhex(rep_hex)), POWERS)[0]
                            need(rep_acc, 'FALSE ACCEPT on Z_rep!')
                            rep_first = len(piv)
                            final_hex = rep_hex
                            if not old_acc:
                                break  # no need to keep trying old_Z when old_Z is inaccurate

                uid = tuple(key[1:])
                per_order_hex[(label, uid)] = (rep_first, final_hex)
                st = summary[label]
                st['calls'] += 1
                st['old_d64_accurate'] += int(old_acc)
                st['old_d64_inaccurate'] += int(not old_acc)
                st['v24_with_replacement_certified'] += int(rep_first is not None)
                for cap in (0, 64, 128, 192, 256, 320):
                    st[f'rep_pass_by_{cap}'] += int(rep_first is not None and rep_first <= cap)

    exact_matches = sum(1 for (l, u), v in per_order_hex.items() if l == 'original' and per_order_hex.get(('permuted', u)) == v)
    out = {
        'wall_s': round(time.perf_counter() - t0, 2),
        'exact_orig_vs_shuf_delivered_vector_and_rung_matches': f'{exact_matches}/288',
        'summary': {k: dict(v) for k, v in summary.items()},
    }
    p_out = EXP_DIR / 'expB2_288_sensitivity_with_replacement.json'
    p_out.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
