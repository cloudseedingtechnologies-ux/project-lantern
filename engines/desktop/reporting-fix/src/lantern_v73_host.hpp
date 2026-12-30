#pragma once
// Host-only adapters called by the source patch and exercised on CPU with mock
// responses. They do not choose or modify the delivered vector.
#include "lantern_report.hpp"
#include <cstring>
#include <limits>
#include <locale>
#include <sstream>
#include <stdexcept>

namespace lantern_report {
struct CpuEvents {
  bool fast_attempted=false, fast_ok=false;
  bool refine_attempted=false, refine_ok=false;
  int computed=-1;
  void fast_returned(bool ok) {fast_attempted=true;fast_ok=ok;}
  void start_refinement() {refine_attempted=true;computed=0;}
  void produced_refinement() {computed=1;}
  void accepted_refinement() {refine_ok=true;}
  Trace event(int tier,int fallback,unsigned ok,unsigned poison) const {
    Trace t{tier,fallback,ok!=0,poison!=0,fast_attempted,fast_ok,refine_attempted,refine_ok};
    t.refine_computed=computed;
    t.flags_valid=ok<=1 && poison<=1;
    return t;
  }
};
struct Comparator {
  // An independent CPU comparator may disagree or decline. Its vector is never a target.
  std::size_t available=0,both=0,equal=0;
  void add(bool ok,const double* comparator,bool returned,const double* actual) {
    available+=ok;
    if (ok && returned) {
      ++both;equal+=std::memcmp(comparator,actual,64*sizeof(double))==0;
    }
  }
  std::string json() const {
    return "{\"available\":"+std::to_string(available)+",\"both_returned\":"+
      std::to_string(both)+",\"bitwise_equal\":"+std::to_string(equal)+"}";
  }
};
template<class Output>
Trace two_stage(const Output& o,int cur_poison,int pages,int fallback,const CpuEvents& cpu) {
  Trace t=cpu.event(int(o.tier),fallback,o.certified,o.poisoned);
  t.flags_valid=t.flags_valid && o.tier<=1 && o.total_pages==pages;
  t.total_pages=o.total_pages;t.active_pages=o.active_pages;t.observed_poison=cur_poison;
  return t;
}
template<class Case,class Tier2>
void g1_fp64(Ledger& results,Counts& subset,int number,const Case& ac,int fmt,int fb,
             const Tier2& first,const CpuEvents& cpu,bool returned,const double* z) {
  auto t=cpu.event(2,fb,first.certified,first.poisoned);
  if (first.certified && returned && z && std::memcmp(first.z_deliv,z,64*sizeof(double))!=0)
    t.flags_valid=false;
  results.record({"G1-f64/"+ac.name,number,0,0,fmt,ac.expect_refuse_always},t,
    from_fp64(ac.T,ac.Q.data(),ac.K.data(),ac.V.data()),take(returned,z),&subset);
}
template<class Case,class Output>
void g1_bf16(Ledger& results,Counts& subset,int number,const Case& ac,int fmt,
             const Output& o,int cur_poison,int pages) {
  results.record({"G1-bf16/"+ac.name,number,0,0,fmt,ac.expect_refuse},
    two_stage(o,cur_poison,pages,-1,CpuEvents{}),
    from_bf16(ac.T,ac.Q.data(),ac.K.data(),ac.V.data()),take(o.certified!=0,o.z_deliv),&subset);
}
// RKV1 files have a pre-scaled query. Hash before any staging or widening.
inline bool header_ok(const std::uint32_t* hdr,std::uint64_t size) {
  const std::uint64_t t=hdr[0],hq=hdr[1],hk=hdr[2],d=hdr[3],sink=hdr[5],p=hdr[6];
  // Current real-mode allocations require at least one cold page. The shared
  // stage array holds 520 pages and the second grid dimension is at most 65535.
  if (d!=64 || sink!=4 || t<132 || p!=(t-4)/128 || p>520 || !hq || hq>65535 || !hk || hq%hk)
    return false;
  return size==32+128*(hq+2*t*hk);
}
template<class File>
std::string rkv_hash(const File& r) {
  std::uint32_t hdr[]={r.T,r.H_q,r.H_kv,r.D,r.layer_idx,r.sink,r.cold_pages};
  return sha256_parts({{"RKV1",4},{hdr,sizeof(hdr)},{r.Q_bf16.data(),2*r.Q_bf16.size()},
                      {r.K_bf16.data(),2*r.K_bf16.size()},{r.V_bf16.data(),2*r.V_bf16.size()}});
}
template<class File>
Head rkv_head(const File& r,int h,int hk) {
  if (!r.H_kv || !r.H_q || r.H_q%r.H_kv || h<0 || unsigned(h)>=r.H_q ||
      int(unsigned(h)/(r.H_q/r.H_kv))!=hk || r.D!=64 || r.T<4 ||
      r.Q_bf16.size()!=std::size_t(r.H_q)*64 ||
      r.K_bf16.size()!=std::size_t(r.T)*r.H_kv*64 || r.V_bf16.size()!=r.K_bf16.size())
    throw std::invalid_argument("invalid head mapping or storage");
  const auto base=std::size_t(hk)*r.T*width;
  return from_bf16(int(r.T),r.Q_bf16.data()+std::size_t(h)*width,
    r.K_bf16.data()+base,r.V_bf16.data()+base);
}
template<class File,class Output>
void real_head(Ledger& results,Counts& subset,int number,const std::string& filename,
               const File& r,int h,int hk,int fmt,const Output& o,int cur_poison,int active_bits,
               const CpuEvents& cpu,bool cpu_returned,const double* cpu_z) {
  auto t=two_stage(o,cur_poison,int(r.cold_pages),1,cpu);
  t.observed_active=active_bits;
  if (active_bits<0) t.flags_valid=false;
  if (o.certified && cpu_returned) t.flags_valid=false;
  const Answer a=o.certified?take(true,o.z_deliv):take(cpu_returned,cpu_z);
  results.record({filename+"/layer-"+std::to_string(r.layer_idx),number,h,hk,fmt,false},
    t,rkv_head(r,h,hk),a,&subset);
}
inline bool format_argument(const std::string& s,int& mode) {
  if (s.size()!=1 || s[0]<'0' || s[0]>'2') return false;
  mode=s[0]-'0';return true;
}
inline int finish_g1(const std::string& path,const std::string& gpu,const Ledger& ledger,
                     const Counts& fp,const Counts& bf,const Comparator& compare,
                     std::size_t cases,std::size_t attacks) {
  if (!cases || !attacks || fp.requests!=cases*6 || bf.requests!=attacks*3 ||
      ledger.counts().requests!=fp.requests+bf.requests) return 2;
  const auto report="{\"mode\":\"g1-v72.3-report-1\",\"gpu\":"+quote(gpu)+
    ",\"fp64\":"+fp.json()+",\"bf16\":"+bf.json()+",\"comparator\":"+compare.json()+
    ",\"report\":"+ledger.json()+"}\n";
  if (!save_new(path,report)) return 2;
  return ledger.counts().result();
}
struct FileStats {
  std::string name,digest;
  int tokens,q_heads,kv_heads,pages,batch,stage0,stage1;
  double seal_ms,skip,phys_skip,entropy,sink,dense_p50,router_p50,speedup;
  std::string json(const Counts& counts) const {
    if (q_heads<=0 || counts.requests!=std::size_t(q_heads))
      throw std::invalid_argument("incomplete file report");
    std::ostringstream out;out.imbue(std::locale::classic());
    out<<"{\"file\":"<<quote(name)<<",\"file_sha256\":"<<quote(digest)
       <<",\"T\":"<<tokens<<",\"H_q\":"<<q_heads<<",\"H_kv\":"<<kv_heads
       <<",\"cold_pages\":"<<pages<<",\"B_seq\":"<<batch
       <<",\"seal_ms\":"<<finite_number(seal_ms)
       <<",\"s0_reported\":"<<stage0<<",\"s1_reported\":"<<stage1
       <<",\"per_head_skip_pct\":"<<finite_number(skip)
       <<",\"phys_gqa_kv_skip_pct\":"<<finite_number(phys_skip)
       <<",\"approx_mean_entropy_bits\":"<<finite_number(entropy)
       <<",\"approx_mean_sink_mass\":"<<finite_number(sink)
       <<",\"hbm_dense_fast_bf16_p50_ms\":"<<(batch?finite_number(dense_p50):"null")
       <<",\"hbm_v72_3_v3_p50_ms\":"<<(batch?finite_number(router_p50):"null")
       <<",\"hbm_speedup_vs_fast_dense\":"<<(batch?finite_number(speedup):"null")
       <<",\"counts\":"<<counts.json()<<"}";
    return out.str();
  }
};
inline int finish_real(const std::string& path,const std::string& gpu,int fmt,int batch,
                       const std::vector<std::string>& files,std::size_t expected_files,
                       std::size_t expected_heads,double skip,double phys,const Ledger& ledger) {
  if (files.empty() || files.size()!=expected_files || expected_heads!=ledger.counts().requests ||
      !expected_heads || fmt<0 || fmt>2) return 2;
  std::ostringstream out;out.imbue(std::locale::classic());
  out<<"{\"mode\":\"real-llm-v72.3-report-1\",\"gpu\":"<<quote(gpu)
     <<",\"deliv_fmt\":"<<fmt<<",\"bench_batch_seqs\":"<<batch<<",\"files\":[";
  for (std::size_t i=0;i<files.size();++i) out<<(i?",":"")<<files[i];
  out<<"],\"overall_per_head_skip_pct\":"<<finite_number(skip)
     <<",\"overall_phys_gqa_kv_skip_pct\":"<<finite_number(phys)
     <<",\"report\":"<<ledger.json()<<"}\n";
  if (!save_new(path,out.str())) return 2;
  return ledger.counts().result();
}
} // namespace lantern_report
