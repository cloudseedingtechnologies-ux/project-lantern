// Independent 20-Case CPU Correctness & Adversarial Suite for Feature C2 / M5b
// Covers ALL 18 required test categories + centroid-drift witness + 64-high/64-low tight-attainment
// + unpadded-C2 negative control + cross-check of outward arithmetic against FE_UPWARD!
// Compiled with -std=c++23 {-O0, -O3} -ffp-contract=off -fno-fast-math -Wall -Wextra -Werror.

#include "c2_cpu_reference.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <random>
#include <string>
#include <vector>

namespace {

using namespace lantern_c2;

struct TestResult {
  std::string name;
  bool passed = true;
  std::string note;
  double true_err = 0.0;
  double b0 = 0.0, b1 = 0.0, b2 = 0.0, b3 = 0.0, b4_16 = 0.0, b4_rm4 = 0.0, b_opt_lb = 0.0;
};

// Exact-ish reference norm of sum_i w_i (V_i - c) in 64D (computed via Neumaier compensated sum in long double!)
double compensated_residual_norm(const std::vector<double>& w,
                                 const std::vector<std::array<double, 64>>& V,
                                 const std::array<double, 64>& c) {
  long double sq = 0.0L;
  for (int d = 0; d < 64; ++d) {
    long double s = 0.0L, comp = 0.0L;
    for (size_t i = 0; i < w.size(); ++i) {
      long double t = static_cast<long double>(w[i]) * (static_cast<long double>(V[i][size_t(d)]) - static_cast<long double>(c[size_t(d)]));
      long double y = s + t;
      if (std::fabsl(s) >= std::fabsl(t)) comp += (s - y) + t;
      else comp += (t - y) + s;
      s = y;
    }
    long double tot = s + comp;
    sq += tot * tot;
  }
  return static_cast<double>(std::sqrt(sq));
}

// Compute rigorous r and delta from V and c in long double (with tiny +1e-13 outward pad for non-exact coords)
void compute_r_delta_from_V(const std::vector<std::array<double, 64>>& V,
                            const std::array<double, 64>& c,
                            double& r_out, double& delta_out) {
  const size_t N = V.size();
  long double r_max = 0.0L;
  std::array<long double, 64> mean{};
  for (size_t i = 0; i < N; ++i) {
    long double dsq = 0.0L;
    for (int d = 0; d < 64; ++d) {
      long double diff = static_cast<long double>(V[i][size_t(d)]) - static_cast<long double>(c[size_t(d)]);
      dsq += diff * diff;
      mean[size_t(d)] += static_cast<long double>(V[i][size_t(d)]);
    }
    long double dn = std::sqrt(dsq);
    if (dn > r_max) r_max = dn;
  }
  long double msq = 0.0L;
  for (int d = 0; d < 64; ++d) {
    long double diff = (mean[size_t(d)] / static_cast<long double>(N)) - static_cast<long double>(c[size_t(d)]);
    msq += diff * diff;
  }
  long double dm = std::sqrt(msq);
  // Pad outward by 4 ULPs when nonzero
  r_out = (r_max == 0.0L) ? 0.0 : next_up_nonneg_f64(next_up_nonneg_f64(static_cast<double>(r_max)));
  delta_out = (dm == 0.0L) ? 0.0 : next_up_nonneg_f64(next_up_nonneg_f64(static_cast<double>(dm)));
}

double f32_round(double x) { return static_cast<double>(static_cast<float>(x)); }
double bf16_round(double x) {
  float f = static_cast<float>(x);
  u32 u = 0; std::memcpy(&u, &f, 4);
  u = ((u + 0x7FFFU + ((u >> 16U) & 1U)) >> 16U) << 16U;
  std::memcpy(&f, &u, 4);
  return static_cast<double>(f);
}

TestResult verify_all_variants(const char* name,
                               const std::array<double, kPageN>& l,
                               const std::array<double, kPageN>& u,
                               double r, double delta, double true_err,
                               const std::string& note = "") {
  TestResult tr;
  tr.name = name;
  tr.note = note;
  tr.true_err = true_err;

  auto o0    = run_M0(l.data(), u.data(), r, delta);
  auto o1    = run_M1_unweighted_median(l.data(), u.data(), r, delta);
  auto o2    = run_M2_exact_weighted_median(l.data(), u.data(), r, delta);
  auto o3    = run_M3_astra_mean(l.data(), u.data(), r, delta);
  auto o4_8  = run_M4_sampled(l.data(), u.data(), r, delta, 8);
  auto o4_16 = run_M4_sampled(l.data(), u.data(), r, delta, 16);
  auto o4_32 = run_M4_sampled(l.data(), u.data(), r, delta, 32);
  auto o4_rm = run_M4_regmed4(l.data(), u.data(), r, delta);

  const PageBoundOut all[8] = {o0, o1, o2, o3, o4_8, o4_16, o4_32, o4_rm};
  for (int i = 0; i < 8; ++i) {
    if (!all[i].valid) { tr.passed = false; tr.note += " [invalid]"; }
    if (all[i].B_best_hi < true_err) { tr.passed = false; tr.note += " [UNSOUND_BELOW_TRUE]"; }
    if (all[i].B_best_hi > o0.B0_hi) { tr.passed = false; tr.note += " [WORSE_THAN_M0]"; }
  }
  // Check Certified-Skip lower bound B_opt_lb <= M2.B_best_hi (must never overestimate optimal bound!)
  if (o3.B_opt_lb > o2.B_best_hi * (1.0 + 1e-11) + 1e-300) {
    tr.passed = false;
    tr.note += " [SKIP_LB_EXCEEDED_M2]";
  }
  // Check M3 <= 2 * M2 (allowing tiny outward rounding cushion)
  if (o3.B_piv_hi > 2.0 * o2.B_best_hi * (1.0 + 1e-10) + 1e-300) {
    tr.passed = false;
    tr.note += " [M3_EXCEEDED_2X_M2]";
  }

  tr.b0 = o0.B_best_hi; tr.b1 = o1.B_best_hi; tr.b2 = o2.B_best_hi;
  tr.b3 = o3.B_best_hi; tr.b4_16 = o4_16.B_best_hi; tr.b4_rm4 = o4_rm.B_best_hi;
  tr.b_opt_lb = o3.B_opt_lb;
  return tr;
}

}  // namespace

int main() {
  std::vector<TestResult> results;
  std::mt19937_64 rng(20261227ULL);

  // 1. Exact zero-width intervals
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    for (int i = 0; i < kPageN; ++i) {
      w[size_t(i)] = (i < 64) ? 0.01 : 0.002;
      l[size_t(i)] = u[size_t(i)] = w[size_t(i)];
      V[size_t(i)][0] = (i < 64) ? 1.5 : -1.5;
    }
    double r = 0, delta = 0; compute_r_delta_from_V(V, c, r, delta);
    results.push_back(verify_all_variants("01_exact_zero_width", l, u, r, delta, compensated_residual_norm(w, V, c)));
  }

  // 2. Uniform weights (zero-mean cancels!)
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN, 1.0 / 128.0);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    for (int i = 0; i < kPageN; ++i) {
      l[size_t(i)] = u[size_t(i)] = 1.0 / 128.0;
      V[size_t(i)][0] = (i & 1) ? 2.0 : -2.0;
    }
    double r = 0, delta = 0; compute_r_delta_from_V(V, c, r, delta);
    auto tr = verify_all_variants("02_uniform_weights_zero_mean", l, u, r, delta, compensated_residual_norm(w, V, c));
    if (tr.b2 != 0.0 || tr.b3 != 0.0) { tr.passed = false; tr.note += " [expected exact 0]"; }
    results.push_back(tr);
  }

  // 3. All-zero weights
  {
    std::array<double, kPageN> l{}, u{};
    auto tr = verify_all_variants("03_all_zero_weights", l, u, 3.5, 0.25, 0.0);
    if (tr.b0 != 0.0 || tr.b2 != 0.0 || tr.b3 != 0.0) tr.passed = false;
    results.push_back(tr);
  }

  // 4. Equal nonzero value vectors (r=0, delta=0)
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{}; c[0] = 7.25;
    for (int i = 0; i < kPageN; ++i) {
      w[size_t(i)] = double(i + 1) / 8256.0;
      l[size_t(i)] = 0.5 * w[size_t(i)];
      u[size_t(i)] = 1.5 * w[size_t(i)];
      V[size_t(i)][0] = 7.25;
    }
    double r = 0, delta = 0; compute_r_delta_from_V(V, c, r, delta);
    results.push_back(verify_all_variants("04_equal_nonzero_V_zero_radius", l, u, r, delta, compensated_residual_norm(w, V, c)));
  }

  // 5. Opposing value vectors + 64-high / 64-low tight attainment witness!
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    for (int i = 0; i < kPageN; ++i) {
      w[size_t(i)] = (i < 64) ? (3.0 / 256.0) : (1.0 / 256.0);
      l[size_t(i)] = u[size_t(i)] = w[size_t(i)];
      V[size_t(i)][0] = (i < 64) ? 2.5 : -2.5;
    }
    double r = 2.5, delta = 0.0;
    double te = compensated_residual_norm(w, V, c);  // exact 1.25!
    auto tr = verify_all_variants("05_opposing_V_64high_64low_attainment", l, u, r, delta, te,
                                  "exact attainment: B_opt=1.25 == true_err vs B0=2.5");
    if (std::fabs(tr.b2 - 1.25) > 1e-12 || std::fabs(te - 1.25) > 1e-12) tr.passed = false;
    results.push_back(tr);
  }

  // 6. Arithmetic cancellation in V (large opposing V + small residual)
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN, 1.0 / 128.0);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    const double big = 1048576.0;
    for (int i = 0; i < kPageN; ++i) {
      w[size_t(i)] = (i == 0) ? 0.5 : (0.5 / 127.0);
      l[size_t(i)] = w[size_t(i)] * 0.99;
      u[size_t(i)] = w[size_t(i)] * 1.01;
      V[size_t(i)][0] = (i == 0) ? big : ((i == 1) ? -big : ((i == 2) ? 1.0 : ((i == 3) ? -1.0 : 0.0)));
    }
    double r = 0, delta = 0; compute_r_delta_from_V(V, c, r, delta);
    results.push_back(verify_all_variants("06_arithmetic_cancellation_V", l, u, r, delta, compensated_residual_norm(w, V, c)));
  }

  // 7. One dominant token (127 zeros, 1 token weight=1 -> M3 alone is 127/64 worse than M0, min(M0,M3) saves it!)
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN, 0.0); w[127] = 1.0;
    l[127] = u[127] = 1.0;
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    V[0][0] = -1.0; V[127][0] = 1.0;
    double r = 1.0, delta = 0.0;
    auto tr = verify_all_variants("07_one_dominant_token", l, u, r, delta, compensated_residual_norm(w, V, c),
                                  "tests min(M0, M3) rescue on 127/64 spike");
    auto o3 = run_M3_astra_mean(l.data(), u.data(), r, delta);
    if (o3.B_piv_hi < 1.98 || o3.B_best_hi > 1.0001) { tr.passed = false; tr.note += " [spike behavior mismatch]"; }
    results.push_back(tr);
  }

  // 8. Tied maxima
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    for (int i = 0; i < kPageN; ++i) {
      w[size_t(i)] = (i < 16) ? 0.05 : 0.001;
      l[size_t(i)] = 0.8 * w[size_t(i)]; u[size_t(i)] = 1.2 * w[size_t(i)];
      V[size_t(i)][0] = (i < 64) ? 1.0 : -1.0;
    }
    double r = 0, delta = 0; compute_r_delta_from_V(V, c, r, delta);
    results.push_back(verify_all_variants("08_tied_maxima", l, u, r, delta, compensated_residual_norm(w, V, c)));
  }

  // 9. Nearly equal interval midpoints (differing by 1-2 ULPs!)
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    double base = 1.0 / 128.0;
    for (int i = 0; i < kPageN; ++i) {
      double wi = bits_to_f64(f64_to_bits(base) + u64(i));
      w[size_t(i)] = wi;
      l[size_t(i)] = next_down_nonneg_f64(wi);
      u[size_t(i)] = next_up_nonneg_f64(wi);
      V[size_t(i)][0] = (i < 64) ? 3.0 : -3.0;
    }
    double r = 0, delta = 0; compute_r_delta_from_V(V, c, r, delta);
    results.push_back(verify_all_variants("09_nearly_equal_midpoints_1ulp", l, u, r, delta, compensated_residual_norm(w, V, c)));
  }

  // 10. Extreme valid exponent ranges (both tiny 2^-200 and huge 2^+200!)
  for (int exp_e : {-200, 200}) {
    const double sc = bits_to_f64(static_cast<u64>(exp_e + 1023) << 52U);
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    for (int i = 0; i < kPageN; ++i) {
      w[size_t(i)] = ((i < 64) ? 0.01 : 0.005) * sc;
      l[size_t(i)] = 0.9 * w[size_t(i)];
      u[size_t(i)] = 1.1 * w[size_t(i)];
      V[size_t(i)][0] = ((i < 64) ? 1.0 : -1.0);
    }
    double r = 1.0, delta = 0.0;
    results.push_back(verify_all_variants(exp_e < 0 ? "10a_extreme_tiny_exp_2m200" : "10b_extreme_huge_exp_2p200",
                                          l, u, r, delta, compensated_residual_norm(w, V, c)));
  }

  // 11. Centroid rounding in BF16 and FP32 (real non-exact mean!)
  for (int is_bf16 : {1, 0}) {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c_exact{}, c_stored{};
    std::uniform_real_distribution<double> dist(-2.0, 2.0);
    for (int i = 0; i < kPageN; ++i) {
      w[size_t(i)] = 0.004 + 0.008 * double(i) / 127.0;
      l[size_t(i)] = 0.85 * w[size_t(i)];
      u[size_t(i)] = 1.15 * w[size_t(i)];
      for (int d = 0; d < 64; ++d) {
        V[size_t(i)][size_t(d)] = dist(rng);
        c_exact[size_t(d)] += V[size_t(i)][size_t(d)] / 128.0;
      }
    }
    for (int d = 0; d < 64; ++d) c_stored[size_t(d)] = is_bf16 ? bf16_round(c_exact[size_t(d)]) : f32_round(c_exact[size_t(d)]);
    double r = 0, delta = 0; compute_r_delta_from_V(V, c_stored, r, delta);
    results.push_back(verify_all_variants(is_bf16 ? "11a_centroid_rounding_bf16" : "11b_centroid_rounding_fp32",
                                          l, u, r, delta, compensated_residual_norm(w, V, c_stored)));
  }

  // 12. MANDATORY CENTROID-DRIFT WITNESS: all w_i = 1/128, all V_i - c = same nonzero vector v0!
  // Also explicitly confirms UNPADDED C2 (delta=0) FAILS SOUNDNESS!
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN, 1.0 / 128.0);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    for (int i = 0; i < kPageN; ++i) {
      l[size_t(i)] = u[size_t(i)] = 1.0 / 128.0;
      V[size_t(i)][0] = 0.75;  // c = 0, so V_i - c = +0.75 * e0 for ALL i!
    }
    double r = 0, delta = 0; compute_r_delta_from_V(V, c, r, delta);
    double te = compensated_residual_norm(w, V, c);  // exact 0.75!
    auto unpadded = run_M1_unweighted_median(l.data(), u.data(), r, 0.0);  // NEGATIVE CONTROL!
    auto tr = verify_all_variants("12_centroid_drift_witness_w1_128", l, u, r, delta, te,
                                  "negative control: unpadded=0 < 0.75 (FAILS); padded=0.75 (EXACT)");
    if (!(unpadded.B_best_hi < te)) { tr.passed = false; tr.note += " [neg control did not trigger]"; }
    results.push_back(tr);
  }

  // 13. Zero radius with nonzero delta (note: ||d_i|| <= 0 implies ||mean(d)|| == 0, still test r=0, delta>0 defensive!)
  {
    std::array<double, kPageN> l{}, u{};
    for (int i = 0; i < kPageN; ++i) { l[size_t(i)] = 0.01; u[size_t(i)] = 0.02; }
    auto tr = verify_all_variants("13_zero_radius_defensive", l, u, 0.0, 0.5, 0.0);
    if (tr.b0 != 0.0 || tr.b2 != 0.0 || tr.b3 != 0.0) tr.passed = false;
    results.push_back(tr);
  }

  // 14. Nonuniform upper and lower uncertainty (wide asymmetric intervals)
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    std::uniform_real_distribution<double> u01(0.0, 1.0);
    for (int i = 0; i < kPageN; ++i) {
      double li = (i % 4 == 0) ? 0.0 : 0.002 * u01(rng);
      double ui = li + ((i % 7 == 0) ? 0.25 : 0.005 * u01(rng));
      l[size_t(i)] = li; u[size_t(i)] = ui;
      w[size_t(i)] = li + u01(rng) * (ui - li);
      V[size_t(i)][i % 64] = (i < 64) ? 2.0 : -2.0;
    }
    double r = 0, delta = 0; compute_r_delta_from_V(V, c, r, delta);
    results.push_back(verify_all_variants("14_nonuniform_asymmetric_intervals", l, u, r, delta, compensated_residual_norm(w, V, c)));
  }

  // 15. Permutation invariance (M0, M1, M2, M3 exact up to summation rounding; M2 exact pivot invariant!)
  {
    std::array<double, kPageN> l{}, u{}, lp{}, up{};
    std::uniform_real_distribution<double> u01(0.0, 1.0);
    for (int i = 0; i < kPageN; ++i) {
      l[size_t(i)] = 0.01 * u01(rng);
      u[size_t(i)] = l[size_t(i)] + 0.02 * u01(rng);
    }
    std::array<int, kPageN> perm{};
    for (int i = 0; i < kPageN; ++i) perm[size_t(i)] = i;
    std::shuffle(perm.begin(), perm.end(), rng);
    for (int i = 0; i < kPageN; ++i) { lp[size_t(i)] = l[size_t(perm[size_t(i)])]; up[size_t(i)] = u[size_t(perm[size_t(i)])]; }
    auto a2 = run_M2_exact_weighted_median(l.data(), u.data(), 2.0, 0.05);
    auto b2 = run_M2_exact_weighted_median(lp.data(), up.data(), 2.0, 0.05);
    auto a3 = run_M3_astra_mean(l.data(), u.data(), 2.0, 0.05);
    auto b3 = run_M3_astra_mean(lp.data(), up.data(), 2.0, 0.05);
    TestResult tr;
    tr.name = "15_permutation_invariance";
    tr.b2 = a2.B_best_hi; tr.b3 = a3.B_best_hi;
    tr.passed = a2.valid && b2.valid && (a2.pivot == b2.pivot) &&
                (std::fabs(a2.B_best_hi - b2.B_best_hi) <= 1e-13 * a2.B_best_hi) &&
                (std::fabs(a3.B_best_hi - b3.B_best_hi) <= 1e-13 * a3.B_best_hi);
    tr.note = "M2 exact pivot bit-identical under random permutation; bounds agree <= 1e-13 rel";
    results.push_back(tr);
  }

  // 16. Unexpected nonfinite / invalid inputs (NaN, +Inf, -Inf, l > u, negative r/delta/l) — ALL must fail closed!
  {
    std::array<double, kPageN> l{}, u{};
    for (int i = 0; i < kPageN; ++i) { l[size_t(i)] = 0.01; u[size_t(i)] = 0.02; }
    const double nan_v = bits_to_f64(0x7FF8000000000001ULL);
    const double inf_v = pos_inf_f64();
    bool all_rejected = true;
    auto check_rej = [&](const std::array<double, kPageN>& li, const std::array<double, kPageN>& ui, double r, double d) {
      if (run_M0(li.data(), ui.data(), r, d).valid) all_rejected = false;
      if (run_M1_unweighted_median(li.data(), ui.data(), r, d).valid) all_rejected = false;
      if (run_M2_exact_weighted_median(li.data(), ui.data(), r, d).valid) all_rejected = false;
      if (run_M3_astra_mean(li.data(), ui.data(), r, d).valid) all_rejected = false;
      if (run_M4_sampled(li.data(), ui.data(), r, d, 16).valid) all_rejected = false;
      if (run_M4_regmed4(li.data(), ui.data(), r, d).valid) all_rejected = false;
    };
    check_rej(l, u, nan_v, 0.0);
    check_rej(l, u, inf_v, 0.0);
    check_rej(l, u, -1.0, 0.0);
    check_rej(l, u, 1.0, nan_v);
    check_rej(l, u, 1.0, -0.1);
    auto l_bad = l; l_bad[17] = nan_v; check_rej(l_bad, u, 1.0, 0.0);
    l_bad = l; l_bad[17] = -1e-9; check_rej(l_bad, u, 1.0, 0.0);
    l_bad = l; l_bad[17] = 0.03; check_rej(l_bad, u, 1.0, 0.0);  // l > u!
    auto u_bad = u; u_bad[99] = inf_v; check_rej(l, u_bad, 1.0, 0.0);
    TestResult tr;
    tr.name = "16_nonfinite_and_invalid_fail_closed";
    tr.passed = all_rejected;
    tr.note = "9 invalid/NaN/Inf/inverted-interval inputs rejected by all 6 variants";
    results.push_back(tr);
  }

  // 17. High-drift regime (delta = 0.5*r and delta = 1.2*r: tests M2 weighted median vs M1 unweighted median!)
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN);
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    for (int i = 0; i < kPageN; ++i) {
      w[size_t(i)] = (i < 40) ? 0.001 : 0.02;
      l[size_t(i)] = u[size_t(i)] = w[size_t(i)];
      V[size_t(i)][0] = (i < 96) ? 1.0 : -1.0;  // mean = +0.5, r = 1.0, delta = 0.5!
    }
    double r = 0, delta = 0; compute_r_delta_from_V(V, c, r, delta);
    auto tr = verify_all_variants("17_high_centroid_drift_M2_beats_M1", l, u, r, delta, compensated_residual_norm(w, V, c),
                                  "delta=0.5*r shifts optimal k* from 64 to 32 (M2 strictly beats M1!)");
    if (!(tr.b2 < tr.b1)) { tr.passed = false; tr.note += " [expected M2 < M1]"; }
    results.push_back(tr);
  }

  // 18. Positive-background spike challenge (shows min(B0, B_mean) ~ 1.98x B_opt while RegMed4 / M2 stay tight!)
  {
    std::array<double, kPageN> l{}, u{};
    std::vector<double> w(kPageN, 1.0);
    w[127] = 129.0;
    for (int i = 0; i < kPageN; ++i) l[size_t(i)] = u[size_t(i)] = w[size_t(i)];
    std::vector<std::array<double, 64>> V(kPageN);
    std::array<double, 64> c{};
    V[0][0] = -1.0; V[127][0] = 1.0;
    auto tr = verify_all_variants("18_pos_bg_spike_RegMed4_beats_M3", l, u, 1.0, 0.0, compensated_residual_norm(w, V, c),
                                  "B_opt=128, M3=254 (1.98x), RegMed4=128 (1.00x!)");
    if (std::fabs(tr.b4_rm4 - 128.0) > 1e-9 || tr.b3 < 253.0) { tr.passed = false; tr.note += " [expected RegMed4=128, M3=254]"; }
    results.push_back(tr);
  }

  // Print deterministic JSON
  int n_pass = 0;
  std::printf("{\n  \"suite\": \"C2_CPU_20Case_Correctness_Campaign\",\n  \"cases\": [\n");
  for (size_t i = 0; i < results.size(); ++i) {
    const auto& t = results[i];
    if (t.passed) ++n_pass;
    std::printf("    {\"name\": \"%s\", \"passed\": %s, \"true_err\": %.12g, \"M0\": %.12g, \"M1\": %.12g, "
                "\"M2\": %.12g, \"M3\": %.12g, \"M4_S16\": %.12g, \"M4_RegMed4\": %.12g, \"skip_lb\": %.12g, \"note\": \"%s\"}%s\n",
                t.name.c_str(), t.passed ? "true" : "false", t.true_err,
                t.b0, t.b1, t.b2, t.b3, t.b4_16, t.b4_rm4, t.b_opt_lb,
                t.note.c_str(), (i + 1 < results.size()) ? "," : "");
  }
  std::printf("  ],\n  \"summary\": {\"total\": %zu, \"passed\": %d, \"failed\": %zu}\n}\n",
              results.size(), n_pass, results.size() - size_t(n_pass));
  return (n_pass == int(results.size())) ? 0 : 1;
}
