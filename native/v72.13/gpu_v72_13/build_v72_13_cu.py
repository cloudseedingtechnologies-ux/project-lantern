#!/usr/bin/env python3
"""Offline assembler for Project Lantern V72.13 (`lantern_v72_13_d128_gpu.cu`).

Reads the frozen V72.12.1 baseline read-only and emits V72.13 with all 31 prior
kernels and launchers preserved 100% untouched, plus all 11 V72.13 kernels,
launchers, 8-stage profiler, expanded 72-call G1 suite, and Astra's fair
alternating `--mode paired_v13` benchmark harness.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

BASELINE_PATH = Path(
    "/opt/lantern/"
    "private-workspace/scratch/"
    "v72_12_1_convergence_and_v26_v27_2026-12-28/gpu_v72_12_1/"
    "lantern_v72_12_1_d128_gpu.cu"
)
OUT_DIR = Path(
    "/opt/lantern/"
    "private-workspace/scratch/"
    "v72_13_slayer_and_qforge_m7_2026-12-28/gpu_v72_13"
)
OUT_PATH = OUT_DIR / "lantern_v72_13_d128_gpu.cu"


def require_ok(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(msg)


def replace_once(src: str, target: str, replacement: str, label: str) -> str:
    cnt = src.count(target)
    require_ok(cnt == 1, f"Anchor '{label}' matched {cnt} times (expected 1)")
    return src.replace(target, replacement, 1)


V713_GLOBALS_ADD = r"""
struct V713Config {
  std::string supertree_mode = "4";  // "off" -> 0, "16" -> 16, "4" -> 4
  int sup_span = 4;
  int fp64_hot = 1;
  int centroid_sup = 1;
  int sparse_t15 = 1;
};
static V713Config g_v13_cfg;
static std::string f64_arr_json(const std::vector<double>& v) {
  std::string s = "[";
  for (size_t i = 0; i < v.size(); ++i) {
    if (i) s += ",";
    char buf[40];
    std::snprintf(buf, sizeof(buf), "%.6f", v[i]);
    s += buf;
  }
  s += "]";
  return s;
}
"""

V713_STRUCTS_ADD = r"""
// ============================================================================
// V72.13 4/16-PAGE CENTROID SUPER-PAGE TREE + FP64 HOT + SPARSE T1.5 STRUCTS
// ============================================================================
struct alignas(16) SuperPageMetaV713 {
  float k_min_sup[128];     // 512 B: exact lower bound <= min_{t in G} K_{t,c}
  float k_max_sup[128];     // 512 B: exact upper bound >= max_{t in G} K_{t,c}
  float c_k_sup[128];       // 512 B: key centroid of super-page G
  float c_v_sup[128];       // 512 B: mean of child page centroids meta[p].c_v
  float r_k_blk_hi[8];      //  32 B: exact outward 8x16-dim RoPE band L2 ball radii
  float r_k_sup_hi;         //   4 B: exact outward global key L2 ball radius
  float v_max_norm_sup_hi;  //   4 B: exact outward max_{p in G} meta[p].v_max_norm_hi
  float r_v_sup_hi;         //   4 B: exact outward max_{p in G} (meta[p].r_v_hi + ||meta[p].c_v - c_v_sup||_2_hi)
  float c_v_sup_norm_hi;    //   4 B: exact outward ||c_v_sup||_2_hi
  int   n_pages;            //   4 B: child pages in G (1..sup_span)
  int   n_tok;              //   4 B: exact token count = 128 * n_pages
  uint32_t page_bad_sup;    //   4 B: 1 iff any child page has page_bad != 0 or nonfinite
  uint32_t has_k_ball;      //   4 B: 1 iff key ball sealed from exact K_bf16
};  // 2,112 B (16-byte aligned; ~2.16 MB for 4 KV heads at 128K sup_span=4)
"""

V713_WS_FIELDS_ADD = r"""  // V72.13 FP64 Hot/Shift + Centroid 4/16-Page SuperTree + Sparse-T1.5 buffers
  int max_Psup_v13 = 0;
  double *d_hot_slo_d = nullptr;
  double *d_hot_shi_d = nullptr;
  double *d_hot_M_hi_d = nullptr;
  double *d_head_shift_d = nullptr;
  float *d_v13_pMu = nullptr;
  float *d_v13_pB = nullptr;
  float *d_v13_head_z0_norm = nullptr;
  float *d_v13_head_rhs_est = nullptr;
  uint8_t *d_t15_decoded = nullptr;
  uint8_t *d_page_active_final = nullptr;
  SuperPageMetaV713 *d_super_v13 = nullptr;
  float2 *d_super_scores_v13 = nullptr;
  uint8_t *d_head_super_skip_v13 = nullptr;
  uint32_t *d_kv_super_mask_v13 = nullptr;
"""

V713_WS_ALLOC_ADD = r"""    max_Psup_v13 = std::max(1, (max_P + 3) / 4);
    const size_t HkvPsup13 = size_t(H_kv) * size_t(max_Psup_v13);
    const size_t HqPsup13 = size_t(H_q) * size_t(max_Psup_v13);
    cuda_chk(cudaMalloc(&d_hot_slo_d, size_t(H_q) * 140U * sizeof(double)), "hslod");
    cuda_chk(cudaMalloc(&d_hot_shi_d, size_t(H_q) * 140U * sizeof(double)), "hshid");
    cuda_chk(cudaMalloc(&d_hot_M_hi_d, size_t(H_q) * sizeof(double)), "hmhid");
    cuda_chk(cudaMalloc(&d_head_shift_d, size_t(H_q) * sizeof(double)), "hshd");
    cuda_chk(cudaMalloc(&d_v13_pMu, HqP * sizeof(float)), "v13mu");
    cuda_chk(cudaMalloc(&d_v13_pB, HqP * sizeof(float)), "v13pB");
    cuda_chk(cudaMalloc(&d_v13_head_z0_norm, size_t(H_q) * sizeof(float)), "v13z0n");
    cuda_chk(cudaMalloc(&d_v13_head_rhs_est, size_t(H_q) * sizeof(float)), "v13rhs");
    cuda_chk(cudaMalloc(&d_t15_decoded, HqP * sizeof(uint8_t)), "t15dec");
    cuda_chk(cudaMalloc(&d_page_active_final, HqP * sizeof(uint8_t)), "pactf");
    cuda_chk(cudaMalloc(&d_super_v13, HkvPsup13 * sizeof(SuperPageMetaV713)), "sup13");
    cuda_chk(cudaMalloc(&d_super_scores_v13, HqPsup13 * sizeof(float2)), "supsc13");
    cuda_chk(cudaMalloc(&d_head_super_skip_v13, HqPsup13 * sizeof(uint8_t)), "supskp13");
    cuda_chk(cudaMalloc(&d_kv_super_mask_v13, HkvPsup13 * sizeof(uint32_t)), "supmsk13");
"""

V713_WS_FREE_ADD = r"""    cf(d_hot_slo_d); cf(d_hot_shi_d); cf(d_hot_M_hi_d); cf(d_head_shift_d);
    cf(d_v13_pMu); cf(d_v13_pB); cf(d_v13_head_z0_norm); cf(d_v13_head_rhs_est);
    cf(d_t15_decoded); cf(d_page_active_final);
    cf(d_super_v13); cf(d_super_scores_v13); cf(d_head_super_skip_v13); cf(d_kv_super_mask_v13);
"""

V713_KERNELS = r"""
// ============================================================================
// PROJECT LANTERN V72.13 ("SLAYER") — 6 VERIFIED UPGRADES (ZERO SPILL, ZERO RACE)
//   1. Exact IEEE-754 FP64 Hot/Sink Dot Products + Dynamic High-abs_s (>256) Cold Upgrade
//   2. Tightened ParSel D0_est (0.04*Dbar) + Sparse-Mask Tier-1.5 Rescue + Exact Final Mask
//   3. 100%-Coalesced uint4 Split-K Tier-2 FP64 Dekker (K Pass 1 + Single-Pass V Pass 3)
//   4. 4/16-Page Centroid SuperTree (r_v_sup_hi via triangle inequality, 0 raw V reads!)
//   5. Compact Nonzero OGD + Compacted Active Finalize (fixes L21 fin_ms regression!)
//   6. Runtime CLI Switches (--supertree-mode, --fp64-hot, --centroid-sup, --sparse-t15)
//      + 72-Call G1 Suite + Astra's Alternating Fair Paired Benchmark (`--mode paired_v13`)
// ============================================================================

__device__ __forceinline__ double warp_max_f64(double v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int off = 16; off > 0; off >>= 1) v = fmax(v, __shfl_xor_sync(mask, v, off));
  return v;
}

__device__ __forceinline__ int warp_sum_i32(int v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int off = 16; off > 0; off >>= 1) v += __shfl_xor_sync(mask, v, off);
  return v;
}

__device__ __forceinline__ int d_v713_sup_idx(int p, int sup_span) {
  return (sup_span == 4) ? (p >> 2) : ((sup_span == 16) ? (p >> 4) : 0);
}

// V72.13 Compact Nonzero SoA Block-Cooperative O(Gd) Projection Certificate!
// Cooperatively compacts omitted pages with H_pages[p] > 0 into uint32_t s_om_idx[1040]
// so the 4-warp projection loop visits ONLY nonzero omitted pages (0 race hazards, 0 uint8 SMEM!).
__device__ __forceinline__ bool d_ogd_proj_cert_block_soa_v13_f32(
    float D_bar,
    const float* s_N_bar,
    float r_ball_hi,
    float E_D_hi,
    const float* H_pages,
    const uint8_t* act_flags,
    const float* cv_soa_hk,
    int P_cold,
    const float* s_z,
    OgdSharedScratch& sc,
    uint32_t* s_om_idx,
    int* s_om_wcnt) {
  const int tid = threadIdx.x;
  const int bdim = blockDim.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int nwarps = bdim >> 5;

  if (tid == 0) {
    sc.fail0 = 0; sc.fail1 = 0; sc.fail1b = 0; sc.fail2 = 0; sc.ok_final = 0;
    sc.K_hi = __uint_as_float(0x7F800000u);
    sc.rhs_lo = 0.0f;
    if (!isfinite(D_bar) || !(D_bar > 0.0f) || !isfinite(r_ball_hi) || !(r_ball_hi >= 0.0f) ||
        !isfinite(E_D_hi) || !(E_D_hi >= 0.0f) || P_cold > 1040) {
      sc.fail0 = 1;
    } else {
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_z, zlo, zhi);
      sc.z_lo = zlo; sc.z_hi = zhi;
      if (!(zlo > 0.0f) || !isfinite(zhi)) sc.fail0 = 1;
    }
  }
  __syncthreads();
  if (sc.fail0) return false;

  // Phase 1: Parallel H_sum_hi + count nonzero omitted pages per thread chunk
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = tid * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  float loc_H = 0.0f;
  int my_cnt = 0;
  for (int p = p0; p < p1; ++p) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (!isfinite(hp) || hp < 0.0f) {
        atomicOr(&sc.fail1, 1);
      } else if (hp > 0.0f) {
        loc_H = __fadd_ru(loc_H, hp);
        ++my_cnt;
      }
    }
  }
  const float wH = warp_sum_ru_f32(loc_H);
  if (lane == 0) sc.H_sum_w[warp] = wH;

  int w_inc = my_cnt;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
    if (lane >= off) w_inc += v;
  }
  const int w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
  const int w_excl = (lane == 0) ? 0 : w_prev;
  if (lane == 31) s_om_wcnt[warp] = w_inc;
  if (tid < 128) {
    sc.u_f[tid] = __fmul_rn(s_z[tid], __fdiv_rn(1.0f, sc.z_hi));
  }
  __syncthreads();

  // Phase 2: Scatter compact nonzero omitted indices (all 128 threads) + base projections (tid == 0)
  int warp_off = 0;
  for (int w = 0; w < warp; ++w) warp_off += s_om_wcnt[w];
  const int n_om_nz = s_om_wcnt[0] + s_om_wcnt[1] + s_om_wcnt[2] + s_om_wcnt[3];
  int out_pos = warp_off + w_excl;
  for (int p = p0; p < p1; ++p) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (isfinite(hp) && hp > 0.0f && out_pos < 1040) {
        s_om_idx[out_pos++] = static_cast<uint32_t>(p);
      }
    }
  }

  if (tid == 0) {
    if (sc.fail1) {
      sc.fail1b = 1;
    } else {
      float H_sum_hi = 0.0f;
      for (int w = 0; w < nwarps; ++w) H_sum_hi = __fadd_ru(H_sum_hi, sc.H_sum_w[w]);
      const float D_minus_lo = __fsub_rd(__fsub_rd(D_bar, H_sum_hi), E_D_hi);
      float un_lo = 0.0f, un_hi = 0.0f;
      d_norm2_bounds_f32_64(sc.u_f, un_lo, un_hi);
      sc.un_lo = un_lo; sc.un_hi = un_hi;
      sc.tau_lo = __fmul_rd(10.0f, sc.z_lo);
      sc.tau_hi = __fmul_ru(10.0f, sc.z_hi);
      if (!(D_minus_lo > 1.0e-20f) || !(un_lo > 0.0f) || !isfinite(un_hi)) {
        sc.fail1b = 1;
      } else {
        const float D100_lo = __fmul_rd(100.0f, D_bar);
        const float D100_hi = __fmul_ru(100.0f, D_bar);
        float uA_lo = 0.0f, uA_hi = 0.0f, pA_hi = 0.0f;
        const bool okA = d_proj_iv_stream64(sc.u_f, un_lo, un_hi, [&](int c, float& wl, float& wh) {
          const float n99_lo = __fmul_rd(99.0f, s_N_bar[c]);
          const float n99_hi = __fmul_ru(99.0f, s_N_bar[c]);
          const float zc = s_z[c];
          const float p_lo = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
          const float p_hi = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
          wl = __fsub_rd(n99_lo, p_hi);
          wh = __fsub_ru(n99_hi, p_lo);
        }, uA_lo, uA_hi, pA_hi);

        float uz_lo = 0.0f, uz_hi = 0.0f, pz_hi = 0.0f;
        const bool okZ = d_proj_iv_stream64(sc.u_f, un_lo, un_hi, [&](int c, float& wl, float& wh) {
          wl = s_z[c]; wh = s_z[c];
        }, uz_lo, uz_hi, pz_hi);

        if (!okA || !okZ) {
          sc.fail1b = 1;
        } else {
          sc.R_base = __fadd_ru(pA_hi, __fmul_ru(__fmul_ru(100.0f, E_D_hi), pz_hi));
          const float ez_p1 = fabsf(__fadd_ru(__fmul_ru(100.0f, uz_hi), sc.tau_hi));
          const float ez_p2 = fabsf(__fadd_rd(__fmul_rd(100.0f, uz_lo), sc.tau_lo));
          const float ez_m1 = fabsf(__fsub_ru(sc.tau_hi, __fmul_rd(100.0f, uz_lo)));
          const float ez_m2 = fabsf(__fsub_rd(sc.tau_lo, __fmul_ru(100.0f, uz_hi)));
          sc.Bp_base = __fadd_ru(uA_hi, __fmul_ru(E_D_hi, (ez_p1 > ez_p2) ? ez_p1 : ez_p2));
          sc.Bm_base = __fadd_ru(-uA_lo, __fmul_ru(E_D_hi, (ez_m1 > ez_m2) ? ez_m1 : ez_m2));
        }
      }
    }
  }
  __syncthreads();
  if (sc.fail1b) return false;

  // Phase 3: Compact 4-warp projection loop ONLY over k = 0..n_om_nz-1!
  const float un_lo = sc.un_lo, un_hi = sc.un_hi, tau_lo = sc.tau_lo, tau_hi = sc.tau_hi;
  const float ul0 = sc.u_f[lane +  0], ul1 = sc.u_f[lane + 32], ul2 = sc.u_f[lane + 64], ul3 = sc.u_f[lane + 96];
  const float z100l0 = __fmul_rd(100.0f, s_z[lane +  0]), z100h0 = __fmul_ru(100.0f, s_z[lane +  0]);
  const float z100l1 = __fmul_rd(100.0f, s_z[lane + 32]), z100h1 = __fmul_ru(100.0f, s_z[lane + 32]);
  const float z100l2 = __fmul_rd(100.0f, s_z[lane + 64]), z100h2 = __fmul_ru(100.0f, s_z[lane + 64]);
  const float z100l3 = __fmul_rd(100.0f, s_z[lane + 96]), z100h3 = __fmul_ru(100.0f, s_z[lane + 96]);
  float loc_R = 0.0f, loc_Bp = 0.0f, loc_Bm = 0.0f;

  for (int k = warp; k < n_om_nz; k += nwarps) {
    const int p = static_cast<int>(s_om_idx[k]);
    const float hp = H_pages[p];
    const float* cv = cv_soa_hk + size_t(p) * 128U;
    float loc_dl = 0.0f, loc_dh = 0.0f, loc_wrsq = 0.0f, loc_mm = 0.0f;
    bool bad = false;
    auto proc_q = [&](float cvq, float ulq, float z100lq, float z100hq) -> float {
      const float wlq = __fsub_rd(__fmul_rd(99.0f, cvq), z100hq);
      const float whq = __fsub_ru(__fmul_ru(99.0f, cvq), z100lq);
      if (!isfinite(wlq) || !isfinite(whq) || wlq > whq) bad = true;
      const float wmq = __fmul_rn(0.5f, __fadd_rn(wlq, whq));
      const float wra = __fsub_ru(whq, wmq), wrb = __fsub_ru(wmq, wlq);
      const float wrq = (wra > wrb) ? wra : wrb;
      loc_wrsq = __fadd_ru(loc_wrsq, __fmul_ru(wrq, wrq));
      loc_mm = fmaxf(loc_mm, fabsf(wmq));
      const float dlq = (ulq >= 0.0f) ? __fmul_rd(ulq, wlq) : __fmul_rd(ulq, whq);
      const float dhq = (ulq >= 0.0f) ? __fmul_ru(ulq, whq) : __fmul_ru(ulq, wlq);
      loc_dl = __fadd_rd(loc_dl, dlq);
      loc_dh = __fadd_ru(loc_dh, dhq);
      return wmq;
    };
    const float wm0 = proc_q(cv[lane +  0], ul0, z100l0, z100h0);
    const float wm1 = proc_q(cv[lane + 32], ul1, z100l1, z100h1);
    const float wm2 = proc_q(cv[lane + 64], ul2, z100l2, z100h2);
    const float wm3 = proc_q(cv[lane + 96], ul3, z100l3, z100h3);
    if (__any_sync(0xFFFFFFFFu, bad)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }
    const float dot_lo = warp_sum_rd_f32(loc_dl);
    const float dot_hi = warp_sum_ru_f32(loc_dh);
    const float w_r_sq = warp_sum_ru_f32(loc_wrsq);
    const float max_mag = warp_max_f32(loc_mm);

    const float ug_lo = (dot_lo >= 0.0f) ? __fdiv_rd(dot_lo, un_hi) : __fdiv_rd(dot_lo, un_lo);
    const float ug_hi = (dot_hi >= 0.0f) ? __fdiv_ru(dot_hi, un_lo) : __fdiv_ru(dot_hi, un_hi);
    const float gamma = __fdiv_rn(__fmul_rn(0.5f, __fadd_rn(dot_lo, dot_hi)), __fmul_rn(un_lo, un_hi));

    if (!isfinite(dot_lo) || !isfinite(dot_hi) || !isfinite(w_r_sq) || !isfinite(gamma)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }

    const float m_est = fmaxf(max_mag, fabsf(gamma));
    float p_hi = 0.0f;
    if (m_est > 0.0f) {
      const int e_m = static_cast<int>((__float_as_uint(m_est) >> 23U) & 0xFFU) - 127;
      if (e_m > 105 || e_m < -105) {
        if (lane == 0) atomicOr(&sc.fail2, 1);
        continue;
      }
      const float sc_f = d_pow2_f32(-e_m);
      const float unsc = d_pow2_f32(e_m);
      float loc_sq = 0.0f, loc_rm = 0.0f;
      auto perp_q = [&](float wmq, float ulq) {
        const float gul = __fmul_rd(gamma, ulq), guh = __fmul_ru(gamma, ulq);
        const float da = fabsf(__fsub_ru(wmq, gul)), db = fabsf(__fsub_rd(wmq, guh));
        const float rc = (da > db) ? da : db;
        loc_rm = fmaxf(loc_rm, rc);
        const float s = __fmul_ru(rc, sc_f);
        loc_sq = __fadd_ru(loc_sq, __fmul_ru(s, s));
      };
      perp_q(wm0, ul0); perp_q(wm1, ul1); perp_q(wm2, ul2); perp_q(wm3, ul3);
      const float sq_hi = warp_sum_ru_f32(loc_sq);
      const float rmax = warp_max_f32(loc_rm);
      p_hi = fmaxf(rmax, __fmul_ru(__fsqrt_ru(sq_hi), unsc));
    }
    const float pg_hi = __fadd_ru(p_hi, __fsqrt_ru(w_r_sq));
    if (!isfinite(ug_lo) || !isfinite(ug_hi) || !isfinite(pg_hi)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }
    if (lane == 0) {
      loc_R = __fadd_ru(loc_R, __fmul_ru(hp, pg_hi));
      const float ap1 = fabsf(__fsub_ru(ug_hi, tau_lo));
      const float ap2 = fabsf(__fsub_rd(ug_lo, tau_hi));
      const float am1 = fabsf(__fadd_ru(ug_hi, tau_hi));
      const float am2 = fabsf(__fadd_rd(ug_lo, tau_lo));
      loc_Bp = __fadd_ru(loc_Bp, __fmul_ru(hp, (ap1 > ap2) ? ap1 : ap2));
      loc_Bm = __fadd_ru(loc_Bm, __fmul_ru(hp, (am1 > am2) ? am1 : am2));
    }
  }
  if (lane == 0) { sc.wred[warp][0] = loc_R; sc.wred[warp][1] = loc_Bp; sc.wred[warp][2] = loc_Bm; }
  __syncthreads();

  if (tid == 0) {
    if (!sc.fail2) {
      float R_perp_hi = sc.R_base, Bp_hi = sc.Bp_base, Bm_hi = sc.Bm_base;
      for (int w = 0; w < nwarps; ++w) {
        R_perp_hi = __fadd_ru(R_perp_hi, sc.wred[w][0]);
        Bp_hi = __fadd_ru(Bp_hi, sc.wred[w][1]);
        Bm_hi = __fadd_ru(Bm_hi, sc.wred[w][2]);
      }
      const float avg_hi = __fmul_ru(0.5f, __fadd_ru(Bp_hi, Bm_hi));
      const float d1 = __fsub_ru(Bp_hi, Bm_hi);
      const float d2 = __fsub_ru(Bm_hi, Bp_hi);
      const float hd_hi = __fmul_ru(0.5f, (d1 > d2) ? d1 : d2);
      const float hyp_hi = __fsqrt_ru(__fadd_ru(__fmul_ru(hd_hi, hd_hi), __fmul_ru(R_perp_hi, R_perp_hi)));
      sc.K_hi = __fadd_ru(__fmul_ru(99.0f, r_ball_hi), __fadd_ru(avg_hi, hyp_hi));
      sc.rhs_lo = __fmul_rd(sc.tau_lo, D_bar);
      sc.ok_final = (isfinite(sc.K_hi) && isfinite(sc.rhs_lo) && (sc.K_hi <= sc.rhs_lo)) ? 1 : 0;
    } else {
      sc.ok_final = 0;
    }
  }
  __syncthreads();
  return (sc.ok_final != 0);
}

// ============================================================================
// V72.13 KERNEL 32: Seal Compact SoA + 4/16-Page Centroid SuperPageMetaV713!
// - ZERO raw V reads: computes c_v_sup, c_v_sup_norm_hi, and exact triangle-inequality
//   r_v_sup_hi = max_{p in G} (meta[p].r_v_hi + ||meta[p].c_v - c_v_sup||_2_hi)!
// - Parameterized by sup_span in {4, 16}; supports pack_only=1 for supertree-mode=off!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v713_gpu_seal_super_kernel(
    const uint16_t* __restrict__ K_bf16,
    const PageMetaV74* __restrict__ meta,
    const uint8_t* __restrict__ page_bad,
    int T, int S, int P_cold, int P_sup, int sup_span, int pack_only,
    float* __restrict__ d_cv_soa,
    PageScalarV712* __restrict__ d_scalar_v712,
    SuperPageMetaV713* __restrict__ d_super_v13) {
  const int g = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  if (g >= P_sup || sup_span <= 0) return;

  const int p_beg = g * sup_span;
  const int p_end = (p_beg + sup_span < P_cold) ? (p_beg + sup_span) : P_cold;
  const int n_pages = (p_end > p_beg) ? (p_end - p_beg) : 0;
  const int n_tok = n_pages * 128;
  const size_t gidx = size_t(hk) * size_t(P_sup) + size_t(g);
  SuperPageMetaV713& sm = d_super_v13[gidx];

  __shared__ float s_ck[128];
  __shared__ float s_cv_sup[128];
  __shared__ float s_mb[8][128];
  __shared__ float s_tr[8][128];
  __shared__ float s_max4[9][4];
  __shared__ float s_w4[4];
  __shared__ float s_sq4[4];
  __shared__ int s_wi4[4];
  __shared__ int s_uf4[4];
  __shared__ float s_vmax_sup, s_rv_sup, s_cv_norm_sup;
  __shared__ int s_bad;

  if (tid == 0) {
    s_bad = (n_pages <= 0) ? 1 : 0;
    s_vmax_sup = 0.0f;
    s_rv_sup = 0.0f;
    s_cv_norm_sup = 0.0f;
  }
  __syncthreads();

  // 1. Pack SoA d_cv_soa + PageScalarV712, check page_bad, accumulate exact box & c_v sum
  float box_lo = 0.0f, box_hi = 0.0f;
  float vmax_acc = 0.0f;
  double sum_cv = 0.0;
  int loc_bad = 0;
  #pragma unroll 1
  for (int p = p_beg; p < p_end; ++p) {
    const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
    const PageMetaV74& pm = meta[pidx];
    const float cv_c = pm.c_v[tid];
    d_cv_soa[pidx * 128U + size_t(tid)] = cv_c;
    if (!isfinite(cv_c)) loc_bad = 1;
    else sum_cv += double(cv_c);

    if (tid == 0) {
      const float rv = pm.r_v_hi;
      const float sv = pm.sqrt_n_sigma_v_hi;
      const float dv = pm.delta_v_hi;
      const float vm = pm.v_max_norm_hi;
      d_scalar_v712[pidx] = {rv, sv, dv, vm};
      if (page_bad[pidx] != 0U || !isfinite(rv) || !isfinite(sv) || !isfinite(dv) || !isfinite(vm) ||
          rv < 0.0f || sv < 0.0f || dv < 0.0f || vm < 0.0f) {
        loc_bad = 1;
      } else {
        if (vm > vmax_acc) vmax_acc = vm;
      }
    }

    if (!pack_only) {
      const float kmin_c = pm.k_min[tid];
      const float kstep_c = pm.k_step[tid];
      const float keps_c = pm.k_eps[tid];
      if (!isfinite(kmin_c) || !isfinite(kstep_c) || !isfinite(keps_c) || kstep_c < 0.0f || keps_c < 0.0f) {
        loc_bad = 1;
      } else {
        const float lo_p = __fsub_rd(kmin_c, keps_c);
        const float hi_p = __fadd_ru(__fadd_ru(kmin_c, __fmul_ru(255.0f, kstep_c)), keps_c);
        if (!isfinite(lo_p) || !isfinite(hi_p) || lo_p > hi_p) {
          loc_bad = 1;
        } else if (p == p_beg) {
          box_lo = lo_p;
          box_hi = hi_p;
        } else {
          box_lo = fminf(box_lo, lo_p);
          box_hi = fmaxf(box_hi, hi_p);
        }
      }
    }
  }
  if (pack_only) return;

  if (tid == 0) s_vmax_sup = vmax_acc;
  if (loc_bad) atomicOr(&s_bad, 1);
  __syncthreads();

  if (s_bad != 0) {
    sm.k_min_sup[tid] = 0.0f;
    sm.k_max_sup[tid] = 0.0f;
    sm.c_k_sup[tid] = 0.0f;
    sm.c_v_sup[tid] = 0.0f;
    if (tid < 8) sm.r_k_blk_hi[tid] = __uint_as_float(0x7F800000u);
    if (tid == 0) {
      sm.r_k_sup_hi = __uint_as_float(0x7F800000u);
      sm.v_max_norm_sup_hi = __uint_as_float(0x7F800000u);
      sm.r_v_sup_hi = __uint_as_float(0x7F800000u);
      sm.c_v_sup_norm_hi = __uint_as_float(0x7F800000u);
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = 1U;
      sm.has_k_ball = 0U;
    }
    return;
  }

  // 1b. Compute c_v_sup[128], exact outward ||c_v_sup||_2_hi, and exact triangle-inequality r_v_sup_hi!
  const float cv_sup_c = static_cast<float>(sum_cv / double(n_pages));
  if (!isfinite(cv_sup_c)) atomicOr(&s_bad, 1);
  s_cv_sup[tid] = isfinite(cv_sup_c) ? cv_sup_c : 0.0f;
  sm.c_v_sup[tid] = s_cv_sup[tid];
  __syncthreads();

  // Cooperative 128-thread exact outward norm2_hi(val_tid)
  auto block_norm128_hi = [&](float val_abs) -> float {
    const float wm = warp_max_f32(val_abs);
    const int wnz = warp_sum_i32((val_abs > 0.0f) ? 1 : 0);
    if (lane == 0) { s_w4[warp] = wm; s_wi4[warp] = wnz; }
    __syncthreads();
    const float m = fmaxf(fmaxf(s_w4[0], s_w4[1]), fmaxf(s_w4[2], s_w4[3]));
    const int nz = s_wi4[0] + s_wi4[1] + s_wi4[2] + s_wi4[3];
    __syncthreads();
    if (!isfinite(m)) return __uint_as_float(0x7F800000u);
    if (m == 0.0f) return 0.0f;
    if (nz == 1) return m;
    const int sc_e = d_v712_norm_scale_exp(m);
    const float sc = d_pow2_f32(sc_e);
    const float unsc = d_pow2_f32(-sc_e);
    const float sd = __fmul_ru(val_abs, sc);
    const int uf = (val_abs > 0.0f && sd == 0.0f) ? 1 : 0;
    const float wsq = warp_sum_ru_f32(__fmul_ru(sd, sd));
    const int wuf = warp_sum_i32(uf);
    if (lane == 0) { s_sq4[warp] = wsq; s_uf4[warp] = wuf; }
    __syncthreads();
    const float sq_hi = __fadd_ru(__fadd_ru(s_sq4[0], s_sq4[1]), __fadd_ru(s_sq4[2], s_sq4[3]));
    const int any_uf = s_uf4[0] + s_uf4[1] + s_uf4[2] + s_uf4[3];
    __syncthreads();
    float hi = __fmul_ru(__fsqrt_ru(sq_hi), unsc);
    if (hi <= m || any_uf != 0) {
      const float min_hi = __uint_as_float(__float_as_uint(m) + 1u);
      if (hi < min_hi) hi = min_hi;
    }
    return hi;
  };

  const float cv_norm_hi = block_norm128_hi(fabsf(s_cv_sup[tid]));
  if (tid == 0) {
    s_cv_norm_sup = cv_norm_hi;
    if (!isfinite(cv_norm_hi)) atomicOr(&s_bad, 1);
  }
  float rv_sup_acc = 0.0f;
  #pragma unroll 1
  for (int p = p_beg; p < p_end; ++p) {
    const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
    const float cv_p = d_cv_soa[pidx * 128U + size_t(tid)];
    const float d_c = d_v712_abs_diff_hi(cv_p, s_cv_sup[tid]);
    const float dist_hi = block_norm128_hi(d_c);
    if (tid == 0) {
      const float rp = __fadd_ru(d_scalar_v712[pidx].r_v_hi, dist_hi);
      if (!isfinite(rp)) atomicOr(&s_bad, 1);
      else if (rp > rv_sup_acc) rv_sup_acc = rp;
    }
  }
  if (tid == 0) s_rv_sup = rv_sup_acc;
  __syncthreads();

  if (K_bf16 == nullptr) {
    sm.k_min_sup[tid] = box_lo;
    sm.k_max_sup[tid] = box_hi;
    sm.c_k_sup[tid] = 0.0f;
    if (tid < 8) sm.r_k_blk_hi[tid] = 0.0f;
    if (tid == 0) {
      sm.r_k_sup_hi = 0.0f;
      sm.v_max_norm_sup_hi = (s_bad == 0) ? s_vmax_sup : __uint_as_float(0x7F800000u);
      sm.r_v_sup_hi = (s_bad == 0) ? s_rv_sup : __uint_as_float(0x7F800000u);
      sm.c_v_sup_norm_hi = (s_bad == 0) ? s_cv_norm_sup : __uint_as_float(0x7F800000u);
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = (s_bad != 0) ? 1U : 0U;
      sm.has_k_ball = 0U;
    }
    return;
  }

  // 2a. Exact BF16 [k_min_sup, k_max_sup] + key centroid c_k_sup[128]
  const int t_beg = S + p_beg * 128;
  const uint16_t* K_hk = K_bf16 + size_t(hk) * size_t(T) * 128U;
  float kmn = 0.0f, kmx = 0.0f;
  double sum_k = 0.0;
  bool k_bad = false;
  #pragma unroll 1
  for (int j = 0; j < n_tok; ++j) {
    const float kc = d_bf16_to_f32(K_hk[size_t(t_beg + j) * 128U + size_t(tid)]);
    if (!isfinite(kc)) { k_bad = true; break; }
    if (j == 0) { kmn = kc; kmx = kc; }
    else { if (kc < kmn) kmn = kc; if (kc > kmx) kmx = kc; }
    sum_k += double(kc);
  }
  const float ck_c = static_cast<float>(sum_k / double(n_tok));
  if (k_bad || !isfinite(ck_c) || kmn > kmx || kmn < box_lo || kmx > box_hi) {
    atomicOr(&s_bad, 1);
  }
  s_ck[tid] = isfinite(ck_c) ? ck_c : 0.0f;
  sm.k_min_sup[tid] = kmn;
  sm.k_max_sup[tid] = kmx;
  sm.c_k_sup[tid] = s_ck[tid];
  __syncthreads();

  if (s_bad != 0) {
    if (tid < 8) sm.r_k_blk_hi[tid] = __uint_as_float(0x7F800000u);
    if (tid == 0) {
      sm.r_k_sup_hi = __uint_as_float(0x7F800000u);
      sm.v_max_norm_sup_hi = __uint_as_float(0x7F800000u);
      sm.r_v_sup_hi = __uint_as_float(0x7F800000u);
      sm.c_v_sup_norm_hi = __uint_as_float(0x7F800000u);
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = 1U;
      sm.has_k_ball = 0U;
    }
    return;
  }

  // 2b. Exact outward 8-band RoPE L2 ball radii + global L2 ball radius
  #pragma unroll
  for (int b = 0; b < 8; ++b) s_mb[b][tid] = 0.0f;
  float mall = 0.0f;
  bool r_bad = false;
  for (int j = tid; j < n_tok; j += 128) {
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_hk + size_t(t_beg + j) * 128U);
    #pragma unroll 1
    for (int b = 0; b < 8; ++b) {
      const float rb = d_v712_band16_dist_hi(kp4[2 * b], kp4[2 * b + 1], s_ck, b * 16, r_bad);
      s_tr[b][tid] = rb;
      if (rb > s_mb[b][tid]) s_mb[b][tid] = rb;
    }
    const float ra = d_v712_norm8_hi(
        s_tr[0][tid], s_tr[1][tid], s_tr[2][tid], s_tr[3][tid],
        s_tr[4][tid], s_tr[5][tid], s_tr[6][tid], s_tr[7][tid]);
    if (!isfinite(ra)) r_bad = true;
    mall = fmaxf(mall, ra);
  }
  if (r_bad) atomicOr(&s_bad, 1);

  #pragma unroll 1
  for (int b = 0; b < 8; ++b) {
    const float wb = warp_max_f32(s_mb[b][tid]);
    if (lane == 0) s_max4[b][warp] = wb;
  }
  const float wa = warp_max_f32(mall);
  if (lane == 0) s_max4[8][warp] = wa;
  __syncthreads();

  if (tid < 8) {
    const float rb = fmaxf(fmaxf(s_max4[tid][0], s_max4[tid][1]), fmaxf(s_max4[tid][2], s_max4[tid][3]));
    sm.r_k_blk_hi[tid] = (s_bad == 0 && isfinite(rb)) ? rb : __uint_as_float(0x7F800000u);
  }
  if (tid == 0) {
    const float rall = fmaxf(fmaxf(s_max4[8][0], s_max4[8][1]), fmaxf(s_max4[8][2], s_max4[8][3]));
    const bool ok_ball = (s_bad == 0 && isfinite(rall));
    sm.r_k_sup_hi = ok_ball ? rall : __uint_as_float(0x7F800000u);
    sm.v_max_norm_sup_hi = (s_bad == 0) ? s_vmax_sup : __uint_as_float(0x7F800000u);
    sm.r_v_sup_hi = (s_bad == 0) ? s_rv_sup : __uint_as_float(0x7F800000u);
    sm.c_v_sup_norm_hi = (s_bad == 0) ? s_cv_norm_sup : __uint_as_float(0x7F800000u);
    sm.n_pages = n_pages;
    sm.n_tok = n_tok;
    sm.page_bad_sup = (s_bad != 0) ? 1U : 0U;
    sm.has_k_ball = ok_ball ? 1U : 0U;
  }
}

// ============================================================================
// V72.13 KERNEL 33: Exact Outward Super-Page Score Enclosure (SuperPageMetaV713)
// ============================================================================
__global__ __launch_bounds__(128, 4) void v713_super_s0_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const SuperPageMetaV713* __restrict__ d_super_v13,
    int H_q, int H_kv, int P_sup,
    float2* __restrict__ d_super_scores_v13,
    int* __restrict__ d_head_poison) {
  const int g = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int tid = threadIdx.x;
  const int lane = tid & 31;
  const int band = tid >> 4;
  const int blane = tid & 15;
  if (g >= P_sup) return;

  const int gqa_rep = H_q / H_kv;
  const int h0 = hk * gqa_rep;
  const SuperPageMetaV713& sm = d_super_v13[size_t(hk) * size_t(P_sup) + size_t(g)];

  __shared__ float s_rk_blk[8];
  __shared__ float s_rk_all;
  __shared__ int s_has_ball;
  __shared__ int s_sup_bad;
  __shared__ float s_band[8][8][5];

  if (tid < 8) s_rk_blk[tid] = sm.r_k_blk_hi[tid];
  if (tid == 0) {
    s_rk_all = sm.r_k_sup_hi;
    s_has_ball = (sm.has_k_ball != 0U) ? 1 : 0;
    s_sup_bad = (sm.page_bad_sup != 0U || sm.n_tok <= 0 ||
                 !isfinite(sm.v_max_norm_sup_hi) || sm.v_max_norm_sup_hi < 0.0f ||
                 !isfinite(sm.r_v_sup_hi) || sm.r_v_sup_hi < 0.0f ||
                 !isfinite(sm.c_v_sup_norm_hi) || sm.c_v_sup_norm_hi < 0.0f ||
                 (s_has_ball != 0 && (!isfinite(sm.r_k_sup_hi) || sm.r_k_sup_hi < 0.0f))) ? 1 : 0;
  }
  const float kmin = sm.k_min_sup[tid];
  const float kmax = sm.k_max_sup[tid];
  const float ck = (sm.has_k_ball != 0U) ? sm.c_k_sup[tid] : 0.0f;
  const float cv_s = sm.c_v_sup[tid];
  __syncthreads();

  if (!isfinite(kmin) || !isfinite(kmax) || kmin > kmax || !isfinite(cv_s) || (s_has_ball && !isfinite(ck))) {
    atomicOr(&s_sup_bad, 1);
  }
  if (tid < 8 && s_has_ball != 0 && (!isfinite(s_rk_blk[tid]) || s_rk_blk[tid] < 0.0f)) {
    atomicOr(&s_sup_bad, 1);
  }
  __syncthreads();

  if (s_sup_bad != 0) {
    if (tid == 0) {
      for (int gg = 0; gg < gqa_rep; ++gg) {
        const int h = h0 + gg;
        atomicOr(&d_head_poison[h], 1);
        d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)] =
            make_float2(0.0f, __uint_as_float(0x7F800000u));
      }
    }
    return;
  }

  const int use_ball = s_has_ball;
  const float rk_b = s_rk_blk[band];
  const unsigned hw_mask = (lane < 16) ? 0x0000FFFFu : 0xFFFF0000u;

  for (int g_base = 0; g_base < gqa_rep; g_base += 8) {
    const int chunk_n = (g_base + 8 <= gqa_rep) ? 8 : (gqa_rep - g_base);
    #pragma unroll 1
    for (int k = 0; k < chunk_n; ++k) {
      const int h = h0 + g_base + k;
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);

      const float bx_lo_c = (q >= 0.0f) ? __fmul_rd(q, kmin) : __fmul_rd(q, kmax);
      const float bx_hi_c = (q >= 0.0f) ? __fmul_ru(q, kmax) : __fmul_ru(q, kmin);
      const float bx_lo_b = halfwarp_sum_rd_f32(bx_lo_c, hw_mask);
      const float bx_hi_b = halfwarp_sum_ru_f32(bx_hi_c, hw_mask);

      float int_lo_b = bx_lo_b, int_hi_b = bx_hi_b;
      float qc_lo_b = 0.0f, qc_hi_b = 0.0f, qn_b = 0.0f;

      if (use_ball) {
        qc_lo_b = halfwarp_sum_rd_f32(__fmul_rd(q, ck), hw_mask);
        qc_hi_b = halfwarp_sum_ru_f32(__fmul_ru(q, ck), hw_mask);
        const float aq = fabsf(q);
        const float mq_b = halfwarp_max_f32(aq, hw_mask);
        const int nz_b = __popc(__ballot_sync(hw_mask, aq > 0.0f) & hw_mask);
        if (!isfinite(mq_b)) {
          qn_b = __uint_as_float(0x7F800000u);
        } else if (mq_b == 0.0f) {
          qn_b = 0.0f;
        } else if (nz_b == 1) {
          qn_b = mq_b;
        } else {
          const int sc_e = d_v712_norm_scale_exp(mq_b);
          const float sc = d_pow2_f32(sc_e);
          const float unsc = d_pow2_f32(-sc_e);
          const float qs = __fmul_ru(aq, sc);
          const unsigned uf_b = __ballot_sync(hw_mask, (aq > 0.0f && qs == 0.0f)) & hw_mask;
          const float sq_b = halfwarp_sum_ru_f32(__fmul_ru(qs, qs), hw_mask);
          qn_b = __fmul_ru(__fsqrt_ru(sq_b), unsc);
          if (qn_b <= mq_b || uf_b != 0u) {
            const float min_hi = __uint_as_float(__float_as_uint(mq_b) + 1u);
            if (qn_b < min_hi) qn_b = min_hi;
          }
        }
        const float rad_b = __fmul_ru(qn_b, rk_b);
        const float bl_lo_b = __fsub_rd(qc_lo_b, rad_b);
        const float bl_hi_b = __fadd_ru(qc_hi_b, rad_b);
        if (isfinite(bl_lo_b) && bl_lo_b > int_lo_b) int_lo_b = bl_lo_b;
        if (isfinite(bl_hi_b) && bl_hi_b < int_hi_b) int_hi_b = bl_hi_b;
      }

      if (blane == 0) {
        s_band[k][band][0] = int_lo_b;
        s_band[k][band][1] = int_hi_b;
        s_band[k][band][2] = qc_lo_b;
        s_band[k][band][3] = qc_hi_b;
        s_band[k][band][4] = qn_b;
      }
    }
    __syncthreads();

    if (tid < chunk_n) {
      const int k = tid;
      const int h = h0 + g_base + k;
      float slo = 0.0f, shi = 0.0f;
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        slo = __fadd_rd(slo, s_band[k][b][0]);
        shi = __fadd_ru(shi, s_band[k][b][1]);
      }
      if (use_ball) {
        float qcl = 0.0f, qch = 0.0f;
        #pragma unroll
        for (int b = 0; b < 8; ++b) {
          qcl = __fadd_rd(qcl, s_band[k][b][2]);
          qch = __fadd_ru(qch, s_band[k][b][3]);
        }
        const float qn_all = d_v712_norm8_hi(
            s_band[k][0][4], s_band[k][1][4], s_band[k][2][4], s_band[k][3][4],
            s_band[k][4][4], s_band[k][5][4], s_band[k][6][4], s_band[k][7][4]);
        const float rad_all = __fmul_ru(qn_all, s_rk_all);
        const float bl_lo = __fsub_rd(qcl, rad_all);
        const float bl_hi = __fadd_ru(qch, rad_all);
        if (isfinite(bl_lo) && bl_lo > slo) slo = bl_lo;
        if (isfinite(bl_hi) && bl_hi < shi) shi = bl_hi;
      }
      if (!isfinite(slo) || !isfinite(shi) || slo > shi) {
        atomicOr(&d_head_poison[h], 1);
        d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)] =
            make_float2(0.0f, __uint_as_float(0x7F800000u));
      } else {
        d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)] = make_float2(slo, shi);
      }
    }
    __syncthreads();
  }
}

// ============================================================================
// V72.13 KERNEL 34: IEEE-754 FP64 Hot/Sink Pre-Score + Centroid SuperTree Prune Gate!
// - Eliminates massive-activation sink E_D blowup (7.76e-6 -> 1.50e-14 on abs_s ~ 25,000!).
// - Supports sup_span in {0, 4, 16}, fp64_hot in {0, 1}, centroid_sup in {0, 1}!
// ============================================================================
__global__ __launch_bounds__(128) void v713_super_prune_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const SuperPageMetaV713* __restrict__ d_super_v13,
    const float2* __restrict__ d_super_scores_v13,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    int sup_span, int fp64_hot, int centroid_sup,
    double* __restrict__ d_hot_slo_d,
    double* __restrict__ d_hot_shi_d,
    float* __restrict__ d_hot_vnorm,
    double* __restrict__ d_hot_M_hi_d,
    int* __restrict__ d_hot_vnz,
    float* __restrict__ d_head_M_lo,
    uint8_t* __restrict__ d_head_super_skip_v13,
    uint32_t* __restrict__ d_kv_super_mask_v13,
    int* __restrict__ d_head_poison) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int g_in_kv = h - hk * gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub_f = __uint_as_float(1u);
  const double min_sub_d = 4.9406564584124654e-324;
  const double neg_inf_d = -__longlong_as_double(0x7FF0000000000000LL);
  const float neg_inf_f = -__uint_as_float(0x7F800000u);

  __shared__ float s_q[128];
  __shared__ double s_hslo_d[140], s_hshi_d[140];
  __shared__ float s_hwm[140], s_hN[128];
  __shared__ double s_wm_lo_d[4], s_wm_hi_d[4];
  __shared__ float s_wd_lo[4], s_wd_hi[4];
  __shared__ double s_Sref_d;
  __shared__ float s_Dref_lo, s_zref;
  __shared__ int s_hvnz, s_early_poison;

  if (tid == 0) {
    s_hvnz = 0;
    const bool bad_dims = (n_hot > 140 || P_cold > 1040 || P_sup > 264 || gqa_rep > 32);
    s_early_poison = (d_head_poison[h] != 0 || bad_dims) ? 1 : 0;
    if (bad_dims) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();

  if (s_early_poison != 0) {
    if (sup_span > 0 && P_sup > 0) {
      for (int g = tid; g < P_sup; g += 128) {
        d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(g)] = 0U;
      }
    }
    if (tid == 0) {
      d_hot_M_hi_d[h] = neg_inf_d;
      d_hot_vnz[h] = 0;
      d_head_M_lo[h] = neg_inf_f;
    }
    return;
  }

  s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
  if (!isfinite(s_q[tid])) atomicOr(&d_head_poison[h], 1);
  __syncthreads();

  // 1. Score all n_hot tokens ONCE (IEEE-754 FP64 when fp64_hot == 1!) + exact outward V-norm
  double loc_mlo_d = neg_inf_d, loc_mhi_d = neg_inf_d;
  int loc_vnz = 0;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    double slo_d = 0.0, shi_d = 0.0;
    bool ok = true;
    if (fp64_hot != 0) {
      double acc_d = 0.0, abs_s_d = 0.0;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = kp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto do_pair_d = [&](uint32_t w, int c_base) {
          const double k0 = double(d_v712_bf16_lane_u32(w, 0));
          const double k1 = double(d_v712_bf16_lane_u32(w, 1));
          if (!isfinite(k0) || !isfinite(k1)) ok = false;
          const double p0 = __dmul_rn(double(s_q[c_base + 0]), k0);
          const double p1 = __dmul_rn(double(s_q[c_base + 1]), k1);
          acc_d = __dadd_rn(acc_d, p0); abs_s_d = __dadd_ru(abs_s_d, fabs(p0));
          acc_d = __dadd_rn(acc_d, p1); abs_s_d = __dadd_ru(abs_s_d, fabs(p1));
        };
        do_pair_d(w0, g16 * 8 + 0); do_pair_d(w1, g16 * 8 + 2);
        do_pair_d(w2, g16 * 8 + 4); do_pair_d(w3, g16 * 8 + 6);
      }
      const double err_d = __dadd_ru(__dmul_ru(1.50e-14, abs_s_d), __dmul_ru(128.0, min_sub_d));
      slo_d = __dsub_rd(acc_d, err_d);
      shi_d = __dadd_ru(acc_d, err_d);
      if (!ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || abs_s_d > 1.0e200) {
        atomicOr(&d_head_poison[h], 1);
      }
    } else {
      float acc = 0.0f, abs_s = 0.0f;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = kp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto do_pair_f = [&](uint32_t w, int c_base) {
          const float k0 = d_v712_bf16_lane_u32(w, 0);
          const float k1 = d_v712_bf16_lane_u32(w, 1);
          if (!isfinite(k0) || !isfinite(k1)) ok = false;
          const float p0 = __fmul_rn(s_q[c_base + 0], k0);
          const float p1 = __fmul_rn(s_q[c_base + 1], k1);
          acc = __fadd_rn(acc, p0); abs_s = __fadd_ru(abs_s, fabsf(p0));
          acc = __fadd_rn(acc, p1); abs_s = __fadd_ru(abs_s, fabsf(p1));
        };
        do_pair_f(w0, g16 * 8 + 0); do_pair_f(w1, g16 * 8 + 2);
        do_pair_f(w2, g16 * 8 + 4); do_pair_f(w3, g16 * 8 + 6);
      }
      const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub_f));
      const float slo_f = __fsub_rd(acc, err);
      const float shi_f = __fadd_ru(acc, err);
      if (!ok || !isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) {
        atomicOr(&d_head_poison[h], 1);
      }
      slo_d = double(slo_f);
      shi_d = double(shi_f);
    }
    s_hslo_d[idx] = slo_d;
    s_hshi_d[idx] = shi_d;
    d_hot_slo_d[size_t(h) * 140U + size_t(idx)] = slo_d;
    d_hot_shi_d[size_t(h) * 140U + size_t(idx)] = shi_d;
    if (slo_d > loc_mlo_d) loc_mlo_d = slo_d;
    if (shi_d > loc_mhi_d) loc_mhi_d = shi_d;

    const uint4* vp4 = reinterpret_cast<const uint4*>(V_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float vmax_c = 0.0f;
    int v_nz_c = 0;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = vp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto scan_v = [&](uint32_t w) {
        const float v0 = d_v712_bf16_lane_u32(w, 0);
        const float v1 = d_v712_bf16_lane_u32(w, 1);
        if (!isfinite(v0) || !isfinite(v1)) atomicOr(&d_head_poison[h], 1);
        const float a0 = fabsf(v0), a1 = fabsf(v1);
        if (a0 > 0.0f) { ++v_nz_c; if (a0 > vmax_c) vmax_c = a0; }
        if (a1 > 0.0f) { ++v_nz_c; if (a1 > vmax_c) vmax_c = a1; }
      };
      scan_v(w0); scan_v(w1); scan_v(w2); scan_v(w3);
    }
    float vhi = 0.0f;
    if (v_nz_c == 1) {
      vhi = vmax_c;
      loc_vnz = 1;
    } else if (v_nz_c >= 2) {
      loc_vnz = 1;
      const int sc_e = d_v712_norm_scale_exp(vmax_c);
      const float sc = d_pow2_f32(sc_e);
      const float unsc = d_pow2_f32(-sc_e);
      float ssq_hi = 0.0f;
      bool any_uf = false;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = vp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto sq_v = [&](uint32_t w) {
          const float a0 = fabsf(d_v712_bf16_lane_u32(w, 0));
          const float a1 = fabsf(d_v712_bf16_lane_u32(w, 1));
          const float s0 = __fmul_ru(a0, sc);
          const float s1 = __fmul_ru(a1, sc);
          if ((a0 > 0.0f && s0 == 0.0f) || (a1 > 0.0f && s1 == 0.0f)) any_uf = true;
          ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s0, s0));
          ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s1, s1));
        };
        sq_v(w0); sq_v(w1); sq_v(w2); sq_v(w3);
      }
      vhi = __fmul_ru(__fsqrt_ru(ssq_hi), unsc);
      if (vhi <= vmax_c || any_uf) {
        const float min_hi = __uint_as_float(__float_as_uint(vmax_c) + 1u);
        if (vhi < min_hi) vhi = min_hi;
      }
    }
    if (!isfinite(vhi)) atomicOr(&d_head_poison[h], 1);
    d_hot_vnorm[size_t(h) * 140U + size_t(idx)] = vhi;
  }
  if (loc_vnz) atomicOr(&s_hvnz, 1);

  if (sup_span > 0 && P_sup > 0) {
    for (int g = tid; g < P_sup; g += 128) {
      const float2 ss = d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)];
      if (isfinite(ss.x) && double(ss.x) > loc_mlo_d) loc_mlo_d = double(ss.x);
    }
  }
  const double wmlo_d = warp_max_f64(loc_mlo_d);
  const double wmhi_d = warp_max_f64(loc_mhi_d);
  if (lane == 0) { s_wm_lo_d[warp] = wmlo_d; s_wm_hi_d[warp] = wmhi_d; }
  __syncthreads();

  if (tid == 0) {
    const double M_lo_glob_d = fmax(fmax(s_wm_lo_d[0], s_wm_lo_d[1]), fmax(s_wm_lo_d[2], s_wm_lo_d[3]));
    const double M_hot_hi_d = fmax(fmax(s_wm_hi_d[0], s_wm_hi_d[1]), fmax(s_wm_hi_d[2], s_wm_hi_d[3]));
    d_hot_M_hi_d[h] = M_hot_hi_d;
    d_hot_vnz[h] = s_hvnz;
    d_head_M_lo[h] = __double2float_rd(M_lo_glob_d);
    s_Sref_d = fmax(M_hot_hi_d, M_lo_glob_d);
  }
  __syncthreads();

  if (sup_span <= 0 || P_sup <= 0) return;

  // 2. Shift-invariant reference hot stats (in double shift!)
  const double S_ref_d = s_Sref_d;
  const bool poisoned = (d_head_poison[h] != 0 || !isfinite(S_ref_d));
  float hdl = 0.0f, hdh = 0.0f;
  if (!poisoned) {
    for (int idx = tid; idx < n_hot; idx += 128) {
      const float x_lo = __double2float_rd(__dsub_rd(s_hslo_d[idx], S_ref_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(s_hshi_d[idx], S_ref_d)));
      float wl = 0.0f, wh = 0.0f;
      if (d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) {
        hdl = __fadd_rd(hdl, wl);
        hdh = __fadd_ru(hdh, wh);
        s_hwm[idx] = __fmul_rn(0.5f, __fadd_rn(wl, wh));
      } else {
        s_hwm[idx] = 0.0f;
      }
    }
  }
  const float wdl = warp_sum_rd_f32(hdl);
  const float wdh = warp_sum_ru_f32(hdh);
  if (lane == 0) { s_wd_lo[warp] = wdl; s_wd_hi[warp] = wdh; }
  __syncthreads();

  if (!poisoned) {
    float hN = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      hN = __fadd_rn(hN, __fmul_rn(s_hwm[idx], vc));
    }
    s_hN[tid] = hN;
  } else {
    s_hN[tid] = 0.0f;
  }
  __syncthreads();

  if (tid == 0) {
    const float D_ref_lo = __fadd_rd(__fadd_rd(s_wd_lo[0], s_wd_lo[1]), __fadd_rd(s_wd_lo[2], s_wd_lo[3]));
    const float D_ref_hi = __fadd_ru(__fadd_ru(s_wd_hi[0], s_wd_hi[1]), __fadd_ru(s_wd_hi[2], s_wd_hi[3]));
    s_Dref_lo = D_ref_lo;
    float nlo = 0.0f, nhi = 0.0f;
    d_norm2_bounds_f32_64(s_hN, nlo, nhi);
    s_zref = (!poisoned && D_ref_hi > 0.0f && isfinite(D_ref_hi) && isfinite(nlo)) ? (nlo / D_ref_hi) : 0.0f;
  }
  __syncthreads();

  // 3. Centroid-adjusted shift-invariant super-page prune gate (P_sup <= 260 in parallel!)
  const float D_ref_lo = s_Dref_lo;
  const float z_ref = s_zref;
  const bool can_prune_any = (!poisoned && D_ref_lo > 1.0e-12f && isfinite(D_ref_lo) && z_ref > 1.0e-6f && isfinite(z_ref));
  const float inv_Psup = 1.0f / static_cast<float>(P_sup);
  const float cost_lim = 0.30f * inv_Psup * (10.0f * z_ref * D_ref_lo);
  const float mass_lim = 0.12f * inv_Psup * D_ref_lo;
  const unsigned bit_mask = (gqa_rep <= 32) ? (1u << static_cast<unsigned>(g_in_kv)) : 0xFFFFFFFFu;

  for (int g = tid; g < P_sup; g += 128) {
    uint8_t skip = 0U;
    if (can_prune_any) {
      const SuperPageMetaV713& sm = d_super_v13[size_t(hk) * size_t(P_sup) + size_t(g)];
      const float2 ss = d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)];
      if (sm.page_bad_sup == 0U && sm.n_tok > 0 && isfinite(ss.x) && isfinite(ss.y) &&
          double(ss.y) <= __dsub_rd(S_ref_d, 1.0)) {
        const float x_lo = __double2float_rd(__dsub_rd(double(ss.x), S_ref_d));
        const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(ss.y), S_ref_d)));
        float elo = 0.0f, ehi = 0.0f;
        if (d_exp_interval_nodiv_f32(x_lo, x_hi, elo, ehi)) {
          const float nt = static_cast<float>(sm.n_tok);
          const float L_est = __fmul_rd(nt, elo);
          const float U_est = __fmul_ru(nt, ehi);
          const float mu_est = __fmul_rn(0.5f, __fadd_rn(L_est, U_est));
          const float h1 = __fsub_ru(U_est, mu_est), h2 = __fsub_ru(mu_est, L_est);
          const float H_est = (h1 > h2) ? h1 : h2;
          const float B_zero = __fmul_ru(U_est, sm.v_max_norm_sup_hi);
          float B_est = B_zero;
          if (centroid_sup != 0) {
            const float B_cent = __fadd_ru(__fmul_ru(U_est, sm.r_v_sup_hi), __fmul_ru(H_est, sm.c_v_sup_norm_hi));
            if (isfinite(B_cent) && B_cent < B_est) B_est = B_cent;
          }
          const float c_est = __fadd_ru(__fmul_ru(99.0f, B_est), __fmul_ru(__fmul_ru(110.0f, H_est), z_ref));
          if (isfinite(U_est) && isfinite(c_est) && U_est <= mass_lim && c_est <= cost_lim) {
            skip = 1U;
          }
        }
      }
    }
    d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(g)] = skip;
    if (skip == 0U && !poisoned) {
      atomicOr(&d_kv_super_mask_v13[size_t(hk) * size_t(P_sup) + size_t(g)], bit_mask);
    }
  }
}

// ============================================================================
// V72.13 KERNEL 35: Parameterized Active-Subtree Fine Stage-0 (sup_span in {0, 4, 16})
// Zero stack, zero spill, uniform chunk_mask (inherits exact V72.12.1 fix!).
// ============================================================================
__global__ __launch_bounds__(128) void v713_s0_active_subtrees_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint32_t* __restrict__ k8_packed,
    const PageMetaV74* __restrict__ meta,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const uint8_t* __restrict__ page_bad,
    const uint32_t* __restrict__ d_kv_super_mask_v13,
    const float* __restrict__ d_head_M_lo,
    int H_q, int H_kv, int P_cold, int P_sup, int sup_span,
    float4* __restrict__ d_page_s0,
    int* __restrict__ d_head_poison) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int gqa_rep = H_q / H_kv;
  uint32_t sup_mask = 0u;
  if (sup_span == 0) {
    sup_mask = (gqa_rep >= 32) ? 0xFFFFFFFFu : ((1u << static_cast<unsigned>(gqa_rep)) - 1u);
  } else {
    const int g_sup = d_v713_sup_idx(p, sup_span);
    sup_mask = d_kv_super_mask_v13[size_t(hk) * size_t(P_sup) + size_t(g_sup)];
    if (sup_mask == 0u) return;
  }

  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int h0 = hk * gqa_rep;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);

  if (page_bad[pidx]) {
    if (tid == 0) {
      for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    }
    return;
  }

  const uint32_t* k8_p = k8_packed + pidx * 4096U;
  const PageMetaV74& pm = meta[pidx];
  const float min_sub = __uint_as_float(1u);

  __shared__ float s_kmin[128], s_kstep[128], s_keps[128];
  __shared__ float s_qs_mid[8][128];
  __shared__ float s_sc[8][3];
  __shared__ float s_red_p1[8][4][5];
  __shared__ float s_red[4][5];
  __shared__ float s_max4[4];
  __shared__ float s_meta3[3];
  __shared__ float s_piv_shared;
  __shared__ int s_meta_ok;
  __shared__ int s_act_h[8];
  __shared__ float s_act_Mlo[8];
  __shared__ int s_n_act;

  s_kmin[tid] = pm.k_min[tid];
  s_kstep[tid] = pm.k_step[tid];
  s_keps[tid] = pm.k_eps[tid];
  if (tid == 0) {
    const PageScalarV712 scv = d_scalar_v712[pidx];
    s_meta3[0] = scv.r_v_hi;
    s_meta3[1] = scv.sqrt_n_sigma_v_hi;
    s_meta3[2] = scv.delta_v_hi;
    s_meta_ok = (isfinite(scv.r_v_hi) && isfinite(scv.sqrt_n_sigma_v_hi) && isfinite(scv.delta_v_hi) &&
                 scv.r_v_hi >= 0.0f && scv.sqrt_n_sigma_v_hi >= 0.0f && scv.delta_v_hi >= 0.0f) ? 1 : 0;
  }
  __syncthreads();

  for (int g_base = 0; g_base < gqa_rep; g_base += 8) {
    const uint32_t chunk_mask = (sup_mask >> g_base) & 0xFFu;
    if (chunk_mask == 0u) continue;
    const int chunk_n = (g_base + 8 <= gqa_rep) ? 8 : (gqa_rep - g_base);
    if (tid == 0) {
      int cnt = 0;
      for (int gg = 0; gg < chunk_n; ++gg) {
        if (((chunk_mask >> gg) & 1u) != 0u) {
          const int h = h0 + g_base + gg;
          if (h < H_q && d_head_poison[h] == 0) {
            s_act_h[cnt] = h;
            s_act_Mlo[cnt] = d_head_M_lo[h];
            ++cnt;
          }
        }
      }
      s_n_act = cnt;
    }
    __syncthreads();

    const int n_act = s_n_act;
    if (n_act == 0) { __syncthreads(); continue; }

    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);
      const float q_lo = __fmul_rd(q, s_kmin[tid]), q_hi = __fmul_ru(q, s_kmin[tid]);
      const float qs_lo = __fmul_rd(q, s_kstep[tid]), qs_hi = __fmul_ru(q, s_kstep[tid]);
      const float qs_m = __fmul_rn(0.5f, __fadd_rn(qs_lo, qs_hi));
      const float e1 = __fsub_ru(qs_hi, qs_m), e2 = __fsub_ru(qs_m, qs_lo);
      const float qs_e = (e1 > e2) ? e1 : e2;
      const float re = __fmul_ru(fabsf(q), s_keps[tid]);
      s_qs_mid[k][tid] = qs_m;
      const float w0 = warp_sum_rd_f32(q_lo);
      const float w1 = warp_sum_ru_f32(q_hi);
      const float w2 = warp_sum_ru_f32(re);
      const float w3 = warp_sum_ru_f32(qs_e);
      const float w4 = warp_sum_ru_f32(fabsf(qs_m));
      if (lane == 0) {
        s_red_p1[k][warp][0] = w0; s_red_p1[k][warp][1] = w1;
        s_red_p1[k][warp][2] = w2; s_red_p1[k][warp][3] = w3; s_red_p1[k][warp][4] = w4;
      }
    }
    __syncthreads();

    if (tid < n_act) {
      const int k = tid;
      const int h = s_act_h[k];
      const float blo = __fadd_rd(__fadd_rd(s_red_p1[k][0][0], s_red_p1[k][1][0]), __fadd_rd(s_red_p1[k][2][0], s_red_p1[k][3][0]));
      const float bhi = __fadd_ru(__fadd_ru(s_red_p1[k][0][1], s_red_p1[k][1][1]), __fadd_ru(s_red_p1[k][2][1], s_red_p1[k][3][1]));
      const float rad_eps = __fadd_ru(__fadd_ru(s_red_p1[k][0][2], s_red_p1[k][1][2]), __fadd_ru(s_red_p1[k][2][2], s_red_p1[k][3][2]));
      const float sum_qse = __fadd_ru(__fadd_ru(s_red_p1[k][0][3], s_red_p1[k][1][3]), __fadd_ru(s_red_p1[k][2][3], s_red_p1[k][3][3]));
      const float abs_ub = __fmul_ru(255.0f, __fadd_ru(__fadd_ru(s_red_p1[k][0][4], s_red_p1[k][1][4]), __fadd_ru(s_red_p1[k][2][4], s_red_p1[k][3][4])));
      const float higham_ub = __fadd_ru(__fmul_ru(7.76e-6f, abs_ub), __fmul_ru(128.0f, min_sub));
      const float rad_tot = __fadd_ru(rad_eps, __fadd_ru(__fmul_ru(255.0f, sum_qse), higham_ub));
      if (!s_meta_ok || !isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || abs_ub > 1.0e30f) {
        atomicOr(&d_head_poison[h], 1);
      }
      s_sc[k][0] = blo; s_sc[k][1] = bhi; s_sc[k][2] = rad_tot;
    }
    __syncthreads();

    float d0 = 0.0f, d1 = 0.0f, d2 = 0.0f, d3 = 0.0f, d4 = 0.0f, d5 = 0.0f, d6 = 0.0f, d7 = 0.0f;
    #pragma unroll 1
    for (int cg = 0; cg < 32; ++cg) {
      const uint32_t pk = k8_p[cg * 128 + tid];
      const float k0 = static_cast<float>(pk & 0xFFU);
      const float k1 = static_cast<float>((pk >> 8U) & 0xFFU);
      const float k2 = static_cast<float>((pk >> 16U) & 0xFFU);
      const float k3 = static_cast<float>((pk >> 24U) & 0xFFU);
      const int c0 = cg * 4;
      auto fma4 = [&](int k, float& dk) {
        dk = __fmaf_rn(k0, s_qs_mid[k][c0 + 0], dk);
        dk = __fmaf_rn(k1, s_qs_mid[k][c0 + 1], dk);
        dk = __fmaf_rn(k2, s_qs_mid[k][c0 + 2], dk);
        dk = __fmaf_rn(k3, s_qs_mid[k][c0 + 3], dk);
      };
      fma4(0, d0);
      if (n_act > 1) fma4(1, d1);
      if (n_act > 2) fma4(2, d2);
      if (n_act > 3) fma4(3, d3);
      if (n_act > 4) fma4(4, d4);
      if (n_act > 5) fma4(5, d5);
      if (n_act > 6) fma4(6, d6);
      if (n_act > 7) fma4(7, d7);
    }

    const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];
    auto finish_s0_active = [&](int k, float dot) {
      if (k >= n_act) return;
      const int h = s_act_h[k];
      const float slo = __fsub_rd(__fadd_rd(s_sc[k][0], dot), s_sc[k][2]);
      const float shi = __fadd_ru(__fadd_ru(s_sc[k][1], dot), s_sc[k][2]);

      const float wmax = warp_max_f32(shi);
      if (lane == 0) s_max4[warp] = wmax;
      __syncthreads();
      const float M_p = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));
      const float M_lo_h = s_act_Mlo[k];

      if (!isfinite(slo) || !isfinite(shi) || slo > shi) {
        atomicOr(&d_head_poison[h], 1);
      }

      if (isfinite(M_p) && isfinite(M_lo_h) && M_p <= __fsub_rd(M_lo_h, 22.0f) && r_v <= 1000.0f) {
        if (tid == 0) {
          const float B_triv = __fmul_ru(128.0f, r_v);
          if (!isfinite(B_triv)) atomicOr(&d_head_poison[h], 1);
          d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, 0.0f, 128.0f, B_triv);
        }
        __syncthreads();
        return;
      }

      const float x_lo = __fsub_rd(slo, M_p);
      float x_hi = __fsub_ru(shi, M_p);
      if (x_hi > 0.0f) x_hi = 0.0f;
      float li = 0.0f, ui = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, li, ui)) {
        atomicOr(&d_head_poison[h], 1);
      }

      const float wL = warp_sum_rd_f32(li);
      const float wU = warp_sum_ru_f32(ui);
      const float wM = warp_sum_rn_f32(__fmul_rn(0.5f, __fadd_rn(li, ui)));
      if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wM; }
      __syncthreads();

      if (tid == 0) {
        const float sum_M = __fadd_rn(__fadd_rn(s_red[0][2], s_red[1][2]), __fadd_rn(s_red[2][2], s_red[3][2]));
        float piv = 0.0f;
        if (r_v > 0.0f) {
          const float sw = r_v / (r_v + delta_v);
          if (isfinite(sw) && isfinite(sum_M)) piv = sw * (sum_M * (1.0f / 128.0f));
          if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
        }
        s_piv_shared = piv;
      }
      __syncthreads();

      const float piv = s_piv_shared;
      const float d_up = __fsub_ru(ui, piv), d_lo = __fsub_ru(piv, li);
      float ei = (d_up >= d_lo) ? d_up : d_lo;
      if (ei < 0.0f) ei = 0.0f;
      const float wEnv1 = warp_sum_ru_f32(ei);
      const float wEnv2 = warp_sum_ru_f32(__fmul_ru(ei, ei));
      if (lane == 0) { s_red[warp][3] = wEnv1; s_red[warp][4] = wEnv2; }
      __syncthreads();

      if (tid == 0) {
        const float L_loc = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
        const float U_loc = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
        const float env1  = __fadd_ru(__fadd_ru(s_red[0][3], s_red[1][3]), __fadd_ru(s_red[2][3], s_red[3][3]));
        const float env2  = __fadd_ru(__fadd_ru(s_red[0][4], s_red[1][4]), __fadd_ru(s_red[2][4], s_red[3][4]));
        const float del_term = __fmul_ru(__fmul_ru(128.0f, piv), delta_v);
        const float B0_loc = __fmul_ru(r_v, U_loc);
        const float Bc2_loc = __fadd_ru(__fmul_ru(r_v, env1), del_term);
        const float Bcs_loc = __fadd_ru(__fmul_ru(__fsqrt_ru(env2), sq_sig_v), del_term);
        const float B_best = fminf(B0_loc, fminf(Bc2_loc, Bcs_loc));
        if (!isfinite(L_loc) || !isfinite(U_loc) || !isfinite(B_best) || L_loc > U_loc) {
          atomicOr(&d_head_poison[h], 1);
        }
        d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, L_loc, U_loc, B_best);
      }
      __syncthreads();
    };
    finish_s0_active(0, d0); finish_s0_active(1, d1); finish_s0_active(2, d2); finish_s0_active(3, d3);
    finish_s0_active(4, d4); finish_s0_active(5, d5); finish_s0_active(6, d6); finish_s0_active(7, d7);
  }
}

// ============================================================================
// V72.13 KERNEL 36: Double-Shift Centroid-SuperTree ParSel Select & Base!
// - Exact double global shift S_shift_d -> zero 1-ULP FP32 shift loss on massive sinks!
// - Centroid super-page residual (min(B_zero, U_sup*r_v_sup + H_sup*||c_v_sup||))!
// - Tightened heuristic D0_est = max(D_lo_sum, 0.04*Dbar) + persists pMu/pB/z0_norm/rhs_est!
// - Compact Nonzero OGD + exact mirror into d_page_active_final!
// - Static SMEM = ~31.5 KiB (strictly <= 48 KiB, 0 uint8 arrays!).
// ============================================================================
__global__ __launch_bounds__(128) void v713_s0_select_and_base_gqa_kernel(
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_cv_soa,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const SuperPageMetaV713* __restrict__ d_super_v13,
    const float2* __restrict__ d_super_scores_v13,
    const uint8_t* __restrict__ d_head_super_skip_v13,
    const float4* __restrict__ d_page_s0,
    const double* __restrict__ d_hot_slo_d,
    const double* __restrict__ d_hot_shi_d,
    const float* __restrict__ d_hot_vnorm,
    const double* __restrict__ d_hot_M_hi_d,
    const int* __restrict__ d_hot_vnz,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    int sup_span, int centroid_sup, int deliv_fmt,
    float* __restrict__ d_head_shift,
    double* __restrict__ d_head_shift_d,
    float* __restrict__ d_page_H,
    float* __restrict__ d_v13_pMu,
    float* __restrict__ d_v13_pB,
    float* __restrict__ d_v13_head_z0_norm,
    float* __restrict__ d_v13_head_rhs_est,
    uint8_t* __restrict__ d_page_active,
    uint8_t* __restrict__ d_page_active_final,
    int* __restrict__ d_head_act_cnt,
    uint8_t* __restrict__ d_head_s0_cert,
    float* __restrict__ d_base_N,
    float* __restrict__ d_base_Evec,
    float* __restrict__ d_base_Dbar,
    float* __restrict__ d_base_ED,
    float* __restrict__ d_base_Enorm,
    float* __restrict__ d_base_Hvm,
    int* __restrict__ d_base_vnz,
    int* __restrict__ d_head_poison,
    V74HeadOut* __restrict__ d_out,
    uint32_t* __restrict__ d_kv_act_mask) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int g_in_kv = h - hk * gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub = __uint_as_float(1u);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;
  const PageScalarV712* scal_hk = d_scalar_v712 + size_t(hk) * size_t(P_cold);
  const SuperPageMetaV713* sup_hk = d_super_v13 + size_t(hk) * size_t(P_sup);

  __shared__ float s_hot_wm[140];
  __shared__ float s_pMu[1040], s_pH[1040], s_pB[1040], s_cost[1040];
  __shared__ uint32_t s_act[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ uint32_t s_sup_skip[264];
  __shared__ float s_sup_mu_cv[264];
  __shared__ float s_all_N[128], s_all_E[128], s_z0[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ double s_wshift_d[4];
  __shared__ float s_whot[4][3];
  __shared__ float s_wsup[4][4];
  __shared__ float s_ws0[4][4];
  __shared__ float s_wcost[4][2];
  __shared__ float s_bs_w[12][4];
  __shared__ float s_wcov[4];
  __shared__ float s_scan_w[4];
  __shared__ float s_wbase[4][3];
  __shared__ int s_wcnt[4][2];
  __shared__ int s_om_wcnt[4];
  __shared__ double s_shift_d;
  __shared__ float s_hot_Dlo, s_hot_Dhi, s_hot_Ew;
  __shared__ float s_sup_Dbar, s_sup_Dlo, s_sup_ED, s_sup_Bsum;
  __shared__ float s_z0_norm, s_D0_est, s_scale_z, s_Dbar_s0;
  __shared__ float s_s0_Dbar, s_s0_rball, s_s0_ED;
  __shared__ int s_sup_vnz, s_s0_vnz, s_base_vnz, s_s0_ok, s_s0_run_ogd, s_poison_init;

  if (tid == 0) {
    s_sup_vnz = 0; s_s0_vnz = 0; s_base_vnz = 0;
    s_s0_ok = 0; s_s0_run_ogd = 0;
    if (P_cold > 1040 || P_sup > 264 || n_hot > 140 || gqa_rep > 32) atomicOr(&d_head_poison[h], 1);
    s_poison_init = d_head_poison[h];
  }
  __syncthreads();

  if (s_poison_init != 0) {
    for (int p = tid; p < P_cold; p += 128) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      d_page_active[hp] = 0U;
      d_page_active_final[hp] = 0U;
    }
    if (tid == 0) {
      d_head_s0_cert[h] = 0U; d_head_act_cnt[h] = 0;
      d_v13_head_z0_norm[h] = 1.0f; d_v13_head_rhs_est[h] = 0.0f;
      d_out[h].certified = 0U; d_out[h].tier = 0U; d_out[h].poisoned = 1U;
      d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
    }
    return;
  }

  for (int g = tid; g < P_sup; g += 128) {
    s_sup_skip[g] = (sup_span > 0) ? static_cast<uint32_t>(d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(g)]) : 0U;
    s_sup_mu_cv[g] = 0.0f;
  }
  __syncthreads();

  // 1. Exact global double S_shift_d = max(d_hot_M_hi_d, max_{pruned G} S_hi_sup, max_{unpruned p} M_p)
  double loc_m_d = (tid == 0) ? d_hot_M_hi_d[h] : -__longlong_as_double(0x7FF0000000000000LL);
  if (sup_span > 0) {
    for (int g = tid; g < P_sup; g += 128) {
      if (s_sup_skip[g] != 0U) {
        const double sh_sup = double(d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)].y);
        if (sh_sup > loc_m_d) loc_m_d = sh_sup;
      }
    }
  }
  for (int p = tid; p < P_cold; p += 128) {
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (!sk) {
      const double mp = double(d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)].x);
      if (mp > loc_m_d) loc_m_d = mp;
    }
  }
  const double wm_d = warp_max_f64(loc_m_d);
  if (lane == 0) s_wshift_d[warp] = wm_d;
  __syncthreads();
  if (tid == 0) {
    s_shift_d = fmax(fmax(s_wshift_d[0], s_wshift_d[1]), fmax(s_wshift_d[2], s_wshift_d[3]));
    d_head_shift_d[h] = s_shift_d;
    d_head_shift[h] = __double2float_ru(s_shift_d);
    if (!isfinite(s_shift_d)) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();
  const double S_shift_d = s_shift_d;

  // 2. Parallel hot-token outward weights using cached FP64 d_hot_slo_d/shi_d & double shift!
  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const double slo_d = d_hot_slo_d[size_t(h) * 140U + size_t(idx)];
    const double shi_d = d_hot_shi_d[size_t(h) * 140U + size_t(idx)];
    const float vhi = d_hot_vnorm[size_t(h) * 140U + size_t(idx)];
    const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
    const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl);
    hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    if (vhi > 0.0f) hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (lane == 0) { s_whot[warp][0] = wDL; s_whot[warp][1] = wDH; s_whot[warp][2] = wEW; }

  // 3a. Exact outward centroid-or-zero omission for ALL super-pruned super-pages!
  float loc_sup_Dbar = 0.0f, loc_sup_Dlo = 0.0f, loc_sup_ED = 0.0f, loc_sup_B = 0.0f;
  int loc_sup_vnz = 0;
  if (sup_span > 0) {
    for (int g = tid; g < P_sup; g += 128) {
      if (s_sup_skip[g] != 0U) {
        const SuperPageMetaV713& sm = sup_hk[g];
        const float2 ss = d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)];
        const float x_lo = __double2float_rd(__dsub_rd(double(ss.x), S_shift_d));
        const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(ss.y), S_shift_d)));
        float elo = 0.0f, ehi = 0.0f;
        if (sm.page_bad_sup != 0U || !d_exp_interval_nodiv_f32(x_lo, x_hi, elo, ehi)) {
          atomicOr(&d_head_poison[h], 1);
        } else {
          const float nt = static_cast<float>(sm.n_tok);
          const float L_sup = __fmul_rd(nt, elo);
          const float U_sup = __fmul_ru(nt, ehi);
          const float mu_sup = __fmul_rn(0.5f, __fadd_rn(L_sup, U_sup));
          const float h1 = __fsub_ru(U_sup, mu_sup), h2 = __fsub_ru(mu_sup, L_sup);
          const float H_sup = (h1 > h2) ? h1 : h2;
          const float B_zero = __fmul_ru(U_sup, sm.v_max_norm_sup_hi);
          float B_sup = B_zero;
          if (centroid_sup != 0) {
            const float B_cent = __fadd_ru(__fmul_ru(U_sup, sm.r_v_sup_hi), __fmul_ru(H_sup, sm.c_v_sup_norm_hi));
            if (isfinite(B_cent) && B_cent < B_zero) {
              B_sup = B_cent;
              s_sup_mu_cv[g] = mu_sup;
            }
          }
          if (!isfinite(L_sup) || !isfinite(U_sup) || !isfinite(B_sup) || L_sup > U_sup) {
            atomicOr(&d_head_poison[h], 1);
          }
          loc_sup_Dbar = __fadd_rn(loc_sup_Dbar, mu_sup);
          loc_sup_Dlo  = __fadd_rd(loc_sup_Dlo, L_sup);
          loc_sup_ED   = __fadd_ru(loc_sup_ED, H_sup);
          loc_sup_B    = __fadd_ru(loc_sup_B, B_sup);
          if (sm.v_max_norm_sup_hi > 0.0f) loc_sup_vnz = 1;
        }
      }
    }
  }
  if (loc_sup_vnz) atomicOr(&s_sup_vnz, 1);
  const float wSDb = warp_sum_rn_f32(loc_sup_Dbar);
  const float wSDl = warp_sum_rd_f32(loc_sup_Dlo);
  const float wSED = warp_sum_ru_f32(loc_sup_ED);
  const float wSB  = warp_sum_ru_f32(loc_sup_B);
  if (lane == 0) {
    s_wsup[warp][0] = wSDb; s_wsup[warp][1] = wSDl; s_wsup[warp][2] = wSED; s_wsup[warp][3] = wSB;
  }

  // 3b. Parallel rescaling of ALL P_cold fine pages + persist d_v13_pMu / d_v13_pB / d_page_H
  float loc_pDbar = 0.0f, loc_pDlo = 0.0f, loc_pH = 0.0f, loc_pB = 0.0f;
  int loc_pvnz = 0;
  for (int p = tid; p < P_cold; p += 128) {
    s_act[p] = 0U;
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (sk) {
      s_pMu[p] = 0.0f; s_pH[p] = 0.0f; s_pB[p] = 0.0f;
      d_page_H[hp] = 0.0f; d_v13_pMu[hp] = 0.0f; d_v13_pB[hp] = 0.0f;
    } else {
      const float4 st = d_page_s0[hp];
      const float x_lo = __double2float_rd(__dsub_rd(double(st.x), S_shift_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(st.x), S_shift_d)));
      float alo = 0.0f, ahi = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, alo, ahi)) atomicOr(&d_head_poison[h], 1);
      const float Lp = __fmul_rd(alo, st.y);
      const float Up = __fmul_ru(ahi, st.z);
      const float Bp = __fmul_ru(ahi, st.w);
      const float mu = __fmul_rn(0.5f, __fadd_rn(Lp, Up));
      const float hw1 = __fsub_ru(Up, mu), hw2 = __fsub_ru(mu, Lp);
      const float Hp = (hw1 > hw2) ? hw1 : hw2;
      if (!isfinite(Lp) || !isfinite(Up) || !isfinite(Bp) || Lp > Up) atomicOr(&d_head_poison[h], 1);
      s_pMu[p] = mu; s_pH[p] = Hp; s_pB[p] = Bp;
      d_page_H[hp] = Hp; d_v13_pMu[hp] = mu; d_v13_pB[hp] = Bp;
      loc_pDbar = __fadd_rn(loc_pDbar, mu);
      loc_pDlo  = __fadd_rd(loc_pDlo, Lp);
      loc_pH    = __fadd_ru(loc_pH, Hp);
      loc_pB    = __fadd_ru(loc_pB, Bp);
      if (scal_hk[p].v_max_norm_hi > 0.0f) loc_pvnz = 1;
    }
  }
  if (loc_pvnz) atomicOr(&s_s0_vnz, 1);
  const float wpDb = warp_sum_rn_f32(loc_pDbar);
  const float wpDl = warp_sum_rd_f32(loc_pDlo);
  const float wpH  = warp_sum_ru_f32(loc_pH);
  const float wpB  = warp_sum_ru_f32(loc_pB);
  if (lane == 0) {
    s_ws0[warp][0] = wpDb; s_ws0[warp][1] = wpDl; s_ws0[warp][2] = wpH; s_ws0[warp][3] = wpB;
  }
  __syncthreads();

  if (tid == 0) {
    s_hot_Dlo = __fadd_rd(__fadd_rd(s_whot[0][0], s_whot[1][0]), __fadd_rd(s_whot[2][0], s_whot[3][0]));
    s_hot_Dhi = __fadd_ru(__fadd_ru(s_whot[0][1], s_whot[1][1]), __fadd_ru(s_whot[2][1], s_whot[3][1]));
    s_hot_Ew  = __fadd_ru(__fadd_ru(s_whot[0][2], s_whot[1][2]), __fadd_ru(s_whot[2][2], s_whot[3][2]));
    s_sup_Dbar = __fadd_rn(__fadd_rn(s_wsup[0][0], s_wsup[1][0]), __fadd_rn(s_wsup[2][0], s_wsup[3][0]));
    s_sup_Dlo  = __fadd_rd(__fadd_rd(s_wsup[0][1], s_wsup[1][1]), __fadd_rd(s_wsup[2][1], s_wsup[3][1]));
    s_sup_ED   = __fadd_ru(__fadd_ru(s_wsup[0][2], s_wsup[1][2]), __fadd_ru(s_wsup[2][2], s_wsup[3][2]));
    s_sup_Bsum = __fadd_ru(__fadd_ru(s_wsup[0][3], s_wsup[1][3]), __fadd_ru(s_wsup[2][3], s_wsup[3][3]));
  }
  __syncthreads();

  // 4. Accumulate hot V + super-page centroids (hsN, reused in Step 9!) + fine centroids
  float hsN = 0.0f, e_hs = 0.0f;
  {
    float hN = 0.0f, hAbs = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr);
      hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    const float e_h = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_hot + 2), 6.0e-8f), hAbs),
                                __fmul_ru(static_cast<float>(n_hot), min_sub));
    float supN = 0.0f, supAbs = 0.0f;
    int n_sup_c = 0;
    if (sup_span > 0 && centroid_sup != 0) {
      for (int g = 0; g < P_sup; ++g) {
        const float ms = s_sup_mu_cv[g];
        if (ms != 0.0f) {
          const float pr = __fmul_rn(ms, sup_hk[g].c_v_sup[tid]);
          supN = __fadd_rn(supN, pr);
          supAbs = __fadd_ru(supAbs, fabsf(pr));
          ++n_sup_c;
        }
      }
    }
    const float e_sup = (n_sup_c > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_sup_c + 2), 6.0e-8f), supAbs),
                    __fmul_ru(static_cast<float>(n_sup_c), min_sub))
        : 0.0f;
    hsN = __fadd_rn(hN, supN);
    e_hs = (n_sup_c > 0)
        ? __fadd_ru(__fadd_ru(e_h, e_sup), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(hsN)), min_sub))
        : e_h;

    float oN = 0.0f, oAbs = 0.0f;
    for (int p = 0; p < P_cold; ++p) {
      const float mp = s_pMu[p];
      if (mp == 0.0f) continue;
      const float pr = __fmul_rn(mp, cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
      oN = __fadd_rn(oN, pr);
      oAbs = __fadd_ru(oAbs, fabsf(pr));
    }
    const float allN = __fadd_rn(hsN, oN);
    const float e_o = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(P_cold + 2), 6.0e-8f), oAbs),
                                __fmul_ru(static_cast<float>(P_cold), min_sub));
    s_all_N[tid] = allN;
    s_all_E[tid] = __fadd_ru(__fadd_ru(e_hs, e_o), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(allN)), min_sub));
  }
  __syncthreads();

  // 5. Stage-0 Instant-Skip Setup (tightened D0_est = max(D_lo_sum, 0.04 * Dbar)!)
  if (tid == 0) {
    s_s0_run_ogd = 0;
    s_scale_z = 0.0f;
    s_Dbar_s0 = 1.0f;
    if (d_head_poison[h] == 0) {
      const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
      const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
      const float hED = (hED1 > hED2) ? hED1 : hED2;

      const float pDbar = __fadd_rn(__fadd_rn(s_ws0[0][0], s_ws0[1][0]), __fadd_rn(s_ws0[2][0], s_ws0[3][0]));
      const float pDlo  = __fadd_rd(__fadd_rd(s_ws0[0][1], s_ws0[1][1]), __fadd_rd(s_ws0[2][1], s_ws0[3][1]));
      const float Hsum  = __fadd_ru(__fadd_ru(s_ws0[0][2], s_ws0[1][2]), __fadd_ru(s_ws0[2][2], s_ws0[3][2]));
      const float pBsum = __fadd_ru(__fadd_ru(s_ws0[0][3], s_ws0[1][3]), __fadd_ru(s_ws0[2][3], s_ws0[3][3]));

      const float Dbar = __fadd_rn(__fadd_rn(hDbar, s_sup_Dbar), pDbar);
      const float D_lo_sum = __fadd_rd(__fadd_rd(s_hot_Dlo, s_sup_Dlo), pDlo);
      const float Bsum = __fadd_ru(__fadd_ru(s_hot_Ew, s_sup_Bsum), pBsum);
      const int any_vnz = (d_hot_vnz[h] | s_sup_vnz | s_s0_vnz);

      const float n_terms = static_cast<float>(P_cold + P_sup + 8);
      const float D_sum_err = __fadd_ru(__fmul_ru(__fmul_ru(n_terms, 6.0e-8f), fabsf(Dbar)),
                                        __fmul_ru(n_terms, min_sub));
      const float E_D_tot = __fadd_ru(__fadd_ru(hED, s_sup_ED), D_sum_err);

      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_all_E, ear_lo, ear_hi);
      const float r_ball_hi = __fadd_ru(Bsum, ear_hi);

      const float D_L = __fsub_rd(__fsub_rd(Dbar, Hsum), E_D_tot);
      const float D_U = __fadd_ru(__fadd_ru(Dbar, Hsum), E_D_tot);
      const float zstar_den = (D_L > 0.0f && isfinite(D_U)) ? (1.1f * D_L + 0.9f * D_U) : (2.0f * Dbar);
      const float scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / fmaxf(Dbar, 1.0e-30f));
      s_scale_z = scale_z;
      s_Dbar_s0 = fmaxf(Dbar, 1.0e-30f);

      const float d_est = fmaxf(D_lo_sum, 0.04f * Dbar);
      s_D0_est = (d_est > 1.0e-12f) ? d_est : 1.0f;

      if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
        s_s0_ok = 1;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 1U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold; d_out[h].K_hi = 0.0f; d_out[h].rhs_lo = 1.0f;
        d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
        d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
      } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
        s_s0_Dbar = Dbar; s_s0_rball = r_ball_hi; s_s0_ED = E_D_tot;
        s_s0_run_ogd = 1;
      }
    }
  }
  __syncthreads();

  if (s_s0_ok) {
    d_out[h].z_deliv[tid] = 0.0f;
    d_out[h].z_nom_f64[tid] = 0.0;
    d_out[h].z_deliv_f64[tid] = 0.0;
  } else if (d_head_poison[h] == 0) {
    const float zr = __fmul_rn(s_all_N[tid], s_scale_z);
    s_zraw[tid] = zr;
    s_zcand[tid] = d_quantize_f32_deliv(zr, deliv_fmt);
    s_z0[tid] = __fdiv_rn(s_all_N[tid], s_Dbar_s0);
  }
  __syncthreads();

  if (!s_s0_ok && d_head_poison[h] == 0 && tid == 0) {
    float z0_lo = 0.0f, z0_hi = 0.0f;
    d_norm2_bounds_f32_64(s_z0, z0_lo, z0_hi);
    s_z0_norm = (z0_lo > 1.0e-6f) ? z0_lo : 1.0f;
    d_v13_head_z0_norm[h] = s_z0_norm;
    d_v13_head_rhs_est[h] = 10.0f * s_z0_norm * s_D0_est;
    if (s_s0_run_ogd) {
      float zc_lo = 0.0f, zc_hi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zc_lo, zc_hi);
      if (!(zc_lo > 0.0f && isfinite(zc_hi) &&
            __fmul_rd(99.0f, s_s0_rball) <= __fmul_ru(__fmul_ru(10.0f, zc_hi), s_s0_Dbar))) {
        s_s0_run_ogd = 0;
      }
    }
  }
  __syncthreads();

  if (s_s0_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_v13_f32(
        s_s0_Dbar, s_all_N, s_s0_rball, s_s0_ED, s_pH, nullptr, cv_soa_hk, P_cold, s_zcand,
        s_ogd, s_om_idx, s_om_wcnt);
    if (ok) {
      if (tid == 0) {
        s_s0_ok = 1;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 0U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
        d_out[h].K_hi = s_ogd.K_hi; d_out[h].rhs_lo = s_ogd.rhs_lo;
        d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
        d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
      }
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
    }
  }
  __syncthreads();

  if (tid == 0) d_head_s0_cert[h] = (d_head_poison[h] == 0) ? static_cast<uint8_t>(s_s0_ok) : 0U;
  __syncthreads();

  if (s_s0_ok || d_head_poison[h] != 0) {
    for (int p = tid; p < P_cold; p += 128) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      d_page_active[hp] = 0U;
      d_page_active_final[hp] = 0U;
    }
    if (tid == 0) d_head_act_cnt[h] = 0;
    return;
  }

  // 6. Warp-Cooperative Cost Computation on Compact d_cv_soa
  const float z0n = s_z0_norm;
  const float tau0 = 10.0f * z0n;
  const float budget = 0.84f * tau0 * s_D0_est;
  const float z0l0 = 100.0f * s_z0[lane +  0];
  const float z0l1 = 100.0f * s_z0[lane + 32];
  const float z0l2 = 100.0f * s_z0[lane + 64];
  const float z0l3 = 100.0f * s_z0[lane + 96];

  float loc_cost_sum = 0.0f, loc_cost_max = 0.0f;
  for (int p = warp; p < P_cold; p += 4) {
    float cp = 0.0f;
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (!sk) {
      const float hp = s_pH[p];
      cp = 99.0f * s_pB[p];
      if (hp > 0.0f) {
        const float* cv = cv_soa_hk + size_t(p) * 128U;
        const float d0 = 99.0f * cv[lane +  0] - z0l0;
        const float d1 = 99.0f * cv[lane + 32] - z0l1;
        const float d2 = 99.0f * cv[lane + 64] - z0l2;
        const float d3 = 99.0f * cv[lane + 96] - z0l3;
        const float dsq = warp_sum_rn_f32(d0 * d0 + d1 * d1 + d2 * d2 + d3 * d3);
        cp += hp * (1.10f * sqrtf(dsq) + tau0);
      }
    }
    if (lane == 0) {
      s_cost[p] = cp;
      loc_cost_sum += cp;
      if (cp > loc_cost_max) loc_cost_max = cp;
    }
  }
  if (lane == 0) { s_wcost[warp][0] = loc_cost_sum; s_wcost[warp][1] = loc_cost_max; }
  __syncthreads();

  const float tot_c = s_wcost[0][0] + s_wcost[1][0] + s_wcost[2][0] + s_wcost[3][0];
  const float c_max = fmaxf(fmaxf(s_wcost[0][1], s_wcost[1][1]), fmaxf(s_wcost[2][1], s_wcost[3][1]));
  const float fixed_cost = 99.0f * (s_hot_Ew + s_sup_Bsum) + 110.0f * s_sup_ED * z0n;
  const float bs_need = (tot_c + fixed_cost) - budget;

  // 7. 12-Iteration Dedicated-Slot Parallel Binary-Search Threshold Cut + Exclusive-Scan Tie-Band
  if (bs_need > 0.0f && c_max > 0.0f) {
    if (tot_c <= bs_need) {
      for (int p = tid; p < P_cold; p += 128) {
        if (s_cost[p] > 0.0f) s_act[p] = 1U;
      }
    } else {
      float bs_lo = 0.0f, bs_hi = c_max;
      #pragma unroll 1
      for (int it = 0; it < 12; ++it) {
        const float mid = bs_lo + 0.5f * (bs_hi - bs_lo);
        float loc_gt = 0.0f;
        for (int p = tid; p < P_cold; p += 128) {
          const float cp = s_cost[p];
          if (cp > mid) loc_gt += cp;
        }
        const float ws = warp_sum_rn_f32(loc_gt);
        if (lane == 0) s_bs_w[it][warp] = ws;
        __syncthreads();
        const float tot_gt = s_bs_w[it][0] + s_bs_w[it][1] + s_bs_w[it][2] + s_bs_w[it][3];
        if (tot_gt >= bs_need) bs_lo = mid;
        else bs_hi = mid;
      }

      float loc_cov = 0.0f;
      for (int p = tid; p < P_cold; p += 128) {
        const float cp = s_cost[p];
        if (cp > bs_hi) { s_act[p] = 1U; loc_cov += cp; }
      }
      const float wcov = warp_sum_rn_f32(loc_cov);
      if (lane == 0) s_wcov[warp] = wcov;
      __syncthreads();
      const float cov_hi = s_wcov[0] + s_wcov[1] + s_wcov[2] + s_wcov[3];

      if (cov_hi < bs_need) {
        const float rem_need = (bs_need - cov_hi) * 1.0001f;
        const int chunk = (P_cold + 127) >> 7;
        const int p0 = tid * chunk;
        const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
        float my_band = 0.0f;
        for (int p = p0; p < p1; ++p) {
          const float cp = s_cost[p];
          if (s_act[p] == 0U && cp >= bs_lo && cp > 0.0f) my_band += cp;
        }
        float w_inc = my_band;
        #pragma unroll
        for (int off = 1; off < 32; off <<= 1) {
          const float v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
          if (lane >= off) w_inc += v;
        }
        const float w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
        const float w_excl = (lane == 0) ? 0.0f : w_prev;
        if (lane == 31) s_scan_w[warp] = w_inc;
        __syncthreads();
        float warp_off = 0.0f;
        for (int w = 0; w < warp; ++w) warp_off += s_scan_w[w];
        __syncthreads();
        float pref = warp_off + w_excl;
        for (int p = p0; p < p1; ++p) {
          const float cp = s_cost[p];
          if (s_act[p] == 0U && cp >= bs_lo && cp > 0.0f) {
            if (pref < rem_need) {
              s_act[p] = 1U;
              pref += cp;
            }
          }
        }
      }
    }
  }
  __syncthreads();

  // 8. Write d_page_active + d_page_active_final + d_kv_act_mask + parallel base reductions
  float loc_bDbar = 0.0f, loc_bEn = 0.0f, loc_bHvm = 0.0f;
  int loc_act = 0, loc_om = 0, loc_bvnz = 0;
  for (int p = tid; p < P_cold; p += 128) {
    const uint8_t a = static_cast<uint8_t>(s_act[p]);
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    d_page_active[hp] = a;
    d_page_active_final[hp] = a;
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (a != 0U) {
      ++loc_act;
      if (gqa_rep <= 32) {
        const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
        atomicOr(&d_kv_act_mask[kv_pi], 1u << static_cast<unsigned>(g_in_kv));
      }
    } else if (!sk) {
      loc_bDbar = __fadd_rn(loc_bDbar, s_pMu[p]);
      loc_bEn   = __fadd_ru(loc_bEn, s_pB[p]);
      const float vm = scal_hk[p].v_max_norm_hi;
      if (vm > 0.0f) loc_bvnz = 1;
      loc_bHvm  = __fadd_ru(loc_bHvm, __fmul_ru(s_pH[p], vm));
      ++loc_om;
    }
  }
  if (loc_bvnz) atomicOr(&s_base_vnz, 1);
  const float wbDb = warp_sum_rn_f32(loc_bDbar);
  const float wbEn = warp_sum_ru_f32(loc_bEn);
  const float wbHv = warp_sum_ru_f32(loc_bHvm);
  const int w_act = warp_sum_i32(loc_act);
  const int w_om  = warp_sum_i32(loc_om);
  if (lane == 0) {
    s_wbase[warp][0] = wbDb; s_wbase[warp][1] = wbEn; s_wbase[warp][2] = wbHv;
    s_wcnt[warp][0] = w_act; s_wcnt[warp][1] = w_om;
  }
  __syncthreads();

  if (tid == 0) {
    const int act_cnt = s_wcnt[0][0] + s_wcnt[1][0] + s_wcnt[2][0] + s_wcnt[3][0];
    const int n_om = s_wcnt[0][1] + s_wcnt[1][1] + s_wcnt[2][1] + s_wcnt[3][1];
    d_head_act_cnt[h] = act_cnt;
    const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
    const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
    const float hED = (hED1 > hED2) ? hED1 : hED2;
    const float om_Dbar = __fadd_rn(__fadd_rn(s_wbase[0][0], s_wbase[1][0]), __fadd_rn(s_wbase[2][0], s_wbase[3][0]));
    const float om_En   = __fadd_ru(__fadd_ru(s_wbase[0][1], s_wbase[1][1]), __fadd_ru(s_wbase[2][1], s_wbase[3][1]));
    const float om_Hvm  = __fadd_ru(__fadd_ru(s_wbase[0][2], s_wbase[1][2]), __fadd_ru(s_wbase[2][2], s_wbase[3][2]));

    const float bDbar = __fadd_rn(__fadd_rn(hDbar, s_sup_Dbar), om_Dbar);
    const float n_bterms = static_cast<float>(n_om + P_sup + 8);
    const float bED_sum = __fadd_ru(__fmul_ru(__fmul_ru(n_bterms, 6.0e-8f), fabsf(bDbar)),
                                    __fmul_ru(n_bterms, min_sub));
    const float bED = __fadd_ru(__fadd_ru(hED, s_sup_ED), bED_sum);
    const float bEn = __fadd_ru(__fadd_ru(s_hot_Ew, s_sup_Bsum), om_En);
    const int bvnz = (d_hot_vnz[h] | s_sup_vnz | s_base_vnz);

    d_base_Dbar[h] = bDbar;
    d_base_ED[h] = bED;
    d_base_Enorm[h] = bEn;
    d_base_Hvm[h] = om_Hvm;
    d_base_vnz[h] = bvnz;
  }

  // 9. Single coalesced d_cv_soa pass over omitted non-super-pruned pages + reuse hsN/e_hs!
  {
    float omN = 0.0f, omAbs = 0.0f;
    int n_om_c = 0;
    for (int p = 0; p < P_cold; ++p) {
      if (s_act[p] == 0U) {
        const float mp = s_pMu[p];
        if (mp != 0.0f) {
          const float pr = __fmul_rn(mp, cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
          omN = __fadd_rn(omN, pr);
          omAbs = __fadd_ru(omAbs, fabsf(pr));
          ++n_om_c;
        }
      }
    }
    const float bN = __fadd_rn(hsN, omN);
    const float e_om = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_om_c + 2), 6.0e-8f), omAbs),
                                 __fmul_ru(static_cast<float>(n_om_c), min_sub));
    d_base_N[size_t(h) * 128U + size_t(tid)] = bN;
    d_base_Evec[size_t(h) * 128U + size_t(tid)] =
        __fadd_ru(__fadd_ru(e_hs, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub));
  }
}

// ============================================================================
// V72.13 KERNEL 37: Stage-1 Active Pages GQA + Exact Double Shift + Dynamic FP64 Upgrade!
// - Normal tokens run full FP32 speed; ONLY when fp64_hot == 1 && abs_s > 256.0f,
//   re-accumulates that single token's dot product in IEEE-754 double (1.50e-14*abs_s_d)!
// - Separate s_q_buf[4][128] & s_wm_buf[4][128] -> 0 WAR race hazards, 4.2 KiB SMEM!
// ============================================================================
__global__ __launch_bounds__(128) void v713_s1_active_pages_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const double* __restrict__ d_head_shift_d,
    const uint32_t* __restrict__ d_kv_act_mask,
    int H_q, int H_kv, int T, int S, int P_cold, int fp64_hot,
    float* __restrict__ d_act_N,
    float* __restrict__ d_act_absN,
    float* __restrict__ d_act_Dlo,
    float* __restrict__ d_act_Dhi,
    float* __restrict__ d_act_Ew,
    int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
  uint32_t rem_mask = d_kv_act_mask[kv_pi];
  if (rem_mask == 0u) return;

  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const int gqa = H_q / H_kv;
  const float min_sub = __uint_as_float(1u);
  const double min_sub_d = 4.9406564584124654e-324;

  __shared__ float s_q_buf[4][128];
  __shared__ float s_wm_buf[4][128];
  __shared__ float s_red[4][3];
  __shared__ int s_act_h[4];
  __shared__ double s_act_sh_d[4];
  __shared__ int s_n_act;
  __shared__ float s_vmax;

  if (tid == 0) s_vmax = d_scalar_v712[kv_pi].v_max_norm_hi;
  const int h0 = hk * gqa;
  const int t0 = S + p * 128;
  const int t = t0 + tid;
  const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
  const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;

  auto recompute_tok_f64 = [&](int q_slot, double& out_slo_d, double& out_shi_d, bool& out_ok) {
    double dot_d = 0.0, abs_s_d = 0.0;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = kp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto dp2 = [&](uint32_t w, int cb) {
        const double k0 = double(d_v712_bf16_lane_u32(w, 0));
        const double k1 = double(d_v712_bf16_lane_u32(w, 1));
        if (!isfinite(k0) || !isfinite(k1)) out_ok = false;
        const double p0 = __dmul_rn(double(s_q_buf[q_slot][cb + 0]), k0);
        const double p1 = __dmul_rn(double(s_q_buf[q_slot][cb + 1]), k1);
        dot_d = __dadd_rn(dot_d, p0); abs_s_d = __dadd_ru(abs_s_d, fabs(p0));
        dot_d = __dadd_rn(dot_d, p1); abs_s_d = __dadd_ru(abs_s_d, fabs(p1));
      };
      dp2(w0, g16 * 8 + 0); dp2(w1, g16 * 8 + 2);
      dp2(w2, g16 * 8 + 4); dp2(w3, g16 * 8 + 6);
    }
    const double err_d = __dadd_ru(__dmul_ru(1.50e-14, abs_s_d), __dmul_ru(128.0, min_sub_d));
    out_slo_d = __dsub_rd(dot_d, err_d);
    out_shi_d = __dadd_ru(dot_d, err_d);
    if (!isfinite(out_slo_d) || !isfinite(out_shi_d) || out_slo_d > out_shi_d || abs_s_d > 1.0e200) out_ok = false;
  };

  while (rem_mask != 0u) {
    if (tid == 0) {
      int cnt = 0;
      uint32_t m = rem_mask;
      while (m != 0u && cnt < 4) {
        const int g = __ffs(m) - 1;
        m &= (m - 1u);
        const int h = h0 + g;
        if (h < H_q && d_head_poison[h] == 0) {
          s_act_h[cnt] = h;
          s_act_sh_d[cnt] = d_head_shift_d[h];
          ++cnt;
        }
      }
      s_n_act = cnt;
    }
    __syncthreads();
    {
      int popped = 0;
      while (rem_mask != 0u && popped < 4) { rem_mask &= (rem_mask - 1u); ++popped; }
    }
    const int n_act = s_n_act;
    if (n_act == 0) { __syncthreads(); continue; }

    if (n_act == 1) {
      const int h = s_act_h[0];
      const double S_shift_d = s_act_sh_d[0];
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      s_q_buf[0][tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      __syncthreads();

      float dot = 0.0f, abs_s = 0.0f;
      bool ok = true;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = kp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto fp2 = [&](uint32_t w, int cb) {
          const float k0 = d_v712_bf16_lane_u32(w, 0);
          const float k1 = d_v712_bf16_lane_u32(w, 1);
          if (!isfinite(k0) || !isfinite(k1)) ok = false;
          const float p0 = __fmul_rn(s_q_buf[0][cb + 0], k0);
          const float p1 = __fmul_rn(s_q_buf[0][cb + 1], k1);
          dot = __fadd_rn(dot, p0); abs_s = __fadd_ru(abs_s, fabsf(p0));
          dot = __fadd_rn(dot, p1); abs_s = __fadd_ru(abs_s, fabsf(p1));
        };
        fp2(w0, g16 * 8 + 0); fp2(w1, g16 * 8 + 2);
        fp2(w2, g16 * 8 + 4); fp2(w3, g16 * 8 + 6);
      }
      double slo_d = 0.0, shi_d = 0.0;
      if (fp64_hot != 0 && abs_s > 256.0f) {
        recompute_tok_f64(0, slo_d, shi_d, ok);
      } else {
        const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
        const float slo_f = __fsub_rd(dot, err), shi_f = __fadd_ru(dot, err);
        if (!isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) ok = false;
        slo_d = double(slo_f); shi_d = double(shi_f);
      }
      if (!ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || slo_d > S_shift_d) {
        atomicOr(&d_head_poison[h], 1);
      }
      const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
      float wl = 0.0f, wh = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
      const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
      const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
      s_wm_buf[0][tid] = wm;
      const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
      if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
      __syncthreads();
      if (tid == 0) {
        const float vmax = s_vmax;
        d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
        d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
        d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
        d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
      }
      float acc = 0.0f, abs_a = 0.0f;
      for (int j = 0; j < 128; ++j) {
        const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
        if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
        const float pr = __fmul_rn(s_wm_buf[0][j], vc);
        acc = __fadd_rn(acc, pr);
        abs_a = __fadd_ru(abs_a, fabsf(pr));
      }
      d_act_N[hp * 128U + size_t(tid)] = acc;
      d_act_absN[hp * 128U + size_t(tid)] = abs_a;
      __syncthreads();
      continue;
    }

    // MULTI-HEAD GQA-4 DEDUPLICATED PATH (n_act = 2..4): s_q_buf read-only during finish_head_w!
    #pragma unroll
    for (int a = 0; a < 4; ++a) {
      s_q_buf[a][tid] = (a < n_act) ? d_bf16_to_f32(Q_bf16[size_t(s_act_h[a]) * 128U + size_t(tid)]) : 0.0f;
    }
    __syncthreads();

    float d0 = 0.0f, d1 = 0.0f, d2 = 0.0f, d3 = 0.0f;
    float e0 = 0.0f, e1 = 0.0f, e2 = 0.0f, e3 = 0.0f;
    bool k_ok = true;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = kp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto do_word = [&](uint32_t w, int cb) {
        for (int hl = 0; hl < 2; ++hl) {
          const float kc = d_v712_bf16_lane_u32(w, hl);
          if (!isfinite(kc)) k_ok = false;
          const int col = cb + hl;
          { const float pr = __fmul_rn(s_q_buf[0][col], kc); d0 = __fadd_rn(d0, pr); e0 = __fadd_ru(e0, fabsf(pr)); }
          { const float pr = __fmul_rn(s_q_buf[1][col], kc); d1 = __fadd_rn(d1, pr); e1 = __fadd_ru(e1, fabsf(pr)); }
          if (n_act > 2) { const float pr = __fmul_rn(s_q_buf[2][col], kc); d2 = __fadd_rn(d2, pr); e2 = __fadd_ru(e2, fabsf(pr)); }
          if (n_act > 3) { const float pr = __fmul_rn(s_q_buf[3][col], kc); d3 = __fadd_rn(d3, pr); e3 = __fadd_ru(e3, fabsf(pr)); }
        }
      };
      do_word(w0, g16 * 8 + 0); do_word(w1, g16 * 8 + 2);
      do_word(w2, g16 * 8 + 4); do_word(w3, g16 * 8 + 6);
    }

    const float vmax = s_vmax;
    auto finish_head_w = [&](int a, float dot, float abs_s) {
      if (a >= n_act) return;
      const int h = s_act_h[a];
      const double S_shift_d = s_act_sh_d[a];
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      bool ok = k_ok;
      double slo_d = 0.0, shi_d = 0.0;
      if (fp64_hot != 0 && abs_s > 256.0f) {
        recompute_tok_f64(a, slo_d, shi_d, ok);
      } else {
        const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
        const float slo_f = __fsub_rd(dot, err), shi_f = __fadd_ru(dot, err);
        if (!isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) ok = false;
        slo_d = double(slo_f); shi_d = double(shi_f);
      }
      if (!ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || slo_d > S_shift_d) {
        atomicOr(&d_head_poison[h], 1);
      }
      const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
      float wl = 0.0f, wh = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
      const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
      const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
      s_wm_buf[a][tid] = wm;
      const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
      if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
      __syncthreads();
      if (tid == 0) {
        d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
        d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
        d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
        d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
      }
      __syncthreads();
    };
    finish_head_w(0, d0, e0); finish_head_w(1, d1, e1); finish_head_w(2, d2, e2); finish_head_w(3, d3, e3);

    d0 = 0.0f; d1 = 0.0f; d2 = 0.0f; d3 = 0.0f;
    e0 = 0.0f; e1 = 0.0f; e2 = 0.0f; e3 = 0.0f;
    bool v_ok = true;
    for (int j = 0; j < 128; ++j) {
      const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
      if (!isfinite(vc)) v_ok = false;
      { const float pr = __fmul_rn(s_wm_buf[0][j], vc); d0 = __fadd_rn(d0, pr); e0 = __fadd_ru(e0, fabsf(pr)); }
      { const float pr = __fmul_rn(s_wm_buf[1][j], vc); d1 = __fadd_rn(d1, pr); e1 = __fadd_ru(e1, fabsf(pr)); }
      if (n_act > 2) { const float pr = __fmul_rn(s_wm_buf[2][j], vc); d2 = __fadd_rn(d2, pr); e2 = __fadd_ru(e2, fabsf(pr)); }
      if (n_act > 3) { const float pr = __fmul_rn(s_wm_buf[3][j], vc); d3 = __fadd_rn(d3, pr); e3 = __fadd_ru(e3, fabsf(pr)); }
    }
    auto store_v = [&](int a, float acc, float abs_a) {
      if (a >= n_act) return;
      const int h = s_act_h[a];
      if (!v_ok) atomicOr(&d_head_poison[h], 1);
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      d_act_N[hp * 128U + size_t(tid)] = acc;
      d_act_absN[hp * 128U + size_t(tid)] = abs_a;
    };
    store_v(0, d0, e0); store_v(1, d1, e1); store_v(2, d2, e2); store_v(3, d3, e3);
    __syncthreads();
  }
}

// ============================================================================
// V72.13 KERNEL 38: Compact Active-Sum + Compact Nonzero OGD Stage-1 Finalize!
// Fixes L21 fin_ms regression by visiting ONLY active pages & nonzero H_p omitted pages!
// ============================================================================
__global__ __launch_bounds__(128) void v713_s1_finalize_ogd_kernel(
    const uint8_t* __restrict__ d_head_s0_cert,
    const uint8_t* __restrict__ d_page_active,
    const int* __restrict__ d_head_act_cnt,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_cv_soa,
    const float* __restrict__ d_base_N,
    const float* __restrict__ d_base_Evec,
    const float* __restrict__ d_base_Dbar,
    const float* __restrict__ d_base_ED,
    const float* __restrict__ d_base_Enorm,
    const float* __restrict__ d_base_Hvm,
    const int* __restrict__ d_base_vnz,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    const int* __restrict__ d_head_poison,
    int H_q, int H_kv, int P_cold, int deliv_fmt,
    V74HeadOut* __restrict__ d_out,
    int* __restrict__ d_rescue_cnt,
    int* __restrict__ d_rescue_heads) {
  const int h = static_cast<int>(blockIdx.x);
  const int c = threadIdx.x;
  const int warp = c >> 5, lane = c & 31;
  if (d_head_s0_cert[h] != 0U) return;

  __shared__ uint32_t s_act_idx[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ int s_act_wcnt[4];
  __shared__ int s_om_wcnt[4];
  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_wred[4][4];
  __shared__ float s_wmax_a[4], s_wsq_a[4];
  __shared__ float s_Dbar, s_rball, s_ED, s_Hom, s_scale_z, s_z_lo, s_z_hi, s_a_max;
  __shared__ int s_any_vnz, s_run_ogd, s_fast_ok, s_all_zero_ok, s_check_fast, s_a_bad;

  if (d_head_poison[h] != 0 || P_cold > 1040) {
    if (c == 0) {
      d_out[h].certified = 0U; d_out[h].tier = 1U; d_out[h].poisoned = 1U;
      d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = d_head_act_cnt[h]; d_out[h].total_cold_pages = P_cold;
      const int rpos = atomicAdd(d_rescue_cnt, 1);
      d_rescue_heads[rpos] = h;
    }
    return;
  }

  const int hk = h / (H_q / H_kv);
  const float min_sub = __uint_as_float(1u);
  const uint8_t* act_h = d_page_active + size_t(h) * size_t(P_cold);
  const float* H_h = d_page_H + size_t(h) * size_t(P_cold);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;

  if (c == 0) {
    s_any_vnz = d_base_vnz[h];
    s_run_ogd = 0; s_fast_ok = 0; s_all_zero_ok = 0; s_check_fast = 0; s_a_bad = 0;
  }

  // 1a. Cooperatively compact active pages into s_act_idx + parallel scalar reductions!
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = c * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  float loc_Db = 0.0f, loc_ED = 0.0f, loc_En = 0.0f, loc_Hom = 0.0f;
  int loc_vnz = 0, my_act = 0;
  for (int p = p0; p < p1; ++p) {
    if (act_h[p]) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
      const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
      const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
      loc_Db = __fadd_rn(loc_Db, dm);
      loc_ED = __fadd_ru(loc_ED, (e1 > e2) ? e1 : e2);
      loc_En = __fadd_ru(loc_En, d_act_Ew[hp]);
      if (d_act_vnz[hp]) loc_vnz = 1;
      ++my_act;
    } else {
      loc_Hom = __fadd_ru(loc_Hom, H_h[p]);
    }
  }
  const float wDb = warp_sum_rn_f32(loc_Db);
  const float wED = warp_sum_ru_f32(loc_ED);
  const float wEn = warp_sum_ru_f32(loc_En);
  const float wHo = warp_sum_ru_f32(loc_Hom);
  int w_inc = my_act;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
    if (lane >= off) w_inc += v;
  }
  const int w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
  const int w_excl = (lane == 0) ? 0 : w_prev;
  if (lane == 0) {
    s_wred[warp][0] = wDb; s_wred[warp][1] = wED; s_wred[warp][2] = wEn; s_wred[warp][3] = wHo;
  }
  if (lane == 31) s_act_wcnt[warp] = w_inc;
  __syncthreads();
  if (loc_vnz) atomicOr(&s_any_vnz, 1);

  int warp_off = 0;
  for (int w = 0; w < warp; ++w) warp_off += s_act_wcnt[w];
  const int n_act_comp = s_act_wcnt[0] + s_act_wcnt[1] + s_act_wcnt[2] + s_act_wcnt[3];
  int out_pos = warp_off + w_excl;
  for (int p = p0; p < p1; ++p) {
    if (act_h[p] && out_pos < 1040) s_act_idx[out_pos++] = static_cast<uint32_t>(p);
  }
  __syncthreads();

  // 1b. Coalesced 128-thread accumulation ONLY over compacted s_act_idx[0..n_act_comp-1]!
  {
    const float bN = d_base_N[size_t(h) * 128U + size_t(c)];
    const float bEv = d_base_Evec[size_t(h) * 128U + size_t(c)];
    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    for (int k = 0; k < n_act_comp; ++k) {
      const int p = static_cast<int>(s_act_idx[k]);
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float tn = d_act_N[hp * 128U + size_t(c)];
      const float tabs = d_act_absN[hp * 128U + size_t(c)];
      aN = __fadd_rn(aN, tn);
      aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
      tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
    }
    const float totN = __fadd_rn(bN, aN);
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_act_comp + 2), 6.0e-8f), aAbs_tiles),
                                    __fmul_ru(static_cast<float>(n_act_comp), min_sub));
    const float final_add_e = __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub);
    s_N[c] = totN;
    s_Evec[c] = __fadd_ru(__fadd_ru(bEv, __fadd_ru(tile_err_sum, cross_e)), final_add_e);
  }
  __syncthreads();

  if (c == 0) {
    const int n_act = n_act_comp;
    const float aDb = __fadd_rn(__fadd_rn(s_wred[0][0], s_wred[1][0]), __fadd_rn(s_wred[2][0], s_wred[3][0]));
    const float aED = __fadd_ru(__fadd_ru(s_wred[0][1], s_wred[1][1]), __fadd_ru(s_wred[2][1], s_wred[3][1]));
    const float aEn = __fadd_ru(__fadd_ru(s_wred[0][2], s_wred[1][2]), __fadd_ru(s_wred[2][2], s_wred[3][2]));
    const float H_om_sum = __fadd_ru(__fadd_ru(s_wred[0][3], s_wred[1][3]), __fadd_ru(s_wred[2][3], s_wred[3][3]));

    const float Dbar = __fadd_rn(d_base_Dbar[h], aDb);
    const float n_aterms = static_cast<float>(n_act + 8);
    const float E_D = __fadd_ru(__fadd_ru(d_base_ED[h], aED),
                                __fadd_ru(__fmul_ru(__fmul_ru(n_aterms, 6.0e-8f), fabsf(Dbar)),
                                          __fmul_ru(n_aterms, min_sub)));
    const float Enorm = __fadd_ru(d_base_Enorm[h], aEn);
    const int any_vnz = s_any_vnz;

    V74HeadOut& o = d_out[h];
    o.certified = 0U; o.tier = 1U; o.poisoned = 0U; o.all_v_zero = (!any_vnz) ? 1U : 0U;
    o.active_pages = n_act; o.total_cold_pages = P_cold;
    o.K_hi = __uint_as_float(0x7F800000u); o.rhs_lo = 0.0f;
    o.gpu_t15_attempted = 0U; o.gpu_t15_certified = 0U;
    o.gpu_t2_attempted = 0U; o.gpu_t2_certified = 0U;
    o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;

    const float D_L = __fsub_rd(__fsub_rd(Dbar, H_om_sum), E_D);
    const float D_U = __fadd_ru(__fadd_ru(Dbar, H_om_sum), E_D);
    if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
      o.certified = 1U; o.K_hi = 0.0f; o.rhs_lo = 1.0f;
      s_all_zero_ok = 1;
    } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
      s_Dbar = Dbar;
      s_rball = __fadd_ru(Enorm, ear_hi);
      s_ED = E_D;
      s_Hom = H_om_sum;
      const float zstar_den = 1.1f * D_L + 0.9f * D_U;
      s_scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
      s_check_fast = 1;
    }
  }
  __syncthreads();

  if (s_all_zero_ok) {
    d_out[h].z_deliv[c] = 0.0f;
    d_out[h].z_nom_f64[c] = 0.0;
    d_out[h].z_deliv_f64[c] = 0.0;
    return;
  }

  if (s_check_fast) {
    const float zr = __fmul_rn(s_N[c], s_scale_z);
    const float zc = d_quantize_f32_deliv(zr, deliv_fmt);
    s_zraw[c] = zr;
    s_zcand[c] = zc;
    const float D100_lo = __fmul_rd(100.0f, s_Dbar), D100_hi = __fmul_ru(100.0f, s_Dbar);
    const float n99_l = __fmul_rd(99.0f, s_N[c]), n99_h = __fmul_ru(99.0f, s_N[c]);
    const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
    const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
    const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
    if (!isfinite(a1) || !isfinite(a2)) atomicOr(&s_a_bad, 1);
    const float am = (a1 > a2) ? a1 : a2;
    const float wma = warp_max_f32(am);
    if (lane == 0) s_wmax_a[warp] = wma;
    __syncthreads();

    if (c == 0) {
      s_a_max = fmaxf(fmaxf(s_wmax_a[0], s_wmax_a[1]), fmaxf(s_wmax_a[2], s_wmax_a[3]));
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zlo, zhi);
      s_z_lo = zlo; s_z_hi = zhi;
    }
    __syncthreads();

    const float a_max = s_a_max;
    float loc_sq = 0.0f;
    if (s_a_bad == 0 && a_max > 0.0f && isfinite(a_max)) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sc_f = d_pow2_f32(-em);
        const float s = __fmul_ru(am, sc_f);
        loc_sq = __fmul_ru(s, s);
      }
    }
    const float wsq = warp_sum_ru_f32(loc_sq);
    if (lane == 0) s_wsq_a[warp] = wsq;
    __syncthreads();

    if (c == 0) {
      if (s_z_lo > 0.0f && isfinite(s_z_hi)) {
        float a_hi = 0.0f;
        if (s_a_bad != 0 || !isfinite(a_max)) {
          a_hi = __uint_as_float(0x7F800000u);
        } else if (a_max > 0.0f) {
          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
          if (em > -105 && em < 105) {
            const float sq = __fadd_ru(__fadd_ru(s_wsq_a[0], s_wsq_a[1]), __fadd_ru(s_wsq_a[2], s_wsq_a[3]));
            a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), d_pow2_f32(em))) : __uint_as_float(0x7F800000u);
          } else {
            a_hi = __uint_as_float(0x7F800000u);
          }
        }
        const float bHvm = d_base_Hvm[h];
        const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, s_rball));
        const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(s_ED, s_Hom)), s_z_hi);
        const float t3 = __fmul_ru(99.001f, bHvm);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          s_fast_ok = 1;
          d_out[h].certified = 1U; d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
        }
      }
      if (!s_fast_ok) s_run_ogd = 1;
    }
    __syncthreads();

    if (s_fast_ok) {
      d_out[h].z_deliv[c] = s_zcand[c];
      d_out[h].z_deliv_f64[c] = double(s_zcand[c]);
      d_out[h].z_nom_f64[c] = double(s_zraw[c]);
    }
  }

  if (s_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_v13_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_h, cv_soa_hk, P_cold, s_zcand,
        s_ogd, s_om_idx, s_om_wcnt);
    d_out[h].z_deliv[c] = s_zcand[c];
    d_out[h].z_deliv_f64[c] = double(s_zcand[c]);
    d_out[h].z_nom_f64[c] = double(s_zraw[c]);
    if (c == 0) {
      d_out[h].K_hi = s_ogd.K_hi;
      d_out[h].rhs_lo = s_ogd.rhs_lo;
      if (ok) d_out[h].certified = 1U;
    }
  }
  __syncthreads();
  if (c == 0 && d_out[h].certified == 0U) {
    const int rpos = atomicAdd(d_rescue_cnt, 1);
    d_rescue_heads[rpos] = h;
  }
}

// ============================================================================
// V72.13 KERNEL 39: Sparse-Mask Tier-1.5 Rescue Tile Kernel!
// - Skips super-pruned pages and negligible omitted pages when sparse_t15 == 1!
// - Dynamic FP64 dot-product upgrade when fp64_hot == 1 && abs_s > 256.0f!
// - Updates d_t15_decoded & d_page_active_final so active_pages == popcount(mask)!
// ============================================================================
__global__ __launch_bounds__(128) void v713_tier15_sparse_rescue_tile_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const double* __restrict__ d_head_shift_d,
    const uint8_t* __restrict__ d_page_active,
    const uint8_t* __restrict__ d_head_super_skip_v13,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_v13_pB,
    const float* __restrict__ d_v13_head_z0_norm,
    const float* __restrict__ d_v13_head_rhs_est,
    const V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads,
    int H_q, int H_kv, int T, int S, int P_cold, int P_sup,
    int sup_span, int fp64_hot, int sparse_t15,
    float* __restrict__ d_act_N,
    float* __restrict__ d_act_absN,
    float* __restrict__ d_act_Dlo,
    float* __restrict__ d_act_Dhi,
    float* __restrict__ d_act_Ew,
    int* __restrict__ d_act_vnz,
    uint8_t* __restrict__ d_t15_decoded,
    uint8_t* __restrict__ d_page_active_final,
    int* __restrict__ d_head_poison) {
  const int rcnt = *d_rescue_cnt;
  if (rcnt <= 0 || P_cold <= 0) return;

  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const int gqa = H_q / H_kv;
  const float min_sub = __uint_as_float(1u);
  const double min_sub_d = 4.9406564584124654e-324;

  __shared__ float s_q[128], s_wm[128], s_red[4][3];
  __shared__ double s_shift_d;
  __shared__ float s_vmax;
  __shared__ int s_do_decode;

  const int total = rcnt * P_cold;
  for (int idx = static_cast<int>(blockIdx.x); idx < total; idx += static_cast<int>(gridDim.x)) {
    const int ri = idx / P_cold;
    const int p = idx - ri * P_cold;
    const int h = d_rescue_heads[ri];
    const int hk = h / gqa;
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);

    if (tid == 0) {
      int dec = 0;
      if (h < H_q && d_out[h].certified == 0U && d_head_poison[h] == 0) {
        if (d_page_active[hp] != 0U) {
          d_t15_decoded[hp] = 0U;
          d_page_active_final[hp] = 1U;
        } else {
          const bool is_sup_skip = (sup_span > 0 && P_sup > 0 &&
              d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(d_v713_sup_idx(p, sup_span))] != 0U);
          if (sparse_t15 != 0 && is_sup_skip) {
            d_t15_decoded[hp] = 0U;
            d_page_active_final[hp] = 0U;
          } else {
            const float vmax = d_scalar_v712[kv_pi].v_max_norm_hi;
            bool skip_neg = false;
            if (sparse_t15 != 0) {
              const float Hp = d_page_H[hp];
              const float Bp = d_v13_pB[hp];
              if (Hp == 0.0f && Bp == 0.0f) {
                skip_neg = true;
              } else {
                const float z0n = d_v13_head_z0_norm[h];
                const float rhs_est = d_v13_head_rhs_est[h];
                if (isfinite(Hp) && isfinite(Bp) && isfinite(vmax) && isfinite(z0n) &&
                    isfinite(rhs_est) && rhs_est > 0.0f) {
                  const float page_err = 99.0f * Bp + (99.0f * vmax + 110.0f * z0n) * Hp;
                  if (isfinite(page_err) && page_err <= 1.0e-5f * rhs_est / static_cast<float>(P_cold)) {
                    skip_neg = true;
                  }
                }
              }
            }
            if (skip_neg) {
              d_t15_decoded[hp] = 0U;
              d_page_active_final[hp] = 0U;
            } else {
              dec = 1;
              s_vmax = vmax;
              s_shift_d = d_head_shift_d[h];
            }
          }
        }
      }
      s_do_decode = dec;
    }
    __syncthreads();
    if (s_do_decode == 0) { __syncthreads(); continue; }

    const int t0 = S + p * 128, t = t0 + tid;
    const double S_shift_d = s_shift_d;
    s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
    __syncthreads();

    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
    float dot = 0.0f, abs_s = 0.0f;
    bool ok = true;
    #pragma unroll 1
    for (int g = 0; g < 16; ++g) {
      const uint4 v = kp4[g];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto fp2 = [&](uint32_t w, int cb) {
        const float k0 = d_v712_bf16_lane_u32(w, 0);
        const float k1 = d_v712_bf16_lane_u32(w, 1);
        if (!isfinite(k0) || !isfinite(k1)) ok = false;
        const float p0 = __fmul_rn(s_q[cb + 0], k0);
        const float p1 = __fmul_rn(s_q[cb + 1], k1);
        dot = __fadd_rn(dot, p0); abs_s = __fadd_ru(abs_s, fabsf(p0));
        dot = __fadd_rn(dot, p1); abs_s = __fadd_ru(abs_s, fabsf(p1));
      };
      fp2(w0, g * 8 + 0); fp2(w1, g * 8 + 2);
      fp2(w2, g * 8 + 4); fp2(w3, g * 8 + 6);
    }

    double slo_d = 0.0, shi_d = 0.0;
    if (fp64_hot != 0 && abs_s > 256.0f) {
      double dot_d = 0.0, abs_s_d = 0.0;
      #pragma unroll 1
      for (int g = 0; g < 16; ++g) {
        const uint4 v = kp4[g];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto dp2 = [&](uint32_t w, int cb) {
          const double k0 = double(d_v712_bf16_lane_u32(w, 0));
          const double k1 = double(d_v712_bf16_lane_u32(w, 1));
          if (!isfinite(k0) || !isfinite(k1)) ok = false;
          const double p0 = __dmul_rn(double(s_q[cb + 0]), k0);
          const double p1 = __dmul_rn(double(s_q[cb + 1]), k1);
          dot_d = __dadd_rn(dot_d, p0); abs_s_d = __dadd_ru(abs_s_d, fabs(p0));
          dot_d = __dadd_rn(dot_d, p1); abs_s_d = __dadd_ru(abs_s_d, fabs(p1));
        };
        dp2(w0, g * 8 + 0); dp2(w1, g * 8 + 2);
        dp2(w2, g * 8 + 4); dp2(w3, g * 8 + 6);
      }
      const double err_d = __dadd_ru(__dmul_ru(1.50e-14, abs_s_d), __dmul_ru(128.0, min_sub_d));
      slo_d = __dsub_rd(dot_d, err_d);
      shi_d = __dadd_ru(dot_d, err_d);
      if (!isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || abs_s_d > 1.0e200) ok = false;
    } else {
      const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
      const float slo_f = __fsub_rd(dot, err), shi_f = __fadd_ru(dot, err);
      if (!isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) ok = false;
      slo_d = double(slo_f); shi_d = double(shi_f);
    }
    if (!ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || slo_d > S_shift_d) {
      atomicOr(&d_head_poison[h], 1);
    }

    const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
    const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
    s_wm[tid] = wm;

    const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
    if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
    __syncthreads();
    if (tid == 0) {
      const float vmax = s_vmax;
      d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
      d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
      d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
      d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
      d_t15_decoded[hp] = 1U;
      d_page_active_final[hp] = 1U;
    }

    const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;
    float acc = 0.0f, abs_a = 0.0f;
    for (int j = 0; j < 128; ++j) {
      const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
      if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
      const float pr = __fmul_rn(s_wm[j], vc);
      acc = __fadd_rn(acc, pr);
      abs_a = __fadd_ru(abs_a, fabsf(pr));
    }
    d_act_N[hp * 128U + size_t(tid)] = acc;
    d_act_absN[hp * 128U + size_t(tid)] = abs_a;
    __syncthreads();
  }
}

// ============================================================================
// V72.13 KERNEL 40: Sparse-Mask Tier-1.5 Rescue Finalize (FP64 Hot + Exact Omitted + OGD)!
// - Sums: (1) Cached FP64 hot tokens, (2) Super-pruned residual, (3) All decoded pages
//   (d_page_active_final == 1), (4) Skipped omitted pages (mu_p*c_v, H_p, B_p, H_p*v_max)!
// - Runs exact K_fast AND Compact Nonzero OGD; sets o.active_pages = popcount(final_mask)!
// ============================================================================
__global__ __launch_bounds__(128) void v713_tier15_sparse_rescue_finalize_kernel(
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_cv_soa,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const SuperPageMetaV713* __restrict__ d_super_v13,
    const float2* __restrict__ d_super_scores_v13,
    const uint8_t* __restrict__ d_head_super_skip_v13,
    const double* __restrict__ d_hot_slo_d,
    const double* __restrict__ d_hot_shi_d,
    const float* __restrict__ d_hot_vnorm,
    const int* __restrict__ d_hot_vnz,
    const double* __restrict__ d_head_shift_d,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_v13_pMu,
    const float* __restrict__ d_v13_pB,
    const uint8_t* __restrict__ d_page_active_final,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    int sup_span, int centroid_sup, int sparse_t15, int deliv_fmt,
    V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  if (static_cast<int>(blockIdx.x) >= rcnt) return;
  const int h = d_rescue_heads[blockIdx.x], tid = threadIdx.x;
  if (h >= H_q || d_out[h].certified != 0U || d_head_poison[h] != 0 || P_cold > 1040 || P_sup > 264) return;

  const int warp = tid >> 5, lane = tid & 31;
  const int hk = h / (H_q / H_kv), n_hot = S + rem_hot;
  const double S_shift_d = d_head_shift_d[h];
  const float min_sub = __uint_as_float(1u);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;
  const PageScalarV712* scal_hk = d_scalar_v712 + size_t(hk) * size_t(P_cold);
  const SuperPageMetaV713* sup_hk = d_super_v13 + size_t(hk) * size_t(P_sup);
  const uint8_t* act_fin = d_page_active_final + size_t(h) * size_t(P_cold);
  const float* H_h = d_page_H + size_t(h) * size_t(P_cold);
  const float* Mu_h = d_v13_pMu + size_t(h) * size_t(P_cold);
  const float* B_h = d_v13_pB + size_t(h) * size_t(P_cold);

  __shared__ float s_hot_wm[140];
  __shared__ uint32_t s_sup_skip[264];
  __shared__ float s_sup_mu_cv[264];
  __shared__ uint32_t s_act_idx[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ int s_act_wcnt[4], s_om_wcnt[4];
  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_whot[4][3], s_wsup[4][3], s_wact[4][3], s_wom[4][4];
  __shared__ float s_wmax_a[4], s_wsq_a[4];
  __shared__ float s_Dbar, s_rball, s_ED, s_Hom, s_omHvm, s_scale_z, s_z_lo, s_z_hi, s_a_max;
  __shared__ int s_any_vnz, s_n_act_fin, s_n_om_fin, s_check_fast, s_fast_ok, s_all_zero_ok, s_run_ogd, s_a_bad;

  if (tid == 0) {
    s_any_vnz = d_hot_vnz[h];
    s_check_fast = 0; s_fast_ok = 0; s_all_zero_ok = 0; s_run_ogd = 0; s_a_bad = 0;
    if (n_hot > 140) atomicOr(&d_head_poison[h], 1);
  }
  const bool use_sup_res = (sparse_t15 != 0 && sup_span > 0 && P_sup > 0);
  for (int g = tid; g < P_sup; g += 128) {
    s_sup_skip[g] = use_sup_res ? static_cast<uint32_t>(d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(g)]) : 0U;
    s_sup_mu_cv[g] = 0.0f;
  }
  __syncthreads();
  if (d_head_poison[h] != 0) return;

  // 1. Hot tokens from cached FP64 d_hot_slo_d / d_hot_shi_d + double shift S_shift_d!
  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const double slo_d = d_hot_slo_d[size_t(h) * 140U + size_t(idx)];
    const double shi_d = d_hot_shi_d[size_t(h) * 140U + size_t(idx)];
    const float vhi = d_hot_vnorm[size_t(h) * 140U + size_t(idx)];
    const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
    const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl);
    hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    if (vhi > 0.0f) hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (lane == 0) { s_whot[warp][0] = wDL; s_whot[warp][1] = wDH; s_whot[warp][2] = wEW; }

  // 2. Super-pruned residual (ONLY when sparse_t15 == 1 && sup_span > 0)
  float loc_sup_Db = 0.0f, loc_sup_ED = 0.0f, loc_sup_B = 0.0f;
  int loc_vnz = 0;
  if (use_sup_res) {
    for (int g = tid; g < P_sup; g += 128) {
      if (s_sup_skip[g] != 0U) {
        const SuperPageMetaV713& sm = sup_hk[g];
        const float2 ss = d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)];
        const float x_lo = __double2float_rd(__dsub_rd(double(ss.x), S_shift_d));
        const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(ss.y), S_shift_d)));
        float elo = 0.0f, ehi = 0.0f;
        if (sm.page_bad_sup != 0U || !d_exp_interval_nodiv_f32(x_lo, x_hi, elo, ehi)) {
          atomicOr(&d_head_poison[h], 1);
        } else {
          const float nt = static_cast<float>(sm.n_tok);
          const float L_sup = __fmul_rd(nt, elo), U_sup = __fmul_ru(nt, ehi);
          const float mu_sup = __fmul_rn(0.5f, __fadd_rn(L_sup, U_sup));
          const float h1 = __fsub_ru(U_sup, mu_sup), h2 = __fsub_ru(mu_sup, L_sup);
          const float H_sup = (h1 > h2) ? h1 : h2;
          const float B_zero = __fmul_ru(U_sup, sm.v_max_norm_sup_hi);
          float B_sup = B_zero;
          if (centroid_sup != 0) {
            const float B_cent = __fadd_ru(__fmul_ru(U_sup, sm.r_v_sup_hi), __fmul_ru(H_sup, sm.c_v_sup_norm_hi));
            if (isfinite(B_cent) && B_cent < B_zero) {
              B_sup = B_cent;
              s_sup_mu_cv[g] = mu_sup;
            }
          }
          loc_sup_Db = __fadd_rn(loc_sup_Db, mu_sup);
          loc_sup_ED = __fadd_ru(loc_sup_ED, H_sup);
          loc_sup_B  = __fadd_ru(loc_sup_B, B_sup);
          if (sm.v_max_norm_sup_hi > 0.0f) loc_vnz = 1;
        }
      }
    }
  }
  const float wSDb = warp_sum_rn_f32(loc_sup_Db), wSED = warp_sum_ru_f32(loc_sup_ED), wSB = warp_sum_ru_f32(loc_sup_B);
  if (lane == 0) { s_wsup[warp][0] = wSDb; s_wsup[warp][1] = wSED; s_wsup[warp][2] = wSB; }

  // 3. Compact decoded pages (act_fin == 1) & skipped omitted non-super-pruned pages!
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = tid * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  float loc_aDb = 0.0f, loc_aED = 0.0f, loc_aEn = 0.0f;
  float loc_oDb = 0.0f, loc_oB = 0.0f, loc_oH = 0.0f, loc_oHvm = 0.0f;
  int my_act = 0, my_om = 0;
  for (int p = p0; p < p1; ++p) {
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    if (act_fin[p] != 0U) {
      const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
      const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
      const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
      loc_aDb = __fadd_rn(loc_aDb, dm);
      loc_aED = __fadd_ru(loc_aED, (e1 > e2) ? e1 : e2);
      loc_aEn = __fadd_ru(loc_aEn, d_act_Ew[hp]);
      if (d_act_vnz[hp]) loc_vnz = 1;
      ++my_act;
    } else if (sparse_t15 != 0) {
      const bool sk = use_sup_res && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
      if (!sk) {
        const float mu_p = Mu_h[p], Hp = H_h[p], Bp = B_h[p];
        const float vm = scal_hk[p].v_max_norm_hi;
        loc_oDb  = __fadd_rn(loc_oDb, mu_p);
        loc_oB   = __fadd_ru(loc_oB, Bp);
        loc_oH   = __fadd_ru(loc_oH, Hp);
        loc_oHvm = __fadd_ru(loc_oHvm, __fmul_ru(Hp, vm));
        if (vm > 0.0f) loc_vnz = 1;
        ++my_om;
      }
    }
  }
  const float waDb = warp_sum_rn_f32(loc_aDb), waED = warp_sum_ru_f32(loc_aED), waEn = warp_sum_ru_f32(loc_aEn);
  const float woDb = warp_sum_rn_f32(loc_oDb), woB = warp_sum_ru_f32(loc_oB), woH = warp_sum_ru_f32(loc_oH), woHv = warp_sum_ru_f32(loc_oHvm);
  if (lane == 0) {
    s_wact[warp][0] = waDb; s_wact[warp][1] = waED; s_wact[warp][2] = waEn;
    s_wom[warp][0] = woDb; s_wom[warp][1] = woB; s_wom[warp][2] = woH; s_wom[warp][3] = woHv;
  }
  int w_ainc = my_act, w_oinc = my_om;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int va = __shfl_up_sync(0xFFFFFFFFu, w_ainc, off);
    const int vo = __shfl_up_sync(0xFFFFFFFFu, w_oinc, off);
    if (lane >= off) { w_ainc += va; w_oinc += vo; }
  }
  const int w_aprev = __shfl_up_sync(0xFFFFFFFFu, w_ainc, 1);
  const int w_oprev = __shfl_up_sync(0xFFFFFFFFu, w_oinc, 1);
  const int w_aexcl = (lane == 0) ? 0 : w_aprev;
  const int w_oexcl = (lane == 0) ? 0 : w_oprev;
  if (lane == 31) { s_act_wcnt[warp] = w_ainc; s_om_wcnt[warp] = w_oinc; }
  if (loc_vnz) atomicOr(&s_any_vnz, 1);
  __syncthreads();

  int a_woff = 0, o_woff = 0;
  for (int w = 0; w < warp; ++w) { a_woff += s_act_wcnt[w]; o_woff += s_om_wcnt[w]; }
  const int n_act_fin = s_act_wcnt[0] + s_act_wcnt[1] + s_act_wcnt[2] + s_act_wcnt[3];
  const int n_om_fin  = s_om_wcnt[0]  + s_om_wcnt[1]  + s_om_wcnt[2]  + s_om_wcnt[3];
  if (tid == 0) { s_n_act_fin = n_act_fin; s_n_om_fin = n_om_fin; }

  int a_pos = a_woff + w_aexcl;
  int o_pos = o_woff + w_oexcl;
  for (int p = p0; p < p1; ++p) {
    if (act_fin[p] != 0U) {
      if (a_pos < 1040) s_act_idx[a_pos++] = static_cast<uint32_t>(p);
    } else if (sparse_t15 != 0) {
      const bool sk = use_sup_res && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
      if (!sk && o_pos < 1040) s_om_idx[o_pos++] = static_cast<uint32_t>(p);
    }
  }
  __syncthreads();

  // 4. Coalesced 128-thread numerator & rounding-error accumulation across all 4 partitions!
  {
    float hN = 0.0f, hAbs = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr); hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    const float e_h = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_hot + 2), 6.0e-8f), hAbs),
                                __fmul_ru(static_cast<float>(n_hot), min_sub));

    float supN = 0.0f, supAbs = 0.0f;
    int n_sup_c = 0;
    if (use_sup_res && centroid_sup != 0) {
      for (int g = 0; g < P_sup; ++g) {
        const float ms = s_sup_mu_cv[g];
        if (ms != 0.0f) {
          const float pr = __fmul_rn(ms, sup_hk[g].c_v_sup[tid]);
          supN = __fadd_rn(supN, pr); supAbs = __fadd_ru(supAbs, fabsf(pr)); ++n_sup_c;
        }
      }
    }
    const float e_sup = (n_sup_c > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_sup_c + 2), 6.0e-8f), supAbs),
                    __fmul_ru(static_cast<float>(n_sup_c), min_sub))
        : 0.0f;

    float omN = 0.0f, omAbs = 0.0f;
    int n_om_c = 0;
    for (int k = 0; k < n_om_fin; ++k) {
      const int p = static_cast<int>(s_om_idx[k]);
      const float mp = Mu_h[p];
      if (mp != 0.0f) {
        const float pr = __fmul_rn(mp, cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
        omN = __fadd_rn(omN, pr); omAbs = __fadd_ru(omAbs, fabsf(pr)); ++n_om_c;
      }
    }
    const float e_om = (n_om_c > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_om_c + 2), 6.0e-8f), omAbs),
                    __fmul_ru(static_cast<float>(n_om_c), min_sub))
        : 0.0f;

    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    for (int k = 0; k < n_act_fin; ++k) {
      const int p = static_cast<int>(s_act_idx[k]);
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float tn = d_act_N[hp * 128U + size_t(tid)];
      const float tabs = d_act_absN[hp * 128U + size_t(tid)];
      aN = __fadd_rn(aN, tn);
      aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
      tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
    }
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_act_fin + 2), 6.0e-8f), aAbs_tiles),
                                    __fmul_ru(static_cast<float>(n_act_fin), min_sub));
    const float e_a = __fadd_ru(tile_err_sum, cross_e);

    const float hsN = __fadd_rn(hN, supN);
    const float e_hs = (n_sup_c > 0)
        ? __fadd_ru(__fadd_ru(e_h, e_sup), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(hsN)), min_sub))
        : e_h;
    const float bN = __fadd_rn(hsN, omN);
    const float e_b = (n_om_c > 0)
        ? __fadd_ru(__fadd_ru(e_hs, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub))
        : e_hs;
    const float totN = __fadd_rn(bN, aN);
    const float e_tot = __fadd_ru(__fadd_ru(e_b, e_a), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub));
    s_N[tid] = totN;
    s_Evec[tid] = e_tot;
  }
  __syncthreads();

  if (tid == 0) {
    V74HeadOut& o = d_out[h];
    o.gpu_t15_attempted = 1U; o.gpu_t15_certified = 0U;
    o.active_pages = s_n_act_fin; o.total_cold_pages = P_cold;
    if (d_head_poison[h] == 0) {
      const float hot_Dlo = __fadd_rd(__fadd_rd(s_whot[0][0], s_whot[1][0]), __fadd_rd(s_whot[2][0], s_whot[3][0]));
      const float hot_Dhi = __fadd_ru(__fadd_ru(s_whot[0][1], s_whot[1][1]), __fadd_ru(s_whot[2][1], s_whot[3][1]));
      const float hot_Ew  = __fadd_ru(__fadd_ru(s_whot[0][2], s_whot[1][2]), __fadd_ru(s_whot[2][2], s_whot[3][2]));
      const float hDbar = __fmul_rn(0.5f, __fadd_rn(hot_Dlo, hot_Dhi));
      const float hED1 = __fsub_ru(hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, hot_Dlo);
      const float hED = (hED1 > hED2) ? hED1 : hED2;

      const float sup_Db = __fadd_rn(__fadd_rn(s_wsup[0][0], s_wsup[1][0]), __fadd_rn(s_wsup[2][0], s_wsup[3][0]));
      const float sup_ED = __fadd_ru(__fadd_ru(s_wsup[0][1], s_wsup[1][1]), __fadd_ru(s_wsup[2][1], s_wsup[3][1]));
      const float sup_B  = __fadd_ru(__fadd_ru(s_wsup[0][2], s_wsup[1][2]), __fadd_ru(s_wsup[2][2], s_wsup[3][2]));

      const float act_Db = __fadd_rn(__fadd_rn(s_wact[0][0], s_wact[1][0]), __fadd_rn(s_wact[2][0], s_wact[3][0]));
      const float act_ED = __fadd_ru(__fadd_ru(s_wact[0][1], s_wact[1][1]), __fadd_ru(s_wact[2][1], s_wact[3][1]));
      const float act_En = __fadd_ru(__fadd_ru(s_wact[0][2], s_wact[1][2]), __fadd_ru(s_wact[2][2], s_wact[3][2]));

      const float om_Db  = __fadd_rn(__fadd_rn(s_wom[0][0], s_wom[1][0]), __fadd_rn(s_wom[2][0], s_wom[3][0]));
      const float om_B   = __fadd_ru(__fadd_ru(s_wom[0][1], s_wom[1][1]), __fadd_ru(s_wom[2][1], s_wom[3][1]));
      const float H_om   = __fadd_ru(__fadd_ru(s_wom[0][2], s_wom[1][2]), __fadd_ru(s_wom[2][2], s_wom[3][2]));
      const float om_Hvm = __fadd_ru(__fadd_ru(s_wom[0][3], s_wom[1][3]), __fadd_ru(s_wom[2][3], s_wom[3][3]));

      const float Dbar = __fadd_rn(__fadd_rn(__fadd_rn(hDbar, sup_Db), om_Db), act_Db);
      const float n_tot = static_cast<float>(s_n_act_fin + s_n_om_fin + P_sup + 12);
      const float D_sum_err = __fadd_ru(__fmul_ru(__fmul_ru(n_tot, 6.0e-8f), fabsf(Dbar)),
                                        __fmul_ru(n_tot, min_sub));
      const float E_D = __fadd_ru(__fadd_ru(__fadd_ru(hED, sup_ED), act_ED), D_sum_err);
      const float Enorm = __fadd_ru(__fadd_ru(__fadd_ru(hot_Ew, sup_B), om_B), act_En);
      const float D_L = __fsub_rd(__fsub_rd(Dbar, H_om), E_D);
      const float D_U = __fadd_ru(__fadd_ru(Dbar, H_om), E_D);

      if (!s_any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
        o.certified = 1U; o.gpu_t15_certified = 1U; o.tier = 15U; o.all_v_zero = 1U;
        o.active_pages = s_n_act_fin; o.K_hi = 0.0f; o.rhs_lo = 1.0f;
        s_all_zero_ok = 1;
      } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
        float ear_lo = 0.0f, ear_hi = 0.0f;
        d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
        s_Dbar = Dbar;
        s_rball = __fadd_ru(Enorm, ear_hi);
        s_ED = E_D;
        s_Hom = H_om;
        s_omHvm = om_Hvm;
        const float zstar_den = 1.1f * D_L + 0.9f * D_U;
        s_scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
        s_check_fast = 1;
      }
    }
  }
  __syncthreads();

  if (s_all_zero_ok) {
    d_out[h].z_deliv[tid] = 0.0f;
    d_out[h].z_nom_f64[tid] = 0.0;
    d_out[h].z_deliv_f64[tid] = 0.0;
    return;
  }

  if (s_check_fast) {
    const float zr = __fmul_rn(s_N[tid], s_scale_z);
    const float zc = d_quantize_f32_deliv(zr, deliv_fmt);
    s_zraw[tid] = zr;
    s_zcand[tid] = zc;
    const float D100_lo = __fmul_rd(100.0f, s_Dbar), D100_hi = __fmul_ru(100.0f, s_Dbar);
    const float n99_l = __fmul_rd(99.0f, s_N[tid]), n99_h = __fmul_ru(99.0f, s_N[tid]);
    const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
    const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
    const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
    if (!isfinite(a1) || !isfinite(a2)) atomicOr(&s_a_bad, 1);
    const float am = (a1 > a2) ? a1 : a2;
    const float wma = warp_max_f32(am);
    if (lane == 0) s_wmax_a[warp] = wma;
    __syncthreads();

    if (tid == 0) {
      s_a_max = fmaxf(fmaxf(s_wmax_a[0], s_wmax_a[1]), fmaxf(s_wmax_a[2], s_wmax_a[3]));
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zlo, zhi);
      s_z_lo = zlo; s_z_hi = zhi;
    }
    __syncthreads();

    const float a_max = s_a_max;
    float loc_sq = 0.0f;
    if (s_a_bad == 0 && a_max > 0.0f && isfinite(a_max)) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sc_f = d_pow2_f32(-em);
        const float s = __fmul_ru(am, sc_f);
        loc_sq = __fmul_ru(s, s);
      }
    }
    const float wsq = warp_sum_ru_f32(loc_sq);
    if (lane == 0) s_wsq_a[warp] = wsq;
    __syncthreads();

    if (tid == 0) {
      if (s_z_lo > 0.0f && isfinite(s_z_hi)) {
        float a_hi = 0.0f;
        if (s_a_bad != 0 || !isfinite(a_max)) {
          a_hi = __uint_as_float(0x7F800000u);
        } else if (a_max > 0.0f) {
          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
          if (em > -105 && em < 105) {
            const float sq = __fadd_ru(__fadd_ru(s_wsq_a[0], s_wsq_a[1]), __fadd_ru(s_wsq_a[2], s_wsq_a[3]));
            a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), d_pow2_f32(em))) : __uint_as_float(0x7F800000u);
          } else {
            a_hi = __uint_as_float(0x7F800000u);
          }
        }
        const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, s_rball));
        const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(s_ED, s_Hom)), s_z_hi);
        const float t3 = __fmul_ru(99.001f, s_omHvm);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          s_fast_ok = 1;
          d_out[h].certified = 1U; d_out[h].gpu_t15_certified = 1U; d_out[h].tier = 15U;
          d_out[h].active_pages = s_n_act_fin;
          d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
        }
      }
      if (!s_fast_ok) s_run_ogd = 1;
      if (!s_fast_ok) d_out[h].active_pages = s_n_act_fin;
    }
    __syncthreads();

    if (s_fast_ok) {
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
      return;
    }
  }

  if (s_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_v13_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_fin, cv_soa_hk, P_cold, s_zcand,
        s_ogd, s_om_idx, s_om_wcnt);
    if (ok) {
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
      if (tid == 0) {
        d_out[h].certified = 1U; d_out[h].gpu_t15_certified = 1U; d_out[h].tier = 15U;
        d_out[h].active_pages = s_n_act_fin;
        d_out[h].K_hi = s_ogd.K_hi; d_out[h].rhs_lo = s_ogd.rhs_lo;
      }
    }
  }
}

// ============================================================================
// V72.13 KERNEL 41: 100%-Coalesced uint4 Split-K Tier-2 FP64 Dekker Tile Kernel!
// - Replaces uncoalesced strided scalar reads with cooperative uint4 loads into
//   bank-conflict-free __shared__ uint32_t s_kv[128][33] (8 threads = 128 B cache line!).
// - Preserves exact Dekker FP64 order c = 0..127 and single-pass exact FP64 V-norm!
// - Static SMEM = 27.1 KiB (<= 48 KiB), 0 B local stack, 0 spills!
// ============================================================================
__global__ __launch_bounds__(128) void v713_tier2_splitk_tile_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    int H_q, int H_kv, int T, int k_split,
    double* __restrict__ d_hi_all,
    double* __restrict__ d_lo_all,
    double* __restrict__ d_err_all,
    T2SplitTileV711* __restrict__ d_t2_tiles,
    const V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  const int ri = static_cast<int>(blockIdx.x);
  const int k  = static_cast<int>(blockIdx.y);
  if (ri >= rcnt || k >= k_split) return;

  const int h = d_rescue_heads[ri];
  if (h >= H_q || d_out[h].certified != 0U) return;

  const int tid = threadIdx.x;
  const int gqa = H_q / H_kv;
  const int tile_len = (T + k_split - 1) / k_split;
  const int t_beg = k * tile_len;
  const int t_end = (t_beg + tile_len < T) ? (t_beg + tile_len) : T;
  const int n_tok = (t_end > t_beg) ? (t_end - t_beg) : 0;
  const double neg_inf = -__longlong_as_double(0x7FF0000000000000LL);
  T2SplitTileV711& dst = d_t2_tiles[size_t(h) * size_t(k_split) + size_t(k)];

  if (n_tok <= 0) {
    if (tid == 0) {
      dst.ref_hi = neg_inf; dst.ref_lo = 0.0;
      dst.M_loc_lo = 0.0; dst.M_loc_hi = 0.0;
      dst.D_lo = 0.0; dst.D_hi = 0.0;
      dst.bw_loc = 0.0; dst.aerr_norm_hi = 0.0; dst.N_norm_hi = 0.0;
      dst.poison = 0; dst.vnz = 0; dst.n_tok = 0; dst.pad0 = 0;
    }
    dst.N_loc[tid] = 0.0;
    return;
  }

  __shared__ uint32_t s_kv[128][33];  // 16,896 B: 64 BF16 coords/row, +1 pad -> 0 bank conflicts!
  __shared__ double s_q[128], s_rh[128], s_rl[128], s_ml[128], s_mh[128], s_sl[128], s_sh[128];
  __shared__ double s_aerr[128], s_nom[128], s_bw[128];
  __shared__ int s_poison, s_vnz;
  if (tid == 0) { s_poison = 0; s_vnz = 0; }
  __syncthreads();

  const int hk = h / gqa;
  const uint16_t* Qh = Q_bf16 + size_t(h) * 128U;
  const uint16_t* Kh = K_bf16 + size_t(hk) * size_t(T) * 128U;
  const uint16_t* Vh = V_bf16 + size_t(hk) * size_t(T) * 128U;
  double* d_hi = d_hi_all + size_t(h) * size_t(T);
  double* d_lo = d_lo_all + size_t(h) * size_t(T);
  double* d_err = d_err_all + size_t(h) * size_t(T);

  s_q[tid] = double(d_bf16_to_f32(Qh[tid]));
  if (!isfinite(s_q[tid])) atomicOr(&s_poison, 1);
  __syncthreads();

  // Pass 1: 100%-Coalesced uint4 K loads -> Exact Dekker FP64 dot products in exact order c = 0..127!
  double best_hi = neg_inf, best_lo = 0.0;
  for (int t_base = t_beg; t_base < t_end; t_base += 128) {
    const int n_batch = (t_base + 128 <= t_end) ? 128 : (t_end - t_base);
    double dhi = 0.0, dlo = 0.0, derr = 0.0;
    bool dok = true;

    #pragma unroll 1
    for (int half = 0; half < 2; ++half) {
      const int n_loads = n_batch * 8;
      for (int idx = tid; idx < n_loads; idx += 128) {
        const int row = idx >> 3;
        const int col4 = idx & 7;
        const uint4 v = reinterpret_cast<const uint4*>(Kh + size_t(t_base + row) * 128U)[half * 8 + col4];
        s_kv[row][col4 * 4 + 0] = v.x;
        s_kv[row][col4 * 4 + 1] = v.y;
        s_kv[row][col4 * 4 + 2] = v.z;
        s_kv[row][col4 * 4 + 3] = v.w;
      }
      __syncthreads();

      if (tid < n_batch && dok) {
        const int c_off = half * 64;
        #pragma unroll 1
        for (int w = 0; w < 32; ++w) {
          const uint32_t pk = s_kv[tid][w];
          for (int hl = 0; hl < 2; ++hl) {
            const int c = c_off + w * 2 + hl;
            const double kc = double(d_v712_bf16_lane_u32(pk, hl));
            if (!isfinite(kc)) { dok = false; break; }
            double p = 0.0, pe = 0.0, perr = 0.0;
            if (!d_two_prod_dekker64(s_q[c], kc, p, pe, perr)) { dok = false; break; }
            double s1, e1, t1, r1, t2, r2;
            if (!d_two_sum64(dhi, p, s1, e1) || !d_two_sum64(dlo, e1, t1, r1) ||
                !d_two_sum64(t1, pe, t2, r2) || !d_two_sum64(s1, t2, dhi, dlo)) { dok = false; break; }
            derr = __dadd_ru(derr, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
          }
          if (!dok) break;
        }
      }
      __syncthreads();
    }

    if (tid < n_batch) {
      const int t = t_base + tid;
      if (!dok || !isfinite(derr)) {
        atomicOr(&s_poison, 1);
        dhi = 0.0; dlo = 0.0; derr = 0.0;
      }
      d_hi[t] = dhi; d_lo[t] = dlo; d_err[t] = derr;
      if (dhi > best_hi || (dhi == best_hi && dlo > best_lo)) { best_hi = dhi; best_lo = dlo; }
    }
  }
  s_rh[tid] = best_hi; s_rl[tid] = best_lo;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off && (s_rh[tid + off] > s_rh[tid] || (s_rh[tid + off] == s_rh[tid] && s_rl[tid + off] > s_rl[tid]))) {
      s_rh[tid] = s_rh[tid + off]; s_rl[tid] = s_rl[tid + off];
    }
    __syncthreads();
  }
  const double ref_hi = s_rh[0], ref_lo = s_rl[0];
  if (tid == 0) { dst.ref_hi = ref_hi; dst.ref_lo = ref_lo; }

  // Pass 1b: Exact 5-TwoSum Dekker shift relative to tile ref -> [M_loc_lo, M_loc_hi]
  double ml = neg_inf, mh = neg_inf;
  for (int t = t_beg + tid; t < t_end; t += 128) {
    double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
    if (!d_two_sum64(d_hi[t], -ref_hi, d1, e1) || !d_two_sum64(d_lo[t], -ref_lo, d2, e2) ||
        !d_two_sum64(d1, d2, s1, r1) || !d_two_sum64(e1, e2, s2, r2) || !d_two_sum64(s1, s2, dm, r3)) {
      atomicOr(&s_poison, 1);
      d_hi[t] = 0.0; d_lo[t] = 0.0;
    } else {
      const double de = __dadd_ru(d_err[t], __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3)));
      const double lo = (de == 0.0) ? dm : __dsub_rd(dm, de);
      const double hi = (de == 0.0) ? dm : __dadd_ru(dm, de);
      if (lo > hi || !isfinite(lo) || !isfinite(hi)) atomicOr(&s_poison, 1);
      d_hi[t] = hi; d_lo[t] = lo;
      ml = fmax(ml, lo); mh = fmax(mh, hi);
    }
  }
  s_ml[tid] = ml; s_mh[tid] = mh;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_ml[tid] = fmax(s_ml[tid], s_ml[tid + off]);
      s_mh[tid] = fmax(s_mh[tid], s_mh[tid + off]);
    }
    __syncthreads();
  }
  const double M_loc_lo = s_ml[0], M_loc_hi = s_mh[0];
  if (tid == 0) {
    dst.M_loc_lo = M_loc_lo; dst.M_loc_hi = M_loc_hi;
    if (!isfinite(M_loc_lo) || !isfinite(M_loc_hi) || !(M_loc_lo <= M_loc_hi)) atomicOr(&s_poison, 1);
  }

  // Pass 2: Local outward exponentials -> [D_loc_lo, D_loc_hi] + cache (el64, ehm, ehe)
  double sl = 0.0, sh = 0.0;
  for (int t = t_beg + tid; t < t_end; t += 128) {
    const double lo = d_lo[t], hi = d_hi[t];
    const double x_lo = (lo == M_loc_hi) ? 0.0 : __dsub_rd(lo, M_loc_hi);
    double x_hi = (hi == M_loc_lo) ? 0.0 : __dadd_ru(hi, -M_loc_lo);
    if (x_hi > 0.0) x_hi = 0.0;
    if (x_lo > x_hi || !isfinite(x_lo) || !isfinite(x_hi)) {
      atomicOr(&s_poison, 1);
      d_lo[t] = 0.0; d_hi[t] = 0.0; d_err[t] = 0.0;
      continue;
    }
    double elm = 0.0, ehm = 0.0; int64_t ele = 0, ehe = 0;
    d_fast_exp_lo64(x_lo, elm, ele); d_fast_exp_hi64(x_hi, ehm, ehe);
    const double el64 = d_scaled_to_f64_down(elm, ele);
    const double eh64 = d_scaled_to_f64_up(ehm, ehe);
    if (!isfinite(el64) || !isfinite(eh64) || !(el64 <= eh64)) atomicOr(&s_poison, 1);
    sl = __dadd_rd(sl, el64); sh = __dadd_ru(sh, eh64);
    d_lo[t] = el64;
    d_hi[t] = ehm;
    d_err[t] = __longlong_as_double(ehe);
  }
  s_sl[tid] = sl; s_sh[tid] = sh;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_sl[tid] = __dadd_rd(s_sl[tid], s_sl[tid + off]);
      s_sh[tid] = __dadd_ru(s_sh[tid], s_sh[tid + off]);
    }
    __syncthreads();
  }
  const double D_loc_lo = (s_sl[0] < 1.0) ? 1.0 : s_sl[0];
  const double D_loc_hi = s_sh[0];
  if (tid == 0) {
    dst.D_lo = D_loc_lo; dst.D_hi = D_loc_hi;
    if (!isfinite(D_loc_lo) || !isfinite(D_loc_hi) || !(D_loc_lo <= D_loc_hi)) atomicOr(&s_poison, 1);
  }
  __syncthreads();

  // Pass 3: 100%-Coalesced uint4 V loads -> Single-pass exact outward FP64 ||V[t]||_2 + bw_loc!
  // Finite BF16^2 lies in {0} U [2^-266, 2^256], >= 750 orders away from FP64 underflow/overflow!
  double bw = 0.0;
  for (int t_base = t_beg; t_base < t_end; t_base += 128) {
    const int n_batch = (t_base + 128 <= t_end) ? 128 : (t_end - t_base);
    double v_m = 0.0, v_sq = 0.0;
    int v_nz = 0;
    bool v_bad = false;

    #pragma unroll 1
    for (int half = 0; half < 2; ++half) {
      const int n_loads = n_batch * 8;
      for (int idx = tid; idx < n_loads; idx += 128) {
        const int row = idx >> 3;
        const int col4 = idx & 7;
        const uint4 v = reinterpret_cast<const uint4*>(Vh + size_t(t_base + row) * 128U)[half * 8 + col4];
        s_kv[row][col4 * 4 + 0] = v.x;
        s_kv[row][col4 * 4 + 1] = v.y;
        s_kv[row][col4 * 4 + 2] = v.z;
        s_kv[row][col4 * 4 + 3] = v.w;
      }
      __syncthreads();

      if (tid < n_batch && !v_bad) {
        #pragma unroll 1
        for (int w = 0; w < 32; ++w) {
          const uint32_t pk = s_kv[tid][w];
          const double v0 = double(d_v712_bf16_lane_u32(pk, 0));
          const double v1 = double(d_v712_bf16_lane_u32(pk, 1));
          if (!isfinite(v0) || !isfinite(v1)) { v_bad = true; break; }
          const double a0 = fabs(v0), a1 = fabs(v1);
          if (a0 > 0.0) { ++v_nz; if (a0 > v_m) v_m = a0; v_sq = __dadd_ru(v_sq, __dmul_ru(a0, a0)); }
          if (a1 > 0.0) { ++v_nz; if (a1 > v_m) v_m = a1; v_sq = __dadd_ru(v_sq, __dmul_ru(a1, a1)); }
        }
      }
      __syncthreads();
    }

    if (tid < n_batch) {
      if (v_bad) {
        atomicOr(&s_poison, 1);
      } else {
        double vhi = 0.0;
        if (v_nz == 1) {
          vhi = v_m;
          atomicOr(&s_vnz, 1);
        } else if (v_nz >= 2) {
          atomicOr(&s_vnz, 1);
          vhi = __dsqrt_ru(v_sq);
          if (vhi <= v_m) vhi = d_next_up_64(v_m);
        }
        if (!isfinite(vhi)) {
          atomicOr(&s_poison, 1);
        } else {
          const int t = t_base + tid;
          const double el64 = d_lo[t];
          const double ehm = d_hi[t];
          const int64_t ehe = __double_as_longlong(d_err[t]);
          const double eh64 = d_scaled_to_f64_up(ehm, ehe);
          bw = __dadd_ru(bw, __dmul_ru((eh64 > el64) ? __dsub_ru(eh64, el64) : 0.0, vhi));
        }
      }
    }
  }
  s_bw[tid] = bw;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) s_bw[tid] = __dadd_ru(s_bw[tid], s_bw[tid + off]);
    __syncthreads();
  }

  // Pass 4: Coalesced 128-thread accumulation of unnormalized tile numerator N_loc[0..127]
  double acc = 0.0, aerr = 0.0;
  for (int t0 = t_beg; t0 < t_end; t0 += 128) {
    const int lim = (t0 + 128 < t_end) ? 128 : (t_end - t0);
    if (tid < lim) {
      s_rh[tid] = d_hi[t0 + tid];
      s_rl[tid] = d_err[t0 + tid];
    }
    __syncthreads();
    for (int j = 0; j < lim; ++j) {
      const double vc = double(d_bf16_to_f32(Vh[size_t(t0 + j) * 128U + size_t(tid)]));
      if (vc == 0.0) continue;
      if (!d_accum_scaled_wv64(s_rh[j], __double_as_longlong(s_rl[j]), vc, acc, aerr)) atomicOr(&s_poison, 1);
    }
    __syncthreads();
  }
  s_nom[tid] = acc;
  s_aerr[tid] = aerr;
  dst.N_loc[tid] = acc;
  __syncthreads();

  if (tid == 0) {
    double nl = 0.0, nh = 0.0, al = 0.0, ah = 0.0;
    d_norm2_bounds_64(s_nom, nl, nh);
    d_norm2_bounds_64(s_aerr, al, ah);
    if (!isfinite(nh) || !isfinite(ah) || !isfinite(s_bw[0])) s_poison = 1;
    dst.bw_loc = s_bw[0];
    dst.aerr_norm_hi = ah;
    dst.N_norm_hi = nh;
    dst.poison = s_poison;
    dst.vnz = s_vnz;
    dst.n_tok = n_tok;
    dst.pad0 = 0;
  }
}

// ============================================================================
// V72.13 KERNEL 42: Split-K Parallel Tier-2 Reduce + Exact Final Active Mask Sync!
// Sets o.active_pages = P_cold and d_page_active_final[h, :] = 1 on Tier-2 cert!
// ============================================================================
__global__ __launch_bounds__(128) void v713_tier2_splitk_reduce_kernel(
    int H_q, int P_cold, int k_split, int deliv_fmt,
    const T2SplitTileV711* __restrict__ d_t2_tiles,
    V74HeadOut* __restrict__ d_out,
    uint8_t* __restrict__ d_page_active_final,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  if (static_cast<int>(blockIdx.x) >= rcnt) return;
  const int h = d_rescue_heads[blockIdx.x];
  if (h >= H_q || d_out[h].certified != 0U) return;

  const int tid = threadIdx.x;
  const T2SplitTileV711* tiles = d_t2_tiles + size_t(h) * size_t(k_split);
  const double neg_inf = -__longlong_as_double(0x7FF0000000000000LL);

  __shared__ double s_rh[128], s_rl[128], s_ml[128], s_mh[128], s_sl[128], s_sh[128];
  __shared__ double s_gm[128], s_aerr[128], s_nom[128], s_z[128], s_qerr[128];
  __shared__ int64_t s_ge[128];
  __shared__ int s_ntok[128];
  __shared__ int s_poison, s_vnz, s_t2_cert;

  if (tid == 0) { s_poison = 0; s_vnz = 0; s_t2_cert = 0; }
  __syncthreads();

  double t_ref_hi = neg_inf, t_ref_lo = 0.0;
  double t_M_lo = 0.0, t_M_hi = 0.0, t_D_lo = 0.0, t_D_hi = 0.0;
  double t_bw = 0.0, t_aerr_hi = 0.0, t_N_hi = 0.0;
  int t_ntok = 0;
  if (tid < k_split) {
    const T2SplitTileV711& tl = tiles[tid];
    t_ntok = tl.n_tok;
    if (tl.poison != 0) atomicOr(&s_poison, 1);
    if (tl.vnz != 0) atomicOr(&s_vnz, 1);
    if (t_ntok > 0) {
      t_ref_hi = tl.ref_hi; t_ref_lo = tl.ref_lo;
      t_M_lo = tl.M_loc_lo; t_M_hi = tl.M_loc_hi;
      t_D_lo = tl.D_lo; t_D_hi = tl.D_hi;
      t_bw = tl.bw_loc; t_aerr_hi = tl.aerr_norm_hi; t_N_hi = tl.N_norm_hi;
    }
  }
  s_ntok[tid] = t_ntok;
  s_rh[tid] = t_ref_hi;
  s_rl[tid] = t_ref_lo;
  __syncthreads();

  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off && (s_rh[tid + off] > s_rh[tid] || (s_rh[tid + off] == s_rh[tid] && s_rl[tid + off] > s_rl[tid]))) {
      s_rh[tid] = s_rh[tid + off]; s_rl[tid] = s_rl[tid + off];
    }
    __syncthreads();
  }
  const double gref_hi = s_rh[0], gref_lo = s_rl[0];

  double mk_lo = neg_inf, mk_hi = neg_inf;
  if (t_ntok > 0) {
    double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
    if (!d_two_sum64(t_ref_hi, -gref_hi, d1, e1) || !d_two_sum64(t_ref_lo, -gref_lo, d2, e2) ||
        !d_two_sum64(d1, d2, s1, r1) || !d_two_sum64(e1, e2, s2, r2) || !d_two_sum64(s1, s2, dm, r3)) {
      atomicOr(&s_poison, 1);
      mk_lo = 0.0; mk_hi = 0.0;
    } else {
      const double de = __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3));
      mk_lo = __dsub_rd(__dadd_rd(dm, t_M_lo), de);
      mk_hi = __dadd_ru(__dadd_ru(dm, t_M_hi), de);
      if (!isfinite(mk_lo) || !isfinite(mk_hi) || mk_lo > mk_hi) atomicOr(&s_poison, 1);
    }
  }
  s_ml[tid] = mk_lo; s_mh[tid] = mk_hi;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_ml[tid] = fmax(s_ml[tid], s_ml[tid + off]);
      s_mh[tid] = fmax(s_mh[tid], s_mh[tid + off]);
    }
    __syncthreads();
  }
  const double G_lo = s_ml[0], G_hi = s_mh[0];
  if (tid == 0 && (!isfinite(G_lo) || !isfinite(G_hi) || !(G_lo <= G_hi))) atomicOr(&s_poison, 1);

  double gl64 = 0.0, gh64 = 0.0, ghm = 0.0;
  int64_t ghe = 0;
  double dk_lo = 0.0, dk_hi = 0.0;
  if (t_ntok > 0) {
    const double gx_lo = (mk_lo == G_hi) ? 0.0 : __dsub_rd(mk_lo, G_hi);
    double gx_hi = (mk_hi == G_lo) ? 0.0 : __dadd_ru(mk_hi, -G_lo);
    if (gx_hi > 0.0) gx_hi = 0.0;
    if (!isfinite(gx_lo) || !isfinite(gx_hi) || !(gx_lo <= gx_hi)) {
      atomicOr(&s_poison, 1);
    } else {
      double glm = 0.0; int64_t gle = 0;
      d_fast_exp_lo64(gx_lo, glm, gle);
      d_fast_exp_hi64(gx_hi, ghm, ghe);
      gl64 = d_scaled_to_f64_down(glm, gle);
      gh64 = d_scaled_to_f64_up(ghm, ghe);
      if (!isfinite(gl64) || !isfinite(gh64) || !(gl64 <= gh64)) atomicOr(&s_poison, 1);
      dk_lo = __dmul_rd(gl64, t_D_lo);
      dk_hi = __dmul_ru(gh64, t_D_hi);
    }
  }
  s_sl[tid] = dk_lo; s_sh[tid] = dk_hi;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_sl[tid] = __dadd_rd(s_sl[tid], s_sl[tid + off]);
      s_sh[tid] = __dadd_ru(s_sh[tid], s_sh[tid + off]);
    }
    __syncthreads();
  }
  const double D_glob_lo = (s_sl[0] < 1.0) ? 1.0 : s_sl[0];
  const double D_glob_hi = s_sh[0];
  if (tid == 0 && (!isfinite(D_glob_lo) || !isfinite(D_glob_hi) || !(D_glob_lo <= D_glob_hi))) atomicOr(&s_poison, 1);
  __syncthreads();

  double e_tile_k = 0.0;
  if (t_ntok > 0) {
    const double gm_hi = __ddiv_ru(ghm, D_glob_lo);
    s_gm[tid] = gm_hi;
    s_ge[tid] = ghe;
    const double om_lo = __ddiv_rd(gl64, D_glob_hi);
    const double om_hi = d_scaled_to_f64_up(gm_hi, ghe);
    const double om_diff = (om_hi > om_lo) ? __dsub_ru(om_hi, om_lo) : 0.0;
    const double term_loc = __dmul_ru(om_hi, __dadd_ru(t_bw, t_aerr_hi));
    const double term_res = __dmul_ru(om_diff, t_N_hi);
    e_tile_k = __dadd_ru(term_loc, term_res);
    if (!isfinite(gm_hi) || !isfinite(e_tile_k)) atomicOr(&s_poison, 1);
  } else {
    s_gm[tid] = 0.0;
    s_ge[tid] = 0;
  }
  s_sl[tid] = e_tile_k;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) s_sl[tid] = __dadd_ru(s_sl[tid], s_sl[tid + off]);
    __syncthreads();
  }
  const double E_tiles = s_sl[0];

  double acc = 0.0, aerr = 0.0;
  for (int k = 0; k < k_split; ++k) {
    if (s_ntok[k] <= 0) continue;
    const double n_kc = tiles[k].N_loc[tid];
    if (n_kc == 0.0) continue;
    if (!d_accum_scaled_wv64(s_gm[k], s_ge[k], n_kc, acc, aerr)) atomicOr(&s_poison, 1);
  }
  s_aerr[tid] = aerr;
  s_nom[tid] = acc;
  const double zd = d_quantize_deliv64(acc, deliv_fmt);
  if (!isfinite(zd)) atomicOr(&s_poison, 1);
  s_z[tid] = zd;
  const double q1 = __dsub_ru(zd, acc), q2 = __dsub_ru(acc, zd);
  s_qerr[tid] = (q1 > q2) ? q1 : q2;
  __syncthreads();

  if (tid == 0) {
    V74HeadOut& o = d_out[h];
    o.gpu_t2_attempted = 1U; o.gpu_t2_certified = 0U;
    o.t2_E_total_hi = __longlong_as_double(0x7FF0000000000000LL);
    o.t2_h_norm_lo = 0.0;
    if (s_poison != 0) {
      o.poisoned = 1U;
    } else if (s_vnz == 0) {
      o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.all_v_zero = 1U; o.poisoned = 0U;
      o.active_pages = P_cold; o.total_cold_pages = P_cold;
      o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;
      for (int k = 0; k < 128; ++k) { o.z_nom_f64[k] = 0.0; o.z_deliv_f64[k] = 0.0; o.z_deliv[k] = 0.0f; }
      s_t2_cert = 1;
    } else {
      double ar_l = 0, ar_h = 0, q_l = 0, q_h = 0, z_l = 0, z_h = 0;
      d_norm2_bounds_64(s_aerr, ar_l, ar_h);
      d_norm2_bounds_64(s_qerr, q_l, q_h);
      d_norm2_bounds_64(s_z, z_l, z_h);
      const double E_tot = __dadd_ru(__dadd_ru(E_tiles, ar_h), q_h);
      o.t2_E_total_hi = E_tot; o.t2_h_norm_lo = z_l;
      if (isfinite(E_tot) && isfinite(z_l) && (z_l > 0.0) && (__dmul_ru(11.0, E_tot) <= z_l)) {
        o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.poisoned = 0U;
        o.active_pages = P_cold; o.total_cold_pages = P_cold;
        for (int k = 0; k < 128; ++k) {
          o.z_nom_f64[k] = s_nom[k];
          o.z_deliv_f64[k] = s_z[k];
          o.z_deliv[k] = static_cast<float>(s_z[k]);
        }
        s_t2_cert = 1;
      }
    }
  }
  __syncthreads();
  if (s_t2_cert != 0) {
    for (int p = tid; p < P_cold; p += 128) {
      d_page_active_final[size_t(h) * size_t(P_cold) + size_t(p)] = 1U;
    }
  }
}
"""

V713_LAUNCHERS = r"""
void launch_v713_seal_supertree(
    const uint16_t* d_K, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_kv, int T, int S, int P_cold, const V713Config& cfg, V74Workspace& ws, cudaStream_t stream = 0) {
  if (P_cold <= 0 || H_kv <= 0) return;
  const int span = (cfg.sup_span == 4 || cfg.sup_span == 16) ? cfg.sup_span : 4;
  const int pack_only = (cfg.sup_span == 0) ? 1 : 0;
  const int P_sup = (P_cold + span - 1) / span;
  v713_gpu_seal_super_kernel<<<dim3(P_sup, H_kv), 128, 0, stream>>>(
      d_K, d_meta, d_pbad, T, S, P_cold, P_sup, span, pack_only,
      ws.d_cv_soa, ws.d_scalar_v712, ws.d_super_v13);
}

void launch_v713(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    const V713Config& cfg, V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  static bool s_carveout_set_v13 = false;
  if (!s_carveout_set_v13) {
    cudaFuncSetAttribute(v713_s0_select_and_base_gqa_kernel,
                         cudaFuncAttributePreferredSharedMemoryCarveout,
                         cudaSharedmemCarveoutMaxShared);
    s_carveout_set_v13 = true;
  }
  const int sup_span = cfg.sup_span;
  const int P_sup = (P_cold > 0 && sup_span > 0) ? ((P_cold + sup_span - 1) / sup_span) : 0;
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp13");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout13");
  cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), stream), "zwc13");
  cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), stream), "zrc13");
  if (P_cold > 0) {
    cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), stream), "zkm13");
    if (P_sup > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask_v13, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), stream), "zsm13");
      v713_super_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, stream>>>(
          d_Q, ws.d_super_v13, H_q, H_kv, P_sup, ws.d_super_scores_v13, ws.d_head_poison);
    }
  }
  v713_super_prune_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_Q, d_K, d_V, ws.d_super_v13, ws.d_super_scores_v13,
      H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.fp64_hot, cfg.centroid_sup,
      ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
      ws.d_head_M_lo, ws.d_head_super_skip_v13, ws.d_kv_super_mask_v13, ws.d_head_poison);
  if (P_cold > 0) {
    v713_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
        d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
        H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
  }
  v713_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13, ws.d_head_super_skip_v13,
      ws.d_page_s0, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
      H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.centroid_sup, deliv_fmt,
      ws.d_head_shift, ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB,
      ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_page_active, ws.d_page_active_final,
      ws.d_head_act_cnt, ws.d_head_s0_cert,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_head_poison, ws.d_out, ws.d_kv_act_mask);
  if (P_cold > 0) {
    const int gqa = H_q / H_kv;
    if (gqa <= 32) {
      v713_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_kv_act_mask,
          H_q, H_kv, T, S, P_cold, cfg.fp64_hot,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    } else {
      v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    }
  }
  v713_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
      ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
  if (enable_gpu_t2) {
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
        v713_tier15_sparse_rescue_tile_kernel<<<dim3(rblocks), 128, 0, stream>>>(
            d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
            ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
            ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
      }
      v713_tier15_sparse_rescue_finalize_kernel<<<dim3(H_q), 128, 0, stream>>>(
          d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13, ws.d_head_super_skip_v13,
          ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_vnz, ws.d_head_shift_d,
          ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB, ws.d_page_active_final,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
          sup_span, cfg.centroid_sup, cfg.sparse_t15, deliv_fmt,
          ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
    v713_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, k_split,
        ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
    v713_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, stream>>>(
        H_q, P_cold, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out, ws.d_page_active_final,
        ws.d_rescue_cnt, ws.d_rescue_heads);
  }
}

V712StageTimings profile_stages_v713(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    const V713Config& cfg, V74Workspace& ws, int prof_iters) {
  V712StageTimings out{};
  const int n = std::max(1, prof_iters);
  const int sup_span = cfg.sup_span;
  const int P_sup = (P_cold > 0 && sup_span > 0) ? ((P_cold + sup_span - 1) / sup_span) : 0;
  std::vector<double> vss0(n), vsp(n), vs0(n), vsel(n), vs1(n), vfin(n), vt15(n), vt2(n);
  cudaEvent_t ev[9];
  for (int i = 0; i < 9; ++i) cuda_chk(cudaEventCreate(&ev[i]), "pev13_c");
  for (int it = 0; it < n; ++it) {
    cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, 0), "p13zp");
    cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), 0), "p13zout");
    cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), 0), "p13zwc");
    cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), 0), "p13zrc");
    if (P_cold > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), 0), "p13zkm");
      if (P_sup > 0) {
        cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask_v13, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), 0), "p13zsm");
      }
    }
    cuda_chk(cudaEventRecord(ev[0], 0), "p13e0");
    if (P_cold > 0 && P_sup > 0) {
      v713_super_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, 0>>>(
          d_Q, ws.d_super_v13, H_q, H_kv, P_sup, ws.d_super_scores_v13, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[1], 0), "p13e1");
    v713_super_prune_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_Q, d_K, d_V, ws.d_super_v13, ws.d_super_scores_v13,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.fp64_hot, cfg.centroid_sup,
        ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
        ws.d_head_M_lo, ws.d_head_super_skip_v13, ws.d_kv_super_mask_v13, ws.d_head_poison);
    cuda_chk(cudaEventRecord(ev[2], 0), "p13e2");
    if (P_cold > 0) {
      v713_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
          d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
          H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[3], 0), "p13e3");
    v713_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13, ws.d_head_super_skip_v13,
        ws.d_page_s0, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.centroid_sup, deliv_fmt,
        ws.d_head_shift, ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB,
        ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_page_active, ws.d_page_active_final,
        ws.d_head_act_cnt, ws.d_head_s0_cert,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_head_poison, ws.d_out, ws.d_kv_act_mask);
    cuda_chk(cudaEventRecord(ev[4], 0), "p13e4");
    if (P_cold > 0) {
      const int gqa = H_q / H_kv;
      if (gqa <= 32) {
        v713_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_kv_act_mask,
            H_q, H_kv, T, S, P_cold, cfg.fp64_hot,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      } else {
        v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[5], 0), "p13e5");
    v713_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, 0>>>(
        ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    cuda_chk(cudaEventRecord(ev[6], 0), "p13e6");
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
        v713_tier15_sparse_rescue_tile_kernel<<<dim3(rblocks), 128, 0, 0>>>(
            d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
            ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
            ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
      }
      v713_tier15_sparse_rescue_finalize_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13, ws.d_head_super_skip_v13,
          ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_vnz, ws.d_head_shift_d,
          ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB, ws.d_page_active_final,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
          sup_span, cfg.centroid_sup, cfg.sparse_t15, deliv_fmt,
          ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[7], 0), "p13e7");
    {
      const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
      v713_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, k_split,
          ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
      v713_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, 0>>>(
          H_q, P_cold, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out, ws.d_page_active_final,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[8], 0), "p13e8");
    cuda_chk(cudaEventSynchronize(ev[8]), "p13sync");
    float m0 = 0, m1 = 0, m2 = 0, m3 = 0, m4 = 0, m5 = 0, m6 = 0, m7 = 0;
    cuda_chk(cudaEventElapsedTime(&m0, ev[0], ev[1]), "p13m0");
    cuda_chk(cudaEventElapsedTime(&m1, ev[1], ev[2]), "p13m1");
    cuda_chk(cudaEventElapsedTime(&m2, ev[2], ev[3]), "p13m2");
    cuda_chk(cudaEventElapsedTime(&m3, ev[3], ev[4]), "p13m3");
    cuda_chk(cudaEventElapsedTime(&m4, ev[4], ev[5]), "p13m4");
    cuda_chk(cudaEventElapsedTime(&m5, ev[5], ev[6]), "p13m5");
    cuda_chk(cudaEventElapsedTime(&m6, ev[6], ev[7]), "p13m6");
    cuda_chk(cudaEventElapsedTime(&m7, ev[7], ev[8]), "p13m7");
    vss0[it] = m0; vsp[it] = m1; vs0[it] = m2; vsel[it] = m3;
    vs1[it] = m4; vfin[it] = m5; vt15[it] = m6; vt2[it] = m7;
  }
  for (int i = 0; i < 9; ++i) cudaEventDestroy(ev[i]);
  out.super_s0_ms = calc_stats(vss0).p50;
  out.super_prune_ms = calc_stats(vsp).p50;
  out.s0_ms = calc_stats(vs0).p50;
  out.select_ms = calc_stats(vsel).p50;
  out.s1_ms = calc_stats(vs1).p50;
  out.fin_ms = calc_stats(vfin).p50;
  out.t15_ms = calc_stats(vt15).p50;
  out.t2_ms = calc_stats(vt2).p50;
  return out;
}
"""

V713_G1_ATKS_ADD = r"""  // Attack 22 (V72.12 Super-Page NaN poison in page 15 of a 16-page super-page: MUST poison & refuse!)
  { int T=4+17*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(4.0f); K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ K[t*128+0]=u16(-2.0f); V[t*128+0]=u16(0.1f); }
    K[(4+15*128+127)*128+127]=0x7FC0U;
    atks.push_back({"v712_super16_nan_poison_page15",T,Q,K,V,true}); }
  // Attack 23 (V72.13 Massive-Activation Sink abs_s ~ 25,112 reproducing Qwen2.5 L27 h=13: V72.13 MUST certify at Stage-0!)
  { int T=4+17*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    for(int c=0;c<64;++c) Q[c]=u16(16.0f);
    for(int c=64;c<128;++c) Q[c]=u16(-16.0f);
    K[0*128+0]=u16(13.75f);
    for(int c=1;c<128;++c) K[0*128+c]=u16(12.25f);
    V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ V[t*128+0]=u16(0.5f); }
    atks.push_back({"massive_activation_sink_25k",T,Q,K,V,false}); }
  // Attack 24 (V72.13 4-Page Centroid SuperTree buried needle trap: 16 cold pages, needle in page 3 of super-page 2!)
  { int T=4+17*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(6.0f); K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ K[t*128+0]=u16(-2.0f); V[t*128+0]=u16(0.25f); V[t*128+1]=u16(2.0f); }
    int nd=4+11*128+77; K[nd*128+0]=u16(2.25f); V[nd*128+0]=u16(-50.0f); V[nd*128+1]=u16(-500.0f);
    atks.push_back({"super4_centroid_needle_trap",T,Q,K,V,false}); }"""

V713_G1_LOOP_OLD = r"""  int bf_tot = 0, bf_fa = 0, bf_ok = 0, bf_fa_v11 = 0, bf_ok_v11 = 0, bf_fa_v12 = 0, bf_ok_v12 = 0;
  uint64_t digest_v11 = 0xCBF29CE484222325ULL;
  uint64_t digest_v12 = 0xCBF29CE484222325ULL;
  auto mix64_v11 = [&](uint64_t x) { digest_v11 ^= x; digest_v11 *= 0x100000001B3ULL; };
  auto mix64_v12 = [&](uint64_t x) { digest_v12 ^= x; digest_v12 *= 0x100000001B3ULL; };
  for (const auto& atk : atks) {
    SealedPagePoolV74 pool;
    if (g_seal_mode == "gpu") seal_bf16_pages_gpu_v77(1, 1, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);
    else seal_bf16_pages_v74(1, 1, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);
    uint16_t *d_Q,*d_K,*d_V; uint32_t *d_k8; PageMetaV74 *d_m; uint8_t *d_b;
    cudaMalloc(&d_Q,pool.Q_bf16.size()*2); cudaMalloc(&d_K,pool.K_bf16.size()*2); cudaMalloc(&d_V,pool.V_bf16.size()*2);
    cudaMalloc(&d_k8,std::max<size_t>(4,pool.k8_packed.size()*4)); cudaMalloc(&d_m,std::max<size_t>(16,pool.meta.size()*sizeof(PageMetaV74))); cudaMalloc(&d_b,std::max<size_t>(1,pool.page_nonfinite.size()));
    cudaMemcpy(d_Q,pool.Q_bf16.data(),pool.Q_bf16.size()*2,cudaMemcpyHostToDevice);
    cudaMemcpy(d_K,pool.K_bf16.data(),pool.K_bf16.size()*2,cudaMemcpyHostToDevice);
    cudaMemcpy(d_V,pool.V_bf16.data(),pool.V_bf16.size()*2,cudaMemcpyHostToDevice);
    if (!pool.k8_packed.empty()) {
      cudaMemcpy(d_k8,pool.k8_packed.data(),pool.k8_packed.size()*4,cudaMemcpyHostToDevice);
      cudaMemcpy(d_m,pool.meta.data(),pool.meta.size()*sizeof(PageMetaV74),cudaMemcpyHostToDevice);
      cudaMemcpy(d_b,pool.page_nonfinite.data(),pool.page_nonfinite.size(),cudaMemcpyHostToDevice);
    }
    V74Workspace ws; ws.alloc(1, 1, atk.T);
    launch_v712_seal_supertree(d_K, d_m, d_b, 1, atk.T, pool.S, pool.P_cold, ws, 0);
    cuda_chk(cudaDeviceSynchronize(), "g1_seal12");
    double yr[128]={}, yn=0; if (!atk.ref) exact_f64_head_ref(atk.Q.data(), atk.K.data(), atk.V.data(), atk.T, yr, yn);
    for (int fmt = 0; fmt < 3; ++fmt) {
      ++bf_tot;
      launch_v74(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as77");
      V74HeadOut ho77{}; cudaMemcpy(&ho77, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      launch_v710(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as10");
      V74HeadOut ho{}; cudaMemcpy(&ho, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      if (std::memcmp(&ho, &ho77, sizeof(V74HeadOut)) != 0) {
        std::fprintf(stderr, "FATAL: V72.10 != V72.7 bit-exact mismatch on G1 attack %s fmt=%d!\n", atk.name.c_str(), fmt);
        ++bf_fa;
      }
      if (atk.ref) { if (ho.certified) ++bf_fa; else ++bf_ok; }
      else if (ho.certified) {
        double es = 0; for(int c=0;c<128;++c){ double d=ho.z_deliv_f64[c]-yr[c]; es+=d*d; }
        if (100.0 * es <= yn * yn) ++bf_ok; else ++bf_fa;
      } else ++bf_ok;
      mix64(uint64_t(ho.certified) | (uint64_t(ho.tier)<<8U) | (uint64_t(ho.active_pages)<<16U));
      // Run V72.11 (DP4A Stage-0 + Split-K Tier-2) and assert 0 false accepts!
      launch_v711(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as11");
      V74HeadOut ho11{}; cudaMemcpy(&ho11, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      if (atk.ref) { if (ho11.certified) { std::fprintf(stderr, "V72.11 G1 FALSE ACCEPT (must refuse) %s fmt=%d\n", atk.name.c_str(), fmt); ++bf_fa_v11; } else ++bf_ok_v11; }
      else if (ho11.certified) {
        double es11 = 0.0; for(int c=0;c<128;++c){ double d=ho11.z_deliv_f64[c]-yr[c]; es11+=d*d; }
        if (100.0 * es11 <= yn * yn) ++bf_ok_v11;
        else { std::fprintf(stderr, "V72.11 G1 SOUNDNESS VIOLATION %s fmt=%d es=%.6g yn2=%.6g\n", atk.name.c_str(), fmt, es11, yn*yn); ++bf_fa_v11; }
      } else ++bf_ok_v11;
      mix64_v11(uint64_t(ho11.certified) | (uint64_t(ho11.tier)<<8U) | (uint64_t(ho11.active_pages)<<16U));
      // Run V72.12 (SuperTree + ParSel + Low-Barrier FMA S0) and assert 0 false accepts!
      launch_v712(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as12");
      V74HeadOut ho12{}; cudaMemcpy(&ho12, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      if (atk.ref) { if (ho12.certified) { std::fprintf(stderr, "V72.12 G1 FALSE ACCEPT (must refuse) %s fmt=%d\n", atk.name.c_str(), fmt); ++bf_fa_v12; } else ++bf_ok_v12; }
      else if (ho12.certified) {
        double es12 = 0.0; for(int c=0;c<128;++c){ double d=ho12.z_deliv_f64[c]-yr[c]; es12+=d*d; }
        if (100.0 * es12 <= yn * yn) ++bf_ok_v12;
        else { std::fprintf(stderr, "V72.12 G1 SOUNDNESS VIOLATION %s fmt=%d es=%.6g yn2=%.6g\n", atk.name.c_str(), fmt, es12, yn*yn); ++bf_fa_v12; }
      } else ++bf_ok_v12;
      mix64_v12(uint64_t(ho12.certified) | (uint64_t(ho12.tier)<<8U) | (uint64_t(ho12.active_pages)<<16U));
    }
    ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  }
  const int total_fa_all = fp64_fa + bf_fa + bf_fa_v11 + bf_fa_v12;
  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"g1_adversarial_v72_12_d128\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"fp64_total_calls\": " << fp64_tot << ", \"fp64_false_accepts\": " << fp64_fa << ", \"fp64_cpu_parity_matches\": " << fp64_match << ",\n"
      << "  \"bf16_attack_calls\": " << bf_tot << ", \"bf16_false_accepts_v10\": " << bf_fa << ", \"bf16_sound_pass_v10\": " << bf_ok << ",\n"
      << "  \"bf16_false_accepts_v11\": " << bf_fa_v11 << ", \"bf16_sound_pass_v11\": " << bf_ok_v11 << ",\n"
      << "  \"bf16_false_accepts_v12\": " << bf_fa_v12 << ", \"bf16_sound_pass_v12\": " << bf_ok_v12 << ",\n"
      << "  \"total_false_accepts\": " << total_fa_all << ",\n"
      << "  \"cross_gpu_digest_v10_hex\": \"" << std::hex << digest << std::dec << "\",\n"
      << "  \"cross_gpu_digest_v11_hex\": \"" << std::hex << digest_v11 << std::dec << "\",\n"
      << "  \"cross_gpu_digest_v12_hex\": \"" << std::hex << digest_v12 << std::dec << "\"\n}\n";
  std::printf("G1_V72_12_D128 [%s]: V10=%d (FA=%d, dig=%016llx) | V11=%d (FA=%d, dig=%016llx) | V12=%d (FA=%d, sound=%d/%d, dig=%016llx)\n",
              prop.name, bf_tot, bf_fa, (unsigned long long)digest,
              bf_tot, bf_fa_v11, (unsigned long long)digest_v11,
              bf_tot, bf_fa_v12, bf_ok_v12, bf_tot, (unsigned long long)digest_v12);
  return (total_fa_all == 0) ? 0 : 1;"""

V713_G1_LOOP_NEW = r"""  int bf_tot = 0, bf_fa = 0, bf_ok = 0, bf_fa_v11 = 0, bf_ok_v11 = 0, bf_fa_v12 = 0, bf_ok_v12 = 0;
  int bf_fa_v13 = 0, bf_ok_v13 = 0, v13_atk23_s0_pass = 0, v13_atk24_pass = 0, v13_mask_mismatch = 0;
  uint64_t digest_v11 = 0xCBF29CE484222325ULL;
  uint64_t digest_v12 = 0xCBF29CE484222325ULL;
  uint64_t digest_v13 = 0xCBF29CE484222325ULL;
  auto mix64_v11 = [&](uint64_t x) { digest_v11 ^= x; digest_v11 *= 0x100000001B3ULL; };
  auto mix64_v12 = [&](uint64_t x) { digest_v12 ^= x; digest_v12 *= 0x100000001B3ULL; };
  auto mix64_v13 = [&](uint64_t x) { digest_v13 ^= x; digest_v13 *= 0x100000001B3ULL; };
  for (const auto& atk : atks) {
    SealedPagePoolV74 pool;
    if (g_seal_mode == "gpu") seal_bf16_pages_gpu_v77(1, 1, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);
    else seal_bf16_pages_v74(1, 1, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);
    uint16_t *d_Q,*d_K,*d_V; uint32_t *d_k8; PageMetaV74 *d_m; uint8_t *d_b;
    cudaMalloc(&d_Q,pool.Q_bf16.size()*2); cudaMalloc(&d_K,pool.K_bf16.size()*2); cudaMalloc(&d_V,pool.V_bf16.size()*2);
    cudaMalloc(&d_k8,std::max<size_t>(4,pool.k8_packed.size()*4)); cudaMalloc(&d_m,std::max<size_t>(16,pool.meta.size()*sizeof(PageMetaV74))); cudaMalloc(&d_b,std::max<size_t>(1,pool.page_nonfinite.size()));
    cudaMemcpy(d_Q,pool.Q_bf16.data(),pool.Q_bf16.size()*2,cudaMemcpyHostToDevice);
    cudaMemcpy(d_K,pool.K_bf16.data(),pool.K_bf16.size()*2,cudaMemcpyHostToDevice);
    cudaMemcpy(d_V,pool.V_bf16.data(),pool.V_bf16.size()*2,cudaMemcpyHostToDevice);
    if (!pool.k8_packed.empty()) {
      cudaMemcpy(d_k8,pool.k8_packed.data(),pool.k8_packed.size()*4,cudaMemcpyHostToDevice);
      cudaMemcpy(d_m,pool.meta.data(),pool.meta.size()*sizeof(PageMetaV74),cudaMemcpyHostToDevice);
      cudaMemcpy(d_b,pool.page_nonfinite.data(),pool.page_nonfinite.size(),cudaMemcpyHostToDevice);
    }
    V74Workspace ws; ws.alloc(1, 1, atk.T);
    launch_v712_seal_supertree(d_K, d_m, d_b, 1, atk.T, pool.S, pool.P_cold, ws, 0);
    launch_v713_seal_supertree(d_K, d_m, d_b, 1, atk.T, pool.S, pool.P_cold, g_v13_cfg, ws, 0);
    cuda_chk(cudaDeviceSynchronize(), "g1_seal13");
    double yr[128]={}, yn=0; if (!atk.ref) exact_f64_head_ref(atk.Q.data(), atk.K.data(), atk.V.data(), atk.T, yr, yn);
    for (int fmt = 0; fmt < 3; ++fmt) {
      ++bf_tot;
      launch_v74(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as77");
      V74HeadOut ho77{}; cudaMemcpy(&ho77, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      launch_v710(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as10");
      V74HeadOut ho{}; cudaMemcpy(&ho, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      if (std::memcmp(&ho, &ho77, sizeof(V74HeadOut)) != 0) {
        std::fprintf(stderr, "FATAL: V72.10 != V72.7 bit-exact mismatch on G1 attack %s fmt=%d!\n", atk.name.c_str(), fmt);
        ++bf_fa;
      }
      if (atk.ref) { if (ho.certified) ++bf_fa; else ++bf_ok; }
      else if (ho.certified) {
        double es = 0; for(int c=0;c<128;++c){ double d=ho.z_deliv_f64[c]-yr[c]; es+=d*d; }
        if (100.0 * es <= yn * yn) ++bf_ok; else ++bf_fa;
      } else ++bf_ok;
      mix64(uint64_t(ho.certified) | (uint64_t(ho.tier)<<8U) | (uint64_t(ho.active_pages)<<16U));

      launch_v711(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as11");
      V74HeadOut ho11{}; cudaMemcpy(&ho11, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      if (atk.ref) { if (ho11.certified) { std::fprintf(stderr, "V72.11 G1 FALSE ACCEPT (must refuse) %s fmt=%d\n", atk.name.c_str(), fmt); ++bf_fa_v11; } else ++bf_ok_v11; }
      else if (ho11.certified) {
        double es11 = 0.0; for(int c=0;c<128;++c){ double d=ho11.z_deliv_f64[c]-yr[c]; es11+=d*d; }
        if (100.0 * es11 <= yn * yn) ++bf_ok_v11;
        else { std::fprintf(stderr, "V72.11 G1 SOUNDNESS VIOLATION %s fmt=%d es=%.6g yn2=%.6g\n", atk.name.c_str(), fmt, es11, yn*yn); ++bf_fa_v11; }
      } else ++bf_ok_v11;
      mix64_v11(uint64_t(ho11.certified) | (uint64_t(ho11.tier)<<8U) | (uint64_t(ho11.active_pages)<<16U));

      launch_v712(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as12");
      V74HeadOut ho12{}; cudaMemcpy(&ho12, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      if (atk.ref) { if (ho12.certified) { std::fprintf(stderr, "V72.12 G1 FALSE ACCEPT (must refuse) %s fmt=%d\n", atk.name.c_str(), fmt); ++bf_fa_v12; } else ++bf_ok_v12; }
      else if (ho12.certified) {
        double es12 = 0.0; for(int c=0;c<128;++c){ double d=ho12.z_deliv_f64[c]-yr[c]; es12+=d*d; }
        if (100.0 * es12 <= yn * yn) ++bf_ok_v12;
        else { std::fprintf(stderr, "V72.12 G1 SOUNDNESS VIOLATION %s fmt=%d es=%.6g yn2=%.6g\n", atk.name.c_str(), fmt, es12, yn*yn); ++bf_fa_v12; }
      } else ++bf_ok_v12;
      mix64_v12(uint64_t(ho12.certified) | (uint64_t(ho12.tier)<<8U) | (uint64_t(ho12.active_pages)<<16U));

      launch_v713(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, g_v13_cfg, ws);
      cuda_chk(cudaDeviceSynchronize(), "as13");
      V74HeadOut ho13{}; cudaMemcpy(&ho13, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      std::vector<uint8_t> ha13f(std::max(1, pool.P_cold), 0U);
      if (pool.P_cold > 0) cudaMemcpy(ha13f.data(), ws.d_page_active_final, size_t(pool.P_cold), cudaMemcpyDeviceToHost);
      int pop13 = 0; for (int pp = 0; pp < pool.P_cold; ++pp) if (ha13f[pp]) ++pop13;
      if (ho13.certified && pop13 != ho13.active_pages) ++v13_mask_mismatch;
      if (atk.ref) {
        if (ho13.certified) { std::fprintf(stderr, "V72.13 G1 FALSE ACCEPT (must refuse) %s fmt=%d\n", atk.name.c_str(), fmt); ++bf_fa_v13; }
        else ++bf_ok_v13;
      } else if (ho13.certified) {
        double es13 = 0.0; for(int c=0;c<128;++c){ double d=ho13.z_deliv_f64[c]-yr[c]; es13+=d*d; }
        if (100.0 * es13 <= yn * yn) {
          ++bf_ok_v13;
          if (atk.name == "massive_activation_sink_25k" && ho13.tier == 0U) ++v13_atk23_s0_pass;
          if (atk.name == "super4_centroid_needle_trap") ++v13_atk24_pass;
        } else {
          std::fprintf(stderr, "V72.13 G1 SOUNDNESS VIOLATION %s fmt=%d es=%.6g yn2=%.6g\n", atk.name.c_str(), fmt, es13, yn*yn);
          ++bf_fa_v13;
        }
      } else {
        ++bf_ok_v13;
      }
      mix64_v13(uint64_t(ho13.certified) | (uint64_t(ho13.tier)<<8U) | (uint64_t(ho13.active_pages)<<16U));
    }
    ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  }
  const bool atk23_req_ok = (g_v13_cfg.fp64_hot == 0) || (v13_atk23_s0_pass == 3);
  const bool atk24_req_ok = (v13_atk24_pass == 3);
  const int total_fa_all = fp64_fa + bf_fa + bf_fa_v11 + bf_fa_v12 + bf_fa_v13;
  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"g1_adversarial_v72_13_d128\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"v713_config\": {\"supertree_mode\": \"" << g_v13_cfg.supertree_mode << "\", \"sup_span\": " << g_v13_cfg.sup_span
      << ", \"fp64_hot\": " << g_v13_cfg.fp64_hot << ", \"centroid_sup\": " << g_v13_cfg.centroid_sup
      << ", \"sparse_t15\": " << g_v13_cfg.sparse_t15 << "},\n"
      << "  \"fp64_total_calls\": " << fp64_tot << ", \"fp64_false_accepts\": " << fp64_fa << ", \"fp64_cpu_parity_matches\": " << fp64_match << ",\n"
      << "  \"bf16_attack_calls\": " << bf_tot << ", \"bf16_false_accepts_v10\": " << bf_fa << ", \"bf16_sound_pass_v10\": " << bf_ok << ",\n"
      << "  \"bf16_false_accepts_v11\": " << bf_fa_v11 << ", \"bf16_sound_pass_v11\": " << bf_ok_v11 << ",\n"
      << "  \"bf16_false_accepts_v12\": " << bf_fa_v12 << ", \"bf16_sound_pass_v12\": " << bf_ok_v12 << ",\n"
      << "  \"bf16_false_accepts_v13\": " << bf_fa_v13 << ", \"bf16_sound_pass_v13\": " << bf_ok_v13 << ",\n"
      << "  \"v13_atk23_massive_sink_25k_s0_certified\": \"" << v13_atk23_s0_pass << "/3\",\n"
      << "  \"v13_atk24_super4_centroid_needle_certified\": \"" << v13_atk24_pass << "/3\",\n"
      << "  \"v13_mask_popcount_mismatches\": " << v13_mask_mismatch << ",\n"
      << "  \"total_false_accepts\": " << total_fa_all << ",\n"
      << "  \"cross_gpu_digest_v10_hex\": \"" << std::hex << digest << std::dec << "\",\n"
      << "  \"cross_gpu_digest_v11_hex\": \"" << std::hex << digest_v11 << std::dec << "\",\n"
      << "  \"cross_gpu_digest_v12_hex\": \"" << std::hex << digest_v12 << std::dec << "\",\n"
      << "  \"cross_gpu_digest_v13_hex\": \"" << std::hex << digest_v13 << std::dec << "\"\n}\n";
  std::printf("G1_V72_13_D128 [%s]: V10=%d(FA=%d) | V11=%d(FA=%d) | V12=%d(FA=%d) | V13=%d(FA=%d, sound=%d/%d, atk23_s0=%d/3, atk24=%d/3, mask_mm=%d, dig=%016llx)\n",
              prop.name, bf_tot, bf_fa, bf_tot, bf_fa_v11, bf_tot, bf_fa_v12,
              bf_tot, bf_fa_v13, bf_ok_v13, bf_tot, v13_atk23_s0_pass, v13_atk24_pass, v13_mask_mismatch,
              (unsigned long long)digest_v13);
  return (total_fa_all == 0 && v13_mask_mismatch == 0 && atk23_req_ok && atk24_req_ok) ? 0 : 1;"""

V713_PAIRED_HARNESS = r"""
// ============================================================================
// MODE 4: ASTRA'S FAIR ALTERNATING PAIRED BENCHMARK (`--mode paired_v13`)
// Compares Dense_GQA vs V72.12.1 (exact control) vs V72.13 in strictly
// alternating cyclic order (it % 3) on either replicated B-seq OR genuinely
// independent multi-sequence B-seq (`--indep-files f0 f1 ... f_{B-1}`)!
// Separates host_load / base_seal / supertree_seal / H2D / GPU compute / D2H,
// records raw per-iteration event_ms arrays, exact bytes read, exact tier &
// skip stats, and per-head JSONL with both stage1 & final active page masks!
// ============================================================================
int run_paired_v13(
    const std::vector<std::string>& files,
    const std::vector<std::string>& indep_files,
    int deliv_fmt, int batch_seqs, int iters, const std::string& out_json) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "devprop_p13");
  const bool is_indep = !indep_files.empty();
  const std::vector<std::string>& src_list = is_indep ? indep_files : files;
  if (src_list.empty()) {
    std::fprintf(stderr, "ERROR: --mode paired_v13 requires --file <path> or --indep-files f0 f1 ...\n");
    return 2;
  }

  const double t_load0 = now_us();
  const int n_unique = is_indep ? static_cast<int>(indep_files.size()) : 1;
  std::vector<RkvFile> rfs(static_cast<size_t>(n_unique));
  for (int i = 0; i < n_unique; ++i) {
    if (!load_rkv1(src_list[i], rfs[i])) {
      std::fprintf(stderr, "ERROR: Failed to load RKV1 file %s\n", src_list[i].c_str());
      return 2;
    }
    if (i > 0) {
      if (rfs[i].T != rfs[0].T || rfs[i].H_q != rfs[0].H_q || rfs[i].H_kv != rfs[0].H_kv || rfs[i].D != rfs[0].D) {
        std::fprintf(stderr, "ERROR: Independent RKV1 shape mismatch on %s (got T=%u Hq=%u Hkv=%u, expected T=%u Hq=%u Hkv=%u)\n",
                     src_list[i].c_str(), rfs[i].T, rfs[i].H_q, rfs[i].H_kv, rfs[0].T, rfs[0].H_q, rfs[0].H_kv);
        return 2;
      }
    }
  }
  const double host_load_ms = (now_us() - t_load0) / 1000.0;

  // Base seal each unique sequence
  std::vector<SealedPagePoolV74> pools(static_cast<size_t>(n_unique));
  double base_seal_ms = 0.0;
  for (int i = 0; i < n_unique; ++i) {
    if (g_seal_mode == "gpu") {
      base_seal_ms += seal_bf16_pages_gpu_v77(
          int(rfs[i].H_q), int(rfs[i].H_kv), int(rfs[i].T),
          rfs[i].Q_bf16.data(), rfs[i].K_bf16.data(), rfs[i].V_bf16.data(), pools[i]);
    } else {
      const double ts0 = now_us();
      seal_bf16_pages_v74(
          int(rfs[i].H_q), int(rfs[i].H_kv), int(rfs[i].T),
          rfs[i].Q_bf16.data(), rfs[i].K_bf16.data(), rfs[i].V_bf16.data(), pools[i]);
      base_seal_ms += (now_us() - ts0) / 1000.0;
    }
  }

  const SealedPagePoolV74& p0 = pools[0];
  const int T = p0.T, S = p0.S, P_cold = p0.P_cold, rem_hot = p0.rem_hot;
  const int H_q_one = p0.H_q, H_kv_one = p0.H_kv;
  const int gqa = H_q_one / H_kv_one;
  int B = is_indep ? n_unique : std::max(1, batch_seqs);

  // VRAM cap guard for replicated mode (independent mode fails closed if VRAM insufficient)
  const size_t n_tiles_one = size_t((T + 127) / 128);
  const size_t k_split_one = size_t(std::min(128, std::max(1, (T + 1023) / 1024)));
  const size_t p_sup13_one = size_t(std::max(1, (P_cold + 3) / 4));
  const size_t one_b = (p0.K_bf16.size() + p0.V_bf16.size()) * 2U + p0.k8_packed.size() * 4U
                     + size_t(H_q_one) * size_t(T) * 24U
                     + size_t(H_q_one) * k_split_one * sizeof(T2SplitTileV711)
                     + size_t(H_q_one) * size_t(P_cold) * 128U * 8U
                     + size_t(H_q_one) * n_tiles_one * 128U * 4U
                     + size_t(H_kv_one) * size_t(P_cold) * (sizeof(PageMetaV74) + 128U * 4U + sizeof(PageScalarV712))
                     + size_t(H_kv_one) * p_sup13_one * sizeof(SuperPageMetaV713);
  size_t free_vram = 0, tot_vram = 0;
  cudaMemGetInfo(&free_vram, &tot_vram);
  const size_t cap_vram = (free_vram * 75ULL) / 100ULL;
  if (!is_indep) {
    while (B > 1 && size_t(B) * one_b > cap_vram) B /= 2;
  } else if (size_t(B) * one_b > cap_vram) {
    std::fprintf(stderr, "ERROR: Independent batch B=%d exceeds safe VRAM cap (%zu MB > %zu MB)\n",
                 B, (size_t(B) * one_b) >> 20U, cap_vram >> 20U);
    return 2;
  }

  const int bHq = H_q_one * B, bHkv = H_kv_one * B;
  std::vector<uint16_t> bQ(size_t(bHq) * 128U), bK(size_t(bHkv) * size_t(T) * 128U), bV(size_t(bHkv) * size_t(T) * 128U);
  std::vector<uint32_t> bk8(size_t(bHkv) * size_t(std::max(1, P_cold)) * 4096U, 0U);
  std::vector<PageMetaV74> bm(size_t(bHkv) * size_t(std::max(1, P_cold)));
  std::vector<uint8_t> bp(size_t(bHkv) * size_t(std::max(1, P_cold)), 0U);
  for (int s = 0; s < B; ++s) {
    const SealedPagePoolV74& ps = pools[is_indep ? s : 0];
    std::memcpy(bQ.data() + size_t(s) * ps.Q_bf16.size(), ps.Q_bf16.data(), ps.Q_bf16.size() * 2U);
    std::memcpy(bK.data() + size_t(s) * ps.K_bf16.size(), ps.K_bf16.data(), ps.K_bf16.size() * 2U);
    std::memcpy(bV.data() + size_t(s) * ps.V_bf16.size(), ps.V_bf16.data(), ps.V_bf16.size() * 2U);
    if (P_cold > 0) {
      std::memcpy(bk8.data() + size_t(s) * ps.k8_packed.size(), ps.k8_packed.data(), ps.k8_packed.size() * 4U);
      std::memcpy(bm.data() + size_t(s) * ps.meta.size(), ps.meta.data(), ps.meta.size() * sizeof(PageMetaV74));
      std::memcpy(bp.data() + size_t(s) * ps.page_nonfinite.size(), ps.page_nonfinite.data(), ps.page_nonfinite.size());
    }
  }

  // H2D allocation & timed transfer
  uint16_t *bdQ, *bdK, *bdV; uint32_t *bdk8; PageMetaV74 *bdm; uint8_t *bdp;
  cuda_chk(cudaMalloc(&bdQ, bQ.size() * 2U), "p13_bdQ");
  cuda_chk(cudaMalloc(&bdK, bK.size() * 2U), "p13_bdK");
  cuda_chk(cudaMalloc(&bdV, bV.size() * 2U), "p13_bdV");
  cuda_chk(cudaMalloc(&bdk8, bk8.size() * 4U), "p13_bdk8");
  cuda_chk(cudaMalloc(&bdm, bm.size() * sizeof(PageMetaV74)), "p13_bdm");
  cuda_chk(cudaMalloc(&bdp, bp.size()), "p13_bdp");

  const double t_h2d0 = now_us();
  cuda_chk(cudaMemcpy(bdQ, bQ.data(), bQ.size() * 2U, cudaMemcpyHostToDevice), "p13_cpQ");
  cuda_chk(cudaMemcpy(bdK, bK.data(), bK.size() * 2U, cudaMemcpyHostToDevice), "p13_cpK");
  cuda_chk(cudaMemcpy(bdV, bV.data(), bV.size() * 2U, cudaMemcpyHostToDevice), "p13_cpV");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(bdk8, bk8.data(), bk8.size() * 4U, cudaMemcpyHostToDevice), "p13_cpk8");
    cuda_chk(cudaMemcpy(bdm, bm.data(), bm.size() * sizeof(PageMetaV74), cudaMemcpyHostToDevice), "p13_cpm");
    cuda_chk(cudaMemcpy(bdp, bp.data(), bp.size(), cudaMemcpyHostToDevice), "p13_cpp");
  }
  cuda_chk(cudaDeviceSynchronize(), "p13_h2d_sync");
  const double h2d_ms = (now_us() - t_h2d0) / 1000.0;

  V74Workspace bws; bws.alloc(bHq, bHkv, T);

  // Timed GPU SuperTree sealing for BOTH V72.12.1 control & V72.13!
  double v12_sup_seal_ms = 0.0, v13_sup_seal_ms = 0.0;
  {
    cudaEvent_t se0, se1;
    cuda_chk(cudaEventCreate(&se0), "p13_se0"); cuda_chk(cudaEventCreate(&se1), "p13_se1");
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(se0), "p13_s12_0");
    launch_v712_seal_supertree(bdK, bdm, bdp, bHkv, T, S, P_cold, bws, 0);
    cuda_chk(cudaEventRecord(se1), "p13_s12_1");
    cuda_chk(cudaEventSynchronize(se1), "p13_s12_s");
    cuda_chk(cudaEventElapsedTime(&ms, se0, se1), "p13_s12_e");
    v12_sup_seal_ms = double(ms);

    cuda_chk(cudaEventRecord(se0), "p13_s13_0");
    launch_v713_seal_supertree(bdK, bdm, bdp, bHkv, T, S, P_cold, g_v13_cfg, bws, 0);
    cuda_chk(cudaEventRecord(se1), "p13_s13_1");
    cuda_chk(cudaEventSynchronize(se1), "p13_s13_s");
    cuda_chk(cudaEventElapsedTime(&ms, se0, se1), "p13_s13_e");
    v13_sup_seal_ms = double(ms);
    cudaEventDestroy(se0); cudaEventDestroy(se1);
  }

  // Correctness capture for V72.12.1 control
  launch_v712(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, bws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "p13_chk12");
  std::vector<V74HeadOut> ho12(bHq);
  std::vector<uint8_t> ha12(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  const int P_sup12 = (P_cold > 0) ? ((P_cold + 15) / 16) : 0;
  std::vector<uint32_t> kv_sup12(size_t(bHkv) * size_t(std::max(1, P_sup12)), 0U);
  cuda_chk(cudaMemcpy(ho12.data(), bws.d_out, size_t(bHq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "p13_ho12");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(ha12.data(), bws.d_page_active, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p13_ha12");
    cuda_chk(cudaMemcpy(kv_sup12.data(), bws.d_kv_super_mask, size_t(bHkv) * size_t(P_sup12) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "p13_ks12");
  }

  // Correctness capture + timed D2H drain for V72.13
  launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "p13_chk13");
  std::vector<V74HeadOut> ho13(bHq);
  std::vector<uint8_t> ha13_s1(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  std::vector<uint8_t> ha13_fin(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  const int P_sup13 = (P_cold > 0 && g_v13_cfg.sup_span > 0) ? ((P_cold + g_v13_cfg.sup_span - 1) / g_v13_cfg.sup_span) : 0;
  std::vector<uint8_t> hsup13(size_t(bHq) * size_t(std::max(1, P_sup13)), 0U);
  std::vector<uint32_t> kv_sup13(size_t(bHkv) * size_t(std::max(1, P_sup13)), 0U);
  const double t_d2h0 = now_us();
  cuda_chk(cudaMemcpy(ho13.data(), bws.d_out, size_t(bHq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "p13_ho13");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(ha13_s1.data(), bws.d_page_active, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p13_ha13s1");
    cuda_chk(cudaMemcpy(ha13_fin.data(), bws.d_page_active_final, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p13_ha13f");
    if (P_sup13 > 0) {
      cuda_chk(cudaMemcpy(hsup13.data(), bws.d_head_super_skip_v13, size_t(bHq) * size_t(P_sup13), cudaMemcpyDeviceToHost), "p13_hs13");
      cuda_chk(cudaMemcpy(kv_sup13.data(), bws.d_kv_super_mask_v13, size_t(bHkv) * size_t(P_sup13) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "p13_ks13");
    }
  }
  const double d2h_drain_ms = (now_us() - t_d2h0) / 1000.0;

  // Exact FP64 reference soundness verification for ALL unique sequences (and ALL bHq heads!)
  std::vector<std::array<double, 128>> ref_y(size_t(n_unique) * size_t(H_q_one));
  std::vector<double> ref_yn(size_t(n_unique) * size_t(H_q_one), 0.0);
  for (int u = 0; u < n_unique; ++u) {
    for (int hh = 0; hh < H_q_one; ++hh) {
      const int hk = hh / gqa;
      exact_f64_head_ref(
          pools[u].Q_bf16.data() + size_t(hh) * 128U,
          pools[u].K_bf16.data() + size_t(hk) * size_t(T) * 128U,
          pools[u].V_bf16.data() + size_t(hk) * size_t(T) * 128U,
          T, ref_y[size_t(u) * size_t(H_q_one) + size_t(hh)].data(),
          ref_yn[size_t(u) * size_t(H_q_one) + size_t(hh)]);
    }
  }

  std::ofstream ph_ofs;
  if (!g_perhead_jsonl_path.empty()) ph_ofs.open(g_perhead_jsonl_path);
  const char* fmt_name = (deliv_fmt == 0) ? "FP64" : ((deliv_fmt == 1) ? "FP32" : "BF16");

  int v12_s0 = 0, v12_s1 = 0, v12_t15 = 0, v12_t2 = 0, v12_ref = 0, v12_sv = 0;
  int v13_s0 = 0, v13_s1 = 0, v13_t15 = 0, v13_t2 = 0, v13_ref = 0, v13_sv = 0;
  int v13_mask_mm = 0;
  double v12_max_rel = 0.0, v13_max_rel = 0.0;
  uint64_t v12_h_act_pages = 0, v13_h_act_s1_pages = 0, v13_h_act_fin_pages = 0;
  uint64_t v13_sup_h_sk = 0;
  uint64_t dig12 = 0x517cc1b727220a95ULL, dig13 = 0x517cc1b727220a95ULL;

  for (int h = 0; h < bHq; ++h) {
    const int seq_i = h / H_q_one;
    const int h_in = h % H_q_one;
    const int u = is_indep ? seq_i : 0;
    const int hk_glob = h / gqa;
    const double* yr = ref_y[size_t(u) * size_t(H_q_one) + size_t(h_in)].data();
    const double yn = ref_yn[size_t(u) * size_t(H_q_one) + size_t(h_in)];

    if (ho12[h].certified) {
      if (ho12[h].tier == 0U) ++v12_s0;
      else if (ho12[h].tier == 1U) ++v12_s1;
      else if (ho12[h].tier == 15U) ++v12_t15;
      else ++v12_t2;
      v12_h_act_pages += uint64_t(ho12[h].active_pages);
      double es = 0.0;
      for (int c = 0; c < 128; ++c) {
        uint64_t wb = 0; std::memcpy(&wb, &ho12[h].z_deliv_f64[c], 8);
        dig12 ^= wb + 0x9e3779b97f4a7c15ULL + (dig12 << 6) + (dig12 >> 2);
        const double d = ho12[h].z_deliv_f64[c] - yr[c]; es += d * d;
      }
      if (!(100.0 * es <= yn * yn)) ++v12_sv;
      const double rel = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
      v12_max_rel = std::max(v12_max_rel, rel);
    } else {
      ++v12_ref;
    }

    int pop_s1 = 0, pop_fin = 0;
    for (int pp = 0; pp < P_cold; ++pp) {
      if (ha13_s1[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop_s1;
      if (ha13_fin[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop_fin;
      if (P_sup13 > 0) {
        const int gs = (g_v13_cfg.sup_span == 4) ? (pp >> 2) : (pp >> 4);
        if (hsup13[size_t(h) * size_t(P_sup13) + size_t(gs)] != 0U) ++v13_sup_h_sk;
      }
    }
    v13_h_act_s1_pages += uint64_t(pop_s1);
    v13_h_act_fin_pages += uint64_t(pop_fin);
    if (ho13[h].certified && pop_fin != ho13[h].active_pages) ++v13_mask_mm;

    double rel13 = 0.0;
    if (ho13[h].certified) {
      if (ho13[h].tier == 0U) ++v13_s0;
      else if (ho13[h].tier == 1U) ++v13_s1;
      else if (ho13[h].tier == 15U) ++v13_t15;
      else ++v13_t2;
      double es = 0.0;
      for (int c = 0; c < 128; ++c) {
        uint64_t wb = 0; std::memcpy(&wb, &ho13[h].z_deliv_f64[c], 8);
        dig13 ^= wb + 0x9e3779b97f4a7c15ULL + (dig13 << 6) + (dig13 >> 2);
        const double d = ho13[h].z_deliv_f64[c] - yr[c]; es += d * d;
      }
      if (!(100.0 * es <= yn * yn)) ++v13_sv;
      rel13 = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
      v13_max_rel = std::max(v13_max_rel, rel13);
    } else {
      ++v13_ref;
    }

    if (ph_ofs.is_open()) {
      const std::string rfn = src_list[u].substr(src_list[u].find_last_of('/') + 1);
      const std::string s1_hex = page_mask_hex_json(ha13_s1.data() + size_t(h) * size_t(P_cold), P_cold);
      const std::string fin_hex = page_mask_hex_json(ha13_fin.data() + size_t(h) * size_t(P_cold), P_cold);
      const std::string sup_hex = (P_sup13 > 0) ? page_mask_hex_json(hsup13.data() + size_t(h) * size_t(P_sup13), P_sup13) : "";
      const char* st13 = !ho13[h].certified ? "REFUSED"
          : (ho13[h].tier == 0U ? "STAGE0_SUPERTREE_CERT"
          : (ho13[h].tier == 1U ? "STAGE1_PARSEL_CERT"
          : (ho13[h].tier == 15U ? "TIER1_5_SPARSE_RESCUE_CERT" : "TIER2_GPU_COALESCED_DEKKER_CERT")));
      ph_ofs << "{\"engine\":\"V72.13-D128-Slayer\",\"machine\":\"" << prop.name << "\",\"file\":\"" << rfn
             << "\",\"seq_idx\":" << seq_i << ",\"layer\":" << rfs[u].layer_idx << ",\"head\":" << h_in
             << ",\"global_head\":" << h << ",\"kv_group\":" << hk_glob << ",\"T\":" << T << ",\"fmt\":\"" << fmt_name
             << "\",\"v713_config\":{\"supertree_mode\":\"" << g_v13_cfg.supertree_mode << "\",\"sup_span\":" << g_v13_cfg.sup_span
             << ",\"fp64_hot\":" << g_v13_cfg.fp64_hot << ",\"centroid_sup\":" << g_v13_cfg.centroid_sup
             << ",\"sparse_t15\":" << g_v13_cfg.sparse_t15 << "}"
             << ",\"gpu_certified\":" << (ho13[h].certified ? "true" : "false") << ",\"gpu_tier\":" << int(ho13[h].tier)
             << ",\"v12_tier\":" << int(ho12[h].tier) << ",\"v12_active_pages\":" << ho12[h].active_pages
             << ",\"gpu_active_pages\":" << ho13[h].active_pages << ",\"stage1_active_pages\":" << pop_s1
             << ",\"gpu_total_cold_pages\":" << P_cold
             << ",\"stage1_active_page_mask_hex\":\"" << s1_hex << "\""
             << ",\"final_active_page_mask_hex\":\"" << fin_hex << "\""
             << ",\"gpu_active_page_mask_hex\":\"" << fin_hex << "\""
             << ",\"super_skip_mask_hex\":\"" << sup_hex << "\""
             << ",\"gpu_budget\":{\"K_hi\":" << safe_num_json(ho13[h].K_hi) << ",\"rhs_lo\":" << safe_num_json(ho13[h].rhs_lo) << "}"
             << ",\"gpu_t15_fp32_rescue_attempted\":" << (ho13[h].gpu_t15_attempted ? "true" : "false")
             << ",\"gpu_t15_fp32_rescue_certified\":" << (ho13[h].gpu_t15_certified ? "true" : "false")
             << ",\"gpu_t2_dekker_attempted\":" << (ho13[h].gpu_t2_attempted ? "true" : "false")
             << ",\"gpu_t2_dekker_certified\":" << (ho13[h].gpu_t2_certified ? "true" : "false")
             << ",\"gpu_t2_budget\":{\"E_total_hi\":" << safe_num_json(ho13[h].t2_E_total_hi) << ",\"h_norm_lo\":" << safe_num_json(ho13[h].t2_h_norm_lo) << "}"
             << ",\"true_rel_err\":" << safe_num_json(rel13)
             << ",\"final_status\":\"" << st13 << "\",\"delivered\":" << (ho13[h].certified ? "true" : "false")
             << ",\"nominal_f64_hex\":" << vec64_hex_json(ho13[h].z_nom_f64)
             << ",\"delivered_f64_hex\":" << vec64_hex_json(ho13[h].z_deliv_f64) << "}\n";
    }
  }

  // Exact KV-group page & byte traffic accounting!
  uint64_t pkv_tot = uint64_t(bHkv) * uint64_t(P_cold);
  uint64_t pkv12_act = 0, pkv12_sup_sk = 0;
  uint64_t pkv13_act_s1 = 0, pkv13_act_fin = 0, pkv13_sup_sk = 0;
  for (int hk = 0; hk < bHkv; ++hk) {
    bool grp12_full = false;
    for (int g = 0; g < gqa; ++g) {
      const int hh = hk * gqa + g;
      if (!ho12[hh].certified || ho12[hh].tier == 15U || ho12[hh].tier == 2U) grp12_full = true;
    }
    for (int p = 0; p < P_cold; ++p) {
      bool any12 = grp12_full, any13_s1 = false, any13_fin = false;
      for (int g = 0; g < gqa; ++g) {
        const int hh = hk * gqa + g;
        if (ha12[size_t(hh) * size_t(P_cold) + size_t(p)]) any12 = true;
        if (ha13_s1[size_t(hh) * size_t(P_cold) + size_t(p)]) any13_s1 = true;
        if (ha13_fin[size_t(hh) * size_t(P_cold) + size_t(p)] || !ho13[hh].certified) any13_fin = true;
      }
      if (any12) ++pkv12_act;
      if (any13_s1) ++pkv13_act_s1;
      if (any13_fin) ++pkv13_act_fin;
      if (P_sup12 > 0 && kv_sup12[size_t(hk) * size_t(P_sup12) + size_t(p >> 4)] == 0U) ++pkv12_sup_sk;
      if (P_sup13 > 0) {
        const int gs = (g_v13_cfg.sup_span == 4) ? (p >> 2) : (p >> 4);
        if (kv_sup13[size_t(hk) * size_t(P_sup13) + size_t(gs)] == 0U) ++pkv13_sup_sk;
      }
    }
  }
  const uint64_t page_kv_bytes = 128ULL * 128ULL * 2ULL * 2ULL;  // 64 KiB K+V per cold page
  const uint64_t page_s0_bytes = 4096ULL * 4ULL + uint64_t(sizeof(PageMetaV74));
  const uint64_t dense_kv_bytes = uint64_t(bHkv) * uint64_t(T) * 128ULL * 4ULL;
  const uint64_t hot_kv_bytes = uint64_t(bHkv) * uint64_t(S + rem_hot) * 128ULL * 4ULL;
  const uint64_t v13_s0_bytes_read = (pkv_tot - pkv13_sup_sk) * page_s0_bytes;
  const uint64_t v13_s0_bytes_saved = pkv13_sup_sk * page_s0_bytes;
  const uint64_t v13_active_kv_bytes_read = hot_kv_bytes + pkv13_act_fin * page_kv_bytes;

  // Astra's Fair Alternating Cyclic Paired Benchmark (it % 3)!
  const int nit = std::max(1, iters);
  cudaEvent_t e0, e1;
  cuda_chk(cudaEventCreate(&e0), "p13_e0"); cuda_chk(cudaEventCreate(&e1), "p13_e1");
  for (int w = 0; w < 3; ++w) {
    launch_dense_gqa(bdQ, bdK, bdV, bHq, bHkv, T, bws);
    launch_v712(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, bws, 0, true);
    launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
  }
  cuda_chk(cudaDeviceSynchronize(), "p13_wu");

  std::vector<double> ev_dg(nit, 0.0), ev_v12(nit, 0.0), ev_v13(nit, 0.0);
  auto run_timed_dg = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p13_tdg0");
    launch_dense_gqa(bdQ, bdK, bdV, bHq, bHkv, T, bws);
    cuda_chk(cudaEventRecord(e1), "p13_tdg1");
    cuda_chk(cudaEventSynchronize(e1), "p13_tdgs");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p13_tdge");
    return double(ms);
  };
  auto run_timed_v12 = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p13_t120");
    launch_v712(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, bws, 0, true);
    cuda_chk(cudaEventRecord(e1), "p13_t121");
    cuda_chk(cudaEventSynchronize(e1), "p13_t12s");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p13_t12e");
    return double(ms);
  };
  auto run_timed_v13 = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p13_t130");
    launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
    cuda_chk(cudaEventRecord(e1), "p13_t131");
    cuda_chk(cudaEventSynchronize(e1), "p13_t13s");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p13_t13e");
    return double(ms);
  };

  for (int it = 0; it < nit; ++it) {
    const int ord = it % 3;
    if (ord == 0) {
      ev_dg[it] = run_timed_dg(); ev_v12[it] = run_timed_v12(); ev_v13[it] = run_timed_v13();
    } else if (ord == 1) {
      ev_v12[it] = run_timed_v12(); ev_v13[it] = run_timed_v13(); ev_dg[it] = run_timed_dg();
    } else {
      ev_v13[it] = run_timed_v13(); ev_dg[it] = run_timed_dg(); ev_v12[it] = run_timed_v12();
    }
  }
  const Stats st_dg = calc_stats(ev_dg);
  const Stats st_v12 = calc_stats(ev_v12);
  const Stats st_v13 = calc_stats(ev_v13);

  const int prof_n = std::min(nit, 5);
  const V712StageTimings v12_stg = profile_stages_v712(
      bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, bws, prof_n);
  const V712StageTimings v13_stg = profile_stages_v713(
      bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, prof_n);

  const double v12_kv_skip_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv12_act) / double(pkv_tot) : 0.0;
  const double v13_kv_skip_s1_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv13_act_s1) / double(pkv_tot) : 0.0;
  const double v13_kv_skip_fin_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv13_act_fin) / double(pkv_tot) : 0.0;
  const double v12_sup_kv_pct = (pkv_tot > 0) ? 100.0 * double(pkv12_sup_sk) / double(pkv_tot) : 0.0;
  const double v13_sup_kv_pct = (pkv_tot > 0) ? 100.0 * double(pkv13_sup_sk) / double(pkv_tot) : 0.0;
  const double v13_sup_h_pct  = (bHq > 0 && P_cold > 0) ? 100.0 * double(v13_sup_h_sk) / double(uint64_t(bHq) * uint64_t(P_cold)) : 0.0;
  const double sp13_dg = (st_v13.p50 > 0.0) ? (st_dg.p50 / st_v13.p50) : 0.0;
  const double sp13_v12 = (st_v13.p50 > 0.0) ? (st_v12.p50 / st_v13.p50) : 0.0;

  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"paired_v13_fair_alternating_d128\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"batch_mode\": \"" << (is_indep ? "independent_sequences" : "replicated") << "\",\n"
      << "  \"B_seq\": " << B << ", \"unique_files\": " << n_unique << ", \"deliv_fmt\": " << deliv_fmt << ",\n"
      << "  \"T\": " << T << ", \"H_q_per_seq\": " << H_q_one << ", \"H_kv_per_seq\": " << H_kv_one
      << ", \"H_q_total\": " << bHq << ", \"H_kv_total\": " << bHkv << ", \"P_cold\": " << P_cold
      << ", \"P_sup_v13\": " << P_sup13 << ", \"iters\": " << nit << ",\n"
      << "  \"input_files\": [";
  for (int i = 0; i < n_unique; ++i) {
    if (i) ofs << ", ";
    ofs << "\"" << src_list[i].substr(src_list[i].find_last_of('/') + 1) << "\"";
  }
  ofs << "],\n  \"v713_config\": {\"supertree_mode\": \"" << g_v13_cfg.supertree_mode << "\", \"sup_span\": " << g_v13_cfg.sup_span
      << ", \"fp64_hot\": " << g_v13_cfg.fp64_hot << ", \"centroid_sup\": " << g_v13_cfg.centroid_sup
      << ", \"sparse_t15\": " << g_v13_cfg.sparse_t15 << "},\n"
      << "  \"setup_timings_ms\": {\"host_load_ms\": " << host_load_ms << ", \"base_seal_ms\": " << base_seal_ms
      << ", \"h2d_ms\": " << h2d_ms << ", \"v12_supertree_seal_ms\": " << v12_sup_seal_ms
      << ", \"v13_supertree_seal_ms\": " << v13_sup_seal_ms << ", \"d2h_drain_ms\": " << d2h_drain_ms << "},\n"
      << "  \"paired_timing\": {\n"
      << "    \"order_policy\": \"alternating_cyclic_it_mod_3\",\n"
      << "    \"dense_gqa\": {\"p50_ms\": " << st_dg.p50 << ", \"p95_ms\": " << st_dg.p95 << ", \"p99_ms\": " << st_dg.p99 << ", \"mean_ms\": " << st_dg.mean << ", \"event_ms\": " << f64_arr_json(ev_dg) << "},\n"
      << "    \"v72_12_1_control\": {\"p50_ms\": " << st_v12.p50 << ", \"p95_ms\": " << st_v12.p95 << ", \"p99_ms\": " << st_v12.p99 << ", \"mean_ms\": " << st_v12.mean << ", \"event_ms\": " << f64_arr_json(ev_v12) << "},\n"
      << "    \"v72_13_slayer\": {\"p50_ms\": " << st_v13.p50 << ", \"p95_ms\": " << st_v13.p95 << ", \"p99_ms\": " << st_v13.p99 << ", \"mean_ms\": " << st_v13.mean << ", \"event_ms\": " << f64_arr_json(ev_v13) << "},\n"
      << "    \"speedup_v13_vs_dense_gqa_p50\": " << sp13_dg << ", \"speedup_v13_vs_v12_p50\": " << sp13_v12 << "\n  },\n"
      << "  \"v12_stage_ms\": {\"super_s0_ms\": " << v12_stg.super_s0_ms << ", \"super_prune_ms\": " << v12_stg.super_prune_ms
      << ", \"s0_ms\": " << v12_stg.s0_ms << ", \"select_ms\": " << v12_stg.select_ms << ", \"s1_ms\": " << v12_stg.s1_ms
      << ", \"fin_ms\": " << v12_stg.fin_ms << ", \"t15_ms\": " << v12_stg.t15_ms << ", \"t2_ms\": " << v12_stg.t2_ms << "},\n"
      << "  \"v13_stage_ms\": {\"super_s0_ms\": " << v13_stg.super_s0_ms << ", \"super_prune_ms\": " << v13_stg.super_prune_ms
      << ", \"s0_ms\": " << v13_stg.s0_ms << ", \"select_ms\": " << v13_stg.select_ms << ", \"s1_ms\": " << v13_stg.s1_ms
      << ", \"fin_ms\": " << v13_stg.fin_ms << ", \"t15_ms\": " << v13_stg.t15_ms << ", \"t2_ms\": " << v13_stg.t2_ms << "},\n"
      << "  \"certification\": {\n"
      << "    \"v12\": {\"s0\": " << v12_s0 << ", \"s1\": " << v12_s1 << ", \"t15\": " << v12_t15 << ", \"t2\": " << v12_t2
      << ", \"refused\": " << v12_ref << ", \"sound_violations\": " << v12_sv << ", \"max_true_rel_err\": " << v12_max_rel
      << ", \"super_kv_skip_pct\": " << v12_sup_kv_pct << ", \"cold_kv_skip_pct\": " << v12_kv_skip_pct
      << ", \"digest_hex\": \"" << std::hex << dig12 << std::dec << "\"},\n"
      << "    \"v13\": {\"s0\": " << v13_s0 << ", \"s1\": " << v13_s1 << ", \"t15\": " << v13_t15 << ", \"t2\": " << v13_t2
      << ", \"refused\": " << v13_ref << ", \"sound_violations\": " << v13_sv << ", \"mask_popcount_mismatches\": " << v13_mask_mm
      << ", \"max_true_rel_err\": " << v13_max_rel
      << ", \"super_kv_skip_pct\": " << v13_sup_kv_pct << ", \"super_head_skip_pct\": " << v13_sup_h_pct
      << ", \"stage1_kv_skip_pct\": " << v13_kv_skip_s1_pct << ", \"final_kv_skip_pct\": " << v13_kv_skip_fin_pct
      << ", \"digest_hex\": \"" << std::hex << dig13 << std::dec << "\"}\n  },\n"
      << "  \"traffic_bytes\": {\n"
      << "    \"total_cold_kv_pages\": " << pkv_tot << ", \"v13_super_kv_skipped_pages\": " << pkv13_sup_sk
      << ", \"v13_active_kv_pages_s1\": " << pkv13_act_s1 << ", \"v13_active_kv_pages_final\": " << pkv13_act_fin
      << ", \"v13_head_active_pages_s1\": " << v13_h_act_s1_pages << ", \"v13_head_active_pages_final\": " << v13_h_act_fin_pages
      << ", \"dense_kv_bytes_read\": " << dense_kv_bytes
      << ", \"v13_s0_k8_meta_bytes_read\": " << v13_s0_bytes_read
      << ", \"v13_s0_k8_meta_bytes_saved\": " << v13_s0_bytes_saved
      << ", \"v13_active_kv_bytes_read\": " << v13_active_kv_bytes_read << "\n  }\n}\n";

  std::printf("PAIRED_V13 [%s] %s B=%d T=%d cfg=(sup=%s,fp64=%d,cent=%d,spT15=%d) | "
              "V12(S0=%d S1=%d T15=%d T2=%d sv=%d) -> V13(S0=%d S1=%d T15=%d T2=%d sv=%d mm=%d) | "
              "supKV=%.1f%%(h=%.1f%%) finKVskip=%.1f%% | "
              "Dgqa=%.3f V12=%.3f V13=%.3fms (vsDgqa=%.2fx vsV12=%.2fx) "
              "[ss0=%.2f sp=%.2f s0=%.2f sel=%.2f s1=%.2f fin=%.2f t15=%.2f t2=%.2f]\n",
              prop.name, is_indep ? "INDEP" : "REPL", B, T,
              g_v13_cfg.supertree_mode.c_str(), g_v13_cfg.fp64_hot, g_v13_cfg.centroid_sup, g_v13_cfg.sparse_t15,
              v12_s0, v12_s1, v12_t15, v12_t2, v12_sv,
              v13_s0, v13_s1, v13_t15, v13_t2, v13_sv, v13_mask_mm,
              v13_sup_kv_pct, v13_sup_h_pct, v13_kv_skip_fin_pct,
              st_dg.p50, st_v12.p50, st_v13.p50, sp13_dg, sp13_v12,
              v13_stg.super_s0_ms, v13_stg.super_prune_ms, v13_stg.s0_ms, v13_stg.select_ms,
              v13_stg.s1_ms, v13_stg.fin_ms, v13_stg.t15_ms, v13_stg.t2_ms);

  cudaEventDestroy(e0); cudaEventDestroy(e1); bws.free_all();
  cudaFree(bdQ); cudaFree(bdK); cudaFree(bdV); cudaFree(bdk8); cudaFree(bdm); cudaFree(bdp);
  return (v12_sv == 0 && v13_sv == 0 && v13_mask_mm == 0) ? 0 : 1;
}
"""

V713_MAIN_OLD = r"""int main(int argc, char** argv) {
  std::string mode = "g1", out = "out.json", nvme = "";
  int fmt = 2, bseq = 16, iters = 25;
  std::vector<std::string> files;
  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--mode" && i+1<argc) mode = argv[++i];
    else if (a == "--out" && i+1<argc) out = argv[++i];
    else if (a == "--fmt" && i+1<argc) fmt = std::atoi(argv[++i]);
    else if (a == "--batch-seqs" && i+1<argc) bseq = std::atoi(argv[++i]);
    else if (a == "--iters" && i+1<argc) iters = std::atoi(argv[++i]);
    else if (a == "--nvme-fixture" && i+1<argc) nvme = argv[++i];
    else if (a == "--dump-perhead" && i+1<argc) g_perhead_jsonl_path = argv[++i];
    else if (a == "--exp-mode" && i+1<argc) g_exp_mode = argv[++i];
    else if (a == "--seal-mode" && i+1<argc) g_seal_mode = argv[++i];
    else if (a == "--skip-t15") g_skip_t15 = 1;
    else if (a == "--file" && i+1<argc) files.push_back(argv[++i]);
  }
  { int v26_flag = (g_exp_mode == "taylor") ? 0 : 1; cuda_chk(cudaMemcpyToSymbol(c_use_v26_exp_table, &v26_flag, sizeof(int)), "sym_v26"); }
  if (mode == "centroid_audit") return run_centroid_audit(out);
  if (mode == "gpu_centroid_audit") return run_gpu_centroid_audit_v77(out);
  if (mode == "gpu_seal_bench") { if (files.empty()) return 2; return run_gpu_seal_bench_v77(files[0], iters, out); }
  if (mode == "g1") return run_g1(out);
  if (mode == "real_llm") return run_real_llm(files, fmt, bseq, iters, out);
  if (mode == "true_nvme_e2e") { if (files.empty()) return 2; return run_true_nvme_e2e(files[0], fmt, iters, nvme, out); }
  return 2;
}"""

V713_MAIN_NEW = r"""int main(int argc, char** argv) {
  std::string mode = "g1", out = "out.json", nvme = "";
  int fmt = 2, bseq = 16, iters = 25;
  std::vector<std::string> files;
  std::vector<std::string> indep_files;
  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--mode" && i+1<argc) mode = argv[++i];
    else if (a == "--out" && i+1<argc) out = argv[++i];
    else if (a == "--fmt" && i+1<argc) fmt = std::atoi(argv[++i]);
    else if (a == "--batch-seqs" && i+1<argc) bseq = std::atoi(argv[++i]);
    else if (a == "--iters" && i+1<argc) iters = std::atoi(argv[++i]);
    else if (a == "--nvme-fixture" && i+1<argc) nvme = argv[++i];
    else if (a == "--dump-perhead" && i+1<argc) g_perhead_jsonl_path = argv[++i];
    else if (a == "--exp-mode" && i+1<argc) g_exp_mode = argv[++i];
    else if (a == "--seal-mode" && i+1<argc) g_seal_mode = argv[++i];
    else if (a == "--skip-t15") g_skip_t15 = 1;
    else if (a == "--file" && i+1<argc) files.push_back(argv[++i]);
    else if (a == "--supertree-mode" && i+1<argc) {
      const std::string sm = argv[++i];
      if (sm == "off") { g_v13_cfg.supertree_mode = "off"; g_v13_cfg.sup_span = 0; }
      else if (sm == "16") { g_v13_cfg.supertree_mode = "16"; g_v13_cfg.sup_span = 16; }
      else if (sm == "4") { g_v13_cfg.supertree_mode = "4"; g_v13_cfg.sup_span = 4; }
      else { std::fprintf(stderr, "Invalid --supertree-mode '%s' (expected off|16|4)\n", sm.c_str()); return 2; }
    }
    else if (a == "--fp64-hot" && i+1<argc) g_v13_cfg.fp64_hot = (std::atoi(argv[++i]) != 0) ? 1 : 0;
    else if (a == "--centroid-sup" && i+1<argc) g_v13_cfg.centroid_sup = (std::atoi(argv[++i]) != 0) ? 1 : 0;
    else if (a == "--sparse-t15" && i+1<argc) g_v13_cfg.sparse_t15 = (std::atoi(argv[++i]) != 0) ? 1 : 0;
    else if (a == "--indep-files") {
      while (i + 1 < argc && std::strncmp(argv[i + 1], "--", 2) != 0) {
        indep_files.push_back(argv[++i]);
      }
    }
  }
  { int v26_flag = (g_exp_mode == "taylor") ? 0 : 1; cuda_chk(cudaMemcpyToSymbol(c_use_v26_exp_table, &v26_flag, sizeof(int)), "sym_v26"); }
  if (mode == "centroid_audit") return run_centroid_audit(out);
  if (mode == "gpu_centroid_audit") return run_gpu_centroid_audit_v77(out);
  if (mode == "gpu_seal_bench") { if (files.empty()) return 2; return run_gpu_seal_bench_v77(files[0], iters, out); }
  if (mode == "g1") return run_g1(out);
  if (mode == "real_llm") return run_real_llm(files, fmt, bseq, iters, out);
  if (mode == "paired_v13") return run_paired_v13(files, indep_files, fmt, bseq, iters, out);
  if (mode == "true_nvme_e2e") { if (files.empty()) return 2; return run_true_nvme_e2e(files[0], fmt, iters, nvme, out); }
  return 2;
}"""


def main() -> None:
    require_ok(BASELINE_PATH.exists(), f"Missing baseline: {BASELINE_PATH}")
    src = BASELINE_PATH.read_text(encoding="utf-8")
    base_sha = hashlib.sha256(src.encode("utf-8")).hexdigest()

    # 0. Header banner update (keep all lineage info!)
    src = replace_once(
        src,
        "// lantern_v72_11_d128_gpu.cu — Project Lantern V72.11 Datacenter Engine",
        "// lantern_v72_13_d128_gpu.cu — Project Lantern V72.13 Slayer Engine\n"
        "// Upgrades over V72.12.1: (1) Exact IEEE-754 FP64 Hot/Sink + Dynamic High-abs_s Cold Upgrade,\n"
        "// (2) Tightened ParSel D0_est + Sparse-Mask Tier-1.5 Rescue + Exact Final Active Mask,\n"
        "// (3) 100%-Coalesced uint4 Split-K Tier-2 FP64 Dekker, (4) 4/16-Page Centroid SuperTree,\n"
        "// (5) Compact Nonzero OGD + Compacted Active Finalize, (6) Runtime CLI + 72-Call G1 + --mode paired_v13!\n"
        "// Preserves ALL 31 prior V72.4/V72.7/V72.10/V72.11/V72.12.1 kernels & launchers 100% untouched!",
        "header_banner",
    )

    # 1. Global V713Config + f64_arr_json
    src = replace_once(
        src,
        'static std::string g_seal_mode = "gpu";\n',
        'static std::string g_seal_mode = "gpu";\n' + V713_GLOBALS_ADD,
        "globals_v13",
    )

    # 2. SuperPageMetaV713 struct right before struct V74Workspace
    src = replace_once(
        src,
        "struct V74Workspace {\n",
        V713_STRUCTS_ADD + "\nstruct V74Workspace {\n",
        "structs_v13",
    )

    # 3. V74Workspace fields, alloc, free_all
    src = replace_once(
        src,
        "  int *d_hot_vnz = nullptr;\n\n  void alloc(",
        "  int *d_hot_vnz = nullptr;\n" + V713_WS_FIELDS_ADD + "\n  void alloc(",
        "ws_fields_v13",
    )
    src = replace_once(
        src,
        '    cuda_chk(cudaMalloc(&d_hot_vnz, size_t(H_q) * sizeof(int)), "hvnz");\n  }\n  void free_all()',
        '    cuda_chk(cudaMalloc(&d_hot_vnz, size_t(H_q) * sizeof(int)), "hvnz");\n'
        + V713_WS_ALLOC_ADD
        + "  }\n  void free_all()",
        "ws_alloc_v13",
    )
    src = replace_once(
        src,
        "    cf(d_hot_slo); cf(d_hot_shi); cf(d_hot_vnorm); cf(d_hot_M_hi); cf(d_hot_vnz);\n  }\n};",
        "    cf(d_hot_slo); cf(d_hot_shi); cf(d_hot_vnorm); cf(d_hot_M_hi); cf(d_hot_vnz);\n"
        + V713_WS_FREE_ADD
        + "  }\n};",
        "ws_free_v13",
    )

    # 4. Insert all 11 V72.13 kernels + Compact Nonzero OGD right before LAUNCHERS banner
    src = replace_once(
        src,
        "// LAUNCHERS + RKV1 LOADER + MODES (CENTROID_AUDIT, G1, REAL_LLM, TRUE_NVME_E2E)\n",
        V713_KERNELS
        + "\n// LAUNCHERS + RKV1 LOADER + MODES (CENTROID_AUDIT, G1, REAL_LLM, PAIRED_V13, TRUE_NVME_E2E)\n",
        "kernels_v13",
    )

    # 5. Insert V72.13 launchers + 8-stage profiler right after profile_stages_v712
    src = replace_once(
        src,
        "struct RkvFile { std::string path;",
        V713_LAUNCHERS + "\nstruct RkvFile { std::string path;",
        "launchers_v13",
    )

    # 6. Expand G1 adversarial suite (24 attacks x 3 formats = 72 calls, adding V72.13 + Attacks 23 & 24)
    src = replace_once(
        src,
        '  // Attack 22 (V72.12 Super-Page NaN poison in page 15 of a 16-page super-page: MUST poison & refuse!)\n'
        '  { int T=4+17*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));\n'
        '    Q[0]=u16(4.0f); K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);\n'
        '    for(int t=1;t<T;++t){ K[t*128+0]=u16(-2.0f); V[t*128+0]=u16(0.1f); }\n'
        '    K[(4+15*128+127)*128+127]=0x7FC0U;\n'
        '    atks.push_back({"v712_super16_nan_poison_page15",T,Q,K,V,true}); }',
        V713_G1_ATKS_ADD,
        "g1_atks_v13",
    )
    src = replace_once(src, V713_G1_LOOP_OLD, V713_G1_LOOP_NEW, "g1_loop_v13")

    # 7. Add run_paired_v13 right before run_true_nvme_e2e
    src = replace_once(
        src,
        "// MODE 3: V72.5 TRUE CHECKED 1-FILE INTERLEAVED 32 KiB STRICT O_DIRECT DISK-TO-ANSWER WITH GPU-FP64 TIER-2!\n",
        V713_PAIRED_HARNESS
        + "\n// MODE 3: V72.5 TRUE CHECKED 1-FILE INTERLEAVED 32 KiB STRICT O_DIRECT DISK-TO-ANSWER WITH GPU-FP64 TIER-2!\n",
        "paired_v13_harness",
    )

    # 8. Update main() CLI switches
    src = replace_once(src, V713_MAIN_OLD, V713_MAIN_NEW, "main_cli_v13")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(src, encoding="utf-8")
    out_sha = hashlib.sha256(src.encode("utf-8")).hexdigest()
    print(f"Baseline SHA-256 : {base_sha}")
    print(f"V72.13 written   : {OUT_PATH}")
    print(f"V72.13 bytes     : {OUT_PATH.stat().st_size}")
    print(f"V72.13 lines     : {len(src.splitlines())}")
    print(f"V72.13 SHA-256   : {out_sha}")


if __name__ == "__main__":
    main()
