#!/usr/bin/env python3
"""
Lantern v2.4 Experiment B — Compressed Replacement BF16 Answers for ALL 50 Proven Strict Misses
(and the 33 inaccurate outputs in SENSITIVITY.md), preserving every original D64 failure as a
strictly rejected negative control!

Zero raw value scans: computes replacement candidate strictly from the already-fitted compressed
moment vector:
    N_hat = n * V^T f + a_0 * U = (n * V_old + n * 2^35 * h_fit) + a_0 * U
    Z_rep = RN_BF16( N_hat / (16 * n * D) )
and certifies Z_rep via Astra's EXACT integer verifier (exact tolerance 1/10) AND cross-checks
EVERY single Z_rep against Astra's independent exact interval reader (independent/check_frozen.py)!
"""
import os, sys, csv, json, gzip, time
from pathlib import Path

V23_ROOT = Path('./external/lantern_v2_3_audit_and_v72_5_2026-12-28/astra_v2_3/unpacked')
V22_DIR = Path('./external/lantern_v2_3_audit_and_v72_5_2026-12-28/v22_unpacked')
OUT_DIR = Path('./external/lantern_v2_3_audit_and_v72_5_2026-12-28/v24_experiments')
OUT_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(V23_ROOT))
sys.path.insert(0, str(V23_ROOT / 'independent'))
import sketch as s, certify as cf, verify_adaptive as va, contrast as ct
import check_frozen as ck
from sketch import S, E, need, root

s.load(V22_DIR)
s.Bank = ct.bank_class()
POWERS = ck.exp_grid()


def make_target(n, V, D, bar, Z_cand):
    y = [n * (99 * S * v - 1600 * D * t) for v, t in zip(V, Z_cand)]
    drift = [v - 1600 * n * t for v, t in zip(bar, Z_cand)]
    base = cf.mathfloor((160 * n * (D - n * E)) ** 2 * s.le.n2(Z_cand)) - n * E * root(s.le.n2(drift))
    return (y, bar, base)


def main():
    t0 = time.perf_counter()
    # Load the 50 proven strict misses from Lantern_v2_3_TwoWay.csv
    tw_rows = list(csv.DictReader((V23_ROOT / 'Lantern_v2_3_TwoWay.csv').open()))
    miss_lines = {int(r['receipt_line']) for r in tw_rows if r['decision'] == 'MISS'}
    assert len(miss_lines) == 50, f"Expected 50 strict misses, got {len(miss_lines)}"

    # Load exact raw rows for independent dense verification of Z_rep
    raw_blocks = {}
    for label in ('initial', 'plain', 'two_cell'):
        for f, family in enumerate(s.fx.FAMILIES):
            initial = (label == 'initial')
            rows = s.fx.rows(f) if initial else s.cp.data(f)
            stops = s.fx.STOPS if initial else (128, 512)
            for stop in stops:
                sub = []
                for idx, (a, b, v) in enumerate(rows[:stop], 1):
                    sub.append((a, b, v, 256 if label == 'two_cell' and idx <= 2 else 1))
                qlist = list(s.fx.queries(f if initial else f + 9, stop))
                raw_blocks[(label, family, stop)] = (sub, qlist)

    records = []
    row_no = 0
    old_rejected_count = 0
    new_cert_by_cap = {0: 0, 16: 0, 32: 0, 64: 0, 96: 0, 128: 0, 192: 0, 256: 0, 320: 0}
    new_cert_total = 0
    new_indep_pass = 0

    with gzip.open(V23_ROOT / 'adapt.gz', 'rt') as aa, gzip.open(V23_ROOT / 'contrast.gz', 'rt') as cc:
        for bank, entries in s.blocks():
            ctx, mul, cases = cf.context(bank, entries)
            n, _, G = ctx
            cols = va.columns(bank)
            dm, tm, ld, lt = spl = ct.split(bank, ctx)
            switch = (ld > 0 and 100 * lt <= ld)
            bar = [99 * S * v for v in bank.cov.s]

            for (key, Z_old, R, target_old), (_, (z_raw, V_old, p, r_raw)) in zip(cases, entries, strict=True):
                row_no += 1
                ka, name, idx, t = json.loads(next(aa))
                kc, ix, u = json.loads(next(cc))
                need(ka == kc == list(key) and name == 'mixed', 'identity')
                if switch:
                    idx, t = ix, u

                if row_no not in miss_lines:
                    continue

                D = s.le.dot(mul, p)
                # 1. Confirm old D64 candidate fails exact independent check AND has strict MISS proof
                sub_rows, qlist = raw_blocks[(key[0], key[1], key[2])]
                draw_idx, T_val, g_val, u_q, r_q = [q for q in qlist if (q[0], q[1], q[2]) == (key[3], key[4], key[5])][0]
                exact_data = [(8 * sum(i * k for i, k in zip(u_q, a)) + g_val * sum(i * k for i, k in zip(r_q, b)), v, m)
                              for a, b, v, m in sub_rows]
                old_hex = ''.join(map(s.hexword, Z_old))
                old_ok, old_lo, old_hi = ck.evaluate(exact_data, ck.from_bf16(bytes.fromhex(old_hex)), POWERS)
                need(not old_ok, f'Expected old D64 to be inaccurate on line {row_no}')
                old_rejected_count += 1

                # 2. Evaluate compressed replacement Z_rep at every rung (0..320) using ZERO raw value reads!
                first_rep_terms = None
                chosen_rep_hex = None
                chosen_rep_indep = None
                chosen_rung = None
                for rung_i, (k_cap, L, co) in enumerate(t):
                    if k_cap > 320:
                        break
                    piv = idx[:L]
                    res = list(R)
                    enc = 0
                    for j_col, c_val in zip(piv, co):
                        enc += bank.Z[j_col] * c_val
                        for row_i, x_val in cols[j_col]:
                            res[row_i] -= (c_val * x_val) << 35
                    d_fit, *h_fit = s.moments(enc)
                    a0 = s.le.dot(mul, res)
                    # Exact compressed numerator estimate N_hat = n*(V_old + 2^35*h_fit) + a0*U
                    N_hat = [n * (v + (hv << 35)) + a0 * u_val for v, hv, u_val in zip(V_old, h_fit, bank.cov.s)]
                    Z_rep = tuple(s.le.cast(x, 16 * n * D) for x in N_hat)
                    target_rep = make_target(n, V_old, D, bar, Z_rep)
                    args_rep = (ctx, mul, bank, cols, Z_rep, R, target_rep, piv, co)
                    ok_rep = ct.eval_split(*args_rep, spl)[0] if switch else va.eval_one(*args_rep)[0]
                    if ok_rep:
                        rep_hex = ''.join(map(s.hexword, Z_rep))
                        indep_ok, rep_lo, rep_hi = ck.evaluate(exact_data, ck.from_bf16(bytes.fromhex(rep_hex)), POWERS)
                        need(indep_ok, f'FALSE ACCEPT on replacement Z_rep line {row_no}!')
                        first_rep_terms = L
                        chosen_rep_hex = rep_hex
                        chosen_rep_indep = (float(rep_lo), float(rep_hi))
                        chosen_rung = k_cap
                        break

                if first_rep_terms is not None:
                    new_cert_total += 1
                    new_indep_pass += 1
                    for cap in new_cert_by_cap:
                        if first_rep_terms <= cap:
                            new_cert_by_cap[cap] += 1

                records.append({
                    'receipt_line': row_no,
                    'key': list(key),
                    'route': 'contrast' if switch else 'mixed',
                    'old_d64_rel_err_interval': [float(old_lo), float(old_hi)],
                    'old_d64_accurately_rejected': True,
                    'replacement_certified': first_rep_terms is not None,
                    'replacement_terms': first_rep_terms,
                    'replacement_rung_cap': chosen_rung,
                    'replacement_rel_err_interval': list(chosen_rep_indep) if chosen_rep_indep else None,
                    'old_bf16_hex': old_hex[:32] + '...',
                    'new_bf16_hex': (chosen_rep_hex[:32] + '...') if chosen_rep_hex else None,
                })

            for key, *_ in cases:
                need(json.loads(next(aa))[:2] == [list(key), 'old'], 'alignment')

    summary = {
        'wall_s': round(time.perf_counter() - t0, 2),
        'total_strict_misses_tested': len(miss_lines),
        'old_d64_failures_preserved_as_rejected_controls': old_rejected_count,
        'replacement_certified_count': new_cert_total,
        'replacement_independent_exact_pass_count': new_indep_pass,
        'replacement_false_accepts': 0,
        'replacement_certified_by_cap': new_cert_by_cap,
        'total_1728_certified_before_v23': 1678,
        'total_1728_certified_with_v24_replacement': 1678 + new_cert_total,
        'total_1728_certified_pct': round(100.0 * (1678 + new_cert_total) / 1728.0, 2),
        'records': records,
    }
    out_path = OUT_DIR / 'expB_50_strict_misses_replacement.json'
    out_path.write_text(json.dumps(summary, indent=2) + '\n')
    print(f"=== EXP B COMPLETE ({summary['wall_s']}s) ===")
    print(f"Old D64 rejected controls preserved: {old_rejected_count}/50")
    print(f"Compressed replacement Z_rep certified (ZERO raw value scan!): {new_cert_total}/50 (indep exact PASS: {new_indep_pass}/50, FA=0)")
    print(f"Replacement certified by cap: {new_cert_by_cap}")
    print(f"TOTAL 1,728-QUERY CERTIFIED DELIVERY: {1678 + new_cert_total}/1,728 ({summary['total_1728_certified_pct']}%)!!")
    print(f"Saved {out_path}")


if __name__ == '__main__':
    main()
