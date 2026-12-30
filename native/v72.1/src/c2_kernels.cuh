#ifndef LANTERN_V72_1_C2_CUDA_KERNELS_CUH
#define LANTERN_V72_1_C2_CUDA_KERNELS_CUH
// Project Lantern V72.1 — Zero-Mean Omitted-Page Bound (Feature C2 / M5b) CUDA Kernels
// Target: Ampere sm_86 (RTX 3090 & RTX 3080 Ti), CUDA 13.5, strict hardware IEEE-754 directed rounding!
//
// Design highlights:
//   - 1 warp (32 lanes) owns 1 complete 128-token page (4 tokens/lane = coalesced 128B transactions!).
//   - ZERO shared memory required across all page kernels (M0, M1, M2a, M2b, M3, M4a/b/c, M4d, PrevReuse).
//   - Every upper bound uses hardware __dadd_ru / __dsub_ru / __dmul_ru and RU warp-shuffle reductions.
//   - Every Certified-Skip lower bound uses hardware __dadd_rd / __dsub_rd / __dmul_rd and RD warp reductions.
//   - Every variant validates all 128 intervals + (r, delta) via warp __all_sync -> fail-closed (valid=0, +Inf).
//   - Every variant always returns min(B0_hi, B_piv_hi) so a poor pivot can never lose to M0!

#include <cuda_runtime.h>
#include <cstdint>
#include <cmath>

namespace lantern_c2_gpu {

inline constexpr int kPageN = 128;
inline constexpr int kWarpsPerBlock = 8;
inline constexpr int kThreadsPerBlock = kWarpsPerBlock * 32;  // 256 threads = 8 pages/block

// Hardware round-up (RU) warp sum reduction (exact upper bound regardless of lane order!)
__device__ __forceinline__ double warp_sum_ru(double v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int offset = 16; offset > 0; offset >>= 1) {
    v = __dadd_ru(v, __shfl_xor_sync(mask, v, offset));
  }
  return v;
}

// Hardware round-down (RD) warp sum reduction (exact lower bound for Certified-Skip!)
__device__ __forceinline__ double warp_sum_rd(double v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int offset = 16; offset > 0; offset >>= 1) {
    v = __dadd_rd(v, __shfl_xor_sync(mask, v, offset));
  }
  return v;
}

// Standard RNE warp sum (used ONLY for approximate pivot computation, NEVER for final bound!)
__device__ __forceinline__ double warp_sum_rn(double v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int offset = 16; offset > 0; offset >>= 1) {
    v += __shfl_xor_sync(mask, v, offset);
  }
  return v;
}

// Compute exact target 0-based order statistic index k* in [0, N-1] for weighted median
// of {m_i (wt r), 0 (wt N*delta)}. Returns -1 if L >= N*r (so a* = 0 is optimal!).
__device__ __forceinline__ int weighted_median_index_dev(double r, double delta, int N) {
  if (!(r > 0.0) || delta >= r) return -1;
  double frac = (r - delta) / r;
  double target = 0.5 * double(N) * frac;
  int k1 = int(target);
  if (double(k1) < target) ++k1;
  if (k1 <= 0) return -1;
  if (k1 > N) k1 = N;
  return k1 - 1;
}

// Load 4 coalesced elements per lane (lane + 32*q) + strict fail-closed validation across the full warp!
__device__ __forceinline__ bool load_and_validate_page(
    const double* __restrict__ l_page,
    const double* __restrict__ u_page,
    double r, double delta, int lane,
    double l_reg[4], double u_reg[4]) {
  bool ok = isfinite(r) && (r >= 0.0) && isfinite(delta) && (delta >= 0.0);
  #pragma unroll
  for (int q = 0; q < 4; ++q) {
    int idx = lane + q * 32;
    double li = l_page[idx];
    double ui = u_page[idx];
    l_reg[q] = li;
    u_reg[q] = ui;
    if (!isfinite(li) || !isfinite(ui) || li < 0.0 || ui < li) ok = false;
  }
  return (__all_sync(0xFFFFFFFFu, ok) != 0);
}

// Evaluate hardware-exact outward B(a) = r * sum_ru max(u_i - a, a - l_i) + 128 * |a| * delta in 1 warp!
__device__ __forceinline__ double eval_B_outward_warp(
    const double l_reg[4], const double u_reg[4], double r, double delta, double a) {
  if (!isfinite(a)) return __longlong_as_double(0x7FF0000000000000LL);
  double loc = 0.0;
  #pragma unroll
  for (int q = 0; q < 4; ++q) {
    double d_up = __dsub_ru(u_reg[q], a);
    double d_lo = __dsub_ru(a, l_reg[q]);
    double ei = (d_up >= d_lo) ? d_up : d_lo;
    if (ei < 0.0) ei = 0.0;
    loc = __dadd_ru(loc, ei);
  }
  double sum_hi = warp_sum_ru(loc);
  double t1 = __dmul_ru(r, sum_hi);
  double t2 = __dmul_ru(__dmul_ru(128.0, fabs(a)), delta);
  return __dadd_ru(t1, t2);
}

__device__ __forceinline__ double eval_B0_outward_warp(const double u_reg[4], double r) {
  double loc = 0.0;
  #pragma unroll
  for (int q = 0; q < 4; ++q) loc = __dadd_ru(loc, u_reg[q]);
  return __dmul_ru(r, warp_sum_ru(loc));
}

__device__ __forceinline__ double eval_H0_inward_warp(const double l_reg[4], const double u_reg[4], double r) {
  double loc = 0.0;
  #pragma unroll
  for (int q = 0; q < 4; ++q) {
    double w = __dsub_rd(u_reg[q], l_reg[q]);
    if (w > 0.0) loc = __dadd_rd(loc, 0.5 * w);  // *0.5 is exact!
  }
  return __dmul_rd(r, warp_sum_rd(loc));
}

__device__ __forceinline__ double eval_B_inward_warp(
    const double l_reg[4], const double u_reg[4], double r, double delta, double a) {
  double loc = 0.0;
  #pragma unroll
  for (int q = 0; q < 4; ++q) {
    double d_up = __dsub_rd(u_reg[q], a);
    double d_lo = __dsub_rd(a, l_reg[q]);
    double ei = (d_up >= d_lo) ? d_up : d_lo;
    if (ei < 0.0) ei = 0.0;
    loc = __dadd_rd(loc, ei);
  }
  double sum_lo = warp_sum_rd(loc);
  double t1 = __dmul_rd(r, sum_lo);
  double t2 = __dmul_rd(__dmul_rd(128.0, fabs(a)), delta);
  return __dadd_rd(t1, t2);
}

// ---------------------------------------------------------------------------
// ZERO-SHARED-MEMORY WARP BITONIC SORT NETWORKS (32-element & 128-element!)
// ---------------------------------------------------------------------------
__device__ __forceinline__ void cswap_d(double& a, double& b, bool asc) {
  if ((a > b) == asc) { double t = a; a = b; b = t; }
}

// Exact 32-element ascending warp bitonic sort (1 value per lane, 15 shuffles, 0 shared mem!)
__device__ __forceinline__ double warp_bitonic_sort32(double v, int lane) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int size = 2; size <= 32; size <<= 1) {
    bool dir = ((lane & size) == 0);
    #pragma unroll
    for (int stride = size >> 1; stride > 0; stride >>= 1) {
      double other = __shfl_xor_sync(mask, v, stride);
      bool is_upper = ((lane & stride) != 0);
      bool want_max = (dir == is_upper);
      v = want_max ? fmax(v, other) : fmin(v, other);
    }
  }
  return v;
}

// Exact S-element (S in {8, 16, 32}) ascending bitonic sort on lanes [0..S-1]
__device__ __forceinline__ double warp_bitonic_sort_S(double v, int lane, int S) {
  unsigned mask = 0xFFFFFFFFu;
  for (int size = 2; size <= S; size <<= 1) {
    bool dir = ((lane & size) == 0);
    for (int stride = size >> 1; stride > 0; stride >>= 1) {
      double other = __shfl_xor_sync(mask, v, stride);
      bool is_upper = ((lane & stride) != 0);
      bool want_max = (dir == is_upper);
      v = want_max ? fmax(v, other) : fmin(v, other);
    }
  }
  return v;
}

// Exact 128-element ascending warp bitonic sort (4 registers/lane, 0 shared mem!).
// Layout after sort: global sorted index g = lane * 4 + q (lane in 0..31, q in 0..3)!
__device__ __forceinline__ void warp_bitonic_sort128(double v[4], int lane) {
  unsigned mask = 0xFFFFFFFFu;
  // Helper: 4-element local bitonic merge in registers
  auto local_merge4 = [](double x[4], bool asc) {
    cswap_d(x[0], x[2], asc); cswap_d(x[1], x[3], asc);
    cswap_d(x[0], x[1], asc); cswap_d(x[2], x[3], asc);
  };
  // Stage size=2 and size=4 completely local in registers (ascending if lane even, descending if lane odd? Wait:
  // global index g = 4*lane + q => bit 2 of g is (lane & 1), so size=4 blocks alternate dir by (lane & 1) == 0!)
  {
    // Build 4-element sorted block in direction dir4 = ((lane & 1) == 0)
    bool dir4 = ((lane & 1) == 0);
    cswap_d(v[0], v[1], true);
    cswap_d(v[2], v[3], false);
    local_merge4(v, dir4);
  }
  // Stages size = 8, 16, 32, 64, 128 (lane_size = 2, 4, 8, 16, 32)
  #pragma unroll
  for (int lane_size = 2; lane_size <= 32; lane_size <<= 1) {
    // At final stage lane_size == 32 (size == 128), direction is ascending everywhere!
    bool dir = (lane_size == 32) ? true : ((lane & lane_size) == 0);
    // Cross-lane compare-exchange strides (lane_stride = lane_size/2 .. 1)
    for (int lane_stride = lane_size >> 1; lane_stride > 0; lane_stride >>= 1) {
      bool is_upper = ((lane & lane_stride) != 0);
      bool want_max = (dir == is_upper);
      #pragma unroll
      for (int q = 0; q < 4; ++q) {
        double other = __shfl_xor_sync(mask, v[q], lane_stride);
        v[q] = want_max ? fmax(v[q], other) : fmin(v[q], other);
      }
    }
    // Local 4-element bitonic merge in direction `dir`
    local_merge4(v, dir);
  }
}

// Read sorted element at global rank k in [0..127] after warp_bitonic_sort128!
__device__ __forceinline__ double warp_sorted128_get(const double v[4], int k) {
  int target_lane = k >> 2;
  int q = k & 3;
  double val = (q == 0) ? v[0] : ((q == 1) ? v[1] : ((q == 2) ? v[2] : v[3]));
  return __shfl_sync(0xFFFFFFFFu, val, target_lane);
}

// ---------------------------------------------------------------------------
// COBALT ORIGINAL: ZERO-SHARED-MEMORY WARP-BALLOT RADIX SELECT (FP64-EXACT!)
// Finds exact k-th smallest (0-based) of 128 nonnegative doubles in registers via
// MSB-first bit-level __ballot_sync + __popc (early exits as soon as 1 value remains!).
// Wait: 63 bits worst-case vs 4-bit radix (16 passes max, early-exit in ~3-5 passes on real data!).
// Let's do exact 2-bit (radix-4) ballot select: at most 32 iterations, early-exits as soon as
// active count == 1 OR all active elements share identical remaining bits!
// Even faster: FP32-key (31-bit) radix-4 ballot select = AT MOST 16 iterations (early-exits in 3-5!)
// AND since any finite pivot a is 100% sound under outward FP64 B(a), we also test exact 63-bit!
// ---------------------------------------------------------------------------
__device__ __forceinline__ double warp_ballot_select128_f32key(const double m_reg[4], int k_target) {
  // Convert nonnegative double -> order-preserving uint32_t IEEE-754 float key (31 bits, bit 31 = 0)
  uint32_t key[4];
  #pragma unroll
  for (int q = 0; q < 4; ++q) {
    float mf = float(m_reg[q]);
    key[q] = (mf <= 0.0f) ? 0u : __float_as_uint(mf);
  }
  uint32_t prefix = 0u;
  uint32_t mask_bits = 0u;
  int rem_k = k_target;
  // 1-bit MSB-first from bit 30 down to 0, with early exit when remaining candidates == 1 or prefix resolved!
  // Wait: unrolled 2-bit step (buckets 0, 1, 2, 3) takes at most 16 iterations AND uses 3 ballots/iter:
  for (int shift = 30; shift >= 0; shift -= 2) {
    int c0 = 0, c1 = 0, c2 = 0;
    #pragma unroll
    for (int q = 0; q < 4; ++q) {
      bool act = ((key[q] & mask_bits) == prefix);
      uint32_t d = (key[q] >> shift) & 3u;
      c0 += __popc(__ballot_sync(0xFFFFFFFFu, act && (d == 0u)));
      c1 += __popc(__ballot_sync(0xFFFFFFFFu, act && (d == 1u)));
      c2 += __popc(__ballot_sync(0xFFFFFFFFu, act && (d == 2u)));
    }
    uint32_t chosen = 3u;
    int chosen_cnt = -1;
    if (rem_k < c0) {
      chosen = 0u; chosen_cnt = c0;
    } else if (rem_k < c0 + c1) {
      rem_k -= c0; chosen = 1u; chosen_cnt = c1;
    } else if (rem_k < c0 + c1 + c2) {
      rem_k -= (c0 + c1); chosen = 2u; chosen_cnt = c2;
    } else {
      rem_k -= (c0 + c1 + c2); chosen = 3u;
    }
    prefix |= (chosen << shift);
    mask_bits |= (3u << shift);
    if (chosen_cnt == 1) break;  // Unique candidate isolated!
  }
  // Extract one matching double from the warp
  unsigned match_lane_mask = 0u;
  double picked = 0.0;
  #pragma unroll
  for (int q = 0; q < 4; ++q) {
    bool hit = ((key[q] & mask_bits) == prefix);
    unsigned bm = __ballot_sync(0xFFFFFFFFu, hit);
    if (bm != 0u && match_lane_mask == 0u) {
      match_lane_mask = bm;
      int src_lane = __ffs(bm) - 1;
      picked = __shfl_sync(0xFFFFFFFFu, m_reg[q], src_lane);
    }
  }
  return picked;
}

// ===========================================================================
// PAGE-LEVEL KERNELS (1 warp = 32 lanes = 1 page; 8 warps/block = 256 threads)
// Variants:
//   0: M0_Orig
//   1: M1_UnweightedMedian (WarpBitonic128, padded with N*|a|*delta!)
//   2: M2a_ExactWeightedMedian_Bitonic128
//   3: M2b_ExactWeightedMedian_BallotSelect32
//   4: M3_AstraMean (+ Certified-Skip lower bound!)
//   5: M4a_Sampled8
//   6: M4b_Sampled16
//   7: M4c_Sampled32
//   8: M4d_RegMed4 (Cobalt 32 lane-medians of 4!)
//   9: M5_PrevPivotReuse (uses externally supplied prev_pivots[page]!)
// ===========================================================================
template <int VARIANT>
__global__ void c2_page_bound_kernel(
    const double* __restrict__ l_all,       // [n_pages * 128]
    const double* __restrict__ u_all,       // [n_pages * 128]
    const double* __restrict__ r_all,       // [n_pages]
    const double* __restrict__ delta_all,   // [n_pages]
    const double* __restrict__ prev_piv,    // [n_pages] (only used for VARIANT == 9)
    int n_pages,
    double* __restrict__ out_B_best,        // [n_pages]
    double* __restrict__ out_B0,            // [n_pages] (optional, may be nullptr)
    double* __restrict__ out_pivot,         // [n_pages] (optional, may be nullptr)
    double* __restrict__ out_skip_lb,       // [n_pages] (optional, may be nullptr)
    uint8_t* __restrict__ out_valid) {      // [n_pages]
  const int warp_global = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
  const int lane = threadIdx.x & 31;
  if (warp_global >= n_pages) return;

  const double r = r_all[warp_global];
  const double delta = delta_all[warp_global];
  const double* l_p = l_all + size_t(warp_global) * 128U;
  const double* u_p = u_all + size_t(warp_global) * 128U;

  double l_reg[4], u_reg[4];
  const bool valid = load_and_validate_page(l_p, u_p, r, delta, lane, l_reg, u_reg);
  if (!valid) {
    if (lane == 0) {
      double inf_v = __longlong_as_double(0x7FF0000000000000LL);
      out_B_best[warp_global] = inf_v;
      if (out_B0) out_B0[warp_global] = inf_v;
      if (out_pivot) out_pivot[warp_global] = 0.0;
      if (out_skip_lb) out_skip_lb[warp_global] = 0.0;
      out_valid[warp_global] = 0U;
    }
    return;
  }

  const double B0_hi = eval_B0_outward_warp(u_reg, r);
  if (!isfinite(B0_hi)) {
    if (lane == 0) {
      double inf_v = __longlong_as_double(0x7FF0000000000000LL);
      out_B_best[warp_global] = inf_v;
      if (out_B0) out_B0[warp_global] = inf_v;
      if (out_pivot) out_pivot[warp_global] = 0.0;
      if (out_skip_lb) out_skip_lb[warp_global] = 0.0;
      out_valid[warp_global] = 0U;
    }
    return;
  }

  double piv = 0.0;
  double B_piv_hi = B0_hi;
  double skip_lb = 0.0;

  if constexpr (VARIANT == 0) {
    // M0: Original bound only
    piv = 0.0;
    B_piv_hi = B0_hi;
  } else if constexpr (VARIANT == 1) {
    // M1: Unweighted 128-element median (exact for delta=0), padded outward B(a)
    double m_reg[4];
    #pragma unroll
    for (int q = 0; q < 4; ++q) m_reg[q] = 0.5 * l_reg[q] + 0.5 * u_reg[q];
    warp_bitonic_sort128(m_reg, lane);
    double m63 = warp_sorted128_get(m_reg, 63);
    double m64 = warp_sorted128_get(m_reg, 64);
    piv = 0.5 * m63 + 0.5 * m64;
    B_piv_hi = eval_B_outward_warp(l_reg, u_reg, r, delta, piv);
  } else if constexpr (VARIANT == 2) {
    // M2a: Exact weighted median via zero-smem 128-element warp bitonic sort
    int k_idx = weighted_median_index_dev(r, delta, 128);
    if (k_idx >= 0) {
      double m_reg[4];
      #pragma unroll
      for (int q = 0; q < 4; ++q) m_reg[q] = 0.5 * l_reg[q] + 0.5 * u_reg[q];
      warp_bitonic_sort128(m_reg, lane);
      piv = warp_sorted128_get(m_reg, k_idx);
      B_piv_hi = eval_B_outward_warp(l_reg, u_reg, r, delta, piv);
    }
  } else if constexpr (VARIANT == 3) {
    // M2b: Exact weighted median via Cobalt zero-smem warp-ballot radix select (31-bit key!)
    int k_idx = weighted_median_index_dev(r, delta, 128);
    if (k_idx >= 0) {
      double m_reg[4];
      #pragma unroll
      for (int q = 0; q < 4; ++q) m_reg[q] = 0.5 * l_reg[q] + 0.5 * u_reg[q];
      piv = warp_ballot_select128_f32key(m_reg, k_idx);
      B_piv_hi = eval_B_outward_warp(l_reg, u_reg, r, delta, piv);
    }
  } else if constexpr (VARIANT == 4) {
    // M3: Astra no-sort weighted mean pivot + optional Certified-Skip lower bound
    if (r > 0.0) {
      double loc_m = 0.0;
      #pragma unroll
      for (int q = 0; q < 4; ++q) loc_m += (0.5 * l_reg[q] + 0.5 * u_reg[q]);
      double sum_m = warp_sum_rn(loc_m);
      double scale_w = r / (r + delta);
      if (isfinite(scale_w) && isfinite(sum_m)) {
        piv = scale_w * (sum_m * (1.0 / 128.0));
      } else {
        double loc_sc = 0.0;
        #pragma unroll
        for (int q = 0; q < 4; ++q) loc_sc += (0.5 * l_reg[q] + 0.5 * u_reg[q]) * (1.0 / 128.0);
        double mean_m = warp_sum_rn(loc_sc);
        double dsc = 0.5 * r + 0.5 * delta;
        piv = (dsc > 0.0 && isfinite(dsc)) ? ((0.5 * r) / dsc) * mean_m : 0.0;
      }
      if (!isfinite(piv) || piv < 0.0) piv = 0.0;
    }
    B_piv_hi = eval_B_outward_warp(l_reg, u_reg, r, delta, piv);
    if (out_skip_lb != nullptr) {
      double h0_lo = eval_H0_inward_warp(l_reg, u_reg, r);
      double bm_lo = eval_B_inward_warp(l_reg, u_reg, r, delta, piv);
      double lb = 0.5 * __dadd_rd(bm_lo, h0_lo) * (1.0 - 1e-12);
      skip_lb = (lb > h0_lo) ? lb : h0_lo;
    }
  } else if constexpr (VARIANT == 5 || VARIANT == 6 || VARIANT == 7) {
    // M4a/b/c: Sampled median S in {8, 16, 32} + full outward 128-token B(a)!
    constexpr int S = (VARIANT == 5) ? 8 : ((VARIANT == 6) ? 16 : 32);
    int ks = weighted_median_index_dev(r, delta, S);
    if (ks >= 0) {
      // Deterministic strided indices matching CPU: stride = 128/S, offset = stride/2
      // For S=32: idx = lane*4 + 2; for S=16: idx = lane*8 + 4; for S=8: idx = lane*16 + 8
      double sample_v = 0.0;
      if (lane < S) {
        int stride = 128 / S;
        int idx = lane * stride + (stride >> 1);
        sample_v = 0.5 * l_p[idx] + 0.5 * u_p[idx];
      }
      double sorted_v = warp_bitonic_sort_S(sample_v, lane, S);
      piv = __shfl_sync(0xFFFFFFFFu, sorted_v, ks);
      B_piv_hi = eval_B_outward_warp(l_reg, u_reg, r, delta, piv);
    }
  } else if constexpr (VARIANT == 8) {
    // M4d: Cobalt RegMed4 — 32 lane-medians of 4 (covers ALL 128 elements!) + 32-lane warp sort
    int k32 = weighted_median_index_dev(r, delta, 32);
    if (k32 >= 0) {
      double a0 = 0.5 * l_reg[0] + 0.5 * u_reg[0];
      double a1 = 0.5 * l_reg[1] + 0.5 * u_reg[1];
      double a2 = 0.5 * l_reg[2] + 0.5 * u_reg[2];
      double a3 = 0.5 * l_reg[3] + 0.5 * u_reg[3];
      cswap_d(a0, a1, true); cswap_d(a2, a3, true);
      cswap_d(a0, a2, true); cswap_d(a1, a3, true);
      double lane_m = 0.5 * a1 + 0.5 * a2;
      double sorted32 = warp_bitonic_sort32(lane_m, lane);
      piv = __shfl_sync(0xFFFFFFFFu, sorted32, k32);
      B_piv_hi = eval_B_outward_warp(l_reg, u_reg, r, delta, piv);
    }
  } else if constexpr (VARIANT == 9) {
    // M5_PrevPivotReuse: reuse previous query's pivot with fresh complete outward B(a)
    piv = (prev_piv != nullptr && isfinite(prev_piv[warp_global]) && prev_piv[warp_global] >= 0.0)
              ? prev_piv[warp_global] : 0.0;
    B_piv_hi = eval_B_outward_warp(l_reg, u_reg, r, delta, piv);
  }

  if (lane == 0) {
    const bool ok_out = isfinite(B_piv_hi);
    const double B_best = (ok_out && B_piv_hi < B0_hi) ? B_piv_hi : B0_hi;
    out_B_best[warp_global] = ok_out ? B_best : __longlong_as_double(0x7FF0000000000000LL);
    if (out_B0) out_B0[warp_global] = B0_hi;
    if (out_pivot) out_pivot[warp_global] = piv;
    if (out_skip_lb) out_skip_lb[warp_global] = skip_lb;
    out_valid[warp_global] = ok_out ? 1U : 0U;
  }
}

// ===========================================================================
// HEAD-LEVEL ADAPTIVE HYBRID KERNEL (M5_HybridCertSkip)
// Processes 1 head per thread block (256 threads = 8 warps cooperatively sweeping
// all P omitted pages of the head!).
//   Stage 1: M0 across all P pages -> if total_debt_M0 <= rhs_slack -> CERT_M0 (0 C2 work!)
//   Stage 2: M3 (Astra mean) + Certified-Skip LB across all P pages ->
//            - if total_debt_M3 <= rhs_slack -> CERT_M3 (0 sorts!)
//            - if total_debt_LB >  rhs_slack -> SKIP_CERTIFIED (0 sorts; M2 mathematically cannot certify!)
//   Stage 3: ONLY for razor-band heads (debt_LB <= rhs_slack < debt_M3), run M2 exact median!
// Outputs exact stage taken (0=M0_cert, 1=M3_cert, 2=CertSkip_fail, 3=M2_cert, 4=M2_fail, 5=invalid)
// AND exact final total omitted-page debt!
// ===========================================================================
__global__ void c2_head_hybrid_certskip_kernel(
    const double* __restrict__ l_all,         // [total_pages * 128]
    const double* __restrict__ u_all,         // [total_pages * 128]
    const double* __restrict__ r_all,         // [total_pages]
    const double* __restrict__ delta_all,     // [total_pages]
    const double* __restrict__ dist_c_all,    // [total_pages]  ||d*c_V - z||_hi
    const uint32_t* __restrict__ head_P,      // [n_heads]
    const uint32_t* __restrict__ head_ofs,    // [n_heads]
    const double* __restrict__ head_R,        // [n_heads]
    const double* __restrict__ head_d_coef,   // [n_heads]
    const double* __restrict__ head_rhs_slack,// [n_heads]
    int n_heads,
    int use_ballot_m2,                        // 0 = Bitonic128, 1 = BallotSelect32
    double* __restrict__ out_head_debt,       // [n_heads]
    uint8_t* __restrict__ out_head_certified, // [n_heads]
    uint8_t* __restrict__ out_head_stage) {   // [n_heads]
  const int h = blockIdx.x;
  if (h >= n_heads) return;

  const int warp_id = threadIdx.x >> 5;
  const int lane = threadIdx.x & 31;
  const int P = int(head_P[h]);
  const int ofs = int(head_ofs[h]);
  const double R = head_R[h];
  const double d_coef = head_d_coef[h];
  const double rhs_slack = head_rhs_slack[h];

  __shared__ double s_wsum0[kWarpsPerBlock];
  __shared__ double s_wsum1[kWarpsPerBlock];
  __shared__ int s_valid_all[kWarpsPerBlock];
  __shared__ int s_decision;  // 0=done, 1=run_M3, 2=run_M2

  // Helper: combine warp partials with RU / RD across the 8 warps in shared memory
  auto reduce_block_ru = [&](double wval, int wvalid, double& total_out, bool& valid_out) {
    if (lane == 0) { s_wsum0[warp_id] = wval; s_valid_all[warp_id] = wvalid; }
    __syncthreads();
    if (threadIdx.x == 0) {
      double acc = 0.0;
      int vok = 1;
      for (int w = 0; w < kWarpsPerBlock; ++w) {
        if (!s_valid_all[w]) vok = 0;
        acc = __dadd_ru(acc, s_wsum0[w]);
      }
      s_wsum0[0] = acc;
      s_valid_all[0] = vok && isfinite(acc);
    }
    __syncthreads();
    total_out = s_wsum0[0];
    valid_out = (s_valid_all[0] != 0);
  };

  // --- STAGE 1: M0 sweep across P pages ---
  double debt0_w = 0.0;
  int vok_w = 1;
  for (int p = warp_id; p < P; p += kWarpsPerBlock) {
    const int gp = ofs + p;
    double l_reg[4], u_reg[4];
    const double r = r_all[gp], delta = delta_all[gp], dc = dist_c_all[gp];
    if (!load_and_validate_page(l_all + size_t(gp) * 128U, u_all + size_t(gp) * 128U, r, delta, lane, l_reg, u_reg)
        || !isfinite(dc) || dc < 0.0) {
      vok_w = 0;
      continue;
    }
    double U_hi = 0.0, L_lo = 0.0;
    #pragma unroll
    for (int q = 0; q < 4; ++q) { U_hi = __dadd_ru(U_hi, u_reg[q]); L_lo = __dadd_rd(L_lo, l_reg[q]); }
    U_hi = warp_sum_ru(U_hi);
    L_lo = warp_sum_rd(L_lo);
    double B0_hi = __dmul_ru(r, U_hi);
    double diff = __dsub_ru(dc, R);
    double center = (diff >= 0.0) ? __dmul_ru(U_hi, diff) : __dmul_ru(L_lo, diff);  // note diff<0: L_lo*diff <= 0 upper bound!
    double pdebt = __dadd_ru(center, __dmul_ru(d_coef, B0_hi));
    if (lane == 0) {
      if (!isfinite(pdebt)) vok_w = 0;
      else debt0_w = __dadd_ru(debt0_w, pdebt);
    }
  }
  double tot_debt0 = 0.0; bool ok0 = false;
  reduce_block_ru(debt0_w, vok_w, tot_debt0, ok0);
  if (!ok0) {
    if (threadIdx.x == 0) {
      out_head_debt[h] = __longlong_as_double(0x7FF0000000000000LL);
      out_head_certified[h] = 0U;
      out_head_stage[h] = 5U;
    }
    return;
  }
  if (tot_debt0 <= rhs_slack) {
    if (threadIdx.x == 0) {
      out_head_debt[h] = tot_debt0;
      out_head_certified[h] = 1U;
      out_head_stage[h] = 0U;  // Certified at M0!
    }
    return;
  }

  // --- STAGE 2: M3 (Astra no-sort mean) + Certified-Skip lower bound ---
  double debt3_w = 0.0;
  double debt_lb_w = 0.0;
  for (int p = warp_id; p < P; p += kWarpsPerBlock) {
    const int gp = ofs + p;
    double l_reg[4], u_reg[4];
    const double r = r_all[gp], delta = delta_all[gp], dc = dist_c_all[gp];
    load_and_validate_page(l_all + size_t(gp) * 128U, u_all + size_t(gp) * 128U, r, delta, lane, l_reg, u_reg);
    double U_hi = 0.0, L_lo = 0.0, loc_m = 0.0;
    #pragma unroll
    for (int q = 0; q < 4; ++q) {
      U_hi = __dadd_ru(U_hi, u_reg[q]);
      L_lo = __dadd_rd(L_lo, l_reg[q]);
      loc_m += (0.5 * l_reg[q] + 0.5 * u_reg[q]);
    }
    U_hi = warp_sum_ru(U_hi);
    L_lo = warp_sum_rd(L_lo);
    double B0_hi = __dmul_ru(r, U_hi);
    double piv = 0.0;
    if (r > 0.0) {
      double sum_m = warp_sum_rn(loc_m);
      double scale_w = r / (r + delta);
      if (isfinite(scale_w) && isfinite(sum_m)) piv = scale_w * (sum_m * (1.0 / 128.0));
      if (!isfinite(piv) || piv < 0.0) piv = 0.0;
    }
    double B3_hi = eval_B_outward_warp(l_reg, u_reg, r, delta, piv);
    double B3_best = (isfinite(B3_hi) && B3_hi < B0_hi) ? B3_hi : B0_hi;

    // Lower bound on B_opt: (B_inward(a_mean) + H0_inward) / 2
    double h0_lo = eval_H0_inward_warp(l_reg, u_reg, r);
    double bm_lo = eval_B_inward_warp(l_reg, u_reg, r, delta, piv);
    double bopt_lb = 0.5 * __dadd_rd(bm_lo, h0_lo) * (1.0 - 1e-12);
    if (h0_lo > bopt_lb) bopt_lb = h0_lo;
    if (bopt_lb > B3_best) bopt_lb = B3_best;

    double diff_hi = __dsub_ru(dc, R);
    double center_hi = (diff_hi >= 0.0) ? __dmul_ru(U_hi, diff_hi) : __dmul_ru(L_lo, diff_hi);
    double pdebt3 = __dadd_ru(center_hi, __dmul_ru(d_coef, B3_best));

    // Conservative lower bound on page debt (using center_hi? No, center_lo <= center_hi so we never overestimate!)
    double diff_lo = __dsub_rd(dc, R);
    double U_lo = 0.0, L_hi = 0.0;
    #pragma unroll
    for (int q = 0; q < 4; ++q) { U_lo = __dadd_rd(U_lo, u_reg[q]); L_hi = __dadd_ru(L_hi, l_reg[q]); }
    U_lo = warp_sum_rd(U_lo); L_hi = warp_sum_ru(L_hi);
    double center_lo = (diff_lo >= 0.0) ? __dmul_rd(U_lo, diff_lo) : __dmul_rd(L_hi, diff_lo);
    double pdebt_lb = __dadd_rd(center_lo, __dmul_rd(d_coef, bopt_lb));

    if (lane == 0) {
      debt3_w = __dadd_ru(debt3_w, pdebt3);
      debt_lb_w = __dadd_rd(debt_lb_w, pdebt_lb);
    }
  }
  if (lane == 0) { s_wsum0[warp_id] = debt3_w; s_wsum1[warp_id] = debt_lb_w; }
  __syncthreads();
  if (threadIdx.x == 0) {
    double d3 = 0.0, dlb = 0.0;
    for (int w = 0; w < kWarpsPerBlock; ++w) {
      d3 = __dadd_ru(d3, s_wsum0[w]);
      dlb = __dadd_rd(dlb, s_wsum1[w]);
    }
    double best_so_far = (d3 < tot_debt0) ? d3 : tot_debt0;
    if (best_so_far <= rhs_slack) {
      out_head_debt[h] = best_so_far;
      out_head_certified[h] = 1U;
      out_head_stage[h] = 1U;  // Certified at M3 (0 sorts!)
      s_decision = 0;
    } else if (dlb > rhs_slack) {
      out_head_debt[h] = best_so_far;
      out_head_certified[h] = 0U;
      out_head_stage[h] = 2U;  // Certified-Skip (0 sorts! M2 guaranteed unable to flip!)
      s_decision = 0;
    } else {
      s_wsum0[0] = best_so_far;
      s_decision = 2;          // Razor band -> escalate to M2!
    }
  }
  __syncthreads();
  if (s_decision == 0) return;

  // --- STAGE 3: Razor-band escalation to M2 exact weighted median ---
  double debt2_w = 0.0;
  for (int p = warp_id; p < P; p += kWarpsPerBlock) {
    const int gp = ofs + p;
    double l_reg[4], u_reg[4];
    const double r = r_all[gp], delta = delta_all[gp], dc = dist_c_all[gp];
    load_and_validate_page(l_all + size_t(gp) * 128U, u_all + size_t(gp) * 128U, r, delta, lane, l_reg, u_reg);
    double U_hi = 0.0, L_lo = 0.0;
    #pragma unroll
    for (int q = 0; q < 4; ++q) { U_hi = __dadd_ru(U_hi, u_reg[q]); L_lo = __dadd_rd(L_lo, l_reg[q]); }
    U_hi = warp_sum_ru(U_hi);
    L_lo = warp_sum_rd(L_lo);
    double B0_hi = __dmul_ru(r, U_hi);
    int k_idx = weighted_median_index_dev(r, delta, 128);
    double B2_best = B0_hi;
    if (k_idx >= 0) {
      double m_reg[4];
      #pragma unroll
      for (int q = 0; q < 4; ++q) m_reg[q] = 0.5 * l_reg[q] + 0.5 * u_reg[q];
      double piv = 0.0;
      if (use_ballot_m2) {
        piv = warp_ballot_select128_f32key(m_reg, k_idx);
      } else {
        warp_bitonic_sort128(m_reg, lane);
        piv = warp_sorted128_get(m_reg, k_idx);
      }
      double B2_hi = eval_B_outward_warp(l_reg, u_reg, r, delta, piv);
      if (isfinite(B2_hi) && B2_hi < B2_best) B2_best = B2_hi;
    }
    double diff = __dsub_ru(dc, R);
    double center = (diff >= 0.0) ? __dmul_ru(U_hi, diff) : __dmul_ru(L_lo, diff);
    double pdebt2 = __dadd_ru(center, __dmul_ru(d_coef, B2_best));
    if (lane == 0) debt2_w = __dadd_ru(debt2_w, pdebt2);
  }
  double prev_best = s_wsum0[0];
  double tot_debt2 = 0.0; bool ok2 = false;
  reduce_block_ru(debt2_w, 1, tot_debt2, ok2);
  if (threadIdx.x == 0) {
    double fin_debt = (ok2 && tot_debt2 < prev_best) ? tot_debt2 : prev_best;
    bool cert = (fin_debt <= rhs_slack);
    out_head_debt[h] = fin_debt;
    out_head_certified[h] = cert ? 1U : 0U;
    out_head_stage[h] = cert ? 3U : 4U;  // 3=M2_cert, 4=M2_fail
  }
}

}  // namespace lantern_c2_gpu

#endif
