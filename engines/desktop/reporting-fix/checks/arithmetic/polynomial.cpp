// Exact nonconstant boundary. Let x=exp(1), S=1+x+...+x^n.
// D=(1+x^2)S, N=((90+110 x^2),20 x)S, z=(99,0).
// Then 100||(9-11x^2,-20x)||^2 = ||(90+110x^2,20x)||^2 exactly.
#include "lantern_report.hpp"
#include <iostream>
#include <cmath>
#include <vector>
#include <array>
#include <stdexcept>
namespace lr=lantern_report;
int main() {
  unsigned pass=0,fail=0,mismatch=0;
  for(int n:{19,129,130,257}) {
    const int t=2*(n+1);
    std::vector<double> k(64*t),v(64*t);
    std::array<double,64> q{},z{};q[0]=1;
    int pos=0;
    for (int i=0;i<=n+2;++i) {
      int mult=(i>=2)+(i<=n);
      for (int j=0;j<mult;++j) {
        k[pos*64]=i;
        v[pos*64]=(i<2?90:i>n?110:100);
        v[pos*64+1]=(i>0 && i<=n+1)?20/mult:0;
        ++pos;
      }
    }
    if (pos!=t) throw std::logic_error("row count");
    const auto h=lr::from_fp64(t,q.data(),k.data(),v.data());
    for (int dir:{0,-1,1}) {
      z[0]=dir==0?99.:std::nextafter(99.,dir<0?0.:110.);
      // Target y[0] is >99 because e^2>1. A downward step fails.
      const auto a=lr::assess(h,0,lr::take(true,z.data()));
      const auto wanted=dir<0?lr::State::Fail:lr::State::Pass;
      mismatch+=wanted!=a.status;pass+=a.status==lr::State::Pass;fail+=a.status==lr::State::Fail;
      std::cout<<"groups="<<n+3<<" direction="<<dir<<" expected="<<lr::name(wanted)
               <<" actual="<<lr::name(a.status)<<" method="<<a.method<<"\n";
    }
  }
  std::cout<<"PASS="<<pass<<" FAIL="<<fail<<" mismatches="<<mismatch<<"\n";
  return mismatch?1:0;
}
