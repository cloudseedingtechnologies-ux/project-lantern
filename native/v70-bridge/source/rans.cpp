// Fixed 512 x 64 BF16, LE. 8 interleaved 16-bit rANS states, 10-bit context.
// All buffers given by a validated caller, in/out do not overlap.
#include <cstdint>
#include <cstring>
#include <algorithm>
#include <chrono>
using U=uint32_t;using B=uint8_t;using W=uint16_t;
constexpr U N=32768,F=1024,L=1<<16,mask=1023,tail=28672;
struct Cell{ W word, start, freq; };
template<class X> static X get(const B*p){X x;memcpy(&x,p,sizeof(x));return x;}
extern "C" int rpack(const W*x,const B*id,const W*start,const W*freq,unsigned M,B*out,unsigned cap){
 if(cap<2*N+32||M<1||M>8)return -1;
 U v[8];std::fill(v,v+8,L);
 B*p=out+cap;
 for(U i=N;i--;){
   U m=id[i%64],sym=x[i]>>7;
   if(m>=M)return -1;
   U f=freq[512*m+sym],s=start[512*m+sym];
   if(!f||s+f>F)return -1;
   U &a=v[i%8];
   if((a>>22)>=f){p-=2;W d=W(a);memcpy(p,&d,2);a>>=16;}
   a=((a/f)<<10)+a%f+s;
 }
 memcpy(p-32,v,32);return int((out+cap)-(p-32));
}
extern "C" int rdecode(const B*b,unsigned n,W*out){
 // frequency stream of 10-bit integers, sorted nonzero symbol IDs
 if(n<tail+68+32)return -1;
 const B*end=b+n,*low=b;
 const B*id=b+tail;U m=id[64],k=get<W>(id+65);
 if(!m||m>8||!k||k>510||n<tail+67+2*k+((10*k*m+7)/8)+32)return -1;
 Cell table[8][F];const B*syms=id+67;const B*p=syms+2*k;
 const Cell*cols[64];
 for(U c=0;c<64;c++){if(id[c]>=m)return -1;cols[c]=table[id[c]];}
 U bit=0;
 for(U i=0;i<m;i++){
   U s=0;
   for(U j=0;j<k;j++,bit+=10){
     U h=get<W>(syms+2*j),f=(get<W>(p+(bit>>3))>>(bit%8))&mask;
     if(h>=512||(h&255)==255||s+f>F)return -1;
     for(U u=s;u<s+f;++u)table[i][u]={W(h<<7),W(s),W(f)};
     s+=f;
   }
   if(s!=F)return -1;
 }
 p+=(bit+7)/8;
 U v[8];memcpy(v,p,32);p+=32;
 for(U a:v)if(a<L)return -1;
 for(U i=0;i<N;i+=8){
   uint64_t r=get<uint64_t>(low);low+=7;
   for(U j=0;j<8;j++){
    U x=v[j];Cell c=cols[(i+j)%64][x&mask];
    out[i+j]=c.word|W((r>>(7*j))&127u);
    v[j]=(x>>10)*c.freq+(x&mask)-c.start;
   }
   for(U j=0;j<8;j++){
    U x=v[j];
    if(p==end){if(x<L)return -1;continue;}
    if(end-p<2)return -1;
    U w=get<W>(p);
    v[j]=x<L?(x<<16)|w:x;p+=2*(x<L);
   }
 }
 for(U x:v)if(x!=L)return -1;
 return p==end?0:-1;
}
extern "C" double rbench(const B*p,unsigned n,W*out,int reps){
 if(reps<1)return -1;
 auto a=std::chrono::steady_clock::now();
 for(int i=0;i<reps;i++){
  if(rdecode(p,n,out))return -1;
  asm volatile("" : : "g"(out) : "memory");
 }
 return std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-a).count()/reps;
}
