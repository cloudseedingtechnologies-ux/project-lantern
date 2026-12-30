#include <immintrin.h>
#include <cstdint>
#include <cstring>
#include <chrono>
#include <algorithm>
#include <cstdio>
#include <vector>
using namespace std;
// Input validated by caller. Only basic length and index checks here.
extern "C" int unpack(const unsigned char*b,int n,uint16_t*out){
 if(n==16384){memcpy(out,b,n);return 0;}
 if(n!=12352||b[1]>20||b[0]>=255)return -1;
 auto top=_mm256_set1_epi16(b[0]),sm=_mm256_set1_epi16(128);
 for(int j=0;j<8192;j+=16){
  auto z=_mm256_cvtepu8_epi16(_mm_loadu_si128((const __m128i*)(b+64+j)));
  auto v=_mm_loadl_epi64((const __m128i*)(b+8256+j/2));
  auto d=_mm256_and_si256(_mm256_cvtepu8_epi16(_mm_unpacklo_epi8(v,_mm_srli_epi16(v,4))),_mm256_set1_epi16(15));
  auto mag=_mm256_slli_epi16(_mm256_sub_epi16(top,d),7);
  auto sign=_mm256_slli_epi16(_mm256_and_si256(z,sm),8);
  _mm256_storeu_si256((__m256i*)(out+j),_mm256_or_si256(sign,_mm256_or_si256(mag,_mm256_andnot_si256(sm,z))));
 }
 for(int i=0;i<b[1];i++){
  auto p=b+2+i*3;int j=p[0]+256*p[1];
  if(j>=8192||p[2]>15)return -2;
  out[j]-=uint16_t(p[2])<<11;
 }
 return 0;
}
extern "C" void bench(const unsigned char* b,const uint16_t*raw,double*stats){
 alignas(64) uint16_t out[8192];
 vector<double> t[2];
 for(int i=0;i<80;i++){
  int mode=(i%4==1||i%4==2);
  auto a=chrono::steady_clock::now();
  for(int j=0;j<256;j++){
   if(mode)unpack(b,12352,out);else memcpy(out,raw,16384);
   asm volatile(""::"r"(out):"memory");
  }
  double us=chrono::duration<double,micro>(chrono::steady_clock::now()-a).count()/256;
  t[mode].push_back(us);
 }
 for(int i=0;i<2;i++){sort(t[i].begin(),t[i].end());stats[i]=t[i][20];}
}
// 7-entry page palette. Each escape consumes one byte in row order.
extern "C" int dictdecode(const unsigned char*b,int n,uint16_t*out){
 if(n<11328)return -1;
 int m=b[7]+b[8]*256;if(m>8192||n<11328+m)return -2;
 int pos=0;
 __m128i table=_mm_loadl_epi64((const __m128i*)b);
 const auto shifts=_mm_setr_epi8(0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3);
 const auto mult=_mm256_setr_epi16(64,16,4,1,64,16,4,1,64,16,4,1,64,16,4,1);
 const auto highmult=_mm_setr_epi8(1,2,4,8,16,32,64,-128,1,2,4,8,16,32,64,-128);
 for(int i=0;i<8192;i+=16){
  unsigned x;memcpy(&x,b+8256+i/4,4);
  auto lows=_mm256_cvtepu8_epi16(_mm_shuffle_epi8(_mm_cvtsi32_si128(x),shifts));
  auto lo=_mm256_and_si256(_mm256_srli_epi16(_mm256_mullo_epi16(lows,mult),6),_mm256_set1_epi16(3));
  int y=b[10304+i/8]+b[10305+i/8]*256;
  auto h=_mm_shuffle_epi8(_mm_cvtsi32_si128(y),_mm_set_epi64x(0x0101010101010101LL,0));
  auto hi=_mm_and_si128(_mm_cmpeq_epi8(_mm_and_si128(h,highmult),highmult),_mm_set1_epi8(4));
  auto codes=_mm_or_si128(hi,_mm_packus_epi16(_mm256_castsi256_si128(lo),_mm256_extracti128_si256(lo,1)));
  int bits=_mm_movemask_epi8(_mm_cmpeq_epi8(codes,_mm_set1_epi8(7)));
  auto ex=_mm256_cvtepu8_epi16(_mm_shuffle_epi8(table,codes));
  auto sm=_mm256_cvtepu8_epi16(_mm_loadu_si128((const __m128i*)(b+64+i)));
  auto base=_mm256_or_si256(_mm256_slli_epi16(_mm256_and_si256(sm,_mm256_set1_epi16(128)),8),_mm256_and_si256(sm,_mm256_set1_epi16(127)));
  _mm256_storeu_si256((__m256i*)(out+i),_mm256_or_si256(base,_mm256_slli_epi16(ex,7)));
  while(bits){
   if(pos>=m)return -3;
   auto &v=out[i+__builtin_ctz(unsigned(bits))];
   v=(v&0x807f)|(b[11328+pos++]<<7);
   bits&=bits-1;
  }
 }
 return pos==m?0:-4;
}
extern "C" double dictbench(const unsigned char*b,int n){
 alignas(64) uint16_t out[8192];vector<double> t;
 for(int i=0;i<21;i++){
  auto a=chrono::steady_clock::now();
  for(int j=0;j<256;j++){dictdecode(b,n,out);asm volatile(""::"r"(out):"memory");}
  t.push_back(chrono::duration<double,micro>(chrono::steady_clock::now()-a).count()/256);
 }
 sort(t.begin(),t.end());return t[10];
}
