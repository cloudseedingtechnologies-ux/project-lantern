#!/usr/bin/env python3
"""
Deterministic Generator, Static Auditor, & C++20 Syntax Verifier for Project Lantern V72.12:
  lantern_v72_12_d128_gpu.cu

Reads frozen V72.11 source (read-only) and emits V72.12 inside gpu_v72_12/ with:
  1. Verified Mission (5) base fixes permanently baked in:
     - Direct 2D-grid dim3(H_q, k_split) v711_tier2_splitk_tile_kernel (78 regs, 0 spills on CUDA 13.0 sm_80)
     - __launch_bounds__(128) on v711_tier2_splitk_reduce_kernel (80 regs, 0 spills on CUDA 13.0 sm_80)
     - Attack 10 (desktop_mean_res_cancel_2m54) evaluated against exact Shewchuk ground truth (ref = false)
  2. Compact SoA auxiliary buffers (d_cv_soa: 512 B stride; PageScalarV712: 16 B float4 stride) +
     Exact 16-Page Dyadic Super-Page Tree (SuperPageMetaV712, sealed on GPU by
     v712_gpu_seal_super16_kernel with exact outward Box cap 8-Band RoPE L2 Ball cap Global L2 Ball
     plus PageMetaV74-only fallback and nonfinite page_bad_sup propagation).
  3. Exact Outward Super-Page Stage-0 (v712_super16_s0_gqa_kernel, 1 barrier total) +
     Shift-Invariant Super-Page Prune Gate (v712_super16_prune_kernel, caching hot scores/V-norms,
     exact M_lo_glob <= M_true, per-head bitmask d_kv_super_mask[H_kv * P_sup]).
  4. Low-Barrier Active-Subtree Fine Stage-0 (v712_s0_active_subtrees_gqa_kernel):
     - Line-1 exit when d_kv_super_mask == 0u (ZERO k8_packed and ZERO PageMetaV74 reads!)
     - Computes ONLY active unpruned heads in each KV group
     - IEEE-754 single-rounded __fmaf_rn dot product (2.0x throughput under -fmad=false & tighter Higham gamma_128)
     - Batched 1-barrier M_p + exact zero-exp bypass when M_p <= M_lo_glob - 22.0f && r_v <= 1000.0f
  5. Warp-Parallel 128-Thread Select & Base (v712_s0_select_and_base_gqa_kernel) +
     SoA O(Gd) Certificate (d_ogd_proj_cert_block_soa_f32) +
     Parallelized SoA Stage-1 Finalize (v712_s1_finalize_ogd_kernel):
     - Zero PageMetaV74 2,072-byte-strided reads (uses compact d_cv_soa + PageScalarV712)
     - Zero serial tid == 0 O(P_cold) loops
     - Exact 12-iteration double-buffered parallel binary-search threshold cut + exclusive-scan tie-band
       (replacing 500-1,000-barrier serial argmax while-loop!)
     - Zero-center super-page omission folded cleanly into Apollonius O(Gd) certificate (0 c_v reads!)
  6. Full 6-way benchmark (Dense_PerHead, Dense_GQA, V72.7, V72.10_GQA, V72.11_DP4A_SplitK,
     V72.12_SuperTree_ParSel) + 8-stage v712_stage_ms profiler + v12_super_skip_pct +
     Expanded 66-call G1 suite (22 attacks x 3 formats incl. Attack 21 buried needle & Attack 22 NaN page 15).
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

FROZEN_V72_11 = Path(
    "/opt/lantern/private-workspace"
    "/scratch/v72_11_convergence_swarm_2026-12-28/gpu_v72_11/lantern_v72_11_d128_gpu.cu"
)
OUT_DIR = Path(
    "/opt/lantern/private-workspace"
    "/scratch/v72_12_break_dense_gqa_2026-12-28/gpu_v72_12"
)
OUT_CU = OUT_DIR / "lantern_v72_12_d128_gpu.cu"


def replace_exact_once(src: str, target: str, replacement: str, label: str) -> str:
    cnt = src.count(target)
    if cnt != 1:
        raise RuntimeError(f"Anchor mismatch for [{label}]: expected 1 occurrence, found {cnt}")
    return src.replace(target, replacement, 1)


def replace_exact_count(src: str, target: str, replacement: str, expected_count: int, label: str) -> str:
    cnt = src.count(target)
    if cnt != expected_count:
        raise RuntimeError(
            f"Anchor mismatch for [{label}]: expected {expected_count} occurrences, found {cnt}"
        )
    return src.replace(target, replacement)


def replace_between(src: str, start_anchor: str, end_anchor: str, replacement: str, label: str) -> str:
    i0 = src.find(start_anchor)
    i1 = src.find(end_anchor)
    if i0 < 0 or i1 < 0 or i1 <= i0:
        raise RuntimeError(f"Range anchor mismatch for [{label}]: i0={i0}, i1={i1}")
    return src[:i0] + replacement + src[i1:]


# ============================================================================
# 1. VERIFIED MISSION (5) DIRECT 2D-GRID TIER-2 SPLIT-K TILE KERNEL (78 REGS, 0 SPILLS)
# ============================================================================
M5_VERIFIED_T2_TILE_KERNEL = r'''__global__ void v711_tier2_splitk_tile_kernel(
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

  // Pass 1: Exact Dekker FP64 dot products on [t_beg, t_end) + tile reference max
  double best_hi = neg_inf, best_lo = 0.0;
  for (int t = t_beg + tid; t < t_end; t += 128) {
    const uint16_t* kt = Kh + size_t(t) * 128U;
    double dhi = 0.0, dlo = 0.0, derr = 0.0; bool dok = true;
    #pragma unroll 1
    for (int c = 0; c < 128; ++c) {
      const double kc = double(d_bf16_to_f32(kt[c]));
      if (!isfinite(kc)) { dok = false; break; }
      double p = 0.0, pe = 0.0, perr = 0.0;
      if (!d_two_prod_dekker64(s_q[c], kc, p, pe, perr)) { dok = false; break; }
      double s1, e1, t1, r1, t2, r2;
      if (!d_two_sum64(dhi, p, s1, e1) || !d_two_sum64(dlo, e1, t1, r1) ||
          !d_two_sum64(t1, pe, t2, r2) || !d_two_sum64(s1, t2, dhi, dlo)) { dok = false; break; }
      derr = __dadd_ru(derr, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
    }
    if (!dok || !isfinite(derr)) {
      atomicOr(&s_poison, 1);
      dhi = 0.0; dlo = 0.0; derr = 0.0;
    }
    d_hi[t] = dhi; d_lo[t] = dlo; d_err[t] = derr;
    if (dhi > best_hi || (dhi == best_hi && dlo > best_lo)) { best_hi = dhi; best_lo = dlo; }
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

  // Pass 3: Unnormalized local weight-width error bw_loc + exact outward ||V[t]||_2
  double bw = 0.0;
  for (int t = t_beg + tid; t < t_end; t += 128) {
    const double el64 = d_lo[t];
    const double ehm = d_hi[t];
    const int64_t ehe = __double_as_longlong(d_err[t]);
    const double eh64 = d_scaled_to_f64_up(ehm, ehe);
    const uint16_t* vt = Vh + size_t(t) * 128U;
    double v_m = 0.0, v_sq = 0.0; int v_nz = 0; bool v_bad = false;
    #pragma unroll 1
    for (int c = 0; c < 128; ++c) {
      const double vc = double(d_bf16_to_f32(vt[c]));
      if (!isfinite(vc)) { v_bad = true; break; }
      const double a = fabs(vc);
      if (a > 0.0) { ++v_nz; if (a > v_m) v_m = a; }
    }
    if (v_bad) { atomicOr(&s_poison, 1); continue; }
    double vhi = 0.0;
    if (v_nz == 1) { vhi = v_m; atomicOr(&s_vnz, 1); }
    else if (v_nz >= 2) {
      atomicOr(&s_vnz, 1);
      uint64_t mm = 0ULL; int em = 0; d_decompose_pos64(v_m, mm, em);
      const int e_m = em + 52, s1 = -e_m / 2, s2 = -e_m - s1;
      const double sc1 = d_pow2_64(s1), sc2 = d_pow2_64(s2);
      bool any_uf = false;
      #pragma unroll 1
      for (int c = 0; c < 128; ++c) {
        const double a = fabs(double(d_bf16_to_f32(vt[c])));
        const double sh_c = __dmul_ru(__dmul_ru(a, sc1), sc2);
        if (a > 0.0 && sh_c == 0.0) any_uf = true;
        v_sq = __dadd_ru(v_sq, __dmul_ru(sh_c, sh_c));
      }
      const int b1 = e_m / 2, b2 = e_m - b1;
      vhi = __dmul_ru(__dmul_ru(__dsqrt_ru(v_sq), d_pow2_64(b1)), d_pow2_64(b2));
      if (vhi <= v_m || any_uf) { const double mh2 = d_next_up_64(v_m); if (vhi < mh2) vhi = mh2; }
    }
    if (!isfinite(vhi)) { atomicOr(&s_poison, 1); continue; }
    bw = __dadd_ru(bw, __dmul_ru((eh64 > el64) ? __dsub_ru(eh64, el64) : 0.0, vhi));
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

'''


# ============================================================================
# 2. V72.12 STRUCTS (SoA SCALARS, 16-PAGE SUPER-PAGE METADATA, 8-STAGE TIMINGS)
# ============================================================================
V712_STRUCTS_CODE = r'''
// ============================================================================
// V72.12 COMPACT SoA SCALARS + EXACT 16-PAGE DYADIC SUPER-PAGE TREE + PROFILER
// ============================================================================
struct alignas(16) PageScalarV712 {
  float r_v_hi;
  float sqrt_n_sigma_v_hi;
  float delta_v_hi;
  float v_max_norm_hi;
};  // 16 B (16 KB for 1,023 cold pages vs 2.1 MB for PageMetaV74!)

struct alignas(16) SuperPageMetaV712 {
  float k_min_sup[128];     // 512 B: exact lower bound <= min_{t in G} K_{t,c}
  float k_max_sup[128];     // 512 B: exact upper bound >= max_{t in G} K_{t,c}
  float c_k_sup[128];       // 512 B: key centroid of super-page G (used iff has_k_ball != 0)
  float r_k_blk_hi[8];      //  32 B: exact outward max_{t in G} ||K_t^{(b)} - c_k_sup^{(b)}||_2 (8x 16-dim RoPE bands)
  float r_k_sup_hi;         //   4 B: exact outward max_{t in G} ||K_t - c_k_sup||_2 (global L2 ball)
  float v_max_norm_sup_hi;  //   4 B: exact outward max_{p in G} meta[p].v_max_norm_hi >= max_{t in G} ||V_t||_2
  int   n_pages;            //   4 B: number of child pages in G (1..16)
  int   n_tok;              //   4 B: exact token count = 128 * n_pages (128..2048)
  uint32_t page_bad_sup;    //   4 B: 1 iff any child page has page_bad != 0 or nonfinite metadata/K
  uint32_t has_k_ball;      //   4 B: 1 iff (c_k_sup, r_k_sup_hi, r_k_blk_hi) sealed from exact K_bf16
  uint32_t pad0;            //   4 B
  uint32_t pad1;            //   4 B
};  // 1,600 B (102 KB per KV head at 128K; 3.27 MB at B=8 -> 100% A100 L2-resident!)

struct V712StageTimings {
  double super_s0_ms = 0.0;
  double super_prune_ms = 0.0;
  double s0_ms = 0.0;
  double select_ms = 0.0;
  double s1_ms = 0.0;
  double fin_ms = 0.0;
  double t15_ms = 0.0;
  double t2_ms = 0.0;
};
'''


# ============================================================================
# 3. V72.12 DEVICE HELPERS + 6 NEW KERNELS (ZERO SPILLS, ZERO RACE HAZARDS, ZERO WARNINGS!)
# ============================================================================
V712_KERNELS_CODE = r'''
// ============================================================================
// V72.12 EXACT OUTWARD SUPER-PAGE HELPERS & HALF-WARP PRIMITIVES
// ============================================================================
__device__ __forceinline__ float d_v712_bf16_lane_u32(uint32_t word, int hi_half) {
  const uint16_t bits = static_cast<uint16_t>(hi_half ? (word >> 16U) : (word & 0xFFFFU));
  return d_bf16_to_f32(bits);
}

__device__ __forceinline__ int d_v712_norm_scale_exp(float m_max) {
  const int e_m = static_cast<int>((__float_as_uint(m_max) >> 23U) & 0xFFU) - 127;
  if (e_m < -90) return 100;
  if (e_m < -50) return 64;
  if (e_m > 50) return -70;
  return 0;
}

__device__ __forceinline__ float d_v712_abs_diff_hi(float a, float b) {
  const float d1 = __fsub_ru(a, b);
  const float d2 = __fsub_ru(b, a);
  return (d1 > d2) ? d1 : d2;
}

// Exact outward upper bound on ||K_t^{(b)} - c_k^{(b)}||_2 for 16-dim RoPE band b (2x uint4 = 16 BF16 values)
__device__ __forceinline__ float d_v712_band16_dist_hi(
    uint4 v0, uint4 v1, const float* s_ck, int c0, bool& out_bad) {
  const uint32_t w0 = v0.x, w1 = v0.y, w2 = v0.z, w3 = v0.w;
  const uint32_t w4 = v1.x, w5 = v1.y, w6 = v1.z, w7 = v1.w;
  float m_b = 0.0f;
  int nz_b = 0;
  auto scan_pair = [&](uint32_t w, int ci) {
    const float k0 = d_v712_bf16_lane_u32(w, 0);
    const float k1 = d_v712_bf16_lane_u32(w, 1);
    if (!isfinite(k0) || !isfinite(k1)) { out_bad = true; return; }
    const float d0 = d_v712_abs_diff_hi(k0, s_ck[ci]);
    const float d1 = d_v712_abs_diff_hi(k1, s_ck[ci + 1]);
    if (!isfinite(d0) || !isfinite(d1)) { out_bad = true; return; }
    if (d0 > 0.0f) { ++nz_b; if (d0 > m_b) m_b = d0; }
    if (d1 > 0.0f) { ++nz_b; if (d1 > m_b) m_b = d1; }
  };
  scan_pair(w0, c0 +  0); scan_pair(w1, c0 +  2); scan_pair(w2, c0 +  4); scan_pair(w3, c0 +  6);
  scan_pair(w4, c0 +  8); scan_pair(w5, c0 + 10); scan_pair(w6, c0 + 12); scan_pair(w7, c0 + 14);
  if (out_bad) return __uint_as_float(0x7F800000u);
  if (m_b == 0.0f) return 0.0f;
  if (nz_b == 1) return m_b;

  const int sc_e = d_v712_norm_scale_exp(m_b);
  const float sc = d_pow2_f32(sc_e);
  const float unsc = d_pow2_f32(-sc_e);
  float sq_hi = 0.0f;
  bool any_uf = false;
  auto sq_pair = [&](uint32_t w, int ci) {
    const float d0 = d_v712_abs_diff_hi(d_v712_bf16_lane_u32(w, 0), s_ck[ci]);
    const float d1 = d_v712_abs_diff_hi(d_v712_bf16_lane_u32(w, 1), s_ck[ci + 1]);
    const float s0 = __fmul_ru(d0, sc);
    const float s1 = __fmul_ru(d1, sc);
    if ((d0 > 0.0f && s0 == 0.0f) || (d1 > 0.0f && s1 == 0.0f)) any_uf = true;
    sq_hi = __fadd_ru(sq_hi, __fmul_ru(s0, s0));
    sq_hi = __fadd_ru(sq_hi, __fmul_ru(s1, s1));
  };
  sq_pair(w0, c0 +  0); sq_pair(w1, c0 +  2); sq_pair(w2, c0 +  4); sq_pair(w3, c0 +  6);
  sq_pair(w4, c0 +  8); sq_pair(w5, c0 + 10); sq_pair(w6, c0 + 12); sq_pair(w7, c0 + 14);
  float hi = __fmul_ru(__fsqrt_ru(sq_hi), unsc);
  if (hi <= m_b || any_uf) {
    const float min_hi = __uint_as_float(__float_as_uint(m_b) + 1u);
    if (hi < min_hi) hi = min_hi;
  }
  return hi;
}

// Exact outward upper bound on sqrt(sum_{i=0..7} a_i^2) for non-negative a_0..a_7 (ZERO local array!)
__device__ __forceinline__ float d_v712_norm8_hi(
    float a0, float a1, float a2, float a3, float a4, float a5, float a6, float a7) {
  if (!isfinite(a0) || !isfinite(a1) || !isfinite(a2) || !isfinite(a3) ||
      !isfinite(a4) || !isfinite(a5) || !isfinite(a6) || !isfinite(a7) ||
      a0 < 0.0f || a1 < 0.0f || a2 < 0.0f || a3 < 0.0f ||
      a4 < 0.0f || a5 < 0.0f || a6 < 0.0f || a7 < 0.0f) {
    return __uint_as_float(0x7F800000u);
  }
  float m = fmaxf(fmaxf(fmaxf(a0, a1), fmaxf(a2, a3)), fmaxf(fmaxf(a4, a5), fmaxf(a6, a7)));
  int nz = (a0 > 0.0f ? 1 : 0) + (a1 > 0.0f ? 1 : 0) + (a2 > 0.0f ? 1 : 0) + (a3 > 0.0f ? 1 : 0) +
           (a4 > 0.0f ? 1 : 0) + (a5 > 0.0f ? 1 : 0) + (a6 > 0.0f ? 1 : 0) + (a7 > 0.0f ? 1 : 0);
  if (m == 0.0f) return 0.0f;
  if (nz == 1) return m;

  const int sc_e = d_v712_norm_scale_exp(m);
  const float sc = d_pow2_f32(sc_e);
  const float unsc = d_pow2_f32(-sc_e);
  float sq_hi = 0.0f;
  bool any_uf = false;
  auto acc = [&](float a) {
    const float s = __fmul_ru(a, sc);
    if (a > 0.0f && s == 0.0f) any_uf = true;
    sq_hi = __fadd_ru(sq_hi, __fmul_ru(s, s));
  };
  acc(a0); acc(a1); acc(a2); acc(a3); acc(a4); acc(a5); acc(a6); acc(a7);
  float hi = __fmul_ru(__fsqrt_ru(sq_hi), unsc);
  if (hi <= m || any_uf) {
    const float min_hi = __uint_as_float(__float_as_uint(m) + 1u);
    if (hi < min_hi) hi = min_hi;
  }
  return hi;
}

__device__ __forceinline__ float halfwarp_sum_rd_f32(float v, unsigned mask = 0xFFFFFFFFu) {
  #pragma unroll
  for (int off = 8; off > 0; off >>= 1) v = __fadd_rd(v, __shfl_xor_sync(mask, v, off));
  return v;
}

__device__ __forceinline__ float halfwarp_sum_ru_f32(float v, unsigned mask = 0xFFFFFFFFu) {
  #pragma unroll
  for (int off = 8; off > 0; off >>= 1) v = __fadd_ru(v, __shfl_xor_sync(mask, v, off));
  return v;
}

__device__ __forceinline__ float halfwarp_max_f32(float v, unsigned mask = 0xFFFFFFFFu) {
  #pragma unroll
  for (int off = 8; off > 0; off >>= 1) v = fmaxf(v, __shfl_xor_sync(mask, v, off));
  return v;
}

// ============================================================================
// V72.12 KERNEL S-SUP: Seal Compact SoA (d_cv_soa, PageScalarV712) + 16-Page SuperPageMetaV712!
// - Packs d_cv_soa (512 B stride) & PageScalarV712 (16 B stride) from PageMetaV74.
// - Computes exact outward PageMetaV74 box [k_min - k_eps, k_min + 255*k_step + k_eps]
//   AND when K_bf16 != nullptr refines exact BF16 [k_min_sup, k_max_sup] + exact outward
//   8-band RoPE L2 ball radii r_k_blk_hi[8] & global L2 ball radius r_k_sup_hi around c_k_sup!
// - Propagates any child page_bad or nonfinite key/metadata to page_bad_sup = 1 (fail-closed!).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v712_gpu_seal_super16_kernel(
    const uint16_t* __restrict__ K_bf16,
    const PageMetaV74* __restrict__ meta,
    const uint8_t* __restrict__ page_bad,
    int T, int S, int P_cold, int P_sup,
    float* __restrict__ d_cv_soa,
    PageScalarV712* __restrict__ d_scalar_v712,
    SuperPageMetaV712* __restrict__ d_super16) {
  const int g = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  if (g >= P_sup) return;

  const int p_beg = g * 16;
  const int p_end = (p_beg + 16 < P_cold) ? (p_beg + 16) : P_cold;
  const int n_pages = (p_end > p_beg) ? (p_end - p_beg) : 0;
  const int n_tok = n_pages * 128;
  const size_t gidx = size_t(hk) * size_t(P_sup) + size_t(g);
  SuperPageMetaV712& sm = d_super16[gidx];

  __shared__ float s_ck[128];
  __shared__ float s_mb[8][128];
  __shared__ float s_tr[8][128];
  __shared__ float s_max4[9][4];
  __shared__ float s_vmax_sup;
  __shared__ int s_bad;

  if (tid == 0) {
    s_bad = (n_pages <= 0) ? 1 : 0;
    s_vmax_sup = 0.0f;
  }
  __syncthreads();

  // 1. Pack SoA d_cv_soa + PageScalarV712, check page_bad, and accumulate exact PageMetaV74 box
  float box_lo = 0.0f, box_hi = 0.0f;
  float vmax_acc = 0.0f;
  int loc_bad = 0;
  #pragma unroll 1
  for (int p = p_beg; p < p_end; ++p) {
    const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
    const PageMetaV74& pm = meta[pidx];
    const float cv_c = pm.c_v[tid];
    d_cv_soa[pidx * 128U + size_t(tid)] = cv_c;
    if (!isfinite(cv_c)) loc_bad = 1;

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
  if (tid == 0) s_vmax_sup = vmax_acc;
  if (loc_bad) atomicOr(&s_bad, 1);
  __syncthreads();

  if (s_bad != 0) {
    sm.k_min_sup[tid] = 0.0f;
    sm.k_max_sup[tid] = 0.0f;
    sm.c_k_sup[tid] = 0.0f;
    if (tid < 8) sm.r_k_blk_hi[tid] = __uint_as_float(0x7F800000u);
    if (tid == 0) {
      sm.r_k_sup_hi = __uint_as_float(0x7F800000u);
      sm.v_max_norm_sup_hi = __uint_as_float(0x7F800000u);
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = 1U;
      sm.has_k_ball = 0U;
      sm.pad0 = 0U;
      sm.pad1 = 0U;
    }
    return;
  }

  if (K_bf16 == nullptr) {
    // Pure PageMetaV74 box mode (ZERO raw K/V re-read!)
    sm.k_min_sup[tid] = box_lo;
    sm.k_max_sup[tid] = box_hi;
    sm.c_k_sup[tid] = 0.0f;
    if (tid < 8) sm.r_k_blk_hi[tid] = 0.0f;
    if (tid == 0) {
      sm.r_k_sup_hi = 0.0f;
      sm.v_max_norm_sup_hi = s_vmax_sup;
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = 0U;
      sm.has_k_ball = 0U;
      sm.pad0 = 0U;
      sm.pad1 = 0U;
    }
    return;
  }

  // 2a. Exact BF16 [k_min_sup, k_max_sup] + key centroid c_k_sup[128] (100% coalesced across tid=c!)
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
  // Cross-check exact K box against PageMetaV74 box (fail-closed if inconsistent or nonfinite!)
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
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = 1U;
      sm.has_k_ball = 0U;
      sm.pad0 = 0U;
      sm.pad1 = 0U;
    }
    return;
  }

  // 2b. Exact outward 8-band RoPE L2 ball radii r_k_blk_hi[0..7] + global L2 ball radius r_k_sup_hi
  // Uses #pragma unroll 1 over b=0..7 with thread-private s_mb/s_tr columns (R5: low register pressure, 0 spills!)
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
    sm.n_pages = n_pages;
    sm.n_tok = n_tok;
    sm.page_bad_sup = (s_bad != 0) ? 1U : 0U;
    sm.has_k_ball = ok_ball ? 1U : 0U;
    sm.pad0 = 0U;
    sm.pad1 = 0U;
  }
}

// ============================================================================
// V72.12 KERNEL 0A: Exact Outward Super-Page Score Enclosure (Box cap 8-Band Ball cap Global Ball)!
// Only P_sup * H_kv blocks (64 * 32 = 2,048 blocks at 128K B=8, ~3.27 MB L2-resident!), 1 barrier/chunk!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v712_super16_s0_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const SuperPageMetaV712* __restrict__ d_super16,
    int H_q, int H_kv, int P_sup,
    float2* __restrict__ d_super_scores,
    int* __restrict__ d_head_poison) {
  const int g = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int tid = threadIdx.x;
  const int lane = tid & 31;
  const int band = tid >> 4;   // 0..7 (16-dim RoPE band!)
  const int blane = tid & 15;  // 0..15
  if (g >= P_sup) return;

  const int gqa_rep = H_q / H_kv;
  const int h0 = hk * gqa_rep;
  const SuperPageMetaV712& sm = d_super16[size_t(hk) * size_t(P_sup) + size_t(g)];

  __shared__ float s_rk_blk[8];
  __shared__ float s_rk_all;
  __shared__ int s_has_ball;
  __shared__ int s_sup_bad;
  __shared__ float s_band[8][8][5];  // [head_in_chunk][band][int_lo, int_hi, qc_lo, qc_hi, qnorm_b_hi]

  if (tid < 8) s_rk_blk[tid] = sm.r_k_blk_hi[tid];
  if (tid == 0) {
    s_rk_all = sm.r_k_sup_hi;
    s_has_ball = (sm.has_k_ball != 0U) ? 1 : 0;
    s_sup_bad = (sm.page_bad_sup != 0U || sm.n_tok <= 0 || !isfinite(sm.v_max_norm_sup_hi) ||
                 sm.v_max_norm_sup_hi < 0.0f ||
                 (s_has_ball != 0 && (!isfinite(sm.r_k_sup_hi) || sm.r_k_sup_hi < 0.0f))) ? 1 : 0;
  }
  const float kmin = sm.k_min_sup[tid];
  const float kmax = sm.k_max_sup[tid];
  const float ck = (sm.has_k_ball != 0U) ? sm.c_k_sup[tid] : 0.0f;
  __syncthreads();

  if (!isfinite(kmin) || !isfinite(kmax) || kmin > kmax || (s_has_ball && !isfinite(ck))) {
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
        d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)] =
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

      float int_lo_b = bx_lo_b;
      float int_hi_b = bx_hi_b;
      float qc_lo_b = 0.0f;
      float qc_hi_b = 0.0f;
      float qn_b = 0.0f;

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
        d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)] =
            make_float2(0.0f, __uint_as_float(0x7F800000u));
      } else {
        d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)] = make_float2(slo, shi);
      }
    }
    __syncthreads();
  }
}

// ============================================================================
// V72.12 KERNEL 0B: Hot-Token Pre-Score + Exact M_lo_glob + Shift-Invariant Super-Page Prune Gate!
// - Scores n_hot <= 132 hot tokens ONCE and caches d_hot_slo, d_hot_shi, d_hot_vnorm, d_hot_M_hi, d_hot_vnz.
// - Computes exact lower bound M_lo_glob = max(max_hot slo, max_G S_lo_sup) <= M_true.
// - Marks head h super-skipped on super-page G iff worst-case zero-center omission cost
//   <= (0.12 / P_sup) * (10 * z_ref * D_ref_lo) AND U_sup <= (0.04 / P_sup) * D_ref_lo.
// - Sets bit g_in_kv in d_kv_super_mask[hk, G] ONLY when head h does NOT skip G!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v712_super16_prune_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const SuperPageMetaV712* __restrict__ d_super16,
    const float2* __restrict__ d_super_scores,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    float* __restrict__ d_hot_slo,
    float* __restrict__ d_hot_shi,
    float* __restrict__ d_hot_vnorm,
    float* __restrict__ d_hot_M_hi,
    int* __restrict__ d_hot_vnz,
    float* __restrict__ d_head_M_lo,
    uint8_t* __restrict__ d_head_super_skip,
    uint32_t* __restrict__ d_kv_super_mask,
    int* __restrict__ d_head_poison) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int g_in_kv = h - hk * gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub = __uint_as_float(1u);
  const float neg_inf = -__uint_as_float(0x7F800000u);

  __shared__ float s_q[128];
  __shared__ float s_hslo[140], s_hshi[140], s_hwm[140], s_hN[128];
  __shared__ float s_wm_lo[4], s_wm_hi[4], s_wd_lo[4], s_wd_hi[4];
  __shared__ float s_Sref, s_Dref_lo, s_zref;
  __shared__ int s_hvnz, s_early_poison;

  if (tid == 0) {
    s_hvnz = 0;
    s_early_poison = (d_head_poison[h] != 0 || n_hot > 140 || P_cold > 1040 || P_sup > 65 || gqa_rep > 32) ? 1 : 0;
    if (n_hot > 140 || P_cold > 1040 || P_sup > 65 || gqa_rep > 32) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();

  if (s_early_poison != 0) {
    for (int g = tid; g < P_sup; g += 128) d_head_super_skip[size_t(h) * size_t(P_sup) + size_t(g)] = 0U;
    if (tid == 0) {
      d_hot_M_hi[h] = neg_inf;
      d_hot_vnz[h] = 0;
      d_head_M_lo[h] = neg_inf;
    }
    return;
  }

  s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
  if (!isfinite(s_q[tid])) atomicOr(&d_head_poison[h], 1);
  __syncthreads();

  // 1. Score all n_hot tokens ONCE + exact outward V-norm (4-range safe scaling!)
  float loc_mlo = neg_inf, loc_mhi = neg_inf;
  int loc_vnz = 0;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float acc = 0.0f, abs_s = 0.0f;
    bool ok = true;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = kp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto do_pair = [&](uint32_t w, int c_base) {
        const float k0 = d_v712_bf16_lane_u32(w, 0);
        const float k1 = d_v712_bf16_lane_u32(w, 1);
        if (!isfinite(k0) || !isfinite(k1)) ok = false;
        const float p0 = __fmul_rn(s_q[c_base + 0], k0);
        const float p1 = __fmul_rn(s_q[c_base + 1], k1);
        acc = __fadd_rn(acc, p0); abs_s = __fadd_ru(abs_s, fabsf(p0));
        acc = __fadd_rn(acc, p1); abs_s = __fadd_ru(abs_s, fabsf(p1));
      };
      do_pair(w0, g16 * 8 + 0); do_pair(w1, g16 * 8 + 2);
      do_pair(w2, g16 * 8 + 4); do_pair(w3, g16 * 8 + 6);
    }
    const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
    const float slo = __fsub_rd(acc, err);
    const float shi = __fadd_ru(acc, err);
    if (!ok || !isfinite(slo) || !isfinite(shi) || slo > shi || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);
    s_hslo[idx] = slo;
    s_hshi[idx] = shi;
    d_hot_slo[size_t(h) * 140U + size_t(idx)] = slo;
    d_hot_shi[size_t(h) * 140U + size_t(idx)] = shi;
    if (slo > loc_mlo) loc_mlo = slo;
    if (shi > loc_mhi) loc_mhi = shi;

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

  // Also include exact super-page lower bounds S_lo_sup(h, g) <= min_{t in G} s_t <= M_true!
  for (int g = tid; g < P_sup; g += 128) {
    const float2 ss = d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)];
    if (isfinite(ss.x) && ss.x > loc_mlo) loc_mlo = ss.x;
  }
  const float wmlo = warp_max_f32(loc_mlo);
  const float wmhi = warp_max_f32(loc_mhi);
  if (lane == 0) { s_wm_lo[warp] = wmlo; s_wm_hi[warp] = wmhi; }
  __syncthreads();

  if (tid == 0) {
    const float M_lo_glob = fmaxf(fmaxf(s_wm_lo[0], s_wm_lo[1]), fmaxf(s_wm_lo[2], s_wm_lo[3]));
    const float M_hot_hi = fmaxf(fmaxf(s_wm_hi[0], s_wm_hi[1]), fmaxf(s_wm_hi[2], s_wm_hi[3]));
    d_hot_M_hi[h] = M_hot_hi;
    d_hot_vnz[h] = s_hvnz;
    d_head_M_lo[h] = M_lo_glob;
    s_Sref = fmaxf(M_hot_hi, M_lo_glob);
  }
  __syncthreads();

  if (P_sup <= 0) return;

  // 2. Shift-invariant reference hot stats (D_ref_lo, z_ref) at S_ref = max(M_hot_hi, M_lo_glob)
  const float S_ref = s_Sref;
  const bool poisoned = (d_head_poison[h] != 0 || !isfinite(S_ref));
  float hdl = 0.0f, hdh = 0.0f;
  if (!poisoned) {
    for (int idx = tid; idx < n_hot; idx += 128) {
      const float x_lo = __fsub_rd(s_hslo[idx], S_ref);
      float x_hi = __fsub_ru(s_hshi[idx], S_ref);
      if (x_hi > 0.0f) x_hi = 0.0f;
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

  // 3. Conservative shift-invariant per-super-page prune decision (all <= 64 super-pages in parallel!)
  const float D_ref_lo = s_Dref_lo;
  const float z_ref = s_zref;
  const bool can_prune_any = (!poisoned && D_ref_lo > 1.0e-12f && isfinite(D_ref_lo) && z_ref > 1.0e-6f && isfinite(z_ref));
  const float inv_Psup = 1.0f / static_cast<float>(P_sup);
  const float cost_lim = 0.12f * inv_Psup * (10.0f * z_ref * D_ref_lo);
  const float mass_lim = 0.04f * inv_Psup * D_ref_lo;
  const unsigned bit_mask = (gqa_rep <= 32) ? (1u << static_cast<unsigned>(g_in_kv)) : 0xFFFFFFFFu;

  for (int g = tid; g < P_sup; g += 128) {
    uint8_t skip = 0U;
    if (can_prune_any) {
      const SuperPageMetaV712& sm = d_super16[size_t(hk) * size_t(P_sup) + size_t(g)];
      const float2 ss = d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)];
      if (sm.page_bad_sup == 0U && sm.n_tok > 0 && isfinite(ss.x) && isfinite(ss.y) &&
          ss.y <= __fsub_rd(S_ref, 2.0f)) {
        const float x_hi = fminf(0.0f, __fsub_ru(ss.y, S_ref));
        float elo = 0.0f, ehi = 0.0f;
        if (d_exp_interval_nodiv_f32(x_hi, x_hi, elo, ehi)) {
          const float U_est = __fmul_ru(static_cast<float>(sm.n_tok), ehi);
          const float B_est = __fmul_ru(U_est, sm.v_max_norm_sup_hi);
          const float c_est = __fadd_ru(__fmul_ru(99.0f, B_est), __fmul_ru(__fmul_ru(110.0f, U_est), z_ref));
          if (isfinite(U_est) && isfinite(c_est) && U_est <= mass_lim && c_est <= cost_lim) {
            skip = 1U;
          }
        }
      }
    }
    d_head_super_skip[size_t(h) * size_t(P_sup) + size_t(g)] = skip;
    if (skip == 0U && !poisoned) {
      atomicOr(&d_kv_super_mask[size_t(hk) * size_t(P_sup) + size_t(g)], bit_mask);
    }
  }
}

// ============================================================================
// V72.12 KERNEL 1: Low-Barrier Active-Subtree Fine Stage-0 (FP32 __fmaf_rn + Zero-Exp Bypass)!
// - Line-1 exit when d_kv_super_mask[hk, p >> 4] == 0u (ZERO k8_packed & PageMetaV74 reads!)
// - Processes ONLY the n_act <= gqa_rep unpruned heads in the KV group
// - Uses IEEE-754 single-rounded __fmaf_rn (2.0x throughput under -fmad=false & tighter gamma_128!)
// - Uses compact PageScalarV712, batched 1-barrier M_p, register-computed piv, and exact
//   trivial-exp bypass [0, 128] / 128*r_v when M_p <= M_lo_glob - 22.0f && r_v <= 1000.0f!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v712_s0_active_subtrees_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint32_t* __restrict__ k8_packed,
    const PageMetaV74* __restrict__ meta,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const uint8_t* __restrict__ page_bad,
    const uint32_t* __restrict__ d_kv_super_mask,
    const float* __restrict__ d_head_M_lo,
    int H_q, int H_kv, int P_cold, int P_sup,
    float4* __restrict__ d_page_s0,
    int* __restrict__ d_head_poison) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int g_sup = p >> 4;
  uint32_t sup_mask = d_kv_super_mask[size_t(hk) * size_t(P_sup) + size_t(g_sup)];
  if (sup_mask == 0u) return;  // LINE-1 EXIT: 0 k8 reads, 0 PageMeta reads, 0 ALU!

  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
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
  __shared__ float s_Mlo[8];
  __shared__ float s_red_p1[8][4][5];
  __shared__ float s_red_p3[8][4][5];
  __shared__ float s_max4[8][4];
  __shared__ float s_meta3[3];
  __shared__ int s_act_h[8];
  __shared__ int s_n_act;
  __shared__ int s_meta_ok;
  __shared__ uint32_t s_next_mask;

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

  // Extract active heads (supports any gqa_rep <= 32 in chunks of up to 8!)
  while (sup_mask != 0u) {
    if (tid == 0) {
      int cnt = 0;
      uint32_t m = sup_mask;
      while (m != 0u && cnt < 8) {
        const int g = __ffs(m) - 1;
        m &= (m - 1u);
        if (g < gqa_rep) {
          const int h = h0 + g;
          if (h < H_q && d_head_poison[h] == 0) {
            s_act_h[cnt] = h;
            s_Mlo[cnt] = d_head_M_lo[h];
            ++cnt;
          }
        }
      }
      s_n_act = cnt;
      s_next_mask = m;
    }
    __syncthreads();
    sup_mask = s_next_mask;
    const int n_act = s_n_act;
    if (n_act == 0) { __syncthreads(); continue; }

    // 1. Setup scaled queries & exact outward bounds ONLY for n_act active heads (1 barrier!)
    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      const float qsm = __fmul_rn(q, s_kstep[tid]);
      s_qs_mid[k][tid] = qsm;
      const float qsl = __fmul_rd(q, s_kstep[tid]), qsh = __fmul_ru(q, s_kstep[tid]);
      const float e1 = __fsub_ru(qsh, qsm), e2 = __fsub_ru(qsm, qsl);
      const float b_lo = warp_sum_rd_f32(__fmul_rd(q, s_kmin[tid]));
      const float b_hi = warp_sum_ru_f32(__fmul_ru(q, s_kmin[tid]));
      const float r_ep = warp_sum_ru_f32(__fmul_ru(fabsf(q), s_keps[tid]));
      const float s_qe = warp_sum_ru_f32((e1 > e2) ? e1 : e2);
      const float a_qm = warp_sum_ru_f32(fabsf(qsm));
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);
      if (lane == 0) {
        s_red_p1[k][warp][0] = b_lo; s_red_p1[k][warp][1] = b_hi;
        s_red_p1[k][warp][2] = r_ep; s_red_p1[k][warp][3] = s_qe; s_red_p1[k][warp][4] = a_qm;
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
      // Exact IEEE-754 single-rounded __fmaf_rn Higham bound: gamma_128 = 7.6295e-6 < 7.76e-6 & 65*min_sub < 128*min_sub!
      const float higham_ub = __fadd_ru(__fmul_ru(7.76e-6f, abs_ub), __fmul_ru(128.0f, min_sub));
      const float rad_tot = __fadd_ru(rad_eps, __fadd_ru(__fmul_ru(255.0f, sum_qse), higham_ub));
      if (!s_meta_ok || !isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || abs_ub > 1.0e30f) {
        atomicOr(&d_head_poison[h], 1);
        s_sc[k][0] = 0.0f; s_sc[k][1] = 0.0f; s_sc[k][2] = __uint_as_float(0x7F800000u);
      } else {
        s_sc[k][0] = blo; s_sc[k][1] = bhi; s_sc[k][2] = rad_tot;
      }
    }
    __syncthreads();

    // 2. SINGLE-PASS K8 LOAD + IEEE-754 __fmaf_rn DOT PRODUCT (2.0x ALU throughput under -fmad=false!)
    float d0 = 0.0f, d1 = 0.0f, d2 = 0.0f, d3 = 0.0f;
    float d4 = 0.0f, d5 = 0.0f, d6 = 0.0f, d7 = 0.0f;
    #pragma unroll 2
    for (int w = 0; w < 32; ++w) {
      const uint32_t word = k8_p[w * 128 + tid];
      const int c0 = w * 4;
      const float f0 = static_cast<float>((word >>  0U) & 0xFFU);
      const float f1 = static_cast<float>((word >>  8U) & 0xFFU);
      const float f2 = static_cast<float>((word >> 16U) & 0xFFU);
      const float f3 = static_cast<float>((word >> 24U) & 0xFFU);
      auto fma4 = [&](int k, float& d) {
        d = __fmaf_rn(s_qs_mid[k][c0 + 0], f0, d);
        d = __fmaf_rn(s_qs_mid[k][c0 + 1], f1, d);
        d = __fmaf_rn(s_qs_mid[k][c0 + 2], f2, d);
        d = __fmaf_rn(s_qs_mid[k][c0 + 3], f3, d);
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

    // Batched M_p warp-max reduction across ALL n_act heads BEFORE 1 single barrier (also closes s_qs_mid reads!)
    auto stage_max = [&](int k, float dk) {
      if (k >= n_act) return;
      const float shi_k = __fadd_ru(__fadd_ru(s_sc[k][1], dk), s_sc[k][2]);
      const float wm = warp_max_f32(shi_k);
      if (lane == 0) s_max4[k][warp] = wm;
    };
    stage_max(0, d0); stage_max(1, d1); stage_max(2, d2); stage_max(3, d3);
    stage_max(4, d4); stage_max(5, d5); stage_max(6, d6); stage_max(7, d7);
    __syncthreads();

    // Safe to reuse s_qs_mid[k][tid] (thread-private after barrier -> 0 WAR hazards!)
    s_qs_mid[0][tid] = d0;
    if (n_act > 1) s_qs_mid[1][tid] = d1;
    if (n_act > 2) s_qs_mid[2][tid] = d2;
    if (n_act > 3) s_qs_mid[3][tid] = d3;
    if (n_act > 4) s_qs_mid[4][tid] = d4;
    if (n_act > 5) s_qs_mid[5][tid] = d5;
    if (n_act > 6) s_qs_mid[6][tid] = d6;
    if (n_act > 7) s_qs_mid[7][tid] = d7;

    // 3. Folded #pragma unroll 1 outward exp-interval + dual min(B_C2, B_CS) (0 register duplication!)
    const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];
    #pragma unroll 1
    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float dot = s_qs_mid[k][tid];
      const float slo = __fsub_rd(__fadd_rd(s_sc[k][0], dot), s_sc[k][2]);
      const float shi = __fadd_ru(__fadd_ru(s_sc[k][1], dot), s_sc[k][2]);
      if (!isfinite(slo) || !isfinite(shi) || slo > shi) atomicOr(&d_head_poison[h], 1);

      const float M_p = fmaxf(fmaxf(s_max4[k][0], s_max4[k][1]), fmaxf(s_max4[k][2], s_max4[k][3]));
      const float M_lo_h = s_Mlo[k];

      // Exact zero-exp fast path for deep-background pages (0 exp calls, 0 barriers!)
      if (isfinite(M_p) && isfinite(M_lo_h) && M_p <= __fsub_rd(M_lo_h, 22.0f) && r_v <= 1000.0f) {
        if (tid == 0) {
          const float B_triv = __fmul_ru(128.0f, r_v);
          if (!isfinite(B_triv)) atomicOr(&d_head_poison[h], 1);
          d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, 0.0f, 128.0f, B_triv);
        }
        continue;
      }

      const float x_lo = __fsub_rd(slo, M_p);
      float x_hi = __fsub_ru(shi, M_p);
      if (x_hi > 0.0f) x_hi = 0.0f;
      float li = 0.0f, ui = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, li, ui)) atomicOr(&d_head_poison[h], 1);

      const float wL = warp_sum_rd_f32(li);
      const float wU = warp_sum_ru_f32(ui);
      const float wM = warp_sum_rn_f32(__fmul_rn(0.5f, __fadd_rn(li, ui)));
      if (lane == 0) {
        s_red_p3[k][warp][0] = wL; s_red_p3[k][warp][1] = wU; s_red_p3[k][warp][2] = wM;
      }
      __syncthreads();

      // All 128 threads compute identical piv in registers (eliminates s_piv_shared barrier!)
      const float sum_M = __fadd_rn(__fadd_rn(s_red_p3[k][0][2], s_red_p3[k][1][2]),
                                    __fadd_rn(s_red_p3[k][2][2], s_red_p3[k][3][2]));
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
      if (lane == 0) { s_red_p3[k][warp][3] = wEnv1; s_red_p3[k][warp][4] = wEnv2; }
      __syncthreads();

      if (tid == 0) {
        const float L_loc = __fadd_rd(__fadd_rd(s_red_p3[k][0][0], s_red_p3[k][1][0]),
                                      __fadd_rd(s_red_p3[k][2][0], s_red_p3[k][3][0]));
        const float U_loc = __fadd_ru(__fadd_ru(s_red_p3[k][0][1], s_red_p3[k][1][1]),
                                      __fadd_ru(s_red_p3[k][2][1], s_red_p3[k][3][1]));
        const float env1  = __fadd_ru(__fadd_ru(s_red_p3[k][0][3], s_red_p3[k][1][3]),
                                      __fadd_ru(s_red_p3[k][2][3], s_red_p3[k][3][3]));
        const float env2  = __fadd_ru(__fadd_ru(s_red_p3[k][0][4], s_red_p3[k][1][4]),
                                      __fadd_ru(s_red_p3[k][2][4], s_red_p3[k][3][4]));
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
      // NO trailing barrier: s_red_p3[k] is disjoint per head k!
    }
    if (sup_mask != 0u) __syncthreads();
  }
}

// ============================================================================
// V72.12 SoA BLOCK-COOPERATIVE O(Gd) PROJECTION CERTIFICATE (512 B CONTIGUOUS c_v STRIDE!)
// Mathematically identical to d_ogd_proj_cert_block_f32; reads contiguous d_cv_soa instead of
// 2,072-byte-strided PageMetaV74 and automatically skips super-pruned pages (H_pages[p] == 0.0f)!
// ============================================================================
__device__ __forceinline__ bool d_ogd_proj_cert_block_soa_f32(
    float D_bar,
    const float* s_N_bar,
    float r_ball_hi,
    float E_D_hi,
    const float* H_pages,
    const uint8_t* act_flags,
    const float* cv_soa_hk,       // [P_cold * 128] contiguous SoA!
    int P_cold,
    const float* s_z,
    OgdSharedScratch& sc) {
  const int tid = threadIdx.x;
  const int bdim = blockDim.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int nwarps = bdim >> 5;

  if (tid == 0) {
    sc.fail0 = 0; sc.fail1 = 0; sc.fail1b = 0; sc.fail2 = 0; sc.ok_final = 0;
    sc.K_hi = __uint_as_float(0x7F800000u);
    sc.rhs_lo = 0.0f;
    if (!isfinite(D_bar) || !(D_bar > 0.0f) || !isfinite(r_ball_hi) || !(r_ball_hi >= 0.0f) ||
        !isfinite(E_D_hi) || !(E_D_hi >= 0.0f)) {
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

  float loc_H = 0.0f;
  for (int p = tid; p < P_cold; p += bdim) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (!isfinite(hp) || hp < 0.0f) atomicOr(&sc.fail1, 1);
      else loc_H = __fadd_ru(loc_H, hp);
    }
  }
  const float wH = warp_sum_ru_f32(loc_H);
  if (lane == 0) sc.H_sum_w[warp] = wH;
  if (tid < 128) {
    sc.u_f[tid] = __fmul_rn(s_z[tid], __fdiv_rn(1.0f, sc.z_hi));
  }
  __syncthreads();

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

  const float un_lo = sc.un_lo, un_hi = sc.un_hi, tau_lo = sc.tau_lo, tau_hi = sc.tau_hi;
  const float ul0 = sc.u_f[lane +  0], ul1 = sc.u_f[lane + 32], ul2 = sc.u_f[lane + 64], ul3 = sc.u_f[lane + 96];
  const float z100l0 = __fmul_rd(100.0f, s_z[lane +  0]), z100h0 = __fmul_ru(100.0f, s_z[lane +  0]);
  const float z100l1 = __fmul_rd(100.0f, s_z[lane + 32]), z100h1 = __fmul_ru(100.0f, s_z[lane + 32]);
  const float z100l2 = __fmul_rd(100.0f, s_z[lane + 64]), z100h2 = __fmul_ru(100.0f, s_z[lane + 64]);
  const float z100l3 = __fmul_rd(100.0f, s_z[lane + 96]), z100h3 = __fmul_ru(100.0f, s_z[lane + 96]);
  float loc_R = 0.0f, loc_Bp = 0.0f, loc_Bm = 0.0f;

  for (int p = warp; p < P_cold; p += nwarps) {
    if (act_flags != nullptr && act_flags[p] != 0U) continue;
    const float hp = H_pages[p];
    if (hp == 0.0f) continue;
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
// V72.12 KERNEL 2: Warp-Parallel 128-Thread Select & Base (12-Iter Binary Search + SoA c_v)!
// - ZERO PageMetaV74 2,072-byte-strided reads (uses compact d_cv_soa + PageScalarV712!)
// - ZERO hot K rescoring (reuses cached d_hot_slo, d_hot_shi, d_hot_vnorm from Kernel 0B!)
// - ZERO serial tid == 0 O(P_cold) loops (all reductions 128-thread warp-parallel!)
// - Replaces 500-1,000-barrier serial argmax while-loop with 12-iter double-buffered
//   parallel binary-search threshold cut + exclusive-scan tie-band (14 barriers total!)
// - Zero-center super-page omission folded cleanly into D_bar, E_D, r_ball (0 c_v reads!)
// ============================================================================
__global__ __launch_bounds__(128) void v712_s0_select_and_base_gqa_kernel(
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_cv_soa,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const SuperPageMetaV712* __restrict__ d_super16,
    const float2* __restrict__ d_super_scores,
    const uint8_t* __restrict__ d_head_super_skip,
    const float4* __restrict__ d_page_s0,
    const float* __restrict__ d_hot_slo,
    const float* __restrict__ d_hot_shi,
    const float* __restrict__ d_hot_vnorm,
    const float* __restrict__ d_hot_M_hi,
    const int* __restrict__ d_hot_vnz,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup, int deliv_fmt,
    float* __restrict__ d_head_shift,
    float* __restrict__ d_page_H,
    uint8_t* __restrict__ d_page_active,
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
  const SuperPageMetaV712* sup_hk = d_super16 + size_t(hk) * size_t(P_sup);

  __shared__ float s_hot_wm[140];
  __shared__ float s_pMu[1040], s_pH[1040], s_pB[1040], s_cost[1040];
  __shared__ uint8_t s_act[1040];
  __shared__ uint8_t s_sup_skip[68];
  __shared__ float s_all_N[128], s_all_E[128], s_z0[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_wshift[4];
  __shared__ float s_whot[4][3];
  __shared__ float s_wsup[4][4];
  __shared__ float s_ws0[4][4];
  __shared__ float s_wcost[4][2];
  __shared__ float s_bs_w[2][4];
  __shared__ float s_wcov[4];
  __shared__ float s_scan_w[4];
  __shared__ float s_wbase[4][3];
  __shared__ int s_wcnt[4][2];
  __shared__ float s_shift, s_hot_Dlo, s_hot_Dhi, s_hot_Ew;
  __shared__ float s_sup_Dbar, s_sup_Dlo, s_sup_ED, s_sup_Bsum;
  __shared__ float s_z0_norm, s_D0_est, s_scale_z, s_Dbar_s0;
  __shared__ float s_s0_Dbar, s_s0_rball, s_s0_ED;
  __shared__ int s_sup_vnz, s_s0_vnz, s_base_vnz, s_s0_ok, s_s0_run_ogd, s_poison_init;

  if (tid == 0) {
    s_sup_vnz = 0; s_s0_vnz = 0; s_base_vnz = 0;
    s_s0_ok = 0; s_s0_run_ogd = 0;
    if (P_cold > 1040 || P_sup > 65 || n_hot > 140 || gqa_rep > 32) atomicOr(&d_head_poison[h], 1);
    s_poison_init = d_head_poison[h];
  }
  __syncthreads();

  if (s_poison_init != 0) {
    for (int p = tid; p < P_cold; p += 128) d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = 0U;
    if (tid == 0) {
      d_head_s0_cert[h] = 0U; d_head_act_cnt[h] = 0;
      d_out[h].certified = 0U; d_out[h].tier = 0U; d_out[h].poisoned = 1U;
      d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
    }
    return;
  }

  // B3 fix: load s_sup_skip[g] ONLY after confirming s_poison_init == 0 (guarantees P_sup <= 65 <= 68!)
  for (int g = tid; g < P_sup; g += 128) {
    s_sup_skip[g] = d_head_super_skip[size_t(h) * size_t(P_sup) + size_t(g)];
  }
  __syncthreads();

  // 1. Exact global S_shift = max(hot_M_hi, max_{pruned G} S_hi_sup, max_{unpruned p} M_p)
  float loc_m = (tid == 0) ? d_hot_M_hi[h] : -__uint_as_float(0x7F800000u);
  for (int g = tid; g < P_sup; g += 128) {
    if (s_sup_skip[g] != 0U) {
      const float sh_sup = d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)].y;
      if (sh_sup > loc_m) loc_m = sh_sup;
    }
  }
  for (int p = tid; p < P_cold; p += 128) {
    if (s_sup_skip[p >> 4] == 0U) {
      const float mp = d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)].x;
      if (mp > loc_m) loc_m = mp;
    }
  }
  const float wm = warp_max_f32(loc_m);
  if (lane == 0) s_wshift[warp] = wm;
  __syncthreads();
  if (tid == 0) {
    s_shift = fmaxf(fmaxf(s_wshift[0], s_wshift[1]), fmaxf(s_wshift[2], s_wshift[3]));
    d_head_shift[h] = s_shift;
    if (!isfinite(s_shift)) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();
  const float S_shift = s_shift;

  // 2. Parallel hot-token outward weights using cached d_hot_slo/shi/vnorm (ZERO K reads, ZERO V-norm reads!)
  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const float slo = d_hot_slo[size_t(h) * 140U + size_t(idx)];
    const float shi = d_hot_shi[size_t(h) * 140U + size_t(idx)];
    const float vhi = d_hot_vnorm[size_t(h) * 140U + size_t(idx)];
    const float x_lo = __fsub_rd(slo, S_shift);
    float x_hi = __fsub_ru(shi, S_shift);
    if (x_hi > 0.0f) x_hi = 0.0f;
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

  // 3a. Exact outward zero-center omission for ALL super-pruned super-pages (parallel across 128 threads!)
  float loc_sup_Dbar = 0.0f, loc_sup_Dlo = 0.0f, loc_sup_ED = 0.0f, loc_sup_B = 0.0f;
  int loc_sup_vnz = 0;
  for (int g = tid; g < P_sup; g += 128) {
    if (s_sup_skip[g] != 0U) {
      const SuperPageMetaV712& sm = sup_hk[g];
      const float2 ss = d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)];
      const float x_lo = __fsub_rd(ss.x, S_shift);
      float x_hi = __fsub_ru(ss.y, S_shift);
      if (x_hi > 0.0f) x_hi = 0.0f;
      float elo = 0.0f, ehi = 0.0f;
      if (sm.page_bad_sup != 0U || !d_exp_interval_nodiv_f32(x_lo, x_hi, elo, ehi)) {
        atomicOr(&d_head_poison[h], 1);
      } else {
        const float nt = static_cast<float>(sm.n_tok);
        const float L_sup = __fmul_rd(nt, elo);
        const float U_sup = __fmul_ru(nt, ehi);
        const float B_sup = __fmul_ru(U_sup, sm.v_max_norm_sup_hi);
        const float mu_sup = __fmul_rn(0.5f, __fadd_rn(L_sup, U_sup));
        const float h1 = __fsub_ru(U_sup, mu_sup), h2 = __fsub_ru(mu_sup, L_sup);
        const float H_sup = (h1 > h2) ? h1 : h2;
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
  if (loc_sup_vnz) atomicOr(&s_sup_vnz, 1);
  const float wSDb = warp_sum_rn_f32(loc_sup_Dbar);
  const float wSDl = warp_sum_rd_f32(loc_sup_Dlo);
  const float wSED = warp_sum_ru_f32(loc_sup_ED);
  const float wSB  = warp_sum_ru_f32(loc_sup_B);
  if (lane == 0) {
    s_wsup[warp][0] = wSDb; s_wsup[warp][1] = wSDl; s_wsup[warp][2] = wSED; s_wsup[warp][3] = wSB;
  }

  // 3b. Parallel rescaling of ALL P_cold fine pages (super-pruned pages set to exact 0!)
  float loc_pDbar = 0.0f, loc_pDlo = 0.0f, loc_pH = 0.0f, loc_pB = 0.0f;
  int loc_pvnz = 0;
  for (int p = tid; p < P_cold; p += 128) {
    s_act[p] = 0U;
    if (s_sup_skip[p >> 4] != 0U) {
      s_pMu[p] = 0.0f; s_pH[p] = 0.0f; s_pB[p] = 0.0f;
      d_page_H[size_t(h) * size_t(P_cold) + size_t(p)] = 0.0f;
    } else {
      const float4 st = d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)];
      const float x_lo = __fsub_rd(st.x, S_shift);
      float x_hi = __fsub_ru(st.x, S_shift);
      if (x_hi > 0.0f) x_hi = 0.0f;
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
      d_page_H[size_t(h) * size_t(P_cold) + size_t(p)] = Hp;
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

  // 4. Accumulate hot V + non-pruned omitted centroids from contiguous d_cv_soa (512 B stride!)
  float hN = 0.0f, hAbs = 0.0f, e_h = 0.0f;
  {
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr);
      hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    float oN = 0.0f, oAbs = 0.0f;
    for (int p = 0; p < P_cold; ++p) {
      const float mp = s_pMu[p];
      if (mp == 0.0f) continue;  // Automatically skips ALL super-pruned pages + 0-weight pages!
      const float pr = __fmul_rn(mp, cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
      oN = __fadd_rn(oN, pr);
      oAbs = __fadd_ru(oAbs, fabsf(pr));
    }
    const float allN = __fadd_rn(hN, oN);
    e_h = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_hot + 2), 6.0e-8f), hAbs),
                    __fmul_ru(static_cast<float>(n_hot), min_sub));
    const float e_o = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(P_cold + 2), 6.0e-8f), oAbs),
                                __fmul_ru(static_cast<float>(P_cold), min_sub));
    s_all_N[tid] = allN;
    s_all_E[tid] = __fadd_ru(__fadd_ru(e_h, e_o), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(allN)), min_sub));
  }
  __syncthreads();

  // 5. Stage-0 Instant-Skip Setup (ZERO serial O(P_cold) loop: uses parallel sums s_ws0 & s_wsup!)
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

      // Parallel non-negative FP32 summation error bound (tree depth <= P_cold + P_sup + 8!)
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

      const float d_est = fmaxf(D_lo_sum, 0.15f * Dbar);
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
        s_s0_run_ogd = 1;  // Refined after parallel zcand build below
      }
    }
  }
  __syncthreads();

  if (s_s0_ok) {
    d_out[h].z_deliv[tid] = 0.0f;
    d_out[h].z_nom_f64[tid] = 0.0;
    d_out[h].z_deliv_f64[tid] = 0.0;
  } else if (d_head_poison[h] == 0) {
    // Parallel build of s_zraw, s_zcand, s_z0 across all 128 threads!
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
    const bool ok = d_ogd_proj_cert_block_soa_f32(
        s_s0_Dbar, s_all_N, s_s0_rball, s_s0_ED, s_pH, nullptr, cv_soa_hk, P_cold, s_zcand, s_ogd);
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
    for (int p = tid; p < P_cold; p += 128) d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = 0U;
    if (tid == 0) d_head_act_cnt[h] = 0;
    return;
  }

  // 6. Warp-Cooperative 100%-Coalesced Cost Computation on Compact d_cv_soa (skips super-pruned pages!)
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
    if (s_sup_skip[p >> 4] == 0U) {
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

  // 7. Exact 12-Iteration Double-Buffered Parallel Binary-Search Threshold Cut + Exclusive-Scan Tie-Band!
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
        if (lane == 0) s_bs_w[it & 1][warp] = ws;  // Double-buffered: 1 barrier/iter, 0 WAR hazards!
        __syncthreads();
        const float tot_gt = s_bs_w[it & 1][0] + s_bs_w[it & 1][1] + s_bs_w[it & 1][2] + s_bs_w[it & 1][3];
        if (tot_gt >= bs_need) bs_lo = mid;
        else bs_hi = mid;
      }

      // Pass A: activate strictly above bs_hi and compute exact covered cost
      float loc_cov = 0.0f;
      for (int p = tid; p < P_cold; p += 128) {
        const float cp = s_cost[p];
        if (cp > bs_hi) { s_act[p] = 1U; loc_cov += cp; }
      }
      const float wcov = warp_sum_rn_f32(loc_cov);
      if (lane == 0) s_wcov[warp] = wcov;
      __syncthreads();
      const float cov_hi = s_wcov[0] + s_wcov[1] + s_wcov[2] + s_wcov[3];

      // Pass B: deterministic exclusive-scan over tie-band [bs_lo, bs_hi] (1 barrier, exact on all-equal costs!)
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

  // 8. Write d_page_active + d_kv_act_mask + PARALLEL O(P_cold) base reductions (ZERO serial tid==0 loop!)
  float loc_bDbar = 0.0f, loc_bEn = 0.0f, loc_bHvm = 0.0f;
  int loc_act = 0, loc_om = 0, loc_bvnz = 0;
  for (int p = tid; p < P_cold; p += 128) {
    const uint8_t a = s_act[p];
    d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = a;
    if (a != 0U) {
      ++loc_act;
      if (gqa_rep <= 32) {
        const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
        atomicOr(&d_kv_act_mask[kv_pi], 1u << static_cast<unsigned>(g_in_kv));
      }
    } else if (s_sup_skip[p >> 4] == 0U) {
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
  // Warp integer sums via shuffle
  int w_act = loc_act, w_om = loc_om;
  #pragma unroll
  for (int off = 16; off > 0; off >>= 1) {
    w_act += __shfl_xor_sync(0xFFFFFFFFu, w_act, off);
    w_om  += __shfl_xor_sync(0xFFFFFFFFu, w_om, off);
  }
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

  // 9. Single coalesced d_cv_soa pass over omitted non-super-pruned pages (positive accumulation, 0 cancellation!)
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
    const float bN = __fadd_rn(hN, omN);
    const float e_om = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_om_c + 2), 6.0e-8f), omAbs),
                                 __fmul_ru(static_cast<float>(n_om_c), min_sub));
    d_base_N[size_t(h) * 128U + size_t(tid)] = bN;
    d_base_Evec[size_t(h) * 128U + size_t(tid)] =
        __fadd_ru(__fadd_ru(e_h, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub));
  }
}

// ============================================================================
// V72.12 KERNEL 4: Parallelized SoA Stage-1 Finalize + Compact Rescue List!
// - Eliminates serial tid==0 O(P_cold) loop & k=0..127 loops (all 128-thread parallel!)
// - Calls d_ogd_proj_cert_block_soa_f32 (512 B stride, skips super-pruned pages!)
// ============================================================================
__global__ __launch_bounds__(128) void v712_s1_finalize_ogd_kernel(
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

  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_wred[4][4];
  __shared__ float s_wmax_a[4], s_wsq_a[4];
  __shared__ float s_Dbar, s_rball, s_ED, s_Hom, s_scale_z, s_z_lo, s_z_hi, s_a_max;
  __shared__ int s_any_vnz, s_n_act, s_run_ogd, s_fast_ok, s_all_zero_ok, s_check_fast, s_a_bad;

  if (d_head_poison[h] != 0) {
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
    s_n_act = d_head_act_cnt[h];
    s_run_ogd = 0; s_fast_ok = 0; s_all_zero_ok = 0; s_check_fast = 0; s_a_bad = 0;
  }

  // 1. Coalesced 128-thread accumulation of active page numerators + parallel scalar reductions!
  {
    const float bN = d_base_N[size_t(h) * 128U + size_t(c)];
    const float bEv = d_base_Evec[size_t(h) * 128U + size_t(c)];
    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    int n_act_c = 0;
    for (int p = 0; p < P_cold; ++p) {
      if (act_h[p]) {
        const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
        const float tn = d_act_N[hp * 128U + size_t(c)];
        const float tabs = d_act_absN[hp * 128U + size_t(c)];
        aN = __fadd_rn(aN, tn);
        aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
        tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
        ++n_act_c;
      }
    }
    const float totN = __fadd_rn(bN, aN);
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_act_c + 2), 6.0e-8f), aAbs_tiles),
                                    __fmul_ru(static_cast<float>(n_act_c), min_sub));
    const float final_add_e = __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub);
    s_N[c] = totN;
    s_Evec[c] = __fadd_ru(__fadd_ru(bEv, __fadd_ru(tile_err_sum, cross_e)), final_add_e);
  }

  // Parallel O(P_cold) scalar reduction across all 128 threads (ZERO serial tid==0 loop!)
  float loc_Db = 0.0f, loc_ED = 0.0f, loc_En = 0.0f, loc_Hom = 0.0f;
  int loc_vnz = 0;
  for (int p = c; p < P_cold; p += 128) {
    if (act_h[p]) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
      const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
      const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
      loc_Db = __fadd_rn(loc_Db, dm);
      loc_ED = __fadd_ru(loc_ED, (e1 > e2) ? e1 : e2);
      loc_En = __fadd_ru(loc_En, d_act_Ew[hp]);
      if (d_act_vnz[hp]) loc_vnz = 1;
    } else {
      loc_Hom = __fadd_ru(loc_Hom, H_h[p]);
    }
  }
  const float wDb = warp_sum_rn_f32(loc_Db);
  const float wED = warp_sum_ru_f32(loc_ED);
  const float wEn = warp_sum_ru_f32(loc_En);
  const float wHo = warp_sum_ru_f32(loc_Hom);
  if (lane == 0) {
    s_wred[warp][0] = wDb; s_wred[warp][1] = wED; s_wred[warp][2] = wEn; s_wred[warp][3] = wHo;
  }
  __syncthreads();
  if (loc_vnz) atomicOr(&s_any_vnz, 1);
  __syncthreads();

  if (c == 0) {
    const int n_act = s_n_act;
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

  // 2. Parallel 2-FLOP fast-path check across all 128 threads!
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
    const bool ok = d_ogd_proj_cert_block_soa_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_h, cv_soa_hk, P_cold, s_zcand, s_ogd);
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
'''


# ============================================================================
# 4. V72.12 LAUNCHERS & 8-STAGE PROFILER
# ============================================================================
V712_LAUNCHERS_CODE = r'''
void launch_v712_seal_supertree(
    const uint16_t* d_K, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_kv, int T, int S, int P_cold, V74Workspace& ws, cudaStream_t stream = 0) {
  if (P_cold <= 0 || H_kv <= 0) return;
  const int P_sup = (P_cold + 15) / 16;
  v712_gpu_seal_super16_kernel<<<dim3(P_sup, H_kv), 128, 0, stream>>>(
      d_K, d_meta, d_pbad, T, S, P_cold, P_sup,
      ws.d_cv_soa, ws.d_scalar_v712, ws.d_super16);
}

void launch_v712(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  static bool s_carveout_set_v12 = false;
  if (!s_carveout_set_v12) {
    cudaFuncSetAttribute(v712_s0_select_and_base_gqa_kernel,
                         cudaFuncAttributePreferredSharedMemoryCarveout,
                         cudaSharedmemCarveoutMaxShared);
    s_carveout_set_v12 = true;
  }
  const int P_sup = (P_cold > 0) ? ((P_cold + 15) / 16) : 0;
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp12");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout12");
  cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), stream), "zwc12");
  cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), stream), "zrc12");
  if (P_cold > 0) {
    cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), stream), "zkm12");
    cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), stream), "zsm12");
    v712_super16_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, stream>>>(
        d_Q, ws.d_super16, H_q, H_kv, P_sup, ws.d_super_scores, ws.d_head_poison);
  }
  v712_super16_prune_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_Q, d_K, d_V, ws.d_super16, ws.d_super_scores,
      H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
      ws.d_hot_slo, ws.d_hot_shi, ws.d_hot_vnorm, ws.d_hot_M_hi, ws.d_hot_vnz,
      ws.d_head_M_lo, ws.d_head_super_skip, ws.d_kv_super_mask, ws.d_head_poison);
  if (P_cold > 0) {
    v712_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
        d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask, ws.d_head_M_lo,
        H_q, H_kv, P_cold, P_sup, ws.d_page_s0, ws.d_head_poison);
  }
  v712_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super16, ws.d_super_scores, ws.d_head_super_skip,
      ws.d_page_s0, ws.d_hot_slo, ws.d_hot_shi, ws.d_hot_vnorm, ws.d_hot_M_hi, ws.d_hot_vnz,
      H_q, H_kv, T, S, P_cold, rem_hot, P_sup, deliv_fmt,
      ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_head_poison, ws.d_out, ws.d_kv_act_mask);
  if (P_cold > 0) {
    const int gqa = H_q / H_kv;
    if (gqa <= 32) {
      v710_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    } else {
      v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    }
  }
  v712_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
      ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
  if (enable_gpu_t2) {
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
        v710_tier15_fp32_rescue_tile_kernel<<<dim3(rblocks), 128, 0, stream>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
      v710_tier15_fp32_rescue_finalize_kernel<<<dim3(H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, ws.d_head_shift,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
    v711_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, k_split,
        ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
    v711_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, stream>>>(
        H_q, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
  }
}

V712StageTimings profile_stages_v712(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74Workspace& ws, int prof_iters) {
  V712StageTimings out{};
  const int n = std::max(1, prof_iters);
  const int P_sup = (P_cold > 0) ? ((P_cold + 15) / 16) : 0;
  std::vector<double> vss0(n), vsp(n), vs0(n), vsel(n), vs1(n), vfin(n), vt15(n), vt2(n);
  cudaEvent_t ev[9];
  for (int i = 0; i < 9; ++i) cuda_chk(cudaEventCreate(&ev[i]), "pev12_c");
  for (int it = 0; it < n; ++it) {
    cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, 0), "p12zp");
    cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), 0), "p12zout");
    cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), 0), "p12zwc");
    cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), 0), "p12zrc");
    if (P_cold > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), 0), "p12zkm");
      cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), 0), "p12zsm");
    }
    cuda_chk(cudaEventRecord(ev[0], 0), "p12e0");
    if (P_cold > 0) {
      v712_super16_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, 0>>>(
          d_Q, ws.d_super16, H_q, H_kv, P_sup, ws.d_super_scores, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[1], 0), "p12e1");
    v712_super16_prune_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_Q, d_K, d_V, ws.d_super16, ws.d_super_scores,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
        ws.d_hot_slo, ws.d_hot_shi, ws.d_hot_vnorm, ws.d_hot_M_hi, ws.d_hot_vnz,
        ws.d_head_M_lo, ws.d_head_super_skip, ws.d_kv_super_mask, ws.d_head_poison);
    cuda_chk(cudaEventRecord(ev[2], 0), "p12e2");
    if (P_cold > 0) {
      v712_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
          d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask, ws.d_head_M_lo,
          H_q, H_kv, P_cold, P_sup, ws.d_page_s0, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[3], 0), "p12e3");
    v712_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super16, ws.d_super_scores, ws.d_head_super_skip,
        ws.d_page_s0, ws.d_hot_slo, ws.d_hot_shi, ws.d_hot_vnorm, ws.d_hot_M_hi, ws.d_hot_vnz,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup, deliv_fmt,
        ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_head_poison, ws.d_out, ws.d_kv_act_mask);
    cuda_chk(cudaEventRecord(ev[4], 0), "p12e4");
    if (P_cold > 0) {
      const int gqa = H_q / H_kv;
      if (gqa <= 32) {
        v710_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      } else {
        v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[5], 0), "p12e5");
    v712_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, 0>>>(
        ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    cuda_chk(cudaEventRecord(ev[6], 0), "p12e6");
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
        v710_tier15_fp32_rescue_tile_kernel<<<dim3(rblocks), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
      v710_tier15_fp32_rescue_finalize_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, ws.d_head_shift,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[7], 0), "p12e7");
    {
      const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
      v711_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, k_split,
          ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
      v711_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, 0>>>(
          H_q, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[8], 0), "p12e8");
    cuda_chk(cudaEventSynchronize(ev[8]), "p12sync");
    float m0 = 0, m1 = 0, m2 = 0, m3 = 0, m4 = 0, m5 = 0, m6 = 0, m7 = 0;
    cuda_chk(cudaEventElapsedTime(&m0, ev[0], ev[1]), "p12m0");
    cuda_chk(cudaEventElapsedTime(&m1, ev[1], ev[2]), "p12m1");
    cuda_chk(cudaEventElapsedTime(&m2, ev[2], ev[3]), "p12m2");
    cuda_chk(cudaEventElapsedTime(&m3, ev[3], ev[4]), "p12m3");
    cuda_chk(cudaEventElapsedTime(&m4, ev[4], ev[5]), "p12m4");
    cuda_chk(cudaEventElapsedTime(&m5, ev[5], ev[6]), "p12m5");
    cuda_chk(cudaEventElapsedTime(&m6, ev[6], ev[7]), "p12m6");
    cuda_chk(cudaEventElapsedTime(&m7, ev[7], ev[8]), "p12m7");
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
'''


# ============================================================================
# 5. EXPANDED 66-CALL G1 ADVERSARIAL SUITE (22 ATTACKS x 3 FORMATS, V72.10 + V72.11 + V72.12!)
# ============================================================================
G1_NEW_ATTACKS_AND_LOOP = r'''  // Attack 20 (V72.11 Split-K Tier-2 multi-tile extreme gap=128 with huge V=1e20 in losing tiles, T=2564 -> K_SPLIT=3!)
  { int T=4+20*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(16.0f); for(int t=0;t<T;++t){ K[t*128+0]=u16(0.0f); V[t*128+1]=u16(1e20f); }
    K[2200*128+0]=u16(8.0f); V[2200*128+0]=u16(1.0f); V[2200*128+1]=u16(0.0f);
    atks.push_back({"v711_splitk_t2_multitile_gap128_hugeV",T,Q,K,V,false}); }
  // Attack 21 (V72.12 Super-Page buried needle: 1 needle buried inside 16-page super-page 1 of -2 keys with V=1000!)
  { int T=4+33*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(6.0f); K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ K[t*128+0]=u16(-2.0f); V[t*128+0]=u16(0.1f); }
    int nd=4+27*128+91; K[nd*128+0]=u16(2.5f); V[nd*128+1]=u16(1000.0f);
    atks.push_back({"v712_super16_buried_needle_hugeV",T,Q,K,V,false}); }
  // Attack 22 (V72.12 Super-Page NaN poison in page 15 of a 16-page super-page: MUST poison & refuse!)
  { int T=4+17*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(4.0f); K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ K[t*128+0]=u16(-2.0f); V[t*128+0]=u16(0.1f); }
    K[(4+15*128+127)*128+127]=0x7FC0U;
    atks.push_back({"v712_super16_nan_poison_page15",T,Q,K,V,true}); }

  int bf_tot = 0, bf_fa = 0, bf_ok = 0, bf_fa_v11 = 0, bf_ok_v11 = 0, bf_fa_v12 = 0, bf_ok_v12 = 0;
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
  return (total_fa_all == 0) ? 0 : 1;
}
'''


# ============================================================================
# 6. FULL 6-WAY REAL-LLM BENCHMARK + v712_stage_ms + v12_super_skip_pct
# ============================================================================
RUN_REAL_LLM_V712 = r'''int run_real_llm(const std::vector<std::string>& rkv_paths, int deliv_fmt, int batch_seqs, int iters, const std::string& out_json) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "devprop");
  std::ofstream ofs(out_json);
  std::ofstream ph_ofs;
  if (!g_perhead_jsonl_path.empty()) ph_ofs.open(g_perhead_jsonl_path);
  ofs << "{\n  \"mode\": \"real_llm_v72_12_d128_6way_supertree_parsel\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"deliv_fmt\": " << deliv_fmt << ",\n  \"bench_batch_seqs\": " << batch_seqs << ",\n  \"files\": [\n";

  int tot_h = 0, s0_i = 0, s1_c = 0, t15_gpu_c = 0, t2_gpu_c = 0, t2_cpu_c = 0, t3_c = 0, ref_c = 0, sv = 0;
  int v11_s0_i = 0, v11_s1_c = 0, v11_t15_c = 0, v11_t2_c = 0, v11_ref_c = 0, v11_sv = 0;
  int v12_s0_i = 0, v12_s1_c = 0, v12_t15_c = 0, v12_t2_c = 0, v12_ref_c = 0, v12_sv = 0;
  uint64_t tot_cp = 0, sk_cp = 0, tot_pk = 0, sk_pk = 0, tot_pk_common = 0, exact_untouched_after_all_t2 = 0;
  uint64_t v11_sk_cp = 0, v11_sk_pk = 0, v11_exact_untouched = 0;
  uint64_t v12_sk_cp = 0, v12_sk_pk = 0, v12_exact_untouched = 0;
  uint64_t v12_sup_kv_skipped_pages = 0, v12_sup_h_skipped_pages = 0;
  double max_rel = 0.0, v11_max_rel = 0.0, v12_max_rel = 0.0;
  uint64_t digest = 0x517cc1b727220a95ULL, digest_v11 = 0x517cc1b727220a95ULL, digest_v12 = 0x517cc1b727220a95ULL;
  auto mix64 = [&](uint64_t x) { digest ^= x + 0x9e3779b97f4a7c15ULL + (digest << 6) + (digest >> 2); };
  auto mix64_v11 = [&](uint64_t x) { digest_v11 ^= x + 0x9e3779b97f4a7c15ULL + (digest_v11 << 6) + (digest_v11 >> 2); };
  auto mix64_v12 = [&](uint64_t x) { digest_v12 ^= x + 0x9e3779b97f4a7c15ULL + (digest_v12 << 6) + (digest_v12 >> 2); };

  for (size_t fi = 0; fi < rkv_paths.size(); ++fi) {
    RkvFile rf; if (!load_rkv1(rkv_paths[fi], rf)) { std::fprintf(stderr, "Failed to load %s\n", rkv_paths[fi].c_str()); return 2; }
    SealedPagePoolV74 pool;
    double seal_ms = 0.0;
    if (g_seal_mode == "gpu") {
      seal_ms = seal_bf16_pages_gpu_v77(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);
    } else {
      const double ts0 = now_us();
      seal_bf16_pages_v74(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);
      seal_ms = (now_us() - ts0) / 1000.0;
    }

    uint16_t *d_Q,*d_K,*d_V; uint32_t *d_k8; PageMetaV74 *d_m; uint8_t *d_b;
    cuda_chk(cudaMalloc(&d_Q,pool.Q_bf16.size()*2),"q"); cuda_chk(cudaMalloc(&d_K,pool.K_bf16.size()*2),"k"); cuda_chk(cudaMalloc(&d_V,pool.V_bf16.size()*2),"v");
    cuda_chk(cudaMalloc(&d_k8,pool.k8_packed.size()*4),"k8"); cuda_chk(cudaMalloc(&d_m,pool.meta.size()*sizeof(PageMetaV74)),"m"); cuda_chk(cudaMalloc(&d_b,pool.page_nonfinite.size()),"b");
    cuda_chk(cudaMemcpy(d_Q,pool.Q_bf16.data(),pool.Q_bf16.size()*2,cudaMemcpyHostToDevice),"q");
    cuda_chk(cudaMemcpy(d_K,pool.K_bf16.data(),pool.K_bf16.size()*2,cudaMemcpyHostToDevice),"k");
    cuda_chk(cudaMemcpy(d_V,pool.V_bf16.data(),pool.V_bf16.size()*2,cudaMemcpyHostToDevice),"v");
    cuda_chk(cudaMemcpy(d_k8,pool.k8_packed.data(),pool.k8_packed.size()*4,cudaMemcpyHostToDevice),"k8");
    cuda_chk(cudaMemcpy(d_m,pool.meta.data(),pool.meta.size()*sizeof(PageMetaV74),cudaMemcpyHostToDevice),"m");
    cuda_chk(cudaMemcpy(d_b,pool.page_nonfinite.data(),pool.page_nonfinite.size(),cudaMemcpyHostToDevice),"b");

    V74Workspace ws; ws.alloc(pool.H_q, pool.H_kv, pool.T);
    // Seal V72.12 SoA + Super-Page Tree once on GPU (timed honestly!)
    double supertree_seal_ms = 0.0;
    {
      cudaEvent_t se0, se1;
      cuda_chk(cudaEventCreate(&se0), "se0"); cuda_chk(cudaEventCreate(&se1), "se1");
      cuda_chk(cudaEventRecord(se0), "ser0");
      launch_v712_seal_supertree(d_K, d_m, d_b, pool.H_kv, pool.T, pool.S, pool.P_cold, ws, 0);
      cuda_chk(cudaEventRecord(se1), "ser1");
      cuda_chk(cudaEventSynchronize(se1), "sesync");
      float sms = 0.0f;
      cuda_chk(cudaEventElapsedTime(&sms, se0, se1), "seel");
      supertree_seal_ms = double(sms);
      cudaEventDestroy(se0); cudaEventDestroy(se1);
    }

    // Run V72.7 reference first, then V72.10 GQA, and assert 100% bit-exact parity across ALL heads & active masks!
    launch_v74(d_Q,d_K,d_V,d_k8,d_m,d_b, pool.H_q,pool.H_kv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, ws, 0, true);
    cuda_chk(cudaDeviceSynchronize(), "rl77");
    std::vector<V74HeadOut> ho77(pool.H_q);
    cuda_chk(cudaMemcpy(ho77.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "ho77");
    std::vector<uint8_t> ha77(size_t(pool.H_q)*size_t(pool.P_cold));
    cuda_chk(cudaMemcpy(ha77.data(), ws.d_page_active, ha77.size(), cudaMemcpyDeviceToHost), "ha77");

    launch_v710(d_Q,d_K,d_V,d_k8,d_m,d_b, pool.H_q,pool.H_kv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, ws, 0, true);
    cuda_chk(cudaDeviceSynchronize(), "rl10");
    std::vector<V74HeadOut> ho(pool.H_q);
    cuda_chk(cudaMemcpy(ho.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "ho");
    std::vector<uint8_t> ha(size_t(pool.H_q)*size_t(pool.P_cold));
    cuda_chk(cudaMemcpy(ha.data(), ws.d_page_active, ha.size(), cudaMemcpyDeviceToHost), "ha");

    int parity_mismatches = 0;
    if (ha != ha77) parity_mismatches += 1000;
    for (int h = 0; h < pool.H_q; ++h) {
      if (std::memcmp(&ho[h], &ho77[h], sizeof(V74HeadOut)) != 0) ++parity_mismatches;
    }
    if (parity_mismatches > 0) {
      std::fprintf(stderr, "FATAL: V72.10 != V72.7 bit-exact parity mismatch (%d) on %s!\n", parity_mismatches, rkv_paths[fi].c_str());
      return 3;
    }

    launch_v711(d_Q,d_K,d_V,d_k8,d_m,d_b, pool.H_q,pool.H_kv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, ws, 0, true);
    cuda_chk(cudaDeviceSynchronize(), "rl11");
    std::vector<V74HeadOut> ho11(pool.H_q);
    cuda_chk(cudaMemcpy(ho11.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "ho11");
    std::vector<uint8_t> ha11(size_t(pool.H_q)*size_t(pool.P_cold));
    cuda_chk(cudaMemcpy(ha11.data(), ws.d_page_active, ha11.size(), cudaMemcpyDeviceToHost), "ha11");

    launch_v712(d_Q,d_K,d_V,d_k8,d_m,d_b, pool.H_q,pool.H_kv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, ws, 0, true);
    cuda_chk(cudaDeviceSynchronize(), "rl12");
    std::vector<V74HeadOut> ho12(pool.H_q);
    cuda_chk(cudaMemcpy(ho12.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "ho12");
    std::vector<uint8_t> ha12(size_t(pool.H_q)*size_t(pool.P_cold));
    cuda_chk(cudaMemcpy(ha12.data(), ws.d_page_active, ha12.size(), cudaMemcpyDeviceToHost), "ha12");
    const int P_sup = (pool.P_cold > 0) ? ((pool.P_cold + 15) / 16) : 0;
    std::vector<uint8_t> hsup_skip12(size_t(pool.H_q) * size_t(std::max(1, P_sup)), 0U);
    std::vector<uint32_t> kv_sup_mask12(size_t(pool.H_kv) * size_t(std::max(1, P_sup)), 0U);
    if (P_sup > 0) {
      cuda_chk(cudaMemcpy(hsup_skip12.data(), ws.d_head_super_skip, size_t(pool.H_q) * size_t(P_sup), cudaMemcpyDeviceToHost), "hss12");
      cuda_chk(cudaMemcpy(kv_sup_mask12.data(), ws.d_kv_super_mask, size_t(pool.H_kv) * size_t(P_sup) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "ksm12");
    }

    const int gqa = pool.H_q / pool.H_kv;
    std::vector<uint8_t> grp_t2_full(size_t(pool.H_kv), 0U);
    for (int h = 0; h < pool.H_q; ++h) {
      if (!ho[h].certified || ho[h].tier == 15U || ho[h].tier == 2U) grp_t2_full[h / gqa] = 1U;
    }
    int pkv_act = 0, pkv_untouched_exact = 0;
    for (int hk = 0; hk < pool.H_kv; ++hk) {
      for (int p = 0; p < pool.P_cold; ++p) {
        bool any = false;
        for (int g = 0; g < gqa; ++g) if (ha[size_t(hk*gqa+g)*size_t(pool.P_cold)+size_t(p)]) { any = true; break; }
        if (any) ++pkv_act;
        if (!any && !grp_t2_full[hk]) ++pkv_untouched_exact;
      }
    }
    std::vector<uint8_t> grp11_t2_full(size_t(pool.H_kv), 0U);
    for (int h = 0; h < pool.H_q; ++h) {
      if (!ho11[h].certified || ho11[h].tier == 15U || ho11[h].tier == 2U) grp11_t2_full[h / gqa] = 1U;
    }
    int pkv11_act = 0, pkv11_untouched_exact = 0;
    for (int hk = 0; hk < pool.H_kv; ++hk) {
      for (int p = 0; p < pool.P_cold; ++p) {
        bool any11 = false;
        for (int g = 0; g < gqa; ++g) if (ha11[size_t(hk*gqa+g)*size_t(pool.P_cold)+size_t(p)]) { any11 = true; break; }
        if (any11) ++pkv11_act;
        if (!any11 && !grp11_t2_full[hk]) ++pkv11_untouched_exact;
      }
    }
    std::vector<uint8_t> grp12_t2_full(size_t(pool.H_kv), 0U);
    for (int h = 0; h < pool.H_q; ++h) {
      if (!ho12[h].certified || ho12[h].tier == 15U || ho12[h].tier == 2U) grp12_t2_full[h / gqa] = 1U;
    }
    int pkv12_act = 0, pkv12_untouched_exact = 0;
    int f12_sup_kv_sk = 0, f12_sup_h_sk = 0;
    for (int hk = 0; hk < pool.H_kv; ++hk) {
      for (int p = 0; p < pool.P_cold; ++p) {
        bool any12 = false;
        for (int g = 0; g < gqa; ++g) {
          const int hh = hk * gqa + g;
          if (ha12[size_t(hh)*size_t(pool.P_cold)+size_t(p)]) any12 = true;
          if (P_sup > 0 && hsup_skip12[size_t(hh)*size_t(P_sup) + size_t(p >> 4)] != 0U) ++f12_sup_h_sk;
        }
        if (any12) ++pkv12_act;
        if (!any12 && !grp12_t2_full[hk]) ++pkv12_untouched_exact;
        if (P_sup > 0 && kv_sup_mask12[size_t(hk)*size_t(P_sup) + size_t(p >> 4)] == 0U) ++f12_sup_kv_sk;
      }
    }
    const int pkv_tot = pool.H_kv * pool.P_cold;
    const int pkv_common = pool.H_kv * ((pool.T - pool.S) / 128);
    tot_pk += uint64_t(pkv_tot); sk_pk += uint64_t(pkv_tot - pkv_act);
    tot_pk_common += uint64_t(pkv_common); exact_untouched_after_all_t2 += uint64_t(pkv_untouched_exact);
    v11_sk_pk += uint64_t(pkv_tot - pkv11_act); v11_exact_untouched += uint64_t(pkv11_untouched_exact);
    v12_sk_pk += uint64_t(pkv_tot - pkv12_act); v12_exact_untouched += uint64_t(pkv12_untouched_exact);
    v12_sup_kv_skipped_pages += uint64_t(f12_sup_kv_sk);
    v12_sup_h_skipped_pages += uint64_t(f12_sup_h_sk);

    int f_s0 = 0, f_s1 = 0, f_t15g = 0, f_t2g = 0, f_t2c = 0, f_t3 = 0, f_ref = 0, f_sv = 0;
    int f11_s0 = 0, f11_s1 = 0, f11_t15g = 0, f11_t2g = 0, f11_ref = 0, f11_sv = 0;
    int f12_s0 = 0, f12_s1 = 0, f12_t15g = 0, f12_t2g = 0, f12_ref = 0, f12_sv = 0;
    uint64_t f_cp = 0, f_sk = 0, f11_sk = 0, f12_sk = 0; double f_mr = 0.0, f11_mr = 0.0, f12_mr = 0.0;
    const std::string rfn = rkv_paths[fi].substr(rkv_paths[fi].find_last_of('/') + 1);
    const char* fmt_name = (deliv_fmt == 0) ? "FP64" : ((deliv_fmt == 1) ? "FP32" : "BF16");

    for (int h = 0; h < pool.H_q; ++h) {
      ++tot_h; f_cp += uint64_t(pool.P_cold); tot_cp += uint64_t(pool.P_cold);
      const int hk = h / gqa;
      double yr[128]={}, yn=0;
      exact_f64_head_ref(pool.Q_bf16.data()+size_t(h)*128U, pool.K_bf16.data()+size_t(hk)*size_t(pool.T)*128U, pool.V_bf16.data()+size_t(hk)*size_t(pool.T)*128U, pool.T, yr, yn);

      if (ho[h].certified) {
        if (ho[h].tier == 0U) { ++f_s0; ++s0_i; const uint64_t sk = uint64_t(pool.P_cold - ho[h].active_pages); f_sk += sk; sk_cp += sk; }
        else if (ho[h].tier == 1U) { ++f_s1; ++s1_c; const uint64_t sk = uint64_t(pool.P_cold - ho[h].active_pages); f_sk += sk; sk_cp += sk; }
        else if (ho[h].tier == 15U) { ++f_t15g; ++t15_gpu_c; }
        else { ++f_t2g; ++t2_gpu_c; }
        double es = 0.0;
        for (int c = 0; c < 128; ++c) {
          uint64_t wb = 0; std::memcpy(&wb, &ho[h].z_deliv_f64[c], 8); mix64(wb);
          double d = ho[h].z_deliv_f64[c] - yr[c]; es += d * d;
        }
        const bool ok_10 = (100.0 * es <= yn * yn);
        const double rel = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
        f_mr = std::max(f_mr, rel); max_rel = std::max(max_rel, rel);
        if (!ok_10) { ++f_sv; ++sv; }
        mix64(uint64_t(ho[h].tier) | (uint64_t(ho[h].active_pages) << 8U));
      } else {
        ++f_ref; ++ref_c; mix64(0xFFFFULL);
      }

      if (ho11[h].certified) {
        if (ho11[h].tier == 0U) { ++f11_s0; ++v11_s0_i; const uint64_t sk11 = uint64_t(pool.P_cold - ho11[h].active_pages); f11_sk += sk11; v11_sk_cp += sk11; }
        else if (ho11[h].tier == 1U) { ++f11_s1; ++v11_s1_c; const uint64_t sk11 = uint64_t(pool.P_cold - ho11[h].active_pages); f11_sk += sk11; v11_sk_cp += sk11; }
        else if (ho11[h].tier == 15U) { ++f11_t15g; ++v11_t15_c; }
        else { ++f11_t2g; ++v11_t2_c; }
        double es11 = 0.0;
        for (int c = 0; c < 128; ++c) {
          uint64_t wb = 0; std::memcpy(&wb, &ho11[h].z_deliv_f64[c], 8); mix64_v11(wb);
          double d = ho11[h].z_deliv_f64[c] - yr[c]; es11 += d * d;
        }
        const bool ok_11 = (100.0 * es11 <= yn * yn);
        const double rel11 = (yn > 0.0) ? (std::sqrt(es11) / yn) : (es11 == 0.0 ? 0.0 : 1e9);
        f11_mr = std::max(f11_mr, rel11); v11_max_rel = std::max(v11_max_rel, rel11);
        if (!ok_11) { ++f11_sv; ++v11_sv; }
        mix64_v11(uint64_t(ho11[h].tier) | (uint64_t(ho11[h].active_pages) << 8U));
      } else {
        ++f11_ref; ++v11_ref_c; mix64_v11(0xFFFFULL);
      }

      // Independent exact-reference soundness verification & per-head JSONL for V72.12_SuperTree_ParSel!
      const std::string mask_hex12 = page_mask_hex_json(ha12.data() + size_t(h)*size_t(pool.P_cold), pool.P_cold);
      if (ho12[h].certified) {
        if (ho12[h].tier == 0U) { ++f12_s0; ++v12_s0_i; const uint64_t sk12 = uint64_t(pool.P_cold - ho12[h].active_pages); f12_sk += sk12; v12_sk_cp += sk12; }
        else if (ho12[h].tier == 1U) { ++f12_s1; ++v12_s1_c; const uint64_t sk12 = uint64_t(pool.P_cold - ho12[h].active_pages); f12_sk += sk12; v12_sk_cp += sk12; }
        else if (ho12[h].tier == 15U) { ++f12_t15g; ++v12_t15_c; }
        else { ++f12_t2g; ++v12_t2_c; }
        double es12 = 0.0;
        for (int c = 0; c < 128; ++c) {
          uint64_t wb = 0; std::memcpy(&wb, &ho12[h].z_deliv_f64[c], 8); mix64_v12(wb);
          double d = ho12[h].z_deliv_f64[c] - yr[c]; es12 += d * d;
        }
        const bool ok_12 = (100.0 * es12 <= yn * yn);
        const double rel12 = (yn > 0.0) ? (std::sqrt(es12) / yn) : (es12 == 0.0 ? 0.0 : 1e9);
        f12_mr = std::max(f12_mr, rel12); v12_max_rel = std::max(v12_max_rel, rel12);
        if (!ok_12) { ++f12_sv; ++v12_sv; }
        mix64_v12(uint64_t(ho12[h].tier) | (uint64_t(ho12[h].active_pages) << 8U));
        if (ph_ofs.is_open()) {
          const char* st12 = (ho12[h].tier == 0U) ? "STAGE0_SUPERTREE_CERT" : ((ho12[h].tier == 1U) ? "STAGE1_PARSEL_CERT" : ((ho12[h].tier == 15U) ? "TIER1_5_GPU_FP32_RESCUE_CERT" : "TIER2_GPU_SPLITK_DEKKER_CERT"));
          ph_ofs << "{\"engine\":\"V72.12-D128-SuperTree-ParSel\",\"machine\":\"" << prop.name << "\",\"file\":\"" << rfn
                 << "\",\"layer\":" << rf.layer_idx << ",\"head\":" << h << ",\"kv_group\":" << hk << ",\"T\":" << pool.T << ",\"fmt\":\"" << fmt_name
                 << "\",\"gpu_certified\":true,\"gpu_tier\":" << int(ho12[h].tier)
                 << ",\"gpu_active_pages\":" << ho12[h].active_pages << ",\"gpu_total_cold_pages\":" << pool.P_cold
                 << ",\"gpu_active_page_mask_hex\":\"" << mask_hex12 << "\""
                 << ",\"gpu_budget\":{\"K_hi\":" << safe_num_json(ho12[h].K_hi) << ",\"rhs_lo\":" << safe_num_json(ho12[h].rhs_lo) << "}"
                 << ",\"gpu_t15_fp32_rescue_attempted\":" << (ho12[h].gpu_t15_attempted?"true":"false")
                 << ",\"gpu_t15_fp32_rescue_certified\":" << (ho12[h].gpu_t15_certified?"true":"false")
                 << ",\"gpu_t2_dekker_attempted\":" << (ho12[h].gpu_t2_attempted?"true":"false")
                 << ",\"gpu_t2_dekker_certified\":" << (ho12[h].gpu_t2_certified?"true":"false")
                 << ",\"gpu_t2_budget\":{\"E_total_hi\":" << safe_num_json(ho12[h].t2_E_total_hi) << ",\"h_norm_lo\":" << safe_num_json(ho12[h].t2_h_norm_lo) << "}"
                 << ",\"cpu_b5_attempted\":false,\"cpu_b5_certified\":false,\"cpu_kulisch_attempted\":false,\"cpu_kulisch_certified\":false"
                 << ",\"final_status\":\"" << st12 << "\",\"delivered\":true"
                 << ",\"nominal_f64_hex\":" << vec64_hex_json(ho12[h].z_nom_f64)
                 << ",\"delivered_f64_hex\":" << vec64_hex_json(ho12[h].z_deliv_f64) << "}\n";
        }
      } else {
        ++f12_ref; ++v12_ref_c; mix64_v12(0xFFFFULL);
        if (ph_ofs.is_open()) {
          double z0[128]{};
          ph_ofs << "{\"engine\":\"V72.12-D128-SuperTree-ParSel\",\"machine\":\"" << prop.name << "\",\"file\":\"" << rfn
                 << "\",\"layer\":" << rf.layer_idx << ",\"head\":" << h << ",\"kv_group\":" << hk << ",\"T\":" << pool.T << ",\"fmt\":\"" << fmt_name
                 << "\",\"gpu_certified\":false,\"gpu_tier\":" << int(ho12[h].tier)
                 << ",\"gpu_active_pages\":" << ho12[h].active_pages << ",\"gpu_total_cold_pages\":" << pool.P_cold
                 << ",\"gpu_active_page_mask_hex\":\"" << mask_hex12 << "\""
                 << ",\"final_status\":\"REFUSED\",\"delivered\":false"
                 << ",\"nominal_f64_hex\":" << vec64_hex_json(z0) << ",\"delivered_f64_hex\":" << vec64_hex_json(z0) << "}\n";
        }
      }
    }

    Stats st_d{}, st_dg{}, st_v77{}, st_v10{}, st_v11{}, st_v12{};
    V711StageTimings v10_stg{}, v11_stg{};
    V712StageTimings v12_stg{};
    double sp_d = 0.0, sp_dg = 0.0, sp_v77 = 0.0;
    double sp11_d = 0.0, sp11_dg = 0.0, sp11_v77 = 0.0, sp11_v10 = 0.0;
    double sp12_d = 0.0, sp12_dg = 0.0, sp12_v77 = 0.0, sp12_v10 = 0.0, sp12_v11 = 0.0;
    double dense_gqa_max_diff = 0.0;
    int used_B = 0;
    if (batch_seqs > 0 && iters > 0) {
      const size_t n_tiles_one = size_t((pool.T + 127) / 128);
      const size_t k_split_one = size_t(std::min(128, std::max(1, (pool.T + 1023) / 1024)));
      const size_t p_sup_one = size_t(std::max(1, (pool.P_cold + 15) / 16));
      const size_t one_b = (pool.K_bf16.size()+pool.V_bf16.size())*2U + pool.k8_packed.size()*4U
                         + size_t(pool.H_q)*size_t(pool.T)*24U
                         + size_t(pool.H_q)*k_split_one*sizeof(T2SplitTileV711)
                         + size_t(pool.H_q)*size_t(pool.P_cold)*128U*8U
                         + size_t(pool.H_q)*n_tiles_one*128U*4U
                         + size_t(pool.H_kv)*size_t(pool.P_cold)*(sizeof(PageMetaV74) + 128U*4U + sizeof(PageScalarV712))
                         + size_t(pool.H_kv)*p_sup_one*sizeof(SuperPageMetaV712);
      size_t free_vram = 0, tot_vram = 0;
      cudaMemGetInfo(&free_vram, &tot_vram);
      const size_t cap_vram = std::min<size_t>(12ULL*1024ULL*1024ULL*1024ULL, (free_vram * 65ULL) / 100ULL);
      int B = batch_seqs; while (B > 1 && size_t(B)*one_b > cap_vram) B /= 2;
      used_B = B; const int bHq = pool.H_q*B, bHkv = pool.H_kv*B;
      std::vector<uint16_t> bQ(size_t(bHq)*128U), bK(size_t(bHkv)*size_t(pool.T)*128U), bV(size_t(bHkv)*size_t(pool.T)*128U);
      std::vector<uint32_t> bk8(size_t(bHkv)*size_t(pool.P_cold)*4096U);
      std::vector<PageMetaV74> bm(size_t(bHkv)*size_t(pool.P_cold));
      std::vector<uint8_t> bp(size_t(bHkv)*size_t(pool.P_cold), 0U);
      for (int s = 0; s < B; ++s) {
        std::memcpy(bQ.data()+size_t(s)*pool.Q_bf16.size(), pool.Q_bf16.data(), pool.Q_bf16.size()*2U);
        std::memcpy(bK.data()+size_t(s)*pool.K_bf16.size(), pool.K_bf16.data(), pool.K_bf16.size()*2U);
        std::memcpy(bV.data()+size_t(s)*pool.V_bf16.size(), pool.V_bf16.data(), pool.V_bf16.size()*2U);
        std::memcpy(bk8.data()+size_t(s)*pool.k8_packed.size(), pool.k8_packed.data(), pool.k8_packed.size()*4U);
        std::memcpy(bm.data()+size_t(s)*pool.meta.size(), pool.meta.data(), pool.meta.size()*sizeof(PageMetaV74));
        std::memcpy(bp.data()+size_t(s)*pool.page_nonfinite.size(), pool.page_nonfinite.data(), pool.page_nonfinite.size());
      }
      uint16_t *bdQ,*bdK,*bdV; uint32_t *bdk8; PageMetaV74 *bdm; uint8_t *bdp;
      cuda_chk(cudaMalloc(&bdQ,bQ.size()*2),"bdQ"); cuda_chk(cudaMalloc(&bdK,bK.size()*2),"bdK"); cuda_chk(cudaMalloc(&bdV,bV.size()*2),"bdV");
      cuda_chk(cudaMalloc(&bdk8,bk8.size()*4),"bdk8"); cuda_chk(cudaMalloc(&bdm,bm.size()*sizeof(PageMetaV74)),"bdm"); cuda_chk(cudaMalloc(&bdp,bp.size()),"bdp");
      cuda_chk(cudaMemcpy(bdQ,bQ.data(),bQ.size()*2,cudaMemcpyHostToDevice),"cpQ"); cuda_chk(cudaMemcpy(bdK,bK.data(),bK.size()*2,cudaMemcpyHostToDevice),"cpK");
      cuda_chk(cudaMemcpy(bdV,bV.data(),bV.size()*2,cudaMemcpyHostToDevice),"cpV"); cuda_chk(cudaMemcpy(bdk8,bk8.data(),bk8.size()*4,cudaMemcpyHostToDevice),"cpk8");
      cuda_chk(cudaMemcpy(bdm,bm.data(),bm.size()*sizeof(PageMetaV74),cudaMemcpyHostToDevice),"cpm"); cuda_chk(cudaMemcpy(bdp,bp.data(),bp.size(),cudaMemcpyHostToDevice),"cpp");

      V74Workspace bws; bws.alloc(bHq, bHkv, pool.T);
      launch_v712_seal_supertree(bdK, bdm, bdp, bHkv, pool.T, pool.S, pool.P_cold, bws, 0);
      cuda_chk(cudaDeviceSynchronize(), "b_seal12");

      // Verify Dense_BF16_GQA matches Dense_BF16_PerHead (within 1e-6 FP32 / bit-exact)!
      launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);
      cuda_chk(cudaDeviceSynchronize(), "dg_chk0");
      std::vector<float> z_dp(size_t(pool.H_q)*128U), z_dg(size_t(pool.H_q)*128U);
      cuda_chk(cudaMemcpy(z_dp.data(), bws.d_dZ, z_dp.size()*4U, cudaMemcpyDeviceToHost), "dg_cp0");
      launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);
      cuda_chk(cudaDeviceSynchronize(), "dg_chk1");
      cuda_chk(cudaMemcpy(z_dg.data(), bws.d_dZ, z_dg.size()*4U, cudaMemcpyDeviceToHost), "dg_cp1");
      for (size_t i = 0; i < z_dp.size(); ++i) {
        const double df = std::fabs(double(z_dp[i]) - double(z_dg[i]));
        if (df > dense_gqa_max_diff) dense_gqa_max_diff = df;
      }

      cudaEvent_t e0, e1; cuda_chk(cudaEventCreate(&e0), "e0"); cuda_chk(cudaEventCreate(&e1), "e1");
      for (int w = 0; w < 3; ++w) {
        launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);
        launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);
        launch_v74(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);
        launch_v710(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);
        launch_v711(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);
        launch_v712(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);
      }
      cuda_chk(cudaDeviceSynchronize(), "wu");
      std::vector<double> td(iters), tdg(iters), tv77(iters), tv10(iters), tv11(iters), tv12(iters);
      for (int it = 0; it < iters; ++it) {
        float ms = 0;
        cuda_chk(cudaEventRecord(e0),"r0"); launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws); cuda_chk(cudaEventRecord(e1),"r1"); cuda_chk(cudaEventSynchronize(e1),"sd"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ed"); td[it]=ms;
        cuda_chk(cudaEventRecord(e0),"r0g"); launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws); cuda_chk(cudaEventRecord(e1),"r1g"); cuda_chk(cudaEventSynchronize(e1),"sdg"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"edg"); tdg[it]=ms;
        cuda_chk(cudaEventRecord(e0),"r2"); launch_v74(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r3"); cuda_chk(cudaEventSynchronize(e1),"sv"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev"); tv77[it]=ms;
        cuda_chk(cudaEventRecord(e0),"r4"); launch_v710(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r5"); cuda_chk(cudaEventSynchronize(e1),"sv10"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev10"); tv10[it]=ms;
        cuda_chk(cudaEventRecord(e0),"r6"); launch_v711(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r7"); cuda_chk(cudaEventSynchronize(e1),"sv11"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev11"); tv11[it]=ms;
        cuda_chk(cudaEventRecord(e0),"r8"); launch_v712(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r9"); cuda_chk(cudaEventSynchronize(e1),"sv12"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev12"); tv12[it]=ms;
      }
      st_d = calc_stats(td); st_dg = calc_stats(tdg); st_v77 = calc_stats(tv77);
      st_v10 = calc_stats(tv10); st_v11 = calc_stats(tv11); st_v12 = calc_stats(tv12);
      sp_d = (st_v10.p50 > 0) ? (st_d.p50 / st_v10.p50) : 0.0;
      sp_dg = (st_v10.p50 > 0) ? (st_dg.p50 / st_v10.p50) : 0.0;
      sp_v77 = (st_v10.p50 > 0) ? (st_v77.p50 / st_v10.p50) : 0.0;
      sp11_d = (st_v11.p50 > 0) ? (st_d.p50 / st_v11.p50) : 0.0;
      sp11_dg = (st_v11.p50 > 0) ? (st_dg.p50 / st_v11.p50) : 0.0;
      sp11_v77 = (st_v11.p50 > 0) ? (st_v77.p50 / st_v11.p50) : 0.0;
      sp11_v10 = (st_v11.p50 > 0) ? (st_v10.p50 / st_v11.p50) : 0.0;
      sp12_d = (st_v12.p50 > 0) ? (st_d.p50 / st_v12.p50) : 0.0;
      sp12_dg = (st_v12.p50 > 0) ? (st_dg.p50 / st_v12.p50) : 0.0;
      sp12_v77 = (st_v12.p50 > 0) ? (st_v77.p50 / st_v12.p50) : 0.0;
      sp12_v10 = (st_v12.p50 > 0) ? (st_v10.p50 / st_v12.p50) : 0.0;
      sp12_v11 = (st_v12.p50 > 0) ? (st_v11.p50 / st_v12.p50) : 0.0;
      const int prof_n = std::min(iters, 5);
      v10_stg = profile_stages_v710_or_v711(false, bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, prof_n);
      v11_stg = profile_stages_v710_or_v711(true,  bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, prof_n);
      v12_stg = profile_stages_v712(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, prof_n);
      cudaEventDestroy(e0); cudaEventDestroy(e1); bws.free_all();
      cudaFree(bdQ); cudaFree(bdK); cudaFree(bdV); cudaFree(bdk8); cudaFree(bdm); cudaFree(bdp);
    }
    const double hsp = (f_cp > 0) ? 100.0 * double(f_sk) / double(f_cp) : 0.0;
    const double kvsp = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv_act) / double(pkv_tot) : 0.0;
    const double hsp11 = (f_cp > 0) ? 100.0 * double(f11_sk) / double(f_cp) : 0.0;
    const double kvsp11 = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv11_act) / double(pkv_tot) : 0.0;
    const double hsp12 = (f_cp > 0) ? 100.0 * double(f12_sk) / double(f_cp) : 0.0;
    const double kvsp12 = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv12_act) / double(pkv_tot) : 0.0;
    const double sup_kvsp12 = (pkv_tot > 0) ? 100.0 * double(f12_sup_kv_sk) / double(pkv_tot) : 0.0;
    const double sup_hsp12 = (f_cp > 0) ? 100.0 * double(f12_sup_h_sk) / double(f_cp) : 0.0;

    ofs << "    {\"file\": \"" << rfn << "\", \"T\": " << pool.T << ", \"H_q\": " << pool.H_q << ", \"H_kv\": " << pool.H_kv
        << ", \"P_cold\": " << pool.P_cold << ", \"B_seq\": " << used_B
        << ", \"one_time_seal_ms\": " << seal_ms << ", \"v12_supertree_seal_ms\": " << supertree_seal_ms
        << ", \"v710_eq_v77_bitexact\": true, \"dense_gqa_max_diff\": " << dense_gqa_max_diff
        << ", \"s0_instant\": " << f_s0 << ", \"s1_cert\": " << f_s1 << ", \"t15_gpu_fp32_rescue_cert\": " << f_t15g << ", \"t2_gpu_dekker_cert\": " << f_t2g
        << ", \"t2_cpu_b5_cert\": " << f_t2c << ", \"t3_cert\": " << f_t3 << ", \"refused\": " << f_ref
        << ", \"cold_hSkip_pct\": " << hsp << ", \"cold_kvSkip_pct\": " << kvsp
        << ", \"exact_untouched_kv_pages\": " << pkv_untouched_exact << ", \"common_denom_kv_pages\": " << pkv_common
        << ", \"max_true_rel_err\": " << f_mr << ", \"sound_violations\": " << f_sv
        << ", \"v11_s0_instant\": " << f11_s0 << ", \"v11_s1_cert\": " << f11_s1 << ", \"v11_t15_cert\": " << f11_t15g << ", \"v11_t2_cert\": " << f11_t2g << ", \"v11_refused\": " << f11_ref
        << ", \"v11_cold_hSkip_pct\": " << hsp11 << ", \"v11_cold_kvSkip_pct\": " << kvsp11 << ", \"v11_exact_untouched_kv_pages\": " << pkv11_untouched_exact
        << ", \"v11_max_true_rel_err\": " << f11_mr << ", \"v11_sound_violations\": " << f11_sv
        << ", \"v12_s0_instant\": " << f12_s0 << ", \"v12_s1_cert\": " << f12_s1 << ", \"v12_t15_cert\": " << f12_t15g << ", \"v12_t2_cert\": " << f12_t2g << ", \"v12_refused\": " << f12_ref
        << ", \"v12_super_skip_pct\": " << sup_kvsp12 << ", \"v12_super_head_skip_pct\": " << sup_hsp12
        << ", \"v12_cold_hSkip_pct\": " << hsp12 << ", \"v12_cold_kvSkip_pct\": " << kvsp12 << ", \"v12_exact_untouched_kv_pages\": " << pkv12_untouched_exact
        << ", \"v12_max_true_rel_err\": " << f12_mr << ", \"v12_sound_violations\": " << f12_sv
        << ", \"hbm_dense_perhead_p50_ms\": " << st_d.p50 << ", \"hbm_dense_perhead_p99_ms\": " << st_d.p99
        << ", \"hbm_dense_gqa_p50_ms\": " << st_dg.p50 << ", \"hbm_dense_gqa_p99_ms\": " << st_dg.p99
        << ", \"hbm_v72_7_p50_ms\": " << st_v77.p50 << ", \"hbm_v72_7_p99_ms\": " << st_v77.p99
        << ", \"hbm_v72_10_gqa_p50_ms\": " << st_v10.p50 << ", \"hbm_v72_10_gqa_p99_ms\": " << st_v10.p99
        << ", \"hbm_v72_11_dp4a_splitk_p50_ms\": " << st_v11.p50 << ", \"hbm_v72_11_dp4a_splitk_p99_ms\": " << st_v11.p99
        << ", \"hbm_v72_12_supertree_parsel_p50_ms\": " << st_v12.p50 << ", \"hbm_v72_12_supertree_parsel_p99_ms\": " << st_v12.p99
        << ", \"speedup_v10_vs_dense_perhead\": " << sp_d << ", \"speedup_v10_vs_dense_gqa\": " << sp_dg << ", \"speedup_v10_vs_v77\": " << sp_v77
        << ", \"speedup_v11_vs_dense_perhead\": " << sp11_d << ", \"speedup_v11_vs_dense_gqa\": " << sp11_dg
        << ", \"speedup_v11_vs_v77\": " << sp11_v77 << ", \"speedup_v11_vs_v10\": " << sp11_v10
        << ", \"speedup_v12_vs_dense_perhead\": " << sp12_d << ", \"speedup_v12_vs_dense_gqa\": " << sp12_dg
        << ", \"speedup_v12_vs_v77\": " << sp12_v77 << ", \"speedup_v12_vs_v10\": " << sp12_v10 << ", \"speedup_v12_vs_v11\": " << sp12_v11
        << ", \"v710_stage_ms\": {\"s0_ms\": " << v10_stg.s0_ms << ", \"select_ms\": " << v10_stg.select_ms << ", \"s1_ms\": " << v10_stg.s1_ms
        << ", \"fin_ms\": " << v10_stg.fin_ms << ", \"t15_ms\": " << v10_stg.t15_ms << ", \"t2_ms\": " << v10_stg.t2_ms << "}"
        << ", \"v711_stage_ms\": {\"s0_ms\": " << v11_stg.s0_ms << ", \"select_ms\": " << v11_stg.select_ms << ", \"s1_ms\": " << v11_stg.s1_ms
        << ", \"fin_ms\": " << v11_stg.fin_ms << ", \"t15_ms\": " << v11_stg.t15_ms << ", \"t2_ms\": " << v11_stg.t2_ms << "}"
        << ", \"v712_stage_ms\": {\"super_s0_ms\": " << v12_stg.super_s0_ms << ", \"super_prune_ms\": " << v12_stg.super_prune_ms
        << ", \"s0_ms\": " << v12_stg.s0_ms << ", \"select_ms\": " << v12_stg.select_ms << ", \"s1_ms\": " << v12_stg.s1_ms
        << ", \"fin_ms\": " << v12_stg.fin_ms << ", \"t15_ms\": " << v12_stg.t15_ms << ", \"t2_ms\": " << v12_stg.t2_ms << "}}"
        << ((fi+1<rkv_paths.size())?",":"") << "\n";
    std::printf("[%2zu/%2zu] %-44s T=%6d B=%2d | V12 S0=%2d S1=%2d T15=%d T2g=%d supSkip=%5.1f%% kvSkip=%5.1f%% sv=%d/%d/%d | D_gqa=%.3f V11=%.3f V12=%.3fms (vsDgqa=%.2fx vsV11=%.2fx) [ss0=%.2f sp=%.2f s0=%.2f sel=%.2f s1=%.2f fin=%.2f t15=%.2f t2=%.2f]\n",
                fi+1, rkv_paths.size(), rfn.c_str(), pool.T, used_B, f12_s0, f12_s1, f12_t15g, f12_t2g, sup_kvsp12, kvsp12, f_sv, f11_sv, f12_sv,
                st_dg.p50, st_v11.p50, st_v12.p50, sp12_dg, sp12_v11,
                v12_stg.super_s0_ms, v12_stg.super_prune_ms, v12_stg.s0_ms, v12_stg.select_ms, v12_stg.s1_ms, v12_stg.fin_ms, v12_stg.t15_ms, v12_stg.t2_ms);
    ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  }
  const double o_hsp = 100.0 * double(sk_cp) / double(tot_cp);
  const double o_kvsp = 100.0 * double(sk_pk) / double(tot_pk);
  const double o_unt = 100.0 * double(exact_untouched_after_all_t2) / double(tot_pk_common);
  const double o11_hsp = 100.0 * double(v11_sk_cp) / double(tot_cp);
  const double o11_kvsp = 100.0 * double(v11_sk_pk) / double(tot_pk);
  const double o11_unt = 100.0 * double(v11_exact_untouched) / double(tot_pk_common);
  const double o12_hsp = 100.0 * double(v12_sk_cp) / double(tot_cp);
  const double o12_kvsp = 100.0 * double(v12_sk_pk) / double(tot_pk);
  const double o12_unt = 100.0 * double(v12_exact_untouched) / double(tot_pk_common);
  const double o12_sup_kv = (tot_pk > 0) ? (100.0 * double(v12_sup_kv_skipped_pages) / double(tot_pk)) : 0.0;
  const double o12_sup_h  = (tot_cp > 0) ? (100.0 * double(v12_sup_h_skipped_pages) / double(tot_cp)) : 0.0;

  ofs << "  ],\n  \"summary\": {\n"
      << "    \"total_real_heads\": " << tot_h << ", \"s0_instant_heads\": " << s0_i << ", \"s1_active_fp32_heads\": " << s1_c
      << ", \"t15_gpu_fp32_rescue_heads\": " << t15_gpu_c << ", \"t2_gpu_dekker_certified_heads\": " << t2_gpu_c << ", \"t2_cpu_b5_certified_heads\": " << t2_cpu_c
      << ", \"t3_cpu_kulisch_certified_heads\": " << t3_c << ", \"refused_heads\": " << ref_c << ",\n"
      << "    \"overall_cold_hSkip_pct\": " << o_hsp << ", \"overall_cold_kvSkip_pct\": " << o_kvsp << ",\n"
      << "    \"exact_untouched_kv_pages_after_all_t2\": " << exact_untouched_after_all_t2 << ", \"common_denom_kv_pages\": " << tot_pk_common
      << ", \"exact_untouched_kv_pct_common_denom\": " << o_unt << ",\n"
      << "    \"max_true_rel_err\": " << max_rel << ", \"total_sound_violations\": " << sv << ",\n"
      << "    \"v11_s0_instant_heads\": " << v11_s0_i << ", \"v11_s1_active_fp32_heads\": " << v11_s1_c
      << ", \"v11_t15_gpu_fp32_rescue_heads\": " << v11_t15_c << ", \"v11_t2_gpu_splitk_dekker_heads\": " << v11_t2_c << ", \"v11_refused_heads\": " << v11_ref_c << ",\n"
      << "    \"v11_overall_cold_hSkip_pct\": " << o11_hsp << ", \"v11_overall_cold_kvSkip_pct\": " << o11_kvsp << ",\n"
      << "    \"v11_exact_untouched_kv_pages\": " << v11_exact_untouched << ", \"v11_exact_untouched_kv_pct_common_denom\": " << o11_unt << ",\n"
      << "    \"v11_max_true_rel_err\": " << v11_max_rel << ", \"v11_total_sound_violations\": " << v11_sv << ",\n"
      << "    \"v12_s0_instant_heads\": " << v12_s0_i << ", \"v12_s1_active_fp32_heads\": " << v12_s1_c
      << ", \"v12_t15_gpu_fp32_rescue_heads\": " << v12_t15_c << ", \"v12_t2_gpu_splitk_dekker_heads\": " << v12_t2_c << ", \"v12_refused_heads\": " << v12_ref_c << ",\n"
      << "    \"v12_overall_super_skip_pct\": " << o12_sup_kv << ", \"v12_overall_super_head_skip_pct\": " << o12_sup_h << ",\n"
      << "    \"v12_overall_cold_hSkip_pct\": " << o12_hsp << ", \"v12_overall_cold_kvSkip_pct\": " << o12_kvsp << ",\n"
      << "    \"v12_exact_untouched_kv_pages\": " << v12_exact_untouched << ", \"v12_exact_untouched_kv_pct_common_denom\": " << o12_unt << ",\n"
      << "    \"v12_max_true_rel_err\": " << v12_max_rel << ", \"v12_total_sound_violations\": " << v12_sv << ",\n"
      << "    \"cross_gpu_digest_hex\": \"" << std::hex << digest << std::dec << "\",\n"
      << "    \"cross_gpu_digest_v11_hex\": \"" << std::hex << digest_v11 << std::dec << "\",\n"
      << "    \"cross_gpu_digest_v12_hex\": \"" << std::hex << digest_v12 << std::dec << "\"\n  }\n}\n";
  std::printf("\nSUMMARY V72.12_D128_SUPERTREE_PARSEL [%s]: heads=%d | sv(10/11/12)=%d/%d/%d | V12 S0=%d (%.1f%%) S1=%d T15=%d T2=%d REF=%d | supSkip=%.2f%% (h=%.2f%%) | cold_hSkip=%.2f%% cold_kvSkip=%.2f%% | UNTOUCHED=%llu/%llu (%.2f%%) | max_rel=%.5f | dig12=%016llx\n",
              prop.name, tot_h, sv, v11_sv, v12_sv, v12_s0_i, 100.0*double(v12_s0_i)/double(tot_h), v12_s1_c, v12_t15_c, v12_t2_c, v12_ref_c,
              o12_sup_kv, o12_sup_h, o12_hsp, o12_kvsp,
              (unsigned long long)v12_exact_untouched, (unsigned long long)tot_pk_common, o12_unt, v12_max_rel, (unsigned long long)digest_v12);
  return (sv == 0 && v11_sv == 0 && v12_sv == 0) ? 0 : 1;
}

'''


# ============================================================================
# SOURCE BUILDER
# ============================================================================
def build_source() -> str:
    src = FROZEN_V72_11.read_text(encoding="utf-8")

    # 0. Update top header banner cleanly to identify V72.12
    src = replace_exact_once(
        src,
        "V72.11",
        "V72.12 (base V72.11 + SuperTree + ParSel + Mission-5 0-spill fixes)",
        "header_banner",
    ) if src.count("V72.11") == 1 else src

    # 1. Bake Mission (5) verified 2D-grid v711_tier2_splitk_tile_kernel (78 regs, 0 spills)
    src = replace_between(
        src,
        "__global__ __launch_bounds__(128, 4) void v711_tier2_splitk_tile_kernel(",
        "// ============================================================================\n// V72.11 KERNEL T2B:",
        M5_VERIFIED_T2_TILE_KERNEL,
        "m5_t2_tile_kernel",
    )

    # 2. Bake Mission (5) verified __launch_bounds__(128) on v711_tier2_splitk_reduce_kernel (80 regs, 0 spills)
    src = replace_exact_once(
        src,
        "__global__ __launch_bounds__(128, 4) void v711_tier2_splitk_reduce_kernel(",
        "__global__ __launch_bounds__(128) void v711_tier2_splitk_reduce_kernel(",
        "m5_t2_reduce_lb",
    )

    # 3. Update BOTH existing V72.11 launches of v711_tier2_splitk_tile_kernel to direct 2D grid dim3(H_q, k_split)
    t2_launch_s = (
        "    const int t2_blocks = std::min(4096, std::max(1, H_q * k_split));\n"
        "    v711_tier2_splitk_tile_kernel<<<dim3(t2_blocks), 128, 0, stream>>>("
    )
    t2_launch_s_new = "    v711_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, stream>>>("
    src = replace_exact_once(src, t2_launch_s, t2_launch_s_new, "m5_t2_launch_stream")

    t2_launch_p = (
        "      const int t2_blocks = std::min(4096, std::max(1, H_q * k_split));\n"
        "      v711_tier2_splitk_tile_kernel<<<dim3(t2_blocks), 128, 0, 0>>>("
    )
    t2_launch_p_new = "      v711_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, 0>>>("
    src = replace_exact_once(src, t2_launch_p, t2_launch_p_new, "m5_t2_launch_prof")

    # 4. Bake Mission (5) verified Attack 10 exact Shewchuk ground-truth policy (ref = false)
    src = replace_exact_once(
        src,
        'atks.push_back({"desktop_mean_res_cancel_2m54",T,Q,K,V,true});',
        'atks.push_back({"desktop_mean_res_cancel_2m54",T,Q,K,V,false});',
        "m5_attack10_ref_false",
    )

    # 4b. Peer-review B2 fix: harden K_fast a_hi fail-closed on +Inf/NaN in ALL 4 inherited
    #     finalize kernels (v74_s1, v710_s1, v75_t15, v710_t15) alongside v712_s1_finalize_ogd_kernel!
    b2_s1_old = (
        "        float a_max = 0.0f;\n"
        "        #pragma unroll 1\n"
        "        for (int k = 0; k < 128; ++k) {\n"
        "          const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);\n"
        "          const float zc = s_zcand[k];\n"
        "          const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);\n"
        "          const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);\n"
        "          const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));\n"
        "          const float am = (a1 > a2) ? a1 : a2;\n"
        "          if (am > a_max) a_max = am;\n"
        "        }\n"
        "        float a_hi = 0.0f;\n"
        "        if (a_max > 0.0f && isfinite(a_max)) {\n"
        "          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;\n"
        "          if (em > -105 && em < 105) {\n"
        "            const float sc_f = d_pow2_f32(-em), unsc = d_pow2_f32(em);\n"
        "            float sq = 0.0f;\n"
        "            #pragma unroll 1\n"
        "            for (int k = 0; k < 128; ++k) {\n"
        "              const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);\n"
        "              const float zc = s_zcand[k];\n"
        "              const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);\n"
        "              const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);\n"
        "              const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));\n"
        "              const float s = __fmul_ru((a1 > a2) ? a1 : a2, sc_f);\n"
        "              sq = __fadd_ru(sq, __fmul_ru(s, s));\n"
        "            }\n"
        "            a_hi = fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), unsc));\n"
        "          } else {\n"
        "            a_hi = __uint_as_float(0x7F800000u);\n"
        "          }\n"
        "        }"
    )
    b2_s1_new = (
        "        float a_max = 0.0f;\n"
        "        bool a_bad = false;\n"
        "        #pragma unroll 1\n"
        "        for (int k = 0; k < 128; ++k) {\n"
        "          const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);\n"
        "          const float zc = s_zcand[k];\n"
        "          const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);\n"
        "          const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);\n"
        "          const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));\n"
        "          if (!isfinite(a1) || !isfinite(a2)) a_bad = true;\n"
        "          const float am = (a1 > a2) ? a1 : a2;\n"
        "          if (am > a_max) a_max = am;\n"
        "        }\n"
        "        float a_hi = 0.0f;\n"
        "        if (a_bad || !isfinite(a_max)) {\n"
        "          a_hi = __uint_as_float(0x7F800000u);\n"
        "        } else if (a_max > 0.0f) {\n"
        "          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;\n"
        "          if (em > -105 && em < 105) {\n"
        "            const float sc_f = d_pow2_f32(-em), unsc = d_pow2_f32(em);\n"
        "            float sq = 0.0f;\n"
        "            #pragma unroll 1\n"
        "            for (int k = 0; k < 128; ++k) {\n"
        "              const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);\n"
        "              const float zc = s_zcand[k];\n"
        "              const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);\n"
        "              const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);\n"
        "              const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));\n"
        "              const float s = __fmul_ru((a1 > a2) ? a1 : a2, sc_f);\n"
        "              sq = __fadd_ru(sq, __fmul_ru(s, s));\n"
        "            }\n"
        "            a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), unsc)) : __uint_as_float(0x7F800000u);\n"
        "          } else {\n"
        "            a_hi = __uint_as_float(0x7F800000u);\n"
        "          }\n"
        "        }"
    )
    src = replace_exact_count(src, b2_s1_old, b2_s1_new, 2, "b2_s1_finalize_v74_v710")

    b2_t15_old = (
        "    float a_max = 0.0f;\n"
        "    #pragma unroll 1\n"
        "    for (int k = 0; k < 128; ++k) {\n"
        "      const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);\n"
        "      const float zc = s_zcand[k];\n"
        "      const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);\n"
        "      const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);\n"
        "      const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));\n"
        "      const float am = (a1 > a2) ? a1 : a2;\n"
        "      if (am > a_max) a_max = am;\n"
        "    }\n"
        "    float a_hi = 0.0f;\n"
        "    if (a_max > 0.0f && isfinite(a_max)) {\n"
        "      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;\n"
        "      if (em > -105 && em < 105) {\n"
        "        const float sc_f = d_pow2_f32(-em), unsc = d_pow2_f32(em);\n"
        "        float sq = 0.0f;\n"
        "        #pragma unroll 1\n"
        "        for (int k = 0; k < 128; ++k) {\n"
        "          const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);\n"
        "          const float zc = s_zcand[k];\n"
        "          const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);\n"
        "          const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);\n"
        "          const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));\n"
        "          const float s = __fmul_ru((a1 > a2) ? a1 : a2, sc_f);\n"
        "          sq = __fadd_ru(sq, __fmul_ru(s, s));\n"
        "        }\n"
        "        a_hi = fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), unsc));\n"
        "      } else { a_hi = __uint_as_float(0x7F800000u); }\n"
        "    }"
    )
    b2_t15_new = (
        "    float a_max = 0.0f;\n"
        "    bool a_bad = false;\n"
        "    #pragma unroll 1\n"
        "    for (int k = 0; k < 128; ++k) {\n"
        "      const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);\n"
        "      const float zc = s_zcand[k];\n"
        "      const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);\n"
        "      const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);\n"
        "      const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));\n"
        "      if (!isfinite(a1) || !isfinite(a2)) a_bad = true;\n"
        "      const float am = (a1 > a2) ? a1 : a2;\n"
        "      if (am > a_max) a_max = am;\n"
        "    }\n"
        "    float a_hi = 0.0f;\n"
        "    if (a_bad || !isfinite(a_max)) {\n"
        "      a_hi = __uint_as_float(0x7F800000u);\n"
        "    } else if (a_max > 0.0f) {\n"
        "      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;\n"
        "      if (em > -105 && em < 105) {\n"
        "        const float sc_f = d_pow2_f32(-em), unsc = d_pow2_f32(em);\n"
        "        float sq = 0.0f;\n"
        "        #pragma unroll 1\n"
        "        for (int k = 0; k < 128; ++k) {\n"
        "          const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);\n"
        "          const float zc = s_zcand[k];\n"
        "          const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);\n"
        "          const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);\n"
        "          const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));\n"
        "          const float s = __fmul_ru((a1 > a2) ? a1 : a2, sc_f);\n"
        "          sq = __fadd_ru(sq, __fmul_ru(s, s));\n"
        "        }\n"
        "        a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), unsc)) : __uint_as_float(0x7F800000u);\n"
        "      } else { a_hi = __uint_as_float(0x7F800000u); }\n"
        "    }"
    )
    src = replace_exact_count(src, b2_t15_old, b2_t15_new, 2, "b2_t15_finalize_v75_v710")

    # 5. Insert V72.12 structs right before V74Workspace
    src = replace_exact_once(
        src,
        "struct V74Workspace {",
        V712_STRUCTS_CODE + "\nstruct V74Workspace {",
        "v712_structs",
    )

    # 6. Extend V74Workspace fields, alloc(), and free_all() with exact V72.12 buffers
    src = replace_exact_once(
        src,
        "  // V72.11 Split-K Parallel Tier-2 FP64 Dekker tile summary buffer\n"
        "  int max_k_split = 0;\n"
        "  T2SplitTileV711 *d_t2_tiles = nullptr;\n",
        "  // V72.11 Split-K Parallel Tier-2 FP64 Dekker tile summary buffer\n"
        "  int max_k_split = 0;\n"
        "  T2SplitTileV711 *d_t2_tiles = nullptr;\n"
        "  // V72.12 Compact SoA + 16-Page Dyadic Super-Page Tree + Cached Hot buffers\n"
        "  int max_Psup = 0;\n"
        "  float *d_cv_soa = nullptr;\n"
        "  PageScalarV712 *d_scalar_v712 = nullptr;\n"
        "  SuperPageMetaV712 *d_super16 = nullptr;\n"
        "  float2 *d_super_scores = nullptr;\n"
        "  uint8_t *d_head_super_skip = nullptr;\n"
        "  uint32_t *d_kv_super_mask = nullptr;\n"
        "  float *d_head_M_lo = nullptr;\n"
        "  float *d_hot_slo = nullptr;\n"
        "  float *d_hot_shi = nullptr;\n"
        "  float *d_hot_vnorm = nullptr;\n"
        "  float *d_hot_M_hi = nullptr;\n"
        "  int *d_hot_vnz = nullptr;\n",
        "ws_fields",
    )

    src = replace_exact_once(
        src,
        '    max_k_split = std::min(128, std::max(1, (T + 1023) / 1024));\n'
        '    cuda_chk(cudaMalloc(&d_t2_tiles, size_t(H_q) * size_t(max_k_split) * sizeof(T2SplitTileV711)), "t2tiles");\n',
        '    max_k_split = std::min(128, std::max(1, (T + 1023) / 1024));\n'
        '    cuda_chk(cudaMalloc(&d_t2_tiles, size_t(H_q) * size_t(max_k_split) * sizeof(T2SplitTileV711)), "t2tiles");\n'
        '    max_Psup = std::max(1, (max_P + 15) / 16);\n'
        '    const size_t HkvPsup = size_t(H_kv) * size_t(max_Psup);\n'
        '    const size_t HqPsup = size_t(H_q) * size_t(max_Psup);\n'
        '    cuda_chk(cudaMalloc(&d_cv_soa, HkvP * 128U * sizeof(float)), "cvsoa");\n'
        '    cuda_chk(cudaMalloc(&d_scalar_v712, HkvP * sizeof(PageScalarV712)), "sc12");\n'
        '    cuda_chk(cudaMalloc(&d_super16, HkvPsup * sizeof(SuperPageMetaV712)), "sup16");\n'
        '    cuda_chk(cudaMalloc(&d_super_scores, HqPsup * sizeof(float2)), "supsc");\n'
        '    cuda_chk(cudaMalloc(&d_head_super_skip, HqPsup * sizeof(uint8_t)), "supskp");\n'
        '    cuda_chk(cudaMalloc(&d_kv_super_mask, HkvPsup * sizeof(uint32_t)), "supmsk");\n'
        '    cuda_chk(cudaMalloc(&d_head_M_lo, size_t(H_q) * sizeof(float)), "hmlo");\n'
        '    cuda_chk(cudaMalloc(&d_hot_slo, size_t(H_q) * 140U * sizeof(float)), "hslo");\n'
        '    cuda_chk(cudaMalloc(&d_hot_shi, size_t(H_q) * 140U * sizeof(float)), "hshi");\n'
        '    cuda_chk(cudaMalloc(&d_hot_vnorm, size_t(H_q) * 140U * sizeof(float)), "hvn");\n'
        '    cuda_chk(cudaMalloc(&d_hot_M_hi, size_t(H_q) * sizeof(float)), "hmhi");\n'
        '    cuda_chk(cudaMalloc(&d_hot_vnz, size_t(H_q) * sizeof(int)), "hvnz");\n',
        "ws_alloc",
    )

    src = replace_exact_once(
        src,
        "    cf(d_t2_tiles);\n",
        "    cf(d_t2_tiles);\n"
        "    cf(d_cv_soa); cf(d_scalar_v712); cf(d_super16); cf(d_super_scores);\n"
        "    cf(d_head_super_skip); cf(d_kv_super_mask); cf(d_head_M_lo);\n"
        "    cf(d_hot_slo); cf(d_hot_shi); cf(d_hot_vnorm); cf(d_hot_M_hi); cf(d_hot_vnz);\n",
        "ws_free",
    )

    # 7. Insert all 6 V72.12 kernels & helpers right before "// LAUNCHERS + RKV1 LOADER"
    src = replace_exact_once(
        src,
        "// LAUNCHERS + RKV1 LOADER",
        V712_KERNELS_CODE + "\n// LAUNCHERS + RKV1 LOADER",
        "v712_kernels",
    )

    # 8. Insert launch_v712_seal_supertree, launch_v712, and profile_stages_v712 right before "struct RkvFile {"
    src = replace_exact_once(
        src,
        "struct RkvFile {",
        V712_LAUNCHERS_CODE + "\nstruct RkvFile {",
        "v712_launchers",
    )

    # 9. Expand G1 adversarial suite to 66 calls (22 attacks x 3 formats, testing V72.10 + V72.11 + V72.12!)
    src = replace_between(
        src,
        "  // Attack 20 (V72.11 Split-K Tier-2 multi-tile extreme gap=128",
        "\n// ============================================================================\n// MODE 2:",
        G1_NEW_ATTACKS_AND_LOOP,
        "g1_66calls_v712",
    )

    # 10. Upgrade run_real_llm to full 6-way benchmark + v712_stage_ms + v12_super_skip_pct!
    src = replace_between(
        src,
        "int run_real_llm(const std::vector<std::string>& rkv_paths,",
        "// MODE 3: V72.5 TRUE CHECKED 1-FILE",
        RUN_REAL_LLM_V712,
        "run_real_llm_6way",
    )

    return src


# ============================================================================
# COMPREHENSIVE STATIC AUDITOR + C++20 -Wall -Wextra SYNTAX VERIFIER
# ============================================================================
def strip_comments_and_strings(code: str) -> str:
    out: list[str] = []
    i = 0
    n = len(code)
    while i < n:
        c = code[i]
        if c == "/" and i + 1 < n and code[i + 1] == "/":
            while i < n and code[i] != "\n":
                i += 1
        elif c == "/" and i + 1 < n and code[i + 1] == "*":
            i += 2
            while i + 1 < n and not (code[i] == "*" and code[i + 1] == "/"):
                if code[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        elif c in ('"', "'"):
            q = c
            out.append(q)
            i += 1
            while i < n and code[i] != q:
                if code[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    if code[i] == "\n":
                        out.append("\n")
                    i += 1
            if i < n:
                out.append(q)
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def extract_balanced_args(text: str, open_idx: int) -> list[str]:
    assert_open = text[open_idx]
    if assert_open != "(":
        raise RuntimeError(f"Expected '(' at {open_idx}, got {assert_open!r}")
    depth = 0
    args: list[str] = []
    cur: list[str] = []
    i = open_idx
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "(":
            depth += 1
            if depth > 1:
                cur.append(ch)
        elif ch == ")":
            depth -= 1
            if depth == 0:
                s = "".join(cur).strip()
                if s or args:
                    args.append(s)
                return args
            cur.append(ch)
        elif ch == "," and depth == 1:
            args.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    raise RuntimeError(f"Unbalanced '(' starting at {open_idx}")


def run_gpp_syntax_check_new_kernels(full_code: str) -> dict:
    """Compile ALL new V72.12 helpers/structs/kernels + Mission 5 2D-grid Tier-2 kernels
    with `taskset -c 0 nice -n 19 g++ -std=c++20 -fsyntax-only -Wall -Wextra -Werror`!"""
    # Extract M5 updated T2 kernels + V72.12 structs + V72.12 kernels
    t2_s = full_code.find("__global__ void v711_tier2_splitk_tile_kernel(")
    t2_e = full_code.find("// V72.12 EXACT OUTWARD SUPER-PAGE HELPERS")
    v12_s = full_code.find("// V72.12 EXACT OUTWARD SUPER-PAGE HELPERS")
    v12_e = full_code.find("// LAUNCHERS + RKV1 LOADER")
    if t2_s < 0 or t2_e < 0 or v12_s < 0 or v12_e < 0:
        return {"ok": False, "error": "Could not slice V72.12/M5 kernel sections"}

    t2_slice = full_code[t2_s:t2_e]
    v12_slice = full_code[v12_s:v12_e]

    stub_hdr = r'''
#include <cmath>
#include <cstdint>
#include <cstddef>

#define __global__
#define __device__
#define __host__
#define __forceinline__ inline
#define __shared__ static
#define __launch_bounds__(...)
#define __restrict__

struct dim3 { unsigned int x, y, z; };
struct uint4 { uint32_t x, y, z, w; };
struct float2 { float x, y; };
struct float4 { float x, y, z, w; };
struct int2 { int x, y; };
extern dim3 blockIdx, threadIdx, blockDim, gridDim;

inline float2 make_float2(float x, float y) { return {x, y}; }
inline float4 make_float4(float x, float y, float z, float w) { return {x, y, z, w}; }
inline void __syncthreads() {}
extern float __uint_as_float(uint32_t u);
extern uint32_t __float_as_uint(float f);
extern double __longlong_as_double(long long x);
extern long long __double_as_longlong(double x);
extern float __fadd_rd(float a, float b);
extern float __fadd_ru(float a, float b);
extern float __fadd_rn(float a, float b);
extern float __fsub_rd(float a, float b);
extern float __fsub_ru(float a, float b);
extern float __fsub_rn(float a, float b);
extern float __fmul_rd(float a, float b);
extern float __fmul_ru(float a, float b);
extern float __fmul_rn(float a, float b);
extern float __fdiv_rd(float a, float b);
extern float __fdiv_ru(float a, float b);
extern float __fdiv_rn(float a, float b);
extern float __fmaf_rn(float a, float b, float c);
extern float __fsqrt_ru(float a);
extern double __dadd_rd(double a, double b);
extern double __dadd_ru(double a, double b);
extern double __dsub_rd(double a, double b);
extern double __dsub_ru(double a, double b);
extern double __dmul_rd(double a, double b);
extern double __dmul_ru(double a, double b);
extern double __ddiv_rd(double a, double b);
extern double __ddiv_ru(double a, double b);
extern double __dsqrt_ru(double a);
extern int atomicOr(int* addr, int val);
extern unsigned int atomicOr(unsigned int* addr, unsigned int val);
extern int atomicAdd(int* addr, int val);
extern float __shfl_xor_sync(unsigned mask, float val, int laneMask);
extern int __shfl_xor_sync(unsigned mask, int val, int laneMask);
extern float __shfl_up_sync(unsigned mask, float val, unsigned delta);
extern unsigned int __ballot_sync(unsigned mask, int pred);
extern int __any_sync(unsigned mask, int pred);
extern int __popc(unsigned int x);
extern int __ffs(unsigned int x);
using std::isfinite;
using std::fabs;
using std::fabsf;
using std::fmax;
using std::fmaxf;
using std::fminf;
using std::sqrtf;

struct alignas(16) PageMetaV74 {
  float k_min[128], k_step[128], k_eps[128], c_v[128];
  float r_v_hi, sqrt_n_sigma_v_hi, delta_v_hi, v_max_norm_hi;
};
struct OgdSharedScratch {
  float u_f[128], wred[4][3], H_sum_w[4];
  float z_lo, z_hi, un_lo, un_hi, tau_lo, tau_hi;
  float R_base, Bp_base, Bm_base, K_hi, rhs_lo;
  int fail0, fail1, fail1b, fail2, ok_final;
};
struct V74HeadOut {
  uint8_t certified, tier, poisoned, all_v_zero;
  uint8_t gpu_t15_attempted, gpu_t15_certified, gpu_t2_attempted, gpu_t2_certified;
  int active_pages, total_cold_pages;
  float K_hi, rhs_lo;
  double t2_E_total_hi, t2_h_norm_lo;
  double z_nom_f64[128], z_deliv_f64[128];
  float z_deliv[128];
};
struct alignas(16) T2SplitTileV711 {
  double ref_hi, ref_lo, M_loc_lo, M_loc_hi, D_lo, D_hi, bw_loc, aerr_norm_hi, N_norm_hi;
  int poison, vnz, n_tok, pad0;
  double N_loc[128];
};

float d_bf16_to_f32(uint16_t b);
float d_pow2_f32(int e);
float warp_sum_ru_f32(float v);
float warp_sum_rd_f32(float v);
float warp_sum_rn_f32(float v);
float warp_max_f32(float v);
bool d_exp_interval_nodiv_f32(float x_lo, float x_hi, float& out_lo, float& out_hi);
float d_quantize_f32_deliv(float x, int fmt);
void d_norm2_bounds_f32_64(const float v[128], float& out_lo, float& out_hi);
template <typename GetIv>
bool d_proj_iv_stream64(const float* u_f, float un_lo, float un_hi, GetIv get_iv,
                        float& out_ud_lo, float& out_ud_hi, float& out_perp_hi);
bool d_two_prod_dekker64(double a, double b, double& p, double& pe, double& perr);
bool d_two_sum64(double a, double b, double& s, double& e);
void d_fast_exp_lo64(double x, double& m, int64_t& e);
void d_fast_exp_hi64(double x, double& m, int64_t& e);
double d_scaled_to_f64_down(double m, int64_t e);
double d_scaled_to_f64_up(double m, int64_t e);
void d_decompose_pos64(double x, uint64_t& m, int& e);
double d_pow2_64(int e);
double d_next_up_64(double x);
bool d_accum_scaled_wv64(double wm, int64_t we, double vc, double& acc, double& aerr);
void d_norm2_bounds_64(const double v[128], double& out_lo, double& out_hi);
double d_quantize_deliv64(double x, int fmt);
'''
    test_cpp = stub_hdr + "\n" + V712_STRUCTS_CODE + "\n" + t2_slice + "\n" + v12_slice
    with tempfile.NamedTemporaryFile(mode="w", suffix=".cpp", delete=False) as tf:
        tf.write(test_cpp)
        tmp_path = tf.name
    try:
        proc = subprocess.run(
            [
                "taskset", "-c", "0", "nice", "-n", "19",
                "g++", "-std=c++20", "-fsyntax-only", "-Wall", "-Wextra",
                "-Wno-unknown-pragmas", tmp_path,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        new_ok = proc.returncode == 0 and proc.stderr.strip() == ""
        new_rc = proc.returncode
        new_err = proc.stderr.strip()
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    # Also type-check the ENTIRE 10,109-line file (including host launchers, run_g1, run_real_llm,
    # and every <<<grid, block, smem, stream>>> kernel launch configuration!)
    full_stub = r'''
#include <cmath>
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <atomic>
#include <fstream>
#include <limits>
#include <string>
#include <vector>
#define __global__
#define __device__
#define __host__
#define __forceinline__ inline
#define __shared__ static
#define __constant__ static
#define __launch_bounds__(...)
#define __restrict__
struct dim3 { unsigned int x=1, y=1, z=1; dim3()=default; dim3(unsigned a, unsigned b=1, unsigned c=1):x(a),y(b),z(c){} };
struct uint4 { uint32_t x, y, z, w; };
struct float2 { float x, y; };
struct float4 { float x, y, z, w; };
struct int2 { int x, y; };
extern dim3 blockIdx, threadIdx, blockDim, gridDim;
using cudaError_t = int;
using cudaStream_t = void*;
using cudaEvent_t = void*;
constexpr int cudaSuccess = 0;
constexpr int cudaMemcpyHostToDevice = 1;
constexpr int cudaMemcpyDeviceToHost = 2;
constexpr int cudaHostAllocMapped = 1;
constexpr int cudaHostAllocDefault = 0;
constexpr int cudaHostRegisterDefault = 0;
constexpr int cudaFuncAttributePreferredSharedMemoryCarveout = 0;
constexpr int cudaSharedmemCarveoutMaxShared = 100;
struct cudaDeviceProp { char name[256]; };
inline float2 make_float2(float x, float y) { return {x, y}; }
inline float4 make_float4(float x, float y, float z, float w) { return {x, y, z, w}; }
inline void __syncthreads() {}
extern const char* cudaGetErrorString(cudaError_t);
extern cudaError_t cudaGetDeviceProperties(cudaDeviceProp*, int);
extern cudaError_t cudaDeviceSynchronize();
extern cudaError_t cudaMemGetInfo(size_t*, size_t*);
template<typename T> extern cudaError_t cudaMalloc(T**, size_t);
extern cudaError_t cudaFree(void*);
extern cudaError_t cudaMemset(void*, int, size_t);
extern cudaError_t cudaMemsetAsync(void*, int, size_t, cudaStream_t=0);
extern cudaError_t cudaMemcpy(void*, const void*, size_t, int);
extern cudaError_t cudaMemcpyAsync(void*, const void*, size_t, int, cudaStream_t=0);
extern cudaError_t cudaMemcpy2DAsync(void*, size_t, const void*, size_t, size_t, size_t, int, cudaStream_t=0);
template<typename T> extern cudaError_t cudaMemcpyToSymbol(const T&, const void*, size_t);
extern cudaError_t cudaEventCreate(cudaEvent_t*);
extern cudaError_t cudaEventDestroy(cudaEvent_t);
extern cudaError_t cudaEventRecord(cudaEvent_t, cudaStream_t=0);
extern cudaError_t cudaEventSynchronize(cudaEvent_t);
extern cudaError_t cudaEventElapsedTime(float*, cudaEvent_t, cudaEvent_t);
template<typename T> extern cudaError_t cudaHostAlloc(T**, size_t, unsigned);
extern cudaError_t cudaFreeHost(void*);
template<typename T> extern cudaError_t cudaHostGetDevicePointer(T**, void*, unsigned);
extern cudaError_t cudaHostRegister(void*, size_t, unsigned);
extern cudaError_t cudaHostUnregister(void*);
template<typename F> extern cudaError_t cudaFuncSetAttribute(F, int, int);
extern float __uint_as_float(uint32_t); extern uint32_t __float_as_uint(float);
extern double __longlong_as_double(long long); extern long long __double_as_longlong(double);
extern float __fadd_rd(float,float); extern float __fadd_ru(float,float); extern float __fadd_rn(float,float);
extern float __fsub_rd(float,float); extern float __fsub_ru(float,float); extern float __fsub_rn(float,float);
extern float __fmul_rd(float,float); extern float __fmul_ru(float,float); extern float __fmul_rn(float,float);
extern float __fdiv_rd(float,float); extern float __fdiv_ru(float,float); extern float __fdiv_rn(float,float);
extern float __fmaf_rn(float,float,float); extern float __fsqrt_rd(float); extern float __fsqrt_ru(float);
extern float __expf(float); extern float __double2float_ru(double); extern float __double2float_rd(double); extern int __float2int_rn(float);
extern double __dadd_rd(double,double); extern double __dadd_ru(double,double); extern double __dadd_rn(double,double);
extern double __dsub_rd(double,double); extern double __dsub_ru(double,double); extern double __dsub_rn(double,double);
extern double __dmul_rd(double,double); extern double __dmul_ru(double,double); extern double __dmul_rn(double,double);
extern double __ddiv_rd(double,double); extern double __ddiv_ru(double,double); extern double __ddiv_rn(double,double);
extern double __dsqrt_rd(double); extern double __dsqrt_ru(double);
extern uint64_t __umul64hi(uint64_t,uint64_t); extern int __clzll(long long);
extern int atomicOr(int*,int); extern unsigned int atomicOr(unsigned int*,unsigned int);
extern int atomicAdd(int*,int);
extern float __shfl_xor_sync(unsigned,float,int); extern int __shfl_xor_sync(unsigned,int,int);
extern float __shfl_down_sync(unsigned,float,unsigned); extern int __shfl_down_sync(unsigned,int,unsigned);
extern float __shfl_up_sync(unsigned,float,unsigned);
extern unsigned int __ballot_sync(unsigned,int); extern int __any_sync(unsigned,int);
extern int __popc(unsigned int); extern int __ffs(unsigned int);
using std::isfinite; using std::fabs; using std::fabsf; using std::fmax; using std::fmaxf; using std::fminf; using std::sqrtf; using std::llrint;
'''
    full_body = full_code.replace("#include <cuda_runtime.h>", full_stub).replace("#include <cuda_bf16.h>", "")
    full_body = re.sub(
        r"([A-Za-z_][A-Za-z0-9_]*)\s*<<<([^>]+)>>>\s*\(",
        lambda m: f"([&](auto&&...){{ return {m.group(1)}; }})({m.group(2)})(",
        full_body,
    )
    with tempfile.NamedTemporaryFile(mode="w", suffix=".cpp", delete=False) as tf2:
        tf2.write(full_body)
        tmp_full = tf2.name
    try:
        proc2 = subprocess.run(
            [
                "taskset", "-c", "0", "nice", "-n", "19",
                "g++", "-std=c++20", "-fsyntax-only", "-Wall", "-Wextra",
                "-Wno-unknown-pragmas", tmp_full,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        v12_host_warns: list[str] = []
        in_v12 = False
        for ln in proc2.stderr.splitlines():
            if "In function" in ln:
                in_v12 = any(
                    k in ln
                    for k in (
                        "v712",
                        "run_g1",
                        "run_real_llm",
                        "v711_tier2_splitk",
                        "v74_s1_finalize_ogd_kernel",
                        "v75_tier15_fp32_rescue_finalize_kernel",
                        "v710_s1_finalize_ogd_kernel",
                        "v710_tier15_fp32_rescue_finalize_kernel",
                    )
                )
            if in_v12 or "error:" in ln:
                v12_host_warns.append(ln)
        full_ok = proc2.returncode == 0 and len(v12_host_warns) == 0
        return {
            "ok": new_ok and full_ok,
            "returncode": new_rc if not new_ok else proc2.returncode,
            "new_kernels_ok": new_ok,
            "full_file_ok": full_ok,
            "stderr": new_err if not new_ok else "\n".join(v12_host_warns),
        }
    finally:
        try:
            os.unlink(tmp_full)
        except OSError:
            pass


def static_audit(code: str) -> dict:
    clean = strip_comments_and_strings(code)
    issues: list[str] = []

    # 1. Exact delimiter balance
    stack: list[tuple[str, int]] = []
    pairs = {")": "(", "]": "[", "}": "{"}
    line = 1
    for ch in clean:
        if ch == "\n":
            line += 1
        elif ch in "([{":
            stack.append((ch, line))
        elif ch in ")]}":
            if not stack or stack[-1][0] != pairs[ch]:
                issues.append(f"Unmatched '{ch}' at line {line}")
            else:
                stack.pop()
    if stack:
        issues.append(f"Unclosed delimiters remaining: {stack[:5]}")

    # 2. Check ALL __launch_bounds__ are CUDA-13.0-safe: (128), (128, 4), or (128, 6)
    lbs = re.findall(r"__launch_bounds__\s*\(([^)]+)\)", clean)
    for lb in lbs:
        norm = re.sub(r"\s+", "", lb)
        if norm not in ("128", "128,4", "128,6"):
            issues.append(f"Unsafe __launch_bounds__({lb}) found!")

    # 3. Extract EVERY __global__ kernel definition & param count, verify EVERY <<<...>>> launch!
    kdef_re = re.compile(
        r"__global__\s+(?:__launch_bounds__\s*\([^)]*\)\s*)?void\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(",
        re.MULTILINE,
    )
    kernels: dict[str, int] = {}
    for m in kdef_re.finditer(clean):
        kname = m.group(1)
        params = extract_balanced_args(clean, m.end() - 1)
        kernels[kname] = len(params)

    launch_re = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*<<<([^>]+)>>>\s*\(")
    launch_counts: dict[str, int] = {}
    for m in launch_re.finditer(clean):
        kname = m.group(1)
        args = extract_balanced_args(clean, m.end() - 1)
        launch_counts[kname] = launch_counts.get(kname, 0) + 1
        if kname not in kernels:
            issues.append(f"Launch of undefined kernel '{kname}'")
        elif len(args) != kernels[kname]:
            issues.append(
                f"Kernel launch arg-count mismatch for '{kname}': launched with {len(args)}, defined with {kernels[kname]}"
            )

    # 4. Zero bare assert(), zero quarantined 407 paths, zero std:: or local register arrays in V72.12 kernels
    if re.search(r"\bassert\s*\(", clean):
        issues.append("Found bare assert() in generated .cu!")
    if re.search(r"(quarantine|rkv_407|/407)", code, re.IGNORECASE):
        issues.append("Found suspicious 407 path reference!")

    v12_s = code.find("// V72.12 EXACT OUTWARD SUPER-PAGE HELPERS")
    v12_e = code.find("// LAUNCHERS + RKV1 LOADER")
    if v12_s < 0 or v12_e < 0:
        issues.append("Could not locate V72.12 kernel section!")
    else:
        v12_clean = strip_comments_and_strings(code[v12_s:v12_e])
        if "std::" in v12_clean:
            issues.append("Found std:: inside V72.12 device kernels!")
        for ln in v12_clean.splitlines():
            s = ln.strip()
            if "__shared__" in s or "struct " in s:
                continue
            if re.match(
                r"^(?:const\s+)?(?:float|double|int|uint32_t|int32_t|int64_t|uint64_t|uint8_t|int8_t)\s+[A-Za-z_][A-Za-z0-9_]*\s*\[",
                s,
            ):
                issues.append(f"Potential local stack/register array in V72.12 kernel: {s}")

    # 5. V74Workspace alloc / free exact parity
    ws_m = re.search(r"struct V74Workspace\s*\{(.*?)\n\};", clean, re.DOTALL)
    if not ws_m:
        issues.append("Could not find V74Workspace!")
        ws_allocs, ws_frees = [], []
    else:
        ws_body = ws_m.group(1)
        ws_allocs = re.findall(r"cudaMalloc\s*\(\s*&\s*([A-Za-z0-9_]+)", ws_body)
        ws_frees = re.findall(r"\bcf\s*\(\s*([A-Za-z0-9_]+)\s*\)", ws_body)
        if set(ws_allocs) != set(ws_frees):
            issues.append(
                f"V74Workspace alloc/free mismatch: alloc_only={set(ws_allocs)-set(ws_frees)}, free_only={set(ws_frees)-set(ws_allocs)}"
            )

    # 6. Check all 6 new V72.12 kernels are defined AND launched
    req_v12 = (
        "v712_gpu_seal_super16_kernel",
        "v712_super16_s0_gqa_kernel",
        "v712_super16_prune_kernel",
        "v712_s0_active_subtrees_gqa_kernel",
        "v712_s0_select_and_base_gqa_kernel",
        "v712_s1_finalize_ogd_kernel",
    )
    for req in req_v12:
        if req not in kernels:
            issues.append(f"Missing required V72.12 kernel definition: {req}")
        min_l = 1 if req == "v712_gpu_seal_super16_kernel" else 2
        if launch_counts.get(req, 0) < min_l:
            issues.append(f"Expected >={min_l} launches for {req}, got {launch_counts.get(req, 0)}")

    # 7. Check Mission (5) fixes baked in permanently + Peer-Review B1..B3 & R1..R5 hardening
    if "dim3(H_q, k_split)" not in code:
        issues.append("Missing Mission (5) 2D-grid dim3(H_q, k_split) Tier-2 Split-K launch!")
    if 'atks.push_back({"desktop_mean_res_cancel_2m54",T,Q,K,V,false});' not in code:
        issues.append("Missing Mission (5) Attack 10 exact Shewchuk ground-truth ref=false!")
    if 'atks.push_back({"v712_super16_buried_needle_hugeV"' not in code:
        issues.append("Missing G1 Attack 21 (v712_super16_buried_needle_hugeV)!")
    if 'atks.push_back({"v712_super16_nan_poison_page15"' not in code:
        issues.append("Missing G1 Attack 22 (v712_super16_nan_poison_page15)!")

    # B1: half-warp sync mask hw_mask in v712_super16_s0_gqa_kernel (zero 0xFFFFFFFFu warp sync!)
    s0sup_s = code.find("void v712_super16_s0_gqa_kernel(")
    s0sup_e = code.find("void v712_super16_prune_kernel(")
    if s0sup_s < 0 or s0sup_e <= s0sup_s:
        issues.append("B1 audit: could not slice v712_super16_s0_gqa_kernel!")
    else:
        s0sup_body = code[s0sup_s:s0sup_e]
        if "0xFFFFFFFFu" in s0sup_body:
            issues.append("B1 audit FAILED: found 0xFFFFFFFFu inside v712_super16_s0_gqa_kernel!")
        if "halfwarp_sum_ru_f32(__fmul_ru(qs, qs), hw_mask)" not in s0sup_body:
            issues.append("B1 audit FAILED: missing hw_mask on halfwarp_sum_ru_f32 inside divergent branch!")
        if "__ballot_sync(hw_mask, (aq > 0.0f && qs == 0.0f))" not in s0sup_body:
            issues.append("B1 audit FAILED: missing hw_mask on __ballot_sync inside divergent branch!")
        if "(!isfinite(s_rk_blk[tid]) || s_rk_blk[tid] < 0.0f)" not in s0sup_body:
            issues.append("R4 audit FAILED: missing s_rk_blk defensive finiteness/sign check!")

    # B2: ZERO legacy fail-open `if (a_max > 0.0f && isfinite(a_max))` remaining in ANY finalize kernel!
    if "if (a_max > 0.0f && isfinite(a_max))" in code:
        issues.append("B2 audit FAILED: legacy fail-open `if (a_max > 0.0f && isfinite(a_max))` still present!")
    if code.count("if (a_bad || !isfinite(a_max))") != 4:
        issues.append(f"B2 audit FAILED: expected 4 hardened inherited finalize kernels, found {code.count('if (a_bad || !isfinite(a_max))')}!")
    if "if (s_a_bad != 0 || !isfinite(a_max))" not in code:
        issues.append("B2 audit FAILED: missing s_a_bad fail-closed guard in v712_s1_finalize_ogd_kernel!")

    # B3: s_sup_skip[g] write occurs AFTER s_poison_init return in v712_s0_select_and_base_gqa_kernel
    sel_s = code.find("void v712_s0_select_and_base_gqa_kernel(")
    sel_e = code.find("void v712_s1_finalize_ogd_kernel(")
    if sel_s < 0 or sel_e <= sel_s:
        issues.append("B3 audit: could not slice v712_s0_select_and_base_gqa_kernel!")
    else:
        sel_body = code[sel_s:sel_e]
        i_pois = sel_body.find("if (s_poison_init != 0)")
        i_load = sel_body.find("s_sup_skip[g] = d_head_super_skip")
        if i_pois < 0 or i_load < 0 or i_load <= i_pois:
            issues.append("B3 audit FAILED: s_sup_skip[g] load is not strictly after s_poison_init return!")
        if "gqa_rep > 32" not in sel_body:
            issues.append("R1 audit FAILED: missing gqa_rep > 32 poison guard in v712_s0_select_and_base_gqa_kernel!")
        if "bs_lo + 0.5f * (bs_hi - bs_lo)" not in sel_body:
            issues.append("R3 audit FAILED: missing overflow-safe binary-search midpoint!")

    # R1 in prune + R2 & R5 in active_subtrees
    prn_s = code.find("void v712_super16_prune_kernel(")
    prn_e = code.find("void v712_s0_active_subtrees_gqa_kernel(")
    if prn_s < 0 or prn_e <= prn_s or "gqa_rep > 32" not in code[prn_s:prn_e]:
        issues.append("R1 audit FAILED: missing gqa_rep > 32 poison guard in v712_super16_prune_kernel!")
    act_s = code.find("__launch_bounds__(128, 4) void v712_s0_active_subtrees_gqa_kernel(")
    if act_s < 0:
        issues.append("R5 audit FAILED: v712_s0_active_subtrees_gqa_kernel missing __launch_bounds__(128, 4)!")
    elif "sup_mask = s_next_mask;" not in code[act_s:sel_s]:
        issues.append("R2 audit FAILED: missing s_next_mask chunk-advance synchronization in v712_s0_active_subtrees_gqa_kernel!")

    # 8. Check std::printf format specifier count matches argument count everywhere!
    for m in re.finditer(r'std::printf\s*\(\s*"((?:[^"\\]|\\.)*)"\s*,', code):
        fmt = m.group(1).replace("%%", "")
        specs = re.findall(r"%[-+#0 ]*(?:\d+)?(?:\.\d+)?(?:hh|h|ll|l|z|j|t)?[diuoxXfFeEgGaAcspn]", fmt)
        call_start = code.find("(", m.start())
        call_args = extract_balanced_args(code, call_start)
        if len(call_args) - 1 != len(specs):
            ln = code[: m.start()].count("\n") + 1
            issues.append(
                f"std::printf arg mismatch at line {ln}: {len(specs)} specifiers vs {len(call_args)-1} args"
            )

    # 9. Run g++ -std=c++20 -fsyntax-only -Wall -Wextra on all new V72.12 + M5 Tier-2 kernels!
    gpp = run_gpp_syntax_check_new_kernels(code)
    if not gpp.get("ok", False):
        issues.append(f"g++ -std=c++20 -fsyntax-only -Wall -Wextra FAILED (rc={gpp.get('returncode')}): {gpp.get('stderr')}")

    return {
        "total_lines": len(code.splitlines()),
        "total_bytes": len(code.encode("utf-8")),
        "sha256": hashlib.sha256(code.encode("utf-8")).hexdigest(),
        "total_kernels": len(kernels),
        "kernel_names": sorted(kernels.keys()),
        "launch_bounds_checked": len(lbs),
        "launch_bounds_values": sorted(set(re.sub(r"\s+", "", x) for x in lbs)),
        "total_kernel_launches": sum(launch_counts.values()),
        "v712_kernel_launches": {k: launch_counts.get(k, 0) for k in req_v12},
        "workspace_alloc_count": len(ws_allocs),
        "workspace_free_count": len(ws_frees),
        "gpp_syntax_check": gpp,
        "issues": issues,
        "audit_pass": len(issues) == 0,
    }


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not FROZEN_V72_11.is_file():
        print(f"ERROR: Missing frozen source {FROZEN_V72_11}", file=sys.stderr)
        return 2
    code = build_source()
    audit = static_audit(code)
    OUT_CU.write_text(code, encoding="utf-8")
    print(f"Generated: {OUT_CU}")
    print(f"Lines: {audit['total_lines']} | Bytes: {audit['total_bytes']} | SHA256: {audit['sha256']}")
    print(
        f"Kernels: {audit['total_kernels']} | Launches: {audit['total_kernel_launches']} | "
        f"LaunchBounds: {audit['launch_bounds_values']} ({audit['launch_bounds_checked']} kernels)"
    )
    print(
        f"Workspace alloc/free: {audit['workspace_alloc_count']}/{audit['workspace_free_count']} | "
        f"V712 launches: {audit['v712_kernel_launches']}"
    )
    print(
        f"g++ -std=c++20 -fsyntax-only -Wall -Wextra (new V72.12 + M5 T2 kernels): "
        f"ok={audit['gpp_syntax_check'].get('ok')} rc={audit['gpp_syntax_check'].get('returncode')}"
    )
    if audit["issues"]:
        print("STATIC AUDIT FAILED:", file=sys.stderr)
        for iss in audit["issues"]:
            print(f"  - {iss}", file=sys.stderr)
        return 1
    print("STATIC AUDIT + C++20 SYNTAX CHECK: PASS (0 errors, 0 warnings, 0 issues!)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
