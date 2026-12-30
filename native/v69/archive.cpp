// Frozen V66 and two generated builds. Trusted fixture only.
#include "base/native.cpp"
#include "vec.cpp"
#include "lut.cpp"
#include "fast.cpp"
#include <random>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <cstdio>
using namespace score69;
using Bytes=std::vector<uint8_t>;
void check(bool ok){if(!ok)throw std::runtime_error("archive mismatch");}
template<class U> void read(std::ifstream& f,U*p,size_t n){check(bool(f.read(reinterpret_cast<char*>(p),sizeof(U)*n)));}
template<class T> inline void observe(T* p) {asm volatile("" : : "g"(p) : "memory");}
template<class F> double timeit(F& f){
    auto t=std::chrono::steady_clock::now();
    f();
    return std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-t).count();
}
template<class F,class G> void pairs(unsigned id,unsigned m,unsigned h,const char* what,F fa,G fb){
    fa();fb();
    for(unsigned it=0;it<21;it++){
        double a,b;
        if((it+id)&1){a=timeit(fa);b=timeit(fb);}else{b=timeit(fb);a=timeit(fa);}
        std::printf("%u,%u,%u,%s,%u,%.3f,%.3f\n",id,m,h,what,it,a,b);
    }
}
__attribute__((noinline)) void scalar(const W* k,unsigned n,const S*q,unsigned g,I*o){
    for(unsigned h=0;h<g;h++){
        const S*x=q+64*h;
        for(unsigned j=0;j<64;j++)check(x[j]>-(S(1)<<45)&&x[j]<(S(1)<<45));
        for(unsigned r=0;r<n;r++){
            auto row=k+64*r; I a=0,b=0,c=0,d=0;
            for(unsigned j=0;j<64;j+=4){
                a+=I(lanternlut::bf(row[j]))*x[j];
                b+=I(lanternlut::bf(row[j+1]))*x[j+1];
                c+=I(lanternlut::bf(row[j+2]))*x[j+2];
                d+=I(lanternlut::bf(row[j+3]))*x[j+3];
            }
            o[h*n+r]=a+b+c+d;
        }
    }
}
__attribute__((noinline)) void expref(const I* z,unsigned n,lantern::Pair* out){
    for(unsigned i=0;i<n;i++)out[i]=lantern::exp66(z[i]);
}
__attribute__((noinline)) void expfast(const I* z,unsigned n,lanternfast::Pair* out){
    for(unsigned i=0;i<n;i++)out[i]=lanternfast::exp66(z[i]);
}
void stress_exp(){
    using U=unsigned __int128;
    std::mt19937_64 rng(69);
    check(lanternfast::Table69{}.eligible);
    unsigned count=0;
    auto test=[&](U x){
        auto a=lantern::exp66(x);auto b=lanternfast::exp66(x);
        check(a.l==b.l&&a.h==b.h);count++;
    };
    for(unsigned i=0;i<=76;i++){
        U t=U(1)<<i;test(t-1);test(t);test(t+1);
    }
    test(~U(0));
    for(unsigned d=0;d<4096;d++)for(int i=0;i<12;i++)test(U(d)<<(6*i));
    for(int i=0;i<150000;i++){
        U gap=(U(rng()&4095)<<64)|rng();
        test(gap);test(gap>>18<<18);
    }
    std::fprintf(stderr,"PASS %u boundary, adjacent digit and seeded exp interval pairs\n",count);
}
int main(int argc,char**){
    stress_exp();
    unsigned eligible=0;
    std::ifstream f("base/test.dat",std::ios::binary);
    unsigned heads=0, cases=0, scores=0, blocks[2]{};
    std::puts("frame,codec,heads,test,rep,lut_us,vec_us");
    for(unsigned id=0;id<36;id++){
        uint32_t spec[4];read(f,spec,4);
        auto [m,bytes,n,h]=spec;
        check(m==1+id%2&&bytes==(22+m)*4096&&n<=64&&(h==1||h==3));
        unsigned rows=n+512;
        Bytes buf(bytes);
        std::vector<W> k(rows*64),v(n*64);
        std::vector<S> q(h*64),x(q.size()),y(q.size()),z(q.size());
        read(f,buf.data(),bytes);read(f,k.data(),n*64);read(f,v.data(),n*64);read(f,q.data(),q.size());
        auto len=lantern::get<uint32_t>(buf.data()+4);
        check(len+1752<bytes);
        check((m==1?rdecode:unpack3)(buf.data()+1752,len,k.data()+n*64)==0);
        std::vector<I> a(rows*h),b(rows*h);
        auto plain=[&](){scalar(k.data(),rows,q.data(),h,a.data());observe(a.data());};
        auto simd=[&](){check((h==1?score<1>:score<3>)(k.data(),rows,q.data(),b.data(),rows));observe(b.data());};
        plain();simd();check(a==b);
        for(unsigned u=0;u<h;u++)for(unsigned r=0;r<rows;r++){
            I t=0;for(unsigned j=0;j<64;j++)t+=I(lantern::bf(k[r*64+j]))*q[u*64+j];
            check(a[u*rows+r]==t);scores++;
        }
        if(argc>1)pairs(id,m,h,"score",plain,simd);
        std::vector<I> gaps(rows*h);
        for(unsigned u=0;u<h;u++){
            auto it=a.begin()+u*rows;I mx=*std::max_element(it,it+rows);
            for(unsigned r=0;r<rows;r++){
                I gap=mx-it[r];gaps[u*rows+r]=gap;
                if(gap<(I(64)<<70) && !(gap&((1<<18)-1)))eligible++;
            }
        }
        std::vector<lantern::Pair> e1(gaps.size());
        std::vector<lanternfast::Pair> e2(gaps.size());
        auto origExp=[&](){expref(gaps.data(),gaps.size(),e1.data());observe(e1.data());};
        auto newExp=[&](){expfast(gaps.data(),gaps.size(),e2.data());observe(e2.data());};
        origExp();newExp();
        for(unsigned j=0;j<gaps.size();j++)check(e1[j].l==e2[j].l&&e1[j].h==e2[j].h);
        if(argc>1)pairs(id,m,h,"exp",origExp,newExp);
        for(unsigned tau:{5,10,15}){
            std::array<uint32_t,7> i{},j{},l{};
            auto gate=[&](auto fn,auto& out,auto& rep){
                check(fn(buf.data(),bytes,m,k.data(),v.data(),n,q.data(),h,tau,out.data(),rep.data())==0);
                observe(out.data());observe(rep.data());};
            auto baseL=[&](){gate(gate66lut,y,j);};
            auto baseV=[&](){gate(gate66vec,z,l);};
            gate(gate66,x,i);baseL();baseV();
            check(x==y&&x==z&&i==j&&i==l);heads+=h;cases++;blocks[m-1]+=i[6];
            if(argc>1&&tau==10)pairs(id,m,h,"reader_score",baseL,baseV);
            check(x==y&&x==z&&i==j&&i==l);
            auto baseF=[&](){gate(gate66fast,z,l);};
            baseF();check(x==z&&i==l);
            if(argc>1&&tau==10)pairs(id,m,h,"reader_both",baseL,baseF);
            check(x==y&&x==z&&i==j&&i==l);
        }
    }
    std::fprintf(stderr,"PASS %u archived exp pairs, %u eligible for fused prefix\n",scores,eligible);
    check(f.peek()==EOF&&cases==108&&heads==216&&blocks[0]==831);
    std::fprintf(stderr,"PASS %u Q70 scores, %u cases / %u heads, Q45 output and all 7 counters identical, rANS / Palette %u / %u blocks\n",scores,cases,heads,blocks[0],blocks[1]);
}
