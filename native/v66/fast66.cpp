#include "palette3.cpp"
#include <chrono>
extern "C" int decode9(const u8*,unsigned,u16*);
extern "C" int full9(const u8*src,unsigned n,u16*out){
 if(n<28672||decode9(src+28672,n-28672,out))return -1;
 unsigned offset=0;
 for(unsigned i=0;i<N;i+=8){
  uint64_t bits=0;
  for(int j=0;j<7;++j)bits=bits<<8|src[offset++];
  for(int j=7;j>=0;--j){out[i+j]|=u16(bits&127);bits>>=7;}
 }
 return 0;
}
using call_t=int(*)(const u8*,unsigned,u16*);
static int raw64(const u8*p,unsigned n,u16*out){
 if(n!=N*2)return -1;
 std::memcpy(out,p,N*2);return 0;
}
extern "C" double timing66(unsigned mode,const u8*src,unsigned n,u16*out,int reps){
 if(mode>=3||reps<=0)return -1;
 call_t table[]={raw64,unpack3,full9};
 auto fn=table[mode];
 auto tick=std::chrono::steady_clock::now();
 for(int i=0;i<reps;++i){
  if(fn(src,n,out))return -1;
  asm volatile("" : : "g"(out) : "memory");
 }
 auto tock=std::chrono::steady_clock::now();
 return std::chrono::duration<double,std::micro>(tock-tick).count()/reps;
}
