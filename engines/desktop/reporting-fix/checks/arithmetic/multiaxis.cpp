// Independent weighted target bounds on signed 64-coordinate synthetic heads.
// Compile with the new arithmetic source. No report labels or candidate data.
#include "lantern_report.hpp"
#include <gmpxx.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <vector>

namespace lr=lantern_report;
using I=mpz_class;
using Q=mpq_class;
using A=std::array<double,64>;
struct Interval {Q lo,hi;};

static std::pair<I,I> weight(unsigned s) {
  // Positive Taylor series on [0,8], exact coefficients throughout. The tail
  // starting with term i is under twice term i when i>16. Invert to get exp(-s/2).
  Q x(s,2);x.canonicalize();
  Q term=1,sum=1;
  const I scale=I(1)<<256;
  for(unsigned j=1;;++j){
    term*=x;term/=j;
    if(j>16 && term*scale<1) break;
    sum+=term;
  }
  const Q l=scale/(sum+2*term);
  const Q u=scale/sum;
  return {l.get_num()/l.get_den(),(u.get_num()+u.get_den()-1)/u.get_den()};
}

static Interval square(const Interval& a) {
  const Q l=a.lo*a.lo,u=a.hi*a.hi;
  return {a.lo<=0 && a.hi>=0?Q(0):std::min(l,u),std::max(l,u)};
}

static Q parse_bound(std::string x){
  auto n=x.find('.');
  if(n==std::string::npos || x.size()!=n+19) throw std::logic_error("bad bound");
  x.erase(n,1);
  Q q(I(x,10),I("1000000000000000000"));q.canonicalize();return q;
}

int main() {
  constexpr std::uint64_t seed=0x129ef743UL;
  std::mt19937_64 rnd(seed);
  std::array<std::pair<I,I>,17> weights;
  for(unsigned j=0;j<weights.size();++j) weights[j]=weight(j);
  unsigned pass=0,fail=0,n=0;
  const int powers[]={-1040,-540,-240,0,100,800};
  for(unsigned head=0;head<120;++head) {
    const int power=powers[head%6];
    const Q scale=std::ldexp(1.,power);
    const int rows=5+int(rnd()%17);
    A q{};
    q[head%64]=0.5;
    std::vector<double> k(64*rows),v(64*rows);
    std::array<I,64> nlo{},nhi{};
    I dlo=0,dhi=0;
    for(int t=0;t<rows;++t) {
      const unsigned exponent=rnd()%weights.size();
      const auto& w=weights[exponent];
      k[t*64+head%64]=-double(exponent);
      dlo+=w.first;dhi+=w.second;
      for(int j=0;j<64;++j) {
        const int a=int(rnd()%241)-120;
        v[t*64+j]=std::ldexp(double(a),power);
        nlo[j]+=a*(a<0?w.second:w.first);
        nhi[j]+=a*(a<0?w.first:w.second);
      }
    }
    std::array<Interval,64> target;
    Interval y2{};
    for(int j=0;j<64;++j) {
      target[j]={Q(nlo[j],nlo[j]<0?dlo:dhi),Q(nhi[j],nhi[j]<0?dhi:dlo)};
      target[j].lo.canonicalize();target[j].hi.canonicalize();
      const auto ss=square(target[j]);
      y2.lo+=ss.lo;y2.hi+=ss.hi;
    }
    if(y2.lo<=0) throw std::logic_error("unexpected zero");
    const auto h=lr::from_fp64(rows,q.data(),k.data(),v.data());
    for(int edge:{9,11}) for(int side:{-1,1}) {
      A z{};
      Interval err{};
      for(int j=0;j<64;++j) {
        const Q proposed=(target[j].lo+target[j].hi)*edge/20;
        double dz=std::ldexp(proposed.get_d(),power);
        const double to=side<0 ? 0. : std::copysign(std::numeric_limits<double>::infinity(),dz);
        for(int k=0;k<3;++k) dz=std::nextafter(dz,to);
        z[j]=dz;
        const Q normalized=Q(dz)/scale;
        auto ss=square({normalized-target[j].hi,normalized-target[j].lo});
        err.lo+=ss.lo;err.hi+=ss.hi;
      }
      const bool good=100*err.hi<=y2.lo;
      const bool bad=100*err.lo>y2.hi;
      if(good==bad) throw std::logic_error("reference unresolved");
      const auto vote=lr::assess(h,0,lr::take(true,z.data()));
      if(vote.status!=(good?lr::State::Pass:lr::State::Fail))
        throw std::logic_error("numerical vote disagreement");
      const auto upper=parse_bound(vote.upper);
      if(upper*upper*y2.lo<err.hi) throw std::logic_error("upper display not independently supported");
      ++n;pass+=good;fail+=bad;
    }
  }
  std::cout<<"mt19937_64 seed 0x129ef743. 120 dense signed heads, "<<n<<" threshold votes: "
           <<pass<<" PASS, "<<fail<<" FAIL. All upper displays independently bounded.\n";
}
