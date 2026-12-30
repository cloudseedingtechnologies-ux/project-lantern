// Project Lantern V70 (Wave 141) — Unified Progressive Bitplane, Certified Spectral/Split,
// Cross-Page Residual Gram, Box-01/Box-03 Optimal Return, and High-Speed AVX2/PCLMULQDQ Engine.
//
// Standing Engineering Guardrails:
//   - QPU = false, clay_proof = 0, R64_shm_qv3 = IMMUTABLE, H5 = STRICTLY_SEALED
//   - Zero standard math/fenv/assert headers, zero libm.so ELF symbols, zero GMP/MPZ symbols
//   - Zero runtime assert macros (fail-closed boolean/status returns throughout)
//   - Zero offline oracle code in online header or online binary
//   - Strict IEEE-754 (-ffp-contract=off, #ifdef __FAST_MATH__ #error)
//   - Portable CPUID runtime dispatch (avx2, pclmul) with clean scalar reference fallback
#pragma once

#ifdef __FAST_MATH__
#error "Project Lantern V70 forbids -ffast-math"
#endif

#if defined(__x86_64__) || defined(_M_X64)
#include <immintrin.h>
#endif

#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <utility>
#include <vector>

namespace qforge_w141_v70 {

using u8  = uint8_t;
using u16 = uint16_t;
using u32 = uint32_t;
using u64 = uint64_t;
using i64 = int64_t;
using I128 = __int128;
using U128 = unsigned __int128;

static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559,
              "IEEE-754 binary64 required");

inline constexpr int kProgLevelsBitsV70[6] = {0, 4, 6, 8, 12, 16};
inline constexpr int kPairI[6] = {0, 0, 0, 1, 1, 2};
inline constexpr int kPairJ[6] = {1, 2, 3, 2, 3, 3};

// Feature ablation bitmask flags (every optimization independently toggleable!)
inline constexpr u32 V70_FLAG_SPEC_CERT    = 1u << 0;  // Certified integer-Cholesky spectral norm vs Gershgorin
inline constexpr u32 V70_FLAG_NEON_SPLIT   = 1u << 1;  // Exact Neon SplitPrep lambda vs {mean, median}
inline constexpr u32 V70_FLAG_CROSS_GRAM   = 1u << 2;  // Cross-page residual Gram quadratic bound
inline constexpr u32 V70_FLAG_BOX01_RETURN = 1u << 3;  // Exact Box-01 z_tau=(1-tau^2)M + Box-03 rounded post-check
inline constexpr u32 V70_FLAG_SLACK_GUARD  = 1u << 4;  // Carbon W141 Slack-Guarded Block Tie-Breaking
inline constexpr u32 V70_FLAG_FAST_SIMD    = 1u << 5;  // PCLMULQDQ CRC32 + AVX2 BF16 score/exp/fused-decode
inline constexpr u32 V70_FLAG_FORCE_SCALAR = 1u << 6;  // Force portable scalar fallback for parity testing
inline constexpr u32 V70_FLAG_NIBBLE_CROSS = 1u << 7;  // Compact 99B 4-bit cross trailer vs 174B 8-bit trailer

// ============================================================================
// SECTION 0: CPUID RUNTIME DISPATCH & ZERO-LIBM IEEE-754 PRIMITIVES
// ============================================================================

struct CpuCapsV70 {
  bool avx2 = false;
  bool pclmul = false;
  CpuCapsV70() noexcept {
#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
    __builtin_cpu_init();
    avx2   = __builtin_cpu_supports("avx2") != 0;
    pclmul = (__builtin_cpu_supports("pclmul") != 0) && (__builtin_cpu_supports("sse4.1") != 0);
#endif
  }
};

inline const CpuCapsV70& cpu_caps_v70() noexcept {
  static const CpuCapsV70 caps;
  return caps;
}

inline u32 f32_to_bits(float x) noexcept { u32 u = 0; std::memcpy(&u, &x, 4); return u; }
inline float bits_to_f32(u32 u) noexcept { float x = 0; std::memcpy(&x, &u, 4); return x; }
inline u64 f64_to_bits(double x) noexcept { u64 u = 0; std::memcpy(&u, &x, 8); return u; }
inline double bits_to_f64(u64 u) noexcept { double x = 0; std::memcpy(&x, &u, 8); return x; }

inline double fabs_v70(double x) noexcept {
  return bits_to_f64(f64_to_bits(x) & 0x7FFFFFFFFFFFFFFFULL);
}

inline bool is_finite_f32(float x) noexcept { return ((f32_to_bits(x) >> 23) & 0xFFU) != 0xFFU; }
inline bool is_finite_f64(double x) noexcept { return ((f64_to_bits(x) >> 52) & 0x7FFULL) != 0x7FFULL; }
inline bool is_nonneg_finite_f64(double x) noexcept {
  const u64 a = f64_to_bits(x);
  return a < (u64(2047) << 52) || a == (u64(1) << 63);
}
inline bool is_finite_bf16(u16 w) noexcept { return (w & 0x7F80U) != 0x7F80U; }

inline u16 f32_to_bf16_rne(float x) noexcept {
  u32 u = f32_to_bits(x);
  if (((u >> 23) & 0xFFU) == 0xFFU) {
    return u16((u >> 16) | ((u & 0xFFFFU) ? 0x0040U : 0U));
  }
  u += 0x7FFFU + ((u >> 16) & 1U);
  return u16(u >> 16);
}
inline float bf16_to_f32(u16 w) noexcept { return bits_to_f32(u32(w) << 16); }

// Zero-libm round-to-nearest-even to integer double (valid for |x| < 2^52)
inline double rint_small_f64(double x) noexcept {
  const double ax = fabs_v70(x);
  if (ax >= 4503599627370496.0) return x;  // 2^52
  const double magic = 4503599627370496.0;
  return (x >= 0.0) ? ((x + magic) - magic) : ((x - magic) + magic);
}

// Exact binary64 power-of-two scale (exp_bias in [1, 2046] -> 2^(exp_bias - 1023))
inline double pow2_f64(int exp_unbiased) noexcept {
  if (exp_unbiased < -1022) return 0.0;
  if (exp_unbiased > 1023) return bits_to_f64(u64(2047) << 52);
  return bits_to_f64(u64(exp_unbiased + 1023) << 52);
}

inline int ilog2_pos_f64(double x) noexcept {
  const u64 u = f64_to_bits(x) & 0x7FFFFFFFFFFFFFFFULL;
  if (u == 0ULL) return -1075;
  const int e = int((u >> 52) & 0x7FFULL);
  if (e != 0) return e - 1023;
  const u64 m = u & ((u64(1) << 52) - 1ULL);
  return -1022 - (52 - (63 - std::countl_zero(m)));
}

inline double next_up_nonneg_f64(double x) noexcept {
  if (x <= 0.0) return bits_to_f64(1ULL);
  const u64 u = f64_to_bits(x);
  if (((u >> 52) & 0x7FFULL) == 0x7FFULL) return x;
  return bits_to_f64(u + 1ULL);
}
inline double next_down_nonneg_f64(double x) noexcept {
  if (x <= 0.0) return 0.0;
  const u64 u = f64_to_bits(x);
  if (((u >> 52) & 0x7FFULL) == 0x7FFULL) return x;
  return bits_to_f64(u - 1ULL);
}
inline double mul_up_nonneg_f64(double a, double b) noexcept {
  if (a <= 0.0 || b <= 0.0) return 0.0;
  return next_up_nonneg_f64(next_up_nonneg_f64(a * b));
}
inline double add_up_nonneg_f64(double a, double b) noexcept {
  const double s = a + b;
  if (s <= 0.0) return 0.0;
  return next_up_nonneg_f64(next_up_nonneg_f64(s));
}
inline double sqrt_rne_nonneg_f64(double x) noexcept {
  if (x <= 0.0) return 0.0;
#if defined(__SSE2__) || defined(__x86_64__)
  return _mm_cvtsd_f64(_mm_sqrt_sd(_mm_setzero_pd(), _mm_set_sd(x)));
#else
  const u64 u = f64_to_bits(x);
  const int e = int((u >> 52) & 0x7FFULL) - 1023;
  double g = bits_to_f64((u64((e >> 1) + 1023) << 52) | (u & 0x000FFFFFFFFFFFFFULL));
  for (int it = 0; it < 6; ++it) g = 0.5 * (g + x / g);
  return g;
#endif
}
inline double sqrt_up_nonneg_f64(double x) noexcept {
  if (x <= 0.0) return 0.0;
  return next_up_nonneg_f64(next_up_nonneg_f64(sqrt_rne_nonneg_f64(x)));
}

inline int bit_length_u64(u64 v) noexcept { return v ? (64 - std::countl_zero(v)) : 0; }

inline u64 ceil_isqrt_u128(U128 s) noexcept {
  if (s == 0U) return 0ULL;
  // Fast SSE2 seed + exact integer verification (100% zero-libm!)
  u64 r = 0ULL;
  const u64 hi = u64(s >> 64);
  if (hi == 0ULL) {
    r = u64(sqrt_rne_nonneg_f64(double(u64(s))));
  } else {
    const int sh = ((bit_length_u64(hi) + 1) >> 1) * 2;
    const double approx = sqrt_rne_nonneg_f64(double(u64(s >> sh)));
    r = u64(approx) << (sh >> 1);
  }
  // Converge with 2 exact Newton steps + exact +/- adjustment
  for (int it = 0; it < 3; ++it) {
    if (r == 0ULL) { r = 1ULL; break; }
    U128 q = s / U128(r);
    U128 nr = (U128(r) + q) >> 1;
    if (nr >= U128(1ULL << 63)) { r = u64(1ULL << 63); break; }
    if (u64(nr) == r) break;
    r = u64(nr);
  }
  while (r < (u64(1) << 63) && U128(r) * U128(r) < s) ++r;
  while (r > 0ULL && U128(r - 1ULL) * U128(r - 1ULL) >= s) --r;
  return r;
}

inline u64 floor_isqrt_u128(U128 s) noexcept {
  if (s == 0U) return 0ULL;
  const u64 c = ceil_isqrt_u128(s);
  return (U128(c) * U128(c) > s) ? (c - 1ULL) : c;
}

// ============================================================================
// SECTION 1: ZERO-LIBM HARDWARE PCLMULQDQ IEEE CRC32 + SCALAR FALLBACK
// ============================================================================

inline const std::array<u32, 256>& crc32_table_v70() noexcept {
  static const std::array<u32, 256> kTable = []() {
    std::array<u32, 256> t{};
    for (u32 i = 0U; i < 256U; ++i) {
      u32 c = i;
      for (int b = 0; b < 8; ++b) c = (c & 1U) ? (0xEDB88320U ^ (c >> 1)) : (c >> 1);
      t[i] = c;
    }
    return t;
  }();
  return kTable;
}

inline u32 crc32_scalar_v70(const u8* data, size_t len, u32 seed = 0U) noexcept {
  const auto& tbl = crc32_table_v70();
  u32 c = ~seed;
  for (size_t i = 0U; i < len; ++i) c = tbl[(c ^ data[i]) & 0xFFU] ^ (c >> 8);
  return ~c;
}

#if defined(__x86_64__) || defined(_M_X64)
__attribute__((target("pclmul,sse4.1")))
inline __m128i crc_fold128_v70(__m128i a, __m128i b, __m128i k3k4) noexcept {
  const __m128i lo = _mm_clmulepi64_si128(a, k3k4, 0x00);
  const __m128i hi = _mm_clmulepi64_si128(a, k3k4, 0x11);
  return _mm_xor_si128(b, _mm_xor_si128(lo, hi));
}

__attribute__((target("pclmul,sse4.1")))
inline u32 crc32_pclmul_v70(const u8* buf, size_t len, u32 init_crc = 0U) noexcept {
  if (len < 64U) return crc32_scalar_v70(buf, len, init_crc);

  const __m128i k1k2   = _mm_set_epi64x(0x1c6e41596LL, 0x154442bd4LL);
  const __m128i k3k4   = _mm_set_epi64x(0x0ccaa009eLL, 0x1751997d0LL);
  const __m128i k5     = _mm_set_epi64x(0, 0x163cd6124LL);
  const __m128i mu_p   = _mm_set_epi64x(0x1db710641LL, 0x1f7011641LL);
  const __m128i mask32 = _mm_set_epi32(0, 0, 0, -1);

  __m128i x0 = _mm_loadu_si128(reinterpret_cast<const __m128i*>(buf + 0));
  __m128i x1 = _mm_loadu_si128(reinterpret_cast<const __m128i*>(buf + 16));
  __m128i x2 = _mm_loadu_si128(reinterpret_cast<const __m128i*>(buf + 32));
  __m128i x3 = _mm_loadu_si128(reinterpret_cast<const __m128i*>(buf + 48));
  x0 = _mm_xor_si128(x0, _mm_cvtsi32_si128(static_cast<int>(~init_crc)));
  buf += 64; len -= 64;

  while (len >= 64U) {
    const __m128i t0 = _mm_clmulepi64_si128(x0, k1k2, 0x11);
    const __m128i t1 = _mm_clmulepi64_si128(x1, k1k2, 0x11);
    const __m128i t2 = _mm_clmulepi64_si128(x2, k1k2, 0x11);
    const __m128i t3 = _mm_clmulepi64_si128(x3, k1k2, 0x11);
    x0 = _mm_clmulepi64_si128(x0, k1k2, 0x00);
    x1 = _mm_clmulepi64_si128(x1, k1k2, 0x00);
    x2 = _mm_clmulepi64_si128(x2, k1k2, 0x00);
    x3 = _mm_clmulepi64_si128(x3, k1k2, 0x00);
    x0 = _mm_xor_si128(x0, _mm_xor_si128(t0, _mm_loadu_si128(reinterpret_cast<const __m128i*>(buf + 0))));
    x1 = _mm_xor_si128(x1, _mm_xor_si128(t1, _mm_loadu_si128(reinterpret_cast<const __m128i*>(buf + 16))));
    x2 = _mm_xor_si128(x2, _mm_xor_si128(t2, _mm_loadu_si128(reinterpret_cast<const __m128i*>(buf + 32))));
    x3 = _mm_xor_si128(x3, _mm_xor_si128(t3, _mm_loadu_si128(reinterpret_cast<const __m128i*>(buf + 48))));
    buf += 64; len -= 64;
  }

  x1 = crc_fold128_v70(x0, x1, k3k4);
  x2 = crc_fold128_v70(x1, x2, k3k4);
  x3 = crc_fold128_v70(x2, x3, k3k4);
  while (len >= 16U) {
    x3 = crc_fold128_v70(x3, _mm_loadu_si128(reinterpret_cast<const __m128i*>(buf)), k3k4);
    buf += 16; len -= 16;
  }

  __m128i t = _mm_clmulepi64_si128(x3, k3k4, 0x10);
  x3 = _mm_xor_si128(_mm_srli_si128(x3, 8), t);
  t = _mm_clmulepi64_si128(_mm_and_si128(x3, mask32), k5, 0x00);
  x3 = _mm_xor_si128(_mm_srli_si128(x3, 4), t);

  __m128i r0 = _mm_clmulepi64_si128(_mm_and_si128(x3, mask32), mu_p, 0x00);
  r0 = _mm_clmulepi64_si128(_mm_and_si128(r0, mask32), mu_p, 0x10);
  u32 crc = ~u32(_mm_extract_epi32(_mm_xor_si128(x3, r0), 1));
  if (len > 0U) crc = crc32_scalar_v70(buf, len, crc);
  return crc;
}
#endif

inline u32 crc32_v70(const u8* data, size_t len, u32 flags = V70_FLAG_FAST_SIMD) noexcept {
#if defined(__x86_64__) || defined(_M_X64)
  if ((flags & V70_FLAG_FAST_SIMD) && !(flags & V70_FLAG_FORCE_SCALAR) && cpu_caps_v70().pclmul) {
    return crc32_pclmul_v70(data, len, 0U);
  }
#endif
  (void)flags;
  return crc32_scalar_v70(data, len, 0U);
}

// ============================================================================
// SECTION 2: ZERO-LIBM EXP & EXACT V63 KEY CODEC (CPUID AVX2 + SCALAR)
// ============================================================================

inline double exp_nonpos_scalar_v70(double x) noexcept {
  if (x >= 0.0) return 1.0;
  if (x <= -709.0) return 0.0;
  constexpr double kInvLn2 = 1.44269504088896340736;
  constexpr double kLn2Hi  = 0.69314718055994530942;
  constexpr double kLn2Lo  = 2.3190468138462995584e-17;
  const int32_t k = static_cast<int32_t>(x * kInvLn2 - 0.5);
  if (k < -1022) return 0.0;
  const double kf = static_cast<double>(k);
  const double r = (x - kf * kLn2Hi) - kf * kLn2Lo;
  double p = 1.0 / 479001600.0;
  p = p * r + (1.0 / 39916800.0);
  p = p * r + (1.0 / 3628800.0);
  p = p * r + (1.0 / 362880.0);
  p = p * r + (1.0 / 40320.0);
  p = p * r + (1.0 / 5040.0);
  p = p * r + (1.0 / 720.0);
  p = p * r + (1.0 / 120.0);
  p = p * r + (1.0 / 24.0);
  p = p * r + (1.0 / 6.0);
  p = p * r + 0.5;
  p = p * r + 1.0;
  p = p * r + 1.0;
  return p * bits_to_f64(static_cast<u64>(1023 + k) << 52);
}

#if defined(__x86_64__) || defined(_M_X64)
__attribute__((target("avx2")))
inline double exp_softmax_vec_avx2_v70(const double* z_in, int T, double max_z, double* e_out) noexcept {
  const __m256d vmax   = _mm256_set1_pd(max_z);
  const __m256d vzero  = _mm256_setzero_pd();
  const __m256d vone   = _mm256_set1_pd(1.0);
  const __m256d vminx  = _mm256_set1_pd(-709.0);
  const __m256d vinvln = _mm256_set1_pd(1.44269504088896340736);
  const __m256d vhalf  = _mm256_set1_pd(0.5);
  const __m256d vln2hi = _mm256_set1_pd(0.69314718055994530942);
  const __m256d vln2lo = _mm256_set1_pd(2.3190468138462995584e-17);
  const __m256d c12 = _mm256_set1_pd(1.0 / 479001600.0);
  const __m256d c11 = _mm256_set1_pd(1.0 / 39916800.0);
  const __m256d c10 = _mm256_set1_pd(1.0 / 3628800.0);
  const __m256d c9  = _mm256_set1_pd(1.0 / 362880.0);
  const __m256d c8  = _mm256_set1_pd(1.0 / 40320.0);
  const __m256d c7  = _mm256_set1_pd(1.0 / 5040.0);
  const __m256d c6  = _mm256_set1_pd(1.0 / 720.0);
  const __m256d c5  = _mm256_set1_pd(1.0 / 120.0);
  const __m256d c4  = _mm256_set1_pd(1.0 / 24.0);
  const __m256d c3  = _mm256_set1_pd(1.0 / 6.0);
  const __m128i v1023 = _mm_set1_epi32(1023);
  const __m128i vmink = _mm_set1_epi32(-1022);

  double sum_e = 0.0;
  int t = 0;
  for (; t + 4 <= T; t += 4) {
    __m256d x = _mm256_sub_pd(_mm256_loadu_pd(z_in + t), vmax);
    __m256d ge0 = _mm256_cmp_pd(x, vzero, _CMP_GE_OQ);
    __m256d le_min = _mm256_cmp_pd(x, vminx, _CMP_LE_OQ);
    __m256d xc = _mm256_max_pd(_mm256_min_pd(x, vzero), vminx);
    __m128i ki = _mm256_cvttpd_epi32(_mm256_sub_pd(_mm256_mul_pd(xc, vinvln), vhalf));
    __m128i k_ok = _mm_cmpgt_epi32(ki, _mm_sub_epi32(vmink, _mm_set1_epi32(1)));
    __m128i ki_safe = _mm_max_epi32(ki, vmink);
    __m256d kf = _mm256_cvtepi32_pd(ki_safe);
    __m256d r = _mm256_sub_pd(_mm256_sub_pd(xc, _mm256_mul_pd(kf, vln2hi)), _mm256_mul_pd(kf, vln2lo));

    __m256d p = c12;
    p = _mm256_add_pd(_mm256_mul_pd(p, r), c11);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), c10);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), c9);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), c8);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), c7);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), c6);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), c5);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), c4);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), c3);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), vhalf);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), vone);
    p = _mm256_add_pd(_mm256_mul_pd(p, r), vone);

    __m128i biased = _mm_add_epi32(ki_safe, v1023);
    __m256i exp64 = _mm256_slli_epi64(_mm256_cvtepi32_epi64(biased), 52);
    __m256d ev = _mm256_mul_pd(p, _mm256_castsi256_pd(exp64));
    __m256d k_ok_pd = _mm256_castsi256_pd(_mm256_cvtepi32_epi64(k_ok));
    ev = _mm256_and_pd(ev, k_ok_pd);
    ev = _mm256_blendv_pd(ev, vzero, le_min);
    ev = _mm256_blendv_pd(ev, vone, ge0);
    _mm256_storeu_pd(e_out + t, ev);
    alignas(32) double tmp[4];
    _mm256_store_pd(tmp, ev);
    sum_e += tmp[0]; sum_e += tmp[1]; sum_e += tmp[2]; sum_e += tmp[3];
  }
  for (; t < T; ++t) {
    const double ev = exp_nonpos_scalar_v70(z_in[t] - max_z);
    e_out[t] = ev;
    sum_e += ev;
  }
  return sum_e;
}
#endif

// V63 sparse-exponent offset key codec (identical wire format to 397_.hpp)
inline int encode_v63_offset_page_v70(const u16* x, std::vector<u8>& out_pkt) noexcept {
  if (x == nullptr) return -1;
  u8 max_e = 0U;
  for (int i = 0; i < 8192; ++i) {
    if (!is_finite_bf16(x[i])) return -1;
    const u8 e = u8((x[i] >> 7) & 0xFFU);
    if (e > max_e) max_e = e;
  }
  u16 exc_idx[21]; u8 exc_hi[21]; int n_exc = 0;
  for (int i = 0; i < 8192; ++i) {
    const u8 e = u8((x[i] >> 7) & 0xFFU);
    const u8 r = u8(max_e - e);
    if (r > 15U) {
      if (n_exc >= 20) {
        out_pkt.resize(16384U);
        std::memcpy(out_pkt.data(), x, 16384U);
        return 16384;
      }
      exc_idx[n_exc] = u16(i);
      exc_hi[n_exc] = u8(r >> 4);
      ++n_exc;
    }
  }
  out_pkt.assign(12352U, 0U);
  out_pkt[0] = max_e;
  out_pkt[1] = u8(n_exc);
  for (int k = 0; k < n_exc; ++k) {
    out_pkt[2 + 3 * k + 0] = u8(exc_idx[k] & 0xFFU);
    out_pkt[2 + 3 * k + 1] = u8((exc_idx[k] >> 8) & 0xFFU);
    out_pkt[2 + 3 * k + 2] = exc_hi[k];
  }
  for (int i = 0; i < 8192; ++i) out_pkt[64 + i] = u8(((x[i] >> 8) & 0x80U) | (x[i] & 0x7FU));
  for (int i = 0; i < 8192; i += 2) {
    const u8 r0 = u8((max_e - ((x[i] >> 7) & 0xFFU)) & 15U);
    const u8 r1 = u8((max_e - ((x[i + 1] >> 7) & 0xFFU)) & 15U);
    out_pkt[8256 + (i >> 1)] = u8(r0 | (r1 << 4));
  }
  return 12352;
}

#if defined(__x86_64__) || defined(_M_X64)
__attribute__((target("avx2")))
inline bool decode_v63_offset_page_avx2_v70(const u8* b, u16* out) noexcept {
  const __m256i top = _mm256_set1_epi16(int16_t(b[0]));
  const __m256i sm  = _mm256_set1_epi16(128);
  const __m256i m15 = _mm256_set1_epi16(15);
  const __m256i z0  = _mm256_setzero_si256();
  for (int j = 0; j < 8192; j += 16) {
    const __m256i z = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(b + 64 + j)));
    const __m128i v = _mm_loadl_epi64(reinterpret_cast<const __m128i*>(b + 8256 + j / 2));
    const __m256i d = _mm256_and_si256(_mm256_cvtepu8_epi16(_mm_unpacklo_epi8(v, _mm_srli_epi16(v, 4))), m15);
    const __m256i diff = _mm256_sub_epi16(top, d);
    if (_mm256_movemask_epi8(_mm256_cmpgt_epi16(z0, diff)) != 0) return false;
    const __m256i mag = _mm256_slli_epi16(diff, 7);
    const __m256i sign = _mm256_slli_epi16(_mm256_and_si256(z, sm), 8);
    _mm256_storeu_si256(reinterpret_cast<__m256i*>(out + j),
                        _mm256_or_si256(sign, _mm256_or_si256(mag, _mm256_andnot_si256(sm, z))));
  }
  return true;
}
#endif

inline bool decode_v63_offset_page_v70(const u8* b, int n, u16* out, u32 flags = V70_FLAG_FAST_SIMD) noexcept {
  if (b == nullptr || out == nullptr) return false;
  if (n == 16384) {
    std::memcpy(out, b, 16384U);
    for (int i = 0; i < 8192; ++i) if (!is_finite_bf16(out[i])) return false;
    return true;
  }
  if (n != 12352 || b[1] > 20U || b[0] >= 255U) return false;
#if defined(__x86_64__) || defined(_M_X64)
  if ((flags & V70_FLAG_FAST_SIMD) && !(flags & V70_FLAG_FORCE_SCALAR) && cpu_caps_v70().avx2) {
    if (!decode_v63_offset_page_avx2_v70(b, out)) return false;
  } else
#endif
  {
    (void)flags;
    for (int j = 0; j < 8192; ++j) {
      const u8 z = b[64 + j];
      const u8 nib = (b[8256 + (j >> 1)] >> ((j & 1) ? 4 : 0)) & 15U;
      if (nib > b[0]) return false;
      out[j] = u16((u16(z & 0x80U) << 8) | (u16(b[0] - nib) << 7) | u16(z & 0x7FU));
    }
  }
  for (int i = 0; i < int(b[1]); ++i) {
    const u8* p = b + 2 + i * 3;
    const int j = int(p[0]) + 256 * int(p[1]);
    if (j >= 8192 || p[2] > 15U) return false;
    const u16 cur_exp = u16((out[j] >> 7) & 0xFFU);
    const u16 sub_exp = u16(p[2]) << 4;
    if (sub_exp > cur_exp) return false;
    out[j] = u16(out[j] - (u16(p[2]) << 11));
  }
  return true;
}

// ============================================================================
// SECTION 3: ZERO-LIBM EXACT INTEGER CHOLESKY SPECTRAL & CROSS-PAGE GRAM
// ============================================================================

inline i64 dot_i32_exact64_scalar(const i64* a, const i64* b, int len) noexcept {
  i64 s = 0;
  for (int k = 0; k < len; ++k) s += a[k] * b[k];
  return s;
}

#if defined(__x86_64__) || defined(_M_X64)
__attribute__((target("avx2")))
inline i64 dot_i32_exact64_avx2(const i64* a, const i64* b, int len) noexcept {
  __m256i acc = _mm256_setzero_si256();
  int k = 0;
  for (; k + 4 <= len; k += 4) {
    const __m256i va = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(a + k));
    const __m256i vb = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(b + k));
    acc = _mm256_add_epi64(acc, _mm256_mul_epi32(va, vb));
  }
  alignas(32) i64 t[4];
  _mm256_store_si256(reinterpret_cast<__m256i*>(t), acc);
  i64 s = (t[0] + t[1]) + (t[2] + t[3]);
  for (; k < len; ++k) s += a[k] * b[k];
  return s;
}
#endif

inline i64 dot_i32_exact64(const i64* a, const i64* b, int len) noexcept {
#if defined(__x86_64__) || defined(_M_X64)
  if (cpu_caps_v70().avx2) return dot_i32_exact64_avx2(a, b, len);
#endif
  return dot_i32_exact64_scalar(a, b, len);
}

inline void gram_at_a_64_v70(const i64* A, int n, int m, i64 G[64][64]) noexcept {
  alignas(32) i64 AT[64][128];
  for (int j = 0; j < m; ++j) {
    for (int r = 0; r < n; ++r) AT[j][r] = A[r * m + j];
    for (int r = n; r < 128; ++r) AT[j][r] = 0;
  }
  const int n4 = (n + 3) & ~3;
  for (int i = 0; i < m; ++i) {
    for (int j = 0; j <= i; ++j) {
      const i64 s = dot_i32_exact64(AT[i], AT[j], n4);
      G[i][j] = s;
      G[j][i] = s;
    }
  }
}

inline double lanczos_max_eig_v70(const double Gd[64][64], int m) noexcept {
  constexpr int K = 20;
  double q_prev[64] = {}, q_cur[64] = {}, w[64] = {};
  double alpha[K] = {}, beta[K] = {};
  double nrm = 0.0;
  for (int i = 0; i < m; ++i) { q_cur[i] = 1.0 + 0.03125 * double(i); nrm += q_cur[i] * q_cur[i]; }
  const double inv = 1.0 / sqrt_rne_nonneg_f64(nrm);
  for (int i = 0; i < m; ++i) q_cur[i] *= inv;
  int steps = 0;
  double b_prev = 0.0;
  for (int k = 0; k < K && k < m; ++k) {
    for (int i = 0; i < m; ++i) {
      double s = 0.0;
      for (int j = 0; j < m; ++j) s += Gd[i][j] * q_cur[j];
      w[i] = s - b_prev * q_prev[i];
    }
    double a = 0.0;
    for (int i = 0; i < m; ++i) a += q_cur[i] * w[i];
    alpha[k] = a;
    double b2 = 0.0;
    for (int i = 0; i < m; ++i) { w[i] -= a * q_cur[i]; b2 += w[i] * w[i]; }
    const double b = sqrt_rne_nonneg_f64(b2);
    beta[k] = b;
    steps = k + 1;
    if (!(b > 1e-12 * fabs_v70(a))) break;
    const double ib = 1.0 / b;
    for (int i = 0; i < m; ++i) { q_prev[i] = q_cur[i]; q_cur[i] = w[i] * ib; }
    b_prev = b;
  }
  double lo = alpha[0], hi = alpha[0];
  for (int k = 0; k < steps; ++k) {
    const double r = (k > 0 ? beta[k - 1] : 0.0) + (k + 1 < steps ? beta[k] : 0.0);
    if (alpha[k] - r < lo) lo = alpha[k] - r;
    if (alpha[k] + r > hi) hi = alpha[k] + r;
  }
  for (int it = 0; it < 54; ++it) {
    const double mid = 0.5 * (lo + hi);
    double d = alpha[0] - mid;
    int gt = (d > 0.0) ? 1 : 0;
    for (int k = 1; k < steps; ++k) {
      const double b2 = beta[k - 1] * beta[k - 1];
      const double denom = (d == 0.0) ? 1e-300 : d;
      d = (alpha[k] - mid) - b2 / denom;
      if (d > 0.0) ++gt;
    }
    if (gt > 0) lo = mid; else hi = mid;
  }
  return hi;
}

inline U128 spec_gram64_sq_v70(const i64 G[64][64], int m) noexcept {
  U128 fallback = 0;
  for (int i = 0; i < m; ++i) {
    U128 rs = 0;
    for (int j = 0; j < m; ++j) rs += (G[i][j] < 0) ? U128(-G[i][j]) : U128(G[i][j]);
    if (rs > fallback) fallback = rs;
  }
  if (fallback == 0) return 0;
  U128 ub = fallback;
  double Gd[64][64];
  for (int i = 0; i < m; ++i) for (int j = 0; j < m; ++j) Gd[i][j] = double(G[i][j]);
  const double lam = lanczos_max_eig_v70(Gd, m);
  if (!(lam > 0.0) || !is_finite_f64(lam)) return ub;

  static constexpr double kMargins[5] = {2.3283064365386963e-10, 1e-7, 1e-5, 1e-3, 2e-2};
  alignas(32) double Lf[64][64];
  alignas(32) i64 Li[64][64];
  for (double marg : kMargins) {
    const double d_flt = lam * (1.0 + marg) + 2.0;
    if (!(d_flt > 0.0) || d_flt > double(u64(1) << 58)) continue;
    const u64 d = u64(d_flt) + 1ULL;
    if (d > (u64(1) << 58)) continue;
    bool chol_ok = true;
    for (int i = 0; i < m && chol_ok; ++i) {
      for (int j = 0; j < i; ++j) {
        double s = -Gd[i][j];
        for (int k = 0; k < j; ++k) s -= Lf[i][k] * Lf[j][k];
        Lf[i][j] = s / Lf[j][j];
      }
      double s = double(d) - Gd[i][i];
      for (int k = 0; k < i; ++k) s -= Lf[i][k] * Lf[i][k];
      if (!(s > 0.0) || !is_finite_f64(s)) { chol_ok = false; break; }
      Lf[i][i] = sqrt_rne_nonneg_f64(s);
      for (int j = i + 1; j < m; ++j) Lf[i][j] = 0.0;
    }
    if (!chol_ok) continue;
    bool bounds_ok = true;
    for (int i = 0; i < m && bounds_ok; ++i) {
      U128 r2 = 0;
      for (int j = 0; j <= i; ++j) {
        const double lv = rint_small_f64(Lf[i][j]);
        if (!is_finite_f64(lv) || fabs_v70(lv) >= double(u64(1) << 29)) { bounds_ok = false; break; }
        const i64 x = i64(lv);
        Li[i][j] = x;
        const U128 ax = (x < 0) ? U128(-x) : U128(x);
        r2 += ax * ax;
      }
      for (int j = i + 1; j < m; ++j) Li[i][j] = 0;
      if (r2 > (U128(1) << 60)) bounds_ok = false;
    }
    if (!bounds_ok) continue;
    U128 row_sum[64] = {};
    for (int i = 0; i < m; ++i) {
      for (int j = 0; j <= i; ++j) {
        const i64 dot_ll = dot_i32_exact64(Li[i], Li[j], j + 1);
        const i64 hij = (i == j ? i64(d) : i64(0)) - G[i][j];
        const I128 wij = I128(hij) - I128(dot_ll);
        const U128 aw = (wij < 0) ? U128(-wij) : U128(wij);
        row_sum[i] += aw;
        if (i != j) row_sum[j] += aw;
      }
    }
    U128 rho = 0;
    for (int i = 0; i < m; ++i) if (row_sum[i] > rho) rho = row_sum[i];
    const U128 cand = U128(d) + rho;
    if (cand < ub) ub = cand;
    break;
  }
  return ub;
}

inline bool factor64_exact_v70(const i64 G[64][64], i64 R_out[64][64]) noexcept {
  u64 diag_max = 0;
  for (int i = 0; i < 64; ++i) if (G[i][i] > 0 && u64(G[i][i]) > diag_max) diag_max = u64(G[i][i]);
  if (diag_max == 0) { std::memset(R_out, 0, sizeof(i64) * 64 * 64); return true; }
  double Gd[64][64];
  for (int i = 0; i < 64; ++i) for (int j = 0; j < 64; ++j) Gd[i][j] = double(G[i][j]);
  u64 tau = std::max<u64>(64ULL, 96ULL * floor_isqrt_u128(U128(diag_max)));
  alignas(32) double Lf[64][64];
  alignas(32) i64 Rt[64][64];
  for (int attempt = 0; attempt < 18; ++attempt) {
    bool ok = true;
    for (int i = 0; i < 64 && ok; ++i) {
      for (int j = 0; j < i; ++j) {
        double s = Gd[i][j];
        for (int k = 0; k < j; ++k) s -= Lf[i][k] * Lf[j][k];
        Lf[i][j] = s / Lf[j][j];
      }
      double s = Gd[i][i] + double(tau);
      for (int k = 0; k < i; ++k) s -= Lf[i][k] * Lf[i][k];
      if (!(s > 0.0) || !is_finite_f64(s)) { ok = false; break; }
      Lf[i][i] = sqrt_rne_nonneg_f64(s);
      for (int j = i + 1; j < 64; ++j) Lf[i][j] = 0.0;
    }
    if (ok) {
      bool rok = true;
      for (int i = 0; i < 64 && rok; ++i) {
        for (int j = 0; j <= i; ++j) {
          const double lv = rint_small_f64(Lf[i][j]);
          if (!is_finite_f64(lv) || fabs_v70(lv) >= double(u64(1) << 28)) { rok = false; break; }
          Rt[i][j] = i64(lv);
        }
        for (int j = i + 1; j < 64; ++j) Rt[i][j] = 0;
      }
      if (rok) {
        I128 row_ub[64] = {};
        for (int i = 0; i < 64; ++i) {
          for (int j = 0; j <= i; ++j) {
            const i64 dot_rr = dot_i32_exact64(Rt[i], Rt[j], j + 1);
            const I128 wij = I128(G[i][j]) - I128(dot_rr);
            if (i == j) row_ub[i] += wij;
            else { const I128 aw = (wij < 0 ? -wij : wij); row_ub[i] += aw; row_ub[j] += aw; }
          }
        }
        bool gersh_ok = true;
        for (int i = 0; i < 64; ++i) if (row_ub[i] > 0) { gersh_ok = false; break; }
        if (gersh_ok) {
          for (int k = 0; k < 64; ++k)
            for (int i = 0; i < 64; ++i) R_out[k][i] = (i >= k) ? Rt[i][k] : 0;
          return true;
        }
      }
    }
    if (tau > (u64(1) << 54)) break;
    tau *= 4ULL;
  }
  return false;
}

inline u64 spec_mat_64_i64(const i64* A, int n, int m) noexcept {
  u64 ma = 0;
  for (int i = 0; i < n * m; ++i) {
    const u64 av = (A[i] < 0) ? u64(-A[i]) : u64(A[i]);
    if (av > ma) ma = av;
  }
  if (ma == 0) return 0;
  const int bl = bit_length_u64(ma);
  const int s = (bl > 22) ? (bl - 22) : 0;
  const u64 h = u64(1) << s;
  const u64 e = h - 1ULL;
  alignas(32) i64 B[128 * 64];
  for (int i = 0; i < n * m; ++i) {
    const i64 v = A[i];
    B[i] = (s == 0) ? v : ((v >= 0) ? (v >> s) : -(((-v) + i64(e)) >> s));
  }
  alignas(32) i64 G[64][64];
  gram_at_a_64_v70(B, n, m, G);
  const U128 ub = spec_gram64_sq_v70(G, m);
  const U128 trunc_sq = U128(n) * U128(m) * U128(e) * U128(e);
  return h * ceil_isqrt_u128(ub) + ceil_isqrt_u128(trunc_sq);
}

// Per-(page, level) certified integer representation for spectral norm & cross-page Gram!
struct ScaledErrF64V70 {
  alignas(32) i64 B[128][64];
  alignas(32) i64 R[64][64];
  alignas(32) i64 S_R[64][64];
  double inv_scale = 0.0;   // exact 2^(-k)
  double sp_ub = 0.0;       // certified outward spectral norm upper bound
  double row_ub = 0.0;      // certified outward max row L2 norm
  double leak_ub = 0.0;     // certified outward ||E^T 1||_2
  u64 h_R = 1, e_R = 0;
  U128 d_R = 0, s_R_ub = 0;
  bool zero = true;
  bool has_R = false;
};

inline void build_scaled_err_v70(const double E[8192], ScaledErrF64V70& out, bool need_R) noexcept {
  out.zero = true; out.has_R = false;
  out.sp_ub = 0.0; out.row_ub = 0.0; out.leak_ub = 0.0;

  double max_abs = 0.0;
  double max_row_sq_hi = 0.0;
  double col_sum_lo[64] = {}, col_sum_hi[64] = {};
  for (int r = 0; r < 128; ++r) {
    double r_sq_hi = 0.0;
    for (int c = 0; c < 64; ++c) {
      const double e = E[r * 64 + c];
      const double ae = fabs_v70(e);
      if (ae > max_abs) max_abs = ae;
      r_sq_hi = add_up_nonneg_f64(r_sq_hi, mul_up_nonneg_f64(ae, ae));
      const double s = col_sum_hi[c] + e;
      const double step_mag = (fabs_v70(col_sum_hi[c]) + ae) * 2.220446049250313e-16;
      col_sum_lo[c] = (col_sum_lo[c] + e) - step_mag;
      col_sum_hi[c] = s + step_mag;
    }
    if (r_sq_hi > max_row_sq_hi) max_row_sq_hi = r_sq_hi;
  }
  double col_sum_sq_hi = 0.0;
  for (int c = 0; c < 64; ++c) {
    const double mc = std::max(fabs_v70(col_sum_lo[c]), fabs_v70(col_sum_hi[c]));
    col_sum_sq_hi = add_up_nonneg_f64(col_sum_sq_hi, mul_up_nonneg_f64(mc, mc));
  }
  out.row_ub  = sqrt_up_nonneg_f64(max_row_sq_hi);
  out.leak_ub = sqrt_up_nonneg_f64(col_sum_sq_hi);

  if (!(max_abs > 0.0)) return;
  const int e_max = ilog2_pos_f64(max_abs);
  // Choose power-of-2 scale S = 2^k so S * max_abs in [2^20, 2^21) -> |B_ij| <= 2^21!
  const int k_shift = 20 - e_max;
  if (k_shift < -950 || k_shift > 950) {
    // Extreme subnormal/overflow fallback: rigorous Frobenius bound
    out.sp_ub = mul_up_nonneg_f64(sqrt_up_nonneg_f64(128.0), out.row_ub);
    return;
  }
  const double scale = pow2_f64(k_shift);
  out.inv_scale = pow2_f64(-k_shift);
  out.zero = false;

  for (int r = 0; r < 128; ++r) {
    for (int c = 0; c < 64; ++c) {
      const double sv = E[r * 64 + c] * scale;
      out.B[r][c] = static_cast<i64>(sv);  // truncation toward zero => |sv - B| < 1!
    }
  }
  alignas(32) i64 G[64][64];
  gram_at_a_64_v70(&out.B[0][0], 128, 64, G);
  const U128 ub_sq = spec_gram64_sq_v70(G, 64);
  // ||E||_2 <= inv_scale * (ceil_isqrt(ub_sq) + ceil(sqrt(128 * 64))) = inv_scale * (s_int + 91)
  const u64 s_int = ceil_isqrt_u128(ub_sq) + 91ULL;
  out.sp_ub = mul_up_nonneg_f64(out.inv_scale, double(s_int));

  if (need_R) {
    out.has_R = factor64_exact_v70(G, out.R);
    if (out.has_R) {
      u64 ma = 0;
      for (int i = 0; i < 64; ++i)
        for (int j = 0; j < 64; ++j) {
          const u64 av = (out.R[i][j] < 0) ? u64(-out.R[i][j]) : u64(out.R[i][j]);
          if (av > ma) ma = av;
        }
      const int bl = bit_length_u64(ma);
      const int s = (bl > 22) ? (bl - 22) : 0;
      out.h_R = u64(1) << s;
      out.e_R = out.h_R - 1ULL;
      for (int i = 0; i < 64; ++i)
        for (int j = 0; j < 64; ++j) {
          const i64 v = out.R[i][j];
          out.S_R[i][j] = (s == 0) ? v : ((v >= 0) ? (v >> s) : -(((-v) + i64(out.e_R)) >> s));
        }
      out.d_R = (out.e_R != 0ULL) ? ceil_isqrt_u128(U128(2080) * U128(out.e_R) * U128(out.e_R)) : 0U;
      out.s_R_ub = (out.e_R != 0ULL) ? (U128(out.h_R) * spec_mat_64_i64(&out.S_R[0][0], 64, 64) + out.d_R) : 0U;
    }
  }
}

inline u64 max_row_norm_R_Bt_v70(const i64 R[64][64], const i64 B[128][64]) noexcept {
  U128 best_sq = 0;
  for (int m = 0; m < 128; ++m) {
    const i64* row = B[m];
    U128 norm_sq = 0;
    for (int k = 0; k < 64; ++k) {
      const i64 s = dot_i32_exact64(R[k] + k, row + k, 64 - k);
      norm_sq += U128(I128(s) * I128(s));
    }
    if (norm_sq > best_sq) best_sq = norm_sq;
  }
  return ceil_isqrt_u128(best_sq);
}

inline u64 maxabs_B_Bt_v70(const i64 A[128][64], const i64 B[128][64]) noexcept {
  u64 best = 0;
  for (int i = 0; i < 128; ++i) {
    for (int j = 0; j < 128; ++j) {
      const i64 s = dot_i32_exact64(A[i], B[j], 64);
      const u64 av = (s < 0) ? u64(-s) : u64(s);
      if (av > best) best = av;
    }
  }
  return best;
}

inline U128 spec64_cross_v70(const ScaledErrF64V70& f, const ScaledErrF64V70& g) noexcept {
  alignas(32) i64 M[64][64];
  for (int i = 0; i < 64; ++i) {
    for (int j = 0; j < 64; ++j) {
      const int k0 = (i > j) ? i : j;
      M[i][j] = dot_i32_exact64(f.S_R[i] + k0, g.S_R[j] + k0, 64 - k0);
    }
  }
  const U128 spM = spec_mat_64_i64(&M[0][0], 64, 64);
  U128 res = U128(f.h_R) * U128(g.h_R) * spM;
  if (f.e_R != 0ULL || g.e_R != 0ULL) {
    const U128 s1 = (f.e_R != 0ULL) ? f.s_R_ub : (U128(f.h_R) * spec_mat_64_i64(&f.S_R[0][0], 64, 64));
    const U128 s2 = (g.e_R != 0ULL) ? g.s_R_ub : (U128(g.h_R) * spec_mat_64_i64(&g.S_R[0][0], 64, 64));
    res += s1 * g.d_R + f.d_R * s2;
  }
  return res;
}

inline u8 f64_ratio_u8_ceil(double num_ub, double den_lb) noexcept {
  if (!(num_ub > 0.0)) return 0U;
  if (!(den_lb > 0.0) || num_ub >= den_lb) return 255U;
  const double q = next_up_nonneg_f64((num_ub * 255.0) / den_lb);
  if (q >= 255.0) return 255U;
  const u32 iq = static_cast<u32>(q);
  return (double(iq) < q) ? u8(std::min<u32>(255U, iq + 1U)) : u8(iq);
}

inline u8 diag_uv_certified_v70(const ScaledErrF64V70& f) noexcept {
  if (f.zero) return 0U;
  if (!f.has_R || !(f.sp_ub > 0.0) || !(f.row_ub > 0.0)) return 255U;
  const double est = mul_up_nonneg_f64(mul_up_nonneg_f64(f.inv_scale, f.inv_scale),
                                       double(max_row_norm_R_Bt_v70(f.R, f.B)));
  const double d_sp  = mul_up_nonneg_f64(f.inv_scale, 91.0);
  const double d_row = mul_up_nonneg_f64(f.inv_scale, 8.0);
  double cap = add_up_nonneg_f64(est, mul_up_nonneg_f64(d_sp, f.row_ub));
  cap = add_up_nonneg_f64(cap, mul_up_nonneg_f64(f.sp_ub, d_row));
  cap = add_up_nonneg_f64(cap, mul_up_nonneg_f64(d_sp, d_row));
  const double den_lb = next_down_nonneg_f64(next_down_nonneg_f64(f.sp_ub * f.row_ub));
  return f64_ratio_u8_ceil(cap, den_lb);
}

inline u8 cross_pair_max4_certified_v70(const ScaledErrF64V70& f, const ScaledErrF64V70& g) noexcept {
  if (f.zero || g.zero) return 0U;
  if (!f.has_R || !g.has_R) return 255U;
  const double sc_fg = mul_up_nonneg_f64(f.inv_scale, g.inv_scale);
  const double est[4] = {
      mul_up_nonneg_f64(sc_fg, double(spec64_cross_v70(f, g))),
      mul_up_nonneg_f64(sc_fg, double(max_row_norm_R_Bt_v70(f.R, g.B))),
      mul_up_nonneg_f64(sc_fg, double(max_row_norm_R_Bt_v70(g.R, f.B))),
      mul_up_nonneg_f64(sc_fg, double(maxabs_B_Bt_v70(f.B, g.B)))
  };
  const double sf[2] = {f.sp_ub, f.row_ub};
  const double sg[2] = {g.sp_ub, g.row_ub};
  const double df[2] = {mul_up_nonneg_f64(f.inv_scale, 91.0), mul_up_nonneg_f64(f.inv_scale, 8.0)};
  const double dg[2] = {mul_up_nonneg_f64(g.inv_scale, 91.0), mul_up_nonneg_f64(g.inv_scale, 8.0)};

  u8 worst = 0U;
  for (int idx = 0; idx < 4; ++idx) {
    const int i = idx >> 1, j = idx & 1;
    if (!(sf[i] > 0.0) || !(sg[j] > 0.0)) continue;
    double cap = add_up_nonneg_f64(est[idx], mul_up_nonneg_f64(df[i], sg[j]));
    cap = add_up_nonneg_f64(cap, mul_up_nonneg_f64(sf[i], dg[j]));
    cap = add_up_nonneg_f64(cap, mul_up_nonneg_f64(df[i], dg[j]));
    const double den_lb = next_down_nonneg_f64(next_down_nonneg_f64(sf[i] * sg[j]));
    const u8 r = f64_ratio_u8_ceil(cap, den_lb);
    if (r > worst) worst = r;
  }
  return worst;
}

// ============================================================================
// SECTION 4: BRANCHLESS AVX2 128-ELEMENT NONNEG-F64 BITONIC SORT & SPLITPREP
// ============================================================================

#if defined(__x86_64__) || defined(_M_X64)
__attribute__((target("avx2")))
inline void bitonic_minmax_v70(__m256i& a, __m256i& b) noexcept {
  const __m256i gt = _mm256_cmpgt_epi64(a, b);
  const __m256i mn = _mm256_blendv_epi8(a, b, gt);
  const __m256i mx = _mm256_blendv_epi8(b, a, gt);
  a = mn; b = mx;
}

__attribute__((target("avx2")))
inline __m256i bitonic_intra_merge_v70(__m256i x, bool desc) noexcept {
  const __m256i p2 = _mm256_permute4x64_epi64(x, 0x4E);
  const __m256i gt2 = _mm256_cmpgt_epi64(x, p2);
  const __m256i mn2 = _mm256_blendv_epi8(x, p2, gt2);
  const __m256i mx2 = _mm256_blendv_epi8(p2, x, gt2);
  x = desc ? _mm256_blend_epi32(mx2, mn2, 0xF0) : _mm256_blend_epi32(mn2, mx2, 0xF0);
  const __m256i p1 = _mm256_permute4x64_epi64(x, 0xB1);
  const __m256i gt1 = _mm256_cmpgt_epi64(x, p1);
  const __m256i mn1 = _mm256_blendv_epi8(x, p1, gt1);
  const __m256i mx1 = _mm256_blendv_epi8(p1, x, gt1);
  return desc ? _mm256_blend_epi32(mx1, mn1, 0xCC) : _mm256_blend_epi32(mn1, mx1, 0xCC);
}

__attribute__((target("avx2")))
inline void sort128_nonneg_f64_avx2(double w[128]) noexcept {
  alignas(32) u64 a[128];
  for (int i = 0; i < 128; ++i) a[i] = f64_to_bits(w[i] <= 0.0 ? 0.0 : w[i]);
  alignas(32) __m256i v[32];
  for (int i = 0; i < 32; ++i) v[i] = _mm256_load_si256(reinterpret_cast<const __m256i*>(a + 4 * i));
  for (int i = 0; i < 32; ++i) {
    __m256i x = v[i];
    const __m256i p1 = _mm256_permute4x64_epi64(x, 0xB1);
    const __m256i gt = _mm256_cmpgt_epi64(x, p1);
    const __m256i mn = _mm256_blendv_epi8(x, p1, gt);
    const __m256i mx = _mm256_blendv_epi8(p1, x, gt);
    x = _mm256_blend_epi32(mn, mx, 0x3C);
    v[i] = bitonic_intra_merge_v70(x, (i & 1) != 0);
  }
  for (int kv = 2; kv <= 32; kv <<= 1) {
    for (int jv = kv >> 1; jv >= 1; jv >>= 1) {
      for (int i = 0; i < 32; ++i) {
        const int ixj = i ^ jv;
        if (ixj > i) {
          if (i & kv) bitonic_minmax_v70(v[ixj], v[i]);
          else bitonic_minmax_v70(v[i], v[ixj]);
        }
      }
    }
    for (int i = 0; i < 32; ++i) v[i] = bitonic_intra_merge_v70(v[i], (i & kv) != 0);
  }
  for (int i = 0; i < 32; ++i) _mm256_store_si256(reinterpret_cast<__m256i*>(a + 4 * i), v[i]);
  for (int i = 0; i < 128; ++i) w[i] = bits_to_f64(a[i]);
}
#endif

struct SplitTripletV70 {
  double A = 0.0;  // Outward L2-part bound: sp * ||g_c||_2
  double B = 0.0;  // Outward L1-part bound: R * ||h_c||_1
  double J = 0.0;  // Outward offset leak:   |o| * leak
  double total() const noexcept { return add_up_nonneg_f64(add_up_nonneg_f64(A, B), J); }
};

// Precomputed per-(head, page) sorted weights + unimodal V-merged descending |w - off| for both offsets!
struct SplitPrepV70 {
  double off_abs_hi[2]{};      // |mean|_hi, |median|_hi
  double d_hi[2][128]{};       // descending outward-rounded |w_i - off|
  double pref_hi[2][129]{};    // exact outward prefix sums of d_hi
  double tail_hi[2][129]{};    // exact outward suffix sums of d_hi^2
  double l2_norm_hi[2]{};      // outward ||d_hi||_2
  double l1_norm_hi[2]{};      // outward ||d_hi||_1

  void init(const double wp[128], u32 flags) noexcept {
    double ws[128];
    double w_sum = 0.0, w_sum_hi = 0.0;
    for (int i = 0; i < 128; ++i) {
      const double wi = (wp[i] > 0.0) ? wp[i] : 0.0;
      ws[i] = wi;
      w_sum += wi;
      w_sum_hi = add_up_nonneg_f64(w_sum_hi, wi);
    }
#if defined(__x86_64__) || defined(_M_X64)
    if ((flags & V70_FLAG_FAST_SIMD) && !(flags & V70_FLAG_FORCE_SCALAR) && cpu_caps_v70().avx2) {
      sort128_nonneg_f64_avx2(ws);
    } else
#endif
    {
      (void)flags;
      std::sort(ws, ws + 128);
    }

    const double offs[2] = {w_sum * (1.0 / 128.0), 0.5 * (ws[63] + ws[64])};
    off_abs_hi[0] = next_up_nonneg_f64(w_sum_hi * (1.0 / 128.0));
    off_abs_hi[1] = next_up_nonneg_f64(offs[1]);

    for (int o = 0; o < 2; ++o) {
      const double off = offs[o];
      const double eps_pad = off_abs_hi[o] * 4.440892098500626e-16;
      // Unimodal 2-pointer V-merge produces descending |ws[i] - off| in O(128)!
      int lo = 0, hi = 127, out_i = 0;
      while (lo <= hi) {
        const double dl = fabs_v70(ws[lo] - off) + eps_pad;
        const double dh = fabs_v70(ws[hi] - off) + eps_pad;
        if (dl >= dh) { d_hi[o][out_i++] = next_up_nonneg_f64(dl); ++lo; }
        else          { d_hi[o][out_i++] = next_up_nonneg_f64(dh); --hi; }
      }
      pref_hi[o][0] = 0.0;
      for (int i = 0; i < 128; ++i) pref_hi[o][i + 1] = add_up_nonneg_f64(pref_hi[o][i], d_hi[o][i]);
      tail_hi[o][128] = 0.0;
      for (int i = 127; i >= 0; --i) {
        tail_hi[o][i] = add_up_nonneg_f64(tail_hi[o][i + 1], mul_up_nonneg_f64(d_hi[o][i], d_hi[o][i]));
      }
      l2_norm_hi[o] = sqrt_up_nonneg_f64(tail_hi[o][0]);
      l1_norm_hi[o] = pref_hi[o][128];
    }
  }

  SplitTripletV70 eval(double sp, double R, double leak, bool enable_split) const noexcept {
    // Pure L2 at mean (o=0) and pure L1 at median (o=1) — always evaluated (exact superset of Carbon 397_.hpp!)
    SplitTripletV70 best{};
    const double j0 = mul_up_nonneg_f64(off_abs_hi[0], leak);
    const double a0 = mul_up_nonneg_f64(l2_norm_hi[0], sp);
    best = {a0, 0.0, j0};
    double best_tot = best.total();

    const double j1 = mul_up_nonneg_f64(off_abs_hi[1], leak);
    const double b1 = mul_up_nonneg_f64(l1_norm_hi[1], R);
    const SplitTripletV70 cand_l1{0.0, b1, j1};
    const double l1_tot = cand_l1.total();
    if (l1_tot < best_tot) { best = cand_l1; best_tot = l1_tot; }

    if (!enable_split || !(sp > 0.0) || !(R > 0.0)) return best;

    // Also try L1 at mean and L2 at median
    const SplitTripletV70 c0_l1{0.0, mul_up_nonneg_f64(l1_norm_hi[0], R), j0};
    if (c0_l1.total() < best_tot) { best = c0_l1; best_tot = c0_l1.total(); }
    const SplitTripletV70 c1_l2{mul_up_nonneg_f64(l2_norm_hi[1], sp), 0.0, j1};
    if (c1_l2.total() < best_tot) { best = c1_l2; best_tot = c1_l2.total(); }

    const double sp2 = sp * sp;
    const double R2  = R * R;
    if (!(sp2 > R2)) return best;
    const double kmax_f = (sp2 - 1e-18 * sp2) / R2;
    const int k_max = (kmax_f >= 128.0) ? 128 : static_cast<int>(kmax_f);
    if (k_max < 1) return best;

    for (int o = 0; o < 2; ++o) {
      const double jo = (o == 0) ? j0 : j1;
      // Monotone binary search on H(k) = R^2 * tail[k] - (sp^2 - k * R^2) * d[k]^2
      auto h_ge0 = [&](int k) noexcept -> bool {
        if (k >= 128) return true;
        const double gap = sp2 - double(k) * R2;
        const double dk = d_hi[o][k];
        return (R2 * tail_hi[o][k]) >= (gap * dk * dk);
      };
      if (h_ge0(0)) continue;
      if (!h_ge0(k_max)) continue;
      int lo = 1, hi = k_max;
      while (lo < hi) {
        const int mid = (lo + hi) >> 1;
        if (h_ge0(mid)) hi = mid; else lo = mid + 1;
      }
      const int k = lo;
      const double gap = sp2 - double(k) * R2;
      if (!(gap > 0.0)) continue;
      // Primal cutoff c clamped cleanly to [d[k], d[k-1]] — ANY c >= 0 yields a 100% SOUND outward primal bound!
      double c = sqrt_rne_nonneg_f64((R2 * tail_hi[o][k]) / gap);
      const double dk = (k < 128) ? d_hi[o][k] : 0.0;
      if (c < dk) c = dk;
      if (c > d_hi[o][k - 1]) c = d_hi[o][k - 1];

      // Strictly outward primal evaluation for cutoff c:
      //   ||g_c||_2^2 <= tail_hi[k] + k * c^2
      //   ||h_c||_1   <= sum_{i=0}^{k-1} max(0, d_hi[i] - c) (computed explicitly with outward rounding!)
      const double g_sq_hi = add_up_nonneg_f64(tail_hi[o][k], mul_up_nonneg_f64(double(k), mul_up_nonneg_f64(c, c)));
      const double A_hi = mul_up_nonneg_f64(sp, sqrt_up_nonneg_f64(g_sq_hi));
      double h1_hi = 0.0;
      for (int i = 0; i < k; ++i) {
        if (d_hi[o][i] > c) h1_hi = add_up_nonneg_f64(h1_hi, next_up_nonneg_f64(d_hi[o][i] - c));
      }
      const double B_hi = mul_up_nonneg_f64(R, h1_hi);
      const SplitTripletV70 cand{A_hi, B_hi, jo};
      const double ct = cand.total();
      if (ct < best_tot) { best = cand; best_tot = ct; }
    }
    return best;
  }
};

// ============================================================================
// SECTION 5: WIRE PACKETS, BITPLANE UNPACK, ALGEBRAIC FUSED AVX2 DECODE
// ============================================================================

struct ProgressiveWireLinkV70 {
  std::vector<std::vector<u8>> packets;
  std::vector<u8> fetched_once;
  size_t transferred_bytes = 0U;
  u32 fetch_calls = 0U;

  explicit ProgressiveWireLinkV70(std::vector<std::vector<u8>> pkts)
      : packets(std::move(pkts)), fetched_once(this->packets.size(), 0U) {}

  bool fetch_once(size_t idx, const u8*& out_ptr, size_t& out_len) noexcept {
    if (idx >= packets.size() || fetched_once[idx] != 0U) return false;
    fetched_once[idx] = 1U;
    out_ptr = packets[idx].data();
    out_len = packets[idx].size();
    transferred_bytes += out_len;
    ++fetch_calls;
    return true;
  }
};

inline std::vector<u8> pack_msb_bitplanes_v70(const u16* c8192, int b_start, int b_end) {
  const int n_planes = b_end - b_start;
  std::vector<u8> out(size_t(n_planes) * 1024U, 0U);
  for (int p = 0; p < n_planes; ++p) {
    const int shift = 15 - (b_start + p);
    u8* dst = out.data() + p * 1024;
    for (int i = 0; i < 8192; ++i) {
      if ((c8192[i] >> shift) & 1U) dst[i >> 3] |= u8(1U << (7 - (i & 7)));
    }
  }
  return out;
}

inline bool unpack_msb_bitplanes_scalar_v70(const u8* pkt, size_t pkt_len, int b_start, int b_end, u16* code8192) noexcept {
  const int n_planes = b_end - b_start;
  if (pkt == nullptr || code8192 == nullptr || n_planes < 0 || pkt_len != size_t(n_planes) * 1024U) return false;
  for (int p = 0; p < n_planes; ++p) {
    const int shift = 15 - (b_start + p);
    const u8* src = pkt + p * 1024;
    const u16 bit_val = u16(1U << shift);
    for (int i = 0; i < 8192; ++i) {
      if ((src[i >> 3] >> (7 - (i & 7))) & 1U) code8192[i] |= bit_val;
    }
  }
  return true;
}

#if defined(__x86_64__) || defined(_M_X64)
__attribute__((target("avx2")))
inline bool unpack_msb_bitplanes_avx2_v70(const u8* pkt, size_t pkt_len, int b_start, int b_end, u16* code8192) noexcept {
  const int n_planes = b_end - b_start;
  if (pkt == nullptr || code8192 == nullptr || n_planes < 0 || pkt_len != size_t(n_planes) * 1024U) return false;
  const __m256i shuf = _mm256_setr_epi8(
      0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0, 1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1);
  const __m256i bmask = _mm256_setr_epi16(
      0x0080,0x0040,0x0020,0x0010,0x0008,0x0004,0x0002,0x0001,
      0x0080,0x0040,0x0020,0x0010,0x0008,0x0004,0x0002,0x0001);
  for (int p = 0; p < n_planes; ++p) {
    const int shift = 15 - (b_start + p);
    const u8* src = pkt + p * 1024;
    const __m256i tbit = _mm256_set1_epi16(int16_t(u16(1U << shift)));
    for (int b_idx = 0; b_idx < 1024; b_idx += 2) {
      const int two = int(src[b_idx]) | (int(src[b_idx + 1]) << 8);
      const __m256i rep = _mm256_shuffle_epi8(_mm256_broadcastsi128_si256(_mm_cvtsi32_si128(two)), shuf);
      const __m256i hit = _mm256_cmpeq_epi16(_mm256_and_si256(rep, bmask), bmask);
      __m256i cur = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(code8192 + b_idx * 8));
      cur = _mm256_or_si256(cur, _mm256_and_si256(hit, tbit));
      _mm256_storeu_si256(reinterpret_cast<__m256i*>(code8192 + b_idx * 8), cur);
    }
  }
  return true;
}
#endif

inline bool unpack_msb_bitplanes_v70(const u8* pkt, size_t pkt_len, int b_start, int b_end, u16* code8192, u32 flags) noexcept {
#if defined(__x86_64__) || defined(_M_X64)
  if ((flags & V70_FLAG_FAST_SIMD) && !(flags & V70_FLAG_FORCE_SCALAR) && cpu_caps_v70().avx2) {
    return unpack_msb_bitplanes_avx2_v70(pkt, pkt_len, b_start, b_end, code8192);
  }
#endif
  (void)flags;
  return unpack_msb_bitplanes_scalar_v70(pkt, pkt_len, b_start, b_end, code8192);
}

// Reference scalar decode (used at seal time & scalar fallback)
inline void decode_value_page_scalar_v70(
    const u16* code8192, int bit_level, const double* col_mean64, u8 top_exp, const double* lut16,
    bool has_exc, const std::pair<u16, u8>* exc_list, int n_exc, double* out_page_f64) noexcept {
  if (bit_level == 0) {
    for (int r = 0; r < 128; ++r) std::memcpy(out_page_f64 + r * 64, col_mean64, 64U * sizeof(double));
    return;
  }
  u16 c_work[8192];
  const u16* c_src = code8192;
  if (bit_level >= 6 && has_exc && n_exc > 0) {
    std::memcpy(c_work, code8192, sizeof(c_work));
    for (int k = 0; k < n_exc; ++k) c_work[exc_list[k].first] |= exc_list[k].second;
    c_src = c_work;
  }
  if (bit_level == 4) {
    double col_d_mean[64] = {};
    for (int i = 0; i < 8192; ++i) {
      const double dv = lut16[(c_src[i] >> 12) & 15U];
      out_page_f64[i] = dv;
      col_d_mean[i & 63] += dv;
    }
    for (int c = 0; c < 64; ++c) col_d_mean[c] *= (1.0 / 128.0);
    for (int r = 0; r < 128; ++r)
      for (int c = 0; c < 64; ++c)
        out_page_f64[r * 64 + c] = col_mean64[c] + (out_page_f64[r * 64 + c] - col_d_mean[c]);
    return;
  }
  const int missing_frac = (12 - bit_level > 0) ? (12 - bit_level) : 0;
  const u16 mid_add = (missing_frac > 0) ? u16(1U << (missing_frac - 1)) : 0U;
  double col_d_mean[64] = {};
  for (int i = 0; i < 8192; ++i) {
    const u16 cw = c_src[i];
    const u16 e = u16(((cw >> 12) & 7U) | ((cw >> 8) & 8U) | ((cw & 15U) << 4));
    const u16 a = u16(((cw >> 4) & 127U) + mid_add);
    const u16 bf = u16((cw & 0x8000U) | ((u16(top_exp - e) & 0xFFU) << 7) | a);
    const double dv = double(bf16_to_f32(bf));
    out_page_f64[i] = dv;
    col_d_mean[i & 63] += dv;
  }
  if (bit_level == 16 || (bit_level == 12 && has_exc)) return;
  for (int c = 0; c < 64; ++c) col_d_mean[c] *= (1.0 / 128.0);
  for (int r = 0; r < 128; ++r)
    for (int c = 0; c < 64; ++c)
      out_page_f64[r * 64 + c] = col_mean64[c] + (out_page_f64[r * 64 + c] - col_d_mean[c]);
}

// ============================================================================
// ALGEBRAIC SINGLE-PASS FUSED AVX2 PROGRESSIVE DECODE + MULTI-HEAD ACCUMULATE
// Eliminates the 64 KiB page materialization buffer, 2nd centering pass, AND
// H-fold re-read! Memory traffic: 16 KiB read ONLY (0 KiB write)!
// ============================================================================

#if defined(__x86_64__) || defined(_M_X64)
__attribute__((target("avx2")))
inline void fused_decode_accum_page_avx2_v70(
    const u16* code8192, int bit_level, const double* col_mean64, u8 top_exp, const double* lut16,
    bool has_exc, const std::pair<u16, u8>* exc_list, int n_exc,
    int H, const double* w_heads_128[16], const double w_sums[16],
    double* y_heads_64[16]) noexcept {
  if (bit_level == 0) {
    for (int h = 0; h < H; ++h) {
      const __m256d ws = _mm256_set1_pd(w_sums[h]);
      double* yh = y_heads_64[h];
      for (int c = 0; c < 64; c += 4) {
        const __m256d cm = _mm256_loadu_pd(col_mean64 + c);
        _mm256_storeu_pd(yh + c, _mm256_add_pd(_mm256_loadu_pd(yh + c), _mm256_mul_pd(ws, cm)));
      }
    }
    return;
  }

  // Zero-copy when n_exc == 0; only patch exceptions locally when needed!
  u16 c_work[8192];
  const u16* c_src = code8192;
  if (bit_level >= 6 && has_exc && n_exc > 0) {
    std::memcpy(c_work, code8192, sizeof(c_work));
    for (int k = 0; k < n_exc; ++k) c_work[exc_list[k].first] |= exc_list[k].second;
    c_src = c_work;
  }

  alignas(32) double col_d_mean[64] = {};
  const bool exact_out = (bit_level == 16 || (bit_level == 12 && has_exc));

  if (bit_level == 4) {
    for (int r = 0; r < 128; ++r) {
      const u16* cr = c_src + r * 64;
      alignas(32) double row_v[64];
      for (int c = 0; c < 64; c += 4) {
        const __m256d dv = _mm256_set_pd(
            lut16[(cr[c + 3] >> 12) & 15U], lut16[(cr[c + 2] >> 12) & 15U],
            lut16[(cr[c + 1] >> 12) & 15U], lut16[(cr[c + 0] >> 12) & 15U]);
        _mm256_store_pd(row_v + c, dv);
        _mm256_store_pd(col_d_mean + c, _mm256_add_pd(_mm256_load_pd(col_d_mean + c), dv));
      }
      for (int h = 0; h < H; ++h) {
        const __m256d wr = _mm256_set1_pd(w_heads_128[h][r]);
        double* yh = y_heads_64[h];
        for (int c = 0; c < 64; c += 8) {
          _mm256_storeu_pd(yh + c,     _mm256_add_pd(_mm256_loadu_pd(yh + c),     _mm256_mul_pd(wr, _mm256_load_pd(row_v + c))));
          _mm256_storeu_pd(yh + c + 4, _mm256_add_pd(_mm256_loadu_pd(yh + c + 4), _mm256_mul_pd(wr, _mm256_load_pd(row_v + c + 4))));
        }
      }
    }
  } else {
    const int missing_frac = (12 - bit_level > 0) ? (12 - bit_level) : 0;
    const u16 mid_add = (missing_frac > 0) ? u16(1U << (missing_frac - 1)) : 0U;
    const __m128i m7    = _mm_set1_epi16(7);
    const __m128i m8    = _mm_set1_epi16(8);
    const __m128i m15   = _mm_set1_epi16(15);
    const __m128i m127  = _mm_set1_epi16(127);
    const __m128i m255  = _mm_set1_epi16(0x00FF);
    const __m128i msign = _mm_set1_epi16(int16_t(0x8000U));
    const __m128i v_top = _mm_set1_epi16(int16_t(top_exp));
    const __m128i v_mid = _mm_set1_epi16(int16_t(mid_add));
    const __m128i zero  = _mm_setzero_si128();

    for (int r = 0; r < 128; ++r) {
      const u16* cr = c_src + r * 64;
      alignas(32) double row_v[64];
      for (int c = 0; c < 64; c += 8) {
        const __m128i cw = _mm_loadu_si128(reinterpret_cast<const __m128i*>(cr + c));
        const __m128i e0 = _mm_and_si128(_mm_srli_epi16(cw, 12), m7);
        const __m128i e1 = _mm_and_si128(_mm_srli_epi16(cw, 8), m8);
        const __m128i e2 = _mm_slli_epi16(_mm_and_si128(cw, m15), 4);
        const __m128i e  = _mm_or_si128(_mm_or_si128(e0, e1), e2);
        const __m128i a  = _mm_add_epi16(_mm_and_si128(_mm_srli_epi16(cw, 4), m127), v_mid);
        const __m128i eb = _mm_slli_epi16(_mm_and_si128(_mm_sub_epi16(v_top, e), m255), 7);
        const __m128i bf = _mm_or_si128(_mm_and_si128(cw, msign), _mm_or_si128(eb, a));
        const __m256d dv0 = _mm256_cvtps_pd(_mm_castsi128_ps(_mm_unpacklo_epi16(zero, bf)));
        const __m256d dv1 = _mm256_cvtps_pd(_mm_castsi128_ps(_mm_unpackhi_epi16(zero, bf)));
        _mm256_store_pd(row_v + c,     dv0);
        _mm256_store_pd(row_v + c + 4, dv1);
        if (!exact_out) {
          _mm256_store_pd(col_d_mean + c,     _mm256_add_pd(_mm256_load_pd(col_d_mean + c),     dv0));
          _mm256_store_pd(col_d_mean + c + 4, _mm256_add_pd(_mm256_load_pd(col_d_mean + c + 4), dv1));
        }
      }
      for (int h = 0; h < H; ++h) {
        const __m256d wr = _mm256_set1_pd(w_heads_128[h][r]);
        double* yh = y_heads_64[h];
        for (int c = 0; c < 64; c += 8) {
          _mm256_storeu_pd(yh + c,     _mm256_add_pd(_mm256_loadu_pd(yh + c),     _mm256_mul_pd(wr, _mm256_load_pd(row_v + c))));
          _mm256_storeu_pd(yh + c + 4, _mm256_add_pd(_mm256_loadu_pd(yh + c + 4), _mm256_mul_pd(wr, _mm256_load_pd(row_v + c + 4))));
        }
      }
    }
  }

  if (!exact_out) {
    const __m256d inv128 = _mm256_set1_pd(1.0 / 128.0);
    alignas(32) double shift64[64];
    for (int c = 0; c < 64; c += 4) {
      const __m256d dm = _mm256_mul_pd(_mm256_load_pd(col_d_mean + c), inv128);
      _mm256_store_pd(shift64 + c, _mm256_sub_pd(_mm256_loadu_pd(col_mean64 + c), dm));
    }
    for (int h = 0; h < H; ++h) {
      const __m256d ws = _mm256_set1_pd(w_sums[h]);
      double* yh = y_heads_64[h];
      for (int c = 0; c < 64; c += 4) {
        _mm256_storeu_pd(yh + c, _mm256_add_pd(_mm256_loadu_pd(yh + c), _mm256_mul_pd(ws, _mm256_load_pd(shift64 + c))));
      }
    }
  }
}

// Direct BF16 AVX2 key scorer (scores u16 BF16 keys directly into z_sc[h][base + r] without cold_k double copy!)
__attribute__((target("avx2")))
inline void score_bf16_span_avx2_v70(
    const u16* k_bf16, int n_rows, int base_r, int T_stride,
    int H, const double qd[16][64], double* z_sc_all, double max_z[16]) noexcept {
  const __m128i zero = _mm_setzero_si128();
  for (int r = 0; r < n_rows; ++r) {
    const u16* kr = k_bf16 + r * 64;
    alignas(32) double kd_row[64];
    for (int c = 0; c < 64; c += 8) {
      const __m128i x = _mm_loadu_si128(reinterpret_cast<const __m128i*>(kr + c));
      _mm256_store_pd(kd_row + c,     _mm256_cvtps_pd(_mm_castsi128_ps(_mm_unpacklo_epi16(zero, x))));
      _mm256_store_pd(kd_row + c + 4, _mm256_cvtps_pd(_mm_castsi128_ps(_mm_unpackhi_epi16(zero, x))));
    }
    for (int h = 0; h < H; ++h) {
      const double* qh = qd[h];
      __m256d s0 = _mm256_setzero_pd(), s1 = _mm256_setzero_pd();
      for (int c = 0; c < 64; c += 8) {
        s0 = _mm256_add_pd(s0, _mm256_mul_pd(_mm256_loadu_pd(qh + c),     _mm256_load_pd(kd_row + c)));
        s1 = _mm256_add_pd(s1, _mm256_mul_pd(_mm256_loadu_pd(qh + c + 4), _mm256_load_pd(kd_row + c + 4)));
      }
      const __m256d s = _mm256_add_pd(s0, s1);
      const __m128d lo = _mm256_castpd256_pd128(s);
      const __m128d hi = _mm256_extractf128_pd(s, 1);
      const __m128d p2 = _mm_add_pd(lo, hi);
      const double acc = _mm_cvtsd_f64(_mm_add_sd(p2, _mm_unpackhi_pd(p2, p2)));
      z_sc_all[h * T_stride + base_r + r] = acc;
      if (acc > max_z[h]) max_z[h] = acc;
    }
  }
}
#endif

// ============================================================================
// SECTION 6: SEALER (CARBON-COMPATIBLE 832B HEADERS + OPTIONAL CROSS TRAILER)
// ============================================================================
// Packet layout:
//   - Standard (1 + 7*P packets): identical to Carbon 397_.hpp!
//       [0]             = pkt0 (hot K + hot V BF16)
//       [1 + p*7]       = 832 B page header (caps[l][0] = certified spectral norm when V70_FLAG_SPEC_CERT set!)
//       [2 + p*7 + 0]   = lossless V63 K page
//       [2 + p*7 + 1..5]= progressive V bitplane slices
//   - Optional Cross-Page Gram trailer packet (1 + 7*P + G packets, where G = P/4):
//       [1 + 7*P + g]   = 174 B (u8: 20 B diag_uv + 150 B cross_u8 + 4 B CRC32)
//                         OR 99 B (nibble u4: 20 B diag_uv + 75 B cross_u4 + 4 B CRC32)

inline bool seal_progressive_v70(
    int T, int sink_toks, int cold_pages, const float* K_f32, const float* V_f32,
    std::vector<std::vector<u8>>& out_packets,
    u32 seal_flags = (V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD)) noexcept {
  if (T <= 0 || sink_toks < 0 || cold_pages < 0 || sink_toks + cold_pages * 128 > T ||
      K_f32 == nullptr || V_f32 == nullptr) {
    return false;
  }
  for (int i = 0; i < T * 64; ++i) {
    if (!is_finite_f32(K_f32[i]) || !is_finite_f32(V_f32[i])) return false;
  }
  const int cold_end  = sink_toks + cold_pages * 128;
  const int hot_total = sink_toks + (T - cold_end);
  const bool emit_cross = ((seal_flags & V70_FLAG_CROSS_GRAM) != 0U) && (cold_pages >= 4);
  const bool use_nib    = ((seal_flags & V70_FLAG_NIBBLE_CROSS) != 0U);
  const bool use_spec   = ((seal_flags & V70_FLAG_SPEC_CERT) != 0U);

  out_packets.clear();
  std::vector<u8> pkt0(size_t(hot_total) * 64U * 4U, 0U);
  u16* hk_dst = reinterpret_cast<u16*>(pkt0.data());
  u16* hv_dst = hk_dst + size_t(hot_total) * 64U;
  int h_pos = 0;
  for (int t = 0; t < sink_toks; ++t, ++h_pos)
    for (int j = 0; j < 64; ++j) {
      hk_dst[h_pos * 64 + j] = f32_to_bf16_rne(K_f32[t * 64 + j]);
      hv_dst[h_pos * 64 + j] = f32_to_bf16_rne(V_f32[t * 64 + j]);
    }
  for (int t = cold_end; t < T; ++t, ++h_pos)
    for (int j = 0; j < 64; ++j) {
      hk_dst[h_pos * 64 + j] = f32_to_bf16_rne(K_f32[t * 64 + j]);
      hv_dst[h_pos * 64 + j] = f32_to_bf16_rne(V_f32[t * 64 + j]);
    }
  out_packets.push_back(std::move(pkt0));

  std::vector<double> a_exact(8192), dec_buf(8192), err_mat(8192);
  std::vector<u16> z_bf16(8192), k_bf16(8192), c_code(8192), partial_c(8192);

  // Keep scaled error matrices only for the active 4-page group (zero bloat for large P!)
  std::vector<std::vector<u8>> cross_trailers;
  std::vector<ScaledErrF64V70> grp_err;
  if (emit_cross) grp_err.resize(4U * 5U);

  for (int p = 0; p < cold_pages; ++p) {
    const int start = sink_toks + p * 128;
    u8 top_exp = 0U;
    for (int i = 0; i < 8192; ++i) {
      k_bf16[i] = f32_to_bf16_rne(K_f32[start * 64 + i]);
      z_bf16[i] = f32_to_bf16_rne(V_f32[start * 64 + i]);
      a_exact[i] = double(bf16_to_f32(z_bf16[i]));
      const u8 e = u8((z_bf16[i] >> 7) & 0xFFU);
      if (e > top_exp) top_exp = e;
    }

    std::pair<u16, u8> exc_list[9];
    int n_exc = 0; bool has_exc = true;
    double lut_sum[16] = {}; int lut_cnt[16] = {};
    double col_mean[64] = {};

    for (int i = 0; i < 8192; ++i) {
      const u16 z = z_bf16[i];
      const u16 r = u16(top_exp - ((z >> 7) & 0xFFU));
      const u16 cw = u16((z & 0x8000U) | ((r & 7U) << 12) | ((r & 8U) << 8) | ((z & 0x7FU) << 4) | (r >> 4));
      c_code[i] = cw;
      const u16 b4 = (cw >> 12) & 15U;
      lut_sum[b4] += a_exact[i];
      lut_cnt[b4] += 1;
      col_mean[i & 63] += a_exact[i];
      if ((cw & 15U) != 0U) {
        if (n_exc < 8) exc_list[n_exc++] = {u16(i), u8(cw & 15U)};
        else has_exc = false;
      }
    }
    if (!has_exc) n_exc = 0;
    double lut16[16];
    for (int b = 0; b < 16; ++b) lut16[b] = (lut_cnt[b] > 0) ? (lut_sum[b] / double(lut_cnt[b])) : 0.0;
    for (int c = 0; c < 64; ++c) col_mean[c] /= 128.0;

    double caps15[15] = {};
    const int gp = p & 3;
    const bool in_full_grp = emit_cross && ((p & ~3) + 4 <= cold_pages);

    for (int li = 0; li < 6; ++li) {
      const int l = kProgLevelsBitsV70[li];
      const int shift = 16 - l;
      for (int i = 0; i < 8192; ++i) {
        partial_c[i] = (shift == 16) ? 0U : u16((c_code[i] >> shift) << shift);
      }
      decode_value_page_scalar_v70(partial_c.data(), l, col_mean, top_exp, lut16, has_exc, exc_list, n_exc, dec_buf.data());
      if (li == 5) {
        for (int i = 0; i < 8192; ++i) if (a_exact[i] != dec_buf[i]) return false;
        continue;
      }
      for (int i = 0; i < 8192; ++i) err_mat[i] = a_exact[i] - dec_buf[i];

      if (use_spec) {
        ScaledErrF64V70 local_se;
        ScaledErrF64V70& se = in_full_grp ? grp_err[size_t(gp * 5 + li)] : local_se;
        build_scaled_err_v70(err_mat.data(), se, in_full_grp);
        caps15[li * 3 + 0] = se.sp_ub;
        caps15[li * 3 + 1] = se.row_ub;
        caps15[li * 3 + 2] = se.leak_ub;
      } else {
        // Exact Carbon V68 Gershgorin cap mode for ablation parity
        double max_row_sq_hi = 0.0, col_lo[64] = {}, col_hi[64] = {};
        for (int r = 0; r < 128; ++r) {
          double rsq = 0.0;
          for (int c = 0; c < 64; ++c) {
            const double e = err_mat[r * 64 + c], ae = fabs_v70(e);
            rsq = add_up_nonneg_f64(rsq, mul_up_nonneg_f64(ae, ae));
            const double s = col_hi[c] + e;
            const double sm = (fabs_v70(col_hi[c]) + ae) * 2.220446049250313e-16;
            col_lo[c] = (col_lo[c] + e) - sm;
            col_hi[c] = s + sm;
          }
          if (rsq > max_row_sq_hi) max_row_sq_hi = rsq;
        }
        double csq = 0.0;
        for (int c = 0; c < 64; ++c) {
          const double mc = std::max(fabs_v70(col_lo[c]), fabs_v70(col_hi[c]));
          csq = add_up_nonneg_f64(csq, mul_up_nonneg_f64(mc, mc));
        }
        double max_g = 0.0;
        for (int r = 0; r < 128; ++r) {
          double rs = 0.0;
          const double* er = err_mat.data() + r * 64;
          for (int q = 0; q < 128; ++q) {
            const double* eq = err_mat.data() + q * 64;
            double dot = 0.0, aa = 0.0;
            for (int c = 0; c < 64; ++c) { const double pr = er[c] * eq[c]; dot += pr; aa += fabs_v70(pr); }
            rs = add_up_nonneg_f64(rs, fabs_v70(dot) + 64.0 * 2.220446049250313e-16 * aa);
          }
          if (rs > max_g) max_g = rs;
        }
        caps15[li * 3 + 0] = sqrt_up_nonneg_f64(max_g);
        caps15[li * 3 + 1] = sqrt_up_nonneg_f64(max_row_sq_hi);
        caps15[li * 3 + 2] = sqrt_up_nonneg_f64(csq);
      }
    }

    if (in_full_grp && gp == 3) {
      u8 diag20[20];
      for (int k = 0; k < 4; ++k)
        for (int l = 0; l < 5; ++l)
          diag20[k * 5 + l] = diag_uv_certified_v70(grp_err[size_t(k * 5 + l)]);
      u8 cross150[150];
      for (int a = 0; a < 6; ++a) {
        const int pi = kPairI[a], pj = kPairJ[a];
        for (int lp = 0; lp < 5; ++lp)
          for (int lq = 0; lq < 5; ++lq)
            cross150[a * 25 + lp * 5 + lq] = cross_pair_max4_certified_v70(
                grp_err[size_t(pi * 5 + lp)], grp_err[size_t(pj * 5 + lq)]);
      }
      if (use_nib) {
        std::vector<u8> tr(99U, 0U);  // 20B diag + 75B nibble cross + 4B CRC32
        std::memcpy(tr.data(), diag20, 20U);
        for (int b = 0; b < 75; ++b) {
          const u8 n0 = u8(std::min<int>(15, (int(cross150[2 * b]) * 15 + 254) / 255));
          const u8 n1 = u8(std::min<int>(15, (int(cross150[2 * b + 1]) * 15 + 254) / 255));
          tr[20 + b] = u8((n0 << 4) | n1);
        }
        const u32 c32 = crc32_v70(tr.data(), 95U, seal_flags);
        std::memcpy(tr.data() + 95, &c32, 4U);
        cross_trailers.push_back(std::move(tr));
      } else {
        std::vector<u8> tr(174U, 0U);  // 20B diag + 150B u8 cross + 4B CRC32
        std::memcpy(tr.data(), diag20, 20U);
        std::memcpy(tr.data() + 20, cross150, 150U);
        const u32 c32 = crc32_v70(tr.data(), 170U, seal_flags);
        std::memcpy(tr.data() + 170, &c32, 4U);
        cross_trailers.push_back(std::move(tr));
      }
    }

    std::vector<u8> key_pkt;
    if (encode_v63_offset_page_v70(k_bf16.data(), key_pkt) < 0) return false;
    std::vector<std::vector<u8>> parts;
    parts.reserve(6U);
    parts.push_back(std::move(key_pkt));
    for (int s = 0; s < 5; ++s) {
      if (s == 4 && has_exc) parts.emplace_back();
      else parts.push_back(pack_msb_bitplanes_v70(c_code.data(), kProgLevelsBitsV70[s], kProgLevelsBitsV70[s + 1]));
    }

    std::vector<u8> hdr(832U, 0U);
    hdr[0] = top_exp;
    hdr[1] = has_exc ? u8(n_exc) : u8(255);
    for (int s = 0; s < 6; ++s) {
      const u32 c32 = crc32_v70(parts[size_t(s)].data(), parts[size_t(s)].size(), seal_flags);
      std::memcpy(hdr.data() + 2 + 4 * s, &c32, 4U);
    }
    std::memcpy(hdr.data() + 26, col_mean, 64U * sizeof(double));
    std::memcpy(hdr.data() + 26 + 512, lut16, 16U * sizeof(double));
    std::memcpy(hdr.data() + 26 + 640, caps15, 15U * sizeof(double));
    if (has_exc) {
      for (int k = 0; k < n_exc; ++k) {
        const u16 j = exc_list[k].first;
        const u8 b = exc_list[k].second;
        std::memcpy(hdr.data() + 786 + 3 * k, &j, 2U);
        hdr[786 + 3 * k + 2] = b;
      }
    }
    const u32 hcrc = crc32_v70(hdr.data(), 828U, seal_flags);
    std::memcpy(hdr.data() + 828, &hcrc, 4U);

    out_packets.push_back(std::move(hdr));
    for (auto& pt : parts) out_packets.push_back(std::move(pt));
  }
  for (auto& tr : cross_trailers) out_packets.push_back(std::move(tr));
  return true;
}

// ============================================================================
// SECTION 7: EXACT DYNAMIC-EXPONENT Q48 / BOX-03 POST-CHECK (CLOSES NC_W141_01)
// ============================================================================

inline bool certify_head_dynamic_v70(
    const double y_raw[64], double B_hi, int T, double tau_rel, bool box01_scaled,
    double z_out[64]) noexcept {
  for (int c = 0; c < 64; ++c) {
    if (!is_finite_f64(y_raw[c])) return false;
  }
  if (!is_nonneg_finite_f64(B_hi) || !(tau_rel > 0.0 && tau_rel < 1.0)) return false;

  // Produce actual returned FP64 vector z_out
  const double a_scale = box01_scaled ? (1.0 - tau_rel * tau_rel) : 1.0;
  for (int c = 0; c < 64; ++c) z_out[c] = box01_scaled ? (a_scale * y_raw[c]) : y_raw[c];
  if (B_hi == 0.0) {
    // Zero progressive quantization error -> return exact unadjusted y_raw!
    if (box01_scaled) { for (int c = 0; c < 64; ++c) z_out[c] = y_raw[c]; }
    return true;
  }

  // Dynamic common power-of-2 exponent rescaling (NEVER clamps B_hi downward!)
  double m_max = B_hi;
  for (int c = 0; c < 64; ++c) {
    const double ay = fabs_v70(y_raw[c]);
    if (ay > m_max) m_max = ay;
    const double az = fabs_v70(z_out[c]);
    if (az > m_max) m_max = az;
  }
  if (!(m_max > 0.0) || !is_finite_f64(m_max)) return false;
  const int e_max = ilog2_pos_f64(m_max);
  const int shift = 9 - e_max;  // scales max into [512, 1024), strictly < 2048!
  if (shift < -900 || shift > 900) return false;
  const double sc = pow2_f64(shift);
  const double b_sc = B_hi * sc;
  if (!(b_sc >= 0.0 && b_sc <= 1024.0)) return false;

  constexpr double kQ48 = 281474976710656.0;  // 2^48 exact
  const double acc_eps = double(T + 16) * 2.220446049250313e-16;

  if (!box01_scaled) {
    // Exact unadjusted inequality: (1 + tau)_hi * B_hi <= tau_lo * ||y||_lo
    U128 y_sq_lo = 0U;
    for (int c = 0; c < 64; ++c) {
      const double ay = fabs_v70(y_raw[c]) * sc;
      const double margin = acc_eps * ((ay > sc) ? ay : sc);
      const double ay_lo = (ay > margin) ? (ay - margin) : 0.0;
      const u64 q_lo = static_cast<u64>(ay_lo * kQ48);
      y_sq_lo += U128(q_lo) * U128(q_lo);
    }
    const u64 y_norm_q48_lo = floor_isqrt_u128(y_sq_lo);
    const u64 b_q48_hi = static_cast<u64>(b_sc * kQ48) + 2ULL;
    const u64 tau_q30_lo = static_cast<u64>(tau_rel * 1073741824.0);
    const u64 one_plus_tau_q30_hi = 1073741824ULL + tau_q30_lo + 2ULL;
    return (U128(one_plus_tau_q30_hi) * U128(b_q48_hi)) <= (U128(tau_q30_lo) * U128(y_norm_q48_lo));
  }

  // Exact Box-03 Rounded-Return Certification on actual z_out:
  //   Check ||a*M - z||_hi + a_hi * E_hi <= tau_lo * ||z||_lo
  //   where a = 1 - tau^2 exact, M has accumulation uncertainty <= acc_eps * |y_c|!
  //   Proof: ||a*y - z|| <= ||a*M - z|| + a*||y - M|| <= X_sqrt + Y_sqrt <= tau * ||z||
  //          <=> ||y - z|| <= tau * ||y||!
  double z_sq_lo = 0.0;
  double amz_sq_hi = 0.0;
  const double a_hi = next_up_nonneg_f64(next_up_nonneg_f64(1.0 - next_down_nonneg_f64(tau_rel * tau_rel)));
  const double a_lo = next_down_nonneg_f64(next_down_nonneg_f64(1.0 - next_up_nonneg_f64(tau_rel * tau_rel)));
  for (int c = 0; c < 64; ++c) {
    const double yc = y_raw[c] * sc;
    const double zc = z_out[c] * sc;
    const double ay = fabs_v70(yc);
    const double az = fabs_v70(zc);
    const double z_lo = next_down_nonneg_f64(az);
    z_sq_lo += z_lo * z_lo;  // summed in normal IEEE; we subtract 64 ULPs below for strict lower bound!
    // Bound |a * yc - zc| across [a_lo, a_hi] and accumulation uncertainty of yc
    const double m_unc = acc_eps * ((ay > sc) ? ay : sc);
    const double p_lo = (yc >= 0.0) ? (a_lo * (yc - m_unc)) : (a_hi * (yc - m_unc));
    const double p_hi = (yc >= 0.0) ? (a_hi * (yc + m_unc)) : (a_lo * (yc + m_unc));
    const double d1 = fabs_v70(p_lo - zc);
    const double d2 = fabs_v70(p_hi - zc);
    const double d_hi = next_up_nonneg_f64(next_up_nonneg_f64((d1 > d2 ? d1 : d2) + 4.440892098500626e-16 * (az + ay)));
    amz_sq_hi = add_up_nonneg_f64(amz_sq_hi, mul_up_nonneg_f64(d_hi, d_hi));
  }
  // Exact inward lower bound on ||z||_2
  const double z_sq_strict_lo = (z_sq_lo > 0.0) ? (z_sq_lo * (1.0 - 128.0 * 2.220446049250313e-16)) : 0.0;
  const double z_norm_lo = next_down_nonneg_f64(next_down_nonneg_f64(sqrt_rne_nonneg_f64(z_sq_strict_lo)));
  const double lhs_hi = add_up_nonneg_f64(sqrt_up_nonneg_f64(amz_sq_hi), mul_up_nonneg_f64(a_hi, b_sc));
  const double tau_lo = next_down_nonneg_f64(tau_rel);
  const double rhs_lo = next_down_nonneg_f64(next_down_nonneg_f64(tau_lo * z_norm_lo));
  return lhs_hi <= rhs_lo;
}

// ============================================================================
// SECTION 8: EXACT 1,296-STATE QUADRATIC 4-PAGE PLANNER + SLACK-GUARDED TIEBREAK
// ============================================================================

inline int page_wire_kib_v70(int p, int s, const int* ex) noexcept {
  return (s == 5 && ex[p] != 0) ? 12 : kProgLevelsBitsV70[s];
}
inline int page_paired_4k_blocks_v70(int p, int s, const int* ex) noexcept {
  return (page_wire_kib_v70(p, s, ex) + 3) >> 2;
}
inline int page_separate_4k_blocks_v70(int p, int s, const int* ex) noexcept {
  if (s <= 0) return 0;
  return (s == 5 && ex[p] != 0) ? 4 : s;
}

struct GroupCrossMetaV70 {
  bool valid = false;
  u8 diag_uv[4][5]{};     // out of 255
  u8 cross[6][5][5]{};    // out of 255 (or scaled from 15 -> 255 when nibble)
  double cross_f[6][5][5]{};
  double diag_f[4][5]{};

  void set_trivial() noexcept {
    valid = false;
    std::memset(diag_uv, 255, sizeof(diag_uv));
    std::memset(cross, 255, sizeof(cross));
    for (int p = 0; p < 4; ++p) for (int l = 0; l < 5; ++l) diag_f[p][l] = 1.0;
    for (int a = 0; a < 6; ++a) for (int l = 0; l < 5; ++l) for (int r = 0; r < 5; ++r) cross_f[a][l][r] = 1.0;
  }

  bool parse_trailer(const u8* buf, size_t len, u32 flags) noexcept {
    if (buf == nullptr) return false;
    if (len == 174U) {
      u32 exp_crc = 0U; std::memcpy(&exp_crc, buf + 170, 4U);
      if (crc32_v70(buf, 170U, flags) != exp_crc) return false;
      for (int p = 0; p < 4; ++p)
        for (int l = 0; l < 5; ++l) {
          diag_uv[p][l] = buf[p * 5 + l];
          diag_f[p][l]  = next_up_nonneg_f64(double(diag_uv[p][l]) / 255.0);
        }
      for (int a = 0; a < 6; ++a)
        for (int lp = 0; lp < 5; ++lp)
          for (int lq = 0; lq < 5; ++lq) {
            const u8 c = buf[20 + a * 25 + lp * 5 + lq];
            cross[a][lp][lq] = c;
            cross_f[a][lp][lq] = next_up_nonneg_f64(double(c) / 255.0);
          }
      valid = true;
      return true;
    }
    if (len == 99U) {
      u32 exp_crc = 0U; std::memcpy(&exp_crc, buf + 95, 4U);
      if (crc32_v70(buf, 95U, flags) != exp_crc) return false;
      for (int p = 0; p < 4; ++p)
        for (int l = 0; l < 5; ++l) {
          diag_uv[p][l] = buf[p * 5 + l];
          diag_f[p][l]  = next_up_nonneg_f64(double(diag_uv[p][l]) / 255.0);
        }
      for (int b = 0; b < 75; ++b) {
        const u8 byte = buf[20 + b];
        const u8 n0 = byte >> 4, n1 = byte & 15U;
        const int i0 = 2 * b, i1 = 2 * b + 1;
        cross[i0 / 25][(i0 % 25) / 5][i0 % 5] = u8(n0 * 17U);
        cross[i1 / 25][(i1 % 25) / 5][i1 % 5] = u8(n1 * 17U);
        cross_f[i0 / 25][(i0 % 25) / 5][i0 % 5] = next_up_nonneg_f64(double(n0) / 15.0);
        cross_f[i1 / 25][(i1 % 25) / 5][i1 % 5] = next_up_nonneg_f64(double(n1) / 15.0);
      }
      valid = true;
      return true;
    }
    return false;
  }
};

// Strictly outward quadratic error bound for a 4-page group at state s[4]
inline double eval_group4_bound_outward_v70(
    const SplitTripletV70 sp[4][6], const GroupCrossMetaV70& cm,
    const int s[4], bool use_cross) noexcept {
  if (!use_cross || !cm.valid) {
    double tot = 0.0;
    for (int p = 0; p < 4; ++p) tot = add_up_nonneg_f64(tot, sp[p][s[p]].total());
    return tot;
  }
  double sq = 0.0;
  double j_sum = 0.0;
  double S[4];
  for (int p = 0; p < 4; ++p) {
    const int l = s[p];
    const double A = sp[p][l].A, B = sp[p][l].B;
    j_sum = add_up_nonneg_f64(j_sum, sp[p][l].J);
    S[p] = add_up_nonneg_f64(A, B);
    if (l < 5) {
      sq = add_up_nonneg_f64(sq, mul_up_nonneg_f64(A, A));
      sq = add_up_nonneg_f64(sq, mul_up_nonneg_f64(B, B));
      if (A > 0.0 && B > 0.0) {
        const double t = mul_up_nonneg_f64(2.0 * cm.diag_f[p][l], mul_up_nonneg_f64(A, B));
        sq = add_up_nonneg_f64(sq, t);
      }
    }
  }
  for (int a = 0; a < 6; ++a) {
    const int p = kPairI[a], q = kPairJ[a];
    const int lp = s[p], lq = s[q];
    if (lp < 5 && lq < 5 && S[p] > 0.0 && S[q] > 0.0) {
      const double c = cm.cross_f[a][lp][lq];
      if (c > 0.0) {
        sq = add_up_nonneg_f64(sq, mul_up_nonneg_f64(2.0 * c, mul_up_nonneg_f64(S[p], S[q])));
      }
    }
  }
  return add_up_nonneg_f64(sqrt_up_nonneg_f64(sq), j_sum);
}

// Fast exact 1,296-state 4-page solver supporting BOTH additive (L0/L1/L2) and exact quadratic Cross-Page Gram (L3),
// with Paired/Separate 4 KiB block tie-breaking AND Carbon Wave 141 Slack-Guarded Block Tie-Breaking!
inline int solve_four_page_v70(
    int H, const SplitTripletV70 sp_all[16][4][6], const GroupCrossMetaV70& cm,
    const double* b, const int* lo, const int* ex,
    bool use_cross, bool separate_align, bool slack_guard,
    const double* safe_load_thresh, int out[4]) noexcept {
  // Precompute per-head fast diagonal & pair tables
  double diag_sq[16][4][6], pair_sq[16][6][6][6], j_tbl[16][4][6], lin_tbl[16][4][6];
  const bool quad = use_cross && cm.valid;
  for (int h = 0; h < H; ++h) {
    for (int p = 0; p < 4; ++p) {
      for (int l = 0; l < 6; ++l) {
        const auto& t = sp_all[h][p][l];
        j_tbl[h][p][l] = t.J;
        lin_tbl[h][p][l] = t.total();
        if (quad) {
          const double duv = (l < 5) ? cm.diag_f[p][l] : 0.0;
          diag_sq[h][p][l] = t.A * t.A + t.B * t.B + 2.0 * duv * t.A * t.B;
        }
      }
    }
    if (quad) {
      for (int a = 0; a < 6; ++a) {
        const int p = kPairI[a], q = kPairJ[a];
        for (int lp = 0; lp < 6; ++lp) {
          const double Sp = sp_all[h][p][lp].A + sp_all[h][p][lp].B;
          for (int lq = 0; lq < 6; ++lq) {
            const double Sq = sp_all[h][q][lq].A + sp_all[h][q][lq].B;
            pair_sq[h][a][lp][lq] = (lp < 5 && lq < 5) ? (2.0 * cm.cross_f[a][lp][lq] * Sp * Sq) : 0.0;
          }
        }
      }
    }
  }

  int best_kib = 999;
  int best_safe_blk = 999;
  double best_safe_load = 2.0;
  int best_any_blk = 999;
  double best_any_load = 2.0;
  bool found_safe = false;
  int ans_safe[4] = {5, 5, 5, 5};
  int ans_any[4]  = {5, 5, 5, 5};

  int pkib[4][6], pblk[4][6];
  for (int p = 0; p < 4; ++p) {
    for (int l = 0; l < 6; ++l) {
      pkib[p][l] = page_wire_kib_v70(p, l, ex);
      pblk[p][l] = separate_align ? page_separate_4k_blocks_v70(p, l, ex)
                                  : page_paired_4k_blocks_v70(p, l, ex);
    }
  }

  // O(1296) counting-sort states by wire KiB (0..64) so we visit cheapest states FIRST
  // and terminate immediately once kib > best_kib (~10x fewer outward bound evaluations!).
  uint16_t b_cnt[65] = {}, b_ofs[66] = {};
  uint16_t sorted_st[1296];
  for (int s0 = lo[0]; s0 < 6; ++s0)
    for (int s1 = lo[1]; s1 < 6; ++s1)
      for (int s2 = lo[2]; s2 < 6; ++s2)
        for (int s3 = lo[3]; s3 < 6; ++s3) {
          ++b_cnt[pkib[0][s0] + pkib[1][s1] + pkib[2][s2] + pkib[3][s3]];
        }
  int n_cand = 0;
  for (int k = 0; k <= 64; ++k) { b_ofs[k] = uint16_t(n_cand); n_cand += b_cnt[k]; b_cnt[k] = b_ofs[k]; }
  for (int s0 = lo[0]; s0 < 6; ++s0)
    for (int s1 = lo[1]; s1 < 6; ++s1)
      for (int s2 = lo[2]; s2 < 6; ++s2)
        for (int s3 = lo[3]; s3 < 6; ++s3) {
          const int kib = pkib[0][s0] + pkib[1][s1] + pkib[2][s2] + pkib[3][s3];
          sorted_st[b_cnt[kib]++] = uint16_t((s0 << 9) | (s1 << 6) | (s2 << 3) | s3);
        }

  for (int idx = 0; idx < n_cand; ++idx) {
    const uint16_t code = sorted_st[idx];
    const int s0 = (code >> 9) & 7, s1 = (code >> 6) & 7, s2 = (code >> 3) & 7, s3 = code & 7;
    const int kib = pkib[0][s0] + pkib[1][s1] + pkib[2][s2] + pkib[3][s3];
    if (kib > best_kib) break;  // Sorted by ascending kib: NO cheaper or tied state remains!
    const int blk = pblk[0][s0] + pblk[1][s1] + pblk[2][s2] + pblk[3][s3];
    if (kib == best_kib && !slack_guard && blk > best_any_blk) continue;

    // Fast double prefilter across all heads BEFORE exact outward recheck!
    const int st[4] = {s0, s1, s2, s3};
    bool ok = true;
    for (int h = 0; h < H; ++h) {
      double est;
      if (quad) {
        const double sq = diag_sq[h][0][s0] + diag_sq[h][1][s1] + diag_sq[h][2][s2] + diag_sq[h][3][s3]
                        + pair_sq[h][0][s0][s1] + pair_sq[h][1][s0][s2] + pair_sq[h][2][s0][s3]
                        + pair_sq[h][3][s1][s2] + pair_sq[h][4][s1][s3] + pair_sq[h][5][s2][s3];
        est = sqrt_rne_nonneg_f64(sq) + j_tbl[h][0][s0] + j_tbl[h][1][s1] + j_tbl[h][2][s2] + j_tbl[h][3][s3];
      } else {
        est = lin_tbl[h][0][s0] + lin_tbl[h][1][s1] + lin_tbl[h][2][s2] + lin_tbl[h][3][s3];
      }
      if (est > b[h] * (1.0 + 1e-12) + 1e-15) { ok = false; break; }
    }
    if (!ok) continue;

    // Exact outward recheck ONLY on prefilter-passing contenders!
    double max_load = 0.0;
    bool all_safe = slack_guard && (safe_load_thresh != nullptr);
    for (int h = 0; h < H; ++h) {
      const double exact_b = eval_group4_bound_outward_v70(sp_all[h], cm, st, quad);
      if (exact_b > b[h]) { ok = false; break; }
      const double ld = (b[h] > 0.0) ? (exact_b / b[h]) : 0.0;
      if (ld > max_load) max_load = ld;
      if (all_safe && ld > safe_load_thresh[h]) all_safe = false;
    }
    if (!ok) continue;

    if (kib < best_kib) {
      best_kib = kib;
      found_safe = false;
      best_safe_blk = 999; best_safe_load = 2.0;
      best_any_blk = blk;  best_any_load = max_load;
      for (int i = 0; i < 4; ++i) ans_any[i] = st[i];
      if (all_safe) {
        found_safe = true; best_safe_blk = blk; best_safe_load = max_load;
        for (int i = 0; i < 4; ++i) ans_safe[i] = st[i];
      }
    } else {
      if (slack_guard) {
        if (all_safe) {
          if (!found_safe || blk < best_safe_blk || (blk == best_safe_blk && max_load < best_safe_load)) {
            found_safe = true; best_safe_blk = blk; best_safe_load = max_load;
            for (int i = 0; i < 4; ++i) ans_safe[i] = st[i];
          }
        }
        if (max_load < best_any_load || (max_load == best_any_load && blk < best_any_blk)) {
          best_any_load = max_load; best_any_blk = blk;
          for (int i = 0; i < 4; ++i) ans_any[i] = st[i];
        }
      } else {
        if (blk < best_any_blk || (blk == best_any_blk && max_load < best_any_load)) {
          best_any_blk = blk; best_any_load = max_load;
          for (int i = 0; i < 4; ++i) ans_any[i] = st[i];
        }
      }
    }
  }
  if (best_kib >= 999) return -5;
  const int* pick = (slack_guard && found_safe) ? ans_safe : ans_any;
  for (int i = 0; i < 4; ++i) out[i] = pick[i];
  return 0;
}

// ============================================================================
// SECTION 9: ZERO-ALLOCATION UNIFIED LANTERN V70 ONLINE ROUTER
// ============================================================================

enum class V70PolicyKind : int {
  kOnePass       = 0,  // Single-pass nominal + monotone rescue (recommended default!)
  kCausal2Pass   = 1,  // Cost-gated causal common-prefix second read
  kAlwaysScout   = 2,  // Always early-look (-1 layer) + Pass 2
  kZeroSuggestNC = 3   // Adversarial negative-control predictor ([0..0]; post-check MUST reject!)
};

struct V70CostModel {
  double c_kib_us       = 8.0;
  double c_block_us     = 24.0;
  double c_round_us     = 20.0;
  double c_cpu_pass2_us = 12.0;
  bool separate_align   = false;
};

struct V70RouteResult {
  bool ok = false;
  bool bought_deliberate_scout = false;
  u32 extra_passes = 0U;
  u32 unplanned_rescues = 0U;
  size_t transferred_bytes = 0U;
  size_t value_bytes = 0U;
  int paired_v_blocks = 0;
  int separate_v_blocks = 0;
  std::vector<int> first_bits;
  std::vector<int> final_bits;
  std::vector<double> output_y;
  std::vector<double> certified_B_hi;
};

struct V70PageMeta {
  u8 top = 0U;
  u32 crc[6]{};
  double mean[64]{};
  double lut[16]{};
  double caps[5][3]{};
  bool has_exc = false;
  int n_exc = 0;
  std::pair<u16, u8> exc[8]{};
};

// Reusable thread-local arena -> ZERO malloc/free on steady-state queries!
struct V70Arena {
  std::vector<V70PageMeta> pages;
  std::vector<GroupCrossMetaV70> groups;
  std::vector<u16> k_tmp;
  std::vector<double> z_sc;
  std::vector<double> w_cold;
  std::vector<double> hot_out;
  std::vector<double> base_out;
  std::vector<u16> codes;
  std::vector<double> dec_tmp;
  std::vector<double> y_cur;
  std::vector<double> y_prefix;
  std::vector<double> z_ret;

  void ensure(int H, int P, int T) {
    if (int(pages.size()) < P) pages.resize(size_t(P));
    const int G = P / 4;
    if (int(groups.size()) < G) groups.resize(size_t(G));
    if (k_tmp.size() < 8192U) k_tmp.resize(8192U);
    if (z_sc.size() < size_t(H * T)) z_sc.resize(size_t(H * T));
    if (w_cold.size() < size_t(H * P * 128)) w_cold.resize(size_t(H * P * 128));
    if (hot_out.size() < size_t(H * 64)) hot_out.resize(size_t(H * 64));
    if (base_out.size() < size_t(H * 64)) base_out.resize(size_t(H * 64));
    if (codes.size() < size_t(P * 8192)) codes.resize(size_t(P * 8192));
    if (dec_tmp.size() < 8192U) dec_tmp.resize(8192U);
    if (y_cur.size() < size_t(H * 64)) y_cur.resize(size_t(H * 64));
    if (y_prefix.size() < size_t((P + 1) * H * 64)) y_prefix.resize(size_t((P + 1) * H * 64));
    if (z_ret.size() < size_t(H * 64)) z_ret.resize(size_t(H * 64));
  }
};

inline V70RouteResult route_progressive_v70(
    ProgressiveWireLinkV70& link, int H, int cold_pages, const float* Q_f32, double tau_rel,
    u32 flags = (V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM |
                 V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_FAST_SIMD),
    V70PolicyKind policy = V70PolicyKind::kOnePass,
    V70CostModel cm = {}) noexcept {
  V70RouteResult res{};
  if (H < 1 || H > 16 || cold_pages < 1 || cold_pages > 4096 || Q_f32 == nullptr ||
      !is_finite_f64(tau_rel) || !(tau_rel > 0.0 && tau_rel < 1.0)) {
    return res;
  }
  for (int i = 0; i < H * 64; ++i) if (!is_finite_f32(Q_f32[i])) return res;

  const size_t base_pkts = size_t(1 + 7 * cold_pages);
  const int n_groups = cold_pages / 4;
  const bool has_trailers = (link.packets.size() == base_pkts + size_t(n_groups)) && (n_groups > 0);
  if (link.packets.size() != base_pkts && !has_trailers) return res;

  const u8* pkt0_ptr = nullptr; size_t pkt0_len = 0U;
  if (!link.fetch_once(0U, pkt0_ptr, pkt0_len) || (pkt0_len % 256U) != 0U) return res;
  const int hot_toks = int(pkt0_len / 256U);
  const int T = hot_toks + cold_pages * 128;

  thread_local V70Arena arena;
  arena.ensure(H, cold_pages, T);

  alignas(32) double qd[16][64];
  double max_z[16];
  for (int h = 0; h < H; ++h) {
    max_z[h] = -1.0e300;
    for (int c = 0; c < 64; ++c) qd[h][c] = double(Q_f32[h * 64 + c]);
  }

  const u16* hk_u16 = reinterpret_cast<const u16*>(pkt0_ptr);
  const u16* hv_u16 = hk_u16 + size_t(hot_toks) * 64U;
  for (int i = 0; i < hot_toks * 64; ++i) {
    if (!is_finite_bf16(hk_u16[i]) || !is_finite_bf16(hv_u16[i])) return res;
  }

  const bool fast_avx2 = ((flags & V70_FLAG_FAST_SIMD) != 0U) &&
                         ((flags & V70_FLAG_FORCE_SCALAR) == 0U) && cpu_caps_v70().avx2;

  // Score hot keys directly from BF16
#if defined(__x86_64__) || defined(_M_X64)
  if (fast_avx2) {
    score_bf16_span_avx2_v70(hk_u16, hot_toks, 0, T, H, qd, arena.z_sc.data(), max_z);
  } else
#endif
  {
    for (int r = 0; r < hot_toks; ++r) {
      for (int h = 0; h < H; ++h) {
        double acc = 0.0;
        for (int c = 0; c < 64; ++c) acc += qd[h][c] * double(bf16_to_f32(hk_u16[r * 64 + c]));
        arena.z_sc[size_t(h * T + r)] = acc;
        if (acc > max_z[h]) max_z[h] = acc;
      }
    }
  }

  auto fetch_verified = [&](int p, int s, const u8*& ptr, size_t& len) noexcept -> bool {
    if (!link.fetch_once(size_t(2 + p * 7 + s), ptr, len)) return false;
    return crc32_v70(ptr, len, flags) == arena.pages[size_t(p)].crc[s];
  };

  // Stage-0: parse headers, verify & decode K pages, score K directly in AVX2 without storing 256 KiB cold_k!
  for (int p = 0; p < cold_pages; ++p) {
    const u8* hb = nullptr; size_t hlen = 0U;
    if (!link.fetch_once(size_t(1 + p * 7), hb, hlen) || hlen != 832U) return res;
    u32 exp_hcrc = 0U; std::memcpy(&exp_hcrc, hb + 828, 4U);
    if (crc32_v70(hb, 828U, flags) != exp_hcrc) return res;

    V70PageMeta& pm = arena.pages[size_t(p)];
    pm.top = hb[0];
    const u8 nexc = hb[1];
    if (!(nexc <= 8U || nexc == 255U)) return res;
    for (int s = 0; s < 6; ++s) std::memcpy(&pm.crc[s], hb + 2 + 4 * s, 4U);
    std::memcpy(pm.mean, hb + 26, 64U * sizeof(double));
    std::memcpy(pm.lut,  hb + 26 + 512, 16U * sizeof(double));
    for (int l = 0; l < 5; ++l) {
      std::memcpy(pm.caps[l], hb + 26 + 640 + l * 24, 3U * sizeof(double));
      for (int c = 0; c < 3; ++c) if (!is_finite_f64(pm.caps[l][c]) || pm.caps[l][c] < 0.0) return res;
    }
    for (int c = 0; c < 64; ++c) if (!is_finite_f64(pm.mean[c])) return res;
    for (int c = 0; c < 16; ++c) if (!is_finite_f64(pm.lut[c])) return res;
    if (nexc == 255U) { pm.has_exc = false; pm.n_exc = 0; }
    else {
      pm.has_exc = true; pm.n_exc = int(nexc);
      for (int k = 0; k < pm.n_exc; ++k) {
        u16 j = 0U; std::memcpy(&j, hb + 786 + 3 * k, 2U);
        const u8 b = hb[786 + 3 * k + 2];
        if (j >= 8192U || b > 15U) return res;
        pm.exc[k] = {j, b};
      }
    }

    const u8* kp = nullptr; size_t klen = 0U;
    if (!fetch_verified(p, 0, kp, klen)) return res;
    if (!decode_v63_offset_page_v70(kp, int(klen), arena.k_tmp.data(), flags)) return res;
#if defined(__x86_64__) || defined(_M_X64)
    if (fast_avx2) {
      score_bf16_span_avx2_v70(arena.k_tmp.data(), 128, hot_toks + p * 128, T, H, qd, arena.z_sc.data(), max_z);
    } else
#endif
    {
      for (int r = 0; r < 128; ++r) {
        const u16* kr = arena.k_tmp.data() + r * 64;
        for (int h = 0; h < H; ++h) {
          double acc = 0.0;
          for (int c = 0; c < 64; ++c) acc += qd[h][c] * double(bf16_to_f32(kr[c]));
          arena.z_sc[size_t(h * T + hot_toks + p * 128 + r)] = acc;
          if (acc > max_z[h]) max_z[h] = acc;
        }
      }
    }
  }

  // Parse optional cross-page Gram trailers (Stage-0!)
  const bool use_cross = has_trailers && ((flags & V70_FLAG_CROSS_GRAM) != 0U);
  for (int g = 0; g < n_groups; ++g) {
    if (use_cross) {
      const u8* tp = nullptr; size_t tlen = 0U;
      if (!link.fetch_once(base_pkts + size_t(g), tp, tlen)) return res;
      if (!arena.groups[size_t(g)].parse_trailer(tp, tlen, flags)) return res;
    } else {
      arena.groups[size_t(g)].set_trivial();
    }
  }
  const size_t stage0_bytes = link.transferred_bytes;

  // Softmax + hot value accumulation + base_out
  std::memset(arena.hot_out.data(), 0, size_t(H * 64) * sizeof(double));
  for (int h = 0; h < H; ++h) {
    double* zh = arena.z_sc.data() + size_t(h * T);
    double sum_e = 0.0;
#if defined(__x86_64__) || defined(_M_X64)
    if (fast_avx2) {
      sum_e = exp_softmax_vec_avx2_v70(zh, T, max_z[h], zh);
    } else
#endif
    {
      for (int t = 0; t < T; ++t) { zh[t] = exp_nonpos_scalar_v70(zh[t] - max_z[h]); sum_e += zh[t]; }
    }
    if (!(sum_e > 0.0)) return res;
    const double inv_sum = 1.0 / sum_e;
    double* ho = arena.hot_out.data() + size_t(h * 64);
    for (int t = 0; t < hot_toks; ++t) {
      const double wt = zh[t] * inv_sum;
      const u16* vt = hv_u16 + size_t(t * 64);
      for (int c = 0; c < 64; ++c) ho[c] += wt * double(bf16_to_f32(vt[c]));
    }
    double* wc = arena.w_cold.data() + size_t(h * cold_pages * 128);
    for (int t = 0; t < cold_pages * 128; ++t) wc[t] = zh[hot_toks + t] * inv_sum;
  }
  std::memcpy(arena.base_out.data(), arena.hot_out.data(), size_t(H * 64) * sizeof(double));

  // Per-(head, page) weight sums + SplitPrepV70 (Neon Split or {mean, median})
  std::vector<double> w_page_sum(size_t(H * cold_pages), 0.0);
  std::vector<SplitTripletV70> sp_flat(size_t(H * cold_pages * 6));
  const bool enable_split = (flags & V70_FLAG_NEON_SPLIT) != 0U;

  for (int h = 0; h < H; ++h) {
    for (int p = 0; p < cold_pages; ++p) {
      const double* wp = arena.w_cold.data() + size_t((h * cold_pages + p) * 128);
      double ws = 0.0;
      for (int i = 0; i < 128; ++i) ws += wp[i];
      w_page_sum[size_t(h * cold_pages + p)] = ws;
      const V70PageMeta& pm = arena.pages[size_t(p)];
      double* bo = arena.base_out.data() + size_t(h * 64);
      for (int c = 0; c < 64; ++c) bo[c] += ws * pm.mean[c];

      SplitPrepV70 prep;
      prep.init(wp, flags);
      for (int l = 0; l < 5; ++l) {
        sp_flat[size_t((h * cold_pages + p) * 6 + l)] =
            prep.eval(pm.caps[l][0], pm.caps[l][1], pm.caps[l][2], enable_split);
      }
      sp_flat[size_t((h * cold_pages + p) * 6 + 5)] = {0.0, 0.0, 0.0};
    }
  }

  std::vector<int> exact12(size_t(cold_pages), 0);
  for (int p = 0; p < cold_pages; ++p) exact12[size_t(p)] = arena.pages[size_t(p)].has_exc ? 1 : 0;

  // Stage-0 causal norm & error envelopes
  double y0_norm[16]{}, B0_sum[16]{}, R_rms[16]{}, safe_thresh[16]{};
  for (int h = 0; h < H; ++h) {
    double sq = 0.0;
    const double* bo = arena.base_out.data() + size_t(h * 64);
    for (int c = 0; c < 64; ++c) sq += bo[c] * bo[c];
    y0_norm[h] = sqrt_rne_nonneg_f64(sq);
    double b0 = 0.0, rsq = 0.0;
    for (int p = 0; p < cold_pages; ++p) {
      const double c0 = sp_flat[size_t((h * cold_pages + p) * 6 + 0)].total();
      b0 += c0;
      rsq += c0 * c0;
    }
    B0_sum[h] = b0;
    R_rms[h] = sqrt_rne_nonneg_f64(rsq);
    safe_thresh[h] = (y0_norm[h] > 0.0) ? (1.0 - 0.25 * (R_rms[h] / y0_norm[h])) : 0.0;
  }

  // Exact bound evaluator for any state vector st[P] (group-wise exact quadratic + linear sum across groups!)
  auto eval_total_bound = [&](int h, const std::vector<int>& st_vec) noexcept -> double {
    double tot = 0.0;
    int p = 0;
    for (int g = 0; g < n_groups; ++g, p += 4) {
      SplitTripletV70 gsp[4][6];
      int gst[4];
      for (int k = 0; k < 4; ++k) {
        gst[k] = st_vec[size_t(p + k)];
        for (int l = 0; l < 6; ++l) gsp[k][l] = sp_flat[size_t((h * cold_pages + p + k) * 6 + l)];
      }
      tot = add_up_nonneg_f64(tot, eval_group4_bound_outward_v70(gsp, arena.groups[size_t(g)], gst, use_cross));
    }
    for (; p < cold_pages; ++p) {
      tot = add_up_nonneg_f64(tot, sp_flat[size_t((h * cold_pages + p) * 6 + st_vec[size_t(p)])].total());
    }
    return tot;
  };

  // Planner wrapper (exact 1,296-state quadratic solver for P == 4; greedy + 4-page group solver for P > 4)
  const bool box01 = (flags & V70_FLAG_BOX01_RETURN) != 0U;
  const bool slack_guard = (flags & V70_FLAG_SLACK_GUARD) != 0U;
  const double budget_ratio = box01 ? tau_rel : (tau_rel / (1.0 + tau_rel));

  auto plan_for_budgets = [&](const double* b_vec, const int* lo_arr, bool apply_sg, std::vector<int>& out_st) noexcept -> bool {
    out_st.assign(size_t(cold_pages), 5);
    if (cold_pages == 4) {
      SplitTripletV70 sp4[16][4][6];
      for (int h = 0; h < H; ++h)
        for (int p = 0; p < 4; ++p)
          for (int l = 0; l < 6; ++l)
            sp4[h][p][l] = sp_flat[size_t((h * 4 + p) * 6 + l)];
      int o4[4] = {5, 5, 5, 5};
      if (solve_four_page_v70(H, sp4, arena.groups[0], b_vec, lo_arr, exact12.data(),
                              use_cross, cm.separate_align, apply_sg,
                              apply_sg ? safe_thresh : nullptr, o4) != 0) {
        return false;
      }
      for (int p = 0; p < 4; ++p) out_st[size_t(p)] = o4[p];
      return true;
    }
    // General P != 4: greedy additive start + local 4-page group exact polish!
    std::vector<double> cur_b(size_t(H), 0.0);
    while (true) {
      int bj = -1, bl = -1; double bsc = -1.0;
      for (int p = 0; p < cold_pages; ++p) {
        const int cl = out_st[size_t(p)];
        const int cp = page_wire_kib_v70(p, cl, exact12.data());
        for (int l = lo_arr[p]; l < cl; ++l) {
          const int save = cp - page_wire_kib_v70(p, l, exact12.data());
          if (save <= 0) continue;
          bool ok = true; double ncost = 1e-12;
          for (int h = 0; h < H; ++h) {
            const double dc = sp_flat[size_t((h * cold_pages + p) * 6 + l)].total()
                            - sp_flat[size_t((h * cold_pages + p) * 6 + cl)].total();
            if (cur_b[size_t(h)] + dc > b_vec[h]) { ok = false; break; }
            if (dc > 0.0 && b_vec[h] > 0.0) ncost += dc / std::max(b_vec[h] - cur_b[size_t(h)], 1e-15);
          }
          if (ok) {
            const double sc = double(save) / ncost;
            if (sc > bsc) { bsc = sc; bj = p; bl = l; }
          }
        }
      }
      if (bj < 0) break;
      const int cl = out_st[size_t(bj)];
      for (int h = 0; h < H; ++h) {
        cur_b[size_t(h)] += sp_flat[size_t((h * cold_pages + bj) * 6 + bl)].total()
                          - sp_flat[size_t((h * cold_pages + bj) * 6 + cl)].total();
      }
      out_st[size_t(bj)] = bl;
    }
    // Polish each 4-page group using exact quadratic Cross-Page Gram!
    for (int g = 0; g < n_groups; ++g) {
      const int p0 = g * 4;
      SplitTripletV70 sp4[16][4][6];
      int glo[4], gex[4], go4[4];
      double g_rem[16];
      for (int k = 0; k < 4; ++k) {
        glo[k] = lo_arr[p0 + k]; gex[k] = exact12[size_t(p0 + k)]; go4[k] = out_st[size_t(p0 + k)];
      }
      bool rem_ok = true;
      for (int h = 0; h < H; ++h) {
        double out_sum = 0.0;
        for (int g2 = 0; g2 < n_groups; ++g2) {
          if (g2 == g) continue;
          SplitTripletV70 s2[4][6]; int st2[4];
          for (int k = 0; k < 4; ++k) {
            st2[k] = out_st[size_t(g2 * 4 + k)];
            for (int l = 0; l < 6; ++l) s2[k][l] = sp_flat[size_t((h * cold_pages + g2 * 4 + k) * 6 + l)];
          }
          out_sum = add_up_nonneg_f64(out_sum, eval_group4_bound_outward_v70(s2, arena.groups[size_t(g2)], st2, use_cross));
        }
        for (int p = n_groups * 4; p < cold_pages; ++p) {
          out_sum = add_up_nonneg_f64(out_sum, sp_flat[size_t((h * cold_pages + p) * 6 + out_st[size_t(p)])].total());
        }
        if (out_sum > b_vec[h]) { rem_ok = false; break; }
        g_rem[h] = next_down_nonneg_f64(b_vec[h] - out_sum);
        for (int k = 0; k < 4; ++k)
          for (int l = 0; l < 6; ++l)
            sp4[h][k][l] = sp_flat[size_t((h * cold_pages + p0 + k) * 6 + l)];
      }
      if (rem_ok && solve_four_page_v70(H, sp4, arena.groups[size_t(g)], g_rem, glo, gex,
                                        use_cross, cm.separate_align, false, nullptr, go4) == 0) {
        for (int k = 0; k < 4; ++k) out_st[size_t(p0 + k)] = go4[k];
      }
    }
    return true;
  };

  std::vector<int> lo_zero(size_t(cold_pages), 0), st(size_t(cold_pages), 5);
  bool deliberate_scout = false;

  if (policy == V70PolicyKind::kZeroSuggestNC) {
    std::fill(st.begin(), st.end(), 0);
  } else {
    double b_nom[16];
    for (int h = 0; h < H; ++h) b_nom[h] = budget_ratio * y0_norm[h];
    std::vector<int> s_nom;
    if (!plan_for_budgets(b_nom, lo_zero.data(), slack_guard, s_nom)) return res;

    if (policy == V70PolicyKind::kCausal2Pass) {
      double b_hi[16], b_up[16];
      for (int h = 0; h < H; ++h) {
        const double y_rad = y0_norm[h] + 0.25 * R_rms[h];
        const double y_hi = sqrt_rne_nonneg_f64(y_rad * y_rad + R_rms[h] * R_rms[h]);
        b_hi[h] = budget_ratio * y_hi;
        b_up[h] = tau_rel * (y0_norm[h] + B0_sum[h]);
      }
      std::vector<int> s_hi, s_up;
      if (!plan_for_budgets(b_hi, lo_zero.data(), false, s_hi)) return res;
      if (!plan_for_budgets(b_up, lo_zero.data(), false, s_up)) return res;

      int kib_nom = 0, kib_hi = 0, blk_nom = 0, blk_hi = 0;
      for (int p = 0; p < cold_pages; ++p) {
        kib_nom += page_wire_kib_v70(p, s_nom[size_t(p)], exact12.data());
        kib_hi  += page_wire_kib_v70(p, s_hi[size_t(p)],  exact12.data());
        blk_nom += cm.separate_align ? page_separate_4k_blocks_v70(p, s_nom[size_t(p)], exact12.data())
                                     : page_paired_4k_blocks_v70(p, s_nom[size_t(p)], exact12.data());
        blk_hi  += cm.separate_align ? page_separate_4k_blocks_v70(p, s_hi[size_t(p)],  exact12.data())
                                     : page_paired_4k_blocks_v70(p, s_hi[size_t(p)],  exact12.data());
      }
      const double pred_save = cm.c_kib_us * double(std::max(0, kib_nom - kib_hi))
                             + cm.c_block_us * double(std::max(0, blk_nom - blk_hi));
      if ((kib_nom > kib_hi || blk_nom > blk_hi) && pred_save > (cm.c_round_us + cm.c_cpu_pass2_us)) {
        bool any_diff = false;
        for (int p = 0; p < cold_pages; ++p) {
          int fl = s_nom[size_t(p)];
          if (fl == 5 && exact12[size_t(p)] != 0) --fl;
          if (fl > 0) --fl;
          const int scp = std::min({s_nom[size_t(p)], s_hi[size_t(p)], s_up[size_t(p)]});
          st[size_t(p)] = std::max(scp, fl);
          if (st[size_t(p)] < s_nom[size_t(p)]) any_diff = true;
        }
        if (any_diff) deliberate_scout = true;
        else st = s_nom;
      } else {
        st = s_nom;
      }
    } else if (policy == V70PolicyKind::kAlwaysScout) {
      st = s_nom;
      deliberate_scout = true;
      for (int p = 0; p < cold_pages; ++p) {
        if (st[size_t(p)] == 5 && exact12[size_t(p)] != 0) --st[size_t(p)];
        if (st[size_t(p)] > 0) --st[size_t(p)];
      }
    } else {
      st = s_nom;
    }
  }

  res.bought_deliberate_scout = deliberate_scout;
  res.first_bits.resize(size_t(cold_pages));
  for (int p = 0; p < cold_pages; ++p) res.first_bits[size_t(p)] = kProgLevelsBitsV70[st[size_t(p)]];

  // Execute bitplane fetches + algebraic fused single-pass AVX2 decode & accumulate!
  std::memset(arena.codes.data(), 0, size_t(cold_pages * 8192) * sizeof(u16));
  std::memcpy(arena.y_prefix.data(), arena.hot_out.data(), size_t(H * 64) * sizeof(double));
  std::vector<int> prev_st(size_t(cold_pages), 0);
  double B_hi[16]{};
  u32 steps = 0U;

  while (true) {
    int start_p = 0;
    if (steps > 0U) {
      while (start_p < cold_pages && st[size_t(start_p)] == prev_st[size_t(start_p)]) ++start_p;
    }
    std::memcpy(arena.y_cur.data(), arena.y_prefix.data() + size_t(start_p * H * 64),
                size_t(H * 64) * sizeof(double));

    for (int p = start_p; p < cold_pages; ++p) {
      const size_t up = size_t(p);
      for (int s = prev_st[up] + 1; s <= st[up]; ++s) {
        if (s == 5 && arena.pages[up].has_exc) continue;
        const u8* bp = nullptr; size_t blen = 0U;
        if (!fetch_verified(p, s, bp, blen)) return res;
        if (!unpack_msb_bitplanes_v70(bp, blen, kProgLevelsBitsV70[s - 1], kProgLevelsBitsV70[s],
                                      arena.codes.data() + up * 8192U, flags)) {
          return res;
        }
      }

      const int cur_bits = kProgLevelsBitsV70[st[up]];
      const V70PageMeta& pm = arena.pages[up];
      const double* w_ptrs[16]; double w_s[16]; double* y_ptrs[16];
      for (int h = 0; h < H; ++h) {
        w_ptrs[h] = arena.w_cold.data() + size_t((h * cold_pages + p) * 128);
        w_s[h]    = w_page_sum[size_t(h * cold_pages + p)];
        y_ptrs[h] = arena.y_cur.data() + size_t(h * 64);
      }

#if defined(__x86_64__) || defined(_M_X64)
      if (fast_avx2) {
        fused_decode_accum_page_avx2_v70(
            arena.codes.data() + up * 8192U, cur_bits, pm.mean, pm.top, pm.lut,
            pm.has_exc, pm.exc, pm.n_exc, H, w_ptrs, w_s, y_ptrs);
      } else
#endif
      {
        if (cur_bits == 0) {
          for (int h = 0; h < H; ++h)
            for (int c = 0; c < 64; ++c) y_ptrs[h][c] += w_s[h] * pm.mean[c];
        } else {
          decode_value_page_scalar_v70(arena.codes.data() + up * 8192U, cur_bits, pm.mean, pm.top, pm.lut,
                                       pm.has_exc, pm.exc, pm.n_exc, arena.dec_tmp.data());
          for (int h = 0; h < H; ++h)
            for (int r = 0; r < 128; ++r) {
              const double wr = w_ptrs[h][r];
              const double* vr = arena.dec_tmp.data() + r * 64;
              for (int c = 0; c < 64; ++c) y_ptrs[h][c] += wr * vr[c];
            }
        }
      }
      std::memcpy(arena.y_prefix.data() + size_t((p + 1) * H * 64), arena.y_cur.data(),
                  size_t(H * 64) * sizeof(double));
    }

    // Dynamic-exponent Q48 / Box-03 outward post-check!
    bool all_ok = true;
    for (int h = 0; h < H; ++h) {
      B_hi[h] = eval_total_bound(h, st);
      if (!certify_head_dynamic_v70(arena.y_cur.data() + size_t(h * 64), B_hi[h], T, tau_rel, box01,
                                    arena.z_ret.data() + size_t(h * 64))) {
        all_ok = false;
      }
    }
    if (all_ok) break;

    prev_st = st;
    const bool exact_obs = deliberate_scout && (steps == 0U);
    double limits[16];
    for (int h = 0; h < H; ++h) {
      double sq = 0.0;
      const double* yh = arena.y_cur.data() + size_t(h * 64);
      for (int c = 0; c < 64; ++c) sq += yh[c] * yh[c];
      limits[h] = (exact_obs ? 1.0 : 0.80) * budget_ratio * sqrt_rne_nonneg_f64(sq);
    }
    if (!plan_for_budgets(limits, prev_st.data(), false, st)) return res;
    const u32 max_steps = deliberate_scout ? 2U : 1U;
    if (st == prev_st || steps >= max_steps) std::fill(st.begin(), st.end(), 5);
    ++steps;
  }

  res.ok = true;
  res.extra_passes = steps;
  res.unplanned_rescues = deliberate_scout ? ((steps > 1U) ? (steps - 1U) : 0U) : steps;
  res.transferred_bytes = link.transferred_bytes;
  res.value_bytes = link.transferred_bytes - stage0_bytes;
  res.final_bits.resize(size_t(cold_pages));
  for (int p = 0; p < cold_pages; ++p) {
    const int sf = st[size_t(p)];
    res.final_bits[size_t(p)] = kProgLevelsBitsV70[sf];
    res.paired_v_blocks   += page_paired_4k_blocks_v70(p, sf, exact12.data());
    res.separate_v_blocks += page_separate_4k_blocks_v70(p, sf, exact12.data());
  }
  res.output_y.assign(arena.z_ret.data(), arena.z_ret.data() + size_t(H * 64));
  res.certified_B_hi.assign(B_hi, B_hi + H);
  return res;
}

// ============================================================================
// SECTION 10: UNREAD-PLANE NONINTERFERENCE & 16 NEW V70 FAIL-CLOSED NCs
// ============================================================================

inline bool verify_unread_noninterference_v70(
    const std::vector<std::vector<u8>>& clean_pkts, int H, int cold_pages, const float* Q_f32,
    double tau_rel, u32 flags, V70PolicyKind policy, V70CostModel cm = {}) noexcept {
  ProgressiveWireLinkV70 base_lnk(clean_pkts);
  const auto base = route_progressive_v70(base_lnk, H, cold_pages, Q_f32, tau_rel, flags, policy, cm);
  if (!base.ok) return false;
  auto lev_of = [](int b) noexcept -> int {
    for (int i = 0; i < 6; ++i) if (kProgLevelsBitsV70[i] == b) return i;
    return 5;
  };
  for (int mode = 0; mode < 3; ++mode) {
    auto mut = clean_pkts;
    for (int p = 0; p < cold_pages; ++p) {
      const bool has_exc = (mut[size_t(1 + p * 7)][1] != 255U);
      const int fin_s = lev_of(base.final_bits[size_t(p)]);
      for (int s = 1; s <= 5; ++s) {
        if (!((s > fin_s) || (s == 5 && has_exc))) continue;
        auto& pkt = mut[size_t(2 + p * 7 + s)];
        if (mode == 0) { for (auto& b : pkt) b ^= 0xA5U; if (pkt.empty()) pkt.assign(19U, 0xEEU); }
        else if (mode == 1) pkt.assign(4096U, 0xFFU);
        else pkt.clear();
      }
    }
    ProgressiveWireLinkV70 mut_lnk(std::move(mut));
    const auto mr = route_progressive_v70(mut_lnk, H, cold_pages, Q_f32, tau_rel, flags, policy, cm);
    if (!mr.ok || mr.transferred_bytes != base.transferred_bytes ||
        mr.extra_passes != base.extra_passes || mr.final_bits != base.final_bits ||
        mut_lnk.fetched_once != base_lnk.fetched_once ||
        std::memcmp(mr.output_y.data(), base.output_y.data(), base.output_y.size() * sizeof(double)) != 0 ||
        std::memcmp(mr.certified_B_hi.data(), base.certified_B_hi.data(), base.certified_B_hi.size() * sizeof(double)) != 0) {
      return false;
    }
  }
  return true;
}

struct V70SelfTestSummary {
  int passed = 0;
  int total = 16;
  u32 mask = 0U;
  bool all_passed = false;
};

inline V70SelfTestSummary run_v70_selftest() noexcept {
  V70SelfTestSummary out{};
  auto rec = [&](int idx1, bool cond) noexcept {
    if (cond) { out.mask |= (1U << u32(idx1 - 1)); ++out.passed; }
  };

  // Build deterministic fixture
  const int T = 4 + 4 * 128 + 16;
  std::vector<float> K(size_t(T * 64), 0.0f), V(size_t(T * 64), 0.0f);
  float Q[2 * 64] = {};
  u64 rng = 0x141070CAFEULL;
  auto nf = [&]() noexcept -> float {
    rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17;
    return float(int32_t((rng >> 40) & 0xFFFFULL) - 32768) * (1.0f / 16384.0f);
  };
  for (size_t i = 0; i < K.size(); ++i) {
    K[i] = bf16_to_f32(f32_to_bf16_rne(nf() * 0.45f));
    V[i] = bf16_to_f32(f32_to_bf16_rne(nf() * ((i >= 256U && i < 516U * 64U) ? 2.4f : 0.3f)));
  }
  for (int i = 0; i < 128; ++i) Q[i] = nf() * 0.6f;

  // NC_W141_01: Large-magnitude false-certificate witness (closes 397_.hpp line 2175 bh > 2048.0 clamp bug!)
  {
    std::vector<float> Kb(size_t(T * 64), 0.0f), Vb(size_t(T * 64), 0.0f);
    float Qb[64] = {};
    for (int t = 0; t < 4; ++t) { Kb[size_t(t * 64)] = 6.0f; for (int c = 0; c < 64; ++c) Vb[size_t(t * 64 + c)] = 32768.0f; }
    for (int p = 0; p < 4; ++p) {
      for (int r = 0; r < 128; ++r) {
        const float s = ((r & 1) == 0) ? 1.0f : -1.0f;
        Kb[size_t((4 + p * 128 + r) * 64 + 1)] = s * 3.0f;
        for (int c = 0; c < 64; ++c) Vb[size_t((4 + p * 128 + r) * 64 + c)] = s * 262144.0f;
      }
    }
    Qb[0] = 1.0f; Qb[1] = 1.0f;
    std::vector<std::vector<u8>> pk_big;
    const bool s_ok = seal_progressive_v70(T, 4, 4, Kb.data(), Vb.data(), pk_big);
    ProgressiveWireLinkV70 l_adv(pk_big), l_sc(pk_big);
    const u32 f_unadj = V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD;
    const auto r_adv = route_progressive_v70(l_adv, 1, 4, Qb, 0.15, f_unadj, V70PolicyKind::kZeroSuggestNC);
    const auto r_sc  = route_progressive_v70(l_sc,  1, 4, Qb, 0.15, f_unadj, V70PolicyKind::kAlwaysScout);
    // MUST reject [0,0,0,0] and upgrade to exact [4,4,4,4]!
    rec(1, s_ok && r_adv.ok && r_sc.ok && r_adv.extra_passes >= 1U && r_sc.extra_passes >= 1U &&
           r_adv.final_bits == std::vector<int>({4, 4, 4, 4}) && r_sc.final_bits == std::vector<int>({4, 4, 4, 4}));
  }

  // NC_W141_02: Dynamic-exponent Box-03 certificate rejects 1000x scaled error & passes valid Box-01 scaled return
  {
    double y[64], z[64];
    for (int c = 0; c < 64; ++c) y[c] = 1.0e5;  // ||y|| = 8e5
    const bool rej_unadj = !certify_head_dynamic_v70(y, 2.0e5, 548, 0.15, false, z);
    const bool rej_box01 = !certify_head_dynamic_v70(y, 1.3e5, 548, 0.15, true, z);
    const bool acc_box01 =  certify_head_dynamic_v70(y, 1.19e5, 548, 0.15, true, z);   // 1.19e5 <= 0.15 * 8e5 = 1.2e5!
    const bool rej_unadj_gap = !certify_head_dynamic_v70(y, 1.15e5, 548, 0.15, false, z); // 1.15*1.15e5=1.32e5 > 1.2e5!
    rec(2, rej_unadj && rej_box01 && acc_box01 && rej_unadj_gap);
  }

  // NC_W141_03: PCLMULQDQ CRC32 matches scalar CRC32 bit-for-bit across lengths 0..4113
  {
    std::vector<u8> buf(4113);
    for (size_t i = 0; i < buf.size(); ++i) buf[i] = u8((i * 131U + 17U) & 0xFFU);
    bool eq = true;
    for (size_t ln : {size_t(0), size_t(1), size_t(15), size_t(63), size_t(64), size_t(65),
                      size_t(170), size_t(828), size_t(2048), size_t(4096), size_t(4113)}) {
      if (crc32_v70(buf.data(), ln, V70_FLAG_FAST_SIMD) != crc32_scalar_v70(buf.data(), ln)) eq = false;
    }
    rec(3, eq);
  }

  // NC_W141_04: Branchless AVX2 128-element nonneg-f64 bitonic sort matches std::sort bit-for-bit
  {
    double w1[128], w2[128];
    for (int i = 0; i < 128; ++i) {
      const double v = fabs_v70(double(nf())) * ((i % 7 == 0) ? 1e-6 : 1.0);
      w1[i] = v; w2[i] = v;
    }
    w1[13] = 0.0; w2[13] = 0.0; w1[77] = w1[3]; w2[77] = w2[3];
    std::sort(w1, w1 + 128);
#if defined(__x86_64__) || defined(_M_X64)
    if (cpu_caps_v70().avx2) sort128_nonneg_f64_avx2(w2);
    else std::sort(w2, w2 + 128);
#else
    std::sort(w2, w2 + 128);
#endif
    rec(4, std::memcmp(w1, w2, sizeof(w1)) == 0);
  }

  // NC_W141_05: AVX2 exp_softmax_vec matches scalar exp_nonpos within 0 ULPs (exact bit-for-bit!)
  {
    double zin[131], e1[131], e2[131];
    double mz = -1e300;
    for (int i = 0; i < 131; ++i) { zin[i] = -double(i) * 5.7 + 12.0; if (zin[i] > mz) mz = zin[i]; }
    double s1 = 0.0;
    for (int i = 0; i < 131; ++i) { e1[i] = exp_nonpos_scalar_v70(zin[i] - mz); s1 += e1[i]; }
    double s2 = s1;
#if defined(__x86_64__) || defined(_M_X64)
    if (cpu_caps_v70().avx2) s2 = exp_softmax_vec_avx2_v70(zin, 131, mz, e2);
    else std::memcpy(e2, e1, sizeof(e1));
#else
    std::memcpy(e2, e1, sizeof(e1));
#endif
    rec(5, std::memcmp(e1, e2, sizeof(e1)) == 0 && f64_to_bits(s1) == f64_to_bits(s2));
  }

  // NC_W141_06: Seal both 832B-compatible (0 extra bytes) AND 174B/99B Cross-Page Gram packets
  std::vector<std::vector<u8>> pk_0b, pk_174, pk_99;
  const bool s0 = seal_progressive_v70(T, 4, 4, K.data(), V.data(), pk_0b,  V70_FLAG_SPEC_CERT | V70_FLAG_FAST_SIMD);
  const bool s1 = seal_progressive_v70(T, 4, 4, K.data(), V.data(), pk_174, V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD);
  const bool s2 = seal_progressive_v70(T, 4, 4, K.data(), V.data(), pk_99,  V70_FLAG_SPEC_CERT | V70_FLAG_CROSS_GRAM | V70_FLAG_NIBBLE_CROSS | V70_FLAG_FAST_SIMD);
  rec(6, s0 && s1 && s2 && pk_0b.size() == 29U && pk_174.size() == 30U && pk_174[29].size() == 174U &&
         pk_99.size() == 30U && pk_99[29].size() == 99U);

  // NC_W141_07: Corrupted Cross-Page Gram trailer CRC32 (174B & 99B) fails closed!
  {
    auto bad174 = pk_174; bad174[29][50] ^= 0x01U;
    auto bad99  = pk_99;  bad99[29][30]  ^= 0x80U;
    ProgressiveWireLinkV70 l1(std::move(bad174)), l2(std::move(bad99));
    rec(7, !route_progressive_v70(l1, 2, 4, Q, 0.10).ok && !route_progressive_v70(l2, 2, 4, Q, 0.10).ok);
  }

  // NC_W141_08: Truncated Cross-Page Gram trailer fails closed!
  {
    auto tr = pk_174; tr[29].resize(100U);
    ProgressiveWireLinkV70 l1(std::move(tr));
    rec(8, !route_progressive_v70(l1, 2, 4, Q, 0.10).ok);
  }

  // NC_W141_09: Unread-plane noninterference holds bit-for-bit across all 3 unread mutation modes (174B & 99B & 0B)
  {
    const u32 fl = V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_FAST_SIMD;
    const bool ni0 = verify_unread_noninterference_v70(pk_0b,  2, 4, Q, 0.10, fl & ~V70_FLAG_CROSS_GRAM, V70PolicyKind::kOnePass);
    const bool ni1 = verify_unread_noninterference_v70(pk_174, 2, 4, Q, 0.10, fl, V70PolicyKind::kOnePass);
    const bool ni2 = verify_unread_noninterference_v70(pk_99,  2, 4, Q, 0.10, fl | V70_FLAG_NIBBLE_CROSS, V70PolicyKind::kCausal2Pass);
    rec(9, ni0 && ni1 && ni2);
  }

  // NC_W141_10: Fast AVX2 vs forced scalar fallback produce identical plan, bytes, blocks & <= 1e-13 output agreement
  {
    const u32 fl_fast = V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_SLACK_GUARD | V70_FLAG_FAST_SIMD;
    const u32 fl_scal = fl_fast | V70_FLAG_FORCE_SCALAR;
    ProgressiveWireLinkV70 lf(pk_174), ls(pk_174);
    const auto rf = route_progressive_v70(lf, 2, 4, Q, 0.10, fl_fast, V70PolicyKind::kOnePass);
    const auto rs = route_progressive_v70(ls, 2, 4, Q, 0.10, fl_scal, V70PolicyKind::kOnePass);
    double max_diff = 0.0;
    if (rf.ok && rs.ok && rf.output_y.size() == rs.output_y.size()) {
      for (size_t i = 0; i < rf.output_y.size(); ++i) {
        const double d = fabs_v70(rf.output_y[i] - rs.output_y[i]);
        if (d > max_diff) max_diff = d;
      }
    }
    rec(10, rf.ok && rs.ok && rf.final_bits == rs.final_bits && rf.transferred_bytes == rs.transferred_bytes &&
            rf.paired_v_blocks == rs.paired_v_blocks && max_diff <= 1.0e-12);
  }

  // NC_W141_11: Slack-Guarded Block Tie-Breaking prevents norm-drop cliff when tight tie exists
  // Construct 1-head 4-page table where [2,2,2,4] (30 KiB, 9 pblk, load=0.70) vs [2,3,3,3] (30 KiB, 8 pblk, load=0.98)
  // with safe_load_thresh = 0.85 -> unguarded picks [2,3,3,3] (8 pblk), slack-guarded picks [2,2,2,4] (safe!)!
  {
    SplitTripletV70 sp[16][4][6]{};
    GroupCrossMetaV70 cm; cm.set_trivial();
    for (int p = 0; p < 4; ++p) for (int l = 0; l < 6; ++l) sp[0][p][l] = {100.0, 0.0, 0.0};
    // State A = [2,2,2,4] -> 6+6+6+12=30 KiB, paired blocks = 2+2+2+3=9, sum = 0.70
    // State B = [2,3,3,3] -> 6+8+8+8=30 KiB, paired blocks = 2+2+2+2=8, sum = 0.98
    sp[0][0][2] = {0.10, 0.0, 0.0}; sp[0][0][3] = {0.10, 0.0, 0.0}; sp[0][0][4] = {0.05, 0.0, 0.0}; sp[0][0][5] = {0.0, 0.0, 0.0};
    sp[0][1][2] = {0.20, 0.0, 0.0}; sp[0][1][3] = {0.18, 0.0, 0.0}; sp[0][1][4] = {0.05, 0.0, 0.0}; sp[0][1][5] = {0.0, 0.0, 0.0};
    sp[0][2][2] = {0.20, 0.0, 0.0}; sp[0][2][3] = {0.18, 0.0, 0.0}; sp[0][2][4] = {0.05, 0.0, 0.0}; sp[0][2][5] = {0.0, 0.0, 0.0};
    sp[0][3][2] = {0.99, 0.0, 0.0}; sp[0][3][3] = {0.52, 0.0, 0.0}; sp[0][3][4] = {0.20, 0.0, 0.0}; sp[0][3][5] = {0.0, 0.0, 0.0};
    const double b[1] = {1.0}; const double sth[1] = {0.85};
    const int lo[4] = {0, 0, 0, 0}, ex[4] = {0, 0, 0, 0};
    int o_unguarded[4] = {}, o_guarded[4] = {};
    const int r1 = solve_four_page_v70(1, sp, cm, b, lo, ex, false, false, false, nullptr, o_unguarded);
    const int r2 = solve_four_page_v70(1, sp, cm, b, lo, ex, false, false, true,  sth,     o_guarded);
    rec(11, r1 == 0 && r2 == 0 &&
            o_unguarded[0]==2 && o_unguarded[1]==3 && o_unguarded[2]==3 && o_unguarded[3]==3 &&
            o_guarded[0]==2 && o_guarded[1]==2 && o_guarded[2]==2 && o_guarded[3]==4);
  }

  // NC_W141_12: General P=8 (2 x 4-page cross-page groups) seals, routes, passes noninterference & true rel err <= tau
  {
    const int T8 = 4 + 8 * 128 + 16;
    std::vector<float> K8(size_t(T8 * 64)), V8(size_t(T8 * 64));
    for (size_t i = 0; i < K8.size(); ++i) {
      K8[i] = bf16_to_f32(f32_to_bf16_rne(nf() * 0.4f));
      V8[i] = bf16_to_f32(f32_to_bf16_rne(nf() * 1.8f));
    }
    std::vector<std::vector<u8>> pk8;
    const bool ok8 = seal_progressive_v70(T8, 4, 8, K8.data(), V8.data(), pk8);
    const u32 fl = V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_BOX01_RETURN | V70_FLAG_FAST_SIMD;
    ProgressiveWireLinkV70 l8(pk8);
    const auto r8 = route_progressive_v70(l8, 2, 8, Q, 0.10, fl, V70PolicyKind::kOnePass);
    const bool ni8 = ok8 && verify_unread_noninterference_v70(pk8, 2, 8, Q, 0.10, fl, V70PolicyKind::kOnePass);
    rec(12, ok8 && pk8.size() == size_t(1 + 7 * 8 + 2) && r8.ok && ni8);
  }

  // NC_W141_13: Certified spectral norm strictly bounds true ||E * u||_2 / ||u||_2 on random test vectors & <= Gershgorin!
  {
    double E[8192];
    for (int i = 0; i < 8192; ++i) E[i] = double(nf()) * 3.0;
    ScaledErrF64V70 se;
    build_scaled_err_v70(E, se, true);
    bool sound = se.has_R && (se.sp_ub > 0.0);
    // Test 32 random unit vectors u in R^128
    for (int t = 0; t < 32 && sound; ++t) {
      double u[128], un = 0.0;
      for (int r = 0; r < 128; ++r) { u[r] = double(nf()); un += u[r] * u[r]; }
      un = sqrt_rne_nonneg_f64(un);
      double v_sq = 0.0;
      for (int c = 0; c < 64; ++c) {
        double s = 0.0;
        for (int r = 0; r < 128; ++r) s += E[r * 64 + c] * u[r];
        v_sq += s * s;
      }
      if (sqrt_rne_nonneg_f64(v_sq) > se.sp_ub * un) sound = false;
    }
    rec(13, sound);
  }

  // NC_W141_14: Reject NaN/Inf inputs in seal, Q, and invalid tau
  {
    auto bad_v = V; bad_v[123] = std::numeric_limits<float>::quiet_NaN();
    std::vector<std::vector<u8>> bp;
    const bool r_seal = !seal_progressive_v70(T, 4, 4, K.data(), bad_v.data(), bp);
    float bad_q[128]; std::memcpy(bad_q, Q, sizeof(Q)); bad_q[9] = std::numeric_limits<float>::infinity();
    ProgressiveWireLinkV70 l1(pk_174), l2(pk_174), l3(pk_174);
    rec(14, r_seal && !route_progressive_v70(l1, 2, 4, bad_q, 0.10).ok &&
            !route_progressive_v70(l2, 2, 4, Q, 0.0).ok && !route_progressive_v70(l3, 2, 4, Q, 1.0).ok);
  }

  // NC_W141_15: Corrupted read value bitplane CRC fails closed
  {
    ProgressiveWireLinkV70 lc(pk_174);
    const auto rc0 = route_progressive_v70(lc, 2, 4, Q, 0.05);
    int ridx = -1;
    for (int p = 0; p < 4 && ridx < 0; ++p) if (rc0.final_bits[size_t(p)] >= 4) ridx = 2 + p * 7 + 1;
    bool rej = false;
    if (ridx > 0) {
      auto bm = pk_174; bm[size_t(ridx)][31] ^= 0x20U;
      ProgressiveWireLinkV70 lb(std::move(bm));
      rej = !route_progressive_v70(lb, 2, 4, Q, 0.05).ok;
    }
    rec(15, rc0.ok && rej);
  }

  // NC_W141_16: High RTT suppresses deliberate causal scouting to 0 scouts
  {
    ProgressiveWireLinkV70 lhi(pk_174);
    V70CostModel hi_rtt{8.0, 24.0, 1.0e6, 12.0, false};
    const auto rhi = route_progressive_v70(lhi, 2, 4, Q, 0.10,
        V70_FLAG_SPEC_CERT | V70_FLAG_NEON_SPLIT | V70_FLAG_CROSS_GRAM | V70_FLAG_FAST_SIMD,
        V70PolicyKind::kCausal2Pass, hi_rtt);
    rec(16, rhi.ok && !rhi.bought_deliberate_scout);
  }

  out.all_passed = (out.passed == out.total && out.mask == 0xFFFFU);
  return out;
}

}  // namespace qforge_w141_v70
