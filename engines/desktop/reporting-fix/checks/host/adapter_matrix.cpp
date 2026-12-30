// Exercise actual integration adapters with counterfactual routes. These events
// are synthetic. Only stored inputs, delivery status and final words are historical.
#include "mock.hpp"
#include <fstream>
#include <array>

namespace {
template<class T> void read(std::istream& in,T* dest,std::size_t n) {
  ensure(bool(in.read(reinterpret_cast<char*>(dest),std::streamsize(n*sizeof(T)))),"short input");
}
struct Probe {
  lr::Ledger ledger;
  lr::Counts subset;
  void publish(const std::string& target) {
    ensure(ledger.counts().json()==subset.json(),"subset accounting");
    ensure(lr::save_new(target+".json",ledger.json()+"\n"),"save probe");
  }
};
void run(const std::string& path,const std::string& root) {
  std::ifstream in(path,std::ios::binary);std::uint32_t intro[2];read(in,intro,2);
  ensure(std::memcmp(intro,"LRH1",4)==0 && intro[1]>0 && intro[1]<100000,"capture");
  Probe primary,refined,bf16,stage0,stage1,fast,secondary;
  for (std::uint32_t i=0;i<intro[1];++i) {
    std::uint32_t f[4];read(in,f,4);
    ensure(f[0]==i && f[1]==132 && f[2]==2 && f[3]==6,"frame header");
    Case<Word> input("mock");Case<double> dbl("mock");
    for (auto v:{&input.Q,&input.K,&input.V}) read(in,v->data(),v->size());
    Real r;r.Q_bf16=input.Q;r.K_bf16=input.K;r.V_bf16=input.V;
    expand(input.Q,dbl.Q);expand(input.K,dbl.K);expand(input.V,dbl.V);
    for (int j=0;j<6;++j) {
      std::uint8_t p[4],digest[32];read(in,p,4);read(in,digest,32);
      ensure(p[0]==j/2 && p[1]==1-j%2 && p[2]<=1 && p[3]==1,"call order");
      const int key=int(i)*6+j,fmt=p[0],fb=p[1];
      const bool returned=p[2]!=0;
      Tier2 answer;answer.certified=p[2];
      if (returned) read(in,answer.z_deliv,64);
      const double* z=returned?answer.z_deliv:nullptr;
      lr::CpuEvents t;
      if (!returned && fb) decline(t);
      lr::g1_fp64(primary.ledger,primary.subset,key,dbl,fmt,fb,answer,t,returned,z);
      // Replay only ON calls for routes that require CPU fallback.
      if (fb) {
        lr::CpuEvents u;
        if (returned) approve(u); else decline(u,true);
        lr::g1_fp64(refined.ledger,refined.subset,key,dbl,fmt,1,Tier2{},u,returned,z);
        lr::CpuEvents v;v.fast_returned(returned);
        if (!returned) decline(v);
        lr::real_head(fast.ledger,fast.subset,key,"mock",r,0,0,fmt,Initial{},0,1,v,returned,z);
        u.fast_returned(false);
        lr::real_head(secondary.ledger,secondary.subset,key,"mock",r,0,0,fmt,Initial{},0,1,u,returned,z);
      }
      // Never silently change a supplied bit to squeeze a result into a float.
      Initial out;out.certified=p[2];
      if (returned) {
        bool fits=true;
        for (int d=0;d<64;++d) {
          if (!std::isfinite(z[d]) || std::abs(z[d])>std::numeric_limits<float>::max()) {
            fits=false;break;
          }
          out.z_deliv[d]=static_cast<float>(z[d]);
        }
        if (!fits || std::memcmp(lr::take(true,out.z_deliv).words.data(),z,512)!=0) continue;
      }
      lr::g1_bf16(bf16.ledger,bf16.subset,key,input,fmt,out,0,1);
      // This probe concerns delivered Stage 0/1 vectors only. A decline would
      // enter the real CPU path and has separate decline coverage elsewhere.
      if (returned) {
        lr::real_head(stage1.ledger,stage1.subset,key,"mock",r,0,0,fmt,out,0,1,{},false,nullptr);
        out.tier=0;out.active_pages=0;
        lr::real_head(stage0.ledger,stage0.subset,key,"mock",r,0,0,fmt,out,0,0,{},false,nullptr);
      }
    }
  }
  ensure(in.peek()==std::char_traits<char>::eof() && in.eof() && !in.bad(),"extra input");
  primary.publish(root+"/g1-fp64");refined.publish(root+"/g1-refine");
  bf16.publish(root+"/g1-bf16");stage0.publish(root+"/stage0");stage1.publish(root+"/stage1");
  fast.publish(root+"/fast");secondary.publish(root+"/refine");
}
} // namespace
int main(int argc,char** argv) {
  try {ensure(argc==3,"usage: adapter_matrix CAPTURE.lrh NEW_DIR");run(argv[1],argv[2]);return 0;}
  catch (const std::exception& e) {std::cerr<<e.what()<<"\n";return 64;}
}
