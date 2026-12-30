#include "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"
#include <cstdio>
#include <cstdlib>
#include <algorithm>
using namespace qforge_w142_v72;
using namespace qforge_w141_v71;
int main(int argc, char** argv) {
 const int T=argc>1?std::atoi(argv[1]):32804;
 
 const int P=argc>2?std::atoi(argv[2]):255;
 const int H=3, sink=2;
 if (T<131||P<1||P>1024||128*P+3>T) return 1;
 std::vector<float> K((size_t)T*64,0),V((size_t)T*64,0),Q(64*H,0);
 // Nonzero rows are the two sinks. True output is strictly positive along e0.
 Q[0]=0x1p-12f; Q[64]=0x1p-18f; Q[128]=0x1p-30f;
 K[64]=-0x1p-18f;
 V[0]=1; V[64]=-1;
 
 std::vector<std::vector<uint8_t>> packets;
 if(!seal_progressive_wire_packets_v71(T,sink,P,K.data(),V.data(),packets)) return 2;
 qforge_w140_v68::ProgressiveWireLinkV68 wire(packets);
 const auto out=route_progressive_gate_v72(wire,H,P,Q.data(),0.1);
 const auto &base=out.base;
 std::printf("T=%d P=%d success=%d fast=%u exact_uniform=%u tier1b=%u refused=%u extra=%u decoded=%u\n",T,P,int(base.ok),out.fast_path_heads,out.tier1a_uniform_fallback_heads,out.tier1b_kulisch_fallback_heads,out.uncertified_refused_heads,base.extra_passes,base.value_pages_decoded);
 if(!base.ok) return 0;
 for(int h=0;h<H;++h){
  const auto* z=base.returned_z.data()+h*64;
  const auto& budget=out.head_budget[h];
  if(!std::all_of(z+1,z+64,[](double d){return d==0;})) return 3;
  std::printf("h=%d status=%d z0=%.17g z0hex=%a z1..63=all_zero weight=%.17g arith=%.17g prog=%.17g repr=%.17g output=%.17g\n",h,int(out.head_status[h]),z[0],z[0],budget.b_weight_hi,budget.b_arith_hi,budget.b_prog_hi,budget.b_repr_hi,budget.b_output_hi);
 }
}
