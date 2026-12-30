// Offline, label-free binary adapter for the host reporter. No candidate code.
// Linux LE. LRH1, u32 frame count, then per frame 4 u32 (ordinal, T, scalar bytes,
// number of calls), Q,K,V contiguous. Per call u8 format, fallback, delivered,
// has_line_digest, optional 32-byte digest, then 64 little-endian FP64 if delivered.
#include "lantern_report.hpp"
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
namespace lr=lantern_report;
namespace {
void require(bool p) {if (!p) throw std::runtime_error("malformed report input");}
void read(std::istream& in,void* out,std::size_t n) {
  require(static_cast<bool>(in.read(static_cast<char*>(out),n)));
}
template<class T>
void frame(std::istream& in,lr::Ledger& ledger,int i,int t,unsigned n) {
  std::vector<T> words((std::size_t(2)*t+1)*64);
  read(in,words.data(),words.size()*sizeof(T));
  const lr::Head h{t,sizeof(T)==2,words.data(),words.data()+64,words.data()+64+64*t};
  for (unsigned j=0;j<n;++j) {
    std::uint8_t f[4];
    read(in,f,sizeof(f));
    require(f[0]<3 && f[1]<=1 && f[2]<=1 && f[3]<=1);
    std::string raw;
    if (f[3]) {
      std::uint8_t bytes[32];read(in,bytes,32);
      constexpr char hex[]="0123456789abcdef";
      for (auto b:bytes) {raw+=hex[b>>4];raw+=hex[b&15];}
    }
    double z[64];
    if (f[2]) read(in,z,sizeof(z));
    const lr::Request r{"capture",i,0,0,f[0],false,raw};
    const lr::Trace e{-1,f[1],false,false,false,false,false,false};
    ledger.record(r,e,h,lr::take(f[2]!=0,f[2]?z:nullptr));
  }
}
} // namespace
int main(int argc,char** argv) {
  try {
    if (argc!=3) throw std::runtime_error("usage: replay-host INPUT NEW.json");
    std::ifstream in(argv[1],std::ios::binary);
    char magic[4];read(in,magic,4);require(std::memcmp(magic,"LRH1",4)==0);
    std::uint32_t n;read(in,&n,4);require(n && n<=100000);
    lr::Ledger ledger;
    for (std::uint32_t i=0;i<n;++i) {
      std::uint32_t f[4];read(in,f,sizeof(f));
      require(f[0]==i && f[1]>0 && f[1]<=1048576 && (f[2]==2 || f[2]==8) && f[3]>0 && f[3]<=6);
      if (f[2]==2) frame<std::uint16_t>(in,ledger,i,f[1],f[3]);
      else frame<double>(in,ledger,i,f[1],f[3]);
    }
    require(in.peek()==std::char_traits<char>::eof() && in.eof() && !in.bad());
    const std::string data=ledger.json()+"\n";
    if (!lr::save_new(argv[2],data)) throw std::runtime_error("cannot create a fresh complete report");
    std::cout<<ledger.counts().json()<<"\n";
    return ledger.counts().result();
  } catch (const std::exception& e) {
    std::cerr<<"report not completed: "<<e.what()<<"\n";
    return 64;
  }
}
