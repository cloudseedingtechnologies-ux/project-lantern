// Additional CPU-only regression for exact equality and tiny signed corrections.
// The high score has V[63]=10. Far logits individually carry V[63]=10 or ±30.
#include "lantern_report.hpp"
#include <array>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <vector>
using namespace lantern_report;

static std::uint16_t bf(float value) {
  std::uint32_t raw;
  std::memcpy(&raw,&value,4);
  if(raw&65535) throw std::logic_error("fixture must be exact BF16");
  return std::uint16_t(raw>>16);
}
int main(){
  unsigned pass=0,fail=0,missing=0;
  for(int rows:{96,97,132}) for(int tail:{10,-30,30}) {
    std::array<std::uint16_t,64> q{};
    std::array<double,64> z{};
    std::vector<std::uint16_t> k(rows*64),v(rows*64);
    q[0]=bf(1);
    for(int t=0;t<rows;++t) {
      k[64*t]=bf(tail==10 ? t : t ? -(65536+1024*t) : 0);
      v[64*t+63]=bf(t?tail:10);
    }
    for(int d:{9,11}) {
      z[63]=d;
      const auto h=from_bf16(rows,q.data(),k.data(),v.data());
      const auto a=assess(h,2,take(true,z.data()));
      const auto wanted=(tail==10 || (tail<10)==(d==9))?State::Pass:State::Fail;
      pass+=a.status==State::Pass;
      fail+=a.status==State::Fail;
      missing+=a.status!=wanted;
      std::cout<<"rows="<<rows<<" tail="<<tail<<" z[63]="<<d<<" expected="<<name(wanted)
               <<" actual="<<name(a.status)<<" method="<<a.method<<" p="<<a.precision<<"\n";
    }
  }
  std::cout<<"PASS="<<pass<<" FAIL="<<fail<<" mismatches="<<missing<<"\n";
  return missing?1:0;
}
