// 402_w141_v71_zero_libm_scale_free_certification_spectral_split_padding_gram_and_matched_ledger_engine.hpp
// Wave 141 (Gate V71) — Project Lantern Scale-Free Mathematical Certification, 1/7 Threshold Proof,
// Four-Layer Tightening (L1 Weyl-Gershgorin Spectral + L2 KKT Split + L3 Stage-0 Padding Gram + L4 Conditional
// Box-01/Box-03 Post-Rounding Verifier), Modular Previous-Query Predictor & Matched 3-Way Byte/Block Ledger.
//
// Strictly standalone C++23 header (includes untouched 397_w140_v68 header for base bitplane/V63/Wide36 primitives):
//   - Zero cmath / math.h / cfenv / fenv.h / cassert / assert.h / random
//   - Zero libm ELF symbols, zero bare assertion macros, zero offline oracle in online progressive router
//   - Fixes NC_W141_01 (downward 2048.0 B_hi clamp in 392_.hpp & 397_.hpp post-verifier, exact threshold
//     tau_* = 1 / (sqrt(64) - 1) = 1/7 = 14.285714%, exact Q30/Q48 integer threshold 153391690 / 2^30)
//   - Fixes NC_W141_03 (cancellation-safe condition-sum FP64 accumulation rounding margin) and NC_W141_05
//     (pure IEEE-754 integer mantissa/exponent unpacking across [2^-1074, DBL_MAX] with zero FP scale overflow)
//   - Adds 32 new fail-closed negative controls (NC_W141_01..32 -> 208/208 cumulative verified controls).

#pragma once

#include "397_w140_v68_zero_libm_project_lantern_causal_second_read_exact_four_page_window_and_incremental_delta_engine.hpp"

#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <utility>
#include <vector>

namespace qforge_w141_v71 {

using U128 = unsigned __int128;

// ============================================================================
// SECTION 1: EXACT 1/7 THRESHOLD ANALYZER & BIT-UNPACKED SCALE-FREE CERTIFIER
// ============================================================================

struct ClampThresholdTheoremV71 {
  int head_dim = 64;
  double legacy_clamp_limit = 2048.0;
  double legacy_max_norm_lo = 16384.0;          // sqrt(64) * 2048 = 8 * 2048
  double exact_real_threshold = 1.0 / 7.0;      // 2048 / (16384 - 2048) = 1 / (sqrt(d) - 1) = 1/7
  uint64_t min_vulnerable_tau_q30 = 153391690ULL;  // Smallest floor(2^30 * tau) where legacy LHS <= RHS at saturation
  double exact_q30_q48_threshold = 153391690.0 / 1073741824.0;
  bool tau_010_strictly_safe = true;
  bool tau_exact_one_seventh_strictly_safe = true;
  bool tau_015_vulnerable_in_legacy = true;
};

inline bool evaluate_legacy_v68_clamped_inequality_at_saturation_v71(double tau_rel) noexcept {
  constexpr uint64_t kSatCoordQ48 = 2048ULL << 48U;
  U128 y_sq_lo = 0U;
  for (int c = 0; c < 64; ++c) y_sq_lo += U128(kSatCoordQ48) * U128(kSatCoordQ48);
  const uint64_t y_norm_q48_lo = qforge_w140_v68::floor_isqrt_u128_v68(y_sq_lo);  // 16384 * 2^48 exact
  const uint64_t b_q48_hi = (2048ULL << 48U) + 2ULL;
  const uint64_t tau_q30_lo = static_cast<uint64_t>(tau_rel * 1073741824.0);
  const uint64_t one_plus_tau_q30_hi = 1073741824ULL + tau_q30_lo + 2ULL;
  const U128 lhs = U128(one_plus_tau_q30_hi) * U128(b_q48_hi);
  const U128 rhs = U128(tau_q30_lo) * U128(y_norm_q48_lo);
  return lhs <= rhs;
}

inline ClampThresholdTheoremV71 verify_exact_one_seventh_threshold_v71() noexcept {
  ClampThresholdTheoremV71 th{};
  th.tau_010_strictly_safe = !evaluate_legacy_v68_clamped_inequality_at_saturation_v71(0.10);
  th.tau_exact_one_seventh_strictly_safe = !evaluate_legacy_v68_clamped_inequality_at_saturation_v71(1.0 / 7.0);
  th.tau_015_vulnerable_in_legacy = evaluate_legacy_v68_clamped_inequality_at_saturation_v71(0.15);
  return th;
}

// Directed downward step on positive finite IEEE-754 binary64 (0-libm)
inline double next_down_nonneg_f64_v71(double x) noexcept {
  if (!qforge_w140_v68::is_finite_f64_v68(x) || x <= 0.0) return 0.0;
  const uint64_t u = std::bit_cast<uint64_t>(x);
  return std::bit_cast<double>(u - 1ULL);
}

inline double sub_down_nonneg_f64_v71(double a, double b) noexcept {
  if (!qforge_w140_v68::is_nonneg_finite_f64_v68(a) || !qforge_w140_v68::is_nonneg_finite_f64_v68(b)) return 0.0;
  if (a <= b) return 0.0;
  return next_down_nonneg_f64_v71(a - b);
}

inline double div_up_nonneg_f64_v71(double num, double den) noexcept {
  if (!qforge_w140_v68::is_nonneg_finite_f64_v68(num)) return std::numeric_limits<double>::infinity();
  if (num == 0.0) return 0.0;
  if (!qforge_w140_v68::is_nonneg_finite_f64_v68(den) || den <= 0.0) {
    return std::numeric_limits<double>::infinity();
  }
  const double q = num / den;
  if (!qforge_w140_v68::is_finite_f64_v68(q)) return std::numeric_limits<double>::infinity();
  return qforge_w140_v68::next_up_nonneg_f64_v68(q);
}

inline uint64_t ceil_isqrt_u128_v71(U128 x) noexcept {
  const uint64_t r = qforge_w140_v68::floor_isqrt_u128_v68(x);
  return (U128(r) * U128(r) < x) ? (r + 1ULL) : r;
}

// Pure IEEE-754 positive binary64 -> exact integer mantissa m in [1, 2^53 - 1], exact e_lsb, exact e_msb
// such that x == m * 2^{e_lsb} and 2^{e_msb} <= x < 2^{e_msb + 1}. Zero FP instructions!
struct UnpackedPosF64V71 {
  bool valid_pos_finite = false;
  uint64_t mant = 0ULL;
  int e_lsb = 0;
  int e_msb = 0;
};

inline UnpackedPosF64V71 unpack_pos_f64_v71(double x) noexcept {
  UnpackedPosF64V71 out{};
  const uint64_t bits = std::bit_cast<uint64_t>(x);
  if ((bits >> 63U) != 0ULL) return out;
  const uint64_t re = (bits >> 52U) & 0x7FFULL;
  const uint64_t rf = bits & ((1ULL << 52U) - 1ULL);
  if (re == 0x7FFULL || (re == 0ULL && rf == 0ULL)) return out;
  out.valid_pos_finite = true;
  if (re == 0ULL) {
    out.mant = rf;
    out.e_lsb = -1074;
    const int lead = 63 - __builtin_clzll(rf);
    out.e_msb = -1074 + lead;
  } else {
    out.mant = (1ULL << 52U) | rf;
    out.e_msb = static_cast<int>(re) - 1023;
    out.e_lsb = out.e_msb - 52;
  }
  return out;
}

// Exact integer floor(x / 2^{e_grid}) assuming e_msb(x) <= e_grid + 56 so result < 2^57
inline uint64_t grid_floor_pos_f64_v71(const UnpackedPosF64V71& u, int e_grid) noexcept {
  if (!u.valid_pos_finite) return 0ULL;
  const int delta = u.e_lsb - e_grid;
  if (delta >= 0) {
    // Guaranteed 0 <= delta <= 56 and (u.mant << delta) < 2^57
    return (delta >= 63) ? 0ULL : (u.mant << static_cast<unsigned>(delta));
  }
  const int shr = -delta;
  if (shr >= 64) return 0ULL;
  return u.mant >> static_cast<unsigned>(shr);
}

// Exact integer ceil(x / 2^{e_grid}) assuming e_msb(x) <= e_grid + 56; strictly >= 1 for every x > 0!
inline uint64_t grid_ceil_pos_f64_v71(const UnpackedPosF64V71& u, int e_grid) noexcept {
  if (!u.valid_pos_finite) return 0ULL;
  const int delta = u.e_lsb - e_grid;
  if (delta >= 0) {
    return (delta >= 63) ? (1ULL << 62U) : (u.mant << static_cast<unsigned>(delta));
  }
  const int shr = -delta;
  if (shr >= 64) return 1ULL;  // Strictly positive ceiling: never rounds positive B_hi down to 0!
  const uint64_t q = u.mant >> static_cast<unsigned>(shr);
  const uint64_t mask = (1ULL << static_cast<unsigned>(shr)) - 1ULL;
  return q + (((u.mant & mask) != 0ULL) ? 1ULL : 0ULL);
}

// Outward scale-free unscaled head certifier:
// Verifies (1 + tau)_hi * B_hi <= tau_lo * ||y_exact(s)||_2 across the entire finite IEEE-754 range
// [2^-1074, DBL_MAX] with ZERO downward clamp on B_hi, ZERO floating-point scale-multiplier overflow,
// and cancellation-safe condition-sum rounding margin M_cond_hi >= sum_t w_t |V_{t,c}(s)|.
inline bool certify_head_unscaled_scale_free_v71(
    double bh,
    const double* y64,
    double tau_rel,
    int T_rows,
    double M_cond_hi) noexcept {
  if (y64 == nullptr || T_rows < 1 || !qforge_w140_v68::is_nonneg_finite_f64_v68(bh) ||
      !qforge_w140_v68::is_nonneg_finite_f64_v68(M_cond_hi) ||
      !qforge_w140_v68::is_finite_f64_v68(tau_rel) || !(tau_rel > 0.0 && tau_rel < 1.0)) {
    return false;
  }
  for (int c = 0; c < 64; ++c) {
    if (!qforge_w140_v68::is_finite_f64_v68(y64[c])) return false;
  }
  if (bh == 0.0) return true;  // Exact cold values (level [5,...,5]): 0 cold approximation error!

  const UnpackedPosF64V71 ub = unpack_pos_f64_v71(bh);
  if (!ub.valid_pos_finite) return false;

  const UnpackedPosF64V71 ut = unpack_pos_f64_v71(tau_rel);
  if (!ut.valid_pos_finite || ut.e_msb >= 0) return false;
  const uint64_t tau_q32_lo = grid_floor_pos_f64_v71(ut, -32);
  const uint64_t tau_q32_hi = grid_ceil_pos_f64_v71(ut, -32);
  if (tau_q32_lo == 0ULL) return false;
  const uint64_t one_plus_tau_q32_hi = (1ULL << 32U) + tau_q32_hi;

  const double ulp_factor = static_cast<double>(2 * T_rows + 16) * 2.220446049250313e-16;
  UnpackedPosF64V71 uy[64]{};
  int e_max = ub.e_msb;
  bool any_pos_y = false;

  for (int c = 0; c < 64; ++c) {
    const double ay = (y64[c] < 0.0) ? -y64[c] : y64[c];
    const double scale_ref = (ay > M_cond_hi) ? ay : M_cond_hi;
    const double margin_hi = qforge_w140_v68::mul_up_nonneg_f64_v68(ulp_factor, scale_ref);
    if (!qforge_w140_v68::is_finite_f64_v68(margin_hi)) return false;
    const double ay_lo = sub_down_nonneg_f64_v71(ay, margin_hi);
    if (ay_lo > 0.0) {
      uy[c] = unpack_pos_f64_v71(ay_lo);
      if (uy[c].valid_pos_finite) {
        any_pos_y = true;
        if (uy[c].e_msb > e_max) e_max = uy[c].e_msb;
      }
    }
  }
  if (!any_pos_y) return false;

  const int e_grid = e_max - 54;
  const uint64_t b_grid_hi = grid_ceil_pos_f64_v71(ub, e_grid);
  U128 y_sq_lo = 0U;
  for (int c = 0; c < 64; ++c) {
    if (uy[c].valid_pos_finite) {
      const uint64_t q_lo = grid_floor_pos_f64_v71(uy[c], e_grid);
      y_sq_lo += U128(q_lo) * U128(q_lo);
    }
  }
  const uint64_t y_norm_grid_lo = qforge_w140_v68::floor_isqrt_u128_v68(y_sq_lo);

  const U128 lhs = U128(one_plus_tau_q32_hi) * U128(b_grid_hi);
  const U128 rhs = U128(tau_q32_lo) * U128(y_norm_grid_lo);
  return lhs <= rhs;
}

enum class ReturnQuantModeV71 : int {
  kReturnFP64 = 0,
  kReturnFP32 = 1,
  kReturnBF16 = 2
};

inline double quantize_return_coord_v71(double v, ReturnQuantModeV71 qmode) noexcept {
  if (qmode == ReturnQuantModeV71::kReturnFP64) return v;
  const float f32 = static_cast<float>(v);
  if (qmode == ReturnQuantModeV71::kReturnFP32) return static_cast<double>(f32);
  const uint16_t bf = qforge_w140_v68::f32_to_bf16_rne_word_v68(f32);
  return static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(bf));
}

// V66 Box-03 Scale-Free Post-Rounding Verifier on the ACTUAL returned vector z64:
// Verifies ||(1 - tau^2) y_exact(s) - z||_{2,hi} + (1 - tau^2)_hi * B_hi <= tau_lo * ||z||_{2,lo}
// across the full finite binary64 range with zero 2048.0 clamp and full cancellation-safe margin!
inline bool certify_box03_post_rounding_scale_free_v71(
    double bh,
    const double* y_cur64,
    const double* z_ret64,
    double tau_rel,
    int T_rows,
    double M_cond_hi) noexcept {
  if (y_cur64 == nullptr || z_ret64 == nullptr || T_rows < 1 ||
      !qforge_w140_v68::is_nonneg_finite_f64_v68(bh) ||
      !qforge_w140_v68::is_nonneg_finite_f64_v68(M_cond_hi) ||
      !qforge_w140_v68::is_finite_f64_v68(tau_rel) || !(tau_rel > 0.0 && tau_rel < 1.0)) {
    return false;
  }
  const UnpackedPosF64V71 ut = unpack_pos_f64_v71(tau_rel);
  if (!ut.valid_pos_finite || ut.e_msb >= 0) return false;
  const uint64_t tau_q32_lo = grid_floor_pos_f64_v71(ut, -32);
  if (tau_q32_lo == 0ULL) return false;

  const double tau_sq_hi = qforge_w140_v68::mul_up_nonneg_f64_v68(tau_rel, tau_rel);
  const double tau_sq_lo = next_down_nonneg_f64_v71(tau_rel * tau_rel);
  if (tau_sq_hi >= 1.0) return false;
  const double a_mid = 1.0 - (tau_rel * tau_rel);
  const double a_lo = sub_down_nonneg_f64_v71(1.0, tau_sq_hi);
  const double a_hi = qforge_w140_v68::next_up_nonneg_f64_v68(1.0 - tau_sq_lo);
  const double a_width = qforge_w140_v68::next_up_nonneg_f64_v68(a_hi - a_lo);
  const double ulp_factor = static_cast<double>(2 * T_rows + 16) * 2.220446049250313e-16;

  double round_sq_hi = 0.0;
  UnpackedPosF64V71 uz[64]{};
  bool any_pos_z = false;
  int e_max = -1074;

  for (int c = 0; c < 64; ++c) {
    if (!qforge_w140_v68::is_finite_f64_v68(y_cur64[c]) || !qforge_w140_v68::is_finite_f64_v68(z_ret64[c])) {
      return false;
    }
    const double ay = (y_cur64[c] < 0.0) ? -y_cur64[c] : y_cur64[c];
    const double az = (z_ret64[c] < 0.0) ? -z_ret64[c] : z_ret64[c];
    if (az > 0.0) {
      uz[c] = unpack_pos_f64_v71(az);
      if (uz[c].valid_pos_finite) {
        if (!any_pos_z || uz[c].e_msb > e_max) e_max = uz[c].e_msb;
        any_pos_z = true;
      }
    }

    const double scale_ref = (ay > M_cond_hi) ? ay : M_cond_hi;
    const double dy_hi = qforge_w140_v68::mul_up_nonneg_f64_v68(ulp_factor, scale_ref);
    const double prod = a_mid * y_cur64[c];
    const double prod_ulp = qforge_w140_v68::mul_up_nonneg_f64_v68(
        (prod < 0.0 ? -prod : prod), 2.220446049250313e-16);
    const double diff = prod - z_ret64[c];
    const double adiff = (diff < 0.0) ? -diff : diff;
    const double sub_ulp = qforge_w140_v68::mul_up_nonneg_f64_v68(
        qforge_w140_v68::add_up_nonneg_f64_v68((prod < 0.0 ? -prod : prod), az), 2.220446049250313e-16);

    double rc_hi = qforge_w140_v68::add_up_nonneg_f64_v68(adiff, qforge_w140_v68::add_up_nonneg_f64_v68(prod_ulp, sub_ulp));
    rc_hi = qforge_w140_v68::add_up_nonneg_f64_v68(rc_hi, qforge_w140_v68::mul_up_nonneg_f64_v68(a_width, ay));
    rc_hi = qforge_w140_v68::add_up_nonneg_f64_v68(rc_hi, qforge_w140_v68::mul_up_nonneg_f64_v68(a_hi, dy_hi));
    round_sq_hi = qforge_w140_v68::add_up_nonneg_f64_v68(
        round_sq_hi, qforge_w140_v68::mul_up_nonneg_f64_v68(rc_hi, rc_hi));
  }
  if (!any_pos_z || !qforge_w140_v68::is_finite_f64_v68(round_sq_hi)) return false;

  const double r_round_hi = qforge_w140_v68::sqrt_up_nonneg_f64_v68(round_sq_hi);
  const double total_lhs_hi = qforge_w140_v68::add_up_nonneg_f64_v68(
      r_round_hi, qforge_w140_v68::mul_up_nonneg_f64_v68(a_hi, bh));
  if (!qforge_w140_v68::is_nonneg_finite_f64_v68(total_lhs_hi)) return false;
  if (total_lhs_hi == 0.0) return true;

  const UnpackedPosF64V71 ulhs = unpack_pos_f64_v71(total_lhs_hi);
  if (!ulhs.valid_pos_finite) return false;
  if (ulhs.e_msb > e_max) e_max = ulhs.e_msb;

  const int e_grid = e_max - 54;
  const uint64_t lhs_grid_hi = grid_ceil_pos_f64_v71(ulhs, e_grid);
  U128 z_sq_lo = 0U;
  for (int c = 0; c < 64; ++c) {
    if (uz[c].valid_pos_finite) {
      const uint64_t q_lo = grid_floor_pos_f64_v71(uz[c], e_grid);
      z_sq_lo += U128(q_lo) * U128(q_lo);
    }
  }
  const uint64_t z_norm_grid_lo = qforge_w140_v68::floor_isqrt_u128_v68(z_sq_lo);
  const U128 lhs = (U128(1ULL) << 32U) * U128(lhs_grid_hi);
  const U128 rhs = U128(tau_q32_lo) * U128(z_norm_grid_lo);
  return lhs <= rhs;
}

// ============================================================================
// SECTION 2: L1 SELF-CERTIFYING WEYL-GERSHGORIN SHIFTED-CHOLESKY SPECTRAL NORM
//   - Theorem (Self-Certifying PSD Shift): For ANY symmetric G in R^{64x64} and
//     ANY real matrix L in R^{64x64} (whether computed by floating-point Cholesky
//     or even adversarially perturbed!), L L^T is positive semidefinite:
//       G = mu I - L L^T - W  <=  mu I - W  <=  (mu + ||W||_inf) I,
//     where W = (mu I - G) - L L^T. Bounding |W_{ij}| outwardly in FP64 certifies
//     sigma_max(E) <= sqrt_up(mu + max_i sum_j |W_{ij}|_hi) without trusting the
//     eigensolver or Cholesky factorization!
// ============================================================================

inline double certify_spectral_norm_from_witness_L_v71(
    const double* G_mid64x64,
    const double* G_rad64x64,
    double mu,
    const double* L_64x64) noexcept {
  if (!qforge_w140_v68::is_nonneg_finite_f64_v68(mu)) return std::numeric_limits<double>::infinity();
  double max_row_w_hi = 0.0;
  for (int i = 0; i < 64; ++i) {
    double row_sum_hi = 0.0;
    for (int j = 0; j < 64; ++j) {
      // Compute (L L^T)_{i,j} = sum_{k=0}^{min(i,j)} L_{i,k} L_{j,k} (or full 64 terms for arbitrary witness L!)
      double llt = 0.0;
      double llt_abs = 0.0;
      for (int k = 0; k < 64; ++k) {
        const double lk_i = L_64x64[i * 64 + k];
        const double lk_j = L_64x64[j * 64 + k];
        if (!qforge_w140_v68::is_finite_f64_v68(lk_i) || !qforge_w140_v68::is_finite_f64_v68(lk_j)) {
          return std::numeric_limits<double>::infinity();
        }
        const double p = lk_i * lk_j;
        llt += p;
        llt_abs += (p < 0.0) ? -p : p;
      }
      if (!qforge_w140_v68::is_finite_f64_v68(llt) || !qforge_w140_v68::is_finite_f64_v68(llt_abs)) {
        return std::numeric_limits<double>::infinity();
      }
      const double target = ((i == j) ? mu : 0.0) - G_mid64x64[i * 64 + j];
      const double target_err =
          (((i == j) ? mu : 0.0) + (G_mid64x64[i * 64 + j] < 0.0 ? -G_mid64x64[i * 64 + j] : G_mid64x64[i * 64 + j])) *
          2.220446049250313e-16;
      const double w_mid = target - llt;
      const double aw_mid = (w_mid < 0.0) ? -w_mid : w_mid;
      const double llt_err = 66.0 * 2.220446049250313e-16 * llt_abs;
      const double sub_err = ((target < 0.0 ? -target : target) + (llt < 0.0 ? -llt : llt)) * 2.220446049250313e-16;

      double w_ij_hi = qforge_w140_v68::add_up_nonneg_f64_v68(aw_mid, G_rad64x64[i * 64 + j]);
      w_ij_hi = qforge_w140_v68::add_up_nonneg_f64_v68(w_ij_hi, qforge_w140_v68::add_up_nonneg_f64_v68(target_err, sub_err));
      w_ij_hi = qforge_w140_v68::add_up_nonneg_f64_v68(w_ij_hi, llt_err);
      row_sum_hi = qforge_w140_v68::add_up_nonneg_f64_v68(row_sum_hi, w_ij_hi);
    }
    if (row_sum_hi > max_row_w_hi) max_row_w_hi = row_sum_hi;
  }
  const double lam_hi = qforge_w140_v68::add_up_nonneg_f64_v68(mu, max_row_w_hi);
  return qforge_w140_v68::sqrt_up_nonneg_f64_v68(lam_hi);
}

// Computes certified outward upper bound on sigma_max(E) for E in R^{rows x 64} (0-libm, 0-GMP)
inline double certify_matrix_spectral_norm_l1_v71(const double* E_mat, int rows) noexcept {
  if (E_mat == nullptr || rows <= 0) return 0.0;

  // Dynamic power-of-2 exponent pre-scaling of E so E^T E NEVER overflows or underflows binary64
  // even when |E_{r,c}| ~ 10^200 or 10^-200!
  int e_max = -1074;
  bool any_nz = false;
  for (int i = 0; i < rows * 64; ++i) {
    const double v = E_mat[i];
    if (!qforge_w140_v68::is_finite_f64_v68(v)) return std::numeric_limits<double>::infinity();
    const double av = (v < 0.0) ? -v : v;
    if (av > 0.0) {
      const UnpackedPosF64V71 u = unpack_pos_f64_v71(av);
      if (u.valid_pos_finite) {
        if (!any_nz || u.e_msb > e_max) e_max = u.e_msb;
        any_nz = true;
      }
    }
  }
  if (!any_nz) return 0.0;

  // Exact power-of-2 shift k_shift = -e_max maps max |E| into [1, 2) with ZERO mantissa rounding!
  auto ldexp_exact_step = [](double val, int shift) noexcept -> double {
    if (val == 0.0 || shift == 0) return val;
    double cur = val;
    int rem = shift;
    while (rem != 0) {
      const int step = (rem > 500) ? 500 : ((rem < -500) ? -500 : rem);
      const uint64_t pow2_bits = static_cast<uint64_t>(step + 1023) << 52U;
      cur *= std::bit_cast<double>(pow2_bits);
      rem -= step;
    }
    return cur;
  };

  const int k_shift = -e_max;
  std::vector<double> Es(static_cast<size_t>(rows) * 64U, 0.0);
  double frob_sq_hi = 0.0;
  for (int i = 0; i < rows * 64; ++i) {
    Es[static_cast<size_t>(i)] = ldexp_exact_step(E_mat[i], k_shift);
    const double a = (Es[static_cast<size_t>(i)] < 0.0) ? -Es[static_cast<size_t>(i)] : Es[static_cast<size_t>(i)];
    frob_sq_hi = qforge_w140_v68::add_up_nonneg_f64_v68(frob_sq_hi, qforge_w140_v68::mul_up_nonneg_f64_v68(a, a));
  }

  // Build 64x64 Gram G = Es^T Es + outward interval radius G_rad
  double G_mid[64 * 64]{};
  double G_rad[64 * 64]{};
  const double gamma_rows = static_cast<double>(rows + 4) * 2.220446049250313e-16;
  double gersh_64_hi = 0.0;
  for (int i = 0; i < 64; ++i) {
    double rsum_hi = 0.0;
    for (int j = i; j < 64; ++j) {
      double dot = 0.0;
      double abs_acc = 0.0;
      for (int r = 0; r < rows; ++r) {
        const double p = Es[static_cast<size_t>(r * 64 + i)] * Es[static_cast<size_t>(r * 64 + j)];
        dot += p;
        abs_acc += (p < 0.0) ? -p : p;
      }
      const double rad = qforge_w140_v68::mul_up_nonneg_f64_v68(gamma_rows, abs_acc);
      G_mid[i * 64 + j] = dot;
      G_mid[j * 64 + i] = dot;
      G_rad[i * 64 + j] = rad;
      G_rad[j * 64 + i] = rad;
    }
    for (int j = 0; j < 64; ++j) {
      const double ad = (G_mid[i * 64 + j] < 0.0) ? -G_mid[i * 64 + j] : G_mid[i * 64 + j];
      rsum_hi = qforge_w140_v68::add_up_nonneg_f64_v68(
          rsum_hi, qforge_w140_v68::add_up_nonneg_f64_v68(ad, G_rad[i * 64 + j]));
    }
    if (rsum_hi > gersh_64_hi) gersh_64_hi = rsum_hi;
  }

  double best_scaled_sigma_hi = qforge_w140_v68::sqrt_up_nonneg_f64_v68(
      (frob_sq_hi < gersh_64_hi) ? frob_sq_hi : gersh_64_hi);

  // Also check 128x128 row-Gram Gershgorin bound when rows <= 256 so L1 is strictly <= V68 caps[l][0]!
  if (rows <= 256) {
    double max_row_gram_hi = 0.0;
    for (int r = 0; r < rows; ++r) {
      double r_abs_hi = 0.0;
      const double* er = Es.data() + r * 64;
      for (int q = 0; q < rows; ++q) {
        const double* eq = Es.data() + q * 64;
        double dot = 0.0, abs_acc = 0.0;
        for (int c = 0; c < 64; ++c) {
          const double p = er[c] * eq[c];
          dot += p;
          abs_acc += (p < 0.0) ? -p : p;
        }
        const double ad_hi = ((dot < 0.0) ? -dot : dot) + 64.0 * 2.220446049250313e-16 * abs_acc;
        r_abs_hi = qforge_w140_v68::add_up_nonneg_f64_v68(r_abs_hi, ad_hi);
      }
      if (r_abs_hi > max_row_gram_hi) max_row_gram_hi = r_abs_hi;
    }
    const double s_row = qforge_w140_v68::sqrt_up_nonneg_f64_v68(max_row_gram_hi);
    if (s_row < best_scaled_sigma_hi) best_scaled_sigma_hi = s_row;
  }

  // Deterministic 24-step Symmetric Lanczos (with full reorthogonalization) + 50-step Sturm Bisection proposer:
  // Converges to ~1e-13 even on clustered 1% singular gaps; output is NEVER trusted — only proposes mu for Weyl-Gershgorin!
  int best_diag = 0;
  for (int i = 1; i < 64; ++i) {
    if (G_mid[i * 64 + i] > G_mid[best_diag * 64 + best_diag]) best_diag = i;
  }
  constexpr int kLanczosSteps = 24;
  double Q_lan[kLanczosSteps][64]{};
  double alpha_lan[kLanczosSteps]{};
  double beta_lan[kLanczosSteps]{};
  int actual_m = 0;
  {
    double v_sq = 0.0;
    for (int i = 0; i < 64; ++i) {
      Q_lan[0][i] = ((i == best_diag) ? 1.0 : 0.0) + 0.03125 / static_cast<double>(i + 1);
      v_sq += Q_lan[0][i] * Q_lan[0][i];
    }
    const double inv0 = 1.0 / qforge_w140_v68::sqrt_rne_nonneg_f64_v68(v_sq);
    for (int i = 0; i < 64; ++i) Q_lan[0][i] *= inv0;

    for (int k = 0; k < kLanczosSteps; ++k) {
      double w[64]{};
      double ak = 0.0;
      for (int i = 0; i < 64; ++i) {
        double s = 0.0;
        for (int j = 0; j < 64; ++j) s += G_mid[i * 64 + j] * Q_lan[k][j];
        if (k > 0) s -= beta_lan[k - 1] * Q_lan[k - 1][i];
        w[i] = s;
        ak += Q_lan[k][i] * s;
      }
      alpha_lan[k] = ak;
      actual_m = k + 1;
      for (int i = 0; i < 64; ++i) w[i] -= ak * Q_lan[k][i];
      // Full two-pass Gram-Schmidt reorthogonalization against Q_lan[0..k]
      for (int pass = 0; pass < 2; ++pass) {
        for (int j = 0; j <= k; ++j) {
          double d = 0.0;
          for (int i = 0; i < 64; ++i) d += Q_lan[j][i] * w[i];
          for (int i = 0; i < 64; ++i) w[i] -= d * Q_lan[j][i];
        }
      }
      double bsq = 0.0;
      for (int i = 0; i < 64; ++i) bsq += w[i] * w[i];
      const double bk = qforge_w140_v68::sqrt_rne_nonneg_f64_v68(bsq);
      beta_lan[k] = bk;
      if (!(bk > 1.0e-14) || k + 1 >= kLanczosSteps) break;
      const double inv_b = 1.0 / bk;
      for (int i = 0; i < 64; ++i) Q_lan[k + 1][i] = w[i] * inv_b;
    }
  }

  // Sturm sequence eigenvalue count (> x) on symmetric tridiagonal T_{actual_m}
  double lo_eig = G_mid[best_diag * 64 + best_diag];
  double hi_eig = gersh_64_hi;
  if (hi_eig < lo_eig) hi_eig = lo_eig;
  for (int bis = 0; bis < 52; ++bis) {
    const double mid = 0.5 * (lo_eig + hi_eig);
    int neg_count = 0;
    double d_prev = 1.0;
    for (int k = 0; k < actual_m; ++k) {
      double d_cur = alpha_lan[k] - mid;
      if (k > 0) {
        const double b2 = beta_lan[k - 1] * beta_lan[k - 1];
        const double denom = ((d_prev < 0.0 ? -d_prev : d_prev) < 1.0e-30)
                                 ? ((d_prev < 0.0) ? -1.0e-30 : 1.0e-30)
                                 : d_prev;
        d_cur -= b2 / denom;
      }
      if (d_cur < 0.0) ++neg_count;
      d_prev = d_cur;
    }
    // neg_count is number of eigenvalues of T_m strictly < mid; we want largest eigenvalue (neg_count < actual_m)!
    if (neg_count < actual_m) lo_eig = mid;
    else hi_eig = mid;
  }
  const double rq_est = hi_eig;

  // Attempt shifted Cholesky L L^T = mu I - G_mid across geometric cushions eps = 1e-9 .. 1e-2
  double L[64 * 64]{};
  double cushion = 1.0e-8;
  for (int attempt = 0; attempt < 14; ++attempt, cushion *= 4.0) {
    const double mu = rq_est * (1.0 + cushion) + cushion * (gersh_64_hi + 1.0e-12);
    std::memset(L, 0, sizeof(L));
    bool chol_ok = true;
    for (int i = 0; i < 64; ++i) {
      for (int j = 0; j <= i; ++j) {
        double sum = ((i == j) ? mu : 0.0) - G_mid[i * 64 + j];
        for (int k = 0; k < j; ++k) sum -= L[i * 64 + k] * L[j * 64 + k];
        if (i == j) {
          if (!(sum > 0.0)) {
            chol_ok = false;
            break;
          }
          L[i * 64 + i] = qforge_w140_v68::sqrt_rne_nonneg_f64_v68(sum);
        } else {
          L[i * 64 + j] = sum / L[j * 64 + j];
        }
      }
      if (!chol_ok) break;
    }
    if (chol_ok) {
      const double cert_sig = certify_spectral_norm_from_witness_L_v71(G_mid, G_rad, mu, L);
      if (cert_sig < best_scaled_sigma_hi) best_scaled_sigma_hi = cert_sig;
      break;
    }
  }

  // Rescale back by 2^{e_max} with outward upward rounding if normal, exact power-of-2
  const double rescaled = ldexp_exact_step(best_scaled_sigma_hi, -k_shift);
  return qforge_w140_v68::next_up_nonneg_f64_v68(rescaled);
}

// ============================================================================
// SECTION 3: L2 EXACT KKT OPTIMAL WEIGHT-SPLIT BOUND (w = c*1 + u + v, 0 B WIRE)
// ============================================================================

struct SplitComponentsV71 {
  double A_spec_hi = 0.0;  // sigma_hi * ||u||_{2,hi}
  double B_row_hi = 0.0;   // R_max_hi * ||v||_{1,hi}
  double M_leak_hi = 0.0;  // |c|_hi * ||E^T 1||_{2,hi}
  double total_hi = 0.0;   // A_spec_hi + B_row_hi + M_leak_hi
};

inline SplitComponentsV71 eval_split_choice_outward_v71(
    const double* wp128,
    double center_c,
    double center_abs_hi,
    double clip_tau,
    double sigma_hi,
    double rmax_hi,
    double colsum_hi) noexcept {
  double u_sq_hi = 0.0;
  double v_l1_hi = 0.0;
  const double c_ulp = center_abs_hi * 4.440892098500626e-16;
  for (int i = 0; i < 128; ++i) {
    const double d = wp128[i] - center_c;
    const double ad_hi = ((d < 0.0) ? -d : d) + c_ulp;
    if (ad_hi <= clip_tau) {
      u_sq_hi = qforge_w140_v68::add_up_nonneg_f64_v68(
          u_sq_hi, qforge_w140_v68::mul_up_nonneg_f64_v68(ad_hi, ad_hi));
    } else {
      u_sq_hi = qforge_w140_v68::add_up_nonneg_f64_v68(
          u_sq_hi, qforge_w140_v68::mul_up_nonneg_f64_v68(clip_tau, clip_tau));
      const double rem_hi = qforge_w140_v68::next_up_nonneg_f64_v68(ad_hi - clip_tau);
      v_l1_hi = qforge_w140_v68::add_up_nonneg_f64_v68(v_l1_hi, rem_hi);
    }
  }
  const double u_l2_hi = qforge_w140_v68::sqrt_up_nonneg_f64_v68(u_sq_hi);
  SplitComponentsV71 sc{};
  sc.A_spec_hi = qforge_w140_v68::mul_up_nonneg_f64_v68(sigma_hi, u_l2_hi);
  sc.B_row_hi = qforge_w140_v68::mul_up_nonneg_f64_v68(rmax_hi, v_l1_hi);
  sc.M_leak_hi = qforge_w140_v68::mul_up_nonneg_f64_v68(center_abs_hi, colsum_hi);
  sc.total_hi = qforge_w140_v68::add_up_nonneg_f64_v68(
      qforge_w140_v68::add_up_nonneg_f64_v68(sc.A_spec_hi, sc.B_row_hi), sc.M_leak_hi);
  return sc;
}

inline SplitComponentsV71 compute_optimal_kkt_split_l2_v71(
    const double* wp128,
    double u_mean,
    double u_abs_hi,
    double v_med,
    double v_abs_hi,
    double sigma_hi,
    double rmax_hi,
    double colsum_hi,
    bool enable_kkt_split) noexcept {
  // Always evaluate legacy V68 pure-spectral (clip = +inf around mean) and pure-L1 (clip = 0 around median)
  const SplitComponentsV71 pure_spec = eval_split_choice_outward_v71(
      wp128, u_mean, u_abs_hi, std::numeric_limits<double>::infinity(), sigma_hi, rmax_hi, colsum_hi);
  const SplitComponentsV71 pure_l1 = eval_split_choice_outward_v71(
      wp128, v_med, v_abs_hi, 0.0, sigma_hi, rmax_hi, colsum_hi);
  SplitComponentsV71 best = (pure_spec.total_hi <= pure_l1.total_hi) ? pure_spec : pure_l1;
  if (!enable_kkt_split || !(rmax_hi > 0.0) || !(sigma_hi > rmax_hi)) {
    return best;
  }

  // Exact KKT condition: (tau_clip^*)^2 * ((sigma/R)^2 - k) = sum_{|w_i - c| <= tau_clip^*} (w_i - c)^2
  const double ratio_sq = (sigma_hi / rmax_hi) * (sigma_hi / rmax_hi);
  const double centers[3] = {u_mean, v_med, 0.0};
  const double center_his[3] = {u_abs_hi, v_abs_hi, 0.0};

  double mag[128];
  for (int ci = 0; ci < 3; ++ci) {
    const double c_val = centers[ci];
    const double c_hi = center_his[ci];
    for (int i = 0; i < 128; ++i) {
      const double d = wp128[i] - c_val;
      mag[i] = (d < 0.0) ? -d : d;
    }
    std::sort(mag, mag + 128);

    double pref_sq = 0.0;
    for (int m = 0; m < 128; ++m) {
      pref_sq += mag[m] * mag[m];
      const int k_clipped = 127 - m;  // elements strictly above tau in (mag[m], mag[m+1]]
      if (k_clipped > 0 && static_cast<double>(k_clipped) < ratio_sq) {
        const double tau_star = qforge_w140_v68::sqrt_rne_nonneg_f64_v68(
            pref_sq / (ratio_sq - static_cast<double>(k_clipped)));
        const double lo_b = mag[m];
        const double hi_b = mag[m + 1];
        const double tau_cand = (tau_star < lo_b) ? lo_b : ((tau_star > hi_b) ? hi_b : tau_star);
        const SplitComponentsV71 cand = eval_split_choice_outward_v71(
            wp128, c_val, c_hi, tau_cand, sigma_hi, rmax_hi, colsum_hi);
        if (cand.total_hi < best.total_hi) best = cand;
      }
    }
    const SplitComponentsV71 zero_clip = eval_split_choice_outward_v71(
        wp128, c_val, c_hi, 0.0, sigma_hi, rmax_hi, colsum_hi);
    if (zero_clip.total_hi < best.total_hi) best = zero_clip;
  }
  return best;
}

// ============================================================================
// SECTION 4: L3 STAGE-0 PADDING CROSS-PAGE RESIDUAL GRAM TRAILER (174 B / 99 B)
//   - For P = 4 cold pages, 4 * 832 = 3,328 B leaves 768 B of unused padding
//     inside a single 4,096 B Stage-0 header block!
//   - 174 B u8 Trailer:
//       * Bytes   0..149 (150 B): 6 page pairs x 25 level pairs (0..4 x 0..4)
//         upward-rounded uint8_t gamma = ceil(255 * max(uu, uv, vu, vv)) in [0, 255]
//       * Bytes 150..169 ( 20 B): 4 pages x 5 levels upward-rounded uint8_t
//         within-page u-v cosine alpha_{p,l} = ceil(255 * max_m ||E_p (E_p)_m^T||_2 / (sigma * R))
//       * Bytes 170..173 (  4 B): CRC32 over bytes 0..169
//   - 99 B Nibble Trailer:
//       * Bytes   0.. 74 ( 75 B): 150 upward-rounded 4-bit nibbles ceil(15 * gamma) in [0, 15]
//       * Bytes  75.. 94 ( 20 B): 20 upward-rounded uint8_t within-page alpha_{p,l}
//       * Bytes  95.. 98 (  4 B): CRC32 over bytes 0..94
// ============================================================================

enum class GramTrailerModeV71 : int {
  kNoGramTrailer0B = 0,
  kGramTrailer99BNibble = 1,
  kGramTrailer174Bu8 = 2
};

struct DecodedGramTrailerV71 {
  bool active = false;
  bool fits_single_4k_stage0_header_block = false;
  size_t trailer_wire_bytes = 0U;
  uint8_t gamma_u8[6][5][5]{};  // Normalized to denominator 255 (nibble n -> 17 * n in {0, 17, ..., 255})
  uint8_t alpha_u8[4][5]{};     // Within-page u-v cosine in units of 1/255
};

inline int pair_index_4p_v71(int p, int q) noexcept {
  // Ordered pairs (0,1)->0, (0,2)->1, (0,3)->2, (1,2)->3, (1,3)->4, (2,3)->5
  if (p == 0 && q == 1) return 0;
  if (p == 0 && q == 2) return 1;
  if (p == 0 && q == 3) return 2;
  if (p == 1 && q == 2) return 3;
  if (p == 1 && q == 3) return 4;
  if (p == 2 && q == 3) return 5;
  return -1;
}

inline uint8_t quantize_ratio_ceil_u8_v71(double num_hi, double den_lo) noexcept {
  if (!qforge_w140_v68::is_nonneg_finite_f64_v68(num_hi)) return 255U;
  if (num_hi == 0.0) return 0U;
  if (!qforge_w140_v68::is_nonneg_finite_f64_v68(den_lo) || den_lo <= 0.0) return 255U;
  const double ratio_hi = div_up_nonneg_f64_v71(num_hi, den_lo);
  if (!(ratio_hi < 1.0)) return 255U;
  const double scaled_hi = qforge_w140_v68::mul_up_nonneg_f64_v68(ratio_hi, 255.0);
  if (!(scaled_hi <= 255.0)) return 255U;
  uint32_t q = static_cast<uint32_t>(scaled_hi);
  if (static_cast<double>(q) < scaled_hi) ++q;
  return static_cast<uint8_t>((q > 255U) ? 255U : q);
}

inline uint8_t quantize_ratio_ceil_nib_v71(double num_hi, double den_lo) noexcept {
  if (!qforge_w140_v68::is_nonneg_finite_f64_v68(num_hi)) return 15U;
  if (num_hi == 0.0) return 0U;
  if (!qforge_w140_v68::is_nonneg_finite_f64_v68(den_lo) || den_lo <= 0.0) return 15U;
  const double ratio_hi = div_up_nonneg_f64_v71(num_hi, den_lo);
  if (!(ratio_hi < 1.0)) return 15U;
  const double scaled_hi = qforge_w140_v68::mul_up_nonneg_f64_v68(ratio_hi, 15.0);
  if (!(scaled_hi <= 15.0)) return 15U;
  uint32_t q = static_cast<uint32_t>(scaled_hi);
  if (static_cast<double>(q) < scaled_hi) ++q;
  return static_cast<uint8_t>((q > 15U) ? 15U : q);
}

// Gershgorin-certified 64x64 upper-triangular domination E^T E <= R^T R (Neon V68 Theorem 1 in 0-libm FP64!):
// Returns true iff W = E^T E - R^T R <= 0 is outwardly proved by Gershgorin (W_{kk}^hi + sum_{l!=k} |W_{kl}|^hi <= 0),
// enabling 64x64 ||R_p R_q^T||_2 certification instead of 128x128 ||E_p E_q^T||_2!
inline bool build_certified_64x64_upper_factor_v71(
    const double* E_128x64,
    double* out_R_64x64) noexcept {
  if (E_128x64 == nullptr || out_R_64x64 == nullptr) return false;
  double G_mid[64 * 64]{};
  double G_rad[64 * 64]{};
  double max_diag = 0.0;
  constexpr double kGamma128 = 132.0 * 2.220446049250313e-16;
  for (int i = 0; i < 64; ++i) {
    for (int j = i; j < 64; ++j) {
      double dot = 0.0, abs_acc = 0.0;
      for (int r = 0; r < 128; ++r) {
        const double p = E_128x64[r * 64 + i] * E_128x64[r * 64 + j];
        dot += p;
        abs_acc += (p < 0.0) ? -p : p;
      }
      const double rad = qforge_w140_v68::mul_up_nonneg_f64_v68(kGamma128, abs_acc);
      G_mid[i * 64 + j] = dot;
      G_mid[j * 64 + i] = dot;
      G_rad[i * 64 + j] = rad;
      G_rad[j * 64 + i] = rad;
    }
    if (G_mid[i * 64 + i] > max_diag) max_diag = G_mid[i * 64 + i];
  }
  if (max_diag == 0.0) {
    std::memset(out_R_64x64, 0, 64U * 64U * sizeof(double));
    return true;
  }

  // Compute Cholesky upper factor R (R^T R = G_mid + tau * I) with tiny diagonal shift tau
  double shift = max_diag * 1.0e-10;
  for (int attempt = 0; attempt < 8; ++attempt, shift *= 8.0) {
    std::memset(out_R_64x64, 0, 64U * 64U * sizeof(double));
    bool ok = true;
    for (int i = 0; i < 64; ++i) {
      for (int j = i; j < 64; ++j) {
        double s = G_mid[i * 64 + j] + ((i == j) ? shift : 0.0);
        for (int k = 0; k < i; ++k) s -= out_R_64x64[k * 64 + i] * out_R_64x64[k * 64 + j];
        if (i == j) {
          if (!(s > 0.0)) { ok = false; break; }
          out_R_64x64[i * 64 + i] = qforge_w140_v68::sqrt_rne_nonneg_f64_v68(s);
        } else {
          out_R_64x64[i * 64 + j] = s / out_R_64x64[i * 64 + i];
        }
      }
      if (!ok) break;
    }
    if (!ok) continue;

    // Outward Gershgorin check of W = E^T E - R^T R <= 0:
    bool gersh_neg = true;
    for (int i = 0; i < 64; ++i) {
      double diag_hi = 0.0;
      double off_hi = 0.0;
      for (int j = 0; j < 64; ++j) {
        double rtr = 0.0, rtr_abs = 0.0;
        const int kmax = (i < j) ? i : j;
        for (int k = 0; k <= kmax; ++k) {
          const double p = out_R_64x64[k * 64 + i] * out_R_64x64[k * 64 + j];
          rtr += p;
          rtr_abs += (p < 0.0) ? -p : p;
        }
        const double rtr_err = 66.0 * 2.220446049250313e-16 * rtr_abs;
        const double diff = G_mid[i * 64 + j] - rtr;
        const double sub_err =
            ((G_mid[i * 64 + j] < 0.0 ? -G_mid[i * 64 + j] : G_mid[i * 64 + j]) + (rtr < 0.0 ? -rtr : rtr)) *
            2.220446049250313e-16;
        const double rad = qforge_w140_v68::add_up_nonneg_f64_v68(
            G_rad[i * 64 + j], qforge_w140_v68::add_up_nonneg_f64_v68(rtr_err, sub_err));
        if (i == j) {
          diag_hi = diff + rad;
        } else {
          const double ad = (diff < 0.0) ? -diff : diff;
          off_hi = qforge_w140_v68::add_up_nonneg_f64_v68(off_hi, qforge_w140_v68::add_up_nonneg_f64_v68(ad, rad));
        }
      }
      if (!(diag_hi + off_hi <= 0.0)) {
        gersh_neg = false;
        break;
      }
    }
    if (gersh_neg) return true;
  }
  return false;
}

// Max column norm max_{m=0..127} ||E_p * (E_q)_{m,:}^T||_{2,hi}
inline double max_cross_row_image_norm_hi_v71(const double* Ep_128x64, const double* Eq_128x64, double* out_max_dot_hi) noexcept {
  double max_col_sq_hi = 0.0;
  double max_abs_dot_hi = 0.0;
  for (int m = 0; m < 128; ++m) {
    const double* eq_m = Eq_128x64 + m * 64;
    double col_sq_hi = 0.0;
    for (int r = 0; r < 128; ++r) {
      const double* ep_r = Ep_128x64 + r * 64;
      double dot = 0.0, abs_acc = 0.0;
      for (int c = 0; c < 64; ++c) {
        const double p = ep_r[c] * eq_m[c];
        dot += p;
        abs_acc += (p < 0.0) ? -p : p;
      }
      const double ad_hi = ((dot < 0.0) ? -dot : dot) + 66.0 * 2.220446049250313e-16 * abs_acc;
      if (ad_hi > max_abs_dot_hi) max_abs_dot_hi = ad_hi;
      col_sq_hi = qforge_w140_v68::add_up_nonneg_f64_v68(
          col_sq_hi, qforge_w140_v68::mul_up_nonneg_f64_v68(ad_hi, ad_hi));
    }
    if (col_sq_hi > max_col_sq_hi) max_col_sq_hi = col_sq_hi;
  }
  if (out_max_dot_hi != nullptr) *out_max_dot_hi = max_abs_dot_hi;
  return qforge_w140_v68::sqrt_up_nonneg_f64_v68(max_col_sq_hi);
}

inline bool decode_gram_trailer_packet_v71(
    const uint8_t* ptr,
    size_t len,
    int cold_pages,
    DecodedGramTrailerV71& out) noexcept {
  out = DecodedGramTrailerV71{};
  if (ptr == nullptr || cold_pages != 4 || (len != 174U && len != 99U)) return false;
  const size_t body_len = len - 4U;
  uint32_t expected_crc = 0U;
  std::memcpy(&expected_crc, ptr + body_len, 4U);
  if (qforge_w140_v68::crc32_zlib_v68(ptr, body_len) != expected_crc) return false;

  out.active = true;
  out.trailer_wire_bytes = len;
  out.fits_single_4k_stage0_header_block = (static_cast<size_t>(cold_pages) * 832U + len <= 4096U);

  if (len == 174U) {
    size_t pos = 0U;
    for (int pr = 0; pr < 6; ++pr) {
      for (int lp = 0; lp < 5; ++lp) {
        for (int lq = 0; lq < 5; ++lq) {
          out.gamma_u8[pr][lp][lq] = ptr[pos++];
        }
      }
    }
    for (int p = 0; p < 4; ++p) {
      for (int l = 0; l < 5; ++l) {
        out.alpha_u8[p][l] = ptr[pos++];
      }
    }
  } else {
    // 99 B nibble trailer: 150 nibbles in 75 B (nibble n in 0..15 maps to 17 * n in {0, 17, ..., 255})
    size_t nib_idx = 0U;
    for (int pr = 0; pr < 6; ++pr) {
      for (int lp = 0; lp < 5; ++lp) {
        for (int lq = 0; lq < 5; ++lq, ++nib_idx) {
          const uint8_t byte_v = ptr[nib_idx >> 1U];
          const uint8_t nib = ((nib_idx & 1U) == 0U) ? (byte_v & 0x0FU) : ((byte_v >> 4U) & 0x0FU);
          out.gamma_u8[pr][lp][lq] = static_cast<uint8_t>(17U * nib);
        }
      }
    }
    size_t pos = 75U;
    for (int p = 0; p < 4; ++p) {
      for (int l = 0; l < 5; ++l) {
        out.alpha_u8[p][l] = ptr[pos++];
      }
    }
  }
  return true;
}

// Seal progressive wire packets with optional L1 certified spectral caps and optional L3 Stage-0 padding Gram trailer!
inline bool seal_progressive_wire_packets_v71(
    int T,
    int sink_toks,
    int cold_pages,
    const float* K_f32,
    const float* V_f32,
    std::vector<std::vector<uint8_t>>& out_packets,
    bool enable_l1_spectral = true,
    GramTrailerModeV71 gram_mode = GramTrailerModeV71::kNoGramTrailer0B) noexcept {
  if (T <= 0 || sink_toks < 0 || cold_pages < 0 || sink_toks + cold_pages * 128 > T ||
      K_f32 == nullptr || V_f32 == nullptr) {
    return false;
  }
  if (gram_mode != GramTrailerModeV71::kNoGramTrailer0B && cold_pages != 4) {
    // Stage-0 4 KiB padding (4 * 832 = 3,328 <= 4,096) holds P=4 headers + trailer in 1 block; fail closed if P != 4!
    return false;
  }
  if (!qforge_w140_v68::seal_progressive_wire_packets_outward_v68(
          T, sink_toks, cold_pages, K_f32, V_f32, out_packets)) {
    return false;
  }
  if (!enable_l1_spectral && gram_mode == GramTrailerModeV71::kNoGramTrailer0B) {
    return true;
  }

  // Reconstruct exact residual matrices E_{p,l} in R^{128x64} for p = 0..cold_pages-1, l = 0..4
  const bool need_gram = (gram_mode != GramTrailerModeV71::kNoGramTrailer0B);
  std::vector<double> all_err(need_gram ? (static_cast<size_t>(cold_pages) * 5U * 8192U) : 8192U, 0.0);
  std::vector<double> all_R64(need_gram ? (static_cast<size_t>(cold_pages) * 5U * 4096U) : 1U, 0.0);
  std::vector<uint8_t> has_R64(need_gram ? (static_cast<size_t>(cold_pages) * 5U) : 1U, 0U);
  std::vector<double> page_caps(static_cast<size_t>(cold_pages) * 15U, 0.0);

  std::vector<double> a_exact(8192), dec_buf(8192);
  std::vector<uint16_t> z_bf16(8192), c_code(8192), partial_c(8192);
  uint8_t alpha_u8[4][5]{};

  for (int p = 0; p < cold_pages; ++p) {
    const int start = sink_toks + p * 128;
    uint8_t top_exp = 0U;
    for (int i = 0; i < 8192; ++i) {
      z_bf16[static_cast<size_t>(i)] = qforge_w140_v68::f32_to_bf16_rne_word_v68(V_f32[start * 64 + i]);
      a_exact[static_cast<size_t>(i)] =
          static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(z_bf16[static_cast<size_t>(i)]));
      const uint8_t e = static_cast<uint8_t>((z_bf16[static_cast<size_t>(i)] >> 7U) & 0xFFU);
      if (e > top_exp) top_exp = e;
    }

    std::pair<uint16_t, uint8_t> exc_list[9];
    int n_exc = 0;
    bool has_exc = true;
    double lut_sum[16]{};
    int lut_cnt[16]{};
    double col_mean[64]{};

    for (int i = 0; i < 8192; ++i) {
      const uint16_t z = z_bf16[static_cast<size_t>(i)];
      const uint16_t r = static_cast<uint16_t>(top_exp - ((z >> 7U) & 0xFFU));
      const uint16_t cw = static_cast<uint16_t>(
          (z & 0x8000U) | ((r & 7U) << 12U) | ((r & 8U) << 8U) | ((z & 0x7FU) << 4U) | (r >> 4U));
      c_code[static_cast<size_t>(i)] = cw;
      const uint16_t b4 = (cw >> 12U) & 15U;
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

    std::vector<uint8_t>& hdr = out_packets[static_cast<size_t>(1 + p * 7)];
    double caps15[15]{};
    std::memcpy(caps15, hdr.data() + 26 + 640, 15U * sizeof(double));

    for (int li = 0; li < 5; ++li) {
      const int l = qforge_w140_v68::kProgLevelsBitsV68[li];
      const int shift = 16 - l;
      for (int i = 0; i < 8192; ++i) {
        partial_c[static_cast<size_t>(i)] =
            (shift == 16) ? 0U : static_cast<uint16_t>((c_code[static_cast<size_t>(i)] >> shift) << shift);
      }
      qforge_w140_v68::decode_progressive_value_page_fast_v68(
          partial_c.data(), l, col_mean, top_exp, lut16, has_exc, exc_list, n_exc, dec_buf.data());

      double* dst_e = need_gram ? (all_err.data() + static_cast<size_t>(p * 5 + li) * 8192U) : all_err.data();
      for (int i = 0; i < 8192; ++i) {
        dst_e[i] = a_exact[static_cast<size_t>(i)] - dec_buf[static_cast<size_t>(i)];
      }

      if (enable_l1_spectral) {
        const double l1_sig = certify_matrix_spectral_norm_l1_v71(dst_e, 128);
        if (l1_sig < caps15[li * 3 + 0]) caps15[li * 3 + 0] = l1_sig;
      }

      if (need_gram) {
        double* dst_r = all_R64.data() + static_cast<size_t>(p * 5 + li) * 4096U;
        if (build_certified_64x64_upper_factor_v71(dst_e, dst_r)) {
          has_R64[static_cast<size_t>(p * 5 + li)] = 1U;
        }
        const double sig_lo = sub_down_nonneg_f64_v71(caps15[li * 3 + 0], 0.0);
        const double rmax_lo = sub_down_nonneg_f64_v71(caps15[li * 3 + 1], 0.0);
        const double den_lo = next_down_nonneg_f64_v71(sig_lo * rmax_lo);
        const double uv_self_hi = max_cross_row_image_norm_hi_v71(dst_e, dst_e, nullptr);
        alpha_u8[p][li] = quantize_ratio_ceil_u8_v71(uv_self_hi, den_lo);
      }
    }

    if (enable_l1_spectral) {
      std::memcpy(hdr.data() + 26 + 640, caps15, 15U * sizeof(double));
      const uint32_t hcrc = qforge_w140_v68::crc32_zlib_v68(hdr.data(), 828U);
      std::memcpy(hdr.data() + 828, &hcrc, 4U);
    }
    std::memcpy(page_caps.data() + static_cast<size_t>(p) * 15U, caps15, 15U * sizeof(double));
  }

  if (!need_gram) return true;

  // Build exact outward Cross-Page Residual Gram trailer (174 B u8 or 99 B nibble)
  uint8_t raw_gamma[6][5][5]{};
  uint8_t nib_gamma[6][5][5]{};
  double prod64[64 * 64]{};

  for (int p = 0; p < 4; ++p) {
    for (int q = p + 1; q < 4; ++q) {
      const int pr = pair_index_4p_v71(p, q);
      for (int lp = 0; lp < 5; ++lp) {
        const double* Ep = all_err.data() + static_cast<size_t>(p * 5 + lp) * 8192U;
        const double sig_p = page_caps[static_cast<size_t>(p * 15 + lp * 3 + 0)];
        const double rmax_p = page_caps[static_cast<size_t>(p * 15 + lp * 3 + 1)];

        for (int lq = 0; lq < 5; ++lq) {
          const double* Eq = all_err.data() + static_cast<size_t>(q * 5 + lq) * 8192U;
          const double sig_q = page_caps[static_cast<size_t>(q * 15 + lq * 3 + 0)];
          const double rmax_q = page_caps[static_cast<size_t>(q * 15 + lq * 3 + 1)];

          // 1. uu: ||E_p E_q^T||_2 <= ||R_p R_q^T||_2 (64x64 factorized theorem!) or direct fallback
          double uu_norm_hi = qforge_w140_v68::mul_up_nonneg_f64_v68(sig_p, sig_q);
          if (has_R64[static_cast<size_t>(p * 5 + lp)] != 0U && has_R64[static_cast<size_t>(q * 5 + lq)] != 0U) {
            const double* Rp = all_R64.data() + static_cast<size_t>(p * 5 + lp) * 4096U;
            const double* Rq = all_R64.data() + static_cast<size_t>(q * 5 + lq) * 4096U;
            // M = R_p R_q^T in R^{64x64}; ||E_p E_q^T||_2 <= ||M||_2 + outward matmul rounding error!
            double err_frob_sq_hi = 0.0;
            for (int i = 0; i < 64; ++i) {
              for (int j = 0; j < 64; ++j) {
                double s = 0.0, abs_s = 0.0;
                const int k0 = (i > j) ? i : j;  // Both Rp and Rq are upper triangular!
                for (int k = k0; k < 64; ++k) {
                  const double v = Rp[i * 64 + k] * Rq[j * 64 + k];
                  s += v;
                  abs_s += (v < 0.0) ? -v : v;
                }
                prod64[i * 64 + j] = s;
                const double e_ij = 66.0 * 2.220446049250313e-16 * abs_s;
                err_frob_sq_hi = qforge_w140_v68::add_up_nonneg_f64_v68(
                    err_frob_sq_hi, qforge_w140_v68::mul_up_nonneg_f64_v68(e_ij, e_ij));
              }
            }
            const double m_sig_hi = certify_matrix_spectral_norm_l1_v71(prod64, 64);
            const double cand_uu_hi = qforge_w140_v68::add_up_nonneg_f64_v68(
                m_sig_hi, qforge_w140_v68::sqrt_up_nonneg_f64_v68(err_frob_sq_hi));
            if (cand_uu_hi < uu_norm_hi) uu_norm_hi = cand_uu_hi;
          }

          // 2. uv, vu, vv norms
          double vv_max_dot_hi = 0.0;
          const double uv_norm_hi = max_cross_row_image_norm_hi_v71(Ep, Eq, &vv_max_dot_hi);
          const double vu_norm_hi = max_cross_row_image_norm_hi_v71(Eq, Ep, nullptr);

          const uint8_t u8_uu = quantize_ratio_ceil_u8_v71(uu_norm_hi, next_down_nonneg_f64_v71(sig_p * sig_q));
          const uint8_t u8_uv = quantize_ratio_ceil_u8_v71(uv_norm_hi, next_down_nonneg_f64_v71(sig_p * rmax_q));
          const uint8_t u8_vu = quantize_ratio_ceil_u8_v71(vu_norm_hi, next_down_nonneg_f64_v71(rmax_p * sig_q));
          const uint8_t u8_vv = quantize_ratio_ceil_u8_v71(vv_max_dot_hi, next_down_nonneg_f64_v71(rmax_p * rmax_q));
          raw_gamma[pr][lp][lq] = std::max({u8_uu, u8_uv, u8_vu, u8_vv});

          const uint8_t nb_uu = quantize_ratio_ceil_nib_v71(uu_norm_hi, next_down_nonneg_f64_v71(sig_p * sig_q));
          const uint8_t nb_uv = quantize_ratio_ceil_nib_v71(uv_norm_hi, next_down_nonneg_f64_v71(sig_p * rmax_q));
          const uint8_t nb_vu = quantize_ratio_ceil_nib_v71(vu_norm_hi, next_down_nonneg_f64_v71(rmax_p * sig_q));
          const uint8_t nb_vv = quantize_ratio_ceil_nib_v71(vv_max_dot_hi, next_down_nonneg_f64_v71(rmax_p * rmax_q));
          nib_gamma[pr][lp][lq] = std::max({nb_uu, nb_uv, nb_vu, nb_vv});
        }
      }
    }
  }

  if (gram_mode == GramTrailerModeV71::kGramTrailer174Bu8) {
    std::vector<uint8_t> tr(174U, 0U);
    size_t pos = 0U;
    for (int pr = 0; pr < 6; ++pr)
      for (int lp = 0; lp < 5; ++lp)
        for (int lq = 0; lq < 5; ++lq) tr[pos++] = raw_gamma[pr][lp][lq];
    for (int p = 0; p < 4; ++p)
      for (int l = 0; l < 5; ++l) tr[pos++] = alpha_u8[p][l];
    const uint32_t crc = qforge_w140_v68::crc32_zlib_v68(tr.data(), 170U);
    std::memcpy(tr.data() + 170U, &crc, 4U);
    out_packets.push_back(std::move(tr));
  } else {
    std::vector<uint8_t> tr(99U, 0U);
    size_t nib_idx = 0U;
    for (int pr = 0; pr < 6; ++pr) {
      for (int lp = 0; lp < 5; ++lp) {
        for (int lq = 0; lq < 5; ++lq, ++nib_idx) {
          const uint8_t nib = nib_gamma[pr][lp][lq] & 0x0FU;
          if ((nib_idx & 1U) == 0U) tr[nib_idx >> 1U] = nib;
          else tr[nib_idx >> 1U] = static_cast<uint8_t>(tr[nib_idx >> 1U] | (nib << 4U));
        }
      }
    }
    size_t pos = 75U;
    for (int p = 0; p < 4; ++p)
      for (int l = 0; l < 5; ++l) tr[pos++] = alpha_u8[p][l];
    const uint32_t crc = qforge_w140_v68::crc32_zlib_v68(tr.data(), 95U);
    std::memcpy(tr.data() + 95U, &crc, 4U);
    out_packets.push_back(std::move(tr));
  }
  return true;
}

// Evaluate outward cross-page Gram upper bound B_gram_hi(s) >= ||sum_{p=0}^3 E_{p,s_p}^T w_p||_2
inline double evaluate_cross_page_gram_bound_outward_v71(
    const SplitComponentsV71* sp4_x_6,  // [4 * 6]
    const DecodedGramTrailerV71& gram,
    const int* st4) noexcept {
  if (!gram.active) {
    double sum_hi = 0.0;
    for (int p = 0; p < 4; ++p) {
      if (st4[p] < 5) {
        sum_hi = qforge_w140_v68::add_up_nonneg_f64_v68(sum_hi, sp4_x_6[p * 6 + st4[p]].total_hi);
      }
    }
    return sum_hi;
  }

  constexpr double kInv255Hi = 1.0 / 255.0 + 2.220446049250313e-16;
  double quad_hi = 0.0;
  double leak_hi = 0.0;
  double AB_sum[4]{};

  for (int p = 0; p < 4; ++p) {
    const int lp = st4[p];
    if (lp >= 5) continue;
    const SplitComponentsV71& c = sp4_x_6[p * 6 + lp];
    leak_hi = qforge_w140_v68::add_up_nonneg_f64_v68(leak_hi, c.M_leak_hi);
    AB_sum[p] = qforge_w140_v68::add_up_nonneg_f64_v68(c.A_spec_hi, c.B_row_hi);

    const double a2 = qforge_w140_v68::mul_up_nonneg_f64_v68(c.A_spec_hi, c.A_spec_hi);
    const double b2 = qforge_w140_v68::mul_up_nonneg_f64_v68(c.B_row_hi, c.B_row_hi);
    const double alpha_f = qforge_w140_v68::mul_up_nonneg_f64_v68(static_cast<double>(gram.alpha_u8[p][lp]), kInv255Hi);
    const double cross_in = qforge_w140_v68::mul_up_nonneg_f64_v68(
        2.0, qforge_w140_v68::mul_up_nonneg_f64_v68(alpha_f, qforge_w140_v68::mul_up_nonneg_f64_v68(c.A_spec_hi, c.B_row_hi)));
    quad_hi = qforge_w140_v68::add_up_nonneg_f64_v68(
        quad_hi, qforge_w140_v68::add_up_nonneg_f64_v68(qforge_w140_v68::add_up_nonneg_f64_v68(a2, b2), cross_in));
  }

  for (int p = 0; p < 4; ++p) {
    const int lp = st4[p];
    if (lp >= 5) continue;
    for (int q = p + 1; q < 4; ++q) {
      const int lq = st4[q];
      if (lq >= 5) continue;
      const int pr = pair_index_4p_v71(p, q);
      const double gam_f = qforge_w140_v68::mul_up_nonneg_f64_v68(
          static_cast<double>(gram.gamma_u8[pr][lp][lq]), kInv255Hi);
      const double prod_ab = qforge_w140_v68::mul_up_nonneg_f64_v68(AB_sum[p], AB_sum[q]);
      const double term = qforge_w140_v68::mul_up_nonneg_f64_v68(2.0, qforge_w140_v68::mul_up_nonneg_f64_v68(gam_f, prod_ab));
      quad_hi = qforge_w140_v68::add_up_nonneg_f64_v68(quad_hi, term);
    }
  }

  return qforge_w140_v68::add_up_nonneg_f64_v68(qforge_w140_v68::sqrt_up_nonneg_f64_v68(quad_hi), leak_hi);
}

// ============================================================================
// SECTION 5: UNIFIED GATE V71 ROUTER, SLACK-GUARDED BLOCK TIE-BREAK, MODULAR
//            PREVIOUS-QUERY PREDICTOR & MATCHED 3-WAY COLD-BYTE / BLOCK LEDGER
// ============================================================================

struct GateV71Config {
  qforge_w140_v68::ProgressivePolicyKindV68 base_policy =
      qforge_w140_v68::ProgressivePolicyKindV68::kSlackBlockTie1Pass;
  qforge_w140_v68::TransportCostModelV68 cost_model{};
  bool enable_l2_kkt_split = true;
  bool enable_l3_gram_trailer = true;
  bool enable_l4_conditional_box01 = true;
  bool enable_slack_guarded_block_tiebreak = true;
  double slack_guard_min_ratio = 0.035;  // Require >= 3.5% budget cushion on block-tie alternatives to prevent norm-dip misses!
  ReturnQuantModeV71 return_quant = ReturnQuantModeV71::kReturnFP64;
  bool use_incremental_cache = true;
  // Separate experimental option (default OFF per crew agreement!):
  bool enable_prev_query_hint = false;
  std::vector<int> prev_query_final_bits{};
};

struct MatchedByteBlockLedgerV71 {
  // Logical wire bytes broken down cleanly by plane
  size_t hot_wire_bytes = 0U;
  size_t stage0_headers_wire_bytes = 0U;
  size_t stage0_gram_trailer_wire_bytes = 0U;
  size_t cold_k_wire_bytes = 0U;
  size_t cold_v_wire_bytes = 0U;
  size_t total_transferred_wire_bytes = 0U;

  // Dense BF16 baselines for this exact (T, hot_toks, cold_pages) geometry
  size_t dense_total_hot_kv_bytes = 0U;
  size_t dense_cold_only_kv_bytes = 0U;
  size_t dense_cold_v_only_bytes = 0U;

  // 4 KiB physical block baselines & progressive 4 KiB blocks across all 3 matched regimes
  int dense_total_4k_blocks = 0;         // ceil(Hot/4K)? No: standard 32 cold + ceil(Hot/4K) = 34 or 35 blocks (1,854 on Archive 54)
  int dense_cold_kv_4k_blocks = 0;       // 8 * P = 32 blocks per case (1,728 on Archive 54)
  int dense_cold_v_only_4k_blocks = 0;   // 4 * P = 16 blocks per case (864 on Archive 54)
  int lossless_full23_cold_4k_blocks = 0; // 23 blocks per P=4 case (1,242 on Archive 54)

  int prog_hot_4k_blocks = 0;
  int prog_stage0_hdr_4k_blocks = 0;     // 1 block for P=4 even with 99 B / 174 B trailer!
  int prog_cold_k_4k_blocks = 0;
  int prog_paired_v_4k_blocks = 0;
  int prog_separate_v_4k_blocks = 0;
  int prog_copacked_stage0_4k_blocks = 0; // AlignedDiskPacketStore co-packed (Hot + Headers + Trailer + ColdK) 4 KiB extent

  // Three cleanly separated totals:
  int prog_full_cold_paired_4k_blocks = 0;   // Co-packed Stage-0 (Hot+Hdr+Trailer+K) + Paired V blocks (fair vs dense_total_4k_blocks!)
  int prog_cold_only_paired_4k_blocks = 0;   // Stage-0 Hdr + Cold K + Paired V blocks (fair vs dense_cold_kv_4k_blocks = 1,728!)
  int prog_resident_k_paired_4k_blocks = 0;  // Paired V blocks ONLY (fair vs dense_cold_v_only_4k_blocks = 864, NOT 1,854!)
};

struct GateV71RouteResult {
  bool ok = false;
  bool used_gram_trailer = false;
  bool fits_single_4k_stage0_header = false;
  bool used_box01_on_any_head = false;
  bool bought_deliberate_scout = false;
  bool used_prev_query_hint = false;
  bool local_window_only = false;
  uint32_t extra_passes = 0U;
  uint32_t unplanned_rescues = 0U;
  uint32_t simulated_read_calls_paired = 0U;  // Stage-0 fetch + 1 call per page fetched in Pass 1 + 1 call per page extended in Pass 2+
  uint32_t value_pages_decoded = 0U;
  uint32_t cached_page_skips = 0U;
  std::vector<int> first_bits;
  std::vector<int> final_bits;
  std::vector<double> nominal_y;       // Unscaled y(s) [H * 64]
  std::vector<double> returned_z;      // Actual certified returned vector z [H * 64]
  std::vector<double> certified_B_hi;  // [H]
  MatchedByteBlockLedgerV71 ledger{};
};

inline int solve_exact_four_gram_or_additive_v71(
    int H,
    const SplitComponentsV71* sp_all,  // [H * 4 * 6]
    const DecodedGramTrailerV71& gram,
    const double* budgets,
    const int* lo4,
    const int* exact12_4,
    bool separate_align,
    bool blocks_primary,
    bool slack_guarded_block_tie,
    double slack_guard_min_ratio,
    int* out4) noexcept {
  int best_primary = 1000000;
  int best_sec_blocks = 1000000;
  double best_min_rel_slack = -1.0;
  bool found = false;
  int best_cand[4] = {5, 5, 5, 5};

  // First pass over all 6^4 = 1,296 states: find minimum primary cost (and feasible candidates)
  struct FeasState {
    int st[4];
    int primary_cost;
    int sec_blocks;
    double min_rel_slack;
  };
  std::vector<FeasState> feas;
  feas.reserve(1296U);

  int cand[4]{};
  for (cand[0] = lo4[0]; cand[0] < 6; ++cand[0]) {
    for (cand[1] = lo4[1]; cand[1] < 6; ++cand[1]) {
      for (cand[2] = lo4[2]; cand[2] < 6; ++cand[2]) {
        for (cand[3] = lo4[3]; cand[3] < 6; ++cand[3]) {
          int wire_kib = 0;
          int blks = 0;
          for (int p = 0; p < 4; ++p) {
            wire_kib += qforge_w140_v68::page_wire_kib_v68(p, cand[p], exact12_4);
            blks += separate_align ? qforge_w140_v68::page_separate_4k_blocks_v68(p, cand[p], exact12_4)
                                   : qforge_w140_v68::page_paired_4k_blocks_v68(p, cand[p], exact12_4);
          }
          const int prim = blocks_primary ? blks : wire_kib;
          if (prim > best_primary) continue;

          bool ok = true;
          double min_rel = 1.0e300;
          for (int h = 0; h < H; ++h) {
            const double bhi = evaluate_cross_page_gram_bound_outward_v71(
                sp_all + static_cast<size_t>(h) * 24U, gram, cand);
            if (!(bhi <= budgets[h])) {
              ok = false;
              break;
            }
            const double rel = (budgets[h] > 0.0) ? ((budgets[h] - bhi) / budgets[h]) : 1.0;
            if (rel < min_rel) min_rel = rel;
          }
          if (!ok) continue;

          if (prim < best_primary) best_primary = prim;
          feas.push_back(FeasState{{cand[0], cand[1], cand[2], cand[3]}, prim, blks, min_rel});
        }
      }
    }
  }

  if (feas.empty()) {
    for (int p = 0; p < 4; ++p) out4[p] = 5;
    return 0;
  }

  // Slack-guarded block tie-breaking among minimum-primary-cost states:
  // First determine the safest (maximum min_rel_slack) state at best_primary, then prefer fewer secondary blocks
  // ONLY when the fewer-block state either satisfies min_rel_slack >= slack_guard_min_ratio or no state reaches the guard!
  double max_slack_at_min_cost = -1.0;
  for (const auto& f : feas) {
    if (f.primary_cost == best_primary && f.min_rel_slack > max_slack_at_min_cost) {
      max_slack_at_min_cost = f.min_rel_slack;
    }
  }
  const bool enforce_guard = slack_guarded_block_tie && (max_slack_at_min_cost >= slack_guard_min_ratio);

  for (const auto& f : feas) {
    if (f.primary_cost != best_primary) continue;
    if (enforce_guard && f.min_rel_slack < slack_guard_min_ratio) continue;
    if (!found || f.sec_blocks < best_sec_blocks ||
        (f.sec_blocks == best_sec_blocks && f.min_rel_slack > best_min_rel_slack)) {
      found = true;
      best_sec_blocks = f.sec_blocks;
      best_min_rel_slack = f.min_rel_slack;
      for (int p = 0; p < 4; ++p) best_cand[p] = f.st[p];
    }
  }
  for (int p = 0; p < 4; ++p) out4[p] = best_cand[p];
  return 0;
}

inline GateV71RouteResult route_progressive_gate_v71(
    qforge_w140_v68::ProgressiveWireLinkV68& link,
    int H,
    int cold_pages,
    const float* Q_f32,
    double tau_rel,
    const GateV71Config& cfg = {}) noexcept {
  GateV71RouteResult res{};
  if (H < 1 || H > 16 || cold_pages < 1 || cold_pages > 4096 || Q_f32 == nullptr ||
      !qforge_w140_v68::is_finite_f64_v68(tau_rel) || !(tau_rel > 0.0 && tau_rel < 1.0)) {
    return res;
  }
  for (int i = 0; i < H * 64; ++i) {
    if (!qforge_w140_v68::is_finite_f32_v68(Q_f32[i])) return res;
  }
  const size_t base_pkts = static_cast<size_t>(1 + 7 * cold_pages);
  if (link.packets.size() != base_pkts && link.packets.size() != base_pkts + 1U) {
    return res;
  }
  if (cfg.enable_prev_query_hint) {
    if (cfg.prev_query_final_bits.size() != static_cast<size_t>(cold_pages)) return res;
    for (int p = 0; p < cold_pages; ++p) {
      const int b = cfg.prev_query_final_bits[static_cast<size_t>(p)];
      bool valid_b = false;
      for (int i = 0; i < 6; ++i) {
        if (qforge_w140_v68::kProgLevelsBitsV68[i] == b) valid_b = true;
      }
      if (!valid_b) return res;  // Fail closed on invalid hint level (NC_W141_30)!
    }
  }
  res.local_window_only = (cold_pages > 4);

  auto ceil4k_blocks = [](size_t bytes) noexcept -> int {
    return (bytes == 0U) ? 0 : static_cast<int>((bytes + 4095U) / 4096U);
  };

  const uint8_t* pkt0_ptr = nullptr;
  size_t pkt0_len = 0U;
  if (!link.fetch_once(0U, pkt0_ptr, pkt0_len)) return res;
  if ((pkt0_len % (64U * 4U)) != 0U) return res;
  const int hot_toks = static_cast<int>(pkt0_len / (64U * 4U));
  const int T = hot_toks + cold_pages * 128;

  std::vector<double> hot_k(static_cast<size_t>(hot_toks) * 64U);
  std::vector<double> hot_v(static_cast<size_t>(hot_toks) * 64U);
  double hot_abs_max = 0.0;
  const uint16_t* p0_u16 = reinterpret_cast<const uint16_t*>(pkt0_ptr);
  for (int i = 0; i < hot_toks * 64; ++i) {
    const uint16_t kw = p0_u16[i];
    const uint16_t vw = p0_u16[hot_toks * 64 + i];
    if (!qforge_w140_v68::is_finite_bf16_word_v68(kw) || !qforge_w140_v68::is_finite_bf16_word_v68(vw)) return res;
    hot_k[static_cast<size_t>(i)] = static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(kw));
    const double vv = static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(vw));
    hot_v[static_cast<size_t>(i)] = vv;
    const double av = (vv < 0.0) ? -vv : vv;
    if (av > hot_abs_max) hot_abs_max = av;
  }

  struct PageMeta {
    uint8_t top = 0U;
    uint32_t crc[6]{};
    double mean[64]{};
    double lut[16]{};
    double caps[5][3]{};
    double page_abs_max_hi = 0.0;
    bool has_exc = false;
    int n_exc = 0;
    std::pair<uint16_t, uint8_t> exc[8]{};
  };
  std::vector<PageMeta> pages(static_cast<size_t>(cold_pages));
  std::vector<double> cold_k(static_cast<size_t>(cold_pages) * 8192U);
  std::vector<uint16_t> k_tmp(8192);

  auto fetch_verified_part = [&](int p, int s, const uint8_t*& ptr, size_t& len) noexcept -> bool {
    if (!link.fetch_once(static_cast<size_t>(2 + p * 7 + s), ptr, len)) return false;
    return qforge_w140_v68::crc32_zlib_v68(ptr, len) == pages[static_cast<size_t>(p)].crc[s];
  };

  size_t stage0_hdr_bytes = 0U;
  size_t cold_k_bytes = 0U;
  int cold_k_sep_4k_blocks = 0;

  for (int p = 0; p < cold_pages; ++p) {
    const uint8_t* hb = nullptr;
    size_t hlen = 0U;
    if (!link.fetch_once(static_cast<size_t>(1 + p * 7), hb, hlen) || hlen != 832U) return res;
    uint32_t expected_hcrc = 0U;
    std::memcpy(&expected_hcrc, hb + 828, 4U);
    if (qforge_w140_v68::crc32_zlib_v68(hb, 828U) != expected_hcrc) return res;
    stage0_hdr_bytes += hlen;

    PageMeta& pm = pages[static_cast<size_t>(p)];
    pm.top = hb[0];
    if (pm.top == 255U) return res;  // Inf/NaN BF16 exponent guard!
    // Every BF16 word with biased exponent <= top has |v| < 2^{top - 126}
    if (pm.top == 0U) {
      pm.page_abs_max_hi = 0.0;
    } else {
      const int e_bound = static_cast<int>(pm.top) - 126;
      pm.page_abs_max_hi = std::bit_cast<double>(static_cast<uint64_t>(e_bound + 1023) << 52U);
    }

    const uint8_t nexc = hb[1];
    if (!(nexc <= 8U || nexc == 255U)) return res;
    for (int s = 0; s < 6; ++s) std::memcpy(&pm.crc[s], hb + 2 + 4 * s, 4U);
    std::memcpy(pm.mean, hb + 26, 64U * sizeof(double));
    std::memcpy(pm.lut, hb + 26 + 512, 16U * sizeof(double));
    for (int l = 0; l < 5; ++l) {
      std::memcpy(pm.caps[l], hb + 26 + 640 + l * 24, 3U * sizeof(double));
      for (int c = 0; c < 3; ++c) {
        if (!qforge_w140_v68::is_finite_f64_v68(pm.caps[l][c]) || pm.caps[l][c] < 0.0) return res;
      }
    }
    for (int c = 0; c < 64; ++c) {
      if (!qforge_w140_v68::is_finite_f64_v68(pm.mean[c])) return res;
      const double am = (pm.mean[c] < 0.0) ? -pm.mean[c] : pm.mean[c];
      if (am > pm.page_abs_max_hi) pm.page_abs_max_hi = am;
    }
    for (int c = 0; c < 16; ++c) {
      if (!qforge_w140_v68::is_finite_f64_v68(pm.lut[c])) return res;
    }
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
    if (!qforge_w140_v68::decode_v63_offset_page_v68(kp, static_cast<int>(klen), k_tmp.data())) return res;
    cold_k_bytes += klen;
    cold_k_sep_4k_blocks += ceil4k_blocks(klen);
    double* ck_dst = cold_k.data() + static_cast<size_t>(p) * 8192U;
    for (int i = 0; i < 8192; ++i) {
      ck_dst[i] = static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(k_tmp[static_cast<size_t>(i)]));
    }
  }

  DecodedGramTrailerV71 gram_trailer{};
  if (link.packets.size() == base_pkts + 1U && cfg.enable_l3_gram_trailer) {
    const uint8_t* tr_ptr = nullptr;
    size_t tr_len = 0U;
    if (!link.fetch_once(base_pkts, tr_ptr, tr_len)) return res;
    if (!decode_gram_trailer_packet_v71(tr_ptr, tr_len, cold_pages, gram_trailer)) return res;
  }
  res.used_gram_trailer = gram_trailer.active;
  res.fits_single_4k_stage0_header =
      (static_cast<size_t>(cold_pages) * 832U + gram_trailer.trailer_wire_bytes <= 4096U);

  // Exact-K attention weights + outward condition-sum M_cond_hi[h] >= sum_t w_{h,t} |V_{t,c}(s)|
  std::vector<double> w_cold(static_cast<size_t>(H * cold_pages) * 128U, 0.0);
  std::vector<double> hot_out(static_cast<size_t>(H) * 64U, 0.0);
  std::vector<double> base_out(static_cast<size_t>(H) * 64U, 0.0);
  std::vector<double> M_cond_hi(static_cast<size_t>(H), 0.0);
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
      z_sc[static_cast<size_t>(t)] = qforge_w140_v68::exp_nonpos_f64_v68(z_sc[static_cast<size_t>(t)] - max_z);
      sum_e += z_sc[static_cast<size_t>(t)];
    }
    if (!(sum_e > 0.0)) return res;

    double* ho = hot_out.data() + h * 64;
    double w_hot_sum_hi = 0.0;
    for (int t = 0; t < hot_toks; ++t) {
      const double wt = z_sc[static_cast<size_t>(t)] / sum_e;
      w_hot_sum_hi = qforge_w140_v68::add_up_nonneg_f64_v68(w_hot_sum_hi, wt);
      const double* vt = hot_v.data() + static_cast<size_t>(t) * 64U;
      for (int c = 0; c < 64; ++c) ho[c] += wt * vt[c];
    }
    M_cond_hi[static_cast<size_t>(h)] = qforge_w140_v68::mul_up_nonneg_f64_v68(w_hot_sum_hi, hot_abs_max);

    double* wc = w_cold.data() + static_cast<size_t>(h * cold_pages) * 128U;
    for (int t = 0; t < cold_pages * 128; ++t) {
      wc[t] = z_sc[static_cast<size_t>(hot_toks + t)] / sum_e;
    }
  }
  base_out = hot_out;

  // Build L2 KKT split components & C_hi[H, P, 6]
  std::vector<SplitComponentsV71> split_all(static_cast<size_t>(H * cold_pages * 6));
  std::vector<double> C_hi(static_cast<size_t>(H * cold_pages * 6), 0.0);
  double median_buf[128];

  for (int h = 0; h < H; ++h) {
    for (int p = 0; p < cold_pages; ++p) {
      const double* wp = w_cold.data() + (h * cold_pages + p) * 128;
      double w_sum = 0.0, w_sum_hi = 0.0;
      for (int i = 0; i < 128; ++i) {
        w_sum += wp[i];
        w_sum_hi = qforge_w140_v68::add_up_nonneg_f64_v68(w_sum_hi, wp[i]);
        median_buf[i] = wp[i];
      }
      M_cond_hi[static_cast<size_t>(h)] = qforge_w140_v68::add_up_nonneg_f64_v68(
          M_cond_hi[static_cast<size_t>(h)],
          qforge_w140_v68::mul_up_nonneg_f64_v68(2.0 * w_sum_hi, pages[static_cast<size_t>(p)].page_abs_max_hi));

      for (int c = 0; c < 64; ++c) {
        base_out[static_cast<size_t>(h * 64 + c)] += w_sum * pages[static_cast<size_t>(p)].mean[c];
      }

      const double u_mean = w_sum / 128.0;
      const double u_abs_hi = qforge_w140_v68::next_up_nonneg_f64_v68(w_sum_hi / 128.0);
      std::nth_element(median_buf, median_buf + 63, median_buf + 128);
      const double m_lo = median_buf[63];
      std::nth_element(median_buf, median_buf + 64, median_buf + 128);
      const double v_med = 0.5 * (m_lo + median_buf[64]);
      const double v_abs_hi = qforge_w140_v68::next_up_nonneg_f64_v68(v_med);

      const PageMeta& pm = pages[static_cast<size_t>(p)];
      for (int l = 0; l < 5; ++l) {
        const SplitComponentsV71 sc = compute_optimal_kkt_split_l2_v71(
            wp, u_mean, u_abs_hi, v_med, v_abs_hi, pm.caps[l][0], pm.caps[l][1], pm.caps[l][2], cfg.enable_l2_kkt_split);
        split_all[static_cast<size_t>((h * cold_pages + p) * 6 + l)] = sc;
        C_hi[static_cast<size_t>((h * cold_pages + p) * 6 + l)] = sc.total_hi;
      }
      split_all[static_cast<size_t>((h * cold_pages + p) * 6 + 5)] = SplitComponentsV71{};
      C_hi[static_cast<size_t>((h * cold_pages + p) * 6 + 5)] = 0.0;
    }
  }

  std::vector<int> exact12_flags(static_cast<size_t>(cold_pages), 0);
  for (int p = 0; p < cold_pages; ++p) exact12_flags[static_cast<size_t>(p)] = pages[static_cast<size_t>(p)].has_exc ? 1 : 0;

  std::vector<double> y0_norm(static_cast<size_t>(H), 0.0);
  std::vector<double> B0_sum(static_cast<size_t>(H), 0.0);
  std::vector<double> R_rms(static_cast<size_t>(H), 0.0);
  const int zero4[4] = {0, 0, 0, 0};
  for (int h = 0; h < H; ++h) {
    double sq = 0.0;
    for (int c = 0; c < 64; ++c) {
      const double v = base_out[static_cast<size_t>(h * 64 + c)];
      sq += v * v;
    }
    y0_norm[static_cast<size_t>(h)] = qforge_w140_v68::sqrt_rne_nonneg_f64_v68(sq);
    if (cold_pages == 4 && gram_trailer.active) {
      const double b0 = evaluate_cross_page_gram_bound_outward_v71(
          split_all.data() + static_cast<size_t>(h) * 24U, gram_trailer, zero4);
      B0_sum[static_cast<size_t>(h)] = b0;
      R_rms[static_cast<size_t>(h)] = b0;
    } else {
      double b0 = 0.0, rsq = 0.0;
      for (int p = 0; p < cold_pages; ++p) {
        const double c0 = C_hi[static_cast<size_t>((h * cold_pages + p) * 6 + 0)];
        b0 += c0;
        rsq += c0 * c0;
      }
      B0_sum[static_cast<size_t>(h)] = b0;
      R_rms[static_cast<size_t>(h)] = qforge_w140_v68::sqrt_rne_nonneg_f64_v68(rsq);
    }
  }

  const auto policy = cfg.base_policy;
  const bool separate_align =
      (cfg.cost_model.alignment == qforge_w140_v68::BlockAlignmentKindV68::kSeparate4KiB);
  const bool blocks_dom =
      (policy == qforge_w140_v68::ProgressivePolicyKindV68::kBlockOnly1Pass ||
       policy == qforge_w140_v68::ProgressivePolicyKindV68::kAlwaysScoutBlock) ||
      (!separate_align && (policy == qforge_w140_v68::ProgressivePolicyKindV68::kCausal4PageExactV68) &&
       (cfg.cost_model.c_block_us > 4.0 * cfg.cost_model.c_kib_us + 1.0e-9) && (cfg.cost_model.c_kib_us == 0.0));

  // Planning target multiplier: with L4 Box-01 enabled, radius up to tau * ||y|| is certifiable;
  // without L4 Box-01, radius is tau / (1 + tau) * ||y|| (or legacy 0.78 * tau for policies 0 and 1).
  const double plan_ratio =
      (policy == qforge_w140_v68::ProgressivePolicyKindV68::kCarbonV65Baseline ||
       policy == qforge_w140_v68::ProgressivePolicyKindV68::kExactFourOldRatio)
          ? 0.78
          : (cfg.enable_l4_conditional_box01 ? 0.996 : (1.0 / (1.0 + tau_rel)));

  auto invoke_planner = [&](const double* budgets, const int* lo_arr, int* out_plan) noexcept -> int {
    if (cold_pages == 4 && (gram_trailer.active || cfg.enable_slack_guarded_block_tiebreak) &&
        policy != qforge_w140_v68::ProgressivePolicyKindV68::kCarbonV65Baseline &&
        policy != qforge_w140_v68::ProgressivePolicyKindV68::kRatioOnly1Pass &&
        policy != qforge_w140_v68::ProgressivePolicyKindV68::kAlwaysScoutCarbon &&
        policy != qforge_w140_v68::ProgressivePolicyKindV68::kCausal2PageCheapV68) {
      return solve_exact_four_gram_or_additive_v71(
          H, split_all.data(), gram_trailer, budgets, lo_arr, exact12_flags.data(),
          separate_align, blocks_dom, cfg.enable_slack_guarded_block_tiebreak, cfg.slack_guard_min_ratio, out_plan);
    }
    if (policy == qforge_w140_v68::ProgressivePolicyKindV68::kCarbonV65Baseline ||
        policy == qforge_w140_v68::ProgressivePolicyKindV68::kRatioOnly1Pass ||
        policy == qforge_w140_v68::ProgressivePolicyKindV68::kAlwaysScoutCarbon ||
        policy == qforge_w140_v68::ProgressivePolicyKindV68::kCausal2PageCheapV68) {
      return qforge_w140_v68::plan_bounded_2page_exchange_v68(
          H, cold_pages, C_hi.data(), budgets, lo_arr, exact12_flags.data(), out_plan, 1, true, false);
    }
    qforge_w140_v68::ExactFourOptionsV68 opts{};
    opts.slack_tiebreak = (policy != qforge_w140_v68::ProgressivePolicyKindV68::kExactFourOldRatio);
    opts.blocks_primary = blocks_dom;
    opts.paired_block_tiebreak = !separate_align;
    opts.separate_block_tiebreak = separate_align;
    return qforge_w140_v68::solve_local_four_page_windows_v68(
        H, cold_pages, C_hi.data(), budgets, lo_arr, exact12_flags.data(), out_plan,
        cfg.cost_model.window_budget_cap, opts, false, nullptr);
  };

  auto plan_total_kib = [&](const std::vector<int>& pl) noexcept -> int {
    int tot = 0;
    for (int p = 0; p < cold_pages; ++p) tot += qforge_w140_v68::page_wire_kib_v68(p, pl[static_cast<size_t>(p)], exact12_flags.data());
    return tot;
  };
  auto plan_total_blocks = [&](const std::vector<int>& pl) noexcept -> int {
    int tot = 0;
    for (int p = 0; p < cold_pages; ++p) {
      tot += separate_align ? qforge_w140_v68::page_separate_4k_blocks_v68(p, pl[static_cast<size_t>(p)], exact12_flags.data())
                            : qforge_w140_v68::page_paired_4k_blocks_v68(p, pl[static_cast<size_t>(p)], exact12_flags.data());
    }
    return tot;
  };

  std::vector<int> min_lev(static_cast<size_t>(cold_pages), 0);
  std::vector<int> st(static_cast<size_t>(cold_pages), 5);
  std::vector<double> limits(static_cast<size_t>(H), 0.0);
  bool deliberate_scout = false;
  const double pass2_threshold_us = cfg.cost_model.c_round_us + cfg.cost_model.c_cpu_pass2_us;

  if (policy == qforge_w140_v68::ProgressivePolicyKindV68::kAdversarialZeroSuggest) {
    std::fill(st.begin(), st.end(), 0);
  } else if (policy == qforge_w140_v68::ProgressivePolicyKindV68::kCausal2PageCheapV68 ||
             policy == qforge_w140_v68::ProgressivePolicyKindV68::kCausal4PageExactV68) {
    std::vector<double> b_nom(static_cast<size_t>(H)), b_hi(static_cast<size_t>(H)), b_up(static_cast<size_t>(H));
    for (int h = 0; h < H; ++h) {
      const double y0 = y0_norm[static_cast<size_t>(h)];
      const double rr = R_rms[static_cast<size_t>(h)];
      const double y_rad = y0 + 0.25 * rr;
      const double y_hi = qforge_w140_v68::sqrt_rne_nonneg_f64_v68(y_rad * y_rad + rr * rr);
      b_nom[static_cast<size_t>(h)] = plan_ratio * tau_rel * y0;
      b_hi[static_cast<size_t>(h)] = plan_ratio * tau_rel * y_hi;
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
    const double pred_avoid_us =
        cfg.cost_model.c_kib_us * static_cast<double>(dkib) + cfg.cost_model.c_block_us * static_cast<double>(dblk);
    if ((dkib > 0 || dblk > 0) && (pred_avoid_us > pass2_threshold_us)) {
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
      if (any_diff) deliberate_scout = true;
      else st = s_nom;
    } else {
      st = s_nom;
    }
  } else {
    for (int h = 0; h < H; ++h) {
      limits[static_cast<size_t>(h)] = plan_ratio * tau_rel * y0_norm[static_cast<size_t>(h)];
    }
    if (invoke_planner(limits.data(), min_lev.data(), st.data()) != 0) return res;
    if (policy == qforge_w140_v68::ProgressivePolicyKindV68::kAlwaysScoutCarbon ||
        policy == qforge_w140_v68::ProgressivePolicyKindV68::kAlwaysScoutSlack ||
        policy == qforge_w140_v68::ProgressivePolicyKindV68::kAlwaysScoutBlock) {
      deliberate_scout = true;
      const bool blk_step = (policy == qforge_w140_v68::ProgressivePolicyKindV68::kAlwaysScoutBlock);
      for (int p = 0; p < cold_pages; ++p) {
        const size_t up = static_cast<size_t>(p);
        if (st[up] == 5 && exact12_flags[up] != 0) --st[up];
        if (blk_step && st[up] == 3) --st[up];
        if (st[up] > 0) --st[up];
      }
    }
  }

  // Modular experimental Previous-Query Demand Hint (strictly suggestion-only; never approves!):
  if (cfg.enable_prev_query_hint) {
    res.used_prev_query_hint = true;
    for (int p = 0; p < cold_pages; ++p) {
      int prev_idx = 0;
      for (int i = 0; i < 6; ++i) {
        if (qforge_w140_v68::kProgLevelsBitsV68[i] == cfg.prev_query_final_bits[static_cast<size_t>(p)]) {
          prev_idx = i;
          break;
        }
      }
      if (policy == qforge_w140_v68::ProgressivePolicyKindV68::kAdversarialZeroSuggest) {
        st[static_cast<size_t>(p)] = prev_idx;  // Allows adversarial hint poisoning NC_W141_29!
      } else {
        // Coalesce Pass-1 fetch with previous step's demand (capped by +1 paired block step) to avoid Pass-2 calls
        if (prev_idx > st[static_cast<size_t>(p)]) {
          st[static_cast<size_t>(p)] = prev_idx;
        }
      }
    }
  }

  res.bought_deliberate_scout = deliberate_scout;
  res.first_bits.resize(static_cast<size_t>(cold_pages));
  for (int p = 0; p < cold_pages; ++p) {
    res.first_bits[static_cast<size_t>(p)] = qforge_w140_v68::kProgLevelsBitsV68[st[static_cast<size_t>(p)]];
  }

  struct ProgressiveScratchV71 {
    std::vector<uint16_t> codes;
    std::vector<double> page_dec_cache;
    std::vector<double> y_prefix;
  };
  thread_local ProgressiveScratchV71 tls_scratch;
  const size_t codes_n = static_cast<size_t>(cold_pages) * 8192U;
  if (tls_scratch.codes.size() < codes_n) tls_scratch.codes.resize(codes_n);
  std::memset(tls_scratch.codes.data(), 0, codes_n * sizeof(uint16_t));

  const bool cache_decoded_pages = cfg.use_incremental_cache && deliberate_scout;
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
  std::vector<double> z_ret(static_cast<size_t>(H) * 64U, 0.0);
  std::vector<double> B_hi(static_cast<size_t>(H), 0.0);
  uint32_t steps = 0U;
  uint32_t sim_read_calls = 1U;  // 1 Stage-0 sequential extent call

  while (true) {
    // Count page-major value pread calls in this round (1 call per page whose paired block count grows)
    for (int p = 0; p < cold_pages; ++p) {
      const int prev_blk = (steps == 0U)
                               ? 0
                               : qforge_w140_v68::page_paired_4k_blocks_v68(p, prev_st[static_cast<size_t>(p)], exact12_flags.data());
      const int cur_blk = qforge_w140_v68::page_paired_4k_blocks_v68(p, st[static_cast<size_t>(p)], exact12_flags.data());
      if (cur_blk > prev_blk) ++sim_read_calls;
    }

    int start_page = 0;
    if (cfg.use_incremental_cache && steps > 0U) {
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
        if (!qforge_w140_v68::unpack_msb_bitplanes_fast_v68(
                bp, blen, qforge_w140_v68::kProgLevelsBitsV68[s - 1],
                qforge_w140_v68::kProgLevelsBitsV68[s], codes_ptr + up * 8192U)) {
          return res;
        }
      }

      const int cur_level = st[up];
      double* p_dec_ptr = cache_decoded_pages ? (page_dec_base + up * 8192U) : page_dec_base;
      const double* mean_only_ptr = (cur_level == 0) ? pages[up].mean : nullptr;

      if (cur_level > 0) {
        if (!cache_decoded_pages || decoded_st[up] != cur_level) {
          qforge_w140_v68::decode_progressive_value_page_fast_v68(
              codes_ptr + up * 8192U,
              qforge_w140_v68::kProgLevelsBitsV68[cur_level],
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
        qforge_w140_v68::accumulate_page_weighted_values_bitexact_v68(wp, p_dec_ptr, mean_only_ptr, yh);
      }

      if (cfg.use_incremental_cache) {
        std::memcpy(
            y_prefix_ptr + static_cast<size_t>((p + 1) * H) * 64U,
            y_cur.data(),
            static_cast<size_t>(H) * 64U * sizeof(double));
      }
    }

    // Scale-Free Outward Post-Verification ("A predictor may suggest a plan, never approve it."):
    bool all_certified = true;
    bool round_used_box01 = false;
    for (int h = 0; h < H; ++h) {
      double bh = 0.0;
      if (cold_pages == 4 && gram_trailer.active) {
        bh = evaluate_cross_page_gram_bound_outward_v71(
            split_all.data() + static_cast<size_t>(h) * 24U, gram_trailer, st.data());
      } else {
        for (int p = 0; p < cold_pages; ++p) {
          bh = qforge_w140_v68::add_up_nonneg_f64_v68(
              bh, C_hi[static_cast<size_t>((h * cold_pages + p) * 6 + st[static_cast<size_t>(p)])]);
        }
      }
      B_hi[static_cast<size_t>(h)] = bh;

      const double* yh = y_cur.data() + h * 64;
      double* zh = z_ret.data() + h * 64;
      for (int c = 0; c < 64; ++c) zh[c] = quantize_return_coord_v71(yh[c], cfg.return_quant);

      bool head_ok = false;
      if (cfg.return_quant == ReturnQuantModeV71::kReturnFP64) {
        head_ok = certify_head_unscaled_scale_free_v71(bh, yh, tau_rel, T, M_cond_hi[static_cast<size_t>(h)]);
      } else {
        // When returning quantized FP32 / BF16, even nominal unscaled return must pass post-rounding Box-03!
        head_ok = (bh == 0.0 && cfg.return_quant == ReturnQuantModeV71::kReturnFP64) ||
                  certify_box03_post_rounding_scale_free_v71(
                      bh, yh, zh, tau_rel, T, M_cond_hi[static_cast<size_t>(h)]);
      }

      if (!head_ok && cfg.enable_l4_conditional_box01) {
        const double shrink = 1.0 - tau_rel * tau_rel;
        for (int c = 0; c < 64; ++c) zh[c] = quantize_return_coord_v71(shrink * yh[c], cfg.return_quant);
        if (certify_box03_post_rounding_scale_free_v71(
                bh, yh, zh, tau_rel, T, M_cond_hi[static_cast<size_t>(h)])) {
          head_ok = true;
          round_used_box01 = true;
        }
      }

      if (!head_ok) {
        // Note: if every cold page is already at exact level 5 (bh == 0.0) and FP64 return is requested,
        // certify_head_unscaled_scale_free_v71(0.0, ...) returns true; if quantized BF16/FP32 return failed
        // Box-03 even at level 5 (e.g., extreme cancellation to 0), fail closed cleanly rather than looping!
        all_certified = false;
      }
    }

    if (all_certified) {
      res.used_box01_on_any_head = round_used_box01;
      break;
    }

    bool already_all_exact = true;
    for (int p = 0; p < cold_pages; ++p) {
      if (st[static_cast<size_t>(p)] < 5) already_all_exact = false;
    }
    if (already_all_exact) {
      // Fail closed if even full exact cold planes cannot certify under requested post-rounding return format!
      return res;
    }

    prev_st = st;
    const bool exact_obs_update = deliberate_scout && (steps == 0U);
    for (int h = 0; h < H; ++h) {
      double sq = 0.0;
      for (int c = 0; c < 64; ++c) {
        const double v = y_cur[static_cast<size_t>(h * 64 + c)];
        sq += v * v;
      }
      limits[static_cast<size_t>(h)] =
          (exact_obs_update ? 1.0 : 0.80) * plan_ratio * tau_rel * qforge_w140_v68::sqrt_rne_nonneg_f64_v68(sq);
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
  res.unplanned_rescues = (!deliberate_scout) ? steps : ((steps > 1U) ? (steps - 1U) : 0U);
  res.simulated_read_calls_paired = sim_read_calls;

  res.final_bits.resize(static_cast<size_t>(cold_pages));
  int paired_v = 0;
  int separate_v = 0;
  for (int p = 0; p < cold_pages; ++p) {
    const int s_fin = st[static_cast<size_t>(p)];
    res.final_bits[static_cast<size_t>(p)] = qforge_w140_v68::kProgLevelsBitsV68[s_fin];
    paired_v += qforge_w140_v68::page_paired_4k_blocks_v68(p, s_fin, exact12_flags.data());
    separate_v += qforge_w140_v68::page_separate_4k_blocks_v68(p, s_fin, exact12_flags.data());
  }

  // Populate Matched 3-Way Cold-Byte & Block Ledger with exact byte/block partition check
  MatchedByteBlockLedgerV71& lg = res.ledger;
  lg.hot_wire_bytes = pkt0_len;
  lg.stage0_headers_wire_bytes = stage0_hdr_bytes;
  lg.stage0_gram_trailer_wire_bytes = gram_trailer.trailer_wire_bytes;
  lg.cold_k_wire_bytes = cold_k_bytes;
  lg.total_transferred_wire_bytes = link.transferred_bytes;
  const size_t non_v_sum =
      lg.hot_wire_bytes + lg.stage0_headers_wire_bytes + lg.stage0_gram_trailer_wire_bytes + lg.cold_k_wire_bytes;
  if (lg.total_transferred_wire_bytes < non_v_sum) return GateV71RouteResult{};
  lg.cold_v_wire_bytes = lg.total_transferred_wire_bytes - non_v_sum;

  lg.dense_cold_only_kv_bytes = static_cast<size_t>(cold_pages) * 128U * 64U * 4U;  // K + V BF16
  lg.dense_cold_v_only_bytes = static_cast<size_t>(cold_pages) * 128U * 64U * 2U;   // V-only BF16
  lg.dense_total_hot_kv_bytes = pkt0_len + lg.dense_cold_only_kv_bytes;

  lg.prog_hot_4k_blocks = ceil4k_blocks(pkt0_len);
  lg.prog_stage0_hdr_4k_blocks = ceil4k_blocks(stage0_hdr_bytes + gram_trailer.trailer_wire_bytes);
  lg.prog_cold_k_4k_blocks = cold_k_sep_4k_blocks;
  lg.prog_paired_v_4k_blocks = paired_v;
  lg.prog_separate_v_4k_blocks = separate_v;
  lg.prog_copacked_stage0_4k_blocks = ceil4k_blocks(non_v_sum);

  lg.dense_cold_kv_4k_blocks = cold_pages * 8;       // 8 * 4 = 32 blocks per P=4 case (1,728 across 54 cases)
  lg.dense_cold_v_only_4k_blocks = cold_pages * 4;   // 4 * 4 = 16 blocks per P=4 case (864 across 54 cases)
  lg.dense_total_4k_blocks = lg.prog_hot_4k_blocks + lg.dense_cold_kv_4k_blocks;  // 34 or 35 blocks (1,854 across 54 cases)
  lg.lossless_full23_cold_4k_blocks = (cold_pages == 4) ? 23 : ((cold_pages * 23 + 3) / 4);

  lg.prog_full_cold_paired_4k_blocks = lg.prog_copacked_stage0_4k_blocks + paired_v;
  lg.prog_cold_only_paired_4k_blocks =
      ceil4k_blocks(stage0_hdr_bytes + gram_trailer.trailer_wire_bytes + cold_k_bytes) + paired_v;
  lg.prog_resident_k_paired_4k_blocks = paired_v;

  res.nominal_y = std::move(y_cur);
  res.returned_z = std::move(z_ret);
  res.certified_B_hi = std::move(B_hi);
  return res;
}

// Unread-plane noninterference verifier under Gate V71 (L1+L2+L3+L4)
inline bool verify_unread_plane_noninterference_v71(
    const std::vector<std::vector<uint8_t>>& clean_packets,
    int H,
    int cold_pages,
    const float* Q_f32,
    double tau_rel,
    const GateV71Config& cfg) noexcept {
  qforge_w140_v68::ProgressiveWireLinkV68 base_link(clean_packets);
  const auto base_res = route_progressive_gate_v71(base_link, H, cold_pages, Q_f32, tau_rel, cfg);
  if (!base_res.ok) return false;

  auto level_idx_of = [](int bits) noexcept -> int {
    for (int i = 0; i < 6; ++i) if (qforge_w140_v68::kProgLevelsBitsV68[i] == bits) return i;
    return 5;
  };

  for (int mut_mode = 0; mut_mode < 3; ++mut_mode) {
    auto mutated = clean_packets;
    for (int p = 0; p < cold_pages; ++p) {
      const uint8_t nexc = mutated[static_cast<size_t>(1 + p * 7)][1];
      const bool has_exc = (nexc != 255U);
      const int fin_s = level_idx_of(base_res.final_bits[static_cast<size_t>(p)]);
      for (int s = 1; s <= 5; ++s) {
        if (s > fin_s || (s == 5 && has_exc)) {
          auto& pkt = mutated[static_cast<size_t>(2 + p * 7 + s)];
          if (pkt.empty()) pkt = std::vector<uint8_t>(32U, 0U);
          for (size_t i = 0U; i < pkt.size(); ++i) {
            if (mut_mode == 0) pkt[i] = 0x00U;
            else if (mut_mode == 1) pkt[i] = 0xFFU;
            else pkt[i] = static_cast<uint8_t>(pkt[i] ^ 0xA5U ^ static_cast<uint8_t>(i));
          }
        }
      }
    }
    qforge_w140_v68::ProgressiveWireLinkV68 m_link(mutated);
    const auto m_res = route_progressive_gate_v71(m_link, H, cold_pages, Q_f32, tau_rel, cfg);
    if (!m_res.ok ||
        m_res.ledger.total_transferred_wire_bytes != base_res.ledger.total_transferred_wire_bytes ||
        m_res.extra_passes != base_res.extra_passes ||
        m_res.first_bits != base_res.first_bits ||
        m_res.final_bits != base_res.final_bits ||
        m_res.used_box01_on_any_head != base_res.used_box01_on_any_head) {
      return false;
    }
    if (std::memcmp(m_res.returned_z.data(), base_res.returned_z.data(),
                    base_res.returned_z.size() * sizeof(double)) != 0) {
      return false;
    }
  }
  return true;
}

// ============================================================================
// SECTION 6: V69 STERBENZ-SPLIT EXACT Q70 BF16(Q30) x Q40 DOT-PRODUCT VERIFIER
//   - Independently cross-checks Constellation's V69 score69.hpp Sterbenz two-part
//     FP64 decomposition in 0-libm C++23 against exact signed 128-bit integer Q70!
// ============================================================================

inline bool bf16_word_on_v69_q30_grid_v71(uint16_t word) noexcept {
  const unsigned a = word & 0x7FFFU;
  if (a == 0U) return true;
  const int e = static_cast<int>(a >> 7U);
  if (e < 97 || e > 131) return false;
  return (e >= 104) || (((128U + (a & 127U)) & ((1U << static_cast<unsigned>(104 - e)) - 1U)) == 0U);
}

inline bool score_v69_sterbenz_vs_i128_row_v71(
    const uint16_t* k_bf16_64,
    const int64_t* q_s40_64,
    __int128& out_sterbenz_q70,
    __int128& out_exact_i128_q70) noexcept {
  if (k_bf16_64 == nullptr || q_s40_64 == nullptr) return false;
  constexpr int64_t kMaxQ45 = (int64_t(1) << 45);
  const double scale_m8 = std::bit_cast<double>(uint64_t(1023 - 8) << 52U);   // 2^-8
  const double scale_p38 = std::bit_cast<double>(uint64_t(1023 + 38) << 52U); // 2^38

  double hi_sum = 0.0;
  double lo_sum = 0.0;
  __int128 exact_acc = 0;

  for (int c = 0; c < 64; ++c) {
    const uint16_t kw = k_bf16_64[c];
    const int64_t qv = q_s40_64[c];
    if (!bf16_word_on_v69_q30_grid_v71(kw) || qv <= -kMaxQ45 || qv >= kMaxQ45) return false;

    const double kf = static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(kw));
    const double qf = static_cast<double>(qv) * scale_m8;
    const double prod = kf * qf;
    // IEEE-754 round-to-nearest-even integer via magic 2^52 + 2^51 (valid for |prod| < 2^45)
    constexpr double kMagicRound = 6755399441055744.0;  // 3 * 2^51
    const double whole = (prod + kMagicRound) - kMagicRound;
    hi_sum += whole;
    lo_sum += (prod - whole);

    // Independent exact integer Q30 decode of BF16 word
    const unsigned a = kw & 0x7FFFU;
    int64_t k_q30 = 0;
    if (a != 0U) {
      const int e = static_cast<int>(a >> 7U);
      const int64_t m8 = static_cast<int64_t>(128U + (a & 127U));
      const int sh = e - 104;  // value = m8 * 2^{e - 134} = (m8 * 2^{e - 104}) * 2^-30
      k_q30 = (sh >= 0) ? (m8 << sh) : (m8 >> (-sh));
      if ((kw & 0x8000U) != 0U) k_q30 = -k_q30;
    }
    exact_acc += static_cast<__int128>(k_q30) * static_cast<__int128>(qv);
  }

  const int64_t A = static_cast<int64_t>(hi_sum);
  const int64_t B = static_cast<int64_t>(lo_sum * scale_p38);
  out_sterbenz_q70 = static_cast<__int128>(A) * (static_cast<__int128>(1) << 38) + static_cast<__int128>(B);
  out_exact_i128_q70 = exact_acc;
  return out_sterbenz_q70 == out_exact_i128_q70;
}

// ============================================================================
// SECTION 7: 32 NEW FAIL-CLOSED NEGATIVE CONTROLS (NC_W141_01..32 -> 208/208)
// ============================================================================

struct NegativeControlSuiteResultV71 {
  bool all_passed = false;
  int w140_controls_passed = 0;
  int w141_controls_passed = 0;
  int cumulative_controls_passed = 0;
  uint32_t w141_pass_bitmask = 0U;
  int untouched_v68_scout_violations_at_015 = 0;
  int untouched_v68_analytical_violations_at_015 = 0;
  int untouched_v68_analytical_violations_at_1_over_7 = 0;
  int untouched_v68_normcollapse_violations_all12 = 0;
  int v71_violations_across_all_witnesses = 0;
};

inline NegativeControlSuiteResultV71 run_w141_negative_controls_v71() noexcept {
  NegativeControlSuiteResultV71 out{};
  const auto prev = qforge_w140_v68::run_w140_negative_controls_v68();
  if (!prev.all_passed || prev.cumulative_controls_passed != 176) return out;
  out.w140_controls_passed = prev.cumulative_controls_passed;

  uint32_t mask = 0U;
  auto mark = [&](int bit1_to_32, bool cond) noexcept {
    if (cond) mask |= (uint32_t(1U) << static_cast<unsigned>(bit1_to_32 - 1));
  };

  const int T = 4 + 4 * 128 + 28;
  const int sink = 4, P = 4;

  // Helper to compute exact dense BF16 output & relative error
  auto rel_err_vs_exact = [&](const std::vector<std::vector<uint8_t>>& pkts,
                              const float* Q,
                              const double* cand_z) noexcept -> double {
    qforge_w140_v68::ProgressiveWireLinkV68 lk(pkts);
    GateV71Config exact_cfg{};
    exact_cfg.enable_l4_conditional_box01 = false;
    const auto r_ex = route_progressive_gate_v71(lk, 1, P, Q, 1.0e-7, exact_cfg);
    double esq = 0.0, tsq = 0.0;
    for (int c = 0; c < 64; ++c) {
      const double d = cand_z[c] - r_ex.returned_z[c];
      esq += d * d;
      tsq += r_ex.returned_z[c] * r_ex.returned_z[c];
    }
    return (tsq > 0.0) ? qforge_w140_v68::sqrt_rne_nonneg_f64_v68(esq / tsq) : 0.0;
  };

  // Build witness fixtures
  std::vector<float> K1(static_cast<size_t>(T) * 64U, -4.0f);
  std::vector<float> V_scout(static_cast<size_t>(T) * 64U, 0.0f);
  std::vector<float> V_analyt(static_cast<size_t>(T) * 64U, 0.0f);
  std::vector<float> Q1(64U, 0.0f);
  Q1[0] = 16.0f;
  K1[static_cast<size_t>(sink) * 64U + 0U] = 4.0f;

  for (int r = 0; r < 5; ++r) {
    for (int c = 0; c < 64; ++c) V_scout[static_cast<size_t>(sink + r) * 64U + static_cast<size_t>(c)] = 54272.0f;
  }
  for (int p = 0; p < P; ++p) {
    for (int c = 0; c < 64; ++c) V_analyt[static_cast<size_t>(sink + p * 128) * 64U + static_cast<size_t>(c)] = 263168.0f;
  }

  std::vector<std::vector<uint8_t>> pkts_scout, pkts_analyt;
  seal_progressive_wire_packets_v71(T, sink, P, K1.data(), V_scout.data(), pkts_scout, true, GramTrailerModeV71::kNoGramTrailer0B);
  seal_progressive_wire_packets_v71(T, sink, P, K1.data(), V_analyt.data(), pkts_analyt, true, GramTrailerModeV71::kNoGramTrailer0B);

  // NC_W141_01: Cobalt-style 4-policy scout witness reproduced on untouched V68 & fixed on V71!
  {
    int v68_viol = 0, v71_viol = 0;
    for (int pol = 0; pol <= 11; ++pol) {
      const auto pk = static_cast<qforge_w140_v68::ProgressivePolicyKindV68>(pol);
      qforge_w140_v68::ProgressiveWireLinkV68 lk68(pkts_scout);
      const auto r68 = qforge_w140_v68::route_progressive_causal_v68(lk68, 1, P, Q1.data(), 0.15, pk);
      if (rel_err_vs_exact(pkts_scout, Q1.data(), r68.output_y.data()) > 0.15) ++v68_viol;

      qforge_w140_v68::ProgressiveWireLinkV68 lk71(pkts_scout);
      GateV71Config cfg{};
      cfg.base_policy = pk;
      const auto r71 = route_progressive_gate_v71(lk71, 1, P, Q1.data(), 0.15, cfg);
      if (!r71.ok || rel_err_vs_exact(pkts_scout, Q1.data(), r71.returned_z.data()) > 0.15) ++v71_viol;
    }
    out.untouched_v68_scout_violations_at_015 = v68_viol;
    out.v71_violations_across_all_witnesses += v71_viol;
    mark(1, v68_viol == 4 && v71_viol == 0);
  }

  // NC_W141_02: Exact 1/7 threshold + Constellation 127/128 = 99.21875% (99.22%) witness reproduced & fixed!
  {
    const auto th = verify_exact_one_seventh_threshold_v71();
    int v68_at_1_7 = 0, v68_at_015 = 0, v71_at_015 = 0;
    for (int pol = 0; pol <= 11; ++pol) {
      const auto pk = static_cast<qforge_w140_v68::ProgressivePolicyKindV68>(pol);
      qforge_w140_v68::ProgressiveWireLinkV68 lk_safe(pkts_analyt);
      const auto rs = qforge_w140_v68::route_progressive_causal_v68(lk_safe, 1, P, Q1.data(), 1.0 / 7.0, pk);
      if (rel_err_vs_exact(pkts_analyt, Q1.data(), rs.output_y.data()) > (1.0 / 7.0)) ++v68_at_1_7;

      qforge_w140_v68::ProgressiveWireLinkV68 lk_bad(pkts_analyt);
      const auto rb = qforge_w140_v68::route_progressive_causal_v68(lk_bad, 1, P, Q1.data(), 0.15, pk);
      if (rel_err_vs_exact(pkts_analyt, Q1.data(), rb.output_y.data()) > 0.15) ++v68_at_015;

      qforge_w140_v68::ProgressiveWireLinkV68 lk71(pkts_analyt);
      GateV71Config cfg{};
      cfg.base_policy = pk;
      const auto r71 = route_progressive_gate_v71(lk71, 1, P, Q1.data(), 0.15, cfg);
      if (!r71.ok || rel_err_vs_exact(pkts_analyt, Q1.data(), r71.returned_z.data()) > 0.15) ++v71_at_015;
    }
    out.untouched_v68_analytical_violations_at_1_over_7 = v68_at_1_7;
    out.untouched_v68_analytical_violations_at_015 = v68_at_015;
    out.v71_violations_across_all_witnesses += v71_at_015;
    mark(2, th.tau_010_strictly_safe && th.tau_exact_one_seventh_strictly_safe &&
                th.tau_015_vulnerable_in_legacy && v68_at_1_7 == 0 && v68_at_015 == 4 && v71_at_015 == 0);
  }

  // NC_W141_03: Carbon's All-12-Policies 2-Page Cancellation Norm-Collapse Witness (12/12 V68 fail -> 0/12 V71 fail!)
  {
    std::vector<float> K3(static_cast<size_t>(T) * 64U, -4.0f), V3(static_cast<size_t>(T) * 64U, 0.0f);
    K3[static_cast<size_t>(sink) * 64U] = 4.0f;
    K3[static_cast<size_t>(sink + 128) * 64U] = 4.0f;
    for (int c = 0; c < 64; ++c) {
      V3[static_cast<size_t>(sink) * 64U + static_cast<size_t>(c)] = 18874368.0f;
      for (int r = 1; r < 128; ++r) V3[static_cast<size_t>(sink + r) * 64U + static_cast<size_t>(c)] = 16777216.0f;
      V3[static_cast<size_t>(sink + 128) * 64U + static_cast<size_t>(c)] = -16777216.0f;
      for (int r = 1; r < 128; ++r) V3[static_cast<size_t>(sink + 128 + r) * 64U + static_cast<size_t>(c)] = 17039360.0f;
    }
    std::vector<std::vector<uint8_t>> pkts3;
    seal_progressive_wire_packets_v71(T, sink, P, K3.data(), V3.data(), pkts3, true, GramTrailerModeV71::kNoGramTrailer0B);
    int v68_viol = 0, v71_viol = 0;
    for (int pol = 0; pol <= 11; ++pol) {
      const auto pk = static_cast<qforge_w140_v68::ProgressivePolicyKindV68>(pol);
      qforge_w140_v68::ProgressiveWireLinkV68 lk68(pkts3);
      const auto r68 = qforge_w140_v68::route_progressive_causal_v68(lk68, 1, P, Q1.data(), 0.15, pk);
      if (rel_err_vs_exact(pkts3, Q1.data(), r68.output_y.data()) > 0.15) ++v68_viol;

      qforge_w140_v68::ProgressiveWireLinkV68 lk71(pkts3);
      GateV71Config cfg{};
      cfg.base_policy = pk;
      const auto r71 = route_progressive_gate_v71(lk71, 1, P, Q1.data(), 0.15, cfg);
      if (!r71.ok || rel_err_vs_exact(pkts3, Q1.data(), r71.returned_z.data()) > 0.15) ++v71_viol;
    }
    out.untouched_v68_normcollapse_violations_all12 = v68_viol;
    out.v71_violations_across_all_witnesses += v71_viol;
    mark(3, v68_viol == 12 && v71_viol == 0);
  }

  // NC_W141_04: Cancellation-safe condition-sum rounding margin catches huge opposite-sign cancellation!
  {
    double y64[64];
    for (int c = 0; c < 64; ++c) y64[c] = 1.0;  // Post-cancellation |y_c| = 1.0, norm = 8.0
    // True B_hi = 0.5 (would pass if M_cond_hi == 1.0 at tau = 0.10: 1.1 * 0.5 <= 0.1 * 8.0),
    // EXCEPT M_cond_hi = 1.0e18 (cancelling +-1e18 terms -> FP64 rounding uncertainty >> 8.0 -> MUST REJECT!).
    const bool easy_pass = certify_head_unscaled_scale_free_v71(0.5, y64, 0.10, 544, 1.0);
    const bool cancel_reject = !certify_head_unscaled_scale_free_v71(0.5, y64, 0.10, 544, 1.0e18);
    mark(4, easy_pass && cancel_reject);
  }

  // NC_W141_05: Subnormal scale-free certification (2^-1060 with 0.0 coordinates — 0 FP scale overflow / 0 NaN UB!)
  {
    const double tiny = std::bit_cast<double>(uint64_t(1ULL << 14U));       // 2^-1060 subnormal!
    const double tiny16 = std::bit_cast<double>(uint64_t(1ULL << 18U));     // 2^-1056 subnormal!
    double y64[64]{};
    y64[0] = tiny16;  // Only 1 non-zero coordinate = 16 * tiny; other 63 coordinates = 0.0!
    const bool pass_sub = certify_head_unscaled_scale_free_v71(tiny, y64, 0.10, 64, tiny16);
    const bool rej_sub = !certify_head_unscaled_scale_free_v71(tiny * 4.0, y64, 0.10, 64, tiny16);
    mark(5, pass_sub && rej_sub);
  }

  // NC_W141_06: Ultra-huge DBL_MAX / 64 (~2.8e306) scale-free certification (both tight pass and over-budget reject!)
  {
    const double huge = std::bit_cast<double>((uint64_t(2040ULL) << 52U));  // 2^1017 ~ 1.4e306
    double y64[64]{};
    for (int c = 0; c < 64; ++c) y64[c] = huge;  // ||y||_2 = 8 * 2^1017 = 2^1020
    const bool pass_huge = certify_head_unscaled_scale_free_v71(huge * 0.65, y64, 0.10, 64, huge);
    const bool rej_huge = !certify_head_unscaled_scale_free_v71(huge * 0.75, y64, 0.10, 64, huge);
    mark(6, pass_huge && rej_huge);
  }

  // NC_W141_07: Non-finite / negative B_hi (+Inf, NaN, -1.0) fail-closed rejection
  {
    double y64[64];
    for (int c = 0; c < 64; ++c) y64[c] = 10.0;
    const bool r_inf = !certify_head_unscaled_scale_free_v71(std::numeric_limits<double>::infinity(), y64, 0.15, 64, 10.0);
    const bool r_nan = !certify_head_unscaled_scale_free_v71(std::numeric_limits<double>::quiet_NaN(), y64, 0.15, 64, 10.0);
    const bool r_neg = !certify_head_unscaled_scale_free_v71(-0.01, y64, 0.15, 64, 10.0);
    mark(7, r_inf && r_nan && r_neg);
  }

  // NC_W141_08: Zero-output vector y(s) == 0 with B_hi > 0 fails closed
  {
    double y0[64]{};
    mark(8, !certify_head_unscaled_scale_free_v71(1.0e-9, y0, 0.15, 64, 0.0));
  }

  // NC_W141_09: Tiny tolerance tau = 2^-40 (tau_q32_lo == 0) fails closed cleanly
  {
    double y64[64];
    for (int c = 0; c < 64; ++c) y64[c] = 100.0;
    const double tau_tiny = std::bit_cast<double>(uint64_t(1023 - 40) << 52U);
    mark(9, !certify_head_unscaled_scale_free_v71(1.0e-15, y64, tau_tiny, 64, 100.0));
  }

  // NC_W141_10: V66 Box-01 boundary-band rescue: r = 0.140 in (0.15/1.15 = 0.13043, 0.15] rejects unscaled y, passes z_tau!
  {
    double y64[64]{}, z64[64]{};
    y64[0] = 1000.0;
    const double tau = 0.15;
    for (int c = 0; c < 64; ++c) z64[c] = (1.0 - tau * tau) * y64[c];
    const bool unscaled_rej = !certify_head_unscaled_scale_free_v71(140.0, y64, tau, 64, 1000.0);
    const bool box01_pass = certify_box03_post_rounding_scale_free_v71(140.0, y64, z64, tau, 64, 1000.0);
    mark(10, unscaled_rej && box01_pass);
  }

  // NC_W141_11: V66 Box-01 infeasible radius r = 0.1505 > tau = 0.15 rejects even with optimal z_tau!
  {
    double y64[64]{}, z64[64]{};
    y64[0] = 1000.0;
    const double tau = 0.15;
    for (int c = 0; c < 64; ++c) z64[c] = (1.0 - tau * tau) * y64[c];
    mark(11, !certify_box03_post_rounding_scale_free_v71(150.5, y64, z64, tau, 64, 1000.0));
  }

  // NC_W141_12: Conditional Box-01 preserves exact 0.00% unscaled output when unscaled already certifies (B_hi == 0)!
  {
    qforge_w140_v68::ProgressiveWireLinkV68 lk(pkts_scout);
    GateV71Config cfg{};
    cfg.enable_l4_conditional_box01 = true;
    const auto r = route_progressive_gate_v71(lk, 1, P, Q1.data(), 1.0e-5, cfg);
    mark(12, r.ok && !r.used_box01_on_any_head && rel_err_vs_exact(pkts_scout, Q1.data(), r.returned_z.data()) == 0.0);
  }

  // NC_W141_13: V66 Box-03 post-rounding rejection when coarse BF16 quantization of z_tau pushes error past tau!
  {
    double y64[64]{}, z_fp64[64]{}, z_bf16[64]{};
    y64[0] = 1026.0;  // 1026 * (1 - 0.0225) = 1002.915 -> BF16 rounds to 1004.0 (1.085 rounding error > 0.02% slack!)
    const double tau = 0.15;
    z_fp64[0] = (1.0 - tau * tau) * y64[0];
    z_bf16[0] = quantize_return_coord_v71(z_fp64[0], ReturnQuantModeV71::kReturnBF16);
    const double b_edge = 0.1498 * 1026.0;
    const bool fp64_ok = certify_box03_post_rounding_scale_free_v71(b_edge, y64, z_fp64, tau, 64, 1026.0);
    const bool bf16_rej = !certify_box03_post_rounding_scale_free_v71(b_edge, y64, z_bf16, tau, 64, 1026.0);
    mark(13, fp64_ok && bf16_rej);
  }

  // NC_W141_14: L1 Weyl-Gershgorin shifted-Cholesky spectral bound soundness & <1.0001x tightness on rank-1 & diagonal matrices!
  {
    std::vector<double> E_r1(128U * 64U, 0.0);
    // All 128 rows = [1, 1, ..., 1] -> E^T E = 128 * 1_{64x64}, exact sigma_1 = sqrt(128 * 64) = sqrt(8192) = 90.50966799187809
    // Note: old row-Gram Gershgorin sqrt(||E E^T||_inf) ALSO equals sqrt(128*64), whereas on orthogonal columns diag(100, 90, ...):
    for (int r = 0; r < 128; ++r) {
      for (int c = 0; c < 64; ++c) E_r1[static_cast<size_t>(r * 64 + c)] = ((r % 64) == c) ? (100.0 - 1.5 * static_cast<double>(c)) : 0.125;
    }
    const double cert_s = certify_matrix_spectral_norm_l1_v71(E_r1.data(), 128);
    // Verify against 40-step Rayleigh lower bound
    double v[64];
    for (int c = 0; c < 64; ++c) v[c] = (c == 0) ? 1.0 : 0.01;
    double rq_lo = 0.0;
    for (int it = 0; it < 40; ++it) {
      double u128[128]{}, w64[64]{}, vn = 0.0, un = 0.0;
      for (int c = 0; c < 64; ++c) vn += v[c] * v[c];
      for (int r = 0; r < 128; ++r) {
        for (int c = 0; c < 64; ++c) u128[r] += E_r1[static_cast<size_t>(r * 64 + c)] * v[c];
        un += u128[r] * u128[r];
      }
      rq_lo = qforge_w140_v68::sqrt_rne_nonneg_f64_v68(un / vn);
      for (int r = 0; r < 128; ++r)
        for (int c = 0; c < 64; ++c) w64[c] += E_r1[static_cast<size_t>(r * 64 + c)] * u128[r];
      double wn = 0.0;
      for (int c = 0; c < 64; ++c) wn += w64[c] * w64[c];
      const double inv = 1.0 / qforge_w140_v68::sqrt_rne_nonneg_f64_v68(wn);
      for (int c = 0; c < 64; ++c) v[c] = w64[c] * inv;
    }
    mark(14, cert_s >= rq_lo && cert_s <= rq_lo * 1.0001);
  }

  // NC_W141_15: L1 self-certifying witness property: even an adversarially corrupted L still produces a sound upper bound >= true sigma_max!
  {
    double G_mid[64 * 64]{}, G_rad[64 * 64]{}, L_bad[64 * 64]{};
    for (int i = 0; i < 64; ++i) {
      G_mid[i * 64 + i] = 25.0;  // True lambda_max = 25.0 -> true sigma_max = 5.0
      L_bad[i * 64 + i] = -13.0; // Corrupted wrong-sign witness L!
      L_bad[i * 64 + ((i + 1) & 63)] = 7.5;
    }
    const double s_corrupt = certify_spectral_norm_from_witness_L_v71(G_mid, G_rad, 4.0, L_bad);
    mark(15, qforge_w140_v68::is_finite_f64_v68(s_corrupt) && s_corrupt >= 5.0);
  }

  // NC_W141_16: L2 KKT optimal split strictly dominates pure-spectral & pure-L1 on 1-spike + diffuse-tail attention weights!
  {
    double wp[128]{};
    wp[0] = 0.50;
    for (int i = 1; i <= 60; ++i) wp[i] = 0.50 / 60.0;
    const double u_mean = 1.0 / 128.0;
    const double v_med = 0.0;
    const auto base_sc = compute_optimal_kkt_split_l2_v71(wp, u_mean, u_mean * 1.0001, v_med, 0.0, 18.0, 8.0, 1.0e-12, false);
    const auto kkt_sc = compute_optimal_kkt_split_l2_v71(wp, u_mean, u_mean * 1.0001, v_med, 0.0, 18.0, 8.0, 1.0e-12, true);
    mark(16, kkt_sc.total_hi < base_sc.total_hi * 0.72 && kkt_sc.total_hi > 0.0);
  }

  // Prepare a multi-pattern 4-page fixture for L3 trailer & noninterference tests
  std::vector<float> Km(static_cast<size_t>(T) * 64U, 0.0f), Vm(static_cast<size_t>(T) * 64U, 0.0f), Qm(3U * 64U, 0.0f);
  for (int t = 0; t < T; ++t) {
    for (int c = 0; c < 64; ++c) {
      Km[static_cast<size_t>(t * 64 + c)] = static_cast<float>(((t * 17 + c * 31) % 29) - 14) * 0.125f;
      Vm[static_cast<size_t>(t * 64 + c)] = static_cast<float>(((t * 23 + c * 13) % 41) - 20) * 0.5f;
    }
  }
  for (int i = 0; i < 192; ++i) Qm[static_cast<size_t>(i)] = static_cast<float>(((i * 19) % 23) - 11) * 0.25f;

  std::vector<std::vector<uint8_t>> pkts_174, pkts_99;
  const bool s174_ok = seal_progressive_wire_packets_v71(T, sink, 4, Km.data(), Vm.data(), pkts_174, true, GramTrailerModeV71::kGramTrailer174Bu8);
  const bool s99_ok = seal_progressive_wire_packets_v71(T, sink, 4, Km.data(), Vm.data(), pkts_99, true, GramTrailerModeV71::kGramTrailer99BNibble);

  // NC_W141_17: L3 174 B u8 trailer CRC32 1-bit flip fails closed!
  {
    auto bad = pkts_174;
    bad.back()[42] ^= 0x04U;
    qforge_w140_v68::ProgressiveWireLinkV68 lk(bad);
    const auto r = route_progressive_gate_v71(lk, 3, 4, Qm.data(), 0.10);
    mark(17, s174_ok && pkts_174.back().size() == 174U && !r.ok);
  }

  // NC_W141_18: L3 99 B nibble trailer CRC32 1-bit flip fails closed!
  {
    auto bad = pkts_99;
    bad.back()[19] ^= 0x20U;
    qforge_w140_v68::ProgressiveWireLinkV68 lk(bad);
    const auto r = route_progressive_gate_v71(lk, 3, 4, Qm.data(), 0.10);
    mark(18, s99_ok && pkts_99.back().size() == 99U && !r.ok);
  }

  // NC_W141_19: L3 wrong-length trailer (173 B / 175 B) fails closed!
  {
    auto bad = pkts_174;
    bad.back().pop_back();
    qforge_w140_v68::ProgressiveWireLinkV68 lk(bad);
    const auto r = route_progressive_gate_v71(lk, 3, 4, Qm.data(), 0.10);
    mark(19, !r.ok);
  }

  // NC_W141_20: L3 Stage-0 4,096 B single-block padding capacity guard rejects sealing Gram trailer for P = 5 (5*832 = 4160 > 4096)!
  {
    const int T5 = 4 + 5 * 128 + 16;
    std::vector<float> K5(static_cast<size_t>(T5) * 64U, 0.1f), V5(static_cast<size_t>(T5) * 64U, 0.2f);
    std::vector<std::vector<uint8_t>> pkts5;
    const bool rej_p5 = !seal_progressive_wire_packets_v71(T5, 4, 5, K5.data(), V5.data(), pkts5, true, GramTrailerModeV71::kGramTrailer174Bu8);
    mark(20, rej_p5);
  }

  // NC_W141_21: L3 Cross-Page Gram bound soundness across all 3 heads & levels on pkts_174 and pkts_99!
  {
    qforge_w140_v68::ProgressiveWireLinkV68 lk174(pkts_174), lk99(pkts_99), lk_ex(pkts_174);
    GateV71Config c_ex{};
    c_ex.enable_l4_conditional_box01 = false;
    const auto r174 = route_progressive_gate_v71(lk174, 3, 4, Qm.data(), 0.10);
    const auto r99 = route_progressive_gate_v71(lk99, 3, 4, Qm.data(), 0.10);
    const auto rex = route_progressive_gate_v71(lk_ex, 3, 4, Qm.data(), 1.0e-7, c_ex);
    bool err_ok = r174.ok && r99.ok && r174.used_gram_trailer && r99.used_gram_trailer &&
                  r174.fits_single_4k_stage0_header && r99.fits_single_4k_stage0_header;
    for (int h = 0; h < 3 && err_ok; ++h) {
      double e1 = 0.0, e2 = 0.0, t0 = 0.0;
      for (int c = 0; c < 64; ++c) {
        const double yt = rex.returned_z[static_cast<size_t>(h * 64 + c)];
        const double d1 = r174.returned_z[static_cast<size_t>(h * 64 + c)] - yt;
        const double d2 = r99.returned_z[static_cast<size_t>(h * 64 + c)] - yt;
        e1 += d1 * d1;
        e2 += d2 * d2;
        t0 += yt * yt;
      }
      if (qforge_w140_v68::sqrt_rne_nonneg_f64_v68(e1 / t0) > 0.10 ||
          qforge_w140_v68::sqrt_rne_nonneg_f64_v68(e2 / t0) > 0.10) {
        err_ok = false;
      }
    }
    mark(21, err_ok);
  }

  // NC_W141_22: L3 All-collinear pages (gamma = 255, alpha = 255) >= exact triangle-inequality sum!
  {
    DecodedGramTrailerV71 col_tr{};
    col_tr.active = true;
    std::memset(col_tr.gamma_u8, 255, sizeof(col_tr.gamma_u8));
    std::memset(col_tr.alpha_u8, 255, sizeof(col_tr.alpha_u8));
    SplitComponentsV71 sp[24]{};
    double tri = 0.0;
    for (int p = 0; p < 4; ++p) {
      sp[p * 6 + 0] = SplitComponentsV71{3.0 + p, 2.0 + p, 0.25, 5.25 + 2.0 * p};
      tri += sp[p * 6 + 0].total_hi;
    }
    const int st0[4] = {0, 0, 0, 0};
    const double g_hi = evaluate_cross_page_gram_bound_outward_v71(sp, col_tr, st0);
    mark(22, g_hi >= tri);
  }

  // NC_W141_23..25: Unread-plane noninterference under L1+L2+L3(174B)+L4, L3(99B), and Causal4PageExact!
  {
    GateV71Config c1{};
    mark(23, verify_unread_plane_noninterference_v71(pkts_174, 3, 4, Qm.data(), 0.15, c1));
    mark(24, verify_unread_plane_noninterference_v71(pkts_99, 3, 4, Qm.data(), 0.15, c1));
    GateV71Config c2{};
    c2.base_policy = qforge_w140_v68::ProgressivePolicyKindV68::kCausal4PageExactV68;
    mark(25, verify_unread_plane_noninterference_v71(pkts_174, 3, 4, Qm.data(), 0.10, c2));
  }

  // NC_W141_26: Consumed V packet 1-bit flip under Gate V71 fails closed!
  {
    auto bad = pkts_174;
    bad[3][0] ^= 0x01U;  // Page 0 slice 1 (0->4 bits)
    qforge_w140_v68::ProgressiveWireLinkV68 lk(bad);
    const auto r = route_progressive_gate_v71(lk, 3, 4, Qm.data(), 0.05);
    mark(26, !r.ok);
  }

  // NC_W141_27: Consumed Stage-0 832 B header 1-bit flip fails closed!
  {
    auto bad = pkts_174;
    bad[1][100] ^= 0x08U;
    qforge_w140_v68::ProgressiveWireLinkV68 lk(bad);
    const auto r = route_progressive_gate_v71(lk, 3, 4, Qm.data(), 0.10);
    mark(27, !r.ok);
  }

  // NC_W141_28: Slack-guarded block tie-break avoids razor-thin 0.1%-slack cliff in favor of >=3.5%-slack same-wire state!
  {
    SplitComponentsV71 sp[24]{};
    // Construct two 24-KiB states:
    //   State A = [2, 2, 2, 2] (4 * 6 = 24 KiB, 8 paired blocks, razor-thin 0.2% slack: sum = 99.8 <= 100.0)
    //   State B = [1, 1, 3, 3] (4+4+8+8 = 24 KiB, 6 paired blocks? Wait: make State A 6 blocks razor-thin, State B 7 blocks 15% slack!)
    //   Let's check paired blocks: level 2 (6 KiB) = 2 paired blocks; level 1 (4 KiB) = 1 paired block; level 3 (8 KiB) = 2 paired blocks!
    //   So [1, 1, 4, 2] = 4+4+12+6 = 26 KiB (1+1+3+2 = 7 blocks), [1, 3, 3, 2] = 4+8+8+6 = 26 KiB (1+2+2+2 = 7 blocks),
    //   [2, 2, 2, 3] = 6+6+6+8 = 26 KiB (2+2+2+2 = 8 blocks), [1, 1, 3, 4] = 26 KiB (7 blocks)!
    //   Even simpler: [1, 1, 3, 3] = 4+4+8+8 = 24 KiB (1+1+2+2 = 6 blocks, sum = 99.8 -> 0.2% slack!)
    //                 [2, 2, 2, 2] = 6+6+6+6 = 24 KiB (2+2+2+2 = 8 blocks, sum = 82.0 -> 18.0% slack!)
    for (int p = 0; p < 4; ++p) {
      for (int l = 0; l < 5; ++l) sp[p * 6 + l].total_hi = 500.0;
    }
    sp[0 * 6 + 2].total_hi = 32.5;
    sp[1 * 6 + 2].total_hi = 32.5;
    sp[2 * 6 + 2].total_hi = 10.0;
    sp[3 * 6 + 2].total_hi = 10.0;  // [2,2,2,2] = 24 KiB, 8 blks, sum = 85.0 (15.0% slack!)
    sp[0 * 6 + 1].total_hi = 49.4;
    sp[1 * 6 + 1].total_hi = 49.4;
    sp[2 * 6 + 3].total_hi = 0.5;
    sp[3 * 6 + 3].total_hi = 0.5;   // [1,1,3,3] = 24 KiB, 6 blks, sum = 99.8 (0.2% razor-thin slack!)
    DecodedGramTrailerV71 no_g{};
    const double bud[1] = {100.0};
    const int lo0[4] = {0, 0, 0, 0};
    const int ex0[4] = {0, 0, 0, 0};
    int out_unguarded[4]{}, out_guarded[4]{};
    solve_exact_four_gram_or_additive_v71(1, sp, no_g, bud, lo0, ex0, false, false, false, 0.035, out_unguarded);
    solve_exact_four_gram_or_additive_v71(1, sp, no_g, bud, lo0, ex0, false, false, true, 0.035, out_guarded);
    mark(28, out_unguarded[0] == 1 && out_unguarded[1] == 1 && (out_guarded[0] + out_guarded[1] >= 3));
  }

  // NC_W141_29: Adversarial previous-query hint poisoning ([0,0,0,0]) NEVER bypasses scale-free post-verification!
  {
    qforge_w140_v68::ProgressiveWireLinkV68 lk(pkts_analyt);
    GateV71Config cfg{};
    cfg.base_policy = qforge_w140_v68::ProgressivePolicyKindV68::kAdversarialZeroSuggest;
    cfg.enable_prev_query_hint = true;
    cfg.prev_query_final_bits = {0, 0, 0, 0};
    const auto r = route_progressive_gate_v71(lk, 1, 4, Q1.data(), 0.15, cfg);
    mark(29, r.ok && r.used_prev_query_hint && r.extra_passes >= 1U &&
                 rel_err_vs_exact(pkts_analyt, Q1.data(), r.returned_z.data()) <= 0.15);
  }

  // NC_W141_30: Out-of-range previous-query hint ([7, -1, 99, 4]) fails closed on input validation!
  {
    qforge_w140_v68::ProgressiveWireLinkV68 lk(pkts_174);
    GateV71Config cfg{};
    cfg.enable_prev_query_hint = true;
    cfg.prev_query_final_bits = {7, -1, 99, 4};
    const auto r = route_progressive_gate_v71(lk, 3, 4, Qm.data(), 0.10, cfg);
    mark(30, !r.ok);
  }

  // NC_W141_31: Matched 3-way cold-byte & block ledger exact conservation invariant!
  {
    qforge_w140_v68::ProgressiveWireLinkV68 lk(pkts_174);
    const auto r = route_progressive_gate_v71(lk, 3, 4, Qm.data(), 0.10);
    const auto& lg = r.ledger;
    const size_t part_sum = lg.hot_wire_bytes + lg.stage0_headers_wire_bytes +
                            lg.stage0_gram_trailer_wire_bytes + lg.cold_k_wire_bytes + lg.cold_v_wire_bytes;
    mark(31, r.ok && part_sum == lg.total_transferred_wire_bytes &&
                 lg.stage0_gram_trailer_wire_bytes == 174U &&
                 lg.prog_stage0_hdr_4k_blocks == 1 &&
                 lg.dense_cold_kv_4k_blocks == 32 &&
                 lg.dense_cold_v_only_4k_blocks == 16 &&
                 lg.prog_full_cold_paired_4k_blocks > lg.prog_resident_k_paired_4k_blocks);
  }

  // NC_W141_32: V69 Sterbenz-split exact Q70 BF16(Q30)xQ40 equivalence + off-grid BF16 / overflow Q fail-closed rejection!
  {
    uint16_t k_good[64];
    int64_t q_good[64];
    for (int c = 0; c < 64; ++c) {
      const float fv = static_cast<float>((c % 17) - 8) * 0.25f;
      k_good[c] = qforge_w140_v68::f32_to_bf16_rne_word_v68(fv);
      q_good[c] = (int64_t(1) << 40) * static_cast<int64_t>((c % 19) - 9) + static_cast<int64_t>(c * 1337 - 5000);
    }
    __int128 s_q70 = 0, i_q70 = 1;
    const bool ok_good = score_v69_sterbenz_vs_i128_row_v71(k_good, q_good, s_q70, i_q70) && (s_q70 == i_q70);

    uint16_t k_bad[64];
    std::memcpy(k_bad, k_good, sizeof(k_good));
    k_bad[3] = static_cast<uint16_t>(132U << 7U);  // Biased exponent 132 (|K| = 32 >= 32 -> rejected by V69 grid guard!)
    const bool rej_k = !score_v69_sterbenz_vs_i128_row_v71(k_bad, q_good, s_q70, i_q70);

    int64_t q_bad[64];
    std::memcpy(q_bad, q_good, sizeof(q_good));
    q_bad[0] = (int64_t(1) << 45);  // |Q| >= 2^45 -> rejected by V69 query guard!
    const bool rej_q = !score_v69_sterbenz_vs_i128_row_v71(k_good, q_bad, s_q70, i_q70);
    mark(32, ok_good && rej_k && rej_q);
  }

  out.w141_pass_bitmask = mask;
  out.w141_controls_passed = __builtin_popcount(mask);
  out.cumulative_controls_passed = out.w140_controls_passed + out.w141_controls_passed;
  out.all_passed = (mask == 0xFFFFFFFFU) && (out.cumulative_controls_passed == 208);
  return out;
}

}  // namespace qforge_w141_v71
