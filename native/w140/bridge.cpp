#include <span>
#include "instrumented.hpp"
using namespace qforge_w139_v65;
extern "C" int plan(int method,int h,const double *C,const double*b,const int*lo,const int*ex,int*out,int*count){
    if(method==0)return plan_progressive_bounded_2page_exchange_v65(h,4,C,b,lo,ex,out,1,true);
    four::Stats stats;
    int r=four::solve(h,C,b,lo,ex,out,&stats);count[0]=stats.probes;count[1]=stats.refinements;return r;
}
using Packets=std::vector<std::vector<uint8_t>>;
extern "C" Packets* seal(int T,const float*k,const float*v){
    auto p=new Packets;
    if(!seal_progressive_wire_packets_outward_v65(T,4,4,k,v,*p)){delete p;return nullptr;}
    return p;
}
extern "C" void release(Packets *p){delete p;}
extern "C" int run(const Packets* p,int h,const float*q,double tau,double ratio,int m,int *log,double*y){
    ProgressiveWireLinkV65 link(*p);
    Probe trace;
    if(m==2||m==4)trace.mode=Probe::Original;
    trace.blocks=(m==7||m==8);trace.scout=(m==4||m==6||m==8);trace.slack=(m==5||m==6||trace.blocks);
    trace.landscape=log+12;
    if(m==3)trace.mode=Probe::FullOracle;
    auto r=m==0 ? route_progressive_packets_outward_v65(link,h,4,q,tau,ratio,true)
        : experiment(trace,link,h,4,q,tau,ratio,true);
    if(!r.ok)return -1;
    if(m==3){
        const int full=int(r.transferred_bytes);
        int cost=0;
        for(int i=0;i<4;++i)for(int j=1;j<=5;++j)cost+=int((*p)[2+7*i+j].size());
        trace.mode=Probe::Witness;
        ProgressiveWireLinkV65 check(*p);
        r=experiment(trace,check,h,4,q,tau,ratio,true);
        if(!r.ok || r.rescues || int(r.transferred_bytes)!=full-cost+1024*trace.best)return -2;
        log[10]=trace.evaluated;log[11]=trace.accepted;
    }
    log[0]=int(r.transferred_bytes);log[1]=int(r.rescues);
    std::copy_n(r.first_bits.data(),4,log+2);
    std::copy_n(r.final_bits.data(),4,log+6);
    std::copy(r.output_y.begin(),r.output_y.end(),y);
    return 0;
}
// Optional timing. Only time the in-memory route, excluding link construction,
// offline enumeration, sealing and Python. Per-call counters are checked in Python.
extern "C" void lengths(Packets *p,int *sizes){
    for(size_t i=0;i<p->size();++i)sizes[i]=int((*p)[i].size());
}
extern "C" long long timed(Packets *p,int h,const float*q,double tau,double ratio,int m,int expected){
    using clock=std::chrono::steady_clock;
    ProgressiveWireLinkV65 link(*p);
    Probe trace;trace.blocks=(m==7||m==8);trace.scout=(m==4||m==6||m==8);trace.slack=(m==6||trace.blocks);
    if(m==4||m==2)trace.mode=Probe::Original;
    auto start=clock::now();
    auto r=m==0?route_progressive_packets_outward_v65(link,h,4,q,tau,ratio,true):
         experiment(trace,link,h,4,q,tau,ratio,true);
    auto end=clock::now();
    if(!r.ok || int(r.transferred_bytes)!=expected)return -1;
    return std::chrono::duration_cast<std::chrono::nanoseconds>(end-start).count();
}
