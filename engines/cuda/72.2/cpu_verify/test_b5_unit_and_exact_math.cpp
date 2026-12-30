// Unit & Exact-Math Verification Driver for V72.2 Build 5 (Upgrades 5A + 5B + 5C)
// Emits machine-readable records for exact Python `fractions.Fraction` verification!
#include "feature_e_build5_engine.hpp"
#include "lantern_v72_2_build5.hpp"

#include <bit>
#include <cstdio>
#include <cstring>
#include <random>
#include <string>
#include <vector>

using namespace qforge_v72_2_b5;

static u64 f2u(double x) noexcept { return std::bit_cast<u64>(x); }

int main(int argc, char** argv) {
  const std::string mode = (argc > 1) ? std::string(argv[1]) : "all";

  if (mode == "dekker_exp" || mode == "all") {
    // 1. Emit 10,000 adversarial Dekker TwoProd pairs (random + subnormal edges + BF16 edges)
    std::mt19937_64 rng(2026122705ULL);
    auto emit_prod = [](double a, double b) {
      double p = 0.0, e = 0.0, err_hi = 0.0;
      const bool ok = two_prod_dekker_b5(a, b, p, e, err_hi);
      std::printf("PROD %d %016llx %016llx %016llx %016llx %016llx\n",
                  int(ok),
                  static_cast<unsigned long long>(f2u(a)),
                  static_cast<unsigned long long>(f2u(b)),
                  static_cast<unsigned long long>(f2u(p)),
                  static_cast<unsigned long long>(f2u(e)),
                  static_cast<unsigned long long>(f2u(err_hi)));
    };
    // Hard edge cases first:
    const double edges[] = {
        0.0, 1.0, -1.0, 256.0, -256.0,
        pow2_f64_b5(26), -pow2_f64_b5(26),
        pow2_f64_b5(-56), pow2_f64_b5(-64),
        pow2_f64_b5(-450), pow2_f64_b5(450),
        pow2_f64_b5(-451), pow2_f64_b5(451),
        u64_to_f64_b5(0x3ff0000000000001ULL),  // 1 + 2^-52
        u64_to_f64_b5(0x3fffffffffffffffULL),  // 2 - 2^-52
        u64_to_f64_b5(0x3fefffffffffffffULL),  // 1 - 2^-53
        u64_to_f64_b5(0x0010000000000000ULL),  // min normal
        u64_to_f64_b5(0x0000000000000001ULL),  // min subnormal
    };
    for (double a : edges) {
      for (double b : edges) emit_prod(a, b);
    }
    // 2,000 dense random mantissas in Dekker safe domain
    for (int i = 0; i < 2000; ++i) {
      const int ea = int(rng() % 801ULL) - 400;
      const int eb = int(rng() % 801ULL) - 400;
      const u64 ma = rng() & ((1ULL << 52U) - 1ULL);
      const u64 mb = rng() & ((1ULL << 52U) - 1ULL);
      const u64 sa = (rng() & 1ULL) << 63U;
      const u64 sb = (rng() & 1ULL) << 63U;
      const double a = u64_to_f64_b5(sa | (u64(ea + 1023) << 52U) | ma);
      const double b = u64_to_f64_b5(sb | (u64(eb + 1023) << 52U) | mb);
      emit_prod(a, b);
    }

    // 2. Emit 200 scaled fast_exp_lo / fast_exp_hi points across [0 .. 2e8]
    const double gaps[] = {
        0.0, pow2_f64_b5(-120), pow2_f64_b5(-113), pow2_f64_b5(-53), pow2_f64_b5(-20),
        1e-9, 1e-4, 0.1, 0.35, 0.5, 0.6931471805599452, 0.6931471805599453, 0.6931471805599454,
        0.6931471805599455, 0.7, 1.0, 1.3862943611198906, 2.0, 5.0, 10.0, 50.0, 100.0,
        704.0, 708.0, 708.3964185322641, 708.5, 708.7421875, 708.74609375, 708.75,
        709.0, 709.782712893384, 712.0, 720.0, 744.0, 745.1332191019412, 752.0, 768.0,
        1024.0, 65535.99999999999, 65536.0, 100000.0, 1000000.0, 89999999.0, 95000000.0
    };
    for (double g : gaps) {
      double m_lo = 0.0, m_hi = 0.0;
      i64 e_lo = 0, e_hi = 0;
      fast_exp_lo_scaled_f64_b5(-g, m_lo, e_lo);
      fast_exp_hi_scaled_f64_b5(-g, m_hi, e_hi);
      std::printf("EXP %016llx %016llx %lld %016llx %lld\n",
                  static_cast<unsigned long long>(f2u(g)),
                  static_cast<unsigned long long>(f2u(m_lo)), static_cast<long long>(e_lo),
                  static_cast<unsigned long long>(f2u(m_hi)), static_cast<long long>(e_hi));
    }
    // Plus 100 random gaps across [0, 1000]
    for (int i = 0; i < 100; ++i) {
      const double g = static_cast<double>(rng() % 10000000ULL) * 1e-4;
      double m_lo = 0.0, m_hi = 0.0;
      i64 e_lo = 0, e_hi = 0;
      fast_exp_lo_scaled_f64_b5(-g, m_lo, e_lo);
      fast_exp_hi_scaled_f64_b5(-g, m_hi, e_hi);
      std::printf("EXP %016llx %016llx %lld %016llx %lld\n",
                  static_cast<unsigned long long>(f2u(g)),
                  static_cast<unsigned long long>(f2u(m_lo)), static_cast<long long>(e_lo),
                  static_cast<unsigned long long>(f2u(m_hi)), static_cast<long long>(e_hi));
    }
  }

  if (mode == "disk_c2_skip" || mode == "all") {
    // 3. Real V72DiskStore end-to-end C2 page skipping test (8 cold pages, spiky sink + cold pages)
    const int P = 8, sink = 4, tail = 4;
    const int T = sink + P * 128 + tail;
    std::vector<float> K(size_t(T) * 64, 0.f), V(size_t(T) * 64, 0.f), Q(64, 0.f);
    Q[0] = 4.0f; Q[1] = 2.0f;
    // Sink tokens have high score (logit ~ +8..+12) and strong value signal
    for (int t = 0; t < sink; ++t) {
      K[size_t(t) * 64 + 0] = 3.0f;
      V[size_t(t) * 64 + 0] = 1.0f;
      V[size_t(t) * 64 + 1] = 0.5f;
    }
    // Cold pages 0..5 have very negative K[0] (-4..-6 -> logit -16..-24, weight ~1e-12 -> skippable!)
    // Cold pages 6..7 have moderate K[0] (2.0 -> logit +8 -> must be decoded!)
    for (int p = 0; p < P; ++p) {
      for (int i = 0; i < 128; ++i) {
        const int t = sink + p * 128 + i;
        K[size_t(t) * 64 + 0] = (p < 6) ? (-4.0f - 0.5f * float(p)) : 2.0f;
        V[size_t(t) * 64 + 0] = (p < 6) ? 0.5f : 1.0f;
        V[size_t(t) * 64 + 2] = (p < 6) ? 0.25f : -0.25f;
      }
    }
    const std::string spath = "/dev/shm/b5_unit_c2_skip_test";
    qforge_v72::V72DiskStore store{};
    if (!store.build(spath, T, sink, P, K.data(), V.data(),
                     false, false, false, false, false, qforge_v72::V72_DEFAULT_FLAGS)) {
      std::fprintf(stderr, "FAIL: V72DiskStore::build\n");
      return 10;
    }
    CobaltV722ConfigB5 cfg_skip{};
    cfg_skip.enable_c2_page_skipping = true;
    cfg_skip.delivery_format = DeliveryFormatB5::kFP64;
    const auto r_skip = route_cobalt_v72_2_build5(store, Q.data(), cfg_skip);

    CobaltV722ConfigB5 cfg_full{};
    cfg_full.enable_c2_page_skipping = false;
    cfg_full.delivery_format = DeliveryFormatB5::kFP64;
    const auto r_full = route_cobalt_v72_2_build5(store, Q.data(), cfg_full);

    double diff_sq = 0.0, ref_sq = 0.0;
    for (int c = 0; c < 64; ++c) {
      const double d = r_skip.z_deliv[c] - r_full.z_deliv[c];
      diff_sq += d * d;
      ref_sq += r_full.z_deliv[c] * r_full.z_deliv[c];
    }
    const double rel_err = (ref_sq > 0.0) ? sqrt_up_nonneg_b5(diff_sq) / sqrt_down_nonneg_b5(ref_sq) : 0.0;
    std::printf("DISK_C2_SKIP ok_skip=%d ok_full=%d total_pages=%u pages_skipped=%u pages_decoded=%u bytes_avoided=%llu b_prog_hi=%.6e b_total_hi=%.6e rel_err=%.6e\n",
                int(r_skip.ok), int(r_full.ok), r_skip.total_cold_pages, r_skip.pages_skipped,
                r_skip.pages_decoded, static_cast<unsigned long long>(r_skip.bytes_avoided),
                r_skip.budget.b_prog_hi, r_skip.budget.b_total_deliv_hi, rel_err);
    std::remove((spath + ".prog").c_str());
    std::remove((spath + ".k").c_str());
    std::remove((spath + ".shadow").c_str());
    std::remove((spath + ".dense").c_str());
    std::remove((spath + ".dense_v").c_str());
    if (!r_skip.ok || !r_full.ok || r_skip.pages_skipped < 5U || rel_err > 0.1) return 11;
  }
  return 0;
}
