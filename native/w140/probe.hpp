#pragma once
#include "four.hpp"
struct Probe {
    enum Mode {Exact, FullOracle, Witness, Original};
    Mode mode=Exact;
    bool scout=false, slack=false, blocks=false;
    int *landscape=nullptr;
    int evaluated=0, accepted=0, best=65;
    four::Plan winner{};
    int choose(int H,int P,const double* C,const double* b,const int* lo,
               const int* ex,int* out,int reps,bool two){
        if(P!=4)return -1;
        if(mode==FullOracle)std::fill_n(out,4,5);
        else if(mode==Witness)std::copy(winner.begin(),winner.end(),out);
        else if(mode==Original)return qforge_w139_v65::plan_progressive_bounded_2page_exchange_v65(H,P,C,b,lo,ex,out,reps,two);
        else return four::solve(H,C,b,lo,ex,out,nullptr,slack,blocks);
        return 0;
    }
};
