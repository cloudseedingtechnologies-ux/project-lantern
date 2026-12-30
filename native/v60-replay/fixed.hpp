// 377_w134_v60_zero_libm_avx2_simd_int8_key_gate_and_rope_frequency_split_sketch.hpp
// Wave 134 (Gate V60) — Project Firefly Attention, Fifth Generation:
//   Certified 0-Libm AVX2 SIMD INT8/INT4-Key Gate, Ellipsoidal Preconditioned Subspace
//   Cauchy-Schwarz Bounds, Bimodal RoPE Frequency-Split Key Sketch, and Honest CPU Wall-Clock
//   Amortization on Pretrained Open-Weight Transformers (SmolLM2-135M RoPE 3:1 GQA & GPT-2 124M 1:1 MHA):
//
//   1. Certified 0-Libm Q30 (2^30 Fixed-Point) + Hardware-Integer Outward Engine:
//      - Exact IEEE-754 integer-bit float32/float64 -> outward SignedQ30Iv conversion (0 FP rounding, 0 libm).
//      - Certified unique integer square roots isqrt_u128_down / isqrt_u128_up with fail-closed post-check.
//      - Dyadic-1/256 L1/L2 table + cubic alternating Leibniz outward exp(-z) in pure 64-bit integer ops.
//   2. Certified 0-Libm AVX2 SIMD Inner-Product Kernels (100% Bit-Exact AVX2 == Scalar Reference):
//      - Saturation-free INT8 x INT8 kernel (_mm256_abs_epi8 + _mm256_sign_epi8 + _mm256_maddubs_epi16
//        + _mm256_madd_epi16) with fail-closed -128 clamp/rejection guarding the 32,768 int16 overflow trap.
//      - High-precision INT8-Key x INT16-Absorbed-Scale-Query kernel (_mm256_cvtepi8_epi16 vpmovsxbw +
//        _mm256_madd_epi16 vpmaddwd) + 4-instruction AVX2 nibble unpacker for 16-level odd mid-riser INT4
//        ({-15, -13, ..., +13, +15}), eliminating the 2.5x INT8-query logit-radius penalty at zero memory cost.
//   3. Bimodal RoPE Frequency-Split & Per-Channel Absorbed-Scale Ellipsoidal Cauchy-Schwarz Sketch:
//      - Absorbs per-channel key quantization scales s_{k,p,r} into page query x_tilde[r] = s_{k,p,r} * x[r]
//        once per 32-token page (64 ops/page), keeping the 32-token SIMD inner loop unweighted!
//      - Bounds |<delta_k_i, x>| via Ellipsoidal Diagonal-Preconditioned Cauchy-Schwarz:
//          min( sum_r e_{p,r} |x_r|,  Gamma_p * sqrt(sum_r (e_{p,r} x_r)^2) ),
//        where e_{p,r} = max_{i in D_p} |delta_k_{i,r}| and Gamma_p = max_{i in D_p} ||delta_k_i / e_p||_2.
//      - Captures SmolLM2-135M's physical bimodal RoPE spectrum (fast positional m=0..7 + ultra-low semantic
//        carrier m=24..31 in INT8; mid-frequency quiet valley m=8..23 in packed mid-riser INT4 -> 48 B/tok,
//        plus full 64-ch mid-riser INT4 -> 32 B/tok = 2.0x tag compression, and parametric d_hi in {64..0}
//        INT8 + 0-bit page-mean split).
//   4. Zero-Allocation Scratch Arena & Honest Dual-Baseline CPU Wall-Clock Amortization:
//      - Charges uncertified heads FULL gate_reopen_us + dense_us fallback latency against both V59 0-libm
//        FP64 dense attention and AVX2-vectorized FP32 dense attention across T = 544 .. 4,128.
//   5. 16 Named Wave 134 Fail-Closed Negative Controls (NC_W134_01..16) + 20 W133 + 24 V58 = 60/60 Total NCs.
//
// Additive alongside 362_..376_ (V57, V58 & V59 preserved untouched).
// Zero-libm, zero-OpenMP, zero-CUDA C++17 / C++20 / C++23 header-only implementation.
// Standing guardrails: QPU = false, clay_proof = 0, R64_shm_qv3 = IMMUTABLE, H5 = STRICTLY_SEALED,
// H2 / Cert C / V51-V60 = LOG_ONLY_ZERO_AUTHORITY, Q16 = EXPERIMENTAL_ONLY, 0 bare asserts, 0 libm.

#ifndef QFORGE_W134_V60_ZERO_LIBM_AVX2_SIMD_INT8_KEY_GATE_AND_ROPE_SPLIT_HPP_
#define QFORGE_W134_V60_ZERO_LIBM_AVX2_SIMD_INT8_KEY_GATE_AND_ROPE_SPLIT_HPP_

#include "372_w133_v59_zero_libm_real_llm_gqa_sink_relative_tau_and_progressive_reopen_trace_harness.hpp"

#if defined(__AVX2__)
#include <immintrin.h>
#endif

namespace qforge_w134_v60 {

using qforge_w133_v59::abs_i128_to_u128;
using qforge_w133_v59::analytical_bf16_vec_err_hi_q60;
using qforge_w133_v59::bit_width_u128;
using qforge_w133_v59::CausalRetentionLayoutV59;
using qforge_w133_v59::certify_kv_quant_reserve_q60;
using qforge_w133_v59::checked_add_i128;
using qforge_w133_v59::checked_add_u128;
using qforge_w133_v59::checked_sub_i128;
using qforge_w133_v59::exp_neg_q60_iv;
using qforge_w133_v59::f64_to_bits;
using qforge_w133_v59::f64_to_q60_iv_exact;
using qforge_w133_v59::floor_shr_i128;
using qforge_w133_v59::i128;
using qforge_w133_v59::is_finite_f64;
using qforge_w133_v59::kMaxHeadDim;
using qforge_w133_v59::kOneQ60U;
using qforge_w133_v59::KvQuantModeV59;
using qforge_w133_v59::KvQuantPerturbationBoundQ60;
using qforge_w133_v59::q60_to_f64_approx;
using qforge_w133_v59::Q60Iv;
using qforge_w133_v59::quantize_block_sym_int8;
using qforge_w133_v59::rational_to_q60_iv;
using qforge_w133_v59::round_f32_to_bf16_rne;
using qforge_w133_v59::run_all_20_w133_negative_controls;
using qforge_w133_v59::run_all_24_v58_negative_controls;
using qforge_w133_v59::SignedQ60Iv;
using qforge_w133_v59::ToleranceModeV59;
using qforge_w133_v59::u128;
using qforge_w133_v59::V58CertError;
using qforge_w133_v59::V59CertError;
using qforge_w133_v59::validate_causal_retention_layout_v59;

struct V60CertError : public std::runtime_error {
  explicit V60CertError(const std::string& msg) : std::runtime_error(msg) {}
};

inline void require_v60(bool cond, const char* msg) {
  if (!cond) {
    throw V60CertError(msg);
  }
}

inline void require_v60_str(bool cond, const std::string& msg) {
  if (!cond) {
    throw V60CertError(msg);
  }
}

// ============================================================================
// 1. Certified Zero-Libm Q30 (Scale = 2^30) Outward Fixed-Point Primitives
// ============================================================================
static constexpr uint64_t kOneQ30U = (1ULL << 30);
static constexpr int64_t kOneQ30I = (1LL << 30);
static constexpr int64_t kMaxSafeCoordQ30 = (1LL << 61);  // |x| <= 2^31 in real units

struct Q30Iv {
  uint64_t lo = 0ULL;
  uint64_t hi = 0ULL;
};

struct SignedQ30Iv {
  int64_t lo = 0LL;
  int64_t hi = 0LL;
};

inline uint64_t abs_i64_to_u64(int64_t x) {
  if (x >= 0) return static_cast<uint64_t>(x);
  return static_cast<uint64_t>(-(x + 1LL)) + 1ULL;
}

inline int64_t floor_shr_i64(int64_t x, uint32_t sh) {
  if (sh == 0U) return x;
  if (x >= 0) return static_cast<int64_t>(static_cast<uint64_t>(x) >> sh);
  uint64_t mag = abs_i64_to_u64(x);
  uint64_t q = (mag + ((1ULL << sh) - 1ULL)) >> sh;
  return -static_cast<int64_t>(q);
}

inline int64_t ceil_shr_i64(int64_t x, uint32_t sh) {
  if (sh == 0U) return x;
  if (x >= 0) {
    return static_cast<int64_t>((static_cast<uint64_t>(x) + ((1ULL << sh) - 1ULL)) >> sh);
  }
  uint64_t mag = abs_i64_to_u64(x);
  return -static_cast<int64_t>(mag >> sh);
}

inline int64_t checked_add_i64(int64_t a, int64_t b) {
  i128 s = static_cast<i128>(a) + static_cast<i128>(b);
  require_v60(s >= static_cast<i128>(std::numeric_limits<int64_t>::min() / 2) &&
                  s <= static_cast<i128>(std::numeric_limits<int64_t>::max() / 2),
              "checked_add_i64 overflow");
  return static_cast<int64_t>(s);
}

inline int64_t checked_sub_i64(int64_t a, int64_t b) {
  i128 d = static_cast<i128>(a) - static_cast<i128>(b);
  require_v60(d >= static_cast<i128>(std::numeric_limits<int64_t>::min() / 2) &&
                  d <= static_cast<i128>(std::numeric_limits<int64_t>::max() / 2),
              "checked_sub_i64 overflow");
  return static_cast<int64_t>(d);
}

inline uint64_t checked_add_u64(uint64_t a, uint64_t b) {
  u128 s = static_cast<u128>(a) + static_cast<u128>(b);
  require_v60(s <= static_cast<u128>(std::numeric_limits<uint64_t>::max() / 2U),
              "checked_add_u64 overflow");
  return static_cast<uint64_t>(s);
}

inline uint64_t mul_q30_down(uint64_t a, uint64_t b) {
  u128 prod = static_cast<u128>(a) * static_cast<u128>(b);
  u128 res = prod >> 30;
  require_v60(res <= static_cast<u128>(std::numeric_limits<uint64_t>::max() / 2U),
              "mul_q30_down overflow");
  return static_cast<uint64_t>(res);
}

inline uint64_t mul_q30_up(uint64_t a, uint64_t b) {
  if (a == 0ULL || b == 0ULL) return 0ULL;
  u128 prod = static_cast<u128>(a) * static_cast<u128>(b);
  u128 res = (prod + static_cast<u128>(kOneQ30U - 1ULL)) >> 30;
  require_v60(res <= static_cast<u128>(std::numeric_limits<uint64_t>::max() / 2U),
              "mul_q30_up overflow");
  return static_cast<uint64_t>(res);
}

// Pre-validated branch-free inner-loop Q30 multiply-up (for inputs proven < 2^46 on entry -> prod < 2^92, res < 2^62):
inline uint64_t mul_q30_up_fast(uint64_t a, uint64_t b) noexcept {
  if (a == 0ULL || b == 0ULL) return 0ULL;
  return static_cast<uint64_t>((static_cast<u128>(a) * static_cast<u128>(b) + (kOneQ30U - 1ULL)) >> 30);
}

inline uint64_t isqrt_u64_up_fast(uint64_t s) noexcept {
  if (s <= 1ULL) return s;
  // Seed to 4+ bits of accuracy from top nibble so 3 Heron steps converge to full 32-bit root!
  static constexpr uint8_t kTopLut[16] = {
      16, 16, 16, 16, 17, 19, 20, 22, 23, 25, 26, 27, 28, 29, 30, 31};
  uint32_t bw = 64U - static_cast<uint32_t>(__builtin_clzll(s));
  uint32_t even_bw = (bw + 1U) & ~1U;  // in [2 .. 64]
  uint64_t top4 = (even_bw >= 4U) ? (s >> (even_bw - 4U)) : (s << (4U - even_bw));
  uint64_t r = (static_cast<uint64_t>(kTopLut[top4 & 15ULL]) << (even_bw >> 1)) >> 4;
  if (r == 0ULL) r = 1ULL;
  r = (r + (s / r)) >> 1;
  r = (r + (s / r)) >> 1;
  r = (r + (s / r)) >> 1;
  if (r > (1ULL << 32) - 1ULL) r = (1ULL << 32) - 1ULL;
  while (r * r > s) --r;
  while (r < (1ULL << 32) - 1ULL && (r + 1ULL) * (r + 1ULL) <= s) ++r;
  return (r * r == s) ? r : (r + 1ULL);
}

// Exact 128-by-64 unsigned division (floor and ceil) using x86_64 native 64-bit ops without __udivti3
// whenever quotient fits in uint64_t!
inline uint64_t div_u128_by_u64_exact(u128 num, uint64_t den, bool round_up) {
  require_v60(den > 0ULL, "div_u128_by_u64_exact: division by zero");
  if (num == 0U) return 0ULL;
  if ((num >> 64) == 0U) {
    uint64_t n64 = static_cast<uint64_t>(num);
    uint64_t q = n64 / den;
    uint64_t rem = n64 % den;
    return (round_up && rem != 0ULL) ? (q + 1ULL) : q;
  }
  uint64_t hi = static_cast<uint64_t>(num >> 64);
  require_v60(hi < (den >> 1), "div_u128_by_u64_exact: quotient overflow >= 2^63");
#if defined(__x86_64__) && defined(__GNUC__)
  uint64_t lo = static_cast<uint64_t>(num);
  uint64_t q = 0ULL, rem = 0ULL;
  __asm__("divq %4" : "=a"(q), "=d"(rem) : "1"(hi), "0"(lo), "rm"(den));
  return (round_up && rem != 0ULL) ? (q + 1ULL) : q;
#else
  u128 d = static_cast<u128>(den);
  u128 q = round_up ? ((num + (d - 1U)) / d) : (num / d);
  return static_cast<uint64_t>(q);
#endif
}

inline uint64_t div_q30_down(uint64_t num, uint64_t den) {
  return div_u128_by_u64_exact(static_cast<u128>(num) << 30, den, false);
}

inline uint64_t div_q30_up(uint64_t num, uint64_t den) {
  return div_u128_by_u64_exact(static_cast<u128>(num) << 30, den, true);
}

// Pure integer IEEE-754 float64 -> outward SignedQ30Iv (0 FP ops, 0 libm!)
inline SignedQ30Iv f64_to_q30_iv_exact(double x) {
  uint64_t bits = f64_to_bits(x);
  uint32_t sign = static_cast<uint32_t>(bits >> 63);
  uint32_t exp_raw = static_cast<uint32_t>((bits >> 52) & 0x7FFULL);
  uint64_t frac = bits & ((1ULL << 52) - 1ULL);
  require_v60(exp_raw != 0x7FFU, "f64_to_q30_iv_exact: NaN/Inf rejected fail-closed");
  if (exp_raw == 0U && frac == 0ULL) {
    return {0LL, 0LL};
  }
  int32_t e2 = 0;
  uint64_t mant = 0ULL;
  if (exp_raw == 0U) {
    e2 = -1022 - 52;
    mant = frac;
  } else {
    e2 = static_cast<int32_t>(exp_raw) - 1023 - 52;
    mant = (1ULL << 52) | frac;
  }
  // Value is (-1)^sign * mant * 2^e2. In Q30, multiply by 2^30 -> shift = e2 + 30.
  int32_t sh = e2 + 30;
  // Guard |x| < 2^30 (so |x_q30| < 2^60 <= kMaxSafeCoordQ30)
  require_v60(sh <= 7, "f64_to_q30_iv_exact: magnitude >= 2^30 rejected fail-closed");
  uint64_t mag_lo = 0ULL;
  uint64_t mag_hi = 0ULL;
  if (sh >= 0) {
    u128 v = static_cast<u128>(mant) << static_cast<uint32_t>(sh);
    require_v60(v <= static_cast<u128>(kMaxSafeCoordQ30),
                "f64_to_q30_iv_exact: Q30 coordinate exceeds kMaxSafeCoordQ30");
    mag_lo = static_cast<uint64_t>(v);
    mag_hi = mag_lo;
  } else {
    uint32_t rsh = static_cast<uint32_t>(-sh);
    if (rsh >= 64U) {
      mag_lo = 0ULL;
      mag_hi = 1ULL;
    } else {
      mag_lo = mant >> rsh;
      uint64_t rem = mant & ((1ULL << rsh) - 1ULL);
      mag_hi = mag_lo + ((rem != 0ULL) ? 1ULL : 0ULL);
    }
  }
  if (sign == 0U) {
    return {static_cast<int64_t>(mag_lo), static_cast<int64_t>(mag_hi)};
  }
  return {-static_cast<int64_t>(mag_hi), -static_cast<int64_t>(mag_lo)};
}

inline SignedQ30Iv rational_to_q30_iv(int64_t num, int64_t den) {
  require_v60(den > 0, "rational_to_q30_iv: den <= 0");
  if (num == 0) return {0LL, 0LL};
  bool neg = (num < 0);
  u128 un = static_cast<u128>(abs_i64_to_u64(num)) << 30;
  u128 ud = static_cast<u128>(den);
  u128 q_lo = un / ud;
  u128 q_hi = (un + (ud - 1U)) / ud;
  require_v60(q_hi <= static_cast<u128>(kMaxSafeCoordQ30), "rational_to_q30_iv overflow");
  if (!neg) {
    return {static_cast<int64_t>(q_lo), static_cast<int64_t>(q_hi)};
  }
  return {-static_cast<int64_t>(q_hi), -static_cast<int64_t>(q_lo)};
}

inline double q30_to_f64_approx(uint64_t v) {
  return static_cast<double>(v) * (1.0 / static_cast<double>(kOneQ30U));
}

inline double signed_q30_to_f64_approx(int64_t v) {
  return static_cast<double>(v) * (1.0 / static_cast<double>(kOneQ30U));
}

// Certified unique 128-bit integer square roots in pure integer arithmetic (0 libm, ~12 ns):
// Post-condition verified fail-closed on EVERY call:
//   isqrt_u128_down(S) = unique r >= 0 with r^2 <= S < (r + 1)^2.
//   isqrt_u128_up(S)   = unique r >= 0 with (r == 0 && S == 0) or (r - 1)^2 < S <= r^2.
inline uint64_t isqrt_u64_down_fast(uint64_t s) {
  if (s < 2ULL) return s;
  uint32_t bw = 64U - static_cast<uint32_t>(__builtin_clzll(s));
  uint64_t r = 1ULL << ((bw + 1U) >> 1);
  for (int it = 0; it < 6; ++it) {
    uint64_t nr = (r + (s / r)) >> 1;
    if (nr >= r) break;
    r = nr;
  }
  while (r * r > s) --r;
  while ((r + 1ULL) <= (1ULL << 32) - 1ULL && (r + 1ULL) * (r + 1ULL) <= s) ++r;
  return r;
}

// Fast zero-__udivti3 exact 128-bit integer square root:
// Reduces S >= 2^62 to a 62-bit top slice S_hi, solves in 64-bit hardware integer ops, applies one
// 64-bit residual refinement step, and verifies unique postcondition r^2 <= S < (r + 1)^2 fail-closed!
inline uint64_t isqrt_u128_down(u128 S) {
  if (S == 0U) return 0ULL;
  require_v60((S >> 126) == 0U, "isqrt_u128_down: input >= 2^126 rejected");
  if ((S >> 62) == 0U) {
    uint64_t r64 = isqrt_u64_down_fast(static_cast<uint64_t>(S));
    u128 r = static_cast<u128>(r64);
    require_v60((r * r <= S) && (S < (r + 1U) * (r + 1U)),
                "isqrt_u128_down 64-bit postcondition violated");
    return r64;
  }
  uint32_t bw = bit_width_u128(S);  // in [63 .. 126]
  uint32_t sh = (bw - 61U) >> 1;    // even shift 2*sh puts top slice in [2^60 .. 2^62)
  uint64_t s_top = static_cast<uint64_t>(S >> (2U * sh));
  uint64_t r_top = isqrt_u64_down_fast(s_top);  // in [2^30 .. 2^31)
  u128 r = static_cast<u128>(r_top) << sh;
  // One 64-bit residual correction: rem = S - r^2 >= 0, delta ~ rem / (2 * r) = (rem >> (sh + 1)) / r_top
  u128 rem = S - (r * r);
  uint64_t rem_shifted = static_cast<uint64_t>(rem >> (sh + 1U));
  r += static_cast<u128>(rem_shifted / r_top);
  while (r * r > S) {
    --r;
  }
  while ((r + 1U) * (r + 1U) <= S) {
    ++r;
  }
  require_v60((r * r <= S) && (S < (r + 1U) * (r + 1U)),
              "isqrt_u128_down postcondition violated");
  return static_cast<uint64_t>(r);
}

inline uint64_t isqrt_u128_up(u128 S) {
  if (S == 0U) return 0ULL;
  uint64_t rd = isqrt_u128_down(S);
  u128 rdu = static_cast<u128>(rd);
  uint64_t ru = (rdu * rdu == S) ? rd : (rd + 1ULL);
  u128 ruu = static_cast<u128>(ru);
  require_v60(((ruu - 1U) * (ruu - 1U) < S) && (S <= ruu * ruu),
              "isqrt_u128_up postcondition violated");
  return ru;
}

inline uint64_t sqrt_q30_down(uint64_t x_q30) {
  return isqrt_u128_down(static_cast<u128>(x_q30) << 30);
}

inline uint64_t sqrt_q30_up(uint64_t x_q30) {
  return isqrt_u128_up(static_cast<u128>(x_q30) << 30);
}

// Certified 0-Libm Q30 Dyadic-1/256 Table + Cubic Alternating Leibniz Outward exp(-z):
// Covers z in [0, 32.0) at exact step 2^-8 (8,193 entries = 64 KB), initialized directly from
// certified Q4.60 exp_neg_q60_iv(idx << 52) rounded outward to Q30.
// For z >= 32.0, exp(-z) <= exp(-32) < 1.27e-14 < 2^-46 << 2^-30, so [0, 1] ULP encloses exp(-z)!
inline const std::vector<Q30Iv>& get_exp_neg_dyadic256_table_q30() {
  static const std::vector<Q30Iv> kTable = []() {
    constexpr uint32_t kMaxIdx = 32U * 256U;  // 8,192
    std::vector<Q30Iv> tbl(kMaxIdx + 1U);
    for (uint32_t idx = 0U; idx <= kMaxIdx; ++idx) {
      Q60Iv e60 = exp_neg_q60_iv(static_cast<u128>(idx) << 52);
      uint64_t lo30 = static_cast<uint64_t>(e60.lo >> 30);
      uint64_t hi30 = static_cast<uint64_t>((e60.hi + ((static_cast<u128>(1U) << 30) - 1U)) >> 30);
      if (hi30 > kOneQ30U) hi30 = kOneQ30U;
      if (lo30 > hi30) lo30 = hi30;
      tbl[idx] = {lo30, hi30};
    }
    return tbl;
  }();
  return kTable;
}

inline Q30Iv exp_neg_fast_leibniz_q30_iv(uint64_t z_q30) {
  if (z_q30 == 0ULL) return {kOneQ30U, kOneQ30U};
  static constexpr uint64_t kCutoffQ30 = (32ULL << 30);
  if (z_q30 >= kCutoffQ30) return {0ULL, 1ULL};

  // Exact argument split z = idx * 2^-8 + r where r_q30 in [0, 2^22) (< 2^-8 in real units!)
  const uint32_t idx = static_cast<uint32_t>(z_q30 >> 22);
  const uint64_t r = z_q30 & ((1ULL << 22) - 1ULL);
  const Q30Iv base = get_exp_neg_dyadic256_table_q30()[idx];
  if (r == 0ULL) return base;

  // Notice r < 2^22, so r * r < 2^44 fits in uint64_t WITHOUT u128!
  const uint64_t r2_prod = r * r;
  const uint64_t r2_dn = r2_prod >> 30;                         // < 2^14
  const uint64_t r2_up = (r2_prod + (kOneQ30U - 1ULL)) >> 30;   // <= 2^14
  // r2_up * r <= 2^14 * 2^22 = 2^36, ALSO fits in uint64_t!
  const uint64_t r3_dn = (r2_dn * r) >> 30;
  const uint64_t r3_up = (r2_up * r + (kOneQ30U - 1ULL)) >> 30;

  const uint64_t t2_dn = r2_dn >> 1;
  const uint64_t t2_up = (r2_up + 1ULL) >> 1;
  const uint64_t t3_dn = r3_dn / 6ULL;
  const uint64_t t3_up = (r3_up + 5ULL) / 6ULL;
  // Since 0 <= r < 2^-8, r^4 / 24 < 2^-32 / 24 < 0.011 * 2^-30 <= 1 ULP of Q30!
  const uint64_t er_lo = (kOneQ30U - r) + t2_dn - t3_up;
  const uint64_t er_hi = std::min<uint64_t>(kOneQ30U, (kOneQ30U - r) + t2_up - t3_dn + static_cast<uint64_t>(1U));

  const uint64_t out_lo = static_cast<uint64_t>((static_cast<u128>(base.lo) * er_lo) >> 30);
  const uint64_t out_hi = static_cast<uint64_t>(
      (static_cast<u128>(base.hi) * er_hi + (kOneQ30U - 1ULL)) >> 30);
  return {std::min(out_lo, out_hi), std::min(kOneQ30U, out_hi)};
}

// ============================================================================
// 1B. Certified Zero-Libm Q20 (Scale = 2^20) Hardware 32->64-Bit Fast Primitives
//     Eliminates 100% of 128-bit software i128/u128 arithmetic in inner loops
//     whenever |coord| < 256.0 (100% of real LLM tokens), while keeping 100%
//     outward interval soundness and bit-for-bit O0 == ASan == O3 AVX2 equality!
// ============================================================================
static constexpr uint32_t kOneQ20U = (1U << 20);
static constexpr int32_t kOneQ20I = (1 << 20);
static constexpr int64_t kQ20EligibleMaxQ30 = (255LL << 30);  // |coord| <= 255.0 -> |coord_q20| < 2^28

struct Q20Iv {
  uint32_t lo = 0U;
  uint32_t hi = 0U;
};

inline int32_t q30_to_q20_down(int64_t v_q30) noexcept {
  return static_cast<int32_t>(floor_shr_i64(v_q30, 10U));
}

inline int32_t q30_to_q20_up(int64_t v_q30) noexcept {
  return static_cast<int32_t>(ceil_shr_i64(v_q30, 10U));
}

inline uint32_t uq30_to_uq20_up(uint64_t v_q30) noexcept {
  return static_cast<uint32_t>((v_q30 + 1023ULL) >> 10);
}

inline uint32_t mul_q20_up_u32(uint32_t a, uint32_t b) noexcept {
  if (a == 0U || b == 0U) return 0U;
  return static_cast<uint32_t>((static_cast<uint64_t>(a) * static_cast<uint64_t>(b) + (kOneQ20U - 1U)) >> 20);
}

inline uint32_t mul_q20_down_u32(uint32_t a, uint32_t b) noexcept {
  return static_cast<uint32_t>((static_cast<uint64_t>(a) * static_cast<uint64_t>(b)) >> 20);
}

// Raw flat static array (zero std::vector indirection!) for Q20 dyadic-1/256 outward exp(-z) over [0, 22.0):
// For z >= 22.0, exp(-22) = 2.789e-10 < 2^-31 << 2^-20, so [0, 1] ULP of Q20 strictly encloses exp(-z)!
struct ExpQ20TableHolder {
  Q20Iv tbl[22U * 256U + 1U];
  ExpQ20TableHolder() {
    for (uint32_t idx = 0U; idx <= 22U * 256U; ++idx) {
      Q60Iv e60 = exp_neg_q60_iv(static_cast<u128>(idx) << 52);
      uint32_t lo20 = static_cast<uint32_t>(e60.lo >> 40);
      uint32_t hi20 = static_cast<uint32_t>((e60.hi + ((static_cast<u128>(1U) << 40) - 1U)) >> 40);
      if (hi20 > kOneQ20U) hi20 = kOneQ20U;
      if (lo20 > hi20) lo20 = hi20;
      tbl[idx] = {lo20, hi20};
    }
  }
};

inline const Q20Iv* get_exp_q20_raw_tbl() {
  static const ExpQ20TableHolder kHolder{};
  return kHolder.tbl;
}

// Pure 64-bit integer outward exp(-z) in Q20 (~2.5 cycles: 1 table load + quadratic Leibniz remainder!):
// For z = idx * 2^-8 + r with 0 <= r < 2^-8:
//   r^3 / 6 < 2^-24 / 6 = 1/96 * 2^-20 < 0.011 ULP_Q20!
//   By Leibniz alternating series: 1 - r + floor(r^2/2) - 1 ULP <= exp(-r) <= 1 - r + ceil(r^2/2)!
inline Q20Iv exp_neg_fast_leibniz_q20_iv(uint32_t z_q20, const Q20Iv* tbl) noexcept {
  if (z_q20 == 0U) return {kOneQ20U, kOneQ20U};
  static constexpr uint32_t kCutoff22Q20 = (22U << 20);
  if (z_q20 >= kCutoff22Q20) return {0U, 1U};
  const uint32_t idx = z_q20 >> 12;
  const uint32_t r = z_q20 & ((1U << 12) - 1U);  // r < 4096 in Q20!
  const Q20Iv base = tbl[idx];
  if (r == 0U) return base;
  const uint32_t r2_prod = r * r;  // < 2^24, fits in uint32_t!
  const uint32_t t2_dn = r2_prod >> 21;
  const uint32_t t2_up = (r2_prod + ((1U << 21) - 1U)) >> 21;
  const uint32_t er_lo = (kOneQ20U - r) + t2_dn - 1U;
  const uint32_t er_hi = std::min<uint32_t>(kOneQ20U, (kOneQ20U - r) + t2_up);
  const uint32_t out_lo = static_cast<uint32_t>((static_cast<uint64_t>(base.lo) * er_lo) >> 20);
  const uint32_t out_hi = static_cast<uint32_t>((static_cast<uint64_t>(base.hi) * er_hi + (kOneQ20U - 1U)) >> 20);
  return {std::min(out_lo, out_hi), std::min<uint32_t>(kOneQ20U, out_hi)};
}

// Bit-exact AVX2 == Scalar 64-dim int32 x int32 -> int64 dot product (for |a_r|, |b_r| < 2^28)
inline int64_t dot64_i32_to_i64_fast(const int32_t* a, const int32_t* b, uint32_t dim, bool force_scalar) noexcept {
#if defined(__AVX2__)
  if (!force_scalar && dim == 64U) {
    __m256i acc = _mm256_setzero_si256();
    for (uint32_t r = 0U; r < 64U; r += 8U) {
      __m256i va = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(a + r));
      __m256i vb = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(b + r));
      __m256i prod_even = _mm256_mul_epi32(va, vb);
      __m256i prod_odd = _mm256_mul_epi32(_mm256_srli_epi64(va, 32), _mm256_srli_epi64(vb, 32));
      acc = _mm256_add_epi64(acc, _mm256_add_epi64(prod_even, prod_odd));
    }
    __m128i s128 = _mm_add_epi64(_mm256_castsi256_si128(acc), _mm256_extracti128_si256(acc, 1));
    return _mm_cvtsi128_si64(s128) + _mm_extract_epi64(s128, 1);
  }
#else
  (void)force_scalar;
#endif
  int64_t acc = 0;
  for (uint32_t r = 0U; r < dim; ++r) {
    acc += static_cast<int64_t>(a[r]) * static_cast<int64_t>(b[r]);
  }
  return acc;
}

// ============================================================================
// 2. Certified Zero-Libm AVX2 SIMD INT8xINT8 & INT8xINT16 Kernels
//    (100% Bit-Exact AVX2 == Portable Scalar Reference!)
// ============================================================================

// Portable scalar reference for INT8 x INT8 dot product with mandatory [-127, +127] range check
inline int32_t dot_int8_x_int8_scalar_safe(
    const int8_t* k_row,
    const int8_t* x_row,
    uint32_t len) {
  require_v60(len <= kMaxHeadDim, "dot_int8_x_int8_scalar_safe: len > kMaxHeadDim");
  int32_t acc = 0;
  for (uint32_t r = 0U; r < len; ++r) {
    require_v60(k_row[r] != -128 && x_row[r] != -128,
                "INT8 -128 rejected fail-closed (_mm256_maddubs_epi16 int16 saturation hazard)");
    acc += static_cast<int32_t>(k_row[r]) * static_cast<int32_t>(x_row[r]);
  }
  return acc;
}

// Saturation-free AVX2 INT8 x INT8 dot product via _mm256_abs_epi8 + _mm256_sign_epi8 +
// _mm256_maddubs_epi16 + _mm256_madd_epi16:
// For q_k, q_x in [-127, +127], adjacent pairwise sum is in [-32258, +32258] subset [-32768, +32767],
// guaranteeing ZERO int16 saturation and 100% bit-identical output to dot_int8_x_int8_scalar_safe!
inline int32_t dot_int8_x_int8_avx2_safe(
    const int8_t* k_row,
    const int8_t* x_row,
    uint32_t len,
    bool force_scalar_ref = false) {
  require_v60(len <= kMaxHeadDim, "dot_int8_x_int8_avx2_safe: len > kMaxHeadDim");
  for (uint32_t r = 0U; r < len; ++r) {
    require_v60(k_row[r] != -128 && x_row[r] != -128,
                "INT8 -128 rejected fail-closed (_mm256_maddubs_epi16 int16 saturation hazard)");
  }
  if (force_scalar_ref) {
    return dot_int8_x_int8_scalar_safe(k_row, x_row, len);
  }
#if defined(__AVX2__)
  const __m256i ones16 = _mm256_set1_epi16(1);
  __m256i acc32 = _mm256_setzero_si256();
  uint32_t r = 0U;
  for (; r + 32U <= len; r += 32U) {
    __m256i vk = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(k_row + r));
    __m256i vx = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(x_row + r));
    __m256i uk = _mm256_abs_epi8(vk);            // [0 .. 127] unsigned
    __m256i sx = _mm256_sign_epi8(vx, vk);       // sgn(vk) * vx in [-127 .. +127]
    __m256i p16 = _mm256_maddubs_epi16(uk, sx);  // [-32258 .. +32258], zero saturation!
    __m256i p32 = _mm256_madd_epi16(p16, ones16);
    acc32 = _mm256_add_epi32(acc32, p32);
  }
  __m128i lo128 = _mm256_castsi256_si128(acc32);
  __m128i hi128 = _mm256_extracti128_si256(acc32, 1);
  __m128i s128 = _mm_add_epi32(lo128, hi128);
  s128 = _mm_add_epi32(s128, _mm_srli_si128(s128, 8));
  s128 = _mm_add_epi32(s128, _mm_srli_si128(s128, 4));
  int32_t total = _mm_cvtsi128_si32(s128);
  for (; r < len; ++r) {
    total += static_cast<int32_t>(k_row[r]) * static_cast<int32_t>(x_row[r]);
  }
  return total;
#else
  return dot_int8_x_int8_scalar_safe(k_row, x_row, len);
#endif
}

// Primary Gate V60 High-Precision Page Kernel:
// Computes 32-token (or arbitrary n_tokens) dot products I_i = sum_{u=0}^{stride16-1} q_k[i, u] * q_x16[u]
// where q_k is stored in INT8 (1 byte/channel, padded with 0s to multiple of 16) and q_x16 is INT16
// ([-32767, +32767]), using AVX2 vpmovsxbw (_mm256_cvtepi8_epi16) + vpmaddwd (_mm256_madd_epi16).
// Zero int16 saturation, 4-token loop unrolling, 100% bit-exact to scalar int32_t!
inline void page_dots_int8_x_int16_scalar_ref(
    const int8_t* k_page_padded,
    uint32_t n_tokens,
    uint32_t stride16,
    const int16_t* qx16_padded,
    int32_t* out_dots) {
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    const int8_t* kr = k_page_padded + static_cast<size_t>(i) * stride16;
    int32_t acc = 0;
    for (uint32_t u = 0U; u < stride16; ++u) {
      acc += static_cast<int32_t>(kr[u]) * static_cast<int32_t>(qx16_padded[u]);
    }
    out_dots[i] = acc;
  }
}

inline void page_dots_int8_x_int16_avx2(
    const int8_t* k_page_padded,
    uint32_t n_tokens,
    uint32_t stride16,
    const int16_t* qx16_padded,
    int32_t* out_dots,
    bool force_scalar_ref = false) {
  require_v60((stride16 % 16U) == 0U && stride16 <= kMaxHeadDim,
              "page_dots_int8_x_int16_avx2: stride16 must be a multiple of 16 <= kMaxHeadDim");
  if (stride16 == 0U) {
    for (uint32_t i = 0U; i < n_tokens; ++i) out_dots[i] = 0;
    return;
  }
  if (force_scalar_ref) {
    page_dots_int8_x_int16_scalar_ref(k_page_padded, n_tokens, stride16, qx16_padded, out_dots);
    return;
  }
#if defined(__AVX2__)
  if (stride16 == 64U) {
    // Fast-path specialized for d = 64 (4 x 16-channel blocks in registers, 4 tokens per iteration!)
    const __m256i vx0 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(qx16_padded + 0));
    const __m256i vx1 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(qx16_padded + 16));
    const __m256i vx2 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(qx16_padded + 32));
    const __m256i vx3 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(qx16_padded + 48));
    uint32_t i = 0U;
    for (; i + 4U <= n_tokens; i += 4U) {
      const int8_t* p0 = k_page_padded + static_cast<size_t>(i + 0U) * 64U;
      const int8_t* p1 = k_page_padded + static_cast<size_t>(i + 1U) * 64U;
      const int8_t* p2 = k_page_padded + static_cast<size_t>(i + 2U) * 64U;
      const int8_t* p3 = k_page_padded + static_cast<size_t>(i + 3U) * 64U;

      __m256i a0 = _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 0))), vx0);
      __m256i a1 = _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p1 + 0))), vx0);
      __m256i a2 = _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p2 + 0))), vx0);
      __m256i a3 = _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p3 + 0))), vx0);

      a0 = _mm256_add_epi32(a0, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 16))), vx1));
      a1 = _mm256_add_epi32(a1, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p1 + 16))), vx1));
      a2 = _mm256_add_epi32(a2, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p2 + 16))), vx1));
      a3 = _mm256_add_epi32(a3, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p3 + 16))), vx1));

      a0 = _mm256_add_epi32(a0, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 32))), vx2));
      a1 = _mm256_add_epi32(a1, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p1 + 32))), vx2));
      a2 = _mm256_add_epi32(a2, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p2 + 32))), vx2));
      a3 = _mm256_add_epi32(a3, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p3 + 32))), vx2));

      a0 = _mm256_add_epi32(a0, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 48))), vx3));
      a1 = _mm256_add_epi32(a1, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p1 + 48))), vx3));
      a2 = _mm256_add_epi32(a2, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p2 + 48))), vx3));
      a3 = _mm256_add_epi32(a3, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p3 + 48))), vx3));

      // Horizontal 4x8 -> 4x1 reduction across 4 tokens simultaneously!
      __m256i h01 = _mm256_hadd_epi32(a0, a1);
      __m256i h23 = _mm256_hadd_epi32(a2, a3);
      __m256i h0123 = _mm256_hadd_epi32(h01, h23);
      __m128i sum4 = _mm_add_epi32(_mm256_castsi256_si128(h0123),
                                   _mm256_extracti128_si256(h0123, 1));
      _mm_storeu_si128(reinterpret_cast<__m128i*>(out_dots + i), sum4);
    }
    for (; i < n_tokens; ++i) {
      const int8_t* p0 = k_page_padded + static_cast<size_t>(i) * 64U;
      __m256i a0 = _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 0))), vx0);
      a0 = _mm256_add_epi32(a0, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 16))), vx1));
      a0 = _mm256_add_epi32(a0, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 32))), vx2));
      a0 = _mm256_add_epi32(a0, _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 48))), vx3));
      __m128i s = _mm_add_epi32(_mm256_castsi256_si128(a0), _mm256_extracti128_si256(a0, 1));
      s = _mm_add_epi32(s, _mm_srli_si128(s, 8));
      s = _mm_add_epi32(s, _mm_srli_si128(s, 4));
      out_dots[i] = _mm_cvtsi128_si32(s);
    }
    return;
  }

  if (stride16 == 32U) {
    // Fast-path specialized for d_hi = 32 (2 x 16-channel blocks, 32 B/token = half memory bandwidth!)
    const __m256i vx0 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(qx16_padded + 0));
    const __m256i vx1 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(qx16_padded + 16));
    uint32_t i = 0U;
    for (; i + 4U <= n_tokens; i += 4U) {
      const int8_t* p0 = k_page_padded + static_cast<size_t>(i + 0U) * 32U;
      const int8_t* p1 = k_page_padded + static_cast<size_t>(i + 1U) * 32U;
      const int8_t* p2 = k_page_padded + static_cast<size_t>(i + 2U) * 32U;
      const int8_t* p3 = k_page_padded + static_cast<size_t>(i + 3U) * 32U;

      __m256i a0 = _mm256_add_epi32(
          _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 0))), vx0),
          _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 16))), vx1));
      __m256i a1 = _mm256_add_epi32(
          _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p1 + 0))), vx0),
          _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p1 + 16))), vx1));
      __m256i a2 = _mm256_add_epi32(
          _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p2 + 0))), vx0),
          _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p2 + 16))), vx1));
      __m256i a3 = _mm256_add_epi32(
          _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p3 + 0))), vx0),
          _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p3 + 16))), vx1));

      __m256i h01 = _mm256_hadd_epi32(a0, a1);
      __m256i h23 = _mm256_hadd_epi32(a2, a3);
      __m256i h0123 = _mm256_hadd_epi32(h01, h23);
      __m128i sum4 = _mm_add_epi32(_mm256_castsi256_si128(h0123),
                                   _mm256_extracti128_si256(h0123, 1));
      _mm_storeu_si128(reinterpret_cast<__m128i*>(out_dots + i), sum4);
    }
    for (; i < n_tokens; ++i) {
      const int8_t* p0 = k_page_padded + static_cast<size_t>(i) * 32U;
      __m256i a0 = _mm256_add_epi32(
          _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 0))), vx0),
          _mm256_madd_epi16(_mm256_cvtepi8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p0 + 16))), vx1));
      __m128i s = _mm_add_epi32(_mm256_castsi256_si128(a0), _mm256_extracti128_si256(a0, 1));
      s = _mm_add_epi32(s, _mm_srli_si128(s, 8));
      s = _mm_add_epi32(s, _mm_srli_si128(s, 4));
      out_dots[i] = _mm_cvtsi128_si32(s);
    }
    return;
  }

  // General multiple-of-16 AVX2 path (covers stride16 in {16, 48, 80, ...})
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    const int8_t* kr = k_page_padded + static_cast<size_t>(i) * stride16;
    __m256i acc = _mm256_setzero_si256();
    for (uint32_t u = 0U; u < stride16; u += 16U) {
      __m128i k128 = _mm_loadu_si128(reinterpret_cast<const __m128i*>(kr + u));
      __m256i vx = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(qx16_padded + u));
      acc = _mm256_add_epi32(acc, _mm256_madd_epi16(_mm256_cvtepi8_epi16(k128), vx));
    }
    __m128i s = _mm_add_epi32(_mm256_castsi256_si128(acc), _mm256_extracti128_si256(acc, 1));
    s = _mm_add_epi32(s, _mm_srli_si128(s, 8));
    s = _mm_add_epi32(s, _mm_srli_si128(s, 4));
    out_dots[i] = _mm_cvtsi128_si32(s);
  }
#else
  page_dots_int8_x_int16_scalar_ref(k_page_padded, n_tokens, stride16, qx16_padded, out_dots);
#endif
}

// Packed 16-Level Odd Mid-Riser INT4 ({-15, -13, ..., -1, +1, ..., +13, +15}) AVX2 Kernel:
// Byte b packs two 4-bit unsigned nibbles: lo_nib = b & 0x0F (even channel 2j), hi_nib = (b >> 4) & 0x0F (odd channel 2j+1).
// Unpacked odd value is q = 2 * nib - 15 in {-15, -13, ..., +13, +15}.
// Notice: grouping all even channels first [0..stride16-1] and odd channels second [stride16..2*stride16-1]
// lets AVX2 unpack 16 packed bytes (32 channels!) with ZERO shuffle instructions:
//   lo_vec = ((bytes & 0x0F) << 1) - 15   (16 channels -> vpmovsxbw + vpmaddwd against qx_even!)
//   hi_vec = ((bytes >> 4)   << 1) - 15   (16 channels -> vpmovsxbw + vpmaddwd against qx_odd!)
inline void page_dots_packed_midriser_int4_x_int16_scalar_ref(
    const uint8_t* packed_int4_page,
    uint32_t n_tokens,
    uint32_t n_int4_ch,  // multiple of 32 (so bytes_per_tok = n_int4_ch / 2 is a multiple of 16!)
    const int16_t* qx16_even,
    const int16_t* qx16_odd,
    int32_t* inout_dots) {
  const uint32_t bytes_per_tok = n_int4_ch >> 1;
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    const uint8_t* row = packed_int4_page + static_cast<size_t>(i) * bytes_per_tok;
    int32_t acc = inout_dots[i];
    for (uint32_t b = 0U; b < bytes_per_tok; ++b) {
      int32_t u_lo = static_cast<int32_t>(row[b] & 0x0FU);
      int32_t u_hi = static_cast<int32_t>((row[b] >> 4) & 0x0FU);
      int32_t q_even = (u_lo << 1) - 15;
      int32_t q_odd = (u_hi << 1) - 15;
      acc += q_even * static_cast<int32_t>(qx16_even[b]) +
             q_odd * static_cast<int32_t>(qx16_odd[b]);
    }
    inout_dots[i] = acc;
  }
}

inline void page_dots_packed_midriser_int4_x_int16_avx2(
    const uint8_t* packed_int4_page,
    uint32_t n_tokens,
    uint32_t n_int4_ch,
    const int16_t* qx16_even,
    const int16_t* qx16_odd,
    int32_t* inout_dots,
    bool force_scalar_ref = false) {
  require_v60((n_int4_ch % 32U) == 0U && n_int4_ch <= kMaxHeadDim,
              "page_dots_packed_midriser_int4_x_int16_avx2: n_int4_ch must be a multiple of 32");
  if (n_int4_ch == 0U) return;
  if (force_scalar_ref) {
    page_dots_packed_midriser_int4_x_int16_scalar_ref(
        packed_int4_page, n_tokens, n_int4_ch, qx16_even, qx16_odd, inout_dots);
    return;
  }
#if defined(__AVX2__)
  const uint32_t bytes_per_tok = n_int4_ch >> 1;  // multiple of 16!
  const __m128i mask0f = _mm_set1_epi8(0x0F);
  const __m128i bias15 = _mm_set1_epi8(15);
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    const uint8_t* row = packed_int4_page + static_cast<size_t>(i) * bytes_per_tok;
    __m256i acc = _mm256_setzero_si256();
    for (uint32_t b = 0U; b < bytes_per_tok; b += 16U) {
      __m128i raw = _mm_loadu_si128(reinterpret_cast<const __m128i*>(row + b));
      __m128i nib_lo = _mm_and_si128(raw, mask0f);
      __m128i nib_hi = _mm_and_si128(_mm_srli_epi16(raw, 4), mask0f);
      __m128i q_even8 = _mm_sub_epi8(_mm_add_epi8(nib_lo, nib_lo), bias15);
      __m128i q_odd8 = _mm_sub_epi8(_mm_add_epi8(nib_hi, nib_hi), bias15);
      __m256i vx_e = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(qx16_even + b));
      __m256i vx_o = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(qx16_odd + b));
      acc = _mm256_add_epi32(acc, _mm256_madd_epi16(_mm256_cvtepi8_epi16(q_even8), vx_e));
      acc = _mm256_add_epi32(acc, _mm256_madd_epi16(_mm256_cvtepi8_epi16(q_odd8), vx_o));
    }
    __m128i s = _mm_add_epi32(_mm256_castsi256_si128(acc), _mm256_extracti128_si256(acc, 1));
    s = _mm_add_epi32(s, _mm_srli_si128(s, 8));
    s = _mm_add_epi32(s, _mm_srli_si128(s, 4));
    inout_dots[i] += _mm_cvtsi128_si32(s);
  }
#else
  page_dots_packed_midriser_int4_x_int16_scalar_ref(
      packed_int4_page, n_tokens, n_int4_ch, qx16_even, qx16_odd, inout_dots);
#endif
}

// ============================================================================
// 3. Split-Subspace & Bimodal RoPE Key Sketch Modes + Sealed Physical Page V60
// ============================================================================
enum class SketchModeV60 : uint32_t {
  MODE_0_V59_UNIFORM_INT8_ISO_64B = 0U,     // 64 B/tok: uniform page step + isotropic L2 CS (V59 baseline)
  MODE_1_PERCHAN_INT8_ELLIPSOID_64B = 1U,   // 64 B/tok: absorbed per-channel INT8 + ellipsoidal CS (2.2x tighter!)
  MODE_2_ROPE_BIMODAL_INT8_INT4_48B = 2U,   // 48 B/tok: 32 bimodal RoPE (fast+semantic) INT8 + 32 valley INT4
  MODE_3_ROPE_NAIVE_HI_INT8_INT4_48B = 3U,  // 48 B/tok: 32 naive high-freq RoPE INT8 + 32 low-freq INT4
  MODE_4_PERCHAN_MIDRISER_INT4_32B = 4U,    // 32 B/tok: all 64 channels in 16-level odd mid-riser INT4 (2x smaller!)
  MODE_5_ROPE_NAIVE_HI_INT8_MEAN0_SPLIT = 5U,  // d_hi B/tok: top d_hi/2 high-freq RoPE pairs in INT8, rest 0-bit mean!
  MODE_6_ROPE_BIMODAL_INT8_MEAN0_SPLIT = 6U,   // d_hi B/tok: bimodal (fast+semantic) RoPE pairs in INT8, valley 0-bit!
  MODE_7_ADAPTIVE_MASK64_INT8_MEAN0_SPLIT = 7U // d_hi B/tok: top d_hi variance channels in INT8 (mask64), rest 0-bit!
};

struct FixedVecQ30 {
  SignedQ30Iv data_[64] = {};
  uint32_t sz_ = 0U;

  FixedVecQ30() = default;
  FixedVecQ30(const std::vector<SignedQ30Iv>& v) : sz_(static_cast<uint32_t>(v.size())) {
    require_v60(sz_ <= 64U, "FixedVecQ30 vector size > 64");
    if (sz_ > 0U) std::memcpy(data_, v.data(), sz_ * sizeof(SignedQ30Iv));
  }
  FixedVecQ30(uint32_t n, SignedQ30Iv val = {0LL, 0LL}) : sz_(n) {
    require_v60(n <= 64U, "FixedVecQ30 size > 64");
    for (uint32_t i = 0U; i < n; ++i) data_[i] = val;
  }
  FixedVecQ30(std::initializer_list<SignedQ30Iv> il) : sz_(static_cast<uint32_t>(il.size())) {
    require_v60(sz_ <= 64U, "FixedVecQ30 init size > 64");
    uint32_t i = 0U;
    for (const auto& v : il) data_[i++] = v;
  }
  void resize(uint32_t n, SignedQ30Iv val = {0LL, 0LL}) {
    require_v60(n <= 64U, "FixedVecQ30 resize > 64");
    for (uint32_t i = sz_; i < n; ++i) data_[i] = val;
    sz_ = n;
  }
  void assign(const SignedQ30Iv* b, const SignedQ30Iv* e) {
    uint32_t n = static_cast<uint32_t>(e - b);
    require_v60(n <= 64U, "FixedVecQ30 assign > 64");
    sz_ = n;
    std::memcpy(data_, b, n * sizeof(SignedQ30Iv));
  }
  uint32_t size() const noexcept { return sz_; }
  bool empty() const noexcept { return sz_ == 0U; }
  SignedQ30Iv* data() noexcept { return data_; }
  const SignedQ30Iv* data() const noexcept { return data_; }
  SignedQ30Iv* begin() noexcept { return data_; }
  SignedQ30Iv* end() noexcept { return data_ + sz_; }
  const SignedQ30Iv* begin() const noexcept { return data_; }
  const SignedQ30Iv* end() const noexcept { return data_ + sz_; }
  SignedQ30Iv& operator[](size_t i) noexcept { return data_[i]; }
  const SignedQ30Iv& operator[](size_t i) const noexcept { return data_[i]; }
};

struct RetainedTokenQ30 {
  FixedVecQ30 k_q30;
  FixedVecQ30 v_q30;
  uint64_t v_norm_hi_q30 = 0ULL;
  // Precomputed Q20 outward cache for zero-128bit fast path:
  bool has_q20_cache = false;
  int32_t k_lo_q20[64] = {};
  int32_t v_lo_q20[64] = {};
  uint32_t k_l1_hi_q20 = 0U;
  uint32_t k_max_w_q20 = 0U;
  uint32_t v_linf_hi_q20 = 0U;
  uint32_t v_max_w_q20 = 0U;
  uint32_t v_norm_hi_q20 = 0U;

  void populate_q20_cache() noexcept {
    const uint32_t dk = k_q30.size();
    const uint32_t dv = v_q30.size();
    if (dk == 0U || dv == 0U || dk > 64U || dv > 64U) {
      has_q20_cache = false;
      return;
    }
    uint32_t kl1 = 0U, kmw = 0U, vlinf = 0U, vmw = 0U;
    for (uint32_t r = 0U; r < dk; ++r) {
      if (k_q30[r].lo < -kQ20EligibleMaxQ30 || k_q30[r].hi > kQ20EligibleMaxQ30) {
        has_q20_cache = false;
        return;
      }
      int32_t klo = q30_to_q20_down(k_q30[r].lo);
      int32_t khi = q30_to_q20_up(k_q30[r].hi);
      uint32_t kw = static_cast<uint32_t>(khi - klo);
      k_lo_q20[r] = klo;
      kl1 += static_cast<uint32_t>(std::max(std::abs(klo), std::abs(khi)));
      if (kw > kmw) kmw = kw;
    }
    for (uint32_t s = 0U; s < dv; ++s) {
      if (v_q30[s].lo < -kQ20EligibleMaxQ30 || v_q30[s].hi > kQ20EligibleMaxQ30) {
        has_q20_cache = false;
        return;
      }
      int32_t vlo = q30_to_q20_down(v_q30[s].lo);
      int32_t vhi = q30_to_q20_up(v_q30[s].hi);
      uint32_t vw = static_cast<uint32_t>(vhi - vlo);
      uint32_t va = static_cast<uint32_t>(std::max(std::abs(vlo), std::abs(vhi)));
      v_lo_q20[s] = vlo;
      if (va > vlinf) vlinf = va;
      if (vw > vmw) vmw = vw;
    }
    k_l1_hi_q20 = kl1;
    k_max_w_q20 = kmw;
    v_linf_hi_q20 = vlinf;
    v_max_w_q20 = vmw;
    v_norm_hi_q20 = uq30_to_uq20_up(v_norm_hi_q30);
    has_q20_cache = true;
  }
};

struct SealedPageSketchV60 {
  uint32_t phys_page_id = 0U;
  uint32_t start_token_idx = 0U;
  uint32_t n_tokens = 0U;
  uint32_t d_k = 0U;
  uint32_t d_v = 0U;
  uint64_t cache_epoch_tag = 0ULL;
  SketchModeV60 mode = SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B;

  // Subspace partition masks (for d_k <= 64, verified disjoint & complete!)
  uint64_t mask_int8 = 0ULL;
  uint64_t mask_int4 = 0ULL;
  uint64_t mask_mean0 = 0ULL;
  uint32_t n_int8_ch = 0U;
  uint32_t stride_int8_16 = 0U;  // n_int8_ch rounded up to multiple of 16
  uint32_t n_int4_ch = 0U;       // multiple of 32 when > 0
  uint32_t n_mean0_ch = 0U;
  uint32_t tag_bytes_per_token = 0U;

  // Channel index permutations:
  // int8_ch_indices[0 .. n_int8_ch-1]: original channel r for each packed INT8 slot
  // int4_even_ch_indices[0 .. n_int4_ch/2-1], int4_odd_ch_indices[0 .. n_int4_ch/2-1]: original channels for INT4 nibbles
  std::vector<uint8_t> int8_ch_indices;
  std::vector<uint8_t> int4_even_ch_indices;
  std::vector<uint8_t> int4_odd_ch_indices;

  // Page key anchor k_anc_q30[d_k] (box center on quantized channels, exact page mean on 0-bit channels)
  std::vector<int64_t> k_anchor_pt_q30;
  // Per-channel quantization step scale_ch_q30[d_k] (0 on 0-bit channels)
  std::vector<uint64_t> scale_ch_q30;

  // Packed per-token key sketch payloads (ONLY these + page scalars are read during k_open = 0 gate!)
  std::vector<int8_t> int8_keys_padded;     // [n_tokens * stride_int8_16], tail slots strictly 0!
  std::vector<uint8_t> packed_int4_keys;    // [n_tokens * (n_int4_ch / 2)]

  // Certified seal-time perturbation bounds in Q30:
  // 1) Isotropic mode (MODE_0): uniform_eps_k_hi_q30 * ||x||_2_hi
  uint64_t uniform_eps_k_hi_q30 = 0ULL;
  // 2) Orthogonal Subspace CS: eps_hi_sub_q30 * ||x_H||_2_hi + eps_lo_sub_q30 * ||x_L||_2_hi
  uint64_t eps_hi_sub_q30 = 0ULL;
  uint64_t eps_lo_sub_q30 = 0ULL;
  // 3) Ellipsoidal Preconditioned CS: min( sum_r e_ch[r] |x_r|, gamma_hi * sqrt(sum_r (e_ch[r] x_r)^2) )
  std::vector<uint64_t> e_ch_hi_q30;        // [d_k]: max_{i in D_p} |delta_k_{i, r}|_hi in Q30
  uint64_t gamma_ellipsoid_hi_q30 = 0ULL;   // max_{i in D_p} ||delta_k_i / e_ch||_2_hi in Q30
  // 4) Max integer sketch L2 norm Q_{k,max} = max_{i in D_p} ||q_i||_2_hi (in Q30, i.e., ceil(sqrt(sum q^2) * 2^30))
  //    bounding query-quantization cross term |<q_i, x_tilde - s_x q_x16>| <= Q_{k,max} * eps_{x_tilde}!
  uint64_t q_int_l2_max_hi_q30 = 0ULL;

  // Value-Cold page summary (0 per-token value reads when unopened!):
  std::vector<SignedQ30Iv> v_mean_q30;      // [d_v]
  uint64_t R_val_radius_hi_q30 = 0ULL;      // max_{i in D_p} ||v_i - v_mean||_2_hi
  uint64_t v_scatter_S_hi_q30 = 0ULL;       // Frobenius upper bound on ||V_c^T V_c||_2_hi
  uint64_t max_tok_v_tilde_norm_hi_q30 = 0ULL;

  // Precomputed Q20 outward page summary for zero-128bit AVX2 fast gate:
  bool has_q20_summary = false;
  int32_t k_anchor_q20[64] = {};
  uint32_t scale_ch_q20[64] = {};
  uint32_t e_ch_hi_q20[64] = {};
  int32_t v_mean_lo_q20[64] = {};
  int32_t v_mean_hi_q20[64] = {};
  uint32_t uniform_eps_k_hi_q20 = 0U;
  uint32_t eps_hi_sub_q20 = 0U;
  uint32_t eps_lo_sub_q20 = 0U;
  uint32_t gamma_ellipsoid_hi_q20 = 0U;
  uint32_t q_int_l2_max_hi_q20 = 0U;
  uint32_t R_val_radius_hi_q20 = 0U;
  uint32_t sqrt_v_scatter_S_hi_q20 = 0U;
  uint32_t k_anc_l1_hi_q20 = 0U;
  uint32_t max_scale_ch_q20 = 0U;
  uint32_t v_mean_max_w_q20 = 0U;
  bool is_identity_int8_order = false;

  // Cold full-precision KV tokens (touched ONLY if progressive reopening promotes this page!)
  std::vector<RetainedTokenQ30> cold_tokens_q30;
};

inline uint64_t vec_l2_norm_hi_q30(const SignedQ30Iv* v, uint32_t dim) {
  u128 sum_sq = 0U;
  for (uint32_t r = 0U; r < dim; ++r) {
    uint64_t mx = std::max(abs_i64_to_u64(v[r].lo), abs_i64_to_u64(v[r].hi));
    sum_sq += static_cast<u128>(mx) * static_cast<u128>(mx);
  }
  return isqrt_u128_up(sum_sq);
}

inline uint64_t vec_l2_norm_lo_i64_q30(const int64_t* v, uint32_t dim) {
  u128 sum_sq = 0U;
  for (uint32_t r = 0U; r < dim; ++r) {
    uint64_t mx = abs_i64_to_u64(v[r]);
    sum_sq += static_cast<u128>(mx) * static_cast<u128>(mx);
  }
  return isqrt_u128_down(sum_sq);
}

// Validates disjoint completeness of (mask_int8, mask_int4, mask_mean0) and RoPE pair integrity
inline void validate_subspace_masks_v60(
    uint32_t d_k,
    SketchModeV60 mode,
    uint32_t d_hi_param,
    uint64_t mask8,
    uint64_t mask4,
    uint64_t mask0) {
  require_v60(d_k >= 1U && d_k <= 64U, "validate_subspace_masks_v60: d_k must be in 1..64");
  const uint64_t full_mask = (d_k == 64U) ? ~0ULL : ((1ULL << d_k) - 1ULL);
  require_v60((mask8 & mask4) == 0ULL && (mask8 & mask0) == 0ULL && (mask4 & mask0) == 0ULL,
              "Subspace channel masks overlap (non-disjoint partition rejected fail-closed)");
  require_v60((mask8 | mask4 | mask0) == full_mask,
              "Subspace channel masks omit channels (incomplete partition rejected fail-closed)");

  const uint32_t c8 = static_cast<uint32_t>(__builtin_popcountll(mask8));
  const uint32_t c4 = static_cast<uint32_t>(__builtin_popcountll(mask4));
  require_v60((c4 % 2U) == 0U, "Packed INT4 channel count must be even");

  // Enforce Llama half-split RoPE rotary-pair integrity (m paired with m + d_k/2) on all RoPE modes!
  const bool is_rope_pair_mode =
      (mode == SketchModeV60::MODE_2_ROPE_BIMODAL_INT8_INT4_48B ||
       mode == SketchModeV60::MODE_3_ROPE_NAIVE_HI_INT8_INT4_48B ||
       mode == SketchModeV60::MODE_5_ROPE_NAIVE_HI_INT8_MEAN0_SPLIT ||
       mode == SketchModeV60::MODE_6_ROPE_BIMODAL_INT8_MEAN0_SPLIT);
  if (is_rope_pair_mode) {
    require_v60((d_k % 2U) == 0U && (d_hi_param % 2U) == 0U && c8 == d_hi_param,
                "RoPE rotary-pair split requires even d_k and even d_hi matching popcount(mask8)");
    const uint32_t half = d_k >> 1;
    for (uint32_t m = 0U; m < half; ++m) {
      bool b8_lo = ((mask8 >> m) & 1ULL) != 0ULL;
      bool b8_hi = ((mask8 >> (m + half)) & 1ULL) != 0ULL;
      bool b4_lo = ((mask4 >> m) & 1ULL) != 0ULL;
      bool b4_hi = ((mask4 >> (m + half)) & 1ULL) != 0ULL;
      require_v60((b8_lo == b8_hi) && (b4_lo == b4_hi),
                  "RoPE rotary pair (m, m + d_k/2) straddled across subspaces rejected fail-closed");
    }
  }
}

// Seals a physical KV page of n_tokens (e.g. 32) into a SealedPageSketchV60 in pure 0-libm Q30 integer ops!
inline SealedPageSketchV60 seal_physical_kv_page_v60(
    uint32_t phys_page_id,
    uint32_t start_token_idx,
    uint32_t n_tokens,
    uint32_t d_k,
    uint32_t d_v,
    const SignedQ30Iv* k_flat_q30,
    const SignedQ30Iv* v_flat_q30,
    uint64_t cache_epoch_tag,
    SketchModeV60 mode,
    uint32_t d_hi_split_override = 32U) {
  require_v60(n_tokens >= 1U && d_k >= 1U && d_k <= 64U && d_v >= 1U && d_v <= kMaxHeadDim,
              "seal_physical_kv_page_v60: invalid dimensions");
  SealedPageSketchV60 out;
  out.phys_page_id = phys_page_id;
  out.start_token_idx = start_token_idx;
  out.n_tokens = n_tokens;
  out.d_k = d_k;
  out.d_v = d_v;
  out.cache_epoch_tag = cache_epoch_tag;
  out.mode = mode;

  // Store cold tokens for exact full-precision restoration upon progressive reopen
  out.cold_tokens_q30.resize(n_tokens);
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    auto& ct = out.cold_tokens_q30[i];
    ct.k_q30.assign(k_flat_q30 + static_cast<size_t>(i) * d_k,
                    k_flat_q30 + static_cast<size_t>(i + 1U) * d_k);
    ct.v_q30.assign(v_flat_q30 + static_cast<size_t>(i) * d_v,
                    v_flat_q30 + static_cast<size_t>(i + 1U) * d_v);
    ct.v_norm_hi_q30 = vec_l2_norm_hi_q30(ct.v_q30.data(), d_v);
    if (ct.v_norm_hi_q30 > out.max_tok_v_tilde_norm_hi_q30) {
      out.max_tok_v_tilde_norm_hi_q30 = ct.v_norm_hi_q30;
    }
  }

  // Compute Value-Cold page summary (v_mean, R_val_radius_hi, v_scatter_S_hi)
  out.v_mean_q30.resize(d_v);
  for (uint32_t s = 0U; s < d_v; ++s) {
    i128 sum_lo = 0, sum_hi = 0;
    for (uint32_t i = 0U; i < n_tokens; ++i) {
      const SignedQ30Iv& vs = v_flat_q30[static_cast<size_t>(i) * d_v + s];
      sum_lo += static_cast<i128>(vs.lo);
      sum_hi += static_cast<i128>(vs.hi);
    }
    int64_t m_lo = (sum_lo >= 0)
                       ? static_cast<int64_t>(sum_lo / n_tokens)
                       : -static_cast<int64_t>(((-sum_lo) + (n_tokens - 1U)) / n_tokens);
    int64_t m_hi = (sum_hi >= 0)
                       ? static_cast<int64_t>((sum_hi + (n_tokens - 1U)) / n_tokens)
                       : -static_cast<int64_t>((-sum_hi) / n_tokens);
    out.v_mean_q30[s] = {m_lo, m_hi};
  }

  std::vector<uint64_t> dv_abs_flat(static_cast<size_t>(n_tokens) * d_v, 0ULL);
  u128 max_r_val_sq = 0U;
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    u128 r_sq = 0U;
    for (uint32_t s = 0U; s < d_v; ++s) {
      const SignedQ30Iv& vs = v_flat_q30[static_cast<size_t>(i) * d_v + s];
      int64_t dlo = vs.lo - out.v_mean_q30[s].hi;
      int64_t dhi = vs.hi - out.v_mean_q30[s].lo;
      uint64_t mx = std::max(abs_i64_to_u64(dlo), abs_i64_to_u64(dhi));
      dv_abs_flat[static_cast<size_t>(i) * d_v + s] = mx;
      r_sq += static_cast<u128>(mx) * static_cast<u128>(mx);
    }
    if (r_sq > max_r_val_sq) max_r_val_sq = r_sq;
  }
  out.R_val_radius_hi_q30 = isqrt_u128_up(max_r_val_sq);

  // Upper bound on ||V_c^T V_c||_2 via Frobenius norm of Gram matrix G_{s, t} = sum_i dv_{i,s} dv_{i,t}:
  // Notice ||V_c^T V_c||_2 <= trace(V_c^T V_c) = sum_{i, s} dv_{i, s}^2 AND <= ||V_c^T V_c||_F!
  // Let's compute exact outward Frobenius norm of V_c^T V_c in Q30 when d_v <= 64 (fast 32x64 integer loop)
  // intersected with trace(V_c^T V_c)!
  u128 trace_vc_q30 = 0U;
  for (size_t idx = 0; idx < dv_abs_flat.size(); ++idx) {
    uint64_t a = dv_abs_flat[idx];
    trace_vc_q30 += (static_cast<u128>(a) * static_cast<u128>(a) + (kOneQ30U - 1ULL)) >> 30;
  }
  // Signed midpoint Gram + interval radius for tight spectral/Frobenius bound:
  std::vector<int64_t> dv_mid(static_cast<size_t>(n_tokens) * d_v, 0LL);
  std::vector<uint64_t> dv_rad(static_cast<size_t>(n_tokens) * d_v, 0ULL);
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    for (uint32_t s = 0U; s < d_v; ++s) {
      const SignedQ30Iv& vs = v_flat_q30[static_cast<size_t>(i) * d_v + s];
      int64_t dlo = vs.lo - out.v_mean_q30[s].hi;
      int64_t dhi = vs.hi - out.v_mean_q30[s].lo;
      int64_t dm = floor_shr_i64(dlo + dhi, 1U);
      uint64_t dr = std::max(abs_i64_to_u64(dhi - dm), abs_i64_to_u64(dm - dlo));
      dv_mid[static_cast<size_t>(i) * d_v + s] = dm;
      dv_rad[static_cast<size_t>(i) * d_v + s] = dr;
    }
  }
  // Exact identity ||V_c^T V_c||_F == ||V_c V_c^T||_F: for n_tokens = 32 < d_v = 64,
  // 32x32 row Gram has 528 pairs instead of 2,080 (4x fewer pairs, contiguous cache-friendly rows)!
  u128 frob_sq_q60 = 0U;
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    const int64_t* mi = dv_mid.data() + static_cast<size_t>(i) * d_v;
    const uint64_t* ri = dv_rad.data() + static_cast<size_t>(i) * d_v;
    for (uint32_t j = i; j < n_tokens; ++j) {
      const int64_t* mj = dv_mid.data() + static_cast<size_t>(j) * d_v;
      const uint64_t* rj = dv_rad.data() + static_cast<size_t>(j) * d_v;
      i128 g_mid = 0;
      u128 g_err = 0U;
      for (uint32_t s = 0U; s < d_v; ++s) {
        g_mid += static_cast<i128>(mi[s]) * static_cast<i128>(mj[s]);
        if (ri[s] != 0ULL || rj[s] != 0ULL) {
          g_err += static_cast<u128>(abs_i64_to_u64(mi[s])) * rj[s] +
                   static_cast<u128>(abs_i64_to_u64(mj[s])) * ri[s] +
                   static_cast<u128>(ri[s]) * rj[s];
        }
      }
      u128 g_abs_q60 = abs_i128_to_u128(g_mid) + g_err;
      uint64_t g_q30 = static_cast<uint64_t>((g_abs_q60 + (kOneQ30U - 1ULL)) >> 30);
      u128 term = static_cast<u128>(g_q30) * static_cast<u128>(g_q30);
      frob_sq_q60 += (i == j) ? term : (term << 1);
    }
  }
  uint64_t frob_hi_q30 = isqrt_u128_up(frob_sq_q60);
  uint64_t trace_hi_q30 = (trace_vc_q30 > static_cast<u128>(std::numeric_limits<uint64_t>::max() / 2U))
                              ? frob_hi_q30
                              : static_cast<uint64_t>(trace_vc_q30);
  out.v_scatter_S_hi_q30 = std::min(frob_hi_q30, trace_hi_q30);

  // Compute key per-channel min, max, and mean for subspace mask selection & centering
  const uint64_t full_mask = (d_k == 64U) ? ~0ULL : ((1ULL << d_k) - 1ULL);
  std::vector<int64_t> k_min_lo(d_k, kMaxSafeCoordQ30);
  std::vector<int64_t> k_max_hi(d_k, -kMaxSafeCoordQ30);
  std::vector<int64_t> k_mean_mid(d_k, 0LL);
  std::vector<uint64_t> ch_var_metric(d_k, 0ULL);

  for (uint32_t r = 0U; r < d_k; ++r) {
    i128 sum_m = 0;
    for (uint32_t i = 0U; i < n_tokens; ++i) {
      const SignedQ30Iv& kv = k_flat_q30[static_cast<size_t>(i) * d_k + r];
      if (kv.lo < k_min_lo[r]) k_min_lo[r] = kv.lo;
      if (kv.hi > k_max_hi[r]) k_max_hi[r] = kv.hi;
      sum_m += static_cast<i128>(floor_shr_i64(kv.lo + kv.hi, 1U));
    }
    int64_t mean_r = static_cast<int64_t>(sum_m / static_cast<i128>(n_tokens));
    k_mean_mid[r] = mean_r;
    u128 sq_acc = 0U;
    for (uint32_t i = 0U; i < n_tokens; ++i) {
      const SignedQ30Iv& kv = k_flat_q30[static_cast<size_t>(i) * d_k + r];
      uint64_t d = std::max(abs_i64_to_u64(kv.hi - mean_r), abs_i64_to_u64(mean_r - kv.lo));
      sq_acc += (static_cast<u128>(d) * static_cast<u128>(d)) >> 30;
    }
    ch_var_metric[r] = static_cast<uint64_t>(
        std::min<u128>(sq_acc, static_cast<u128>(std::numeric_limits<uint64_t>::max())));
  }

  // Construct subspace masks (mask_int8, mask_int4, mask_mean0)
  uint64_t mask8 = 0ULL, mask4 = 0ULL, mask0 = 0ULL;
  uint32_t d_hi_eff = std::min(d_hi_split_override, d_k);

  if (mode == SketchModeV60::MODE_0_V59_UNIFORM_INT8_ISO_64B ||
      mode == SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B) {
    mask8 = full_mask;
    d_hi_eff = d_k;
  } else if (mode == SketchModeV60::MODE_2_ROPE_BIMODAL_INT8_INT4_48B) {
    require_v60(d_k == 64U, "MODE_2_ROPE_BIMODAL_INT8_INT4_48B requires d_k == 64");
    // Bimodal RoPE: fast positional pairs m=0..7 + semantic low-freq pairs m=24..31 in INT8 (32 ch);
    // quiet mid-frequency valley pairs m=8..23 in 16-level odd mid-riser INT4 (32 ch -> 16 B) = 48 B/tok!
    for (uint32_t m = 0U; m < 8U; ++m) {
      mask8 |= (1ULL << m) | (1ULL << (m + 32U));
    }
    for (uint32_t m = 24U; m < 32U; ++m) {
      mask8 |= (1ULL << m) | (1ULL << (m + 32U));
    }
    mask4 = full_mask & ~mask8;
    d_hi_eff = 32U;
  } else if (mode == SketchModeV60::MODE_3_ROPE_NAIVE_HI_INT8_INT4_48B) {
    require_v60(d_k == 64U, "MODE_3_ROPE_NAIVE_HI_INT8_INT4_48B requires d_k == 64");
    // Naive monotone RoPE: top 16 high-freq pairs m=0..15 in INT8 (32 ch), m=16..31 in INT4 (32 ch) = 48 B/tok!
    for (uint32_t m = 0U; m < 16U; ++m) {
      mask8 |= (1ULL << m) | (1ULL << (m + 32U));
    }
    mask4 = full_mask & ~mask8;
    d_hi_eff = 32U;
  } else if (mode == SketchModeV60::MODE_4_PERCHAN_MIDRISER_INT4_32B) {
    require_v60((d_k % 32U) == 0U, "MODE_4_PERCHAN_MIDRISER_INT4_32B requires d_k multiple of 32");
    mask4 = full_mask;
    d_hi_eff = 0U;
  } else if (mode == SketchModeV60::MODE_5_ROPE_NAIVE_HI_INT8_MEAN0_SPLIT) {
    require_v60((d_k % 2U) == 0U && (d_hi_eff % 2U) == 0U,
                "MODE_5_ROPE_NAIVE_HI_INT8_MEAN0_SPLIT requires even d_k and even d_hi");
    const uint32_t half = d_k >> 1;
    const uint32_t m_sp = d_hi_eff >> 1;
    for (uint32_t m = 0U; m < m_sp; ++m) {
      mask8 |= (1ULL << m) | (1ULL << (m + half));
    }
    mask0 = full_mask & ~mask8;
  } else if (mode == SketchModeV60::MODE_6_ROPE_BIMODAL_INT8_MEAN0_SPLIT) {
    require_v60((d_k % 2U) == 0U && (d_hi_eff % 2U) == 0U,
                "MODE_6_ROPE_BIMODAL_INT8_MEAN0_SPLIT requires even d_k and even d_hi");
    const uint32_t half = d_k >> 1;
    const uint32_t m_keep = d_hi_eff >> 1;
    const uint32_t m_fast = m_keep >> 1;
    const uint32_t m_sem = m_keep - m_fast;
    for (uint32_t m = 0U; m < m_fast; ++m) {
      mask8 |= (1ULL << m) | (1ULL << (m + half));
    }
    for (uint32_t m = half - m_sem; m < half; ++m) {
      mask8 |= (1ULL << m) | (1ULL << (m + half));
    }
    mask0 = full_mask & ~mask8;
  } else {
    // MODE_7_ADAPTIVE_MASK64_INT8_MEAN0_SPLIT: rank channels by descending intra-page variance!
    std::vector<uint32_t> ord(d_k);
    for (uint32_t r = 0U; r < d_k; ++r) ord[r] = r;
    std::sort(ord.begin(), ord.end(), [&](uint32_t a, uint32_t b) {
      return (ch_var_metric[a] != ch_var_metric[b]) ? (ch_var_metric[a] > ch_var_metric[b]) : (a < b);
    });
    for (uint32_t j = 0U; j < d_hi_eff; ++j) {
      mask8 |= (1ULL << ord[j]);
    }
    mask0 = full_mask & ~mask8;
  }

  validate_subspace_masks_v60(d_k, mode, d_hi_eff, mask8, mask4, mask0);

  out.mask_int8 = mask8;
  out.mask_int4 = mask4;
  out.mask_mean0 = mask0;
  for (uint32_t r = 0U; r < d_k; ++r) {
    if (((mask8 >> r) & 1ULL) != 0ULL) out.int8_ch_indices.push_back(static_cast<uint8_t>(r));
  }
  std::vector<uint8_t> all_int4_ch;
  for (uint32_t r = 0U; r < d_k; ++r) {
    if (((mask4 >> r) & 1ULL) != 0ULL) all_int4_ch.push_back(static_cast<uint8_t>(r));
  }
  out.n_int8_ch = static_cast<uint32_t>(out.int8_ch_indices.size());
  out.stride_int8_16 = ((out.n_int8_ch + 15U) / 16U) * 16U;
  out.n_int4_ch = static_cast<uint32_t>(all_int4_ch.size());
  out.n_mean0_ch = d_k - out.n_int8_ch - out.n_int4_ch;
  require_v60(out.n_int4_ch == 0U || (out.n_int4_ch % 32U) == 0U,
              "seal_physical_kv_page_v60: active packed INT4 channels must be 0 or multiple of 32");
  for (uint32_t j = 0U; j < (out.n_int4_ch >> 1); ++j) {
    out.int4_even_ch_indices.push_back(all_int4_ch[j]);
    out.int4_odd_ch_indices.push_back(all_int4_ch[(out.n_int4_ch >> 1) + j]);
  }
  out.tag_bytes_per_token = out.n_int8_ch + (out.n_int4_ch >> 1);

  // Set page anchor k_anchor_pt_q30 and per-channel quantization scales scale_ch_q30
  out.k_anchor_pt_q30.assign(d_k, 0LL);
  out.scale_ch_q30.assign(d_k, 0ULL);
  uint64_t uniform_max_rad_q30 = 0ULL;

  std::vector<uint64_t> ch_rad_q30(d_k, 0ULL);
  for (uint32_t r = 0U; r < d_k; ++r) {
    if (((mask0 >> r) & 1ULL) != 0ULL) {
      out.k_anchor_pt_q30[r] = k_mean_mid[r];
    } else {
      out.k_anchor_pt_q30[r] = floor_shr_i64(k_min_lo[r] + k_max_hi[r], 1U);
    }
    uint64_t rad = std::max(abs_i64_to_u64(k_max_hi[r] - out.k_anchor_pt_q30[r]),
                            abs_i64_to_u64(out.k_anchor_pt_q30[r] - k_min_lo[r]));
    ch_rad_q30[r] = rad;
    if (rad > uniform_max_rad_q30) uniform_max_rad_q30 = rad;
  }

  if (mode == SketchModeV60::MODE_0_V59_UNIFORM_INT8_ISO_64B) {
    uint64_t u_step = (uniform_max_rad_q30 + 126ULL) / 127ULL;
    for (uint32_t r = 0U; r < d_k; ++r) out.scale_ch_q30[r] = u_step;
  } else {
    for (uint32_t r = 0U; r < d_k; ++r) {
      if (((mask8 >> r) & 1ULL) != 0ULL) {
        out.scale_ch_q30[r] = (ch_rad_q30[r] + 126ULL) / 127ULL;
      } else if (((mask4 >> r) & 1ULL) != 0ULL) {
        // 16-level odd mid-riser q in {-15, -13, ..., +15}: max level is 15, bin half-width is step_q,
        // full range [-16*step_q, +16*step_q] -> step_q = ceil(rad / 16)!
        out.scale_ch_q30[r] = (ch_rad_q30[r] + 15ULL) >> 4;
      } else {
        out.scale_ch_q30[r] = 0ULL;
      }
    }
  }

  out.int8_keys_padded.assign(static_cast<size_t>(n_tokens) * out.stride_int8_16, 0);
  out.packed_int4_keys.assign(static_cast<size_t>(n_tokens) * (out.n_int4_ch >> 1), 0U);
  out.e_ch_hi_q30.assign(d_k, 0ULL);

  // Quantize each token and track exact per-token & per-channel quantization residuals in Q30!
  std::vector<uint64_t> tok_rem_abs(static_cast<size_t>(n_tokens) * d_k, 0ULL);
  uint64_t max_q_int_sq = 0ULL;
  u128 max_full_sq = 0U, max_hi_sq = 0U, max_lo_sq = 0U;

  for (uint32_t i = 0U; i < n_tokens; ++i) {
    uint64_t q_sq_i = 0ULL;
    // 1) INT8 channels (clamped strictly to [-127, +127], never -128!)
    int8_t* i8_dst = out.int8_keys_padded.data() + static_cast<size_t>(i) * out.stride_int8_16;
    for (uint32_t u = 0U; u < out.n_int8_ch; ++u) {
      uint32_t r = out.int8_ch_indices[u];
      const SignedQ30Iv& kv = k_flat_q30[static_cast<size_t>(i) * d_k + r];
      int64_t dk_mid = floor_shr_i64(kv.lo + kv.hi, 1U) - out.k_anchor_pt_q30[r];
      uint64_t st = out.scale_ch_q30[r];
      int32_t qv = 0;
      if (st > 0ULL && dk_mid != 0LL) {
        bool neg = (dk_mid < 0LL);
        uint64_t mag = (abs_i64_to_u64(dk_mid) + (st >> 1)) / st;
        if (mag > 127ULL) mag = 127ULL;
        qv = neg ? -static_cast<int32_t>(mag) : static_cast<int32_t>(mag);
      }
      i8_dst[u] = static_cast<int8_t>(qv);
      q_sq_i += static_cast<uint64_t>(qv * qv);
      int64_t recon = out.k_anchor_pt_q30[r] + static_cast<int64_t>(qv) * static_cast<int64_t>(st);
      uint64_t rem = std::max(abs_i64_to_u64(kv.hi - recon), abs_i64_to_u64(recon - kv.lo));
      tok_rem_abs[static_cast<size_t>(i) * d_k + r] = rem;
      if (rem > out.e_ch_hi_q30[r]) out.e_ch_hi_q30[r] = rem;
    }

    // 2) Packed 16-level odd mid-riser INT4 channels (even half + odd half per byte)
    const uint32_t half4 = out.n_int4_ch >> 1;
    uint8_t* i4_dst = out.packed_int4_keys.data() + static_cast<size_t>(i) * half4;
    auto quant_midriser_nib = [&](uint32_t r, int32_t& out_odd_q) -> uint8_t {
      const SignedQ30Iv& kv = k_flat_q30[static_cast<size_t>(i) * d_k + r];
      int64_t dk_mid = floor_shr_i64(kv.lo + kv.hi, 1U) - out.k_anchor_pt_q30[r];
      uint64_t st = out.scale_ch_q30[r];
      if (st == 0ULL) {
        // Choose u = 8 -> q = +1 with st = 0 -> recon == anchor!
        out_odd_q = 1;
        uint64_t rem = std::max(abs_i64_to_u64(kv.hi - out.k_anchor_pt_q30[r]),
                                abs_i64_to_u64(out.k_anchor_pt_q30[r] - kv.lo));
        tok_rem_abs[static_cast<size_t>(i) * d_k + r] = rem;
        if (rem > out.e_ch_hi_q30[r]) out.e_ch_hi_q30[r] = rem;
        return 8U;
      }
      // Target q = 2*u - 15 minimizing |dk_mid - q * st| <=> u = clamp(floor(dk_mid / (2*st)) + 8, 0, 15)
      const uint64_t two_st = st << 1;
      int64_t bin = 0;
      if (dk_mid >= 0LL) {
        bin = static_cast<int64_t>(static_cast<uint64_t>(dk_mid) / two_st);
      } else {
        uint64_t mag = abs_i64_to_u64(dk_mid);
        bin = -static_cast<int64_t>((mag + (two_st - 1ULL)) / two_st);
      }
      int64_t u_nib = bin + 8LL;
      if (u_nib < 0LL) u_nib = 0LL;
      if (u_nib > 15LL) u_nib = 15LL;
      int32_t q_odd = static_cast<int32_t>(2LL * u_nib - 15LL);
      out_odd_q = q_odd;
      int64_t recon = out.k_anchor_pt_q30[r] + static_cast<int64_t>(q_odd) * static_cast<int64_t>(st);
      uint64_t rem = std::max(abs_i64_to_u64(kv.hi - recon), abs_i64_to_u64(recon - kv.lo));
      tok_rem_abs[static_cast<size_t>(i) * d_k + r] = rem;
      if (rem > out.e_ch_hi_q30[r]) out.e_ch_hi_q30[r] = rem;
      return static_cast<uint8_t>(u_nib);
    };

    for (uint32_t b = 0U; b < half4; ++b) {
      int32_t qe = 0, qo = 0;
      uint8_t nib_lo = quant_midriser_nib(out.int4_even_ch_indices[b], qe);
      uint8_t nib_hi = quant_midriser_nib(out.int4_odd_ch_indices[b], qo);
      i4_dst[b] = static_cast<uint8_t>((nib_hi << 4) | (nib_lo & 0x0FU));
      q_sq_i += static_cast<uint64_t>(qe * qe + qo * qo);
    }

    // 3) Mean-only 0-bit channels
    for (uint32_t r = 0U; r < d_k; ++r) {
      if (((mask0 >> r) & 1ULL) == 0ULL) continue;
      const SignedQ30Iv& kv = k_flat_q30[static_cast<size_t>(i) * d_k + r];
      int64_t recon = out.k_anchor_pt_q30[r];
      uint64_t rem = std::max(abs_i64_to_u64(kv.hi - recon), abs_i64_to_u64(recon - kv.lo));
      tok_rem_abs[static_cast<size_t>(i) * d_k + r] = rem;
      if (rem > out.e_ch_hi_q30[r]) out.e_ch_hi_q30[r] = rem;
    }

    if (q_sq_i > max_q_int_sq) max_q_int_sq = q_sq_i;

    // Update isotropic & orthogonal subspace L2 residuals
    u128 full_sq = 0U, hi_sq = 0U, lo_sq = 0U;
    const uint64_t hi_mask = (mask8 != 0ULL) ? mask8 : mask4;
    for (uint32_t r = 0U; r < d_k; ++r) {
      uint64_t rem = tok_rem_abs[static_cast<size_t>(i) * d_k + r];
      u128 r2 = static_cast<u128>(rem) * static_cast<u128>(rem);
      full_sq += r2;
      if (((hi_mask >> r) & 1ULL) != 0ULL) {
        hi_sq += r2;
      } else {
        lo_sq += r2;
      }
    }
    if (full_sq > max_full_sq) max_full_sq = full_sq;
    if (hi_sq > max_hi_sq) max_hi_sq = hi_sq;
    if (lo_sq > max_lo_sq) max_lo_sq = lo_sq;
  }
  out.uniform_eps_k_hi_q30 = isqrt_u128_up(max_full_sq);
  out.eps_hi_sub_q30 = isqrt_u128_up(max_hi_sq);
  out.eps_lo_sub_q30 = isqrt_u128_up(max_lo_sq);

  // Q_{k, max} in Q30 = ceil(sqrt(max_q_int_sq * 2^60))
  out.q_int_l2_max_hi_q30 = isqrt_u128_up(static_cast<u128>(max_q_int_sq) << 60);

  // Compute Gamma_p = max_{i in D_p} sqrt(sum_{r: e_ch[r] > 0} (rem_{i,r} / e_ch[r])^2) in Q30!
  u128 max_gamma_sq_q60 = 0U;
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    u128 norm_ratio_sq_q60 = 0U;
    for (uint32_t r = 0U; r < d_k; ++r) {
      uint64_t ech = out.e_ch_hi_q30[r];
      uint64_t rem = tok_rem_abs[static_cast<size_t>(i) * d_k + r];
      if (ech == 0ULL) {
        require_v60(rem == 0ULL, "Ellipsoidal preconditioner e_ch == 0 with rem > 0 impossible");
        continue;
      }
      uint64_t ratio_up_q30 = div_q30_up(rem, ech);
      norm_ratio_sq_q60 += static_cast<u128>(ratio_up_q30) * static_cast<u128>(ratio_up_q30);
    }
    if (norm_ratio_sq_q60 > max_gamma_sq_q60) max_gamma_sq_q60 = norm_ratio_sq_q60;
  }
  out.gamma_ellipsoid_hi_q30 = isqrt_u128_up(max_gamma_sq_q60);

  for (auto& ct : out.cold_tokens_q30) {
    ct.populate_q20_cache();
  }
  bool q20_ok = (d_k <= 64U && d_v <= 64U);
  for (uint32_t r = 0U; r < d_k && q20_ok; ++r) {
    if (out.k_anchor_pt_q30[r] < -kQ20EligibleMaxQ30 || out.k_anchor_pt_q30[r] > kQ20EligibleMaxQ30 ||
        out.scale_ch_q30[r] > static_cast<uint64_t>(kQ20EligibleMaxQ30) ||
        out.e_ch_hi_q30[r] > static_cast<uint64_t>(kQ20EligibleMaxQ30)) {
      q20_ok = false;
    }
  }
  for (uint32_t s = 0U; s < d_v && q20_ok; ++s) {
    if (out.v_mean_q30[s].lo < -kQ20EligibleMaxQ30 || out.v_mean_q30[s].hi > kQ20EligibleMaxQ30) {
      q20_ok = false;
    }
  }
  if (q20_ok) {
    for (uint32_t r = 0U; r < d_k; ++r) {
      // Note: k_anchor_pt_q30[r] converted to nearest Q20 with <= 1 ULP_Q20 anchor residual accounted in z_half!
      out.k_anchor_q20[r] = q30_to_q20_down(out.k_anchor_pt_q30[r]);
      out.scale_ch_q20[r] = uq30_to_uq20_up(out.scale_ch_q30[r]);
      out.e_ch_hi_q20[r] = uq30_to_uq20_up(out.e_ch_hi_q30[r]) + 1U;
    }
    uint32_t kal1 = 0U, mxsc20 = 0U;
    for (uint32_t r = 0U; r < d_k; ++r) {
      kal1 += static_cast<uint32_t>(std::abs(out.k_anchor_q20[r])) + 1U;
      if (out.scale_ch_q20[r] > mxsc20) mxsc20 = out.scale_ch_q20[r];
    }
    out.k_anc_l1_hi_q20 = kal1;
    out.max_scale_ch_q20 = mxsc20;
    uint32_t vmmw = 0U;
    for (uint32_t s = 0U; s < d_v; ++s) {
      int32_t vml = q30_to_q20_down(out.v_mean_q30[s].lo);
      int32_t vmh = q30_to_q20_up(out.v_mean_q30[s].hi);
      out.v_mean_lo_q20[s] = vml;
      out.v_mean_hi_q20[s] = vmh;
      uint32_t w = static_cast<uint32_t>(vmh - vml);
      if (w > vmmw) vmmw = w;
    }
    out.v_mean_max_w_q20 = vmmw;
    out.is_identity_int8_order = (out.n_int8_ch == d_k && out.n_int4_ch == 0U);
    for (uint32_t u = 0U; u < out.n_int8_ch && out.is_identity_int8_order; ++u) {
      if (out.int8_ch_indices[u] != u) out.is_identity_int8_order = false;
    }
    out.uniform_eps_k_hi_q20 = uq30_to_uq20_up(out.uniform_eps_k_hi_q30);
    out.eps_hi_sub_q20 = uq30_to_uq20_up(out.eps_hi_sub_q30);
    out.eps_lo_sub_q20 = uq30_to_uq20_up(out.eps_lo_sub_q30);
    out.gamma_ellipsoid_hi_q20 = uq30_to_uq20_up(out.gamma_ellipsoid_hi_q30);
    out.q_int_l2_max_hi_q20 = uq30_to_uq20_up(out.q_int_l2_max_hi_q30);
    out.R_val_radius_hi_q20 = uq30_to_uq20_up(out.R_val_radius_hi_q30);
    out.sqrt_v_scatter_S_hi_q20 = uq30_to_uq20_up(sqrt_q30_up(out.v_scatter_S_hi_q30));
    out.has_q20_summary = true;
  }
  return out;
}

// ============================================================================
// 4. Zero-Allocation Scratch Arena & Fast AVX2 Q30 Gate + Progressive Reopen
// ============================================================================
struct V60EvalConfig {
  ToleranceModeV59 tol_mode = ToleranceModeV59::REL_SURROGATE;
  uint64_t tau_param_lo_q30 = 0ULL;
  uint64_t tau_param_hi_q30 = 0ULL;
  uint32_t max_open_pages = 4U;
  bool force_scalar_simd_ref = false;
  bool use_ellipsoidal_cs_bound = true;  // false falls back to orthogonal subspace / isotropic CS
};

struct V60StepSnapshot {
  uint32_t k_open = 0U;
  uint32_t pages_remaining = 0U;
  bool certified = false;
  uint64_t yhat_mid_norm_lo_q30 = 0ULL;
  uint64_t tau_budget_lo_q30 = 0ULL;
  uint64_t eps_yhat_hi_q30 = 0ULL;
  uint64_t eps_quant_hi_q30 = 0ULL;
  uint64_t total_bound_hi_q30 = 0ULL;
  std::vector<int64_t> yhat_midpoint_q30;
};

struct V60ProgressiveResult {
  bool certified_within_budget = false;
  uint32_t stopping_k_open = 0U;
  uint32_t total_phys_pages = 0U;
  uint32_t unread_phys_pages_skipped = 0U;
  std::vector<uint32_t> opened_phys_page_ids;
  std::vector<int64_t> final_yhat_midpoint_q30;
  uint64_t final_yhat_norm_lo_q30 = 0ULL;
  uint64_t final_tau_budget_lo_q30 = 0ULL;
  uint64_t final_total_bound_hi_q30 = 0ULL;
  uint64_t final_eps_quant_hi_q30 = 0ULL;
  double k0_step_eval_us = 0.0;
  std::vector<V60StepSnapshot> step_snapshots;
};

// Preallocated reusable scratch arena eliminating 100% of inner-loop heap allocations!
struct V60ScratchArena {
  std::vector<SignedQ30Iv> ret_scores;
  std::vector<Q30Iv> w_ret;
  std::vector<int64_t> flat_z_mid;
  std::vector<uint64_t> flat_w_lo;
  std::vector<uint64_t> flat_w_hi;
  struct PageMeta {
    uint32_t phys_idx = 0U;
    uint32_t offset = 0U;
    uint32_t n_tok = 0U;
    uint64_t z_half_hi = 0ULL;
    int64_t max_z_hi = 0LL;
    uint64_t W_lo = 0ULL;
    uint64_t W_mid = 0ULL;
    uint64_t W_hi = 0ULL;
    uint8_t all_below_cutoff = 0U;
  };
  std::vector<PageMeta> pg_meta;
  std::vector<const RetainedTokenQ30*> active_ret_ptrs;
  std::vector<uint8_t> page_is_open;
  std::vector<std::pair<uint64_t, uint32_t>> ranked_pages;

  void reserve_for(uint32_t max_seq_len, uint32_t max_pages) {
    if (ret_scores.capacity() < max_seq_len) {
      ret_scores.reserve(max_seq_len);
      w_ret.reserve(max_seq_len);
      flat_z_mid.reserve(max_seq_len);
      flat_w_lo.reserve(max_seq_len);
      flat_w_hi.reserve(max_seq_len);
      active_ret_ptrs.reserve(max_seq_len);
    }
    if (pg_meta.capacity() < max_pages) {
      pg_meta.reserve(max_pages);
      page_is_open.reserve(max_pages);
      ranked_pages.reserve(max_pages);
    }
  }
};

inline void compute_certified_tau_budget_lo_q30(
    const int64_t* yhat_mid_q30,
    uint32_t d_v,
    const V60EvalConfig& cfg,
    uint64_t& out_yhat_norm_lo_q30,
    uint64_t& out_tau_budget_lo_q30) {
  require_v60(cfg.tau_param_lo_q30 > 0ULL && cfg.tau_param_lo_q30 <= cfg.tau_param_hi_q30,
              "compute_certified_tau_budget_lo_q30: invalid tau_param interval");
  out_yhat_norm_lo_q30 = vec_l2_norm_lo_i64_q30(yhat_mid_q30, d_v);
  if (cfg.tol_mode == ToleranceModeV59::ABS_L2) {
    out_tau_budget_lo_q30 = cfg.tau_param_lo_q30;
    return;
  }
  uint64_t num_lo = mul_q30_down(cfg.tau_param_lo_q30, out_yhat_norm_lo_q30);
  if (cfg.tol_mode == ToleranceModeV59::REL_SURROGATE) {
    out_tau_budget_lo_q30 = num_lo;
    return;
  }
  uint64_t den_hi = checked_add_u64(kOneQ30U, cfg.tau_param_hi_q30);
  out_tau_budget_lo_q30 = div_q30_down(num_lo, den_hi);
}

// Evaluates one step of Gate V60 (at current active_ret_ptrs + unopened sealed pages) in 0-libm AVX2 + Q30!
inline void eval_v60_avx2_q30_step_and_rank(
    const SignedQ30Iv* query_x_q30,
    uint32_t d_k,
    uint32_t d_v,
    const SealedPageSketchV60* phys_pages,
    uint32_t num_phys_pages,
    const uint64_t* expected_epochs,
    uint64_t eps_quant_reserve_hi_q30,
    const V60EvalConfig& cfg,
    V60ScratchArena& arena,
    V60StepSnapshot& out_snap) {
  require_v60(d_k >= 1U && d_k <= 64U && d_v >= 1U && d_v <= 64U,
              "eval_v60_avx2_q30_step_and_rank: d_k, d_v must be in 1..64");

  // Check eligibility for the Zero-128-Bit Q20 Hardware 32->64-Bit AVX2 Fast Gate:
  // Active whenever unopened_cnt >= 1, query is a <=1-ULP point/IEEE interval with |x_r| <= 255.0,
  // and all retained tokens & unopened pages carry precomputed Q20 outward summaries!
  {
    bool q20_eligible = (d_k <= 64U && d_v <= 64U);
    uint32_t quick_unopened = 0U;
    uint32_t quick_unopened_toks = 0U;
    for (uint32_t r = 0U; r < d_k && q20_eligible; ++r) {
      if (query_x_q30[r].lo < -kQ20EligibleMaxQ30 || query_x_q30[r].hi > kQ20EligibleMaxQ30 ||
          (query_x_q30[r].hi - query_x_q30[r].lo) > 2LL) {
        q20_eligible = false;
      }
    }
    for (uint32_t p = 0U; p < num_phys_pages; ++p) {
      require_v60(phys_pages[p].cache_epoch_tag == expected_epochs[p],
                  "Gate V60 stale physical KV page cache_epoch_tag rejected fail-closed");
      require_v60(phys_pages[p].d_k == d_k && phys_pages[p].d_v == d_v,
                  "Gate V60 physical page dimension mismatch");
      if (arena.page_is_open[p] == 0U) {
        ++quick_unopened;
        quick_unopened_toks += phys_pages[p].n_tokens;
        if (!phys_pages[p].has_q20_summary || phys_pages[p].n_tokens > 64U) q20_eligible = false;
      }
    }
    if (quick_unopened == 0U) q20_eligible = false;  // Use full Q30 when 0 sketched pages remain!
    const size_t n_ret_q = arena.active_ret_ptrs.size();
    for (size_t i = 0; i < n_ret_q && q20_eligible; ++i) {
      if (!arena.active_ret_ptrs[i]->has_q20_cache) q20_eligible = false;
    }

    if (q20_eligible) {
      const Q20Iv* exp_tbl = get_exp_q20_raw_tbl();
      int64_t x_mid_q30_fast[64] = {};
      int32_t x_lo_q20[64] = {};
      uint32_t x_abs_q20[64] = {};
      uint32_t x_sq_q20[64] = {};
      uint64_t x_full_sq40 = 0ULL;
      uint32_t x_l1_q20 = 0U;
      uint32_t x_max_w_q20 = 0U;
      for (uint32_t r = 0U; r < d_k; ++r) {
        x_mid_q30_fast[r] = floor_shr_i64(query_x_q30[r].lo + query_x_q30[r].hi, 1U);
        int32_t xlo = q30_to_q20_down(query_x_q30[r].lo);
        int32_t xhi = q30_to_q20_up(query_x_q30[r].hi);
        uint32_t xw = static_cast<uint32_t>(xhi - xlo);
        uint32_t xa = static_cast<uint32_t>(std::max(std::abs(xlo), std::abs(xhi)));
        x_lo_q20[r] = xlo;
        if (xw > x_max_w_q20) x_max_w_q20 = xw;
        x_abs_q20[r] = xa;
        x_sq_q20[r] = mul_q20_up_u32(xa, xa);
        x_full_sq40 += static_cast<uint64_t>(xa) * static_cast<uint64_t>(xa);
        x_l1_q20 += xa;
      }
      const uint32_t x_norm_hi_q20 = static_cast<uint32_t>(isqrt_u64_up_fast(x_full_sq40));

      // Step 1A (Q20): Retained token scores via AVX2 32->64-bit dot + O(1) precomputed L1 width bound!
      arena.ret_scores.resize(n_ret_q);
      int64_t s_shift_q20 = std::numeric_limits<int64_t>::min() / 4;
      for (size_t i = 0; i < n_ret_q; ++i) {
        const RetainedTokenQ30* rt = arena.active_ret_ptrs[i];
        int64_t base_q40 = dot64_i32_to_i64_fast(rt->k_lo_q20, x_lo_q20, d_k, cfg.force_scalar_simd_ref);
        uint64_t err_q40 = static_cast<uint64_t>(rt->k_max_w_q20) * x_l1_q20 +
                           static_cast<uint64_t>(x_max_w_q20) * rt->k_l1_hi_q20;
        int64_t bm = floor_shr_i64(base_q40, 20U);
        int64_t pad = static_cast<int64_t>((err_q40 + (kOneQ20U - 1U)) >> 20) + 1LL;
        int64_t zlo = bm - pad;
        int64_t zhi = bm + pad;
        arena.ret_scores[i] = {zlo, zhi};
        if (zhi > s_shift_q20) s_shift_q20 = zhi;
      }

      // Step 1B (Q20): Unopened pages — pure 64-bit setup + O(1) analytical query-quant error + AVX2 dots!
      arena.pg_meta.resize(quick_unopened);
      arena.flat_z_mid.resize(quick_unopened_toks);

      bool has_mask_cache = false;
      uint64_t cached_mask = 0ULL;
      uint32_t cached_xh_q20 = 0U, cached_xl_q20 = 0U;
      int16_t qx16_i8[64] = {};
      int16_t qx16_e4[32] = {};
      int16_t qx16_o4[32] = {};
      int32_t xt_q20[64] = {};
      int32_t dots_i32[64] = {};
      // Pre-shifted 32-bit query (Q20, exact to 0.5 ULP_Q20 from Q30 midpoint!) for 64-bit sc_q20 * x_mid_q20!
      int32_t x_mid_q20_pt[64] = {};
      for (uint32_t r = 0U; r < d_k; ++r) {
        x_mid_q20_pt[r] = static_cast<int32_t>(floor_shr_i64(x_mid_q30_fast[r], 10U));
      }

      uint32_t g_idx = 0U;
      uint32_t cur_off = 0U;
      for (uint32_t p = 0U; p < num_phys_pages; ++p) {
        if (arena.page_is_open[p] != 0U) continue;
        const SealedPageSketchV60& B = phys_pages[p];

        int64_t anc_q40 = dot64_i32_to_i64_fast(B.k_anchor_q20, x_lo_q20, d_k, cfg.force_scalar_simd_ref);
        uint64_t anc_err_q40 = static_cast<uint64_t>(x_l1_q20) +
                               static_cast<uint64_t>(x_max_w_q20) * B.k_anc_l1_hi_q20;
        int64_t anc_mid_q20 = floor_shr_i64(anc_q40, 20U);
        uint32_t anc_rad_q20 = static_cast<uint32_t>((anc_err_q40 + (kOneQ20U - 1U)) >> 20) + 2U;

        uint32_t max_xt_u = 0U;
        const uint32_t max_sc_q20 = B.max_scale_ch_q20;
        const uint32_t* sc20_p = B.scale_ch_q20;
        for (uint32_t r = 0U; r < d_k; ++r) {
          int32_t xtm = static_cast<int32_t>((static_cast<int64_t>(sc20_p[r]) * x_mid_q20_pt[r]) >> 20);
          xt_q20[r] = xtm;
          uint32_t am = static_cast<uint32_t>(std::abs(xtm));
          if (am > max_xt_u) max_xt_u = am;
        }

        uint32_t sh_qx = 0U;
        if (max_xt_u > 32767U) {
          uint32_t bw = 32U - static_cast<uint32_t>(__builtin_clz(max_xt_u));
          sh_qx = (bw > 15U) ? (bw - 15U) : 0U;
          if ((max_xt_u >> sh_qx) > 32767U) ++sh_qx;
        }
        const uint32_t step_qx = (max_xt_u > 0U) ? (1U << sh_qx) : 0U;
        const uint32_t half_qx = (sh_qx > 0U) ? (1U << (sh_qx - 1U)) : 0U;

        // Fast branchless INT16 quantization (vectorizable on identity-order INT8 pages!)
        if (B.is_identity_int8_order) {
          for (uint32_t r = 0U; r < d_k; ++r) {
            int32_t xtm = xt_q20[r];
            uint32_t mag = (static_cast<uint32_t>(std::abs(xtm)) + half_qx) >> sh_qx;
            if (mag > 32767U) mag = 32767U;
            qx16_i8[r] = static_cast<int16_t>((xtm < 0) ? -static_cast<int32_t>(mag) : static_cast<int32_t>(mag));
          }
        } else {
          for (uint32_t u = 0U; u < B.n_int8_ch; ++u) {
            int32_t xtm = xt_q20[B.int8_ch_indices[u]];
            uint32_t mag = (static_cast<uint32_t>(std::abs(xtm)) + half_qx) >> sh_qx;
            if (mag > 32767U) mag = 32767U;
            qx16_i8[u] = static_cast<int16_t>((xtm < 0) ? -static_cast<int32_t>(mag) : static_cast<int32_t>(mag));
          }
          for (uint32_t u = B.n_int8_ch; u < B.stride_int8_16; ++u) qx16_i8[u] = 0;
          const uint32_t h4 = B.n_int4_ch >> 1;
          for (uint32_t b = 0U; b < h4; ++b) {
            int32_t xe = xt_q20[B.int4_even_ch_indices[b]];
            uint32_t me = std::min<uint32_t>(32767U, (static_cast<uint32_t>(std::abs(xe)) + half_qx) >> sh_qx);
            qx16_e4[b] = static_cast<int16_t>((xe < 0) ? -static_cast<int32_t>(me) : static_cast<int32_t>(me));
            int32_t xo = xt_q20[B.int4_odd_ch_indices[b]];
            uint32_t mo = std::min<uint32_t>(32767U, (static_cast<uint32_t>(std::abs(xo)) + half_qx) >> sh_qx);
            qx16_o4[b] = static_cast<int16_t>((xo < 0) ? -static_cast<int32_t>(mo) : static_cast<int32_t>(mo));
          }
        }
        // Closed-form O(1) outward query-quantization L2 residual bound (0 per-page isqrt!):
        // Each active channel r <= 64 has |sc_r * x_r - step_qx * q16_r| <= half_qx + 2 + ceil(max_sc * 2^-20) + ceil(x_abs * 2^-20),
        // so ||x_tilde - step_qx * q16||_2 <= sqrt(64) * per_coord_cap + 2*2^-20*(max_sc + x_norm) = 8 * (half_qx + 2) + ...!
        const uint32_t per_ch_qerr_cap = half_qx + 2U + ((max_sc_q20 + (kOneQ20U - 1U)) >> 20) + ((x_norm_hi_q20 + (kOneQ20U - 1U)) >> 20);
        const uint32_t eps_xt_q20 = 8U * per_ch_qerr_cap;
        const uint32_t q_quant_err_q20 = static_cast<uint32_t>(
            (static_cast<uint64_t>(B.q_int_l2_max_hi_q20) * eps_xt_q20 + (kOneQ20U - 1U)) >> 20);

        uint32_t rho_k_q20 = 0U;
        if (B.mode == SketchModeV60::MODE_0_V59_UNIFORM_INT8_ISO_64B) {
          rho_k_q20 = mul_q20_up_u32(B.uniform_eps_k_hi_q20, x_norm_hi_q20);
        } else {
          const uint64_t hi_m = (B.mask_int8 != 0ULL) ? B.mask_int8 : B.mask_int4;
          if (!has_mask_cache || hi_m != cached_mask) {
            uint64_t xh_s = 0ULL, xl_s = 0ULL;
            for (uint32_t r = 0U; r < d_k; ++r) {
              if (((hi_m >> r) & 1ULL) != 0ULL) xh_s += static_cast<uint64_t>(x_sq_q20[r]) << 20;
              else xl_s += static_cast<uint64_t>(x_sq_q20[r]) << 20;
            }
            cached_mask = hi_m;
            cached_xh_q20 = static_cast<uint32_t>(isqrt_u64_up_fast(xh_s));
            cached_xl_q20 = static_cast<uint32_t>(isqrt_u64_up_fast(xl_s));
            has_mask_cache = true;
          }
          rho_k_q20 = mul_q20_up_u32(B.eps_hi_sub_q20, cached_xh_q20) +
                      mul_q20_up_u32(B.eps_lo_sub_q20, cached_xl_q20);
          if (cfg.use_ellipsoidal_cs_bound) {
            uint32_t box_l1 = 0U;
            uint64_t ell_sq40 = 0ULL;
            for (uint32_t r = 0U; r < d_k; ++r) {
              uint32_t ex = mul_q20_up_u32(B.e_ch_hi_q20[r], x_abs_q20[r]);
              box_l1 += ex;
              ell_sq40 += static_cast<uint64_t>(ex) * static_cast<uint64_t>(ex);
            }
            uint32_t ell_cs = mul_q20_up_u32(B.gamma_ellipsoid_hi_q20, static_cast<uint32_t>(isqrt_u64_up_fast(ell_sq40)));
            rho_k_q20 = std::min(rho_k_q20, std::min(box_l1, ell_cs));
          }
        }
        const uint32_t zh_q20 = rho_k_q20 + q_quant_err_q20 + anc_rad_q20;

        page_dots_int8_x_int16_avx2(
            B.int8_keys_padded.data(), B.n_tokens, B.stride_int8_16,
            qx16_i8, dots_i32, cfg.force_scalar_simd_ref);
        if (B.n_int4_ch > 0U) {
          page_dots_packed_midriser_int4_x_int16_avx2(
              B.packed_int4_keys.data(), B.n_tokens, B.n_int4_ch,
              qx16_e4, qx16_o4, dots_i32, cfg.force_scalar_simd_ref);
        }

        int64_t pg_max_zm = std::numeric_limits<int64_t>::min() / 4;
        for (uint32_t i = 0U; i < B.n_tokens; ++i) {
          int64_t zm = anc_mid_q20 + static_cast<int64_t>(dots_i32[i]) * static_cast<int64_t>(step_qx);
          arena.flat_z_mid[cur_off + i] = zm;
          if (zm > pg_max_zm) pg_max_zm = zm;
        }
        arena.pg_meta[g_idx] = {
            p, cur_off, B.n_tokens, zh_q20,
            pg_max_zm + static_cast<int64_t>(zh_q20),
            0ULL, 0ULL, 0ULL, 0U};
        ++g_idx;
        cur_off += B.n_tokens;
      }

      int64_t s_anc_mid20 = s_shift_q20;
      int64_t max_cold_zhi20 = std::numeric_limits<int64_t>::min() / 4;
      uint64_t max_zh20 = 0ULL;
      for (uint32_t g = 0U; g < quick_unopened; ++g) {
        const auto& pm = arena.pg_meta[g];
        if (pm.z_half_hi > max_zh20) max_zh20 = pm.z_half_hi;
        int64_t p_mm = pm.max_z_hi - static_cast<int64_t>(pm.z_half_hi);
        if (p_mm > s_anc_mid20) s_anc_mid20 = p_mm;
        if (pm.max_z_hi > max_cold_zhi20) max_cold_zhi20 = pm.max_z_hi;
      }
      static constexpr uint64_t kSafeHalfQ20 = (6ULL << 20);  // 2*6 = 12 nats -> exp(-12)*2^20 = 6 > 0!
      static constexpr uint64_t kCutoff22Q20 = (22ULL << 20);
      const bool wide_simplex20 = (max_zh20 > kSafeHalfQ20);
      const int64_t s_sh20 = wide_simplex20 ? s_anc_mid20 : std::max<int64_t>(s_anc_mid20, max_cold_zhi20);

      // Step 2 (Q20): Single branchless AVX2-vectorized numerator num_base40[64] + exact outward scalar pad!
      arena.w_ret.resize(n_ret_q);
      uint64_t E_lo20 = 0ULL, E_hi20 = 0ULL;
      int64_t num_base40[64] = {};
      uint64_t num_pad40 = 0ULL;
      for (size_t i = 0; i < n_ret_q; ++i) {
        const RetainedTokenQ30* rt = arena.active_ret_ptrs[i];
        uint64_t alo64 = static_cast<uint64_t>(s_sh20 - arena.ret_scores[i].lo);
        uint64_t ahi64 = static_cast<uint64_t>(s_sh20 - arena.ret_scores[i].hi);
        uint32_t alo = static_cast<uint32_t>(std::min<uint64_t>(alo64, kCutoff22Q20));
        uint32_t ahi = static_cast<uint32_t>(std::min<uint64_t>(ahi64, kCutoff22Q20));
        uint32_t wlo = exp_neg_fast_leibniz_q20_iv(alo, exp_tbl).lo;
        uint32_t whi = exp_neg_fast_leibniz_q20_iv(ahi, exp_tbl).hi;
        if (wlo > whi) wlo = whi;
        arena.w_ret[i] = {wlo, whi};
        E_lo20 += wlo;
        E_hi20 += whi;
        num_pad40 += static_cast<uint64_t>(whi - wlo) * rt->v_linf_hi_q20 +
                     static_cast<uint64_t>(whi) * rt->v_max_w_q20;
        if (wlo > 0U) {
          const int32_t* vlo_p = rt->v_lo_q20;
          const int64_t w64 = static_cast<int64_t>(wlo);
          for (uint32_t s = 0U; s < d_v; ++s) {
            num_base40[s] += w64 * vlo_p[s];
          }
        }
      }

      arena.flat_w_lo.resize(quick_unopened_toks);
      arena.flat_w_hi.resize(quick_unopened_toks);
      uint64_t sum_W_lo20 = 0ULL, sum_W_mid20 = 0ULL;

      for (uint32_t g = 0U; g < quick_unopened; ++g) {
        auto& pm = arena.pg_meta[g];
        const SealedPageSketchV60& B = phys_pages[pm.phys_idx];
        if (!wide_simplex20 && static_cast<uint64_t>(static_cast<int64_t>(s_sh20) - pm.max_z_hi) >= kCutoff22Q20) {
          pm.W_lo = 0ULL;
          pm.W_mid = 0ULL;
          pm.W_hi = pm.n_tok;
          pm.all_below_cutoff = 1U;
          continue;
        }
        const uint32_t zh = static_cast<uint32_t>(pm.z_half_hi);
        uint64_t Wlo = 0ULL, Wmid = 0ULL, Whi = 0ULL;
        if (wide_simplex20) {
          for (uint32_t i = 0U; i < pm.n_tok; ++i) {
            const uint32_t idx = pm.offset + i;
            uint64_t nm64 = static_cast<uint64_t>(s_sh20 - arena.flat_z_mid[idx]);
            uint32_t wm = (nm64 >= kCutoff22Q20) ? 0U : exp_neg_fast_leibniz_q20_iv(static_cast<uint32_t>(nm64), exp_tbl).lo;
            arena.flat_w_lo[idx] = 0ULL;
            arena.flat_w_hi[idx] = wm;
            Wmid += wm;
            Whi += std::max<uint32_t>(1U, wm);
          }
        } else {
          const uint32_t e_nh = exp_neg_fast_leibniz_q20_iv(zh, exp_tbl).lo;
          const uint32_t e_n2h = exp_neg_fast_leibniz_q20_iv(zh << 1, exp_tbl).lo;
          for (uint32_t i = 0U; i < pm.n_tok; ++i) {
            const uint32_t idx = pm.offset + i;
            uint64_t na64 = static_cast<uint64_t>(s_sh20 - (arena.flat_z_mid[idx] + static_cast<int64_t>(zh)));
            if (na64 >= kCutoff22Q20) {
              arena.flat_w_lo[idx] = 0ULL;
              arena.flat_w_hi[idx] = 1ULL;
              Whi += 1ULL;
              continue;
            }
            Q20Iv eh = exp_neg_fast_leibniz_q20_iv(static_cast<uint32_t>(na64), exp_tbl);
            uint32_t whi = eh.hi;
            uint32_t wlo = static_cast<uint32_t>((static_cast<uint64_t>(eh.lo) * e_n2h) >> 20);
            uint32_t wmid = static_cast<uint32_t>((static_cast<uint64_t>(eh.lo) * e_nh) >> 20);
            if (wmid < wlo) wmid = wlo;
            if (wmid > whi) wmid = whi;
            arena.flat_w_lo[idx] = wlo;
            arena.flat_w_hi[idx] = whi;
            Wlo += wlo;
            Wmid += wmid;
            Whi += whi;
          }
        }
        pm.W_lo = Wlo;
        pm.W_mid = Wmid;
        pm.W_hi = Whi;
        sum_W_lo20 += Wlo;
        sum_W_mid20 += Wmid;
        if (Wmid > 0ULL) {
          const int32_t* vml = B.v_mean_lo_q20;
          const int64_t wm64 = static_cast<int64_t>(Wmid);
          num_pad40 += Wmid * B.v_mean_max_w_q20;
          for (uint32_t s = 0U; s < d_v; ++s) {
            num_base40[s] += wm64 * vml[s];
          }
        }
      }

      const uint64_t Lt_lo20 = E_lo20 + sum_W_mid20;
      const uint64_t Lt_hi20 = E_hi20 + sum_W_mid20;
      const uint64_t L_true_lo20 = E_lo20 + sum_W_lo20;
      require_v60(Lt_lo20 > 0ULL, "Gate V60 Q20 Lt_lo20 underflowed");

      int32_t yb_lo20[64] = {}, yb_hi20[64] = {};
      out_snap.yhat_midpoint_q30.resize(d_v);
      uint64_t mid_err_sq40 = 0ULL;
      uint64_t yb_sq40 = 0ULL;
      for (uint32_t s = 0U; s < d_v; ++s) {
        auto div40_by_20 = [](int64_t nv, uint64_t d_pos, uint64_t d_neg, bool up) noexcept -> int32_t {
          if (nv == 0) return 0;
          if (nv > 0) {
            uint64_t u = static_cast<uint64_t>(nv);
            uint64_t q = up ? ((u + d_pos - 1ULL) / d_pos) : (u / d_pos);
            return static_cast<int32_t>(q);
          }
          uint64_t u = static_cast<uint64_t>(-nv);
          uint64_t q = up ? (u / d_neg) : ((u + d_neg - 1ULL) / d_neg);
          return -static_cast<int32_t>(q);
        };
        int64_t nlo_s = num_base40[s] - static_cast<int64_t>(num_pad40);
        int64_t nhi_s = num_base40[s] + static_cast<int64_t>(num_pad40);
        int32_t ylo = div40_by_20(nlo_s, Lt_hi20, Lt_lo20, false);
        int32_t yhi = div40_by_20(nhi_s, Lt_lo20, Lt_hi20, true);
        yb_lo20[s] = ylo;
        yb_hi20[s] = yhi;
        int32_t mid20 = static_cast<int32_t>(floor_shr_i64(static_cast<int64_t>(ylo) + yhi, 1U));
        out_snap.yhat_midpoint_q30[s] = static_cast<int64_t>(mid20) * 1024LL;
        uint64_t rad = static_cast<uint64_t>(std::max(mid20 - ylo, yhi - mid20));
        mid_err_sq40 += rad * rad;
        uint64_t yba = static_cast<uint64_t>(std::max(std::abs(ylo), std::abs(yhi)));
        yb_sq40 += yba * yba;
      }

      const uint64_t eps_yhat_hi_q30 = static_cast<uint64_t>(isqrt_u64_up_fast(mid_err_sq40)) << 10;
      const uint32_t yb_norm_hi_q20 = static_cast<uint32_t>(isqrt_u64_up_fast(yb_sq40));
      uint64_t yhat_norm_lo_q30 = 0ULL, tau_budget_lo_q30 = 0ULL;
      compute_certified_tau_budget_lo_q30(
          out_snap.yhat_midpoint_q30.data(), d_v, cfg, yhat_norm_lo_q30, tau_budget_lo_q30);
      const uint64_t tot_res_q30 = checked_add_u64(eps_yhat_hi_q30, eps_quant_reserve_hi_q30);
      const bool budget_exhausted = (tot_res_q30 >= tau_budget_lo_q30);

      // Step 3 (Q20): Pure 64-bit Value-Scatter / Radius Upper Bound & Page Ranking!
      uint64_t simplex_diam_q20 = 0ULL;
      uint64_t err_num_q20 = 0ULL;
      for (size_t i = 0; i < n_ret_q; ++i) {
        uint64_t dn = static_cast<uint64_t>(arena.active_ret_ptrs[i]->v_norm_hi_q20) + yb_norm_hi_q20;
        if (dn > simplex_diam_q20) simplex_diam_q20 = dn;
        uint32_t dw = static_cast<uint32_t>(arena.w_ret[i].hi - arena.w_ret[i].lo);
        if (dw != 0U) {
          err_num_q20 += (static_cast<uint64_t>(dw) * dn + (kOneQ20U - 1U)) >> 20;
        }
      }

      arena.ranked_pages.clear();
      for (uint32_t g = 0U; g < quick_unopened; ++g) {
        auto& pm = arena.pg_meta[g];
        const SealedPageSketchV60& B = phys_pages[pm.phys_idx];
        uint64_t dm_sq40 = 0ULL;
        for (uint32_t s = 0U; s < d_v; ++s) {
          int32_t dlo = B.v_mean_lo_q20[s] - yb_hi20[s];
          int32_t dhi = B.v_mean_hi_q20[s] - yb_lo20[s];
          uint64_t mx = static_cast<uint64_t>(std::max(std::abs(dlo), std::abs(dhi)));
          dm_sq40 += mx * mx;
        }
        uint64_t d_mean_q20 = isqrt_u64_up_fast(dm_sq40);
        uint64_t pg_diam_q20 = d_mean_q20 + B.R_val_radius_hi_q20;
        if (pg_diam_q20 > simplex_diam_q20) simplex_diam_q20 = pg_diam_q20;

        if (wide_simplex20 || L_true_lo20 == 0ULL) {
          uint64_t prio = ((std::min<uint64_t>(pm.z_half_hi, 1024ULL * kOneQ20U) *
                            std::max<uint64_t>(1ULL, pg_diam_q20)) + (kOneQ20U - 1U)) >> 10;
          arena.ranked_pages.push_back({prio, pm.phys_idx});
          continue;
        }
        if (pm.W_hi == 0ULL) {
          arena.ranked_pages.push_back({0ULL, pm.phys_idx});
          continue;
        }
        uint64_t dW = std::max((pm.W_hi > pm.W_mid) ? (pm.W_hi - pm.W_mid) : 0ULL,
                               (pm.W_mid > pm.W_lo) ? (pm.W_mid - pm.W_lo) : 0ULL);
        uint64_t term_mass = (dW * d_mean_q20 + (kOneQ20U - 1U)) >> 20;

        uint64_t dev_l1 = 0ULL;
        uint64_t dev_l2 = 0ULL;
        if (pm.all_below_cutoff != 0U) {
          dev_l1 = pm.n_tok;
          dev_l2 = isqrt_u64_up_fast(pm.n_tok);
        } else {
          const uint64_t c0 = pm.W_mid / pm.n_tok;
          uint64_t dev_sq40 = 0ULL;
          for (uint32_t i = 0U; i < pm.n_tok; ++i) {
            const uint32_t idx = pm.offset + i;
            uint64_t whi = arena.flat_w_hi[idx];
            uint64_t wlo = arena.flat_w_lo[idx];
            uint64_t d1 = (whi >= c0) ? (whi - c0) : (c0 - whi);
            uint64_t d2 = (wlo >= c0) ? (wlo - c0) : (c0 - wlo);
            uint64_t dvi = std::max(d1, d2);
            dev_l1 += dvi;
            dev_sq40 += dvi * dvi;
          }
          dev_l2 = isqrt_u64_up_fast(dev_sq40);
        }
        uint64_t cs_bnd = (static_cast<uint64_t>(B.sqrt_v_scatter_S_hi_q20) * dev_l2 + (kOneQ20U - 1U)) >> 20;
        uint64_t l1_bnd = (static_cast<uint64_t>(B.R_val_radius_hi_q20) * dev_l1 + (kOneQ20U - 1U)) >> 20;
        uint64_t pg_c_q20 = term_mass + std::min(cs_bnd, l1_bnd);
        err_num_q20 += pg_c_q20;
        arena.ranked_pages.push_back({pg_c_q20 << 10, pm.phys_idx});
      }

      // Scale z_half_hi and flat_z_mid back to Q30 so diagnostic/NC readers see consistent Q30 units!
      for (uint32_t g = 0U; g < quick_unopened; ++g) {
        arena.pg_meta[g].z_half_hi <<= 10;
      }
      for (uint32_t idx = 0U; idx < quick_unopened_toks; ++idx) {
        arena.flat_z_mid[idx] *= 1024LL;
      }

      uint64_t active_bnd_q20 = simplex_diam_q20;
      if (!wide_simplex20 && L_true_lo20 > 0ULL) {
        u128 sc_n = static_cast<u128>(err_num_q20) << 20;
        u128 q_up = (sc_n + (L_true_lo20 - 1ULL)) / L_true_lo20;
        if (q_up < static_cast<u128>(active_bnd_q20)) active_bnd_q20 = static_cast<uint64_t>(q_up);
      }
      const uint64_t total_bound_hi_q30 = checked_add_u64(active_bnd_q20 << 10, tot_res_q30);
      const bool certified = (!budget_exhausted) && (total_bound_hi_q30 <= tau_budget_lo_q30);

      out_snap.pages_remaining = quick_unopened;
      out_snap.certified = certified;
      out_snap.yhat_mid_norm_lo_q30 = yhat_norm_lo_q30;
      out_snap.tau_budget_lo_q30 = tau_budget_lo_q30;
      out_snap.eps_yhat_hi_q30 = eps_yhat_hi_q30;
      out_snap.eps_quant_hi_q30 = eps_quant_reserve_hi_q30;
      out_snap.total_bound_hi_q30 = total_bound_hi_q30;
      if (!certified) {
        std::sort(arena.ranked_pages.begin(), arena.ranked_pages.end(),
                  [](const auto& a, const auto& b) {
                    return (a.first != b.first) ? (a.first > b.first) : (a.second < b.second);
                  });
      } else {
        arena.ranked_pages.clear();
      }
      return;
    }
  }

  // Decompose query x into midpoint x_mid[r], radius x_rad[r], and abs_hi x_abs_hi[r] on the stack!
  // Validate |x[r]| <= 2^45 (~32,768 in real units) ONCE on entry so inner 64-channel loops are branch-free!
  static constexpr uint64_t kFastLoopSafeCapQ30 = (1ULL << 45);
  int64_t x_mid[64] = {};
  uint64_t x_rad[64] = {};
  uint64_t x_abs_hi[64] = {};
  uint64_t x_abs_sq_q30[64] = {};
  bool x_is_pt = true;
  bool x_is_small_width = true;  // true whenever query_x_q30[r].hi - lo <= 1 ULP (all float32/float64 queries!)
  u128 x_full_sq = 0U;
  uint64_t x_l1_sum_q30 = 0ULL;
  for (uint32_t r = 0U; r < d_k; ++r) {
    int64_t xm = floor_shr_i64(checked_add_i64(query_x_q30[r].lo, query_x_q30[r].hi), 1U);
    uint64_t xr = std::max(abs_i64_to_u64(query_x_q30[r].hi - xm),
                           abs_i64_to_u64(xm - query_x_q30[r].lo));
    uint64_t xa = std::max(abs_i64_to_u64(query_x_q30[r].lo), abs_i64_to_u64(query_x_q30[r].hi));
    require_v60(xa <= kFastLoopSafeCapQ30, "Gate V60 query coordinate exceeds 2^15 real range");
    x_mid[r] = xm;
    x_rad[r] = xr;
    x_abs_hi[r] = xa;
    x_abs_sq_q30[r] = mul_q30_up_fast(xa, xa);
    x_l1_sum_q30 += xa;
    if (xr != 0ULL) x_is_pt = false;
    if (xr > 1ULL) x_is_small_width = false;
    x_full_sq += static_cast<u128>(xa) * static_cast<u128>(xa);
  }
  const uint64_t x_norm_hi_q30 = isqrt_u128_up(x_full_sq);

  // Step 1A: Exact retained token scores <k_i, x> in Q30
  // Fast midpoint+1ULP path when both query and retained keys are <=1-ULP IEEE intervals (64 int64 muls -> AVX2/scalar 64-bit!):
  const size_t n_ret = arena.active_ret_ptrs.size();
  arena.ret_scores.resize(n_ret);
  int64_t s_shift = std::numeric_limits<int64_t>::min() / 2;

  for (size_t i = 0; i < n_ret; ++i) {
    const SignedQ30Iv* kp = arena.active_ret_ptrs[i]->k_q30.data();
    if (x_is_pt) {
      i128 acc_base = 0;
      i128 neg_adj = 0;
      i128 pos_adj = 0;
      for (uint32_t r = 0U; r < d_k; ++r) {
        int64_t xm = x_mid[r];
        int64_t kl = kp[r].lo;
        int64_t kw = kp[r].hi - kl;
        acc_base += static_cast<i128>(kl) * static_cast<i128>(xm);
        if (kw != 0LL) {
          if (xm >= 0LL) {
            pos_adj += static_cast<i128>(kw) * static_cast<i128>(xm);
          } else {
            neg_adj += static_cast<i128>(kw) * static_cast<i128>(-xm);
          }
        }
      }
      i128 acc_lo = acc_base - neg_adj;
      i128 acc_hi = acc_base + pos_adj;
      int64_t zlo = static_cast<int64_t>(acc_lo >> 30);
      int64_t zhi = -static_cast<int64_t>((-acc_hi) >> 30);
      arena.ret_scores[i] = {zlo, zhi};
      if (zhi > s_shift) s_shift = zhi;
      continue;
    }
    (void)x_is_small_width;
    (void)x_l1_sum_q30;
    i128 acc_lo = 0, acc_hi = 0;
    for (uint32_t r = 0U; r < d_k; ++r) {
      i128 p1 = static_cast<i128>(kp[r].lo) * query_x_q30[r].lo;
      i128 p2 = static_cast<i128>(kp[r].lo) * query_x_q30[r].hi;
      i128 p3 = static_cast<i128>(kp[r].hi) * query_x_q30[r].lo;
      i128 p4 = static_cast<i128>(kp[r].hi) * query_x_q30[r].hi;
      acc_lo += std::min(std::min(p1, p2), std::min(p3, p4));
      acc_hi += std::max(std::max(p1, p2), std::max(p3, p4));
    }
    int64_t zlo = static_cast<int64_t>(floor_shr_i128(acc_lo, 30U));
    int64_t zhi = -static_cast<int64_t>(floor_shr_i128(-acc_hi, 30U));
    arena.ret_scores[i] = {zlo, zhi};
    if (zhi > s_shift) s_shift = zhi;
  }

  // Step 1B: Unopened sealed pages — absorb per-channel scales into INT16 query & run AVX2 SIMD kernel!
  uint32_t unopened_cnt = 0U;
  uint32_t total_unopened_toks = 0U;
  for (uint32_t p = 0U; p < num_phys_pages; ++p) {
    require_v60(phys_pages[p].cache_epoch_tag == expected_epochs[p],
                "Gate V60 stale physical KV page cache_epoch_tag rejected fail-closed");
    require_v60(phys_pages[p].d_k == d_k && phys_pages[p].d_v == d_v,
                "Gate V60 physical page dimension mismatch");
    if (arena.page_is_open[p] == 0U) {
      ++unopened_cnt;
      total_unopened_toks += phys_pages[p].n_tokens;
    }
  }
  require_v60(n_ret > 0U || unopened_cnt > 0U, "Gate V60 empty head");

  arena.pg_meta.resize(unopened_cnt);
  arena.flat_z_mid.resize(total_unopened_toks);

  int16_t qx16_i8_padded[64] = {};
  int16_t qx16_i4_even[32] = {};
  int16_t qx16_i4_odd[32] = {};
  int64_t x_tilde_mid[64] = {};
  uint64_t x_tilde_rad[64] = {};
  int32_t tok_dots_i32[64] = {};  // page_size <= 64

  bool has_cached_mask = false;
  uint64_t cached_hi_mask = 0ULL;
  uint64_t cached_xh_norm_q30 = 0ULL;
  uint64_t cached_xl_norm_q30 = 0ULL;

  uint32_t g_idx = 0U;
  uint32_t cur_off = 0U;
  for (uint32_t p = 0U; p < num_phys_pages; ++p) {
    if (arena.page_is_open[p] != 0U) continue;
    const SealedPageSketchV60& B = phys_pages[p];
    require_v60(B.n_tokens <= 64U, "Gate V60 page n_tokens > 64 stack buffer");

    // 1) Page anchor dot product & absorbed-scale query x_tilde fused into a single 64-channel pass!
    i128 anc_acc = 0;
    uint64_t anc_rad = 0ULL;
    uint64_t max_xt_abs_q30 = 0ULL;
    const int64_t* ka_ptr = B.k_anchor_pt_q30.data();
    const uint64_t* sc_ptr = B.scale_ch_q30.data();

    if (x_is_pt) {
      for (uint32_t r = 0U; r < d_k; ++r) {
        int64_t xm = x_mid[r];
        anc_acc += static_cast<i128>(ka_ptr[r]) * static_cast<i128>(xm);
        uint64_t sc = sc_ptr[r];
        int64_t xtm = (sc == 0ULL) ? 0LL : static_cast<int64_t>((static_cast<i128>(sc) * xm) >> 30);
        // Note: arithmetic right shift of i128 in GCC/Clang == floor_shr_i128!
        x_tilde_mid[r] = xtm;
        x_tilde_rad[r] = (sc == 0ULL) ? 0ULL : 1ULL;
        uint64_t am = (xtm >= 0LL) ? static_cast<uint64_t>(xtm) : static_cast<uint64_t>(-xtm);
        if (am > max_xt_abs_q30) max_xt_abs_q30 = am;
      }
    } else {
      for (uint32_t r = 0U; r < d_k; ++r) {
        int64_t ka = ka_ptr[r];
        anc_acc += static_cast<i128>(ka) * static_cast<i128>(x_mid[r]);
        anc_rad += mul_q30_up_fast(abs_i64_to_u64(ka), x_rad[r]);
        uint64_t sc = sc_ptr[r];
        int64_t xtm = (sc == 0ULL) ? 0LL : static_cast<int64_t>(floor_shr_i128(static_cast<i128>(sc) * x_mid[r], 30U));
        x_tilde_mid[r] = xtm;
        x_tilde_rad[r] = (sc == 0ULL) ? 0ULL : (1ULL + mul_q30_up_fast(sc, x_rad[r]));
        uint64_t am = abs_i64_to_u64(xtm);
        if (am > max_xt_abs_q30) max_xt_abs_q30 = am;
      }
    }
    int64_t anc_mid_q30 = static_cast<int64_t>(anc_acc >> 30);
    anc_rad += 1ULL;

    // 2) Dyadic power-of-2 INT16 query quantizer with 64-bit Q30 residual sum (0 u128 squares!)
    uint32_t sh_qx = 0U;
    if (max_xt_abs_q30 > 32767ULL) {
      uint32_t bw_xt = 64U - static_cast<uint32_t>(__builtin_clzll(max_xt_abs_q30));
      sh_qx = (bw_xt > 15U) ? (bw_xt - 15U) : 0U;
      if ((max_xt_abs_q30 >> sh_qx) > 32767ULL) ++sh_qx;
    }
    const uint64_t step_qx_q30 = (max_xt_abs_q30 > 0ULL) ? (1ULL << sh_qx) : 0ULL;
    const uint64_t half_step_qx = (sh_qx > 0U) ? (1ULL << (sh_qx - 1U)) : 0ULL;
    // Note: each rem <= half_step_qx + xtr < 2^31 in typical scale; pre-shift rem by sh_rem so sum(rem^2) fits in uint64_t!
    const uint32_t sh_rem = (sh_qx > 26U) ? (sh_qx - 26U) : 0U;
    uint64_t eps_xt_sq64 = 0ULL;

    auto quantize_xt_ch_fast = [&](uint32_t r) noexcept -> int16_t {
      int64_t xtm = x_tilde_mid[r];
      if (step_qx_q30 == 0ULL || xtm == 0LL) {
        uint64_t rem = abs_i64_to_u64(xtm) + x_tilde_rad[r];
        uint64_t rs = (sh_rem > 0U) ? ((rem + ((1ULL << sh_rem) - 1ULL)) >> sh_rem) : rem;
        eps_xt_sq64 += rs * rs;
        return 0;
      }
      bool neg = (xtm < 0LL);
      uint64_t mag = (abs_i64_to_u64(xtm) + half_step_qx) >> sh_qx;
      if (mag > 32767ULL) mag = 32767ULL;
      int16_t q16 = static_cast<int16_t>(neg ? -static_cast<int32_t>(mag) : static_cast<int32_t>(mag));
      int64_t recon = static_cast<int64_t>(q16) * static_cast<int64_t>(step_qx_q30);
      uint64_t rem = abs_i64_to_u64(xtm - recon) + x_tilde_rad[r];
      uint64_t rs = (sh_rem > 0U) ? ((rem + ((1ULL << sh_rem) - 1ULL)) >> sh_rem) : rem;
      eps_xt_sq64 += rs * rs;
      return q16;
    };

    for (uint32_t u = 0U; u < B.n_int8_ch; ++u) {
      qx16_i8_padded[u] = quantize_xt_ch_fast(B.int8_ch_indices[u]);
    }
    for (uint32_t u = B.n_int8_ch; u < B.stride_int8_16; ++u) {
      qx16_i8_padded[u] = 0;
    }
    const uint32_t half4 = B.n_int4_ch >> 1;
    for (uint32_t b = 0U; b < half4; ++b) {
      qx16_i4_even[b] = quantize_xt_ch_fast(B.int4_even_ch_indices[b]);
      qx16_i4_odd[b] = quantize_xt_ch_fast(B.int4_odd_ch_indices[b]);
    }
    const uint64_t eps_xt_hi_q30 = isqrt_u64_up_fast(eps_xt_sq64) << sh_rem;
    const uint64_t query_quant_err_hi_q30 = mul_q30_up_fast(B.q_int_l2_max_hi_q30, eps_xt_hi_q30);

    // 3) Key-sketch inner-product perturbation bound rho_k_hi_q30 (caching subspace norms across pages!)
    uint64_t rho_k_hi_q30 = 0ULL;
    if (B.mode == SketchModeV60::MODE_0_V59_UNIFORM_INT8_ISO_64B) {
      rho_k_hi_q30 = mul_q30_up_fast(B.uniform_eps_k_hi_q30, x_norm_hi_q30);
    } else {
      const uint64_t hi_mask = (B.mask_int8 != 0ULL) ? B.mask_int8 : B.mask_int4;
      if (!has_cached_mask || hi_mask != cached_hi_mask) {
        uint64_t xh_sq30 = 0ULL, xl_sq30 = 0ULL;
        for (uint32_t r = 0U; r < d_k; ++r) {
          if (((hi_mask >> r) & 1ULL) != 0ULL) {
            xh_sq30 += x_abs_sq_q30[r];
          } else {
            xl_sq30 += x_abs_sq_q30[r];
          }
        }
        cached_hi_mask = hi_mask;
        cached_xh_norm_q30 = sqrt_q30_up(xh_sq30);
        cached_xl_norm_q30 = sqrt_q30_up(xl_sq30);
        has_cached_mask = true;
      }
      rho_k_hi_q30 = mul_q30_up_fast(B.eps_hi_sub_q30, cached_xh_norm_q30) +
                     mul_q30_up_fast(B.eps_lo_sub_q30, cached_xl_norm_q30);

      if (cfg.use_ellipsoidal_cs_bound) {
        uint64_t box_l1_hi = 0ULL;
        uint64_t ell_sq_q30 = 0ULL;
        const uint64_t* ech_ptr = B.e_ch_hi_q30.data();
        for (uint32_t r = 0U; r < d_k; ++r) {
          uint64_t ex_r = mul_q30_up_fast(ech_ptr[r], x_abs_hi[r]);
          box_l1_hi += ex_r;
          ell_sq_q30 += mul_q30_up_fast(ex_r, ex_r);
        }
        uint64_t ell_cs_hi = mul_q30_up_fast(B.gamma_ellipsoid_hi_q30, sqrt_q30_up(ell_sq_q30));
        rho_k_hi_q30 = std::min(rho_k_hi_q30, std::min(box_l1_hi, ell_cs_hi));
      }
    }

    const uint64_t page_z_half_hi = rho_k_hi_q30 + query_quant_err_hi_q30 + anc_rad + 1ULL;

    // 4) Execute AVX2 SIMD INT8xINT16 + packed INT4xINT16 page dot products!
    page_dots_int8_x_int16_avx2(
        B.int8_keys_padded.data(), B.n_tokens, B.stride_int8_16,
        qx16_i8_padded, tok_dots_i32, cfg.force_scalar_simd_ref);
    if (B.n_int4_ch > 0U) {
      page_dots_packed_midriser_int4_x_int16_avx2(
          B.packed_int4_keys.data(), B.n_tokens, B.n_int4_ch,
          qx16_i4_even, qx16_i4_odd, tok_dots_i32, cfg.force_scalar_simd_ref);
    }

    int64_t pg_max_zm = std::numeric_limits<int64_t>::min() / 2;
    for (uint32_t i = 0U; i < B.n_tokens; ++i) {
      int64_t delta_q30 = static_cast<int64_t>(tok_dots_i32[i]) * static_cast<int64_t>(step_qx_q30);
      int64_t zm = anc_mid_q30 + delta_q30;
      arena.flat_z_mid[cur_off + i] = zm;
      if (zm > pg_max_zm) pg_max_zm = zm;
    }

    arena.pg_meta[g_idx] = {
        p, cur_off, B.n_tokens, page_z_half_hi,
        pg_max_zm + static_cast<int64_t>(page_z_half_hi),
        0ULL, 0ULL, 0ULL, 0U};
    ++g_idx;
    cur_off += B.n_tokens;
  }

  // Determine underflow-immune shift S_anchor_mid = max(max_ret_hi, max_cold_z_mid)
  // and check whether max_g z_half_hi <= 10.0 nats (so s_shift = max(S_anchor_mid, max_cold_z_hi)
  // guarantees L_tilde_lo > 0 and L_true_lo >= exp(-20)*2^30 >= 2 > 0 without underflow!).
  int64_t s_anchor_mid = s_shift;
  int64_t max_cold_z_hi = std::numeric_limits<int64_t>::min() / 2;
  uint64_t max_page_zh = 0ULL;
  for (uint32_t g = 0U; g < unopened_cnt; ++g) {
    const auto& pm = arena.pg_meta[g];
    if (pm.z_half_hi > max_page_zh) max_page_zh = pm.z_half_hi;
    int64_t pg_max_mid = pm.max_z_hi - static_cast<int64_t>(pm.z_half_hi);
    if (pg_max_mid > s_anchor_mid) s_anchor_mid = pg_max_mid;
    if (pm.max_z_hi > max_cold_z_hi) max_cold_z_hi = pm.max_z_hi;
  }
  static constexpr uint64_t kSafeHalfShiftQ30 = (9ULL << 30);  // 2 * 9 = 18 nats -> exp(-18)*2^30 >= 16 ULPs!
  const bool wide_uncertainty_simplex_regime = (max_page_zh > kSafeHalfShiftQ30);
  s_shift = wide_uncertainty_simplex_regime ? s_anchor_mid : std::max(s_anchor_mid, max_cold_z_hi);

  // Step 2: Shifted Q30 Leibniz weights & Value-Cold surrogate numerator accumulation
  arena.w_ret.resize(n_ret);
  uint64_t E_lo = 0ULL, E_hi = 0ULL;
  i128 num_lo[64] = {};
  i128 num_hi[64] = {};

  for (size_t i = 0; i < n_ret; ++i) {
    uint64_t arg_lo_u = static_cast<uint64_t>(s_shift - arena.ret_scores[i].lo);
    uint64_t arg_hi_u = static_cast<uint64_t>(s_shift - arena.ret_scores[i].hi);
    uint64_t wlo = exp_neg_fast_leibniz_q30_iv(arg_lo_u).lo;
    uint64_t whi = exp_neg_fast_leibniz_q30_iv(arg_hi_u).hi;
    if (wlo > whi) wlo = whi;
    arena.w_ret[i] = {wlo, whi};
    E_lo += wlo;
    E_hi += whi;
    const SignedQ30Iv* vp = arena.active_ret_ptrs[i]->v_q30.data();
    for (uint32_t s = 0U; s < d_v; ++s) {
      int64_t vlo = vp[s].lo;
      int64_t vhi = vp[s].hi;
      num_lo[s] += (vlo >= 0) ? (static_cast<i128>(wlo) * vlo) : (static_cast<i128>(whi) * vlo);
      num_hi[s] += (vhi >= 0) ? (static_cast<i128>(whi) * vhi) : (static_cast<i128>(wlo) * vhi);
    }
  }

  arena.flat_w_lo.resize(total_unopened_toks);
  arena.flat_w_hi.resize(total_unopened_toks);
  uint64_t sum_W_lo = 0ULL;
  uint64_t sum_W_mid = 0ULL;
  static constexpr uint64_t kCutoff32Q30 = (32ULL << 30);

  for (uint32_t g = 0U; g < unopened_cnt; ++g) {
    auto& pm = arena.pg_meta[g];
    const SealedPageSketchV60& B = phys_pages[pm.phys_idx];
    // Exact O(1) Page-Max Cutoff Fast Path: if s_shift - pm.max_z_hi >= 32.0 nats (kCutoff32Q30),
    // EVERY token in the page has neg_arg >= kCutoff32Q30 -> wlo = 0, wmid = 0, whi = 1 ULP!
    if (!wide_uncertainty_simplex_regime &&
        static_cast<uint64_t>(s_shift - pm.max_z_hi) >= kCutoff32Q30) {
      pm.W_lo = 0ULL;
      pm.W_mid = 0ULL;
      pm.W_hi = pm.n_tok;
      pm.all_below_cutoff = 1U;
      continue;
    }
    const uint64_t zh = pm.z_half_hi;
    const uint64_t e_neg_half_lo = exp_neg_fast_leibniz_q30_iv(zh).lo;
    const uint64_t e_neg_2half_lo = exp_neg_fast_leibniz_q30_iv(zh << 1).lo;
    uint64_t W_lo = 0ULL, W_mid = 0ULL, W_hi = 0ULL;

    if (wide_uncertainty_simplex_regime) {
      // Midpoint-shifted evaluation: s_shift == s_anchor_mid >= flat_z_mid[idx] for all tokens!
      for (uint32_t i = 0U; i < pm.n_tok; ++i) {
        const uint32_t idx = pm.offset + i;
        const uint64_t neg_mid_arg = static_cast<uint64_t>(s_shift - arena.flat_z_mid[idx]);
        uint64_t wmid = (neg_mid_arg >= kCutoff32Q30) ? 0ULL : exp_neg_fast_leibniz_q30_iv(neg_mid_arg).lo;
        arena.flat_w_lo[idx] = 0ULL;
        arena.flat_w_hi[idx] = wmid;
        W_mid += wmid;
        W_hi += std::max<uint64_t>(1ULL, wmid);
      }
    } else {
      for (uint32_t i = 0U; i < pm.n_tok; ++i) {
        const uint32_t idx = pm.offset + i;
        const int64_t z_hi = arena.flat_z_mid[idx] + static_cast<int64_t>(zh);
        const uint64_t neg_arg = static_cast<uint64_t>(s_shift - z_hi);
        if (neg_arg >= kCutoff32Q30) {
          arena.flat_w_lo[idx] = 0ULL;
          arena.flat_w_hi[idx] = 1ULL;
          W_hi += 1ULL;
          continue;
        }
        Q30Iv e_hi = exp_neg_fast_leibniz_q30_iv(neg_arg);
        uint64_t whi = e_hi.hi;
        uint64_t wlo = static_cast<uint64_t>((static_cast<u128>(e_hi.lo) * e_neg_2half_lo) >> 30);
        uint64_t wmid = static_cast<uint64_t>((static_cast<u128>(e_hi.lo) * e_neg_half_lo) >> 30);
        if (wmid < wlo) wmid = wlo;
        if (wmid > whi) wmid = whi;
        arena.flat_w_lo[idx] = wlo;
        arena.flat_w_hi[idx] = whi;
        W_lo += wlo;
        W_mid += wmid;
        W_hi += whi;
      }
    }
    pm.W_lo = W_lo;
    pm.W_mid = W_mid;
    pm.W_hi = W_hi;
    sum_W_lo += W_lo;
    sum_W_mid += W_mid;

    if (W_mid > 0ULL) {
      const SignedQ30Iv* vmp = B.v_mean_q30.data();
      for (uint32_t s = 0U; s < d_v; ++s) {
        num_lo[s] += static_cast<i128>(W_mid) * static_cast<i128>(vmp[s].lo);
        num_hi[s] += static_cast<i128>(W_mid) * static_cast<i128>(vmp[s].hi);
      }
    }
  }

  // Note: num_lo/num_hi currently hold products of (Q30 * Q30) = scale 2^60!
  // Dividing directly by L_tilde (scale 2^30) yields Q30 WITHOUT shifting left by 30!
  const uint64_t L_tilde_lo = E_lo + sum_W_mid;
  const uint64_t L_tilde_hi = E_hi + sum_W_mid;
  const uint64_t L_true_lo = E_lo + sum_W_lo;
  require_v60(L_tilde_lo > 0ULL, "Gate V60 Q30 L_tilde_lo underflowed to zero");

  SignedQ30Iv yhat_box[64] = {};
  out_snap.yhat_midpoint_q30.resize(d_v);
  u128 mid_err_sq = 0U;
  u128 yhat_box_sq_hi = 0U;

  for (uint32_t s = 0U; s < d_v; ++s) {
    auto div_q60_by_q30 = [&](i128 nv_q60, bool up) -> int64_t {
      if (nv_q60 == 0) return 0LL;
      if (nv_q60 > 0) {
        uint64_t d = up ? L_tilde_lo : L_tilde_hi;
        return static_cast<int64_t>(div_u128_by_u64_exact(static_cast<u128>(nv_q60), d, up));
      }
      u128 un = abs_i128_to_u128(nv_q60);
      uint64_t d = up ? L_tilde_hi : L_tilde_lo;
      return -static_cast<int64_t>(div_u128_by_u64_exact(un, d, !up));
    };
    int64_t y_lo = div_q60_by_q30(num_lo[s], false);
    int64_t y_hi = div_q60_by_q30(num_hi[s], true);
    yhat_box[s] = {y_lo, y_hi};
    int64_t mid = floor_shr_i64(y_lo + y_hi, 1U);
    out_snap.yhat_midpoint_q30[s] = mid;
    uint64_t rad = std::max(abs_i64_to_u64(mid - y_lo), abs_i64_to_u64(y_hi - mid));
    mid_err_sq += static_cast<u128>(rad) * static_cast<u128>(rad);
    uint64_t yb_abs = std::max(abs_i64_to_u64(y_lo), abs_i64_to_u64(y_hi));
    yhat_box_sq_hi += static_cast<u128>(yb_abs) * static_cast<u128>(yb_abs);
  }
  const uint64_t eps_yhat_hi = isqrt_u128_up(mid_err_sq);
  const uint64_t yhat_box_norm_hi = isqrt_u128_up(yhat_box_sq_hi);
  uint64_t yhat_norm_lo = 0ULL, tau_budget_lo = 0ULL;
  compute_certified_tau_budget_lo_q30(
      out_snap.yhat_midpoint_q30.data(), d_v, cfg, yhat_norm_lo, tau_budget_lo);
  const uint64_t tot_res = checked_add_u64(eps_yhat_hi, eps_quant_reserve_hi_q30);
  const bool budget_exhausted = (tot_res >= tau_budget_lo);

  arena.ranked_pages.clear();
  if (unopened_cnt == 0U) {
    out_snap.pages_remaining = 0U;
    out_snap.certified = (!budget_exhausted);
    out_snap.yhat_mid_norm_lo_q30 = yhat_norm_lo;
    out_snap.tau_budget_lo_q30 = tau_budget_lo;
    out_snap.eps_yhat_hi_q30 = eps_yhat_hi;
    out_snap.eps_quant_hi_q30 = eps_quant_reserve_hi_q30;
    out_snap.total_bound_hi_q30 = tot_res;
    return;
  }

  // Step 3: Zero-Sum Value-Scatter / Radius Upper Bound & Page Ranking (0 heap allocations!)
  // For retained tokens, dw_ret <= ~4 ULPs of Q30, so triangle bound ||v_i - yhat|| <= ||v_i||_hi + ||yhat||_hi
  // avoids n_ret square roots while adding < 1e-7!
  // Convex-hull simplex diameter cap ||y_true - yhat_true||_2 <= max_all ||v_k - yhat_box||_2
  uint64_t simplex_diam_hi = 0ULL;
  uint64_t err_num_hi = 0ULL;
  for (size_t i = 0; i < n_ret; ++i) {
    uint64_t dn_hi = arena.active_ret_ptrs[i]->v_norm_hi_q30 + yhat_box_norm_hi;
    if (dn_hi > simplex_diam_hi) simplex_diam_hi = dn_hi;
    uint64_t dw = arena.w_ret[i].hi - arena.w_ret[i].lo;
    if (dw == 0ULL) continue;
    err_num_hi = checked_add_u64(err_num_hi, mul_q30_up(dw, dn_hi));
  }

  for (uint32_t g = 0U; g < unopened_cnt; ++g) {
    const auto& pm = arena.pg_meta[g];
    const SealedPageSketchV60& B = phys_pages[pm.phys_idx];
    u128 dm_sq = 0U;
    for (uint32_t s = 0U; s < d_v; ++s) {
      int64_t dlo = B.v_mean_q30[s].lo - yhat_box[s].hi;
      int64_t dhi = B.v_mean_q30[s].hi - yhat_box[s].lo;
      uint64_t mx = std::max(abs_i64_to_u64(dlo), abs_i64_to_u64(dhi));
      dm_sq += static_cast<u128>(mx) * static_cast<u128>(mx);
    }
    uint64_t d_mean_hi = isqrt_u128_up(dm_sq);
    uint64_t pg_diam_hi = checked_add_u64(d_mean_hi, B.R_val_radius_hi_q30);
    if (pg_diam_hi > simplex_diam_hi) simplex_diam_hi = pg_diam_hi;

    if (wide_uncertainty_simplex_regime || L_true_lo == 0ULL) {
      // Rank by worst-case page value excursion weighted by page logit uncertainty
      uint64_t prio = mul_q30_up(std::min<uint64_t>(pm.z_half_hi, 1024ULL * kOneQ30U),
                                 std::max<uint64_t>(1ULL, pg_diam_hi));
      arena.ranked_pages.push_back({prio, pm.phys_idx});
      continue;
    }

    if (pm.W_hi == 0ULL) {
      arena.ranked_pages.push_back({0ULL, pm.phys_idx});
      continue;
    }
    uint64_t dW_hi = std::max((pm.W_hi > pm.W_mid) ? (pm.W_hi - pm.W_mid) : 0ULL,
                              (pm.W_mid > pm.W_lo) ? (pm.W_mid - pm.W_lo) : 0ULL);
    uint64_t term_mass = mul_q30_up(dW_hi, d_mean_hi);

    uint64_t dev_l1_hi = 0ULL;
    uint64_t dev_l2_hi = 0ULL;
    if (pm.all_below_cutoff != 0U) {
      dev_l1_hi = pm.n_tok;
      dev_l2_hi = isqrt_u64_up_fast(pm.n_tok);
    } else {
      const uint64_t c0_w = pm.W_mid / pm.n_tok;
      u128 dev_sq_q60 = 0U;
      for (uint32_t i = 0U; i < pm.n_tok; ++i) {
        const uint32_t idx = pm.offset + i;
        uint64_t whi = arena.flat_w_hi[idx];
        uint64_t wlo = arena.flat_w_lo[idx];
        uint64_t d1 = (whi >= c0_w) ? (whi - c0_w) : (c0_w - whi);
        uint64_t d2 = (wlo >= c0_w) ? (wlo - c0_w) : (c0_w - wlo);
        uint64_t dvi = std::max(d1, d2);
        dev_l1_hi += dvi;
        dev_sq_q60 += static_cast<u128>(dvi) * static_cast<u128>(dvi);
      }
      dev_l2_hi = isqrt_u128_up(dev_sq_q60);
    }
    uint64_t cs_bnd = mul_q30_up(sqrt_q30_up(B.v_scatter_S_hi_q30), dev_l2_hi);
    uint64_t l1_bnd = mul_q30_up(B.R_val_radius_hi_q30, dev_l1_hi);
    uint64_t pg_contrib = checked_add_u64(term_mass, std::min(cs_bnd, l1_bnd));
    err_num_hi = checked_add_u64(err_num_hi, pg_contrib);
    arena.ranked_pages.push_back({pg_contrib, pm.phys_idx});
  }

  uint64_t active_bound_hi = simplex_diam_hi;
  if (!wide_uncertainty_simplex_regime && L_true_lo > 0ULL) {
    u128 scaled_num = static_cast<u128>(err_num_hi) << 30;
    if (static_cast<uint64_t>(scaled_num >> 64) < (L_true_lo >> 1)) {
      uint64_t q_up = div_u128_by_u64_exact(scaled_num, L_true_lo, true);
      if (q_up < active_bound_hi) active_bound_hi = q_up;
    }
  }
  const uint64_t total_bound_hi = checked_add_u64(active_bound_hi, tot_res);
  const bool certified = (!budget_exhausted) && (total_bound_hi <= tau_budget_lo);

  out_snap.pages_remaining = unopened_cnt;
  out_snap.certified = certified;
  out_snap.yhat_mid_norm_lo_q30 = yhat_norm_lo;
  out_snap.tau_budget_lo_q30 = tau_budget_lo;
  out_snap.eps_yhat_hi_q30 = eps_yhat_hi;
  out_snap.eps_quant_hi_q30 = eps_quant_reserve_hi_q30;
  out_snap.total_bound_hi_q30 = total_bound_hi;

  if (!certified) {
    std::sort(arena.ranked_pages.begin(), arena.ranked_pages.end(),
              [](const auto& a, const auto& b) {
                return (a.first != b.first) ? (a.first > b.first) : (a.second < b.second);
              });
  } else {
    arena.ranked_pages.clear();
  }
}

inline V60ProgressiveResult certify_with_progressive_reopen_v60(
    const CausalRetentionLayoutV59& layout,
    const std::vector<SignedQ30Iv>& query_x_q30,
    const std::vector<RetainedTokenQ30>& sink_tokens_q30,
    const std::vector<RetainedTokenQ30>& recent_tokens_q30,
    const std::vector<SealedPageSketchV60>& phys_pages,
    const std::vector<uint64_t>& expected_epochs,
    uint64_t eps_quant_reserve_hi_q30,
    const V60EvalConfig& cfg,
    V60ScratchArena& arena) {
  validate_causal_retention_layout_v59(layout);
  require_v60(phys_pages.size() == layout.num_phys_pages &&
                  expected_epochs.size() == layout.num_phys_pages,
              "certify_with_progressive_reopen_v60: page count != layout.num_phys_pages");
  require_v60(sink_tokens_q30.size() == layout.w_sink &&
                  recent_tokens_q30.size() == layout.w_recent,
              "certify_with_progressive_reopen_v60: sink/recent size mismatch");
  for (uint32_t p = 0U; p < layout.num_phys_pages; ++p) {
    require_v60(phys_pages[p].n_tokens == layout.page_size &&
                    phys_pages[p].start_token_idx == layout.w_sink + p * layout.page_size,
                "certify_with_progressive_reopen_v60: non-contiguous page layout");
  }

  const uint32_t d_k = static_cast<uint32_t>(query_x_q30.size());
  const uint32_t d_v = !sink_tokens_q30.empty()
                           ? static_cast<uint32_t>(sink_tokens_q30[0].v_q30.size())
                           : (!recent_tokens_q30.empty()
                                  ? static_cast<uint32_t>(recent_tokens_q30[0].v_q30.size())
                                  : phys_pages[0].d_v);

  arena.reserve_for(layout.total_seq_len, layout.num_phys_pages + 1U);
  arena.active_ret_ptrs.clear();
  for (const auto& t : sink_tokens_q30) arena.active_ret_ptrs.push_back(&t);
  for (const auto& t : recent_tokens_q30) arena.active_ret_ptrs.push_back(&t);
  arena.page_is_open.assign(layout.num_phys_pages, 0U);

  const uint32_t cap_open = std::min(cfg.max_open_pages, layout.num_phys_pages);
  V60ProgressiveResult res;
  res.total_phys_pages = layout.num_phys_pages;

  uint32_t k_cur = 0U;
  while (true) {
    uint64_t unopened_toks = 0ULL;
    for (uint32_t p = 0U; p < layout.num_phys_pages; ++p) {
      if (arena.page_is_open[p] == 0U) unopened_toks += phys_pages[p].n_tokens;
    }
    require_v60(arena.active_ret_ptrs.size() + unopened_toks == layout.total_seq_len,
                "Gate V60 progressive reopen token-conservation invariant violated");

    V60StepSnapshot snap;
    snap.k_open = k_cur;
    const auto tk0 = std::chrono::steady_clock::now();
    eval_v60_avx2_q30_step_and_rank(
        query_x_q30.data(), d_k, d_v, phys_pages.data(), layout.num_phys_pages,
        expected_epochs.data(), eps_quant_reserve_hi_q30, cfg, arena, snap);
    if (k_cur == 0U) {
      res.k0_step_eval_us =
          std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - tk0).count();
    }
    res.step_snapshots.push_back(snap);

    if (snap.certified) {
      res.certified_within_budget = true;
      res.stopping_k_open = k_cur;
      res.unread_phys_pages_skipped = layout.num_phys_pages - k_cur;
      res.final_yhat_midpoint_q30 = snap.yhat_midpoint_q30;
      res.final_yhat_norm_lo_q30 = snap.yhat_mid_norm_lo_q30;
      res.final_tau_budget_lo_q30 = snap.tau_budget_lo_q30;
      res.final_total_bound_hi_q30 = snap.total_bound_hi_q30;
      res.final_eps_quant_hi_q30 = eps_quant_reserve_hi_q30;
      return res;
    }

    if (k_cur >= cap_open || arena.ranked_pages.empty()) {
      res.certified_within_budget = false;
      res.stopping_k_open = k_cur;
      res.unread_phys_pages_skipped = 0U;  // Honest accounting: uncertified head reads full dense KV!
      res.final_yhat_midpoint_q30 = snap.yhat_midpoint_q30;
      res.final_yhat_norm_lo_q30 = snap.yhat_mid_norm_lo_q30;
      res.final_tau_budget_lo_q30 = snap.tau_budget_lo_q30;
      res.final_total_bound_hi_q30 = snap.total_bound_hi_q30;
      res.final_eps_quant_hi_q30 = eps_quant_reserve_hi_q30;
      return res;
    }

    uint32_t next_k = (k_cur < 4U) ? (k_cur + 1U) : std::min(cap_open, k_cur * 2U);
    uint32_t to_open = std::min<uint32_t>(next_k - k_cur, static_cast<uint32_t>(arena.ranked_pages.size()));
    for (uint32_t idx = 0U; idx < to_open; ++idx) {
      uint32_t pid = arena.ranked_pages[idx].second;
      require_v60(arena.page_is_open[pid] == 0U, "Duplicate page reopen rejected fail-closed");
      arena.page_is_open[pid] = 1U;
      res.opened_phys_page_ids.push_back(phys_pages[pid].phys_page_id);
      // Restore FULL-PRECISION cold_tokens_q30 (never quantized INT4/INT8 keys!)
      for (const auto& ct : phys_pages[pid].cold_tokens_q30) {
        arena.active_ret_ptrs.push_back(&ct);
      }
      ++k_cur;
    }
  }
}

// ============================================================================
// 5. Streaming GQA KV-Head Cache V60 + Dual-Baseline Honest CPU Amortization
// ============================================================================
struct GqaStreamingKvHeadCacheV60 {
  uint32_t kv_head_id = 0U;
  uint32_t g_gqa = 1U;
  uint32_t d_k = 64U;
  uint32_t d_v = 64U;
  uint32_t w_sink = 4U;
  uint32_t page_size = 32U;
  uint32_t w_recent_target = 28U;
  SketchModeV60 sketch_mode = SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B;
  uint32_t d_hi_split_override = 32U;
  uint64_t next_epoch_tag = 200ULL;

  std::vector<RetainedTokenQ30> sink_tokens_q30;
  std::vector<SealedPageSketchV60> sealed_pages;
  std::vector<uint64_t> expected_epochs;
  std::vector<RetainedTokenQ30> recent_tokens_q30;

  // Stored KV quantization perturbation tracking (Q4.60 reserve bridged outward to Q30!)
  u128 global_eps_k_hi_q60 = 0U;
  u128 global_eps_v_hi_q60 = 0U;
  u128 global_max_v_tilde_norm_hi_q60 = 0U;
  u128 global_anchor_radius_v_tilde_hi_q60 = 0U;

  uint32_t current_seq_len() const {
    return static_cast<uint32_t>(sink_tokens_q30.size()) +
           static_cast<uint32_t>(sealed_pages.size()) * page_size +
           static_cast<uint32_t>(recent_tokens_q30.size());
  }

  std::vector<int64_t> vmin,vmax;
  uint32_t valid_n=0;
  void extend(const RetainedTokenQ30& t){
    if(!valid_n){vmin.resize(d_v);vmax.resize(d_v);}
    for(uint32_t j=0;j<d_v;j++){
     auto z=t.v_q30[j];
     if(!valid_n||z.lo<vmin[j])vmin[j]=z.lo;
     if(!valid_n||z.hi>vmax[j])vmax[j]=z.hi;
    }
    ++valid_n;
  }
  void recalc(uint64_t max_vn_q30){
    u128 rad_sq = 0U;
    for (uint32_t s = 0U; s < d_v; ++s) {
      int64_t mid = floor_shr_i64(vmin[s] + vmax[s], 1U);
      uint64_t r = std::max(abs_i64_to_u64(vmax[s] - mid), abs_i64_to_u64(mid - vmin[s]));
      rad_sq += static_cast<u128>(r) * static_cast<u128>(r);
    }
    uint64_t rad_q30 = std::min(max_vn_q30, isqrt_u128_up(rad_sq));
    global_anchor_radius_v_tilde_hi_q60 = static_cast<u128>(rad_q30) << 30;
  }

  void refresh_global_value_anchor_radius_q60(){
   valid_n=0;uint64_t mv=0;
   auto scan=[&](const RetainedTokenQ30& t){extend(t);mv=std::max(mv,t.v_norm_hi_q30);};
   for(auto& x:sink_tokens_q30)scan(x);
   for(auto& pg:sealed_pages)for(auto& x:pg.cold_tokens_q30)scan(x);
   for(auto& x:recent_tokens_q30)scan(x);
   global_max_v_tilde_norm_hi_q60=static_cast<u128>(mv)<<30;
   if(valid_n)recalc(mv);else global_anchor_radius_v_tilde_hi_q60=0;
  }
  bool append_streaming_token(
      const RetainedTokenQ30& tok,
      u128 tok_eps_k_hi_q60 = 0U,
      u128 tok_eps_v_hi_q60 = 0U) {
    require_v60(tok.k_q30.size() == d_k && tok.v_q30.size() == d_v,
                "GqaStreamingKvHeadCacheV60::append_streaming_token: dimension mismatch");
    if (tok_eps_k_hi_q60 > global_eps_k_hi_q60) global_eps_k_hi_q60 = tok_eps_k_hi_q60;
    if (tok_eps_v_hi_q60 > global_eps_v_hi_q60) global_eps_v_hi_q60 = tok_eps_v_hi_q60;
    u128 vn60 = static_cast<u128>(tok.v_norm_hi_q30) << 30;
    if (vn60 > global_max_v_tilde_norm_hi_q60) global_max_v_tilde_norm_hi_q60 = vn60;

    if(valid_n!=current_seq_len()){
      refresh_global_value_anchor_radius_q60();
      global_max_v_tilde_norm_hi_q60=std::max(vn60,global_max_v_tilde_norm_hi_q60);
    }
    extend(tok);recalc(static_cast<uint64_t>(global_max_v_tilde_norm_hi_q60>>30));
    RetainedTokenQ30 tok_c = tok;
    if (!tok_c.has_q20_cache) tok_c.populate_q20_cache();
    if (sink_tokens_q30.size() < w_sink) {
      sink_tokens_q30.push_back(std::move(tok_c));
      return false;
    }
    recent_tokens_q30.push_back(std::move(tok_c));
    if (recent_tokens_q30.size() >= static_cast<size_t>(w_recent_target) + page_size) {
      std::vector<SignedQ30Iv> kf, vf;
      kf.reserve(static_cast<size_t>(page_size) * d_k);
      vf.reserve(static_cast<size_t>(page_size) * d_v);
      for (uint32_t i = 0U; i < page_size; ++i) {
        kf.insert(kf.end(), recent_tokens_q30[i].k_q30.begin(), recent_tokens_q30[i].k_q30.end());
        vf.insert(vf.end(), recent_tokens_q30[i].v_q30.begin(), recent_tokens_q30[i].v_q30.end());
      }
      uint32_t new_pid = static_cast<uint32_t>(sealed_pages.size());
      uint32_t st_idx = w_sink + new_pid * page_size;
      uint64_t ep = next_epoch_tag++;
      sealed_pages.push_back(seal_physical_kv_page_v60(
          new_pid, st_idx, page_size, d_k, d_v, kf.data(), vf.data(),
          ep, sketch_mode, d_hi_split_override));
      expected_epochs.push_back(ep);
      recent_tokens_q30.erase(recent_tokens_q30.begin(),
                              recent_tokens_q30.begin() + static_cast<ptrdiff_t>(page_size));
      return true;
    }
    return false;
  }

  V60ProgressiveResult evaluate_gqa_query_head_v60(
      uint32_t gqa_local_q_idx,
      const std::vector<SignedQ30Iv>& query_x_q30,
      const V60EvalConfig& cfg,
      V60ScratchArena& arena) const {
    require_v60(gqa_local_q_idx < g_gqa, "GQA local query head index >= g_gqa");
    require_v60(query_x_q30.size() == d_k, "GQA query dimension mismatch");
    const uint32_t T = current_seq_len();
    CausalRetentionLayoutV59 layout{
        T,
        T - 1U,
        static_cast<uint32_t>(sink_tokens_q30.size()),
        page_size,
        static_cast<uint32_t>(sealed_pages.size()),
        static_cast<uint32_t>(recent_tokens_q30.size())};

    uint64_t eps_quant_q30 = 0ULL;
    if (global_eps_k_hi_q60 > 0U || global_eps_v_hi_q60 > 0U) {
      u128 xn_q30 = static_cast<u128>(vec_l2_norm_hi_q30(query_x_q30.data(), d_k));
      KvQuantPerturbationBoundQ60 qb = certify_kv_quant_reserve_q60(
          global_eps_k_hi_q60,
          global_eps_v_hi_q60,
          (global_anchor_radius_v_tilde_hi_q60 > 0U)
              ? global_anchor_radius_v_tilde_hi_q60
              : global_max_v_tilde_norm_hi_q60,
          global_max_v_tilde_norm_hi_q60,
          xn_q30 << 30);
      u128 res60 = qb.sharp_centered_reserve_hi_q60;
      eps_quant_q30 = static_cast<uint64_t>((res60 + ((static_cast<u128>(1U) << 30) - 1U)) >> 30);
    }

    return certify_with_progressive_reopen_v60(
        layout, query_x_q30, sink_tokens_q30, recent_tokens_q30,
        sealed_pages, expected_epochs, eps_quant_q30, cfg, arena);
  }
};

struct CpuAmortizationVerdictV60 {
  double prep_per_kv_head_us = 0.0;
  double avg_gate_eval_us = 0.0;
  double avg_dense_us = 0.0;
  double certified_fraction = 0.0;
  double break_even_cert_fraction_needed = 0.0;  // gate_us / dense_us
  double avg_charged_eval_us = 0.0;              // gate_us + (1 - p_cert) * dense_us
  double net_saved_per_qhead_step_us = 0.0;      // dense_us - charged_eval_us
  double net_speedup_ratio = 0.0;                // dense_us / charged_eval_us
  double net_saved_per_kv_group_step_us = 0.0;   // g_gqa * net_saved_per_qhead_step_us
  bool amortizes = false;
  double break_even_decode_steps_for_init_prep = -1.0;
};

inline CpuAmortizationVerdictV60 compute_honest_cpu_amortization_v60(
    uint32_t n_q_heads,
    uint32_t n_kv_heads,
    double prep_per_kv_head_us,
    double avg_gate_eval_us,
    double avg_dense_us,
    double certified_fraction) {
  require_v60(n_kv_heads >= 1U && n_q_heads >= n_kv_heads && (n_q_heads % n_kv_heads) == 0U,
              "compute_honest_cpu_amortization_v60: n_q_heads must be multiple of n_kv_heads");
  require_v60(certified_fraction >= 0.0 && certified_fraction <= 1.0 && avg_dense_us > 0.0 && avg_gate_eval_us >= 0.0,
              "compute_honest_cpu_amortization_v60: invalid inputs");
  const uint32_t g_gqa = n_q_heads / n_kv_heads;
  CpuAmortizationVerdictV60 v;
  v.prep_per_kv_head_us = prep_per_kv_head_us;
  v.avg_gate_eval_us = avg_gate_eval_us;
  v.avg_dense_us = avg_dense_us;
  v.certified_fraction = certified_fraction;
  v.break_even_cert_fraction_needed = avg_gate_eval_us / avg_dense_us;
  // Honest accounting: uncertified heads pay FULL gate + dense fallback!
  v.avg_charged_eval_us = avg_gate_eval_us + (1.0 - certified_fraction) * avg_dense_us;
  v.net_saved_per_qhead_step_us = avg_dense_us - v.avg_charged_eval_us;
  v.net_speedup_ratio = avg_dense_us / v.avg_charged_eval_us;
  v.net_saved_per_kv_group_step_us = static_cast<double>(g_gqa) * v.net_saved_per_qhead_step_us;
  if (v.net_saved_per_kv_group_step_us > 1e-9) {
    v.amortizes = true;
    v.break_even_decode_steps_for_init_prep = prep_per_kv_head_us / v.net_saved_per_kv_group_step_us;
  } else {
    v.amortizes = false;
    v.break_even_decode_steps_for_init_prep = -1.0;
  }
  return v;
}

// ============================================================================
// 6. 16 Wave 134 Named Fail-Closed Negative Controls (NC_W134_01..NC_W134_16)
// ============================================================================
struct NegativeControlVerdictV60 {
  std::string id;
  bool rejected_fail_closed = false;
};

inline std::vector<NegativeControlVerdictV60> run_all_16_w134_negative_controls() {
  std::vector<NegativeControlVerdictV60> out;
  out.reserve(16U);

  auto expect_throw = [&](const char* id, auto&& fn) {
    bool caught = false;
    try {
      fn();
    } catch (const V60CertError&) {
      caught = true;
    } catch (const V59CertError&) {
      caught = true;
    } catch (const V58CertError&) {
      caught = true;
    }
    require_v60_str(caught, std::string("Wave 134 negative control failed to throw: ") + id);
    out.push_back({id, true});
  };

  auto expect_cond = [&](const char* id, bool cond) {
    require_v60_str(cond, std::string("Wave 134 negative control failed condition: ") + id);
    out.push_back({id, true});
  };

  // NC_W134_01: _mm256_maddubs_epi16 -128 saturation hazard (128 * 128 + 128 * 128 = 32,768 -> 32,767!)
  // Verify exact arithmetic proof of int16 saturation AND fail-closed rejection of -128 in dot_int8_x_int8_avx2_safe!
  {
    int32_t true_pair_sum = (-128) * (-128) + (-128) * (-128);  // +32,768 > INT16_MAX (32,767)!
    int16_t saturated_i16 = 32767;
    bool caught_neg128 = false;
    try {
      int8_t k_bad[32] = {};
      int8_t x_bad[32] = {};
      k_bad[0] = static_cast<int8_t>(-128);
      k_bad[1] = static_cast<int8_t>(-128);
      x_bad[0] = static_cast<int8_t>(-128);
      x_bad[1] = static_cast<int8_t>(-128);
      (void)dot_int8_x_int8_avx2_safe(k_bad, x_bad, 32U, false);
    } catch (const V60CertError&) {
      caught_neg128 = true;
    }
    // Meanwhile [-127, +127] achieves max pairwise sum 32,258 <= 32,767 with 0 saturation!
    int8_t k_ok[32], x_ok[32];
    for (int i = 0; i < 32; ++i) {
      k_ok[i] = static_cast<int8_t>((i % 2 == 0) ? -127 : 127);
      x_ok[i] = static_cast<int8_t>((i % 2 == 0) ? -127 : 127);
    }
    int32_t d_avx = dot_int8_x_int8_avx2_safe(k_ok, x_ok, 32U, false);
    int32_t d_ref = dot_int8_x_int8_avx2_safe(k_ok, x_ok, 32U, true);
    expect_cond("NC_W134_01_Avx2MaddubsNeg128SaturationTrapRejected",
                (true_pair_sum > saturated_i16) && caught_neg128 && (d_avx == 32 * 127 * 127) && (d_avx == d_ref));
  }

  // NC_W134_02: Omitting query quantization residual Q_{k,max} * eps_{x_tilde} fails enclosure on half-step query!
  {
    // Build a 1-token page where k = (127, 1, 1, ...), so step_qx is set by coord 0 while coords 1..31 sit at half-step!
    std::vector<SignedQ30Iv> kf(64), vf(64, rational_to_q30_iv(1, 1));
    // Token 0: (-127, -1, -1, ..., -1), Token 1: (+127, +1, +1, ..., +1) -> anchor = 0, scale_ch = (1, 1/127, ...)!
    // Wait: use MODE_0 uniform scale so scale_ch = 1.0 on ALL 64 channels, q_1 = (+127, +127, ..., +127) (exact, eps_k = 0!)
    std::vector<SignedQ30Iv> kf2(128), vf2(128, rational_to_q30_iv(1, 1));
    for (uint32_t r = 0U; r < 64U; ++r) {
      kf2[0U * 64U + r] = rational_to_q30_iv(-127, 1);
      kf2[1U * 64U + r] = rational_to_q30_iv(127, 1);
    }
    auto pg = seal_physical_kv_page_v60(
        0U, 0U, 2U, 64U, 64U, kf2.data(), vf2.data(), 1ULL,
        SketchModeV60::MODE_0_V59_UNIFORM_INT8_ISO_64B);
    // Notice keys are EXACT integers (-127 and +127) -> uniform_eps_k_hi_q30 == 0!
    // Choose query x where x[0] = 32767 (sets step_qx = 1.0), and x[1..63] = 0.49 (quantizes to 0 in INT16, losing 63 * 127 * 0.49 = 3,920.49!)
    std::vector<SignedQ30Iv> qx(64);
    qx[0] = rational_to_q30_iv(32767, 1000);
    for (uint32_t r = 1U; r < 64U; ++r) {
      qx[r] = rational_to_q30_iv(49, 100000);  // 0.00049, half of step ~ 0.001!
    }
    V60ScratchArena arena;
    V60EvalConfig cfg;
    cfg.tau_param_lo_q30 = static_cast<uint64_t>(rational_to_q30_iv(1, 10).lo);
    cfg.tau_param_hi_q30 = static_cast<uint64_t>(rational_to_q30_iv(1, 10).hi);
    arena.page_is_open = {0U};
    V60StepSnapshot snap;
    eval_v60_avx2_q30_step_and_rank(qx.data(), 64U, 64U, &pg, 1U, &pg.cache_epoch_tag, 0ULL, cfg, arena, snap);
    double z_true1 = 127.0 * (32.767 + 63.0 * 0.00049);
    double z_mid1 = signed_q30_to_f64_approx(arena.flat_z_mid[1]);
    double z_half = q30_to_f64_approx(arena.pg_meta[0].z_half_hi);
    double omitted_q_err_bound = q30_to_f64_approx(pg.uniform_eps_k_hi_q30) * 33.0;  // 0.0!
    double actual_err = (z_true1 >= z_mid1) ? (z_true1 - z_mid1) : (z_mid1 - z_true1);
    expect_cond("NC_W134_02_OmittedQueryQuantResidualTrapCaught",
                (omitted_q_err_bound < actual_err) && (actual_err <= z_half));
  }

  // NC_W134_03: Bit-for-bit AVX2 == Scalar equivalence across ALL 8 SketchModeV60 modes & partial d_hi!
  {
    std::vector<SignedQ30Iv> kf(32U * 64U), vf(32U * 64U);
    for (uint32_t i = 0U; i < 32U; ++i) {
      for (uint32_t r = 0U; r < 64U; ++r) {
        int64_t num_k = static_cast<int64_t>(((i * 37U + r * 13U) % 29U)) - 14LL;
        int64_t num_v = static_cast<int64_t>(((i * 19U + r * 7U) % 23U)) - 11LL;
        kf[i * 64U + r] = rational_to_q30_iv(num_k, 8);
        vf[i * 64U + r] = rational_to_q30_iv(num_v, 8);
      }
    }
    std::vector<SignedQ30Iv> qx(64U);
    for (uint32_t r = 0U; r < 64U; ++r) {
      qx[r] = rational_to_q30_iv(static_cast<int64_t>((r * 11U) % 17U) - 8LL, 16);
    }
    const SketchModeV60 all_modes[8] = {
        SketchModeV60::MODE_0_V59_UNIFORM_INT8_ISO_64B,
        SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B,
        SketchModeV60::MODE_2_ROPE_BIMODAL_INT8_INT4_48B,
        SketchModeV60::MODE_3_ROPE_NAIVE_HI_INT8_INT4_48B,
        SketchModeV60::MODE_4_PERCHAN_MIDRISER_INT4_32B,
        SketchModeV60::MODE_5_ROPE_NAIVE_HI_INT8_MEAN0_SPLIT,
        SketchModeV60::MODE_6_ROPE_BIMODAL_INT8_MEAN0_SPLIT,
        SketchModeV60::MODE_7_ADAPTIVE_MASK64_INT8_MEAN0_SPLIT,
    };
    bool all_exact = true;
    for (SketchModeV60 m : all_modes) {
      for (uint32_t d_hi : {64U, 48U, 32U, 24U, 16U, 0U}) {
        if (m < SketchModeV60::MODE_5_ROPE_NAIVE_HI_INT8_MEAN0_SPLIT && d_hi != 32U) continue;
        auto pg = seal_physical_kv_page_v60(0U, 0U, 32U, 64U, 64U, kf.data(), vf.data(), 7ULL, m, d_hi);
        V60ScratchArena a1, a2;
        a1.page_is_open = {0U};
        a2.page_is_open = {0U};
        V60EvalConfig c_avx, c_ref;
        c_avx.tau_param_lo_q30 = static_cast<uint64_t>(rational_to_q30_iv(15, 100).lo);
        c_avx.tau_param_hi_q30 = static_cast<uint64_t>(rational_to_q30_iv(15, 100).hi);
        c_ref = c_avx;
        c_ref.force_scalar_simd_ref = true;
        V60StepSnapshot s1, s2;
        eval_v60_avx2_q30_step_and_rank(qx.data(), 64U, 64U, &pg, 1U, &pg.cache_epoch_tag, 0ULL, c_avx, a1, s1);
        eval_v60_avx2_q30_step_and_rank(qx.data(), 64U, 64U, &pg, 1U, &pg.cache_epoch_tag, 0ULL, c_ref, a2, s2);
        if (s1.total_bound_hi_q30 != s2.total_bound_hi_q30 ||
            s1.yhat_midpoint_q30 != s2.yhat_midpoint_q30 ||
            a1.flat_z_mid != a2.flat_z_mid) {
          all_exact = false;
        }
      }
    }
    expect_cond("NC_W134_03_Avx2VsScalarBitwiseEquivalenceAcrossAllModes", all_exact);
  }

  // NC_W134_04: Non-16-byte aligned stride16 rejected fail-closed in page_dots_int8_x_int16_avx2
  expect_throw("NC_W134_04_Non16AlignedSimdStrideRejected", [&]() {
    int8_t k_buf[32] = {};
    int16_t x_buf[32] = {};
    int32_t out_d[1] = {};
    page_dots_int8_x_int16_avx2(k_buf, 1U, 24U, x_buf, out_d, false);
  });

  // NC_W134_05: Odd or rotary-pair-straddling RoPE channel split rejected fail-closed!
  expect_throw("NC_W134_05_RopeRotaryPairStraddlingSplitRejected", [&]() {
    // Pair 0 has channel 0 in mask8, but partner channel 32 left in mask0!
    uint64_t bad_mask8 = 1ULL;  // only channel 0, missing channel 32!
    uint64_t bad_mask0 = ~bad_mask8;
    validate_subspace_masks_v60(
        64U, SketchModeV60::MODE_5_ROPE_NAIVE_HI_INT8_MEAN0_SPLIT, 2U, bad_mask8, 0ULL, bad_mask0);
  });

  // NC_W134_06: Overlapping or incomplete subspace channel masks rejected fail-closed!
  expect_throw("NC_W134_06_SubspaceMaskOverlapOrChannelLossRejected", [&]() {
    uint64_t m8 = 0xFFFFFFFFULL;
    uint64_t m0 = 0xFFFFFFFF00000001ULL;  // overlaps on bit 0!
    validate_subspace_masks_v60(
        64U, SketchModeV60::MODE_7_ADAPTIVE_MASK64_INT8_MEAN0_SPLIT, 32U, m8, 0ULL, m0);
  });

  // NC_W134_07: Ellipsoidal preconditioner zero-variance channel (e_ch == 0) safe without div-by-zero!
  {
    std::vector<SignedQ30Iv> kf(4U * 64U, rational_to_q30_iv(3, 4));  // constant across all 4 tokens!
    std::vector<SignedQ30Iv> vf(4U * 64U, rational_to_q30_iv(1, 2));
    auto pg = seal_physical_kv_page_v60(
        0U, 0U, 4U, 64U, 64U, kf.data(), vf.data(), 9ULL,
        SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B);
    expect_cond("NC_W134_07_EllipsoidalZeroVarianceChannelSafe",
                (pg.gamma_ellipsoid_hi_q30 == 0ULL) && (pg.e_ch_hi_q30[0] == 0ULL));
  }

  // NC_W134_08: Strict mathematical hierarchy witness: Ellipsoidal CS < Isotropic L2 CS on bimodal RoPE!
  {
    // Channels 0, 32 have tiny INT8 error (range +-1); quiet-valley channels 10, 42 have huge range +-64 in 0-bit mean,
    // while query x points ONLY along channels 0, 32 (x_10 = x_42 = 0)!
    std::vector<SignedQ30Iv> kf(4U * 64U, {0LL, 0LL});
    std::vector<SignedQ30Iv> vf(4U * 64U, rational_to_q30_iv(1, 1));
    for (uint32_t i = 0U; i < 4U; ++i) {
      int64_t s = (i % 2U == 0U) ? 1LL : -1LL;
      kf[i * 64U + 0U] = rational_to_q30_iv(s * static_cast<int64_t>(i + 1U), 4);
      kf[i * 64U + 32U] = rational_to_q30_iv(s, 4);
      kf[i * 64U + 10U] = rational_to_q30_iv(s * 64LL, 1);
      kf[i * 64U + 42U] = rational_to_q30_iv(-s * 64LL, 1);
    }
    auto pg = seal_physical_kv_page_v60(
        0U, 0U, 4U, 64U, 64U, kf.data(), vf.data(), 11ULL,
        SketchModeV60::MODE_6_ROPE_BIMODAL_INT8_MEAN0_SPLIT, 16U);  // keeps m=0..3, 28..31 in INT8; m=10 in 0-bit!
    std::vector<SignedQ30Iv> qx(64U, {0LL, 0LL});
    qx[0] = rational_to_q30_iv(1, 1);
    V60ScratchArena a_ell, a_sub;
    a_ell.page_is_open = {0U};
    a_sub.page_is_open = {0U};
    V60EvalConfig c_ell, c_sub;
    c_ell.tau_param_lo_q30 = kOneQ30U;
    c_ell.tau_param_hi_q30 = kOneQ30U;
    c_sub = c_ell;
    c_sub.use_ellipsoidal_cs_bound = false;
    V60StepSnapshot s_ell, s_sub;
    eval_v60_avx2_q30_step_and_rank(qx.data(), 64U, 64U, &pg, 1U, &pg.cache_epoch_tag, 0ULL, c_ell, a_ell, s_ell);
    eval_v60_avx2_q30_step_and_rank(qx.data(), 64U, 64U, &pg, 1U, &pg.cache_epoch_tag, 0ULL, c_sub, a_sub, s_sub);
    uint64_t iso_mono_rad = mul_q30_up(pg.uniform_eps_k_hi_q30, kOneQ30U);
    expect_cond("NC_W134_08_EllipsoidalStrictlyTighterThanMonolithicIsotropicL2",
                (a_ell.pg_meta[0].z_half_hi <= a_sub.pg_meta[0].z_half_hi) &&
                    (a_ell.pg_meta[0].z_half_hi < iso_mono_rad / 100ULL));
  }

  // NC_W134_09: Non-multiple-of-32 packed INT4 channel count rejected fail-closed!
  expect_throw("NC_W134_09_InvalidPackedInt4ChannelBlockSizeRejected", [&]() {
    uint8_t p4[32] = {};
    int16_t qe[32] = {}, qo[32] = {};
    int32_t d[1] = {};
    page_dots_packed_midriser_int4_x_int16_avx2(p4, 1U, 16U, qe, qo, d, false);
  });

  // NC_W134_10: Out-of-range or non-finite float64 coordinate rejected in f64_to_q30_iv_exact!
  expect_throw("NC_W134_10_Q30CoordinateOverflowOrNanRejected", [&]() {
    (void)f64_to_q30_iv_exact(4.0e9);  // >= 2^30 limit!
  });

  // NC_W134_11: Exact boundary verification of isqrt_u128_down / isqrt_u128_up near 2^120!
  {
    u128 k = (static_cast<u128>(1U) << 59) + 1234567U;
    u128 sq = k * k;
    uint64_t d_exact = isqrt_u128_down(sq);
    uint64_t u_exact = isqrt_u128_up(sq);
    uint64_t d_minus = isqrt_u128_down(sq - 1U);
    uint64_t u_minus = isqrt_u128_up(sq - 1U);
    uint64_t d_plus = isqrt_u128_down(sq + 1U);
    uint64_t u_plus = isqrt_u128_up(sq + 1U);
    expect_cond("NC_W134_11_Q30IsqrtExactBoundaryPostconditions",
                (d_exact == static_cast<uint64_t>(k)) && (u_exact == static_cast<uint64_t>(k)) &&
                    (d_minus == static_cast<uint64_t>(k - 1U)) && (u_minus == static_cast<uint64_t>(k)) &&
                    (d_plus == static_cast<uint64_t>(k)) && (u_plus == static_cast<uint64_t>(k + 1U)));
  }

  // NC_W134_12: Q30 fast Leibniz exp(-z) outward enclosure verified against certified Q4.60 across [0, 36.0]!
  {
    bool all_enclosed = true;
    for (uint32_t j = 0U; j <= 1024U; ++j) {
      uint64_t z30 = (static_cast<uint64_t>(j) * kOneQ30U) / 28ULL;  // [0, 36.57]
      Q30Iv e30 = exp_neg_fast_leibniz_q30_iv(z30);
      Q60Iv e60 = exp_neg_q60_iv(static_cast<u128>(z30) << 30);
      u128 lo30_as_60 = static_cast<u128>(e30.lo) << 30;
      u128 hi30_as_60 = static_cast<u128>(e30.hi) << 30;
      if (!(lo30_as_60 <= e60.hi && e60.lo <= hi30_as_60)) {
        all_enclosed = false;
      }
    }
    expect_cond("NC_W134_12_Q30FastLeibnizExpEnclosesCertifiedQ60", all_enclosed);
  }

  // NC_W134_13: Progressive reopening of an INT4-sketched page restores full-precision cold_tokens_q30!
  {
    CausalRetentionLayoutV59 L{34U, 33U, 1U, 32U, 1U, 1U};
    auto make_t30 = [](int64_t k0, int64_t v0) -> RetainedTokenQ30 {
      std::vector<SignedQ30Iv> k(32U, {0LL, 0LL}), v(32U, {0LL, 0LL});
      k[0] = rational_to_q30_iv(k0, 1);
      v[0] = rational_to_q30_iv(v0, 1);
      return {k, v, vec_l2_norm_hi_q30(v.data(), 32U)};
    };
    std::vector<RetainedTokenQ30> sink = {make_t30(0, 1)};
    std::vector<RetainedTokenQ30> rec = {make_t30(0, 1)};
    std::vector<SignedQ30Iv> kf(32U * 32U, {0LL, 0LL}), vf(32U * 32U, {0LL, 0LL});
    for (uint32_t i = 0U; i < 32U; ++i) {
      kf[i * 32U + 0U] = rational_to_q30_iv((i == 0U) ? 8 : -2, 1);
      vf[i * 32U + 0U] = rational_to_q30_iv((i == 0U) ? 40 : 0, 1);
    }
    auto pg = seal_physical_kv_page_v60(
        0U, 1U, 32U, 32U, 32U, kf.data(), vf.data(), 55ULL,
        SketchModeV60::MODE_4_PERCHAN_MIDRISER_INT4_32B);
    std::vector<SignedQ30Iv> qx(32U, {0LL, 0LL});
    qx[0] = rational_to_q30_iv(1, 1);
    V60EvalConfig cfg;
    cfg.tau_param_lo_q30 = static_cast<uint64_t>(rational_to_q30_iv(1, 100).lo);
    cfg.tau_param_hi_q30 = static_cast<uint64_t>(rational_to_q30_iv(1, 100).hi);
    cfg.max_open_pages = 1U;
    V60ScratchArena arena;
    auto r = certify_with_progressive_reopen_v60(L, qx, sink, rec, {pg}, {55ULL}, 0ULL, cfg, arena);
    // Once the single page is reopened (k_open == 1), 0 sketched pages remain -> bound collapses to ~0 (< 1e-6)!
    expect_cond("NC_W134_13_ProgressiveReopenRestoresExactColdTokensNotInt4Sketch",
                (!r.step_snapshots[0].certified) && r.certified_within_budget &&
                    (r.stopping_k_open == 1U) && (q30_to_f64_approx(r.final_total_bound_hi_q30) < 1e-6));
  }

  // NC_W134_14: Stale sealed page cache_epoch_tag across GQA sibling query heads rejected fail-closed!
  expect_throw("NC_W134_14_GqaStaleSketchEpochTagRejected", [&]() {
    GqaStreamingKvHeadCacheV60 cache;
    cache.g_gqa = 3U;
    cache.d_k = 32U;
    cache.d_v = 32U;
    cache.w_sink = 2U;
    cache.page_size = 4U;
    cache.w_recent_target = 2U;
    cache.sketch_mode = SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B;
    std::vector<SignedQ30Iv> z32(32U, rational_to_q30_iv(1, 4));
    RetainedTokenQ30 t{z32, z32, vec_l2_norm_hi_q30(z32.data(), 32U)};
    for (int i = 0; i < 8; ++i) cache.append_streaming_token(t);
    cache.sealed_pages[0].cache_epoch_tag += 999ULL;  // Tamper epoch tag!
    V60EvalConfig cfg;
    cfg.tau_param_lo_q30 = static_cast<uint64_t>(rational_to_q30_iv(1, 10).lo);
    cfg.tau_param_hi_q30 = static_cast<uint64_t>(rational_to_q30_iv(1, 10).hi);
    V60ScratchArena arena;
    (void)cache.evaluate_gqa_query_head_v60(1U, z32, cfg, arena);
  });

  // NC_W134_15: Honest CPU wall-clock amortization rejects false speedup when gate_us >= p_cert * dense_us!
  {
    // gate_us = 4.0 us, dense_us = 20.0 us -> break-even p_cert* = 20.0%. At p_cert = 12.0%, charged = 4 + 0.88*20 = 21.6 > 20!
    auto m_fail = compute_honest_cpu_amortization_v60(9U, 3U, 45.0, 4.0, 20.0, 0.12);
    auto m_pass = compute_honest_cpu_amortization_v60(9U, 3U, 45.0, 4.0, 20.0, 0.35);
    expect_cond("NC_W134_15_HonestCpuAmortizationChargesUncertifiedFullFallback",
                (!m_fail.amortizes) && (m_fail.net_speedup_ratio < 1.0) &&
                    (m_fail.break_even_decode_steps_for_init_prep < 0.0) &&
                    m_pass.amortizes && (m_pass.net_speedup_ratio > 1.0));
  }

  // NC_W134_16: Stored-BF16 quantization reserve strictly nonzero & outward-rounded in Q30!
  {
    GqaStreamingKvHeadCacheV60 cache;
    cache.g_gqa = 3U;
    cache.d_k = 32U;
    cache.d_v = 32U;
    cache.w_sink = 2U;
    cache.page_size = 4U;
    cache.w_recent_target = 2U;
    std::vector<SignedQ30Iv> z32(32U, rational_to_q30_iv(1, 2));
    RetainedTokenQ30 t{z32, z32, vec_l2_norm_hi_q30(z32.data(), 32U)};
    u128 ek60 = static_cast<u128>(rational_to_q60_iv(1, 128).hi);
    u128 ev60 = static_cast<u128>(rational_to_q60_iv(1, 128).hi);
    for (int i = 0; i < 8; ++i) cache.append_streaming_token(t, ek60, ev60);
    cache.refresh_global_value_anchor_radius_q60();
    V60EvalConfig cfg;
    cfg.tau_param_lo_q30 = static_cast<uint64_t>(rational_to_q30_iv(1, 2).lo);
    cfg.tau_param_hi_q30 = static_cast<uint64_t>(rational_to_q30_iv(1, 2).hi);
    V60ScratchArena arena;
    auto res = cache.evaluate_gqa_query_head_v60(0U, z32, cfg, arena);
    expect_cond("NC_W134_16_StoredBf16QuantizationReserveEnforcedInQ30",
                res.final_eps_quant_hi_q30 > 0ULL);
  }

  return out;
}

}  // namespace qforge_w134_v60

#endif  // QFORGE_W134_V60_ZERO_LIBM_AVX2_SIMD_INT8_KEY_GATE_AND_ROPE_SPLIT_HPP_
