// CPU-only event, policy, format, head mapping and persistence tests.
// Every reported route in this program is deliberately synthetic.
#include "mock.hpp"
#include <limits>
#include <iterator>
#include <fstream>
#include <algorithm>

namespace {
std::string readback(const std::string& path) {
  std::ifstream in(path,std::ios::binary);
  ensure(bool(in),"readback");
  return std::string(std::istreambuf_iterator<char>(in),std::istreambuf_iterator<char>());
}
Real file(int hq,int hk) {
  Real r;r.H_q=hq;r.H_kv=hk;
  r.Q_bf16.assign(64*hq,0);r.K_bf16.assign(132*64*hk,0);r.V_bf16.assign(132*64*hk,0);
  for (int h=0;h<hq;++h) r.Q_bf16[h*64+h%64]=bf(float(h+1));
  for (int h=0;h<hk;++h)
    for (int t=0;t<132;++t) r.V_bf16[(132*h+t)*64+63]=bf(float(h+1));
  return r;
}
// Three populations have identical legacy Tier 2 counts when all 15 attempts
// either return fast or exhaust both methods without an accepted refinement.
void fallback(const std::string& dir,int scenario) {
  const auto r=file(20,4);
  lr::Ledger log;lr::Counts counts;
  const std::string fname="mock \"GQA\"\\file\n.rkv";
  for (int h=0;h<20;++h) {
    const int hk=h/5;
    lr::CpuEvents ev;Initial out;
    double z[64]{};
    bool cpu_ok=false;
    if (h<5) {
      out.certified=1;out.tier=std::uint8_t(h%2);out.active_pages=h%2;
      out.z_deliv[63]=float(hk+1);
    } else {
      bool fast=scenario==0 || (scenario>=2 && h<10);
      bool refine=scenario==2 && h>=10 && h<15;
      ev.fast_returned(fast);
      if (!fast) {
        if (refine) approve(ev);
        else decline(ev,h%2==0);
      }
      cpu_ok=fast || refine;
      // No consumer may inspect these intentionally bad slots after a decline.
      z[63]=cpu_ok?double(hk+1):std::numeric_limits<double>::quiet_NaN();
      if (scenario==3 && h==5) z[63]=0.0;
    }
    lr::real_head(log,counts,0,fname,r,h,hk,2,out,0,out.active_pages,ev,cpu_ok,z);
  }
  const int nf=scenario==0?15:scenario==1?0:5, nr=scenario==2?5:0;
  ensure(counts.requests==20 && counts.initial_returns==5 && counts.fast_attempts==15 &&
         counts.fast_returns==unsigned(nf) && counts.refinement_attempts==unsigned(15-nf) &&
         counts.refinement_returns==unsigned(nr) && counts.refused==unsigned(15-nf-nr) &&
         counts.delivered==unsigned(5+nf+nr) && counts.inaccurate==unsigned(scenario==3) &&
         !counts.invalid && !counts.held && counts.json()==log.counts().json(),"fallback accounting");
  const lr::FileStats stats{fname,lr::rkv_hash(r),132,20,4,1,0,3,2,0,15,20,
    std::numeric_limits<double>::quiet_NaN(),0,0,0,0};
  const std::vector<std::string> files{stats.json(counts)};
  const auto path=dir+"/fallback-"+std::to_string(scenario)+".json";
  ensure(lr::finish_real(path,"synthetic only",2,0,files,1,20,15,20,log)==counts.result(),"file save");
  const auto old=readback(path);
  ensure(!lr::save_new(path,"overwrite") && readback(path)==old,"output reused");
  ensure(lr::finish_real(dir+"/blocked.json","mock",2,0,files,2,20,0,0,log)==2,"incomplete files");
  ensure(lr::finish_real(dir+"/blocked.json","mock",2,0,files,1,21,0,0,log)==2,"incomplete requests");
  ensure(counts.result()==(scenario==0?0:scenario==3?1:3),"route exit");
}
void g1(const std::string& dir) {
  lr::Ledger ledger;lr::Counts fp,bf16;lr::Comparator compare;
  for (int i=0;i<4;++i) {
    Case<Word> b("case-"+std::to_string(i));Case<double> a(b.name);
    b.Q[0]=bf(1);
    if (i==0) for (int t=0;t<132;++t) b.V[t*64]=bf(1);
    if (i==1) {b.K[0]=bf(-712);b.V[0]=bf(1048576);}
    if (i==2) {b.V[0]=bf(1);b.V[64]=bf(-1);}
    if (i==3) b.K[131*64+63]=0x7fc0;
    b.expect_refuse=a.expect_refuse_always=i>=2;
    expand(b.Q,a.Q);expand(b.K,a.K);expand(b.V,a.V);
    for (int fmt=0;fmt<3;++fmt) {
      for (int fb:{0,1}) {
        Tier2 out;
        out.certified=i==0 || (i==1 && fmt<2) || (i==2 && !fb && !fmt);
        out.poisoned=i==3;
        out.z_deliv[0]=i==0?1:0;
        lr::CpuEvents ev;
        if (!out.certified && fb) {
          if (i==1) approve(ev);
          else decline(ev,i==2);
        }
        const bool returned=out.certified || ev.refine_ok;
        const double* z=returned?out.z_deliv:nullptr;
        double wrong_comparator[64]{};
        compare.add(i==1 || (i==0 && fb),wrong_comparator,returned,z);
        lr::g1_fp64(ledger,fp,i,a,fmt,fb,out,ev,returned,z);
      }
      Initial o;
      o.poisoned=i==3;
      o.certified=i<2 || (i==2 && fmt==2);
      o.z_deliv[0]=i==0?1.f:0.f;
      lr::g1_bf16(ledger,bf16,i+4,b,fmt,o,o.poisoned,1);
    }
  }
  const auto& c=ledger.counts();
  ensure(c.requests==36 && c.delivered==19 && c.accurate==11 && c.inaccurate==8 &&
         c.refused==17 && c.required_refusals==18 && c.mandatory_refused==16 &&
         c.nonmandatory_refusals==1 && c.policy_failures==2 && c.violations==10 &&
         !c.held && !c.invalid && c.refinement_attempts==7 && c.refinement_returns==1,"G1");
  ensure(compare.available==9 && compare.both==8 && compare.equal==5,"comparator");
  ensure(lr::finish_g1(dir+"/g1.json","synthetic only",ledger,fp,bf16,compare,4,4)==1,"g1 save");
  ensure(lr::finish_g1(dir+"/blocked.json","mock",ledger,fp,bf16,compare,5,4)==2,"g1 scope");
}
void invalid(const std::string& dir) {
  const auto r=file(1,1);
  lr::Ledger log;lr::Counts c;
  Initial good;good.certified=1;good.z_deliv[63]=1;
  for (int i=0;i<13;++i) {
    auto o=good;int poison=0,active=1;bool returned=false;lr::CpuEvents ev;
    switch (i) {
      case 0: o.certified=2;break;
      case 1: o.tier=3;break;
      case 2: o.poisoned=1;poison=1;break;
      case 3: poison=1;break;
      case 4: o.total_pages=2;break;
      case 5: o.active_pages=2;break;
      case 6: o.tier=0;break;
      case 7: active=0;break;
      case 8: ev.fast_returned(true);returned=true;break;
      case 9: o.certified=0;ev.fast_ok=true;break;
      case 10: o.certified=0;ev.fast_returned(false);ev.start_refinement();ev.accepted_refinement();break;
      case 11: o.certified=0;ev.fast_returned(false);break;
      case 12: o.certified=0;ev.fast_returned(true);break;
    }
    lr::real_head(log,c,i,"mock",r,0,0,2,o,poison,active,ev,returned,nullptr);
  }
  ensure(c.invalid==13 && c.invalid_traces==13 && c.invalid_delivered==9 &&
         c.invalid_undelivered==4 && !c.refused && !c.fast_attempts && !c.fast_returns &&
         !c.refinement_returns && !c.initial_returns && c.result()==2,"invalid traces");
  ensure(lr::save_new(dir+"/invalid.json",log.json()+"\n"),"invalid output");
  bool failed=false;
  try {lr::real_head(log,c,0,"other",r,0,0,2,good,0,1,{},false,nullptr);}
  catch(const std::invalid_argument&) {failed=true;}
  ensure(failed && c.requests==13,"duplicate identity");
  failed=false;
  try {lr::rkv_head(r,0,1);} catch(const std::invalid_argument&) {failed=true;}
  ensure(failed,"incorrect kv pairing");
  failed=false;
  try {lr::take(true,static_cast<const double*>(nullptr));} catch(const std::invalid_argument&) {failed=true;}
  ensure(failed && lr::Counts{}.result()==2,"empty reports");
  const auto head=lr::rkv_head(r,0,0);
  const auto binary=lr::take(true,good.z_deliv);
  ensure(lr::assess(head,3,binary).status==lr::State::Invalid,"bad format");
  lr::Ledger invalid_event;
  auto trace=lr::two_stage(good,0,1,0,{});
  trace.fast_attempted=true;
  ensure(invalid_event.record({"OFF",0,0,0,0,false},trace,head,binary).status==lr::State::Invalid,"OFF event");
  lr::Ledger policy;
  auto ok=lr::two_stage(good,0,1,-1,{});
  good.z_deliv[63]=0;
  policy.record({"overlap",0,0,0,0,true},ok,head,lr::take(true,good.z_deliv));
  ensure(policy.counts().policy_failures==1 && policy.counts().inaccurate==1 &&
         policy.counts().violations==1,"double-counted violation");
}
void geometry() {
  std::uint32_t h[7]={132,20,4,64,7,4,1};
  const std::uint64_t n=32+128*(20+2*132*4);
  ensure(lr::header_ok(h,n) && !lr::header_ok(h,n+1) && !lr::header_ok(h,n-1),"file framing");
  for (int i:{0,1,2,3,5,6}) {
    auto saved=h[i];h[i]=0;
    ensure(!lr::header_ok(h,n),"RKV1 header");
    h[i]=saved;
  }
  h[0]=131;h[6]=0;
  ensure(!lr::header_ok(h,32+128*(20+2*131*4)),"no cold page");
  h[0]=132;h[6]=1;h[1]=65536;
  ensure(!lr::header_ok(h,32+128*(65536+2*132*4)),"launch dimension");
  int m=0;
  for (auto s:{"","b","11","-1"," 2","3","1.0","02"}) ensure(!lr::format_argument(s,m),"format syntax");
  for (int i=0;i<3;++i) ensure(lr::format_argument(std::to_string(i),m) && m==i,"format parser");
}
void edges() {
  for (int n:{96,97,132,300}) {
    std::vector<double> q(64),k(n*64),v(n*64),z(64);
    q[0]=1;
    for (int i=0;i<n;++i) {k[64*i]=i;v[64*i+63]=10;}
    auto h=lr::from_fp64(n,q.data(),k.data(),v.data());
    for (double d:{9.,11.}) {
      for (int delta:{-1,0,1}) {
        z[63]=delta?std::nextafter(d,delta==1?2*d:0.):d;
        const auto result=lr::assess(h,0,lr::take(true,z.data()));
        const bool accept=(d==9 ? delta>=0 : delta<=0);
        ensure(result.status==(accept?lr::State::Pass:lr::State::Fail),"adjacent boundary");
      }
    }
  }
}
} // namespace
int main(int argc,char** argv) {
  try {
    ensure(argc==2,"usage: events NEW_DIR");
    const std::string dir=argv[1];
    for (int scenario=0;scenario<4;++scenario) fallback(dir,scenario);
    g1(dir);invalid(dir);geometry();edges();
    ensure(!std::ifstream(dir+"/blocked.json"),"incomplete report was written");
    std::cout<<"4 fallback scenarios, 36 G1 calls, 13 inconsistent traces, 24 adjacent boundaries, "
                "metadata, output reuse and policy controls verified.\n";
    return 0;
  } catch(const std::exception& e) {std::cerr<<e.what()<<"\n";return 64;}
}
