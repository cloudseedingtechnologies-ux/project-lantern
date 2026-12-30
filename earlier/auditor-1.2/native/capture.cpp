// Desktop evidence capture. Direct arithmetic helper plus separate gate only.
// Pinned headers live in a private working directory, outside the release.
#include "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"
#include <bit>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
using namespace qforge_w142_v72;
using Mode = qforge_w141_v71::ReturnQuantModeV71;

static void word(double v) {
    const auto u=std::bit_cast<std::uint64_t>(v);
    for (int i=0; i<8; ++i) std::printf("%02x", unsigned((u>>(8*i))&255U));
}
static void vector64(const double* v) {
    for (int i=0; i<64; ++i) word(v[i]);
}

static bool head(int n, const std::string& kind, int mode=0) {
    std::vector<double> k(64*n,0.0), v(64*n,0.0);
    double q[64]={1.0}, h[64]={}, z[64]={};
    double bw=0.0, ba=0.0, scale=1.0;
    const int last=(n-1)*64;
    for (int i=0; i<n; ++i) v[64*i]=1.0;
    if (kind=="gap1") k[last]=-1;
    else if (kind=="gap128") k[last]=-128;
    else if (kind=="tiny") k[last]=-0x1p-120;
    else if (kind=="near65536" || kind=="at65536") {
        q[1]=0x1p-60;
        k[last]=-65536;
        if (kind=="near65536") k[last+1]=0x1p-60;
    }
    else if (kind=="uniform") {}
    else if (kind=="zero") {
        for (int i=0; i<n; ++i) v[64*i]=0.0;
    }
    else if (kind=="dot_small" || kind=="dot_big" || kind=="dot_control" || kind=="dot_zero") {
        if (n!=2) return false;
        q[0]=3; q[1]=1;
        scale=kind=="dot_control"?0.125:0.1;
        k[0]=(kind=="dot_big" || kind=="dot_control")?0x1p60:1.0;
        k[1]=-3*k[0];
        v[64]=kind=="dot_big" || kind=="dot_control"?0.0:-1.0;
        if (kind=="dot_zero") scale=1.0;
    }
    else return false;
    bool ok=run_tier1b_kulisch_q112_head_v72(n,q,k.data(),v.data(),scale,
                         static_cast<Mode>(mode),h,z,bw,ba);
    TelescopingErrorBudgetV72 budget{};
    budget.b_weight_hi=bw;
    budget.b_arith_hi=ba;
    // The diagnostic cast debit is unused by this gate. The z argument is the actual return.
    const bool accepted=ok && certify_returned_vector_v72(budget,h,z,0.1);
    std::printf("%s %d %d %d %d ",kind.c_str(),n,mode,int(ok),int(accepted));
    word(scale);std::putchar(' ');word(bw);std::putchar(' ');word(ba);std::putchar(' ');
    word(budget.total_pre_output_hi());std::putchar(' ');vector64(h);std::putchar(' ');vector64(z);
    std::putchar('\n');
    return true;
}
int main() {
    for (int n: {544,32767,32768,32769,32804,65535,65536,65537}) {
        if (!head(n,"uniform") || !head(n,"gap1")) return 3;
    }
    for (int mode: {0,1,2}) {
        if (!head(2,"dot_big",mode) || !head(2,"dot_small",mode) ||
            !head(2,"dot_control",mode) || !head(2,"dot_zero",mode) ||
            !head(2,"near65536",mode) || !head(2,"at65536",mode)) return 4;
    }
    for (int mode: {1,2}) {
        if (!head(32804,"gap1",mode)) return 5;
    }
    for (int n: {32769, 65536}) {
        if (!head(n,"tiny") || !head(n,"gap128") || !head(n,"zero")) return 6;
    }
    return 0;
}
