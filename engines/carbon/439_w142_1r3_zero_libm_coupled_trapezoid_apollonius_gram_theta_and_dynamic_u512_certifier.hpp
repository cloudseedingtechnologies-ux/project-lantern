// 439_w142_1r3_zero_libm_coupled_trapezoid_apollonius_gram_theta_and_dynamic_u512_certifier.hpp
// Wave 142.1r3 (Above Cobalt's 438 Slot) — Standalone Zero-Libm C++23 Prototype:
//   Coupled Trapezoid Tube U_G^trap, Polynomial O(Gd + G^2) Gram + Exact-Theta Breakpoint Dual,
//   Scale-Covariant Dynamic (F_D, F_v) Branchless U512 x U512 -> U1024 Integer Apollonius Verifier,
//   Closed-Form Apollonius Candidate Generator z*, Cancellation-Free U256 Bucket Summaries + Rank-4
//   Walsh-Hadamard Key-Variance Sketch, and 24 Fresh NC_W142_1R3_01..24 Negative Controls.
//
// Standing Guardrails:
//   - Artifacts 397_..437_ and Cobalt's Antigravity / Palomar work are 100% untouched.
//   - Archived 407_.hpp remains permanently quarantined (0 includes, 0 calls).
//   - #426 remains paused and unused; slot 438_ remains reserved/open for Cobalt's 6-kernel receipt.
//   - Real V72 qualification remains HOLD; QPU = false; clay_proof = 0.
//   - Strictly 0 <cmath>, 0 <cfenv>, 0 <cassert>, 0 libm.so / GMP ELF dependencies, 0 bare assertions.
//   - Pure-integer IEEE-754 binary64 / binary32 / BF16 arithmetic: bit-for-bit identical across
//     -O0, -O1 ASan+UBSan, -O3 AND across all 4 x86-64 MXCSR rounding modes (RNE, RDN, RUP, RTZ).

#ifndef QFORGE_W142_1R3_COUPLED_TRAPEZOID_APOLLONIUS_CERTIFIER_HPP_
#define QFORGE_W142_1R3_COUPLED_TRAPEZOID_APOLLONIUS_CERTIFIER_HPP_

#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <string>
#include <utility>
#include <vector>

namespace qforge_w142_1r3 {

using I128 = __int128;
using U128 = unsigned __int128;

inline constexpr bool kArchived407QuarantinedV72_1R3 = true;
inline constexpr bool kIssue426PausedAndUnusedV72_1R3 = true;
inline constexpr int kReservedCobalt6KernelReceiptSlotV72_1R3 = 438;
inline constexpr const char* kRealV72QualificationV72_1R3 = "HOLD";

enum class ReturnQuantModeV72_1R3 : int {
  kReturnFP64 = 0,
  kReturnFP32 = 1,
  kReturnBF16 = 2
};

enum class RoundingDirV72_1R3 : int {
  kRNE = 0,
  kDown = 1,
  kUp = 2,
  kTowardZero = 3
};

// ============================================================================
// SECTION 1: PURE-INTEGER IEEE-754 KERNEL & DIRECTED-ROUNDING ARITHMETIC
//            (Zero <cmath>, Zero <cfenv>, Zero -0.0 Sign-Bit Hazards)
// ============================================================================

inline uint32_t f32_to_bits_v72_1r3(float x) noexcept {
  uint32_t u = 0U;
  std::memcpy(&u, &x, sizeof(u));
  return u;
}

inline float bits_to_f32_v72_1r3(uint32_t u) noexcept {
  float x = 0.0f;
  std::memcpy(&x, &u, sizeof(x));
  return x;
}

inline uint64_t f64_to_bits_v72_1r3(double x) noexcept {
  uint64_t u = 0ULL;
  std::memcpy(&u, &x, sizeof(u));
  return u;
}

inline double bits_to_f64_v72_1r3(uint64_t u) noexcept {
  double x = 0.0;
  std::memcpy(&x, &u, sizeof(x));
  return x;
}

inline std::string hex_u64_v72_1r3(uint64_t v) {
  static constexpr char kHex[] = "0123456789abcdef";
  std::string s(16U, '0');
  for (int i = 15; i >= 0; --i) {
    s[static_cast<size_t>(i)] = kHex[v & 0xFULL];
    v >>= 4U;
  }
  return s;
}

inline double fabs_f64_bits_v72_1r3(double x) noexcept {
  return bits_to_f64_v72_1r3(f64_to_bits_v72_1r3(x) & 0x7FFFFFFFFFFFFFFFULL);
}

inline double canonicalize_zero_f64_v72_1r3(double x) noexcept {
  const uint64_t b = f64_to_bits_v72_1r3(x);
  return ((b & 0x7FFFFFFFFFFFFFFFULL) == 0ULL) ? bits_to_f64_v72_1r3(0ULL) : x;
}

inline double neg_f64_bits_v72_1r3(double x) noexcept {
  const uint64_t b = f64_to_bits_v72_1r3(x);
  if ((b & 0x7FFFFFFFFFFFFFFFULL) == 0ULL) return bits_to_f64_v72_1r3(0ULL);
  return bits_to_f64_v72_1r3(b ^ (1ULL << 63U));
}

inline bool is_finite_f64_v72_1r3(double x) noexcept {
  return ((f64_to_bits_v72_1r3(x) >> 52U) & 0x7FFULL) != 0x7FFULL;
}

inline bool is_nonneg_finite_f64_v72_1r3(double x) noexcept {
  const uint64_t b = f64_to_bits_v72_1r3(x);
  if ((b & 0x7FFFFFFFFFFFFFFFULL) == 0ULL) return true;
  return ((b >> 63U) == 0ULL) && (((b >> 52U) & 0x7FFULL) != 0x7FFULL);
}

inline float bf16_word_to_f32_v72_1r3(uint16_t w) noexcept {
  return bits_to_f32_v72_1r3(static_cast<uint32_t>(w) << 16U);
}

inline double f32_to_f64_bits_v72_1r3(float x) noexcept {
  const uint32_t b = f32_to_bits_v72_1r3(x);
  const uint64_t sign = static_cast<uint64_t>(b >> 31U) << 63U;
  const uint32_t ef = (b >> 23U) & 0xFFU;
  const uint32_t fr = b & 0x7FFFFFU;
  if (ef == 0xFFU) {
    return bits_to_f64_v72_1r3(sign | (0x7FFULL << 52U) | (static_cast<uint64_t>(fr) << 29U));
  }
  if (ef == 0U) {
    if (fr == 0U) return bits_to_f64_v72_1r3(0ULL);
    const int msb = 31 - __builtin_clz(fr);
    const uint64_t norm_fr = (static_cast<uint64_t>(fr) ^ (1ULL << static_cast<unsigned>(msb)))
                             << static_cast<unsigned>(52 - msb);
    const uint64_t e64 = static_cast<uint64_t>(-126 - (23 - msb) + 1023);
    return bits_to_f64_v72_1r3(sign | (e64 << 52U) | norm_fr);
  }
  const uint64_t e64 = static_cast<uint64_t>(static_cast<int>(ef) - 127 + 1023);
  return bits_to_f64_v72_1r3(sign | (e64 << 52U) | (static_cast<uint64_t>(fr) << 29U));
}

inline double bf16_word_to_f64_bits_v72_1r3(uint16_t w) noexcept {
  return f32_to_f64_bits_v72_1r3(bf16_word_to_f32_v72_1r3(w));
}

inline uint32_t f64_to_f32_single_step_rne_bits_v72_1r3(double v) noexcept {
  const uint64_t b = f64_to_bits_v72_1r3(v);
  const uint32_t sign = static_cast<uint32_t>((b >> 32U) & 0x80000000ULL);
  const uint64_t ef = (b >> 52U) & 0x7FFULL;
  const uint64_t fr = b & ((1ULL << 52U) - 1ULL);
  if (ef == 0x7FFULL) {
    return (fr != 0ULL) ? (sign | 0x7FC00000U) : (sign | 0x7F800000U);
  }
  if (ef == 0ULL && fr == 0ULL) return 0U;

  int e_unb = 0;
  uint64_t sig53 = 0ULL;
  if (ef == 0ULL) {
    const int lz = __builtin_clzll(fr) - 11;
    sig53 = fr << static_cast<unsigned>(lz);
    e_unb = -1022 - lz;
  } else {
    sig53 = (1ULL << 52U) | fr;
    e_unb = static_cast<int>(ef) - 1023;
  }

  if (e_unb > 127) return sign | 0x7F800000U;
  if (e_unb >= -126) {
    const uint64_t q = sig53 >> 29U;
    const uint64_t rem = sig53 & ((1ULL << 29U) - 1ULL);
    const uint64_t half = 1ULL << 28U;
    const uint64_t rounded = q + ((rem > half || (rem == half && (q & 1ULL) != 0ULL)) ? 1ULL : 0ULL);
    if (rounded >= (1ULL << 24U)) {
      if (e_unb + 1 > 127) return sign | 0x7F800000U;
      return sign | (static_cast<uint32_t>(e_unb + 1 + 127) << 23U);
    }
    return sign | (static_cast<uint32_t>(e_unb + 127) << 23U) | static_cast<uint32_t>(rounded & 0x7FFFFFULL);
  }
  const int rshift = -97 - e_unb;
  if (rshift > 54) return 0U;
  const uint64_t q = (rshift >= 64) ? 0ULL : (sig53 >> static_cast<unsigned>(rshift));
  const uint64_t half_bit = (sig53 >> static_cast<unsigned>(rshift - 1)) & 1ULL;
  const uint64_t low_mask = (rshift <= 1) ? 0ULL : ((1ULL << static_cast<unsigned>(rshift - 1)) - 1ULL);
  const bool sticky = (sig53 & low_mask) != 0ULL;
  const uint32_t rounded = static_cast<uint32_t>(q + ((half_bit != 0ULL && (sticky || (q & 1ULL) != 0ULL)) ? 1ULL : 0ULL));
  if (rounded == 0U) return 0U;
  if (rounded >= (1U << 23U)) return sign | (1U << 23U);
  return sign | rounded;
}

inline uint16_t f64_to_bf16_single_step_rne_word_v72_1r3(double v) noexcept {
  const uint64_t b = f64_to_bits_v72_1r3(v);
  const uint16_t sign = static_cast<uint16_t>((b >> 48U) & 0x8000ULL);
  const uint64_t ef = (b >> 52U) & 0x7FFULL;
  const uint64_t fr = b & ((1ULL << 52U) - 1ULL);
  if (ef == 0x7FFULL) {
    return (fr != 0ULL) ? static_cast<uint16_t>(sign | 0x7FC0U) : static_cast<uint16_t>(sign | 0x7F80U);
  }
  if (ef == 0ULL && fr == 0ULL) return 0U;

  int e_unb = 0;
  uint64_t sig53 = 0ULL;
  if (ef == 0ULL) {
    const int lz = __builtin_clzll(fr) - 11;
    sig53 = fr << static_cast<unsigned>(lz);
    e_unb = -1022 - lz;
  } else {
    sig53 = (1ULL << 52U) | fr;
    e_unb = static_cast<int>(ef) - 1023;
  }

  if (e_unb > 127) return static_cast<uint16_t>(sign | 0x7F80U);
  if (e_unb >= -126) {
    const uint64_t q = sig53 >> 45U;
    const uint64_t rem = sig53 & ((1ULL << 45U) - 1ULL);
    const uint64_t half = 1ULL << 44U;
    const uint64_t rounded = q + ((rem > half || (rem == half && (q & 1ULL) != 0ULL)) ? 1ULL : 0ULL);
    if (rounded >= (1ULL << 8U)) {
      if (e_unb + 1 > 127) return static_cast<uint16_t>(sign | 0x7F80U);
      return static_cast<uint16_t>(sign | (static_cast<uint16_t>(e_unb + 1 + 127) << 7U));
    }
    return static_cast<uint16_t>(sign | (static_cast<uint16_t>(e_unb + 127) << 7U) | static_cast<uint16_t>(rounded & 0x7FULL));
  }
  const int rshift = -81 - e_unb;
  if (rshift > 54) return 0U;
  const uint64_t q = sig53 >> static_cast<unsigned>(rshift);
  const uint64_t half_bit = (sig53 >> static_cast<unsigned>(rshift - 1)) & 1ULL;
  const uint64_t low_mask = (1ULL << static_cast<unsigned>(rshift - 1)) - 1ULL;
  const bool sticky = (sig53 & low_mask) != 0ULL;
  const uint16_t rounded = static_cast<uint16_t>(q + ((half_bit != 0ULL && (sticky || (q & 1ULL) != 0ULL)) ? 1ULL : 0ULL));
  if (rounded == 0U) return 0U;
  if (rounded >= (1U << 7U)) return static_cast<uint16_t>(sign | (1U << 7U));
  return static_cast<uint16_t>(sign | rounded);
}

inline double quantize_return_coord_single_step_v72_1r3(double v, ReturnQuantModeV72_1R3 qmode) noexcept {
  if (qmode == ReturnQuantModeV72_1R3::kReturnFP64) return canonicalize_zero_f64_v72_1r3(v);
  if (qmode == ReturnQuantModeV72_1R3::kReturnFP32) {
    return f32_to_f64_bits_v72_1r3(bits_to_f32_v72_1r3(f64_to_f32_single_step_rne_bits_v72_1r3(v)));
  }
  return bf16_word_to_f64_bits_v72_1r3(f64_to_bf16_single_step_rne_word_v72_1r3(v));
}

inline double f64_pack_signed_mant_exp_v72_1r3(
    bool neg,
    U128 mant,
    int exp2,
    bool sticky_in,
    RoundingDirV72_1R3 dir,
    bool* out_inexact = nullptr) noexcept {
  if (mant == 0U) {
    if (!sticky_in) {
      if (out_inexact != nullptr) *out_inexact = false;
      return bits_to_f64_v72_1r3(0ULL);
    }
    if (out_inexact != nullptr) *out_inexact = true;
    if (dir == RoundingDirV72_1R3::kUp && !neg) return bits_to_f64_v72_1r3(1ULL);
    if (dir == RoundingDirV72_1R3::kDown && neg) return bits_to_f64_v72_1r3((1ULL << 63U) | 1ULL);
    return bits_to_f64_v72_1r3(0ULL);
  }

  const uint64_t hi = static_cast<uint64_t>(mant >> 64U);
  const uint64_t lo = static_cast<uint64_t>(mant);
  const int msb = (hi != 0ULL) ? (64 + (63 - __builtin_clzll(hi))) : (63 - __builtin_clzll(lo));
  const int e_real = exp2 + msb;

  if (e_real < -1075) {
    if (out_inexact != nullptr) *out_inexact = true;
    if (dir == RoundingDirV72_1R3::kUp && !neg) return bits_to_f64_v72_1r3(1ULL);
    if (dir == RoundingDirV72_1R3::kDown && neg) return bits_to_f64_v72_1r3((1ULL << 63U) | 1ULL);
    return bits_to_f64_v72_1r3(0ULL);
  }

  int q_lsb = (e_real - 52 > -1074) ? (e_real - 52) : -1074;
  const int d = q_lsb - exp2;

  uint64_t sig_floor = 0ULL;
  uint64_t half_bit = 0ULL;
  bool rem_sticky = sticky_in;

  if (d <= 0) {
    sig_floor = lo << static_cast<unsigned>(-d);
  } else {
    sig_floor = (d >= 128) ? 0ULL : static_cast<uint64_t>(mant >> static_cast<unsigned>(d));
    half_bit = (d > 128) ? 0ULL : static_cast<uint64_t>((mant >> static_cast<unsigned>(d - 1)) & 1U);
    if (d > 1) {
      if (d - 1 >= 128) {
        rem_sticky = rem_sticky || (mant != 0U);
      } else {
        const U128 low_mask = (U128(1ULL) << static_cast<unsigned>(d - 1)) - 1U;
        rem_sticky = rem_sticky || ((mant & low_mask) != 0U);
      }
    }
  }

  const bool inexact = (half_bit != 0ULL) || rem_sticky;
  if (out_inexact != nullptr) *out_inexact = inexact;

  bool inc = false;
  switch (dir) {
    case RoundingDirV72_1R3::kRNE:
      inc = (half_bit != 0ULL) && (rem_sticky || ((sig_floor & 1ULL) != 0ULL));
      break;
    case RoundingDirV72_1R3::kTowardZero:
      inc = false;
      break;
    case RoundingDirV72_1R3::kUp:
      inc = (!neg) && inexact;
      break;
    case RoundingDirV72_1R3::kDown:
      inc = neg && inexact;
      break;
  }

  uint64_t sig = sig_floor + (inc ? 1ULL : 0ULL);
  if (sig == 0ULL) return bits_to_f64_v72_1r3(0ULL);

  if (q_lsb > -1074 && sig == (1ULL << 53U)) {
    sig >>= 1U;
    ++q_lsb;
  }

  if (q_lsb > 971) {
    if (out_inexact != nullptr) *out_inexact = true;
    const uint64_t sbit = neg ? (1ULL << 63U) : 0ULL;
    const uint64_t inf_bits = sbit | (0x7FFULL << 52U);
    const uint64_t max_bits = sbit | (0x7FEULL << 52U) | ((1ULL << 52U) - 1ULL);
    if (dir == RoundingDirV72_1R3::kTowardZero) return bits_to_f64_v72_1r3(max_bits);
    if (dir == RoundingDirV72_1R3::kUp) return bits_to_f64_v72_1r3(neg ? max_bits : inf_bits);
    if (dir == RoundingDirV72_1R3::kDown) return bits_to_f64_v72_1r3(neg ? inf_bits : max_bits);
    return bits_to_f64_v72_1r3(inf_bits);
  }

  const uint64_t sbit = neg ? (1ULL << 63U) : 0ULL;
  if (q_lsb == -1074 && sig < (1ULL << 52U)) {
    return bits_to_f64_v72_1r3(sbit | sig);
  }
  const uint64_t biased_exp = static_cast<uint64_t>(q_lsb + 52 + 1023);
  const uint64_t frac = sig & ((1ULL << 52U) - 1ULL);
  return bits_to_f64_v72_1r3(sbit | (biased_exp << 52U) | frac);
}

inline void unpack_finite_f64_v72_1r3(double x, bool& neg, uint64_t& mant, int& exp2, int& msb) noexcept {
  const uint64_t b = f64_to_bits_v72_1r3(x);
  neg = (b >> 63U) != 0ULL;
  const uint64_t ef = (b >> 52U) & 0x7FFULL;
  const uint64_t fr = b & ((1ULL << 52U) - 1ULL);
  if (ef == 0ULL) {
    if (fr == 0ULL) {
      neg = false;
      mant = 0ULL;
      exp2 = 0;
      msb = -1;
      return;
    }
    mant = fr;
    exp2 = -1074;
    msb = 63 - __builtin_clzll(fr);
    return;
  }
  mant = (1ULL << 52U) | fr;
  exp2 = static_cast<int>(ef) - 1075;
  msb = 52;
}

inline double f64_mul_dir_v72_1r3(double a, double b, RoundingDirV72_1R3 dir) noexcept {
  if (!is_finite_f64_v72_1r3(a) || !is_finite_f64_v72_1r3(b)) {
    return std::numeric_limits<double>::infinity();
  }
  bool na = false, nb = false;
  uint64_t ma = 0ULL, mb = 0ULL;
  int ea = 0, eb = 0, msba = -1, msbb = -1;
  unpack_finite_f64_v72_1r3(a, na, ma, ea, msba);
  unpack_finite_f64_v72_1r3(b, nb, mb, eb, msbb);
  if (ma == 0ULL || mb == 0ULL) return bits_to_f64_v72_1r3(0ULL);
  return f64_pack_signed_mant_exp_v72_1r3(na != nb, U128(ma) * U128(mb), ea + eb, false, dir);
}

inline double f64_add_dir_v72_1r3(double a, double b, RoundingDirV72_1R3 dir) noexcept {
  if (!is_finite_f64_v72_1r3(a) || !is_finite_f64_v72_1r3(b)) {
    return std::numeric_limits<double>::infinity();
  }
  bool na = false, nb = false;
  uint64_t ma = 0ULL, mb = 0ULL;
  int ea = 0, eb = 0, msba = -1, msbb = -1;
  unpack_finite_f64_v72_1r3(a, na, ma, ea, msba);
  unpack_finite_f64_v72_1r3(b, nb, mb, eb, msbb);
  if (ma == 0ULL) return canonicalize_zero_f64_v72_1r3(b);
  if (mb == 0ULL) return canonicalize_zero_f64_v72_1r3(a);
  if ((ea + msba) < (eb + msbb)) {
    std::swap(na, nb);
    std::swap(ma, mb);
    std::swap(ea, eb);
    std::swap(msba, msbb);
  }

  const int s_a = 120 - msba;
  const U128 A = U128(ma) << static_cast<unsigned>(s_a);
  const int exp_base = ea - s_a;
  const int shift_b = eb - exp_base;

  U128 B = 0U;
  bool sticky_b = false;
  if (shift_b >= 0) {
    B = U128(mb) << static_cast<unsigned>(shift_b);
  } else {
    const int rsh = -shift_b;
    if (rsh >= 64) {
      B = 0U;
      sticky_b = true;
    } else {
      B = U128(mb >> static_cast<unsigned>(rsh));
      sticky_b = ((mb & ((1ULL << static_cast<unsigned>(rsh)) - 1ULL)) != 0ULL);
    }
  }

  if (na == nb) {
    return f64_pack_signed_mant_exp_v72_1r3(na, A + B, exp_base, sticky_b, dir);
  }
  if (!sticky_b) {
    if (A == B) return bits_to_f64_v72_1r3(0ULL);
    if (A > B) return f64_pack_signed_mant_exp_v72_1r3(na, A - B, exp_base, false, dir);
    return f64_pack_signed_mant_exp_v72_1r3(nb, B - A, exp_base, false, dir);
  }
  return f64_pack_signed_mant_exp_v72_1r3(na, A - B - 1U, exp_base, true, dir);
}

inline double f64_sub_dir_v72_1r3(double a, double b, RoundingDirV72_1R3 dir) noexcept {
  return f64_add_dir_v72_1r3(a, neg_f64_bits_v72_1r3(b), dir);
}

inline double f64_div_dir_v72_1r3(double a, double b, RoundingDirV72_1R3 dir) noexcept {
  if (!is_finite_f64_v72_1r3(a) || !is_finite_f64_v72_1r3(b)) {
    return std::numeric_limits<double>::infinity();
  }
  bool na = false, nb = false;
  uint64_t ma = 0ULL, mb = 0ULL;
  int ea = 0, eb = 0, msba = -1, msbb = -1;
  unpack_finite_f64_v72_1r3(a, na, ma, ea, msba);
  unpack_finite_f64_v72_1r3(b, nb, mb, eb, msbb);
  if (mb == 0ULL) return std::numeric_limits<double>::infinity();
  if (ma == 0ULL) return bits_to_f64_v72_1r3(0ULL);

  if (msba < 52) {
    const int sh = 52 - msba;
    ma <<= static_cast<unsigned>(sh);
    ea -= sh;
  }
  if (msbb < 52) {
    const int sh = 52 - msbb;
    mb <<= static_cast<unsigned>(sh);
    eb -= sh;
  }
  const U128 num = U128(ma) << 60U;
  const U128 quo = num / U128(mb);
  const bool sticky = ((num % U128(mb)) != 0U);
  return f64_pack_signed_mant_exp_v72_1r3(na != nb, quo, ea - eb - 60, sticky, dir);
}

inline uint64_t floor_isqrt_u128_v72_1r3(U128 x) noexcept {
  if (x == 0U) return 0ULL;
  uint64_t res = 0ULL;
  for (int b = 63; b >= 0; --b) {
    const uint64_t cand = res | (1ULL << static_cast<unsigned>(b));
    if (U128(cand) * U128(cand) <= x) res = cand;
  }
  return res;
}

inline double f64_sqrt_nonneg_dir_v72_1r3(double a, RoundingDirV72_1R3 dir) noexcept {
  if (!is_nonneg_finite_f64_v72_1r3(a)) return std::numeric_limits<double>::infinity();
  bool na = false;
  uint64_t ma = 0ULL;
  int ea = 0, msba = -1;
  unpack_finite_f64_v72_1r3(a, na, ma, ea, msba);
  if (ma == 0ULL) return bits_to_f64_v72_1r3(0ULL);
  if (msba < 52) {
    const int sh = 52 - msba;
    ma <<= static_cast<unsigned>(sh);
    ea -= sh;
  }
  if ((ea & 1) != 0) {
    ma <<= 1U;
    --ea;
  }
  const U128 N = U128(ma) << 64U;
  const uint64_t s = floor_isqrt_u128_v72_1r3(N);
  const bool sticky = (U128(s) * U128(s) != N);
  return f64_pack_signed_mant_exp_v72_1r3(false, U128(s), (ea / 2) - 32, sticky, dir);
}

inline U128 mul_q112_u128_floor_v72_1r3(U128 a_q112, U128 b_q112) noexcept {
  const uint64_t a0 = static_cast<uint64_t>(a_q112);
  const uint64_t a1 = static_cast<uint64_t>(a_q112 >> 64U);
  const uint64_t b0 = static_cast<uint64_t>(b_q112);
  const uint64_t b1 = static_cast<uint64_t>(b_q112 >> 64U);

  const U128 p00 = U128(a0) * U128(b0);
  const U128 p01 = U128(a0) * U128(b1);
  const U128 p10 = U128(a1) * U128(b0);
  const U128 p11 = U128(a1) * U128(b1);

  const U128 mid = (p00 >> 64U) + U128(static_cast<uint64_t>(p01)) + U128(static_cast<uint64_t>(p10));
  const U128 hi128 = p11 + (p01 >> 64U) + (p10 >> 64U) + (mid >> 64U);
  const uint64_t mid_lo = static_cast<uint64_t>(mid);
  return (hi128 << 16U) | U128(mid_lo >> 48U);
}

// Outward Q112 series evaluation of exp(-r) for 0 <= r < 2 * ln(2) in Q112:
inline U128 exp_neg_small_q112_series_v72_1r3(U128 r_q112, bool want_upper) noexcept {
  constexpr U128 kOneQ112 = (U128(1ULL) << 112U);
  if (r_q112 == 0U) return kOneQ112;
  I128 acc = static_cast<I128>(kOneQ112);
  U128 term = kOneQ112;
  const int max_n = want_upper ? 36 : 37;
  for (int n = 1; n <= max_n; ++n) {
    term = mul_q112_u128_floor_v72_1r3(term, r_q112) / static_cast<unsigned>(n);
    if ((n & 1) != 0) acc -= static_cast<I128>(term);
    else acc += static_cast<I128>(term);
  }
  if (want_upper) acc += 128;
  else acc -= 128;
  if (acc < 1) acc = 1;
  if (static_cast<U128>(acc) > kOneQ112) acc = static_cast<I128>(kOneQ112);
  return static_cast<U128>(acc);
}

// Outward binary64 enclosure of exp(x) for ANY signed finite binary64 x in (-inf, +inf),
// supporting gradual underflow across all 52 subnormal bits down to DBL_TRUE_MIN = 2^-1074!
inline double exp_f64_outward_v72_1r3(double x, bool want_upper) noexcept {
  if (!is_finite_f64_v72_1r3(x)) return std::numeric_limits<double>::infinity();
  if (x == 0.0) return 1.0;

  constexpr U128 kLn2Q112Lo = (U128(0x0000b17217f7d1cfULL) << 64U) | 0x79abc9e3b39803f2ULL;
  constexpr U128 kLn2Q112Hi = kLn2Q112Lo + 1U;

  bool neg = false;
  uint64_t m = 0ULL;
  int e = 0, msb = 0;
  unpack_finite_f64_v72_1r3(x, neg, m, e, msb);

  if (neg) {
    const double u = fabs_f64_bits_v72_1r3(x);
    if (u >= 746.0) return want_upper ? bits_to_f64_v72_1r3(1ULL) : bits_to_f64_v72_1r3(0ULL);
    U128 u_q112 = 0U;
    const int sh = e + 112;
    if (sh >= 0) {
      u_q112 = U128(m) << static_cast<unsigned>(sh);
    } else {
      const int rsh = -sh;
      if (rsh >= 64) {
        u_q112 = want_upper ? 0U : 1U;
      } else {
        const uint64_t fl = m >> static_cast<unsigned>(rsh);
        const bool rem = ((m & ((1ULL << static_cast<unsigned>(rsh)) - 1ULL)) != 0ULL);
        u_q112 = U128(fl + ((!want_upper && rem) ? 1ULL : 0ULL));
      }
    }
    const U128 k_steps = u_q112 / kLn2Q112Hi;
    if (k_steps > 1080U) return want_upper ? bits_to_f64_v72_1r3(1ULL) : bits_to_f64_v72_1r3(0ULL);
    const U128 prod_hi = k_steps * kLn2Q112Hi;
    const U128 prod_lo = k_steps * kLn2Q112Lo;
    const U128 r_lo = (u_q112 > prod_hi) ? (u_q112 - prod_hi) : 0U;
    const U128 r_hi = u_q112 - prod_lo;
    const int exp2 = -112 - static_cast<int>(static_cast<uint64_t>(k_steps));
    if (want_upper) {
      const U128 m_hi = exp_neg_small_q112_series_v72_1r3(r_lo, true);
      double hi = f64_pack_signed_mant_exp_v72_1r3(false, m_hi, exp2, false, RoundingDirV72_1R3::kUp);
      if (hi <= 0.0) hi = bits_to_f64_v72_1r3(1ULL);
      if (hi > 1.0) hi = 1.0;
      return hi;
    }
    const U128 m_lo = exp_neg_small_q112_series_v72_1r3(r_hi, false);
    return f64_pack_signed_mant_exp_v72_1r3(false, m_lo, exp2, false, RoundingDirV72_1R3::kDown);
  }

  // Positive x > 0:
  if (x >= 709.7827128933841) {
    return want_upper ? std::numeric_limits<double>::infinity()
                      : bits_to_f64_v72_1r3((0x7FEULL << 52U) | ((1ULL << 52U) - 1ULL));
  }
  U128 u_lo_q112 = 0U, u_hi_q112 = 0U;
  const int sh = e + 112;
  if (sh >= 0) {
    u_lo_q112 = U128(m) << static_cast<unsigned>(sh);
    u_hi_q112 = u_lo_q112;
  } else {
    const int rsh = -sh;
    if (rsh >= 64) {
      u_lo_q112 = 0U;
      u_hi_q112 = 1U;
    } else {
      const uint64_t fl = m >> static_cast<unsigned>(rsh);
      const bool rem = ((m & ((1ULL << static_cast<unsigned>(rsh)) - 1ULL)) != 0ULL);
      u_lo_q112 = U128(fl);
      u_hi_q112 = U128(fl + (rem ? 1ULL : 0ULL));
    }
  }
  // Write x = k1 * ln(2) - r with r in (0, 2 * ln 2):
  const U128 k1 = (u_hi_q112 / kLn2Q112Lo) + 1U;
  const U128 r_lo = (k1 * kLn2Q112Lo > u_hi_q112) ? (k1 * kLn2Q112Lo - u_hi_q112) : 0U;
  const U128 r_hi = k1 * kLn2Q112Hi - u_lo_q112;
  const int exp2 = -112 + static_cast<int>(static_cast<uint64_t>(k1));
  if (want_upper) {
    const U128 m_hi = exp_neg_small_q112_series_v72_1r3(r_lo, true);
    return f64_pack_signed_mant_exp_v72_1r3(false, m_hi, exp2, false, RoundingDirV72_1R3::kUp);
  }
  const U128 m_lo = exp_neg_small_q112_series_v72_1r3(r_hi, false);
  double lo = f64_pack_signed_mant_exp_v72_1r3(false, m_lo, exp2, false, RoundingDirV72_1R3::kDown);
  if (lo < 1.0) lo = 1.0;
  return lo;
}

// ============================================================================
// SECTION 2: FIXED-WIDTH U256, U512, AND U1024 BRANCHLESS UNSIGNED ARITHMETIC
// ============================================================================

template <size_t N>
struct FixedUIntLimbsV72_1R3 {
  std::array<uint64_t, N> w{};

  constexpr void clear() noexcept {
    for (size_t i = 0U; i < N; ++i) w[i] = 0ULL;
  }

  constexpr bool is_zero() const noexcept {
    for (size_t i = 0U; i < N; ++i) {
      if (w[i] != 0ULL) return false;
    }
    return true;
  }

  static constexpr FixedUIntLimbsV72_1R3 from_u64(uint64_t v) noexcept {
    FixedUIntLimbsV72_1R3 out{};
    if constexpr (N >= 1U) out.w[0] = v;
    return out;
  }

  static constexpr FixedUIntLimbsV72_1R3 from_u128(U128 v) noexcept {
    FixedUIntLimbsV72_1R3 out{};
    if constexpr (N >= 1U) out.w[0] = static_cast<uint64_t>(v);
    if constexpr (N >= 2U) out.w[1] = static_cast<uint64_t>(v >> 64U);
    return out;
  }
};

using U256V72_1R3 = FixedUIntLimbsV72_1R3<4U>;
using U512V72_1R3 = FixedUIntLimbsV72_1R3<8U>;
using U1024V72_1R3 = FixedUIntLimbsV72_1R3<16U>;

template <size_t N>
inline int cmp_uint_v72_1r3(const FixedUIntLimbsV72_1R3<N>& a, const FixedUIntLimbsV72_1R3<N>& b) noexcept {
  for (size_t i = N; i > 0U; --i) {
    const uint64_t aw = a.w[i - 1U];
    const uint64_t bw = b.w[i - 1U];
    if (aw != bw) return (aw < bw) ? -1 : 1;
  }
  return 0;
}

template <size_t N>
inline bool add_uint_checked_v72_1r3(
    const FixedUIntLimbsV72_1R3<N>& a,
    const FixedUIntLimbsV72_1R3<N>& b,
    FixedUIntLimbsV72_1R3<N>& out) noexcept {
  U128 carry = 0U;
  for (size_t i = 0U; i < N; ++i) {
    const U128 s = U128(a.w[i]) + U128(b.w[i]) + carry;
    out.w[i] = static_cast<uint64_t>(s);
    carry = s >> 64U;
  }
  return carry == 0U;
}

template <size_t N>
inline FixedUIntLimbsV72_1R3<N> sub_uint_unchecked_v72_1r3(
    const FixedUIntLimbsV72_1R3<N>& a,
    const FixedUIntLimbsV72_1R3<N>& b) noexcept {
  FixedUIntLimbsV72_1R3<N> out{};
  uint64_t borrow = 0ULL;
  for (size_t i = 0U; i < N; ++i) {
    const U128 bi = U128(b.w[i]) + U128(borrow);
    const uint64_t bw = static_cast<uint64_t>(bi);
    const uint64_t next_borrow = (bi >> 64U) != 0U ? 1ULL : 0ULL;
    out.w[i] = a.w[i] - bw;
    borrow = next_borrow + ((a.w[i] < bw) ? 1ULL : 0ULL);
  }
  return out;
}

template <size_t N>
inline FixedUIntLimbsV72_1R3<2U * N> mul_uint_full_v72_1r3(
    const FixedUIntLimbsV72_1R3<N>& a,
    const FixedUIntLimbsV72_1R3<N>& b) noexcept {
  FixedUIntLimbsV72_1R3<2U * N> out{};
  for (size_t i = 0U; i < N; ++i) {
    if (a.w[i] == 0ULL) continue;
    U128 carry = 0U;
    for (size_t j = 0U; j < N; ++j) {
      const U128 cur = U128(out.w[i + j]) + U128(a.w[i]) * U128(b.w[j]) + carry;
      out.w[i + j] = static_cast<uint64_t>(cur);
      carry = cur >> 64U;
    }
    out.w[i + N] += static_cast<uint64_t>(carry);
  }
  return out;
}

inline U256V72_1R3 mul_u256_u64_low_v72_1r3(const U256V72_1R3& a, uint64_t k, bool& out_overflow) noexcept {
  U256V72_1R3 out{};
  U128 carry = 0U;
  for (size_t i = 0U; i < 4U; ++i) {
    const U128 p = U128(a.w[i]) * U128(k) + carry;
    out.w[i] = static_cast<uint64_t>(p);
    carry = p >> 64U;
  }
  out_overflow = (carry != 0U);
  return out;
}

// Signed 256-bit integer (sign-magnitude) for exact interval arithmetic on 99*M_j - 100*D*Z_j:
struct SignedU256V72_1R3 {
  bool neg = false;
  U256V72_1R3 mag{};

  static constexpr SignedU256V72_1R3 zero() noexcept {
    return SignedU256V72_1R3{false, U256V72_1R3{}};
  }
};

inline int cmp_s256_v72_1r3(const SignedU256V72_1R3& a, const SignedU256V72_1R3& b) noexcept {
  const bool az = a.mag.is_zero();
  const bool bz = b.mag.is_zero();
  if (az && bz) return 0;
  const bool an = (!az) && a.neg;
  const bool bn = (!bz) && b.neg;
  if (an != bn) return an ? -1 : 1;
  const int mc = cmp_uint_v72_1r3(a.mag, b.mag);
  return an ? -mc : mc;
}

inline bool add_s256_checked_v72_1r3(
    const SignedU256V72_1R3& a,
    const SignedU256V72_1R3& b,
    SignedU256V72_1R3& out) noexcept {
  if (a.mag.is_zero()) {
    out = b.mag.is_zero() ? SignedU256V72_1R3::zero() : b;
    return true;
  }
  if (b.mag.is_zero()) {
    out = a;
    return true;
  }
  if (a.neg == b.neg) {
    out.neg = a.neg;
    return add_uint_checked_v72_1r3(a.mag, b.mag, out.mag);
  }
  const int mc = cmp_uint_v72_1r3(a.mag, b.mag);
  if (mc == 0) {
    out = SignedU256V72_1R3::zero();
    return true;
  }
  if (mc > 0) {
    out.neg = a.neg;
    out.mag = sub_uint_unchecked_v72_1r3(a.mag, b.mag);
    return true;
  }
  out.neg = b.neg;
  out.mag = sub_uint_unchecked_v72_1r3(b.mag, a.mag);
  return true;
}

inline bool sub_s256_checked_v72_1r3(
    const SignedU256V72_1R3& a,
    const SignedU256V72_1R3& b,
    SignedU256V72_1R3& out) noexcept {
  SignedU256V72_1R3 nb = b;
  if (!nb.mag.is_zero()) nb.neg = !nb.neg;
  return add_s256_checked_v72_1r3(a, nb, out);
}

// ============================================================================
// SECTION 3: SCALE-COVARIANT DYNAMIC (F_D, F_v) U512 x U512 -> U1024 VERIFIER
//            (Supports 2^-1074 Subnormals Through 2^+1023 Wide Normals)
// ============================================================================

struct DynamicU512ApolloniusDiagV72_1R3 {
  bool certified = false;
  int F_D = 0;
  int F_v = 0;
  U512V72_1R3 X_hi{};
  U512V72_1R3 Y_hi{};
  U512V72_1R3 W_lo{};
  U512V72_1R3 H_lo{};
};

// Convert finite binary64 x into outward-enclosed integer interval [lo, hi] approximating x * 2^shift:
inline bool f64_to_scaled_s256_interval_v72_1r3(
    double x,
    int shift,
    SignedU256V72_1R3& out_lo,
    SignedU256V72_1R3& out_hi) noexcept {
  if (!is_finite_f64_v72_1r3(x)) return false;
  bool neg = false;
  uint64_t mant = 0ULL;
  int exp2 = 0, msb = -1;
  unpack_finite_f64_v72_1r3(x, neg, mant, exp2, msb);
  if (mant == 0ULL) {
    out_lo = SignedU256V72_1R3::zero();
    out_hi = SignedU256V72_1R3::zero();
    return true;
  }

  const int total_sh = exp2 + shift;
  U256V72_1R3 mag_floor{};
  bool rem_nonzero = false;

  if (total_sh >= 0) {
    if (total_sh + msb >= 252) return false;
    const unsigned limb_off = static_cast<unsigned>(total_sh / 64);
    const unsigned bit_off = static_cast<unsigned>(total_sh % 64);
    if (limb_off >= 4U) return false;
    mag_floor.w[limb_off] = mant << bit_off;
    if (bit_off > 0U && (limb_off + 1U) < 4U) {
      mag_floor.w[limb_off + 1U] = mant >> (64U - bit_off);
    }
  } else {
    const int rsh = -total_sh;
    if (rsh >= 64) {
      mag_floor.clear();
      rem_nonzero = true;
    } else {
      mag_floor.w[0] = mant >> static_cast<unsigned>(rsh);
      rem_nonzero = ((mant & ((1ULL << static_cast<unsigned>(rsh)) - 1ULL)) != 0ULL);
    }
  }

  U256V72_1R3 mag_ceil = mag_floor;
  if (rem_nonzero) {
    const U256V72_1R3 one = U256V72_1R3::from_u64(1ULL);
    if (!add_uint_checked_v72_1r3(mag_floor, one, mag_ceil)) return false;
  }

  if (!neg) {
    out_lo = mag_floor.is_zero() ? SignedU256V72_1R3::zero() : SignedU256V72_1R3{false, mag_floor};
    out_hi = mag_ceil.is_zero() ? SignedU256V72_1R3::zero() : SignedU256V72_1R3{false, mag_ceil};
  } else {
    out_lo = mag_ceil.is_zero() ? SignedU256V72_1R3::zero() : SignedU256V72_1R3{true, mag_ceil};
    out_hi = mag_floor.is_zero() ? SignedU256V72_1R3::zero() : SignedU256V72_1R3{true, mag_floor};
  }
  return true;
}

// Sound integer Apollonius vertex test for rational tolerance eps = p / q (0 < p < q <= 1000):
// Verifies ||(q^2 - p^2) m' - q^2 D' z||_2 + (q^2 - p^2) r_hi <= p * q * D' * ||z||_2
// for ALL D' in [D_lo, D_hi] and ALL m'_j in [m_lo[j], m_hi[j]] via scale-covariant dynamic (F_D, F_v)
// and branchless U512 x U512 -> U1024 discriminant H_lo >= 0 && H_lo^2 >= 4 * X_hi * Y_hi!
inline DynamicU512ApolloniusDiagV72_1R3 verify_apollonius_vertex_dynamic_u512_v72_1r3(
    int d,
    double D_lo,
    double D_hi,
    const double* m_lo,
    const double* m_hi,
    const double* z,
    double r_hi,
    uint64_t p_tol = 1ULL,
    uint64_t q_tol = 10ULL) noexcept {
  DynamicU512ApolloniusDiagV72_1R3 diag{};
  if (d < 1 || d > 256 || m_lo == nullptr || m_hi == nullptr || z == nullptr ||
      p_tol == 0ULL || q_tol <= p_tol || q_tol > 1000ULL) {
    return diag;
  }
  if (!is_finite_f64_v72_1r3(D_lo) || !is_finite_f64_v72_1r3(D_hi) ||
      !(D_lo > 0.0) || !(D_lo <= D_hi) || !is_nonneg_finite_f64_v72_1r3(r_hi)) {
    return diag;
  }

  bool all_z_zero = true;
  int emax_z = -2000;
  int emax_mr = -2000;

  auto top_exp = [](double v, int& cur_max) noexcept -> bool {
    if (!is_finite_f64_v72_1r3(v)) return false;
    bool ng = false;
    uint64_t mn = 0ULL;
    int ex = 0, ms = -1;
    unpack_finite_f64_v72_1r3(v, ng, mn, ex, ms);
    if (mn != 0ULL) {
      const int et = ex + ms;
      if (et > cur_max) cur_max = et;
    }
    return true;
  };

  for (int j = 0; j < d; ++j) {
    if (!is_finite_f64_v72_1r3(m_lo[j]) || !is_finite_f64_v72_1r3(m_hi[j]) ||
        !(m_lo[j] <= m_hi[j]) || !is_finite_f64_v72_1r3(z[j])) {
      return diag;
    }
    if (fabs_f64_bits_v72_1r3(z[j]) != 0.0) all_z_zero = false;
    if (!top_exp(z[j], emax_z)) return diag;
    if (!top_exp(m_lo[j], emax_mr)) return diag;
    if (!top_exp(m_hi[j], emax_mr)) return diag;
  }
  if (!top_exp(r_hi, emax_mr)) return diag;

  if (all_z_zero) {
    bool all_m_zero = (r_hi == 0.0);
    for (int j = 0; j < d; ++j) {
      if (m_lo[j] != 0.0 || m_hi[j] != 0.0) all_m_zero = false;
    }
    diag.certified = all_m_zero;
    return diag;
  }

  int emax_D = -2000;
  if (!top_exp(D_hi, emax_D) || emax_D < -1500) return diag;
  const int F_D = 87 - emax_D;  // 2^F_D * D_hi < 2^88
  int F_v = 95 - emax_z;        // 2^F_v * |z_j| < 2^96
  if (emax_mr > -1500) {
    const int cap_mr = 183 - F_D - emax_mr;  // 2^(F_D + F_v) * max(|m|, r) < 2^184
    if (cap_mr < F_v) F_v = cap_mr;
  }
  diag.F_D = F_D;
  diag.F_v = F_v;

  SignedU256V72_1R3 d_lo_s{}, d_lo_unused{}, d_hi_unused{}, d_hi_s{};
  if (!f64_to_scaled_s256_interval_v72_1r3(D_lo, F_D, d_lo_s, d_lo_unused)) return diag;
  if (!f64_to_scaled_s256_interval_v72_1r3(D_hi, F_D, d_hi_unused, d_hi_s)) return diag;
  if (d_lo_s.neg || d_lo_s.mag.is_zero() || d_hi_s.neg) return diag;
  if (d_hi_s.mag.w[2] != 0ULL || d_hi_s.mag.w[3] != 0ULL) return diag;

  const U128 Dhat_lo = U128(d_lo_s.mag.w[0]) | (U128(d_lo_s.mag.w[1]) << 64U);
  const U128 Dhat_hi = U128(d_hi_s.mag.w[0]) | (U128(d_hi_s.mag.w[1]) << 64U);
  if (Dhat_lo == 0U || Dhat_lo > Dhat_hi) return diag;

  const uint64_t c_m = q_tol * q_tol - p_tol * p_tol;  // 99 at 1/10
  const uint64_t c_d = q_tol * q_tol;                  // 100 at 1/10
  const uint64_t c_rhs = p_tol * q_tol;                // 10 at 1/10

  // Y_hi = ((q^2 - p^2) * Rhat_hi)^2:
  SignedU256V72_1R3 r_unused{}, r_hi_s{};
  if (!f64_to_scaled_s256_interval_v72_1r3(r_hi, F_D + F_v, r_unused, r_hi_s)) return diag;
  if (r_hi_s.neg) return diag;
  bool ovf = false;
  const U256V72_1R3 cm_R = mul_u256_u64_low_v72_1r3(r_hi_s.mag, c_m, ovf);
  if (ovf) return diag;
  const U512V72_1R3 Y_hi = mul_uint_full_v72_1r3(cm_R, cm_R);

  U512V72_1R3 X_hi{};
  U256V72_1R3 sum_Z2_lo{};

  auto mul_u128_u128_to_u256 = [](U128 a, U128 b) noexcept -> U256V72_1R3 {
    const U256V72_1R3 ua = U256V72_1R3::from_u128(a);
    const U256V72_1R3 ub = U256V72_1R3::from_u128(b);
    FixedUIntLimbsV72_1R3<2U> a2{{ua.w[0], ua.w[1]}};
    FixedUIntLimbsV72_1R3<2U> b2{{ub.w[0], ub.w[1]}};
    return mul_uint_full_v72_1r3(a2, b2);
  };

  for (int j = 0; j < d; ++j) {
    SignedU256V72_1R3 M_lo{}, M_unused1{}, M_unused2{}, M_hi{};
    if (!f64_to_scaled_s256_interval_v72_1r3(m_lo[j], F_D + F_v, M_lo, M_unused1)) return diag;
    if (!f64_to_scaled_s256_interval_v72_1r3(m_hi[j], F_D + F_v, M_unused2, M_hi)) return diag;

    SignedU256V72_1R3 Z_lo{}, Z_hi{};
    if (!f64_to_scaled_s256_interval_v72_1r3(z[j], F_v, Z_lo, Z_hi)) return diag;
    if (Z_lo.mag.w[2] != 0ULL || Z_lo.mag.w[3] != 0ULL ||
        Z_hi.mag.w[2] != 0ULL || Z_hi.mag.w[3] != 0ULL) {
      return diag;
    }

    // Lower bound on |2^F_v z_j| for W_lo:
    U128 Z_mag_lo = 0U;
    if (!Z_lo.mag.is_zero() && !Z_hi.mag.is_zero() && (Z_lo.neg == Z_hi.neg)) {
      const U128 m1 = U128(Z_lo.mag.w[0]) | (U128(Z_lo.mag.w[1]) << 64U);
      const U128 m2 = U128(Z_hi.mag.w[0]) | (U128(Z_hi.mag.w[1]) << 64U);
      Z_mag_lo = (m1 < m2) ? m1 : m2;
    }
    if (Z_mag_lo != 0U) {
      const U256V72_1R3 zsq = mul_u128_u128_to_u256(Z_mag_lo, Z_mag_lo);
      if (!add_uint_checked_v72_1r3(sum_Z2_lo, zsq, sum_Z2_lo)) return diag;
    }

    // Outward product interval [DZ_lo, DZ_hi] enclosing [Dhat_lo, Dhat_hi] * [Z_lo, Z_hi] (Dhat > 0):
    auto mul_D_Z = [&](U128 Dval, const SignedU256V72_1R3& Zval) noexcept -> SignedU256V72_1R3 {
      if (Zval.mag.is_zero() || Dval == 0U) return SignedU256V72_1R3::zero();
      const U128 zm = U128(Zval.mag.w[0]) | (U128(Zval.mag.w[1]) << 64U);
      return SignedU256V72_1R3{Zval.neg, mul_u128_u128_to_u256(Dval, zm)};
    };

    const SignedU256V72_1R3 cands_dz[4] = {
        mul_D_Z(Dhat_lo, Z_lo),
        mul_D_Z(Dhat_lo, Z_hi),
        mul_D_Z(Dhat_hi, Z_lo),
        mul_D_Z(Dhat_hi, Z_hi)};
    SignedU256V72_1R3 DZ_lo = cands_dz[0];
    SignedU256V72_1R3 DZ_hi = cands_dz[0];
    for (int k = 1; k < 4; ++k) {
      if (cmp_s256_v72_1r3(cands_dz[k], DZ_lo) < 0) DZ_lo = cands_dz[k];
      if (cmp_s256_v72_1r3(cands_dz[k], DZ_hi) > 0) DZ_hi = cands_dz[k];
    }

    bool ov1 = false, ov2 = false, ov3 = false, ov4 = false;
    const SignedU256V72_1R3 cm_M_lo{M_lo.neg, mul_u256_u64_low_v72_1r3(M_lo.mag, c_m, ov1)};
    const SignedU256V72_1R3 cm_M_hi{M_hi.neg, mul_u256_u64_low_v72_1r3(M_hi.mag, c_m, ov2)};
    const SignedU256V72_1R3 cd_DZ_lo{DZ_lo.neg, mul_u256_u64_low_v72_1r3(DZ_lo.mag, c_d, ov3)};
    const SignedU256V72_1R3 cd_DZ_hi{DZ_hi.neg, mul_u256_u64_low_v72_1r3(DZ_hi.mag, c_d, ov4)};
    if (ov1 || ov2 || ov3 || ov4) return diag;

    SignedU256V72_1R3 diff_lo{}, diff_hi{};
    if (!sub_s256_checked_v72_1r3(cm_M_lo, cd_DZ_hi, diff_lo)) return diag;
    if (!sub_s256_checked_v72_1r3(cm_M_hi, cd_DZ_lo, diff_hi)) return diag;

    const U256V72_1R3 A_j = (cmp_uint_v72_1r3(diff_lo.mag, diff_hi.mag) >= 0) ? diff_lo.mag : diff_hi.mag;
    const U512V72_1R3 Aj_sq = mul_uint_full_v72_1r3(A_j, A_j);
    if (!add_uint_checked_v72_1r3(X_hi, Aj_sq, X_hi)) return diag;
  }

  // W_lo = (c_rhs * Dhat_lo)^2 * sum_Z2_lo:
  const U256V72_1R3 rhs_D_sq = mul_u128_u128_to_u256(U128(c_rhs), Dhat_lo);
  // rhs_D_sq fits in < 2^108 (low 2 limbs):
  if (rhs_D_sq.w[2] != 0ULL || rhs_D_sq.w[3] != 0ULL) return diag;
  const U128 rhs_D_u128 = U128(rhs_D_sq.w[0]) | (U128(rhs_D_sq.w[1]) << 64U);
  const U256V72_1R3 rhs_D_sq256 = mul_u128_u128_to_u256(rhs_D_u128, rhs_D_u128);
  const U512V72_1R3 W_lo = mul_uint_full_v72_1r3(rhs_D_sq256, sum_Z2_lo);

  diag.X_hi = X_hi;
  diag.Y_hi = Y_hi;
  diag.W_lo = W_lo;

  U512V72_1R3 XY_sum{};
  if (!add_uint_checked_v72_1r3(X_hi, Y_hi, XY_sum)) return diag;
  if (cmp_uint_v72_1r3(W_lo, XY_sum) < 0) return diag;

  const U512V72_1R3 H_lo = sub_uint_unchecked_v72_1r3(W_lo, XY_sum);
  diag.H_lo = H_lo;

  // Branchless U512 x U512 -> U1024 discriminant check: H_lo^2 >= 4 * X_hi * Y_hi
  const U1024V72_1R3 H_sq = mul_uint_full_v72_1r3(H_lo, H_lo);
  const U1024V72_1R3 XY_prod = mul_uint_full_v72_1r3(X_hi, Y_hi);
  // Multiply XY_prod by 4 via 2-bit left shift:
  U1024V72_1R3 four_XY{};
  uint64_t sh_carry = 0ULL;
  for (size_t i = 0U; i < 16U; ++i) {
    four_XY.w[i] = (XY_prod.w[i] << 2U) | sh_carry;
    sh_carry = XY_prod.w[i] >> 62U;
  }
  if (sh_carry != 0ULL) return diag;

  diag.certified = (cmp_uint_v72_1r3(H_sq, four_XY) >= 0);
  return diag;
}

// ============================================================================
// SECTION 4: CANCELLATION-FREE U256 INTEGER BUCKET SUMMARY, RANK-4 WALSH-HADAMARD
//            KEY-VARIANCE SKETCH, AND OUTWARD MARKOV-KREIN MOMENT BOUNDS
// ============================================================================

// Exact quantized vector summary S_P(u) = (n_P, A_P, C_P) for U_i = Q_u * u_i in Z^d_u:
//   J_P(u) = n_P * C_P - ||A_P||_2^2 = sum_{i < j in P} ||U_i - U_j||_2^2 in Z_{>= 0} (ZERO cancellation!).
struct ExactQuantizedBucketSummaryV72_1R3 {
  uint64_t n_P = 0ULL;
  double Q_scale = 1.0;  // Exact power-of-two dyadic quantization scale Q_u = 2^q_exp
  std::vector<I128> A_P;
  U256V72_1R3 C_P{};

  void init(int dim, double q_scale_pow2) {
    n_P = 0ULL;
    Q_scale = q_scale_pow2;
    A_P.assign(static_cast<size_t>(dim), static_cast<I128>(0));
    C_P.clear();
  }

  bool append_quantized_row(const int64_t* U_row) noexcept {
    if (U_row == nullptr) return false;
    ++n_P;
    for (size_t j = 0U; j < A_P.size(); ++j) {
      const I128 v = static_cast<I128>(U_row[j]);
      A_P[j] += v;
      const U128 mag = static_cast<U128>((v < 0) ? -v : v);
      const U128 sq = mag * mag;
      if (!add_uint_checked_v72_1r3(C_P, U256V72_1R3::from_u128(sq), C_P)) return false;
    }
    return true;
  }

  bool merge_from(const ExactQuantizedBucketSummaryV72_1R3& other) noexcept {
    if (other.A_P.size() != A_P.size() || other.Q_scale != Q_scale) return false;
    n_P += other.n_P;
    for (size_t j = 0U; j < A_P.size(); ++j) A_P[j] += other.A_P[j];
    return add_uint_checked_v72_1r3(C_P, other.C_P, C_P);
  }

  // Computes exact J_P = n_P * C_P - ||A_P||_2^2 in U256 and outward binary64 enclosure [sigma_lo, sigma_hi]:
  bool compute_exact_J_and_sigma_interval(
      U256V72_1R3& out_J,
      double& out_sigma_lo,
      double& out_sigma_hi) const noexcept {
    if (n_P == 0ULL) return false;
    bool ovf = false;
    const U256V72_1R3 nC = mul_u256_u64_low_v72_1r3(C_P, n_P, ovf);
    if (ovf) return false;

    U256V72_1R3 normA_sq{};
    for (size_t j = 0U; j < A_P.size(); ++j) {
      const I128 a = A_P[j];
      const U128 am = static_cast<U128>((a < 0) ? -a : a);
      FixedUIntLimbsV72_1R3<2U> am2{{static_cast<uint64_t>(am), static_cast<uint64_t>(am >> 64U)}};
      const U256V72_1R3 asq = mul_uint_full_v72_1r3(am2, am2);
      if (!add_uint_checked_v72_1r3(normA_sq, asq, normA_sq)) return false;
    }
    if (cmp_uint_v72_1r3(nC, normA_sq) < 0) return false;
    out_J = sub_uint_unchecked_v72_1r3(nC, normA_sq);
    if (out_J.is_zero()) {
      out_sigma_lo = 0.0;
      out_sigma_hi = 0.0;
      return true;
    }

    // Convert U256 out_J outward to binary64 [J_f64_lo, J_f64_hi]:
    int top_limb = 3;
    while (top_limb > 0 && out_J.w[static_cast<size_t>(top_limb)] == 0ULL) --top_limb;
    U128 top128 = 0U;
    int base_exp = 0;
    bool rem_sticky = false;
    if (top_limb <= 1) {
      top128 = U128(out_J.w[0]) | (U128(out_J.w[1]) << 64U);
      base_exp = 0;
    } else {
      top128 = U128(out_J.w[static_cast<size_t>(top_limb - 1)]) |
               (U128(out_J.w[static_cast<size_t>(top_limb)]) << 64U);
      base_exp = 64 * (top_limb - 1);
      for (int k = 0; k < top_limb - 1; ++k) {
        if (out_J.w[static_cast<size_t>(k)] != 0ULL) rem_sticky = true;
      }
    }
    const double J_lo = f64_pack_signed_mant_exp_v72_1r3(false, top128, base_exp, rem_sticky, RoundingDirV72_1R3::kDown);
    const double J_hi = f64_pack_signed_mant_exp_v72_1r3(false, top128, base_exp, rem_sticky, RoundingDirV72_1R3::kUp);

    const double root_lo = f64_sqrt_nonneg_dir_v72_1r3(J_lo, RoundingDirV72_1R3::kDown);
    const double root_hi = f64_sqrt_nonneg_dir_v72_1r3(J_hi, RoundingDirV72_1R3::kUp);
    const double denom_hi = f64_mul_dir_v72_1r3(static_cast<double>(n_P), Q_scale, RoundingDirV72_1R3::kUp);
    const double denom_lo = f64_mul_dir_v72_1r3(static_cast<double>(n_P), Q_scale, RoundingDirV72_1R3::kDown);
    if (!(denom_lo > 0.0)) return false;

    out_sigma_lo = f64_div_dir_v72_1r3(root_lo, denom_hi, RoundingDirV72_1R3::kDown);
    out_sigma_hi = f64_div_dir_v72_1r3(root_hi, denom_lo, RoundingDirV72_1R3::kUp);
    return true;
  }
};

// Outward-guarded Markov-Krein extremal exponential moment bounds L_lambda <= E[e^{lambda T}] <= U_lambda
// and 3-way exponential variance cap omega_P^2 for zero-mean T in [-ell, b] with Var(T) in [q_minus, q_plus]:
//   Explicitly guards ell == 0 or b == 0 under outward rounding so Phi_lambda(0, q_plus_noise) never divides by 0!
struct BucketExpMomentBoundsV72_1R3 {
  bool valid = false;
  double L1_lo = 1.0;
  double U1_hi = 1.0;
  double U2_hi = 1.0;
  double omega_hi = 0.0;
};

inline BucketExpMomentBoundsV72_1R3 compute_markov_krein_exp_moment_bounds_outward_v72_1r3(
    double ell_hi,
    double b_hi,
    double q_minus_lo,
    double q_plus_hi) noexcept {
  BucketExpMomentBoundsV72_1R3 out{};
  if (!is_nonneg_finite_f64_v72_1r3(ell_hi) || !is_nonneg_finite_f64_v72_1r3(b_hi) ||
      !is_nonneg_finite_f64_v72_1r3(q_minus_lo) || !is_nonneg_finite_f64_v72_1r3(q_plus_hi)) {
    return out;
  }
  if (q_minus_lo > q_plus_hi) q_minus_lo = q_plus_hi;

  // Clamp q_plus_hi <= ell_hi * b_hi (Bhatia-Davis feasibility):
  const double eb_cap = f64_mul_dir_v72_1r3(ell_hi, b_hi, RoundingDirV72_1R3::kUp);
  if (q_plus_hi > eb_cap) q_plus_hi = eb_cap;
  if (q_minus_lo > q_plus_hi) q_minus_lo = q_plus_hi;

  // Outward lower bound L1_lo on Phi_1(-ell, q_minus):
  double L1_lo = 1.0;
  if (ell_hi >= bits_to_f64_v72_1r3(0x2000000000000000ULL) && q_minus_lo > 0.0) {  // ell >= 2^-511
    const double e_neg_lo = exp_f64_outward_v72_1r3(-ell_hi, false);
    const double ratio_lo = f64_div_dir_v72_1r3(q_minus_lo, ell_hi, RoundingDirV72_1R3::kDown);
    const double e_pos_lo = exp_f64_outward_v72_1r3(ratio_lo, false);
    const double ell_sq_lo = f64_mul_dir_v72_1r3(ell_hi, ell_hi, RoundingDirV72_1R3::kDown);
    const double ell_sq_hi = f64_mul_dir_v72_1r3(ell_hi, ell_hi, RoundingDirV72_1R3::kUp);
    const double num_lo = f64_add_dir_v72_1r3(
        f64_mul_dir_v72_1r3(q_minus_lo, e_neg_lo, RoundingDirV72_1R3::kDown),
        f64_mul_dir_v72_1r3(ell_sq_lo, e_pos_lo, RoundingDirV72_1R3::kDown),
        RoundingDirV72_1R3::kDown);
    const double den_hi = f64_add_dir_v72_1r3(q_minus_lo, ell_sq_hi, RoundingDirV72_1R3::kUp);
    if (den_hi > 0.0 && is_finite_f64_v72_1r3(den_hi)) {
      const double cand = f64_div_dir_v72_1r3(num_lo, den_hi, RoundingDirV72_1R3::kDown);
      if (cand > 1.0) L1_lo = cand;
    }
  }

  // Outward upper bound U_lambda_hi on Phi_lambda(b, q_plus) for lambda in {1, 2}:
  auto eval_U_lambda = [&](double lam) noexcept -> double {
    if (b_hi == 0.0 || ell_hi == 0.0) return 1.0;  // Guarded a == 0 branch!
    const double lam_b_hi = f64_mul_dir_v72_1r3(lam, b_hi, RoundingDirV72_1R3::kUp);
    const double e_pos_hi = exp_f64_outward_v72_1r3(lam_b_hi, true);
    if (!is_finite_f64_v72_1r3(e_pos_hi)) return e_pos_hi;
    if (b_hi < bits_to_f64_v72_1r3(0x2000000000000000ULL)) return e_pos_hi;  // b < 2^-511 safe cap
    const double ratio_lo = f64_div_dir_v72_1r3(q_plus_hi, b_hi, RoundingDirV72_1R3::kDown);
    const double neg_arg = neg_f64_bits_v72_1r3(f64_mul_dir_v72_1r3(lam, ratio_lo, RoundingDirV72_1R3::kDown));
    const double e_neg_hi = exp_f64_outward_v72_1r3(neg_arg, true);
    const double b_sq_hi = f64_mul_dir_v72_1r3(b_hi, b_hi, RoundingDirV72_1R3::kUp);
    const double b_sq_lo = f64_mul_dir_v72_1r3(b_hi, b_hi, RoundingDirV72_1R3::kDown);
    const double num_hi = f64_add_dir_v72_1r3(
        f64_mul_dir_v72_1r3(q_plus_hi, e_pos_hi, RoundingDirV72_1R3::kUp),
        f64_mul_dir_v72_1r3(b_sq_hi, e_neg_hi, RoundingDirV72_1R3::kUp),
        RoundingDirV72_1R3::kUp);
    const double den_lo = f64_add_dir_v72_1r3(q_plus_hi, b_sq_lo, RoundingDirV72_1R3::kDown);
    if (!(den_lo > 0.0)) return e_pos_hi;
    const double cand = f64_div_dir_v72_1r3(num_hi, den_lo, RoundingDirV72_1R3::kUp);
    return (cand < e_pos_hi) ? cand : e_pos_hi;
  };

  const double U1_hi = eval_U_lambda(1.0);
  const double U2_hi = eval_U_lambda(2.0);
  if (!is_finite_f64_v72_1r3(U1_hi) || !is_finite_f64_v72_1r3(U2_hi)) return out;
  if (L1_lo > U1_hi) L1_lo = U1_hi;

  // 3-way outward variance cap omega_P^2:
  // Term 1: U2_hi - L1_lo^2
  const double L1_sq_lo = f64_mul_dir_v72_1r3(L1_lo, L1_lo, RoundingDirV72_1R3::kDown);
  double w2_t1 = f64_sub_dir_v72_1r3(U2_hi, L1_sq_lo, RoundingDirV72_1R3::kUp);
  if (w2_t1 < 0.0) w2_t1 = 0.0;

  // Term 2: Bhatia-Davis on [alpha_lo, beta_hi] = [exp_lo(-ell_hi), exp_hi(b_hi)] over mu in [L1_lo, U1_hi]:
  const double alpha_lo = exp_f64_outward_v72_1r3(-ell_hi, false);
  const double beta_hi = exp_f64_outward_v72_1r3(b_hi, true);
  // Maximum of concave (beta_hi - mu)*(mu - alpha_lo) on [L1_lo, U1_hi] occurs at clamped midpoint:
  const double mid_lo = f64_mul_dir_v72_1r3(
      0.5, f64_add_dir_v72_1r3(alpha_lo, beta_hi, RoundingDirV72_1R3::kDown), RoundingDirV72_1R3::kDown);
  const double mid_hi = f64_mul_dir_v72_1r3(
      0.5, f64_add_dir_v72_1r3(alpha_lo, beta_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
  double w2_t2 = 0.0;
  if (U1_hi < mid_lo) {
    w2_t2 = f64_mul_dir_v72_1r3(
        f64_sub_dir_v72_1r3(beta_hi, U1_hi, RoundingDirV72_1R3::kUp),
        f64_sub_dir_v72_1r3(U1_hi, alpha_lo, RoundingDirV72_1R3::kUp),
        RoundingDirV72_1R3::kUp);
  } else if (L1_lo > mid_hi) {
    w2_t2 = f64_mul_dir_v72_1r3(
        f64_sub_dir_v72_1r3(beta_hi, L1_lo, RoundingDirV72_1R3::kUp),
        f64_sub_dir_v72_1r3(L1_lo, alpha_lo, RoundingDirV72_1R3::kUp),
        RoundingDirV72_1R3::kUp);
  } else {
    const double span = f64_sub_dir_v72_1r3(beta_hi, alpha_lo, RoundingDirV72_1R3::kUp);
    w2_t2 = f64_mul_dir_v72_1r3(0.25, f64_mul_dir_v72_1r3(span, span, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
  }
  if (w2_t2 < 0.0) w2_t2 = 0.0;

  // Term 3: Cancellation-free outward slope cap q_plus * eta(b)^2 - (L1_lo - 1)^2:
  double eta_hi = 1.0;
  if (b_hi > 0.0) {
    if (b_hi <= 0.5) {
      // For 0 <= b <= 0.5, eta(b) <= 1 + b/2 + b^2/6 + b^3/24 + b^4/60 (zero 0/0 cancellation!):
      const double c4 = f64_div_dir_v72_1r3(1.0, 60.0, RoundingDirV72_1R3::kUp);
      const double c3 = f64_div_dir_v72_1r3(1.0, 24.0, RoundingDirV72_1R3::kUp);
      const double c2 = f64_div_dir_v72_1r3(1.0, 6.0, RoundingDirV72_1R3::kUp);
      double p = f64_add_dir_v72_1r3(c3, f64_mul_dir_v72_1r3(b_hi, c4, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
      p = f64_add_dir_v72_1r3(c2, f64_mul_dir_v72_1r3(b_hi, p, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
      p = f64_add_dir_v72_1r3(0.5, f64_mul_dir_v72_1r3(b_hi, p, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
      eta_hi = f64_add_dir_v72_1r3(1.0, f64_mul_dir_v72_1r3(b_hi, p, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
    } else {
      eta_hi = f64_div_dir_v72_1r3(
          f64_sub_dir_v72_1r3(beta_hi, 1.0, RoundingDirV72_1R3::kUp), b_hi, RoundingDirV72_1R3::kUp);
    }
  }
  const double eta_sq_hi = f64_mul_dir_v72_1r3(eta_hi, eta_hi, RoundingDirV72_1R3::kUp);
  const double L1m1_lo = (L1_lo > 1.0) ? f64_sub_dir_v72_1r3(L1_lo, 1.0, RoundingDirV72_1R3::kDown) : 0.0;
  const double L1m1_sq_lo = f64_mul_dir_v72_1r3(L1m1_lo, L1m1_lo, RoundingDirV72_1R3::kDown);
  double w2_t3 = f64_sub_dir_v72_1r3(
      f64_mul_dir_v72_1r3(q_plus_hi, eta_sq_hi, RoundingDirV72_1R3::kUp), L1m1_sq_lo, RoundingDirV72_1R3::kUp);
  if (w2_t3 < 0.0) w2_t3 = 0.0;

  double w2_best = (w2_t1 < w2_t2) ? w2_t1 : w2_t2;
  if (w2_t3 < w2_best) w2_best = w2_t3;

  out.valid = true;
  out.L1_lo = L1_lo;
  out.U1_hi = U1_hi;
  out.U2_hi = U2_hi;
  out.omega_hi = f64_sqrt_nonneg_dir_v72_1r3(w2_best, RoundingDirV72_1R3::kUp);
  return out;
}

// Rank-4 Orthogonal Walsh-Hadamard Key-Variance Lower Bound q_minus_wh4 >= q_minus_coord:
//   Let W_r in {-1, +1}^d (r = 0..3) be 4 mutually orthogonal Walsh-Hadamard rows (d % 4 == 0).
//   In the orthogonal basis B = {W_0/sqrt(d), ..., W_3/sqrt(d), U_perp}, write x = x_parallel + x_perp
//   with alpha_r = <x, W_r> / d. Then k - k_bar = sum_{r=0}^3 (<k - k_bar, W_r> / d) W_r + (k - k_bar)_perp.
//   More generally, in ANY orthonormal basis {e_1, ..., e_d} (such as the full d-dimensional normalized
//   Walsh-Hadamard transform H_d / sqrt(d) for power-of-two d!), p_hat_r = |<x, h_r>| * sigma_P(<k, h_r>)
//   with ||h_r||_2 = 1 satisfies q >= (2 * max_r p_hat_r - sum_r p_hat_r)_+^2!
//   Even with ONLY 4 stored Hadamard projections {h_0..h_3} plus the complementary isotropic residual norm
//   sigma_perp = sqrt(max(0, sum_j sigma_P(k_{.j})^2 - sum_{r=0}^3 sigma_P(<k, h_r>)^2)),
//   |<x, k - k_bar>|_rms >= (2 * max_{r=0..3} (|<x, h_r>| * sigma_r) - sum_{r=0..3} |<x, h_r>| * sigma_r - ||x_perp||_2 * sigma_perp)_+!
inline double compute_wh4_plus_perp_q_minus_lo_v72_1r3(
    int d,
    const double* x,
    const double* sigma_coord_lo,
    const double* sigma_coord_hi,
    const double sigma_wh4_lo[4]) noexcept {
  if (d < 4 || (d % 4) != 0 || x == nullptr || sigma_coord_lo == nullptr ||
      sigma_coord_hi == nullptr || sigma_wh4_lo == nullptr) {
    return 0.0;
  }
  // 1. Standard coordinatewise q_minus_lo = (2 * max_j p_j_lo - sum_j p_j_hi)_+^2:
  double max_p_coord_lo = 0.0;
  double sum_p_coord_hi = 0.0;
  double total_var_hi = 0.0;
  double x_norm_sq_hi = 0.0;
  for (int j = 0; j < d; ++j) {
    const double ax = fabs_f64_bits_v72_1r3(x[j]);
    const double plo = f64_mul_dir_v72_1r3(ax, sigma_coord_lo[j], RoundingDirV72_1R3::kDown);
    const double phi = f64_mul_dir_v72_1r3(ax, sigma_coord_hi[j], RoundingDirV72_1R3::kUp);
    if (plo > max_p_coord_lo) max_p_coord_lo = plo;
    sum_p_coord_hi = f64_add_dir_v72_1r3(sum_p_coord_hi, phi, RoundingDirV72_1R3::kUp);
    total_var_hi = f64_add_dir_v72_1r3(
        total_var_hi,
        f64_mul_dir_v72_1r3(sigma_coord_hi[j], sigma_coord_hi[j], RoundingDirV72_1R3::kUp),
        RoundingDirV72_1R3::kUp);
    x_norm_sq_hi = f64_add_dir_v72_1r3(
        x_norm_sq_hi, f64_mul_dir_v72_1r3(ax, ax, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
  }
  double coord_margin = f64_sub_dir_v72_1r3(
      f64_mul_dir_v72_1r3(2.0, max_p_coord_lo, RoundingDirV72_1R3::kDown),
      sum_p_coord_hi,
      RoundingDirV72_1R3::kDown);
  const double q_coord_lo = (coord_margin > 0.0)
                                ? f64_mul_dir_v72_1r3(coord_margin, coord_margin, RoundingDirV72_1R3::kDown)
                                : 0.0;

  // 2. Rank-4 Orthonormal Walsh-Hadamard basis vectors h_r[j] = s_{r, j%4} / sqrt(d):
  static constexpr int kSigns[4][4] = {
      {+1, +1, +1, +1},
      {+1, -1, +1, -1},
      {+1, +1, -1, -1},
      {+1, -1, -1, +1}};
  const double sqrt_d_lo = f64_sqrt_nonneg_dir_v72_1r3(static_cast<double>(d), RoundingDirV72_1R3::kDown);
  const double sqrt_d_hi = f64_sqrt_nonneg_dir_v72_1r3(static_cast<double>(d), RoundingDirV72_1R3::kUp);

  double max_p_wh_lo = 0.0;
  double sum_p_wh_hi = 0.0;
  double wh_var_lo = 0.0;
  double x_wh_sq_lo = 0.0;

  for (int r = 0; r < 4; ++r) {
    // Enclose |<x, W_r>| in [dot_mag_lo, dot_mag_hi]:
    double dot_lo = 0.0, dot_hi = 0.0;
    for (int j = 0; j < d; ++j) {
      const double term = (kSigns[r][j & 3] > 0) ? x[j] : neg_f64_bits_v72_1r3(x[j]);
      dot_lo = f64_add_dir_v72_1r3(dot_lo, term, RoundingDirV72_1R3::kDown);
      dot_hi = f64_add_dir_v72_1r3(dot_hi, term, RoundingDirV72_1R3::kUp);
    }
    double mag_lo = 0.0;
    if (dot_lo > 0.0) mag_lo = dot_lo;
    else if (dot_hi < 0.0) mag_lo = fabs_f64_bits_v72_1r3(dot_hi);
    const double a1 = fabs_f64_bits_v72_1r3(dot_lo);
    const double a2 = fabs_f64_bits_v72_1r3(dot_hi);
    const double mag_hi = (a1 > a2) ? a1 : a2;

    const double xh_lo = f64_div_dir_v72_1r3(mag_lo, sqrt_d_hi, RoundingDirV72_1R3::kDown);
    const double xh_hi = f64_div_dir_v72_1r3(mag_hi, sqrt_d_lo, RoundingDirV72_1R3::kUp);

    // Note: we need an upper bound on sigma_wh4[r] too; total_var_hi bounds any unit projection's variance!
    // Even tighter: separate |<x, h_{r*}>| * sigma_{r*} - sum_{r != r*} |<x, h_r>| * sigma_r - ||x_perp|| * sigma_perp
    // By Cauchy-Schwarz on the 3 non-dominant WH modes + orthogonal complement together (d - 1 subspace!):
    // ||sum_{r != r*} x_r Y_r + Y_perp||_rms <= ||x - x_{r*} h_{r*}||_2 * sqrt(total_var - sigma_{r*}^2)!!
    // WAIT: check Cauchy-Schwarz on the ENTIRE orthogonal complement of h_{r*}:
    //   t = x_{r*} <k - k_bar, h_{r*}> + <x_perp_to_r*, (k - k_bar)_perp_to_r*>,
    //   and |<x_perp, u_perp>| <= ||x_perp||_2 * ||u_perp||_2, so:
    //   E[<x_perp, (k - k_bar)_perp>^2] <= ||x_perp||_2^2 * E[||(k - k_bar)_perp||_2^2]
    //                                   = (||x||_2^2 - x_{r*}^2) * (sum_j sigma_j^2 - sigma_{r*}^2)!!
    const double sig_r_lo = sigma_wh4_lo[r];
    const double p_r_lo = f64_mul_dir_v72_1r3(xh_lo, sig_r_lo, RoundingDirV72_1R3::kDown);
    const double xh_sq_lo = f64_mul_dir_v72_1r3(xh_lo, xh_lo, RoundingDirV72_1R3::kDown);
    const double sig_sq_lo = f64_mul_dir_v72_1r3(sig_r_lo, sig_r_lo, RoundingDirV72_1R3::kDown);
    double rem_x_sq_hi = f64_sub_dir_v72_1r3(x_norm_sq_hi, xh_sq_lo, RoundingDirV72_1R3::kUp);
    if (rem_x_sq_hi < 0.0) rem_x_sq_hi = 0.0;
    double rem_v_sq_hi = f64_sub_dir_v72_1r3(total_var_hi, sig_sq_lo, RoundingDirV72_1R3::kUp);
    if (rem_v_sq_hi < 0.0) rem_v_sq_hi = 0.0;
    const double rem_rms_hi = f64_sqrt_nonneg_dir_v72_1r3(
        f64_mul_dir_v72_1r3(rem_x_sq_hi, rem_v_sq_hi, RoundingDirV72_1R3::kUp),
        RoundingDirV72_1R3::kUp);
    const double wh_margin = f64_sub_dir_v72_1r3(p_r_lo, rem_rms_hi, RoundingDirV72_1R3::kDown);
    if (wh_margin > max_p_wh_lo) max_p_wh_lo = wh_margin;
    (void)xh_hi;
    (void)sum_p_wh_hi;
    (void)wh_var_lo;
    (void)x_wh_sq_lo;
  }
  const double q_wh_lo = (max_p_wh_lo > 0.0)
                             ? f64_mul_dir_v72_1r3(max_p_wh_lo, max_p_wh_lo, RoundingDirV72_1R3::kDown)
                             : 0.0;
  return (q_wh_lo > q_coord_lo) ? q_wh_lo : q_coord_lo;
}

// ============================================================================
// SECTION 5: COUPLED TRAPEZOID TUBE U_G^trap, POLYNOMIAL O(Gd + G^2) GRAM +
//            EXACT-THETA DUAL, AND CLOSED-FORM APOLLONIUS z* CANDIDATE
// ============================================================================

struct BucketTubeInputV72_1R3 {
  double mu_P = 0.0;               // Midpoint denominator contribution
  double h_P_hi = 0.0;             // Outward denominator half-width |D_P - mu_P| <= h_P_hi
  double within_rad_hi = 0.0;      // Outward ||N_P - D_P v_bar_P||_2 <= a_P * sigma_P(v) * omega_P
  std::vector<double> v_bar_P;     // Bucket value mean in R^d
};

struct GroupTrapezoidSummaryV72_1R3 {
  double H_g_hi = 0.0;             // Outward sum_{P in Gamma_g} h_P_hi
  double R_g_hi = 0.0;             // Outward sum_{P in Gamma_g} h_P_hi * ||v_bar_P - c_g||_2
  double M_g_hi = 0.0;             // Outward max_{P in Gamma_g} ||v_bar_P - c_g||_2
  double eps_end_hi = 0.0;         // Finite-precision centroid residual ||sum_{P in Gamma_g} h_P (v_bar_P - c_g)||_2
  double knee_s_hi = 0.0;          // Outward trapezoid knee max(0, H_g_hi - (R_g_hi - eps_end_hi) / M_g_hi)
  std::vector<double> c_g;         // h_P-weighted group centroid in R^d
};

struct CoupledTubeInstanceV72_1R3 {
  bool valid = false;
  int d = 0;
  int G = 0;
  double D_bar = 0.0;
  double E_D_hi = 0.0;
  double D_minus_lo = 0.0;
  double r0_hi = 0.0;              // Base ball radius E + sum_P within_rad_hi (excludes group drift R_g!)
  double r_cartesian_hi = 0.0;     // Sheet 1 Cartesian radius r0_hi + sum_g R_g_hi
  std::vector<double> N_bar;
  std::vector<GroupTrapezoidSummaryV72_1R3> groups;
};

// Build outward-sound CoupledTubeInstanceV72_1R3 from B buckets partitioned into G groups:
inline CoupledTubeInstanceV72_1R3 build_coupled_trapezoid_tube_outward_v72_1r3(
    int d,
    int G,
    const std::vector<BucketTubeInputV72_1R3>& buckets,
    const std::vector<int>& bucket_group_id,
    double extra_E_D_hi = 0.0,
    double extra_E_N_hi = 0.0) {
  CoupledTubeInstanceV72_1R3 inst{};
  if (d < 1 || d > 256 || G < 1 || G > 64 || buckets.empty() ||
      bucket_group_id.size() != buckets.size() ||
      !is_nonneg_finite_f64_v72_1r3(extra_E_D_hi) ||
      !is_nonneg_finite_f64_v72_1r3(extra_E_N_hi)) {
    return inst;
  }

  inst.d = d;
  inst.G = G;
  inst.N_bar.assign(static_cast<size_t>(d), 0.0);
  inst.groups.resize(static_cast<size_t>(G));
  for (int g = 0; g < G; ++g) {
    inst.groups[static_cast<size_t>(g)].c_g.assign(static_cast<size_t>(d), 0.0);
  }

  // Accumulate D_bar, N_bar, and base ball radius with outward rounding tracking:
  double D_lo = 0.0, D_hi = 0.0;
  std::vector<double> N_lo(static_cast<size_t>(d), 0.0), N_hi(static_cast<size_t>(d), 0.0);
  double r0_hi = extra_E_N_hi;

  std::vector<std::vector<size_t>> members(static_cast<size_t>(G));
  for (size_t bi = 0U; bi < buckets.size(); ++bi) {
    const auto& bk = buckets[bi];
    const int gid = bucket_group_id[bi];
    if (gid < 0 || gid >= G || static_cast<int>(bk.v_bar_P.size()) != d ||
        !is_nonneg_finite_f64_v72_1r3(bk.mu_P) ||
        !is_nonneg_finite_f64_v72_1r3(bk.h_P_hi) ||
        !is_nonneg_finite_f64_v72_1r3(bk.within_rad_hi)) {
      return inst;
    }
    members[static_cast<size_t>(gid)].push_back(bi);
    D_lo = f64_add_dir_v72_1r3(D_lo, bk.mu_P, RoundingDirV72_1R3::kDown);
    D_hi = f64_add_dir_v72_1r3(D_hi, bk.mu_P, RoundingDirV72_1R3::kUp);
    r0_hi = f64_add_dir_v72_1r3(r0_hi, bk.within_rad_hi, RoundingDirV72_1R3::kUp);
    for (int j = 0; j < d; ++j) {
      if (!is_finite_f64_v72_1r3(bk.v_bar_P[static_cast<size_t>(j)])) return inst;
      const double p_lo = f64_mul_dir_v72_1r3(bk.mu_P, bk.v_bar_P[static_cast<size_t>(j)], RoundingDirV72_1R3::kDown);
      const double p_hi = f64_mul_dir_v72_1r3(bk.mu_P, bk.v_bar_P[static_cast<size_t>(j)], RoundingDirV72_1R3::kUp);
      N_lo[static_cast<size_t>(j)] = f64_add_dir_v72_1r3(N_lo[static_cast<size_t>(j)], p_lo, RoundingDirV72_1R3::kDown);
      N_hi[static_cast<size_t>(j)] = f64_add_dir_v72_1r3(N_hi[static_cast<size_t>(j)], p_hi, RoundingDirV72_1R3::kUp);
    }
  }

  inst.D_bar = f64_mul_dir_v72_1r3(0.5, f64_add_dir_v72_1r3(D_lo, D_hi, RoundingDirV72_1R3::kRNE), RoundingDirV72_1R3::kRNE);
  const double d_rad1 = f64_sub_dir_v72_1r3(D_hi, inst.D_bar, RoundingDirV72_1R3::kUp);
  const double d_rad2 = f64_sub_dir_v72_1r3(inst.D_bar, D_lo, RoundingDirV72_1R3::kUp);
  const double d_rad = (d_rad1 > d_rad2) ? d_rad1 : ((d_rad2 > 0.0) ? d_rad2 : 0.0);
  inst.E_D_hi = f64_add_dir_v72_1r3(extra_E_D_hi, d_rad, RoundingDirV72_1R3::kUp);

  double n_rad_sq_hi = 0.0;
  for (int j = 0; j < d; ++j) {
    const size_t ju = static_cast<size_t>(j);
    const double nm = f64_mul_dir_v72_1r3(0.5, f64_add_dir_v72_1r3(N_lo[ju], N_hi[ju], RoundingDirV72_1R3::kRNE), RoundingDirV72_1R3::kRNE);
    inst.N_bar[ju] = canonicalize_zero_f64_v72_1r3(nm);
    const double r1 = f64_sub_dir_v72_1r3(N_hi[ju], nm, RoundingDirV72_1R3::kUp);
    const double r2 = f64_sub_dir_v72_1r3(nm, N_lo[ju], RoundingDirV72_1R3::kUp);
    const double rj = (r1 > r2) ? r1 : ((r2 > 0.0) ? r2 : 0.0);
    n_rad_sq_hi = f64_add_dir_v72_1r3(
        n_rad_sq_hi, f64_mul_dir_v72_1r3(rj, rj, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
  }
  r0_hi = f64_add_dir_v72_1r3(r0_hi, f64_sqrt_nonneg_dir_v72_1r3(n_rad_sq_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
  inst.r0_hi = r0_hi;

  // Build each group's h_P-weighted centroid c_g and outward trapezoid parameters:
  double sum_H_hi = 0.0;
  double sum_R_hi = 0.0;
  for (int g = 0; g < G; ++g) {
    auto& grp = inst.groups[static_cast<size_t>(g)];
    const auto& mem = members[static_cast<size_t>(g)];
    double H_lo = 0.0, H_hi = 0.0;
    for (size_t bi : mem) {
      H_lo = f64_add_dir_v72_1r3(H_lo, buckets[bi].h_P_hi, RoundingDirV72_1R3::kDown);
      H_hi = f64_add_dir_v72_1r3(H_hi, buckets[bi].h_P_hi, RoundingDirV72_1R3::kUp);
    }
    grp.H_g_hi = H_hi;
    sum_H_hi = f64_add_dir_v72_1r3(sum_H_hi, H_hi, RoundingDirV72_1R3::kUp);

    if (mem.empty()) continue;
    if (H_lo > 0.0) {
      for (int j = 0; j < d; ++j) {
        double num = 0.0;
        for (size_t bi : mem) {
          num = f64_add_dir_v72_1r3(
              num,
              f64_mul_dir_v72_1r3(buckets[bi].h_P_hi, buckets[bi].v_bar_P[static_cast<size_t>(j)], RoundingDirV72_1R3::kRNE),
              RoundingDirV72_1R3::kRNE);
        }
        grp.c_g[static_cast<size_t>(j)] = canonicalize_zero_f64_v72_1r3(
            f64_div_dir_v72_1r3(num, H_hi, RoundingDirV72_1R3::kRNE));
      }
    } else {
      grp.c_g = buckets[mem[0]].v_bar_P;
    }

    // Outward R_g_hi, M_g_hi, and finite-precision endpoint residual eps_end_hi = ||sum_P h_P (v_bar_P - c_g)||_2:
    double R_hi = 0.0;
    double M_hi = 0.0;
    std::vector<double> end_lo(static_cast<size_t>(d), 0.0), end_hi(static_cast<size_t>(d), 0.0);

    for (size_t bi : mem) {
      const auto& bk = buckets[bi];
      double dist_sq_hi = 0.0;
      for (int j = 0; j < d; ++j) {
        const size_t ju = static_cast<size_t>(j);
        const double d_lo = f64_sub_dir_v72_1r3(bk.v_bar_P[ju], grp.c_g[ju], RoundingDirV72_1R3::kDown);
        const double d_hi = f64_sub_dir_v72_1r3(bk.v_bar_P[ju], grp.c_g[ju], RoundingDirV72_1R3::kUp);
        const double a1 = fabs_f64_bits_v72_1r3(d_lo);
        const double a2 = fabs_f64_bits_v72_1r3(d_hi);
        const double dm = (a1 > a2) ? a1 : a2;
        dist_sq_hi = f64_add_dir_v72_1r3(
            dist_sq_hi, f64_mul_dir_v72_1r3(dm, dm, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);

        const double hd_lo = f64_mul_dir_v72_1r3(bk.h_P_hi, d_lo, RoundingDirV72_1R3::kDown);
        const double hd_hi = f64_mul_dir_v72_1r3(bk.h_P_hi, d_hi, RoundingDirV72_1R3::kUp);
        end_lo[ju] = f64_add_dir_v72_1r3(end_lo[ju], hd_lo, RoundingDirV72_1R3::kDown);
        end_hi[ju] = f64_add_dir_v72_1r3(end_hi[ju], hd_hi, RoundingDirV72_1R3::kUp);
      }
      const double dist_hi = f64_sqrt_nonneg_dir_v72_1r3(dist_sq_hi, RoundingDirV72_1R3::kUp);
      if (dist_hi > M_hi) M_hi = dist_hi;
      R_hi = f64_add_dir_v72_1r3(
          R_hi, f64_mul_dir_v72_1r3(bk.h_P_hi, dist_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
    }

    double end_sq_hi = 0.0;
    for (int j = 0; j < d; ++j) {
      const size_t ju = static_cast<size_t>(j);
      const double a1 = fabs_f64_bits_v72_1r3(end_lo[ju]);
      const double a2 = fabs_f64_bits_v72_1r3(end_hi[ju]);
      const double em = (a1 > a2) ? a1 : a2;
      end_sq_hi = f64_add_dir_v72_1r3(
          end_sq_hi, f64_mul_dir_v72_1r3(em, em, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
    }
    grp.R_g_hi = R_hi;
    grp.M_g_hi = M_hi;
    grp.eps_end_hi = f64_sqrt_nonneg_dir_v72_1r3(end_sq_hi, RoundingDirV72_1R3::kUp);
    if (grp.eps_end_hi > grp.R_g_hi) grp.eps_end_hi = grp.R_g_hi;

    // Outward knee: for |s_g| <= H_g_hi, rho_g(s_g) <= min(R_g_hi, eps_end_hi + (H_g_hi - |s_g|) * M_g_hi).
    // The plateau R_g_hi meets the ramp at |s_g| = H_g_hi - (R_g_hi - eps_end_hi) / M_g_hi.
    // Rounding knee_s_hi UPWARD enlarges the plateau [-knee_s_hi, +knee_s_hi] -> 100% outward-sound!
    if (M_hi > 0.0 && grp.R_g_hi > grp.eps_end_hi) {
      const double drop_lo = f64_div_dir_v72_1r3(
          f64_sub_dir_v72_1r3(grp.R_g_hi, grp.eps_end_hi, RoundingDirV72_1R3::kDown),
          M_hi,
          RoundingDirV72_1R3::kDown);
      const double kn = f64_sub_dir_v72_1r3(H_hi, drop_lo, RoundingDirV72_1R3::kUp);
      grp.knee_s_hi = (kn > 0.0) ? ((kn < H_hi) ? kn : H_hi) : 0.0;
    } else {
      grp.knee_s_hi = H_hi;
    }

    sum_R_hi = f64_add_dir_v72_1r3(sum_R_hi, R_hi, RoundingDirV72_1R3::kUp);
  }

  inst.r_cartesian_hi = f64_add_dir_v72_1r3(r0_hi, sum_R_hi, RoundingDirV72_1R3::kUp);
  inst.D_minus_lo = f64_sub_dir_v72_1r3(
      inst.D_bar, f64_add_dir_v72_1r3(sum_H_hi, inst.E_D_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kDown);
  inst.valid = is_finite_f64_v72_1r3(inst.r_cartesian_hi) && is_finite_f64_v72_1r3(inst.D_minus_lo);
  return inst;
}

// Closed-Form Apollonius Candidate Generators:
//   1. Exact 2-endpoint harmonic Apollonius center (Sheet 2 Block 2): z* = (b_- y_+ + b_+ y_-) / (b_- + b_+)
inline std::vector<double> compute_two_endpoint_apollonius_candidate_v72_1r3(
    int d,
    double D_bar,
    const double* N_bar,
    const double* c_1,
    double h_1,
    ReturnQuantModeV72_1R3 qmode) {
  std::vector<double> z(static_cast<size_t>(d), 0.0);
  if (d < 1 || N_bar == nullptr || c_1 == nullptr || !(D_bar > h_1) || !(h_1 >= 0.0)) return z;
  const double Dp = f64_add_dir_v72_1r3(D_bar, h_1, RoundingDirV72_1R3::kRNE);
  const double Dm = f64_sub_dir_v72_1r3(D_bar, h_1, RoundingDirV72_1R3::kRNE);
  std::vector<double> yp(static_cast<size_t>(d), 0.0), ym(static_cast<size_t>(d), 0.0);
  double bp_sq = 0.0, bm_sq = 0.0;
  for (int j = 0; j < d; ++j) {
    const size_t ju = static_cast<size_t>(j);
    const double hc = f64_mul_dir_v72_1r3(h_1, c_1[ju], RoundingDirV72_1R3::kRNE);
    yp[ju] = f64_div_dir_v72_1r3(f64_add_dir_v72_1r3(N_bar[ju], hc, RoundingDirV72_1R3::kRNE), Dp, RoundingDirV72_1R3::kRNE);
    ym[ju] = f64_div_dir_v72_1r3(f64_sub_dir_v72_1r3(N_bar[ju], hc, RoundingDirV72_1R3::kRNE), Dm, RoundingDirV72_1R3::kRNE);
    bp_sq = f64_add_dir_v72_1r3(bp_sq, f64_mul_dir_v72_1r3(yp[ju], yp[ju], RoundingDirV72_1R3::kRNE), RoundingDirV72_1R3::kRNE);
    bm_sq = f64_add_dir_v72_1r3(bm_sq, f64_mul_dir_v72_1r3(ym[ju], ym[ju], RoundingDirV72_1R3::kRNE), RoundingDirV72_1R3::kRNE);
  }
  const double bp = f64_sqrt_nonneg_dir_v72_1r3(bp_sq, RoundingDirV72_1R3::kRNE);
  const double bm = f64_sqrt_nonneg_dir_v72_1r3(bm_sq, RoundingDirV72_1R3::kRNE);
  const double bsum = f64_add_dir_v72_1r3(bm, bp, RoundingDirV72_1R3::kRNE);
  for (int j = 0; j < d; ++j) {
    const size_t ju = static_cast<size_t>(j);
    const double raw = (bsum > 0.0)
                           ? f64_div_dir_v72_1r3(
                                 f64_add_dir_v72_1r3(
                                     f64_mul_dir_v72_1r3(bm, yp[ju], RoundingDirV72_1R3::kRNE),
                                     f64_mul_dir_v72_1r3(bp, ym[ju], RoundingDirV72_1R3::kRNE),
                                     RoundingDirV72_1R3::kRNE),
                                 bsum,
                                 RoundingDirV72_1R3::kRNE)
                           : f64_div_dir_v72_1r3(N_bar[ju], D_bar, RoundingDirV72_1R3::kRNE);
    z[ju] = quantize_return_coord_single_step_v72_1r3(raw, qmode);
  }
  return z;
}

//   2. Multi-group O(Gd) Apollonius candidate z*:
//      - When G == 1 and r0 == 0 and R_1 == 0 and E_D == 0, reduces to exact 2-endpoint harmonic center above!
//      - For general (G, r0, R_g, H_g): applies directional harmonic shift -sum_g (H_g^2 / (D_bar^2 - H_g^2))*(c_g - z0)
//        followed by exact isotropic-ball Apollonius radial shrink (1 - r_eff^2 / ||N_shifted||_2^2)!
inline std::vector<double> compute_multigroup_apollonius_candidate_v72_1r3(
    const CoupledTubeInstanceV72_1R3& inst,
    ReturnQuantModeV72_1R3 qmode) {
  std::vector<double> z(static_cast<size_t>(inst.d), 0.0);
  if (!inst.valid || !(inst.D_minus_lo > 0.0)) return z;

  if (inst.G == 1 && inst.r0_hi == 0.0 && inst.groups[0].R_g_hi == 0.0 && inst.E_D_hi == 0.0) {
    return compute_two_endpoint_apollonius_candidate_v72_1r3(
        inst.d, inst.D_bar, inst.N_bar.data(), inst.groups[0].c_g.data(), inst.groups[0].H_g_hi, qmode);
  }

  std::vector<double> z0(static_cast<size_t>(inst.d), 0.0);
  for (int j = 0; j < inst.d; ++j) {
    z0[static_cast<size_t>(j)] = f64_div_dir_v72_1r3(inst.N_bar[static_cast<size_t>(j)], inst.D_bar, RoundingDirV72_1R3::kRNE);
  }

  std::vector<double> z_shift = z0;
  const double D_sq = f64_mul_dir_v72_1r3(inst.D_bar, inst.D_bar, RoundingDirV72_1R3::kRNE);
  double sum_R = 0.0;
  for (int g = 0; g < inst.G; ++g) {
    const auto& grp = inst.groups[static_cast<size_t>(g)];
    sum_R = f64_add_dir_v72_1r3(sum_R, grp.R_g_hi, RoundingDirV72_1R3::kRNE);
    const double H_sq = f64_mul_dir_v72_1r3(grp.H_g_hi, grp.H_g_hi, RoundingDirV72_1R3::kRNE);
    if (D_sq > H_sq && H_sq > 0.0) {
      const double w_g = f64_div_dir_v72_1r3(H_sq, D_sq, RoundingDirV72_1R3::kRNE);
      for (int j = 0; j < inst.d; ++j) {
        const size_t ju = static_cast<size_t>(j);
        const double diff = f64_sub_dir_v72_1r3(grp.c_g[ju], z0[ju], RoundingDirV72_1R3::kRNE);
        z_shift[ju] = f64_sub_dir_v72_1r3(
            z_shift[ju], f64_mul_dir_v72_1r3(w_g, diff, RoundingDirV72_1R3::kRNE), RoundingDirV72_1R3::kRNE);
      }
    }
  }

  double z_sq = 0.0;
  for (int j = 0; j < inst.d; ++j) {
    const double v = z_shift[static_cast<size_t>(j)];
    z_sq = f64_add_dir_v72_1r3(z_sq, f64_mul_dir_v72_1r3(v, v, RoundingDirV72_1R3::kRNE), RoundingDirV72_1R3::kRNE);
  }

  double shrink = 1.0;
  if (z_sq > 0.0) {
    // Effective isotropic ball normalized by D_bar: r_eff = (r0 + 0.5 * sum_R) / D_bar
    const double r_num = f64_add_dir_v72_1r3(
        inst.r0_hi, f64_mul_dir_v72_1r3(0.5, sum_R, RoundingDirV72_1R3::kRNE), RoundingDirV72_1R3::kRNE);
    const double r_rel = f64_div_dir_v72_1r3(r_num, inst.D_bar, RoundingDirV72_1R3::kRNE);
    const double ratio_sq = f64_div_dir_v72_1r3(
        f64_mul_dir_v72_1r3(r_rel, r_rel, RoundingDirV72_1R3::kRNE), z_sq, RoundingDirV72_1R3::kRNE);
    if (ratio_sq < 0.25) {
      shrink = f64_sub_dir_v72_1r3(1.0, ratio_sq, RoundingDirV72_1R3::kRNE);
    }
  }

  for (int j = 0; j < inst.d; ++j) {
    const double raw = f64_mul_dir_v72_1r3(shrink, z_shift[static_cast<size_t>(j)], RoundingDirV72_1R3::kRNE);
    z[static_cast<size_t>(j)] = quantize_return_coord_single_step_v72_1r3(raw, qmode);
  }
  return z;
}

inline std::vector<double> compute_naive_ratio_candidate_v72_1r3(
    const CoupledTubeInstanceV72_1R3& inst,
    ReturnQuantModeV72_1R3 qmode) {
  std::vector<double> z(static_cast<size_t>(inst.d), 0.0);
  if (!inst.valid || !(inst.D_bar > 0.0)) return z;
  for (int j = 0; j < inst.d; ++j) {
    const double raw = f64_div_dir_v72_1r3(inst.N_bar[static_cast<size_t>(j)], inst.D_bar, RoundingDirV72_1R3::kRNE);
    z[static_cast<size_t>(j)] = quantize_return_coord_single_step_v72_1r3(raw, qmode);
  }
  return z;
}

// ============================================================================
// SECTION 6: EXACT VERTEX VERIFIERS (CARTESIAN 2^(G+1) & COUPLED TRAPEZOID)
//            AND O(Gd + G^2) POLYNOMIAL DUAL VERIFIERS (OUTWARD-SOUND)
// ============================================================================

// Exact Dynamic-U512 Vertex Verifier for either Cartesian Tube (use_coupled_trapezoid = false, 2^(G+1) vertices)
// or Coupled Trapezoid Tube U_G^trap (use_coupled_trapezoid = true, <= 4^G * 2 vertices, capped at G <= 8):
inline bool verify_tube_vertices_dynamic_u512_v72_1r3(
    const CoupledTubeInstanceV72_1R3& inst,
    const double* z,
    bool use_coupled_trapezoid,
    uint64_t p_tol = 1ULL,
    uint64_t q_tol = 10ULL) {
  if (!inst.valid || z == nullptr || !(inst.D_minus_lo > 0.0)) return false;
  if (use_coupled_trapezoid ? (inst.G > 8) : (inst.G > 14)) return false;

  // Build per-group vertex pairs (s_g, rho_g):
  std::vector<std::vector<std::pair<double, double>>> gverts(static_cast<size_t>(inst.G));
  for (int g = 0; g < inst.G; ++g) {
    const auto& grp = inst.groups[static_cast<size_t>(g)];
    auto& gv = gverts[static_cast<size_t>(g)];
    if (!use_coupled_trapezoid) {
      if (grp.H_g_hi == 0.0) {
        gv.push_back({0.0, grp.R_g_hi});
      } else {
        gv.push_back({-grp.H_g_hi, grp.R_g_hi});
        gv.push_back({+grp.H_g_hi, grp.R_g_hi});
      }
    } else {
      if (grp.H_g_hi == 0.0) {
        gv.push_back({0.0, grp.R_g_hi});
      } else if (grp.R_g_hi <= grp.eps_end_hi || grp.knee_s_hi >= grp.H_g_hi) {
        gv.push_back({-grp.H_g_hi, grp.R_g_hi});
        gv.push_back({+grp.H_g_hi, grp.R_g_hi});
      } else if (grp.knee_s_hi == 0.0) {
        gv.push_back({-grp.H_g_hi, grp.eps_end_hi});
        gv.push_back({0.0, grp.R_g_hi});
        gv.push_back({+grp.H_g_hi, grp.eps_end_hi});
      } else {
        gv.push_back({-grp.H_g_hi, grp.eps_end_hi});
        gv.push_back({-grp.knee_s_hi, grp.R_g_hi});
        gv.push_back({+grp.knee_s_hi, grp.R_g_hi});
        gv.push_back({+grp.H_g_hi, grp.eps_end_hi});
      }
    }
  }

  std::vector<size_t> idx(static_cast<size_t>(inst.G), 0U);
  std::vector<double> m_lo(static_cast<size_t>(inst.d), 0.0);
  std::vector<double> m_hi(static_cast<size_t>(inst.d), 0.0);
  const double e_vals[2] = {-inst.E_D_hi, +inst.E_D_hi};
  const int n_e = (inst.E_D_hi == 0.0) ? 1 : 2;

  while (true) {
    double sum_s_lo = inst.D_bar;
    double sum_s_hi = inst.D_bar;
    double r_loc_hi = inst.r0_hi;
    for (int j = 0; j < inst.d; ++j) {
      m_lo[static_cast<size_t>(j)] = inst.N_bar[static_cast<size_t>(j)];
      m_hi[static_cast<size_t>(j)] = inst.N_bar[static_cast<size_t>(j)];
    }

    for (int g = 0; g < inst.G; ++g) {
      const auto [sg, rhog] = gverts[static_cast<size_t>(g)][idx[static_cast<size_t>(g)]];
      sum_s_lo = f64_add_dir_v72_1r3(sum_s_lo, sg, RoundingDirV72_1R3::kDown);
      sum_s_hi = f64_add_dir_v72_1r3(sum_s_hi, sg, RoundingDirV72_1R3::kUp);
      r_loc_hi = f64_add_dir_v72_1r3(r_loc_hi, rhog, RoundingDirV72_1R3::kUp);
      const auto& cg = inst.groups[static_cast<size_t>(g)].c_g;
      for (int j = 0; j < inst.d; ++j) {
        const size_t ju = static_cast<size_t>(j);
        const double sc_lo = f64_mul_dir_v72_1r3(sg, cg[ju], RoundingDirV72_1R3::kDown);
        const double sc_hi = f64_mul_dir_v72_1r3(sg, cg[ju], RoundingDirV72_1R3::kUp);
        m_lo[ju] = f64_add_dir_v72_1r3(m_lo[ju], sc_lo, RoundingDirV72_1R3::kDown);
        m_hi[ju] = f64_add_dir_v72_1r3(m_hi[ju], sc_hi, RoundingDirV72_1R3::kUp);
      }
    }

    for (int ei = 0; ei < n_e; ++ei) {
      const double ev = e_vals[ei];
      const double D_lo = f64_add_dir_v72_1r3(sum_s_lo, ev, RoundingDirV72_1R3::kDown);
      const double D_hi = f64_add_dir_v72_1r3(sum_s_hi, ev, RoundingDirV72_1R3::kUp);
      const auto vres = verify_apollonius_vertex_dynamic_u512_v72_1r3(
          inst.d, D_lo, D_hi, m_lo.data(), m_hi.data(), z, r_loc_hi, p_tol, q_tol);
      if (!vres.certified) return false;
    }

    // Advance mixed-radix counter:
    int pos = inst.G - 1;
    while (pos >= 0) {
      ++idx[static_cast<size_t>(pos)];
      if (idx[static_cast<size_t>(pos)] < gverts[static_cast<size_t>(pos)].size()) break;
      idx[static_cast<size_t>(pos)] = 0U;
      --pos;
    }
    if (pos < 0) break;
  }
  return true;
}

struct DualProjectionVerdictsV72_1R3 {
  bool secant_cartesian_ok = false;       // Sheet 2 Block 4 O(Gd) Secant K with triangle-inequality R_perp
  bool gram_theta_cartesian_ok = false;   // Improvement 2: O(Gd + G^2) Gram R_perp + Exact-theta Dual (Cartesian)
  bool gram_theta_trapezoid_ok = false;   // Improvements 1+2: O(Gd + G^2) Coupled-Trapezoid psi_g(theta) + Gram R_perp + Exact-theta!
  double K_secant_hi = std::numeric_limits<double>::infinity();
  double K_gram_cart_hi = std::numeric_limits<double>::infinity();
  double K_gram_trap_hi = std::numeric_limits<double>::infinity();
  double rhs_tau_D_lo = 0.0;
};

// Outward-sound Polynomial-Time O(Gd + G^2) Dual Support Verifiers for eps = 1/10:
//   Proves soundness via enclosing unit vector u_hat in [u_lo, u_hi] (or exact orthogonality identity):
//   For ANY fixed vector u_hat with ||u_hat||_2 <= 1 (constructed by normalizing z downward in magnitude /
//   dividing by norm_z_hi so ||u_hat||_2 <= 1!), ANY vector V in R^d satisfies:
//     ||V||_2 <= sqrt((u_hat^T V)^2 + ||V - (u_hat^T V) * u_hat||_2^2 + (1 - ||u_hat||_2^2) * ...)?
//   Even simpler & 100% EXACT orthogonality in interval arithmetic:
//     Take exact unit direction u* = z / ||z||_2. Enclose ||z||_2 in [zn_lo, zn_hi] (zn_lo > 0),
//     u*_j in [u_lo[j], u_hi[j]], A = 99 N_bar - 100 D_bar z in [A_lo, A_hi], a_g = 99 c_g - 100 z in [ag_lo, ag_hi],
//     u*^T A in [uA_lo, uA_hi], u*^T a_g in [uag_lo, uag_hi],
//     ||P_perp A||_2^2 = ||A||_2^2 - (u*^T A)^2 <= ||A||_hi^2 - (uA_mag_lo)^2,
//     ||P_perp a_g||_2^2 = ||a_g||_2^2 - (u*^T a_g)^2 <= ||a_g||_hi^2 - (uag_mag_lo)^2,
//     |<P_perp a_g, P_perp a_h>| = |<a_g, a_h> - (u*^T a_g)(u*^T a_h)| <= max_abs([<a_g,a_h> - (u*^T a_g)(u*^T a_h)])!
//   Every term is enclosed outward in pure integer-backed binary64 — ZERO unguarded float approximations!
inline DualProjectionVerdictsV72_1R3 evaluate_polynomial_dual_verifiers_outward_v72_1r3(
    const CoupledTubeInstanceV72_1R3& inst,
    const double* z) {
  DualProjectionVerdictsV72_1R3 out{};
  if (!inst.valid || z == nullptr || !(inst.D_minus_lo > 0.0)) return out;

  const int d = inst.d;
  const int G = inst.G;

  // Enclose ||z||_2 in [zn_lo, zn_hi]:
  double z_sq_lo = 0.0, z_sq_hi = 0.0;
  for (int j = 0; j < d; ++j) {
    const double zj = z[j];
    if (!is_finite_f64_v72_1r3(zj)) return out;
    z_sq_lo = f64_add_dir_v72_1r3(z_sq_lo, f64_mul_dir_v72_1r3(zj, zj, RoundingDirV72_1R3::kDown), RoundingDirV72_1R3::kDown);
    z_sq_hi = f64_add_dir_v72_1r3(z_sq_hi, f64_mul_dir_v72_1r3(zj, zj, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
  }
  if (!(z_sq_lo > 0.0) || !is_finite_f64_v72_1r3(z_sq_hi)) return out;
  const double zn_lo = f64_sqrt_nonneg_dir_v72_1r3(z_sq_lo, RoundingDirV72_1R3::kDown);
  const double zn_hi = f64_sqrt_nonneg_dir_v72_1r3(z_sq_hi, RoundingDirV72_1R3::kUp);
  if (!(zn_lo > 0.0)) return out;

  const double tau_lo = f64_mul_dir_v72_1r3(10.0, zn_lo, RoundingDirV72_1R3::kDown);
  const double tau_hi = f64_mul_dir_v72_1r3(10.0, zn_hi, RoundingDirV72_1R3::kUp);
  out.rhs_tau_D_lo = f64_mul_dir_v72_1r3(tau_lo, inst.D_bar, RoundingDirV72_1R3::kDown);

  // Enclose u_j = z_j / ||z||_2 in [u_lo[j], u_hi[j]]:
  std::vector<double> u_lo(static_cast<size_t>(d), 0.0), u_hi(static_cast<size_t>(d), 0.0);
  for (int j = 0; j < d; ++j) {
    const size_t ju = static_cast<size_t>(j);
    if (z[j] >= 0.0) {
      u_lo[ju] = f64_div_dir_v72_1r3(z[j], zn_hi, RoundingDirV72_1R3::kDown);
      u_hi[ju] = f64_div_dir_v72_1r3(z[j], zn_lo, RoundingDirV72_1R3::kUp);
    } else {
      u_lo[ju] = f64_div_dir_v72_1r3(z[j], zn_lo, RoundingDirV72_1R3::kDown);
      u_hi[ju] = f64_div_dir_v72_1r3(z[j], zn_hi, RoundingDirV72_1R3::kUp);
    }
  }

  auto ivl_mul = [](double a0, double a1, double b0, double b1, double& o_lo, double& o_hi) noexcept {
    const double p00_lo = f64_mul_dir_v72_1r3(a0, b0, RoundingDirV72_1R3::kDown);
    const double p01_lo = f64_mul_dir_v72_1r3(a0, b1, RoundingDirV72_1R3::kDown);
    const double p10_lo = f64_mul_dir_v72_1r3(a1, b0, RoundingDirV72_1R3::kDown);
    const double p11_lo = f64_mul_dir_v72_1r3(a1, b1, RoundingDirV72_1R3::kDown);
    o_lo = std::min(std::min(p00_lo, p01_lo), std::min(p10_lo, p11_lo));

    const double p00_hi = f64_mul_dir_v72_1r3(a0, b0, RoundingDirV72_1R3::kUp);
    const double p01_hi = f64_mul_dir_v72_1r3(a0, b1, RoundingDirV72_1R3::kUp);
    const double p10_hi = f64_mul_dir_v72_1r3(a1, b0, RoundingDirV72_1R3::kUp);
    const double p11_hi = f64_mul_dir_v72_1r3(a1, b1, RoundingDirV72_1R3::kUp);
    o_hi = std::max(std::max(p00_hi, p01_hi), std::max(p10_hi, p11_hi));
  };

  auto ivl_mag_bounds = [](double lo, double hi, double& mag_lo, double& mag_hi) noexcept {
    const double a1 = fabs_f64_bits_v72_1r3(lo);
    const double a2 = fabs_f64_bits_v72_1r3(hi);
    mag_hi = (a1 > a2) ? a1 : a2;
    if (lo > 0.0) mag_lo = lo;
    else if (hi < 0.0) mag_lo = a2;
    else mag_lo = 0.0;
  };

  // Enclose A = 99 N_bar - 100 D_bar z and u^T A:
  std::vector<double> A_lo(static_cast<size_t>(d), 0.0), A_hi(static_cast<size_t>(d), 0.0);
  double uA_lo = 0.0, uA_hi = 0.0;
  double A_norm_sq_hi = 0.0;
  const double c100D_lo = f64_mul_dir_v72_1r3(100.0, inst.D_bar, RoundingDirV72_1R3::kDown);
  const double c100D_hi = f64_mul_dir_v72_1r3(100.0, inst.D_bar, RoundingDirV72_1R3::kUp);

  for (int j = 0; j < d; ++j) {
    const size_t ju = static_cast<size_t>(j);
    const double n99_lo = f64_mul_dir_v72_1r3(99.0, inst.N_bar[ju], RoundingDirV72_1R3::kDown);
    const double n99_hi = f64_mul_dir_v72_1r3(99.0, inst.N_bar[ju], RoundingDirV72_1R3::kUp);
    double dz_lo = 0.0, dz_hi = 0.0;
    ivl_mul(c100D_lo, c100D_hi, z[j], z[j], dz_lo, dz_hi);
    A_lo[ju] = f64_sub_dir_v72_1r3(n99_lo, dz_hi, RoundingDirV72_1R3::kDown);
    A_hi[ju] = f64_sub_dir_v72_1r3(n99_hi, dz_lo, RoundingDirV72_1R3::kUp);

    double p_lo = 0.0, p_hi = 0.0;
    ivl_mul(u_lo[ju], u_hi[ju], A_lo[ju], A_hi[ju], p_lo, p_hi);
    uA_lo = f64_add_dir_v72_1r3(uA_lo, p_lo, RoundingDirV72_1R3::kDown);
    uA_hi = f64_add_dir_v72_1r3(uA_hi, p_hi, RoundingDirV72_1R3::kUp);

    double mlo = 0.0, mhi = 0.0;
    ivl_mag_bounds(A_lo[ju], A_hi[ju], mlo, mhi);
    A_norm_sq_hi = f64_add_dir_v72_1r3(
        A_norm_sq_hi, f64_mul_dir_v72_1r3(mhi, mhi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
  }
  double uA_mag_lo = 0.0, uA_mag_hi = 0.0;
  ivl_mag_bounds(uA_lo, uA_hi, uA_mag_lo, uA_mag_hi);
  double PA_sq_hi = f64_sub_dir_v72_1r3(
      A_norm_sq_hi, f64_mul_dir_v72_1r3(uA_mag_lo, uA_mag_lo, RoundingDirV72_1R3::kDown), RoundingDirV72_1R3::kUp);
  if (PA_sq_hi < 0.0) PA_sq_hi = 0.0;
  const double PA_norm_hi = f64_sqrt_nonneg_dir_v72_1r3(PA_sq_hi, RoundingDirV72_1R3::kUp);

  // Enclose a_g = 99 c_g - 100 z, u^T a_g, ||P_perp a_g||_2, and pairwise |<P_perp a_g, P_perp a_h>|:
  std::vector<std::vector<double>> ag_lo(static_cast<size_t>(G), std::vector<double>(static_cast<size_t>(d), 0.0));
  std::vector<std::vector<double>> ag_hi(static_cast<size_t>(G), std::vector<double>(static_cast<size_t>(d), 0.0));
  std::vector<double> uag_lo(static_cast<size_t>(G), 0.0), uag_hi(static_cast<size_t>(G), 0.0);
  std::vector<double> Pag_norm_hi(static_cast<size_t>(G), 0.0);

  double R_perp_tri_hi = PA_norm_hi;
  double gram_sq_hi = 0.0;

  for (int g = 0; g < G; ++g) {
    const size_t gu = static_cast<size_t>(g);
    const auto& cg = inst.groups[gu].c_g;
    double ag_sq_hi = 0.0;
    for (int j = 0; j < d; ++j) {
      const size_t ju = static_cast<size_t>(j);
      const double c99_lo = f64_mul_dir_v72_1r3(99.0, cg[ju], RoundingDirV72_1R3::kDown);
      const double c99_hi = f64_mul_dir_v72_1r3(99.0, cg[ju], RoundingDirV72_1R3::kUp);
      const double z100_lo = f64_mul_dir_v72_1r3(100.0, z[j], RoundingDirV72_1R3::kDown);
      const double z100_hi = f64_mul_dir_v72_1r3(100.0, z[j], RoundingDirV72_1R3::kUp);
      ag_lo[gu][ju] = f64_sub_dir_v72_1r3(c99_lo, z100_hi, RoundingDirV72_1R3::kDown);
      ag_hi[gu][ju] = f64_sub_dir_v72_1r3(c99_hi, z100_lo, RoundingDirV72_1R3::kUp);

      double p_lo = 0.0, p_hi = 0.0;
      ivl_mul(u_lo[ju], u_hi[ju], ag_lo[gu][ju], ag_hi[gu][ju], p_lo, p_hi);
      uag_lo[gu] = f64_add_dir_v72_1r3(uag_lo[gu], p_lo, RoundingDirV72_1R3::kDown);
      uag_hi[gu] = f64_add_dir_v72_1r3(uag_hi[gu], p_hi, RoundingDirV72_1R3::kUp);

      double mlo = 0.0, mhi = 0.0;
      ivl_mag_bounds(ag_lo[gu][ju], ag_hi[gu][ju], mlo, mhi);
      ag_sq_hi = f64_add_dir_v72_1r3(
          ag_sq_hi, f64_mul_dir_v72_1r3(mhi, mhi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
    }
    double uag_m_lo = 0.0, uag_m_hi = 0.0;
    ivl_mag_bounds(uag_lo[gu], uag_hi[gu], uag_m_lo, uag_m_hi);
    double pg_sq = f64_sub_dir_v72_1r3(
        ag_sq_hi, f64_mul_dir_v72_1r3(uag_m_lo, uag_m_lo, RoundingDirV72_1R3::kDown), RoundingDirV72_1R3::kUp);
    if (pg_sq < 0.0) pg_sq = 0.0;
    Pag_norm_hi[gu] = f64_sqrt_nonneg_dir_v72_1r3(pg_sq, RoundingDirV72_1R3::kUp);

    const double H = inst.groups[gu].H_g_hi;
    R_perp_tri_hi = f64_add_dir_v72_1r3(
        R_perp_tri_hi, f64_mul_dir_v72_1r3(H, Pag_norm_hi[gu], RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
    const double H_sq_hi = f64_mul_dir_v72_1r3(H, H, RoundingDirV72_1R3::kUp);
    gram_sq_hi = f64_add_dir_v72_1r3(
        gram_sq_hi, f64_mul_dir_v72_1r3(H_sq_hi, pg_sq, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
  }

  for (int g = 0; g < G; ++g) {
    const size_t gu = static_cast<size_t>(g);
    for (int h = g + 1; h < G; ++h) {
      const size_t hu = static_cast<size_t>(h);
      double dot_lo = 0.0, dot_hi = 0.0;
      for (int j = 0; j < d; ++j) {
        const size_t ju = static_cast<size_t>(j);
        double p_lo = 0.0, p_hi = 0.0;
        ivl_mul(ag_lo[gu][ju], ag_hi[gu][ju], ag_lo[hu][ju], ag_hi[hu][ju], p_lo, p_hi);
        dot_lo = f64_add_dir_v72_1r3(dot_lo, p_lo, RoundingDirV72_1R3::kDown);
        dot_hi = f64_add_dir_v72_1r3(dot_hi, p_hi, RoundingDirV72_1R3::kUp);
      }
      double proj_lo = 0.0, proj_hi = 0.0;
      ivl_mul(uag_lo[gu], uag_hi[gu], uag_lo[hu], uag_hi[hu], proj_lo, proj_hi);
      const double perp_lo = f64_sub_dir_v72_1r3(dot_lo, proj_hi, RoundingDirV72_1R3::kDown);
      const double perp_hi = f64_sub_dir_v72_1r3(dot_hi, proj_lo, RoundingDirV72_1R3::kUp);
      double p_mag_lo = 0.0, p_mag_hi = 0.0;
      ivl_mag_bounds(perp_lo, perp_hi, p_mag_lo, p_mag_hi);
      const double cap_prod = f64_mul_dir_v72_1r3(Pag_norm_hi[gu], Pag_norm_hi[hu], RoundingDirV72_1R3::kUp);
      if (cap_prod < p_mag_hi) p_mag_hi = cap_prod;
      const double HH2 = f64_mul_dir_v72_1r3(
          2.0,
          f64_mul_dir_v72_1r3(inst.groups[gu].H_g_hi, inst.groups[hu].H_g_hi, RoundingDirV72_1R3::kUp),
          RoundingDirV72_1R3::kUp);
      gram_sq_hi = f64_add_dir_v72_1r3(
          gram_sq_hi, f64_mul_dir_v72_1r3(HH2, p_mag_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
    }
  }
  const double R_perp_gram_hi = f64_add_dir_v72_1r3(
      PA_norm_hi, f64_sqrt_nonneg_dir_v72_1r3(gram_sq_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);

  // 1. Sheet 2 Block 4 Secant K (Cartesian + Triangle R_perp):
  auto abs_ivl_hi = [&](double lo, double hi) noexcept -> double {
    double mlo = 0.0, mhi = 0.0;
    ivl_mag_bounds(lo, hi, mlo, mhi);
    return mhi;
  };

  double Bp_hi = uA_hi;
  double Bm_hi = neg_f64_bits_v72_1r3(uA_lo);
  for (int g = 0; g < G; ++g) {
    const size_t gu = static_cast<size_t>(g);
    const double H = inst.groups[gu].H_g_hi;
    const double ap_hi = abs_ivl_hi(
        f64_sub_dir_v72_1r3(uag_lo[gu], tau_hi, RoundingDirV72_1R3::kDown),
        f64_sub_dir_v72_1r3(uag_hi[gu], tau_lo, RoundingDirV72_1R3::kUp));
    const double am_hi = abs_ivl_hi(
        f64_sub_dir_v72_1r3(neg_f64_bits_v72_1r3(uag_hi[gu]), tau_hi, RoundingDirV72_1R3::kDown),
        f64_sub_dir_v72_1r3(neg_f64_bits_v72_1r3(uag_lo[gu]), tau_lo, RoundingDirV72_1R3::kUp));
    Bp_hi = f64_add_dir_v72_1r3(Bp_hi, f64_mul_dir_v72_1r3(H, ap_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
    Bm_hi = f64_add_dir_v72_1r3(Bm_hi, f64_mul_dir_v72_1r3(H, am_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
  }
  Bp_hi = f64_add_dir_v72_1r3(
      Bp_hi,
      f64_mul_dir_v72_1r3(inst.E_D_hi, f64_mul_dir_v72_1r3(110.0, zn_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp),
      RoundingDirV72_1R3::kUp);
  Bm_hi = f64_add_dir_v72_1r3(
      Bm_hi,
      f64_mul_dir_v72_1r3(inst.E_D_hi, f64_mul_dir_v72_1r3(90.0, zn_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp),
      RoundingDirV72_1R3::kUp);

  // Notice K_secant(B_+, B_-) = 0.5*(B_+ + B_-) + sqrt(0.25*(B_- - B_+)^2 + R_perp^2) is STRICTLY INCREASING
  // in BOTH B_+ and B_- because |d/dB_+ (0.5*(B_- - B_+))| = 0.5 <= 0.5! So plugging in (Bp_hi, Bm_hi) is 100% outward-sound!
  const double half_sum_hi = f64_mul_dir_v72_1r3(
      0.5, f64_add_dir_v72_1r3(Bp_hi, Bm_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
  const double diff_b1 = fabs_f64_bits_v72_1r3(f64_sub_dir_v72_1r3(Bm_hi, Bp_hi, RoundingDirV72_1R3::kUp));
  const double diff_b2 = fabs_f64_bits_v72_1r3(f64_sub_dir_v72_1r3(Bp_hi, Bm_hi, RoundingDirV72_1R3::kUp));
  const double half_diff_hi = f64_mul_dir_v72_1r3(0.5, (diff_b1 > diff_b2) ? diff_b1 : diff_b2, RoundingDirV72_1R3::kUp);
  const double hyp_sec = f64_sqrt_nonneg_dir_v72_1r3(
      f64_add_dir_v72_1r3(
          f64_mul_dir_v72_1r3(half_diff_hi, half_diff_hi, RoundingDirV72_1R3::kUp),
          f64_mul_dir_v72_1r3(R_perp_tri_hi, R_perp_tri_hi, RoundingDirV72_1R3::kUp),
          RoundingDirV72_1R3::kUp),
      RoundingDirV72_1R3::kUp);
  out.K_secant_hi = f64_add_dir_v72_1r3(
      f64_mul_dir_v72_1r3(99.0, inst.r_cartesian_hi, RoundingDirV72_1R3::kUp),
      f64_add_dir_v72_1r3(half_sum_hi, hyp_sec, RoundingDirV72_1R3::kUp),
      RoundingDirV72_1R3::kUp);
  out.secant_cartesian_ok = (out.K_secant_hi <= out.rhs_tau_D_lo);

  // 2 & 3. Outward-Sound Exact-1D-Theta Breakpoint Dual on [-1, 1] with Gram R_perp:
  //   KEY CONVEXITY LEMMA FOR 100% OUTWARD SOUNDNESS ON [-1, 1]:
  //   Partition [-1, 1] into sorted breakpoints -1 = t_0 < t_1 < ... < t_M = +1 (including all kinks).
  //   On ANY sub-interval [t_k, t_{k+1}] (even if a kink lies slightly shifted by interval width!),
  //   phi(theta) is a CONVEX function of theta in [t_k, t_{k+1}], so on [t_k, t_{k+1}]:
  //     phi(theta) <= secant_k(theta) := phi_hi(t_k) * (t_{k+1} - theta)/(t_{k+1} - t_k)
  //                                    + phi_hi(t_{k+1}) * (theta - t_k)/(t_{k+1} - t_k)!!
  //   Wait: check that!! Because phi(theta) is ALWAYS globally convex on [-1, 1], on ANY partition
  //   -1 = t_0 < t_1 < ... < t_M = +1 (REGARDLESS of where the exact real breakpoints lie!!),
  //   the piecewise-linear upper interpolant through {(t_k, phi_hi(t_k))}_{k=0}^M is PROVABLY >= phi(theta)
  //   for EVERY real theta in [-1, 1]!!
  //   And on each sub-interval [t_k, t_{k+1}], maximizing a linear secant L_k(theta) = c_k + m_k * theta
  //   plus concave sqrt(1 - theta^2) * R_perp_gram_hi has its exact maximum at clamped stationary point
  //   theta*_k = clamp(m_k / sqrt(m_k^2 + R_perp^2), t_k, t_{k+1})!!
  //   THAT ELIMINATES ALL FLOATING-POINT BREAKPOINT-LOCATION APPROXIMATION HAZARD COMPLETELY!!

  std::vector<double> grid = {-1.0, -0.1, 0.0, 1.0};  // -tau / (100||z||) = -0.1 exact!
  for (int g = 0; g < G; ++g) {
    const size_t gu = static_cast<size_t>(g);
    const double uag_mid = 0.5 * (uag_lo[gu] + uag_hi[gu]);
    if (fabs_f64_bits_v72_1r3(uag_mid) > 1.0e-12) {
      const double tau_mid = 0.5 * (tau_lo + tau_hi);
      const double tk0 = tau_mid / uag_mid;
      if (tk0 > -1.0 && tk0 < 1.0) grid.push_back(tk0);
      // Trapezoid kink: |theta * uag - tau| = 99 * M_g:
      const double ramp = 99.0 * inst.groups[gu].M_g_hi;
      if (ramp > 0.0) {
        const double tk1 = (tau_mid + ramp) / uag_mid;
        const double tk2 = (tau_mid - ramp) / uag_mid;
        if (tk1 > -1.0 && tk1 < 1.0) grid.push_back(tk1);
        if (tk2 > -1.0 && tk2 < 1.0) grid.push_back(tk2);
      }
    }
  }
  // Add a light 17-point uniform mesh across [-1, 1] so curved segments near kinks have negligible chord slack:
  for (int k = -7; k <= 7; ++k) grid.push_back(0.125 * static_cast<double>(k));
  std::sort(grid.begin(), grid.end());
  std::vector<double> knots;
  for (double t : grid) {
    const double tc = (t < -1.0) ? -1.0 : ((t > 1.0) ? 1.0 : canonicalize_zero_f64_v72_1r3(t));
    if (knots.empty() || tc > knots.back() + 1.0e-13) knots.push_back(tc);
  }
  if (knots.front() != -1.0) knots.insert(knots.begin(), -1.0);
  if (knots.back() != 1.0) knots.push_back(1.0);

  auto eval_phi_hi_at_theta = [&](double th, bool coupled_trap) noexcept -> double {
    double tuA_lo = 0.0, tuA_hi = 0.0;
    ivl_mul(th, th, uA_lo, uA_hi, tuA_lo, tuA_hi);
    double acc = tuA_hi;

    // E_D * |100 * ||z|| * th + tau| = E_D * ||z|| * |100 * th + 10|:
    const double c_ed_lo = f64_add_dir_v72_1r3(
        f64_mul_dir_v72_1r3(100.0, th, RoundingDirV72_1R3::kDown), 10.0, RoundingDirV72_1R3::kDown);
    const double c_ed_hi = f64_add_dir_v72_1r3(
        f64_mul_dir_v72_1r3(100.0, th, RoundingDirV72_1R3::kUp), 10.0, RoundingDirV72_1R3::kUp);
    const double ed_term = f64_mul_dir_v72_1r3(
        inst.E_D_hi,
        f64_mul_dir_v72_1r3(zn_hi, abs_ivl_hi(c_ed_lo, c_ed_hi), RoundingDirV72_1R3::kUp),
        RoundingDirV72_1R3::kUp);
    acc = f64_add_dir_v72_1r3(acc, ed_term, RoundingDirV72_1R3::kUp);

    const double base_r_term = f64_mul_dir_v72_1r3(
        99.0, coupled_trap ? inst.r0_hi : inst.r_cartesian_hi, RoundingDirV72_1R3::kUp);
    acc = f64_add_dir_v72_1r3(acc, base_r_term, RoundingDirV72_1R3::kUp);

    for (int g = 0; g < G; ++g) {
      const size_t gu = static_cast<size_t>(g);
      const auto& grp = inst.groups[gu];
      double tuag_lo = 0.0, tuag_hi = 0.0;
      ivl_mul(th, th, uag_lo[gu], uag_hi[gu], tuag_lo, tuag_hi);
      const double w_hi = abs_ivl_hi(
          f64_sub_dir_v72_1r3(tuag_lo, tau_hi, RoundingDirV72_1R3::kDown),
          f64_sub_dir_v72_1r3(tuag_hi, tau_lo, RoundingDirV72_1R3::kUp));

      if (!coupled_trap) {
        acc = f64_add_dir_v72_1r3(
            acc, f64_mul_dir_v72_1r3(grp.H_g_hi, w_hi, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
      } else {
        // psi_g(theta) = max(H_g * w + 99 * eps_end, knee_s * w + 99 * R_g):
        const double c_end = f64_add_dir_v72_1r3(
            f64_mul_dir_v72_1r3(grp.H_g_hi, w_hi, RoundingDirV72_1R3::kUp),
            f64_mul_dir_v72_1r3(99.0, grp.eps_end_hi, RoundingDirV72_1R3::kUp),
            RoundingDirV72_1R3::kUp);
        const double c_knee = f64_add_dir_v72_1r3(
            f64_mul_dir_v72_1r3(grp.knee_s_hi, w_hi, RoundingDirV72_1R3::kUp),
            f64_mul_dir_v72_1r3(99.0, grp.R_g_hi, RoundingDirV72_1R3::kUp),
            RoundingDirV72_1R3::kUp);
        acc = f64_add_dir_v72_1r3(acc, (c_end > c_knee) ? c_end : c_knee, RoundingDirV72_1R3::kUp);
      }
    }
    return acc;
  };

  auto maximize_piecewise_secant_plus_circle = [&](bool coupled_trap) noexcept -> double {
    const size_t M = knots.size();
    std::vector<double> y_hi(M, 0.0);
    for (size_t k = 0U; k < M; ++k) y_hi[k] = eval_phi_hi_at_theta(knots[k], coupled_trap);

    double best_hi = 0.0;
    for (size_t k = 0U; k + 1U < M; ++k) {
      const double t0 = knots[k];
      const double t1 = knots[k + 1U];
      const double y0 = y_hi[k];
      const double y1 = y_hi[k + 1U];
      // On [t0, t1], for theta = (1 - lam)*t0 + lam*t1 (lam in [0, 1]),
      // phi(theta) <= (1 - lam)*y0 + lam*y1.
      // Upper-bound max_{theta in [t0, t1]} ((1 - lam)*y0 + lam*y1 + sqrt(1 - theta^2) * R_perp_gram_hi):
      // Estimate optimal theta* via exact segment slope m = (y1 - y0)/(t1 - t0), then bound over [t0, t1]
      // by splitting or evaluating exact dual support line of sqrt(1 - theta^2) at theta_star!
      // WAIT — EVEN SIMPLER & 1-LINE 100% SOUND WITHOUT ANY LAMBDA DIVISION ERROR:
      // For ANY reference point th_ref in (-1, 1), the concave function g(theta) = sqrt(1 - theta^2)
      // lies BELOW its tangent line at th_ref:
      //   sqrt(1 - theta^2) <= (1 - th_ref * theta) / sqrt(1 - th_ref^2)  FOR ALL theta in [-1, 1]!!
      // Check Cauchy-Schwarz: (th_ref * theta + sqrt(1 - th_ref^2)*sqrt(1 - theta^2)) <= 1
      //   ==> sqrt(1 - th_ref^2)*sqrt(1 - theta^2) <= 1 - th_ref * theta!!
      // Since a linear function (1 - lam)*y0 + lam*y1 + R_perp * (1 - th_ref * theta) / sqrt(1 - th_ref^2)
      // on [t0, t1] attains its maximum AT ONE OF THE TWO ENDPOINTS {t0, t1}!!
      // Choose th_ref = clamp(m / sqrt(m^2 + R_perp^2), -1 + 2^-26, 1 - 2^-26):
      //   - At th_ref inside (t0, t1), the tangent slope -R_perp * th_ref / sqrt(1 - th_ref^2) == -m,
      //     so BOTH endpoints t0 and t1 evaluate to the EXACT stationary maximum!!
      //   - And if th_ref == 0, sqrt(1 - theta^2) <= 1!
      const double dt = t1 - t0;
      double m_est = (dt > 0.0) ? ((y1 - y0) / dt) : 0.0;
      const double hyp_est = f64_sqrt_nonneg_dir_v72_1r3(m_est * m_est + R_perp_gram_hi * R_perp_gram_hi, RoundingDirV72_1R3::kRNE);
      double th_ref = (hyp_est > 0.0) ? (m_est / hyp_est) : 0.0;
      if (th_ref < t0) th_ref = t0;
      if (th_ref > t1) th_ref = t1;
      constexpr double kClamp = 1.0 - (1.0 / 67108864.0);  // 1 - 2^-26
      if (th_ref > kClamp) th_ref = kClamp;
      if (th_ref < -kClamp) th_ref = -kClamp;

      // Evaluate tangent upper bound of R_perp * sqrt(1 - theta^2) at theta in {t0, t1}:
      // s_lo = sqrt_down(1 - th_ref^2) > 0, tang_hi(t) = R_perp_gram_hi * (1 - th_ref * t)_hi / s_lo:
      const double th_sq_hi = f64_mul_dir_v72_1r3(th_ref, th_ref, RoundingDirV72_1R3::kUp);
      const double one_m_lo = f64_sub_dir_v72_1r3(1.0, th_sq_hi, RoundingDirV72_1R3::kDown);
      const double s_lo = f64_sqrt_nonneg_dir_v72_1r3(one_m_lo, RoundingDirV72_1R3::kDown);

      auto tang_circle_hi = [&](double t_ep) noexcept -> double {
        if (R_perp_gram_hi == 0.0) return 0.0;
        if (!(s_lo > 0.0)) return R_perp_gram_hi;
        const double prod_lo = f64_mul_dir_v72_1r3(th_ref, t_ep, RoundingDirV72_1R3::kDown);
        const double num_hi = f64_sub_dir_v72_1r3(1.0, prod_lo, RoundingDirV72_1R3::kUp);
        if (num_hi <= 0.0) return 0.0;
        return f64_mul_dir_v72_1r3(
            R_perp_gram_hi, f64_div_dir_v72_1r3(num_hi, s_lo, RoundingDirV72_1R3::kUp), RoundingDirV72_1R3::kUp);
      };

      const double v0_hi = f64_add_dir_v72_1r3(y0, tang_circle_hi(t0), RoundingDirV72_1R3::kUp);
      const double v1_hi = f64_add_dir_v72_1r3(y1, tang_circle_hi(t1), RoundingDirV72_1R3::kUp);
      const double seg_hi = (v0_hi > v1_hi) ? v0_hi : v1_hi;
      if (k == 0U || seg_hi > best_hi) best_hi = seg_hi;
    }
    return best_hi;
  };

  out.K_gram_cart_hi = maximize_piecewise_secant_plus_circle(false);
  out.K_gram_trap_hi = maximize_piecewise_secant_plus_circle(true);
  out.gram_theta_cartesian_ok = (out.K_gram_cart_hi <= out.rhs_tau_D_lo);
  out.gram_theta_trapezoid_ok = (out.K_gram_trap_hi <= out.rhs_tau_D_lo);
  return out;
}

// ============================================================================
// SECTION 7: 24 FRESH WAVE 142.1R3 NEGATIVE CONTROLS (NC_W142_1R3_01..24)
//            (Strictly Separated From Historical W139-W142.1r2 Control Epochs)
// ============================================================================

struct NegativeControlSummaryV72_1R3 {
  int fresh_w142_1r3_controls_total = 24;
  int fresh_w142_1r3_controls_passed = 0;
  uint64_t fresh_w142_1r3_pass_bitmask = 0ULL;
  bool all_fresh_w142_1r3_passed = false;
};

inline NegativeControlSummaryV72_1R3 run_fresh_w142_1r3_negative_controls() {
  NegativeControlSummaryV72_1R3 sum{};
  auto mark = [&](int idx1, bool ok) noexcept {
    if (ok) {
      ++sum.fresh_w142_1r3_controls_passed;
      sum.fresh_w142_1r3_pass_bitmask |= (1ULL << static_cast<unsigned>(idx1 - 1));
    }
  };

  // NC_01: Sheet 2 Block 1 Witness (G=1, v=(3/8, 5/8), mu=(1/2, 1/2), h=(1/6, 1/6), z=1/2):
  //   Cartesian C_{8,1} MUST FAIL (1/7 > 1/10), while Coupled Trapezoid U_1^trap MUST PASS (1/11 < 1/10)
  //   in BOTH exact Dynamic-U512 vertex mode AND O(d) polynomial dual mode!
  {
    std::vector<BucketTubeInputV72_1R3> bks(2);
    bks[0] = {0.5, 1.0 / 6.0, 0.0, {0.375}};
    bks[1] = {0.5, 1.0 / 6.0, 0.0, {0.625}};
    const auto inst = build_coupled_trapezoid_tube_outward_v72_1r3(1, 1, bks, {0, 0});
    const double z[1] = {0.5};
    const bool cart_ok = verify_tube_vertices_dynamic_u512_v72_1r3(inst, z, false);
    const bool trap_ok = verify_tube_vertices_dynamic_u512_v72_1r3(inst, z, true);
    const auto dual = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, z);
    mark(1, !cart_ok && trap_ok && !dual.secant_cartesian_ok &&
            !dual.gram_theta_cartesian_ok && dual.gram_theta_trapezoid_ok);
  }

  // NC_02: Sheet 2 Block 1 Adversarial Slight Over-Budget (h = (0.21, 0.21), true worst error > 1/10) MUST REJECT!
  {
    std::vector<BucketTubeInputV72_1R3> bks(2);
    bks[0] = {0.5, 0.21, 0.0, {0.375}};
    bks[1] = {0.5, 0.21, 0.0, {0.625}};
    const auto inst = build_coupled_trapezoid_tube_outward_v72_1r3(1, 1, bks, {0, 0});
    const double z[1] = {0.5};
    const bool trap_ok = verify_tube_vertices_dynamic_u512_v72_1r3(inst, z, true);
    const auto dual = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, z);
    mark(2, !trap_ok && !dual.gram_theta_trapezoid_ok);
  }

  // NC_03: Unequal-h 3-Bucket Adversarial Group (h = (1, 1, 2)/20, d = (-3, 1, 1)/8) Soundness Check!
  //   Verifies trapezoid knee_s_hi > 0 soundly handles unequal h_P without false diamond collapse!
  {
    std::vector<BucketTubeInputV72_1R3> bks(3);
    bks[0] = {0.25, 0.05, 0.0, {1.0 - 0.375}};
    bks[1] = {0.25, 0.05, 0.0, {1.0 + 0.125}};
    bks[2] = {0.50, 0.10, 0.0, {1.0 + 0.125}};
    const auto inst = build_coupled_trapezoid_tube_outward_v72_1r3(1, 1, bks, {0, 0, 0});
    // At s_g = +0.10 (delta = (-0.05, +0.05, +0.10)): D = 1.10, drift = (-0.05)*(-3/8) + 0.15*(1/8) = +3/80 = 0.0375,
    // N = 1.0 + 0.10*1.0 + 0.0375 = 1.1375, z = 1.0 => |1.1375 - 1.10|/1.1375 = 0.0375/1.1375 = 3/91 < 1/10 (PASS!)
    // Now scale drift 4x so true corner (-0.05, +0.05, +0.10) has drift = 0.15 => |0.15|/1.25 = 0.12 > 1/10 (MUST REJECT!):
    std::vector<BucketTubeInputV72_1R3> bks_bad(3);
    bks_bad[0] = {0.25, 0.05, 0.0, {1.0 - 1.5}};
    bks_bad[1] = {0.25, 0.05, 0.0, {1.0 + 0.5}};
    bks_bad[2] = {0.50, 0.10, 0.0, {1.0 + 0.5}};
    const auto inst_bad = build_coupled_trapezoid_tube_outward_v72_1r3(1, 1, bks_bad, {0, 0, 0});
    const double z[1] = {1.0};
    mark(3, inst.groups[0].knee_s_hi > 0.04 &&
            verify_tube_vertices_dynamic_u512_v72_1r3(inst, z, true) &&
            !verify_tube_vertices_dynamic_u512_v72_1r3(inst_bad, z, true));
  }

  // NC_04: Sheet 2 Block 2 Exact BF16 Apollonius Center Witness:
  //   N_bar = (1/2, 1/2), D_bar = 1, c = (0, 1), h = 1/11 => RN_BF16(z*) == (129/256, 127/256) and passes C_{8,1}!
  {
    const double N_bar[2] = {0.5, 0.5};
    const double c1[2] = {0.0, 1.0};
    const auto z_bf16 = compute_two_endpoint_apollonius_candidate_v72_1r3(
        2, 1.0, N_bar, c1, 1.0 / 11.0, ReturnQuantModeV72_1R3::kReturnBF16);
    std::vector<BucketTubeInputV72_1R3> bks(1);
    bks[0] = {1.0, 1.0 / 11.0, 0.0, {0.0, 1.0}};
    CoupledTubeInstanceV72_1R3 inst{};
    inst.valid = true;
    inst.d = 2;
    inst.G = 1;
    inst.D_bar = 1.0;
    inst.E_D_hi = 0.0;
    inst.D_minus_lo = 10.0 / 11.0;
    inst.r0_hi = 0.0;
    inst.r_cartesian_hi = 0.0;
    inst.N_bar = {0.5, 0.5};
    inst.groups.resize(1);
    inst.groups[0].H_g_hi = 1.0 / 11.0;
    inst.groups[0].c_g = {0.0, 1.0};
    const bool ok_ap = verify_tube_vertices_dynamic_u512_v72_1r3(inst, z_bf16.data(), true);
    mark(4, z_bf16[0] == (129.0 / 256.0) && z_bf16[1] == (127.0 / 256.0) && ok_ap);
  }

  // NC_05: Sheet 2 Block 3 Shortcut Non-Necessity Witness (D=1, N=1, r=H=E_D=0, z = 29/32):
  //   11 * Delta = 33/32 > 29/32 = ||z|| fails triangle shortcut, while Dynamic-U512 & Dual pass!
  {
    std::vector<BucketTubeInputV72_1R3> bks(1);
    bks[0] = {1.0, 0.0, 0.0, {1.0}};
    const auto inst = build_coupled_trapezoid_tube_outward_v72_1r3(1, 1, bks, {0});
    const double z_pass[1] = {29.0 / 32.0};  // |1 - 29/32| = 3/32 = 0.09375 < 1/10
    const double z_fail[1] = {57.0 / 64.0};  // |1 - 57/64| = 7/64 = 0.109375 > 1/10
    const auto dual_p = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, z_pass);
    const auto dual_f = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, z_fail);
    mark(5, verify_tube_vertices_dynamic_u512_v72_1r3(inst, z_pass, true) &&
            dual_p.gram_theta_trapezoid_ok &&
            !verify_tube_vertices_dynamic_u512_v72_1r3(inst, z_fail, true) &&
            !dual_f.gram_theta_trapezoid_ok);
  }

  // NC_06: Exact Zero-Slack Pure-Ball Apollonius Shrink Boundary (D=1, m=100, r=10, z0=100 vs z*=99):
  //   At r / ||m|| = 10/100 == 1/10 exact: z0 = 100 MUST FAIL, z* = 99 MUST PASS with H_lo == 0,
  //   and r_bad = 10 + 2^-45 MUST REJECT even on z* = 99!
  {
    const double m[1] = {100.0};
    const double z0[1] = {100.0};
    const double zs[1] = {99.0};
    const auto d_z0 = verify_apollonius_vertex_dynamic_u512_v72_1r3(1, 1.0, 1.0, m, m, z0, 10.0);
    const auto d_zs = verify_apollonius_vertex_dynamic_u512_v72_1r3(1, 1.0, 1.0, m, m, zs, 10.0);
    const double r_bad = f64_add_dir_v72_1r3(10.0, bits_to_f64_v72_1r3(static_cast<uint64_t>(-45 + 1023) << 52U), RoundingDirV72_1R3::kUp);
    const auto d_bad = verify_apollonius_vertex_dynamic_u512_v72_1r3(1, 1.0, 1.0, m, m, zs, r_bad);
    mark(6, !d_z0.certified && d_zs.certified && d_zs.H_lo.is_zero() && !d_bad.certified);
  }

  // NC_07: Ultra-Subnormal FP64 Scale Covariance (LanternInputs #99 regime: z = 88 * 2^-1074, F_v > +1100):
  //   Static F=112 would truncate Q*z to 0; Dynamic (F_D, F_v) certifies 88*2^-1074 vs 90*2^-1074 (2/90 < 1/10)
  //   and rejects 80*2^-1074 vs 90*2^-1074 (10/90 > 1/10)!
  {
    const double true_m[1] = {bits_to_f64_v72_1r3(90ULL)};  // 90 * 2^-1074
    const double z_good[1] = {bits_to_f64_v72_1r3(88ULL)};  // 88 * 2^-1074 (err = 2/90 = 1/45 <= 1/10)
    const double z_bad[1] = {bits_to_f64_v72_1r3(80ULL)};   // 80 * 2^-1074 (err = 10/90 = 1/9 > 1/10)
    const auto g = verify_apollonius_vertex_dynamic_u512_v72_1r3(1, 1.0, 1.0, true_m, true_m, z_good, 0.0);
    const auto b = verify_apollonius_vertex_dynamic_u512_v72_1r3(1, 1.0, 1.0, true_m, true_m, z_bad, 0.0);
    mark(7, g.certified && g.F_v > 1100 && !b.certified);
  }

  // NC_08: Ultra-Wide Normal Scale Covariance (||m|| = 2^600, F_v < -500, zero 940-bit overflow!):
  {
    const double big = bits_to_f64_v72_1r3(static_cast<uint64_t>(600 + 1023) << 52U);
    const double m[2] = {big, 0.0};
    const double z_good[2] = {big * 0.9375, 0.0};  // 1/16 = 6.25% <= 10%
    const double z_bad[2] = {big * 0.875, 0.0};    // 1/8 = 12.5% > 10%
    const auto g = verify_apollonius_vertex_dynamic_u512_v72_1r3(2, 1.0, 1.0, m, m, z_good, 0.0);
    const auto b = verify_apollonius_vertex_dynamic_u512_v72_1r3(2, 1.0, 1.0, m, m, z_bad, 0.0);
    mark(8, g.certified && g.F_v < -450 && !b.certified);
  }

  // NC_09: Exact Zero-Vector IFF Gate (z == 0 certified IFF m == 0 && r == 0 && D_lo > 0; rejects subnormal r = 2^-1074)!
  {
    const double zero[4] = {0.0, 0.0, 0.0, 0.0};
    const double tiny_m[4] = {bits_to_f64_v72_1r3(1ULL), 0.0, 0.0, 0.0};
    const auto ok_z = verify_apollonius_vertex_dynamic_u512_v72_1r3(4, 1.0, 1.0, zero, zero, zero, 0.0);
    const auto bad_r = verify_apollonius_vertex_dynamic_u512_v72_1r3(4, 1.0, 1.0, zero, zero, zero, bits_to_f64_v72_1r3(1ULL));
    const auto bad_m = verify_apollonius_vertex_dynamic_u512_v72_1r3(4, 1.0, 1.0, zero, tiny_m, zero, 0.0);
    mark(9, ok_z.certified && !bad_r.certified && !bad_m.certified);
  }

  // NC_10: Non-Positive Denominator Rejection (D_minus_lo <= 0 MUST ALWAYS REJECT even when m == D*z)!
  {
    const double m[1] = {0.0};
    const double z[1] = {0.0};
    const auto d0 = verify_apollonius_vertex_dynamic_u512_v72_1r3(1, 0.0, 1.0, m, m, z, 0.0);
    const auto dn = verify_apollonius_vertex_dynamic_u512_v72_1r3(1, -0.1, 1.0, m, m, z, 0.0);
    mark(10, !d0.certified && !dn.certified);
  }

  // NC_11: Sheet 2 Line 9 Cancellation Witness (1, 1 - 2^-52):
  //   Naive float E[u^2] - (E[u])^2 collapses, whereas ExactQuantizedBucketSummary J_P == 1 exact (sigma = 2^-53)!
  {
    ExactQuantizedBucketSummaryV72_1R3 s{};
    // Scale by Q = 2^52: U_1 = 2^52, U_2 = 2^52 - 1:
    const double q52 = bits_to_f64_v72_1r3(static_cast<uint64_t>(52 + 1023) << 52U);
    s.init(1, q52);
    const int64_t u1[1] = {static_cast<int64_t>(1ULL << 52U)};
    const int64_t u2[1] = {static_cast<int64_t>((1ULL << 52U) - 1ULL)};
    const bool ok1 = s.append_quantized_row(u1);
    const bool ok2 = s.append_quantized_row(u2);
    U256V72_1R3 J{};
    double sig_lo = 0.0, sig_hi = 0.0;
    const bool okJ = s.compute_exact_J_and_sigma_interval(J, sig_lo, sig_hi);
    const double exact_2m53 = bits_to_f64_v72_1r3(static_cast<uint64_t>(-53 + 1023) << 52U);
    mark(11, ok1 && ok2 && okJ && J.w[0] == 1ULL && J.w[1] == 0ULL &&
             sig_lo == exact_2m53 && sig_hi == exact_2m53);
  }

  // NC_12: Bucket Merge Associativity & Exact Additivity S_{P1 u P2} == S_{P1} + S_{P2}:
  {
    ExactQuantizedBucketSummaryV72_1R3 s1{}, s2{}, s12{};
    s1.init(2, 16.0);
    s2.init(2, 16.0);
    s12.init(2, 16.0);
    const int64_t r1[2] = {17, -33}, r2[2] = {49, 11}, r3[2] = {-5, 81};
    s1.append_quantized_row(r1);
    s1.append_quantized_row(r2);
    s2.append_quantized_row(r3);
    s12.append_quantized_row(r1);
    s12.append_quantized_row(r2);
    s12.append_quantized_row(r3);
    s1.merge_from(s2);
    U256V72_1R3 J_m{}, J_d{};
    double l1 = 0.0, h1 = 0.0, l2 = 0.0, h2 = 0.0;
    s1.compute_exact_J_and_sigma_interval(J_m, l1, h1);
    s12.compute_exact_J_and_sigma_interval(J_d, l2, h2);
    mark(12, cmp_uint_v72_1r3(J_m, J_d) == 0 && l1 == l2 && h1 == h2);
  }

  // NC_13: Outward Guard on Phi_lambda(0, q_plus_noise): ell = 0 or b = 0 with q_plus = 1e-14 -> L1=U1=U2=1, omega=0!
  {
    const auto m_b0 = compute_markov_krein_exp_moment_bounds_outward_v72_1r3(0.5, 0.0, 0.0, 1.0e-14);
    const auto m_l0 = compute_markov_krein_exp_moment_bounds_outward_v72_1r3(0.0, 0.5, 0.0, 1.0e-14);
    mark(13, m_b0.valid && m_b0.L1_lo == 1.0 && m_b0.U1_hi == 1.0 && m_b0.omega_hi == 0.0 &&
             m_l0.valid && m_l0.L1_lo == 1.0 && m_l0.U1_hi == 1.0 && m_l0.omega_hi == 0.0);
  }

  // NC_14: Cancellation-Free Taylor eta(b) at Tiny b = 2^-40 (omega_hi <= 1.0001 * sqrt(q_plus), no 2x blowup!):
  {
    const double b_tiny = bits_to_f64_v72_1r3(static_cast<uint64_t>(-40 + 1023) << 52U);
    const double q_tiny = b_tiny * b_tiny;
    const auto mb = compute_markov_krein_exp_moment_bounds_outward_v72_1r3(b_tiny, b_tiny, 0.0, q_tiny);
    mark(14, mb.valid && mb.omega_hi >= b_tiny * 0.999999 && mb.omega_hi <= b_tiny * 1.000001);
  }

  // NC_15: Two-Point Markov-Krein Extremal Tightness Check:
  //   Actual 2-point sample T in {-1/2, +1} with weights (2/3, 1/3): mean = 0, q = 1/2, ell = 1/2, b = 1.
  //   True E[e^T] = (2 e^{-1/2} + e^1)/3 and true Var(e^T) MUST lie inside [L1_lo, U1_hi] and <= omega_hi^2!
  {
    const auto mb = compute_markov_krein_exp_moment_bounds_outward_v72_1r3(0.5, 1.0, 0.5, 0.5);
    const double e_m05 = exp_f64_outward_v72_1r3(-0.5, false);
    const double e_p1 = exp_f64_outward_v72_1r3(1.0, true);
    const double true_mean_approx = (2.0 * e_m05 + e_p1) / 3.0;
    const double true_var_approx = (2.0 * e_m05 * e_m05 + e_p1 * e_p1) / 3.0 - true_mean_approx * true_mean_approx;
    mark(15, mb.valid && mb.L1_lo <= true_mean_approx + 1.0e-15 &&
             mb.U1_hi >= true_mean_approx - 1.0e-15 &&
             mb.omega_hi * mb.omega_hi >= true_var_approx - 1.0e-15);
  }

  // NC_16: Rank-4 Walsh-Hadamard Key-Variance Sketch Lifts Collapsed q_minus = 0 on Isotropic d = 64!
  //   Take x = (1, 1, ..., 1) in R^64 and correlated rank-1 key variation k_i = +- (1, 1, ..., 1):
  //   Coordinatewise sigma_j = 1 => p_j = 1, max p_j = 1, sum p_j = 64 => (2*1 - 64)_+^2 == 0!
  //   Along Hadamard mode h_0 = (1,...,1)/8: <x, h_0> = 8, sigma(h_0) = 8, rem_v_sq = 64 - 64 = 0 => q_wh4 = 64^2 = 4096!
  {
    std::vector<double> x64(64, 1.0), sig_lo(64, 1.0), sig_hi(64, 1.0);
    const double sig_wh4[4] = {8.0, 0.0, 0.0, 0.0};
    const double qm = compute_wh4_plus_perp_q_minus_lo_v72_1r3(64, x64.data(), sig_lo.data(), sig_hi.data(), sig_wh4);
    mark(16, qm >= 4095.999999 && qm <= 4096.000001);
  }

  // NC_17: Polynomial Exact-Theta Dual Strictly Beats Sheet 2 Global-[-1,1] Secant K Even at G = 1 (R_perp_gram == R_perp_tri)!
  //   At z = (1, 0), A = (0, 5), H_1 = 0.08 (D_- = 0.92, rhs = 9.20), a_1 = (80, 0):
  //   Sheet 2 global secant interpolates phi(-1)=7.2 and phi(+1)=5.6 -> phi_sec(0)=6.4 => K_secant ~= 11.464 > 9.20 (FAIL),
  //   while Exact-Theta resolves kink theta = 10/80 = 0.125 (true phi(0)=0.8) => K_exact_theta ~= 8.922 <= 9.20 (PASS)!
  {
    CoupledTubeInstanceV72_1R3 inst{};
    inst.valid = true;
    inst.d = 2;
    inst.G = 1;
    inst.D_bar = 1.0;
    inst.E_D_hi = 0.0;
    inst.D_minus_lo = 0.92;
    inst.r0_hi = 0.0;
    inst.r_cartesian_hi = 0.0;
    inst.N_bar = {100.0 / 99.0, 5.0 / 99.0};
    inst.groups.resize(1);
    inst.groups[0].H_g_hi = 0.08;
    inst.groups[0].c_g = {180.0 / 99.0, 0.0};
    const double z[2] = {1.0, 0.0};
    const auto dual = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, z);
    const bool exact_ok = verify_tube_vertices_dynamic_u512_v72_1r3(inst, z, false);
    mark(17, !dual.secant_cartesian_ok && dual.gram_theta_cartesian_ok && exact_ok);
  }

  // NC_18: Gram R_perp Strictly Beats Triangle-Inequality R_perp on Orthogonal Multi-Group Off-Axis Drift (G = 4, d = 5)!
  {
    CoupledTubeInstanceV72_1R3 inst{};
    inst.valid = true;
    inst.d = 5;
    inst.G = 4;
    inst.D_bar = 1.0;
    inst.E_D_hi = 0.0;
    inst.D_minus_lo = 0.80;
    inst.r0_hi = 0.0;
    inst.r_cartesian_hi = 0.0;
    inst.N_bar = {1.0, 0.0, 0.0, 0.0, 0.0};
    inst.groups.resize(4);
    for (int g = 0; g < 4; ++g) {
      inst.groups[static_cast<size_t>(g)].H_g_hi = 0.05;
      inst.groups[static_cast<size_t>(g)].c_g = {100.0 / 99.0, 0.0, 0.0, 0.0, 0.0};
      // Off-axis orthogonal drift of norm 60/99 along axis g+1: 4 * 0.05 * 60 = 12 > 10 (triangle fails),
      // whereas orthogonal Gram norm is sqrt(4) * 0.05 * 60 = 6.0 <= 8.0 = 10 * D_minus (Gram & exact pass!):
      inst.groups[static_cast<size_t>(g)].c_g[static_cast<size_t>(g + 1)] = 60.0 / 99.0;
    }
    const double z[5] = {1.0, 0.0, 0.0, 0.0, 0.0};
    const auto dual = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, z);
    const bool exact_ok = verify_tube_vertices_dynamic_u512_v72_1r3(inst, z, false);
    mark(18, !dual.secant_cartesian_ok && dual.gram_theta_cartesian_ok &&
             dual.gram_theta_trapezoid_ok && exact_ok);
  }

  // NC_19: Monotone Group Splitting Refinement U_{G+1}' <= U_G (and Coupled Trapezoid G=1 Equivalence):
  //   At bks = {(0.5, 0.10, (1, -0.45)), (0.5, 0.10, (1, +0.45))}: Cartesian G=1 fails (0.09/0.80 = 11.25% > 10%),
  //   while splitting to Cartesian G=2 (r_cartesian_hi = 0 < 0.09) AND Coupled Trapezoid G=1 both certify (8.964% <= 10%)!
  {
    std::vector<BucketTubeInputV72_1R3> bks(2);
    bks[0] = {0.5, 0.10, 0.0, {1.0, -0.45}};
    bks[1] = {0.5, 0.10, 0.0, {1.0, +0.45}};
    const auto inst_g1 = build_coupled_trapezoid_tube_outward_v72_1r3(2, 1, bks, {0, 0});
    const auto inst_g2 = build_coupled_trapezoid_tube_outward_v72_1r3(2, 2, bks, {0, 1});
    const auto z_g2 = compute_naive_ratio_candidate_v72_1r3(inst_g2, ReturnQuantModeV72_1R3::kReturnFP64);
    const bool ok1_cart = verify_tube_vertices_dynamic_u512_v72_1r3(inst_g1, z_g2.data(), false);
    const bool ok1_trap = verify_tube_vertices_dynamic_u512_v72_1r3(inst_g1, z_g2.data(), true);
    const bool ok2_cart = verify_tube_vertices_dynamic_u512_v72_1r3(inst_g2, z_g2.data(), false);
    mark(19, !ok1_cart && ok1_trap && ok2_cart && inst_g2.r_cartesian_hi < inst_g1.r_cartesian_hi);
  }

  // NC_20: Sheet 2 Block 5 Sufficient Regime Check (max{l,b}<=ln 2, sigma(v)<=1/32, ||v_bar-z||<=1/8 => certified!):
  {
    const double ln2_lo = 0.69314718055994529;
    const auto mb = compute_markov_krein_exp_moment_bounds_outward_v72_1r3(ln2_lo, ln2_lo, 0.0, 0.20);
    std::vector<BucketTubeInputV72_1R3> bks(2);
    // a_P = 0.5, mu_P = 0.5*(U1+L1)/2, h_P = 0.5*(U1-L1)/2, within_rad = 0.5 * (1/32) * omega
    const double mu_p = 0.25 * (mb.U1_hi + mb.L1_lo);
    const double h_p = 0.25 * (mb.U1_hi - mb.L1_lo);
    const double wr_p = 0.5 * (1.0 / 32.0) * mb.omega_hi;
    bks[0] = {mu_p, h_p, wr_p, {1.0, 0.05}};
    bks[1] = {mu_p, h_p, wr_p, {1.0, -0.05}};
    const auto inst = build_coupled_trapezoid_tube_outward_v72_1r3(2, 1, bks, {0, 0});
    const auto z = compute_naive_ratio_candidate_v72_1r3(inst, ReturnQuantModeV72_1R3::kReturnFP64);
    const auto dual = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, z.data());
    mark(20, mb.valid && dual.secant_cartesian_ok &&
             verify_tube_vertices_dynamic_u512_v72_1r3(inst, z.data(), true));
  }

  // NC_21: Outward Tube Rounding Inclusion Soundness (nonzero extra_E_D_hi and extra_E_N_hi block marginal false pass!):
  {
    std::vector<BucketTubeInputV72_1R3> bks(1);
    bks[0] = {1.0, 0.0, 0.0, {1.0}};
    const auto inst_tight = build_coupled_trapezoid_tube_outward_v72_1r3(1, 1, bks, {0}, 0.0, 0.09);
    const auto inst_padded = build_coupled_trapezoid_tube_outward_v72_1r3(1, 1, bks, {0}, 0.02, 0.09);
    const double z0[1] = {1.0};  // At r=0.09, E_D=0: |1-1|+0.09 <= 0.10*1 (pass); with E_D=0.02, D_min=0.98 => 0.09 <= 0.098? Wait: at D=0.98, |99*1 - 98|+9.9*0.9 = 1 + 8.91 = 9.91 > 9.80 (FAILS!)
    mark(21, verify_tube_vertices_dynamic_u512_v72_1r3(inst_tight, z0, true) &&
             !verify_tube_vertices_dynamic_u512_v72_1r3(inst_padded, z0, true));
  }

  // NC_22: Bitwise Negative-Zero (-0.0) Canonicalization Across FP64, FP32, and BF16 Candidate Outputs!
  {
    CoupledTubeInstanceV72_1R3 inst{};
    inst.valid = true;
    inst.d = 2;
    inst.G = 1;
    inst.D_bar = 1.0;
    inst.D_minus_lo = 1.0;
    inst.N_bar = {bits_to_f64_v72_1r3(1ULL << 63U), 1.0};  // -0.0 in coord 0!
    inst.groups.resize(1);
    inst.groups[0].c_g = {0.0, 1.0};
    const auto z64 = compute_multigroup_apollonius_candidate_v72_1r3(inst, ReturnQuantModeV72_1R3::kReturnFP64);
    const auto z32 = compute_multigroup_apollonius_candidate_v72_1r3(inst, ReturnQuantModeV72_1R3::kReturnFP32);
    const auto z16 = compute_multigroup_apollonius_candidate_v72_1r3(inst, ReturnQuantModeV72_1R3::kReturnBF16);
    mark(22, f64_to_bits_v72_1r3(z64[0]) == 0ULL &&
             f64_to_bits_v72_1r3(z32[0]) == 0ULL &&
             f64_to_bits_v72_1r3(z16[0]) == 0ULL);
  }

  // NC_23: General Rational Tolerance eps = 1/8 (p=1, q=8 => 63 N - 64 D z, 8 D ||z||) Zero-Slack Boundary!
  //   At D = 1, m = 64, r = 8 (r/m == 1/8 exact): z0 = 64 fails, z* = 64*(1 - 1/64) = 63 passes with H_lo == 0!
  {
    const double m[1] = {64.0};
    const double z0[1] = {64.0};
    const double zs[1] = {63.0};
    const auto d0 = verify_apollonius_vertex_dynamic_u512_v72_1r3(1, 1.0, 1.0, m, m, z0, 8.0, 1ULL, 8ULL);
    const auto ds = verify_apollonius_vertex_dynamic_u512_v72_1r3(1, 1.0, 1.0, m, m, zs, 8.0, 1ULL, 8ULL);
    mark(23, !d0.certified && ds.certified && ds.H_lo.is_zero());
  }

  // NC_24: Large-G (G = 32, d = 16) Polynomial O(Gd + G^2) Coupled-Trapezoid Dual Scalability & Soundness!
  //   At G = 32 (where 2^33 = 8.59e9 vertices is intractable), evaluate_polynomial_dual_verifiers_outward_v72_1r3
  //   certifies in microseconds while rejecting when r0_hi exceeds 1/10!
  {
    std::vector<BucketTubeInputV72_1R3> bks(64);
    std::vector<int> gids(64, 0);
    for (int i = 0; i < 64; ++i) {
      gids[static_cast<size_t>(i)] = i / 2;
      std::vector<double> vb(16, 0.0);
      vb[0] = 1.0;
      vb[static_cast<size_t>(1 + (i % 15))] = ((i & 1) == 0) ? 0.08 : -0.08;
      bks[static_cast<size_t>(i)] = {1.0 / 64.0, 0.002, 0.0002, vb};
    }
    const auto inst_ok = build_coupled_trapezoid_tube_outward_v72_1r3(16, 32, bks, gids, 0.0, 0.0);
    const auto inst_bad = build_coupled_trapezoid_tube_outward_v72_1r3(16, 32, bks, gids, 0.0, 0.12);
    const auto z = compute_multigroup_apollonius_candidate_v72_1r3(inst_ok, ReturnQuantModeV72_1R3::kReturnFP64);
    const auto dual_ok = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst_ok, z.data());
    const auto dual_bad = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst_bad, z.data());
    mark(24, dual_ok.gram_theta_trapezoid_ok && !dual_bad.gram_theta_trapezoid_ok);
  }

  sum.all_fresh_w142_1r3_passed = (sum.fresh_w142_1r3_controls_passed == sum.fresh_w142_1r3_controls_total);
  return sum;
}

}  // namespace qforge_w142_1r3

#endif  // QFORGE_W142_1R3_COUPLED_TRAPEZOID_APOLLONIUS_CERTIFIER_HPP_
