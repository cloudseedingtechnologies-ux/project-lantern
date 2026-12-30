// Standalone mathematical regression for Carbon Wave 140 (#397). No file or device I/O.
#include "carbon397.hpp"
#include <cstdio>
using namespace qforge_w140_v68;
int main(){
  constexpr int P=4, D=64, S=4, T=S+128*P, H=1;
  std::vector<float> k(T*D,0), v(T*D,0);
  float q[D]={1};
  for(int p=0;p<P;++p) {
    const int i=(S+128*p)*D;
    k[i]=16;
    std::fill_n(v.data()+i,D,262144.0f);
  }
  std::vector<std::vector<uint8_t>> pkts;
  if(!seal_progressive_wire_packets_outward_v68(T,S,P,k.data(),v.data(),pkts)) return 2;
  std::puts("tau,policy,ok,first,final,extra,y_component,b_hi");
  for(double tau:{0.10,0.15}) for(int policy:{3,6,7,8,10,11}){
    ProgressiveWireLinkV68 link(pkts);
    const auto r=route_progressive_causal_v68(link,H,P,q,tau,static_cast<ProgressivePolicyKindV68>(policy));
    if(!r.ok||r.output_y.size()!=64||r.certified_B_hi.size()!=1) return 3;
    for (double x:r.output_y) if (x!=r.output_y[0]) return 4;
    std::printf("%.2f,%d,%d,",tau,policy,int(r.ok));
    for(auto const &levels:{r.first_bits,r.final_bits}){
      if (levels.size()!=P) return 5;
      for(int i=0;i<P;++i) std::printf("%s%d",i?"-":"",levels[i]);
      std::printf(",");
    }
    std::printf("%u,%.17g,%.17g\n",r.extra_passes,r.output_y[0],r.certified_B_hi[0]);
  }
}
