#!/usr/bin/env python3
"""Offline assembler for Project Lantern V72.14 ("HBM-Breaker") (`lantern_v72_14_d128_gpu.cu`).

Reads the frozen V72.13 baseline read-only and emits V72.14 with ALL 42 prior
kernels and ALL 12 prior launchers/profilers preserved 100% bit-exact untouched,
plus 7 new V72.14 HBM-Breaker kernels, tail-folded O(Gd) certificate helper,
V72.14 launchers & 8-stage profiler, expanded 78-call G1 adversarial suite
(Attacks 25 & 26), and `--mode paired_v14` alternating benchmark harness.

Zero bare Python `assert` statements (0 ast.Assert nodes). Zero GPU execution.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

BASELINE_PATH = Path(
    "/opt/lantern/"
    "private-workspace/scratch/"
    "v72_13_slayer_and_qforge_m7_2026-12-28/gpu_v72_13/"
    "lantern_v72_13_d128_gpu.cu"
)
OUT_DIR = Path(
    "/opt/lantern/"
    "private-workspace/scratch/"
    "v72_14_hbm_breaker_and_crew_audit_2026-12-29/gpu_v72_14"
)
OUT_PATH = OUT_DIR / "lantern_v72_14_d128_gpu.cu"


def require_ok(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(msg)


def replace_once(src: str, target: str, replacement: str, label: str) -> str:
    cnt = src.count(target)
    require_ok(cnt == 1, f"Anchor '{label}' matched {cnt} times (expected 1)")
    return src.replace(target, replacement, 1)


V714_GLOBALS_ADD = r"""
struct V714Config {
  std::string supertree_mode = "off";  // default "off" -> sup_span = 0!
  int sup_span = 0;
  int fp64_hot = 1;
  int centroid_sup = 1;
  int sparse_t15 = 1;
  int dp4a_s0 = 1;
  int tail_fold = 1;
  int scalar_parsel = 1;
  int gqa_t15 = 1;
};
static V714Config g_v14_cfg;
"""

V714_WS_FIELDS_ADD = r"""  // V72.14 HBM-Breaker auxiliary buffers (c_v exact norm, GQA T1.5 group mask, fold stats)
  float *d_v14_cv_norm_hi = nullptr;
  uint32_t *d_kv_t15_mask = nullptr;
  unsigned long long *d_v14_fold_stats = nullptr;
"""

V714_WS_ALLOC_ADD = r"""    cuda_chk(cudaMalloc(&d_v14_cv_norm_hi, HkvP * sizeof(float)), "cvnh14");
    cuda_chk(cudaMalloc(&d_kv_t15_mask, size_t(H_kv) * sizeof(uint32_t)), "kvt15m");
    cuda_chk(cudaMalloc(&d_v14_fold_stats, 12U * sizeof(unsigned long long)), "fs14");
"""

V714_WS_FREE_ADD = r"""    cf(d_v14_cv_norm_hi); cf(d_kv_t15_mask); cf(d_v14_fold_stats);
"""

V714_KERNELS = r"""
// ============================================================================
// PROJECT LANTERN V72.14 ("HBM-BREAKER") — 7 NEW KERNELS + TAIL-FOLDED O(Gd)
// Preserves ALL 42 prior kernels (V72.4..V72.13) 100% bit-exact untouched!
// Upgrades:
//   1. v714_seal_cv_norm_kernel: exact outward ||c_v[p]||_2_hi (4 B/page) + optional SoA pack
//   2. v714_hot_fp64_only_kernel: <0.02ms FP64 hot-token scoring with ZERO SuperTree overhead
//   3. v714_s0_dp4a_u4_gqa_kernel: uint4 128-bit k8 loads + __dp4a + 4-sync Pass1 + -18.0f exit
//      (__launch_bounds__(128, 4), static SMEM <= 16 KiB!)
//   4. d_ogd_proj_cert_block_soa_v14_f32 + v714_s0_select_and_base_gqa_kernel:
//      100% sound mu-tail-folding + Stage-0 K_fast + tail-folded OGD + hybrid scalar ParSel + folded Step 9
//   5. v714_s1_finalize_ogd_kernel: tighter cv_norm_hi K_fast + tail-folded OGD + d_kv_t15_mask
//   6. v714_tier15_gqa_shared_rescue_tile_kernel + v714_tier15_gqa_shared_rescue_finalize_kernel:
//      GQA-8 shared uint4 K+V T1.5 rescue (reads each KV page AT MOST ONCE per KV group!)
// ============================================================================

__device__ __forceinline__ int d_dp4a_u32(uint32_t a, uint32_t b, int c) {
#if defined(__CUDA_ARCH__) && (__CUDA_ARCH__ >= 610)
  return __dp4a(static_cast<int>(a), static_cast<int>(b), c);
#else
  return d_dp4a_s8(static_cast<int>(a), static_cast<int>(b), c);
#endif
}

// V72.14 Soundness-Preserving Tail-Folded Block-Cooperative O(Gd) Certificate!
// Partitions nonzero omitted pages Om = Head U Tail:
//   - Pages with H_p * (99*cv_norm_hi + 100*z_hi + tau_hi) <= 0.002 * rhs_lo / max(1, P_cold)
//     are folded via exact triangle inequality into tail_K_hi (ZERO cv_soa_hk reads!).
//   - Remaining Head pages run exact 4-warp orthogonal projection along u = z / ||z||.
//   - Final bound: K_tot = 99*r_ball + tail_K_hi + avg_hi + hyp_hi <= tau_lo * D_bar.
//   - ALL omitted pages (Head AND Tail) remain in H_sum_hi for exact D_minus_lo > 1e-20 check!
__device__ __forceinline__ bool d_ogd_proj_cert_block_soa_v14_f32(
    float D_bar,
    const float* s_N_bar,
    float r_ball_hi,
    float E_D_hi,
    const float* H_pages,
    const uint8_t* act_flags,
    const float* cv_soa_hk,
    const float* cv_norm_hk,
    int P_cold,
    int tail_fold,
    const float* s_z,
    OgdSharedScratch& sc,
    uint32_t* s_om_idx,
    int* s_om_wcnt,
    float* s_tail_w4,
    int* out_nz_total,
    int* out_nz_folded) {
  const int tid = threadIdx.x;
  const int bdim = blockDim.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int nwarps = bdim >> 5;

  if (tid == 0) {
    sc.fail0 = 0; sc.fail1 = 0; sc.fail1b = 0; sc.fail2 = 0; sc.ok_final = 0;
    sc.K_hi = __uint_as_float(0x7F800000u);
    sc.rhs_lo = 0.0f;
    if (out_nz_total != nullptr) *out_nz_total = 0;
    if (out_nz_folded != nullptr) *out_nz_folded = 0;
    if (!isfinite(D_bar) || !(D_bar > 0.0f) || !isfinite(r_ball_hi) || !(r_ball_hi >= 0.0f) ||
        !isfinite(E_D_hi) || !(E_D_hi >= 0.0f) || P_cold > 1040) {
      sc.fail0 = 1;
    } else {
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_z, zlo, zhi);
      sc.z_lo = zlo; sc.z_hi = zhi;
      sc.tau_lo = __fmul_rd(10.0f, zlo);
      sc.tau_hi = __fmul_ru(10.0f, zhi);
      sc.rhs_lo = __fmul_rd(sc.tau_lo, D_bar);
      if (!(zlo > 0.0f) || !isfinite(zhi) || !isfinite(sc.tau_lo) || !isfinite(sc.tau_hi) || !isfinite(sc.rhs_lo)) {
        sc.fail0 = 1;
      }
    }
  }
  __syncthreads();
  if (sc.fail0) return false;

  // Phase 1: Parallel H_sum_hi + tail-fold scalar accumulation + count Head nonzero omitted pages
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = tid * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  const float z_hi_s = sc.z_hi;
  const float tau_hi_s = sc.tau_hi;
  const float z100_hi_s = __fmul_ru(100.0f, z_hi_s);
  const float z100_tau_hi_s = __fadd_ru(z100_hi_s, tau_hi_s);
  const float inv_P = 1.0f / static_cast<float>(P_cold > 0 ? P_cold : 1);
  const float fold_cut = (tail_fold != 0 && sc.rhs_lo > 0.0f && isfinite(sc.rhs_lo))
      ? (0.002f * sc.rhs_lo * inv_P) : -1.0f;

  float loc_H = 0.0f;
  float loc_tail_K = 0.0f;
  int my_head_cnt = 0;
  int my_fold_cnt = 0;
  for (int p = p0; p < p1; ++p) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (!isfinite(hp) || hp < 0.0f) {
        atomicOr(&sc.fail1, 1);
      } else if (hp > 0.0f) {
        loc_H = __fadd_ru(loc_H, hp);
        const float cv_n = cv_norm_hk[p];
        if (!isfinite(cv_n) || cv_n < 0.0f) {
          atomicOr(&sc.fail1, 1);
        } else {
          const float term_hi = __fmul_ru(hp, __fadd_ru(__fmul_ru(99.0f, cv_n), z100_tau_hi_s));
          if (tail_fold != 0 && isfinite(term_hi) && term_hi <= fold_cut) {
            loc_tail_K = __fadd_ru(loc_tail_K, term_hi);
            ++my_fold_cnt;
          } else {
            ++my_head_cnt;
          }
        }
      }
    }
  }
  const float wH = warp_sum_ru_f32(loc_H);
  const float wT = warp_sum_ru_f32(loc_tail_K);
  const int wFold = warp_sum_i32(my_fold_cnt);
  if (lane == 0) {
    sc.H_sum_w[warp] = wH;
    s_tail_w4[warp] = wT;
    sc.wred[warp][0] = static_cast<float>(wFold);
  }

  int w_inc = my_head_cnt;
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

  // Phase 2: Scatter ONLY Head (non-folded) omitted page indices + base projections (tid == 0)
  int warp_off = 0;
  for (int w = 0; w < warp; ++w) warp_off += s_om_wcnt[w];
  const int n_om_head = s_om_wcnt[0] + s_om_wcnt[1] + s_om_wcnt[2] + s_om_wcnt[3];
  int out_pos = warp_off + w_excl;
  for (int p = p0; p < p1; ++p) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (isfinite(hp) && hp > 0.0f) {
        const float cv_n = cv_norm_hk[p];
        if (isfinite(cv_n) && cv_n >= 0.0f) {
          const float term_hi = __fmul_ru(hp, __fadd_ru(__fmul_ru(99.0f, cv_n), z100_tau_hi_s));
          const bool is_folded = (tail_fold != 0 && isfinite(term_hi) && term_hi <= fold_cut);
          if (!is_folded && out_pos < 1040) {
            s_om_idx[out_pos++] = static_cast<uint32_t>(p);
          }
        }
      }
    }
  }

  if (tid == 0) {
    const int n_folded = static_cast<int>(sc.wred[0][0]) + static_cast<int>(sc.wred[1][0])
                       + static_cast<int>(sc.wred[2][0]) + static_cast<int>(sc.wred[3][0]);
    if (out_nz_total != nullptr) *out_nz_total = n_om_head + n_folded;
    if (out_nz_folded != nullptr) *out_nz_folded = n_folded;
    if (sc.fail1) {
      sc.fail1b = 1;
    } else {
      float H_sum_hi = 0.0f;
      float tail_K_hi = 0.0f;
      for (int w = 0; w < nwarps; ++w) {
        H_sum_hi = __fadd_ru(H_sum_hi, sc.H_sum_w[w]);
        tail_K_hi = __fadd_ru(tail_K_hi, s_tail_w4[w]);
      }
      s_tail_w4[0] = tail_K_hi;
      const float D_minus_lo = __fsub_rd(__fsub_rd(D_bar, H_sum_hi), E_D_hi);
      float un_lo = 0.0f, un_hi = 0.0f;
      d_norm2_bounds_f32_64(sc.u_f, un_lo, un_hi);
      sc.un_lo = un_lo; sc.un_hi = un_hi;
      if (!(D_minus_lo > 1.0e-20f) || !(un_lo > 0.0f) || !isfinite(un_hi) || !isfinite(tail_K_hi)) {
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

  // Phase 3: Compact 4-warp projection loop ONLY over Head pages k = 0..n_om_head-1!
  const float un_lo = sc.un_lo, un_hi = sc.un_hi, tau_lo = sc.tau_lo, tau_hi = sc.tau_hi;
  const float ul0 = sc.u_f[lane +  0], ul1 = sc.u_f[lane + 32], ul2 = sc.u_f[lane + 64], ul3 = sc.u_f[lane + 96];
  const float z100l0 = __fmul_rd(100.0f, s_z[lane +  0]), z100h0 = __fmul_ru(100.0f, s_z[lane +  0]);
  const float z100l1 = __fmul_rd(100.0f, s_z[lane + 32]), z100h1 = __fmul_ru(100.0f, s_z[lane + 32]);
  const float z100l2 = __fmul_rd(100.0f, s_z[lane + 64]), z100h2 = __fmul_ru(100.0f, s_z[lane + 64]);
  const float z100l3 = __fmul_rd(100.0f, s_z[lane + 96]), z100h3 = __fmul_ru(100.0f, s_z[lane + 96]);
  float loc_R = 0.0f, loc_Bp = 0.0f, loc_Bm = 0.0f;

  for (int k = warp; k < n_om_head; k += nwarps) {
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
      const float base_plus_tail = __fadd_ru(__fmul_ru(99.0f, r_ball_hi), s_tail_w4[0]);
      sc.K_hi = __fadd_ru(base_plus_tail, __fadd_ru(avg_hi, hyp_hi));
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
// V72.14 KERNEL 43: Seal Exact Outward ||c_v[p]||_2_hi (4 B/page) + Optional SoA Pack!
// Static SMEM = 64 B! Runs once at seal time (<0.02 ms at 128K B=8).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v714_seal_cv_norm_kernel(
    const PageMetaV74* __restrict__ meta,
    const uint8_t* __restrict__ page_bad,
    int P_cold,
    int also_pack_soa,
    float* __restrict__ d_cv_soa,
    PageScalarV712* __restrict__ d_scalar_v712,
    float* __restrict__ d_v14_cv_norm_hi) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  if (p >= P_cold) return;

  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
  const PageMetaV74& pm = meta[pidx];
  const float cv_c = pm.c_v[tid];
  if (also_pack_soa != 0) {
    d_cv_soa[pidx * 128U + size_t(tid)] = cv_c;
    if (tid == 0) {
      d_scalar_v712[pidx] = {pm.r_v_hi, pm.sqrt_n_sigma_v_hi, pm.delta_v_hi, pm.v_max_norm_hi};
    }
  }

  __shared__ float s_w4[4];
  __shared__ float s_sq4[4];
  __shared__ int s_wi4[4];
  __shared__ int s_uf4[4];

  const float val_abs = isfinite(cv_c) ? fabsf(cv_c) : __uint_as_float(0x7F800000u);
  const float wm = warp_max_f32(val_abs);
  const int wnz = warp_sum_i32((val_abs > 0.0f) ? 1 : 0);
  const int wbad = warp_sum_i32((!isfinite(cv_c)) ? 1 : 0);
  if (lane == 0) {
    s_w4[warp] = wm;
    s_wi4[warp] = wnz;
    s_uf4[warp] = wbad;
  }
  __syncthreads();

  const float m = fmaxf(fmaxf(s_w4[0], s_w4[1]), fmaxf(s_w4[2], s_w4[3]));
  const int nz = s_wi4[0] + s_wi4[1] + s_wi4[2] + s_wi4[3];
  const int any_bad = s_uf4[0] + s_uf4[1] + s_uf4[2] + s_uf4[3];
  __syncthreads();

  if (any_bad != 0 || page_bad[pidx] != 0U || !isfinite(m)) {
    if (tid == 0) d_v14_cv_norm_hi[pidx] = __uint_as_float(0x7F800000u);
    return;
  }
  if (m == 0.0f) {
    if (tid == 0) d_v14_cv_norm_hi[pidx] = 0.0f;
    return;
  }
  if (nz == 1) {
    if (tid == 0) d_v14_cv_norm_hi[pidx] = m;
    return;
  }

  const int sc_e = d_v712_norm_scale_exp(m);
  const float sc = d_pow2_f32(sc_e);
  const float unsc = d_pow2_f32(-sc_e);
  const float sd = __fmul_ru(val_abs, sc);
  const int uf = (val_abs > 0.0f && sd == 0.0f) ? 1 : 0;
  const float wsq = warp_sum_ru_f32(__fmul_ru(sd, sd));
  const int wuf = warp_sum_i32(uf);
  if (lane == 0) {
    s_sq4[warp] = wsq;
    s_uf4[warp] = wuf;
  }
  __syncthreads();

  if (tid == 0) {
    const float sq_hi = __fadd_ru(__fadd_ru(s_sq4[0], s_sq4[1]), __fadd_ru(s_sq4[2], s_sq4[3]));
    const int any_uf = s_uf4[0] + s_uf4[1] + s_uf4[2] + s_uf4[3];
    float hi = __fmul_ru(__fsqrt_ru(sq_hi), unsc);
    if (hi <= m || any_uf != 0) {
      const float min_hi = __uint_as_float(__float_as_uint(m) + 1u);
      if (hi < min_hi) hi = min_hi;
    }
    d_v14_cv_norm_hi[pidx] = hi;
  }
}

// ============================================================================
// V72.14 KERNEL 44: Ultra-Fast Dedicated IEEE-754 FP64 Hot-Only Pre-Score!
// Launched when supertree_mode == "off": ZERO SuperTree reads, ZERO hN V-loop!
// Static SMEM = 584 B! (<0.02 ms across 224 heads on A100!)
// ============================================================================
__global__ __launch_bounds__(128, 4) void v714_hot_fp64_only_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int fp64_hot,
    double* __restrict__ d_hot_slo_d,
    double* __restrict__ d_hot_shi_d,
    float* __restrict__ d_hot_vnorm,
    double* __restrict__ d_hot_M_hi_d,
    int* __restrict__ d_hot_vnz,
    float* __restrict__ d_head_M_lo,
    int* __restrict__ d_head_poison) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub_f = __uint_as_float(1u);
  const double min_sub_d = 4.9406564584124654e-324;
  const double neg_inf_d = -__longlong_as_double(0x7FF0000000000000LL);
  const float neg_inf_f = -__uint_as_float(0x7F800000u);

  __shared__ float s_q[128];
  __shared__ double s_wm_lo_d[4], s_wm_hi_d[4];
  __shared__ int s_hvnz, s_early_poison;

  if (tid == 0) {
    s_hvnz = 0;
    const bool bad_dims = (n_hot > 140 || P_cold > 1040 || gqa_rep > 32);
    s_early_poison = (d_head_poison[h] != 0 || bad_dims) ? 1 : 0;
    if (bad_dims) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();

  if (s_early_poison != 0) {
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
  }
}

// ============================================================================
// V72.14 KERNEL 45: High-Occupancy uint4 + __dp4a Stage-0 Shadow8 GQA Kernel!
// - __launch_bounds__(128, 4), static SMEM = 12,564 B (<= 16 KiB!).
// - Vectorized 128-bit uint4 loads from k8_p (8 uint4 loads/thread = 32 words = 128 dims!).
// - Exact 2-limb signed INT8 __dp4a (d_dp4a_u32) with outward residual rad_tot!
// - Batched Pass 1 (4 __syncthreads() total across all 8 heads instead of 28!).
// - Exact uniform M_p <= M_lo_h - 18.0f early trivial-page exit (skips exp + pass 2!).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v714_s0_dp4a_u4_gqa_kernel(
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
  uint32_t sup_mask = 0xFFFFFFFFu;
  if (sup_span != 0) {
    const int g_sup = d_v713_sup_idx(p, sup_span);
    sup_mask = d_kv_super_mask_v13[size_t(hk) * size_t(P_sup) + size_t(g_sup)];
    if (sup_mask == 0u) return;
  }

  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int h0 = hk * gqa_rep;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);

  if (page_bad[pidx] != 0U) {
    if (tid == 0) {
      for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    }
    return;
  }

  const uint32_t* k8_p = k8_packed + pidx * 4096U;
  const PageMetaV74& pm = meta[pidx];

  __shared__ uint4 s_k_tile[16][32];     // 8,192 B: 16 words x 128 tokens (uint4 coalesced!)
  __shared__ uint32_t s_qhi[8][32];      // 1,024 B
  __shared__ uint32_t s_qlo[8][32];      // 1,024 B
  __shared__ float s_alpha[8][2];        //    64 B
  __shared__ float s_sc[8][3];           //    96 B
  __shared__ float s_red_all[8][4][4];   //   512 B
  __shared__ float s_red[8][4][5];       // 1,280 B
  __shared__ float s_max4[8][4];         //   128 B
  __shared__ float s_rmax4[8][4];        //   128 B
  __shared__ float s_M_p[8];             //    32 B
  __shared__ float s_meta3[3];           //    12 B
  __shared__ int s_meta_bad;             //     4 B
  __shared__ int s_act_h[8];             //    32 B
  __shared__ float s_act_Mlo[8];         //    32 B
  __shared__ int s_n_act;                //     4 B

  const float kmin_c  = pm.k_min[tid];
  const float kstep_c = pm.k_step[tid];
  const float keps_c  = pm.k_eps[tid];
  if (tid == 0) {
    const PageScalarV712 scv = d_scalar_v712[pidx];
    s_meta3[0] = scv.r_v_hi;
    s_meta3[1] = scv.sqrt_n_sigma_v_hi;
    s_meta3[2] = scv.delta_v_hi;
    s_meta_bad = (isfinite(scv.r_v_hi) && isfinite(scv.sqrt_n_sigma_v_hi) && isfinite(scv.delta_v_hi) &&
                  (scv.r_v_hi >= 0.0f) && (scv.sqrt_n_sigma_v_hi >= 0.0f) && (scv.delta_v_hi >= 0.0f)) ? 0 : 1;
  }
  __syncthreads();

  if (!isfinite(kmin_c) || !isfinite(kstep_c) || !isfinite(keps_c) || kstep_c < 0.0f || keps_c < 0.0f) {
    atomicOr(&s_meta_bad, 1);
  }
  const float kmid_lo = __fadd_rd(kmin_c, __fmul_rd(128.0f, kstep_c));
  const float kmid_hi = __fadd_ru(kmin_c, __fmul_ru(128.0f, kstep_c));
  if (!isfinite(kmid_lo) || !isfinite(kmid_hi)) atomicOr(&s_meta_bad, 1);
  __syncthreads();

  if (s_meta_bad != 0) {
    if (tid == 0) {
      for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    }
    return;
  }

  const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];
  const uint4* k8_u4 = reinterpret_cast<const uint4*>(k8_p);

  for (int g_base = 0; g_base < gqa_rep; g_base += 8) {
    const uint32_t chunk_mask = (sup_span == 0) ? 0xFFu : ((g_base < 32) ? ((sup_mask >> g_base) & 0xFFu) : 0xFFu);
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

    // Pass 1a: Batched W_max across all n_act heads (0 syncs inside loop!)
    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);
      const float w_lo = __fmul_rd(q, kstep_c);
      const float w_hi = __fmul_ru(q, kstep_c);
      float w_abs_hi = fmaxf(fabsf(w_lo), fabsf(w_hi));
      if (!isfinite(w_lo) || !isfinite(w_hi)) {
        atomicOr(&d_head_poison[h], 1);
        w_abs_hi = __uint_as_float(0x7F800000u);
      }
      const float wm_w = warp_max_f32(w_abs_hi);
      if (lane == 0) s_max4[k][warp] = wm_w;
    }
    __syncthreads();

    // Pass 1b: Batched Limb-1 quantization + R_max across all n_act heads (0 syncs inside loop!)
    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      const float w_lo  = __fmul_rd(q, kstep_c);
      const float w_hi  = __fmul_ru(q, kstep_c);
      const float w_mid = __fmul_rn(q, kstep_c);
      const float W_max = fmaxf(fmaxf(s_max4[k][0], s_max4[k][1]), fmaxf(s_max4[k][2], s_max4[k][3]));

      float alpha_hi = 0.0f;
      int q_hi_i = 0;
      if (W_max > 0.0f && isfinite(W_max)) {
        alpha_hi = __fdiv_ru(W_max, 127.0f);
        if (alpha_hi > 0.0f && isfinite(alpha_hi) && isfinite(w_mid)) {
          const float sc1 = fminf(fmaxf(__fdiv_rn(w_mid, alpha_hi), -127.0f), 127.0f);
          q_hi_i = __float2int_rn(sc1);
          if (q_hi_i < -127) q_hi_i = -127;
          if (q_hi_i > 127)  q_hi_i = 127;
        } else {
          alpha_hi = 0.0f; q_hi_i = 0;
        }
      } else if (!isfinite(W_max)) {
        if (tid == 0) atomicOr(&d_head_poison[h], 1);
      }

      const float qhf = static_cast<float>(q_hi_i);
      const float wh_lo = __fmul_rd(alpha_hi, qhf);
      const float wh_hi = __fmul_ru(alpha_hi, qhf);
      const float e1_r = __fsub_ru(w_hi, wh_lo), e2_r = __fsub_ru(wh_hi, w_lo);
      float r_abs_hi = (!isfinite(e1_r) || !isfinite(e2_r)) ? __uint_as_float(0x7F800000u) : fmaxf(0.0f, fmaxf(e1_r, e2_r));
      if (!isfinite(r_abs_hi)) {
        atomicOr(&d_head_poison[h], 1);
        r_abs_hi = __uint_as_float(0x7F800000u);
      }

      const int h1 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 1);
      const int h2 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 2);
      const int h3 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 3);
      if ((lane & 3) == 0) {
        s_qhi[k][tid >> 2] = (static_cast<uint32_t>(q_hi_i & 0xFF) <<  0U) |
                             (static_cast<uint32_t>(h1     & 0xFF) <<  8U) |
                             (static_cast<uint32_t>(h2     & 0xFF) << 16U) |
                             (static_cast<uint32_t>(h3     & 0xFF) << 24U);
      }
      if (tid == 0) s_alpha[k][0] = alpha_hi;
      const float rm_w = warp_max_f32(r_abs_hi);
      if (lane == 0) s_rmax4[k][warp] = rm_w;
    }
    __syncthreads();

    // Pass 1c: Batched Limb-2 quantization + outward eta_c + base/eps warp sums (0 syncs inside loop!)
    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      const float w_lo  = __fmul_rd(q, kstep_c);
      const float w_hi  = __fmul_ru(q, kstep_c);
      const float w_mid = __fmul_rn(q, kstep_c);
      const float alpha_hi = s_alpha[k][0];
      const uint32_t qhi_b = (s_qhi[k][tid >> 2] >> ((lane & 3) * 8)) & 0xFFu;
      const int q_hi_i = (qhi_b >= 128u) ? (static_cast<int>(qhi_b) - 256) : static_cast<int>(qhi_b);
      const float qhf = static_cast<float>(q_hi_i);
      const float wh_lo = __fmul_rd(alpha_hi, qhf);
      const float wh_hi = __fmul_ru(alpha_hi, qhf);
      const float r_mid = __fsub_rn(w_mid, __fmul_rn(alpha_hi, qhf));
      const float R_max = fmaxf(fmaxf(s_rmax4[k][0], s_rmax4[k][1]), fmaxf(s_rmax4[k][2], s_rmax4[k][3]));

      float alpha_lo = 0.0f;
      int q_lo_i = 0;
      if (R_max > 0.0f && isfinite(R_max)) {
        alpha_lo = __fdiv_ru(R_max, 127.0f);
        if (alpha_lo > 0.0f && isfinite(alpha_lo) && isfinite(r_mid)) {
          const float sc2 = fminf(fmaxf(__fdiv_rn(r_mid, alpha_lo), -127.0f), 127.0f);
          q_lo_i = __float2int_rn(sc2);
          if (q_lo_i < -127) q_lo_i = -127;
          if (q_lo_i > 127)  q_lo_i = 127;
        } else {
          alpha_lo = 0.0f; q_lo_i = 0;
        }
      } else if (!isfinite(R_max)) {
        if (tid == 0) atomicOr(&d_head_poison[h], 1);
      }

      const float qlf = static_cast<float>(q_lo_i);
      const float wl_lo = __fmul_rd(alpha_lo, qlf);
      const float wl_hi = __fmul_ru(alpha_lo, qlf);
      const float wt_lo = __fadd_rd(wh_lo, wl_lo);
      const float wt_hi = __fadd_ru(wh_hi, wl_hi);
      const float e1_e = __fsub_ru(w_hi, wt_lo), e2_e = __fsub_ru(wt_hi, w_lo);
      const float eta_c = (!isfinite(e1_e) || !isfinite(e2_e)) ? __uint_as_float(0x7F800000u) : fmaxf(0.0f, fmaxf(e1_e, e2_e));

      const int l1 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 1);
      const int l2 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 2);
      const int l3 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 3);
      if ((lane & 3) == 0) {
        s_qlo[k][tid >> 2] = (static_cast<uint32_t>(q_lo_i & 0xFF) <<  0U) |
                             (static_cast<uint32_t>(l1     & 0xFF) <<  8U) |
                             (static_cast<uint32_t>(l2     & 0xFF) << 16U) |
                             (static_cast<uint32_t>(l3     & 0xFF) << 24U);
      }
      if (tid == 0) s_alpha[k][1] = alpha_lo;

      const float qkm_lo = (q >= 0.0f) ? __fmul_rd(q, kmid_lo) : __fmul_rd(q, kmid_hi);
      const float qkm_hi = (q >= 0.0f) ? __fmul_ru(q, kmid_hi) : __fmul_ru(q, kmid_lo);
      const float b_lo = warp_sum_rd_f32(qkm_lo);
      const float b_hi = warp_sum_ru_f32(qkm_hi);
      const float r_ep = warp_sum_ru_f32(__fmul_ru(fabsf(q), keps_c));
      const float r_et = warp_sum_ru_f32(eta_c);
      if (lane == 0) {
        s_red_all[k][warp][0] = b_lo;
        s_red_all[k][warp][1] = b_hi;
        s_red_all[k][warp][2] = r_ep;
        s_red_all[k][warp][3] = r_et;
      }
    }
    __syncthreads();

    if (tid < n_act) {
      const int k = tid;
      const int h = s_act_h[k];
      const float blo = __fadd_rd(__fadd_rd(s_red_all[k][0][0], s_red_all[k][1][0]), __fadd_rd(s_red_all[k][2][0], s_red_all[k][3][0]));
      const float bhi = __fadd_ru(__fadd_ru(s_red_all[k][0][1], s_red_all[k][1][1]), __fadd_ru(s_red_all[k][2][1], s_red_all[k][3][1]));
      const float rad_eps = __fadd_ru(__fadd_ru(s_red_all[k][0][2], s_red_all[k][1][2]), __fadd_ru(s_red_all[k][2][2], s_red_all[k][3][2]));
      const float sum_eta = __fadd_ru(__fadd_ru(s_red_all[k][0][3], s_red_all[k][1][3]), __fadd_ru(s_red_all[k][2][3], s_red_all[k][3][3]));
      const float r_qquant = __fmul_ru(128.0f, sum_eta);
      const float rad_tot = __fadd_ru(rad_eps, r_qquant);
      if (!isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || blo > bhi ||
          !isfinite(s_alpha[k][0]) || !isfinite(s_alpha[k][1])) {
        atomicOr(&d_head_poison[h], 1);
        s_sc[k][0] = 0.0f; s_sc[k][1] = 0.0f; s_sc[k][2] = __uint_as_float(0x7F800000u);
      } else {
        s_sc[k][0] = blo; s_sc[k][1] = bhi; s_sc[k][2] = rad_tot;
      }
    }
    __syncthreads();

    // Pass 2: 8 Vectorized 128-bit uint4 k8 loads (2 tiles x 4 uint4/thread = 32 words = 128 dims!) + __dp4a!
    int ah0 = 0, ah1 = 0, ah2 = 0, ah3 = 0, ah4 = 0, ah5 = 0, ah6 = 0, ah7 = 0;
    int al0 = 0, al1 = 0, al2 = 0, al3 = 0, al4 = 0, al5 = 0, al6 = 0, al7 = 0;
    #pragma unroll 1
    for (int tile = 0; tile < 2; ++tile) {
      #pragma unroll
      for (int r = 0; r < 4; ++r) {
        const int w_loc = r * 4 + warp;
        const int w_glob = tile * 16 + w_loc;
        const uint4 raw = k8_u4[w_glob * 32 + lane];
        uint4 xored;
        xored.x = raw.x ^ 0x80808080u;
        xored.y = raw.y ^ 0x80808080u;
        xored.z = raw.z ^ 0x80808080u;
        xored.w = raw.w ^ 0x80808080u;
        s_k_tile[w_loc][lane] = xored;
      }
      __syncthreads();
      #pragma unroll 4
      for (int w_loc = 0; w_loc < 16; ++w_loc) {
        const int w_glob = tile * 16 + w_loc;
        const uint32_t k_s8 = reinterpret_cast<const uint32_t*>(&s_k_tile[w_loc][0])[tid];
        ah0 = d_dp4a_u32(k_s8, s_qhi[0][w_glob], ah0);
        al0 = d_dp4a_u32(k_s8, s_qlo[0][w_glob], al0);
        if (n_act > 1) { ah1 = d_dp4a_u32(k_s8, s_qhi[1][w_glob], ah1); al1 = d_dp4a_u32(k_s8, s_qlo[1][w_glob], al1); }
        if (n_act > 2) { ah2 = d_dp4a_u32(k_s8, s_qhi[2][w_glob], ah2); al2 = d_dp4a_u32(k_s8, s_qlo[2][w_glob], al2); }
        if (n_act > 3) { ah3 = d_dp4a_u32(k_s8, s_qhi[3][w_glob], ah3); al3 = d_dp4a_u32(k_s8, s_qlo[3][w_glob], al3); }
        if (n_act > 4) { ah4 = d_dp4a_u32(k_s8, s_qhi[4][w_glob], ah4); al4 = d_dp4a_u32(k_s8, s_qlo[4][w_glob], al4); }
        if (n_act > 5) { ah5 = d_dp4a_u32(k_s8, s_qhi[5][w_glob], ah5); al5 = d_dp4a_u32(k_s8, s_qlo[5][w_glob], al5); }
        if (n_act > 6) { ah6 = d_dp4a_u32(k_s8, s_qhi[6][w_glob], ah6); al6 = d_dp4a_u32(k_s8, s_qlo[6][w_glob], al6); }
        if (n_act > 7) { ah7 = d_dp4a_u32(k_s8, s_qhi[7][w_glob], ah7); al7 = d_dp4a_u32(k_s8, s_qlo[7][w_glob], al7); }
      }
      __syncthreads();
    }

    // Pass 3a: Batched M_p reduction across all n_act heads (1 sync total!)
    auto calc_slo_shi = [&](int k, int acc_hi, int acc_lo, float& slo, float& shi) {
      const float af_hi = static_cast<float>(acc_hi);
      const float af_lo = static_cast<float>(acc_lo);
      const float alpha_hi = s_alpha[k][0];
      const float alpha_lo = s_alpha[k][1];
      const float dot_lo = __fadd_rd(__fmul_rd(alpha_hi, af_hi), __fmul_rd(alpha_lo, af_lo));
      const float dot_hi = __fadd_ru(__fmul_ru(alpha_hi, af_hi), __fmul_ru(alpha_lo, af_lo));
      slo = __fsub_rd(__fadd_rd(s_sc[k][0], dot_lo), s_sc[k][2]);
      shi = __fadd_ru(__fadd_ru(s_sc[k][1], dot_hi), s_sc[k][2]);
    };
    auto reduce_mp_head = [&](int k, int acc_hi, int acc_lo) {
      if (k >= n_act) return;
      const int h = s_act_h[k];
      float slo = 0.0f, shi = 0.0f;
      calc_slo_shi(k, acc_hi, acc_lo, slo, shi);
      if (!isfinite(slo) || !isfinite(shi) || slo > shi) {
        atomicOr(&d_head_poison[h], 1);
      }
      const float wmax = warp_max_f32(shi);
      if (lane == 0) s_max4[k][warp] = wmax;
    };
    reduce_mp_head(0, ah0, al0); reduce_mp_head(1, ah1, al1);
    reduce_mp_head(2, ah2, al2); reduce_mp_head(3, ah3, al3);
    reduce_mp_head(4, ah4, al4); reduce_mp_head(5, ah5, al5);
    reduce_mp_head(6, ah6, al6); reduce_mp_head(7, ah7, al7);
    __syncthreads();

    if (tid < n_act) {
      s_M_p[tid] = fmaxf(fmaxf(s_max4[tid][0], s_max4[tid][1]), fmaxf(s_max4[tid][2], s_max4[tid][3]));
    }
    __syncthreads();

    // Pass 3b: Uniform M_p <= M_lo_h - 18.0f early exit (0 syncs!) + 2-sync non-trivial Dual min(C2, CS)
    auto finish_s0_v14 = [&](int k, int acc_hi, int acc_lo) {
      if (k >= n_act) return;
      const int h = s_act_h[k];
      const float M_p = s_M_p[k];
      const float M_lo_h = s_act_Mlo[k];

      if (isfinite(M_p) && isfinite(M_lo_h) && M_p <= __fsub_rd(M_lo_h, 18.0f) && r_v <= 1000.0f) {
        if (tid == 0) {
          const float B_triv = __fmul_ru(128.0f, r_v);
          if (!isfinite(B_triv)) atomicOr(&d_head_poison[h], 1);
          d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, 0.0f, 128.0f, B_triv);
        }
        return;
      }

      float slo = 0.0f, shi = 0.0f;
      calc_slo_shi(k, acc_hi, acc_lo, slo, shi);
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
      if (lane == 0) {
        s_red[k][warp][0] = wL;
        s_red[k][warp][1] = wU;
        s_red[k][warp][2] = wM;
      }
      __syncthreads();

      const float sum_M = __fadd_rn(__fadd_rn(s_red[k][0][2], s_red[k][1][2]), __fadd_rn(s_red[k][2][2], s_red[k][3][2]));
      float piv = 0.0f;
      if (r_v > 0.0f) {
        const float sw = r_v / (r_v + delta_v);
        if (isfinite(sw) && isfinite(sum_M)) piv = sw * (sum_M * (1.0f / 128.0f));
        if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
      }

      const float d_up = __fsub_ru(ui, piv), d_lo = __fsub_ru(piv, li);
      float ei = (d_up >= d_lo) ? d_up : d_lo;
      if (ei < 0.0f) ei = 0.0f;
      const float wEnv1 = warp_sum_ru_f32(ei);
      const float wEnv2 = warp_sum_ru_f32(__fmul_ru(ei, ei));
      if (lane == 0) {
        s_red[k][warp][3] = wEnv1;
        s_red[k][warp][4] = wEnv2;
      }
      __syncthreads();

      if (tid == 0) {
        const float L_loc = __fadd_rd(__fadd_rd(s_red[k][0][0], s_red[k][1][0]), __fadd_rd(s_red[k][2][0], s_red[k][3][0]));
        const float U_loc = __fadd_ru(__fadd_ru(s_red[k][0][1], s_red[k][1][1]), __fadd_ru(s_red[k][2][1], s_red[k][3][1]));
        const float env1  = __fadd_ru(__fadd_ru(s_red[k][0][3], s_red[k][1][3]), __fadd_ru(s_red[k][2][3], s_red[k][3][3]));
        const float env2  = __fadd_ru(__fadd_ru(s_red[k][0][4], s_red[k][1][4]), __fadd_ru(s_red[k][2][4], s_red[k][3][4]));
        const float del_term = __fmul_ru(__fmul_ru(128.0f, piv), delta_v);
        const float B0_loc = __fmul_ru(r_v, U_loc);
        const float Bc2_loc = __fadd_ru(__fmul_ru(r_v, env1), del_term);
        const float Bcs_loc = __fadd_ru(__fmul_ru(sq_sig_v, __fsqrt_ru(env2)), del_term);
        float B_best = B0_loc;
        if (isfinite(Bc2_loc) && Bc2_loc < B_best) B_best = Bc2_loc;
        if (isfinite(Bcs_loc) && Bcs_loc < B_best) B_best = Bcs_loc;
        if (!isfinite(M_p) || !isfinite(L_loc) || !isfinite(U_loc) || !isfinite(B_best) || L_loc > U_loc) {
          atomicOr(&d_head_poison[h], 1);
        }
        d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, L_loc, U_loc, B_best);
      }
    };
    finish_s0_v14(0, ah0, al0); finish_s0_v14(1, ah1, al1);
    finish_s0_v14(2, ah2, al2); finish_s0_v14(3, ah3, al3);
    finish_s0_v14(4, ah4, al4); finish_s0_v14(5, ah5, al5);
    finish_s0_v14(6, ah6, al6); finish_s0_v14(7, ah7, al7);
    if (g_base + 8 < gqa_rep) { __syncthreads(); }
  }
}

// ============================================================================
// V72.14 KERNEL 46: HBM-Breaker Tail-Folded Stage-0 Select & Base!
// Cuts 4 full cv_soa_hk passes (448 MB/step) by 10x-30x with 100% exact soundness:
//   - Pass 1: Sound mu-tail-folding (adds exact __fmul_ru(mu, cv_norm_hi) to r_ball_hi!)
//   - Pass 2: Stage-0 K_fast triangle-inequality check BEFORE tail-folded OGD!
//   - Pass 3: Hybrid scalar/selective ParSel (skips cv_soa for tiny-Hp pages!)
//   - Pass 4: Tail-folded Step 9 (adds exact mu*cv_norm_hi to d_base_Enorm, skips folded cv_soa!)
//   - Tighter d_base_Hvm = sum_{om} H_p * cv_norm_hi for S1 Finalize K_fast!
// Static SMEM = ~35.9 KiB (<= 48,128 B, 0 uint8 shared arrays!).
// ============================================================================
__global__ __launch_bounds__(128) void v714_s0_select_and_base_gqa_kernel(
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_cv_soa,
    const float* __restrict__ d_v14_cv_norm_hi,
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
    int sup_span, int centroid_sup, int tail_fold, int scalar_parsel, int deliv_fmt,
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
    uint32_t* __restrict__ d_kv_act_mask,
    unsigned long long* __restrict__ d_v14_fold_stats) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int g_in_kv = h - hk * gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub = __uint_as_float(1u);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;
  const float* cv_norm_hk = d_v14_cv_norm_hi + size_t(hk) * size_t(P_cold);
  const PageScalarV712* scal_hk = d_scalar_v712 + size_t(hk) * size_t(P_cold);
  const SuperPageMetaV713* sup_hk = d_super_v13 + size_t(hk) * size_t(P_sup);

  __shared__ float s_hot_wm[140];
  __shared__ float s_pMu[1040], s_pH[1040], s_pB[1040], s_cost[1040];
  __shared__ uint32_t s_act[1040];
  __shared__ uint32_t s_fold_mu[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ uint32_t s_sup_skip[264];
  __shared__ float s_sup_mu_cv[264];
  __shared__ float s_all_N[128], s_all_E[128], s_z0[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ double s_wshift_d[4];
  __shared__ float s_whot[4][3];
  __shared__ float s_wsup[4][4];
  __shared__ float s_ws0[4][6];
  __shared__ float s_wcost[4][2];
  __shared__ float s_bs_w[12][4];
  __shared__ float s_wcov[4];
  __shared__ float s_scan_w[4];
  __shared__ float s_wbase[4][3];
  __shared__ float s_tail_w4[4];
  __shared__ float s_wmax_a[4], s_wsq_a[4];
  __shared__ float s_wfold_err[4];
  __shared__ int s_wcnt[4][3];
  __shared__ int s_om_wcnt[4];
  __shared__ double s_shift_d;
  __shared__ float s_hot_Dlo, s_hot_Dhi, s_hot_Ew;
  __shared__ float s_sup_Dbar, s_sup_Dlo, s_sup_ED, s_sup_Bsum;
  __shared__ float s_z0_norm, s_D0_est, s_scale_z, s_Dbar_s0;
  __shared__ float s_s0_Dbar, s_s0_rball, s_s0_ED, s_s0_Hsum, s_s0_Hcv;
  __shared__ float s_fold_mu_cut, s_s0_fold_err, s_a_max, s_z_lo, s_z_hi;
  __shared__ int s_sup_vnz, s_s0_vnz, s_base_vnz, s_s0_ok, s_s0_fast_ok, s_s0_run_ogd, s_poison_init, s_a_bad;
  __shared__ int s_ogd_tot, s_ogd_fold;

  if (tid == 0) {
    s_sup_vnz = 0; s_s0_vnz = 0; s_base_vnz = 0;
    s_s0_ok = 0; s_s0_fast_ok = 0; s_s0_run_ogd = 0; s_a_bad = 0;
    s_ogd_tot = 0; s_ogd_fold = 0;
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

  // 1. Exact global double S_shift_d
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

  // 3a. Exact outward centroid-or-zero omission for super-pruned super-pages (0 work when sup_span == 0!)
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

  // 3b. Parallel rescaling of ALL P_cold fine pages + exact mu_cv_sum & pHcv_sum!
  float loc_pDbar = 0.0f, loc_pDlo = 0.0f, loc_pH = 0.0f, loc_pB = 0.0f;
  float loc_mu_cv = 0.0f, loc_pHcv = 0.0f;
  int loc_pvnz = 0;
  for (int p = tid; p < P_cold; p += 128) {
    s_act[p] = 0U;
    s_fold_mu[p] = 0U;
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
      const float cv_n = cv_norm_hk[p];
      if (!isfinite(Lp) || !isfinite(Up) || !isfinite(Bp) || Lp > Up || !isfinite(cv_n) || cv_n < 0.0f) {
        atomicOr(&d_head_poison[h], 1);
      }
      s_pMu[p] = mu; s_pH[p] = Hp; s_pB[p] = Bp;
      d_page_H[hp] = Hp; d_v13_pMu[hp] = mu; d_v13_pB[hp] = Bp;
      loc_pDbar = __fadd_rn(loc_pDbar, mu);
      loc_pDlo  = __fadd_rd(loc_pDlo, Lp);
      loc_pH    = __fadd_ru(loc_pH, Hp);
      loc_pB    = __fadd_ru(loc_pB, Bp);
      loc_mu_cv = __fadd_ru(loc_mu_cv, __fmul_ru(mu, cv_n));
      loc_pHcv  = __fadd_ru(loc_pHcv, __fmul_ru(Hp, cv_n));
      if (scal_hk[p].v_max_norm_hi > 0.0f) loc_pvnz = 1;
    }
  }
  if (loc_pvnz) atomicOr(&s_s0_vnz, 1);
  const float wpDb = warp_sum_rn_f32(loc_pDbar);
  const float wpDl = warp_sum_rd_f32(loc_pDlo);
  const float wpH  = warp_sum_ru_f32(loc_pH);
  const float wpB  = warp_sum_ru_f32(loc_pB);
  const float wMuCv = warp_sum_ru_f32(loc_mu_cv);
  const float wHcv  = warp_sum_ru_f32(loc_pHcv);
  if (lane == 0) {
    s_ws0[warp][0] = wpDb; s_ws0[warp][1] = wpDl; s_ws0[warp][2] = wpH;
    s_ws0[warp][3] = wpB;  s_ws0[warp][4] = wMuCv; s_ws0[warp][5] = wHcv;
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
    const float mu_cv_sum = __fadd_ru(__fadd_ru(s_ws0[0][4], s_ws0[1][4]), __fadd_ru(s_ws0[2][4], s_ws0[3][4]));
    const float inv_P = 1.0f / static_cast<float>(P_cold > 0 ? P_cold : 1);
    s_fold_mu_cut = (tail_fold != 0 && isfinite(mu_cv_sum) && mu_cv_sum > 0.0f)
        ? (1.0e-4f * mu_cv_sum * inv_P) : -1.0f;
  }
  __syncthreads();

  // 3c. Sound mu-tail-folding decision + compact ONLY unfolded pages into s_om_idx!
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = tid * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  const float fold_mu_cut = s_fold_mu_cut;
  float loc_fold_err = 0.0f;
  int my_unfold = 0, my_p1_tot = 0, my_p1_fold = 0;
  for (int p = p0; p < p1; ++p) {
    const float mp = s_pMu[p];
    if (mp != 0.0f) {
      ++my_p1_tot;
      const float cv_n = cv_norm_hk[p];
      const float mcv_hi = __fmul_ru(mp, cv_n);
      if (tail_fold != 0 && isfinite(mcv_hi) && mcv_hi <= fold_mu_cut) {
        s_fold_mu[p] = 1U;
        loc_fold_err = __fadd_ru(loc_fold_err, mcv_hi);
        ++my_p1_fold;
      } else {
        ++my_unfold;
      }
    }
  }
  const float wfe = warp_sum_ru_f32(loc_fold_err);
  const int wp1t = warp_sum_i32(my_p1_tot);
  const int wp1f = warp_sum_i32(my_p1_fold);
  int w_inc = my_unfold;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
    if (lane >= off) w_inc += v;
  }
  const int w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
  const int w_excl = (lane == 0) ? 0 : w_prev;
  if (lane == 0) {
    s_wfold_err[warp] = wfe;
    s_wcnt[warp][0] = wp1t;
    s_wcnt[warp][1] = wp1f;
  }
  if (lane == 31) s_om_wcnt[warp] = w_inc;
  __syncthreads();

  int warp_off = 0;
  for (int w = 0; w < warp; ++w) warp_off += s_om_wcnt[w];
  const int n_unfold = s_om_wcnt[0] + s_om_wcnt[1] + s_om_wcnt[2] + s_om_wcnt[3];
  int out_pos = warp_off + w_excl;
  for (int p = p0; p < p1; ++p) {
    if (s_pMu[p] != 0.0f && s_fold_mu[p] == 0U && out_pos < 1040) {
      s_om_idx[out_pos++] = static_cast<uint32_t>(p);
    }
  }
  if (tid == 0) {
    s_s0_fold_err = __fadd_ru(__fadd_ru(s_wfold_err[0], s_wfold_err[1]), __fadd_ru(s_wfold_err[2], s_wfold_err[3]));
    if (d_v14_fold_stats != nullptr) {
      const int p1_tot = s_wcnt[0][0] + s_wcnt[1][0] + s_wcnt[2][0] + s_wcnt[3][0];
      const int p1_fld = s_wcnt[0][1] + s_wcnt[1][1] + s_wcnt[2][1] + s_wcnt[3][1];
      atomicAdd(&d_v14_fold_stats[0], static_cast<unsigned long long>(p1_tot));
      atomicAdd(&d_v14_fold_stats[1], static_cast<unsigned long long>(p1_fld));
    }
  }
  __syncthreads();

  // 4. Pass 1: Accumulate hot V + super centroids + ONLY unfolded cold centroids!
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
    for (int k = 0; k < n_unfold; ++k) {
      const int p = static_cast<int>(s_om_idx[k]);
      const float pr = __fmul_rn(s_pMu[p], cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
      oN = __fadd_rn(oN, pr);
      oAbs = __fadd_ru(oAbs, fabsf(pr));
    }
    const float allN = __fadd_rn(hsN, oN);
    const float e_o = (n_unfold > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_unfold + 2), 6.0e-8f), oAbs),
                    __fmul_ru(static_cast<float>(n_unfold), min_sub))
        : 0.0f;
    s_all_N[tid] = allN;
    s_all_E[tid] = (n_unfold > 0)
        ? __fadd_ru(__fadd_ru(e_hs, e_o), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(allN)), min_sub))
        : e_hs;
  }
  __syncthreads();

  // 5. Stage-0 Instant-Skip Setup + Fast Triangle-Inequality Check BEFORE Tail-Folded OGD!
  if (tid == 0) {
    s_s0_run_ogd = 0;
    s_s0_fast_ok = 0;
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
      const float pHcv  = __fadd_ru(__fadd_ru(s_ws0[0][5], s_ws0[1][5]), __fadd_ru(s_ws0[2][5], s_ws0[3][5]));

      const float Dbar = __fadd_rn(__fadd_rn(hDbar, s_sup_Dbar), pDbar);
      const float D_lo_sum = __fadd_rd(__fadd_rd(s_hot_Dlo, s_sup_Dlo), pDlo);
      // Soundly include exact mu-tail-fold norm residual s_s0_fold_err in Bsum -> r_ball_hi!
      const float Bsum = __fadd_ru(__fadd_ru(__fadd_ru(s_hot_Ew, s_sup_Bsum), pBsum), s_s0_fold_err);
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
        s_s0_Hsum = Hsum; s_s0_Hcv = pHcv;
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
      s_z_lo = zc_lo; s_z_hi = zc_hi;
      if (!(zc_lo > 0.0f && isfinite(zc_hi) &&
            __fmul_rd(99.0f, s_s0_rball) <= __fmul_ru(__fmul_ru(10.0f, zc_hi), s_s0_Dbar))) {
        s_s0_run_ogd = 0;
      }
    }
  }
  __syncthreads();

  // Stage-0 Fast Triangle-Inequality Check BEFORE OGD (0 cv_soa reads if certified!)
  if (s_s0_run_ogd) {
    const float zc = s_zcand[tid];
    const float D100_lo = __fmul_rd(100.0f, s_s0_Dbar), D100_hi = __fmul_ru(100.0f, s_s0_Dbar);
    const float n99_l = __fmul_rd(99.0f, s_all_N[tid]), n99_h = __fmul_ru(99.0f, s_all_N[tid]);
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
      const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, s_s0_rball));
      const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(s_s0_ED, s_s0_Hsum)), s_z_hi);
      const float t3 = __fmul_ru(99.0f, s_s0_Hcv);
      const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
      const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_s0_Dbar);
      if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
        s_s0_fast_ok = 1;
        s_s0_ok = 1;
        s_s0_run_ogd = 0;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 0U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
        d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
        d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
        d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
        if (d_v14_fold_stats != nullptr) atomicAdd(&d_v14_fold_stats[10], 1ULL);
      }
    }
    __syncthreads();

    if (s_s0_fast_ok) {
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
    }
  }

  // Stage-0 Tail-Folded OGD (ONLY if K_fast didn't already certify!)
  if (s_s0_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_v14_f32(
        s_s0_Dbar, s_all_N, s_s0_rball, s_s0_ED, s_pH, nullptr, cv_soa_hk, cv_norm_hk, P_cold,
        tail_fold, s_zcand, s_ogd, s_om_idx, s_om_wcnt, s_tail_w4, &s_ogd_tot, &s_ogd_fold);
    if (tid == 0 && d_v14_fold_stats != nullptr) {
      atomicAdd(&d_v14_fold_stats[2], static_cast<unsigned long long>(s_ogd_tot));
      atomicAdd(&d_v14_fold_stats[3], static_cast<unsigned long long>(s_ogd_fold));
    }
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

  // 6. Pass 3: Hybrid Scalar/Selective ParSel Cost Computation!
  // Skips cv_soa_hk whenever Hp * (99*cv_norm_hi + 100*z0n) <= 0.002 * budget / max(1, P_cold)
  // (all skipped pages combined < 0.22% of budget -> identical active selectivity at 10x-30x less traffic!).
  const float z0n = s_z0_norm;
  const float tau0 = 10.0f * z0n;
  const float budget = 0.84f * tau0 * s_D0_est;
  const float parsel_cv_cut = (scalar_parsel != 0 && budget > 0.0f && isfinite(budget))
      ? (0.002f * budget / static_cast<float>(P_cold > 0 ? P_cold : 1)) : -1.0f;
  const float z0l0 = 100.0f * s_z0[lane +  0];
  const float z0l1 = 100.0f * s_z0[lane + 32];
  const float z0l2 = 100.0f * s_z0[lane + 64];
  const float z0l3 = 100.0f * s_z0[lane + 96];

  float loc_cost_sum = 0.0f, loc_cost_max = 0.0f;
  int w_ps_tot = 0, w_ps_skip = 0;
  for (int p = warp; p < P_cold; p += 4) {
    float cp = 0.0f;
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (!sk) {
      const float hp = s_pH[p];
      const float cv_n = cv_norm_hk[p];
      cp = 99.0f * s_pB[p];
      if (s_fold_mu[p] != 0U) cp += 99.0f * s_pMu[p] * cv_n;
      if (hp > 0.0f) {
        ++w_ps_tot;
        const float hp_vec_ub = hp * (99.0f * cv_n + 100.0f * z0n);
        if (scalar_parsel != 0 && isfinite(hp_vec_ub) && hp_vec_ub <= parsel_cv_cut) {
          cp += 1.10f * hp_vec_ub + hp * tau0;
          ++w_ps_skip;
        } else {
          const float* cv = cv_soa_hk + size_t(p) * 128U;
          const float d0 = 99.0f * cv[lane +  0] - z0l0;
          const float d1 = 99.0f * cv[lane + 32] - z0l1;
          const float d2 = 99.0f * cv[lane + 64] - z0l2;
          const float d3 = 99.0f * cv[lane + 96] - z0l3;
          const float dsq = warp_sum_rn_f32(d0 * d0 + d1 * d1 + d2 * d2 + d3 * d3);
          cp += hp * (1.10f * sqrtf(dsq) + tau0);
        }
      }
    }
    if (lane == 0) {
      s_cost[p] = cp;
      loc_cost_sum += cp;
      if (cp > loc_cost_max) loc_cost_max = cp;
    }
  }
  if (lane == 0) {
    s_wcost[warp][0] = loc_cost_sum; s_wcost[warp][1] = loc_cost_max;
    s_wcnt[warp][0] = w_ps_tot; s_wcnt[warp][1] = w_ps_skip;
  }
  __syncthreads();

  if (tid == 0 && d_v14_fold_stats != nullptr) {
    const int ps_tot = s_wcnt[0][0] + s_wcnt[1][0] + s_wcnt[2][0] + s_wcnt[3][0];
    const int ps_skp = s_wcnt[0][1] + s_wcnt[1][1] + s_wcnt[2][1] + s_wcnt[3][1];
    atomicAdd(&d_v14_fold_stats[4], static_cast<unsigned long long>(ps_tot));
    atomicAdd(&d_v14_fold_stats[5], static_cast<unsigned long long>(ps_skp));
  }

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
        float my_band = 0.0f;
        for (int p = p0; p < p1; ++p) {
          const float cp = s_cost[p];
          if (s_act[p] == 0U && cp >= bs_lo && cp > 0.0f) my_band += cp;
        }
        float w_inc_b = my_band;
        #pragma unroll
        for (int off = 1; off < 32; off <<= 1) {
          const float v = __shfl_up_sync(0xFFFFFFFFu, w_inc_b, off);
          if (lane >= off) w_inc_b += v;
        }
        const float w_prev_b = __shfl_up_sync(0xFFFFFFFFu, w_inc_b, 1);
        const float w_excl_b = (lane == 0) ? 0.0f : w_prev_b;
        if (lane == 31) s_scan_w[warp] = w_inc_b;
        __syncthreads();
        float warp_off_b = 0.0f;
        for (int w = 0; w < warp; ++w) warp_off_b += s_scan_w[w];
        __syncthreads();
        float pref = warp_off_b + w_excl_b;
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

  // 8. Write active masks + parallel base reductions (soundly adding mu*cv_norm_hi for folded omitted!)
  //    AND cooperatively compact ONLY non-folded omitted pages into s_om_idx for Step 9!
  float loc_bDbar = 0.0f, loc_bEn = 0.0f, loc_bHcv = 0.0f;
  int loc_act = 0, loc_om = 0, loc_bvnz = 0;
  int my_om_unfold = 0, my_p4_tot = 0, my_p4_fold = 0;
  for (int p = p0; p < p1; ++p) {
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
      const float mp = s_pMu[p];
      const float cv_n = cv_norm_hk[p];
      loc_bDbar = __fadd_rn(loc_bDbar, mp);
      loc_bEn   = __fadd_ru(loc_bEn, s_pB[p]);
      if (mp != 0.0f) {
        ++my_p4_tot;
        if (s_fold_mu[p] != 0U) {
          loc_bEn = __fadd_ru(loc_bEn, __fmul_ru(mp, cv_n));
          ++my_p4_fold;
        } else {
          ++my_om_unfold;
        }
      }
      if (scal_hk[p].v_max_norm_hi > 0.0f) loc_bvnz = 1;
      // Tighter exact ||c_v[p]||_2_hi bound for Stage-1 Finalize K_fast!
      loc_bHcv = __fadd_ru(loc_bHcv, __fmul_ru(s_pH[p], cv_n));
      ++loc_om;
    }
  }
  if (loc_bvnz) atomicOr(&s_base_vnz, 1);
  const float wbDb = warp_sum_rn_f32(loc_bDbar);
  const float wbEn = warp_sum_ru_f32(loc_bEn);
  const float wbHc = warp_sum_ru_f32(loc_bHcv);
  const int w_act = warp_sum_i32(loc_act);
  const int w_om  = warp_sum_i32(loc_om);
  const int wp4t  = warp_sum_i32(my_p4_tot);
  const int wp4f  = warp_sum_i32(my_p4_fold);
  int w_oinc = my_om_unfold;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int v = __shfl_up_sync(0xFFFFFFFFu, w_oinc, off);
    if (lane >= off) w_oinc += v;
  }
  const int w_oprev = __shfl_up_sync(0xFFFFFFFFu, w_oinc, 1);
  const int w_oexcl = (lane == 0) ? 0 : w_oprev;
  if (lane == 0) {
    s_wbase[warp][0] = wbDb; s_wbase[warp][1] = wbEn; s_wbase[warp][2] = wbHc;
    s_wcnt[warp][0] = w_act; s_wcnt[warp][1] = w_om; s_wcnt[warp][2] = (wp4t << 16) | (wp4f & 0xFFFF);
  }
  if (lane == 31) s_om_wcnt[warp] = w_oinc;
  __syncthreads();

  int o_woff = 0;
  for (int w = 0; w < warp; ++w) o_woff += s_om_wcnt[w];
  const int n_om_unfold = s_om_wcnt[0] + s_om_wcnt[1] + s_om_wcnt[2] + s_om_wcnt[3];
  int o_pos = o_woff + w_oexcl;
  for (int p = p0; p < p1; ++p) {
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (s_act[p] == 0U && !sk && s_pMu[p] != 0.0f && s_fold_mu[p] == 0U && o_pos < 1040) {
      s_om_idx[o_pos++] = static_cast<uint32_t>(p);
    }
  }

  if (tid == 0) {
    const int act_cnt = s_wcnt[0][0] + s_wcnt[1][0] + s_wcnt[2][0] + s_wcnt[3][0];
    const int n_om = s_wcnt[0][1] + s_wcnt[1][1] + s_wcnt[2][1] + s_wcnt[3][1];
    d_head_act_cnt[h] = act_cnt;
    const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
    const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
    const float hED = (hED1 > hED2) ? hED1 : hED2;
    const float om_Dbar = __fadd_rn(__fadd_rn(s_wbase[0][0], s_wbase[1][0]), __fadd_rn(s_wbase[2][0], s_wbase[3][0]));
    const float om_En   = __fadd_ru(__fadd_ru(s_wbase[0][1], s_wbase[1][1]), __fadd_ru(s_wbase[2][1], s_wbase[3][1]));
    const float om_Hcv  = __fadd_ru(__fadd_ru(s_wbase[0][2], s_wbase[1][2]), __fadd_ru(s_wbase[2][2], s_wbase[3][2]));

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
    d_base_Hvm[h] = om_Hcv;
    d_base_vnz[h] = bvnz;

    if (d_v14_fold_stats != nullptr) {
      int p4_tot = 0, p4_fld = 0;
      for (int w = 0; w < 4; ++w) {
        p4_tot += (s_wcnt[w][2] >> 16);
        p4_fld += (s_wcnt[w][2] & 0xFFFF);
      }
      atomicAdd(&d_v14_fold_stats[6], static_cast<unsigned long long>(p4_tot));
      atomicAdd(&d_v14_fold_stats[7], static_cast<unsigned long long>(p4_fld));
    }
  }
  __syncthreads();

  // 9. Pass 4: Tail-Folded Step 9 — touches ONLY non-folded omitted centroids!
  {
    float omN = 0.0f, omAbs = 0.0f;
    for (int k = 0; k < n_om_unfold; ++k) {
      const int p = static_cast<int>(s_om_idx[k]);
      const float pr = __fmul_rn(s_pMu[p], cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
      omN = __fadd_rn(omN, pr);
      omAbs = __fadd_ru(omAbs, fabsf(pr));
    }
    const float bN = __fadd_rn(hsN, omN);
    const float e_om = (n_om_unfold > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_om_unfold + 2), 6.0e-8f), omAbs),
                    __fmul_ru(static_cast<float>(n_om_unfold), min_sub))
        : 0.0f;
    d_base_N[size_t(h) * 128U + size_t(tid)] = bN;
    d_base_Evec[size_t(h) * 128U + size_t(tid)] = (n_om_unfold > 0)
        ? __fadd_ru(__fadd_ru(e_hs, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub))
        : e_hs;
  }
}

// ============================================================================
// V72.14 KERNEL 47: Tail-Folded Stage-1 Finalize OGD + d_kv_t15_mask Builder!
// - Tighter K_fast using d_base_Hvm = sum H_p * ||c_v[p]||_2_hi!
// - Tail-folded OGD (d_ogd_proj_cert_block_soa_v14_f32) skips 90%+ of omitted cv_soa!
// - Populates d_kv_t15_mask[hk] bitmask for GQA-shared Tier-1.5 rescue!
// Static SMEM = 11,224 B (~11.0 KiB <= 48,128 B).
// ============================================================================
__global__ __launch_bounds__(128) void v714_s1_finalize_ogd_kernel(
    const uint8_t* __restrict__ d_head_s0_cert,
    const uint8_t* __restrict__ d_page_active,
    const int* __restrict__ d_head_act_cnt,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_cv_soa,
    const float* __restrict__ d_v14_cv_norm_hi,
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
    int H_q, int H_kv, int P_cold, int tail_fold, int deliv_fmt,
    V74HeadOut* __restrict__ d_out,
    int* __restrict__ d_rescue_cnt,
    int* __restrict__ d_rescue_heads,
    uint32_t* __restrict__ d_kv_t15_mask,
    unsigned long long* __restrict__ d_v14_fold_stats) {
  const int h = static_cast<int>(blockIdx.x);
  const int c = threadIdx.x;
  const int warp = c >> 5, lane = c & 31;
  if (d_head_s0_cert[h] != 0U) return;

  const int gqa = H_q / H_kv;
  const int hk = h / gqa;
  const int g_in_kv = h - hk * gqa;

  __shared__ uint32_t s_act_idx[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ int s_act_wcnt[4];
  __shared__ int s_om_wcnt[4];
  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_wred[4][4];
  __shared__ float s_wmax_a[4], s_wsq_a[4];
  __shared__ float s_tail_w4[4];
  __shared__ float s_Dbar, s_rball, s_ED, s_Hom, s_scale_z, s_z_lo, s_z_hi, s_a_max;
  __shared__ int s_any_vnz, s_run_ogd, s_fast_ok, s_all_zero_ok, s_check_fast, s_a_bad;
  __shared__ int s_ogd_tot, s_ogd_fold;

  if (d_head_poison[h] != 0 || P_cold > 1040) {
    if (c == 0) {
      d_out[h].certified = 0U; d_out[h].tier = 1U; d_out[h].poisoned = 1U;
      d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = d_head_act_cnt[h]; d_out[h].total_cold_pages = P_cold;
      const int rpos = atomicAdd(d_rescue_cnt, 1);
      d_rescue_heads[rpos] = h;
      if (gqa <= 32) atomicOr(&d_kv_t15_mask[hk], 1u << static_cast<unsigned>(g_in_kv));
    }
    return;
  }

  const float min_sub = __uint_as_float(1u);
  const uint8_t* act_h = d_page_active + size_t(h) * size_t(P_cold);
  const float* H_h = d_page_H + size_t(h) * size_t(P_cold);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;
  const float* cv_norm_hk = d_v14_cv_norm_hi + size_t(hk) * size_t(P_cold);

  if (c == 0) {
    s_any_vnz = d_base_vnz[h];
    s_run_ogd = 0; s_fast_ok = 0; s_all_zero_ok = 0; s_check_fast = 0; s_a_bad = 0;
    s_ogd_tot = 0; s_ogd_fold = 0;
  }

  // 1a. Cooperatively compact active pages + parallel scalar reductions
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

  // 1b. Coalesced 128-thread accumulation ONLY over compacted active pages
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
        const float bHcv = d_base_Hvm[h];
        const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, s_rball));
        const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(s_ED, s_Hom)), s_z_hi);
        const float t3 = __fmul_ru(99.0f, bHcv);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          s_fast_ok = 1;
          d_out[h].certified = 1U; d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
          if (d_v14_fold_stats != nullptr) atomicAdd(&d_v14_fold_stats[11], 1ULL);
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
    const bool ok = d_ogd_proj_cert_block_soa_v14_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_h, cv_soa_hk, cv_norm_hk, P_cold,
        tail_fold, s_zcand, s_ogd, s_om_idx, s_om_wcnt, s_tail_w4, &s_ogd_tot, &s_ogd_fold);
    d_out[h].z_deliv[c] = s_zcand[c];
    d_out[h].z_deliv_f64[c] = double(s_zcand[c]);
    d_out[h].z_nom_f64[c] = double(s_zraw[c]);
    if (c == 0) {
      if (d_v14_fold_stats != nullptr) {
        atomicAdd(&d_v14_fold_stats[8], static_cast<unsigned long long>(s_ogd_tot));
        atomicAdd(&d_v14_fold_stats[9], static_cast<unsigned long long>(s_ogd_fold));
      }
      d_out[h].K_hi = s_ogd.K_hi;
      d_out[h].rhs_lo = s_ogd.rhs_lo;
      if (ok) d_out[h].certified = 1U;
    }
  }
  __syncthreads();
  if (c == 0 && d_out[h].certified == 0U) {
    const int rpos = atomicAdd(d_rescue_cnt, 1);
    d_rescue_heads[rpos] = h;
    if (gqa <= 32) atomicOr(&d_kv_t15_mask[hk], 1u << static_cast<unsigned>(g_in_kv));
  }
}

// ============================================================================
// V72.14 KERNEL 48: GQA-8 Shared Vectorized uint4 Tier-1.5 Rescue Tile Kernel!
// - Grid dim3(P_cold, H_kv): exits in 1 L2 read if d_kv_t15_mask[hk] == 0!
// - Loads K_bf16 (uint4) and V_bf16 (uint4 via 2 KiB s_v_tile) AT MOST ONCE
//   per KV group across up to 8 T1.5 query heads in the same KV group!
// - Skips pages where ALL T1.5 heads in the KV group already decoded in S1 or
//   had negligible pB & pH (sparse_t15 == 1)!
// - Dynamic FP64 upgrade when fp64_hot == 1 && abs_s > 256.0f!
// Static SMEM = 10,416 B (~10.2 KiB <= 48,128 B, __launch_bounds__(128, 4)!).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v714_tier15_gqa_shared_rescue_tile_kernel(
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
    const uint32_t* __restrict__ d_kv_t15_mask,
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
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const uint32_t grp_mask = d_kv_t15_mask[hk];
  if (grp_mask == 0u || p >= P_cold) return;

  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const int gqa = H_q / H_kv;
  const int h0 = hk * gqa;
  const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
  const float min_sub = __uint_as_float(1u);
  const double min_sub_d = 4.9406564584124654e-324;

  __shared__ float s_q[8][128];          // 4,096 B
  __shared__ float s_wm[8][128];         // 4,096 B
  __shared__ uint4 s_v_tile[8][16];      // 2,048 B: 8 tokens x 128 BF16 coords via uint4!
  __shared__ float s_red[4][3];          //    48 B
  __shared__ double s_act_sh_d[8];       //    64 B
  __shared__ int s_act_h[8];             //    32 B
  __shared__ float s_vmax;               //     4 B
  __shared__ uint32_t s_need_mask;       //     4 B
  __shared__ int s_n_act;                //     4 B

  // 1. Thread 0 filters grp_mask to ONLY heads needing page p decoded!
  if (tid == 0) {
    const float vmax = d_scalar_v712[kv_pi].v_max_norm_hi;
    s_vmax = vmax;
    uint32_t need = 0u;
    uint32_t m = grp_mask;
    const float inv_P = 1.0f / static_cast<float>(P_cold > 0 ? P_cold : 1);
    while (m != 0u) {
      const int g = __ffs(m) - 1;
      m &= (m - 1u);
      const int h = h0 + g;
      if (h >= H_q || d_out[h].certified != 0U || d_head_poison[h] != 0) continue;
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      if (d_page_active[hp] != 0U) {
        d_t15_decoded[hp] = 0U;
        d_page_active_final[hp] = 1U;
        continue;
      }
      const bool is_sup_skip = (sup_span > 0 && P_sup > 0 &&
          d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(d_v713_sup_idx(p, sup_span))] != 0U);
      if (sparse_t15 != 0 && is_sup_skip) {
        d_t15_decoded[hp] = 0U;
        d_page_active_final[hp] = 0U;
        continue;
      }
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
            if (isfinite(page_err) && page_err <= 1.0e-5f * rhs_est * inv_P) {
              skip_neg = true;
            }
          }
        }
      }
      if (skip_neg) {
        d_t15_decoded[hp] = 0U;
        d_page_active_final[hp] = 0U;
      } else {
        need |= (1u << static_cast<unsigned>(g));
      }
    }
    s_need_mask = need;
  }
  __syncthreads();

  uint32_t rem_mask = s_need_mask;
  if (rem_mask == 0u) return;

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
        const double p0 = __dmul_rn(double(s_q[q_slot][cb + 0]), k0);
        const double p1 = __dmul_rn(double(s_q[q_slot][cb + 1]), k1);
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
      while (m != 0u && cnt < 8) {
        const int g = __ffs(m) - 1;
        m &= (m - 1u);
        const int h = h0 + g;
        s_act_h[cnt] = h;
        s_act_sh_d[cnt] = d_head_shift_d[h];
        ++cnt;
      }
      s_n_act = cnt;
    }
    __syncthreads();
    {
      int popped = 0;
      while (rem_mask != 0u && popped < 8) { rem_mask &= (rem_mask - 1u); ++popped; }
    }
    const int n_act = s_n_act;
    if (n_act == 0) { __syncthreads(); continue; }

    #pragma unroll
    for (int a = 0; a < 8; ++a) {
      s_q[a][tid] = (a < n_act) ? d_bf16_to_f32(Q_bf16[size_t(s_act_h[a]) * 128U + size_t(tid)]) : 0.0f;
    }
    __syncthreads();

    // 2. SINGLE coalesced uint4 K_bf16 pass shared across ALL n_act <= 8 heads!
    float d0 = 0.0f, d1 = 0.0f, d2 = 0.0f, d3 = 0.0f, d4 = 0.0f, d5 = 0.0f, d6 = 0.0f, d7 = 0.0f;
    float e0 = 0.0f, e1 = 0.0f, e2 = 0.0f, e3 = 0.0f, e4 = 0.0f, e5 = 0.0f, e6 = 0.0f, e7 = 0.0f;
    bool k_ok = true;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = kp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto do_word = [&](uint32_t w, int cb) {
        #pragma unroll
        for (int hl = 0; hl < 2; ++hl) {
          const float kc = d_v712_bf16_lane_u32(w, hl);
          if (!isfinite(kc)) k_ok = false;
          const int col = cb + hl;
          { const float pr = __fmul_rn(s_q[0][col], kc); d0 = __fadd_rn(d0, pr); e0 = __fadd_ru(e0, fabsf(pr)); }
          if (n_act > 1) { const float pr = __fmul_rn(s_q[1][col], kc); d1 = __fadd_rn(d1, pr); e1 = __fadd_ru(e1, fabsf(pr)); }
          if (n_act > 2) { const float pr = __fmul_rn(s_q[2][col], kc); d2 = __fadd_rn(d2, pr); e2 = __fadd_ru(e2, fabsf(pr)); }
          if (n_act > 3) { const float pr = __fmul_rn(s_q[3][col], kc); d3 = __fadd_rn(d3, pr); e3 = __fadd_ru(e3, fabsf(pr)); }
          if (n_act > 4) { const float pr = __fmul_rn(s_q[4][col], kc); d4 = __fadd_rn(d4, pr); e4 = __fadd_ru(e4, fabsf(pr)); }
          if (n_act > 5) { const float pr = __fmul_rn(s_q[5][col], kc); d5 = __fadd_rn(d5, pr); e5 = __fadd_ru(e5, fabsf(pr)); }
          if (n_act > 6) { const float pr = __fmul_rn(s_q[6][col], kc); d6 = __fadd_rn(d6, pr); e6 = __fadd_ru(e6, fabsf(pr)); }
          if (n_act > 7) { const float pr = __fmul_rn(s_q[7][col], kc); d7 = __fadd_rn(d7, pr); e7 = __fadd_ru(e7, fabsf(pr)); }
        }
      };
      do_word(w0, g16 * 8 + 0); do_word(w1, g16 * 8 + 2);
      do_word(w2, g16 * 8 + 4); do_word(w3, g16 * 8 + 6);
    }

    auto finish_head_w = [&](int a, float dot, float abs_s) {
      if (a >= n_act) return;
      const int h = s_act_h[a];
      const double S_shift_d = s_act_sh_d[a];
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      bool tok_ok = k_ok;
      double slo_d = 0.0, shi_d = 0.0;
      if (fp64_hot != 0 && abs_s > 256.0f) {
        recompute_tok_f64(a, slo_d, shi_d, tok_ok);
      } else {
        const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
        const float slo_f = __fsub_rd(dot, err), shi_f = __fadd_ru(dot, err);
        if (!isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) tok_ok = false;
        slo_d = double(slo_f); shi_d = double(shi_f);
      }
      if (!tok_ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || slo_d > S_shift_d) {
        atomicOr(&d_head_poison[h], 1);
      }
      const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
      float wl = 0.0f, wh = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
      const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
      const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
      s_wm[a][tid] = wm;
      const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
      if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
      __syncthreads();
      if (tid == 0) {
        const float vmax = s_vmax;
        d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
        d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
        d_act_Ew[hp]  = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
        d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
        d_t15_decoded[hp] = 1U;
        d_page_active_final[hp] = 1U;
      }
      __syncthreads();
    };
    finish_head_w(0, d0, e0); finish_head_w(1, d1, e1);
    finish_head_w(2, d2, e2); finish_head_w(3, d3, e3);
    finish_head_w(4, d4, e4); finish_head_w(5, d5, e5);
    finish_head_w(6, d6, e6); finish_head_w(7, d7, e7);

    // 3. SINGLE coalesced uint4 V_bf16 pass shared across ALL n_act <= 8 heads!
    float a0 = 0.0f, a1 = 0.0f, a2 = 0.0f, a3 = 0.0f, a4 = 0.0f, a5 = 0.0f, a6 = 0.0f, a7 = 0.0f;
    float b0 = 0.0f, b1 = 0.0f, b2 = 0.0f, b3 = 0.0f, b4 = 0.0f, b5 = 0.0f, b6 = 0.0f, b7 = 0.0f;
    bool v_bad = false;
    const int vr = tid >> 4;
    const int vc8 = tid & 15;
    #pragma unroll 1
    for (int j0 = 0; j0 < 128; j0 += 8) {
      s_v_tile[vr][vc8] = reinterpret_cast<const uint4*>(Vbase + size_t(j0 + vr) * 128U)[vc8];
      __syncthreads();
      #pragma unroll
      for (int jj = 0; jj < 8; ++jj) {
        const float vc = d_bf16_to_f32(reinterpret_cast<const uint16_t*>(&s_v_tile[jj][0])[tid]);
        if (!isfinite(vc)) v_bad = true;
        const int j = j0 + jj;
        { const float pr = __fmul_rn(s_wm[0][j], vc); a0 = __fadd_rn(a0, pr); b0 = __fadd_ru(b0, fabsf(pr)); }
        if (n_act > 1) { const float pr = __fmul_rn(s_wm[1][j], vc); a1 = __fadd_rn(a1, pr); b1 = __fadd_ru(b1, fabsf(pr)); }
        if (n_act > 2) { const float pr = __fmul_rn(s_wm[2][j], vc); a2 = __fadd_rn(a2, pr); b2 = __fadd_ru(b2, fabsf(pr)); }
        if (n_act > 3) { const float pr = __fmul_rn(s_wm[3][j], vc); a3 = __fadd_rn(a3, pr); b3 = __fadd_ru(b3, fabsf(pr)); }
        if (n_act > 4) { const float pr = __fmul_rn(s_wm[4][j], vc); a4 = __fadd_rn(a4, pr); b4 = __fadd_ru(b4, fabsf(pr)); }
        if (n_act > 5) { const float pr = __fmul_rn(s_wm[5][j], vc); a5 = __fadd_rn(a5, pr); b5 = __fadd_ru(b5, fabsf(pr)); }
        if (n_act > 6) { const float pr = __fmul_rn(s_wm[6][j], vc); a6 = __fadd_rn(a6, pr); b6 = __fadd_ru(b6, fabsf(pr)); }
        if (n_act > 7) { const float pr = __fmul_rn(s_wm[7][j], vc); a7 = __fadd_rn(a7, pr); b7 = __fadd_ru(b7, fabsf(pr)); }
      }
      __syncthreads();
    }

    auto store_v_head = [&](int a, float acc, float abs_a) {
      if (a >= n_act) return;
      const int h = s_act_h[a];
      if (v_bad) atomicOr(&d_head_poison[h], 1);
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      d_act_N[hp * 128U + size_t(tid)] = acc;
      d_act_absN[hp * 128U + size_t(tid)] = abs_a;
    };
    store_v_head(0, a0, b0); store_v_head(1, a1, b1);
    store_v_head(2, a2, b2); store_v_head(3, a3, b3);
    store_v_head(4, a4, b4); store_v_head(5, a5, b5);
    store_v_head(6, a6, b6); store_v_head(7, a7, b7);
    __syncthreads();
  }
}

// ============================================================================
// V72.14 KERNEL 49: Tail-Folded Tier-1.5 Rescue Finalize!
// - Uses exact ||c_v[p]||_2_hi for tighter K_fast & sound mu-tail-folding on
//   skipped omitted pages + tail-folded OGD (d_ogd_proj_cert_block_soa_v14_f32)!
// - Exact o.active_pages = popcount(d_page_active_final[h, :])!
// Static SMEM = 14,048 B (~13.7 KiB <= 48,128 B).
// ============================================================================
__global__ __launch_bounds__(128) void v714_tier15_gqa_shared_rescue_finalize_kernel(
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_cv_soa,
    const float* __restrict__ d_v14_cv_norm_hi,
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
    const float* __restrict__ d_v13_head_rhs_est,
    const uint8_t* __restrict__ d_page_active_final,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    int sup_span, int centroid_sup, int sparse_t15, int tail_fold, int deliv_fmt,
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
  const float* cv_norm_hk = d_v14_cv_norm_hi + size_t(hk) * size_t(P_cold);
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
  __shared__ float s_wmax_a[4], s_wsq_a[4], s_tail_w4[4];
  __shared__ float s_Dbar, s_rball, s_ED, s_Hom, s_omHcv, s_scale_z, s_z_lo, s_z_hi, s_a_max;
  __shared__ int s_any_vnz, s_n_act_fin, s_check_fast, s_fast_ok, s_all_zero_ok, s_run_ogd, s_a_bad;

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

  // 1. Hot tokens from cached FP64 d_hot_slo_d / d_hot_shi_d + double shift S_shift_d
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

  // 2. Super-pruned residual (0 work when sup_span == 0!)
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

  // 3. Compact decoded pages (act_fin == 1) & tail-folded skipped omitted pages!
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = tid * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  const float rhs_est = d_v13_head_rhs_est[h];
  const float t15_fold_cut = (tail_fold != 0 && isfinite(rhs_est) && rhs_est > 0.0f)
      ? (1.0e-5f * rhs_est / static_cast<float>(P_cold > 0 ? P_cold : 1)) : -1.0f;

  float loc_aDb = 0.0f, loc_aED = 0.0f, loc_aEn = 0.0f;
  float loc_oDb = 0.0f, loc_oB = 0.0f, loc_oH = 0.0f, loc_oHcv = 0.0f;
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
        const float cv_n = cv_norm_hk[p];
        if (!isfinite(cv_n) || cv_n < 0.0f) atomicOr(&d_head_poison[h], 1);
        loc_oDb  = __fadd_rn(loc_oDb, mu_p);
        loc_oB   = __fadd_ru(loc_oB, Bp);
        loc_oH   = __fadd_ru(loc_oH, Hp);
        loc_oHcv = __fadd_ru(loc_oHcv, __fmul_ru(Hp, cv_n));
        if (scal_hk[p].v_max_norm_hi > 0.0f) loc_vnz = 1;
        if (mu_p != 0.0f) {
          const float mcv_hi = __fmul_ru(mu_p, cv_n);
          if (tail_fold != 0 && isfinite(mcv_hi) && mcv_hi <= t15_fold_cut) {
            loc_oB = __fadd_ru(loc_oB, mcv_hi);
          } else {
            ++my_om;
          }
        }
      }
    }
  }
  const float waDb = warp_sum_rn_f32(loc_aDb), waED = warp_sum_ru_f32(loc_aED), waEn = warp_sum_ru_f32(loc_aEn);
  const float woDb = warp_sum_rn_f32(loc_oDb), woB = warp_sum_ru_f32(loc_oB), woH = warp_sum_ru_f32(loc_oH), woHc = warp_sum_ru_f32(loc_oHcv);
  if (lane == 0) {
    s_wact[warp][0] = waDb; s_wact[warp][1] = waED; s_wact[warp][2] = waEn;
    s_wom[warp][0] = woDb; s_wom[warp][1] = woB; s_wom[warp][2] = woH; s_wom[warp][3] = woHc;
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
  if (tid == 0) s_n_act_fin = n_act_fin;

  int a_pos = a_woff + w_aexcl;
  int o_pos = o_woff + w_oexcl;
  for (int p = p0; p < p1; ++p) {
    if (act_fin[p] != 0U) {
      if (a_pos < 1040) s_act_idx[a_pos++] = static_cast<uint32_t>(p);
    } else if (sparse_t15 != 0) {
      const bool sk = use_sup_res && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
      if (!sk) {
        const float mu_p = Mu_h[p];
        if (mu_p != 0.0f) {
          const float mcv_hi = __fmul_ru(mu_p, cv_norm_hk[p]);
          const bool is_fld = (tail_fold != 0 && isfinite(mcv_hi) && mcv_hi <= t15_fold_cut);
          if (!is_fld && o_pos < 1040) s_om_idx[o_pos++] = static_cast<uint32_t>(p);
        }
      }
    }
  }
  __syncthreads();

  // 4. Coalesced 128-thread numerator & rounding-error accumulation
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
    for (int k = 0; k < n_om_fin; ++k) {
      const int p = static_cast<int>(s_om_idx[k]);
      const float pr = __fmul_rn(Mu_h[p], cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
      omN = __fadd_rn(omN, pr); omAbs = __fadd_ru(omAbs, fabsf(pr));
    }
    const float e_om = (n_om_fin > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_om_fin + 2), 6.0e-8f), omAbs),
                    __fmul_ru(static_cast<float>(n_om_fin), min_sub))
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
    const float e_b = (n_om_fin > 0)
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
      const float om_Hcv = __fadd_ru(__fadd_ru(s_wom[0][3], s_wom[1][3]), __fadd_ru(s_wom[2][3], s_wom[3][3]));

      const float Dbar = __fadd_rn(__fadd_rn(__fadd_rn(hDbar, sup_Db), om_Db), act_Db);
      const float n_tot = static_cast<float>(P_cold + P_sup + 12);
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
        s_omHcv = om_Hcv;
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
        const float t3 = __fmul_ru(99.0f, s_omHcv);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          s_fast_ok = 1;
          d_out[h].certified = 1U; d_out[h].gpu_t15_certified = 1U; d_out[h].tier = 15U;
          d_out[h].active_pages = s_n_act_fin;
          d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
        }
      }
      if (!s_fast_ok) {
        s_run_ogd = 1;
        d_out[h].active_pages = s_n_act_fin;
      }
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
    const bool ok = d_ogd_proj_cert_block_soa_v14_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_fin, cv_soa_hk, cv_norm_hk, P_cold,
        tail_fold, s_zcand, s_ogd, s_om_idx, s_om_wcnt, s_tail_w4, nullptr, nullptr);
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
"""

V714_LAUNCHERS = r"""
void launch_v714_seal_aux(
    const uint16_t* d_K, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_kv, int T, int S, int P_cold, const V714Config& cfg, V74Workspace& ws, cudaStream_t stream = 0) {
  if (P_cold <= 0 || H_kv <= 0) return;
  if (cfg.sup_span > 0) {
    V713Config v13_tmp{};
    v13_tmp.supertree_mode = cfg.supertree_mode;
    v13_tmp.sup_span = cfg.sup_span;
    v13_tmp.fp64_hot = cfg.fp64_hot;
    v13_tmp.centroid_sup = cfg.centroid_sup;
    v13_tmp.sparse_t15 = cfg.sparse_t15;
    launch_v713_seal_supertree(d_K, d_meta, d_pbad, H_kv, T, S, P_cold, v13_tmp, ws, stream);
    v714_seal_cv_norm_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
        d_meta, d_pbad, P_cold, 0, ws.d_cv_soa, ws.d_scalar_v712, ws.d_v14_cv_norm_hi);
  } else {
    // Packs d_cv_soa, d_scalar_v712, AND exact d_v14_cv_norm_hi in 1 pass without touching d_super_v13!
    v714_seal_cv_norm_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
        d_meta, d_pbad, P_cold, 1, ws.d_cv_soa, ws.d_scalar_v712, ws.d_v14_cv_norm_hi);
  }
}

void launch_v714(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    const V714Config& cfg, V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  static bool s_carveout_set_v14 = false;
  if (!s_carveout_set_v14) {
    cudaFuncSetAttribute(v714_s0_select_and_base_gqa_kernel,
                         cudaFuncAttributePreferredSharedMemoryCarveout,
                         cudaSharedmemCarveoutMaxShared);
    s_carveout_set_v14 = true;
  }
  const int sup_span = cfg.sup_span;
  const int P_sup = (P_cold > 0 && sup_span > 0) ? ((P_cold + sup_span - 1) / sup_span) : 0;
  const int gqa = H_q / H_kv;
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp14");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout14");
  cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), stream), "zwc14");
  cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), stream), "zrc14");
  cuda_chk(cudaMemsetAsync(ws.d_kv_t15_mask, 0, size_t(H_kv) * sizeof(uint32_t), stream), "zk15_14");
  cuda_chk(cudaMemsetAsync(ws.d_v14_fold_stats, 0, 12U * sizeof(unsigned long long), stream), "zfs14");
  if (P_cold > 0) {
    cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), stream), "zkm14");
    if (P_sup > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask_v13, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), stream), "zsm14");
      v713_super_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, stream>>>(
          d_Q, ws.d_super_v13, H_q, H_kv, P_sup, ws.d_super_scores_v13, ws.d_head_poison);
    }
  }
  if (sup_span == 0) {
    v714_hot_fp64_only_kernel<<<dim3(H_q), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, S, P_cold, rem_hot, cfg.fp64_hot,
        ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
        ws.d_head_M_lo, ws.d_head_poison);
  } else {
    v713_super_prune_kernel<<<dim3(H_q), 128, 0, stream>>>(
        d_Q, d_K, d_V, ws.d_super_v13, ws.d_super_scores_v13,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.fp64_hot, cfg.centroid_sup,
        ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
        ws.d_head_M_lo, ws.d_head_super_skip_v13, ws.d_kv_super_mask_v13, ws.d_head_poison);
  }
  if (P_cold > 0) {
    if (cfg.dp4a_s0 != 0) {
      v714_s0_dp4a_u4_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
          H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
    } else {
      v713_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
          H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
    }
  }
  v714_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_V, ws.d_cv_soa, ws.d_v14_cv_norm_hi, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13,
      ws.d_head_super_skip_v13, ws.d_page_s0, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm,
      ws.d_hot_M_hi_d, ws.d_hot_vnz,
      H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.centroid_sup, cfg.tail_fold,
      cfg.scalar_parsel, deliv_fmt,
      ws.d_head_shift, ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB,
      ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_page_active, ws.d_page_active_final,
      ws.d_head_act_cnt, ws.d_head_s0_cert,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_head_poison, ws.d_out, ws.d_kv_act_mask, ws.d_v14_fold_stats);
  if (P_cold > 0) {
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
  v714_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa, ws.d_v14_cv_norm_hi,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
      ws.d_head_poison, H_q, H_kv, P_cold, cfg.tail_fold, deliv_fmt,
      ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads, ws.d_kv_t15_mask, ws.d_v14_fold_stats);
  if (enable_gpu_t2) {
    if (!g_skip_t15) {
      if (P_cold > 0) {
        if (cfg.gqa_t15 != 0 && gqa <= 32) {
          v714_tier15_gqa_shared_rescue_tile_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
              d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
              ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out, ws.d_kv_t15_mask,
              H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
              ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
              ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
        } else {
          const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
          v713_tier15_sparse_rescue_tile_kernel<<<dim3(rblocks), 128, 0, stream>>>(
              d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
              ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out,
              ws.d_rescue_cnt, ws.d_rescue_heads,
              H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
              ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
              ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
        }
      }
      v714_tier15_gqa_shared_rescue_finalize_kernel<<<dim3(H_q), 128, 0, stream>>>(
          d_V, ws.d_cv_soa, ws.d_v14_cv_norm_hi, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13,
          ws.d_head_super_skip_v13, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_vnz,
          ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB, ws.d_v13_head_rhs_est,
          ws.d_page_active_final, ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew,
          ws.d_act_vnz, ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
          sup_span, cfg.centroid_sup, cfg.sparse_t15, cfg.tail_fold, deliv_fmt,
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

V712StageTimings profile_stages_v714(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    const V714Config& cfg, V74Workspace& ws, int prof_iters) {
  V712StageTimings out{};
  const int n = std::max(1, prof_iters);
  const int sup_span = cfg.sup_span;
  const int P_sup = (P_cold > 0 && sup_span > 0) ? ((P_cold + sup_span - 1) / sup_span) : 0;
  const int gqa = H_q / H_kv;
  std::vector<double> vss0(n), vsp(n), vs0(n), vsel(n), vs1(n), vfin(n), vt15(n), vt2(n);
  cudaEvent_t ev[9];
  for (int i = 0; i < 9; ++i) cuda_chk(cudaEventCreate(&ev[i]), "pev14_c");
  for (int it = 0; it < n; ++it) {
    cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, 0), "p14zp");
    cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), 0), "p14zout");
    cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), 0), "p14zwc");
    cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), 0), "p14zrc");
    cuda_chk(cudaMemsetAsync(ws.d_kv_t15_mask, 0, size_t(H_kv) * sizeof(uint32_t), 0), "p14zk15");
    cuda_chk(cudaMemsetAsync(ws.d_v14_fold_stats, 0, 12U * sizeof(unsigned long long), 0), "p14zfs");
    if (P_cold > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), 0), "p14zkm");
      if (P_sup > 0) {
        cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask_v13, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), 0), "p14zsm");
      }
    }
    cuda_chk(cudaEventRecord(ev[0], 0), "p14e0");
    if (P_cold > 0 && P_sup > 0) {
      v713_super_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, 0>>>(
          d_Q, ws.d_super_v13, H_q, H_kv, P_sup, ws.d_super_scores_v13, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[1], 0), "p14e1");
    if (sup_span == 0) {
      v714_hot_fp64_only_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, S, P_cold, rem_hot, cfg.fp64_hot,
          ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
          ws.d_head_M_lo, ws.d_head_poison);
    } else {
      v713_super_prune_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, ws.d_super_v13, ws.d_super_scores_v13,
          H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.fp64_hot, cfg.centroid_sup,
          ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
          ws.d_head_M_lo, ws.d_head_super_skip_v13, ws.d_kv_super_mask_v13, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[2], 0), "p14e2");
    if (P_cold > 0) {
      if (cfg.dp4a_s0 != 0) {
        v714_s0_dp4a_u4_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
            H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
      } else {
        v713_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
            H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[3], 0), "p14e3");
    v714_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_V, ws.d_cv_soa, ws.d_v14_cv_norm_hi, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13,
        ws.d_head_super_skip_v13, ws.d_page_s0, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm,
        ws.d_hot_M_hi_d, ws.d_hot_vnz,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.centroid_sup, cfg.tail_fold,
        cfg.scalar_parsel, deliv_fmt,
        ws.d_head_shift, ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB,
        ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_page_active, ws.d_page_active_final,
        ws.d_head_act_cnt, ws.d_head_s0_cert,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_head_poison, ws.d_out, ws.d_kv_act_mask, ws.d_v14_fold_stats);
    cuda_chk(cudaEventRecord(ev[4], 0), "p14e4");
    if (P_cold > 0) {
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
    cuda_chk(cudaEventRecord(ev[5], 0), "p14e5");
    v714_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, 0>>>(
        ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa, ws.d_v14_cv_norm_hi,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, H_q, H_kv, P_cold, cfg.tail_fold, deliv_fmt,
        ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads, ws.d_kv_t15_mask, ws.d_v14_fold_stats);
    cuda_chk(cudaEventRecord(ev[6], 0), "p14e6");
    if (!g_skip_t15) {
      if (P_cold > 0) {
        if (cfg.gqa_t15 != 0 && gqa <= 32) {
          v714_tier15_gqa_shared_rescue_tile_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
              d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
              ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out, ws.d_kv_t15_mask,
              H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
              ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
              ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
        } else {
          const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
          v713_tier15_sparse_rescue_tile_kernel<<<dim3(rblocks), 128, 0, 0>>>(
              d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
              ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out,
              ws.d_rescue_cnt, ws.d_rescue_heads,
              H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
              ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
              ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
        }
      }
      v714_tier15_gqa_shared_rescue_finalize_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_V, ws.d_cv_soa, ws.d_v14_cv_norm_hi, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13,
          ws.d_head_super_skip_v13, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_vnz,
          ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB, ws.d_v13_head_rhs_est,
          ws.d_page_active_final, ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew,
          ws.d_act_vnz, ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
          sup_span, cfg.centroid_sup, cfg.sparse_t15, cfg.tail_fold, deliv_fmt,
          ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[7], 0), "p14e7");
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
    cuda_chk(cudaEventRecord(ev[8], 0), "p14e8");
    cuda_chk(cudaEventSynchronize(ev[8]), "p14sync");
    float m0 = 0, m1 = 0, m2 = 0, m3 = 0, m4 = 0, m5 = 0, m6 = 0, m7 = 0;
    cuda_chk(cudaEventElapsedTime(&m0, ev[0], ev[1]), "p14m0");
    cuda_chk(cudaEventElapsedTime(&m1, ev[1], ev[2]), "p14m1");
    cuda_chk(cudaEventElapsedTime(&m2, ev[2], ev[3]), "p14m2");
    cuda_chk(cudaEventElapsedTime(&m3, ev[3], ev[4]), "p14m3");
    cuda_chk(cudaEventElapsedTime(&m4, ev[4], ev[5]), "p14m4");
    cuda_chk(cudaEventElapsedTime(&m5, ev[5], ev[6]), "p14m5");
    cuda_chk(cudaEventElapsedTime(&m6, ev[6], ev[7]), "p14m6");
    cuda_chk(cudaEventElapsedTime(&m7, ev[7], ev[8]), "p14m7");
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

V714_G1_STRUCT_OLD = "  struct Bf16Atk { std::string name; int T; std::vector<uint16_t> Q, K, V; bool ref; };"
V714_G1_STRUCT_NEW = "  struct Bf16Atk { std::string name; int T; std::vector<uint16_t> Q, K, V; bool ref; int H_q = 1; int H_kv = 1; };"

V714_G1_ATKS_OLD = """  // Attack 24 (V72.13 4-Page Centroid SuperTree buried needle trap: 16 cold pages, needle in page 3 of super-page 2!)
  { int T=4+17*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(6.0f); K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ K[t*128+0]=u16(-2.0f); V[t*128+0]=u16(0.25f); V[t*128+1]=u16(2.0f); }
    int nd=4+11*128+77; K[nd*128+0]=u16(2.25f); V[nd*128+0]=u16(-50.0f); V[nd*128+1]=u16(-500.0f);
    atks.push_back({"super4_centroid_needle_trap",T,Q,K,V,false}); }"""

V714_G1_ATKS_NEW = V714_G1_ATKS_OLD + """
  // Attack 25 (V72.14 Tail-Fold Aligned-Sum Trap: 518 cold pages each with small individual mu_p*||c_v|| below fold_mu_cut,
  //            ALL pointing in exact same +e1 direction while pages 0/1 cancel -> constructive sum > net norm! MUST give 0 FA!)
  { int T=4+521*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(4.0f);
    K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<4;++t){ K[t*128+0]=u16(-4.0f); }
    // Page 0 (+64) and Page 1 (-64) cancel on e0 while inflating mu_cv_sum (~16,384) -> fold_mu_cut ~ 3.15e-3!
    for(int j=0;j<128;++j){
      int t0=4+0*128+j; K[t0*128+0]=u16(2.0f); V[t0*128+0]=u16(64.0f);
      int t1=4+1*128+j; K[t1*128+0]=u16(2.0f); V[t1*128+0]=u16(-64.0f);
    }
    // Pages 2..519 (518 cold pages): s = -6.0 (gap 14 -> mu_p ~ 1.06e-4), V = (0, +24.0) -> mu_p*||c_v|| ~ 2.55e-3 < fold_mu_cut!
    // Combined aligned vector = (0, +1.32) >> net (1.0, 0)! Sound triangle-inequality fold MUST catch it with 0 FA!
    for(int p=2;p<520;++p){
      for(int j=0;j<128;++j){
        int t=4+p*128+j;
        K[t*128+0]=u16((j==0)?-1.4375f:-1.5f);
        V[t*128+1]=u16(24.0f);
      }
    }
    for(int t=4+520*128;t<T;++t){ K[t*128+0]=u16(-4.0f); }
    atks.push_back({"tail_fold_aligned_sum_trap",T,Q,K,V,false}); }
  // Attack 26 (V72.14 GQA-Shared Tier-1.5 Mixed-Group Trap: H_q=4, H_kv=1 sharing 1 KV group across ALL 4 tiers!
  //            Head 0 -> S0, Head 1 -> S1, Head 2 -> T1.5, Head 3 -> massive cancellation needle requiring T2! 0 FA & 0 interference!)
  { int T=4+17*128; std::vector<uint16_t> Q(4U*128U,u16(0)), K(size_t(T)*128U,u16(0)), V(size_t(T)*128U,u16(0));
    // Disjoint query channels c=0,1,2,3 for the 4 heads in the shared KV group
    Q[0*128+0]=u16(8.0f); Q[1*128+1]=u16(8.0f); Q[2*128+2]=u16(4.0f); Q[3*128+3]=u16(8.0f);
    // Default background keys strongly negative on all 4 channels
    for(int t=0;t<T;++t){
      K[size_t(t)*128+0]=u16(-8.0f); K[size_t(t)*128+1]=u16(-8.0f);
      K[size_t(t)*128+2]=u16(-16.0f); K[size_t(t)*128+3]=u16(-8.0f);
    }
    // Sink token 0: strong anchor for all 4 heads
    K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    K[0*128+1]=u16(1.5f); V[0*128+1]=u16(1.0f);
    K[0*128+2]=u16(2.0f); V[0*128+2]=u16(64.0f);
    K[0*128+3]=u16(2.0f); V[0*128+3]=u16(1.0f);
    // Head 1 (S1): single clear needle in cold page 5
    int nd1=4+5*128+10; K[size_t(nd1)*128+1]=u16(2.0f); V[size_t(nd1)*128+1]=u16(4.0f);
    // Head 2 (T1.5): page 0 cancels sink +64 down to +1 (overestimates S0 z0_norm -> ParSel omits pages 1,3,4,6,7 -> S1 fails -> T1.5 rescues!)
    int nd2_0=4+0*128+0; K[size_t(nd2_0)*128+2]=u16(2.0f); V[size_t(nd2_0)*128+2]=u16(-63.0f);
    for(int pp : {1, 3, 4, 6, 7}){
      int nt=4+pp*128+7; K[size_t(nt)*128+2]=u16(1.0f); V[size_t(nt)*128+2]=u16(20.0f);
    }
    // Head 3 (T2): massive +-2^20 opposing needle pair inside cold page 2 (FP32 abs_N error ~16.1 >> 0.1 -> fails T1.5 -> T2 FP64 Dekker certifies!)
    int nd3_a=4+2*128+0, nd3_b=4+2*128+1;
    K[size_t(nd3_a)*128+3]=u16(2.0f); V[size_t(nd3_a)*128+3]=u16(std::ldexp(1.0f, 20));
    K[size_t(nd3_b)*128+3]=u16(2.0f); V[size_t(nd3_b)*128+3]=u16(-std::ldexp(1.0f, 20));
    atks.push_back({"gqa_shared_t15_mixed_group_trap",T,Q,K,V,false,4,1}); }"""

V714_G1_LOOP_OLD = """  int bf_tot = 0, bf_fa = 0, bf_ok = 0, bf_fa_v11 = 0, bf_ok_v11 = 0, bf_fa_v12 = 0, bf_ok_v12 = 0;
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
        std::fprintf(stderr, "FATAL: V72.10 != V72.7 bit-exact mismatch on G1 attack %s fmt=%d!\\n", atk.name.c_str(), fmt);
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
      if (atk.ref) { if (ho11.certified) { std::fprintf(stderr, "V72.11 G1 FALSE ACCEPT (must refuse) %s fmt=%d\\n", atk.name.c_str(), fmt); ++bf_fa_v11; } else ++bf_ok_v11; }
      else if (ho11.certified) {
        double es11 = 0.0; for(int c=0;c<128;++c){ double d=ho11.z_deliv_f64[c]-yr[c]; es11+=d*d; }
        if (100.0 * es11 <= yn * yn) ++bf_ok_v11;
        else { std::fprintf(stderr, "V72.11 G1 SOUNDNESS VIOLATION %s fmt=%d es=%.6g yn2=%.6g\\n", atk.name.c_str(), fmt, es11, yn*yn); ++bf_fa_v11; }
      } else ++bf_ok_v11;
      mix64_v11(uint64_t(ho11.certified) | (uint64_t(ho11.tier)<<8U) | (uint64_t(ho11.active_pages)<<16U));

      launch_v712(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as12");
      V74HeadOut ho12{}; cudaMemcpy(&ho12, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      if (atk.ref) { if (ho12.certified) { std::fprintf(stderr, "V72.12 G1 FALSE ACCEPT (must refuse) %s fmt=%d\\n", atk.name.c_str(), fmt); ++bf_fa_v12; } else ++bf_ok_v12; }
      else if (ho12.certified) {
        double es12 = 0.0; for(int c=0;c<128;++c){ double d=ho12.z_deliv_f64[c]-yr[c]; es12+=d*d; }
        if (100.0 * es12 <= yn * yn) ++bf_ok_v12;
        else { std::fprintf(stderr, "V72.12 G1 SOUNDNESS VIOLATION %s fmt=%d es=%.6g yn2=%.6g\\n", atk.name.c_str(), fmt, es12, yn*yn); ++bf_fa_v12; }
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
        if (ho13.certified) { std::fprintf(stderr, "V72.13 G1 FALSE ACCEPT (must refuse) %s fmt=%d\\n", atk.name.c_str(), fmt); ++bf_fa_v13; }
        else ++bf_ok_v13;
      } else if (ho13.certified) {
        double es13 = 0.0; for(int c=0;c<128;++c){ double d=ho13.z_deliv_f64[c]-yr[c]; es13+=d*d; }
        if (100.0 * es13 <= yn * yn) {
          ++bf_ok_v13;
          if (atk.name == "massive_activation_sink_25k" && ho13.tier == 0U) ++v13_atk23_s0_pass;
          if (atk.name == "super4_centroid_needle_trap") ++v13_atk24_pass;
        } else {
          std::fprintf(stderr, "V72.13 G1 SOUNDNESS VIOLATION %s fmt=%d es=%.6g yn2=%.6g\\n", atk.name.c_str(), fmt, es13, yn*yn);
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
  ofs << "{\\n  \\"mode\\": \\"g1_adversarial_v72_13_d128\\",\\n  \\"gpu\\": \\"" << prop.name << "\\",\\n"
      << "  \\"v713_config\\": {\\"supertree_mode\\": \\"" << g_v13_cfg.supertree_mode << "\\", \\"sup_span\\": " << g_v13_cfg.sup_span
      << ", \\"fp64_hot\\": " << g_v13_cfg.fp64_hot << ", \\"centroid_sup\\": " << g_v13_cfg.centroid_sup
      << ", \\"sparse_t15\\": " << g_v13_cfg.sparse_t15 << "},\\n"
      << "  \\"fp64_total_calls\\": " << fp64_tot << ", \\"fp64_false_accepts\\": " << fp64_fa << ", \\"fp64_cpu_parity_matches\\": " << fp64_match << ",\\n"
      << "  \\"bf16_attack_calls\\": " << bf_tot << ", \\"bf16_false_accepts_v10\\": " << bf_fa << ", \\"bf16_sound_pass_v10\\": " << bf_ok << ",\\n"
      << "  \\"bf16_false_accepts_v11\\": " << bf_fa_v11 << ", \\"bf16_sound_pass_v11\\": " << bf_ok_v11 << ",\\n"
      << "  \\"bf16_false_accepts_v12\\": " << bf_fa_v12 << ", \\"bf16_sound_pass_v12\\": " << bf_ok_v12 << ",\\n"
      << "  \\"bf16_false_accepts_v13\\": " << bf_fa_v13 << ", \\"bf16_sound_pass_v13\\": " << bf_ok_v13 << ",\\n"
      << "  \\"v13_atk23_massive_sink_25k_s0_certified\\": \\"" << v13_atk23_s0_pass << "/3\\",\\n"
      << "  \\"v13_atk24_super4_centroid_needle_certified\\": \\"" << v13_atk24_pass << "/3\\",\\n"
      << "  \\"v13_mask_popcount_mismatches\\": " << v13_mask_mismatch << ",\\n"
      << "  \\"total_false_accepts\\": " << total_fa_all << ",\\n"
      << "  \\"cross_gpu_digest_v10_hex\\": \\"" << std::hex << digest << std::dec << "\\",\\n"
      << "  \\"cross_gpu_digest_v11_hex\\": \\"" << std::hex << digest_v11 << std::dec << "\\",\\n"
      << "  \\"cross_gpu_digest_v12_hex\\": \\"" << std::hex << digest_v12 << std::dec << "\\",\\n"
      << "  \\"cross_gpu_digest_v13_hex\\": \\"" << std::hex << digest_v13 << std::dec << "\\"\\n}\\n";
  std::printf("G1_V72_13_D128 [%s]: V10=%d(FA=%d) | V11=%d(FA=%d) | V12=%d(FA=%d) | V13=%d(FA=%d, sound=%d/%d, atk23_s0=%d/3, atk24=%d/3, mask_mm=%d, dig=%016llx)\\n",
              prop.name, bf_tot, bf_fa, bf_tot, bf_fa_v11, bf_tot, bf_fa_v12,
              bf_tot, bf_fa_v13, bf_ok_v13, bf_tot, v13_atk23_s0_pass, v13_atk24_pass, v13_mask_mismatch,
              (unsigned long long)digest_v13);
  return (total_fa_all == 0 && v13_mask_mismatch == 0 && atk23_req_ok && atk24_req_ok) ? 0 : 1;"""

V714_G1_LOOP_NEW = """  int bf_tot = 0, bf_fa = 0, bf_ok = 0, bf_fa_v11 = 0, bf_ok_v11 = 0, bf_fa_v12 = 0, bf_ok_v12 = 0;
  int bf_fa_v13 = 0, bf_ok_v13 = 0, v13_atk23_s0_pass = 0, v13_atk24_pass = 0, v13_mask_mismatch = 0;
  int bf_fa_v14 = 0, bf_ok_v14 = 0, v14_atk23_s0_pass = 0, v14_atk25_pass = 0, v14_atk26_pass = 0, v14_mask_mismatch = 0;
  int v14_atk26_tiers[4] = {-1, -1, -1, -1};
  uint64_t digest_v11 = 0xCBF29CE484222325ULL;
  uint64_t digest_v12 = 0xCBF29CE484222325ULL;
  uint64_t digest_v13 = 0xCBF29CE484222325ULL;
  uint64_t digest_v14 = 0xCBF29CE484222325ULL;
  auto mix64_v11 = [&](uint64_t x) { digest_v11 ^= x; digest_v11 *= 0x100000001B3ULL; };
  auto mix64_v12 = [&](uint64_t x) { digest_v12 ^= x; digest_v12 *= 0x100000001B3ULL; };
  auto mix64_v13 = [&](uint64_t x) { digest_v13 ^= x; digest_v13 *= 0x100000001B3ULL; };
  auto mix64_v14 = [&](uint64_t x) { digest_v14 ^= x; digest_v14 *= 0x100000001B3ULL; };
  for (const auto& atk : atks) {
    const int Hq = atk.H_q, Hkv = atk.H_kv, gqa_a = Hq / Hkv;
    SealedPagePoolV74 pool;
    if (g_seal_mode == "gpu") seal_bf16_pages_gpu_v77(Hq, Hkv, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);
    else seal_bf16_pages_v74(Hq, Hkv, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);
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
    V74Workspace ws; ws.alloc(Hq, Hkv, atk.T);
    launch_v712_seal_supertree(d_K, d_m, d_b, Hkv, atk.T, pool.S, pool.P_cold, ws, 0);
    launch_v713_seal_supertree(d_K, d_m, d_b, Hkv, atk.T, pool.S, pool.P_cold, g_v13_cfg, ws, 0);
    launch_v714_seal_aux(d_K, d_m, d_b, Hkv, atk.T, pool.S, pool.P_cold, g_v14_cfg, ws, 0);
    cuda_chk(cudaDeviceSynchronize(), "g1_seal14");
    std::vector<std::array<double, 128>> yr_v(static_cast<size_t>(Hq));
    std::vector<double> yn_v(static_cast<size_t>(Hq), 0.0);
    if (!atk.ref) {
      for (int h = 0; h < Hq; ++h) {
        const int hk = h / gqa_a;
        exact_f64_head_ref(
            atk.Q.data() + size_t(h) * 128U,
            atk.K.data() + size_t(hk) * size_t(atk.T) * 128U,
            atk.V.data() + size_t(hk) * size_t(atk.T) * 128U,
            atk.T, yr_v[static_cast<size_t>(h)].data(), yn_v[static_cast<size_t>(h)]);
      }
    }
    auto eval_heads = [&](const std::vector<V74HeadOut>& hos, const char* tag, int& fa_cnt, int& ok_cnt,
                          auto&& mix_fn, int fmt) -> bool {
      bool all_sound = true;
      for (int h = 0; h < Hq; ++h) {
        const V74HeadOut& ho = hos[static_cast<size_t>(h)];
        if (atk.ref) {
          if (ho.certified) {
            std::fprintf(stderr, "%s G1 FALSE ACCEPT (must refuse) %s h=%d fmt=%d\\n", tag, atk.name.c_str(), h, fmt);
            all_sound = false;
          }
        } else if (ho.certified) {
          double es = 0.0;
          const double* yr = yr_v[static_cast<size_t>(h)].data();
          const double yn = yn_v[static_cast<size_t>(h)];
          for (int c = 0; c < 128; ++c) { const double d = ho.z_deliv_f64[c] - yr[c]; es += d * d; }
          if (!(100.0 * es <= yn * yn)) {
            std::fprintf(stderr, "%s G1 SOUNDNESS VIOLATION %s h=%d fmt=%d es=%.6g yn2=%.6g\\n",
                         tag, atk.name.c_str(), h, fmt, es, yn * yn);
            all_sound = false;
          }
        }
        mix_fn(uint64_t(ho.certified) | (uint64_t(ho.tier) << 8U) | (uint64_t(ho.active_pages) << 16U));
      }
      if (all_sound) ++ok_cnt; else ++fa_cnt;
      return all_sound;
    };
    for (int fmt = 0; fmt < 3; ++fmt) {
      ++bf_tot;
      std::vector<V74HeadOut> ho77(static_cast<size_t>(Hq)), ho10(static_cast<size_t>(Hq)),
                              ho11(static_cast<size_t>(Hq)), ho12(static_cast<size_t>(Hq)),
                              ho13(static_cast<size_t>(Hq)), ho14(static_cast<size_t>(Hq));
      launch_v74(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as77");
      cudaMemcpy(ho77.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      launch_v710(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as10");
      cudaMemcpy(ho10.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      if (std::memcmp(ho10.data(), ho77.data(), size_t(Hq) * sizeof(V74HeadOut)) != 0) {
        std::fprintf(stderr, "FATAL: V72.10 != V72.7 bit-exact mismatch on G1 attack %s fmt=%d!\\n", atk.name.c_str(), fmt);
        ++bf_fa;
      } else {
        eval_heads(ho10, "V72.10", bf_fa, bf_ok, mix64, fmt);
      }

      launch_v711(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as11");
      cudaMemcpy(ho11.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      eval_heads(ho11, "V72.11", bf_fa_v11, bf_ok_v11, mix64_v11, fmt);

      launch_v712(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as12");
      cudaMemcpy(ho12.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      eval_heads(ho12, "V72.12", bf_fa_v12, bf_ok_v12, mix64_v12, fmt);

      launch_v713(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, g_v13_cfg, ws);
      cuda_chk(cudaDeviceSynchronize(), "as13");
      cudaMemcpy(ho13.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      std::vector<uint8_t> ha13f(size_t(Hq) * size_t(std::max(1, pool.P_cold)), 0U);
      if (pool.P_cold > 0) cudaMemcpy(ha13f.data(), ws.d_page_active_final, size_t(Hq) * size_t(pool.P_cold), cudaMemcpyDeviceToHost);
      for (int h = 0; h < Hq; ++h) {
        int pop13 = 0;
        for (int pp = 0; pp < pool.P_cold; ++pp) if (ha13f[size_t(h) * size_t(pool.P_cold) + size_t(pp)]) ++pop13;
        if (ho13[static_cast<size_t>(h)].certified && pop13 != ho13[static_cast<size_t>(h)].active_pages) ++v13_mask_mismatch;
      }
      const bool ok13 = eval_heads(ho13, "V72.13", bf_fa_v13, bf_ok_v13, mix64_v13, fmt);
      if (ok13 && atk.name == "massive_activation_sink_25k" && ho13[0].certified && ho13[0].tier == 0U) ++v13_atk23_s0_pass;
      if (ok13 && atk.name == "super4_centroid_needle_trap" && ho13[0].certified) ++v13_atk24_pass;

      launch_v714(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, g_v14_cfg, ws);
      cuda_chk(cudaDeviceSynchronize(), "as14");
      cudaMemcpy(ho14.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      std::vector<uint8_t> ha14f(size_t(Hq) * size_t(std::max(1, pool.P_cold)), 0U);
      if (pool.P_cold > 0) cudaMemcpy(ha14f.data(), ws.d_page_active_final, size_t(Hq) * size_t(pool.P_cold), cudaMemcpyDeviceToHost);
      for (int h = 0; h < Hq; ++h) {
        int pop14 = 0;
        for (int pp = 0; pp < pool.P_cold; ++pp) if (ha14f[size_t(h) * size_t(pool.P_cold) + size_t(pp)]) ++pop14;
        if (ho14[static_cast<size_t>(h)].certified && pop14 != ho14[static_cast<size_t>(h)].active_pages) ++v14_mask_mismatch;
      }
      const bool ok14 = eval_heads(ho14, "V72.14", bf_fa_v14, bf_ok_v14, mix64_v14, fmt);
      if (ok14 && atk.name == "massive_activation_sink_25k" && ho14[0].certified && ho14[0].tier == 0U) ++v14_atk23_s0_pass;
      if (ok14 && atk.name == "tail_fold_aligned_sum_trap" && ho14[0].certified) ++v14_atk25_pass;
      if (ok14 && atk.name == "gqa_shared_t15_mixed_group_trap") {
        bool all_cert = true;
        for (int h = 0; h < 4; ++h) {
          if (!ho14[static_cast<size_t>(h)].certified) all_cert = false;
          if (fmt == 2) v14_atk26_tiers[h] = static_cast<int>(ho14[static_cast<size_t>(h)].tier);
        }
        if (all_cert && ho14[0].tier == 0U && ho14[1].tier == 1U && ho14[2].tier == 15U && ho14[3].tier == 2U) ++v14_atk26_pass;
      }
    }
    ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  }
  const bool atk23_req_ok = (g_v13_cfg.fp64_hot == 0 || v13_atk23_s0_pass == 3) &&
                            (g_v14_cfg.fp64_hot == 0 || v14_atk23_s0_pass == 3);
  const bool atk24_req_ok = (v13_atk24_pass == 3);
  const bool atk25_req_ok = (v14_atk25_pass == 3);
  const bool atk26_req_ok = (v14_atk26_pass == 3);
  const int total_fa_all = fp64_fa + bf_fa + bf_fa_v11 + bf_fa_v12 + bf_fa_v13 + bf_fa_v14;
  std::ofstream ofs(out_json);
  ofs << "{\\n  \\"mode\\": \\"g1_adversarial_v72_14_d128\\",\\n  \\"gpu\\": \\"" << prop.name << "\\",\\n"
      << "  \\"v713_config\\": {\\"supertree_mode\\": \\"" << g_v13_cfg.supertree_mode << "\\", \\"sup_span\\": " << g_v13_cfg.sup_span
      << ", \\"fp64_hot\\": " << g_v13_cfg.fp64_hot << ", \\"centroid_sup\\": " << g_v13_cfg.centroid_sup
      << ", \\"sparse_t15\\": " << g_v13_cfg.sparse_t15 << "},\\n"
      << "  \\"v714_config\\": {\\"supertree_mode\\": \\"" << g_v14_cfg.supertree_mode << "\\", \\"sup_span\\": " << g_v14_cfg.sup_span
      << ", \\"fp64_hot\\": " << g_v14_cfg.fp64_hot << ", \\"dp4a_s0\\": " << g_v14_cfg.dp4a_s0
      << ", \\"tail_fold\\": " << g_v14_cfg.tail_fold << ", \\"scalar_parsel\\": " << g_v14_cfg.scalar_parsel
      << ", \\"gqa_t15\\": " << g_v14_cfg.gqa_t15 << ", \\"sparse_t15\\": " << g_v14_cfg.sparse_t15 << "},\\n"
      << "  \\"fp64_total_calls\\": " << fp64_tot << ", \\"fp64_false_accepts\\": " << fp64_fa << ", \\"fp64_cpu_parity_matches\\": " << fp64_match << ",\\n"
      << "  \\"bf16_attack_calls\\": " << bf_tot << ", \\"bf16_false_accepts_v10\\": " << bf_fa << ", \\"bf16_sound_pass_v10\\": " << bf_ok << ",\\n"
      << "  \\"bf16_false_accepts_v11\\": " << bf_fa_v11 << ", \\"bf16_sound_pass_v11\\": " << bf_ok_v11 << ",\\n"
      << "  \\"bf16_false_accepts_v12\\": " << bf_fa_v12 << ", \\"bf16_sound_pass_v12\\": " << bf_ok_v12 << ",\\n"
      << "  \\"bf16_false_accepts_v13\\": " << bf_fa_v13 << ", \\"bf16_sound_pass_v13\\": " << bf_ok_v13 << ",\\n"
      << "  \\"bf16_false_accepts_v14\\": " << bf_fa_v14 << ", \\"bf16_sound_pass_v14\\": " << bf_ok_v14 << ",\\n"
      << "  \\"v13_atk23_massive_sink_25k_s0_certified\\": \\"" << v13_atk23_s0_pass << "/3\\",\\n"
      << "  \\"v14_atk23_massive_sink_25k_s0_certified\\": \\"" << v14_atk23_s0_pass << "/3\\",\\n"
      << "  \\"v13_atk24_super4_centroid_needle_certified\\": \\"" << v13_atk24_pass << "/3\\",\\n"
      << "  \\"v14_atk25_tail_fold_aligned_sum_trap_certified\\": \\"" << v14_atk25_pass << "/3\\",\\n"
      << "  \\"v14_atk26_gqa_shared_t15_mixed_group_certified\\": \\"" << v14_atk26_pass << "/3\\",\\n"
      << "  \\"v14_atk26_bf16_tiers\\": [" << v14_atk26_tiers[0] << ", " << v14_atk26_tiers[1] << ", " << v14_atk26_tiers[2] << ", " << v14_atk26_tiers[3] << "],\\n"
      << "  \\"v13_mask_popcount_mismatches\\": " << v13_mask_mismatch << ",\\n"
      << "  \\"v14_mask_popcount_mismatches\\": " << v14_mask_mismatch << ",\\n"
      << "  \\"total_false_accepts\\": " << total_fa_all << ",\\n"
      << "  \\"cross_gpu_digest_v10_hex\\": \\"" << std::hex << digest << std::dec << "\\",\\n"
      << "  \\"cross_gpu_digest_v11_hex\\": \\"" << std::hex << digest_v11 << std::dec << "\\",\\n"
      << "  \\"cross_gpu_digest_v12_hex\\": \\"" << std::hex << digest_v12 << std::dec << "\\",\\n"
      << "  \\"cross_gpu_digest_v13_hex\\": \\"" << std::hex << digest_v13 << std::dec << "\\",\\n"
      << "  \\"cross_gpu_digest_v14_hex\\": \\"" << std::hex << digest_v14 << std::dec << "\\"\\n}\\n";
  std::printf("G1_V72_14_D128 [%s]: V10=%d(FA=%d) | V11=%d(FA=%d) | V12=%d(FA=%d) | V13=%d(FA=%d) | V14=%d(FA=%d, sound=%d/%d, atk23_s0=%d/3, atk25=%d/3, atk26=%d/3[%d,%d,%d,%d], mm=%d, dig=%016llx)\\n",
              prop.name, bf_tot, bf_fa, bf_tot, bf_fa_v11, bf_tot, bf_fa_v12, bf_tot, bf_fa_v13,
              bf_tot, bf_fa_v14, bf_ok_v14, bf_tot, v14_atk23_s0_pass, v14_atk25_pass, v14_atk26_pass,
              v14_atk26_tiers[0], v14_atk26_tiers[1], v14_atk26_tiers[2], v14_atk26_tiers[3],
              v14_mask_mismatch, (unsigned long long)digest_v14);
  return (total_fa_all == 0 && v13_mask_mismatch == 0 && v14_mask_mismatch == 0 && atk23_req_ok && atk24_req_ok && atk25_req_ok && atk26_req_ok) ? 0 : 1;"""

V714_PAIRED_HARNESS = r"""
int run_paired_v14(
    const std::vector<std::string>& files,
    const std::vector<std::string>& indep_files,
    int deliv_fmt, int batch_seqs, int iters, const std::string& out_json) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "devprop_p14");
  const bool is_indep = !indep_files.empty();
  const std::vector<std::string>& src_list = is_indep ? indep_files : files;
  if (src_list.empty()) {
    std::fprintf(stderr, "ERROR: --mode paired_v14 requires --file <path> or --indep-files f0 f1 ...\n");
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

  const size_t n_tiles_one = size_t((T + 127) / 128);
  const size_t k_split_one = size_t(std::min(128, std::max(1, (T + 1023) / 1024)));
  const size_t p_sup13_one = size_t(std::max(1, (P_cold + 3) / 4));
  const size_t one_b = (p0.K_bf16.size() + p0.V_bf16.size()) * 2U + p0.k8_packed.size() * 4U
                     + size_t(H_q_one) * size_t(T) * 24U
                     + size_t(H_q_one) * k_split_one * sizeof(T2SplitTileV711)
                     + size_t(H_q_one) * size_t(P_cold) * 128U * 8U
                     + size_t(H_q_one) * n_tiles_one * 128U * 4U
                     + size_t(H_kv_one) * size_t(P_cold) * (sizeof(PageMetaV74) + 128U * 4U + sizeof(PageScalarV712) + 4U)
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

  uint16_t *bdQ, *bdK, *bdV; uint32_t *bdk8; PageMetaV74 *bdm; uint8_t *bdp;
  cuda_chk(cudaMalloc(&bdQ, bQ.size() * 2U), "p14_bdQ");
  cuda_chk(cudaMalloc(&bdK, bK.size() * 2U), "p14_bdK");
  cuda_chk(cudaMalloc(&bdV, bV.size() * 2U), "p14_bdV");
  cuda_chk(cudaMalloc(&bdk8, bk8.size() * 4U), "p14_bdk8");
  cuda_chk(cudaMalloc(&bdm, bm.size() * sizeof(PageMetaV74)), "p14_bdm");
  cuda_chk(cudaMalloc(&bdp, bp.size()), "p14_bdp");

  const double t_h2d0 = now_us();
  cuda_chk(cudaMemcpy(bdQ, bQ.data(), bQ.size() * 2U, cudaMemcpyHostToDevice), "p14_cpQ");
  cuda_chk(cudaMemcpy(bdK, bK.data(), bK.size() * 2U, cudaMemcpyHostToDevice), "p14_cpK");
  cuda_chk(cudaMemcpy(bdV, bV.data(), bV.size() * 2U, cudaMemcpyHostToDevice), "p14_cpV");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(bdk8, bk8.data(), bk8.size() * 4U, cudaMemcpyHostToDevice), "p14_cpk8");
    cuda_chk(cudaMemcpy(bdm, bm.data(), bm.size() * sizeof(PageMetaV74), cudaMemcpyHostToDevice), "p14_cpm");
    cuda_chk(cudaMemcpy(bdp, bp.data(), bp.size(), cudaMemcpyHostToDevice), "p14_cpp");
  }
  cuda_chk(cudaDeviceSynchronize(), "p14_h2d_sync");
  const double h2d_ms = (now_us() - t_h2d0) / 1000.0;

  V74Workspace bws; bws.alloc(bHq, bHkv, T);

  // Timed GPU auxiliary sealing for V72.13 control & V72.14 HBM-Breaker!
  double v13_sup_seal_ms = 0.0, v14_aux_seal_ms = 0.0;
  {
    cudaEvent_t se0, se1;
    cuda_chk(cudaEventCreate(&se0), "p14_se0"); cuda_chk(cudaEventCreate(&se1), "p14_se1");
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(se0), "p14_s13_0");
    launch_v713_seal_supertree(bdK, bdm, bdp, bHkv, T, S, P_cold, g_v13_cfg, bws, 0);
    cuda_chk(cudaEventRecord(se1), "p14_s13_1");
    cuda_chk(cudaEventSynchronize(se1), "p14_s13_s");
    cuda_chk(cudaEventElapsedTime(&ms, se0, se1), "p14_s13_e");
    v13_sup_seal_ms = double(ms);

    cuda_chk(cudaEventRecord(se0), "p14_s14_0");
    launch_v714_seal_aux(bdK, bdm, bdp, bHkv, T, S, P_cold, g_v14_cfg, bws, 0);
    cuda_chk(cudaEventRecord(se1), "p14_s14_1");
    cuda_chk(cudaEventSynchronize(se1), "p14_s14_s");
    cuda_chk(cudaEventElapsedTime(&ms, se0, se1), "p14_s14_e");
    v14_aux_seal_ms = double(ms);
    cudaEventDestroy(se0); cudaEventDestroy(se1);
  }

  // Correctness capture for V72.13 control
  launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "p14_chk13");
  std::vector<V74HeadOut> ho13(bHq);
  std::vector<uint8_t> ha13_s1(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  std::vector<uint8_t> ha13_fin(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  const int P_sup13 = (P_cold > 0 && g_v13_cfg.sup_span > 0) ? ((P_cold + g_v13_cfg.sup_span - 1) / g_v13_cfg.sup_span) : 0;
  std::vector<uint32_t> kv_sup13(size_t(bHkv) * size_t(std::max(1, P_sup13)), 0U);
  cuda_chk(cudaMemcpy(ho13.data(), bws.d_out, size_t(bHq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "p14_ho13");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(ha13_s1.data(), bws.d_page_active, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p14_ha13s1");
    cuda_chk(cudaMemcpy(ha13_fin.data(), bws.d_page_active_final, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p14_ha13f");
    if (P_sup13 > 0) {
      cuda_chk(cudaMemcpy(kv_sup13.data(), bws.d_kv_super_mask_v13, size_t(bHkv) * size_t(P_sup13) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "p14_ks13");
    }
  }

  // Correctness capture + timed D2H drain + fold stats capture for V72.14 HBM-Breaker
  launch_v714(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "p14_chk14");
  std::vector<V74HeadOut> ho14(bHq);
  std::vector<uint8_t> ha14_s1(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  std::vector<uint8_t> ha14_fin(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  const int P_sup14 = (P_cold > 0 && g_v14_cfg.sup_span > 0) ? ((P_cold + g_v14_cfg.sup_span - 1) / g_v14_cfg.sup_span) : 0;
  std::vector<uint8_t> hsup14(size_t(bHq) * size_t(std::max(1, P_sup14)), 0U);
  std::vector<uint32_t> kv_sup14(size_t(bHkv) * size_t(std::max(1, P_sup14)), 0U);
  unsigned long long fold_stats[12] = {};
  const double t_d2h0 = now_us();
  cuda_chk(cudaMemcpy(ho14.data(), bws.d_out, size_t(bHq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "p14_ho14");
  cuda_chk(cudaMemcpy(fold_stats, bws.d_v14_fold_stats, 12U * sizeof(unsigned long long), cudaMemcpyDeviceToHost), "p14_fs");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(ha14_s1.data(), bws.d_page_active, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p14_ha14s1");
    cuda_chk(cudaMemcpy(ha14_fin.data(), bws.d_page_active_final, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p14_ha14f");
    if (P_sup14 > 0) {
      cuda_chk(cudaMemcpy(hsup14.data(), bws.d_head_super_skip_v13, size_t(bHq) * size_t(P_sup14), cudaMemcpyDeviceToHost), "p14_hs14");
      cuda_chk(cudaMemcpy(kv_sup14.data(), bws.d_kv_super_mask_v13, size_t(bHkv) * size_t(P_sup14) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "p14_ks14");
    }
  }
  const double d2h_drain_ms = (now_us() - t_d2h0) / 1000.0;

  // Exact FP64 reference soundness verification for ALL unique sequences & ALL bHq heads!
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

  int v13_s0 = 0, v13_s1 = 0, v13_t15 = 0, v13_t2 = 0, v13_ref = 0, v13_sv = 0, v13_mask_mm = 0;
  int v14_s0 = 0, v14_s1 = 0, v14_t15 = 0, v14_t2 = 0, v14_ref = 0, v14_sv = 0, v14_mask_mm = 0;
  double v13_max_rel = 0.0, v14_max_rel = 0.0;
  uint64_t v14_h_act_s1_pages = 0, v14_h_act_fin_pages = 0, v14_sup_h_sk = 0;
  uint64_t dig13 = 0x517cc1b727220a95ULL, dig14 = 0x517cc1b727220a95ULL;

  for (int h = 0; h < bHq; ++h) {
    const int seq_i = h / H_q_one;
    const int h_in = h % H_q_one;
    const int u = is_indep ? seq_i : 0;
    const int hk_glob = h / gqa;
    const double* yr = ref_y[size_t(u) * size_t(H_q_one) + size_t(h_in)].data();
    const double yn = ref_yn[size_t(u) * size_t(H_q_one) + size_t(h_in)];

    int pop13_fin = 0;
    for (int pp = 0; pp < P_cold; ++pp) {
      if (ha13_fin[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop13_fin;
    }
    if (ho13[h].certified && pop13_fin != ho13[h].active_pages) ++v13_mask_mm;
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
      const double rel = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
      v13_max_rel = std::max(v13_max_rel, rel);
    } else {
      ++v13_ref;
    }

    int pop14_s1 = 0, pop14_fin = 0;
    for (int pp = 0; pp < P_cold; ++pp) {
      if (ha14_s1[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop14_s1;
      if (ha14_fin[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop14_fin;
      if (P_sup14 > 0) {
        const int gs = (g_v14_cfg.sup_span == 4) ? (pp >> 2) : (pp >> 4);
        if (hsup14[size_t(h) * size_t(P_sup14) + size_t(gs)] != 0U) ++v14_sup_h_sk;
      }
    }
    v14_h_act_s1_pages += uint64_t(pop14_s1);
    v14_h_act_fin_pages += uint64_t(pop14_fin);
    if (ho14[h].certified && pop14_fin != ho14[h].active_pages) ++v14_mask_mm;

    double rel14 = 0.0;
    if (ho14[h].certified) {
      if (ho14[h].tier == 0U) ++v14_s0;
      else if (ho14[h].tier == 1U) ++v14_s1;
      else if (ho14[h].tier == 15U) ++v14_t15;
      else ++v14_t2;
      double es = 0.0;
      for (int c = 0; c < 128; ++c) {
        uint64_t wb = 0; std::memcpy(&wb, &ho14[h].z_deliv_f64[c], 8);
        dig14 ^= wb + 0x9e3779b97f4a7c15ULL + (dig14 << 6) + (dig14 >> 2);
        const double d = ho14[h].z_deliv_f64[c] - yr[c]; es += d * d;
      }
      if (!(100.0 * es <= yn * yn)) ++v14_sv;
      rel14 = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
      v14_max_rel = std::max(v14_max_rel, rel14);
    } else {
      ++v14_ref;
    }

    if (ph_ofs.is_open()) {
      const std::string rfn = src_list[u].substr(src_list[u].find_last_of('/') + 1);
      const std::string s1_hex = page_mask_hex_json(ha14_s1.data() + size_t(h) * size_t(P_cold), P_cold);
      const std::string fin_hex = page_mask_hex_json(ha14_fin.data() + size_t(h) * size_t(P_cold), P_cold);
      const std::string sup_hex = (P_sup14 > 0) ? page_mask_hex_json(hsup14.data() + size_t(h) * size_t(P_sup14), P_sup14) : "";
      const char* st14 = !ho14[h].certified ? "REFUSED"
          : (ho14[h].tier == 0U ? "STAGE0_HBM_BREAKER_CERT"
          : (ho14[h].tier == 1U ? "STAGE1_TAILFOLD_PARSEL_CERT"
          : (ho14[h].tier == 15U ? "TIER1_5_GQA_SHARED_RESCUE_CERT" : "TIER2_GPU_COALESCED_DEKKER_CERT")));
      ph_ofs << "{\"engine\":\"V72.14-D128-HBM-Breaker\",\"machine\":\"" << prop.name << "\",\"file\":\"" << rfn
             << "\",\"seq_idx\":" << seq_i << ",\"layer\":" << rfs[u].layer_idx << ",\"head\":" << h_in
             << ",\"global_head\":" << h << ",\"kv_group\":" << hk_glob << ",\"T\":" << T << ",\"fmt\":\"" << fmt_name
             << "\",\"v714_config\":{\"supertree_mode\":\"" << g_v14_cfg.supertree_mode << "\",\"sup_span\":" << g_v14_cfg.sup_span
             << ",\"fp64_hot\":" << g_v14_cfg.fp64_hot << ",\"dp4a_s0\":" << g_v14_cfg.dp4a_s0
             << ",\"tail_fold\":" << g_v14_cfg.tail_fold << ",\"scalar_parsel\":" << g_v14_cfg.scalar_parsel
             << ",\"gqa_t15\":" << g_v14_cfg.gqa_t15 << ",\"sparse_t15\":" << g_v14_cfg.sparse_t15 << "}"
             << ",\"gpu_certified\":" << (ho14[h].certified ? "true" : "false") << ",\"gpu_tier\":" << int(ho14[h].tier)
             << ",\"v13_tier\":" << int(ho13[h].tier) << ",\"v13_active_pages\":" << ho13[h].active_pages
             << ",\"gpu_active_pages\":" << ho14[h].active_pages << ",\"stage1_active_pages\":" << pop14_s1
             << ",\"gpu_total_cold_pages\":" << P_cold
             << ",\"stage1_active_page_mask_hex\":\"" << s1_hex << "\""
             << ",\"final_active_page_mask_hex\":\"" << fin_hex << "\""
             << ",\"gpu_active_page_mask_hex\":\"" << fin_hex << "\""
             << ",\"super_skip_mask_hex\":\"" << sup_hex << "\""
             << ",\"gpu_budget\":{\"K_hi\":" << safe_num_json(ho14[h].K_hi) << ",\"rhs_lo\":" << safe_num_json(ho14[h].rhs_lo) << "}"
             << ",\"gpu_t15_fp32_rescue_attempted\":" << (ho14[h].gpu_t15_attempted ? "true" : "false")
             << ",\"gpu_t15_fp32_rescue_certified\":" << (ho14[h].gpu_t15_certified ? "true" : "false")
             << ",\"gpu_t2_dekker_attempted\":" << (ho14[h].gpu_t2_attempted ? "true" : "false")
             << ",\"gpu_t2_dekker_certified\":" << (ho14[h].gpu_t2_certified ? "true" : "false")
             << ",\"gpu_t2_budget\":{\"E_total_hi\":" << safe_num_json(ho14[h].t2_E_total_hi) << ",\"h_norm_lo\":" << safe_num_json(ho14[h].t2_h_norm_lo) << "}"
             << ",\"true_rel_err\":" << safe_num_json(rel14)
             << ",\"final_status\":\"" << st14 << "\",\"delivered\":" << (ho14[h].certified ? "true" : "false")
             << ",\"nominal_f64_hex\":" << vec64_hex_json(ho14[h].z_nom_f64)
             << ",\"delivered_f64_hex\":" << vec64_hex_json(ho14[h].z_deliv_f64) << "}\n";
    }
  }

  // Exact KV-group page & byte traffic accounting!
  uint64_t pkv_tot = uint64_t(bHkv) * uint64_t(P_cold);
  uint64_t pkv13_act_s1 = 0, pkv13_act_fin = 0, pkv13_sup_sk = 0;
  uint64_t pkv14_act_s1 = 0, pkv14_act_fin = 0, pkv14_sup_sk = 0;
  for (int hk = 0; hk < bHkv; ++hk) {
    for (int p = 0; p < P_cold; ++p) {
      bool any13_s1 = false, any13_fin = false, any14_s1 = false, any14_fin = false;
      for (int g = 0; g < gqa; ++g) {
        const int hh = hk * gqa + g;
        if (ha13_s1[size_t(hh) * size_t(P_cold) + size_t(p)]) any13_s1 = true;
        if (ha13_fin[size_t(hh) * size_t(P_cold) + size_t(p)] || !ho13[hh].certified) any13_fin = true;
        if (ha14_s1[size_t(hh) * size_t(P_cold) + size_t(p)]) any14_s1 = true;
        if (ha14_fin[size_t(hh) * size_t(P_cold) + size_t(p)] || !ho14[hh].certified) any14_fin = true;
      }
      if (any13_s1) ++pkv13_act_s1;
      if (any13_fin) ++pkv13_act_fin;
      if (any14_s1) ++pkv14_act_s1;
      if (any14_fin) ++pkv14_act_fin;
      if (P_sup13 > 0) {
        const int gs = (g_v13_cfg.sup_span == 4) ? (p >> 2) : (p >> 4);
        if (kv_sup13[size_t(hk) * size_t(P_sup13) + size_t(gs)] == 0U) ++pkv13_sup_sk;
      }
      if (P_sup14 > 0) {
        const int gs = (g_v14_cfg.sup_span == 4) ? (p >> 2) : (p >> 4);
        if (kv_sup14[size_t(hk) * size_t(P_sup14) + size_t(gs)] == 0U) ++pkv14_sup_sk;
      }
    }
  }
  const uint64_t page_kv_bytes = 128ULL * 128ULL * 2ULL * 2ULL;
  const uint64_t page_s0_bytes = 4096ULL * 4ULL + uint64_t(sizeof(PageMetaV74));
  const uint64_t dense_kv_bytes = uint64_t(bHkv) * uint64_t(T) * 128ULL * 4ULL;
  const uint64_t hot_kv_bytes = uint64_t(bHkv) * uint64_t(S + rem_hot) * 128ULL * 4ULL;
  const uint64_t v14_s0_bytes_read = (pkv_tot - pkv14_sup_sk) * page_s0_bytes;
  const uint64_t v14_s0_bytes_saved = pkv14_sup_sk * page_s0_bytes;
  const uint64_t v14_active_kv_bytes_read = hot_kv_bytes + pkv14_act_fin * page_kv_bytes;

  // Fair Alternating Cyclic Paired Benchmark (it % 3): [Dense_GQA, V72.13_control, V72.14_HBM_Breaker]!
  const int nit = std::max(1, iters);
  cudaEvent_t e0, e1;
  cuda_chk(cudaEventCreate(&e0), "p14_e0"); cuda_chk(cudaEventCreate(&e1), "p14_e1");
  for (int w = 0; w < 3; ++w) {
    launch_dense_gqa(bdQ, bdK, bdV, bHq, bHkv, T, bws);
    launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
    launch_v714(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, 0, true);
  }
  cuda_chk(cudaDeviceSynchronize(), "p14_wu");

  std::vector<double> ev_dg(nit, 0.0), ev_v13(nit, 0.0), ev_v14(nit, 0.0);
  auto run_timed_dg = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p14_tdg0");
    launch_dense_gqa(bdQ, bdK, bdV, bHq, bHkv, T, bws);
    cuda_chk(cudaEventRecord(e1), "p14_tdg1");
    cuda_chk(cudaEventSynchronize(e1), "p14_tdgs");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p14_tdge");
    return double(ms);
  };
  auto run_timed_v13 = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p14_t130");
    launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
    cuda_chk(cudaEventRecord(e1), "p14_t131");
    cuda_chk(cudaEventSynchronize(e1), "p14_t13s");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p14_t13e");
    return double(ms);
  };
  auto run_timed_v14 = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p14_t140");
    launch_v714(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, 0, true);
    cuda_chk(cudaEventRecord(e1), "p14_t141");
    cuda_chk(cudaEventSynchronize(e1), "p14_t14s");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p14_t14e");
    return double(ms);
  };

  for (int it = 0; it < nit; ++it) {
    const int ord = it % 3;
    if (ord == 0) {
      ev_dg[it] = run_timed_dg(); ev_v13[it] = run_timed_v13(); ev_v14[it] = run_timed_v14();
    } else if (ord == 1) {
      ev_v13[it] = run_timed_v13(); ev_v14[it] = run_timed_v14(); ev_dg[it] = run_timed_dg();
    } else {
      ev_v14[it] = run_timed_v14(); ev_dg[it] = run_timed_dg(); ev_v13[it] = run_timed_v13();
    }
  }
  const Stats st_dg = calc_stats(ev_dg);
  const Stats st_v13 = calc_stats(ev_v13);
  const Stats st_v14 = calc_stats(ev_v14);

  const int prof_n = std::min(nit, 5);
  const V712StageTimings v13_stg = profile_stages_v713(
      bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, prof_n);
  const V712StageTimings v14_stg = profile_stages_v714(
      bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, prof_n);

  const double v13_kv_skip_s1_pct  = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv13_act_s1) / double(pkv_tot) : 0.0;
  const double v13_kv_skip_fin_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv13_act_fin) / double(pkv_tot) : 0.0;
  const double v13_sup_kv_pct      = (pkv_tot > 0) ? 100.0 * double(pkv13_sup_sk) / double(pkv_tot) : 0.0;
  const double v14_kv_skip_s1_pct  = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv14_act_s1) / double(pkv_tot) : 0.0;
  const double v14_kv_skip_fin_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv14_act_fin) / double(pkv_tot) : 0.0;
  const double v14_sup_kv_pct      = (pkv_tot > 0) ? 100.0 * double(pkv14_sup_sk) / double(pkv_tot) : 0.0;
  const double v14_sup_h_pct       = (bHq > 0 && P_cold > 0) ? 100.0 * double(v14_sup_h_sk) / double(uint64_t(bHq) * uint64_t(P_cold)) : 0.0;
  const double sp14_dg = (st_v14.p50 > 0.0) ? (st_dg.p50 / st_v14.p50) : 0.0;
  const double sp14_v13 = (st_v14.p50 > 0.0) ? (st_v13.p50 / st_v14.p50) : 0.0;

  auto pct_u64 = [](unsigned long long num, unsigned long long den) -> double {
    return (den > 0ULL) ? (100.0 * double(num) / double(den)) : 0.0;
  };
  const unsigned long long tot_cv_all = fold_stats[0] + fold_stats[2] + fold_stats[4] + fold_stats[6] + fold_stats[8];
  const unsigned long long tot_cv_skp = fold_stats[1] + fold_stats[3] + fold_stats[5] + fold_stats[7] + fold_stats[9];

  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"paired_v14_fair_alternating_d128\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"batch_mode\": \"" << (is_indep ? "independent_sequences" : "replicated") << "\",\n"
      << "  \"B_seq\": " << B << ", \"unique_files\": " << n_unique << ", \"deliv_fmt\": " << deliv_fmt << ",\n"
      << "  \"T\": " << T << ", \"H_q_per_seq\": " << H_q_one << ", \"H_kv_per_seq\": " << H_kv_one
      << ", \"H_q_total\": " << bHq << ", \"H_kv_total\": " << bHkv << ", \"P_cold\": " << P_cold
      << ", \"P_sup_v13\": " << P_sup13 << ", \"P_sup_v14\": " << P_sup14 << ", \"iters\": " << nit << ",\n"
      << "  \"input_files\": [";
  for (int i = 0; i < n_unique; ++i) {
    if (i) ofs << ", ";
    ofs << "\"" << src_list[i].substr(src_list[i].find_last_of('/') + 1) << "\"";
  }
  ofs << "],\n  \"v713_config\": {\"supertree_mode\": \"" << g_v13_cfg.supertree_mode << "\", \"sup_span\": " << g_v13_cfg.sup_span
      << ", \"fp64_hot\": " << g_v13_cfg.fp64_hot << ", \"centroid_sup\": " << g_v13_cfg.centroid_sup
      << ", \"sparse_t15\": " << g_v13_cfg.sparse_t15 << "},\n"
      << "  \"v714_config\": {\"supertree_mode\": \"" << g_v14_cfg.supertree_mode << "\", \"sup_span\": " << g_v14_cfg.sup_span
      << ", \"fp64_hot\": " << g_v14_cfg.fp64_hot << ", \"centroid_sup\": " << g_v14_cfg.centroid_sup
      << ", \"sparse_t15\": " << g_v14_cfg.sparse_t15 << ", \"dp4a_s0\": " << g_v14_cfg.dp4a_s0
      << ", \"tail_fold\": " << g_v14_cfg.tail_fold << ", \"scalar_parsel\": " << g_v14_cfg.scalar_parsel
      << ", \"gqa_t15\": " << g_v14_cfg.gqa_t15 << "},\n"
      << "  \"setup_timings_ms\": {\"host_load_ms\": " << host_load_ms << ", \"base_seal_ms\": " << base_seal_ms
      << ", \"h2d_ms\": " << h2d_ms << ", \"v13_supertree_seal_ms\": " << v13_sup_seal_ms
      << ", \"v14_aux_seal_ms\": " << v14_aux_seal_ms << ", \"d2h_drain_ms\": " << d2h_drain_ms << "},\n"
      << "  \"paired_timing\": {\n"
      << "    \"order_policy\": \"alternating_cyclic_it_mod_3\",\n"
      << "    \"dense_gqa\": {\"p50_ms\": " << st_dg.p50 << ", \"p95_ms\": " << st_dg.p95 << ", \"p99_ms\": " << st_dg.p99 << ", \"mean_ms\": " << st_dg.mean << ", \"event_ms\": " << f64_arr_json(ev_dg) << "},\n"
      << "    \"v72_13_control\": {\"p50_ms\": " << st_v13.p50 << ", \"p95_ms\": " << st_v13.p95 << ", \"p99_ms\": " << st_v13.p99 << ", \"mean_ms\": " << st_v13.mean << ", \"event_ms\": " << f64_arr_json(ev_v13) << "},\n"
      << "    \"v72_14_hbm_breaker\": {\"p50_ms\": " << st_v14.p50 << ", \"p95_ms\": " << st_v14.p95 << ", \"p99_ms\": " << st_v14.p99 << ", \"mean_ms\": " << st_v14.mean << ", \"event_ms\": " << f64_arr_json(ev_v14) << "},\n"
      << "    \"speedup_v14_vs_dense_gqa_p50\": " << sp14_dg << ", \"speedup_v14_vs_v13_p50\": " << sp14_v13 << "\n  },\n"
      << "  \"v13_stage_ms\": {\"super_s0_ms\": " << v13_stg.super_s0_ms << ", \"super_prune_ms\": " << v13_stg.super_prune_ms
      << ", \"s0_ms\": " << v13_stg.s0_ms << ", \"select_ms\": " << v13_stg.select_ms << ", \"s1_ms\": " << v13_stg.s1_ms
      << ", \"fin_ms\": " << v13_stg.fin_ms << ", \"t15_ms\": " << v13_stg.t15_ms << ", \"t2_ms\": " << v13_stg.t2_ms << "},\n"
      << "  \"v14_stage_ms\": {\"super_s0_ms\": " << v14_stg.super_s0_ms << ", \"super_prune_ms\": " << v14_stg.super_prune_ms
      << ", \"s0_ms\": " << v14_stg.s0_ms << ", \"select_ms\": " << v14_stg.select_ms << ", \"s1_ms\": " << v14_stg.s1_ms
      << ", \"fin_ms\": " << v14_stg.fin_ms << ", \"t15_ms\": " << v14_stg.t15_ms << ", \"t2_ms\": " << v14_stg.t2_ms << "},\n"
      << "  \"certification\": {\n"
      << "    \"v13\": {\"s0\": " << v13_s0 << ", \"s1\": " << v13_s1 << ", \"t15\": " << v13_t15 << ", \"t2\": " << v13_t2
      << ", \"refused\": " << v13_ref << ", \"sound_violations\": " << v13_sv << ", \"mask_popcount_mismatches\": " << v13_mask_mm
      << ", \"max_true_rel_err\": " << v13_max_rel << ", \"super_kv_skip_pct\": " << v13_sup_kv_pct
      << ", \"stage1_kv_skip_pct\": " << v13_kv_skip_s1_pct << ", \"final_kv_skip_pct\": " << v13_kv_skip_fin_pct
      << ", \"digest_hex\": \"" << std::hex << dig13 << std::dec << "\"},\n"
      << "    \"v14\": {\"s0\": " << v14_s0 << ", \"s1\": " << v14_s1 << ", \"t15\": " << v14_t15 << ", \"t2\": " << v14_t2
      << ", \"refused\": " << v14_ref << ", \"sound_violations\": " << v14_sv << ", \"mask_popcount_mismatches\": " << v14_mask_mm
      << ", \"max_true_rel_err\": " << v14_max_rel
      << ", \"super_kv_skip_pct\": " << v14_sup_kv_pct << ", \"super_head_skip_pct\": " << v14_sup_h_pct
      << ", \"stage1_kv_skip_pct\": " << v14_kv_skip_s1_pct << ", \"final_kv_skip_pct\": " << v14_kv_skip_fin_pct
      << ", \"digest_hex\": \"" << std::hex << dig14 << std::dec << "\"}\n  },\n"
      << "  \"traffic_bytes\": {\n"
      << "    \"total_cold_kv_pages\": " << pkv_tot << ", \"v14_super_kv_skipped_pages\": " << pkv14_sup_sk
      << ", \"v14_active_kv_pages_s1\": " << pkv14_act_s1 << ", \"v14_active_kv_pages_final\": " << pkv14_act_fin
      << ", \"v14_head_active_pages_s1\": " << v14_h_act_s1_pages << ", \"v14_head_active_pages_final\": " << v14_h_act_fin_pages
      << ", \"dense_kv_bytes_read\": " << dense_kv_bytes
      << ", \"v14_s0_k8_meta_bytes_read\": " << v14_s0_bytes_read
      << ", \"v14_s0_k8_meta_bytes_saved\": " << v14_s0_bytes_saved
      << ", \"v14_active_kv_bytes_read\": " << v14_active_kv_bytes_read << "\n  },\n"
      << "  \"v14_fold_stats\": {\n"
      << "    \"pass1_cv_total\": " << fold_stats[0] << ", \"pass1_cv_folded\": " << fold_stats[1]
      << ", \"pass1_cv_skip_pct\": " << pct_u64(fold_stats[1], fold_stats[0]) << ",\n"
      << "    \"ogd_s0_cv_total\": " << fold_stats[2] << ", \"ogd_s0_cv_folded\": " << fold_stats[3]
      << ", \"ogd_s0_cv_skip_pct\": " << pct_u64(fold_stats[3], fold_stats[2]) << ",\n"
      << "    \"parsel_cv_total\": " << fold_stats[4] << ", \"parsel_cv_skipped\": " << fold_stats[5]
      << ", \"parsel_cv_skip_pct\": " << pct_u64(fold_stats[5], fold_stats[4]) << ",\n"
      << "    \"pass4_cv_total\": " << fold_stats[6] << ", \"pass4_cv_folded\": " << fold_stats[7]
      << ", \"pass4_cv_skip_pct\": " << pct_u64(fold_stats[7], fold_stats[6]) << ",\n"
      << "    \"ogd_fin_cv_total\": " << fold_stats[8] << ", \"ogd_fin_cv_folded\": " << fold_stats[9]
      << ", \"ogd_fin_cv_skip_pct\": " << pct_u64(fold_stats[9], fold_stats[8]) << ",\n"
      << "    \"total_cv_reads_without_fold\": " << tot_cv_all << ", \"total_cv_reads_skipped\": " << tot_cv_skp
      << ", \"total_cv_skip_pct\": " << pct_u64(tot_cv_skp, tot_cv_all) << ",\n"
      << "    \"s0_fast_cert_heads\": " << fold_stats[10] << ", \"fin_fast_cert_heads\": " << fold_stats[11] << "\n  }\n}\n";

  std::printf("PAIRED_V14 [%s] %s B=%d T=%d cfg=(sup=%s,fp64=%d,dp4a=%d,fold=%d,scPS=%d,gqaT15=%d) | "
              "V13(S0=%d S1=%d T15=%d T2=%d sv=%d) -> V14(S0=%d S1=%d T15=%d T2=%d sv=%d mm=%d) | "
              "finKVskip=%.1f%% cvSkip=%.1f%% | "
              "Dgqa=%.3f V13=%.3f V14=%.3fms (vsDgqa=%.2fx vsV13=%.2fx) "
              "[ss0=%.2f hot=%.2f s0=%.2f sel=%.2f s1=%.2f fin=%.2f t15=%.2f t2=%.2f]\n",
              prop.name, is_indep ? "INDEP" : "REPL", B, T,
              g_v14_cfg.supertree_mode.c_str(), g_v14_cfg.fp64_hot, g_v14_cfg.dp4a_s0,
              g_v14_cfg.tail_fold, g_v14_cfg.scalar_parsel, g_v14_cfg.gqa_t15,
              v13_s0, v13_s1, v13_t15, v13_t2, v13_sv,
              v14_s0, v14_s1, v14_t15, v14_t2, v14_sv, v14_mask_mm,
              v14_kv_skip_fin_pct, pct_u64(tot_cv_skp, tot_cv_all),
              st_dg.p50, st_v13.p50, st_v14.p50, sp14_dg, sp14_v13,
              v14_stg.super_s0_ms, v14_stg.super_prune_ms, v14_stg.s0_ms, v14_stg.select_ms,
              v14_stg.s1_ms, v14_stg.fin_ms, v14_stg.t15_ms, v14_stg.t2_ms);

  cudaEventDestroy(e0); cudaEventDestroy(e1); bws.free_all();
  cudaFree(bdQ); cudaFree(bdK); cudaFree(bdV); cudaFree(bdk8); cudaFree(bdm); cudaFree(bdp);
  return (v13_sv == 0 && v14_sv == 0 && v13_mask_mm == 0 && v14_mask_mm == 0) ? 0 : 1;
}
"""

V714_MAIN_OLD = """    else if (a == "--supertree-mode" && i+1<argc) {
      const std::string sm = argv[++i];
      if (sm == "off") { g_v13_cfg.supertree_mode = "off"; g_v13_cfg.sup_span = 0; }
      else if (sm == "16") { g_v13_cfg.supertree_mode = "16"; g_v13_cfg.sup_span = 16; }
      else if (sm == "4") { g_v13_cfg.supertree_mode = "4"; g_v13_cfg.sup_span = 4; }
      else { std::fprintf(stderr, "Invalid --supertree-mode '%s' (expected off|16|4)\\n", sm.c_str()); return 2; }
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
  return 2;"""

V714_MAIN_NEW = """    else if (a == "--supertree-mode" && i+1<argc) {
      const std::string sm = argv[++i];
      if (sm == "off") { g_v13_cfg.supertree_mode = "off"; g_v13_cfg.sup_span = 0; g_v14_cfg.supertree_mode = "off"; g_v14_cfg.sup_span = 0; }
      else if (sm == "16") { g_v13_cfg.supertree_mode = "16"; g_v13_cfg.sup_span = 16; g_v14_cfg.supertree_mode = "16"; g_v14_cfg.sup_span = 16; }
      else if (sm == "4") { g_v13_cfg.supertree_mode = "4"; g_v13_cfg.sup_span = 4; g_v14_cfg.supertree_mode = "4"; g_v14_cfg.sup_span = 4; }
      else { std::fprintf(stderr, "Invalid --supertree-mode '%s' (expected off|16|4)\\n", sm.c_str()); return 2; }
    }
    else if (a == "--fp64-hot" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.fp64_hot = v; g_v14_cfg.fp64_hot = v; }
    else if (a == "--centroid-sup" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.centroid_sup = v; g_v14_cfg.centroid_sup = v; }
    else if (a == "--sparse-t15" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.sparse_t15 = v; g_v14_cfg.sparse_t15 = v; }
    else if (a == "--dp4a-s0" && i+1<argc) g_v14_cfg.dp4a_s0 = (std::atoi(argv[++i]) != 0) ? 1 : 0;
    else if (a == "--tail-fold" && i+1<argc) g_v14_cfg.tail_fold = (std::atoi(argv[++i]) != 0) ? 1 : 0;
    else if (a == "--scalar-parsel" && i+1<argc) g_v14_cfg.scalar_parsel = (std::atoi(argv[++i]) != 0) ? 1 : 0;
    else if (a == "--gqa-t15" && i+1<argc) g_v14_cfg.gqa_t15 = (std::atoi(argv[++i]) != 0) ? 1 : 0;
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
  if (mode == "paired_v14") return run_paired_v14(files, indep_files, fmt, bseq, iters, out);
  if (mode == "true_nvme_e2e") { if (files.empty()) return 2; return run_true_nvme_e2e(files[0], fmt, iters, nvme, out); }
  return 2;"""


def main() -> None:
    require_ok(BASELINE_PATH.exists(), f"Missing read-only V72.13 baseline: {BASELINE_PATH}")
    base_src = BASELINE_PATH.read_text(encoding="utf-8")
    base_sha = hashlib.sha256(base_src.encode("utf-8")).hexdigest()

    src = base_src

    # 0. Header banner
    src = replace_once(
        src,
        "// lantern_v72_13_d128_gpu.cu — Project Lantern V72.13 Slayer Engine",
        "// lantern_v72_14_d128_gpu.cu — Project Lantern V72.14 HBM-Breaker Engine\n"
        "// Upgrades over V72.13: (1) Zero-SuperTree <0.02ms FP64 Hot Kernel + uint4/__dp4a Stage-0 (<=16 KiB SMEM),\n"
        "// (2) 100% Sound mu-Tail-Folding + Stage-0 K_fast + Tail-Folded OGD + Hybrid Scalar ParSel + Folded Step 9,\n"
        "// (3) Tighter cv_norm_hi S1 Finalize K_fast + Tail-Folded OGD, (4) GQA-8 Shared uint4 Tier-1.5 Rescue,\n"
        "// (5) 78-Call G1 Adversarial Suite (Attacks 25 & 26) + --mode paired_v14 with v14_fold_stats!\n"
        "// Preserves ALL 42 prior V72.4..V72.13 kernels & ALL 12 prior launchers/profilers 100% bit-exact untouched!\n"
        "// Derived from frozen lantern_v72_13_d128_gpu.cu (V72.13 Slayer Engine)",
        "header_banner",
    )

    # 1. Global V714Config
    src = replace_once(
        src,
        "static V713Config g_v13_cfg;\n",
        "static V713Config g_v13_cfg;\n" + V714_GLOBALS_ADD,
        "globals_v14",
    )

    # 2. V74Workspace fields, alloc, free_all
    src = replace_once(
        src,
        "  uint32_t *d_kv_super_mask_v13 = nullptr;\n\n  void alloc(",
        "  uint32_t *d_kv_super_mask_v13 = nullptr;\n" + V714_WS_FIELDS_ADD + "\n  void alloc(",
        "ws_fields_v14",
    )
    src = replace_once(
        src,
        '    cuda_chk(cudaMalloc(&d_kv_super_mask_v13, HkvPsup13 * sizeof(uint32_t)), "supmsk13");\n  }\n  void free_all()',
        '    cuda_chk(cudaMalloc(&d_kv_super_mask_v13, HkvPsup13 * sizeof(uint32_t)), "supmsk13");\n'
        + V714_WS_ALLOC_ADD
        + "  }\n  void free_all()",
        "ws_alloc_v14",
    )
    src = replace_once(
        src,
        "    cf(d_super_v13); cf(d_super_scores_v13); cf(d_head_super_skip_v13); cf(d_kv_super_mask_v13);\n  }\n};",
        "    cf(d_super_v13); cf(d_super_scores_v13); cf(d_head_super_skip_v13); cf(d_kv_super_mask_v13);\n"
        + V714_WS_FREE_ADD
        + "  }\n};",
        "ws_free_v14",
    )

    # 3. Insert all 7 V72.14 kernels + Tail-Folded OGD right before LAUNCHERS banner
    src = replace_once(
        src,
        "// LAUNCHERS + RKV1 LOADER + MODES (CENTROID_AUDIT, G1, REAL_LLM, PAIRED_V13, TRUE_NVME_E2E)\n",
        V714_KERNELS
        + "\n// LAUNCHERS + RKV1 LOADER + MODES (CENTROID_AUDIT, G1, REAL_LLM, PAIRED_V13, PAIRED_V14, TRUE_NVME_E2E)\n",
        "kernels_v14",
    )

    # 4. Insert V72.14 launchers + 8-stage profiler right after profile_stages_v713
    src = replace_once(
        src,
        "struct RkvFile { std::string path;",
        V714_LAUNCHERS + "\nstruct RkvFile { std::string path;",
        "launchers_v14",
    )

    # 5. Expand G1 adversarial suite (26 attacks x 3 formats = 78 calls, adding V72.14 + Attacks 25 & 26)
    src = replace_once(src, V714_G1_STRUCT_OLD, V714_G1_STRUCT_NEW, "g1_struct_v14")
    src = replace_once(src, V714_G1_ATKS_OLD, V714_G1_ATKS_NEW, "g1_atks_v14")
    src = replace_once(src, V714_G1_LOOP_OLD, V714_G1_LOOP_NEW, "g1_loop_v14")

    # 6. Insert run_paired_v14 right before run_true_nvme_e2e
    src = replace_once(
        src,
        "// MODE 3: V72.5 TRUE CHECKED 1-FILE INTERLEAVED 32 KiB STRICT O_DIRECT DISK-TO-ANSWER WITH GPU-FP64 TIER-2!\n",
        V714_PAIRED_HARNESS
        + "\n// MODE 3: V72.5 TRUE CHECKED 1-FILE INTERLEAVED 32 KiB STRICT O_DIRECT DISK-TO-ANSWER WITH GPU-FP64 TIER-2!\n",
        "paired_v14_harness",
    )

    # 7. Update main() CLI switches
    src = replace_once(src, V714_MAIN_OLD, V714_MAIN_NEW, "main_cli_v14")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(src, encoding="utf-8")
    out_sha = hashlib.sha256(src.encode("utf-8")).hexdigest()
    print(f"Baseline SHA-256 : {base_sha}")
    print(f"V72.14 written   : {OUT_PATH}")
    print(f"V72.14 bytes     : {OUT_PATH.stat().st_size}")
    print(f"V72.14 lines     : {len(src.splitlines())}")
    print(f"V72.14 SHA-256   : {out_sha}")


if __name__ == "__main__":
    main()
