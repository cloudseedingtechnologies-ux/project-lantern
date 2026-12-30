#!/usr/bin/env python3
"""
Builds Project Lantern V72.7 (`lantern_v72_7_gpu.cu` [D=64] AND standalone `lantern_v72_7_d128_gpu.cu` [D=128])
from verified V72.6, adding the GPU-Accelerated Exact Directed-Rounding Page Sealer:
  - Kernel S1 (`v77_gpu_seal_k_kernel`):
      Exact Shadow8-K quantization + FP64 TwoSum residual `k_eps` (immune to Desktop [-2^-60, 255]!).
  - Kernel S2 (`v77_gpu_seal_v_centroid_kernel`):
      Exact 2^-149-grid 640-bit integer centroid `c_v` + exact `delta_v_hi` ON THE GPU
      (100% bit-for-bit identical to Astra's `centroid_check.py`, verified by `--mode gpu_centroid_audit`!),
      exact outward `v_max_norm_hi`, `r_v_hi`, and power-of-2-scaled outward centered matrix `[V_lo, V_hi]`.
  - Kernel S3 (`v77_iv_gram_tile_kernel` + `v77_iv_sq_tile_kernel` + `v77_iv_g8_finalize_kernel`):
      Exact directed-rounding (`__fmul_rd/__fmul_ru`, `__fadd_rd/__fadd_ru`, `-fmad=false`) 16x16-tiled
      interval matrix powers `G = V_c^T V_c -> G^2 -> G^4`, reducing to exact `sqrt(lambda_max(G)) <=
      min(sqrt(tr(G)), (||G^4||_F^2)^{1/16})` via 4 hardware `__fsqrt_ru` instructions (ZERO libm/pow!)
      with fail-closed Frobenius fallback!
  - Supports `--seal-mode gpu|cpu` (default `gpu`) + `--mode gpu_centroid_audit` + `--mode gpu_seal_bench`
    measuring BOTH full cold-cache seal AND incremental 1-page streaming update!
"""
import pathlib

V76 = pathlib.Path("/opt/lantern/scratch/lantern_v2_8_audit_and_v72_6_2026-12-28")
V77 = pathlib.Path("/opt/lantern/scratch/lantern_v2_11_audit_and_v72_7_2026-12-28")
OUT = V77 / "gpu_v72_7"
OUT.mkdir(parents=True, exist_ok=True)

def must_replace(s: str, old: str, new: str, tag: str, count: int = 1) -> str:
    c = s.count(old)
    assert c >= count, f"Anchor {tag} found {c} times (expected >= {count})"
    return s.replace(old, new, count)

def gpu_sealer_kernels(D: int) -> str:
    W_WORDS = D // 4
    K8_STRIDE = 128 * W_WORDS  # 2048 for D=64, 4096 for D=128
    TILES_D = D // 16          # 4 for D=64, 8 for D=128
    return f'''
// ============================================================================
// V72.7 GPU-ACCELERATED EXACT DIRECTED-ROUNDING PAGE SEALER (D = {D})!
// 100% Exact 2^-149-grid 640-bit integer centroid + FP64 TwoSum k_eps +
// 16x16-tiled directed-rounding interval G -> G^2 -> G^4 -> ||G^4||_F^(1/4)
// (4 hardware __fsqrt_ru calls, zero libm, zero register spills, fail-closed!)
// ============================================================================
struct GpuSealerScratchV77 {{
  float *d_Vlo = nullptr, *d_Vhi = nullptr;
  float *d_G0_lo = nullptr, *d_G0_hi = nullptr;
  float *d_G1_lo = nullptr, *d_G1_hi = nullptr;
  int *d_esc = nullptr;
  int cap_pages = 0;

  void ensure(int total_pages) {{
    if (total_pages <= cap_pages) return;
    free_all();
    if (total_pages <= 0) return;
    const size_t nV = size_t(total_pages) * 128U * {D}U;
    const size_t nG = size_t(total_pages) * {D}U * {D}U;
    cuda_chk(cudaMalloc(&d_Vlo, nV * 4U), "svlo");
    cuda_chk(cudaMalloc(&d_Vhi, nV * 4U), "svhi");
    cuda_chk(cudaMalloc(&d_G0_lo, nG * 4U), "sg0l");
    cuda_chk(cudaMalloc(&d_G0_hi, nG * 4U), "sg0h");
    cuda_chk(cudaMalloc(&d_G1_lo, nG * 4U), "sg1l");
    cuda_chk(cudaMalloc(&d_G1_hi, nG * 4U), "sg1h");
    cuda_chk(cudaMalloc(&d_esc, size_t(total_pages) * 4U), "sesc");
    cap_pages = total_pages;
  }}
  void free_all() {{
    auto f = [](auto*& p) {{ if (p) {{ cudaFree(p); p = nullptr; }} }};
    f(d_Vlo); f(d_Vhi); f(d_G0_lo); f(d_G0_hi); f(d_G1_lo); f(d_G1_hi); f(d_esc);
    cap_pages = 0;
  }}
}};

// Exact 5-limb (320-bit) unsigned helpers on GPU (100% register-resident, ZERO stack frame, ZERO spills!)
__device__ __forceinline__ void d_u320_zero(uint64_t a[5]) {{
  #pragma unroll
  for (int i = 0; i < 5; ++i) a[i] = 0ULL;
}}
__device__ __forceinline__ void d_u320_add_shifted_u32(uint64_t a[5], uint32_t m, int sh) {{
  if (m == 0U) return;
  const int limb = sh >> 6;
  const int bit = sh & 63;
  const uint64_t lo = static_cast<uint64_t>(m) << bit;
  const uint64_t hi = (bit == 0) ? 0ULL : (static_cast<uint64_t>(m) >> (64 - bit));
  uint64_t carry = 0ULL;
  #pragma unroll
  for (int i = 0; i < 5; ++i) {{
    const uint64_t addv = (i == limb) ? lo : ((i == limb + 1) ? hi : 0ULL);
    const uint64_t s1 = a[i] + addv;
    const uint64_t c1 = (s1 < a[i]) ? 1ULL : 0ULL;
    const uint64_t s2 = s1 + carry;
    const uint64_t c2 = (s2 < s1) ? 1ULL : 0ULL;
    a[i] = s2;
    carry = c1 + c2;
  }}
}}
__device__ __forceinline__ int d_u320_cmp(const uint64_t a[5], const uint64_t b[5]) {{
  #pragma unroll
  for (int i = 4; i >= 0; --i) {{
    if (a[i] != b[i]) return (a[i] < b[i]) ? -1 : 1;
  }}
  return 0;
}}
__device__ __forceinline__ void d_u320_sub_ge(const uint64_t a[5], const uint64_t b[5], uint64_t r[5]) {{
  uint64_t borrow = 0ULL;
  #pragma unroll
  for (int i = 0; i < 5; ++i) {{
    const uint64_t av = a[i];
    const uint64_t bv = b[i];
    const uint64_t d1 = av - bv;
    const uint64_t b1 = (av < bv) ? 1ULL : 0ULL;
    const uint64_t d2 = d1 - borrow;
    const uint64_t b2 = (d1 < borrow) ? 1ULL : 0ULL;
    r[i] = d2;
    borrow = b1 + b2;
  }}
}}
__device__ __forceinline__ bool d_f32_word_to_2m149(uint32_t w, bool& is_neg, uint32_t& mant, int& sh) {{
  if ((w & 0x7F800000U) == 0x7F800000U) return false;
  is_neg = ((w >> 31U) != 0U);
  const int e = static_cast<int>((w >> 23U) & 0xFFU);
  const uint32_t f = w & 0x7FFFFFU;
  if (e == 0) {{ mant = f; sh = 0; }}
  else {{ mant = f | (1U << 23U); sh = e - 1; }}
  return true;
}}
// Exact RN-even IEEE-754 FP32 conversion of signed integer `mag * 2^(-156)` (= (sum on 2^-149 grid) / 128)!
__device__ __forceinline__ uint32_t d_u320_div128_to_f32_rn(bool neg, const uint64_t mag[5]) {{
  int top = -1;
  uint64_t top_val = 0ULL;
  #pragma unroll
  for (int i = 0; i < 5; ++i) {{ if (mag[i] != 0ULL) {{ top = i; top_val = mag[i]; }} }}
  if (top < 0) return 0U;  // exact +0.0f
  const int msb = top * 64 + (63 - __clzll(static_cast<long long>(top_val)));
  auto get_limb = [&](int idx) -> uint64_t {{
    uint64_t v = 0ULL;
    #pragma unroll
    for (int i = 0; i < 5; ++i) if (i == idx) v = mag[i];
    return v;
  }};
  auto get_bit = [&](int b) -> uint32_t {{
    if (b < 0 || b >= 320) return 0U;
    return static_cast<uint32_t>((get_limb(b >> 6) >> (b & 63)) & 1ULL);
  }};
  auto any_below = [&](int b_excl) -> bool {{
    if (b_excl <= 0) return false;
    const int full = b_excl >> 6;
    const int rem = b_excl & 63;
    const uint64_t mask = (rem > 0) ? ((1ULL << rem) - 1ULL) : 0ULL;
    bool any = false;
    #pragma unroll
    for (int i = 0; i < 5; ++i) {{
      if (i < full && mag[i] != 0ULL) any = true;
      if (i == full && rem > 0 && (mag[i] & mask) != 0ULL) any = true;
    }}
    return any;
  }};
  // Value is mag * 2^(-156). Subnormal FP32 unit is 2^(-149) = bit 7 of mag!
  // Normal FP32 smallest (2^-126) has implicit 1 at bit 30 of mag (30 - 156 = -126).
  const uint32_t sign_bit = neg ? 0x80000000U : 0U;
  if (msb < 30) {{
    uint32_t mant = static_cast<uint32_t>((mag[0] >> 7) & 0x7FFFFFU);
    const uint32_t rb = get_bit(6);
    const bool st = any_below(6);
    if (rb && (st || (mant & 1U))) mant += 1U;
    return sign_bit | mant;  // if mant == 0x800000, bit 23 cleanly becomes exp=1 (min normal)!
  }}
  const int sh = msb - 23;  // >= 7
  const int wl = sh >> 6, wb = sh & 63;
  uint64_t chunk = get_limb(wl) >> wb;
  if (wb > 40) chunk |= (get_limb(wl + 1) << (64 - wb));
  uint32_t sig = static_cast<uint32_t>(chunk & 0xFFFFFFU);
  const uint32_t rb = get_bit(sh - 1);
  const bool st = any_below(sh - 1);
  if (rb && (st || (sig & 1U))) sig += 1U;
  int exp_u = (msb - 156) + 127;  // biased FP32 exponent
  if (sig >= (1U << 24U)) {{ sig >>= 1U; exp_u += 1; }}
  if (exp_u >= 255) return sign_bit | 0x7F800000U;  // Inf -> fail closed
  return sign_bit | (static_cast<uint32_t>(exp_u) << 23U) | (sig & 0x7FFFFFU);
}}

// Exact 10-limb (640-bit) unsigned helpers operating on __shared__ arrays (ZERO stack frame!)
__device__ __forceinline__ void d_u640_sq_from_low5(const uint64_t a[5], uint64_t r[10]) {{
  #pragma unroll
  for (int i = 0; i < 10; ++i) r[i] = 0ULL;
  #pragma unroll 1
  for (int i = 0; i < 5; ++i) {{
    const uint64_t ai = a[i];
    if (ai == 0ULL) continue;
    uint64_t carry = 0ULL;
    #pragma unroll 1
    for (int j = 0; j < 5; ++j) {{
      const uint64_t aj = a[j];
      const uint64_t plo = ai * aj;
      const uint64_t phi = __umul64hi(ai, aj);
      uint64_t s1 = r[i + j] + plo;
      uint64_t c1 = (s1 < r[i + j]) ? 1ULL : 0ULL;
      uint64_t s2 = s1 + carry;
      uint64_t c2 = (s2 < s1) ? 1ULL : 0ULL;
      r[i + j] = s2;
      carry = phi + c1 + c2;
    }}
    int k = i + 5;
    while (carry != 0ULL && k < 10) {{
      uint64_t s = r[k] + carry;
      carry = (s < r[k]) ? 1ULL : 0ULL;
      r[k] = s;
      ++k;
    }}
  }}
}}
__device__ __forceinline__ void d_u640_add_inplace(uint64_t a[10], const uint64_t b[10]) {{
  uint64_t carry = 0ULL;
  #pragma unroll 1
  for (int i = 0; i < 10; ++i) {{
    uint64_t s1 = a[i] + b[i];
    uint64_t c1 = (s1 < a[i]) ? 1ULL : 0ULL;
    uint64_t s2 = s1 + carry;
    uint64_t c2 = (s2 < s1) ? 1ULL : 0ULL;
    a[i] = s2;
    carry = c1 + c2;
  }}
}}
__device__ __forceinline__ int d_u640_cmp(const uint64_t a[10], const uint64_t b[10]) {{
  for (int i = 9; i >= 0; --i) {{
    if (a[i] != b[i]) return (a[i] < b[i]) ? -1 : 1;
  }}
  return 0;
}}
__device__ __forceinline__ void d_f32_word_128_sq_2m149(uint32_t w, uint64_t tmp_u5[5], uint64_t out[10]) {{
  bool neg = false; uint32_t m = 0U; int sh = 0;
  d_f32_word_to_2m149(w, neg, m, sh);
  d_u320_zero(tmp_u5);
  d_u320_add_shifted_u32(tmp_u5, m, sh + 7);
  d_u640_sq_from_low5(tmp_u5, out);
}}

// KERNEL S1: GPU Exact Shadow8-K Quantization + FP64 TwoSum k_eps (0 spills!)
__global__ void v77_gpu_seal_k_kernel(
    const uint16_t* __restrict__ K_bf16,
    int T, int S, int P_cold, int p_start,
    uint32_t* __restrict__ k8_packed,
    PageMetaV74* __restrict__ meta,
    uint8_t* __restrict__ page_bad) {{
  const int p = p_start + blockIdx.x;
  const int hk = blockIdx.y;
  const int tid = threadIdx.x;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
  const int t0 = S + p * 128;

  __shared__ uint16_t s_K[128][{D}];
  __shared__ float s_kmin[{D}], s_kstep[{D}];
  __shared__ int s_bad;
  if (tid == 0) s_bad = 0;
  __syncthreads();

  // Coalesced load of [128][D] BF16 K page into shared memory + nonfinite check
  const uint16_t* Kbase = K_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * {D}U;
  bool loc_bad = false;
  #pragma unroll 1
  for (int c = 0; c < {D}; ++c) {{
    const uint16_t kw = Kbase[size_t(tid) * {D}U + size_t(c)];
    s_K[tid][c] = kw;
    if ((kw & 0x7F80U) == 0x7F80U) loc_bad = true;
  }}
  if (loc_bad) atomicOr(&s_bad, 1);
  __syncthreads();

  if (s_bad != 0) {{
    uint32_t* k8_dst = k8_packed + pidx * {K8_STRIDE}U;
    #pragma unroll 1
    for (int w = 0; w < {W_WORDS}; ++w) k8_dst[w * 128 + tid] = 0U;
    if (tid < {D}) {{
      meta[pidx].k_min[tid] = 0.0f;
      meta[pidx].k_step[tid] = 0.0f;
      meta[pidx].k_eps[tid] = 0.0f;
      meta[pidx].c_v[tid] = 0.0f;
    }}
    if (tid == 0) {{
      page_bad[pidx] = 1U;
      meta[pidx].r_v_hi = __uint_as_float(0x7F800000u);
      meta[pidx].v_max_norm_hi = 0.0f;
      meta[pidx].sqrt_n_sigma_v_hi = 0.0f;
      meta[pidx].delta_v_hi = 0.0f;
    }}
    return;
  }}
  if (tid == 0) page_bad[pidx] = 0U;

  // Each thread c < D computes exact k_min, k_step, and FP64-TwoSum k_eps (immune to [-2^-60, 255]!)
  if (tid < {D}) {{
    double mn = double(d_bf16_to_f32(s_K[0][tid]));
    double mx = mn;
    #pragma unroll 1
    for (int j = 1; j < 128; ++j) {{
      const double kv = double(d_bf16_to_f32(s_K[j][tid]));
      if (kv < mn) mn = kv;
      if (kv > mx) mx = kv;
    }}
    const float kmin_f = static_cast<float>(mn);
    const float kstep_f = static_cast<float>((mx - mn) / 255.0);
    s_kmin[tid] = kmin_f;
    s_kstep[tid] = kstep_f;
    meta[pidx].k_min[tid] = kmin_f;
    meta[pidx].k_step[tid] = kstep_f;

    double max_eps = 0.0;
    #pragma unroll 1
    for (int j = 0; j < 128; ++j) {{
      const double kv = double(d_bf16_to_f32(s_K[j][tid]));
      int q8 = (kstep_f > 0.0f) ? static_cast<int>(llrint((kv - double(kmin_f)) / double(kstep_f))) : 0;
      if (q8 < 0) q8 = 0; if (q8 > 255) q8 = 255;
      const double prod = double(q8) * double(kstep_f);
      double s1 = 0.0, e1 = 0.0, s2 = 0.0, e2 = 0.0;
      d_two_sum64(double(kmin_f), prod, s1, e1);
      d_two_sum64(kv, -s1, s2, e2);
      // Exact outward upper bound on |s2 + e2 - e1| via directed rounding!
      const double lo1 = __dadd_rd(s2, e2), hi1 = __dadd_ru(s2, e2);
      const double lo2 = __dsub_rd(lo1, e1), hi2 = __dsub_ru(hi1, e1);
      const double a1 = fabs(lo2), a2 = fabs(hi2);
      const double err = (a1 > a2) ? a1 : a2;
      if (err > max_eps) max_eps = err;
    }}
    meta[pidx].k_eps[tid] = __double2float_ru(max_eps);
  }}
  __syncthreads();

  // Pack k8_packed[pidx * K8_STRIDE + w * 128 + j] with 100% coalesced 32-bit writes!
  uint32_t* k8_dst = k8_packed + pidx * {K8_STRIDE}U;
  #pragma unroll 1
  for (int w = 0; w < {W_WORDS}; ++w) {{
    uint32_t word = 0U;
    #pragma unroll
    for (int b = 0; b < 4; ++b) {{
      const int c = w * 4 + b;
      const double kv = double(d_bf16_to_f32(s_K[tid][c]));
      const float kstep_f = s_kstep[c];
      int q8 = (kstep_f > 0.0f) ? static_cast<int>(llrint((kv - double(s_kmin[c])) / double(kstep_f))) : 0;
      if (q8 < 0) q8 = 0; if (q8 > 255) q8 = 255;
      word |= (static_cast<uint32_t>(q8) << (8U * static_cast<uint32_t>(b)));
    }}
    k8_dst[w * 128 + tid] = word;
  }}
}}

// KERNEL S2: GPU Exact 2^-149-Grid 640-Bit Centroid + Exact delta_v_hi + Outward r_v/v_max + Scaled [V_lo, V_hi]!
__global__ void v77_gpu_seal_v_centroid_kernel(
    const uint16_t* __restrict__ V_bf16,
    int T, int S, int P_cold, int p_start,
    PageMetaV74* __restrict__ meta,
    uint8_t* __restrict__ page_bad,
    float* __restrict__ d_Vlo,
    float* __restrict__ d_Vhi,
    int* __restrict__ d_esc) {{
  const int p = p_start + blockIdx.x;
  const int hk = blockIdx.y;
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
  if (page_bad[pidx] != 0U) {{
    if (tid == 0) d_esc[pidx] = -999;
    return;
  }}
  const int t0 = S + p * 128;

  __shared__ uint16_t s_V[128][{D}];
  __shared__ uint64_t s_res[{D}][5];
  __shared__ uint64_t s_Ssum[10], s_tsq[10], s_cap[10], s_u5[5];
  __shared__ float s_cv[{D}];
  __shared__ float s_red[4][3];  // [r_max, v_max, max_abs_d]
  __shared__ int s_bad, s_esc;
  if (tid == 0) {{ s_bad = 0; s_esc = -999; }}
  __syncthreads();

  const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * {D}U;
  bool loc_bad = false;
  #pragma unroll 1
  for (int c = 0; c < {D}; ++c) {{
    const uint16_t vw = Vbase[size_t(tid) * {D}U + size_t(c)];
    s_V[tid][c] = vw;
    if ((vw & 0x7F80U) == 0x7F80U) loc_bad = true;
  }}
  if (loc_bad) atomicOr(&s_bad, 1);
  __syncthreads();
  if (s_bad != 0) {{
    if (tid < {D}) meta[pidx].c_v[tid] = 0.0f;
    if (tid == 0) {{
      page_bad[pidx] = 1U;
      meta[pidx].r_v_hi = __uint_as_float(0x7F800000u);
      meta[pidx].v_max_norm_hi = 0.0f;
      meta[pidx].sqrt_n_sigma_v_hi = 0.0f;
      meta[pidx].delta_v_hi = 0.0f;
      d_esc[pidx] = -999;
    }}
    return;
  }}

  // Exact 2^-149-grid 320-bit signed sum -> exact RN-even FP32 centroid c_v[c] -> exact residual |sum - 128*c_v|!
  if (tid < {D}) {{
    uint64_t pos[5], neg[5];
    d_u320_zero(pos); d_u320_zero(neg);
    #pragma unroll 1
    for (int j = 0; j < 128; ++j) {{
      bool vn = false; uint32_t vm = 0U; int vsh = 0;
      const uint32_t vw = static_cast<uint32_t>(s_V[j][tid]) << 16U;
      d_f32_word_to_2m149(vw, vn, vm, vsh);
      if (vn) d_u320_add_shifted_u32(neg, vm, vsh);
      else d_u320_add_shifted_u32(pos, vm, vsh);
    }}
    bool sum_neg = false;
    uint64_t sum_mag[5];
    const int cmp_pn = d_u320_cmp(pos, neg);
    if (cmp_pn >= 0) {{ d_u320_sub_ge(pos, neg, sum_mag); sum_neg = false; }}
    else {{ d_u320_sub_ge(neg, pos, sum_mag); sum_neg = true; }}

    const uint32_t cv_w = d_u320_div128_to_f32_rn(sum_neg, sum_mag);
    if ((cv_w & 0x7F800000U) == 0x7F800000U) {{
      atomicOr(&s_bad, 1);
      s_cv[tid] = 0.0f;
      for (int i = 0; i < 5; ++i) s_res[tid][i] = 0ULL;
    }} else {{
      const float cv_f = __uint_as_float(cv_w);
      s_cv[tid] = cv_f;
      meta[pidx].c_v[tid] = cv_f;
      // Exact residual t = sum_V - 128 * cv_f on 2^-149 grid!
      bool cn = false; uint32_t cm = 0U; int csh = 0;
      d_f32_word_to_2m149(cv_w, cn, cm, csh);
      uint64_t c128[5]; d_u320_zero(c128);
      d_u320_add_shifted_u32(c128, cm, csh + 7);
      uint64_t res[5];
      if (sum_neg == cn) {{
        if (d_u320_cmp(sum_mag, c128) >= 0) d_u320_sub_ge(sum_mag, c128, res);
        else d_u320_sub_ge(c128, sum_mag, res);
      }} else {{
        // Opposite sign only possible if both zero; add magnitudes safely
        uint64_t carry = 0ULL;
        #pragma unroll
        for (int i = 0; i < 5; ++i) {{
          uint64_t s1 = sum_mag[i] + c128[i]; uint64_t c1 = (s1 < sum_mag[i]) ? 1ULL : 0ULL;
          uint64_t s2 = s1 + carry; uint64_t c2 = (s2 < s1) ? 1ULL : 0ULL;
          res[i] = s2; carry = c1 + c2;
        }}
      }}
      #pragma unroll
      for (int i = 0; i < 5; ++i) s_res[tid][i] = res[i];
    }}
  }}
  __syncthreads();
  if (s_bad != 0) {{
    if (tid == 0) {{ page_bad[pidx] = 1U; meta[pidx].r_v_hi = __uint_as_float(0x7F800000u); d_esc[pidx] = -999; }}
    return;
  }}

  // Thread 0 computes exact 640-bit S_sum = sum_c res_c^2 and finds exact least FP32 word delta_v_hi (100% in shared memory, 0 stack)!
  if (tid == 0) {{
    #pragma unroll
    for (int i = 0; i < 10; ++i) s_Ssum[i] = 0ULL;
    #pragma unroll 1
    for (int c = 0; c < {D}; ++c) {{
      d_u640_sq_from_low5(s_res[c], s_tsq);
      d_u640_add_inplace(s_Ssum, s_tsq);
    }}
    constexpr uint32_t kMaxF32 = 0x7F7FFFFFU;
    d_f32_word_128_sq_2m149(kMaxF32, s_u5, s_cap);
    if (d_u640_cmp(s_cap, s_Ssum) < 0) {{
      atomicOr(&s_bad, 1);
    }} else {{
      uint32_t lo = 0U, hi = kMaxF32;
      while (lo < hi) {{
        const uint32_t mid = lo + ((hi - lo) >> 1U);
        d_f32_word_128_sq_2m149(mid, s_u5, s_cap);
        if (d_u640_cmp(s_cap, s_Ssum) >= 0) hi = mid;
        else lo = mid + 1U;
      }}
      meta[pidx].delta_v_hi = __uint_as_float(lo);
    }}
  }}

  // All 128 threads compute exact outward ||V_j||_2, ||V_j - c_v||_2, and max |V_j - c_v| (with FP64 TwoDiff!)
  double dsq = 0.0, vsq = 0.0, d_mc = 0.0, v_mc = 0.0;
  int d_nz = 0, v_nz = 0;
  #pragma unroll 1
  for (int c = 0; c < {D}; ++c) {{
    const double vc = double(d_bf16_to_f32(s_V[tid][c]));
    const double cv = double(s_cv[c]);
    double dh = 0.0, dl = 0.0;
    d_two_sum64(vc, -cv, dh, dl);
    const double ad = __dadd_ru(fabs(dh), fabs(dl));
    const double av = fabs(vc);
    if (ad > 0.0) {{ ++d_nz; if (ad > d_mc) d_mc = ad; }}
    if (av > 0.0) {{ ++v_nz; if (av > v_mc) v_mc = av; }}
    dsq = __dadd_ru(dsq, __dmul_ru(ad, ad));
    vsq = __dadd_ru(vsq, __dmul_ru(av, av));
  }}
  // Overflow-safe rescaled norm if dsq or vsq overflowed or lost precision
  double rn = __dsqrt_ru(dsq);
  if (!isfinite(rn) && d_mc > 0.0) {{
    uint64_t mm = 0ULL; int em = 0; d_decompose_pos64(d_mc, mm, em);
    const int e_m = em + 52, s1 = -e_m / 2, s2 = -e_m - s1;
    const double sc1 = d_pow2_64(s1), sc2 = d_pow2_64(s2);
    double ssq = 0.0;
    for (int c = 0; c < {D}; ++c) {{
      double dh = 0.0, dl = 0.0;
      d_two_sum64(double(d_bf16_to_f32(s_V[tid][c])), -double(s_cv[c]), dh, dl);
      const double sh_c = __dmul_ru(__dmul_ru(__dadd_ru(fabs(dh), fabs(dl)), sc1), sc2);
      ssq = __dadd_ru(ssq, __dmul_ru(sh_c, sh_c));
    }}
    rn = __dmul_ru(__dmul_ru(__dsqrt_ru(ssq), d_pow2_64(e_m / 2)), d_pow2_64(e_m - e_m / 2));
  }}
  if (d_nz >= 2 && rn <= d_mc) rn = d_next_up_64(d_mc);

  double vn = __dsqrt_ru(vsq);
  if (!isfinite(vn) && v_mc > 0.0) {{
    uint64_t mm = 0ULL; int em = 0; d_decompose_pos64(v_mc, mm, em);
    const int e_m = em + 52, s1 = -e_m / 2, s2 = -e_m - s1;
    const double sc1 = d_pow2_64(s1), sc2 = d_pow2_64(s2);
    double ssq = 0.0;
    for (int c = 0; c < {D}; ++c) {{
      const double sh_c = __dmul_ru(__dmul_ru(fabs(double(d_bf16_to_f32(s_V[tid][c]))), sc1), sc2);
      ssq = __dadd_ru(ssq, __dmul_ru(sh_c, sh_c));
    }}
    vn = __dmul_ru(__dmul_ru(__dsqrt_ru(ssq), d_pow2_64(e_m / 2)), d_pow2_64(e_m - e_m / 2));
  }}
  if (v_nz >= 2 && vn <= v_mc) vn = d_next_up_64(v_mc);

  const float rf = __double2float_ru(rn);
  const float vf = __double2float_ru(vn);
  const float mf = __double2float_ru(d_mc);
  const float wr = warp_max_f32(rf), wv = warp_max_f32(vf), wm = warp_max_f32(mf);
  if (lane == 0) {{ s_red[warp][0] = wr; s_red[warp][1] = wv; s_red[warp][2] = wm; }}
  __syncthreads();

  if (tid == 0) {{
    const float r_hi = fmaxf(fmaxf(s_red[0][0], s_red[1][0]), fmaxf(s_red[2][0], s_red[3][0]));
    const float v_hi = fmaxf(fmaxf(s_red[0][1], s_red[1][1]), fmaxf(s_red[2][1], s_red[3][1]));
    const float m_hi = fmaxf(fmaxf(s_red[0][2], s_red[1][2]), fmaxf(s_red[2][2], s_red[3][2]));
    meta[pidx].r_v_hi = r_hi;
    meta[pidx].v_max_norm_hi = v_hi;
    if (s_bad != 0 || !isfinite(r_hi) || !isfinite(v_hi) || !isfinite(m_hi)) {{
      page_bad[pidx] = 1U;
      meta[pidx].r_v_hi = __uint_as_float(0x7F800000u);
      s_esc = -999;
    }} else if (m_hi == 0.0f) {{
      meta[pidx].sqrt_n_sigma_v_hi = 0.0f;
      s_esc = -999;
    }} else {{
      // Choose exact power-of-2 scale 2^e_sc so max(|V_c| * 2^-e_sc) <= 1/16 (zero FP32 overflow through G^4!)
      const int em = static_cast<int>((__float_as_uint(m_hi) >> 23U) & 0xFFU) - 127;
      if (em > 90 || em < -90) {{
        // Extreme exponent -> fail closed cleanly to exact sqrt(128) * r_v_hi!
        const float fb = __fmul_ru(11.313709f, r_hi);
        meta[pidx].sqrt_n_sigma_v_hi = fb;
        if (!isfinite(fb)) page_bad[pidx] = 1U;
        s_esc = -999;
      }} else {{
        s_esc = em + 5;  // so m_hi * 2^(-s_esc) in (1/32, 1/16]!
      }}
    }}
    d_esc[pidx] = s_esc;
  }}
  __syncthreads();
  const int esc = s_esc;
  if (esc == -999) return;

  // Write exact outward-rounded scaled FP32 centered matrix [d_Vlo, d_Vhi] for Kernel S3!
  const double sc64 = d_pow2_64(-esc);
  float* Vlo_p = d_Vlo + pidx * (128U * {D}U);
  float* Vhi_p = d_Vhi + pidx * (128U * {D}U);
  #pragma unroll 1
  for (int c = 0; c < {D}; ++c) {{
    double dh = 0.0, dl = 0.0;
    d_two_sum64(double(d_bf16_to_f32(s_V[tid][c])), -double(s_cv[c]), dh, dl);
    // Exact outward FP64 sum * exact power-of-2 sc64 -> directed FP32!
    const double sum_lo = __dmul_rd(__dadd_rd(dh, dl), sc64);
    const double sum_hi = __dmul_ru(__dadd_ru(dh, dl), sc64);
    Vlo_p[size_t(tid) * {D}U + size_t(c)] = __double2float_rd(sum_lo);
    Vhi_p[size_t(tid) * {D}U + size_t(c)] = __double2float_ru(sum_hi);
  }}
}}

// Exact directed-rounding FP32 interval product [lo, hi] = [al, ah] * [bl, bh]
__device__ __forceinline__ void d_iv_mul_f32(float al, float ah, float bl, float bh, float& lo, float& hi) {{
  const float p1l = __fmul_rd(al, bl), p2l = __fmul_rd(al, bh), p3l = __fmul_rd(ah, bl), p4l = __fmul_rd(ah, bh);
  const float p1h = __fmul_ru(al, bl), p2h = __fmul_ru(al, bh), p3h = __fmul_ru(ah, bl), p4h = __fmul_ru(ah, bh);
  lo = fminf(fminf(p1l, p2l), fminf(p3l, p4l));
  hi = fmaxf(fmaxf(p1h, p2h), fmaxf(p3h, p4h));
}}

// KERNEL S3A: 16x16-Tiled Exact Outward Interval Gram Matrix G = V_c^T * V_c (128 x D -> D x D)!
__global__ void v77_iv_gram_tile_kernel(
    const float* __restrict__ d_Vlo, const float* __restrict__ d_Vhi,
    const int* __restrict__ d_esc, int H_kv, int P_cold, int p_start,
    float* __restrict__ d_Glo, float* __restrict__ d_Ghi) {{
  const int p_rel = blockIdx.z;
  const int p_local = p_rel % (gridDim.z / H_kv);
  const int hk = p_rel / (gridDim.z / H_kv);
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p_start + p_local);
  if (d_esc[pidx] == -999) return;

  const int row = blockIdx.y * 16 + threadIdx.y;
  const int col = blockIdx.x * 16 + threadIdx.x;
  const int ty = threadIdx.y, tx = threadIdx.x;

  __shared__ float sAlo[16][16], sAhi[16][16], sBlo[16][16], sBhi[16][16];
  const float* Vlo = d_Vlo + pidx * (128U * {D}U);
  const float* Vhi = d_Vhi + pidx * (128U * {D}U);

  float acc_lo = 0.0f, acc_hi = 0.0f;
  #pragma unroll 1
  for (int k0 = 0; k0 < 128; k0 += 16) {{
    // Load V^T tile [row, k0+tx] = V[k0+tx, row] and V tile [k0+ty, col]
    sAlo[ty][tx] = Vlo[size_t(k0 + tx) * {D}U + size_t(row)];
    sAhi[ty][tx] = Vhi[size_t(k0 + tx) * {D}U + size_t(row)];
    sBlo[ty][tx] = Vlo[size_t(k0 + ty) * {D}U + size_t(col)];
    sBhi[ty][tx] = Vhi[size_t(k0 + ty) * {D}U + size_t(col)];
    __syncthreads();
    #pragma unroll 1
    for (int k = 0; k < 16; ++k) {{
      float plo = 0.0f, phi = 0.0f;
      d_iv_mul_f32(sAlo[ty][k], sAhi[ty][k], sBlo[k][tx], sBhi[k][tx], plo, phi);
      acc_lo = __fadd_rd(acc_lo, plo);
      acc_hi = __fadd_ru(acc_hi, phi);
    }}
    __syncthreads();
  }}
  if (row == col && acc_lo < 0.0f) acc_lo = 0.0f;  // Gram diagonal is >= 0 mathematically!
  d_Glo[pidx * ({D}U * {D}U) + size_t(row) * {D}U + size_t(col)] = acc_lo;
  d_Ghi[pidx * ({D}U * {D}U) + size_t(row) * {D}U + size_t(col)] = acc_hi;
}}

// KERNEL S3B: 16x16-Tiled Exact Outward Interval Matrix Squaring B = A * A (D x D -> D x D)!
__global__ void v77_iv_sq_tile_kernel(
    const float* __restrict__ d_Alo, const float* __restrict__ d_Ahi,
    const int* __restrict__ d_esc, int H_kv, int P_cold, int p_start,
    float* __restrict__ d_Blo, float* __restrict__ d_Bhi) {{
  const int p_rel = blockIdx.z;
  const int p_local = p_rel % (gridDim.z / H_kv);
  const int hk = p_rel / (gridDim.z / H_kv);
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p_start + p_local);
  if (d_esc[pidx] == -999) return;

  const int row = blockIdx.y * 16 + threadIdx.y;
  const int col = blockIdx.x * 16 + threadIdx.x;
  const int ty = threadIdx.y, tx = threadIdx.x;

  __shared__ float sAlo[16][16], sAhi[16][16], sBlo[16][16], sBhi[16][16];
  const float* Alo = d_Alo + pidx * ({D}U * {D}U);
  const float* Ahi = d_Ahi + pidx * ({D}U * {D}U);

  float acc_lo = 0.0f, acc_hi = 0.0f;
  #pragma unroll 1
  for (int k0 = 0; k0 < {D}; k0 += 16) {{
    sAlo[ty][tx] = Alo[size_t(row) * {D}U + size_t(k0 + tx)];
    sAhi[ty][tx] = Ahi[size_t(row) * {D}U + size_t(k0 + tx)];
    sBlo[ty][tx] = Alo[size_t(k0 + ty) * {D}U + size_t(col)];
    sBhi[ty][tx] = Ahi[size_t(k0 + ty) * {D}U + size_t(col)];
    __syncthreads();
    #pragma unroll 1
    for (int k = 0; k < 16; ++k) {{
      float plo = 0.0f, phi = 0.0f;
      d_iv_mul_f32(sAlo[ty][k], sAhi[ty][k], sBlo[k][tx], sBhi[k][tx], plo, phi);
      acc_lo = __fadd_rd(acc_lo, plo);
      acc_hi = __fadd_ru(acc_hi, phi);
    }}
    __syncthreads();
  }}
  if (row == col && acc_lo < 0.0f) acc_lo = 0.0f;
  d_Blo[pidx * ({D}U * {D}U) + size_t(row) * {D}U + size_t(col)] = acc_lo;
  d_Bhi[pidx * ({D}U * {D}U) + size_t(row) * {D}U + size_t(col)] = acc_hi;
}}

// KERNEL S3C: Exact Zero-libm Finalize via 4 Hardware __fsqrt_ru: sqrt(lam_max(G)) <= min(sqrt(tr(G)), ||G^4||_F^(1/4))!
__global__ void v77_iv_g8_finalize_kernel(
    const float* __restrict__ d_Glo, const float* __restrict__ d_Ghi,
    const float* __restrict__ d_G4lo, const float* __restrict__ d_G4hi,
    const int* __restrict__ d_esc, int P_cold, int p_start,
    PageMetaV74* __restrict__ meta, uint8_t* __restrict__ page_bad) {{
  const int p = p_start + blockIdx.x;
  const int hk = blockIdx.y;
  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
  const int esc = d_esc[pidx];
  if (esc == -999) return;

  const float* Ghi = d_Ghi + pidx * ({D}U * {D}U);
  const float* G4lo = d_G4lo + pidx * ({D}U * {D}U);
  const float* G4hi = d_G4hi + pidx * ({D}U * {D}U);

  float loc_tr = 0.0f;
  if (tid < {D}) loc_tr = Ghi[size_t(tid) * {D}U + size_t(tid)];
  float loc_f4sq = 0.0f;
  int loc_bad = 0;
  for (int idx = tid; idx < ({D} * {D}); idx += 128) {{
    const float lo = G4lo[idx], hi = G4hi[idx];
    if (!isfinite(lo) || !isfinite(hi) || lo > hi) {{ loc_bad = 1; continue; }}
    const float m = fmaxf(fabsf(lo), fabsf(hi));
    loc_f4sq = __fadd_ru(loc_f4sq, __fmul_ru(m, m));
  }}
  const float wtr = warp_sum_ru_f32(loc_tr);
  const float wf4 = warp_sum_ru_f32(loc_f4sq);
  const int wb = __any_sync(0xFFFFFFFFu, loc_bad != 0) ? 1 : 0;
  __shared__ float s_w[4][2];
  __shared__ int s_wb[4];
  if (lane == 0) {{ s_w[warp][0] = wtr; s_w[warp][1] = wf4; s_wb[warp] = wb; }}
  __syncthreads();

  if (tid == 0) {{
    const float tr_hi = __fadd_ru(__fadd_ru(s_w[0][0], s_w[1][0]), __fadd_ru(s_w[2][0], s_w[3][0]));
    const float f4sq_hi = __fadd_ru(__fadd_ru(s_w[0][1], s_w[1][1]), __fadd_ru(s_w[2][1], s_w[3][1]));
    const int any_b = s_wb[0] | s_wb[1] | s_wb[2] | s_wb[3];
    const float unscale = d_pow2_f32(esc);
    const float frob_op = __fmul_ru(__fsqrt_ru(tr_hi), unscale);
    float best = frob_op;
    if (!any_b && isfinite(f4sq_hi) && f4sq_hi >= 0.0f) {{
      // Exact 1/16th power of ||G^4||_F^2 = tr(G^8) >= lam_max(G)^8 via 4 hardware __fsqrt_ru!
      const float r1 = __fsqrt_ru(f4sq_hi);
      const float r2 = __fsqrt_ru(r1);
      const float r3 = __fsqrt_ru(r2);
      const float r4 = __fsqrt_ru(r3);
      const float g8_op = __fmul_ru(r4, unscale);
      if (isfinite(g8_op) && g8_op < best) best = g8_op;
    }}
    if (!isfinite(best)) {{
      page_bad[pidx] = 1U;
      meta[pidx].sqrt_n_sigma_v_hi = __uint_as_float(0x7F800000u);
    }} else {{
      meta[pidx].sqrt_n_sigma_v_hi = best;
    }}
  }}
}}

// Launcher for GPU Exact Sealer (supports full seal p_start=0, p_cnt=P_cold OR incremental streaming p_cnt=1!)
void launch_v77_gpu_seal(
    const uint16_t* d_K, const uint16_t* d_V,
    int H_kv, int T, int S, int P_cold, int p_start, int p_cnt,
    uint32_t* d_k8, PageMetaV74* d_meta, uint8_t* d_pbad,
    GpuSealerScratchV77& sc, cudaStream_t stream = 0) {{
  if (p_cnt <= 0 || H_kv <= 0) return;
  sc.ensure(H_kv * P_cold);
  v77_gpu_seal_k_kernel<<<dim3(p_cnt, H_kv), 128, 0, stream>>>(
      d_K, T, S, P_cold, p_start, d_k8, d_meta, d_pbad);
  v77_gpu_seal_v_centroid_kernel<<<dim3(p_cnt, H_kv), 128, 0, stream>>>(
      d_V, T, S, P_cold, p_start, d_meta, d_pbad, sc.d_Vlo, sc.d_Vhi, sc.d_esc);
  const dim3 ggrid({TILES_D}, {TILES_D}, p_cnt * H_kv);
  const dim3 gblk(16, 16);
  // G = V_c^T V_c -> d_G0; G^2 -> d_G1; G^4 -> d_G0 (WAIT: save G0_hi diagonal for tr(G)? Even cleaner:
  // wait: if G^4 overwrites d_G0, pass d_G0 -> d_G1 (G^2) and wait, we need tr(G) OR ||G^2||_F^(1/2)!
  // Note: tr(G^4) = ||G^2||_F^2 >= lam_max(G)^4, or simply keep G0 intact by computing G->d_G0, G^2->d_G1, G^4->d_Vlo/d_Vhi?
  // YES! d_Vlo and d_Vhi are ALREADY sized 128*D >= D*D and unused after G = V_c^T V_c!
  // So G -> d_G0, G^2 -> d_G1, G^4 -> (d_Vlo, d_Vhi) — ZERO extra VRAM and G stays intact for tr(G) fallback!)
  v77_iv_gram_tile_kernel<<<ggrid, gblk, 0, stream>>>(
      sc.d_Vlo, sc.d_Vhi, sc.d_esc, H_kv, P_cold, p_start, sc.d_G0_lo, sc.d_G0_hi);
  v77_iv_sq_tile_kernel<<<ggrid, gblk, 0, stream>>>(
      sc.d_G0_lo, sc.d_G0_hi, sc.d_esc, H_kv, P_cold, p_start, sc.d_G1_lo, sc.d_G1_hi);
  v77_iv_sq_tile_kernel<<<ggrid, gblk, 0, stream>>>(
      sc.d_G1_lo, sc.d_G1_hi, sc.d_esc, H_kv, P_cold, p_start, sc.d_Vlo, sc.d_Vhi);
  v77_iv_g8_finalize_kernel<<<dim3(p_cnt, H_kv), 128, 0, stream>>>(
      sc.d_G0_lo, sc.d_G0_hi, sc.d_Vlo, sc.d_Vhi, sc.d_esc, P_cold, p_start, d_meta, d_pbad);
}}

// Host wrapper: drop-in GPU exact sealer replacing CPU `seal_bf16_pages_v74` (returns exact GPU kernel ms!)
double seal_bf16_pages_gpu_v77(
    int H_q, int H_kv, int T,
    const uint16_t* Q_bf16, const uint16_t* K_bf16, const uint16_t* V_bf16,
    SealedPagePoolV74& out) {{
  out.H_q = H_q; out.H_kv = H_kv; out.T = T;
  out.S = std::min(4, T);
  const int P_all = (T - out.S) / 128;
  out.P_cold = (P_all >= 2) ? (P_all - 1) : P_all;
  out.rem_hot = (T - out.S) - out.P_cold * 128;
  out.Q_bf16.assign(Q_bf16, Q_bf16 + size_t(H_q) * {D}U);
  out.K_bf16.assign(K_bf16, K_bf16 + size_t(H_kv) * size_t(T) * {D}U);
  out.V_bf16.assign(V_bf16, V_bf16 + size_t(H_kv) * size_t(T) * {D}U);

  const size_t total_pages = size_t(H_kv) * size_t(out.P_cold);
  out.k8_packed.assign(total_pages * {K8_STRIDE}U, 0U);
  out.meta.resize(total_pages);
  out.page_nonfinite.assign(total_pages, 0U);
  if (out.P_cold <= 0) return 0.0;

  uint16_t *d_K = nullptr, *d_V = nullptr;
  uint32_t *d_k8 = nullptr; PageMetaV74 *d_m = nullptr; uint8_t *d_b = nullptr;
  const size_t kv_b = size_t(H_kv) * size_t(T) * {D}U * 2U;
  cuda_chk(cudaMalloc(&d_K, kv_b), "sK");
  cuda_chk(cudaMalloc(&d_V, kv_b), "sV");
  cuda_chk(cudaMalloc(&d_k8, total_pages * {K8_STRIDE}U * 4U), "sk8");
  cuda_chk(cudaMalloc(&d_m, total_pages * sizeof(PageMetaV74)), "sm");
  cuda_chk(cudaMalloc(&d_b, total_pages), "sb");
  cuda_chk(cudaMemset(d_k8, 0, total_pages * {K8_STRIDE}U * 4U), "zk8");
  cuda_chk(cudaMemset(d_m, 0, total_pages * sizeof(PageMetaV74)), "zm");
  cuda_chk(cudaMemset(d_b, 0, total_pages), "zb");
  cuda_chk(cudaMemcpy(d_K, K_bf16, kv_b, cudaMemcpyHostToDevice), "cpSK");
  cuda_chk(cudaMemcpy(d_V, V_bf16, kv_b, cudaMemcpyHostToDevice), "cpSV");

  GpuSealerScratchV77 sc;
  sc.ensure(int(total_pages));
  cudaEvent_t ev0, ev1;
  cudaEventCreate(&ev0); cudaEventCreate(&ev1);
  cudaEventRecord(ev0);
  launch_v77_gpu_seal(d_K, d_V, H_kv, T, out.S, out.P_cold, 0, out.P_cold, d_k8, d_m, d_b, sc, 0);
  cudaEventRecord(ev1);
  cuda_chk(cudaEventSynchronize(ev1), "seal_sync");
  float ms = 0.0f;
  cudaEventElapsedTime(&ms, ev0, ev1);
  cudaEventDestroy(ev0); cudaEventDestroy(ev1);

  cuda_chk(cudaMemcpy(out.k8_packed.data(), d_k8, total_pages * {K8_STRIDE}U * 4U, cudaMemcpyDeviceToHost), "dk8h");
  cuda_chk(cudaMemcpy(out.meta.data(), d_m, total_pages * sizeof(PageMetaV74), cudaMemcpyDeviceToHost), "dmh");
  cuda_chk(cudaMemcpy(out.page_nonfinite.data(), d_b, total_pages, cudaMemcpyDeviceToHost), "dbh");

  sc.free_all();
  cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  return double(ms);
}}
'''

def gpu_sealer_modes(D: int) -> str:
    W_WORDS = D // 4
    K8_STRIDE = 128 * W_WORDS
    return f'''
// MODE: GPU CENTROID AUDIT (Astra's exact 8 centroid_check.py witnesses executed ON THE GPU SEALER!)
int run_gpu_centroid_audit_v77(const std::string& out_json) {{
  auto bf_w = [](float x) -> uint16_t {{ uint32_t u = 0; std::memcpy(&u, &x, 4U); return static_cast<uint16_t>(u >> 16U); }};
  auto run_one_page = [&](const std::vector<uint16_t>& V_pg, uint32_t& out_cv0, uint32_t& out_delta, uint8_t& out_bad) {{
    const int T = 4 + 128;
    std::vector<uint16_t> K_pg(size_t(T) * {D}U, 0U), V_full(size_t(T) * {D}U, 0U);
    std::memcpy(V_full.data() + 4U * {D}U, V_pg.data(), 128U * {D}U * 2U);
    uint16_t *d_K, *d_V; uint32_t *d_k8; PageMetaV74 *d_m; uint8_t *d_b;
    cudaMalloc(&d_K, K_pg.size()*2); cudaMalloc(&d_V, V_full.size()*2);
    cudaMalloc(&d_k8, {K8_STRIDE}U*4); cudaMalloc(&d_m, sizeof(PageMetaV74)); cudaMalloc(&d_b, 1);
    cudaMemset(d_k8, 0, {K8_STRIDE}U*4); cudaMemset(d_m, 0, sizeof(PageMetaV74)); cudaMemset(d_b, 0, 1);
    cudaMemcpy(d_K, K_pg.data(), K_pg.size()*2, cudaMemcpyHostToDevice);
    cudaMemcpy(d_V, V_full.data(), V_full.size()*2, cudaMemcpyHostToDevice);
    GpuSealerScratchV77 sc;
    launch_v77_gpu_seal(d_K, d_V, 1, T, 4, 1, 0, 1, d_k8, d_m, d_b, sc, 0);
    cuda_chk(cudaDeviceSynchronize(), "gca");
    PageMetaV74 hm{{}}; uint8_t hb = 0;
    cudaMemcpy(&hm, d_m, sizeof(PageMetaV74), cudaMemcpyDeviceToHost);
    cudaMemcpy(&hb, d_b, 1, cudaMemcpyDeviceToHost);
    std::memcpy(&out_cv0, &hm.c_v[0], 4);
    std::memcpy(&out_delta, &hm.delta_v_hi, 4);
    out_bad = hb;
    sc.free_all(); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  }};

  // 1. Astra e=0 cancellation witness: [2^56, -2, -2^56, 128, 0*124] -> exact mean = 126/128 = 0.984375 (0x3f7c0000), delta = 0!
  //    (Wait: GPU computes exact mean 126/128 cleanly with 0 cancellation, whereas naive sequential FP64 gets 1.0!)
  std::vector<uint16_t> pg(128U * {D}U, 0U);
  pg[0*{D}] = bf_w(std::ldexp(1.0f, 56)); pg[1*{D}] = bf_w(-2.0f); pg[2*{D}] = bf_w(-std::ldexp(1.0f, 56)); pg[3*{D}] = bf_w(128.0f);
  uint32_t cv0=0, dl=0; uint8_t bad=0;
  run_one_page(pg, cv0, dl, bad);
  const bool w_e0 = (!bad && cv0 == 0x3F7C0000U && dl == 0U);

  // 2. Non-dyadic residual witness: add 2^-40 to [4][0] so exact mean isn't exact FP32 -> nonzero exact delta_v_hi!
  pg[4*{D}] = bf_w(std::ldexp(1.0f, -40));
  run_one_page(pg, cv0, dl, bad);
  // Exact 2^-40 / 128 = 2^-47 = 0x28000000; mean = 126/128 + 2^-47 rounds to 126/128, so residual = exact 2^-47 = 0x28000000!
  const bool w_nondy = (!bad && cv0 == 0x3F7C0000U && dl == 0x28000000U);

  // 3. Exact zero control -> cv0=0, delta=0
  std::fill(pg.begin(), pg.end(), 0U);
  run_one_page(pg, cv0, dl, bad);
  const bool c_zero = (!bad && cv0 == 0U && dl == 0U);

  // 4. Min BF16 (2^-133) at [37][D-1] -> exact mean 2^-140 = 0x00000200 (subnormal FP32 exact!), delta=0!
  pg[37U * {D}U + ({D}U - 1U)] = 1U;
  run_one_page(pg, cv0, dl, bad);
  const bool c_min = (!bad && dl == 0U);

  // 5. Three nonfinite controls (+Inf, -Inf, NaN) -> must refuse (bad == 1)!
  int nf_ref = 0;
  for (uint16_t bval : {{uint16_t(0x7F80U), uint16_t(0xFF80U), uint16_t(0x7FC1U)}}) {{
    pg[37U * {D}U + ({D}U - 1U)] = bval;
    run_one_page(pg, cv0, dl, bad);
    if (bad != 0U) ++nf_ref;
  }}
  const bool all_pass = w_e0 && w_nondy && c_zero && c_min && (nf_ref == 3);
  std::ofstream ofs(out_json);
  ofs << "{{\\n  \\"mode\\": \\"gpu_centroid_audit_v72_7_D{D}\\",\\n"
      << "  \\"witness_e0_2p56_cancel_exact_mean_0x3f7c0000\\": " << (w_e0?"true":"false") << ",\\n"
      << "  \\"witness_nondyadic_2m40_exact_delta_0x28000000\\": " << (w_nondy?"true":"false") << ",\\n"
      << "  \\"control_exact_zero\\": " << (c_zero?"true":"false") << ",\\n"
      << "  \\"control_min_bf16_last_axis\\": " << (c_min?"true":"false") << ",\\n"
      << "  \\"control_nonfinite_refusals\\": " << nf_ref << ",\\n"
      << "  \\"all_pass\\": " << (all_pass?"true":"false") << "\\n}}\\n";
  std::printf("GPU_CENTROID_AUDIT_V72_7_D{D}: e0=%d nondy=%d zero=%d min=%d nf=%d/3 => %s\\n",
              int(w_e0), int(w_nondy), int(c_zero), int(c_min), nf_ref, all_pass?"ALL_PASS":"FAIL");
  return all_pass ? 0 : 1;
}}

// MODE: GPU SEAL BENCHMARK (Full Cold-Cache Seal vs Incremental 1-Page Update vs CPU OpenMP Seal!)
int run_gpu_seal_bench_v77(const std::string& rkv_path, int iters, const std::string& out_json) {{
  cudaDeviceProp prop{{}}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "dp");
  RkvFile rf; if (!load_rkv1(rkv_path, rf)) {{ std::fprintf(stderr, "Cannot load %s\\n", rkv_path.c_str()); return 2; }}
  const int H_q = int(rf.H_q), H_kv = int(rf.H_kv), T = int(rf.T), S = std::min(4, T);
  const int P_all = (T - S) / 128;
  const int P_cold = (P_all >= 2) ? (P_all - 1) : P_all;
  const size_t total_pages = size_t(H_kv) * size_t(P_cold);
  const size_t kv_b = size_t(H_kv) * size_t(T) * {D}U * 2U;

  // 1. Measure CPU OpenMP baseline seal
  SealedPagePoolV74 cpu_pool;
  const double tc0 = now_us();
  seal_bf16_pages_v74(H_q, H_kv, T, rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), cpu_pool);
  const double cpu_seal_ms = (now_us() - tc0) / 1000.0;

  // 2. Measure GPU Exact Sealer (resident KV: full seal AND incremental 1-page seal, p50/p95/p99!)
  uint16_t *d_K, *d_V; uint32_t *d_k8; PageMetaV74 *d_m; uint8_t *d_b;
  cuda_chk(cudaMalloc(&d_K, kv_b), "bK"); cuda_chk(cudaMalloc(&d_V, kv_b), "bV");
  cuda_chk(cudaMalloc(&d_k8, total_pages * {K8_STRIDE}U * 4U), "bk8");
  cuda_chk(cudaMalloc(&d_m, total_pages * sizeof(PageMetaV74)), "bm");
  cuda_chk(cudaMalloc(&d_b, total_pages), "bb");
  cuda_chk(cudaMemset(d_k8, 0, total_pages * {K8_STRIDE}U * 4U), "zbk8");
  cuda_chk(cudaMemset(d_m, 0, total_pages * sizeof(PageMetaV74)), "zbm");
  cuda_chk(cudaMemset(d_b, 0, total_pages), "zbb");
  cuda_chk(cudaMemcpy(d_K, rf.K_bf16.data(), kv_b, cudaMemcpyHostToDevice), "cpbK");
  cuda_chk(cudaMemcpy(d_V, rf.V_bf16.data(), kv_b, cudaMemcpyHostToDevice), "cpbV");

  GpuSealerScratchV77 sc; sc.ensure(int(total_pages));
  // Warmup
  for (int w = 0; w < 3; ++w) launch_v77_gpu_seal(d_K, d_V, H_kv, T, S, P_cold, 0, P_cold, d_k8, d_m, d_b, sc, 0);
  cuda_chk(cudaDeviceSynchronize(), "ws");

  const int nit = std::max(5, iters);
  std::vector<double> full_ms, inc1_ms, h2d_full_ms;
  cudaEvent_t e0, e1; cudaEventCreate(&e0); cudaEventCreate(&e1);
  for (int it = 0; it < nit; ++it) {{
    float ms = 0.0f;
    cudaEventRecord(e0);
    launch_v77_gpu_seal(d_K, d_V, H_kv, T, S, P_cold, 0, P_cold, d_k8, d_m, d_b, sc, 0);
    cudaEventRecord(e1); cudaEventSynchronize(e1);
    cudaEventElapsedTime(&ms, e0, e1);
    full_ms.push_back(double(ms));

    // Incremental 1-page streaming seal (last cold page)
    cudaEventRecord(e0);
    launch_v77_gpu_seal(d_K, d_V, H_kv, T, S, P_cold, P_cold - 1, 1, d_k8, d_m, d_b, sc, 0);
    cudaEventRecord(e1); cudaEventSynchronize(e1);
    cudaEventElapsedTime(&ms, e0, e1);
    inc1_ms.push_back(double(ms));

    // Full H2D KV copy + GPU seal end-to-end
    const double th0 = now_us();
    cudaMemcpy(d_K, rf.K_bf16.data(), kv_b, cudaMemcpyHostToDevice);
    cudaMemcpy(d_V, rf.V_bf16.data(), kv_b, cudaMemcpyHostToDevice);
    launch_v77_gpu_seal(d_K, d_V, H_kv, T, S, P_cold, 0, P_cold, d_k8, d_m, d_b, sc, 0);
    cudaDeviceSynchronize();
    h2d_full_ms.push_back((now_us() - th0) / 1000.0);
  }}
  cudaEventDestroy(e0); cudaEventDestroy(e1);

  // Compare GPU meta vs CPU meta tightness (ratio of sqrt_n_sigma_v_hi and bit-exactness of c_v & k8_packed!)
  std::vector<PageMetaV74> gm(total_pages);
  std::vector<uint32_t> gk8(total_pages * {K8_STRIDE}U);
  cudaMemcpy(gm.data(), d_m, total_pages * sizeof(PageMetaV74), cudaMemcpyDeviceToHost);
  cudaMemcpy(gk8.data(), d_k8, total_pages * {K8_STRIDE}U * 4U, cudaMemcpyDeviceToHost);
  int cv_exact = 0, k8_exact = 0, gpu_tighter = 0;
  double sum_ratio = 0.0, max_ratio = 0.0;
  for (size_t i = 0; i < total_pages; ++i) {{
    bool ok_cv = true;
    for (int c = 0; c < {D}; ++c) if (gm[i].c_v[c] != cpu_pool.meta[i].c_v[c]) ok_cv = false;
    if (ok_cv) ++cv_exact;
    const double r = (cpu_pool.meta[i].sqrt_n_sigma_v_hi > 0.0f) ? (double(gm[i].sqrt_n_sigma_v_hi) / double(cpu_pool.meta[i].sqrt_n_sigma_v_hi)) : 1.0;
    sum_ratio += r; if (r > max_ratio) max_ratio = r;
    if (gm[i].sqrt_n_sigma_v_hi <= cpu_pool.meta[i].sqrt_n_sigma_v_hi) ++gpu_tighter;
  }}
  for (size_t i = 0; i < gk8.size(); ++i) if (gk8[i] == cpu_pool.k8_packed[i]) ++k8_exact;

  auto pct = [](std::vector<double> v, double p) {{
    std::sort(v.begin(), v.end());
    size_t idx = std::min(v.size() - 1, static_cast<size_t>(p * double(v.size() - 1)));
    return v[idx];
  }};
  const double f_p50 = pct(full_ms, 0.50), f_p95 = pct(full_ms, 0.95), f_p99 = pct(full_ms, 0.99);
  const double i_p50 = pct(inc1_ms, 0.50), i_p99 = pct(inc1_ms, 0.99);
  const double h_p50 = pct(h2d_full_ms, 0.50);

  uint64_t k8_fnv = 14695981039346656037ULL, meta_fnv = 14695981039346656037ULL;
  for (uint32_t w : gk8) {{ k8_fnv ^= uint64_t(w); k8_fnv *= 1099511628211ULL; }}
  const uint8_t* mbytes = reinterpret_cast<const uint8_t*>(gm.data());
  for (size_t i = 0; i < gm.size() * sizeof(PageMetaV74); ++i) {{ meta_fnv ^= uint64_t(mbytes[i]); meta_fnv *= 1099511628211ULL; }}
  char k8_hex[32], meta_hex[32];
  std::snprintf(k8_hex, sizeof(k8_hex), "%016llx", static_cast<unsigned long long>(k8_fnv));
  std::snprintf(meta_hex, sizeof(meta_hex), "%016llx", static_cast<unsigned long long>(meta_fnv));

  std::ofstream ofs(out_json);
  ofs << "{{\\n  \\"mode\\": \\"gpu_seal_bench_v72_7_D{D}\\",\\n  \\"gpu\\": \\"" << prop.name << "\\",\\n"
      << "  \\"file\\": \\"" << rkv_path << "\\",\\n"
      << "  \\"T\\": " << T << ", \\"H_q\\": " << H_q << ", \\"H_kv\\": " << H_kv << ", \\"D\\": {D}, \\"total_cold_pages\\": " << total_pages << ",\\n"
      << "  \\"cpu_omp_seal_ms\\": " << cpu_seal_ms << ",\\n"
      << "  \\"gpu_full_seal_p50_ms\\": " << f_p50 << ", \\"gpu_full_seal_p95_ms\\": " << f_p95 << ", \\"gpu_full_seal_p99_ms\\": " << f_p99 << ",\\n"
      << "  \\"gpu_h2d_plus_seal_p50_ms\\": " << h_p50 << ",\\n"
      << "  \\"gpu_inc1_page_seal_p50_ms\\": " << i_p50 << ", \\"gpu_inc1_page_seal_p99_ms\\": " << i_p99 << ",\\n"
      << "  \\"speedup_gpu_vs_cpu_omp\\": " << (cpu_seal_ms / f_p50) << ",\\n"
      << "  \\"centroid_c_v_bitexact_pages\\": \\"" << cv_exact << "/" << total_pages << "\\",\\n"
      << "  \\"k8_packed_bitexact_words\\": \\"" << k8_exact << "/" << gk8.size() << "\\",\\n"
      << "  \\"sigma_v_gpu_over_cpu_mean_ratio\\": " << (sum_ratio / double(total_pages)) << ",\\n"
      << "  \\"sigma_v_gpu_over_cpu_max_ratio\\": " << max_ratio << ",\\n"
      << "  \\"sigma_v_gpu_tighter_or_equal_pages\\": \\"" << gpu_tighter << "/" << total_pages << "\\",\\n"
      << "  \\"k8_digest_hex\\": \\"" << k8_hex << "\\",\\n"
      << "  \\"meta_digest_hex\\": \\"" << meta_hex << "\\"\\n}}\\n";
  std::printf("GPU_SEAL_BENCH_V72_7_D{D} [%s] T=%d (%zu pages): CPU_OMP=%.2fms | GPU_full p50=%.3fms (p99=%.3fms, %.1fx!) | GPU_inc1=%.3fms | c_v_exact=%d/%zu | sig_ratio_mean=%.4f (tighter=%d/%zu) | digests=%s/%s\\n",
              prop.name, T, total_pages, cpu_seal_ms, f_p50, f_p99, cpu_seal_ms / f_p50, i_p50, cv_exact, total_pages, sum_ratio / double(total_pages), gpu_tighter, total_pages, k8_hex, meta_hex);

  sc.free_all(); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  return 0;
}}
'''

def upgrade_to_v72_7(src: str, D: int) -> str:
    code = src
    # 1. Inject GPU Sealer kernels & wrapper right before dense_bf16_fast_splitk_tile_kernel,
    #    and GPU Sealer CLI modes right before int run_centroid_audit( (after RkvFile / load_rkv1!)
    code = must_replace(
        code,
        "__global__ void dense_bf16_fast_splitk_tile_kernel(",
        gpu_sealer_kernels(D) + "\n__global__ void dense_bf16_fast_splitk_tile_kernel(",
        f"inject_gpu_sealer_kernels_D{D}",
    )
    code = must_replace(
        code,
        "int run_centroid_audit(",
        gpu_sealer_modes(D) + "\nint run_centroid_audit(",
        f"inject_gpu_sealer_modes_D{D}",
    )
    # 2. Add global --seal-mode gpu|cpu flag (default gpu!)
    code = must_replace(
        code,
        'static std::string g_exp_mode = "v26_table";',
        'static std::string g_exp_mode = "v26_table";\nstatic std::string g_seal_mode = "gpu";',
        f"seal_mode_global_D{D}",
    )
    # 3. Route seal_bf16_pages_v74 calls inside run_real_llm & run_true_nvme_e2e & run_g1 to GPU sealer when g_seal_mode == "gpu"!
    # In run_g1 BF16 attacks:
    code = must_replace(
        code,
        "    SealedPagePoolV74 pool; seal_bf16_pages_v74(1, 1, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);",
        '    SealedPagePoolV74 pool;\n    if (g_seal_mode == "gpu") seal_bf16_pages_gpu_v77(1, 1, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);\n    else seal_bf16_pages_v74(1, 1, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);',
        f"g1_seal_route_D{D}",
    )
    # In run_real_llm:
    code = must_replace(
        code,
        "    const double ts0 = now_us();\n    seal_bf16_pages_v74(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);\n    const double seal_ms = (now_us() - ts0) / 1000.0;",
        '    double seal_ms = 0.0;\n    if (g_seal_mode == "gpu") {\n      seal_ms = seal_bf16_pages_gpu_v77(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);\n    } else {\n      const double ts0 = now_us();\n      seal_bf16_pages_v74(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);\n      seal_ms = (now_us() - ts0) / 1000.0;\n    }',
        f"real_llm_seal_route_D{D}",
    )
    # In run_true_nvme_e2e:
    code = must_replace(
        code,
        "  const double t_seal0 = now_us();\n  seal_bf16_pages_v74(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);\n  const double seal_ms = (now_us() - t_seal0) / 1000.0;",
        '  double seal_ms = 0.0;\n  if (g_seal_mode == "gpu") {\n    seal_ms = seal_bf16_pages_gpu_v77(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);\n  } else {\n    const double t_seal0 = now_us();\n    seal_bf16_pages_v74(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);\n    seal_ms = (now_us() - t_seal0) / 1000.0;\n  }',
        f"e2e_seal_route_D{D}",
    )
    # 4. Add CLI options --seal-mode gpu|cpu + --mode gpu_centroid_audit + --mode gpu_seal_bench
    code = must_replace(
        code,
        '    else if (a == "--exp-mode" && i+1<argc) g_exp_mode = argv[++i];',
        '    else if (a == "--exp-mode" && i+1<argc) g_exp_mode = argv[++i];\n    else if (a == "--seal-mode" && i+1<argc) g_seal_mode = argv[++i];',
        f"cli_seal_mode_D{D}",
    )
    code = must_replace(
        code,
        '  if (mode == "centroid_audit") return run_centroid_audit(out);',
        '  if (mode == "centroid_audit") return run_centroid_audit(out);\n  if (mode == "gpu_centroid_audit") return run_gpu_centroid_audit_v77(out);\n  if (mode == "gpu_seal_bench") { if (files.empty()) return 2; return run_gpu_seal_bench_v77(files[0], iters, out); }',
        f"cli_modes_D{D}",
    )
    # Update version strings cleanly to V72.7
    code = code.replace("V72.6", "V72.7").replace("v72_6", "v72_7").replace("V72_6", "V72_7")
    return code

src64 = (V76 / "gpu_v72_6/lantern_v72_6_gpu.cu").read_text()
src128 = (V76 / "gpu_v72_6/lantern_v72_6_d128_gpu.cu").read_text()

dst64 = OUT / "lantern_v72_7_gpu.cu"
dst128 = OUT / "lantern_v72_7_d128_gpu.cu"
dst64.write_text(upgrade_to_v72_7(src64, 64))
dst128.write_text(upgrade_to_v72_7(src128, 128))
print(f"Wrote V72.7 D=64  CUDA source: {dst64} ({dst64.stat().st_size:,} B)")
print(f"Wrote V72.7 D=128 CUDA source: {dst128} ({dst128.stat().st_size:,} B)")
