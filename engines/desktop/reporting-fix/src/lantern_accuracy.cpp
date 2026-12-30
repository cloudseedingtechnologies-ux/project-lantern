// Exact host referee. No CUDA, libm exponentials, reference table, or output epsilon.
#include "lantern_report.hpp"
#include <gmpxx.h>
#include <algorithm>
#include <climits>
#include <cstring>
#include <limits>
#include <map>
#include <stdexcept>
#include <type_traits>
#include <utility>

namespace lantern_report {
namespace {
using I = mpz_class;
using Vec = std::array<I, width>;
constexpr unsigned z_scale = 1074;
static_assert(CHAR_BIT == 8 && sizeof(unsigned long) >= 8, "64-bit Linux host required");
static_assert(std::numeric_limits<double>::is_iec559 && sizeof(double)==8, "binary64 required");
static_assert(std::numeric_limits<float>::is_iec559 && sizeof(float)==4, "binary32 required");

struct Bad { const char* why; };
std::uint64_t bits(double x) {
  std::uint64_t w;
  std::memcpy(&w,&x,sizeof(w));
  return w;
}
// Integers in units 2^-1074 for binary64, 2^-133 for BF16. Validate every word,
// including keys in coordinates where the query is zero.
I decode(double x) {
  const auto w = bits(x);
  const unsigned e = (w>>52) & 2047;
  if (e==2047) throw Bad{"nonfinite"};
  const unsigned long mant = (w & ((1UL<<52)-1)) | (e ? (1UL<<52) : 0UL);
  if (!mant) return 0;
  I a=mant;
  if (e>1) a <<= (e-1);
  if (w>>63) a = -a;
  return a;
}
I decode(std::uint16_t w) {
  const unsigned e=(w>>7)&255;
  if (e==255) throw Bad{"nonfinite"};
  const unsigned mant=(w&127) | (e ? 128 : 0);
  if (!mant) return 0;
  I a=mant;
  if (e>1) a <<= (e-1);
  if (w>>15) a=-a;
  return a;
}
bool fits(const I& a, int fmt) {
  if (fmt==0 || a==0) return true;
  const unsigned p = fmt==1 ? 24 : 8;
  const unsigned minshift=z_scale-(fmt==1 ? 149 : 133);
  const auto n=mpz_sizeinbase(a.get_mpz_t(),2);
  if (n>z_scale+128) return false;
  const auto shift=std::max<std::size_t>(minshift,n>p ? n-p : 0);
  return mpz_divisible_2exp_p(a.get_mpz_t(),shift)!=0;
}

struct Group { std::size_t count=0; Vec truth{}, difference{}; };
using Groups=std::map<I, Group, std::greater<I>>;
template<typename W>
Groups collect(const Head& h, const Vec& z) {
  const auto* q=static_cast<const W*>(h.query);
  const auto* k=static_cast<const W*>(h.keys);
  const auto* v=static_cast<const W*>(h.values);
  Vec query;
  for (std::size_t i=0;i<width;++i) query[i]=decode(q[i]);
  Groups groups;
  for (int t=0;t<h.tokens;++t) {
    I dot=0;
    for (std::size_t i=0;i<width;++i) {
      I key=decode(*k++);
      if (key!=0 && query[i]!=0)
        mpz_addmul(dot.get_mpz_t(),query[i].get_mpz_t(),key.get_mpz_t());
    }
    auto& g=groups[dot];
    ++g.count;
    for (auto& s:g.truth) {
      I u=decode(*v++);
      if (u!=0) s+=u;
    }
  }
  for (auto& entry:groups) {
    auto& g=entry.second;
    for (std::size_t j=0;j<width;++j) {
      if constexpr (std::is_same_v<W,std::uint16_t>) g.truth[j]<<=z_scale-133;
      g.difference[j]=g.count*z[j]-g.truth[j];
    }
  }
  return groups;
}

struct Interval { I lo, hi; };
I divceil(const I& a,const I& b) {
  I q;
  mpz_cdiv_q(q.get_mpz_t(),a.get_mpz_t(),b.get_mpz_t());
  return q;
}
I upshift(const I& a,unsigned count) {
  I q;
  mpz_cdiv_q_2exp(q.get_mpz_t(),a.get_mpz_t(),count);
  return q;
}
// Enclose 2^p exp(-gap/2^d). A common maximum is subtracted exactly.
Interval exponential(const I& gap,unsigned d,unsigned p) {
  const I scale=I(1)<<p;
  if (gap==0) return {scale,scale};
  if (gap<0) throw std::logic_error("negative gap");
  if (gap>=(I(p)<<d)) return {0,1}; // e>2, hence exp(-p)<2^-p.
  const auto n=mpz_sizeinbase(gap.get_mpz_t(),2);
  const unsigned k=n+3>d ? static_cast<unsigned>(n+3-d) : 0;
  const unsigned w=p+k+16;
  const I unit=I(1)<<w;
  Interval x;
  if (w>=d+k) {
    x.lo=gap<<(w-d-k);
    x.hi=x.lo;
  } else {
    x.lo=gap>>(d+k-w);
    x.hi=upshift(gap,d+k-w);
  }
  if (x.lo<0 || x.hi*8>unit) throw std::logic_error("reduced argument");
  // Terms decrease on [0,1/8]. The exact odd sum bounds below and the preceding
  // even sum above. The integer intervals propagate every discarded fractional bit.
  Interval term{unit,unit}, acc{unit,unit};
  bool done=false;
  for (unsigned j=1;j<=w+4;++j) {
    const I divisor=I(j)<<w;
    term.lo=(term.lo*x.lo)/divisor;
    term.hi=divceil(term.hi*x.hi,divisor);
    if (j&1) {
      acc.lo-=term.hi;
      if (term.hi<=1) {done=true;break;}
      acc.hi-=term.lo;
    } else {
      acc.lo+=term.lo; acc.hi+=term.hi;
    }
  }
  if (!done || acc.lo<0 || acc.hi<acc.lo) throw std::logic_error("series enclosure");
  acc.hi=std::min(acc.hi,unit);
  for (unsigned i=0;i<k;++i) {
    acc.lo=(acc.lo*acc.lo)>>w;
    acc.hi=upshift(acc.hi*acc.hi,w);
  }
  acc.lo>>=(w-p);
  acc.hi=upshift(acc.hi,w-p);
  if (acc.hi<acc.lo || acc.hi>scale) throw std::logic_error("exp enclosure");
  return acc;
}

void add(Interval& acc,const I& value,const Interval& weight) {
  if (value==0) return;
  const bool pos=value>0;
  mpz_addmul(acc.lo.get_mpz_t(),value.get_mpz_t(),(pos?weight.lo:weight.hi).get_mpz_t());
  mpz_addmul(acc.hi.get_mpz_t(),value.get_mpz_t(),(pos?weight.hi:weight.lo).get_mpz_t());
}
using Box=std::array<Interval,width>;
Interval norm_squared(const Box& box) {
  Interval sum{};
  for (const auto& x:box) {
    if (x.lo>x.hi) throw std::logic_error("interval order");
    const I a=x.lo*x.lo,b=x.hi*x.hi;
    sum.hi+=std::max(a,b);
    if (x.lo>0 || x.hi<0) sum.lo+=std::min(a,b);
  }
  return sum;
}
// This conservative decimal display is never used to make a classification.
std::string relative_upper(const Interval& error,const Interval& target) {
  if (target.lo<=0) return {};
  const I d("1000000000000000000");
  const I squared=divceil(error.hi*d*d,target.lo);
  I ceil_root;
  mpz_sqrt(ceil_root.get_mpz_t(),squared.get_mpz_t());
  if (ceil_root*ceil_root<squared) ++ceil_root;
  std::string s=ceil_root.get_str();
  if (s.size()<19) s.insert(0,19-s.size(),'0');
  s.insert(s.size()-18,1,'.');
  return s;
}
bool zero(const Vec& x) {
  return std::all_of(x.begin(),x.end(),[](const I& a){return a==0;});
}
using Polynomial=std::map<I,I,std::greater<I>>;
I product(const Group& a,const Group& b) {
  I value=0;
  for (std::size_t j=0;j<width;++j)
    value+=100*a.difference[j]*b.difference[j]-a.truth[j]*b.truth[j];
  return value;
}
// A target is a convex combination of the equal-score group means. For fixed
// z, F(y)=100||z-y||^2-||y||^2 has Hessian 198 I. If every group is acceptable,
// so is the mixture. A rejected group alone says nothing about the mixture.
bool all_means_pass(const Groups& groups) {
  for (const auto& entry:groups) {
    if (product(entry.second,entry.second)>0) return false;
  }
  return true;
}
Polynomial expand(const Groups& groups) {
  Polynomial terms;
  for (auto i=groups.begin();i!=groups.end();++i) {
    for (auto j=groups.begin();; ++j) {
      terms[i->first+j->first]+=(i==j ? 1 : 2)*product(i->second,j->second);
      if (i==j) break;
    }
  }
  for (auto i=terms.begin();i!=terms.end();) {
    if (i->second==0) i=terms.erase(i); else ++i;
  }
  return terms;
}
// When the peak lies exactly on the decision surface, divide F by the positive
// weight of the second group, r=exp(s1-s0). The resulting linear term can decide
// either direction even when r itself is smaller than the interval resolution.
// Return an enclosure at scale 2^(3p) of 2 cross(peak,tail) + r F(tail),
// with the tail expressed relative to its own maximum.
Interval scaled_tail(const Groups& groups,unsigned d,unsigned p) {
  const auto& peak=*groups.begin();
  auto it=groups.begin();++it;
  const auto& s1=it->first;
  const Interval r=exponential(peak.first-s1,d,p);
  Box n{},e{};
  Interval cross{};
  for (;it!=groups.end();++it) {
    const auto w=exponential(s1-it->first,d,p);
    const auto& g=it->second;
    add(cross,product(peak.second,g),w);
    for (std::size_t j=0;j<width;++j) {
      add(n[j],g.truth[j],w);add(e[j],g.difference[j],w);
    }
  }
  const auto y=norm_squared(n),a=norm_squared(e);
  const I lo=100*a.lo-y.hi,hi=100*a.hi-y.lo;
  return {(cross.lo<<(2*p+1))+lo*(lo<0?r.hi:r.lo),
          (cross.hi<<(2*p+1))+hi*(hi<0?r.lo:r.hi)};
}
// Equality certificate for larger heads with a compact score lattice.
// Express the grouped vectors as integer polynomials in exp(-step / 2^d).
// Strip a common power of two, then choose a base B larger than the absolute
// value of any coefficient of F. If F(B)=0, reduction modulo B, starting with
// the constant term and dividing by B after each zero, proves F identically
// zero. No sign inference is made from a nonzero evaluation. Limit packed
// integers to 2^19 bits per coordinate and bound the number of shifts.
bool lattice_equality(const Groups& groups) {
  if (groups.size()<2 || groups.size()>4096) return false;
  const I& peak=groups.begin()->first;
  I step=0,magnitude=0;
  mp_bitcnt_t shift=std::numeric_limits<mp_bitcnt_t>::max();
  for (const auto& [s,g]:groups) {
    const I gap=peak-s;
    mpz_gcd(step.get_mpz_t(),step.get_mpz_t(),gap.get_mpz_t());
    for (const Vec* v:{&g.truth,&g.difference}) for (const I& a:*v) {
      if (a==0) continue;
      magnitude+=abs(a);
      shift=std::min(shift,mpz_scan1(a.get_mpz_t(),0));
    }
  }
  if (step<=0 || magnitude==0) return false;
  magnitude>>=shift;
  const I limit=100*magnitude*magnitude;
  const std::size_t bits=mpz_sizeinbase(limit.get_mpz_t(),2);
  const I degree=(peak-groups.rbegin()->first)/step;
  if ((degree+1)*bits>(1UL<<19)) return false;
  Group packed;
  for (const auto& [s,g]:groups) {
    const I index=(peak-s)/step;
    const auto offset=bits*index.get_ui();
    for (std::size_t j=0;j<width;++j) {
      if (g.truth[j]!=0) packed.truth[j]+=(g.truth[j]>>shift)<<offset;
      if (g.difference[j]!=0) packed.difference[j]+=(g.difference[j]>>shift)<<offset;
    }
  }
  return product(packed,packed)==0;
}
Vote classify(const Groups& groups,unsigned score_bits,const Vec& z) {
  const bool target_zero=std::all_of(groups.begin(),groups.end(),
    [](const auto& g){return zero(g.second.truth);});
  // Distinct finite dyadic scores give distinct powers of exp(1/2^score_bits).
  // That base is transcendental because its integer power equals e. Therefore
  // a grouped numerator is exactly zero iff every coefficient is zero.
  if (target_zero) return {zero(z)?State::Pass:State::Fail,"exact-zero-target",0,{},true};
  if (zero(z)) return {State::Fail,"zero-for-nonzero",0,"1.000000000000000000",false};
  Polynomial terms;
  bool expanded=false,boundary_peak=false;
  for (unsigned p:{80U,192U,384U,768U,1152U,2304U,4608U}) {
    Box n{},e{};
    const I& peak=groups.begin()->first;
    for (const auto& [s,g]:groups) {
      const auto w=exponential(peak-s,score_bits,p);
      for (std::size_t j=0;j<width;++j) {
        add(n[j],g.truth[j],w);
        add(e[j],g.difference[j],w);
      }
    }
    const auto y=norm_squared(n),a=norm_squared(e);
    if (100*a.hi<=y.lo) return {State::Pass,"interval",p,relative_upper(a,y),false};
    if (100*a.lo>y.hi) return {State::Fail,"interval",p,relative_upper(a,y),false};
    if (p==80 && all_means_pass(groups))
      return {State::Pass,"group-convexity",p,"0.100000000000000000",false};
    if (p==80 && groups.size()>1) {
      const auto& first=groups.begin()->second;
      boundary_peak=product(first,first)==0;
    }
    if (boundary_peak) {
      const auto q=scaled_tail(groups,score_bits,p);
      if (q.hi<=0) return {State::Pass,"scaled-tail",p,"0.100000000000000000",false};
      if (q.lo>0) return {State::Fail,"scaled-tail",p,relative_upper(a,y),false};
      if (p==80 && groups.size()>132 && lattice_equality(groups))
        return {State::Pass,"lattice-equality",p,"0.100000000000000000",false};
    }
    // Opposite endpoints may overlap at equality. Collect equal exponents before
    // retrying. Limit this quadratic operation to small distinct-score counts.
    if (groups.size()<=132) {
      if (!expanded) {terms=expand(groups);expanded=true;}
      if (terms.empty()) return {State::Pass,"exact-boundary",p,"0.100000000000000000",false};
      Interval q{};
      for (const auto& [s,c]:terms) add(q,c,exponential(terms.begin()->first-s,score_bits,p));
      if (q.hi<=0) {
        const std::string upper="0.100000000000000000";
        return {State::Pass,"factored-boundary",p,upper,false};
      }
      if (q.lo>0) return {State::Fail,"factored-boundary",p,relative_upper(a,y),false};
    }
  }
  return {State::Hold,"insufficient-enclosure",4608,{},false};
}
} // namespace

Head from_bf16(int t,const std::uint16_t* q,const std::uint16_t* k,const std::uint16_t* v) {
  return {t,true,q,k,v};
}
Head from_fp64(int t,const double* q,const double* k,const double* v) {
  return {t,false,q,k,v};
}
Answer take(bool delivered,const double* z) {
  Answer a; a.delivered=delivered;
  if (delivered) {
    if (!z) throw std::invalid_argument("missing delivered words");
    std::memcpy(a.words.data(),z,sizeof(double)*width);
  }
  return a;
}
Answer take(bool delivered,const float* z) {
  Answer a; a.delivered=delivered;a.from_float=true;
  if (delivered) {
    if (!z) throw std::invalid_argument("missing delivered words");
    // Bit conversion also preserves FP32 subnormals if the caller has enabled DAZ.
    for (std::size_t i=0;i<width;++i) {
      std::uint32_t b;
      std::memcpy(&b,z+i,sizeof(b));
      const unsigned e=(b>>23)&255;
      std::uint64_t m=b&0x7fffff;
      std::uint64_t w=std::uint64_t(b>>31)<<63;
      if (e==255) w|=(2047UL<<52)|(m<<29);
      else if (e) w|=(std::uint64_t(e+896)<<52)|(m<<29);
      else if (m) {
        unsigned shift=0;
        while (!(m&(1UL<<23))) {m<<=1;++shift;}
        w|=(std::uint64_t(897-shift)<<52)|((m&0x7fffff)<<29);
      }
      std::memcpy(&a.words[i],&w,sizeof(w));
    }
  }
  return a;
}
const char* name(State s) {
  switch(s) {
    case State::Pass:return "PASS";
    case State::Fail:return "FAIL";
    case State::Invalid:return "INVALID";
    case State::Refusal:return "REFUSAL";
    case State::Hold:return "HOLD";
  }
  throw std::logic_error("unknown result");
}
Vote assess(const Head& h,int format,const Answer& a) {
  if (h.tokens<=0 || !h.query || !h.keys || !h.values || format<0 || format>2)
    return {State::Invalid,"bad-head-or-format",0,{},false};
  if (!a.delivered) return {State::Refusal,"no-delivery",0,{},false};
  try {
    Vec z;
    for (std::size_t j=0;j<width;++j) {
      z[j]=decode(a.words[j]);
      if (!fits(z[j],format)) throw Bad{"format-mismatch"};
    }
    if (h.bf16) return classify(collect<std::uint16_t>(h,z),266,z);
    return classify(collect<double>(h,z),2148,z);
  } catch (const Bad& b) {
    return {State::Invalid,b.why,0,{},false};
  }
}
} // namespace lantern_report
