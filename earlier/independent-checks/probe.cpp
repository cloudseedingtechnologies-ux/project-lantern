#include "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"
#include <cstdio>
using namespace qforge_w142_v72;
int main(){
 const U128 S=U128(1)<<112;
 for(unsigned t:{16384,32767,32768,32769,32803,32804,65535}){
    bool exact=false;
    U128 f=div_q112_ratio_floor_v72(S,t*S,exact);
    std::printf("div %u %llu %llu %d\n",t,(unsigned long long)(f>>64),(unsigned long long)f,(int)exact);
 }
 for(int n:{544,32768,32769,32804,65536}) {
  std::vector<double> k(64*n,0),v(64*n,0);
  double q[64]={1},h[64]={},z[64]={},bw=0,ba=0;
  for(int i=0;i<n;++i) v[i*64]=1;
  k[64*(n-1)]=-1;
  bool ok=run_tier1b_kulisch_q112_head_v72(n,q,k.data(),v.data(),1.0,
     qforge_w141_v71::ReturnQuantModeV71::kReturnFP64,h,z,bw,ba);
  TelescopingErrorBudgetV72 budget{};
  budget.b_weight_hi=bw;
  budget.b_arith_hi=ba;
  bool certified=ok && certify_returned_vector_v72(budget,h,z,0.1);
  for (int j=1;j<64;++j) if (z[j]!=0) return 2;
  std::printf("tier %d %d %d %.17g %.17g %.17g %.17g\n",n,(int)ok,(int)certified,h[0],z[0],bw,ba);
 }
}
