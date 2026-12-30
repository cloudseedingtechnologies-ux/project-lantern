#include "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"
#include <cstdio>
using namespace qforge_w142_v72;
using namespace qforge_w141_v71;
int main(){
 const int n=132;
 for (int id:{0,1,2,3,4,5,6,7,8}) {
 std::vector<float> K(n*64,0),V(n*64,0),Q(64,0);
 if(id<4){
   Q[0]=256;Q[1]=0x1p-56f;
   K[0]=K[64]=256;K[129]=K[193]=0x1p-64f;
   float add=id==0?0.f:id==1?0x1p23f:id==2?0x1p26f:0x1p28f;
   Q[2]=add;
   for(int i=0;i<n;i++){K[i*64+2]=add;V[i*64]=1;}
 } else {
   Q[0]=1; K[0]=id==4?-704.f:id==5?-708.f:-712.f;
   V[0]=id==8?0.f:id==7?1.f:0x1p20f;
 }
 std::vector<std::vector<uint8_t>> pkts;
 bool s=seal_progressive_wire_packets_v71(n,4,1,K.data(),V.data(),pkts);
 if(!s)return 4;
 for (int fb:{1,0}){
 qforge_w140_v68::ProgressiveWireLinkV68 link(pkts);
 GateV72Config cfg{};
 cfg.enable_tier1_selective_fallback=fb;
 auto r=route_progressive_gate_v72(link,1,1,Q.data(),0.1,cfg);
 std::printf("id%d fb%d ok%d status%d z=%a pre=%a b=%a\n",id,fb,int(r.base.ok),
 r.head_status.empty()?-1:int(r.head_status[0]),r.base.ok?r.base.returned_z[0]:-1.,
 r.base.ok?r.base.nominal_y[0]:-1.,r.head_budget.empty()?-1.:r.head_budget[0].total_pre_output_hi());std::fflush(stdout);
 }
 }
}
