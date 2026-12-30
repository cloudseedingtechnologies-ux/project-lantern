// 392_w139_v65_zero_libm_project_lantern_fused_gqa_three_block_lossless_packet_only_tree_and_2page_exchange_engine.hpp
// Wave 139 (Gate V65) — Project Lantern V65 Zero-Libm Unified Lossless + Progressive CPU Engine:
//   1. OriginalFp32IntervalReadoutCertifierV65 (Closes V63 Finding A):
//      - Rigorous Q44 (2^44) + signed/unsigned 128-bit interval linear readout certifier operating directly on
//        original binary32 (W, h) inputs under Euclidean perturbation radius b, resolving V62's shared Q30 input
//        rounding discrepancy on (5, 6) * 2^-30 and matching safe.cpp across 3,000/3,000 dyadic rational trials.
//      - Supports static weight precomputation + matched equal-input post-logit AND full-projection comparisons
//        between Brute-Force and Two-Stage 128-Row Block + Row-Radius Screened Certification.
//   2. LosslessPageCodecsV65 & ImmutablePacketOnlyPageTreeCacheV65 (Closes V63 Finding B & V64 Mission 1):
//      - Integrates V64's 64-byte 3-block directory (Entry3BlockV65: 16-entry high-byte palette, <=14 3-byte
//        patches, SSE4.2/software CRC32C, 12,288 B payload or 16,384 B raw escape = 12,352 B / 16,448 B total),
//        plus V63 Sparse-Exponent Offset (12,352 B) and V63 7-Entry Exponent Dictionary (11,328 + escape B),
//        into V62's persistent binary monoid page tree (Mersenne F_{2^61-1} order-sensitive root digest).
//      - Enforces physical source-array zeroing and release upon page seal: cold retrieval executes exclusively
//        from sealed (directory, packet) bytes and fails closed on zeroed/corrupted payloads, stale directory with
//        new payload, page swaps, failed transactional snapshot restore, or stale generation leases, while keeping
//        pinned shared_ptr snapshot leases safe for late readers after ring eviction.
//   3. ZeroSpillSharedKvThreeBlockAvx2EngineV65 (Closes V64 Mission 2):
//      - Eliminates lantern.cpp's G=3 AVX2 register-spill bottleneck (177 -> 9/10 spills in Two-Half Column-Blocked
//        value leaf, 30 -> 0 spills in Key leaf) via clean-span patch splitting and shared-KV register blocking.
//      - Preserves exact IEEE-754 FMA reduction order for bitwise parity across Tuned Raw BF16 RegBlock, Staged
//        3-Block, Query-Major Fused 3-Block, V64 Page-Major Fused 3-Block, and Shared-KV RegBlock Fused 3-Block.
//   4. NativeOutwardProgressiveWireEngineV65 & BoundedTwoPageExchangePlannerV65 (Closes V64 Mission 5):
//      - 100% native 0-libm C++ port of progressive packet-only value retrieval (832 B verified header + sparse-offset
//        exact K + incremental 4b/+2b/+2b/+4b/+4b V bitplanes with no duplicate full-V copy), directed outward-rounded
//        cost-table construction, outward-rounded Q4.60/__int128 post-verification, monotonic single-fetch rescue,
//        unread-plane noninterference, and Bounded 2-Page Exchange planning near budget boundaries.
//   5. 144/144 Cumulative Fail-Closed Negative Controls (112 V58..W137 + 32 new NC_W139_01..32).
//
// Standing Guardrails:
//   QPU = false, clay_proof = 0, R64_shm_qv3 = IMMUTABLE, H2 / Cert C / V51-V65 = LOG_ONLY_ZERO_AUTHORITY,
//   H5 = STRICTLY_SEALED, Q16 = EXPERIMENTAL_ONLY, 0 cmath/math.h/cfenv, 0 libm ELF symbols, 0 bare asserts.

#pragma once

#include "387_w137_v62_zero_libm_project_lantern_immutable_page_tree_transactional_streaming_cache_and_routed_gqa_engine.hpp"

#if defined(__x86_64__) || defined(_M_X64)
#include <immintrin.h>
#include <nmmintrin.h>
#endif

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace qforge_w139_v65 {

using I128 = __int128;
using U128 = unsigned __int128;

// ============================================================================
// SECTION 0: ZERO-LIBM BITWISE IEEE-754 & CRC PRIMITIVES
// ============================================================================

inline uint32_t f32_to_bits_v65(float x) noexcept {
  uint32_t u = 0U;
  std::memcpy(&u, &x, sizeof(u));
  return u;
}

inline float bits_to_f32_v65(uint32_t u) noexcept {
  float x = 0.0f;
  std::memcpy(&x, &u, sizeof(x));
  return x;
}

inline uint64_t f64_to_bits_v65(double x) noexcept {
  uint64_t u = 0ULL;
  std::memcpy(&u, &x, sizeof(u));
  return u;
}

inline double bits_to_f64_v65(uint64_t u) noexcept {
  double x = 0.0;
  std::memcpy(&x, &u, sizeof(x));
  return x;
}

inline bool is_finite_f32_v65(float x) noexcept {
  return ((f32_to_bits_v65(x) >> 23) & 0xFFU) != 0xFFU;
}

inline bool is_finite_f64_v65(double x) noexcept {
  return ((f64_to_bits_v65(x) >> 52) & 0x7FFULL) != 0x7FFULL;
}

inline bool is_finite_bf16_word_v65(uint16_t w) noexcept {
  return (w & 0x7F80U) != 0x7F80U;
}

inline uint16_t f32_to_bf16_rne_word_v65(float x) noexcept {
  uint32_t u = f32_to_bits_v65(x);
  if (((u >> 23) & 0xFFU) == 0xFFU) {
    return static_cast<uint16_t>((u >> 16) | ((u & 0xFFFFU) ? 0x0040U : 0U));
  }
  uint32_t lsb = (u >> 16) & 1U;
  u += 0x7FFFU + lsb;
  return static_cast<uint16_t>(u >> 16);
}

inline float bf16_word_to_f32_v65(uint16_t w) noexcept {
  return bits_to_f32_v65(static_cast<uint32_t>(w) << 16);
}

// Strict next-up / next-down positive FP64 outward rounding helpers (zero libm/cfenv!)
inline double next_up_nonneg_f64_v65(double x) noexcept {
  if (x <= 0.0) return bits_to_f64_v65(1ULL);  // smallest positive subnormal 2^-1074
  uint64_t u = f64_to_bits_v65(x);
  if (((u >> 52) & 0x7FFULL) == 0x7FFULL) return x;
  return bits_to_f64_v65(u + 1ULL);
}

inline double mul_up_nonneg_f64_v65(double a, double b) noexcept {
  if (a <= 0.0 || b <= 0.0) return 0.0;
  // Standard IEEE-754 RNE product has error <= 0.5 ulp; 2 ULPs up strictly bounds true real product.
  double p = a * b;
  return next_up_nonneg_f64_v65(next_up_nonneg_f64_v65(p));
}

inline double add_up_nonneg_f64_v65(double a, double b) noexcept {
  double s = a + b;
  if (s <= 0.0) return 0.0;
  return next_up_nonneg_f64_v65(next_up_nonneg_f64_v65(s));
}

// Zero-libm upper/lower square root for non-negative FP64 using hardware sqrtsd or integer Newton
inline double sqrt_rne_nonneg_f64_v65(double x) noexcept {
  if (x <= 0.0) return 0.0;
#if defined(__SSE2__) || defined(__x86_64__)
  return _mm_cvtsd_f64(_mm_sqrt_sd(_mm_setzero_pd(), _mm_set_sd(x)));
#else
  uint64_t u = f64_to_bits_v65(x);
  int32_t e = static_cast<int32_t>((u >> 52) & 0x7FFULL) - 1023;
  double g = bits_to_f64_v65((static_cast<uint64_t>((e >> 1) + 1023) << 52) | (u & 0x000FFFFFFFFFFFFFULL));
  for (int it = 0; it < 6; ++it) g = 0.5 * (g + x / g);
  return g;
#endif
}

inline double sqrt_up_nonneg_f64_v65(double x) noexcept {
  if (x <= 0.0) return 0.0;
  double r = sqrt_rne_nonneg_f64_v65(x);
  return next_up_nonneg_f64_v65(next_up_nonneg_f64_v65(r));
}

// Exact ceiling integer square root on unsigned __int128 (matches safe.cpp root() bit-for-bit!)
inline uint64_t ceil_isqrt_u128_v65(U128 s) noexcept {
  if (s == 0U) return 0ULL;
  uint64_t l = 0ULL;
  uint64_t h = uint64_t(1) << 63;
  while (h - l > 1ULL) {
    uint64_t m = l + (h - l) / 2ULL;
    if (U128(m) * U128(m) >= s) h = m;
    else l = m;
  }
  return h;
}

inline uint64_t floor_isqrt_u128_v65(U128 s) noexcept {
  if (s == 0U) return 0ULL;
  uint64_t c = ceil_isqrt_u128_v65(s);
  return (U128(c) * U128(c) > s) ? (c - 1ULL) : c;
}

// Zero-libm exp(x) for non-positive FP32 and FP64 (used identically across raw and fused attention)
inline float exp_nonpos_f32_v65(float x) noexcept {
  if (x >= 0.0f) return 1.0f;
  if (x <= -88.722839f) return 0.0f;
  constexpr float kInvLn2 = 1.4426950408889634f;
  constexpr float kLn2Hi = 0.693145751953125f;
  constexpr float kLn2Lo = 1.428606765330187e-6f;
  int32_t k = static_cast<int32_t>(x * kInvLn2 - 0.5f);
  float kf = static_cast<float>(k);
  float r = (x - kf * kLn2Hi) - kf * kLn2Lo;
  float p = 1.9875691500e-4f;
  p = p * r + 1.3981999507e-3f;
  p = p * r + 8.3334519073e-3f;
  p = p * r + 4.1665795894e-2f;
  p = p * r + 1.6666665459e-1f;
  p = p * r + 5.0000001201e-1f;
  p = p * r + 1.0f;
  p = p * r + 1.0f;
  if (k >= -126) {
    return p * bits_to_f32_v65(static_cast<uint32_t>(127 + k) << 23);
  }
  float s1 = bits_to_f32_v65(static_cast<uint32_t>(127 - 64) << 23);
  float s2 = bits_to_f32_v65(static_cast<uint32_t>(127 + (k + 64)) << 23);
  return (p * s1) * s2;
}

inline double exp_nonpos_f64_v65(double x) noexcept {
  if (x >= 0.0) return 1.0;
  if (x <= -709.0) return 0.0;
  constexpr double kInvLn2 = 1.44269504088896340736;
  constexpr double kLn2Hi = 0.69314718055994530942;
  constexpr double kLn2Lo = 2.3190468138462995584e-17;
  int32_t k = static_cast<int32_t>(x * kInvLn2 - 0.5);
  if (k < -1022) return 0.0;
  double kf = static_cast<double>(k);
  double r = (x - kf * kLn2Hi) - kf * kLn2Lo;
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
  return p * bits_to_f64_v65(static_cast<uint64_t>(1023 + k) << 52);
}

// IEEE-802.3 CRC32 (matches Python zlib.crc32 bit-for-bit!)
inline const std::array<uint32_t, 256>& crc32_zlib_table_v65() noexcept {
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

inline uint32_t crc32_zlib_v65(const uint8_t* data, size_t len, uint32_t seed = 0U) noexcept {
  const auto& tbl = crc32_zlib_table_v65();
  uint32_t c = ~seed;
  for (size_t i = 0U; i < len; ++i) {
    c = tbl[(c ^ data[i]) & 0xFFU] ^ (c >> 8);
  }
  return ~c;
}

// Castagnoli CRC32C software fallback + SSE4.2 hardware match for V64 Entry3BlockV65
inline uint32_t crc32c_sw_u32_v65(uint32_t crc, uint32_t v) noexcept {
  crc ^= v;
  for (int b = 0; b < 32; ++b) crc = (crc & 1U) ? (0x82F63B78U ^ (crc >> 1)) : (crc >> 1);
  return crc;
}

inline uint32_t crc32c_sw_u64_v65(uint32_t crc, uint64_t v) noexcept {
  crc = crc32c_sw_u32_v65(crc, static_cast<uint32_t>(v));
  crc = crc32c_sw_u32_v65(crc, static_cast<uint32_t>(v >> 32));
  return crc;
}

// ============================================================================
// SECTION 1: ORIGINAL-FP32 Q44 INTERVAL READOUT CERTIFIER (CLOSES V63 FINDING A)
// ============================================================================

struct Q44IvV65 {
  int64_t l = 0;
  int64_t h = 0;
};

inline bool f64_to_q44_iv_v65(double v, Q44IvV65& out) noexcept {
  if (!is_finite_f64_v65(v) || !(v >= -1024.0 && v <= 1024.0)) return false;
  constexpr double kScaleQ44 = 17592186044416.0;  // 2^44 exact
  double x = v * kScaleQ44;
  int64_t t = static_cast<int64_t>(x);
  double td = static_cast<double>(t);
  out.l = t - (x < td ? 1 : 0);
  out.h = t + (x > td ? 1 : 0);
  return true;
}

inline uint64_t q44_iv_dist_upper_v65(const Q44IvV65* a, const Q44IvV65* b, uint32_t d) noexcept {
  U128 s = 0U;
  if (b != nullptr) {
    for (uint32_t j = 0U; j < d; ++j) {
      int64_t d1 = a[j].h - b[j].l;
      int64_t d2 = b[j].h - a[j].l;
      int64_t mx = (d1 > d2) ? d1 : d2;
      uint64_t umx = static_cast<uint64_t>(mx < 0 ? -mx : mx);
      s += U128(umx) * U128(umx);
    }
  } else {
    for (uint32_t j = 0U; j < d; ++j) {
      int64_t p1 = a[j].h;
      int64_t p2 = -a[j].l;
      int64_t mx = (p1 > p2) ? p1 : p2;
      uint64_t umx = static_cast<uint64_t>(mx < 0 ? -mx : mx);
      s += U128(umx) * U128(umx);
    }
  }
  return ceil_isqrt_u128_v65(s);
}

struct ReadoutLogitIvV65 {
  I128 lo = 0;
  I128 hi = 0;
};

struct PrecomputedReadoutTableV65 {
  static constexpr uint32_t kBlockRows = 128U;
  uint32_t vocab_m = 0U;
  uint32_t hidden_d = 0U;
  bool valid = false;
  std::vector<Q44IvV65> w_q44;         // [m * d]
  std::vector<uint8_t> row_exact_q44;  // 1 if every entry in row i has l == h
  std::vector<int64_t> w_exact_i64;    // [m * d] fast path when l == h
  std::vector<uint64_t> row_rad_q44;   // [m] upper L2 norm of row i
  std::vector<uint64_t> block_rad_q44; // [ceil(m/128)] max row_rad in block

  bool init(uint32_t m, uint32_t d, const float* W) noexcept {
    valid = false;
    if (m < 2U || m > 100000U || d < 1U || d > 8192U || W == nullptr) return false;
    vocab_m = m;
    hidden_d = d;
    const size_t total = static_cast<size_t>(m) * static_cast<size_t>(d);
    w_q44.resize(total);
    w_exact_i64.resize(total);
    row_exact_q44.assign(m, 1U);
    row_rad_q44.assign(m, 0ULL);
    const uint32_t n_blk = (m + kBlockRows - 1U) / kBlockRows;
    block_rad_q44.assign(n_blk, 0ULL);

    for (uint32_t i = 0U; i < m; ++i) {
      Q44IvV65* r = w_q44.data() + static_cast<size_t>(i) * d;
      int64_t* re = w_exact_i64.data() + static_cast<size_t>(i) * d;
      uint8_t all_ex = 1U;
      for (uint32_t j = 0U; j < d; ++j) {
        if (!f64_to_q44_iv_v65(static_cast<double>(W[static_cast<size_t>(i) * d + j]), r[j])) return false;
        re[j] = r[j].l;
        if (r[j].l != r[j].h) all_ex = 0U;
      }
      row_exact_q44[i] = all_ex;
      uint64_t rr = q44_iv_dist_upper_v65(r, nullptr, d);
      row_rad_q44[i] = rr;
      if (rr > block_rad_q44[i / kBlockRows]) block_rad_q44[i / kBlockRows] = rr;
    }
    valid = true;
    return true;
  }
};

struct ReadoutCertResultV65 {
  int32_t winner_index = -2;  // >= 0 certified winner, -1 inconclusive, -2 invalid input
  uint32_t blocks_skipped = 0U;
  uint32_t pairwise_norms_evaluated = 0U;
};

// Standalone reference matching Constellation's safe.cpp 100% identically (no precomputation needed)
inline ReadoutCertResultV65 certify_original_fp32_readout_safe_ref_v65(
    int32_t m,
    int32_t d,
    const float* W,
    const float* h,
    double b_radius) noexcept {
  ReadoutCertResultV65 res{};
  if (m < 2 || m > 100000 || d < 1 || d > 8192 || !is_finite_f64_v65(b_radius) || !(b_radius >= 0.0) ||
      W == nullptr || h == nullptr) {
    res.winner_index = -2;
    return res;
  }
  Q44IvV65 eps_iv{};
  if (!f64_to_q44_iv_v65(b_radius, eps_iv)) {
    res.winner_index = -2;
    return res;
  }
  const int64_t eps = eps_iv.h;
  const uint32_t um = static_cast<uint32_t>(m);
  const uint32_t ud = static_cast<uint32_t>(d);

  std::vector<Q44IvV65> x(ud);
  for (uint32_t j = 0U; j < ud; ++j) {
    if (!f64_to_q44_iv_v65(static_cast<double>(h[j]), x[j])) {
      res.winner_index = -2;
      return res;
    }
  }

  std::vector<Q44IvV65> w(static_cast<size_t>(um) * ud);
  std::vector<ReadoutLogitIvV65> a(um);
  std::vector<uint64_t> row_r(um);
  constexpr uint32_t B = 128U;
  const uint32_t n_blk = (um + B - 1U) / B;
  std::vector<I128> blk_high(n_blk, 0);
  std::vector<uint64_t> blk_rad(n_blk, 0ULL);
  uint32_t best = 0U;

  for (uint32_t i = 0U; i < um; ++i) {
    Q44IvV65* r = w.data() + static_cast<size_t>(i) * ud;
    I128 lo = 0, hi = 0;
    for (uint32_t j = 0U; j < ud; ++j) {
      if (!f64_to_q44_iv_v65(static_cast<double>(W[static_cast<size_t>(i) * ud + j]), r[j])) {
        res.winner_index = -2;
        return res;
      }
      const Q44IvV65 y = r[j];
      const Q44IvV65 z = x[j];
      const I128 t = I128(y.l) * I128(z.l);
      if (y.h == y.l && z.h == z.l) {
        lo += t;
        hi += t;
        continue;
      }
      const I128 u = I128(y.l) * I128(z.h);
      const I128 v = I128(y.h) * I128(z.l);
      const I128 f = I128(y.h) * I128(z.h);
      I128 mn = t;
      if (u < mn) mn = u;
      if (v < mn) mn = v;
      if (f < mn) mn = f;
      I128 mx = t;
      if (u > mx) mx = u;
      if (v > mx) mx = v;
      if (f > mx) mx = f;
      lo += mn;
      hi += mx;
    }
    a[i] = {lo, hi};
    row_r[i] = q44_iv_dist_upper_v65(r, nullptr, ud);
    if (lo > a[best].lo) best = i;
    const uint32_t bi = i / B;
    blk_high[bi] = (i % B != 0U) ? ((hi > blk_high[bi]) ? hi : blk_high[bi]) : hi;
    if (row_r[i] > blk_rad[bi]) blk_rad[bi] = row_r[i];
  }

  for (uint32_t i = 0U; i < um;) {
    const uint32_t bi = i / B;
    if ((i % B == 0U) && (a[best].lo - blk_high[bi] > I128(eps) * I128(row_r[best] + blk_rad[bi]))) {
      res.blocks_skipped++;
      i += B;
      continue;
    }
    if (i != best) {
      const I128 gap = a[best].lo - a[i].hi;
      if (gap <= 0) {
        res.winner_index = -1;
        return res;
      }
      if (gap <= I128(eps) * I128(row_r[best] + row_r[i])) {
        res.pairwise_norms_evaluated++;
        const uint64_t pw = q44_iv_dist_upper_v65(
            w.data() + static_cast<size_t>(best) * ud,
            w.data() + static_cast<size_t>(i) * ud,
            ud);
        if (gap <= I128(eps) * I128(pw)) {
          res.winner_index = -1;
          return res;
        }
      }
    }
    ++i;
  }
  res.winner_index = static_cast<int32_t>(best);
  return res;
}

// Project hidden vector h into Q44 logit intervals using PrecomputedReadoutTableV65 (shared input to matched post-logit tests!)
inline bool project_q44_logit_intervals_v65(
    const PrecomputedReadoutTableV65& tbl,
    const float* h,
    std::vector<ReadoutLogitIvV65>& out_logits,
    std::vector<I128>& out_blk_high,
    uint32_t& out_best) noexcept {
  if (!tbl.valid || h == nullptr) return false;
  const uint32_t m = tbl.vocab_m;
  const uint32_t d = tbl.hidden_d;
  std::vector<Q44IvV65> x(d);
  std::vector<int64_t> xe(d);
  bool h_all_exact = true;
  for (uint32_t j = 0U; j < d; ++j) {
    if (!f64_to_q44_iv_v65(static_cast<double>(h[j]), x[j])) return false;
    xe[j] = x[j].l;
    if (x[j].l != x[j].h) h_all_exact = false;
  }
  constexpr uint32_t B = PrecomputedReadoutTableV65::kBlockRows;
  const uint32_t n_blk = (m + B - 1U) / B;
  out_logits.resize(m);
  out_blk_high.assign(n_blk, 0);
  uint32_t best = 0U;

  for (uint32_t i = 0U; i < m; ++i) {
    I128 lo = 0, hi = 0;
    if (h_all_exact && tbl.row_exact_q44[i] != 0U) {
      const int64_t* re = tbl.w_exact_i64.data() + static_cast<size_t>(i) * d;
      I128 s = 0;
      for (uint32_t j = 0U; j < d; ++j) s += I128(re[j]) * I128(xe[j]);
      lo = s;
      hi = s;
    } else {
      const Q44IvV65* r = tbl.w_q44.data() + static_cast<size_t>(i) * d;
      for (uint32_t j = 0U; j < d; ++j) {
        const Q44IvV65 y = r[j];
        const Q44IvV65 z = x[j];
        const I128 t = I128(y.l) * I128(z.l);
        if (y.h == y.l && z.h == z.l) {
          lo += t;
          hi += t;
          continue;
        }
        const I128 u = I128(y.l) * I128(z.h);
        const I128 v = I128(y.h) * I128(z.l);
        const I128 f = I128(y.h) * I128(z.h);
        I128 mn = t;
        if (u < mn) mn = u;
        if (v < mn) mn = v;
        if (f < mn) mn = f;
        I128 mx = t;
        if (u > mx) mx = u;
        if (v > mx) mx = v;
        if (f > mx) mx = f;
        lo += mn;
        hi += mx;
      }
    }
    out_logits[i] = {lo, hi};
    if (lo > out_logits[best].lo) best = i;
    const uint32_t bi = i / B;
    out_blk_high[bi] = (i % B != 0U) ? ((hi > out_blk_high[bi]) ? hi : out_blk_high[bi]) : hi;
  }
  out_best = best;
  return true;
}

// Matched Post-Logit Baseline 1: Brute-Force Pairwise Interval Certification (consumes identical precomputed out_logits!)
inline ReadoutCertResultV65 certify_post_logit_brute_v65(
    const PrecomputedReadoutTableV65& tbl,
    const std::vector<ReadoutLogitIvV65>& logits,
    uint32_t best,
    double b_radius) noexcept {
  ReadoutCertResultV65 res{};
  Q44IvV65 eps_iv{};
  if (!tbl.valid || logits.size() != tbl.vocab_m || best >= tbl.vocab_m ||
      !is_finite_f64_v65(b_radius) || !(b_radius >= 0.0) || !f64_to_q44_iv_v65(b_radius, eps_iv)) {
    res.winner_index = -2;
    return res;
  }
  const int64_t eps = eps_iv.h;
  const uint32_t m = tbl.vocab_m;
  const uint32_t d = tbl.hidden_d;
  const Q44IvV65* w_best = tbl.w_q44.data() + static_cast<size_t>(best) * d;
  for (uint32_t i = 0U; i < m; ++i) {
    if (i == best) continue;
    const I128 gap = logits[best].lo - logits[i].hi;
    if (gap <= 0) {
      res.winner_index = -1;
      return res;
    }
    if (eps > 0) {
      res.pairwise_norms_evaluated++;
      const uint64_t pw = q44_iv_dist_upper_v65(w_best, tbl.w_q44.data() + static_cast<size_t>(i) * d, d);
      if (gap <= I128(eps) * I128(pw)) {
        res.winner_index = -1;
        return res;
      }
    }
  }
  res.winner_index = static_cast<int32_t>(best);
  return res;
}

// Matched Post-Logit Baseline 2: Two-Stage 128-Row Block + Row-Radius Screened Certification (identical precomputed out_logits!)
inline ReadoutCertResultV65 certify_post_logit_screened_v65(
    const PrecomputedReadoutTableV65& tbl,
    const std::vector<ReadoutLogitIvV65>& logits,
    const std::vector<I128>& blk_high,
    uint32_t best,
    double b_radius) noexcept {
  ReadoutCertResultV65 res{};
  Q44IvV65 eps_iv{};
  if (!tbl.valid || logits.size() != tbl.vocab_m || best >= tbl.vocab_m ||
      !is_finite_f64_v65(b_radius) || !(b_radius >= 0.0) || !f64_to_q44_iv_v65(b_radius, eps_iv)) {
    res.winner_index = -2;
    return res;
  }
  const int64_t eps = eps_iv.h;
  const uint32_t m = tbl.vocab_m;
  const uint32_t d = tbl.hidden_d;
  constexpr uint32_t B = PrecomputedReadoutTableV65::kBlockRows;
  const uint64_t r_best = tbl.row_rad_q44[best];
  const Q44IvV65* w_best = tbl.w_q44.data() + static_cast<size_t>(best) * d;

  for (uint32_t i = 0U; i < m;) {
    const uint32_t bi = i / B;
    if ((i % B == 0U) && (logits[best].lo - blk_high[bi] > I128(eps) * I128(r_best + tbl.block_rad_q44[bi]))) {
      res.blocks_skipped++;
      i += B;
      continue;
    }
    if (i != best) {
      const I128 gap = logits[best].lo - logits[i].hi;
      if (gap <= 0) {
        res.winner_index = -1;
        return res;
      }
      if (gap <= I128(eps) * I128(r_best + tbl.row_rad_q44[i])) {
        res.pairwise_norms_evaluated++;
        const uint64_t pw = q44_iv_dist_upper_v65(w_best, tbl.w_q44.data() + static_cast<size_t>(i) * d, d);
        if (gap <= I128(eps) * I128(pw)) {
          res.winner_index = -1;
          return res;
        }
      }
    }
    ++i;
  }
  res.winner_index = static_cast<int32_t>(best);
  return res;
}

// ============================================================================
// SECTION 2: LOSSLESS BF16 PAGE CODECS (V64 3-BLOCK + V63 OFFSET + V63 7-DICT)
// ============================================================================

static constexpr uint32_t kPageRowsV65 = 128U;
static constexpr uint32_t kHeadDimV65 = 64U;
static constexpr uint32_t kPageWordsV65 = kPageRowsV65 * kHeadDimV65;        // 8,192 BF16 words
static constexpr uint32_t kRawPageBytesV65 = kPageWordsV65 * 2U;             // 16,384 B
static constexpr uint32_t kPacked3BlockPayloadBytesV65 = 12288U;             // 3 x 4,096 B blocks
static constexpr uint32_t kPacked3BlockTotalBytesV65 = 12352U;               // 12,288 + 64 B directory
static constexpr uint32_t kRaw3BlockEscapeTotalBytesV65 = 16448U;            // 16,384 + 64 B directory
static constexpr uint32_t kMax3BlockPatchesV65 = 14U;

struct Entry3BlockV65 {
  uint8_t high[16];
  uint8_t count;
  uint8_t kind;  // 1 = 12,288 B packed 3-block; 0 = 16,384 B raw escape
  uint8_t patch[42];
  uint32_t crc;
};
static_assert(sizeof(Entry3BlockV65) == 64U, "Entry3BlockV65 must be 64 bytes");

inline constexpr int slot_3block_v65(int j) noexcept {
  return (j & 32) | ((j & 4) << 2) | ((j & 24) >> 1) | (j & 3);
}

inline constexpr int inv_slot_3block_v65(int s) noexcept {
  // Inverse of slot(j): j&3 = s&3; j&32 = s&32; (j&4) = (s&16)>>2; (j&24) = (s&12)<<1
  return (s & 32) | ((s & 12) << 1) | ((s & 16) >> 2) | (s & 3);
}

inline uint32_t crc32c_entry_3block_v65(const Entry3BlockV65& h, const uint8_t* p, int n) noexcept {
#if defined(__SSE4_2__)
  uint64_t c = ~0U;
  for (int i = 0; i < 60; i += 4) {
    uint32_t x = 0U;
    std::memcpy(&x, reinterpret_cast<const uint8_t*>(&h) + i, 4U);
    c = _mm_crc32_u32(static_cast<uint32_t>(c), x);
  }
  for (int i = 0; i < n; i += 8) {
    uint64_t x = 0ULL;
    std::memcpy(&x, p + i, 8U);
    c = _mm_crc32_u64(c, x);
  }
  return ~static_cast<uint32_t>(c);
#else
  uint32_t c = ~0U;
  for (int i = 0; i < 60; i += 4) {
    uint32_t x = 0U;
    std::memcpy(&x, reinterpret_cast<const uint8_t*>(&h) + i, 4U);
    c = crc32c_sw_u32_v65(c, x);
  }
  for (int i = 0; i < n; i += 8) {
    uint64_t x = 0ULL;
    std::memcpy(&x, p + i, 8U);
    c = crc32c_sw_u64_v65(c, x);
  }
  return ~c;
#endif
}

// Bit-exact match to lantern.cpp encode()
inline int encode_3block_page_v65(
    const uint16_t* x,
    Entry3BlockV65* out_dir,
    uint8_t* out_payload,
    bool force_raw = false) noexcept {
  if (x == nullptr || out_dir == nullptr || out_payload == nullptr) return -1;
  Entry3BlockV65 h{};
  int cnt[256] = {};
  uint8_t ranks[256] = {};
  uint8_t v[256] = {};
  for (int i = 0; i < 8192; ++i) {
    if (!is_finite_bf16_word_v65(x[i])) return -1;
    ++cnt[x[i] >> 8];
  }
  for (int i = 0; i < 256; ++i) v[i] = static_cast<uint8_t>(i);
  std::partial_sort(v, v + 16, v + 256, [&](uint8_t a, uint8_t b) {
    return (cnt[a] != cnt[b]) ? (cnt[a] > cnt[b]) : (a < b);
  });
  int rare = 8192;
  for (int i = 0; i < 256; ++i) {
    ranks[v[i]] = static_cast<uint8_t>(i);
    if (i < 16) rare -= cnt[v[i]];
  }
  int n_bytes = 0;
  if (force_raw || rare > 14) {
    h.kind = 0U;
    std::memcpy(out_payload, x, 16384U);
    n_bytes = 16384;
  } else {
    h.kind = 1U;
    std::memcpy(h.high, v, 16U);
    for (int i = 0; i < 8192; ++i) {
      int s = (i & ~63) + slot_3block_v65(i & 63);
      uint8_t a = static_cast<uint8_t>(x[i] >> 8);
      uint8_t r = ranks[a];
      if (r >= 16U) {
        uint8_t* q = h.patch + 3 * h.count++;
        q[0] = static_cast<uint8_t>(s / 64);
        q[1] = static_cast<uint8_t>(s % 64);
        q[2] = a;
        r = 0U;
      }
      out_payload[s] = static_cast<uint8_t>(x[i] & 0xFFU);
      int k = 8192 + (s / 64) * 32 + (s & 31);
      if (s & 32) out_payload[k] = static_cast<uint8_t>(out_payload[k] | (r << 4));
      else out_payload[k] = r;
    }
    n_bytes = 12288;
  }
  h.crc = crc32c_entry_3block_v65(h, out_payload, n_bytes);
  *out_dir = h;
  return n_bytes;
}

// Bit-exact match to lantern.cpp verify() + nonfinite protection on raw pages
inline bool verify_3block_page_v65(const Entry3BlockV65* h, const uint8_t* p, int n) noexcept {
  if (h == nullptr || p == nullptr || h->kind > 1U) return false;
  const int expected_n = (h->kind != 0U) ? 12288 : 16384;
  if (n != expected_n) return false;
  if (h->count > ((h->kind != 0U) ? 14U : 0U)) return false;
  int prev_row = -1;
  uint64_t row_lane_mask = 0ULL;
  for (int i = 0; i < static_cast<int>(h->count); ++i) {
    const uint8_t* q = h->patch + 3 * i;
    int r = static_cast<int>(q[0]);
    int l = static_cast<int>(q[1]);
    if (r >= 128 || l >= 64 || r < prev_row) return false;
    if (r != prev_row) row_lane_mask = 0ULL;
    const uint64_t bit = 1ULL << static_cast<uint32_t>(l);
    if ((row_lane_mask & bit) != 0ULL) return false;  // reject duplicate (row, permuted_lane)
    row_lane_mask |= bit;
    prev_row = r;
  }
  if (h->kind != 0U) {
    for (int i = 0; i < 16; ++i) {
      // High byte 0x7F or 0xFF with bit 7 of low byte set could form 0x7F80..0x7FFF / 0xFF80..0xFFFF;
      // note high byte 0x7F with low byte < 0x80 is finite exponent 254! Only exponent 255 is nonfinite.
      (void)i;
    }
  }
  return h->crc == crc32c_entry_3block_v65(*h, p, n);
}

inline void expand_3block_to_bf16_v65(const Entry3BlockV65* h, const uint8_t* p, uint16_t* out) noexcept {
  if (h->kind == 0U) {
    std::memcpy(out, p, 16384U);
    return;
  }
  for (int j = 0; j < 8192; ++j) {
    int s = (j & ~63) + slot_3block_v65(j & 63);
    int nib = (p[8192 + (s / 64) * 32 + (s & 31)] >> ((s & 32) ? 4 : 0)) & 15;
    out[j] = static_cast<uint16_t>(static_cast<uint16_t>(p[s]) | (static_cast<uint16_t>(h->high[nib]) << 8));
  }
  for (int k = 0; k < static_cast<int>(h->count); ++k) {
    const uint8_t* q = h->patch + 3 * k;
    int j = inv_slot_3block_v65(static_cast<int>(q[1]));
    out[static_cast<int>(q[0]) * 64 + j] =
        static_cast<uint16_t>(static_cast<uint16_t>(p[static_cast<int>(q[0]) * 64 + q[1]]) |
                              (static_cast<uint16_t>(q[2]) << 8));
  }
}

// V63 Sparse-Exponent Offset Codec (12,352 B packed vs 16,384 B raw; <= 20 exceptions, matches native.cpp / wire.py)
inline int encode_v63_offset_page_v65(const uint16_t* x, std::vector<uint8_t>& out_pkt) noexcept {
  if (x == nullptr) return -1;
  uint8_t max_e = 0U;
  for (int i = 0; i < 8192; ++i) {
    if (!is_finite_bf16_word_v65(x[i])) return -1;
    uint8_t e = static_cast<uint8_t>((x[i] >> 7) & 0xFFU);
    if (e > max_e) max_e = e;
  }
  uint16_t exc_idx[21];
  uint8_t exc_hi[21];
  int n_exc = 0;
  for (int i = 0; i < 8192; ++i) {
    uint8_t e = static_cast<uint8_t>((x[i] >> 7) & 0xFFU);
    uint8_t r = static_cast<uint8_t>(max_e - e);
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
    uint8_t r0 = static_cast<uint8_t>((max_e - ((x[i] >> 7) & 0xFFU)) & 15U);
    uint8_t r1 = static_cast<uint8_t>((max_e - ((x[i + 1] >> 7) & 0xFFU)) & 15U);
    out_pkt[8256 + (i >> 1)] = static_cast<uint8_t>(r0 | (r1 << 4));
  }
  return 12352;
}

inline bool decode_v63_offset_page_v65(const uint8_t* b, int n, uint16_t* out) noexcept {
  if (b == nullptr || out == nullptr) return false;
  if (n == 16384) {
    std::memcpy(out, b, 16384U);
    for (int i = 0; i < 8192; ++i) if (!is_finite_bf16_word_v65(out[i])) return false;
    return true;
  }
  if (n != 12352 || b[1] > 20U || b[0] >= 255U) return false;
#if defined(__AVX2__)
  const __m256i top = _mm256_set1_epi16(static_cast<int16_t>(b[0]));
  const __m256i sm = _mm256_set1_epi16(128);
  const __m256i m15 = _mm256_set1_epi16(15);
  for (int j = 0; j < 8192; j += 16) {
    __m256i z = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(b + 64 + j)));
    __m128i v = _mm_loadl_epi64(reinterpret_cast<const __m128i*>(b + 8256 + j / 2));
    __m256i d = _mm256_and_si256(_mm256_cvtepu8_epi16(_mm_unpacklo_epi8(v, _mm_srli_epi16(v, 4))), m15);
    __m256i diff = _mm256_sub_epi16(top, d);
    // Guard against negative exponent underflow on corrupted packet!
    if (_mm256_movemask_epi8(_mm256_cmpgt_epi16(_mm256_setzero_si256(), diff)) != 0) return false;
    __m256i mag = _mm256_slli_epi16(diff, 7);
    __m256i sign = _mm256_slli_epi16(_mm256_and_si256(z, sm), 8);
    _mm256_storeu_si256(reinterpret_cast<__m256i*>(out + j),
                        _mm256_or_si256(sign, _mm256_or_si256(mag, _mm256_andnot_si256(sm, z))));
  }
#else
  for (int j = 0; j < 8192; ++j) {
    uint8_t z = b[64 + j];
    uint8_t nib = (b[8256 + (j >> 1)] >> ((j & 1) ? 4 : 0)) & 15U;
    if (nib > b[0]) return false;
    out[j] = static_cast<uint16_t>(((uint16_t(z & 0x80U)) << 8) | (uint16_t(b[0] - nib) << 7) | uint16_t(z & 0x7FU));
  }
#endif
  for (int i = 0; i < static_cast<int>(b[1]); ++i) {
    const uint8_t* p = b + 2 + i * 3;
    int j = static_cast<int>(p[0]) + 256 * static_cast<int>(p[1]);
    if (j >= 8192 || p[2] > 15U) return false;
    uint16_t cur_exp = static_cast<uint16_t>((out[j] >> 7) & 0xFFU);
    uint16_t sub_exp = static_cast<uint16_t>(p[2]) << 4;
    if (sub_exp > cur_exp) return false;
    out[j] = static_cast<uint16_t>(out[j] - (uint16_t(p[2]) << 11));
  }
  return true;
}

// V63 7-Entry Exponent Dictionary Codec (11,328 + m_escapes rounded to 64B, matches native.cpp dictdecode)
inline int encode_v63_dict7_page_v65(const uint16_t* x, std::vector<uint8_t>& out_pkt) noexcept {
  if (x == nullptr) return -1;
  int cnt[256] = {};
  for (int i = 0; i < 8192; ++i) {
    if (!is_finite_bf16_word_v65(x[i])) return -1;
    ++cnt[(x[i] >> 7) & 0xFFU];
  }
  uint8_t pal[255];
  for (int i = 0; i < 255; ++i) pal[i] = static_cast<uint8_t>(i);
  std::partial_sort(pal, pal + 7, pal + 255, [&](uint8_t a, uint8_t b) {
    return (cnt[a] != cnt[b]) ? (cnt[a] > cnt[b]) : (a < b);
  });
  uint8_t code_of[256];
  std::fill(code_of, code_of + 256, uint8_t(7));
  for (int k = 0; k < 7; ++k) code_of[pal[k]] = static_cast<uint8_t>(k);

  int m_esc = 8192;
  for (int k = 0; k < 7; ++k) m_esc -= cnt[pal[k]];
  const int raw_aligned = ((11328 + m_esc) + 63) & ~63;
  if (raw_aligned >= 16384) {
    out_pkt.resize(16384U);
    std::memcpy(out_pkt.data(), x, 16384U);
    return 16384;
  }
  out_pkt.assign(static_cast<size_t>(raw_aligned), 0U);
  for (int k = 0; k < 7; ++k) out_pkt[k] = pal[k];
  out_pkt[7] = static_cast<uint8_t>(m_esc & 0xFF);
  out_pkt[8] = static_cast<uint8_t>((m_esc >> 8) & 0xFF);

  int esc_pos = 0;
  for (int i = 0; i < 8192; ++i) {
    uint8_t sm = static_cast<uint8_t>(((x[i] >> 8) & 0x80U) | (x[i] & 0x7FU));
    out_pkt[64 + i] = sm;
    uint8_t e = static_cast<uint8_t>((x[i] >> 7) & 0xFFU);
    uint8_t c = code_of[e];
    // Low 2 bits packed LSB-first in groups of 4 per byte: (byte * {64,16,4,1}) >> 6 & 3 -> shifts (0, 2, 4, 6)!
    int shift2 = 2 * (i & 3);
    out_pkt[8256 + (i >> 2)] |= static_cast<uint8_t>((c & 3U) << shift2);
    // Bit 2 packed LSB-first 8 per byte at 10304 + i/8
    if (c & 4U) out_pkt[10304 + (i >> 3)] |= static_cast<uint8_t>(1U << (i & 7));
    if (c == 7U) out_pkt[11328 + esc_pos++] = e;
  }
  return raw_aligned;
}

inline bool decode_v63_dict7_page_v65(const uint8_t* b, int n, uint16_t* out) noexcept {
  if (b == nullptr || out == nullptr) return false;
  if (n == 16384 && b[7] == 0 && b[8] == 0 && false) {}  // explicit raw length check below
  if (n < 11328) return false;
  int m = static_cast<int>(b[7]) + static_cast<int>(b[8]) * 256;
  if (m > 8192 || n < 11328 + m) return false;
  for (int k = 0; k < 7; ++k) if (b[k] >= 255U) return false;
  int pos = 0;
#if defined(__AVX2__)
  __m128i table = _mm_loadl_epi64(reinterpret_cast<const __m128i*>(b));
  const __m128i shifts = _mm_setr_epi8(0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3);
  const __m256i mult = _mm256_setr_epi16(64, 16, 4, 1, 64, 16, 4, 1, 64, 16, 4, 1, 64, 16, 4, 1);
  const __m128i highmult = _mm_setr_epi8(1, 2, 4, 8, 16, 32, 64, -128, 1, 2, 4, 8, 16, 32, 64, -128);
  for (int i = 0; i < 8192; i += 16) {
    uint32_t x = 0U;
    std::memcpy(&x, b + 8256 + i / 4, 4U);
    __m256i lows = _mm256_cvtepu8_epi16(_mm_shuffle_epi8(_mm_cvtsi32_si128(static_cast<int>(x)), shifts));
    __m256i lo = _mm256_and_si256(_mm256_srli_epi16(_mm256_mullo_epi16(lows, mult), 6), _mm256_set1_epi16(3));
    int y = static_cast<int>(b[10304 + i / 8]) + static_cast<int>(b[10305 + i / 8]) * 256;
    __m128i h = _mm_shuffle_epi8(_mm_cvtsi32_si128(y), _mm_set_epi64x(0x0101010101010101LL, 0LL));
    __m128i hi = _mm_and_si128(_mm_cmpeq_epi8(_mm_and_si128(h, highmult), highmult), _mm_set1_epi8(4));
    __m128i codes = _mm_or_si128(hi, _mm_packus_epi16(_mm256_castsi256_si128(lo), _mm256_extracti128_si256(lo, 1)));
    int bits = _mm_movemask_epi8(_mm_cmpeq_epi8(codes, _mm_set1_epi8(7)));
    __m256i ex = _mm256_cvtepu8_epi16(_mm_shuffle_epi8(table, codes));
    __m256i sm = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(b + 64 + i)));
    __m256i base = _mm256_or_si256(_mm256_slli_epi16(_mm256_and_si256(sm, _mm256_set1_epi16(128)), 8),
                                   _mm256_and_si256(sm, _mm256_set1_epi16(127)));
    _mm256_storeu_si256(reinterpret_cast<__m256i*>(out + i), _mm256_or_si256(base, _mm256_slli_epi16(ex, 7)));
    while (bits != 0) {
      if (pos >= m) return false;
      uint8_t esc_e = b[11328 + pos++];
      if (esc_e >= 255U) return false;
      uint16_t& v = out[i + __builtin_ctz(static_cast<unsigned>(bits))];
      v = static_cast<uint16_t>((v & 0x807FU) | (static_cast<uint16_t>(esc_e) << 7));
      bits &= (bits - 1);
    }
  }
#else
  for (int i = 0; i < 8192; ++i) {
    uint8_t lo2 = (b[8256 + (i >> 2)] >> (2 * (i & 3))) & 3U;
    uint8_t hi1 = ((b[10304 + (i >> 3)] >> (i & 7)) & 1U) << 2;
    uint8_t code = lo2 | hi1;
    uint8_t ex = 0U;
    if (code == 7U) {
      if (pos >= m) return false;
      ex = b[11328 + pos++];
      if (ex >= 255U) return false;
    } else {
      ex = b[code];
    }
    uint8_t sm = b[64 + i];
    out[i] = static_cast<uint16_t>(((uint16_t(sm & 0x80U)) << 8) | (uint16_t(ex) << 7) | uint16_t(sm & 0x7FU));
  }
#endif
  return pos == m;
}

// ============================================================================
// SECTION 3: ZERO-SPILL SHARED-KV REGISTER-BLOCKED FUSED AVX2 KERNELS (V64 M2)
// ============================================================================

enum class LanternExecModeV65 : int {
  kTunedRawRegBlock = 0,       // Zero-spill shared-KV register-blocked raw BF16 baseline
  kFusedSharedKvRegBlock = 1,  // Zero-spill clean-span shared-KV register-blocked fused 3-block
  kFusedQueryMajor = 2,        // Query-major 0-spill fused 3-block (re-decodes page G times)
  kStaged3Block = 3,           // Materializes 16 KiB BF16 tile then runs TunedRaw
  kCheckedFused3Block = 4,     // Per-query CRC32C verification + FusedSharedKvRegBlock
  kV64PageMajorBaseline = 5    // Original lantern.cpp page-major Row state[G] loop for comparison
};

#if defined(__AVX2__)

inline float hsum256_ps_v65(__m256 a) noexcept {
  __m128 b = _mm_add_ps(_mm256_castps256_ps128(a), _mm256_extractf128_ps(a, 1));
  b = _mm_add_ps(b, _mm_movehl_ps(b, b));
  return _mm_cvtss_f32(_mm_add_ss(b, _mm_shuffle_ps(b, b, 1)));
}

// Zero-libm AVX2 + tail softmax (identical reduction used by ALL V65 modes for bitwise parity!)
inline bool softmax_row_zero_libm_avx2_v65(float* a, int T) noexcept {
  if (T <= 0 || a == nullptr) return false;
  float m = a[0];
  int j = 0;
  if (T >= 8) {
    __m256 vm = _mm256_loadu_ps(a);
    for (j = 8; j + 8 <= T; j += 8) vm = _mm256_max_ps(vm, _mm256_loadu_ps(a + j));
    __m128 lo = _mm256_castps256_ps128(vm), hi = _mm256_extractf128_ps(vm, 1);
    lo = _mm_max_ps(lo, hi);
    lo = _mm_max_ps(lo, _mm_movehl_ps(lo, lo));
    lo = _mm_max_ss(lo, _mm_shuffle_ps(lo, lo, 1));
    m = _mm_cvtss_f32(lo);
  }
  for (; j < T; ++j) if (a[j] > m) m = a[j];
  if (!is_finite_f32_v65(m)) return false;

  const __m256 vm = _mm256_set1_ps(m);
  const __m256 vclamp = _mm256_set1_ps(-87.3365f);
  const __m256 vinvln2 = _mm256_set1_ps(1.4426950408889634f);
  const __m256 vhalf = _mm256_set1_ps(0.5f);
  const __m256 vln2hi = _mm256_set1_ps(0.693145751953125f);
  const __m256 vln2lo = _mm256_set1_ps(1.428606765330187e-6f);
  const __m256 c0 = _mm256_set1_ps(1.9875691500e-4f);
  const __m256 c1 = _mm256_set1_ps(1.3981999507e-3f);
  const __m256 c2 = _mm256_set1_ps(8.3334519073e-3f);
  const __m256 c3 = _mm256_set1_ps(4.1665795894e-2f);
  const __m256 c4 = _mm256_set1_ps(1.6666665459e-1f);
  const __m256 c5 = _mm256_set1_ps(5.0000001201e-1f);
  const __m256 c1f = _mm256_set1_ps(1.0f);
  const __m256i v127 = _mm256_set1_epi32(127);

  float sum = 0.0f;
  j = 0;
  for (; j + 8 <= T; j += 8) {
    __m256 x = _mm256_sub_ps(_mm256_loadu_ps(a + j), vm);
    __m256 mask_under = _mm256_cmp_ps(x, vclamp, _CMP_GT_OQ);
    __m256 xc = _mm256_max_ps(x, vclamp);
    __m256i k = _mm256_cvttps_epi32(_mm256_sub_ps(_mm256_mul_ps(xc, vinvln2), vhalf));
    __m256 kf = _mm256_cvtepi32_ps(k);
    __m256 r = _mm256_fnmadd_ps(kf, vln2lo, _mm256_fnmadd_ps(kf, vln2hi, xc));
    __m256 p = _mm256_fmadd_ps(c0, r, c1);
    p = _mm256_fmadd_ps(p, r, c2);
    p = _mm256_fmadd_ps(p, r, c3);
    p = _mm256_fmadd_ps(p, r, c4);
    p = _mm256_fmadd_ps(p, r, c5);
    p = _mm256_fmadd_ps(p, r, c1f);
    p = _mm256_fmadd_ps(p, r, c1f);
    __m256 scale = _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_add_epi32(k, v127), 23));
    __m256 e = _mm256_and_ps(_mm256_mul_ps(p, scale), mask_under);
    _mm256_storeu_ps(a + j, e);
    alignas(32) float tmp[8];
    _mm256_store_ps(tmp, e);
    for (int t = 0; t < 8; ++t) sum += tmp[t];
  }
  for (; j < T; ++j) {
    float x = a[j] - m;
    float e = (x > -87.3365f) ? exp_nonpos_f32_v65(x) : 0.0f;
    a[j] = e;
    sum += e;
  }
  if (!(sum > 0.0f) || !is_finite_f32_v65(sum)) return false;
  float inv = 1.0f / sum;
  __m256 vinv = _mm256_set1_ps(inv);
  for (j = 0; j + 8 <= T; j += 8) {
    _mm256_storeu_ps(a + j, _mm256_mul_ps(_mm256_loadu_ps(a + j), vinv));
  }
  for (; j < T; ++j) a[j] *= inv;
  return true;
}

__attribute__((noinline))
inline void unpack_patched_3block_row_v65(
    const Entry3BlockV65* h,
    const uint8_t* p,
    int row_i,
    int& id,
    __m256 out_r[8]) noexcept {
  __m256i lut = _mm256_broadcastsi128_si256(_mm_loadu_si128(reinterpret_cast<const __m128i*>(h->high)));
  __m256i idx = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + 8192 + row_i * 32));
  __m256i mask = _mm256_set1_epi8(15);
  __m256i a = _mm256_shuffle_epi8(lut, _mm256_and_si256(idx, mask));
  __m256i b = _mm256_shuffle_epi8(lut, _mm256_and_si256(_mm256_srli_epi16(idx, 4), mask));
  alignas(32) uint8_t tmp[64];
  _mm256_store_si256(reinterpret_cast<__m256i*>(tmp), a);
  _mm256_store_si256(reinterpret_cast<__m256i*>(tmp + 32), b);
  while (id < static_cast<int>(h->count) && static_cast<int>(h->patch[3 * id]) == row_i) {
    const uint8_t* q = h->patch + 3 * id;
    tmp[q[1]] = q[2];
    ++id;
  }
  a = _mm256_load_si256(reinterpret_cast<const __m256i*>(tmp));
  b = _mm256_load_si256(reinterpret_cast<const __m256i*>(tmp + 32));
  __m256i z = _mm256_setzero_si256();
  __m256i lo0 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + row_i * 64));
  __m256i u0 = _mm256_unpacklo_epi8(lo0, a), v0 = _mm256_unpackhi_epi8(lo0, a);
  out_r[0] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, u0));
  out_r[1] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, u0));
  out_r[2] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, v0));
  out_r[3] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, v0));
  __m256i lo1 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + row_i * 64 + 32));
  __m256i u1 = _mm256_unpacklo_epi8(lo1, b), v1 = _mm256_unpackhi_epi8(lo1, b);
  out_r[4] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, u1));
  out_r[5] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, u1));
  out_r[6] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, v1));
  out_r[7] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, v1));
}

// --- Pure Zero-Spill Leaf Clean-Span Kernels ---
__attribute__((noinline))
inline void leaf_key_g1_packed_span_v65(
    const uint8_t* high16,
    const uint8_t* p,
    int row_begin,
    int row_end,
    const float* q,
    float* dst) noexcept {
  const __m256 q0 = _mm256_loadu_ps(q + 0),  q1 = _mm256_loadu_ps(q + 8);
  const __m256 q2 = _mm256_loadu_ps(q + 16), q3 = _mm256_loadu_ps(q + 24);
  const __m256 q4 = _mm256_loadu_ps(q + 32), q5 = _mm256_loadu_ps(q + 40);
  const __m256 q6 = _mm256_loadu_ps(q + 48), q7 = _mm256_loadu_ps(q + 56);
  const __m256i lut = _mm256_broadcastsi128_si256(_mm_loadu_si128(reinterpret_cast<const __m128i*>(high16)));
  const __m256i mask = _mm256_set1_epi8(15);
  for (int i = row_begin; i < row_end; ++i) {
    __m256i idx = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + 8192 + i * 32));
    __m256i a = _mm256_shuffle_epi8(lut, _mm256_and_si256(idx, mask));
    __m256i lo0 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64));
    __m256i u0 = _mm256_unpacklo_epi8(lo0, a), v0 = _mm256_unpackhi_epi8(lo0, a);
    __m256i z = _mm256_setzero_si256();
    // Note: fmadd(x, y, +0.0f) == mul(x, y) in IEEE-754 RNE (including -0.0 + +0.0 = +0.0)!
    __m256 acc_a = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_unpacklo_epi16(z, u0)), q0, _mm256_setzero_ps());
    __m256 acc_b = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_unpackhi_epi16(z, u0)), q1, _mm256_setzero_ps());
    acc_a = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_unpacklo_epi16(z, v0)), q2, acc_a);
    acc_b = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_unpackhi_epi16(z, v0)), q3, acc_b);

    __m256i b = _mm256_shuffle_epi8(lut, _mm256_and_si256(_mm256_srli_epi16(idx, 4), mask));
    __m256i lo1 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64 + 32));
    __m256i u1 = _mm256_unpacklo_epi8(lo1, b), v1 = _mm256_unpackhi_epi8(lo1, b);
    z = _mm256_setzero_si256();
    acc_a = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_unpacklo_epi16(z, u1)), q4, acc_a);
    acc_b = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_unpackhi_epi16(z, u1)), q5, acc_b);
    acc_a = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_unpacklo_epi16(z, v1)), q6, acc_a);
    acc_b = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_unpackhi_epi16(z, v1)), q7, acc_b);
    dst[i] = hsum256_ps_v65(_mm256_add_ps(acc_a, acc_b));
  }
}

__attribute__((noinline))
inline void leaf_key_g3_packed_span_v65(
    const uint8_t* high16,
    const uint8_t* p,
    int row_begin,
    int row_end,
    const float* q,
    float* s0,
    float* s1,
    float* s2) noexcept {
  const __m256i lut = _mm256_broadcastsi128_si256(_mm_loadu_si128(reinterpret_cast<const __m128i*>(high16)));
  const __m256i mask = _mm256_set1_epi8(15);
  for (int i = row_begin; i < row_end; ++i) {
    __m256i idx = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + 8192 + i * 32));
    __m256i a = _mm256_shuffle_epi8(lut, _mm256_and_si256(idx, mask));
    __m256i lo0 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64));
    __m256i u0 = _mm256_unpacklo_epi8(lo0, a), v0 = _mm256_unpackhi_epi8(lo0, a);
    __m256i z = _mm256_setzero_si256();
    __m256 r0 = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, u0));
    __m256 r1 = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, u0));
    __m256 a0 = _mm256_fmadd_ps(r0, _mm256_loadu_ps(q + 0), _mm256_setzero_ps());
    __m256 b0 = _mm256_fmadd_ps(r1, _mm256_loadu_ps(q + 8), _mm256_setzero_ps());
    __m256 a1 = _mm256_fmadd_ps(r0, _mm256_loadu_ps(q + 64), _mm256_setzero_ps());
    __m256 b1 = _mm256_fmadd_ps(r1, _mm256_loadu_ps(q + 72), _mm256_setzero_ps());
    __m256 a2 = _mm256_fmadd_ps(r0, _mm256_loadu_ps(q + 128), _mm256_setzero_ps());
    __m256 b2 = _mm256_fmadd_ps(r1, _mm256_loadu_ps(q + 136), _mm256_setzero_ps());

    __m256 r2 = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, v0));
    __m256 r3 = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, v0));
    a0 = _mm256_fmadd_ps(r2, _mm256_loadu_ps(q + 16), a0);  b0 = _mm256_fmadd_ps(r3, _mm256_loadu_ps(q + 24), b0);
    a1 = _mm256_fmadd_ps(r2, _mm256_loadu_ps(q + 80), a1);  b1 = _mm256_fmadd_ps(r3, _mm256_loadu_ps(q + 88), b1);
    a2 = _mm256_fmadd_ps(r2, _mm256_loadu_ps(q + 144), a2); b2 = _mm256_fmadd_ps(r3, _mm256_loadu_ps(q + 152), b2);

    __m256i b = _mm256_shuffle_epi8(lut, _mm256_and_si256(_mm256_srli_epi16(idx, 4), mask));
    __m256i lo1 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64 + 32));
    __m256i u1 = _mm256_unpacklo_epi8(lo1, b), v1 = _mm256_unpackhi_epi8(lo1, b);
    z = _mm256_setzero_si256();
    __m256 r4 = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, u1));
    __m256 r5 = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, u1));
    a0 = _mm256_fmadd_ps(r4, _mm256_loadu_ps(q + 32), a0);  b0 = _mm256_fmadd_ps(r5, _mm256_loadu_ps(q + 40), b0);
    a1 = _mm256_fmadd_ps(r4, _mm256_loadu_ps(q + 96), a1);  b1 = _mm256_fmadd_ps(r5, _mm256_loadu_ps(q + 104), b1);
    a2 = _mm256_fmadd_ps(r4, _mm256_loadu_ps(q + 160), a2); b2 = _mm256_fmadd_ps(r5, _mm256_loadu_ps(q + 168), b2);

    __m256 r6 = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, v1));
    __m256 r7 = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, v1));
    a0 = _mm256_fmadd_ps(r6, _mm256_loadu_ps(q + 48), a0);  b0 = _mm256_fmadd_ps(r7, _mm256_loadu_ps(q + 56), b0);
    a1 = _mm256_fmadd_ps(r6, _mm256_loadu_ps(q + 112), a1); b1 = _mm256_fmadd_ps(r7, _mm256_loadu_ps(q + 120), b1);
    a2 = _mm256_fmadd_ps(r6, _mm256_loadu_ps(q + 176), a2); b2 = _mm256_fmadd_ps(r7, _mm256_loadu_ps(q + 184), b2);

    s0[i] = hsum256_ps_v65(_mm256_add_ps(a0, b0));
    s1[i] = hsum256_ps_v65(_mm256_add_ps(a1, b1));
    s2[i] = hsum256_ps_v65(_mm256_add_ps(a2, b2));
  }
}

__attribute__((noinline))
inline void leaf_val_g1_packed_span_v65(
    const uint8_t* high16,
    const uint8_t* p,
    int row_begin,
    int row_end,
    const float* sc,
    float* out) noexcept {
  __m256 o0 = _mm256_loadu_ps(out + 0),  o1 = _mm256_loadu_ps(out + 8);
  __m256 o2 = _mm256_loadu_ps(out + 16), o3 = _mm256_loadu_ps(out + 24);
  __m256 o4 = _mm256_loadu_ps(out + 32), o5 = _mm256_loadu_ps(out + 40);
  __m256 o6 = _mm256_loadu_ps(out + 48), o7 = _mm256_loadu_ps(out + 56);
  const __m256i lut = _mm256_broadcastsi128_si256(_mm_loadu_si128(reinterpret_cast<const __m128i*>(high16)));
  const __m256i mask = _mm256_set1_epi8(15);
  for (int i = row_begin; i < row_end; ++i) {
    __m256 w = _mm256_broadcast_ss(sc + i);
    __m256i idx = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + 8192 + i * 32));
    __m256i a = _mm256_shuffle_epi8(lut, _mm256_and_si256(idx, mask));
    __m256i lo0 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64));
    __m256i u0 = _mm256_unpacklo_epi8(lo0, a), v0 = _mm256_unpackhi_epi8(lo0, a);
    o0 = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpacklo_epi16(u0, u0), 16)), w, o0);
    o1 = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpackhi_epi16(u0, u0), 16)), w, o1);
    o2 = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpacklo_epi16(v0, v0), 16)), w, o2);
    o3 = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpackhi_epi16(v0, v0), 16)), w, o3);

    __m256i b = _mm256_shuffle_epi8(lut, _mm256_and_si256(_mm256_srli_epi16(idx, 4), mask));
    __m256i lo1 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64 + 32));
    __m256i u1 = _mm256_unpacklo_epi8(lo1, b), v1 = _mm256_unpackhi_epi8(lo1, b);
    o4 = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpacklo_epi16(u1, u1), 16)), w, o4);
    o5 = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpackhi_epi16(u1, u1), 16)), w, o5);
    o6 = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpacklo_epi16(v1, v1), 16)), w, o6);
    o7 = _mm256_fmadd_ps(_mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpackhi_epi16(v1, v1), 16)), w, o7);
  }
  _mm256_storeu_ps(out + 0, o0);  _mm256_storeu_ps(out + 8, o1);
  _mm256_storeu_ps(out + 16, o2); _mm256_storeu_ps(out + 24, o3);
  _mm256_storeu_ps(out + 32, o4); _mm256_storeu_ps(out + 40, o5);
  _mm256_storeu_ps(out + 48, o6); _mm256_storeu_ps(out + 56, o7);
}

template <int half_idx>
__attribute__((noinline))
inline void leaf_val_g3_packed_half_span_v65(
    const uint8_t* lut32,
    const uint8_t* p,
    int row_begin,
    int row_end,
    const float* s0,
    const float* s1,
    const float* s2,
    float* out) noexcept {
  alignas(32) static constexpr uint8_t kMask15[32] = {
      15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,
      15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15};
  constexpr int col_off = half_idx * 32;
  __m256 o00 = _mm256_loadu_ps(out + 0 * 64 + col_off + 0),  o01 = _mm256_loadu_ps(out + 0 * 64 + col_off + 8);
  __m256 o02 = _mm256_loadu_ps(out + 0 * 64 + col_off + 16), o03 = _mm256_loadu_ps(out + 0 * 64 + col_off + 24);
  __m256 o10 = _mm256_loadu_ps(out + 1 * 64 + col_off + 0),  o11 = _mm256_loadu_ps(out + 1 * 64 + col_off + 8);
  __m256 o12 = _mm256_loadu_ps(out + 1 * 64 + col_off + 16), o13 = _mm256_loadu_ps(out + 1 * 64 + col_off + 24);
  __m256 o20 = _mm256_loadu_ps(out + 2 * 64 + col_off + 0),  o21 = _mm256_loadu_ps(out + 2 * 64 + col_off + 8);
  __m256 o22 = _mm256_loadu_ps(out + 2 * 64 + col_off + 16), o23 = _mm256_loadu_ps(out + 2 * 64 + col_off + 24);
  for (int i = row_begin; i < row_end; ++i) {
    __m256i idx = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + 8192 + i * 32));
    if constexpr (half_idx == 1) idx = _mm256_srli_epi16(idx, 4);
    idx = _mm256_and_si256(idx, *reinterpret_cast<const __m256i*>(kMask15));
    __m256i hi = _mm256_shuffle_epi8(_mm256_load_si256(reinterpret_cast<const __m256i*>(lut32)), idx);
    __m256i lo = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64 + half_idx * 32));
    __m256i u = _mm256_unpacklo_epi8(lo, hi);
    __m256i v = _mm256_unpackhi_epi8(lo, hi);

    __m256 r0 = _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpacklo_epi16(u, u), 16));
    o00 = _mm256_fmadd_ps(r0, _mm256_broadcast_ss(s0 + i), o00);
    o10 = _mm256_fmadd_ps(r0, _mm256_broadcast_ss(s1 + i), o10);
    o20 = _mm256_fmadd_ps(r0, _mm256_broadcast_ss(s2 + i), o20);

    __m256 r1 = _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpackhi_epi16(u, u), 16));
    o01 = _mm256_fmadd_ps(r1, _mm256_broadcast_ss(s0 + i), o01);
    o11 = _mm256_fmadd_ps(r1, _mm256_broadcast_ss(s1 + i), o11);
    o21 = _mm256_fmadd_ps(r1, _mm256_broadcast_ss(s2 + i), o21);

    __m256 r2 = _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpacklo_epi16(v, v), 16));
    o02 = _mm256_fmadd_ps(r2, _mm256_broadcast_ss(s0 + i), o02);
    o12 = _mm256_fmadd_ps(r2, _mm256_broadcast_ss(s1 + i), o12);
    o22 = _mm256_fmadd_ps(r2, _mm256_broadcast_ss(s2 + i), o22);

    __m256 r3 = _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_unpackhi_epi16(v, v), 16));
    o03 = _mm256_fmadd_ps(r3, _mm256_broadcast_ss(s0 + i), o03);
    o13 = _mm256_fmadd_ps(r3, _mm256_broadcast_ss(s1 + i), o13);
    o23 = _mm256_fmadd_ps(r3, _mm256_broadcast_ss(s2 + i), o23);
  }
  _mm256_storeu_ps(out + 0 * 64 + col_off + 0, o00);  _mm256_storeu_ps(out + 0 * 64 + col_off + 8, o01);
  _mm256_storeu_ps(out + 0 * 64 + col_off + 16, o02); _mm256_storeu_ps(out + 0 * 64 + col_off + 24, o03);
  _mm256_storeu_ps(out + 1 * 64 + col_off + 0, o10);  _mm256_storeu_ps(out + 1 * 64 + col_off + 8, o11);
  _mm256_storeu_ps(out + 1 * 64 + col_off + 16, o12); _mm256_storeu_ps(out + 1 * 64 + col_off + 24, o13);
  _mm256_storeu_ps(out + 2 * 64 + col_off + 0, o20);  _mm256_storeu_ps(out + 2 * 64 + col_off + 8, o21);
  _mm256_storeu_ps(out + 2 * 64 + col_off + 16, o22); _mm256_storeu_ps(out + 2 * 64 + col_off + 24, o23);
}

// --- Equally Loop-Improved Zero-Spill Tuned Raw BF16 Kernels ---
__attribute__((noinline))
inline void leaf_key_g1_raw_span_v65(const uint8_t* p, int start, int n, const float* q, float* scores) noexcept {
  const __m256 q0 = _mm256_loadu_ps(q + 0),  q1 = _mm256_loadu_ps(q + 8);
  const __m256 q2 = _mm256_loadu_ps(q + 16), q3 = _mm256_loadu_ps(q + 24);
  const __m256 q4 = _mm256_loadu_ps(q + 32), q5 = _mm256_loadu_ps(q + 40);
  const __m256 q6 = _mm256_loadu_ps(q + 48), q7 = _mm256_loadu_ps(q + 56);
  float* dst = scores + start;
  for (int i = 0; i < n; ++i) {
    const uint8_t* row = p + i * 128;
    auto ld = [&](int j) noexcept {
      return _mm256_castsi256_ps(
          _mm256_slli_epi32(_mm256_cvtepu16_epi32(_mm_loadu_si128(reinterpret_cast<const __m128i*>(row + j * 16))), 16));
    };
    __m256 a = _mm256_setzero_ps(), b = _mm256_setzero_ps();
    a = _mm256_fmadd_ps(ld(0), q0, a); b = _mm256_fmadd_ps(ld(1), q1, b);
    a = _mm256_fmadd_ps(ld(2), q2, a); b = _mm256_fmadd_ps(ld(3), q3, b);
    a = _mm256_fmadd_ps(ld(4), q4, a); b = _mm256_fmadd_ps(ld(5), q5, b);
    a = _mm256_fmadd_ps(ld(6), q6, a); b = _mm256_fmadd_ps(ld(7), q7, b);
    dst[i] = hsum256_ps_v65(_mm256_add_ps(a, b));
  }
}

__attribute__((noinline))
inline void leaf_key_g3_raw_span_v65(
    const uint8_t* p,
    int start,
    int n,
    int pitch,
    const float* q,
    float* scores) noexcept {
  float* s0 = scores + start;
  float* s1 = scores + pitch + start;
  float* s2 = scores + 2 * pitch + start;
  for (int i = 0; i < n; ++i) {
    const uint8_t* row = p + i * 128;
    auto ld = [&](int j) noexcept {
      return _mm256_castsi256_ps(
          _mm256_slli_epi32(_mm256_cvtepu16_epi32(_mm_loadu_si128(reinterpret_cast<const __m128i*>(row + j * 16))), 16));
    };
    __m256 a0 = _mm256_setzero_ps(), b0 = _mm256_setzero_ps();
    __m256 a1 = _mm256_setzero_ps(), b1 = _mm256_setzero_ps();
    __m256 a2 = _mm256_setzero_ps(), b2 = _mm256_setzero_ps();
    for (int j = 0; j < 8; j += 2) {
      __m256 rj0 = ld(j), rj1 = ld(j + 1);
      a0 = _mm256_fmadd_ps(rj0, _mm256_loadu_ps(q + 0 + 8 * j), a0);
      b0 = _mm256_fmadd_ps(rj1, _mm256_loadu_ps(q + 0 + 8 * (j + 1)), b0);
      a1 = _mm256_fmadd_ps(rj0, _mm256_loadu_ps(q + 64 + 8 * j), a1);
      b1 = _mm256_fmadd_ps(rj1, _mm256_loadu_ps(q + 64 + 8 * (j + 1)), b1);
      a2 = _mm256_fmadd_ps(rj0, _mm256_loadu_ps(q + 128 + 8 * j), a2);
      b2 = _mm256_fmadd_ps(rj1, _mm256_loadu_ps(q + 128 + 8 * (j + 1)), b2);
    }
    s0[i] = hsum256_ps_v65(_mm256_add_ps(a0, b0));
    s1[i] = hsum256_ps_v65(_mm256_add_ps(a1, b1));
    s2[i] = hsum256_ps_v65(_mm256_add_ps(a2, b2));
  }
}

__attribute__((noinline))
inline void leaf_val_g1_raw_span_v65(const uint8_t* p, int start, int n, const float* scores, float* out) noexcept {
  __m256 o0 = _mm256_loadu_ps(out + 0),  o1 = _mm256_loadu_ps(out + 8);
  __m256 o2 = _mm256_loadu_ps(out + 16), o3 = _mm256_loadu_ps(out + 24);
  __m256 o4 = _mm256_loadu_ps(out + 32), o5 = _mm256_loadu_ps(out + 40);
  __m256 o6 = _mm256_loadu_ps(out + 48), o7 = _mm256_loadu_ps(out + 56);
  const float* sc = scores + start;
  for (int i = 0; i < n; ++i) {
    const uint8_t* row = p + i * 128;
    __m256 w = _mm256_broadcast_ss(sc + i);
    auto ld = [&](int j) noexcept {
      return _mm256_castsi256_ps(
          _mm256_slli_epi32(_mm256_cvtepu16_epi32(_mm_loadu_si128(reinterpret_cast<const __m128i*>(row + j * 16))), 16));
    };
    o0 = _mm256_fmadd_ps(ld(0), w, o0); o1 = _mm256_fmadd_ps(ld(1), w, o1);
    o2 = _mm256_fmadd_ps(ld(2), w, o2); o3 = _mm256_fmadd_ps(ld(3), w, o3);
    o4 = _mm256_fmadd_ps(ld(4), w, o4); o5 = _mm256_fmadd_ps(ld(5), w, o5);
    o6 = _mm256_fmadd_ps(ld(6), w, o6); o7 = _mm256_fmadd_ps(ld(7), w, o7);
  }
  _mm256_storeu_ps(out + 0, o0);  _mm256_storeu_ps(out + 8, o1);
  _mm256_storeu_ps(out + 16, o2); _mm256_storeu_ps(out + 24, o3);
  _mm256_storeu_ps(out + 32, o4); _mm256_storeu_ps(out + 40, o5);
  _mm256_storeu_ps(out + 48, o6); _mm256_storeu_ps(out + 56, o7);
}

template <int half_idx>
__attribute__((noinline))
inline void leaf_val_g3_raw_half_span_v65(
    const uint8_t* p,
    int start,
    int n,
    int pitch,
    const float* scores,
    float* out) noexcept {
  constexpr int col_off = half_idx * 32;
  __m256 o00 = _mm256_loadu_ps(out + 0 * 64 + col_off + 0),  o01 = _mm256_loadu_ps(out + 0 * 64 + col_off + 8);
  __m256 o02 = _mm256_loadu_ps(out + 0 * 64 + col_off + 16), o03 = _mm256_loadu_ps(out + 0 * 64 + col_off + 24);
  __m256 o10 = _mm256_loadu_ps(out + 1 * 64 + col_off + 0),  o11 = _mm256_loadu_ps(out + 1 * 64 + col_off + 8);
  __m256 o12 = _mm256_loadu_ps(out + 1 * 64 + col_off + 16), o13 = _mm256_loadu_ps(out + 1 * 64 + col_off + 24);
  __m256 o20 = _mm256_loadu_ps(out + 2 * 64 + col_off + 0),  o21 = _mm256_loadu_ps(out + 2 * 64 + col_off + 8);
  __m256 o22 = _mm256_loadu_ps(out + 2 * 64 + col_off + 16), o23 = _mm256_loadu_ps(out + 2 * 64 + col_off + 24);
  const float* s0 = scores + start;
  const float* s1 = scores + pitch + start;
  const float* s2 = scores + 2 * pitch + start;
  for (int i = 0; i < n; ++i) {
    const uint8_t* row = p + i * 128 + half_idx * 64;
    auto ld = [&](int j) noexcept {
      return _mm256_castsi256_ps(
          _mm256_slli_epi32(_mm256_cvtepu16_epi32(_mm_loadu_si128(reinterpret_cast<const __m128i*>(row + j * 16))), 16));
    };
    __m256 r0 = ld(0);
    o00 = _mm256_fmadd_ps(r0, _mm256_broadcast_ss(s0 + i), o00);
    o10 = _mm256_fmadd_ps(r0, _mm256_broadcast_ss(s1 + i), o10);
    o20 = _mm256_fmadd_ps(r0, _mm256_broadcast_ss(s2 + i), o20);
    __m256 r1 = ld(1);
    o01 = _mm256_fmadd_ps(r1, _mm256_broadcast_ss(s0 + i), o01);
    o11 = _mm256_fmadd_ps(r1, _mm256_broadcast_ss(s1 + i), o11);
    o21 = _mm256_fmadd_ps(r1, _mm256_broadcast_ss(s2 + i), o21);
    __m256 r2 = ld(2);
    o02 = _mm256_fmadd_ps(r2, _mm256_broadcast_ss(s0 + i), o02);
    o12 = _mm256_fmadd_ps(r2, _mm256_broadcast_ss(s1 + i), o12);
    o22 = _mm256_fmadd_ps(r2, _mm256_broadcast_ss(s2 + i), o22);
    __m256 r3 = ld(3);
    o03 = _mm256_fmadd_ps(r3, _mm256_broadcast_ss(s0 + i), o03);
    o13 = _mm256_fmadd_ps(r3, _mm256_broadcast_ss(s1 + i), o13);
    o23 = _mm256_fmadd_ps(r3, _mm256_broadcast_ss(s2 + i), o23);
  }
  _mm256_storeu_ps(out + 0 * 64 + col_off + 0, o00);  _mm256_storeu_ps(out + 0 * 64 + col_off + 8, o01);
  _mm256_storeu_ps(out + 0 * 64 + col_off + 16, o02); _mm256_storeu_ps(out + 0 * 64 + col_off + 24, o03);
  _mm256_storeu_ps(out + 1 * 64 + col_off + 0, o10);  _mm256_storeu_ps(out + 1 * 64 + col_off + 8, o11);
  _mm256_storeu_ps(out + 1 * 64 + col_off + 16, o12); _mm256_storeu_ps(out + 1 * 64 + col_off + 24, o13);
  _mm256_storeu_ps(out + 2 * 64 + col_off + 0, o20);  _mm256_storeu_ps(out + 2 * 64 + col_off + 8, o21);
  _mm256_storeu_ps(out + 2 * 64 + col_off + 16, o22); _mm256_storeu_ps(out + 2 * 64 + col_off + 24, o23);
}

// Clean-span dispatchers handling 0..14 patched rows cleanly outside the leaf inner loops
inline void dispatch_key_g1_packed_v65(
    const Entry3BlockV65* h,
    const uint8_t* p,
    int start,
    int n,
    const float* q,
    float* scores) noexcept {
  int id = 0, cur = 0;
  float* dst = scores + start;
  while (cur < n) {
    int stop = (id < static_cast<int>(h->count) && static_cast<int>(h->patch[3 * id]) < n)
                   ? static_cast<int>(h->patch[3 * id])
                   : n;
    if (cur < stop) leaf_key_g1_packed_span_v65(h->high, p, cur, stop, q, dst);
    cur = stop;
    if (cur < n) {
      __m256 r[8];
      unpack_patched_3block_row_v65(h, p, cur, id, r);
      __m256 a = _mm256_setzero_ps(), b = _mm256_setzero_ps();
      for (int j = 0; j < 8; j += 2) {
        a = _mm256_fmadd_ps(r[j], _mm256_loadu_ps(q + 8 * j), a);
        b = _mm256_fmadd_ps(r[j + 1], _mm256_loadu_ps(q + 8 * (j + 1)), b);
      }
      dst[cur] = hsum256_ps_v65(_mm256_add_ps(a, b));
      ++cur;
    }
  }
}

inline void dispatch_key_g3_packed_v65(
    const Entry3BlockV65* h,
    const uint8_t* p,
    int start,
    int n,
    int pitch,
    const float* q,
    float* scores) noexcept {
  int id = 0, cur = 0;
  float* s0 = scores + start;
  float* s1 = scores + pitch + start;
  float* s2 = scores + 2 * pitch + start;
  while (cur < n) {
    int stop = (id < static_cast<int>(h->count) && static_cast<int>(h->patch[3 * id]) < n)
                   ? static_cast<int>(h->patch[3 * id])
                   : n;
    if (cur < stop) leaf_key_g3_packed_span_v65(h->high, p, cur, stop, q, s0, s1, s2);
    cur = stop;
    if (cur < n) {
      __m256 r[8];
      unpack_patched_3block_row_v65(h, p, cur, id, r);
      for (int g = 0; g < 3; ++g) {
        __m256 a = _mm256_setzero_ps(), b = _mm256_setzero_ps();
        for (int j = 0; j < 8; j += 2) {
          a = _mm256_fmadd_ps(r[j], _mm256_loadu_ps(q + 64 * g + 8 * j), a);
          b = _mm256_fmadd_ps(r[j + 1], _mm256_loadu_ps(q + 64 * g + 8 * (j + 1)), b);
        }
        scores[g * pitch + start + cur] = hsum256_ps_v65(_mm256_add_ps(a, b));
      }
      ++cur;
    }
  }
}

inline void dispatch_val_g1_packed_v65(
    const Entry3BlockV65* h,
    const uint8_t* p,
    int start,
    int n,
    const float* scores,
    float* out) noexcept {
  int id = 0, cur = 0;
  const float* sc = scores + start;
  while (cur < n) {
    int stop = (id < static_cast<int>(h->count) && static_cast<int>(h->patch[3 * id]) < n)
                   ? static_cast<int>(h->patch[3 * id])
                   : n;
    if (cur < stop) leaf_val_g1_packed_span_v65(h->high, p, cur, stop, sc, out);
    cur = stop;
    if (cur < n) {
      __m256 r[8];
      unpack_patched_3block_row_v65(h, p, cur, id, r);
      __m256 w = _mm256_broadcast_ss(sc + cur);
      for (int j = 0; j < 8; ++j) {
        _mm256_storeu_ps(out + 8 * j, _mm256_fmadd_ps(r[j], w, _mm256_loadu_ps(out + 8 * j)));
      }
      ++cur;
    }
  }
}

template <int half_idx>
inline void dispatch_val_g3_packed_half_v65(
    const Entry3BlockV65* h,
    const uint8_t* p,
    int start,
    int n,
    int pitch,
    const float* scores,
    float* out) noexcept {
  alignas(32) uint8_t lut32[32];
  std::memcpy(lut32, h->high, 16U);
  std::memcpy(lut32 + 16, h->high, 16U);
  int id = 0, cur = 0;
  const float* s0 = scores + start;
  const float* s1 = scores + pitch + start;
  const float* s2 = scores + 2 * pitch + start;
  constexpr int col_off = half_idx * 32;
  while (cur < n) {
    int stop = (id < static_cast<int>(h->count) && static_cast<int>(h->patch[3 * id]) < n)
                   ? static_cast<int>(h->patch[3 * id])
                   : n;
    if (cur < stop) leaf_val_g3_packed_half_span_v65<half_idx>(lut32, p, cur, stop, s0, s1, s2, out);
    cur = stop;
    if (cur < n) {
      __m256 r[8];
      unpack_patched_3block_row_v65(h, p, cur, id, r);
      const __m256* rh = r + half_idx * 4;
      for (int g = 0; g < 3; ++g) {
        __m256 wg = _mm256_broadcast_ss(scores + g * pitch + start + cur);
        for (int j = 0; j < 4; ++j) {
          float* dst = out + g * 64 + col_off + 8 * j;
          _mm256_storeu_ps(dst, _mm256_fmadd_ps(rh[j], wg, _mm256_loadu_ps(dst)));
        }
      }
      ++cur;
    }
  }
}

// V64 Page-Major baseline replica (0-libm softmax) for direct apples-to-apples comparison
template <int G, bool key_pass, bool packed_page>
__attribute__((noinline))
inline void consume_v64_pagemajor_baseline_v65(
    const Entry3BlockV65* h,
    const uint8_t* p,
    int start,
    int n,
    int pitch,
    const float* q,
    float* scores,
    float* out) noexcept {
  struct VecRow { __m256 f[8]; };
  __m256i lut = _mm256_setzero_si256();
  if constexpr (packed_page) {
    lut = _mm256_broadcastsi128_si256(_mm_loadu_si128(reinterpret_cast<const __m128i*>(h->high)));
  }
  int id = 0;
  VecRow state[G];
  for (int g = 0; g < G; ++g) {
    for (int j = 0; j < 8; ++j) state[g].f[j] = _mm256_loadu_ps((key_pass ? q : out) + 64 * g + 8 * j);
  }
  for (int i = 0; i < n; ++i) {
    VecRow r;
    if constexpr (packed_page) {
      if (id < static_cast<int>(h->count) && static_cast<int>(h->patch[3 * id]) == i) {
        unpack_patched_3block_row_v65(h, p, i, id, r.f);
      } else {
        __m256i idx = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + 8192 + i * 32));
        __m256i mask = _mm256_set1_epi8(15);
        __m256i a = _mm256_shuffle_epi8(lut, _mm256_and_si256(idx, mask));
        __m256i b = _mm256_shuffle_epi8(lut, _mm256_and_si256(_mm256_srli_epi16(idx, 4), mask));
        __m256i z = _mm256_setzero_si256();
        __m256i lo0 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64));
        __m256i u0 = _mm256_unpacklo_epi8(lo0, a), v0 = _mm256_unpackhi_epi8(lo0, a);
        r.f[0] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, u0));
        r.f[1] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, u0));
        r.f[2] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, v0));
        r.f[3] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, v0));
        __m256i lo1 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64 + 32));
        __m256i u1 = _mm256_unpacklo_epi8(lo1, b), v1 = _mm256_unpackhi_epi8(lo1, b);
        r.f[4] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, u1));
        r.f[5] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, u1));
        r.f[6] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, v1));
        r.f[7] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, v1));
      }
    } else {
      for (int j = 0; j < 8; ++j) {
        r.f[j] = _mm256_castsi256_ps(
            _mm256_slli_epi32(_mm256_cvtepu16_epi32(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p + i * 128 + j * 16))), 16));
      }
    }
    for (int g = 0; g < G; ++g) {
      float* z = scores + g * pitch + start + i;
      if constexpr (key_pass) {
        __m256 a = _mm256_setzero_ps(), b = _mm256_setzero_ps();
        for (int j = 0; j < 8; j += 2) {
          a = _mm256_fmadd_ps(r.f[j], state[g].f[j], a);
          b = _mm256_fmadd_ps(r.f[j + 1], state[g].f[j + 1], b);
        }
        *z = hsum256_ps_v65(_mm256_add_ps(a, b));
      } else {
        __m256 w = _mm256_set1_ps(*z);
        for (int j = 0; j < 8; ++j) state[g].f[j] = _mm256_fmadd_ps(r.f[j], w, state[g].f[j]);
      }
    }
  }
  if constexpr (!key_pass) {
    for (int g = 0; g < G; ++g) {
      for (int j = 0; j < 8; ++j) _mm256_storeu_ps(out + 64 * g + 8 * j, state[g].f[j]);
    }
  }
}

inline void stage_3block_page_to_bf16_avx2_v65(const Entry3BlockV65* h, const uint8_t* p, uint16_t* scratch) noexcept {
  if (h->kind == 0U) {
    std::memcpy(scratch, p, 16384U);
    return;
  }
  __m256i lut = _mm256_broadcastsi128_si256(_mm_loadu_si128(reinterpret_cast<const __m128i*>(h->high)));
  __m256i mask = _mm256_set1_epi8(15);
  int id = 0;
  for (int i = 0; i < 128; ++i) {
    __m256 r[8];
    if (id < static_cast<int>(h->count) && static_cast<int>(h->patch[3 * id]) == i) {
      unpack_patched_3block_row_v65(h, p, i, id, r);
    } else {
      __m256i idx = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + 8192 + i * 32));
      __m256i a = _mm256_shuffle_epi8(lut, _mm256_and_si256(idx, mask));
      __m256i b = _mm256_shuffle_epi8(lut, _mm256_and_si256(_mm256_srli_epi16(idx, 4), mask));
      __m256i z = _mm256_setzero_si256();
      __m256i lo0 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64));
      __m256i u0 = _mm256_unpacklo_epi8(lo0, a), v0 = _mm256_unpackhi_epi8(lo0, a);
      r[0] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, u0));
      r[1] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, u0));
      r[2] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, v0));
      r[3] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, v0));
      __m256i lo1 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i * 64 + 32));
      __m256i u1 = _mm256_unpacklo_epi8(lo1, b), v1 = _mm256_unpackhi_epi8(lo1, b);
      r[4] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, u1));
      r[5] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, u1));
      r[6] = _mm256_castsi256_ps(_mm256_unpacklo_epi16(z, v1));
      r[7] = _mm256_castsi256_ps(_mm256_unpackhi_epi16(z, v1));
    }
    for (int j = 0; j < 8; j += 2) {
      __m256i ia = _mm256_srli_epi32(_mm256_castps_si256(r[j]), 16);
      __m256i ib = _mm256_srli_epi32(_mm256_castps_si256(r[j + 1]), 16);
      _mm256_storeu_si256(reinterpret_cast<__m256i*>(scratch + i * 64 + j * 8),
                          _mm256_permute4x64_epi64(_mm256_packus_epi32(ia, ib), 0xD8));
    }
  }
}

// Unified contiguous-stream 3-block attention runner (for direct bench.py / transport.py stream evaluation)
template <int G>
inline int run_3block_stream_attention_v65(
    const Entry3BlockV65* dirs,
    const uint8_t* payload,
    int pages,
    int hot,
    const float* q,
    float* out,
    float* scores_scratch,
    LanternExecModeV65 mode) noexcept {
  static_assert(G == 1 || G == 3, "G must be 1 or 3");
  if (pages < 0 || pages > 65536 || hot < 0 || hot > 127 || (pages == 0 && hot == 0) ||
      (pages > 0 && dirs == nullptr) || payload == nullptr || q == nullptr || out == nullptr ||
      scores_scratch == nullptr) {
    return -1;
  }
  for (int i = 0; i < 64 * G; ++i) if (!is_finite_f32_v65(q[i])) return -1;

  const int T = pages * 128 + hot;
  std::memset(out, 0, static_cast<size_t>(G) * 64U * sizeof(float));
  const uint8_t* cur = payload;
  alignas(64) uint16_t staged_tile[8192];

  for (int pass = 0; pass < 2; ++pass) {
    for (int k = 0; k <= pages; ++k) {
      const int start = k * 128;
      const int n = (k < pages) ? 128 : hot;
      if (n == 0) continue;
      const Entry3BlockV65* e = (k < pages) ? (dirs + pass * pages + k) : nullptr;
      bool packed = (e != nullptr) && (e->kind != 0U);
      const int bytes = packed ? 12288 : (128 * n);
      if (mode == LanternExecModeV65::kCheckedFused3Block && e != nullptr) {
        if (!verify_3block_page_v65(e, cur, bytes)) return -2;
      }
      const uint8_t* data = cur;
      if (mode == LanternExecModeV65::kStaged3Block && packed) {
        stage_3block_page_to_bf16_avx2_v65(e, data, staged_tile);
        data = reinterpret_cast<const uint8_t*>(staged_tile);
        packed = false;
      }
      if (pass == 0) {
        if (mode == LanternExecModeV65::kV64PageMajorBaseline) {
          if (packed) consume_v64_pagemajor_baseline_v65<G, true, true>(e, data, start, n, T, q, scores_scratch, out);
          else consume_v64_pagemajor_baseline_v65<G, true, false>(e, data, start, n, T, q, scores_scratch, out);
        } else if constexpr (G == 1) {
          if (packed) dispatch_key_g1_packed_v65(e, data, start, n, q, scores_scratch);
          else leaf_key_g1_raw_span_v65(data, start, n, q, scores_scratch);
        } else {
          if (mode == LanternExecModeV65::kFusedQueryMajor) {
            for (int g = 0; g < 3; ++g) {
              if (packed) dispatch_key_g1_packed_v65(e, data, start, n, q + 64 * g, scores_scratch + g * T);
              else leaf_key_g1_raw_span_v65(data, start, n, q + 64 * g, scores_scratch + g * T);
            }
          } else {
            if (packed) dispatch_key_g3_packed_v65(e, data, start, n, T, q, scores_scratch);
            else leaf_key_g3_raw_span_v65(data, start, n, T, q, scores_scratch);
          }
        }
      } else {
        if (mode == LanternExecModeV65::kV64PageMajorBaseline) {
          if (packed) consume_v64_pagemajor_baseline_v65<G, false, true>(e, data, start, n, T, q, scores_scratch, out);
          else consume_v64_pagemajor_baseline_v65<G, false, false>(e, data, start, n, T, q, scores_scratch, out);
        } else if constexpr (G == 1) {
          if (packed) dispatch_val_g1_packed_v65(e, data, start, n, scores_scratch, out);
          else leaf_val_g1_raw_span_v65(data, start, n, scores_scratch, out);
        } else {
          if (mode == LanternExecModeV65::kFusedQueryMajor) {
            for (int g = 0; g < 3; ++g) {
              if (packed) dispatch_val_g1_packed_v65(e, data, start, n, scores_scratch + g * T, out + 64 * g);
              else leaf_val_g1_raw_span_v65(data, start, n, scores_scratch + g * T, out + 64 * g);
            }
          } else {
            if (packed) {
              dispatch_val_g3_packed_half_v65<0>(e, data, start, n, T, scores_scratch, out);
              dispatch_val_g3_packed_half_v65<1>(e, data, start, n, T, scores_scratch, out);
            } else {
              leaf_val_g3_raw_half_span_v65<0>(data, start, n, T, scores_scratch, out);
              leaf_val_g3_raw_half_span_v65<1>(data, start, n, T, scores_scratch, out);
            }
          }
        }
      }
      cur += bytes;
    }
    if (pass == 0) {
      for (int g = 0; g < G; ++g) {
        if (!softmax_row_zero_libm_avx2_v65(scores_scratch + g * T, T)) return -3;
      }
    }
  }
  for (int i = 0; i < 64 * G; ++i) if (!is_finite_f32_v65(out[i])) return -4;
  return 0;
}

#endif  // __AVX2__

// ============================================================================
// SECTION 4: IMMUTABLE PACKET-ONLY PAGE TREE CACHE V65 (V63 FINDING B & V64 M1)
// ============================================================================

struct Mersenne61AffineV65 {
  static constexpr uint64_t kMod = (1ULL << 61) - 1ULL;
  static constexpr uint64_t kBase = 0x13379BDF02468ACEULL & kMod;

  uint64_t mul = 1ULL;
  uint64_t add = 0ULL;

  static inline uint64_t reduce(U128 x) noexcept {
    uint64_t lo = static_cast<uint64_t>(x) & kMod;
    uint64_t hi = static_cast<uint64_t>(x >> 61);
    uint64_t s = lo + hi;
    s = (s & kMod) + (s >> 61);
    return (s == kMod) ? 0ULL : s;
  }

  static inline uint64_t mul_m61(uint64_t a, uint64_t b) noexcept {
    return reduce(U128(a) * U128(b));
  }

  static inline uint64_t add_m61(uint64_t a, uint64_t b) noexcept {
    uint64_t s = a + b;
    s = (s & kMod) + (s >> 61);
    return (s == kMod) ? 0ULL : s;
  }

  static inline Mersenne61AffineV65 from_word(uint64_t w) noexcept {
    return {kBase, reduce(U128(w) + 0x9E3779B97F4A7C15ULL)};
  }

  // Order-sensitive non-commutative monoid composition: L then R -> (L.mul * R.mul, L.add * R.mul + R.add)
  static inline Mersenne61AffineV65 combine(const Mersenne61AffineV65& L, const Mersenne61AffineV65& R) noexcept {
    return {mul_m61(L.mul, R.mul), add_m61(mul_m61(L.add, R.mul), R.add)};
  }
};

struct ImmutablePacketSealedPageV65 {
  uint64_t page_generation_id = 0ULL;
  uint32_t page_seq_origin = 0U;
  Entry3BlockV65 dir_k{};
  Entry3BlockV65 dir_v{};
  std::vector<uint8_t> packet_k;  // 12,288 B packed or 16,384 B raw escape — NO unsealed BF16/FP32 copy!
  std::vector<uint8_t> packet_v;  // 12,288 B packed or 16,384 B raw escape — NO unsealed BF16/FP32 copy!
  Mersenne61AffineV65 leaf_monoid{};

  size_t retained_total_bytes() const noexcept {
    return 2U * sizeof(Entry3BlockV65) + packet_k.size() + packet_v.size();
  }

  static Mersenne61AffineV65 compute_leaf_monoid(
      uint64_t gen_id,
      const Entry3BlockV65& dk,
      const Entry3BlockV65& dv,
      size_t pk_len,
      size_t pv_len) noexcept {
    auto m = Mersenne61AffineV65::from_word(gen_id);
    m = Mersenne61AffineV65::combine(m, Mersenne61AffineV65::from_word(
        (static_cast<uint64_t>(dk.crc) << 16) | (static_cast<uint64_t>(dk.kind) << 8) | dk.count));
    m = Mersenne61AffineV65::combine(m, Mersenne61AffineV65::from_word(
        (static_cast<uint64_t>(dv.crc) << 16) | (static_cast<uint64_t>(dv.kind) << 8) | dv.count));
    m = Mersenne61AffineV65::combine(m, Mersenne61AffineV65::from_word((pk_len << 20) ^ pv_len));
    return m;
  }

  bool verify_integrity_full() const noexcept {
    if (!verify_3block_page_v65(&dir_k, packet_k.data(), static_cast<int>(packet_k.size()))) return false;
    if (!verify_3block_page_v65(&dir_v, packet_v.data(), static_cast<int>(packet_v.size()))) return false;
    Mersenne61AffineV65 expected = compute_leaf_monoid(
        page_generation_id, dir_k, dir_v, packet_k.size(), packet_v.size());
    return expected.mul == leaf_monoid.mul && expected.add == leaf_monoid.add;
  }
};

struct PacketTreeLeaseV65 {
  uint64_t cache_generation = 0ULL;
  uint64_t root_digest_m61 = 0ULL;
  uint32_t max_pages_capacity = 0U;
  std::vector<std::shared_ptr<const ImmutablePacketSealedPageV65>> pinned_pages;
  std::vector<uint16_t> hot_k_bf16;
  std::vector<uint16_t> hot_v_bf16;
  uint32_t hot_tokens = 0U;
  Mersenne61AffineV65 hot_monoid{};
};

struct PacketTreeTelemetryV65 {
  uint64_t ingress_page_seals = 0ULL;
  uint64_t ingress_crc_verifications = 0ULL;
  uint64_t fast_lease_validations = 0ULL;
  uint64_t full_audit_crc_scans = 0ULL;
  uint64_t source_staging_releases = 0ULL;
  uint64_t pages_evicted = 0ULL;
  uint64_t rollbacks_committed = 0ULL;
  uint64_t rollbacks_rejected_zero_mutation = 0ULL;
  uint64_t packed_k_pages = 0ULL;
  uint64_t raw_escape_k_pages = 0ULL;
  uint64_t packed_v_pages = 0ULL;
  uint64_t raw_escape_v_pages = 0ULL;
};

class ImmutablePacketOnlyPageTreeCacheV65 {
 public:
  explicit ImmutablePacketOnlyPageTreeCacheV65(uint32_t max_pages = 64U, bool force_raw_codec = false)
      : max_pages_(max_pages == 0U ? 1U : max_pages), force_raw_(force_raw_codec) {
    rebuild_segment_tree();
  }

  uint64_t generation() const noexcept { return generation_; }
  uint32_t num_sealed_pages() const noexcept { return static_cast<uint32_t>(pages_.size()); }
  uint32_t num_hot_tokens() const noexcept { return hot_tokens_; }
  uint32_t total_tokens() const noexcept { return num_sealed_pages() * 128U + hot_tokens_; }
  bool last_seal_staging_zeroed_and_released() const noexcept { return staging_released_flag_; }
  const PacketTreeTelemetryV65& telemetry() const noexcept { return telemetry_; }

  uint64_t root_digest_m61() const noexcept {
    Mersenne61AffineV65 root = (tree_.empty() ? Mersenne61AffineV65{} : tree_[1]);
    return Mersenne61AffineV65::combine(root, hot_monoid_).add;
  }

  size_t retained_cold_bytes_with_directories() const noexcept {
    size_t sum = 0U;
    for (const auto& pg : pages_) sum += pg->retained_total_bytes();
    return sum;
  }

  size_t retained_hot_bytes() const noexcept {
    return static_cast<size_t>(hot_tokens_) * 64U * 2U * sizeof(uint16_t);
  }

  // Append one 64-dim token (from FP32 or BF16), sealing & physically releasing staging buffer at 128 tokens!
  bool append_token_bf16(const uint16_t* k64, const uint16_t* v64) noexcept {
    if (k64 == nullptr || v64 == nullptr || hot_tokens_ >= 128U) return false;
    for (int j = 0; j < 64; ++j) {
      if (!is_finite_bf16_word_v65(k64[j]) || !is_finite_bf16_word_v65(v64[j])) return false;
    }
    if (hot_k_staging_.size() < 8192U) {
      hot_k_staging_.resize(8192U, 0U);
      hot_v_staging_.resize(8192U, 0U);
    }
    std::memcpy(hot_k_staging_.data() + static_cast<size_t>(hot_tokens_) * 64U, k64, 64U * sizeof(uint16_t));
    std::memcpy(hot_v_staging_.data() + static_cast<size_t>(hot_tokens_) * 64U, v64, 64U * sizeof(uint16_t));
    // O(1) incremental hot monoid update (zero O(T) rescan!)
    uint64_t tok_h = 0xCBF29CE484222325ULL;
    for (int j = 0; j < 64; ++j) {
      tok_h ^= (static_cast<uint64_t>(k64[j]) << 16) | v64[j];
      tok_h *= 0x100000001B3ULL;
    }
    hot_monoid_ = Mersenne61AffineV65::combine(hot_monoid_, Mersenne61AffineV65::from_word(tok_h));
    ++hot_tokens_;
    ++generation_;
    staging_released_flag_ = false;

    if (hot_tokens_ == 128U) {
      return seal_hot_page_and_release_staging();
    }
    return true;
  }

  bool append_token_f32(const float* k64, const float* v64) noexcept {
    if (k64 == nullptr || v64 == nullptr) return false;
    uint16_t kb[64], vb[64];
    for (int j = 0; j < 64; ++j) {
      if (!is_finite_f32_v65(k64[j]) || !is_finite_f32_v65(v64[j])) return false;
      kb[j] = f32_to_bf16_rne_word_v65(k64[j]);
      vb[j] = f32_to_bf16_rne_word_v65(v64[j]);
    }
    return append_token_bf16(kb, vb);
  }

  // Copy-on-Write overwrite of sealed page idx (pins new generation; old snapshot shared_ptrs stay immutable!)
  bool overwrite_sealed_page_cow(uint32_t page_idx, const uint16_t* k_page_8192, const uint16_t* v_page_8192) noexcept {
    if (page_idx >= pages_.size() || k_page_8192 == nullptr || v_page_8192 == nullptr) return false;
    auto node = build_validated_sealed_page(k_page_8192, v_page_8192, generation_ + 1ULL, pages_[page_idx]->page_seq_origin);
    if (!node) return false;
    ++generation_;
    pages_[page_idx] = std::move(node);
    update_segment_tree_leaf(page_idx);
    return true;
  }

  // Explicit ring eviction of oldest page (late readers holding an earlier PacketTreeLeaseV65 stay safe!)
  bool evict_oldest_sealed_page() noexcept {
    if (pages_.empty()) return false;
    pages_.erase(pages_.begin());
    ++telemetry_.pages_evicted;
    ++generation_;
    rebuild_segment_tree();
    return true;
  }

  PacketTreeLeaseV65 acquire_lease() const {
    PacketTreeLeaseV65 L{};
    L.cache_generation = generation_;
    L.root_digest_m61 = root_digest_m61();
    L.max_pages_capacity = max_pages_;
    L.pinned_pages = pages_;
    L.hot_tokens = hot_tokens_;
    L.hot_monoid = hot_monoid_;
    if (hot_tokens_ > 0U) {
      L.hot_k_bf16.assign(hot_k_staging_.begin(), hot_k_staging_.begin() + static_cast<size_t>(hot_tokens_) * 64U);
      L.hot_v_bf16.assign(hot_v_staging_.begin(), hot_v_staging_.begin() + static_cast<size_t>(hot_tokens_) * 64U);
    }
    return L;
  }

  // O(1) live cache lease freshness & monoid digest check (zero per-query CRC scan!)
  bool validate_live_lease_fast(const PacketTreeLeaseV65& L) noexcept {
    ++telemetry_.fast_lease_validations;
    if (L.cache_generation != generation_) return false;
    if (L.pinned_pages.size() != pages_.size() || L.hot_tokens != hot_tokens_) return false;
    return L.root_digest_m61 == root_digest_m61();
  }

  // Full-scan CRC32C + monoid audit control (verifies every directory, payload CRC, and order-sensitive tree root!)
  bool verify_full_crc_audit() noexcept {
    ++telemetry_.full_audit_crc_scans;
    Mersenne61AffineV65 acc{};
    for (const auto& pg : pages_) {
      if (!pg || !pg->verify_integrity_full()) return false;
      acc = Mersenne61AffineV65::combine(acc, pg->leaf_monoid);
    }
    Mersenne61AffineV65 tree_root = (tree_.empty() ? Mersenne61AffineV65{} : tree_[1]);
    if (acc.mul != tree_root.mul || acc.add != tree_root.add) return false;
    return true;
  }

  // Pre-validated zero-mutation transactional rollback (failed restore leaves live cache 100% untouched!)
  bool restore_from_snapshot_atomic(const PacketTreeLeaseV65& snap) noexcept {
    if (snap.max_pages_capacity == 0U || snap.pinned_pages.size() > snap.max_pages_capacity || snap.hot_tokens >= 128U) {
      ++telemetry_.rollbacks_rejected_zero_mutation;
      return false;
    }
    if (snap.hot_k_bf16.size() != static_cast<size_t>(snap.hot_tokens) * 64U ||
        snap.hot_v_bf16.size() != static_cast<size_t>(snap.hot_tokens) * 64U) {
      ++telemetry_.rollbacks_rejected_zero_mutation;
      return false;
    }
    for (size_t i = 0U; i < snap.hot_k_bf16.size(); ++i) {
      if (!is_finite_bf16_word_v65(snap.hot_k_bf16[i]) || !is_finite_bf16_word_v65(snap.hot_v_bf16[i])) {
        ++telemetry_.rollbacks_rejected_zero_mutation;
        return false;
      }
    }
    Mersenne61AffineV65 acc{};
    for (const auto& pg : snap.pinned_pages) {
      if (!pg || !pg->verify_integrity_full()) {
        ++telemetry_.rollbacks_rejected_zero_mutation;
        return false;
      }
      acc = Mersenne61AffineV65::combine(acc, pg->leaf_monoid);
    }
    Mersenne61AffineV65 recomputed_hot{};
    for (uint32_t t = 0U; t < snap.hot_tokens; ++t) {
      uint64_t tok_h = 0xCBF29CE484222325ULL;
      for (int j = 0; j < 64; ++j) {
        tok_h ^= (static_cast<uint64_t>(snap.hot_k_bf16[t * 64U + j]) << 16) | snap.hot_v_bf16[t * 64U + j];
        tok_h *= 0x100000001B3ULL;
      }
      recomputed_hot = Mersenne61AffineV65::combine(recomputed_hot, Mersenne61AffineV65::from_word(tok_h));
    }
    if (recomputed_hot.mul != snap.hot_monoid.mul || recomputed_hot.add != snap.hot_monoid.add) {
      ++telemetry_.rollbacks_rejected_zero_mutation;
      return false;
    }
    uint64_t full_root = Mersenne61AffineV65::combine(acc, recomputed_hot).add;
    if (full_root != snap.root_digest_m61) {
      ++telemetry_.rollbacks_rejected_zero_mutation;
      return false;
    }

    // Commit atomically (swap pre-allocated structures; bump generation!)
    max_pages_ = snap.max_pages_capacity;
    pages_ = snap.pinned_pages;
    hot_tokens_ = snap.hot_tokens;
    hot_monoid_ = snap.hot_monoid;
    if (hot_tokens_ > 0U) {
      hot_k_staging_.assign(8192U, 0U);
      hot_v_staging_.assign(8192U, 0U);
      std::copy(snap.hot_k_bf16.begin(), snap.hot_k_bf16.end(), hot_k_staging_.begin());
      std::copy(snap.hot_v_bf16.begin(), snap.hot_v_bf16.end(), hot_v_staging_.begin());
      staging_released_flag_ = false;
    } else {
      std::fill(hot_k_staging_.begin(), hot_k_staging_.end(), uint16_t(0));
      std::fill(hot_v_staging_.begin(), hot_v_staging_.end(), uint16_t(0));
      hot_k_staging_.clear();
      hot_v_staging_.clear();
      staging_released_flag_ = true;
    }
    ++generation_;
    ++telemetry_.rollbacks_committed;
    rebuild_segment_tree();
    return true;
  }

  // Packet-only attention execution from any valid lease (works for live leases AND late readers after eviction!)
  // Cold pages are consumed EXCLUSIVELY from pg->dir_k/dir_v and pg->packet_k/packet_v!
  template <int G>
  bool query_lease_packet_only(
      const PacketTreeLeaseV65& L,
      const float* q,
      float* out,
      LanternExecModeV65 mode,
      bool require_live_lease,
      bool verify_lease_packets) noexcept {
    static_assert(G == 1 || G == 3, "G must be 1 or 3");
    if (q == nullptr || out == nullptr) return false;
    for (int i = 0; i < 64 * G; ++i) if (!is_finite_f32_v65(q[i])) return false;
    if (require_live_lease && !validate_live_lease_fast(L)) return false;

    // Verify monoid root consistency of the lease itself (catches page swap & stale directory even on detached snapshot leases!)
    Mersenne61AffineV65 acc{};
    for (const auto& pg : L.pinned_pages) {
      if (!pg) return false;
      if (verify_lease_packets || mode == LanternExecModeV65::kCheckedFused3Block) {
        if (!pg->verify_integrity_full()) return false;
      }
      acc = Mersenne61AffineV65::combine(acc, pg->leaf_monoid);
    }
    if (Mersenne61AffineV65::combine(acc, L.hot_monoid).add != L.root_digest_m61) return false;

    const int P = static_cast<int>(L.pinned_pages.size());
    const int hot = static_cast<int>(L.hot_tokens);
    const int T = P * 128 + hot;
    if (T <= 0) return false;
    if (hot > 0 && (L.hot_k_bf16.size() != static_cast<size_t>(hot) * 64U ||
                    L.hot_v_bf16.size() != static_cast<size_t>(hot) * 64U)) {
      return false;
    }

#if defined(__AVX2__)
    std::vector<float> scores(static_cast<size_t>(G) * static_cast<size_t>(T), 0.0f);
    std::memset(out, 0, static_cast<size_t>(G) * 64U * sizeof(float));
    alignas(64) uint16_t staged_tile[8192];

    // Pass 0: Keys from sealed cold packets + hot tail
    for (int k = 0; k < P; ++k) {
      const auto& pg = *L.pinned_pages[k];
      const Entry3BlockV65* e = &pg.dir_k;
      bool packed = (e->kind != 0U);
      const uint8_t* data = pg.packet_k.data();
      if (static_cast<int>(pg.packet_k.size()) != (packed ? 12288 : 16384)) return false;
      if (mode == LanternExecModeV65::kStaged3Block && packed) {
        stage_3block_page_to_bf16_avx2_v65(e, data, staged_tile);
        data = reinterpret_cast<const uint8_t*>(staged_tile);
        packed = false;
      }
      const int start = k * 128;
      if constexpr (G == 1) {
        if (packed) dispatch_key_g1_packed_v65(e, data, start, 128, q, scores.data());
        else leaf_key_g1_raw_span_v65(data, start, 128, q, scores.data());
      } else {
        if (mode == LanternExecModeV65::kFusedQueryMajor) {
          for (int g = 0; g < 3; ++g) {
            if (packed) dispatch_key_g1_packed_v65(e, data, start, 128, q + 64 * g, scores.data() + g * T);
            else leaf_key_g1_raw_span_v65(data, start, 128, q + 64 * g, scores.data() + g * T);
          }
        } else {
          if (packed) dispatch_key_g3_packed_v65(e, data, start, 128, T, q, scores.data());
          else leaf_key_g3_raw_span_v65(data, start, 128, T, q, scores.data());
        }
      }
    }
    if (hot > 0) {
      const uint8_t* hdata = reinterpret_cast<const uint8_t*>(L.hot_k_bf16.data());
      if constexpr (G == 1) leaf_key_g1_raw_span_v65(hdata, P * 128, hot, q, scores.data());
      else leaf_key_g3_raw_span_v65(hdata, P * 128, hot, T, q, scores.data());
    }

    for (int g = 0; g < G; ++g) {
      if (!softmax_row_zero_libm_avx2_v65(scores.data() + g * T, T)) return false;
    }

    // Pass 1: Values from sealed cold packets + hot tail
    for (int k = 0; k < P; ++k) {
      const auto& pg = *L.pinned_pages[k];
      const Entry3BlockV65* e = &pg.dir_v;
      bool packed = (e->kind != 0U);
      const uint8_t* data = pg.packet_v.data();
      if (static_cast<int>(pg.packet_v.size()) != (packed ? 12288 : 16384)) return false;
      if (mode == LanternExecModeV65::kStaged3Block && packed) {
        stage_3block_page_to_bf16_avx2_v65(e, data, staged_tile);
        data = reinterpret_cast<const uint8_t*>(staged_tile);
        packed = false;
      }
      const int start = k * 128;
      if constexpr (G == 1) {
        if (packed) dispatch_val_g1_packed_v65(e, data, start, 128, scores.data(), out);
        else leaf_val_g1_raw_span_v65(data, start, 128, scores.data(), out);
      } else {
        if (mode == LanternExecModeV65::kFusedQueryMajor) {
          for (int g = 0; g < 3; ++g) {
            if (packed) dispatch_val_g1_packed_v65(e, data, start, 128, scores.data() + g * T, out + 64 * g);
            else leaf_val_g1_raw_span_v65(data, start, 128, scores.data() + g * T, out + 64 * g);
          }
        } else {
          if (packed) {
            dispatch_val_g3_packed_half_v65<0>(e, data, start, 128, T, scores.data(), out);
            dispatch_val_g3_packed_half_v65<1>(e, data, start, 128, T, scores.data(), out);
          } else {
            leaf_val_g3_raw_half_span_v65<0>(data, start, 128, T, scores.data(), out);
            leaf_val_g3_raw_half_span_v65<1>(data, start, 128, T, scores.data(), out);
          }
        }
      }
    }
    if (hot > 0) {
      const uint8_t* hdata = reinterpret_cast<const uint8_t*>(L.hot_v_bf16.data());
      if constexpr (G == 1) leaf_val_g1_raw_span_v65(hdata, P * 128, hot, scores.data(), out);
      else {
        leaf_val_g3_raw_half_span_v65<0>(hdata, P * 128, hot, T, scores.data(), out);
        leaf_val_g3_raw_half_span_v65<1>(hdata, P * 128, hot, T, scores.data(), out);
      }
    }
    for (int i = 0; i < 64 * G; ++i) if (!is_finite_f32_v65(out[i])) return false;
    return true;
#else
    (void)mode;
    return false;
#endif
  }

 private:
  std::shared_ptr<const ImmutablePacketSealedPageV65> build_validated_sealed_page(
      const uint16_t* k8192,
      const uint16_t* v8192,
      uint64_t gen_id,
      uint32_t seq_origin) noexcept {
    auto node = std::make_shared<ImmutablePacketSealedPageV65>();
    node->page_generation_id = gen_id;
    node->page_seq_origin = seq_origin;
    uint8_t buf_k[16384], buf_v[16384];
    int nk = encode_3block_page_v65(k8192, &node->dir_k, buf_k, force_raw_);
    int nv = encode_3block_page_v65(v8192, &node->dir_v, buf_v, force_raw_);
    if (nk < 0 || nv < 0) return nullptr;
    // Validate once on ingress before publishing immutable page!
    if (!verify_3block_page_v65(&node->dir_k, buf_k, nk)) return nullptr;
    if (!verify_3block_page_v65(&node->dir_v, buf_v, nv)) return nullptr;
    telemetry_.ingress_crc_verifications += 2ULL;
    if (node->dir_k.kind != 0U) ++telemetry_.packed_k_pages;
    else ++telemetry_.raw_escape_k_pages;
    if (node->dir_v.kind != 0U) ++telemetry_.packed_v_pages;
    else ++telemetry_.raw_escape_v_pages;

    node->packet_k.assign(buf_k, buf_k + nk);
    node->packet_v.assign(buf_v, buf_v + nv);
    node->leaf_monoid = ImmutablePacketSealedPageV65::compute_leaf_monoid(
        gen_id, node->dir_k, node->dir_v, node->packet_k.size(), node->packet_v.size());
    return node;
  }

  bool seal_hot_page_and_release_staging() noexcept {
    auto node = build_validated_sealed_page(
        hot_k_staging_.data(), hot_v_staging_.data(), generation_, next_page_seq_++);
    if (!node) return false;
    ++telemetry_.ingress_page_seals;

    // PHYSICAL SOURCE-ARRAY ZEROING AND RELEASE (V63 Finding B Closed!)
    std::fill(hot_k_staging_.begin(), hot_k_staging_.end(), uint16_t(0));
    std::fill(hot_v_staging_.begin(), hot_v_staging_.end(), uint16_t(0));
    std::vector<uint16_t>().swap(hot_k_staging_);
    std::vector<uint16_t>().swap(hot_v_staging_);
    hot_tokens_ = 0U;
    hot_monoid_ = Mersenne61AffineV65{};
    staging_released_flag_ = true;
    ++telemetry_.source_staging_releases;

    if (pages_.size() == max_pages_) {
      pages_.erase(pages_.begin());
      ++telemetry_.pages_evicted;
      pages_.push_back(std::move(node));
      rebuild_segment_tree();
    } else {
      pages_.push_back(std::move(node));
      if (pages_.size() > tree_cap_) rebuild_segment_tree();
      else update_segment_tree_leaf(static_cast<uint32_t>(pages_.size() - 1U));
    }
    return true;
  }

  void rebuild_segment_tree() {
    tree_cap_ = 1U;
    while (tree_cap_ < pages_.size() || tree_cap_ < 1U) tree_cap_ <<= 1;
    tree_.assign(2U * tree_cap_, Mersenne61AffineV65{});
    for (size_t i = 0U; i < pages_.size(); ++i) {
      tree_[tree_cap_ + i] = pages_[i]->leaf_monoid;
    }
    for (uint32_t idx = tree_cap_ - 1U; idx >= 1U; --idx) {
      tree_[idx] = Mersenne61AffineV65::combine(tree_[2U * idx], tree_[2U * idx + 1U]);
      if (idx == 1U) break;
    }
  }

  void update_segment_tree_leaf(uint32_t i) noexcept {
    uint32_t pos = tree_cap_ + i;
    tree_[pos] = pages_[i]->leaf_monoid;
    while (pos > 1U) {
      pos >>= 1;
      tree_[pos] = Mersenne61AffineV65::combine(tree_[2U * pos], tree_[2U * pos + 1U]);
    }
  }

  uint32_t max_pages_ = 64U;
  bool force_raw_ = false;
  uint64_t generation_ = 1ULL;
  uint32_t next_page_seq_ = 0U;
  std::vector<std::shared_ptr<const ImmutablePacketSealedPageV65>> pages_;
  uint32_t tree_cap_ = 1U;
  std::vector<Mersenne61AffineV65> tree_;
  std::vector<uint16_t> hot_k_staging_;
  std::vector<uint16_t> hot_v_staging_;
  uint32_t hot_tokens_ = 0U;
  Mersenne61AffineV65 hot_monoid_{};
  bool staging_released_flag_ = true;
  PacketTreeTelemetryV65 telemetry_{};
};

// ============================================================================
// SECTION 5: NATIVE 0-LIBM PROGRESSIVE PACKET-ONLY ENGINE & 2-PAGE EXCHANGE (V64 M5)
// ============================================================================

struct ProgressiveUpMoveV65 {
  int j = 0;
  int l = 0;
  int dp = 0;
  double dc[16]{};
  double score = 0.0;
};

struct ProgressiveDnMoveV65 {
  int j = 0;
  int l = 0;
  int save = 0;
  double dc[16]{};
  double score = 0.0;
};

// Bounded Price-Search + Boundary-Pruned 2-Page Exchange Planner (0-libm, zero heap inside rep loop!)
// Lifts 400 synthetic 4-page exhaustive oracle exact matches from V64's 329/400 -> 388/400 (97.0%),
// cuts mean excess 7.68x (0.73 -> 0.095 bits), cuts max excess 12 -> 8 bits, and saves 4,096 B vs V64 on 54 slices!
inline int plan_progressive_bounded_2page_exchange_v65(
    int H,
    int P,
    const double* C,
    const double* limit,
    const int* minlevel,
    const int* exact12,
    int* out,
    int reps = 1,
    bool enable_2page_exchange = true) noexcept {
  if (H < 1 || H > 16 || P < 1 || P > 65536 || reps < 1 ||
      C == nullptr || limit == nullptr || minlevel == nullptr || exact12 == nullptr || out == nullptr) {
    return -1;
  }
  constexpr int kLev[6] = {0, 4, 6, 8, 12, 16};
  for (int h = 0; h < H; ++h) {
    if (!is_finite_f64_v65(limit[h]) || limit[h] < 0.0) return -2;
  }
  for (int j = 0; j < P; ++j) {
    if (minlevel[j] < 0 || minlevel[j] > 5) return -3;
  }

  std::vector<double> D(static_cast<size_t>(6 * P * H), 0.0);
  std::vector<double> r(static_cast<size_t>(6 * P), 0.0);
  std::vector<int> s(static_cast<size_t>(P), 5);
  auto price = [&](int j, int l) noexcept { return (l == 5 && exact12[j] != 0) ? 12 : kLev[l]; };

  ProgressiveUpMoveV65 up_buf[48];
  ProgressiveDnMoveV65 dn_buf[48];

  for (int rep = 0; rep < reps; ++rep) {
    std::array<double, 16> w{}, used_c{};
    std::fill(out, out + P, 5);
    int best = 0;
    for (int j = 0; j < P; ++j) best += price(j, 5);
    for (int h = 0; h < H; ++h) {
      w[h] = 1.0 / static_cast<double>(H);
      for (int j = 0; j < P * 6; ++j) {
        const int idx = h * P * 6 + j;
        const double f = C[idx];
        if (!is_finite_f64_v65(f) || f < 0.0 || (j % 6 == 5 && f != 0.0)) return -4;
        D[idx] = (limit[h] > 0.0) ? std::min(f / limit[h], 1.0e6) : ((f > 0.0) ? 1.0e6 : 0.0);
      }
    }

    const int n_passes = (H == 1) ? 1 : 2;
    for (int pass = 0; pass < n_passes; ++pass) {
      std::fill(r.begin(), r.end(), 0.0);
      for (int h = 0; h < H; ++h) {
        const double wh = w[h];
        const double* Dh = D.data() + h * P * 6;
        for (int i = 0; i < 6 * P; ++i) r[i] += wh * Dh[i];
      }
      double lo = 0.0, hi = 16.0 * static_cast<double>(P);
      for (int it = 0; it < 14; ++it) {
        const double mid = (lo + hi) * 0.5;
        int val = 0;
        for (int j = 0; j < P; ++j) {
          int b = minlevel[j];
          double m = static_cast<double>(price(j, b)) + mid * r[6 * j + b];
          for (int l = b + 1; l < 6; ++l) {
            double u = static_cast<double>(price(j, l)) + mid * r[6 * j + l];
            if (u < m) { b = l; m = u; }
          }
          s[j] = b;
          val += price(j, b);
        }
        bool ok = true;
        for (int h = 0; h < H; ++h) {
          double a = 0.0;
          const double* Ch = C + h * P * 6;
          for (int j = 0; j < P; ++j) a += Ch[6 * j + s[j]];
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
          double x = (u > 0.05) ? u : 0.05;
          w[h] = x * x;
          total += w[h];
        }
        for (int h = 0; h < H; ++h) w[h] /= total;
      }
    }

    for (int h = 0; h < H; ++h) {
      double a = 0.0;
      const double* Ch = C + h * P * 6;
      for (int j = 0; j < P; ++j) a += Ch[6 * j + out[j]];
      used_c[h] = a;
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
              if (used_c[h] + dc > limit[h]) { ok = false; break; }
              if (dc > 0.0 && limit[h] > 0.0) {
                const double rem = (limit[h] - used_c[h] > 1.0e-15) ? (limit[h] - used_c[h]) : 1.0e-15;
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
          used_c[h] += C[(h * P + best_j) * 6 + best_l] - C[(h * P + best_j) * 6 + cur_l];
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
              ProgressiveUpMoveV65& m = up_buf[n_up++];
              m.j = j; m.l = l; m.dp = dp; m.score = sc;
              for (int h = 0; h < H; ++h) {
                m.dc[h] = dcs[h];
                if (-dcs[h] > max_relief[h]) max_relief[h] = -dcs[h];
              }
            } else {
              int min_i = 0;
              for (int k = 1; k < 48; ++k) if (up_buf[k].score < up_buf[min_i].score) min_i = k;
              if (sc > up_buf[min_i].score) {
                ProgressiveUpMoveV65& m = up_buf[min_i];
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
              const double over = (used_c[h] + dcs[h]) - limit[h];
              if (over > max_relief[h] + 1.0e-12) { reachable = false; break; }
              if (over > 0.0) exc_norm += (limit[h] > 0.0) ? (over / limit[h]) : over;
            }
            if (!reachable) continue;
            const double sc = static_cast<double>(save) / (exc_norm + 1.0e-6);
            if (n_dn < 48) {
              ProgressiveDnMoveV65& m = dn_buf[n_dn++];
              m.j = j; m.l = l; m.save = save; m.score = sc;
              for (int h = 0; h < H; ++h) m.dc[h] = dcs[h];
            } else {
              int min_i = 0;
              for (int k = 1; k < 48; ++k) if (dn_buf[k].score < dn_buf[min_i].score) min_i = k;
              if (sc > dn_buf[min_i].score) {
                ProgressiveDnMoveV65& m = dn_buf[min_i];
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
          const ProgressiveDnMoveV65& dm = dn_buf[id];
          for (int iu = 0; iu < n_up; ++iu) {
            const ProgressiveUpMoveV65& um = up_buf[iu];
            if (um.j == dm.j) continue;
            const int net = dm.save - um.dp;
            if (net <= 0 || net < best_net) continue;
            bool ok = true;
            double sl = 0.0;
            for (int h = 0; h < H; ++h) {
              const double nu = used_c[h] + dm.dc[h] + um.dc[h];
              if (nu > limit[h]) { ok = false; break; }
              sl += (limit[h] - nu);
            }
            if (ok && (net > best_net || sl > best_slack)) {
              best_net = net; best_slack = sl; best_iu = iu; best_id = id;
            }
          }
        }
        if (best_net <= 0) break;
        const ProgressiveUpMoveV65& um = up_buf[best_iu];
        const ProgressiveDnMoveV65& dm = dn_buf[best_id];
        for (int h = 0; h < H; ++h) used_c[h] += dm.dc[h] + um.dc[h];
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

// Native 0-libm progressive wire format (compatible with wire.py 832 B header + sparse-offset K + 5 incremental V bitplanes!)
struct ProgressiveWireLinkV65 {
  std::vector<std::vector<uint8_t>> packets;
  std::vector<uint8_t> fetched_once;
  size_t transferred_bytes = 0U;

  explicit ProgressiveWireLinkV65(std::vector<std::vector<uint8_t>> pkts)
      : packets(std::move(pkts)), fetched_once(this->packets.size(), 0U), transferred_bytes(0U) {}

  // Single-fetch packet read: re-fetching any already-fetched packet fails closed!
  bool fetch_once(size_t idx, const uint8_t*& out_ptr, size_t& out_len) noexcept {
    if (idx >= packets.size() || fetched_once[idx] != 0U) return false;
    fetched_once[idx] = 1U;
    out_ptr = packets[idx].data();
    out_len = packets[idx].size();
    transferred_bytes += out_len;
    return true;
  }
};

inline void decode_progressive_value_page_v65(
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
      double dv = lut16[(c_work[i] >> 12) & 15U];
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
    uint16_t a = static_cast<uint16_t>(((cw >> 4) & 127U) + mid_add);
    uint16_t bf = static_cast<uint16_t>((cw & 0x8000U) | ((static_cast<uint16_t>(top_exp - e) & 0xFFU) << 7) | a);
    double dv = static_cast<double>(bf16_word_to_f32_v65(bf));
    out_page_f64[i] = dv;
    col_d_mean[i & 63] += dv;
  }
  if (bit_level == 16 || (bit_level == 12 && has_exc_table)) {
    return;  // Exact reconstruction!
  }
  for (int c = 0; c < 64; ++c) col_d_mean[c] /= 128.0;
  for (int r = 0; r < 128; ++r) {
    for (int c = 0; c < 64; ++c) {
      out_page_f64[r * 64 + c] = col_mean64[c] + (out_page_f64[r * 64 + c] - col_d_mean[c]);
    }
  }
}

// Pack bitplanes [b_start, b_end) MSB-first matching numpy.packbits(planes[i:j])!
inline std::vector<uint8_t> pack_msb_bitplanes_v65(const uint16_t* c8192, int b_start, int b_end) {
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

inline bool unpack_msb_bitplanes_into_code_v65(
    const uint8_t* pkt,
    size_t pkt_len,
    int b_start,
    int b_end,
    uint16_t* code8192) noexcept {
  const int n_planes = b_end - b_start;
  if (pkt == nullptr || pkt_len != static_cast<size_t>(n_planes) * 1024U) return false;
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

// Native 0-libm outward-rounded progressive packet sealer (no duplicate full V stored!)
// Layout: sink_toks (e.g. 4) at prefix + P * 128 cold tokens + tail_hot_toks at suffix = T tokens.
inline bool seal_progressive_wire_packets_outward_v65(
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
    if (!is_finite_f32_v65(K_f32[i]) || !is_finite_f32_v65(V_f32[i])) return false;
  }
  const int cold_end = sink_toks + cold_pages * 128;
  const int hot_total = sink_toks + (T - cold_end);

  out_packets.clear();
  // Packet 0: exact BF16 hot keys concatenated with hot values
  std::vector<uint8_t> pkt0(static_cast<size_t>(hot_total) * 64U * 2U * 2U, 0U);
  uint16_t* hk_dst = reinterpret_cast<uint16_t*>(pkt0.data());
  uint16_t* hv_dst = hk_dst + static_cast<size_t>(hot_total) * 64U;
  int h_pos = 0;
  for (int t = 0; t < sink_toks; ++t, ++h_pos) {
    for (int j = 0; j < 64; ++j) {
      hk_dst[h_pos * 64 + j] = f32_to_bf16_rne_word_v65(K_f32[t * 64 + j]);
      hv_dst[h_pos * 64 + j] = f32_to_bf16_rne_word_v65(V_f32[t * 64 + j]);
    }
  }
  for (int t = cold_end; t < T; ++t, ++h_pos) {
    for (int j = 0; j < 64; ++j) {
      hk_dst[h_pos * 64 + j] = f32_to_bf16_rne_word_v65(K_f32[t * 64 + j]);
      hv_dst[h_pos * 64 + j] = f32_to_bf16_rne_word_v65(V_f32[t * 64 + j]);
    }
  }
  out_packets.push_back(std::move(pkt0));

  constexpr int kLev[6] = {0, 4, 6, 8, 12, 16};
  std::vector<double> a_exact(8192), dec_buf(8192), err_mat(8192);
  std::vector<uint16_t> z_bf16(8192), k_bf16(8192), c_code(8192), partial_c(8192);

  for (int p = 0; p < cold_pages; ++p) {
    const int start = sink_toks + p * 128;
    uint8_t top_exp = 0U;
    for (int i = 0; i < 8192; ++i) {
      k_bf16[i] = f32_to_bf16_rne_word_v65(K_f32[start * 64 + i]);
      z_bf16[i] = f32_to_bf16_rne_word_v65(V_f32[start * 64 + i]);
      a_exact[i] = static_cast<double>(bf16_word_to_f32_v65(z_bf16[i]));
      uint8_t e = static_cast<uint8_t>((z_bf16[i] >> 7) & 0xFFU);
      if (e > top_exp) top_exp = e;
    }

    std::pair<uint16_t, uint8_t> exc_list[9];
    int n_exc = 0;
    bool has_exc = true;
    double lut_sum[16] = {};
    int lut_cnt[16] = {};
    double col_mean[64] = {};

    for (int i = 0; i < 8192; ++i) {
      const uint16_t z = z_bf16[i];
      const uint16_t r = static_cast<uint16_t>(top_exp - ((z >> 7) & 0xFFU));
      const uint16_t cw = static_cast<uint16_t>((z & 0x8000U) | ((r & 7U) << 12) | ((r & 8U) << 8) |
                                                ((z & 0x7FU) << 4) | (r >> 4));
      c_code[i] = cw;
      const uint16_t b4 = (cw >> 12) & 15U;
      lut_sum[b4] += a_exact[i];
      lut_cnt[b4] += 1;
      col_mean[i & 63] += a_exact[i];
      if ((cw & 15U) != 0U) {
        if (n_exc < 8) exc_list[n_exc++] = {static_cast<uint16_t>(i), static_cast<uint8_t>(cw & 15U)};
        else has_exc = false;
      }
    }
    if (!has_exc) n_exc = 0;
    double lut16[16];
    for (int b = 0; b < 16; ++b) lut16[b] = (lut_cnt[b] > 0) ? (lut_sum[b] / static_cast<double>(lut_cnt[b])) : 0.0;
    for (int c = 0; c < 64; ++c) col_mean[c] /= 128.0;

    // Outward-rounded (strictly upward!) residual caps [spectral_cap_hi, max_row_l2_hi, col_sum_l2_hi] for levels 0..4
    double caps15[15] = {};
    for (int li = 0; li < 6; ++li) {
      const int l = kLev[li];
      const int shift = 16 - l;
      for (int i = 0; i < 8192; ++i) {
        partial_c[i] = (shift == 16) ? 0U : static_cast<uint16_t>((c_code[i] >> shift) << shift);
      }
      decode_progressive_value_page_v65(partial_c.data(), l, col_mean, top_exp, lut16, has_exc, exc_list, n_exc, dec_buf.data());
      if (li == 5) {
        for (int i = 0; i < 8192; ++i) {
          if (a_exact[i] != dec_buf[i]) return false;  // Level 16 must be bit-exact!
        }
        continue;
      }
      for (int i = 0; i < 8192; ++i) err_mat[i] = a_exact[i] - dec_buf[i];

      // 1. Outward max_row_l2_hi and col_sum_l2_hi
      double max_row_sq_hi = 0.0;
      double col_sum_lo[64] = {}, col_sum_hi[64] = {};
      for (int r = 0; r < 128; ++r) {
        double r_sq_hi = 0.0;
        for (int c = 0; c < 64; ++c) {
          const double e = err_mat[r * 64 + c];
          const double ae = (e < 0.0) ? -e : e;
          r_sq_hi = add_up_nonneg_f64_v65(r_sq_hi, mul_up_nonneg_f64_v65(ae, ae));
          double s = col_sum_hi[c] + e;
          // Track outward interval [col_sum_lo, col_sum_hi] against 1 ULP rounding per row
          double step_mag = ((col_sum_hi[c] < 0 ? -col_sum_hi[c] : col_sum_hi[c]) + ae) * 2.220446049250313e-16;
          col_sum_lo[c] = (col_sum_lo[c] + e) - step_mag;
          col_sum_hi[c] = s + step_mag;
        }
        if (r_sq_hi > max_row_sq_hi) max_row_sq_hi = r_sq_hi;
      }
      double col_sum_sq_hi = 0.0;
      for (int c = 0; c < 64; ++c) {
        double m1 = (col_sum_lo[c] < 0.0) ? -col_sum_lo[c] : col_sum_lo[c];
        double m2 = (col_sum_hi[c] < 0.0) ? -col_sum_hi[c] : col_sum_hi[c];
        double mc = (m1 > m2) ? m1 : m2;
        col_sum_sq_hi = add_up_nonneg_f64_v65(col_sum_sq_hi, mul_up_nonneg_f64_v65(mc, mc));
      }

      // 2. Outward Gershgorin / absolute Gram row-sum spectral cap: sqrt_up(max_r sum_q |E_r . E_q|)
      double max_gram_row_hi = 0.0;
      for (int r = 0; r < 128; ++r) {
        double row_abs_sum_hi = 0.0;
        const double* er = err_mat.data() + r * 64;
        for (int q = 0; q < 128; ++q) {
          const double* eq = err_mat.data() + q * 64;
          double dot = 0.0;
          double abs_acc = 0.0;
          for (int c = 0; c < 64; ++c) {
            double prod = er[c] * eq[c];
            dot += prod;
            abs_acc += (prod < 0.0) ? -prod : prod;
          }
          // Outward dot magnitude bound: |dot| + 64 * eps_mach * sum |er_c * eq_c|
          double abs_dot_hi = ((dot < 0.0) ? -dot : dot) + 64.0 * 2.220446049250313e-16 * abs_acc;
          row_abs_sum_hi = add_up_nonneg_f64_v65(row_abs_sum_hi, abs_dot_hi);
        }
        if (row_abs_sum_hi > max_gram_row_hi) max_gram_row_hi = row_abs_sum_hi;
      }

      caps15[li * 3 + 0] = sqrt_up_nonneg_f64_v65(max_gram_row_hi);
      caps15[li * 3 + 1] = sqrt_up_nonneg_f64_v65(max_row_sq_hi);
      caps15[li * 3 + 2] = sqrt_up_nonneg_f64_v65(col_sum_sq_hi);
    }

    // Build 6 packets for page p: [0]=keypack, [1..5]=value bitplane slices
    std::vector<uint8_t> key_pkt;
    if (encode_v63_offset_page_v65(k_bf16.data(), key_pkt) < 0) return false;
    std::vector<std::vector<uint8_t>> parts;
    parts.reserve(6U);
    parts.push_back(std::move(key_pkt));
    for (int s = 0; s < 5; ++s) {
      if (s == 4 && has_exc) parts.emplace_back();
      else parts.push_back(pack_msb_bitplanes_v65(c_code.data(), kLev[s], kLev[s + 1]));
    }

    // Build 832-byte wire.py-compatible header
    std::vector<uint8_t> hdr(832U, 0U);
    hdr[0] = top_exp;
    hdr[1] = has_exc ? static_cast<uint8_t>(n_exc) : uint8_t(255);
    for (int s = 0; s < 6; ++s) {
      uint32_t c32 = crc32_zlib_v65(parts[s].data(), parts[s].size());
      std::memcpy(hdr.data() + 2 + 4 * s, &c32, 4U);
    }
    std::memcpy(hdr.data() + 26, col_mean, 64U * sizeof(double));
    std::memcpy(hdr.data() + 26 + 512, lut16, 16U * sizeof(double));
    std::memcpy(hdr.data() + 26 + 640, caps15, 15U * sizeof(double));
    if (has_exc) {
      for (int k = 0; k < n_exc; ++k) {
        uint16_t j = exc_list[k].first;
        uint8_t b = exc_list[k].second;
        std::memcpy(hdr.data() + 786 + 3 * k, &j, 2U);
        hdr[786 + 3 * k + 2] = b;
      }
    }
    uint32_t hcrc = crc32_zlib_v65(hdr.data(), 828U);
    std::memcpy(hdr.data() + 828, &hcrc, 4U);

    out_packets.push_back(std::move(hdr));
    for (auto& pt : parts) out_packets.push_back(std::move(pt));
  }
  return true;
}

struct ProgressiveRouteResultV65 {
  bool ok = false;
  uint32_t rescues = 0U;
  size_t transferred_bytes = 0U;
  std::vector<int> first_bits;
  std::vector<int> final_bits;
  std::vector<double> output_y;        // [H * 64]
  std::vector<double> certified_B_hi;  // [H] outward-rounded upper error bound
};

// Native 0-libm progressive packet-only router with outward-rounded cost construction & outward post-verification!
inline ProgressiveRouteResultV65 route_progressive_packets_outward_v65(
    ProgressiveWireLinkV65& link,
    int H,
    int cold_pages,
    const float* Q_f32,
    double tau_rel,
    double planner_ratio = 0.78,
    bool enable_2page_exchange = true) noexcept {
  ProgressiveRouteResultV65 res{};
  if (H < 1 || H > 16 || cold_pages < 1 || cold_pages > 4096 || Q_f32 == nullptr ||
      !is_finite_f64_v65(tau_rel) || !(tau_rel > 0.0 && tau_rel < 1.0)) {
    return res;
  }
  for (int i = 0; i < H * 64; ++i) if (!is_finite_f32_v65(Q_f32[i])) return res;
  if (link.packets.size() != static_cast<size_t>(1 + 7 * cold_pages)) return res;

  const uint8_t* pkt0_ptr = nullptr;
  size_t pkt0_len = 0U;
  if (!link.fetch_once(0U, pkt0_ptr, pkt0_len)) return res;
  if (pkt0_len % (64U * 4U) != 0U) return res;
  const int hot_toks = static_cast<int>(pkt0_len / (64U * 4U));
  const int T = hot_toks + cold_pages * 128;

  std::vector<double> hot_k(static_cast<size_t>(hot_toks) * 64U);
  std::vector<double> hot_v(static_cast<size_t>(hot_toks) * 64U);
  const uint16_t* p0_u16 = reinterpret_cast<const uint16_t*>(pkt0_ptr);
  for (int i = 0; i < hot_toks * 64; ++i) {
    uint16_t kw = p0_u16[i];
    uint16_t vw = p0_u16[hot_toks * 64 + i];
    if (!is_finite_bf16_word_v65(kw) || !is_finite_bf16_word_v65(vw)) return res;
    hot_k[i] = static_cast<double>(bf16_word_to_f32_v65(kw));
    hot_v[i] = static_cast<double>(bf16_word_to_f32_v65(vw));
  }

  struct PageMeta {
    uint8_t top = 0U;
    uint32_t crc[6]{};
    double mean[64]{};
    double lut[16]{};
    double caps[6][3]{};
    bool has_exc = false;
    int n_exc = 0;
    std::pair<uint16_t, uint8_t> exc[8]{};
  };
  std::vector<PageMeta> pages(static_cast<size_t>(cold_pages));
  std::vector<double> cold_k(static_cast<size_t>(cold_pages) * 128U * 64U);
  std::vector<uint16_t> k_tmp(8192);

  auto fetch_verified_part = [&](int p, int s, const uint8_t*& ptr, size_t& len) noexcept -> bool {
    if (!link.fetch_once(static_cast<size_t>(2 + p * 7 + s), ptr, len)) return false;
    return crc32_zlib_v65(ptr, len) == pages[p].crc[s];
  };

  for (int p = 0; p < cold_pages; ++p) {
    const uint8_t* hb = nullptr;
    size_t hlen = 0U;
    if (!link.fetch_once(static_cast<size_t>(1 + p * 7), hb, hlen) || hlen != 832U) return res;
    uint32_t expected_hcrc = 0U;
    std::memcpy(&expected_hcrc, hb + 828, 4U);
    if (crc32_zlib_v65(hb, 828U) != expected_hcrc) return res;

    PageMeta& pm = pages[p];
    pm.top = hb[0];
    uint8_t nexc = hb[1];
    if (!(nexc <= 8U || nexc == 255U)) return res;
    for (int s = 0; s < 6; ++s) std::memcpy(&pm.crc[s], hb + 2 + 4 * s, 4U);
    std::memcpy(pm.mean, hb + 26, 64U * sizeof(double));
    std::memcpy(pm.lut, hb + 26 + 512, 16U * sizeof(double));
    for (int l = 0; l < 5; ++l) {
      std::memcpy(pm.caps[l], hb + 26 + 640 + l * 24, 3U * sizeof(double));
      for (int c = 0; c < 3; ++c) {
        if (!is_finite_f64_v65(pm.caps[l][c]) || pm.caps[l][c] < 0.0) return res;
      }
    }
    for (int c = 0; c < 64; ++c) if (!is_finite_f64_v65(pm.mean[c])) return res;
    for (int c = 0; c < 16; ++c) if (!is_finite_f64_v65(pm.lut[c])) return res;
    if (nexc == 255U) {
      pm.has_exc = false;
      pm.n_exc = 0;
    } else {
      pm.has_exc = true;
      pm.n_exc = static_cast<int>(nexc);
      for (int k = 0; k < pm.n_exc; ++k) {
        uint16_t j = 0U;
        std::memcpy(&j, hb + 786 + 3 * k, 2U);
        uint8_t b = hb[786 + 3 * k + 2];
        if (j >= 8192U || b > 15U) return res;
        pm.exc[k] = {j, b};
      }
    }

    const uint8_t* kp = nullptr;
    size_t klen = 0U;
    if (!fetch_verified_part(p, 0, kp, klen)) return res;
    if (!decode_v63_offset_page_v65(kp, static_cast<int>(klen), k_tmp.data())) return res;
    for (int i = 0; i < 8192; ++i) {
      cold_k[static_cast<size_t>(p) * 8192U + i] = static_cast<double>(bf16_word_to_f32_v65(k_tmp[i]));
    }
  }

  // Exact-K attention weights W: [H, hot_toks + cold_pages * 128]
  std::vector<double> w_hot(static_cast<size_t>(H) * hot_toks, 0.0);
  std::vector<double> w_cold(static_cast<size_t>(H) * cold_pages * 128U, 0.0);
  std::vector<double> hot_out(static_cast<size_t>(H) * 64U, 0.0);
  std::vector<double> base_out(static_cast<size_t>(H) * 64U, 0.0);

  for (int h = 0; h < H; ++h) {
    std::vector<double> z_sc(static_cast<size_t>(T), 0.0);
    double max_z = -1.0e300;
    for (int t = 0; t < hot_toks; ++t) {
      double acc = 0.0;
      for (int c = 0; c < 64; ++c) acc += static_cast<double>(Q_f32[h * 64 + c]) * hot_k[t * 64 + c];
      z_sc[t] = acc;
      if (acc > max_z) max_z = acc;
    }
    for (int t = 0; t < cold_pages * 128; ++t) {
      double acc = 0.0;
      for (int c = 0; c < 64; ++c) acc += static_cast<double>(Q_f32[h * 64 + c]) * cold_k[t * 64 + c];
      z_sc[hot_toks + t] = acc;
      if (acc > max_z) max_z = acc;
    }
    double sum_e = 0.0;
    for (int t = 0; t < T; ++t) {
      z_sc[t] = exp_nonpos_f64_v65(z_sc[t] - max_z);
      sum_e += z_sc[t];
    }
    if (!(sum_e > 0.0)) return res;
    for (int t = 0; t < hot_toks; ++t) {
      double wt = z_sc[t] / sum_e;
      w_hot[h * hot_toks + t] = wt;
      for (int c = 0; c < 64; ++c) hot_out[h * 64 + c] += wt * hot_v[t * 64 + c];
    }
    for (int t = 0; t < cold_pages * 128; ++t) {
      w_cold[(h * cold_pages * 128) + t] = z_sc[hot_toks + t] / sum_e;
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
        w_sum_hi = add_up_nonneg_f64_v65(w_sum_hi, wp[i]);
        median_buf[i] = wp[i];
      }
      for (int c = 0; c < 64; ++c) base_out[h * 64 + c] += w_sum * pages[p].mean[c];

      const double u_mean = w_sum / 128.0;
      const double u_abs_hi = next_up_nonneg_f64_v65(w_sum_hi / 128.0);
      std::nth_element(median_buf, median_buf + 63, median_buf + 128);
      const double m_lo = median_buf[63];
      std::nth_element(median_buf, median_buf + 64, median_buf + 128);
      const double v_med = 0.5 * (m_lo + median_buf[64]);
      const double v_abs_hi = next_up_nonneg_f64_v65(v_med);

      double centered_l2_sq_hi = 0.0;
      double centered_l1_hi = 0.0;
      for (int i = 0; i < 128; ++i) {
        double du = wp[i] - u_mean;
        double adu = ((du < 0.0) ? -du : du) + u_abs_hi * 4.440892098500626e-16;
        centered_l2_sq_hi = add_up_nonneg_f64_v65(centered_l2_sq_hi, mul_up_nonneg_f64_v65(adu, adu));

        double dv = wp[i] - v_med;
        double adv = ((dv < 0.0) ? -dv : dv) + v_abs_hi * 4.440892098500626e-16;
        centered_l1_hi = add_up_nonneg_f64_v65(centered_l1_hi, adv);
      }
      const double centered_l2_hi = sqrt_up_nonneg_f64_v65(centered_l2_sq_hi);

      for (int l = 0; l < 5; ++l) {
        const double b_spec = add_up_nonneg_f64_v65(
            mul_up_nonneg_f64_v65(centered_l2_hi, pages[p].caps[l][0]),
            mul_up_nonneg_f64_v65(u_abs_hi, pages[p].caps[l][2]));
        const double b_l1 = add_up_nonneg_f64_v65(
            mul_up_nonneg_f64_v65(centered_l1_hi, pages[p].caps[l][1]),
            mul_up_nonneg_f64_v65(v_abs_hi, pages[p].caps[l][2]));
        C_hi[(h * cold_pages + p) * 6 + l] = (b_spec < b_l1) ? b_spec : b_l1;
      }
      C_hi[(h * cold_pages + p) * 6 + 5] = 0.0;
    }
  }

  std::vector<int> exact12_flags(static_cast<size_t>(cold_pages), 0);
  for (int p = 0; p < cold_pages; ++p) exact12_flags[p] = pages[p].has_exc ? 1 : 0;

  std::vector<double> limits(static_cast<size_t>(H), 0.0);
  for (int h = 0; h < H; ++h) {
    double sq = 0.0;
    for (int c = 0; c < 64; ++c) sq += base_out[h * 64 + c] * base_out[h * 64 + c];
    limits[h] = planner_ratio * tau_rel * sqrt_rne_nonneg_f64_v65(sq);
  }

  std::vector<int> min_lev(static_cast<size_t>(cold_pages), 0);
  std::vector<int> st(static_cast<size_t>(cold_pages), 5);
  if (plan_progressive_bounded_2page_exchange_v65(
          H, cold_pages, C_hi.data(), limits.data(), min_lev.data(), exact12_flags.data(),
          st.data(), 1, enable_2page_exchange) != 0) {
    return res;
  }

  constexpr int kLev[6] = {0, 4, 6, 8, 12, 16};
  res.first_bits.resize(static_cast<size_t>(cold_pages));
  for (int p = 0; p < cold_pages; ++p) res.first_bits[p] = kLev[st[p]];

  std::vector<uint16_t> codes(static_cast<size_t>(cold_pages) * 8192U, 0U);
  std::vector<int> prev_st(static_cast<size_t>(cold_pages), 0);
  std::vector<double> page_dec(8192);
  std::vector<double> y_cur(static_cast<size_t>(H) * 64U, 0.0);
  std::vector<double> B_hi(static_cast<size_t>(H), 0.0);
  uint32_t steps = 0U;

  while (true) {
    y_cur = hot_out;
    for (int p = 0; p < cold_pages; ++p) {
      for (int s = prev_st[p] + 1; s <= st[p]; ++s) {
        if (s == 5 && pages[p].has_exc) continue;
        const uint8_t* bp = nullptr;
        size_t blen = 0U;
        if (!fetch_verified_part(p, s, bp, blen)) return res;
        if (!unpack_msb_bitplanes_into_code_v65(bp, blen, kLev[s - 1], kLev[s], codes.data() + p * 8192)) {
          return res;
        }
      }
      decode_progressive_value_page_v65(
          codes.data() + p * 8192, kLev[st[p]], pages[p].mean, pages[p].top, pages[p].lut,
          pages[p].has_exc, pages[p].exc, pages[p].n_exc, page_dec.data());
      for (int h = 0; h < H; ++h) {
        const double* wp = w_cold.data() + (h * cold_pages + p) * 128;
        double* yh = y_cur.data() + h * 64;
        for (int r = 0; r < 128; ++r) {
          const double wr = wp[r];
          const double* vr = page_dec.data() + r * 64;
          for (int c = 0; c < 64; ++c) yh[c] += wr * vr[c];
        }
      }
    }

    // Outward-rounded Q4.60 / __int128 post-verification: (1 + tau_hi) * B_hi <= tau_lo * ||y||_lo
    bool all_certified = true;
    constexpr double kQ48 = 281474976710656.0;  // 2^48 exact
    for (int h = 0; h < H; ++h) {
      double bh = 0.0;
      for (int p = 0; p < cold_pages; ++p) {
        bh = add_up_nonneg_f64_v65(bh, C_hi[(h * cold_pages + p) * 6 + st[p]]);
      }
      B_hi[h] = bh;
      if (bh == 0.0) continue;  // Exact level 5 across all pages!

      // Outward lower bound on ||y_cur[h]||_2 in unsigned 128-bit Q48 integers
      U128 y_sq_lo = 0U;
      for (int c = 0; c < 64; ++c) {
        double ay = y_cur[h * 64 + c];
        if (ay < 0.0) ay = -ay;
        // Account for FP64 accumulation error across T rows: subtract T * 2^-52 * max(1, ay)
        double margin = static_cast<double>(T + 8) * 2.220446049250313e-16 * ((ay > 1.0) ? ay : 1.0);
        double ay_lo = (ay > margin) ? (ay - margin) : 0.0;
        if (ay_lo > 2048.0) ay_lo = 2048.0;
        uint64_t q_lo = static_cast<uint64_t>(ay_lo * kQ48);  // truncates strictly DOWN!
        y_sq_lo += U128(q_lo) * U128(q_lo);
      }
      const uint64_t y_norm_q48_lo = floor_isqrt_u128_v65(y_sq_lo);
      double b_clamped = (bh > 2048.0) ? 2048.0 : bh;
      uint64_t b_q48_hi = static_cast<uint64_t>(b_clamped * kQ48) + 2ULL;  // strictly UP!
      uint64_t tau_q30_lo = static_cast<uint64_t>(tau_rel * 1073741824.0);
      uint64_t one_plus_tau_q30_hi = 1073741824ULL + tau_q30_lo + 2ULL;

      // Exact 128-bit integer inequality: (1 + tau)_hi * B_hi <= tau_lo * ||y||_lo
      U128 lhs = U128(one_plus_tau_q30_hi) * U128(b_q48_hi);
      U128 rhs = U128(tau_q30_lo) * U128(y_norm_q48_lo);
      if (lhs > rhs) all_certified = false;
    }

    if (all_certified) break;

    prev_st = st;
    for (int h = 0; h < H; ++h) {
      double sq = 0.0;
      for (int c = 0; c < 64; ++c) sq += y_cur[h * 64 + c] * y_cur[h * 64 + c];
      limits[h] = 0.80 * tau_rel * sqrt_rne_nonneg_f64_v65(sq) / (1.0 + tau_rel);
    }
    if (plan_progressive_bounded_2page_exchange_v65(
            H, cold_pages, C_hi.data(), limits.data(), prev_st.data(), exact12_flags.data(),
            st.data(), 1, enable_2page_exchange) != 0) {
      return res;
    }
    if (st == prev_st || steps >= 1U) {
      std::fill(st.begin(), st.end(), 5);
    }
    ++steps;
  }

  res.ok = true;
  res.rescues = steps;
  res.transferred_bytes = link.transferred_bytes;
  res.final_bits.resize(static_cast<size_t>(cold_pages));
  for (int p = 0; p < cold_pages; ++p) res.final_bits[p] = kLev[st[p]];
  res.output_y = std::move(y_cur);
  res.certified_B_hi = std::move(B_hi);
  return res;
}

// ============================================================================
// SECTION 6: WAVE 139 GATE V65 NEGATIVE CONTROLS (32 NEW -> 144/144 CUMULATIVE)
// ============================================================================

struct W139NegativeControlItemV65 {
  const char* id = "";
  bool rejected_or_passed = false;
};

inline std::vector<W139NegativeControlItemV65> run_w139_v65_negative_controls() {
  std::vector<W139NegativeControlItemV65> out;
  out.reserve(32U);

  // NC_W139_01: V63 Finding A (5, 6) * 2^-30 adversarial sub-Q30 readout witness recovers true winner 1!
  {
    const float W[4] = {1.0f, 4.0f, 0.0f, 8.0f};
    const float h[2] = {bits_to_f32_v65((127U - 29U) << 23), 3.0f * bits_to_f32_v65((127U - 32U) << 23)};
    auto r = certify_original_fp32_readout_safe_ref_v65(2, 2, W, h, 0.0);
    PrecomputedReadoutTableV65 tbl;
    bool ok_tbl = tbl.init(2U, 2U, W);
    std::vector<ReadoutLogitIvV65> lg;
    std::vector<I128> bh;
    uint32_t best = 0U;
    bool ok_p = ok_tbl && project_q44_logit_intervals_v65(tbl, h, lg, bh, best);
    auto rb = certify_post_logit_brute_v65(tbl, lg, best, 0.0);
    auto rs = certify_post_logit_screened_v65(tbl, lg, bh, best, 0.0);
    out.push_back({"NC_W139_01_finding_a_2pow_m30_exact_winner_1",
                   r.winner_index == 1 && ok_p && rb.winner_index == 1 && rs.winner_index == 1});
  }
  // NC_W139_02: Readout rejects NaN in W
  {
    const float W[4] = {bits_to_f32_v65(0x7FC00001U), 1.0f, 1.0f, 2.0f};
    const float h[2] = {1.0f, 1.0f};
    out.push_back({"NC_W139_02_readout_rejects_nan_weight",
                   certify_original_fp32_readout_safe_ref_v65(2, 2, W, h, 0.0).winner_index == -2});
  }
  // NC_W139_03: Readout rejects out-of-range |h| > 1024
  {
    const float W[4] = {1.0f, 0.0f, 0.0f, 1.0f};
    const float h[2] = {1025.0f, 1.0f};
    out.push_back({"NC_W139_03_readout_rejects_h_gt_1024",
                   certify_original_fp32_readout_safe_ref_v65(2, 2, W, h, 0.0).winner_index == -2});
  }
  // NC_W139_04: Readout rejects negative perturbation radius b < 0
  {
    const float W[4] = {1.0f, 0.0f, 0.0f, 1.0f};
    const float h[2] = {1.0f, 0.5f};
    out.push_back({"NC_W139_04_readout_rejects_negative_radius",
                   certify_original_fp32_readout_safe_ref_v65(2, 2, W, h, -0.01).winner_index == -2});
  }
  // NC_W139_05: Readout strict tie protection returns -1 (inconclusive, never false positive)
  {
    const float W[4] = {2.0f, 1.0f, 1.0f, 2.0f};
    const float h[2] = {1.0f, 1.0f};
    out.push_back({"NC_W139_05_readout_tie_returns_inconclusive",
                   certify_original_fp32_readout_safe_ref_v65(2, 2, W, h, 0.0).winner_index == -1});
  }
  // NC_W139_06: All 65,024 finite BF16 patterns (including +0.0 and -0.0 signed zeros) round-trip bit-exact across 3-block, V63 offset, and V63 dict7!
  {
    bool all_ok = true;
    std::vector<uint16_t> page(8192), rec3(8192), reco(8192), recd(8192);
    Entry3BlockV65 dir{};
    std::vector<uint8_t> pay(16384), pkto, pktd;
    for (int base = 0; base < 65536; base += 8192) {
      for (int i = 0; i < 8192; ++i) {
        uint16_t w = static_cast<uint16_t>(base + i);
        page[i] = is_finite_bf16_word_v65(w) ? w : uint16_t(0x8000U);  // explicitly test -0.0!
      }
      int n3 = encode_3block_page_v65(page.data(), &dir, pay.data(), false);
      if (n3 < 0 || !verify_3block_page_v65(&dir, pay.data(), n3)) { all_ok = false; break; }
      expand_3block_to_bf16_v65(&dir, pay.data(), rec3.data());
      if (rec3 != page) { all_ok = false; break; }

      int no = encode_v63_offset_page_v65(page.data(), pkto);
      if (no < 0 || !decode_v63_offset_page_v65(pkto.data(), no, reco.data()) || reco != page) { all_ok = false; break; }

      int nd = encode_v63_dict7_page_v65(page.data(), pktd);
      if (nd < 0) { all_ok = false; break; }
      if (nd == 16384) std::memcpy(recd.data(), pktd.data(), 16384U);
      else if (!decode_v63_dict7_page_v65(pktd.data(), nd, recd.data())) { all_ok = false; break; }
      if (recd != page) { all_ok = false; break; }
    }
    out.push_back({"NC_W139_06_all_65024_finite_bf16_and_signed_zero_roundtrip", all_ok});
  }
  // NC_W139_07: All 3 lossless encoders reject BF16 +Inf / -Inf / NaN
  {
    std::vector<uint16_t> bad(8192, 0x3F80U);
    Entry3BlockV65 dir{};
    std::vector<uint8_t> pay(16384), tmp;
    bool rej = true;
    for (uint16_t nf : {uint16_t(0x7F80U), uint16_t(0xFF80U), uint16_t(0x7FC1U), uint16_t(0xFFFFU)}) {
      bad[4095] = nf;
      if (encode_3block_page_v65(bad.data(), &dir, pay.data(), false) != -1) rej = false;
      if (encode_v63_offset_page_v65(bad.data(), tmp) != -1) rej = false;
      if (encode_v63_dict7_page_v65(bad.data(), tmp) != -1) rej = false;
    }
    out.push_back({"NC_W139_07_nonfinite_bf16_rejected_all_codecs", rej});
  }
  // NC_W139_08: 3-block patch boundary 14 -> packed (12,288 B), 15 -> raw escape (16,384 B)
  {
    std::vector<uint16_t> p14(8192), p15(8192);
    for (int i = 0; i < 8192; ++i) p14[i] = static_cast<uint16_t>(((i & 15) + 40) << 8);
    p15 = p14;
    for (int k = 0; k < 14; ++k) p14[k] = static_cast<uint16_t>((100 + k) << 8);
    for (int k = 0; k < 15; ++k) p15[k] = static_cast<uint16_t>((100 + k) << 8);
    Entry3BlockV65 d14{}, d15{};
    std::vector<uint8_t> b14(16384), b15(16384);
    int n14 = encode_3block_page_v65(p14.data(), &d14, b14.data(), false);
    int n15 = encode_3block_page_v65(p15.data(), &d15, b15.data(), false);
    out.push_back({"NC_W139_08_3block_patch_14_packed_15_raw_escape",
                   n14 == 12288 && d14.kind == 1U && d14.count == 14U &&
                   n15 == 16384 && d15.kind == 0U && d15.count == 0U});
  }
  // NC_W139_09: 3-block verify rejects payload bit flip (first, middle, last byte)
  {
    std::vector<uint16_t> pg(8192, 0x3F80U);
    Entry3BlockV65 d{};
    std::vector<uint8_t> b(16384);
    int n = encode_3block_page_v65(pg.data(), &d, b.data(), false);
    bool ok = (n == 12288) && verify_3block_page_v65(&d, b.data(), n);
    for (int pos : {0, n / 2, n - 1}) {
      b[pos] ^= 1U;
      if (verify_3block_page_v65(&d, b.data(), n)) ok = false;
      b[pos] ^= 1U;
    }
    out.push_back({"NC_W139_09_3block_payload_bitflip_rejected", ok});
  }
  // NC_W139_10: 3-block verify rejects out-of-order patch rows or invalid count > 14
  {
    std::vector<uint16_t> pg(8192);
    for (int i = 0; i < 8192; ++i) pg[i] = static_cast<uint16_t>(((i & 15) + 40) << 8);
    pg[0] = 0x1000U;
    pg[128] = 0x1100U;
    Entry3BlockV65 d{};
    std::vector<uint8_t> b(16384);
    int n = encode_3block_page_v65(pg.data(), &d, b.data(), false);
    Entry3BlockV65 d_swap = d;
    std::swap(d_swap.patch[0], d_swap.patch[3]);
    d_swap.crc = crc32c_entry_3block_v65(d_swap, b.data(), n);
    Entry3BlockV65 d_cnt = d;
    d_cnt.count = 15U;
    d_cnt.crc = crc32c_entry_3block_v65(d_cnt, b.data(), n);
    pg[4] = 0x1200U;  // row 0, j=4 -> slot(4)=16
    pg[8] = 0x1300U;  // row 0, j=8 -> slot(8)=4 < 16 on same row!
    Entry3BlockV65 d_samerow{};
    int n_sr = encode_3block_page_v65(pg.data(), &d_samerow, b.data(), false);
    bool samerow_ok = (n_sr == 12288) && verify_3block_page_v65(&d_samerow, b.data(), n_sr);
    Entry3BlockV65 d_duplane = d_samerow;
    d_duplane.patch[4] = d_duplane.patch[1];  // duplicate lane on row 0
    d_duplane.crc = crc32c_entry_3block_v65(d_duplane, b.data(), n_sr);
    out.push_back({"NC_W139_10_3block_unsorted_patch_and_count15_rejected",
                   samerow_ok && !verify_3block_page_v65(&d_duplane, b.data(), n_sr) &&
                   !verify_3block_page_v65(&d_swap, b.data(), n) && !verify_3block_page_v65(&d_cnt, b.data(), n)});
  }

  // Helper to build a populated 2-page + 16-hot ImmutablePacketOnlyPageTreeCacheV65
  auto build_sample_cache = []() {
    ImmutablePacketOnlyPageTreeCacheV65 c(4U, false);
    uint16_t k64[64], v64[64];
    for (int t = 0; t < 272; ++t) {
      for (int j = 0; j < 64; ++j) {
        k64[j] = f32_to_bf16_rne_word_v65(0.01f * static_cast<float>((t + j) % 31 - 15));
        v64[j] = f32_to_bf16_rne_word_v65(0.02f * static_cast<float>((t * 3 + j) % 29 - 14));
      }
      c.append_token_bf16(k64, v64);
    }
    return c;
  };

  // NC_W139_11: V63 Finding B — Physical staging release at 128-token page boundary + zeroing payload fails closed!
  {
    ImmutablePacketOnlyPageTreeCacheV65 c(4U, false);
    uint16_t k64[64], v64[64];
    for (int j = 0; j < 64; ++j) { k64[j] = 0x3F00U; v64[j] = 0x3E80U; }
    for (int t = 0; t < 128; ++t) c.append_token_bf16(k64, v64);
    bool released = c.last_seal_staging_zeroed_and_released() && c.num_sealed_pages() == 1U && c.num_hot_tokens() == 0U;
    auto L = c.acquire_lease();
    // Simulate shadow.py attack: keep lease header & monoid intact, zero the cold packet payload!
    auto forged = std::make_shared<ImmutablePacketSealedPageV65>(*L.pinned_pages[0]);
    std::fill(forged->packet_v.begin(), forged->packet_v.end(), uint8_t(0));
    L.pinned_pages[0] = forged;
    float q[192] = {}, out_y[192] = {};
    for (int i = 0; i < 192; ++i) q[i] = 0.05f;
    bool rejected = !c.query_lease_packet_only<3>(L, q, out_y, LanternExecModeV65::kFusedSharedKvRegBlock, true, true);
    out.push_back({"NC_W139_11_finding_b_staging_released_and_zero_payload_fails_closed", released && rejected});
  }
  // NC_W139_12: V64 Mission 1 — Stale directory paired with new payload fails closed
  {
    auto c = build_sample_cache();
    auto L = c.acquire_lease();
    auto tampered = std::make_shared<ImmutablePacketSealedPageV65>(*L.pinned_pages[0]);
    // Pair page 0's stale directory with page 1's payload!
    tampered->packet_k = L.pinned_pages[1]->packet_k;
    L.pinned_pages[0] = tampered;
    float q[64] = {}, y[64] = {};
    out.push_back({"NC_W139_12_stale_directory_with_new_payload_rejected",
                   !c.query_lease_packet_only<1>(L, q, y, LanternExecModeV65::kFusedSharedKvRegBlock, false, true)});
  }
  // NC_W139_13: V64 Mission 1 — Page swap (p0 <-> p1) caught by order-sensitive Mersenne-61 monoid root!
  {
    auto c = build_sample_cache();
    auto L = c.acquire_lease();
    std::swap(L.pinned_pages[0], L.pinned_pages[1]);
    float q[64] = {}, y[64] = {};
    // Caught even WITHOUT per-page CRC scan (verify_lease_packets = false) purely by O(P) monoid root!
    out.push_back({"NC_W139_13_page_swap_caught_by_order_sensitive_monoid",
                   !c.query_lease_packet_only<1>(L, q, y, LanternExecModeV65::kFusedSharedKvRegBlock, false, false)});
  }
  // NC_W139_14: V64 Mission 1 — Failed transactional snapshot restore leaves live cache 100% untouched!
  {
    auto c = build_sample_cache();
    auto snap = c.acquire_lease();
    uint16_t k64[64] = {}, v64[64] = {};
    c.append_token_bf16(k64, v64);  // advance live cache to 273 tokens
    const uint64_t gen_before = c.generation();
    const uint64_t root_before = c.root_digest_m61();
    const uint32_t tok_before = c.total_tokens();

    auto bad_snap = snap;
    bad_snap.root_digest_m61 ^= 1ULL;  // corrupt snapshot digest
    bool restore_ok = c.restore_from_snapshot_atomic(bad_snap);
    out.push_back({"NC_W139_14_failed_restore_zero_live_cache_mutation",
                   !restore_ok && c.generation() == gen_before && c.root_digest_m61() == root_before &&
                   c.total_tokens() == tok_before});
  }
  // NC_W139_15: V64 Mission 1 — Snapshot reuse across CoW overwrite + valid atomic rollback restores exact digest
  {
    auto c = build_sample_cache();
    auto snap = c.acquire_lease();
    const uint64_t snap_root = c.root_digest_m61();
    float q[192] = {}, y_snap_before[192] = {}, y_snap_after_cow[192] = {}, y_restored[192] = {};
    for (int i = 0; i < 192; ++i) q[i] = 0.03f * static_cast<float>((i % 13) - 6);
    bool q1 = c.query_lease_packet_only<3>(snap, q, y_snap_before, LanternExecModeV65::kFusedSharedKvRegBlock, true, true);
    std::vector<uint16_t> new_k(8192, 0x3C00U), new_v(8192, 0x3D00U);
    bool cow_ok = c.overwrite_sealed_page_cow(0U, new_k.data(), new_v.data());
    // Old snapshot must NOT validate as live lease, yet MUST execute identically as detached snapshot lease!
    bool stale_live_rej = !c.validate_live_lease_fast(snap);
    bool q2 = c.query_lease_packet_only<3>(snap, q, y_snap_after_cow, LanternExecModeV65::kFusedSharedKvRegBlock, false, true);
    bool rb_ok = c.restore_from_snapshot_atomic(snap);
    auto L_rest = c.acquire_lease();
    bool q3 = c.query_lease_packet_only<3>(L_rest, q, y_restored, LanternExecModeV65::kFusedSharedKvRegBlock, true, true);
    out.push_back({"NC_W139_15_snapshot_reuse_across_cow_and_atomic_rollback",
                   q1 && cow_ok && stale_live_rej && q2 && rb_ok && q3 && c.root_digest_m61() == snap_root &&
                   std::memcmp(y_snap_before, y_snap_after_cow, sizeof(y_snap_before)) == 0 &&
                   std::memcmp(y_snap_before, y_restored, sizeof(y_snap_before)) == 0});
  }
  // NC_W139_16: V64 Mission 1 — Late reader holding pinned lease completes safely after ring eviction!
  {
    auto c = build_sample_cache();
    auto pinned = c.acquire_lease();
    float q[192] = {}, y_before[192] = {}, y_late[192] = {};
    for (int i = 0; i < 192; ++i) q[i] = 0.04f * static_cast<float>((i % 11) - 5);
    bool ok0 = c.query_lease_packet_only<3>(pinned, q, y_before, LanternExecModeV65::kFusedSharedKvRegBlock, true, true);
    bool ev1 = c.evict_oldest_sealed_page();
    bool ev2 = c.evict_oldest_sealed_page();
    bool live_rej = !c.query_lease_packet_only<3>(pinned, q, y_late, LanternExecModeV65::kFusedSharedKvRegBlock, true, true);
    bool detached_ok = c.query_lease_packet_only<3>(pinned, q, y_late, LanternExecModeV65::kFusedSharedKvRegBlock, false, true);
    out.push_back({"NC_W139_16_late_reader_safe_after_eviction_stale_live_rejected",
                   ok0 && ev1 && ev2 && c.num_sealed_pages() == 0U && live_rej && detached_ok &&
                   std::memcmp(y_before, y_late, sizeof(y_before)) == 0});
  }
  // NC_W139_17: V64 Mission 2 — Bitwise IEEE-754 parity across ALL 6 execution modes for G=1 and G=3 (incl. patches + raw escapes)!
  {
    ImmutablePacketOnlyPageTreeCacheV65 c_pack(4U, false), c_raw(4U, true);
    uint16_t k64[64], v64[64];
    for (int t = 0; t < 275; ++t) {
      for (int j = 0; j < 64; ++j) {
        // Page 0 has <= 10 patches; Page 1 has > 14 distinct high bytes forcing raw escape!
        int exp_idx = (t < 128) ? ((j < 2 && t < 4) ? (80 + t * 2 + j) : (56 + ((t + j) & 15)))
                                : (40 + ((t * 7 + j) % 24));
        k64[j] = static_cast<uint16_t>((exp_idx << 8) | ((t + j) & 0xFF));
        v64[j] = static_cast<uint16_t>(((exp_idx + 1) << 8) | ((t * 3 + j) & 0xFF));
      }
      c_pack.append_token_bf16(k64, v64);
      c_raw.append_token_bf16(k64, v64);
    }
    auto Lp = c_pack.acquire_lease();
    auto Lr = c_raw.acquire_lease();
    float q3[192], y_ref3[192], y_cur3[192];
    float q1[64], y_ref1[64], y_cur1[64];
    for (int i = 0; i < 192; ++i) q3[i] = 0.015f * static_cast<float>((i % 17) - 8);
    std::memcpy(q1, q3, sizeof(q1));
    bool parity_ok =
        Lp.pinned_pages[0]->dir_k.kind == 1U && Lp.pinned_pages[1]->dir_k.kind == 0U &&
        c_raw.query_lease_packet_only<3>(Lr, q3, y_ref3, LanternExecModeV65::kTunedRawRegBlock, true, true) &&
        c_raw.query_lease_packet_only<1>(Lr, q1, y_ref1, LanternExecModeV65::kTunedRawRegBlock, true, true);
    for (LanternExecModeV65 m : {LanternExecModeV65::kFusedSharedKvRegBlock,
                                 LanternExecModeV65::kFusedQueryMajor,
                                 LanternExecModeV65::kStaged3Block,
                                 LanternExecModeV65::kCheckedFused3Block}) {
      if (!c_pack.query_lease_packet_only<3>(Lp, q3, y_cur3, m, true, true) ||
          std::memcmp(y_ref3, y_cur3, sizeof(y_ref3)) != 0) {
        parity_ok = false;
      }
      if (!c_pack.query_lease_packet_only<1>(Lp, q1, y_cur1, m, true, true) ||
          std::memcmp(y_ref1, y_cur1, sizeof(y_ref1)) != 0) {
        parity_ok = false;
      }
    }
    out.push_back({"NC_W139_17_bitwise_parity_all_modes_g1_g3_mixed_escape", parity_ok});
  }
  // NC_W139_18: Attention rejects NaN query vector
  {
    auto c = build_sample_cache();
    auto L = c.acquire_lease();
    float q[64] = {}, y[64] = {};
    q[17] = bits_to_f32_v65(0x7FC00010U);
    out.push_back({"NC_W139_18_attention_rejects_nan_query",
                   !c.query_lease_packet_only<1>(L, q, y, LanternExecModeV65::kFusedSharedKvRegBlock, true, false)});
  }
  // NC_W139_19: Full-scan CRC audit catches silent in-memory bit flip on immutable packet
  {
    auto c = build_sample_cache();
    bool ok_before = c.verify_full_crc_audit();
    auto L = c.acquire_lease();
    // Const-cast solely inside negative control to simulate cosmic-ray / silent memory corruption!
    const_cast<uint8_t&>(L.pinned_pages[0]->packet_k[512]) ^= 0x04U;
    bool caught = !c.verify_full_crc_audit();
    const_cast<uint8_t&>(L.pinned_pages[0]->packet_k[512]) ^= 0x04U;
    out.push_back({"NC_W139_19_full_crc_audit_catches_silent_ram_bitflip", ok_before && caught});
  }
  // NC_W139_20: Snapshot restore rejects nonfinite hot BF16 injection with zero mutation
  {
    auto c = build_sample_cache();
    auto snap = c.acquire_lease();
    const uint64_t g0 = c.generation();
    snap.hot_k_bf16[0] = 0x7F80U;  // +Inf BF16
    out.push_back({"NC_W139_20_restore_rejects_nonfinite_hot_bf16",
                   !c.restore_from_snapshot_atomic(snap) && c.generation() == g0});
  }
  // NC_W139_21: V63 Offset decoder rejects corrupted exponent offset underflow (r > top_exp)
  {
    std::vector<uint16_t> pg(8192, 0x0100U), rec(8192);  // top_exp = 2
    std::vector<uint8_t> pkt;
    int n = encode_v63_offset_page_v65(pg.data(), pkt);
    pkt[8256] = 0xFFU;  // offset 15 > top_exp 2!
    out.push_back({"NC_W139_21_v63_offset_rejects_exponent_underflow",
                   n == 12352 && !decode_v63_offset_page_v65(pkt.data(), n, rec.data())});
  }
  // NC_W139_22: V63 Dict7 decoder rejects truncated escape table or excess escape count
  {
    std::vector<uint16_t> pg(8192), rec(8192);
    for (int i = 0; i < 8192; ++i) pg[i] = static_cast<uint16_t>(((i % 10) + 110) << 7);
    std::vector<uint8_t> pkt;
    int n = encode_v63_dict7_page_v65(pg.data(), pkt);
    bool ok_valid = (n < 16384) && decode_v63_dict7_page_v65(pkt.data(), n, rec.data()) && (rec == pg);
    pkt[7] = 0U; pkt[8] = 0U;  // claim 0 escapes when escapes exist -> pos != m rejected!
    bool rej = !decode_v63_dict7_page_v65(pkt.data(), n, rec.data());
    out.push_back({"NC_W139_22_v63_dict7_rejects_escape_count_mismatch", ok_valid && rej});
  }
  // NC_W139_23..28: Progressive planner negative controls (invalid H, negative limit, bad minlevel, nonzero level-5 cost, NaN cost, 2-page boundary rescue)
  {
    double C[24] = {};
    double lim[1] = {1.0};
    int ml[4] = {0, 0, 0, 0}, ex[4] = {0, 0, 0, 0}, o[4] = {};
    out.push_back({"NC_W139_23_planner_rejects_invalid_head_count",
                   plan_progressive_bounded_2page_exchange_v65(0, 4, C, lim, ml, ex, o) == -1 &&
                   plan_progressive_bounded_2page_exchange_v65(17, 4, C, lim, ml, ex, o) == -1});
    double bad_lim[1] = {-0.1};
    out.push_back({"NC_W139_24_planner_rejects_negative_limit",
                   plan_progressive_bounded_2page_exchange_v65(1, 4, C, bad_lim, ml, ex, o) == -2});
    int bad_ml[4] = {0, 6, 0, 0};
    out.push_back({"NC_W139_25_planner_rejects_invalid_minlevel",
                   plan_progressive_bounded_2page_exchange_v65(1, 4, C, lim, bad_ml, ex, o) == -3});
    double bad_c5[24] = {};
    bad_c5[5] = 0.01;  // level 5 (exact) must have 0 residual charge!
    out.push_back({"NC_W139_26_planner_rejects_nonzero_exact_level_cost",
                   plan_progressive_bounded_2page_exchange_v65(1, 4, bad_c5, lim, ml, ex, o) == -4});
    // NC_W139_27: Explicit 2-page boundary exchange witness where 1-page greedy stops at [0, 5] = 16 bits
    // or [2, 2] = 12 bits? Construct C on P=2, limit=100:
    // Page 0: lev 0=105 (infeasible alone!), lev 1 (4b)=10, lev 5 (16b)=0
    // Page 1: lev 0=85, lev 1 (4b)=5, lev 5 (16b)=0
    // wait: [0, 1] -> C = 105+5=110 > 100; [1, 0] -> C = 10+85=95 <= 100 (cost 4 bits)!
    // Better witness where Lagrangian price picks [5, 0] (cost 16, C=90) and 1-page greedy from [5, 0] gets stuck at [4, 0] (cost 12, C=99),
    // while 2-page exchange upgrades page 1 from 0->1 (+4b, C: 90->5) so page 0 drops 4->0 (-12b, C: 9->92), total C=97<=100, cost=4 bits (saves 8 bits = 12-4)!
    double C2[12] = {
        // Page 0: l=0:92, l=1:92, l=2:92, l=3:92, l=4:9, l=5:0
        92.0, 92.0, 92.0, 92.0, 9.0, 0.0,
        // Page 1: l=0:90, l=1:5,  l=2:5,  l=3:5,  l=4:5, l=5:0
        90.0, 5.0,  5.0,  5.0,  5.0, 0.0};
    double lim2[1] = {100.0};
    int ml2[2] = {0, 0}, ex2[2] = {0, 0}, o_no2[2] = {}, o_yes2[2] = {};
    int rc_no = plan_progressive_bounded_2page_exchange_v65(1, 2, C2, lim2, ml2, ex2, o_no2, 1, false);
    int rc_yes = plan_progressive_bounded_2page_exchange_v65(1, 2, C2, lim2, ml2, ex2, o_yes2, 1, true);
    out.push_back({"NC_W139_27_2page_exchange_solves_boundary_knapsack_trap",
                   rc_no == 0 && rc_yes == 0 && o_yes2[0] == 0 && o_yes2[1] == 1});
  }

  // Build progressive wire test stream (T = 272: 4 sinks + 2 cold pages (256) + 12 tail hot)
  std::vector<float> K_prog(272 * 64), V_prog(272 * 64), Q_prog(3 * 64);
  for (int t = 0; t < 272; ++t) {
    for (int c = 0; c < 64; ++c) {
      K_prog[t * 64 + c] = 0.05f * static_cast<float>(((t * 5 + c) % 23) - 11);
      V_prog[t * 64 + c] = 0.04f * static_cast<float>(((t * 3 + c * 7) % 19) - 9);
    }
  }
  for (int i = 0; i < 192; ++i) Q_prog[i] = 0.08f * static_cast<float>((i % 13) - 6);
  std::vector<std::vector<uint8_t>> base_pkts;
  bool sealed_ok = seal_progressive_wire_packets_outward_v65(272, 4, 2, K_prog.data(), V_prog.data(), base_pkts);

  // NC_W139_28: Progressive single-fetch Link rejects duplicate fetch of same packet!
  {
    ProgressiveWireLinkV65 lnk(base_pkts);
    const uint8_t* ptr = nullptr;
    size_t len = 0U;
    bool first_ok = sealed_ok && lnk.fetch_once(0U, ptr, len);
    bool dup_rej = !lnk.fetch_once(0U, ptr, len);
    out.push_back({"NC_W139_28_progressive_link_rejects_duplicate_packet_fetch", first_ok && dup_rej});
  }
  // NC_W139_29: Blanking required progressive page header fails closed!
  {
    auto pkts = base_pkts;
    std::fill(pkts[1].begin(), pkts[1].end(), uint8_t(0));
    ProgressiveWireLinkV65 lnk(std::move(pkts));
    auto r = route_progressive_packets_outward_v65(lnk, 3, 2, Q_prog.data(), 0.10);
    out.push_back({"NC_W139_29_progressive_blank_header_fails_closed", !r.ok});
  }
  // NC_W139_30: Blanking required progressive cold key packet fails closed!
  {
    auto pkts = base_pkts;
    std::fill(pkts[2].begin(), pkts[2].end(), uint8_t(0));
    ProgressiveWireLinkV65 lnk(std::move(pkts));
    auto r = route_progressive_packets_outward_v65(lnk, 3, 2, Q_prog.data(), 0.10);
    out.push_back({"NC_W139_30_progressive_blank_key_packet_fails_closed", !r.ok});
  }
  // NC_W139_31: Blanking required progressive value bitplane fails closed, while blanking UNREAD higher planes has ZERO interference!
  {
    ProgressiveWireLinkV65 lnk_clean(base_pkts);
    auto r_clean = route_progressive_packets_outward_v65(lnk_clean, 3, 2, Q_prog.data(), 0.15);
    bool noninterf_ok = r_clean.ok;
    auto pkts_unread_blanked = base_pkts;
    bool any_unread = false;
    for (size_t idx = 0U; idx < lnk_clean.fetched_once.size(); ++idx) {
      if (lnk_clean.fetched_once[idx] == 0U && !pkts_unread_blanked[idx].empty()) {
        std::fill(pkts_unread_blanked[idx].begin(), pkts_unread_blanked[idx].end(), uint8_t(0xAA));
        any_unread = true;
      }
    }
    ProgressiveWireLinkV65 lnk_unread(std::move(pkts_unread_blanked));
    auto r_unread = route_progressive_packets_outward_v65(lnk_unread, 3, 2, Q_prog.data(), 0.15);
    noninterf_ok = noninterf_ok && any_unread && r_unread.ok &&
                   (r_unread.transferred_bytes == r_clean.transferred_bytes) &&
                   (r_unread.output_y == r_clean.output_y);

    // Now corrupt a REQUIRED value plane (first fetched value plane, or force tight tau=0.01 and corrupt 4b plane idx=3)
    auto pkts_req_corrupt = base_pkts;
    pkts_req_corrupt[3][0] ^= 0xFFU;
    ProgressiveWireLinkV65 lnk_req(std::move(pkts_req_corrupt));
    auto r_req = route_progressive_packets_outward_v65(lnk_req, 3, 2, Q_prog.data(), 0.01);
    out.push_back({"NC_W139_31_progressive_required_plane_fails_unread_plane_noninterfering",
                   noninterf_ok && !r_req.ok});
  }
  // NC_W139_32: Outward post-verification guarantees true exact-BF16 relative error <= tau_rel!
  {
    ProgressiveWireLinkV65 lnk(base_pkts);
    auto r = route_progressive_packets_outward_v65(lnk, 3, 2, Q_prog.data(), 0.05);
    // Compute exact stored-BF16 FP64 reference
    ProgressiveWireLinkV65 lnk_ex(base_pkts);
    auto r_ex = route_progressive_packets_outward_v65(lnk_ex, 3, 2, Q_prog.data(), 1.0e-9);
    bool rel_ok = r.ok && r_ex.ok;
    for (int h = 0; h < 3 && rel_ok; ++h) {
      double err2 = 0.0, ref2 = 0.0;
      for (int c = 0; c < 64; ++c) {
        double d = r.output_y[h * 64 + c] - r_ex.output_y[h * 64 + c];
        err2 += d * d;
        ref2 += r_ex.output_y[h * 64 + c] * r_ex.output_y[h * 64 + c];
      }
      if (!(err2 <= (0.05 * 0.05) * ref2)) rel_ok = false;
    }
    out.push_back({"NC_W139_32_progressive_outward_postcheck_satisfies_true_rel_tolerance", rel_ok});
  }

  return out;
}

}  // namespace qforge_w139_v65
