// 414_w142_1_v72_1_q112_repair_joint_centroid_and_astra_checks_cli_driver.cpp
// Wave 142.1 (Gate V72.1 Continuation) — Zero-Libm C++23 CLI Driver & Self-Test Profiler
//   Modes:
//     --selftest             : Runs all 24 fresh NC_W142_1_01..24 controls (reporting W142 36 & historical 208 separately)
//     --astra-probe-v72-1    : Runs Astra's exact probe.cpp divisor & Tier-1B table against Repaired V72.1 (plus 65537..100000)
//     --joint-centroid-demo  : Emits deterministic JSON benchmarks on Fixed & Interval Joint-Centroid bounds

#include "413_w142_1_v72_1_repaired_u192_q112_divider_kulisch2304_and_joint_centroid_engine.hpp"

#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

namespace {

int run_selftest_json() {
  const auto rep = qforge_w142_v72_1::run_fresh_w142_1_negative_controls_v72_1();
  std::printf("{\n");
  std::printf("  \"wave\": \"Wave_142_1_Gate_V72_1\",\n");
  std::printf("  \"real_V72_qualification\": \"%s\",\n", rep.real_v72_qualification);
  std::printf("  \"fresh_w142_1_controls_total\": %d,\n", rep.fresh_w142_1_controls_total);
  std::printf("  \"fresh_w142_1_controls_passed\": %d,\n", rep.fresh_w142_1_controls_passed);
  std::printf("  \"fresh_w142_1_pass_bitmask_hex\": \"0x%016llX\",\n",
              static_cast<unsigned long long>(rep.fresh_w142_1_pass_bitmask));
  std::printf("  \"prior_w142_controls_reverified_separately\": %d,\n", rep.prior_w142_controls_reverified);
  std::printf("  \"historical_w139_w141_reverified_separately\": %d,\n", rep.historical_w139_w141_reverified);
  std::printf("  \"epochs_strictly_separated\": %s,\n", rep.epochs_strictly_separated ? "true" : "false");
  std::printf("  \"all_fresh_w142_1_passed\": %s\n", rep.all_fresh_w142_1_passed ? "true" : "false");
  std::printf("}\n");
  return rep.all_fresh_w142_1_passed ? 0 : 1;
}

int run_astra_probe_v72_1() {
  using namespace qforge_w142_v72_1;
  using qforge_w142_v72::TelescopingErrorBudgetV72;
  using qforge_w142_v72::certify_returned_vector_v72;

  constexpr U128 S = (U128(1ULL) << 112U);
  const uint64_t divs[] = {16384ULL, 32767ULL, 32768ULL, 32769ULL, 32803ULL, 32804ULL, 65535ULL, 65536ULL, 65538ULL, 100000ULL};
  for (uint64_t t : divs) {
    U192V72_1 den{(U128(t & 0xFFFFULL) << 112U), (t >> 16U)};
    U128 fl = 0U, cl = 0U;
    bool exact = false;
    const bool ok = div_q112_u192_floor_and_ceil_v72_1(S, den, fl, cl, exact);
    if (!ok) return 2;
    std::printf("div %llu %llu %llu %llu %llu %d\n",
                static_cast<unsigned long long>(t),
                static_cast<unsigned long long>(fl >> 64U),
                static_cast<unsigned long long>(fl),
                static_cast<unsigned long long>(cl >> 64U),
                static_cast<unsigned long long>(cl),
                exact ? 1 : 0);
  }

  const int ns[] = {544, 32768, 32769, 32804, 65536, 65537, 65538, 100000};
  for (int n : ns) {
    std::vector<double> k(static_cast<size_t>(n) * 64U, 0.0);
    std::vector<double> v(static_cast<size_t>(n) * 64U, 0.0);
    double q[64] = {1.0}, h[64]{}, z[64]{}, bw = 0.0, ba = 0.0;
    for (int i = 0; i < n; ++i) v[static_cast<size_t>(i) * 64U] = 1.0;
    k[static_cast<size_t>(n - 1) * 64U] = -1.0;
    const bool ok = run_tier1b_kulisch2304_u192_q112_head_v72_1(
        n, q, k.data(), v.data(), 1.0, qforge_w141_v71::ReturnQuantModeV71::kReturnFP64, h, z, bw, ba);
    TelescopingErrorBudgetV72 bgt{};
    bgt.b_weight_hi = bw;
    bgt.b_arith_hi = ba;
    const bool cert = ok && certify_returned_vector_v72(bgt, h, z, 0.10);
    for (int j = 1; j < 64; ++j) {
      if (z[j] != 0.0) return 3;
    }
    std::printf("tier %d %d %d %.17g %.17g %.17g %.17g\n",
                n, ok ? 1 : 0, cert ? 1 : 0, h[0], z[0], bw, ba);
  }
  return 0;
}

int run_joint_centroid_demo() {
  using namespace qforge_w142_v72_1;
  const double w_astra[4] = {0.0, 1.0, 1.0, 2.0};
  const auto jc = compute_joint_centroid_fixed_weights_outward_v72_1(4, w_astra, 1.0, 0.25, 1.0);
  const double wlo[2] = {0.0, 0.0}, whi[2] = {1.0, 1.0};
  const auto naive_ivl = compute_joint_centroid_fixed_weights_outward_v72_1(2, whi, 1.0, 0.0, 1.0);
  const double exact_ivl = compute_joint_centroid_interval_weights_outward_v72_1(2, wlo, whi, 1.0, 0.0, 1.0);
  std::printf("{\n");
  std::printf("  \"astra_0112_phi1_hi\": %.17g,\n", jc.phi1_hi);
  std::printf("  \"astra_0112_phi2_hi\": %.17g,\n", jc.phi2_hi);
  std::printf("  \"astra_0112_phi_joint_hi\": %.17g,\n", jc.phi_joint_hi);
  std::printf("  \"interval_01_naive_upper_unsound\": %.17g,\n", naive_ivl.phi_joint_hi);
  std::printf("  \"interval_01_exact_minimax_hi\": %.17g\n", exact_ivl);
  std::printf("}\n");
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  const std::string mode = (argc >= 2) ? std::string(argv[1]) : std::string("--selftest");
  if (mode == "--selftest") return run_selftest_json();
  if (mode == "--astra-probe-v72-1") return run_astra_probe_v72_1();
  if (mode == "--joint-centroid-demo") return run_joint_centroid_demo();
  std::fprintf(stderr, "Unknown mode: %s\n", mode.c_str());
  return 2;
}
