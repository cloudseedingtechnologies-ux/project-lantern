// Separate research implementation. No 407 code, reference labels or model weights.
// T=132, d=64, scale one, stored BF16, losslessly widened query. Fixed tau = 1/10.
#include <gmpxx.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
#include "wire.hpp"
namespace lantern {
using Z=mpz_class;
using Words=std::vector<uint16_t>;
using Vec=std::array<Z,64>;
using U=uint64_t;
static_assert(sizeof(unsigned long)==8);
const Z Q=Z(1)<<1280, D=Z(1)<<1074, V=Z(1)<<133;
void need(bool yes){if(!yes)throw std::runtime_error("invalid data, range or enclosure");}
Z up(const Z& a,const Z& b){need(a>=0&&b>0);return (a+b-1)/b;}
Z magnitude(const Z& x){return abs(x);}
Z bf(uint16_t w){
    unsigned e=(w>>7)&255;need(e<255);
    Z x=(w&127)+(e?128:0);
    if(e)x<<=(e-1);
    if(w&32768)x=-x;
    return x; // exact in units of 2^-133
}
struct Format{int bits,frac,bias;};
constexpr Format fp[3]={{64,52,1023},{32,23,127},{16,7,127}};
// Exact conversion of signed a/b to native bits. No hardware floating point.
U roundword(Z a,Z b,Format f,bool outward=false){
    need(b>0&&(!outward||a>=0));
    if(a==0)return 0;
    U sign=a<0?(U(1)<<(f.bits-1)):0;
    a=magnitude(a);
    long e=long(mpz_sizeinbase(a.get_mpz_t(),2))-long(mpz_sizeinbase(b.get_mpz_t(),2));
    if((e>=0 && a<(b<<e))||(e<0 && (a<<(-e))<b))--e;
    e=std::max(e,long(1-f.bias));
    long shift=f.frac-e;
    if(shift>=0)a<<=shift;else b<<=-shift;
    Z q=a/b,r=a%b;
    if(outward?r!=0:(2*r>b||(2*r==b&&mpz_odd_p(q.get_mpz_t()))))++q;
    U m=q.get_ui(),one=U(1)<<f.frac;
    if(m==2*one){m=one;++e;}
    need(e<=f.bias && m<2*one);
    if(m<one){need(e==1-f.bias);return sign|m;}
    return sign|(U(e+f.bias)<<f.frac)|(m-one);
}
// Exact interpretation of any finite output as an integer multiple of 2^-1074.
Z units(U w,Format f){
    U bit=U(1)<<f.frac;
    int e=int((w>>f.frac)&(2*f.bias+1));need(e<=2*f.bias);
    Z x=(w&(bit-1))+(e?bit:0);
    x<<=1074+std::max(e,1)-f.bias-f.frac;
    if(w>>(f.bits-1))x=-x;
    return x;
}
struct Interval{Z lo,hi;};
Interval mass(const Z& gap){
    need(gap>=0);
    if(gap==0)return {Q,Q};
    if(gap>=(Z(1280)<<266))return {0,1}; // e > 2
    // 1-x <= exp(-x) <= 1/(1+x). Here x = gap_real / 2^192.
    Z x=gap<<(1280-266-192),lo=Q-x,hi=up(Q*Q,Q+x);
    need(lo>0 && hi<=Q);
    for(int i=0;i<192;++i){
        lo=(lo*lo)>>1280;
        hi=(hi*hi+Q-1)>>1280;
    }
    need(0<=lo&&lo<=hi&&hi<=Q&&hi>0);
    return {lo,hi};
}
std::string hex(U x,int bytes=8){
    static constexpr char digits[]="0123456789abcdef";
    std::string s;
    for(int k=0;k<bytes;k++){s+=digits[(x>>4)&15];s+=digits[x&15];x>>=8;}
    return s;
}
bool box(const Vec& y,const Vec& z,const Z& E,unsigned scale=0){
    Z a=0,b=0;
    for(int j=0;j<64;j++){Z r=99*y[j]-100*z[j];a+=r*r;b+=z[j]*z[j];}
    // E here counts units 2^(-1074-scale). Neither output vector is rescaled.
    a<<=2*scale;b<<=2*scale;
    Z c=99*E;
    if(b==0)return a==0&&E==0;
    Z t=100*b-a-c*c;
    return t>=0&&t*t>=4*a*c*c;
}
struct Shared{
    Vec numerator{},y{};
    Z denominator=0,E=0,W=0,arith=0;
    bool common=true;
    U bw=0,ba=0;
    std::string proxy;
};
Shared compute(const Words& raw){
    need(raw.size()==16960);
    Vec q;
    for(int j=0;j<64;j++)q[j]=bf(raw[j]);
    std::array<Z,132> logits{};
    for(int i=0;i<132;i++)for(int j=0;j<64;j++){
        Z k=bf(raw[64+i*64+j]);
        if(k!=0 && q[j]!=0)logits[i]+=q[j]*k;
    }
    Z best=*std::max_element(logits.begin(),logits.end());
    std::map<Z,Interval> cache;
    Z sl=0,sh=0;
    for(Z& g:logits){
        g=best-g;
        if(!cache.count(g))cache.emplace(g,mass(g));
        auto& w=cache.at(g);sl+=w.lo;sh+=w.hi;
    }
    need(sl>=Q&&sl<=sh);
    std::cout<<"P "<<cache.size();
    std::map<Z,int> labels; int label=0;
    for(const auto& [g,r]:cache){
        labels[g]=label++;
        std::cout<<" "<<g.get_str(16)<<" "<<r.lo.get_str(16)<<" "<<r.hi.get_str(16);
    }
    Shared out;
    struct Group{Vec sum{};unsigned count=0;};
    std::vector<Group> groups(cache.size());
    Z swl=0,swh=0,total=0,W=0;
    for(int t=0;t<132;t++){
        const auto& r=cache.at(logits[t]);
        Group& group=groups.at(labels.at(logits[t]));
        ++group.count;
        std::cout<<" "<<labels.at(logits[t]);
        Z lo=r.lo*Q/sh,hi=up(r.hi*Q,sl);
        if(hi>Q)hi=Q;
        Z center=r.lo+r.hi;
        need(0<=lo&&lo<=hi&&lo*(sl+sh)<=center*Q&&center*Q<=hi*(sl+sh));
        swl+=lo;swh+=hi;total+=center;
        for(int j=0;j<64;j++){
            auto val=raw[64*133+t*64+j];
            if((val&32767)==0)continue;
            Z x=bf(val);
            group.sum[j]+=x;
            out.numerator[j]+=center*x;
            W+=(hi-lo)*magnitude(x);
        }
    }
    std::cout<<"\n";
    need(total==sl+sh&&swl<=Q&&swh>=Q);
    // Physical rows sharing an exact score have identical real weights
    // and identical normalized centers. If every group has the same mean,
    // any such normalized weighted sum gives exactly that mean.
    for(const auto& group:groups){
        need(group.count>0);
        for(int j=0;j<64;j++)
            if(group.sum[j]*total != out.numerator[j]*group.count)out.common=false;
    }
    out.denominator=total*V;
    Z arith=0;
    for(int j=0;j<64;j++){
        U wy=roundword(out.numerator[j],out.denominator,fp[0]);
        out.proxy+=hex(wy);
        out.y[j]=units(wy,fp[0]);
        arith+=magnitude(out.numerator[j]*D-out.y[j]*out.denominator);
    }
    out.bw=roundword(W,Q*V,fp[0],true);
    out.ba=roundword(arith,out.denominator*D,fp[0],true);
    out.E=units(out.bw,fp[0])+units(out.ba,fp[0]);
    out.W=W;out.arith=arith;
    return out;
}
void deliver(const Shared& h,int mode,bool fallback,unsigned extra){
    // A single, full-decode primary algorithm. No selective or alternate path.
    Vec z{};Z diff=0;std::string actual,expanded;
    Format f=fp[mode];bool same=true;
    for(int i=0;i<64;i++){
        U bits=roundword(h.y[i],D,f);
        const U direct=roundword(h.numerator[i],h.denominator,f);
        if(bits!=direct)same=false;
        actual+=hex(bits,f.bits/8);
        z[i]=units(bits,f);
        U wide=roundword(z[i],D,fp[0]);
        if(z[i]==0 && (bits>>(f.bits-1)))wide|=U(1)<<63;
        expanded+=hex(wide);
        diff+=magnitude(z[i]-h.y[i]);
    }
    U bo=roundword(diff,D,fp[0],true);
    U be=roundword(h.E,D,fp[0],true);
    bool ok=same && box(h.y,z,units(be,fp[0]));
    U bw=h.bw,ba=h.ba;
    std::string tag="R";
    if(!ok && same && h.common && box(h.y,z,units(ba,fp[0]))){
        bw=0;be=ba;ok=true;
    }
    if(!ok && same && extra){
        // Experimental, tagged diagnostics. Round each original exact debit
        // outward AFTER multiplying by 2^extra. No rounded debit is reused.
        U w=h.common?0:roundword(h.W<<extra,Q*V,fp[0],true);
        U a=roundword(h.arith<<extra,h.denominator*D,fp[0],true);
        U e=roundword(units(w,fp[0])+units(a,fp[0]),D,fp[0],true);
        if(box(h.y,z,units(e,fp[0]),extra)){
            tag=extra==5?"F5":"F4";
            bw=w;ba=a;be=e;bo=roundword(diff<<extra,D,fp[0],true);
            ok=true;
        }
    }
    std::string budget=hex(0)+hex(bw)+hex(0)+hex(ba)+hex(bo)+hex(be);
    std::cout<<tag<<" "<<mode<<" "<<int(fallback)<<" "<<int(ok)<<" "<<budget<<" ";
    if(ok)std::cout<<h.proxy<<" "<<expanded<<" "<<actual;
    else std::cout<<"- - -";
    std::cout<<"\n";
}
uint32_t readle(int n){
    uint32_t x=0;
    for(int k=0;k<n;k++){int b=std::cin.get();need(b>=0);x|=uint32_t(b)<<(8*k);}
    return x;
}
void run(bool stored,unsigned extra){
    uint32_t count=readle(4);need(count>0&&count<=100000);
    for(uint32_t i=0;i<count;++i){
        Words raw(stored?16960:64);
        for(auto& v:raw)v=uint16_t(readle(2));
        if(!stored){
            auto n=readle(4);need(n<=65536);
            std::vector<uint8_t> frame(n);
            for(auto& v:frame)v=uint8_t(readle(1));
            raw=lantern_wire::decode(frame,raw);
        }
        need(raw.size()==16960);
        std::cout<<"I "<<i<<" ";
        for(uint16_t w:raw)std::cout<<hex(w,2);
        std::cout<<"\n";
        Shared h=compute(raw);
        for(int f=0;f<3;f++)for(int b=1;b>=0;--b)deliver(h,f,b!=0,extra);
    }
    need(std::cin.get()==-1&&std::cout.good());
}
}
int main(int argc,char** argv){
    try{
        std::ios::sync_with_stdio(false);
        bool stored=false;unsigned extra=0;
        for(int i=1;i<argc;i++){
            std::string arg=argv[i];
            if(arg=="--stored-tests"&&!stored)stored=true;
            else if(arg=="--extra=4"&&!extra)extra=4;
            else if(arg=="--extra=5"&&!extra)extra=5;
            else lantern::need(false);
        }
        lantern::run(stored,extra);
    }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
