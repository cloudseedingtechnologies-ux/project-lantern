#include <immintrin.h>
#include <cstdint>
#include <cstring>
#include <algorithm>
#include <cmath>
#include <vector>
#include <chrono>
using namespace std;
using byte_t=unsigned char;
using F=__m256;
using I=__m256i;
// 64 byte directory record external to 3 or 4 aligned blocks.
struct Entry {byte_t high[16], count,kind,patch[42]; uint32_t crc;};
static_assert(sizeof(Entry)==64);
static uint32_t sum(const Entry&h,const byte_t*p,int n){
 uint64_t c=~0u;
 for(int i=0;i<60;i+=4){uint32_t x;memcpy(&x,(const byte_t*)&h+i,4);c=_mm_crc32_u32(c,x);}
 for(int i=0;i<n;i+=8){uint64_t x;memcpy(&x,p+i,8);c=_mm_crc32_u64(c,x);}
 return ~uint32_t(c);
}
static constexpr int slot(int j){return (j&32)|((j&4)<<2)|((j&24)>>1)|(j&3);}
extern "C" int encode(const uint16_t*x,Entry*out,byte_t*p,int force){
 Entry h{};int cnt[256]={};byte_t ranks[256],v[256];
 for(int i=0;i<8192;++i){if((x[i]&32640)==32640)return -1; ++cnt[x[i]>>8];}
 for(int i=0;i<256;i++)v[i]=i;
 partial_sort(v,v+16,v+256,[&](int a,int b){return cnt[a]!=cnt[b]?cnt[a]>cnt[b]:a<b;});
 int n=8192;
 for(int i=0;i<256;i++){ranks[v[i]]=i;if(i<16)n-=cnt[v[i]];}
 if(force||n>14){h.kind=0;memcpy(p,x,16384);n=16384;}
 else{
  h.kind=1;memcpy(h.high,v,16);
  for(int i=0;i<8192;i++){
   int s=(i&~63)+slot(i&63);
   byte_t a=x[i]>>8,r=ranks[a];
   if(r>=16){
    auto q=h.patch+3*h.count++;q[0]=s/64;q[1]=s%64;q[2]=a;r=0;
   }
   p[s]=byte_t(x[i]);
   int k=8192+(s/64)*32+(s&31);
   if(s&32)p[k]|=r<<4;else p[k]=r;
  }
  n=12288;
 }
 h.crc=sum(h,p,n);*out=h;return n;
}
extern "C" int verify(const Entry*h,const byte_t*p,int n){
 if(!h||!p||h->kind>1||n!=(h->kind?12288:16384)||h->count>(h->kind?14:0))return 0;
 int row=-1;
 for(int i=0;i<h->count;i++){auto q=h->patch+3*i;if(q[0]>=128||q[1]>=64||q[0]<row)return 0;row=q[0];}
 return h->crc==sum(*h,p,n);
}
struct Row{F f[8];};
inline void half(Row&r,int a,I lo,I hi){
 I u=_mm256_unpacklo_epi8(lo,hi),v=_mm256_unpackhi_epi8(lo,hi),z=_mm256_setzero_si256();
 r.f[a]=_mm256_castsi256_ps(_mm256_unpacklo_epi16(z,u));
 r.f[a+1]=_mm256_castsi256_ps(_mm256_unpackhi_epi16(z,u));
 r.f[a+2]=_mm256_castsi256_ps(_mm256_unpacklo_epi16(z,v));
 r.f[a+3]=_mm256_castsi256_ps(_mm256_unpackhi_epi16(z,v));
}
template<bool packed>struct Scan{
 const Entry*h;const byte_t*p;int id=0;I lut;
 Scan(const Entry*e,const byte_t*b):h(e),p(b){if constexpr(packed)lut=_mm256_broadcastsi128_si256(_mm_loadu_si128((const __m128i*)h->high));}
 inline Row row(int i){
  Row r;
  if constexpr(packed){
   I idx=_mm256_loadu_si256((const I*)(p+8192+i*32)),mask=_mm256_set1_epi8(15);
   I a=_mm256_shuffle_epi8(lut,_mm256_and_si256(idx,mask));
   I b=_mm256_shuffle_epi8(lut,_mm256_and_si256(_mm256_srli_epi16(idx,4),mask));
   if(id<h->count && h->patch[3*id]==i){
    alignas(32) byte_t tmp[64];
    _mm256_store_si256((I*)tmp,a);_mm256_store_si256((I*)(tmp+32),b);
    do{auto q=h->patch+3*id;tmp[q[1]]=q[2];++id;}while(id<h->count && h->patch[3*id]==i);
    a=_mm256_load_si256((I*)tmp);b=_mm256_load_si256((I*)(tmp+32));
   }
   half(r,0,_mm256_loadu_si256((const I*)(p+i*64)),a);
   half(r,4,_mm256_loadu_si256((const I*)(p+i*64+32)),b);
  }else{
   for(int j=0;j<8;j++)r.f[j]=_mm256_castsi256_ps(_mm256_slli_epi32(_mm256_cvtepu16_epi32(_mm_loadu_si128((const __m128i*)(p+i*128+j*16))),16));
  }
  return r;
 }
};
// Call only after verifying the immutable entry and associated packet.
extern "C" void expand(const Entry*h,const byte_t*p,uint16_t*out){
 if(!h->kind){memcpy(out,p,16384);return;}
 for(int j=0;j<8192;j++){
  int s=(j&~63)+slot(j&63);
  int a=p[8192+(s/64)*32+(s&31)]>>((s&32)?4:0);
  out[j]=p[s]+256*h->high[a&15];
 }
 for(int k=0;k<h->count;k++){
  auto q=h->patch+3*k;int j=0;while(slot(j)!=q[1])j++;
  out[q[0]*64+j]=p[q[0]*64+q[1]]+256*q[2];
 }
}
template<bool packed>void unpack32(const Entry*h,const byte_t*p,float*out){
 Scan<packed>s(h,p);for(int i=0;i<128;i++){auto r=s.row(i);for(int j=0;j<8;j++)_mm256_storeu_ps(out+64*i+j*8,r.f[j]);}
}
extern "C" void unpack(const Entry*h,const byte_t*p,float*out){
 if(h->kind)unpack32<true>(h,p,out);else unpack32<false>(h,p,out);
}
static inline float reduce(F a){
 auto b=_mm_add_ps(_mm256_castps256_ps128(a),_mm256_extractf128_ps(a,1));
 b=_mm_add_ps(b,_mm_movehl_ps(b,b));return _mm_cvtss_f32(_mm_add_ss(b,_mm_shuffle_ps(b,b,1)));
}
template<int G,bool key,bool packed> __attribute__((noinline))
void consume(const Entry*h,const byte_t*p,int start,int n,int pitch,const float*q,float*scores,float*out){
 Scan<packed>s(h,p);
 Row state[G];
 for(int g=0;g<G;g++)for(int j=0;j<8;j++)state[g].f[j]=_mm256_loadu_ps((key?q:out)+64*g+8*j);
 for(int i=0;i<n;i++){
  Row r=s.row(i);
  for(int g=0;g<G;g++){
   auto z=scores+g*pitch+start+i;
   if constexpr(key){
    F a=_mm256_setzero_ps(),b=a;
    for(int j=0;j<8;j+=2){a=_mm256_fmadd_ps(r.f[j],state[g].f[j],a);b=_mm256_fmadd_ps(r.f[j+1],state[g].f[j+1],b);}
    *z=reduce(_mm256_add_ps(a,b));
   }else{
    auto w=_mm256_set1_ps(*z);
    for(int j=0;j<8;j++)state[g].f[j]=_mm256_fmadd_ps(r.f[j],w,state[g].f[j]);
   }
  }
 }
 if constexpr(!key)for(int g=0;g<G;g++)for(int j=0;j<8;j++)_mm256_storeu_ps(out+64*g+8*j,state[g].f[j]);
}
template<int G>int attention(const Entry*h,const byte_t*p,int pages,int hot,const float*q,float*out,float*z,int mode){
 int T=pages*128+hot;memset(out,0,G*64*4);
 alignas(64) uint16_t scratch[8192];
 const byte_t*cur=p;
 for(int pass=0;pass<2;pass++){
  for(int k=0;k<=pages;k++){
   int start=k*128,n=k<pages?128:hot;if(!n)continue;
   auto e=k<pages?h+pass*pages+k:nullptr;
   bool packed=e&&e->kind;int bytes=packed?12288:128*n;
   if(mode==2&&e&&!verify(e,cur,bytes))return -2;
   auto data=cur;
   if(mode==1&&packed){Scan<true> s(e,data);for(int ii=0;ii<128;ii++){auto r=s.row(ii);for(int j=0;j<8;j+=2){I a=_mm256_srli_epi32(_mm256_castps_si256(r.f[j]),16),b=_mm256_srli_epi32(_mm256_castps_si256(r.f[j+1]),16);_mm256_store_si256((I*)(scratch+ii*64+j*8),_mm256_permute4x64_epi64(_mm256_packus_epi32(a,b),0xd8));}}data=(const byte_t*)scratch;packed=false;}
   if(pass){
    if(packed)consume<G,false,true>(e,data,start,n,T,q,z,out);
    else consume<G,false,false>(e,data,start,n,T,q,z,out);
   }else{
    if(packed)consume<G,true,true>(e,data,start,n,T,q,z,out);
    else consume<G,true,false>(e,data,start,n,T,q,z,out);
   }
   cur+=bytes;
  }
  if(pass==0)for(int g=0;g<G;g++){
   auto a=z+g*T;float m=*max_element(a,a+T),sum=0;
   for(int j=0;j<T;j++){a[j]=expf(a[j]-m);sum+=a[j];}
   if(!(sum>0))return -3;
   for(int j=0;j<T;j++)a[j]/=sum;
  }
 }
 for(int i=0;i<64*G;i++)if(!isfinite(out[i]))return -4;
 return 0;
}
extern "C" double run(const Entry*h,const byte_t*p,int pages,int hot,int g,const float*q,float*out,int mode,int reps){
 if(pages<1||pages>65536||hot<0||hot>127||(g!=1&&g!=3)||reps<=0)return -1;
 vector<float> z((128*pages+hot)*g);
 auto t=chrono::steady_clock::now();
 for(int i=0;i<reps;i++){
  int rc=g==1?attention<1>(h,p,pages,hot,q,out,z.data(),mode):attention<3>(h,p,pages,hot,q,out,z.data(),mode);
  if(rc)return rc;
 }
 return chrono::duration<double,micro>(chrono::steady_clock::now()-t).count()/reps;
}
