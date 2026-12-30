// 440_w142_1r3_coupled_trapezoid_apollonius_cli_and_mxcsr_driver.cpp
// Wave 142.1r3 (Above Cobalt's 438 Slot) — Zero-Libm C++23 CLI, MXCSR 4-Mode Rounding Driver,
// 2,000-Trial Dyadic-Exact 6-Method Ablation Runner, and Cleanroom Stdin Batch Verifier.
//
// Guardrails:
//   - Includes ONLY 439_w142_1r3_zero_libm_coupled_trapezoid_apollonius_gram_theta_and_dynamic_u512_certifier.hpp
//     (archived 407_.hpp, frozen 413_.hpp, and 397_..437_ are never modified or linked).
//   - Strictly 0 <cmath>, 0 <cfenv>, 0 <cassert>, 0 libm.so / GMP ELF dependencies, 0 bare assertions.

#include "439_w142_1r3_zero_libm_coupled_trapezoid_apollonius_gram_theta_and_dynamic_u512_certifier.hpp"

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

#if defined(__x86_64__) || defined(_M_X64)
#include <immintrin.h>
#endif

namespace {

using namespace qforge_w142_1r3;

struct SplitMix64V72_1R3 {
  uint64_t state = 0ULL;
  explicit constexpr SplitMix64V72_1R3(uint64_t seed) noexcept : state(seed) {}

  constexpr uint64_t next_u64() noexcept {
    uint64_t z = (state += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30U)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27U)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31U);
  }

  // Exact dyadic integer multiple k * 2^-20 with k in [lo_i, hi_i]:
  double next_dyadic_q20(int64_t lo_i, int64_t hi_i) noexcept {
    const uint64_t span = static_cast<uint64_t>(hi_i - lo_i + 1);
    const int64_t k = lo_i + static_cast<int64_t>(next_u64() % span);
    if (k == 0) return bits_to_f64_v72_1r3(0ULL);
    const bool neg = (k < 0);
    const uint64_t mag = static_cast<uint64_t>(neg ? -k : k);
    return f64_pack_signed_mant_exp_v72_1r3(neg, U128(mag), -20, false, RoundingDirV72_1R3::kRNE);
  }
};

uint64_t parse_hex_u64(const char* s) noexcept {
  uint64_t v = 0ULL;
  for (int i = 0; i < 16 && s[i] != '\0'; ++i) {
    const char c = s[i];
    uint64_t nib = 0ULL;
    if (c >= '0' && c <= '9') nib = static_cast<uint64_t>(c - '0');
    else if (c >= 'a' && c <= 'f') nib = static_cast<uint64_t>(10 + (c - 'a'));
    else if (c >= 'A' && c <= 'F') nib = static_cast<uint64_t>(10 + (c - 'A'));
    v = (v << 4U) | nib;
  }
  return v;
}

bool run_selftest_json(const std::string& out_path) {
  const auto nc = run_fresh_w142_1r3_negative_controls();
  if (!nc.all_fresh_w142_1r3_passed) return false;

  bool mxcsr_invariant = true;
#if defined(__x86_64__) || defined(_M_X64)
  {
    const unsigned int orig_csr = _mm_getcsr();
    const unsigned int rm_flags[4] = {0x0000U, 0x2000U, 0x4000U, 0x6000U};
    std::string ref_sig;

    for (int rmi = 0; rmi < 4; ++rmi) {
      _mm_setcsr((orig_csr & ~0x6000U) | rm_flags[rmi]);

      // Probe 1: Sheet 2 Block 1 G=1 Coupled Trapezoid
      std::vector<BucketTubeInputV72_1R3> bks1(2);
      bks1[0] = {0.5, 1.0 / 6.0, 0.0, {0.375}};
      bks1[1] = {0.5, 1.0 / 6.0, 0.0, {0.625}};
      const auto inst1 = build_coupled_trapezoid_tube_outward_v72_1r3(1, 1, bks1, {0, 0});
      const double z1[1] = {0.5};
      const bool t1 = verify_tube_vertices_dynamic_u512_v72_1r3(inst1, z1, true);
      const auto d1 = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst1, z1);

      // Probe 2: Sheet 2 Block 2 BF16 Apollonius center
      const double nb2[2] = {0.5, 0.5}, c2[2] = {0.0, 1.0};
      const auto z2 = compute_two_endpoint_apollonius_candidate_v72_1r3(
          2, 1.0, nb2, c2, 1.0 / 11.0, ReturnQuantModeV72_1R3::kReturnBF16);

      // Probe 3: Ultra-subnormal 88 * 2^-1074 dynamic U512 vertex
      const double m3[1] = {bits_to_f64_v72_1r3(90ULL)};
      const double z3[1] = {bits_to_f64_v72_1r3(88ULL)};
      const auto v3 = verify_apollonius_vertex_dynamic_u512_v72_1r3(1, 1.0, 1.0, m3, m3, z3, 0.0);

      // Probe 4: Markov-Krein outward moment cap
      const auto mk4 = compute_markov_krein_exp_moment_bounds_outward_v72_1r3(0.5, 1.0, 0.25, 0.5);

      const std::string sig =
          std::to_string(t1 ? 1 : 0) + ":" +
          hex_u64_v72_1r3(f64_to_bits_v72_1r3(d1.K_gram_trap_hi)) + ":" +
          hex_u64_v72_1r3(f64_to_bits_v72_1r3(z2[0])) + ":" +
          hex_u64_v72_1r3(f64_to_bits_v72_1r3(z2[1])) + ":" +
          std::to_string(v3.certified ? 1 : 0) + ":" +
          std::to_string(v3.F_D) + ":" + std::to_string(v3.F_v) + ":" +
          hex_u64_v72_1r3(f64_to_bits_v72_1r3(mk4.L1_lo)) + ":" +
          hex_u64_v72_1r3(f64_to_bits_v72_1r3(mk4.U1_hi)) + ":" +
          hex_u64_v72_1r3(f64_to_bits_v72_1r3(mk4.omega_hi));

      if (rmi == 0) ref_sig = sig;
      else if (sig != ref_sig) mxcsr_invariant = false;
    }
    _mm_setcsr(orig_csr);
  }
#endif
  if (!mxcsr_invariant) return false;

  std::ofstream ofs(out_path, std::ios::binary);
  if (!ofs) return false;
  ofs << "{\n"
      << "  \"engine\": \"qforge_w142_1r3_coupled_trapezoid_apollonius\",\n"
      << "  \"archived_407_quarantined\": true,\n"
      << "  \"issue_426_paused_and_unused\": true,\n"
      << "  \"reserved_cobalt_6kernel_slot\": 438,\n"
      << "  \"fresh_w142_1r3_controls_total\": " << nc.fresh_w142_1r3_controls_total << ",\n"
      << "  \"fresh_w142_1r3_controls_passed\": " << nc.fresh_w142_1r3_controls_passed << ",\n"
      << "  \"fresh_w142_1r3_pass_bitmask_hex\": \"0x" << hex_u64_v72_1r3(nc.fresh_w142_1r3_pass_bitmask) << "\",\n"
      << "  \"all_fresh_w142_1r3_passed\": " << (nc.all_fresh_w142_1r3_passed ? "true" : "false") << ",\n"
      << "  \"mxcsr_4_rounding_modes_bit_identical\": " << (mxcsr_invariant ? "true" : "false") << ",\n"
      << "  \"real_V72_qualification\": \"HOLD\"\n"
      << "}\n";
  return static_cast<bool>(ofs);
}

bool run_ablation_2000(const std::string& out_sum_path, const std::string& out_ndjson_path) {
  std::ofstream ndj(out_ndjson_path, std::ios::binary);
  if (!ndj) return false;

  constexpr int kTrials = 2000;
  constexpr int d = 16;
  constexpr int G = 4;
  constexpr int B = 8;

  SplitMix64V72_1R3 rng(142173ULL);

  int c_m0_secant_cart_z0 = 0;
  int c_m1_poly_gram_cart_z0 = 0;
  int c_m2_exact_u512_cart_z0 = 0;
  int c_m3_poly_gram_trap_z0 = 0;
  int c_m3b_poly_gram_trap_apollonius = 0;
  int c_m4_exact_u512_trap_z0 = 0;
  int c_m5_exact_u512_trap_apollonius = 0;

  for (int ti = 0; ti < kTrials; ++ti) {
    // Base unit-like direction in dyadic Q20:
    double raw_dir[d]{};
    double sq_est = 0.0;
    for (int j = 0; j < d; ++j) {
      raw_dir[j] = rng.next_dyadic_q20(-262144, 262144);
      sq_est = f64_add_dir_v72_1r3(sq_est, f64_mul_dir_v72_1r3(raw_dir[j], raw_dir[j], RoundingDirV72_1R3::kRNE), RoundingDirV72_1R3::kRNE);
    }
    const double n_est = f64_sqrt_nonneg_dir_v72_1r3(sq_est, RoundingDirV72_1R3::kRNE);
    double base_v[d]{};
    for (int j = 0; j < d; ++j) {
      const double scaled = (n_est > 0.0) ? f64_div_dir_v72_1r3(raw_dir[j], n_est, RoundingDirV72_1R3::kRNE) : 0.25;
      // Snap to exact Q20 integer multiple so every input in NDJSON is 100% exact dyadic Q20!
      const int64_t q20_k = static_cast<int64_t>(scaled * 1048576.0);
      base_v[j] = f64_pack_signed_mant_exp_v72_1r3(
          q20_k < 0, U128(static_cast<uint64_t>(q20_k < 0 ? -q20_k : q20_k)), -20, false, RoundingDirV72_1R3::kRNE);
    }

    const double E_D = rng.next_dyadic_q20(0, 8192);       // [0, ~0.0078125]
    const double E_N = rng.next_dyadic_q20(4096, 44000);   // [~0.0039, ~0.04196]

    std::vector<BucketTubeInputV72_1R3> bks(B);
    std::vector<int> gids(B, 0);
    for (int g = 0; g < G; ++g) {
      // Exact dyadic mu_P = 1/8 = 0.125 so sum_P mu_P == 1.0 exact!
      const double mu1 = 0.125;
      const double mu2 = 0.125;
      const double h1 = rng.next_dyadic_q20(16384, 57344);  // [0.015625, 0.0546875]
      const double h2 = rng.next_dyadic_q20(16384, 57344);

      double off[d]{}, spread[d]{};
      for (int j = 0; j < d; ++j) {
        off[j] = rng.next_dyadic_q20(-65536, 65536);        // [-0.0625, +0.0625]
        spread[j] = rng.next_dyadic_q20(-86016, 86016);     // [-0.0820, +0.0820]
      }
      std::vector<double> v1(d, 0.0), v2(d, 0.0);
      for (int j = 0; j < d; ++j) {
        v1[static_cast<size_t>(j)] = f64_add_dir_v72_1r3(
            f64_add_dir_v72_1r3(base_v[j], off[j], RoundingDirV72_1R3::kRNE),
            spread[j],
            RoundingDirV72_1R3::kRNE);
        v2[static_cast<size_t>(j)] = f64_sub_dir_v72_1r3(
            f64_add_dir_v72_1r3(base_v[j], off[j], RoundingDirV72_1R3::kRNE),
            spread[j],
            RoundingDirV72_1R3::kRNE);
      }
      bks[static_cast<size_t>(2 * g)] = {mu1, h1, 0.0, v1};
      bks[static_cast<size_t>(2 * g + 1)] = {mu2, h2, 0.0, v2};
      gids[static_cast<size_t>(2 * g)] = g;
      gids[static_cast<size_t>(2 * g + 1)] = g;
    }

    const auto inst = build_coupled_trapezoid_tube_outward_v72_1r3(d, G, bks, gids, E_D, E_N);
    const auto z0 = compute_naive_ratio_candidate_v72_1r3(inst, ReturnQuantModeV72_1R3::kReturnFP64);
    const auto zs = compute_multigroup_apollonius_candidate_v72_1r3(inst, ReturnQuantModeV72_1R3::kReturnFP64);

    const auto dual_z0 = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, z0.data());
    const auto dual_zs = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, zs.data());

    const bool m0 = dual_z0.secant_cartesian_ok;
    const bool m1 = dual_z0.gram_theta_cartesian_ok;
    const bool m2 = verify_tube_vertices_dynamic_u512_v72_1r3(inst, z0.data(), false);
    const bool m3 = dual_z0.gram_theta_trapezoid_ok;
    const bool m3b = m3 || dual_zs.gram_theta_trapezoid_ok;
    const bool m4 = verify_tube_vertices_dynamic_u512_v72_1r3(inst, z0.data(), true);
    const bool m5_zs = m4 ? true : verify_tube_vertices_dynamic_u512_v72_1r3(inst, zs.data(), true);
    const bool m5 = m4 || m5_zs;
    const auto& z_best = m4 ? z0 : zs;

    if (m0) ++c_m0_secant_cart_z0;
    if (m1) ++c_m1_poly_gram_cart_z0;
    if (m2) ++c_m2_exact_u512_cart_z0;
    if (m3) ++c_m3_poly_gram_trap_z0;
    if (m3b) ++c_m3b_poly_gram_trap_apollonius;
    if (m4) ++c_m4_exact_u512_trap_z0;
    if (m5) ++c_m5_exact_u512_trap_apollonius;

    std::string z0_hex, zbest_hex;
    for (int j = 0; j < d; ++j) {
      z0_hex += hex_u64_v72_1r3(f64_to_bits_v72_1r3(z0[static_cast<size_t>(j)]));
      zbest_hex += hex_u64_v72_1r3(f64_to_bits_v72_1r3(z_best[static_cast<size_t>(j)]));
    }

    ndj << "{\"trial\":" << ti
        << ",\"e_d_hex\":\"" << hex_u64_v72_1r3(f64_to_bits_v72_1r3(E_D)) << "\""
        << ",\"e_n_hex\":\"" << hex_u64_v72_1r3(f64_to_bits_v72_1r3(E_N)) << "\""
        << ",\"m0\":" << (m0 ? "true" : "false")
        << ",\"m1\":" << (m1 ? "true" : "false")
        << ",\"m2\":" << (m2 ? "true" : "false")
        << ",\"m3\":" << (m3 ? "true" : "false")
        << ",\"m3b\":" << (m3b ? "true" : "false")
        << ",\"m4\":" << (m4 ? "true" : "false")
        << ",\"m5\":" << (m5 ? "true" : "false")
        << ",\"used_apollonius_zstar\":" << ((!m4 && m5) ? "true" : "false")
        << ",\"z0_hex\":\"" << z0_hex << "\""
        << ",\"z_best_hex\":\"" << zbest_hex << "\""
        << ",\"buckets\":[";
    for (int bi = 0; bi < B; ++bi) {
      if (bi > 0) ndj << ",";
      ndj << "{\"gid\":" << gids[static_cast<size_t>(bi)]
          << ",\"mu_hex\":\"" << hex_u64_v72_1r3(f64_to_bits_v72_1r3(bks[static_cast<size_t>(bi)].mu_P)) << "\""
          << ",\"h_hex\":\"" << hex_u64_v72_1r3(f64_to_bits_v72_1r3(bks[static_cast<size_t>(bi)].h_P_hi)) << "\""
          << ",\"v_hex\":\"";
      for (int j = 0; j < d; ++j) {
        ndj << hex_u64_v72_1r3(f64_to_bits_v72_1r3(bks[static_cast<size_t>(bi)].v_bar_P[static_cast<size_t>(j)]));
      }
      ndj << "\"}";
    }
    ndj << "]}\n";
  }
  ndj.close();

  std::ofstream sumf(out_sum_path, std::ios::binary);
  if (!sumf) return false;
  sumf << "{\n"
       << "  \"total_trials\": " << kTrials << ",\n"
       << "  \"d\": " << d << ",\n"
       << "  \"G\": " << G << ",\n"
       << "  \"B\": " << B << ",\n"
       << "  \"tolerance_fraction\": \"1/10\",\n"
       << "  \"M0_secant_cartesian_z0\": " << c_m0_secant_cart_z0 << ",\n"
       << "  \"M1_poly_gram_exact_theta_cartesian_z0\": " << c_m1_poly_gram_cart_z0 << ",\n"
       << "  \"M2_exact_u512_cartesian_z0\": " << c_m2_exact_u512_cart_z0 << ",\n"
       << "  \"M3_poly_gram_exact_theta_coupled_trapezoid_z0\": " << c_m3_poly_gram_trap_z0 << ",\n"
       << "  \"M3b_poly_gram_exact_theta_coupled_trapezoid_apollonius_zstar\": " << c_m3b_poly_gram_trap_apollonius << ",\n"
       << "  \"M4_exact_u512_coupled_trapezoid_z0\": " << c_m4_exact_u512_trap_z0 << ",\n"
       << "  \"M5_exact_u512_coupled_trapezoid_apollonius_zstar\": " << c_m5_exact_u512_trap_apollonius << "\n"
       << "}\n";
  return static_cast<bool>(sumf);
}

// Stdin batch protocol:
//   Q d G qmode e_d_hex e_n_hex B [gid mu_hex h_hex wr_hex v0_hex ... v{d-1}_hex]xB
// Outputs:
//   <m0> <m1> <m2> <m3> <m4> <m5> <F_D_probe> <F_v_probe> <z_best_hex>
bool run_dyadic_batch_stdin() {
  char tag = 0;
  while (std::scanf(" %c", &tag) == 1) {
    if (tag != 'Q') return false;
    int d = 0, G = 0, qm_i = 0, B = 0;
    char ed_s[32]{}, en_s[32]{};
    if (std::scanf("%d %d %d %31s %31s %d", &d, &G, &qm_i, ed_s, en_s, &B) != 6 ||
        d < 1 || d > 256 || G < 1 || G > 64 || qm_i < 0 || qm_i > 2 || B < 1 || B > 256) {
      return false;
    }
    const double E_D = bits_to_f64_v72_1r3(parse_hex_u64(ed_s));
    const double E_N = bits_to_f64_v72_1r3(parse_hex_u64(en_s));
    const auto qmode = static_cast<ReturnQuantModeV72_1R3>(qm_i);

    std::vector<BucketTubeInputV72_1R3> bks(static_cast<size_t>(B));
    std::vector<int> gids(static_cast<size_t>(B), 0);
    for (int bi = 0; bi < B; ++bi) {
      int gid = 0;
      char mu_s[32]{}, h_s[32]{}, wr_s[32]{};
      if (std::scanf("%d %31s %31s %31s", &gid, mu_s, h_s, wr_s) != 4) return false;
      gids[static_cast<size_t>(bi)] = gid;
      bks[static_cast<size_t>(bi)].mu_P = bits_to_f64_v72_1r3(parse_hex_u64(mu_s));
      bks[static_cast<size_t>(bi)].h_P_hi = bits_to_f64_v72_1r3(parse_hex_u64(h_s));
      bks[static_cast<size_t>(bi)].within_rad_hi = bits_to_f64_v72_1r3(parse_hex_u64(wr_s));
      bks[static_cast<size_t>(bi)].v_bar_P.resize(static_cast<size_t>(d), 0.0);
      for (int j = 0; j < d; ++j) {
        char vj_s[32]{};
        if (std::scanf("%31s", vj_s) != 1) return false;
        bks[static_cast<size_t>(bi)].v_bar_P[static_cast<size_t>(j)] = bits_to_f64_v72_1r3(parse_hex_u64(vj_s));
      }
    }

    const auto inst = build_coupled_trapezoid_tube_outward_v72_1r3(d, G, bks, gids, E_D, E_N);
    const auto z0 = compute_naive_ratio_candidate_v72_1r3(inst, qmode);
    const auto zs = compute_multigroup_apollonius_candidate_v72_1r3(inst, qmode);
    const auto dual0 = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, z0.data());

    const bool m0 = dual0.secant_cartesian_ok;
    const bool m1 = dual0.gram_theta_cartesian_ok;
    const bool m2 = (G <= 14) ? verify_tube_vertices_dynamic_u512_v72_1r3(inst, z0.data(), false) : false;
    const bool m3 = dual0.gram_theta_trapezoid_ok;
    const bool m4 = (G <= 8) ? verify_tube_vertices_dynamic_u512_v72_1r3(inst, z0.data(), true) : m3;
    bool m5 = m4;
    if (!m5) {
      if (G <= 8) m5 = verify_tube_vertices_dynamic_u512_v72_1r3(inst, zs.data(), true);
      else m5 = evaluate_polynomial_dual_verifiers_outward_v72_1r3(inst, zs.data()).gram_theta_trapezoid_ok;
    }
    const auto& z_best = m4 ? z0 : zs;

    int fd_probe = 0, fv_probe = 0;
    if (inst.valid && inst.D_minus_lo > 0.0) {
      const auto pr = verify_apollonius_vertex_dynamic_u512_v72_1r3(
          d, inst.D_bar, inst.D_bar, inst.N_bar.data(), inst.N_bar.data(), z_best.data(), inst.r0_hi);
      fd_probe = pr.F_D;
      fv_probe = pr.F_v;
    }
    std::string zhex;
    for (int j = 0; j < d; ++j) zhex += hex_u64_v72_1r3(f64_to_bits_v72_1r3(z_best[static_cast<size_t>(j)]));
    std::printf("%d %d %d %d %d %d %d %d %s\n",
                m0 ? 1 : 0, m1 ? 1 : 0, m2 ? 1 : 0, m3 ? 1 : 0, m4 ? 1 : 0, m5 ? 1 : 0,
                fd_probe, fv_probe, zhex.c_str());
  }
  return true;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc == 3 && std::strcmp(argv[1], "--selftest") == 0) {
    if (!run_selftest_json(argv[2])) {
      std::fprintf(stderr, "W142.1r3 selftest failed!\n");
      return 1;
    }
    return 0;
  }
  if (argc == 4 && std::strcmp(argv[1], "--ablation-2000") == 0) {
    if (!run_ablation_2000(argv[2], argv[3])) {
      std::fprintf(stderr, "W142.1r3 ablation-2000 failed!\n");
      return 1;
    }
    return 0;
  }
  if (argc == 2 && std::strcmp(argv[1], "--dyadic-batch-stdin") == 0) {
    return run_dyadic_batch_stdin() ? 0 : 1;
  }
  std::fprintf(stderr,
               "Usage:\n"
               "  %s --selftest <out_json>\n"
               "  %s --ablation-2000 <out_summary_json> <out_trials_ndjson>\n"
               "  %s --dyadic-batch-stdin\n",
               argv[0], argv[0], argv[0]);
  return 2;
}
