// Compile with -I PATH_TO_WIRE_HPP. Pass the directory containing inputs.dat and wire.bin.
#include "wire.hpp"
#include <iostream>
#include <fstream>
#include <string>
#include <array>
#include <vector>
#include <cstdint>
#include <stdexcept>
#include <utility>
using V=std::vector<std::uint8_t>;
using Q=std::vector<std::uint16_t>;
static void require(bool ok) { if(!ok) throw std::runtime_error("wire control failed"); }
static V take(std::istream& f,unsigned n) {
    V x(n);if(n)f.read(reinterpret_cast<char*>(x.data()),n);
    require(f.good());return x;
}
static unsigned word(const V& x) {
    return x.at(0)+256u*x.at(1)+65536u*x.at(2)+16777216u*x.at(3);
}
int main(int argc,char** argv) {
    require(argc==2);
    std::string dir=argv[1];
    std::ifstream data(dir+"/inputs.dat",std::ios::binary),wire(dir+"/wire.bin",std::ios::binary);
    require(word(take(data,4))==618);
    int negatives=0;
    std::array<int,4> layouts{};
    for(unsigned i=0;i<618;++i) {
        V image=take(data,33920);
        Q expected;
        for(unsigned j=0;j<image.size();j+=2)
            expected.push_back(std::uint16_t(image[j]+256u*image[j+1]));
        Q q(expected.begin(),expected.begin()+64);
        V frame;
        std::array<unsigned,8> n{},p{};
        for (unsigned t=0;t<8;++t){
            auto header=take(wire,4);n[t]=word(header);require(n[t]<=16384);
            auto payload=take(wire,n[t]);
            frame.insert(frame.end(),header.begin(),header.end());
            p[t]=static_cast<unsigned>(frame.size());
            frame.insert(frame.end(),payload.begin(),payload.end());
        }
        require(lantern_wire::decode(frame,q)==expected);
        unsigned layout=unsigned(n[2]==16384)+2u*unsigned(n[7]==4096);
        if(layouts[layout]++==0) {
            auto reject=[&](V x,Q y){
                try {auto bad=lantern_wire::decode(x,y);(void)bad;}
                catch(const std::invalid_argument&) {++negatives;return;}
                throw std::runtime_error("control unexpectedly accepted");
            };
            Q shortq=q;shortq.pop_back();reject(frame,shortq);
            Q badq=q;badq[8]=0xff80;reject(frame,badq);
            V x=frame;x.push_back(0);reject(x,q);
            x=frame;x.pop_back();reject(x,q);
            x=frame;x[0]+=1;reject(x,q);
            x=frame;x[p[0]]=0xc0;x[p[0]+1]=0x7f;reject(x,q);
            for(unsigned j=1;j<8;++j)if(n[j]){
                x=frame;x[p[j]+n[j]/2]^=1;reject(x,q);
            }
        }
    }
    require(data.peek()==std::char_traits<char>::eof()&&wire.peek()==std::char_traits<char>::eof());
    require(negatives==50);
    std::cout<<"PASS 618/618 BF16 records, 10,481,280 words. Four layout counts";
    for(int c:layouts){require(c>0);std::cout<<' '<<c;}
    std::cout<<". Rejected "<<negatives<<" negative controls.\n";
}
