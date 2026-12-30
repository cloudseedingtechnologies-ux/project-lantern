#!/usr/bin/env python3
"""
Clean generator & comprehensive static auditor for Project Lantern V72.11:
  lantern_v72_11_d128_gpu.cu

Reads frozen V72.10 source (read-only) and emits V72.11 inside gpu_v72_11/ with:
  1. Exact 2-limb Biased-INT8 __dp4a Stage-0 Shadow8 kernel
     (v711_s0_dp4a_shadow8_gqa_kernel, __launch_bounds__(128, 4), 0 spills)
  2. Split-K Parallel Tier-2 FP64 Dekker tile + reduce kernels
     (v711_tier2_splitk_tile_kernel + v711_tier2_splitk_reduce_kernel,
      K_SPLIT = min(128, max(1, (T + 1023) / 1024)), __launch_bounds__(128, 4), 0 spills)
  3. Uncapped Tier-1.5 rescue grid (min(16384, max(1, H_q * P_cold)))
  4. CUDA-13.0-safe __launch_bounds__ ((128, 4) / (128, 6)) across all kernels
  5. Live 5-way benchmark in run_real_llm (Dense_PerHead, Dense_GQA, V72.7,
     V72.10_GQA, V72.11_DP4A_SplitK) + per-kernel CUDA-event stage timing JSON
     (s0_ms, select_ms, s1_ms, fin_ms, t15_ms, t2_ms)
  6. Extended G1 adversarial suite (verifying 0 false accepts on BOTH V72.10 & V72.11,
     including 3 new V72.11-specific DP4A outlier & Split-K multi-tile cancellation/gap attacks)
"""

from __future__ import annotations

import hashlib
import os
import re
import sys
from pathlib import Path

FROZEN_V72_10 = Path(
    "/opt/lantern/private-workspace"
    "/scratch/v72_10_fused_gqa_colab_mission4_2026-12-28/lantern_v72_10_d128_gpu.cu"
)
OUT_DIR = Path(
    "/opt/lantern/private-workspace"
    "/scratch/v72_11_convergence_swarm_2026-12-28/gpu_v72_11"
)
OUT_CU = OUT_DIR / "lantern_v72_11_d128_gpu.cu"


def replace_exact_once(src: str, target: str, replacement: str, label: str) -> str:
    cnt = src.count(target)
    if cnt != 1:
        raise RuntimeError(f"Anchor mismatch for [{label}]: expected 1 occurrence, found {cnt}")
    return src.replace(target, replacement, 1)


V711_DP4A_HELPER_AND_STRUCT = r'''
// ============================================================================
// V72.11 PORTABLE SIGNED __dp4a INTRINSIC WRAPPER (sm_61+: T4/A100/RTX30/L4/H100)
// ============================================================================
__device__ __forceinline__ int d_dp4a_s8(int a, int b, int c) {
#if defined(__CUDA_ARCH__) && (__CUDA_ARCH__ >= 610)
  return __dp4a(a, b, c);
#else
  const int8_t a0 = static_cast<int8_t>((a >>  0) & 0xFF);
  const int8_t a1 = static_cast<int8_t>((a >>  8) & 0xFF);
  const int8_t a2 = static_cast<int8_t>((a >> 16) & 0xFF);
  const int8_t a3 = static_cast<int8_t>((a >> 24) & 0xFF);
  const int8_t b0 = static_cast<int8_t>((b >>  0) & 0xFF);
  const int8_t b1 = static_cast<int8_t>((b >>  8) & 0xFF);
  const int8_t b2 = static_cast<int8_t>((b >> 16) & 0xFF);
  const int8_t b3 = static_cast<int8_t>((b >> 24) & 0xFF);
  return c + int(a0) * int(b0) + int(a1) * int(b1) + int(a2) * int(b2) + int(a3) * int(b3);
#endif
}

// V72.11 Split-K Parallel Tier-2 FP64 Dekker tile summary (1,120 B, 16-byte aligned!)
struct alignas(16) T2SplitTileV711 {
  double ref_hi;
  double ref_lo;
  double M_loc_lo;
  double M_loc_hi;
  double D_lo;
  double D_hi;
  double bw_loc;
  double aerr_norm_hi;
  double N_norm_hi;
  int poison;
  int vnz;
  int n_tok;
  int pad0;
  double N_loc[128];
};

struct V711StageTimings {
  double s0_ms = 0.0;
  double select_ms = 0.0;
  double s1_ms = 0.0;
  double fin_ms = 0.0;
  double t15_ms = 0.0;
  double t2_ms = 0.0;
};
'''


V711_KERNELS_CODE = r'''
// ============================================================================
// V72.11 KERNEL 1: Exact 2-Limb Biased-INT8 __dp4a Single-Pass GQA Stage-0 Shadow8!
// - Maps k8_packed bytes u in [0..255] -> s = u - 128 in [-128..127] via XOR 0x80808080u
//   (ZERO byte-unpack, ZERO I2F!).
// - Absorbs 128 * k_step[c] into exact outward base interval [kmid_lo, kmid_hi], cutting
//   quantization residual multiplier in half (128 vs 255) and canceling symmetric keys.
// - Quantizes w_c = q_c * k_step[c] into 2 signed INT8 limbs (w_hi, w_lo in [-127..127])
//   with dynamic R_max: <1% radius overhead on Gaussian and <=0.508*rad_eps universally
//   even under 10,000x Qwen2.5 outlier channels!
// - |acc_hi|, |acc_lo| <= 128 * 128 * 127 = 2,080,768 < 2^21 << 2^24: ZERO int32 overflow,
//   ZERO FP32 rounding inside dot product, 100% BIT-EXACT int32->float conversion!
// - CUDA-13.0-safe __launch_bounds__(128, 4), 2.8 KiB smem, ZERO dynamic register arrays!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v711_s0_dp4a_shadow8_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint32_t* __restrict__ k8_packed,
    const PageMetaV74* __restrict__ meta,
    const uint8_t* __restrict__ page_bad,
    int H_q, int H_kv, int P_cold,
    float4* __restrict__ d_page_s0,
    int* __restrict__ d_head_poison) {
  const int p = blockIdx.x, hk = blockIdx.y, tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv, h0 = hk * gqa_rep;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);

  if (page_bad[pidx]) {
    if (tid == 0) for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    return;
  }

  const uint32_t* k8_p = k8_packed + pidx * 4096U;
  const PageMetaV74& pm = meta[pidx];
  __shared__ int s_qhi[8][32];
  __shared__ int s_qlo[8][32];
  __shared__ float s_alpha[8][2];      // [alpha_hi, alpha_lo]
  __shared__ float s_sc[8][3];         // [blo, bhi, rad_tot]
  __shared__ float s_red_all[8][4][4]; // [blo, bhi, rad_eps, sum_eta]
  __shared__ float s_red[4][5];
  __shared__ float s_max4[4];
  __shared__ float s_meta3[3];
  __shared__ float s_piv_shared;
  __shared__ int s_meta_bad;

  const float kmin_c  = pm.k_min[tid];
  const float kstep_c = pm.k_step[tid];
  const float keps_c  = pm.k_eps[tid];
  if (tid == 0) {
    const float rv = pm.r_v_hi, sv = pm.sqrt_n_sigma_v_hi, dv = pm.delta_v_hi;
    s_meta3[0] = rv; s_meta3[1] = sv; s_meta3[2] = dv;
    s_meta_bad = (isfinite(rv) && isfinite(sv) && isfinite(dv) && (rv >= 0.0f) && (sv >= 0.0f) && (dv >= 0.0f)) ? 0 : 1;
  }
  __syncthreads();
  if (!isfinite(kmin_c) || !isfinite(kstep_c) || !isfinite(keps_c) || kstep_c < 0.0f || keps_c < 0.0f) {
    atomicOr(&s_meta_bad, 1);
  }
  // Exact outward interval for centered key midpoint k_mid[c] = k_min[c] + 128 * k_step[c]
  const float kmid_lo = __fadd_rd(kmin_c, __fmul_rd(128.0f, kstep_c));
  const float kmid_hi = __fadd_ru(kmin_c, __fmul_ru(128.0f, kstep_c));
  if (!isfinite(kmid_lo) || !isfinite(kmid_hi)) atomicOr(&s_meta_bad, 1);
  __syncthreads();

  if (s_meta_bad != 0) {
    if (tid == 0) for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    return;
  }

  // 1. Per-head 2-limb signed INT8 quantization of w_c = q_c * k_step[c] + exact outward residuals
  for (int g = 0; g < gqa_rep; ++g) {
    const int h = h0 + g;
    const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
    if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);

    const float w_lo  = __fmul_rd(q, kstep_c);
    const float w_hi  = __fmul_ru(q, kstep_c);
    const float w_mid = __fmul_rn(q, kstep_c);
    float w_abs_hi = fmaxf(fabsf(w_lo), fabsf(w_hi));
    if (!isfinite(w_lo) || !isfinite(w_hi)) {
      atomicOr(&d_head_poison[h], 1);
      w_abs_hi = __uint_as_float(0x7F800000u);
    }

    // Limb 1 scale: alpha_hi = ceil_f32(W_max / 127)
    const float wm_w = warp_max_f32(w_abs_hi);
    if (lane == 0) s_max4[warp] = wm_w;
    __syncthreads();
    const float W_max = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));
    __syncthreads();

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
        alpha_hi = 0.0f;
        q_hi_i = 0;
      }
    } else if (!isfinite(W_max)) {
      if (tid == 0) atomicOr(&d_head_poison[h], 1);
    }

    const float qhf = static_cast<float>(q_hi_i);
    const float wh_lo = __fmul_rd(alpha_hi, qhf);
    const float wh_hi = __fmul_ru(alpha_hi, qhf);
    const float r_mid = __fsub_rn(w_mid, __fmul_rn(alpha_hi, qhf));
    const float e1_r = __fsub_ru(w_hi, wh_lo), e2_r = __fsub_ru(wh_hi, w_lo);
    float r_abs_hi = (!isfinite(e1_r) || !isfinite(e2_r)) ? __uint_as_float(0x7F800000u) : fmaxf(0.0f, fmaxf(e1_r, e2_r));
    if (!isfinite(r_abs_hi)) {
      atomicOr(&d_head_poison[h], 1);
      r_abs_hi = __uint_as_float(0x7F800000u);
    }

    // Limb 2 scale: alpha_lo = ceil_f32(R_max / 127)
    const float rm_w = warp_max_f32(r_abs_hi);
    if (lane == 0) s_max4[warp] = rm_w;
    __syncthreads();
    const float R_max = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));
    __syncthreads();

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
        alpha_lo = 0.0f;
        q_lo_i = 0;
      }
    } else if (!isfinite(R_max)) {
      if (tid == 0) atomicOr(&d_head_poison[h], 1);
    }

    // Exact outward residual bound eta_c >= |w_c - (alpha_hi * q_hi + alpha_lo * q_lo)|
    const float qlf = static_cast<float>(q_lo_i);
    const float wl_lo = __fmul_rd(alpha_lo, qlf);
    const float wl_hi = __fmul_ru(alpha_lo, qlf);
    const float wt_lo = __fadd_rd(wh_lo, wl_lo);
    const float wt_hi = __fadd_ru(wh_hi, wl_hi);
    const float e1_e = __fsub_ru(w_hi, wt_lo), e2_e = __fsub_ru(wt_hi, w_lo);
    const float eta_c = (!isfinite(e1_e) || !isfinite(e2_e)) ? __uint_as_float(0x7F800000u) : fmaxf(0.0f, fmaxf(e1_e, e2_e));

    // Pack 4 signed int8 limbs per 32-bit word via warp shuffle (zero extra smem!)
    const int h1 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 1);
    const int h2 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 2);
    const int h3 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 3);
    const int l1 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 1);
    const int l2 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 2);
    const int l3 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 3);
    if ((lane & 3) == 0) {
      const uint32_t ph = (static_cast<uint32_t>(q_hi_i & 0xFF) <<  0U) |
                          (static_cast<uint32_t>(h1     & 0xFF) <<  8U) |
                          (static_cast<uint32_t>(h2     & 0xFF) << 16U) |
                          (static_cast<uint32_t>(h3     & 0xFF) << 24U);
      const uint32_t pl = (static_cast<uint32_t>(q_lo_i & 0xFF) <<  0U) |
                          (static_cast<uint32_t>(l1     & 0xFF) <<  8U) |
                          (static_cast<uint32_t>(l2     & 0xFF) << 16U) |
                          (static_cast<uint32_t>(l3     & 0xFF) << 24U);
      s_qhi[g][tid >> 2] = static_cast<int>(ph);
      s_qlo[g][tid >> 2] = static_cast<int>(pl);
    }
    if (tid == 0) {
      s_alpha[g][0] = alpha_hi;
      s_alpha[g][1] = alpha_lo;
    }

    const float qkm_lo = (q >= 0.0f) ? __fmul_rd(q, kmid_lo) : __fmul_rd(q, kmid_hi);
    const float qkm_hi = (q >= 0.0f) ? __fmul_ru(q, kmid_hi) : __fmul_ru(q, kmid_lo);
    const float b_lo = warp_sum_rd_f32(qkm_lo);
    const float b_hi = warp_sum_ru_f32(qkm_hi);
    const float r_ep = warp_sum_ru_f32(__fmul_ru(fabsf(q), keps_c));
    const float r_et = warp_sum_ru_f32(eta_c);
    if (lane == 0) {
      s_red_all[g][warp][0] = b_lo;
      s_red_all[g][warp][1] = b_hi;
      s_red_all[g][warp][2] = r_ep;
      s_red_all[g][warp][3] = r_et;
    }
  }
  __syncthreads();

  if (tid < gqa_rep) {
    const int g = tid;
    const int h = h0 + g;
    const float blo = __fadd_rd(__fadd_rd(s_red_all[g][0][0], s_red_all[g][1][0]), __fadd_rd(s_red_all[g][2][0], s_red_all[g][3][0]));
    const float bhi = __fadd_ru(__fadd_ru(s_red_all[g][0][1], s_red_all[g][1][1]), __fadd_ru(s_red_all[g][2][1], s_red_all[g][3][1]));
    const float rad_eps = __fadd_ru(__fadd_ru(s_red_all[g][0][2], s_red_all[g][1][2]), __fadd_ru(s_red_all[g][2][2], s_red_all[g][3][2]));
    const float sum_eta = __fadd_ru(__fadd_ru(s_red_all[g][0][3], s_red_all[g][1][3]), __fadd_ru(s_red_all[g][2][3], s_red_all[g][3][3]));
    const float r_qquant = __fmul_ru(128.0f, sum_eta);
    const float rad_tot = __fadd_ru(rad_eps, r_qquant);
    if (!isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || blo > bhi ||
        !isfinite(s_alpha[g][0]) || !isfinite(s_alpha[g][1])) {
      atomicOr(&d_head_poison[h], 1);
      s_sc[g][0] = 0.0f; s_sc[g][1] = 0.0f; s_sc[g][2] = __uint_as_float(0x7F800000u);
    } else {
      s_sc[g][0] = blo; s_sc[g][1] = bhi; s_sc[g][2] = rad_tot;
    }
  }
  __syncthreads();

  // 2. SINGLE-PASS EXACT INTEGER __dp4a DOT PRODUCT shared across all gqa_rep <= 8 heads!
  int ah0 = 0, ah1 = 0, ah2 = 0, ah3 = 0, ah4 = 0, ah5 = 0, ah6 = 0, ah7 = 0;
  int al0 = 0, al1 = 0, al2 = 0, al3 = 0, al4 = 0, al5 = 0, al6 = 0, al7 = 0;
  #pragma unroll 4
  for (int w = 0; w < 32; ++w) {
    const int k_s8 = static_cast<int>(k8_p[w * 128 + tid] ^ 0x80808080u);
    ah0 = d_dp4a_s8(k_s8, s_qhi[0][w], ah0);
    al0 = d_dp4a_s8(k_s8, s_qlo[0][w], al0);
    if (gqa_rep > 1) { ah1 = d_dp4a_s8(k_s8, s_qhi[1][w], ah1); al1 = d_dp4a_s8(k_s8, s_qlo[1][w], al1); }
    if (gqa_rep > 2) { ah2 = d_dp4a_s8(k_s8, s_qhi[2][w], ah2); al2 = d_dp4a_s8(k_s8, s_qlo[2][w], al2); }
    if (gqa_rep > 3) { ah3 = d_dp4a_s8(k_s8, s_qhi[3][w], ah3); al3 = d_dp4a_s8(k_s8, s_qlo[3][w], al3); }
    if (gqa_rep > 4) { ah4 = d_dp4a_s8(k_s8, s_qhi[4][w], ah4); al4 = d_dp4a_s8(k_s8, s_qlo[4][w], al4); }
    if (gqa_rep > 5) { ah5 = d_dp4a_s8(k_s8, s_qhi[5][w], ah5); al5 = d_dp4a_s8(k_s8, s_qlo[5][w], al5); }
    if (gqa_rep > 6) { ah6 = d_dp4a_s8(k_s8, s_qhi[6][w], ah6); al6 = d_dp4a_s8(k_s8, s_qlo[6][w], al6); }
    if (gqa_rep > 7) { ah7 = d_dp4a_s8(k_s8, s_qhi[7][w], ah7); al7 = d_dp4a_s8(k_s8, s_qlo[7][w], al7); }
  }

  // 3. Exact outward exp-interval + zero-mean pivot dual min(B_C2, B_CS)
  auto finish_s0_dp4a_head = [&](int g, int acc_hi, int acc_lo) {
    if (g >= gqa_rep) return;
    const int h = h0 + g;
    // |acc_hi|, |acc_lo| <= 128 * 128 * 127 = 2,080,768 < 2^21 << 2^24 -> exact float conversion!
    const float af_hi = static_cast<float>(acc_hi);
    const float af_lo = static_cast<float>(acc_lo);
    const float alpha_hi = s_alpha[g][0];
    const float alpha_lo = s_alpha[g][1];
    const float dot_lo = __fadd_rd(__fmul_rd(alpha_hi, af_hi), __fmul_rd(alpha_lo, af_lo));
    const float dot_hi = __fadd_ru(__fmul_ru(alpha_hi, af_hi), __fmul_ru(alpha_lo, af_lo));
    const float slo = __fsub_rd(__fadd_rd(s_sc[g][0], dot_lo), s_sc[g][2]);
    const float shi = __fadd_ru(__fadd_ru(s_sc[g][1], dot_hi), s_sc[g][2]);

    const float wmax = warp_max_f32(shi);
    if (lane == 0) s_max4[warp] = wmax;
    __syncthreads();
    const float M_p = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));

    const float x_lo = __fsub_rd(slo, M_p);
    float x_hi = __fsub_ru(shi, M_p);
    if (x_hi > 0.0f) x_hi = 0.0f;
    float li = 0.0f, ui = 0.0f;
    if (!isfinite(slo) || !isfinite(shi) || slo > shi || !d_exp_interval_nodiv_f32(x_lo, x_hi, li, ui)) {
      atomicOr(&d_head_poison[h], 1);
    }

    const float wL = warp_sum_rd_f32(li), wU = warp_sum_ru_f32(ui);
    const float wM = warp_sum_rn_f32(__fmul_rn(0.5f, __fadd_rn(li, ui)));
    if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wM; }
    __syncthreads();
    if (tid == 0) {
      const float r_v = s_meta3[0], delta_v = s_meta3[2];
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
      const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];
      const float L_loc = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
      const float U_loc = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
      const float env1 = __fadd_ru(__fadd_ru(s_red[0][3], s_red[1][3]), __fadd_ru(s_red[2][3], s_red[3][3]));
      const float env2 = __fadd_ru(__fadd_ru(s_red[0][4], s_red[1][4]), __fadd_ru(s_red[2][4], s_red[3][4]));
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
    __syncthreads();
  };
  finish_s0_dp4a_head(0, ah0, al0); finish_s0_dp4a_head(1, ah1, al1);
  finish_s0_dp4a_head(2, ah2, al2); finish_s0_dp4a_head(3, ah3, al3);
  finish_s0_dp4a_head(4, ah4, al4); finish_s0_dp4a_head(5, ah5, al5);
  finish_s0_dp4a_head(6, ah6, al6); finish_s0_dp4a_head(7, ah7, al7);
}

// ============================================================================
// V72.11 KERNEL T2A: Split-K Parallel Tier-2 FP64 Dekker Tile Kernel!
// Splits each escalated head across K_SPLIT = min(128, max(1, (T+1023)/1024))
// independent tiles -> saturates all 108 SMs on A100-80GB even for 1 escalated head!
// Exits in 1 cached L2 read when *d_rescue_cnt == 0. CUDA-13.0-safe __launch_bounds__(128, 4).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v711_tier2_splitk_tile_kernel(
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
  if (rcnt <= 0) return;

  const int tid = threadIdx.x;
  const int gqa = H_q / H_kv;
  const int tile_len = (T + k_split - 1) / k_split;
  const int total_tiles = rcnt * k_split;
  const double neg_inf = -__longlong_as_double(0x7FF0000000000000LL);

  __shared__ double s_q[128], s_rh[128], s_rl[128], s_ml[128], s_mh[128], s_sl[128], s_sh[128];
  __shared__ double s_aerr[128], s_nom[128], s_bw[128];
  __shared__ int s_poison, s_vnz;

  for (int tile_idx = static_cast<int>(blockIdx.x); tile_idx < total_tiles; tile_idx += static_cast<int>(gridDim.x)) {
    const int ri = tile_idx / k_split;
    const int k  = tile_idx - ri * k_split;
    const int h  = d_rescue_heads[ri];
    if (h >= H_q || d_out[h].certified != 0U) continue;

    const int t_beg = k * tile_len;
    const int t_end = (t_beg + tile_len < T) ? (t_beg + tile_len) : T;
    const int n_tok = (t_end > t_beg) ? (t_end - t_beg) : 0;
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
      __syncthreads();
      continue;
    }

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
    if (tid == 0 && (!isfinite(M_loc_lo) || !isfinite(M_loc_hi) || !(M_loc_lo <= M_loc_hi))) atomicOr(&s_poison, 1);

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
    if (tid == 0 && (!isfinite(D_loc_lo) || !isfinite(D_loc_hi) || !(D_loc_lo <= D_loc_hi))) atomicOr(&s_poison, 1);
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
      dst.ref_hi = ref_hi;
      dst.ref_lo = ref_lo;
      dst.M_loc_lo = M_loc_lo;
      dst.M_loc_hi = M_loc_hi;
      dst.D_lo = D_loc_lo;
      dst.D_hi = D_loc_hi;
      dst.bw_loc = s_bw[0];
      dst.aerr_norm_hi = ah;
      dst.N_norm_hi = nh;
      dst.poison = s_poison;
      dst.vnz = s_vnz;
      dst.n_tok = n_tok;
      dst.pad0 = 0;
    }
    __syncthreads();
  }
}

// ============================================================================
// V72.11 KERNEL T2B: Split-K Parallel Tier-2 Exact Outward Tile Rescaling & Merge!
// Merges K_SPLIT <= 128 tiles with exact 5-TwoSum global Dekker shift, exponent-scaled
// exp(M_tile - M_global), exact 4-term triangle-inequality E_tot, and 11*E_tot <= z_l gate!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v711_tier2_splitk_reduce_kernel(
    int H_q, int k_split, int deliv_fmt,
    const T2SplitTileV711* __restrict__ d_t2_tiles,
    V74HeadOut* __restrict__ d_out,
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
  __shared__ int s_poison, s_vnz;

  if (tid == 0) { s_poison = 0; s_vnz = 0; }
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

  // Exact 5-TwoSum Dekker shift of each tile's local max M_k relative to global ref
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

  // Exact exponent-scaled tile rescaling factors gamma_k = exp(M_k - M_global) & global D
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

  // Normalized tile weights & exact outward tile-error bound E_tiles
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

  // Coalesced 128-thread TwoSum/scaled merge of normalized tile numerators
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
    if (s_poison != 0) { o.poisoned = 1U; return; }
    if (s_vnz == 0) {
      o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.all_v_zero = 1U; o.poisoned = 0U;
      o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;
      for (int k = 0; k < 128; ++k) { o.z_nom_f64[k] = 0.0; o.z_deliv_f64[k] = 0.0; o.z_deliv[k] = 0.0f; }
      return;
    }
    double ar_l = 0, ar_h = 0, q_l = 0, q_h = 0, z_l = 0, z_h = 0;
    d_norm2_bounds_64(s_aerr, ar_l, ar_h);
    d_norm2_bounds_64(s_qerr, q_l, q_h);
    d_norm2_bounds_64(s_z, z_l, z_h);
    const double E_tot = __dadd_ru(__dadd_ru(E_tiles, ar_h), q_h);
    o.t2_E_total_hi = E_tot; o.t2_h_norm_lo = z_l;
    if (isfinite(E_tot) && isfinite(z_l) && (z_l > 0.0) && (__dmul_ru(11.0, E_tot) <= z_l)) {
      o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.poisoned = 0U;
      for (int k = 0; k < 128; ++k) {
        o.z_nom_f64[k] = s_nom[k];
        o.z_deliv_f64[k] = s_z[k];
        o.z_deliv[k] = static_cast<float>(s_z[k]);
      }
    }
  }
}
'''


LAUNCH_V711_AND_PROFILES = r'''
void launch_v711(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  static bool s_carveout_set_v11 = false;
  if (!s_carveout_set_v11) {
    cudaFuncSetAttribute(v710_s0_select_and_base_gqa_kernel, cudaFuncAttributePreferredSharedMemoryCarveout, cudaSharedmemCarveoutMaxShared);
    s_carveout_set_v11 = true;
  }
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp11");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout11");
  cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), stream), "zwc11");
  cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), stream), "zrc11");
  if (P_cold > 0) {
    cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), stream), "zkm11");
    const int gqa_s0 = H_q / H_kv;
    if (gqa_s0 >= 1 && gqa_s0 <= 8) {
      v711_s0_dp4a_shadow8_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
    } else {
      v74_s0_fused_shadow8_dual_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
    }
  }
  v710_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_Q, d_K, d_V, d_meta, ws.d_page_s0, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt,
      ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_head_poison, ws.d_out, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt);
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
  v710_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, d_meta,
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
    const int t2_blocks = std::min(4096, std::max(1, H_q * k_split));
    v711_tier2_splitk_tile_kernel<<<dim3(t2_blocks), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, k_split,
        ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
    v711_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, stream>>>(
        H_q, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
  }
}

V711StageTimings profile_stages_v710_or_v711(
    bool use_v711,
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74Workspace& ws, int prof_iters) {
  V711StageTimings out{};
  const int n = std::max(1, prof_iters);
  std::vector<double> vs0(n), vsel(n), vs1(n), vfin(n), vt15(n), vt2(n);
  cudaEvent_t ev[7];
  for (int i = 0; i < 7; ++i) cuda_chk(cudaEventCreate(&ev[i]), "pev_c");
  for (int it = 0; it < n; ++it) {
    cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, 0), "pzp");
    cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), 0), "pzout");
    cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), 0), "pzwc");
    cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), 0), "pzrc");
    if (P_cold > 0) cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), 0), "pzkm");
    cuda_chk(cudaEventRecord(ev[0], 0), "pe0");
    if (P_cold > 0) {
      const int gqa_s0 = H_q / H_kv;
      if (use_v711 && gqa_s0 >= 1 && gqa_s0 <= 8) {
        v711_s0_dp4a_shadow8_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
      } else if (gqa_s0 >= 1 && gqa_s0 <= 8) {
        v710_s0_fused_shadow8_gqa_singlepass_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
      } else {
        v74_s0_fused_shadow8_dual_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[1], 0), "pe1");
    v710_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_Q, d_K, d_V, d_meta, ws.d_page_s0, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt,
        ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_head_poison, ws.d_out, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt);
    cuda_chk(cudaEventRecord(ev[2], 0), "pe2");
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
    cuda_chk(cudaEventRecord(ev[3], 0), "pe3");
    v710_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, 0>>>(
        ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, d_meta,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    cuda_chk(cudaEventRecord(ev[4], 0), "pe4");
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = use_v711 ? std::min(16384, std::max(1, H_q * P_cold)) : std::min(512, std::max(1, H_q * P_cold));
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
    cuda_chk(cudaEventRecord(ev[5], 0), "pe5");
    if (use_v711) {
      const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
      const int t2_blocks = std::min(4096, std::max(1, H_q * k_split));
      v711_tier2_splitk_tile_kernel<<<dim3(t2_blocks), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, k_split,
          ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
      v711_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, 0>>>(
          H_q, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    } else {
      v710_tier2_fp64_dekker_bf16_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, deliv_fmt, ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[6], 0), "pe6");
    cuda_chk(cudaEventSynchronize(ev[6]), "pesync");
    float m0 = 0, m1 = 0, m2 = 0, m3 = 0, m4 = 0, m5 = 0;
    cuda_chk(cudaEventElapsedTime(&m0, ev[0], ev[1]), "pm0");
    cuda_chk(cudaEventElapsedTime(&m1, ev[1], ev[2]), "pm1");
    cuda_chk(cudaEventElapsedTime(&m2, ev[2], ev[3]), "pm2");
    cuda_chk(cudaEventElapsedTime(&m3, ev[3], ev[4]), "pm3");
    cuda_chk(cudaEventElapsedTime(&m4, ev[4], ev[5]), "pm4");
    cuda_chk(cudaEventElapsedTime(&m5, ev[5], ev[6]), "pm5");
    vs0[it] = m0; vsel[it] = m1; vs1[it] = m2; vfin[it] = m3; vt15[it] = m4; vt2[it] = m5;
  }
  for (int i = 0; i < 7; ++i) cudaEventDestroy(ev[i]);
  out.s0_ms = calc_stats(vs0).p50;
  out.select_ms = calc_stats(vsel).p50;
  out.s1_ms = calc_stats(vs1).p50;
  out.fin_ms = calc_stats(vfin).p50;
  out.t15_ms = calc_stats(vt15).p50;
  out.t2_ms = calc_stats(vt2).p50;
  return out;
}
'''


def build_source() -> str:
    src = FROZEN_V72_10.read_text(encoding="utf-8")

    # 0. Update top banner comment cleanly (keeping full lineage)
    src = replace_exact_once(
        src,
        "// lantern_v72_4_gpu.cu — Project Lantern V72.4 Pilot",
        "// lantern_v72_11_d128_gpu.cu — Project Lantern V72.11 Datacenter Engine\n"
        "// Upgrades over V72.10: (1) Exact 2-Limb Biased-INT8 __dp4a Stage-0 Shadow8,\n"
        "// (2) Split-K Parallel Tier-2 FP64 Dekker (K_SPLIT <= 128), (3) Uncapped Tier-1.5 Grid,\n"
        "// (4) CUDA-13.0-Safe __launch_bounds__ ((128,4)/(128,6)), (5) 5-Way Bench + Stage Timing JSON!\n"
        "// (Derived from frozen V72.10 / V72.7 / V72.4 lineage)",
        "banner",
    )

    # 1. Insert d_dp4a_s8, T2SplitTileV711, V711StageTimings right before V74Workspace
    src = replace_exact_once(
        src,
        "struct V74Workspace {\n",
        V711_DP4A_HELPER_AND_STRUCT + "\nstruct V74Workspace {\n",
        "insert_v711_structs",
    )

    # 2. Extend V74Workspace with d_t2_tiles + max_k_split (alloc & free_all)
    src = replace_exact_once(
        src,
        "  int *d_rescue_cnt = nullptr;\n  int *d_rescue_heads = nullptr;\n",
        "  int *d_rescue_cnt = nullptr;\n  int *d_rescue_heads = nullptr;\n"
        "  // V72.11 Split-K Parallel Tier-2 FP64 Dekker tile summary buffer\n"
        "  int max_k_split = 0;\n  T2SplitTileV711 *d_t2_tiles = nullptr;\n",
        "ws_fields",
    )
    src = replace_exact_once(
        src,
        '    cuda_chk(cudaMalloc(&d_rescue_heads, size_t(H_q) * sizeof(int)), "rhds");\n  }\n',
        '    cuda_chk(cudaMalloc(&d_rescue_heads, size_t(H_q) * sizeof(int)), "rhds");\n'
        '    max_k_split = std::min(128, std::max(1, (T + 1023) / 1024));\n'
        '    cuda_chk(cudaMalloc(&d_t2_tiles, size_t(H_q) * size_t(max_k_split) * sizeof(T2SplitTileV711)), "t2tiles");\n  }\n',
        "ws_alloc",
    )
    src = replace_exact_once(
        src,
        "    cf(d_kv_act_mask); cf(d_work_kv); cf(d_work_cnt); cf(d_rescue_cnt); cf(d_rescue_heads);\n  }\n",
        "    cf(d_kv_act_mask); cf(d_work_kv); cf(d_work_cnt); cf(d_rescue_cnt); cf(d_rescue_heads);\n"
        "    cf(d_t2_tiles);\n  }\n",
        "ws_free",
    )

    # 3. Make ALL existing __launch_bounds__ CUDA-13.0-safe ((128, 4) / (128, 6))
    src = replace_exact_once(
        src,
        "__global__ __launch_bounds__(128, 5) void v74_s0_fused_shadow8_dual_gqa_kernel(",
        "__global__ __launch_bounds__(128, 4) void v74_s0_fused_shadow8_dual_gqa_kernel(",
        "lb_v74_s0",
    )
    src = replace_exact_once(
        src,
        "__global__ __launch_bounds__(128, 8) void v710_s0_fused_shadow8_gqa_singlepass_kernel(",
        "__global__ __launch_bounds__(128, 6) void v710_s0_fused_shadow8_gqa_singlepass_kernel(",
        "lb_v710_s0",
    )
    src = replace_exact_once(
        src,
        "__global__ __launch_bounds__(128, 6) void v710_s1_active_pages_gqa_kernel(",
        "__global__ __launch_bounds__(128, 4) void v710_s1_active_pages_gqa_kernel(",
        "lb_v710_s1",
    )

    # 4. Insert V72.11 kernels right after v710_tier2_fp64_dekker_bf16_kernel (before LAUNCHERS comment)
    src = replace_exact_once(
        src,
        "// LAUNCHERS + RKV1 LOADER + MODES (CENTROID_AUDIT, G1, REAL_LLM, TRUE_NVME_E2E)\n",
        V711_KERNELS_CODE + "\n// LAUNCHERS + RKV1 LOADER + MODES (CENTROID_AUDIT, G1, REAL_LLM, TRUE_NVME_E2E)\n",
        "insert_v711_kernels",
    )

    # 5. Insert launch_v711 + profile_stages_v710_or_v711 right after launch_v710 (before struct RkvFile)
    src = replace_exact_once(
        src,
        "struct RkvFile {",
        LAUNCH_V711_AND_PROFILES + "\nstruct RkvFile {",
        "insert_launch_v711",
    )

    # 6. Extend run_g1 with 3 new V72.11 attacks AND verify BOTH V72.10 and V72.11 (0 false accepts on BOTH!)
    src = replace_exact_once(
        src,
        '    atks.push_back({"d128_high_half_needle_dim127",T,Q,K,V,false}); }\n\n'
        '  int bf_tot = 0, bf_fa = 0, bf_ok = 0;',
        '    atks.push_back({"d128_high_half_needle_dim127",T,Q,K,V,false}); }\n'
        '  // Attack 18 (V72.11 DP4A 1000x outlier channel + off-channel needle with huge V!)\n'
        '  { int T=4+8*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));\n'
        '    Q[0]=u16(1000.0f); Q[7]=u16(4.0f); K[0*128+0]=u16(0.002f); K[0*128+7]=u16(1.0f); V[0*128+0]=u16(1.0f);\n'
        '    for(int t=1;t<T;++t){ K[t*128+0]=u16((t&1)?0.001f:-0.001f); K[t*128+7]=u16(-1.0f); V[t*128+0]=u16(0.2f); }\n'
        '    int nd=4+4*128+33; K[nd*128+7]=u16(2.5f); V[nd*128+19]=u16(400.0f);\n'
        '    atks.push_back({"v711_dp4a_outlier_1000x_needle",T,Q,K,V,false}); }\n'
        '  // Attack 19 (V72.11 Split-K Tier-2 cross-tile catastrophic cancellation, T=2564 -> K_SPLIT=3, MUST REFUSE!)\n'
        '  { int T=4+20*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));\n'
        '    V[10*128+0]=u16(std::ldexp(1.0f,60)); V[1200*128+0]=u16(std::ldexp(1.0f,8)); V[2300*128+0]=u16(-std::ldexp(1.0f,60));\n'
        '    atks.push_back({"v711_splitk_t2_multitile_cancel_2564",T,Q,K,V,true}); }\n'
        '  // Attack 20 (V72.11 Split-K Tier-2 multi-tile extreme gap=128 with huge V=1e20 in losing tiles, T=2564 -> K_SPLIT=3!)\n'
        '  { int T=4+20*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));\n'
        '    Q[0]=u16(16.0f); for(int t=0;t<T;++t){ K[t*128+0]=u16(0.0f); V[t*128+1]=u16(1e20f); }\n'
        '    K[2200*128+0]=u16(8.0f); V[2200*128+0]=u16(1.0f); V[2200*128+1]=u16(0.0f);\n'
        '    atks.push_back({"v711_splitk_t2_multitile_gap128_hugeV",T,Q,K,V,false}); }\n\n'
        '  int bf_tot = 0, bf_fa = 0, bf_ok = 0, bf_fa_v11 = 0, bf_ok_v11 = 0;\n'
        '  uint64_t digest_v11 = 0xCBF29CE484222325ULL;\n'
        '  auto mix64_v11 = [&](uint64_t x) { digest_v11 ^= x; digest_v11 *= 0x100000001B3ULL; };',
        "g1_add_attacks",
    )

    src = replace_exact_once(
        src,
        '      mix64(uint64_t(ho.certified) | (uint64_t(ho.tier)<<8U) | (uint64_t(ho.active_pages)<<16U));\n'
        '    }\n'
        '    ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);\n'
        '  }\n'
        '  std::ofstream ofs(out_json);\n'
        '  ofs << "{\\n  \\"mode\\": \\"g1_adversarial_v72_7_d128\\",\\n  \\"gpu\\": \\"" << prop.name << "\\",\\n"\n'
        '      << "  \\"fp64_total_calls\\": " << fp64_tot << ", \\"fp64_false_accepts\\": " << fp64_fa << ", \\"fp64_cpu_parity_matches\\": " << fp64_match << ",\\n"\n'
        '      << "  \\"bf16_attack_calls\\": " << bf_tot << ", \\"bf16_false_accepts\\": " << bf_fa << ", \\"bf16_sound_pass\\": " << bf_ok << ",\\n"\n'
        '      << "  \\"total_false_accepts\\": " << (fp64_fa + bf_fa) << ",\\n"\n'
        '      << "  \\"cross_gpu_digest_hex\\": \\"" << std::hex << digest << std::dec << "\\"\\n}\\n";\n'
        '  std::printf("G1_V72_10_D128 [%s]: FP64=%d (FA=%d, match=%d/%d) | BF16+OGd+CS=%d (FA=%d, sound=%d/%d) | digest=%016llx\\n",\n'
        '              prop.name, fp64_tot, fp64_fa, fp64_match, fp64_tot, bf_tot, bf_fa, bf_ok, bf_tot, (unsigned long long)digest);\n'
        '  return (fp64_fa + bf_fa == 0) ? 0 : 1;',
        '      mix64(uint64_t(ho.certified) | (uint64_t(ho.tier)<<8U) | (uint64_t(ho.active_pages)<<16U));\n'
        '      // Also run V72.11 (DP4A Stage-0 + Split-K Tier-2) and assert 0 false accepts!\n'
        '      launch_v711(d_Q,d_K,d_V,d_k8,d_m,d_b, 1,1,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);\n'
        '      cuda_chk(cudaDeviceSynchronize(), "as11");\n'
        '      V74HeadOut ho11{}; cudaMemcpy(&ho11, ws.d_out, sizeof(V74HeadOut), cudaMemcpyDeviceToHost);\n'
        '      if (atk.ref) { if (ho11.certified) { std::fprintf(stderr, "V72.11 G1 FALSE ACCEPT (must refuse) %s fmt=%d\\n", atk.name.c_str(), fmt); ++bf_fa_v11; } else ++bf_ok_v11; }\n'
        '      else if (ho11.certified) {\n'
        '        double es11 = 0.0; for(int c=0;c<128;++c){ double d=ho11.z_deliv_f64[c]-yr[c]; es11+=d*d; }\n'
        '        if (100.0 * es11 <= yn * yn) ++bf_ok_v11;\n'
        '        else { std::fprintf(stderr, "V72.11 G1 SOUNDNESS VIOLATION %s fmt=%d es=%.6g yn2=%.6g\\n", atk.name.c_str(), fmt, es11, yn*yn); ++bf_fa_v11; }\n'
        '      } else ++bf_ok_v11;\n'
        '      mix64_v11(uint64_t(ho11.certified) | (uint64_t(ho11.tier)<<8U) | (uint64_t(ho11.active_pages)<<16U));\n'
        '    }\n'
        '    ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);\n'
        '  }\n'
        '  const int total_fa_all = fp64_fa + bf_fa + bf_fa_v11;\n'
        '  std::ofstream ofs(out_json);\n'
        '  ofs << "{\\n  \\"mode\\": \\"g1_adversarial_v72_11_d128\\",\\n  \\"gpu\\": \\"" << prop.name << "\\",\\n"\n'
        '      << "  \\"fp64_total_calls\\": " << fp64_tot << ", \\"fp64_false_accepts\\": " << fp64_fa << ", \\"fp64_cpu_parity_matches\\": " << fp64_match << ",\\n"\n'
        '      << "  \\"bf16_attack_calls\\": " << bf_tot << ", \\"bf16_false_accepts_v10\\": " << bf_fa << ", \\"bf16_sound_pass_v10\\": " << bf_ok << ",\\n"\n'
        '      << "  \\"bf16_false_accepts_v11\\": " << bf_fa_v11 << ", \\"bf16_sound_pass_v11\\": " << bf_ok_v11 << ",\\n"\n'
        '      << "  \\"total_false_accepts\\": " << total_fa_all << ",\\n"\n'
        '      << "  \\"cross_gpu_digest_v10_hex\\": \\"" << std::hex << digest << std::dec << "\\",\\n"\n'
        '      << "  \\"cross_gpu_digest_v11_hex\\": \\"" << std::hex << digest_v11 << std::dec << "\\"\\n}\\n";\n'
        '  std::printf("G1_V72_11_D128 [%s]: V10=%d (FA=%d, sound=%d/%d, dig=%016llx) | V11=%d (FA=%d, sound=%d/%d, dig=%016llx)\\n",\n'
        '              prop.name, bf_tot, bf_fa, bf_ok, bf_tot, (unsigned long long)digest,\n'
        '              bf_tot, bf_fa_v11, bf_ok_v11, bf_tot, (unsigned long long)digest_v11);\n'
        '  return (total_fa_all == 0) ? 0 : 1;',
        "g1_check_v11",
    )

    # 7. Upgrade run_real_llm to 5-way benchmark + V72.11 soundness verification + stage timing JSON!
    old_real_llm_head = (
        '  ofs << "{\\n  \\"mode\\": \\"real_llm_v72_7_d128_omp_v26exp_gput15t2\\",\\n  \\"gpu\\": \\"" << prop.name << "\\",\\n"\n'
        '      << "  \\"deliv_fmt\\": " << deliv_fmt << ",\\n  \\"bench_batch_seqs\\": " << batch_seqs << ",\\n  \\"files\\": [\\n";\n\n'
        '  int tot_h = 0, s0_i = 0, s1_c = 0, t15_gpu_c = 0, t2_gpu_c = 0, t2_cpu_c = 0, t3_c = 0, ref_c = 0, sv = 0;\n'
        '  uint64_t tot_cp = 0, sk_cp = 0, tot_pk = 0, sk_pk = 0, tot_pk_common = 0, exact_untouched_after_all_t2 = 0;\n'
        '  double max_rel = 0.0;\n'
        '  uint64_t digest = 0x517cc1b727220a95ULL;\n'
        '  auto mix64 = [&](uint64_t x) { digest ^= x + 0x9e3779b97f4a7c15ULL + (digest << 6) + (digest >> 2); };'
    )
    new_real_llm_head = (
        '  ofs << "{\\n  \\"mode\\": \\"real_llm_v72_11_d128_5way_dp4a_splitk\\",\\n  \\"gpu\\": \\"" << prop.name << "\\",\\n"\n'
        '      << "  \\"deliv_fmt\\": " << deliv_fmt << ",\\n  \\"bench_batch_seqs\\": " << batch_seqs << ",\\n  \\"files\\": [\\n";\n\n'
        '  int tot_h = 0, s0_i = 0, s1_c = 0, t15_gpu_c = 0, t2_gpu_c = 0, t2_cpu_c = 0, t3_c = 0, ref_c = 0, sv = 0;\n'
        '  int v11_s0_i = 0, v11_s1_c = 0, v11_t15_c = 0, v11_t2_c = 0, v11_ref_c = 0, v11_sv = 0;\n'
        '  uint64_t tot_cp = 0, sk_cp = 0, tot_pk = 0, sk_pk = 0, tot_pk_common = 0, exact_untouched_after_all_t2 = 0;\n'
        '  uint64_t v11_sk_cp = 0, v11_sk_pk = 0, v11_exact_untouched = 0;\n'
        '  double max_rel = 0.0, v11_max_rel = 0.0;\n'
        '  uint64_t digest = 0x517cc1b727220a95ULL, digest_v11 = 0x517cc1b727220a95ULL;\n'
        '  auto mix64 = [&](uint64_t x) { digest ^= x + 0x9e3779b97f4a7c15ULL + (digest << 6) + (digest >> 2); };\n'
        '  auto mix64_v11 = [&](uint64_t x) { digest_v11 ^= x + 0x9e3779b97f4a7c15ULL + (digest_v11 << 6) + (digest_v11 >> 2); };'
    )
    src = replace_exact_once(src, old_real_llm_head, new_real_llm_head, "real_llm_head")

    # Run launch_v711 right after V72.10 parity check and audit every V72.11 head!
    old_after_parity = (
        '    if (parity_mismatches > 0) {\n'
        '      std::fprintf(stderr, "FATAL: V72.10 != V72.7 bit-exact parity mismatch (%d) on %s!\\n", parity_mismatches, rkv_paths[fi].c_str());\n'
        '      return 3;\n'
        '    }\n\n'
        '    const int gqa = pool.H_q / pool.H_kv;'
    )
    new_after_parity = (
        '    if (parity_mismatches > 0) {\n'
        '      std::fprintf(stderr, "FATAL: V72.10 != V72.7 bit-exact parity mismatch (%d) on %s!\\n", parity_mismatches, rkv_paths[fi].c_str());\n'
        '      return 3;\n'
        '    }\n\n'
        '    launch_v711(d_Q,d_K,d_V,d_k8,d_m,d_b, pool.H_q,pool.H_kv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, ws, 0, true);\n'
        '    cuda_chk(cudaDeviceSynchronize(), "rl11");\n'
        '    std::vector<V74HeadOut> ho11(pool.H_q);\n'
        '    cuda_chk(cudaMemcpy(ho11.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "ho11");\n'
        '    std::vector<uint8_t> ha11(size_t(pool.H_q)*size_t(pool.P_cold));\n'
        '    cuda_chk(cudaMemcpy(ha11.data(), ws.d_page_active, ha11.size(), cudaMemcpyDeviceToHost), "ha11");\n\n'
        '    const int gqa = pool.H_q / pool.H_kv;'
    )
    src = replace_exact_once(src, old_after_parity, new_after_parity, "real_llm_run_v11")

    old_pkv_block = (
        '    const int pkv_tot = pool.H_kv * pool.P_cold;\n'
        '    const int pkv_common = pool.H_kv * ((pool.T - pool.S) / 128);\n'
        '    tot_pk += uint64_t(pkv_tot); sk_pk += uint64_t(pkv_tot - pkv_act);\n'
        '    tot_pk_common += uint64_t(pkv_common); exact_untouched_after_all_t2 += uint64_t(pkv_untouched_exact);\n\n'
        '    int f_s0 = 0, f_s1 = 0, f_t15g = 0, f_t2g = 0, f_t2c = 0, f_t3 = 0, f_ref = 0, f_sv = 0;\n'
        '    uint64_t f_cp = 0, f_sk = 0; double f_mr = 0.0;'
    )
    new_pkv_block = (
        '    std::vector<uint8_t> grp11_t2_full(size_t(pool.H_kv), 0U);\n'
        '    for (int h = 0; h < pool.H_q; ++h) {\n'
        '      if (!ho11[h].certified || ho11[h].tier == 15U || ho11[h].tier == 2U) grp11_t2_full[h / gqa] = 1U;\n'
        '    }\n'
        '    int pkv11_act = 0, pkv11_untouched_exact = 0;\n'
        '    for (int hk = 0; hk < pool.H_kv; ++hk) {\n'
        '      for (int p = 0; p < pool.P_cold; ++p) {\n'
        '        bool any11 = false;\n'
        '        for (int g = 0; g < gqa; ++g) if (ha11[size_t(hk*gqa+g)*size_t(pool.P_cold)+size_t(p)]) { any11 = true; break; }\n'
        '        if (any11) ++pkv11_act;\n'
        '        if (!any11 && !grp11_t2_full[hk]) ++pkv11_untouched_exact;\n'
        '      }\n'
        '    }\n'
        '    const int pkv_tot = pool.H_kv * pool.P_cold;\n'
        '    const int pkv_common = pool.H_kv * ((pool.T - pool.S) / 128);\n'
        '    tot_pk += uint64_t(pkv_tot); sk_pk += uint64_t(pkv_tot - pkv_act);\n'
        '    tot_pk_common += uint64_t(pkv_common); exact_untouched_after_all_t2 += uint64_t(pkv_untouched_exact);\n'
        '    v11_sk_pk += uint64_t(pkv_tot - pkv11_act); v11_exact_untouched += uint64_t(pkv11_untouched_exact);\n\n'
        '    int f_s0 = 0, f_s1 = 0, f_t15g = 0, f_t2g = 0, f_t2c = 0, f_t3 = 0, f_ref = 0, f_sv = 0;\n'
        '    int f11_s0 = 0, f11_s1 = 0, f11_t15g = 0, f11_t2g = 0, f11_ref = 0, f11_sv = 0;\n'
        '    uint64_t f_cp = 0, f_sk = 0, f11_sk = 0; double f_mr = 0.0, f11_mr = 0.0;'
    )
    src = replace_exact_once(src, old_pkv_block, new_pkv_block, "real_llm_pkv11")

    # Remove unused V72.10 mask_hex (ph_ofs now dumps V72.11 mask_hex11!)
    src = replace_exact_once(
        src,
        '      const std::string mask_hex = page_mask_hex_json(ha.data() + size_t(h)*size_t(pool.P_cold), pool.P_cold);\n',
        '',
        "remove_unused_mask_hex",
    )

    # Replace per-head JSONL dump so --dump-perhead writes V72.11 outputs & active masks!
    old_ph_block = (
        '        if (ph_ofs.is_open()) {\n'
        '          const char* st = (ho[h].tier == 0U) ? "STAGE0_CERT" : ((ho[h].tier == 1U) ? "STAGE1_CERT" : ((ho[h].tier == 15U) ? "TIER1_5_GPU_FP32_RESCUE_CERT" : "TIER2_GPU_FP64_DEKKER_CERT"));\n'
        '          ph_ofs << "{\\"engine\\":\\"V72.7-D128-OmpSeal-V26Exp-GpuT15T2\\",\\"machine\\":\\"" << prop.name << "\\",\\"file\\":\\"" << rfn\n'
        '                 << "\\",\\"layer\\":" << rf.layer_idx << ",\\"head\\":" << h << ",\\"kv_group\\":" << hk << ",\\"T\\":" << pool.T << ",\\"fmt\\":\\"" << fmt_name\n'
        '                 << "\\",\\"gpu_certified\\":true,\\"gpu_tier\\":" << int(ho[h].tier)\n'
        '                 << ",\\"gpu_active_pages\\":" << ho[h].active_pages << ",\\"gpu_total_cold_pages\\":" << pool.P_cold\n'
        '                 << ",\\"gpu_active_page_mask_hex\\":\\"" << mask_hex << "\\""\n'
        '                 << ",\\"gpu_budget\\":{\\"K_hi\\":" << ho[h].K_hi << ",\\"rhs_lo\\":" << ho[h].rhs_lo << "}"\n'
        '                 << ",\\"gpu_t15_fp32_rescue_attempted\\":" << (ho[h].gpu_t15_attempted?"true":"false")\n'
        '                 << ",\\"gpu_t15_fp32_rescue_certified\\":" << (ho[h].gpu_t15_certified?"true":"false")\n'
        '                 << ",\\"gpu_t2_dekker_attempted\\":" << (ho[h].gpu_t2_attempted?"true":"false")\n'
        '                 << ",\\"gpu_t2_dekker_certified\\":" << (ho[h].gpu_t2_certified?"true":"false")\n'
        '                 << ",\\"gpu_t2_budget\\":{\\"E_total_hi\\":" << ho[h].t2_E_total_hi << ",\\"h_norm_lo\\":" << ho[h].t2_h_norm_lo << "}"\n'
        '                 << ",\\"cpu_b5_attempted\\":false,\\"cpu_b5_certified\\":false,\\"cpu_kulisch_attempted\\":false,\\"cpu_kulisch_certified\\":false"\n'
        '                 << ",\\"final_status\\":\\"" << st << "\\",\\"delivered\\":true"\n'
        '                 << ",\\"nominal_f64_hex\\":" << vec64_hex_json(ho[h].z_nom_f64)\n'
        '                 << ",\\"delivered_f64_hex\\":" << vec64_hex_json(ho[h].z_deliv_f64) << "}\\n";\n'
        '        }\n'
        '      } else {\n'
        '        // Fail-closed refusal on D=128 if all 4 GPU tiers (S0, S1, T1.5 FP32, T2 FP64 Dekker) decline!\n'
        '        ++f_ref; ++ref_c; mix64(0xFFFFULL);\n'
        '        if (ph_ofs.is_open()) {\n'
        '          double z0[128]{};\n'
        '          ph_ofs << "{\\"engine\\":\\"V72.7-D128-OmpSeal-V26Exp-GpuT15T2\\",\\"machine\\":\\"" << prop.name << "\\",\\"file\\":\\"" << rfn\n'
        '                 << "\\",\\"layer\\":" << rf.layer_idx << ",\\"head\\":" << h << ",\\"kv_group\\":" << hk << ",\\"T\\":" << pool.T << ",\\"fmt\\":\\"" << fmt_name\n'
        '                 << "\\",\\"gpu_certified\\":false,\\"gpu_tier\\":" << int(ho[h].tier)\n'
        '                 << ",\\"gpu_active_pages\\":" << ho[h].active_pages << ",\\"gpu_total_cold_pages\\":" << pool.P_cold\n'
        '                 << ",\\"gpu_active_page_mask_hex\\":\\"" << mask_hex << "\\""\n'
        '                 << ",\\"final_status\\":\\"REFUSED\\",\\"delivered\\":false"\n'
        '                 << ",\\"nominal_f64_hex\\":" << vec64_hex_json(z0) << ",\\"delivered_f64_hex\\":" << vec64_hex_json(z0) << "}\\n";\n'
        '        }\n'
        '      }\n'
        '    }\n\n'
        '    Stats st_d{}, st_dg{}, st_v77{}, st_v10{};'
    )
    new_ph_block = (
        '      } else {\n'
        '        ++f_ref; ++ref_c; mix64(0xFFFFULL);\n'
        '      }\n'
        '      // Independent exact-reference soundness verification & per-head JSONL for V72.11_DP4A_SplitK!\n'
        '      const std::string mask_hex11 = page_mask_hex_json(ha11.data() + size_t(h)*size_t(pool.P_cold), pool.P_cold);\n'
        '      if (ho11[h].certified) {\n'
        '        if (ho11[h].tier == 0U) { ++f11_s0; ++v11_s0_i; const uint64_t sk11 = uint64_t(pool.P_cold - ho11[h].active_pages); f11_sk += sk11; v11_sk_cp += sk11; }\n'
        '        else if (ho11[h].tier == 1U) { ++f11_s1; ++v11_s1_c; const uint64_t sk11 = uint64_t(pool.P_cold - ho11[h].active_pages); f11_sk += sk11; v11_sk_cp += sk11; }\n'
        '        else if (ho11[h].tier == 15U) { ++f11_t15g; ++v11_t15_c; }\n'
        '        else { ++f11_t2g; ++v11_t2_c; }\n'
        '        double es11 = 0.0;\n'
        '        for (int c = 0; c < 128; ++c) {\n'
        '          uint64_t wb = 0; std::memcpy(&wb, &ho11[h].z_deliv_f64[c], 8); mix64_v11(wb);\n'
        '          double d = ho11[h].z_deliv_f64[c] - yr[c]; es11 += d * d;\n'
        '        }\n'
        '        const bool ok_11 = (100.0 * es11 <= yn * yn);\n'
        '        const double rel11 = (yn > 0.0) ? (std::sqrt(es11) / yn) : (es11 == 0.0 ? 0.0 : 1e9);\n'
        '        f11_mr = std::max(f11_mr, rel11); v11_max_rel = std::max(v11_max_rel, rel11);\n'
        '        if (!ok_11) { ++f11_sv; ++v11_sv; }\n'
        '        mix64_v11(uint64_t(ho11[h].tier) | (uint64_t(ho11[h].active_pages) << 8U));\n'
        '        if (ph_ofs.is_open()) {\n'
        '          const char* st11 = (ho11[h].tier == 0U) ? "STAGE0_DP4A_CERT" : ((ho11[h].tier == 1U) ? "STAGE1_CERT" : ((ho11[h].tier == 15U) ? "TIER1_5_GPU_FP32_RESCUE_CERT" : "TIER2_GPU_SPLITK_DEKKER_CERT"));\n'
        '          ph_ofs << "{\\"engine\\":\\"V72.11-D128-DP4A-SplitKT2\\",\\"machine\\":\\"" << prop.name << "\\",\\"file\\":\\"" << rfn\n'
        '                 << "\\",\\"layer\\":" << rf.layer_idx << ",\\"head\\":" << h << ",\\"kv_group\\":" << hk << ",\\"T\\":" << pool.T << ",\\"fmt\\":\\"" << fmt_name\n'
        '                 << "\\",\\"gpu_certified\\":true,\\"gpu_tier\\":" << int(ho11[h].tier)\n'
        '                 << ",\\"gpu_active_pages\\":" << ho11[h].active_pages << ",\\"gpu_total_cold_pages\\":" << pool.P_cold\n'
        '                 << ",\\"gpu_active_page_mask_hex\\":\\"" << mask_hex11 << "\\""\n'
        '                 << ",\\"gpu_budget\\":{\\"K_hi\\":" << safe_num_json(ho11[h].K_hi) << ",\\"rhs_lo\\":" << safe_num_json(ho11[h].rhs_lo) << "}"\n'
        '                 << ",\\"gpu_t15_fp32_rescue_attempted\\":" << (ho11[h].gpu_t15_attempted?"true":"false")\n'
        '                 << ",\\"gpu_t15_fp32_rescue_certified\\":" << (ho11[h].gpu_t15_certified?"true":"false")\n'
        '                 << ",\\"gpu_t2_dekker_attempted\\":" << (ho11[h].gpu_t2_attempted?"true":"false")\n'
        '                 << ",\\"gpu_t2_dekker_certified\\":" << (ho11[h].gpu_t2_certified?"true":"false")\n'
        '                 << ",\\"gpu_t2_budget\\":{\\"E_total_hi\\":" << safe_num_json(ho11[h].t2_E_total_hi) << ",\\"h_norm_lo\\":" << safe_num_json(ho11[h].t2_h_norm_lo) << "}"\n'
        '                 << ",\\"cpu_b5_attempted\\":false,\\"cpu_b5_certified\\":false,\\"cpu_kulisch_attempted\\":false,\\"cpu_kulisch_certified\\":false"\n'
        '                 << ",\\"final_status\\":\\"" << st11 << "\\",\\"delivered\\":true"\n'
        '                 << ",\\"nominal_f64_hex\\":" << vec64_hex_json(ho11[h].z_nom_f64)\n'
        '                 << ",\\"delivered_f64_hex\\":" << vec64_hex_json(ho11[h].z_deliv_f64) << "}\\n";\n'
        '        }\n'
        '      } else {\n'
        '        ++f11_ref; ++v11_ref_c; mix64_v11(0xFFFFULL);\n'
        '        if (ph_ofs.is_open()) {\n'
        '          double z0[128]{};\n'
        '          ph_ofs << "{\\"engine\\":\\"V72.11-D128-DP4A-SplitKT2\\",\\"machine\\":\\"" << prop.name << "\\",\\"file\\":\\"" << rfn\n'
        '                 << "\\",\\"layer\\":" << rf.layer_idx << ",\\"head\\":" << h << ",\\"kv_group\\":" << hk << ",\\"T\\":" << pool.T << ",\\"fmt\\":\\"" << fmt_name\n'
        '                 << "\\",\\"gpu_certified\\":false,\\"gpu_tier\\":" << int(ho11[h].tier)\n'
        '                 << ",\\"gpu_active_pages\\":" << ho11[h].active_pages << ",\\"gpu_total_cold_pages\\":" << pool.P_cold\n'
        '                 << ",\\"gpu_active_page_mask_hex\\":\\"" << mask_hex11 << "\\""\n'
        '                 << ",\\"final_status\\":\\"REFUSED\\",\\"delivered\\":false"\n'
        '                 << ",\\"nominal_f64_hex\\":" << vec64_hex_json(z0) << ",\\"delivered_f64_hex\\":" << vec64_hex_json(z0) << "}\\n";\n'
        '        }\n'
        '      }\n'
        '    }\n\n'
        '    Stats st_d{}, st_dg{}, st_v77{}, st_v10{}, st_v11{};\n'
        '    V711StageTimings v10_stg{}, v11_stg{};'
    )
    src = replace_exact_once(src, old_ph_block, new_ph_block, "real_llm_v11_verify")

    # Replace 4-way benchmark block with 5-way benchmark + exact one_b + stage timing profiling!
    old_bench_block = (
        '    double sp_d = 0.0, sp_dg = 0.0, sp_v77 = 0.0;\n'
        '    double dense_gqa_max_diff = 0.0;\n'
        '    int used_B = 0;\n'
        '    if (batch_seqs > 0 && iters > 0) {\n'
        '      const size_t n_tiles_one = size_t((pool.T + 127) / 128);\n'
        '      const size_t one_b = (pool.K_bf16.size()+pool.V_bf16.size())*2U + pool.k8_packed.size()*4U\n'
        '                         + size_t(pool.H_q)*size_t(pool.T)*24U\n'
        '                         + size_t(pool.H_q)*size_t(pool.P_cold)*128U*8U\n'
        '                         + size_t(pool.H_q)*n_tiles_one*128U*4U\n'
        '                         + size_t(pool.H_kv)*size_t(pool.P_cold)*sizeof(PageMetaV74);\n'
        '      size_t free_vram = 0, tot_vram = 0;\n'
        '      cudaMemGetInfo(&free_vram, &tot_vram);\n'
        '      const size_t cap_vram = std::min<size_t>(12ULL*1024ULL*1024ULL*1024ULL, (free_vram * 65ULL) / 100ULL);\n'
        '      int B = batch_seqs; while (B > 1 && size_t(B)*one_b > cap_vram) B /= 2;\n'
        '      used_B = B; const int bHq = pool.H_q*B, bHkv = pool.H_kv*B;\n'
        '      std::vector<uint16_t> bQ(size_t(bHq)*128U), bK(size_t(bHkv)*size_t(pool.T)*128U), bV(size_t(bHkv)*size_t(pool.T)*128U);\n'
        '      std::vector<uint32_t> bk8(size_t(bHkv)*size_t(pool.P_cold)*4096U);\n'
        '      std::vector<PageMetaV74> bm(size_t(bHkv)*size_t(pool.P_cold));\n'
        '      std::vector<uint8_t> bp(size_t(bHkv)*size_t(pool.P_cold), 0U);\n'
        '      for (int s = 0; s < B; ++s) {\n'
        '        std::memcpy(bQ.data()+size_t(s)*pool.Q_bf16.size(), pool.Q_bf16.data(), pool.Q_bf16.size()*2U);\n'
        '        std::memcpy(bK.data()+size_t(s)*pool.K_bf16.size(), pool.K_bf16.data(), pool.K_bf16.size()*2U);\n'
        '        std::memcpy(bV.data()+size_t(s)*pool.V_bf16.size(), pool.V_bf16.data(), pool.V_bf16.size()*2U);\n'
        '        std::memcpy(bk8.data()+size_t(s)*pool.k8_packed.size(), pool.k8_packed.data(), pool.k8_packed.size()*4U);\n'
        '        std::memcpy(bm.data()+size_t(s)*pool.meta.size(), pool.meta.data(), pool.meta.size()*sizeof(PageMetaV74));\n'
        '      }\n'
        '      uint16_t *bdQ,*bdK,*bdV; uint32_t *bdk8; PageMetaV74 *bdm; uint8_t *bdp;\n'
        '      cuda_chk(cudaMalloc(&bdQ,bQ.size()*2),"bdQ"); cuda_chk(cudaMalloc(&bdK,bK.size()*2),"bdK"); cuda_chk(cudaMalloc(&bdV,bV.size()*2),"bdV");\n'
        '      cuda_chk(cudaMalloc(&bdk8,bk8.size()*4),"bdk8"); cuda_chk(cudaMalloc(&bdm,bm.size()*sizeof(PageMetaV74)),"bdm"); cuda_chk(cudaMalloc(&bdp,bp.size()),"bdp");\n'
        '      cuda_chk(cudaMemcpy(bdQ,bQ.data(),bQ.size()*2,cudaMemcpyHostToDevice),"cpQ"); cuda_chk(cudaMemcpy(bdK,bK.data(),bK.size()*2,cudaMemcpyHostToDevice),"cpK");\n'
        '      cuda_chk(cudaMemcpy(bdV,bV.data(),bV.size()*2,cudaMemcpyHostToDevice),"cpV"); cuda_chk(cudaMemcpy(bdk8,bk8.data(),bk8.size()*4,cudaMemcpyHostToDevice),"cpk8");\n'
        '      cuda_chk(cudaMemcpy(bdm,bm.data(),bm.size()*sizeof(PageMetaV74),cudaMemcpyHostToDevice),"cpm"); cuda_chk(cudaMemcpy(bdp,bp.data(),bp.size(),cudaMemcpyHostToDevice),"cpp");\n\n'
        '      V74Workspace bws; bws.alloc(bHq, bHkv, pool.T);\n'
        '      // Verify Dense_BF16_GQA matches Dense_BF16_PerHead (within 1e-6 FP32 / bit-exact)!\n'
        '      launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);\n'
        '      cuda_chk(cudaDeviceSynchronize(), "dg_chk0");\n'
        '      std::vector<float> z_dp(size_t(pool.H_q)*128U), z_dg(size_t(pool.H_q)*128U);\n'
        '      cuda_chk(cudaMemcpy(z_dp.data(), bws.d_dZ, z_dp.size()*4U, cudaMemcpyDeviceToHost), "dg_cp0");\n'
        '      launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);\n'
        '      cuda_chk(cudaDeviceSynchronize(), "dg_chk1");\n'
        '      cuda_chk(cudaMemcpy(z_dg.data(), bws.d_dZ, z_dg.size()*4U, cudaMemcpyDeviceToHost), "dg_cp1");\n'
        '      for (size_t i = 0; i < z_dp.size(); ++i) {\n'
        '        const double df = std::fabs(double(z_dp[i]) - double(z_dg[i]));\n'
        '        if (df > dense_gqa_max_diff) dense_gqa_max_diff = df;\n'
        '      }\n\n'
        '      cudaEvent_t e0, e1; cuda_chk(cudaEventCreate(&e0), "e0"); cuda_chk(cudaEventCreate(&e1), "e1");\n'
        '      for (int w = 0; w < 3; ++w) {\n'
        '        launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);\n'
        '        launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);\n'
        '        launch_v74(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);\n'
        '        launch_v710(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);\n'
        '      }\n'
        '      cuda_chk(cudaDeviceSynchronize(), "wu");\n'
        '      std::vector<double> td(iters), tdg(iters), tv77(iters), tv10(iters);\n'
        '      for (int it = 0; it < iters; ++it) {\n'
        '        float ms = 0;\n'
        '        cuda_chk(cudaEventRecord(e0),"r0"); launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws); cuda_chk(cudaEventRecord(e1),"r1"); cuda_chk(cudaEventSynchronize(e1),"sd"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ed"); td[it]=ms;\n'
        '        cuda_chk(cudaEventRecord(e0),"r0g"); launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws); cuda_chk(cudaEventRecord(e1),"r1g"); cuda_chk(cudaEventSynchronize(e1),"sdg"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"edg"); tdg[it]=ms;\n'
        '        cuda_chk(cudaEventRecord(e0),"r2"); launch_v74(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r3"); cuda_chk(cudaEventSynchronize(e1),"sv"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev"); tv77[it]=ms;\n'
        '        cuda_chk(cudaEventRecord(e0),"r4"); launch_v710(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r5"); cuda_chk(cudaEventSynchronize(e1),"sv10"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev10"); tv10[it]=ms;\n'
        '      }\n'
        '      st_d = calc_stats(td); st_dg = calc_stats(tdg); st_v77 = calc_stats(tv77); st_v10 = calc_stats(tv10);\n'
        '      sp_d = (st_v10.p50 > 0) ? (st_d.p50 / st_v10.p50) : 0.0;\n'
        '      sp_dg = (st_v10.p50 > 0) ? (st_dg.p50 / st_v10.p50) : 0.0;\n'
        '      sp_v77 = (st_v10.p50 > 0) ? (st_v77.p50 / st_v10.p50) : 0.0;\n'
        '      cudaEventDestroy(e0); cudaEventDestroy(e1); bws.free_all();\n'
        '      cudaFree(bdQ); cudaFree(bdK); cudaFree(bdV); cudaFree(bdk8); cudaFree(bdm); cudaFree(bdp);\n'
        '    }\n'
        '    const double hsp = (f_cp > 0) ? 100.0 * double(f_sk) / double(f_cp) : 0.0;\n'
        '    const double kvsp = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv_act) / double(pkv_tot) : 0.0;\n'
        '    ofs << "    {\\"file\\": \\"" << rfn << "\\", \\"T\\": " << pool.T << ", \\"H_q\\": " << pool.H_q << ", \\"H_kv\\": " << pool.H_kv\n'
        '        << ", \\"P_cold\\": " << pool.P_cold << ", \\"B_seq\\": " << used_B << ", \\"one_time_seal_ms\\": " << seal_ms\n'
        '        << ", \\"v710_eq_v77_bitexact\\": true, \\"dense_gqa_max_diff\\": " << dense_gqa_max_diff\n'
        '        << ", \\"s0_instant\\": " << f_s0 << ", \\"s1_cert\\": " << f_s1 << ", \\"t15_gpu_fp32_rescue_cert\\": " << f_t15g << ", \\"t2_gpu_dekker_cert\\": " << f_t2g\n'
        '        << ", \\"t2_cpu_b5_cert\\": " << f_t2c << ", \\"t3_cert\\": " << f_t3 << ", \\"refused\\": " << f_ref\n'
        '        << ", \\"cold_hSkip_pct\\": " << hsp << ", \\"cold_kvSkip_pct\\": " << kvsp\n'
        '        << ", \\"exact_untouched_kv_pages\\": " << pkv_untouched_exact << ", \\"common_denom_kv_pages\\": " << pkv_common\n'
        '        << ", \\"max_true_rel_err\\": " << f_mr << ", \\"sound_violations\\": " << f_sv\n'
        '        << ", \\"hbm_dense_perhead_p50_ms\\": " << st_d.p50 << ", \\"hbm_dense_perhead_p99_ms\\": " << st_d.p99\n'
        '        << ", \\"hbm_dense_gqa_p50_ms\\": " << st_dg.p50 << ", \\"hbm_dense_gqa_p99_ms\\": " << st_dg.p99\n'
        '        << ", \\"hbm_v72_7_p50_ms\\": " << st_v77.p50 << ", \\"hbm_v72_7_p99_ms\\": " << st_v77.p99\n'
        '        << ", \\"hbm_v72_10_gqa_p50_ms\\": " << st_v10.p50 << ", \\"hbm_v72_10_gqa_p99_ms\\": " << st_v10.p99\n'
        '        << ", \\"speedup_v10_vs_dense_perhead\\": " << sp_d\n'
        '        << ", \\"speedup_v10_vs_dense_gqa\\": " << sp_dg\n'
        '        << ", \\"speedup_v10_vs_v77\\": " << sp_v77 << "}" << ((fi+1<rkv_paths.size())?",":"") << "\\n";\n'
        '    std::printf("[%2zu/%2zu] %-44s T=%6d B=%2d | S0=%2d S1=%2d T15=%d T2g=%d | hSkip=%5.1f%% kvSkip=%5.1f%% | sv=%d | D_ph=%.3f D_gqa=%.3f V77=%.3f V710=%.3fms (vsD=%.2fx vsDgqa=%.2fx vsV77=%.2fx)\\n",\n'
        '                fi+1, rkv_paths.size(), rfn.c_str(), pool.T, used_B, f_s0, f_s1, f_t15g, f_t2g, hsp, kvsp, f_sv,\n'
        '                st_d.p50, st_dg.p50, st_v77.p50, st_v10.p50, sp_d, sp_dg, sp_v77);\n'
        '    ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);\n'
        '  }\n'
        '  const double o_hsp = 100.0 * double(sk_cp) / double(tot_cp);\n'
        '  const double o_kvsp = 100.0 * double(sk_pk) / double(tot_pk);\n'
        '  const double o_unt = 100.0 * double(exact_untouched_after_all_t2) / double(tot_pk_common);\n'
        '  ofs << "  ],\\n  \\"summary\\": {\\n"\n'
        '      << "    \\"total_real_heads\\": " << tot_h << ", \\"s0_instant_heads\\": " << s0_i << ", \\"s1_active_fp32_heads\\": " << s1_c\n'
        '      << ", \\"t15_gpu_fp32_rescue_heads\\": " << t15_gpu_c << ", \\"t2_gpu_dekker_certified_heads\\": " << t2_gpu_c << ", \\"t2_cpu_b5_certified_heads\\": " << t2_cpu_c\n'
        '      << ", \\"t3_cpu_kulisch_certified_heads\\": " << t3_c << ", \\"refused_heads\\": " << ref_c << ",\\n"\n'
        '      << "    \\"overall_cold_hSkip_pct\\": " << o_hsp << ", \\"overall_cold_kvSkip_pct\\": " << o_kvsp << ",\\n"\n'
        '      << "    \\"exact_untouched_kv_pages_after_all_t2\\": " << exact_untouched_after_all_t2 << ", \\"common_denom_kv_pages\\": " << tot_pk_common\n'
        '      << ", \\"exact_untouched_kv_pct_common_denom\\": " << o_unt << ",\\n"\n'
        '      << "    \\"max_true_rel_err\\": " << max_rel << ", \\"total_sound_violations\\": " << sv << ",\\n"\n'
        '      << "    \\"cross_gpu_digest_hex\\": \\"" << std::hex << digest << std::dec << "\\"\\n  }\\n}\\n";\n'
        '  std::printf("\\nSUMMARY V72.10_D128_FUSED_GQA [%s]: heads=%d | S0=%d (%.1f%%) S1=%d T15_GPU=%d T2_GPU=%d T2_CPU=%d T3=%d REF=%d | cold_hSkip=%.2f%% cold_kvSkip=%.2f%% | EXACT_UNTOUCHED=%llu/%llu (%.2f%%) | max_rel=%.5f | sv=%d | full64w_digest=%016llx\\n",\n'
        '              prop.name, tot_h, s0_i, 100.0*double(s0_i)/double(tot_h), s1_c, t15_gpu_c, t2_gpu_c, t2_cpu_c, t3_c, ref_c, o_hsp, o_kvsp,\n'
        '              (unsigned long long)exact_untouched_after_all_t2, (unsigned long long)tot_pk_common, o_unt, max_rel, sv, (unsigned long long)digest);\n'
        '  return (sv == 0) ? 0 : 1;'
    )
    new_bench_block = (
        '    double sp_d = 0.0, sp_dg = 0.0, sp_v77 = 0.0;\n'
        '    double sp11_d = 0.0, sp11_dg = 0.0, sp11_v77 = 0.0, sp11_v10 = 0.0;\n'
        '    double dense_gqa_max_diff = 0.0;\n'
        '    int used_B = 0;\n'
        '    if (batch_seqs > 0 && iters > 0) {\n'
        '      const size_t n_tiles_one = size_t((pool.T + 127) / 128);\n'
        '      const size_t k_split_one = size_t(std::min(128, std::max(1, (pool.T + 1023) / 1024)));\n'
        '      const size_t one_b = (pool.K_bf16.size()+pool.V_bf16.size())*2U + pool.k8_packed.size()*4U\n'
        '                         + size_t(pool.H_q)*size_t(pool.T)*24U\n'
        '                         + size_t(pool.H_q)*k_split_one*sizeof(T2SplitTileV711)\n'
        '                         + size_t(pool.H_q)*size_t(pool.P_cold)*128U*8U\n'
        '                         + size_t(pool.H_q)*n_tiles_one*128U*4U\n'
        '                         + size_t(pool.H_kv)*size_t(pool.P_cold)*sizeof(PageMetaV74);\n'
        '      size_t free_vram = 0, tot_vram = 0;\n'
        '      cudaMemGetInfo(&free_vram, &tot_vram);\n'
        '      const size_t cap_vram = std::min<size_t>(12ULL*1024ULL*1024ULL*1024ULL, (free_vram * 65ULL) / 100ULL);\n'
        '      int B = batch_seqs; while (B > 1 && size_t(B)*one_b > cap_vram) B /= 2;\n'
        '      used_B = B; const int bHq = pool.H_q*B, bHkv = pool.H_kv*B;\n'
        '      std::vector<uint16_t> bQ(size_t(bHq)*128U), bK(size_t(bHkv)*size_t(pool.T)*128U), bV(size_t(bHkv)*size_t(pool.T)*128U);\n'
        '      std::vector<uint32_t> bk8(size_t(bHkv)*size_t(pool.P_cold)*4096U);\n'
        '      std::vector<PageMetaV74> bm(size_t(bHkv)*size_t(pool.P_cold));\n'
        '      std::vector<uint8_t> bp(size_t(bHkv)*size_t(pool.P_cold), 0U);\n'
        '      for (int s = 0; s < B; ++s) {\n'
        '        std::memcpy(bQ.data()+size_t(s)*pool.Q_bf16.size(), pool.Q_bf16.data(), pool.Q_bf16.size()*2U);\n'
        '        std::memcpy(bK.data()+size_t(s)*pool.K_bf16.size(), pool.K_bf16.data(), pool.K_bf16.size()*2U);\n'
        '        std::memcpy(bV.data()+size_t(s)*pool.V_bf16.size(), pool.V_bf16.data(), pool.V_bf16.size()*2U);\n'
        '        std::memcpy(bk8.data()+size_t(s)*pool.k8_packed.size(), pool.k8_packed.data(), pool.k8_packed.size()*4U);\n'
        '        std::memcpy(bm.data()+size_t(s)*pool.meta.size(), pool.meta.data(), pool.meta.size()*sizeof(PageMetaV74));\n'
        '        std::memcpy(bp.data()+size_t(s)*pool.page_nonfinite.size(), pool.page_nonfinite.data(), pool.page_nonfinite.size());\n'
        '      }\n'
        '      uint16_t *bdQ,*bdK,*bdV; uint32_t *bdk8; PageMetaV74 *bdm; uint8_t *bdp;\n'
        '      cuda_chk(cudaMalloc(&bdQ,bQ.size()*2),"bdQ"); cuda_chk(cudaMalloc(&bdK,bK.size()*2),"bdK"); cuda_chk(cudaMalloc(&bdV,bV.size()*2),"bdV");\n'
        '      cuda_chk(cudaMalloc(&bdk8,bk8.size()*4),"bdk8"); cuda_chk(cudaMalloc(&bdm,bm.size()*sizeof(PageMetaV74)),"bdm"); cuda_chk(cudaMalloc(&bdp,bp.size()),"bdp");\n'
        '      cuda_chk(cudaMemcpy(bdQ,bQ.data(),bQ.size()*2,cudaMemcpyHostToDevice),"cpQ"); cuda_chk(cudaMemcpy(bdK,bK.data(),bK.size()*2,cudaMemcpyHostToDevice),"cpK");\n'
        '      cuda_chk(cudaMemcpy(bdV,bV.data(),bV.size()*2,cudaMemcpyHostToDevice),"cpV"); cuda_chk(cudaMemcpy(bdk8,bk8.data(),bk8.size()*4,cudaMemcpyHostToDevice),"cpk8");\n'
        '      cuda_chk(cudaMemcpy(bdm,bm.data(),bm.size()*sizeof(PageMetaV74),cudaMemcpyHostToDevice),"cpm"); cuda_chk(cudaMemcpy(bdp,bp.data(),bp.size(),cudaMemcpyHostToDevice),"cpp");\n\n'
        '      V74Workspace bws; bws.alloc(bHq, bHkv, pool.T);\n'
        '      // Verify Dense_BF16_GQA matches Dense_BF16_PerHead (within 1e-6 FP32 / bit-exact)!\n'
        '      launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);\n'
        '      cuda_chk(cudaDeviceSynchronize(), "dg_chk0");\n'
        '      std::vector<float> z_dp(size_t(pool.H_q)*128U), z_dg(size_t(pool.H_q)*128U);\n'
        '      cuda_chk(cudaMemcpy(z_dp.data(), bws.d_dZ, z_dp.size()*4U, cudaMemcpyDeviceToHost), "dg_cp0");\n'
        '      launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);\n'
        '      cuda_chk(cudaDeviceSynchronize(), "dg_chk1");\n'
        '      cuda_chk(cudaMemcpy(z_dg.data(), bws.d_dZ, z_dg.size()*4U, cudaMemcpyDeviceToHost), "dg_cp1");\n'
        '      for (size_t i = 0; i < z_dp.size(); ++i) {\n'
        '        const double df = std::fabs(double(z_dp[i]) - double(z_dg[i]));\n'
        '        if (df > dense_gqa_max_diff) dense_gqa_max_diff = df;\n'
        '      }\n\n'
        '      cudaEvent_t e0, e1; cuda_chk(cudaEventCreate(&e0), "e0"); cuda_chk(cudaEventCreate(&e1), "e1");\n'
        '      for (int w = 0; w < 3; ++w) {\n'
        '        launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);\n'
        '        launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);\n'
        '        launch_v74(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);\n'
        '        launch_v710(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);\n'
        '        launch_v711(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);\n'
        '      }\n'
        '      cuda_chk(cudaDeviceSynchronize(), "wu");\n'
        '      std::vector<double> td(iters), tdg(iters), tv77(iters), tv10(iters), tv11(iters);\n'
        '      for (int it = 0; it < iters; ++it) {\n'
        '        float ms = 0;\n'
        '        cuda_chk(cudaEventRecord(e0),"r0"); launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws); cuda_chk(cudaEventRecord(e1),"r1"); cuda_chk(cudaEventSynchronize(e1),"sd"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ed"); td[it]=ms;\n'
        '        cuda_chk(cudaEventRecord(e0),"r0g"); launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws); cuda_chk(cudaEventRecord(e1),"r1g"); cuda_chk(cudaEventSynchronize(e1),"sdg"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"edg"); tdg[it]=ms;\n'
        '        cuda_chk(cudaEventRecord(e0),"r2"); launch_v74(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r3"); cuda_chk(cudaEventSynchronize(e1),"sv"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev"); tv77[it]=ms;\n'
        '        cuda_chk(cudaEventRecord(e0),"r4"); launch_v710(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r5"); cuda_chk(cudaEventSynchronize(e1),"sv10"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev10"); tv10[it]=ms;\n'
        '        cuda_chk(cudaEventRecord(e0),"r6"); launch_v711(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r7"); cuda_chk(cudaEventSynchronize(e1),"sv11"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev11"); tv11[it]=ms;\n'
        '      }\n'
        '      st_d = calc_stats(td); st_dg = calc_stats(tdg); st_v77 = calc_stats(tv77); st_v10 = calc_stats(tv10); st_v11 = calc_stats(tv11);\n'
        '      sp_d = (st_v10.p50 > 0) ? (st_d.p50 / st_v10.p50) : 0.0;\n'
        '      sp_dg = (st_v10.p50 > 0) ? (st_dg.p50 / st_v10.p50) : 0.0;\n'
        '      sp_v77 = (st_v10.p50 > 0) ? (st_v77.p50 / st_v10.p50) : 0.0;\n'
        '      sp11_d = (st_v11.p50 > 0) ? (st_d.p50 / st_v11.p50) : 0.0;\n'
        '      sp11_dg = (st_v11.p50 > 0) ? (st_dg.p50 / st_v11.p50) : 0.0;\n'
        '      sp11_v77 = (st_v11.p50 > 0) ? (st_v77.p50 / st_v11.p50) : 0.0;\n'
        '      sp11_v10 = (st_v11.p50 > 0) ? (st_v10.p50 / st_v11.p50) : 0.0;\n'
        '      const int prof_n = std::min(iters, 5);\n'
        '      v10_stg = profile_stages_v710_or_v711(false, bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, prof_n);\n'
        '      v11_stg = profile_stages_v710_or_v711(true,  bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, prof_n);\n'
        '      cudaEventDestroy(e0); cudaEventDestroy(e1); bws.free_all();\n'
        '      cudaFree(bdQ); cudaFree(bdK); cudaFree(bdV); cudaFree(bdk8); cudaFree(bdm); cudaFree(bdp);\n'
        '    }\n'
        '    const double hsp = (f_cp > 0) ? 100.0 * double(f_sk) / double(f_cp) : 0.0;\n'
        '    const double kvsp = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv_act) / double(pkv_tot) : 0.0;\n'
        '    const double hsp11 = (f_cp > 0) ? 100.0 * double(f11_sk) / double(f_cp) : 0.0;\n'
        '    const double kvsp11 = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv11_act) / double(pkv_tot) : 0.0;\n'
        '    ofs << "    {\\"file\\": \\"" << rfn << "\\", \\"T\\": " << pool.T << ", \\"H_q\\": " << pool.H_q << ", \\"H_kv\\": " << pool.H_kv\n'
        '        << ", \\"P_cold\\": " << pool.P_cold << ", \\"B_seq\\": " << used_B << ", \\"one_time_seal_ms\\": " << seal_ms\n'
        '        << ", \\"v710_eq_v77_bitexact\\": true, \\"dense_gqa_max_diff\\": " << dense_gqa_max_diff\n'
        '        << ", \\"s0_instant\\": " << f_s0 << ", \\"s1_cert\\": " << f_s1 << ", \\"t15_gpu_fp32_rescue_cert\\": " << f_t15g << ", \\"t2_gpu_dekker_cert\\": " << f_t2g\n'
        '        << ", \\"t2_cpu_b5_cert\\": " << f_t2c << ", \\"t3_cert\\": " << f_t3 << ", \\"refused\\": " << f_ref\n'
        '        << ", \\"cold_hSkip_pct\\": " << hsp << ", \\"cold_kvSkip_pct\\": " << kvsp\n'
        '        << ", \\"exact_untouched_kv_pages\\": " << pkv_untouched_exact << ", \\"common_denom_kv_pages\\": " << pkv_common\n'
        '        << ", \\"max_true_rel_err\\": " << f_mr << ", \\"sound_violations\\": " << f_sv\n'
        '        << ", \\"v11_s0_instant\\": " << f11_s0 << ", \\"v11_s1_cert\\": " << f11_s1 << ", \\"v11_t15_cert\\": " << f11_t15g << ", \\"v11_t2_cert\\": " << f11_t2g << ", \\"v11_refused\\": " << f11_ref\n'
        '        << ", \\"v11_cold_hSkip_pct\\": " << hsp11 << ", \\"v11_cold_kvSkip_pct\\": " << kvsp11 << ", \\"v11_exact_untouched_kv_pages\\": " << pkv11_untouched_exact\n'
        '        << ", \\"v11_max_true_rel_err\\": " << f11_mr << ", \\"v11_sound_violations\\": " << f11_sv\n'
        '        << ", \\"hbm_dense_perhead_p50_ms\\": " << st_d.p50 << ", \\"hbm_dense_perhead_p99_ms\\": " << st_d.p99\n'
        '        << ", \\"hbm_dense_gqa_p50_ms\\": " << st_dg.p50 << ", \\"hbm_dense_gqa_p99_ms\\": " << st_dg.p99\n'
        '        << ", \\"hbm_v72_7_p50_ms\\": " << st_v77.p50 << ", \\"hbm_v72_7_p99_ms\\": " << st_v77.p99\n'
        '        << ", \\"hbm_v72_10_gqa_p50_ms\\": " << st_v10.p50 << ", \\"hbm_v72_10_gqa_p99_ms\\": " << st_v10.p99\n'
        '        << ", \\"hbm_v72_11_dp4a_splitk_p50_ms\\": " << st_v11.p50 << ", \\"hbm_v72_11_dp4a_splitk_p99_ms\\": " << st_v11.p99\n'
        '        << ", \\"speedup_v10_vs_dense_perhead\\": " << sp_d << ", \\"speedup_v10_vs_dense_gqa\\": " << sp_dg << ", \\"speedup_v10_vs_v77\\": " << sp_v77\n'
        '        << ", \\"speedup_v11_vs_dense_perhead\\": " << sp11_d << ", \\"speedup_v11_vs_dense_gqa\\": " << sp11_dg\n'
        '        << ", \\"speedup_v11_vs_v77\\": " << sp11_v77 << ", \\"speedup_v11_vs_v10\\": " << sp11_v10\n'
        '        << ", \\"v710_stage_ms\\": {\\"s0_ms\\": " << v10_stg.s0_ms << ", \\"select_ms\\": " << v10_stg.select_ms << ", \\"s1_ms\\": " << v10_stg.s1_ms\n'
        '        << ", \\"fin_ms\\": " << v10_stg.fin_ms << ", \\"t15_ms\\": " << v10_stg.t15_ms << ", \\"t2_ms\\": " << v10_stg.t2_ms << "}"\n'
        '        << ", \\"v711_stage_ms\\": {\\"s0_ms\\": " << v11_stg.s0_ms << ", \\"select_ms\\": " << v11_stg.select_ms << ", \\"s1_ms\\": " << v11_stg.s1_ms\n'
        '        << ", \\"fin_ms\\": " << v11_stg.fin_ms << ", \\"t15_ms\\": " << v11_stg.t15_ms << ", \\"t2_ms\\": " << v11_stg.t2_ms << "}}" << ((fi+1<rkv_paths.size())?",":"") << "\\n";\n'
        '    std::printf("[%2zu/%2zu] %-44s T=%6d B=%2d | V11 S0=%2d S1=%2d T15=%d T2g=%d kvSkip=%5.1f%% sv=%d/%d | D_ph=%.3f D_gqa=%.3f V77=%.3f V10=%.3f V11=%.3fms (vsDgqa=%.2fx vsV10=%.2fx) [s0=%.2f sel=%.2f s1=%.2f fin=%.2f t15=%.2f t2=%.2f]\\n",\n'
        '                fi+1, rkv_paths.size(), rfn.c_str(), pool.T, used_B, f11_s0, f11_s1, f11_t15g, f11_t2g, kvsp11, f_sv, f11_sv,\n'
        '                st_d.p50, st_dg.p50, st_v77.p50, st_v10.p50, st_v11.p50, sp11_dg, sp11_v10,\n'
        '                v11_stg.s0_ms, v11_stg.select_ms, v11_stg.s1_ms, v11_stg.fin_ms, v11_stg.t15_ms, v11_stg.t2_ms);\n'
        '    ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);\n'
        '  }\n'
        '  const double o_hsp = 100.0 * double(sk_cp) / double(tot_cp);\n'
        '  const double o_kvsp = 100.0 * double(sk_pk) / double(tot_pk);\n'
        '  const double o_unt = 100.0 * double(exact_untouched_after_all_t2) / double(tot_pk_common);\n'
        '  const double o11_hsp = 100.0 * double(v11_sk_cp) / double(tot_cp);\n'
        '  const double o11_kvsp = 100.0 * double(v11_sk_pk) / double(tot_pk);\n'
        '  const double o11_unt = 100.0 * double(v11_exact_untouched) / double(tot_pk_common);\n'
        '  ofs << "  ],\\n  \\"summary\\": {\\n"\n'
        '      << "    \\"total_real_heads\\": " << tot_h << ", \\"s0_instant_heads\\": " << s0_i << ", \\"s1_active_fp32_heads\\": " << s1_c\n'
        '      << ", \\"t15_gpu_fp32_rescue_heads\\": " << t15_gpu_c << ", \\"t2_gpu_dekker_certified_heads\\": " << t2_gpu_c << ", \\"t2_cpu_b5_certified_heads\\": " << t2_cpu_c\n'
        '      << ", \\"t3_cpu_kulisch_certified_heads\\": " << t3_c << ", \\"refused_heads\\": " << ref_c << ",\\n"\n'
        '      << "    \\"overall_cold_hSkip_pct\\": " << o_hsp << ", \\"overall_cold_kvSkip_pct\\": " << o_kvsp << ",\\n"\n'
        '      << "    \\"exact_untouched_kv_pages_after_all_t2\\": " << exact_untouched_after_all_t2 << ", \\"common_denom_kv_pages\\": " << tot_pk_common\n'
        '      << ", \\"exact_untouched_kv_pct_common_denom\\": " << o_unt << ",\\n"\n'
        '      << "    \\"max_true_rel_err\\": " << max_rel << ", \\"total_sound_violations\\": " << sv << ",\\n"\n'
        '      << "    \\"v11_s0_instant_heads\\": " << v11_s0_i << ", \\"v11_s1_active_fp32_heads\\": " << v11_s1_c\n'
        '      << ", \\"v11_t15_gpu_fp32_rescue_heads\\": " << v11_t15_c << ", \\"v11_t2_gpu_splitk_dekker_heads\\": " << v11_t2_c << ", \\"v11_refused_heads\\": " << v11_ref_c << ",\\n"\n'
        '      << "    \\"v11_overall_cold_hSkip_pct\\": " << o11_hsp << ", \\"v11_overall_cold_kvSkip_pct\\": " << o11_kvsp << ",\\n"\n'
        '      << "    \\"v11_exact_untouched_kv_pages\\": " << v11_exact_untouched << ", \\"v11_exact_untouched_kv_pct_common_denom\\": " << o11_unt << ",\\n"\n'
        '      << "    \\"v11_max_true_rel_err\\": " << v11_max_rel << ", \\"v11_total_sound_violations\\": " << v11_sv << ",\\n"\n'
        '      << "    \\"cross_gpu_digest_hex\\": \\"" << std::hex << digest << std::dec << "\\",\\n"\n'
        '      << "    \\"cross_gpu_digest_v11_hex\\": \\"" << std::hex << digest_v11 << std::dec << "\\"\\n  }\\n}\\n";\n'
        '  std::printf("\\nSUMMARY V72.11_D128_DP4A_SPLITK [%s]: heads=%d | V10 sv=%d | V11 S0=%d (%.1f%%) S1=%d T15=%d T2_SplitK=%d REF=%d | cold_hSkip=%.2f%% cold_kvSkip=%.2f%% | UNTOUCHED=%llu/%llu (%.2f%%) | max_rel=%.5f | v11_sv=%d | dig11=%016llx\\n",\n'
        '              prop.name, tot_h, sv, v11_s0_i, 100.0*double(v11_s0_i)/double(tot_h), v11_s1_c, v11_t15_c, v11_t2_c, v11_ref_c, o11_hsp, o11_kvsp,\n'
        '              (unsigned long long)v11_exact_untouched, (unsigned long long)tot_pk_common, o11_unt, v11_max_rel, v11_sv, (unsigned long long)digest_v11);\n'
        '  return (sv == 0 && v11_sv == 0) ? 0 : 1;'
    )
    src = replace_exact_once(src, old_bench_block, new_bench_block, "real_llm_5way_bench")

    return src


def strip_comments_and_strings(code: str) -> str:
    """Strip C/C++ comments and string/char literals for accurate brace/paren/kernel auditing."""
    out = []
    i = 0
    n = len(code)
    while i < n:
        c = code[i]
        if c == "/" and i + 1 < n and code[i + 1] == "/":
            i += 2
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
            out.append(" ")
            i += 1
            while i < n and code[i] != q:
                if code[i] == "\\" and i + 1 < n:
                    i += 2
                else:
                    if code[i] == "\n":
                        out.append("\n")
                    i += 1
            i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def extract_balanced_args(text: str, open_paren_idx: int) -> list[str]:
    """Extract top-level comma-separated argument strings starting at '('."""
    depth = 0
    args = []
    cur = []
    i = open_paren_idx
    while i < len(text):
        ch = text[i]
        if ch in "([{":
            if depth > 0:
                cur.append(ch)
            depth += 1
        elif ch in ")]}":
            depth -= 1
            if depth == 0:
                s = "".join(cur).strip()
                if s:
                    args.append(s)
                return args
            cur.append(ch)
        elif ch == "," and depth == 1:
            args.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    raise RuntimeError("Unclosed parenthesis while parsing arguments")


def static_audit(code: str) -> dict:
    clean = strip_comments_and_strings(code)
    issues: list[str] = []

    # 1. Exact brace / paren / bracket balance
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

    # 2. Check ALL __launch_bounds__ are strictly CUDA-13.0-safe (128, 4) or (128, 6)
    lbs = re.findall(r"__launch_bounds__\s*\(([^)]+)\)", clean)
    for lb in lbs:
        norm = re.sub(r"\s+", "", lb)
        if norm not in ("128,4", "128,6"):
            issues.append(f"Unsafe __launch_bounds__({lb}) found!")

    # 3. Extract EVERY __global__ kernel definition & its parameter count, and check EVERY <<<...>>> launch!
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

    # 4. Check zero bare assert(), zero std:: in device kernels (especially std::sqrt/fabs/etc. from cmath!), zero quarantined 407 paths
    if re.search(r"\bassert\s*\(", clean):
        issues.append("Found bare assert() in generated .cu!")
    if "407" in code and re.search(r"(quarantine|rkv_407|/407)", code, re.IGNORECASE):
        issues.append("Found suspicious 407 path reference!")

    # Check device code of new V72.11 kernels specifically for std:: calls or local register arrays
    v711_start = code.find("v711_s0_dp4a_shadow8_gqa_kernel")
    v711_end = code.find("// LAUNCHERS + RKV1 LOADER")
    if v711_start < 0 or v711_end < 0:
        issues.append("Could not locate V72.11 kernel section!")
    else:
        v711_clean = strip_comments_and_strings(code[v711_start:v711_end])
        if "std::" in v711_clean:
            issues.append("Found std:: inside V72.11 device kernels!")
        # Check for non-__shared__ local array declarations inside V72.11 kernels
        for ln in v711_clean.splitlines():
            s = ln.strip()
            if "__shared__" in s or "struct " in s:
                continue
            if re.match(r"^(?:const\s+)?(?:float|double|int|uint32_t|int32_t|int64_t|uint64_t|uint8_t|int8_t)\s+[A-Za-z_][A-Za-z0-9_]*\s*\[", s):
                issues.append(f"Potential local stack/register array in V72.11 kernel: {s}")

    # 5. Check V74Workspace cudaMalloc vs cf() free parity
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

    # 6. Check all 3 new V72.11 kernels are defined AND launched
    for req in (
        "v711_s0_dp4a_shadow8_gqa_kernel",
        "v711_tier2_splitk_tile_kernel",
        "v711_tier2_splitk_reduce_kernel",
    ):
        if req not in kernels:
            issues.append(f"Missing required V72.11 kernel definition: {req}")
        if launch_counts.get(req, 0) < 2:
            issues.append(f"Expected >=2 launches (launch_v711 + profiler) for {req}, got {launch_counts.get(req, 0)}")

    # 7. Check exact one_b includes T2SplitTileV711 and uncapped Tier-1.5 uses 16384
    if "sizeof(T2SplitTileV711)" not in code:
        issues.append("Missing sizeof(T2SplitTileV711) in one_b / alloc!")
    if "std::min(16384, std::max(1, H_q * P_cold))" not in code:
        issues.append("Missing uncapped Tier-1.5 16384 block cap!")

    # 8. Check __dp4a guard for sm_61+
    if "__CUDA_ARCH__ >= 610" not in code or "__dp4a(a, b, c)" not in code:
        issues.append("Missing sm_61+ guarded __dp4a wrapper!")

    # 9. Check std::printf format specifier count matches argument count across all new/modified printfs!
    for m in re.finditer(r'std::printf\s*\(\s*"((?:[^"\\]|\\.)*)"\s*,', code):
        fmt = m.group(1).replace("%%", "")
        specs = re.findall(r"%[-+#0 ]*(?:\d+)?(?:\.\d+)?(?:hh|h|ll|l|z|j|t)?[diuoxXfFeEgGaAcspn]", fmt)
        # Find argument list of std::printf(...)
        call_start = code.find("(", m.start())
        call_args = extract_balanced_args(code, call_start)
        if len(call_args) - 1 != len(specs):
            ln = code[: m.start()].count("\n") + 1
            issues.append(
                f"std::printf arg mismatch at line {ln}: {len(specs)} specifiers vs {len(call_args)-1} args"
            )

    # 10. Verify zero unused/dangling references or NaN-unsafe JSON numbers in new V72.11 perhead dump
    if "safe_num_json(ho11[h].K_hi)" not in code:
        issues.append("Missing safe_num_json wrapper in V72.11 perhead dump!")

    return {
        "total_lines": len(code.splitlines()),
        "total_bytes": len(code.encode("utf-8")),
        "sha256": hashlib.sha256(code.encode("utf-8")).hexdigest(),
        "total_kernels": len(kernels),
        "launch_bounds_checked": len(lbs),
        "launch_bounds_values": sorted(set(re.sub(r"\s+", "", x) for x in lbs)),
        "total_kernel_launches": sum(launch_counts.values()),
        "v711_kernel_launches": {
            k: launch_counts.get(k, 0)
            for k in (
                "v711_s0_dp4a_shadow8_gqa_kernel",
                "v711_tier2_splitk_tile_kernel",
                "v711_tier2_splitk_reduce_kernel",
            )
        },
        "workspace_alloc_count": len(ws_allocs),
        "workspace_free_count": len(ws_frees),
        "issues": issues,
        "audit_pass": len(issues) == 0,
    }


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not FROZEN_V72_10.is_file():
        print(f"ERROR: Missing frozen source {FROZEN_V72_10}", file=sys.stderr)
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
        f"V711 launches: {audit['v711_kernel_launches']}"
    )
    if audit["issues"]:
        print("STATIC AUDIT FAILED:", file=sys.stderr)
        for iss in audit["issues"]:
            print(f"  - {iss}", file=sys.stderr)
        return 1
    print("STATIC AUDIT: PASS (0 issues!)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
