#!/usr/bin/env python3
"""
Lantern v2.4 Experiment A — Controlled Order-Independent Pairing & Dictionary Ablation
on Astra's 288-query SENSITIVITY.md cohort (seeds 23301..23304, perms 23401..23404)
+ Negative Control (zero value cancellation).

Directly executes Astra's SENSITIVITY.md & NEXT.md Item 3 controlled protocol:
  - Strictly enforces 128-term ceiling (no 512-row fallback counts as a 128-term pass!)
  - Also records full ladder (0, 64, 128, 192, 256, 320)
  - 2x2 factorial ablation:
      (1) v2.3 baseline: adjacent (2k,2k+1) pairing + first-occurrence cross-products
      (2) Vary pairing ONLY (fixed v2.3 dictionary):
            - Global canonical order-independent pairing (best of antipodal ||v_a+v_b||^2 vs similarity ||v_a-v_b||^2)
            - Window-64 streaming order-independent pairing
      (3) Vary dictionary ONLY (fixed adjacent pairing):
            - Order-independent top-64 co-occurrence mass dictionary
      (4) v2.4 Full Order-Independent: Global canonical pairing + top-64 mass dictionary
          (verifies 100% permutation invariance: Shuffled == Original at EVERY cap!)
      (5) Negative Control: 72-query zero-cancellation stream (V_i in [1,16]^64, no antipodal pairs)
  - Verifies EVERY delivered BF16 vector against Astra's independent exact interval checker
    (independent/check_frozen.py) with exact tolerance 1/10.
  - Reports wall-clock ms, pair comparisons, and key visits separately from proof coverage.
"""
import os, sys, time, json, math, random, collections
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[k] = '1'
from pathlib import Path
from itertools import combinations
import numpy as np
from scipy.sparse import csr_matrix

V23_ROOT = Path('./external/lantern_v2_3_audit_and_v72_5_2026-12-28/astra_v2_3/unpacked')
V22_DIR = Path('./external/lantern_v2_3_audit_and_v72_5_2026-12-28/v22_unpacked')
OUT_DIR = Path('./external/lantern_v2_3_audit_and_v72_5_2026-12-28/v24_experiments')
OUT_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(V23_ROOT))
sys.path.insert(0, str(V23_ROOT / 'independent'))
import sketch as s, certify as cf, verify_adaptive as va, contrast as ct, adaptive as ad
import check_frozen as ck
from sketch import S, E, need, root

s.load(V22_DIR)
POWERS = ck.exp_grid()
CAPS = (0, 64, 128, 192, 256, 320)


def canonical_order(rows):
    """Return permutation indices sorting rows strictly by unordered multiset content."""
    return sorted(range(len(rows)), key=lambda i: (rows[i][2], rows[i][0], rows[i][1]))


def greedy_pair_indices(V_mat, mode='antipodal'):
    """
    Deterministic greedy closest-pair matching on exact integer vectors V_mat (m x 64).
    Input order MUST already be canonicalized for global permutation invariance.
    mode='antipodal' minimizes ||v_i + v_j||_2^2 (crushes G_+ = sum-mode!).
    mode='similar'   minimizes ||v_i - v_j||_2^2 (crushes G_- = diff-mode!).
    Returns list of (i, j) disjoint pairs covering all even m rows, plus comparison count.
    """
    m = len(V_mat)
    assert m % 2 == 0
    V = np.asarray(V_mat, dtype=np.int64)
    n2 = np.sum(V * V, axis=1)
    gram = V @ V.T
    if mode == 'antipodal':
        dist2 = n2[:, None] + n2[None, :] + 2 * gram
    else:
        dist2 = n2[:, None] + n2[None, :] - 2 * gram
    np.fill_diagonal(dist2, np.iinfo(np.int64).max)

    # Sort all upper-triangle pairs by (dist2, i, j) for exact deterministic greedy matching!
    iu, ju = np.triu_indices(m, k=1)
    dvals = dist2[iu, ju]
    # Lexicographic sort: primary=dvals, secondary=iu, tertiary=ju (already sorted by iu,ju!)
    order = np.argsort(dvals, kind='mergesort')
    used = np.zeros(m, dtype=bool)
    pairs = []
    for idx in order:
        i = int(iu[idx])
        j = int(ju[idx])
        if not used[i] and not used[j]:
            used[i] = True
            used[j] = True
            pairs.append((i, j))
            if len(pairs) == m // 2:
                break
    return pairs, int(m * (m - 1) // 2)


def make_pairs_for_rule(rows, rule):
    """
    Returns (pairs_in_row_indices, mode_chosen, pair_comparisons, wall_ms).
    For 'adjacent': pairs (0,1), (2,3), ... in arrival order.
    For 'global_oi': canonically sort rows, try antipodal & similar matching, pick smaller min(tr_+, tr_-).
    For 'window64_oi': partition arrival stream into 64-row windows and run canonical antipodal matching inside each window.
    """
    t0 = time.perf_counter()
    n = len(rows)
    if rule == 'adjacent':
        pairs = [(2 * k, 2 * k + 1) for k in range(n // 2)]
        return pairs, 'adjacent', 0, (time.perf_counter() - t0) * 1000.0

    if rule == 'global_oi':
        canon = canonical_order(rows)
        V_canon = [rows[idx][2] for idx in canon]
        p_anti, c1 = greedy_pair_indices(V_canon, 'antipodal')
        p_sim, c2 = greedy_pair_indices(V_canon, 'similar')
        # Compute exact trace of sum-mode (anti) vs diff-mode (sim)
        V_arr = np.asarray(V_canon, dtype=np.int64)
        tr_sum_anti = sum(int(np.sum((V_arr[i] + V_arr[j]) ** 2)) for i, j in p_anti)
        tr_diff_sim = sum(int(np.sum((V_arr[i] - V_arr[j]) ** 2)) for i, j in p_sim)
        if tr_sum_anti <= tr_diff_sim:
            pairs = [(canon[i], canon[j]) for i, j in p_anti]
            chosen = 'global_antipodal'
        else:
            pairs = [(canon[i], canon[j]) for i, j in p_sim]
            chosen = 'global_similar'
        return pairs, chosen, c1 + c2, (time.perf_counter() - t0) * 1000.0

    if rule == 'window64_oi':
        pairs = []
        comps = 0
        W = 64
        for start in range(0, n, W):
            chunk = rows[start:start + W]
            canon = canonical_order(chunk)
            V_c = [chunk[idx][2] for idx in canon]
            p_anti, c1 = greedy_pair_indices(V_c, 'antipodal')
            comps += c1
            for i, j in p_anti:
                pairs.append((start + canon[i], start + canon[j]))
        return pairs, 'window64_antipodal', comps, (time.perf_counter() - t0) * 1000.0

    raise ValueError(rule)


def build_bank_and_split(rows, pairing_rule, dict_rule):
    """
    Build exact integer Bank with configurable dictionary rule ('first_occ' or 'top64_mass')
    and configurable pairing rule ('adjacent', 'global_oi', 'window64_oi').
    Returns (bank, pairs, pair_info, dict_ms).
    """
    t0 = time.perf_counter()
    bank = s.Bank()
    if dict_rule == 'top64_mass':
        # 100% order-independent dictionary: top-64 co-occurring (i,k) by total |b_i * b_k|
        mass = collections.Counter()
        for a, b, v in rows:
            nz = [i for i, x in enumerate(b) if x]
            for i, k in combinations(nz, 2):
                mass[(i, k)] += abs(b[i] * b[k])
        top64 = sorted(mass.keys(), key=lambda p: (-mass[p], p[0], p[1]))[:64]
        for idx, p in enumerate(top64):
            bank.slots[p] = idx
            bank.Z.append(0)
        # Only canonicalize row insertion order when pairing_rule is ALSO order-independent!
        # That way Arm 3 (adjacent pairing + top64_mass dict) cleanly varies ONLY the dictionary!
        row_order = canonical_order(rows) if pairing_rule != 'adjacent' else list(range(len(rows)))
        for idx in row_order:
            a, b, v = rows[idx]
            # Lock slots so bank.append doesn't mutate slots
            need(len(a) == 3 and max(map(abs, a)) <= 8 and len(b) == 61 and sum(map(abs, b)) <= 4, 'key')
            bank.hist[a, b] = bank.hist.get((a, b), 0) + 1
            vpack = (s.le.pack(v) - (s.le.n2(v) << (65 * s.le.LANE)))
            for ci, t in s.addr(a, b, bank.slots).items():
                bank.Z[ci] += vpack * t
            bank.cov.append(v)
        # Re-map rows order to bank.hist order for pairing
        hist_rows = [rows[idx] for idx in row_order]
    else:
        for a, b, v in rows:
            bank.append(a, b, v, 1)
        hist_rows = list(rows)
    dict_ms = (time.perf_counter() - t0) * 1000.0

    pairs, pair_mode, pair_comps, pair_ms = make_pairs_for_rule(hist_rows, pairing_rule)

    # Compute exact integer D = sum (v_a - v_b)(v_a - v_b)^T over chosen disjoint pairs
    # Notice: Pi_+ + Pi_- = I and Pi_+ Pi_- = 0 hold IDENTICALLY for ANY disjoint pairing!
    D_mat = [[0] * (i + 1) for i in range(64)]
    for ia, ib in pairs:
        va_vec = hist_rows[ia][2]
        vb_vec = hist_rows[ib][2]
        d = [x - y for x, y in zip(va_vec, vb_vec)]
        for i, t in enumerate(d):
            if t:
                row = D_mat[i]
                for j in range(i + 1):
                    row[j] += t * d[j]

    return bank, pairs, D_mat, {
        'pair_mode': pair_mode,
        'pair_comps': pair_comps,
        'pair_ms': pair_ms,
        'dict_ms': dict_ms,
    }


def eval_split_general(ctx, mul, st, cols, Z, R, target, piv, co, spl, pairs):
    """
    Exact integer verifier for arbitrary disjoint pairing `pairs` (Pi_+ + Pi_- = I, Pi_+ Pi_- = 0).
    Supports BOTH sum-mode small (Lambda(T) << Lambda(D)) AND diff-mode small (Lambda(D) << Lambda(T))!
    """
    base = va.eval_one(ctx, mul, st, cols, Z, R, target, piv, co)
    n = ctx[0]
    D_s, T_s, LD, LT = spl
    res = list(R)
    enc = 0
    for j, w in zip(piv, co):
        enc += st.Z[j] * w
        for idx, x in cols[j]:
            res[idx] -= w * x << 35
    _, *h = s.moments(enc)
    y, bar, rhs = target
    a0 = sum(x * t for x, t in zip(res, mul))
    B = [b + v * a0 + (99 * S * n * w << 35) for b, v, w in zip(y, bar, h)]
    b2 = sum(v * v for v in B)
    # Exact paired difference residual norm^2 over the chosen disjoint pairs!
    d2 = n * sum(mul[ia] * (res[ia] - res[ib]) ** 2 for ia, ib in pairs)
    t2 = 2 * base[-1] - d2
    need(t2 >= 0, 'orthogonal energy split nonnegativity')
    err = root(2 * (n * E) ** 2)
    dm = root(d2) + err
    tm = root(t2) + err
    cross = dm * root(cf.quad(B, D_s)) + tm * root(cf.quad(B, T_s))
    mag = dm * root(LD) + tm * root(LT)
    upper = root(4 * b2 + 4 * 99 * S * cross + (99 * S * mag) ** 2)
    return [int(base[0] or 2 * rhs >= upper), int(2 * rhs >= upper), base[0], max(2 * base[-2], 2 * rhs - upper)]


def run_arm(streams_data, pairing_rule, dict_rule, arm_name, max_cap=320):
    t_arm0 = time.perf_counter()
    summary = collections.defaultdict(collections.Counter)
    per_query = {}
    meta_stats = []

    for seed, label, rows, qs, dense_truth in streams_data:
        bank, pairs, D_raw, pinfo = build_bank_and_split(rows, pairing_rule, dict_rule)
        block = []
        for draw, T, g, u, d in qs:
            if not g:
                p = bank.project(T, u, d)
            block.append(((label, seed, len(rows), draw, T, g), bank.ask(p, g, d)))

        ctx, mul, cases = cf.context(bank, block)
        n, _, G = ctx
        cols = va.columns(bank)
        # Exact split matrices
        D_s = [[x * n for x in row] for row in D_raw]
        T_s = [[2 * x - y for x, y in zip(row, minus)] for row, minus in zip(G, D_s)]
        LD, LT = ct.cap(D_s), ct.cap(T_s)
        spl = (D_s, T_s, LD, LT)

        # Generalized paired routing: use paired fit if EITHER sum-mode OR diff-mode collapses by >=100x!
        use_sum_small = (LD > 0 and 100 * LT <= LD)
        use_diff_small = (LT > 0 and 100 * LD <= LT)
        use_paired = use_sum_small or use_diff_small

        w = np.sqrt(mul)
        F_raw = np.zeros((len(cols), n))
        for i, row in enumerate(cols):
            for j_idx, z_val in row:
                F_raw[i, j_idx] = z_val
        F_w = F_raw * w

        ia_idx = np.array([p[0] for p in pairs], dtype=np.int64)
        ib_idx = np.array([p[1] for p in pairs], dtype=np.int64)

        if use_paired:
            if use_sum_small:
                factor = max(0.001, min(1.0, math.sqrt(LT / max(1, LD))))
                def orient(a):
                    d_part = a[..., ia_idx] - a[..., ib_idx]
                    t_part = (a[..., ia_idx] + a[..., ib_idx]) * factor
                    return np.concatenate((d_part, t_part), axis=-1)
            else:
                factor = max(0.001, min(1.0, math.sqrt(LD / max(1, LT))))
                def orient(a):
                    d_part = (a[..., ia_idx] - a[..., ib_idx]) * factor
                    t_part = a[..., ia_idx] + a[..., ib_idx]
                    return np.concatenate((d_part, t_part), axis=-1)
            F_use = orient(F_w)
        else:
            def orient(a):
                return a
            F_use = F_w.copy()

        sc = 1.0 / np.maximum(np.linalg.norm(F_use, axis=1), 1.0e-80)
        F_use *= sc[:, None]
        X = (F_use, csr_matrix(F_use), sc)

        t_q0 = time.perf_counter()
        for key, Z, R, tar in cases:
            uid = tuple(key[1:])
            z_hex = ''.join(map(s.hexword, Z))
            word_truth, acc = dense_truth[uid]
            need(word_truth == z_hex, f'BF16 mismatch on {arm_name} {key}')

            gs = None
            first = None
            for k in va.levels(n):
                if k > max_cap:
                    break
                if k:
                    if gs is None:
                        gs = ad.Greedy(X, np.ones(n), orient(np.array(R, dtype='float64') * w))
                    piv, weights = gs.fit(k)
                else:
                    piv, weights = [], []
                if use_paired:
                    ok = eval_split_general(ctx, mul, bank, cols, Z, R, tar, piv, weights, spl, pairs)[0]
                else:
                    ok = va.eval_one(ctx, mul, bank, cols, Z, R, tar, piv, weights)[0]
                if ok:
                    need(acc, f'FALSE ACCEPT on {arm_name} {key}!')
                    first = len(piv)
                    break

            r_stat = summary[label]
            r_stat['calls'] += 1
            r_stat['accurate'] += int(acc)
            r_stat['wrong'] += int(not acc)
            r_stat['paired_route'] += int(use_paired)
            r_stat['key_visits'] += n
            for cap in CAPS:
                if cap <= max_cap:
                    r_stat[f'pass_by_{cap}'] += int(first is not None and first <= cap)
            per_query[(label, uid)] = first
        query_ms = (time.perf_counter() - t_q0) * 1000.0
        meta_stats.append({
            'seed': seed, 'label': label, 'LD': LD, 'LT': LT,
            'ratio_LT_over_LD': round(LT / max(1, LD), 6),
            'use_paired': use_paired,
            'pair_mode': pinfo['pair_mode'],
            'pair_comps': pinfo['pair_comps'],
            'pair_ms': round(pinfo['pair_ms'], 2),
            'dict_ms': round(pinfo['dict_ms'], 2),
            'query_72_ms': round(query_ms, 2),
        })

    # Check exact original vs permuted identity where both exist
    exact_order_matches = 0
    exact_order_total = 0
    for (lbl, uid), f_orig in per_query.items():
        if lbl == 'original' and ('permuted', uid) in per_query:
            exact_order_total += 1
            if f_orig == per_query[('permuted', uid)]:
                exact_order_matches += 1

    return {
        'arm': arm_name,
        'pairing_rule': pairing_rule,
        'dict_rule': dict_rule,
        'wall_s': round(time.perf_counter() - t_arm0, 2),
        'exact_orig_vs_perm_term_matches': f'{exact_order_matches}/{exact_order_total}',
        'summary': {k: dict(v) for k, v in summary.items()},
        'streams': meta_stats,
    }


def generate_streams():
    # 1. Exact Astra SENSITIVITY.md 4 streams x 2 orders = 288 paired queries
    streams_sens = []
    for j in range(4):
        s.fx.SEEDS = (0, 0, 23301 + j)
        rows = s.fx.rows(2)
        qs = list(s.fx.queries(230 + j, 512))
        dense_truth = {}
        # Build original bank to get exact D64 BF16 outputs & independent interval verdicts
        st0 = s.Bank()
        for a, b, v in rows:
            st0.append(a, b, v, 1)
        for draw, T, g, u, d in qs:
            if not g:
                p = st0.project(T, u, d)
            Z, *_ = st0.ask(p, g, d)
            z_hex = ''.join(map(s.hexword, Z))
            data = [(8 * sum(i * k for i, k in zip(u, a)) + g * sum(i * k for i, k in zip(d, b)), v, 1) for a, b, v in rows]
            ok = ck.evaluate(data, ck.from_bf16(bytes.fromhex(z_hex)), POWERS)[0]
            dense_truth[(23301 + j, 512, draw, T, g)] = (z_hex, bool(ok))
        for order in ('original', 'permuted'):
            r = list(rows)
            if order == 'permuted':
                random.Random(23401 + j).shuffle(r)
            streams_sens.append((23301 + j, order, r, qs, dense_truth))

    # 2. Harder Negative control: 72-query stream with ZERO antipodal value cancellation
    #    Uses signed random values in [-16, 16]^64 (same norm scale as Astra's signed family,
    #    so D64 produces genuine deferrals + inaccurate outputs, while NO row has an antipodal twin!)
    s.fx.SEEDS = (0, 0, 23399)
    base_rows = s.fx.rows(2)
    rng_nc = random.Random(2339902)
    nc_rows = [(a, b, tuple(rng_nc.choice([-16, -12, -8, -4, 4, 8, 12, 16]) for _ in range(64))) for (a, b, _) in base_rows]
    nc_qs = list(s.fx.queries(239, 512))
    nc_truth = {}
    st_nc = s.Bank()
    for a, b, v in nc_rows:
        st_nc.append(a, b, v, 1)
    for draw, T, g, u, d in nc_qs:
        if not g:
            p = st_nc.project(T, u, d)
        Z, *_ = st_nc.ask(p, g, d)
        z_hex = ''.join(map(s.hexword, Z))
        data = [(8 * sum(i * k for i, k in zip(u, a)) + g * sum(i * k for i, k in zip(d, b)), v, 1) for a, b, v in nc_rows]
        ok = ck.evaluate(data, ck.from_bf16(bytes.fromhex(z_hex)), POWERS)[0]
        nc_truth[(23399, 512, draw, T, g)] = (z_hex, bool(ok))
    nc_perm = list(nc_rows)
    random.Random(23499).shuffle(nc_perm)
    streams_nc = [
        (23399, 'original', nc_rows, nc_qs, nc_truth),
        (23399, 'permuted', nc_perm, nc_qs, nc_truth),
    ]
    return streams_sens, streams_nc


def main():
    print("Generating exact SENSITIVITY.md 288-query cohort + 72-query zero-cancellation negative control...", flush=True)
    streams_sens, streams_nc = generate_streams()
    results = {}

    arms = [
        ('1_v23_baseline_adj_firstocc', 'adjacent', 'first_occ'),
        ('2a_global_oi_pair_fixed_dict', 'global_oi', 'first_occ'),
        ('2b_win64_oi_pair_fixed_dict', 'window64_oi', 'first_occ'),
        ('3_fixed_adj_pair_oi_top64_dict', 'adjacent', 'top64_mass'),
        ('4_v24_full_oi_global_top64', 'global_oi', 'top64_mass'),
    ]
    for name, pr, dr in arms:
        res = run_arm(streams_sens, pr, dr, name, max_cap=320)
        results[name] = res
        o = res['summary']['original']
        p = res['summary']['permuted']
        print(f"[{name}] ({res['wall_s']}s) exact_match={res['exact_orig_vs_perm_term_matches']} | "
              f"ORIG: p0={o['pass_by_0']} p64={o['pass_by_64']} p128={o['pass_by_128']} p320={o['pass_by_320']}/{o['accurate']} (pair={o['paired_route']}) | "
              f"SHUF: p0={p['pass_by_0']} p64={p['pass_by_64']} p128={p['pass_by_128']} p320={p['pass_by_320']}/{p['accurate']} (pair={p['paired_route']})",
              flush=True)

    # Run negative control with v2.4 full OI
    nc_res = run_arm(streams_nc, 'global_oi', 'top64_mass', '5_neg_control_no_cancel_v24_oi', max_cap=320)
    results['5_neg_control_no_cancel_v24_oi'] = nc_res
    o = nc_res['summary']['original']
    p = nc_res['summary']['permuted']
    print(f"[NEG_CONTROL] ({nc_res['wall_s']}s) exact_match={nc_res['exact_orig_vs_perm_term_matches']} | "
          f"ORIG: p0={o['pass_by_0']} p128={o['pass_by_128']} p320={o['pass_by_320']}/{o['accurate']} (wrong={o['wrong']}, pair={o['paired_route']}) | "
          f"SHUF: p0={p['pass_by_0']} p128={p['pass_by_128']} p320={p['pass_by_320']}/{p['accurate']} (wrong={p['wrong']}, pair={p['paired_route']})",
          flush=True)

    out_path = OUT_DIR / 'expA_order_independent_ablation.json'
    out_path.write_text(json.dumps(results, indent=2) + '\n')
    print(f"Saved {out_path}")


if __name__ == '__main__':
    main()
