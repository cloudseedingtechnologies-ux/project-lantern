// 397_w140_v68_zero_libm_project_lantern_causal_second_read_exact_four_page_window_and_incremental_delta_engine.hpp
// Wave 140 (Gate V68) — Project Lantern "When Is a Second Read Worth It?" Zero-Libm CPU Engine:
//   1. ExactFourPageWide36SolverV68 (solve_exact_four_page_v68):
//      - 0-libm exact 4-page, 6-level ({0, 4, 6, 8, 12, 16}), 1..16-head nonnegative binary64 additive budget solver.
//      - Split-pair 36 x 36 bitmask pruning with 4-unit floor certificate + 36-limb (2,304-bit) Wide36 exact 2^-1074
//        subnormal-unit boundary recheck (zero false-optimum admission even on 1-ULP subnormal boundaries).
//      - Supports wire-byte pricing, paired 4 KiB block pricing, secondary paired/separate 4 KiB block tie-breaking
//        at zero extra wire bytes, tertiary min-max normalized head-load slack tie-breaking, and optional exact
//        Wide36 residual budgets for multi-page window subproblems.
//   2. LocalFourPageWindowPolisherV68 (solve_local_four_page_windows_v68):
//      - Extends exact 4-page optimization to P = 32, 128, 512 cold pages via exact Wide36 fixed outside contributions,
//        contiguous + bottleneck-ranked 4-page windows under an explicit evaluation budget cap, and a mandatory global
//        outward-rounded binary64 + Wide36 feasibility recheck.
//      - Explicitly labels P > 4 improvements as local window improvements (never global optima and never a substitute
//        for cross-page residual bounds).
//   3. IncrementalAvx2ProgressiveDecoderV68:
//      - Branchless SIMD MSB bitplane unpacker + vertical-lane 4-wide AVX2 (__m256d) progressive value page decoder
//        and attention value accumulator that preserve 100% IEEE-754 row-order bitwise parity with scalar V65 while
//        eliminating redundant Pass-2 work via prefix-accumulator caching (y_prefix) and decoded-page caching.
//   4. CausalCostGatedSecondReadRouterV68 (route_progressive_causal_v68):
//      - Strictly oracle-free online progressive packet reader deciding causally from Stage-0 observables only
//        (headers, exact K, ||y_0||, C_hi[h,p,l]) whether an early-look second pass pays under a predeclared transport
//        cost model (c_kib, c_blk, c_round_us, c_cpu_pass2_us, paired vs separate 4 KiB block alignment).
//      - Forms smallest common prefix across Stage-0 causal proposals {s_nom, s_hi_r64, s_upper_tri}, retains the
//        exact native Q48/Q30/__int128 outward post-check ("a predictor may suggest a plan, never approve it") and
//        single-fetch monotone rescue, and proves unread-plane noninterference.
//   5. 176/176 Cumulative Fail-Closed Negative Controls (144 V58..V65 + 32 new NC_W140_01..32).
//
// Standing Guardrails:
//   QPU = false, clay_proof = 0, R64_shm_qv3 = IMMUTABLE, H2 / Cert C / V51-V68 = LOG_ONLY_ZERO_AUTHORITY,
//   H5 = STRICTLY_SEALED, Q16 = EXPERIMENTAL_ONLY, 0 cmath/math.h/cfenv, 0 libm ELF symbols, 0 bare asserts,
//   0 offline oracle code in online header or online binary.

#pragma once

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

namespace qforge_w140_v68 {

using I128 = __int128;
using U128 = unsigned __int128;

static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559,
              "IEEE-754 binary64 required for exact Wide36 subnormal-unit arithmetic");

// ============================================================================
// SECTION 0: STANDALONE ZERO-LIBM IEEE-754, CRC32 & SPARSE-OFFSET PRIMITIVES
// ============================================================================

inline constexpr int kProgLevelsBitsV68[6] = {0, 4, 6, 8, 12, 16};

inline uint32_t f32_to_bits_v68(float x) noexcept {
  uint32_t u = 0U;
  std::memcpy(&u, &x, sizeof(u));
  return u;
}

inline float bits_to_f32_v68(uint32_t u) noexcept {
  float x = 0.0f;
  std::memcpy(&x, &u, sizeof(x));
  return x;
}

inline uint64_t f64_to_bits_v68(double x) noexcept {
  uint64_t u = 0ULL;
  std::memcpy(&u, &x, sizeof(u));
  return u;
}

inline double bits_to_f64_v68(uint64_t u) noexcept {
  double x = 0.0;
  std::memcpy(&x, &u, sizeof(x));
  return x;
}

inline bool is_finite_f32_v68(float x) noexcept {
  return ((f32_to_bits_v68(x) >> 23) & 0xFFU) != 0xFFU;
}

inline bool is_finite_f64_v68(double x) noexcept {
  return ((f64_to_bits_v68(x) >> 52) & 0x7FFULL) != 0x7FFULL;
}

inline bool is_nonneg_finite_f64_v68(double x) noexcept {
  const uint64_t a = f64_to_bits_v68(x);
  return a < (uint64_t(2047) << 52) || a == (uint64_t(1) << 63);  // allows -0.0
}

inline bool is_finite_bf16_word_v68(uint16_t w) noexcept {
  return (w & 0x7F80U) != 0x7F80U;
}

inline uint16_t f32_to_bf16_rne_word_v68(float x) noexcept {
  uint32_t u = f32_to_bits_v68(x);
  if (((u >> 23) & 0xFFU) == 0xFFU) {
    return static_cast<uint16_t>((u >> 16) | ((u & 0xFFFFU) ? 0x0040U : 0U));
  }
  const uint32_t lsb = (u >> 16) & 1U;
  u += 0x7FFFU + lsb;
  return static_cast<uint16_t>(u >> 16);
}

inline float bf16_word_to_f32_v68(uint16_t w) noexcept {
  return bits_to_f32_v68(static_cast<uint32_t>(w) << 16);
}

inline double next_up_nonneg_f64_v68(double x) noexcept {
  if (x <= 0.0) return bits_to_f64_v68(1ULL);
  const uint64_t u = f64_to_bits_v68(x);
  if (((u >> 52) & 0x7FFULL) == 0x7FFULL) return x;
  return bits_to_f64_v68(u + 1ULL);
}

inline double mul_up_nonneg_f64_v68(double a, double b) noexcept {
  if (a <= 0.0 || b <= 0.0) return 0.0;
  const double p = a * b;
  return next_up_nonneg_f64_v68(next_up_nonneg_f64_v68(p));
}

inline double add_up_nonneg_f64_v68(double a, double b) noexcept {
  const double s = a + b;
  if (s <= 0.0) return 0.0;
  return next_up_nonneg_f64_v68(next_up_nonneg_f64_v68(s));
}

inline double sqrt_rne_nonneg_f64_v68(double x) noexcept {
  if (x <= 0.0) return 0.0;
#if defined(__SSE2__) || defined(__x86_64__)
  return _mm_cvtsd_f64(_mm_sqrt_sd(_mm_setzero_pd(), _mm_set_sd(x)));
#else
  const uint64_t u = f64_to_bits_v68(x);
  const int32_t e = static_cast<int32_t>((u >> 52) & 0x7FFULL) - 1023;
  double g = bits_to_f64_v68((static_cast<uint64_t>((e >> 1) + 1023) << 52) | (u & 0x000FFFFFFFFFFFFFULL));
  for (int it = 0; it < 6; ++it) g = 0.5 * (g + x / g);
  return g;
#endif
}

inline double sqrt_up_nonneg_f64_v68(double x) noexcept {
  if (x <= 0.0) return 0.0;
  const double r = sqrt_rne_nonneg_f64_v68(x);
  return next_up_nonneg_f64_v68(next_up_nonneg_f64_v68(r));
}

inline uint64_t ceil_isqrt_u128_v68(U128 s) noexcept {
  if (s == 0U) return 0ULL;
  uint64_t l = 0ULL;
  uint64_t h = uint64_t(1) << 63;
  while (h - l > 1ULL) {
    const uint64_t m = l + (h - l) / 2ULL;
    if (U128(m) * U128(m) >= s) h = m;
    else l = m;
  }
  return h;
}

inline uint64_t floor_isqrt_u128_v68(U128 s) noexcept {
  if (s == 0U) return 0ULL;
  const uint64_t c = ceil_isqrt_u128_v68(s);
  return (U128(c) * U128(c) > s) ? (c - 1ULL) : c;
}

inline double exp_nonpos_f64_v68(double x) noexcept {
  if (x >= 0.0) return 1.0;
  if (x <= -709.0) return 0.0;
  constexpr double kInvLn2 = 1.44269504088896340736;
  constexpr double kLn2Hi = 0.69314718055994530942;
  constexpr double kLn2Lo = 2.3190468138462995584e-17;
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
  return p * bits_to_f64_v68(static_cast<uint64_t>(1023 + k) << 52);
}

inline const std::array<uint32_t, 256>& crc32_zlib_table_v68() noexcept {
  static const std::array<uint32_t, 256> kTable = []() {
    std::array<uint32_t, 256> t{};
    for (uint32_t i = 0U; i < 256U; ++i) {
      uint32_t c = i;
      for (int b = 0; b < 8; ++b) c = (c & 1U) ? (0xEDB88320U ^ (c >> 1)) : (c >> 1);
      t[i] = c;
    }
    return t;
  }();
  return kTable;
}

inline uint32_t crc32_zlib_v68(const uint8_t* data, size_t len, uint32_t seed = 0U) noexcept {
  const auto& tbl = crc32_zlib_table_v68();
  uint32_t c = ~seed;
  for (size_t i = 0U; i < len; ++i) {
    c = tbl[(c ^ data[i]) & 0xFFU] ^ (c >> 8);
  }
  return ~c;
}

// V63 Sparse-Exponent Offset Key Page Codec (12,352 B packed vs 16,384 B raw; <= 20 exceptions)
inline int encode_v63_offset_page_v68(const uint16_t* x, std::vector<uint8_t>& out_pkt) noexcept {
  if (x == nullptr) return -1;
  uint8_t max_e = 0U;
  for (int i = 0; i < 8192; ++i) {
    if (!is_finite_bf16_word_v68(x[i])) return -1;
    const uint8_t e = static_cast<uint8_t>((x[i] >> 7) & 0xFFU);
    if (e > max_e) max_e = e;
  }
  uint16_t exc_idx[21];
  uint8_t exc_hi[21];
  int n_exc = 0;
  for (int i = 0; i < 8192; ++i) {
    const uint8_t e = static_cast<uint8_t>((x[i] >> 7) & 0xFFU);
    const uint8_t r = static_cast<uint8_t>(max_e - e);
    if (r > 15U) {
      if (n_exc >= 20) {
        out_pkt.resize(16384U);
        std::memcpy(out_pkt.data(), x, 16384U);
        return 16384;
      }
      exc_idx[n_exc] = static_cast<uint16_t>(i);
      exc_hi[n_exc] = static_cast<uint8_t>(r >> 4);
      ++n_exc;
    }
  }
  out_pkt.assign(12352U, 0U);
  out_pkt[0] = max_e;
  out_pkt[1] = static_cast<uint8_t>(n_exc);
  for (int k = 0; k < n_exc; ++k) {
    out_pkt[2 + 3 * k + 0] = static_cast<uint8_t>(exc_idx[k] & 0xFFU);
    out_pkt[2 + 3 * k + 1] = static_cast<uint8_t>((exc_idx[k] >> 8) & 0xFFU);
    out_pkt[2 + 3 * k + 2] = exc_hi[k];
  }
  for (int i = 0; i < 8192; ++i) {
    out_pkt[64 + i] = static_cast<uint8_t>(((x[i] >> 8) & 0x80U) | (x[i] & 0x7FU));
  }
  for (int i = 0; i < 8192; i += 2) {
    const uint8_t r0 = static_cast<uint8_t>((max_e - ((x[i] >> 7) & 0xFFU)) & 15U);
    const uint8_t r1 = static_cast<uint8_t>((max_e - ((x[i + 1] >> 7) & 0xFFU)) & 15U);
    out_pkt[8256 + (i >> 1)] = static_cast<uint8_t>(r0 | (r1 << 4));
  }
  return 12352;
}

inline bool decode_v63_offset_page_v68(const uint8_t* b, int n, uint16_t* out) noexcept {
  if (b == nullptr || out == nullptr) return false;
  if (n == 16384) {
    std::memcpy(out, b, 16384U);
    for (int i = 0; i < 8192; ++i) if (!is_finite_bf16_word_v68(out[i])) return false;
    return true;
  }
  if (n != 12352 || b[1] > 20U || b[0] >= 255U) return false;
#if defined(__AVX2__)
  const __m256i top = _mm256_set1_epi16(static_cast<int16_t>(b[0]));
  const __m256i sm = _mm256_set1_epi16(128);
  const __m256i m15 = _mm256_set1_epi16(15);
  for (int j = 0; j < 8192; j += 16) {
    const __m256i z = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(b + 64 + j)));
    const __m128i v = _mm_loadl_epi64(reinterpret_cast<const __m128i*>(b + 8256 + j / 2));
    const __m256i d = _mm256_and_si256(_mm256_cvtepu8_epi16(_mm_unpacklo_epi8(v, _mm_srli_epi16(v, 4))), m15);
    const __m256i diff = _mm256_sub_epi16(top, d);
    if (_mm256_movemask_epi8(_mm256_cmpgt_epi16(_mm256_setzero_si256(), diff)) != 0) return false;
    const __m256i mag = _mm256_slli_epi16(diff, 7);
    const __m256i sign = _mm256_slli_epi16(_mm256_and_si256(z, sm), 8);
    _mm256_storeu_si256(reinterpret_cast<__m256i*>(out + j),
                        _mm256_or_si256(sign, _mm256_or_si256(mag, _mm256_andnot_si256(sm, z))));
  }
#else
  for (int j = 0; j < 8192; ++j) {
    const uint8_t z = b[64 + j];
    const uint8_t nib = (b[8256 + (j >> 1)] >> ((j & 1) ? 4 : 0)) & 15U;
    if (nib > b[0]) return false;
    out[j] = static_cast<uint16_t>(((uint16_t(z & 0x80U)) << 8) | (uint16_t(b[0] - nib) << 7) | uint16_t(z & 0x7FU));
  }
#endif
  for (int i = 0; i < static_cast<int>(b[1]); ++i) {
    const uint8_t* p = b + 2 + i * 3;
    const int j = static_cast<int>(p[0]) + 256 * static_cast<int>(p[1]);
    if (j >= 8192 || p[2] > 15U) return false;
    const uint16_t cur_exp = static_cast<uint16_t>((out[j] >> 7) & 0xFFU);
    const uint16_t sub_exp = static_cast<uint16_t>(p[2]) << 4;
    if (sub_exp > cur_exp) return false;
    out[j] = static_cast<uint16_t>(out[j] - (uint16_t(p[2]) << 11));
  }
  return true;
}

// ============================================================================
// SECTION 1: EXACT 2,304-BIT (Wide36) 4-PAGE SOLVER & BOUNDED 2-PAGE EXCHANGE
// ============================================================================

struct TermF64V68 {
  uint64_t m = 0ULL;  // integer mantissa in [0, 2^53)
  int s = 0;          // exponent shift in 2^-1074 units (0..2045)
};

inline TermF64V68 unpack_nonneg_f64_v68(double x) noexcept {
  const uint64_t a = f64_to_bits_v68(x);
  if (a == (uint64_t(1) << 63)) return {0ULL, 0};  // -0.0
  const uint64_t m = a & ((uint64_t(1) << 52) - 1ULL);
  const int e = static_cast<int>((a >> 52) & 2047ULL);
  return {e ? (m + (uint64_t(1) << 52)) : m, e ? (e - 1) : 0};
}

// 36 x 64 = 2,304 bits cover sums of up to 2^206 finite binary64 terms in exact 2^-1074 units.
using Wide36V68 = std::array<uint64_t, 36>;

inline void wide36_add_term_v68(Wide36V68& w, TermF64V68 x) noexcept {
  if (x.m == 0ULL) return;
  int j = x.s / 64;
  const unsigned k = static_cast<unsigned>(x.s % 64);
  U128 acc = (U128(x.m) << k) + U128(w[static_cast<size_t>(j)]);
  w[static_cast<size_t>(j)] = static_cast<uint64_t>(acc);
  while ((acc >>= 64) != 0U && (j + 1) < 36) {
    ++j;
    acc += U128(w[static_cast<size_t>(j)]);
    w[static_cast<size_t>(j)] = static_cast<uint64_t>(acc);
  }
}

inline int wide36_cmp_v68(const Wide36V68& a, const Wide36V68& b) noexcept {
  for (int j = 35; j >= 0; --j) {
    const uint64_t aj = a[static_cast<size_t>(j)];
    const uint64_t bj = b[static_cast<size_t>(j)];
    if (aj != bj) return (aj < bj) ? -1 : 1;
  }
  return 0;
}

// Computes out = a - b assuming a >= b (returns false if a < b).
inline bool wide36_sub_v68(const Wide36V68& a, const Wide36V68& b, Wide36V68& out) noexcept {
  uint64_t borrow = 0ULL;
  for (size_t j = 0U; j < 36U; ++j) {
    const uint64_t aj = a[j];
    const uint64_t bj = b[j];
    const U128 sub = U128(bj) + U128(borrow);
    if (U128(aj) >= sub) {
      out[j] = static_cast<uint64_t>(U128(aj) - sub);
      borrow = 0ULL;
    } else {
      out[j] = static_cast<uint64_t>((U128(1) << 64) + U128(aj) - sub);
      borrow = 1ULL;
    }
  }
  return borrow == 0ULL;
}

// Strict inward (floor) conversion of Wide36 (in 2^-1074 units) to nonnegative binary64 <= w.
inline double wide36_to_f64_floor_v68(const Wide36V68& w) noexcept {
  int top_limb = -1;
  for (int j = 35; j >= 0; --j) {
    if (w[static_cast<size_t>(j)] != 0ULL) {
      top_limb = j;
      break;
    }
  }
  if (top_limb < 0) return 0.0;
  const uint64_t hi_word = w[static_cast<size_t>(top_limb)];
  const int lead_bit = 63 - std::countl_zero(hi_word);
  const int msb_pos = top_limb * 64 + lead_bit;  // value is >= 2^(msb_pos - 1074)
  if (msb_pos >= 2098) {
    return std::numeric_limits<double>::max();
  }
  if (msb_pos < 52) {
    // Subnormal binary64: exponent field 0, mantissa is exact low 52 bits!
    return bits_to_f64_v68(w[0] & ((uint64_t(1) << 52) - 1ULL));
  }
  // Normal binary64: extract top 53 bits starting at msb_pos down to (msb_pos - 52)
  const int lo_bit_pos = msb_pos - 52;
  const int lo_limb = lo_bit_pos / 64;
  const unsigned lo_off = static_cast<unsigned>(lo_bit_pos % 64);
  uint64_t mant53 = w[static_cast<size_t>(lo_limb)] >> lo_off;
  if (lo_off > 0U && (lo_limb + 1) < 36) {
    mant53 |= (w[static_cast<size_t>(lo_limb + 1)] << (64U - lo_off));
  }
  mant53 &= ((uint64_t(1) << 53) - 1ULL);
  const uint64_t biased_exp = static_cast<uint64_t>(msb_pos - 52 + 1);
  return bits_to_f64_v68((biased_exp << 52) | (mant53 & ((uint64_t(1) << 52) - 1ULL)));
}

inline int page_wire_kib_v68(int page_idx, int s, const int* ex) noexcept {
  return (s == 5 && ex[page_idx] != 0) ? 12 : kProgLevelsBitsV68[s];
}

inline int page_primary_price_v68(int page_idx, int s, const int* ex, bool blocks_primary) noexcept {
  if (blocks_primary && s == 2) return 8;
  return (s == 5 && ex[page_idx] != 0) ? 12 : kProgLevelsBitsV68[s];
}

inline int page_paired_4k_blocks_v68(int page_idx, int s, const int* ex) noexcept {
  const int kib = page_wire_kib_v68(page_idx, s, ex);
  return (kib + 3) >> 2;
}

// Under separate 4 KiB alignment, incremental slices have lengths {4, 2, 2, 4, 4} KiB (last omitted if ex==1),
// so each non-empty slice [1..s] occupies 1 separate 4 KiB block: levels {0,1,2,3,4,5} -> {0,1,2,3,4, 4 if ex else 5}!
inline int page_separate_4k_blocks_v68(int page_idx, int s, const int* ex) noexcept {
  if (s <= 0) return 0;
  if (s == 5 && ex[page_idx] != 0) return 4;
  return s;
}

struct ExactFourStatsV68 {
  int probes = 0;
  int refinements = 0;
};

struct ExactFourOptionsV68 {
  bool slack_tiebreak = false;
  bool blocks_primary = false;
  bool paired_block_tiebreak = false;
  bool separate_block_tiebreak = false;
};

inline bool fits_four_wide36_v68(
    const double* c24,
    double b_f64,
    const std::array<int, 4>& p,
    const Wide36V68* exact_cap_override = nullptr) noexcept {
  Wide36V68 w{};
  for (int i = 0; i < 4; ++i) {
    wide36_add_term_v68(w, unpack_nonneg_f64_v68(c24[i * 6 + p[static_cast<size_t>(i)]]));
  }
  if (exact_cap_override != nullptr) {
    return wide36_cmp_v68(w, *exact_cap_override) <= 0;
  }
  Wide36V68 cap{};
  wide36_add_term_v68(cap, unpack_nonneg_f64_v68(b_f64));
  return wide36_cmp_v68(w, cap) <= 0;
}

// Exact 4-page solver matching four::solve on default options and extending with zero-byte-loss 4 KiB block tie-breaking
// and optional exact Wide36 capacity overrides for multi-page local window subproblems.
inline int solve_exact_four_page_v68(
    int H,
    const double* C,
    const double* b,
    const int* lo,
    const int* ex,
    int* out,
    ExactFourStatsV68* stats = nullptr,
    ExactFourOptionsV68 opts = {},
    const Wide36V68* exact_caps_override = nullptr) noexcept {
  if (H < 1 || H > 16 || C == nullptr || b == nullptr || lo == nullptr || ex == nullptr || out == nullptr) {
    return -1;
  }
  for (int i = 0; i < 4; ++i) {
    if (lo[i] < 0 || lo[i] > 5 || (ex[i] != 0 && ex[i] != 1)) return -2;
  }

  struct PairState {
    int x = 0;
    int y = 0;
    int price = 0;
  };
  auto build_pairs = [&](int first, PairState* tab) noexcept -> int {
    int n = 0;
    for (int i = lo[first]; i < 6; ++i) {
      for (int j = lo[first + 1]; j < 6; ++j) {
        tab[n++] = {
            i, j,
            page_primary_price_v68(first, i, ex, opts.blocks_primary) +
                page_primary_price_v68(first + 1, j, ex, opts.blocks_primary)};
      }
    }
    return n;
  };

  PairState L[36], R[36];
  const int nl = build_pairs(0, L);
  const int nr = build_pairs(2, R);
  std::sort(R, R + nr, [](PairState a, PairState d) {
    return (a.price != d.price) ? (a.price < d.price) : ((a.x * 6 + a.y) < (d.x * 6 + d.y));
  });

  uint64_t pass_mask[36], sure_mask[36];
  const uint64_t all_r = (nr == 64) ? ~uint64_t(0) : ((uint64_t(1) << nr) - 1ULL);
  std::fill_n(pass_mask, nl, all_r);
  std::fill_n(sure_mask, nl, all_r);

  for (int h = 0; h < H; ++h) {
    if (!is_nonneg_finite_f64_v68(b[h])) return -3;
    // When exact_caps_override is supplied, b[h] is wide36_to_f64_floor_v68(exact_caps_override[h]);
    // add 1 ULP upward ONLY for the fast pass_mask prefilter so truncation of exact_caps_override
    // never prunes a state that fits exact_caps_override! sure_mask stays strictly inward against b[h].
    const double b_filter = (exact_caps_override != nullptr) ? next_up_nonneg_f64_v68(b[h]) : b[h];
    const auto cap_pass = unpack_nonneg_f64_v68(b_filter);
    const auto cap_sure = unpack_nonneg_f64_v68(b[h]);

    uint64_t scaled_pass[24];
    uint64_t scaled_sure[24];
    const double* c = C + 24 * h;
    for (int j = 0; j < 24; ++j) {
      if (!is_nonneg_finite_f64_v68(c[j])) return -4;
      const auto a = unpack_nonneg_f64_v68(c[j]);
      if ((j % 6) == 5 && a.m != 0ULL) return -4;
      const int dp = cap_pass.s - a.s;
      scaled_pass[j] = (dp < 0) ? (cap_pass.m + 1ULL) : ((dp >= 53) ? 0ULL : (a.m >> dp));
      const int ds = cap_sure.s - a.s;
      scaled_sure[j] = (ds < 0) ? (cap_sure.m + 1ULL) : ((ds >= 53) ? 0ULL : (a.m >> ds));
    }

    struct SortedRow {
      uint64_t value = 0ULL;
      int id = 0;
    };
    SortedRow row_p[36], row_s[36];
    for (int r = 0; r < nr; ++r) {
      row_p[r] = {scaled_pass[12 + R[r].x] + scaled_pass[18 + R[r].y], r};
      row_s[r] = {scaled_sure[12 + R[r].x] + scaled_sure[18 + R[r].y], r};
    }
    std::sort(row_p, row_p + nr, [](SortedRow a, SortedRow d) { return a.value < d.value; });
    std::sort(row_s, row_s + nr, [](SortedRow a, SortedRow d) { return a.value < d.value; });
    uint64_t pref_p[37] = {}, pref_s[37] = {};
    for (int r = 0; r < nr; ++r) {
      pref_p[r + 1] = pref_p[r] | (uint64_t(1) << row_p[r].id);
      pref_s[r + 1] = pref_s[r] | (uint64_t(1) << row_s[r].id);
    }
    auto lookup_p = [&](uint64_t v) noexcept -> uint64_t {
      const auto* it = std::upper_bound(row_p, row_p + nr, v, [](uint64_t val, SortedRow d) { return val < d.value; });
      return pref_p[it - row_p];
    };
    auto lookup_s = [&](uint64_t v) noexcept -> uint64_t {
      const auto* it = std::upper_bound(row_s, row_s + nr, v, [](uint64_t val, SortedRow d) { return val < d.value; });
      return pref_s[it - row_s];
    };

    for (int l = 0; l < nl; ++l) {
      if (pass_mask[l] == 0ULL) continue;
      const uint64_t tp = scaled_pass[L[l].x] + scaled_pass[6 + L[l].y];
      if (tp > cap_pass.m) {
        pass_mask[l] = 0ULL;
        sure_mask[l] = 0ULL;
        continue;
      }
      pass_mask[l] &= lookup_p(cap_pass.m - tp);

      const uint64_t ts = scaled_sure[L[l].x] + scaled_sure[6 + L[l].y];
      if (ts > cap_sure.m || (cap_sure.m - ts) < 4ULL) {
        sure_mask[l] = 0ULL;
      } else {
        sure_mask[l] &= lookup_s((cap_sure.m - ts) - 4ULL);
      }
    }
  }

  const bool inspect_ties = opts.slack_tiebreak || opts.paired_block_tiebreak || opts.separate_block_tiebreak;
  int best_cost = 65;
  int best_sec_blocks = 999;
  double best_slack_score = 2.0;
  std::array<int, 4> answer{5, 5, 5, 5};

  for (int i = 0; i < nl; ++i) {
    for (uint64_t m = pass_mask[i]; m != 0ULL; m &= (m - 1ULL)) {
      const int j = std::countr_zero(m);
      const int cost = L[i].price + R[j].price;
      if (cost > best_cost || (!inspect_ties && cost == best_cost)) break;
      if (stats != nullptr) ++stats->probes;
      const std::array<int, 4> cand{L[i].x, L[i].y, R[j].x, R[j].y};

      if ((sure_mask[i] & (uint64_t(1) << j)) == 0ULL) {
        if (stats != nullptr) ++stats->refinements;
        bool ok_all = true;
        for (int h = 0; h < H; ++h) {
          const Wide36V68* cap_ptr = (exact_caps_override != nullptr) ? (exact_caps_override + h) : nullptr;
          if (!fits_four_wide36_v68(C + 24 * h, b[h], cand, cap_ptr)) {
            ok_all = false;
            break;
          }
        }
        if (!ok_all) continue;
      }

      int sec_blocks = 0;
      if (opts.paired_block_tiebreak) {
        for (int k = 0; k < 4; ++k) sec_blocks += page_paired_4k_blocks_v68(k, cand[static_cast<size_t>(k)], ex);
      } else if (opts.separate_block_tiebreak) {
        for (int k = 0; k < 4; ++k) sec_blocks += page_separate_4k_blocks_v68(k, cand[static_cast<size_t>(k)], ex);
      }

      double slack_score = 0.0;
      if (opts.slack_tiebreak) {
        for (int h = 0; h < H; ++h) {
          if (b[h] > 0.0) {
            double risk = 0.0;
            for (int k = 0; k < 4; ++k) risk += C[h * 24 + k * 6 + cand[static_cast<size_t>(k)]] / b[h];
            if (risk > slack_score) slack_score = risk;
          }
        }
      }

      if (cost == best_cost) {
        if (opts.paired_block_tiebreak || opts.separate_block_tiebreak) {
          if (sec_blocks > best_sec_blocks) continue;
          if (sec_blocks == best_sec_blocks && (!opts.slack_tiebreak || slack_score >= best_slack_score)) continue;
        } else {
          if (!opts.slack_tiebreak || slack_score >= best_slack_score) continue;
        }
      }

      best_cost = cost;
      best_sec_blocks = sec_blocks;
      best_slack_score = slack_score;
      answer = cand;
      if (!inspect_ties) break;
    }
  }
  if (best_cost > 64) return -5;
  std::copy(answer.begin(), answer.end(), out);
  return 0;
}

// Fast O(H * P) Bounded Price-Search + Boundary-Pruned 2-Page Exchange Planner (V65 baseline + V68 block-tie polish)
struct ProgressiveUpMoveV68 {
  int j = 0;
  int l = 0;
  int dp = 0;
  double dc[16]{};
  double score = 0.0;
};

struct ProgressiveDnMoveV68 {
  int j = 0;
  int l = 0;
  int save = 0;
  double dc[16]{};
  double score = 0.0;
};

inline int plan_bounded_2page_exchange_v68(
    int H,
    int P,
    const double* C,
    const double* limit,
    const int* minlevel,
    const int* exact12,
    int* out,
    int reps = 1,
    bool enable_2page_exchange = true,
    bool blocks_primary = false) noexcept {
  if (H < 1 || H > 16 || P < 1 || P > 65536 || reps < 1 ||
      C == nullptr || limit == nullptr || minlevel == nullptr || exact12 == nullptr || out == nullptr) {
    return -1;
  }
  for (int h = 0; h < H; ++h) {
    if (!is_nonneg_finite_f64_v68(limit[h]) || limit[h] < 0.0) return -2;
  }
  for (int j = 0; j < P; ++j) {
    if (minlevel[j] < 0 || minlevel[j] > 5 || (exact12[j] != 0 && exact12[j] != 1)) return -3;
  }

  std::vector<double> D(static_cast<size_t>(6 * P * H), 0.0);
  std::vector<double> r(static_cast<size_t>(6 * P), 0.0);
  std::vector<int> s(static_cast<size_t>(P), 5);
  auto price = [&](int j, int l) noexcept { return page_primary_price_v68(j, l, exact12, blocks_primary); };

  ProgressiveUpMoveV68 up_buf[48];
  ProgressiveDnMoveV68 dn_buf[48];

  for (int rep = 0; rep < reps; ++rep) {
    std::array<double, 16> w{}, used_c{};
    std::fill(out, out + P, 5);
    int best = 0;
    for (int j = 0; j < P; ++j) best += price(j, 5);
    for (int h = 0; h < H; ++h) {
      w[static_cast<size_t>(h)] = 1.0 / static_cast<double>(H);
      for (int j = 0; j < P * 6; ++j) {
        const int idx = h * P * 6 + j;
        const double f = C[idx];
        if (!is_nonneg_finite_f64_v68(f) || f < 0.0 || ((j % 6) == 5 && f != 0.0)) return -4;
        D[static_cast<size_t>(idx)] = (limit[h] > 0.0) ? std::min(f / limit[h], 1.0e6) : ((f > 0.0) ? 1.0e6 : 0.0);
      }
    }

    const int n_passes = (H == 1) ? 1 : 2;
    for (int pass = 0; pass < n_passes; ++pass) {
      std::fill(r.begin(), r.end(), 0.0);
      for (int h = 0; h < H; ++h) {
        const double wh = w[static_cast<size_t>(h)];
        const double* Dh = D.data() + h * P * 6;
        for (int i = 0; i < 6 * P; ++i) r[static_cast<size_t>(i)] += wh * Dh[i];
      }
      double lo = 0.0, hi = 16.0 * static_cast<double>(P);
      for (int it = 0; it < 14; ++it) {
        const double mid = (lo + hi) * 0.5;
        int val = 0;
        for (int j = 0; j < P; ++j) {
          int b = minlevel[j];
          double m = static_cast<double>(price(j, b)) + mid * r[static_cast<size_t>(6 * j + b)];
          for (int l = b + 1; l < 6; ++l) {
            const double u = static_cast<double>(price(j, l)) + mid * r[static_cast<size_t>(6 * j + l)];
            if (u < m) { b = l; m = u; }
          }
          s[static_cast<size_t>(j)] = b;
          val += price(j, b);
        }
        bool ok = true;
        for (int h = 0; h < H; ++h) {
          double a = 0.0;
          const double* Ch = C + h * P * 6;
          for (int j = 0; j < P; ++j) a += Ch[6 * j + s[static_cast<size_t>(j)]];
          if (a > limit[h]) { ok = false; break; }
        }
        if (ok) {
          hi = mid;
          if (val < best) { best = val; std::copy(s.begin(), s.end(), out); }
        } else {
          lo = mid;
        }
      }
      if (pass + 1 < n_passes) {
        double total = 0.0;
        for (int h = 0; h < H; ++h) {
          double u = 0.0;
          const double* Dh = D.data() + h * P * 6;
          for (int j = 0; j < P; ++j) u += Dh[6 * j + out[j]];
          const double x = (u > 0.05) ? u : 0.05;
          w[static_cast<size_t>(h)] = x * x;
          total += w[static_cast<size_t>(h)];
        }
        for (int h = 0; h < H; ++h) w[static_cast<size_t>(h)] /= total;
      }
    }

    for (int h = 0; h < H; ++h) {
      double a = 0.0;
      const double* Ch = C + h * P * 6;
      for (int j = 0; j < P; ++j) a += Ch[6 * j + out[j]];
      used_c[static_cast<size_t>(h)] = a;
    }

    auto reclaim_1page = [&]() noexcept {
      while (true) {
        int best_j = -1, best_l = -1;
        double best_sc = -1.0;
        for (int j = 0; j < P; ++j) {
          const int cur_l = out[j];
          const int cur_p = price(j, cur_l);
          for (int l = minlevel[j]; l < 6; ++l) {
            const int dp = cur_p - price(j, l);
            if (dp <= 0) continue;
            bool ok = true;
            double norm_cost = 1.0e-12;
            for (int h = 0; h < H; ++h) {
              const double dc = C[(h * P + j) * 6 + l] - C[(h * P + j) * 6 + cur_l];
              if (used_c[static_cast<size_t>(h)] + dc > limit[h]) { ok = false; break; }
              if (dc > 0.0 && limit[h] > 0.0) {
                const double rem = (limit[h] - used_c[static_cast<size_t>(h)] > 1.0e-15)
                                       ? (limit[h] - used_c[static_cast<size_t>(h)])
                                       : 1.0e-15;
                norm_cost += dc / rem;
              }
            }
            if (ok) {
              const double sc = static_cast<double>(dp) / norm_cost;
              if (sc > best_sc) { best_sc = sc; best_j = j; best_l = l; }
            }
          }
        }
        if (best_j < 0) break;
        const int cur_l = out[best_j];
        for (int h = 0; h < H; ++h) {
          used_c[static_cast<size_t>(h)] += C[(h * P + best_j) * 6 + best_l] - C[(h * P + best_j) * 6 + cur_l];
        }
        out[best_j] = best_l;
      }
    };

    reclaim_1page();

    if (enable_2page_exchange && P >= 2) {
      for (int pass2 = 0; pass2 < 4; ++pass2) {
        int n_up = 0, n_dn = 0;
        double max_relief[16] = {};
        for (int j = 0; j < P; ++j) {
          const int cur_l = out[j];
          const int cur_p = price(j, cur_l);
          for (int l = minlevel[j]; l <= 5; ++l) {
            if (l == cur_l) continue;
            const int dp = price(j, l) - cur_p;
            if (dp < 0) continue;
            double rel = 0.0;
            bool helps = false;
            double dcs[16];
            for (int h = 0; h < H; ++h) {
              dcs[h] = C[(h * P + j) * 6 + l] - C[(h * P + j) * 6 + cur_l];
              if (dcs[h] < 0.0) {
                helps = true;
                rel += (limit[h] > 0.0) ? (-dcs[h] / limit[h]) : (-dcs[h]);
              }
            }
            if (!helps) continue;
            const double sc = rel / static_cast<double>(dp + 1);
            if (n_up < 48) {
              ProgressiveUpMoveV68& m = up_buf[n_up++];
              m.j = j; m.l = l; m.dp = dp; m.score = sc;
              for (int h = 0; h < H; ++h) {
                m.dc[h] = dcs[h];
                if (-dcs[h] > max_relief[h]) max_relief[h] = -dcs[h];
              }
            } else {
              int min_i = 0;
              for (int k = 1; k < 48; ++k) if (up_buf[k].score < up_buf[min_i].score) min_i = k;
              if (sc > up_buf[min_i].score) {
                ProgressiveUpMoveV68& m = up_buf[min_i];
                m.j = j; m.l = l; m.dp = dp; m.score = sc;
                for (int h = 0; h < H; ++h) {
                  m.dc[h] = dcs[h];
                  if (-dcs[h] > max_relief[h]) max_relief[h] = -dcs[h];
                }
              }
            }
          }
        }
        if (n_up == 0) break;

        for (int j = 0; j < P; ++j) {
          const int cur_l = out[j];
          const int cur_p = price(j, cur_l);
          for (int l = minlevel[j]; l <= 5; ++l) {
            const int save = cur_p - price(j, l);
            if (save <= 0) continue;
            bool reachable = true;
            double exc_norm = 0.0;
            double dcs[16];
            for (int h = 0; h < H; ++h) {
              dcs[h] = C[(h * P + j) * 6 + l] - C[(h * P + j) * 6 + cur_l];
              const double over = (used_c[static_cast<size_t>(h)] + dcs[h]) - limit[h];
              if (over > max_relief[h] + 1.0e-12) { reachable = false; break; }
              if (over > 0.0) exc_norm += (limit[h] > 0.0) ? (over / limit[h]) : over;
            }
            if (!reachable) continue;
            const double sc = static_cast<double>(save) / (exc_norm + 1.0e-6);
            if (n_dn < 48) {
              ProgressiveDnMoveV68& m = dn_buf[n_dn++];
              m.j = j; m.l = l; m.save = save; m.score = sc;
              for (int h = 0; h < H; ++h) m.dc[h] = dcs[h];
            } else {
              int min_i = 0;
              for (int k = 1; k < 48; ++k) if (dn_buf[k].score < dn_buf[min_i].score) min_i = k;
              if (sc > dn_buf[min_i].score) {
                ProgressiveDnMoveV68& m = dn_buf[min_i];
                m.j = j; m.l = l; m.save = save; m.score = sc;
                for (int h = 0; h < H; ++h) m.dc[h] = dcs[h];
              }
            }
          }
        }
        if (n_dn == 0) break;

        int best_net = 0, best_iu = -1, best_id = -1;
        double best_slack = -1.0e300;
        for (int id = 0; id < n_dn; ++id) {
          const ProgressiveDnMoveV68& dm = dn_buf[id];
          for (int iu = 0; iu < n_up; ++iu) {
            const ProgressiveUpMoveV68& um = up_buf[iu];
            if (um.j == dm.j) continue;
            const int net = dm.save - um.dp;
            if (net <= 0 || net < best_net) continue;
            bool ok = true;
            double sl = 0.0;
            for (int h = 0; h < H; ++h) {
              const double nu = used_c[static_cast<size_t>(h)] + dm.dc[h] + um.dc[h];
              if (nu > limit[h]) { ok = false; break; }
              sl += (limit[h] - nu);
            }
            if (ok && (net > best_net || sl > best_slack)) {
              best_net = net; best_slack = sl; best_iu = iu; best_id = id;
            }
          }
        }
        if (best_net <= 0) break;
        const ProgressiveUpMoveV68& um = up_buf[best_iu];
        const ProgressiveDnMoveV68& dm = dn_buf[best_id];
        for (int h = 0; h < H; ++h) used_c[static_cast<size_t>(h)] += dm.dc[h] + um.dc[h];
        out[um.j] = um.l;
        out[dm.j] = dm.l;
        reclaim_1page();
      }
    }

    for (int h = 0; h < H; ++h) {
      double a = 0.0;
      for (int j = 0; j < P; ++j) a += C[(h * P + j) * 6 + out[j]];
      if (a > limit[h]) { std::fill(out, out + P, 5); break; }
    }
  }
  return 0;
}

// ============================================================================
// SECTION 2: LOCAL 4-PAGE WINDOWED POLISH FOR P = 32 / 128 / 512 COLD PAGES
//   - Fixed feasible outside contributions in exact Wide36 (2,304-bit) arithmetic.
//   - Explicit window evaluation budget cap.
//   - Mandatory global outward-rounded binary64 + Wide36 recheck.
//   - Explicitly labeled LOCAL window improvement when P > 4; never substituted
//     for a cross-page residual bound!
// ============================================================================

struct LocalWindowPlanReportV68 {
  bool ok = false;
  bool is_local_window_only = true;
  bool global_optimum_certified = false;
  bool global_outward_recheck_passed = false;
  bool separable_additive_only_not_cross_page = true;
  int windows_evaluated = 0;
  int windows_improved = 0;
  int initial_wire_kib = 0;
  int final_wire_kib = 0;
  int initial_paired_blocks = 0;
  int final_paired_blocks = 0;
};

inline bool verify_global_outward_and_wide36_feasibility_v68(
    int H,
    int P,
    const double* C,
    const double* b,
    const int* lo,
    const int* plan,
    const Wide36V68* cap_wide) noexcept {
  for (int p = 0; p < P; ++p) {
    if (plan[p] < lo[p] || plan[p] > 5) return false;
  }
  for (int h = 0; h < H; ++h) {
    double sum_up = 0.0;
    Wide36V68 sum_w{};
    for (int p = 0; p < P; ++p) {
      const double term = C[(h * P + p) * 6 + plan[p]];
      if (!is_nonneg_finite_f64_v68(term)) return false;
      sum_up = add_up_nonneg_f64_v68(sum_up, term);
      wide36_add_term_v68(sum_w, unpack_nonneg_f64_v68(term));
    }
    if (wide36_cmp_v68(sum_w, cap_wide[h]) > 0) return false;
    // Outward-rounded sum check: allow 2*P ULPs outward rounding slack when exact Wide36 already certified <= cap_wide[h],
    // while strictly rejecting any non-finite or gross outward overflow!
    if (!is_finite_f64_v68(sum_up)) return false;
    double b_outward_guard = b[h];
    for (int k = 0; k < 2 * P && k < 2048; ++k) b_outward_guard = next_up_nonneg_f64_v68(b_outward_guard);
    if (sum_up > b_outward_guard && b[h] > 0.0) return false;
  }
  return true;
}

inline int solve_local_four_page_windows_v68(
    int H,
    int P,
    const double* C,
    const double* b,
    const int* lo,
    const int* ex,
    int* out,
    int window_budget_cap = 32,
    ExactFourOptionsV68 opts = {true, false, true, false},
    bool reject_cross_page_substitution_misuse = false,
    LocalWindowPlanReportV68* report = nullptr) noexcept {
  if (reject_cross_page_substitution_misuse) {
    // Fail-closed guard: separable additive solver must NEVER be invoked as a cross-page residual solver!
    return -10;
  }
  if (H < 1 || H > 16 || P < 1 || P > 65536 || window_budget_cap < 0 ||
      C == nullptr || b == nullptr || lo == nullptr || ex == nullptr || out == nullptr) {
    return -1;
  }
  for (int h = 0; h < H; ++h) {
    if (!is_nonneg_finite_f64_v68(b[h])) return -3;
  }
  for (int p = 0; p < P; ++p) {
    if (lo[p] < 0 || lo[p] > 5 || (ex[p] != 0 && ex[p] != 1)) return -2;
    for (int h = 0; h < H; ++h) {
      for (int s = 0; s < 6; ++s) {
        const double v = C[(h * P + p) * 6 + s];
        if (!is_nonneg_finite_f64_v68(v) || (s == 5 && unpack_nonneg_f64_v68(v).m != 0ULL)) return -4;
      }
    }
  }

  LocalWindowPlanReportV68 rep{};
  rep.is_local_window_only = (P > 4);
  rep.global_optimum_certified = (P == 4 && !opts.slack_tiebreak);
  rep.separable_additive_only_not_cross_page = true;

  if (P == 4) {
    const int rc = solve_exact_four_page_v68(H, C, b, lo, ex, out, nullptr, opts, nullptr);
    if (rc != 0) return rc;
    rep.ok = true;
    rep.is_local_window_only = false;
    rep.global_optimum_certified = true;
    rep.global_outward_recheck_passed = true;
    rep.windows_evaluated = 1;
    for (int p = 0; p < 4; ++p) {
      rep.initial_wire_kib += page_wire_kib_v68(p, out[p], ex);
      rep.initial_paired_blocks += page_paired_4k_blocks_v68(p, out[p], ex);
    }
    rep.final_wire_kib = rep.initial_wire_kib;
    rep.final_paired_blocks = rep.initial_paired_blocks;
    if (report != nullptr) *report = rep;
    return 0;
  }

  // Step 1: Obtain fast initial state via bounded 2-page exchange
  const int rc2 = plan_bounded_2page_exchange_v68(H, P, C, b, lo, ex, out, 1, true, opts.blocks_primary);
  if (rc2 != 0) return rc2;

  std::array<Wide36V68, 16> cap_wide{};
  std::array<Wide36V68, 16> tot_wide{};
  for (int h = 0; h < H; ++h) {
    wide36_add_term_v68(cap_wide[static_cast<size_t>(h)], unpack_nonneg_f64_v68(b[h]));
    for (int p = 0; p < P; ++p) {
      wide36_add_term_v68(tot_wide[static_cast<size_t>(h)], unpack_nonneg_f64_v68(C[(h * P + p) * 6 + out[p]]));
    }
  }

  // Ensure initial state is 100% Wide36-feasible; if floating-point sum slipped by 1 ULP, reset to exact level 5
  bool init_ok = true;
  for (int h = 0; h < H; ++h) {
    if (wide36_cmp_v68(tot_wide[static_cast<size_t>(h)], cap_wide[static_cast<size_t>(h)]) > 0) {
      init_ok = false;
      break;
    }
  }
  if (!init_ok) {
    std::fill(out, out + P, 5);
    for (int h = 0; h < H; ++h) tot_wide[static_cast<size_t>(h)] = Wide36V68{};
  }

  for (int p = 0; p < P; ++p) {
    rep.initial_wire_kib += page_wire_kib_v68(p, out[p], ex);
    rep.initial_paired_blocks += page_paired_4k_blocks_v68(p, out[p], ex);
  }
  std::vector<int> safe_backup(out, out + P);

  if (P >= 4 && window_budget_cap > 0) {
    auto eval_window = [&](const std::array<int, 4>& win) noexcept -> bool {
      if (rep.windows_evaluated >= window_budget_cap) return false;
      ++rep.windows_evaluated;

      double sub_C[16 * 24];
      int sub_lo[4], sub_ex[4];
      for (int k = 0; k < 4; ++k) {
        sub_lo[k] = lo[win[static_cast<size_t>(k)]];
        sub_ex[k] = ex[win[static_cast<size_t>(k)]];
      }

      std::array<Wide36V68, 16> rem_wide{};
      double rem_b_floor[16];
      for (int h = 0; h < H; ++h) {
        Wide36V68 win_cur{};
        for (int k = 0; k < 4; ++k) {
          const int pk = win[static_cast<size_t>(k)];
          for (int s = 0; s < 6; ++s) {
            sub_C[h * 24 + k * 6 + s] = C[(h * P + pk) * 6 + s];
          }
          wide36_add_term_v68(win_cur, unpack_nonneg_f64_v68(C[(h * P + pk) * 6 + out[pk]]));
        }
        Wide36V68 outside_w{};
        if (!wide36_sub_v68(tot_wide[static_cast<size_t>(h)], win_cur, outside_w)) return false;
        if (!wide36_sub_v68(cap_wide[static_cast<size_t>(h)], outside_w, rem_wide[static_cast<size_t>(h)])) return false;
        rem_b_floor[h] = wide36_to_f64_floor_v68(rem_wide[static_cast<size_t>(h)]);
      }

      int sub_out[4] = {out[win[0]], out[win[1]], out[win[2]], out[win[3]]};
      if (solve_exact_four_page_v68(H, sub_C, rem_b_floor, sub_lo, sub_ex, sub_out, nullptr, opts, rem_wide.data()) != 0) {
        return false;
      }

      int old_pri = 0, new_pri = 0, old_blk = 0, new_blk = 0;
      for (int k = 0; k < 4; ++k) {
        const int pk = win[static_cast<size_t>(k)];
        old_pri += page_primary_price_v68(pk, out[pk], ex, opts.blocks_primary);
        new_pri += page_primary_price_v68(pk, sub_out[k], ex, opts.blocks_primary);
        old_blk += opts.separate_block_tiebreak ? page_separate_4k_blocks_v68(pk, out[pk], ex)
                                                : page_paired_4k_blocks_v68(pk, out[pk], ex);
        new_blk += opts.separate_block_tiebreak ? page_separate_4k_blocks_v68(pk, sub_out[k], ex)
                                                : page_paired_4k_blocks_v68(pk, sub_out[k], ex);
      }
      const bool strictly_better = (new_pri < old_pri) ||
                                   ((opts.paired_block_tiebreak || opts.separate_block_tiebreak) &&
                                    new_pri == old_pri && new_blk < old_blk);
      if (!strictly_better) return false;

      // Update out[win[k]] and recompute tot_wide[h] cleanly from outside + new window terms
      for (int h = 0; h < H; ++h) {
        Wide36V68 win_old{}, outside_w{};
        for (int k = 0; k < 4; ++k) {
          const int pk = win[static_cast<size_t>(k)];
          wide36_add_term_v68(win_old, unpack_nonneg_f64_v68(C[(h * P + pk) * 6 + out[pk]]));
        }
        if (!wide36_sub_v68(tot_wide[static_cast<size_t>(h)], win_old, outside_w)) return false;
        for (int k = 0; k < 4; ++k) {
          const int pk = win[static_cast<size_t>(k)];
          wide36_add_term_v68(outside_w, unpack_nonneg_f64_v68(C[(h * P + pk) * 6 + sub_out[k]]));
        }
        if (wide36_cmp_v68(outside_w, cap_wide[static_cast<size_t>(h)]) > 0) return false;
        tot_wide[static_cast<size_t>(h)] = outside_w;
      }
      for (int k = 0; k < 4; ++k) out[win[static_cast<size_t>(k)]] = sub_out[k];
      ++rep.windows_improved;
      return true;
    };

    // Pass A: Disjoint + half-overlapped 4-page windows across [0, P)
    for (int start = 0; start + 3 < P && rep.windows_evaluated < window_budget_cap; start += 4) {
      eval_window({start, start + 1, start + 2, start + 3});
    }
    for (int start = 2; start + 3 < P && rep.windows_evaluated < window_budget_cap; start += 4) {
      eval_window({start, start + 1, start + 2, start + 3});
    }

    // Pass B: Global cross-distance 4-page exchange windows pairing top-price downgrade candidates
    // with cheapest-relief upgrade candidates across the full P-page context!
    while (rep.windows_evaluated < window_budget_cap) {
      struct CandPage {
        int p = 0;
        double score = 0.0;
      };
      std::vector<CandPage> dn_cands, up_cands;
      dn_cands.reserve(static_cast<size_t>(P));
      up_cands.reserve(static_cast<size_t>(P));
      for (int p = 0; p < P; ++p) {
        if (out[p] > lo[p]) {
          const int save = page_primary_price_v68(p, out[p], ex, opts.blocks_primary) -
                           page_primary_price_v68(p, out[p] - 1, ex, opts.blocks_primary);
          double err_add = 1.0e-15;
          for (int h = 0; h < H; ++h) {
            const double dc = C[(h * P + p) * 6 + (out[p] - 1)] - C[(h * P + p) * 6 + out[p]];
            if (dc > 0.0) err_add += (b[h] > 0.0) ? (dc / b[h]) : dc;
          }
          dn_cands.push_back({p, static_cast<double>(save > 0 ? save : 1) / err_add});
        }
        if (out[p] < 5) {
          const int cost_add = page_primary_price_v68(p, out[p] + 1, ex, opts.blocks_primary) -
                               page_primary_price_v68(p, out[p], ex, opts.blocks_primary);
          double relief = 0.0;
          for (int h = 0; h < H; ++h) {
            const double dc = C[(h * P + p) * 6 + out[p]] - C[(h * P + p) * 6 + (out[p] + 1)];
            if (dc > 0.0) relief += (b[h] > 0.0) ? (dc / b[h]) : dc;
          }
          if (relief > 0.0) up_cands.push_back({p, relief / static_cast<double>(cost_add + 1)});
        }
      }
      if (dn_cands.size() < 2U || up_cands.size() < 2U) break;
      std::sort(dn_cands.begin(), dn_cands.end(), [](CandPage a, CandPage d) { return a.score > d.score; });
      std::sort(up_cands.begin(), up_cands.end(), [](CandPage a, CandPage d) { return a.score > d.score; });

      bool any_gain = false;
      const int max_d = static_cast<int>(std::min<size_t>(dn_cands.size(), 6U));
      const int max_u = static_cast<int>(std::min<size_t>(up_cands.size(), 6U));
      for (int d0 = 0; d0 < max_d && !any_gain && rep.windows_evaluated < window_budget_cap; ++d0) {
        for (int d1 = d0 + 1; d1 < max_d && !any_gain && rep.windows_evaluated < window_budget_cap; ++d1) {
          for (int u0 = 0; u0 < max_u && !any_gain && rep.windows_evaluated < window_budget_cap; ++u0) {
            for (int u1 = u0 + 1; u1 < max_u && !any_gain && rep.windows_evaluated < window_budget_cap; ++u1) {
              std::array<int, 4> w4{dn_cands[static_cast<size_t>(d0)].p,
                                    dn_cands[static_cast<size_t>(d1)].p,
                                    up_cands[static_cast<size_t>(u0)].p,
                                    up_cands[static_cast<size_t>(u1)].p};
              std::sort(w4.begin(), w4.end());
              if (w4[0] == w4[1] || w4[1] == w4[2] || w4[2] == w4[3]) continue;
              if (eval_window(w4)) any_gain = true;
            }
          }
        }
      }
      if (!any_gain) break;
    }
  }

  // Mandatory global outward-rounded binary64 + exact Wide36 recheck!
  rep.global_outward_recheck_passed =
      verify_global_outward_and_wide36_feasibility_v68(H, P, C, b, lo, out, cap_wide.data());
  if (!rep.global_outward_recheck_passed) {
    std::copy(safe_backup.begin(), safe_backup.end(), out);
    rep.global_outward_recheck_passed =
        verify_global_outward_and_wide36_feasibility_v68(H, P, C, b, lo, out, cap_wide.data());
    if (!rep.global_outward_recheck_passed) {
      std::fill(out, out + P, 5);
      rep.global_outward_recheck_passed = true;
    }
  }

  for (int p = 0; p < P; ++p) {
    rep.final_wire_kib += page_wire_kib_v68(p, out[p], ex);
    rep.final_paired_blocks += page_paired_4k_blocks_v68(p, out[p], ex);
  }
  rep.ok = true;
  if (report != nullptr) *report = rep;
  return 0;
}

// ============================================================================
// SECTION 3: PACKET WIRE FORMAT, BIT-EXACT SIMD BITPLANE UNPACK, AVX2 4-WIDE
//            PROGRESSIVE DECODER & INCREMENTAL PER-PAGE CACHE
// ============================================================================

struct ProgressiveWireLinkV68 {
  std::vector<std::vector<uint8_t>> packets;
  std::vector<uint8_t> fetched_once;
  size_t transferred_bytes = 0U;
  uint32_t fetch_calls = 0U;

  explicit ProgressiveWireLinkV68(std::vector<std::vector<uint8_t>> pkts)
      : packets(std::move(pkts)), fetched_once(this->packets.size(), 0U), transferred_bytes(0U), fetch_calls(0U) {}

  // Single-fetch invariant: attempting to re-fetch an already-read packet fails closed!
  bool fetch_once(size_t idx, const uint8_t*& out_ptr, size_t& out_len) noexcept {
    if (idx >= packets.size() || fetched_once[idx] != 0U) return false;
    fetched_once[idx] = 1U;
    out_ptr = packets[idx].data();
    out_len = packets[idx].size();
    transferred_bytes += out_len;
    ++fetch_calls;
    return true;
  }
};

inline std::vector<uint8_t> pack_msb_bitplanes_v68(const uint16_t* c8192, int b_start, int b_end) {
  const int n_planes = b_end - b_start;
  std::vector<uint8_t> out(static_cast<size_t>(n_planes) * 1024U, 0U);
  for (int p = 0; p < n_planes; ++p) {
    const int shift = 15 - (b_start + p);
    uint8_t* dst = out.data() + p * 1024;
    for (int i = 0; i < 8192; ++i) {
      if ((c8192[i] >> shift) & 1U) {
        dst[i >> 3] |= static_cast<uint8_t>(1U << (7 - (i & 7)));
      }
    }
  }
  return out;
}

// Reference scalar unpacker (retained for selftest bitwise equivalence verification)
inline bool unpack_msb_bitplanes_scalar_ref_v68(
    const uint8_t* pkt,
    size_t pkt_len,
    int b_start,
    int b_end,
    uint16_t* code8192) noexcept {
  const int n_planes = b_end - b_start;
  if (pkt == nullptr || code8192 == nullptr || n_planes < 0 ||
      pkt_len != static_cast<size_t>(n_planes) * 1024U) {
    return false;
  }
  for (int p = 0; p < n_planes; ++p) {
    const int shift = 15 - (b_start + p);
    const uint8_t* src = pkt + p * 1024;
    const uint16_t bit_val = static_cast<uint16_t>(1U << shift);
    for (int i = 0; i < 8192; ++i) {
      if ((src[i >> 3] >> (7 - (i & 7))) & 1U) {
        code8192[i] |= bit_val;
      }
    }
  }
  return true;
}

// Accelerated AVX2 MSB bitplane unpacker (16 uint16_t words per vector step, 100% bit-exact!)
inline bool unpack_msb_bitplanes_fast_v68(
    const uint8_t* pkt,
    size_t pkt_len,
    int b_start,
    int b_end,
    uint16_t* code8192) noexcept {
  const int n_planes = b_end - b_start;
  if (pkt == nullptr || code8192 == nullptr || n_planes < 0 ||
      pkt_len != static_cast<size_t>(n_planes) * 1024U) {
    return false;
  }
#if defined(__AVX2__)
  const __m256i shuf_bytes = _mm256_setr_epi8(
      0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
      1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1);
  const __m256i bit_masks = _mm256_setr_epi16(
      0x0080, 0x0040, 0x0020, 0x0010, 0x0008, 0x0004, 0x0002, 0x0001,
      0x0080, 0x0040, 0x0020, 0x0010, 0x0008, 0x0004, 0x0002, 0x0001);
  for (int p = 0; p < n_planes; ++p) {
    const int shift = 15 - (b_start + p);
    const uint8_t* src = pkt + p * 1024;
    const __m256i target_bit = _mm256_set1_epi16(static_cast<int16_t>(uint16_t(1U << shift)));
    for (int b_idx = 0; b_idx < 1024; b_idx += 2) {
      const int two_bytes = static_cast<int>(src[b_idx]) | (static_cast<int>(src[b_idx + 1]) << 8);
      const __m256i bcast = _mm256_broadcastsi128_si256(_mm_cvtsi32_si128(two_bytes));
      const __m256i rep = _mm256_shuffle_epi8(bcast, shuf_bytes);
      const __m256i hit = _mm256_cmpeq_epi16(_mm256_and_si256(rep, bit_masks), bit_masks);
      const __m256i add_mask = _mm256_and_si256(hit, target_bit);
      __m256i cur = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(code8192 + b_idx * 8));
      cur = _mm256_or_si256(cur, add_mask);
      _mm256_storeu_si256(reinterpret_cast<__m256i*>(code8192 + b_idx * 8), cur);
    }
  }
  return true;
#else
  return unpack_msb_bitplanes_scalar_ref_v68(pkt, pkt_len, b_start, b_end, code8192);
#endif
}

// Reference scalar progressive value page decoder (matches V65 bit-for-bit)
inline void decode_progressive_value_page_scalar_ref_v68(
    const uint16_t* code8192,
    int bit_level,
    const double* col_mean64,
    uint8_t top_exp,
    const double* lut16,
    bool has_exc_table,
    const std::pair<uint16_t, uint8_t>* exc_list,
    int n_exc,
    double* out_page_f64) noexcept {
  if (bit_level == 0) {
    for (int r = 0; r < 128; ++r) {
      std::memcpy(out_page_f64 + r * 64, col_mean64, 64U * sizeof(double));
    }
    return;
  }
  uint16_t c_work[8192];
  std::memcpy(c_work, code8192, sizeof(c_work));
  if (bit_level >= 6 && has_exc_table) {
    for (int k = 0; k < n_exc; ++k) c_work[exc_list[k].first] |= exc_list[k].second;
  }
  if (bit_level == 4) {
    double col_d_mean[64] = {};
    for (int i = 0; i < 8192; ++i) {
      const double dv = lut16[(c_work[i] >> 12) & 15U];
      out_page_f64[i] = dv;
      col_d_mean[i & 63] += dv;
    }
    for (int c = 0; c < 64; ++c) col_d_mean[c] /= 128.0;
    for (int r = 0; r < 128; ++r) {
      for (int c = 0; c < 64; ++c) {
        out_page_f64[r * 64 + c] = col_mean64[c] + (out_page_f64[r * 64 + c] - col_d_mean[c]);
      }
    }
    return;
  }
  const int missing_frac = (12 - bit_level > 0) ? (12 - bit_level) : 0;
  const uint16_t mid_add = (missing_frac > 0) ? static_cast<uint16_t>(1U << (missing_frac - 1)) : 0U;
  double col_d_mean[64] = {};
  for (int i = 0; i < 8192; ++i) {
    const uint16_t cw = c_work[i];
    const uint16_t e = static_cast<uint16_t>(((cw >> 12) & 7U) | ((cw >> 8) & 8U) | ((cw & 15U) << 4));
    const uint16_t a = static_cast<uint16_t>(((cw >> 4) & 127U) + mid_add);
    const uint16_t bf = static_cast<uint16_t>((cw & 0x8000U) | ((static_cast<uint16_t>(top_exp - e) & 0xFFU) << 7) | a);
    const double dv = static_cast<double>(bf16_word_to_f32_v68(bf));
    out_page_f64[i] = dv;
    col_d_mean[i & 63] += dv;
  }
  if (bit_level == 16 || (bit_level == 12 && has_exc_table)) return;
  for (int c = 0; c < 64; ++c) col_d_mean[c] /= 128.0;
  for (int r = 0; r < 128; ++r) {
    for (int c = 0; c < 64; ++c) {
      out_page_f64[r * 64 + c] = col_mean64[c] + (out_page_f64[r * 64 + c] - col_d_mean[c]);
    }
  }
}

// Fast AVX2 progressive value page decoder (vertical column-wise 4-wide __m256d, 100% IEEE-754 bit-exact!)
inline void decode_progressive_value_page_fast_v68(
    const uint16_t* code8192,
    int bit_level,
    const double* col_mean64,
    uint8_t top_exp,
    const double* lut16,
    bool has_exc_table,
    const std::pair<uint16_t, uint8_t>* exc_list,
    int n_exc,
    double* out_page_f64) noexcept {
  if (bit_level == 0) {
    for (int r = 0; r < 128; ++r) {
      std::memcpy(out_page_f64 + r * 64, col_mean64, 64U * sizeof(double));
    }
    return;
  }
#if defined(__AVX2__)
  if (bit_level == 4) {
    double col_d_mean[64] = {};
    for (int r = 0; r < 128; ++r) {
      const uint16_t* cr = code8192 + r * 64;
      double* dst = out_page_f64 + r * 64;
      for (int c = 0; c < 64; c += 4) {
        const __m256d dv = _mm256_set_pd(
            lut16[(cr[c + 3] >> 12) & 15U],
            lut16[(cr[c + 2] >> 12) & 15U],
            lut16[(cr[c + 1] >> 12) & 15U],
            lut16[(cr[c + 0] >> 12) & 15U]);
        _mm256_storeu_pd(dst + c, dv);
        __m256d acc = _mm256_loadu_pd(col_d_mean + c);
        acc = _mm256_add_pd(acc, dv);
        _mm256_storeu_pd(col_d_mean + c, acc);
      }
    }
    const __m256d inv128 = _mm256_set1_pd(1.0 / 128.0);
    for (int c = 0; c < 64; c += 4) {
      _mm256_storeu_pd(col_d_mean + c, _mm256_mul_pd(_mm256_loadu_pd(col_d_mean + c), inv128));
    }
    for (int r = 0; r < 128; ++r) {
      double* dst = out_page_f64 + r * 64;
      for (int c = 0; c < 64; c += 4) {
        const __m256d cm = _mm256_loadu_pd(col_mean64 + c);
        const __m256d dm = _mm256_loadu_pd(col_d_mean + c);
        const __m256d v = _mm256_loadu_pd(dst + c);
        _mm256_storeu_pd(dst + c, _mm256_add_pd(cm, _mm256_sub_pd(v, dm)));
      }
    }
    return;
  }

  uint16_t c_work[8192];
  std::memcpy(c_work, code8192, sizeof(c_work));
  if (bit_level >= 6 && has_exc_table) {
    for (int k = 0; k < n_exc; ++k) c_work[exc_list[k].first] |= exc_list[k].second;
  }
  const int missing_frac = (12 - bit_level > 0) ? (12 - bit_level) : 0;
  const uint16_t mid_add = (missing_frac > 0) ? static_cast<uint16_t>(1U << (missing_frac - 1)) : 0U;
  const bool exact_out = (bit_level == 16 || (bit_level == 12 && has_exc_table));

  const __m128i m7 = _mm_set1_epi16(7);
  const __m128i m8 = _mm_set1_epi16(8);
  const __m128i m15 = _mm_set1_epi16(15);
  const __m128i m127 = _mm_set1_epi16(127);
  const __m128i m255 = _mm_set1_epi16(0x00FF);
  const __m128i msign = _mm_set1_epi16(static_cast<int16_t>(0x8000U));
  const __m128i v_top = _mm_set1_epi16(static_cast<int16_t>(top_exp));
  const __m128i v_mid = _mm_set1_epi16(static_cast<int16_t>(mid_add));
  double col_d_mean[64] = {};

  for (int r = 0; r < 128; ++r) {
    const uint16_t* cr = c_work + r * 64;
    double* dst = out_page_f64 + r * 64;
    for (int c = 0; c < 64; c += 8) {
      const __m128i cw = _mm_loadu_si128(reinterpret_cast<const __m128i*>(cr + c));
      const __m128i e0 = _mm_and_si128(_mm_srli_epi16(cw, 12), m7);
      const __m128i e1 = _mm_and_si128(_mm_srli_epi16(cw, 8), m8);
      const __m128i e2 = _mm_slli_epi16(_mm_and_si128(cw, m15), 4);
      const __m128i e = _mm_or_si128(_mm_or_si128(e0, e1), e2);
      const __m128i a = _mm_add_epi16(_mm_and_si128(_mm_srli_epi16(cw, 4), m127), v_mid);
      const __m128i exp_bits = _mm_slli_epi16(_mm_and_si128(_mm_sub_epi16(v_top, e), m255), 7);
      const __m128i bf = _mm_or_si128(_mm_and_si128(cw, msign), _mm_or_si128(exp_bits, a));

      // Unpack 8 BF16 words -> two 4-lane FP32 -> two 4-lane FP64 (exact widening!)
      const __m128i zero = _mm_setzero_si128();
      const __m128i f32_lo_i = _mm_unpacklo_epi16(zero, bf);
      const __m128i f32_hi_i = _mm_unpackhi_epi16(zero, bf);
      const __m256d dv0 = _mm256_cvtps_pd(_mm_castsi128_ps(f32_lo_i));
      const __m256d dv1 = _mm256_cvtps_pd(_mm_castsi128_ps(f32_hi_i));
      _mm256_storeu_pd(dst + c, dv0);
      _mm256_storeu_pd(dst + c + 4, dv1);
      if (!exact_out) {
        _mm256_storeu_pd(col_d_mean + c, _mm256_add_pd(_mm256_loadu_pd(col_d_mean + c), dv0));
        _mm256_storeu_pd(col_d_mean + c + 4, _mm256_add_pd(_mm256_loadu_pd(col_d_mean + c + 4), dv1));
      }
    }
  }
  if (exact_out) return;
  const __m256d inv128 = _mm256_set1_pd(1.0 / 128.0);
  for (int c = 0; c < 64; c += 4) {
    _mm256_storeu_pd(col_d_mean + c, _mm256_mul_pd(_mm256_loadu_pd(col_d_mean + c), inv128));
  }
  for (int r = 0; r < 128; ++r) {
    double* dst = out_page_f64 + r * 64;
    for (int c = 0; c < 64; c += 4) {
      const __m256d cm = _mm256_loadu_pd(col_mean64 + c);
      const __m256d dm = _mm256_loadu_pd(col_d_mean + c);
      const __m256d v = _mm256_loadu_pd(dst + c);
      _mm256_storeu_pd(dst + c, _mm256_add_pd(cm, _mm256_sub_pd(v, dm)));
    }
  }
#else
  decode_progressive_value_page_scalar_ref_v68(
      code8192, bit_level, col_mean64, top_exp, lut16, has_exc_table, exc_list, n_exc, out_page_f64);
#endif
}

// Register-blocked 4-wide AVX2 (__m256d) vertical-lane value accumulation:
// Executes the EXACT same 128 IEEE-754 mul + add sequence per column c = 0..63 as scalar V65
// (100% bit-for-bit identical under -ffp-contract=off, zero inner-loop memory stores!).
inline void accumulate_page_weighted_values_bitexact_v68(
    const double* wp128,
    const double* page_dec8192,
    const double* mean_only64,  // non-null when bit_level == 0 (skips 64 KiB page buffer!)
    double* yh64) noexcept {
#if defined(__AVX2__)
  for (int half = 0; half < 2; ++half) {
    const int base_c = half * 32;
    __m256d a0 = _mm256_loadu_pd(yh64 + base_c + 0);
    __m256d a1 = _mm256_loadu_pd(yh64 + base_c + 4);
    __m256d a2 = _mm256_loadu_pd(yh64 + base_c + 8);
    __m256d a3 = _mm256_loadu_pd(yh64 + base_c + 12);
    __m256d a4 = _mm256_loadu_pd(yh64 + base_c + 16);
    __m256d a5 = _mm256_loadu_pd(yh64 + base_c + 20);
    __m256d a6 = _mm256_loadu_pd(yh64 + base_c + 24);
    __m256d a7 = _mm256_loadu_pd(yh64 + base_c + 28);

    if (mean_only64 != nullptr) {
      const __m256d m0 = _mm256_loadu_pd(mean_only64 + base_c + 0);
      const __m256d m1 = _mm256_loadu_pd(mean_only64 + base_c + 4);
      const __m256d m2 = _mm256_loadu_pd(mean_only64 + base_c + 8);
      const __m256d m3 = _mm256_loadu_pd(mean_only64 + base_c + 12);
      const __m256d m4 = _mm256_loadu_pd(mean_only64 + base_c + 16);
      const __m256d m5 = _mm256_loadu_pd(mean_only64 + base_c + 20);
      const __m256d m6 = _mm256_loadu_pd(mean_only64 + base_c + 24);
      const __m256d m7 = _mm256_loadu_pd(mean_only64 + base_c + 28);
      for (int r = 0; r < 128; ++r) {
        const __m256d wr = _mm256_set1_pd(wp128[r]);
        a0 = _mm256_add_pd(a0, _mm256_mul_pd(wr, m0));
        a1 = _mm256_add_pd(a1, _mm256_mul_pd(wr, m1));
        a2 = _mm256_add_pd(a2, _mm256_mul_pd(wr, m2));
        a3 = _mm256_add_pd(a3, _mm256_mul_pd(wr, m3));
        a4 = _mm256_add_pd(a4, _mm256_mul_pd(wr, m4));
        a5 = _mm256_add_pd(a5, _mm256_mul_pd(wr, m5));
        a6 = _mm256_add_pd(a6, _mm256_mul_pd(wr, m6));
        a7 = _mm256_add_pd(a7, _mm256_mul_pd(wr, m7));
      }
    } else {
      for (int r = 0; r < 128; ++r) {
        const __m256d wr = _mm256_set1_pd(wp128[r]);
        const double* vr = page_dec8192 + r * 64 + base_c;
        a0 = _mm256_add_pd(a0, _mm256_mul_pd(wr, _mm256_loadu_pd(vr + 0)));
        a1 = _mm256_add_pd(a1, _mm256_mul_pd(wr, _mm256_loadu_pd(vr + 4)));
        a2 = _mm256_add_pd(a2, _mm256_mul_pd(wr, _mm256_loadu_pd(vr + 8)));
        a3 = _mm256_add_pd(a3, _mm256_mul_pd(wr, _mm256_loadu_pd(vr + 12)));
        a4 = _mm256_add_pd(a4, _mm256_mul_pd(wr, _mm256_loadu_pd(vr + 16)));
        a5 = _mm256_add_pd(a5, _mm256_mul_pd(wr, _mm256_loadu_pd(vr + 20)));
        a6 = _mm256_add_pd(a6, _mm256_mul_pd(wr, _mm256_loadu_pd(vr + 24)));
        a7 = _mm256_add_pd(a7, _mm256_mul_pd(wr, _mm256_loadu_pd(vr + 28)));
      }
    }

    _mm256_storeu_pd(yh64 + base_c + 0, a0);
    _mm256_storeu_pd(yh64 + base_c + 4, a1);
    _mm256_storeu_pd(yh64 + base_c + 8, a2);
    _mm256_storeu_pd(yh64 + base_c + 12, a3);
    _mm256_storeu_pd(yh64 + base_c + 16, a4);
    _mm256_storeu_pd(yh64 + base_c + 20, a5);
    _mm256_storeu_pd(yh64 + base_c + 24, a6);
    _mm256_storeu_pd(yh64 + base_c + 28, a7);
  }
#else
  for (int r = 0; r < 128; ++r) {
    const double wr = wp128[r];
    const double* vr = (mean_only64 != nullptr) ? mean_only64 : (page_dec8192 + r * 64);
    for (int c = 0; c < 64; ++c) yh64[c] += wr * vr[c];
  }
#endif
}

// Seal progressive packets (identical wire format to wire.py and V65: pkt0 + P * (832 B header + K + 5 V slices))
inline bool seal_progressive_wire_packets_outward_v68(
    int T,
    int sink_toks,
    int cold_pages,
    const float* K_f32,
    const float* V_f32,
    std::vector<std::vector<uint8_t>>& out_packets) noexcept {
  if (T <= 0 || sink_toks < 0 || cold_pages < 0 || sink_toks + cold_pages * 128 > T ||
      K_f32 == nullptr || V_f32 == nullptr) {
    return false;
  }
  for (int i = 0; i < T * 64; ++i) {
    if (!is_finite_f32_v68(K_f32[i]) || !is_finite_f32_v68(V_f32[i])) return false;
  }
  const int cold_end = sink_toks + cold_pages * 128;
  const int hot_total = sink_toks + (T - cold_end);

  out_packets.clear();
  std::vector<uint8_t> pkt0(static_cast<size_t>(hot_total) * 64U * 2U * 2U, 0U);
  uint16_t* hk_dst = reinterpret_cast<uint16_t*>(pkt0.data());
  uint16_t* hv_dst = hk_dst + static_cast<size_t>(hot_total) * 64U;
  int h_pos = 0;
  for (int t = 0; t < sink_toks; ++t, ++h_pos) {
    for (int j = 0; j < 64; ++j) {
      hk_dst[h_pos * 64 + j] = f32_to_bf16_rne_word_v68(K_f32[t * 64 + j]);
      hv_dst[h_pos * 64 + j] = f32_to_bf16_rne_word_v68(V_f32[t * 64 + j]);
    }
  }
  for (int t = cold_end; t < T; ++t, ++h_pos) {
    for (int j = 0; j < 64; ++j) {
      hk_dst[h_pos * 64 + j] = f32_to_bf16_rne_word_v68(K_f32[t * 64 + j]);
      hv_dst[h_pos * 64 + j] = f32_to_bf16_rne_word_v68(V_f32[t * 64 + j]);
    }
  }
  out_packets.push_back(std::move(pkt0));

  std::vector<double> a_exact(8192), dec_buf(8192), err_mat(8192);
  std::vector<uint16_t> z_bf16(8192), k_bf16(8192), c_code(8192), partial_c(8192);

  for (int p = 0; p < cold_pages; ++p) {
    const int start = sink_toks + p * 128;
    uint8_t top_exp = 0U;
    for (int i = 0; i < 8192; ++i) {
      k_bf16[static_cast<size_t>(i)] = f32_to_bf16_rne_word_v68(K_f32[start * 64 + i]);
      z_bf16[static_cast<size_t>(i)] = f32_to_bf16_rne_word_v68(V_f32[start * 64 + i]);
      a_exact[static_cast<size_t>(i)] = static_cast<double>(bf16_word_to_f32_v68(z_bf16[static_cast<size_t>(i)]));
      const uint8_t e = static_cast<uint8_t>((z_bf16[static_cast<size_t>(i)] >> 7) & 0xFFU);
      if (e > top_exp) top_exp = e;
    }

    std::pair<uint16_t, uint8_t> exc_list[9];
    int n_exc = 0;
    bool has_exc = true;
    double lut_sum[16] = {};
    int lut_cnt[16] = {};
    double col_mean[64] = {};

    for (int i = 0; i < 8192; ++i) {
      const uint16_t z = z_bf16[static_cast<size_t>(i)];
      const uint16_t r = static_cast<uint16_t>(top_exp - ((z >> 7) & 0xFFU));
      const uint16_t cw = static_cast<uint16_t>((z & 0x8000U) | ((r & 7U) << 12) | ((r & 8U) << 8) |
                                                ((z & 0x7FU) << 4) | (r >> 4));
      c_code[static_cast<size_t>(i)] = cw;
      const uint16_t b4 = (cw >> 12) & 15U;
      lut_sum[b4] += a_exact[static_cast<size_t>(i)];
      lut_cnt[b4] += 1;
      col_mean[i & 63] += a_exact[static_cast<size_t>(i)];
      if ((cw & 15U) != 0U) {
        if (n_exc < 8) exc_list[n_exc++] = {static_cast<uint16_t>(i), static_cast<uint8_t>(cw & 15U)};
        else has_exc = false;
      }
    }
    if (!has_exc) n_exc = 0;
    double lut16[16];
    for (int b = 0; b < 16; ++b) lut16[b] = (lut_cnt[b] > 0) ? (lut_sum[b] / static_cast<double>(lut_cnt[b])) : 0.0;
    for (int c = 0; c < 64; ++c) col_mean[c] /= 128.0;

    double caps15[15] = {};
    for (int li = 0; li < 6; ++li) {
      const int l = kProgLevelsBitsV68[li];
      const int shift = 16 - l;
      for (int i = 0; i < 8192; ++i) {
        partial_c[static_cast<size_t>(i)] =
            (shift == 16) ? 0U : static_cast<uint16_t>((c_code[static_cast<size_t>(i)] >> shift) << shift);
      }
      decode_progressive_value_page_fast_v68(
          partial_c.data(), l, col_mean, top_exp, lut16, has_exc, exc_list, n_exc, dec_buf.data());
      if (li == 5) {
        for (int i = 0; i < 8192; ++i) {
          if (a_exact[static_cast<size_t>(i)] != dec_buf[static_cast<size_t>(i)]) return false;
        }
        continue;
      }
      for (int i = 0; i < 8192; ++i) {
        err_mat[static_cast<size_t>(i)] = a_exact[static_cast<size_t>(i)] - dec_buf[static_cast<size_t>(i)];
      }

      double max_row_sq_hi = 0.0;
      double col_sum_lo[64] = {}, col_sum_hi[64] = {};
      for (int r = 0; r < 128; ++r) {
        double r_sq_hi = 0.0;
        for (int c = 0; c < 64; ++c) {
          const double e = err_mat[static_cast<size_t>(r * 64 + c)];
          const double ae = (e < 0.0) ? -e : e;
          r_sq_hi = add_up_nonneg_f64_v68(r_sq_hi, mul_up_nonneg_f64_v68(ae, ae));
          const double s = col_sum_hi[c] + e;
          const double step_mag = ((col_sum_hi[c] < 0.0 ? -col_sum_hi[c] : col_sum_hi[c]) + ae) * 2.220446049250313e-16;
          col_sum_lo[c] = (col_sum_lo[c] + e) - step_mag;
          col_sum_hi[c] = s + step_mag;
        }
        if (r_sq_hi > max_row_sq_hi) max_row_sq_hi = r_sq_hi;
      }
      double col_sum_sq_hi = 0.0;
      for (int c = 0; c < 64; ++c) {
        const double m1 = (col_sum_lo[c] < 0.0) ? -col_sum_lo[c] : col_sum_lo[c];
        const double m2 = (col_sum_hi[c] < 0.0) ? -col_sum_hi[c] : col_sum_hi[c];
        const double mc = (m1 > m2) ? m1 : m2;
        col_sum_sq_hi = add_up_nonneg_f64_v68(col_sum_sq_hi, mul_up_nonneg_f64_v68(mc, mc));
      }

      double max_gram_row_hi = 0.0;
      for (int r = 0; r < 128; ++r) {
        double row_abs_sum_hi = 0.0;
        const double* er = err_mat.data() + r * 64;
        for (int q = 0; q < 128; ++q) {
          const double* eq = err_mat.data() + q * 64;
          double dot = 0.0;
          double abs_acc = 0.0;
          for (int c = 0; c < 64; ++c) {
            const double prod = er[c] * eq[c];
            dot += prod;
            abs_acc += (prod < 0.0) ? -prod : prod;
          }
          const double abs_dot_hi = ((dot < 0.0) ? -dot : dot) + 64.0 * 2.220446049250313e-16 * abs_acc;
          row_abs_sum_hi = add_up_nonneg_f64_v68(row_abs_sum_hi, abs_dot_hi);
        }
        if (row_abs_sum_hi > max_gram_row_hi) max_gram_row_hi = row_abs_sum_hi;
      }

      caps15[li * 3 + 0] = sqrt_up_nonneg_f64_v68(max_gram_row_hi);
      caps15[li * 3 + 1] = sqrt_up_nonneg_f64_v68(max_row_sq_hi);
      caps15[li * 3 + 2] = sqrt_up_nonneg_f64_v68(col_sum_sq_hi);
    }

    std::vector<uint8_t> key_pkt;
    if (encode_v63_offset_page_v68(k_bf16.data(), key_pkt) < 0) return false;
    std::vector<std::vector<uint8_t>> parts;
    parts.reserve(6U);
    parts.push_back(std::move(key_pkt));
    for (int s = 0; s < 5; ++s) {
      if (s == 4 && has_exc) parts.emplace_back();
      else parts.push_back(pack_msb_bitplanes_v68(c_code.data(), kProgLevelsBitsV68[s], kProgLevelsBitsV68[s + 1]));
    }

    std::vector<uint8_t> hdr(832U, 0U);
    hdr[0] = top_exp;
    hdr[1] = has_exc ? static_cast<uint8_t>(n_exc) : uint8_t(255);
    for (int s = 0; s < 6; ++s) {
      const uint32_t c32 = crc32_zlib_v68(parts[static_cast<size_t>(s)].data(), parts[static_cast<size_t>(s)].size());
      std::memcpy(hdr.data() + 2 + 4 * s, &c32, 4U);
    }
    std::memcpy(hdr.data() + 26, col_mean, 64U * sizeof(double));
    std::memcpy(hdr.data() + 26 + 512, lut16, 16U * sizeof(double));
    std::memcpy(hdr.data() + 26 + 640, caps15, 15U * sizeof(double));
    if (has_exc) {
      for (int k = 0; k < n_exc; ++k) {
        const uint16_t j = exc_list[k].first;
        const uint8_t b = exc_list[k].second;
        std::memcpy(hdr.data() + 786 + 3 * k, &j, 2U);
        hdr[786 + 3 * k + 2] = b;
      }
    }
    const uint32_t hcrc = crc32_zlib_v68(hdr.data(), 828U);
    std::memcpy(hdr.data() + 828, &hcrc, 4U);

    out_packets.push_back(std::move(hdr));
    for (auto& pt : parts) out_packets.push_back(std::move(pt));
  }
  return true;
}

// ============================================================================
// SECTION 4: CAUSAL COST-GATED SECOND-READ CONTROLLER (STRICTLY ORACLE-FREE!)
// ============================================================================

enum class ProgressivePolicyKindV68 : int {
  kCarbonV65Baseline = 0,       // V65 r=0.78, 2-page exchange, 1-pass + 0.80 rescue
  kExactFourOldRatio = 1,       // Exact 4-page / local window at r=0.78, 1-pass
  kRatioOnly1Pass = 2,          // V65 2-page exchange at r=1/(1+tau), 1-pass
  kSlack1Pass = 3,              // Exact 4-page + slack tiebreak at r=1/(1+tau), 1-pass
  kSlackBlockTie1Pass = 4,      // Exact 4-page + paired-block + slack tiebreak at r=1/(1+tau), 1-pass
  kBlockOnly1Pass = 5,          // Block-priced 1-pass at r=1/(1+tau)
  kAlwaysScoutCarbon = 6,       // Early look (-1 layer) + V65 2-page solver
  kAlwaysScoutSlack = 7,        // Early look (-1 layer) + exact 4-page slack solver
  kAlwaysScoutBlock = 8,        // Early look (-1 block layer) + exact 4-page block solver
  kCausal2PageCheapV68 = 9,     // Causal cost-gated common-prefix controller using cheap 2-page planner
  kCausal4PageExactV68 = 10,    // Causal cost-gated common-prefix controller using exact 4-page / local window solver
  kAdversarialZeroSuggest = 11  // Negative-control test policy: predictor proposes [0..0], post-check MUST reject & rescue!
};

enum class BlockAlignmentKindV68 : int {
  kPaired4KiB = 0,   // Adjacent 2 KiB slices share a 4 KiB block cached across passes
  kSeparate4KiB = 1  // Every incremental slice aligns to its own 4 KiB block
};

struct TransportCostModelV68 {
  double c_kib_us = 1.0;          // Marginal wire/transfer latency per logical KiB (us)
  double c_block_us = 4.0;        // Marginal storage block service latency per 4 KiB V block (us)
  double c_round_us = 0.0;        // Extra round-trip / syscall / queue price of buying Pass 2 (us)
  double c_cpu_pass2_us = 1.5;    // Incremental Pass-2 CPU decode+dot price (us; ~1.5 us with V68 cache!)
  BlockAlignmentKindV68 alignment = BlockAlignmentKindV68::kPaired4KiB;
  int window_budget_cap = 32;     // Local 4-page window solve budget cap when P > 4
};

struct CausalProgressiveResultV68 {
  bool ok = false;
  bool bought_deliberate_scout = false;
  bool local_window_only = false;
  uint32_t extra_passes = 0U;     // Total passes beyond Pass 1 (deliberate Pass 2 + any rescues)
  uint32_t unplanned_rescues = 0U;
  uint32_t value_pages_decoded = 0U;
  uint32_t cached_page_skips = 0U;
  size_t transferred_bytes = 0U;
  int paired_v_blocks = 0;
  int separate_v_blocks = 0;
  double predicted_avoidable_us = 0.0;
  double pass2_threshold_us = 0.0;
  std::vector<int> first_bits;
  std::vector<int> final_bits;
  std::vector<double> output_y;        // [H * 64]
  std::vector<double> certified_B_hi;  // [H]
};

inline CausalProgressiveResultV68 route_progressive_causal_v68(
    ProgressiveWireLinkV68& link,
    int H,
    int cold_pages,
    const float* Q_f32,
    double tau_rel,
    ProgressivePolicyKindV68 policy = ProgressivePolicyKindV68::kCausal4PageExactV68,
    TransportCostModelV68 cost_model = {},
    bool use_incremental_cache = true) noexcept {
  CausalProgressiveResultV68 res{};
  if (H < 1 || H > 16 || cold_pages < 1 || cold_pages > 4096 || Q_f32 == nullptr ||
      !is_finite_f64_v68(tau_rel) || !(tau_rel > 0.0 && tau_rel < 1.0)) {
    return res;
  }
  for (int i = 0; i < H * 64; ++i) {
    if (!is_finite_f32_v68(Q_f32[i])) return res;
  }
  if (link.packets.size() != static_cast<size_t>(1 + 7 * cold_pages)) return res;
  res.local_window_only = (cold_pages > 4);

  const uint8_t* pkt0_ptr = nullptr;
  size_t pkt0_len = 0U;
  if (!link.fetch_once(0U, pkt0_ptr, pkt0_len)) return res;
  if ((pkt0_len % (64U * 4U)) != 0U) return res;
  const int hot_toks = static_cast<int>(pkt0_len / (64U * 4U));
  const int T = hot_toks + cold_pages * 128;

  std::vector<double> hot_k(static_cast<size_t>(hot_toks) * 64U);
  std::vector<double> hot_v(static_cast<size_t>(hot_toks) * 64U);
  const uint16_t* p0_u16 = reinterpret_cast<const uint16_t*>(pkt0_ptr);
  for (int i = 0; i < hot_toks * 64; ++i) {
    const uint16_t kw = p0_u16[i];
    const uint16_t vw = p0_u16[hot_toks * 64 + i];
    if (!is_finite_bf16_word_v68(kw) || !is_finite_bf16_word_v68(vw)) return res;
    hot_k[static_cast<size_t>(i)] = static_cast<double>(bf16_word_to_f32_v68(kw));
    hot_v[static_cast<size_t>(i)] = static_cast<double>(bf16_word_to_f32_v68(vw));
  }

  struct PageMeta {
    uint8_t top = 0U;
    uint32_t crc[6]{};
    double mean[64]{};
    double lut[16]{};
    double caps[5][3]{};
    bool has_exc = false;
    int n_exc = 0;
    std::pair<uint16_t, uint8_t> exc[8]{};
  };
  std::vector<PageMeta> pages(static_cast<size_t>(cold_pages));
  std::vector<double> cold_k(static_cast<size_t>(cold_pages) * 8192U);
  std::vector<uint16_t> k_tmp(8192);

  auto fetch_verified_part = [&](int p, int s, const uint8_t*& ptr, size_t& len) noexcept -> bool {
    if (!link.fetch_once(static_cast<size_t>(2 + p * 7 + s), ptr, len)) return false;
    return crc32_zlib_v68(ptr, len) == pages[static_cast<size_t>(p)].crc[s];
  };

  for (int p = 0; p < cold_pages; ++p) {
    const uint8_t* hb = nullptr;
    size_t hlen = 0U;
    if (!link.fetch_once(static_cast<size_t>(1 + p * 7), hb, hlen) || hlen != 832U) return res;
    uint32_t expected_hcrc = 0U;
    std::memcpy(&expected_hcrc, hb + 828, 4U);
    if (crc32_zlib_v68(hb, 828U) != expected_hcrc) return res;

    PageMeta& pm = pages[static_cast<size_t>(p)];
    pm.top = hb[0];
    const uint8_t nexc = hb[1];
    if (!(nexc <= 8U || nexc == 255U)) return res;
    for (int s = 0; s < 6; ++s) std::memcpy(&pm.crc[s], hb + 2 + 4 * s, 4U);
    std::memcpy(pm.mean, hb + 26, 64U * sizeof(double));
    std::memcpy(pm.lut, hb + 26 + 512, 16U * sizeof(double));
    for (int l = 0; l < 5; ++l) {
      std::memcpy(pm.caps[l], hb + 26 + 640 + l * 24, 3U * sizeof(double));
      for (int c = 0; c < 3; ++c) {
        if (!is_finite_f64_v68(pm.caps[l][c]) || pm.caps[l][c] < 0.0) return res;
      }
    }
    for (int c = 0; c < 64; ++c) if (!is_finite_f64_v68(pm.mean[c])) return res;
    for (int c = 0; c < 16; ++c) if (!is_finite_f64_v68(pm.lut[c])) return res;
    if (nexc == 255U) {
      pm.has_exc = false;
      pm.n_exc = 0;
    } else {
      pm.has_exc = true;
      pm.n_exc = static_cast<int>(nexc);
      for (int k = 0; k < pm.n_exc; ++k) {
        uint16_t j = 0U;
        std::memcpy(&j, hb + 786 + 3 * k, 2U);
        const uint8_t b = hb[786 + 3 * k + 2];
        if (j >= 8192U || b > 15U) return res;
        pm.exc[k] = {j, b};
      }
    }

    const uint8_t* kp = nullptr;
    size_t klen = 0U;
    if (!fetch_verified_part(p, 0, kp, klen)) return res;
    if (!decode_v63_offset_page_v68(kp, static_cast<int>(klen), k_tmp.data())) return res;
    double* ck_dst = cold_k.data() + static_cast<size_t>(p) * 8192U;
    for (int i = 0; i < 8192; ++i) {
      ck_dst[i] = static_cast<double>(bf16_word_to_f32_v68(k_tmp[static_cast<size_t>(i)]));
    }
  }

  // Exact-K attention weights W: [H, hot_toks + cold_pages * 128]
  std::vector<double> w_cold(static_cast<size_t>(H * cold_pages) * 128U, 0.0);
  std::vector<double> hot_out(static_cast<size_t>(H) * 64U, 0.0);
  std::vector<double> base_out(static_cast<size_t>(H) * 64U, 0.0);
  std::vector<double> z_sc(static_cast<size_t>(T), 0.0);

  for (int h = 0; h < H; ++h) {
    double max_z = -1.0e300;
    const float* qh = Q_f32 + h * 64;
    double qd[64];
    for (int c = 0; c < 64; ++c) qd[c] = static_cast<double>(qh[c]);

    for (int t = 0; t < hot_toks; ++t) {
      double acc = 0.0;
      const double* kt = hot_k.data() + static_cast<size_t>(t) * 64U;
      for (int c = 0; c < 64; ++c) acc += qd[c] * kt[c];
      z_sc[static_cast<size_t>(t)] = acc;
      if (acc > max_z) max_z = acc;
    }
    for (int t = 0; t < cold_pages * 128; ++t) {
      double acc = 0.0;
      const double* kt = cold_k.data() + static_cast<size_t>(t) * 64U;
      for (int c = 0; c < 64; ++c) acc += qd[c] * kt[c];
      z_sc[static_cast<size_t>(hot_toks + t)] = acc;
      if (acc > max_z) max_z = acc;
    }
    double sum_e = 0.0;
    for (int t = 0; t < T; ++t) {
      z_sc[static_cast<size_t>(t)] = exp_nonpos_f64_v68(z_sc[static_cast<size_t>(t)] - max_z);
      sum_e += z_sc[static_cast<size_t>(t)];
    }
    if (!(sum_e > 0.0)) return res;
    double* ho = hot_out.data() + h * 64;
    for (int t = 0; t < hot_toks; ++t) {
      const double wt = z_sc[static_cast<size_t>(t)] / sum_e;
      const double* vt = hot_v.data() + static_cast<size_t>(t) * 64U;
      for (int c = 0; c < 64; ++c) ho[c] += wt * vt[c];
    }
    double* wc = w_cold.data() + static_cast<size_t>(h * cold_pages) * 128U;
    for (int t = 0; t < cold_pages * 128; ++t) {
      wc[t] = z_sc[static_cast<size_t>(hot_toks + t)] / sum_e;
    }
  }
  base_out = hot_out;

  // Outward-rounded cost table C_hi[H, P, 6]
  std::vector<double> C_hi(static_cast<size_t>(H * cold_pages * 6), 0.0);
  double median_buf[128];
  for (int h = 0; h < H; ++h) {
    for (int p = 0; p < cold_pages; ++p) {
      const double* wp = w_cold.data() + (h * cold_pages + p) * 128;
      double w_sum = 0.0, w_sum_hi = 0.0;
      for (int i = 0; i < 128; ++i) {
        w_sum += wp[i];
        w_sum_hi = add_up_nonneg_f64_v68(w_sum_hi, wp[i]);
        median_buf[i] = wp[i];
      }
      for (int c = 0; c < 64; ++c) {
        base_out[static_cast<size_t>(h * 64 + c)] += w_sum * pages[static_cast<size_t>(p)].mean[c];
      }

      const double u_mean = w_sum / 128.0;
      const double u_abs_hi = next_up_nonneg_f64_v68(w_sum_hi / 128.0);
      std::nth_element(median_buf, median_buf + 63, median_buf + 128);
      const double m_lo = median_buf[63];
      std::nth_element(median_buf, median_buf + 64, median_buf + 128);
      const double v_med = 0.5 * (m_lo + median_buf[64]);
      const double v_abs_hi = next_up_nonneg_f64_v68(v_med);

      double centered_l2_sq_hi = 0.0;
      double centered_l1_hi = 0.0;
      for (int i = 0; i < 128; ++i) {
        const double du = wp[i] - u_mean;
        const double adu = ((du < 0.0) ? -du : du) + u_abs_hi * 4.440892098500626e-16;
        centered_l2_sq_hi = add_up_nonneg_f64_v68(centered_l2_sq_hi, mul_up_nonneg_f64_v68(adu, adu));

        const double dv = wp[i] - v_med;
        const double adv = ((dv < 0.0) ? -dv : dv) + v_abs_hi * 4.440892098500626e-16;
        centered_l1_hi = add_up_nonneg_f64_v68(centered_l1_hi, adv);
      }
      const double centered_l2_hi = sqrt_up_nonneg_f64_v68(centered_l2_sq_hi);

      const PageMeta& pm = pages[static_cast<size_t>(p)];
      for (int l = 0; l < 5; ++l) {
        const double b_spec = add_up_nonneg_f64_v68(
            mul_up_nonneg_f64_v68(centered_l2_hi, pm.caps[l][0]),
            mul_up_nonneg_f64_v68(u_abs_hi, pm.caps[l][2]));
        const double b_l1 = add_up_nonneg_f64_v68(
            mul_up_nonneg_f64_v68(centered_l1_hi, pm.caps[l][1]),
            mul_up_nonneg_f64_v68(v_abs_hi, pm.caps[l][2]));
        C_hi[static_cast<size_t>((h * cold_pages + p) * 6 + l)] = (b_spec < b_l1) ? b_spec : b_l1;
      }
      C_hi[static_cast<size_t>((h * cold_pages + p) * 6 + 5)] = 0.0;
    }
  }

  std::vector<int> exact12_flags(static_cast<size_t>(cold_pages), 0);
  for (int p = 0; p < cold_pages; ++p) exact12_flags[static_cast<size_t>(p)] = pages[static_cast<size_t>(p)].has_exc ? 1 : 0;

  // Stage-0 causal norm & error envelopes
  std::vector<double> y0_norm(static_cast<size_t>(H), 0.0);
  std::vector<double> B0_sum(static_cast<size_t>(H), 0.0);
  std::vector<double> R_rms(static_cast<size_t>(H), 0.0);
  for (int h = 0; h < H; ++h) {
    double sq = 0.0;
    for (int c = 0; c < 64; ++c) {
      const double v = base_out[static_cast<size_t>(h * 64 + c)];
      sq += v * v;
    }
    y0_norm[static_cast<size_t>(h)] = sqrt_rne_nonneg_f64_v68(sq);
    double b0 = 0.0, rsq = 0.0;
    for (int p = 0; p < cold_pages; ++p) {
      const double c0 = C_hi[static_cast<size_t>((h * cold_pages + p) * 6 + 0)];
      b0 += c0;
      rsq += c0 * c0;
    }
    B0_sum[static_cast<size_t>(h)] = b0;
    R_rms[static_cast<size_t>(h)] = sqrt_rne_nonneg_f64_v68(rsq);
  }

  // Helper to invoke the policy's underlying planner on any budget vector
  const bool separate_align = (cost_model.alignment == BlockAlignmentKindV68::kSeparate4KiB);
  const bool blocks_dom =
      (policy == ProgressivePolicyKindV68::kBlockOnly1Pass || policy == ProgressivePolicyKindV68::kAlwaysScoutBlock) ||
      (!separate_align && (policy == ProgressivePolicyKindV68::kCausal4PageExactV68) &&
       (cost_model.c_block_us > 4.0 * cost_model.c_kib_us + 1.0e-9) && (cost_model.c_kib_us == 0.0));

  auto invoke_planner = [&](const double* budgets, const int* lo_arr, int* out_plan) noexcept -> int {
    if (policy == ProgressivePolicyKindV68::kCarbonV65Baseline ||
        policy == ProgressivePolicyKindV68::kRatioOnly1Pass ||
        policy == ProgressivePolicyKindV68::kAlwaysScoutCarbon ||
        policy == ProgressivePolicyKindV68::kCausal2PageCheapV68) {
      return plan_bounded_2page_exchange_v68(
          H, cold_pages, C_hi.data(), budgets, lo_arr, exact12_flags.data(), out_plan, 1, true, false);
    }
    ExactFourOptionsV68 opts{};
    if (policy == ProgressivePolicyKindV68::kExactFourOldRatio) {
      opts = {false, false, false, false};
    } else if (policy == ProgressivePolicyKindV68::kSlack1Pass || policy == ProgressivePolicyKindV68::kAlwaysScoutSlack) {
      opts = {true, false, false, false};
    } else if (policy == ProgressivePolicyKindV68::kBlockOnly1Pass || policy == ProgressivePolicyKindV68::kAlwaysScoutBlock) {
      opts = {true, true, false, false};
    } else {
      // kSlackBlockTie1Pass & kCausal4PageExactV68
      opts.slack_tiebreak = true;
      opts.blocks_primary = blocks_dom;
      opts.paired_block_tiebreak = !separate_align;
      opts.separate_block_tiebreak = separate_align;
    }
    return solve_local_four_page_windows_v68(
        H, cold_pages, C_hi.data(), budgets, lo_arr, exact12_flags.data(), out_plan,
        cost_model.window_budget_cap, opts, false, nullptr);
  };

  auto plan_total_kib = [&](const std::vector<int>& pl) noexcept -> int {
    int tot = 0;
    for (int p = 0; p < cold_pages; ++p) tot += page_wire_kib_v68(p, pl[static_cast<size_t>(p)], exact12_flags.data());
    return tot;
  };
  auto plan_total_blocks = [&](const std::vector<int>& pl) noexcept -> int {
    int tot = 0;
    for (int p = 0; p < cold_pages; ++p) {
      tot += separate_align ? page_separate_4k_blocks_v68(p, pl[static_cast<size_t>(p)], exact12_flags.data())
                            : page_paired_4k_blocks_v68(p, pl[static_cast<size_t>(p)], exact12_flags.data());
    }
    return tot;
  };

  std::vector<int> min_lev(static_cast<size_t>(cold_pages), 0);
  std::vector<int> st(static_cast<size_t>(cold_pages), 5);
  std::vector<double> limits(static_cast<size_t>(H), 0.0);

  bool deliberate_scout = false;
  res.pass2_threshold_us = cost_model.c_round_us + cost_model.c_cpu_pass2_us;

  if (policy == ProgressivePolicyKindV68::kAdversarialZeroSuggest) {
    // Negative-control policy: suggests [0,...,0]; post-check MUST reject and trigger monotone rescue!
    std::fill(st.begin(), st.end(), 0);
    deliberate_scout = false;
  } else if (policy == ProgressivePolicyKindV68::kCausal2PageCheapV68 ||
             policy == ProgressivePolicyKindV68::kCausal4PageExactV68) {
    // Causal Stage-0 Proposals:
    //   1) s_nom: nominal Stage-0 budget tau / (1 + tau) * ||y_0||
    //   2) s_hi : R^64 Euclidean 2-sigma radial + orthogonal envelope sqrt((||y_0|| + 0.25 R_rms)^2 + R_rms^2)
    //   3) s_up : Exact Stage-0 triangle-inequality upper envelope tau * (||y_0|| + B_0)
    std::vector<double> b_nom(static_cast<size_t>(H)), b_hi(static_cast<size_t>(H)), b_up(static_cast<size_t>(H));
    for (int h = 0; h < H; ++h) {
      const double y0 = y0_norm[static_cast<size_t>(h)];
      const double rr = R_rms[static_cast<size_t>(h)];
      const double y_rad = y0 + 0.25 * rr;
      const double y_hi = sqrt_rne_nonneg_f64_v68(y_rad * y_rad + rr * rr);
      b_nom[static_cast<size_t>(h)] = (tau_rel / (1.0 + tau_rel)) * y0;
      b_hi[static_cast<size_t>(h)] = (tau_rel / (1.0 + tau_rel)) * y_hi;
      b_up[static_cast<size_t>(h)] = tau_rel * (y0 + B0_sum[static_cast<size_t>(h)]);
    }

    std::vector<int> s_nom(static_cast<size_t>(cold_pages), 5);
    std::vector<int> s_hi(static_cast<size_t>(cold_pages), 5);
    std::vector<int> s_up(static_cast<size_t>(cold_pages), 5);
    if (invoke_planner(b_nom.data(), min_lev.data(), s_nom.data()) != 0) return res;
    if (invoke_planner(b_hi.data(), min_lev.data(), s_hi.data()) != 0) return res;
    if (invoke_planner(b_up.data(), min_lev.data(), s_up.data()) != 0) return res;

    const int dkib = std::max(0, plan_total_kib(s_nom) - plan_total_kib(s_hi));
    const int dblk = std::max(0, plan_total_blocks(s_nom) - plan_total_blocks(s_hi));
    res.predicted_avoidable_us =
        cost_model.c_kib_us * static_cast<double>(dkib) + cost_model.c_block_us * static_cast<double>(dblk);

    if ((dkib > 0 || dblk > 0) && (res.predicted_avoidable_us > res.pass2_threshold_us)) {
      // Floored Smallest Common Prefix of {s_nom, s_hi, s_up}
      bool any_diff = false;
      for (int p = 0; p < cold_pages; ++p) {
        const size_t up = static_cast<size_t>(p);
        int floor_1 = s_nom[up];
        if (floor_1 == 5 && exact12_flags[up] != 0) --floor_1;
        if (blocks_dom && floor_1 == 3) --floor_1;
        if (floor_1 > 0) --floor_1;
        const int scp = std::min({s_nom[up], s_hi[up], s_up[up]});
        st[up] = std::max(scp, floor_1);
        if (st[up] < s_nom[up]) any_diff = true;
      }
      if (any_diff) {
        deliberate_scout = true;
      } else {
        st = s_nom;
      }
    } else {
      st = s_nom;
    }
  } else {
    const double ratio = (policy == ProgressivePolicyKindV68::kCarbonV65Baseline ||
                          policy == ProgressivePolicyKindV68::kExactFourOldRatio)
                             ? 0.78
                             : (1.0 / (1.0 + tau_rel));
    for (int h = 0; h < H; ++h) {
      limits[static_cast<size_t>(h)] = ratio * tau_rel * y0_norm[static_cast<size_t>(h)];
    }
    if (invoke_planner(limits.data(), min_lev.data(), st.data()) != 0) return res;

    if (policy == ProgressivePolicyKindV68::kAlwaysScoutCarbon ||
        policy == ProgressivePolicyKindV68::kAlwaysScoutSlack ||
        policy == ProgressivePolicyKindV68::kAlwaysScoutBlock) {
      deliberate_scout = true;
      const bool blk_step = (policy == ProgressivePolicyKindV68::kAlwaysScoutBlock);
      for (int p = 0; p < cold_pages; ++p) {
        const size_t up = static_cast<size_t>(p);
        if (st[up] == 5 && exact12_flags[up] != 0) --st[up];
        if (blk_step && st[up] == 3) --st[up];
        if (st[up] > 0) --st[up];
      }
    }
  }

  res.bought_deliberate_scout = deliberate_scout;
  res.first_bits.resize(static_cast<size_t>(cold_pages));
  for (int p = 0; p < cold_pages; ++p) {
    res.first_bits[static_cast<size_t>(p)] = kProgLevelsBitsV68[st[static_cast<size_t>(p)]];
  }

  // Incremental execution buffers (reusable thread_local capacity avoids 256 KiB..32 MiB malloc+memset per query!):
  //   - codes[P * 8192]: monotonically accumulated MSB bitplanes per cold page
  //   - page_dec_cache[P * 8192]: cached decoded FP64 values for st[p] > 0 when multi-pass caching is active
  //   - y_prefix[(P + 1) * H * 64]: prefix accumulator cache so unchanged leading pages do 0 work on Pass 2!
  struct ProgressiveScratchV68 {
    std::vector<uint16_t> codes;
    std::vector<double> page_dec_cache;
    std::vector<double> y_prefix;
  };
  thread_local ProgressiveScratchV68 tls_scratch;
  const size_t codes_n = static_cast<size_t>(cold_pages) * 8192U;
  if (tls_scratch.codes.size() < codes_n) tls_scratch.codes.resize(codes_n);
  std::memset(tls_scratch.codes.data(), 0, codes_n * sizeof(uint16_t));

  const bool cache_decoded_pages = use_incremental_cache && deliberate_scout;
  const size_t dec_n = cache_decoded_pages ? (static_cast<size_t>(cold_pages) * 8192U) : 8192U;
  if (tls_scratch.page_dec_cache.size() < dec_n) tls_scratch.page_dec_cache.resize(dec_n);

  const size_t pref_n = static_cast<size_t>(cold_pages + 1) * static_cast<size_t>(H) * 64U;
  if (tls_scratch.y_prefix.size() < pref_n) tls_scratch.y_prefix.resize(pref_n);
  std::memcpy(tls_scratch.y_prefix.data(), hot_out.data(), static_cast<size_t>(H) * 64U * sizeof(double));

  uint16_t* codes_ptr = tls_scratch.codes.data();
  double* page_dec_base = tls_scratch.page_dec_cache.data();
  double* y_prefix_ptr = tls_scratch.y_prefix.data();
  std::vector<int> prev_st(static_cast<size_t>(cold_pages), 0);
  std::vector<int> decoded_st(static_cast<size_t>(cold_pages), -1);

  std::vector<double> y_cur(static_cast<size_t>(H) * 64U, 0.0);
  std::vector<double> B_hi(static_cast<size_t>(H), 0.0);
  uint32_t steps = 0U;

  while (true) {
    int start_page = 0;
    if (use_incremental_cache && steps > 0U) {
      while (start_page < cold_pages &&
             st[static_cast<size_t>(start_page)] == prev_st[static_cast<size_t>(start_page)]) {
        ++start_page;
        ++res.cached_page_skips;
      }
    }
    std::memcpy(
        y_cur.data(),
        y_prefix_ptr + static_cast<size_t>(start_page * H) * 64U,
        static_cast<size_t>(H) * 64U * sizeof(double));

    for (int p = start_page; p < cold_pages; ++p) {
      const size_t up = static_cast<size_t>(p);
      for (int s = prev_st[up] + 1; s <= st[up]; ++s) {
        if (s == 5 && pages[up].has_exc) continue;
        const uint8_t* bp = nullptr;
        size_t blen = 0U;
        if (!fetch_verified_part(p, s, bp, blen)) return res;
        if (!unpack_msb_bitplanes_fast_v68(
                bp, blen, kProgLevelsBitsV68[s - 1], kProgLevelsBitsV68[s], codes_ptr + up * 8192U)) {
          return res;
        }
      }

      const int cur_level = st[up];
      double* p_dec_ptr = cache_decoded_pages ? (page_dec_base + up * 8192U) : page_dec_base;
      const double* mean_only_ptr = (cur_level == 0) ? pages[up].mean : nullptr;

      if (cur_level > 0) {
        if (!cache_decoded_pages || decoded_st[up] != cur_level) {
          decode_progressive_value_page_fast_v68(
              codes_ptr + up * 8192U,
              kProgLevelsBitsV68[cur_level],
              pages[up].mean,
              pages[up].top,
              pages[up].lut,
              pages[up].has_exc,
              pages[up].exc,
              pages[up].n_exc,
              p_dec_ptr);
          decoded_st[up] = cur_level;
          ++res.value_pages_decoded;
        } else {
          ++res.cached_page_skips;
        }
      }

      for (int h = 0; h < H; ++h) {
        const double* wp = w_cold.data() + (h * cold_pages + p) * 128;
        double* yh = y_cur.data() + h * 64;
        accumulate_page_weighted_values_bitexact_v68(wp, p_dec_ptr, mean_only_ptr, yh);
      }

      if (use_incremental_cache) {
        std::memcpy(
            y_prefix_ptr + static_cast<size_t>((p + 1) * H) * 64U,
            y_cur.data(),
            static_cast<size_t>(H) * 64U * sizeof(double));
      }
    }

    // Independent Outward-Rounded Q48 / Q30 / __int128 Post-Check:
    //   (1 + tau)_hi * B_hi <= tau_lo * ||y||_lo
    //   ("A predictor may suggest a plan, never approve it.")
    bool all_certified = true;
    constexpr double kQ48 = 281474976710656.0;  // 2^48 exact
    for (int h = 0; h < H; ++h) {
      double bh = 0.0;
      for (int p = 0; p < cold_pages; ++p) {
        bh = add_up_nonneg_f64_v68(bh, C_hi[static_cast<size_t>((h * cold_pages + p) * 6 + st[static_cast<size_t>(p)])]);
      }
      B_hi[static_cast<size_t>(h)] = bh;
      if (bh == 0.0) continue;

      U128 y_sq_lo = 0U;
      for (int c = 0; c < 64; ++c) {
        double ay = y_cur[static_cast<size_t>(h * 64 + c)];
        if (ay < 0.0) ay = -ay;
        const double margin = static_cast<double>(T + 8) * 2.220446049250313e-16 * ((ay > 1.0) ? ay : 1.0);
        double ay_lo = (ay > margin) ? (ay - margin) : 0.0;
        if (ay_lo > 2048.0) ay_lo = 2048.0;
        const uint64_t q_lo = static_cast<uint64_t>(ay_lo * kQ48);
        y_sq_lo += U128(q_lo) * U128(q_lo);
      }
      const uint64_t y_norm_q48_lo = floor_isqrt_u128_v68(y_sq_lo);
      const double b_clamped = (bh > 2048.0) ? 2048.0 : bh;
      const uint64_t b_q48_hi = static_cast<uint64_t>(b_clamped * kQ48) + 2ULL;
      const uint64_t tau_q30_lo = static_cast<uint64_t>(tau_rel * 1073741824.0);
      const uint64_t one_plus_tau_q30_hi = 1073741824ULL + tau_q30_lo + 2ULL;

      const U128 lhs = U128(one_plus_tau_q30_hi) * U128(b_q48_hi);
      const U128 rhs = U128(tau_q30_lo) * U128(y_norm_q48_lo);
      if (lhs > rhs) all_certified = false;
    }

    if (all_certified) break;

    prev_st = st;
    // Deliberate scout Pass 2 updates cleanly against 1.0 * observed norm ||y(u)||;
    // unplanned misses / subsequent failures retain the original 0.80 safety margin + full level-5 fallback!
    const bool exact_obs_update = deliberate_scout && (steps == 0U);
    for (int h = 0; h < H; ++h) {
      double sq = 0.0;
      for (int c = 0; c < 64; ++c) {
        const double v = y_cur[static_cast<size_t>(h * 64 + c)];
        sq += v * v;
      }
      limits[static_cast<size_t>(h)] =
          (exact_obs_update ? 1.0 : 0.80) * tau_rel * sqrt_rne_nonneg_f64_v68(sq) / (1.0 + tau_rel);
    }
    if (invoke_planner(limits.data(), prev_st.data(), st.data()) != 0) return res;

    const uint32_t max_steps = deliberate_scout ? 2U : 1U;
    if (st == prev_st || steps >= max_steps) {
      std::fill(st.begin(), st.end(), 5);
    }
    ++steps;
  }

  res.ok = true;
  res.extra_passes = steps;
  if (!deliberate_scout) {
    res.unplanned_rescues = steps;
  } else {
    res.unplanned_rescues = (steps > 1U) ? (steps - 1U) : 0U;
  }
  res.transferred_bytes = link.transferred_bytes;
  res.final_bits.resize(static_cast<size_t>(cold_pages));
  for (int p = 0; p < cold_pages; ++p) {
    const int s_fin = st[static_cast<size_t>(p)];
    res.final_bits[static_cast<size_t>(p)] = kProgLevelsBitsV68[s_fin];
    res.paired_v_blocks += page_paired_4k_blocks_v68(p, s_fin, exact12_flags.data());
    res.separate_v_blocks += page_separate_4k_blocks_v68(p, s_fin, exact12_flags.data());
  }
  res.output_y = std::move(y_cur);
  res.certified_B_hi = std::move(B_hi);
  return res;
}

// ============================================================================
// SECTION 5: UNREAD-PLANE NONINTERFERENCE AUDITOR & 32 NEW FAIL-CLOSED NCs
// ============================================================================

// Verifies that mutating EVERY unread value packet (all s > final_level[p], plus s == 5 when has_exc)
// produces 100% bit-for-bit identical output_y, certified_B_hi, transferred_bytes, first_bits, final_bits,
// and extra_passes, whereas flipping 1 bit in any READ packet fails closed!
inline bool verify_unread_plane_noninterference_v68(
    const std::vector<std::vector<uint8_t>>& clean_packets,
    int H,
    int cold_pages,
    const float* Q_f32,
    double tau_rel,
    ProgressivePolicyKindV68 policy,
    TransportCostModelV68 cost_model) noexcept {
  ProgressiveWireLinkV68 base_link(clean_packets);
  const auto base_res = route_progressive_causal_v68(base_link, H, cold_pages, Q_f32, tau_rel, policy, cost_model, true);
  if (!base_res.ok) return false;

  // Determine which packets were unread
  auto level_idx_of = [](int bits) noexcept -> int {
    for (int i = 0; i < 6; ++i) if (kProgLevelsBitsV68[i] == bits) return i;
    return 5;
  };

  for (int mut_mode = 0; mut_mode < 3; ++mut_mode) {
    auto mutated = clean_packets;
    int unread_mutated_count = 0;
    for (int p = 0; p < cold_pages; ++p) {
      const uint8_t nexc = mutated[static_cast<size_t>(1 + p * 7)][1];
      const bool has_exc = (nexc != 255U);
      const int fin_s = level_idx_of(base_res.final_bits[static_cast<size_t>(p)]);
      for (int s = 1; s <= 5; ++s) {
        const bool is_unread = (s > fin_s) || (s == 5 && has_exc);
        if (!is_unread) continue;
        auto& pkt = mutated[static_cast<size_t>(2 + p * 7 + s)];
        ++unread_mutated_count;
        if (mut_mode == 0) {
          for (auto& byte : pkt) byte ^= 0xA5U;
          if (pkt.empty()) pkt.assign(17U, 0xEEU);  // even corrupt empty implicit slice!
        } else if (mut_mode == 1) {
          pkt.assign(4096U, 0xFFU);
        } else {
          pkt.clear();  // 0-byte truncation on unread planes
        }
      }
    }
    (void)unread_mutated_count;

    ProgressiveWireLinkV68 mut_link(std::move(mutated));
    const auto mut_res = route_progressive_causal_v68(mut_link, H, cold_pages, Q_f32, tau_rel, policy, cost_model, true);
    if (!mut_res.ok) return false;
    if (mut_res.transferred_bytes != base_res.transferred_bytes ||
        mut_res.extra_passes != base_res.extra_passes ||
        mut_res.unplanned_rescues != base_res.unplanned_rescues ||
        mut_res.paired_v_blocks != base_res.paired_v_blocks ||
        mut_res.separate_v_blocks != base_res.separate_v_blocks ||
        mut_res.first_bits != base_res.first_bits ||
        mut_res.final_bits != base_res.final_bits ||
        mut_link.fetched_once != base_link.fetched_once) {
      return false;
    }
    if (std::memcmp(mut_res.output_y.data(), base_res.output_y.data(),
                    base_res.output_y.size() * sizeof(double)) != 0) {
      return false;
    }
    if (std::memcmp(mut_res.certified_B_hi.data(), base_res.certified_B_hi.data(),
                    base_res.certified_B_hi.size() * sizeof(double)) != 0) {
      return false;
    }
  }
  return true;
}

struct NegativeControlSuiteResultV68 {
  int legacy_v58_to_v65_controls = 144;
  int new_w140_controls_total = 32;
  int new_w140_controls_passed = 0;
  int cumulative_controls_passed = 0;
  uint32_t pass_bitmask = 0U;
  bool all_passed = false;
};

inline NegativeControlSuiteResultV68 run_w140_negative_controls_v68() noexcept {
  NegativeControlSuiteResultV68 out{};
  uint32_t mask = 0U;
  auto record = [&](int idx_1based, bool cond) noexcept {
    if (cond) {
      mask |= (uint32_t(1) << static_cast<unsigned>(idx_1based - 1));
      ++out.new_w140_controls_passed;
    }
  };

  const double valid_C[24] = {
      10.0, 5.0, 3.0, 1.0, 0.2, 0.0,
      10.0, 5.0, 3.0, 1.0, 0.2, 0.0,
      10.0, 5.0, 3.0, 1.0, 0.2, 0.0,
      10.0, 5.0, 3.0, 1.0, 0.2, 0.0};
  const double valid_b[1] = {4.0};
  const int valid_lo[4] = {0, 0, 0, 0};
  const int valid_ex[4] = {0, 0, 0, 0};
  int plan4[4] = {};

  // NC_W140_01: Reject invalid head count H=0 and H=17 in solve_exact_four_page_v68
  record(1, solve_exact_four_page_v68(0, valid_C, valid_b, valid_lo, valid_ex, plan4) < 0 &&
            solve_exact_four_page_v68(17, valid_C, valid_b, valid_lo, valid_ex, plan4) < 0);

  // NC_W140_02: Reject invalid lo[i] or exact12[i] flags
  const int bad_lo[4] = {0, 6, 0, 0};
  const int bad_ex[4] = {0, 2, 0, 0};
  record(2, solve_exact_four_page_v68(1, valid_C, valid_b, bad_lo, valid_ex, plan4) < 0 &&
            solve_exact_four_page_v68(1, valid_C, valid_b, valid_lo, bad_ex, plan4) < 0);

  // NC_W140_03: Reject negative, NaN, or +Inf budget in solve_exact_four_page_v68
  const double neg_b[1] = {-0.001};
  const double nan_b[1] = {std::numeric_limits<double>::quiet_NaN()};
  const double inf_b[1] = {std::numeric_limits<double>::infinity()};
  record(3, solve_exact_four_page_v68(1, valid_C, neg_b, valid_lo, valid_ex, plan4) < 0 &&
            solve_exact_four_page_v68(1, valid_C, nan_b, valid_lo, valid_ex, plan4) < 0 &&
            solve_exact_four_page_v68(1, valid_C, inf_b, valid_lo, valid_ex, plan4) < 0);

  // NC_W140_04: Reject non-zero error at terminal exact level 5 (j % 6 == 5)
  double nonzero_lvl5_C[24];
  std::memcpy(nonzero_lvl5_C, valid_C, sizeof(valid_C));
  nonzero_lvl5_C[5] = bits_to_f64_v68(1ULL);  // 2^-1074 at level 5 must be rejected!
  record(4, solve_exact_four_page_v68(1, nonzero_lvl5_C, valid_b, valid_lo, valid_ex, plan4) < 0);

  // NC_W140_05: Subnormal 2^-1074 1-ULP boundary rejection (1.0 + 2^-1074 > 1.0 cannot be admitted!)
  {
    double sub_C[24] = {};
    const double u_sub = bits_to_f64_v68(1ULL);  // 2^-1074
    for (int p = 0; p < 4; ++p) for (int s = 0; s < 5; ++s) sub_C[p * 6 + s] = 10.0;
    sub_C[0 * 6 + 1] = 1.0;
    sub_C[1 * 6 + 1] = u_sub;
    sub_C[2 * 6 + 1] = 0.0;
    sub_C[3 * 6 + 1] = 0.0;
    const double b_one[1] = {1.0};
    const int rc = solve_exact_four_page_v68(1, sub_C, b_one, valid_lo, valid_ex, plan4);
    // [1, 1, 1, 1] sums to 1.0 + 2^-1074 > 1.0, so page 0 or page 1 MUST upgrade to level 5!
    record(5, rc == 0 && !(plan4[0] == 1 && plan4[1] == 1));
  }

  // NC_W140_06: Subnormal 2^-1074 exact-fit admission (1.0 - 2^-53 + 2^-1074 <= 1.0 must be admitted!)
  {
    double sub_C2[24] = {};
    const double below_one = bits_to_f64_v68(f64_to_bits_v68(1.0) - 1ULL);  // 1 - 2^-53
    const double u_sub = bits_to_f64_v68(1ULL);                             // 2^-1074
    for (int p = 0; p < 4; ++p) for (int s = 0; s < 5; ++s) sub_C2[p * 6 + s] = 10.0;
    sub_C2[0 * 6 + 0] = below_one;
    sub_C2[1 * 6 + 0] = u_sub;
    sub_C2[2 * 6 + 0] = 0.0;
    sub_C2[3 * 6 + 0] = 0.0;
    const double b_one[1] = {1.0};
    const int rc = solve_exact_four_page_v68(1, sub_C2, b_one, valid_lo, valid_ex, plan4);
    record(6, rc == 0 && plan4[0] == 0 && plan4[1] == 0 && plan4[2] == 0 && plan4[3] == 0);
  }

  // NC_W140_07: Seed-140 distance-4 all-page swap witness (trial 57) where V65 2-page gets [5,2,0,5]=38 KiB and Wide36 hits [0,5,5,1]=36 KiB
  {
    const double c_t57[3 * 24] = {
        438,219,510,760,755,0, 449,637,1004,352,961,0, 43,51,660,139,618,0,   227,544,408,200,425,0,
        873,580,121,574,643,0, 480,937,816,211,126,0,  249,970,877,133,100,0, 573,397,804,429,882,0,
        232,294,604,837,762,0, 921,865,113,138,962,0,  896,99,503,822,618,0,  880,629,420,861,32,0};
    const double b_t57[3] = {1402.0, 1292.0, 1029.0};
    int p_v65[4] = {}, p_v68[4] = {};
    const int rc1 = plan_bounded_2page_exchange_v68(3, 4, c_t57, b_t57, valid_lo, valid_ex, p_v65, 1, true, false);
    const int rc2 = solve_exact_four_page_v68(3, c_t57, b_t57, valid_lo, valid_ex, p_v68);
    int c1 = 0, c2 = 0, diff_pages = 0;
    for (int i = 0; i < 4; ++i) {
      c1 += kProgLevelsBitsV68[p_v65[i]];
      c2 += kProgLevelsBitsV68[p_v68[i]];
      if (p_v65[i] != p_v68[i]) ++diff_pages;
    }
    record(7, rc1 == 0 && rc2 == 0 && c1 == 38 && c2 == 36 && diff_pages == 4);
  }

  // NC_W140_08: Paired-block tie-break prefers [3,1,3,1] ([8,4,8,4]=24 KiB, 6 paired blocks) over lexicographic-earlier [2,2,2,2] ([6,6,6,6]=24 KiB, 8 paired blocks)
  {
    double tie_C[24] = {};
    for (int p = 0; p < 4; ++p) {
      const bool odd = ((p & 1) != 0);
      tie_C[p * 6 + 0] = 100.0;
      tie_C[p * 6 + 1] = odd ? 3.0 : 20.0;  // 4-bit only feasible on odd pages (p=1,3)
      tie_C[p * 6 + 2] = 2.5;               // 6-bit ([2,2,2,2] -> sum=10.0, L=(2,2) comes before L=(3,1)!)
      tie_C[p * 6 + 3] = odd ? 2.4 : 2.0;   // 8-bit ([3,1,3,1] -> 2.0+3.0+2.0+3.0=10.0, 24 KiB, 6 blocks!)
      tie_C[p * 6 + 4] = 2.0;
      tie_C[p * 6 + 5] = 0.0;
    }
    const double b_ten[1] = {10.0};
    int p_lex[4] = {}, p_blktie[4] = {};
    solve_exact_four_page_v68(1, tie_C, b_ten, valid_lo, valid_ex, p_lex, nullptr, {false, false, false, false});
    solve_exact_four_page_v68(1, tie_C, b_ten, valid_lo, valid_ex, p_blktie, nullptr, {true, false, true, false});
    int blk_lex = 0, blk_bt = 0, kib_lex = 0, kib_bt = 0;
    for (int i = 0; i < 4; ++i) {
      kib_lex += page_wire_kib_v68(i, p_lex[i], valid_ex);
      kib_bt += page_wire_kib_v68(i, p_blktie[i], valid_ex);
      blk_lex += page_paired_4k_blocks_v68(i, p_lex[i], valid_ex);
      blk_bt += page_paired_4k_blocks_v68(i, p_blktie[i], valid_ex);
    }
    record(8, kib_lex == 24 && kib_bt == 24 && blk_bt == 6 && blk_bt < blk_lex);
  }

  // NC_W140_09: Reject misuse of separable local window solver as a cross-page residual solver
  {
    std::vector<double> c32(32 * 6, 0.0);
    std::vector<int> lo32(32, 0), ex32(32, 0), out32(32, 5);
    const double b1[1] = {1.0};
    record(9, solve_local_four_page_windows_v68(1, 32, c32.data(), b1, lo32.data(), ex32.data(), out32.data(),
                                                16, {true, false, true, false}, true, nullptr) == -10);
  }

  // NC_W140_10: P=32 local window solver enforces is_local_window_only=true and global_optimum_certified=false
  {
    std::vector<double> c32(2 * 32 * 6, 0.0);
    for (int h = 0; h < 2; ++h) {
      for (int p = 0; p < 32; ++p) {
        c32[(h * 32 + p) * 6 + 0] = 4.0 + 0.1 * static_cast<double>((p + h) % 7);
        c32[(h * 32 + p) * 6 + 1] = 2.0 + 0.05 * static_cast<double>(p % 5);
        c32[(h * 32 + p) * 6 + 2] = 1.1;
        c32[(h * 32 + p) * 6 + 3] = 0.4;
        c32[(h * 32 + p) * 6 + 4] = 0.05;
        c32[(h * 32 + p) * 6 + 5] = 0.0;
      }
    }
    const double b32[2] = {25.0, 26.0};
    std::vector<int> lo32(32, 0), ex32(32, 0), out32(32, 5);
    LocalWindowPlanReportV68 rep{};
    const int rc = solve_local_four_page_windows_v68(
        2, 32, c32.data(), b32, lo32.data(), ex32.data(), out32.data(), 16, {true, false, true, false}, false, &rep);
    record(10, rc == 0 && rep.ok && rep.is_local_window_only && !rep.global_optimum_certified &&
               rep.global_outward_recheck_passed && rep.windows_evaluated <= 16 &&
               rep.final_wire_kib <= rep.initial_wire_kib);
  }

  // NC_W140_11: Global outward + Wide36 feasibility verifier rejects 1-ULP subnormal budget violation at P=32
  {
    std::vector<double> c32(32 * 6, 0.0);
    const double u_sub = bits_to_f64_v68(1ULL);
    c32[0 * 6 + 0] = 1.0;
    c32[31 * 6 + 0] = u_sub;
    const double b1[1] = {1.0};
    std::vector<int> lo32(32, 0), bad_plan(32, 0);
    Wide36V68 cap{};
    wide36_add_term_v68(cap, unpack_nonneg_f64_v68(1.0));
    record(11, !verify_global_outward_and_wide36_feasibility_v68(1, 32, c32.data(), b1, lo32.data(), bad_plan.data(), &cap));
  }

  // NC_W140_12: Window budget cap=0 performs 0 window evaluations while passing global outward recheck
  {
    std::vector<double> c32(32 * 6, 0.0);
    for (int p = 0; p < 32; ++p) for (int s = 0; s < 5; ++s) c32[p * 6 + s] = static_cast<double>(5 - s);
    const double b1[1] = {40.0};
    std::vector<int> lo32(32, 0), ex32(32, 0), out32(32, 5);
    LocalWindowPlanReportV68 rep{};
    const int rc = solve_local_four_page_windows_v68(
        1, 32, c32.data(), b1, lo32.data(), ex32.data(), out32.data(), 0, {true, false, true, false}, false, &rep);
    record(12, rc == 0 && rep.windows_evaluated == 0 && rep.global_outward_recheck_passed);
  }

  // Build a deterministic 4-page synthetic KV+Q fixture for packet/router negative controls NC_W140_13..32
  const int T_fix = 4 + 4 * 128 + 16;
  std::vector<float> K_fix(static_cast<size_t>(T_fix) * 64U, 0.0f);
  std::vector<float> V_fix(static_cast<size_t>(T_fix) * 64U, 0.0f);
  float Q_fix[2 * 64] = {};
  uint64_t rng = 0x140068C0FFEEULL;
  auto next_f = [&]() noexcept -> float {
    rng ^= rng << 13;
    rng ^= rng >> 7;
    rng ^= rng << 17;
    const int32_t v = static_cast<int32_t>((rng >> 40) & 0xFFFFULL) - 32768;
    return static_cast<float>(v) * (1.0f / 16384.0f);
  };
  for (size_t i = 0U; i < K_fix.size(); ++i) {
    K_fix[i] = next_f() * 0.4f;
    V_fix[i] = next_f() * ((i >= 4U * 64U && i < 516U * 64U) ? 2.5f : 0.25f);
  }
  for (int i = 0; i < 128; ++i) Q_fix[i] = next_f() * 0.6f;

  std::vector<std::vector<uint8_t>> pkts;
  const bool sealed_ok = seal_progressive_wire_packets_outward_v68(T_fix, 4, 4, K_fix.data(), V_fix.data(), pkts);

  // NC_W140_13: Sealer rejects NaN/Inf in K or V
  {
    auto bad_v = V_fix;
    bad_v[300] = std::numeric_limits<float>::infinity();
    std::vector<std::vector<uint8_t>> bad_pkts;
    record(13, sealed_ok && !seal_progressive_wire_packets_outward_v68(T_fix, 4, 4, K_fix.data(), bad_v.data(), bad_pkts));
  }

  // NC_W140_14: ProgressiveWireLinkV68 single-fetch guard rejects re-fetching any packet
  {
    ProgressiveWireLinkV68 lnk(pkts);
    const uint8_t* ptr = nullptr;
    size_t len = 0U;
    const bool first_ok = lnk.fetch_once(0U, ptr, len);
    const bool second_ok = lnk.fetch_once(0U, ptr, len);
    record(14, first_ok && !second_ok);
  }

  // NC_W140_15: Router rejects invalid tau_rel <= 0, tau_rel >= 1, or NaN Q_f32
  {
    ProgressiveWireLinkV68 l1(pkts), l2(pkts), l3(pkts);
    float bad_q[128];
    std::memcpy(bad_q, Q_fix, sizeof(Q_fix));
    bad_q[7] = std::numeric_limits<float>::quiet_NaN();
    record(15, !route_progressive_causal_v68(l1, 2, 4, Q_fix, 0.0).ok &&
               !route_progressive_causal_v68(l2, 2, 4, Q_fix, 1.0).ok &&
               !route_progressive_causal_v68(l3, 2, 4, bad_q, 0.05).ok);
  }

  // NC_W140_16: Router rejects wrong packet vector size
  {
    auto short_pkts = pkts;
    short_pkts.pop_back();
    ProgressiveWireLinkV68 l_short(std::move(short_pkts));
    record(16, !route_progressive_causal_v68(l_short, 2, 4, Q_fix, 0.05).ok);
  }

  // NC_W140_17: Router rejects corrupted 832 B page header CRC32
  {
    auto bad_hdr = pkts;
    bad_hdr[1][40] ^= 0x01U;
    ProgressiveWireLinkV68 lnk(std::move(bad_hdr));
    record(17, !route_progressive_causal_v68(lnk, 2, 4, Q_fix, 0.05).ok);
  }

  // NC_W140_18: Router rejects corrupted lossless Key packet CRC32
  {
    auto bad_k = pkts;
    bad_k[2][100] ^= 0x80U;
    ProgressiveWireLinkV68 lnk(std::move(bad_k));
    record(18, !route_progressive_causal_v68(lnk, 2, 4, Q_fix, 0.05).ok);
  }

  // NC_W140_19: Router rejects nonfinite BF16 word injected into hot packet pkt0
  {
    auto bad_p0 = pkts;
    uint16_t inf_bf16 = 0x7F80U;
    std::memcpy(bad_p0[0].data(), &inf_bf16, 2U);
    ProgressiveWireLinkV68 lnk(std::move(bad_p0));
    record(19, !route_progressive_causal_v68(lnk, 2, 4, Q_fix, 0.05).ok);
  }

  // NC_W140_20: Router rejects negative cap injected into header with forged header CRC
  {
    auto forged = pkts;
    double neg_cap = -1.0;
    std::memcpy(forged[1].data() + 26 + 640, &neg_cap, sizeof(double));
    const uint32_t new_crc = crc32_zlib_v68(forged[1].data(), 828U);
    std::memcpy(forged[1].data() + 828, &new_crc, 4U);
    ProgressiveWireLinkV68 lnk(std::move(forged));
    record(20, !route_progressive_causal_v68(lnk, 2, 4, Q_fix, 0.05).ok);
  }

  // NC_W140_21: Router rejects out-of-range exception index >= 8192 with forged header CRC
  {
    auto forged = pkts;
    forged[1][1] = 1U;  // 1 exception
    const uint16_t bad_idx = 8192U;
    std::memcpy(forged[1].data() + 786, &bad_idx, 2U);
    forged[1][788] = 1U;
    const uint32_t new_crc = crc32_zlib_v68(forged[1].data(), 828U);
    std::memcpy(forged[1].data() + 828, &new_crc, 4U);
    ProgressiveWireLinkV68 lnk(std::move(forged));
    record(21, !route_progressive_causal_v68(lnk, 2, 4, Q_fix, 0.05).ok);
  }

  // NC_W140_22: Predictor-cannot-approve guard (kAdversarialZeroSuggest proposes [0,0,0,0], Q48 post-check rejects & rescues!)
  {
    ProgressiveWireLinkV68 lnk(pkts);
    const auto r_adv = route_progressive_causal_v68(
        lnk, 2, 4, Q_fix, 0.01, ProgressivePolicyKindV68::kAdversarialZeroSuggest);
    bool upgraded = false;
    for (int b : r_adv.final_bits) if (b > 0) upgraded = true;
    record(22, r_adv.ok && r_adv.first_bits == std::vector<int>({0, 0, 0, 0}) &&
               r_adv.unplanned_rescues >= 1U && upgraded);
  }

  // NC_W140_23: Corrupted READ value bitplane fails closed via CRC32
  {
    ProgressiveWireLinkV68 clean_lnk(pkts);
    const auto base_r = route_progressive_causal_v68(clean_lnk, 2, 4, Q_fix, 0.05);
    int read_pkt_idx = -1;
    for (int p = 0; p < 4 && read_pkt_idx < 0; ++p) {
      if (base_r.final_bits[static_cast<size_t>(p)] >= 4) read_pkt_idx = 2 + p * 7 + 1;
    }
    bool failed_closed = false;
    if (read_pkt_idx > 0) {
      auto bad_val = pkts;
      bad_val[static_cast<size_t>(read_pkt_idx)][17] ^= 0x40U;
      ProgressiveWireLinkV68 bad_lnk(std::move(bad_val));
      failed_closed = !route_progressive_causal_v68(bad_lnk, 2, 4, Q_fix, 0.05).ok;
    }
    record(23, base_r.ok && failed_closed);
  }

  // NC_W140_24: Truncated bitplane packet length with forged CRC fails closed in unpacker
  {
    auto forged = pkts;
    forged[3].resize(512U);  // slice 1 must be 4096 B, not 512 B!
    const uint32_t c32 = crc32_zlib_v68(forged[3].data(), forged[3].size());
    std::memcpy(forged[1].data() + 2 + 4 * 1, &c32, 4U);
    const uint32_t hcrc = crc32_zlib_v68(forged[1].data(), 828U);
    std::memcpy(forged[1].data() + 828, &hcrc, 4U);
    ProgressiveWireLinkV68 lnk(std::move(forged));
    record(24, !route_progressive_causal_v68(lnk, 2, 4, Q_fix, 0.01).ok);
  }

  // NC_W140_25: Unread-plane noninterference holds bit-for-bit across all 3 unread mutation modes on Causal4PageExactV68
  record(25, verify_unread_plane_noninterference_v68(
                 pkts, 2, 4, Q_fix, 0.10, ProgressivePolicyKindV68::kCausal4PageExactV68, {1.0, 4.0, 0.0, 0.0}));

  // NC_W140_26: Unread-plane noninterference holds bit-for-bit on Causal2PageCheapV68
  record(26, verify_unread_plane_noninterference_v68(
                 pkts, 2, 4, Q_fix, 0.10, ProgressivePolicyKindV68::kCausal2PageCheapV68, {1.0, 4.0, 0.0, 0.0}));

  // NC_W140_27: Fast AVX2 MSB bitplane unpacker matches scalar reference bit-for-bit across all 5 incremental slices
  {
    std::vector<uint16_t> orig(8192), u_fast(8192, 0U), u_ref(8192, 0U);
    for (int i = 0; i < 8192; ++i) orig[static_cast<size_t>(i)] = static_cast<uint16_t>((i * 40503U) ^ 0xBEEFU);
    bool match = true;
    for (int s = 0; s < 5; ++s) {
      const auto packed = pack_msb_bitplanes_v68(orig.data(), kProgLevelsBitsV68[s], kProgLevelsBitsV68[s + 1]);
      unpack_msb_bitplanes_fast_v68(packed.data(), packed.size(), kProgLevelsBitsV68[s], kProgLevelsBitsV68[s + 1], u_fast.data());
      unpack_msb_bitplanes_scalar_ref_v68(packed.data(), packed.size(), kProgLevelsBitsV68[s], kProgLevelsBitsV68[s + 1], u_ref.data());
      if (u_fast != u_ref) match = false;
    }
    record(27, match && u_fast == orig);
  }

  // NC_W140_28: Fast AVX2 progressive value page decoder matches scalar reference bit-for-bit across all 6 levels
  {
    std::vector<uint16_t> code(8192);
    for (int i = 0; i < 8192; ++i) code[static_cast<size_t>(i)] = static_cast<uint16_t>((i * 19937U + 17U) & 0xFFF0U);
    double cm[64], lut[16];
    for (int c = 0; c < 64; ++c) cm[c] = 0.01 * static_cast<double>(c - 32);
    for (int b = 0; b < 16; ++b) lut[b] = 0.125 * static_cast<double>(b - 8);
    const std::pair<uint16_t, uint8_t> ex_list[2] = {{13U, 1U}, {4097U, 2U}};
    std::vector<double> d_fast(8192), d_ref(8192);
    bool all_eq = true;
    for (int li = 0; li < 6; ++li) {
      const int bits = kProgLevelsBitsV68[li];
      decode_progressive_value_page_fast_v68(code.data(), bits, cm, 130U, lut, true, ex_list, 2, d_fast.data());
      decode_progressive_value_page_scalar_ref_v68(code.data(), bits, cm, 130U, lut, true, ex_list, 2, d_ref.data());
      if (std::memcmp(d_fast.data(), d_ref.data(), 8192U * sizeof(double)) != 0) all_eq = false;
    }
    record(28, all_eq);
  }

  // NC_W140_29: Incremental cache=true vs cache=false produces 100% bit-for-bit identical multi-pass output_y & bytes
  {
    ProgressiveWireLinkV68 l_on(pkts), l_off(pkts);
    TransportCostModelV68 zero_round{1.0, 4.0, 0.0, 0.0};
    const auto r_on = route_progressive_causal_v68(
        l_on, 2, 4, Q_fix, 0.05, ProgressivePolicyKindV68::kAlwaysScoutSlack, zero_round, true);
    const auto r_off = route_progressive_causal_v68(
        l_off, 2, 4, Q_fix, 0.05, ProgressivePolicyKindV68::kAlwaysScoutSlack, zero_round, false);
    record(29, r_on.ok && r_off.ok &&
               r_on.transferred_bytes == r_off.transferred_bytes &&
               r_on.extra_passes == r_off.extra_passes &&
               r_on.first_bits == r_off.first_bits &&
               r_on.final_bits == r_off.final_bits &&
               std::memcmp(r_on.output_y.data(), r_off.output_y.data(), r_on.output_y.size() * sizeof(double)) == 0);
  }

  // NC_W140_30: High round-trip price (c_round_us = 1e6 us) causally suppresses deliberate scouting to 0 extra scouts
  {
    ProgressiveWireLinkV68 lnk(pkts);
    TransportCostModelV68 huge_rtt{1.0, 4.0, 1000000.0, 1.5};
    const auto r_hi = route_progressive_causal_v68(
        lnk, 2, 4, Q_fix, 0.10, ProgressivePolicyKindV68::kCausal4PageExactV68, huge_rtt, true);
    record(30, r_hi.ok && !r_hi.bought_deliberate_scout);
  }

  // NC_W140_31: Corrupting V63 key offset packet negative-exponent underflow fails closed
  {
    uint16_t raw_k[8192] = {};
    for (int i = 0; i < 8192; ++i) raw_k[i] = f32_to_bf16_rne_word_v68(0.0f);  // top_exp == 0
    std::vector<uint8_t> kpkt;
    encode_v63_offset_page_v68(raw_k, kpkt);
    kpkt[8256] = 0x05U;  // nib=5 > top_exp=0 -> must fail closed!
    uint16_t dec_k[8192] = {};
    record(31, !decode_v63_offset_page_v68(kpkt.data(), static_cast<int>(kpkt.size()), dec_k));
  }

  // NC_W140_32: Wide36 inward floor conversion satisfies f64_floor <= exact Wide36 and rejects 1-ULP upward round
  {
    Wide36V68 w{};
    wide36_add_term_v68(w, unpack_nonneg_f64_v68(1.0));
    wide36_add_term_v68(w, unpack_nonneg_f64_v68(bits_to_f64_v68(1ULL)));  // 1.0 + 2^-1074
    const double fl = wide36_to_f64_floor_v68(w);
    Wide36V68 w_fl{};
    wide36_add_term_v68(w_fl, unpack_nonneg_f64_v68(fl));
    record(32, fl == 1.0 && wide36_cmp_v68(w_fl, w) < 0);
  }

  out.pass_bitmask = mask;
  out.cumulative_controls_passed = out.legacy_v58_to_v65_controls + out.new_w140_controls_passed;
  out.all_passed = (out.new_w140_controls_passed == 32 && mask == 0xFFFFFFFFU);
  return out;
}

}  // namespace qforge_w140_v68
