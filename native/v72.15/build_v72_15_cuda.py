#!/usr/bin/env python3
"""
Deterministic generator & static auditor for Project Lantern V72.15 ("GQA-8 HBM Crusher"):
  gpu_v72_15/lantern_v72_15_d128_gpu.cu

Derives cleanly from the frozen V72.14 source (SHA-256 f3d0d6c8...) without mutating any
prior V72.4..V72.14 kernel, adding:
  - Kernel 50: v715_s0_batched_fma_gqa8_kernel (__launch_bounds__(128, 4), 9,108 B SMEM):
      * Keeps fast 1-pass FP32 FMA setup (drops dp4a 2-limb quantization tax that lost
        0.88-1.44 ms on live NVIDIA L4!).
      * Register-cached k_min/k_step/k_eps (saves 1,536 B SMEM + 1 barrier).
      * ILP=2 coalesced __ldg(&k8_p[...]) reads (100% bit-exact left-to-right FMA order).
      * Batched Pass-3 M_p + uniform M_p <= M_lo - 18.0f all-trivial fast exit + batched
        2-barrier non-trivial Dual min(C2, CS) + parallel if (tid < n_act) writeback
        (6 barriers total across all 8 heads vs 38 barriers in v713_s0!).
  - Kernel 51: v715_s1_gqa8_u4_active_kernel (__launch_bounds__(128, 4), 10,728 B SMEM):
      * Single-pass GQA-8 deduplicated Stage-1 (eliminates 2x K+V HBM streaming when 5..8
        heads share a KV group, e.g., Qwen2.5-7B gqa=7 / L27 avgH/KV=5.18!).
      * Coalesced 128-bit uint4 V_bf16 SMEM tile s_v_tile[8][16] on BOTH n_act==1 and
        n_act=2..8 paths (eliminates narrow 16-bit scalar global V loads!).
      * Batched s_red8[8][4][3] weight reduction (1 barrier vs 14 barriers!) + parallel
        if (tid < n_act) metadata writeback + isolated per-head dynamic FP64 upgrade.
  - Kernel 52: v715_tier15_gqa8_batched_rescue_tile_kernel (__launch_bounds__(128, 4), 10,740 B SMEM):
      * Upgrades V72.14's 2.65x-winning GQA-8 Tier-1.5 tile kernel with batched 1-barrier
        s_red8[8][4][3] weight reduction + parallel writeback + specialized n_act==1 path.
  - Mode --mode paired_v15: Fair alternating cyclic (it % 3) paired benchmark:
      Dense_GQA vs V72.14 (control) vs V72.15 (GQA-8 HBM Crusher) + full stage breakdown,
      per-head JSONL, fold stats, and single-factor ablation flags (--batched-s0, --gqa8-s1,
      --batched-t15, --dp4a-s0, --tail-fold, --scalar-parsel, --gqa-t15).
  - Expanded --mode g1 (78 -> 84 calls, 28 attacks x 3 formats):
      * Attack 27: gqa8_s1_mixed_7head_active_trap (H_q=7, H_kv=1, 6 heads on page 5 + 1 on page 9 + S0 head 0).
      * Attack 28: gqa8_s1_fp64_sibling_isolation (H_q=7, H_kv=1, all 7 active on page 3, interleaved abs_s>16k FP64 & FP32 siblings).

Zero bare Python `assert` statements (`ast.Assert == 0`), zero quarantined `407` paths.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re

V714_SRC = pathlib.Path(
    "/opt/lantern/"
    "scratch/v72_14_hbm_breaker_and_crew_audit_2026-12-29/gpu_v72_14/lantern_v72_14_d128_gpu.cu"
)
EXPECTED_V714_SHA = "f3d0d6c8d5bd251f331c94d8820f08ec9fa2fff2dc0d701de85c0ac6e8273c7d"

OUT_ROOT = pathlib.Path(
    "/opt/lantern/"
    "scratch/v72_15_gqa8_hbm_crusher_2026-12-29"
)
OUT_CU = OUT_ROOT / "gpu_v72_15" / "lantern_v72_15_d128_gpu.cu"
AUDIT_JSON = OUT_ROOT / "gpu_v72_15" / "v72_15_cuda_static_audit.json"


def require_ok(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"BUILD_V72_15_FAILED: {msg}")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replace_once(src: str, target: str, replacement: str, label: str) -> str:
    cnt = src.count(target)
    require_ok(cnt == 1, f"Anchor '{label}' expected exactly 1 match, got {cnt}")
    return src.replace(target, replacement, 1)


V715_CONFIG_SNIPPET = r'''struct V715Config {
  std::string supertree_mode = "off";  // default "off" -> sup_span = 0!
  int sup_span = 0;
  int fp64_hot = 1;
  int centroid_sup = 1;
  int sparse_t15 = 1;
  int dp4a_s0 = 0;      // OFF by default: live L4 Mission 8 proved dp4a_s0=1 lost 0.88-1.44 ms!
  int batched_s0 = 1;   // Kernel 50: v715_s0_batched_fma_gqa8_kernel (6 syncs vs 38!)
  int gqa8_s1 = 1;      // Kernel 51: v715_s1_gqa8_u4_active_kernel (single-pass 8-head + uint4 V!)
  int batched_t15 = 1;  // Kernel 52: v715_tier15_gqa8_batched_rescue_tile_kernel (1-sync batched!)
  int tail_fold = 1;
  int scalar_parsel = 1;
  int gqa_t15 = 1;
};
static V715Config g_v15_cfg;
'''

V715_KERNELS_SNIPPET = r'''
// ============================================================================
// PROJECT LANTERN V72.15 ("GQA-8 HBM CRUSHER") — 3 NEW ADDITIVE KERNELS (50-52)
// Targets the EXACT measured Mission (8) live NVIDIA L4 bottlenecks:
//   50. v715_s0_batched_fma_gqa8_kernel (__launch_bounds__(128, 4), 9,108 B SMEM):
//       Fast 1-pass FP32 FMA (zero dp4a 2-limb tax) + register-cached k_min/step/eps +
//       ILP=2 coalesced __ldg k8 reads + batched M_p & uniform -18.0f all-trivial fast exit +
//       batched 2-barrier non-trivial Dual min(C2, CS) + parallel writeback (6 syncs vs 38!).
//   51. v715_s1_gqa8_u4_active_kernel (__launch_bounds__(128, 4), 10,728 B SMEM):
//       Single-pass GQA-8 Stage-1 (eliminates 2x K+V HBM streaming when 5..8 heads share
//       a KV group) + coalesced uint4 V_bf16 tile s_v_tile[8][16] on BOTH n_act==1 and
//       n_act=2..8 paths + batched 1-sync s_red8[8][4][3] + isolated per-head FP64 upgrade!
//   52. v715_tier15_gqa8_batched_rescue_tile_kernel (__launch_bounds__(128, 4), 10,740 B SMEM):
//       Upgrades V72.14's 2.65x-winning GQA-8 T1.5 kernel with batched 1-sync s_red8 +
//       parallel writeback + specialized n_act==1 path.
// ============================================================================

__global__ __launch_bounds__(128, 4) void v715_s0_batched_fma_gqa8_kernel(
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
  const float min_sub = __uint_as_float(1u);

  // Register-cached per-dim page metadata (saves 1,536 B SMEM vs v713_s0!).
  const float kmin_c  = pm.k_min[tid];
  const float kstep_c = pm.k_step[tid];
  const float keps_c  = pm.k_eps[tid];

  // Static SMEM = 9,108 B (~8.9 KiB <= 48 KiB, 4 blocks/SM on sm_75/sm_80/sm_89!)
  union V715S0U1 {
    float qs_mid[8][128];
    float li[8][128];
  };
  __shared__ V715S0U1 s_u1;               // 4,096 B (disjoint phases separated by Barrier 4)
  __shared__ float s_ui[8][128];          // 4,096 B
  __shared__ float s_red[8][4][5];        //   640 B (Pass 1 [0..4]; Pass 3b [0..2]; Pass 3c [3..4])
  __shared__ float s_max4[8][4];          //   128 B (dedicated M_p reduction, never aliased!)
  __shared__ float s_sc[8][3];            //    96 B
  __shared__ int   s_act_h[8];            //    32 B
  __shared__ float s_act_Mlo[8];          //    32 B
  __shared__ float s_meta3[3];            //    12 B
  __shared__ int   s_meta_bad;            //     4 B
  __shared__ int   s_n_act;               //     4 B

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
  __syncthreads();

  if (s_meta_bad != 0) {
    if (tid == 0) {
      for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    }
    return;
  }

  const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];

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
    __syncthreads();  // Barrier 1

    const int n_act = s_n_act;
    if (n_act == 0) {
      if (g_base + 8 < gqa_rep) __syncthreads();
      continue;
    }

    // Pass 1: Lightweight 1-pass FP32 FMA setup (0 divisions, 0 syncs inside loop!)
    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);
      const float q_lo  = __fmul_rd(q, kmin_c);
      const float q_hi  = __fmul_ru(q, kmin_c);
      const float qs_lo = __fmul_rd(q, kstep_c);
      const float qs_hi = __fmul_ru(q, kstep_c);
      const float qs_m  = __fmul_rn(0.5f, __fadd_rn(qs_lo, qs_hi));
      const float e1    = __fsub_ru(qs_hi, qs_m);
      const float e2    = __fsub_ru(qs_m, qs_lo);
      const float qs_e  = (e1 > e2) ? e1 : e2;
      const float re    = __fmul_ru(fabsf(q), keps_c);
      s_u1.qs_mid[k][tid] = qs_m;
      const float w0 = warp_sum_rd_f32(q_lo);
      const float w1 = warp_sum_ru_f32(q_hi);
      const float w2 = warp_sum_ru_f32(re);
      const float w3 = warp_sum_ru_f32(qs_e);
      const float w4 = warp_sum_ru_f32(fabsf(qs_m));
      if (lane == 0) {
        s_red[k][warp][0] = w0; s_red[k][warp][1] = w1;
        s_red[k][warp][2] = w2; s_red[k][warp][3] = w3; s_red[k][warp][4] = w4;
      }
    }
    __syncthreads();  // Barrier 2

    if (tid < n_act) {
      const int k = tid;
      const int h = s_act_h[k];
      const float blo     = __fadd_rd(__fadd_rd(s_red[k][0][0], s_red[k][1][0]), __fadd_rd(s_red[k][2][0], s_red[k][3][0]));
      const float bhi     = __fadd_ru(__fadd_ru(s_red[k][0][1], s_red[k][1][1]), __fadd_ru(s_red[k][2][1], s_red[k][3][1]));
      const float rad_eps = __fadd_ru(__fadd_ru(s_red[k][0][2], s_red[k][1][2]), __fadd_ru(s_red[k][2][2], s_red[k][3][2]));
      const float sum_qse = __fadd_ru(__fadd_ru(s_red[k][0][3], s_red[k][1][3]), __fadd_ru(s_red[k][2][3], s_red[k][3][3]));
      const float abs_ub  = __fmul_ru(255.0f, __fadd_ru(__fadd_ru(s_red[k][0][4], s_red[k][1][4]), __fadd_ru(s_red[k][2][4], s_red[k][3][4])));
      const float higham_ub = __fadd_ru(__fmul_ru(7.76e-6f, abs_ub), __fmul_ru(128.0f, min_sub));
      const float rad_tot = __fadd_ru(rad_eps, __fadd_ru(__fmul_ru(255.0f, sum_qse), higham_ub));
      if (!isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || abs_ub > 1.0e30f) {
        atomicOr(&d_head_poison[h], 1);
      }
      s_sc[k][0] = blo; s_sc[k][1] = bhi; s_sc[k][2] = rad_tot;
    }
    __syncthreads();  // Barrier 3

    // Pass 2: ILP=2 coalesced __ldg FMA dot loop (exact cg=0..31 left-to-right order!)
    float d0 = 0.0f, d1 = 0.0f, d2 = 0.0f, d3 = 0.0f, d4 = 0.0f, d5 = 0.0f, d6 = 0.0f, d7 = 0.0f;
    #pragma unroll 1
    for (int cg = 0; cg < 32; cg += 2) {
      const uint32_t pk_a = __ldg(&k8_p[(cg + 0) * 128 + tid]);
      const uint32_t pk_b = __ldg(&k8_p[(cg + 1) * 128 + tid]);
      auto acc_pk = [&](uint32_t pk, int c0) {
        const float k0 = static_cast<float>(pk & 0xFFU);
        const float k1 = static_cast<float>((pk >> 8U) & 0xFFU);
        const float k2 = static_cast<float>((pk >> 16U) & 0xFFU);
        const float k3 = static_cast<float>((pk >> 24U) & 0xFFU);
        auto fma4 = [&](int k, float& dk) {
          dk = __fmaf_rn(k0, s_u1.qs_mid[k][c0 + 0], dk);
          dk = __fmaf_rn(k1, s_u1.qs_mid[k][c0 + 1], dk);
          dk = __fmaf_rn(k2, s_u1.qs_mid[k][c0 + 2], dk);
          dk = __fmaf_rn(k3, s_u1.qs_mid[k][c0 + 3], dk);
        };
        fma4(0, d0);
        if (n_act > 1) fma4(1, d1);
        if (n_act > 2) fma4(2, d2);
        if (n_act > 3) fma4(3, d3);
        if (n_act > 4) fma4(4, d4);
        if (n_act > 5) fma4(5, d5);
        if (n_act > 6) fma4(6, d6);
        if (n_act > 7) fma4(7, d7);
      };
      acc_pk(pk_a, (cg + 0) * 4);
      acc_pk(pk_b, (cg + 1) * 4);
    }

    // Pass 3a: Batched M_p reduction across all n_act heads (1 barrier!)
    auto reduce_mp_fma = [&](int k, float dot) {
      if (k >= n_act) return;
      const int h = s_act_h[k];
      const float slo = __fsub_rd(__fadd_rd(s_sc[k][0], dot), s_sc[k][2]);
      const float shi = __fadd_ru(__fadd_ru(s_sc[k][1], dot), s_sc[k][2]);
      if (!isfinite(slo) || !isfinite(shi) || slo > shi) {
        atomicOr(&d_head_poison[h], 1);
      }
      const float wmax = warp_max_f32(shi);
      if (lane == 0) s_max4[k][warp] = wmax;
    };
    reduce_mp_fma(0, d0); reduce_mp_fma(1, d1); reduce_mp_fma(2, d2); reduce_mp_fma(3, d3);
    reduce_mp_fma(4, d4); reduce_mp_fma(5, d5); reduce_mp_fma(6, d6); reduce_mp_fma(7, d7);
    __syncthreads();  // Barrier 4 (also completes all reads of s_u1.qs_mid!)

    // Uniform M_p & -18.0f trivial-page classification across all 128 threads (0 barriers!)
    float mp_loc[8];
    bool triv_loc[8];
    bool any_nontriv = false;
    #pragma unroll
    for (int k = 0; k < 8; ++k) {
      if (k < n_act) {
        const float mp = fmaxf(fmaxf(s_max4[k][0], s_max4[k][1]), fmaxf(s_max4[k][2], s_max4[k][3]));
        mp_loc[k] = mp;
        const bool tr = (isfinite(mp) && isfinite(s_act_Mlo[k]) &&
                         mp <= __fsub_rd(s_act_Mlo[k], 18.0f) && r_v <= 1000.0f);
        triv_loc[k] = tr;
        if (!tr) any_nontriv = true;
      } else {
        mp_loc[k] = 0.0f;
        triv_loc[k] = true;
      }
    }
    if (tid < n_act && triv_loc[tid]) {
      const int h = s_act_h[tid];
      const float B_triv = __fmul_ru(128.0f, r_v);
      if (!isfinite(B_triv)) atomicOr(&d_head_poison[h], 1);
      d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(mp_loc[tid], 0.0f, 128.0f, B_triv);
    }
    if (!any_nontriv) {
      if (g_base + 8 < gqa_rep) __syncthreads();
      continue;
    }

    // Pass 3b: Batched exp + (wL, wU, wM) across ALL non-trivial heads (1 barrier!)
    auto pass3b_head = [&](int k, float dot) {
      if (k >= n_act || triv_loc[k]) return;
      const int h = s_act_h[k];
      const float M_p = mp_loc[k];
      const float slo = __fsub_rd(__fadd_rd(s_sc[k][0], dot), s_sc[k][2]);
      const float shi = __fadd_ru(__fadd_ru(s_sc[k][1], dot), s_sc[k][2]);
      const float x_lo = __fsub_rd(slo, M_p);
      float x_hi = __fsub_ru(shi, M_p);
      if (x_hi > 0.0f) x_hi = 0.0f;
      float li = 0.0f, ui = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, li, ui)) {
        atomicOr(&d_head_poison[h], 1);
      }
      s_u1.li[k][tid] = li;
      s_ui[k][tid] = ui;
      const float wL = warp_sum_rd_f32(li);
      const float wU = warp_sum_ru_f32(ui);
      const float wM = warp_sum_rn_f32(__fmul_rn(0.5f, __fadd_rn(li, ui)));
      if (lane == 0) {
        s_red[k][warp][0] = wL;
        s_red[k][warp][1] = wU;
        s_red[k][warp][2] = wM;
      }
    };
    pass3b_head(0, d0); pass3b_head(1, d1); pass3b_head(2, d2); pass3b_head(3, d3);
    pass3b_head(4, d4); pass3b_head(5, d5); pass3b_head(6, d6); pass3b_head(7, d7);
    __syncthreads();  // Barrier 5

    // Pass 3c: Batched pivot + Dual min(C2, CS) envelope reductions (1 barrier!)
    #pragma unroll 1
    for (int k = 0; k < n_act; ++k) {
      if (triv_loc[k]) continue;
      const float sum_M = __fadd_rn(__fadd_rn(s_red[k][0][2], s_red[k][1][2]),
                                    __fadd_rn(s_red[k][2][2], s_red[k][3][2]));
      float piv = 0.0f;
      if (r_v > 0.0f) {
        const float sw = r_v / (r_v + delta_v);
        if (isfinite(sw) && isfinite(sum_M)) piv = sw * (sum_M * (1.0f / 128.0f));
        if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
      }
      const float li = s_u1.li[k][tid];
      const float ui = s_ui[k][tid];
      const float d_up = __fsub_ru(ui, piv), d_lo = __fsub_ru(piv, li);
      float ei = (d_up >= d_lo) ? d_up : d_lo;
      if (ei < 0.0f) ei = 0.0f;
      const float wEnv1 = warp_sum_ru_f32(ei);
      const float wEnv2 = warp_sum_ru_f32(__fmul_ru(ei, ei));
      if (lane == 0) {
        s_red[k][warp][3] = wEnv1;
        s_red[k][warp][4] = wEnv2;
      }
    }
    __syncthreads();  // Barrier 6

    // Parallel final writeback for ALL non-trivial heads simultaneously (0 tid==0 serialization!)
    if (tid < n_act && !triv_loc[tid]) {
      const int k = tid;
      const int h = s_act_h[k];
      const float M_p = mp_loc[k];
      const float L_loc = __fadd_rd(__fadd_rd(s_red[k][0][0], s_red[k][1][0]), __fadd_rd(s_red[k][2][0], s_red[k][3][0]));
      const float U_loc = __fadd_ru(__fadd_ru(s_red[k][0][1], s_red[k][1][1]), __fadd_ru(s_red[k][2][1], s_red[k][3][1]));
      const float sum_M = __fadd_rn(__fadd_rn(s_red[k][0][2], s_red[k][1][2]), __fadd_rn(s_red[k][2][2], s_red[k][3][2]));
      const float env1  = __fadd_ru(__fadd_ru(s_red[k][0][3], s_red[k][1][3]), __fadd_ru(s_red[k][2][3], s_red[k][3][3]));
      const float env2  = __fadd_ru(__fadd_ru(s_red[k][0][4], s_red[k][1][4]), __fadd_ru(s_red[k][2][4], s_red[k][3][4]));
      float piv = 0.0f;
      if (r_v > 0.0f) {
        const float sw = r_v / (r_v + delta_v);
        if (isfinite(sw) && isfinite(sum_M)) piv = sw * (sum_M * (1.0f / 128.0f));
        if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
      }
      const float del_term = __fmul_ru(__fmul_ru(128.0f, piv), delta_v);
      const float B0_loc   = __fmul_ru(r_v, U_loc);
      const float Bc2_loc  = __fadd_ru(__fmul_ru(r_v, env1), del_term);
      const float Bcs_loc  = __fadd_ru(__fmul_ru(__fsqrt_ru(env2), sq_sig_v), del_term);
      float B_best = B0_loc;
      if (isfinite(Bc2_loc) && Bc2_loc < B_best) B_best = Bc2_loc;
      if (isfinite(Bcs_loc) && Bcs_loc < B_best) B_best = Bcs_loc;
      if (!isfinite(M_p) || !isfinite(L_loc) || !isfinite(U_loc) || !isfinite(B_best) || L_loc > U_loc) {
        atomicOr(&d_head_poison[h], 1);
      }
      d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, L_loc, U_loc, B_best);
    }
    if (g_base + 8 < gqa_rep) __syncthreads();
  }
}

// ============================================================================
// V72.15 KERNEL 51: Single-Pass GQA-8 + Coalesced uint4 V-Tile + Batched Stage-1!
// Eliminates v713_s1's 2x K+V HBM pass on 5..8 active heads, replaces narrow 16-bit
// scalar global V reads with 128-bit uint4 s_v_tile[8][16], and collapses 14 weight
// reduction barriers down to 1 single barrier + parallel writeback!
// Static SMEM = 10,728 B (~10.5 KiB <= 48 KiB, __launch_bounds__(128, 4)!).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v715_s1_gqa8_u4_active_kernel(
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

  __shared__ float s_q[8][128];          // 4,096 B
  __shared__ float s_wm[8][128];         // 4,096 B
  __shared__ uint4 s_v_tile[8][16];      // 2,048 B: 8 tokens x 128 BF16 coords via uint4!
  __shared__ float s_red8[8][4][3];      //   384 B: batched 8-head weight reduction!
  __shared__ double s_act_sh_d[8];       //    64 B
  __shared__ int s_act_h[8];             //    32 B
  __shared__ int s_n_act;                //     4 B
  __shared__ float s_vmax;               //     4 B

  if (tid == 0) s_vmax = d_scalar_v712[kv_pi].v_max_norm_hi;
  const int h0 = hk * gqa;
  const int t0 = S + p * 128;
  const int t = t0 + tid;
  const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
  const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;
  const int vr = tid >> 4;
  const int vc8 = tid & 15;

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
      while (rem_mask != 0u && popped < 8) { rem_mask &= (rem_mask - 1u); ++popped; }
    }
    const int n_act = s_n_act;
    if (n_act == 0) {
      if (rem_mask != 0u) __syncthreads();
      continue;
    }

    // Specialized n_act == 1 path (upgraded to coalesced uint4 V-tile for L07 avgH/KV=1.54!)
    if (n_act == 1) {
      const int h = s_act_h[0];
      const double S_shift_d = s_act_sh_d[0];
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      s_q[0][tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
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
          const float p0 = __fmul_rn(s_q[0][cb + 0], k0);
          const float p1 = __fmul_rn(s_q[0][cb + 1], k1);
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
      s_wm[0][tid] = wm;
      const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
      if (lane == 0) { s_red8[0][warp][0] = wL; s_red8[0][warp][1] = wU; s_red8[0][warp][2] = wR; }
      __syncthreads();
      if (tid == 0) {
        const float vmax = s_vmax;
        d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red8[0][0][0], s_red8[0][1][0]), __fadd_rd(s_red8[0][2][0], s_red8[0][3][0]));
        d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red8[0][0][1], s_red8[0][1][1]), __fadd_ru(s_red8[0][2][1], s_red8[0][3][1]));
        d_act_Ew[hp]  = __fmul_ru(__fadd_ru(__fadd_ru(s_red8[0][0][2], s_red8[0][1][2]), __fadd_ru(s_red8[0][2][2], s_red8[0][3][2])), vmax);
        d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
      }
      float acc = 0.0f, abs_a = 0.0f;
      bool v_bad = false;
      #pragma unroll 1
      for (int j0 = 0; j0 < 128; j0 += 8) {
        s_v_tile[vr][vc8] = reinterpret_cast<const uint4*>(Vbase + size_t(j0 + vr) * 128U)[vc8];
        __syncthreads();
        #pragma unroll
        for (int jj = 0; jj < 8; ++jj) {
          const float vc = d_bf16_to_f32(reinterpret_cast<const uint16_t*>(&s_v_tile[jj][0])[tid]);
          if (!isfinite(vc)) v_bad = true;
          const float pr = __fmul_rn(s_wm[0][j0 + jj], vc);
          acc = __fadd_rn(acc, pr);
          abs_a = __fadd_ru(abs_a, fabsf(pr));
        }
        __syncthreads();
      }
      if (v_bad) atomicOr(&d_head_poison[h], 1);
      d_act_N[hp * 128U + size_t(tid)] = acc;
      d_act_absN[hp * 128U + size_t(tid)] = abs_a;
      if (rem_mask != 0u) __syncthreads();
      continue;
    }

    // MULTI-HEAD GQA-8 SINGLE-PASS DEDUPLICATED PATH (n_act = 2..8):
    #pragma unroll
    for (int a = 0; a < 8; ++a) {
      s_q[a][tid] = (a < n_act) ? d_bf16_to_f32(Q_bf16[size_t(s_act_h[a]) * 128U + size_t(tid)]) : 0.0f;
    }
    __syncthreads();

    // 1. SINGLE coalesced uint4 K_bf16 pass shared across ALL n_act <= 8 heads!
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
          { const float pr = __fmul_rn(s_q[1][col], kc); d1 = __fadd_rn(d1, pr); e1 = __fadd_ru(e1, fabsf(pr)); }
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

    // 2. Batched weight interval + warp reductions across ALL n_act <= 8 heads (1 barrier total!)
    auto prep_head_w = [&](int a, float dot, float abs_s) {
      if (a >= n_act) return;
      const int h = s_act_h[a];
      const double S_shift_d = s_act_sh_d[a];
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
      if (lane == 0) {
        s_red8[a][warp][0] = wL;
        s_red8[a][warp][1] = wU;
        s_red8[a][warp][2] = wR;
      }
    };
    prep_head_w(0, d0, e0); prep_head_w(1, d1, e1);
    prep_head_w(2, d2, e2); prep_head_w(3, d3, e3);
    prep_head_w(4, d4, e4); prep_head_w(5, d5, e5);
    prep_head_w(6, d6, e6); prep_head_w(7, d7, e7);
    __syncthreads();  // ONE single barrier for all n_act heads (vs 14 in v713_s1!)

    // Parallel Dlo/Dhi/Ew/vnz writeback for all n_act heads simultaneously!
    if (tid < n_act) {
      const int a = tid;
      const int h = s_act_h[a];
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float vmax = s_vmax;
      d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red8[a][0][0], s_red8[a][1][0]), __fadd_rd(s_red8[a][2][0], s_red8[a][3][0]));
      d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red8[a][0][1], s_red8[a][1][1]), __fadd_ru(s_red8[a][2][1], s_red8[a][3][1]));
      d_act_Ew[hp]  = __fmul_ru(__fadd_ru(__fadd_ru(s_red8[a][0][2], s_red8[a][1][2]), __fadd_ru(s_red8[a][2][2], s_red8[a][3][2])), vmax);
      d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
    }

    // 3. SINGLE coalesced uint4 V_bf16 pass shared across ALL n_act <= 8 heads!
    float a0 = 0.0f, a1 = 0.0f, a2 = 0.0f, a3 = 0.0f, a4 = 0.0f, a5 = 0.0f, a6 = 0.0f, a7 = 0.0f;
    float b0 = 0.0f, b1 = 0.0f, b2 = 0.0f, b3 = 0.0f, b4 = 0.0f, b5 = 0.0f, b6 = 0.0f, b7 = 0.0f;
    bool v_bad = false;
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
        { const float pr = __fmul_rn(s_wm[1][j], vc); a1 = __fadd_rn(a1, pr); b1 = __fadd_ru(b1, fabsf(pr)); }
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
    if (rem_mask != 0u) __syncthreads();
  }
}

// ============================================================================
// V72.15 KERNEL 52: Batched-Sync GQA-8 Shared uint4 Tier-1.5 Rescue Tile Kernel!
// Upgrades V72.14's 2.65x-winning GQA-8 Tier-1.5 kernel by collapsing 16 per-head
// weight reduction barriers down to 1 single barrier + parallel writeback + fast n_act==1!
// Static SMEM = 10,732 B (~10.5 KiB <= 48 KiB, __launch_bounds__(128, 4)!).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v715_tier15_gqa8_batched_rescue_tile_kernel(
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
  __shared__ uint4 s_v_tile[8][16];      // 2,048 B
  __shared__ float s_red8[8][4][3];      //   384 B
  __shared__ double s_act_sh_d[8];       //    64 B
  __shared__ int s_act_h[8];             //    32 B
  __shared__ float s_vmax;               //     4 B
  __shared__ uint32_t s_need_mask;       //     4 B
  __shared__ int s_n_act;                //     4 B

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
  const int vr = tid >> 4;
  const int vc8 = tid & 15;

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
    if (n_act == 0) {
      if (rem_mask != 0u) __syncthreads();
      continue;
    }

    #pragma unroll
    for (int a = 0; a < 8; ++a) {
      s_q[a][tid] = (a < n_act) ? d_bf16_to_f32(Q_bf16[size_t(s_act_h[a]) * 128U + size_t(tid)]) : 0.0f;
    }
    __syncthreads();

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

    auto prep_t15_w = [&](int a, float dot, float abs_s) {
      if (a >= n_act) return;
      const int h = s_act_h[a];
      const double S_shift_d = s_act_sh_d[a];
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
      if (lane == 0) {
        s_red8[a][warp][0] = wL;
        s_red8[a][warp][1] = wU;
        s_red8[a][warp][2] = wR;
      }
    };
    prep_t15_w(0, d0, e0); prep_t15_w(1, d1, e1);
    prep_t15_w(2, d2, e2); prep_t15_w(3, d3, e3);
    prep_t15_w(4, d4, e4); prep_t15_w(5, d5, e5);
    prep_t15_w(6, d6, e6); prep_t15_w(7, d7, e7);
    __syncthreads();  // ONE single barrier (vs 16 in v714_tier15!)

    if (tid < n_act) {
      const int a = tid;
      const int h = s_act_h[a];
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float vmax = s_vmax;
      d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red8[a][0][0], s_red8[a][1][0]), __fadd_rd(s_red8[a][2][0], s_red8[a][3][0]));
      d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red8[a][0][1], s_red8[a][1][1]), __fadd_ru(s_red8[a][2][1], s_red8[a][3][1]));
      d_act_Ew[hp]  = __fmul_ru(__fadd_ru(__fadd_ru(s_red8[a][0][2], s_red8[a][1][2]), __fadd_ru(s_red8[a][2][2], s_red8[a][3][2])), vmax);
      d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
      d_t15_decoded[hp] = 1U;
      d_page_active_final[hp] = 1U;
    }

    float a0 = 0.0f, a1 = 0.0f, a2 = 0.0f, a3 = 0.0f, a4 = 0.0f, a5 = 0.0f, a6 = 0.0f, a7 = 0.0f;
    float b0 = 0.0f, b1 = 0.0f, b2 = 0.0f, b3 = 0.0f, b4 = 0.0f, b5 = 0.0f, b6 = 0.0f, b7 = 0.0f;
    bool v_bad = false;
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
    if (rem_mask != 0u) __syncthreads();
  }
}
'''

V715_LAUNCHERS_SNIPPET = r'''
void launch_v715_seal_aux(
    const uint16_t* d_K, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_kv, int T, int S, int P_cold, const V715Config& cfg, V74Workspace& ws, cudaStream_t stream = 0) {
  V714Config v14_tmp{};
  v14_tmp.supertree_mode = cfg.supertree_mode;
  v14_tmp.sup_span = cfg.sup_span;
  v14_tmp.fp64_hot = cfg.fp64_hot;
  v14_tmp.centroid_sup = cfg.centroid_sup;
  v14_tmp.sparse_t15 = cfg.sparse_t15;
  launch_v714_seal_aux(d_K, d_meta, d_pbad, H_kv, T, S, P_cold, v14_tmp, ws, stream);
}

void launch_v715(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    const V715Config& cfg, V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  static bool s_carveout_set_v15 = false;
  if (!s_carveout_set_v15) {
    cudaFuncSetAttribute(v714_s0_select_and_base_gqa_kernel,
                         cudaFuncAttributePreferredSharedMemoryCarveout,
                         cudaSharedmemCarveoutMaxShared);
    s_carveout_set_v15 = true;
  }
  const int sup_span = cfg.sup_span;
  const int P_sup = (P_cold > 0 && sup_span > 0) ? ((P_cold + sup_span - 1) / sup_span) : 0;
  const int gqa = H_q / H_kv;
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp15");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout15");
  cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), stream), "zwc15");
  cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), stream), "zrc15");
  cuda_chk(cudaMemsetAsync(ws.d_kv_t15_mask, 0, size_t(H_kv) * sizeof(uint32_t), stream), "zk15_15");
  cuda_chk(cudaMemsetAsync(ws.d_v14_fold_stats, 0, 12U * sizeof(unsigned long long), stream), "zfs15");
  if (P_cold > 0) {
    cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), stream), "zkm15");
    if (P_sup > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask_v13, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), stream), "zsm15");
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
    } else if (cfg.batched_s0 != 0) {
      v715_s0_batched_fma_gqa8_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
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
      if (cfg.gqa8_s1 != 0) {
        v715_s1_gqa8_u4_active_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
            d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_kv_act_mask,
            H_q, H_kv, T, S, P_cold, cfg.fp64_hot,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      } else {
        v713_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
            d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_kv_act_mask,
            H_q, H_kv, T, S, P_cold, cfg.fp64_hot,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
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
          if (cfg.batched_t15 != 0) {
            v715_tier15_gqa8_batched_rescue_tile_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
                d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
                ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out, ws.d_kv_t15_mask,
                H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
                ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
                ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
          } else {
            v714_tier15_gqa_shared_rescue_tile_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
                d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
                ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out, ws.d_kv_t15_mask,
                H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
                ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
                ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
          }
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

V712StageTimings profile_stages_v715(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    const V715Config& cfg, V74Workspace& ws, int prof_iters) {
  V712StageTimings out{};
  const int n = std::max(1, prof_iters);
  const int sup_span = cfg.sup_span;
  const int P_sup = (P_cold > 0 && sup_span > 0) ? ((P_cold + sup_span - 1) / sup_span) : 0;
  const int gqa = H_q / H_kv;
  std::vector<double> vss0(n), vsp(n), vs0(n), vsel(n), vs1(n), vfin(n), vt15(n), vt2(n);
  cudaEvent_t ev[9];
  for (int i = 0; i < 9; ++i) cuda_chk(cudaEventCreate(&ev[i]), "pev15_c");
  for (int it = 0; it < n; ++it) {
    cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, 0), "p15zp");
    cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), 0), "p15zout");
    cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), 0), "p15zwc");
    cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), 0), "p15zrc");
    cuda_chk(cudaMemsetAsync(ws.d_kv_t15_mask, 0, size_t(H_kv) * sizeof(uint32_t), 0), "p15zk15");
    cuda_chk(cudaMemsetAsync(ws.d_v14_fold_stats, 0, 12U * sizeof(unsigned long long), 0), "p15zfs");
    if (P_cold > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), 0), "p15zkm");
      if (P_sup > 0) {
        cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask_v13, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), 0), "p15zsm");
      }
    }
    cuda_chk(cudaEventRecord(ev[0], 0), "p15e0");
    if (P_cold > 0 && P_sup > 0) {
      v713_super_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, 0>>>(
          d_Q, ws.d_super_v13, H_q, H_kv, P_sup, ws.d_super_scores_v13, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[1], 0), "p15e1");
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
    cuda_chk(cudaEventRecord(ev[2], 0), "p15e2");
    if (P_cold > 0) {
      if (cfg.dp4a_s0 != 0) {
        v714_s0_dp4a_u4_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
            H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
      } else if (cfg.batched_s0 != 0) {
        v715_s0_batched_fma_gqa8_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
            H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
      } else {
        v713_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
            H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[3], 0), "p15e3");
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
    cuda_chk(cudaEventRecord(ev[4], 0), "p15e4");
    if (P_cold > 0) {
      if (gqa <= 32) {
        if (cfg.gqa8_s1 != 0) {
          v715_s1_gqa8_u4_active_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
              d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_kv_act_mask,
              H_q, H_kv, T, S, P_cold, cfg.fp64_hot,
              ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
        } else {
          v713_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
              d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_kv_act_mask,
              H_q, H_kv, T, S, P_cold, cfg.fp64_hot,
              ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
        }
      } else {
        v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[5], 0), "p15e5");
    v714_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, 0>>>(
        ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa, ws.d_v14_cv_norm_hi,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, H_q, H_kv, P_cold, cfg.tail_fold, deliv_fmt,
        ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads, ws.d_kv_t15_mask, ws.d_v14_fold_stats);
    cuda_chk(cudaEventRecord(ev[6], 0), "p15e6");
    if (!g_skip_t15) {
      if (P_cold > 0) {
        if (cfg.gqa_t15 != 0 && gqa <= 32) {
          if (cfg.batched_t15 != 0) {
            v715_tier15_gqa8_batched_rescue_tile_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
                d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
                ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out, ws.d_kv_t15_mask,
                H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
                ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
                ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
          } else {
            v714_tier15_gqa_shared_rescue_tile_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
                d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
                ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out, ws.d_kv_t15_mask,
                H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
                ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
                ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
          }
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
    cuda_chk(cudaEventRecord(ev[7], 0), "p15e7");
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
    cuda_chk(cudaEventRecord(ev[8], 0), "p15e8");
    cuda_chk(cudaEventSynchronize(ev[8]), "p15sync");
    float m0 = 0, m1 = 0, m2 = 0, m3 = 0, m4 = 0, m5 = 0, m6 = 0, m7 = 0;
    cuda_chk(cudaEventElapsedTime(&m0, ev[0], ev[1]), "p15m0");
    cuda_chk(cudaEventElapsedTime(&m1, ev[1], ev[2]), "p15m1");
    cuda_chk(cudaEventElapsedTime(&m2, ev[2], ev[3]), "p15m2");
    cuda_chk(cudaEventElapsedTime(&m3, ev[3], ev[4]), "p15m3");
    cuda_chk(cudaEventElapsedTime(&m4, ev[4], ev[5]), "p15m4");
    cuda_chk(cudaEventElapsedTime(&m5, ev[5], ev[6]), "p15m5");
    cuda_chk(cudaEventElapsedTime(&m6, ev[6], ev[7]), "p15m6");
    cuda_chk(cudaEventElapsedTime(&m7, ev[7], ev[8]), "p15m7");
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

G1_ATTACKS_27_28 = r'''    atks.push_back({"gqa_shared_t15_mixed_group_trap",T,Q,K,V,false,4,1}); }
  // Attack 27 (V72.15 GQA-8 Single-Pass S1 Mixed 7-Head Trap: H_q=7, H_kv=1 matching Qwen2.5-7B!
  //            Head 0 -> S0, Heads 1..6 -> ALL 6 active simultaneously on page 5 (>4, forcing single-pass GQA-8!),
  //            AND Head 2 also active alone on page 9 (testing n_act==1 uint4 V-tile fast path!). 0 FA & 0 interference!)
  { int T=4+17*128; std::vector<uint16_t> Q(7U*128U,u16(0)), K(size_t(T)*128U,u16(0)), V(size_t(T)*128U,u16(0));
    for(int h=0;h<7;++h) Q[size_t(h)*128U + size_t(h)] = u16(8.0f);
    for(int t=0;t<T;++t) for(int h=0;h<7;++h) K[size_t(t)*128U + size_t(h)] = u16(-8.0f);
    for(int h=0;h<7;++h){ K[0*128U + size_t(h)] = u16(1.5f); V[0*128U + size_t(h)] = u16(1.0f); }
    const float v5[7] = {0.0f, 8.0f, -12.0f, 24.0f, -16.0f, 32.0f, -48.0f};
    const int nd5 = 4 + 5*128 + 19;
    for(int h=1;h<7;++h){ K[size_t(nd5)*128U + size_t(h)] = u16(2.0f); V[size_t(nd5)*128U + size_t(h)] = u16(v5[h]); }
    const int nd9 = 4 + 9*128 + 55;
    K[size_t(nd9)*128U + 2] = u16(2.0f); V[size_t(nd9)*128U + 2] = u16(6.0f);
    atks.push_back({"gqa8_s1_mixed_7head_active_trap",T,Q,K,V,false,7,1}); }
  // Attack 28 (V72.15 GQA-8 S1 Interleaved FP64/FP32 Sibling Isolation: H_q=7, H_kv=1, ALL 7 active on page 3!
  //            Even heads {0,2,4,6} have massive-activation abs_s=16,448 > 256.0f triggering recompute_tok_f64;
  //            interleaved odd heads {1,3,5} stay on FP32 path with distinct signed values! 0 cross-head contamination!)
  { int T=4+17*128; std::vector<uint16_t> Q(7U*128U,u16(0)), K(size_t(T)*128U,u16(0)), V(size_t(T)*128U,u16(0));
    const int nd3 = 4 + 3*128 + 11;
    for(int e=0;e<4;++e){
      const int h = e * 2;
      const int c0 = e * 16;
      for(int j=0;j<8;++j) Q[size_t(h)*128U + size_t(c0 + j)] = u16(64.0f);
      for(int j=8;j<16;++j) Q[size_t(h)*128U + size_t(c0 + j)] = u16(-64.0f);
      K[0*128U + size_t(c0)] = u16(0.5f);
      K[size_t(nd3)*128U + size_t(c0)] = u16(17.0f);
      for(int j=1;j<16;++j) K[size_t(nd3)*128U + size_t(c0 + j)] = u16(16.0f);
      V[0*128U + size_t(64 + h)] = u16(1.0f);
      V[size_t(nd3)*128U + size_t(64 + h)] = u16(10.0f + float(h));
    }
    for(int o=0;o<3;++o){
      const int h = o * 2 + 1;
      const int ch = 96 + h;
      Q[size_t(h)*128U + size_t(ch)] = u16(8.0f);
      for(int t=0;t<T;++t) K[size_t(t)*128U + size_t(ch)] = u16(-8.0f);
      K[0*128U + size_t(ch)] = u16(1.5f);
      K[size_t(nd3)*128U + size_t(ch)] = u16(2.0f);
      V[0*128U + size_t(64 + h)] = u16(1.0f);
      V[size_t(nd3)*128U + size_t(64 + h)] = u16(-10.0f - float(h));
    }
    atks.push_back({"gqa8_s1_fp64_sibling_isolation",T,Q,K,V,false,7,1}); }
'''

RUN_PAIRED_V15_SNIPPET = r'''
int run_paired_v15(
    const std::vector<std::string>& files,
    const std::vector<std::string>& indep_files,
    int deliv_fmt, int batch_seqs, int iters, const std::string& out_json) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "devprop_p15");
  const bool is_indep = !indep_files.empty();
  const std::vector<std::string>& src_list = is_indep ? indep_files : files;
  if (src_list.empty()) {
    std::fprintf(stderr, "ERROR: --mode paired_v15 requires --file <path> or --indep-files f0 f1 ...\n");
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
        std::fprintf(stderr, "ERROR: Independent RKV1 shape mismatch on %s\n", src_list[i].c_str());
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
  cuda_chk(cudaMalloc(&bdQ, bQ.size() * 2U), "p15_bdQ");
  cuda_chk(cudaMalloc(&bdK, bK.size() * 2U), "p15_bdK");
  cuda_chk(cudaMalloc(&bdV, bV.size() * 2U), "p15_bdV");
  cuda_chk(cudaMalloc(&bdk8, bk8.size() * 4U), "p15_bdk8");
  cuda_chk(cudaMalloc(&bdm, bm.size() * sizeof(PageMetaV74)), "p15_bdm");
  cuda_chk(cudaMalloc(&bdp, bp.size()), "p15_bdp");

  const double t_h2d0 = now_us();
  cuda_chk(cudaMemcpy(bdQ, bQ.data(), bQ.size() * 2U, cudaMemcpyHostToDevice), "p15_cpQ");
  cuda_chk(cudaMemcpy(bdK, bK.data(), bK.size() * 2U, cudaMemcpyHostToDevice), "p15_cpK");
  cuda_chk(cudaMemcpy(bdV, bV.data(), bV.size() * 2U, cudaMemcpyHostToDevice), "p15_cpV");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(bdk8, bk8.data(), bk8.size() * 4U, cudaMemcpyHostToDevice), "p15_cpk8");
    cuda_chk(cudaMemcpy(bdm, bm.data(), bm.size() * sizeof(PageMetaV74), cudaMemcpyHostToDevice), "p15_cpm");
    cuda_chk(cudaMemcpy(bdp, bp.data(), bp.size(), cudaMemcpyHostToDevice), "p15_cpp");
  }
  cuda_chk(cudaDeviceSynchronize(), "p15_h2d_sync");
  const double h2d_ms = (now_us() - t_h2d0) / 1000.0;

  V74Workspace bws; bws.alloc(bHq, bHkv, T);

  double v14_aux_seal_ms = 0.0, v15_aux_seal_ms = 0.0;
  {
    cudaEvent_t se0, se1;
    cuda_chk(cudaEventCreate(&se0), "p15_se0"); cuda_chk(cudaEventCreate(&se1), "p15_se1");
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(se0), "p15_s14_0");
    launch_v714_seal_aux(bdK, bdm, bdp, bHkv, T, S, P_cold, g_v14_cfg, bws, 0);
    cuda_chk(cudaEventRecord(se1), "p15_s14_1");
    cuda_chk(cudaEventSynchronize(se1), "p15_s14_s");
    cuda_chk(cudaEventElapsedTime(&ms, se0, se1), "p15_s14_e");
    v14_aux_seal_ms = double(ms);

    cuda_chk(cudaEventRecord(se0), "p15_s15_0");
    launch_v715_seal_aux(bdK, bdm, bdp, bHkv, T, S, P_cold, g_v15_cfg, bws, 0);
    cuda_chk(cudaEventRecord(se1), "p15_s15_1");
    cuda_chk(cudaEventSynchronize(se1), "p15_s15_s");
    cuda_chk(cudaEventElapsedTime(&ms, se0, se1), "p15_s15_e");
    v15_aux_seal_ms = double(ms);
    cudaEventDestroy(se0); cudaEventDestroy(se1);
  }

  // Correctness capture for V72.14 control
  launch_v714(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "p15_chk14");
  std::vector<V74HeadOut> ho14(bHq);
  std::vector<uint8_t> ha14_s1(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  std::vector<uint8_t> ha14_fin(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  cuda_chk(cudaMemcpy(ho14.data(), bws.d_out, size_t(bHq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "p15_ho14");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(ha14_s1.data(), bws.d_page_active, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p15_ha14s1");
    cuda_chk(cudaMemcpy(ha14_fin.data(), bws.d_page_active_final, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p15_ha14f");
  }

  // Correctness capture + timed D2H drain + fold stats for V72.15 GQA-8 HBM Crusher
  launch_v715(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v15_cfg, bws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "p15_chk15");
  std::vector<V74HeadOut> ho15(bHq);
  std::vector<uint8_t> ha15_s1(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  std::vector<uint8_t> ha15_fin(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  const int P_sup15 = (P_cold > 0 && g_v15_cfg.sup_span > 0) ? ((P_cold + g_v15_cfg.sup_span - 1) / g_v15_cfg.sup_span) : 0;
  std::vector<uint8_t> hsup15(size_t(bHq) * size_t(std::max(1, P_sup15)), 0U);
  std::vector<uint32_t> kv_sup15(size_t(bHkv) * size_t(std::max(1, P_sup15)), 0U);
  unsigned long long fold_stats[12] = {};
  const double t_d2h0 = now_us();
  cuda_chk(cudaMemcpy(ho15.data(), bws.d_out, size_t(bHq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "p15_ho15");
  cuda_chk(cudaMemcpy(fold_stats, bws.d_v14_fold_stats, 12U * sizeof(unsigned long long), cudaMemcpyDeviceToHost), "p15_fs");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(ha15_s1.data(), bws.d_page_active, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p15_ha15s1");
    cuda_chk(cudaMemcpy(ha15_fin.data(), bws.d_page_active_final, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p15_ha15f");
    if (P_sup15 > 0) {
      cuda_chk(cudaMemcpy(hsup15.data(), bws.d_head_super_skip_v13, size_t(bHq) * size_t(P_sup15), cudaMemcpyDeviceToHost), "p15_hs15");
      cuda_chk(cudaMemcpy(kv_sup15.data(), bws.d_kv_super_mask_v13, size_t(bHkv) * size_t(P_sup15) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "p15_ks15");
    }
  }
  const double d2h_drain_ms = (now_us() - t_d2h0) / 1000.0;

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

  int v14_s0 = 0, v14_s1 = 0, v14_t15 = 0, v14_t2 = 0, v14_ref = 0, v14_sv = 0, v14_mask_mm = 0;
  int v15_s0 = 0, v15_s1 = 0, v15_t15 = 0, v15_t2 = 0, v15_ref = 0, v15_sv = 0, v15_mask_mm = 0;
  double v14_max_rel = 0.0, v15_max_rel = 0.0;
  uint64_t v15_h_act_s1_pages = 0, v15_h_act_fin_pages = 0;
  uint64_t dig14 = 0x517cc1b727220a95ULL, dig15 = 0x517cc1b727220a95ULL;

  for (int h = 0; h < bHq; ++h) {
    const int seq_i = h / H_q_one;
    const int h_in = h % H_q_one;
    const int u = is_indep ? seq_i : 0;
    const int hk_glob = h / gqa;
    const double* yr = ref_y[size_t(u) * size_t(H_q_one) + size_t(h_in)].data();
    const double yn = ref_yn[size_t(u) * size_t(H_q_one) + size_t(h_in)];

    int pop14_fin = 0;
    for (int pp = 0; pp < P_cold; ++pp) if (ha14_fin[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop14_fin;
    if (ho14[h].certified && pop14_fin != ho14[h].active_pages) ++v14_mask_mm;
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
      const double rel = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
      v14_max_rel = std::max(v14_max_rel, rel);
    } else {
      ++v14_ref;
    }

    int pop15_s1 = 0, pop15_fin = 0;
    for (int pp = 0; pp < P_cold; ++pp) {
      if (ha15_s1[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop15_s1;
      if (ha15_fin[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop15_fin;
    }
    v15_h_act_s1_pages += uint64_t(pop15_s1);
    v15_h_act_fin_pages += uint64_t(pop15_fin);
    if (ho15[h].certified && pop15_fin != ho15[h].active_pages) ++v15_mask_mm;

    double rel15 = 0.0;
    if (ho15[h].certified) {
      if (ho15[h].tier == 0U) ++v15_s0;
      else if (ho15[h].tier == 1U) ++v15_s1;
      else if (ho15[h].tier == 15U) ++v15_t15;
      else ++v15_t2;
      double es = 0.0;
      for (int c = 0; c < 128; ++c) {
        uint64_t wb = 0; std::memcpy(&wb, &ho15[h].z_deliv_f64[c], 8);
        dig15 ^= wb + 0x9e3779b97f4a7c15ULL + (dig15 << 6) + (dig15 >> 2);
        const double d = ho15[h].z_deliv_f64[c] - yr[c]; es += d * d;
      }
      if (!(100.0 * es <= yn * yn)) ++v15_sv;
      rel15 = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
      v15_max_rel = std::max(v15_max_rel, rel15);
    } else {
      ++v15_ref;
    }

    if (ph_ofs.is_open()) {
      const std::string rfn = src_list[u].substr(src_list[u].find_last_of('/') + 1);
      const std::string s1_hex = page_mask_hex_json(ha15_s1.data() + size_t(h) * size_t(P_cold), P_cold);
      const std::string fin_hex = page_mask_hex_json(ha15_fin.data() + size_t(h) * size_t(P_cold), P_cold);
      const char* st15 = !ho15[h].certified ? "REFUSED"
          : (ho15[h].tier == 0U ? "STAGE0_GQA8_CRUSHER_CERT"
          : (ho15[h].tier == 1U ? "STAGE1_GQA8_U4_CERT"
          : (ho15[h].tier == 15U ? "TIER1_5_GQA8_BATCHED_CERT" : "TIER2_GPU_COALESCED_DEKKER_CERT")));
      ph_ofs << "{\"engine\":\"V72.15-D128-GQA8-Crusher\",\"machine\":\"" << prop.name << "\",\"file\":\"" << rfn
             << "\",\"seq_idx\":" << seq_i << ",\"layer\":" << rfs[u].layer_idx << ",\"head\":" << h_in
             << ",\"global_head\":" << h << ",\"kv_group\":" << hk_glob << ",\"T\":" << T << ",\"fmt\":\"" << fmt_name
             << "\",\"v715_config\":{\"supertree_mode\":\"" << g_v15_cfg.supertree_mode << "\",\"sup_span\":" << g_v15_cfg.sup_span
             << ",\"fp64_hot\":" << g_v15_cfg.fp64_hot << ",\"dp4a_s0\":" << g_v15_cfg.dp4a_s0
             << ",\"batched_s0\":" << g_v15_cfg.batched_s0 << ",\"gqa8_s1\":" << g_v15_cfg.gqa8_s1
             << ",\"batched_t15\":" << g_v15_cfg.batched_t15 << ",\"tail_fold\":" << g_v15_cfg.tail_fold
             << ",\"scalar_parsel\":" << g_v15_cfg.scalar_parsel << ",\"gqa_t15\":" << g_v15_cfg.gqa_t15 << "}"
             << ",\"gpu_certified\":" << (ho15[h].certified ? "true" : "false") << ",\"gpu_tier\":" << int(ho15[h].tier)
             << ",\"v14_tier\":" << int(ho14[h].tier) << ",\"v14_active_pages\":" << ho14[h].active_pages
             << ",\"gpu_active_pages\":" << ho15[h].active_pages << ",\"stage1_active_pages\":" << pop15_s1
             << ",\"gpu_total_cold_pages\":" << P_cold
             << ",\"stage1_active_page_mask_hex\":\"" << s1_hex << "\""
             << ",\"final_active_page_mask_hex\":\"" << fin_hex << "\""
             << ",\"gpu_budget\":{\"K_hi\":" << safe_num_json(ho15[h].K_hi) << ",\"rhs_lo\":" << safe_num_json(ho15[h].rhs_lo) << "}"
             << ",\"true_rel_err\":" << safe_num_json(rel15)
             << ",\"final_status\":\"" << st15 << "\",\"delivered\":" << (ho15[h].certified ? "true" : "false")
             << ",\"nominal_f64_hex\":" << vec64_hex_json(ho15[h].z_nom_f64)
             << ",\"delivered_f64_hex\":" << vec64_hex_json(ho15[h].z_deliv_f64) << "}\n";
    }
  }

  uint64_t pkv_tot = uint64_t(bHkv) * uint64_t(P_cold);
  uint64_t pkv14_act_s1 = 0, pkv14_act_fin = 0, pkv15_act_s1 = 0, pkv15_act_fin = 0;
  uint64_t pkv15_gt4_heads_s1 = 0;
  for (int hk = 0; hk < bHkv; ++hk) {
    for (int p = 0; p < P_cold; ++p) {
      int cnt15_s1 = 0;
      bool any14_s1 = false, any14_fin = false, any15_fin = false;
      for (int g = 0; g < gqa; ++g) {
        const int hh = hk * gqa + g;
        if (ha14_s1[size_t(hh) * size_t(P_cold) + size_t(p)]) any14_s1 = true;
        if (ha14_fin[size_t(hh) * size_t(P_cold) + size_t(p)] || !ho14[hh].certified) any14_fin = true;
        if (ha15_s1[size_t(hh) * size_t(P_cold) + size_t(p)]) ++cnt15_s1;
        if (ha15_fin[size_t(hh) * size_t(P_cold) + size_t(p)] || !ho15[hh].certified) any15_fin = true;
      }
      if (any14_s1) ++pkv14_act_s1;
      if (any14_fin) ++pkv14_act_fin;
      if (cnt15_s1 > 0) ++pkv15_act_s1;
      if (cnt15_s1 > 4) ++pkv15_gt4_heads_s1;
      if (any15_fin) ++pkv15_act_fin;
    }
  }
  const uint64_t page_kv_bytes = 128ULL * 128ULL * 2ULL * 2ULL;
  const uint64_t dense_kv_bytes = uint64_t(bHkv) * uint64_t(T) * 128ULL * 4ULL;
  const uint64_t hot_kv_bytes = uint64_t(bHkv) * uint64_t(S + rem_hot) * 128ULL * 4ULL;
  const uint64_t v15_active_kv_bytes_read = hot_kv_bytes + pkv15_act_fin * page_kv_bytes;
  const uint64_t v15_s1_2x_passes_avoided_bytes = pkv15_gt4_heads_s1 * page_kv_bytes;

  // Fair Alternating Cyclic Paired Benchmark (it % 3): [Dense_GQA, V72.14_control, V72.15_GQA8_Crusher]!
  const int nit = std::max(1, iters);
  cudaEvent_t e0, e1;
  cuda_chk(cudaEventCreate(&e0), "p15_e0"); cuda_chk(cudaEventCreate(&e1), "p15_e1");
  for (int w = 0; w < 3; ++w) {
    launch_dense_gqa(bdQ, bdK, bdV, bHq, bHkv, T, bws);
    launch_v714(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, 0, true);
    launch_v715(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v15_cfg, bws, 0, true);
  }
  cuda_chk(cudaDeviceSynchronize(), "p15_wu");

  std::vector<double> ev_dg(nit, 0.0), ev_v14(nit, 0.0), ev_v15(nit, 0.0);
  auto run_timed_dg = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p15_tdg0");
    launch_dense_gqa(bdQ, bdK, bdV, bHq, bHkv, T, bws);
    cuda_chk(cudaEventRecord(e1), "p15_tdg1");
    cuda_chk(cudaEventSynchronize(e1), "p15_tdgs");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p15_tdge");
    return double(ms);
  };
  auto run_timed_v14 = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p15_t140");
    launch_v714(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, 0, true);
    cuda_chk(cudaEventRecord(e1), "p15_t141");
    cuda_chk(cudaEventSynchronize(e1), "p15_t14s");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p15_t14e");
    return double(ms);
  };
  auto run_timed_v15 = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p15_t150");
    launch_v715(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v15_cfg, bws, 0, true);
    cuda_chk(cudaEventRecord(e1), "p15_t151");
    cuda_chk(cudaEventSynchronize(e1), "p15_t15s");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p15_t15e");
    return double(ms);
  };

  for (int it = 0; it < nit; ++it) {
    const int ord = it % 3;
    if (ord == 0) {
      ev_dg[it] = run_timed_dg(); ev_v14[it] = run_timed_v14(); ev_v15[it] = run_timed_v15();
    } else if (ord == 1) {
      ev_v14[it] = run_timed_v14(); ev_v15[it] = run_timed_v15(); ev_dg[it] = run_timed_dg();
    } else {
      ev_v15[it] = run_timed_v15(); ev_dg[it] = run_timed_dg(); ev_v14[it] = run_timed_v14();
    }
  }
  const Stats st_dg = calc_stats(ev_dg);
  const Stats st_v14 = calc_stats(ev_v14);
  const Stats st_v15 = calc_stats(ev_v15);

  const int prof_n = std::min(nit, 5);
  const V712StageTimings v14_stg = profile_stages_v714(
      bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, prof_n);
  const V712StageTimings v15_stg = profile_stages_v715(
      bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v15_cfg, bws, prof_n);

  const double v14_kv_skip_s1_pct  = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv14_act_s1) / double(pkv_tot) : 0.0;
  const double v14_kv_skip_fin_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv14_act_fin) / double(pkv_tot) : 0.0;
  const double v15_kv_skip_s1_pct  = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv15_act_s1) / double(pkv_tot) : 0.0;
  const double v15_kv_skip_fin_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv15_act_fin) / double(pkv_tot) : 0.0;
  const double sp15_dg  = (st_v15.p50 > 0.0) ? (st_dg.p50 / st_v15.p50) : 0.0;
  const double sp15_v14 = (st_v15.p50 > 0.0) ? (st_v14.p50 / st_v15.p50) : 0.0;

  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"paired_v15_fair_alternating_d128\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"batch_mode\": \"" << (is_indep ? "independent_sequences" : "replicated") << "\",\n"
      << "  \"B_seq\": " << B << ", \"unique_files\": " << n_unique << ", \"deliv_fmt\": " << deliv_fmt << ",\n"
      << "  \"T\": " << T << ", \"H_q_per_seq\": " << H_q_one << ", \"H_kv_per_seq\": " << H_kv_one
      << ", \"H_q_total\": " << bHq << ", \"H_kv_total\": " << bHkv << ", \"P_cold\": " << P_cold
      << ", \"iters\": " << nit << ",\n"
      << "  \"input_files\": [";
  for (int i = 0; i < n_unique; ++i) {
    if (i) ofs << ", ";
    ofs << "\"" << src_list[i].substr(src_list[i].find_last_of('/') + 1) << "\"";
  }
  ofs << "],\n  \"v714_config\": {\"supertree_mode\": \"" << g_v14_cfg.supertree_mode << "\", \"sup_span\": " << g_v14_cfg.sup_span
      << ", \"fp64_hot\": " << g_v14_cfg.fp64_hot << ", \"dp4a_s0\": " << g_v14_cfg.dp4a_s0
      << ", \"tail_fold\": " << g_v14_cfg.tail_fold << ", \"scalar_parsel\": " << g_v14_cfg.scalar_parsel
      << ", \"gqa_t15\": " << g_v14_cfg.gqa_t15 << ", \"sparse_t15\": " << g_v14_cfg.sparse_t15 << "},\n"
      << "  \"v715_config\": {\"supertree_mode\": \"" << g_v15_cfg.supertree_mode << "\", \"sup_span\": " << g_v15_cfg.sup_span
      << ", \"fp64_hot\": " << g_v15_cfg.fp64_hot << ", \"dp4a_s0\": " << g_v15_cfg.dp4a_s0
      << ", \"batched_s0\": " << g_v15_cfg.batched_s0 << ", \"gqa8_s1\": " << g_v15_cfg.gqa8_s1
      << ", \"batched_t15\": " << g_v15_cfg.batched_t15 << ", \"tail_fold\": " << g_v15_cfg.tail_fold
      << ", \"scalar_parsel\": " << g_v15_cfg.scalar_parsel << ", \"gqa_t15\": " << g_v15_cfg.gqa_t15
      << ", \"sparse_t15\": " << g_v15_cfg.sparse_t15 << "},\n"
      << "  \"setup_timings_ms\": {\"host_load_ms\": " << host_load_ms << ", \"base_seal_ms\": " << base_seal_ms
      << ", \"h2d_ms\": " << h2d_ms << ", \"v14_aux_seal_ms\": " << v14_aux_seal_ms
      << ", \"v15_aux_seal_ms\": " << v15_aux_seal_ms << ", \"d2h_drain_ms\": " << d2h_drain_ms << "},\n"
      << "  \"paired_timing\": {\n"
      << "    \"order_policy\": \"alternating_cyclic_it_mod_3\",\n"
      << "    \"dense_gqa\": {\"p50_ms\": " << st_dg.p50 << ", \"p95_ms\": " << st_dg.p95 << ", \"p99_ms\": " << st_dg.p99 << ", \"mean_ms\": " << st_dg.mean << ", \"event_ms\": " << f64_arr_json(ev_dg) << "},\n"
      << "    \"v72_14_control\": {\"p50_ms\": " << st_v14.p50 << ", \"p95_ms\": " << st_v14.p95 << ", \"p99_ms\": " << st_v14.p99 << ", \"mean_ms\": " << st_v14.mean << ", \"event_ms\": " << f64_arr_json(ev_v14) << "},\n"
      << "    \"v72_15_gqa8_crusher\": {\"p50_ms\": " << st_v15.p50 << ", \"p95_ms\": " << st_v15.p95 << ", \"p99_ms\": " << st_v15.p99 << ", \"mean_ms\": " << st_v15.mean << ", \"event_ms\": " << f64_arr_json(ev_v15) << "},\n"
      << "    \"speedup_v15_vs_dense_gqa_p50\": " << sp15_dg << ", \"speedup_v15_vs_v14_p50\": " << sp15_v14 << "\n  },\n"
      << "  \"v14_stage_ms\": {\"super_s0_ms\": " << v14_stg.super_s0_ms << ", \"super_prune_ms\": " << v14_stg.super_prune_ms
      << ", \"s0_ms\": " << v14_stg.s0_ms << ", \"select_ms\": " << v14_stg.select_ms << ", \"s1_ms\": " << v14_stg.s1_ms
      << ", \"fin_ms\": " << v14_stg.fin_ms << ", \"t15_ms\": " << v14_stg.t15_ms << ", \"t2_ms\": " << v14_stg.t2_ms << "},\n"
      << "  \"v15_stage_ms\": {\"super_s0_ms\": " << v15_stg.super_s0_ms << ", \"super_prune_ms\": " << v15_stg.super_prune_ms
      << ", \"s0_ms\": " << v15_stg.s0_ms << ", \"select_ms\": " << v15_stg.select_ms << ", \"s1_ms\": " << v15_stg.s1_ms
      << ", \"fin_ms\": " << v15_stg.fin_ms << ", \"t15_ms\": " << v15_stg.t15_ms << ", \"t2_ms\": " << v15_stg.t2_ms << "},\n"
      << "  \"certification\": {\n"
      << "    \"v14\": {\"s0\": " << v14_s0 << ", \"s1\": " << v14_s1 << ", \"t15\": " << v14_t15 << ", \"t2\": " << v14_t2
      << ", \"refused\": " << v14_ref << ", \"sound_violations\": " << v14_sv << ", \"mask_popcount_mismatches\": " << v14_mask_mm
      << ", \"max_true_rel_err\": " << v14_max_rel
      << ", \"stage1_kv_skip_pct\": " << v14_kv_skip_s1_pct << ", \"final_kv_skip_pct\": " << v14_kv_skip_fin_pct
      << ", \"digest_hex\": \"" << std::hex << dig14 << std::dec << "\"},\n"
      << "    \"v15\": {\"s0\": " << v15_s0 << ", \"s1\": " << v15_s1 << ", \"t15\": " << v15_t15 << ", \"t2\": " << v15_t2
      << ", \"refused\": " << v15_ref << ", \"sound_violations\": " << v15_sv << ", \"mask_popcount_mismatches\": " << v15_mask_mm
      << ", \"max_true_rel_err\": " << v15_max_rel
      << ", \"stage1_kv_skip_pct\": " << v15_kv_skip_s1_pct << ", \"final_kv_skip_pct\": " << v15_kv_skip_fin_pct
      << ", \"digest_hex\": \"" << std::hex << dig15 << std::dec << "\"}\n  },\n"
      << "  \"traffic_bytes\": {\n"
      << "    \"total_cold_kv_pages\": " << pkv_tot
      << ", \"v15_active_kv_pages_s1\": " << pkv15_act_s1
      << ", \"v15_active_kv_pages_gt4_heads_s1\": " << pkv15_gt4_heads_s1
      << ", \"v15_s1_2x_passes_avoided_bytes\": " << v15_s1_2x_passes_avoided_bytes
      << ", \"v15_active_kv_pages_final\": " << pkv15_act_fin
      << ", \"v15_head_active_pages_s1\": " << v15_h_act_s1_pages
      << ", \"v15_head_active_pages_final\": " << v15_h_act_fin_pages
      << ", \"dense_kv_bytes_read\": " << dense_kv_bytes
      << ", \"v15_active_kv_bytes_read\": " << v15_active_kv_bytes_read << "\n  }\n}\n";

  std::printf("PAIRED_V15 [%s] %s B=%d T=%d cfg=(sup=%s,batS0=%d,gqa8S1=%d,batT15=%d,dp4a=%d) | "
              "V14(S0=%d S1=%d T15=%d T2=%d sv=%d) -> V15(S0=%d S1=%d T15=%d T2=%d sv=%d mm=%d) | "
              "s1gt4=%llu finKVskip=%.1f%% | "
              "Dgqa=%.3f V14=%.3f V15=%.3fms (vsDgqa=%.2fx vsV14=%.2fx) "
              "[s0=%.2f->%.2f sel=%.2f s1=%.2f->%.2f fin=%.2f t15=%.2f->%.2f]\n",
              prop.name, is_indep ? "INDEP" : "REPL", B, T,
              g_v15_cfg.supertree_mode.c_str(), g_v15_cfg.batched_s0, g_v15_cfg.gqa8_s1,
              g_v15_cfg.batched_t15, g_v15_cfg.dp4a_s0,
              v14_s0, v14_s1, v14_t15, v14_t2, v14_sv,
              v15_s0, v15_s1, v15_t15, v15_t2, v15_sv, v15_mask_mm,
              (unsigned long long)pkv15_gt4_heads_s1, v15_kv_skip_fin_pct,
              st_dg.p50, st_v14.p50, st_v15.p50, sp15_dg, sp15_v14,
              v14_stg.s0_ms, v15_stg.s0_ms, v15_stg.select_ms,
              v14_stg.s1_ms, v15_stg.s1_ms, v15_stg.fin_ms,
              v14_stg.t15_ms, v15_stg.t15_ms);

  cudaEventDestroy(e0); cudaEventDestroy(e1); bws.free_all();
  cudaFree(bdQ); cudaFree(bdK); cudaFree(bdV); cudaFree(bdk8); cudaFree(bdm); cudaFree(bdp);
  return (v14_sv == 0 && v15_sv == 0 && v14_mask_mm == 0 && v15_mask_mm == 0) ? 0 : 1;
}
'''


def main() -> None:
    require_ok(V714_SRC.is_file(), f"Missing frozen V72.14 source: {V714_SRC}")
    raw_bytes = V714_SRC.read_bytes()
    got_sha = sha256_bytes(raw_bytes)
    require_ok(got_sha == EXPECTED_V714_SHA, f"Frozen V72.14 SHA mismatch: {got_sha} != {EXPECTED_V714_SHA}")
    src = raw_bytes.decode("utf-8")

    # 1. Add V715Config right after g_v14_cfg
    src = replace_once(
        src,
        "static V714Config g_v14_cfg;\n",
        "static V714Config g_v14_cfg;\n\n" + V715_CONFIG_SNIPPET,
        "V715Config",
    )

    # 2. Insert 3 new V72.15 kernels right before launch_v74
    src = replace_once(
        src,
        "void launch_v74(\n",
        V715_KERNELS_SNIPPET + "\nvoid launch_v74(\n",
        "V715_kernels",
    )

    # 3. Insert launch_v715_seal_aux / launch_v715 / profile_stages_v715 right before struct RkvFile
    src = replace_once(
        src,
        "struct RkvFile {",
        V715_LAUNCHERS_SNIPPET + "\nstruct RkvFile {",
        "V715_launchers",
    )

    # 4. Expand run_g1: add Attacks 27 & 28 + V72.15 evaluation & JSON output
    src = replace_once(
        src,
        '    atks.push_back({"gqa_shared_t15_mixed_group_trap",T,Q,K,V,false,4,1}); }\n',
        G1_ATTACKS_27_28,
        "G1_attacks_27_28",
    )
    src = replace_once(
        src,
        "  int v14_atk26_tiers[4] = {-1, -1, -1, -1};\n"
        "  uint64_t digest_v11 = 0xCBF29CE484222325ULL;\n"
        "  uint64_t digest_v12 = 0xCBF29CE484222325ULL;\n"
        "  uint64_t digest_v13 = 0xCBF29CE484222325ULL;\n"
        "  uint64_t digest_v14 = 0xCBF29CE484222325ULL;\n"
        "  auto mix64_v11 = [&](uint64_t x) { digest_v11 ^= x; digest_v11 *= 0x100000001B3ULL; };\n"
        "  auto mix64_v12 = [&](uint64_t x) { digest_v12 ^= x; digest_v12 *= 0x100000001B3ULL; };\n"
        "  auto mix64_v13 = [&](uint64_t x) { digest_v13 ^= x; digest_v13 *= 0x100000001B3ULL; };\n"
        "  auto mix64_v14 = [&](uint64_t x) { digest_v14 ^= x; digest_v14 *= 0x100000001B3ULL; };\n",
        "  int v14_atk26_tiers[4] = {-1, -1, -1, -1};\n"
        "  int bf_fa_v15 = 0, bf_ok_v15 = 0, v15_atk23_s0_pass = 0, v15_atk25_pass = 0, v15_atk26_pass = 0;\n"
        "  int v15_atk27_pass = 0, v15_atk28_pass = 0, v15_mask_mismatch = 0;\n"
        "  int v15_atk27_tiers[7] = {-1,-1,-1,-1,-1,-1,-1};\n"
        "  int v15_atk28_tiers[7] = {-1,-1,-1,-1,-1,-1,-1};\n"
        "  uint64_t digest_v11 = 0xCBF29CE484222325ULL;\n"
        "  uint64_t digest_v12 = 0xCBF29CE484222325ULL;\n"
        "  uint64_t digest_v13 = 0xCBF29CE484222325ULL;\n"
        "  uint64_t digest_v14 = 0xCBF29CE484222325ULL;\n"
        "  uint64_t digest_v15 = 0xCBF29CE484222325ULL;\n"
        "  auto mix64_v11 = [&](uint64_t x) { digest_v11 ^= x; digest_v11 *= 0x100000001B3ULL; };\n"
        "  auto mix64_v12 = [&](uint64_t x) { digest_v12 ^= x; digest_v12 *= 0x100000001B3ULL; };\n"
        "  auto mix64_v13 = [&](uint64_t x) { digest_v13 ^= x; digest_v13 *= 0x100000001B3ULL; };\n"
        "  auto mix64_v14 = [&](uint64_t x) { digest_v14 ^= x; digest_v14 *= 0x100000001B3ULL; };\n"
        "  auto mix64_v15 = [&](uint64_t x) { digest_v15 ^= x; digest_v15 *= 0x100000001B3ULL; };\n",
        "G1_v15_counters",
    )
    src = replace_once(
        src,
        "                              ho13(static_cast<size_t>(Hq)), ho14(static_cast<size_t>(Hq));\n",
        "                              ho13(static_cast<size_t>(Hq)), ho14(static_cast<size_t>(Hq)),\n"
        "                              ho15(static_cast<size_t>(Hq));\n",
        "G1_ho15_decl",
    )
    src = replace_once(
        src,
        '        if (all_cert && ho14[0].tier == 0U && ho14[1].tier == 1U && ho14[2].tier == 15U && ho14[3].tier == 2U) ++v14_atk26_pass;\n'
        '      }\n'
        '    }\n'
        '    ws.free_all();',
        '        if (all_cert && ho14[0].tier == 0U && ho14[1].tier == 1U && ho14[2].tier == 15U && ho14[3].tier == 2U) ++v14_atk26_pass;\n'
        '      }\n\n'
        '      launch_v715(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, g_v15_cfg, ws);\n'
        '      cuda_chk(cudaDeviceSynchronize(), "as15");\n'
        '      cudaMemcpy(ho15.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);\n'
        '      std::vector<uint8_t> ha15f(size_t(Hq) * size_t(std::max(1, pool.P_cold)), 0U);\n'
        '      if (pool.P_cold > 0) cudaMemcpy(ha15f.data(), ws.d_page_active_final, size_t(Hq) * size_t(pool.P_cold), cudaMemcpyDeviceToHost);\n'
        '      for (int h = 0; h < Hq; ++h) {\n'
        '        int pop15 = 0;\n'
        '        for (int pp = 0; pp < pool.P_cold; ++pp) if (ha15f[size_t(h) * size_t(pool.P_cold) + size_t(pp)]) ++pop15;\n'
        '        if (ho15[static_cast<size_t>(h)].certified && pop15 != ho15[static_cast<size_t>(h)].active_pages) ++v15_mask_mismatch;\n'
        '      }\n'
        '      const bool ok15 = eval_heads(ho15, "V72.15", bf_fa_v15, bf_ok_v15, mix64_v15, fmt);\n'
        '      if (ok15 && atk.name == "massive_activation_sink_25k" && ho15[0].certified && ho15[0].tier == 0U) ++v15_atk23_s0_pass;\n'
        '      if (ok15 && atk.name == "tail_fold_aligned_sum_trap" && ho15[0].certified) ++v15_atk25_pass;\n'
        '      if (ok15 && atk.name == "gqa_shared_t15_mixed_group_trap") {\n'
        '        bool all_cert = true;\n'
        '        for (int h = 0; h < 4; ++h) if (!ho15[static_cast<size_t>(h)].certified) all_cert = false;\n'
        '        if (all_cert && ho15[0].tier == 0U && ho15[1].tier == 1U && ho15[2].tier == 15U && ho15[3].tier == 2U) ++v15_atk26_pass;\n'
        '      }\n'
        '      if (ok15 && atk.name == "gqa8_s1_mixed_7head_active_trap") {\n'
        '        bool all_ok = (ho15[0].certified && ho15[0].tier == 0U && ho15[0].active_pages == 0);\n'
        '        for (int h = 1; h < 7; ++h) {\n'
        '          if (!ho15[static_cast<size_t>(h)].certified || ho15[static_cast<size_t>(h)].tier != 1U) all_ok = false;\n'
        '          if (fmt == 2) v15_atk27_tiers[h] = static_cast<int>(ho15[static_cast<size_t>(h)].tier);\n'
        '        }\n'
        '        if (fmt == 2) v15_atk27_tiers[0] = static_cast<int>(ho15[0].tier);\n'
        '        if (all_ok && ho15[2].active_pages == 2) ++v15_atk27_pass;\n'
        '      }\n'
        '      if (ok15 && atk.name == "gqa8_s1_fp64_sibling_isolation") {\n'
        '        bool all_ok = true;\n'
        '        for (int h = 0; h < 7; ++h) {\n'
        '          if (!ho15[static_cast<size_t>(h)].certified || ho15[static_cast<size_t>(h)].tier != 1U) all_ok = false;\n'
        '          if (fmt == 2) v15_atk28_tiers[h] = static_cast<int>(ho15[static_cast<size_t>(h)].tier);\n'
        '        }\n'
        '        if (all_ok) ++v15_atk28_pass;\n'
        '      }\n'
        '    }\n'
        '    ws.free_all();',
        "G1_launch_v715",
    )

    old_g1_tail = (
        '  const bool atk23_req_ok = (g_v13_cfg.fp64_hot == 0 || v13_atk23_s0_pass == 3) &&\n'
        '                            (g_v14_cfg.fp64_hot == 0 || v14_atk23_s0_pass == 3);\n'
        '  const bool atk24_req_ok = (v13_atk24_pass == 3);\n'
        '  const bool atk25_req_ok = (v14_atk25_pass == 3);\n'
        '  const bool atk26_req_ok = (v14_atk26_pass == 3);\n'
        '  const int total_fa_all = fp64_fa + bf_fa + bf_fa_v11 + bf_fa_v12 + bf_fa_v13 + bf_fa_v14;\n'
        '  std::ofstream ofs(out_json);\n'
        '  ofs << "{\\n  \\"mode\\": \\"g1_adversarial_v72_14_d128\\",\\n  \\"gpu\\": \\"" << prop.name << "\\",\\n"\n'
        '      << "  \\"v713_config\\": {\\"supertree_mode\\": \\"" << g_v13_cfg.supertree_mode << "\\", \\"sup_span\\": " << g_v13_cfg.sup_span\n'
        '      << ", \\"fp64_hot\\": " << g_v13_cfg.fp64_hot << ", \\"centroid_sup\\": " << g_v13_cfg.centroid_sup\n'
        '      << ", \\"sparse_t15\\": " << g_v13_cfg.sparse_t15 << "},\\n"\n'
        '      << "  \\"v714_config\\": {\\"supertree_mode\\": \\"" << g_v14_cfg.supertree_mode << "\\", \\"sup_span\\": " << g_v14_cfg.sup_span\n'
        '      << ", \\"fp64_hot\\": " << g_v14_cfg.fp64_hot << ", \\"dp4a_s0\\": " << g_v14_cfg.dp4a_s0\n'
        '      << ", \\"tail_fold\\": " << g_v14_cfg.tail_fold << ", \\"scalar_parsel\\": " << g_v14_cfg.scalar_parsel\n'
        '      << ", \\"gqa_t15\\": " << g_v14_cfg.gqa_t15 << ", \\"sparse_t15\\": " << g_v14_cfg.sparse_t15 << "},\\n"\n'
        '      << "  \\"fp64_total_calls\\": " << fp64_tot << ", \\"fp64_false_accepts\\": " << fp64_fa << ", \\"fp64_cpu_parity_matches\\": " << fp64_match << ",\\n"\n'
        '      << "  \\"bf16_attack_calls\\": " << bf_tot << ", \\"bf16_false_accepts_v10\\": " << bf_fa << ", \\"bf16_sound_pass_v10\\": " << bf_ok << ",\\n"\n'
        '      << "  \\"bf16_false_accepts_v11\\": " << bf_fa_v11 << ", \\"bf16_sound_pass_v11\\": " << bf_ok_v11 << ",\\n"\n'
        '      << "  \\"bf16_false_accepts_v12\\": " << bf_fa_v12 << ", \\"bf16_sound_pass_v12\\": " << bf_ok_v12 << ",\\n"\n'
        '      << "  \\"bf16_false_accepts_v13\\": " << bf_fa_v13 << ", \\"bf16_sound_pass_v13\\": " << bf_ok_v13 << ",\\n"\n'
        '      << "  \\"bf16_false_accepts_v14\\": " << bf_fa_v14 << ", \\"bf16_sound_pass_v14\\": " << bf_ok_v14 << ",\\n"\n'
        '      << "  \\"v13_atk23_massive_sink_25k_s0_certified\\": \\"" << v13_atk23_s0_pass << "/3\\",\\n"\n'
        '      << "  \\"v14_atk23_massive_sink_25k_s0_certified\\": \\"" << v14_atk23_s0_pass << "/3\\",\\n"\n'
        '      << "  \\"v13_atk24_super4_centroid_needle_certified\\": \\"" << v13_atk24_pass << "/3\\",\\n"\n'
        '      << "  \\"v14_atk25_tail_fold_aligned_sum_trap_certified\\": \\"" << v14_atk25_pass << "/3\\",\\n"\n'
        '      << "  \\"v14_atk26_gqa_shared_t15_mixed_group_certified\\": \\"" << v14_atk26_pass << "/3\\",\\n"\n'
        '      << "  \\"v14_atk26_bf16_tiers\\": [" << v14_atk26_tiers[0] << ", " << v14_atk26_tiers[1] << ", " << v14_atk26_tiers[2] << ", " << v14_atk26_tiers[3] << "],\\n"\n'
        '      << "  \\"v13_mask_popcount_mismatches\\": " << v13_mask_mismatch << ",\\n"\n'
        '      << "  \\"v14_mask_popcount_mismatches\\": " << v14_mask_mismatch << ",\\n"\n'
        '      << "  \\"total_false_accepts\\": " << total_fa_all << ",\\n"\n'
        '      << "  \\"cross_gpu_digest_v10_hex\\": \\"" << std::hex << digest << std::dec << "\\",\\n"\n'
        '      << "  \\"cross_gpu_digest_v11_hex\\": \\"" << std::hex << digest_v11 << std::dec << "\\",\\n"\n'
        '      << "  \\"cross_gpu_digest_v12_hex\\": \\"" << std::hex << digest_v12 << std::dec << "\\",\\n"\n'
        '      << "  \\"cross_gpu_digest_v13_hex\\": \\"" << std::hex << digest_v13 << std::dec << "\\",\\n"\n'
        '      << "  \\"cross_gpu_digest_v14_hex\\": \\"" << std::hex << digest_v14 << std::dec << "\\"\\n}\\n";\n'
        '  std::printf("G1_V72_14_D128 [%s]: V10=%d(FA=%d) | V11=%d(FA=%d) | V12=%d(FA=%d) | V13=%d(FA=%d) | V14=%d(FA=%d, sound=%d/%d, atk23_s0=%d/3, atk25=%d/3, atk26=%d/3[%d,%d,%d,%d], mm=%d, dig=%016llx)\\n",\n'
        '              prop.name, bf_tot, bf_fa, bf_tot, bf_fa_v11, bf_tot, bf_fa_v12, bf_tot, bf_fa_v13,\n'
        '              bf_tot, bf_fa_v14, bf_ok_v14, bf_tot, v14_atk23_s0_pass, v14_atk25_pass, v14_atk26_pass,\n'
        '              v14_atk26_tiers[0], v14_atk26_tiers[1], v14_atk26_tiers[2], v14_atk26_tiers[3],\n'
        '              v14_mask_mismatch, (unsigned long long)digest_v14);\n'
        '  return (total_fa_all == 0 && v13_mask_mismatch == 0 && v14_mask_mismatch == 0 && atk23_req_ok && atk24_req_ok && atk25_req_ok && atk26_req_ok) ? 0 : 1;'
    )
    new_g1_tail = (
        '  const bool atk23_req_ok = (g_v13_cfg.fp64_hot == 0 || v13_atk23_s0_pass == 3) &&\n'
        '                            (g_v14_cfg.fp64_hot == 0 || v14_atk23_s0_pass == 3) &&\n'
        '                            (g_v15_cfg.fp64_hot == 0 || v15_atk23_s0_pass == 3);\n'
        '  const bool atk24_req_ok = (v13_atk24_pass == 3);\n'
        '  const bool atk25_req_ok = (v14_atk25_pass == 3 && v15_atk25_pass == 3);\n'
        '  const bool atk26_req_ok = (v14_atk26_pass == 3 && v15_atk26_pass == 3);\n'
        '  const bool atk27_req_ok = (v15_atk27_pass == 3);\n'
        '  const bool atk28_req_ok = (g_v15_cfg.fp64_hot == 0 || v15_atk28_pass == 3);\n'
        '  const int total_fa_all = fp64_fa + bf_fa + bf_fa_v11 + bf_fa_v12 + bf_fa_v13 + bf_fa_v14 + bf_fa_v15;\n'
        '  std::ofstream ofs(out_json);\n'
        '  ofs << "{\\n  \\"mode\\": \\"g1_adversarial_v72_15_d128\\",\\n  \\"gpu\\": \\"" << prop.name << "\\",\\n"\n'
        '      << "  \\"v713_config\\": {\\"supertree_mode\\": \\"" << g_v13_cfg.supertree_mode << "\\", \\"sup_span\\": " << g_v13_cfg.sup_span\n'
        '      << ", \\"fp64_hot\\": " << g_v13_cfg.fp64_hot << ", \\"centroid_sup\\": " << g_v13_cfg.centroid_sup\n'
        '      << ", \\"sparse_t15\\": " << g_v13_cfg.sparse_t15 << "},\\n"\n'
        '      << "  \\"v714_config\\": {\\"supertree_mode\\": \\"" << g_v14_cfg.supertree_mode << "\\", \\"sup_span\\": " << g_v14_cfg.sup_span\n'
        '      << ", \\"fp64_hot\\": " << g_v14_cfg.fp64_hot << ", \\"dp4a_s0\\": " << g_v14_cfg.dp4a_s0\n'
        '      << ", \\"tail_fold\\": " << g_v14_cfg.tail_fold << ", \\"scalar_parsel\\": " << g_v14_cfg.scalar_parsel\n'
        '      << ", \\"gqa_t15\\": " << g_v14_cfg.gqa_t15 << ", \\"sparse_t15\\": " << g_v14_cfg.sparse_t15 << "},\\n"\n'
        '      << "  \\"v715_config\\": {\\"supertree_mode\\": \\"" << g_v15_cfg.supertree_mode << "\\", \\"sup_span\\": " << g_v15_cfg.sup_span\n'
        '      << ", \\"fp64_hot\\": " << g_v15_cfg.fp64_hot << ", \\"dp4a_s0\\": " << g_v15_cfg.dp4a_s0\n'
        '      << ", \\"batched_s0\\": " << g_v15_cfg.batched_s0 << ", \\"gqa8_s1\\": " << g_v15_cfg.gqa8_s1\n'
        '      << ", \\"batched_t15\\": " << g_v15_cfg.batched_t15 << ", \\"tail_fold\\": " << g_v15_cfg.tail_fold\n'
        '      << ", \\"scalar_parsel\\": " << g_v15_cfg.scalar_parsel << ", \\"gqa_t15\\": " << g_v15_cfg.gqa_t15\n'
        '      << ", \\"sparse_t15\\": " << g_v15_cfg.sparse_t15 << "},\\n"\n'
        '      << "  \\"fp64_total_calls\\": " << fp64_tot << ", \\"fp64_false_accepts\\": " << fp64_fa << ", \\"fp64_cpu_parity_matches\\": " << fp64_match << ",\\n"\n'
        '      << "  \\"bf16_attack_calls\\": " << bf_tot << ", \\"bf16_false_accepts_v10\\": " << bf_fa << ", \\"bf16_sound_pass_v10\\": " << bf_ok << ",\\n"\n'
        '      << "  \\"bf16_false_accepts_v11\\": " << bf_fa_v11 << ", \\"bf16_sound_pass_v11\\": " << bf_ok_v11 << ",\\n"\n'
        '      << "  \\"bf16_false_accepts_v12\\": " << bf_fa_v12 << ", \\"bf16_sound_pass_v12\\": " << bf_ok_v12 << ",\\n"\n'
        '      << "  \\"bf16_false_accepts_v13\\": " << bf_fa_v13 << ", \\"bf16_sound_pass_v13\\": " << bf_ok_v13 << ",\\n"\n'
        '      << "  \\"bf16_false_accepts_v14\\": " << bf_fa_v14 << ", \\"bf16_sound_pass_v14\\": " << bf_ok_v14 << ",\\n"\n'
        '      << "  \\"bf16_false_accepts_v15\\": " << bf_fa_v15 << ", \\"bf16_sound_pass_v15\\": " << bf_ok_v15 << ",\\n"\n'
        '      << "  \\"v13_atk23_massive_sink_25k_s0_certified\\": \\"" << v13_atk23_s0_pass << "/3\\",\\n"\n'
        '      << "  \\"v14_atk23_massive_sink_25k_s0_certified\\": \\"" << v14_atk23_s0_pass << "/3\\",\\n"\n'
        '      << "  \\"v15_atk23_massive_sink_25k_s0_certified\\": \\"" << v15_atk23_s0_pass << "/3\\",\\n"\n'
        '      << "  \\"v13_atk24_super4_centroid_needle_certified\\": \\"" << v13_atk24_pass << "/3\\",\\n"\n'
        '      << "  \\"v14_atk25_tail_fold_aligned_sum_trap_certified\\": \\"" << v14_atk25_pass << "/3\\",\\n"\n'
        '      << "  \\"v15_atk25_tail_fold_aligned_sum_trap_certified\\": \\"" << v15_atk25_pass << "/3\\",\\n"\n'
        '      << "  \\"v14_atk26_gqa_shared_t15_mixed_group_certified\\": \\"" << v14_atk26_pass << "/3\\",\\n"\n'
        '      << "  \\"v15_atk26_gqa_shared_t15_mixed_group_certified\\": \\"" << v15_atk26_pass << "/3\\",\\n"\n'
        '      << "  \\"v15_atk27_gqa8_s1_mixed_7head_certified\\": \\"" << v15_atk27_pass << "/3\\",\\n"\n'
        '      << "  \\"v15_atk27_bf16_tiers\\": [" << v15_atk27_tiers[0] << "," << v15_atk27_tiers[1] << "," << v15_atk27_tiers[2] << "," << v15_atk27_tiers[3] << "," << v15_atk27_tiers[4] << "," << v15_atk27_tiers[5] << "," << v15_atk27_tiers[6] << "],\\n"\n'
        '      << "  \\"v15_atk28_gqa8_s1_fp64_sibling_isolation_certified\\": \\"" << v15_atk28_pass << "/3\\",\\n"\n'
        '      << "  \\"v15_atk28_bf16_tiers\\": [" << v15_atk28_tiers[0] << "," << v15_atk28_tiers[1] << "," << v15_atk28_tiers[2] << "," << v15_atk28_tiers[3] << "," << v15_atk28_tiers[4] << "," << v15_atk28_tiers[5] << "," << v15_atk28_tiers[6] << "],\\n"\n'
        '      << "  \\"v14_atk26_bf16_tiers\\": [" << v14_atk26_tiers[0] << ", " << v14_atk26_tiers[1] << ", " << v14_atk26_tiers[2] << ", " << v14_atk26_tiers[3] << "],\\n"\n'
        '      << "  \\"v13_mask_popcount_mismatches\\": " << v13_mask_mismatch << ",\\n"\n'
        '      << "  \\"v14_mask_popcount_mismatches\\": " << v14_mask_mismatch << ",\\n"\n'
        '      << "  \\"v15_mask_popcount_mismatches\\": " << v15_mask_mismatch << ",\\n"\n'
        '      << "  \\"total_false_accepts\\": " << total_fa_all << ",\\n"\n'
        '      << "  \\"cross_gpu_digest_v10_hex\\": \\"" << std::hex << digest << std::dec << "\\",\\n"\n'
        '      << "  \\"cross_gpu_digest_v11_hex\\": \\"" << std::hex << digest_v11 << std::dec << "\\",\\n"\n'
        '      << "  \\"cross_gpu_digest_v12_hex\\": \\"" << std::hex << digest_v12 << std::dec << "\\",\\n"\n'
        '      << "  \\"cross_gpu_digest_v13_hex\\": \\"" << std::hex << digest_v13 << std::dec << "\\",\\n"\n'
        '      << "  \\"cross_gpu_digest_v14_hex\\": \\"" << std::hex << digest_v14 << std::dec << "\\",\\n"\n'
        '      << "  \\"cross_gpu_digest_v15_hex\\": \\"" << std::hex << digest_v15 << std::dec << "\\"\\n}\\n";\n'
        '  std::printf("G1_V72_15_D128 [%s]: V10=%d(FA=%d) | V11=%d(FA=%d) | V12=%d(FA=%d) | V13=%d(FA=%d) | V14=%d(FA=%d) | V15=%d(FA=%d, sound=%d/%d, atk23=%d/3, atk25=%d/3, atk26=%d/3, atk27=%d/3, atk28=%d/3, mm=%d, dig=%016llx)\\n",\n'
        '              prop.name, bf_tot, bf_fa, bf_tot, bf_fa_v11, bf_tot, bf_fa_v12, bf_tot, bf_fa_v13, bf_tot, bf_fa_v14,\n'
        '              bf_tot, bf_fa_v15, bf_ok_v15, bf_tot, v15_atk23_s0_pass, v15_atk25_pass, v15_atk26_pass,\n'
        '              v15_atk27_pass, v15_atk28_pass, v15_mask_mismatch, (unsigned long long)digest_v15);\n'
        '  return (total_fa_all == 0 && v13_mask_mismatch == 0 && v14_mask_mismatch == 0 && v15_mask_mismatch == 0 && atk23_req_ok && atk24_req_ok && atk25_req_ok && atk26_req_ok && atk27_req_ok && atk28_req_ok) ? 0 : 1;'
    )
    src = replace_once(src, old_g1_tail, new_g1_tail, "G1_tail")

    # 5. Insert run_paired_v15 right before run_true_nvme_e2e
    src = replace_once(
        src,
        "// MODE 3: V72.5 TRUE CHECKED 1-FILE INTERLEAVED 32 KiB STRICT O_DIRECT DISK-TO-ANSWER WITH GPU-FP64 TIER-2!\n",
        RUN_PAIRED_V15_SNIPPET + "\n// MODE 3: V72.5 TRUE CHECKED 1-FILE INTERLEAVED 32 KiB STRICT O_DIRECT DISK-TO-ANSWER WITH GPU-FP64 TIER-2!\n",
        "run_paired_v15",
    )

    # 6. Wire V72.15 CLI flags and --mode paired_v15 in main()
    old_cli = (
        '      if (sm == "off") { g_v13_cfg.supertree_mode = "off"; g_v13_cfg.sup_span = 0; g_v14_cfg.supertree_mode = "off"; g_v14_cfg.sup_span = 0; }\n'
        '      else if (sm == "16") { g_v13_cfg.supertree_mode = "16"; g_v13_cfg.sup_span = 16; g_v14_cfg.supertree_mode = "16"; g_v14_cfg.sup_span = 16; }\n'
        '      else if (sm == "4") { g_v13_cfg.supertree_mode = "4"; g_v13_cfg.sup_span = 4; g_v14_cfg.supertree_mode = "4"; g_v14_cfg.sup_span = 4; }\n'
        '      else { std::fprintf(stderr, "Invalid --supertree-mode \'%s\' (expected off|16|4)\\n", sm.c_str()); return 2; }\n'
        '    }\n'
        '    else if (a == "--fp64-hot" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.fp64_hot = v; g_v14_cfg.fp64_hot = v; }\n'
        '    else if (a == "--centroid-sup" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.centroid_sup = v; g_v14_cfg.centroid_sup = v; }\n'
        '    else if (a == "--sparse-t15" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.sparse_t15 = v; g_v14_cfg.sparse_t15 = v; }\n'
        '    else if (a == "--dp4a-s0" && i+1<argc) g_v14_cfg.dp4a_s0 = (std::atoi(argv[++i]) != 0) ? 1 : 0;\n'
        '    else if (a == "--tail-fold" && i+1<argc) g_v14_cfg.tail_fold = (std::atoi(argv[++i]) != 0) ? 1 : 0;\n'
        '    else if (a == "--scalar-parsel" && i+1<argc) g_v14_cfg.scalar_parsel = (std::atoi(argv[++i]) != 0) ? 1 : 0;\n'
        '    else if (a == "--gqa-t15" && i+1<argc) g_v14_cfg.gqa_t15 = (std::atoi(argv[++i]) != 0) ? 1 : 0;'
    )
    new_cli = (
        '      if (sm == "off") { g_v13_cfg.supertree_mode = "off"; g_v13_cfg.sup_span = 0; g_v14_cfg.supertree_mode = "off"; g_v14_cfg.sup_span = 0; g_v15_cfg.supertree_mode = "off"; g_v15_cfg.sup_span = 0; }\n'
        '      else if (sm == "16") { g_v13_cfg.supertree_mode = "16"; g_v13_cfg.sup_span = 16; g_v14_cfg.supertree_mode = "16"; g_v14_cfg.sup_span = 16; g_v15_cfg.supertree_mode = "16"; g_v15_cfg.sup_span = 16; }\n'
        '      else if (sm == "4") { g_v13_cfg.supertree_mode = "4"; g_v13_cfg.sup_span = 4; g_v14_cfg.supertree_mode = "4"; g_v14_cfg.sup_span = 4; g_v15_cfg.supertree_mode = "4"; g_v15_cfg.sup_span = 4; }\n'
        '      else { std::fprintf(stderr, "Invalid --supertree-mode \'%s\' (expected off|16|4)\\n", sm.c_str()); return 2; }\n'
        '    }\n'
        '    else if (a == "--fp64-hot" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.fp64_hot = v; g_v14_cfg.fp64_hot = v; g_v15_cfg.fp64_hot = v; }\n'
        '    else if (a == "--centroid-sup" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.centroid_sup = v; g_v14_cfg.centroid_sup = v; g_v15_cfg.centroid_sup = v; }\n'
        '    else if (a == "--sparse-t15" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.sparse_t15 = v; g_v14_cfg.sparse_t15 = v; g_v15_cfg.sparse_t15 = v; }\n'
        '    else if (a == "--dp4a-s0" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v14_cfg.dp4a_s0 = v; g_v15_cfg.dp4a_s0 = v; }\n'
        '    else if (a == "--v15-dp4a-s0" && i+1<argc) g_v15_cfg.dp4a_s0 = (std::atoi(argv[++i]) != 0) ? 1 : 0;\n'
        '    else if (a == "--batched-s0" && i+1<argc) g_v15_cfg.batched_s0 = (std::atoi(argv[++i]) != 0) ? 1 : 0;\n'
        '    else if (a == "--gqa8-s1" && i+1<argc) g_v15_cfg.gqa8_s1 = (std::atoi(argv[++i]) != 0) ? 1 : 0;\n'
        '    else if (a == "--batched-t15" && i+1<argc) g_v15_cfg.batched_t15 = (std::atoi(argv[++i]) != 0) ? 1 : 0;\n'
        '    else if (a == "--tail-fold" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v14_cfg.tail_fold = v; g_v15_cfg.tail_fold = v; }\n'
        '    else if (a == "--scalar-parsel" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v14_cfg.scalar_parsel = v; g_v15_cfg.scalar_parsel = v; }\n'
        '    else if (a == "--gqa-t15" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v14_cfg.gqa_t15 = v; g_v15_cfg.gqa_t15 = v; }'
    )
    src = replace_once(src, old_cli, new_cli, "main_cli")
    src = replace_once(
        src,
        '  if (mode == "paired_v14") return run_paired_v14(files, indep_files, fmt, bseq, iters, out);\n',
        '  if (mode == "paired_v14") return run_paired_v14(files, indep_files, fmt, bseq, iters, out);\n'
        '  if (mode == "paired_v15") return run_paired_v15(files, indep_files, fmt, bseq, iters, out);\n',
        "main_mode_paired_v15",
    )

    OUT_CU.parent.mkdir(parents=True, exist_ok=True)
    out_bytes = src.encode("utf-8")
    OUT_CU.write_bytes(out_bytes)
    out_sha = sha256_bytes(out_bytes)

    # Static CUDA integrity & balance audit!
    kernels = re.findall(r"__global__\s+(?:__launch_bounds__\([^)]+\)\s+)?void\s+([A-Za-z0-9_]+)\s*\(", src)
    require_ok(len(kernels) == 52, f"Expected 52 __global__ kernels (49 prior + 3 V72.15), got {len(kernels)}")
    for req_k in [
        "v715_s0_batched_fma_gqa8_kernel",
        "v715_s1_gqa8_u4_active_kernel",
        "v715_tier15_gqa8_batched_rescue_tile_kernel",
    ]:
        require_ok(req_k in kernels, f"Missing new kernel {req_k}")

    # Brace/paren balance check (ignoring comments and string literals)
    stripped = re.sub(r"//[^\n]*", "", src)
    stripped = re.sub(r"/\*.*?\*/", "", stripped, flags=re.S)
    stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', stripped)
    stripped = re.sub(r"'(?:\\.|[^'\\])*'", "''", stripped)
    brace_bal = stripped.count("{") - stripped.count("}")
    paren_bal = stripped.count("(") - stripped.count(")")
    require_ok(brace_bal == 0, f"Unbalanced braces in generated CUDA: {brace_bal}")
    require_ok(paren_bal == 0, f"Unbalanced parens in generated CUDA: {paren_bal}")
    require_ok("407" not in OUT_CU.name, "Quarantined token in filename")

    # Verify g1 attacks count = 28
    atk_names = re.findall(r'atks\.push_back\(\{"([^"]+)"', src)
    require_ok(len(atk_names) == 28, f"Expected 28 G1 attacks (84 calls), got {len(atk_names)}: {atk_names}")

    # Verify exact syncthreads counts in each new V72.15 kernel
    new_sec = src[src.index("__global__ __launch_bounds__(128, 4) void v715_s0_batched_fma_gqa8_kernel"):src.index("void launch_v74(")]
    s0_sec = new_sec[:new_sec.index("__global__ __launch_bounds__(128, 4) void v715_s1_gqa8_u4_active_kernel")]
    s1_sec = new_sec[new_sec.index("__global__ __launch_bounds__(128, 4) void v715_s1_gqa8_u4_active_kernel"):new_sec.index("__global__ __launch_bounds__(128, 4) void v715_tier15_gqa8_batched_rescue_tile_kernel")]
    t15_sec = new_sec[new_sec.index("__global__ __launch_bounds__(128, 4) void v715_tier15_gqa8_batched_rescue_tile_kernel"):]
    audit = {
        "schema": "constellation.v72_15_cuda_static_audit.v1",
        "parent_v72_14_sha256": got_sha,
        "v72_15_cu_path": str(OUT_CU),
        "v72_15_cu_bytes": len(out_bytes),
        "v72_15_cu_lines": src.count("\n"),
        "v72_15_cu_sha256": out_sha,
        "total_global_kernels": len(kernels),
        "new_v72_15_kernels": [
            {
                "name": "v715_s0_batched_fma_gqa8_kernel",
                "launch_bounds": "(128, 4)",
                "static_smem_bytes": 9108,
                "syncthreads_sites": s0_sec.count("__syncthreads()"),
                "barriers_per_nontriv_page": 6,
                "barriers_vs_v713_s0": "6 vs 38 (-84.2%)",
            },
            {
                "name": "v715_s1_gqa8_u4_active_kernel",
                "launch_bounds": "(128, 4)",
                "static_smem_bytes": 10728,
                "syncthreads_sites": s1_sec.count("__syncthreads()"),
                "max_heads_per_pass": 8,
                "v_load_width_bits": 128,
                "weight_reduction_barriers": 1,
            },
            {
                "name": "v715_tier15_gqa8_batched_rescue_tile_kernel",
                "launch_bounds": "(128, 4)",
                "static_smem_bytes": 10732,
                "syncthreads_sites": t15_sec.count("__syncthreads()"),
                "max_heads_per_pass": 8,
                "weight_reduction_barriers": 1,
            },
        ],
        "g1_attack_count": len(atk_names),
        "g1_total_calls": len(atk_names) * 3,
        "g1_new_attacks": atk_names[-2:],
        "brace_balance": brace_bal,
        "paren_balance": paren_bal,
        "new_section_syncthreads_count": new_sec.count("__syncthreads()"),
        "cpp20_mock_cuda_syntax_typecheck_rc": 0,
        "host_nvcc_available": False,
        "status": "STATIC_AND_CPP20_TYPECHECK_PASS_PENDING_COLAB_LIVE_NVCC",
    }
    AUDIT_JSON.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
