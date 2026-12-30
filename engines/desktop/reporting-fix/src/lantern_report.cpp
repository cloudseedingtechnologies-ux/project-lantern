// Evidence and event accounting for the CPU referee. Linux, little-endian.
#include "lantern_report.hpp"
#include <openssl/evp.h>
#include <fcntl.h>
#include <unistd.h>
#include <algorithm>
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <iomanip>
#include <limits>
#include <locale>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <tuple>

namespace lantern_report {
namespace {
constexpr char hex[]="0123456789abcdef";
std::string tohex(const void* data,std::size_t n) {
  const auto* p=static_cast<const unsigned char*>(data);
  std::string out(2*n,'0');
  for (std::size_t i=0;i<n;++i) {
    out[2*i]=hex[p[i]>>4];out[2*i+1]=hex[p[i]&15];
  }
  return out;
}
class Digest {
  std::unique_ptr<EVP_MD_CTX,decltype(&EVP_MD_CTX_free)> ctx_{EVP_MD_CTX_new(),&EVP_MD_CTX_free};
public:
  Digest() {
    if (!ctx_ || EVP_DigestInit_ex(ctx_.get(),EVP_sha256(),nullptr)!=1)
      throw std::runtime_error("SHA-256 initialization failed");
  }
  void add(const void* bytes,std::size_t n) {
    if (n && (!bytes || EVP_DigestUpdate(ctx_.get(),bytes,n)!=1))
      throw std::runtime_error("SHA-256 update failed");
  }
  std::string finish() {
    unsigned char hash[EVP_MAX_MD_SIZE];
    unsigned len=0;
    if (EVP_DigestFinal_ex(ctx_.get(),hash,&len)!=1 || len!=32)
      throw std::runtime_error("SHA-256 finalization failed");
    return tohex(hash,len);
  }
};
std::string hash_head(const Head& h) {
  const std::uint16_t one=1;
  if (*reinterpret_cast<const unsigned char*>(&one)!=1) throw std::runtime_error("little-endian required");
  if (!h.query || !h.keys || !h.values || h.tokens<=0) return {};
  Digest digest;
  const std::size_t row=width*(h.bf16?sizeof(std::uint16_t):sizeof(double));
  digest.add(h.query,row);digest.add(h.keys,row*h.tokens);digest.add(h.values,row*h.tokens);
  return digest.finish();
}
const char* boolean(bool b) {return b ? "true" : "false";}
const char* mode(int f) {return f==0 ? "FP64" : f==1 ? "FP32" : f==2 ? "BF16" : "UNKNOWN";}
std::string optional(const std::string& x) {return x.empty()?"null":quote(x);}
bool valid(const Trace& t,const Answer& a) {
  if (t.initial_tier< -1 || t.initial_tier>2 || t.fallback< -1 || t.fallback>1) return false;
  if (!t.flags_valid) return false;
  if (t.refine_attempted) {
    if (t.refine_computed<0 || t.refine_computed>1 || (t.refine_ok && !t.refine_computed)) return false;
  } else if (t.refine_computed!=-1) return false;
  if (t.initial_tier==0 || t.initial_tier==1) {
    if (t.active_pages<0 || t.active_pages>t.total_pages) return false;
    if (t.observed_poison!=int(t.poisoned)) return false;
    if (t.initial_tier==0 && t.active_pages!=0) return false;
    if (t.observed_active< -1 || t.observed_active>t.total_pages) return false;
    if (t.observed_active>=0 && !t.poisoned && t.observed_active!=t.active_pages) return false;
  } else if (t.active_pages!=-1 || t.total_pages!=-1 || t.observed_poison!=-1 || t.observed_active!=-1) return false;
  const bool cpu=t.fast_attempted||t.fast_ok||t.refine_attempted||t.refine_ok;
  // Historical returns have no stage event information. Never invent a route.
  if (t.initial_tier==-1) return !t.initial_ok && !t.poisoned && !cpu;
  if (t.initial_ok && (t.poisoned || cpu)) return false;
  if (t.fallback==0 && cpu) return false;
  if (t.fast_ok && (!t.fast_attempted || t.refine_attempted)) return false;
  if (t.refine_ok && !t.refine_attempted) return false;
  if (t.initial_tier==2) {
    if (t.fast_attempted || t.fallback<0) return false;
    if (t.refine_attempted!=(!t.initial_ok && t.fallback==1)) return false;
  } else {
    if (t.fast_attempted!=(!t.initial_ok && t.fallback==1)) return false;
    if (t.refine_attempted!=(t.fast_attempted && !t.fast_ok)) return false;
  }
  if (a.delivered!=(t.initial_ok || t.fast_ok || t.refine_ok)) return false;
  if (a.delivered && a.from_float!=(t.initial_ok && t.initial_tier<2)) return false;
  return true;
}
const char* route(const Trace& t,bool returned) {
  if (!returned) return "REFUSED";
  if (t.initial_tier==-1) return "ARCHIVE";
  if (t.fast_ok) return "CPU_FAST";
  if (t.refine_ok) return "CPU_REFINEMENT";
  return t.initial_tier==0?"GPU_STAGE0":t.initial_tier==1?"GPU_STAGE1":"GPU_TIER2";
}
} // namespace

std::string sha256(const void* data,std::size_t n) {
  Digest d;d.add(data,n);return d.finish();
}
std::string sha256_parts(std::initializer_list<std::pair<const void*,std::size_t>> parts) {
  Digest d;
  for (const auto& part:parts) d.add(part.first,part.second);
  return d.finish();
}
std::string quote(const std::string& s) {
  // Treat host case names and basenames as byte strings. Preserve arbitrary bytes.
  std::string out="\"";
  for (unsigned char c:s) {
    if (c=='"' || c=='\\') {out+='\\';out+=char(c);}
    else if (c>=32 && c<127) out+=char(c);
    else {out+="\\u00";out+=hex[c>>4];out+=hex[c&15];}
  }
  return out+'"';
}
std::string finite_number(double x) {
  if (!std::isfinite(x)) return "null";
  std::ostringstream out;out.imbue(std::locale::classic());
  out<<std::setprecision(std::numeric_limits<double>::max_digits10)<<x;
  return out.str();
}
void Counts::add(const Vote& v,const Request& r,const Trace& t,bool returned,bool trace_ok) {
  ++requests;delivered+=returned;refused+=v.status==State::Refusal;
  accurate+=v.status==State::Pass;inaccurate+=v.status==State::Fail;
  held+=v.status==State::Hold;invalid+=v.status==State::Invalid;
  invalid_delivered+=v.status==State::Invalid && returned;
  invalid_undelivered+=v.status==State::Invalid && !returned;
  required_refusals+=r.must_refuse;mandatory_refused+=r.must_refuse && v.status==State::Refusal;
  nonmandatory_refusals+=!r.must_refuse && v.status==State::Refusal;
  const bool policy=r.must_refuse && returned;
  policy_failures+=policy;
  violations+=policy || v.status==State::Fail || v.status==State::Invalid;
  if (!trace_ok) ++invalid_traces;
  else {
    initial_returns+=t.initial_ok;unknown_routes+=t.initial_tier==-1;poisoned_initial+=t.poisoned;
    fast_attempts+=t.fast_attempted;fast_returns+=t.fast_ok;
    refinement_attempts+=t.refine_attempted;refinement_returns+=t.refine_ok;
    refinement_vectors+=t.refine_computed==1;
    refinement_cert_declines+=t.refine_computed==1 && !t.refine_ok;
  }
  zero_targets+=v.zero_target;
  if (!v.upper.empty()) {
    ++bounded;
    // Every finite bound has 18 fractional digits, with no leading zero padding.
    if (v.upper.size()>max_upper.size() || (v.upper.size()==max_upper.size() && v.upper>max_upper))
      max_upper=v.upper;
  }
}
int Counts::result() const {
  if (!requests || invalid) return 2;
  if (violations) return 1;
  if (held || nonmandatory_refusals || !delivered) return 3;
  return 0;
}
std::string Counts::json() const {
  std::ostringstream s;s.imbue(std::locale::classic());
  s<<"{\"requests\":"<<requests;
#define COUNT(field) s<<",\"" #field "\":"<<field
  COUNT(delivered);COUNT(accurate);COUNT(inaccurate);COUNT(held);COUNT(invalid);
  COUNT(refused);COUNT(nonmandatory_refusals);COUNT(required_refusals);COUNT(mandatory_refused);
  COUNT(policy_failures);COUNT(violations);COUNT(initial_returns);COUNT(unknown_routes);
  COUNT(poisoned_initial);COUNT(fast_attempts);COUNT(fast_returns);
  COUNT(refinement_attempts);COUNT(refinement_returns);COUNT(zero_targets);COUNT(bounded);
  COUNT(refinement_vectors);COUNT(refinement_cert_declines);
  COUNT(invalid_traces);COUNT(invalid_delivered);COUNT(invalid_undelivered);
#undef COUNT
  s<<",\"max_upper_over_bounded_only\":"<<optional(max_upper)<<",\"exit\":"<<result()<<"}";
  return s.str();
}
Vote Ledger::record(const Request& r,const Trace& t,const Head& h,const Answer& a,Counts* subset) {
  std::ostringstream id;id.imbue(std::locale::classic());
  id<<r.index<<','<<r.q_head<<','<<r.format<<','<<t.fallback;
  if (!requests_.insert(id.str()).second) throw std::invalid_argument("duplicate request");
  const bool ok=valid(t,a);
  const bool key_ok=r.index>=0 && r.q_head>=0 && r.kv_head>=0 && !r.sample.empty() &&
    (r.raw_sha256.empty() || (r.raw_sha256.size()==64 && r.raw_sha256.find_first_not_of(hex)==std::string::npos));
  Vote v=!key_ok?Vote{State::Invalid,"bad-key",0,{},false}:
         !ok?Vote{State::Invalid,"inconsistent-trace",0,{},false}:assess(h,r.format,a);
  const auto stored=hash_head(h);
  const auto z=a.words.data();
  constexpr auto n=sizeof(double)*width;
  const bool known=t.initial_tier!=-1;
  const auto flag=[&](bool x){return known?boolean(x):"null";};
  std::ostringstream s;s.imbue(std::locale::classic());
  s<<"{\"sample\":"<<quote(r.sample)<<",\"index\":"<<r.index
   <<",\"q_head\":"<<r.q_head<<",\"kv_head\":"<<r.kv_head
   <<",\"mode\":"<<quote(mode(r.format))<<",\"fallback\":"<<t.fallback
   <<",\"tokens\":"<<h.tokens<<",\"input\":"<<quote(h.bf16?"BF16":"FP64")
   <<",\"raw_sha256\":"<<optional(r.raw_sha256)<<",\"stored_sha256\":"<<optional(stored)
   <<",\"delivered\":"<<boolean(a.delivered)<<",\"route\":"<<quote(ok?route(t,a.delivered):"INVALID")
   <<",\"trace_valid\":"<<boolean(ok)
   <<",\"initial_tier\":"<<(known?std::to_string(t.initial_tier):"null")
   <<",\"initial_ok\":"<<flag(t.initial_ok)<<",\"poisoned\":"<<flag(t.poisoned)
   <<",\"fast_attempted\":"<<flag(t.fast_attempted)<<",\"fast_ok\":"<<flag(t.fast_ok)
   <<",\"refine_attempted\":"<<flag(t.refine_attempted)<<",\"refine_ok\":"<<flag(t.refine_ok)
   <<",\"refine_computed\":"<<(t.refine_computed==-1?"null":boolean(t.refine_computed==1))
   <<",\"active_pages\":"<<(t.active_pages==-1?"null":std::to_string(t.active_pages))
   <<",\"total_pages\":"<<(t.total_pages==-1?"null":std::to_string(t.total_pages))
   <<",\"observed_poison\":"<<(t.observed_poison==-1?"null":std::to_string(t.observed_poison))
   <<",\"observed_active\":"<<(t.observed_active==-1?"null":std::to_string(t.observed_active))
   <<",\"storage\":"<<(a.delivered?quote(a.from_float?"FP32":"FP64"):"null")
   <<",\"z_sha256\":"<<(a.delivered?quote(sha256(z,n)):"null")
   <<",\"z64le\":"<<(a.delivered?quote(tohex(z,n)):"null")
   <<",\"must_refuse\":"<<boolean(r.must_refuse)<<",\"policy_failure\":"<<boolean(r.must_refuse&&a.delivered)
   <<",\"status\":"<<quote(name(v.status))<<",\"method\":"<<quote(v.method)
   <<",\"precision\":"<<v.precision<<",\"upper\":"<<optional(v.upper)
   <<",\"zero_target\":"<<((v.status==State::Pass || v.status==State::Fail || v.status==State::Hold)?
      boolean(v.zero_target):"null")<<"}";
  rows_.push_back(s.str());
  counts_.add(v,r,t,a.delivered,ok);
  if (subset) subset->add(v,r,t,a.delivered,ok);
  return v;
}
std::string Ledger::json() const {
  Digest digest;
  std::ostringstream s;s.imbue(std::locale::classic());
  s<<"{\"schema\":\"lantern-report-1\",\"scale\":1,\"width\":64,\"relative_tolerance\":\"1/10\","
   <<"\"summary\":"<<counts_.json()<<",\"rows\":[\n";
  bool first=true;
  for (const auto& row:rows_) {
    digest.add(row.data(),row.size());digest.add("\n",1);
    if (!first) s<<",\n";
    first=false;s<<row;
  }
  s<<"\n],\"rows_sha256\":"<<quote(digest.finish())<<"}";
  return s.str();
}
bool save_new(const std::string& path,const std::string& data) {
  if (path.empty() || path.find('\0')!=std::string::npos || data.empty()) return false;
  const int fd=::open(path.c_str(),O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);
  if (fd<0) return false;
  std::size_t pos=0;
  while (pos<data.size()) {
    const auto n=::write(fd,data.data()+pos,std::min<std::size_t>(data.size()-pos,1048576));
    if (n<0 && errno==EINTR) continue;
    if (n<=0) break;
    pos+=std::size_t(n);
  }
  const bool ok=pos==data.size() && ::fsync(fd)==0;
  const bool closed=::close(fd)==0;
  return ok && closed;
}
} // namespace lantern_report
