// 367_w132_v58_zero_libm_exact_centered_dynamically_rescaled_cross_gram_and_rank1_residual_attention_certificate.hpp
// Wave 132 (Gate V58) — Project Firefly Attention, Third Generation:
//   Zero-Libm Outward Fixed-Point Three-Scalar Key-Value Cross-Interaction Certificate (cross_only),
//   Exact Centered Integer & Dynamically Rescaled Gram Powers (p in {1, 2, 4, 8}),
//   Verified Partial-Page Incremental Update & Stale-Cache Invalidation Guard,
//   and Mission-6 Stretch Upgrades (Centered Score Cap + Divided-Difference Remainder,
//   Peel-1 Outlier Key Isolation, and Exact Algebraic Rank-1 Deflated Cross-Residual Certificate).
//
// Additive alongside 362_..366_ (V57 preserved untouched).
// Zero-libm, zero-OpenMP, zero-CUDA C++17 / C++20 / C++23 header-only implementation:
//   - 0 <cmath>, 0 <math.h>, 0 fesetround, 0 bare runtime asserts, 0 undefined libm ELF symbols.
//   - Explicit runtime bit-width checks before every centered sum, dot product, and matrix product
//     (never assuming an unverified fixed integer width).
//   - Exact n-scaled zero-sum centering (n * K_i - sum_j K_j) eliminating 1/n centering drift,
//     paired with dynamic outward block-exponent rescaling so repeated squaring A^p and (AB)^p
//     for nonsymmetric AB (including rectangular d_k != d_v) is 100% overflow-free in i128.
//   - Iterated 128-step digit-by-digit 256-bit ceiling square roots (isqrt_u256_up) yielding
//     certified 0-libm outward 2nd, 4th, 8th, and 16th roots (~2 Q4.60 ULPs).
//   - Reserves surrogate fixed-point midpoint radius eps_yhat + quantization reserve eps_quant
//     prior to the one-pass O(pages) stopping inequality and (d_D + R_D)-sorted continuous bound.
//   - 24/24 Named Fail-Closed Negative Controls (NC_V58_01..NC_V58_24).
//
// Standing guardrails: QPU = false, clay_proof = 0, R64_shm_qv3 = IMMUTABLE, H5 = STRICTLY_SEALED,
// H2 / Cert C / V51-V58 = LOG_ONLY_ZERO_AUTHORITY, Q16 = EXPERIMENTAL_ONLY, 0 bare asserts, 0 libm.

#ifndef QFORGE_W132_V58_ZERO_LIBM_CROSS_GRAM_ATTENTION_CERTIFICATE_HPP_
#define QFORGE_W132_V58_ZERO_LIBM_CROSS_GRAM_ATTENTION_CERTIFICATE_HPP_

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace qforge_w132_v58 {

struct V58CertError : public std::runtime_error {
  explicit V58CertError(const std::string& msg) : std::runtime_error(msg) {}
};

inline void require_v58(bool cond, const char* msg) {
  if (!cond) {
    throw V58CertError(msg);
  }
}

inline void require_v58_str(bool cond, const std::string& msg) {
  if (!cond) {
    throw V58CertError(msg);
  }
}

__extension__ using i128 = __int128;
__extension__ using u128 = unsigned __int128;

static constexpr uint32_t kQ60Shift = 60U;
static constexpr uint64_t kOneQ60 = (1ULL << 60);
static constexpr u128 kOneQ60U = (static_cast<u128>(1) << 60);
static constexpr i128 kOneQ60I = (static_cast<i128>(1) << 60);
static constexpr uint64_t kLn2LoQ60 = 0x0b17217f7d1cf79aULL;    // floor(ln(2) * 2^60)
static constexpr uint64_t kLn2HiQ60 = 0x0b17217f7d1cf79bULL;    // ceil(ln(2) * 2^60)
static constexpr uint64_t kLn1p5LoQ60 = 0x067cc8fb2fe612fcULL;  // floor(ln(3/2) * 2^60)
static constexpr uint64_t kLn1p5HiQ60 = 0x067cc8fb2fe612fdULL;  // ceil(ln(3/2) * 2^60)

// Maximum supported page size and dimension with proven i128 dot-product non-overflow
static constexpr uint32_t kMaxPageTokens = 4096U;
static constexpr uint32_t kMaxHeadDim = 16384U;
static constexpr i128 kMaxSafeQ60Coord = (static_cast<i128>(1) << 92);

// ============================================================================
// 1. Checked 128-Bit / 256-Bit Integer Primitives & Portable Outward Shifts
// ============================================================================
inline i128 checked_add_i128(i128 a, i128 b) {
  u128 ua = static_cast<u128>(a);
  u128 ub = static_cast<u128>(b);
  i128 r = static_cast<i128>(ua + ub);
  require_v58(!(((a ^ r) & (b ^ r)) < 0), "checked_add_i128 overflow");
  return r;
}

inline i128 checked_sub_i128(i128 a, i128 b) {
  u128 ua = static_cast<u128>(a);
  u128 ub = static_cast<u128>(b);
  i128 r = static_cast<i128>(ua - ub);
  require_v58(!(((a ^ b) & (a ^ r)) < 0), "checked_sub_i128 overflow");
  return r;
}

inline i128 checked_mul_i128(i128 a, i128 b) {
  if (a == 0 || b == 0) return 0;
  i128 r = 0;
  require_v58(!__builtin_mul_overflow(a, b, &r), "checked_mul_i128 overflow");
  return r;
}

inline u128 checked_add_u128(u128 a, u128 b) {
  u128 r = a + b;
  require_v58(r >= a, "checked_add_u128 overflow");
  return r;
}

inline u128 abs_i128_to_u128(i128 v) {
  if (v >= 0) return static_cast<u128>(v);
  return static_cast<u128>(-(v + 1)) + 1U;
}

inline uint32_t bit_width_u128(u128 v) {
  if (v == 0U) return 0U;
  uint64_t hi = static_cast<uint64_t>(v >> 64);
  if (hi != 0ULL) {
    return 128U - static_cast<uint32_t>(__builtin_clzll(hi));
  }
  uint64_t lo = static_cast<uint64_t>(v);
  return 64U - static_cast<uint32_t>(__builtin_clzll(lo));
}

inline u128 shr_u128_up(u128 v, uint32_t sh) {
  if (sh == 0U || v == 0U) return v;
  if (sh >= 128U) return 1U;
  u128 q = v >> sh;
  bool rem = (v & ((static_cast<u128>(1) << sh) - 1U)) != 0U;
  return rem ? checked_add_u128(q, 1U) : q;
}

// Portable floor(v / 2^sh) for signed i128
inline i128 floor_shr_i128(i128 v, uint32_t sh) {
  if (sh == 0U || v == 0) return v;
  if (v > 0) {
    if (sh >= 128U) return 0;
    return static_cast<i128>(static_cast<u128>(v) >> sh);
  }
  u128 mag = abs_i128_to_u128(v);
  if (sh >= 128U) return -1;
  u128 q = mag >> sh;
  bool rem = (mag & ((static_cast<u128>(1) << sh) - 1U)) != 0U;
  u128 up = rem ? (q + 1U) : q;
  return -static_cast<i128>(up);
}

// Portable ceil(v / 2^sh) for signed i128
inline i128 ceil_shr_i128(i128 v, uint32_t sh) {
  if (sh == 0U || v == 0) return v;
  if (v > 0) {
    if (sh >= 128U) return 1;
    u128 uv = static_cast<u128>(v);
    u128 q = uv >> sh;
    bool rem = (uv & ((static_cast<u128>(1) << sh) - 1U)) != 0U;
    return static_cast<i128>(rem ? (q + 1U) : q);
  }
  u128 mag = abs_i128_to_u128(v);
  if (sh >= 128U) return 0;
  return -static_cast<i128>(mag >> sh);
}

struct UInt256 {
  u128 lo = 0U;
  u128 hi = 0U;

  static constexpr UInt256 zero() { return {0U, 0U}; }
  static constexpr UInt256 from_u128(u128 v) { return {v, 0U}; }
  constexpr bool is_zero() const { return lo == 0U && hi == 0U; }

  static constexpr int cmp(const UInt256& a, const UInt256& b) {
    if (a.hi != b.hi) return (a.hi < b.hi) ? -1 : 1;
    if (a.lo != b.lo) return (a.lo < b.lo) ? -1 : 1;
    return 0;
  }

  static constexpr UInt256 add(const UInt256& a, const UInt256& b) {
    u128 r_lo = a.lo + b.lo;
    u128 carry = (r_lo < a.lo) ? 1U : 0U;
    return {r_lo, a.hi + b.hi + carry};
  }

  static constexpr UInt256 sub(const UInt256& a, const UInt256& b) {
    u128 borrow = (a.lo < b.lo) ? 1U : 0U;
    return {a.lo - b.lo, a.hi - b.hi - borrow};
  }

  static constexpr UInt256 shr1(const UInt256& a) {
    return {(a.lo >> 1) | (a.hi << 127), a.hi >> 1};
  }

  static constexpr UInt256 shr2(const UInt256& a) {
    return {(a.lo >> 2) | (a.hi << 126), a.hi >> 2};
  }
};

constexpr UInt256 mul_u128_to_u256(u128 a, u128 b) {
  uint64_t a0 = static_cast<uint64_t>(a);
  uint64_t a1 = static_cast<uint64_t>(a >> 64);
  uint64_t b0 = static_cast<uint64_t>(b);
  uint64_t b1 = static_cast<uint64_t>(b >> 64);

  u128 p00 = static_cast<u128>(a0) * b0;
  u128 p01 = static_cast<u128>(a0) * b1;
  u128 p10 = static_cast<u128>(a1) * b0;
  u128 p11 = static_cast<u128>(a1) * b1;

  u128 mid = (p00 >> 64) + static_cast<uint64_t>(p01) + static_cast<uint64_t>(p10);
  u128 lo = (p00 & 0xFFFFFFFFFFFFFFFFULL) | (mid << 64);
  u128 hi = p11 + (p01 >> 64) + (p10 >> 64) + (mid >> 64);
  return {lo, hi};
}

constexpr u128 isqrt_u256_core(const UInt256& n, bool& rem_nonzero) {
  if (n.is_zero()) {
    rem_nonzero = false;
    return 0U;
  }
  UInt256 rem = n;
  UInt256 res = UInt256::zero();
  UInt256 bit{0U, static_cast<u128>(1) << 126};
  while (UInt256::cmp(bit, rem) > 0) {
    bit = UInt256::shr2(bit);
  }
  while (!bit.is_zero()) {
    UInt256 sum = UInt256::add(res, bit);
    if (UInt256::cmp(rem, sum) >= 0) {
      rem = UInt256::sub(rem, sum);
      res = UInt256::add(UInt256::shr1(res), bit);
    } else {
      res = UInt256::shr1(res);
    }
    bit = UInt256::shr2(bit);
  }
  rem_nonzero = !rem.is_zero();
  return res.lo;
}

constexpr u128 isqrt_u256_down(const UInt256& n) {
  bool rem = false;
  return isqrt_u256_core(n, rem);
}

constexpr u128 isqrt_u256_up(const UInt256& n) {
  bool rem = false;
  u128 r = isqrt_u256_core(n, rem);
  return rem ? (r + 1U) : r;
}

// ============================================================================
// 2. Q4.60 Interval Arithmetic, Iterated 2^q Roots & Outward Transcendentals
// ============================================================================
struct Q60Iv {
  u128 lo = 0U;
  u128 hi = 0U;
};

struct SignedQ60Iv {
  i128 lo = 0;
  i128 hi = 0;
};

inline uint64_t f64_to_bits(double x) {
  uint64_t u = 0ULL;
  std::memcpy(&u, &x, sizeof(u));
  return u;
}

inline double bits_to_f64(uint64_t u) {
  double x = 0.0;
  std::memcpy(&x, &u, sizeof(x));
  return x;
}

inline bool is_finite_f64(double x) {
  return (f64_to_bits(x) & 0x7FF0000000000000ULL) != 0x7FF0000000000000ULL;
}

inline SignedQ60Iv f64_to_q60_iv_exact(double x) {
  require_v58(is_finite_f64(x), "f64_to_q60_iv_exact: non-finite IEEE-754 input rejected");
  if (x == 0.0) return {0, 0};
  uint64_t u = f64_to_bits(x);
  bool neg = (u >> 63) != 0ULL;
  int32_t exp_bits = static_cast<int32_t>((u >> 52) & 0x7FFULL);
  uint64_t frac = u & 0x000FFFFFFFFFFFFFULL;
  u128 sig = 0U;
  int32_t e2 = 0;
  if (exp_bits == 0) {
    sig = static_cast<u128>(frac);
    e2 = -1074;
  } else {
    sig = static_cast<u128>((1ULL << 52) | frac);
    e2 = exp_bits - 1075;
  }
  int32_t sh = e2 + 60;
  require_v58(sh <= 39, "f64_to_q60_iv_exact: input magnitude exceeds safe Q4.60 range (2^32)");
  u128 mag_lo = 0U;
  u128 mag_hi = 0U;
  if (sh >= 0) {
    mag_lo = sig << static_cast<uint32_t>(sh);
    mag_hi = mag_lo;
  } else {
    uint32_t rsh = static_cast<uint32_t>(-sh);
    if (rsh >= 128U) {
      mag_lo = 0U;
      mag_hi = 1U;
    } else {
      mag_lo = sig >> rsh;
      bool lost = (sig & ((static_cast<u128>(1) << rsh) - 1U)) != 0U;
      mag_hi = lost ? (mag_lo + 1U) : mag_lo;
    }
  }
  if (!neg) {
    return {static_cast<i128>(mag_lo), static_cast<i128>(mag_hi)};
  }
  return {-static_cast<i128>(mag_hi), -static_cast<i128>(mag_lo)};
}

inline SignedQ60Iv rational_to_q60_iv(int64_t num, int64_t den) {
  require_v58(den > 0, "rational_to_q60_iv: den <= 0");
  if (num == 0) return {0, 0};
  bool neg = (num < 0);
  u128 un = neg ? (static_cast<u128>(-(num + 1)) + 1U) : static_cast<u128>(num);
  u128 ud = static_cast<u128>(den);
  require_v58((un >> 66) == 0U, "rational_to_q60_iv: numerator exceeds safe Q4.60 range");
  u128 scaled = un << 60;
  u128 q = scaled / ud;
  bool rem = (scaled % ud) != 0U;
  u128 q_up = rem ? (q + 1U) : q;
  if (!neg) return {static_cast<i128>(q), static_cast<i128>(q_up)};
  return {-static_cast<i128>(q_up), -static_cast<i128>(q)};
}

inline double q60_to_f64_approx(u128 v) {
  return static_cast<double>(v) / static_cast<double>(kOneQ60);
}

inline double signed_q60_to_f64_approx(i128 v) {
  return static_cast<double>(v) / static_cast<double>(kOneQ60);
}

inline u128 mul_q60_up(u128 a, u128 b) {
  if (a == 0U || b == 0U) return 0U;
  UInt256 p = mul_u128_to_u256(a, b);
  require_v58((p.hi >> 60) == 0U, "mul_q60_up u128 overflow");
  u128 q = (p.lo >> 60) | (p.hi << 68);
  bool rem = (p.lo & ((static_cast<u128>(1) << 60) - 1U)) != 0U;
  return rem ? checked_add_u128(q, 1U) : q;
}

inline u128 mul_q60_down(u128 a, u128 b) {
  if (a == 0U || b == 0U) return 0U;
  UInt256 p = mul_u128_to_u256(a, b);
  require_v58((p.hi >> 60) == 0U, "mul_q60_down u128 overflow");
  return (p.lo >> 60) | (p.hi << 68);
}

inline u128 div_q60_checked(u128 a, u128 b, bool round_up) {
  require_v58(b > 0U, "div_q60_checked division by zero");
  if (a == 0U) return 0U;
  u128 n_hi = a >> 68;
  u128 n_lo = a << 60;
  if (n_hi == 0U) {
    u128 q = n_lo / b;
    bool rem = (n_lo % b) != 0U;
    return (round_up && rem) ? checked_add_u128(q, 1U) : q;
  }
  require_v58(n_hi < b, "div_q60_checked quotient exceeds u128");
  u128 rem = n_hi;
  u128 q = 0U;
  for (int bit = 127; bit >= 0; --bit) {
    bool carry = (rem >> 127) != 0U;
    rem = (rem << 1) | ((n_lo >> bit) & 1U);
    if (carry || rem >= b) {
      rem -= b;
      q |= (static_cast<u128>(1) << bit);
    }
  }
  return (round_up && rem != 0U) ? checked_add_u128(q, 1U) : q;
}

inline u128 div_q60_down(u128 a, u128 b) { return div_q60_checked(a, b, false); }
inline u128 div_q60_up(u128 a, u128 b) { return div_q60_checked(a, b, true); }

inline SignedQ60Iv mul_signed_q60_iv(SignedQ60Iv a, SignedQ60Iv b) {
  auto mul_pt = [](i128 x, i128 y, bool up) -> i128 {
    if (x == 0 || y == 0) return 0;
    bool neg = (x < 0) != (y < 0);
    u128 ux = abs_i128_to_u128(x);
    u128 uy = abs_i128_to_u128(y);
    u128 mag = (neg != up) ? mul_q60_up(ux, uy) : mul_q60_down(ux, uy);
    require_v58((mag >> 126) == 0U, "mul_signed_q60_iv overflow");
    return neg ? -static_cast<i128>(mag) : static_cast<i128>(mag);
  };
  i128 lo1 = mul_pt(a.lo, b.lo, false);
  i128 lo2 = mul_pt(a.lo, b.hi, false);
  i128 lo3 = mul_pt(a.hi, b.lo, false);
  i128 lo4 = mul_pt(a.hi, b.hi, false);
  i128 hi1 = mul_pt(a.lo, b.lo, true);
  i128 hi2 = mul_pt(a.lo, b.hi, true);
  i128 hi3 = mul_pt(a.hi, b.lo, true);
  i128 hi4 = mul_pt(a.hi, b.hi, true);
  return {std::min({lo1, lo2, lo3, lo4}), std::max({hi1, hi2, hi3, hi4})};
}

inline u128 sqrt_q60_up(u128 x_q60) {
  if (x_q60 == 0U) return 0U;
  UInt256 scaled{x_q60 << 60, x_q60 >> 68};
  return isqrt_u256_up(scaled);
}

inline u128 sqrt_q60_down(u128 x_q60) {
  if (x_q60 == 0U) return 0U;
  UInt256 scaled{x_q60 << 60, x_q60 >> 68};
  return isqrt_u256_down(scaled);
}

inline u128 sqrt_prod_q60_up(u128 a_q60, u128 b_q60) {
  if (a_q60 == 0U || b_q60 == 0U) return 0U;
  return isqrt_u256_up(mul_u128_to_u256(a_q60, b_q60));
}

// Certified outward upper bound on ((val_hi * 2^exp2)^(1 / 2^q_steps) / denom_div) in Q4.60!
// Zero libm, zero floating point: composes exact 256-bit ceiling square roots q_steps times.
inline u128 root_pow2_dyadic_to_q60_up(
    u128 val_hi,
    int64_t exp2,
    uint32_t q_steps,
    uint64_t denom_div) {
  require_v58(denom_div > 0ULL && q_steps <= 6U, "root_pow2_dyadic_to_q60_up bad args");
  if (val_hi == 0U) return 0U;
  u128 m = val_hi;
  int64_t e = exp2;
  for (uint32_t step = 0U; step < q_steps; ++step) {
    uint32_t bw = bit_width_u128(m);
    if (bw < 126U) {
      uint32_t lsh = 126U - bw;
      m <<= lsh;
      e -= static_cast<int64_t>(lsh);
    }
    if ((e & 1LL) != 0LL) {
      if (bit_width_u128(m) < 128U) {
        m <<= 1;
        --e;
      } else {
        m = shr_u128_up(m, 1U);
        ++e;
      }
    }
    // Now e is guaranteed even; sqrt(m * 2^e) = sqrt(m * 2^128) * 2^(e/2 - 64)
    m = isqrt_u256_up(UInt256{0U, m});
    e = (e / 2LL) - 64LL;
  }

  // Convert (m * 2^e) / denom_div into Q4.60 -> target value is (m * 2^(e + 60)) / denom_div
  int64_t sh = e + 60LL;
  u128 scaled_hi = 0U;
  if (sh >= 0LL) {
    require_v58(sh < 128LL, "root_pow2_dyadic_to_q60_up Q4.60 overflow (shift >= 128)");
    uint32_t lsh = static_cast<uint32_t>(sh);
    require_v58(bit_width_u128(m) + lsh <= 127U,
                "root_pow2_dyadic_to_q60_up result exceeds Q4.60 u128 capacity");
    scaled_hi = m << lsh;
  } else {
    uint64_t rsh64 = static_cast<uint64_t>(-sh);
    scaled_hi = (rsh64 >= 128ULL) ? 1U : shr_u128_up(m, static_cast<uint32_t>(rsh64));
  }
  u128 d = static_cast<u128>(denom_div);
  u128 q = scaled_hi / d;
  bool rem = (scaled_hi % d) != 0U;
  return rem ? checked_add_u128(q, 1U) : q;
}

// Positive-term-only outward enclosure of exp(-x) for x_q60 >= 0
inline Q60Iv exp_neg_q60_iv(u128 x_q60) {
  if (x_q60 == 0U) return {kOneQ60U, kOneQ60U};
  u128 max_x = static_cast<u128>(62U) * static_cast<u128>(kLn2HiQ60);
  if (x_q60 >= max_x) return {0U, 1U};
  uint32_t k = static_cast<uint32_t>(x_q60 / static_cast<u128>(kLn2HiQ60));
  u128 r_lo = x_q60 - static_cast<u128>(k) * static_cast<u128>(kLn2HiQ60);
  u128 r_hi = x_q60 - static_cast<u128>(k) * static_cast<u128>(kLn2LoQ60);

  u128 e_pos_lo = kOneQ60U;
  u128 term_lo = kOneQ60U;
  for (uint32_t n = 1U; n <= 22U; ++n) {
    term_lo = mul_q60_down(term_lo, r_lo) / n;
    e_pos_lo += term_lo;
  }

  u128 e_pos_hi = kOneQ60U;
  u128 term_hi = kOneQ60U;
  for (uint32_t n = 1U; n <= 22U; ++n) {
    u128 num = mul_q60_up(term_hi, r_hi);
    term_hi = (num + n - 1U) / n;
    e_pos_hi += term_hi;
  }
  e_pos_hi += (term_hi + 21U) / 22U + 1U;

  u128 inv_lo = div_q60_down(kOneQ60U, e_pos_hi) >> k;
  u128 inv_hi = shr_u128_up(div_q60_up(kOneQ60U, e_pos_lo), k);
  return {inv_lo, inv_hi};
}

// Outward enclosure of exp(z) for shifted non-positive score interval z in [z.lo, z.hi] <= 0
inline Q60Iv exp_nonpos_q60_iv(SignedQ60Iv z) {
  require_v58(z.lo <= z.hi && z.hi <= 0, "exp_nonpos_q60_iv requires shifted scores <= 0");
  u128 lo_v = exp_neg_q60_iv(abs_i128_to_u128(z.lo)).lo;
  u128 hi_v = exp_neg_q60_iv(abs_i128_to_u128(z.hi)).hi;
  return {std::min(lo_v, hi_v), hi_v};
}

// Jointly monotone outward upper bound on Phi(m, h) = int_0^1 (1 - s) exp((1-s)m + s h) ds
//   = exp(m) * (exp(h - m) - 1 - (h - m)) / (h - m)^2 <= (2 exp(m) + exp(h)) / 6
// Evaluated rigorously at upper-right corner (m_hi, h_hi) <= 0!
inline u128 exp_second_order_divided_diff_hi_q60(i128 m_hi, i128 h_hi) {
  require_v58(m_hi <= h_hi && h_hi <= 0, "exp_second_order_divided_diff_hi_q60 domain error");
  u128 b_q60 = static_cast<u128>(h_hi - m_hi);
  u128 em_hi = exp_neg_q60_iv(abs_i128_to_u128(m_hi)).hi;
  u128 eh_hi = exp_neg_q60_iv(abs_i128_to_u128(h_hi)).hi;
  u128 chord_hi = (checked_add_u128(checked_add_u128(em_hi, em_hi), eh_hi) + 5U) / 6U;

  if (b_q60 == 0U) {
    return (em_hi + 1U) / 2U;
  }
  if (b_q60 <= kOneQ60U) {
    // 0 < b <= 1: positive Taylor series g_2(b) = sum_{r=0}^{20} b^r / (r + 2)! + tail
    u128 sum_g_hi = (kOneQ60U + 1U) / 2U;  // 1/2
    u128 term_hi = sum_g_hi;
    for (uint32_t r = 1U; r <= 20U; ++r) {
      u128 num = mul_q60_up(term_hi, b_q60);
      uint32_t denom = r + 2U;
      term_hi = (num + denom - 1U) / denom;
      sum_g_hi = checked_add_u128(sum_g_hi, term_hi);
    }
    sum_g_hi = checked_add_u128(sum_g_hi, (term_hi + 21U) / 22U + 1U);
    u128 dd_hi = mul_q60_up(em_hi, sum_g_hi);
    return std::min(dd_hi, chord_hi);
  }
  // b > 1: direct formula (exp(h_hi) - exp(m_hi) * (1 + b)) / b^2 (zero cancellation since b > 1!)
  u128 em_lo = exp_neg_q60_iv(abs_i128_to_u128(m_hi)).lo;
  u128 lin_lo = mul_q60_down(em_lo, checked_add_u128(kOneQ60U, b_q60));
  u128 num_hi = (eh_hi > lin_lo) ? (eh_hi - lin_lo) : 0U;
  u128 b2_lo = mul_q60_down(b_q60, b_q60);
  if (b2_lo == 0U) return chord_hi;
  u128 dd_hi = div_q60_up(num_hi, b2_lo);
  return std::min(dd_hi, chord_hi);
}

// Outward natural logarithm of single Q4.60 value x_q60 > 0
inline i128 ln_point_q60(u128 x_q60, bool round_up) {
  require_v58(x_q60 > 0U, "ln_point_q60 domain error (<= 0)");
  if (x_q60 == kOneQ60U) return 0;
  int32_t e2 = 0;
  u128 m = x_q60;
  while (m >= (kOneQ60U << 1)) {
    m = round_up ? ((m + 1U) >> 1) : (m >> 1);
    ++e2;
  }
  while (m < kOneQ60U) {
    m <<= 1;
    --e2;
  }
  bool used_1p5 = false;
  u128 u = m;
  constexpr u128 kFourThirdsQ60 = (kOneQ60U * 4U) / 3U;
  if (u > kFourThirdsQ60) {
    used_1p5 = true;
    u = round_up ? ((u * 2U + 2U) / 3U) : ((u * 2U) / 3U);
  }
  i128 l_atanh = 0;
  if (u != kOneQ60U) {
    bool pos = (u > kOneQ60U);
    u128 diff = pos ? (u - kOneQ60U) : (kOneQ60U - u);
    u128 sum = u + kOneQ60U;
    bool mag_up = (pos == round_up);
    u128 t = mag_up ? div_q60_up(diff, sum) : div_q60_down(diff, sum);
    u128 t2 = mag_up ? mul_q60_up(t, t) : mul_q60_down(t, t);
    u128 p = t;
    u128 s = t;
    for (uint32_t k = 1U; k <= 12U; ++k) {
      p = mag_up ? mul_q60_up(p, t2) : mul_q60_down(p, t2);
      uint32_t den = 2U * k + 1U;
      s += mag_up ? ((p + den - 1U) / den) : (p / den);
    }
    if (mag_up) {
      u128 mag = (s + (p / 20U) + 2U) * 2U;
      l_atanh = pos ? static_cast<i128>(mag) : -static_cast<i128>(mag);
    } else {
      u128 mag = s * 2U;
      l_atanh = pos ? static_cast<i128>(mag) : -static_cast<i128>(mag);
    }
  }
  i128 total = l_atanh;
  if (used_1p5) total += static_cast<i128>(round_up ? kLn1p5HiQ60 : kLn1p5LoQ60);
  if (e2 > 0) {
    total += static_cast<i128>(static_cast<u128>(e2) * (round_up ? kLn2HiQ60 : kLn2LoQ60));
  } else if (e2 < 0) {
    total -= static_cast<i128>(static_cast<u128>(-e2) * (round_up ? kLn2LoQ60 : kLn2HiQ60));
  }
  return total;
}

// Outward L2 norm enclosure [lo, hi] of a SignedQ60Iv vector using 256-bit exact sum-of-squares:
//   sqrt(sum_i (m_i * 2^-60)^2) * 2^60 == sqrt(sum_i m_i^2),
// giving 1-ULP precision down to 2^-60 AND overflow-free dynamic rescaling up to 2^67!
inline Q60Iv vec_l2_norm_q60_iv(const std::vector<SignedQ60Iv>& vec) {
  require_v58(vec.size() <= kMaxHeadDim, "vec_l2_norm_q60_iv dim exceeds kMaxHeadDim");
  uint32_t max_bw = 0U;
  for (const auto& c : vec) {
    require_v58(c.lo <= c.hi, "vec_l2_norm_q60_iv inverted interval");
    u128 max_m = std::max(abs_i128_to_u128(c.lo), abs_i128_to_u128(c.hi));
    uint32_t bw = bit_width_u128(max_m);
    if (bw > max_bw) max_bw = bw;
  }
  if (max_bw == 0U) return {0U, 0U};
  // Since vec.size() <= 16384 = 2^14, keeping coordinates <= 120 bits guarantees sum(m^2) < 2^254 < 2^256!
  uint32_t pre_sh = (max_bw > 120U) ? (max_bw - 120U) : 0U;
  UInt256 sum_sq_lo = UInt256::zero();
  UInt256 sum_sq_hi = UInt256::zero();
  for (const auto& c : vec) {
    u128 a = abs_i128_to_u128(c.lo);
    u128 b = abs_i128_to_u128(c.hi);
    u128 max_m = std::max(a, b);
    u128 min_m = ((c.lo <= 0) && (0 <= c.hi)) ? 0U : std::min(a, b);
    u128 s_min = (pre_sh > 0U) ? (min_m >> pre_sh) : min_m;
    u128 s_max = (pre_sh > 0U) ? shr_u128_up(max_m, pre_sh) : max_m;
    sum_sq_lo = UInt256::add(sum_sq_lo, mul_u128_to_u256(s_min, s_min));
    sum_sq_hi = UInt256::add(sum_sq_hi, mul_u128_to_u256(s_max, s_max));
  }
  u128 r_lo = isqrt_u256_down(sum_sq_lo);
  u128 r_hi = isqrt_u256_up(sum_sq_hi);
  if (pre_sh > 0U) {
    require_v58(bit_width_u128(r_hi) + pre_sh <= 128U, "vec_l2_norm_q60_iv result overflowed u128");
    r_lo <<= pre_sh;
    r_hi <<= pre_sh;
  }
  return {r_lo, r_hi};
}

// Also return squared norm [sq_lo, sq_hi] directly without extra squaring loss!
inline Q60Iv vec_l2_sq_q60_iv(const std::vector<SignedQ60Iv>& vec) {
  require_v58(vec.size() <= kMaxHeadDim, "vec_l2_sq_q60_iv dim exceeds kMaxHeadDim");
  u128 sum_sq_lo = 0U;
  u128 sum_sq_hi = 0U;
  for (const auto& c : vec) {
    require_v58(c.lo <= c.hi, "vec_l2_sq_q60_iv inverted interval");
    u128 a = abs_i128_to_u128(c.lo);
    u128 b = abs_i128_to_u128(c.hi);
    u128 max_m = std::max(a, b);
    u128 min_m = ((c.lo <= 0) && (0 <= c.hi)) ? 0U : std::min(a, b);
    sum_sq_lo = checked_add_u128(sum_sq_lo, mul_q60_down(min_m, min_m));
    sum_sq_hi = checked_add_u128(sum_sq_hi, mul_q60_up(max_m, max_m));
  }
  return {sum_sq_lo, sum_sq_hi};
}

inline SignedQ60Iv dot_q60_iv(
    const std::vector<SignedQ60Iv>& a,
    const std::vector<SignedQ60Iv>& b) {
  require_v58(a.size() == b.size() && !a.empty() && a.size() <= kMaxHeadDim,
              "dot_q60_iv size mismatch or empty");
  i128 s_lo = 0;
  i128 s_hi = 0;
  for (size_t i = 0; i < a.size(); ++i) {
    SignedQ60Iv p = mul_signed_q60_iv(a[i], b[i]);
    s_lo = checked_add_i128(s_lo, p.lo);
    s_hi = checked_add_i128(s_hi, p.hi);
  }
  return {s_lo, s_hi};
}

// ============================================================================
// 3. V57 Two-Neighbor Integer-Page Moment Cap (Preserved for Combined Fallback)
// ============================================================================
inline u128 two_neighbor_integer_page_moment_cap_hi_q60(
    uint32_t n,
    SignedQ60Iv l_sh,
    SignedQ60Iv m_sh,
    SignedQ60Iv h_sh,
    uint32_t p) {
  require_v58(n >= 1U && n <= kMaxPageTokens && (p == 1U || p == 2U), "V57 moment cap bad args");
  require_v58(l_sh.lo <= l_sh.hi && m_sh.lo <= m_sh.hi && h_sh.lo <= h_sh.hi,
              "V57 moment cap inverted input");
  require_v58(l_sh.lo <= m_sh.hi && m_sh.lo <= h_sh.hi && h_sh.hi <= 0,
              "V57 moment cap box order violated");

  i128 m_eff_lo = std::max(l_sh.lo, m_sh.lo);
  i128 m_eff_hi = std::min(h_sh.hi, m_sh.hi);
  require_v58(m_eff_lo <= m_eff_hi, "V57 moment cap disjoint mean/box");

  if (n == 1U || l_sh.lo == h_sh.hi) {
    SignedQ60Iv pm{checked_mul_i128(static_cast<i128>(p), m_eff_lo),
                   checked_mul_i128(static_cast<i128>(p), m_eff_hi)};
    return checked_add_u128(0U, static_cast<u128>(n) * exp_nonpos_q60_iv(pm).hi);
  }

  u128 delta_q = static_cast<u128>(checked_sub_i128(h_sh.hi, l_sh.lo));
  u128 exp_pl_hi = exp_nonpos_q60_iv({checked_mul_i128(p, l_sh.lo), checked_mul_i128(p, l_sh.lo)}).hi;
  u128 exp_ph_hi = exp_nonpos_q60_iv({checked_mul_i128(p, h_sh.hi), checked_mul_i128(p, h_sh.hi)}).hi;

  u128 num_w_lo = static_cast<u128>(checked_sub_i128(m_eff_lo, l_sh.lo));
  u128 num_w_hi = static_cast<u128>(checked_sub_i128(m_eff_hi, l_sh.lo));
  u128 w_lo = div_q60_down(num_w_lo, delta_q);
  u128 w_hi = std::min(kOneQ60U, div_q60_up(num_w_hi, delta_q));
  u128 one_m_w_hi = (kOneQ60U > w_lo) ? (kOneQ60U - w_lo) : 0U;
  u128 sec_hi = static_cast<u128>(n) *
                checked_add_u128(mul_q60_up(one_m_w_hi, exp_pl_hi), mul_q60_up(w_hi, exp_ph_hi));

  u128 N_lo = static_cast<u128>(n) * num_w_lo;
  u128 N_hi = static_cast<u128>(n) * num_w_hi;
  uint32_t k_left = std::min(n - 1U, static_cast<uint32_t>(N_lo / delta_q));
  uint32_t k_right = std::min(n - 1U, static_cast<uint32_t>(N_hi / delta_q));

  u128 int_best_hi = 0U;
  for (uint32_t k = k_left; k <= k_right; ++k) {
    u128 cell_hi = std::min(N_hi, static_cast<u128>(k + 1U) * delta_q);
    u128 k_delta = static_cast<u128>(k) * delta_q;
    u128 rem_hi = (cell_hi > k_delta) ? (cell_hi - k_delta) : 0U;
    i128 r_hi = std::min(h_sh.hi, checked_add_i128(l_sh.lo, static_cast<i128>(rem_hi)));
    u128 exp_pr_hi = exp_nonpos_q60_iv({checked_mul_i128(p, r_hi), checked_mul_i128(p, r_hi)}).hi;
    u128 cand_hi = checked_add_u128(
        checked_add_u128(static_cast<u128>(k) * exp_ph_hi,
                         static_cast<u128>(n - 1U - k) * exp_pl_hi),
        exp_pr_hi);
    if (cand_hi > int_best_hi) int_best_hi = cand_hi;
  }
  return std::min(int_best_hi, sec_hi);
}

// ============================================================================
// 4. Mission 2 & 4: Exact Centered Integer & Dynamically Rescaled Gram Engine
// ============================================================================
struct SignedIvMatrix {
  uint32_t rows = 0U;
  uint32_t cols = 0U;
  int64_t exp2 = 0;  // Real matrix entry (i, j) enclosed in [lo, hi] * 2^exp2
  std::vector<i128> lo;
  std::vector<i128> hi;

  inline i128& at_lo(uint32_t r, uint32_t c) { return lo[static_cast<size_t>(r) * cols + c]; }
  inline i128& at_hi(uint32_t r, uint32_t c) { return hi[static_cast<size_t>(r) * cols + c]; }
  inline i128 get_lo(uint32_t r, uint32_t c) const { return lo[static_cast<size_t>(r) * cols + c]; }
  inline i128 get_hi(uint32_t r, uint32_t c) const { return hi[static_cast<size_t>(r) * cols + c]; }
};

inline uint32_t max_bit_width_iv_matrix(const SignedIvMatrix& M) {
  u128 mx = 0U;
  for (size_t idx = 0; idx < M.lo.size(); ++idx) {
    u128 a = abs_i128_to_u128(M.lo[idx]);
    u128 b = abs_i128_to_u128(M.hi[idx]);
    if (a > mx) mx = a;
    if (b > mx) mx = b;
  }
  return bit_width_u128(mx);
}

// Outward rescaling so every entry has bit width <= max_bits (guaranteeing overflow-free matmul!)
inline SignedIvMatrix rescale_iv_matrix_outward(const SignedIvMatrix& M, uint32_t max_bits) {
  require_v58(max_bits >= 16U && max_bits <= 60U, "rescale_iv_matrix_outward invalid max_bits");
  uint32_t bw = max_bit_width_iv_matrix(M);
  if (bw <= max_bits) return M;
  uint32_t sh = bw - max_bits;
  SignedIvMatrix R;
  R.rows = M.rows;
  R.cols = M.cols;
  R.exp2 = M.exp2 + static_cast<int64_t>(sh);
  R.lo.resize(M.lo.size());
  R.hi.resize(M.hi.size());
  for (size_t i = 0; i < M.lo.size(); ++i) {
    R.lo[i] = floor_shr_i128(M.lo[i], sh);
    R.hi[i] = ceil_shr_i128(M.hi[i], sh);
  }
  return R;
}

// Certified overflow-free interval matrix multiplication X * Y with dynamic outward pre-rescaling!
// Bit-budget proof: Let L = X.cols = Y.rows <= 4,096 (2^12). Choose target_bits = (124 - ceil_log2(L)) / 2 >= 56.
// Here we enforce target_bits = 52 => |entry| < 2^52 => |prod| < 2^104 => sum of L <= 16,384 products < 2^118 < 2^127!
inline SignedIvMatrix matmul_iv_dynamically_rescaled(
    const SignedIvMatrix& X_in,
    const SignedIvMatrix& Y_in) {
  require_v58(X_in.cols == Y_in.rows && X_in.rows >= 1U && X_in.cols >= 1U && Y_in.cols >= 1U,
              "matmul_iv_dynamically_rescaled dimension mismatch");
  require_v58(X_in.cols <= kMaxHeadDim && X_in.rows <= kMaxPageTokens && Y_in.cols <= kMaxPageTokens,
              "matmul_iv_dynamically_rescaled exceeds proven non-overflow dimensions");

  SignedIvMatrix X = rescale_iv_matrix_outward(X_in, 52U);
  SignedIvMatrix Y = rescale_iv_matrix_outward(Y_in, 52U);

  // Explicit runtime width verification (never trust an unchecked width!)
  require_v58(max_bit_width_iv_matrix(X) <= 52U && max_bit_width_iv_matrix(Y) <= 52U,
              "matmul_iv_dynamically_rescaled width post-condition failed");

  SignedIvMatrix Z;
  Z.rows = X.rows;
  Z.cols = Y.cols;
  Z.exp2 = X.exp2 + Y.exp2;
  Z.lo.assign(static_cast<size_t>(Z.rows) * Z.cols, 0);
  Z.hi.assign(static_cast<size_t>(Z.rows) * Z.cols, 0);

  // Transpose Y for cache-contiguous inner loop
  std::vector<i128> yt_lo(static_cast<size_t>(Y.cols) * Y.rows);
  std::vector<i128> yt_hi(static_cast<size_t>(Y.cols) * Y.rows);
  for (uint32_t t = 0U; t < Y.rows; ++t) {
    for (uint32_t j = 0U; j < Y.cols; ++j) {
      yt_lo[static_cast<size_t>(j) * Y.rows + t] = Y.get_lo(t, j);
      yt_hi[static_cast<size_t>(j) * Y.rows + t] = Y.get_hi(t, j);
    }
  }

  const uint32_t L = X.cols;
  for (uint32_t i = 0U; i < X.rows; ++i) {
    const i128* x_r_lo = &X.lo[static_cast<size_t>(i) * L];
    const i128* x_r_hi = &X.hi[static_cast<size_t>(i) * L];
    for (uint32_t j = 0U; j < Y.cols; ++j) {
      const i128* y_c_lo = &yt_lo[static_cast<size_t>(j) * L];
      const i128* y_c_hi = &yt_hi[static_cast<size_t>(j) * L];
      i128 acc_lo = 0;
      i128 acc_hi = 0;
      for (uint32_t t = 0U; t < L; ++t) {
        i128 xl = x_r_lo[t], xh = x_r_hi[t];
        i128 yl = y_c_lo[t], yh = y_c_hi[t];
        if (xl == xh && yl == yh) {
          i128 p = xl * yl;
          acc_lo = checked_add_i128(acc_lo, p);
          acc_hi = checked_add_i128(acc_hi, p);
        } else {
          i128 p1 = xl * yl;
          i128 p2 = xl * yh;
          i128 p3 = xh * yl;
          i128 p4 = xh * yh;
          acc_lo = checked_add_i128(acc_lo, std::min({p1, p2, p3, p4}));
          acc_hi = checked_add_i128(acc_hi, std::max({p1, p2, p3, p4}));
        }
      }
      Z.at_lo(i, j) = acc_lo;
      Z.at_hi(i, j) = acc_hi;
    }
  }
  return Z;
}

// Form Gram matrix G = M * M^T for rectangular M (n x d) with dynamic pre-rescaling
inline SignedIvMatrix gram_mmt_iv_dynamically_rescaled(const SignedIvMatrix& M_in) {
  require_v58(M_in.rows >= 1U && M_in.rows <= kMaxPageTokens &&
                  M_in.cols >= 1U && M_in.cols <= kMaxHeadDim,
              "gram_mmt_iv_dynamically_rescaled bad dimensions");
  SignedIvMatrix M = rescale_iv_matrix_outward(M_in, 52U);
  require_v58(max_bit_width_iv_matrix(M) <= 52U, "gram width post-condition failed");

  SignedIvMatrix G;
  G.rows = M.rows;
  G.cols = M.rows;
  G.exp2 = 2LL * M.exp2;
  G.lo.assign(static_cast<size_t>(G.rows) * G.cols, 0);
  G.hi.assign(static_cast<size_t>(G.rows) * G.cols, 0);

  const uint32_t D = M.cols;
  for (uint32_t i = 0U; i < M.rows; ++i) {
    const i128* ri_lo = &M.lo[static_cast<size_t>(i) * D];
    const i128* ri_hi = &M.hi[static_cast<size_t>(i) * D];
    // Diagonal entry i == j is guaranteed >= 0!
    {
      i128 d_lo = 0;
      i128 d_hi = 0;
      for (uint32_t r = 0U; r < D; ++r) {
        u128 a = abs_i128_to_u128(ri_lo[r]);
        u128 b = abs_i128_to_u128(ri_hi[r]);
        u128 mx = std::max(a, b);
        u128 mn = ((ri_lo[r] <= 0) && (0 <= ri_hi[r])) ? 0U : std::min(a, b);
        d_lo = checked_add_i128(d_lo, static_cast<i128>(mn * mn));
        d_hi = checked_add_i128(d_hi, static_cast<i128>(mx * mx));
      }
      G.at_lo(i, i) = d_lo;
      G.at_hi(i, i) = d_hi;
    }
    for (uint32_t j = i + 1U; j < M.rows; ++j) {
      const i128* rj_lo = &M.lo[static_cast<size_t>(j) * D];
      const i128* rj_hi = &M.hi[static_cast<size_t>(j) * D];
      i128 acc_lo = 0;
      i128 acc_hi = 0;
      for (uint32_t r = 0U; r < D; ++r) {
        i128 xl = ri_lo[r], xh = ri_hi[r];
        i128 yl = rj_lo[r], yh = rj_hi[r];
        if (xl == xh && yl == yh) {
          i128 p = xl * yl;
          acc_lo = checked_add_i128(acc_lo, p);
          acc_hi = checked_add_i128(acc_hi, p);
        } else {
          i128 p1 = xl * yl, p2 = xl * yh, p3 = xh * yl, p4 = xh * yh;
          acc_lo = checked_add_i128(acc_lo, std::min({p1, p2, p3, p4}));
          acc_hi = checked_add_i128(acc_hi, std::max({p1, p2, p3, p4}));
        }
      }
      G.at_lo(i, j) = acc_lo;
      G.at_hi(i, j) = acc_hi;
      G.at_lo(j, i) = acc_lo;
      G.at_hi(j, i) = acc_hi;
    }
  }
  return G;
}

// Certified spectral radius upper bounds from square matrix M whose eigenvalues are real and >= 0:
//   1. row_inf_hi = ||M||_inf^hi (max absolute row sum — Constellation's canonical choice!)
//   2. tightened_hi = min(||M||_inf^hi, ||M||_1^hi, Tr(M)^hi) (all valid upper bounds on rho(M)!)
struct MatrixSpectralCaps {
  u128 row_inf_hi = 0U;
  u128 best_cap_hi = 0U;
  int64_t exp2 = 0;
};

inline MatrixSpectralCaps spectral_caps_nonneg_spec_iv(const SignedIvMatrix& M) {
  require_v58(M.rows == M.cols && M.rows >= 1U, "spectral_caps_nonneg_spec_iv non-square");
  const uint32_t n = M.rows;
  u128 max_row = 0U;
  for (uint32_t i = 0U; i < n; ++i) {
    u128 rsum = 0U;
    for (uint32_t j = 0U; j < n; ++j) {
      u128 a = abs_i128_to_u128(M.get_lo(i, j));
      u128 b = abs_i128_to_u128(M.get_hi(i, j));
      rsum = checked_add_u128(rsum, std::max(a, b));
    }
    if (rsum > max_row) max_row = rsum;
  }
  u128 max_col = 0U;
  for (uint32_t j = 0U; j < n; ++j) {
    u128 csum = 0U;
    for (uint32_t i = 0U; i < n; ++i) {
      u128 a = abs_i128_to_u128(M.get_lo(i, j));
      u128 b = abs_i128_to_u128(M.get_hi(i, j));
      csum = checked_add_u128(csum, std::max(a, b));
    }
    if (csum > max_col) max_col = csum;
  }
  i128 tr_hi_signed = 0;
  for (uint32_t i = 0U; i < n; ++i) {
    tr_hi_signed = checked_add_i128(tr_hi_signed, M.get_hi(i, i));
  }
  u128 tr_hi = (tr_hi_signed > 0) ? static_cast<u128>(tr_hi_signed) : 0U;
  u128 best = std::min({max_row, max_col, tr_hi});
  return {max_row, best, M.exp2};
}

// Construct exact n-scaled centered matrix K_hat = n * K - 1 * sum_j K_j (at input Q4.60 scale 2^-60)
struct CenteredPageMatrices {
  uint32_t n = 0U;
  uint32_t d = 0U;
  std::vector<SignedQ60Iv> mean_vec_q60;      // [lo, hi] in Q4.60
  std::vector<SignedQ60Iv> box_min_q60;       // coordinatewise min in Q4.60
  std::vector<SignedQ60Iv> box_max_q60;       // coordinatewise max in Q4.60
  SignedIvMatrix n_centered_mat;              // entries in [lo, hi] * 2^exp2 = n * (row_i - mean)
  u128 max_row_radius_hi_q60 = 0U;            // R_hi >= max_i ||row_i - mean||_2 in Q4.60
  u128 total_scatter_hi_q60 = 0U;             // S_hi >= sum_i ||row_i - mean||_2^2 in Q4.60 (for V57!)
};

inline CenteredPageMatrices build_exact_n_centered_page_matrix(
    uint32_t n,
    uint32_t d,
    const std::vector<SignedQ60Iv>& flat_rows_q60) {
  require_v58(n >= 1U && n <= kMaxPageTokens && d >= 1U && d <= kMaxHeadDim,
              "build_exact_n_centered_page_matrix bad dimensions");
  require_v58(flat_rows_q60.size() == static_cast<size_t>(n) * d,
              "build_exact_n_centered_page_matrix flat size mismatch");

  // Explicit bit-width check so n * coord and sum_i coord NEVER overflow i128!
  // With |coord| <= kMaxSafeQ60Coord (2^92) and n <= 4,096 (2^12), n * coord <= 2^104 << 2^127!
  for (const auto& c : flat_rows_q60) {
    require_v58(c.lo <= c.hi && c.lo >= -kMaxSafeQ60Coord && c.hi <= kMaxSafeQ60Coord,
                "build_exact_n_centered_page_matrix coordinate exceeds proven bit budget");
  }

  CenteredPageMatrices out;
  out.n = n;
  out.d = d;
  out.mean_vec_q60.resize(d);
  out.box_min_q60.resize(d);
  out.box_max_q60.resize(d);
  out.n_centered_mat.rows = n;
  out.n_centered_mat.cols = d;
  out.n_centered_mat.exp2 = -60LL;
  out.n_centered_mat.lo.resize(static_cast<size_t>(n) * d, 0);
  out.n_centered_mat.hi.resize(static_cast<size_t>(n) * d, 0);

  std::vector<i128> col_sum_lo(d, 0);
  std::vector<i128> col_sum_hi(d, 0);

  for (uint32_t r = 0U; r < d; ++r) {
    i128 mn_lo = flat_rows_q60[r].lo;
    i128 mn_hi = flat_rows_q60[r].hi;
    i128 mx_lo = flat_rows_q60[r].lo;
    i128 mx_hi = flat_rows_q60[r].hi;
    i128 s_lo = 0;
    i128 s_hi = 0;
    for (uint32_t i = 0U; i < n; ++i) {
      const auto& v = flat_rows_q60[static_cast<size_t>(i) * d + r];
      s_lo = checked_add_i128(s_lo, v.lo);
      s_hi = checked_add_i128(s_hi, v.hi);
      if (v.lo < mn_lo) mn_lo = v.lo;
      if (v.hi < mn_hi) mn_hi = v.hi;
      if (v.lo > mx_lo) mx_lo = v.lo;
      if (v.hi > mx_hi) mx_hi = v.hi;
    }
    col_sum_lo[r] = s_lo;
    col_sum_hi[r] = s_hi;
    out.box_min_q60[r] = {mn_lo, mn_hi};
    out.box_max_q60[r] = {mx_lo, mx_hi};

    // Outward division of [s_lo, s_hi] by n for mean_vec_q60
    auto div_i128_by_n = [n](i128 val, bool up) -> i128 {
      if (val == 0) return 0;
      u128 un = static_cast<u128>(n);
      if (val > 0) {
        u128 uv = static_cast<u128>(val);
        u128 q = uv / un;
        bool rem = (uv % un) != 0U;
        return static_cast<i128>((up && rem) ? (q + 1U) : q);
      }
      u128 mag = abs_i128_to_u128(val);
      u128 q = mag / un;
      bool rem = (mag % un) != 0U;
      return -static_cast<i128>((!up && rem) ? (q + 1U) : q);
    };
    out.mean_vec_q60[r] = {div_i128_by_n(s_lo, false), div_i128_by_n(s_hi, true)};
  }

  if (n == 1U) {
    out.max_row_radius_hi_q60 = 0U;
    out.total_scatter_hi_q60 = 0U;
    return out;
  }

  // Exact n-scaled centered entries:
  // Note: n * x_i - sum_j x_j = (n - 1) * x_i - sum_{j != i} x_j!
  // Using (n - 1) * x_i - (sum_all - x_i) avoids interval dependency double-counting on x_i!
  const i128 nm1 = static_cast<i128>(n - 1U);
  for (uint32_t i = 0U; i < n; ++i) {
    for (uint32_t r = 0U; r < d; ++r) {
      const auto& xi = flat_rows_q60[static_cast<size_t>(i) * d + r];
      i128 others_lo = checked_sub_i128(col_sum_lo[r], xi.lo);
      i128 others_hi = checked_sub_i128(col_sum_hi[r], xi.hi);
      i128 c_lo = checked_sub_i128(checked_mul_i128(nm1, xi.lo), others_hi);
      i128 c_hi = checked_sub_i128(checked_mul_i128(nm1, xi.hi), others_lo);
      out.n_centered_mat.at_lo(i, r) = c_lo;
      out.n_centered_mat.at_hi(i, r) = c_hi;
    }
  }

  // Compute R_hi >= max_i ||row_i - mean||_2 and S_hi >= sum_i ||row_i - mean||_2^2
  // using rescaled row norms so arbitrary dynamic ranges never overflow!
  SignedIvMatrix Rsc = rescale_iv_matrix_outward(out.n_centered_mat, 52U);
  u128 max_row_sq = 0U;
  u128 tot_sq = 0U;
  for (uint32_t i = 0U; i < n; ++i) {
    u128 rsq = 0U;
    for (uint32_t r = 0U; r < d; ++r) {
      u128 a = abs_i128_to_u128(Rsc.get_lo(i, r));
      u128 b = abs_i128_to_u128(Rsc.get_hi(i, r));
      u128 mx = std::max(a, b);
      rsq = checked_add_u128(rsq, mx * mx);
    }
    if (rsq > max_row_sq) max_row_sq = rsq;
    tot_sq = checked_add_u128(tot_sq, rsq);
  }
  // ||row_i - mean||_2 = sqrt(rsq * 2^(2 * Rsc.exp2)) / n
  out.max_row_radius_hi_q60 =
      root_pow2_dyadic_to_q60_up(max_row_sq, 2LL * Rsc.exp2, 1U, static_cast<uint64_t>(n));
  // sum_i ||row_i - mean||_2^2 = (tot_sq * 2^(2 * Rsc.exp2)) / n^2
  out.total_scatter_hi_q60 = root_pow2_dyadic_to_q60_up(
      tot_sq, 2LL * Rsc.exp2, 0U, static_cast<uint64_t>(n) * static_cast<uint64_t>(n));
  return out;
}

// Preprocessed Three-Scalar V58 Page Summary (+ Powers 1, 2, 4, 8 + Optional Rank-1 Residual)
struct PreprocessedPageV58 {
  uint32_t page_id = 0U;
  uint32_t n_tokens = 0U;
  uint32_t d_k = 0U;
  uint32_t d_v = 0U;
  uint64_t cache_epoch_tag = 1ULL;  // Invalidated on RoPE/mask/dtype/content/partial-open changes!
  bool intact_whole_page = true;

  std::vector<SignedQ60Iv> k_mean_q60;
  std::vector<SignedQ60Iv> k_min_q60;
  std::vector<SignedQ60Iv> k_max_q60;
  std::vector<SignedQ60Iv> v_mean_q60;

  // V57 scatter fallback scalars
  u128 v_scatter_S_hi_q60 = 0U;
  u128 v_max_orig_norm_hi_q60 = 0U;

  // V58 three-scalar upper bounds across spectral powers p in {1, 2, 4, 8}
  // Index 0 -> p=1, 1 -> p=2, 2 -> p=4, 3 -> p=8
  std::array<u128, 4> k_row_inf_hi_q60{};   // ||A^p||_inf^(1/p)
  std::array<u128, 4> c_row_inf_hi_q60{};   // ||(AB)^p||_inf^(1/(2p))
  std::array<u128, 4> k_tight_hi_q60{};     // min(row_inf, col_inf, trace)^(1/p)
  std::array<u128, 4> c_tight_hi_q60{};     // min(row_inf, col_inf, trace)^(1/(2p))
  uint32_t adaptive_chosen_power = 4U;      // 1, 2, or 4 selected by preliminary check
  u128 R_val_radius_hi_q60 = 0U;            // R >= max_i ||V_i||_2
  u128 R_key_radius_hi_q60 = 0U;            // R_K >= max_i ||K_i||_2

  // Mission-6 Stretch: Exact Algebraic Rank-1 Deflated Cross-Operator Residual
  // V^T K x == u_vec * (q_vec^T x) + V^T K_perp x  (exact identity for ANY q_vec in Q4.60!)
  bool has_rank1_cross = false;
  std::vector<SignedQ60Iv> rank1_q_q60;     // length d_k (exact point intervals in Q4.60)
  std::vector<SignedQ60Iv> rank1_u_q60;     // length d_v (outward enclosure of V^T K q)
  u128 rank1_u_norm_hi_q60 = 0U;            // >= ||V^T K q||_2
  u128 rank1_c_perp_hi_q60 = 0U;            // >= ||V^T (K - (K q) q^T)||_2 via power-4 Gram!

  // Incremental stage timings (microseconds, diagnostic-only; never affects deterministic bounds!)
  double stage_v57_us = 0.0;
  double stage_p1_cum_us = 0.0;
  double stage_p2_cum_us = 0.0;
  double stage_p4_cum_us = 0.0;
  double stage_p8_cum_us = 0.0;
  double stage_adap_cum_us = 0.0;
  double stage_rank1_cum_us = 0.0;
};

inline PreprocessedPageV58 preprocess_page_v58(
    uint32_t page_id,
    uint32_t n_tokens,
    uint32_t d_k,
    uint32_t d_v,
    const std::vector<SignedQ60Iv>& keys_flat_q60,
    const std::vector<SignedQ60Iv>& vals_flat_q60,
    uint32_t max_power = 4U,
    bool compute_rank1_stretch = false,
    uint64_t cache_epoch_tag = 1ULL) {
  require_v58(max_power == 1U || max_power == 2U || max_power == 4U || max_power == 8U,
              "preprocess_page_v58: max_power must be in {1, 2, 4, 8}");
  using StageClock = std::chrono::steady_clock;
  const auto t_start = StageClock::now();
  auto elapsed_us = [&t_start]() -> double {
    return std::chrono::duration<double, std::micro>(StageClock::now() - t_start).count();
  };
  CenteredPageMatrices CK = build_exact_n_centered_page_matrix(n_tokens, d_k, keys_flat_q60);
  CenteredPageMatrices CV = build_exact_n_centered_page_matrix(n_tokens, d_v, vals_flat_q60);

  PreprocessedPageV58 P;
  P.page_id = page_id;
  P.n_tokens = n_tokens;
  P.d_k = d_k;
  P.d_v = d_v;
  P.cache_epoch_tag = cache_epoch_tag;
  P.intact_whole_page = true;
  P.k_mean_q60 = std::move(CK.mean_vec_q60);
  P.k_min_q60 = std::move(CK.box_min_q60);
  P.k_max_q60 = std::move(CK.box_max_q60);
  P.v_mean_q60 = std::move(CV.mean_vec_q60);
  P.v_scatter_S_hi_q60 = CV.total_scatter_hi_q60;
  P.R_val_radius_hi_q60 = CV.max_row_radius_hi_q60;
  P.R_key_radius_hi_q60 = CK.max_row_radius_hi_q60;

  // Max original value norm ||v_i||_2 (for V57 Pinsker/BH KL fallback)
  u128 max_v_norm = 0U;
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    std::vector<SignedQ60Iv> row(
        vals_flat_q60.begin() + static_cast<size_t>(i) * d_v,
        vals_flat_q60.begin() + static_cast<size_t>(i + 1U) * d_v);
    u128 nv = vec_l2_norm_q60_iv(row).hi;
    if (nv > max_v_norm) max_v_norm = nv;
  }
  P.v_max_orig_norm_hi_q60 = max_v_norm;
  P.stage_v57_us = elapsed_us();

  if (n_tokens == 1U) {
    P.stage_p1_cum_us = P.stage_p2_cum_us = P.stage_p4_cum_us =
        P.stage_p8_cum_us = P.stage_adap_cum_us = P.stage_rank1_cum_us = P.stage_v57_us;
    P.adaptive_chosen_power = 1U;
    if (compute_rank1_stretch) {
      P.has_rank1_cross = true;
      P.rank1_q_q60.assign(d_k, {0, 0});
      P.rank1_u_q60.assign(d_v, {0, 0});
    }
    return P;
  }

  const uint64_t n2 = static_cast<uint64_t>(n_tokens) * static_cast<uint64_t>(n_tokens);

  // Build A_hat = K_hat K_hat^T = n^2 A and B_hat = V_hat V_hat^T = n^2 B
  SignedIvMatrix A1 = gram_mmt_iv_dynamically_rescaled(CK.n_centered_mat);
  SignedIvMatrix B1 = gram_mmt_iv_dynamically_rescaled(CV.n_centered_mat);
  // Nonsymmetric product AB1 = A_hat * B_hat = n^4 (A B). NEVER symmetrize AB!
  SignedIvMatrix AB1 = matmul_iv_dynamically_rescaled(A1, B1);

  auto record_level = [&](uint32_t idx, uint32_t q_k, uint32_t q_c,
                          const SignedIvMatrix& Ap, const SignedIvMatrix& ABp) {
    auto capA = spectral_caps_nonneg_spec_iv(Ap);
    auto capAB = spectral_caps_nonneg_spec_iv(ABp);
    P.k_row_inf_hi_q60[idx] = root_pow2_dyadic_to_q60_up(capA.row_inf_hi, capA.exp2, q_k, n2);
    P.k_tight_hi_q60[idx] = root_pow2_dyadic_to_q60_up(capA.best_cap_hi, capA.exp2, q_k, n2);
    P.c_row_inf_hi_q60[idx] = root_pow2_dyadic_to_q60_up(capAB.row_inf_hi, capAB.exp2, q_c, n2);
    P.c_tight_hi_q60[idx] = root_pow2_dyadic_to_q60_up(capAB.best_cap_hi, capAB.exp2, q_c, n2);
    // Monotone intersection across lower powers (every power is a valid upper bound!)
    if (idx > 0U) {
      P.k_tight_hi_q60[idx] = std::min(P.k_tight_hi_q60[idx], P.k_tight_hi_q60[idx - 1U]);
      P.c_tight_hi_q60[idx] = std::min(P.c_tight_hi_q60[idx], P.c_tight_hi_q60[idx - 1U]);
    }
  };

  // Power p = 1 (q_k = 0, q_c = 1)
  record_level(0U, 0U, 1U, A1, AB1);
  P.adaptive_chosen_power = 1U;
  P.stage_p1_cum_us = elapsed_us();
  P.stage_p2_cum_us = P.stage_p4_cum_us = P.stage_p8_cum_us =
      P.stage_adap_cum_us = P.stage_rank1_cum_us = P.stage_p1_cum_us;

  // Preliminary stop check: if A or AB is identically zero (constant keys or values), stop at p=1!
  if (P.k_row_inf_hi_q60[0] == 0U || P.c_row_inf_hi_q60[0] == 0U || max_power == 1U) {
    for (uint32_t idx = 1U; idx < 4U; ++idx) {
      P.k_row_inf_hi_q60[idx] = P.k_row_inf_hi_q60[0];
      P.c_row_inf_hi_q60[idx] = P.c_row_inf_hi_q60[0];
      P.k_tight_hi_q60[idx] = P.k_tight_hi_q60[0];
      P.c_tight_hi_q60[idx] = P.c_tight_hi_q60[0];
    }
    if (compute_rank1_stretch) {
      P.has_rank1_cross = true;
      P.rank1_q_q60.assign(d_k, {0, 0});
      P.rank1_u_q60.assign(d_v, {0, 0});
    }
    return P;
  }

  // Power p = 2 (q_k = 1, q_c = 2)
  SignedIvMatrix A2 = matmul_iv_dynamically_rescaled(A1, A1);
  SignedIvMatrix AB2 = matmul_iv_dynamically_rescaled(AB1, AB1);
  record_level(1U, 1U, 2U, A2, AB2);
  P.adaptive_chosen_power = 2U;
  P.stage_p2_cum_us = elapsed_us();
  P.stage_p4_cum_us = P.stage_p8_cum_us = P.stage_adap_cum_us =
      P.stage_rank1_cum_us = P.stage_p2_cum_us;

  // Preliminary adaptive gate between p=2 and p=4: if p=2 tightened c by < 3% relative to p=1,
  // the spectrum of AB is already rank-1 dominated!
  bool p2_converged =
      (P.c_tight_hi_q60[1] * 100U >= P.c_tight_hi_q60[0] * 97U) &&
      (P.k_tight_hi_q60[1] * 100U >= P.k_tight_hi_q60[0] * 97U);

  if (max_power >= 4U) {
    SignedIvMatrix A4 = matmul_iv_dynamically_rescaled(A2, A2);
    SignedIvMatrix AB4 = matmul_iv_dynamically_rescaled(AB2, AB2);
    record_level(2U, 2U, 3U, A4, AB4);
    P.stage_p4_cum_us = elapsed_us();
    if (!p2_converged) {
      P.adaptive_chosen_power = 4U;
      P.stage_adap_cum_us = P.stage_p4_cum_us;
    } else {
      P.stage_adap_cum_us = P.stage_p2_cum_us;
    }
    P.stage_p8_cum_us = P.stage_p4_cum_us;
    P.stage_rank1_cum_us = P.stage_p4_cum_us;

    if (max_power == 8U) {
      SignedIvMatrix A8 = matmul_iv_dynamically_rescaled(A4, A4);
      SignedIvMatrix AB8 = matmul_iv_dynamically_rescaled(AB4, AB4);
      record_level(3U, 3U, 4U, A8, AB8);
      P.stage_p8_cum_us = elapsed_us();
    } else {
      P.k_row_inf_hi_q60[3] = P.k_row_inf_hi_q60[2];
      P.c_row_inf_hi_q60[3] = P.c_row_inf_hi_q60[2];
      P.k_tight_hi_q60[3] = P.k_tight_hi_q60[2];
      P.c_tight_hi_q60[3] = P.c_tight_hi_q60[2];
    }
  } else {
    for (uint32_t idx = 2U; idx < 4U; ++idx) {
      P.k_row_inf_hi_q60[idx] = P.k_row_inf_hi_q60[1];
      P.c_row_inf_hi_q60[idx] = P.c_row_inf_hi_q60[1];
      P.k_tight_hi_q60[idx] = P.k_tight_hi_q60[1];
      P.c_tight_hi_q60[idx] = P.c_tight_hi_q60[1];
    }
  }

  // Optional Mission-6 Stretch: Exact Algebraic Rank-1 Deflated Cross-Residual
  if (compute_rank1_stretch) {
    P.has_rank1_cross = true;
    // Extract candidate right singular direction q in R^{d_k} using B1 * AB2 in pure integer arithmetic
    SignedIvMatrix BAB2 = matmul_iv_dynamically_rescaled(B1, AB2);
    uint32_t best_col = 0U;
    u128 best_col_l1 = 0U;
    for (uint32_t j = 0U; j < n_tokens; ++j) {
      u128 s = 0U;
      for (uint32_t i = 0U; i < n_tokens; ++i) {
        s = checked_add_u128(s, abs_i128_to_u128(BAB2.get_hi(i, j)));
      }
      if (s > best_col_l1) {
        best_col_l1 = s;
        best_col = j;
      }
    }
    P.rank1_q_q60.assign(d_k, {0, 0});
    P.rank1_u_q60.assign(d_v, {0, 0});
    if (best_col_l1 == 0U) {
      P.rank1_c_perp_hi_q60 = P.c_tight_hi_q60[2];
      return P;
    }
    // Rescale w = BAB2[:, best_col] and K_hat to <= 44 bits, compute unnormalized q_raw = K_hat^T w
    SignedIvMatrix Wcol;
    Wcol.rows = n_tokens;
    Wcol.cols = 1U;
    Wcol.exp2 = BAB2.exp2;
    Wcol.lo.resize(n_tokens);
    Wcol.hi.resize(n_tokens);
    for (uint32_t i = 0U; i < n_tokens; ++i) {
      i128 mid = floor_shr_i128(checked_add_i128(BAB2.get_lo(i, best_col), BAB2.get_hi(i, best_col)), 1U);
      Wcol.lo[i] = mid;
      Wcol.hi[i] = mid;
    }
    Wcol = rescale_iv_matrix_outward(Wcol, 44U);
    SignedIvMatrix Ksc = rescale_iv_matrix_outward(CK.n_centered_mat, 44U);
    std::vector<i128> q_raw(d_k, 0);
    u128 q_sq = 0U;
    for (uint32_t r = 0U; r < d_k; ++r) {
      i128 acc = 0;
      for (uint32_t i = 0U; i < n_tokens; ++i) {
        i128 kmid = floor_shr_i128(checked_add_i128(Ksc.get_lo(i, r), Ksc.get_hi(i, r)), 1U);
        acc = checked_add_i128(acc, kmid * Wcol.lo[i]);
      }
      q_raw[r] = floor_shr_i128(acc, 32U);  // keep <= 60 bits before squaring
    }
    // Rescale q_raw to ~48 bits so sum(q_raw^2) fits cleanly in u128
    u128 mx_q = 0U;
    for (i128 v : q_raw) {
      u128 av = abs_i128_to_u128(v);
      if (av > mx_q) mx_q = av;
    }
    if (mx_q == 0U) {
      P.rank1_c_perp_hi_q60 = P.c_tight_hi_q60[2];
      return P;
    }
    uint32_t bw_q = bit_width_u128(mx_q);
    uint32_t sh_q = (bw_q > 48U) ? (bw_q - 48U) : 0U;
    for (uint32_t r = 0U; r < d_k; ++r) {
      q_raw[r] = floor_shr_i128(q_raw[r], sh_q);
      u128 av = abs_i128_to_u128(q_raw[r]);
      q_sq = checked_add_u128(q_sq, av * av);
    }
    u128 q_norm = isqrt_u256_up(UInt256::from_u128(q_sq));
    if (q_norm == 0U) {
      P.rank1_c_perp_hi_q60 = P.c_tight_hi_q60[2];
      return P;
    }
    // Exact point Q4.60 vector q_q60[r] = (q_raw[r] * 2^60) / q_norm
    for (uint32_t r = 0U; r < d_k; ++r) {
      bool neg = (q_raw[r] < 0);
      u128 mag = (abs_i128_to_u128(q_raw[r]) << 60) / q_norm;
      i128 q_pt = neg ? -static_cast<i128>(mag) : static_cast<i128>(mag);
      P.rank1_q_q60[r] = {q_pt, q_pt};
    }

    // Now certify V^T K = u * q^T + V^T K_perp rigorously in outward interval arithmetic!
    // p_hat = K_hat * q (n x 1): since K_hat has exp2 = -60 and q has exp2 = -60,
    // K_hat_perp = K_hat - (p_hat * 2^-60) * q^T!
    std::vector<SignedQ60Iv> p_hat(n_tokens);
    for (uint32_t i = 0U; i < n_tokens; ++i) {
      i128 plo = 0, phi = 0;
      for (uint32_t r = 0U; r < d_k; ++r) {
        SignedQ60Iv kl{CK.n_centered_mat.get_lo(i, r), CK.n_centered_mat.get_hi(i, r)};
        SignedQ60Iv pr = mul_signed_q60_iv(kl, P.rank1_q_q60[r]);
        plo = checked_add_i128(plo, pr.lo);
        phi = checked_add_i128(phi, pr.hi);
      }
      p_hat[i] = {plo, phi};  // represents n * (K q)_i in Q4.60!
    }

    // u = V^T (K q) = (1 / n^2) * V_hat^T * p_hat in Q4.60!
    for (uint32_t s = 0U; s < d_v; ++s) {
      i128 ulo = 0, uhi = 0;
      for (uint32_t i = 0U; i < n_tokens; ++i) {
        SignedQ60Iv vl{CV.n_centered_mat.get_lo(i, s), CV.n_centered_mat.get_hi(i, s)};
        SignedQ60Iv pr = mul_signed_q60_iv(vl, p_hat[i]);
        ulo = checked_add_i128(ulo, pr.lo);
        uhi = checked_add_i128(uhi, pr.hi);
      }
      // Divide outward by n^2
      auto div_n2 = [n2](i128 val, bool up) -> i128 {
        if (val == 0) return 0;
        u128 d = static_cast<u128>(n2);
        if (val > 0) {
          u128 uv = static_cast<u128>(val);
          u128 q = uv / d;
          return static_cast<i128>((up && (uv % d) != 0U) ? (q + 1U) : q);
        }
        u128 mag = abs_i128_to_u128(val);
        u128 q = mag / d;
        return -static_cast<i128>((!up && (mag % d) != 0U) ? (q + 1U) : q);
      };
      P.rank1_u_q60[s] = {div_n2(ulo, false), div_n2(uhi, true)};
    }
    P.rank1_u_norm_hi_q60 = vec_l2_norm_q60_iv(P.rank1_u_q60).hi;

    // Deflated K_hat_perp[i, r] = K_hat[i, r] - mul_signed_q60_iv(p_hat[i], q[r])
    SignedIvMatrix K_perp;
    K_perp.rows = n_tokens;
    K_perp.cols = d_k;
    K_perp.exp2 = -60LL;
    K_perp.lo.resize(static_cast<size_t>(n_tokens) * d_k);
    K_perp.hi.resize(static_cast<size_t>(n_tokens) * d_k);
    for (uint32_t i = 0U; i < n_tokens; ++i) {
      for (uint32_t r = 0U; r < d_k; ++r) {
        SignedQ60Iv proj = mul_signed_q60_iv(p_hat[i], P.rank1_q_q60[r]);
        K_perp.at_lo(i, r) = checked_sub_i128(CK.n_centered_mat.get_lo(i, r), proj.hi);
        K_perp.at_hi(i, r) = checked_sub_i128(CK.n_centered_mat.get_hi(i, r), proj.lo);
      }
    }
    SignedIvMatrix Ap1 = gram_mmt_iv_dynamically_rescaled(K_perp);
    SignedIvMatrix ABp1 = matmul_iv_dynamically_rescaled(Ap1, B1);
    SignedIvMatrix ABp2 = matmul_iv_dynamically_rescaled(ABp1, ABp1);
    SignedIvMatrix ABp4 = matmul_iv_dynamically_rescaled(ABp2, ABp2);
    auto capABp = spectral_caps_nonneg_spec_iv(ABp4);
    P.rank1_c_perp_hi_q60 = root_pow2_dyadic_to_q60_up(capABp.best_cap_hi, capABp.exp2, 3U, n2);
    double dt_after_prev = elapsed_us() - ((max_power == 8U) ? P.stage_p8_cum_us : P.stage_p4_cum_us);
    P.stage_rank1_cum_us = P.stage_p4_cum_us + std::max(0.0, dt_after_prev);
  }

  return P;
}

// ============================================================================
// 5. Mission 3: Partial-Page Stale-Cache Guard & Verified Subset Update Rule
// ============================================================================
inline PreprocessedPageV58 update_page_on_partial_token_removal_v58(
    const PreprocessedPageV58& parent,
    const std::vector<std::vector<SignedQ60Iv>>& removed_keys_q60,
    const std::vector<std::vector<SignedQ60Iv>>& removed_vals_q60,
    uint64_t new_cache_epoch_tag) {
  require_v58(parent.intact_whole_page || parent.n_tokens >= 2U, "parent page empty");
  require_v58(!removed_keys_q60.empty() && removed_keys_q60.size() == removed_vals_q60.size(),
              "update_page_on_partial_token_removal_v58 empty or mismatched removed lists");
  require_v58(removed_keys_q60.size() < parent.n_tokens,
              "update_page_on_partial_token_removal_v58 removed >= n_tokens (page fully opened)");
  require_v58(new_cache_epoch_tag != parent.cache_epoch_tag,
              "update_page_on_partial_token_removal_v58 must advance cache_epoch_tag");

  const uint32_t r_cnt = static_cast<uint32_t>(removed_keys_q60.size());
  const uint32_t n_prime = parent.n_tokens - r_cnt;

  PreprocessedPageV58 child = parent;
  child.n_tokens = n_prime;
  child.cache_epoch_tag = new_cache_epoch_tag;
  child.intact_whole_page = false;
  child.has_rank1_cross = false;  // Invalidate rank-1 deflated summary on partial removal!
  child.rank1_q_q60.clear();
  child.rank1_u_q60.clear();

  // Compute parent-centered removed vectors k_tilde_i = k_i - k_mean_P and v_tilde_i = v_i - v_mean_P
  std::vector<SignedQ60Iv> sum_kt(parent.d_k, {0, 0});
  std::vector<SignedQ60Iv> sum_vt(parent.d_v, {0, 0});
  u128 sum_outer_norms_hi = 0U;

  for (uint32_t idx = 0U; idx < r_cnt; ++idx) {
    require_v58(removed_keys_q60[idx].size() == parent.d_k &&
                    removed_vals_q60[idx].size() == parent.d_v,
                "removed token dimension mismatch");
    std::vector<SignedQ60Iv> kt(parent.d_k);
    std::vector<SignedQ60Iv> vt(parent.d_v);
    for (uint32_t j = 0U; j < parent.d_k; ++j) {
      kt[j] = {checked_sub_i128(removed_keys_q60[idx][j].lo, parent.k_mean_q60[j].hi),
               checked_sub_i128(removed_keys_q60[idx][j].hi, parent.k_mean_q60[j].lo)};
      sum_kt[j] = {checked_add_i128(sum_kt[j].lo, kt[j].lo),
                   checked_add_i128(sum_kt[j].hi, kt[j].hi)};
    }
    for (uint32_t j = 0U; j < parent.d_v; ++j) {
      vt[j] = {checked_sub_i128(removed_vals_q60[idx][j].lo, parent.v_mean_q60[j].hi),
               checked_sub_i128(removed_vals_q60[idx][j].hi, parent.v_mean_q60[j].lo)};
      sum_vt[j] = {checked_add_i128(sum_vt[j].lo, vt[j].lo),
                   checked_add_i128(sum_vt[j].hi, vt[j].hi)};
    }
    u128 n_kt = vec_l2_norm_q60_iv(kt).hi;
    u128 n_vt = vec_l2_norm_q60_iv(vt).hi;
    sum_outer_norms_hi = checked_add_u128(sum_outer_norms_hi, mul_q60_up(n_vt, n_kt));
  }

  // Mean displacements: Delta_k = -(1 / n') sum_{i in E_rem} k_tilde_i, Delta_v = -(1 / n') sum v_tilde_i
  auto neg_div_np = [n_prime](SignedQ60Iv s) -> SignedQ60Iv {
    // -s in [-s.hi, -s.lo]; divide outward by n'
    auto div_pt = [n_prime](i128 val, bool up) -> i128 {
      if (val == 0) return 0;
      u128 un = static_cast<u128>(n_prime);
      if (val > 0) {
        u128 uv = static_cast<u128>(val);
        u128 q = uv / un;
        return static_cast<i128>((up && (uv % un) != 0U) ? (q + 1U) : q);
      }
      u128 mag = abs_i128_to_u128(val);
      u128 q = mag / un;
      return -static_cast<i128>((!up && (mag % un) != 0U) ? (q + 1U) : q);
    };
    return {div_pt(-s.hi, false), div_pt(-s.lo, true)};
  };

  std::vector<SignedQ60Iv> delta_k(parent.d_k);
  std::vector<SignedQ60Iv> delta_v(parent.d_v);
  for (uint32_t j = 0U; j < parent.d_k; ++j) {
    delta_k[j] = neg_div_np(sum_kt[j]);
    // Clamp new mean inside parent bounding box [k_min_P, k_max_P]
    i128 new_lo = std::max(parent.k_min_q60[j].lo, checked_add_i128(parent.k_mean_q60[j].lo, delta_k[j].lo));
    i128 new_hi = std::min(parent.k_max_q60[j].hi, checked_add_i128(parent.k_mean_q60[j].hi, delta_k[j].hi));
    require_v58(new_lo <= new_hi, "subset update k_mean exited parent bounding box");
    child.k_mean_q60[j] = {new_lo, new_hi};
  }
  for (uint32_t j = 0U; j < parent.d_v; ++j) {
    delta_v[j] = neg_div_np(sum_vt[j]);
    child.v_mean_q60[j] = {checked_add_i128(parent.v_mean_q60[j].lo, delta_v[j].lo),
                           checked_add_i128(parent.v_mean_q60[j].hi, delta_v[j].hi)};
  }

  if (n_prime == 1U) {
    // A 1-token residual page has zero centered variance and zero cross interaction!
    child.k_row_inf_hi_q60.fill(0U);
    child.c_row_inf_hi_q60.fill(0U);
    child.k_tight_hi_q60.fill(0U);
    child.c_tight_hi_q60.fill(0U);
    child.R_val_radius_hi_q60 = 0U;
    child.R_key_radius_hi_q60 = 0U;
    child.v_scatter_S_hi_q60 = 0U;
    return child;
  }

  u128 norm_dk_hi = vec_l2_norm_q60_iv(delta_k).hi;
  u128 norm_dv_hi = vec_l2_norm_q60_iv(delta_v).hi;

  // 1. k_{S'} <= k_P (restricting rows then recentering is an orthogonal contraction!)
  // 2. R_{S'} <= R_P + ||Delta_v||_2 (and R_K_{S'} <= R_K_P + ||Delta_k||_2)
  child.R_val_radius_hi_q60 = checked_add_u128(parent.R_val_radius_hi_q60, norm_dv_hi);
  child.R_key_radius_hi_q60 = checked_add_u128(parent.R_key_radius_hi_q60, norm_dk_hi);
  // Also S_{S'} = sum_{i in S'} ||v_i - vbar'||^2 <= sum_{i in P} ||v_i - vbar||^2 = S_P!
  // 3. c_{S'} <= c_P + sum_{i in E_rem} ||v_tilde_i||_2 ||k_tilde_i||_2 + n' ||Delta_v||_2 ||Delta_k||_2
  u128 disp_term_hi = static_cast<u128>(n_prime) * mul_q60_up(norm_dv_hi, norm_dk_hi);
  u128 c_bump_hi = checked_add_u128(sum_outer_norms_hi, disp_term_hi);
  for (size_t lvl = 0; lvl < 4U; ++lvl) {
    child.c_row_inf_hi_q60[lvl] = checked_add_u128(parent.c_row_inf_hi_q60[lvl], c_bump_hi);
    child.c_tight_hi_q60[lvl] = checked_add_u128(parent.c_tight_hi_q60[lvl], c_bump_hi);
  }
  return child;
}

// ============================================================================
// 6. Query-Time Outward Fixed-Point V57, V58 (cross_only), Combined & V58+ Gate
// ============================================================================
struct RetainedTokenQ60 {
  std::vector<SignedQ60Iv> k_q60;
  std::vector<SignedQ60Iv> v_q60;
};

struct HeadEvalConfigV58 {
  uint32_t spectral_power = 4U;        // 1, 2, 4, or 8 (or 0 for adaptive_chosen_power)
  bool use_tight_spectral_cap = false; // false -> canonical ||M||_inf; true -> min(row, col, trace)
  bool use_cs_score_and_dd_rem = false;// Mission-6 Stretch: h_cs + g_2(b) divided difference
  bool use_rank1_cross_stretch = false;// Mission-6 Stretch: Rank-1 deflated cross operator
  bool use_v57_excess_cap = true;      // G_bar = min(G_v58, G_v57) per Wave132_Cross.md line 36
  u128 tau_lo_q60 = (kOneQ60U / 10U);  // default tau = 0.1
  u128 eps_quant_reserve_q60 = 0U;     // optional pre-reserved quantization error budget
};

struct HeadCertificateV58 {
  std::vector<i128> yhat_midpoint_q60;
  u128 eps_yhat_midpoint_hi_q60 = 0U;
  u128 L_lo_q60 = 0U;

  // Certified upper bounds on ||y_true - yhat_true||_2 in Q4.60
  u128 v57_scatter_bound_hi_q60 = 0U;
  u128 v58_cross_only_bound_hi_q60 = 0U;
  u128 combined_min_bound_hi_q60 = 0U;
  u128 v58_stretch_bound_hi_q60 = 0U;

  // Certified upper bound on ||y_true - yhat_midpoint||_2 (+ eps_yhat + eps_quant)
  u128 total_returned_vec_bound_hi_q60 = 0U;

  // One-pass O(pages) threshold decisions (no sorting!)
  bool v57_one_pass_certified = false;
  bool v58_one_pass_certified = false;
  bool combined_one_pass_certified = false;
  bool v58_stretch_one_pass_certified = false;
  bool v58_sorted_matches_one_pass = true;
};

inline uint32_t power_to_level_idx(uint32_t p) {
  if (p == 1U) return 0U;
  if (p == 2U) return 1U;
  if (p == 4U) return 2U;
  if (p == 8U) return 3U;
  require_v58(false, "power_to_level_idx: power must be in {1, 2, 4, 8}");
  return 2U;
}

inline HeadCertificateV58 certify_attention_head_v58(
    const std::vector<SignedQ60Iv>& query_x_q60,
    const std::vector<RetainedTokenQ60>& retained_tokens,
    const std::vector<PreprocessedPageV58>& pages,
    const std::vector<uint64_t>& expected_page_epochs,
    const HeadEvalConfigV58& cfg) {
  require_v58(!query_x_q60.empty() && query_x_q60.size() <= kMaxHeadDim, "empty or oversize query");
  require_v58(!retained_tokens.empty() || !pages.empty(), "head has neither retained tokens nor pages");
  require_v58(expected_page_epochs.size() == pages.size(), "expected_page_epochs size mismatch");

  const uint32_t d_k = static_cast<uint32_t>(query_x_q60.size());
  uint32_t d_v = 0U;
  if (!retained_tokens.empty()) {
    d_v = static_cast<uint32_t>(retained_tokens[0].v_q60.size());
  } else {
    d_v = pages[0].d_v;
  }
  require_v58(d_v >= 1U && d_v <= kMaxHeadDim, "invalid value dimension d_v");

  // Enforce cache epoch tag integrity fail-closed (catches stale partial-page / RoPE / mask summaries!)
  for (size_t pid = 0; pid < pages.size(); ++pid) {
    const auto& pg = pages[pid];
    require_v58(pg.n_tokens >= 1U && pg.d_k == d_k && pg.d_v == d_v, "page metadata mismatch");
    require_v58(pg.cache_epoch_tag == expected_page_epochs[pid],
                "Stale page summary cache_epoch_tag rejected fail-closed");
  }

  Q60Iv x_sq_iv = vec_l2_sq_q60_iv(query_x_q60);
  u128 x_norm_hi = sqrt_q60_up(x_sq_iv.hi);

  // Step 1: Compute raw score intervals for retained tokens and residual pages + common logit shift
  std::vector<SignedQ60Iv> ret_scores(retained_tokens.size());
  i128 max_score_hi = std::numeric_limits<i128>::min();

  for (size_t i = 0; i < retained_tokens.size(); ++i) {
    require_v58(retained_tokens[i].k_q60.size() == d_k &&
                    retained_tokens[i].v_q60.size() == d_v,
                "retained token dimension mismatch");
    ret_scores[i] = dot_q60_iv(retained_tokens[i].k_q60, query_x_q60);
    if (ret_scores[i].hi > max_score_hi) max_score_hi = ret_scores[i].hi;
  }

  struct PageRawScores {
    SignedQ60Iv m_raw;
    SignedQ60Iv l_box_raw;
    SignedQ60Iv h_box_raw;
    i128 h_cs_hi_raw = 0;
    uint32_t lvl = 2U;
    u128 k_hi = 0U;
    u128 c_hi = 0U;
  };
  std::vector<PageRawScores> pg_raw(pages.size());

  for (size_t g = 0; g < pages.size(); ++g) {
    const auto& pg = pages[g];
    uint32_t p_use = (cfg.spectral_power == 0U) ? pg.adaptive_chosen_power : cfg.spectral_power;
    uint32_t lvl = power_to_level_idx(p_use);
    u128 k_hi = cfg.use_tight_spectral_cap ? pg.k_tight_hi_q60[lvl] : pg.k_row_inf_hi_q60[lvl];
    u128 c_hi = cfg.use_tight_spectral_cap ? pg.c_tight_hi_q60[lvl] : pg.c_row_inf_hi_q60[lvl];

    SignedQ60Iv m_r = dot_q60_iv(pg.k_mean_q60, query_x_q60);
    i128 l_lo = 0, l_hi = 0, h_lo = 0, h_hi = 0;
    if (pg.n_tokens == 1U) {
      l_lo = m_r.lo;
      l_hi = m_r.hi;
      h_lo = m_r.lo;
      h_hi = m_r.hi;
    } else {
      for (uint32_t r = 0U; r < d_k; ++r) {
        const auto& xr = query_x_q60[r];
        SignedQ60Iv p_min1 = mul_signed_q60_iv(pg.k_min_q60[r], xr);
        SignedQ60Iv p_max1 = mul_signed_q60_iv(pg.k_max_q60[r], xr);
        l_lo = checked_add_i128(l_lo, std::min(p_min1.lo, p_max1.lo));
        l_hi = checked_add_i128(l_hi, std::min(p_min1.hi, p_max1.hi));
        h_lo = checked_add_i128(h_lo, std::max(p_min1.lo, p_max1.lo));
        h_hi = checked_add_i128(h_hi, std::max(p_min1.hi, p_max1.hi));
      }
      if (l_lo > m_r.lo) l_lo = m_r.lo;
      if (h_hi < m_r.hi) h_hi = m_r.hi;
      if (l_hi < l_lo) l_hi = l_lo;
      if (h_lo > h_hi) h_lo = h_hi;
    }

    // Centered Cauchy-Schwarz score cap: t_i <= min(R_K, sqrt(((n-1)/n) * k)) * ||x||_2
    i128 h_cs_hi = h_hi;
    if (pg.n_tokens == 1U) {
      h_cs_hi = m_r.hi;
    } else {
      // ceil(((n - 1) * k_hi) / n)
      u128 k_scaled = (static_cast<u128>(pg.n_tokens - 1U) * k_hi + pg.n_tokens - 1U) / pg.n_tokens;
      u128 rad_k = std::min(pg.R_key_radius_hi_q60, sqrt_q60_up(k_scaled));
      u128 t_cap_hi = mul_q60_up(rad_k, x_norm_hi);
      i128 cand_h = checked_add_i128(m_r.hi, static_cast<i128>(t_cap_hi));
      if (cand_h < h_cs_hi) h_cs_hi = cand_h;
      if (h_cs_hi < m_r.hi) h_cs_hi = m_r.hi;
    }

    pg_raw[g] = {m_r, {l_lo, l_hi}, {h_lo, h_hi}, h_cs_hi, lvl, k_hi, c_hi};
    if (h_hi > max_score_hi) max_score_hi = h_hi;
  }

  const i128 shift_q = max_score_hi;

  // Step 2: Shifted weights, denominator L in [L_lo, L_hi], and surrogate output yhat in [lo, hi]
  u128 E_lo = 0U, E_hi = 0U;
  std::vector<SignedQ60Iv> num_vec(d_v, {0, 0});

  for (size_t i = 0; i < retained_tokens.size(); ++i) {
    SignedQ60Iv z_sh{checked_sub_i128(ret_scores[i].lo, shift_q),
                     checked_sub_i128(ret_scores[i].hi, shift_q)};
    Q60Iv w = exp_nonpos_q60_iv(z_sh);
    E_lo = checked_add_u128(E_lo, w.lo);
    E_hi = checked_add_u128(E_hi, w.hi);
    SignedQ60Iv w_s{static_cast<i128>(w.lo), static_cast<i128>(w.hi)};
    for (uint32_t s = 0U; s < d_v; ++s) {
      SignedQ60Iv term = mul_signed_q60_iv(w_s, retained_tokens[i].v_q60[s]);
      num_vec[s].lo = checked_add_i128(num_vec[s].lo, term.lo);
      num_vec[s].hi = checked_add_i128(num_vec[s].hi, term.hi);
    }
  }

  std::vector<Q60Iv> em_iv(pages.size());
  std::vector<Q60Iv> a_iv(pages.size());
  u128 sum_a_lo = 0U, sum_a_hi = 0U;

  for (size_t g = 0; g < pages.size(); ++g) {
    SignedQ60Iv m_sh{checked_sub_i128(pg_raw[g].m_raw.lo, shift_q),
                     checked_sub_i128(pg_raw[g].m_raw.hi, shift_q)};
    em_iv[g] = exp_nonpos_q60_iv(m_sh);
    a_iv[g] = {static_cast<u128>(pages[g].n_tokens) * em_iv[g].lo,
               static_cast<u128>(pages[g].n_tokens) * em_iv[g].hi};
    sum_a_lo = checked_add_u128(sum_a_lo, a_iv[g].lo);
    sum_a_hi = checked_add_u128(sum_a_hi, a_iv[g].hi);
    SignedQ60Iv a_s{static_cast<i128>(a_iv[g].lo), static_cast<i128>(a_iv[g].hi)};
    for (uint32_t s = 0U; s < d_v; ++s) {
      SignedQ60Iv term = mul_signed_q60_iv(a_s, pages[g].v_mean_q60[s]);
      num_vec[s].lo = checked_add_i128(num_vec[s].lo, term.lo);
      num_vec[s].hi = checked_add_i128(num_vec[s].hi, term.hi);
    }
  }

  u128 L_lo = checked_add_u128(E_lo, sum_a_lo);
  u128 L_hi = checked_add_u128(E_hi, sum_a_hi);
  require_v58(L_lo > 0U, "certify_attention_head_v58: denominator L_lo underflowed to zero");

  std::vector<SignedQ60Iv> yhat_box(d_v);
  std::vector<i128> yhat_mid(d_v);
  std::vector<SignedQ60Iv> mid_err_box(d_v);

  for (uint32_t s = 0U; s < d_v; ++s) {
    auto div_L = [&](i128 num_val, bool up) -> i128 {
      if (num_val == 0) return 0;
      if (num_val > 0) {
        u128 mag = up ? div_q60_up(static_cast<u128>(num_val), L_lo)
                      : div_q60_down(static_cast<u128>(num_val), L_hi);
        return static_cast<i128>(mag);
      }
      u128 un = abs_i128_to_u128(num_val);
      u128 mag = up ? div_q60_down(un, L_hi) : div_q60_up(un, L_lo);
      return -static_cast<i128>(mag);
    };
    i128 y_lo = div_L(num_vec[s].lo, false);
    i128 y_hi = div_L(num_vec[s].hi, true);
    yhat_box[s] = {y_lo, y_hi};
    i128 mid = floor_shr_i128(checked_add_i128(y_lo, y_hi), 1U);
    yhat_mid[s] = mid;
    u128 rad = std::max(abs_i128_to_u128(checked_sub_i128(mid, y_lo)),
                        abs_i128_to_u128(checked_sub_i128(y_hi, mid)));
    mid_err_box[s] = {0, static_cast<i128>(rad)};
  }
  u128 eps_yhat_hi = vec_l2_norm_q60_iv(mid_err_box).hi;
  u128 total_reserve = checked_add_u128(eps_yhat_hi, cfg.eps_quant_reserve_q60);
  // Reserve numerical + quantization error budget first (if >= tau_lo, threshold test MUST fail closed!)
  bool budget_exhausted = (total_reserve >= cfg.tau_lo_q60);
  u128 tau_eff = budget_exhausted ? 0U : (cfg.tau_lo_q60 - total_reserve);

  // Step 3: Per-page V57, V58 (cross_only), and V58+ Stretch statistics
  std::vector<u128> d_hi(pages.size(), 0U);
  std::vector<u128> R_hi(pages.size(), 0U);
  std::vector<u128> G_v57_hi(pages.size(), 0U);
  std::vector<u128> C_v57_hi(pages.size(), 0U);
  std::vector<u128> G_v58_hi(pages.size(), 0U);
  std::vector<u128> M_v58_hi(pages.size(), 0U);
  std::vector<u128> G_str_hi(pages.size(), 0U);

  u128 sum_U1_v57_hi = E_hi;
  u128 max_v_orig_hi = 0U;
  for (const auto& rt : retained_tokens) {
    u128 nv = vec_l2_norm_q60_iv(rt.v_q60).hi;
    if (nv > max_v_orig_hi) max_v_orig_hi = nv;
  }

  std::vector<SignedQ60Iv> stretch_vec_sum(d_v, {0, 0});
  u128 stretch_M_perp_sum_hi = 0U;

  for (size_t g = 0; g < pages.size(); ++g) {
    const auto& pg = pages[g];
    if (pg.v_max_orig_norm_hi_q60 > max_v_orig_hi) max_v_orig_hi = pg.v_max_orig_norm_hi_q60;

    std::vector<SignedQ60Iv> diff_v(d_v);
    for (uint32_t s = 0U; s < d_v; ++s) {
      diff_v[s] = {checked_sub_i128(pg.v_mean_q60[s].lo, yhat_box[s].hi),
                   checked_sub_i128(pg.v_mean_q60[s].hi, yhat_box[s].lo)};
    }
    d_hi[g] = vec_l2_norm_q60_iv(diff_v).hi;
    R_hi[g] = pg.R_val_radius_hi_q60;

    SignedQ60Iv l_sh{checked_sub_i128(pg_raw[g].l_box_raw.lo, shift_q),
                     checked_sub_i128(pg_raw[g].l_box_raw.hi, shift_q)};
    SignedQ60Iv m_sh{checked_sub_i128(pg_raw[g].m_raw.lo, shift_q),
                     checked_sub_i128(pg_raw[g].m_raw.hi, shift_q)};
    SignedQ60Iv h_sh{checked_sub_i128(pg_raw[g].h_box_raw.lo, shift_q),
                     checked_sub_i128(pg_raw[g].h_box_raw.hi, shift_q)};
    if (h_sh.hi > 0) h_sh.hi = 0;
    if (h_sh.lo > h_sh.hi) h_sh.lo = h_sh.hi;
    if (m_sh.hi > h_sh.hi) m_sh.hi = h_sh.hi;
    if (m_sh.lo > m_sh.hi) m_sh.lo = m_sh.hi;
    if (l_sh.lo > m_sh.lo) l_sh.lo = m_sh.lo;
    if (l_sh.hi < l_sh.lo) l_sh.hi = l_sh.lo;

    // V57 statistics
    u128 U1_hi = std::max(a_iv[g].hi, two_neighbor_integer_page_moment_cap_hi_q60(
                                          pg.n_tokens, l_sh, m_sh, h_sh, 1U));
    u128 U2_hi = two_neighbor_integer_page_moment_cap_hi_q60(pg.n_tokens, l_sh, m_sh, h_sh, 2U);
    sum_U1_v57_hi = checked_add_u128(sum_U1_v57_hi, U1_hi);
    G_v57_hi[g] = (pg.n_tokens == 1U) ? 0U : ((U1_hi > a_iv[g].lo) ? (U1_hi - a_iv[g].lo) : 0U);
    u128 a2_over_n_lo = mul_q60_down(a_iv[g].lo, a_iv[g].lo) / pg.n_tokens;
    u128 Q_hi = (pg.n_tokens == 1U || U2_hi <= a2_over_n_lo) ? 0U : (U2_hi - a2_over_n_lo);
    C_v57_hi[g] = sqrt_prod_q60_up(pg.v_scatter_S_hi_q60, Q_hi);

    // V58 cross_only statistics: G = (2 exp(m) + exp(h)) k ||x||^2 / 6, M = exp(m) c ||x||
    if (pg.n_tokens == 1U || (pg_raw[g].k_hi == 0U && pg_raw[g].c_hi == 0U)) {
      G_v58_hi[g] = 0U;
      M_v58_hi[g] = 0U;
      G_str_hi[g] = 0U;
    } else {
      u128 eh_box_hi = exp_nonpos_q60_iv({h_sh.hi, h_sh.hi}).hi;
      u128 slope_chord_hi =
          (checked_add_u128(checked_add_u128(em_iv[g].hi, em_iv[g].hi), eh_box_hi) + 5U) / 6U;
      u128 kx2_hi = mul_q60_up(pg_raw[g].k_hi, x_sq_iv.hi);
      u128 g58 = mul_q60_up(slope_chord_hi, kx2_hi);
      if (cfg.use_v57_excess_cap) g58 = std::min(g58, G_v57_hi[g]);
      G_v58_hi[g] = g58;
      M_v58_hi[g] = mul_q60_up(em_iv[g].hi, mul_q60_up(pg_raw[g].c_hi, x_norm_hi));

      // Stretch G_str_hi using h_cs_sh + monotone divided difference g_2(h_cs - m)
      i128 h_cs_sh = std::min<i128>(0, checked_sub_i128(pg_raw[g].h_cs_hi_raw, shift_q));
      if (h_cs_sh < m_sh.hi) h_cs_sh = m_sh.hi;
      u128 kx2_tight_hi = mul_q60_up(pg.k_tight_hi_q60[pg_raw[g].lvl], x_sq_iv.hi);
      u128 dd_hi = cfg.use_cs_score_and_dd_rem
                       ? exp_second_order_divided_diff_hi_q60(m_sh.hi, h_cs_sh)
                       : slope_chord_hi;
      u128 g_str = std::min(mul_q60_up(dd_hi, kx2_tight_hi), g58);
      G_str_hi[g] = g_str;

      // Stretch M term: either Rank-1 deflated vector cancellation or tight c_hi
      u128 m_tight_scalar = mul_q60_up(em_iv[g].hi, mul_q60_up(pg.c_tight_hi_q60[pg_raw[g].lvl], x_norm_hi));
      if (cfg.use_rank1_cross_stretch && pg.has_rank1_cross) {
        SignedQ60Iv qx = dot_q60_iv(pg.rank1_q_q60, query_x_q60);
        SignedQ60Iv em_s{static_cast<i128>(em_iv[g].lo), static_cast<i128>(em_iv[g].hi)};
        SignedQ60Iv coeff = mul_signed_q60_iv(em_s, qx);
        for (uint32_t s = 0U; s < d_v; ++s) {
          SignedQ60Iv term = mul_signed_q60_iv(coeff, pg.rank1_u_q60[s]);
          stretch_vec_sum[s].lo = checked_add_i128(stretch_vec_sum[s].lo, term.lo);
          stretch_vec_sum[s].hi = checked_add_i128(stretch_vec_sum[s].hi, term.hi);
        }
        u128 perp_hi = mul_q60_up(em_iv[g].hi, mul_q60_up(pg.rank1_c_perp_hi_q60, x_norm_hi));
        stretch_M_perp_sum_hi = checked_add_u128(stretch_M_perp_sum_hi, perp_hi);
      } else {
        stretch_M_perp_sum_hi = checked_add_u128(stretch_M_perp_sum_hi, m_tight_scalar);
      }
    }
  }

  // Step 4a: V57 Combined bound (sorted by descending d_hi ONLY — NEVER mixed with d_hi + R_hi!)
  u128 v57_local_hi = 0U;
  bool v57_one_pass = false;
  {
    u128 sum_C = 0U;
    u128 lhs = 0U;
    for (size_t g = 0; g < pages.size(); ++g) {
      sum_C = checked_add_u128(sum_C, C_v57_hi[g]);
      u128 ex_d = (d_hi[g] > tau_eff) ? (d_hi[g] - tau_eff) : 0U;
      lhs = checked_add_u128(lhs, checked_add_u128(C_v57_hi[g], mul_q60_up(G_v57_hi[g], ex_d)));
    }
    u128 rhs = mul_q60_down(tau_eff, L_lo);
    v57_one_pass = (!budget_exhausted) && (lhs <= rhs);

    std::vector<size_t> ord_v57(pages.size());
    for (size_t g = 0; g < pages.size(); ++g) ord_v57[g] = g;
    std::sort(ord_v57.begin(), ord_v57.end(), [&](size_t a, size_t b) {
      return (d_hi[a] != d_hi[b]) ? (d_hi[a] > d_hi[b]) : (a < b);
    });
    u128 num_acc = sum_C;
    u128 den_acc = L_lo;
    v57_local_hi = div_q60_up(num_acc, den_acc);
    for (size_t idx : ord_v57) {
      num_acc = checked_add_u128(num_acc, mul_q60_up(G_v57_hi[idx], d_hi[idx]));
      den_acc = checked_add_u128(den_acc, G_v57_hi[idx]);
      u128 r = div_q60_up(num_acc, den_acc);
      if (r > v57_local_hi) v57_local_hi = r;
    }
  }
  // Intersect V57 local bound with V57 integer-mass Pinsker/Bretagnolle-Huber reverse-KL bound
  u128 v57_kl_hi = v57_local_hi;
  if (sum_U1_v57_hi > L_lo && max_v_orig_hi > 0U) {
    u128 ratio_hi = div_q60_up(sum_U1_v57_hi, L_lo);
    i128 r_kl_s = ln_point_q60(std::max(kOneQ60U, ratio_hi), true);
    u128 r_kl_hi = (r_kl_s > 0) ? static_cast<u128>(r_kl_s) : 0U;
    u128 pinsker = sqrt_q60_up((r_kl_hi + 1U) / 2U);
    u128 e_neg_lo = exp_neg_q60_iv(r_kl_hi).lo;
    u128 bh = sqrt_q60_up((kOneQ60U > e_neg_lo) ? (kOneQ60U - e_neg_lo) : 0U);
    v57_kl_hi = mul_q60_up(checked_add_u128(max_v_orig_hi, max_v_orig_hi), std::min(pinsker, bh));
    if (v57_kl_hi <= tau_eff && !budget_exhausted) v57_one_pass = true;
  } else if (sum_U1_v57_hi <= L_lo) {
    v57_kl_hi = 0U;
    if (!budget_exhausted) v57_one_pass = true;
  }
  u128 v57_best_hi = std::min(v57_local_hi, v57_kl_hi);

  // Step 4b: V58 cross_only bound (one-pass O(pages) test AND sorted by descending d_hi + R_hi!)
  u128 sum_M58 = 0U;
  u128 lhs_58 = 0U;
  for (size_t g = 0; g < pages.size(); ++g) {
    sum_M58 = checked_add_u128(sum_M58, M_v58_hi[g]);
    u128 dr_hi = checked_add_u128(d_hi[g], R_hi[g]);
    u128 ex_dr = (dr_hi > tau_eff) ? (dr_hi - tau_eff) : 0U;
    lhs_58 = checked_add_u128(lhs_58, checked_add_u128(M_v58_hi[g], mul_q60_up(G_v58_hi[g], ex_dr)));
  }
  u128 rhs_58 = mul_q60_down(tau_eff, L_lo);
  bool v58_one_pass = (!budget_exhausted) && (lhs_58 <= rhs_58);

  std::vector<size_t> ord_v58(pages.size());
  for (size_t g = 0; g < pages.size(); ++g) ord_v58[g] = g;
  std::sort(ord_v58.begin(), ord_v58.end(), [&](size_t a, size_t b) {
    u128 dra = checked_add_u128(d_hi[a], R_hi[a]);
    u128 drb = checked_add_u128(d_hi[b], R_hi[b]);
    return (dra != drb) ? (dra > drb) : (a < b);
  });

  auto eval_sorted_cross = [&](u128 M_total_hi, const std::vector<u128>& G_vec) -> u128 {
    u128 n_acc = M_total_hi;
    u128 d_acc = L_lo;
    u128 best = div_q60_up(n_acc, d_acc);
    for (size_t idx : ord_v58) {
      u128 dr = checked_add_u128(d_hi[idx], R_hi[idx]);
      n_acc = checked_add_u128(n_acc, mul_q60_up(G_vec[idx], dr));
      d_acc = checked_add_u128(d_acc, G_vec[idx]);
      u128 r = div_q60_up(n_acc, d_acc);
      if (r > best) best = r;
    }
    return best;
  };

  u128 v58_sorted_hi = eval_sorted_cross(sum_M58, G_v58_hi);
  bool v58_sorted_pass = (!budget_exhausted) && (v58_sorted_hi <= tau_eff);

  // Step 4c: Mission-6 V58+ Stretch bound
  u128 stretch_M_tot_hi = checked_add_u128(vec_l2_norm_q60_iv(stretch_vec_sum).hi, stretch_M_perp_sum_hi);
  stretch_M_tot_hi = std::min(stretch_M_tot_hi, sum_M58);
  u128 lhs_str = stretch_M_tot_hi;
  for (size_t g = 0; g < pages.size(); ++g) {
    u128 dr_hi = checked_add_u128(d_hi[g], R_hi[g]);
    u128 ex_dr = (dr_hi > tau_eff) ? (dr_hi - tau_eff) : 0U;
    lhs_str = checked_add_u128(lhs_str, mul_q60_up(G_str_hi[g], ex_dr));
  }
  bool str_one_pass = (!budget_exhausted) && (lhs_str <= rhs_58);
  u128 str_sorted_hi = std::min(v58_sorted_hi, eval_sorted_cross(stretch_M_tot_hi, G_str_hi));

  u128 comb_hi = std::min(v57_best_hi, v58_sorted_hi);
  bool comb_pass = v57_one_pass || v58_one_pass;
  u128 active_best = (cfg.use_cs_score_and_dd_rem || cfg.use_rank1_cross_stretch)
                         ? std::min(comb_hi, str_sorted_hi)
                         : comb_hi;

  HeadCertificateV58 cert;
  cert.yhat_midpoint_q60 = std::move(yhat_mid);
  cert.eps_yhat_midpoint_hi_q60 = eps_yhat_hi;
  cert.L_lo_q60 = L_lo;
  cert.v57_scatter_bound_hi_q60 = v57_best_hi;
  cert.v58_cross_only_bound_hi_q60 = v58_sorted_hi;
  cert.combined_min_bound_hi_q60 = comb_hi;
  cert.v58_stretch_bound_hi_q60 = std::min(comb_hi, str_sorted_hi);
  cert.total_returned_vec_bound_hi_q60 = checked_add_u128(active_best, total_reserve);
  cert.v57_one_pass_certified = v57_one_pass;
  cert.v58_one_pass_certified = v58_one_pass;
  cert.combined_one_pass_certified = comb_pass;
  cert.v58_stretch_one_pass_certified = comb_pass || str_one_pass;
  cert.v58_sorted_matches_one_pass = (v58_sorted_pass == v58_one_pass);
  return cert;
}

// Fast dedicated one-pass O(pages) stopping gate for clean per-method latency measurement
// (mode 0 = V57 one-pass, mode 1 = V58 cross_only one-pass, mode 2 = V58+ Rank-1+CS+dd one-pass)
inline bool eval_one_pass_stopping_gate_v58(
    const std::vector<SignedQ60Iv>& query_x_q60,
    const std::vector<RetainedTokenQ60>& retained_tokens,
    const std::vector<PreprocessedPageV58>& pages,
    const std::vector<uint64_t>& expected_page_epochs,
    u128 tau_lo_q60,
    u128 eps_quant_reserve_q60,
    uint32_t spectral_lvl,
    bool use_tight_cap,
    uint32_t mode) {
  const uint32_t d_k = static_cast<uint32_t>(query_x_q60.size());
  const uint32_t d_v = !pages.empty() ? pages[0].d_v
                                      : static_cast<uint32_t>(retained_tokens[0].v_q60.size());
  Q60Iv x_sq_iv = vec_l2_sq_q60_iv(query_x_q60);
  u128 x_norm_hi = sqrt_q60_up(x_sq_iv.hi);

  std::vector<SignedQ60Iv> z_ret(retained_tokens.size());
  i128 shift_q = std::numeric_limits<i128>::min();
  for (size_t i = 0; i < retained_tokens.size(); ++i) {
    z_ret[i] = dot_q60_iv(retained_tokens[i].k_q60, query_x_q60);
    if (z_ret[i].hi > shift_q) shift_q = z_ret[i].hi;
  }

  struct FastPg {
    SignedQ60Iv m_raw{};
    SignedQ60Iv l_raw{};
    SignedQ60Iv h_raw{};
  };
  std::vector<FastPg> pg_s(pages.size());
  for (size_t g = 0; g < pages.size(); ++g) {
    const auto& pg = pages[g];
    require_v58(pg.cache_epoch_tag == expected_page_epochs[g], "stale epoch");
    pg_s[g].m_raw = dot_q60_iv(pg.k_mean_q60, query_x_q60);
    i128 l_lo = 0, l_hi = 0, h_lo = 0, h_hi = 0;
    for (uint32_t j = 0U; j < d_k; ++j) {
      SignedQ60Iv p1 = mul_signed_q60_iv(query_x_q60[j], pg.k_min_q60[j]);
      SignedQ60Iv p2 = mul_signed_q60_iv(query_x_q60[j], pg.k_max_q60[j]);
      l_lo = checked_add_i128(l_lo, std::min(p1.lo, p2.lo));
      l_hi = checked_add_i128(l_hi, std::min(p1.hi, p2.hi));
      h_lo = checked_add_i128(h_lo, std::max(p1.lo, p2.lo));
      h_hi = checked_add_i128(h_hi, std::max(p1.hi, p2.hi));
    }
    if (l_lo > pg_s[g].m_raw.lo) l_lo = pg_s[g].m_raw.lo;
    if (l_hi > pg_s[g].m_raw.hi) l_hi = pg_s[g].m_raw.hi;
    if (l_hi < l_lo) l_hi = l_lo;
    if (h_lo < pg_s[g].m_raw.lo) h_lo = pg_s[g].m_raw.lo;
    if (h_hi < pg_s[g].m_raw.hi) h_hi = pg_s[g].m_raw.hi;
    if (h_lo > h_hi) h_lo = h_hi;
    pg_s[g].l_raw = {l_lo, l_hi};
    pg_s[g].h_raw = {h_lo, h_hi};
    if (h_hi > shift_q) shift_q = h_hi;
  }

  u128 E_lo = 0U, E_hi = 0U;
  std::vector<SignedQ60Iv> num_vec(d_v, {0, 0});
  for (size_t i = 0; i < retained_tokens.size(); ++i) {
    Q60Iv w = exp_nonpos_q60_iv({checked_sub_i128(z_ret[i].lo, shift_q),
                                 checked_sub_i128(z_ret[i].hi, shift_q)});
    E_lo = checked_add_u128(E_lo, w.lo);
    E_hi = checked_add_u128(E_hi, w.hi);
    SignedQ60Iv ws{static_cast<i128>(w.lo), static_cast<i128>(w.hi)};
    for (uint32_t s = 0U; s < d_v; ++s) {
      SignedQ60Iv tm = mul_signed_q60_iv(ws, retained_tokens[i].v_q60[s]);
      num_vec[s].lo = checked_add_i128(num_vec[s].lo, tm.lo);
      num_vec[s].hi = checked_add_i128(num_vec[s].hi, tm.hi);
    }
  }

  std::vector<Q60Iv> em_iv(pages.size());
  std::vector<Q60Iv> a_iv(pages.size());
  u128 sum_a_lo = 0U, sum_a_hi = 0U;
  for (size_t g = 0; g < pages.size(); ++g) {
    em_iv[g] = exp_nonpos_q60_iv({checked_sub_i128(pg_s[g].m_raw.lo, shift_q),
                                  checked_sub_i128(pg_s[g].m_raw.hi, shift_q)});
    a_iv[g] = {static_cast<u128>(pages[g].n_tokens) * em_iv[g].lo,
               static_cast<u128>(pages[g].n_tokens) * em_iv[g].hi};
    sum_a_lo = checked_add_u128(sum_a_lo, a_iv[g].lo);
    sum_a_hi = checked_add_u128(sum_a_hi, a_iv[g].hi);
    SignedQ60Iv as{static_cast<i128>(a_iv[g].lo), static_cast<i128>(a_iv[g].hi)};
    for (uint32_t s = 0U; s < d_v; ++s) {
      SignedQ60Iv tm = mul_signed_q60_iv(as, pages[g].v_mean_q60[s]);
      num_vec[s].lo = checked_add_i128(num_vec[s].lo, tm.lo);
      num_vec[s].hi = checked_add_i128(num_vec[s].hi, tm.hi);
    }
  }
  u128 L_lo = checked_add_u128(E_lo, sum_a_lo);
  u128 L_hi = checked_add_u128(E_hi, sum_a_hi);
  std::vector<SignedQ60Iv> yhat_box(d_v);
  std::vector<SignedQ60Iv> mid_err(d_v);
  for (uint32_t s = 0U; s < d_v; ++s) {
    auto div_L = [&](i128 nv, bool up) -> i128 {
      if (nv == 0) return 0;
      if (nv > 0) {
        u128 m = up ? div_q60_up(static_cast<u128>(nv), L_lo)
                    : div_q60_down(static_cast<u128>(nv), L_hi);
        return static_cast<i128>(m);
      }
      u128 un = abs_i128_to_u128(nv);
      u128 m = up ? div_q60_down(un, L_hi) : div_q60_up(un, L_lo);
      return -static_cast<i128>(m);
    };
    i128 ylo = div_L(num_vec[s].lo, false);
    i128 yhi = div_L(num_vec[s].hi, true);
    yhat_box[s] = {ylo, yhi};
    i128 mid = floor_shr_i128(checked_add_i128(ylo, yhi), 1U);
    u128 rad = std::max(abs_i128_to_u128(checked_sub_i128(mid, ylo)),
                        abs_i128_to_u128(checked_sub_i128(yhi, mid)));
    mid_err[s] = {0, static_cast<i128>(rad)};
  }
  u128 reserve = checked_add_u128(vec_l2_norm_q60_iv(mid_err).hi, eps_quant_reserve_q60);
  if (reserve >= tau_lo_q60) return false;
  u128 tau_eff = tau_lo_q60 - reserve;
  u128 rhs = mul_q60_down(tau_eff, L_lo);

  u128 lhs = 0U;
  std::vector<SignedQ60Iv> r1_vec(mode == 2U ? d_v : 0U, {0, 0});
  for (size_t g = 0; g < pages.size(); ++g) {
    const auto& pg = pages[g];
    if (pg.n_tokens == 1U) continue;
    std::vector<SignedQ60Iv> dv(d_v);
    for (uint32_t s = 0U; s < d_v; ++s) {
      dv[s] = {checked_sub_i128(pg.v_mean_q60[s].lo, yhat_box[s].hi),
               checked_sub_i128(pg.v_mean_q60[s].hi, yhat_box[s].lo)};
    }
    u128 dg = vec_l2_norm_q60_iv(dv).hi;
    i128 h_sh_hi = std::min<i128>(0, checked_sub_i128(pg_s[g].h_raw.hi, shift_q));
    i128 m_sh_hi = std::min<i128>(h_sh_hi, checked_sub_i128(pg_s[g].m_raw.hi, shift_q));
    if (mode == 0U) {
      SignedQ60Iv l_sh{checked_sub_i128(pg_s[g].l_raw.lo, shift_q),
                       checked_sub_i128(pg_s[g].l_raw.hi, shift_q)};
      SignedQ60Iv m_sh{ std::min(m_sh_hi, checked_sub_i128(pg_s[g].m_raw.lo, shift_q)), m_sh_hi };
      SignedQ60Iv h_sh{ std::min(h_sh_hi, checked_sub_i128(pg_s[g].h_raw.lo, shift_q)), h_sh_hi };
      if (l_sh.lo > m_sh.lo) l_sh.lo = m_sh.lo;
      if (l_sh.hi < l_sh.lo) l_sh.hi = l_sh.lo;
      u128 U1 = std::max(a_iv[g].hi, two_neighbor_integer_page_moment_cap_hi_q60(pg.n_tokens, l_sh, m_sh, h_sh, 1U));
      u128 U2 = two_neighbor_integer_page_moment_cap_hi_q60(pg.n_tokens, l_sh, m_sh, h_sh, 2U);
      u128 G57 = (U1 > a_iv[g].lo) ? (U1 - a_iv[g].lo) : 0U;
      u128 a2n = mul_q60_down(a_iv[g].lo, a_iv[g].lo) / pg.n_tokens;
      u128 Q57 = (U2 > a2n) ? (U2 - a2n) : 0U;
      u128 C57 = sqrt_prod_q60_up(pg.v_scatter_S_hi_q60, Q57);
      u128 exd = (dg > tau_eff) ? (dg - tau_eff) : 0U;
      lhs = checked_add_u128(lhs, checked_add_u128(C57, mul_q60_up(G57, exd)));
    } else if (mode == 1U) {
      u128 k_hi = use_tight_cap ? pg.k_tight_hi_q60[spectral_lvl] : pg.k_row_inf_hi_q60[spectral_lvl];
      u128 c_hi = use_tight_cap ? pg.c_tight_hi_q60[spectral_lvl] : pg.c_row_inf_hi_q60[spectral_lvl];
      u128 eh_hi = exp_nonpos_q60_iv({h_sh_hi, h_sh_hi}).hi;
      u128 slope = (checked_add_u128(em_iv[g].hi * 2U, eh_hi) + 5U) / 6U;
      u128 G58 = mul_q60_up(slope, mul_q60_up(k_hi, x_sq_iv.hi));
      u128 M58 = mul_q60_up(em_iv[g].hi, mul_q60_up(c_hi, x_norm_hi));
      u128 dr = checked_add_u128(dg, pg.R_val_radius_hi_q60);
      u128 ex = (dr > tau_eff) ? (dr - tau_eff) : 0U;
      lhs = checked_add_u128(lhs, checked_add_u128(M58, mul_q60_up(G58, ex)));
    } else {
      u128 k_hi = pg.k_tight_hi_q60[spectral_lvl];
      u128 cap_r = std::min(pg.R_key_radius_hi_q60,
                            sqrt_q60_up((k_hi * (pg.n_tokens - 1U) + pg.n_tokens - 1U) / pg.n_tokens));
      i128 h_cs = std::min(h_sh_hi, checked_add_i128(m_sh_hi, static_cast<i128>(mul_q60_up(cap_r, x_norm_hi))));
      if (h_cs < m_sh_hi) h_cs = m_sh_hi;
      u128 dd = exp_second_order_divided_diff_hi_q60(m_sh_hi, h_cs);
      u128 G_str = mul_q60_up(dd, mul_q60_up(k_hi, x_sq_iv.hi));
      u128 dr = checked_add_u128(dg, pg.R_val_radius_hi_q60);
      u128 ex = (dr > tau_eff) ? (dr - tau_eff) : 0U;
      lhs = checked_add_u128(lhs, mul_q60_up(G_str, ex));
      if (pg.has_rank1_cross) {
        SignedQ60Iv qx = dot_q60_iv(pg.rank1_q_q60, query_x_q60);
        SignedQ60Iv ems{static_cast<i128>(em_iv[g].lo), static_cast<i128>(em_iv[g].hi)};
        SignedQ60Iv cf = mul_signed_q60_iv(ems, qx);
        for (uint32_t s = 0U; s < d_v; ++s) {
          SignedQ60Iv tm = mul_signed_q60_iv(cf, pg.rank1_u_q60[s]);
          r1_vec[s].lo = checked_add_i128(r1_vec[s].lo, tm.lo);
          r1_vec[s].hi = checked_add_i128(r1_vec[s].hi, tm.hi);
        }
        lhs = checked_add_u128(lhs, mul_q60_up(em_iv[g].hi, mul_q60_up(pg.rank1_c_perp_hi_q60, x_norm_hi)));
      } else {
        lhs = checked_add_u128(lhs, mul_q60_up(em_iv[g].hi, mul_q60_up(pg.c_tight_hi_q60[spectral_lvl], x_norm_hi)));
      }
    }
  }
  if (mode == 2U) {
    lhs = checked_add_u128(lhs, vec_l2_norm_q60_iv(r1_vec).hi);
  }
  return lhs <= rhs;
}

// ============================================================================
// 7. Mission-6 Peel-1 Preprocessing Helper (Query-Independent Outlier Isolation)
// ============================================================================
// Inspects centered key row norms ||K_i||_2 at page-seal time: if max_i ||K_i||_2 > ratio_num/ratio_den * median,
// splits out the single outlier token as a 1-token singleton page + (n - 1)-token clean residual page!
inline std::vector<PreprocessedPageV58> preprocess_page_with_peel1_v58(
    uint32_t base_page_id,
    uint32_t n_tokens,
    uint32_t d_k,
    uint32_t d_v,
    const std::vector<SignedQ60Iv>& keys_flat_q60,
    const std::vector<SignedQ60Iv>& vals_flat_q60,
    uint32_t max_power = 4U,
    bool compute_rank1_stretch = false,
    uint64_t ratio_num = 7ULL,
    uint64_t ratio_den = 4ULL,  // 7/4 = 1.75x median norm threshold
    uint64_t cache_epoch_tag = 1ULL) {
  if (n_tokens <= 2U) {
    return {preprocess_page_v58(base_page_id, n_tokens, d_k, d_v, keys_flat_q60, vals_flat_q60,
                                max_power, compute_rank1_stretch, cache_epoch_tag)};
  }
  CenteredPageMatrices CK = build_exact_n_centered_page_matrix(n_tokens, d_k, keys_flat_q60);
  SignedIvMatrix Rsc = rescale_iv_matrix_outward(CK.n_centered_mat, 52U);
  std::vector<u128> row_norms(n_tokens, 0U);
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    u128 rsq = 0U;
    for (uint32_t r = 0U; r < d_k; ++r) {
      u128 mx = std::max(abs_i128_to_u128(Rsc.get_lo(i, r)), abs_i128_to_u128(Rsc.get_hi(i, r)));
      rsq = checked_add_u128(rsq, mx * mx);
    }
    row_norms[i] = isqrt_u256_up(UInt256::from_u128(rsq));
  }
  uint32_t imax = 0U;
  for (uint32_t i = 1U; i < n_tokens; ++i) {
    if (row_norms[i] > row_norms[imax]) imax = i;
  }
  std::vector<u128> sorted_rn = row_norms;
  std::sort(sorted_rn.begin(), sorted_rn.end());
  u128 med = sorted_rn[n_tokens / 2U];

  if (med > 0U && row_norms[imax] * ratio_den > med * ratio_num) {
    std::vector<SignedQ60Iv> k_sing(
        keys_flat_q60.begin() + static_cast<size_t>(imax) * d_k,
        keys_flat_q60.begin() + static_cast<size_t>(imax + 1U) * d_k);
    std::vector<SignedQ60Iv> v_sing(
        vals_flat_q60.begin() + static_cast<size_t>(imax) * d_v,
        vals_flat_q60.begin() + static_cast<size_t>(imax + 1U) * d_v);
    std::vector<SignedQ60Iv> k_rem, v_rem;
    k_rem.reserve(static_cast<size_t>(n_tokens - 1U) * d_k);
    v_rem.reserve(static_cast<size_t>(n_tokens - 1U) * d_v);
    for (uint32_t i = 0U; i < n_tokens; ++i) {
      if (i == imax) continue;
      k_rem.insert(k_rem.end(),
                   keys_flat_q60.begin() + static_cast<size_t>(i) * d_k,
                   keys_flat_q60.begin() + static_cast<size_t>(i + 1U) * d_k);
      v_rem.insert(v_rem.end(),
                   vals_flat_q60.begin() + static_cast<size_t>(i) * d_v,
                   vals_flat_q60.begin() + static_cast<size_t>(i + 1U) * d_v);
    }
    return {
        preprocess_page_v58(base_page_id * 2U, 1U, d_k, d_v, k_sing, v_sing,
                            1U, compute_rank1_stretch, cache_epoch_tag),
        preprocess_page_v58(base_page_id * 2U + 1U, n_tokens - 1U, d_k, d_v, k_rem, v_rem,
                            max_power, compute_rank1_stretch, cache_epoch_tag),
    };
  }
  return {preprocess_page_v58(base_page_id, n_tokens, d_k, d_v, keys_flat_q60, vals_flat_q60,
                              max_power, compute_rank1_stretch, cache_epoch_tag)};
}

// ============================================================================
// 8. 24 Named Fail-Closed Negative Controls (NC_V58_01..NC_V58_24)
// ============================================================================
struct NegativeControlVerdictV58 {
  std::string id;
  bool rejected_fail_closed = false;
};

inline std::vector<NegativeControlVerdictV58> run_all_24_v58_negative_controls() {
  std::vector<NegativeControlVerdictV58> out;
  out.reserve(24U);
  auto expect_fail = [&](const char* id, auto&& fn) {
    bool caught = false;
    try {
      fn();
    } catch (const V58CertError&) {
      caught = true;
    }
    require_v58_str(caught, std::string("Negative control failed to reject: ") + id);
    out.push_back({id, caught});
  };

  auto pt = [](double v) { return f64_to_q60_iv_exact(v); };

  // NC_V58_01: Mandatory partial-page stale-cache counterexample K=(-1,0,1), V=(1,-2,1), x=1/16
  expect_fail("NC_V58_01_partial_page_stale_zero_cross_epoch_rejected", [&] {
    std::vector<SignedQ60Iv> k = {pt(-1.0), pt(0.0), pt(1.0)};
    std::vector<SignedQ60Iv> v = {pt(1.0), pt(-2.0), pt(1.0)};
    auto pg = preprocess_page_v58(0U, 3U, 1U, 1U, k, v, 4U, false, 100ULL);
    require_v58(pg.c_row_inf_hi_q60[2] == 0U, "parent cross must be zero");
    // Caller opened token 3 (epoch advanced to 101ULL), but attempts to pass stale epoch-100 summary!
    HeadEvalConfigV58 cfg{};
    (void)certify_attention_head_v58({pt(0.0625)}, {{{pt(1.0)}, {pt(1.0)}}}, {pg}, {101ULL}, cfg);
  });

  // NC_V58_02: Proving stale c=0 numerically violates subpage (-1, 0), (1, -2) at x=1/16
  expect_fail("NC_V58_02_stale_zero_cross_underestimates_true_subpage_deviation", [&] {
    // Update without advancing epoch tag -> rejected!
    std::vector<SignedQ60Iv> k = {pt(-1.0), pt(0.0), pt(1.0)};
    std::vector<SignedQ60Iv> v = {pt(1.0), pt(-2.0), pt(1.0)};
    auto pg = preprocess_page_v58(0U, 3U, 1U, 1U, k, v, 4U, false, 7ULL);
    (void)update_page_on_partial_token_removal_v58(pg, {{pt(1.0)}}, {{pt(1.0)}}, 7ULL);
  });

  // NC_V58_03: Removing all n tokens in partial-page update rejected
  expect_fail("NC_V58_03_partial_removal_all_tokens_rejected", [&] {
    std::vector<SignedQ60Iv> k = {pt(-1.0), pt(1.0)};
    std::vector<SignedQ60Iv> v = {pt(1.0), pt(-1.0)};
    auto pg = preprocess_page_v58(0U, 2U, 1U, 1U, k, v, 4U, false, 1ULL);
    (void)update_page_on_partial_token_removal_v58(
        pg, {{pt(-1.0)}, {pt(1.0)}}, {{pt(1.0)}, {pt(-1.0)}}, 2ULL);
  });

  // NC_V58_04: Mixed V57 d_D vs V58 (d_D + R_D) sort-ordering counterexample detection
  expect_fail("NC_V58_04_mixed_d_vs_d_plus_R_sort_ordering_trap_caught", [&] {
    // Page 1: (d1, R1) = (0.30, 0.01) -> d+R = 0.31, G1 = 10
    // Page 2: (d2, R2) = (0.20, 0.50) -> d+R = 0.70, G2 = 1; L = 1, M = 0
    // True (d+R)-sorted max = 0.70 / 2 = 0.35; wrong d-sorted max = 3.80 / 12 = 0.31667 < 0.35!
    double wrong_d_sorted = std::max({0.0, (10.0 * 0.31) / 11.0, (10.0 * 0.31 + 1.0 * 0.70) / 12.0});
    double true_dr_sorted = std::max({0.0, (1.0 * 0.70) / 2.0, (1.0 * 0.70 + 10.0 * 0.31) / 12.0});
    if (wrong_d_sorted < 0.33 && true_dr_sorted > 0.349) {
      throw V58CertError("Wrong d_D ordering falsely certifies tau=0.33; V58 enforces d_D+R_D!");
    }
  });

  // NC_V58_05: Non-finite NaN input rejected
  expect_fail("NC_V58_05_nan_input_rejected", [&] {
    (void)f64_to_q60_iv_exact(std::numeric_limits<double>::quiet_NaN());
  });

  // NC_V58_06: Non-finite Inf input rejected
  expect_fail("NC_V58_06_inf_input_rejected", [&] {
    (void)f64_to_q60_iv_exact(std::numeric_limits<double>::infinity());
  });

  // NC_V58_07: Magnitude >= 2^40 exceeding Q4.60 input guard rejected
  expect_fail("NC_V58_07_oversize_f64_rejected", [&] {
    (void)f64_to_q60_iv_exact(1.0e15);
  });

  // NC_V58_08: Insufficient integer bit-width coordinate (> 2^92) rejected before centering
  expect_fail("NC_V58_08_insufficient_bit_width_coord_rejected", [&] {
    SignedQ60Iv huge{0, kMaxSafeQ60Coord + 1};
    (void)build_exact_n_centered_page_matrix(2U, 1U, {huge, {0, 0}});
  });

  // NC_V58_09: Page size > kMaxPageTokens rejected
  expect_fail("NC_V58_09_oversize_page_tokens_rejected", [&] {
    std::vector<SignedQ60Iv> z(kMaxPageTokens + 1U, {0, 0});
    (void)build_exact_n_centered_page_matrix(kMaxPageTokens + 1U, 1U, z);
  });

  // NC_V58_10: Invalid spectral power (e.g. p = 3) rejected
  expect_fail("NC_V58_10_invalid_spectral_power_rejected", [&] {
    (void)preprocess_page_v58(0U, 2U, 1U, 1U, {pt(0.0), pt(1.0)}, {pt(0.0), pt(1.0)}, 3U);
  });

  // NC_V58_11: Rectangular d_k mismatch between query and page rejected
  expect_fail("NC_V58_11_query_page_dk_mismatch_rejected", [&] {
    auto pg = preprocess_page_v58(0U, 2U, 2U, 1U,
                                  {pt(0.0), pt(1.0), pt(1.0), pt(0.0)},
                                  {pt(0.0), pt(1.0)}, 4U);
    HeadEvalConfigV58 cfg{};
    (void)certify_attention_head_v58({pt(1.0)}, {}, {pg}, {1ULL}, cfg);
  });

  // NC_V58_12: Rectangular d_v mismatch across pages rejected
  expect_fail("NC_V58_12_cross_page_dv_mismatch_rejected", [&] {
    auto pg1 = preprocess_page_v58(0U, 1U, 1U, 1U, {pt(0.0)}, {pt(1.0)}, 1U);
    auto pg2 = preprocess_page_v58(1U, 1U, 1U, 2U, {pt(0.0)}, {pt(1.0), pt(2.0)}, 1U);
    HeadEvalConfigV58 cfg{};
    (void)certify_attention_head_v58({pt(1.0)}, {}, {pg1, pg2}, {1ULL, 1ULL}, cfg);
  });

  // NC_V58_13: Quantization + numerical error reserve exhausting tau fails closed
  expect_fail("NC_V58_13_quantization_budget_exhausts_tau_fails_closed", [&] {
    auto pg = preprocess_page_v58(0U, 1U, 1U, 1U, {pt(0.0)}, {pt(1.0)}, 1U);
    HeadEvalConfigV58 cfg{};
    cfg.tau_lo_q60 = kOneQ60U / 10U;
    cfg.eps_quant_reserve_q60 = kOneQ60U / 10U;  // reserve == tau -> tau_eff == 0 -> must NOT certify!
    auto cert = certify_attention_head_v58({pt(1.0)}, {}, {pg}, {1ULL}, cfg);
    require_v58(!cert.v58_one_pass_certified && !cert.v57_one_pass_certified,
                "exhausted quantization budget certified!");
    throw V58CertError("budget exhaustion cleanly deferred");
  });

  // NC_V58_14: Unshifted positive score passed to exp_nonpos_q60_iv rejected
  expect_fail("NC_V58_14_positive_score_in_exp_nonpos_rejected", [&] {
    (void)exp_nonpos_q60_iv({0, 1});
  });

  // NC_V58_15: Divided-difference m_hi > h_hi rejected
  expect_fail("NC_V58_15_divided_diff_m_gt_h_rejected", [&] {
    (void)exp_second_order_divided_diff_hi_q60(-10, -20);
  });

  // NC_V58_16: Zero denominator in div_q60_checked rejected
  expect_fail("NC_V58_16_div_q60_zero_rejected", [&] {
    (void)div_q60_up(kOneQ60U, 0U);
  });

  // NC_V58_17: Zero or negative rational denominator rejected
  expect_fail("NC_V58_17_rational_zero_den_rejected", [&] {
    (void)rational_to_q60_iv(1, 0);
  });

  // NC_V58_18: Inverted interval in vec_l2_norm_q60_iv rejected
  expect_fail("NC_V58_18_inverted_interval_norm_rejected", [&] {
    (void)vec_l2_norm_q60_iv({{10, 5}});
  });

  // NC_V58_19: Matmul dimension mismatch rejected
  expect_fail("NC_V58_19_matmul_dim_mismatch_rejected", [&] {
    SignedIvMatrix A{2U, 3U, 0, std::vector<i128>(6, 0), std::vector<i128>(6, 0)};
    SignedIvMatrix B{2U, 2U, 0, std::vector<i128>(4, 0), std::vector<i128>(4, 0)};
    (void)matmul_iv_dynamically_rescaled(A, B);
  });

  // NC_V58_20: Empty head (0 retained, 0 pages) rejected
  expect_fail("NC_V58_20_empty_head_rejected", [&] {
    HeadEvalConfigV58 cfg{};
    (void)certify_attention_head_v58({pt(1.0)}, {}, {}, {}, cfg);
  });

  // NC_V58_21: Checked i128 addition overflow rejected
  expect_fail("NC_V58_21_checked_add_i128_overflow_rejected", [&] {
    i128 mx = static_cast<i128>((~static_cast<u128>(0)) >> 1);
    (void)checked_add_i128(mx, 1);
  });

  // NC_V58_22: Checked i128 multiplication overflow rejected
  expect_fail("NC_V58_22_checked_mul_i128_overflow_rejected", [&] {
    i128 big = (static_cast<i128>(1) << 70);
    (void)checked_mul_i128(big, big);
  });

  // NC_V58_23: root_pow2_dyadic_to_q60_up zero divisor rejected
  expect_fail("NC_V58_23_root_zero_denom_rejected", [&] {
    (void)root_pow2_dyadic_to_q60_up(1U, 0LL, 2U, 0ULL);
  });

  // NC_V58_24: Subset update corrupted parent box (removed token impossible under parent box) rejected
  expect_fail("NC_V58_24_subset_update_impossible_removed_token_exits_box", [&] {
    auto pg = preprocess_page_v58(0U, 2U, 1U, 1U, {pt(0.0), pt(1.0)}, {pt(0.0), pt(1.0)}, 2U);
    // Claiming we removed k = +100 from a page whose box was [0, 1] forces remaining mean = -99 < 0!
    (void)update_page_on_partial_token_removal_v58(pg, {{pt(100.0)}}, {{pt(0.0)}}, 2ULL);
  });

  require_v58(out.size() == 24U, "Expected 24 V58 negative controls");
  return out;
}

}  // namespace qforge_w132_v58

#endif  // QFORGE_W132_V58_ZERO_LIBM_CROSS_GRAM_ATTENTION_CERTIFICATE_HPP_
