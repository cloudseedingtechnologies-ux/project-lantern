#!/usr/bin/env python3
"""Export deterministic binary fixtures for cross-GPU (RTX 3090 + RTX 3080 Ti) verification & benchmarking.
CRITICAL FIX & HONESTY AUDIT:
  `verify_v71.load_real_llm_groups()` and `build_long_context_fixture()` ALREADY store pre-scaled Q
  (scores = Q @ K.T, verified directly against Phase 4 `eval_astra_split_gate.py:45` and `lantern_v72_core.hpp`).
  Dividing by 8 again artificially flattens softmax logits by 8x!
  This exporter uses TRUE pre-scaled Q (`qh = Q0[h]`, zero extra /8) and exports BOTH:
    (1) Shadow4 Cold-KV intervals `[l_i, u_i]` (4-bit asymmetric key quantization, non-zero interval width H0),
    (2) Exact-K Cold-V point weights `l_i = u_i = w_i` (Hot-K Cold-V mode, zero interval width H0 = 0!),
  across ALL 22 real archived SmolLM2/GPT-2 groups (44 heads, 176 real 128-token pages) AND
  real-SmolLM2-derived 16K (P=128) & 32K (P=256) multi-regime long contexts (LC_Realistic, LC_AdvSpiky, LC_Flat).
"""
import hashlib, json, struct, sys
from pathlib import Path
import numpy as np

V71_DIR = Path("/opt/lantern/scratch/lantern_v71_pipeline/v71_suite")
sys.path.insert(0, str(V71_DIR))
import verify_v71 as vv  # noqa: E402


def bf16_round_f64(arr: np.ndarray) -> np.ndarray:
    u = arr.astype(np.float32).view(np.uint32)
    r = ((u + np.uint32(0x7FFF) + ((u >> np.uint32(16)) & np.uint32(1))) >> np.uint32(16)) << np.uint32(16)
    return r.view(np.float32).astype(np.float64)


def extract_head_pages(K_f32: np.ndarray, V_f32: np.ndarray, Q_f32: np.ndarray,
                       sink: int, P: int, exact_k_mode: bool = False, tau: float = 0.10):
    K0 = bf16_round_f64(np.asarray(K_f32, dtype=np.float64))
    V0 = bf16_round_f64(np.asarray(V_f32, dtype=np.float64))
    Q0 = np.asarray(Q_f32, dtype=np.float64)
    if Q0.ndim == 1:
        Q0 = Q0[None, :]
    T = K0.shape[0]
    cold_end = sink + P * 128
    hot_idx = np.concatenate([np.arange(0, sink), np.arange(cold_end, T)])
    K_cold = K0[sink:cold_end].reshape(P, 128, 64)
    V_cold = V0[sink:cold_end].reshape(P, 128, 64)

    # Shadow4 asymmetric 4-bit quantization per channel per page (exact V72 layout)
    k_min = np.min(K_cold, axis=1)
    k_max = np.max(K_cold, axis=1)
    sigma = np.maximum(0.0, (k_max - k_min) / 15.0)
    q4 = np.where(sigma[:, None, :] > 0.0,
                  np.clip(np.rint((K_cold - k_min[:, None, :]) / np.where(sigma[:, None, :] > 0, sigma[:, None, :], 1.0)), 0, 15),
                  0.0)
    K_tilde = k_min[:, None, :] + q4 * sigma[:, None, :]
    err_k = np.abs(K_cold - K_tilde)
    half_sig = np.max(err_k, axis=1)
    eps_j = np.linalg.norm(err_k, axis=2)
    eps_j = np.nextafter(eps_j.astype(np.float16), np.float16(np.inf)).astype(np.float64)

    # Page V statistics (both exact FP64 centroid and BF16 centroid)
    c_exact = np.mean(V_cold, axis=1)
    c_bf16 = bf16_round_f64(c_exact)
    r_exact = np.max(np.linalg.norm(V_cold - c_exact[:, None, :], axis=2), axis=1) * (1.0 + 1e-12)
    r_bf16 = np.max(np.linalg.norm(V_cold - c_bf16[:, None, :], axis=2), axis=1) * (1.0 + 1e-12)
    delta_f64 = np.maximum(0.0, 128.0 * 1.1102230246251565e-16 * r_exact * 2.0)
    delta_bf16 = np.linalg.norm(c_exact - c_bf16, axis=1) * (1.0 + 1e-12) + delta_f64

    d_coef = 1.0 - tau * tau
    heads_out = []
    for h in range(Q0.shape[0]):
        qh = Q0[h]  # TRUE pre-scaled Q (matches eval_astra_split_gate.py & lantern_v72_core.hpp!)
        qn = float(np.linalg.norm(qh))
        s_hot = K0[hot_idx] @ qh
        m_hot = float(np.max(s_hot))
        w_hot = np.exp(s_hot - m_hot)
        A_hot = float(np.sum(w_hot))
        N_hot = w_hot @ V0[hot_idx]
        yA = N_hot / A_hot
        z = d_coef * yA
        R = tau * float(np.linalg.norm(z))
        rhs_slack = A_hot * R

        # Exact full attention reference y_true
        s_all = K0 @ qh
        m_all = float(np.max(s_all))
        w_all = np.exp(s_all - m_all)
        y_true = (w_all @ V0) / float(np.sum(w_all))
        rel_err_stage0 = float(np.linalg.norm(y_true - z) / np.linalg.norm(y_true)) if np.linalg.norm(y_true) > 0 else 0.0

        # True per-page weights & 64D residuals on common shift m_hot
        s_true = np.einsum("pnc,c->pn", K_cold, qh)
        t_sc = s_true - m_hot
        w_true = np.where(t_sc <= -708.0, 0.0, np.exp(np.minimum(t_sc, 600.0)))
        W_true = np.sum(w_true, axis=1)
        N_true = np.einsum("pn,pnc->pc", w_true, V_cold)
        true_res_f64 = np.linalg.norm(N_true - W_true[:, None] * c_exact, axis=1)
        true_res_bf16 = np.linalg.norm(N_true - W_true[:, None] * c_bf16, axis=1)

        if exact_k_mode:
            # Hot-K Cold-V mode: exact K scores (tiny 1e-13 outward pad for FP64 dot/exp rounding)
            u_arr = np.where(t_sc <= -708.0, 3.32e-308, np.exp(np.minimum(t_sc + 1e-12, 600.0)))
            l_arr = np.where(t_sc <= -708.0, 0.0, np.exp(np.minimum(t_sc - 1e-12, 600.0)))
            l_arr = np.minimum(l_arr, u_arr)
        else:
            # Shadow4 Cold-KV mode: 4-bit quantized K bounds
            s_sh = np.einsum("pnc,c->pn", K_tilde, qh)
            eta_l1 = half_sig @ np.abs(qh)
            eta_l2 = qn * eps_j
            eta = np.minimum(eta_l2, eta_l1[:, None]) * (1.0 + 1e-12) + 1e-15
            u_sc = s_sh + eta - m_hot
            l_sc = s_sh - eta - m_hot
            u_arr = np.where(u_sc <= -708.0, 3.32e-308, np.exp(np.minimum(u_sc, 600.0)))
            l_arr = np.where(l_sc <= -708.0, 0.0, np.exp(np.minimum(l_sc, 600.0)))
            l_arr = np.minimum(l_arr, u_arr)

        dist_c_f64 = np.linalg.norm(d_coef * c_exact - z[None, :], axis=1)
        dist_c_bf16 = np.linalg.norm(d_coef * c_bf16 - z[None, :], axis=1)

        heads_out.append({
            "P": P, "A_hot": A_hot, "R": R, "d_coef": d_coef,
            "rhs_slack": rhs_slack, "rel_err_stage0": rel_err_stage0,
            "l": np.ascontiguousarray(l_arr, dtype=np.float64),
            "u": np.ascontiguousarray(u_arr, dtype=np.float64),
            "r_f64": np.ascontiguousarray(r_exact, dtype=np.float64),
            "delta_f64": np.ascontiguousarray(delta_f64, dtype=np.float64),
            "r_bf16": np.ascontiguousarray(r_bf16, dtype=np.float64),
            "delta_bf16": np.ascontiguousarray(delta_bf16, dtype=np.float64),
            "dist_c_f64": np.ascontiguousarray(dist_c_f64, dtype=np.float64),
            "dist_c_bf16": np.ascontiguousarray(dist_c_bf16, dtype=np.float64),
            "true_res_f64": np.ascontiguousarray(true_res_f64, dtype=np.float64),
            "true_res_bf16": np.ascontiguousarray(true_res_bf16, dtype=np.float64),
            "W_true": np.ascontiguousarray(W_true, dtype=np.float64),
        })
    return heads_out


def write_pages_bin(path: Path, heads_list):
    n_heads = len(heads_list)
    total_pages = sum(h["P"] for h in heads_list)
    # Compute summary L/U median for quick diagnostics
    lu_ratios = []
    for h in heads_list:
        L = np.sum(h["l"], axis=1)
        U = np.sum(h["u"], axis=1)
        valid = U > 0
        lu_ratios.extend((L[valid] / U[valid]).tolist())
    med_lu = float(np.median(lu_ratios)) if lu_ratios else 0.0
    with path.open("wb") as f:
        f.write(struct.pack("<4sIII", b"C2P1", n_heads, total_pages, 0))
        ofs = 0
        for h in heads_list:
            f.write(struct.pack("<IIddddd", h["P"], ofs, h["A_hot"], h["R"], h["d_coef"], h["rhs_slack"], h["rel_err_stage0"]))
            ofs += h["P"]
        for key in ("r_f64", "delta_f64", "r_bf16", "delta_bf16",
                    "dist_c_f64", "dist_c_bf16", "true_res_f64", "true_res_bf16", "W_true"):
            for h in heads_list:
                f.write(h[key].tobytes())
        for key in ("l", "u"):
            for h in heads_list:
                f.write(h[key].tobytes())
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "bytes": path.stat().st_size,
        "n_heads": n_heads,
        "total_pages": total_pages,
        "median_L_over_U": round(med_lu, 6),
    }


def main():
    out_dir = Path(__file__).resolve().parent / "fixtures_trueQ"
    out_dir.mkdir(parents=True, exist_ok=True)
    archive, unseen = vv.load_real_llm_groups()
    all_real = list(archive) + list(unseen)
    seed_pool = unseen + archive[:6]

    manifest = {}
    # 1. Real archived 176 pages (Shadow4 Cold-KV AND Exact-K Hot-K/Cold-V)
    for tag, exk in [("shadow4", False), ("exactk", True)]:
        heads = []
        for g in all_real:
            heads.extend(extract_head_pages(g["K"], g["V"], g["Q"], int(g.get("sink", 4)), int(g["P"]), exact_k_mode=exk))
        fn = f"real_archived_176pages_{tag}.bin"
        manifest[fn] = write_pages_bin(out_dir / fn, heads)

    # 2. Real-SmolLM2-derived 16K (P=128) & 32K (P=256) across 3 regimes x 3 seeds (BOTH Shadow4 & Exact-K!)
    for label, P in [("lc16k_P128", 128), ("lc32k_P256", 256)]:
        for regime in ("LC_Realistic", "LC_AdvSpiky", "LC_Flat"):
            for tag, exk in [("shadow4", False), ("exactk", True)]:
                heads_reg = []
                for seed in (101, 202, 303):
                    fx = vv.build_long_context_fixture(seed_pool, P, regime, seed)
                    heads_reg.extend(extract_head_pages(fx["K"], fx["V"], fx["Q"], 4, P, exact_k_mode=exk))
                fn = f"{label}_{regime}_{tag}.bin"
                manifest[fn] = write_pages_bin(out_dir / fn, heads_reg)

    (out_dir / "fixtures_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
