// Q44 interval reference for exact real linear readout of binary32 inputs.
// GCC/Clang __int128. No fast math. Compile with -fno-fast-math, IEEE subnormals enabled.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>
#include <stdexcept>
using namespace std;
using I=__int128; using U=unsigned __int128;
struct IV{int64_t l,h;};
static IV fixed(double v){
 if(!(v>=-1024 && v<=1024))throw domain_error("range");
 double x=v*0x1p44;int64_t t=int64_t(x);
 return {t-(x<t),t+(x>t)};
}
static uint64_t root(U s){
 uint64_t l=0,h=uint64_t(1)<<63;
 while(h-l>1){auto m=l+(h-l)/2;if(U(m)*m>=s)h=m;else l=m;}
 return s?h:0;
}
struct Row{I lo,hi;uint64_t r;};
static uint64_t dist(const IV*a,const IV*b,int n){
 U s=0;
 for(int j=0;j<n;j++){
  int64_t x=b?max(a[j].h-b[j].l,b[j].h-a[j].l):max(a[j].h,-a[j].l);
  s+=U(x)*x;
 }
 return root(s);
}
extern "C" int certify(int m,int d,const float*W,const float*h,double b,int*counts){
 try{
 if(m<2||m>100000||d<1||d>8192||!(b>=0)||!W||!h||!counts)return -2;
 auto eps=fixed(b).h;
 vector<IV> w(size_t(m)*d),x(d);
 for(int j=0;j<d;j++)x[j]=fixed(h[j]);
 vector<Row> a(m);int best=0;
 constexpr int B=128;
 vector<I> high((m+B-1)/B);
 vector<uint64_t> rad(high.size());
 for(int i=0;i<m;i++){
  auto r=w.data()+size_t(i)*d;
  I lo=0,hi=0;
  for(int j=0;j<d;j++){
   IV y=r[j]=fixed(W[size_t(i)*d+j]),z=x[j];
   I t=I(y.l)*z.l;
   if(y.h==y.l&&z.h==z.l){lo+=t;hi+=t;continue;}
   I u=I(y.l)*z.h,v=I(y.h)*z.l,f=I(y.h)*z.h;
   lo+=min({t,u,v,f});hi+=max({t,u,v,f});
  }
  a[i]={lo,hi,dist(r,nullptr,d)};
  if(lo>a[best].lo)best=i;
  high[i/B]=i%B?max(high[i/B],hi):hi;
  rad[i/B]=max(rad[i/B],a[i].r);
 }
 counts[0]=counts[1]=0;
 for(int i=0;i<m;){
  if(i%B==0 && a[best].lo-high[i/B]>I(eps)*(a[best].r+rad[i/B])){
   counts[0]++;i+=B;continue;
  }
  if(i!=best){
   I gap=a[best].lo-a[i].hi;
   if(gap<=0)return -1;
   if(gap<=I(eps)*(a[best].r+a[i].r)){
    counts[1]++;
    if(gap<=I(eps)*dist(w.data()+size_t(best)*d,w.data()+size_t(i)*d,d))return -1;
   }
  }
  i++;
 }
 return best;
 }catch(...){return -2;}
}
