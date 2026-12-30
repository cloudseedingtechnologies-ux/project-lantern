// Synthetic offline probe against the 412 reference header. No real model or device.
#include "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"
#include <cstdio>
#include <string>
using namespace qforge_w142_v72;
using namespace qforge_w141_v71;
int main() {
  for (int fixture : {0,1,2,3,4}) {
    int sink=4, pages=(fixture<3?4:fixture==3?256:511);
    int T=fixture<3?544:fixture==3?32804:65537;
    std::vector<float> K(T*64,0), V(T*64,0), Q(64,0);
    for(int t=0;t<T;t++) V[t*64]=1;
    if (fixture<3) {
      Q[0]=256; Q[1]=0x1p-56f;
      for(int t=2;t<T;t++) K[t*64]=-256;
      for(int t=2;t<4;t++) K[t*64+1]=fixture==0?0x1p-64f:fixture==1?0x1p-56f:0.f;
    } else {
      Q[0]=1;
      K[128]=(fixture==3?-1.f:-0x1p-120f);
    }
    for(float M:{0.f,0x1p65f}) {
      V[1]=M; V[65]=-M;
      std::vector<std::vector<uint8_t>> pkts;
      bool sealed=seal_progressive_wire_packets_v71(T,sink,pages,K.data(),V.data(),pkts,pages==4,
          pages==4?GramTrailerModeV71::kGramTrailer174Bu8:GramTrailerModeV71::kNoGramTrailer0B);
      if(!sealed)return 3;
      for (int fallback: {1,0}) {
        qforge_w140_v68::ProgressiveWireLinkV68 lk(pkts);
        GateV72Config cfg{};
        cfg.enable_tier1_selective_fallback=fallback;
        auto r=route_progressive_gate_v72(lk,1,pages,Q.data(),0.10,cfg);
        std::printf("f%d T%d M%a fb%d ok%d status%d layer%u z0=%.17g z1=%.17g B=%.17g\n",fixture,T,double(M),fallback,
          int(r.base.ok),r.head_status.empty()?-1:int(r.head_status[0]),r.tier1b_kulisch_fallback_heads,
          r.base.ok?r.base.returned_z[0]:-1.,r.base.ok?r.base.returned_z[1]:-1.,r.head_budget.empty()?-1.:r.head_budget[0].total_pre_output_hi());std::fflush(stdout);
      }
    }
  }
}

