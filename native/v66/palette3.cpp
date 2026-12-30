// Little-endian AVX2. Codes 0..6 select the seven most common high bytes.
// Code 7 consumes one high-byte literal in the order of occurrence.
#include <immintrin.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
using u8=uint8_t; using u16=uint16_t; using I=__m256i;
constexpr unsigned N=32768,base=N+12288+7;
extern "C" int pack3(const u16* x,u8* z,unsigned max){
 if(max<base+N)return -1;
 std::array<unsigned,256> count{},order{};
 std::array<u8,256> codes{};codes.fill(7);
 for(unsigned i=0;i<256;++i)order[i]=i;
 for(unsigned i=0;i<N;++i){
  if((x[i]&0x7f80)==0x7f80)return -1;
  ++count[x[i]>>8];
 }
 std::partial_sort(order.begin(),order.begin()+7,order.end(),[&](unsigned a,unsigned b){return count[a]!=count[b]?count[a]>count[b]:a<b;});
 for(int i=0;i<7;++i){z[N+12288+i]=u8(order[i]);codes[order[i]]=u8(i);}
 unsigned end=base;
 for(unsigned p=0;p<N;p+=256){
  uint32_t word[32]={};
  for(int j=0;j<8;++j)for(int i=0;i<32;++i){
   unsigned pos=p+32*j+i;
   z[pos]=u8(x[pos]);
   u8 h=u8(x[pos]>>8),c=codes[h];
   if(c==7)z[end++]=h;
   word[i]|=uint32_t(c)<<(3*j);
  }
  for(int j=0;j<3;++j)for(int i=0;i<32;++i)z[N+p/256*96+32*j+i]=u8(word[i]>>(8*j));
 }
 return int(end);
}
static inline I load(const u8*p){return _mm256_loadu_si256((const I*)p);}
static inline I tail(const u8*p){
 std::array<u8,16>a{};std::memcpy(a.data(),p,7);
 return _mm256_broadcastsi128_si256(_mm_loadu_si128((const __m128i*)a.data()));
}
extern "C" int unpack3(const u8* z,unsigned n,u16* out){
 if(n<base||n>base+N)return -1;
 unsigned j=base;
 const I tab=tail(z+base-7),mask=_mm256_set1_epi8(7);
 for(unsigned p=0;p<N;p+=256){
  const u8*head=z+N+p/256*96;
  I a=load(head),b=load(head+32),c=load(head+64);
  I indices[]={a,_mm256_srli_epi16(a,3),_mm256_or_si256(_mm256_and_si256(_mm256_srli_epi16(a,6),_mm256_set1_epi8(3)),_mm256_slli_epi16(_mm256_and_si256(b,_mm256_set1_epi8(1)),2)),
    _mm256_srli_epi16(b,1),_mm256_srli_epi16(b,4),
    _mm256_or_si256(_mm256_and_si256(_mm256_srli_epi16(b,7),_mm256_set1_epi8(1)),_mm256_slli_epi16(_mm256_and_si256(c,_mm256_set1_epi8(3)),1)),
    _mm256_srli_epi16(c,2),_mm256_srli_epi16(c,5)};
  for(unsigned i=0;i<8;++i){
   unsigned at=p+i*32;
   I idx=_mm256_and_si256(indices[i],mask);
   I hi=_mm256_shuffle_epi8(tab,idx),lo=load(z+at);
   I a1=_mm256_unpacklo_epi8(lo,hi),b1=_mm256_unpackhi_epi8(lo,hi);
   _mm256_storeu_si256((I*)(out+at),_mm256_permute2x128_si256(a1,b1,0x20));
   _mm256_storeu_si256((I*)(out+at+16),_mm256_permute2x128_si256(a1,b1,0x31));
   unsigned m=unsigned(_mm256_movemask_epi8(_mm256_cmpeq_epi8(idx,mask)));
   while(m){
    if(j>=n)return -1;
    unsigned pos=at+__builtin_ctz(m);
    out[pos]|=u16(z[j++])<<8;
    m&=m-1;
   }
  }
 }
 return j==n?0:-1;
}
