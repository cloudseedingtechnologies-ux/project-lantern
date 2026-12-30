#ifndef LANTERN_V72_1_C2_CUDA_KERNELS_F32_CUH
#define LANTERN_V72_1_C2_CUDA_KERNELS_F32_CUH
// Hardware-Outward FP32 CUDA Kernels for Feature C2 / M5b (Ampere sm_86 full-rate FP32/INT32 pipes!)
// Mathematical contract:
//   Inputs (l_f32[i] <= l_true[i] <= u_true[i] <= u_f32[i], r_f32 >= r_true, delta_f32 >= delta_true)
//   are pre-bracketed outward into binary32 (1 KiB/page = 2x less HBM bandwidth than FP64!).
//   Every upper-bound operation uses Ampere hardware IEEE-754 round-to-+inf (__fsub_ru, __fadd_ru, __fmul_ru).
//   Fail-closed (valid=0, +Inf) on any nonfinite input, negative/inverted interval, or FP32 overflow ->
//   caller automatically falls back to FP64 outward path on extreme exponents (>1e35)!

#include "c2_kernels.cuh"

namespace lantern_c2_gpu {

__device__ __forceinline__ float warp_sum_ru_f32(float v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int offset = 16; offset > 0; offset >>= 1) {
    v = __fadd_ru(v, __shfl_xor_sync(mask, v, offset));
  }
  return v;
}

__device__ __forceinline__ float warp_sum_rn_f32(float v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int offset = 16; offset > 0; offset >>= 1) {
    v += __shfl_xor_sync(mask, v, offset);
  }
  return v;
}

__device__ __forceinline__ void cswap_f(float& a, float& b, bool asc) {
  if ((a > b) == asc) { float t = a; a = b; b = t; }
}

__device__ __forceinline__ float warp_bitonic_sort_S_f32(float v, int lane, int S) {
  unsigned mask = 0xFFFFFFFFu;
  for (int size = 2; size <= S; size <<= 1) {
    bool dir = ((lane & size) == 0);
    for (int stride = size >> 1; stride > 0; stride >>= 1) {
      float other = __shfl_xor_sync(mask, v, stride);
      bool is_upper = ((lane & stride) != 0);
      bool want_max = (dir == is_upper);
      v = want_max ? fmaxf(v, other) : fminf(v, other);
    }
  }
  return v;
}

__device__ __forceinline__ void warp_bitonic_sort128_f32(float v[4], int lane) {
  unsigned mask = 0xFFFFFFFFu;
  auto local_merge4 = [](float x[4], bool asc) {
    cswap_f(x[0], x[2], asc); cswap_f(x[1], x[3], asc);
    cswap_f(x[0], x[1], asc); cswap_f(x[2], x[3], asc);
  };
  {
    bool dir4 = ((lane & 1) == 0);
    cswap_f(v[0], v[1], true);
    cswap_f(v[2], v[3], false);
    local_merge4(v, dir4);
  }
  #pragma unroll
  for (int lane_size = 2; lane_size <= 32; lane_size <<= 1) {
    bool dir = (lane_size == 32) ? true : ((lane & lane_size) == 0);
    for (int lane_stride = lane_size >> 1; lane_stride > 0; lane_stride >>= 1) {
      bool is_upper = ((lane & lane_stride) != 0);
      bool want_max = (dir == is_upper);
      #pragma unroll
      for (int q = 0; q < 4; ++q) {
        float other = __shfl_xor_sync(mask, v[q], lane_stride);
        v[q] = want_max ? fmaxf(v[q], other) : fminf(v[q], other);
      }
    }
    local_merge4(v, dir);
  }
}

__device__ __forceinline__ float warp_sorted128_get_f32(const float v[4], int k) {
  int target_lane = k >> 2;
  int q = k & 3;
  float val = (q == 0) ? v[0] : ((q == 1) ? v[1] : ((q == 2) ? v[2] : v[3]));
  return __shfl_sync(0xFFFFFFFFu, val, target_lane);
}

__device__ __forceinline__ float warp_ballot_select128_f32(const float m_reg[4], int k_target) {
  uint32_t key[4];
  #pragma unroll
  for (int q = 0; q < 4; ++q) key[q] = (m_reg[q] <= 0.0f) ? 0u : __float_as_uint(m_reg[q]);
  uint32_t prefix = 0u, mask_bits = 0u;
  int rem_k = k_target;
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
    if (rem_k < c0) { chosen = 0u; chosen_cnt = c0; }
    else if (rem_k < c0 + c1) { rem_k -= c0; chosen = 1u; chosen_cnt = c1; }
    else if (rem_k < c0 + c1 + c2) { rem_k -= (c0 + c1); chosen = 2u; chosen_cnt = c2; }
    else { rem_k -= (c0 + c1 + c2); chosen = 3u; }
    prefix |= (chosen << shift);
    mask_bits |= (3u << shift);
    if (chosen_cnt == 1) break;
  }
  unsigned found = 0u;
  float picked = 0.0f;
  #pragma unroll
  for (int q = 0; q < 4; ++q) {
    unsigned bm = __ballot_sync(0xFFFFFFFFu, (key[q] & mask_bits) == prefix);
    if (bm != 0u && found == 0u) {
      found = bm;
      picked = __shfl_sync(0xFFFFFFFFu, m_reg[q], __ffs(bm) - 1);
    }
  }
  return picked;
}

__device__ __forceinline__ float eval_B_outward_warp_f32(
    const float l_reg[4], const float u_reg[4], float r, float delta, float a) {
  if (!isfinite(a)) return __int_as_float(0x7F800000);
  float loc = 0.0f;
  #pragma unroll
  for (int q = 0; q < 4; ++q) {
    float d_up = __fsub_ru(u_reg[q], a);
    float d_lo = __fsub_ru(a, l_reg[q]);
    float ei = (d_up >= d_lo) ? d_up : d_lo;
    if (ei < 0.0f) ei = 0.0f;
    loc = __fadd_ru(loc, ei);
  }
  float sum_hi = warp_sum_ru_f32(loc);
  float t1 = __fmul_ru(r, sum_hi);
  float t2 = __fmul_ru(__fmul_ru(128.0f, fabsf(a)), delta);
  return __fadd_ru(t1, t2);
}

// Also provide FP64-eval + FP32-bitonic-pivot hybrid (Variant 10) to isolate pivot cost vs FP64 eval cost!
__global__ void c2_page_bound_f64eval_f32bitonic_kernel(
    const double* __restrict__ l_all,
    const double* __restrict__ u_all,
    const double* __restrict__ r_all,
    const double* __restrict__ delta_all,
    int n_pages,
    double* __restrict__ out_B_best,
    uint8_t* __restrict__ out_valid) {
  const int wg = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
  const int lane = threadIdx.x & 31;
  if (wg >= n_pages) return;
  const double r = r_all[wg], delta = delta_all[wg];
  double l_reg[4], u_reg[4];
  if (!load_and_validate_page(l_all + size_t(wg)*128U, u_all + size_t(wg)*128U, r, delta, lane, l_reg, u_reg)) {
    if (lane == 0) { out_B_best[wg] = __longlong_as_double(0x7FF0000000000000LL); out_valid[wg] = 0U; }
    return;
  }
  double B0_hi = eval_B0_outward_warp(u_reg, r);
  int k_idx = weighted_median_index_dev(r, delta, 128);
  double B_piv_hi = B0_hi;
  if (k_idx >= 0) {
    float mf[4];
    #pragma unroll
    for (int q = 0; q < 4; ++q) mf[q] = float(0.5 * l_reg[q] + 0.5 * u_reg[q]);
    warp_bitonic_sort128_f32(mf, lane);
    double piv = double(warp_sorted128_get_f32(mf, k_idx));
    if (isfinite(piv) && piv >= 0.0) B_piv_hi = eval_B_outward_warp(l_reg, u_reg, r, delta, piv);
  }
  if (lane == 0) {
    bool ok = isfinite(B0_hi) && isfinite(B_piv_hi);
    out_B_best[wg] = ok ? ((B_piv_hi < B0_hi) ? B_piv_hi : B0_hi) : __longlong_as_double(0x7FF0000000000000LL);
    out_valid[wg] = ok ? 1U : 0U;
  }
}

// Full Hardware-Outward FP32 Page Kernel (1 KiB/page HBM, 64x Ampere ALU rate!)
// VARIANT: 0=M0, 2=M2a_Bitonic, 3=M2b_Ballot32, 4=M3_AstraMean_Pure, 5=M4a_S8, 6=M4b_S16, 7=M4c_S32, 8=M4d_RegMed4
template <int VARIANT>
__global__ void c2_page_bound_f32_kernel(
    const float* __restrict__ l_all,
    const float* __restrict__ u_all,
    const float* __restrict__ r_all,
    const float* __restrict__ delta_all,
    int n_pages,
    float* __restrict__ out_B_best,
    uint8_t* __restrict__ out_valid) {
  const int wg = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
  const int lane = threadIdx.x & 31;
  if (wg >= n_pages) return;

  const float r = r_all[wg];
  const float delta = delta_all[wg];
  const float* l_p = l_all + size_t(wg) * 128U;
  const float* u_p = u_all + size_t(wg) * 128U;

  bool ok = isfinite(r) && (r >= 0.0f) && isfinite(delta) && (delta >= 0.0f);
  float l_reg[4], u_reg[4];
  #pragma unroll
  for (int q = 0; q < 4; ++q) {
    int idx = lane + q * 32;
    float li = l_p[idx], ui = u_p[idx];
    l_reg[q] = li; u_reg[q] = ui;
    if (!isfinite(li) || !isfinite(ui) || li < 0.0f || ui < li) ok = false;
  }
  if (__all_sync(0xFFFFFFFFu, ok) == 0) {
    if (lane == 0) { out_B_best[wg] = __int_as_float(0x7F800000); out_valid[wg] = 0U; }
    return;
  }

  float loc_u = 0.0f;
  #pragma unroll
  for (int q = 0; q < 4; ++q) loc_u = __fadd_ru(loc_u, u_reg[q]);
  float B0_hi = __fmul_ru(r, warp_sum_ru_f32(loc_u));
  if (!isfinite(B0_hi)) {
    if (lane == 0) { out_B_best[wg] = __int_as_float(0x7F800000); out_valid[wg] = 0U; }
    return;
  }

  float piv = 0.0f;
  float B_piv_hi = B0_hi;
  if constexpr (VARIANT == 0) {
    B_piv_hi = B0_hi;
  } else if constexpr (VARIANT == 2) {
    int k_idx = weighted_median_index_dev(double(r), double(delta), 128);
    if (k_idx >= 0) {
      float m_reg[4];
      #pragma unroll
      for (int q = 0; q < 4; ++q) m_reg[q] = 0.5f * l_reg[q] + 0.5f * u_reg[q];
      warp_bitonic_sort128_f32(m_reg, lane);
      piv = warp_sorted128_get_f32(m_reg, k_idx);
      B_piv_hi = eval_B_outward_warp_f32(l_reg, u_reg, r, delta, piv);
    }
  } else if constexpr (VARIANT == 3) {
    int k_idx = weighted_median_index_dev(double(r), double(delta), 128);
    if (k_idx >= 0) {
      float m_reg[4];
      #pragma unroll
      for (int q = 0; q < 4; ++q) m_reg[q] = 0.5f * l_reg[q] + 0.5f * u_reg[q];
      piv = warp_ballot_select128_f32(m_reg, k_idx);
      B_piv_hi = eval_B_outward_warp_f32(l_reg, u_reg, r, delta, piv);
    }
  } else if constexpr (VARIANT == 4) {
    if (r > 0.0f) {
      float loc_m = 0.0f;
      #pragma unroll
      for (int q = 0; q < 4; ++q) loc_m += (0.5f * l_reg[q] + 0.5f * u_reg[q]);
      float sum_m = warp_sum_rn_f32(loc_m);
      float sw = r / (r + delta);
      if (isfinite(sw) && isfinite(sum_m)) piv = sw * (sum_m * (1.0f / 128.0f));
      if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
    }
    B_piv_hi = eval_B_outward_warp_f32(l_reg, u_reg, r, delta, piv);
  } else if constexpr (VARIANT == 5 || VARIANT == 6 || VARIANT == 7) {
    constexpr int S = (VARIANT == 5) ? 8 : ((VARIANT == 6) ? 16 : 32);
    int ks = weighted_median_index_dev(double(r), double(delta), S);
    if (ks >= 0) {
      float sv = 0.0f;
      if (lane < S) {
        int stride = 128 / S;
        int idx = lane * stride + (stride >> 1);
        sv = 0.5f * l_p[idx] + 0.5f * u_p[idx];
      }
      float sorted_v = warp_bitonic_sort_S_f32(sv, lane, S);
      piv = __shfl_sync(0xFFFFFFFFu, sorted_v, ks);
      B_piv_hi = eval_B_outward_warp_f32(l_reg, u_reg, r, delta, piv);
    }
  } else if constexpr (VARIANT == 8) {
    int k32 = weighted_median_index_dev(double(r), double(delta), 32);
    if (k32 >= 0) {
      float a0 = 0.5f * l_reg[0] + 0.5f * u_reg[0];
      float a1 = 0.5f * l_reg[1] + 0.5f * u_reg[1];
      float a2 = 0.5f * l_reg[2] + 0.5f * u_reg[2];
      float a3 = 0.5f * l_reg[3] + 0.5f * u_reg[3];
      cswap_f(a0, a1, true); cswap_f(a2, a3, true);
      cswap_f(a0, a2, true); cswap_f(a1, a3, true);
      float lm = 0.5f * a1 + 0.5f * a2;
      float s32 = warp_bitonic_sort_S_f32(lm, lane, 32);
      piv = __shfl_sync(0xFFFFFFFFu, s32, k32);
      B_piv_hi = eval_B_outward_warp_f32(l_reg, u_reg, r, delta, piv);
    }
  }

  if (lane == 0) {
    bool ok_o = isfinite(B_piv_hi);
    out_B_best[wg] = ok_o ? ((B_piv_hi < B0_hi) ? B_piv_hi : B0_hi) : __int_as_float(0x7F800000);
    out_valid[wg] = ok_o ? 1U : 0U;
  }
}

}  // namespace lantern_c2_gpu

#endif
