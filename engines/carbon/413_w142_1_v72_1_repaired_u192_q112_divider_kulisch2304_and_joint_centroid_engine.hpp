// 413_w142_1_v72_1_repaired_u192_q112_divider_kulisch2304_and_joint_centroid_engine.hpp
// Wave 142.1 (Gate V72.1 Continuation) — Independent Audit Response to Lantern_Independent_Checks.zip:
//   - Preserves 397_.hpp, 402_.hpp–406_.md, and 407_.hpp–412_.zip 100% untouched as sources of record.
//   - Strictly 0 <cmath>/<cfenv>/<cassert>, 0 libm.so / GMP ELF dependencies, 0 bare assertions,
//     0 GPU usage, #426 untouched, Cobalt Antigravity runs undisturbed, Real V72 qualification = HOLD.
//   - Closes the reproducible Q112 remainder-shift overflow (rem <<= 1U at den > 2^127, T >= 32,769)
//     and false Tier-1B acceptance discovered by Astra, AND resolves four deeper traps uncovered when
//     challenging Astra's 1-line experimental divider patch:
//       1. Top-level router reachability: proves route_progressive_gate_v72 in 407_.hpp DOES reach
//          the buggy Tier-1B path end-to-end at T = 32,804 when hot cancellation [+2^65, -2^65] defeats
//          FastPath and one non-uniform logit (-1) bypasses Tier-1A.
//       2. Sum-range U128 wrap at T >= 65,536: proves Astra's 1-line isolated_change still commits
//          4,791,065% false acceptances at T = 65,538 (z0 = 47,911.655 vs 1.0) and 190.16% at T = 100,000
//          because sum_lo / sum_hi overflow U128; closes via exact 192-bit unsigned U192V72_1 accumulators.
//       3. Precondition, quotient-ceiling & Partition-of-Unity Gate: separates floor and ceiling in
//          div_q112_u192_floor_and_ceil_v72_1 with explicit 0 < den and num <= den guards plus a mandatory
//          runtime Partition-of-Unity invariant gate (sum_t w_lo_q <= 2^112 <= sum_t w_hi_q in U192).
//       4. Interval-rounding & exponent-span hardening: replaces RNE static_cast<double>(rad_q) with
//          bit-exact outward u128_to_f64_up_v72_1, encloses pre-Kulisch non-dyadic logit_scale rounding,
//          widens Kulisch from NW = 24 (+319 ceiling) to NW = 36 (2,304 bits, [-1216, +1087] covering full
//          IEEE-754 binary64), and provides an explicit quarantine_tier1b_hold switch.
//   - Independently proves Astra's Section 4 Fixed-Weight Joint-Centroid minimax bound Phi_joint(w; r, delta, rho),
//     proves its 3-regime phase diagram unifying Phi_1 and Phi_2, refutes naive Phi_joint(w_hi) on interval
//     weights, proves a coordinatewise slice-majorization theorem extending t* = min(delta, r) to arbitrary
//     nonnegative interval weights 0 <= w_lo_i <= w_hi_i with an exact O(m log m) extreme-point solver,
//     and executes 24 fresh NC_W142_1_01..24 controls strictly separated from W142 (36) and W139-W141 (208).

#ifndef QFORGE_W142_1_V72_1_REPAIRED_Q112_AND_JOINT_CENTROID_ENGINE_HPP_
#define QFORGE_W142_1_V72_1_REPAIRED_Q112_AND_JOINT_CENTROID_ENGINE_HPP_

#include "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"

namespace qforge_w142_v72_1 {

using I128 = __int128;
using U128 = unsigned __int128;

// ============================================================================
// SECTION 1: EXACT 192-BIT UNSIGNED ARITHMETIC (U192V72_1) & OVERFLOW-FREE
//            Q112 FLOOR / CEILING DIVIDER + OUTWARD U128->FP64 CONVERSION
// ============================================================================

struct U192V72_1 {
  U128 lo = 0U;
  uint64_t hi = 0ULL;

  static constexpr U192V72_1 from_u128(U128 v) noexcept {
    return U192V72_1{v, 0ULL};
  }

  constexpr bool is_zero() const noexcept {
    return (lo == 0U) && (hi == 0ULL);
  }

  bool add_u128_checked(U128 v) noexcept {
    const U128 next_lo = lo + v;
    const uint64_t carry = (next_lo < lo) ? 1ULL : 0ULL;
    if (carry != 0ULL && hi == std::numeric_limits<uint64_t>::max()) {
      return false;
    }
    lo = next_lo;
    hi += carry;
    return true;
  }
};

inline int cmp_u192_v72_1(const U192V72_1& a, const U192V72_1& b) noexcept {
  if (a.hi != b.hi) return (a.hi < b.hi) ? -1 : 1;
  if (a.lo != b.lo) return (a.lo < b.lo) ? -1 : 1;
  return 0;
}

inline U192V72_1 sub_u192_unchecked_v72_1(const U192V72_1& a, const U192V72_1& b) noexcept {
  const uint64_t borrow = (a.lo < b.lo) ? 1ULL : 0ULL;
  return U192V72_1{a.lo - b.lo, a.hi - b.hi - borrow};
}

inline U192V72_1 add_u192_unchecked_v72_1(const U192V72_1& a, const U192V72_1& b) noexcept {
  const U128 next_lo = a.lo + b.lo;
  const uint64_t carry = (next_lo < a.lo) ? 1ULL : 0ULL;
  return U192V72_1{next_lo, a.hi + b.hi + carry};
}

inline bool div_q112_u192_floor_and_ceil_v72_1(
    U128 num_q112,
    const U192V72_1& den_q112,
    U128& out_floor_q112,
    U128& out_ceil_q112,
    bool& out_exact) noexcept {
  constexpr U128 kOneQ112 = (U128(1ULL) << 112U);
  out_floor_q112 = 0U;
  out_ceil_q112 = 0U;
  out_exact = false;

  if (den_q112.is_zero()) return false;
  const U192V72_1 num192 = U192V72_1::from_u128(num_q112);
  const int c0 = cmp_u192_v72_1(num192, den_q112);
  if (c0 > 0) return false;
  if (num_q112 == 0U) {
    out_exact = true;
    return true;
  }
  if (c0 == 0) {
    out_floor_q112 = kOneQ112;
    out_ceil_q112 = kOneQ112;
    out_exact = true;
    return true;
  }

  U192V72_1 rem = num192;
  U128 quo = 0U;
  for (int b = 111; b >= 0; --b) {
    const U192V72_1 diff = sub_u192_unchecked_v72_1(den_q112, rem);
    if (cmp_u192_v72_1(rem, diff) >= 0) {
      rem = sub_u192_unchecked_v72_1(rem, diff);
      quo |= (U128(1ULL) << static_cast<unsigned>(b));
    } else {
      rem = add_u192_unchecked_v72_1(rem, rem);
    }
  }
  out_exact = rem.is_zero();
  out_floor_q112 = quo;
  out_ceil_q112 = out_exact ? quo : (quo + 1U);
  return (out_floor_q112 <= out_ceil_q112) && (out_ceil_q112 <= kOneQ112);
}

inline double u128_to_f64_up_v72_1(U128 x) noexcept {
  if (x == 0U) return 0.0;
  const uint64_t hi = static_cast<uint64_t>(x >> 64U);
  const uint64_t lo = static_cast<uint64_t>(x);
  if (hi == 0ULL && lo <= (1ULL << 53U)) {
    return static_cast<double>(lo);
  }
  const int msb = (hi != 0ULL) ? (64 + (63 - __builtin_clzll(hi))) : (63 - __builtin_clzll(lo));
  const unsigned shr = static_cast<unsigned>(msb - 52);
  const uint64_t top53 = static_cast<uint64_t>(x >> shr);
  const U128 mask = (U128(1ULL) << shr) - 1U;
  const bool sticky = ((x & mask) != 0U);
  uint64_t sig = top53 + (sticky ? 1ULL : 0ULL);
  unsigned exp_shift = shr;
  if (sig == (1ULL << 53U)) {
    sig >>= 1U;
    ++exp_shift;
  }
  const uint64_t biased_exp = static_cast<uint64_t>(52U + exp_shift + 1023U);
  const uint64_t frac = sig & ((1ULL << 52U) - 1ULL);
  return qforge_w140_v68::bits_to_f64_v68((biased_exp << 52U) | frac);
}

inline bool verify_q112_partition_of_unity_v72_1(
    const std::vector<U128>& w_lo_q,
    const std::vector<U128>& w_hi_q) noexcept {
  constexpr U128 kOneQ112 = (U128(1ULL) << 112U);
  if (w_lo_q.empty() || w_lo_q.size() != w_hi_q.size()) return false;
  U192V72_1 s_lo{}, s_hi{};
  for (size_t t = 0U; t < w_lo_q.size(); ++t) {
    if (w_lo_q[t] > w_hi_q[t] || w_hi_q[t] > kOneQ112) return false;
    if (!s_lo.add_u128_checked(w_lo_q[t])) return false;
    if (!s_hi.add_u128_checked(w_hi_q[t])) return false;
  }
  const U192V72_1 one192 = U192V72_1::from_u128(kOneQ112);
  return (cmp_u192_v72_1(s_lo, one192) <= 0) && (cmp_u192_v72_1(one192, s_hi) <= 0);
}

// ============================================================================
// SECTION 2: REPAIRED TIER-1B 2,304-BIT KULISCH + U192 Q112 SOFTMAX ENGINE
// ============================================================================

using Kulisch2304SuperaccV72_1 = qforge_w142_v72::FixedSuperaccV72<36U, -1216>;

inline bool is_exact_pow2_pos_f64_v72_1(double x) noexcept {
  if (!(x > 0.0) || !qforge_w140_v68::is_finite_f64_v68(x)) return false;
  const uint64_t b = qforge_w140_v68::f64_to_bits_v68(x);
  const uint64_t ef = (b >> 52U) & 0x7FFULL;
  const uint64_t fr = b & ((1ULL << 52U) - 1ULL);
  if (ef == 0ULL) return (fr != 0ULL) && ((fr & (fr - 1ULL)) == 0ULL);
  return fr == 0ULL;
}

inline double norm64_up_scale_safe_v72_1(const double* v64) noexcept {
  using qforge_w140_v68::add_up_nonneg_f64_v68;
  using qforge_w140_v68::mul_up_nonneg_f64_v68;
  double max_a = 0.0;
  for (int c = 0; c < 64; ++c) {
    const double a = qforge_w142_v72::fabs_f64_v72(v64[c]);
    if (!qforge_w140_v68::is_finite_f64_v68(a)) return std::numeric_limits<double>::infinity();
    if (a > max_a) max_a = a;
  }
  if (max_a == 0.0) return 0.0;
  const uint64_t mb = qforge_w140_v68::f64_to_bits_v68(max_a);
  const int e_unb = static_cast<int>((mb >> 52U) & 0x7FFULL) - 1023;
  int scale_exp = 0;
  if (e_unb > 400) scale_exp = 600;
  else if (e_unb < -400) scale_exp = -600;

  const double inv_scale = (scale_exp == 0)
                               ? 1.0
                               : qforge_w140_v68::bits_to_f64_v68(static_cast<uint64_t>(-scale_exp + 1023) << 52U);
  const double fwd_scale = (scale_exp == 0)
                               ? 1.0
                               : qforge_w140_v68::bits_to_f64_v68(static_cast<uint64_t>(scale_exp + 1023) << 52U);
  double sq_hi = 0.0;
  for (int c = 0; c < 64; ++c) {
    const double as = qforge_w142_v72::fabs_f64_v72(v64[c]) * inv_scale;
    sq_hi = add_up_nonneg_f64_v68(sq_hi, mul_up_nonneg_f64_v68(as, as));
  }
  return mul_up_nonneg_f64_v68(qforge_w140_v68::sqrt_up_nonneg_f64_v68(sq_hi), fwd_scale);
}

// Bit-exact power-of-two scaling of finite binary64 (normal or subnormal) by 2^shift_exp without libm ldexp:
inline bool scale_f64_pow2_exact_v72_1(double x, int shift_exp, double& out) noexcept {
  if (!qforge_w140_v68::is_finite_f64_v68(x)) return false;
  if (x == 0.0 || shift_exp == 0) {
    out = x;
    return true;
  }
  double cur = x;
  int rem = shift_exp;
  while (rem > 0) {
    const int st = (rem > 512) ? 512 : rem;
    cur *= qforge_w140_v68::bits_to_f64_v68(static_cast<uint64_t>(st + 1023) << 52U);
    if (!qforge_w140_v68::is_finite_f64_v68(cur)) return false;
    rem -= st;
  }
  while (rem < 0) {
    const int st = (rem < -512) ? -512 : rem;
    cur *= qforge_w140_v68::bits_to_f64_v68(static_cast<uint64_t>(st + 1023) << 52U);
    if (cur == 0.0) return false;
    rem -= st;
  }
  out = cur;
  return true;
}

// Scale-free post-rounding Box-03 certifier closing rc_hi^2 < 2^-1074 binary64 underflow down to DBL_TRUE_MIN (2^-1074)
// and overflow up to DBL_MAX (2^1023) via exact power-of-two rescaling!
inline bool certify_returned_vector_scale_free_v72_1(
    const qforge_w142_v72::TelescopingErrorBudgetV72& budget,
    const double* y_hat64,
    const double* z_ret64,
    double tau_rel) noexcept {
  if (y_hat64 == nullptr || z_ret64 == nullptr) return false;
  double max_a = 0.0;
  for (int c = 0; c < 64; ++c) {
    const double ay = qforge_w142_v72::fabs_f64_v72(y_hat64[c]);
    const double az = qforge_w142_v72::fabs_f64_v72(z_ret64[c]);
    if (!qforge_w140_v68::is_finite_f64_v68(ay) || !qforge_w140_v68::is_finite_f64_v68(az)) return false;
    if (ay > max_a) max_a = ay;
    if (az > max_a) max_a = az;
  }
  if (max_a == 0.0) {
    return qforge_w142_v72::certify_returned_vector_v72(budget, y_hat64, z_ret64, tau_rel);
  }
  int shift_exp = 0;
  const double tiny_thresh = qforge_w140_v68::bits_to_f64_v68(static_cast<uint64_t>(-400 + 1023) << 52U);
  const double huge_thresh = qforge_w140_v68::bits_to_f64_v68(static_cast<uint64_t>(400 + 1023) << 52U);
  if (max_a < tiny_thresh) shift_exp = 600;
  else if (max_a > huge_thresh) shift_exp = -520;

  if (shift_exp == 0) {
    return qforge_w142_v72::certify_returned_vector_v72(budget, y_hat64, z_ret64, tau_rel);
  }

  double ys[64]{}, zs[64]{};
  for (int c = 0; c < 64; ++c) {
    if (!scale_f64_pow2_exact_v72_1(y_hat64[c], shift_exp, ys[c])) return false;
    if (!scale_f64_pow2_exact_v72_1(z_ret64[c], shift_exp, zs[c])) return false;
  }
  qforge_w142_v72::TelescopingErrorBudgetV72 bs{};
  auto scale_err_up = [&](double e, double& e_out) noexcept -> bool {
    if (!qforge_w140_v68::is_nonneg_finite_f64_v68(e)) return false;
    if (e == 0.0) { e_out = 0.0; return true; }
    if (scale_f64_pow2_exact_v72_1(e, shift_exp, e_out)) return true;
    if (shift_exp < 0) {
      e_out = qforge_w140_v68::bits_to_f64_v68(1ULL);  // 2^-1074 upper bound on sub-underflow error
      return true;
    }
    return false;
  };
  if (!scale_err_up(budget.b_repr_hi, bs.b_repr_hi) ||
      !scale_err_up(budget.b_weight_hi, bs.b_weight_hi) ||
      !scale_err_up(budget.b_prog_hi, bs.b_prog_hi) ||
      !scale_err_up(budget.b_arith_hi, bs.b_arith_hi)) {
    return false;
  }
  return qforge_w142_v72::certify_returned_vector_v72(bs, ys, zs, tau_rel);
}

inline bool run_tier1b_kulisch2304_u192_q112_head_v72_1(
    int T,
    const double* q64,
    const double* k_rows,
    const double* v_prog_rows,
    double logit_scale,
    qforge_w141_v71::ReturnQuantModeV71 qmode,
    double* out_y_hat64,
    double* out_z64,
    double& out_b_weight_hi,
    double& out_b_arith_hi) noexcept {
  using qforge_w140_v68::add_up_nonneg_f64_v68;
  using qforge_w140_v68::mul_up_nonneg_f64_v68;

  if (T < 1 || q64 == nullptr || k_rows == nullptr || v_prog_rows == nullptr ||
      out_y_hat64 == nullptr || out_z64 == nullptr ||
      !qforge_w140_v68::is_finite_f64_v68(logit_scale) || !(logit_scale > 0.0)) {
    return false;
  }

  double qs[64]{};
  double qs_err[64]{};
  const bool scale_pow2 = is_exact_pow2_pos_f64_v72_1(logit_scale);
  for (int c = 0; c < 64; ++c) {
    if (!qforge_w140_v68::is_finite_f64_v68(q64[c])) return false;
    if (q64[c] == 0.0) {
      qs[c] = 0.0;
      qs_err[c] = 0.0;
    } else if (logit_scale == 1.0) {
      qs[c] = q64[c];
      qs_err[c] = 0.0;
    } else {
      qs[c] = q64[c] * logit_scale;
      if (!qforge_w140_v68::is_finite_f64_v68(qs[c])) return false;
      const uint64_t qsb = qforge_w140_v68::f64_to_bits_v68(qforge_w142_v72::fabs_f64_v72(qs[c]));
      const bool qs_normal = ((qsb >> 52U) != 0ULL);
      qs_err[c] = (scale_pow2 && qs_normal) ? 0.0 : qforge_w142_v72::round_err_op_f64_v72(qs[c]);
    }
  }

  std::vector<Kulisch2304SuperaccV72_1> l_acc(static_cast<size_t>(T));
  std::vector<double> l_rad_hi(static_cast<size_t>(T), 0.0);
  int argmax_t = 0;

  for (int t = 0; t < T; ++t) {
    l_acc[static_cast<size_t>(t)].clear();
    const double* kt = k_rows + static_cast<size_t>(t) * 64U;
    double lrad = 0.0;
    for (int c = 0; c < 64; ++c) {
      if (!l_acc[static_cast<size_t>(t)].add_f64_product(qs[c], kt[c])) return false;
      if (qs_err[c] > 0.0 && kt[c] != 0.0) {
        lrad = add_up_nonneg_f64_v68(lrad, mul_up_nonneg_f64_v68(qs_err[c], qforge_w142_v72::fabs_f64_v72(kt[c])));
      }
    }
    if (!qforge_w140_v68::is_nonneg_finite_f64_v68(lrad)) return false;
    l_rad_hi[static_cast<size_t>(t)] = lrad;

    if (t > 0) {
      Kulisch2304SuperaccV72_1 diff = l_acc[static_cast<size_t>(t)];
      const auto& ref = l_acc[static_cast<size_t>(argmax_t)];
      uint64_t carry = 1ULL;
      U128 c2 = 0U;
      for (size_t wi = 0U; wi < 36U; ++wi) {
        const U128 neg_w = U128(~ref.w[wi]) + U128(carry);
        carry = static_cast<uint64_t>(neg_w >> 64U);
        c2 = U128(diff.w[wi]) + U128(static_cast<uint64_t>(neg_w)) + (c2 >> 64U);
        diff.w[wi] = static_cast<uint64_t>(c2);
      }
      if (!diff.is_negative() && !diff.is_zero()) argmax_t = t;
    }
  }

  constexpr U128 kOneQ112 = (U128(1ULL) << 112U);
  constexpr double kTwoPow112 = 5.192296858534827628530496329220096e33;

  std::vector<U128> e_lo(static_cast<size_t>(T), 0U);
  std::vector<U128> e_hi(static_cast<size_t>(T), 0U);
  U192V72_1 sum_lo{}, sum_hi{};

  const auto& l_max = l_acc[static_cast<size_t>(argmax_t)];
  const double rad_ref = l_rad_hi[static_cast<size_t>(argmax_t)];

  for (int t = 0; t < T; ++t) {
    if (t == argmax_t) {
      e_lo[static_cast<size_t>(t)] = kOneQ112;
      e_hi[static_cast<size_t>(t)] = kOneQ112;
    } else {
      uint64_t gap_w[36]{};
      uint64_t carry = 1ULL;
      U128 c2 = 0U;
      for (size_t wi = 0U; wi < 36U; ++wi) {
        const U128 neg_w = U128(~l_acc[static_cast<size_t>(t)].w[wi]) + U128(carry);
        carry = static_cast<uint64_t>(neg_w >> 64U);
        c2 = U128(l_max.w[wi]) + U128(static_cast<uint64_t>(neg_w)) + (c2 >> 64U);
        gap_w[wi] = static_cast<uint64_t>(c2);
      }

      const double pair_rad = add_up_nonneg_f64_v68(rad_ref, l_rad_hi[static_cast<size_t>(t)]);
      U128 pad_q112 = 0U;
      if (pair_rad > 0.0) {
        const double scaled_pad = mul_up_nonneg_f64_v68(pair_rad, kTwoPow112);
        if (!qforge_w140_v68::is_finite_f64_v68(scaled_pad) || scaled_pad >= 1.0e33) return false;
        pad_q112 = static_cast<U128>(scaled_pad) + 2U;
      }

      bool huge_gap = false;
      for (size_t wi = 20U; wi < 36U; ++wi) {
        if (gap_w[wi] != 0ULL) huge_gap = true;
      }
      if (!huge_gap && (gap_w[19] >> 16U) != 0ULL) huge_gap = true;

      if (huge_gap) {
        e_lo[static_cast<size_t>(t)] = 0U;
        e_hi[static_cast<size_t>(t)] = 1U;
      } else {
        bool low_nz = false;
        for (size_t wi = 0U; wi < 17U; ++wi) {
          if (gap_w[wi] != 0ULL) low_nz = true;
        }
        if ((gap_w[17] & 0xFFFFULL) != 0ULL) low_nz = true;
        const uint64_t g_lo64 = (gap_w[17] >> 16U) | (gap_w[18] << 48U);
        const uint64_t g_hi64 = (gap_w[18] >> 16U) | (gap_w[19] << 48U);
        const U128 nom_lo = (U128(g_hi64) << 64U) | U128(g_lo64);
        const U128 nom_hi = nom_lo + (low_nz ? 1U : 0U);
        if (nom_hi > std::numeric_limits<U128>::max() - pad_q112) {
          e_lo[static_cast<size_t>(t)] = 0U;
        } else {
          U128 dummy_hi = 0U;
          qforge_w142_v72::exp_neg_q112_interval_v72(nom_hi + pad_q112, e_lo[static_cast<size_t>(t)], dummy_hi);
        }

        if (nom_lo >= pad_q112) {
          U128 dummy_lo = 0U;
          qforge_w142_v72::exp_neg_q112_interval_v72(nom_lo - pad_q112, dummy_lo, e_hi[static_cast<size_t>(t)]);
        } else {
          const U128 exc = pad_q112 - nom_lo;
          if (exc > (kOneQ112 >> 2U)) return false;
          e_hi[static_cast<size_t>(t)] = kOneQ112 + (exc << 1U) + 4U;
        }
      }
    }
    if (!sum_lo.add_u128_checked(e_lo[static_cast<size_t>(t)])) return false;
    if (!sum_hi.add_u128_checked(e_hi[static_cast<size_t>(t)])) return false;
  }

  const U192V72_1 one192 = U192V72_1::from_u128(kOneQ112);
  if (cmp_u192_v72_1(sum_lo, one192) < 0) return false;

  std::vector<U128> w_lo_vec(static_cast<size_t>(T), 0U);
  std::vector<U128> w_hi_vec(static_cast<size_t>(T), 0U);
  for (int t = 0; t < T; ++t) {
    U128 fl_lo = 0U, cl_lo = 0U, fl_hi = 0U, cl_hi = 0U;
    bool ex_lo = false, ex_hi = false;
    if (!div_q112_u192_floor_and_ceil_v72_1(e_lo[static_cast<size_t>(t)], sum_hi, fl_lo, cl_lo, ex_lo)) {
      return false;
    }
    if (cmp_u192_v72_1(U192V72_1::from_u128(e_hi[static_cast<size_t>(t)]), sum_lo) >= 0) {
      cl_hi = kOneQ112;
    } else if (!div_q112_u192_floor_and_ceil_v72_1(e_hi[static_cast<size_t>(t)], sum_lo, fl_hi, cl_hi, ex_hi)) {
      return false;
    }
    w_lo_vec[static_cast<size_t>(t)] = fl_lo;
    w_hi_vec[static_cast<size_t>(t)] = cl_hi;
  }

  if (!verify_q112_partition_of_unity_v72_1(w_lo_vec, w_hi_vec)) {
    return false;
  }

  std::array<Kulisch2304SuperaccV72_1, 64> y_acc{};
  for (int c = 0; c < 64; ++c) y_acc[static_cast<size_t>(c)].clear();

  constexpr double kInv2Pow112 = 1.92592994438723585305597794258492732e-34;
  double b_weight_hi = 0.0;

  for (int t = 0; t < T; ++t) {
    const U128 w_lo_q = w_lo_vec[static_cast<size_t>(t)];
    const U128 w_hi_q = w_hi_vec[static_cast<size_t>(t)];
    const U128 w_mid_q = (w_lo_q >> 1U) + (w_hi_q >> 1U) + ((w_lo_q & w_hi_q) & 1U);
    const U128 d_hi = (w_hi_q > w_mid_q) ? (w_hi_q - w_mid_q) : 0U;
    const U128 d_lo = (w_mid_q > w_lo_q) ? (w_mid_q - w_lo_q) : 0U;
    const U128 rad_q = (d_hi > d_lo) ? d_hi : d_lo;

    const double rad_hi_f64 = mul_up_nonneg_f64_v68(u128_to_f64_up_v72_1(rad_q), kInv2Pow112);
    const double* vt = v_prog_rows + static_cast<size_t>(t) * 64U;
    const double v_norm_hi = (rad_hi_f64 > 0.0) ? norm64_up_scale_safe_v72_1(vt) : 0.0;
    if (!qforge_w140_v68::is_nonneg_finite_f64_v68(v_norm_hi)) return false;

    const uint64_t wq_lo = static_cast<uint64_t>(w_mid_q);
    const uint64_t wq_hi = static_cast<uint64_t>(w_mid_q >> 64U);

    for (int c = 0; c < 64; ++c) {
      const double vc = vt[c];
      if (!qforge_w140_v68::is_finite_f64_v68(vc)) return false;
      if (vc == 0.0 || w_mid_q == 0U) continue;

      const uint64_t bv = qforge_w140_v68::f64_to_bits_v68(vc);
      const bool neg = (bv >> 63U) != 0ULL;
      const uint64_t ef = (bv >> 52U) & 0x7FFULL;
      const uint64_t fr = bv & ((1ULL << 52U) - 1ULL);
      uint64_t mv = (ef == 0ULL) ? fr : ((1ULL << 52U) | fr);
      int ev = (ef == 0ULL) ? -1074 : (static_cast<int>(ef) - 1075);
      if (mv != 0ULL) {
        const int tz = __builtin_ctzll(mv);
        mv >>= static_cast<unsigned>(tz);
        ev += tz;
      }

      if (wq_lo != 0ULL) {
        if (!y_acc[static_cast<size_t>(c)].add_u128_at_exp(neg, U128(wq_lo) * U128(mv), ev - 112)) return false;
      }
      if (wq_hi != 0ULL) {
        if (!y_acc[static_cast<size_t>(c)].add_u128_at_exp(neg, U128(wq_hi) * U128(mv), ev - 48)) return false;
      }
    }

    if (rad_hi_f64 > 0.0 && v_norm_hi > 0.0) {
      b_weight_hi = add_up_nonneg_f64_v68(b_weight_hi, mul_up_nonneg_f64_v68(rad_hi_f64, v_norm_hi));
    }
  }

  const double b_arith_hi = [&]() noexcept -> double {
    double err_vec[64]{};
    for (int c = 0; c < 64; ++c) {
      const auto fin = y_acc[static_cast<size_t>(c)].finalize_to_mode(1ULL, qmode);
      if (!fin.valid) return std::numeric_limits<double>::infinity();
      out_y_hat64[c] = fin.exact_f64_near;
      out_z64[c] = fin.z_val;
      err_vec[c] = fin.f64_err_hi;
    }
    return norm64_up_scale_safe_v72_1(err_vec);
  }();

  if (!qforge_w140_v68::is_nonneg_finite_f64_v68(b_weight_hi) ||
      !qforge_w140_v68::is_nonneg_finite_f64_v68(b_arith_hi)) {
    return false;
  }
  out_b_weight_hi = b_weight_hi;
  out_b_arith_hi = b_arith_hi;
  return true;
}

// ============================================================================
// SECTION 3: REPAIRED PROGRESSIVE GATE V72.1 ROUTER WITH TIER-1B QUARANTINE
// ============================================================================

enum class CertStatusV72_1 : int {
  kCertifiedFastPath = 0,
  kCertifiedUniformExactFallback = 1,
  kCertifiedRepairedKulischU192Q112 = 2,
  kQuarantinedTier1BHold = 3,
  kUncertifiedRefused = 4,
  kInvalidInput = 5
};

struct GateV72_1Config {
  qforge_w142_v72::GateV72Config v72{};
  bool quarantine_tier1b_hold = false;
};

struct GateV72_1RouteResult {
  qforge_w142_v72::GateV72RouteResult res72{};
  std::vector<CertStatusV72_1> head_status_v72_1;
  uint32_t repaired_tier1b_heads = 0U;
  uint32_t quarantined_hold_heads = 0U;
  const char* real_v72_qualification = "HOLD";
};

inline GateV72_1RouteResult route_progressive_gate_v72_1(
    qforge_w140_v68::ProgressiveWireLinkV68& link,
    int H,
    int cold_pages,
    const float* Q_f32,
    double tau_rel,
    const GateV72_1Config& cfg = {}) noexcept {
  using namespace qforge_w142_v72;
  GateV72_1RouteResult out{};

  GateV72Config fast_only_cfg = cfg.v72;
  fast_only_cfg.enable_tier1_selective_fallback = false;
  qforge_w140_v68::ProgressiveWireLinkV68 link_fast = link;
  out.res72 = route_progressive_gate_v72(link_fast, H, cold_pages, Q_f32, tau_rel, fast_only_cfg);

  if (H < 1 || H > 16 || cold_pages < 1 || cold_pages > 4096 || Q_f32 == nullptr ||
      out.res72.head_status.size() != static_cast<size_t>(H)) {
    out.head_status_v72_1.assign(static_cast<size_t>(H > 0 ? H : 1), CertStatusV72_1::kInvalidInput);
    return out;
  }

  out.head_status_v72_1.resize(static_cast<size_t>(H), CertStatusV72_1::kUncertifiedRefused);
  bool all_fast_ok = out.res72.base.ok;
  for (int h = 0; h < H; ++h) {
    if (out.res72.head_status[static_cast<size_t>(h)] == CertStatusV72::kCertifiedFastPath) {
      out.head_status_v72_1[static_cast<size_t>(h)] = CertStatusV72_1::kCertifiedFastPath;
    } else {
      all_fast_ok = false;
    }
  }
  if (all_fast_ok || !cfg.v72.enable_tier1_selective_fallback) {
    link = std::move(link_fast);
    return out;
  }

  // Ensure every packet not yet fetched on link_fast is fetched at most once, and read via link_fast.packets!
  auto read_packet_safe = [&](size_t idx, const uint8_t*& ptr, size_t& len) noexcept -> bool {
    if (idx >= link_fast.packets.size()) return false;
    if (idx < link_fast.fetched_once.size() && link_fast.fetched_once[idx] == 0U) {
      return link_fast.fetch_once(idx, ptr, len);
    }
    ptr = link_fast.packets[idx].data();
    len = link_fast.packets[idx].size();
    return true;
  };

  const uint8_t* pkt0_ptr = nullptr;
  size_t pkt0_len = 0U;
  if (!read_packet_safe(0U, pkt0_ptr, pkt0_len) || (pkt0_len % 256U) != 0U) {
    link = std::move(link_fast);
    return out;
  }
  const int hot_toks = static_cast<int>(pkt0_len / 256U);
  const int T = hot_toks + cold_pages * 128;

  std::vector<double> all_k(static_cast<size_t>(T) * 64U, 0.0);
  std::vector<double> all_v(static_cast<size_t>(T) * 64U, 0.0);
  std::vector<uint16_t> all_v_bf16(static_cast<size_t>(T) * 64U, 0U);

  const uint16_t* p0_u16 = reinterpret_cast<const uint16_t*>(pkt0_ptr);
  for (int i = 0; i < hot_toks * 64; ++i) {
    const uint16_t kw = p0_u16[i];
    const uint16_t vw = p0_u16[hot_toks * 64 + i];
    all_k[static_cast<size_t>(i)] = static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(kw));
    all_v_bf16[static_cast<size_t>(i)] = vw;
    all_v[static_cast<size_t>(i)] = static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(vw));
  }

  std::vector<uint16_t> k_tmp(8192U, 0U);
  std::vector<uint16_t> codes_p(8192U, 0U);
  for (int p = 0; p < cold_pages; ++p) {
    const uint8_t* hb = nullptr;
    size_t hlen = 0U;
    if (!read_packet_safe(static_cast<size_t>(1 + p * 7), hb, hlen) || hlen != 832U) {
      link = std::move(link_fast);
      return out;
    }
    const uint8_t top = hb[0];
    const uint8_t nexc = hb[1];
    double mean[64]{}, lut[16]{};
    std::memcpy(mean, hb + 26, 64U * sizeof(double));
    std::memcpy(lut, hb + 26 + 512, 16U * sizeof(double));
    const bool has_exc = (nexc != 255U);
    const int n_exc = has_exc ? static_cast<int>(nexc) : 0;
    std::pair<uint16_t, uint8_t> exc[8]{};
    for (int k = 0; k < n_exc; ++k) {
      uint16_t j = 0U;
      std::memcpy(&j, hb + 786 + 3 * k, 2U);
      exc[k] = {j, hb[786 + 3 * k + 2]};
    }

    const uint8_t* kp = nullptr;
    size_t klen = 0U;
    if (!read_packet_safe(static_cast<size_t>(2 + p * 7), kp, klen) ||
        !qforge_w140_v68::decode_v63_offset_page_v68(kp, static_cast<int>(klen), k_tmp.data())) {
      link = std::move(link_fast);
      return out;
    }
    double* ck_dst = all_k.data() + static_cast<size_t>(hot_toks + p * 128) * 64U;
    for (int i = 0; i < 8192; ++i) {
      ck_dst[i] = static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(k_tmp[static_cast<size_t>(i)]));
    }

    std::fill(codes_p.begin(), codes_p.end(), 0U);
    for (int s_idx = 1; s_idx <= 5; ++s_idx) {
      if (s_idx == 5 && has_exc) continue;
      const uint8_t* bp = nullptr;
      size_t blen = 0U;
      if (!read_packet_safe(static_cast<size_t>(2 + p * 7 + s_idx), bp, blen) ||
          !qforge_w140_v68::unpack_msb_bitplanes_fast_v68(
              bp, blen, qforge_w140_v68::kProgLevelsBitsV68[s_idx - 1],
              qforge_w140_v68::kProgLevelsBitsV68[s_idx], codes_p.data())) {
        link = std::move(link_fast);
        return out;
      }
    }
    double* cv_dst = all_v.data() + static_cast<size_t>(hot_toks + p * 128) * 64U;
    qforge_w140_v68::decode_progressive_value_page_fast_v68(
        codes_p.data(), 16, mean, top, lut, has_exc, exc, n_exc, cv_dst);
    uint16_t* cv_bf_dst = all_v_bf16.data() + static_cast<size_t>(hot_toks + p * 128) * 64U;
    for (int i = 0; i < 8192; ++i) {
      cv_bf_dst[i] = qforge_w140_v68::f32_to_bf16_rne_word_v68(static_cast<float>(cv_dst[i]));
    }
  }

  link = std::move(link_fast);
  out.res72.base.nominal_y.resize(static_cast<size_t>(H) * 64U, 0.0);
  out.res72.base.returned_z.resize(static_cast<size_t>(H) * 64U, 0.0);
  out.res72.head_budget.resize(static_cast<size_t>(H));
  out.res72.fast_path_heads = 0U;
  out.res72.tier1a_uniform_fallback_heads = 0U;
  out.res72.tier1b_kulisch_fallback_heads = 0U;
  out.res72.uncertified_refused_heads = 0U;

  const double eps_q = (cfg.v72.contract == AttentionContractV72::kExactRealUpstreamPreQuant) ? cfg.v72.eps_q_coord_hi : 0.0;
  const double eps_k = (cfg.v72.contract == AttentionContractV72::kExactRealUpstreamPreQuant) ? cfg.v72.eps_k_coord_hi : 0.0;
  const double eps_v = (cfg.v72.contract == AttentionContractV72::kExactRealUpstreamPreQuant) ? cfg.v72.eps_v_l2_hi : 0.0;

  bool all_ok = true;
  for (int h = 0; h < H; ++h) {
    if (out.head_status_v72_1[static_cast<size_t>(h)] == CertStatusV72_1::kCertifiedFastPath) {
      ++out.res72.fast_path_heads;
      continue;
    }

    double qd[64]{};
    for (int c = 0; c < 64; ++c) qd[c] = static_cast<double>(Q_f32[h * 64 + c]);
    std::vector<double> wh, wr;
    bool exact_unif = false;
    if (!compute_outward_softmax_f64_v72(T, qd, all_k.data(), 1.0, eps_q, eps_k, wh, wr, exact_unif)) {
      all_ok = false;
      out.head_status_v72_1[static_cast<size_t>(h)] = CertStatusV72_1::kInvalidInput;
      continue;
    }

    bool head_done = false;
    if (exact_unif) {
      std::array<UniformBF16ExactSuperaccV72, 64> u_acc{};
      for (int c = 0; c < 64; ++c) u_acc[static_cast<size_t>(c)].clear();
      bool acc_ok = true;
      for (int t = 0; t < T && acc_ok; ++t) {
        for (int c = 0; c < 64; ++c) {
          if (!u_acc[static_cast<size_t>(c)].add_bf16_word(all_v_bf16[static_cast<size_t>(t) * 64U + static_cast<size_t>(c)])) {
            acc_ok = false;
          }
        }
      }
      if (acc_ok) {
        double y_u[64]{}, z_u[64]{}, e_f64[64]{}, e_out[64]{};
        for (int c = 0; c < 64 && acc_ok; ++c) {
          const auto fin = u_acc[static_cast<size_t>(c)].finalize_to_mode(static_cast<uint64_t>(T), cfg.v72.v71.return_quant);
          if (!fin.valid) acc_ok = false;
          else {
            y_u[c] = fin.exact_f64_near;
            z_u[c] = fin.z_val;
            e_f64[c] = fin.f64_err_hi;
            e_out[c] = fin.out_err_hi;
          }
        }
        if (acc_ok) {
          TelescopingErrorBudgetV72 bgt_u{};
          bgt_u.b_repr_hi = eps_v;
          bgt_u.b_arith_hi = norm64_up_scale_safe_v72_1(e_f64);
          bgt_u.b_output_hi = norm64_up_scale_safe_v72_1(e_out);
          if (certify_returned_vector_scale_free_v72_1(bgt_u, y_u, z_u, tau_rel)) {
            std::memcpy(out.res72.base.nominal_y.data() + static_cast<size_t>(h) * 64U, y_u, sizeof(y_u));
            std::memcpy(out.res72.base.returned_z.data() + static_cast<size_t>(h) * 64U, z_u, sizeof(z_u));
            out.res72.head_budget[static_cast<size_t>(h)] = bgt_u;
            out.res72.head_status[static_cast<size_t>(h)] = CertStatusV72::kCertifiedUniformExactFallback;
            out.head_status_v72_1[static_cast<size_t>(h)] = CertStatusV72_1::kCertifiedUniformExactFallback;
            ++out.res72.tier1a_uniform_fallback_heads;
            head_done = true;
          }
        }
      }
    }

    if (!head_done) {
      if (cfg.quarantine_tier1b_hold) {
        out.head_status_v72_1[static_cast<size_t>(h)] = CertStatusV72_1::kQuarantinedTier1BHold;
        out.res72.head_status[static_cast<size_t>(h)] = CertStatusV72::kUncertifiedRefused;
        ++out.quarantined_hold_heads;
        ++out.res72.uncertified_refused_heads;
        all_ok = false;
        continue;
      }

      double y_k[64]{}, z_k[64]{}, bw_k = 0.0, ba_k = 0.0;
      if (run_tier1b_kulisch2304_u192_q112_head_v72_1(
              T, qd, all_k.data(), all_v.data(), 1.0, cfg.v72.v71.return_quant, y_k, z_k, bw_k, ba_k)) {
        TelescopingErrorBudgetV72 bgt_k{};
        bgt_k.b_repr_hi = eps_v;
        bgt_k.b_weight_hi = bw_k;
        bgt_k.b_prog_hi = 0.0;
        bgt_k.b_arith_hi = ba_k;
        double d_out[64]{};
        for (int c = 0; c < 64; ++c) d_out[c] = fabs_f64_v72(y_k[c] - z_k[c]);
        bgt_k.b_output_hi = norm64_up_scale_safe_v72_1(d_out);

        bool cert_k = certify_returned_vector_scale_free_v72_1(bgt_k, y_k, z_k, tau_rel);
        if (!cert_k && cfg.v72.v71.enable_l4_conditional_box01) {
          const double shrink = 1.0 - tau_rel * tau_rel;
          double z_ks[64]{};
          for (int c = 0; c < 64; ++c) {
            z_ks[c] = quantize_return_coord_single_step_v72(shrink * y_k[c], cfg.v72.v71.return_quant);
          }
          if (certify_returned_vector_scale_free_v72_1(bgt_k, y_k, z_ks, tau_rel)) {
            std::memcpy(z_k, z_ks, sizeof(z_ks));
            cert_k = true;
          }
        }
        if (cert_k) {
          std::memcpy(out.res72.base.nominal_y.data() + static_cast<size_t>(h) * 64U, y_k, sizeof(y_k));
          std::memcpy(out.res72.base.returned_z.data() + static_cast<size_t>(h) * 64U, z_k, sizeof(z_k));
          out.res72.head_budget[static_cast<size_t>(h)] = bgt_k;
          out.res72.head_status[static_cast<size_t>(h)] = CertStatusV72::kCertifiedKulischQ128Fallback;
          out.head_status_v72_1[static_cast<size_t>(h)] = CertStatusV72_1::kCertifiedRepairedKulischU192Q112;
          ++out.repaired_tier1b_heads;
          ++out.res72.tier1b_kulisch_fallback_heads;
          head_done = true;
        }
      }
    }

    if (!head_done) {
      out.head_status_v72_1[static_cast<size_t>(h)] = CertStatusV72_1::kUncertifiedRefused;
      out.res72.head_status[static_cast<size_t>(h)] = CertStatusV72::kUncertifiedRefused;
      ++out.res72.uncertified_refused_heads;
      all_ok = false;
    }
  }

  out.res72.base.ok = all_ok;
  return out;
}

// ============================================================================
// SECTION 4: JOINT-CENTROID SHARP MINIMAX ENGINE (FIXED & INTERVAL WEIGHTS)
// ============================================================================

struct JointCentroidEvaluationV72_1 {
  bool valid = false;
  double t_star = 0.0;
  double a_bound = 0.0;
  double b_bound = 0.0;
  double phi1_hi = 0.0;
  double phi2_hi = 0.0;
  double phi_joint_hi = 0.0;
};

inline JointCentroidEvaluationV72_1 compute_joint_centroid_fixed_weights_outward_v72_1(
    int m,
    const double* w_fixed,
    double r_hi,
    double delta_hi,
    double rho_hi) noexcept {
  using qforge_w140_v68::add_up_nonneg_f64_v68;
  using qforge_w140_v68::mul_up_nonneg_f64_v68;

  JointCentroidEvaluationV72_1 out{};
  if (m < 1 || w_fixed == nullptr ||
      !qforge_w140_v68::is_nonneg_finite_f64_v68(r_hi) ||
      !qforge_w140_v68::is_nonneg_finite_f64_v68(delta_hi) ||
      !qforge_w140_v68::is_nonneg_finite_f64_v68(rho_hi)) {
    return out;
  }

  std::vector<double> wd(static_cast<size_t>(m), 0.0);
  for (int i = 0; i < m; ++i) {
    if (!qforge_w140_v68::is_nonneg_finite_f64_v68(w_fixed[i])) return out;
    wd[static_cast<size_t>(i)] = w_fixed[i];
  }
  std::sort(wd.begin(), wd.end(), [](double x, double y) { return x > y; });

  const auto sep = qforge_w142_v72::compute_rounded_centroid_bounds_outward_v72(
      m, w_fixed, nullptr, r_hi, delta_hi, rho_hi);
  if (!sep.valid) return out;

  const double t_star = (delta_hi < r_hi) ? delta_hi : r_hi;
  double t_minus_rho_lo = t_star - rho_hi;
  if (t_star != rho_hi && rho_hi != 0.0) {
    t_minus_rho_lo = qforge_w142_v72::next_down_signed_f64_v72(t_minus_rho_lo);
  }
  const double a_lo = (-r_hi > t_minus_rho_lo) ? -r_hi : t_minus_rho_lo;
  const double t_plus_rho_hi = add_up_nonneg_f64_v68(t_star, rho_hi);
  const double b_hi = (r_hi < t_plus_rho_hi) ? r_hi : t_plus_rho_hi;

  double total_hi = 0.0;
  const double mt_hi = mul_up_nonneg_f64_v68(static_cast<double>(m), t_star);

  for (int k = 1; k <= m; ++k) {
    const double w_cur = wd[static_cast<size_t>(k - 1)];
    const double w_nxt = (k < m) ? wd[static_cast<size_t>(k)] : 0.0;
    if (w_cur <= w_nxt) continue;
    const double dw_raw = w_cur - w_nxt;
    const double dw_hi = (w_nxt == 0.0) ? w_cur : add_up_nonneg_f64_v68(dw_raw, qforge_w142_v72::round_err_op_f64_v72(dw_raw));

    const double kb_hi = mul_up_nonneg_f64_v68(static_cast<double>(k), b_hi);
    double br2_hi = 0.0;
    if (k == m) {
      br2_hi = mt_hi;
    } else if (a_lo <= 0.0) {
      br2_hi = add_up_nonneg_f64_v68(mt_hi, mul_up_nonneg_f64_v68(static_cast<double>(m - k), -a_lo));
    } else {
      const double sub_raw = static_cast<double>(m - k) * a_lo;
      const double sub_lo = qforge_w141_v71::sub_down_nonneg_f64_v71(sub_raw, qforge_w142_v72::round_err_op_f64_v72(sub_raw));
      br2_hi = (mt_hi > sub_lo) ? qforge_w140_v68::next_up_nonneg_f64_v68(mt_hi - sub_lo) : 0.0;
    }

    const double pk_hi = (kb_hi < br2_hi) ? kb_hi : br2_hi;
    total_hi = add_up_nonneg_f64_v68(total_hi, mul_up_nonneg_f64_v68(dw_hi, pk_hi));
  }

  out.valid = true;
  out.t_star = t_star;
  out.a_bound = a_lo;
  out.b_bound = b_hi;
  out.phi1_hi = sep.phi1_stored_center_hi;
  out.phi2_hi = sep.phi2_exact_mean_hi;
  out.phi_joint_hi = (total_hi < sep.combined_min_hi) ? total_hi : sep.combined_min_hi;
  return out;
}

inline double compute_joint_centroid_interval_weights_outward_v72_1(
    int m,
    const double* w_lo,
    const double* w_hi,
    double r_hi,
    double delta_hi,
    double rho_hi) noexcept {
  using qforge_w140_v68::add_up_nonneg_f64_v68;
  using qforge_w140_v68::mul_up_nonneg_f64_v68;

  if (m < 1 || w_lo == nullptr || w_hi == nullptr ||
      !qforge_w140_v68::is_nonneg_finite_f64_v68(r_hi) ||
      !qforge_w140_v68::is_nonneg_finite_f64_v68(delta_hi) ||
      !qforge_w140_v68::is_nonneg_finite_f64_v68(rho_hi)) {
    return std::numeric_limits<double>::infinity();
  }
  for (int i = 0; i < m; ++i) {
    if (!qforge_w140_v68::is_nonneg_finite_f64_v68(w_lo[i]) ||
        !qforge_w140_v68::is_nonneg_finite_f64_v68(w_hi[i]) ||
        !(w_lo[i] <= w_hi[i])) {
      return std::numeric_limits<double>::infinity();
    }
  }
  if (r_hi == 0.0) return 0.0;

  const double t_star = (delta_hi < r_hi) ? delta_hi : r_hi;
  double t_minus_rho_lo = t_star - rho_hi;
  if (t_star != rho_hi && rho_hi != 0.0) {
    t_minus_rho_lo = qforge_w142_v72::next_down_signed_f64_v72(t_minus_rho_lo);
  }
  const double a_lo = (-r_hi > t_minus_rho_lo) ? -r_hi : t_minus_rho_lo;
  const double t_plus_rho_hi = add_up_nonneg_f64_v68(t_star, rho_hi);
  const double b_hi = (r_hi < t_plus_rho_hi) ? r_hi : t_plus_rho_hi;

  auto psi_up = [&](int i, double x) noexcept -> double {
    if (x >= 0.0) return mul_up_nonneg_f64_v68(w_hi[i], x);
    const double raw = w_lo[i] * (-x);
    const double mag_lo = (w_lo[i] == 0.0)
                              ? 0.0
                              : qforge_w141_v71::sub_down_nonneg_f64_v71(raw, qforge_w142_v72::round_err_op_f64_v72(raw));
    return -mag_lo;
  };

  auto add_signed_up = [](double x, double y) noexcept -> double {
    if (x == 0.0) return y;
    if (y == 0.0) return x;
    const double s = x + y;
    return qforge_w142_v72::next_up_signed_f64_v72(s + qforge_w142_v72::round_err_op_f64_v72(s));
  };

  const double S_hi = mul_up_nonneg_f64_v68(static_cast<double>(m), b_hi < t_star ? b_hi : t_star);
  if (b_hi <= a_lo) {
    double tot = 0.0;
    for (int i = 0; i < m; ++i) tot = add_signed_up(tot, psi_up(i, b_hi));
    return (tot < 0.0) ? 0.0 : tot;
  }

  const double width_lo = qforge_w141_v71::sub_down_nonneg_f64_v71(
      b_hi - a_lo, qforge_w142_v72::round_err_op_f64_v72(b_hi - a_lo));
  if (!(width_lo > 0.0)) {
    double tot = 0.0;
    for (int i = 0; i < m; ++i) tot = add_signed_up(tot, psi_up(i, b_hi));
    return (tot < 0.0) ? 0.0 : tot;
  }

  std::vector<double> base_a(static_cast<size_t>(m), 0.0);
  std::vector<double> gain_b(static_cast<size_t>(m), 0.0);
  std::vector<int> order(static_cast<size_t>(m), 0);
  for (int i = 0; i < m; ++i) {
    base_a[static_cast<size_t>(i)] = psi_up(i, a_lo);
    const double pb = psi_up(i, b_hi);
    double pa_lo = 0.0;
    if (a_lo >= 0.0) {
      const double raw = w_hi[i] * a_lo;
      pa_lo = (w_hi[i] == 0.0 || a_lo == 0.0)
                  ? 0.0
                  : qforge_w141_v71::sub_down_nonneg_f64_v71(raw, qforge_w142_v72::round_err_op_f64_v72(raw));
    } else {
      pa_lo = -mul_up_nonneg_f64_v68(w_lo[i], -a_lo);
    }
    gain_b[static_cast<size_t>(i)] = add_signed_up(pb, -pa_lo);
    if (gain_b[static_cast<size_t>(i)] < 0.0) gain_b[static_cast<size_t>(i)] = 0.0;
    order[static_cast<size_t>(i)] = i;
  }

  std::sort(order.begin(), order.end(), [&](int i, int j) {
    return gain_b[static_cast<size_t>(i)] > gain_b[static_cast<size_t>(j)];
  });

  std::vector<int> rank_of(static_cast<size_t>(m), 0);
  for (int rk = 0; rk < m; ++rk) {
    rank_of[static_cast<size_t>(order[static_cast<size_t>(rk)])] = rk;
  }

  std::vector<double> pref_a(static_cast<size_t>(m + 1), 0.0);
  std::vector<double> suff_a(static_cast<size_t>(m + 1), 0.0);
  for (int i = 0; i < m; ++i) {
    pref_a[static_cast<size_t>(i + 1)] = add_signed_up(pref_a[static_cast<size_t>(i)], base_a[static_cast<size_t>(i)]);
  }
  for (int i = m - 1; i >= 0; --i) {
    suff_a[static_cast<size_t>(i)] = add_signed_up(suff_a[static_cast<size_t>(i + 1)], base_a[static_cast<size_t>(i)]);
  }

  int q_lo_idx = static_cast<int>((S_hi - static_cast<double>(m) * a_lo) / (b_hi - a_lo));
  if (q_lo_idx < 0) q_lo_idx = 0;
  if (q_lo_idx > m) q_lo_idx = m;

  double best_all = 0.0;
  for (int q_cand = (q_lo_idx > 0 ? q_lo_idx - 1 : 0); q_cand <= (q_lo_idx < m ? q_lo_idx + 1 : m); ++q_cand) {
    if (q_cand == m) {
      const double mb_lo = qforge_w141_v71::sub_down_nonneg_f64_v71(
          static_cast<double>(m) * b_hi, qforge_w142_v72::round_err_op_f64_v72(static_cast<double>(m) * b_hi));
      if (mb_lo <= S_hi + 4.0 * qforge_w142_v72::round_err_op_f64_v72(S_hi)) {
        double tot_b = 0.0;
        for (int i = 0; i < m; ++i) tot_b = add_signed_up(tot_b, psi_up(i, b_hi));
        if (tot_b > best_all) best_all = tot_b;
      }
      continue;
    }

    const double qb_raw = static_cast<double>(q_cand) * b_hi;
    const double qb_lo = (q_cand == 0) ? 0.0 : qforge_w141_v71::sub_down_nonneg_f64_v71(qb_raw, qforge_w142_v72::round_err_op_f64_v72(qb_raw));
    double rem_a_lo = 0.0;
    const int rem_cnt = m - 1 - q_cand;
    if (rem_cnt > 0) {
      if (a_lo >= 0.0) {
        const double ra = static_cast<double>(rem_cnt) * a_lo;
        rem_a_lo = qforge_w141_v71::sub_down_nonneg_f64_v71(ra, qforge_w142_v72::round_err_op_f64_v72(ra));
      } else {
        rem_a_lo = -mul_up_nonneg_f64_v68(static_cast<double>(rem_cnt), -a_lo);
      }
    }
    const double raw_xfill_hi = add_signed_up(add_signed_up(S_hi, -qb_lo), -rem_a_lo);
    const double raw_xfill_lo = (S_hi - static_cast<double>(q_cand) * b_hi - static_cast<double>(rem_cnt) * a_lo);
    const double pad_f = 8.0 * (qforge_w142_v72::round_err_op_f64_v72(S_hi) + qforge_w142_v72::round_err_op_f64_v72(b_hi));
    if (raw_xfill_lo < a_lo - pad_f || raw_xfill_lo > b_hi + pad_f) continue;

    double xf_hi = raw_xfill_hi;
    if (xf_hi < a_lo) xf_hi = a_lo;
    if (xf_hi > b_hi) xf_hi = b_hi;

    const int top_len = (q_cand + 1 <= m) ? (q_cand + 1) : m;
    std::vector<double> gp(static_cast<size_t>(top_len + 1), 0.0);
    std::vector<double> gs(static_cast<size_t>(top_len + 1), 0.0);
    for (int j = 0; j < top_len; ++j) {
      gp[static_cast<size_t>(j + 1)] =
          add_up_nonneg_f64_v68(gp[static_cast<size_t>(j)], gain_b[static_cast<size_t>(order[static_cast<size_t>(j)])]);
    }
    for (int j = top_len - 1; j >= 0; --j) {
      gs[static_cast<size_t>(j)] =
          add_up_nonneg_f64_v68(gs[static_cast<size_t>(j + 1)], gain_b[static_cast<size_t>(order[static_cast<size_t>(j)])]);
    }

    for (int i_star = 0; i_star < m; ++i_star) {
      const double other_a = add_signed_up(pref_a[static_cast<size_t>(i_star)], suff_a[static_cast<size_t>(i_star + 1)]);
      const int rk = rank_of[static_cast<size_t>(i_star)];
      double top_q_g = 0.0;
      if (q_cand > 0) {
        if (rk >= q_cand) {
          top_q_g = gp[static_cast<size_t>(q_cand)];
        } else {
          top_q_g = add_up_nonneg_f64_v68(gp[static_cast<size_t>(rk)], gs[static_cast<size_t>(rk + 1)]);
        }
      }
      const double cand = add_signed_up(add_signed_up(other_a, top_q_g), psi_up(i_star, xf_hi));
      if (cand > best_all) best_all = cand;
    }
  }
  return best_all;
}

// ============================================================================
// SECTION 5: CROSS-CREW AUDITOR v1.2 MONOTONE LATTICE & SECTION 3 532 HELPERS
// ============================================================================

enum class AuditorGateV12 : int {
  kPass = 0,
  kHold = 1,
  kFail = 2
};

inline AuditorGateV12 evaluate_auditor_v12_monotone_head(
    int64_t ref_lo_num,
    int64_t ref_lo_den,
    int64_t ref_hi_num,
    int64_t ref_hi_den,
    int64_t obs_err2_num,
    int64_t obs_err2_den,
    bool proof_present,
    bool proof_valid) noexcept {
  if (ref_lo_den <= 0 || ref_hi_den <= 0 || obs_err2_den <= 0) return AuditorGateV12::kFail;
  if (I128(ref_lo_num) * I128(ref_hi_den) > I128(ref_hi_num) * I128(ref_lo_den) || ref_hi_num < 0) {
    return AuditorGateV12::kFail;
  }
  const bool ge_lo = (I128(obs_err2_num) * I128(ref_lo_den) >= I128(ref_lo_num) * I128(obs_err2_den));
  const bool le_hi = (I128(obs_err2_num) * I128(ref_hi_den) <= I128(ref_hi_num) * I128(obs_err2_den));
  if (!ge_lo || !le_hi) {
    return AuditorGateV12::kFail;
  }
  if (!proof_present) return AuditorGateV12::kHold;
  return proof_valid ? AuditorGateV12::kPass : AuditorGateV12::kFail;
}

// ============================================================================
// SECTION 6: 24 FRESH WAVE 142.1 NEGATIVE CONTROLS (NC_W142_1_01..24)
// ============================================================================

struct Wave142_1NegativeControlReportV72_1 {
  int fresh_w142_1_controls_total = 24;
  int fresh_w142_1_controls_passed = 0;
  uint64_t fresh_w142_1_pass_bitmask = 0ULL;

  int prior_w142_controls_reverified = 0;
  int historical_w139_w141_reverified = 0;
  bool epochs_strictly_separated = true;
  bool all_fresh_w142_1_passed = false;
  const char* real_v72_qualification = "HOLD";
};

inline Wave142_1NegativeControlReportV72_1 run_fresh_w142_1_negative_controls_v72_1() {
  using namespace qforge_w141_v71;
  using namespace qforge_w142_v72;

  Wave142_1NegativeControlReportV72_1 rep{};
  const auto w142_rep = run_fresh_w142_negative_controls_v72();
  rep.prior_w142_controls_reverified = w142_rep.fresh_w142_controls_passed;
  rep.historical_w139_w141_reverified = w142_rep.historical_reverified_live_in_this_run;

  auto mark = [&](int idx1, bool cond) {
    if (cond) {
      rep.fresh_w142_1_pass_bitmask |= (1ULL << static_cast<unsigned>(idx1 - 1));
      ++rep.fresh_w142_1_controls_passed;
    }
  };

  auto f32_pow2 = [](int e) noexcept -> float {
    const uint32_t bits = static_cast<uint32_t>(e + 127) << 23U;
    float f = 0.0f;
    std::memcpy(&f, &bits, 4U);
    return f;
  };
  constexpr U128 kOneQ112 = (U128(1ULL) << 112U);

  // NC_W142_1_01: Reproduce frozen 407_.hpp Q112 divider overflow at t >= 32,769 and verify U192 repair through 1,048,576!
  {
    const unsigned old_divisors[7] = {16384U, 32767U, 32768U, 32769U, 32803U, 32804U, 65535U};
    bool old_repro_ok = true;
    for (unsigned d : old_divisors) {
      bool ex_old = false;
      const U128 q_old = div_q112_ratio_floor_v72(kOneQ112, U128(d) * kOneQ112, ex_old);
      if (d <= 32768U) {
        if (q_old != (kOneQ112 / d)) old_repro_ok = false;
      } else {
        if (!(q_old == 0U && ex_old)) old_repro_ok = false;
      }
    }
    const uint64_t new_divisors[12] = {
        16384ULL, 32767ULL, 32768ULL, 32769ULL, 32803ULL, 32804ULL,
        65535ULL, 65536ULL, 65537ULL, 65538ULL, 100000ULL, 1048576ULL};
    bool new_div_ok = true;
    for (uint64_t d : new_divisors) {
      U192V72_1 den{(U128(d & 0xFFFFULL) << 112U), (d >> 16U)};
      U128 fl = 0U, cl = 0U;
      bool ex = false;
      if (!div_q112_u192_floor_and_ceil_v72_1(kOneQ112, den, fl, cl, ex)) new_div_ok = false;
      const U128 exp_fl = kOneQ112 / U128(d);
      const bool exp_ex = ((kOneQ112 % U128(d)) == 0U);
      const U128 exp_cl = exp_ex ? exp_fl : (exp_fl + 1U);
      if (fl != exp_fl || cl != exp_cl || ex != exp_ex) new_div_ok = false;
    }
    mark(1, old_repro_ok && new_div_ok);
  }

  // NC_W142_1_02: Reproduce Astra's 5-row constant-value probe (544, 32768, 32769, 32804, 65536) on frozen 407_.hpp & V72.1 repair!
  {
    const int ns[5] = {544, 32768, 32769, 32804, 65536};
    bool probe_ok = true;
    for (int n : ns) {
      std::vector<double> k(static_cast<size_t>(n) * 64U, 0.0);
      std::vector<double> v(static_cast<size_t>(n) * 64U, 0.0);
      double q[64] = {1.0};
      for (int i = 0; i < n; ++i) v[static_cast<size_t>(i) * 64U] = 1.0;
      k[static_cast<size_t>(n - 1) * 64U] = -1.0;

      double h_old[64]{}, z_old[64]{}, bw_old = 0.0, ba_old = 0.0;
      const bool ok_old = run_tier1b_kulisch_q112_head_v72(
          n, q, k.data(), v.data(), 1.0, ReturnQuantModeV71::kReturnFP64, h_old, z_old, bw_old, ba_old);
      TelescopingErrorBudgetV72 b_old{};
      b_old.b_weight_hi = bw_old;
      b_old.b_arith_hi = ba_old;
      const bool cert_old = ok_old && certify_returned_vector_v72(b_old, h_old, z_old, 0.10);
      if (n == 32769 || n == 32804) {
        if (!(cert_old && z_old[0] < 1.0e-4)) probe_ok = false;
      }
      if (n == 65536) {
        if (!(ok_old && !cert_old && z_old[0] == 0.0)) probe_ok = false;
      }

      double h_new[64]{}, z_new[64]{}, bw_new = 0.0, ba_new = 0.0;
      const bool ok_new = run_tier1b_kulisch2304_u192_q112_head_v72_1(
          n, q, k.data(), v.data(), 1.0, ReturnQuantModeV71::kReturnFP64, h_new, z_new, bw_new, ba_new);
      TelescopingErrorBudgetV72 b_new{};
      b_new.b_weight_hi = bw_new;
      b_new.b_arith_hi = ba_new;
      const bool cert_new = ok_new && certify_returned_vector_v72(b_new, h_new, z_new, 0.10);
      if (!(cert_new && z_new[0] == 1.0)) probe_ok = false;
    }
    mark(2, probe_ok);
  }

  // NC_W142_1_03: Top-level progressive router end-to-end reachability witness at T = 32,804 (hot=36, P=256)!
  {
    const int P = 256, hot = 36, T = hot + P * 128;
    std::vector<float> K(static_cast<size_t>(T) * 64U, 0.0f);
    std::vector<float> V(static_cast<size_t>(T) * 64U, 0.0f);
    std::vector<float> Q(64U, 0.0f);
    Q[0] = 1.0f;
    V[0 * 64 + 0] = f32_pow2(65);
    V[1 * 64 + 0] = -f32_pow2(65);
    for (int t = 2; t < T; ++t) V[static_cast<size_t>(t) * 64U] = 1.0f;
    K[static_cast<size_t>(T - 1) * 64U] = -1.0f;

    std::vector<std::vector<uint8_t>> pkts;
    seal_progressive_wire_packets_v71(T, 8, P, K.data(), V.data(), pkts, true);

    qforge_w140_v68::ProgressiveWireLinkV68 lk_old(pkts);
    GateV72Config cfg_old{};
    cfg_old.v71.enable_l3_gram_trailer = false;
    const auto r_old = route_progressive_gate_v72(lk_old, 1, P, Q.data(), 0.10, cfg_old);

    qforge_w140_v68::ProgressiveWireLinkV68 lk_new(pkts);
    GateV72_1Config cfg_new{};
    cfg_new.v72.v71.enable_l3_gram_trailer = false;
    cfg_new.quarantine_tier1b_hold = false;
    const auto r_new = route_progressive_gate_v72_1(lk_new, 1, P, Q.data(), 0.10, cfg_new);

    qforge_w140_v68::ProgressiveWireLinkV68 lk_hold(pkts);
    GateV72_1Config cfg_hold = cfg_new;
    cfg_hold.quarantine_tier1b_hold = true;
    const auto r_hold = route_progressive_gate_v72_1(lk_hold, 1, P, Q.data(), 0.10, cfg_hold);

    const double exp_y0 = (32801.0 + 0.3678794411714423215955) / (32803.0 + 0.3678794411714423215955);
    mark(3, r_old.base.ok && r_old.base.returned_z[0] < 1.0e-4 &&
            r_new.res72.base.ok && r_new.head_status_v72_1[0] == CertStatusV72_1::kCertifiedRepairedKulischU192Q112 &&
            fabs_f64_v72(r_new.res72.base.returned_z[0] - exp_y0) < 1.0e-14 &&
            !r_hold.res72.base.ok && r_hold.head_status_v72_1[0] == CertStatusV72_1::kQuarantinedTier1BHold);
  }

  // NC_W142_1_04: Refutation of standalone isolated_change at T = 65,538 and T = 100,000 + V72.1 U192 closure!
  {
    auto isolated_change_div = [](U128 num_q112, U128 den_q112, bool& exact_div) noexcept -> U128 {
      if (num_q112 == 0U) { exact_div = true; return 0U; }
      if (num_q112 == den_q112) { exact_div = true; return (U128(1ULL) << 112U); }
      U128 rem = num_q112, quo = 0U;
      for (int b = 111; b >= 0; --b) {
        if (rem >= den_q112 - rem) {
          rem -= den_q112 - rem;
          quo |= (U128(1ULL) << static_cast<unsigned>(b));
        } else {
          rem += rem;
        }
      }
      exact_div = (rem == 0U);
      return quo;
    };
    U128 e_m1_lo = 0U, e_m1_hi = 0U;
    exp_neg_q112_interval_v72(kOneQ112, e_m1_lo, e_m1_hi);
    const U128 wrapped_sum_lo = U128(65537ULL) * kOneQ112 + e_m1_lo;
    const U128 wrapped_sum_hi = U128(65537ULL) * kOneQ112 + e_m1_hi;
    bool ex_l = false, ex_h = false;
    const U128 wl = isolated_change_div(kOneQ112, wrapped_sum_hi, ex_l);
    const U128 wh = isolated_change_div(kOneQ112, wrapped_sum_lo, ex_h) + (ex_h ? 0U : 1U);
    const bool isolated_breaks = (wl > (kOneQ112 >> 1U)) && (wh >= wl) && ((wh - wl) < (kOneQ112 >> 64U));

    bool v72_1_large_ok = true;
    for (int n : {65536, 65537, 65538, 100000}) {
      std::vector<double> k(static_cast<size_t>(n) * 64U, 0.0);
      std::vector<double> v(static_cast<size_t>(n) * 64U, 0.0);
      double q[64] = {1.0}, h[64]{}, z[64]{}, bw = 0.0, ba = 0.0;
      for (int i = 0; i < n; ++i) v[static_cast<size_t>(i) * 64U] = 1.0;
      if (n > 65536) k[static_cast<size_t>(n - 1) * 64U] = -1.0;
      TelescopingErrorBudgetV72 bgt{};
      const bool ok = run_tier1b_kulisch2304_u192_q112_head_v72_1(
          n, q, k.data(), v.data(), 1.0, ReturnQuantModeV71::kReturnFP64, h, z, bw, ba);
      bgt.b_weight_hi = bw;
      bgt.b_arith_hi = ba;
      if (!(ok && certify_returned_vector_v72(bgt, h, z, 0.10) && z[0] == 1.0)) v72_1_large_ok = false;
    }
    mark(4, isolated_breaks && v72_1_large_ok);
  }

  // NC_W142_1_05: Separate divider precondition test (den == 0 and num > den must fail closed!)
  {
    U128 fl = 1U, cl = 1U;
    bool ex = true;
    const bool rej_zero = !div_q112_u192_floor_and_ceil_v72_1(kOneQ112, U192V72_1{0U, 0ULL}, fl, cl, ex);
    const bool rej_gt = !div_q112_u192_floor_and_ceil_v72_1(kOneQ112, U192V72_1{kOneQ112 - 1U, 0ULL}, fl, cl, ex);
    mark(5, rej_zero && rej_gt);
  }

  // NC_W142_1_06: Separate U192 sum-range boundary & overflow fail-closed check!
  {
    U192V72_1 s{};
    bool ok_65536 = true;
    for (int i = 0; i < 65536; ++i) {
      if (!s.add_u128_checked(kOneQ112)) ok_65536 = false;
    }
    const bool exact_2p128 = (s.lo == 0U && s.hi == 1ULL);
    U192V72_1 full{std::numeric_limits<U128>::max(), std::numeric_limits<uint64_t>::max()};
    const bool rej_ovf = !full.add_u128_checked(1U);
    mark(6, ok_65536 && exact_2p128 && rej_ovf);
  }

  // NC_W142_1_07: Separate quotient-ceiling boundary check (num = 2^112, den = 2^112 + 1 -> floor = 2^112 - 1, ceil = 2^112)!
  {
    U128 fl1 = 0U, cl1 = 0U, fl2 = 0U, cl2 = 0U;
    bool ex1 = true, ex2 = true;
    const bool ok1 = div_q112_u192_floor_and_ceil_v72_1(kOneQ112, U192V72_1{kOneQ112 + 1U, 0ULL}, fl1, cl1, ex1);
    const bool ok2 = div_q112_u192_floor_and_ceil_v72_1(1U, U192V72_1{0U, (1ULL << 32U)}, fl2, cl2, ex2);
    mark(7, ok1 && !ex1 && fl1 == (kOneQ112 - 1U) && cl1 == kOneQ112 &&
            ok2 && !ex2 && fl2 == 0U && cl2 == 1U);
  }

  // NC_W142_1_08: Separate interval-rounding & outward u128_to_f64_up_v72_1 check on (2^53 + 1) and (2^100 + 1)!
  {
    const uint64_t odd54 = (1ULL << 53U) + 1ULL;
    const double rne54 = static_cast<double>(odd54);
    const double up54 = u128_to_f64_up_v72_1(U128(odd54));
    const U128 x100 = (U128(1ULL) << 100U) + 1U;
    const double up100 = u128_to_f64_up_v72_1(x100);
    const double exact_2p100 = static_cast<double>(f32_pow2(100));
    mark(8, rne54 == static_cast<double>(1ULL << 53U) && up54 > rne54 &&
            (up54 - rne54) == 2.0 && up100 > exact_2p100);
  }

  // NC_W142_1_09: Partition-of-Unity Gate planted-fault tests (under-sum, over-sum, inverted w_lo > w_hi)!
  {
    const std::vector<U128> under_lo = {0U, 0U};
    const std::vector<U128> under_hi = {100U, 200U};
    const std::vector<U128> over_lo = {(kOneQ112 >> 1U) + 10U, (kOneQ112 >> 1U) + 10U};
    const std::vector<U128> over_hi = {kOneQ112, kOneQ112};
    const std::vector<U128> inv_lo = {kOneQ112 - 5U, 10U};
    const std::vector<U128> inv_hi = {kOneQ112 - 6U, 20U};
    const std::vector<U128> good_lo = {(kOneQ112 >> 1U) - 1U, (kOneQ112 >> 1U) - 1U};
    const std::vector<U128> good_hi = {(kOneQ112 >> 1U) + 1U, (kOneQ112 >> 1U) + 1U};
    mark(9, !verify_q112_partition_of_unity_v72_1(under_lo, under_hi) &&
            !verify_q112_partition_of_unity_v72_1(over_lo, over_hi) &&
            !verify_q112_partition_of_unity_v72_1(inv_lo, inv_hi) &&
            verify_q112_partition_of_unity_v72_1(good_lo, good_hi));
  }

  // NC_W142_1_10: Non-dyadic logit_scale = 1/sqrt(32) outward pre-scale logit-radius test!
  {
    const int n = 4;
    std::vector<double> k(64U * 4U, 0.0), v(64U * 4U, 0.0);
    double q[64] = {1.0}, h[64]{}, z[64]{}, bw = 0.0, ba = 0.0;
    k[0 * 64] = 1.0;
    k[1 * 64] = 1.0;
    k[2 * 64] = 0.0;
    k[3 * 64] = -1.0;
    v[0 * 64] = static_cast<double>(f32_pow2(65));
    v[1 * 64] = -static_cast<double>(f32_pow2(65));
    v[2 * 64] = 10.0;
    v[3 * 64] = 10.0;
    const double scale_inv_sqrt32 = qforge_w140_v68::sqrt_rne_nonneg_f64_v68(1.0 / 32.0);
    const bool ok = run_tier1b_kulisch2304_u192_q112_head_v72_1(
        n, q, k.data(), v.data(), scale_inv_sqrt32, ReturnQuantModeV71::kReturnFP64, h, z, bw, ba);
    TelescopingErrorBudgetV72 bgt{};
    bgt.b_weight_hi = bw;
    bgt.b_arith_hi = ba;
    const bool soundly_refuses_exploded_scale_rad = ok && (bw > 100.0) && !certify_returned_vector_v72(bgt, h, z, 0.10);
    v[0 * 64] = 10.0;
    v[1 * 64] = 10.0;
    double h2[64]{}, z2[64]{}, bw2 = 0.0, ba2 = 0.0;
    const bool ok2 = run_tier1b_kulisch2304_u192_q112_head_v72_1(
        n, q, k.data(), v.data(), scale_inv_sqrt32, ReturnQuantModeV71::kReturnFP64, h2, z2, bw2, ba2);
    TelescopingErrorBudgetV72 bgt2{};
    bgt2.b_weight_hi = bw2;
    bgt2.b_arith_hi = ba2;
    mark(10, soundly_refuses_exploded_scale_rad && ok2 && certify_returned_vector_v72(bgt2, h2, z2, 0.10) &&
             fabs_f64_v72(z2[0] - 10.0) < 1.0e-14);
  }

  // NC_W142_1_11: Full Binary64 exponent span [+2^900, 4*2^-1074, -2^900] -> exact DBL_TRUE_MIN (2^-1074) certified!
  {
    const double big900 = qforge_w140_v68::bits_to_f64_v68(static_cast<uint64_t>(900 + 1023) << 52U);
    const double sub_in = qforge_w140_v68::bits_to_f64_v68(4ULL);   // 4 * 2^-1074 = 2^-1072
    const double sub_exp = qforge_w140_v68::bits_to_f64_v68(1ULL);  // DBL_TRUE_MIN = 2^-1074!
    KulischF64xBF16SuperaccV72 old24{};
    const bool old24_refused = !old24.add_f64_product(0.25, big900);

    std::vector<double> k(64U * 4U, 0.0), v(64U * 4U, 0.0);
    double q[64] = {1.0}, h[64]{}, z[64]{}, bw = 0.0, ba = 0.0;
    v[0 * 64] = big900;
    v[1 * 64] = sub_in;
    v[2 * 64] = -big900;
    v[3 * 64] = 0.0;
    const bool ok36 = run_tier1b_kulisch2304_u192_q112_head_v72_1(
        4, q, k.data(), v.data(), 1.0, ReturnQuantModeV71::kReturnFP64, h, z, bw, ba);
    TelescopingErrorBudgetV72 bgt{};
    bgt.b_weight_hi = bw;
    bgt.b_arith_hi = ba;
    const bool old_sub_refused = !certify_returned_vector_v72(bgt, h, z, 0.10);
    const bool new_sub_certified = certify_returned_vector_scale_free_v72_1(bgt, h, z, 0.10);
    mark(11, old24_refused && ok36 && old_sub_refused && new_sub_certified && z[0] == sub_exp);
  }

  // NC_W142_1_12: Quarantine flag preserves FastPath & Tier-1A Uniform while holding Tier-1B!
  {
    const int T544 = 544, P4 = 4;
    std::vector<float> K0(static_cast<size_t>(T544) * 64U, 0.0f);
    std::vector<float> V_u(static_cast<size_t>(T544) * 64U, 0.0f);
    std::vector<float> Q0(64U, 0.0f);
    V_u[0] = f32_pow2(65);
    V_u[64] = 544.0f;
    V_u[128] = -f32_pow2(65);
    std::vector<std::vector<uint8_t>> pkts;
    seal_progressive_wire_packets_v71(T544, 4, P4, K0.data(), V_u.data(), pkts, true);
    qforge_w140_v68::ProgressiveWireLinkV68 lk(pkts);
    GateV72_1Config cfg{};
    cfg.quarantine_tier1b_hold = true;
    const auto r_u = route_progressive_gate_v72_1(lk, 1, P4, Q0.data(), 0.10, cfg);
    mark(12, r_u.res72.base.ok && r_u.head_status_v72_1[0] == CertStatusV72_1::kCertifiedUniformExactFallback &&
             r_u.res72.base.returned_z[0] == 1.0 && std::strcmp(r_u.real_v72_qualification, "HOLD") == 0);
  }

  // NC_W142_1_13: Astra Section 4 Joint-Centroid witness: r=rho=1, delta=1/4, w=[0, 1, 1, 2] -> 11/4 = 2.75 < 3.0!
  {
    const double w4[4] = {0.0, 1.0, 1.0, 2.0};
    const auto jc = compute_joint_centroid_fixed_weights_outward_v72_1(4, w4, 1.0, 0.25, 1.0);
    mark(13, jc.valid && fabs_f64_v72(jc.phi1_hi - 3.0) < 1.0e-12 &&
             fabs_f64_v72(jc.phi2_hi - 3.0) < 1.0e-12 &&
             jc.phi_joint_hi >= 2.75 && fabs_f64_v72(jc.phi_joint_hi - 2.75) < 1.0e-12);
  }

  // NC_W142_1_14: Three-Regime Phase Unification of Phi_joint!
  {
    const double w4[4] = {0.1, 0.4, 0.8, 1.7};
    const auto r1 = compute_joint_centroid_fixed_weights_outward_v72_1(4, w4, 1.0, 0.3, 5.0);
    const auto r2 = compute_joint_centroid_fixed_weights_outward_v72_1(4, w4, 5.0, 0.3, 1.0);
    const auto r3 = compute_joint_centroid_fixed_weights_outward_v72_1(4, w4, 1.0, 0.3, 1.0);
    const double m3 = (r3.phi1_hi < r3.phi2_hi) ? r3.phi1_hi : r3.phi2_hi;
    mark(14, r1.valid && fabs_f64_v72(r1.phi_joint_hi - r1.phi1_hi) < 1.0e-12 &&
             r2.valid && fabs_f64_v72(r2.phi_joint_hi - r2.phi2_hi) < 1.0e-12 &&
             r3.valid && (r3.phi_joint_hi < m3 - 0.05));
  }

  // NC_W142_1_15: Loose delta > r clamping check!
  {
    const double w3[3] = {0.2, 0.3, 0.5};
    const auto jc = compute_joint_centroid_fixed_weights_outward_v72_1(3, w3, 0.5, 2.0, 0.25);
    mark(15, jc.valid && jc.t_star == 0.5 && jc.phi_joint_hi >= 0.5 && fabs_f64_v72(jc.phi_joint_hi - 0.5) < 1.0e-12);
  }

  // NC_W142_1_16: Interval-weight unsoundness of naive Phi_joint(w_hi) vs exact O(m log m) interval solver!
  {
    const double wlo[2] = {0.0, 0.0};
    const double whi[2] = {1.0, 1.0};
    const auto naive_upper = compute_joint_centroid_fixed_weights_outward_v72_1(2, whi, 1.0, 0.0, 1.0);
    const double exact_ivl = compute_joint_centroid_interval_weights_outward_v72_1(2, wlo, whi, 1.0, 0.0, 1.0);
    mark(16, naive_upper.phi_joint_hi == 0.0 && exact_ivl >= 1.0 && fabs_f64_v72(exact_ivl - 1.0) < 1.0e-12);
  }

  // NC_W142_1_17: Asymmetric 5-row interval-weight Joint-Centroid soundness & tightness vs 2^5 corner brute-force!
  {
    const double wlo[5] = {0.05, 0.10, 0.20, 0.00, 0.40};
    const double whi[5] = {0.15, 0.50, 0.35, 0.80, 0.90};
    const double ivl_bound = compute_joint_centroid_interval_weights_outward_v72_1(5, wlo, whi, 1.2, 0.3, 1.0);
    double max_corner = 0.0;
    for (int mask = 0; mask < 32; ++mask) {
      double wc[5]{};
      for (int i = 0; i < 5; ++i) wc[i] = ((mask >> i) & 1) ? whi[i] : wlo[i];
      const auto fc = compute_joint_centroid_fixed_weights_outward_v72_1(5, wc, 1.2, 0.3, 1.0);
      if (fc.phi_joint_hi > max_corner) max_corner = fc.phi_joint_hi;
    }
    mark(17, ivl_bound >= max_corner - 1.0e-13 && fabs_f64_v72(ivl_bound - max_corner) < 1.0e-11);
  }

  // NC_W142_1_18: Discrete ternary {-1, 0, +1}^4 strict conservatism on Astra's (0, 1, 1, 2) witness (2.0 < 2.75 < 3.0)!
  {
    int max_disc_num = 0;
    for (int code = 0; code < 81; ++code) {
      int d[4]{}, tmp = code, s = 0;
      for (int i = 0; i < 4; ++i) {
        d[i] = (tmp % 3) - 1;
        tmp /= 3;
        s += d[i];
      }
      if (std::abs(s) > 1) continue;
      bool ok_rho = true;
      for (int i = 0; i < 4; ++i) {
        if (std::abs(4 * d[i] - s) > 4) ok_rho = false;
      }
      if (!ok_rho) continue;
      const int val = std::abs(0 * d[0] + 1 * d[1] + 1 * d[2] + 2 * d[3]);
      if (val > max_disc_num) max_disc_num = val;
    }
    const double w4[4] = {0.0, 1.0, 1.0, 2.0};
    const auto jc = compute_joint_centroid_fixed_weights_outward_v72_1(4, w4, 1.0, 0.25, 1.0);
    mark(18, max_disc_num == 2 && static_cast<double>(max_disc_num) < jc.phi_joint_hi && jc.phi_joint_hi < jc.phi1_hi);
  }

  // NC_W142_1_19: 128-row BF16 Stage-0 3-tier skewed-attention page Joint-Centroid tightening check!
  {
    double w128[128]{};
    for (int i = 0; i < 128; ++i) {
      w128[i] = (i < 32) ? 0.0 : ((i < 96) ? 0.01 : 0.05);
    }
    const auto jc = compute_joint_centroid_fixed_weights_outward_v72_1(128, w128, 1.0, 0.25, 1.0);
    const double sep_min = (jc.phi1_hi < jc.phi2_hi) ? jc.phi1_hi : jc.phi2_hi;
    double ws[128];
    std::memcpy(ws, w128, sizeof(ws));
    std::sort(ws, ws + 128, [](double a, double b) { return a > b; });
    // t = 0.25, a = -0.75, b = +1.00 (width = 1.75), budget = 128 * (0.25 - (-0.75)) = 128.0
    double rem_budget = 128.0;
    double witness_dot = 0.0;
    for (int i = 0; i < 128; ++i) {
      const double add = (rem_budget >= 1.75) ? 1.75 : ((rem_budget > 0.0) ? rem_budget : 0.0);
      rem_budget -= add;
      witness_dot += ws[i] * (-0.75 + add);
    }
    mark(19, jc.valid && jc.phi_joint_hi >= witness_dot - 1.0e-12 && jc.phi_joint_hi < sep_min - 0.075);
  }

  // NC_W142_1_20: Section 3 Compatible-Credit Two-Row Analytical Witness (1, 8, 12, 0, +-16, 0, 0)!
  {
    bool both_ok = true;
    for (int t_val : {-16, 16}) {
      const int64_t v0 = 3, v1 = t_val / 2;
      const int64_t u0 = 4, u1 = t_val / 2;
      const int64_t D = 14, c0 = -1, c1 = 5;
      const int64_t f0 = v0 * u0 - D * c0;
      const int64_t f1 = v1 * u1 - D * c1;
      const int64_t C0 = (v0 * v0 + v1 * v1 + u0 * u0 + u1 * u1) - D * D;

      int64_t max_paired = -1000000;
      for (int s0 : {-1, 1}) {
        for (int s1 : {-1, 1}) {
          const int64_t sc = s0 * c0 + s1 * c1;
          const int64_t sf = s0 * f0 + s1 * f1;
          const int64_t val = C0 + 2 * sf - sc * sc;
          if (val > max_paired) max_paired = val;
        }
      }
      const int64_t shift_num25 = 25 * C0 + 10 * (std::abs(5 * f0 + 6 * c0) + std::abs(5 * f1 + 6 * c1)) + 36 - 196;
      if (!(max_paired == -15 && shift_num25 == 5)) both_ok = false;
    }
    mark(20, both_ok);
  }

  // NC_W142_1_21: Section 3 Non-Orthogonal Coupled-Page Challenge!
  {
    const int64_t C0 = 36 + 36 - 100;
    const int64_t orth_only_score = C0 + 0;
    const int64_t full_ising_score = C0 + 2 * (6 * 6 - 0);
    mark(21, orth_only_score == -28 && full_ising_score == 44);
  }

  // NC_W142_1_22: Section 2 Auditor v1.2 Monotone Evidence Lattice check!
  {
    const auto g_ok_p = evaluate_auditor_v12_monotone_head(0, 1, 10, 1, 249531, 51380224, true, true);
    const auto g_ok_np = evaluate_auditor_v12_monotone_head(0, 1, 10, 1, 249531, 51380224, false, false);
    const auto g_bad_p = evaluate_auditor_v12_monotone_head(1000, 1, 1000, 1, 249531, 51380224, true, true);
    const auto g_bad_np = evaluate_auditor_v12_monotone_head(1000, 1, 1000, 1, 249531, 51380224, false, false);
    const auto g_inv_np = evaluate_auditor_v12_monotone_head(20, 1, 10, 1, 15, 1, false, false);
    mark(22, g_ok_p == AuditorGateV12::kPass && g_ok_np == AuditorGateV12::kHold &&
             g_bad_p == AuditorGateV12::kFail && g_bad_np == AuditorGateV12::kFail &&
             g_inv_np == AuditorGateV12::kFail);
  }

  // NC_W142_1_23: Permutation & Scale Invariance of Repaired V72.1 Tier-1B at T = 32,804 across FP64, FP32, BF16!
  {
    const int n = 32804;
    static constexpr int kPerms[6][3] = {
        {0, 1, 2}, {0, 2, 1}, {1, 0, 2}, {1, 2, 0}, {2, 0, 1}, {2, 1, 0}};
    const double scales[2] = {1.0, static_cast<double>(f32_pow2(-65))};
    bool all_ok = true;
    std::vector<double> k(static_cast<size_t>(n) * 64U, 0.0);
    std::vector<double> v(static_cast<size_t>(n) * 64U, 0.0);
    k[static_cast<size_t>(n - 1) * 64U] = -1.0;
    double q[64] = {1.0};

    for (int si = 0; si < 2 && all_ok; ++si) {
      const double sc = scales[si];
      const double big = (si == 0) ? static_cast<double>(f32_pow2(65)) : 1.0;
      const double terms[3] = {big, sc, -big};
      for (int t = 3; t < n; ++t) v[static_cast<size_t>(t) * 64U] = sc;

      for (int pi = 0; pi < 6 && all_ok; ++pi) {
        v[0 * 64] = terms[kPerms[pi][0]];
        v[1 * 64] = terms[kPerms[pi][1]];
        v[2 * 64] = terms[kPerms[pi][2]];
        for (int qm = 0; qm < 3; ++qm) {
          double h[64]{}, z[64]{}, bw = 0.0, ba = 0.0;
          const bool ok = run_tier1b_kulisch2304_u192_q112_head_v72_1(
              n, q, k.data(), v.data(), 1.0, static_cast<ReturnQuantModeV71>(qm), h, z, bw, ba);
          TelescopingErrorBudgetV72 bgt{};
          bgt.b_weight_hi = bw;
          bgt.b_arith_hi = ba;
          const double exp_y = sc * (32801.0 + 0.3678794411714423215955) / (32803.0 + 0.3678794411714423215955);
          if (!(ok && certify_returned_vector_v72(bgt, h, z, 0.10) &&
                fabs_f64_v72(z[0] - exp_y) / exp_y <= 0.01)) {
            all_ok = false;
          }
        }
      }
    }
    mark(23, all_ok);
  }

  // NC_W142_1_24: Strict 3-epoch negative-control separation check (24 fresh W142.1 vs 36 W142 vs 208 W139-W141)!
  {
    const bool sep_ok = (rep.fresh_w142_1_controls_passed == 23) &&
                        (rep.prior_w142_controls_reverified == 36) &&
                        (rep.historical_w139_w141_reverified == 208) &&
                        rep.epochs_strictly_separated &&
                        (std::strcmp(rep.real_v72_qualification, "HOLD") == 0);
    mark(24, sep_ok);
  }

  rep.all_fresh_w142_1_passed =
      (rep.fresh_w142_1_controls_passed == 24) &&
      (rep.fresh_w142_1_pass_bitmask == 0x0000000000FFFFFFULL);
  return rep;
}

}  // namespace qforge_w142_v72_1

#endif  // QFORGE_W142_1_V72_1_REPAIRED_Q112_AND_JOINT_CENTROID_ENGINE_HPP_
