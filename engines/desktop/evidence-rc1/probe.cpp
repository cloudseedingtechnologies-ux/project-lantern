// Private CPU simulator observer. Includes the original 407 header without modification.
// No model, device, history lookup, hint, trainer or candidate implementation.
#include "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"
#include <bit>
#include <cstdint>
#include <cstdio>
#include <vector>
using namespace qforge_w142_v72;
using namespace qforge_w141_v71;
using namespace qforge_w140_v68;
using std::vector;
static_assert(std::endian::native==std::endian::little && sizeof(double)==8 && sizeof(float)==4);
constexpr int T=132,D=64;
static void hex(const void* p,size_t n){
    if(!n){std::putchar('-');return;}
    const auto* m=static_cast<const uint8_t*>(p);
    const char* a="0123456789abcdef";
    char buf[4096];size_t at=0;
    for(size_t i=0;i<n;i++){
        buf[at++]=a[m[i]>>4];buf[at++]=a[m[i]&15];
        if(at==sizeof buf){std::fwrite(buf,1,at,stdout);at=0;}
    }
    if(at)std::fwrite(buf,1,at,stdout);
}
template<class T1> static void vec(const vector<T1>& v){
    std::putchar(' ');hex(v.data(),v.size()*sizeof(T1));
}
static int bits(const vector<int>& v){
    return v.empty()?-1:v.size()==1?v[0]:-2;
}
int main(){
    uint32_t total=0;
    if(std::fread(&total,4,1,stdin)!=1||total!=618)return 2;
    vector<uint16_t> words((1+2*T)*D);
    for(uint32_t i=0;i<total;i++){
        if(std::fread(words.data(),2,words.size(),stdin)!=words.size())return 3;
        vector<float> x(words.size());
        for(size_t j=0;j<words.size();j++){
            x[j]=std::bit_cast<float>(uint32_t(words[j])<<16);
            if(!is_finite_f32_v68(x[j]))return 4;
        }
        float* q=x.data();float* k=q+D;float* v=k+T*D;
        vector<vector<uint8_t>> packets;
        if(!seal_progressive_wire_packets_v71(T,4,1,k,v,packets)||packets.size()!=8)return 5;
        std::printf("I %u ",i);hex(q,D*sizeof(float));vec(words);std::putchar('\n');
        for(unsigned j=0;j<8;j++){
            std::printf("P %u %u %zu",i,j,packets[j].size());vec(packets[j]);std::putchar('\n');
        }
        for(int mode=0;mode<3;mode++)for(int fb=1;fb>=0;fb--){
            ProgressiveWireLinkV68 link(packets);
            GateV72Config cfg{};
            cfg.v71.return_quant=static_cast<ReturnQuantModeV71>(mode);
            cfg.enable_tier1_selective_fallback=(fb!=0);
            // The first call uses the literal original default arguments.
            const auto a=(mode==0 && fb==1)
                ?route_progressive_gate_v72(link,1,1,q,0.1)
                :route_progressive_gate_v72(link,1,1,q,0.1,cfg);
            const auto& r=a.base;
            if(a.head_status.size()!=1 || a.head_budget.size()!=1)return 6;
            const auto& b=a.head_budget[0];
            const double budget[]={b.b_repr_hi,b.b_weight_hi,b.b_prog_hi,b.b_arith_hi,b.b_output_hi,b.total_pre_output_hi()};
            std::printf("R %u %d %d %d %d %u %u %u %u %d %d %d %d %u %zu",i,mode,fb,int(r.ok),int(a.head_status[0]),
              a.fast_path_heads,a.tier1a_uniform_fallback_heads,a.tier1b_kulisch_fallback_heads,
              a.uncertified_refused_heads,bits(r.first_bits),bits(r.final_bits),int(r.used_box01_on_any_head),
              int(r.used_gram_trailer),link.fetch_calls,link.transferred_bytes);
            vec(link.fetched_once);std::putchar(' ');hex(budget,sizeof budget);
            vec(r.certified_B_hi);vec(r.nominal_y);vec(r.returned_z);std::putchar('\n');
        }
        // Public helper diagnostics only, after actual router calls. No substitution for a return.
        vector<double> qd(q,q+D),kd(k,k+T*D),w,r;
        bool uniform=false;
        if(!compute_outward_softmax_f64_v72(T,qd.data(),kd.data(),1.,0.,0.,w,r,uniform))return 7;
        std::printf("W %u %d",i,int(uniform));vec(w);vec(r);std::putchar('\n');
        // Orthogonal probe blocks expose each Q112 weight rounded to FP64 for comparison
        // with a separate integer reconstruction. They are not a proof of its interval.
        for(int start=0;start<T;start+=D){
            vector<double> unit(T*D,0.),yh(D),z(D);
            for(int t=start;t<start+D && t<T;t++)unit[t*D+t-start]=1.;
            double bw=0,ba=0;
            const bool ok=run_tier1b_kulisch_q112_head_v72(T,qd.data(),kd.data(),unit.data(),1.,
              ReturnQuantModeV71::kReturnFP64,yh.data(),z.data(),bw,ba);
            std::printf("U %u %d %d",i,start,int(ok));vec(yh);vec(z);
            std::putchar(' ');hex(&bw,8);std::putchar(' ');hex(&ba,8);std::putchar('\n');
        }
        if(std::fflush(stdout)!=0)return 8;
    }
    if(std::fgetc(stdin)!=EOF)return 9;
    return std::ferror(stdin)||std::ferror(stdout)?10:0;
}
