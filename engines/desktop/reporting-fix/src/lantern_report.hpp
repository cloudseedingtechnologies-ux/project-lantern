#pragma once
// Lantern V72.3 Reporting Fix 1. CPU interface, independent of CUDA.
// Fixed width 64, scale 1, finite stored BF16 or binary64, exact relative 1/10.
#include <array>
#include <cstddef>
#include <cstdint>
#include <initializer_list>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace lantern_report {
constexpr std::size_t width = 64;
struct Head {
  int tokens;
  bool bf16;
  const void* query;
  const void* keys;
  const void* values;
};
// The caller supplies 64, tokens*64 and tokens*64 contiguous elements respectively.
Head from_bf16(int tokens, const std::uint16_t* q, const std::uint16_t* k, const std::uint16_t* v);
Head from_fp64(int tokens, const double* q, const double* k, const double* v);

struct Answer {
  bool delivered = false;
  bool from_float = false;
  std::array<double, width> words{};
};
// Avoid reading any result slots after refusal, even when an output buffer exists.
Answer take(bool delivered, const double* z);
Answer take(bool delivered, const float* z);

enum class State { Pass, Fail, Hold, Invalid, Refusal };
const char* name(State status);
struct Vote {
  State status;
  const char* method;
  unsigned precision;
  // A proven upper bound rounded upward to 18 decimal places, or empty if undefined.
  std::string upper;
  bool zero_target;
};
Vote assess(const Head& head, int format, const Answer& answer);

struct Request {
  std::string sample;
  int index;        // file or case ordinal
  int q_head;
  int kv_head;
  int format;       // 0 = FP64, 1 = FP32, 2 = BF16
  bool must_refuse;
  std::string raw_sha256{}; // optional original record identity for captured calls
};
struct Trace {
  int initial_tier; // -1 = archived response, 0 = Stage 0, 1 = Stage 1, 2 = Tier 2
  int fallback;     // -1 = no switch in this suite, 0 = OFF, 1 = ON
  bool initial_ok;
  bool poisoned;
  bool fast_attempted;
  bool fast_ok;
  bool refine_attempted;
  bool refine_ok;
  int refine_computed=-1; // -1 absent, 0 no vector produced, 1 vector passed to outward certifier
  int active_pages=-1;
  int total_pages=-1;
  bool flags_valid=true;
  int observed_poison=-1; // separate per-launch flag on the two-stage route
  int observed_active=-1; // counted page bits in real mode, -1 if unavailable
};
struct Counts {
  std::size_t requests=0, delivered=0, accurate=0, inaccurate=0, held=0, invalid=0;
  std::size_t refused=0, nonmandatory_refusals=0, required_refusals=0, policy_failures=0;
  std::size_t fast_attempts=0, fast_returns=0, refinement_attempts=0, refinement_returns=0;
  std::size_t violations=0, bounded=0;
  std::size_t initial_returns=0, unknown_routes=0, poisoned_initial=0;
  std::size_t refinement_vectors=0, refinement_cert_declines=0;
  std::size_t invalid_traces=0;
  std::size_t invalid_delivered=0, invalid_undelivered=0;
  std::size_t zero_targets=0, mandatory_refused=0;
  std::string max_upper;
  void add(const Vote&, const Request&, const Trace&, bool returned, bool trace_ok);
  int result() const;
  std::string json() const;
};
// Numerical grade, policy compliance, route and output identity are independent fields.
class Ledger {
  Counts counts_;
  std::set<std::string> requests_;
  std::vector<std::string> rows_;
public:
  Vote record(const Request&, const Trace&, const Head&, const Answer&, Counts* subset=nullptr);
  const Counts& counts() const { return counts_; }
  std::string json() const;
};
std::string quote(const std::string&);
std::string finite_number(double value);
std::string sha256(const void*, std::size_t);
std::string sha256_parts(std::initializer_list<std::pair<const void*,std::size_t>> parts);
// Fresh, owner-readable output only. Never truncate or silently reuse an old result.
bool save_new(const std::string& path, const std::string& contents);
} // namespace lantern_report
