// Two synthetic default-config counterexamples. All arrays are in memory.
// Run without arguments for the two small cases. "grid" preserves packet bytes
// and paired controls. Neither the sealer nor router headers are edited here.
#include "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"
#include <bit>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
using namespace qforge_w142_v72;
using namespace qforge_w141_v71;
static_assert(std::endian::native==std::endian::little);
static void hex(const void* ptr,std::size_t size) {
    const auto data=static_cast<const unsigned char*>(ptr);
    static constexpr char a[]="0123456789abcdef";
    for(std::size_t i=0;i<size;i++){std::putchar(a[data[i]>>4]);std::putchar(a[data[i]&15]);}
}
struct Input{
    const char* name;
    bool constant;
    float key0,key1,amplitude;
};
static constexpr Input cases[]={
    {"constant_shift",true,0x1p26f,0x1p-64f,1.f},
    {"positive_tail",false,712,0,0x1p20f},
    {"constant_neutral",true,0,0x1p-64f,1.f},
    {"constant_23",true,0x1p23f,0x1p-64f,1.f},
    {"constant_28",true,0x1p28f,0x1p-64f,1.f},
    {"constant_edge",true,0x1p26f,0x1p-56f,1.f},
    {"constant_threshold",true,0x1p26f,0,1.f},
    {"uniform",false,0,0,1.f},
    {"unit_tail",false,712,0,1.f},
    {"true_zero",false,712,0,0.f},
    {"tail_704",false,704,0,0x1p20f},
    {"tail_708",false,708,0,0x1p20f},
    {"tail_708_half",false,708,0.5f,0x1p20f},
    {"tail_708_threequarters",false,708,0.75f,0x1p20f},
    {"tail_709",false,708,1.f,0x1p20f},
    {"tail_720",false,720,0,0x1p20f},
    {"tail_744",false,744,0,0x1p20f},
    {"tail_768",false,768,0,0x1p20f}
};
int main(int argc,char** argv) {
    const bool grid=argc==2 && std::string(argv[1])=="grid";
    if(argc!=1 && !grid) return 2;
    const int n=132;
    int count=0;
    for(auto c:cases) {
        if(!grid && count==2)break;
        ++count;
        std::vector<float> K(64*n,0),V(64*n,0),Q(64,0);
        if(c.constant){
            Q[0]=256; Q[1]=0x1p-56f; Q[2]=c.key0;
            K[0]=K[64]=256;
            K[129]=K[193]=c.key1;
            for(int t=0;t<n;++t) {
                K[t*64+2]=c.key0;
                V[t*64]=1;
            }
        }else{
            Q[0]=1;
            if(c.key0!=0) K[0]=-c.key0;
            if(c.key1!=0){Q[1]=1;K[1]=-c.key1;}
            V[0]=c.amplitude;
        }
        std::vector<std::vector<std::uint8_t>> packets;
        if(!seal_progressive_wire_packets_v71(n,4,1,K.data(),V.data(),packets) || packets.size()!=8) return 3;
        if(grid) {
            std::printf("I %s 132 1 4 ",c.name);
            hex(Q.data(),64*sizeof(float));std::putchar('\n');
            for(std::size_t i=0;i<packets.size();++i) {
                std::printf("P %zu %zu ",i,packets[i].size());
                hex(packets[i].data(),packets[i].size());std::putchar('\n');
            }
            // Separate observation of the public weight API on the same lossless inputs.
            std::vector<double> k(K.begin(),K.end()),q(Q.begin(),Q.end()),center,radius;
            bool uniform=false;
            if(!compute_outward_softmax_f64_v72(n,q.data(),k.data(),1.,0.,0.,center,radius,uniform)) return 4;
            std::printf("W %d ",int(uniform));
            hex(center.data(),n*sizeof(double));std::putchar(' ');
            hex(radius.data(),n*sizeof(double));std::putchar('\n');
        }
        for(int mode=0;mode<(grid?3:1);++mode)for(int fallback=1;fallback>=(grid?0:1);--fallback) {
            qforge_w140_v68::ProgressiveWireLinkV68 link(packets);
            GateV72Config cfg{};
            cfg.v71.return_quant=static_cast<ReturnQuantModeV71>(mode);
            cfg.enable_tier1_selective_fallback=(fallback!=0);
            // First call for each case uses exactly the default arguments.
            const auto answer = (mode==0 && fallback==1)
                ? route_progressive_gate_v72(link,1,1,Q.data(),0.1)
                : route_progressive_gate_v72(link,1,1,Q.data(),0.1,cfg);
            const auto& r=answer.base;
            if(answer.head_budget.size()!=1 || answer.head_status.size()!=1) return 5;
            const auto& b=answer.head_budget[0];
            if(!grid) {
                if(!r.ok || r.returned_z.size()!=64) return 6;
                for(int j=1;j<64;j++) if(r.returned_z[j]!=0.)return 7;
                std::printf("%s ok=%d status=%d z0=%.17g pre_ceiling=%.17g tail_zero=1\n",
                    c.name,int(r.ok),int(answer.head_status[0]),r.returned_z[0],b.total_pre_output_hi());
                continue;
            }
            std::printf("R %d %d %d %d %u %u %u %u ",mode,fallback,int(r.ok),int(answer.head_status[0]),
                answer.fast_path_heads,answer.tier1a_uniform_fallback_heads,answer.tier1b_kulisch_fallback_heads,
                answer.uncertified_refused_heads);
            const double terms[]={b.b_repr_hi,b.b_weight_hi,b.b_prog_hi,b.b_arith_hi,b.b_output_hi,b.total_pre_output_hi()};
            hex(terms,sizeof(terms));
            if(r.ok){
                if(r.nominal_y.size()!=64 || r.returned_z.size()!=64) return 8;
                std::putchar(' ');hex(r.nominal_y.data(),64*sizeof(double));
                std::putchar(' ');hex(r.returned_z.data(),64*sizeof(double));
            }else std::printf(" - -");
            std::putchar('\n');
        }
        std::fflush(stdout);
    }
    return 0;
}

