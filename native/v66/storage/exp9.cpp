// Fixed shape reference codec. Caller supplies disjoint trusted 512x64 BF16
// arrays and exact byte lengths. int16 words are never reinterpreted as floats.
#include <cstdint>
#include <cstring>
#include <algorithm>
#include <array>
using u8=uint8_t;using u16=uint16_t;using u32=uint32_t;using u64=uint64_t;
using hist=std::array<u32,512>;
constexpr u32 N=512*64, M=0x80000000u,Q=M/2;
struct Bits {
  u8 *dst; const u8* src; unsigned n; unsigned i=0; bool ok=true;
  void put(u32 bit) {
    if(i>=n*8){ok=false;return;}
    if(!(i%8))dst[i/8]=0;
    dst[i/8]|=u8(bit<<(7-i%8));++i;
  }
  u32 get(){
    if(i>=n*8){ok=false;return 0;}
    return (src[i/8]>>(7-i%8))&1u;
  }
  u32 take(){u32 v=get();++i;return v;}
};
struct Model{
  // Store only nonzero symbols, in descending count order.
  hist symbols{},rank{},prior{},f{};
  u32 n=0,T=0;
  void init(const hist& h){
    for(u32 k=0;k<512;++k)if(h[k])symbols[n++]=k;
    std::sort(symbols.begin(),symbols.begin()+n,[&](u32 a,u32 b){
      return h[a]!=h[b]?h[a]>h[b]:a<b;});
    for(u32 i=0;i<n;++i){
      prior[i]=h[symbols[i]];rank[symbols[i]]=i;
    }
  }
  void reset(){f=prior;T=N;}
  void add(u32 a){f[a]+=1024;T+=1024;}
};
static void word(u8* dst,u32 x){dst[0]=u8(x);dst[1]=u8(x>>8);}
static u32 readword(const u8*b){return u32(b[0])+256u*b[1];}
extern "C" int encode9(const u16* x,u8* out,unsigned n){
  if(n<4||n>262144)return -1;
  hist h{};
  for(u32 i=0;i<N;++i){u32 a=x[i]>>7;if((a&255)==255)return -2;++h[a];}
  Model m;m.init(h);word(out,m.n);
  u32 o=2+4*m.n;if(o>=n)return -1;
  for(u32 i=0;i<m.n;++i){
    word(out+2+4*i,m.symbols[i]);word(out+4+4*i,m.prior[i]);
  }
  Bits b{out+o,nullptr,n-o};u32 lo=0,hi=~0u,pending=0;
  auto emit=[&](u32 bit){b.put(bit);while(pending){b.put(1u-bit);--pending;}};
  for(u32 j=0;j<64;++j){
    m.reset();
    for(u32 i=0;i<512;++i){
      u32 k=m.rank[x[i*64+j]>>7],s=0;
      for(u32 a=0;a<k;++a)s+=m.f[a];
      u64 span=u64(hi)-lo+1;
      hi=lo+u32(span*(s+m.f[k])/m.T-1);
      lo+=u32(span*s/m.T);m.add(k);
      for(;;){
        if((lo^hi)<M)emit(lo>>31);
        else if((lo&Q)&&!(hi&Q)){lo-=Q;hi-=Q;++pending;}
        else break;
        lo<<=1;hi=(hi<<1)|1;
      }
      if(!b.ok)return -1;
    }
  }
  ++pending;emit(lo<Q?0:1);
  for(u32 i=0;i<32;++i)b.put(0);
  return b.ok?int(o+(b.i+7)/8):-1;
}
extern "C" int decode9(const u8*src,unsigned n,u16*out){
  if(n<4||n>262144)return -1;
  u32 cnt=readword(src),o=2+4*cnt,total=0;
  if(!cnt||cnt>510||o>=n)return -1;
  hist h{};
  for(u32 i=0;i<cnt;++i){
    u32 k=readword(src+2+4*i),f=readword(src+4+4*i);
    if(k>=512||(k&255)==255||h[k]||!f)return -1;
    h[k]=f;total+=f;
  }
  if(total!=N)return -1;
  Model m;m.init(h);Bits b{nullptr,src+o,n-o};
  u32 lo=0,hi=~0u,v=0;
  for(int i=0;i<32;++i)v=(v<<1)|b.take();
  for(u32 j=0;j<64;++j){
    m.reset();
    for(u32 i=0;i<512;++i){
      if(!b.ok||v<lo||v>hi)return -1;
      u64 span=u64(hi)-lo+1;
      u32 target=u32(((u64(v)-lo+1)*m.T-1)/span),s=0,k=0;
      while(k<m.n&&s+m.f[k]<=target){s+=m.f[k];++k;}
      if(k>=m.n)return -1;
      u32 symbol=m.symbols[k];if(!h[symbol])return -1;--h[symbol];
      out[64*i+j]=u16(symbol<<7);
      hi=lo+u32(span*(s+m.f[k])/m.T-1);lo+=u32(span*s/m.T);m.add(k);
      for(;;){
        if((lo^hi)<M){}
        else if((lo&Q)&&!(hi&Q)){lo-=Q;hi-=Q;v-=Q;}
        else break;
        lo<<=1;hi=(hi<<1)|1;v=(v<<1)|b.take();
      }
    }
  }
  return b.ok?0:-1;
}
