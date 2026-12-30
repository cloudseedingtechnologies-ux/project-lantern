#pragma once
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <limits>

// Four pages, six levels, any 1..16 nonnegative additive constraints.
// Exact feasibility for the supplied binary64 numbers, even on the boundary.
// Nothing here replaces the independent check on the reconstructed output.
namespace four {
using U=std::uint64_t;
using Plan=std::array<int,4>;
static_assert(sizeof(double)==8 && std::numeric_limits<double>::is_iec559);
constexpr int bits[6]={0,4,6,8,12,16};
inline int price(int i,int s,const int* ex,bool blocks=false){return blocks && s==2 ? 8 : s==5 && ex[i] ? 12:bits[s];}
inline bool ok(double x){
    U a=std::bit_cast<U>(x);
    return a<(U(2047)<<52) || a==(U(1)<<63); // includes negative zero
}
// Binary64 as m * 2^(s-1074), with a common unit for subnormals.
struct Term {U m; int s;};
inline Term unpack(double x){
    U a=std::bit_cast<U>(x), m=a&((U(1)<<52)-1);
    int e=int((a>>52)&2047);
    return {e?m+(U(1)<<52):m,e?e-1:0};
}
using Wide=std::array<U,34>;  // 2176 bits cover four finite inputs
inline void add(Wide &w, Term x){
    int j=x.s/64; unsigned k=x.s%64;
    __uint128_t a=(__uint128_t(x.m)<<k)+w[j];
    w[j]=U(a);
    while((a>>=64)!=0){++j; a+=w[j]; w[j]=U(a);}
}
inline bool fits(const double *c,double b,const Plan& p){
    Wide w{},cap{};add(cap,unpack(b));
    for(int i=0;i<4;++i)add(w,unpack(c[i*6+p[i]]));
    for(int j=33;j>=0;--j)if(w[j]!=cap[j])return w[j]<cap[j];
    return true;
}
struct Stats {int probes=0, refinements=0;};
struct Pair {int x,y,price;};
inline int pairs(int first, const int *lo,const int *ex,Pair *tab,bool blocks){
    int n=0;
    for(int i=lo[first];i<6;++i)for(int j=lo[first+1];j<6;++j)
        tab[n++]={i,j,price(first,i,ex,blocks)+price(first+1,j,ex,blocks)};
    return n;
}
// Requires C[H][4][6], budgets[H], lo[4], ex[4], out[4]. No aliasing.
// Default ties break lexicographically. Optional slack mode prefers the lowest estimated load.
inline int solve(int H,const double *C,const double *b,const int *lo,const int *ex,int *out,Stats *stats=nullptr,bool slack=false,bool blocks=false){
    if(H<1||H>16||!C||!b||!lo||!ex||!out)return -1;
    for(int i=0;i<4;++i)if(lo[i]<0||lo[i]>5||(ex[i]!=0&&ex[i]!=1))return -2;
    Pair L[36],R[36];
    int nl=pairs(0,lo,ex,L,blocks),nr=pairs(2,lo,ex,R,blocks);
    std::sort(R,R+nr,[](Pair a,Pair d){
        return a.price!=d.price ? a.price<d.price : a.x*6+a.y < d.x*6+d.y;
    });
    U pass[36],sure[36]; U all=(U(1)<<nr)-1;
    std::fill_n(pass,nl,all); std::fill_n(sure,nl,all);
    for(int h=0;h<H;++h){
        if(!ok(b[h]))return -3;
        auto cap=unpack(b[h]);
        U scaled[24];const double* c=C+24*h;
        for(int j=0;j<24;++j){
            if(!ok(c[j]))return -4;
            auto a=unpack(c[j]);
            if(j%6==5&&a.m)return -4;
            // Ignore terms larger than the budget by mapping to a sentinel.
            int d=cap.s-a.s;
            scaled[j]=d<0 ? cap.m+1 : d>=53 ? 0 : a.m>>d;
        }
        struct Row {U value; int id;};
        Row row[36];
        for(int r=0;r<nr;++r)row[r]={scaled[12+R[r].x]+scaled[18+R[r].y],r};
        std::sort(row,row+nr,[](Row a,Row d){return a.value<d.value;});
        U pref[37]={};
        for(int r=0;r<nr;++r)pref[r+1]=pref[r]|(U(1)<<row[r].id);
        auto mask=[&](U v){return pref[std::upper_bound(row,row+nr,v,[](U a,Row d){return a<d.value;})-row];};
        for(int l=0;l<nl;++l)if(pass[l]){
            U t=scaled[L[l].x]+scaled[6+L[l].y];
            if(t>cap.m){pass[l]=sure[l]=0;continue;}
            U rem=cap.m-t;
            pass[l]&=mask(rem);
            // Four floors discard strictly less than four budget units.
            sure[l]&=rem>=4?mask(rem-4):0;
        }
    }
    int best=65; Plan answer{};double best_score=2.;
    for(int i=0;i<nl;++i){
        for(U m=pass[i];m;m&=m-1){
            int j=std::countr_zero(m),cost=L[i].price+R[j].price;
            if(cost>best || (!slack && cost==best))break;
            if(stats)++stats->probes;
            Plan p{L[i].x,L[i].y,R[j].x,R[j].y};
            if(!(sure[i]&(U(1)<<j))){
                if(stats)++stats->refinements;
                bool yes=true;
                for(int h=0;h<H;++h)if(!fits(C+24*h,b[h],p)){yes=false;break;}
                if(!yes)continue;
            }
            if(slack){
                // The tie policy is heuristic. Feasibility and price are already exact.
                double score=0;
                for(int h=0;h<H;++h)if(b[h]>0){
                    double risk=0;
                    for(int k=0;k<4;++k)risk+=C[h*24+k*6+p[k]]/b[h];
                    score=std::max(score,risk);
                }
                if(cost==best && score>=best_score)continue;
                best_score=score;
            }
            best=cost;answer=p;
            if(!slack)break;
        }
    }
    if(best>64)return -5;
    std::copy(answer.begin(),answer.end(),out);return 0;
}
}
