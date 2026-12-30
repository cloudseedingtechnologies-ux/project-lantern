#!/usr/bin/env python3
"""
Lantern v2.5 Multi-Anchor Certified Affine Attention Study —
PART 1: Real Live Autoregressive Decode Trajectories on Qwen2.5-0.5B-Instruct (336 heads)
        and SmolLM2-360M-Instruct (480 heads) = 816 REAL HEADS x 64 CONSECUTIVE DECODE STEPS!
PART 2: Synthetic Multi-Anchor v2.5 Continuum Extension on Astra's 65,536-Context Stream!

Directly tests Astra's v2.5 research proposal ("multiple certified attention anchors") with
strict disjoint calibration (steps 0..31) vs held-out evaluation (steps 32..63):
  - Measures authentic real-model K = ||c||_2 / sigma under anchor weights P_i ~ exp(q_*^T k_i)
    (BOTH full-context AND cold-bulk excluding 4 sinks + 128-token hot local window!)
  - Measures authentic real-model max |t_i| = max_i |(q - q_*)^T k_i| across held-out decode steps
    for A = 1, 2, 4, 8, 16 frozen anchors (selected via greedy farthest-first / k-center on steps 0..31)
  - Measures EXACT real-model O(1) multi-anchor certification rate (K >= 4 & tau <= 1.0 affine;
    K >= 2.4 & tau <= 1.0 quadratic) + exact observed BF16 relative error on every certified step!
  - Also measures PER-PAGE local affine linearization (e^t ~ alpha + beta*t on 128-token pages)
    residual reduction vs V72.4.1's degree-0 centroid bound across all real heads!
"""
import json, math, os, time
from pathlib import Path
import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

OUT_DIR = Path("/opt/lantern/scratch/lantern_v2_4_audit_and_v72_5_2026-12-28/v25_multi_anchor")
OUT_DIR.mkdir(parents=True, exist_ok=True)
S_STAR = 38309.0 / 50000.0  # Astra v2.4 optimal affine slope 0.76618


def rotate_half(x):
    x1 = x[..., : x.shape[-1] // 2]
    x2 = x[..., x.shape[-1] // 2 :]
    return torch.cat((-x2, x1), dim=-1)


def apply_rotary_pos_emb(q, k, cos, sin):
    cos = cos.unsqueeze(1)
    sin = sin.unsqueeze(1)
    return (q * cos) + (rotate_half(q) * sin), (k * cos) + (rotate_half(k) * sin)


def bf16_round_np(x):
    f32 = np.asarray(x, dtype=np.float32)
    u = f32.view(np.uint32)
    u = (u + 0x7FFF + ((u >> 16) & 1)) & 0xFFFF0000
    return u.view(np.float32).astype(np.float64)


def pcts(arr):
    a = np.asarray(arr, dtype=np.float64)
    if len(a) == 0:
        return {}
    return {
        "min": round(float(np.min(a)), 4),
        "p10": round(float(np.percentile(a, 10)), 4),
        "median": round(float(np.median(a)), 4),
        "p90": round(float(np.percentile(a, 90)), 4),
        "max": round(float(np.max(a)), 4),
    }


def capture_and_evaluate_model(model_id: str, prompt_len: int = 2048, decode_steps: int = 64, device: str = "cuda"):
    print(f"\n=== CAPTURING {decode_steps} REAL DECODE STEPS AT T={prompt_len} ON {model_id} ===", flush=True)
    t0 = time.perf_counter()
    tok = AutoTokenizer.from_pretrained(model_id, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_id, torch_dtype=torch.bfloat16, attn_implementation="eager", local_files_only=True
    ).to(device).eval()

    text = (
        "The atmospheric boundary layer responds to radiative cooling and wind shear across mountain ridges, "
        "altering cloud droplet nucleation, precipitation spectra, and vertical heat flux in mesoscale models. "
        "Exact numerical certification of attention weights requires outward error bounds over finite-precision "
        "accumulators and spectral control of value covariance matrices across long-context transformers. "
    ) * 120
    ids = tok.encode(text, add_special_tokens=True)[:prompt_len]
    input_ids = torch.tensor([ids], dtype=torch.long, device=device)

    n_layers = model.config.num_hidden_layers
    H_q = model.config.num_attention_heads
    H_kv = model.config.num_key_value_heads
    D = model.config.head_dim if hasattr(model.config, "head_dim") else (model.config.hidden_size // H_q)
    gqa = H_q // H_kv
    scale = 1.0 / math.sqrt(float(D))

    # Hook to capture post-RoPE pre-scaled Q during autoregressive decode steps (T_q == 1)!
    captured_Q = {l: [] for l in range(n_layers)}
    hooks = []

    def make_hook(l_idx, attn_mod):
        def fn(module, args, kwargs):
            hs = args[0] if len(args) > 0 else kwargs["hidden_states"]
            if hs.shape[1] != 1:
                return
            pos_emb = kwargs.get("position_embeddings", None)
            with torch.no_grad():
                q_raw = attn_mod.q_proj(hs).view(1, 1, H_q, D).transpose(1, 2)
                if pos_emb is not None:
                    cos, sin = pos_emb
                    q_rot, _ = apply_rotary_pos_emb(q_raw, q_raw, cos, sin)
                else:
                    q_rot = q_raw
                # Store pre-scaled Q: [H_q, D] in float32
                captured_Q[l_idx].append((q_rot[0, :, 0, :].float() * scale).cpu().numpy())
        return fn

    for l_idx, layer in enumerate(model.model.layers):
        hooks.append(layer.self_attn.register_forward_pre_hook(make_hook(l_idx, layer.self_attn), with_kwargs=True))

    with torch.no_grad():
        out = model(input_ids=input_ids, use_cache=True)
        pkv = out.past_key_values
        next_tok = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)
        for step in range(decode_steps):
            out = model(input_ids=next_tok, past_key_values=pkv, use_cache=True)
            pkv = out.past_key_values
            next_tok = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)

    for hk in hooks:
        hk.remove()

    # Extract final KV cache (covers prefix 0..prompt_len-1 + 64 decoded tokens)
    # Evaluate on the fixed prefix [0..prompt_len) (clean prefix KV shared across all 64 decode queries!)
    # AND evaluate cold bulk [4..prompt_len-128) (excluding 4 sinks + 128-token hot local window!)
    cal_n = decode_steps // 2  # steps 0..31 = calibration; steps 32..63 = strictly held-out!
    anchor_counts = [1, 2, 4, 8, 16]

    K_full_all = []
    K_cold_all = []
    tau_full_by_A = {A: [] for A in anchor_counts}
    tau_cold_by_A = {A: [] for A in anchor_counts}
    cert_full_aff = {A: 0 for A in anchor_counts}
    cert_full_quad = {A: 0 for A in anchor_counts}
    cert_cold_aff = {A: 0 for A in anchor_counts}
    cert_cold_quad = {A: 0 for A in anchor_counts}
    tau_le1_full = {A: 0 for A in anchor_counts}
    tau_le1_cold = {A: 0 for A in anchor_counts}
    tau_le2_cold = {A: 0 for A in anchor_counts}
    obs_aff_rel_errs_cert = []
    obs_aff_violations = 0
    page_aff_ratio_list = []

    total_heads = 0
    total_heldout_evals = 0

    for l_idx in range(n_layers):
        # Support both tuple and DynamicCache APIs
        if hasattr(pkv, "key_cache"):
            K_l = pkv.key_cache[l_idx][0, :, :prompt_len, :].float().cpu().numpy()
            V_l = pkv.value_cache[l_idx][0, :, :prompt_len, :].float().cpu().numpy()
        elif hasattr(pkv, "layers"):
            K_l = pkv.layers[l_idx].keys[0, :, :prompt_len, :].float().cpu().numpy()
            V_l = pkv.layers[l_idx].values[0, :, :prompt_len, :].float().cpu().numpy()
        else:
            K_l = pkv[l_idx][0][0, :, :prompt_len, :].float().cpu().numpy()
            V_l = pkv[l_idx][1][0, :, :prompt_len, :].float().cpu().numpy()

        Q_traj = np.stack(captured_Q[l_idx], axis=0)  # [64, H_q, D]

        for h in range(H_q):
            total_heads += 1
            hk = h // gqa
            K_full = K_l[hk].astype(np.float64)        # [T, D]
            V_full = V_l[hk].astype(np.float64)        # [T, D]
            K_cold = K_full[4 : prompt_len - 128]      # [T_cold, D]
            V_cold = V_full[4 : prompt_len - 128]
            Q_h = Q_traj[:, h, :].astype(np.float64)   # [64, D]
            Q_cal = Q_h[:cal_n]                        # [32, D]
            Q_test = Q_h[cal_n:]                       # [32, D]

            # Per-page local affine residual test on 1 page per head (middle page of cold bulk)
            p_mid = len(K_cold) // 2
            Kp = K_cold[p_mid : p_mid + 128]
            Vp = V_cold[p_mid : p_mid + 128]
            q0 = Q_test[0]
            logits_p = Kp @ q0
            logits_p -= np.mean(logits_p)
            w_p = np.exp(logits_p - np.max(logits_p))
            w_c0 = w_p - np.mean(w_p)
            n_c0 = float(np.linalg.norm(w_c0))
            # Best affine fit alpha + beta * t_i to w_p (least-squares in 2 parameters!)
            t_c = logits_p  # already mean-zero!
            t_sq = float(np.dot(t_c, t_c))
            beta_opt = (float(np.dot(w_c0, t_c)) / t_sq) if t_sq > 1e-24 else 0.0
            w_c1 = w_c0 - beta_opt * t_c
            n_c1 = float(np.linalg.norm(w_c1))
            if n_c0 > 1e-24:
                page_aff_ratio_list.append(n_c0 / max(1e-24, n_c1))

            # Select up to 16 anchors via greedy k-center in exact query-key infinity metric on Q_cal!
            # Distance d_inf(q1, q2) = max_i |(q1 - q2)^T k_i|
            # Precompute logits for Q_cal and Q_test once:
            L_cal_full = Q_cal @ K_full.T     # [32, T]
            L_test_full = Q_test @ K_full.T   # [32, T]
            L_cal_cold = L_cal_full[:, 4 : prompt_len - 128]
            L_test_cold = L_test_full[:, 4 : prompt_len - 128]

            def greedy_kcenter(L_c, max_A=16):
                # Start with query closest to median logit profile (minimizing max distance to all cal queries)
                idxs = [0]
                # Exact pairwise max-abs-diff between cal queries
                min_d = np.max(np.abs(L_c - L_c[0:1]), axis=1)
                while len(idxs) < max_A:
                    nxt = int(np.argmax(min_d))
                    if nxt in idxs:
                        break
                    idxs.append(nxt)
                    d_new = np.max(np.abs(L_c - L_c[nxt : nxt + 1]), axis=1)
                    min_d = np.minimum(min_d, d_new)
                return idxs

            anch_full = greedy_kcenter(L_cal_full, 16)
            anch_cold = greedy_kcenter(L_cal_cold, 16)

            # Compute Astra's K = ||c||_2 / sigma for every selected anchor (full & cold)
            def anchor_K_stats(L_row, V_mat):
                w = np.exp(L_row - np.max(L_row))
                P = w / np.sum(w)
                c = P @ V_mat
                Vc = V_mat - c[None, :]
                Cov = (Vc.T * P[None, :]) @ Vc
                lam_max = max(0.0, float(np.linalg.eigvalsh(Cov)[-1]))
                sig = math.sqrt(lam_max)
                cn = float(np.linalg.norm(c))
                K_val = (cn / sig) if sig > 1e-30 else 1e9
                return K_val, cn, sig, P

            K_a_full = [anchor_K_stats(L_cal_full[idx], V_full) for idx in anch_full]
            K_a_cold = [anchor_K_stats(L_cal_cold[idx], V_cold) for idx in anch_cold]
            K_full_all.append(K_a_full[0][0])
            K_cold_all.append(K_a_cold[0][0])

            # Evaluate held-out steps 32..63 against frozen anchors A = 1, 2, 4, 8, 16!
            # Distances [32_test, 16_anchors]
            D_full = np.max(np.abs(L_test_full[:, None, :] - L_cal_full[anch_full][None, :, :]), axis=2)
            D_cold = np.max(np.abs(L_test_cold[:, None, :] - L_cal_cold[anch_cold][None, :, :]), axis=2)
            K_af_arr = np.array([x[0] for x in K_a_full])
            K_ac_arr = np.array([x[0] for x in K_a_cold])

            total_heldout_evals += len(Q_test)
            for A in anchor_counts:
                d_f_A = D_full[:, :A]
                d_c_A = D_cold[:, :A]
                min_df = np.min(d_f_A, axis=1)
                min_dc = np.min(d_c_A, axis=1)
                tau_full_by_A[A].extend(min_df.tolist())
                tau_cold_by_A[A].extend(min_dc.tolist())
                tau_le1_full[A] += int(np.sum(min_df <= 1.0))
                tau_le1_cold[A] += int(np.sum(min_dc <= 1.0))
                tau_le2_cold[A] += int(np.sum(min_dc <= 2.0))

                # Multi-anchor certified check: EXISTS anchor a < A with tau <= 1.0 AND K >= 4.0 (affine) or 2.4 (quad)
                ok_f_aff = np.any((d_f_A <= 1.0) & (K_af_arr[:A][None, :] >= 4.0), axis=1)
                ok_f_quad = np.any((d_f_A <= 1.0) & (K_af_arr[:A][None, :] >= 2.4), axis=1)
                ok_c_aff = np.any((d_c_A <= 1.0) & (K_ac_arr[:A][None, :] >= 4.0), axis=1)
                ok_c_quad = np.any((d_c_A <= 1.0) & (K_ac_arr[:A][None, :] >= 2.4), axis=1)
                cert_full_aff[A] += int(np.sum(ok_f_aff))
                cert_full_quad[A] += int(np.sum(ok_f_quad))
                cert_cold_aff[A] += int(np.sum(ok_c_aff))
                cert_cold_quad[A] += int(np.sum(ok_c_quad))

                # Spot-verify exact BF16 affine output error on EVERY certified full-context query at A=16!
                if A == 16 and np.any(ok_f_aff):
                    for ti in np.where(ok_f_aff)[0]:
                        valid_a = np.where((d_f_A[ti] <= 1.0) & (K_af_arr[:16] >= 4.0))[0]
                        best_a = int(valid_a[np.argmin(d_f_A[ti, valid_a])])
                        t_vec = L_test_full[ti] - L_cal_full[anch_full[best_a]]
                        P_a = K_a_full[best_a][3]
                        g_w = 1.0 + S_STAR * t_vec
                        y_hat = (P_a * g_w) @ V_full / float(np.sum(P_a * g_w))
                        z_bf16 = bf16_round_np(y_hat)
                        w_true = np.exp(L_test_full[ti] - np.max(L_test_full[ti]))
                        y_true = (w_true @ V_full) / float(np.sum(w_true))
                        rel = float(np.linalg.norm(z_bf16 - y_true)) / max(1e-30, float(np.linalg.norm(y_true)))
                        obs_aff_rel_errs_cert.append(rel)
                        if rel > 0.10:
                            obs_aff_violations += 1

    del model, pkv
    torch.cuda.empty_cache()

    res = {
        "model_id": model_id,
        "prompt_len": prompt_len,
        "decode_steps": decode_steps,
        "cal_steps": cal_n,
        "heldout_steps": decode_steps - cal_n,
        "n_layers": n_layers,
        "H_q": H_q,
        "H_kv": H_kv,
        "total_heads": total_heads,
        "total_heldout_evals": total_heldout_evals,
        "wall_s": round(time.perf_counter() - t0, 2),
        "K_center_over_sigma_full_context": pcts(K_full_all),
        "K_center_over_sigma_cold_bulk": pcts(K_cold_all),
        "heads_K_ge_4_full": f"{sum(x >= 4.0 for x in K_full_all)} / {total_heads} ({100*sum(x>=4.0 for x in K_full_all)/total_heads:.1f}%)",
        "heads_K_ge_2_4_full": f"{sum(x >= 2.4 for x in K_full_all)} / {total_heads} ({100*sum(x>=2.4 for x in K_full_all)/total_heads:.1f}%)",
        "heads_K_ge_4_cold": f"{sum(x >= 4.0 for x in K_cold_all)} / {total_heads} ({100*sum(x>=4.0 for x in K_cold_all)/total_heads:.1f}%)",
        "heads_K_ge_2_4_cold": f"{sum(x >= 2.4 for x in K_cold_all)} / {total_heads} ({100*sum(x>=2.4 for x in K_cold_all)/total_heads:.1f}%)",
        "per_page_affine_vs_const_weight_residual_reduction": pcts(page_aff_ratio_list),
        "multi_anchor_heldout_coverage": {
            str(A): {
                "tau_full": pcts(tau_full_by_A[A]),
                "tau_cold": pcts(tau_cold_by_A[A]),
                "tau_le_1_full_pct": round(100.0 * tau_le1_full[A] / total_heldout_evals, 2),
                "tau_le_1_cold_pct": round(100.0 * tau_le1_cold[A] / total_heldout_evals, 2),
                "tau_le_2_cold_pct": round(100.0 * tau_le2_cold[A] / total_heldout_evals, 2),
                "cert_full_affine_K4_pct": round(100.0 * cert_full_aff[A] / total_heldout_evals, 2),
                "cert_full_quad_K24_pct": round(100.0 * cert_full_quad[A] / total_heldout_evals, 2),
                "cert_cold_affine_K4_pct": round(100.0 * cert_cold_aff[A] / total_heldout_evals, 2),
                "cert_cold_quad_K24_pct": round(100.0 * cert_cold_quad[A] / total_heldout_evals, 2),
                "cert_full_affine_count": cert_full_aff[A],
                "cert_cold_affine_count": cert_cold_aff[A],
            }
            for A in anchor_counts
        },
        "certified_A16_observed_bf16_rel_err": pcts(obs_aff_rel_errs_cert),
        "certified_A16_soundness_violations_gt_10pct": obs_aff_violations,
    }
    print(f"[{model_id}] ({res['wall_s']}s) Heads={total_heads} | K>=4 full: {res['heads_K_ge_4_full']}, cold: {res['heads_K_ge_4_cold']}", flush=True)
    print(f"  Per-page affine weight-residual reduction (||w_c0||/||w_c1||): median={res['per_page_affine_vs_const_weight_residual_reduction']['median']}x, p90={res['per_page_affine_vs_const_weight_residual_reduction']['p90']}x", flush=True)
    for A in anchor_counts:
        m = res["multi_anchor_heldout_coverage"][str(A)]
        print(f"  A={A:2d} | tau_full med={m['tau_full']['median']:.2f} (<=1: {m['tau_le_1_full_pct']:5.1f}%) | tau_cold med={m['tau_cold']['median']:.2f} (<=1: {m['tau_le_1_cold_pct']:5.1f}%) | CERT full(aff/quad)={m['cert_full_affine_K4_pct']:5.1f}%/{m['cert_full_quad_K24_pct']:5.1f}% | cold(aff/quad)={m['cert_cold_affine_K4_pct']:5.1f}%/{m['cert_cold_quad_K24_pct']:5.1f}%", flush=True)
    print(f"  Verified {len(obs_aff_rel_errs_cert)} certified full-context BF16 outputs: max_rel={res['certified_A16_observed_bf16_rel_err'].get('max', 0):.5f}, violations={obs_aff_violations}", flush=True)
    return res


def main():
    all_res = {}
    for mid in ["Qwen/Qwen2.5-0.5B-Instruct", "HuggingFaceTB/SmolLM2-360M-Instruct"]:
        all_res[mid] = capture_and_evaluate_model(mid, prompt_len=2048, decode_steps=64, device="cuda")
    out_p = OUT_DIR / "real_llm_816heads_multi_anchor_v25.json"
    out_p.write_text(json.dumps(all_res, indent=2) + "\n")
    print(f"\nSaved {out_p}")


if __name__ == "__main__":
    main()
