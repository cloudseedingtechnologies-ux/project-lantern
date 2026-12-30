#include "exp9.cpp"
#include <cstdio>
#include <random>
int main(){
 std::array<u16,N> a,d;
 std::array<u8,131072> buf;
 std::mt19937 g(6501);
 for(unsigned r=0;r<64;++r){
   for(unsigned i=0;i<N;++i){
     unsigned s=r<9?(1u<<r):510u;
     unsigned x=r==0?0:(r==1?509:(r==2?i%510:g()%s));
     a[i]=u16(((x+(x>=255))<<7)|(g()%128));
   }
   int n=encode9(a.data(),buf.data(),buf.size());
   if(n<1||decode9(buf.data(),n,d.data()))return 1;
   for(unsigned i=0;i<N;++i)if(d[i]!=(a[i]&0xff80))return 2;
   if(decode9(buf.data(),n/2,d.data())==0)return 3;
   if(encode9(a.data(),buf.data(),8)>=0)return 4;
 }
 for(u32 i=0;i<256;++i){
   a[0]=u16((255u<<7)|(i&127)|((i&128)<<8));
   if(encode9(a.data(),buf.data(),buf.size())>=0)return 5;
 }
 std::puts("64 codec round trips, 64 truncated frames, 64 small destinations, 256 non-finite words checked");
}
