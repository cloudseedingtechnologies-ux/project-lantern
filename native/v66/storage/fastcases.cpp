#include "fast66.cpp"
#include <cstdio>
#include <random>
int main(){
 std::array<u16,N> a,d;
 std::array<u8,80000> buf;
 std::mt19937 g(6503);
 for(unsigned r=0;r<96;++r){
  for(unsigned i=0;i<N;++i){
   unsigned s=r<16?r+1:510;
   unsigned x=r==0?0:(r==1?509:(r==2?i%510:g()%s));
   a[i]=u16(((x+(x>=255))<<7)|(g()%128));
  }
  int n=pack3(a.data(),buf.data(),buf.size());
  if(n<1||unpack3(buf.data(),n,d.data())||a!=d)return 1;
  if(unpack3(buf.data(),n-1,d.data())==0)return 2;
  if(unpack3(buf.data(),n+1,d.data())==0)return 3;
 }
 std::puts("96 palette round trips, 96 truncated and 96 overlong frames checked");
}
