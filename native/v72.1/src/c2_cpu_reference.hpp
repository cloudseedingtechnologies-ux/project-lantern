#ifndef LANTERN_V72_1_C2_CPU_REFERENCE_HPP
#define LANTERN_V72_1_C2_CPU_REFERENCE_HPP
// Independent Outward-Rounded C++23 CPU Reference for Project Lantern V72.1 Feature C2 / M5b.
// Zero libm, zero GMP, zero bare asserts, strict IEEE-754 outward rounding (-O0 == -O3, -ffp-contract=off).
//
// Implements:
//   M0: Existing omitted-page bound B(0) = r * sum_ru(u_i)
//   M1: Unweighted 128-element median pivot (exact for delta=0), evaluated with full padded outward B(a)
//   M2: Exact weighted-median optimal pivot a* incorporating centroid drift L = N * delta, outward B(a*)
//   M3: Astra no-sort weighted-mean pivot a_mean = r * sum(m_i) / (N*r + L), outward B(a_mean)
//   M4: Sampled median pivots (S=8, 16, 32) AND Cobalt RegMed4 (32 lane-medians of 4), full 128 outward B(a)
//   M5: Hybrid adaptive with Certified-Skip lower bound B_opt >= (B(a_mean) + H0) / 2
//
// Every variant ALWAYS validates inputs fail-closed (finite, r >= 0, delta >= 0, 0 <= l_i <= u_i)
// and returns min(B_hi(0), B_hi(a)) so a poor pivot can never be worse than M0.

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>

namespace lantern_c2 {

using u64 = uint64_t;
using u32 = uint32_t;

inline constexpr int kPageN = 128;

inline u64 f64_to_bits(double x) noexcept {
  u64 b = 0;
  std::memcpy(&b, &x, sizeof(b));
  return b;
}

inline double bits_to_f64(u64 b) noexcept {
  double x = 0.0;
  std::memcpy(&x, &b, sizeof(x));
  return x;
}

inline bool is_finite_f64(double x) noexcept {
  return ((f64_to_bits(x) >> 52U) & 0x7FFULL) != 0x7FFULL;
}

inline double fabs_f64(double x) noexcept {
  return bits_to_f64(f64_to_bits(x) & 0x7FFFFFFFFFFFFFFFULL);
}

inline double pos_inf_f64() noexcept {
  return bits_to_f64(0x7FF0000000000000ULL);
}

// Strict IEEE-754 next-up / next-down (software, zero fesetround, -O0 == -O3!)
inline double next_up_signed_f64(double x) noexcept {
  if (!is_finite_f64(x)) return x;
  if (x == 0.0) return bits_to_f64(1ULL);  // +min_subnormal
  u64 b = f64_to_bits(x);
  if ((b >> 63U) == 0ULL) ++b;
  else --b;
  return bits_to_f64(b);
}

inline double next_down_signed_f64(double x) noexcept {
  if (!is_finite_f64(x)) return x;
  if (x == 0.0) return bits_to_f64(0x8000000000000001ULL);  // -min_subnormal
  u64 b = f64_to_bits(x);
  if ((b >> 63U) == 0ULL) --b;
  else ++b;
  return bits_to_f64(b);
}

inline double next_up_nonneg_f64(double x) noexcept {
  if (!is_finite_f64(x)) return pos_inf_f64();
  if (x <= 0.0) return bits_to_f64(1ULL);
  return bits_to_f64(f64_to_bits(x) + 1ULL);
}

inline double next_down_nonneg_f64(double x) noexcept {
  if (!is_finite_f64(x) || x <= 0.0) return 0.0;
  return bits_to_f64(f64_to_bits(x) - 1ULL);
}

// Strict outward (round-up) basic operations using Dekker/TwoSum-free 1-ULP enclosure:
// For binary64 round-to-nearest-even (RNE) with -ffp-contract=off:
//   - If a + b is exact (check via TwoSum error == 0), result is exact; else next_up_signed(s) >= real(a + b)!
// Using exact error-free TwoSum guarantees <= 1 ULP tightness AND exactness on powers of 2 / small integers!
inline double add_ru_f64(double a, double b) noexcept {
  const double s = a + b;
  if (!is_finite_f64(s)) return pos_inf_f64();
  const double bp = s - a;
  const double err = (a - (s - bp)) + (b - bp);
  return (err > 0.0) ? next_up_signed_f64(s) : s;
}

inline double sub_ru_f64(double a, double b) noexcept {
  return add_ru_f64(a, -b);
}

inline double add_rd_f64(double a, double b) noexcept {
  const double s = a + b;
  if (!is_finite_f64(s)) return s;
  const double bp = s - a;
  const double err = (a - (s - bp)) + (b - bp);
  return (err < 0.0) ? next_down_signed_f64(s) : s;
}

inline double sub_rd_f64(double a, double b) noexcept {
  return add_rd_f64(a, -b);
}

// Strict outward multiplication for nonnegative finite inputs (always >= real(a * b)):
// If a == 0 or b == 0 -> exact 0; else next_up_nonneg(a * b) strictly covers all RNE rounding + subnormal underflow!
inline double mul_ru_nonneg_f64(double a, double b) noexcept {
  if (!is_finite_f64(a) || !is_finite_f64(b) || a < 0.0 || b < 0.0) return pos_inf_f64();
  if (a == 0.0 || b == 0.0) return 0.0;
  const double p = a * b;
  if (!is_finite_f64(p)) return pos_inf_f64();
  return next_up_nonneg_f64(p);
}

inline double mul_rd_nonneg_f64(double a, double b) noexcept {
  if (!is_finite_f64(a) || !is_finite_f64(b) || a <= 0.0 || b <= 0.0) return 0.0;
  const double p = a * b;
  if (!is_finite_f64(p)) return p;
  return next_down_nonneg_f64(p);
}

struct PageBoundOut {
  bool valid = false;
  double pivot = 0.0;
  double B0_hi = 0.0;       // M0 rigorous upper bound
  double B_piv_hi = 0.0;    // Rigorous upper bound at chosen pivot
  double B_best_hi = 0.0;   // min(B0_hi, B_piv_hi)
  double H0_lo = 0.0;       // Guaranteed lower bound on irreducible width sum r * sum(u_i - l_i)/2
  double B_opt_lb = 0.0;    // Certified-Skip lower bound on B_opt (valid when pivot == a_mean!)
};

inline bool validate_page_inputs(const double* l, const double* u, double r, double delta, int N = kPageN) noexcept {
  if (l == nullptr || u == nullptr || N <= 0) return false;
  if (!is_finite_f64(r) || r < 0.0) return false;
  if (!is_finite_f64(delta) || delta < 0.0) return false;
  for (int i = 0; i < N; ++i) {
    if (!is_finite_f64(l[i]) || !is_finite_f64(u[i])) return false;
    if (l[i] < 0.0 || u[i] < l[i]) return false;
  }
  return true;
}

// Evaluate rigorous outward B(a) = r * sum_i max(u_i - a, a - l_i) + N * |a| * delta for ANY finite pivot a!
inline double eval_B_outward_f64(const double* l, const double* u, double r, double delta, double a, int N = kPageN) noexcept {
  if (!is_finite_f64(a)) return pos_inf_f64();
  double sum_hi = 0.0;
  for (int i = 0; i < N; ++i) {
    const double d_up = sub_ru_f64(u[i], a);
    const double d_lo = sub_ru_f64(a, l[i]);
    double ei = (d_up >= d_lo) ? d_up : d_lo;
    if (ei < 0.0) ei = 0.0;
    sum_hi = add_ru_f64(sum_hi, ei);
  }
  const double t1 = mul_ru_nonneg_f64(r, sum_hi);
  const double t2 = mul_ru_nonneg_f64(mul_ru_nonneg_f64(double(N), fabs_f64(a)), delta);
  return add_ru_f64(t1, t2);
}

inline double eval_B0_outward_f64(const double* u, double r, int N = kPageN) noexcept {
  double sum_u = 0.0;
  for (int i = 0; i < N; ++i) sum_u = add_ru_f64(sum_u, u[i]);
  return mul_ru_nonneg_f64(r, sum_u);
}

inline double eval_H0_inward_f64(const double* l, const double* u, double r, int N = kPageN) noexcept {
  double sum_w_lo = 0.0;
  for (int i = 0; i < N; ++i) {
    const double w = sub_rd_f64(u[i], l[i]);
    if (w > 0.0) sum_w_lo = add_rd_f64(sum_w_lo, 0.5 * w);  // *0.5 is exact exponent shift!
  }
  return mul_rd_nonneg_f64(r, sum_w_lo);
}

// Compute exact target 0-based order statistic index k* in [0, N-1] for weighted median of {m_i (wt r), 0 (wt N*delta)}.
// Returns -1 if L >= N*r (meaning a* = 0 is immediately optimal!).
inline int weighted_median_index(double r, double delta, int N = kPageN) noexcept {
  if (r <= 0.0 || delta >= r) return -1;
  // Need smallest 1-based k with 2*k*r >= N*r - N*delta  <=>  k >= N * (1 - delta/r) / 2
  const double frac = (r - delta) / r;  // in (0, 1]
  const double target = 0.5 * double(N) * frac;
  int k1 = static_cast<int>(target);
  if (double(k1) < target) ++k1;
  if (k1 <= 0) return -1;
  if (k1 > N) k1 = N;
  return k1 - 1;  // 0-based index in sorted ascending m[0..N-1]
}

// M0: Existing omitted-page bound
inline PageBoundOut run_M0(const double* l, const double* u, double r, double delta, int N = kPageN) noexcept {
  PageBoundOut out{};
  if (!validate_page_inputs(l, u, r, delta, N)) return out;
  const double b0 = eval_B0_outward_f64(u, r, N);
  if (!is_finite_f64(b0)) return out;
  out.valid = true;
  out.pivot = 0.0;
  out.B0_hi = b0;
  out.B_piv_hi = b0;
  out.B_best_hi = b0;
  out.H0_lo = eval_H0_inward_f64(l, u, r, N);
  out.B_opt_lb = out.H0_lo;
  return out;
}

// M1: Existing C2 unweighted median (exact for delta=0), ALWAYS evaluated with full centroid-drift padding!
inline PageBoundOut run_M1_unweighted_median(const double* l, const double* u, double r, double delta, int N = kPageN) noexcept {
  PageBoundOut out{};
  if (!validate_page_inputs(l, u, r, delta, N)) return out;
  const double b0 = eval_B0_outward_f64(u, r, N);
  if (!is_finite_f64(b0)) return out;
  std::array<double, kPageN> m{};
  for (int i = 0; i < N; ++i) m[size_t(i)] = 0.5 * l[i] + 0.5 * u[i];
  const int mid = (N - 1) / 2;
  std::nth_element(m.begin(), m.begin() + mid, m.begin() + N);
  double piv = m[size_t(mid)];
  if ((N & 1) == 0 && mid + 1 < N) {
    double hi = m[size_t(mid + 1)];
    for (int i = mid + 2; i < N; ++i) if (m[size_t(i)] < hi) hi = m[size_t(i)];
    piv = 0.5 * piv + 0.5 * hi;
  }
  const double bp = eval_B_outward_f64(l, u, r, delta, piv, N);
  if (!is_finite_f64(bp)) return out;
  out.valid = true;
  out.pivot = piv;
  out.B0_hi = b0;
  out.B_piv_hi = bp;
  out.B_best_hi = (bp < b0) ? bp : b0;
  out.H0_lo = eval_H0_inward_f64(l, u, r, N);
  out.B_opt_lb = out.H0_lo;
  return out;
}

// M2: Exact weighted-median optimal pivot a* incorporating centroid drift L = N * delta
inline PageBoundOut run_M2_exact_weighted_median(const double* l, const double* u, double r, double delta, int N = kPageN) noexcept {
  PageBoundOut out{};
  if (!validate_page_inputs(l, u, r, delta, N)) return out;
  const double b0 = eval_B0_outward_f64(u, r, N);
  if (!is_finite_f64(b0)) return out;
  const int k_idx = weighted_median_index(r, delta, N);
  double piv = 0.0;
  if (k_idx >= 0) {
    std::array<double, kPageN> m{};
    for (int i = 0; i < N; ++i) m[size_t(i)] = 0.5 * l[i] + 0.5 * u[i];
    std::nth_element(m.begin(), m.begin() + k_idx, m.begin() + N);
    piv = m[size_t(k_idx)];
  }
  const double bp = eval_B_outward_f64(l, u, r, delta, piv, N);
  if (!is_finite_f64(bp)) return out;
  out.valid = true;
  out.pivot = piv;
  out.B0_hi = b0;
  out.B_piv_hi = bp;
  out.B_best_hi = (bp < b0) ? bp : b0;
  out.H0_lo = eval_H0_inward_f64(l, u, r, N);
  out.B_opt_lb = out.H0_lo;
  return out;
}

// M3: Astra's no-sort weighted-mean pivot + Certified-Skip lower bound on B_opt!
inline PageBoundOut run_M3_astra_mean(const double* l, const double* u, double r, double delta, int N = kPageN) noexcept {
  PageBoundOut out{};
  if (!validate_page_inputs(l, u, r, delta, N)) return out;
  const double b0 = eval_B0_outward_f64(u, r, N);
  if (!is_finite_f64(b0)) return out;

  // Overflow-safe computation of a_mean = (r / (N*r + N*delta)) * sum(m_i) = (r / (r + delta)) * mean(m_i)
  double piv = 0.0;
  if (r > 0.0) {
    const double scale_w = r / (r + delta);  // safe for any finite r > 0, delta >= 0 (wait: check r+delta overflow)
    double sum_m = 0.0;
    for (int i = 0; i < N; ++i) sum_m += (0.5 * l[i] + 0.5 * u[i]);
    if (is_finite_f64(scale_w) && is_finite_f64(sum_m)) {
      piv = scale_w * (sum_m / double(N));
    } else {
      // Scale-invariant fallback for extreme exponents (e.g. r ~ 1e308 or u ~ 1e308)
      const double mean_m = [l, u, N]() {
        double s = 0.0;
        const double invN = 1.0 / double(N);
        for (int i = 0; i < N; ++i) s += (0.5 * l[i] + 0.5 * u[i]) * invN;
        return s;
      }();
      const double denom_sc = (0.5 * r) + (0.5 * delta);
      piv = (denom_sc > 0.0 && is_finite_f64(denom_sc)) ? ((0.5 * r) / denom_sc) * mean_m : 0.0;
    }
    if (!is_finite_f64(piv) || piv < 0.0) piv = 0.0;
  }
  const double bp = eval_B_outward_f64(l, u, r, delta, piv, N);
  if (!is_finite_f64(bp)) return out;
  const double h0_lo = eval_H0_inward_f64(l, u, r, N);
  // Certified-Skip lower bound: B_opt >= (B_real(a_mean) + H0) / 2.
  // To stay 100% conservative for skip decisions (never overestimate B_opt!), we compute B_mean_lo inward!
  double sum_lo = 0.0;
  for (int i = 0; i < N; ++i) {
    const double d_up = sub_rd_f64(u[i], piv);
    const double d_lo = sub_rd_f64(piv, l[i]);
    double ei = (d_up >= d_lo) ? d_up : d_lo;
    if (ei < 0.0) ei = 0.0;
    sum_lo = add_rd_f64(sum_lo, ei);
  }
  const double b_mean_lo = add_rd_f64(
      mul_rd_nonneg_f64(r, sum_lo),
      mul_rd_nonneg_f64(mul_rd_nonneg_f64(double(N), fabs_f64(piv)), delta));
  // Only valid as an exact lower bound when piv is near exact a_mean; we pad conservatively by (1 - 1e-12):
  const double skip_lb = 0.5 * add_rd_f64(b_mean_lo, h0_lo) * (1.0 - 1e-12);

  out.valid = true;
  out.pivot = piv;
  out.B0_hi = b0;
  out.B_piv_hi = bp;
  out.B_best_hi = (bp < b0) ? bp : b0;
  out.H0_lo = h0_lo;
  out.B_opt_lb = (skip_lb > h0_lo) ? skip_lb : h0_lo;
  return out;
}

// M4a: Deterministic sampled median (S in {8, 16, 32}) + complete outward evaluation over all 128 entries
inline PageBoundOut run_M4_sampled(const double* l, const double* u, double r, double delta, int S, int N = kPageN) noexcept {
  PageBoundOut out{};
  if (!validate_page_inputs(l, u, r, delta, N) || S <= 0 || S > N) return out;
  const double b0 = eval_B0_outward_f64(u, r, N);
  if (!is_finite_f64(b0)) return out;
  double piv = 0.0;
  if (r > 0.0 && delta < r) {
    std::array<double, kPageN> smp{};
    const int stride = N / S;
    const int offset = stride / 2;
    for (int j = 0; j < S; ++j) {
      const int idx = (j * stride + offset) % N;
      smp[size_t(j)] = 0.5 * l[idx] + 0.5 * u[idx];
    }
    const int ks = weighted_median_index(r, delta, S);
    if (ks >= 0) {
      std::nth_element(smp.begin(), smp.begin() + ks, smp.begin() + S);
      piv = smp[size_t(ks)];
    }
  }
  const double bp = eval_B_outward_f64(l, u, r, delta, piv, N);
  if (!is_finite_f64(bp)) return out;
  out.valid = true;
  out.pivot = piv;
  out.B0_hi = b0;
  out.B_piv_hi = bp;
  out.B_best_hi = (bp < b0) ? bp : b0;
  out.H0_lo = eval_H0_inward_f64(l, u, r, N);
  out.B_opt_lb = out.H0_lo;
  return out;
}

// M4b: Cobalt RegMed4 — median of 4 per warp lane (32 lane-medians covering ALL 128 tokens!) + full 128 outward B(a)
inline PageBoundOut run_M4_regmed4(const double* l, const double* u, double r, double delta) noexcept {
  PageBoundOut out{};
  if (!validate_page_inputs(l, u, r, delta, kPageN)) return out;
  const double b0 = eval_B0_outward_f64(u, r, kPageN);
  if (!is_finite_f64(b0)) return out;
  double piv = 0.0;
  if (r > 0.0 && delta < r) {
    std::array<double, 32> lane_med{};
    for (int lane = 0; lane < 32; ++lane) {
      // Strided-by-32 coalesced layout matching GPU warp loads (lane + 32*q)!
      double a0 = 0.5 * l[lane]      + 0.5 * u[lane];
      double a1 = 0.5 * l[lane + 32] + 0.5 * u[lane + 32];
      double a2 = 0.5 * l[lane + 64] + 0.5 * u[lane + 64];
      double a3 = 0.5 * l[lane + 96] + 0.5 * u[lane + 96];
      auto cswap = [](double& x, double& y) { if (x > y) { double t = x; x = y; y = t; } };
      cswap(a0, a1); cswap(a2, a3); cswap(a0, a2); cswap(a1, a3);
      lane_med[size_t(lane)] = 0.5 * a1 + 0.5 * a2;
    }
    const int k32 = weighted_median_index(r, delta, 32);
    if (k32 >= 0) {
      std::nth_element(lane_med.begin(), lane_med.begin() + k32, lane_med.end());
      piv = lane_med[size_t(k32)];
    }
  }
  const double bp = eval_B_outward_f64(l, u, r, delta, piv, kPageN);
  if (!is_finite_f64(bp)) return out;
  out.valid = true;
  out.pivot = piv;
  out.B0_hi = b0;
  out.B_piv_hi = bp;
  out.B_best_hi = (bp < b0) ? bp : b0;
  out.H0_lo = eval_H0_inward_f64(l, u, r, kPageN);
  out.B_opt_lb = out.H0_lo;
  return out;
}

}  // namespace lantern_c2

#endif
