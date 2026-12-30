#include <random>
static void limbcheck(){
 using namespace lantern;
 std::mt19937_64 rng(6610321);
 B block[8192];S ref[8192];Page p;p.b=block;
 unsigned trials=0;
 for(T w=0;;w++){
  bool valid=false;S a=0;
  try{a=bf(w);valid=true;}catch(...){}
  const unsigned exponent=(w>>7)&255;
  const auto mant=128+(w&127);
  bool legal=!(w&32767)||(exponent>=97&&exponent<=131&&(exponent>=104||mant%(1<<(104-exponent))==0));
  if(legal!=valid){std::cerr<<"bad validity "<<w<<"\n";throw 1;}
  if(valid){uint32_t x=uint32_t(w)<<16;float b;memcpy(&b,&x,4);if(a!=double(b)*(1LL<<30)){std::cerr<<"bad number "<<w<<"\n";throw 1;}}
  if(w==65535)break;
 }
 for(int level=1;level<=2;level++)for(int j=0;j<96;j++){
  p.seen=level;
  for(auto &z:block)z=j==0?255:j==1?0:B(rng());
  for(int i=0;i<64;i++){
   p.span[i]=S(rng()%((W(1)<<36)-1));p.mean[i]=S(rng()%(W(1)<<51))-(S(1)<<50);
  }
  Head h[3]{};p.restore(ref);
  for(auto&head:h)for(int i=0;i<128;i++){
   W w=j<2?W(1)<<48:j==2?0:rng()%((W(1)<<48)+1);
   head.w[i]=w;head.sums[0]+=w;
  }
  fuse(p,h,0,3);
  for(auto&head:h)for(int i=0;i<64;i++){
   I t=0;for(int r=0;r<128;r++)t+=I(ref[r*64+i])*head.w[r];
   if(t!=head.v[i]){std::cerr<<"bad sum "<<level<<" "<<j<<" "<<i<<" "<<double(t)<<" vs "<<double(head.v[i])<<"\n";throw 1;}trials++;
  }
 }
 std::cerr<<"BF16 table 65536, limb comparisons "<<trials<<"\n";
}
