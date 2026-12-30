// Wave 142.1r5 — Standalone Zero-Libm C++23 CLI & 4-Mode MXCSR Rounding-Invariance Driver
// Compiles cleanly under -O0, -O1 -fsanitize=address,undefined, and -O3 with zero libm/cmath/cfenv/cassert/GMP symbols.

#include "449_w142_1r5_v29_zero_libm_fixed_cost_squarefree_localized_mobius_horner_and_v28_verifier.hpp"

#include <iostream>
#include <string>

namespace {

#if defined(__x86_64__) || defined(_M_X64)
inline uint32_t read_mxcsr() {
    uint32_t v = 0;
    __asm__ volatile("stmxcsr %0" : "=m"(v));
    return v;
}

inline void write_mxcsr(uint32_t v) {
    __asm__ volatile("ldmxcsr %0" : : "m"(v));
}
#endif

} // namespace

int main(int argc, char** argv) {
    bool dump_lines = false;
    bool check_mxcsr = false;
    for (int i = 1; i < argc; ++i) {
        std::string arg(argv[i]);
        if (arg == "--dump-cases") {
            dump_lines = true;
        } else if (arg == "--mxcsr-4mode") {
            check_mxcsr = true;
        }
    }

    if (dump_lines) {
        using namespace qforge_w142_1r5;
        LanternV28Atlas atlas;
        LanternV28ExperimentalPoly v28_poly;
        LanternV29FixedCostVerifier v29;
        auto cases = build_c23_benchmark_cases();
        for (const auto& bc : cases) {
            SevenBinBank bank = accumulate_7bin_bank(bc.rows);
            AuditResult r_at = atlas.evaluate(bank, bc.T);
            AuditResult r_po = v28_poly.evaluate(bank, bc.T);
            AuditResult r_29 = v29.evaluate(bank, bc.T);
            std::cout << bc.cohort << "|" << bc.name << "|"
                      << (r_at.certified_feasible ? 1 : 0) << "|"
                      << (r_po.certified_feasible ? 1 : 0) << "|" << r_po.route << "|"
                      << r_29.verdict << "|" << r_29.route << "|" << r_29.peak_lane_bits << "|"
                      << words_to_hex(r_29.words) << "\n";
        }
        return 0;
    }

    std::string baseline = qforge_w142_1r5::run_w142_1r5_c23_verification_suite();

    if (check_mxcsr) {
#if defined(__x86_64__) || defined(_M_X64)
        uint32_t saved = read_mxcsr();
        // MXCSR rounding control bits [14:13]: 0x0000 RN, 0x2000 RD, 0x4000 RU, 0x6000 RZ
        for (uint32_t rc : {0x0000U, 0x2000U, 0x4000U, 0x6000U}) {
            uint32_t next = (saved & ~0x6000U) | rc;
            write_mxcsr(next);
            std::string run_rc = qforge_w142_1r5::run_w142_1r5_c23_verification_suite();
            write_mxcsr(saved);
            qforge_w142_1r5::require_invariant(run_rc == baseline, "MXCSR 4-mode rounding invariance failed");
        }
#endif
    }

    std::cout << baseline;
    return 0;
}
