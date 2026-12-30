// Independent checks for the newly authored host-only arithmetic. Directly include
// the implementation for access to its private format and exponential routines.
#include "lantern_accuracy.cpp"
#include <cmath>
#include <iostream>
#include <cstdint>
#include <array>
#include <limits>
#include <cstring>
#include <stdexcept>
#include <vector>
#include <random>

namespace lr=lantern_report;
using Z=mpz_class;
using Q=mpq_class;

void expect(bool value,const std::string& name) {
  if(!value) throw std::runtime_error(name);
}
template<class T,class U> T bit_cast(U u) {
  static_assert(sizeof(T)==sizeof(U));
  T t;std::memcpy(&t,&u,sizeof(T));return t;
}

void check_formats() {
  unsigned valid=0,rejected=0;
  for(unsigned w=0;w<=65535;++w) {
    const double v=bit_cast<float>(w<<16);
    try {
      const auto d=lr::decode(static_cast<std::uint16_t>(w));
      expect(std::isfinite(v),"nonfinite accepted");
      expect(d==Z(std::ldexp(v,133)),"BF16 decode");
      const auto wide=lr::decode(v);
      expect(lr::fits(wide,2) && lr::fits(wide,1),"format not recognized");
      expect((d<<941)==wide,"widen decode");
      ++valid;
    } catch(const lr::Bad&) {
      expect(!std::isfinite(v),"finite BF16 rejected");++rejected;
    }
  }
  std::cout<<"BF16 decode "<<valid<<" finite, "<<rejected<<" nonfinite\n";
  std::array<float,64> raw{};
  std::size_t widened=0;
  auto batch=[&](){
    auto a=lr::take(true,raw.data());
    for(unsigned i=0;i<64;++i){
      std::uint64_t ideal=bit_cast<std::uint64_t>(static_cast<double>(raw[i]));
      expect(bit_cast<std::uint64_t>(a.words[i])==ideal,"FP32 widening mismatch");
      ++widened;
    }
  };
  for(unsigned sign:{0U,1U}) for(unsigned i=0;i<(1U<<23);i+=64) {
    for(unsigned j=0;j<64;++j) raw[j]=bit_cast<float>((sign<<31)|(i+j));
    batch();
  }
  for(unsigned sign:{0U,1U}) for(unsigned e=1;e<255;++e){
    for(unsigned j=0;j<64;++j) raw[j]=bit_cast<float>((sign<<31)|(e<<23)|((j*0x7fffffU)/63));
    batch();
  }
  std::cout<<"FP32 widened "<<widened<<" finite values including both signs of all subnormals and zero\n";
  std::mt19937_64 rng(0xc07a5eUL);
  unsigned trial=0;
  auto inspect=[&](double x) {
    if(!std::isfinite(x) || std::abs(x)>std::numeric_limits<float>::max()) return;
    const auto exact=lr::decode(x);
    const float narrowed=x;
    const bool fp_ok=static_cast<double>(narrowed)==x;
    const bool bf_ok=fp_ok && ((bit_cast<unsigned>(narrowed)&65535)==0);
    expect(lr::fits(exact,1)==fp_ok,"FP32 representability");
    expect(lr::fits(exact,2)==bf_ok,"BF16 representability");
    ++trial;
  };
  for(unsigned i=0;i<250000;++i){
    double x=bit_cast<float>(std::uint32_t(rng()));
    inspect(x);inspect(std::nextafter(x,1.0));
    inspect(bit_cast<double>(rng()));
  }
  std::cout<<"Requested precision "<<trial<<" finite cases, mt19937_64 seed 0xc07a5e\n";
}

// An exact positive series for exp(g/2^(d+r)) with a geometric remainder.
// Only one reciprocal rounding step precedes r interval squarings.
Z floor_pos(const Q& x) {
  return x.get_num()/x.get_den();
}
Z ceil_pos(const Q& x) {
  return (x.get_num()+x.get_den()-1)/x.get_den();
}
std::pair<Z,Z> bound(const Z& g,unsigned d,unsigned p) {
  if(!g) return {Z(1)<<p,Z(1)<<p};
  unsigned r=0;
  while(4*g>(Z(1)<<(d+r))) ++r;
  Q x(g,Z(1)<<(d+r));x.canonicalize();
  const unsigned w=p+64+r;
  const Z W=Z(1)<<w;
  Q term(1),sum(1);
  for(unsigned i=1;;++i){
    term*=x;term/=i;
    if(term*W<1) break;
    sum+=term;
  }
  // x<=1/4 means total omitted terms are < (4/3)*term.
  Z lo=floor_pos(W/(sum+2*term));
  Z hi=ceil_pos(W/sum);
  for(unsigned j=0;j<r;++j){
    lo=(lo*lo)>>w;
    hi=(hi*hi+W-1)>>w;
  }
  return {lo,hi};
}

void check_exp() {
  unsigned tests=0;
  std::mt19937_64 rng(0xc07a5eUL);
  for(unsigned d:{266U,2148U}) for(unsigned p:{80U,192U,384U,768U,1152U,2304U,4608U}){
    Z D=Z(1)<<d;
    std::vector<Z> gaps={0,1,2,(D>>3)-1,D>>3,(D>>3)+1,D,D*2,D*3,D*(p-1),D*p,D*(p+1)};
    for(unsigned j=0;j<((p>1152)?3U:18U);++j) {
      Z fraction=Z(rng())<<(d-64);
      gaps.push_back(D*(rng()%p)+fraction);
      gaps.push_back(fraction>>(rng()%(d-64)));
    }
    for(const auto& gap:gaps) {
      const auto got=lr::exponential(gap,d,p);
      if(gap==0) {
        expect(got.lo==(Z(1)<<p) && got.lo==got.hi,"exp(0)");
      } else {
        const auto [lower,upper]=bound(gap,d,p);
        unsigned r=0;while(4*gap>(Z(1)<<(d+r)))++r;
        expect((got.lo<<(64+r))<=lower && lower<=upper && upper<=(got.hi<<(64+r)),"exp containment");
      }
      ++tests;
    }
  }
  std::cout<<"Exact positive Taylor enclosure contained in host bounds on "<<tests<<" gaps; d ∈ {266,2148}, p ∈ {80,192,384,768,1152,2304,4608}\n";
}

int main() {
  check_formats();
  check_exp();
}
