#include "score69.hpp"
#include <array>
#include <vector>
#include <random>
#include <cstdio>
#include <cmath>
#include <cstring>
#include <stdexcept>
#include <algorithm>
namespace {
using namespace score69;
void check(bool ok){if(!ok)throw std::runtime_error("score69 stress mismatch");}
// Independent reference via binary32 bit expansion, binary64 scaling, integer dot.
S decode(W w){
    std::uint32_t raw=std::uint32_t(w)<<16;
    float f;std::memcpy(&f,&raw,sizeof f);
    double v=std::ldexp(double(f),30);
    if(!std::isfinite(v)||std::abs(v)>=0x1p35||std::trunc(v)!=v)return INT64_MIN;
    return S(v);
}
std::mt19937_64 rng(0x5e1e69);
const S scale=S(1)<<45,M=scale-1;
std::vector<W> valid;
template<int H> void trials(){
    const unsigned n=576;
    std::vector<W> k(n*64);
    S q[64*H]{};
    std::vector<I> z(n*H);
    for(int i=0;i<36;i++){
        for(auto& w:k)w=valid[rng()%valid.size()];
        for(auto& x:q)x=S(rng()%(2*M+1))-M;
        if(i<6){
            for(unsigned j=0;j<k.size();j++)k[j]=i==0?0x41ff:i==1?0xc1ff:i==2?(j&1?0x41ff:0xc1ff):i==3?(97<<7):i==4?0x3f00:0x8000;
            for(int j=0;j<64*H;j++)q[j]=(j/64==1?-M:i==4?128:M);
        }
        check(score<H>(k.data(),n,q,z.data(),n));
        for(int h=0;h<H;h++)for(unsigned r=0;r<n;r++){
            I a=0;for(int j=0;j<64;j++)a+=I(decode(k[r*64+j]))*q[h*64+j];
            check(a==z[h*n+r]);
        }
    }
    for(auto v:{scale,-scale,S(INT64_MIN),S(INT64_MAX)}) {
        q[H*64-1]=v;
        check(!score<H>(k.data(),1,q,z.data(),n));
    }
}
}
int main(){
    W row[64]{};S q[64]{};I z=0;
    std::fill(q,q+64,M);
    for(unsigned w=0;w<65536;w++){
        row[w%64]=W(w);
        auto a=decode(W(w));bool ok=a!=INT64_MIN;
        check(key(W(w))==ok && row_ok(row)==ok && score<1>(row,1,q,&z,1)==ok);
        if(ok){valid.push_back(W(w));check(z==I(a)*M);}
        row[w%64]=0;
    }
    check(score<1>(nullptr,0,q,&z,0));
    check(!score<1>(nullptr,1,q,&z,1)&&!score<1>(row,1,q,&z,0));
    check(!score<1>(row,577,q,&z,577)&&!score<1>(row,1,q,&z,577));
    check(!score<1>(row,1,nullptr,&z,1)&&!score<1>(row,1,q,nullptr,1));
    trials<1>();trials<2>();trials<3>();
    std::printf("PASS 65536 BF16 words (%zu accepted), query/shape guards, %u edge and seeded Q70 comparisons\n",valid.size(),36*576*6);
}
