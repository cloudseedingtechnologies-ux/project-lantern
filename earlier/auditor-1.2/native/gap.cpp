// Small exact-identity challenge, independent of capture.cpp and the router.
// g++ -std=c++23 -O3 -ffp-contract=off -fno-fast-math gap.cpp -o gap
// Place next to verified 397/402/407 headers. No file, hardware or network calls.
#include "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
using namespace qforge_w142_v72;
using Mode = qforge_w141_v71::ReturnQuantModeV71;
static double pow2(int exponent) {
    return std::bit_cast<double>(std::uint64_t(1023 + exponent) << 52U);
}
int main(int argc, char** argv) {
    // Single case with no arguments. Pass 'sweep' for all neighboring cases.
    const bool sweep = argc == 2 && std::string(argv[1]) == "sweep";
    if (argc != 1 && !sweep) return 2;
    int wrong=0, seen=0;
    for (int k = sweep ? -182 : 120; k <= (sweep ? 182 : 120); ++k) {
        if (k != 0 && std::abs(k) < 106) continue;
        for (int order=0; order <= int(sweep); ++order)
        for (int mode=0; mode <= 2*int(sweep); ++mode)
        for (int shape=0; shape <= int(sweep); ++shape) {
            double q[64]={256.,0x1p-56}, keys[2*64]={}, values[2*64]={};
            keys[64*order+0]=-256.;
            keys[64*order+1]= k == 0 ? 0. : (k < 0 ? -1. : 1.)*pow2(56-std::abs(k));
            // Constant rows force exact normalized attention to this same row.
            for (int t=0;t<2;++t) {
                values[t*64]=shape ? -0.75 : 1.;
                values[t*64+1]=shape ? 0.5 : 0.;
            }
            double pre[64]={}, z[64]={};
            TelescopingErrorBudgetV72 b{};
            const bool ok = run_tier1b_kulisch_q112_head_v72(
                2, q, keys, values, 1., static_cast<Mode>(mode),
                pre, z, b.b_weight_hi, b.b_arith_hi);
            if (!ok) return 3;
            const bool gate = certify_returned_vector_v72(b,pre,z,0.1);
            for (int j=2;j<64;++j) if (pre[j]!=0. || z[j]!=0.) return 4;
            // Postprocessing also checks this using exact rationals.
            const double d0=z[0]-values[0], d1=z[1]-values[1];
            const bool bad = gate && 100.*(d0*d0+d1*d1) >
                             values[0]*values[0]+values[1]*values[1];
            std::printf("%d %d %d %d %a %a %a %a %a %d %d\n",k,order,mode,shape,
                        pre[0],pre[1],z[0],z[1],b.total_pre_output_hi(),int(gate),int(bad));
            ++seen;
            wrong += int(bad);
        }
    }
    std::fprintf(stderr,"Cases %d, gate accepts outside tolerance %d\n",seen,wrong);
    return 0;
}

