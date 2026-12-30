#include "four.hpp"
#include <iostream>
#include <random>
#include <limits>
using namespace four;
int main(){
    double c[16*24]{},b[16]{};int lo[4]{},ex[4]{},out[4]{};
    auto run=[&]{return solve(1,c,b,lo,ex,out);};
    if(run()!=0||solve(0,c,b,lo,ex,out)>=0||solve(17,c,b,lo,ex,out)>=0||
       solve(1,nullptr,b,lo,ex,out)>=0||solve(1,c,b,lo,ex,nullptr)>=0)return 1;
    for(double bad : {-1.,std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::infinity()}){
        b[0]=bad;if(run()>=0)return 2;b[0]=0.;
        c[0]=bad;if(run()>=0)return 3;c[0]=0.;
    }
    c[5]=1;if(run()>=0)return 4;c[5]=0;
    lo[2]=6;if(run()>=0)return 5;lo[2]=0;
    ex[0]=-1;if(run()>=0)return 6;ex[0]=0;
    for(double x:{1.,std::numeric_limits<double>::max()}){
        c[0]=b[0]=x;c[6]=std::numeric_limits<double>::denorm_min();
        if(run()!=0||out[0]!=0||out[1]!=1)return 7;
    }
    std::mt19937 rng(140004);
    for(int t=0;t<1024;++t){
        int H=1+int(rng()%16);
        for(int k=0;k<4;++k){lo[k]=t%2?int(rng()%6):0;ex[k]=rng()%2;}
        for(int h=0;h<H;++h){
            b[h]=rng()%4000;
            for(int j=0;j<24;++j)c[h*24+j]=(j%6==5)?0:rng()%1024;
        }
        for(int paired=0;paired<=1;++paired){
            auto charge=[&](int j,int l){const int cost[6]={0,4,paired?8:6,8,12,ex[j]?12:16};return cost[l];};
            auto eval=[&](const int* p){
                int total=0;
                for(int j=0;j<4;++j){
                    if(p[j]<lo[j]||p[j]>5)return 99;
                    total+=charge(j,p[j]);
                }
                for(int h=0;h<H;++h){
                    double sum=0;for(int j=0;j<4;++j)sum+=c[24*h+6*j+p[j]];
                    if(sum>b[h])return 99;
                }
                return total;
            };
            int best=99,witness[4]{};
            for(int n=0;n<1296;++n){
                int p[]={n/216,n/36%6,n/6%6,n%6};
                int v=eval(p);
                if(v<best){best=v;std::copy_n(p,4,witness);}
            }
            for(int slack=0;slack<=1;++slack){
                if(solve(H,c,b,lo,ex,out,nullptr,slack,paired)||eval(out)!=best)return 8;
                if(!slack&&!std::equal(out,out+4,witness))return 9;
            }
        }
    }
    std::cout<<"PASS 1024 tables x 2 prices x 2 tie rules, invalid inputs and exponent edges\n";
}
