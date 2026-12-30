// ============================================================================
// feature_e_build5_engine.hpp — Project Lantern V72.2 / Feature E Build 5
//
// Fresh separately versioned numerical certification engine (V72.2 Build 5),
// branched cleanly from frozen Build 4 (Checkpoint 000009, untouched!).
// Never modifies archived Carbon W142 (407), Build 4, or original Cobalt V72.
//
// Standing Engineering Guardrails:
//   - Zero standard math/fenv/assert headers, zero libm.so ELF symbols, zero GMP
//   - Zero bare runtime assertion macros (fail-closed returns throughout)
//   - Strict IEEE-754 (-ffp-contract=off -fno-fast-math, deterministic -O0 == -O3)
//   - Exact pre-scaled query Q (never divides by 8)
//
// Six Inherited Feature E Repairs (Build 4) + Three Build 5 Upgrades:
//   FE_FIX_ORDERED_INTERVALS_AND_CARRY (1<<0): Checked carry + strict lo <= hi
//   FE_FIX_WIDE_SUM_AND_DIV            (1<<1): U192 Q112 denominator + safe div
//   FE_FIX_POSITIVE_EXP_TAIL           (1<<2): Strictly positive scaled exp tail
//   FE_FIX_NO_BYPASS_AND_FULL_BUDGET   (1<<3): Full budget; no uncertified bypass
//   FE_FIX_EXACT_11E_GATE_AND_ZERO     (1<<4): Scale-invariant 11*E <= ||h||_2 + zero rule
//   FE_FIX_VERIFIED_REFINEMENT         (1<<5): 42-word KulischWide + scaled Q112 + U192
//   B5_UPGRADE_COMPENSATED_DOT2        (1<<6): Exact Dekker TwoProd + Knuth TwoSum Dot2
//                                              + double-double common-shift subtraction
//   B5_UPGRADE_SCALED_FAST_ELO_ACCUM   (1<<7): Exact 26-bit split ln(2) outward scaled
//                                              fast_exp_lo + scaled w*V accumulation
//   B5_UPGRADE_C2_PAGE_SKIP_BUDGET     (1<<8): End-to-end C2 omitted-page error budget
//                                              integrated directly into 11*E <= ||h||_2
// ============================================================================
#pragma once

#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <vector>

#ifdef __FAST_MATH__
#error "feature_e_build5_engine.hpp forbids -ffast-math"
#endif

namespace qforge_v72_2_b5 {

using u8   = std::uint8_t;
using u16  = std::uint16_t;
using u32  = std::uint32_t;
using u64  = std::uint64_t;
using i32  = std::int32_t;
using i64  = std::int64_t;
using U128 = unsigned __int128;
using I128 = __int128;

// Inherited Feature E Build 4 repair switches + Build 5 upgrades
inline constexpr u32 FE_FIX_ORDERED_INTERVALS_AND_CARRY = 1U << 0;
inline constexpr u32 FE_FIX_WIDE_SUM_AND_DIV            = 1U << 1;
inline constexpr u32 FE_FIX_POSITIVE_EXP_TAIL           = 1U << 2;
inline constexpr u32 FE_FIX_NO_BYPASS_AND_FULL_BUDGET   = 1U << 3;
inline constexpr u32 FE_FIX_EXACT_11E_GATE_AND_ZERO     = 1U << 4;
inline constexpr u32 FE_FIX_VERIFIED_REFINEMENT         = 1U << 5;
inline constexpr u32 B5_UPGRADE_COMPENSATED_DOT2        = 1U << 6;
inline constexpr u32 B5_UPGRADE_SCALED_FAST_ELO_ACCUM   = 1U << 7;
inline constexpr u32 B5_UPGRADE_C2_PAGE_SKIP_BUDGET     = 1U << 8;

inline constexpr u32 FE_BUILD4_MASK                     = 0x03FU;
inline constexpr u32 B5_ALL_FEATURES                    = 0x1FFU;

enum class DeliveryFormatB5 : int {
  kFP64 = 0,
  kFP32 = 1,
  kBF16 = 2
};

enum class RouteStatusB5 : int {
  kCertifiedFastPath        = 0,
  kCertifiedUniformExact    = 1,
  kCertifiedVerifiedRefined = 2,
  kDeclinedUncertified      = 3,
  kInvalidInput             = 4
};

// ============================================================================
// SECTION 1: BITWISE IEEE-754 PRIMITIVES, OUTWARD ARITHMETIC & EXACT DOT2
// ============================================================================

inline constexpr double kU64B5    = 1.1102230246251565e-16;  // 2^-53 exact
inline constexpr double kInfB5    = std::numeric_limits<double>::infinity();
inline constexpr double kMinSubB5 = 4.9406564584124654e-324; // 2^-1074 exact

inline u64 f64_to_u64_b5(double x) noexcept { return std::bit_cast<u64>(x); }
inline double u64_to_f64_b5(u64 u) noexcept { return std::bit_cast<double>(u); }
inline u32 f32_to_u32_b5(float x) noexcept { return std::bit_cast<u32>(x); }
inline float u32_to_f32_b5(u32 u) noexcept { return std::bit_cast<float>(u); }

inline bool is_finite_f64_b5(double x) noexcept {
  return (f64_to_u64_b5(x) & 0x7FF0000000000000ULL) != 0x7FF0000000000000ULL;
}
inline bool is_nonneg_finite_f64_b5(double x) noexcept {
  return is_finite_f64_b5(x) && !(x < 0.0);
}
inline double fabs_f64_b5(double x) noexcept {
  return u64_to_f64_b5(f64_to_u64_b5(x) & 0x7FFFFFFFFFFFFFFFULL);
}

inline double next_up_nonneg_b5(double x) noexcept {
  if (!is_finite_f64_b5(x)) return kInfB5;
  if (x <= 0.0) return u64_to_f64_b5(1ULL);
  const u64 b = f64_to_u64_b5(x);
  return u64_to_f64_b5(b + 1ULL);
}
inline double next_down_nonneg_b5(double x) noexcept {
  if (!is_finite_f64_b5(x) || x <= 0.0) return 0.0;
  const u64 b = f64_to_u64_b5(x);
  return (b == 0ULL) ? 0.0 : u64_to_f64_b5(b - 1ULL);
}
inline double next_up_signed_b5(double x) noexcept {
  if (!is_finite_f64_b5(x)) return (x > 0.0) ? kInfB5 : x;
  if (x == 0.0) return u64_to_f64_b5(1ULL);
  const u64 b = f64_to_u64_b5(x);
  if (x > 0.0) return u64_to_f64_b5(b + 1ULL);
  const u64 mag = b & 0x7FFFFFFFFFFFFFFFULL;
  if (mag == 1ULL) return 0.0;
  return u64_to_f64_b5(0x8000000000000000ULL | (mag - 1ULL));
}
inline double next_down_signed_b5(double x) noexcept {
  return -next_up_signed_b5(-x);
}

// Strict IEEE-754 outward operations on nonnegative finite binary64
inline double add_up_nonneg_b5(double a, double b) noexcept {
  if (!is_finite_f64_b5(a) || !is_finite_f64_b5(b)) return kInfB5;
  if (a == 0.0) return b;
  if (b == 0.0) return a;
  const double s = a + b;
  if (!is_finite_f64_b5(s)) return kInfB5;
  const double bb = s - a;
  const double err = (a - (s - bb)) + (b - bb);
  return (err > 0.0) ? next_up_nonneg_b5(s) : s;
}

inline double add_down_nonneg_b5(double a, double b) noexcept {
  if (!is_finite_f64_b5(a) || !is_finite_f64_b5(b)) return 0.0;
  if (a <= 0.0) return (b > 0.0) ? b : 0.0;
  if (b <= 0.0) return a;
  const double s = a + b;
  if (!is_finite_f64_b5(s)) return std::numeric_limits<double>::max();
  const double bb = s - a;
  const double err = (a - (s - bb)) + (b - bb);
  return (err < 0.0) ? next_down_nonneg_b5(s) : s;
}

inline double sub_down_nonneg_b5(double a, double b) noexcept {
  if (!is_finite_f64_b5(a) || !is_finite_f64_b5(b) || a <= b) return 0.0;
  const double d = a - b;
  if (d <= 0.0) return 0.0;
  const double bb = d - a;
  const double err = (a - (d - bb)) - (b + bb);
  return (err < 0.0) ? next_down_nonneg_b5(d) : d;
}

inline double sub_up_nonneg_b5(double a, double b) noexcept {
  if (!is_finite_f64_b5(a) || !is_finite_f64_b5(b)) return kInfB5;
  if (a <= b) return 0.0;
  const double d = a - b;
  if (!is_finite_f64_b5(d)) return kInfB5;
  const double bb = d - a;
  const double err = (a - (d - bb)) - (b + bb);
  return (err > 0.0) ? next_up_nonneg_b5(d) : d;
}

inline double mul_up_nonneg_b5(double a, double b) noexcept {
  if (!is_finite_f64_b5(a) || !is_finite_f64_b5(b)) return kInfB5;
  if (a == 0.0 || b == 0.0) return 0.0;
  const double p = a * b;
  if (!is_finite_f64_b5(p)) return kInfB5;
  if (p == 0.0) return u64_to_f64_b5(1ULL);
  return next_up_nonneg_b5(p);
}

inline double mul_down_nonneg_b5(double a, double b) noexcept {
  if (!is_finite_f64_b5(a) || !is_finite_f64_b5(b) || a <= 0.0 || b <= 0.0) return 0.0;
  const double p = a * b;
  if (!is_finite_f64_b5(p) || p <= 0.0) return 0.0;
  return next_down_nonneg_b5(p);
}

inline double div_up_nonneg_b5(double a, double b) noexcept {
  if (!is_finite_f64_b5(a) || !is_finite_f64_b5(b) || !(b > 0.0)) return kInfB5;
  if (a <= 0.0) return 0.0;
  const double q = a / b;
  if (!is_finite_f64_b5(q)) return kInfB5;
  if (q == 0.0) return kMinSubB5;
  return next_up_nonneg_b5(q);
}

inline double div_down_nonneg_b5(double a, double b) noexcept {
  if (!is_finite_f64_b5(a) || !is_finite_f64_b5(b) || !(b > 0.0) || a <= 0.0) return 0.0;
  const double q = a / b;
  if (!is_finite_f64_b5(q) || q <= 0.0) return 0.0;
  return next_down_nonneg_b5(q);
}

inline double pow2_f64_b5(int e) noexcept {
  if (e > 1023) return kInfB5;
  if (e >= -1022) return u64_to_f64_b5(static_cast<u64>(e + 1023) << 52U);
  if (e >= -1074) return u64_to_f64_b5(1ULL << static_cast<unsigned>(e + 1074));
  return 0.0;
}

inline void decompose_pos_f64_b5(double x, u64& out_mant, int& out_exp) noexcept {
  const u64 b = f64_to_u64_b5(x);
  const int ef = static_cast<int>((b >> 52U) & 0x7FFULL);
  const u64 fr = b & ((1ULL << 52U) - 1ULL);
  if (ef == 0) {
    const int lz = __builtin_clzll(fr);
    const int sh = lz - 11;
    out_mant = fr << static_cast<unsigned>(sh);
    out_exp = -1074 - sh;
  } else {
    out_mant = (1ULL << 52U) | fr;
    out_exp = ef - 1075;
  }
}

// ============================================================================
// BUILD 5 UPGRADE 5A: EXACT KNUTH TwoSum & DEKKER TwoProd (ZERO FMA, ZERO libm)
// ============================================================================

// Exact Knuth TwoSum: whenever s = a + b is finite, a + b == s + e IDENTICALLY!
inline bool two_sum_b5(double a, double b, double& s, double& e) noexcept {
  s = a + b;
  if (!is_finite_f64_b5(s)) { e = 0.0; return false; }
  const double bb = s - a;
  e = (a - (s - bb)) + (b - bb);
  return is_finite_f64_b5(e);
}

// Exact Veltkamp-Dekker TwoProd (binary64 p=53, split 2^27+1 = 134217729.0, -ffp-contract=off):
// Whenever |a| and |b| lie in [2^-450, 2^450], NO intermediate overflows or hits subnormals,
// so a * b == p + e EXACTLY (out_err_hi = 0.0)!
// Outside that safe range, falls back cleanly to conservative outward error bound!
inline bool two_prod_dekker_b5(double a, double b, double& p, double& e, double& out_err_hi) noexcept {
  if (!is_finite_f64_b5(a) || !is_finite_f64_b5(b)) return false;
  if (a == 0.0 || b == 0.0) { p = 0.0; e = 0.0; out_err_hi = 0.0; return true; }
  const double aa = fabs_f64_b5(a);
  const double ab = fabs_f64_b5(b);
  // Safe normal Dekker domain: [2^-450, 2^450] (covers 100% of BF16/FP32 & ~10^-135..10^+135 FP64!)
  static const double kDekLo = pow2_f64_b5(-450);
  static const double kDekHi = pow2_f64_b5(450);
  if (aa >= kDekLo && aa <= kDekHi && ab >= kDekLo && ab <= kDekHi) {
    constexpr double kSplit = 134217729.0;  // 2^27 + 1 exact
    const double ca = kSplit * a;
    const double a_hi = ca - (ca - a);
    const double a_lo = a - a_hi;
    const double cb = kSplit * b;
    const double b_hi = cb - (cb - b);
    const double b_lo = b - b_hi;
    p = a * b;
    e = (((a_hi * b_hi - p) + a_hi * b_lo) + a_lo * b_hi) + a_lo * b_lo;
    out_err_hi = 0.0;
    return is_finite_f64_b5(p) && is_finite_f64_b5(e);
  }
  // Outside safe Dekker exponent band: conservative outward bound (never unsound!)
  p = a * b;
  if (!is_finite_f64_b5(p)) return false;
  e = 0.0;
  out_err_hi = (p == 0.0) ? kMinSubB5 : add_up_nonneg_b5(mul_up_nonneg_b5(fabs_f64_b5(p), kU64B5), kMinSubB5);
  return true;
}

// Compensated Dot2 state: exact value satisfies |exact - (hi + lo)| <= err_hi ALWAYS!
struct Dot2AccB5 {
  double hi = 0.0;
  double lo = 0.0;
  double err_hi = 0.0;

  bool add_exact_pair(double p_hi, double p_lo, double p_err_hi) noexcept {
    double s1 = 0.0, e1 = 0.0;
    if (!two_sum_b5(hi, p_hi, s1, e1)) return false;
    double t1 = 0.0, r1 = 0.0;
    if (!two_sum_b5(lo, e1, t1, r1)) return false;
    double t2 = 0.0, r2 = 0.0;
    if (!two_sum_b5(t1, p_lo, t2, r2)) return false;
    // Renormalize (s1, t2) -> (hi, lo) with exact TwoSum (zero error added!)
    if (!two_sum_b5(s1, t2, hi, lo)) return false;
    const double dropped = add_up_nonneg_b5(fabs_f64_b5(r1), fabs_f64_b5(r2));
    err_hi = add_up_nonneg_b5(err_hi, add_up_nonneg_b5(p_err_hi, dropped));
    return is_finite_f64_b5(err_hi);
  }
};

// Exact comparison of two normalized double-double midpoints (hi + lo)
inline int cmp_dd_b5(double hi_a, double lo_a, double hi_b, double lo_b) noexcept {
  if (hi_a != hi_b) return (hi_a < hi_b) ? -1 : 1;
  if (lo_a != lo_b) return (lo_a < lo_b) ? -1 : 1;
  return 0;
}

// Exact sqrt & scale-invariant L2 norm bounds (identical guarantees to Build 4)
inline double sqrt_rne_nonneg_b5(double x) noexcept {
  if (!is_finite_f64_b5(x)) return kInfB5;
  if (!(x > 0.0)) return 0.0;
  u64 m = 0ULL; int e = 0;
  decompose_pos_f64_b5(x, m, e);
  int e_tot = e + 52;
  double s = static_cast<double>(m) * pow2_f64_b5(-52);
  if ((e_tot & 1) != 0) { s *= 2.0; --e_tot; }
  double r = 0.5 * (s + 1.0);
  for (int i = 0; i < 8; ++i) r = 0.5 * (r + s / r);
  return r * pow2_f64_b5(e_tot / 2);
}

inline double sqrt_up_nonneg_b5(double x) noexcept {
  if (!is_finite_f64_b5(x)) return kInfB5;
  if (!(x > 0.0)) return 0.0;
  double r = sqrt_rne_nonneg_b5(x);
  u64 mx = 0ULL; int ex = 0;
  decompose_pos_f64_b5(x, mx, ex);
  const int shift_k = ((ex + 52) / 2);
  const double xs = x * pow2_f64_b5(-2 * shift_k);
  double rs = r * pow2_f64_b5(-shift_k);
  for (int i = 0; i < 4 && (rs * rs < xs || (mul_down_nonneg_b5(rs, rs) < xs)); ++i) {
    r = next_up_nonneg_b5(r);
    rs = r * pow2_f64_b5(-shift_k);
  }
  return r;
}

inline double sqrt_down_nonneg_b5(double x) noexcept {
  if (!is_finite_f64_b5(x) || !(x > 0.0)) return 0.0;
  double r = sqrt_rne_nonneg_b5(x);
  u64 mx = 0ULL; int ex = 0;
  decompose_pos_f64_b5(x, mx, ex);
  const int shift_k = ((ex + 52) / 2);
  const double xs = x * pow2_f64_b5(-2 * shift_k);
  double rs = r * pow2_f64_b5(-shift_k);
  for (int i = 0; i < 4 && (rs * rs > xs || (mul_up_nonneg_b5(rs, rs) > xs)); ++i) {
    r = next_down_nonneg_b5(r);
    rs = r * pow2_f64_b5(-shift_k);
  }
  return r;
}

inline void norm2_bounds_64_b5(const double v[64], double& out_lo, double& out_hi) noexcept {
  double m = 0.0;
  for (int c = 0; c < 64; ++c) {
    if (!is_finite_f64_b5(v[c])) { out_lo = 0.0; out_hi = kInfB5; return; }
    const double a = fabs_f64_b5(v[c]);
    if (a > m) m = a;
  }
  if (m == 0.0) { out_lo = 0.0; out_hi = 0.0; return; }
  u64 mm = 0ULL; int em_raw = 0;
  decompose_pos_f64_b5(m, mm, em_raw);
  const int e_m = em_raw + 52;
  const int step1 = -e_m / 2;
  const int step2 = -e_m - step1;
  const double sc1 = pow2_f64_b5(step1);
  const double sc2 = pow2_f64_b5(step2);

  double sq_lo = 0.0, sq_hi = 0.0;
  for (int c = 0; c < 64; ++c) {
    const double a = fabs_f64_b5(v[c]);
    if (a == 0.0) continue;
    const double s = (a * sc1) * sc2;
    const double s2_lo = mul_down_nonneg_b5(s, s);
    const double s2_hi = mul_up_nonneg_b5(s, s);
    sq_lo = add_down_nonneg_b5(sq_lo, s2_lo);
    sq_hi = add_up_nonneg_b5(sq_hi, s2_hi);
  }
  const double n_s_lo = sqrt_down_nonneg_b5(sq_lo);
  const double n_s_hi = sqrt_up_nonneg_b5(sq_hi);
  const int b1 = e_m / 2;
  const int b2 = e_m - b1;
  const double r1 = pow2_f64_b5(b1);
  const double r2 = pow2_f64_b5(b2);
  double lo = (n_s_lo * r1) * r2;
  if (lo < m) lo = m;
  double hi = mul_up_nonneg_b5(mul_up_nonneg_b5(n_s_hi, r1), r2);
  if (hi < lo) hi = next_up_nonneg_b5(lo);
  out_lo = lo;
  out_hi = hi;
}

inline double quantize_delivery_f64_b5(double x, DeliveryFormatB5 fmt) noexcept {
  if (!is_finite_f64_b5(x) || x == 0.0) return x;
  if (fmt == DeliveryFormatB5::kFP64) return x;
  if (fmt == DeliveryFormatB5::kFP32) return static_cast<double>(static_cast<float>(x));
  const u64 b = f64_to_u64_b5(x);
  const u64 sign = b >> 63U;
  const int ef = static_cast<int>((b >> 52U) & 0x7FFULL);
  const u64 fr = b & ((1ULL << 52U) - 1ULL);
  const int exp2 = ef - 1023;
  if (exp2 > 127) return sign ? -kInfB5 : kInfB5;
  if (exp2 < -134) return 0.0;
  if (exp2 >= -126) {
    u64 top7 = fr >> 45U;
    const u64 rem = fr & ((1ULL << 45U) - 1ULL);
    const u64 half = 1ULL << 44U;
    if (rem > half || (rem == half && (top7 & 1ULL) != 0ULL)) ++top7;
    int e_bf = exp2 + 127;
    if (top7 >= 128ULL) { top7 = 0ULL; ++e_bf; }
    if (e_bf >= 255) return sign ? -kInfB5 : kInfB5;
    const u32 f32 = (static_cast<u32>(sign) << 31U) | (static_cast<u32>(e_bf) << 23U) | (static_cast<u32>(top7) << 16U);
    return static_cast<double>(u32_to_f32_b5(f32));
  }
  const unsigned sh = static_cast<unsigned>(-81 - exp2);
  const u64 full_m = (1ULL << 52U) | fr;
  u64 q = full_m >> sh;
  const u64 rem = full_m & ((1ULL << sh) - 1ULL);
  const u64 half = 1ULL << (sh - 1U);
  if (rem > half || (rem == half && (q & 1ULL) != 0ULL)) ++q;
  if (q == 0ULL) return 0.0;
  if (q >= 128ULL) {
    const u32 f32 = (static_cast<u32>(sign) << 31U) | (1U << 23U);
    return static_cast<double>(u32_to_f32_b5(f32));
  }
  const u32 f32 = (static_cast<u32>(sign) << 31U) | (static_cast<u32>(q) << 16U);
  return static_cast<double>(u32_to_f32_b5(f32));
}

// ============================================================================
// SECTION 2: U192 & 42-WORD EXACT KULISCH SUPERACCUMULATOR (BUILD 4 VERIFIED)
// ============================================================================

struct U192 {
  u64 w[3]{0ULL, 0ULL, 0ULL};

  static constexpr U192 zero() noexcept { return U192{{0ULL, 0ULL, 0ULL}}; }
  static constexpr U192 from_u64(u64 x) noexcept { return U192{{x, 0ULL, 0ULL}}; }
  static constexpr U192 from_u128(U128 x) noexcept {
    return U192{{static_cast<u64>(x), static_cast<u64>(x >> 64U), 0ULL}};
  }
  bool is_zero() const noexcept { return (w[0] | w[1] | w[2]) == 0ULL; }
  int bit_length() const noexcept {
    if (w[2] != 0ULL) return 192 - __builtin_clzll(w[2]);
    if (w[1] != 0ULL) return 128 - __builtin_clzll(w[1]);
    if (w[0] != 0ULL) return 64 - __builtin_clzll(w[0]);
    return 0;
  }
  static int cmp(const U192& a, const U192& b) noexcept {
    for (int i = 2; i >= 0; --i) {
      if (a.w[i] != b.w[i]) return (a.w[i] < b.w[i]) ? -1 : 1;
    }
    return 0;
  }
  static bool add_checked(const U192& a, const U192& b, U192& out) noexcept {
    U128 c = 0U;
    for (int i = 0; i < 3; ++i) {
      c = U128(a.w[i]) + U128(b.w[i]) + (c >> 64U);
      out.w[i] = static_cast<u64>(c);
    }
    return (c >> 64U) == 0U;
  }
  static bool sub_checked(const U192& a, const U192& b, U192& out) noexcept {
    u64 borrow = 0ULL;
    for (int i = 0; i < 3; ++i) {
      const U128 sub = U128(b.w[i]) + U128(borrow);
      if (U128(a.w[i]) >= sub) {
        out.w[i] = static_cast<u64>(U128(a.w[i]) - sub);
        borrow = 0ULL;
      } else {
        out.w[i] = static_cast<u64>((U128(1ULL) << 64U) + U128(a.w[i]) - sub);
        borrow = 1ULL;
      }
    }
    return borrow == 0ULL;
  }
  static U192 mul_u64_u128(u64 a, U128 b) noexcept {
    const u64 b0 = static_cast<u64>(b);
    const u64 b1 = static_cast<u64>(b >> 64U);
    const U128 p0 = U128(a) * U128(b0);
    const U128 p1 = U128(a) * U128(b1) + (p0 >> 64U);
    return U192{{static_cast<u64>(p0), static_cast<u64>(p1), static_cast<u64>(p1 >> 64U)}};
  }
  static bool div_u192_by_u128_u64(const U192& a, U128 b, u64& out_q) noexcept {
    if (b == 0U) return false;
    const U192 d = from_u128(b);
    const U192 top = U192{{0ULL, d.w[0], d.w[1]}};
    if (d.w[2] == 0ULL && d.w[1] < (1ULL << 63U) && cmp(a, top) >= 0) {
      U192 rem = a;
      U192 q192 = zero();
      for (int bit = 64; bit >= 0; --bit) {
        U192 sh = d;
        if (bit >= 64) {
          if (sh.w[1] != 0ULL || sh.w[2] != 0ULL) continue;
          sh = U192{{0ULL, sh.w[0], 0ULL}};
        } else if (bit > 0) {
          const unsigned u = static_cast<unsigned>(bit);
          if ((sh.w[2] >> (64U - u)) != 0ULL) continue;
          sh = U192{{sh.w[0] << u, (sh.w[1] << u) | (sh.w[0] >> (64U - u)),
                     (sh.w[2] << u) | (sh.w[1] >> (64U - u))}};
        }
        if (cmp(rem, sh) >= 0) {
          if (bit == 64) return false;
          sub_checked(rem, sh, rem);
          q192.w[0] |= (1ULL << static_cast<unsigned>(bit));
        }
      }
      out_q = q192.w[0];
      return true;
    }
    U192 rem = a;
    u64 q = 0ULL;
    for (int bit = 63; bit >= 0; --bit) {
      const unsigned u = static_cast<unsigned>(bit);
      U192 sh{};
      if (u == 0U) {
        sh = d;
      } else {
        if ((d.w[1] >> (64U - u)) != 0ULL) continue;
        sh.w[0] = d.w[0] << u;
        sh.w[1] = (d.w[1] << u) | (d.w[0] >> (64U - u));
        sh.w[2] = (d.w[1] >> (64U - u));
      }
      if (cmp(rem, sh) >= 0) {
        sub_checked(rem, sh, rem);
        q |= (1ULL << u);
      }
    }
    out_q = q;
    return true;
  }
  static bool div_ratio_scaled_u128(
      const U192& num, const U192& den, int n_bits, U128& out_quo, bool& out_exact) noexcept {
    if (den.is_zero() || n_bits < 0 || n_bits > 127) return false;
    if (num.is_zero()) { out_quo = 0U; out_exact = true; return true; }
    if (cmp(num, den) > 0) return false;
    if (cmp(num, den) == 0) {
      out_quo = (U128(1ULL) << static_cast<unsigned>(n_bits));
      out_exact = true;
      return true;
    }
    U192 rem = num;
    U128 quo = 0U;
    for (int b = n_bits - 1; b >= 0; --b) {
      U192 d_minus_r{};
      if (!sub_checked(den, rem, d_minus_r)) return false;
      if (cmp(rem, d_minus_r) >= 0) {
        if (!sub_checked(rem, d_minus_r, rem)) return false;
        quo |= (U128(1ULL) << static_cast<unsigned>(b));
      } else {
        U192 doubled{};
        if (!add_checked(rem, rem, doubled)) return false;
        rem = doubled;
      }
    }
    out_quo = quo;
    out_exact = rem.is_zero();
    return true;
  }
};

inline void mul_q112_u128_bounds_b5(U128 a, U128 b, U128& out_lo, U128& out_hi) noexcept {
  const u64 a0 = static_cast<u64>(a);
  const u64 a1 = static_cast<u64>(a >> 64U);
  const u64 b0 = static_cast<u64>(b);
  const u64 b1 = static_cast<u64>(b >> 64U);
  const U128 p00 = U128(a0) * U128(b0);
  const U128 p01 = U128(a0) * U128(b1);
  const U128 p10 = U128(a1) * U128(b0);
  const U128 p11 = U128(a1) * U128(b1);
  const U128 mid = (p00 >> 64U) + U128(static_cast<u64>(p01)) + U128(static_cast<u64>(p10));
  const U128 hi  = p11 + (p01 >> 64U) + (p10 >> 64U) + (mid >> 64U);
  const u64 low0 = static_cast<u64>(p00);
  const u64 low1 = static_cast<u64>(mid);
  const U128 q = (hi << 16U) | (U128(low1) >> 48U);
  const bool rem_nz = (low0 != 0ULL) || ((low1 & ((1ULL << 48U) - 1ULL)) != 0ULL);
  out_lo = q;
  out_hi = q + (rem_nz ? 1U : 0U);
}

struct FinalizeCoordB5 {
  bool valid = false;
  double h_pre = 0.0;
  double z_deliv = 0.0;
  double f64_err_hi = 0.0;
  double out_err_hi = 0.0;
  double total_err_hi = 0.0;
  bool exact_is_zero = false;
};

struct KulischWideB5 {
  static constexpr int kWords = 42;
  static constexpr int kBaseExp = -2112;
  static constexpr int kTotalBits = kWords * 64;
  u64 w[kWords]{};

  void clear() noexcept { std::memset(w, 0, sizeof(w)); }
  bool is_negative() const noexcept { return (w[kWords - 1] >> 63U) != 0ULL; }
  bool is_zero() const noexcept {
    u64 acc = 0ULL;
    for (int i = 0; i < kWords; ++i) acc |= w[i];
    return acc == 0ULL;
  }

  bool add_u128_at_exp(bool neg, U128 mag, i64 exp2, bool& out_had_underflow, i64& out_uf_max_exp) noexcept {
    if (mag == 0U) return true;
    const u64 hi64 = static_cast<u64>(mag >> 64U);
    const u64 lo64 = static_cast<u64>(mag);
    const int mag_bits = (hi64 != 0ULL) ? (128 - __builtin_clzll(hi64)) : (64 - __builtin_clzll(lo64));
    if (exp2 + mag_bits >= kBaseExp + kTotalBits - 2) return false;
    if (exp2 < kBaseExp) {
      const i64 drop = kBaseExp - exp2;
      out_had_underflow = true;
      const i64 dropped_hi_exp = (drop >= 128) ? (exp2 + mag_bits) : kBaseExp;
      if (dropped_hi_exp > out_uf_max_exp) out_uf_max_exp = dropped_hi_exp;
      if (drop >= 128) return true;
      mag >>= static_cast<unsigned>(drop);
      exp2 = kBaseExp;
      if (mag == 0U) return true;
    }
    const int bit_pos = static_cast<int>(exp2 - kBaseExp);
    const int wi = bit_pos >> 6;
    const unsigned bi = static_cast<unsigned>(bit_pos & 63);
    u64 add_lo = static_cast<u64>(mag);
    u64 add_hi = static_cast<u64>(mag >> 64U);
    u64 limbs[3]{0ULL, 0ULL, 0ULL};
    if (bi == 0U) { limbs[0] = add_lo; limbs[1] = add_hi; }
    else {
      limbs[0] = add_lo << bi;
      limbs[1] = (add_hi << bi) | (add_lo >> (64U - bi));
      limbs[2] = add_hi >> (64U - bi);
    }
    if (!neg) {
      U128 carry = 0U;
      for (int k = 0; k < 3 && wi + k < kWords; ++k) {
        carry = U128(w[wi + k]) + U128(limbs[k]) + (carry >> 64U);
        w[wi + k] = static_cast<u64>(carry);
      }
      for (int idx = wi + 3; idx < kWords && (carry >> 64U) != 0U; ++idx) {
        carry = U128(w[idx]) + (carry >> 64U);
        w[idx] = static_cast<u64>(carry);
      }
    } else {
      u64 borrow = 0ULL;
      for (int k = 0; k < 3 && wi + k < kWords; ++k) {
        const U128 sub = U128(limbs[k]) + U128(borrow);
        if (U128(w[wi + k]) >= sub) {
          w[wi + k] = static_cast<u64>(U128(w[wi + k]) - sub);
          borrow = 0ULL;
        } else {
          w[wi + k] = static_cast<u64>((U128(1ULL) << 64U) + U128(w[wi + k]) - sub);
          borrow = 1ULL;
        }
      }
      for (int idx = wi + 3; idx < kWords && borrow != 0ULL; ++idx) {
        if (w[idx] >= borrow) { w[idx] -= borrow; borrow = 0ULL; }
        else { w[idx] = ~0ULL; borrow = 1ULL; }
      }
    }
    return true;
  }

  bool add_f64_product(double a, double b) noexcept {
    if (!is_finite_f64_b5(a) || !is_finite_f64_b5(b)) return false;
    if (a == 0.0 || b == 0.0) return true;
    const bool neg = ((f64_to_u64_b5(a) ^ f64_to_u64_b5(b)) >> 63U) != 0ULL;
    u64 ma = 0ULL, mb = 0ULL; int ea = 0, eb = 0;
    decompose_pos_f64_b5(fabs_f64_b5(a), ma, ea);
    decompose_pos_f64_b5(fabs_f64_b5(b), mb, eb);
    bool uf = false; i64 uf_e = -1000000;
    const bool ok = add_u128_at_exp(neg, U128(ma) * U128(mb), i64(ea) + i64(eb), uf, uf_e);
    return ok && !uf;
  }

  static void sub_exact(const KulischWideB5& a, const KulischWideB5& b, KulischWideB5& out) noexcept {
    u64 borrow = 0ULL;
    for (int i = 0; i < kWords; ++i) {
      const U128 sub = U128(b.w[i]) + U128(borrow);
      if (U128(a.w[i]) >= sub) {
        out.w[i] = static_cast<u64>(U128(a.w[i]) - sub);
        borrow = 0ULL;
      } else {
        out.w[i] = static_cast<u64>((U128(1ULL) << 64U) + U128(a.w[i]) - sub);
        borrow = 1ULL;
      }
    }
  }

  static int cmp_signed(const KulischWideB5& a, const KulischWideB5& b) noexcept {
    const bool na = a.is_negative(), nb = b.is_negative();
    if (na != nb) return na ? -1 : 1;
    for (int i = kWords - 1; i >= 0; --i) {
      if (a.w[i] != b.w[i]) return (a.w[i] < b.w[i]) ? -1 : 1;
    }
    return 0;
  }

  static bool mul_nonneg_by_f64(const KulischWideB5& in, double s, KulischWideB5& out) noexcept {
    if (!is_finite_f64_b5(s) || s < 0.0 || in.is_negative()) return false;
    out.clear();
    if (s == 0.0 || in.is_zero()) return true;
    u64 ms = 0ULL; int es = 0;
    decompose_pos_f64_b5(s, ms, es);
    bool uf = false; i64 ufe = -1000000;
    for (int i = 0; i < kWords; ++i) {
      if (in.w[i] == 0ULL) continue;
      if (!out.add_u128_at_exp(false, U128(in.w[i]) * U128(ms), i64(kBaseExp + i * 64) + i64(es), uf, ufe)) {
        return false;
      }
    }
    return !uf;
  }

  void abs_words(u64 mag[kWords], bool& neg) const noexcept {
    neg = is_negative();
    if (!neg) { std::memcpy(mag, w, sizeof(w)); return; }
    u64 carry = 1ULL;
    for (int i = 0; i < kWords; ++i) {
      const U128 s = U128(~w[i]) + U128(carry);
      mag[i] = static_cast<u64>(s);
      carry = static_cast<u64>(s >> 64U);
    }
  }

  FinalizeCoordB5 finalize_to_mode(DeliveryFormatB5 fmt) const noexcept {
    FinalizeCoordB5 res{};
    u64 mag[kWords]{};
    bool neg = false;
    abs_words(mag, neg);
    int top_bit = -1;
    for (int i = kWords - 1; i >= 0; --i) {
      if (mag[i] != 0ULL) { top_bit = i * 64 + (63 - __builtin_clzll(mag[i])); break; }
    }
    if (top_bit < 0) {
      res.valid = true; res.exact_is_zero = true; return res;
    }
    const int msb_exp = kBaseExp + top_bit;
    if (msb_exp > 1023) { res.valid = false; return res; }
    auto get_bit = [&](int b) noexcept -> u64 {
      if (b < 0 || b >= kTotalBits) return 0ULL;
      return (mag[b >> 6] >> static_cast<unsigned>(b & 63)) & 1ULL;
    };
    auto any_below = [&](int b) noexcept -> bool {
      if (b <= 0) return false;
      const int full_w = b >> 6;
      const unsigned rem_b = static_cast<unsigned>(b & 63);
      for (int i = 0; i < full_w && i < kWords; ++i) {
        if (mag[i] != 0ULL) return true;
      }
      if (full_w < kWords && rem_b > 0U && (mag[full_w] & ((1ULL << rem_b) - 1ULL)) != 0ULL) return true;
      return false;
    };
    auto round_to_ieee = [&](int p_bits, int emin, int emax, bool& ok_fmt, double& out_val, double& out_err_hi) noexcept {
      ok_fmt = true;
      const int esub_lsb = emin - (p_bits - 1);
      if (msb_exp > emax) { ok_fmt = false; out_val = kInfB5; out_err_hi = kInfB5; return; }
      if (msb_exp < esub_lsb - 1) {
        out_val = 0.0;
        const double ub = pow2_f64_b5(msb_exp + 1);
        out_err_hi = (ub > 0.0) ? ub : kMinSubB5;
        return;
      }
      const int lsb_exp = (msb_exp >= emin) ? (msb_exp - (p_bits - 1)) : esub_lsb;
      const int lsb_bit = lsb_exp - kBaseExp;
      u64 q = 0ULL;
      for (int b = top_bit; b >= lsb_bit; --b) q = (q << 1U) | get_bit(b);
      const u64 round_bit = get_bit(lsb_bit - 1);
      const bool sticky = any_below(lsb_bit - 1);
      const bool exact_fit = (round_bit == 0ULL) && !sticky;
      if (round_bit != 0ULL && (sticky || (q & 1ULL) != 0ULL)) ++q;
      int eff_msb_exp = msb_exp;
      if (msb_exp >= emin && q >= (1ULL << static_cast<unsigned>(p_bits))) {
        q >>= 1U; ++eff_msb_exp;
        if (eff_msb_exp > emax) { ok_fmt = false; out_val = kInfB5; out_err_hi = kInfB5; return; }
      }
      double val = 0.0;
      if (q != 0ULL) {
        const int eff_lsb_exp = (eff_msb_exp > msb_exp && msb_exp >= emin) ? (lsb_exp + 1) : lsb_exp;
        val = static_cast<double>(q) * pow2_f64_b5(eff_lsb_exp);
        if (neg) val = -val;
      }
      out_val = val;
      if (exact_fit) {
        out_err_hi = 0.0;
      } else {
        const double half_ulp = pow2_f64_b5(lsb_exp - 1);
        out_err_hi = (half_ulp > 0.0) ? half_ulp : kMinSubB5;
      }
    };

    bool ok64 = false, ok_del = false;
    round_to_ieee(53, -1022, 1023, ok64, res.h_pre, res.f64_err_hi);
    if (!ok64) { res.valid = false; return res; }
    if (fmt == DeliveryFormatB5::kFP64) {
      res.z_deliv = res.h_pre; res.out_err_hi = 0.0; res.total_err_hi = res.f64_err_hi; ok_del = true;
    } else if (fmt == DeliveryFormatB5::kFP32) {
      round_to_ieee(24, -126, 127, ok_del, res.z_deliv, res.total_err_hi);
      const double diff = fabs_f64_b5(res.h_pre - res.z_deliv);
      res.out_err_hi = (res.h_pre == res.z_deliv) ? 0.0 : next_up_nonneg_b5(diff);
    } else {
      round_to_ieee(8, -126, 127, ok_del, res.z_deliv, res.total_err_hi);
      const double diff = fabs_f64_b5(res.h_pre - res.z_deliv);
      res.out_err_hi = (res.h_pre == res.z_deliv) ? 0.0 : next_up_nonneg_b5(diff);
    }
    res.valid = ok_del;
    return res;
  }
};

// ============================================================================
// SECTION 3: BUILD 5 UPGRADE 5B — RIGOROUS SCALED-EXPONENT FAST EXP [LO, HI]
//   Exact 26-bit split ln(2) = kLn2A + [kLn2BLo, kLn2BHi] (rel gap 2.39e-24!)
//   Every single arithmetic op in both fast_exp_lo and fast_exp_hi is strictly
//   outward-rounded (zero heuristic safety factors!).
// ============================================================================

inline constexpr U128 kOneQ112B5   = (U128(1ULL) << 112U);
inline constexpr U128 kLn2Q112LoB5 = (U128(0x0000b17217f7d1cfULL) << 64U) | 0x79abc9e3b39803f2ULL;
inline constexpr U128 kLn2Q112HiB5 = kLn2Q112LoB5 + 1U;

// Exact rational-verified binary64 split of ln(2):
//   kLn2A   = 0x3fe62e42f8000000 (bottom 27 bits ZERO => k * kLn2A EXACT for all 0 <= k < 2^27!)
//   kLn2BLo = 0x3e4be8e7bcd5e4f1 < ln(2) - kLn2A < 0x3e4be8e7bcd5e4f2 = kLn2BHi
inline constexpr u64 kLn2AHexB5   = 0x3fe62e42f8000000ULL;
inline constexpr u64 kLn2BLoHexB5 = 0x3e4be8e7bcd5e4f1ULL;
inline constexpr u64 kLn2BHiHexB5 = 0x3e4be8e7bcd5e4f2ULL;
// 3 ULPs strictly below 1/ln(2) so floor(g * kInvLn2LoB5) <= g / ln(2) ALWAYS!
inline constexpr double kInvLn2LoB5 = 1.4426950408889627;

struct ScaledExpIntervalB5 {
  U128 m_lo = 0U;
  U128 m_hi = 0U;
  i64  exp2 = 0;
  bool valid = false;
};

inline void exp_neg_small_q112_interval_b5(U128 r_lo, U128 r_hi, U128& out_e_lo, U128& out_e_hi) noexcept {
  auto eval_bound = [](U128 r, bool want_upper) noexcept -> U128 {
    if (r == 0U) return kOneQ112B5;
    I128 acc = static_cast<I128>(kOneQ112B5);
    U128 t_lo = kOneQ112B5, t_hi = kOneQ112B5;
    const int max_n = want_upper ? 36 : 35;
    for (int n = 1; n <= max_n; ++n) {
      U128 p_lo = 0U, p_hi = 0U, d_hi = 0U, d_lo = 0U;
      mul_q112_u128_bounds_b5(t_lo, r, p_lo, d_hi);
      mul_q112_u128_bounds_b5(t_hi, r, d_lo, p_hi);
      t_lo = p_lo / static_cast<unsigned>(n);
      t_hi = (p_hi + static_cast<unsigned>(n - 1)) / static_cast<unsigned>(n);
      if ((n & 1) != 0) acc -= static_cast<I128>(want_upper ? t_lo : t_hi);
      else              acc += static_cast<I128>(want_upper ? t_hi : t_lo);
    }
    if (acc < 0) acc = 0;
    if (static_cast<U128>(acc) > kOneQ112B5) acc = static_cast<I128>(kOneQ112B5);
    return static_cast<U128>(acc);
  };
  out_e_lo = eval_bound(r_hi, false);
  out_e_hi = eval_bound(r_lo, true);
  if (out_e_lo > out_e_hi) out_e_lo = out_e_hi;
}

inline ScaledExpIntervalB5 exp_neg_kulisch_scaled_b5(const KulischWideB5& gap) noexcept {
  ScaledExpIntervalB5 res{};
  if (gap.is_negative()) return res;
  if (gap.is_zero()) { res.m_lo = kOneQ112B5; res.m_hi = kOneQ112B5; res.exp2 = 0; res.valid = true; return res; }
  bool huge_gap = false;
  for (int i = 34; i < KulischWideB5::kWords; ++i) { if (gap.w[i] != 0ULL) huge_gap = true; }
  if (!huge_gap && (gap.w[33] >> 30U) != 0ULL) huge_gap = true;
  if (huge_gap) { res.m_lo = 0U; res.m_hi = kOneQ112B5; res.exp2 = -1000000000LL; res.valid = true; return res; }
  bool low_nz = false;
  for (int i = 0; i < 31; ++i) { if (gap.w[i] != 0ULL) { low_nz = true; break; } }
  if (!low_nz && (gap.w[31] & 0xFFFFULL) != 0ULL) low_nz = true;
  U192 g_lo{};
  g_lo.w[0] = (gap.w[31] >> 16U) | (gap.w[32] << 48U);
  g_lo.w[1] = (gap.w[32] >> 16U) | (gap.w[33] << 48U);
  g_lo.w[2] = (gap.w[33] >> 16U);
  U192 g_hi = g_lo;
  if (low_nz && !U192::add_checked(g_lo, U192::from_u64(1ULL), g_hi)) return res;
  u64 k_steps = 0ULL;
  if (!U192::div_u192_by_u128_u64(g_lo, kLn2Q112HiB5, k_steps)) return res;
  const U192 prod_hi = U192::mul_u64_u128(k_steps, kLn2Q112HiB5);
  const U192 prod_lo = U192::mul_u64_u128(k_steps, kLn2Q112LoB5);
  U192 r_lo_192 = U192::zero();
  if (U192::cmp(g_lo, prod_hi) > 0 && !U192::sub_checked(g_lo, prod_hi, r_lo_192)) return res;
  U192 r_hi_192 = U192::zero();
  if (!U192::sub_checked(g_hi, prod_lo, r_hi_192)) return res;
  if (r_lo_192.w[2] != 0ULL || r_hi_192.w[2] != 0ULL) return res;
  const U128 r_lo = (U128(r_lo_192.w[1]) << 64U) | U128(r_lo_192.w[0]);
  const U128 r_hi = (U128(r_hi_192.w[1]) << 64U) | U128(r_hi_192.w[0]);
  if (r_lo > r_hi || r_hi > (kOneQ112B5 * 85U) / 100U) return res;
  U128 e_lo = 0U, e_hi = 0U;
  exp_neg_small_q112_interval_b5(r_lo, r_hi, e_lo, e_hi);
  if (e_lo > e_hi) return res;
  res.m_lo = e_lo; res.m_hi = e_hi; res.exp2 = -static_cast<i64>(k_steps); res.valid = true;
  return res;
}

// Fast binary64 scaled-exponent range reduction: given g > 0 (< 9e7), produces
// exact k >= 0 and rigorous [r_lo, r_hi] such that r_lo <= g - k*ln(2) <= r_hi!
inline bool fast_exp_reduce_b5(double g, i64& out_k, double& out_r_lo, double& out_r_hi) noexcept {
  const double kLn2A   = u64_to_f64_b5(kLn2AHexB5);
  const double kLn2BLo = u64_to_f64_b5(kLn2BLoHexB5);
  const double kLn2BHi = u64_to_f64_b5(kLn2BHiHexB5);
  i64 k = static_cast<i64>(g * kInvLn2LoB5);
  if (k < 0) k = 0;
  if (k >= (1LL << 27)) return false;  // caller handles huge g >= 9e7 safely!
  // Check exact k*kLn2A <= g (guaranteed by kInvLn2LoB5, double-checked at runtime!)
  while (k > 0 && static_cast<double>(k) * kLn2A > g) --k;
  const double kf = static_cast<double>(k);
  const double ka = kf * kLn2A;  // 100% EXACT in IEEE-754 binary64 (26 + 27 = 53 bits!)
  double rem1 = 0.0, rem1_err = 0.0;
  if (!two_sum_b5(g, -ka, rem1, rem1_err)) return false;
  // Bracket exact (rem1 + rem1_err) outward (handles signed rem1_err cleanly!)
  double rem1_lo = rem1, rem1_hi = rem1;
  if (rem1_err > 0.0) {
    rem1_lo = rem1;
    rem1_hi = add_up_nonneg_b5(rem1, rem1_err);
  } else if (rem1_err < 0.0) {
    rem1_lo = sub_down_nonneg_b5(rem1, -rem1_err);
    rem1_hi = rem1;
  }
  const double kb_lo = mul_down_nonneg_b5(kf, kLn2BLo);
  const double kb_hi = mul_up_nonneg_b5(kf, kLn2BHi);
  if (rem1_hi < kb_lo) {
    // Extremely rare edge where g < k*ln(2): decrement k by 1 and retry once
    if (k > 0) {
      --k;
      const double kf2 = static_cast<double>(k);
      const double ka2 = kf2 * kLn2A;
      if (!two_sum_b5(g, -ka2, rem1, rem1_err)) return false;
      rem1_lo = (rem1_err < 0.0) ? sub_down_nonneg_b5(rem1, -rem1_err) : rem1;
      rem1_hi = (rem1_err > 0.0) ? add_up_nonneg_b5(rem1, rem1_err) : rem1;
      const double kb_lo2 = mul_down_nonneg_b5(kf2, kLn2BLo);
      const double kb_hi2 = mul_up_nonneg_b5(kf2, kLn2BHi);
      out_k = k;
      out_r_lo = sub_down_nonneg_b5(rem1_lo, kb_hi2);
      out_r_hi = sub_up_nonneg_b5(rem1_hi, kb_lo2);
      return out_r_lo <= out_r_hi;
    }
    return false;
  }
  out_k = k;
  out_r_lo = sub_down_nonneg_b5(rem1_lo, kb_hi);
  out_r_hi = sub_up_nonneg_b5(rem1_hi, kb_lo);
  return out_r_lo <= out_r_hi;
}

// Rigorous scaled-exponent UPPER bound on exp(x_hi) for finite x_hi <= 0:
// Guarantees exp(x_hi) <= out_mant_hi * 2^out_exp2 AND out_mant_hi > 0 ALWAYS!
inline void fast_exp_hi_scaled_f64_b5(double x_hi, double& out_mant_hi, i64& out_exp2) noexcept {
  if (x_hi >= 0.0) { out_mant_hi = 1.0; out_exp2 = 0LL; return; }
  if (!is_finite_f64_b5(x_hi)) { out_mant_hi = 1.0; out_exp2 = -1000000000LL; return; }
  const double g = -x_hi;
  if (g >= 9.0e7) {
    // Still sound: k <= g / ln(2) => exp(-g) <= 2^(-k)
    const i64 k_big = (g >= 1.0e9) ? 1000000000LL : static_cast<i64>(g * kInvLn2LoB5);
    out_mant_hi = 1.0;
    out_exp2 = -k_big;
    return;
  }
  i64 k = 0;
  double r_lo = 0.0, r_hi = 0.0;
  if (!fast_exp_reduce_b5(g, k, r_lo, r_hi)) {
    const i64 ks = static_cast<i64>(g * kInvLn2LoB5);
    out_mant_hi = 1.0;
    out_exp2 = (ks > 0) ? -ks : 0LL;
    return;
  }
  if (r_lo == 0.0 || r_lo > 0.90) {
    out_mant_hi = 1.0;
    out_exp2 = -k;
    return;
  }
  // Strictly outward alternating Taylor UPPER bound stopping at even n = 16:
  // sum_{n=0}^{16} (-r_lo)^n / n! >= exp(-r_lo) for r_lo in (0, 0.90]!
  double acc_hi = 1.0;
  double t_lo = 1.0, t_hi = 1.0;
  for (int n = 1; n <= 16; ++n) {
    const double dn = static_cast<double>(n);
    t_lo = div_down_nonneg_b5(mul_down_nonneg_b5(t_lo, r_lo), dn);
    t_hi = div_up_nonneg_b5(mul_up_nonneg_b5(t_hi, r_lo), dn);
    if ((n & 1) != 0) acc_hi = sub_up_nonneg_b5(acc_hi, t_lo);
    else              acc_hi = add_up_nonneg_b5(acc_hi, t_hi);
  }
  if (!is_finite_f64_b5(acc_hi) || acc_hi > 1.0) acc_hi = 1.0;
  if (!(acc_hi > 0.0)) acc_hi = kMinSubB5;
  out_mant_hi = acc_hi;
  out_exp2 = -k;
}

// BUILD 5 UPGRADE 5B: Rigorous scaled-exponent LOWER bound on exp(x_lo) for finite x_lo <= 0!
// Guarantees 0 <= out_mant_lo * 2^out_exp2 <= exp(x_lo) for ALL x_lo (including -708..-744..-65536)!
inline void fast_exp_lo_scaled_f64_b5(double x_lo, double& out_mant_lo, i64& out_exp2) noexcept {
  if (x_lo >= 0.0) { out_mant_lo = 1.0; out_exp2 = 0LL; return; }
  if (!is_finite_f64_b5(x_lo)) { out_mant_lo = 0.0; out_exp2 = -1000000000LL; return; }
  const double g = -x_lo;
  if (g >= 9.0e7) { out_mant_lo = 0.0; out_exp2 = -1000000000LL; return; }
  i64 k = 0;
  double r_lo = 0.0, r_hi = 0.0;
  if (!fast_exp_reduce_b5(g, k, r_lo, r_hi) || r_hi > 0.90) {
    out_mant_lo = 0.0;
    out_exp2 = -k;
    return;
  }
  if (r_hi == 0.0) { out_mant_lo = 1.0; out_exp2 = -k; return; }
  // Strictly outward alternating Taylor LOWER bound stopping at odd n = 17:
  // sum_{n=0}^{17} (-r_hi)^n / n! <= exp(-r_hi) for r_hi in (0, 0.90]!
  double acc_lo = 1.0;
  double t_lo = 1.0, t_hi = 1.0;
  for (int n = 1; n <= 17; ++n) {
    const double dn = static_cast<double>(n);
    t_lo = div_down_nonneg_b5(mul_down_nonneg_b5(t_lo, r_hi), dn);
    t_hi = div_up_nonneg_b5(mul_up_nonneg_b5(t_hi, r_hi), dn);
    if ((n & 1) != 0) acc_lo = sub_down_nonneg_b5(acc_lo, t_hi);
    else              acc_lo = add_down_nonneg_b5(acc_lo, t_lo);
  }
  if (!is_finite_f64_b5(acc_lo) || acc_lo < 0.0) acc_lo = 0.0;
  if (acc_lo > 1.0) acc_lo = 1.0;
  out_mant_lo = acc_lo;
  out_exp2 = -k;
}

inline double scaled_nonneg_to_f64_up_b5(double mant_hi, i64 exp2) noexcept {
  if (!is_finite_f64_b5(mant_hi)) return kInfB5;
  if (!(mant_hi > 0.0)) return 0.0;
  u64 m = 0ULL; int em = 0;
  decompose_pos_f64_b5(mant_hi, m, em);
  const i64 total_msb_exp = i64(em) + 52LL + exp2;
  if (total_msb_exp > 1023LL) return kInfB5;
  if (total_msb_exp < -1074LL) return kMinSubB5;
  const double base = static_cast<double>(m) * pow2_f64_b5(-52);
  const i64 e1 = total_msb_exp / 2;
  const i64 e2 = total_msb_exp - e1;
  const double res = mul_up_nonneg_b5(mul_up_nonneg_b5(base, pow2_f64_b5(int(e1))), pow2_f64_b5(int(e2)));
  return (res > 0.0) ? res : kMinSubB5;
}

inline double scaled_nonneg_to_f64_down_b5(double mant_lo, i64 exp2) noexcept {
  if (!is_finite_f64_b5(mant_lo) || !(mant_lo > 0.0)) return 0.0;
  u64 m = 0ULL; int em = 0;
  decompose_pos_f64_b5(mant_lo, m, em);
  const i64 total_msb_exp = i64(em) + 52LL + exp2;
  if (total_msb_exp > 1023LL) return pow2_f64_b5(1023);
  if (total_msb_exp < -1074LL) return 0.0;
  const double base = static_cast<double>(m) * pow2_f64_b5(-52);
  const i64 e1 = total_msb_exp / 2;
  const i64 e2 = total_msb_exp - e1;
  return mul_down_nonneg_b5(mul_down_nonneg_b5(base, pow2_f64_b5(int(e1))), pow2_f64_b5(int(e2)));
}

// ============================================================================
// SECTION 4: ERROR BUDGET & EXACT 11*E <= ||h||_2 GATE
// ============================================================================

struct CertBudgetB5 {
  double b_repr_hi = 0.0;
  double b_weight_hi = 0.0;
  double b_prog_hi = 0.0;
  double b_arith_hi = 0.0;
  double b_output_hi = 0.0;
  double b_total_pre_hi = 0.0;
  double b_total_deliv_hi = 0.0;
  double h_norm_lo = 0.0;
  bool all_v_provably_zero = false;
  bool gate_passed = false;
};

inline bool certify_delivered_vector_b5(
    CertBudgetB5& bgt,
    const double h_pre[64],
    const double z_deliv[64],
    double tau_rel,
    u32 repair_mask = B5_ALL_FEATURES) noexcept {
  bgt.gate_passed = false;
  if (!is_finite_f64_b5(tau_rel) || !(tau_rel > 0.0 && tau_rel < 1.0)) return false;
  if (!is_nonneg_finite_f64_b5(bgt.b_repr_hi) || !is_nonneg_finite_f64_b5(bgt.b_weight_hi) ||
      !is_nonneg_finite_f64_b5(bgt.b_prog_hi) || !is_nonneg_finite_f64_b5(bgt.b_arith_hi) ||
      !is_nonneg_finite_f64_b5(bgt.b_output_hi)) {
    return false;
  }
  for (int c = 0; c < 64; ++c) {
    if (!is_finite_f64_b5(h_pre[c]) || !is_finite_f64_b5(z_deliv[c])) return false;
  }

  const double pre01 = add_up_nonneg_b5(bgt.b_repr_hi, bgt.b_weight_hi);
  const double pre23 = add_up_nonneg_b5(bgt.b_prog_hi, bgt.b_arith_hi);
  const double E_pre = add_up_nonneg_b5(pre01, pre23);
  if (!is_finite_f64_b5(E_pre)) return false;
  bgt.b_total_pre_hi = E_pre;

  double diff_vec[64]{};
  for (int c = 0; c < 64; ++c) {
    const double d = fabs_f64_b5(h_pre[c] - z_deliv[c]);
    diff_vec[c] = (h_pre[c] == z_deliv[c]) ? 0.0 : next_up_nonneg_b5(d);
  }
  double out_lo_chk = 0.0, out_hi_chk = 0.0;
  norm2_bounds_64_b5(diff_vec, out_lo_chk, out_hi_chk);
  if (out_hi_chk > bgt.b_output_hi) bgt.b_output_hi = out_hi_chk;

  const double E_total = add_up_nonneg_b5(E_pre, bgt.b_output_hi);
  if (!is_finite_f64_b5(E_total)) return false;
  bgt.b_total_deliv_hi = E_total;

  double z_lo = 0.0, z_hi = 0.0;
  norm2_bounds_64_b5(z_deliv, z_lo, z_hi);
  bgt.h_norm_lo = z_lo;

  if (z_lo == 0.0) {
    if ((repair_mask & FE_FIX_EXACT_11E_GATE_AND_ZERO) != 0U) {
      const bool ok_zero = (E_total == 0.0) && bgt.all_v_provably_zero;
      bgt.gate_passed = ok_zero;
      return ok_zero;
    }
    const bool legacy_zero = (E_total == 0.0);
    bgt.gate_passed = legacy_zero;
    return legacy_zero;
  }

  if ((repair_mask & FE_FIX_EXACT_11E_GATE_AND_ZERO) != 0U) {
    bool ok = false;
    if (tau_rel == 0.1) {
      const double lhs = mul_up_nonneg_b5(11.0, E_total);
      ok = is_finite_f64_b5(lhs) && (lhs <= z_lo);
    } else {
      const double tau_hi = next_up_nonneg_b5(tau_rel);
      const double tau_lo = next_down_nonneg_b5(tau_rel);
      const double lhs = mul_up_nonneg_b5(add_up_nonneg_b5(1.0, tau_hi), E_total);
      const double rhs = mul_down_nonneg_b5(tau_lo, z_lo);
      ok = is_finite_f64_b5(lhs) && (lhs <= rhs);
    }
    bgt.gate_passed = ok;
    return ok;
  }
  const bool ok = (11.0 * E_total <= z_lo);
  bgt.gate_passed = ok;
  return ok;
}

// ============================================================================
// SECTION 5: BUILD 5 SCALED OUTWARD SOFTMAX WEIGHT ENGINE (5A + 5B!)
// ============================================================================

struct ScaledWeightRowB5 {
  double w_lo_m = 0.0;   // w_lo = w_lo_m * 2^exp2 (aligned to exp2)
  double w_hi_m = 0.0;   // w_hi = w_hi_m * 2^exp2
  double w_mid_m = 0.0;  // midpoint in [w_lo_m, w_hi_m]
  double w_rad_m = 0.0;  // outward radius >= max(w_hi_m - w_mid_m, w_mid_m - w_lo_m)
  i64    exp2 = 0LL;     // shared power-of-2 exponent <= 0
};

// Internal scaled weight computation supporting BOTH Build 5 (Dot2 + scaled e_lo)
// and exact Build 4 ablation toggles!
inline bool compute_scaled_outward_softmax_weights_b5(
    int T,
    const double* q64,
    const double* k_rows,
    double logit_scale,
    double eps_q_coord_hi,
    double eps_k_coord_hi,
    std::vector<ScaledWeightRowB5>& out_scaled,
    std::vector<double>& w_center,
    std::vector<double>& w_rad_hi,
    bool& out_all_exact_equal,
    u32 repair_mask = B5_ALL_FEATURES) noexcept {
  if (T < 1 || q64 == nullptr || k_rows == nullptr || !is_finite_f64_b5(logit_scale) || !(logit_scale > 0.0) ||
      !is_nonneg_finite_f64_b5(eps_q_coord_hi) || !is_nonneg_finite_f64_b5(eps_k_coord_hi)) {
    return false;
  }
  for (int c = 0; c < 64; ++c) if (!is_finite_f64_b5(q64[c])) return false;

  const bool use_dot2 = (repair_mask & B5_UPGRADE_COMPENSATED_DOT2) != 0U;
  const bool use_scaled_elo = (repair_mask & B5_UPGRADE_SCALED_FAST_ELO_ACCUM) != 0U;
  const bool fix_tail = (repair_mask & FE_FIX_POSITIVE_EXP_TAIL) != 0U;
  const bool check_order = (repair_mask & FE_FIX_ORDERED_INTERVALS_AND_CARRY) != 0U;

  // Step 1: Outward logit bounds with optional Build 5A Dot2 + double-double common-shift subtraction
  std::vector<double> d_lo(static_cast<size_t>(T), 0.0);
  std::vector<double> d_hi(static_cast<size_t>(T), 0.0);
  double max_lo = -kInfB5, max_hi = -kInfB5;
  bool all_zero_err_eq = true;

  if (use_dot2) {
    std::vector<double> h_arr(static_cast<size_t>(T), 0.0);
    std::vector<double> l_arr(static_cast<size_t>(T), 0.0);
    std::vector<double> e_arr(static_cast<size_t>(T), 0.0);
    int ref_idx = 0;

    for (int t = 0; t < T; ++t) {
      const double* kt = k_rows + static_cast<size_t>(t) * 64U;
      Dot2AccB5 acc{};
      double repr = 0.0;
      for (int c = 0; c < 64; ++c) {
        if (!is_finite_f64_b5(kt[c])) return false;
        double p_hi = 0.0, p_lo = 0.0, p_err = 0.0;
        if (!two_prod_dekker_b5(q64[c], kt[c], p_hi, p_lo, p_err)) return false;
        if (!acc.add_exact_pair(p_hi, p_lo, p_err)) return false;
        if (eps_q_coord_hi > 0.0 || eps_k_coord_hi > 0.0) {
          const double t1 = mul_up_nonneg_b5(fabs_f64_b5(q64[c]), eps_k_coord_hi);
          const double t2 = mul_up_nonneg_b5(fabs_f64_b5(kt[c]), eps_q_coord_hi);
          const double t3 = mul_up_nonneg_b5(eps_q_coord_hi, eps_k_coord_hi);
          repr = add_up_nonneg_b5(repr, add_up_nonneg_b5(add_up_nonneg_b5(t1, t2), t3));
        }
      }
      h_arr[static_cast<size_t>(t)] = acc.hi;
      l_arr[static_cast<size_t>(t)] = acc.lo;
      e_arr[static_cast<size_t>(t)] = add_up_nonneg_b5(acc.err_hi, repr);
      if (e_arr[static_cast<size_t>(t)] != 0.0 ||
          (t > 0 && (acc.hi != h_arr[0] || acc.lo != l_arr[0]))) {
        all_zero_err_eq = false;
      }
      if (t > 0 && cmp_dd_b5(acc.hi, acc.lo, h_arr[static_cast<size_t>(ref_idx)], l_arr[static_cast<size_t>(ref_idx)]) > 0) {
        ref_idx = t;
      }
    }

    // Subtract ONE shared exact real constant R = h_arr[ref_idx] + l_arr[ref_idx] from EVERY row!
    // Identity: L_t - max_j L_j == (L_t - R) - max_j (L_j - R) for EVERY real R!
    const double ref_hi = h_arr[static_cast<size_t>(ref_idx)];
    const double ref_lo = l_arr[static_cast<size_t>(ref_idx)];
    for (int t = 0; t < T; ++t) {
      double d1 = 0.0, e1 = 0.0, d2 = 0.0, e2 = 0.0;
      if (!two_sum_b5(h_arr[static_cast<size_t>(t)], -ref_hi, d1, e1)) return false;
      if (!two_sum_b5(l_arr[static_cast<size_t>(t)], -ref_lo, d2, e2)) return false;
      double s1 = 0.0, r1 = 0.0, s2 = 0.0, r2 = 0.0, dm = 0.0, r3 = 0.0;
      if (!two_sum_b5(d1, d2, s1, r1)) return false;
      if (!two_sum_b5(e1, e2, s2, r2)) return false;
      if (!two_sum_b5(s1, s2, dm, r3)) return false;
      double de = add_up_nonneg_b5(e_arr[static_cast<size_t>(t)],
                                   add_up_nonneg_b5(add_up_nonneg_b5(fabs_f64_b5(r1), fabs_f64_b5(r2)), fabs_f64_b5(r3)));
      if (logit_scale != 1.0) {
        double sm = 0.0, slo = 0.0, serr = 0.0;
        if (!two_prod_dekker_b5(dm, logit_scale, sm, slo, serr)) return false;
        dm = sm;
        de = add_up_nonneg_b5(mul_up_nonneg_b5(de, logit_scale), add_up_nonneg_b5(fabs_f64_b5(slo), serr));
      }
      if (!is_finite_f64_b5(dm) || !is_finite_f64_b5(de)) return false;
      const double lo = (de == 0.0) ? dm : next_down_signed_b5(dm - de);
      const double hi = (de == 0.0) ? dm : next_up_signed_b5(dm + de);
      if (check_order && !(lo <= dm && dm <= hi)) return false;
      d_lo[static_cast<size_t>(t)] = lo;
      d_hi[static_cast<size_t>(t)] = hi;
      if (lo > max_lo) max_lo = lo;
      if (hi > max_hi) max_hi = hi;
    }
  } else {
    // Build 4 baseline dot product path (preserved for clean ablation comparison)
    std::vector<double> l_mid(static_cast<size_t>(T), 0.0);
    for (int t = 0; t < T; ++t) {
      const double* kt = k_rows + static_cast<size_t>(t) * 64U;
      double acc = 0.0, err = 0.0, repr = 0.0;
      for (int c = 0; c < 64; ++c) {
        if (!is_finite_f64_b5(kt[c])) return false;
        const double p = q64[c] * kt[c];
        if (!is_finite_f64_b5(p)) return false;
        const double p_err = (p == 0.0) ? ((q64[c] != 0.0 && kt[c] != 0.0) ? kMinSubB5 : 0.0)
                                        : add_up_nonneg_b5(mul_up_nonneg_b5(fabs_f64_b5(p), kU64B5), kMinSubB5);
        const double s = acc + p;
        if (!is_finite_f64_b5(s)) return false;
        const double bb = s - acc;
        const double s_err = fabs_f64_b5((acc - (s - bb)) + (p - bb));
        acc = s;
        err = add_up_nonneg_b5(err, add_up_nonneg_b5(p_err, (s_err > 0.0) ? next_up_nonneg_b5(s_err) : 0.0));
        if (eps_q_coord_hi > 0.0 || eps_k_coord_hi > 0.0) {
          const double t1 = mul_up_nonneg_b5(fabs_f64_b5(q64[c]), eps_k_coord_hi);
          const double t2 = mul_up_nonneg_b5(fabs_f64_b5(kt[c]), eps_q_coord_hi);
          const double t3 = mul_up_nonneg_b5(eps_q_coord_hi, eps_k_coord_hi);
          repr = add_up_nonneg_b5(repr, add_up_nonneg_b5(add_up_nonneg_b5(t1, t2), t3));
        }
      }
      double tot_err = add_up_nonneg_b5(err, repr);
      double sc_acc = acc;
      if (logit_scale != 1.0) {
        sc_acc = acc * logit_scale;
        if (!is_finite_f64_b5(sc_acc)) return false;
        tot_err = mul_up_nonneg_b5(tot_err, logit_scale);
        if (sc_acc != 0.0) tot_err = add_up_nonneg_b5(tot_err, add_up_nonneg_b5(mul_up_nonneg_b5(fabs_f64_b5(sc_acc), kU64B5), kMinSubB5));
      }
      l_mid[static_cast<size_t>(t)] = sc_acc;
      d_lo[static_cast<size_t>(t)] = (tot_err == 0.0) ? sc_acc : next_down_signed_b5(sc_acc - tot_err);
      d_hi[static_cast<size_t>(t)] = (tot_err == 0.0) ? sc_acc : next_up_signed_b5(sc_acc + tot_err);
      if (check_order && !(d_lo[static_cast<size_t>(t)] <= sc_acc && sc_acc <= d_hi[static_cast<size_t>(t)])) return false;
      if (tot_err != 0.0 || (t > 0 && sc_acc != l_mid[0])) all_zero_err_eq = false;
      if (d_lo[static_cast<size_t>(t)] > max_lo) max_lo = d_lo[static_cast<size_t>(t)];
      if (d_hi[static_cast<size_t>(t)] > max_hi) max_hi = d_hi[static_cast<size_t>(t)];
    }
  }

  out_all_exact_equal = all_zero_err_eq;
  out_scaled.assign(static_cast<size_t>(T), ScaledWeightRowB5{});
  w_center.assign(static_cast<size_t>(T), 0.0);
  w_rad_hi.assign(static_cast<size_t>(T), 0.0);

  if (all_zero_err_eq) {
    const double wm = 1.0 / static_cast<double>(T);
    const bool pow2_T = (T & (T - 1)) == 0;
    const double wr = pow2_T ? 0.0 : add_up_nonneg_b5(mul_up_nonneg_b5(wm, kU64B5), kMinSubB5);
    const double wlo = pow2_T ? wm : sub_down_nonneg_b5(wm, wr);
    const double whi = pow2_T ? wm : add_up_nonneg_b5(wm, wr);
    for (int t = 0; t < T; ++t) {
      out_scaled[static_cast<size_t>(t)] = {wlo, whi, wm, wr, 0LL};
      w_center[static_cast<size_t>(t)] = wm;
      w_rad_hi[static_cast<size_t>(t)] = wr;
    }
    return true;
  }

  // Step 2: Scaled-exponent outward exp bounds [e_lo_m * 2^e_lo_e, e_hi_m * 2^e_hi_e]
  std::vector<double> e_lo_m(static_cast<size_t>(T), 0.0);
  std::vector<i64>    e_lo_e(static_cast<size_t>(T), 0LL);
  std::vector<double> e_hi_m(static_cast<size_t>(T), 0.0);
  std::vector<i64>    e_hi_e(static_cast<size_t>(T), 0LL);

  double sum_lo = 0.0, sum_hi = 0.0;
  for (int t = 0; t < T; ++t) {
    double x_lo = d_lo[static_cast<size_t>(t)] - max_hi;
    if (d_lo[static_cast<size_t>(t)] != max_hi) x_lo = next_down_signed_b5(x_lo);
    double x_hi = d_hi[static_cast<size_t>(t)] - max_lo;
    if (d_hi[static_cast<size_t>(t)] != max_lo) x_hi = next_up_signed_b5(x_hi);
    if (x_hi > 0.0) x_hi = 0.0;
    if (!is_finite_f64_b5(x_lo) || !is_finite_f64_b5(x_hi)) return false;
    if (check_order && x_lo > x_hi) return false;

    // Lower bound e_lo[t] = (e_lo_m, e_lo_e)
    if (x_lo == 0.0) {
      e_lo_m[static_cast<size_t>(t)] = 1.0;
      e_lo_e[static_cast<size_t>(t)] = 0LL;
    } else if (use_scaled_elo) {
      fast_exp_lo_scaled_f64_b5(x_lo, e_lo_m[static_cast<size_t>(t)], e_lo_e[static_cast<size_t>(t)]);
    } else if (x_lo > -708.0) {
      fast_exp_lo_scaled_f64_b5(x_lo, e_lo_m[static_cast<size_t>(t)], e_lo_e[static_cast<size_t>(t)]);
    } else {
      e_lo_m[static_cast<size_t>(t)] = 0.0;
      e_lo_e[static_cast<size_t>(t)] = 0LL;
    }

    // Upper bound e_hi[t] = (e_hi_m, e_hi_e)
    double e_hi_f64 = 0.0;
    if (x_hi == 0.0) {
      e_hi_m[static_cast<size_t>(t)] = 1.0;
      e_hi_e[static_cast<size_t>(t)] = 0LL;
      e_hi_f64 = 1.0;
    } else if (fix_tail) {
      fast_exp_hi_scaled_f64_b5(x_hi, e_hi_m[static_cast<size_t>(t)], e_hi_e[static_cast<size_t>(t)]);
      e_hi_f64 = scaled_nonneg_to_f64_up_b5(e_hi_m[static_cast<size_t>(t)], e_hi_e[static_cast<size_t>(t)]);
    } else {
      if (x_hi <= -708.5) {
        e_hi_m[static_cast<size_t>(t)] = 0.0; e_hi_e[static_cast<size_t>(t)] = 0LL; e_hi_f64 = 0.0;
      } else {
        fast_exp_hi_scaled_f64_b5(x_hi, e_hi_m[static_cast<size_t>(t)], e_hi_e[static_cast<size_t>(t)]);
        e_hi_f64 = scaled_nonneg_to_f64_up_b5(e_hi_m[static_cast<size_t>(t)], e_hi_e[static_cast<size_t>(t)]);
      }
    }

    const double e_lo_f64 = scaled_nonneg_to_f64_down_b5(e_lo_m[static_cast<size_t>(t)], e_lo_e[static_cast<size_t>(t)]);
    if (check_order && e_lo_f64 > e_hi_f64) return false;
    sum_lo = add_down_nonneg_b5(sum_lo, e_lo_f64);
    sum_hi = add_up_nonneg_b5(sum_hi, e_hi_f64);
  }

  if (sum_lo < 1.0) sum_lo = 1.0;
  if (!is_finite_f64_b5(sum_hi) || sum_lo > sum_hi) return false;

  // Step 3: Form BOTH scaled weights (full precision down to exp2 = -10^9!) and public binary64 weights!
  for (int t = 0; t < T; ++t) {
    const double eh_m = e_hi_m[static_cast<size_t>(t)];
    const i64    eh_e = e_hi_e[static_cast<size_t>(t)];
    const double el_m = e_lo_m[static_cast<size_t>(t)];
    const i64    el_e = e_lo_e[static_cast<size_t>(t)];

    double w_hi_m = (eh_m > 0.0) ? div_up_nonneg_b5(eh_m, sum_lo) : 0.0;
    if (eh_e == 0LL && w_hi_m > 1.0) w_hi_m = 1.0;

    // Align w_lo to exponent eh_e (downward!)
    double w_lo_m = 0.0;
    if (el_m > 0.0) {
      const double raw_lo = div_down_nonneg_b5(el_m, sum_hi);
      const i64 de = el_e - eh_e;
      if (de == 0LL) {
        w_lo_m = raw_lo;
      } else if (de < 0LL && de >= -1000LL) {
        w_lo_m = mul_down_nonneg_b5(raw_lo, pow2_f64_b5(static_cast<int>(de)));
      } else if (de > 0LL && de <= 1000LL) {
        w_lo_m = mul_down_nonneg_b5(raw_lo, pow2_f64_b5(static_cast<int>(de)));
      } else {
        w_lo_m = 0.0;
      }
    }
    if (check_order && w_lo_m > w_hi_m) {
      // Only possible from 1-ULP overshoot on equal bounds -> fail closed if gap > 1 ULP!
      if (w_lo_m > next_up_nonneg_b5(w_hi_m)) return false;
      w_lo_m = w_hi_m;
    }

    double w_mid_m = 0.5 * w_lo_m + 0.5 * w_hi_m;
    if (w_mid_m < w_lo_m) w_mid_m = w_lo_m;
    if (w_mid_m > w_hi_m) w_mid_m = w_hi_m;
    const double r1 = sub_up_nonneg_b5(w_hi_m, w_mid_m);
    const double r2 = sub_up_nonneg_b5(w_mid_m, w_lo_m);
    const double w_rad_m = (r1 > r2) ? r1 : r2;

    out_scaled[static_cast<size_t>(t)] = {w_lo_m, w_hi_m, w_mid_m, w_rad_m, eh_e};

    // Public binary64 enclosure [w_lo_f64, w_hi_f64]
    const double w_lo_f64 = scaled_nonneg_to_f64_down_b5(w_lo_m, eh_e);
    double w_hi_f64 = (eh_m > 0.0) ? scaled_nonneg_to_f64_up_b5(w_hi_m, eh_e) : 0.0;
    if (w_hi_f64 > 1.0) w_hi_f64 = 1.0;
    if (check_order && w_lo_f64 > w_hi_f64) return false;
    double wm = 0.5 * w_lo_f64 + 0.5 * w_hi_f64;
    if (wm < w_lo_f64) wm = w_lo_f64;
    if (wm > w_hi_f64) wm = w_hi_f64;
    const double fd1 = sub_up_nonneg_b5(w_hi_f64, wm);
    const double fd2 = sub_up_nonneg_b5(wm, w_lo_f64);
    w_center[static_cast<size_t>(t)] = wm;
    w_rad_hi[static_cast<size_t>(t)] = (fd1 > fd2) ? fd1 : fd2;
  }
  return true;
}

// Public binary64 weight API (drop-in Build 5 upgrade matching Build 4 signature!)
inline bool compute_outward_softmax_weights_b5(
    int T,
    const double* q64,
    const double* k_rows,
    double logit_scale,
    double eps_q_coord_hi,
    double eps_k_coord_hi,
    std::vector<double>& w_center,
    std::vector<double>& w_rad_hi,
    bool& out_all_exact_equal,
    u32 repair_mask = B5_ALL_FEATURES) noexcept {
  std::vector<ScaledWeightRowB5> scaled;
  return compute_scaled_outward_softmax_weights_b5(
      T, q64, k_rows, logit_scale, eps_q_coord_hi, eps_k_coord_hi,
      scaled, w_center, w_rad_hi, out_all_exact_equal, repair_mask);
}

// ============================================================================
// SECTION 6: VERIFIED MULTI-PRECISION REFINEMENT ENGINE (42-WORD KULISCH)
// ============================================================================

inline bool run_verified_refinement_head_b5(
    int T,
    const double* q64,
    const double* k_rows,
    const double* v_rows,
    double logit_scale,
    DeliveryFormatB5 fmt,
    double out_h_pre[64],
    double out_z_deliv[64],
    double& out_b_weight_hi,
    double& out_b_arith_hi,
    double& out_b_output_hi,
    bool& out_all_v_zero,
    u32 repair_mask = B5_ALL_FEATURES) noexcept {
  if (T < 1 || q64 == nullptr || k_rows == nullptr || v_rows == nullptr ||
      !is_finite_f64_b5(logit_scale) || !(logit_scale > 0.0)) {
    return false;
  }
  if ((repair_mask & FE_FIX_VERIFIED_REFINEMENT) == 0U) return false;

  std::vector<KulischWideB5> logits(static_cast<size_t>(T));
  int argmax_t = 0;
  for (int t = 0; t < T; ++t) {
    logits[static_cast<size_t>(t)].clear();
    const double* kt = k_rows + static_cast<size_t>(t) * 64U;
    for (int c = 0; c < 64; ++c) {
      if (!logits[static_cast<size_t>(t)].add_f64_product(q64[c], kt[c])) return false;
    }
    if (t > 0 && KulischWideB5::cmp_signed(logits[static_cast<size_t>(t)], logits[static_cast<size_t>(argmax_t)]) > 0) {
      argmax_t = t;
    }
  }

  std::vector<ScaledExpIntervalB5> ev(static_cast<size_t>(T));
  U192 sum_lo = U192::zero(), sum_hi = U192::zero();
  const KulischWideB5& l_max = logits[static_cast<size_t>(argmax_t)];

  for (int t = 0; t < T; ++t) {
    if (t == argmax_t) {
      ev[static_cast<size_t>(t)] = {kOneQ112B5, kOneQ112B5, 0LL, true};
    } else {
      KulischWideB5 raw_gap{}, scaled_gap{};
      KulischWideB5::sub_exact(l_max, logits[static_cast<size_t>(t)], raw_gap);
      if (logit_scale == 1.0) scaled_gap = raw_gap;
      else if (!KulischWideB5::mul_nonneg_by_f64(raw_gap, logit_scale, scaled_gap)) return false;
      ev[static_cast<size_t>(t)] = exp_neg_kulisch_scaled_b5(scaled_gap);
      if (!ev[static_cast<size_t>(t)].valid) return false;
    }
    const auto& ei = ev[static_cast<size_t>(t)];
    if (ei.m_lo > ei.m_hi) return false;
    U192 add_lo = U192::zero(), add_hi = U192::zero();
    if (ei.exp2 == 0LL) {
      add_lo = U192::from_u128(ei.m_lo);
      add_hi = U192::from_u128(ei.m_hi);
    } else if (ei.exp2 >= -112LL) {
      const unsigned sh = static_cast<unsigned>(-ei.exp2);
      add_lo = U192::from_u128(ei.m_lo >> sh);
      const U128 rem_mask = (sh == 128U) ? ~U128(0U) : ((U128(1ULL) << sh) - 1U);
      const U128 hi_sh = (ei.m_hi >> sh) + (((ei.m_hi & rem_mask) != 0U) ? 1U : 0U);
      add_hi = U192::from_u128(hi_sh);
    } else {
      add_lo = U192::zero();
      add_hi = U192::from_u64(ei.m_hi > 0U ? 1ULL : 0ULL);
    }
    if (!U192::add_checked(sum_lo, add_lo, sum_lo)) return false;
    if (!U192::add_checked(sum_hi, add_hi, sum_hi)) return false;
  }

  const U192 one_192 = U192::from_u128(kOneQ112B5);
  if (U192::cmp(sum_lo, one_192) < 0) sum_lo = one_192;
  if (U192::cmp(sum_lo, sum_hi) > 0) return false;

  const int den_bits = sum_lo.bit_length();
  const int safe_extra = (den_bits > 113) ? std::min(den_bits - 113, 14) : 0;
  const int safe_div_bits = 112 + safe_extra;

  std::array<KulischWideB5, 64> y_acc{};
  for (int c = 0; c < 64; ++c) y_acc[static_cast<size_t>(c)].clear();

  double b_weight_hi = 0.0;
  bool any_v_nonzero = false;
  bool had_acc_uf = false;
  i64 acc_uf_max_exp = -1000000000LL;
  u64 uf_term_count = 0ULL;

  for (int t = 0; t < T; ++t) {
    const double* vt = v_rows + static_cast<size_t>(t) * 64U;
    double v_lo = 0.0, v_hi = 0.0;
    norm2_bounds_64_b5(vt, v_lo, v_hi);
    if (v_hi == 0.0) continue;
    any_v_nonzero = true;

    const auto& ei = ev[static_cast<size_t>(t)];
    U128 w_lo_m = 0U, w_hi_m = 0U;
    bool ex_lo = false, ex_hi = false;
    if (!U192::div_ratio_scaled_u128(U192::from_u128(ei.m_lo), sum_hi, safe_div_bits, w_lo_m, ex_lo)) return false;
    if (!U192::div_ratio_scaled_u128(U192::from_u128(ei.m_hi), sum_lo, safe_div_bits, w_hi_m, ex_hi)) return false;
    if (!ex_hi) w_hi_m += 1U;
    if (w_lo_m > w_hi_m) return false;

    const U128 w_mid_m = (w_lo_m >> 1U) + (w_hi_m >> 1U) + ((w_lo_m & w_hi_m) & 1U);
    const U128 d1 = (w_hi_m >= w_mid_m) ? (w_hi_m - w_mid_m) : 0U;
    const U128 d2 = (w_mid_m >= w_lo_m) ? (w_mid_m - w_lo_m) : 0U;
    const U128 w_rad_m = (d1 > d2) ? d1 : d2;
    const i64 w_unit_exp = ei.exp2 - i64(safe_div_bits);

    if (w_rad_m > 0U) {
      const double rad_m_hi = add_up_nonneg_b5(
          mul_up_nonneg_b5(static_cast<double>(static_cast<u64>(w_rad_m >> 64U)), pow2_f64_b5(64)),
          static_cast<double>(static_cast<u64>(w_rad_m)));
      const double prod_m = mul_up_nonneg_b5(rad_m_hi, v_hi);
      b_weight_hi = add_up_nonneg_b5(b_weight_hi, scaled_nonneg_to_f64_up_b5(prod_m, w_unit_exp));
    }

    if (w_mid_m == 0U) continue;
    const u64 wm_lo = static_cast<u64>(w_mid_m);
    const u64 wm_hi = static_cast<u64>(w_mid_m >> 64U);
    for (int c = 0; c < 64; ++c) {
      const double vc = vt[c];
      if (vc == 0.0) continue;
      if (!is_finite_f64_b5(vc)) return false;
      const bool neg = (f64_to_u64_b5(vc) >> 63U) != 0ULL;
      u64 mv = 0ULL; int ev_c = 0;
      decompose_pos_f64_b5(fabs_f64_b5(vc), mv, ev_c);
      if (wm_lo != 0ULL) {
        bool uf = false; i64 ufe = -1000000000LL;
        if (!y_acc[static_cast<size_t>(c)].add_u128_at_exp(neg, U128(wm_lo) * U128(mv), i64(ev_c) + w_unit_exp, uf, ufe)) {
          return false;
        }
        if (uf) { had_acc_uf = true; ++uf_term_count; if (ufe > acc_uf_max_exp) acc_uf_max_exp = ufe; }
      }
      if (wm_hi != 0ULL) {
        bool uf = false; i64 ufe = -1000000000LL;
        if (!y_acc[static_cast<size_t>(c)].add_u128_at_exp(neg, U128(wm_hi) * U128(mv), i64(ev_c) + w_unit_exp + 64LL, uf, ufe)) {
          return false;
        }
        if (uf) { had_acc_uf = true; ++uf_term_count; if (ufe > acc_uf_max_exp) acc_uf_max_exp = ufe; }
      }
    }
  }

  if (had_acc_uf && uf_term_count > 0ULL) {
    const double uf_bound = scaled_nonneg_to_f64_up_b5(mul_up_nonneg_b5(8.0, static_cast<double>(uf_term_count)), acc_uf_max_exp);
    b_weight_hi = add_up_nonneg_b5(b_weight_hi, uf_bound);
  }

  double f64_errs[64]{}, out_errs[64]{};
  for (int c = 0; c < 64; ++c) {
    const FinalizeCoordB5 fin = y_acc[static_cast<size_t>(c)].finalize_to_mode(fmt);
    if (!fin.valid) return false;
    out_h_pre[c] = fin.h_pre;
    out_z_deliv[c] = fin.z_deliv;
    f64_errs[c] = fin.f64_err_hi;
    out_errs[c] = fin.out_err_hi;
  }
  double a_lo = 0.0, a_hi = 0.0, o_lo = 0.0, o_hi = 0.0;
  norm2_bounds_64_b5(f64_errs, a_lo, a_hi);
  norm2_bounds_64_b5(out_errs, o_lo, o_hi);
  out_b_weight_hi = b_weight_hi;
  out_b_arith_hi  = a_hi;
  out_b_output_hi = o_hi;
  out_all_v_zero  = !any_v_nonzero;
  return true;
}

// ============================================================================
// SECTION 7: BUILD 5 FAST-PATH SCALED ACCUMULATION + ACTIVE-SET CERTIFICATION
// ============================================================================

// Exact scaled product (w_m * 2^w_exp) * v_c folded into (acc, err_hi) BEFORE rescaling!
// Preserves full accuracy on gap=708..744 with large V (e.g. tail_744 * 2^20 = 2.8e-320),
// while strictly charging >= kMinSubB5 on any sub-subnormal underflow!
inline bool accum_scaled_wv_f64_b5(
    double w_m, i64 w_exp, double v_c, double& acc, double& err_hi) noexcept {
  if (w_m == 0.0 || v_c == 0.0) return true;
  if (!is_finite_f64_b5(w_m) || !is_finite_f64_b5(v_c)) return false;

  const bool neg = (f64_to_u64_b5(v_c) >> 63U) != 0ULL;
  u64 mw = 0ULL, mv = 0ULL;
  int ew_raw = 0, ev_raw = 0;
  decompose_pos_f64_b5(w_m, mw, ew_raw);
  decompose_pos_f64_b5(fabs_f64_b5(v_c), mv, ev_raw);
  const double a = static_cast<double>(mw) * pow2_f64_b5(-52);  // in [1, 2)
  const double b = static_cast<double>(mv) * pow2_f64_b5(-52);  // in [1, 2)
  const i64 tot_e = i64(ew_raw + 52) + w_exp + i64(ev_raw + 52);

  // Exact Dekker product on a, b in [1, 2) -> ab in [1, 4), ab_lo exact!
  double ab = 0.0, ab_lo = 0.0, dek_err = 0.0;
  if (!two_prod_dekker_b5(a, b, ab, ab_lo, dek_err)) return false;

  double p_mag = 0.0;
  double p_err = 0.0;
  if (tot_e > 1022LL) {
    // Check if ab * 2^tot_e overflows binary64
    if (tot_e > 1023LL || ab >= 2.0) return false;
    p_mag = (ab * pow2_f64_b5(511)) * pow2_f64_b5(int(tot_e - 511));
    if (!is_finite_f64_b5(p_mag)) return false;
    p_err = scaled_nonneg_to_f64_up_b5(fabs_f64_b5(ab_lo), tot_e);
  } else if (tot_e >= -1022LL) {
    // Normal range: exact power-of-2 scaling in two steps (ZERO scaling rounding error!)
    const i64 e1 = tot_e / 2;
    const i64 e2 = tot_e - e1;
    p_mag = (ab * pow2_f64_b5(int(e1))) * pow2_f64_b5(int(e2));
    if (!is_finite_f64_b5(p_mag)) return false;
    p_err = (ab_lo == 0.0) ? 0.0 : scaled_nonneg_to_f64_up_b5(fabs_f64_b5(ab_lo), tot_e);
  } else if (tot_e >= -1075LL) {
    // Subnormal range: ab * 2^e1 is normal, second multiply rounds once to subnormal <= 0.5 ULP;
    // |ab_lo| * 2^tot_e <= 2^-51 * 2^-1023 = 2^-1074 = 1 ULP => total <= 1.5 ULPs <= 2 * kMinSubB5!
    const i64 e1 = tot_e / 2;
    const i64 e2 = tot_e - e1;
    p_mag = (ab * pow2_f64_b5(int(e1))) * pow2_f64_b5(int(e2));
    p_err = add_up_nonneg_b5(kMinSubB5, kMinSubB5);  // strictly >= 1.5 * 2^-1074!
  } else {
    // Exact product < 4 * 2^-1076 = 2^-1074 -> rounds to 0, strictly positive error = kMinSubB5!
    p_mag = 0.0;
    p_err = kMinSubB5;
  }

  const double signed_p = neg ? -p_mag : p_mag;
  double s = 0.0, s_err = 0.0;
  if (!two_sum_b5(acc, signed_p, s, s_err)) return false;
  acc = s;
  err_hi = add_up_nonneg_b5(err_hi, add_up_nonneg_b5(p_err, (s_err != 0.0) ? next_up_nonneg_b5(fabs_f64_b5(s_err)) : 0.0));
  return is_finite_f64_b5(err_hi);
}

inline void accum_running_err_legacy_b5(double w, double v, double& acc, double& err_hi) noexcept {
  if (w == 0.0 || v == 0.0) return;
  const double p = w * v;
  const double p_err = (p == 0.0) ? kMinSubB5 : add_up_nonneg_b5(mul_up_nonneg_b5(fabs_f64_b5(p), kU64B5), kMinSubB5);
  const double s = acc + p;
  const double bb = s - acc;
  const double s_err = fabs_f64_b5((acc - (s - bb)) + (p - bb));
  acc = s;
  err_hi = add_up_nonneg_b5(err_hi, add_up_nonneg_b5(p_err, (s_err > 0.0) ? next_up_nonneg_b5(s_err) : 0.0));
}

// Build 5 Fast-Path Certified Head Evaluation:
// Supports BOTH full active set (active_mask == nullptr) AND C2-omitted-page active subset
// (active_mask[t] == 0 for omitted rows, whose rigorous C2 error bound is supplied in b_prog_hi!).
inline bool run_fast_certified_head_b5(
    int T,
    const double* q64,
    const double* k_rows,
    const double* v_rows,
    double logit_scale,
    double b_repr_hi,
    double b_prog_hi,
    double eps_q_coord_hi,
    double eps_k_coord_hi,
    DeliveryFormatB5 fmt,
    double tau_rel,
    double out_h_pre[64],
    double out_z_deliv[64],
    CertBudgetB5& out_budget,
    u32 repair_mask = B5_ALL_FEATURES,
    const u8* active_row_mask = nullptr) noexcept {
  out_budget = CertBudgetB5{};
  out_budget.b_repr_hi = b_repr_hi;
  out_budget.b_prog_hi = b_prog_hi;

  std::vector<ScaledWeightRowB5> w_sc;
  std::vector<double> w_hat, w_rad;
  bool exact_unif = false;
  if (!compute_scaled_outward_softmax_weights_b5(
          T, q64, k_rows, logit_scale, eps_q_coord_hi, eps_k_coord_hi,
          w_sc, w_hat, w_rad, exact_unif, repair_mask)) {
    return false;
  }

  const bool use_scaled_acc = (repair_mask & B5_UPGRADE_SCALED_FAST_ELO_ACCUM) != 0U;
  double acc[64]{}, err_c[64]{};
  double b_weight = 0.0;
  bool any_v_nz = false;

  for (int t = 0; t < T; ++t) {
    if (active_row_mask != nullptr && active_row_mask[static_cast<size_t>(t)] == 0U) continue;
    const double* vt = v_rows + static_cast<size_t>(t) * 64U;
    double vlo = 0.0, vhi = 0.0;
    norm2_bounds_64_b5(vt, vlo, vhi);
    if (vhi > 0.0) any_v_nz = true;
    if (vhi == 0.0) continue;

    if (use_scaled_acc) {
      const auto& wr = w_sc[static_cast<size_t>(t)];
      if (wr.w_rad_m > 0.0) {
        const double prod_m = mul_up_nonneg_b5(wr.w_rad_m, vhi);
        b_weight = add_up_nonneg_b5(b_weight, scaled_nonneg_to_f64_up_b5(prod_m, wr.exp2));
      }
      if (wr.w_mid_m > 0.0) {
        for (int c = 0; c < 64; ++c) {
          if (!accum_scaled_wv_f64_b5(wr.w_mid_m, wr.exp2, vt[c], acc[c], err_c[c])) return false;
        }
      }
    } else {
      if (w_rad[static_cast<size_t>(t)] > 0.0) {
        b_weight = add_up_nonneg_b5(b_weight, mul_up_nonneg_b5(w_rad[static_cast<size_t>(t)], vhi));
      }
      const double wt = w_hat[static_cast<size_t>(t)];
      if (wt != 0.0) {
        for (int c = 0; c < 64; ++c) accum_running_err_legacy_b5(wt, vt[c], acc[c], err_c[c]);
      }
    }
  }

  double arith_lo = 0.0, arith_hi = 0.0;
  norm2_bounds_64_b5(err_c, arith_lo, arith_hi);

  double out_diffs[64]{};
  for (int c = 0; c < 64; ++c) {
    out_h_pre[c] = acc[c];
    out_z_deliv[c] = quantize_delivery_f64_b5(acc[c], fmt);
    out_diffs[c] = (out_h_pre[c] == out_z_deliv[c]) ? 0.0 : next_up_nonneg_b5(fabs_f64_b5(out_h_pre[c] - out_z_deliv[c]));
  }
  double out_lo = 0.0, out_hi = 0.0;
  norm2_bounds_64_b5(out_diffs, out_lo, out_hi);

  out_budget.b_weight_hi = b_weight;
  out_budget.b_arith_hi  = arith_hi;
  out_budget.b_output_hi = out_hi;
  out_budget.all_v_provably_zero = (!any_v_nz) && (b_repr_hi == 0.0) && (b_prog_hi == 0.0) && (active_row_mask == nullptr);

  if ((repair_mask & FE_FIX_NO_BYPASS_AND_FULL_BUDGET) == 0U && b_prog_hi == 0.0 && b_repr_hi == 0.0) {
    out_budget.gate_passed = true;
    return true;
  }
  return certify_delivered_vector_b5(out_budget, out_h_pre, out_z_deliv, tau_rel, repair_mask);
}

// ============================================================================
// SECTION 8: BUILD 5 UPGRADE 5C — ZERO-LIBM C2 OMITTED-PAGE BOUND ENGINE
//   Implements exact M0, M3 (AstraMean), M4d (RegMed4), and M2 (WeightedMedian)
//   using purely bitwise outward arithmetic (ZERO libm, ZERO fenv!), ready to
//   plug omitted-page error budgets directly into Build 5's 11*E <= ||h||_2 gate!
// ============================================================================

inline int c2_weighted_median_index_b5(double r, double delta, int n) noexcept {
  if (!(r > 0.0) || !(delta >= 0.0) || n < 1) return -1;
  // Exact threshold: choose k where prefix count > n/2 - n*delta/(2*r)
  // Using integer floor over n entries:
  const double ratio = delta / r;
  if (!is_finite_f64_b5(ratio) || ratio >= 1.0) return -1;  // a* = 0 optimal!
  const double target = 0.5 * static_cast<double>(n) * (1.0 - ratio);
  int k = static_cast<int>(target);
  if (k < 0) k = 0;
  if (k >= n) k = n - 1;
  return k;
}

inline double c2_eval_B_outward_128_b5(
    const double l[128], const double u[128], double r, double delta, double a) noexcept {
  if (!is_nonneg_finite_f64_b5(r) || !is_nonneg_finite_f64_b5(delta) || !is_nonneg_finite_f64_b5(a)) return kInfB5;
  double sum_hi = 0.0;
  for (int i = 0; i < 128; ++i) {
    if (!is_nonneg_finite_f64_b5(l[i]) || !is_nonneg_finite_f64_b5(u[i]) || u[i] < l[i]) return kInfB5;
    const double d_up = sub_up_nonneg_b5(u[i], a);
    const double d_lo = sub_up_nonneg_b5(a, l[i]);
    const double ei = (d_up >= d_lo) ? d_up : d_lo;
    sum_hi = add_up_nonneg_b5(sum_hi, ei);
  }
  const double t1 = mul_up_nonneg_b5(r, sum_hi);
  const double t2 = mul_up_nonneg_b5(mul_up_nonneg_b5(128.0, a), delta);
  return add_up_nonneg_b5(t1, t2);
}

inline double c2_eval_B0_outward_128_b5(const double u[128], double r) noexcept {
  if (!is_nonneg_finite_f64_b5(r)) return kInfB5;
  double sum_hi = 0.0;
  for (int i = 0; i < 128; ++i) {
    if (!is_nonneg_finite_f64_b5(u[i])) return kInfB5;
    sum_hi = add_up_nonneg_b5(sum_hi, u[i]);
  }
  return mul_up_nonneg_b5(r, sum_hi);
}

enum class C2PivotModeB5 : int {
  kM0_Orig        = 0,
  kM3_AstraMean   = 1,
  kM4d_RegMed4    = 2,
  kM2_ExactMedian = 3
};

inline double c2_compute_page_bound_128_b5(
    const double l[128], const double u[128], double r, double delta, C2PivotModeB5 mode) noexcept {
  const double b0 = c2_eval_B0_outward_128_b5(u, r);
  if (!is_finite_f64_b5(b0) || mode == C2PivotModeB5::kM0_Orig) return b0;
  double piv = 0.0;
  if (mode == C2PivotModeB5::kM3_AstraMean) {
    if (r > 0.0) {
      double sm = 0.0;
      for (int i = 0; i < 128; ++i) sm += 0.5 * l[i] + 0.5 * u[i];
      const double sw = r / (r + delta);
      if (is_finite_f64_b5(sw) && is_finite_f64_b5(sm)) piv = sw * (sm * (1.0 / 128.0));
      if (!is_nonneg_finite_f64_b5(piv)) piv = 0.0;
    }
  } else if (mode == C2PivotModeB5::kM4d_RegMed4) {
    const int k32 = c2_weighted_median_index_b5(r, delta, 32);
    if (k32 >= 0) {
      std::array<double, 32> lm{};
      auto cs = [](double& x, double& y) noexcept { if (x > y) { const double t = x; x = y; y = t; } };
      for (int lane = 0; lane < 32; ++lane) {
        double a0 = 0.5 * l[lane] + 0.5 * u[lane];
        double a1 = 0.5 * l[lane + 32] + 0.5 * u[lane + 32];
        double a2 = 0.5 * l[lane + 64] + 0.5 * u[lane + 64];
        double a3 = 0.5 * l[lane + 96] + 0.5 * u[lane + 96];
        cs(a0, a1); cs(a2, a3); cs(a0, a2); cs(a1, a3);
        lm[static_cast<size_t>(lane)] = 0.5 * a1 + 0.5 * a2;
      }
      std::nth_element(lm.begin(), lm.begin() + k32, lm.end());
      piv = is_nonneg_finite_f64_b5(lm[static_cast<size_t>(k32)]) ? lm[static_cast<size_t>(k32)] : 0.0;
    }
  } else if (mode == C2PivotModeB5::kM2_ExactMedian) {
    const int k128 = c2_weighted_median_index_b5(r, delta, 128);
    if (k128 >= 0) {
      std::array<double, 128> ms{};
      for (int i = 0; i < 128; ++i) ms[static_cast<size_t>(i)] = 0.5 * l[i] + 0.5 * u[i];
      std::nth_element(ms.begin(), ms.begin() + k128, ms.end());
      piv = is_nonneg_finite_f64_b5(ms[static_cast<size_t>(k128)]) ? ms[static_cast<size_t>(k128)] : 0.0;
    }
  }
  const double bp = c2_eval_B_outward_128_b5(l, u, r, delta, piv);
  return (is_finite_f64_b5(bp) && bp < b0) ? bp : b0;
}

}  // namespace qforge_v72_2_b5
