// Test the arithmetic branch directly. Pythagorean polynomials with signed
// coefficients test the packed evaluation independently of any score labels.
#include "lantern_accuracy.cpp"
#include <array>
#include <iostream>
#include <map>
#include <vector>

namespace lr=lantern_report;
using I=mpz_class;
using Poly=std::vector<int>;
Poly mul(const Poly& a,const Poly& b) {
  Poly c(a.size()+b.size()-1);
  for (size_t i=0;i<a.size();++i)
    for (size_t j=0;j<b.size();++j)
      c[i+j]+=a[i]*b[j];
  return c;
}
// Direct convolution from unscaled signed coefficients in the three occupied
// coordinates. No common-factor stripping, lattice reduction or Kronecker base.
bool direct(const lr::Groups& g) {
  std::map<I,I> q;
  for (const auto& i:g) for (const auto& j:g) {
    const auto& a=i.second;const auto& b=j.second;
    q[i.first+j.first]+=100*(a.difference[1]*b.difference[1]+a.difference[63]*b.difference[63])-a.truth[7]*b.truth[7];
  }
  for(const auto& x:q) if(x.second!=0) return false;
  return true;
}
int main() {
  int yes=0,no=0;
  for(unsigned length:{135U,172U}) for(unsigned scale:{0U,1074U,1999U}) {
    const Poly a={-1,4,0,1},b={3,1,2,-1};
    Poly c(length);
    for(unsigned i=0;i<length;++i) c[i]=int((i*101U+2U)%17U)-8;
    const auto ac=mul(mul(a,a),c),bc=mul(mul(b,b),c),cross=mul(mul(a,b),c);
    const I start=-(I(1)<<308);
    const I step=(I(3)<<284)+73;
    lr::Groups g;
    for(size_t i=0;i<ac.size();++i) {
      auto& p=g[start-i*step];
      p.truth[7]=I(10*(ac[i]+bc[i]))<<scale;
      p.difference[1]=I(ac[i]-bc[i])<<scale;
      p.difference[63]=I(2*cross[i])<<scale;
    }
    for(int mode:{0,1,2,3}) {
      auto h=g;
      if(mode==1) h.begin()->second.truth[7]+=I(1)<<scale;
      if(mode==2) h.rbegin()->second.difference[1]-=I(1)<<scale;
      if(mode==3) h[start-37*step].difference[63]+=I(1)<<scale;
      const bool slow=direct(h),packed=lr::lattice_equality(h);
      if(slow!=packed || slow!=(mode==0)) throw std::logic_error("disagreement");
      yes+=slow;no+=!slow;
    }
    auto sparse=g;
    sparse[start-1]=lr::Group{};
    if(lr::lattice_equality(sparse)) throw std::logic_error("width cap");
  }
  std::cout<<"Signed exact polynomial comparisons "<<yes<<" identities, "<<no<<" nonidentities, 6 width cap declines, zero mismatches.\n";
}
