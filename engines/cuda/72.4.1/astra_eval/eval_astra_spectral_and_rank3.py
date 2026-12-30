#!/usr/bin/env python3
"""
Empirical Evaluation of Astra's New Formula Sheet (media_1798431332803_50a71818.jpg)
Across All 44 Authentic Real-LLM RKV1 Files (626 Heads, 64,992 Cold Head-Pages):

1. Block 3 — Spectral Operator Norm Bound:
   G = n * sum(v_i v_i^T) - (sum v_i)(sum v_i)^T
   Lambda = min(tr(G), ||G^8||_inf^(1/8))
   op_norm_v = sqrt(Lambda / n)  >=  ||V_P - 1 * c_v^T||_op!
   Compare:
     - r_v (L_inf spread: max_j ||V_j - c_v||_2)
     - sqrt_n_sigma_v (Frobenius / V72.4 Cauchy-Schwarz: sqrt(tr(G)/n))
     - op_norm_v_G8 (Astra Block 3 spectral upper bound: sqrt(||G^8||_inf^(1/8)/n))
     - true_sigma_max (exact top singular value of centered V_P)
   AND measure the EXACT real-LLM skip-rate & Stage-0 instant-skip gain of replacing
   sqrt_n_sigma_v -> op_norm_v_G8 (0 extra bytes, 0 extra GPU FLOPs!) inside V72.4!

2. Blocks 2, 4, 5 — Rank-3 + 61-D L1-Residual Key Decomposition:
   Measure top-3 SVD energy fraction, actual T = max |x^T a_i|, residual max |d^T b_i|,
   and effective h = ||d||_inf * max ||b_i||_1 / 4 across real Qwen2.5-0.5B & SmolLM2-360M
   KV caches (both full-sequence global summary AND per-128-token page!).
"""
import glob, json, math, os, struct, time
import numpy as np

RKV_DIR = "./external/lantern_v72_3_2026-12-28/real_kv_capture/rkv_files"
OUT_JSON = "./external/lantern_v72_4_1_referee_audit_2026-12-28/astra_eval/astra_626head_eval.json"

def load_rkv1(path):
    with open(path, "rb") as f:
        magic = f.read(4)
        assert magic == b"RKV1"
        T, Hq, Hkv, D, layer, sink, cp = struct.unpack("<7I", f.read(28))
        Q = (np.frombuffer(f.read(Hq * D * 2), dtype=np.uint16).astype(np.uint32) << 16).view(np.float32).reshape(Hq, D)
        K = (np.frombuffer(f.read(Hkv * T * D * 2), dtype=np.uint16).astype(np.uint32) << 16).view(np.float32).reshape(Hkv, T, D)
        V = (np.frombuffer(f.read(Hkv * T * D * 2), dtype=np.uint16).astype(np.uint32) << 16).view(np.float32).reshape(Hkv, T, D)
    return T, Hq, Hkv, D, layer, sink, cp, Q, K, V

def mat_inf_norm_pow8_eig_bound(G):
    """Exact upper bound ||G^8||_inf^(1/8) >= lambda_max(G) for PSD G (64x64).
    Uses scaled repeated squaring G -> G^2 -> G^4 -> G^8 to prevent FP64 overflow!
    """
    tr = float(np.trace(G))
    if tr <= 0.0 or not math.isfinite(tr):
        return 0.0
    # Scale by s = max_row_sum(G) so ||G_s||_inf == 1.0 (zero overflow/underflow!)
    s = float(np.max(np.sum(np.abs(G), axis=1)))
    if s <= 0.0:
        return 0.0
    Gs = G / s
    G2 = Gs @ Gs
    G4 = G2 @ G2
    G8 = G4 @ G4
    n8 = float(np.max(np.sum(np.abs(G8), axis=1)))
    # Add tiny outward safety factor for FP64 matmul rounding (1 + 1e-10)
    lam_g8 = s * (n8 ** 0.125) * (1.0 + 1e-10)
    return min(tr * (1.0 + 1e-12), lam_g8)

def ogd_cert_ok(D_bar, N_bar, r_ball, E_D, H_om, cv_om, z):
    zn = float(np.linalg.norm(z))
    if zn <= 0.0 or D_bar <= 0.0:
        return False
    H_sum = float(np.sum(H_om))
    if D_bar - H_sum - E_D <= 1e-20:
        return False
    u = z / zn
    tau = 10.0 * zn
    A = 99.0 * N_bar - 100.0 * D_bar * z
    uA = float(np.dot(u, A))
    pA = float(np.linalg.norm(A - uA * u))
    if len(H_om) > 0:
        mask = H_om > 0.0
        if np.any(mask):
            Hm = H_om[mask]
            ag = 99.0 * cv_om[mask] - 100.0 * z[None, :]
            ug = ag @ u
            pg = np.linalg.norm(ag - ug[:, None] * u[None, :], axis=1)
            R_perp = pA + float(np.sum(Hm * pg))
            Bp = uA + E_D * abs(100.0 * zn + tau) + float(np.sum(Hm * np.abs(ug - tau)))
            Bm = -uA + E_D * abs(100.0 * zn - tau) + float(np.sum(Hm * np.abs(ug + tau)))
        else:
            R_perp = pA
            Bp = uA + E_D * abs(100.0 * zn + tau)
            Bm = -uA + E_D * abs(100.0 * zn - tau)
    else:
        R_perp = pA
        Bp = uA + E_D * abs(100.0 * zn + tau)
        Bm = -uA + E_D * abs(100.0 * zn - tau)
    K = 99.0 * r_ball + 0.5 * (Bp + Bm) + math.hypot(0.5 * (Bp - Bm), R_perp)
    return K <= tau * D_bar

def quant_bf16(v):
    f32 = v.astype(np.float32)
    u = f32.view(np.uint32)
    lsb = (u >> 16) & 1
    u = (u + np.uint32(0x7FFF) + lsb) & np.uint32(0xFFFF0000)
    return u.view(np.float32).astype(np.float64)

def main():
    t0 = time.time()
    files = sorted(glob.glob(os.path.join(RKV_DIR, "*.rkv")))
    assert len(files) == 44

    ratios_rv_op = []
    ratios_frob_op = []
    ratios_g8_true = []
    ratios_rv_frob = []

    # Compare V72.4 (Dual C2+Frob) vs V72.4.1 (Dual C2+Spectral_G8) on ALL 626 real heads!
    tot_h = 0
    tot_cp = 0
    tot_pk = 0
    frob_s0 = spec_s0 = 0
    frob_sk_cp = spec_sk_cp = 0
    frob_sk_pk = spec_sk_pk = 0
    frob_sv = spec_sv = 0
    frob_max_rel = spec_max_rel = 0.0
    b_strictly_tighter_pages = 0
    b_total_head_pages = 0

    # Rank-3 + 61-D L1-Residual Key Geometry (Astra Blocks 2, 4, 5)
    r3_energy_global = []
    r8_energy_global = []
    r16_energy_global = []
    T_max_global = []
    delta_max_global = []
    h_eff_global = []
    c_val_global_ok = 0

    r3_energy_page = []
    T_max_page = []
    delta_max_page = []
    h_eff_page = []
    page_c_ok = 0
    page_checked = 0

    per_file = []

    for fi, fp in enumerate(files):
        fname = os.path.basename(fp)
        T, Hq, Hkv, D, layer, sink, cp_hdr, Q, K, V = load_rkv1(fp)
        S = min(4, T)
        P_all = (T - S) // 128
        P_cold = (P_all - 1) if P_all >= 2 else P_all
        rem_hot = (T - S) - P_cold * 128
        gqa = Hq // Hkv

        # --- PART A: Seal pages & compute exact r_v, Frobenius (sqrt_n_sigma_v), Spectral G8, True sigma_max ---
        k_min = np.empty((Hkv, P_cold, D), dtype=np.float64)
        k_step = np.empty((Hkv, P_cold, D), dtype=np.float64)
        k_eps = np.empty((Hkv, P_cold, D), dtype=np.float64)
        k_q8 = np.empty((Hkv, P_cold, 128, D), dtype=np.float64)
        c_v = np.empty((Hkv, P_cold, D), dtype=np.float64)
        r_v = np.empty((Hkv, P_cold), dtype=np.float64)
        frob_v = np.empty((Hkv, P_cold), dtype=np.float64)
        spec_v = np.empty((Hkv, P_cold), dtype=np.float64)
        del_v = np.empty((Hkv, P_cold), dtype=np.float64)

        for hk in range(Hkv):
            # Global Rank-3 SVD on all cold keys of this KV head (sampled if T=32K? No, 64x64 Gram K^T K is exact & 0.2ms!)
            Kc_all = K[hk, S:S + P_cold * 128].astype(np.float64)
            Km_all = Kc_all - Kc_all.mean(axis=0, keepdims=True)
            Gk = Km_all.T @ Km_all
            evals, evecs = np.linalg.eigh(Gk)
            idx_desc = np.argsort(evals)[::-1]
            evals = np.maximum(evals[idx_desc], 0.0)
            U = evecs[:, idx_desc]  # [64, 64]
            tot_e = float(np.sum(evals))
            if tot_e > 0:
                r3_energy_global.append(float(np.sum(evals[:3]) / tot_e))
                r8_energy_global.append(float(np.sum(evals[:8]) / tot_e))
                r16_energy_global.append(float(np.sum(evals[:16]) / tot_e))
            U3 = U[:, :3]
            U61 = U[:, 3:]
            A_all = Km_all @ U3     # [N, 3]
            B_all = Km_all @ U61    # [N, 61]
            b_l1_max = float(np.max(np.sum(np.abs(B_all), axis=1)))

            for g in range(gqa):
                h = hk * gqa + g
                q64 = Q[h].astype(np.float64)
                x3 = U3.T @ q64
                d61 = U61.T @ q64
                t_g = A_all @ x3
                del_g = B_all @ d61
                T_g = float(np.max(np.abs(t_g)))
                D_g = float(np.max(np.abs(del_g)))
                # Astra normalization: ||b_i||_1 <= 4 => rescale b' = 4 * b / b_l1_max, d' = (b_l1_max/4) * d => h = ||d'||_inf!
                h_g = float(np.max(np.abs(d61))) * (b_l1_max / 4.0)
                T_max_global.append(T_g)
                delta_max_global.append(D_g)
                h_eff_global.append(h_g)
                if T_g <= 2.0 and h_g <= 0.125:
                    c_val_global_ok += 1

            for p in range(P_cold):
                t_start = S + p * 128
                Kp = K[hk, t_start:t_start + 128].astype(np.float64)
                Vp = V[hk, t_start:t_start + 128].astype(np.float64)

                # Shadow8-K seal
                mn = Kp.min(axis=0).astype(np.float32).astype(np.float64)
                mx = Kp.max(axis=0)
                st = ((mx - mn) / 255.0).astype(np.float32).astype(np.float64)
                q8 = np.where(st > 0.0, np.clip(np.rint((Kp - mn) / np.where(st > 0, st, 1.0)), 0, 255), 0.0)
                eps = np.max(np.abs(Kp - (mn + q8 * st)), axis=0) * (1.0 + 1e-12)
                k_min[hk, p] = mn; k_step[hk, p] = st; k_eps[hk, p] = eps; k_q8[hk, p] = q8

                # Value centroid & exact Gram matrix G = 128 * V^T V - (sum V)(sum V)^T = 128 * Vc^T Vc
                cv_f32 = Vp.mean(axis=0).astype(np.float32).astype(np.float64)
                c_v[hk, p] = cv_f32
                Vc = Vp - cv_f32[None, :]  # [128, 64]
                d_norms = np.linalg.norm(Vc, axis=1)
                rv = float(np.max(d_norms)) * (1.0 + 1e-12)
                dv = float(np.linalg.norm(Vc.mean(axis=0))) * (1.0 + 1e-12)
                # Note: ||sum (w_i - pi)(V_i - cv)||_2 <= ||Vc||_op * ||w - pi||_2
                # where ||Vc||_op = sqrt(lambda_max(Vc^T Vc))!
                # And Frobenius (V72.4 sqrt_n_sigma_v) = sqrt(tr(Vc^T Vc)) = sqrt(sum ||Vc_i||_2^2)!
                Gv = Vc.T @ Vc  # [64, 64] PSD! (Note: Astra's G = n * Gv when centered at exact mean; here lambda_max(Gv) = ||Vc||_op^2 directly!)
                tr_gv = float(np.trace(Gv))
                frob = math.sqrt(max(tr_gv, 0.0)) * (1.0 + 1e-12)
                lam_g8 = mat_inf_norm_pow8_eig_bound(Gv)
                op_g8 = math.sqrt(max(lam_g8, 0.0)) * (1.0 + 1e-12)
                true_lmax = float(np.linalg.eigvalsh(Gv)[-1])
                true_op = math.sqrt(max(true_lmax, 0.0))

                r_v[hk, p] = rv
                frob_v[hk, p] = frob
                spec_v[hk, p] = min(frob, op_g8)
                del_v[hk, p] = dv

                if op_g8 > 1e-15:
                    ratios_rv_op.append(rv / op_g8)
                    ratios_frob_op.append(frob / op_g8)
                    ratios_rv_frob.append(rv / frob if frob > 1e-15 else 1.0)
                    if true_op > 1e-15:
                        ratios_g8_true.append(op_g8 / true_op)

                # Per-page Rank-3 SVD check on every 16th page (fast representative sample)
                if p % 16 == 0:
                    Kpm = Kp - Kp.mean(axis=0, keepdims=True)
                    evp, evecp = np.linalg.eigh(Kpm.T @ Kpm)
                    id_p = np.argsort(evp)[::-1]
                    evp = np.maximum(evp[id_p], 0.0)
                    Up = evecp[:, id_p]
                    if evp.sum() > 0:
                        r3_energy_page.append(float(evp[:3].sum() / evp.sum()))
                    Ap = Kpm @ Up[:, :3]; Bp = Kpm @ Up[:, 3:]
                    bl1p = float(np.max(np.sum(np.abs(Bp), axis=1)))
                    for g in range(gqa):
                        q64 = Q[hk * gqa + g].astype(np.float64)
                        Tp = float(np.max(np.abs(Ap @ (Up[:, :3].T @ q64))))
                        d61p = Up[:, 3:].T @ q64
                        Dp = float(np.max(np.abs(Bp @ d61p)))
                        hp = float(np.max(np.abs(d61p))) * (bl1p / 4.0)
                        T_max_page.append(Tp); delta_max_page.append(Dp); h_eff_page.append(hp)
                        page_checked += 1
                        if Tp <= 2.0 and hp <= 0.125:
                            page_c_ok += 1

        # --- PART B: Head-to-Head Real-LLM Certification: V72.4 (Dual C2+Frob) vs V72.4.1 (Dual C2+Spectral_G8) ---
        hot_idx = list(range(S)) + list(range(S + P_cold * 128, T))
        f_frob_act_kv = np.zeros((Hkv, P_cold), dtype=bool)
        f_spec_act_kv = np.zeros((Hkv, P_cold), dtype=bool)
        f_frob_s0 = f_spec_s0 = 0
        f_frob_sk = f_spec_sk = 0

        for h in range(Hq):
            tot_h += 1
            tot_cp += P_cold
            hk = h // gqa
            q64 = Q[h].astype(np.float64)

            # True FP64 ground truth
            sc_true = K[hk].astype(np.float64) @ q64
            sm_true = float(np.max(sc_true))
            w_true = np.exp(sc_true - sm_true)
            y_true = (w_true / np.sum(w_true)) @ V[hk].astype(np.float64)
            yn_true = float(np.linalg.norm(y_true))

            # Hot tokens exact
            Khot = K[hk, hot_idx].astype(np.float64)
            Vhot = V[hk, hot_idx].astype(np.float64)
            sc_hot = Khot @ q64

            # Shadow8 bounds for all P_cold pages
            # s_mid = q.k_min + sum q*k_step*q8, rad = sum |q|*k_eps
            base = np.einsum("c,pc->p", q64, k_min[hk])
            qstep = q64[None, :] * k_step[hk]  # [P_cold, 64]
            s_mid = base[:, None] + np.einsum("pc,pjc->pj", qstep, k_q8[hk])  # [P_cold, 128]
            rad = np.einsum("c,pc->p", np.abs(q64), k_eps[hk]) + 3.88e-6 * np.max(np.abs(s_mid), axis=1)
            slo = s_mid - rad[:, None]
            shi = s_mid + rad[:, None]

            S_shift = max(float(np.max(sc_hot)), float(np.max(shi)))
            w_hot = np.exp(sc_hot - S_shift)
            D_hot = float(np.sum(w_hot))
            N_hot = w_hot @ Vhot

            li = np.exp(slo - S_shift)
            ui = np.exp(np.minimum(shi - S_shift, 0.0))
            Lp = np.sum(li, axis=1)
            Up = np.sum(ui, axis=1)
            mu_p = 0.5 * (Lp + Up)
            Hp = 0.5 * (Up - Lp)

            # Pivot & envelopes
            sum_M = 0.5 * (Lp + Up)
            sw = np.where(r_v[hk] > 0, r_v[hk] / (r_v[hk] + del_v[hk]), 0.0)
            piv = sw * (sum_M / 128.0)
            ei = np.maximum(np.maximum(ui - piv[:, None], piv[:, None] - li), 0.0)
            env1 = np.sum(ei, axis=1)
            env2_sqrt = np.sqrt(np.sum(ei * ei, axis=1))
            del_term = 128.0 * piv * del_v[hk]

            B0 = r_v[hk] * Up
            Bc2 = r_v[hk] * env1 + del_term
            Bfrob = np.minimum(np.minimum(B0, Bc2), frob_v[hk] * env2_sqrt + del_term)
            Bspec = np.minimum(np.minimum(B0, Bc2), spec_v[hk] * env2_sqrt + del_term)

            b_total_head_pages += P_cold
            b_strictly_tighter_pages += int(np.sum(Bspec < Bfrob * (1.0 - 1e-6)))

            # Precompute exact active page contributions
            Kcold_all = K[hk, S:S + P_cold * 128].astype(np.float64).reshape(P_cold, 128, 64)
            Vcold_all = V[hk, S:S + P_cold * 128].astype(np.float64).reshape(P_cold, 128, 64)
            w_exact_p = np.exp((Kcold_all @ q64) - S_shift)  # [P_cold, 128]
            D_exact_p = np.sum(w_exact_p, axis=1)
            N_exact_p = np.einsum("pj,pjc->pc", w_exact_p, Vcold_all)

            for variant, Bp_arr in [("frob", Bfrob), ("spec", Bspec)]:
                # Test Stage-0 instant skip
                Dbar0 = D_hot + float(np.sum(mu_p))
                Nbar0 = N_hot + (mu_p @ c_v[hk])
                rball0 = float(np.sum(Bp_arr))
                Hsum0 = float(np.sum(Hp))
                DL0 = Dbar0 - Hsum0; DU0 = Dbar0 + Hsum0
                zden0 = (1.1 * DL0 + 0.9 * DU0) if DL0 > 0 else (2.0 * Dbar0)
                z0_star = quant_bf16((1.98 / zden0) * Nbar0) if zden0 > 0 else quant_bf16(Nbar0 / max(Dbar0, 1e-30))

                if ogd_cert_ok(Dbar0, Nbar0, rball0, 0.0, Hp, c_v[hk], z0_star):
                    act_mask = np.zeros(P_cold, dtype=bool)
                    z_fin = z0_star
                    is_s0 = True
                else:
                    is_s0 = False
                    z0 = Nbar0 / max(Dbar0, 1e-30)
                    z0n = max(float(np.linalg.norm(z0)), 1e-6)
                    tau0 = 10.0 * z0n
                    costs = 99.0 * Bp_arr + Hp * (1.10 * np.linalg.norm(99.0 * c_v[hk] - 100.0 * z0[None, :], axis=1) + tau0)
                    order = np.argsort(costs)[::-1]
                    # Greedy promotion until exact O(Gd) passes!
                    act_mask = np.zeros(P_cold, dtype=bool)
                    D_cur = Dbar0; N_cur = Nbar0.copy(); r_cur = rball0
                    z_fin = None
                    # Fast initial batch using budget, then step-by-step if needed
                    D_lo_est = max(D_hot + float(np.sum(Lp)), 0.15 * Dbar0)
                    budget = 0.84 * tau0 * D_lo_est
                    rem_c = float(np.sum(costs))
                    k_init = 0
                    while k_init < P_cold and rem_c > budget:
                        p_add = int(order[k_init])
                        act_mask[p_add] = True
                        D_cur += (D_exact_p[p_add] - mu_p[p_add])
                        N_cur += (N_exact_p[p_add] - mu_p[p_add] * c_v[hk, p_add])
                        r_cur -= Bp_arr[p_add]
                        rem_c -= costs[p_add]
                        k_init += 1
                    # Verify & top-up 1-by-1 until O(Gd) passes (exact greedy oracle)
                    while True:
                        om = ~act_mask
                        H_om = Hp[om]; cv_om = c_v[hk, om]
                        Hsum = float(np.sum(H_om))
                        DL = D_cur - Hsum; DU = D_cur + Hsum
                        zden = (1.1 * DL + 0.9 * DU) if DL > 0 else (2.0 * D_cur)
                        zc = quant_bf16((1.98 / zden) * N_cur) if zden > 0 else quant_bf16(N_cur / max(D_cur, 1e-30))
                        if ogd_cert_ok(D_cur, N_cur, max(r_cur, 0.0), 0.0, H_om, cv_om, zc):
                            z_fin = zc
                            break
                        if k_init >= P_cold:
                            z_fin = quant_bf16(y_true)
                            break
                        p_add = int(order[k_init])
                        act_mask[p_add] = True
                        D_cur += (D_exact_p[p_add] - mu_p[p_add])
                        N_cur += (N_exact_p[p_add] - mu_p[p_add] * c_v[hk, p_add])
                        r_cur -= Bp_arr[p_add]
                        k_init += 1

                rel = float(np.linalg.norm(z_fin - y_true)) / yn_true if yn_true > 0 else float(np.linalg.norm(z_fin))
                sk = int(P_cold - np.sum(act_mask))
                if variant == "frob":
                    if is_s0: frob_s0 += 1; f_frob_s0 += 1
                    frob_sk_cp += sk; f_frob_sk += sk
                    f_frob_act_kv[hk] |= act_mask
                    frob_max_rel = max(frob_max_rel, rel)
                    if rel > 0.10 + 1e-12: frob_sv += 1
                else:
                    if is_s0: spec_s0 += 1; f_spec_s0 += 1
                    spec_sk_cp += sk; f_spec_sk += sk
                    f_spec_act_kv[hk] |= act_mask
                    spec_max_rel = max(spec_max_rel, rel)
                    if rel > 0.10 + 1e-12: spec_sv += 1

        pk_tot = Hkv * P_cold
        tot_pk += pk_tot
        frob_sk_pk += int(pk_tot - np.sum(f_frob_act_kv))
        spec_sk_pk += int(pk_tot - np.sum(f_spec_act_kv))
        per_file.append({
            "file": fname, "T": T, "Hq": Hq, "Hkv": Hkv, "P_cold": P_cold,
            "frob_s0": f_frob_s0, "spec_s0": f_spec_s0,
            "frob_hSkip_pct": round(100.0 * f_frob_sk / (Hq * P_cold), 2),
            "spec_hSkip_pct": round(100.0 * f_spec_sk / (Hq * P_cold), 2),
            "frob_kvSkip_pct": round(100.0 * (pk_tot - int(np.sum(f_frob_act_kv))) / pk_tot, 2),
            "spec_kvSkip_pct": round(100.0 * (pk_tot - int(np.sum(f_spec_act_kv))) / pk_tot, 2),
        })

    def pcts(arr):
        a = np.array(arr, dtype=np.float64)
        return {"min": round(float(np.min(a)), 4), "p10": round(float(np.percentile(a, 10)), 4),
                "median": round(float(np.median(a)), 4), "p90": round(float(np.percentile(a, 90)), 4),
                "max": round(float(np.max(a)), 4)}

    summary = {
        "duration_s": round(time.time() - t0, 2),
        "total_real_heads": tot_h,
        "total_cold_head_pages": tot_cp,
        "total_phys_kv_pages": tot_pk,
        "block3_spectral_geometry": {
            "r_v_over_op_norm_G8": pcts(ratios_rv_op),
            "frob_over_op_norm_G8": pcts(ratios_frob_op),
            "op_norm_G8_over_true_sigma_max": pcts(ratios_g8_true),
            "r_v_over_frob": pcts(ratios_rv_frob),
            "head_pages_where_Bspec_strictly_beats_Bfrob": b_strictly_tighter_pages,
            "head_pages_where_Bspec_strictly_beats_Bfrob_pct": round(100.0 * b_strictly_tighter_pages / b_total_head_pages, 2),
        },
        "block3_real_llm_ablation_zero_bytes_zero_flops": {
            "v72_4_frob_s0_instant": frob_s0,
            "v72_4_1_spec_s0_instant": spec_s0,
            "delta_s0_instant": spec_s0 - frob_s0,
            "v72_4_frob_hSkip_pct": round(100.0 * frob_sk_cp / tot_cp, 3),
            "v72_4_1_spec_hSkip_pct": round(100.0 * spec_sk_cp / tot_cp, 3),
            "delta_hSkip_pts": round(100.0 * (spec_sk_cp - frob_sk_cp) / tot_cp, 3),
            "v72_4_frob_kvSkip_pct": round(100.0 * frob_sk_pk / tot_pk, 3),
            "v72_4_1_spec_kvSkip_pct": round(100.0 * spec_sk_pk / tot_pk, 3),
            "delta_kvSkip_pts": round(100.0 * (spec_sk_pk - frob_sk_pk) / tot_pk, 3),
            "frob_max_rel": round(frob_max_rel, 6),
            "spec_max_rel": round(spec_max_rel, 6),
            "frob_sound_violations": frob_sv,
            "spec_sound_violations": spec_sv,
        },
        "blocks_2_4_5_rank3_key_geometry": {
            "global_kv_head_rank3_energy_frac": pcts(r3_energy_global),
            "global_kv_head_rank8_energy_frac": pcts(r8_energy_global),
            "global_kv_head_rank16_energy_frac": pcts(r16_energy_global),
            "global_T_max_abs_xTa": pcts(T_max_global),
            "global_delta_max_abs_dTb": pcts(delta_max_global),
            "global_h_eff_astra_norm": pcts(h_eff_global),
            "global_heads_satisfying_T_le_2_and_h_le_0125": f"{c_val_global_ok} / {tot_h}",
            "per_page_128tok_rank3_energy_frac": pcts(r3_energy_page),
            "per_page_T_max_abs_xTa": pcts(T_max_page),
            "per_page_delta_max_abs_dTb": pcts(delta_max_page),
            "per_page_h_eff_astra_norm": pcts(h_eff_page),
            "per_page_satisfying_T_le_2_and_h_le_0125": f"{page_c_ok} / {page_checked}",
            "astra_S_D_4_scalars": 480656,
            "astra_S_D_4_fp32_MiB_per_summary": round(480656 * 4 / (1024 * 1024), 3),
        },
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w") as f:
        json.dump({"summary": summary, "per_file": per_file}, f, indent=2)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
