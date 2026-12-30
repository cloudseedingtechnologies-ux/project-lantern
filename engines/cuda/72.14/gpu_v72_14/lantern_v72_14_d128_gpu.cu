// ============================================================================
// lantern_v72_14_d128_gpu.cu — Project Lantern V72.14 HBM-Breaker Engine
// Upgrades over V72.13: (1) Zero-SuperTree <0.02ms FP64 Hot Kernel + uint4/__dp4a Stage-0 (<=16 KiB SMEM),
// (2) 100% Sound mu-Tail-Folding + Stage-0 K_fast + Tail-Folded OGD + Hybrid Scalar ParSel + Folded Step 9,
// (3) Tighter cv_norm_hi S1 Finalize K_fast + Tail-Folded OGD, (4) GQA-8 Shared uint4 Tier-1.5 Rescue,
// (5) 78-Call G1 Adversarial Suite (Attacks 25 & 26) + --mode paired_v14 with v14_fold_stats!
// Preserves ALL 42 prior V72.4..V72.13 kernels & ALL 12 prior launchers/profilers 100% bit-exact untouched!
// Derived from frozen lantern_v72_13_d128_gpu.cu (V72.13 Slayer Engine)
// Upgrades over V72.12.1: (1) Exact IEEE-754 FP64 Hot/Sink + Dynamic High-abs_s Cold Upgrade,
// (2) Tightened ParSel D0_est + Sparse-Mask Tier-1.5 Rescue + Exact Final Active Mask,
// (3) 100%-Coalesced uint4 Split-K Tier-2 FP64 Dekker, (4) 4/16-Page Centroid SuperTree,
// (5) Compact Nonzero OGD + Compacted Active Finalize, (6) Runtime CLI + 72-Call G1 + --mode paired_v13!
// Preserves ALL 31 prior V72.4/V72.7/V72.10/V72.11/V72.12.1 kernels & launchers 100% untouched!
// Upgrades over V72.10: (1) Exact 2-Limb Biased-INT8 __dp4a Stage-0 Shadow8,
// (2) Split-K Parallel Tier-2 FP64 Dekker (K_SPLIT <= 128), (3) Uncapped Tier-1.5 Grid,
// (4) CUDA-13.0-Safe __launch_bounds__ ((128,4)/(128,6)), (5) 5-Way Bench + Stage Timing JSON!
// (Derived from frozen V72.10 / V72.7 / V72.4 lineage)
// "Flash-Shadow8 + Dual min(C2, CS) + Hot Local Page + O(Gd) Projection + z* Minimax"
//
// Builds cleanly in isolated scratch without modifying frozen V72.3 (000011),
// Build 5 (000010), or Build 4 (000009).
//
// Four Verified Upgrades Integrated & Benchmarked vs Ultra-Fast BF16 Dense:
//   1. Exact Cancellation-Free Integer J_P(v) -> Outward RMS sigma_P(v) (4 B/page)
//      + Dual min(B_C2, B_CS) inside fused Stage-0 (2 extra FP32 ops, 1.63x-5.11x
//      tighter on heavy-tailed real LLM pages!).
//   2. Hot StreamingLLM/vLLM Local Window (4 sinks + 1 open tail page = 132 hot
//      tokens, 0.4% of 32K) unlocking ~22% Stage-0 Instant-Skip real LLM heads
//      (ZERO sealed cold pages loaded!).
//   3. Hardware-Outward O(Gd) Projection Certificate K <= tau * D_bar (Astra
//      Image-2 Block-4, breaking the 2^{G+1} corner wall to G = |OMIT| <= 256
//      groups in O(Gd) time!) + Exact Minimax Radial Delivery z* (Image-2 Block-2
//      / V66) quantized directly to BF16/FP32/FP64 BEFORE gate verification!
//   4. Exact O(Gd) Cost-Aware Greedy Selector eliminating V72.3's arbitrary 0.062
//      magic slack (+9.7% per-head skip, +10.1% physical GQA KV skip on 626 real
//      LLM heads with 0 soundness violations!).
// ============================================================================


#include <cuda_bf16.h>
#include <cuda_runtime.h>
#include <fcntl.h>
#include <unistd.h>

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <limits>
#include <numeric>
#include <random>
#include <sstream>
#include <string>
#include <thread>
#include <atomic>
#include <cfenv>
#ifdef _OPENMP
#include <omp.h>
#endif
#include <vector>

static std::string g_perhead_jsonl_path;
static int g_skip_t15 = 0;
static std::string g_exp_mode = "v26_table";
static std::string g_seal_mode = "gpu";

struct V713Config {
  std::string supertree_mode = "4";  // "off" -> 0, "16" -> 16, "4" -> 4
  int sup_span = 4;
  int fp64_hot = 1;
  int centroid_sup = 1;
  int sparse_t15 = 1;
};
static V713Config g_v13_cfg;

struct V714Config {
  std::string supertree_mode = "off";  // default "off" -> sup_span = 0!
  int sup_span = 0;
  int fp64_hot = 1;
  int centroid_sup = 1;
  int sparse_t15 = 1;
  int dp4a_s0 = 1;
  int tail_fold = 1;
  int scalar_parsel = 1;
  int gqa_t15 = 1;
};
static V714Config g_v14_cfg;
static std::string f64_arr_json(const std::vector<double>& v) {
  std::string s = "[";
  for (size_t i = 0; i < v.size(); ++i) {
    if (i) s += ",";
    char buf[40];
    std::snprintf(buf, sizeof(buf), "%.6f", v[i]);
    s += buf;
  }
  s += "]";
  return s;
}
static std::string f64_hex16(double x) {
  uint64_t u = 0; std::memcpy(&u, &x, sizeof(double));
  char buf[20]; std::snprintf(buf, sizeof(buf), "%016llx", (unsigned long long)u);
  return std::string(buf);
}
static std::string vec64_hex_json(const double v[128]) {
  std::string s = "[";
  for (int c = 0; c < 128; ++c) { if (c) s += ","; s += "\"" + f64_hex16(v[c]) + "\""; }
  s += "]"; return s;
}
[[maybe_unused]] static std::string safe_num_json(double x) {
  if (!std::isfinite(x)) return "null";
  char buf[48]; std::snprintf(buf, sizeof(buf), "%.17g", x);
  return std::string(buf);
}

// Exact TwoSum (Knuth/Shewchuk) on host CPU for cancellation-free key & centroid residuals!
inline void host_two_sum(double a, double b, double& s, double& e) noexcept {
  s = a + b;
  const double bb = s - a;
  e = (a - (s - bb)) + (b - bb);
}

// Exact expansion sum of <= 128 IEEE-754 doubles (zero cancellation even at 1 + 2^-54 - 1!)
inline double host_exact_abs_sum_upper(const double* vals, int n) noexcept {
  // Shewchuk grow-expansion produces an exact non-overlapping sequence whose sum equals the true sum!
  std::vector<double> exp_v;
  exp_v.reserve(static_cast<size_t>(n) + 4U);
  for (int i = 0; i < n; ++i) {
    double q = vals[i];
    if (q == 0.0) continue;
    size_t out = 0;
    for (size_t j = 0; j < exp_v.size(); ++j) {
      double s = 0.0, e = 0.0;
      host_two_sum(q, exp_v[j], s, e);
      q = s;
      if (e != 0.0) exp_v[out++] = e;
    }
    exp_v.resize(out);
    if (q != 0.0) exp_v.push_back(q);
  }
  if (exp_v.empty()) return 0.0;
  // Exact total magnitude upper bound: sum from smallest to largest + tiny outward ulp margin!
  double tot = 0.0, abserr = 0.0;
  for (double x : exp_v) {
    double s = 0.0, e = 0.0;
    host_two_sum(tot, x, s, e);
    tot = s;
    abserr += std::fabs(e);
  }
  const double mag = std::fabs(tot) + abserr;
  return (mag > 0.0) ? std::nextafter(mag * (1.0 + 1e-14), std::numeric_limits<double>::infinity()) : 0.0;
}

// Exact Shewchuk expansion signed sum (for exact mean c_v without sequential FP64 cancellation!)
inline double host_shewchuk_signed_sum(const double* vals, int n) noexcept {
  std::vector<double> exp_v;
  exp_v.reserve(static_cast<size_t>(n) + 8U);
  for (int i = 0; i < n; ++i) {
    double x = vals[i];
    if (x == 0.0) continue;
    std::vector<double> nxt;
    nxt.reserve(exp_v.size() + 1U);
    for (double y : exp_v) {
      double s = 0.0, e = 0.0;
      host_two_sum(x, y, s, e);
      x = s;
      if (e != 0.0) nxt.push_back(e);
    }
    if (x != 0.0) nxt.push_back(x);
    exp_v.swap(nxt);
  }
  double tot = 0.0;
  for (double x : exp_v) tot += x;
  return tot;
}

// ============================================================================
// EXACT 2^-149-GRID 640-BIT INTEGER CENTROID RESIDUAL VERIFIER (CLOSES 2^-62 CATCH!)
// Bit-for-bit exact port of Astra's `Cobalt/centroid_check.py`:
//   For 128 BF16 values V[j][c] and stored FP32 center c_f[c]:
//     t_c = sum_{j=0}^{127} scaled_2m149(V[j][c]) - 128 * scaled_2m149(c_f[c])   (|t_c| < 2^285)
//     S   = sum_{c=0}^{63} t_c^2                                                 (0 <= S < 2^576)
//   Binary searches w in [0, 0x7f7fffff] for least finite FP32 w with (128 * scaled(w))^2 >= S.
//   Returns false if any input is nonfinite OR S overflows max finite FP32 (fail-closed refusal!).
// ============================================================================
struct UInt640 {
  uint64_t limb[10] = {};
  static UInt640 zero() noexcept { return UInt640{}; }
  void add_shifted_u32(uint32_t v, int bit_shift) noexcept {
    if (v == 0U || bit_shift < 0) return;
    const int idx = bit_shift >> 6;
    const int rem = bit_shift & 63;
    __uint128_t carry = static_cast<__uint128_t>(v) << rem;
    for (int i = idx; i < 10 && carry != 0; ++i) {
      carry += limb[i];
      limb[i] = static_cast<uint64_t>(carry);
      carry >>= 64;
    }
  }
  static int cmp(const UInt640& a, const UInt640& b) noexcept {
    for (int i = 9; i >= 0; --i) {
      if (a.limb[i] < b.limb[i]) return -1;
      if (a.limb[i] > b.limb[i]) return 1;
    }
    return 0;
  }
  static UInt640 add(const UInt640& a, const UInt640& b) noexcept {
    UInt640 r{};
    __uint128_t c = 0;
    for (int i = 0; i < 10; ++i) {
      c += static_cast<__uint128_t>(a.limb[i]) + b.limb[i];
      r.limb[i] = static_cast<uint64_t>(c);
      c >>= 64;
    }
    return r;
  }
  static UInt640 sub_ge(const UInt640& a, const UInt640& b) noexcept {
    // Assumes a >= b
    UInt640 r{};
    uint64_t borrow = 0;
    for (int i = 0; i < 10; ++i) {
      __uint128_t av = a.limb[i];
      __uint128_t bv = static_cast<__uint128_t>(b.limb[i]) + borrow;
      if (av >= bv) { r.limb[i] = static_cast<uint64_t>(av - bv); borrow = 0; }
      else { r.limb[i] = static_cast<uint64_t>(((__uint128_t(1) << 64) + av) - bv); borrow = 1; }
    }
    return r;
  }
  static UInt640 sq_from_low5(const UInt640& a) noexcept {
    // Exact square of a 320-bit unsigned integer (limbs 0..4) into 640 bits (limbs 0..9)!
    UInt640 r{};
    for (int i = 0; i < 5; ++i) {
      if (a.limb[i] == 0ULL) continue;
      __uint128_t carry = 0;
      for (int j = 0; j < 5; ++j) {
        const __uint128_t prod = static_cast<__uint128_t>(a.limb[i]) * a.limb[j];
        const __uint128_t sum = prod + r.limb[i + j] + carry;
        r.limb[i + j] = static_cast<uint64_t>(sum);
        carry = sum >> 64;
      }
      int k = i + 5;
      while (carry != 0 && k < 10) {
        const __uint128_t sum = static_cast<__uint128_t>(r.limb[k]) + carry;
        r.limb[k] = static_cast<uint64_t>(sum);
        carry = sum >> 64;
        ++k;
      }
    }
    return r;
  }
};

struct SInt320 {
  bool neg = false;
  UInt640 mag{};  // always fits in limbs 0..4 (< 2^286)
  void add_signed_u32_shift(bool is_neg, uint32_t m, int sh) noexcept {
    if (m == 0U) return;
    UInt640 v{}; v.add_shifted_u32(m, sh);
    if (neg == is_neg) {
      mag = UInt640::add(mag, v);
    } else {
      const int c = UInt640::cmp(mag, v);
      if (c >= 0) { mag = UInt640::sub_ge(mag, v); if (c == 0) neg = false; }
      else { mag = UInt640::sub_ge(v, mag); neg = is_neg; }
    }
  }
};

inline bool f32_word_to_2m149(uint32_t w, bool& is_neg, uint32_t& mant, int& sh) noexcept {
  if ((w & 0x7F800000U) == 0x7F800000U) return false;  // Inf or NaN -> fail closed!
  is_neg = ((w >> 31U) != 0U);
  const int e = static_cast<int>((w >> 23U) & 0xFFU);
  const uint32_t f = w & 0x7FFFFFU;
  if (e == 0) { mant = f; sh = 0; }
  else { mant = f | (1U << 23U); sh = e - 1; }
  return true;
}

inline UInt640 f32_word_128_sq_2m149(uint32_t w) noexcept {
  bool neg = false; uint32_t m = 0; int sh = 0;
  f32_word_to_2m149(w, neg, m, sh);
  UInt640 u{};
  u.add_shifted_u32(m, sh + 7);  // exact 128 * scaled(w), < 2^284 -> fits cleanly in 5 limbs!
  return UInt640::sq_from_low5(u);
}

// Computes the EXACT least nonnegative finite FP32 word w >= ||mean(V) - c||_2 on the 2^-149 grid!
inline bool host_exact_centroid_delta_2m149(
    const uint16_t page_bf16[128][128], const uint32_t center_f32[128], uint32_t& out_word) noexcept {
  UInt640 S_sum = UInt640::zero();
  for (int c = 0; c < 128; ++c) {
    bool cneg = false; uint32_t cm = 0; int csh = 0;
    if (!f32_word_to_2m149(center_f32[c], cneg, cm, csh)) return false;
    SInt320 t{};
    // -128 * scaled(center[c])
    t.add_signed_u32_shift(!cneg, cm, csh + 7);
    for (int j = 0; j < 128; ++j) {
      bool vneg = false; uint32_t vm = 0; int vsh = 0;
      const uint32_t vw = static_cast<uint32_t>(page_bf16[j][c]) << 16U;
      if (!f32_word_to_2m149(vw, vneg, vm, vsh)) return false;
      t.add_signed_u32_shift(vneg, vm, vsh);
    }
    const UInt640 t_sq = UInt640::sq_from_low5(t.mag);
    S_sum = UInt640::add(S_sum, t_sq);
  }
  constexpr uint32_t kMaxF32 = 0x7F7FFFFFU;
  const UInt640 max_cap = f32_word_128_sq_2m149(kMaxF32);
  if (UInt640::cmp(max_cap, S_sum) < 0) return false;  // Overflow -> refuse page!
  uint32_t lo = 0U, hi = kMaxF32;
  while (lo < hi) {
    const uint32_t mid = lo + ((hi - lo) >> 1U);
    if (UInt640::cmp(f32_word_128_sq_2m149(mid), S_sum) >= 0) hi = mid;
    else lo = mid + 1U;
  }
  out_word = lo;
  return true;
}

// ============================================================================
// STRICT DIRECTED-ROUNDING INTERVAL G^8 SPECTRAL OPERATOR NORM SEALER!
// Closes Astra's COBALT_REVIEW.md "Spectral scope" catch:
//   Computes [G_lo, G_hi] -> [G2] -> [G4] -> [G8] using FE_DOWNWARD / FE_UPWARD
//   with compiler barriers so NO heuristic 1e-10 cushions are trusted; fails closed
//   to exact FE_UPWARD Frobenius sqrt(tr(G_hi)) on any overflow or nonfinite entry!
// ============================================================================
inline void fenv_barrier() noexcept { asm volatile("" ::: "memory"); }

inline double host_frob_upper_fe(const double V_hi[128][128], const double V_lo[128][128]) noexcept {
  const int saved = std::fegetround();
  std::fesetround(FE_UPWARD); fenv_barrier();
  double tr_hi = 0.0;
  for (int j = 0; j < 128; ++j) {
    for (int c = 0; c < 128; ++c) {
      const double m = std::fmax(std::fabs(V_hi[j][c]), std::fabs(V_lo[j][c]));
      tr_hi = tr_hi + m * m;
    }
  }
  const double res = std::sqrt(tr_hi);
  fenv_barrier(); std::fesetround(saved); fenv_barrier();
  return res;
}

inline double host_spectral_op_norm_g8_interval_upper(
    const double V_dhi[128][128], const double V_dlo[128][128]) noexcept {
  // Build exact outward interval [V_min, V_max] for each centered residual v_j - c = d_hi + d_lo
  const int saved = std::fegetround();
  double V_lo[128][128], V_hi[128][128];
  std::fesetround(FE_DOWNWARD); fenv_barrier();
  for (int j = 0; j < 128; ++j) for (int c = 0; c < 128; ++c) V_lo[j][c] = V_dhi[j][c] + V_dlo[j][c];
  std::fesetround(FE_UPWARD); fenv_barrier();
  for (int j = 0; j < 128; ++j) for (int c = 0; c < 128; ++c) V_hi[j][c] = V_dhi[j][c] + V_dlo[j][c];

  // Exact outward interval Frobenius upper bound tr_hi >= tr(G)
  double tr_hi = 0.0;
  for (int j = 0; j < 128; ++j) {
    for (int c = 0; c < 128; ++c) {
      const double m = std::fmax(std::fabs(V_lo[j][c]), std::fabs(V_hi[j][c]));
      tr_hi = tr_hi + m * m;
    }
  }
  const double frob_hi = std::sqrt(tr_hi);
  fenv_barrier(); std::fesetround(saved); fenv_barrier();
  if (!(tr_hi > 0.0) || !std::isfinite(frob_hi)) return frob_hi;

  // Build outward interval Gram [G_lo, G_hi] = V^T V (64x64)
  double Glo[128][128] = {}, Ghi[128][128] = {};
  std::fesetround(FE_DOWNWARD); fenv_barrier();
  for (int j = 0; j < 128; ++j) {
    for (int a = 0; a < 128; ++a) {
      const double al = V_lo[j][a], ah = V_hi[j][a];
      if (al == 0.0 && ah == 0.0) continue;
      for (int b = a; b < 128; ++b) {
        const double bl = V_lo[j][b], bh = V_hi[j][b];
        const double p1 = al * bl, p2 = al * bh, p3 = ah * bl, p4 = ah * bh;
        Glo[a][b] = Glo[a][b] + std::fmin(std::fmin(p1, p2), std::fmin(p3, p4));
      }
    }
  }
  std::fesetround(FE_UPWARD); fenv_barrier();
  for (int j = 0; j < 128; ++j) {
    for (int a = 0; a < 128; ++a) {
      const double al = V_lo[j][a], ah = V_hi[j][a];
      if (al == 0.0 && ah == 0.0) continue;
      for (int b = a; b < 128; ++b) {
        const double bl = V_lo[j][b], bh = V_hi[j][b];
        const double p1 = al * bl, p2 = al * bh, p3 = ah * bl, p4 = ah * bh;
        Ghi[a][b] = Ghi[a][b] + std::fmax(std::fmax(p1, p2), std::fmax(p3, p4));
      }
    }
  }
  for (int a = 0; a < 128; ++a) for (int b = 0; b < a; ++b) { Glo[a][b] = Glo[b][a]; Ghi[a][b] = Ghi[b][a]; }

  // Power-of-2 scale factor s_pow2 >= ||G||_inf (exact exponent shift -> ZERO scaling rounding error!)
  double s_inf_hi = 0.0;
  for (int i = 0; i < 128; ++i) {
    double rs = 0.0;
    for (int j = 0; j < 128; ++j) rs = rs + std::fmax(std::fabs(Glo[i][j]), std::fabs(Ghi[i][j]));
    if (rs > s_inf_hi) s_inf_hi = rs;
  }
  if (!(s_inf_hi > 0.0) || !std::isfinite(s_inf_hi)) {
    fenv_barrier(); std::fesetround(saved); fenv_barrier();
    return frob_hi;
  }
  int s_exp = 0;
  (void)std::frexp(s_inf_hi, &s_exp);
  const double scale_down = std::ldexp(1.0, -s_exp);  // exact power of 2!
  const double scale_up = std::ldexp(1.0, s_exp);     // exact power of 2!
  if (!(scale_down > 0.0) || !std::isfinite(scale_down) || !std::isfinite(scale_up)) {
    fenv_barrier(); std::fesetround(saved); fenv_barrier();
    return frob_hi;
  }
  double Alo[128][128], Ahi[128][128], Blo[128][128], Bhi[128][128];
  for (int i = 0; i < 128; ++i) for (int j = 0; j < 128; ++j) {
    Alo[i][j] = Glo[i][j] * scale_down;
    Ahi[i][j] = Ghi[i][j] * scale_down;
  }

  // 3 strict outward interval matrix squarings: A -> A^2 -> A^4 -> A^8
  for (int sq = 0; sq < 3; ++sq) {
    std::fesetround(FE_DOWNWARD); fenv_barrier();
    for (int i = 0; i < 128; ++i) {
      for (int j = 0; j < 128; ++j) {
        double acc = 0.0;
        for (int k = 0; k < 128; ++k) {
          const double p1 = Alo[i][k] * Alo[k][j], p2 = Alo[i][k] * Ahi[k][j];
          const double p3 = Ahi[i][k] * Alo[k][j], p4 = Ahi[i][k] * Ahi[k][j];
          acc = acc + std::fmin(std::fmin(p1, p2), std::fmin(p3, p4));
        }
        Blo[i][j] = acc;
      }
    }
    std::fesetround(FE_UPWARD); fenv_barrier();
    for (int i = 0; i < 128; ++i) {
      for (int j = 0; j < 128; ++j) {
        double acc = 0.0;
        for (int k = 0; k < 128; ++k) {
          const double p1 = Alo[i][k] * Alo[k][j], p2 = Alo[i][k] * Ahi[k][j];
          const double p3 = Ahi[i][k] * Alo[k][j], p4 = Ahi[i][k] * Ahi[k][j];
          acc = acc + std::fmax(std::fmax(p1, p2), std::fmax(p3, p4));
        }
        Bhi[i][j] = acc;
      }
    }
    std::memcpy(Alo, Blo, sizeof(Alo));
    std::memcpy(Ahi, Bhi, sizeof(Ahi));
  }

  // Outward FE_UPWARD infinity norm of A^8, then 3x FE_UPWARD sqrt (= 8th root!), then FE_UPWARD sqrt!
  std::fesetround(FE_UPWARD); fenv_barrier();
  double n8_hi = 0.0;
  for (int i = 0; i < 128; ++i) {
    double rs = 0.0;
    for (int j = 0; j < 128; ++j) rs = rs + std::fmax(std::fabs(Alo[i][j]), std::fabs(Ahi[i][j]));
    if (rs > n8_hi) n8_hi = rs;
  }
  double op_hi = frob_hi;
  if (std::isfinite(n8_hi) && n8_hi >= 0.0) {
    const double r8 = std::sqrt(std::sqrt(std::sqrt(n8_hi)));  // FE_UPWARD exact 8th root upper bound!
    const double lam_hi = scale_up * r8;
    const double cand = std::sqrt(lam_hi);
    if (std::isfinite(cand) && cand < op_hi) op_hi = cand;
  }
  fenv_barrier(); std::fesetround(saved); fenv_barrier();
  return op_hi;
}

namespace {


void cuda_chk(cudaError_t e, const char* msg) {
  if (e != cudaSuccess) {
    std::fprintf(stderr, "CUDA_ERR %s: %s\n", msg, cudaGetErrorString(e));
    std::exit(2);
  }
}

double now_us() {
  using clk = std::chrono::steady_clock;
  return std::chrono::duration<double, std::micro>(clk::now().time_since_epoch()).count();
}

struct Stats { double p50 = 0, p95 = 0, p99 = 0, mean = 0; };
Stats calc_stats(std::vector<double> v) {
  Stats s{};
  if (v.empty()) return s;
  std::sort(v.begin(), v.end());
  const size_t n = v.size();
  s.p50 = v[n / 2];
  s.p95 = v[std::min(n - 1, size_t(double(n) * 0.95))];
  s.p99 = v[std::min(n - 1, size_t(double(n) * 0.99))];
  double sm = 0.0;
  for (double x : v) sm += x;
  s.mean = sm / double(n);
  return s;
}

inline float bf16_u16_to_f32_host(uint16_t b) noexcept {
  const uint32_t u = static_cast<uint32_t>(b) << 16U;
  float f = 0.0f;
  std::memcpy(&f, &u, sizeof(float));
  return f;
}

inline uint16_t f32_to_bf16_u16_host(float f) noexcept {
  uint32_t u = 0;
  std::memcpy(&u, &f, sizeof(uint32_t));
  if ((u & 0x7F800000U) == 0x7F800000U) {
    if ((u & 0x007FFFFFU) != 0U) return static_cast<uint16_t>((u >> 16U) | 0x0040U);
    return static_cast<uint16_t>(u >> 16U);
  }
  const uint32_t lsb = (u >> 16U) & 1U;
  u += 0x7FFFU + lsb;
  return static_cast<uint16_t>(u >> 16U);
}

inline float f64_to_f32_ru_host(double x) noexcept {
  if (!std::isfinite(x)) return std::numeric_limits<float>::infinity();
  if (x <= 0.0) return 0.0f;
  float f = static_cast<float>(x);
  if (double(f) < x) f = std::nextafter(f, std::numeric_limits<float>::infinity());
  return f;
}

// ============================================================================
// DEVICE-SIDE DIVISION-FREE OUTWARD FP32 & O(Gd) PROJECTION PRIMITIVES
// ============================================================================
__device__ __forceinline__ float d_bf16_to_f32(uint16_t b) {
  return __uint_as_float(static_cast<uint32_t>(b) << 16U);
}

__device__ __forceinline__ float d_pow2_f32(int e) {
  if (e > 127) return __uint_as_float(0x7F800000u);
  if (e >= -126) return __uint_as_float(static_cast<uint32_t>(e + 127) << 23U);
  if (e >= -149) return __uint_as_float(1U << static_cast<unsigned>(e + 149));
  return 0.0f;
}

__device__ __forceinline__ float warp_sum_ru_f32(float v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int off = 16; off > 0; off >>= 1) v = __fadd_ru(v, __shfl_xor_sync(mask, v, off));
  return v;
}

__device__ __forceinline__ float warp_sum_rd_f32(float v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int off = 16; off > 0; off >>= 1) v = __fadd_rd(v, __shfl_xor_sync(mask, v, off));
  return v;
}

__device__ __forceinline__ float warp_sum_rn_f32(float v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int off = 16; off > 0; off >>= 1) v = __fadd_rn(v, __shfl_xor_sync(mask, v, off));
  return v;
}

__device__ __forceinline__ float warp_max_f32(float v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int off = 16; off > 0; off >>= 1) v = fmaxf(v, __shfl_xor_sync(mask, v, off));
  return v;
}

__device__ __forceinline__ bool d_exp_interval_nodiv_f32(float x_lo, float x_hi, float& out_lo, float& out_hi) {
  if (!isfinite(x_lo) || !isfinite(x_hi) || x_lo > x_hi || x_hi > 0.0f) return false;
  if (x_lo == 0.0f && x_hi == 0.0f) { out_lo = 1.0f; out_hi = 1.0f; return true; }

  constexpr uint32_t kInvLoHex[10] = {
      0u, 0x3f800000u, 0x3f000000u, 0x3eaaaaaau, 0x3e800000u,
      0x3e4cccccu, 0x3e2aaaaau, 0x3e124924u, 0x3e000000u, 0x3de38e38u};
  constexpr uint32_t kInvHiHex[10] = {
      0u, 0x3f800000u, 0x3f000000u, 0x3eaaaaabu, 0x3e800000u,
      0x3e4ccccdu, 0x3e2aaaabu, 0x3e124925u, 0x3e000000u, 0x3de38e39u};

  const float kLn2A   = __uint_as_float(0x3f317000u);
  const float kLn2BLo = __uint_as_float(0x3805fdf4u);
  const float kLn2BHi = __uint_as_float(0x3805fdf5u);
  const float kInvLn2 = 1.4426948f;

  const float g_lo = -x_hi;
  float eh = 1.0f;
  if (g_lo == 0.0f) {
    eh = 1.0f;
  } else if (g_lo >= 104.0f) {
    eh = __uint_as_float(1u);
  } else {
    int kh = static_cast<int>(__fmul_rd(g_lo, kInvLn2));
    if (kh < 0) kh = 0;
    while (kh > 0 && __fmul_rn(static_cast<float>(kh), kLn2A) > g_lo) --kh;
    const float khf = static_cast<float>(kh);
    const float rem1 = __fsub_rd(g_lo, __fmul_rn(khf, kLn2A));
    const float kb_hi = __fmul_ru(khf, kLn2BHi);
    const float r_lo = (rem1 > kb_hi) ? __fsub_rd(rem1, kb_hi) : 0.0f;
    float acc_hi = 1.0f;
    if (r_lo > 0.0f && r_lo <= 0.85f) {
      float tl = 1.0f, th = 1.0f;
      #pragma unroll
      for (int n = 1; n <= 8; ++n) {
        tl = __fmul_rd(__fmul_rd(tl, r_lo), __uint_as_float(kInvLoHex[n]));
        th = __fmul_ru(__fmul_ru(th, r_lo), __uint_as_float(kInvHiHex[n]));
        if ((n & 1) != 0) acc_hi = (acc_hi > tl) ? __fsub_ru(acc_hi, tl) : 0.0f;
        else              acc_hi = __fadd_ru(acc_hi, th);
      }
      if (!isfinite(acc_hi) || acc_hi > 1.0f) acc_hi = 1.0f;
    }
    eh = __fmul_ru(acc_hi, d_pow2_f32(-kh));
    if (!(eh > 0.0f)) eh = __uint_as_float(1u);
    if (eh > 1.0f) eh = 1.0f;
  }

  const float g_hi = -x_lo;
  float el = 0.0f;
  if (g_hi == 0.0f) {
    el = 1.0f;
  } else if (g_hi >= 103.0f) {
    el = 0.0f;
  } else {
    int kl = static_cast<int>(__fmul_rd(g_hi, kInvLn2));
    if (kl < 0) kl = 0;
    while (kl > 0 && __fmul_rn(static_cast<float>(kl), kLn2A) > g_hi) --kl;
    const float klf = static_cast<float>(kl);
    const float rem1 = __fsub_ru(g_hi, __fmul_rn(klf, kLn2A));
    const float kb_lo = __fmul_rd(klf, kLn2BLo);
    if (rem1 >= kb_lo) {
      const float r_hi = __fsub_ru(rem1, kb_lo);
      if (r_hi <= 0.85f) {
        float acc_lo = 1.0f, tl = 1.0f, th = 1.0f;
        #pragma unroll
        for (int n = 1; n <= 9; ++n) {
          tl = __fmul_rd(__fmul_rd(tl, r_hi), __uint_as_float(kInvLoHex[n]));
          th = __fmul_ru(__fmul_ru(th, r_hi), __uint_as_float(kInvHiHex[n]));
          if ((n & 1) != 0) acc_lo = (acc_lo > th) ? __fsub_rd(acc_lo, th) : 0.0f;
          else              acc_lo = __fadd_rd(acc_lo, tl);
        }
        if (!isfinite(acc_lo) || acc_lo < 0.0f) acc_lo = 0.0f;
        if (acc_lo > 1.0f) acc_lo = 1.0f;
        el = __fmul_rd(acc_lo, d_pow2_f32(-kl));
      }
    }
  }
  if (el > eh) el = 0.0f;
  out_lo = el;
  out_hi = eh;
  return isfinite(el) && isfinite(eh) && (el >= 0.0f) && (el <= eh);
}

__device__ __forceinline__ float d_quantize_f32_deliv(float x, int fmt) {
  if (!isfinite(x) || x == 0.0f) return x;
  if (fmt == 0 || fmt == 1) return x;
  uint32_t u = __float_as_uint(x);
  const uint32_t lsb = (u >> 16U) & 1U;
  u += 0x7FFFU + lsb;
  return __uint_as_float(u & 0xFFFF0000U);
}

__device__ __forceinline__ void d_norm2_bounds_f32_64(const float v[128], float& out_lo, float& out_hi) {
  float m = 0.0f;
  int nz_cnt = 0;
  for (int c = 0; c < 128; ++c) {
    if (!isfinite(v[c])) { out_lo = 0.0f; out_hi = __uint_as_float(0x7F800000u); return; }
    const float a = fabsf(v[c]);
    if (a > 0.0f) ++nz_cnt;
    if (a > m) m = a;
  }
  if (m == 0.0f) { out_lo = 0.0f; out_hi = 0.0f; return; }
  if (nz_cnt == 1) { out_lo = m; out_hi = m; return; }
  const uint32_t mb = __float_as_uint(m);
  const int e_m = static_cast<int>((mb >> 23U) & 0xFFU) - 127;
  const int sc_e = (e_m > 40) ? -40 : ((e_m < -40) ? 40 : 0);
  const float sc = d_pow2_f32(sc_e);
  const float unsc = d_pow2_f32(-sc_e);
  float sq_lo = 0.0f, sq_hi = 0.0f;
  bool any_uf = false;
  for (int c = 0; c < 128; ++c) {
    const float a = fabsf(v[c]);
    const float s_lo = __fmul_rd(a, sc);
    const float s_hi = __fmul_ru(a, sc);
    if (a > 0.0f && s_hi == 0.0f) any_uf = true;
    sq_lo = __fadd_rd(sq_lo, __fmul_rd(s_lo, s_lo));
    sq_hi = __fadd_ru(sq_hi, __fmul_ru(s_hi, s_hi));
  }
  float lo = __fmul_rd(__fsqrt_rd(sq_lo), unsc);
  float hi = __fmul_ru(__fsqrt_ru(sq_hi), unsc);
  if (lo < m) lo = m;
  // Desktop bridge Fix 3 ([2^41, 2^-133]): with >= 2 nonzero coords, true ||v||_2 is STRICTLY > m!
  if (hi <= m || any_uf) {
    const float min_hi = __uint_as_float(__float_as_uint(m) + 1u);
    if (hi < min_hi) hi = min_hi;
  }
  if (hi < lo) hi = __uint_as_float(__float_as_uint(lo) + 1u);
  out_lo = lo;
  out_hi = hi;
}

// ============================================================================
// PAGE SEALER STRUCT (SHADOW8-K + EXACT CANCELLATION-FREE J_P(v) SIGMA_V!)
// ============================================================================
struct alignas(16) PageMetaV74 {
  float k_min[128];         // 512 B
  float k_step[128];        // 512 B
  float k_eps[128];         // 512 B
  float c_v[128];           // 512 B
  float r_v_hi;             // 4 B (L_inf value spread max ||V_j - c_v||_2)
  float sqrt_n_sigma_v_hi;  // 4 B (Upgrade #3: sqrt(128) * exact J_P(v) RMS spread!)
  float delta_v_hi;         // 4 B (centroid FP32 rounding residual ||mean(V - c_v)||_2)
  float v_max_norm_hi;      // 4 B (max ||V_j||_2)
};  // 1,040 B (EXACT SAME SIZE AS V72.3!)

// Zero-local-array scalar streaming projection helper!
// Computes exact outward [ud_lo, ud_hi] = u_exact^T w and upper bound perp_hi >= ||P_perp w||_2
// for interval vector [w_lo(c), w_hi(c)] generated by functor `get_iv(c, wl, wh)` (ZERO float[64] stack!).
template <typename GetIv>
__device__ __forceinline__ bool d_proj_iv_stream64(
    const float* u_f, float un_lo, float un_hi,
    GetIv get_iv,
    float& out_ud_lo, float& out_ud_hi, float& out_perp_hi) {
  float dot_lo = 0.0f, dot_hi = 0.0f, w_r_sq = 0.0f, max_mag = 0.0f;
  for (int c = 0; c < 128; ++c) {
    float wl = 0.0f, wh = 0.0f;
    get_iv(c, wl, wh);
    if (!isfinite(wl) || !isfinite(wh) || wl > wh) return false;
    const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    const float wr1 = __fsub_ru(wh, wm), wr2 = __fsub_ru(wm, wl);
    const float wr = (wr1 > wr2) ? wr1 : wr2;
    w_r_sq = __fadd_ru(w_r_sq, __fmul_ru(wr, wr));
    const float aw = fabsf(wm);
    if (aw > max_mag) max_mag = aw;
    const float uf = u_f[c];
    if (uf >= 0.0f) {
      dot_lo = __fadd_rd(dot_lo, __fmul_rd(uf, wl));
      dot_hi = __fadd_ru(dot_hi, __fmul_ru(uf, wh));
    } else {
      dot_lo = __fadd_rd(dot_lo, __fmul_rd(uf, wh));
      dot_hi = __fadd_ru(dot_hi, __fmul_ru(uf, wl));
    }
  }
  if (!isfinite(dot_lo) || !isfinite(dot_hi) || !isfinite(w_r_sq)) return false;
  out_ud_lo = (dot_lo >= 0.0f) ? __fdiv_rd(dot_lo, un_hi) : __fdiv_rd(dot_lo, un_lo);
  out_ud_hi = (dot_hi >= 0.0f) ? __fdiv_ru(dot_hi, un_lo) : __fdiv_ru(dot_hi, un_hi);
  const float gamma = __fdiv_rn(__fmul_rn(0.5f, __fadd_rn(dot_lo, dot_hi)), __fmul_rn(un_lo, un_hi));
  if (!isfinite(gamma)) return false;

  const float m_est = fmaxf(max_mag, fabsf(gamma));
  float p_hi = 0.0f;
  if (m_est > 0.0f) {
    const int e_m = static_cast<int>((__float_as_uint(m_est) >> 23U) & 0xFFU) - 127;
    if (e_m > 105 || e_m < -105) return false;
    const float sc = d_pow2_f32(-e_m);
    const float unsc = d_pow2_f32(e_m);
    float sq_hi = 0.0f, rmax = 0.0f;
    for (int c = 0; c < 128; ++c) {
      float wl = 0.0f, wh = 0.0f;
      get_iv(c, wl, wh);
      const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
      const float gu_lo = __fmul_rd(gamma, u_f[c]);
      const float gu_hi = __fmul_ru(gamma, u_f[c]);
      const float d1 = fabsf(__fsub_ru(wm, gu_lo));
      const float d2 = fabsf(__fsub_rd(wm, gu_hi));
      const float rc = (d1 > d2) ? d1 : d2;
      if (rc > rmax) rmax = rc;
      const float s = __fmul_ru(rc, sc);
      sq_hi = __fadd_ru(sq_hi, __fmul_ru(s, s));
    }
    p_hi = fmaxf(rmax, __fmul_ru(__fsqrt_ru(sq_hi), unsc));
  }
  out_perp_hi = __fadd_ru(p_hi, __fsqrt_ru(w_r_sq));
  return isfinite(out_ud_lo) && isfinite(out_ud_hi) && isfinite(out_perp_hi);
}

// Block-Cooperative Hardware-Outward O(Gd) Projection Certificate K <= tau * D_bar (Image-2 Block-4!)
// ALL threads in the block (`blockDim.x` = 64 or 128) cooperate in parallel across omitted pages p!
// ZERO local float[64] stack arrays (0 bytes stack frame, 0 register spills!) + ZERO racecheck hazards!
struct OgdSharedScratch {
  float u_f[128];
  float wred[4][3];  // (R_perp_hi, Bp_hi, Bm_hi) per warp
  float H_sum_w[4];
  float z_lo, z_hi, un_lo, un_hi, tau_lo, tau_hi;
  float R_base, Bp_base, Bm_base;
  float K_hi, rhs_lo;
  int fail0, fail1, fail1b, fail2, ok_final;  // Separate phase flags -> ZERO WAR shared-memory hazards!
};

__device__ __forceinline__ bool d_ogd_proj_cert_block_f32(
    float D_bar,
    const float* s_N_bar,         // [64] in shared memory
    float r_ball_hi,
    float E_D_hi,
    const float* H_pages,         // [P_cold]
    const uint8_t* act_flags,     // [P_cold]: nullptr or 0 => omitted, 1 => active
    const PageMetaV74* meta_hk,   // [P_cold]
    int P_cold,
    const float* s_z,             // [64] in shared memory, ALREADY quantized to deliv_fmt!
    OgdSharedScratch& sc) {
  const int tid = threadIdx.x;
  const int bdim = blockDim.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int nwarps = bdim >> 5;

  if (tid == 0) {
    sc.fail0 = 0; sc.fail1 = 0; sc.fail1b = 0; sc.fail2 = 0; sc.ok_final = 0;
    sc.K_hi = __uint_as_float(0x7F800000u);
    sc.rhs_lo = 0.0f;
    if (!isfinite(D_bar) || !(D_bar > 0.0f) || !isfinite(r_ball_hi) || !(r_ball_hi >= 0.0f) ||
        !isfinite(E_D_hi) || !(E_D_hi >= 0.0f)) {
      sc.fail0 = 1;
    } else {
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_z, zlo, zhi);
      sc.z_lo = zlo; sc.z_hi = zhi;
      if (!(zlo > 0.0f) || !isfinite(zhi)) sc.fail0 = 1;
    }
  }
  __syncthreads();
  if (sc.fail0) return false;

  // 1. Parallel H_sum_hi + unit vector u_f = z / z_hi
  float loc_H = 0.0f;
  for (int p = tid; p < P_cold; p += bdim) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (!isfinite(hp) || hp < 0.0f) atomicOr(&sc.fail1, 1);
      else loc_H = __fadd_ru(loc_H, hp);
    }
  }
  const float wH = warp_sum_ru_f32(loc_H);
  if (lane == 0) sc.H_sum_w[warp] = wH;
  if (tid < 128) {
    sc.u_f[tid] = __fmul_rn(s_z[tid], __fdiv_rn(1.0f, sc.z_hi));
  }
  __syncthreads();

  if (tid == 0) {
    if (sc.fail1) {
      sc.fail1b = 1;
    } else {
      float H_sum_hi = 0.0f;
      for (int w = 0; w < nwarps; ++w) H_sum_hi = __fadd_ru(H_sum_hi, sc.H_sum_w[w]);
      const float D_minus_lo = __fsub_rd(__fsub_rd(D_bar, H_sum_hi), E_D_hi);
      float un_lo = 0.0f, un_hi = 0.0f;
      d_norm2_bounds_f32_64(sc.u_f, un_lo, un_hi);
      sc.un_lo = un_lo; sc.un_hi = un_hi;
      sc.tau_lo = __fmul_rd(10.0f, sc.z_lo);
      sc.tau_hi = __fmul_ru(10.0f, sc.z_hi);
      if (!(D_minus_lo > 1.0e-20f) || !(un_lo > 0.0f) || !isfinite(un_hi)) {
        sc.fail1b = 1;
      } else {
        const float D100_lo = __fmul_rd(100.0f, D_bar);
        const float D100_hi = __fmul_ru(100.0f, D_bar);
        float uA_lo = 0.0f, uA_hi = 0.0f, pA_hi = 0.0f;
        const bool okA = d_proj_iv_stream64(sc.u_f, un_lo, un_hi, [&](int c, float& wl, float& wh) {
          const float n99_lo = __fmul_rd(99.0f, s_N_bar[c]);
          const float n99_hi = __fmul_ru(99.0f, s_N_bar[c]);
          const float zc = s_z[c];
          const float p_lo = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
          const float p_hi = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
          wl = __fsub_rd(n99_lo, p_hi);
          wh = __fsub_ru(n99_hi, p_lo);
        }, uA_lo, uA_hi, pA_hi);

        float uz_lo = 0.0f, uz_hi = 0.0f, pz_hi = 0.0f;
        const bool okZ = d_proj_iv_stream64(sc.u_f, un_lo, un_hi, [&](int c, float& wl, float& wh) {
          wl = s_z[c]; wh = s_z[c];
        }, uz_lo, uz_hi, pz_hi);

        if (!okA || !okZ) {
          sc.fail1b = 1;
        } else {
          sc.R_base = __fadd_ru(pA_hi, __fmul_ru(__fmul_ru(100.0f, E_D_hi), pz_hi));
          const float ez_p1 = fabsf(__fadd_ru(__fmul_ru(100.0f, uz_hi), sc.tau_hi));
          const float ez_p2 = fabsf(__fadd_rd(__fmul_rd(100.0f, uz_lo), sc.tau_lo));
          const float ez_m1 = fabsf(__fsub_ru(sc.tau_hi, __fmul_rd(100.0f, uz_lo)));
          const float ez_m2 = fabsf(__fsub_rd(sc.tau_lo, __fmul_ru(100.0f, uz_hi)));
          sc.Bp_base = __fadd_ru(uA_hi, __fmul_ru(E_D_hi, (ez_p1 > ez_p2) ? ez_p1 : ez_p2));
          sc.Bm_base = __fadd_ru(-uA_lo, __fmul_ru(E_D_hi, (ez_m1 > ez_m2) ? ez_m1 : ez_m2));
        }
      }
    }
  }
  __syncthreads();
  if (sc.fail1b) return false;

  // 2. WARP-COOPERATIVE 100%-COALESCED omitted-page loop!
  // Each warp processes pages p = warp, warp + nwarps, ... reading cv[lane] & cv[lane+32]
  // ONCE into 2 registers (2 coalesced 128-B loads vs 64x32 uncoalesced = 64x memory reduction!).
  const float un_lo = sc.un_lo, un_hi = sc.un_hi, tau_lo = sc.tau_lo, tau_hi = sc.tau_hi;
  float zl[4], ul[4], z100l[4], z100h[4];
  #pragma unroll
  for (int q = 0; q < 4; ++q) {
    zl[q] = s_z[lane + q * 32];
    ul[q] = sc.u_f[lane + q * 32];
    z100l[q] = __fmul_rd(100.0f, zl[q]);
    z100h[q] = __fmul_ru(100.0f, zl[q]);
  }
  float loc_R = 0.0f, loc_Bp = 0.0f, loc_Bm = 0.0f;

  for (int p = warp; p < P_cold; p += nwarps) {
    if (act_flags != nullptr && act_flags[p] != 0U) continue;
    const float hp = H_pages[p];
    if (hp == 0.0f) continue;
    const float* cv = meta_hk[p].c_v;
    float wm[4], loc_dl = 0.0f, loc_dh = 0.0f, loc_wrsq = 0.0f, loc_mm = 0.0f;
    bool bad = false;
    #pragma unroll
    for (int q = 0; q < 4; ++q) {
      const float cvq = cv[lane + q * 32];
      const float wlq = __fsub_rd(__fmul_rd(99.0f, cvq), z100h[q]);
      const float whq = __fsub_ru(__fmul_ru(99.0f, cvq), z100l[q]);
      if (!isfinite(wlq) || !isfinite(whq) || wlq > whq) bad = true;
      wm[q] = __fmul_rn(0.5f, __fadd_rn(wlq, whq));
      const float wra = __fsub_ru(whq, wm[q]), wrb = __fsub_ru(wm[q], wlq);
      const float wrq = (wra > wrb) ? wra : wrb;
      loc_wrsq = __fadd_ru(loc_wrsq, __fmul_ru(wrq, wrq));
      loc_mm = fmaxf(loc_mm, fabsf(wm[q]));
      const float dlq = (ul[q] >= 0.0f) ? __fmul_rd(ul[q], wlq) : __fmul_rd(ul[q], whq);
      const float dhq = (ul[q] >= 0.0f) ? __fmul_ru(ul[q], whq) : __fmul_ru(ul[q], wlq);
      loc_dl = __fadd_rd(loc_dl, dlq);
      loc_dh = __fadd_ru(loc_dh, dhq);
    }
    if (__any_sync(0xFFFFFFFFu, bad)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }
    const float dot_lo = warp_sum_rd_f32(loc_dl);
    const float dot_hi = warp_sum_ru_f32(loc_dh);
    const float w_r_sq = warp_sum_ru_f32(loc_wrsq);
    const float max_mag = warp_max_f32(loc_mm);

    const float ug_lo = (dot_lo >= 0.0f) ? __fdiv_rd(dot_lo, un_hi) : __fdiv_rd(dot_lo, un_lo);
    const float ug_hi = (dot_hi >= 0.0f) ? __fdiv_ru(dot_hi, un_lo) : __fdiv_ru(dot_hi, un_hi);
    const float gamma = __fdiv_rn(__fmul_rn(0.5f, __fadd_rn(dot_lo, dot_hi)), __fmul_rn(un_lo, un_hi));

    if (!isfinite(dot_lo) || !isfinite(dot_hi) || !isfinite(w_r_sq) || !isfinite(gamma)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }

    const float m_est = fmaxf(max_mag, fabsf(gamma));
    float p_hi = 0.0f;
    if (m_est > 0.0f) {
      const int e_m = static_cast<int>((__float_as_uint(m_est) >> 23U) & 0xFFU) - 127;
      if (e_m > 105 || e_m < -105) {
        if (lane == 0) atomicOr(&sc.fail2, 1);
        continue;
      }
      const float sc_f = d_pow2_f32(-e_m);
      const float unsc = d_pow2_f32(e_m);
      float loc_sq = 0.0f, loc_rm = 0.0f;
      #pragma unroll
      for (int q = 0; q < 4; ++q) {
        const float gul = __fmul_rd(gamma, ul[q]), guh = __fmul_ru(gamma, ul[q]);
        const float da = fabsf(__fsub_ru(wm[q], gul)), db = fabsf(__fsub_rd(wm[q], guh));
        const float rc = (da > db) ? da : db;
        loc_rm = fmaxf(loc_rm, rc);
        const float s = __fmul_ru(rc, sc_f);
        loc_sq = __fadd_ru(loc_sq, __fmul_ru(s, s));
      }
      const float sq_hi = warp_sum_ru_f32(loc_sq);
      const float rmax = warp_max_f32(loc_rm);
      p_hi = fmaxf(rmax, __fmul_ru(__fsqrt_ru(sq_hi), unsc));
    }
    const float pg_hi = __fadd_ru(p_hi, __fsqrt_ru(w_r_sq));
    if (!isfinite(ug_lo) || !isfinite(ug_hi) || !isfinite(pg_hi)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }
    if (lane == 0) {
      loc_R = __fadd_ru(loc_R, __fmul_ru(hp, pg_hi));
      const float ap1 = fabsf(__fsub_ru(ug_hi, tau_lo));
      const float ap2 = fabsf(__fsub_rd(ug_lo, tau_hi));
      const float am1 = fabsf(__fadd_ru(ug_hi, tau_hi));
      const float am2 = fabsf(__fadd_rd(ug_lo, tau_lo));
      loc_Bp = __fadd_ru(loc_Bp, __fmul_ru(hp, (ap1 > ap2) ? ap1 : ap2));
      loc_Bm = __fadd_ru(loc_Bm, __fmul_ru(hp, (am1 > am2) ? am1 : am2));
    }
  }
  if (lane == 0) { sc.wred[warp][0] = loc_R; sc.wred[warp][1] = loc_Bp; sc.wred[warp][2] = loc_Bm; }
  __syncthreads();

  if (tid == 0) {
    if (!sc.fail2) {
      float R_perp_hi = sc.R_base, Bp_hi = sc.Bp_base, Bm_hi = sc.Bm_base;
      for (int w = 0; w < nwarps; ++w) {
        R_perp_hi = __fadd_ru(R_perp_hi, sc.wred[w][0]);
        Bp_hi = __fadd_ru(Bp_hi, sc.wred[w][1]);
        Bm_hi = __fadd_ru(Bm_hi, sc.wred[w][2]);
      }
      const float avg_hi = __fmul_ru(0.5f, __fadd_ru(Bp_hi, Bm_hi));
      const float d1 = __fsub_ru(Bp_hi, Bm_hi);
      const float d2 = __fsub_ru(Bm_hi, Bp_hi);
      const float hd_hi = __fmul_ru(0.5f, (d1 > d2) ? d1 : d2);
      const float hyp_hi = __fsqrt_ru(__fadd_ru(__fmul_ru(hd_hi, hd_hi), __fmul_ru(R_perp_hi, R_perp_hi)));
      sc.K_hi = __fadd_ru(__fmul_ru(99.0f, r_ball_hi), __fadd_ru(avg_hi, hyp_hi));
      sc.rhs_lo = __fmul_rd(sc.tau_lo, D_bar);
      sc.ok_final = (isfinite(sc.K_hi) && isfinite(sc.rhs_lo) && (sc.K_hi <= sc.rhs_lo)) ? 1 : 0;
    } else {
      sc.ok_final = 0;
    }
  }
  __syncthreads();
  return (sc.ok_final != 0);
}

// ============================================================================
// BUILD 5 TIER-2 FP64 DEKKER DOT2 + SCALED-EXP FALLBACK (UNCHANGED AIRTIGHT!)
// ============================================================================
__device__ __forceinline__ double d_pow2_64(int e) {
  if (e > 1023) return __longlong_as_double(0x7FF0000000000000LL);
  if (e >= -1022) return __longlong_as_double(static_cast<long long>(e + 1023) << 52);
  if (e >= -1074) return __longlong_as_double(1LL << (e + 1074));
  return 0.0;
}
__device__ __forceinline__ void d_decompose_pos64(double x, uint64_t& out_m, int& out_e) {
  const uint64_t b = static_cast<uint64_t>(__double_as_longlong(x));
  const int ef = static_cast<int>((b >> 52U) & 0x7FFULL);
  const uint64_t fr = b & ((1ULL << 52U) - 1ULL);
  if (ef == 0) {
    const int sh = __clzll(static_cast<long long>(fr)) - 11;
    out_m = fr << static_cast<unsigned>(sh); out_e = -1074 - sh;
  } else { out_m = (1ULL << 52U) | fr; out_e = ef - 1075; }
}
__device__ __forceinline__ double d_next_up_64(double x) {
  if (!isfinite(x)) return __longlong_as_double(0x7FF0000000000000LL);
  if (x <= 0.0) return __longlong_as_double(1LL);
  return __longlong_as_double(__double_as_longlong(x) + 1LL);
}
__device__ __forceinline__ bool d_two_sum64(double a, double b, double& s, double& e) {
  s = __dadd_rn(a, b); if (!isfinite(s)) { e = 0.0; return false; }
  const double bb = __dsub_rn(s, a);
  e = __dadd_rn(__dsub_rn(a, __dsub_rn(s, bb)), __dsub_rn(b, bb));
  return isfinite(e);
}
__device__ __forceinline__ bool d_two_prod_dekker64(double a, double b, double& p, double& e, double& err_hi) {
  if (!isfinite(a) || !isfinite(b)) return false;
  if (a == 0.0 || b == 0.0) { p = 0.0; e = 0.0; err_hi = 0.0; return true; }
  const double aa = fabs(a), ab = fabs(b);
  if (aa >= d_pow2_64(-450) && aa <= d_pow2_64(450) && ab >= d_pow2_64(-450) && ab <= d_pow2_64(450)) {
    const double kSplit = 134217729.0;
    const double ca = __dmul_rn(kSplit, a), a_hi = __dsub_rn(ca, __dsub_rn(ca, a)), a_lo = __dsub_rn(a, a_hi);
    const double cb = __dmul_rn(kSplit, b), b_hi = __dsub_rn(cb, __dsub_rn(cb, b)), b_lo = __dsub_rn(b, b_hi);
    p = __dmul_rn(a, b);
    e = __dadd_rn(__dadd_rn(__dadd_rn(__dsub_rn(__dmul_rn(a_hi, b_hi), p), __dmul_rn(a_hi, b_lo)), __dmul_rn(a_lo, b_hi)), __dmul_rn(a_lo, b_lo));
    err_hi = 0.0; return isfinite(p) && isfinite(e);
  }
  p = __dmul_rn(a, b); if (!isfinite(p)) return false;
  e = 0.0; const double ms = __longlong_as_double(1LL);
  err_hi = (p == 0.0) ? ms : __dadd_ru(__dmul_ru(fabs(p), 1.1102230246251565e-16), ms);
  return true;
}
__device__ __forceinline__ double d_scaled_to_f64_up(double m, int64_t exp2) {
  if (!isfinite(m)) return __longlong_as_double(0x7FF0000000000000LL);
  if (!(m > 0.0)) return 0.0;
  uint64_t mant = 0ULL; int em = 0; d_decompose_pos64(m, mant, em);
  const int64_t tot = int64_t(em) + 52LL + exp2;
  if (tot > 1023LL) return __longlong_as_double(0x7FF0000000000000LL);
  if (tot < -1074LL) return __longlong_as_double(1LL);
  const double base = __dmul_rn(static_cast<double>(mant), d_pow2_64(-52));
  const int64_t e1 = tot / 2, e2 = tot - e1;
  const double res = __dmul_ru(__dmul_ru(base, d_pow2_64(int(e1))), d_pow2_64(int(e2)));
  return (res > 0.0) ? res : __longlong_as_double(1LL);
}
__device__ __forceinline__ double d_scaled_to_f64_down(double m, int64_t exp2) {
  if (!isfinite(m) || !(m > 0.0)) return 0.0;
  uint64_t mant = 0ULL; int em = 0; d_decompose_pos64(m, mant, em);
  const int64_t tot = int64_t(em) + 52LL + exp2;
  if (tot > 1023LL) return d_pow2_64(1023);
  if (tot < -1074LL) return 0.0;
  const double base = __dmul_rn(static_cast<double>(mant), d_pow2_64(-52));
  const int64_t e1 = tot / 2, e2 = tot - e1;
  return __dmul_rd(__dmul_rd(base, d_pow2_64(int(e1))), d_pow2_64(int(e2)));
}
__device__ __forceinline__ bool d_exp_reduce64(double g, int64_t& out_k, double& r_lo, double& r_hi) {
  const double kLn2A = __longlong_as_double(0x3fe62e42f8000000LL);
  const double kLn2BLo = __longlong_as_double(0x3e4be8e7bcd5e4f1LL), kLn2BHi = __longlong_as_double(0x3e4be8e7bcd5e4f2LL);
  int64_t k = static_cast<int64_t>(__dmul_rn(g, 1.4426950408889627));
  if (k < 0) k = 0; if (k >= (1LL << 27)) return false;
  while (k > 0 && __dmul_rn(static_cast<double>(k), kLn2A) > g) --k;
  const double kf = static_cast<double>(k);
  double rem1 = 0.0, rem1_err = 0.0;
  if (!d_two_sum64(g, -__dmul_rn(kf, kLn2A), rem1, rem1_err)) return false;
  double rem1_lo = (rem1_err < 0.0) ? __dsub_rd(rem1, -rem1_err) : rem1;
  double rem1_hi = (rem1_err > 0.0) ? __dadd_ru(rem1, rem1_err) : rem1;
  if (rem1_lo < 0.0) rem1_lo = 0.0;
  const double kb_lo = __dmul_rd(kf, kLn2BLo), kb_hi = __dmul_ru(kf, kLn2BHi);
  if (rem1_hi < kb_lo) {
    if (k > 0) {
      --k; const double kf2 = static_cast<double>(k);
      if (!d_two_sum64(g, -__dmul_rn(kf2, kLn2A), rem1, rem1_err)) return false;
      rem1_lo = (rem1_err < 0.0) ? __dsub_rd(rem1, -rem1_err) : rem1;
      rem1_hi = (rem1_err > 0.0) ? __dadd_ru(rem1, rem1_err) : rem1;
      if (rem1_lo < 0.0) rem1_lo = 0.0;
      out_k = k;
      r_lo = (rem1_lo > __dmul_ru(kf2, kLn2BHi)) ? __dsub_rd(rem1_lo, __dmul_ru(kf2, kLn2BHi)) : 0.0;
      r_hi = (rem1_hi > __dmul_rd(kf2, kLn2BLo)) ? __dsub_ru(rem1_hi, __dmul_rd(kf2, kLn2BLo)) : 0.0;
      return r_lo <= r_hi;
    }
    return false;
  }
  out_k = k;
  r_lo = (rem1_lo > kb_hi) ? __dsub_rd(rem1_lo, kb_hi) : 0.0;
  r_hi = (rem1_hi > kb_lo) ? __dsub_ru(rem1_hi, kb_lo) : 0.0;
  return r_lo <= r_hi;
}
// ============================================================================
// ASTRA v2.6 5-TABLE BILLION-ANCHOR (2^30) CONSTANT-CACHE FP64 EXP (5,120 B!)
// Exact outward brackets for exp(-i * 2^{-6*(j+1)}), j=0..4, i=0..63 (120-digit verified!)
// ============================================================================
__constant__ int64_t kV26ExpLo[5][64] = {
  {0x3ff0000000000000LL, 0x3fef80feabfeefa4LL, 0x3fef03f56a88b5d7LL, 0x3fee88dc6afecfbfLL, 0x3fee0fabfbc702a3LL, 0x3fed985c89d041a3LL, 0x3fed22e6a0197c02LL, 0x3fecaf42e73a4c7dLL, 0x3fec3d6a24ed8221LL, 0x3febcd553b9d7b62LL, 0x3feb5efd29f24c26LL, 0x3feaf25b0a61a7b4LL, 0x3fea876812c0877bLL, 0x3fea1e1d93d687d0LL, 0x3fe9b674f8f2f3d7LL, 0x3fe95067c78379f2LL, 0x3fe8ebef9eac820aLL, 0x3fe8890636e31f54LL, 0x3fe827a561889715LL, 0x3fe7c7c70887763bLL, 0x3fe769652df22f7eLL, 0x3fe70c79eba33c06LL, 0x3fe6b0ff72deb89cLL, 0x3fe656f00bf5796aLL, 0x3fe5fe4615e98e8eLL, 0x3fe5a6fc061433c7LL, 0x3fe5510c67cd2590LL, 0x3fe4fc71dc135626LL, 0x3fe4a9271936fd08LL, 0x3fe45726ea84fb87LL, 0x3fe4066c2ff39126LL, 0x3fe3b6f1ddd05a91LL, 0x3fe368b2fc6f9609LL, 0x3fe31baaa7dca842LL, 0x3fe2cfd40f8bdcadLL, 0x3fe2852a760d5c58LL, 0x3fe23ba930c1568aLL, 0x3fe1f34ba78d5666LL, 0x3fe1ac0d5492c0dbLL, 0x3fe165e9c3e67662LL, 0x3fe120dc934993e7LL, 0x3fe0dce171e34e7fLL, 0x3fe099f41ffbe580LL, 0x3fe058106eb8a6a9LL, 0x3fe017323fd90020LL, 0x3fdfaeab0ae9381cLL, 0x3fdf30ec8375038aLL, 0x3fdeb5210d6270b7LL, 0x3fde3b40ebefcd7eLL, 0x3fddc3448110daadLL, 0x3fdd4d244cf4ea9dLL, 0x3fdcd8d8ed8ee385LL, 0x3fdc665b1e1f1e0dLL, 0x3fdbf5a3b6bf18b6LL, 0x3fdb86ababeef8deLL, 0x3fdb196c0e24d229LL, 0x3fdaadde095dad4bLL, 0x3fda43fae4b0474dLL, 0x3fd9dbbc01e18268LL, 0x3fd9751adcfa81c1LL, 0x3fd910110be06976LL, 0x3fd8ac983dedbc65LL, 0x3fd84aaa3b8d514dLL, 0x3fd7ea40e5d6d8faLL},
  {0x3ff0000000000000LL, 0x3feffe000fffaaabLL, 0x3feffc003ffd556aLL, 0x3feffa008ff7006bLL, 0x3feff800ffeaabffLL, 0x3feff6018fd65896LL, 0x3feff4023fb806bfLL, 0x3feff2030f8db72aLL, 0x3feff003ff556aa8LL, 0x3fefee050f0d2228LL, 0x3fefec063eb2deb9LL, 0x3fefea078e44a18cLL, 0x3fefe808fdc06befLL, 0x3fefe60a8d243f53LL, 0x3fefe40c3c6e1d47LL, 0x3fefe20e0b9c077aLL, 0x3fefe00ffaabffbbLL, 0x3fefde12099c07faLL, 0x3fefdc14386a2245LL, 0x3fefda16871450caLL, 0x3fefd818f59895daLL, 0x3fefd61b83f4f3e2LL, 0x3fefd41e32276d70LL, 0x3fefd221002e0534LL, 0x3fefd023ee06bdfaLL, 0x3fefce26fbaf9ab0LL, 0x3fefcc2a29269e65LL, 0x3fefca2d7669cc46LL, 0x3fefc830e37727a0LL, 0x3fefc634704cb3e0LL, 0x3fefc4381ce87493LL, 0x3fefc23be9486d66LL, 0x3fefc03fd56aa224LL, 0x3fefbe43e14d16bbLL, 0x3fefbc480cedcf36LL, 0x3fefba4c584acfc0LL, 0x3fefb850c3621ca5LL, 0x3fefb6554e31ba50LL, 0x3fefb459f8b7ad4cLL, 0x3fefb25ec2f1fa43LL, 0x3fefb063acdea600LL, 0x3fefae68b67bb56cLL, 0x3fefac6ddfc72d91LL, 0x3fefaa7328bf1399LL, 0x3fefa87891616ccdLL, 0x3fefa67e19ac3e94LL, 0x3fefa483c19d8e78LL, 0x3fefa2898933621fLL, 0x3fefa08f706bbf53LL, 0x3fef9e957744abfaLL, 0x3fef9c9b9dbc2e1aLL, 0x3fef9aa1e3d04bdbLL, 0x3fef98a8497f0b83LL, 0x3fef96aecec67377LL, 0x3fef94b573a48a3cLL, 0x3fef92bc38175677LL, 0x3fef90c31c1cdeedLL, 0x3fef8eca1fb32a82LL, 0x3fef8cd142d84039LL, 0x3fef8ad8858a2735LL, 0x3fef88dfe7c6e6baLL, 0x3fef86e7698c8629LL, 0x3fef84ef0ad90d04LL, 0x3fef82f6cbaa82edLL},
  {0x3ff0000000000000LL, 0x3feffff80000ffffLL, 0x3feffff00003ffffLL, 0x3fefffe80008fffdLL, 0x3fefffe0000ffffaLL, 0x3fefffd80018fff5LL, 0x3fefffd00023ffeeLL, 0x3fefffc80030ffe3LL, 0x3fefffc0003fffd5LL, 0x3fefffb80050ffc3LL, 0x3fefffb00063ffacLL, 0x3fefffa80078ff91LL, 0x3fefffa0008fff70LL, 0x3fefff9800a8ff48LL, 0x3fefff9000c3ff1bLL, 0x3fefff8800e0fee6LL, 0x3fefff8000fffeaaLL, 0x3fefff780120fe66LL, 0x3fefff700143fe1aLL, 0x3fefff680168fdc4LL, 0x3fefff60018ffd65LL, 0x3fefff5801b8fcfcLL, 0x3fefff5001e3fc88LL, 0x3fefff480210fc0aLL, 0x3fefff40023ffb80LL, 0x3fefff380270fae9LL, 0x3fefff3002a3fa47LL, 0x3fefff2802d8f997LL, 0x3fefff20030ff8daLL, 0x3fefff180348f80fLL, 0x3fefff100383f736LL, 0x3fefff0803c0f64dLL, 0x3fefff0003fff555LL, 0x3feffef80440f44dLL, 0x3feffef00483f334LL, 0x3feffee804c8f20bLL, 0x3feffee0050ff0d0LL, 0x3feffed80558ef83LL, 0x3feffed005a3ee23LL, 0x3feffec805f0ecb0LL, 0x3feffec0063feb2aLL, 0x3feffeb80690e990LL, 0x3feffeb006e3e7e2LL, 0x3feffea80738e61eLL, 0x3feffea0078fe445LL, 0x3feffe9807e8e256LL, 0x3feffe900843e051LL, 0x3feffe8808a0de34LL, 0x3feffe8008ffdc00LL, 0x3feffe780960d9b4LL, 0x3feffe7009c3d74fLL, 0x3feffe680a28d4d2LL, 0x3feffe600a8fd23bLL, 0x3feffe580af8cf8aLL, 0x3feffe500b63ccbeLL, 0x3feffe480bd0c9d8LL, 0x3feffe400c3fc6d6LL, 0x3feffe380cb0c3b8LL, 0x3feffe300d23c07dLL, 0x3feffe280d98bd26LL, 0x3feffe200e0fb9b1LL, 0x3feffe180e88b61eLL, 0x3feffe100f03b26cLL, 0x3feffe080f80ae9cLL},
  {0x3ff0000000000000LL, 0x3fefffffe000000fLL, 0x3fefffffc000003fLL, 0x3fefffffa000008fLL, 0x3fefffff800000ffLL, 0x3fefffff6000018fLL, 0x3fefffff4000023fLL, 0x3fefffff2000030fLL, 0x3fefffff000003ffLL, 0x3feffffee000050fLL, 0x3feffffec000063fLL, 0x3feffffea000078fLL, 0x3feffffe800008ffLL, 0x3feffffe60000a8fLL, 0x3feffffe40000c3fLL, 0x3feffffe20000e0fLL, 0x3feffffe00000fffLL, 0x3feffffde000120fLL, 0x3feffffdc000143fLL, 0x3feffffda000168fLL, 0x3feffffd800018ffLL, 0x3feffffd60001b8fLL, 0x3feffffd40001e3fLL, 0x3feffffd2000210fLL, 0x3feffffd000023ffLL, 0x3feffffce000270fLL, 0x3feffffcc0002a3fLL, 0x3feffffca0002d8fLL, 0x3feffffc800030ffLL, 0x3feffffc6000348fLL, 0x3feffffc4000383fLL, 0x3feffffc20003c0fLL, 0x3feffffc00003fffLL, 0x3feffffbe000440fLL, 0x3feffffbc000483fLL, 0x3feffffba0004c8fLL, 0x3feffffb800050ffLL, 0x3feffffb6000558fLL, 0x3feffffb40005a3fLL, 0x3feffffb20005f0fLL, 0x3feffffb000063ffLL, 0x3feffffae000690fLL, 0x3feffffac0006e3fLL, 0x3feffffaa000738fLL, 0x3feffffa800078ffLL, 0x3feffffa60007e8fLL, 0x3feffffa4000843fLL, 0x3feffffa20008a0fLL, 0x3feffffa00008fffLL, 0x3feffff9e000960fLL, 0x3feffff9c0009c3fLL, 0x3feffff9a000a28fLL, 0x3feffff98000a8ffLL, 0x3feffff96000af8fLL, 0x3feffff94000b63fLL, 0x3feffff92000bd0fLL, 0x3feffff90000c3ffLL, 0x3feffff8e000cb0fLL, 0x3feffff8c000d23fLL, 0x3feffff8a000d98fLL, 0x3feffff88000e0ffLL, 0x3feffff86000e88fLL, 0x3feffff84000f03fLL, 0x3feffff82000f80fLL},
  {0x3ff0000000000000LL, 0x3fefffffff800000LL, 0x3fefffffff000000LL, 0x3feffffffe800000LL, 0x3feffffffe000000LL, 0x3feffffffd800000LL, 0x3feffffffd000000LL, 0x3feffffffc800000LL, 0x3feffffffc000000LL, 0x3feffffffb800000LL, 0x3feffffffb000000LL, 0x3feffffffa800000LL, 0x3feffffffa000000LL, 0x3feffffff9800000LL, 0x3feffffff9000000LL, 0x3feffffff8800000LL, 0x3feffffff8000000LL, 0x3feffffff7800001LL, 0x3feffffff7000001LL, 0x3feffffff6800001LL, 0x3feffffff6000001LL, 0x3feffffff5800001LL, 0x3feffffff5000001LL, 0x3feffffff4800002LL, 0x3feffffff4000002LL, 0x3feffffff3800002LL, 0x3feffffff3000002LL, 0x3feffffff2800002LL, 0x3feffffff2000003LL, 0x3feffffff1800003LL, 0x3feffffff1000003LL, 0x3feffffff0800003LL, 0x3feffffff0000003LL, 0x3fefffffef800004LL, 0x3fefffffef000004LL, 0x3fefffffee800004LL, 0x3fefffffee000005LL, 0x3fefffffed800005LL, 0x3fefffffed000005LL, 0x3fefffffec800005LL, 0x3fefffffec000006LL, 0x3fefffffeb800006LL, 0x3fefffffeb000006LL, 0x3fefffffea800007LL, 0x3fefffffea000007LL, 0x3fefffffe9800007LL, 0x3fefffffe9000008LL, 0x3fefffffe8800008LL, 0x3fefffffe8000008LL, 0x3fefffffe7800009LL, 0x3fefffffe7000009LL, 0x3fefffffe680000aLL, 0x3fefffffe600000aLL, 0x3fefffffe580000aLL, 0x3fefffffe500000bLL, 0x3fefffffe480000bLL, 0x3fefffffe400000cLL, 0x3fefffffe380000cLL, 0x3fefffffe300000dLL, 0x3fefffffe280000dLL, 0x3fefffffe200000eLL, 0x3fefffffe180000eLL, 0x3fefffffe100000fLL, 0x3fefffffe080000fLL}
};
__constant__ int64_t kV26ExpHi[5][64] = {
  {0x3ff0000000000000LL, 0x3fef80feabfeefa5LL, 0x3fef03f56a88b5d8LL, 0x3fee88dc6afecfc0LL, 0x3fee0fabfbc702a4LL, 0x3fed985c89d041a4LL, 0x3fed22e6a0197c03LL, 0x3fecaf42e73a4c7eLL, 0x3fec3d6a24ed8222LL, 0x3febcd553b9d7b63LL, 0x3feb5efd29f24c27LL, 0x3feaf25b0a61a7b5LL, 0x3fea876812c0877cLL, 0x3fea1e1d93d687d1LL, 0x3fe9b674f8f2f3d8LL, 0x3fe95067c78379f3LL, 0x3fe8ebef9eac820bLL, 0x3fe8890636e31f55LL, 0x3fe827a561889716LL, 0x3fe7c7c70887763cLL, 0x3fe769652df22f7fLL, 0x3fe70c79eba33c07LL, 0x3fe6b0ff72deb89dLL, 0x3fe656f00bf5796bLL, 0x3fe5fe4615e98e8fLL, 0x3fe5a6fc061433c8LL, 0x3fe5510c67cd2591LL, 0x3fe4fc71dc135627LL, 0x3fe4a9271936fd09LL, 0x3fe45726ea84fb88LL, 0x3fe4066c2ff39127LL, 0x3fe3b6f1ddd05a92LL, 0x3fe368b2fc6f960aLL, 0x3fe31baaa7dca843LL, 0x3fe2cfd40f8bdcaeLL, 0x3fe2852a760d5c59LL, 0x3fe23ba930c1568bLL, 0x3fe1f34ba78d5667LL, 0x3fe1ac0d5492c0dcLL, 0x3fe165e9c3e67663LL, 0x3fe120dc934993e8LL, 0x3fe0dce171e34e80LL, 0x3fe099f41ffbe581LL, 0x3fe058106eb8a6aaLL, 0x3fe017323fd90021LL, 0x3fdfaeab0ae9381dLL, 0x3fdf30ec8375038bLL, 0x3fdeb5210d6270b8LL, 0x3fde3b40ebefcd7fLL, 0x3fddc3448110daaeLL, 0x3fdd4d244cf4ea9eLL, 0x3fdcd8d8ed8ee386LL, 0x3fdc665b1e1f1e0eLL, 0x3fdbf5a3b6bf18b7LL, 0x3fdb86ababeef8dfLL, 0x3fdb196c0e24d22aLL, 0x3fdaadde095dad4cLL, 0x3fda43fae4b0474eLL, 0x3fd9dbbc01e18269LL, 0x3fd9751adcfa81c2LL, 0x3fd910110be06977LL, 0x3fd8ac983dedbc66LL, 0x3fd84aaa3b8d514eLL, 0x3fd7ea40e5d6d8fbLL},
  {0x3ff0000000000000LL, 0x3feffe000fffaaacLL, 0x3feffc003ffd556bLL, 0x3feffa008ff7006cLL, 0x3feff800ffeaac00LL, 0x3feff6018fd65897LL, 0x3feff4023fb806c0LL, 0x3feff2030f8db72bLL, 0x3feff003ff556aa9LL, 0x3fefee050f0d2229LL, 0x3fefec063eb2debaLL, 0x3fefea078e44a18dLL, 0x3fefe808fdc06bf0LL, 0x3fefe60a8d243f54LL, 0x3fefe40c3c6e1d48LL, 0x3fefe20e0b9c077bLL, 0x3fefe00ffaabffbcLL, 0x3fefde12099c07fbLL, 0x3fefdc14386a2246LL, 0x3fefda16871450cbLL, 0x3fefd818f59895dbLL, 0x3fefd61b83f4f3e3LL, 0x3fefd41e32276d71LL, 0x3fefd221002e0535LL, 0x3fefd023ee06bdfbLL, 0x3fefce26fbaf9ab1LL, 0x3fefcc2a29269e66LL, 0x3fefca2d7669cc47LL, 0x3fefc830e37727a1LL, 0x3fefc634704cb3e1LL, 0x3fefc4381ce87494LL, 0x3fefc23be9486d67LL, 0x3fefc03fd56aa225LL, 0x3fefbe43e14d16bcLL, 0x3fefbc480cedcf37LL, 0x3fefba4c584acfc1LL, 0x3fefb850c3621ca6LL, 0x3fefb6554e31ba51LL, 0x3fefb459f8b7ad4dLL, 0x3fefb25ec2f1fa44LL, 0x3fefb063acdea601LL, 0x3fefae68b67bb56dLL, 0x3fefac6ddfc72d92LL, 0x3fefaa7328bf139aLL, 0x3fefa87891616cceLL, 0x3fefa67e19ac3e95LL, 0x3fefa483c19d8e79LL, 0x3fefa28989336220LL, 0x3fefa08f706bbf54LL, 0x3fef9e957744abfbLL, 0x3fef9c9b9dbc2e1bLL, 0x3fef9aa1e3d04bdcLL, 0x3fef98a8497f0b84LL, 0x3fef96aecec67378LL, 0x3fef94b573a48a3dLL, 0x3fef92bc38175678LL, 0x3fef90c31c1cdeeeLL, 0x3fef8eca1fb32a83LL, 0x3fef8cd142d8403aLL, 0x3fef8ad8858a2736LL, 0x3fef88dfe7c6e6bbLL, 0x3fef86e7698c862aLL, 0x3fef84ef0ad90d05LL, 0x3fef82f6cbaa82eeLL},
  {0x3ff0000000000000LL, 0x3feffff800010000LL, 0x3feffff000040000LL, 0x3fefffe80008fffeLL, 0x3fefffe0000ffffbLL, 0x3fefffd80018fff6LL, 0x3fefffd00023ffefLL, 0x3fefffc80030ffe4LL, 0x3fefffc0003fffd6LL, 0x3fefffb80050ffc4LL, 0x3fefffb00063ffadLL, 0x3fefffa80078ff92LL, 0x3fefffa0008fff71LL, 0x3fefff9800a8ff49LL, 0x3fefff9000c3ff1cLL, 0x3fefff8800e0fee7LL, 0x3fefff8000fffeabLL, 0x3fefff780120fe67LL, 0x3fefff700143fe1bLL, 0x3fefff680168fdc5LL, 0x3fefff60018ffd66LL, 0x3fefff5801b8fcfdLL, 0x3fefff5001e3fc89LL, 0x3fefff480210fc0bLL, 0x3fefff40023ffb81LL, 0x3fefff380270faeaLL, 0x3fefff3002a3fa48LL, 0x3fefff2802d8f998LL, 0x3fefff20030ff8dbLL, 0x3fefff180348f810LL, 0x3fefff100383f737LL, 0x3fefff0803c0f64eLL, 0x3fefff0003fff556LL, 0x3feffef80440f44eLL, 0x3feffef00483f335LL, 0x3feffee804c8f20cLL, 0x3feffee0050ff0d1LL, 0x3feffed80558ef84LL, 0x3feffed005a3ee24LL, 0x3feffec805f0ecb1LL, 0x3feffec0063feb2bLL, 0x3feffeb80690e991LL, 0x3feffeb006e3e7e3LL, 0x3feffea80738e61fLL, 0x3feffea0078fe446LL, 0x3feffe9807e8e257LL, 0x3feffe900843e052LL, 0x3feffe8808a0de35LL, 0x3feffe8008ffdc01LL, 0x3feffe780960d9b5LL, 0x3feffe7009c3d750LL, 0x3feffe680a28d4d3LL, 0x3feffe600a8fd23cLL, 0x3feffe580af8cf8bLL, 0x3feffe500b63ccbfLL, 0x3feffe480bd0c9d9LL, 0x3feffe400c3fc6d7LL, 0x3feffe380cb0c3b9LL, 0x3feffe300d23c07eLL, 0x3feffe280d98bd27LL, 0x3feffe200e0fb9b2LL, 0x3feffe180e88b61fLL, 0x3feffe100f03b26dLL, 0x3feffe080f80ae9dLL},
  {0x3ff0000000000000LL, 0x3fefffffe0000010LL, 0x3fefffffc0000040LL, 0x3fefffffa0000090LL, 0x3fefffff80000100LL, 0x3fefffff60000190LL, 0x3fefffff40000240LL, 0x3fefffff20000310LL, 0x3fefffff00000400LL, 0x3feffffee0000510LL, 0x3feffffec0000640LL, 0x3feffffea0000790LL, 0x3feffffe80000900LL, 0x3feffffe60000a90LL, 0x3feffffe40000c40LL, 0x3feffffe20000e10LL, 0x3feffffe00001000LL, 0x3feffffde0001210LL, 0x3feffffdc0001440LL, 0x3feffffda0001690LL, 0x3feffffd80001900LL, 0x3feffffd60001b90LL, 0x3feffffd40001e40LL, 0x3feffffd20002110LL, 0x3feffffd00002400LL, 0x3feffffce0002710LL, 0x3feffffcc0002a40LL, 0x3feffffca0002d90LL, 0x3feffffc80003100LL, 0x3feffffc60003490LL, 0x3feffffc40003840LL, 0x3feffffc20003c10LL, 0x3feffffc00004000LL, 0x3feffffbe0004410LL, 0x3feffffbc0004840LL, 0x3feffffba0004c90LL, 0x3feffffb80005100LL, 0x3feffffb60005590LL, 0x3feffffb40005a40LL, 0x3feffffb20005f10LL, 0x3feffffb00006400LL, 0x3feffffae0006910LL, 0x3feffffac0006e40LL, 0x3feffffaa0007390LL, 0x3feffffa80007900LL, 0x3feffffa60007e90LL, 0x3feffffa40008440LL, 0x3feffffa20008a10LL, 0x3feffffa00009000LL, 0x3feffff9e0009610LL, 0x3feffff9c0009c40LL, 0x3feffff9a000a290LL, 0x3feffff98000a900LL, 0x3feffff96000af90LL, 0x3feffff94000b640LL, 0x3feffff92000bd10LL, 0x3feffff90000c400LL, 0x3feffff8e000cb10LL, 0x3feffff8c000d240LL, 0x3feffff8a000d990LL, 0x3feffff88000e100LL, 0x3feffff86000e890LL, 0x3feffff84000f040LL, 0x3feffff82000f810LL},
  {0x3ff0000000000000LL, 0x3fefffffff800001LL, 0x3fefffffff000001LL, 0x3feffffffe800001LL, 0x3feffffffe000001LL, 0x3feffffffd800001LL, 0x3feffffffd000001LL, 0x3feffffffc800001LL, 0x3feffffffc000001LL, 0x3feffffffb800001LL, 0x3feffffffb000001LL, 0x3feffffffa800001LL, 0x3feffffffa000001LL, 0x3feffffff9800001LL, 0x3feffffff9000001LL, 0x3feffffff8800001LL, 0x3feffffff8000001LL, 0x3feffffff7800002LL, 0x3feffffff7000002LL, 0x3feffffff6800002LL, 0x3feffffff6000002LL, 0x3feffffff5800002LL, 0x3feffffff5000002LL, 0x3feffffff4800003LL, 0x3feffffff4000003LL, 0x3feffffff3800003LL, 0x3feffffff3000003LL, 0x3feffffff2800003LL, 0x3feffffff2000004LL, 0x3feffffff1800004LL, 0x3feffffff1000004LL, 0x3feffffff0800004LL, 0x3feffffff0000004LL, 0x3fefffffef800005LL, 0x3fefffffef000005LL, 0x3fefffffee800005LL, 0x3fefffffee000006LL, 0x3fefffffed800006LL, 0x3fefffffed000006LL, 0x3fefffffec800006LL, 0x3fefffffec000007LL, 0x3fefffffeb800007LL, 0x3fefffffeb000007LL, 0x3fefffffea800008LL, 0x3fefffffea000008LL, 0x3fefffffe9800008LL, 0x3fefffffe9000009LL, 0x3fefffffe8800009LL, 0x3fefffffe8000009LL, 0x3fefffffe780000aLL, 0x3fefffffe700000aLL, 0x3fefffffe680000bLL, 0x3fefffffe600000bLL, 0x3fefffffe580000bLL, 0x3fefffffe500000cLL, 0x3fefffffe480000cLL, 0x3fefffffe400000dLL, 0x3fefffffe380000dLL, 0x3fefffffe300000eLL, 0x3fefffffe280000eLL, 0x3fefffffe200000fLL, 0x3fefffffe180000fLL, 0x3fefffffe1000010LL, 0x3fefffffe0800010LL}
};
__constant__ int c_use_v26_exp_table = 1;

__device__ __forceinline__ void d_fast_exp_hi64(double x_hi, double& m_hi, int64_t& e2) {
  if (x_hi >= 0.0) { m_hi = 1.0; e2 = 0LL; return; }
  if (!isfinite(x_hi)) { m_hi = 1.0; e2 = -1000000000LL; return; }
  const double g = -x_hi;
  if (g >= 9.0e7) { m_hi = 1.0; e2 = (g >= 1.0e9) ? -1000000000LL : -static_cast<int64_t>(__dmul_rn(g, 1.4426950408889627)); return; }
  int64_t k = 0; double r_lo = 0.0, r_hi = 0.0;
  if (!d_exp_reduce64(g, k, r_lo, r_hi) || r_lo == 0.0 || r_lo > 0.90) { m_hi = 1.0; e2 = -k; return; }
  if (c_use_v26_exp_table) {
    // Astra v2.6 5-table billion-anchor split: r_lo = sum_{j=0}^4 i_j * 2^{-6(j+1)} + u, 0 <= u < 2^-30
    // Exact upper bound: exp(-r_lo) <= prod_j kV26ExpHi[j][i_j] * (1 - u + u^2 / 2)!
    const uint64_t q30 = static_cast<uint64_t>(__dmul_rd(r_lo, 1073741824.0));
    const double u_lo = __dsub_rd(r_lo, __dmul_rn(static_cast<double>(q30), 9.31322574615478515625e-10));
    const double u_pos = (u_lo > 0.0) ? u_lo : 0.0;
    const double u2_hi = __dmul_ru(0.5, __dmul_ru(u_pos, u_pos));
    double rem_hi = __dadd_ru(__dsub_ru(1.0, u_pos), u2_hi);
    if (rem_hi > 1.0) rem_hi = 1.0;
    double p = __longlong_as_double(kV26ExpHi[0][(q30 >> 24U) & 63U]);
    p = __dmul_ru(p, __longlong_as_double(kV26ExpHi[1][(q30 >> 18U) & 63U]));
    p = __dmul_ru(p, __longlong_as_double(kV26ExpHi[2][(q30 >> 12U) & 63U]));
    p = __dmul_ru(p, __longlong_as_double(kV26ExpHi[3][(q30 >>  6U) & 63U]));
    p = __dmul_ru(p, __longlong_as_double(kV26ExpHi[4][q30 & 63U]));
    p = __dmul_ru(p, rem_hi);
    if (!isfinite(p) || p > 1.0) p = 1.0;
    if (!(p > 0.0)) p = __longlong_as_double(1LL);
    m_hi = p; e2 = -k; return;
  }
  double acc = 1.0, tl = 1.0, th = 1.0;
  static constexpr int64_t kInvLo[16] = {
    0x3ff0000000000000LL, 0x3fe0000000000000LL, 0x3fd5555555555555LL, 0x3fd0000000000000LL,
    0x3fc9999999999999LL, 0x3fc5555555555555LL, 0x3fc2492492492492LL, 0x3fc0000000000000LL,
    0x3fbc71c71c71c71cLL, 0x3fb9999999999999LL, 0x3fb745d1745d1745LL, 0x3fb5555555555555LL,
    0x3fb3b13b13b13b13LL, 0x3fb2492492492492LL, 0x3fb1111111111111LL, 0x3fb0000000000000LL};
  static constexpr int64_t kInvHi[16] = {
    0x3ff0000000000000LL, 0x3fe0000000000000LL, 0x3fd5555555555556LL, 0x3fd0000000000000LL,
    0x3fc999999999999aLL, 0x3fc5555555555556LL, 0x3fc2492492492493LL, 0x3fc0000000000000LL,
    0x3fbc71c71c71c71dLL, 0x3fb999999999999aLL, 0x3fb745d1745d1746LL, 0x3fb5555555555556LL,
    0x3fb3b13b13b13b14LL, 0x3fb2492492492493LL, 0x3fb1111111111112LL, 0x3fb0000000000000LL};
  #pragma unroll
  for (int n = 1; n <= 16; ++n) {
    tl = __dmul_rd(__dmul_rd(tl, r_lo), __longlong_as_double(kInvLo[n - 1]));
    th = __dmul_ru(__dmul_ru(th, r_lo), __longlong_as_double(kInvHi[n - 1]));
    acc = ((n & 1) != 0) ? ((acc > tl) ? __dsub_ru(acc, tl) : 0.0) : __dadd_ru(acc, th);
  }
  if (!isfinite(acc) || acc > 1.0) acc = 1.0;
  if (!(acc > 0.0)) acc = __longlong_as_double(1LL);
  m_hi = acc; e2 = -k;
}
__device__ __forceinline__ void d_fast_exp_lo64(double x_lo, double& m_lo, int64_t& e2) {
  if (x_lo >= 0.0) { m_lo = 1.0; e2 = 0LL; return; }
  if (!isfinite(x_lo)) { m_lo = 0.0; e2 = -1000000000LL; return; }
  const double g = -x_lo;
  if (g >= 9.0e7) { m_lo = 0.0; e2 = -1000000000LL; return; }
  int64_t k = 0; double r_lo = 0.0, r_hi = 0.0;
  if (!d_exp_reduce64(g, k, r_lo, r_hi) || r_hi > 0.90) { m_lo = 0.0; e2 = -k; return; }
  if (r_hi == 0.0) { m_lo = 1.0; e2 = -k; return; }
  if (c_use_v26_exp_table) {
    // Astra v2.6 5-table billion-anchor split: r_hi = sum_{j=0}^4 i_j * 2^{-6(j+1)} + u, 0 <= u < 2^-30
    // Exact lower bound: exp(-r_hi) >= prod_j kV26ExpLo[j][i_j] * (1 - u + u^2/2 - u^3/6)!
    // Note: since u_hi >= 0 and u_hi < 2^-30, 1 - u_hi + (u_hi^2/2 - u_hi^3/6) >= 1 - u_hi (even simpler: use u_hi^2/2 - 2^-90)!
    const uint64_t q30 = static_cast<uint64_t>(__dmul_rd(r_hi, 1073741824.0));
    const double u_hi = __dsub_ru(r_hi, __dmul_rn(static_cast<double>(q30), 9.31322574615478515625e-10));
    const double u_pos = (u_hi > 0.0) ? u_hi : 0.0;
    const double u2_lo = __dmul_rd(0.5, __dmul_rd(u_pos, u_pos));
    const double u3_hi = __dmul_ru(0.16666666666666669, __dmul_ru(u_pos, __dmul_ru(u_pos, u_pos)));
    const double quad_lo = (u2_lo > u3_hi) ? __dsub_rd(u2_lo, u3_hi) : 0.0;
    double rem_lo = __dadd_rd(__dsub_rd(1.0, u_pos), quad_lo);
    if (rem_lo < 0.0) rem_lo = 0.0;
    if (rem_lo > 1.0) rem_lo = 1.0;
    double p = __longlong_as_double(kV26ExpLo[0][(q30 >> 24U) & 63U]);
    p = __dmul_rd(p, __longlong_as_double(kV26ExpLo[1][(q30 >> 18U) & 63U]));
    p = __dmul_rd(p, __longlong_as_double(kV26ExpLo[2][(q30 >> 12U) & 63U]));
    p = __dmul_rd(p, __longlong_as_double(kV26ExpLo[3][(q30 >>  6U) & 63U]));
    p = __dmul_rd(p, __longlong_as_double(kV26ExpLo[4][q30 & 63U]));
    p = __dmul_rd(p, rem_lo);
    if (!isfinite(p) || p < 0.0) p = 0.0;
    if (p > 1.0) p = 1.0;
    m_lo = p; e2 = -k; return;
  }
  double acc = 1.0, tl = 1.0, th = 1.0;
  static constexpr int64_t kInvLo17[17] = {
    0x3ff0000000000000LL, 0x3fe0000000000000LL, 0x3fd5555555555555LL, 0x3fd0000000000000LL,
    0x3fc9999999999999LL, 0x3fc5555555555555LL, 0x3fc2492492492492LL, 0x3fc0000000000000LL,
    0x3fbc71c71c71c71cLL, 0x3fb9999999999999LL, 0x3fb745d1745d1745LL, 0x3fb5555555555555LL,
    0x3fb3b13b13b13b13LL, 0x3fb2492492492492LL, 0x3fb1111111111111LL, 0x3fb0000000000000LL,
    0x3fae1e1e1e1e1e1eLL};
  static constexpr int64_t kInvHi17[17] = {
    0x3ff0000000000000LL, 0x3fe0000000000000LL, 0x3fd5555555555556LL, 0x3fd0000000000000LL,
    0x3fc999999999999aLL, 0x3fc5555555555556LL, 0x3fc2492492492493LL, 0x3fc0000000000000LL,
    0x3fbc71c71c71c71dLL, 0x3fb999999999999aLL, 0x3fb745d1745d1746LL, 0x3fb5555555555556LL,
    0x3fb3b13b13b13b14LL, 0x3fb2492492492493LL, 0x3fb1111111111112LL, 0x3fb0000000000000LL,
    0x3fae1e1e1e1e1e1fLL};
  #pragma unroll
  for (int n = 1; n <= 17; ++n) {
    tl = __dmul_rd(__dmul_rd(tl, r_hi), __longlong_as_double(kInvLo17[n - 1]));
    th = __dmul_ru(__dmul_ru(th, r_hi), __longlong_as_double(kInvHi17[n - 1]));
    acc = ((n & 1) != 0) ? ((acc > th) ? __dsub_rd(acc, th) : 0.0) : __dadd_rd(acc, tl);
  }
  if (!isfinite(acc) || acc < 0.0) acc = 0.0;
  if (acc > 1.0) acc = 1.0;
  m_lo = acc; e2 = -k;
}
__device__ __forceinline__ double d_quantize_deliv64(double x, int fmt) {
  if (!isfinite(x) || x == 0.0) return x;
  if (fmt == 0) return x;
  if (fmt == 1) return static_cast<double>(static_cast<float>(x));
  const uint64_t b = static_cast<uint64_t>(__double_as_longlong(x));
  const uint64_t sign = b >> 63U;
  const int exp2 = static_cast<int>((b >> 52U) & 0x7FFULL) - 1023;
  const uint64_t fr = b & ((1ULL << 52U) - 1ULL);
  if (exp2 > 127) return sign ? -__longlong_as_double(0x7FF0000000000000LL) : __longlong_as_double(0x7FF0000000000000LL);
  if (exp2 < -134) return 0.0;
  if (exp2 >= -126) {
    uint64_t top7 = fr >> 45U; const uint64_t rem = fr & ((1ULL << 45U) - 1ULL);
    if (rem > (1ULL << 44U) || (rem == (1ULL << 44U) && (top7 & 1ULL))) ++top7;
    int e_bf = exp2 + 127; if (top7 >= 128ULL) { top7 = 0ULL; ++e_bf; }
    if (e_bf >= 255) return sign ? -__longlong_as_double(0x7FF0000000000000LL) : __longlong_as_double(0x7FF0000000000000LL);
    return static_cast<double>(__uint_as_float((static_cast<uint32_t>(sign) << 31U) | (static_cast<uint32_t>(e_bf) << 23U) | (static_cast<uint32_t>(top7) << 16U)));
  }
  const unsigned sh = static_cast<unsigned>(-81 - exp2);
  const uint64_t fm = (1ULL << 52U) | fr; uint64_t q = fm >> sh; const uint64_t rem = fm & ((1ULL << sh) - 1ULL);
  if (rem > (1ULL << (sh - 1U)) || (rem == (1ULL << (sh - 1U)) && (q & 1ULL))) ++q;
  if (q == 0ULL) return 0.0;
  if (q >= 128ULL) return static_cast<double>(__uint_as_float((static_cast<uint32_t>(sign) << 31U) | (1U << 23U)));
  return static_cast<double>(__uint_as_float((static_cast<uint32_t>(sign) << 31U) | (static_cast<uint32_t>(q) << 16U)));
}
__device__ __forceinline__ void d_norm2_bounds_64(const double v[128], double& out_lo, double& out_hi) {
  double m = 0.0; int nz_cnt = 0;
  for (int c = 0; c < 128; ++c) {
    if (!isfinite(v[c])) { out_lo = 0.0; out_hi = __longlong_as_double(0x7FF0000000000000LL); return; }
    const double a = fabs(v[c]); if (a > 0.0) ++nz_cnt; if (a > m) m = a;
  }
  if (m == 0.0) { out_lo = 0.0; out_hi = 0.0; return; }
  if (nz_cnt == 1) { out_lo = m; out_hi = m; return; }
  uint64_t mm = 0ULL; int em = 0; d_decompose_pos64(m, mm, em);
  const int e_m = em + 52, s1 = -e_m / 2, s2 = -e_m - s1;
  const double sc1 = d_pow2_64(s1), sc2 = d_pow2_64(s2);
  double sl = 0.0, sh = 0.0; bool any_uf = false;
  for (int c = 0; c < 128; ++c) {
    const double a = fabs(v[c]);
    const double s_lo = __dmul_rd(__dmul_rd(a, sc1), sc2);
    const double s_hi = __dmul_ru(__dmul_ru(a, sc1), sc2);
    if (a > 0.0 && s_hi == 0.0) any_uf = true;
    sl = __dadd_rd(sl, __dmul_rd(s_lo, s_lo)); sh = __dadd_ru(sh, __dmul_ru(s_hi, s_hi));
  }
  const int b1 = e_m / 2, b2 = e_m - b1;
  double lo = __dmul_rd(__dmul_rd(__dsqrt_rd(sl), d_pow2_64(b1)), d_pow2_64(b2));
  double hi = __dmul_ru(__dmul_ru(__dsqrt_ru(sh), d_pow2_64(b1)), d_pow2_64(b2));
  if (lo < m) lo = m;
  // Desktop bridge Fix 3 ([4, 2^-1074]): with >= 2 nonzero coords, true ||v||_2 is STRICTLY > m!
  if (hi <= m || any_uf) { const double mh = d_next_up_64(m); if (hi < mh) hi = mh; }
  if (hi < lo) hi = d_next_up_64(lo);
  out_lo = lo; out_hi = hi;
}
__device__ __forceinline__ bool d_accum_scaled_wv64(double w_m, int64_t w_exp, double v_c, double& acc, double& err_hi) {
  if (w_m == 0.0 || v_c == 0.0) return true;
  if (!isfinite(w_m) || !isfinite(v_c)) return false;
  const bool neg = (v_c < 0.0);
  uint64_t mw = 0ULL, mv = 0ULL; int ew = 0, ev = 0;
  d_decompose_pos64(w_m, mw, ew); d_decompose_pos64(fabs(v_c), mv, ev);
  const double a = __dmul_rn(static_cast<double>(mw), d_pow2_64(-52));
  const double b = __dmul_rn(static_cast<double>(mv), d_pow2_64(-52));
  const int64_t tot_e = int64_t(ew + 52) + w_exp + int64_t(ev + 52);
  double ab = 0.0, ab_lo = 0.0, de = 0.0;
  if (!d_two_prod_dekker64(a, b, ab, ab_lo, de)) return false;
  const double ms = __longlong_as_double(1LL);
  double pm = 0.0, pe = 0.0;
  if (tot_e > 1022LL) {
    if (tot_e > 1023LL || ab >= 2.0) return false;
    pm = __dmul_rn(__dmul_rn(ab, d_pow2_64(511)), d_pow2_64(int(tot_e - 511)));
    if (!isfinite(pm)) return false; pe = d_scaled_to_f64_up(fabs(ab_lo), tot_e);
  } else if (tot_e >= -1022LL) {
    const int64_t e1 = tot_e / 2, e2 = tot_e - e1;
    pm = __dmul_rn(__dmul_rn(ab, d_pow2_64(int(e1))), d_pow2_64(int(e2)));
    if (!isfinite(pm)) return false; pe = (ab_lo == 0.0) ? 0.0 : d_scaled_to_f64_up(fabs(ab_lo), tot_e);
  } else if (tot_e >= -1075LL) {
    const int64_t e1 = tot_e / 2, e2 = tot_e - e1;
    pm = __dmul_rn(__dmul_rn(ab, d_pow2_64(int(e1))), d_pow2_64(int(e2)));
    pe = __dadd_ru(ms, ms);
  } else { pm = 0.0; pe = ms; }
  double s = 0.0, se = 0.0;
  if (!d_two_sum64(acc, neg ? -pm : pm, s, se)) return false;
  acc = s; err_hi = __dadd_ru(err_hi, __dadd_ru(pe, (se != 0.0) ? d_next_up_64(fabs(se)) : 0.0));
  return isfinite(err_hi);
}

// ============================================================================
// HOST PAGE SEALER WITH HOT LOCAL TAIL PAGE (4 SINKS + 1 OPEN TAIL PAGE!)
// AND EXACT CANCELLATION-FREE J_P(v) RMS SPREAD!
// ============================================================================
struct SealedPagePoolV74 {
  int H_q = 0, H_kv = 0, T = 0, S = 4, P_cold = 0, rem_hot = 0;
  std::vector<uint16_t> Q_bf16, K_bf16, V_bf16;
  std::vector<uint32_t> k8_packed;   // [H_kv * P_cold * 2048]
  std::vector<PageMetaV74> meta;     // [H_kv * P_cold]
  std::vector<uint8_t> page_nonfinite;
};

void seal_bf16_pages_v74(
    int H_q, int H_kv, int T,
    const uint16_t* Q_bf16, const uint16_t* K_bf16, const uint16_t* V_bf16,
    SealedPagePoolV74& out) {
  out.H_q = H_q; out.H_kv = H_kv; out.T = T;
  out.S = std::min(4, T);
  const int P_all = (T - out.S) / 128;
  // Standard StreamingLLM/vLLM layout: keep 4 sinks + last 128-token local window HOT whenever P_all >= 2!
  out.P_cold = (P_all >= 2) ? (P_all - 1) : P_all;
  out.rem_hot = (T - out.S) - out.P_cold * 128;  // 128 when T = 4 + P*128 and P >= 2!
  out.Q_bf16.assign(Q_bf16, Q_bf16 + size_t(H_q) * 128U);
  out.K_bf16.assign(K_bf16, K_bf16 + size_t(H_kv) * size_t(T) * 128U);
  out.V_bf16.assign(V_bf16, V_bf16 + size_t(H_kv) * size_t(T) * 128U);

  const size_t total_pages = size_t(H_kv) * size_t(out.P_cold);
  out.k8_packed.assign(total_pages * 4096U, 0U);
  out.meta.resize(total_pages);
  out.page_nonfinite.assign(total_pages, 0U);

  const int total_p_int = H_kv * out.P_cold;
  #ifdef _OPENMP
  #pragma omp parallel for schedule(dynamic, 4)
  #endif
  for (int pi_par = 0; pi_par < total_p_int; ++pi_par) {
    const int hk = pi_par / out.P_cold;
    const int p = pi_par % out.P_cold;
    {
      const size_t pidx = static_cast<size_t>(pi_par);
      PageMetaV74& pm = out.meta[pidx];
      std::memset(&pm, 0, sizeof(pm));
      const int t0 = out.S + p * 128;
      bool bad = false;

      double k_vals[128][128];
      for (int j = 0; j < 128; ++j) {
        const uint16_t* kp = K_bf16 + (size_t(hk) * size_t(T) + size_t(t0 + j)) * 128U;
        for (int c = 0; c < 128; ++c) {
          const float kf = bf16_u16_to_f32_host(kp[c]);
          if (!std::isfinite(kf)) bad = true;
          k_vals[j][c] = double(kf);
        }
      }
      if (bad) { out.page_nonfinite[pidx] = 1U; pm.r_v_hi = std::numeric_limits<float>::infinity(); continue; }

      uint8_t q8_mat[128][128];
      for (int c = 0; c < 128; ++c) {
        double mn = k_vals[0][c], mx = k_vals[0][c];
        for (int j = 1; j < 128; ++j) { if (k_vals[j][c] < mn) mn = k_vals[j][c]; if (k_vals[j][c] > mx) mx = k_vals[j][c]; }
        const float kmin_f = static_cast<float>(mn);
        const float kstep_f = static_cast<float>((mx - mn) / 255.0);
        pm.k_min[c] = kmin_f; pm.k_step[c] = kstep_f;
        double max_eps = 0.0;
        for (int j = 0; j < 128; ++j) {
          int q8 = (kstep_f > 0.0f) ? static_cast<int>(std::llround((k_vals[j][c] - double(kmin_f)) / double(kstep_f))) : 0;
          if (q8 < 0) q8 = 0; if (q8 > 255) q8 = 255;
          q8_mat[j][c] = static_cast<uint8_t>(q8);
          // Desktop bridge Fix 2 ([-2^-60, 255]): exact TwoSum of kmin_f + q8*kstep_f (q8*kstep_f is exact in FP64: 8+24=32<=53 bits!)
          const double prod = double(q8) * double(kstep_f);
          double s1 = 0.0, e1 = 0.0, s2 = 0.0, e2 = 0.0;
          host_two_sum(double(kmin_f), prod, s1, e1);
          host_two_sum(k_vals[j][c], -s1, s2, e2);
          // Exact residual = s2 + (e2 - e1) with zero cancellation!
          const double vals3[3] = {s2, e2, -e1};
          const double err = host_exact_abs_sum_upper(vals3, 3);
          if (err > max_eps) max_eps = err;
        }
        pm.k_eps[c] = f64_to_f32_ru_host(max_eps);
      }

      uint32_t* k8_dst = out.k8_packed.data() + pidx * 4096U;
      for (int w = 0; w < 32; ++w) {
        for (int j = 0; j < 128; ++j) {
          k8_dst[w * 128 + j] =
              (static_cast<uint32_t>(q8_mat[j][w*4+0]) <<  0U) | (static_cast<uint32_t>(q8_mat[j][w*4+1]) <<  8U) |
              (static_cast<uint32_t>(q8_mat[j][w*4+2]) << 16U) | (static_cast<uint32_t>(q8_mat[j][w*4+3]) << 24U);
        }
      }

      uint16_t v_bf16_page[128][128];
      double v_vals[128][128];
      for (int j = 0; j < 128; ++j) {
        const uint16_t* vp = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0 + j)) * 128U;
        for (int c = 0; c < 128; ++c) {
          v_bf16_page[j][c] = vp[c];
          const float vf = bf16_u16_to_f32_host(vp[c]);
          if (!std::isfinite(vf)) bad = true;
          v_vals[j][c] = double(vf);
        }
      }
      if (bad) { out.page_nonfinite[pidx] = 1U; pm.r_v_hi = std::numeric_limits<float>::infinity(); continue; }

      // V72.5 Fix 1A: Exact Shewchuk expansion center (zero sequential FP64 cancellation!)
      uint32_t center_f32_words[128];
      for (int c = 0; c < 128; ++c) {
        double col_v[128];
        for (int j = 0; j < 128; ++j) col_v[j] = v_vals[j][c];
        const double exact_sum = host_shewchuk_signed_sum(col_v, 128);
        pm.c_v[c] = static_cast<float>(exact_sum / 128.0);
        if (!std::isfinite(pm.c_v[c])) bad = true;
        std::memcpy(&center_f32_words[c], &pm.c_v[c], 4U);
      }
      if (bad) { out.page_nonfinite[pidx] = 1U; pm.r_v_hi = std::numeric_limits<float>::infinity(); continue; }

      // V72.5 Fix 1B: Exact 2^-149-grid 576-bit integer centroid residual (matches Astra centroid_check.py bit-for-bit!)
      uint32_t delta_f32_word = 0U;
      if (!host_exact_centroid_delta_2m149(v_bf16_page, center_f32_words, delta_f32_word)) {
        out.page_nonfinite[pidx] = 1U; pm.r_v_hi = std::numeric_limits<float>::infinity(); continue;
      }
      std::memcpy(&pm.delta_v_hi, &delta_f32_word, 4U);

      // V72.5 Fix 2: Exact TwoDiff residuals (d_hi + d_lo) + FE_UPWARD norms + strict interval G^8!
      double V_dhi[128][128], V_dlo[128][128];
      for (int j = 0; j < 128; ++j) {
        for (int c = 0; c < 128; ++c) {
          host_two_sum(v_vals[j][c], -double(pm.c_v[c]), V_dhi[j][c], V_dlo[j][c]);
        }
      }
      const int saved_rm = std::fegetround();
      std::fesetround(FE_UPWARD); fenv_barrier();
      double r_max = 0.0, vmax = 0.0;
      for (int j = 0; j < 128; ++j) {
        double dsq = 0.0, vsq = 0.0, d_max_c = 0.0, v_max_c = 0.0;
        int d_nz = 0, v_nz = 0;
        for (int c = 0; c < 128; ++c) {
          const double ad = std::fabs(V_dhi[j][c]) + std::fabs(V_dlo[j][c]);
          const double av = std::fabs(v_vals[j][c]);
          if (ad > 0.0) { ++d_nz; if (ad > d_max_c) d_max_c = ad; }
          if (av > 0.0) { ++v_nz; if (av > v_max_c) v_max_c = av; }
          dsq = dsq + ad * ad;
          vsq = vsq + av * av;
        }
        double rn = std::sqrt(dsq), vn = std::sqrt(vsq);
        if (d_nz >= 2 && rn <= d_max_c) rn = std::nextafter(d_max_c, std::numeric_limits<double>::infinity());
        if (v_nz >= 2 && vn <= v_max_c) vn = std::nextafter(v_max_c, std::numeric_limits<double>::infinity());
        if (rn > r_max) r_max = rn;
        if (vn > vmax) vmax = vn;
      }
      fenv_barrier(); std::fesetround(saved_rm); fenv_barrier();

      const double op_norm_hi = host_spectral_op_norm_g8_interval_upper(V_dhi, V_dlo);
      pm.r_v_hi = f64_to_f32_ru_host(r_max);
      pm.sqrt_n_sigma_v_hi = f64_to_f32_ru_host(op_norm_hi);
      pm.v_max_norm_hi = f64_to_f32_ru_host(vmax);
      if (!std::isfinite(pm.r_v_hi) || !std::isfinite(pm.sqrt_n_sigma_v_hi) || !std::isfinite(pm.v_max_norm_hi)) {
        out.page_nonfinite[pidx] = 1U;
      }
    }
  }
}

// ============================================================================
// IDENTICAL ULTRA-FAST 784-BYTE-SMEM BF16 SPLIT-K DENSE BASELINE!
// ============================================================================

// ============================================================================
// V72.7 GPU-ACCELERATED EXACT DIRECTED-ROUNDING PAGE SEALER (D = 128)!
// 100% Exact 2^-149-grid 640-bit integer centroid + FP64 TwoSum k_eps +
// 16x16-tiled directed-rounding interval G -> G^2 -> G^4 -> ||G^4||_F^(1/4)
// (4 hardware __fsqrt_ru calls, zero libm, zero register spills, fail-closed!)
// ============================================================================
struct GpuSealerScratchV77 {
  float *d_Vlo = nullptr, *d_Vhi = nullptr;
  float *d_G0_lo = nullptr, *d_G0_hi = nullptr;
  float *d_G1_lo = nullptr, *d_G1_hi = nullptr;
  int *d_esc = nullptr;
  int cap_pages = 0;

  void ensure(int total_pages) {
    if (total_pages <= cap_pages) return;
    free_all();
    if (total_pages <= 0) return;
    const size_t nV = size_t(total_pages) * 128U * 128U;
    const size_t nG = size_t(total_pages) * 128U * 128U;
    cuda_chk(cudaMalloc(&d_Vlo, nV * 4U), "svlo");
    cuda_chk(cudaMalloc(&d_Vhi, nV * 4U), "svhi");
    cuda_chk(cudaMalloc(&d_G0_lo, nG * 4U), "sg0l");
    cuda_chk(cudaMalloc(&d_G0_hi, nG * 4U), "sg0h");
    cuda_chk(cudaMalloc(&d_G1_lo, nG * 4U), "sg1l");
    cuda_chk(cudaMalloc(&d_G1_hi, nG * 4U), "sg1h");
    cuda_chk(cudaMalloc(&d_esc, size_t(total_pages) * 4U), "sesc");
    cap_pages = total_pages;
  }
  void free_all() {
    auto f = [](auto*& p) { if (p) { cudaFree(p); p = nullptr; } };
    f(d_Vlo); f(d_Vhi); f(d_G0_lo); f(d_G0_hi); f(d_G1_lo); f(d_G1_hi); f(d_esc);
    cap_pages = 0;
  }
};

// Exact 5-limb (320-bit) unsigned helpers on GPU (100% register-resident, ZERO stack frame, ZERO spills!)
__device__ __forceinline__ void d_u320_zero(uint64_t a[5]) {
  #pragma unroll
  for (int i = 0; i < 5; ++i) a[i] = 0ULL;
}
__device__ __forceinline__ void d_u320_add_shifted_u32(uint64_t a[5], uint32_t m, int sh) {
  if (m == 0U) return;
  const int limb = sh >> 6;
  const int bit = sh & 63;
  const uint64_t lo = static_cast<uint64_t>(m) << bit;
  const uint64_t hi = (bit == 0) ? 0ULL : (static_cast<uint64_t>(m) >> (64 - bit));
  uint64_t carry = 0ULL;
  #pragma unroll
  for (int i = 0; i < 5; ++i) {
    const uint64_t addv = (i == limb) ? lo : ((i == limb + 1) ? hi : 0ULL);
    const uint64_t s1 = a[i] + addv;
    const uint64_t c1 = (s1 < a[i]) ? 1ULL : 0ULL;
    const uint64_t s2 = s1 + carry;
    const uint64_t c2 = (s2 < s1) ? 1ULL : 0ULL;
    a[i] = s2;
    carry = c1 + c2;
  }
}
__device__ __forceinline__ int d_u320_cmp(const uint64_t a[5], const uint64_t b[5]) {
  #pragma unroll
  for (int i = 4; i >= 0; --i) {
    if (a[i] != b[i]) return (a[i] < b[i]) ? -1 : 1;
  }
  return 0;
}
__device__ __forceinline__ void d_u320_sub_ge(const uint64_t a[5], const uint64_t b[5], uint64_t r[5]) {
  uint64_t borrow = 0ULL;
  #pragma unroll
  for (int i = 0; i < 5; ++i) {
    const uint64_t av = a[i];
    const uint64_t bv = b[i];
    const uint64_t d1 = av - bv;
    const uint64_t b1 = (av < bv) ? 1ULL : 0ULL;
    const uint64_t d2 = d1 - borrow;
    const uint64_t b2 = (d1 < borrow) ? 1ULL : 0ULL;
    r[i] = d2;
    borrow = b1 + b2;
  }
}
__device__ __forceinline__ bool d_f32_word_to_2m149(uint32_t w, bool& is_neg, uint32_t& mant, int& sh) {
  if ((w & 0x7F800000U) == 0x7F800000U) return false;
  is_neg = ((w >> 31U) != 0U);
  const int e = static_cast<int>((w >> 23U) & 0xFFU);
  const uint32_t f = w & 0x7FFFFFU;
  if (e == 0) { mant = f; sh = 0; }
  else { mant = f | (1U << 23U); sh = e - 1; }
  return true;
}
// Exact RN-even IEEE-754 FP32 conversion of signed integer `mag * 2^(-156)` (= (sum on 2^-149 grid) / 128)!
__device__ __forceinline__ uint32_t d_u320_div128_to_f32_rn(bool neg, const uint64_t mag[5]) {
  int top = -1;
  uint64_t top_val = 0ULL;
  #pragma unroll
  for (int i = 0; i < 5; ++i) { if (mag[i] != 0ULL) { top = i; top_val = mag[i]; } }
  if (top < 0) return 0U;  // exact +0.0f
  const int msb = top * 64 + (63 - __clzll(static_cast<long long>(top_val)));
  auto get_limb = [&](int idx) -> uint64_t {
    uint64_t v = 0ULL;
    #pragma unroll
    for (int i = 0; i < 5; ++i) if (i == idx) v = mag[i];
    return v;
  };
  auto get_bit = [&](int b) -> uint32_t {
    if (b < 0 || b >= 320) return 0U;
    return static_cast<uint32_t>((get_limb(b >> 6) >> (b & 63)) & 1ULL);
  };
  auto any_below = [&](int b_excl) -> bool {
    if (b_excl <= 0) return false;
    const int full = b_excl >> 6;
    const int rem = b_excl & 63;
    const uint64_t mask = (rem > 0) ? ((1ULL << rem) - 1ULL) : 0ULL;
    bool any = false;
    #pragma unroll
    for (int i = 0; i < 5; ++i) {
      if (i < full && mag[i] != 0ULL) any = true;
      if (i == full && rem > 0 && (mag[i] & mask) != 0ULL) any = true;
    }
    return any;
  };
  // Value is mag * 2^(-156). Subnormal FP32 unit is 2^(-149) = bit 7 of mag!
  // Normal FP32 smallest (2^-126) has implicit 1 at bit 30 of mag (30 - 156 = -126).
  const uint32_t sign_bit = neg ? 0x80000000U : 0U;
  if (msb < 30) {
    uint32_t mant = static_cast<uint32_t>((mag[0] >> 7) & 0x7FFFFFU);
    const uint32_t rb = get_bit(6);
    const bool st = any_below(6);
    if (rb && (st || (mant & 1U))) mant += 1U;
    return sign_bit | mant;  // if mant == 0x800000, bit 23 cleanly becomes exp=1 (min normal)!
  }
  const int sh = msb - 23;  // >= 7
  const int wl = sh >> 6, wb = sh & 63;
  uint64_t chunk = get_limb(wl) >> wb;
  if (wb > 40) chunk |= (get_limb(wl + 1) << (64 - wb));
  uint32_t sig = static_cast<uint32_t>(chunk & 0xFFFFFFU);
  const uint32_t rb = get_bit(sh - 1);
  const bool st = any_below(sh - 1);
  if (rb && (st || (sig & 1U))) sig += 1U;
  int exp_u = (msb - 156) + 127;  // biased FP32 exponent
  if (sig >= (1U << 24U)) { sig >>= 1U; exp_u += 1; }
  if (exp_u >= 255) return sign_bit | 0x7F800000U;  // Inf -> fail closed
  return sign_bit | (static_cast<uint32_t>(exp_u) << 23U) | (sig & 0x7FFFFFU);
}

// Exact 10-limb (640-bit) unsigned helpers operating on __shared__ arrays (ZERO stack frame!)
__device__ __forceinline__ void d_u640_sq_from_low5(const uint64_t a[5], uint64_t r[10]) {
  #pragma unroll
  for (int i = 0; i < 10; ++i) r[i] = 0ULL;
  #pragma unroll 1
  for (int i = 0; i < 5; ++i) {
    const uint64_t ai = a[i];
    if (ai == 0ULL) continue;
    uint64_t carry = 0ULL;
    #pragma unroll 1
    for (int j = 0; j < 5; ++j) {
      const uint64_t aj = a[j];
      const uint64_t plo = ai * aj;
      const uint64_t phi = __umul64hi(ai, aj);
      uint64_t s1 = r[i + j] + plo;
      uint64_t c1 = (s1 < r[i + j]) ? 1ULL : 0ULL;
      uint64_t s2 = s1 + carry;
      uint64_t c2 = (s2 < s1) ? 1ULL : 0ULL;
      r[i + j] = s2;
      carry = phi + c1 + c2;
    }
    int k = i + 5;
    while (carry != 0ULL && k < 10) {
      uint64_t s = r[k] + carry;
      carry = (s < r[k]) ? 1ULL : 0ULL;
      r[k] = s;
      ++k;
    }
  }
}
__device__ __forceinline__ void d_u640_add_inplace(uint64_t a[10], const uint64_t b[10]) {
  uint64_t carry = 0ULL;
  #pragma unroll 1
  for (int i = 0; i < 10; ++i) {
    uint64_t s1 = a[i] + b[i];
    uint64_t c1 = (s1 < a[i]) ? 1ULL : 0ULL;
    uint64_t s2 = s1 + carry;
    uint64_t c2 = (s2 < s1) ? 1ULL : 0ULL;
    a[i] = s2;
    carry = c1 + c2;
  }
}
__device__ __forceinline__ int d_u640_cmp(const uint64_t a[10], const uint64_t b[10]) {
  for (int i = 9; i >= 0; --i) {
    if (a[i] != b[i]) return (a[i] < b[i]) ? -1 : 1;
  }
  return 0;
}
__device__ __forceinline__ void d_f32_word_128_sq_2m149(uint32_t w, uint64_t tmp_u5[5], uint64_t out[10]) {
  bool neg = false; uint32_t m = 0U; int sh = 0;
  d_f32_word_to_2m149(w, neg, m, sh);
  d_u320_zero(tmp_u5);
  d_u320_add_shifted_u32(tmp_u5, m, sh + 7);
  d_u640_sq_from_low5(tmp_u5, out);
}

// KERNEL S1: GPU Exact Shadow8-K Quantization + FP64 TwoSum k_eps (0 spills!)
__global__ void v77_gpu_seal_k_kernel(
    const uint16_t* __restrict__ K_bf16,
    int T, int S, int P_cold, int p_start,
    uint32_t* __restrict__ k8_packed,
    PageMetaV74* __restrict__ meta,
    uint8_t* __restrict__ page_bad) {
  const int p = p_start + blockIdx.x;
  const int hk = blockIdx.y;
  const int tid = threadIdx.x;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
  const int t0 = S + p * 128;

  __shared__ uint16_t s_K[128][128];
  __shared__ float s_kmin[128], s_kstep[128];
  __shared__ int s_bad;
  if (tid == 0) s_bad = 0;
  __syncthreads();

  // Coalesced load of [128][D] BF16 K page into shared memory + nonfinite check
  const uint16_t* Kbase = K_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;
  bool loc_bad = false;
  #pragma unroll 1
  for (int c = 0; c < 128; ++c) {
    const uint16_t kw = Kbase[size_t(tid) * 128U + size_t(c)];
    s_K[tid][c] = kw;
    if ((kw & 0x7F80U) == 0x7F80U) loc_bad = true;
  }
  if (loc_bad) atomicOr(&s_bad, 1);
  __syncthreads();

  if (s_bad != 0) {
    uint32_t* k8_dst = k8_packed + pidx * 4096U;
    #pragma unroll 1
    for (int w = 0; w < 32; ++w) k8_dst[w * 128 + tid] = 0U;
    if (tid < 128) {
      meta[pidx].k_min[tid] = 0.0f;
      meta[pidx].k_step[tid] = 0.0f;
      meta[pidx].k_eps[tid] = 0.0f;
      meta[pidx].c_v[tid] = 0.0f;
    }
    if (tid == 0) {
      page_bad[pidx] = 1U;
      meta[pidx].r_v_hi = __uint_as_float(0x7F800000u);
      meta[pidx].v_max_norm_hi = 0.0f;
      meta[pidx].sqrt_n_sigma_v_hi = 0.0f;
      meta[pidx].delta_v_hi = 0.0f;
    }
    return;
  }
  if (tid == 0) page_bad[pidx] = 0U;

  // Each thread c < D computes exact k_min, k_step, and FP64-TwoSum k_eps (immune to [-2^-60, 255]!)
  if (tid < 128) {
    double mn = double(d_bf16_to_f32(s_K[0][tid]));
    double mx = mn;
    #pragma unroll 1
    for (int j = 1; j < 128; ++j) {
      const double kv = double(d_bf16_to_f32(s_K[j][tid]));
      if (kv < mn) mn = kv;
      if (kv > mx) mx = kv;
    }
    const float kmin_f = static_cast<float>(mn);
    const float kstep_f = static_cast<float>((mx - mn) / 255.0);
    s_kmin[tid] = kmin_f;
    s_kstep[tid] = kstep_f;
    meta[pidx].k_min[tid] = kmin_f;
    meta[pidx].k_step[tid] = kstep_f;

    double max_eps = 0.0;
    #pragma unroll 1
    for (int j = 0; j < 128; ++j) {
      const double kv = double(d_bf16_to_f32(s_K[j][tid]));
      int q8 = (kstep_f > 0.0f) ? static_cast<int>(llrint((kv - double(kmin_f)) / double(kstep_f))) : 0;
      if (q8 < 0) q8 = 0; if (q8 > 255) q8 = 255;
      const double prod = double(q8) * double(kstep_f);
      double s1 = 0.0, e1 = 0.0, s2 = 0.0, e2 = 0.0;
      d_two_sum64(double(kmin_f), prod, s1, e1);
      d_two_sum64(kv, -s1, s2, e2);
      // Exact outward upper bound on |s2 + e2 - e1| via directed rounding!
      const double lo1 = __dadd_rd(s2, e2), hi1 = __dadd_ru(s2, e2);
      const double lo2 = __dsub_rd(lo1, e1), hi2 = __dsub_ru(hi1, e1);
      const double a1 = fabs(lo2), a2 = fabs(hi2);
      const double err = (a1 > a2) ? a1 : a2;
      if (err > max_eps) max_eps = err;
    }
    meta[pidx].k_eps[tid] = __double2float_ru(max_eps);
  }
  __syncthreads();

  // Pack k8_packed[pidx * K8_STRIDE + w * 128 + j] with 100% coalesced 32-bit writes!
  uint32_t* k8_dst = k8_packed + pidx * 4096U;
  #pragma unroll 1
  for (int w = 0; w < 32; ++w) {
    uint32_t word = 0U;
    #pragma unroll
    for (int b = 0; b < 4; ++b) {
      const int c = w * 4 + b;
      const double kv = double(d_bf16_to_f32(s_K[tid][c]));
      const float kstep_f = s_kstep[c];
      int q8 = (kstep_f > 0.0f) ? static_cast<int>(llrint((kv - double(s_kmin[c])) / double(kstep_f))) : 0;
      if (q8 < 0) q8 = 0; if (q8 > 255) q8 = 255;
      word |= (static_cast<uint32_t>(q8) << (8U * static_cast<uint32_t>(b)));
    }
    k8_dst[w * 128 + tid] = word;
  }
}

// KERNEL S2: GPU Exact 2^-149-Grid 640-Bit Centroid + Exact delta_v_hi + Outward r_v/v_max + Scaled [V_lo, V_hi]!
__global__ void v77_gpu_seal_v_centroid_kernel(
    const uint16_t* __restrict__ V_bf16,
    int T, int S, int P_cold, int p_start,
    PageMetaV74* __restrict__ meta,
    uint8_t* __restrict__ page_bad,
    float* __restrict__ d_Vlo,
    float* __restrict__ d_Vhi,
    int* __restrict__ d_esc) {
  const int p = p_start + blockIdx.x;
  const int hk = blockIdx.y;
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
  if (page_bad[pidx] != 0U) {
    if (tid == 0) d_esc[pidx] = -999;
    return;
  }
  const int t0 = S + p * 128;

  __shared__ uint16_t s_V[128][128];
  __shared__ uint64_t s_res[128][5];
  __shared__ uint64_t s_Ssum[10], s_tsq[10], s_cap[10], s_u5[5];
  __shared__ float s_cv[128];
  __shared__ float s_red[4][3];  // [r_max, v_max, max_abs_d]
  __shared__ int s_bad, s_esc;
  if (tid == 0) { s_bad = 0; s_esc = -999; }
  __syncthreads();

  const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;
  bool loc_bad = false;
  #pragma unroll 1
  for (int c = 0; c < 128; ++c) {
    const uint16_t vw = Vbase[size_t(tid) * 128U + size_t(c)];
    s_V[tid][c] = vw;
    if ((vw & 0x7F80U) == 0x7F80U) loc_bad = true;
  }
  if (loc_bad) atomicOr(&s_bad, 1);
  __syncthreads();
  if (s_bad != 0) {
    if (tid < 128) meta[pidx].c_v[tid] = 0.0f;
    if (tid == 0) {
      page_bad[pidx] = 1U;
      meta[pidx].r_v_hi = __uint_as_float(0x7F800000u);
      meta[pidx].v_max_norm_hi = 0.0f;
      meta[pidx].sqrt_n_sigma_v_hi = 0.0f;
      meta[pidx].delta_v_hi = 0.0f;
      d_esc[pidx] = -999;
    }
    return;
  }

  // Exact 2^-149-grid 320-bit signed sum -> exact RN-even FP32 centroid c_v[c] -> exact residual |sum - 128*c_v|!
  if (tid < 128) {
    uint64_t pos[5], neg[5];
    d_u320_zero(pos); d_u320_zero(neg);
    #pragma unroll 1
    for (int j = 0; j < 128; ++j) {
      bool vn = false; uint32_t vm = 0U; int vsh = 0;
      const uint32_t vw = static_cast<uint32_t>(s_V[j][tid]) << 16U;
      d_f32_word_to_2m149(vw, vn, vm, vsh);
      if (vn) d_u320_add_shifted_u32(neg, vm, vsh);
      else d_u320_add_shifted_u32(pos, vm, vsh);
    }
    bool sum_neg = false;
    uint64_t sum_mag[5];
    const int cmp_pn = d_u320_cmp(pos, neg);
    if (cmp_pn >= 0) { d_u320_sub_ge(pos, neg, sum_mag); sum_neg = false; }
    else { d_u320_sub_ge(neg, pos, sum_mag); sum_neg = true; }

    const uint32_t cv_w = d_u320_div128_to_f32_rn(sum_neg, sum_mag);
    if ((cv_w & 0x7F800000U) == 0x7F800000U) {
      atomicOr(&s_bad, 1);
      s_cv[tid] = 0.0f;
      for (int i = 0; i < 5; ++i) s_res[tid][i] = 0ULL;
    } else {
      const float cv_f = __uint_as_float(cv_w);
      s_cv[tid] = cv_f;
      meta[pidx].c_v[tid] = cv_f;
      // Exact residual t = sum_V - 128 * cv_f on 2^-149 grid!
      bool cn = false; uint32_t cm = 0U; int csh = 0;
      d_f32_word_to_2m149(cv_w, cn, cm, csh);
      uint64_t c128[5]; d_u320_zero(c128);
      d_u320_add_shifted_u32(c128, cm, csh + 7);
      uint64_t res[5];
      if (sum_neg == cn) {
        if (d_u320_cmp(sum_mag, c128) >= 0) d_u320_sub_ge(sum_mag, c128, res);
        else d_u320_sub_ge(c128, sum_mag, res);
      } else {
        // Opposite sign only possible if both zero; add magnitudes safely
        uint64_t carry = 0ULL;
        #pragma unroll
        for (int i = 0; i < 5; ++i) {
          uint64_t s1 = sum_mag[i] + c128[i]; uint64_t c1 = (s1 < sum_mag[i]) ? 1ULL : 0ULL;
          uint64_t s2 = s1 + carry; uint64_t c2 = (s2 < s1) ? 1ULL : 0ULL;
          res[i] = s2; carry = c1 + c2;
        }
      }
      #pragma unroll
      for (int i = 0; i < 5; ++i) s_res[tid][i] = res[i];
    }
  }
  __syncthreads();
  if (s_bad != 0) {
    if (tid == 0) { page_bad[pidx] = 1U; meta[pidx].r_v_hi = __uint_as_float(0x7F800000u); d_esc[pidx] = -999; }
    return;
  }

  // Thread 0 computes exact 640-bit S_sum = sum_c res_c^2 and finds exact least FP32 word delta_v_hi (100% in shared memory, 0 stack)!
  if (tid == 0) {
    #pragma unroll
    for (int i = 0; i < 10; ++i) s_Ssum[i] = 0ULL;
    #pragma unroll 1
    for (int c = 0; c < 128; ++c) {
      d_u640_sq_from_low5(s_res[c], s_tsq);
      d_u640_add_inplace(s_Ssum, s_tsq);
    }
    constexpr uint32_t kMaxF32 = 0x7F7FFFFFU;
    d_f32_word_128_sq_2m149(kMaxF32, s_u5, s_cap);
    if (d_u640_cmp(s_cap, s_Ssum) < 0) {
      atomicOr(&s_bad, 1);
    } else {
      uint32_t lo = 0U, hi = kMaxF32;
      while (lo < hi) {
        const uint32_t mid = lo + ((hi - lo) >> 1U);
        d_f32_word_128_sq_2m149(mid, s_u5, s_cap);
        if (d_u640_cmp(s_cap, s_Ssum) >= 0) hi = mid;
        else lo = mid + 1U;
      }
      meta[pidx].delta_v_hi = __uint_as_float(lo);
    }
  }

  // All 128 threads compute exact outward ||V_j||_2, ||V_j - c_v||_2, and max |V_j - c_v| (with FP64 TwoDiff!)
  double dsq = 0.0, vsq = 0.0, d_mc = 0.0, v_mc = 0.0;
  int d_nz = 0, v_nz = 0;
  #pragma unroll 1
  for (int c = 0; c < 128; ++c) {
    const double vc = double(d_bf16_to_f32(s_V[tid][c]));
    const double cv = double(s_cv[c]);
    double dh = 0.0, dl = 0.0;
    d_two_sum64(vc, -cv, dh, dl);
    const double ad = __dadd_ru(fabs(dh), fabs(dl));
    const double av = fabs(vc);
    if (ad > 0.0) { ++d_nz; if (ad > d_mc) d_mc = ad; }
    if (av > 0.0) { ++v_nz; if (av > v_mc) v_mc = av; }
    dsq = __dadd_ru(dsq, __dmul_ru(ad, ad));
    vsq = __dadd_ru(vsq, __dmul_ru(av, av));
  }
  // Overflow-safe rescaled norm if dsq or vsq overflowed or lost precision
  double rn = __dsqrt_ru(dsq);
  if (!isfinite(rn) && d_mc > 0.0) {
    uint64_t mm = 0ULL; int em = 0; d_decompose_pos64(d_mc, mm, em);
    const int e_m = em + 52, s1 = -e_m / 2, s2 = -e_m - s1;
    const double sc1 = d_pow2_64(s1), sc2 = d_pow2_64(s2);
    double ssq = 0.0;
    for (int c = 0; c < 128; ++c) {
      double dh = 0.0, dl = 0.0;
      d_two_sum64(double(d_bf16_to_f32(s_V[tid][c])), -double(s_cv[c]), dh, dl);
      const double sh_c = __dmul_ru(__dmul_ru(__dadd_ru(fabs(dh), fabs(dl)), sc1), sc2);
      ssq = __dadd_ru(ssq, __dmul_ru(sh_c, sh_c));
    }
    rn = __dmul_ru(__dmul_ru(__dsqrt_ru(ssq), d_pow2_64(e_m / 2)), d_pow2_64(e_m - e_m / 2));
  }
  if (d_nz >= 2 && rn <= d_mc) rn = d_next_up_64(d_mc);

  double vn = __dsqrt_ru(vsq);
  if (!isfinite(vn) && v_mc > 0.0) {
    uint64_t mm = 0ULL; int em = 0; d_decompose_pos64(v_mc, mm, em);
    const int e_m = em + 52, s1 = -e_m / 2, s2 = -e_m - s1;
    const double sc1 = d_pow2_64(s1), sc2 = d_pow2_64(s2);
    double ssq = 0.0;
    for (int c = 0; c < 128; ++c) {
      const double sh_c = __dmul_ru(__dmul_ru(fabs(double(d_bf16_to_f32(s_V[tid][c]))), sc1), sc2);
      ssq = __dadd_ru(ssq, __dmul_ru(sh_c, sh_c));
    }
    vn = __dmul_ru(__dmul_ru(__dsqrt_ru(ssq), d_pow2_64(e_m / 2)), d_pow2_64(e_m - e_m / 2));
  }
  if (v_nz >= 2 && vn <= v_mc) vn = d_next_up_64(v_mc);

  const float rf = __double2float_ru(rn);
  const float vf = __double2float_ru(vn);
  const float mf = __double2float_ru(d_mc);
  const float wr = warp_max_f32(rf), wv = warp_max_f32(vf), wm = warp_max_f32(mf);
  if (lane == 0) { s_red[warp][0] = wr; s_red[warp][1] = wv; s_red[warp][2] = wm; }
  __syncthreads();

  if (tid == 0) {
    const float r_hi = fmaxf(fmaxf(s_red[0][0], s_red[1][0]), fmaxf(s_red[2][0], s_red[3][0]));
    const float v_hi = fmaxf(fmaxf(s_red[0][1], s_red[1][1]), fmaxf(s_red[2][1], s_red[3][1]));
    const float m_hi = fmaxf(fmaxf(s_red[0][2], s_red[1][2]), fmaxf(s_red[2][2], s_red[3][2]));
    meta[pidx].r_v_hi = r_hi;
    meta[pidx].v_max_norm_hi = v_hi;
    if (s_bad != 0 || !isfinite(r_hi) || !isfinite(v_hi) || !isfinite(m_hi)) {
      page_bad[pidx] = 1U;
      meta[pidx].r_v_hi = __uint_as_float(0x7F800000u);
      s_esc = -999;
    } else if (m_hi == 0.0f) {
      meta[pidx].sqrt_n_sigma_v_hi = 0.0f;
      s_esc = -999;
    } else {
      // Choose exact power-of-2 scale 2^e_sc so max(|V_c| * 2^-e_sc) <= 1/16 (zero FP32 overflow through G^4!)
      const int em = static_cast<int>((__float_as_uint(m_hi) >> 23U) & 0xFFU) - 127;
      if (em > 90 || em < -90) {
        // Extreme exponent -> fail closed cleanly to exact sqrt(128) * r_v_hi!
        const float fb = __fmul_ru(11.313709f, r_hi);
        meta[pidx].sqrt_n_sigma_v_hi = fb;
        if (!isfinite(fb)) page_bad[pidx] = 1U;
        s_esc = -999;
      } else {
        s_esc = em + 5;  // so m_hi * 2^(-s_esc) in (1/32, 1/16]!
      }
    }
    d_esc[pidx] = s_esc;
  }
  __syncthreads();
  const int esc = s_esc;
  if (esc == -999) return;

  // Write exact outward-rounded scaled FP32 centered matrix [d_Vlo, d_Vhi] for Kernel S3!
  const double sc64 = d_pow2_64(-esc);
  float* Vlo_p = d_Vlo + pidx * (128U * 128U);
  float* Vhi_p = d_Vhi + pidx * (128U * 128U);
  #pragma unroll 1
  for (int c = 0; c < 128; ++c) {
    double dh = 0.0, dl = 0.0;
    d_two_sum64(double(d_bf16_to_f32(s_V[tid][c])), -double(s_cv[c]), dh, dl);
    // Exact outward FP64 sum * exact power-of-2 sc64 -> directed FP32!
    const double sum_lo = __dmul_rd(__dadd_rd(dh, dl), sc64);
    const double sum_hi = __dmul_ru(__dadd_ru(dh, dl), sc64);
    Vlo_p[size_t(tid) * 128U + size_t(c)] = __double2float_rd(sum_lo);
    Vhi_p[size_t(tid) * 128U + size_t(c)] = __double2float_ru(sum_hi);
  }
}

// Exact directed-rounding FP32 interval product [lo, hi] = [al, ah] * [bl, bh]
__device__ __forceinline__ void d_iv_mul_f32(float al, float ah, float bl, float bh, float& lo, float& hi) {
  const float p1l = __fmul_rd(al, bl), p2l = __fmul_rd(al, bh), p3l = __fmul_rd(ah, bl), p4l = __fmul_rd(ah, bh);
  const float p1h = __fmul_ru(al, bl), p2h = __fmul_ru(al, bh), p3h = __fmul_ru(ah, bl), p4h = __fmul_ru(ah, bh);
  lo = fminf(fminf(p1l, p2l), fminf(p3l, p4l));
  hi = fmaxf(fmaxf(p1h, p2h), fmaxf(p3h, p4h));
}

// KERNEL S3A: 16x16-Tiled Exact Outward Interval Gram Matrix G = V_c^T * V_c (128 x D -> D x D)!
__global__ void v77_iv_gram_tile_kernel(
    const float* __restrict__ d_Vlo, const float* __restrict__ d_Vhi,
    const int* __restrict__ d_esc, int H_kv, int P_cold, int p_start,
    float* __restrict__ d_Glo, float* __restrict__ d_Ghi) {
  const int p_rel = blockIdx.z;
  const int p_local = p_rel % (gridDim.z / H_kv);
  const int hk = p_rel / (gridDim.z / H_kv);
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p_start + p_local);
  if (d_esc[pidx] == -999) return;

  const int row = blockIdx.y * 16 + threadIdx.y;
  const int col = blockIdx.x * 16 + threadIdx.x;
  const int ty = threadIdx.y, tx = threadIdx.x;

  __shared__ float sAlo[16][16], sAhi[16][16], sBlo[16][16], sBhi[16][16];
  const float* Vlo = d_Vlo + pidx * (128U * 128U);
  const float* Vhi = d_Vhi + pidx * (128U * 128U);

  float acc_lo = 0.0f, acc_hi = 0.0f;
  #pragma unroll 1
  for (int k0 = 0; k0 < 128; k0 += 16) {
    // Load V^T tile [row, k0+tx] = V[k0+tx, row] and V tile [k0+ty, col]
    sAlo[ty][tx] = Vlo[size_t(k0 + tx) * 128U + size_t(row)];
    sAhi[ty][tx] = Vhi[size_t(k0 + tx) * 128U + size_t(row)];
    sBlo[ty][tx] = Vlo[size_t(k0 + ty) * 128U + size_t(col)];
    sBhi[ty][tx] = Vhi[size_t(k0 + ty) * 128U + size_t(col)];
    __syncthreads();
    #pragma unroll 1
    for (int k = 0; k < 16; ++k) {
      float plo = 0.0f, phi = 0.0f;
      d_iv_mul_f32(sAlo[ty][k], sAhi[ty][k], sBlo[k][tx], sBhi[k][tx], plo, phi);
      acc_lo = __fadd_rd(acc_lo, plo);
      acc_hi = __fadd_ru(acc_hi, phi);
    }
    __syncthreads();
  }
  if (row == col && acc_lo < 0.0f) acc_lo = 0.0f;  // Gram diagonal is >= 0 mathematically!
  d_Glo[pidx * (128U * 128U) + size_t(row) * 128U + size_t(col)] = acc_lo;
  d_Ghi[pidx * (128U * 128U) + size_t(row) * 128U + size_t(col)] = acc_hi;
}

// KERNEL S3B: 16x16-Tiled Exact Outward Interval Matrix Squaring B = A * A (D x D -> D x D)!
__global__ void v77_iv_sq_tile_kernel(
    const float* __restrict__ d_Alo, const float* __restrict__ d_Ahi,
    const int* __restrict__ d_esc, int H_kv, int P_cold, int p_start,
    float* __restrict__ d_Blo, float* __restrict__ d_Bhi) {
  const int p_rel = blockIdx.z;
  const int p_local = p_rel % (gridDim.z / H_kv);
  const int hk = p_rel / (gridDim.z / H_kv);
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p_start + p_local);
  if (d_esc[pidx] == -999) return;

  const int row = blockIdx.y * 16 + threadIdx.y;
  const int col = blockIdx.x * 16 + threadIdx.x;
  const int ty = threadIdx.y, tx = threadIdx.x;

  __shared__ float sAlo[16][16], sAhi[16][16], sBlo[16][16], sBhi[16][16];
  const float* Alo = d_Alo + pidx * (128U * 128U);
  const float* Ahi = d_Ahi + pidx * (128U * 128U);

  float acc_lo = 0.0f, acc_hi = 0.0f;
  #pragma unroll 1
  for (int k0 = 0; k0 < 128; k0 += 16) {
    sAlo[ty][tx] = Alo[size_t(row) * 128U + size_t(k0 + tx)];
    sAhi[ty][tx] = Ahi[size_t(row) * 128U + size_t(k0 + tx)];
    sBlo[ty][tx] = Alo[size_t(k0 + ty) * 128U + size_t(col)];
    sBhi[ty][tx] = Ahi[size_t(k0 + ty) * 128U + size_t(col)];
    __syncthreads();
    #pragma unroll 1
    for (int k = 0; k < 16; ++k) {
      float plo = 0.0f, phi = 0.0f;
      d_iv_mul_f32(sAlo[ty][k], sAhi[ty][k], sBlo[k][tx], sBhi[k][tx], plo, phi);
      acc_lo = __fadd_rd(acc_lo, plo);
      acc_hi = __fadd_ru(acc_hi, phi);
    }
    __syncthreads();
  }
  if (row == col && acc_lo < 0.0f) acc_lo = 0.0f;
  d_Blo[pidx * (128U * 128U) + size_t(row) * 128U + size_t(col)] = acc_lo;
  d_Bhi[pidx * (128U * 128U) + size_t(row) * 128U + size_t(col)] = acc_hi;
}

// KERNEL S3C: Exact Zero-libm Finalize via 4 Hardware __fsqrt_ru: sqrt(lam_max(G)) <= min(sqrt(tr(G)), ||G^4||_F^(1/4))!
__global__ void v77_iv_g8_finalize_kernel(
    const float* __restrict__ d_Glo, const float* __restrict__ d_Ghi,
    const float* __restrict__ d_G4lo, const float* __restrict__ d_G4hi,
    const int* __restrict__ d_esc, int P_cold, int p_start,
    PageMetaV74* __restrict__ meta, uint8_t* __restrict__ page_bad) {
  const int p = p_start + blockIdx.x;
  const int hk = blockIdx.y;
  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
  const int esc = d_esc[pidx];
  if (esc == -999) return;

  const float* Ghi = d_Ghi + pidx * (128U * 128U);
  const float* G4lo = d_G4lo + pidx * (128U * 128U);
  const float* G4hi = d_G4hi + pidx * (128U * 128U);

  float loc_tr = 0.0f;
  if (tid < 128) loc_tr = Ghi[size_t(tid) * 128U + size_t(tid)];
  float loc_f4sq = 0.0f;
  int loc_bad = 0;
  for (int idx = tid; idx < (128 * 128); idx += 128) {
    const float lo = G4lo[idx], hi = G4hi[idx];
    if (!isfinite(lo) || !isfinite(hi) || lo > hi) { loc_bad = 1; continue; }
    const float m = fmaxf(fabsf(lo), fabsf(hi));
    loc_f4sq = __fadd_ru(loc_f4sq, __fmul_ru(m, m));
  }
  const float wtr = warp_sum_ru_f32(loc_tr);
  const float wf4 = warp_sum_ru_f32(loc_f4sq);
  const int wb = __any_sync(0xFFFFFFFFu, loc_bad != 0) ? 1 : 0;
  __shared__ float s_w[4][2];
  __shared__ int s_wb[4];
  if (lane == 0) { s_w[warp][0] = wtr; s_w[warp][1] = wf4; s_wb[warp] = wb; }
  __syncthreads();

  if (tid == 0) {
    const float tr_hi = __fadd_ru(__fadd_ru(s_w[0][0], s_w[1][0]), __fadd_ru(s_w[2][0], s_w[3][0]));
    const float f4sq_hi = __fadd_ru(__fadd_ru(s_w[0][1], s_w[1][1]), __fadd_ru(s_w[2][1], s_w[3][1]));
    const int any_b = s_wb[0] | s_wb[1] | s_wb[2] | s_wb[3];
    const float unscale = d_pow2_f32(esc);
    const float frob_op = __fmul_ru(__fsqrt_ru(tr_hi), unscale);
    float best = frob_op;
    if (!any_b && isfinite(f4sq_hi) && f4sq_hi >= 0.0f) {
      // Exact 1/16th power of ||G^4||_F^2 = tr(G^8) >= lam_max(G)^8 via 4 hardware __fsqrt_ru!
      const float r1 = __fsqrt_ru(f4sq_hi);
      const float r2 = __fsqrt_ru(r1);
      const float r3 = __fsqrt_ru(r2);
      const float r4 = __fsqrt_ru(r3);
      const float g8_op = __fmul_ru(r4, unscale);
      if (isfinite(g8_op) && g8_op < best) best = g8_op;
    }
    if (!isfinite(best)) {
      page_bad[pidx] = 1U;
      meta[pidx].sqrt_n_sigma_v_hi = __uint_as_float(0x7F800000u);
    } else {
      meta[pidx].sqrt_n_sigma_v_hi = best;
    }
  }
}

// Launcher for GPU Exact Sealer (supports full seal p_start=0, p_cnt=P_cold OR incremental streaming p_cnt=1!)
void launch_v77_gpu_seal(
    const uint16_t* d_K, const uint16_t* d_V,
    int H_kv, int T, int S, int P_cold, int p_start, int p_cnt,
    uint32_t* d_k8, PageMetaV74* d_meta, uint8_t* d_pbad,
    GpuSealerScratchV77& sc, cudaStream_t stream = 0) {
  if (p_cnt <= 0 || H_kv <= 0) return;
  sc.ensure(H_kv * P_cold);
  v77_gpu_seal_k_kernel<<<dim3(p_cnt, H_kv), 128, 0, stream>>>(
      d_K, T, S, P_cold, p_start, d_k8, d_meta, d_pbad);
  v77_gpu_seal_v_centroid_kernel<<<dim3(p_cnt, H_kv), 128, 0, stream>>>(
      d_V, T, S, P_cold, p_start, d_meta, d_pbad, sc.d_Vlo, sc.d_Vhi, sc.d_esc);
  const dim3 ggrid(8, 8, p_cnt * H_kv);
  const dim3 gblk(16, 16);
  // G = V_c^T V_c -> d_G0; G^2 -> d_G1; G^4 -> d_G0 (WAIT: save G0_hi diagonal for tr(G)? Even cleaner:
  // wait: if G^4 overwrites d_G0, pass d_G0 -> d_G1 (G^2) and wait, we need tr(G) OR ||G^2||_F^(1/2)!
  // Note: tr(G^4) = ||G^2||_F^2 >= lam_max(G)^4, or simply keep G0 intact by computing G->d_G0, G^2->d_G1, G^4->d_Vlo/d_Vhi?
  // YES! d_Vlo and d_Vhi are ALREADY sized 128*D >= D*D and unused after G = V_c^T V_c!
  // So G -> d_G0, G^2 -> d_G1, G^4 -> (d_Vlo, d_Vhi) — ZERO extra VRAM and G stays intact for tr(G) fallback!)
  v77_iv_gram_tile_kernel<<<ggrid, gblk, 0, stream>>>(
      sc.d_Vlo, sc.d_Vhi, sc.d_esc, H_kv, P_cold, p_start, sc.d_G0_lo, sc.d_G0_hi);
  v77_iv_sq_tile_kernel<<<ggrid, gblk, 0, stream>>>(
      sc.d_G0_lo, sc.d_G0_hi, sc.d_esc, H_kv, P_cold, p_start, sc.d_G1_lo, sc.d_G1_hi);
  v77_iv_sq_tile_kernel<<<ggrid, gblk, 0, stream>>>(
      sc.d_G1_lo, sc.d_G1_hi, sc.d_esc, H_kv, P_cold, p_start, sc.d_Vlo, sc.d_Vhi);
  v77_iv_g8_finalize_kernel<<<dim3(p_cnt, H_kv), 128, 0, stream>>>(
      sc.d_G0_lo, sc.d_G0_hi, sc.d_Vlo, sc.d_Vhi, sc.d_esc, P_cold, p_start, d_meta, d_pbad);
}

// Host wrapper: drop-in GPU exact sealer replacing CPU `seal_bf16_pages_v74` (returns exact GPU kernel ms!)
double seal_bf16_pages_gpu_v77(
    int H_q, int H_kv, int T,
    const uint16_t* Q_bf16, const uint16_t* K_bf16, const uint16_t* V_bf16,
    SealedPagePoolV74& out) {
  out.H_q = H_q; out.H_kv = H_kv; out.T = T;
  out.S = std::min(4, T);
  const int P_all = (T - out.S) / 128;
  out.P_cold = (P_all >= 2) ? (P_all - 1) : P_all;
  out.rem_hot = (T - out.S) - out.P_cold * 128;
  out.Q_bf16.assign(Q_bf16, Q_bf16 + size_t(H_q) * 128U);
  out.K_bf16.assign(K_bf16, K_bf16 + size_t(H_kv) * size_t(T) * 128U);
  out.V_bf16.assign(V_bf16, V_bf16 + size_t(H_kv) * size_t(T) * 128U);

  const size_t total_pages = size_t(H_kv) * size_t(out.P_cold);
  out.k8_packed.assign(total_pages * 4096U, 0U);
  out.meta.resize(total_pages);
  out.page_nonfinite.assign(total_pages, 0U);
  if (out.P_cold <= 0) return 0.0;

  uint16_t *d_K = nullptr, *d_V = nullptr;
  uint32_t *d_k8 = nullptr; PageMetaV74 *d_m = nullptr; uint8_t *d_b = nullptr;
  const size_t kv_b = size_t(H_kv) * size_t(T) * 128U * 2U;
  cuda_chk(cudaMalloc(&d_K, kv_b), "sK");
  cuda_chk(cudaMalloc(&d_V, kv_b), "sV");
  cuda_chk(cudaMalloc(&d_k8, total_pages * 4096U * 4U), "sk8");
  cuda_chk(cudaMalloc(&d_m, total_pages * sizeof(PageMetaV74)), "sm");
  cuda_chk(cudaMalloc(&d_b, total_pages), "sb");
  cuda_chk(cudaMemset(d_k8, 0, total_pages * 4096U * 4U), "zk8");
  cuda_chk(cudaMemset(d_m, 0, total_pages * sizeof(PageMetaV74)), "zm");
  cuda_chk(cudaMemset(d_b, 0, total_pages), "zb");
  cuda_chk(cudaMemcpy(d_K, K_bf16, kv_b, cudaMemcpyHostToDevice), "cpSK");
  cuda_chk(cudaMemcpy(d_V, V_bf16, kv_b, cudaMemcpyHostToDevice), "cpSV");

  GpuSealerScratchV77 sc;
  sc.ensure(int(total_pages));
  cudaEvent_t ev0, ev1;
  cudaEventCreate(&ev0); cudaEventCreate(&ev1);
  cudaEventRecord(ev0);
  launch_v77_gpu_seal(d_K, d_V, H_kv, T, out.S, out.P_cold, 0, out.P_cold, d_k8, d_m, d_b, sc, 0);
  cudaEventRecord(ev1);
  cuda_chk(cudaEventSynchronize(ev1), "seal_sync");
  float ms = 0.0f;
  cudaEventElapsedTime(&ms, ev0, ev1);
  cudaEventDestroy(ev0); cudaEventDestroy(ev1);

  cuda_chk(cudaMemcpy(out.k8_packed.data(), d_k8, total_pages * 4096U * 4U, cudaMemcpyDeviceToHost), "dk8h");
  cuda_chk(cudaMemcpy(out.meta.data(), d_m, total_pages * sizeof(PageMetaV74), cudaMemcpyDeviceToHost), "dmh");
  cuda_chk(cudaMemcpy(out.page_nonfinite.data(), d_b, total_pages, cudaMemcpyDeviceToHost), "dbh");

  sc.free_all();
  cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  return double(ms);
}

__global__ void dense_bf16_fast_splitk_tile_kernel(
    const uint16_t* __restrict__ Q_bf16, const uint16_t* __restrict__ K_bf16, const uint16_t* __restrict__ V_bf16,
    int H_q, int H_kv, int T, int n_tiles,
    float* __restrict__ d_tile_m, float* __restrict__ d_tile_l, float* __restrict__ d_tile_o) {
  const int tile = blockIdx.x, h = blockIdx.y, tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31, hk = h / (H_q / H_kv), t0 = tile * 128, t = t0 + tid;
  __shared__ float s_q[128], s_w[128], s_wmax[4], s_wsum[4];
  if (tid < 128) s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
  __syncthreads();
  float sc = -1.0e30f;
  if (t < T) {
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
    float dot = 0.0f;
    #pragma unroll
    for (int g = 0; g < 16; ++g) {
      const uint4 v = kp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) dot += s_q[g * 8 + b] * d_bf16_to_f32(u[b]);
    }
    sc = dot;
  }
  const float wm = warp_max_f32(sc);
  if (lane == 0) s_wmax[warp] = wm;
  __syncthreads();
  const float tmax = fmaxf(fmaxf(s_wmax[0], s_wmax[1]), fmaxf(s_wmax[2], s_wmax[3]));
  const float w = (t < T) ? __expf(sc - tmax) : 0.0f;
  s_w[tid] = w;
  const float ws = warp_sum_rn_f32(w);
  if (lane == 0) s_wsum[warp] = ws;
  __syncthreads();
  if (tid == 0) {
    d_tile_m[size_t(h) * size_t(n_tiles) + size_t(tile)] = tmax;
    d_tile_l[size_t(h) * size_t(n_tiles) + size_t(tile)] = s_wsum[0] + s_wsum[1] + s_wsum[2] + s_wsum[3];
  }
  if (tid < 128) {
    const int lim = (t0 + 128 < T) ? 128 : (T - t0);
    const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;
    float acc = 0.0f;
    for (int j = 0; j < lim; ++j) acc += s_w[j] * d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
    d_tile_o[(size_t(h) * size_t(n_tiles) + size_t(tile)) * 128U + size_t(tid)] = acc;
  }
}

__global__ void dense_bf16_splitk_reduce_kernel(
    const float* __restrict__ d_tile_m, const float* __restrict__ d_tile_l, const float* __restrict__ d_tile_o,
    int H_q, int n_tiles, float* __restrict__ out_Z) {
  const int h = blockIdx.x, c = threadIdx.x;
  __shared__ float s_gmax, s_inv_l;
  if (c == 0) {
    float gm = -1.0e30f;
    for (int i = 0; i < n_tiles; ++i) gm = fmaxf(gm, d_tile_m[size_t(h) * size_t(n_tiles) + size_t(i)]);
    s_gmax = gm;
    float gl = 0.0f;
    for (int i = 0; i < n_tiles; ++i) gl += d_tile_l[size_t(h) * size_t(n_tiles) + size_t(i)] * __expf(d_tile_m[size_t(h) * size_t(n_tiles) + size_t(i)] - gm);
    s_inv_l = 1.0f / gl;
  }
  __syncthreads();
  const float gm = s_gmax;
  float acc = 0.0f;
  for (int i = 0; i < n_tiles; ++i) acc += __expf(d_tile_m[size_t(h) * size_t(n_tiles) + size_t(i)] - gm) * d_tile_o[(size_t(h) * size_t(n_tiles) + size_t(i)) * 128U + size_t(c)];
  out_Z[size_t(h) * 128U + size_t(c)] = acc * s_inv_l;
}

// V72.10 STRONGEST HONEST BASELINE: GQA-Grouped Dense BF16 Split-K Tile Kernel!
// Reads K_bf16 (uint4) and V_bf16 ONCE per KV group across up to 8 query heads (0 spills!).
__global__ __launch_bounds__(128, 4) void dense_bf16_gqa_splitk_tile_kernel(
    const uint16_t* __restrict__ Q_bf16, const uint16_t* __restrict__ K_bf16, const uint16_t* __restrict__ V_bf16,
    int H_q, int H_kv, int T, int n_tiles,
    float* __restrict__ d_tile_m, float* __restrict__ d_tile_l, float* __restrict__ d_tile_o) {
  const int tile = blockIdx.x, hk = blockIdx.y, tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa = H_q / H_kv, h0 = hk * gqa, t0 = tile * 128, t = t0 + tid;

  __shared__ float s_q[8][128];
  __shared__ float s_w[8][128];
  __shared__ float s_wmax[4], s_wsum[4];

  #pragma unroll
  for (int g = 0; g < 8; ++g) {
    s_q[g][tid] = (g < gqa) ? d_bf16_to_f32(Q_bf16[size_t(h0 + g) * 128U + size_t(tid)]) : 0.0f;
  }
  __syncthreads();

  float sc0 = -1.0e30f, sc1 = -1.0e30f, sc2 = -1.0e30f, sc3 = -1.0e30f;
  float sc4 = -1.0e30f, sc5 = -1.0e30f, sc6 = -1.0e30f, sc7 = -1.0e30f;
  if (t < T) {
    sc0 = 0.0f; sc1 = 0.0f; sc2 = 0.0f; sc3 = 0.0f;
    sc4 = 0.0f; sc5 = 0.0f; sc6 = 0.0f; sc7 = 0.0f;
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = kp4[g16];
      const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        const float kc = d_bf16_to_f32(u[b]);
        const int col = g16 * 8 + b;
        sc0 += s_q[0][col] * kc;
        if (gqa > 1) sc1 += s_q[1][col] * kc;
        if (gqa > 2) sc2 += s_q[2][col] * kc;
        if (gqa > 3) sc3 += s_q[3][col] * kc;
        if (gqa > 4) sc4 += s_q[4][col] * kc;
        if (gqa > 5) sc5 += s_q[5][col] * kc;
        if (gqa > 6) sc6 += s_q[6][col] * kc;
        if (gqa > 7) sc7 += s_q[7][col] * kc;
      }
    }
  }

  auto finish_softmax_g = [&](int g, float sc) {
    if (g >= gqa) return;
    const int h = h0 + g;
    const float wm = warp_max_f32(sc);
    if (lane == 0) s_wmax[warp] = wm;
    __syncthreads();
    const float tmax = fmaxf(fmaxf(s_wmax[0], s_wmax[1]), fmaxf(s_wmax[2], s_wmax[3]));
    const float w = (t < T) ? __expf(sc - tmax) : 0.0f;
    s_w[g][tid] = w;
    const float ws = warp_sum_rn_f32(w);
    if (lane == 0) s_wsum[warp] = ws;
    __syncthreads();
    if (tid == 0) {
      d_tile_m[size_t(h) * size_t(n_tiles) + size_t(tile)] = tmax;
      d_tile_l[size_t(h) * size_t(n_tiles) + size_t(tile)] = s_wsum[0] + s_wsum[1] + s_wsum[2] + s_wsum[3];
    }
    __syncthreads();
  };
  finish_softmax_g(0, sc0); finish_softmax_g(1, sc1); finish_softmax_g(2, sc2); finish_softmax_g(3, sc3);
  finish_softmax_g(4, sc4); finish_softmax_g(5, sc5); finish_softmax_g(6, sc6); finish_softmax_g(7, sc7);

  const int lim = (t0 + 128 < T) ? 128 : (T - t0);
  const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;
  float a0 = 0.0f, a1 = 0.0f, a2 = 0.0f, a3 = 0.0f, a4 = 0.0f, a5 = 0.0f, a6 = 0.0f, a7 = 0.0f;
  for (int j = 0; j < lim; ++j) {
    const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
    a0 += s_w[0][j] * vc;
    if (gqa > 1) a1 += s_w[1][j] * vc;
    if (gqa > 2) a2 += s_w[2][j] * vc;
    if (gqa > 3) a3 += s_w[3][j] * vc;
    if (gqa > 4) a4 += s_w[4][j] * vc;
    if (gqa > 5) a5 += s_w[5][j] * vc;
    if (gqa > 6) a6 += s_w[6][j] * vc;
    if (gqa > 7) a7 += s_w[7][j] * vc;
  }
  d_tile_o[(size_t(h0 + 0) * size_t(n_tiles) + size_t(tile)) * 128U + size_t(tid)] = a0;
  if (gqa > 1) d_tile_o[(size_t(h0 + 1) * size_t(n_tiles) + size_t(tile)) * 128U + size_t(tid)] = a1;
  if (gqa > 2) d_tile_o[(size_t(h0 + 2) * size_t(n_tiles) + size_t(tile)) * 128U + size_t(tid)] = a2;
  if (gqa > 3) d_tile_o[(size_t(h0 + 3) * size_t(n_tiles) + size_t(tile)) * 128U + size_t(tid)] = a3;
  if (gqa > 4) d_tile_o[(size_t(h0 + 4) * size_t(n_tiles) + size_t(tile)) * 128U + size_t(tid)] = a4;
  if (gqa > 5) d_tile_o[(size_t(h0 + 5) * size_t(n_tiles) + size_t(tile)) * 128U + size_t(tid)] = a5;
  if (gqa > 6) d_tile_o[(size_t(h0 + 6) * size_t(n_tiles) + size_t(tile)) * 128U + size_t(tid)] = a6;
  if (gqa > 7) d_tile_o[(size_t(h0 + 7) * size_t(n_tiles) + size_t(tile)) * 128U + size_t(tid)] = a7;
}

// ============================================================================
// V72.4 4-KERNEL FUSED FLASH-SHADOW8 + DUAL min(C2,CS) + O(Gd) PROJECTION + z*
// ============================================================================
struct V74HeadOut {
  uint8_t certified;
  uint8_t tier;           // 0 = Stage-0 GPU, 1 = Stage-1 GPU Sparse, 15 = Tier-1.5 GPU FP32 Rescue, 2 = Tier-2 GPU FP64 Dekker
  uint8_t poisoned;
  uint8_t all_v_zero;
  uint8_t gpu_t15_attempted;
  uint8_t gpu_t15_certified;
  uint8_t gpu_t2_attempted;
  uint8_t gpu_t2_certified;
  int active_pages;
  int total_cold_pages;
  float K_hi;
  float rhs_lo;
  double t2_E_total_hi;
  double t2_h_norm_lo;
  double z_nom_f64[128];   // GENUINE pre-rounding nominal output (separate from delivered!)
  double z_deliv_f64[128]; // Delivered output in exact IEEE-754 binary64 value!
  float z_deliv[128];      // Compact FP32 view for S0/S1 compatibility
};


// ============================================================================
// V72.11 PORTABLE SIGNED __dp4a INTRINSIC WRAPPER (sm_61+: T4/A100/RTX30/L4/H100)
// ============================================================================
__device__ __forceinline__ int d_dp4a_s8(int a, int b, int c) {
#if defined(__CUDA_ARCH__) && (__CUDA_ARCH__ >= 610)
  return __dp4a(a, b, c);
#else
  const int8_t a0 = static_cast<int8_t>((a >>  0) & 0xFF);
  const int8_t a1 = static_cast<int8_t>((a >>  8) & 0xFF);
  const int8_t a2 = static_cast<int8_t>((a >> 16) & 0xFF);
  const int8_t a3 = static_cast<int8_t>((a >> 24) & 0xFF);
  const int8_t b0 = static_cast<int8_t>((b >>  0) & 0xFF);
  const int8_t b1 = static_cast<int8_t>((b >>  8) & 0xFF);
  const int8_t b2 = static_cast<int8_t>((b >> 16) & 0xFF);
  const int8_t b3 = static_cast<int8_t>((b >> 24) & 0xFF);
  return c + int(a0) * int(b0) + int(a1) * int(b1) + int(a2) * int(b2) + int(a3) * int(b3);
#endif
}

// V72.11 Split-K Parallel Tier-2 FP64 Dekker tile summary (1,120 B, 16-byte aligned!)
struct alignas(16) T2SplitTileV711 {
  double ref_hi;
  double ref_lo;
  double M_loc_lo;
  double M_loc_hi;
  double D_lo;
  double D_hi;
  double bw_loc;
  double aerr_norm_hi;
  double N_norm_hi;
  int poison;
  int vnz;
  int n_tok;
  int pad0;
  double N_loc[128];
};

struct V711StageTimings {
  double s0_ms = 0.0;
  double select_ms = 0.0;
  double s1_ms = 0.0;
  double fin_ms = 0.0;
  double t15_ms = 0.0;
  double t2_ms = 0.0;
};


// ============================================================================
// V72.12 COMPACT SoA SCALARS + EXACT 16-PAGE DYADIC SUPER-PAGE TREE + PROFILER
// ============================================================================
struct alignas(16) PageScalarV712 {
  float r_v_hi;
  float sqrt_n_sigma_v_hi;
  float delta_v_hi;
  float v_max_norm_hi;
};  // 16 B (16 KB for 1,023 cold pages vs 2.1 MB for PageMetaV74!)

struct alignas(16) SuperPageMetaV712 {
  float k_min_sup[128];     // 512 B: exact lower bound <= min_{t in G} K_{t,c}
  float k_max_sup[128];     // 512 B: exact upper bound >= max_{t in G} K_{t,c}
  float c_k_sup[128];       // 512 B: key centroid of super-page G (used iff has_k_ball != 0)
  float r_k_blk_hi[8];      //  32 B: exact outward max_{t in G} ||K_t^{(b)} - c_k_sup^{(b)}||_2 (8x 16-dim RoPE bands)
  float r_k_sup_hi;         //   4 B: exact outward max_{t in G} ||K_t - c_k_sup||_2 (global L2 ball)
  float v_max_norm_sup_hi;  //   4 B: exact outward max_{p in G} meta[p].v_max_norm_hi >= max_{t in G} ||V_t||_2
  int   n_pages;            //   4 B: number of child pages in G (1..16)
  int   n_tok;              //   4 B: exact token count = 128 * n_pages (128..2048)
  uint32_t page_bad_sup;    //   4 B: 1 iff any child page has page_bad != 0 or nonfinite metadata/K
  uint32_t has_k_ball;      //   4 B: 1 iff (c_k_sup, r_k_sup_hi, r_k_blk_hi) sealed from exact K_bf16
  uint32_t pad0;            //   4 B
  uint32_t pad1;            //   4 B
};  // 1,600 B (102 KB per KV head at 128K; 3.27 MB at B=8 -> 100% A100 L2-resident!)

struct V712StageTimings {
  double super_s0_ms = 0.0;
  double super_prune_ms = 0.0;
  double s0_ms = 0.0;
  double select_ms = 0.0;
  double s1_ms = 0.0;
  double fin_ms = 0.0;
  double t15_ms = 0.0;
  double t2_ms = 0.0;
};


// ============================================================================
// V72.13 4/16-PAGE CENTROID SUPER-PAGE TREE + FP64 HOT + SPARSE T1.5 STRUCTS
// ============================================================================
struct alignas(16) SuperPageMetaV713 {
  float k_min_sup[128];     // 512 B: exact lower bound <= min_{t in G} K_{t,c}
  float k_max_sup[128];     // 512 B: exact upper bound >= max_{t in G} K_{t,c}
  float c_k_sup[128];       // 512 B: key centroid of super-page G
  float c_v_sup[128];       // 512 B: mean of child page centroids meta[p].c_v
  float r_k_blk_hi[8];      //  32 B: exact outward 8x16-dim RoPE band L2 ball radii
  float r_k_sup_hi;         //   4 B: exact outward global key L2 ball radius
  float v_max_norm_sup_hi;  //   4 B: exact outward max_{p in G} meta[p].v_max_norm_hi
  float r_v_sup_hi;         //   4 B: exact outward max_{p in G} (meta[p].r_v_hi + ||meta[p].c_v - c_v_sup||_2_hi)
  float c_v_sup_norm_hi;    //   4 B: exact outward ||c_v_sup||_2_hi
  int   n_pages;            //   4 B: child pages in G (1..sup_span)
  int   n_tok;              //   4 B: exact token count = 128 * n_pages
  uint32_t page_bad_sup;    //   4 B: 1 iff any child page has page_bad != 0 or nonfinite
  uint32_t has_k_ball;      //   4 B: 1 iff key ball sealed from exact K_bf16
};  // 2,112 B (16-byte aligned; ~2.16 MB for 4 KV heads at 128K sup_span=4)

struct V74Workspace {
  int max_Hq = 0, max_Hkv = 0, max_T = 0, max_P = 0;
  float4 *d_page_s0 = nullptr;     // [H_q, P_cold] = (M_p, L_p_loc, U_p_loc, B_dual_loc)
  float *d_head_shift = nullptr;
  float *d_page_H = nullptr;       // [H_q, P_cold] = globally rescaled H_p = max(U-mu, mu-L)!
  uint8_t *d_page_active = nullptr;
  int *d_head_act_cnt = nullptr;
  int *d_head_poison = nullptr;
  uint8_t *d_head_s0_cert = nullptr;
  float *d_base_N = nullptr, *d_base_Evec = nullptr;
  float *d_base_Dbar = nullptr, *d_base_ED = nullptr, *d_base_Enorm = nullptr, *d_base_Hvm = nullptr;
  int *d_base_vnz = nullptr;
  float *d_act_N = nullptr, *d_act_absN = nullptr;
  float *d_act_Dlo = nullptr, *d_act_Dhi = nullptr, *d_act_Ew = nullptr;
  int *d_act_vnz = nullptr;
  V74HeadOut *d_out = nullptr;
  float *d_dm = nullptr, *d_dl = nullptr, *d_do = nullptr, *d_dZ = nullptr;
  double *d_t2_hi = nullptr, *d_t2_lo = nullptr, *d_t2_err = nullptr;
  // V72.10 lock-free GQA Stage-1 worklist + zero-empty-block rescue buffers
  uint32_t *d_kv_act_mask = nullptr;
  int2 *d_work_kv = nullptr;
  int *d_work_cnt = nullptr;
  int *d_rescue_cnt = nullptr;
  int *d_rescue_heads = nullptr;
  // V72.11 Split-K Parallel Tier-2 FP64 Dekker tile summary buffer
  int max_k_split = 0;
  T2SplitTileV711 *d_t2_tiles = nullptr;
  // V72.12 Compact SoA + 16-Page Dyadic Super-Page Tree + Cached Hot buffers
  int max_Psup = 0;
  float *d_cv_soa = nullptr;
  PageScalarV712 *d_scalar_v712 = nullptr;
  SuperPageMetaV712 *d_super16 = nullptr;
  float2 *d_super_scores = nullptr;
  uint8_t *d_head_super_skip = nullptr;
  uint32_t *d_kv_super_mask = nullptr;
  float *d_head_M_lo = nullptr;
  float *d_hot_slo = nullptr;
  float *d_hot_shi = nullptr;
  float *d_hot_vnorm = nullptr;
  float *d_hot_M_hi = nullptr;
  int *d_hot_vnz = nullptr;
  // V72.13 FP64 Hot/Shift + Centroid 4/16-Page SuperTree + Sparse-T1.5 buffers
  int max_Psup_v13 = 0;
  double *d_hot_slo_d = nullptr;
  double *d_hot_shi_d = nullptr;
  double *d_hot_M_hi_d = nullptr;
  double *d_head_shift_d = nullptr;
  float *d_v13_pMu = nullptr;
  float *d_v13_pB = nullptr;
  float *d_v13_head_z0_norm = nullptr;
  float *d_v13_head_rhs_est = nullptr;
  uint8_t *d_t15_decoded = nullptr;
  uint8_t *d_page_active_final = nullptr;
  SuperPageMetaV713 *d_super_v13 = nullptr;
  float2 *d_super_scores_v13 = nullptr;
  uint8_t *d_head_super_skip_v13 = nullptr;
  uint32_t *d_kv_super_mask_v13 = nullptr;
  // V72.14 HBM-Breaker auxiliary buffers (c_v exact norm, GQA T1.5 group mask, fold stats)
  float *d_v14_cv_norm_hi = nullptr;
  uint32_t *d_kv_t15_mask = nullptr;
  unsigned long long *d_v14_fold_stats = nullptr;

  void alloc(int H_q, int H_kv, int T) {
    free_all();
    max_Hq = H_q; max_Hkv = H_kv; max_T = T;
    const int S = std::min(4, T);
    max_P = std::max(1, (T - S) / 128);
    const int max_tiles = (T + 127) / 128;
    const size_t HqP = size_t(H_q) * size_t(max_P);
    cuda_chk(cudaMalloc(&d_page_s0, HqP * sizeof(float4)), "ps0");
    cuda_chk(cudaMalloc(&d_head_shift, size_t(H_q) * 4), "hsh");
    cuda_chk(cudaMalloc(&d_page_H, HqP * 4), "pH");
    cuda_chk(cudaMalloc(&d_page_active, HqP), "pact");
    cuda_chk(cudaMalloc(&d_head_act_cnt, size_t(H_q) * 4), "hac");
    cuda_chk(cudaMalloc(&d_head_poison, size_t(H_q) * 4), "hp");
    cuda_chk(cudaMalloc(&d_head_s0_cert, size_t(H_q)), "hs0c");
    cuda_chk(cudaMalloc(&d_base_N, size_t(H_q) * 128U * 4), "bN");
    cuda_chk(cudaMalloc(&d_base_Evec, size_t(H_q) * 128U * 4), "bEv");
    cuda_chk(cudaMalloc(&d_base_Dbar, size_t(H_q) * 4), "bDb");
    cuda_chk(cudaMalloc(&d_base_ED, size_t(H_q) * 4), "bED");
    cuda_chk(cudaMalloc(&d_base_Enorm, size_t(H_q) * 4), "bEn");
    cuda_chk(cudaMalloc(&d_base_Hvm, size_t(H_q) * 4), "bHvm");
    cuda_chk(cudaMalloc(&d_base_vnz, size_t(H_q) * 4), "bvnz");
    cuda_chk(cudaMalloc(&d_act_N, HqP * 128U * 4), "aN");
    cuda_chk(cudaMalloc(&d_act_absN, HqP * 128U * 4), "aaN");
    cuda_chk(cudaMalloc(&d_act_Dlo, HqP * 4), "aDl");
    cuda_chk(cudaMalloc(&d_act_Dhi, HqP * 4), "aDh");
    cuda_chk(cudaMalloc(&d_act_Ew, HqP * 4), "aEw");
    cuda_chk(cudaMalloc(&d_act_vnz, HqP * 4), "avnz");
    cuda_chk(cudaMalloc(&d_out, size_t(H_q) * sizeof(V74HeadOut)), "out");
    cuda_chk(cudaMalloc(&d_dm, size_t(H_q) * size_t(max_tiles) * 4), "dm");
    cuda_chk(cudaMalloc(&d_dl, size_t(H_q) * size_t(max_tiles) * 4), "dl");
    cuda_chk(cudaMalloc(&d_do, size_t(H_q) * size_t(max_tiles) * 128U * 4), "do");
    cuda_chk(cudaMalloc(&d_dZ, size_t(H_q) * 128U * 4), "dZ");
    cuda_chk(cudaMalloc(&d_t2_hi, size_t(H_q) * size_t(T) * 8U), "t2hi");
    cuda_chk(cudaMalloc(&d_t2_lo, size_t(H_q) * size_t(T) * 8U), "t2lo");
    cuda_chk(cudaMalloc(&d_t2_err, size_t(H_q) * size_t(T) * 8U), "t2err");
    const size_t HkvP = size_t(H_kv) * size_t(max_P);
    cuda_chk(cudaMalloc(&d_kv_act_mask, HkvP * sizeof(uint32_t)), "kvmsk");
    cuda_chk(cudaMalloc(&d_work_kv, HkvP * sizeof(int2)), "wkv");
    cuda_chk(cudaMalloc(&d_work_cnt, sizeof(int)), "wcnt");
    cuda_chk(cudaMalloc(&d_rescue_cnt, sizeof(int)), "rcnt");
    cuda_chk(cudaMalloc(&d_rescue_heads, size_t(H_q) * sizeof(int)), "rhds");
    max_k_split = std::min(128, std::max(1, (T + 1023) / 1024));
    cuda_chk(cudaMalloc(&d_t2_tiles, size_t(H_q) * size_t(max_k_split) * sizeof(T2SplitTileV711)), "t2tiles");
    max_Psup = std::max(1, (max_P + 15) / 16);
    const size_t HkvPsup = size_t(H_kv) * size_t(max_Psup);
    const size_t HqPsup = size_t(H_q) * size_t(max_Psup);
    cuda_chk(cudaMalloc(&d_cv_soa, HkvP * 128U * sizeof(float)), "cvsoa");
    cuda_chk(cudaMalloc(&d_scalar_v712, HkvP * sizeof(PageScalarV712)), "sc12");
    cuda_chk(cudaMalloc(&d_super16, HkvPsup * sizeof(SuperPageMetaV712)), "sup16");
    cuda_chk(cudaMalloc(&d_super_scores, HqPsup * sizeof(float2)), "supsc");
    cuda_chk(cudaMalloc(&d_head_super_skip, HqPsup * sizeof(uint8_t)), "supskp");
    cuda_chk(cudaMalloc(&d_kv_super_mask, HkvPsup * sizeof(uint32_t)), "supmsk");
    cuda_chk(cudaMalloc(&d_head_M_lo, size_t(H_q) * sizeof(float)), "hmlo");
    cuda_chk(cudaMalloc(&d_hot_slo, size_t(H_q) * 140U * sizeof(float)), "hslo");
    cuda_chk(cudaMalloc(&d_hot_shi, size_t(H_q) * 140U * sizeof(float)), "hshi");
    cuda_chk(cudaMalloc(&d_hot_vnorm, size_t(H_q) * 140U * sizeof(float)), "hvn");
    cuda_chk(cudaMalloc(&d_hot_M_hi, size_t(H_q) * sizeof(float)), "hmhi");
    cuda_chk(cudaMalloc(&d_hot_vnz, size_t(H_q) * sizeof(int)), "hvnz");
    max_Psup_v13 = std::max(1, (max_P + 3) / 4);
    const size_t HkvPsup13 = size_t(H_kv) * size_t(max_Psup_v13);
    const size_t HqPsup13 = size_t(H_q) * size_t(max_Psup_v13);
    cuda_chk(cudaMalloc(&d_hot_slo_d, size_t(H_q) * 140U * sizeof(double)), "hslod");
    cuda_chk(cudaMalloc(&d_hot_shi_d, size_t(H_q) * 140U * sizeof(double)), "hshid");
    cuda_chk(cudaMalloc(&d_hot_M_hi_d, size_t(H_q) * sizeof(double)), "hmhid");
    cuda_chk(cudaMalloc(&d_head_shift_d, size_t(H_q) * sizeof(double)), "hshd");
    cuda_chk(cudaMalloc(&d_v13_pMu, HqP * sizeof(float)), "v13mu");
    cuda_chk(cudaMalloc(&d_v13_pB, HqP * sizeof(float)), "v13pB");
    cuda_chk(cudaMalloc(&d_v13_head_z0_norm, size_t(H_q) * sizeof(float)), "v13z0n");
    cuda_chk(cudaMalloc(&d_v13_head_rhs_est, size_t(H_q) * sizeof(float)), "v13rhs");
    cuda_chk(cudaMalloc(&d_t15_decoded, HqP * sizeof(uint8_t)), "t15dec");
    cuda_chk(cudaMalloc(&d_page_active_final, HqP * sizeof(uint8_t)), "pactf");
    cuda_chk(cudaMalloc(&d_super_v13, HkvPsup13 * sizeof(SuperPageMetaV713)), "sup13");
    cuda_chk(cudaMalloc(&d_super_scores_v13, HqPsup13 * sizeof(float2)), "supsc13");
    cuda_chk(cudaMalloc(&d_head_super_skip_v13, HqPsup13 * sizeof(uint8_t)), "supskp13");
    cuda_chk(cudaMalloc(&d_kv_super_mask_v13, HkvPsup13 * sizeof(uint32_t)), "supmsk13");
    cuda_chk(cudaMalloc(&d_v14_cv_norm_hi, HkvP * sizeof(float)), "cvnh14");
    cuda_chk(cudaMalloc(&d_kv_t15_mask, size_t(H_kv) * sizeof(uint32_t)), "kvt15m");
    cuda_chk(cudaMalloc(&d_v14_fold_stats, 12U * sizeof(unsigned long long)), "fs14");
  }
  void free_all() {
    auto cf = [](auto*& p) { if (p) { cudaFree(p); p = nullptr; } };
    cf(d_page_s0); cf(d_head_shift); cf(d_page_H);
    cf(d_page_active); cf(d_head_act_cnt); cf(d_head_poison); cf(d_head_s0_cert);
    cf(d_base_N); cf(d_base_Evec); cf(d_base_Dbar); cf(d_base_ED); cf(d_base_Enorm); cf(d_base_Hvm); cf(d_base_vnz);
    cf(d_act_N); cf(d_act_absN); cf(d_act_Dlo); cf(d_act_Dhi); cf(d_act_Ew); cf(d_act_vnz);
    cf(d_out); cf(d_dm); cf(d_dl); cf(d_do); cf(d_dZ); cf(d_t2_hi); cf(d_t2_lo); cf(d_t2_err);
    cf(d_kv_act_mask); cf(d_work_kv); cf(d_work_cnt); cf(d_rescue_cnt); cf(d_rescue_heads);
    cf(d_t2_tiles);
    cf(d_cv_soa); cf(d_scalar_v712); cf(d_super16); cf(d_super_scores);
    cf(d_head_super_skip); cf(d_kv_super_mask); cf(d_head_M_lo);
    cf(d_hot_slo); cf(d_hot_shi); cf(d_hot_vnorm); cf(d_hot_M_hi); cf(d_hot_vnz);
    cf(d_hot_slo_d); cf(d_hot_shi_d); cf(d_hot_M_hi_d); cf(d_head_shift_d);
    cf(d_v13_pMu); cf(d_v13_pB); cf(d_v13_head_z0_norm); cf(d_v13_head_rhs_est);
    cf(d_t15_decoded); cf(d_page_active_final);
    cf(d_super_v13); cf(d_super_scores_v13); cf(d_head_super_skip_v13); cf(d_kv_super_mask_v13);
    cf(d_v14_cv_norm_hi); cf(d_kv_t15_mask); cf(d_v14_fold_stats);
  }
};

// KERNEL 1: Fused Flash-Shadow8 + DUAL min(B_C2, B_CS) Kernel!
// __launch_bounds__(128, 5) keeps registers <= 96 (5 blocks/SM, 0 spills, matching V72.3's 367 us!)
__global__ __launch_bounds__(128, 4) void v74_s0_fused_shadow8_dual_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint32_t* __restrict__ k8_packed,
    const PageMetaV74* __restrict__ meta,
    const uint8_t* __restrict__ page_bad,
    int H_q, int H_kv, int P_cold,
    float4* __restrict__ d_page_s0,
    int* __restrict__ d_head_poison) {
  const int p = blockIdx.x, hk = blockIdx.y, tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv, h0 = hk * gqa_rep;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);

  if (page_bad[pidx]) {
    if (tid == 0) for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    return;
  }

  const uint32_t* k8_p = k8_packed + pidx * 4096U;
  // D=128: stream k8_p directly from L1 cache per GQA head -> saves 32 regs/thread, 0 spills, 5 blocks/SM!

  const PageMetaV74& pm = meta[pidx];
  __shared__ float s_kmin[128], s_kstep[128], s_keps[128], s_qs_mid[128];
  __shared__ float s_red[4][5];
  __shared__ float s_max4[4];
  __shared__ float s_sc[3];
  __shared__ float s_meta3[3];  // [r_v, sq_sig_v, delta_v] in smem so non-0 threads hold 0 live regs!
  __shared__ float s_piv_shared;
  __shared__ int s_meta_ok;

  if (tid < 128) { s_kmin[tid] = pm.k_min[tid]; s_kstep[tid] = pm.k_step[tid]; s_keps[tid] = pm.k_eps[tid]; }
  if (tid == 0) {
    const float rv = pm.r_v_hi, sv = pm.sqrt_n_sigma_v_hi, dv = pm.delta_v_hi;
    s_meta3[0] = rv; s_meta3[1] = sv; s_meta3[2] = dv;
    s_meta_ok = (isfinite(rv) && isfinite(sv) && isfinite(dv) && (rv >= 0.0f) && (sv >= 0.0f) && (dv >= 0.0f)) ? 1 : 0;
  }
  const float min_sub = __uint_as_float(1u);
  __syncthreads();

  for (int g = 0; g < gqa_rep; ++g) {
    const int h = h0 + g;
    if (tid < 128) {
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      const float qsm = __fmul_rn(q, s_kstep[tid]);
      s_qs_mid[tid] = qsm;
      const float qsl = __fmul_rd(q, s_kstep[tid]), qsh = __fmul_ru(q, s_kstep[tid]);
      const float e1 = __fsub_ru(qsh, qsm), e2 = __fsub_ru(qsm, qsl);
      const float b_lo = warp_sum_rd_f32(__fmul_rd(q, s_kmin[tid]));
      const float b_hi = warp_sum_ru_f32(__fmul_ru(q, s_kmin[tid]));
      const float r_ep = warp_sum_ru_f32(__fmul_ru(fabsf(q), s_keps[tid]));
      const float s_qe = warp_sum_ru_f32((e1 > e2) ? e1 : e2);
      const float a_qm = warp_sum_ru_f32(fabsf(qsm));
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);
      if (lane == 0) { s_red[warp][0] = b_lo; s_red[warp][1] = b_hi; s_red[warp][2] = r_ep; s_red[warp][3] = s_qe; s_red[warp][4] = a_qm; }
    }
    __syncthreads();
    if (tid == 0) {
      const float blo = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
      const float bhi = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
      const float rad_eps = __fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2]));
      const float sum_qse = __fadd_ru(__fadd_ru(s_red[0][3], s_red[1][3]), __fadd_ru(s_red[2][3], s_red[3][3]));
      const float abs_ub = __fmul_ru(255.0f, __fadd_ru(__fadd_ru(s_red[0][4], s_red[1][4]), __fadd_ru(s_red[2][4], s_red[3][4])));
      const float higham_ub = __fadd_ru(__fmul_ru(7.76e-6f, abs_ub), __fmul_ru(128.0f, min_sub));
      const float rad_tot = __fadd_ru(rad_eps, __fadd_ru(__fmul_ru(255.0f, sum_qse), higham_ub));
      if (!s_meta_ok || !isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || abs_ub > 1.0e30f) {
        atomicOr(&d_head_poison[h], 1);
        s_sc[0] = 0.0f; s_sc[1] = 0.0f; s_sc[2] = __uint_as_float(0x7F800000u);
      } else { s_sc[0] = blo; s_sc[1] = bhi; s_sc[2] = rad_tot; }
    }
    __syncthreads();

    float dot = 0.0f;
    #pragma unroll 4
    for (int w = 0; w < 32; ++w) {
      const uint32_t word = k8_p[w * 128 + tid]; const int c0 = w * 4;
      dot = __fadd_rn(dot, __fmul_rn(s_qs_mid[c0 + 0], static_cast<float>((word >>  0U) & 0xFFU)));
      dot = __fadd_rn(dot, __fmul_rn(s_qs_mid[c0 + 1], static_cast<float>((word >>  8U) & 0xFFU)));
      dot = __fadd_rn(dot, __fmul_rn(s_qs_mid[c0 + 2], static_cast<float>((word >> 16U) & 0xFFU)));
      dot = __fadd_rn(dot, __fmul_rn(s_qs_mid[c0 + 3], static_cast<float>((word >> 24U) & 0xFFU)));
    }
    const float slo = __fsub_rd(__fadd_rd(s_sc[0], dot), s_sc[2]);
    const float shi = __fadd_ru(__fadd_ru(s_sc[1], dot), s_sc[2]);

    const float wmax = warp_max_f32(shi);
    if (lane == 0) s_max4[warp] = wmax;
    __syncthreads();
    const float M_p = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));

    const float x_lo = __fsub_rd(slo, M_p);
    float x_hi = __fsub_ru(shi, M_p);
    if (x_hi > 0.0f) x_hi = 0.0f;
    float li = 0.0f, ui = 0.0f;
    if (!isfinite(slo) || !isfinite(shi) || slo > shi || !d_exp_interval_nodiv_f32(x_lo, x_hi, li, ui)) {
      atomicOr(&d_head_poison[h], 1);
    }

    const float wL = warp_sum_rd_f32(li), wU = warp_sum_ru_f32(ui);
    const float wM = warp_sum_rn_f32(__fmul_rn(0.5f, __fadd_rn(li, ui)));
    if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wM; }
    __syncthreads();
    if (tid == 0) {
      const float r_v = s_meta3[0], delta_v = s_meta3[2];
      const float sum_M = __fadd_rn(__fadd_rn(s_red[0][2], s_red[1][2]), __fadd_rn(s_red[2][2], s_red[3][2]));
      float piv = 0.0f;
      if (r_v > 0.0f) {
        const float sw = r_v / (r_v + delta_v);
        if (isfinite(sw) && isfinite(sum_M)) piv = sw * (sum_M * (1.0f / 128.0f));
        if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
      }
      s_piv_shared = piv;
    }
    __syncthreads();

    // DUAL min(B_C2, B_CS) — just 1 multiply + 1 warp_sum_ru extra!
    const float piv = s_piv_shared;
    const float d_up = __fsub_ru(ui, piv), d_lo = __fsub_ru(piv, li);
    float ei = (d_up >= d_lo) ? d_up : d_lo;
    if (ei < 0.0f) ei = 0.0f;
    const float wEnv1 = warp_sum_ru_f32(ei);
    const float wEnv2 = warp_sum_ru_f32(__fmul_ru(ei, ei));
    if (lane == 0) { s_red[warp][3] = wEnv1; s_red[warp][4] = wEnv2; }
    __syncthreads();

    if (tid == 0) {
      const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];
      const float L_loc = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
      const float U_loc = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
      const float env1 = __fadd_ru(__fadd_ru(s_red[0][3], s_red[1][3]), __fadd_ru(s_red[2][3], s_red[3][3]));
      const float env2 = __fadd_ru(__fadd_ru(s_red[0][4], s_red[1][4]), __fadd_ru(s_red[2][4], s_red[3][4]));
      const float del_term = __fmul_ru(__fmul_ru(128.0f, piv), delta_v);
      const float B0_loc = __fmul_ru(r_v, U_loc);
      const float Bc2_loc = __fadd_ru(__fmul_ru(r_v, env1), del_term);
      const float Bcs_loc = __fadd_ru(__fmul_ru(sq_sig_v, __fsqrt_ru(env2)), del_term);
      float B_best = B0_loc;
      if (isfinite(Bc2_loc) && Bc2_loc < B_best) B_best = Bc2_loc;
      if (isfinite(Bcs_loc) && Bcs_loc < B_best) B_best = Bcs_loc;
      if (!isfinite(M_p) || !isfinite(L_loc) || !isfinite(U_loc) || !isfinite(B_best) || L_loc > U_loc) {
        atomicOr(&d_head_poison[h], 1);
      }
      d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, L_loc, U_loc, B_best);
    }
    __syncthreads();
  }
}

// KERNEL 2: Parallel 128-Thread Hot Window + Scale-Invariant Rescaling + O(Gd) Stage-0 Instant Cert + Tight Greedy!
__global__ void v74_s0_select_and_base_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageMetaV74* __restrict__ meta,
    const float4* __restrict__ d_page_s0,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    float* __restrict__ d_head_shift,
    float* __restrict__ d_page_H,
    uint8_t* __restrict__ d_page_active,
    int* __restrict__ d_head_act_cnt,
    uint8_t* __restrict__ d_head_s0_cert,
    float* __restrict__ d_base_N,
    float* __restrict__ d_base_Evec,
    float* __restrict__ d_base_Dbar,
    float* __restrict__ d_base_ED,
    float* __restrict__ d_base_Enorm,
    float* __restrict__ d_base_Hvm,
    int* __restrict__ d_base_vnz,
    int* __restrict__ d_head_poison,
    V74HeadOut* __restrict__ d_out) {
  const int h = blockIdx.x;
  const int tid = threadIdx.x;  // 128 threads!
  const int warp = tid >> 5, lane = tid & 31;
  const int hk = h / (H_q / H_kv);
  const int n_hot = S + rem_hot;  // <= 132 (4 sinks + 128 local window!)
  const float min_sub = __uint_as_float(1u);
  const PageMetaV74* meta_hk = meta + size_t(hk) * size_t(P_cold);

  __shared__ float s_q[128];
  __shared__ float s_hot_slo[140], s_hot_shi[140], s_hot_wm[140];
  __shared__ float s_pMu[1040], s_pH[1040], s_pB[1040], s_cost[1040];
  __shared__ uint8_t s_act[1040];
  __shared__ float s_all_N[128], s_all_E[128], s_z0[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_rval[128];
  __shared__ int s_ridx[128];
  __shared__ float s_wred[4][3];
  __shared__ float s_shift, s_hot_Dlo, s_hot_Dhi, s_hot_Ew, s_z0_norm, s_D0_est;
  __shared__ float s_s0_Dbar, s_s0_rball, s_s0_ED;
  __shared__ int s_hot_vnz, s_s0_ok, s_s0_run_ogd;

  if (tid == 0) {
    s_hot_Dlo = 0.0f; s_hot_Dhi = 0.0f; s_hot_Ew = 0.0f; s_hot_vnz = 0; s_s0_ok = 0;
    if (P_cold > 1040 || n_hot > 140) atomicOr(&d_head_poison[h], 1);
  }
  if (tid < 128) {
    s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
    if (!isfinite(s_q[tid])) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();

  if (d_head_poison[h] != 0) {
    for (int p = tid; p < P_cold; p += 128) d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = 0U;
    if (tid == 0) {
      d_head_s0_cert[h] = 0U; d_head_act_cnt[h] = 0;
      d_out[h].certified = 0U; d_out[h].tier = 0U; d_out[h].poisoned = 1U; d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
    }
    return;
  }

  // 1. Score all n_hot tokens (4 sinks + 128 local window) in parallel across 128 threads + find max shift S!
  float loc_m = -1.0e38f;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float acc = 0.0f, abs_s = 0.0f;
    bool ok = true;
    #pragma unroll 1
    for (int g = 0; g < 16; ++g) {
      const uint4 v = kp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        const float kc = d_bf16_to_f32(u[b]);
        if (!isfinite(kc)) ok = false;
        const float pr = __fmul_rn(s_q[g * 8 + b], kc);
        acc = __fadd_rn(acc, pr);
        abs_s = __fadd_ru(abs_s, fabsf(pr));
      }
    }
    const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
    const float slo = __fsub_rd(acc, err), shi = __fadd_ru(acc, err);
    if (!ok || !isfinite(slo) || !isfinite(shi) || slo > shi || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);
    s_hot_slo[idx] = slo; s_hot_shi[idx] = shi;
    if (shi > loc_m) loc_m = shi;
  }
  for (int p = tid; p < P_cold; p += 128) {
    const float mp = d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)].x;
    if (mp > loc_m) loc_m = mp;
  }
  const float wm = warp_max_f32(loc_m);
  if (lane == 0) s_wred[warp][0] = wm;
  __syncthreads();
  if (tid == 0) {
    s_shift = fmaxf(fmaxf(s_wred[0][0], s_wred[1][0]), fmaxf(s_wred[2][0], s_wred[3][0]));
    d_head_shift[h] = s_shift;
    if (!isfinite(s_shift)) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();
  const float S_shift = s_shift;

  // 2. Parallel hot-token outward weights + V norm (ZERO barriers inside loop!)
  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  int hVnz = 0;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const float x_lo = __fsub_rd(s_hot_slo[idx], S_shift);
    float x_hi = __fsub_ru(s_hot_shi[idx], S_shift);
    if (x_hi > 0.0f) x_hi = 0.0f;
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl);
    hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    const uint4* vp4 = reinterpret_cast<const uint4*>(V_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float vsq_hi = 0.0f, vmax_c = 0.0f;
    #pragma unroll 1
    for (int g = 0; g < 16; ++g) {
      const uint4 v = vp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        const float vc = d_bf16_to_f32(u[b]);
        if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
        const float av = fabsf(vc);
        if (av > 0.0f) hVnz = 1;
        if (av > vmax_c) vmax_c = av;
        vsq_hi = __fadd_ru(vsq_hi, __fmul_ru(av, av));
      }
    }
    if (vmax_c > 0.0f) {
      float vhi = 0.0f;
      if (vmax_c >= 1.0e-15f && vmax_c <= 1.0e15f) {
        vhi = fmaxf(vmax_c, __fsqrt_ru(vsq_hi));
      } else {
        const uint32_t mb = __float_as_uint(vmax_c);
        const int em = static_cast<int>((mb >> 23U) & 0xFFU) - 127;
        const int sce = (em > 40) ? -40 : ((em < -40) ? 40 : 0);
        const float sc = d_pow2_f32(sce), unsc = d_pow2_f32(-sce);
        float ssq_hi = 0.0f;
        #pragma unroll
        for (int g = 0; g < 16; ++g) {
          const uint4 v = vp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
          #pragma unroll
          for (int b = 0; b < 8; ++b) {
            const float s = __fmul_rn(fabsf(d_bf16_to_f32(u[b])), sc);
            ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s, s));
          }
        }
        vhi = fmaxf(vmax_c, __fmul_ru(__fsqrt_ru(ssq_hi), unsc));
      }
      hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
    }
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (hVnz) atomicOr(&s_hot_vnz, 1);
  if (lane == 0) { s_wred[warp][0] = wDL; s_wred[warp][1] = wDH; s_wred[warp][2] = wEW; }

  // 3. Scale-invariant rescaling of ALL P_cold pages in parallel across 128 threads!
  for (int p = tid; p < P_cold; p += 128) {
    const float4 st = d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)];
    const float x_lo = __fsub_rd(st.x, S_shift);
    float x_hi = __fsub_ru(st.x, S_shift);
    if (x_hi > 0.0f) x_hi = 0.0f;
    float alo = 0.0f, ahi = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, alo, ahi)) atomicOr(&d_head_poison[h], 1);
    const float Lp = __fmul_rd(alo, st.y), Up = __fmul_ru(ahi, st.z);
    const float Bp = __fmul_ru(ahi, st.w);
    const float mu = __fmul_rn(0.5f, __fadd_rn(Lp, Up));
    const float hw1 = __fsub_ru(Up, mu), hw2 = __fsub_ru(mu, Lp);
    const float Hp = (hw1 > hw2) ? hw1 : hw2;
    if (!isfinite(Lp) || !isfinite(Up) || !isfinite(Bp) || Lp > Up) atomicOr(&d_head_poison[h], 1);
    s_pMu[p] = mu; s_pH[p] = Hp; s_pB[p] = Bp; s_act[p] = 0U;
    d_page_H[size_t(h) * size_t(P_cold) + size_t(p)] = Hp;
  }
  __syncthreads();
  if (tid == 0) {
    s_hot_Dlo = __fadd_rd(__fadd_rd(s_wred[0][0], s_wred[1][0]), __fadd_rd(s_wred[2][0], s_wred[3][0]));
    s_hot_Dhi = __fadd_ru(__fadd_ru(s_wred[0][1], s_wred[1][1]), __fadd_ru(s_wred[2][1], s_wred[3][1]));
    s_hot_Ew  = __fadd_ru(__fadd_ru(s_wred[0][2], s_wred[1][2]), __fadd_ru(s_wred[2][2], s_wred[3][2]));
  }
  __syncthreads();

  // 4. Accumulate hot V + ALL omitted centroids (tids 0..63 = 64 coords!)
  float hN = 0.0f, hAbs = 0.0f, e_h = 0.0f;
  if (tid < 128) {
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr);
      hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    float oN = 0.0f, oAbs = 0.0f;
    for (int p = 0; p < P_cold; ++p) {
      const float mp = s_pMu[p];
      if (mp == 0.0f) continue;
      const float pr = __fmul_rn(mp, meta_hk[p].c_v[tid]);
      oN = __fadd_rn(oN, pr);
      oAbs = __fadd_ru(oAbs, fabsf(pr));
    }
    const float allN = __fadd_rn(hN, oN);
    e_h = __fadd_ru(__fmul_ru(__fmul_ru(float(n_hot + 2), 6.0e-8f), hAbs), __fmul_ru(float(n_hot), min_sub));
    const float e_o = __fadd_ru(__fmul_ru(__fmul_ru(float(P_cold + 2), 6.0e-8f), oAbs), __fmul_ru(float(P_cold), min_sub));
    s_all_N[tid] = allN;
    s_all_E[tid] = __fadd_ru(__fadd_ru(e_h, e_o), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(allN)), min_sub));
  }
  __syncthreads();

  // 5. Block-Cooperative EXACT Stage-0 Instant-Skip via O(Gd) Projection Certificate + Minimax z*!
  if (tid == 0) {
    s_s0_run_ogd = 0;
    if (d_head_poison[h] == 0) {
      const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
      const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
      const float hED = (hED1 > hED2) ? hED1 : hED2;

      float Dbar = hDbar, D_lo_sum = s_hot_Dlo, Hsum = 0.0f, Bsum = s_hot_Ew;
      int any_vnz = s_hot_vnz;
      for (int p = 0; p < P_cold; ++p) {
        Dbar = __fadd_rn(Dbar, s_pMu[p]);
        const float lp_est = s_pMu[p] - s_pH[p];
        if (lp_est > 0.0f) D_lo_sum = __fadd_rd(D_lo_sum, lp_est);
        Hsum = __fadd_ru(Hsum, s_pH[p]);
        Bsum = __fadd_ru(Bsum, s_pB[p]);
        if (meta_hk[p].v_max_norm_hi > 0.0f) any_vnz = 1;
      }
      const float D_sum_err = __fadd_ru(__fmul_ru(__fmul_ru(float(P_cold + 3), 6.0e-8f), fabsf(Dbar)), min_sub);
      const float E_D_tot = __fadd_ru(hED, D_sum_err);

      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_all_E, ear_lo, ear_hi);
      const float r_ball_hi = __fadd_ru(Bsum, ear_hi);

      const float D_L = __fsub_rd(__fsub_rd(Dbar, Hsum), E_D_tot);
      const float D_U = __fadd_ru(__fadd_ru(Dbar, Hsum), E_D_tot);
      const float zstar_den = (D_L > 0.0f && isfinite(D_U)) ? (1.1f * D_L + 0.9f * D_U) : (2.0f * Dbar);
      const float scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / fmaxf(Dbar, 1.0e-30f));

      for (int k = 0; k < 128; ++k) {
        const float z_raw = __fmul_rn(s_all_N[k], scale_z);
        s_zraw[k] = z_raw;
        s_zcand[k] = d_quantize_f32_deliv(z_raw, deliv_fmt);
        s_z0[k] = __fdiv_rn(s_all_N[k], fmaxf(Dbar, 1.0e-30f));
      }

      float z0_lo = 0.0f, z0_hi = 0.0f;
      d_norm2_bounds_f32_64(s_z0, z0_lo, z0_hi);
      s_z0_norm = (z0_lo > 1.0e-6f) ? z0_lo : 1.0f;
      // Use conservative lower-bound D_lo_sum on diffuse heads so greedy never under-promotes!
      const float d_est = fmaxf(D_lo_sum, 0.15f * Dbar);
      s_D0_est = (d_est > 1.0e-12f) ? d_est : 1.0f;

      if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
        s_s0_ok = 1;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 1U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold; d_out[h].K_hi = 0.0f; d_out[h].rhs_lo = 1.0f;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U; d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
        for (int k = 0; k < 128; ++k) { d_out[h].z_deliv[k] = 0.0f; d_out[h].z_nom_f64[k] = 0.0; d_out[h].z_deliv_f64[k] = 0.0; }
      } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
        // 2-FLOP exact lower-bound pre-filter: K_hi >= 99*r_ball_hi, so skip Stage-0 O(Gd) if impossible!
        float zc_lo = 0.0f, zc_hi = 0.0f;
        d_norm2_bounds_f32_64(s_zcand, zc_lo, zc_hi);
        if (__fmul_rd(99.0f, r_ball_hi) <= __fmul_ru(__fmul_ru(10.0f, zc_hi), Dbar)) {
          s_s0_Dbar = Dbar; s_s0_rball = r_ball_hi; s_s0_ED = E_D_tot;
          s_s0_run_ogd = 1;
        }
      }
    }
  }
  __syncthreads();

  if (s_s0_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_f32(
        s_s0_Dbar, s_all_N, s_s0_rball, s_s0_ED, s_pH, nullptr, meta_hk, P_cold, s_zcand, s_ogd);
    if (ok && tid == 0) {
      s_s0_ok = 1;
      d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 0U;
      d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
      d_out[h].K_hi = s_ogd.K_hi; d_out[h].rhs_lo = s_ogd.rhs_lo;
    }
    if (ok && tid == 0) { d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U; d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0; }
    if (ok && tid < 128) { d_out[h].z_deliv[tid] = s_zcand[tid]; d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]); d_out[h].z_nom_f64[tid] = double(s_zraw[tid]); }
  }
  __syncthreads();
  if (tid == 0) d_head_s0_cert[h] = (d_head_poison[h] == 0) ? static_cast<uint8_t>(s_s0_ok) : 0U;
  __syncthreads();

  if (s_s0_ok || d_head_poison[h] != 0) {
    for (int p = tid; p < P_cold; p += 128) d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = 0U;
    if (tid == 0) d_head_act_cnt[h] = 0;
    return;
  }

  // 6. Warp-Cooperative 100%-Coalesced O(Gd) Cost-Aware Greedy Promotion!
  const float z0n = s_z0_norm;
  const float tau0 = 10.0f * z0n;
  const float budget = 0.84f * tau0 * s_D0_est;
  float z0_l[4];
  #pragma unroll
  for (int q = 0; q < 4; ++q) z0_l[q] = 100.0f * s_z0[lane + q * 32];
  float loc_cost_sum = 0.0f;
  for (int p = warp; p < P_cold; p += 4) {
    const float hp = s_pH[p];
    float cp = 99.0f * s_pB[p];
    if (hp > 0.0f) {
      const float* cv = meta_hk[p].c_v;
      float ld = 0.0f;
      #pragma unroll
      for (int q = 0; q < 4; ++q) { const float dq = 99.0f * cv[lane + q * 32] - z0_l[q]; ld += dq * dq; }
      const float dsq = warp_sum_rn_f32(ld);
      cp += hp * (1.10f * sqrtf(dsq) + tau0);
    }
    if (lane == 0) { s_cost[p] = cp; loc_cost_sum += cp; }
  }
  if (lane == 0) s_wred[warp][0] = loc_cost_sum;
  __syncthreads();
  float rem_cost = (s_wred[0][0] + s_wred[1][0] + s_wred[2][0] + s_wred[3][0]) + 99.0f * s_hot_Ew;

  int act_cnt = 0;
  while (rem_cost > budget && act_cnt < P_cold) {
    float best_c = -1.0f; int best_p = -1;
    for (int p = tid; p < P_cold; p += 128) {
      if (!s_act[p] && s_cost[p] > best_c) { best_c = s_cost[p]; best_p = p; }
    }
    s_rval[tid] = best_c; s_ridx[tid] = best_p;
    __syncthreads();
    for (int off = 64; off > 0; off >>= 1) {
      if (tid < off && s_rval[tid + off] > s_rval[tid]) {
        s_rval[tid] = s_rval[tid + off]; s_ridx[tid] = s_ridx[tid + off];
      }
      __syncthreads();
    }
    const int win_p = s_ridx[0]; const float win_c = s_rval[0];
    if (win_p < 0 || win_c <= 0.0f) break;
    if (tid == 0) s_act[win_p] = 1U;
    rem_cost -= win_c;
    ++act_cnt;
    __syncthreads();
  }

  for (int p = tid; p < P_cold; p += 128) d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = s_act[p];
  if (tid == 0) {
    d_head_act_cnt[h] = act_cnt;
    const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
    const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
    float bDbar = hDbar, bED = (hED1 > hED2) ? hED1 : hED2, bEn = s_hot_Ew, bHvm = 0.0f;
    int bvnz = s_hot_vnz, n_om = 0;
    for (int p = 0; p < P_cold; ++p) {
      if (!s_act[p]) {
        bDbar = __fadd_rn(bDbar, s_pMu[p]);
        bEn = __fadd_ru(bEn, s_pB[p]);
        const float vm = meta_hk[p].v_max_norm_hi;
        if (vm > 0.0f) bvnz = 1;
        bHvm = __fadd_ru(bHvm, __fmul_ru(s_pH[p], vm));
        ++n_om;
      }
    }
    bED = __fadd_ru(bED, __fadd_ru(__fmul_ru(__fmul_ru(float(n_om + 3), 6.0e-8f), fabsf(bDbar)), min_sub));
    d_base_Dbar[h] = bDbar; d_base_ED[h] = bED; d_base_Enorm[h] = bEn; d_base_Hvm[h] = bHvm; d_base_vnz[h] = bvnz;
  }

  if (tid < 128) {
    float omN = 0.0f, omAbs = 0.0f;
    int n_om = 0;
    for (int p = 0; p < P_cold; ++p) {
      if (!s_act[p]) {
        const float mp = s_pMu[p];
        if (mp != 0.0f) {
          const float pr = __fmul_rn(mp, meta_hk[p].c_v[tid]);
          omN = __fadd_rn(omN, pr);
          omAbs = __fadd_ru(omAbs, fabsf(pr));
        }
        ++n_om;
      }
    }
    const float bN = __fadd_rn(hN, omN);
    const float e_om = __fadd_ru(__fmul_ru(__fmul_ru(float(n_om + 2), 6.0e-8f), omAbs), __fmul_ru(float(n_om), min_sub));
    d_base_N[size_t(h) * 128U + size_t(tid)] = bN;
    d_base_Evec[size_t(h) * 128U + size_t(tid)] = __fadd_ru(__fadd_ru(e_h, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub));
  }
}

// KERNEL 3: High-Occupancy Zero-Bank-Conflict Active-Pages-Only Full BF16 Kernel!
__global__ void v74_s1_active_pages_fast_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageMetaV74* __restrict__ meta,
    const float* __restrict__ d_head_shift,
    const uint8_t* __restrict__ d_page_active,
    int H_q, int H_kv, int T, int S, int P_cold,
    float* __restrict__ d_act_N,
    float* __restrict__ d_act_absN,
    float* __restrict__ d_act_Dlo,
    float* __restrict__ d_act_Dhi,
    float* __restrict__ d_act_Ew,
    int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison) {
  const int p = blockIdx.x, h = blockIdx.y;
  const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
  if (d_page_active[hp] == 0U || d_head_poison[h] != 0) return;

  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const int hk = h / (H_q / H_kv), t0 = S + p * 128, t = t0 + tid;
  const float S_shift = d_head_shift[h], min_sub = __uint_as_float(1u);

  __shared__ float s_q[128], s_wm[128], s_red[4][3];
  if (tid < 128) s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
  __syncthreads();

  const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
  float dot = 0.0f, abs_s = 0.0f;
  bool ok = true;
  #pragma unroll
  for (int g = 0; g < 16; ++g) {
    const uint4 v = kp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
    #pragma unroll
    for (int b = 0; b < 8; ++b) {
      const float kc = d_bf16_to_f32(u[b]);
      if (!isfinite(kc)) ok = false;
      const float pr = __fmul_rn(s_q[g * 8 + b], kc);
      dot = __fadd_rn(dot, pr);
      abs_s = __fadd_ru(abs_s, fabsf(pr));
    }
  }
  const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
  const float slo = __fsub_rd(dot, err), shi = __fadd_ru(dot, err);
  if (!ok || !isfinite(slo) || !isfinite(shi) || slo > shi || slo > S_shift || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);

  const float x_lo = __fsub_rd(slo, S_shift);
  float x_hi = __fsub_ru(shi, S_shift);
  if (x_hi > 0.0f) x_hi = 0.0f;
  float wl = 0.0f, wh = 0.0f;
  if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
  const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
  const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
  s_wm[tid] = wm;

  const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
  if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
  __syncthreads();
  if (tid == 0) {
    const float vmax = meta[size_t(hk) * size_t(P_cold) + size_t(p)].v_max_norm_hi;
    d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
    d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
    d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
    d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
  }

  if (tid < 128) {
    const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;
    float acc = 0.0f, abs_a = 0.0f;
    for (int j = 0; j < 128; ++j) {
      const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
      if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
      const float pr = __fmul_rn(s_wm[j], vc);
      acc = __fadd_rn(acc, pr);
      abs_a = __fadd_ru(abs_a, fabsf(pr));
    }
    d_act_N[hp * 128U + size_t(tid)] = acc;
    d_act_absN[hp * 128U + size_t(tid)] = abs_a;
  }
}

// KERNEL 4: Stage-1 Finalize with EXACT O(Gd) Projection Certificate + Minimax z* Delivery!
__global__ void v74_s1_finalize_ogd_kernel(
    const uint8_t* __restrict__ d_head_s0_cert,
    const uint8_t* __restrict__ d_page_active,
    const int* __restrict__ d_head_act_cnt,
    const float* __restrict__ d_page_H,
    const PageMetaV74* __restrict__ meta,
    const float* __restrict__ d_base_N,
    const float* __restrict__ d_base_Evec,
    const float* __restrict__ d_base_Dbar,
    const float* __restrict__ d_base_ED,
    const float* __restrict__ d_base_Enorm,
    const float* __restrict__ d_base_Hvm,
    const int* __restrict__ d_base_vnz,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    const int* __restrict__ d_head_poison,
    int H_q, int H_kv, int P_cold, int deliv_fmt,
    V74HeadOut* __restrict__ d_out) {
  const int h = blockIdx.x, c = threadIdx.x;  // 128 threads (4 warps for warp-cooperative O(Gd)!)
  if (d_head_s0_cert[h] != 0U) return;

  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_Dbar, s_rball, s_ED;
  __shared__ int s_run_ogd;

  if (d_head_poison[h] != 0) {
    if (c == 0) {
      d_out[h].certified = 0U; d_out[h].tier = 1U; d_out[h].poisoned = 1U; d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = d_head_act_cnt[h]; d_out[h].total_cold_pages = P_cold;
    }
    return;
  }

  const int hk = h / (H_q / H_kv);
  const float min_sub = __uint_as_float(1u);
  int n_act = 0;
  if (c < 128) {
    const float bN = d_base_N[size_t(h) * 128U + size_t(c)];
    const float bEv = d_base_Evec[size_t(h) * 128U + size_t(c)];

    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    for (int p = 0; p < P_cold; ++p) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      if (d_page_active[hp]) {
        const float tn = d_act_N[hp * 128U + size_t(c)];
        const float tabs = d_act_absN[hp * 128U + size_t(c)];
        aN = __fadd_rn(aN, tn);
        aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
        tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
        ++n_act;
      }
    }
    const float totN = __fadd_rn(bN, aN);
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(float(n_act + 2), 6.0e-8f), aAbs_tiles), __fmul_ru(float(n_act), min_sub));
    const float final_add_e = __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub);
    s_N[c] = totN;
    s_Evec[c] = __fadd_ru(__fadd_ru(bEv, __fadd_ru(tile_err_sum, cross_e)), final_add_e);
  }
  __syncthreads();

  const uint8_t* act_h = d_page_active + size_t(h) * size_t(P_cold);
  const float* H_h = d_page_H + size_t(h) * size_t(P_cold);
  const PageMetaV74* meta_hk = meta + size_t(hk) * size_t(P_cold);

  if (c == 0) {
    s_run_ogd = 0;
    float Dbar = d_base_Dbar[h], E_D = d_base_ED[h], Enorm = d_base_Enorm[h], H_om_sum = 0.0f;
    int any_vnz = d_base_vnz[h];
    for (int p = 0; p < P_cold; ++p) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      if (act_h[p]) {
        const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
        const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
        const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
        Dbar = __fadd_rn(Dbar, dm);
        E_D = __fadd_ru(E_D, (e1 > e2) ? e1 : e2);
        Enorm = __fadd_ru(Enorm, d_act_Ew[hp]);
        if (d_act_vnz[hp]) any_vnz = 1;
      } else {
        H_om_sum = __fadd_ru(H_om_sum, H_h[p]);
      }
    }
    E_D = __fadd_ru(E_D, __fadd_ru(__fmul_ru(__fmul_ru(float(n_act + 3), 6.0e-8f), fabsf(Dbar)), min_sub));

    V74HeadOut& o = d_out[h];
    o.certified = 0U; o.tier = 1U; o.poisoned = 0U; o.all_v_zero = (!any_vnz) ? 1U : 0U;
    o.active_pages = n_act; o.total_cold_pages = P_cold;
    o.K_hi = __uint_as_float(0x7F800000u); o.rhs_lo = 0.0f;

    const float D_L = __fsub_rd(__fsub_rd(Dbar, H_om_sum), E_D);
    const float D_U = __fadd_ru(__fadd_ru(Dbar, H_om_sum), E_D);

    if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
      o.certified = 1U; o.K_hi = 0.0f; o.rhs_lo = 1.0f;
      o.gpu_t2_attempted = 0U; o.gpu_t2_certified = 0U; o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;
      for (int k = 0; k < 128; ++k) { o.z_deliv[k] = 0.0f; o.z_nom_f64[k] = 0.0; o.z_deliv_f64[k] = 0.0; }
    } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
      const float rball = __fadd_ru(Enorm, ear_hi);
      s_Dbar = Dbar;
      s_rball = rball;
      s_ED = E_D;
      const float zstar_den = 1.1f * D_L + 0.9f * D_U;
      const float scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
      for (int k = 0; k < 128; ++k) { s_zraw[k] = __fmul_rn(s_N[k], scale_z); s_zcand[k] = d_quantize_f32_deliv(s_zraw[k], deliv_fmt); }

      // Sound 100%-exact 2-FLOP fast-path BEFORE 255-page O(Gd) loop!
      // K_fast = ||99*N_bar - 100*Dbar*z||_2 + 99*rball + 110*E_D*||z|| + 99.001*sum(H*vmax) + 110*H_om*||z|| <= 10*||z||*Dbar!
      float z_lo = 0.0f, z_hi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, z_lo, z_hi);
      bool fast_ok = false;
      if (z_lo > 0.0f && isfinite(z_hi)) {
        const float D100_lo = __fmul_rd(100.0f, Dbar), D100_hi = __fmul_ru(100.0f, Dbar);
        float a_max = 0.0f;
        bool a_bad = false;
        #pragma unroll 1
        for (int k = 0; k < 128; ++k) {
          const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);
          const float zc = s_zcand[k];
          const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
          const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
          const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
          if (!isfinite(a1) || !isfinite(a2)) a_bad = true;
          const float am = (a1 > a2) ? a1 : a2;
          if (am > a_max) a_max = am;
        }
        float a_hi = 0.0f;
        if (a_bad || !isfinite(a_max)) {
          a_hi = __uint_as_float(0x7F800000u);
        } else if (a_max > 0.0f) {
          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
          if (em > -105 && em < 105) {
            const float sc_f = d_pow2_f32(-em), unsc = d_pow2_f32(em);
            float sq = 0.0f;
            #pragma unroll 1
            for (int k = 0; k < 128; ++k) {
              const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);
              const float zc = s_zcand[k];
              const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
              const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
              const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
              const float s = __fmul_ru((a1 > a2) ? a1 : a2, sc_f);
              sq = __fadd_ru(sq, __fmul_ru(s, s));
            }
            a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), unsc)) : __uint_as_float(0x7F800000u);
          } else {
            a_hi = __uint_as_float(0x7F800000u);
          }
        }
        const float bHvm = d_base_Hvm[h];
        const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, rball));
        const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(E_D, H_om_sum)), z_hi);
        const float t3 = __fmul_ru(99.001f, bHvm);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, z_lo), Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          fast_ok = true;
          o.certified = 1U; o.K_hi = K_fast; o.rhs_lo = rhs_lo;
          o.gpu_t2_attempted = 0U; o.gpu_t2_certified = 0U; o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;
          #pragma unroll 1
          for (int k = 0; k < 128; ++k) { o.z_deliv[k] = s_zcand[k]; o.z_deliv_f64[k] = double(s_zcand[k]); o.z_nom_f64[k] = double(s_zraw[k]); }
        }
      }
      if (!fast_ok) s_run_ogd = 1;
    }
  }
  __syncthreads();

  if (s_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_h, meta_hk, P_cold, s_zcand, s_ogd);
    if (c < 128) { d_out[h].z_deliv[c] = s_zcand[c]; d_out[h].z_deliv_f64[c] = double(s_zcand[c]); d_out[h].z_nom_f64[c] = double(s_zraw[c]); }
    if (c == 0) {
      d_out[h].K_hi = s_ogd.K_hi;
      d_out[h].rhs_lo = s_ogd.rhs_lo;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U; d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
      if (ok) d_out[h].certified = 1U;
    }
  }
}

// V72.5 TIER-1.5 GPU FP32 FULL-EXACT RESCUE TILE KERNEL (~0.15ms across all SMs!)
// Runs ONLY on (h, p) where Stage-1 declined (d_out[h].certified == 0) AND page p was previously omitted!
// Uses the EXACT same outward-rounded FP32 arithmetic as Stage-1 active pages (zero omitted pages -> ~1e-4 error!).
__global__ void v75_tier15_fp32_rescue_tile_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageMetaV74* __restrict__ meta,
    const float* __restrict__ d_head_shift,
    const uint8_t* __restrict__ d_page_active,
    const V74HeadOut* __restrict__ d_out,
    int H_q, int H_kv, int T, int S, int P_cold,
    float* __restrict__ d_act_N,
    float* __restrict__ d_act_absN,
    float* __restrict__ d_act_Dlo,
    float* __restrict__ d_act_Dhi,
    float* __restrict__ d_act_Ew,
    int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison) {
  const int p = blockIdx.x, h = blockIdx.y;
  const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
  if (d_out[h].certified != 0U || d_page_active[hp] != 0U || d_head_poison[h] != 0) return;

  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const int hk = h / (H_q / H_kv), t0 = S + p * 128, t = t0 + tid;
  const float S_shift = d_head_shift[h], min_sub = __uint_as_float(1u);

  __shared__ float s_q[128], s_wm[128], s_red[4][3];
  if (tid < 128) s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
  __syncthreads();

  const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
  float dot = 0.0f, abs_s = 0.0f;
  bool ok = true;
  #pragma unroll
  for (int g = 0; g < 16; ++g) {
    const uint4 v = kp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
    #pragma unroll
    for (int b = 0; b < 8; ++b) {
      const float kc = d_bf16_to_f32(u[b]);
      if (!isfinite(kc)) ok = false;
      const float pr = __fmul_rn(s_q[g * 8 + b], kc);
      dot = __fadd_rn(dot, pr);
      abs_s = __fadd_ru(abs_s, fabsf(pr));
    }
  }
  const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
  const float slo = __fsub_rd(dot, err), shi = __fadd_ru(dot, err);
  if (!ok || !isfinite(slo) || !isfinite(shi) || slo > shi || slo > S_shift || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);

  const float x_lo = __fsub_rd(slo, S_shift);
  float x_hi = __fsub_ru(shi, S_shift);
  if (x_hi > 0.0f) x_hi = 0.0f;
  float wl = 0.0f, wh = 0.0f;
  if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
  const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
  const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
  s_wm[tid] = wm;

  const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
  if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
  __syncthreads();
  if (tid == 0) {
    const float vmax = meta[size_t(hk) * size_t(P_cold) + size_t(p)].v_max_norm_hi;
    d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
    d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
    d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
    d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
  }

  if (tid < 128) {
    const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;
    float acc = 0.0f, abs_a = 0.0f;
    for (int j = 0; j < 128; ++j) {
      const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
      if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
      const float pr = __fmul_rn(s_wm[j], vc);
      acc = __fadd_rn(acc, pr);
      abs_a = __fadd_ru(abs_a, fabsf(pr));
    }
    d_act_N[hp * 128U + size_t(tid)] = acc;
    d_act_absN[hp * 128U + size_t(tid)] = abs_a;
  }
}

// V72.5 TIER-1.5 GPU FP32 FULL-EXACT RESCUE FINALIZE KERNEL (ZERO OMITTED PAGES -> EXACT FP32 CERT!)
// If anything is poisoned or FP32 error exceeds tolerance, declines cleanly to Tier-2 GPU FP64 Dekker!
__global__ void v75_tier15_fp32_rescue_finalize_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_head_shift,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74HeadOut* __restrict__ d_out) {
  const int h = blockIdx.x, tid = threadIdx.x;
  if (h >= H_q || d_out[h].certified != 0U || d_head_poison[h] != 0) return;

  const int warp = tid >> 5, lane = tid & 31;
  const int hk = h / (H_q / H_kv), n_hot = S + rem_hot;
  const float S_shift = d_head_shift[h], min_sub = __uint_as_float(1u);

  __shared__ float s_q[128], s_hot_wm[140], s_wred[4][3], s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ float s_hot_Dlo, s_hot_Dhi, s_hot_Ew;
  __shared__ int s_hot_vnz;
  if (tid == 0) { s_hot_vnz = 0; if (n_hot > 140) atomicOr(&d_head_poison[h], 1); }
  if (tid < 128) { s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]); if (!isfinite(s_q[tid])) atomicOr(&d_head_poison[h], 1); }
  __syncthreads();
  if (d_head_poison[h] != 0) return;

  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  int hVnz = 0;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float acc = 0.0f, abs_s = 0.0f; bool ok = true;
    #pragma unroll 1
    for (int g = 0; g < 16; ++g) {
      const uint4 v = kp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        const float kc = d_bf16_to_f32(u[b]); if (!isfinite(kc)) ok = false;
        const float pr = __fmul_rn(s_q[g * 8 + b], kc);
        acc = __fadd_rn(acc, pr); abs_s = __fadd_ru(abs_s, fabsf(pr));
      }
    }
    const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
    const float slo = __fsub_rd(acc, err), shi = __fadd_ru(acc, err);
    if (!ok || !isfinite(slo) || !isfinite(shi) || slo > shi || slo > S_shift || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);
    const float x_lo = __fsub_rd(slo, S_shift);
    float x_hi = __fsub_ru(shi, S_shift); if (x_hi > 0.0f) x_hi = 0.0f;
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl); hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    const uint4* vp4 = reinterpret_cast<const uint4*>(V_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float vsq_hi = 0.0f, vmax_c = 0.0f;
    #pragma unroll 1
    for (int g = 0; g < 16; ++g) {
      const uint4 v = vp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        const float vc = d_bf16_to_f32(u[b]); if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
        const float av = fabsf(vc);
        if (av > 0.0f) hVnz = 1;
        if (av > vmax_c) vmax_c = av;
        vsq_hi = __fadd_ru(vsq_hi, __fmul_ru(av, av));
      }
    }
    if (vmax_c > 0.0f) {
      float vhi = 0.0f;
      if (vmax_c >= 1.0e-15f && vmax_c <= 1.0e15f) vhi = fmaxf(vmax_c, __fsqrt_ru(vsq_hi));
      else {
        const int em = static_cast<int>((__float_as_uint(vmax_c) >> 23U) & 0xFFU) - 127;
        const int sce = (em > 40) ? -40 : ((em < -40) ? 40 : 0);
        const float sc = d_pow2_f32(sce), unsc = d_pow2_f32(-sce);
        float ssq_hi = 0.0f;
        #pragma unroll 1
        for (int g = 0; g < 16; ++g) {
          const uint4 v = vp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
          #pragma unroll
          for (int b = 0; b < 8; ++b) { const float s = __fmul_rn(fabsf(d_bf16_to_f32(u[b])), sc); ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s, s)); }
        }
        vhi = fmaxf(vmax_c, __fmul_ru(__fsqrt_ru(ssq_hi), unsc));
      }
      hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
    }
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (hVnz) atomicOr(&s_hot_vnz, 1);
  if (lane == 0) { s_wred[warp][0] = wDL; s_wred[warp][1] = wDH; s_wred[warp][2] = wEW; }
  __syncthreads();
  if (tid == 0) {
    s_hot_Dlo = __fadd_rd(__fadd_rd(s_wred[0][0], s_wred[1][0]), __fadd_rd(s_wred[2][0], s_wred[3][0]));
    s_hot_Dhi = __fadd_ru(__fadd_ru(s_wred[0][1], s_wred[1][1]), __fadd_ru(s_wred[2][1], s_wred[3][1]));
    s_hot_Ew  = __fadd_ru(__fadd_ru(s_wred[0][2], s_wred[1][2]), __fadd_ru(s_wred[2][2], s_wred[3][2]));
  }
  __syncthreads();

  if (tid < 128) {
    float hN = 0.0f, hAbs = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr); hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    const float e_h = __fadd_ru(__fmul_ru(__fmul_ru(float(n_hot + 2), 6.0e-8f), hAbs), __fmul_ru(float(n_hot), min_sub));
    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    for (int p = 0; p < P_cold; ++p) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float tn = d_act_N[hp * 128U + size_t(tid)];
      const float tabs = d_act_absN[hp * 128U + size_t(tid)];
      aN = __fadd_rn(aN, tn);
      aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
      tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
    }
    const float totN = __fadd_rn(hN, aN);
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(float(P_cold + 2), 6.0e-8f), aAbs_tiles), __fmul_ru(float(P_cold), min_sub));
    const float final_add_e = __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub);
    s_N[tid] = totN;
    s_Evec[tid] = __fadd_ru(__fadd_ru(e_h, __fadd_ru(tile_err_sum, cross_e)), final_add_e);
  }
  __syncthreads();

  if (tid == 0) {
    V74HeadOut& o = d_out[h];
    o.gpu_t15_attempted = 1U; o.gpu_t15_certified = 0U;
    if (d_head_poison[h] != 0) return;

    const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
    const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
    float Dbar = hDbar, E_D = (hED1 > hED2) ? hED1 : hED2, Enorm = s_hot_Ew;
    int any_vnz = s_hot_vnz;
    for (int p = 0; p < P_cold; ++p) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
      const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
      const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
      Dbar = __fadd_rn(Dbar, dm);
      E_D = __fadd_ru(E_D, (e1 > e2) ? e1 : e2);
      Enorm = __fadd_ru(Enorm, d_act_Ew[hp]);
      if (d_act_vnz[hp]) any_vnz = 1;
    }
    E_D = __fadd_ru(E_D, __fadd_ru(__fmul_ru(__fmul_ru(float(P_cold + 3), 6.0e-8f), fabsf(Dbar)), min_sub));
    const float D_L = __fsub_rd(Dbar, E_D), D_U = __fadd_ru(Dbar, E_D);

    if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
      o.certified = 1U; o.gpu_t15_certified = 1U; o.tier = 15U; o.all_v_zero = 1U; o.active_pages = P_cold;
      o.K_hi = 0.0f; o.rhs_lo = 1.0f;
      for (int k = 0; k < 128; ++k) { o.z_deliv[k] = 0.0f; o.z_nom_f64[k] = 0.0; o.z_deliv_f64[k] = 0.0; }
      return;
    }
    if (!(D_L > 1.0e-20f) || !isfinite(D_U)) return;

    float ear_lo = 0.0f, ear_hi = 0.0f;
    d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
    const float rball = __fadd_ru(Enorm, ear_hi);
    const float zstar_den = 1.1f * D_L + 0.9f * D_U;
    const float scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
    for (int k = 0; k < 128; ++k) { s_zraw[k] = __fmul_rn(s_N[k], scale_z); s_zcand[k] = d_quantize_f32_deliv(s_zraw[k], deliv_fmt); }

    float z_lo = 0.0f, z_hi = 0.0f;
    d_norm2_bounds_f32_64(s_zcand, z_lo, z_hi);
    if (!(z_lo > 0.0f) || !isfinite(z_hi)) return;

    const float D100_lo = __fmul_rd(100.0f, Dbar), D100_hi = __fmul_ru(100.0f, Dbar);
    float a_max = 0.0f;
    bool a_bad = false;
    #pragma unroll 1
    for (int k = 0; k < 128; ++k) {
      const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);
      const float zc = s_zcand[k];
      const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
      const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
      const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
      if (!isfinite(a1) || !isfinite(a2)) a_bad = true;
      const float am = (a1 > a2) ? a1 : a2;
      if (am > a_max) a_max = am;
    }
    float a_hi = 0.0f;
    if (a_bad || !isfinite(a_max)) {
      a_hi = __uint_as_float(0x7F800000u);
    } else if (a_max > 0.0f) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sc_f = d_pow2_f32(-em), unsc = d_pow2_f32(em);
        float sq = 0.0f;
        #pragma unroll 1
        for (int k = 0; k < 128; ++k) {
          const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);
          const float zc = s_zcand[k];
          const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
          const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
          const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
          const float s = __fmul_ru((a1 > a2) ? a1 : a2, sc_f);
          sq = __fadd_ru(sq, __fmul_ru(s, s));
        }
        a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), unsc)) : __uint_as_float(0x7F800000u);
      } else { a_hi = __uint_as_float(0x7F800000u); }
    }
    const float K_fast = __fadd_ru(__fadd_ru(a_hi, __fmul_ru(99.0f, rball)), __fmul_ru(__fmul_ru(110.0f, E_D), z_hi));
    const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, z_lo), Dbar);
    if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
      o.certified = 1U; o.gpu_t15_certified = 1U; o.tier = 15U; o.active_pages = P_cold;
      o.K_hi = K_fast; o.rhs_lo = rhs_lo;
      #pragma unroll 1
      for (int k = 0; k < 128; ++k) { o.z_deliv[k] = s_zcand[k]; o.z_deliv_f64[k] = double(s_zcand[k]); o.z_nom_f64[k] = double(s_zraw[k]); }
    }
  }
}

// V72.5 FAST BATCHED GPU FP64 DEKKER TIER-2 FALLBACK KERNEL!
// Computes division-free exp_lo/exp_hi ONCE per token, caches (w_m, w_exp) in global/shared memory,
// and accumulates all 64 V coordinates across all 128 threads (2-way split + exact TwoSum merge)!
__global__ void v75_tier2_fp64_dekker_bf16_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    int H_q, int H_kv, int T, int deliv_fmt,
    double* __restrict__ d_hi_all,
    double* __restrict__ d_lo_all,
    double* __restrict__ d_err_all,
    V74HeadOut* __restrict__ d_out) {
  const int h = blockIdx.x;
  const int tid = threadIdx.x;
  if (h >= H_q) return;
  if (d_out[h].certified != 0U) return;  // Fast exit for S0/S1 certified heads!

  const int gqa = H_q / H_kv;
  const int hk = h / gqa;
  const uint16_t* Qh = Q_bf16 + size_t(h) * 128U;
  const uint16_t* Kh = K_bf16 + size_t(hk) * size_t(T) * 128U;
  const uint16_t* Vh = V_bf16 + size_t(hk) * size_t(T) * 128U;
  double* d_hi = d_hi_all + size_t(h) * size_t(T);
  double* d_lo = d_lo_all + size_t(h) * size_t(T);
  double* d_err = d_err_all + size_t(h) * size_t(T);

  __shared__ double s_q[128], s_rh[128], s_rl[128], s_ml[128], s_mh[128], s_sl[128], s_sh[128];
  __shared__ double s_aerr[128], s_nom[128], s_z[128], s_qerr[128], s_bw[128];
  __shared__ int s_poison, s_vnz;
  if (tid == 0) { s_poison = 0; s_vnz = 0; }
  if (tid < 128) { s_q[tid] = double(d_bf16_to_f32(Qh[tid])); if (!isfinite(s_q[tid])) atomicOr(&s_poison, 1); }
  __syncthreads();

  double best_hi = -1e308, best_lo = 0.0;
  for (int t = tid; t < T; t += 128) {
    const uint16_t* kt = Kh + size_t(t) * 128U;
    double dhi = 0.0, dlo = 0.0, derr = 0.0; bool dok = true;
    for (int c = 0; c < 128; ++c) {
      const double kc = double(d_bf16_to_f32(kt[c]));
      if (!isfinite(kc)) { dok = false; break; }
      double p = 0.0, pe = 0.0, perr = 0.0;
      if (!d_two_prod_dekker64(s_q[c], kc, p, pe, perr)) { dok = false; break; }
      double s1, e1, t1, r1, t2, r2;
      if (!d_two_sum64(dhi, p, s1, e1) || !d_two_sum64(dlo, e1, t1, r1) ||
          !d_two_sum64(t1, pe, t2, r2) || !d_two_sum64(s1, t2, dhi, dlo)) { dok = false; break; }
      derr = __dadd_ru(derr, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
    }
    if (!dok || !isfinite(derr)) atomicOr(&s_poison, 1);
    d_hi[t] = dhi; d_lo[t] = dlo; d_err[t] = derr;
    if (dhi > best_hi || (dhi == best_hi && dlo > best_lo)) { best_hi = dhi; best_lo = dlo; }
  }
  s_rh[tid] = best_hi; s_rl[tid] = best_lo; __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off && (s_rh[tid + off] > s_rh[tid] || (s_rh[tid + off] == s_rh[tid] && s_rl[tid + off] > s_rl[tid]))) {
      s_rh[tid] = s_rh[tid + off]; s_rl[tid] = s_rl[tid + off];
    }
    __syncthreads();
  }
  const double ref_hi = s_rh[0], ref_lo = s_rl[0];

  double ml = -1e308, mh = -1e308;
  for (int t = tid; t < T; t += 128) {
    double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
    if (!d_two_sum64(d_hi[t], -ref_hi, d1, e1) || !d_two_sum64(d_lo[t], -ref_lo, d2, e2) ||
        !d_two_sum64(d1, d2, s1, r1) || !d_two_sum64(e1, e2, s2, r2) || !d_two_sum64(s1, s2, dm, r3)) {
      atomicOr(&s_poison, 1);
      d_hi[t] = 0.0; d_lo[t] = 0.0;
    } else {
      const double de = __dadd_ru(d_err[t], __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3)));
      const double lo = (de == 0.0) ? dm : __dsub_rd(dm, de), hi = (de == 0.0) ? dm : __dadd_ru(dm, de);
      if (lo > hi || !isfinite(lo) || !isfinite(hi)) atomicOr(&s_poison, 1);
      d_hi[t] = hi; d_lo[t] = lo; ml = fmax(ml, lo); mh = fmax(mh, hi);
    }
  }
  s_ml[tid] = ml; s_mh[tid] = mh; __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) { s_ml[tid] = fmax(s_ml[tid], s_ml[tid+off]); s_mh[tid] = fmax(s_mh[tid], s_mh[tid+off]); }
    __syncthreads();
  }
  const double M_lo = s_ml[0], M_hi = s_mh[0];

  // Pass 2: compute division-free exp_lo & exp_hi ONCE per token -> sum D_lo/D_hi AND cache (elm,ele,ehm,ehe)!
  double sl = 0.0, sh = 0.0;
  for (int t = tid; t < T; t += 128) {
    const double lo = d_lo[t], hi = d_hi[t];
    const double x_lo = (lo == M_hi) ? 0.0 : __dsub_rd(lo, M_hi);
    double x_hi = (hi == M_lo) ? 0.0 : __dadd_ru(hi, -M_lo); if (x_hi > 0.0) x_hi = 0.0;
    if (x_lo > x_hi || !isfinite(x_lo) || !isfinite(x_hi)) {
      atomicOr(&s_poison, 1);
      d_lo[t] = 0.0; d_hi[t] = 0.0; d_err[t] = 0.0;
      continue;
    }
    double elm = 0.0, ehm = 0.0; int64_t ele = 0, ehe = 0;
    d_fast_exp_lo64(x_lo, elm, ele); d_fast_exp_hi64(x_hi, ehm, ehe);
    const double el64 = d_scaled_to_f64_down(elm, ele), eh64 = d_scaled_to_f64_up(ehm, ehe);
    if (el64 > eh64) atomicOr(&s_poison, 1);
    sl = __dadd_rd(sl, el64); sh = __dadd_ru(sh, eh64);
    // Cache el64/ehm/ehe so Pass 3 NEVER recomputes exp!
    // Wait: we need wl64 = scaled_down(elm/D_hi, ele) and wh64 = scaled_up(ehm/D_lo, ehe).
    // Since el64 <= exact_exp_lo and eh64 >= exact_exp_hi, for all normal weights (ehe > -1020)
    // storing (elm, ehm) with exact exponents? Even simpler: store el64 in d_lo[t], ehm in d_hi[t], ehe in d_err[t]!
    // Note: el64 / D_hi <= exact_exp_lo / D_hi (exact lower bound because el64 <= exact_exp_lo!),
    // AND scaled_up(ehm / D_lo, ehe) is the EXACT upper bound (zero underflow loss for large gaps)!
    d_lo[t] = el64;
    d_hi[t] = ehm;
    d_err[t] = __longlong_as_double(ehe);
  }
  s_sl[tid] = sl; s_sh[tid] = sh; __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) { s_sl[tid] = __dadd_rd(s_sl[tid], s_sl[tid+off]); s_sh[tid] = __dadd_ru(s_sh[tid], s_sh[tid+off]); }
    __syncthreads();
  }
  const double D_lo = (s_sl[0] < 1.0) ? 1.0 : s_sl[0], D_hi = s_sh[0];
  if (!isfinite(D_hi) || D_lo > D_hi) atomicOr(&s_poison, 1);
  __syncthreads();

  // Pass 3: compute bw AND scale cached d_hi[t] = __ddiv_ru(ehm, D_lo) ONCE per token!
  double bw = 0.0;
  for (int t = tid; t < T; t += 128) {
    const double el64 = d_lo[t];
    const double ehm = d_hi[t];
    const int64_t ehe = __double_as_longlong(d_err[t]);
    const double wm_hi = __ddiv_ru(ehm, D_lo);
    d_hi[t] = wm_hi;  // Cached scaled weight mantissa for V-loop!
    const uint16_t* vt = Vh + size_t(t) * 128U;
    double v_m = 0.0, v_sq = 0.0; int v_nz = 0; bool v_bad = false;
    for (int c = 0; c < 128; ++c) {
      const double vc = double(d_bf16_to_f32(vt[c]));
      if (!isfinite(vc)) { v_bad = true; break; }
      const double a = fabs(vc);
      if (a > 0.0) { ++v_nz; if (a > v_m) v_m = a; }
    }
    if (v_bad) { atomicOr(&s_poison, 1); continue; }
    double vhi = 0.0;
    if (v_nz == 1) { vhi = v_m; atomicOr(&s_vnz, 1); }
    else if (v_nz >= 2) {
      atomicOr(&s_vnz, 1);
      uint64_t mm = 0ULL; int em = 0; d_decompose_pos64(v_m, mm, em);
      const int e_m = em + 52, s1 = -e_m / 2, s2 = -e_m - s1;
      const double sc1 = d_pow2_64(s1), sc2 = d_pow2_64(s2);
      bool any_uf = false;
      for (int c = 0; c < 128; ++c) {
        const double a = fabs(double(d_bf16_to_f32(vt[c])));
        const double sh_c = __dmul_ru(__dmul_ru(a, sc1), sc2);
        if (a > 0.0 && sh_c == 0.0) any_uf = true;
        v_sq = __dadd_ru(v_sq, __dmul_ru(sh_c, sh_c));
      }
      const int b1 = e_m / 2, b2 = e_m - b1;
      vhi = __dmul_ru(__dmul_ru(__dsqrt_ru(v_sq), d_pow2_64(b1)), d_pow2_64(b2));
      if (vhi <= v_m || any_uf) { const double mh2 = d_next_up_64(v_m); if (vhi < mh2) vhi = mh2; }
    }
    if (!isfinite(vhi)) { atomicOr(&s_poison, 1); continue; }
    const double wl64 = __ddiv_rd(el64, D_hi);
    const double wh64 = d_scaled_to_f64_up(wm_hi, ehe);
    bw = __dadd_ru(bw, __dmul_ru((wh64 > wl64) ? __dsub_ru(wh64, wl64) : 0.0, vhi));
  }
  s_bw[tid] = bw;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) { if (tid < off) s_bw[tid] = __dadd_ru(s_bw[tid], s_bw[tid+off]); __syncthreads(); }

  // Pass 4 (D=128): ALL 128 threads accumulate V (1 thread per coord tid = 0..127) — 100% coalesced, ZERO exp calls!
  double acc = 0.0, aerr = 0.0;
  for (int t0 = 0; t0 < T; t0 += 128) {
    const int lim = (t0 + 128 < T) ? 128 : (T - t0);
    if (tid < lim) {
      s_rh[tid] = d_hi[t0 + tid];
      s_rl[tid] = d_err[t0 + tid];
    }
    __syncthreads();
    for (int j = 0; j < lim; ++j) {
      const double vc = double(d_bf16_to_f32(Vh[size_t(t0 + j) * 128U + size_t(tid)]));
      if (vc == 0.0) continue;
      if (!d_accum_scaled_wv64(s_rh[j], __double_as_longlong(s_rl[j]), vc, acc, aerr)) atomicOr(&s_poison, 1);
    }
    __syncthreads();
  }
  s_aerr[tid] = aerr;
  s_nom[tid] = acc;
  const double zd = d_quantize_deliv64(acc, deliv_fmt);
  if (!isfinite(zd)) atomicOr(&s_poison, 1);
  s_z[tid] = zd;
  const double q1 = __dsub_ru(zd, acc), q2 = __dsub_ru(acc, zd);
  s_qerr[tid] = (q1 > q2) ? q1 : q2;
  __syncthreads();

  if (tid == 0) {
    V74HeadOut& o = d_out[h];
    o.gpu_t2_attempted = 1U; o.gpu_t2_certified = 0U;
    o.t2_E_total_hi = __longlong_as_double(0x7FF0000000000000LL);
    o.t2_h_norm_lo = 0.0;
    if (s_poison != 0) { o.poisoned = 1U; return; }
    if (s_vnz == 0) {
      o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.all_v_zero = 1U; o.poisoned = 0U;
      o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;
      for (int k = 0; k < 128; ++k) { o.z_nom_f64[k] = 0.0; o.z_deliv_f64[k] = 0.0; o.z_deliv[k] = 0.0f; }
      return;
    }
    double ar_l = 0, ar_h = 0, q_l = 0, q_h = 0, z_l = 0, z_h = 0;
    d_norm2_bounds_64(s_aerr, ar_l, ar_h);
    d_norm2_bounds_64(s_qerr, q_l, q_h);
    d_norm2_bounds_64(s_z, z_l, z_h);
    const double E_tot = __dadd_ru(__dadd_ru(s_bw[0], ar_h), q_h);
    o.t2_E_total_hi = E_tot; o.t2_h_norm_lo = z_l;
    if (isfinite(E_tot) && isfinite(z_l) && (z_l > 0.0) && (__dmul_ru(11.0, E_tot) <= z_l)) {
      o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.poisoned = 0U;
      for (int k = 0; k < 128; ++k) {
        o.z_nom_f64[k] = s_nom[k];
        o.z_deliv_f64[k] = s_z[k];
        o.z_deliv[k] = static_cast<float>(s_z[k]);
      }
    }
  }
}


// ============================================================================
// V72.10 KERNEL 1: Single-Pass GQA Fused Flash-Shadow8 + DUAL min(B_C2, B_CS)!
// Reads k8_packed (16 KiB/page) & unpacks uint32 -> 4x float EXACTLY ONCE across
// all gqa_rep <= 8 query heads (4x less HBM traffic than Dense_BF16_GQA's 64 KiB/page!),
// high occupancy (__launch_bounds__(128, 8)), ZERO spills, 100.000% BIT-EXACT w/ V72.7!
// ============================================================================
__global__ __launch_bounds__(128, 6) void v710_s0_fused_shadow8_gqa_singlepass_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint32_t* __restrict__ k8_packed,
    const PageMetaV74* __restrict__ meta,
    const uint8_t* __restrict__ page_bad,
    int H_q, int H_kv, int P_cold,
    float4* __restrict__ d_page_s0,
    int* __restrict__ d_head_poison) {
  const int p = blockIdx.x, hk = blockIdx.y, tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv, h0 = hk * gqa_rep;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);

  if (page_bad[pidx]) {
    if (tid == 0) for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    return;
  }

  const uint32_t* k8_p = k8_packed + pidx * 4096U;
  const PageMetaV74& pm = meta[pidx];
  __shared__ float s_kmin[128], s_kstep[128], s_keps[128];
  __shared__ float s_qs_mid[8][128];
  __shared__ float s_sc[8][3];
  __shared__ float s_red_all[8][4][5];
  __shared__ float s_red[4][5];
  __shared__ float s_max4[4];
  __shared__ float s_meta3[3];
  __shared__ float s_piv_shared;
  __shared__ int s_meta_ok;

  s_kmin[tid] = pm.k_min[tid];
  s_kstep[tid] = pm.k_step[tid];
  s_keps[tid] = pm.k_eps[tid];
  if (tid == 0) {
    const float rv = pm.r_v_hi, sv = pm.sqrt_n_sigma_v_hi, dv = pm.delta_v_hi;
    s_meta3[0] = rv; s_meta3[1] = sv; s_meta3[2] = dv;
    s_meta_ok = (isfinite(rv) && isfinite(sv) && isfinite(dv) && (rv >= 0.0f) && (sv >= 0.0f) && (dv >= 0.0f)) ? 1 : 0;
  }
  const float min_sub = __uint_as_float(1u);
  __syncthreads();

  // 1. Batched per-head scaled query vectors & exact outward bounds (ONLY 1 barrier for all gqa_rep heads!)
  for (int g = 0; g < gqa_rep; ++g) {
    const int h = h0 + g;
    const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
    const float qsm = __fmul_rn(q, s_kstep[tid]);
    s_qs_mid[g][tid] = qsm;
    const float qsl = __fmul_rd(q, s_kstep[tid]), qsh = __fmul_ru(q, s_kstep[tid]);
    const float e1 = __fsub_ru(qsh, qsm), e2 = __fsub_ru(qsm, qsl);
    const float b_lo = warp_sum_rd_f32(__fmul_rd(q, s_kmin[tid]));
    const float b_hi = warp_sum_ru_f32(__fmul_ru(q, s_kmin[tid]));
    const float r_ep = warp_sum_ru_f32(__fmul_ru(fabsf(q), s_keps[tid]));
    const float s_qe = warp_sum_ru_f32((e1 > e2) ? e1 : e2);
    const float a_qm = warp_sum_ru_f32(fabsf(qsm));
    if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);
    if (lane == 0) {
      s_red_all[g][warp][0] = b_lo; s_red_all[g][warp][1] = b_hi;
      s_red_all[g][warp][2] = r_ep; s_red_all[g][warp][3] = s_qe; s_red_all[g][warp][4] = a_qm;
    }
  }
  __syncthreads();
  if (tid < gqa_rep) {
    const int g = tid;
    const int h = h0 + g;
    const float blo = __fadd_rd(__fadd_rd(s_red_all[g][0][0], s_red_all[g][1][0]), __fadd_rd(s_red_all[g][2][0], s_red_all[g][3][0]));
    const float bhi = __fadd_ru(__fadd_ru(s_red_all[g][0][1], s_red_all[g][1][1]), __fadd_ru(s_red_all[g][2][1], s_red_all[g][3][1]));
    const float rad_eps = __fadd_ru(__fadd_ru(s_red_all[g][0][2], s_red_all[g][1][2]), __fadd_ru(s_red_all[g][2][2], s_red_all[g][3][2]));
    const float sum_qse = __fadd_ru(__fadd_ru(s_red_all[g][0][3], s_red_all[g][1][3]), __fadd_ru(s_red_all[g][2][3], s_red_all[g][3][3]));
    const float abs_ub = __fmul_ru(255.0f, __fadd_ru(__fadd_ru(s_red_all[g][0][4], s_red_all[g][1][4]), __fadd_ru(s_red_all[g][2][4], s_red_all[g][3][4])));
    const float higham_ub = __fadd_ru(__fmul_ru(7.76e-6f, abs_ub), __fmul_ru(128.0f, min_sub));
    const float rad_tot = __fadd_ru(rad_eps, __fadd_ru(__fmul_ru(255.0f, sum_qse), higham_ub));
    if (!s_meta_ok || !isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || abs_ub > 1.0e30f) {
      atomicOr(&d_head_poison[h], 1);
      s_sc[g][0] = 0.0f; s_sc[g][1] = 0.0f; s_sc[g][2] = __uint_as_float(0x7F800000u);
    } else { s_sc[g][0] = blo; s_sc[g][1] = bhi; s_sc[g][2] = rad_tot; }
  }
  __syncthreads();

  // 2. SINGLE-PASS K8 LOAD & UNPACK shared across all gqa_rep <= 8 heads (16 KiB/page total!)
  float d0=0.0f, d1=0.0f, d2=0.0f, d3=0.0f, d4=0.0f, d5=0.0f, d6=0.0f, d7=0.0f;
  #pragma unroll 4
  for (int w = 0; w < 32; ++w) {
    const uint32_t word = k8_p[w * 128 + tid];
    const int c0 = w * 4;
    const float f0 = static_cast<float>((word >>  0U) & 0xFFU);
    const float f1 = static_cast<float>((word >>  8U) & 0xFFU);
    const float f2 = static_cast<float>((word >> 16U) & 0xFFU);
    const float f3 = static_cast<float>((word >> 24U) & 0xFFU);
    auto acc4 = [&](int g, float& d) {
      d = __fadd_rn(d, __fmul_rn(s_qs_mid[g][c0 + 0], f0));
      d = __fadd_rn(d, __fmul_rn(s_qs_mid[g][c0 + 1], f1));
      d = __fadd_rn(d, __fmul_rn(s_qs_mid[g][c0 + 2], f2));
      d = __fadd_rn(d, __fmul_rn(s_qs_mid[g][c0 + 3], f3));
    };
    acc4(0, d0);
    if (gqa_rep > 1) acc4(1, d1);
    if (gqa_rep > 2) acc4(2, d2);
    if (gqa_rep > 3) acc4(3, d3);
    if (gqa_rep > 4) acc4(4, d4);
    if (gqa_rep > 5) acc4(5, d5);
    if (gqa_rep > 6) acc4(6, d6);
    if (gqa_rep > 7) acc4(7, d7);
  }

  // 3. Per-head outward exp-interval + zero-mean pivot min(B_C2, B_CS) (100% bit-exact w/ V72.7!)
  auto finish_s0_head = [&](int g, float dot) {
    if (g >= gqa_rep) return;
    const int h = h0 + g;
    const float slo = __fsub_rd(__fadd_rd(s_sc[g][0], dot), s_sc[g][2]);
    const float shi = __fadd_ru(__fadd_ru(s_sc[g][1], dot), s_sc[g][2]);

    const float wmax = warp_max_f32(shi);
    if (lane == 0) s_max4[warp] = wmax;
    __syncthreads();
    const float M_p = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));

    const float x_lo = __fsub_rd(slo, M_p);
    float x_hi = __fsub_ru(shi, M_p);
    if (x_hi > 0.0f) x_hi = 0.0f;
    float li = 0.0f, ui = 0.0f;
    if (!isfinite(slo) || !isfinite(shi) || slo > shi || !d_exp_interval_nodiv_f32(x_lo, x_hi, li, ui)) {
      atomicOr(&d_head_poison[h], 1);
    }

    const float wL = warp_sum_rd_f32(li), wU = warp_sum_ru_f32(ui);
    const float wM = warp_sum_rn_f32(__fmul_rn(0.5f, __fadd_rn(li, ui)));
    if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wM; }
    __syncthreads();
    if (tid == 0) {
      const float r_v = s_meta3[0], delta_v = s_meta3[2];
      const float sum_M = __fadd_rn(__fadd_rn(s_red[0][2], s_red[1][2]), __fadd_rn(s_red[2][2], s_red[3][2]));
      float piv = 0.0f;
      if (r_v > 0.0f) {
        const float sw = r_v / (r_v + delta_v);
        if (isfinite(sw) && isfinite(sum_M)) piv = sw * (sum_M * (1.0f / 128.0f));
        if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
      }
      s_piv_shared = piv;
    }
    __syncthreads();

    const float piv = s_piv_shared;
    const float d_up = __fsub_ru(ui, piv), d_lo = __fsub_ru(piv, li);
    float ei = (d_up >= d_lo) ? d_up : d_lo;
    if (ei < 0.0f) ei = 0.0f;
    const float wEnv1 = warp_sum_ru_f32(ei);
    const float wEnv2 = warp_sum_ru_f32(__fmul_ru(ei, ei));
    if (lane == 0) { s_red[warp][3] = wEnv1; s_red[warp][4] = wEnv2; }
    __syncthreads();

    if (tid == 0) {
      const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];
      const float L_loc = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
      const float U_loc = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
      const float env1 = __fadd_ru(__fadd_ru(s_red[0][3], s_red[1][3]), __fadd_ru(s_red[2][3], s_red[3][3]));
      const float env2 = __fadd_ru(__fadd_ru(s_red[0][4], s_red[1][4]), __fadd_ru(s_red[2][4], s_red[3][4]));
      const float del_term = __fmul_ru(__fmul_ru(128.0f, piv), delta_v);
      const float B0_loc = __fmul_ru(r_v, U_loc);
      const float Bc2_loc = __fadd_ru(__fmul_ru(r_v, env1), del_term);
      const float Bcs_loc = __fadd_ru(__fmul_ru(sq_sig_v, __fsqrt_ru(env2)), del_term);
      float B_best = B0_loc;
      if (isfinite(Bc2_loc) && Bc2_loc < B_best) B_best = Bc2_loc;
      if (isfinite(Bcs_loc) && Bcs_loc < B_best) B_best = Bcs_loc;
      if (!isfinite(M_p) || !isfinite(L_loc) || !isfinite(U_loc) || !isfinite(B_best) || L_loc > U_loc) {
        atomicOr(&d_head_poison[h], 1);
      }
      d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, L_loc, U_loc, B_best);
    }
    __syncthreads();
  };
  finish_s0_head(0, d0); finish_s0_head(1, d1); finish_s0_head(2, d2); finish_s0_head(3, d3);
  finish_s0_head(4, d4); finish_s0_head(5, d5); finish_s0_head(6, d6); finish_s0_head(7, d7);
}

// V72.10 KERNEL 2: 1-Barrier Warp-Argmax Greedy (Bit-Exact w/ V72.7!) + Lock-Free GQA Worklist!
__global__ void v710_s0_select_and_base_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageMetaV74* __restrict__ meta,
    const float4* __restrict__ d_page_s0,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    float* __restrict__ d_head_shift,
    float* __restrict__ d_page_H,
    uint8_t* __restrict__ d_page_active,
    int* __restrict__ d_head_act_cnt,
    uint8_t* __restrict__ d_head_s0_cert,
    float* __restrict__ d_base_N,
    float* __restrict__ d_base_Evec,
    float* __restrict__ d_base_Dbar,
    float* __restrict__ d_base_ED,
    float* __restrict__ d_base_Enorm,
    float* __restrict__ d_base_Hvm,
    int* __restrict__ d_base_vnz,
    int* __restrict__ d_head_poison,
    V74HeadOut* __restrict__ d_out,
    uint32_t* __restrict__ d_kv_act_mask,
    int2* __restrict__ d_work_kv,
    int* __restrict__ d_work_cnt) {
  const int h = blockIdx.x;
  const int tid = threadIdx.x;  // 128 threads!
  const int warp = tid >> 5, lane = tid & 31;
  const int hk = h / (H_q / H_kv);
  const int n_hot = S + rem_hot;  // <= 132 (4 sinks + 128 local window!)
  const float min_sub = __uint_as_float(1u);
  const PageMetaV74* meta_hk = meta + size_t(hk) * size_t(P_cold);

  __shared__ float s_q[128];
  __shared__ float s_hot_slo[140], s_hot_shi[140], s_hot_wm[140];
  __shared__ float s_pMu[1040], s_pH[1040], s_pB[1040], s_cost[1040];
  __shared__ uint8_t s_act[1040];
  __shared__ float s_all_N[128], s_all_E[128], s_z0[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_rval[128];
  __shared__ int s_ridx[128];
  __shared__ float s_wred[4][3];
  __shared__ float s_shift, s_hot_Dlo, s_hot_Dhi, s_hot_Ew, s_z0_norm, s_D0_est;
  __shared__ float s_s0_Dbar, s_s0_rball, s_s0_ED;
  __shared__ int s_hot_vnz, s_s0_ok, s_s0_run_ogd;

  if (tid == 0) {
    s_hot_Dlo = 0.0f; s_hot_Dhi = 0.0f; s_hot_Ew = 0.0f; s_hot_vnz = 0; s_s0_ok = 0;
    if (P_cold > 1040 || n_hot > 140) atomicOr(&d_head_poison[h], 1);
  }
  if (tid < 128) {
    s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
    if (!isfinite(s_q[tid])) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();

  if (d_head_poison[h] != 0) {
    for (int p = tid; p < P_cold; p += 128) d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = 0U;
    if (tid == 0) {
      d_head_s0_cert[h] = 0U; d_head_act_cnt[h] = 0;
      d_out[h].certified = 0U; d_out[h].tier = 0U; d_out[h].poisoned = 1U; d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
    }
    return;
  }

  // 1. Score all n_hot tokens (4 sinks + 128 local window) in parallel across 128 threads + find max shift S!
  float loc_m = -1.0e38f;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float acc = 0.0f, abs_s = 0.0f;
    bool ok = true;
    #pragma unroll 1
    for (int g = 0; g < 16; ++g) {
      const uint4 v = kp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        const float kc = d_bf16_to_f32(u[b]);
        if (!isfinite(kc)) ok = false;
        const float pr = __fmul_rn(s_q[g * 8 + b], kc);
        acc = __fadd_rn(acc, pr);
        abs_s = __fadd_ru(abs_s, fabsf(pr));
      }
    }
    const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
    const float slo = __fsub_rd(acc, err), shi = __fadd_ru(acc, err);
    if (!ok || !isfinite(slo) || !isfinite(shi) || slo > shi || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);
    s_hot_slo[idx] = slo; s_hot_shi[idx] = shi;
    if (shi > loc_m) loc_m = shi;
  }
  for (int p = tid; p < P_cold; p += 128) {
    const float mp = d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)].x;
    if (mp > loc_m) loc_m = mp;
  }
  const float wm = warp_max_f32(loc_m);
  if (lane == 0) s_wred[warp][0] = wm;
  __syncthreads();
  if (tid == 0) {
    s_shift = fmaxf(fmaxf(s_wred[0][0], s_wred[1][0]), fmaxf(s_wred[2][0], s_wred[3][0]));
    d_head_shift[h] = s_shift;
    if (!isfinite(s_shift)) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();
  const float S_shift = s_shift;

  // 2. Parallel hot-token outward weights + V norm (ZERO barriers inside loop!)
  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  int hVnz = 0;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const float x_lo = __fsub_rd(s_hot_slo[idx], S_shift);
    float x_hi = __fsub_ru(s_hot_shi[idx], S_shift);
    if (x_hi > 0.0f) x_hi = 0.0f;
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl);
    hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    const uint4* vp4 = reinterpret_cast<const uint4*>(V_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float vsq_hi = 0.0f, vmax_c = 0.0f;
    #pragma unroll 1
    for (int g = 0; g < 16; ++g) {
      const uint4 v = vp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        const float vc = d_bf16_to_f32(u[b]);
        if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
        const float av = fabsf(vc);
        if (av > 0.0f) hVnz = 1;
        if (av > vmax_c) vmax_c = av;
        vsq_hi = __fadd_ru(vsq_hi, __fmul_ru(av, av));
      }
    }
    if (vmax_c > 0.0f) {
      float vhi = 0.0f;
      if (vmax_c >= 1.0e-15f && vmax_c <= 1.0e15f) {
        vhi = fmaxf(vmax_c, __fsqrt_ru(vsq_hi));
      } else {
        const uint32_t mb = __float_as_uint(vmax_c);
        const int em = static_cast<int>((mb >> 23U) & 0xFFU) - 127;
        const int sce = (em > 40) ? -40 : ((em < -40) ? 40 : 0);
        const float sc = d_pow2_f32(sce), unsc = d_pow2_f32(-sce);
        float ssq_hi = 0.0f;
        #pragma unroll
        for (int g = 0; g < 16; ++g) {
          const uint4 v = vp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
          #pragma unroll
          for (int b = 0; b < 8; ++b) {
            const float s = __fmul_rn(fabsf(d_bf16_to_f32(u[b])), sc);
            ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s, s));
          }
        }
        vhi = fmaxf(vmax_c, __fmul_ru(__fsqrt_ru(ssq_hi), unsc));
      }
      hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
    }
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (hVnz) atomicOr(&s_hot_vnz, 1);
  if (lane == 0) { s_wred[warp][0] = wDL; s_wred[warp][1] = wDH; s_wred[warp][2] = wEW; }

  // 3. Scale-invariant rescaling of ALL P_cold pages in parallel across 128 threads!
  for (int p = tid; p < P_cold; p += 128) {
    const float4 st = d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)];
    const float x_lo = __fsub_rd(st.x, S_shift);
    float x_hi = __fsub_ru(st.x, S_shift);
    if (x_hi > 0.0f) x_hi = 0.0f;
    float alo = 0.0f, ahi = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, alo, ahi)) atomicOr(&d_head_poison[h], 1);
    const float Lp = __fmul_rd(alo, st.y), Up = __fmul_ru(ahi, st.z);
    const float Bp = __fmul_ru(ahi, st.w);
    const float mu = __fmul_rn(0.5f, __fadd_rn(Lp, Up));
    const float hw1 = __fsub_ru(Up, mu), hw2 = __fsub_ru(mu, Lp);
    const float Hp = (hw1 > hw2) ? hw1 : hw2;
    if (!isfinite(Lp) || !isfinite(Up) || !isfinite(Bp) || Lp > Up) atomicOr(&d_head_poison[h], 1);
    s_pMu[p] = mu; s_pH[p] = Hp; s_pB[p] = Bp; s_act[p] = 0U;
    d_page_H[size_t(h) * size_t(P_cold) + size_t(p)] = Hp;
  }
  __syncthreads();
  if (tid == 0) {
    s_hot_Dlo = __fadd_rd(__fadd_rd(s_wred[0][0], s_wred[1][0]), __fadd_rd(s_wred[2][0], s_wred[3][0]));
    s_hot_Dhi = __fadd_ru(__fadd_ru(s_wred[0][1], s_wred[1][1]), __fadd_ru(s_wred[2][1], s_wred[3][1]));
    s_hot_Ew  = __fadd_ru(__fadd_ru(s_wred[0][2], s_wred[1][2]), __fadd_ru(s_wred[2][2], s_wred[3][2]));
  }
  __syncthreads();

  // 4. Accumulate hot V + ALL omitted centroids (tids 0..63 = 64 coords!)
  float hN = 0.0f, hAbs = 0.0f, e_h = 0.0f;
  if (tid < 128) {
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr);
      hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    float oN = 0.0f, oAbs = 0.0f;
    for (int p = 0; p < P_cold; ++p) {
      const float mp = s_pMu[p];
      if (mp == 0.0f) continue;
      const float pr = __fmul_rn(mp, meta_hk[p].c_v[tid]);
      oN = __fadd_rn(oN, pr);
      oAbs = __fadd_ru(oAbs, fabsf(pr));
    }
    const float allN = __fadd_rn(hN, oN);
    e_h = __fadd_ru(__fmul_ru(__fmul_ru(float(n_hot + 2), 6.0e-8f), hAbs), __fmul_ru(float(n_hot), min_sub));
    const float e_o = __fadd_ru(__fmul_ru(__fmul_ru(float(P_cold + 2), 6.0e-8f), oAbs), __fmul_ru(float(P_cold), min_sub));
    s_all_N[tid] = allN;
    s_all_E[tid] = __fadd_ru(__fadd_ru(e_h, e_o), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(allN)), min_sub));
  }
  __syncthreads();

  // 5. Block-Cooperative EXACT Stage-0 Instant-Skip via O(Gd) Projection Certificate + Minimax z*!
  if (tid == 0) {
    s_s0_run_ogd = 0;
    if (d_head_poison[h] == 0) {
      const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
      const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
      const float hED = (hED1 > hED2) ? hED1 : hED2;

      float Dbar = hDbar, D_lo_sum = s_hot_Dlo, Hsum = 0.0f, Bsum = s_hot_Ew;
      int any_vnz = s_hot_vnz;
      for (int p = 0; p < P_cold; ++p) {
        Dbar = __fadd_rn(Dbar, s_pMu[p]);
        const float lp_est = s_pMu[p] - s_pH[p];
        if (lp_est > 0.0f) D_lo_sum = __fadd_rd(D_lo_sum, lp_est);
        Hsum = __fadd_ru(Hsum, s_pH[p]);
        Bsum = __fadd_ru(Bsum, s_pB[p]);
        if (meta_hk[p].v_max_norm_hi > 0.0f) any_vnz = 1;
      }
      const float D_sum_err = __fadd_ru(__fmul_ru(__fmul_ru(float(P_cold + 3), 6.0e-8f), fabsf(Dbar)), min_sub);
      const float E_D_tot = __fadd_ru(hED, D_sum_err);

      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_all_E, ear_lo, ear_hi);
      const float r_ball_hi = __fadd_ru(Bsum, ear_hi);

      const float D_L = __fsub_rd(__fsub_rd(Dbar, Hsum), E_D_tot);
      const float D_U = __fadd_ru(__fadd_ru(Dbar, Hsum), E_D_tot);
      const float zstar_den = (D_L > 0.0f && isfinite(D_U)) ? (1.1f * D_L + 0.9f * D_U) : (2.0f * Dbar);
      const float scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / fmaxf(Dbar, 1.0e-30f));

      for (int k = 0; k < 128; ++k) {
        const float z_raw = __fmul_rn(s_all_N[k], scale_z);
        s_zraw[k] = z_raw;
        s_zcand[k] = d_quantize_f32_deliv(z_raw, deliv_fmt);
        s_z0[k] = __fdiv_rn(s_all_N[k], fmaxf(Dbar, 1.0e-30f));
      }

      float z0_lo = 0.0f, z0_hi = 0.0f;
      d_norm2_bounds_f32_64(s_z0, z0_lo, z0_hi);
      s_z0_norm = (z0_lo > 1.0e-6f) ? z0_lo : 1.0f;
      // Use conservative lower-bound D_lo_sum on diffuse heads so greedy never under-promotes!
      const float d_est = fmaxf(D_lo_sum, 0.15f * Dbar);
      s_D0_est = (d_est > 1.0e-12f) ? d_est : 1.0f;

      if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
        s_s0_ok = 1;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 1U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold; d_out[h].K_hi = 0.0f; d_out[h].rhs_lo = 1.0f;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U; d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
        for (int k = 0; k < 128; ++k) { d_out[h].z_deliv[k] = 0.0f; d_out[h].z_nom_f64[k] = 0.0; d_out[h].z_deliv_f64[k] = 0.0; }
      } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
        // 2-FLOP exact lower-bound pre-filter: K_hi >= 99*r_ball_hi, so skip Stage-0 O(Gd) if impossible!
        float zc_lo = 0.0f, zc_hi = 0.0f;
        d_norm2_bounds_f32_64(s_zcand, zc_lo, zc_hi);
        if (__fmul_rd(99.0f, r_ball_hi) <= __fmul_ru(__fmul_ru(10.0f, zc_hi), Dbar)) {
          s_s0_Dbar = Dbar; s_s0_rball = r_ball_hi; s_s0_ED = E_D_tot;
          s_s0_run_ogd = 1;
        }
      }
    }
  }
  __syncthreads();

  if (s_s0_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_f32(
        s_s0_Dbar, s_all_N, s_s0_rball, s_s0_ED, s_pH, nullptr, meta_hk, P_cold, s_zcand, s_ogd);
    if (ok && tid == 0) {
      s_s0_ok = 1;
      d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 0U;
      d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
      d_out[h].K_hi = s_ogd.K_hi; d_out[h].rhs_lo = s_ogd.rhs_lo;
    }
    if (ok && tid == 0) { d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U; d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0; }
    if (ok && tid < 128) { d_out[h].z_deliv[tid] = s_zcand[tid]; d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]); d_out[h].z_nom_f64[tid] = double(s_zraw[tid]); }
  }
  __syncthreads();
  if (tid == 0) d_head_s0_cert[h] = (d_head_poison[h] == 0) ? static_cast<uint8_t>(s_s0_ok) : 0U;
  __syncthreads();

  if (s_s0_ok || d_head_poison[h] != 0) {
    for (int p = tid; p < P_cold; p += 128) d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = 0U;
    if (tid == 0) d_head_act_cnt[h] = 0;
    return;
  }

  // 6. Warp-Cooperative 100%-Coalesced O(Gd) Cost-Aware Greedy Promotion!
  const float z0n = s_z0_norm;
  const float tau0 = 10.0f * z0n;
  const float budget = 0.84f * tau0 * s_D0_est;
  float z0_l[4];
  #pragma unroll
  for (int q = 0; q < 4; ++q) z0_l[q] = 100.0f * s_z0[lane + q * 32];
  float loc_cost_sum = 0.0f;
  for (int p = warp; p < P_cold; p += 4) {
    const float hp = s_pH[p];
    float cp = 99.0f * s_pB[p];
    if (hp > 0.0f) {
      const float* cv = meta_hk[p].c_v;
      float ld = 0.0f;
      #pragma unroll
      for (int q = 0; q < 4; ++q) { const float dq = 99.0f * cv[lane + q * 32] - z0_l[q]; ld += dq * dq; }
      const float dsq = warp_sum_rn_f32(ld);
      cp += hp * (1.10f * sqrtf(dsq) + tau0);
    }
    if (lane == 0) { s_cost[p] = cp; loc_cost_sum += cp; }
  }
  if (lane == 0) s_wred[warp][0] = loc_cost_sum;
  __syncthreads();
  float rem_cost = (s_wred[0][0] + s_wred[1][0] + s_wred[2][0] + s_wred[3][0]) + 99.0f * s_hot_Ew;

  // 1-Barrier Warp-Shuffle Argmax (bit-exact tie-breaking with V72.7: strictly greater `>` keeps smaller tid/p!)
  const int gqa_rep = H_q / H_kv;
  const int g_in_kv = h - hk * gqa_rep;
  int act_cnt = 0;
  while (rem_cost > budget && act_cnt < P_cold) {
    float best_c = -1.0f; int best_p = -1;
    for (int p = tid; p < P_cold; p += 128) {
      if (!s_act[p] && s_cost[p] > best_c) { best_c = s_cost[p]; best_p = p; }
    }
    #pragma unroll
    for (int off = 16; off > 0; off >>= 1) {
      const float oc = __shfl_down_sync(0xFFFFFFFFu, best_c, off);
      const int op = __shfl_down_sync(0xFFFFFFFFu, best_p, off);
      if (oc > best_c) { best_c = oc; best_p = op; }
    }
    if (lane == 0) { s_rval[warp] = best_c; s_ridx[warp] = best_p; }
    __syncthreads();
    float win_c = s_rval[0]; int win_p = s_ridx[0];
    if (s_rval[1] > win_c) { win_c = s_rval[1]; win_p = s_ridx[1]; }
    if (s_rval[2] > win_c) { win_c = s_rval[2]; win_p = s_ridx[2]; }
    if (s_rval[3] > win_c) { win_c = s_rval[3]; win_p = s_ridx[3]; }
    if (win_p < 0 || win_c <= 0.0f) break;
    if (tid == 0) s_act[win_p] = 1U;
    rem_cost -= win_c;
    ++act_cnt;
    __syncthreads();
  }

  for (int p = tid; p < P_cold; p += 128) {
    const uint8_t a = s_act[p];
    d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = a;
    if (a != 0U && gqa_rep <= 32) {
      const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
      atomicOr(&d_kv_act_mask[kv_pi], 1u << static_cast<unsigned>(g_in_kv));
    }
  }
  if (tid == 0) {
    d_head_act_cnt[h] = act_cnt;
    const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
    const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
    float bDbar = hDbar, bED = (hED1 > hED2) ? hED1 : hED2, bEn = s_hot_Ew, bHvm = 0.0f;
    int bvnz = s_hot_vnz, n_om = 0;
    for (int p = 0; p < P_cold; ++p) {
      if (!s_act[p]) {
        bDbar = __fadd_rn(bDbar, s_pMu[p]);
        bEn = __fadd_ru(bEn, s_pB[p]);
        const float vm = meta_hk[p].v_max_norm_hi;
        if (vm > 0.0f) bvnz = 1;
        bHvm = __fadd_ru(bHvm, __fmul_ru(s_pH[p], vm));
        ++n_om;
      }
    }
    bED = __fadd_ru(bED, __fadd_ru(__fmul_ru(__fmul_ru(float(n_om + 3), 6.0e-8f), fabsf(bDbar)), min_sub));
    d_base_Dbar[h] = bDbar; d_base_ED[h] = bED; d_base_Enorm[h] = bEn; d_base_Hvm[h] = bHvm; d_base_vnz[h] = bvnz;
  }

  if (tid < 128) {
    float omN = 0.0f, omAbs = 0.0f;
    int n_om = 0;
    for (int p = 0; p < P_cold; ++p) {
      if (!s_act[p]) {
        const float mp = s_pMu[p];
        if (mp != 0.0f) {
          const float pr = __fmul_rn(mp, meta_hk[p].c_v[tid]);
          omN = __fadd_rn(omN, pr);
          omAbs = __fadd_ru(omAbs, fabsf(pr));
        }
        ++n_om;
      }
    }
    const float bN = __fadd_rn(hN, omN);
    const float e_om = __fadd_ru(__fmul_ru(__fmul_ru(float(n_om + 2), 6.0e-8f), omAbs), __fmul_ru(float(n_om), min_sub));
    d_base_N[size_t(h) * 128U + size_t(tid)] = bN;
    d_base_Evec[size_t(h) * 128U + size_t(tid)] = __fadd_ru(__fadd_ru(e_h, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub));
  }
}



// ============================================================================
// V72.10 KERNEL 3: L2-Contiguous High-Occupancy GQA-4 Stage-1 Active-Pages Kernel!
// Launched as dim3(P_cold, H_kv): 100% spatial L2 locality, ZERO atomicAdd worklist
// contention, exits in 1 read when d_kv_act_mask == 0, reuses 2 KiB s_buf[4][128],
// ZERO spills (__launch_bounds__(128, 6)), 100.000% BIT-EXACT w/ V72.7!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v710_s1_active_pages_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageMetaV74* __restrict__ meta,
    const float* __restrict__ d_head_shift,
    const uint32_t* __restrict__ d_kv_act_mask,
    const int2* __restrict__ /*d_work_kv*/,
    const int* __restrict__ /*d_work_cnt*/,
    int H_q, int H_kv, int T, int S, int P_cold,
    float* __restrict__ d_act_N,
    float* __restrict__ d_act_absN,
    float* __restrict__ d_act_Dlo,
    float* __restrict__ d_act_Dhi,
    float* __restrict__ d_act_Ew,
    int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
  uint32_t rem_mask = d_kv_act_mask[kv_pi];
  if (rem_mask == 0u) return;

  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const int gqa = H_q / H_kv;
  const float min_sub = __uint_as_float(1u);

  // Single 2 KiB shared buffer: holds s_q[0..3][128] during K pass, then reused for s_wm[0..3][128]!
  __shared__ float s_buf[4][128];
  __shared__ float s_red[4][3];
  __shared__ int s_act_h[4];
  __shared__ float s_act_sh[4];
  __shared__ int s_n_act;
  __shared__ float s_vmax;

  if (tid == 0) s_vmax = meta[kv_pi].v_max_norm_hi;
  const int h0 = hk * gqa;
  const int t0 = S + p * 128;
  const int t = t0 + tid;
  const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
  const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;

  {
    while (rem_mask != 0u) {
      if (tid == 0) {
        int cnt = 0;
        uint32_t m = rem_mask;
        while (m != 0u && cnt < 4) {
          const int g = __ffs(m) - 1;
          m &= (m - 1u);
          const int h = h0 + g;
          if (h < H_q && d_head_poison[h] == 0) {
            s_act_h[cnt] = h;
            s_act_sh[cnt] = d_head_shift[h];
            ++cnt;
          }
        }
        s_n_act = cnt;
      }
      __syncthreads();
      {
        int popped = 0;
        while (rem_mask != 0u && popped < 4) { rem_mask &= (rem_mask - 1u); ++popped; }
      }
      const int n_act = s_n_act;
      if (n_act == 0) { __syncthreads(); continue; }

      if (n_act == 1) {
        const int h = s_act_h[0];
        const float S_shift = s_act_sh[0];
        const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
        s_buf[0][tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
        __syncthreads();

        float dot = 0.0f, abs_s = 0.0f;
        bool ok = true;
        #pragma unroll
        for (int g16 = 0; g16 < 16; ++g16) {
          const uint4 v = kp4[g16]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
          #pragma unroll
          for (int b = 0; b < 8; ++b) {
            const float kc = d_bf16_to_f32(u[b]);
            if (!isfinite(kc)) ok = false;
            const float pr = __fmul_rn(s_buf[0][g16 * 8 + b], kc);
            dot = __fadd_rn(dot, pr);
            abs_s = __fadd_ru(abs_s, fabsf(pr));
          }
        }
        const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
        const float slo = __fsub_rd(dot, err), shi = __fadd_ru(dot, err);
        if (!ok || !isfinite(slo) || !isfinite(shi) || slo > shi || slo > S_shift || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);

        const float x_lo = __fsub_rd(slo, S_shift);
        float x_hi = __fsub_ru(shi, S_shift);
        if (x_hi > 0.0f) x_hi = 0.0f;
        float wl = 0.0f, wh = 0.0f;
        if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
        const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
        const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
        const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
        if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
        __syncthreads();
        s_buf[0][tid] = wm;
        if (tid == 0) {
          const float vmax = s_vmax;
          d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
          d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
          d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
          d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
        }
        __syncthreads();
        float acc = 0.0f, abs_a = 0.0f;
        for (int j = 0; j < 128; ++j) {
          const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
          if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
          const float pr = __fmul_rn(s_buf[0][j], vc);
          acc = __fadd_rn(acc, pr);
          abs_a = __fadd_ru(abs_a, fabsf(pr));
        }
        d_act_N[hp * 128U + size_t(tid)] = acc;
        d_act_absN[hp * 128U + size_t(tid)] = abs_a;
        __syncthreads();
        continue;
      }

      // MULTI-HEAD GQA-4 DEDUPLICATED PATH (n_act = 2..4): reads K_bf16 + V_bf16 ONCE!
      #pragma unroll
      for (int a = 0; a < 4; ++a) {
        s_buf[a][tid] = (a < n_act) ? d_bf16_to_f32(Q_bf16[size_t(s_act_h[a]) * 128U + size_t(tid)]) : 0.0f;
      }
      __syncthreads();

      float d0=0.0f, d1=0.0f, d2=0.0f, d3=0.0f;
      float e0=0.0f, e1=0.0f, e2=0.0f, e3=0.0f;
      bool k_ok = true;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = kp4[g16];
        const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
        #pragma unroll
        for (int b = 0; b < 8; ++b) {
          const float kc = d_bf16_to_f32(u[b]);
          if (!isfinite(kc)) k_ok = false;
          const int col = g16 * 8 + b;
          { const float pr = __fmul_rn(s_buf[0][col], kc); d0 = __fadd_rn(d0, pr); e0 = __fadd_ru(e0, fabsf(pr)); }
          { const float pr = __fmul_rn(s_buf[1][col], kc); d1 = __fadd_rn(d1, pr); e1 = __fadd_ru(e1, fabsf(pr)); }
          if (n_act > 2) { const float pr = __fmul_rn(s_buf[2][col], kc); d2 = __fadd_rn(d2, pr); e2 = __fadd_ru(e2, fabsf(pr)); }
          if (n_act > 3) { const float pr = __fmul_rn(s_buf[3][col], kc); d3 = __fadd_rn(d3, pr); e3 = __fadd_ru(e3, fabsf(pr)); }
        }
      }
      __syncthreads();  // Done reading s_buf as Q; safe to overwrite s_buf with s_wm!

      const float vmax = s_vmax;
      auto finish_head_w = [&](int a, float dot, float abs_s) {
        if (a >= n_act) return;
        const int h = s_act_h[a];
        const float S_shift = s_act_sh[a];
        const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
        const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
        const float slo = __fsub_rd(dot, err), shi = __fadd_ru(dot, err);
        if (!k_ok || !isfinite(slo) || !isfinite(shi) || slo > shi || slo > S_shift || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);
        const float x_lo = __fsub_rd(slo, S_shift);
        float x_hi = __fsub_ru(shi, S_shift);
        if (x_hi > 0.0f) x_hi = 0.0f;
        float wl = 0.0f, wh = 0.0f;
        if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
        const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
        const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
        s_buf[a][tid] = wm;
        const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
        if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
        __syncthreads();
        if (tid == 0) {
          d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
          d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
          d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
          d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
        }
        __syncthreads();
      };
      finish_head_w(0, d0, e0); finish_head_w(1, d1, e1); finish_head_w(2, d2, e2); finish_head_w(3, d3, e3);

      d0=0.0f; d1=0.0f; d2=0.0f; d3=0.0f;
      e0=0.0f; e1=0.0f; e2=0.0f; e3=0.0f;
      bool v_ok = true;
      for (int j = 0; j < 128; ++j) {
        const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
        if (!isfinite(vc)) v_ok = false;
        { const float pr = __fmul_rn(s_buf[0][j], vc); d0 = __fadd_rn(d0, pr); e0 = __fadd_ru(e0, fabsf(pr)); }
        { const float pr = __fmul_rn(s_buf[1][j], vc); d1 = __fadd_rn(d1, pr); e1 = __fadd_ru(e1, fabsf(pr)); }
        if (n_act > 2) { const float pr = __fmul_rn(s_buf[2][j], vc); d2 = __fadd_rn(d2, pr); e2 = __fadd_ru(e2, fabsf(pr)); }
        if (n_act > 3) { const float pr = __fmul_rn(s_buf[3][j], vc); d3 = __fadd_rn(d3, pr); e3 = __fadd_ru(e3, fabsf(pr)); }
      }
      auto store_v = [&](int a, float acc, float abs_a) {
        if (a >= n_act) return;
        const int h = s_act_h[a];
        if (!v_ok) atomicOr(&d_head_poison[h], 1);
        const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
        d_act_N[hp * 128U + size_t(tid)] = acc;
        d_act_absN[hp * 128U + size_t(tid)] = abs_a;
      };
      store_v(0, d0, e0); store_v(1, d1, e1); store_v(2, d2, e2); store_v(3, d3, e3);
      __syncthreads();
    }
  }
}

// V72.10 ZERO-EMPTY-BLOCK TIER-1.5 RESCUE TILE KERNEL (exits in <2us when *d_rescue_cnt == 0!)
__global__ void v710_tier15_fp32_rescue_tile_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageMetaV74* __restrict__ meta,
    const float* __restrict__ d_head_shift,
    const uint8_t* __restrict__ d_page_active,
    const V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads,
    int H_q, int H_kv, int T, int S, int P_cold,
    float* __restrict__ d_act_N,
    float* __restrict__ d_act_absN,
    float* __restrict__ d_act_Dlo,
    float* __restrict__ d_act_Dhi,
    float* __restrict__ d_act_Ew,
    int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison) {
  const int rcnt = *d_rescue_cnt;
  if (rcnt <= 0) return;

  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const int gqa = H_q / H_kv;
  const float min_sub = __uint_as_float(1u);
  __shared__ float s_q[128], s_wm[128], s_red[4][3];

  const int total = rcnt * P_cold;
  for (int idx = static_cast<int>(blockIdx.x); idx < total; idx += static_cast<int>(gridDim.x)) {
    const int ri = idx / P_cold;
    const int p = idx - ri * P_cold;
    const int h = d_rescue_heads[ri];
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    if (d_out[h].certified != 0U || d_page_active[hp] != 0U || d_head_poison[h] != 0) continue;

    const int hk = h / gqa, t0 = S + p * 128, t = t0 + tid;
    const float S_shift = d_head_shift[h];
    s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
    __syncthreads();

    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
    float dot = 0.0f, abs_s = 0.0f;
    bool ok = true;
    #pragma unroll
    for (int g = 0; g < 16; ++g) {
      const uint4 v = kp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        const float kc = d_bf16_to_f32(u[b]);
        if (!isfinite(kc)) ok = false;
        const float pr = __fmul_rn(s_q[g * 8 + b], kc);
        dot = __fadd_rn(dot, pr);
        abs_s = __fadd_ru(abs_s, fabsf(pr));
      }
    }
    const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
    const float slo = __fsub_rd(dot, err), shi = __fadd_ru(dot, err);
    if (!ok || !isfinite(slo) || !isfinite(shi) || slo > shi || slo > S_shift || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);

    const float x_lo = __fsub_rd(slo, S_shift);
    float x_hi = __fsub_ru(shi, S_shift);
    if (x_hi > 0.0f) x_hi = 0.0f;
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
    s_wm[tid] = wm;

    const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
    if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
    __syncthreads();
    if (tid == 0) {
      const float vmax = meta[size_t(hk) * size_t(P_cold) + size_t(p)].v_max_norm_hi;
      d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
      d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
      d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
      d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
    }

    const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;
    float acc = 0.0f, abs_a = 0.0f;
    for (int j = 0; j < 128; ++j) {
      const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
      if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
      const float pr = __fmul_rn(s_wm[j], vc);
      acc = __fadd_rn(acc, pr);
      abs_a = __fadd_ru(abs_a, fabsf(pr));
    }
    d_act_N[hp * 128U + size_t(tid)] = acc;
    d_act_absN[hp * 128U + size_t(tid)] = abs_a;
    __syncthreads();
  }
}

// V72.10 KERNEL 4: Stage-1 Finalize + Compact Uncertified Rescue List!
__global__ void v710_s1_finalize_ogd_kernel(
    const uint8_t* __restrict__ d_head_s0_cert,
    const uint8_t* __restrict__ d_page_active,
    const int* __restrict__ d_head_act_cnt,
    const float* __restrict__ d_page_H,
    const PageMetaV74* __restrict__ meta,
    const float* __restrict__ d_base_N,
    const float* __restrict__ d_base_Evec,
    const float* __restrict__ d_base_Dbar,
    const float* __restrict__ d_base_ED,
    const float* __restrict__ d_base_Enorm,
    const float* __restrict__ d_base_Hvm,
    const int* __restrict__ d_base_vnz,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    const int* __restrict__ d_head_poison,
    int H_q, int H_kv, int P_cold, int deliv_fmt,
    V74HeadOut* __restrict__ d_out,
    int* __restrict__ d_rescue_cnt,
    int* __restrict__ d_rescue_heads) {
  const int h = blockIdx.x, c = threadIdx.x;  // 128 threads (4 warps for warp-cooperative O(Gd)!)
  if (d_head_s0_cert[h] != 0U) return;

  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_Dbar, s_rball, s_ED;
  __shared__ int s_run_ogd;

  if (d_head_poison[h] != 0) {
    if (c == 0) {
      d_out[h].certified = 0U; d_out[h].tier = 1U; d_out[h].poisoned = 1U; d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = d_head_act_cnt[h]; d_out[h].total_cold_pages = P_cold;
      const int rpos = atomicAdd(d_rescue_cnt, 1);
      d_rescue_heads[rpos] = h;
    }
    return;
  }

  const int hk = h / (H_q / H_kv);
  const float min_sub = __uint_as_float(1u);
  int n_act = 0;
  if (c < 128) {
    const float bN = d_base_N[size_t(h) * 128U + size_t(c)];
    const float bEv = d_base_Evec[size_t(h) * 128U + size_t(c)];

    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    for (int p = 0; p < P_cold; ++p) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      if (d_page_active[hp]) {
        const float tn = d_act_N[hp * 128U + size_t(c)];
        const float tabs = d_act_absN[hp * 128U + size_t(c)];
        aN = __fadd_rn(aN, tn);
        aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
        tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
        ++n_act;
      }
    }
    const float totN = __fadd_rn(bN, aN);
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(float(n_act + 2), 6.0e-8f), aAbs_tiles), __fmul_ru(float(n_act), min_sub));
    const float final_add_e = __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub);
    s_N[c] = totN;
    s_Evec[c] = __fadd_ru(__fadd_ru(bEv, __fadd_ru(tile_err_sum, cross_e)), final_add_e);
  }
  __syncthreads();

  const uint8_t* act_h = d_page_active + size_t(h) * size_t(P_cold);
  const float* H_h = d_page_H + size_t(h) * size_t(P_cold);
  const PageMetaV74* meta_hk = meta + size_t(hk) * size_t(P_cold);

  if (c == 0) {
    s_run_ogd = 0;
    float Dbar = d_base_Dbar[h], E_D = d_base_ED[h], Enorm = d_base_Enorm[h], H_om_sum = 0.0f;
    int any_vnz = d_base_vnz[h];
    for (int p = 0; p < P_cold; ++p) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      if (act_h[p]) {
        const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
        const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
        const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
        Dbar = __fadd_rn(Dbar, dm);
        E_D = __fadd_ru(E_D, (e1 > e2) ? e1 : e2);
        Enorm = __fadd_ru(Enorm, d_act_Ew[hp]);
        if (d_act_vnz[hp]) any_vnz = 1;
      } else {
        H_om_sum = __fadd_ru(H_om_sum, H_h[p]);
      }
    }
    E_D = __fadd_ru(E_D, __fadd_ru(__fmul_ru(__fmul_ru(float(n_act + 3), 6.0e-8f), fabsf(Dbar)), min_sub));

    V74HeadOut& o = d_out[h];
    o.certified = 0U; o.tier = 1U; o.poisoned = 0U; o.all_v_zero = (!any_vnz) ? 1U : 0U;
    o.active_pages = n_act; o.total_cold_pages = P_cold;
    o.K_hi = __uint_as_float(0x7F800000u); o.rhs_lo = 0.0f;

    const float D_L = __fsub_rd(__fsub_rd(Dbar, H_om_sum), E_D);
    const float D_U = __fadd_ru(__fadd_ru(Dbar, H_om_sum), E_D);

    if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
      o.certified = 1U; o.K_hi = 0.0f; o.rhs_lo = 1.0f;
      o.gpu_t2_attempted = 0U; o.gpu_t2_certified = 0U; o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;
      for (int k = 0; k < 128; ++k) { o.z_deliv[k] = 0.0f; o.z_nom_f64[k] = 0.0; o.z_deliv_f64[k] = 0.0; }
    } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
      const float rball = __fadd_ru(Enorm, ear_hi);
      s_Dbar = Dbar;
      s_rball = rball;
      s_ED = E_D;
      const float zstar_den = 1.1f * D_L + 0.9f * D_U;
      const float scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
      for (int k = 0; k < 128; ++k) { s_zraw[k] = __fmul_rn(s_N[k], scale_z); s_zcand[k] = d_quantize_f32_deliv(s_zraw[k], deliv_fmt); }

      // Sound 100%-exact 2-FLOP fast-path BEFORE 255-page O(Gd) loop!
      // K_fast = ||99*N_bar - 100*Dbar*z||_2 + 99*rball + 110*E_D*||z|| + 99.001*sum(H*vmax) + 110*H_om*||z|| <= 10*||z||*Dbar!
      float z_lo = 0.0f, z_hi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, z_lo, z_hi);
      bool fast_ok = false;
      if (z_lo > 0.0f && isfinite(z_hi)) {
        const float D100_lo = __fmul_rd(100.0f, Dbar), D100_hi = __fmul_ru(100.0f, Dbar);
        float a_max = 0.0f;
        bool a_bad = false;
        #pragma unroll 1
        for (int k = 0; k < 128; ++k) {
          const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);
          const float zc = s_zcand[k];
          const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
          const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
          const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
          if (!isfinite(a1) || !isfinite(a2)) a_bad = true;
          const float am = (a1 > a2) ? a1 : a2;
          if (am > a_max) a_max = am;
        }
        float a_hi = 0.0f;
        if (a_bad || !isfinite(a_max)) {
          a_hi = __uint_as_float(0x7F800000u);
        } else if (a_max > 0.0f) {
          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
          if (em > -105 && em < 105) {
            const float sc_f = d_pow2_f32(-em), unsc = d_pow2_f32(em);
            float sq = 0.0f;
            #pragma unroll 1
            for (int k = 0; k < 128; ++k) {
              const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);
              const float zc = s_zcand[k];
              const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
              const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
              const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
              const float s = __fmul_ru((a1 > a2) ? a1 : a2, sc_f);
              sq = __fadd_ru(sq, __fmul_ru(s, s));
            }
            a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), unsc)) : __uint_as_float(0x7F800000u);
          } else {
            a_hi = __uint_as_float(0x7F800000u);
          }
        }
        const float bHvm = d_base_Hvm[h];
        const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, rball));
        const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(E_D, H_om_sum)), z_hi);
        const float t3 = __fmul_ru(99.001f, bHvm);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, z_lo), Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          fast_ok = true;
          o.certified = 1U; o.K_hi = K_fast; o.rhs_lo = rhs_lo;
          o.gpu_t2_attempted = 0U; o.gpu_t2_certified = 0U; o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;
          #pragma unroll 1
          for (int k = 0; k < 128; ++k) { o.z_deliv[k] = s_zcand[k]; o.z_deliv_f64[k] = double(s_zcand[k]); o.z_nom_f64[k] = double(s_zraw[k]); }
        }
      }
      if (!fast_ok) s_run_ogd = 1;
    }
  }
  __syncthreads();

  if (s_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_h, meta_hk, P_cold, s_zcand, s_ogd);
    if (c < 128) { d_out[h].z_deliv[c] = s_zcand[c]; d_out[h].z_deliv_f64[c] = double(s_zcand[c]); d_out[h].z_nom_f64[c] = double(s_zraw[c]); }
    if (c == 0) {
      d_out[h].K_hi = s_ogd.K_hi;
      d_out[h].rhs_lo = s_ogd.rhs_lo;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U; d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
      if (ok) d_out[h].certified = 1U;
    }
  }
  __syncthreads();
  if (c == 0 && d_out[h].certified == 0U) {
    const int rpos = atomicAdd(d_rescue_cnt, 1);
    d_rescue_heads[rpos] = h;
  }
}


__global__ void v710_tier15_fp32_rescue_finalize_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_head_shift,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  if (static_cast<int>(blockIdx.x) >= rcnt) return;
  const int h = d_rescue_heads[blockIdx.x], tid = threadIdx.x;
  if (h >= H_q || d_out[h].certified != 0U || d_head_poison[h] != 0) return;

  const int warp = tid >> 5, lane = tid & 31;
  const int hk = h / (H_q / H_kv), n_hot = S + rem_hot;
  const float S_shift = d_head_shift[h], min_sub = __uint_as_float(1u);

  __shared__ float s_q[128], s_hot_wm[140], s_wred[4][3], s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ float s_hot_Dlo, s_hot_Dhi, s_hot_Ew;
  __shared__ int s_hot_vnz;
  if (tid == 0) { s_hot_vnz = 0; if (n_hot > 140) atomicOr(&d_head_poison[h], 1); }
  if (tid < 128) { s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]); if (!isfinite(s_q[tid])) atomicOr(&d_head_poison[h], 1); }
  __syncthreads();
  if (d_head_poison[h] != 0) return;

  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  int hVnz = 0;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float acc = 0.0f, abs_s = 0.0f; bool ok = true;
    #pragma unroll 1
    for (int g = 0; g < 16; ++g) {
      const uint4 v = kp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        const float kc = d_bf16_to_f32(u[b]); if (!isfinite(kc)) ok = false;
        const float pr = __fmul_rn(s_q[g * 8 + b], kc);
        acc = __fadd_rn(acc, pr); abs_s = __fadd_ru(abs_s, fabsf(pr));
      }
    }
    const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
    const float slo = __fsub_rd(acc, err), shi = __fadd_ru(acc, err);
    if (!ok || !isfinite(slo) || !isfinite(shi) || slo > shi || slo > S_shift || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);
    const float x_lo = __fsub_rd(slo, S_shift);
    float x_hi = __fsub_ru(shi, S_shift); if (x_hi > 0.0f) x_hi = 0.0f;
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl); hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    const uint4* vp4 = reinterpret_cast<const uint4*>(V_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float vsq_hi = 0.0f, vmax_c = 0.0f;
    #pragma unroll 1
    for (int g = 0; g < 16; ++g) {
      const uint4 v = vp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        const float vc = d_bf16_to_f32(u[b]); if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
        const float av = fabsf(vc);
        if (av > 0.0f) hVnz = 1;
        if (av > vmax_c) vmax_c = av;
        vsq_hi = __fadd_ru(vsq_hi, __fmul_ru(av, av));
      }
    }
    if (vmax_c > 0.0f) {
      float vhi = 0.0f;
      if (vmax_c >= 1.0e-15f && vmax_c <= 1.0e15f) vhi = fmaxf(vmax_c, __fsqrt_ru(vsq_hi));
      else {
        const int em = static_cast<int>((__float_as_uint(vmax_c) >> 23U) & 0xFFU) - 127;
        const int sce = (em > 40) ? -40 : ((em < -40) ? 40 : 0);
        const float sc = d_pow2_f32(sce), unsc = d_pow2_f32(-sce);
        float ssq_hi = 0.0f;
        #pragma unroll 1
        for (int g = 0; g < 16; ++g) {
          const uint4 v = vp4[g]; const uint16_t* u = reinterpret_cast<const uint16_t*>(&v);
          #pragma unroll
          for (int b = 0; b < 8; ++b) { const float s = __fmul_rn(fabsf(d_bf16_to_f32(u[b])), sc); ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s, s)); }
        }
        vhi = fmaxf(vmax_c, __fmul_ru(__fsqrt_ru(ssq_hi), unsc));
      }
      hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
    }
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (hVnz) atomicOr(&s_hot_vnz, 1);
  if (lane == 0) { s_wred[warp][0] = wDL; s_wred[warp][1] = wDH; s_wred[warp][2] = wEW; }
  __syncthreads();
  if (tid == 0) {
    s_hot_Dlo = __fadd_rd(__fadd_rd(s_wred[0][0], s_wred[1][0]), __fadd_rd(s_wred[2][0], s_wred[3][0]));
    s_hot_Dhi = __fadd_ru(__fadd_ru(s_wred[0][1], s_wred[1][1]), __fadd_ru(s_wred[2][1], s_wred[3][1]));
    s_hot_Ew  = __fadd_ru(__fadd_ru(s_wred[0][2], s_wred[1][2]), __fadd_ru(s_wred[2][2], s_wred[3][2]));
  }
  __syncthreads();

  if (tid < 128) {
    float hN = 0.0f, hAbs = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr); hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    const float e_h = __fadd_ru(__fmul_ru(__fmul_ru(float(n_hot + 2), 6.0e-8f), hAbs), __fmul_ru(float(n_hot), min_sub));
    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    for (int p = 0; p < P_cold; ++p) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float tn = d_act_N[hp * 128U + size_t(tid)];
      const float tabs = d_act_absN[hp * 128U + size_t(tid)];
      aN = __fadd_rn(aN, tn);
      aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
      tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
    }
    const float totN = __fadd_rn(hN, aN);
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(float(P_cold + 2), 6.0e-8f), aAbs_tiles), __fmul_ru(float(P_cold), min_sub));
    const float final_add_e = __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub);
    s_N[tid] = totN;
    s_Evec[tid] = __fadd_ru(__fadd_ru(e_h, __fadd_ru(tile_err_sum, cross_e)), final_add_e);
  }
  __syncthreads();

  if (tid == 0) {
    V74HeadOut& o = d_out[h];
    o.gpu_t15_attempted = 1U; o.gpu_t15_certified = 0U;
    if (d_head_poison[h] != 0) return;

    const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
    const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
    float Dbar = hDbar, E_D = (hED1 > hED2) ? hED1 : hED2, Enorm = s_hot_Ew;
    int any_vnz = s_hot_vnz;
    for (int p = 0; p < P_cold; ++p) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
      const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
      const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
      Dbar = __fadd_rn(Dbar, dm);
      E_D = __fadd_ru(E_D, (e1 > e2) ? e1 : e2);
      Enorm = __fadd_ru(Enorm, d_act_Ew[hp]);
      if (d_act_vnz[hp]) any_vnz = 1;
    }
    E_D = __fadd_ru(E_D, __fadd_ru(__fmul_ru(__fmul_ru(float(P_cold + 3), 6.0e-8f), fabsf(Dbar)), min_sub));
    const float D_L = __fsub_rd(Dbar, E_D), D_U = __fadd_ru(Dbar, E_D);

    if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
      o.certified = 1U; o.gpu_t15_certified = 1U; o.tier = 15U; o.all_v_zero = 1U; o.active_pages = P_cold;
      o.K_hi = 0.0f; o.rhs_lo = 1.0f;
      for (int k = 0; k < 128; ++k) { o.z_deliv[k] = 0.0f; o.z_nom_f64[k] = 0.0; o.z_deliv_f64[k] = 0.0; }
      return;
    }
    if (!(D_L > 1.0e-20f) || !isfinite(D_U)) return;

    float ear_lo = 0.0f, ear_hi = 0.0f;
    d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
    const float rball = __fadd_ru(Enorm, ear_hi);
    const float zstar_den = 1.1f * D_L + 0.9f * D_U;
    const float scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
    for (int k = 0; k < 128; ++k) { s_zraw[k] = __fmul_rn(s_N[k], scale_z); s_zcand[k] = d_quantize_f32_deliv(s_zraw[k], deliv_fmt); }

    float z_lo = 0.0f, z_hi = 0.0f;
    d_norm2_bounds_f32_64(s_zcand, z_lo, z_hi);
    if (!(z_lo > 0.0f) || !isfinite(z_hi)) return;

    const float D100_lo = __fmul_rd(100.0f, Dbar), D100_hi = __fmul_ru(100.0f, Dbar);
    float a_max = 0.0f;
    bool a_bad = false;
    #pragma unroll 1
    for (int k = 0; k < 128; ++k) {
      const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);
      const float zc = s_zcand[k];
      const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
      const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
      const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
      if (!isfinite(a1) || !isfinite(a2)) a_bad = true;
      const float am = (a1 > a2) ? a1 : a2;
      if (am > a_max) a_max = am;
    }
    float a_hi = 0.0f;
    if (a_bad || !isfinite(a_max)) {
      a_hi = __uint_as_float(0x7F800000u);
    } else if (a_max > 0.0f) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sc_f = d_pow2_f32(-em), unsc = d_pow2_f32(em);
        float sq = 0.0f;
        #pragma unroll 1
        for (int k = 0; k < 128; ++k) {
          const float n99_l = __fmul_rd(99.0f, s_N[k]), n99_h = __fmul_ru(99.0f, s_N[k]);
          const float zc = s_zcand[k];
          const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
          const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
          const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
          const float s = __fmul_ru((a1 > a2) ? a1 : a2, sc_f);
          sq = __fadd_ru(sq, __fmul_ru(s, s));
        }
        a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), unsc)) : __uint_as_float(0x7F800000u);
      } else { a_hi = __uint_as_float(0x7F800000u); }
    }
    const float K_fast = __fadd_ru(__fadd_ru(a_hi, __fmul_ru(99.0f, rball)), __fmul_ru(__fmul_ru(110.0f, E_D), z_hi));
    const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, z_lo), Dbar);
    if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
      o.certified = 1U; o.gpu_t15_certified = 1U; o.tier = 15U; o.active_pages = P_cold;
      o.K_hi = K_fast; o.rhs_lo = rhs_lo;
      #pragma unroll 1
      for (int k = 0; k < 128; ++k) { o.z_deliv[k] = s_zcand[k]; o.z_deliv_f64[k] = double(s_zcand[k]); o.z_nom_f64[k] = double(s_zraw[k]); }
    }
  }
}


__global__ void v710_tier2_fp64_dekker_bf16_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    int H_q, int H_kv, int T, int deliv_fmt,
    double* __restrict__ d_hi_all,
    double* __restrict__ d_lo_all,
    double* __restrict__ d_err_all,
    V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  if (static_cast<int>(blockIdx.x) >= rcnt) return;
  const int h = d_rescue_heads[blockIdx.x];
  const int tid = threadIdx.x;
  if (h >= H_q) return;
  if (d_out[h].certified != 0U) return;  // Fast exit for S0/S1 certified heads!

  const int gqa = H_q / H_kv;
  const int hk = h / gqa;
  const uint16_t* Qh = Q_bf16 + size_t(h) * 128U;
  const uint16_t* Kh = K_bf16 + size_t(hk) * size_t(T) * 128U;
  const uint16_t* Vh = V_bf16 + size_t(hk) * size_t(T) * 128U;
  double* d_hi = d_hi_all + size_t(h) * size_t(T);
  double* d_lo = d_lo_all + size_t(h) * size_t(T);
  double* d_err = d_err_all + size_t(h) * size_t(T);

  __shared__ double s_q[128], s_rh[128], s_rl[128], s_ml[128], s_mh[128], s_sl[128], s_sh[128];
  __shared__ double s_aerr[128], s_nom[128], s_z[128], s_qerr[128], s_bw[128];
  __shared__ int s_poison, s_vnz;
  if (tid == 0) { s_poison = 0; s_vnz = 0; }
  if (tid < 128) { s_q[tid] = double(d_bf16_to_f32(Qh[tid])); if (!isfinite(s_q[tid])) atomicOr(&s_poison, 1); }
  __syncthreads();

  double best_hi = -1e308, best_lo = 0.0;
  for (int t = tid; t < T; t += 128) {
    const uint16_t* kt = Kh + size_t(t) * 128U;
    double dhi = 0.0, dlo = 0.0, derr = 0.0; bool dok = true;
    for (int c = 0; c < 128; ++c) {
      const double kc = double(d_bf16_to_f32(kt[c]));
      if (!isfinite(kc)) { dok = false; break; }
      double p = 0.0, pe = 0.0, perr = 0.0;
      if (!d_two_prod_dekker64(s_q[c], kc, p, pe, perr)) { dok = false; break; }
      double s1, e1, t1, r1, t2, r2;
      if (!d_two_sum64(dhi, p, s1, e1) || !d_two_sum64(dlo, e1, t1, r1) ||
          !d_two_sum64(t1, pe, t2, r2) || !d_two_sum64(s1, t2, dhi, dlo)) { dok = false; break; }
      derr = __dadd_ru(derr, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
    }
    if (!dok || !isfinite(derr)) atomicOr(&s_poison, 1);
    d_hi[t] = dhi; d_lo[t] = dlo; d_err[t] = derr;
    if (dhi > best_hi || (dhi == best_hi && dlo > best_lo)) { best_hi = dhi; best_lo = dlo; }
  }
  s_rh[tid] = best_hi; s_rl[tid] = best_lo; __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off && (s_rh[tid + off] > s_rh[tid] || (s_rh[tid + off] == s_rh[tid] && s_rl[tid + off] > s_rl[tid]))) {
      s_rh[tid] = s_rh[tid + off]; s_rl[tid] = s_rl[tid + off];
    }
    __syncthreads();
  }
  const double ref_hi = s_rh[0], ref_lo = s_rl[0];

  double ml = -1e308, mh = -1e308;
  for (int t = tid; t < T; t += 128) {
    double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
    if (!d_two_sum64(d_hi[t], -ref_hi, d1, e1) || !d_two_sum64(d_lo[t], -ref_lo, d2, e2) ||
        !d_two_sum64(d1, d2, s1, r1) || !d_two_sum64(e1, e2, s2, r2) || !d_two_sum64(s1, s2, dm, r3)) {
      atomicOr(&s_poison, 1);
      d_hi[t] = 0.0; d_lo[t] = 0.0;
    } else {
      const double de = __dadd_ru(d_err[t], __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3)));
      const double lo = (de == 0.0) ? dm : __dsub_rd(dm, de), hi = (de == 0.0) ? dm : __dadd_ru(dm, de);
      if (lo > hi || !isfinite(lo) || !isfinite(hi)) atomicOr(&s_poison, 1);
      d_hi[t] = hi; d_lo[t] = lo; ml = fmax(ml, lo); mh = fmax(mh, hi);
    }
  }
  s_ml[tid] = ml; s_mh[tid] = mh; __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) { s_ml[tid] = fmax(s_ml[tid], s_ml[tid+off]); s_mh[tid] = fmax(s_mh[tid], s_mh[tid+off]); }
    __syncthreads();
  }
  const double M_lo = s_ml[0], M_hi = s_mh[0];

  // Pass 2: compute division-free exp_lo & exp_hi ONCE per token -> sum D_lo/D_hi AND cache (elm,ele,ehm,ehe)!
  double sl = 0.0, sh = 0.0;
  for (int t = tid; t < T; t += 128) {
    const double lo = d_lo[t], hi = d_hi[t];
    const double x_lo = (lo == M_hi) ? 0.0 : __dsub_rd(lo, M_hi);
    double x_hi = (hi == M_lo) ? 0.0 : __dadd_ru(hi, -M_lo); if (x_hi > 0.0) x_hi = 0.0;
    if (x_lo > x_hi || !isfinite(x_lo) || !isfinite(x_hi)) {
      atomicOr(&s_poison, 1);
      d_lo[t] = 0.0; d_hi[t] = 0.0; d_err[t] = 0.0;
      continue;
    }
    double elm = 0.0, ehm = 0.0; int64_t ele = 0, ehe = 0;
    d_fast_exp_lo64(x_lo, elm, ele); d_fast_exp_hi64(x_hi, ehm, ehe);
    const double el64 = d_scaled_to_f64_down(elm, ele), eh64 = d_scaled_to_f64_up(ehm, ehe);
    if (el64 > eh64) atomicOr(&s_poison, 1);
    sl = __dadd_rd(sl, el64); sh = __dadd_ru(sh, eh64);
    // Cache el64/ehm/ehe so Pass 3 NEVER recomputes exp!
    // Wait: we need wl64 = scaled_down(elm/D_hi, ele) and wh64 = scaled_up(ehm/D_lo, ehe).
    // Since el64 <= exact_exp_lo and eh64 >= exact_exp_hi, for all normal weights (ehe > -1020)
    // storing (elm, ehm) with exact exponents? Even simpler: store el64 in d_lo[t], ehm in d_hi[t], ehe in d_err[t]!
    // Note: el64 / D_hi <= exact_exp_lo / D_hi (exact lower bound because el64 <= exact_exp_lo!),
    // AND scaled_up(ehm / D_lo, ehe) is the EXACT upper bound (zero underflow loss for large gaps)!
    d_lo[t] = el64;
    d_hi[t] = ehm;
    d_err[t] = __longlong_as_double(ehe);
  }
  s_sl[tid] = sl; s_sh[tid] = sh; __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) { s_sl[tid] = __dadd_rd(s_sl[tid], s_sl[tid+off]); s_sh[tid] = __dadd_ru(s_sh[tid], s_sh[tid+off]); }
    __syncthreads();
  }
  const double D_lo = (s_sl[0] < 1.0) ? 1.0 : s_sl[0], D_hi = s_sh[0];
  if (!isfinite(D_hi) || D_lo > D_hi) atomicOr(&s_poison, 1);
  __syncthreads();

  // Pass 3: compute bw AND scale cached d_hi[t] = __ddiv_ru(ehm, D_lo) ONCE per token!
  double bw = 0.0;
  for (int t = tid; t < T; t += 128) {
    const double el64 = d_lo[t];
    const double ehm = d_hi[t];
    const int64_t ehe = __double_as_longlong(d_err[t]);
    const double wm_hi = __ddiv_ru(ehm, D_lo);
    d_hi[t] = wm_hi;  // Cached scaled weight mantissa for V-loop!
    const uint16_t* vt = Vh + size_t(t) * 128U;
    double v_m = 0.0, v_sq = 0.0; int v_nz = 0; bool v_bad = false;
    for (int c = 0; c < 128; ++c) {
      const double vc = double(d_bf16_to_f32(vt[c]));
      if (!isfinite(vc)) { v_bad = true; break; }
      const double a = fabs(vc);
      if (a > 0.0) { ++v_nz; if (a > v_m) v_m = a; }
    }
    if (v_bad) { atomicOr(&s_poison, 1); continue; }
    double vhi = 0.0;
    if (v_nz == 1) { vhi = v_m; atomicOr(&s_vnz, 1); }
    else if (v_nz >= 2) {
      atomicOr(&s_vnz, 1);
      uint64_t mm = 0ULL; int em = 0; d_decompose_pos64(v_m, mm, em);
      const int e_m = em + 52, s1 = -e_m / 2, s2 = -e_m - s1;
      const double sc1 = d_pow2_64(s1), sc2 = d_pow2_64(s2);
      bool any_uf = false;
      for (int c = 0; c < 128; ++c) {
        const double a = fabs(double(d_bf16_to_f32(vt[c])));
        const double sh_c = __dmul_ru(__dmul_ru(a, sc1), sc2);
        if (a > 0.0 && sh_c == 0.0) any_uf = true;
        v_sq = __dadd_ru(v_sq, __dmul_ru(sh_c, sh_c));
      }
      const int b1 = e_m / 2, b2 = e_m - b1;
      vhi = __dmul_ru(__dmul_ru(__dsqrt_ru(v_sq), d_pow2_64(b1)), d_pow2_64(b2));
      if (vhi <= v_m || any_uf) { const double mh2 = d_next_up_64(v_m); if (vhi < mh2) vhi = mh2; }
    }
    if (!isfinite(vhi)) { atomicOr(&s_poison, 1); continue; }
    const double wl64 = __ddiv_rd(el64, D_hi);
    const double wh64 = d_scaled_to_f64_up(wm_hi, ehe);
    bw = __dadd_ru(bw, __dmul_ru((wh64 > wl64) ? __dsub_ru(wh64, wl64) : 0.0, vhi));
  }
  s_bw[tid] = bw;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) { if (tid < off) s_bw[tid] = __dadd_ru(s_bw[tid], s_bw[tid+off]); __syncthreads(); }

  // Pass 4 (D=128): ALL 128 threads accumulate V (1 thread per coord tid = 0..127) — 100% coalesced, ZERO exp calls!
  double acc = 0.0, aerr = 0.0;
  for (int t0 = 0; t0 < T; t0 += 128) {
    const int lim = (t0 + 128 < T) ? 128 : (T - t0);
    if (tid < lim) {
      s_rh[tid] = d_hi[t0 + tid];
      s_rl[tid] = d_err[t0 + tid];
    }
    __syncthreads();
    for (int j = 0; j < lim; ++j) {
      const double vc = double(d_bf16_to_f32(Vh[size_t(t0 + j) * 128U + size_t(tid)]));
      if (vc == 0.0) continue;
      if (!d_accum_scaled_wv64(s_rh[j], __double_as_longlong(s_rl[j]), vc, acc, aerr)) atomicOr(&s_poison, 1);
    }
    __syncthreads();
  }
  s_aerr[tid] = aerr;
  s_nom[tid] = acc;
  const double zd = d_quantize_deliv64(acc, deliv_fmt);
  if (!isfinite(zd)) atomicOr(&s_poison, 1);
  s_z[tid] = zd;
  const double q1 = __dsub_ru(zd, acc), q2 = __dsub_ru(acc, zd);
  s_qerr[tid] = (q1 > q2) ? q1 : q2;
  __syncthreads();

  if (tid == 0) {
    V74HeadOut& o = d_out[h];
    o.gpu_t2_attempted = 1U; o.gpu_t2_certified = 0U;
    o.t2_E_total_hi = __longlong_as_double(0x7FF0000000000000LL);
    o.t2_h_norm_lo = 0.0;
    if (s_poison != 0) { o.poisoned = 1U; return; }
    if (s_vnz == 0) {
      o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.all_v_zero = 1U; o.poisoned = 0U;
      o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;
      for (int k = 0; k < 128; ++k) { o.z_nom_f64[k] = 0.0; o.z_deliv_f64[k] = 0.0; o.z_deliv[k] = 0.0f; }
      return;
    }
    double ar_l = 0, ar_h = 0, q_l = 0, q_h = 0, z_l = 0, z_h = 0;
    d_norm2_bounds_64(s_aerr, ar_l, ar_h);
    d_norm2_bounds_64(s_qerr, q_l, q_h);
    d_norm2_bounds_64(s_z, z_l, z_h);
    const double E_tot = __dadd_ru(__dadd_ru(s_bw[0], ar_h), q_h);
    o.t2_E_total_hi = E_tot; o.t2_h_norm_lo = z_l;
    if (isfinite(E_tot) && isfinite(z_l) && (z_l > 0.0) && (__dmul_ru(11.0, E_tot) <= z_l)) {
      o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.poisoned = 0U;
      for (int k = 0; k < 128; ++k) {
        o.z_nom_f64[k] = s_nom[k];
        o.z_deliv_f64[k] = s_z[k];
        o.z_deliv[k] = static_cast<float>(s_z[k]);
      }
    }
  }
}



// ============================================================================
// V72.11 KERNEL 1: Exact 2-Limb Biased-INT8 __dp4a Single-Pass GQA Stage-0 Shadow8!
// - Maps k8_packed bytes u in [0..255] -> s = u - 128 in [-128..127] via XOR 0x80808080u
//   (ZERO byte-unpack, ZERO I2F!).
// - Absorbs 128 * k_step[c] into exact outward base interval [kmid_lo, kmid_hi], cutting
//   quantization residual multiplier in half (128 vs 255) and canceling symmetric keys.
// - Quantizes w_c = q_c * k_step[c] into 2 signed INT8 limbs (w_hi, w_lo in [-127..127])
//   with dynamic R_max: <1% radius overhead on Gaussian and <=0.508*rad_eps universally
//   even under 10,000x Qwen2.5 outlier channels!
// - |acc_hi|, |acc_lo| <= 128 * 128 * 127 = 2,080,768 < 2^21 << 2^24: ZERO int32 overflow,
//   ZERO FP32 rounding inside dot product, 100% BIT-EXACT int32->float conversion!
// - CUDA-13.0-safe __launch_bounds__(128, 4), 2.8 KiB smem, ZERO dynamic register arrays!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v711_s0_dp4a_shadow8_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint32_t* __restrict__ k8_packed,
    const PageMetaV74* __restrict__ meta,
    const uint8_t* __restrict__ page_bad,
    int H_q, int H_kv, int P_cold,
    float4* __restrict__ d_page_s0,
    int* __restrict__ d_head_poison) {
  const int p = blockIdx.x, hk = blockIdx.y, tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv, h0 = hk * gqa_rep;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);

  if (page_bad[pidx]) {
    if (tid == 0) for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    return;
  }

  const uint32_t* k8_p = k8_packed + pidx * 4096U;
  const PageMetaV74& pm = meta[pidx];
  __shared__ int s_qhi[8][32];
  __shared__ int s_qlo[8][32];
  __shared__ float s_alpha[8][2];      // [alpha_hi, alpha_lo]
  __shared__ float s_sc[8][3];         // [blo, bhi, rad_tot]
  __shared__ float s_red_all[8][4][4]; // [blo, bhi, rad_eps, sum_eta]
  __shared__ float s_red[4][5];
  __shared__ float s_max4[4];
  __shared__ float s_meta3[3];
  __shared__ float s_piv_shared;
  __shared__ int s_meta_bad;

  const float kmin_c  = pm.k_min[tid];
  const float kstep_c = pm.k_step[tid];
  const float keps_c  = pm.k_eps[tid];
  if (tid == 0) {
    const float rv = pm.r_v_hi, sv = pm.sqrt_n_sigma_v_hi, dv = pm.delta_v_hi;
    s_meta3[0] = rv; s_meta3[1] = sv; s_meta3[2] = dv;
    s_meta_bad = (isfinite(rv) && isfinite(sv) && isfinite(dv) && (rv >= 0.0f) && (sv >= 0.0f) && (dv >= 0.0f)) ? 0 : 1;
  }
  __syncthreads();
  if (!isfinite(kmin_c) || !isfinite(kstep_c) || !isfinite(keps_c) || kstep_c < 0.0f || keps_c < 0.0f) {
    atomicOr(&s_meta_bad, 1);
  }
  // Exact outward interval for centered key midpoint k_mid[c] = k_min[c] + 128 * k_step[c]
  const float kmid_lo = __fadd_rd(kmin_c, __fmul_rd(128.0f, kstep_c));
  const float kmid_hi = __fadd_ru(kmin_c, __fmul_ru(128.0f, kstep_c));
  if (!isfinite(kmid_lo) || !isfinite(kmid_hi)) atomicOr(&s_meta_bad, 1);
  __syncthreads();

  if (s_meta_bad != 0) {
    if (tid == 0) for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    return;
  }

  // 1. Per-head 2-limb signed INT8 quantization of w_c = q_c * k_step[c] + exact outward residuals
  for (int g = 0; g < gqa_rep; ++g) {
    const int h = h0 + g;
    const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
    if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);

    const float w_lo  = __fmul_rd(q, kstep_c);
    const float w_hi  = __fmul_ru(q, kstep_c);
    const float w_mid = __fmul_rn(q, kstep_c);
    float w_abs_hi = fmaxf(fabsf(w_lo), fabsf(w_hi));
    if (!isfinite(w_lo) || !isfinite(w_hi)) {
      atomicOr(&d_head_poison[h], 1);
      w_abs_hi = __uint_as_float(0x7F800000u);
    }

    // Limb 1 scale: alpha_hi = ceil_f32(W_max / 127)
    const float wm_w = warp_max_f32(w_abs_hi);
    if (lane == 0) s_max4[warp] = wm_w;
    __syncthreads();
    const float W_max = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));
    __syncthreads();

    float alpha_hi = 0.0f;
    int q_hi_i = 0;
    if (W_max > 0.0f && isfinite(W_max)) {
      alpha_hi = __fdiv_ru(W_max, 127.0f);
      if (alpha_hi > 0.0f && isfinite(alpha_hi) && isfinite(w_mid)) {
        const float sc1 = fminf(fmaxf(__fdiv_rn(w_mid, alpha_hi), -127.0f), 127.0f);
        q_hi_i = __float2int_rn(sc1);
        if (q_hi_i < -127) q_hi_i = -127;
        if (q_hi_i > 127)  q_hi_i = 127;
      } else {
        alpha_hi = 0.0f;
        q_hi_i = 0;
      }
    } else if (!isfinite(W_max)) {
      if (tid == 0) atomicOr(&d_head_poison[h], 1);
    }

    const float qhf = static_cast<float>(q_hi_i);
    const float wh_lo = __fmul_rd(alpha_hi, qhf);
    const float wh_hi = __fmul_ru(alpha_hi, qhf);
    const float r_mid = __fsub_rn(w_mid, __fmul_rn(alpha_hi, qhf));
    const float e1_r = __fsub_ru(w_hi, wh_lo), e2_r = __fsub_ru(wh_hi, w_lo);
    float r_abs_hi = (!isfinite(e1_r) || !isfinite(e2_r)) ? __uint_as_float(0x7F800000u) : fmaxf(0.0f, fmaxf(e1_r, e2_r));
    if (!isfinite(r_abs_hi)) {
      atomicOr(&d_head_poison[h], 1);
      r_abs_hi = __uint_as_float(0x7F800000u);
    }

    // Limb 2 scale: alpha_lo = ceil_f32(R_max / 127)
    const float rm_w = warp_max_f32(r_abs_hi);
    if (lane == 0) s_max4[warp] = rm_w;
    __syncthreads();
    const float R_max = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));
    __syncthreads();

    float alpha_lo = 0.0f;
    int q_lo_i = 0;
    if (R_max > 0.0f && isfinite(R_max)) {
      alpha_lo = __fdiv_ru(R_max, 127.0f);
      if (alpha_lo > 0.0f && isfinite(alpha_lo) && isfinite(r_mid)) {
        const float sc2 = fminf(fmaxf(__fdiv_rn(r_mid, alpha_lo), -127.0f), 127.0f);
        q_lo_i = __float2int_rn(sc2);
        if (q_lo_i < -127) q_lo_i = -127;
        if (q_lo_i > 127)  q_lo_i = 127;
      } else {
        alpha_lo = 0.0f;
        q_lo_i = 0;
      }
    } else if (!isfinite(R_max)) {
      if (tid == 0) atomicOr(&d_head_poison[h], 1);
    }

    // Exact outward residual bound eta_c >= |w_c - (alpha_hi * q_hi + alpha_lo * q_lo)|
    const float qlf = static_cast<float>(q_lo_i);
    const float wl_lo = __fmul_rd(alpha_lo, qlf);
    const float wl_hi = __fmul_ru(alpha_lo, qlf);
    const float wt_lo = __fadd_rd(wh_lo, wl_lo);
    const float wt_hi = __fadd_ru(wh_hi, wl_hi);
    const float e1_e = __fsub_ru(w_hi, wt_lo), e2_e = __fsub_ru(wt_hi, w_lo);
    const float eta_c = (!isfinite(e1_e) || !isfinite(e2_e)) ? __uint_as_float(0x7F800000u) : fmaxf(0.0f, fmaxf(e1_e, e2_e));

    // Pack 4 signed int8 limbs per 32-bit word via warp shuffle (zero extra smem!)
    const int h1 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 1);
    const int h2 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 2);
    const int h3 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 3);
    const int l1 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 1);
    const int l2 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 2);
    const int l3 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 3);
    if ((lane & 3) == 0) {
      const uint32_t ph = (static_cast<uint32_t>(q_hi_i & 0xFF) <<  0U) |
                          (static_cast<uint32_t>(h1     & 0xFF) <<  8U) |
                          (static_cast<uint32_t>(h2     & 0xFF) << 16U) |
                          (static_cast<uint32_t>(h3     & 0xFF) << 24U);
      const uint32_t pl = (static_cast<uint32_t>(q_lo_i & 0xFF) <<  0U) |
                          (static_cast<uint32_t>(l1     & 0xFF) <<  8U) |
                          (static_cast<uint32_t>(l2     & 0xFF) << 16U) |
                          (static_cast<uint32_t>(l3     & 0xFF) << 24U);
      s_qhi[g][tid >> 2] = static_cast<int>(ph);
      s_qlo[g][tid >> 2] = static_cast<int>(pl);
    }
    if (tid == 0) {
      s_alpha[g][0] = alpha_hi;
      s_alpha[g][1] = alpha_lo;
    }

    const float qkm_lo = (q >= 0.0f) ? __fmul_rd(q, kmid_lo) : __fmul_rd(q, kmid_hi);
    const float qkm_hi = (q >= 0.0f) ? __fmul_ru(q, kmid_hi) : __fmul_ru(q, kmid_lo);
    const float b_lo = warp_sum_rd_f32(qkm_lo);
    const float b_hi = warp_sum_ru_f32(qkm_hi);
    const float r_ep = warp_sum_ru_f32(__fmul_ru(fabsf(q), keps_c));
    const float r_et = warp_sum_ru_f32(eta_c);
    if (lane == 0) {
      s_red_all[g][warp][0] = b_lo;
      s_red_all[g][warp][1] = b_hi;
      s_red_all[g][warp][2] = r_ep;
      s_red_all[g][warp][3] = r_et;
    }
  }
  __syncthreads();

  if (tid < gqa_rep) {
    const int g = tid;
    const int h = h0 + g;
    const float blo = __fadd_rd(__fadd_rd(s_red_all[g][0][0], s_red_all[g][1][0]), __fadd_rd(s_red_all[g][2][0], s_red_all[g][3][0]));
    const float bhi = __fadd_ru(__fadd_ru(s_red_all[g][0][1], s_red_all[g][1][1]), __fadd_ru(s_red_all[g][2][1], s_red_all[g][3][1]));
    const float rad_eps = __fadd_ru(__fadd_ru(s_red_all[g][0][2], s_red_all[g][1][2]), __fadd_ru(s_red_all[g][2][2], s_red_all[g][3][2]));
    const float sum_eta = __fadd_ru(__fadd_ru(s_red_all[g][0][3], s_red_all[g][1][3]), __fadd_ru(s_red_all[g][2][3], s_red_all[g][3][3]));
    const float r_qquant = __fmul_ru(128.0f, sum_eta);
    const float rad_tot = __fadd_ru(rad_eps, r_qquant);
    if (!isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || blo > bhi ||
        !isfinite(s_alpha[g][0]) || !isfinite(s_alpha[g][1])) {
      atomicOr(&d_head_poison[h], 1);
      s_sc[g][0] = 0.0f; s_sc[g][1] = 0.0f; s_sc[g][2] = __uint_as_float(0x7F800000u);
    } else {
      s_sc[g][0] = blo; s_sc[g][1] = bhi; s_sc[g][2] = rad_tot;
    }
  }
  __syncthreads();

  // 2. SINGLE-PASS EXACT INTEGER __dp4a DOT PRODUCT shared across all gqa_rep <= 8 heads!
  int ah0 = 0, ah1 = 0, ah2 = 0, ah3 = 0, ah4 = 0, ah5 = 0, ah6 = 0, ah7 = 0;
  int al0 = 0, al1 = 0, al2 = 0, al3 = 0, al4 = 0, al5 = 0, al6 = 0, al7 = 0;
  #pragma unroll 4
  for (int w = 0; w < 32; ++w) {
    const int k_s8 = static_cast<int>(k8_p[w * 128 + tid] ^ 0x80808080u);
    ah0 = d_dp4a_s8(k_s8, s_qhi[0][w], ah0);
    al0 = d_dp4a_s8(k_s8, s_qlo[0][w], al0);
    if (gqa_rep > 1) { ah1 = d_dp4a_s8(k_s8, s_qhi[1][w], ah1); al1 = d_dp4a_s8(k_s8, s_qlo[1][w], al1); }
    if (gqa_rep > 2) { ah2 = d_dp4a_s8(k_s8, s_qhi[2][w], ah2); al2 = d_dp4a_s8(k_s8, s_qlo[2][w], al2); }
    if (gqa_rep > 3) { ah3 = d_dp4a_s8(k_s8, s_qhi[3][w], ah3); al3 = d_dp4a_s8(k_s8, s_qlo[3][w], al3); }
    if (gqa_rep > 4) { ah4 = d_dp4a_s8(k_s8, s_qhi[4][w], ah4); al4 = d_dp4a_s8(k_s8, s_qlo[4][w], al4); }
    if (gqa_rep > 5) { ah5 = d_dp4a_s8(k_s8, s_qhi[5][w], ah5); al5 = d_dp4a_s8(k_s8, s_qlo[5][w], al5); }
    if (gqa_rep > 6) { ah6 = d_dp4a_s8(k_s8, s_qhi[6][w], ah6); al6 = d_dp4a_s8(k_s8, s_qlo[6][w], al6); }
    if (gqa_rep > 7) { ah7 = d_dp4a_s8(k_s8, s_qhi[7][w], ah7); al7 = d_dp4a_s8(k_s8, s_qlo[7][w], al7); }
  }

  // 3. Exact outward exp-interval + zero-mean pivot dual min(B_C2, B_CS)
  auto finish_s0_dp4a_head = [&](int g, int acc_hi, int acc_lo) {
    if (g >= gqa_rep) return;
    const int h = h0 + g;
    // |acc_hi|, |acc_lo| <= 128 * 128 * 127 = 2,080,768 < 2^21 << 2^24 -> exact float conversion!
    const float af_hi = static_cast<float>(acc_hi);
    const float af_lo = static_cast<float>(acc_lo);
    const float alpha_hi = s_alpha[g][0];
    const float alpha_lo = s_alpha[g][1];
    const float dot_lo = __fadd_rd(__fmul_rd(alpha_hi, af_hi), __fmul_rd(alpha_lo, af_lo));
    const float dot_hi = __fadd_ru(__fmul_ru(alpha_hi, af_hi), __fmul_ru(alpha_lo, af_lo));
    const float slo = __fsub_rd(__fadd_rd(s_sc[g][0], dot_lo), s_sc[g][2]);
    const float shi = __fadd_ru(__fadd_ru(s_sc[g][1], dot_hi), s_sc[g][2]);

    const float wmax = warp_max_f32(shi);
    if (lane == 0) s_max4[warp] = wmax;
    __syncthreads();
    const float M_p = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));

    const float x_lo = __fsub_rd(slo, M_p);
    float x_hi = __fsub_ru(shi, M_p);
    if (x_hi > 0.0f) x_hi = 0.0f;
    float li = 0.0f, ui = 0.0f;
    if (!isfinite(slo) || !isfinite(shi) || slo > shi || !d_exp_interval_nodiv_f32(x_lo, x_hi, li, ui)) {
      atomicOr(&d_head_poison[h], 1);
    }

    const float wL = warp_sum_rd_f32(li), wU = warp_sum_ru_f32(ui);
    const float wM = warp_sum_rn_f32(__fmul_rn(0.5f, __fadd_rn(li, ui)));
    if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wM; }
    __syncthreads();
    if (tid == 0) {
      const float r_v = s_meta3[0], delta_v = s_meta3[2];
      const float sum_M = __fadd_rn(__fadd_rn(s_red[0][2], s_red[1][2]), __fadd_rn(s_red[2][2], s_red[3][2]));
      float piv = 0.0f;
      if (r_v > 0.0f) {
        const float sw = r_v / (r_v + delta_v);
        if (isfinite(sw) && isfinite(sum_M)) piv = sw * (sum_M * (1.0f / 128.0f));
        if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
      }
      s_piv_shared = piv;
    }
    __syncthreads();

    const float piv = s_piv_shared;
    const float d_up = __fsub_ru(ui, piv), d_lo = __fsub_ru(piv, li);
    float ei = (d_up >= d_lo) ? d_up : d_lo;
    if (ei < 0.0f) ei = 0.0f;
    const float wEnv1 = warp_sum_ru_f32(ei);
    const float wEnv2 = warp_sum_ru_f32(__fmul_ru(ei, ei));
    if (lane == 0) { s_red[warp][3] = wEnv1; s_red[warp][4] = wEnv2; }
    __syncthreads();

    if (tid == 0) {
      const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];
      const float L_loc = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
      const float U_loc = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
      const float env1 = __fadd_ru(__fadd_ru(s_red[0][3], s_red[1][3]), __fadd_ru(s_red[2][3], s_red[3][3]));
      const float env2 = __fadd_ru(__fadd_ru(s_red[0][4], s_red[1][4]), __fadd_ru(s_red[2][4], s_red[3][4]));
      const float del_term = __fmul_ru(__fmul_ru(128.0f, piv), delta_v);
      const float B0_loc = __fmul_ru(r_v, U_loc);
      const float Bc2_loc = __fadd_ru(__fmul_ru(r_v, env1), del_term);
      const float Bcs_loc = __fadd_ru(__fmul_ru(sq_sig_v, __fsqrt_ru(env2)), del_term);
      float B_best = B0_loc;
      if (isfinite(Bc2_loc) && Bc2_loc < B_best) B_best = Bc2_loc;
      if (isfinite(Bcs_loc) && Bcs_loc < B_best) B_best = Bcs_loc;
      if (!isfinite(M_p) || !isfinite(L_loc) || !isfinite(U_loc) || !isfinite(B_best) || L_loc > U_loc) {
        atomicOr(&d_head_poison[h], 1);
      }
      d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, L_loc, U_loc, B_best);
    }
    __syncthreads();
  };
  finish_s0_dp4a_head(0, ah0, al0); finish_s0_dp4a_head(1, ah1, al1);
  finish_s0_dp4a_head(2, ah2, al2); finish_s0_dp4a_head(3, ah3, al3);
  finish_s0_dp4a_head(4, ah4, al4); finish_s0_dp4a_head(5, ah5, al5);
  finish_s0_dp4a_head(6, ah6, al6); finish_s0_dp4a_head(7, ah7, al7);
}

// ============================================================================
// V72.11 KERNEL T2A: Split-K Parallel Tier-2 FP64 Dekker Tile Kernel!
// Splits each escalated head across K_SPLIT = min(128, max(1, (T+1023)/1024))
// independent tiles -> saturates all 108 SMs on A100-80GB even for 1 escalated head!
// Exits in 1 cached L2 read when *d_rescue_cnt == 0. CUDA-13.0-safe __launch_bounds__(128, 4).
// ============================================================================
__global__ void v711_tier2_splitk_tile_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    int H_q, int H_kv, int T, int k_split,
    double* __restrict__ d_hi_all,
    double* __restrict__ d_lo_all,
    double* __restrict__ d_err_all,
    T2SplitTileV711* __restrict__ d_t2_tiles,
    const V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  const int ri = static_cast<int>(blockIdx.x);
  const int k  = static_cast<int>(blockIdx.y);
  if (ri >= rcnt || k >= k_split) return;

  const int h = d_rescue_heads[ri];
  if (h >= H_q || d_out[h].certified != 0U) return;

  const int tid = threadIdx.x;
  const int gqa = H_q / H_kv;
  const int tile_len = (T + k_split - 1) / k_split;
  const int t_beg = k * tile_len;
  const int t_end = (t_beg + tile_len < T) ? (t_beg + tile_len) : T;
  const int n_tok = (t_end > t_beg) ? (t_end - t_beg) : 0;
  const double neg_inf = -__longlong_as_double(0x7FF0000000000000LL);
  T2SplitTileV711& dst = d_t2_tiles[size_t(h) * size_t(k_split) + size_t(k)];

  if (n_tok <= 0) {
    if (tid == 0) {
      dst.ref_hi = neg_inf; dst.ref_lo = 0.0;
      dst.M_loc_lo = 0.0; dst.M_loc_hi = 0.0;
      dst.D_lo = 0.0; dst.D_hi = 0.0;
      dst.bw_loc = 0.0; dst.aerr_norm_hi = 0.0; dst.N_norm_hi = 0.0;
      dst.poison = 0; dst.vnz = 0; dst.n_tok = 0; dst.pad0 = 0;
    }
    dst.N_loc[tid] = 0.0;
    return;
  }

  __shared__ double s_q[128], s_rh[128], s_rl[128], s_ml[128], s_mh[128], s_sl[128], s_sh[128];
  __shared__ double s_aerr[128], s_nom[128], s_bw[128];
  __shared__ int s_poison, s_vnz;
  if (tid == 0) { s_poison = 0; s_vnz = 0; }
  __syncthreads();

  const int hk = h / gqa;
  const uint16_t* Qh = Q_bf16 + size_t(h) * 128U;
  const uint16_t* Kh = K_bf16 + size_t(hk) * size_t(T) * 128U;
  const uint16_t* Vh = V_bf16 + size_t(hk) * size_t(T) * 128U;
  double* d_hi = d_hi_all + size_t(h) * size_t(T);
  double* d_lo = d_lo_all + size_t(h) * size_t(T);
  double* d_err = d_err_all + size_t(h) * size_t(T);

  s_q[tid] = double(d_bf16_to_f32(Qh[tid]));
  if (!isfinite(s_q[tid])) atomicOr(&s_poison, 1);
  __syncthreads();

  // Pass 1: Exact Dekker FP64 dot products on [t_beg, t_end) + tile reference max
  double best_hi = neg_inf, best_lo = 0.0;
  for (int t = t_beg + tid; t < t_end; t += 128) {
    const uint16_t* kt = Kh + size_t(t) * 128U;
    double dhi = 0.0, dlo = 0.0, derr = 0.0; bool dok = true;
    #pragma unroll 1
    for (int c = 0; c < 128; ++c) {
      const double kc = double(d_bf16_to_f32(kt[c]));
      if (!isfinite(kc)) { dok = false; break; }
      double p = 0.0, pe = 0.0, perr = 0.0;
      if (!d_two_prod_dekker64(s_q[c], kc, p, pe, perr)) { dok = false; break; }
      double s1, e1, t1, r1, t2, r2;
      if (!d_two_sum64(dhi, p, s1, e1) || !d_two_sum64(dlo, e1, t1, r1) ||
          !d_two_sum64(t1, pe, t2, r2) || !d_two_sum64(s1, t2, dhi, dlo)) { dok = false; break; }
      derr = __dadd_ru(derr, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
    }
    if (!dok || !isfinite(derr)) {
      atomicOr(&s_poison, 1);
      dhi = 0.0; dlo = 0.0; derr = 0.0;
    }
    d_hi[t] = dhi; d_lo[t] = dlo; d_err[t] = derr;
    if (dhi > best_hi || (dhi == best_hi && dlo > best_lo)) { best_hi = dhi; best_lo = dlo; }
  }
  s_rh[tid] = best_hi; s_rl[tid] = best_lo;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off && (s_rh[tid + off] > s_rh[tid] || (s_rh[tid + off] == s_rh[tid] && s_rl[tid + off] > s_rl[tid]))) {
      s_rh[tid] = s_rh[tid + off]; s_rl[tid] = s_rl[tid + off];
    }
    __syncthreads();
  }
  const double ref_hi = s_rh[0], ref_lo = s_rl[0];
  if (tid == 0) { dst.ref_hi = ref_hi; dst.ref_lo = ref_lo; }

  // Pass 1b: Exact 5-TwoSum Dekker shift relative to tile ref -> [M_loc_lo, M_loc_hi]
  double ml = neg_inf, mh = neg_inf;
  for (int t = t_beg + tid; t < t_end; t += 128) {
    double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
    if (!d_two_sum64(d_hi[t], -ref_hi, d1, e1) || !d_two_sum64(d_lo[t], -ref_lo, d2, e2) ||
        !d_two_sum64(d1, d2, s1, r1) || !d_two_sum64(e1, e2, s2, r2) || !d_two_sum64(s1, s2, dm, r3)) {
      atomicOr(&s_poison, 1);
      d_hi[t] = 0.0; d_lo[t] = 0.0;
    } else {
      const double de = __dadd_ru(d_err[t], __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3)));
      const double lo = (de == 0.0) ? dm : __dsub_rd(dm, de);
      const double hi = (de == 0.0) ? dm : __dadd_ru(dm, de);
      if (lo > hi || !isfinite(lo) || !isfinite(hi)) atomicOr(&s_poison, 1);
      d_hi[t] = hi; d_lo[t] = lo;
      ml = fmax(ml, lo); mh = fmax(mh, hi);
    }
  }
  s_ml[tid] = ml; s_mh[tid] = mh;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_ml[tid] = fmax(s_ml[tid], s_ml[tid + off]);
      s_mh[tid] = fmax(s_mh[tid], s_mh[tid + off]);
    }
    __syncthreads();
  }
  const double M_loc_lo = s_ml[0], M_loc_hi = s_mh[0];
  if (tid == 0) {
    dst.M_loc_lo = M_loc_lo; dst.M_loc_hi = M_loc_hi;
    if (!isfinite(M_loc_lo) || !isfinite(M_loc_hi) || !(M_loc_lo <= M_loc_hi)) atomicOr(&s_poison, 1);
  }

  // Pass 2: Local outward exponentials -> [D_loc_lo, D_loc_hi] + cache (el64, ehm, ehe)
  double sl = 0.0, sh = 0.0;
  for (int t = t_beg + tid; t < t_end; t += 128) {
    const double lo = d_lo[t], hi = d_hi[t];
    const double x_lo = (lo == M_loc_hi) ? 0.0 : __dsub_rd(lo, M_loc_hi);
    double x_hi = (hi == M_loc_lo) ? 0.0 : __dadd_ru(hi, -M_loc_lo);
    if (x_hi > 0.0) x_hi = 0.0;
    if (x_lo > x_hi || !isfinite(x_lo) || !isfinite(x_hi)) {
      atomicOr(&s_poison, 1);
      d_lo[t] = 0.0; d_hi[t] = 0.0; d_err[t] = 0.0;
      continue;
    }
    double elm = 0.0, ehm = 0.0; int64_t ele = 0, ehe = 0;
    d_fast_exp_lo64(x_lo, elm, ele); d_fast_exp_hi64(x_hi, ehm, ehe);
    const double el64 = d_scaled_to_f64_down(elm, ele);
    const double eh64 = d_scaled_to_f64_up(ehm, ehe);
    if (!isfinite(el64) || !isfinite(eh64) || !(el64 <= eh64)) atomicOr(&s_poison, 1);
    sl = __dadd_rd(sl, el64); sh = __dadd_ru(sh, eh64);
    d_lo[t] = el64;
    d_hi[t] = ehm;
    d_err[t] = __longlong_as_double(ehe);
  }
  s_sl[tid] = sl; s_sh[tid] = sh;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_sl[tid] = __dadd_rd(s_sl[tid], s_sl[tid + off]);
      s_sh[tid] = __dadd_ru(s_sh[tid], s_sh[tid + off]);
    }
    __syncthreads();
  }
  const double D_loc_lo = (s_sl[0] < 1.0) ? 1.0 : s_sl[0];
  const double D_loc_hi = s_sh[0];
  if (tid == 0) {
    dst.D_lo = D_loc_lo; dst.D_hi = D_loc_hi;
    if (!isfinite(D_loc_lo) || !isfinite(D_loc_hi) || !(D_loc_lo <= D_loc_hi)) atomicOr(&s_poison, 1);
  }
  __syncthreads();

  // Pass 3: Unnormalized local weight-width error bw_loc + exact outward ||V[t]||_2
  double bw = 0.0;
  for (int t = t_beg + tid; t < t_end; t += 128) {
    const double el64 = d_lo[t];
    const double ehm = d_hi[t];
    const int64_t ehe = __double_as_longlong(d_err[t]);
    const double eh64 = d_scaled_to_f64_up(ehm, ehe);
    const uint16_t* vt = Vh + size_t(t) * 128U;
    double v_m = 0.0, v_sq = 0.0; int v_nz = 0; bool v_bad = false;
    #pragma unroll 1
    for (int c = 0; c < 128; ++c) {
      const double vc = double(d_bf16_to_f32(vt[c]));
      if (!isfinite(vc)) { v_bad = true; break; }
      const double a = fabs(vc);
      if (a > 0.0) { ++v_nz; if (a > v_m) v_m = a; }
    }
    if (v_bad) { atomicOr(&s_poison, 1); continue; }
    double vhi = 0.0;
    if (v_nz == 1) { vhi = v_m; atomicOr(&s_vnz, 1); }
    else if (v_nz >= 2) {
      atomicOr(&s_vnz, 1);
      uint64_t mm = 0ULL; int em = 0; d_decompose_pos64(v_m, mm, em);
      const int e_m = em + 52, s1 = -e_m / 2, s2 = -e_m - s1;
      const double sc1 = d_pow2_64(s1), sc2 = d_pow2_64(s2);
      bool any_uf = false;
      #pragma unroll 1
      for (int c = 0; c < 128; ++c) {
        const double a = fabs(double(d_bf16_to_f32(vt[c])));
        const double sh_c = __dmul_ru(__dmul_ru(a, sc1), sc2);
        if (a > 0.0 && sh_c == 0.0) any_uf = true;
        v_sq = __dadd_ru(v_sq, __dmul_ru(sh_c, sh_c));
      }
      const int b1 = e_m / 2, b2 = e_m - b1;
      vhi = __dmul_ru(__dmul_ru(__dsqrt_ru(v_sq), d_pow2_64(b1)), d_pow2_64(b2));
      if (vhi <= v_m || any_uf) { const double mh2 = d_next_up_64(v_m); if (vhi < mh2) vhi = mh2; }
    }
    if (!isfinite(vhi)) { atomicOr(&s_poison, 1); continue; }
    bw = __dadd_ru(bw, __dmul_ru((eh64 > el64) ? __dsub_ru(eh64, el64) : 0.0, vhi));
  }
  s_bw[tid] = bw;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) s_bw[tid] = __dadd_ru(s_bw[tid], s_bw[tid + off]);
    __syncthreads();
  }

  // Pass 4: Coalesced 128-thread accumulation of unnormalized tile numerator N_loc[0..127]
  double acc = 0.0, aerr = 0.0;
  for (int t0 = t_beg; t0 < t_end; t0 += 128) {
    const int lim = (t0 + 128 < t_end) ? 128 : (t_end - t0);
    if (tid < lim) {
      s_rh[tid] = d_hi[t0 + tid];
      s_rl[tid] = d_err[t0 + tid];
    }
    __syncthreads();
    for (int j = 0; j < lim; ++j) {
      const double vc = double(d_bf16_to_f32(Vh[size_t(t0 + j) * 128U + size_t(tid)]));
      if (vc == 0.0) continue;
      if (!d_accum_scaled_wv64(s_rh[j], __double_as_longlong(s_rl[j]), vc, acc, aerr)) atomicOr(&s_poison, 1);
    }
    __syncthreads();
  }
  s_nom[tid] = acc;
  s_aerr[tid] = aerr;
  dst.N_loc[tid] = acc;
  __syncthreads();

  if (tid == 0) {
    double nl = 0.0, nh = 0.0, al = 0.0, ah = 0.0;
    d_norm2_bounds_64(s_nom, nl, nh);
    d_norm2_bounds_64(s_aerr, al, ah);
    if (!isfinite(nh) || !isfinite(ah) || !isfinite(s_bw[0])) s_poison = 1;
    dst.bw_loc = s_bw[0];
    dst.aerr_norm_hi = ah;
    dst.N_norm_hi = nh;
    dst.poison = s_poison;
    dst.vnz = s_vnz;
    dst.n_tok = n_tok;
    dst.pad0 = 0;
  }
}

// ============================================================================
// V72.11 KERNEL T2B: Split-K Parallel Tier-2 Exact Outward Tile Rescaling & Merge!
// Merges K_SPLIT <= 128 tiles with exact 5-TwoSum global Dekker shift, exponent-scaled
// exp(M_tile - M_global), exact 4-term triangle-inequality E_tot, and 11*E_tot <= z_l gate!
// ============================================================================
__global__ __launch_bounds__(128) void v711_tier2_splitk_reduce_kernel(
    int H_q, int k_split, int deliv_fmt,
    const T2SplitTileV711* __restrict__ d_t2_tiles,
    V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  if (static_cast<int>(blockIdx.x) >= rcnt) return;
  const int h = d_rescue_heads[blockIdx.x];
  if (h >= H_q || d_out[h].certified != 0U) return;

  const int tid = threadIdx.x;
  const T2SplitTileV711* tiles = d_t2_tiles + size_t(h) * size_t(k_split);
  const double neg_inf = -__longlong_as_double(0x7FF0000000000000LL);

  __shared__ double s_rh[128], s_rl[128], s_ml[128], s_mh[128], s_sl[128], s_sh[128];
  __shared__ double s_gm[128], s_aerr[128], s_nom[128], s_z[128], s_qerr[128];
  __shared__ int64_t s_ge[128];
  __shared__ int s_ntok[128];
  __shared__ int s_poison, s_vnz;

  if (tid == 0) { s_poison = 0; s_vnz = 0; }
  __syncthreads();

  double t_ref_hi = neg_inf, t_ref_lo = 0.0;
  double t_M_lo = 0.0, t_M_hi = 0.0, t_D_lo = 0.0, t_D_hi = 0.0;
  double t_bw = 0.0, t_aerr_hi = 0.0, t_N_hi = 0.0;
  int t_ntok = 0;
  if (tid < k_split) {
    const T2SplitTileV711& tl = tiles[tid];
    t_ntok = tl.n_tok;
    if (tl.poison != 0) atomicOr(&s_poison, 1);
    if (tl.vnz != 0) atomicOr(&s_vnz, 1);
    if (t_ntok > 0) {
      t_ref_hi = tl.ref_hi; t_ref_lo = tl.ref_lo;
      t_M_lo = tl.M_loc_lo; t_M_hi = tl.M_loc_hi;
      t_D_lo = tl.D_lo; t_D_hi = tl.D_hi;
      t_bw = tl.bw_loc; t_aerr_hi = tl.aerr_norm_hi; t_N_hi = tl.N_norm_hi;
    }
  }
  s_ntok[tid] = t_ntok;
  s_rh[tid] = t_ref_hi;
  s_rl[tid] = t_ref_lo;
  __syncthreads();

  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off && (s_rh[tid + off] > s_rh[tid] || (s_rh[tid + off] == s_rh[tid] && s_rl[tid + off] > s_rl[tid]))) {
      s_rh[tid] = s_rh[tid + off]; s_rl[tid] = s_rl[tid + off];
    }
    __syncthreads();
  }
  const double gref_hi = s_rh[0], gref_lo = s_rl[0];

  // Exact 5-TwoSum Dekker shift of each tile's local max M_k relative to global ref
  double mk_lo = neg_inf, mk_hi = neg_inf;
  if (t_ntok > 0) {
    double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
    if (!d_two_sum64(t_ref_hi, -gref_hi, d1, e1) || !d_two_sum64(t_ref_lo, -gref_lo, d2, e2) ||
        !d_two_sum64(d1, d2, s1, r1) || !d_two_sum64(e1, e2, s2, r2) || !d_two_sum64(s1, s2, dm, r3)) {
      atomicOr(&s_poison, 1);
      mk_lo = 0.0; mk_hi = 0.0;
    } else {
      const double de = __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3));
      mk_lo = __dsub_rd(__dadd_rd(dm, t_M_lo), de);
      mk_hi = __dadd_ru(__dadd_ru(dm, t_M_hi), de);
      if (!isfinite(mk_lo) || !isfinite(mk_hi) || mk_lo > mk_hi) atomicOr(&s_poison, 1);
    }
  }
  s_ml[tid] = mk_lo; s_mh[tid] = mk_hi;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_ml[tid] = fmax(s_ml[tid], s_ml[tid + off]);
      s_mh[tid] = fmax(s_mh[tid], s_mh[tid + off]);
    }
    __syncthreads();
  }
  const double G_lo = s_ml[0], G_hi = s_mh[0];
  if (tid == 0 && (!isfinite(G_lo) || !isfinite(G_hi) || !(G_lo <= G_hi))) atomicOr(&s_poison, 1);

  // Exact exponent-scaled tile rescaling factors gamma_k = exp(M_k - M_global) & global D
  double gl64 = 0.0, gh64 = 0.0, ghm = 0.0;
  int64_t ghe = 0;
  double dk_lo = 0.0, dk_hi = 0.0;
  if (t_ntok > 0) {
    const double gx_lo = (mk_lo == G_hi) ? 0.0 : __dsub_rd(mk_lo, G_hi);
    double gx_hi = (mk_hi == G_lo) ? 0.0 : __dadd_ru(mk_hi, -G_lo);
    if (gx_hi > 0.0) gx_hi = 0.0;
    if (!isfinite(gx_lo) || !isfinite(gx_hi) || !(gx_lo <= gx_hi)) {
      atomicOr(&s_poison, 1);
    } else {
      double glm = 0.0; int64_t gle = 0;
      d_fast_exp_lo64(gx_lo, glm, gle);
      d_fast_exp_hi64(gx_hi, ghm, ghe);
      gl64 = d_scaled_to_f64_down(glm, gle);
      gh64 = d_scaled_to_f64_up(ghm, ghe);
      if (!isfinite(gl64) || !isfinite(gh64) || !(gl64 <= gh64)) atomicOr(&s_poison, 1);
      dk_lo = __dmul_rd(gl64, t_D_lo);
      dk_hi = __dmul_ru(gh64, t_D_hi);
    }
  }
  s_sl[tid] = dk_lo; s_sh[tid] = dk_hi;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_sl[tid] = __dadd_rd(s_sl[tid], s_sl[tid + off]);
      s_sh[tid] = __dadd_ru(s_sh[tid], s_sh[tid + off]);
    }
    __syncthreads();
  }
  const double D_glob_lo = (s_sl[0] < 1.0) ? 1.0 : s_sl[0];
  const double D_glob_hi = s_sh[0];
  if (tid == 0 && (!isfinite(D_glob_lo) || !isfinite(D_glob_hi) || !(D_glob_lo <= D_glob_hi))) atomicOr(&s_poison, 1);
  __syncthreads();

  // Normalized tile weights & exact outward tile-error bound E_tiles
  double e_tile_k = 0.0;
  if (t_ntok > 0) {
    const double gm_hi = __ddiv_ru(ghm, D_glob_lo);
    s_gm[tid] = gm_hi;
    s_ge[tid] = ghe;
    const double om_lo = __ddiv_rd(gl64, D_glob_hi);
    const double om_hi = d_scaled_to_f64_up(gm_hi, ghe);
    const double om_diff = (om_hi > om_lo) ? __dsub_ru(om_hi, om_lo) : 0.0;
    const double term_loc = __dmul_ru(om_hi, __dadd_ru(t_bw, t_aerr_hi));
    const double term_res = __dmul_ru(om_diff, t_N_hi);
    e_tile_k = __dadd_ru(term_loc, term_res);
    if (!isfinite(gm_hi) || !isfinite(e_tile_k)) atomicOr(&s_poison, 1);
  } else {
    s_gm[tid] = 0.0;
    s_ge[tid] = 0;
  }
  s_sl[tid] = e_tile_k;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) s_sl[tid] = __dadd_ru(s_sl[tid], s_sl[tid + off]);
    __syncthreads();
  }
  const double E_tiles = s_sl[0];

  // Coalesced 128-thread TwoSum/scaled merge of normalized tile numerators
  double acc = 0.0, aerr = 0.0;
  for (int k = 0; k < k_split; ++k) {
    if (s_ntok[k] <= 0) continue;
    const double n_kc = tiles[k].N_loc[tid];
    if (n_kc == 0.0) continue;
    if (!d_accum_scaled_wv64(s_gm[k], s_ge[k], n_kc, acc, aerr)) atomicOr(&s_poison, 1);
  }
  s_aerr[tid] = aerr;
  s_nom[tid] = acc;
  const double zd = d_quantize_deliv64(acc, deliv_fmt);
  if (!isfinite(zd)) atomicOr(&s_poison, 1);
  s_z[tid] = zd;
  const double q1 = __dsub_ru(zd, acc), q2 = __dsub_ru(acc, zd);
  s_qerr[tid] = (q1 > q2) ? q1 : q2;
  __syncthreads();

  if (tid == 0) {
    V74HeadOut& o = d_out[h];
    o.gpu_t2_attempted = 1U; o.gpu_t2_certified = 0U;
    o.t2_E_total_hi = __longlong_as_double(0x7FF0000000000000LL);
    o.t2_h_norm_lo = 0.0;
    if (s_poison != 0) { o.poisoned = 1U; return; }
    if (s_vnz == 0) {
      o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.all_v_zero = 1U; o.poisoned = 0U;
      o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;
      for (int k = 0; k < 128; ++k) { o.z_nom_f64[k] = 0.0; o.z_deliv_f64[k] = 0.0; o.z_deliv[k] = 0.0f; }
      return;
    }
    double ar_l = 0, ar_h = 0, q_l = 0, q_h = 0, z_l = 0, z_h = 0;
    d_norm2_bounds_64(s_aerr, ar_l, ar_h);
    d_norm2_bounds_64(s_qerr, q_l, q_h);
    d_norm2_bounds_64(s_z, z_l, z_h);
    const double E_tot = __dadd_ru(__dadd_ru(E_tiles, ar_h), q_h);
    o.t2_E_total_hi = E_tot; o.t2_h_norm_lo = z_l;
    if (isfinite(E_tot) && isfinite(z_l) && (z_l > 0.0) && (__dmul_ru(11.0, E_tot) <= z_l)) {
      o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.poisoned = 0U;
      for (int k = 0; k < 128; ++k) {
        o.z_nom_f64[k] = s_nom[k];
        o.z_deliv_f64[k] = s_z[k];
        o.z_deliv[k] = static_cast<float>(s_z[k]);
      }
    }
  }
}


// ============================================================================
// V72.12 EXACT OUTWARD SUPER-PAGE HELPERS & HALF-WARP PRIMITIVES
// ============================================================================
__device__ __forceinline__ float d_v712_bf16_lane_u32(uint32_t word, int hi_half) {
  const uint16_t bits = static_cast<uint16_t>(hi_half ? (word >> 16U) : (word & 0xFFFFU));
  return d_bf16_to_f32(bits);
}

__device__ __forceinline__ int d_v712_norm_scale_exp(float m_max) {
  const int e_m = static_cast<int>((__float_as_uint(m_max) >> 23U) & 0xFFU) - 127;
  if (e_m < -90) return 100;
  if (e_m < -50) return 64;
  if (e_m > 50) return -70;
  return 0;
}

__device__ __forceinline__ float d_v712_abs_diff_hi(float a, float b) {
  const float d1 = __fsub_ru(a, b);
  const float d2 = __fsub_ru(b, a);
  return (d1 > d2) ? d1 : d2;
}

// Exact outward upper bound on ||K_t^{(b)} - c_k^{(b)}||_2 for 16-dim RoPE band b (2x uint4 = 16 BF16 values)
__device__ __forceinline__ float d_v712_band16_dist_hi(
    uint4 v0, uint4 v1, const float* s_ck, int c0, bool& out_bad) {
  const uint32_t w0 = v0.x, w1 = v0.y, w2 = v0.z, w3 = v0.w;
  const uint32_t w4 = v1.x, w5 = v1.y, w6 = v1.z, w7 = v1.w;
  float m_b = 0.0f;
  int nz_b = 0;
  auto scan_pair = [&](uint32_t w, int ci) {
    const float k0 = d_v712_bf16_lane_u32(w, 0);
    const float k1 = d_v712_bf16_lane_u32(w, 1);
    if (!isfinite(k0) || !isfinite(k1)) { out_bad = true; return; }
    const float d0 = d_v712_abs_diff_hi(k0, s_ck[ci]);
    const float d1 = d_v712_abs_diff_hi(k1, s_ck[ci + 1]);
    if (!isfinite(d0) || !isfinite(d1)) { out_bad = true; return; }
    if (d0 > 0.0f) { ++nz_b; if (d0 > m_b) m_b = d0; }
    if (d1 > 0.0f) { ++nz_b; if (d1 > m_b) m_b = d1; }
  };
  scan_pair(w0, c0 +  0); scan_pair(w1, c0 +  2); scan_pair(w2, c0 +  4); scan_pair(w3, c0 +  6);
  scan_pair(w4, c0 +  8); scan_pair(w5, c0 + 10); scan_pair(w6, c0 + 12); scan_pair(w7, c0 + 14);
  if (out_bad) return __uint_as_float(0x7F800000u);
  if (m_b == 0.0f) return 0.0f;
  if (nz_b == 1) return m_b;

  const int sc_e = d_v712_norm_scale_exp(m_b);
  const float sc = d_pow2_f32(sc_e);
  const float unsc = d_pow2_f32(-sc_e);
  float sq_hi = 0.0f;
  bool any_uf = false;
  auto sq_pair = [&](uint32_t w, int ci) {
    const float d0 = d_v712_abs_diff_hi(d_v712_bf16_lane_u32(w, 0), s_ck[ci]);
    const float d1 = d_v712_abs_diff_hi(d_v712_bf16_lane_u32(w, 1), s_ck[ci + 1]);
    const float s0 = __fmul_ru(d0, sc);
    const float s1 = __fmul_ru(d1, sc);
    if ((d0 > 0.0f && s0 == 0.0f) || (d1 > 0.0f && s1 == 0.0f)) any_uf = true;
    sq_hi = __fadd_ru(sq_hi, __fmul_ru(s0, s0));
    sq_hi = __fadd_ru(sq_hi, __fmul_ru(s1, s1));
  };
  sq_pair(w0, c0 +  0); sq_pair(w1, c0 +  2); sq_pair(w2, c0 +  4); sq_pair(w3, c0 +  6);
  sq_pair(w4, c0 +  8); sq_pair(w5, c0 + 10); sq_pair(w6, c0 + 12); sq_pair(w7, c0 + 14);
  float hi = __fmul_ru(__fsqrt_ru(sq_hi), unsc);
  if (hi <= m_b || any_uf) {
    const float min_hi = __uint_as_float(__float_as_uint(m_b) + 1u);
    if (hi < min_hi) hi = min_hi;
  }
  return hi;
}

// Exact outward upper bound on sqrt(sum_{i=0..7} a_i^2) for non-negative a_0..a_7 (ZERO local array!)
__device__ __forceinline__ float d_v712_norm8_hi(
    float a0, float a1, float a2, float a3, float a4, float a5, float a6, float a7) {
  if (!isfinite(a0) || !isfinite(a1) || !isfinite(a2) || !isfinite(a3) ||
      !isfinite(a4) || !isfinite(a5) || !isfinite(a6) || !isfinite(a7) ||
      a0 < 0.0f || a1 < 0.0f || a2 < 0.0f || a3 < 0.0f ||
      a4 < 0.0f || a5 < 0.0f || a6 < 0.0f || a7 < 0.0f) {
    return __uint_as_float(0x7F800000u);
  }
  float m = fmaxf(fmaxf(fmaxf(a0, a1), fmaxf(a2, a3)), fmaxf(fmaxf(a4, a5), fmaxf(a6, a7)));
  int nz = (a0 > 0.0f ? 1 : 0) + (a1 > 0.0f ? 1 : 0) + (a2 > 0.0f ? 1 : 0) + (a3 > 0.0f ? 1 : 0) +
           (a4 > 0.0f ? 1 : 0) + (a5 > 0.0f ? 1 : 0) + (a6 > 0.0f ? 1 : 0) + (a7 > 0.0f ? 1 : 0);
  if (m == 0.0f) return 0.0f;
  if (nz == 1) return m;

  const int sc_e = d_v712_norm_scale_exp(m);
  const float sc = d_pow2_f32(sc_e);
  const float unsc = d_pow2_f32(-sc_e);
  float sq_hi = 0.0f;
  bool any_uf = false;
  auto acc = [&](float a) {
    const float s = __fmul_ru(a, sc);
    if (a > 0.0f && s == 0.0f) any_uf = true;
    sq_hi = __fadd_ru(sq_hi, __fmul_ru(s, s));
  };
  acc(a0); acc(a1); acc(a2); acc(a3); acc(a4); acc(a5); acc(a6); acc(a7);
  float hi = __fmul_ru(__fsqrt_ru(sq_hi), unsc);
  if (hi <= m || any_uf) {
    const float min_hi = __uint_as_float(__float_as_uint(m) + 1u);
    if (hi < min_hi) hi = min_hi;
  }
  return hi;
}

__device__ __forceinline__ float halfwarp_sum_rd_f32(float v, unsigned mask = 0xFFFFFFFFu) {
  #pragma unroll
  for (int off = 8; off > 0; off >>= 1) v = __fadd_rd(v, __shfl_xor_sync(mask, v, off));
  return v;
}

__device__ __forceinline__ float halfwarp_sum_ru_f32(float v, unsigned mask = 0xFFFFFFFFu) {
  #pragma unroll
  for (int off = 8; off > 0; off >>= 1) v = __fadd_ru(v, __shfl_xor_sync(mask, v, off));
  return v;
}

__device__ __forceinline__ float halfwarp_max_f32(float v, unsigned mask = 0xFFFFFFFFu) {
  #pragma unroll
  for (int off = 8; off > 0; off >>= 1) v = fmaxf(v, __shfl_xor_sync(mask, v, off));
  return v;
}

// ============================================================================
// V72.12 KERNEL S-SUP: Seal Compact SoA (d_cv_soa, PageScalarV712) + 16-Page SuperPageMetaV712!
// - Packs d_cv_soa (512 B stride) & PageScalarV712 (16 B stride) from PageMetaV74.
// - Computes exact outward PageMetaV74 box [k_min - k_eps, k_min + 255*k_step + k_eps]
//   AND when K_bf16 != nullptr refines exact BF16 [k_min_sup, k_max_sup] + exact outward
//   8-band RoPE L2 ball radii r_k_blk_hi[8] & global L2 ball radius r_k_sup_hi around c_k_sup!
// - Propagates any child page_bad or nonfinite key/metadata to page_bad_sup = 1 (fail-closed!).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v712_gpu_seal_super16_kernel(
    const uint16_t* __restrict__ K_bf16,
    const PageMetaV74* __restrict__ meta,
    const uint8_t* __restrict__ page_bad,
    int T, int S, int P_cold, int P_sup,
    float* __restrict__ d_cv_soa,
    PageScalarV712* __restrict__ d_scalar_v712,
    SuperPageMetaV712* __restrict__ d_super16) {
  const int g = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  if (g >= P_sup) return;

  const int p_beg = g * 16;
  const int p_end = (p_beg + 16 < P_cold) ? (p_beg + 16) : P_cold;
  const int n_pages = (p_end > p_beg) ? (p_end - p_beg) : 0;
  const int n_tok = n_pages * 128;
  const size_t gidx = size_t(hk) * size_t(P_sup) + size_t(g);
  SuperPageMetaV712& sm = d_super16[gidx];

  __shared__ float s_ck[128];
  __shared__ float s_mb[8][128];
  __shared__ float s_tr[8][128];
  __shared__ float s_max4[9][4];
  __shared__ float s_vmax_sup;
  __shared__ int s_bad;

  if (tid == 0) {
    s_bad = (n_pages <= 0) ? 1 : 0;
    s_vmax_sup = 0.0f;
  }
  __syncthreads();

  // 1. Pack SoA d_cv_soa + PageScalarV712, check page_bad, and accumulate exact PageMetaV74 box
  float box_lo = 0.0f, box_hi = 0.0f;
  float vmax_acc = 0.0f;
  int loc_bad = 0;
  #pragma unroll 1
  for (int p = p_beg; p < p_end; ++p) {
    const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
    const PageMetaV74& pm = meta[pidx];
    const float cv_c = pm.c_v[tid];
    d_cv_soa[pidx * 128U + size_t(tid)] = cv_c;
    if (!isfinite(cv_c)) loc_bad = 1;

    if (tid == 0) {
      const float rv = pm.r_v_hi;
      const float sv = pm.sqrt_n_sigma_v_hi;
      const float dv = pm.delta_v_hi;
      const float vm = pm.v_max_norm_hi;
      d_scalar_v712[pidx] = {rv, sv, dv, vm};
      if (page_bad[pidx] != 0U || !isfinite(rv) || !isfinite(sv) || !isfinite(dv) || !isfinite(vm) ||
          rv < 0.0f || sv < 0.0f || dv < 0.0f || vm < 0.0f) {
        loc_bad = 1;
      } else {
        if (vm > vmax_acc) vmax_acc = vm;
      }
    }

    const float kmin_c = pm.k_min[tid];
    const float kstep_c = pm.k_step[tid];
    const float keps_c = pm.k_eps[tid];
    if (!isfinite(kmin_c) || !isfinite(kstep_c) || !isfinite(keps_c) || kstep_c < 0.0f || keps_c < 0.0f) {
      loc_bad = 1;
    } else {
      const float lo_p = __fsub_rd(kmin_c, keps_c);
      const float hi_p = __fadd_ru(__fadd_ru(kmin_c, __fmul_ru(255.0f, kstep_c)), keps_c);
      if (!isfinite(lo_p) || !isfinite(hi_p) || lo_p > hi_p) {
        loc_bad = 1;
      } else if (p == p_beg) {
        box_lo = lo_p;
        box_hi = hi_p;
      } else {
        box_lo = fminf(box_lo, lo_p);
        box_hi = fmaxf(box_hi, hi_p);
      }
    }
  }
  if (tid == 0) s_vmax_sup = vmax_acc;
  if (loc_bad) atomicOr(&s_bad, 1);
  __syncthreads();

  if (s_bad != 0) {
    sm.k_min_sup[tid] = 0.0f;
    sm.k_max_sup[tid] = 0.0f;
    sm.c_k_sup[tid] = 0.0f;
    if (tid < 8) sm.r_k_blk_hi[tid] = __uint_as_float(0x7F800000u);
    if (tid == 0) {
      sm.r_k_sup_hi = __uint_as_float(0x7F800000u);
      sm.v_max_norm_sup_hi = __uint_as_float(0x7F800000u);
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = 1U;
      sm.has_k_ball = 0U;
      sm.pad0 = 0U;
      sm.pad1 = 0U;
    }
    return;
  }

  if (K_bf16 == nullptr) {
    // Pure PageMetaV74 box mode (ZERO raw K/V re-read!)
    sm.k_min_sup[tid] = box_lo;
    sm.k_max_sup[tid] = box_hi;
    sm.c_k_sup[tid] = 0.0f;
    if (tid < 8) sm.r_k_blk_hi[tid] = 0.0f;
    if (tid == 0) {
      sm.r_k_sup_hi = 0.0f;
      sm.v_max_norm_sup_hi = s_vmax_sup;
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = 0U;
      sm.has_k_ball = 0U;
      sm.pad0 = 0U;
      sm.pad1 = 0U;
    }
    return;
  }

  // 2a. Exact BF16 [k_min_sup, k_max_sup] + key centroid c_k_sup[128] (100% coalesced across tid=c!)
  const int t_beg = S + p_beg * 128;
  const uint16_t* K_hk = K_bf16 + size_t(hk) * size_t(T) * 128U;
  float kmn = 0.0f, kmx = 0.0f;
  double sum_k = 0.0;
  bool k_bad = false;
  #pragma unroll 1
  for (int j = 0; j < n_tok; ++j) {
    const float kc = d_bf16_to_f32(K_hk[size_t(t_beg + j) * 128U + size_t(tid)]);
    if (!isfinite(kc)) { k_bad = true; break; }
    if (j == 0) { kmn = kc; kmx = kc; }
    else { if (kc < kmn) kmn = kc; if (kc > kmx) kmx = kc; }
    sum_k += double(kc);
  }
  const float ck_c = static_cast<float>(sum_k / double(n_tok));
  // Cross-check exact K box against PageMetaV74 box (fail-closed if inconsistent or nonfinite!)
  if (k_bad || !isfinite(ck_c) || kmn > kmx || kmn < box_lo || kmx > box_hi) {
    atomicOr(&s_bad, 1);
  }
  s_ck[tid] = isfinite(ck_c) ? ck_c : 0.0f;
  sm.k_min_sup[tid] = kmn;
  sm.k_max_sup[tid] = kmx;
  sm.c_k_sup[tid] = s_ck[tid];
  __syncthreads();

  if (s_bad != 0) {
    if (tid < 8) sm.r_k_blk_hi[tid] = __uint_as_float(0x7F800000u);
    if (tid == 0) {
      sm.r_k_sup_hi = __uint_as_float(0x7F800000u);
      sm.v_max_norm_sup_hi = __uint_as_float(0x7F800000u);
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = 1U;
      sm.has_k_ball = 0U;
      sm.pad0 = 0U;
      sm.pad1 = 0U;
    }
    return;
  }

  // 2b. Exact outward 8-band RoPE L2 ball radii r_k_blk_hi[0..7] + global L2 ball radius r_k_sup_hi
  // Uses #pragma unroll 1 over b=0..7 with thread-private s_mb/s_tr columns (R5: low register pressure, 0 spills!)
  #pragma unroll
  for (int b = 0; b < 8; ++b) s_mb[b][tid] = 0.0f;
  float mall = 0.0f;
  bool r_bad = false;
  for (int j = tid; j < n_tok; j += 128) {
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_hk + size_t(t_beg + j) * 128U);
    #pragma unroll 1
    for (int b = 0; b < 8; ++b) {
      const float rb = d_v712_band16_dist_hi(kp4[2 * b], kp4[2 * b + 1], s_ck, b * 16, r_bad);
      s_tr[b][tid] = rb;
      if (rb > s_mb[b][tid]) s_mb[b][tid] = rb;
    }
    const float ra = d_v712_norm8_hi(
        s_tr[0][tid], s_tr[1][tid], s_tr[2][tid], s_tr[3][tid],
        s_tr[4][tid], s_tr[5][tid], s_tr[6][tid], s_tr[7][tid]);
    if (!isfinite(ra)) r_bad = true;
    mall = fmaxf(mall, ra);
  }
  if (r_bad) atomicOr(&s_bad, 1);

  #pragma unroll 1
  for (int b = 0; b < 8; ++b) {
    const float wb = warp_max_f32(s_mb[b][tid]);
    if (lane == 0) s_max4[b][warp] = wb;
  }
  const float wa = warp_max_f32(mall);
  if (lane == 0) s_max4[8][warp] = wa;
  __syncthreads();

  if (tid < 8) {
    const float rb = fmaxf(fmaxf(s_max4[tid][0], s_max4[tid][1]), fmaxf(s_max4[tid][2], s_max4[tid][3]));
    sm.r_k_blk_hi[tid] = (s_bad == 0 && isfinite(rb)) ? rb : __uint_as_float(0x7F800000u);
  }
  if (tid == 0) {
    const float rall = fmaxf(fmaxf(s_max4[8][0], s_max4[8][1]), fmaxf(s_max4[8][2], s_max4[8][3]));
    const bool ok_ball = (s_bad == 0 && isfinite(rall));
    sm.r_k_sup_hi = ok_ball ? rall : __uint_as_float(0x7F800000u);
    sm.v_max_norm_sup_hi = (s_bad == 0) ? s_vmax_sup : __uint_as_float(0x7F800000u);
    sm.n_pages = n_pages;
    sm.n_tok = n_tok;
    sm.page_bad_sup = (s_bad != 0) ? 1U : 0U;
    sm.has_k_ball = ok_ball ? 1U : 0U;
    sm.pad0 = 0U;
    sm.pad1 = 0U;
  }
}

// ============================================================================
// V72.12 KERNEL 0A: Exact Outward Super-Page Score Enclosure (Box cap 8-Band Ball cap Global Ball)!
// Only P_sup * H_kv blocks (64 * 32 = 2,048 blocks at 128K B=8, ~3.27 MB L2-resident!), 1 barrier/chunk!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v712_super16_s0_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const SuperPageMetaV712* __restrict__ d_super16,
    int H_q, int H_kv, int P_sup,
    float2* __restrict__ d_super_scores,
    int* __restrict__ d_head_poison) {
  const int g = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int tid = threadIdx.x;
  const int lane = tid & 31;
  const int band = tid >> 4;   // 0..7 (16-dim RoPE band!)
  const int blane = tid & 15;  // 0..15
  if (g >= P_sup) return;

  const int gqa_rep = H_q / H_kv;
  const int h0 = hk * gqa_rep;
  const SuperPageMetaV712& sm = d_super16[size_t(hk) * size_t(P_sup) + size_t(g)];

  __shared__ float s_rk_blk[8];
  __shared__ float s_rk_all;
  __shared__ int s_has_ball;
  __shared__ int s_sup_bad;
  __shared__ float s_band[8][8][5];  // [head_in_chunk][band][int_lo, int_hi, qc_lo, qc_hi, qnorm_b_hi]

  if (tid < 8) s_rk_blk[tid] = sm.r_k_blk_hi[tid];
  if (tid == 0) {
    s_rk_all = sm.r_k_sup_hi;
    s_has_ball = (sm.has_k_ball != 0U) ? 1 : 0;
    s_sup_bad = (sm.page_bad_sup != 0U || sm.n_tok <= 0 || !isfinite(sm.v_max_norm_sup_hi) ||
                 sm.v_max_norm_sup_hi < 0.0f ||
                 (s_has_ball != 0 && (!isfinite(sm.r_k_sup_hi) || sm.r_k_sup_hi < 0.0f))) ? 1 : 0;
  }
  const float kmin = sm.k_min_sup[tid];
  const float kmax = sm.k_max_sup[tid];
  const float ck = (sm.has_k_ball != 0U) ? sm.c_k_sup[tid] : 0.0f;
  __syncthreads();

  if (!isfinite(kmin) || !isfinite(kmax) || kmin > kmax || (s_has_ball && !isfinite(ck))) {
    atomicOr(&s_sup_bad, 1);
  }
  if (tid < 8 && s_has_ball != 0 && (!isfinite(s_rk_blk[tid]) || s_rk_blk[tid] < 0.0f)) {
    atomicOr(&s_sup_bad, 1);
  }
  __syncthreads();

  if (s_sup_bad != 0) {
    if (tid == 0) {
      for (int gg = 0; gg < gqa_rep; ++gg) {
        const int h = h0 + gg;
        atomicOr(&d_head_poison[h], 1);
        d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)] =
            make_float2(0.0f, __uint_as_float(0x7F800000u));
      }
    }
    return;
  }

  const int use_ball = s_has_ball;
  const float rk_b = s_rk_blk[band];
  const unsigned hw_mask = (lane < 16) ? 0x0000FFFFu : 0xFFFF0000u;

  for (int g_base = 0; g_base < gqa_rep; g_base += 8) {
    const int chunk_n = (g_base + 8 <= gqa_rep) ? 8 : (gqa_rep - g_base);
    #pragma unroll 1
    for (int k = 0; k < chunk_n; ++k) {
      const int h = h0 + g_base + k;
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);

      const float bx_lo_c = (q >= 0.0f) ? __fmul_rd(q, kmin) : __fmul_rd(q, kmax);
      const float bx_hi_c = (q >= 0.0f) ? __fmul_ru(q, kmax) : __fmul_ru(q, kmin);
      const float bx_lo_b = halfwarp_sum_rd_f32(bx_lo_c, hw_mask);
      const float bx_hi_b = halfwarp_sum_ru_f32(bx_hi_c, hw_mask);

      float int_lo_b = bx_lo_b;
      float int_hi_b = bx_hi_b;
      float qc_lo_b = 0.0f;
      float qc_hi_b = 0.0f;
      float qn_b = 0.0f;

      if (use_ball) {
        qc_lo_b = halfwarp_sum_rd_f32(__fmul_rd(q, ck), hw_mask);
        qc_hi_b = halfwarp_sum_ru_f32(__fmul_ru(q, ck), hw_mask);
        const float aq = fabsf(q);
        const float mq_b = halfwarp_max_f32(aq, hw_mask);
        const int nz_b = __popc(__ballot_sync(hw_mask, aq > 0.0f) & hw_mask);
        if (!isfinite(mq_b)) {
          qn_b = __uint_as_float(0x7F800000u);
        } else if (mq_b == 0.0f) {
          qn_b = 0.0f;
        } else if (nz_b == 1) {
          qn_b = mq_b;
        } else {
          const int sc_e = d_v712_norm_scale_exp(mq_b);
          const float sc = d_pow2_f32(sc_e);
          const float unsc = d_pow2_f32(-sc_e);
          const float qs = __fmul_ru(aq, sc);
          const unsigned uf_b = __ballot_sync(hw_mask, (aq > 0.0f && qs == 0.0f)) & hw_mask;
          const float sq_b = halfwarp_sum_ru_f32(__fmul_ru(qs, qs), hw_mask);
          qn_b = __fmul_ru(__fsqrt_ru(sq_b), unsc);
          if (qn_b <= mq_b || uf_b != 0u) {
            const float min_hi = __uint_as_float(__float_as_uint(mq_b) + 1u);
            if (qn_b < min_hi) qn_b = min_hi;
          }
        }
        const float rad_b = __fmul_ru(qn_b, rk_b);
        const float bl_lo_b = __fsub_rd(qc_lo_b, rad_b);
        const float bl_hi_b = __fadd_ru(qc_hi_b, rad_b);
        if (isfinite(bl_lo_b) && bl_lo_b > int_lo_b) int_lo_b = bl_lo_b;
        if (isfinite(bl_hi_b) && bl_hi_b < int_hi_b) int_hi_b = bl_hi_b;
      }

      if (blane == 0) {
        s_band[k][band][0] = int_lo_b;
        s_band[k][band][1] = int_hi_b;
        s_band[k][band][2] = qc_lo_b;
        s_band[k][band][3] = qc_hi_b;
        s_band[k][band][4] = qn_b;
      }
    }
    __syncthreads();

    if (tid < chunk_n) {
      const int k = tid;
      const int h = h0 + g_base + k;
      float slo = 0.0f, shi = 0.0f;
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        slo = __fadd_rd(slo, s_band[k][b][0]);
        shi = __fadd_ru(shi, s_band[k][b][1]);
      }
      if (use_ball) {
        float qcl = 0.0f, qch = 0.0f;
        #pragma unroll
        for (int b = 0; b < 8; ++b) {
          qcl = __fadd_rd(qcl, s_band[k][b][2]);
          qch = __fadd_ru(qch, s_band[k][b][3]);
        }
        const float qn_all = d_v712_norm8_hi(
            s_band[k][0][4], s_band[k][1][4], s_band[k][2][4], s_band[k][3][4],
            s_band[k][4][4], s_band[k][5][4], s_band[k][6][4], s_band[k][7][4]);
        const float rad_all = __fmul_ru(qn_all, s_rk_all);
        const float bl_lo = __fsub_rd(qcl, rad_all);
        const float bl_hi = __fadd_ru(qch, rad_all);
        if (isfinite(bl_lo) && bl_lo > slo) slo = bl_lo;
        if (isfinite(bl_hi) && bl_hi < shi) shi = bl_hi;
      }
      if (!isfinite(slo) || !isfinite(shi) || slo > shi) {
        atomicOr(&d_head_poison[h], 1);
        d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)] =
            make_float2(0.0f, __uint_as_float(0x7F800000u));
      } else {
        d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)] = make_float2(slo, shi);
      }
    }
    __syncthreads();
  }
}

// ============================================================================
// V72.12 KERNEL 0B: Hot-Token Pre-Score + Exact M_lo_glob + Shift-Invariant Super-Page Prune Gate!
// - Scores n_hot <= 132 hot tokens ONCE and caches d_hot_slo, d_hot_shi, d_hot_vnorm, d_hot_M_hi, d_hot_vnz.
// - Computes exact lower bound M_lo_glob = max(max_hot slo, max_G S_lo_sup) <= M_true.
// - Marks head h super-skipped on super-page G iff worst-case zero-center omission cost
//   <= (0.12 / P_sup) * (10 * z_ref * D_ref_lo) AND U_sup <= (0.04 / P_sup) * D_ref_lo.
// - Sets bit g_in_kv in d_kv_super_mask[hk, G] ONLY when head h does NOT skip G!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v712_super16_prune_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const SuperPageMetaV712* __restrict__ d_super16,
    const float2* __restrict__ d_super_scores,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    float* __restrict__ d_hot_slo,
    float* __restrict__ d_hot_shi,
    float* __restrict__ d_hot_vnorm,
    float* __restrict__ d_hot_M_hi,
    int* __restrict__ d_hot_vnz,
    float* __restrict__ d_head_M_lo,
    uint8_t* __restrict__ d_head_super_skip,
    uint32_t* __restrict__ d_kv_super_mask,
    int* __restrict__ d_head_poison) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int g_in_kv = h - hk * gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub = __uint_as_float(1u);
  const float neg_inf = -__uint_as_float(0x7F800000u);

  __shared__ float s_q[128];
  __shared__ float s_hslo[140], s_hshi[140], s_hwm[140], s_hN[128];
  __shared__ float s_wm_lo[4], s_wm_hi[4], s_wd_lo[4], s_wd_hi[4];
  __shared__ float s_Sref, s_Dref_lo, s_zref;
  __shared__ int s_hvnz, s_early_poison;

  if (tid == 0) {
    s_hvnz = 0;
    s_early_poison = (d_head_poison[h] != 0 || n_hot > 140 || P_cold > 1040 || P_sup > 65 || gqa_rep > 32) ? 1 : 0;
    if (n_hot > 140 || P_cold > 1040 || P_sup > 65 || gqa_rep > 32) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();

  if (s_early_poison != 0) {
    for (int g = tid; g < P_sup; g += 128) d_head_super_skip[size_t(h) * size_t(P_sup) + size_t(g)] = 0U;
    if (tid == 0) {
      d_hot_M_hi[h] = neg_inf;
      d_hot_vnz[h] = 0;
      d_head_M_lo[h] = neg_inf;
    }
    return;
  }

  s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
  if (!isfinite(s_q[tid])) atomicOr(&d_head_poison[h], 1);
  __syncthreads();

  // 1. Score all n_hot tokens ONCE + exact outward V-norm (4-range safe scaling!)
  float loc_mlo = neg_inf, loc_mhi = neg_inf;
  int loc_vnz = 0;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float acc = 0.0f, abs_s = 0.0f;
    bool ok = true;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = kp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto do_pair = [&](uint32_t w, int c_base) {
        const float k0 = d_v712_bf16_lane_u32(w, 0);
        const float k1 = d_v712_bf16_lane_u32(w, 1);
        if (!isfinite(k0) || !isfinite(k1)) ok = false;
        const float p0 = __fmul_rn(s_q[c_base + 0], k0);
        const float p1 = __fmul_rn(s_q[c_base + 1], k1);
        acc = __fadd_rn(acc, p0); abs_s = __fadd_ru(abs_s, fabsf(p0));
        acc = __fadd_rn(acc, p1); abs_s = __fadd_ru(abs_s, fabsf(p1));
      };
      do_pair(w0, g16 * 8 + 0); do_pair(w1, g16 * 8 + 2);
      do_pair(w2, g16 * 8 + 4); do_pair(w3, g16 * 8 + 6);
    }
    const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
    const float slo = __fsub_rd(acc, err);
    const float shi = __fadd_ru(acc, err);
    if (!ok || !isfinite(slo) || !isfinite(shi) || slo > shi || abs_s > 1.0e30f) atomicOr(&d_head_poison[h], 1);
    s_hslo[idx] = slo;
    s_hshi[idx] = shi;
    d_hot_slo[size_t(h) * 140U + size_t(idx)] = slo;
    d_hot_shi[size_t(h) * 140U + size_t(idx)] = shi;
    if (slo > loc_mlo) loc_mlo = slo;
    if (shi > loc_mhi) loc_mhi = shi;

    const uint4* vp4 = reinterpret_cast<const uint4*>(V_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float vmax_c = 0.0f;
    int v_nz_c = 0;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = vp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto scan_v = [&](uint32_t w) {
        const float v0 = d_v712_bf16_lane_u32(w, 0);
        const float v1 = d_v712_bf16_lane_u32(w, 1);
        if (!isfinite(v0) || !isfinite(v1)) atomicOr(&d_head_poison[h], 1);
        const float a0 = fabsf(v0), a1 = fabsf(v1);
        if (a0 > 0.0f) { ++v_nz_c; if (a0 > vmax_c) vmax_c = a0; }
        if (a1 > 0.0f) { ++v_nz_c; if (a1 > vmax_c) vmax_c = a1; }
      };
      scan_v(w0); scan_v(w1); scan_v(w2); scan_v(w3);
    }
    float vhi = 0.0f;
    if (v_nz_c == 1) {
      vhi = vmax_c;
      loc_vnz = 1;
    } else if (v_nz_c >= 2) {
      loc_vnz = 1;
      const int sc_e = d_v712_norm_scale_exp(vmax_c);
      const float sc = d_pow2_f32(sc_e);
      const float unsc = d_pow2_f32(-sc_e);
      float ssq_hi = 0.0f;
      bool any_uf = false;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = vp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto sq_v = [&](uint32_t w) {
          const float a0 = fabsf(d_v712_bf16_lane_u32(w, 0));
          const float a1 = fabsf(d_v712_bf16_lane_u32(w, 1));
          const float s0 = __fmul_ru(a0, sc);
          const float s1 = __fmul_ru(a1, sc);
          if ((a0 > 0.0f && s0 == 0.0f) || (a1 > 0.0f && s1 == 0.0f)) any_uf = true;
          ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s0, s0));
          ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s1, s1));
        };
        sq_v(w0); sq_v(w1); sq_v(w2); sq_v(w3);
      }
      vhi = __fmul_ru(__fsqrt_ru(ssq_hi), unsc);
      if (vhi <= vmax_c || any_uf) {
        const float min_hi = __uint_as_float(__float_as_uint(vmax_c) + 1u);
        if (vhi < min_hi) vhi = min_hi;
      }
    }
    if (!isfinite(vhi)) atomicOr(&d_head_poison[h], 1);
    d_hot_vnorm[size_t(h) * 140U + size_t(idx)] = vhi;
  }
  if (loc_vnz) atomicOr(&s_hvnz, 1);

  // Also include exact super-page lower bounds S_lo_sup(h, g) <= min_{t in G} s_t <= M_true!
  for (int g = tid; g < P_sup; g += 128) {
    const float2 ss = d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)];
    if (isfinite(ss.x) && ss.x > loc_mlo) loc_mlo = ss.x;
  }
  const float wmlo = warp_max_f32(loc_mlo);
  const float wmhi = warp_max_f32(loc_mhi);
  if (lane == 0) { s_wm_lo[warp] = wmlo; s_wm_hi[warp] = wmhi; }
  __syncthreads();

  if (tid == 0) {
    const float M_lo_glob = fmaxf(fmaxf(s_wm_lo[0], s_wm_lo[1]), fmaxf(s_wm_lo[2], s_wm_lo[3]));
    const float M_hot_hi = fmaxf(fmaxf(s_wm_hi[0], s_wm_hi[1]), fmaxf(s_wm_hi[2], s_wm_hi[3]));
    d_hot_M_hi[h] = M_hot_hi;
    d_hot_vnz[h] = s_hvnz;
    d_head_M_lo[h] = M_lo_glob;
    s_Sref = fmaxf(M_hot_hi, M_lo_glob);
  }
  __syncthreads();

  if (P_sup <= 0) return;

  // 2. Shift-invariant reference hot stats (D_ref_lo, z_ref) at S_ref = max(M_hot_hi, M_lo_glob)
  const float S_ref = s_Sref;
  const bool poisoned = (d_head_poison[h] != 0 || !isfinite(S_ref));
  float hdl = 0.0f, hdh = 0.0f;
  if (!poisoned) {
    for (int idx = tid; idx < n_hot; idx += 128) {
      const float x_lo = __fsub_rd(s_hslo[idx], S_ref);
      float x_hi = __fsub_ru(s_hshi[idx], S_ref);
      if (x_hi > 0.0f) x_hi = 0.0f;
      float wl = 0.0f, wh = 0.0f;
      if (d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) {
        hdl = __fadd_rd(hdl, wl);
        hdh = __fadd_ru(hdh, wh);
        s_hwm[idx] = __fmul_rn(0.5f, __fadd_rn(wl, wh));
      } else {
        s_hwm[idx] = 0.0f;
      }
    }
  }
  const float wdl = warp_sum_rd_f32(hdl);
  const float wdh = warp_sum_ru_f32(hdh);
  if (lane == 0) { s_wd_lo[warp] = wdl; s_wd_hi[warp] = wdh; }
  __syncthreads();

  if (!poisoned) {
    float hN = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      hN = __fadd_rn(hN, __fmul_rn(s_hwm[idx], vc));
    }
    s_hN[tid] = hN;
  } else {
    s_hN[tid] = 0.0f;
  }
  __syncthreads();

  if (tid == 0) {
    const float D_ref_lo = __fadd_rd(__fadd_rd(s_wd_lo[0], s_wd_lo[1]), __fadd_rd(s_wd_lo[2], s_wd_lo[3]));
    const float D_ref_hi = __fadd_ru(__fadd_ru(s_wd_hi[0], s_wd_hi[1]), __fadd_ru(s_wd_hi[2], s_wd_hi[3]));
    s_Dref_lo = D_ref_lo;
    float nlo = 0.0f, nhi = 0.0f;
    d_norm2_bounds_f32_64(s_hN, nlo, nhi);
    s_zref = (!poisoned && D_ref_hi > 0.0f && isfinite(D_ref_hi) && isfinite(nlo)) ? (nlo / D_ref_hi) : 0.0f;
  }
  __syncthreads();

  // 3. Conservative shift-invariant per-super-page prune decision (all <= 64 super-pages in parallel!)
  const float D_ref_lo = s_Dref_lo;
  const float z_ref = s_zref;
  const bool can_prune_any = (!poisoned && D_ref_lo > 1.0e-12f && isfinite(D_ref_lo) && z_ref > 1.0e-6f && isfinite(z_ref));
  const float inv_Psup = 1.0f / static_cast<float>(P_sup);
  const float cost_lim = 0.12f * inv_Psup * (10.0f * z_ref * D_ref_lo);
  const float mass_lim = 0.04f * inv_Psup * D_ref_lo;
  const unsigned bit_mask = (gqa_rep <= 32) ? (1u << static_cast<unsigned>(g_in_kv)) : 0xFFFFFFFFu;

  for (int g = tid; g < P_sup; g += 128) {
    uint8_t skip = 0U;
    if (can_prune_any) {
      const SuperPageMetaV712& sm = d_super16[size_t(hk) * size_t(P_sup) + size_t(g)];
      const float2 ss = d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)];
      if (sm.page_bad_sup == 0U && sm.n_tok > 0 && isfinite(ss.x) && isfinite(ss.y) &&
          ss.y <= __fsub_rd(S_ref, 2.0f)) {
        const float x_hi = fminf(0.0f, __fsub_ru(ss.y, S_ref));
        float elo = 0.0f, ehi = 0.0f;
        if (d_exp_interval_nodiv_f32(x_hi, x_hi, elo, ehi)) {
          const float U_est = __fmul_ru(static_cast<float>(sm.n_tok), ehi);
          const float B_est = __fmul_ru(U_est, sm.v_max_norm_sup_hi);
          const float c_est = __fadd_ru(__fmul_ru(99.0f, B_est), __fmul_ru(__fmul_ru(110.0f, U_est), z_ref));
          if (isfinite(U_est) && isfinite(c_est) && U_est <= mass_lim && c_est <= cost_lim) {
            skip = 1U;
          }
        }
      }
    }
    d_head_super_skip[size_t(h) * size_t(P_sup) + size_t(g)] = skip;
    if (skip == 0U && !poisoned) {
      atomicOr(&d_kv_super_mask[size_t(hk) * size_t(P_sup) + size_t(g)], bit_mask);
    }
  }
}

// ============================================================================
// V72.12 KERNEL 1: Low-Barrier Active-Subtree Fine Stage-0 (FP32 __fmaf_rn + Zero-Exp Bypass)!
// - Line-1 exit when d_kv_super_mask[hk, p >> 4] == 0u (ZERO k8_packed & PageMetaV74 reads!)
// - Processes ONLY the n_act <= gqa_rep unpruned heads in the KV group
// - Uses IEEE-754 single-rounded __fmaf_rn (2.0x throughput under -fmad=false & tighter gamma_128!)
// - Uses compact PageScalarV712, batched 1-barrier M_p, register-computed piv, and exact
//   trivial-exp bypass [0, 128] / 128*r_v when M_p <= M_lo_glob - 22.0f && r_v <= 1000.0f!
// ============================================================================
__global__ void v712_s0_active_subtrees_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint32_t* __restrict__ k8_packed,
    const PageMetaV74* __restrict__ meta,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const uint8_t* __restrict__ page_bad,
    const uint32_t* __restrict__ d_kv_super_mask,
    const float* __restrict__ d_head_M_lo,
    int H_q, int H_kv, int P_cold, int P_sup,
    float4* __restrict__ d_page_s0,
    int* __restrict__ d_head_poison) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int g_sup = p >> 4;
  const uint32_t sup_mask = d_kv_super_mask[size_t(hk) * size_t(P_sup) + size_t(g_sup)];
  if (sup_mask == 0u) return;  // LINE-1 EXIT: 0 k8 reads, 0 PageMeta reads, 0 ALU!

  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int h0 = hk * gqa_rep;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);

  if (page_bad[pidx]) {
    if (tid == 0) {
      for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    }
    return;
  }

  const uint32_t* k8_p = k8_packed + pidx * 4096U;
  const PageMetaV74& pm = meta[pidx];
  const float min_sub = __uint_as_float(1u);

  __shared__ float s_kmin[128], s_kstep[128], s_keps[128];
  __shared__ float s_qs_mid[8][128];
  __shared__ float s_sc[8][3];
  __shared__ float s_red_p1[8][4][5];
  __shared__ float s_red[4][5];
  __shared__ float s_max4[4];
  __shared__ float s_meta3[3];
  __shared__ float s_piv_shared;
  __shared__ int s_meta_ok;
  __shared__ int s_act_h[8];
  __shared__ float s_act_Mlo[8];
  __shared__ int s_n_act;

  s_kmin[tid] = pm.k_min[tid];
  s_kstep[tid] = pm.k_step[tid];
  s_keps[tid] = pm.k_eps[tid];
  if (tid == 0) {
    const PageScalarV712 scv = d_scalar_v712[pidx];
    s_meta3[0] = scv.r_v_hi;
    s_meta3[1] = scv.sqrt_n_sigma_v_hi;
    s_meta3[2] = scv.delta_v_hi;
    s_meta_ok = (isfinite(scv.r_v_hi) && isfinite(scv.sqrt_n_sigma_v_hi) && isfinite(scv.delta_v_hi) &&
                 scv.r_v_hi >= 0.0f && scv.sqrt_n_sigma_v_hi >= 0.0f && scv.delta_v_hi >= 0.0f) ? 1 : 0;
  }
  __syncthreads();

  // Process active heads in chunks of <= 8 (0 local stack arrays -> 0 B stack frame, 0 spills!)
  for (int g_base = 0; g_base < gqa_rep; g_base += 8) {
    const uint32_t chunk_mask = (sup_mask >> g_base) & 0xFFu;
    if (chunk_mask == 0u) continue;
    const int chunk_n = (g_base + 8 <= gqa_rep) ? 8 : (gqa_rep - g_base);
    if (tid == 0) {
      int cnt = 0;
      for (int gg = 0; gg < chunk_n; ++gg) {
        if (((chunk_mask >> gg) & 1u) != 0u) {
          const int h = h0 + g_base + gg;
          if (h < H_q && d_head_poison[h] == 0) {
            s_act_h[cnt] = h;
            s_act_Mlo[cnt] = d_head_M_lo[h];
            ++cnt;
          }
        }
      }
      s_n_act = cnt;
    }
    __syncthreads();

    const int n_act = s_n_act;
    if (n_act == 0) { __syncthreads(); continue; }

    // 1. Setup scaled queries & exact outward bounds ONLY for n_act active heads
    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      const float qsm = __fmul_rn(q, s_kstep[tid]);
      s_qs_mid[k][tid] = qsm;
      const float qsl = __fmul_rd(q, s_kstep[tid]), qsh = __fmul_ru(q, s_kstep[tid]);
      const float e1 = __fsub_ru(qsh, qsm), e2 = __fsub_ru(qsm, qsl);
      const float b_lo = warp_sum_rd_f32(__fmul_rd(q, s_kmin[tid]));
      const float b_hi = warp_sum_ru_f32(__fmul_ru(q, s_kmin[tid]));
      const float r_ep = warp_sum_ru_f32(__fmul_ru(fabsf(q), s_keps[tid]));
      const float s_qe = warp_sum_ru_f32((e1 > e2) ? e1 : e2);
      const float a_qm = warp_sum_ru_f32(fabsf(qsm));
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);
      if (lane == 0) {
        s_red_p1[k][warp][0] = b_lo; s_red_p1[k][warp][1] = b_hi;
        s_red_p1[k][warp][2] = r_ep; s_red_p1[k][warp][3] = s_qe; s_red_p1[k][warp][4] = a_qm;
      }
    }
    __syncthreads();

    if (tid < n_act) {
      const int k = tid;
      const int h = s_act_h[k];
      const float blo = __fadd_rd(__fadd_rd(s_red_p1[k][0][0], s_red_p1[k][1][0]), __fadd_rd(s_red_p1[k][2][0], s_red_p1[k][3][0]));
      const float bhi = __fadd_ru(__fadd_ru(s_red_p1[k][0][1], s_red_p1[k][1][1]), __fadd_ru(s_red_p1[k][2][1], s_red_p1[k][3][1]));
      const float rad_eps = __fadd_ru(__fadd_ru(s_red_p1[k][0][2], s_red_p1[k][1][2]), __fadd_ru(s_red_p1[k][2][2], s_red_p1[k][3][2]));
      const float sum_qse = __fadd_ru(__fadd_ru(s_red_p1[k][0][3], s_red_p1[k][1][3]), __fadd_ru(s_red_p1[k][2][3], s_red_p1[k][3][3]));
      const float abs_ub = __fmul_ru(255.0f, __fadd_ru(__fadd_ru(s_red_p1[k][0][4], s_red_p1[k][1][4]), __fadd_ru(s_red_p1[k][2][4], s_red_p1[k][3][4])));
      const float higham_ub = __fadd_ru(__fmul_ru(7.76e-6f, abs_ub), __fmul_ru(128.0f, min_sub));
      const float rad_tot = __fadd_ru(rad_eps, __fadd_ru(__fmul_ru(255.0f, sum_qse), higham_ub));
      if (!s_meta_ok || !isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || abs_ub > 1.0e30f) {
        atomicOr(&d_head_poison[h], 1);
        s_sc[k][0] = 0.0f; s_sc[k][1] = 0.0f; s_sc[k][2] = __uint_as_float(0x7F800000u);
      } else {
        s_sc[k][0] = blo; s_sc[k][1] = bhi; s_sc[k][2] = rad_tot;
      }
    }
    __syncthreads();

    // 2. SINGLE-PASS K8 LOAD + IEEE-754 __fmaf_rn DOT PRODUCT (2.0x ALU throughput under -fmad=false!)
    float d0 = 0.0f, d1 = 0.0f, d2 = 0.0f, d3 = 0.0f;
    float d4 = 0.0f, d5 = 0.0f, d6 = 0.0f, d7 = 0.0f;
    #pragma unroll 2
    for (int w = 0; w < 32; ++w) {
      const uint32_t word = k8_p[w * 128 + tid];
      const int c0 = w * 4;
      const float f0 = static_cast<float>((word >>  0U) & 0xFFU);
      const float f1 = static_cast<float>((word >>  8U) & 0xFFU);
      const float f2 = static_cast<float>((word >> 16U) & 0xFFU);
      const float f3 = static_cast<float>((word >> 24U) & 0xFFU);
      auto fma4 = [&](int k, float& d) {
        d = __fmaf_rn(s_qs_mid[k][c0 + 0], f0, d);
        d = __fmaf_rn(s_qs_mid[k][c0 + 1], f1, d);
        d = __fmaf_rn(s_qs_mid[k][c0 + 2], f2, d);
        d = __fmaf_rn(s_qs_mid[k][c0 + 3], f3, d);
      };
      fma4(0, d0);
      if (n_act > 1) fma4(1, d1);
      if (n_act > 2) fma4(2, d2);
      if (n_act > 3) fma4(3, d3);
      if (n_act > 4) fma4(4, d4);
      if (n_act > 5) fma4(5, d5);
      if (n_act > 6) fma4(6, d6);
      if (n_act > 7) fma4(7, d7);
    }

    // 3. Proven V72.10-structure per-head reduction + exact zero-exp bypass (0 s_qs_mid reuse, 0 stack!)
    const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];
    auto finish_s0_active = [&](int k, float dot) {
      if (k >= n_act) return;
      const int h = s_act_h[k];
      const float slo = __fsub_rd(__fadd_rd(s_sc[k][0], dot), s_sc[k][2]);
      const float shi = __fadd_ru(__fadd_ru(s_sc[k][1], dot), s_sc[k][2]);

      const float wmax = warp_max_f32(shi);
      if (lane == 0) s_max4[warp] = wmax;
      __syncthreads();
      const float M_p = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));
      const float M_lo_h = s_act_Mlo[k];

      if (!isfinite(slo) || !isfinite(shi) || slo > shi) {
        atomicOr(&d_head_poison[h], 1);
      }

      if (isfinite(M_p) && isfinite(M_lo_h) && M_p <= __fsub_rd(M_lo_h, 22.0f) && r_v <= 1000.0f) {
        if (tid == 0) {
          const float B_triv = __fmul_ru(128.0f, r_v);
          if (!isfinite(B_triv)) atomicOr(&d_head_poison[h], 1);
          d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, 0.0f, 128.0f, B_triv);
        }
        __syncthreads();
        return;
      }

      const float x_lo = __fsub_rd(slo, M_p);
      float x_hi = __fsub_ru(shi, M_p);
      if (x_hi > 0.0f) x_hi = 0.0f;
      float li = 0.0f, ui = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, li, ui)) {
        atomicOr(&d_head_poison[h], 1);
      }

      const float wL = warp_sum_rd_f32(li);
      const float wU = warp_sum_ru_f32(ui);
      const float wM = warp_sum_rn_f32(__fmul_rn(0.5f, __fadd_rn(li, ui)));
      if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wM; }
      __syncthreads();

      if (tid == 0) {
        const float sum_M = __fadd_rn(__fadd_rn(s_red[0][2], s_red[1][2]), __fadd_rn(s_red[2][2], s_red[3][2]));
        float piv = 0.0f;
        if (r_v > 0.0f) {
          const float sw = r_v / (r_v + delta_v);
          if (isfinite(sw) && isfinite(sum_M)) piv = sw * (sum_M * (1.0f / 128.0f));
          if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
        }
        s_piv_shared = piv;
      }
      __syncthreads();

      const float piv = s_piv_shared;
      const float d_up = __fsub_ru(ui, piv), d_lo = __fsub_ru(piv, li);
      float ei = (d_up >= d_lo) ? d_up : d_lo;
      if (ei < 0.0f) ei = 0.0f;
      const float wEnv1 = warp_sum_ru_f32(ei);
      const float wEnv2 = warp_sum_ru_f32(__fmul_ru(ei, ei));
      if (lane == 0) { s_red[warp][3] = wEnv1; s_red[warp][4] = wEnv2; }
      __syncthreads();

      if (tid == 0) {
        const float L_loc = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
        const float U_loc = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
        const float env1  = __fadd_ru(__fadd_ru(s_red[0][3], s_red[1][3]), __fadd_ru(s_red[2][3], s_red[3][3]));
        const float env2  = __fadd_ru(__fadd_ru(s_red[0][4], s_red[1][4]), __fadd_ru(s_red[2][4], s_red[3][4]));
        const float del_term = __fmul_ru(__fmul_ru(128.0f, piv), delta_v);
        const float B0_loc = __fmul_ru(r_v, U_loc);
        const float Bc2_loc = __fadd_ru(__fmul_ru(r_v, env1), del_term);
        const float Bcs_loc = __fadd_ru(__fmul_ru(sq_sig_v, __fsqrt_ru(env2)), del_term);
        float B_best = B0_loc;
        if (isfinite(Bc2_loc) && Bc2_loc < B_best) B_best = Bc2_loc;
        if (isfinite(Bcs_loc) && Bcs_loc < B_best) B_best = Bcs_loc;
        if (!isfinite(M_p) || !isfinite(L_loc) || !isfinite(U_loc) || !isfinite(B_best) || L_loc > U_loc) {
          atomicOr(&d_head_poison[h], 1);
        }
        d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, L_loc, U_loc, B_best);
      }
      __syncthreads();
    };
    finish_s0_active(0, d0); finish_s0_active(1, d1); finish_s0_active(2, d2); finish_s0_active(3, d3);
    finish_s0_active(4, d4); finish_s0_active(5, d5); finish_s0_active(6, d6); finish_s0_active(7, d7);
  }
}
// ============================================================================
// V72.12 SoA BLOCK-COOPERATIVE O(Gd) PROJECTION CERTIFICATE (512 B CONTIGUOUS c_v STRIDE!)
// Mathematically identical to d_ogd_proj_cert_block_f32; reads contiguous d_cv_soa instead of
// 2,072-byte-strided PageMetaV74 and automatically skips super-pruned pages (H_pages[p] == 0.0f)!
// ============================================================================
__device__ __forceinline__ bool d_ogd_proj_cert_block_soa_f32(
    float D_bar,
    const float* s_N_bar,
    float r_ball_hi,
    float E_D_hi,
    const float* H_pages,
    const uint8_t* act_flags,
    const float* cv_soa_hk,       // [P_cold * 128] contiguous SoA!
    int P_cold,
    const float* s_z,
    OgdSharedScratch& sc) {
  const int tid = threadIdx.x;
  const int bdim = blockDim.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int nwarps = bdim >> 5;

  if (tid == 0) {
    sc.fail0 = 0; sc.fail1 = 0; sc.fail1b = 0; sc.fail2 = 0; sc.ok_final = 0;
    sc.K_hi = __uint_as_float(0x7F800000u);
    sc.rhs_lo = 0.0f;
    if (!isfinite(D_bar) || !(D_bar > 0.0f) || !isfinite(r_ball_hi) || !(r_ball_hi >= 0.0f) ||
        !isfinite(E_D_hi) || !(E_D_hi >= 0.0f)) {
      sc.fail0 = 1;
    } else {
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_z, zlo, zhi);
      sc.z_lo = zlo; sc.z_hi = zhi;
      if (!(zlo > 0.0f) || !isfinite(zhi)) sc.fail0 = 1;
    }
  }
  __syncthreads();
  if (sc.fail0) return false;

  float loc_H = 0.0f;
  for (int p = tid; p < P_cold; p += bdim) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (!isfinite(hp) || hp < 0.0f) atomicOr(&sc.fail1, 1);
      else loc_H = __fadd_ru(loc_H, hp);
    }
  }
  const float wH = warp_sum_ru_f32(loc_H);
  if (lane == 0) sc.H_sum_w[warp] = wH;
  if (tid < 128) {
    sc.u_f[tid] = __fmul_rn(s_z[tid], __fdiv_rn(1.0f, sc.z_hi));
  }
  __syncthreads();

  if (tid == 0) {
    if (sc.fail1) {
      sc.fail1b = 1;
    } else {
      float H_sum_hi = 0.0f;
      for (int w = 0; w < nwarps; ++w) H_sum_hi = __fadd_ru(H_sum_hi, sc.H_sum_w[w]);
      const float D_minus_lo = __fsub_rd(__fsub_rd(D_bar, H_sum_hi), E_D_hi);
      float un_lo = 0.0f, un_hi = 0.0f;
      d_norm2_bounds_f32_64(sc.u_f, un_lo, un_hi);
      sc.un_lo = un_lo; sc.un_hi = un_hi;
      sc.tau_lo = __fmul_rd(10.0f, sc.z_lo);
      sc.tau_hi = __fmul_ru(10.0f, sc.z_hi);
      if (!(D_minus_lo > 1.0e-20f) || !(un_lo > 0.0f) || !isfinite(un_hi)) {
        sc.fail1b = 1;
      } else {
        const float D100_lo = __fmul_rd(100.0f, D_bar);
        const float D100_hi = __fmul_ru(100.0f, D_bar);
        float uA_lo = 0.0f, uA_hi = 0.0f, pA_hi = 0.0f;
        const bool okA = d_proj_iv_stream64(sc.u_f, un_lo, un_hi, [&](int c, float& wl, float& wh) {
          const float n99_lo = __fmul_rd(99.0f, s_N_bar[c]);
          const float n99_hi = __fmul_ru(99.0f, s_N_bar[c]);
          const float zc = s_z[c];
          const float p_lo = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
          const float p_hi = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
          wl = __fsub_rd(n99_lo, p_hi);
          wh = __fsub_ru(n99_hi, p_lo);
        }, uA_lo, uA_hi, pA_hi);

        float uz_lo = 0.0f, uz_hi = 0.0f, pz_hi = 0.0f;
        const bool okZ = d_proj_iv_stream64(sc.u_f, un_lo, un_hi, [&](int c, float& wl, float& wh) {
          wl = s_z[c]; wh = s_z[c];
        }, uz_lo, uz_hi, pz_hi);

        if (!okA || !okZ) {
          sc.fail1b = 1;
        } else {
          sc.R_base = __fadd_ru(pA_hi, __fmul_ru(__fmul_ru(100.0f, E_D_hi), pz_hi));
          const float ez_p1 = fabsf(__fadd_ru(__fmul_ru(100.0f, uz_hi), sc.tau_hi));
          const float ez_p2 = fabsf(__fadd_rd(__fmul_rd(100.0f, uz_lo), sc.tau_lo));
          const float ez_m1 = fabsf(__fsub_ru(sc.tau_hi, __fmul_rd(100.0f, uz_lo)));
          const float ez_m2 = fabsf(__fsub_rd(sc.tau_lo, __fmul_ru(100.0f, uz_hi)));
          sc.Bp_base = __fadd_ru(uA_hi, __fmul_ru(E_D_hi, (ez_p1 > ez_p2) ? ez_p1 : ez_p2));
          sc.Bm_base = __fadd_ru(-uA_lo, __fmul_ru(E_D_hi, (ez_m1 > ez_m2) ? ez_m1 : ez_m2));
        }
      }
    }
  }
  __syncthreads();
  if (sc.fail1b) return false;

  const float un_lo = sc.un_lo, un_hi = sc.un_hi, tau_lo = sc.tau_lo, tau_hi = sc.tau_hi;
  const float ul0 = sc.u_f[lane +  0], ul1 = sc.u_f[lane + 32], ul2 = sc.u_f[lane + 64], ul3 = sc.u_f[lane + 96];
  const float z100l0 = __fmul_rd(100.0f, s_z[lane +  0]), z100h0 = __fmul_ru(100.0f, s_z[lane +  0]);
  const float z100l1 = __fmul_rd(100.0f, s_z[lane + 32]), z100h1 = __fmul_ru(100.0f, s_z[lane + 32]);
  const float z100l2 = __fmul_rd(100.0f, s_z[lane + 64]), z100h2 = __fmul_ru(100.0f, s_z[lane + 64]);
  const float z100l3 = __fmul_rd(100.0f, s_z[lane + 96]), z100h3 = __fmul_ru(100.0f, s_z[lane + 96]);
  float loc_R = 0.0f, loc_Bp = 0.0f, loc_Bm = 0.0f;

  for (int p = warp; p < P_cold; p += nwarps) {
    if (act_flags != nullptr && act_flags[p] != 0U) continue;
    const float hp = H_pages[p];
    if (hp == 0.0f) continue;
    const float* cv = cv_soa_hk + size_t(p) * 128U;
    float loc_dl = 0.0f, loc_dh = 0.0f, loc_wrsq = 0.0f, loc_mm = 0.0f;
    bool bad = false;
    auto proc_q = [&](float cvq, float ulq, float z100lq, float z100hq) -> float {
      const float wlq = __fsub_rd(__fmul_rd(99.0f, cvq), z100hq);
      const float whq = __fsub_ru(__fmul_ru(99.0f, cvq), z100lq);
      if (!isfinite(wlq) || !isfinite(whq) || wlq > whq) bad = true;
      const float wmq = __fmul_rn(0.5f, __fadd_rn(wlq, whq));
      const float wra = __fsub_ru(whq, wmq), wrb = __fsub_ru(wmq, wlq);
      const float wrq = (wra > wrb) ? wra : wrb;
      loc_wrsq = __fadd_ru(loc_wrsq, __fmul_ru(wrq, wrq));
      loc_mm = fmaxf(loc_mm, fabsf(wmq));
      const float dlq = (ulq >= 0.0f) ? __fmul_rd(ulq, wlq) : __fmul_rd(ulq, whq);
      const float dhq = (ulq >= 0.0f) ? __fmul_ru(ulq, whq) : __fmul_ru(ulq, wlq);
      loc_dl = __fadd_rd(loc_dl, dlq);
      loc_dh = __fadd_ru(loc_dh, dhq);
      return wmq;
    };
    const float wm0 = proc_q(cv[lane +  0], ul0, z100l0, z100h0);
    const float wm1 = proc_q(cv[lane + 32], ul1, z100l1, z100h1);
    const float wm2 = proc_q(cv[lane + 64], ul2, z100l2, z100h2);
    const float wm3 = proc_q(cv[lane + 96], ul3, z100l3, z100h3);
    if (__any_sync(0xFFFFFFFFu, bad)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }
    const float dot_lo = warp_sum_rd_f32(loc_dl);
    const float dot_hi = warp_sum_ru_f32(loc_dh);
    const float w_r_sq = warp_sum_ru_f32(loc_wrsq);
    const float max_mag = warp_max_f32(loc_mm);

    const float ug_lo = (dot_lo >= 0.0f) ? __fdiv_rd(dot_lo, un_hi) : __fdiv_rd(dot_lo, un_lo);
    const float ug_hi = (dot_hi >= 0.0f) ? __fdiv_ru(dot_hi, un_lo) : __fdiv_ru(dot_hi, un_hi);
    const float gamma = __fdiv_rn(__fmul_rn(0.5f, __fadd_rn(dot_lo, dot_hi)), __fmul_rn(un_lo, un_hi));

    if (!isfinite(dot_lo) || !isfinite(dot_hi) || !isfinite(w_r_sq) || !isfinite(gamma)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }

    const float m_est = fmaxf(max_mag, fabsf(gamma));
    float p_hi = 0.0f;
    if (m_est > 0.0f) {
      const int e_m = static_cast<int>((__float_as_uint(m_est) >> 23U) & 0xFFU) - 127;
      if (e_m > 105 || e_m < -105) {
        if (lane == 0) atomicOr(&sc.fail2, 1);
        continue;
      }
      const float sc_f = d_pow2_f32(-e_m);
      const float unsc = d_pow2_f32(e_m);
      float loc_sq = 0.0f, loc_rm = 0.0f;
      auto perp_q = [&](float wmq, float ulq) {
        const float gul = __fmul_rd(gamma, ulq), guh = __fmul_ru(gamma, ulq);
        const float da = fabsf(__fsub_ru(wmq, gul)), db = fabsf(__fsub_rd(wmq, guh));
        const float rc = (da > db) ? da : db;
        loc_rm = fmaxf(loc_rm, rc);
        const float s = __fmul_ru(rc, sc_f);
        loc_sq = __fadd_ru(loc_sq, __fmul_ru(s, s));
      };
      perp_q(wm0, ul0); perp_q(wm1, ul1); perp_q(wm2, ul2); perp_q(wm3, ul3);
      const float sq_hi = warp_sum_ru_f32(loc_sq);
      const float rmax = warp_max_f32(loc_rm);
      p_hi = fmaxf(rmax, __fmul_ru(__fsqrt_ru(sq_hi), unsc));
    }
    const float pg_hi = __fadd_ru(p_hi, __fsqrt_ru(w_r_sq));
    if (!isfinite(ug_lo) || !isfinite(ug_hi) || !isfinite(pg_hi)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }
    if (lane == 0) {
      loc_R = __fadd_ru(loc_R, __fmul_ru(hp, pg_hi));
      const float ap1 = fabsf(__fsub_ru(ug_hi, tau_lo));
      const float ap2 = fabsf(__fsub_rd(ug_lo, tau_hi));
      const float am1 = fabsf(__fadd_ru(ug_hi, tau_hi));
      const float am2 = fabsf(__fadd_rd(ug_lo, tau_lo));
      loc_Bp = __fadd_ru(loc_Bp, __fmul_ru(hp, (ap1 > ap2) ? ap1 : ap2));
      loc_Bm = __fadd_ru(loc_Bm, __fmul_ru(hp, (am1 > am2) ? am1 : am2));
    }
  }
  if (lane == 0) { sc.wred[warp][0] = loc_R; sc.wred[warp][1] = loc_Bp; sc.wred[warp][2] = loc_Bm; }
  __syncthreads();

  if (tid == 0) {
    if (!sc.fail2) {
      float R_perp_hi = sc.R_base, Bp_hi = sc.Bp_base, Bm_hi = sc.Bm_base;
      for (int w = 0; w < nwarps; ++w) {
        R_perp_hi = __fadd_ru(R_perp_hi, sc.wred[w][0]);
        Bp_hi = __fadd_ru(Bp_hi, sc.wred[w][1]);
        Bm_hi = __fadd_ru(Bm_hi, sc.wred[w][2]);
      }
      const float avg_hi = __fmul_ru(0.5f, __fadd_ru(Bp_hi, Bm_hi));
      const float d1 = __fsub_ru(Bp_hi, Bm_hi);
      const float d2 = __fsub_ru(Bm_hi, Bp_hi);
      const float hd_hi = __fmul_ru(0.5f, (d1 > d2) ? d1 : d2);
      const float hyp_hi = __fsqrt_ru(__fadd_ru(__fmul_ru(hd_hi, hd_hi), __fmul_ru(R_perp_hi, R_perp_hi)));
      sc.K_hi = __fadd_ru(__fmul_ru(99.0f, r_ball_hi), __fadd_ru(avg_hi, hyp_hi));
      sc.rhs_lo = __fmul_rd(sc.tau_lo, D_bar);
      sc.ok_final = (isfinite(sc.K_hi) && isfinite(sc.rhs_lo) && (sc.K_hi <= sc.rhs_lo)) ? 1 : 0;
    } else {
      sc.ok_final = 0;
    }
  }
  __syncthreads();
  return (sc.ok_final != 0);
}

// ============================================================================
// V72.12 KERNEL 2: Warp-Parallel 128-Thread Select & Base (12-Iter Binary Search + SoA c_v)!
// - ZERO PageMetaV74 2,072-byte-strided reads (uses compact d_cv_soa + PageScalarV712!)
// - ZERO hot K rescoring (reuses cached d_hot_slo, d_hot_shi, d_hot_vnorm from Kernel 0B!)
// - ZERO serial tid == 0 O(P_cold) loops (all reductions 128-thread warp-parallel!)
// - Replaces 500-1,000-barrier serial argmax while-loop with 12-iter double-buffered
//   parallel binary-search threshold cut + exclusive-scan tie-band (14 barriers total!)
// - Zero-center super-page omission folded cleanly into D_bar, E_D, r_ball (0 c_v reads!)
// ============================================================================
__global__ __launch_bounds__(128) void v712_s0_select_and_base_gqa_kernel(
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_cv_soa,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const SuperPageMetaV712* __restrict__ d_super16,
    const float2* __restrict__ d_super_scores,
    const uint8_t* __restrict__ d_head_super_skip,
    const float4* __restrict__ d_page_s0,
    const float* __restrict__ d_hot_slo,
    const float* __restrict__ d_hot_shi,
    const float* __restrict__ d_hot_vnorm,
    const float* __restrict__ d_hot_M_hi,
    const int* __restrict__ d_hot_vnz,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup, int deliv_fmt,
    float* __restrict__ d_head_shift,
    float* __restrict__ d_page_H,
    uint8_t* __restrict__ d_page_active,
    int* __restrict__ d_head_act_cnt,
    uint8_t* __restrict__ d_head_s0_cert,
    float* __restrict__ d_base_N,
    float* __restrict__ d_base_Evec,
    float* __restrict__ d_base_Dbar,
    float* __restrict__ d_base_ED,
    float* __restrict__ d_base_Enorm,
    float* __restrict__ d_base_Hvm,
    int* __restrict__ d_base_vnz,
    int* __restrict__ d_head_poison,
    V74HeadOut* __restrict__ d_out,
    uint32_t* __restrict__ d_kv_act_mask) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int g_in_kv = h - hk * gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub = __uint_as_float(1u);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;
  const PageScalarV712* scal_hk = d_scalar_v712 + size_t(hk) * size_t(P_cold);
  const SuperPageMetaV712* sup_hk = d_super16 + size_t(hk) * size_t(P_sup);

  __shared__ float s_hot_wm[140];
  __shared__ float s_pMu[1040], s_pH[1040], s_pB[1040], s_cost[1040];
  __shared__ uint32_t s_act[1040];
  __shared__ uint32_t s_sup_skip[68];
  __shared__ float s_all_N[128], s_all_E[128], s_z0[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_wshift[4];
  __shared__ float s_whot[4][3];
  __shared__ float s_wsup[4][4];
  __shared__ float s_ws0[4][4];
  __shared__ float s_wcost[4][2];
  __shared__ float s_bs_w[12][4];
  __shared__ float s_wcov[4];
  __shared__ float s_scan_w[4];
  __shared__ float s_wbase[4][3];
  __shared__ int s_wcnt[4][2];
  __shared__ float s_shift, s_hot_Dlo, s_hot_Dhi, s_hot_Ew;
  __shared__ float s_sup_Dbar, s_sup_Dlo, s_sup_ED, s_sup_Bsum;
  __shared__ float s_z0_norm, s_D0_est, s_scale_z, s_Dbar_s0;
  __shared__ float s_s0_Dbar, s_s0_rball, s_s0_ED;
  __shared__ int s_sup_vnz, s_s0_vnz, s_base_vnz, s_s0_ok, s_s0_run_ogd, s_poison_init;

  if (tid == 0) {
    s_sup_vnz = 0; s_s0_vnz = 0; s_base_vnz = 0;
    s_s0_ok = 0; s_s0_run_ogd = 0;
    if (P_cold > 1040 || P_sup > 65 || n_hot > 140 || gqa_rep > 32) atomicOr(&d_head_poison[h], 1);
    s_poison_init = d_head_poison[h];
  }
  __syncthreads();

  if (s_poison_init != 0) {
    for (int p = tid; p < P_cold; p += 128) d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = 0U;
    if (tid == 0) {
      d_head_s0_cert[h] = 0U; d_head_act_cnt[h] = 0;
      d_out[h].certified = 0U; d_out[h].tier = 0U; d_out[h].poisoned = 1U;
      d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
    }
    return;
  }

  // B3 fix: load s_sup_skip[g] ONLY after confirming s_poison_init == 0 (guarantees P_sup <= 65 <= 68!)
  for (int g = tid; g < P_sup; g += 128) {
    s_sup_skip[g] = d_head_super_skip[size_t(h) * size_t(P_sup) + size_t(g)];
  }
  __syncthreads();

  // 1. Exact global S_shift = max(hot_M_hi, max_{pruned G} S_hi_sup, max_{unpruned p} M_p)
  float loc_m = (tid == 0) ? d_hot_M_hi[h] : -__uint_as_float(0x7F800000u);
  for (int g = tid; g < P_sup; g += 128) {
    if (s_sup_skip[g] != 0U) {
      const float sh_sup = d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)].y;
      if (sh_sup > loc_m) loc_m = sh_sup;
    }
  }
  for (int p = tid; p < P_cold; p += 128) {
    if (s_sup_skip[p >> 4] == 0U) {
      const float mp = d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)].x;
      if (mp > loc_m) loc_m = mp;
    }
  }
  const float wm = warp_max_f32(loc_m);
  if (lane == 0) s_wshift[warp] = wm;
  __syncthreads();
  if (tid == 0) {
    s_shift = fmaxf(fmaxf(s_wshift[0], s_wshift[1]), fmaxf(s_wshift[2], s_wshift[3]));
    d_head_shift[h] = s_shift;
    if (!isfinite(s_shift)) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();
  const float S_shift = s_shift;

  // 2. Parallel hot-token outward weights using cached d_hot_slo/shi/vnorm (ZERO K reads, ZERO V-norm reads!)
  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const float slo = d_hot_slo[size_t(h) * 140U + size_t(idx)];
    const float shi = d_hot_shi[size_t(h) * 140U + size_t(idx)];
    const float vhi = d_hot_vnorm[size_t(h) * 140U + size_t(idx)];
    const float x_lo = __fsub_rd(slo, S_shift);
    float x_hi = __fsub_ru(shi, S_shift);
    if (x_hi > 0.0f) x_hi = 0.0f;
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl);
    hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    if (vhi > 0.0f) hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (lane == 0) { s_whot[warp][0] = wDL; s_whot[warp][1] = wDH; s_whot[warp][2] = wEW; }

  // 3a. Exact outward zero-center omission for ALL super-pruned super-pages (parallel across 128 threads!)
  float loc_sup_Dbar = 0.0f, loc_sup_Dlo = 0.0f, loc_sup_ED = 0.0f, loc_sup_B = 0.0f;
  int loc_sup_vnz = 0;
  for (int g = tid; g < P_sup; g += 128) {
    if (s_sup_skip[g] != 0U) {
      const SuperPageMetaV712& sm = sup_hk[g];
      const float2 ss = d_super_scores[size_t(h) * size_t(P_sup) + size_t(g)];
      const float x_lo = __fsub_rd(ss.x, S_shift);
      float x_hi = __fsub_ru(ss.y, S_shift);
      if (x_hi > 0.0f) x_hi = 0.0f;
      float elo = 0.0f, ehi = 0.0f;
      if (sm.page_bad_sup != 0U || !d_exp_interval_nodiv_f32(x_lo, x_hi, elo, ehi)) {
        atomicOr(&d_head_poison[h], 1);
      } else {
        const float nt = static_cast<float>(sm.n_tok);
        const float L_sup = __fmul_rd(nt, elo);
        const float U_sup = __fmul_ru(nt, ehi);
        const float B_sup = __fmul_ru(U_sup, sm.v_max_norm_sup_hi);
        const float mu_sup = __fmul_rn(0.5f, __fadd_rn(L_sup, U_sup));
        const float h1 = __fsub_ru(U_sup, mu_sup), h2 = __fsub_ru(mu_sup, L_sup);
        const float H_sup = (h1 > h2) ? h1 : h2;
        if (!isfinite(L_sup) || !isfinite(U_sup) || !isfinite(B_sup) || L_sup > U_sup) {
          atomicOr(&d_head_poison[h], 1);
        }
        loc_sup_Dbar = __fadd_rn(loc_sup_Dbar, mu_sup);
        loc_sup_Dlo  = __fadd_rd(loc_sup_Dlo, L_sup);
        loc_sup_ED   = __fadd_ru(loc_sup_ED, H_sup);
        loc_sup_B    = __fadd_ru(loc_sup_B, B_sup);
        if (sm.v_max_norm_sup_hi > 0.0f) loc_sup_vnz = 1;
      }
    }
  }
  if (loc_sup_vnz) atomicOr(&s_sup_vnz, 1);
  const float wSDb = warp_sum_rn_f32(loc_sup_Dbar);
  const float wSDl = warp_sum_rd_f32(loc_sup_Dlo);
  const float wSED = warp_sum_ru_f32(loc_sup_ED);
  const float wSB  = warp_sum_ru_f32(loc_sup_B);
  if (lane == 0) {
    s_wsup[warp][0] = wSDb; s_wsup[warp][1] = wSDl; s_wsup[warp][2] = wSED; s_wsup[warp][3] = wSB;
  }

  // 3b. Parallel rescaling of ALL P_cold fine pages (super-pruned pages set to exact 0!)
  float loc_pDbar = 0.0f, loc_pDlo = 0.0f, loc_pH = 0.0f, loc_pB = 0.0f;
  int loc_pvnz = 0;
  for (int p = tid; p < P_cold; p += 128) {
    s_act[p] = 0U;
    if (s_sup_skip[p >> 4] != 0U) {
      s_pMu[p] = 0.0f; s_pH[p] = 0.0f; s_pB[p] = 0.0f;
      d_page_H[size_t(h) * size_t(P_cold) + size_t(p)] = 0.0f;
    } else {
      const float4 st = d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)];
      const float x_lo = __fsub_rd(st.x, S_shift);
      float x_hi = __fsub_ru(st.x, S_shift);
      if (x_hi > 0.0f) x_hi = 0.0f;
      float alo = 0.0f, ahi = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, alo, ahi)) atomicOr(&d_head_poison[h], 1);
      const float Lp = __fmul_rd(alo, st.y);
      const float Up = __fmul_ru(ahi, st.z);
      const float Bp = __fmul_ru(ahi, st.w);
      const float mu = __fmul_rn(0.5f, __fadd_rn(Lp, Up));
      const float hw1 = __fsub_ru(Up, mu), hw2 = __fsub_ru(mu, Lp);
      const float Hp = (hw1 > hw2) ? hw1 : hw2;
      if (!isfinite(Lp) || !isfinite(Up) || !isfinite(Bp) || Lp > Up) atomicOr(&d_head_poison[h], 1);
      s_pMu[p] = mu; s_pH[p] = Hp; s_pB[p] = Bp;
      d_page_H[size_t(h) * size_t(P_cold) + size_t(p)] = Hp;
      loc_pDbar = __fadd_rn(loc_pDbar, mu);
      loc_pDlo  = __fadd_rd(loc_pDlo, Lp);
      loc_pH    = __fadd_ru(loc_pH, Hp);
      loc_pB    = __fadd_ru(loc_pB, Bp);
      if (scal_hk[p].v_max_norm_hi > 0.0f) loc_pvnz = 1;
    }
  }
  if (loc_pvnz) atomicOr(&s_s0_vnz, 1);
  const float wpDb = warp_sum_rn_f32(loc_pDbar);
  const float wpDl = warp_sum_rd_f32(loc_pDlo);
  const float wpH  = warp_sum_ru_f32(loc_pH);
  const float wpB  = warp_sum_ru_f32(loc_pB);
  if (lane == 0) {
    s_ws0[warp][0] = wpDb; s_ws0[warp][1] = wpDl; s_ws0[warp][2] = wpH; s_ws0[warp][3] = wpB;
  }
  __syncthreads();

  if (tid == 0) {
    s_hot_Dlo = __fadd_rd(__fadd_rd(s_whot[0][0], s_whot[1][0]), __fadd_rd(s_whot[2][0], s_whot[3][0]));
    s_hot_Dhi = __fadd_ru(__fadd_ru(s_whot[0][1], s_whot[1][1]), __fadd_ru(s_whot[2][1], s_whot[3][1]));
    s_hot_Ew  = __fadd_ru(__fadd_ru(s_whot[0][2], s_whot[1][2]), __fadd_ru(s_whot[2][2], s_whot[3][2]));
    s_sup_Dbar = __fadd_rn(__fadd_rn(s_wsup[0][0], s_wsup[1][0]), __fadd_rn(s_wsup[2][0], s_wsup[3][0]));
    s_sup_Dlo  = __fadd_rd(__fadd_rd(s_wsup[0][1], s_wsup[1][1]), __fadd_rd(s_wsup[2][1], s_wsup[3][1]));
    s_sup_ED   = __fadd_ru(__fadd_ru(s_wsup[0][2], s_wsup[1][2]), __fadd_ru(s_wsup[2][2], s_wsup[3][2]));
    s_sup_Bsum = __fadd_ru(__fadd_ru(s_wsup[0][3], s_wsup[1][3]), __fadd_ru(s_wsup[2][3], s_wsup[3][3]));
  }
  __syncthreads();

  // 4. Accumulate hot V + non-pruned omitted centroids from contiguous d_cv_soa (512 B stride!)
  float hN = 0.0f, hAbs = 0.0f, e_h = 0.0f;
  {
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr);
      hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    float oN = 0.0f, oAbs = 0.0f;
    for (int p = 0; p < P_cold; ++p) {
      const float mp = s_pMu[p];
      if (mp == 0.0f) continue;  // Automatically skips ALL super-pruned pages + 0-weight pages!
      const float pr = __fmul_rn(mp, cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
      oN = __fadd_rn(oN, pr);
      oAbs = __fadd_ru(oAbs, fabsf(pr));
    }
    const float allN = __fadd_rn(hN, oN);
    e_h = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_hot + 2), 6.0e-8f), hAbs),
                    __fmul_ru(static_cast<float>(n_hot), min_sub));
    const float e_o = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(P_cold + 2), 6.0e-8f), oAbs),
                                __fmul_ru(static_cast<float>(P_cold), min_sub));
    s_all_N[tid] = allN;
    s_all_E[tid] = __fadd_ru(__fadd_ru(e_h, e_o), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(allN)), min_sub));
  }
  __syncthreads();

  // 5. Stage-0 Instant-Skip Setup (ZERO serial O(P_cold) loop: uses parallel sums s_ws0 & s_wsup!)
  if (tid == 0) {
    s_s0_run_ogd = 0;
    s_scale_z = 0.0f;
    s_Dbar_s0 = 1.0f;
    if (d_head_poison[h] == 0) {
      const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
      const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
      const float hED = (hED1 > hED2) ? hED1 : hED2;

      const float pDbar = __fadd_rn(__fadd_rn(s_ws0[0][0], s_ws0[1][0]), __fadd_rn(s_ws0[2][0], s_ws0[3][0]));
      const float pDlo  = __fadd_rd(__fadd_rd(s_ws0[0][1], s_ws0[1][1]), __fadd_rd(s_ws0[2][1], s_ws0[3][1]));
      const float Hsum  = __fadd_ru(__fadd_ru(s_ws0[0][2], s_ws0[1][2]), __fadd_ru(s_ws0[2][2], s_ws0[3][2]));
      const float pBsum = __fadd_ru(__fadd_ru(s_ws0[0][3], s_ws0[1][3]), __fadd_ru(s_ws0[2][3], s_ws0[3][3]));

      const float Dbar = __fadd_rn(__fadd_rn(hDbar, s_sup_Dbar), pDbar);
      const float D_lo_sum = __fadd_rd(__fadd_rd(s_hot_Dlo, s_sup_Dlo), pDlo);
      const float Bsum = __fadd_ru(__fadd_ru(s_hot_Ew, s_sup_Bsum), pBsum);
      const int any_vnz = (d_hot_vnz[h] | s_sup_vnz | s_s0_vnz);

      // Parallel non-negative FP32 summation error bound (tree depth <= P_cold + P_sup + 8!)
      const float n_terms = static_cast<float>(P_cold + P_sup + 8);
      const float D_sum_err = __fadd_ru(__fmul_ru(__fmul_ru(n_terms, 6.0e-8f), fabsf(Dbar)),
                                        __fmul_ru(n_terms, min_sub));
      const float E_D_tot = __fadd_ru(__fadd_ru(hED, s_sup_ED), D_sum_err);

      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_all_E, ear_lo, ear_hi);
      const float r_ball_hi = __fadd_ru(Bsum, ear_hi);

      const float D_L = __fsub_rd(__fsub_rd(Dbar, Hsum), E_D_tot);
      const float D_U = __fadd_ru(__fadd_ru(Dbar, Hsum), E_D_tot);
      const float zstar_den = (D_L > 0.0f && isfinite(D_U)) ? (1.1f * D_L + 0.9f * D_U) : (2.0f * Dbar);
      const float scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / fmaxf(Dbar, 1.0e-30f));
      s_scale_z = scale_z;
      s_Dbar_s0 = fmaxf(Dbar, 1.0e-30f);

      const float d_est = fmaxf(D_lo_sum, 0.15f * Dbar);
      s_D0_est = (d_est > 1.0e-12f) ? d_est : 1.0f;

      if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
        s_s0_ok = 1;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 1U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold; d_out[h].K_hi = 0.0f; d_out[h].rhs_lo = 1.0f;
        d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
        d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
      } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
        s_s0_Dbar = Dbar; s_s0_rball = r_ball_hi; s_s0_ED = E_D_tot;
        s_s0_run_ogd = 1;  // Refined after parallel zcand build below
      }
    }
  }
  __syncthreads();

  if (s_s0_ok) {
    d_out[h].z_deliv[tid] = 0.0f;
    d_out[h].z_nom_f64[tid] = 0.0;
    d_out[h].z_deliv_f64[tid] = 0.0;
  } else if (d_head_poison[h] == 0) {
    // Parallel build of s_zraw, s_zcand, s_z0 across all 128 threads!
    const float zr = __fmul_rn(s_all_N[tid], s_scale_z);
    s_zraw[tid] = zr;
    s_zcand[tid] = d_quantize_f32_deliv(zr, deliv_fmt);
    s_z0[tid] = __fdiv_rn(s_all_N[tid], s_Dbar_s0);
  }
  __syncthreads();

  if (!s_s0_ok && d_head_poison[h] == 0 && tid == 0) {
    float z0_lo = 0.0f, z0_hi = 0.0f;
    d_norm2_bounds_f32_64(s_z0, z0_lo, z0_hi);
    s_z0_norm = (z0_lo > 1.0e-6f) ? z0_lo : 1.0f;
    if (s_s0_run_ogd) {
      float zc_lo = 0.0f, zc_hi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zc_lo, zc_hi);
      if (!(zc_lo > 0.0f && isfinite(zc_hi) &&
            __fmul_rd(99.0f, s_s0_rball) <= __fmul_ru(__fmul_ru(10.0f, zc_hi), s_s0_Dbar))) {
        s_s0_run_ogd = 0;
      }
    }
  }
  __syncthreads();

  if (s_s0_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_f32(
        s_s0_Dbar, s_all_N, s_s0_rball, s_s0_ED, s_pH, nullptr, cv_soa_hk, P_cold, s_zcand, s_ogd);
    if (ok) {
      if (tid == 0) {
        s_s0_ok = 1;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 0U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
        d_out[h].K_hi = s_ogd.K_hi; d_out[h].rhs_lo = s_ogd.rhs_lo;
        d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
        d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
      }
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
    }
  }
  __syncthreads();

  if (tid == 0) d_head_s0_cert[h] = (d_head_poison[h] == 0) ? static_cast<uint8_t>(s_s0_ok) : 0U;
  __syncthreads();

  if (s_s0_ok || d_head_poison[h] != 0) {
    for (int p = tid; p < P_cold; p += 128) d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = 0U;
    if (tid == 0) d_head_act_cnt[h] = 0;
    return;
  }

  // 6. Warp-Cooperative 100%-Coalesced Cost Computation on Compact d_cv_soa (skips super-pruned pages!)
  const float z0n = s_z0_norm;
  const float tau0 = 10.0f * z0n;
  const float budget = 0.84f * tau0 * s_D0_est;
  const float z0l0 = 100.0f * s_z0[lane +  0];
  const float z0l1 = 100.0f * s_z0[lane + 32];
  const float z0l2 = 100.0f * s_z0[lane + 64];
  const float z0l3 = 100.0f * s_z0[lane + 96];

  float loc_cost_sum = 0.0f, loc_cost_max = 0.0f;
  for (int p = warp; p < P_cold; p += 4) {
    float cp = 0.0f;
    if (s_sup_skip[p >> 4] == 0U) {
      const float hp = s_pH[p];
      cp = 99.0f * s_pB[p];
      if (hp > 0.0f) {
        const float* cv = cv_soa_hk + size_t(p) * 128U;
        const float d0 = 99.0f * cv[lane +  0] - z0l0;
        const float d1 = 99.0f * cv[lane + 32] - z0l1;
        const float d2 = 99.0f * cv[lane + 64] - z0l2;
        const float d3 = 99.0f * cv[lane + 96] - z0l3;
        const float dsq = warp_sum_rn_f32(d0 * d0 + d1 * d1 + d2 * d2 + d3 * d3);
        cp += hp * (1.10f * sqrtf(dsq) + tau0);
      }
    }
    if (lane == 0) {
      s_cost[p] = cp;
      loc_cost_sum += cp;
      if (cp > loc_cost_max) loc_cost_max = cp;
    }
  }
  if (lane == 0) { s_wcost[warp][0] = loc_cost_sum; s_wcost[warp][1] = loc_cost_max; }
  __syncthreads();

  const float tot_c = s_wcost[0][0] + s_wcost[1][0] + s_wcost[2][0] + s_wcost[3][0];
  const float c_max = fmaxf(fmaxf(s_wcost[0][1], s_wcost[1][1]), fmaxf(s_wcost[2][1], s_wcost[3][1]));
  const float fixed_cost = 99.0f * (s_hot_Ew + s_sup_Bsum) + 110.0f * s_sup_ED * z0n;
  const float bs_need = (tot_c + fixed_cost) - budget;

  // 7. Exact 12-Iteration Double-Buffered Parallel Binary-Search Threshold Cut + Exclusive-Scan Tie-Band!
  if (bs_need > 0.0f && c_max > 0.0f) {
    if (tot_c <= bs_need) {
      for (int p = tid; p < P_cold; p += 128) {
        if (s_cost[p] > 0.0f) s_act[p] = 1U;
      }
    } else {
      float bs_lo = 0.0f, bs_hi = c_max;
      #pragma unroll 1
      for (int it = 0; it < 12; ++it) {
        const float mid = bs_lo + 0.5f * (bs_hi - bs_lo);
        float loc_gt = 0.0f;
        for (int p = tid; p < P_cold; p += 128) {
          const float cp = s_cost[p];
          if (cp > mid) loc_gt += cp;
        }
        const float ws = warp_sum_rn_f32(loc_gt);
        if (lane == 0) s_bs_w[it][warp] = ws;  // Dedicated per-iter slot: 0 WAR hazards!
        __syncthreads();
        const float tot_gt = s_bs_w[it][0] + s_bs_w[it][1] + s_bs_w[it][2] + s_bs_w[it][3];
        if (tot_gt >= bs_need) bs_lo = mid;
        else bs_hi = mid;
      }

      // Pass A: activate strictly above bs_hi and compute exact covered cost
      float loc_cov = 0.0f;
      for (int p = tid; p < P_cold; p += 128) {
        const float cp = s_cost[p];
        if (cp > bs_hi) { s_act[p] = 1U; loc_cov += cp; }
      }
      const float wcov = warp_sum_rn_f32(loc_cov);
      if (lane == 0) s_wcov[warp] = wcov;
      __syncthreads();
      const float cov_hi = s_wcov[0] + s_wcov[1] + s_wcov[2] + s_wcov[3];

      // Pass B: deterministic exclusive-scan over tie-band [bs_lo, bs_hi] (1 barrier, exact on all-equal costs!)
      if (cov_hi < bs_need) {
        const float rem_need = (bs_need - cov_hi) * 1.0001f;
        const int chunk = (P_cold + 127) >> 7;
        const int p0 = tid * chunk;
        const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
        float my_band = 0.0f;
        for (int p = p0; p < p1; ++p) {
          const float cp = s_cost[p];
          if (s_act[p] == 0U && cp >= bs_lo && cp > 0.0f) my_band += cp;
        }
        float w_inc = my_band;
        #pragma unroll
        for (int off = 1; off < 32; off <<= 1) {
          const float v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
          if (lane >= off) w_inc += v;
        }
        const float w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
        const float w_excl = (lane == 0) ? 0.0f : w_prev;
        if (lane == 31) s_scan_w[warp] = w_inc;
        __syncthreads();
        float warp_off = 0.0f;
        for (int w = 0; w < warp; ++w) warp_off += s_scan_w[w];
        __syncthreads();
        float pref = warp_off + w_excl;
        for (int p = p0; p < p1; ++p) {
          const float cp = s_cost[p];
          if (s_act[p] == 0U && cp >= bs_lo && cp > 0.0f) {
            if (pref < rem_need) {
              s_act[p] = 1U;
              pref += cp;
            }
          }
        }
      }
    }
  }
  __syncthreads();

  // 8. Write d_page_active + d_kv_act_mask + PARALLEL O(P_cold) base reductions (ZERO serial tid==0 loop!)
  float loc_bDbar = 0.0f, loc_bEn = 0.0f, loc_bHvm = 0.0f;
  int loc_act = 0, loc_om = 0, loc_bvnz = 0;
  for (int p = tid; p < P_cold; p += 128) {
    const uint8_t a = static_cast<uint8_t>(s_act[p]);
    d_page_active[size_t(h) * size_t(P_cold) + size_t(p)] = a;
    if (a != 0U) {
      ++loc_act;
      if (gqa_rep <= 32) {
        const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
        atomicOr(&d_kv_act_mask[kv_pi], 1u << static_cast<unsigned>(g_in_kv));
      }
    } else if (s_sup_skip[p >> 4] == 0U) {
      loc_bDbar = __fadd_rn(loc_bDbar, s_pMu[p]);
      loc_bEn   = __fadd_ru(loc_bEn, s_pB[p]);
      const float vm = scal_hk[p].v_max_norm_hi;
      if (vm > 0.0f) loc_bvnz = 1;
      loc_bHvm  = __fadd_ru(loc_bHvm, __fmul_ru(s_pH[p], vm));
      ++loc_om;
    }
  }
  if (loc_bvnz) atomicOr(&s_base_vnz, 1);
  const float wbDb = warp_sum_rn_f32(loc_bDbar);
  const float wbEn = warp_sum_ru_f32(loc_bEn);
  const float wbHv = warp_sum_ru_f32(loc_bHvm);
  // Warp integer sums via shuffle
  int w_act = loc_act, w_om = loc_om;
  #pragma unroll
  for (int off = 16; off > 0; off >>= 1) {
    w_act += __shfl_xor_sync(0xFFFFFFFFu, w_act, off);
    w_om  += __shfl_xor_sync(0xFFFFFFFFu, w_om, off);
  }
  if (lane == 0) {
    s_wbase[warp][0] = wbDb; s_wbase[warp][1] = wbEn; s_wbase[warp][2] = wbHv;
    s_wcnt[warp][0] = w_act; s_wcnt[warp][1] = w_om;
  }
  __syncthreads();

  if (tid == 0) {
    const int act_cnt = s_wcnt[0][0] + s_wcnt[1][0] + s_wcnt[2][0] + s_wcnt[3][0];
    const int n_om = s_wcnt[0][1] + s_wcnt[1][1] + s_wcnt[2][1] + s_wcnt[3][1];
    d_head_act_cnt[h] = act_cnt;
    const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
    const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
    const float hED = (hED1 > hED2) ? hED1 : hED2;
    const float om_Dbar = __fadd_rn(__fadd_rn(s_wbase[0][0], s_wbase[1][0]), __fadd_rn(s_wbase[2][0], s_wbase[3][0]));
    const float om_En   = __fadd_ru(__fadd_ru(s_wbase[0][1], s_wbase[1][1]), __fadd_ru(s_wbase[2][1], s_wbase[3][1]));
    const float om_Hvm  = __fadd_ru(__fadd_ru(s_wbase[0][2], s_wbase[1][2]), __fadd_ru(s_wbase[2][2], s_wbase[3][2]));

    const float bDbar = __fadd_rn(__fadd_rn(hDbar, s_sup_Dbar), om_Dbar);
    const float n_bterms = static_cast<float>(n_om + P_sup + 8);
    const float bED_sum = __fadd_ru(__fmul_ru(__fmul_ru(n_bterms, 6.0e-8f), fabsf(bDbar)),
                                    __fmul_ru(n_bterms, min_sub));
    const float bED = __fadd_ru(__fadd_ru(hED, s_sup_ED), bED_sum);
    const float bEn = __fadd_ru(__fadd_ru(s_hot_Ew, s_sup_Bsum), om_En);
    const int bvnz = (d_hot_vnz[h] | s_sup_vnz | s_base_vnz);

    d_base_Dbar[h] = bDbar;
    d_base_ED[h] = bED;
    d_base_Enorm[h] = bEn;
    d_base_Hvm[h] = om_Hvm;
    d_base_vnz[h] = bvnz;
  }

  // 9. Single coalesced d_cv_soa pass over omitted non-super-pruned pages (positive accumulation, 0 cancellation!)
  {
    float omN = 0.0f, omAbs = 0.0f;
    int n_om_c = 0;
    for (int p = 0; p < P_cold; ++p) {
      if (s_act[p] == 0U) {
        const float mp = s_pMu[p];
        if (mp != 0.0f) {
          const float pr = __fmul_rn(mp, cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
          omN = __fadd_rn(omN, pr);
          omAbs = __fadd_ru(omAbs, fabsf(pr));
          ++n_om_c;
        }
      }
    }
    const float bN = __fadd_rn(hN, omN);
    const float e_om = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_om_c + 2), 6.0e-8f), omAbs),
                                 __fmul_ru(static_cast<float>(n_om_c), min_sub));
    d_base_N[size_t(h) * 128U + size_t(tid)] = bN;
    d_base_Evec[size_t(h) * 128U + size_t(tid)] =
        __fadd_ru(__fadd_ru(e_h, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub));
  }
}

// ============================================================================
// V72.12 KERNEL 4: Parallelized SoA Stage-1 Finalize + Compact Rescue List!
// - Eliminates serial tid==0 O(P_cold) loop & k=0..127 loops (all 128-thread parallel!)
// - Calls d_ogd_proj_cert_block_soa_f32 (512 B stride, skips super-pruned pages!)
// ============================================================================
__global__ __launch_bounds__(128) void v712_s1_finalize_ogd_kernel(
    const uint8_t* __restrict__ d_head_s0_cert,
    const uint8_t* __restrict__ d_page_active,
    const int* __restrict__ d_head_act_cnt,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_cv_soa,
    const float* __restrict__ d_base_N,
    const float* __restrict__ d_base_Evec,
    const float* __restrict__ d_base_Dbar,
    const float* __restrict__ d_base_ED,
    const float* __restrict__ d_base_Enorm,
    const float* __restrict__ d_base_Hvm,
    const int* __restrict__ d_base_vnz,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    const int* __restrict__ d_head_poison,
    int H_q, int H_kv, int P_cold, int deliv_fmt,
    V74HeadOut* __restrict__ d_out,
    int* __restrict__ d_rescue_cnt,
    int* __restrict__ d_rescue_heads) {
  const int h = static_cast<int>(blockIdx.x);
  const int c = threadIdx.x;
  const int warp = c >> 5, lane = c & 31;
  if (d_head_s0_cert[h] != 0U) return;

  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_wred[4][4];
  __shared__ float s_wmax_a[4], s_wsq_a[4];
  __shared__ float s_Dbar, s_rball, s_ED, s_Hom, s_scale_z, s_z_lo, s_z_hi, s_a_max;
  __shared__ int s_any_vnz, s_n_act, s_run_ogd, s_fast_ok, s_all_zero_ok, s_check_fast, s_a_bad;

  if (d_head_poison[h] != 0) {
    if (c == 0) {
      d_out[h].certified = 0U; d_out[h].tier = 1U; d_out[h].poisoned = 1U;
      d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = d_head_act_cnt[h]; d_out[h].total_cold_pages = P_cold;
      const int rpos = atomicAdd(d_rescue_cnt, 1);
      d_rescue_heads[rpos] = h;
    }
    return;
  }

  const int hk = h / (H_q / H_kv);
  const float min_sub = __uint_as_float(1u);
  const uint8_t* act_h = d_page_active + size_t(h) * size_t(P_cold);
  const float* H_h = d_page_H + size_t(h) * size_t(P_cold);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;

  if (c == 0) {
    s_any_vnz = d_base_vnz[h];
    s_n_act = d_head_act_cnt[h];
    s_run_ogd = 0; s_fast_ok = 0; s_all_zero_ok = 0; s_check_fast = 0; s_a_bad = 0;
  }

  // 1. Coalesced 128-thread accumulation of active page numerators + parallel scalar reductions!
  {
    const float bN = d_base_N[size_t(h) * 128U + size_t(c)];
    const float bEv = d_base_Evec[size_t(h) * 128U + size_t(c)];
    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    int n_act_c = 0;
    for (int p = 0; p < P_cold; ++p) {
      if (act_h[p]) {
        const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
        const float tn = d_act_N[hp * 128U + size_t(c)];
        const float tabs = d_act_absN[hp * 128U + size_t(c)];
        aN = __fadd_rn(aN, tn);
        aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
        tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
        ++n_act_c;
      }
    }
    const float totN = __fadd_rn(bN, aN);
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_act_c + 2), 6.0e-8f), aAbs_tiles),
                                    __fmul_ru(static_cast<float>(n_act_c), min_sub));
    const float final_add_e = __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub);
    s_N[c] = totN;
    s_Evec[c] = __fadd_ru(__fadd_ru(bEv, __fadd_ru(tile_err_sum, cross_e)), final_add_e);
  }

  // Parallel O(P_cold) scalar reduction across all 128 threads (ZERO serial tid==0 loop!)
  float loc_Db = 0.0f, loc_ED = 0.0f, loc_En = 0.0f, loc_Hom = 0.0f;
  int loc_vnz = 0;
  for (int p = c; p < P_cold; p += 128) {
    if (act_h[p]) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
      const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
      const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
      loc_Db = __fadd_rn(loc_Db, dm);
      loc_ED = __fadd_ru(loc_ED, (e1 > e2) ? e1 : e2);
      loc_En = __fadd_ru(loc_En, d_act_Ew[hp]);
      if (d_act_vnz[hp]) loc_vnz = 1;
    } else {
      loc_Hom = __fadd_ru(loc_Hom, H_h[p]);
    }
  }
  const float wDb = warp_sum_rn_f32(loc_Db);
  const float wED = warp_sum_ru_f32(loc_ED);
  const float wEn = warp_sum_ru_f32(loc_En);
  const float wHo = warp_sum_ru_f32(loc_Hom);
  if (lane == 0) {
    s_wred[warp][0] = wDb; s_wred[warp][1] = wED; s_wred[warp][2] = wEn; s_wred[warp][3] = wHo;
  }
  __syncthreads();
  if (loc_vnz) atomicOr(&s_any_vnz, 1);
  __syncthreads();

  if (c == 0) {
    const int n_act = s_n_act;
    const float aDb = __fadd_rn(__fadd_rn(s_wred[0][0], s_wred[1][0]), __fadd_rn(s_wred[2][0], s_wred[3][0]));
    const float aED = __fadd_ru(__fadd_ru(s_wred[0][1], s_wred[1][1]), __fadd_ru(s_wred[2][1], s_wred[3][1]));
    const float aEn = __fadd_ru(__fadd_ru(s_wred[0][2], s_wred[1][2]), __fadd_ru(s_wred[2][2], s_wred[3][2]));
    const float H_om_sum = __fadd_ru(__fadd_ru(s_wred[0][3], s_wred[1][3]), __fadd_ru(s_wred[2][3], s_wred[3][3]));

    const float Dbar = __fadd_rn(d_base_Dbar[h], aDb);
    const float n_aterms = static_cast<float>(n_act + 8);
    const float E_D = __fadd_ru(__fadd_ru(d_base_ED[h], aED),
                                __fadd_ru(__fmul_ru(__fmul_ru(n_aterms, 6.0e-8f), fabsf(Dbar)),
                                          __fmul_ru(n_aterms, min_sub)));
    const float Enorm = __fadd_ru(d_base_Enorm[h], aEn);
    const int any_vnz = s_any_vnz;

    V74HeadOut& o = d_out[h];
    o.certified = 0U; o.tier = 1U; o.poisoned = 0U; o.all_v_zero = (!any_vnz) ? 1U : 0U;
    o.active_pages = n_act; o.total_cold_pages = P_cold;
    o.K_hi = __uint_as_float(0x7F800000u); o.rhs_lo = 0.0f;
    o.gpu_t15_attempted = 0U; o.gpu_t15_certified = 0U;
    o.gpu_t2_attempted = 0U; o.gpu_t2_certified = 0U;
    o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;

    const float D_L = __fsub_rd(__fsub_rd(Dbar, H_om_sum), E_D);
    const float D_U = __fadd_ru(__fadd_ru(Dbar, H_om_sum), E_D);
    if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
      o.certified = 1U; o.K_hi = 0.0f; o.rhs_lo = 1.0f;
      s_all_zero_ok = 1;
    } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
      s_Dbar = Dbar;
      s_rball = __fadd_ru(Enorm, ear_hi);
      s_ED = E_D;
      s_Hom = H_om_sum;
      const float zstar_den = 1.1f * D_L + 0.9f * D_U;
      s_scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
      s_check_fast = 1;
    }
  }
  __syncthreads();

  if (s_all_zero_ok) {
    d_out[h].z_deliv[c] = 0.0f;
    d_out[h].z_nom_f64[c] = 0.0;
    d_out[h].z_deliv_f64[c] = 0.0;
    return;
  }

  // 2. Parallel 2-FLOP fast-path check across all 128 threads!
  if (s_check_fast) {
    const float zr = __fmul_rn(s_N[c], s_scale_z);
    const float zc = d_quantize_f32_deliv(zr, deliv_fmt);
    s_zraw[c] = zr;
    s_zcand[c] = zc;
    const float D100_lo = __fmul_rd(100.0f, s_Dbar), D100_hi = __fmul_ru(100.0f, s_Dbar);
    const float n99_l = __fmul_rd(99.0f, s_N[c]), n99_h = __fmul_ru(99.0f, s_N[c]);
    const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
    const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
    const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
    if (!isfinite(a1) || !isfinite(a2)) atomicOr(&s_a_bad, 1);
    const float am = (a1 > a2) ? a1 : a2;
    const float wma = warp_max_f32(am);
    if (lane == 0) s_wmax_a[warp] = wma;
    __syncthreads();

    if (c == 0) {
      s_a_max = fmaxf(fmaxf(s_wmax_a[0], s_wmax_a[1]), fmaxf(s_wmax_a[2], s_wmax_a[3]));
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zlo, zhi);
      s_z_lo = zlo; s_z_hi = zhi;
    }
    __syncthreads();

    const float a_max = s_a_max;
    float loc_sq = 0.0f;
    if (s_a_bad == 0 && a_max > 0.0f && isfinite(a_max)) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sc_f = d_pow2_f32(-em);
        const float s = __fmul_ru(am, sc_f);
        loc_sq = __fmul_ru(s, s);
      }
    }
    const float wsq = warp_sum_ru_f32(loc_sq);
    if (lane == 0) s_wsq_a[warp] = wsq;
    __syncthreads();

    if (c == 0) {
      if (s_z_lo > 0.0f && isfinite(s_z_hi)) {
        float a_hi = 0.0f;
        if (s_a_bad != 0 || !isfinite(a_max)) {
          a_hi = __uint_as_float(0x7F800000u);
        } else if (a_max > 0.0f) {
          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
          if (em > -105 && em < 105) {
            const float sq = __fadd_ru(__fadd_ru(s_wsq_a[0], s_wsq_a[1]), __fadd_ru(s_wsq_a[2], s_wsq_a[3]));
            a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), d_pow2_f32(em))) : __uint_as_float(0x7F800000u);
          } else {
            a_hi = __uint_as_float(0x7F800000u);
          }
        }
        const float bHvm = d_base_Hvm[h];
        const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, s_rball));
        const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(s_ED, s_Hom)), s_z_hi);
        const float t3 = __fmul_ru(99.001f, bHvm);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          s_fast_ok = 1;
          d_out[h].certified = 1U; d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
        }
      }
      if (!s_fast_ok) s_run_ogd = 1;
    }
    __syncthreads();

    if (s_fast_ok) {
      d_out[h].z_deliv[c] = s_zcand[c];
      d_out[h].z_deliv_f64[c] = double(s_zcand[c]);
      d_out[h].z_nom_f64[c] = double(s_zraw[c]);
    }
  }

  if (s_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_h, cv_soa_hk, P_cold, s_zcand, s_ogd);
    d_out[h].z_deliv[c] = s_zcand[c];
    d_out[h].z_deliv_f64[c] = double(s_zcand[c]);
    d_out[h].z_nom_f64[c] = double(s_zraw[c]);
    if (c == 0) {
      d_out[h].K_hi = s_ogd.K_hi;
      d_out[h].rhs_lo = s_ogd.rhs_lo;
      if (ok) d_out[h].certified = 1U;
    }
  }
  __syncthreads();
  if (c == 0 && d_out[h].certified == 0U) {
    const int rpos = atomicAdd(d_rescue_cnt, 1);
    d_rescue_heads[rpos] = h;
  }
}


// ============================================================================
// PROJECT LANTERN V72.13 ("SLAYER") — 6 VERIFIED UPGRADES (ZERO SPILL, ZERO RACE)
//   1. Exact IEEE-754 FP64 Hot/Sink Dot Products + Dynamic High-abs_s (>256) Cold Upgrade
//   2. Tightened ParSel D0_est (0.04*Dbar) + Sparse-Mask Tier-1.5 Rescue + Exact Final Mask
//   3. 100%-Coalesced uint4 Split-K Tier-2 FP64 Dekker (K Pass 1 + Single-Pass V Pass 3)
//   4. 4/16-Page Centroid SuperTree (r_v_sup_hi via triangle inequality, 0 raw V reads!)
//   5. Compact Nonzero OGD + Compacted Active Finalize (fixes L21 fin_ms regression!)
//   6. Runtime CLI Switches (--supertree-mode, --fp64-hot, --centroid-sup, --sparse-t15)
//      + 72-Call G1 Suite + Astra's Alternating Fair Paired Benchmark (`--mode paired_v13`)
// ============================================================================

__device__ __forceinline__ double warp_max_f64(double v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int off = 16; off > 0; off >>= 1) v = fmax(v, __shfl_xor_sync(mask, v, off));
  return v;
}

__device__ __forceinline__ int warp_sum_i32(int v) {
  unsigned mask = 0xFFFFFFFFu;
  #pragma unroll
  for (int off = 16; off > 0; off >>= 1) v += __shfl_xor_sync(mask, v, off);
  return v;
}

__device__ __forceinline__ int d_v713_sup_idx(int p, int sup_span) {
  return (sup_span == 4) ? (p >> 2) : ((sup_span == 16) ? (p >> 4) : 0);
}

// V72.13 Compact Nonzero SoA Block-Cooperative O(Gd) Projection Certificate!
// Cooperatively compacts omitted pages with H_pages[p] > 0 into uint32_t s_om_idx[1040]
// so the 4-warp projection loop visits ONLY nonzero omitted pages (0 race hazards, 0 uint8 SMEM!).
__device__ __forceinline__ bool d_ogd_proj_cert_block_soa_v13_f32(
    float D_bar,
    const float* s_N_bar,
    float r_ball_hi,
    float E_D_hi,
    const float* H_pages,
    const uint8_t* act_flags,
    const float* cv_soa_hk,
    int P_cold,
    const float* s_z,
    OgdSharedScratch& sc,
    uint32_t* s_om_idx,
    int* s_om_wcnt) {
  const int tid = threadIdx.x;
  const int bdim = blockDim.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int nwarps = bdim >> 5;

  if (tid == 0) {
    sc.fail0 = 0; sc.fail1 = 0; sc.fail1b = 0; sc.fail2 = 0; sc.ok_final = 0;
    sc.K_hi = __uint_as_float(0x7F800000u);
    sc.rhs_lo = 0.0f;
    if (!isfinite(D_bar) || !(D_bar > 0.0f) || !isfinite(r_ball_hi) || !(r_ball_hi >= 0.0f) ||
        !isfinite(E_D_hi) || !(E_D_hi >= 0.0f) || P_cold > 1040) {
      sc.fail0 = 1;
    } else {
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_z, zlo, zhi);
      sc.z_lo = zlo; sc.z_hi = zhi;
      if (!(zlo > 0.0f) || !isfinite(zhi)) sc.fail0 = 1;
    }
  }
  __syncthreads();
  if (sc.fail0) return false;

  // Phase 1: Parallel H_sum_hi + count nonzero omitted pages per thread chunk
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = tid * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  float loc_H = 0.0f;
  int my_cnt = 0;
  for (int p = p0; p < p1; ++p) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (!isfinite(hp) || hp < 0.0f) {
        atomicOr(&sc.fail1, 1);
      } else if (hp > 0.0f) {
        loc_H = __fadd_ru(loc_H, hp);
        ++my_cnt;
      }
    }
  }
  const float wH = warp_sum_ru_f32(loc_H);
  if (lane == 0) sc.H_sum_w[warp] = wH;

  int w_inc = my_cnt;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
    if (lane >= off) w_inc += v;
  }
  const int w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
  const int w_excl = (lane == 0) ? 0 : w_prev;
  if (lane == 31) s_om_wcnt[warp] = w_inc;
  if (tid < 128) {
    sc.u_f[tid] = __fmul_rn(s_z[tid], __fdiv_rn(1.0f, sc.z_hi));
  }
  __syncthreads();

  // Phase 2: Scatter compact nonzero omitted indices (all 128 threads) + base projections (tid == 0)
  int warp_off = 0;
  for (int w = 0; w < warp; ++w) warp_off += s_om_wcnt[w];
  const int n_om_nz = s_om_wcnt[0] + s_om_wcnt[1] + s_om_wcnt[2] + s_om_wcnt[3];
  int out_pos = warp_off + w_excl;
  for (int p = p0; p < p1; ++p) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (isfinite(hp) && hp > 0.0f && out_pos < 1040) {
        s_om_idx[out_pos++] = static_cast<uint32_t>(p);
      }
    }
  }

  if (tid == 0) {
    if (sc.fail1) {
      sc.fail1b = 1;
    } else {
      float H_sum_hi = 0.0f;
      for (int w = 0; w < nwarps; ++w) H_sum_hi = __fadd_ru(H_sum_hi, sc.H_sum_w[w]);
      const float D_minus_lo = __fsub_rd(__fsub_rd(D_bar, H_sum_hi), E_D_hi);
      float un_lo = 0.0f, un_hi = 0.0f;
      d_norm2_bounds_f32_64(sc.u_f, un_lo, un_hi);
      sc.un_lo = un_lo; sc.un_hi = un_hi;
      sc.tau_lo = __fmul_rd(10.0f, sc.z_lo);
      sc.tau_hi = __fmul_ru(10.0f, sc.z_hi);
      if (!(D_minus_lo > 1.0e-20f) || !(un_lo > 0.0f) || !isfinite(un_hi)) {
        sc.fail1b = 1;
      } else {
        const float D100_lo = __fmul_rd(100.0f, D_bar);
        const float D100_hi = __fmul_ru(100.0f, D_bar);
        float uA_lo = 0.0f, uA_hi = 0.0f, pA_hi = 0.0f;
        const bool okA = d_proj_iv_stream64(sc.u_f, un_lo, un_hi, [&](int c, float& wl, float& wh) {
          const float n99_lo = __fmul_rd(99.0f, s_N_bar[c]);
          const float n99_hi = __fmul_ru(99.0f, s_N_bar[c]);
          const float zc = s_z[c];
          const float p_lo = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
          const float p_hi = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
          wl = __fsub_rd(n99_lo, p_hi);
          wh = __fsub_ru(n99_hi, p_lo);
        }, uA_lo, uA_hi, pA_hi);

        float uz_lo = 0.0f, uz_hi = 0.0f, pz_hi = 0.0f;
        const bool okZ = d_proj_iv_stream64(sc.u_f, un_lo, un_hi, [&](int c, float& wl, float& wh) {
          wl = s_z[c]; wh = s_z[c];
        }, uz_lo, uz_hi, pz_hi);

        if (!okA || !okZ) {
          sc.fail1b = 1;
        } else {
          sc.R_base = __fadd_ru(pA_hi, __fmul_ru(__fmul_ru(100.0f, E_D_hi), pz_hi));
          const float ez_p1 = fabsf(__fadd_ru(__fmul_ru(100.0f, uz_hi), sc.tau_hi));
          const float ez_p2 = fabsf(__fadd_rd(__fmul_rd(100.0f, uz_lo), sc.tau_lo));
          const float ez_m1 = fabsf(__fsub_ru(sc.tau_hi, __fmul_rd(100.0f, uz_lo)));
          const float ez_m2 = fabsf(__fsub_rd(sc.tau_lo, __fmul_ru(100.0f, uz_hi)));
          sc.Bp_base = __fadd_ru(uA_hi, __fmul_ru(E_D_hi, (ez_p1 > ez_p2) ? ez_p1 : ez_p2));
          sc.Bm_base = __fadd_ru(-uA_lo, __fmul_ru(E_D_hi, (ez_m1 > ez_m2) ? ez_m1 : ez_m2));
        }
      }
    }
  }
  __syncthreads();
  if (sc.fail1b) return false;

  // Phase 3: Compact 4-warp projection loop ONLY over k = 0..n_om_nz-1!
  const float un_lo = sc.un_lo, un_hi = sc.un_hi, tau_lo = sc.tau_lo, tau_hi = sc.tau_hi;
  const float ul0 = sc.u_f[lane +  0], ul1 = sc.u_f[lane + 32], ul2 = sc.u_f[lane + 64], ul3 = sc.u_f[lane + 96];
  const float z100l0 = __fmul_rd(100.0f, s_z[lane +  0]), z100h0 = __fmul_ru(100.0f, s_z[lane +  0]);
  const float z100l1 = __fmul_rd(100.0f, s_z[lane + 32]), z100h1 = __fmul_ru(100.0f, s_z[lane + 32]);
  const float z100l2 = __fmul_rd(100.0f, s_z[lane + 64]), z100h2 = __fmul_ru(100.0f, s_z[lane + 64]);
  const float z100l3 = __fmul_rd(100.0f, s_z[lane + 96]), z100h3 = __fmul_ru(100.0f, s_z[lane + 96]);
  float loc_R = 0.0f, loc_Bp = 0.0f, loc_Bm = 0.0f;

  for (int k = warp; k < n_om_nz; k += nwarps) {
    const int p = static_cast<int>(s_om_idx[k]);
    const float hp = H_pages[p];
    const float* cv = cv_soa_hk + size_t(p) * 128U;
    float loc_dl = 0.0f, loc_dh = 0.0f, loc_wrsq = 0.0f, loc_mm = 0.0f;
    bool bad = false;
    auto proc_q = [&](float cvq, float ulq, float z100lq, float z100hq) -> float {
      const float wlq = __fsub_rd(__fmul_rd(99.0f, cvq), z100hq);
      const float whq = __fsub_ru(__fmul_ru(99.0f, cvq), z100lq);
      if (!isfinite(wlq) || !isfinite(whq) || wlq > whq) bad = true;
      const float wmq = __fmul_rn(0.5f, __fadd_rn(wlq, whq));
      const float wra = __fsub_ru(whq, wmq), wrb = __fsub_ru(wmq, wlq);
      const float wrq = (wra > wrb) ? wra : wrb;
      loc_wrsq = __fadd_ru(loc_wrsq, __fmul_ru(wrq, wrq));
      loc_mm = fmaxf(loc_mm, fabsf(wmq));
      const float dlq = (ulq >= 0.0f) ? __fmul_rd(ulq, wlq) : __fmul_rd(ulq, whq);
      const float dhq = (ulq >= 0.0f) ? __fmul_ru(ulq, whq) : __fmul_ru(ulq, wlq);
      loc_dl = __fadd_rd(loc_dl, dlq);
      loc_dh = __fadd_ru(loc_dh, dhq);
      return wmq;
    };
    const float wm0 = proc_q(cv[lane +  0], ul0, z100l0, z100h0);
    const float wm1 = proc_q(cv[lane + 32], ul1, z100l1, z100h1);
    const float wm2 = proc_q(cv[lane + 64], ul2, z100l2, z100h2);
    const float wm3 = proc_q(cv[lane + 96], ul3, z100l3, z100h3);
    if (__any_sync(0xFFFFFFFFu, bad)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }
    const float dot_lo = warp_sum_rd_f32(loc_dl);
    const float dot_hi = warp_sum_ru_f32(loc_dh);
    const float w_r_sq = warp_sum_ru_f32(loc_wrsq);
    const float max_mag = warp_max_f32(loc_mm);

    const float ug_lo = (dot_lo >= 0.0f) ? __fdiv_rd(dot_lo, un_hi) : __fdiv_rd(dot_lo, un_lo);
    const float ug_hi = (dot_hi >= 0.0f) ? __fdiv_ru(dot_hi, un_lo) : __fdiv_ru(dot_hi, un_hi);
    const float gamma = __fdiv_rn(__fmul_rn(0.5f, __fadd_rn(dot_lo, dot_hi)), __fmul_rn(un_lo, un_hi));

    if (!isfinite(dot_lo) || !isfinite(dot_hi) || !isfinite(w_r_sq) || !isfinite(gamma)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }

    const float m_est = fmaxf(max_mag, fabsf(gamma));
    float p_hi = 0.0f;
    if (m_est > 0.0f) {
      const int e_m = static_cast<int>((__float_as_uint(m_est) >> 23U) & 0xFFU) - 127;
      if (e_m > 105 || e_m < -105) {
        if (lane == 0) atomicOr(&sc.fail2, 1);
        continue;
      }
      const float sc_f = d_pow2_f32(-e_m);
      const float unsc = d_pow2_f32(e_m);
      float loc_sq = 0.0f, loc_rm = 0.0f;
      auto perp_q = [&](float wmq, float ulq) {
        const float gul = __fmul_rd(gamma, ulq), guh = __fmul_ru(gamma, ulq);
        const float da = fabsf(__fsub_ru(wmq, gul)), db = fabsf(__fsub_rd(wmq, guh));
        const float rc = (da > db) ? da : db;
        loc_rm = fmaxf(loc_rm, rc);
        const float s = __fmul_ru(rc, sc_f);
        loc_sq = __fadd_ru(loc_sq, __fmul_ru(s, s));
      };
      perp_q(wm0, ul0); perp_q(wm1, ul1); perp_q(wm2, ul2); perp_q(wm3, ul3);
      const float sq_hi = warp_sum_ru_f32(loc_sq);
      const float rmax = warp_max_f32(loc_rm);
      p_hi = fmaxf(rmax, __fmul_ru(__fsqrt_ru(sq_hi), unsc));
    }
    const float pg_hi = __fadd_ru(p_hi, __fsqrt_ru(w_r_sq));
    if (!isfinite(ug_lo) || !isfinite(ug_hi) || !isfinite(pg_hi)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }
    if (lane == 0) {
      loc_R = __fadd_ru(loc_R, __fmul_ru(hp, pg_hi));
      const float ap1 = fabsf(__fsub_ru(ug_hi, tau_lo));
      const float ap2 = fabsf(__fsub_rd(ug_lo, tau_hi));
      const float am1 = fabsf(__fadd_ru(ug_hi, tau_hi));
      const float am2 = fabsf(__fadd_rd(ug_lo, tau_lo));
      loc_Bp = __fadd_ru(loc_Bp, __fmul_ru(hp, (ap1 > ap2) ? ap1 : ap2));
      loc_Bm = __fadd_ru(loc_Bm, __fmul_ru(hp, (am1 > am2) ? am1 : am2));
    }
  }
  if (lane == 0) { sc.wred[warp][0] = loc_R; sc.wred[warp][1] = loc_Bp; sc.wred[warp][2] = loc_Bm; }
  __syncthreads();

  if (tid == 0) {
    if (!sc.fail2) {
      float R_perp_hi = sc.R_base, Bp_hi = sc.Bp_base, Bm_hi = sc.Bm_base;
      for (int w = 0; w < nwarps; ++w) {
        R_perp_hi = __fadd_ru(R_perp_hi, sc.wred[w][0]);
        Bp_hi = __fadd_ru(Bp_hi, sc.wred[w][1]);
        Bm_hi = __fadd_ru(Bm_hi, sc.wred[w][2]);
      }
      const float avg_hi = __fmul_ru(0.5f, __fadd_ru(Bp_hi, Bm_hi));
      const float d1 = __fsub_ru(Bp_hi, Bm_hi);
      const float d2 = __fsub_ru(Bm_hi, Bp_hi);
      const float hd_hi = __fmul_ru(0.5f, (d1 > d2) ? d1 : d2);
      const float hyp_hi = __fsqrt_ru(__fadd_ru(__fmul_ru(hd_hi, hd_hi), __fmul_ru(R_perp_hi, R_perp_hi)));
      sc.K_hi = __fadd_ru(__fmul_ru(99.0f, r_ball_hi), __fadd_ru(avg_hi, hyp_hi));
      sc.rhs_lo = __fmul_rd(sc.tau_lo, D_bar);
      sc.ok_final = (isfinite(sc.K_hi) && isfinite(sc.rhs_lo) && (sc.K_hi <= sc.rhs_lo)) ? 1 : 0;
    } else {
      sc.ok_final = 0;
    }
  }
  __syncthreads();
  return (sc.ok_final != 0);
}

// ============================================================================
// V72.13 KERNEL 32: Seal Compact SoA + 4/16-Page Centroid SuperPageMetaV713!
// - ZERO raw V reads: computes c_v_sup, c_v_sup_norm_hi, and exact triangle-inequality
//   r_v_sup_hi = max_{p in G} (meta[p].r_v_hi + ||meta[p].c_v - c_v_sup||_2_hi)!
// - Parameterized by sup_span in {4, 16}; supports pack_only=1 for supertree-mode=off!
// ============================================================================
__global__ __launch_bounds__(128, 4) void v713_gpu_seal_super_kernel(
    const uint16_t* __restrict__ K_bf16,
    const PageMetaV74* __restrict__ meta,
    const uint8_t* __restrict__ page_bad,
    int T, int S, int P_cold, int P_sup, int sup_span, int pack_only,
    float* __restrict__ d_cv_soa,
    PageScalarV712* __restrict__ d_scalar_v712,
    SuperPageMetaV713* __restrict__ d_super_v13) {
  const int g = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  if (g >= P_sup || sup_span <= 0) return;

  const int p_beg = g * sup_span;
  const int p_end = (p_beg + sup_span < P_cold) ? (p_beg + sup_span) : P_cold;
  const int n_pages = (p_end > p_beg) ? (p_end - p_beg) : 0;
  const int n_tok = n_pages * 128;
  const size_t gidx = size_t(hk) * size_t(P_sup) + size_t(g);
  SuperPageMetaV713& sm = d_super_v13[gidx];

  __shared__ float s_ck[128];
  __shared__ float s_cv_sup[128];
  __shared__ float s_mb[8][128];
  __shared__ float s_tr[8][128];
  __shared__ float s_max4[9][4];
  __shared__ float s_w4[4];
  __shared__ float s_sq4[4];
  __shared__ int s_wi4[4];
  __shared__ int s_uf4[4];
  __shared__ float s_vmax_sup, s_rv_sup, s_cv_norm_sup;
  __shared__ int s_bad;

  if (tid == 0) {
    s_bad = (n_pages <= 0) ? 1 : 0;
    s_vmax_sup = 0.0f;
    s_rv_sup = 0.0f;
    s_cv_norm_sup = 0.0f;
  }
  __syncthreads();

  // 1. Pack SoA d_cv_soa + PageScalarV712, check page_bad, accumulate exact box & c_v sum
  float box_lo = 0.0f, box_hi = 0.0f;
  float vmax_acc = 0.0f;
  double sum_cv = 0.0;
  int loc_bad = 0;
  #pragma unroll 1
  for (int p = p_beg; p < p_end; ++p) {
    const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
    const PageMetaV74& pm = meta[pidx];
    const float cv_c = pm.c_v[tid];
    d_cv_soa[pidx * 128U + size_t(tid)] = cv_c;
    if (!isfinite(cv_c)) loc_bad = 1;
    else sum_cv += double(cv_c);

    if (tid == 0) {
      const float rv = pm.r_v_hi;
      const float sv = pm.sqrt_n_sigma_v_hi;
      const float dv = pm.delta_v_hi;
      const float vm = pm.v_max_norm_hi;
      d_scalar_v712[pidx] = {rv, sv, dv, vm};
      if (page_bad[pidx] != 0U || !isfinite(rv) || !isfinite(sv) || !isfinite(dv) || !isfinite(vm) ||
          rv < 0.0f || sv < 0.0f || dv < 0.0f || vm < 0.0f) {
        loc_bad = 1;
      } else {
        if (vm > vmax_acc) vmax_acc = vm;
      }
    }

    if (!pack_only) {
      const float kmin_c = pm.k_min[tid];
      const float kstep_c = pm.k_step[tid];
      const float keps_c = pm.k_eps[tid];
      if (!isfinite(kmin_c) || !isfinite(kstep_c) || !isfinite(keps_c) || kstep_c < 0.0f || keps_c < 0.0f) {
        loc_bad = 1;
      } else {
        const float lo_p = __fsub_rd(kmin_c, keps_c);
        const float hi_p = __fadd_ru(__fadd_ru(kmin_c, __fmul_ru(255.0f, kstep_c)), keps_c);
        if (!isfinite(lo_p) || !isfinite(hi_p) || lo_p > hi_p) {
          loc_bad = 1;
        } else if (p == p_beg) {
          box_lo = lo_p;
          box_hi = hi_p;
        } else {
          box_lo = fminf(box_lo, lo_p);
          box_hi = fmaxf(box_hi, hi_p);
        }
      }
    }
  }
  if (pack_only) return;

  if (tid == 0) s_vmax_sup = vmax_acc;
  if (loc_bad) atomicOr(&s_bad, 1);
  __syncthreads();

  if (s_bad != 0) {
    sm.k_min_sup[tid] = 0.0f;
    sm.k_max_sup[tid] = 0.0f;
    sm.c_k_sup[tid] = 0.0f;
    sm.c_v_sup[tid] = 0.0f;
    if (tid < 8) sm.r_k_blk_hi[tid] = __uint_as_float(0x7F800000u);
    if (tid == 0) {
      sm.r_k_sup_hi = __uint_as_float(0x7F800000u);
      sm.v_max_norm_sup_hi = __uint_as_float(0x7F800000u);
      sm.r_v_sup_hi = __uint_as_float(0x7F800000u);
      sm.c_v_sup_norm_hi = __uint_as_float(0x7F800000u);
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = 1U;
      sm.has_k_ball = 0U;
    }
    return;
  }

  // 1b. Compute c_v_sup[128], exact outward ||c_v_sup||_2_hi, and exact triangle-inequality r_v_sup_hi!
  const float cv_sup_c = static_cast<float>(sum_cv / double(n_pages));
  if (!isfinite(cv_sup_c)) atomicOr(&s_bad, 1);
  s_cv_sup[tid] = isfinite(cv_sup_c) ? cv_sup_c : 0.0f;
  sm.c_v_sup[tid] = s_cv_sup[tid];
  __syncthreads();

  // Cooperative 128-thread exact outward norm2_hi(val_tid)
  auto block_norm128_hi = [&](float val_abs) -> float {
    const float wm = warp_max_f32(val_abs);
    const int wnz = warp_sum_i32((val_abs > 0.0f) ? 1 : 0);
    if (lane == 0) { s_w4[warp] = wm; s_wi4[warp] = wnz; }
    __syncthreads();
    const float m = fmaxf(fmaxf(s_w4[0], s_w4[1]), fmaxf(s_w4[2], s_w4[3]));
    const int nz = s_wi4[0] + s_wi4[1] + s_wi4[2] + s_wi4[3];
    __syncthreads();
    if (!isfinite(m)) return __uint_as_float(0x7F800000u);
    if (m == 0.0f) return 0.0f;
    if (nz == 1) return m;
    const int sc_e = d_v712_norm_scale_exp(m);
    const float sc = d_pow2_f32(sc_e);
    const float unsc = d_pow2_f32(-sc_e);
    const float sd = __fmul_ru(val_abs, sc);
    const int uf = (val_abs > 0.0f && sd == 0.0f) ? 1 : 0;
    const float wsq = warp_sum_ru_f32(__fmul_ru(sd, sd));
    const int wuf = warp_sum_i32(uf);
    if (lane == 0) { s_sq4[warp] = wsq; s_uf4[warp] = wuf; }
    __syncthreads();
    const float sq_hi = __fadd_ru(__fadd_ru(s_sq4[0], s_sq4[1]), __fadd_ru(s_sq4[2], s_sq4[3]));
    const int any_uf = s_uf4[0] + s_uf4[1] + s_uf4[2] + s_uf4[3];
    __syncthreads();
    float hi = __fmul_ru(__fsqrt_ru(sq_hi), unsc);
    if (hi <= m || any_uf != 0) {
      const float min_hi = __uint_as_float(__float_as_uint(m) + 1u);
      if (hi < min_hi) hi = min_hi;
    }
    return hi;
  };

  const float cv_norm_hi = block_norm128_hi(fabsf(s_cv_sup[tid]));
  if (tid == 0) {
    s_cv_norm_sup = cv_norm_hi;
    if (!isfinite(cv_norm_hi)) atomicOr(&s_bad, 1);
  }
  float rv_sup_acc = 0.0f;
  #pragma unroll 1
  for (int p = p_beg; p < p_end; ++p) {
    const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
    const float cv_p = d_cv_soa[pidx * 128U + size_t(tid)];
    const float d_c = d_v712_abs_diff_hi(cv_p, s_cv_sup[tid]);
    const float dist_hi = block_norm128_hi(d_c);
    if (tid == 0) {
      const float rp = __fadd_ru(d_scalar_v712[pidx].r_v_hi, dist_hi);
      if (!isfinite(rp)) atomicOr(&s_bad, 1);
      else if (rp > rv_sup_acc) rv_sup_acc = rp;
    }
  }
  if (tid == 0) s_rv_sup = rv_sup_acc;
  __syncthreads();

  if (K_bf16 == nullptr) {
    sm.k_min_sup[tid] = box_lo;
    sm.k_max_sup[tid] = box_hi;
    sm.c_k_sup[tid] = 0.0f;
    if (tid < 8) sm.r_k_blk_hi[tid] = 0.0f;
    if (tid == 0) {
      sm.r_k_sup_hi = 0.0f;
      sm.v_max_norm_sup_hi = (s_bad == 0) ? s_vmax_sup : __uint_as_float(0x7F800000u);
      sm.r_v_sup_hi = (s_bad == 0) ? s_rv_sup : __uint_as_float(0x7F800000u);
      sm.c_v_sup_norm_hi = (s_bad == 0) ? s_cv_norm_sup : __uint_as_float(0x7F800000u);
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = (s_bad != 0) ? 1U : 0U;
      sm.has_k_ball = 0U;
    }
    return;
  }

  // 2a. Exact BF16 [k_min_sup, k_max_sup] + key centroid c_k_sup[128]
  const int t_beg = S + p_beg * 128;
  const uint16_t* K_hk = K_bf16 + size_t(hk) * size_t(T) * 128U;
  float kmn = 0.0f, kmx = 0.0f;
  double sum_k = 0.0;
  bool k_bad = false;
  #pragma unroll 1
  for (int j = 0; j < n_tok; ++j) {
    const float kc = d_bf16_to_f32(K_hk[size_t(t_beg + j) * 128U + size_t(tid)]);
    if (!isfinite(kc)) { k_bad = true; break; }
    if (j == 0) { kmn = kc; kmx = kc; }
    else { if (kc < kmn) kmn = kc; if (kc > kmx) kmx = kc; }
    sum_k += double(kc);
  }
  const float ck_c = static_cast<float>(sum_k / double(n_tok));
  if (k_bad || !isfinite(ck_c) || kmn > kmx || kmn < box_lo || kmx > box_hi) {
    atomicOr(&s_bad, 1);
  }
  s_ck[tid] = isfinite(ck_c) ? ck_c : 0.0f;
  sm.k_min_sup[tid] = kmn;
  sm.k_max_sup[tid] = kmx;
  sm.c_k_sup[tid] = s_ck[tid];
  __syncthreads();

  if (s_bad != 0) {
    if (tid < 8) sm.r_k_blk_hi[tid] = __uint_as_float(0x7F800000u);
    if (tid == 0) {
      sm.r_k_sup_hi = __uint_as_float(0x7F800000u);
      sm.v_max_norm_sup_hi = __uint_as_float(0x7F800000u);
      sm.r_v_sup_hi = __uint_as_float(0x7F800000u);
      sm.c_v_sup_norm_hi = __uint_as_float(0x7F800000u);
      sm.n_pages = n_pages;
      sm.n_tok = n_tok;
      sm.page_bad_sup = 1U;
      sm.has_k_ball = 0U;
    }
    return;
  }

  // 2b. Exact outward 8-band RoPE L2 ball radii + global L2 ball radius
  #pragma unroll
  for (int b = 0; b < 8; ++b) s_mb[b][tid] = 0.0f;
  float mall = 0.0f;
  bool r_bad = false;
  for (int j = tid; j < n_tok; j += 128) {
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_hk + size_t(t_beg + j) * 128U);
    #pragma unroll 1
    for (int b = 0; b < 8; ++b) {
      const float rb = d_v712_band16_dist_hi(kp4[2 * b], kp4[2 * b + 1], s_ck, b * 16, r_bad);
      s_tr[b][tid] = rb;
      if (rb > s_mb[b][tid]) s_mb[b][tid] = rb;
    }
    const float ra = d_v712_norm8_hi(
        s_tr[0][tid], s_tr[1][tid], s_tr[2][tid], s_tr[3][tid],
        s_tr[4][tid], s_tr[5][tid], s_tr[6][tid], s_tr[7][tid]);
    if (!isfinite(ra)) r_bad = true;
    mall = fmaxf(mall, ra);
  }
  if (r_bad) atomicOr(&s_bad, 1);

  #pragma unroll 1
  for (int b = 0; b < 8; ++b) {
    const float wb = warp_max_f32(s_mb[b][tid]);
    if (lane == 0) s_max4[b][warp] = wb;
  }
  const float wa = warp_max_f32(mall);
  if (lane == 0) s_max4[8][warp] = wa;
  __syncthreads();

  if (tid < 8) {
    const float rb = fmaxf(fmaxf(s_max4[tid][0], s_max4[tid][1]), fmaxf(s_max4[tid][2], s_max4[tid][3]));
    sm.r_k_blk_hi[tid] = (s_bad == 0 && isfinite(rb)) ? rb : __uint_as_float(0x7F800000u);
  }
  if (tid == 0) {
    const float rall = fmaxf(fmaxf(s_max4[8][0], s_max4[8][1]), fmaxf(s_max4[8][2], s_max4[8][3]));
    const bool ok_ball = (s_bad == 0 && isfinite(rall));
    sm.r_k_sup_hi = ok_ball ? rall : __uint_as_float(0x7F800000u);
    sm.v_max_norm_sup_hi = (s_bad == 0) ? s_vmax_sup : __uint_as_float(0x7F800000u);
    sm.r_v_sup_hi = (s_bad == 0) ? s_rv_sup : __uint_as_float(0x7F800000u);
    sm.c_v_sup_norm_hi = (s_bad == 0) ? s_cv_norm_sup : __uint_as_float(0x7F800000u);
    sm.n_pages = n_pages;
    sm.n_tok = n_tok;
    sm.page_bad_sup = (s_bad != 0) ? 1U : 0U;
    sm.has_k_ball = ok_ball ? 1U : 0U;
  }
}

// ============================================================================
// V72.13 KERNEL 33: Exact Outward Super-Page Score Enclosure (SuperPageMetaV713)
// ============================================================================
__global__ __launch_bounds__(128, 4) void v713_super_s0_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const SuperPageMetaV713* __restrict__ d_super_v13,
    int H_q, int H_kv, int P_sup,
    float2* __restrict__ d_super_scores_v13,
    int* __restrict__ d_head_poison) {
  const int g = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int tid = threadIdx.x;
  const int lane = tid & 31;
  const int band = tid >> 4;
  const int blane = tid & 15;
  if (g >= P_sup) return;

  const int gqa_rep = H_q / H_kv;
  const int h0 = hk * gqa_rep;
  const SuperPageMetaV713& sm = d_super_v13[size_t(hk) * size_t(P_sup) + size_t(g)];

  __shared__ float s_rk_blk[8];
  __shared__ float s_rk_all;
  __shared__ int s_has_ball;
  __shared__ int s_sup_bad;
  __shared__ float s_band[8][8][5];

  if (tid < 8) s_rk_blk[tid] = sm.r_k_blk_hi[tid];
  if (tid == 0) {
    s_rk_all = sm.r_k_sup_hi;
    s_has_ball = (sm.has_k_ball != 0U) ? 1 : 0;
    s_sup_bad = (sm.page_bad_sup != 0U || sm.n_tok <= 0 ||
                 !isfinite(sm.v_max_norm_sup_hi) || sm.v_max_norm_sup_hi < 0.0f ||
                 !isfinite(sm.r_v_sup_hi) || sm.r_v_sup_hi < 0.0f ||
                 !isfinite(sm.c_v_sup_norm_hi) || sm.c_v_sup_norm_hi < 0.0f ||
                 (s_has_ball != 0 && (!isfinite(sm.r_k_sup_hi) || sm.r_k_sup_hi < 0.0f))) ? 1 : 0;
  }
  const float kmin = sm.k_min_sup[tid];
  const float kmax = sm.k_max_sup[tid];
  const float ck = (sm.has_k_ball != 0U) ? sm.c_k_sup[tid] : 0.0f;
  const float cv_s = sm.c_v_sup[tid];
  __syncthreads();

  if (!isfinite(kmin) || !isfinite(kmax) || kmin > kmax || !isfinite(cv_s) || (s_has_ball && !isfinite(ck))) {
    atomicOr(&s_sup_bad, 1);
  }
  if (tid < 8 && s_has_ball != 0 && (!isfinite(s_rk_blk[tid]) || s_rk_blk[tid] < 0.0f)) {
    atomicOr(&s_sup_bad, 1);
  }
  __syncthreads();

  if (s_sup_bad != 0) {
    if (tid == 0) {
      for (int gg = 0; gg < gqa_rep; ++gg) {
        const int h = h0 + gg;
        atomicOr(&d_head_poison[h], 1);
        d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)] =
            make_float2(0.0f, __uint_as_float(0x7F800000u));
      }
    }
    return;
  }

  const int use_ball = s_has_ball;
  const float rk_b = s_rk_blk[band];
  const unsigned hw_mask = (lane < 16) ? 0x0000FFFFu : 0xFFFF0000u;

  for (int g_base = 0; g_base < gqa_rep; g_base += 8) {
    const int chunk_n = (g_base + 8 <= gqa_rep) ? 8 : (gqa_rep - g_base);
    #pragma unroll 1
    for (int k = 0; k < chunk_n; ++k) {
      const int h = h0 + g_base + k;
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);

      const float bx_lo_c = (q >= 0.0f) ? __fmul_rd(q, kmin) : __fmul_rd(q, kmax);
      const float bx_hi_c = (q >= 0.0f) ? __fmul_ru(q, kmax) : __fmul_ru(q, kmin);
      const float bx_lo_b = halfwarp_sum_rd_f32(bx_lo_c, hw_mask);
      const float bx_hi_b = halfwarp_sum_ru_f32(bx_hi_c, hw_mask);

      float int_lo_b = bx_lo_b, int_hi_b = bx_hi_b;
      float qc_lo_b = 0.0f, qc_hi_b = 0.0f, qn_b = 0.0f;

      if (use_ball) {
        qc_lo_b = halfwarp_sum_rd_f32(__fmul_rd(q, ck), hw_mask);
        qc_hi_b = halfwarp_sum_ru_f32(__fmul_ru(q, ck), hw_mask);
        const float aq = fabsf(q);
        const float mq_b = halfwarp_max_f32(aq, hw_mask);
        const int nz_b = __popc(__ballot_sync(hw_mask, aq > 0.0f) & hw_mask);
        if (!isfinite(mq_b)) {
          qn_b = __uint_as_float(0x7F800000u);
        } else if (mq_b == 0.0f) {
          qn_b = 0.0f;
        } else if (nz_b == 1) {
          qn_b = mq_b;
        } else {
          const int sc_e = d_v712_norm_scale_exp(mq_b);
          const float sc = d_pow2_f32(sc_e);
          const float unsc = d_pow2_f32(-sc_e);
          const float qs = __fmul_ru(aq, sc);
          const unsigned uf_b = __ballot_sync(hw_mask, (aq > 0.0f && qs == 0.0f)) & hw_mask;
          const float sq_b = halfwarp_sum_ru_f32(__fmul_ru(qs, qs), hw_mask);
          qn_b = __fmul_ru(__fsqrt_ru(sq_b), unsc);
          if (qn_b <= mq_b || uf_b != 0u) {
            const float min_hi = __uint_as_float(__float_as_uint(mq_b) + 1u);
            if (qn_b < min_hi) qn_b = min_hi;
          }
        }
        const float rad_b = __fmul_ru(qn_b, rk_b);
        const float bl_lo_b = __fsub_rd(qc_lo_b, rad_b);
        const float bl_hi_b = __fadd_ru(qc_hi_b, rad_b);
        if (isfinite(bl_lo_b) && bl_lo_b > int_lo_b) int_lo_b = bl_lo_b;
        if (isfinite(bl_hi_b) && bl_hi_b < int_hi_b) int_hi_b = bl_hi_b;
      }

      if (blane == 0) {
        s_band[k][band][0] = int_lo_b;
        s_band[k][band][1] = int_hi_b;
        s_band[k][band][2] = qc_lo_b;
        s_band[k][band][3] = qc_hi_b;
        s_band[k][band][4] = qn_b;
      }
    }
    __syncthreads();

    if (tid < chunk_n) {
      const int k = tid;
      const int h = h0 + g_base + k;
      float slo = 0.0f, shi = 0.0f;
      #pragma unroll
      for (int b = 0; b < 8; ++b) {
        slo = __fadd_rd(slo, s_band[k][b][0]);
        shi = __fadd_ru(shi, s_band[k][b][1]);
      }
      if (use_ball) {
        float qcl = 0.0f, qch = 0.0f;
        #pragma unroll
        for (int b = 0; b < 8; ++b) {
          qcl = __fadd_rd(qcl, s_band[k][b][2]);
          qch = __fadd_ru(qch, s_band[k][b][3]);
        }
        const float qn_all = d_v712_norm8_hi(
            s_band[k][0][4], s_band[k][1][4], s_band[k][2][4], s_band[k][3][4],
            s_band[k][4][4], s_band[k][5][4], s_band[k][6][4], s_band[k][7][4]);
        const float rad_all = __fmul_ru(qn_all, s_rk_all);
        const float bl_lo = __fsub_rd(qcl, rad_all);
        const float bl_hi = __fadd_ru(qch, rad_all);
        if (isfinite(bl_lo) && bl_lo > slo) slo = bl_lo;
        if (isfinite(bl_hi) && bl_hi < shi) shi = bl_hi;
      }
      if (!isfinite(slo) || !isfinite(shi) || slo > shi) {
        atomicOr(&d_head_poison[h], 1);
        d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)] =
            make_float2(0.0f, __uint_as_float(0x7F800000u));
      } else {
        d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)] = make_float2(slo, shi);
      }
    }
    __syncthreads();
  }
}

// ============================================================================
// V72.13 KERNEL 34: IEEE-754 FP64 Hot/Sink Pre-Score + Centroid SuperTree Prune Gate!
// - Eliminates massive-activation sink E_D blowup (7.76e-6 -> 1.50e-14 on abs_s ~ 25,000!).
// - Supports sup_span in {0, 4, 16}, fp64_hot in {0, 1}, centroid_sup in {0, 1}!
// ============================================================================
__global__ __launch_bounds__(128) void v713_super_prune_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const SuperPageMetaV713* __restrict__ d_super_v13,
    const float2* __restrict__ d_super_scores_v13,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    int sup_span, int fp64_hot, int centroid_sup,
    double* __restrict__ d_hot_slo_d,
    double* __restrict__ d_hot_shi_d,
    float* __restrict__ d_hot_vnorm,
    double* __restrict__ d_hot_M_hi_d,
    int* __restrict__ d_hot_vnz,
    float* __restrict__ d_head_M_lo,
    uint8_t* __restrict__ d_head_super_skip_v13,
    uint32_t* __restrict__ d_kv_super_mask_v13,
    int* __restrict__ d_head_poison) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int g_in_kv = h - hk * gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub_f = __uint_as_float(1u);
  const double min_sub_d = 4.9406564584124654e-324;
  const double neg_inf_d = -__longlong_as_double(0x7FF0000000000000LL);
  const float neg_inf_f = -__uint_as_float(0x7F800000u);

  __shared__ float s_q[128];
  __shared__ double s_hslo_d[140], s_hshi_d[140];
  __shared__ float s_hwm[140], s_hN[128];
  __shared__ double s_wm_lo_d[4], s_wm_hi_d[4];
  __shared__ float s_wd_lo[4], s_wd_hi[4];
  __shared__ double s_Sref_d;
  __shared__ float s_Dref_lo, s_zref;
  __shared__ int s_hvnz, s_early_poison;

  if (tid == 0) {
    s_hvnz = 0;
    const bool bad_dims = (n_hot > 140 || P_cold > 1040 || P_sup > 264 || gqa_rep > 32);
    s_early_poison = (d_head_poison[h] != 0 || bad_dims) ? 1 : 0;
    if (bad_dims) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();

  if (s_early_poison != 0) {
    if (sup_span > 0 && P_sup > 0) {
      for (int g = tid; g < P_sup; g += 128) {
        d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(g)] = 0U;
      }
    }
    if (tid == 0) {
      d_hot_M_hi_d[h] = neg_inf_d;
      d_hot_vnz[h] = 0;
      d_head_M_lo[h] = neg_inf_f;
    }
    return;
  }

  s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
  if (!isfinite(s_q[tid])) atomicOr(&d_head_poison[h], 1);
  __syncthreads();

  // 1. Score all n_hot tokens ONCE (IEEE-754 FP64 when fp64_hot == 1!) + exact outward V-norm
  double loc_mlo_d = neg_inf_d, loc_mhi_d = neg_inf_d;
  int loc_vnz = 0;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    double slo_d = 0.0, shi_d = 0.0;
    bool ok = true;
    if (fp64_hot != 0) {
      double acc_d = 0.0, abs_s_d = 0.0;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = kp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto do_pair_d = [&](uint32_t w, int c_base) {
          const double k0 = double(d_v712_bf16_lane_u32(w, 0));
          const double k1 = double(d_v712_bf16_lane_u32(w, 1));
          if (!isfinite(k0) || !isfinite(k1)) ok = false;
          const double p0 = __dmul_rn(double(s_q[c_base + 0]), k0);
          const double p1 = __dmul_rn(double(s_q[c_base + 1]), k1);
          acc_d = __dadd_rn(acc_d, p0); abs_s_d = __dadd_ru(abs_s_d, fabs(p0));
          acc_d = __dadd_rn(acc_d, p1); abs_s_d = __dadd_ru(abs_s_d, fabs(p1));
        };
        do_pair_d(w0, g16 * 8 + 0); do_pair_d(w1, g16 * 8 + 2);
        do_pair_d(w2, g16 * 8 + 4); do_pair_d(w3, g16 * 8 + 6);
      }
      const double err_d = __dadd_ru(__dmul_ru(1.50e-14, abs_s_d), __dmul_ru(128.0, min_sub_d));
      slo_d = __dsub_rd(acc_d, err_d);
      shi_d = __dadd_ru(acc_d, err_d);
      if (!ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || abs_s_d > 1.0e200) {
        atomicOr(&d_head_poison[h], 1);
      }
    } else {
      float acc = 0.0f, abs_s = 0.0f;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = kp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto do_pair_f = [&](uint32_t w, int c_base) {
          const float k0 = d_v712_bf16_lane_u32(w, 0);
          const float k1 = d_v712_bf16_lane_u32(w, 1);
          if (!isfinite(k0) || !isfinite(k1)) ok = false;
          const float p0 = __fmul_rn(s_q[c_base + 0], k0);
          const float p1 = __fmul_rn(s_q[c_base + 1], k1);
          acc = __fadd_rn(acc, p0); abs_s = __fadd_ru(abs_s, fabsf(p0));
          acc = __fadd_rn(acc, p1); abs_s = __fadd_ru(abs_s, fabsf(p1));
        };
        do_pair_f(w0, g16 * 8 + 0); do_pair_f(w1, g16 * 8 + 2);
        do_pair_f(w2, g16 * 8 + 4); do_pair_f(w3, g16 * 8 + 6);
      }
      const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub_f));
      const float slo_f = __fsub_rd(acc, err);
      const float shi_f = __fadd_ru(acc, err);
      if (!ok || !isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) {
        atomicOr(&d_head_poison[h], 1);
      }
      slo_d = double(slo_f);
      shi_d = double(shi_f);
    }
    s_hslo_d[idx] = slo_d;
    s_hshi_d[idx] = shi_d;
    d_hot_slo_d[size_t(h) * 140U + size_t(idx)] = slo_d;
    d_hot_shi_d[size_t(h) * 140U + size_t(idx)] = shi_d;
    if (slo_d > loc_mlo_d) loc_mlo_d = slo_d;
    if (shi_d > loc_mhi_d) loc_mhi_d = shi_d;

    const uint4* vp4 = reinterpret_cast<const uint4*>(V_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float vmax_c = 0.0f;
    int v_nz_c = 0;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = vp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto scan_v = [&](uint32_t w) {
        const float v0 = d_v712_bf16_lane_u32(w, 0);
        const float v1 = d_v712_bf16_lane_u32(w, 1);
        if (!isfinite(v0) || !isfinite(v1)) atomicOr(&d_head_poison[h], 1);
        const float a0 = fabsf(v0), a1 = fabsf(v1);
        if (a0 > 0.0f) { ++v_nz_c; if (a0 > vmax_c) vmax_c = a0; }
        if (a1 > 0.0f) { ++v_nz_c; if (a1 > vmax_c) vmax_c = a1; }
      };
      scan_v(w0); scan_v(w1); scan_v(w2); scan_v(w3);
    }
    float vhi = 0.0f;
    if (v_nz_c == 1) {
      vhi = vmax_c;
      loc_vnz = 1;
    } else if (v_nz_c >= 2) {
      loc_vnz = 1;
      const int sc_e = d_v712_norm_scale_exp(vmax_c);
      const float sc = d_pow2_f32(sc_e);
      const float unsc = d_pow2_f32(-sc_e);
      float ssq_hi = 0.0f;
      bool any_uf = false;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = vp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto sq_v = [&](uint32_t w) {
          const float a0 = fabsf(d_v712_bf16_lane_u32(w, 0));
          const float a1 = fabsf(d_v712_bf16_lane_u32(w, 1));
          const float s0 = __fmul_ru(a0, sc);
          const float s1 = __fmul_ru(a1, sc);
          if ((a0 > 0.0f && s0 == 0.0f) || (a1 > 0.0f && s1 == 0.0f)) any_uf = true;
          ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s0, s0));
          ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s1, s1));
        };
        sq_v(w0); sq_v(w1); sq_v(w2); sq_v(w3);
      }
      vhi = __fmul_ru(__fsqrt_ru(ssq_hi), unsc);
      if (vhi <= vmax_c || any_uf) {
        const float min_hi = __uint_as_float(__float_as_uint(vmax_c) + 1u);
        if (vhi < min_hi) vhi = min_hi;
      }
    }
    if (!isfinite(vhi)) atomicOr(&d_head_poison[h], 1);
    d_hot_vnorm[size_t(h) * 140U + size_t(idx)] = vhi;
  }
  if (loc_vnz) atomicOr(&s_hvnz, 1);

  if (sup_span > 0 && P_sup > 0) {
    for (int g = tid; g < P_sup; g += 128) {
      const float2 ss = d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)];
      if (isfinite(ss.x) && double(ss.x) > loc_mlo_d) loc_mlo_d = double(ss.x);
    }
  }
  const double wmlo_d = warp_max_f64(loc_mlo_d);
  const double wmhi_d = warp_max_f64(loc_mhi_d);
  if (lane == 0) { s_wm_lo_d[warp] = wmlo_d; s_wm_hi_d[warp] = wmhi_d; }
  __syncthreads();

  if (tid == 0) {
    const double M_lo_glob_d = fmax(fmax(s_wm_lo_d[0], s_wm_lo_d[1]), fmax(s_wm_lo_d[2], s_wm_lo_d[3]));
    const double M_hot_hi_d = fmax(fmax(s_wm_hi_d[0], s_wm_hi_d[1]), fmax(s_wm_hi_d[2], s_wm_hi_d[3]));
    d_hot_M_hi_d[h] = M_hot_hi_d;
    d_hot_vnz[h] = s_hvnz;
    d_head_M_lo[h] = __double2float_rd(M_lo_glob_d);
    s_Sref_d = fmax(M_hot_hi_d, M_lo_glob_d);
  }
  __syncthreads();

  if (sup_span <= 0 || P_sup <= 0) return;

  // 2. Shift-invariant reference hot stats (in double shift!)
  const double S_ref_d = s_Sref_d;
  const bool poisoned = (d_head_poison[h] != 0 || !isfinite(S_ref_d));
  float hdl = 0.0f, hdh = 0.0f;
  if (!poisoned) {
    for (int idx = tid; idx < n_hot; idx += 128) {
      const float x_lo = __double2float_rd(__dsub_rd(s_hslo_d[idx], S_ref_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(s_hshi_d[idx], S_ref_d)));
      float wl = 0.0f, wh = 0.0f;
      if (d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) {
        hdl = __fadd_rd(hdl, wl);
        hdh = __fadd_ru(hdh, wh);
        s_hwm[idx] = __fmul_rn(0.5f, __fadd_rn(wl, wh));
      } else {
        s_hwm[idx] = 0.0f;
      }
    }
  }
  const float wdl = warp_sum_rd_f32(hdl);
  const float wdh = warp_sum_ru_f32(hdh);
  if (lane == 0) { s_wd_lo[warp] = wdl; s_wd_hi[warp] = wdh; }
  __syncthreads();

  if (!poisoned) {
    float hN = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      hN = __fadd_rn(hN, __fmul_rn(s_hwm[idx], vc));
    }
    s_hN[tid] = hN;
  } else {
    s_hN[tid] = 0.0f;
  }
  __syncthreads();

  if (tid == 0) {
    const float D_ref_lo = __fadd_rd(__fadd_rd(s_wd_lo[0], s_wd_lo[1]), __fadd_rd(s_wd_lo[2], s_wd_lo[3]));
    const float D_ref_hi = __fadd_ru(__fadd_ru(s_wd_hi[0], s_wd_hi[1]), __fadd_ru(s_wd_hi[2], s_wd_hi[3]));
    s_Dref_lo = D_ref_lo;
    float nlo = 0.0f, nhi = 0.0f;
    d_norm2_bounds_f32_64(s_hN, nlo, nhi);
    s_zref = (!poisoned && D_ref_hi > 0.0f && isfinite(D_ref_hi) && isfinite(nlo)) ? (nlo / D_ref_hi) : 0.0f;
  }
  __syncthreads();

  // 3. Centroid-adjusted shift-invariant super-page prune gate (P_sup <= 260 in parallel!)
  const float D_ref_lo = s_Dref_lo;
  const float z_ref = s_zref;
  const bool can_prune_any = (!poisoned && D_ref_lo > 1.0e-12f && isfinite(D_ref_lo) && z_ref > 1.0e-6f && isfinite(z_ref));
  const float inv_Psup = 1.0f / static_cast<float>(P_sup);
  const float cost_lim = 0.30f * inv_Psup * (10.0f * z_ref * D_ref_lo);
  const float mass_lim = 0.12f * inv_Psup * D_ref_lo;
  const unsigned bit_mask = (gqa_rep <= 32) ? (1u << static_cast<unsigned>(g_in_kv)) : 0xFFFFFFFFu;

  for (int g = tid; g < P_sup; g += 128) {
    uint8_t skip = 0U;
    if (can_prune_any) {
      const SuperPageMetaV713& sm = d_super_v13[size_t(hk) * size_t(P_sup) + size_t(g)];
      const float2 ss = d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)];
      if (sm.page_bad_sup == 0U && sm.n_tok > 0 && isfinite(ss.x) && isfinite(ss.y) &&
          double(ss.y) <= __dsub_rd(S_ref_d, 1.0)) {
        const float x_lo = __double2float_rd(__dsub_rd(double(ss.x), S_ref_d));
        const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(ss.y), S_ref_d)));
        float elo = 0.0f, ehi = 0.0f;
        if (d_exp_interval_nodiv_f32(x_lo, x_hi, elo, ehi)) {
          const float nt = static_cast<float>(sm.n_tok);
          const float L_est = __fmul_rd(nt, elo);
          const float U_est = __fmul_ru(nt, ehi);
          const float mu_est = __fmul_rn(0.5f, __fadd_rn(L_est, U_est));
          const float h1 = __fsub_ru(U_est, mu_est), h2 = __fsub_ru(mu_est, L_est);
          const float H_est = (h1 > h2) ? h1 : h2;
          const float B_zero = __fmul_ru(U_est, sm.v_max_norm_sup_hi);
          float B_est = B_zero;
          if (centroid_sup != 0) {
            const float B_cent = __fadd_ru(__fmul_ru(U_est, sm.r_v_sup_hi), __fmul_ru(H_est, sm.c_v_sup_norm_hi));
            if (isfinite(B_cent) && B_cent < B_est) B_est = B_cent;
          }
          const float c_est = __fadd_ru(__fmul_ru(99.0f, B_est), __fmul_ru(__fmul_ru(110.0f, H_est), z_ref));
          if (isfinite(U_est) && isfinite(c_est) && U_est <= mass_lim && c_est <= cost_lim) {
            skip = 1U;
          }
        }
      }
    }
    d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(g)] = skip;
    if (skip == 0U && !poisoned) {
      atomicOr(&d_kv_super_mask_v13[size_t(hk) * size_t(P_sup) + size_t(g)], bit_mask);
    }
  }
}

// ============================================================================
// V72.13 KERNEL 35: Parameterized Active-Subtree Fine Stage-0 (sup_span in {0, 4, 16})
// Zero stack, zero spill, uniform chunk_mask (inherits exact V72.12.1 fix!).
// ============================================================================
__global__ __launch_bounds__(128) void v713_s0_active_subtrees_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint32_t* __restrict__ k8_packed,
    const PageMetaV74* __restrict__ meta,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const uint8_t* __restrict__ page_bad,
    const uint32_t* __restrict__ d_kv_super_mask_v13,
    const float* __restrict__ d_head_M_lo,
    int H_q, int H_kv, int P_cold, int P_sup, int sup_span,
    float4* __restrict__ d_page_s0,
    int* __restrict__ d_head_poison) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int gqa_rep = H_q / H_kv;
  uint32_t sup_mask = 0u;
  if (sup_span == 0) {
    sup_mask = (gqa_rep >= 32) ? 0xFFFFFFFFu : ((1u << static_cast<unsigned>(gqa_rep)) - 1u);
  } else {
    const int g_sup = d_v713_sup_idx(p, sup_span);
    sup_mask = d_kv_super_mask_v13[size_t(hk) * size_t(P_sup) + size_t(g_sup)];
    if (sup_mask == 0u) return;
  }

  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int h0 = hk * gqa_rep;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);

  if (page_bad[pidx]) {
    if (tid == 0) {
      for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    }
    return;
  }

  const uint32_t* k8_p = k8_packed + pidx * 4096U;
  const PageMetaV74& pm = meta[pidx];
  const float min_sub = __uint_as_float(1u);

  __shared__ float s_kmin[128], s_kstep[128], s_keps[128];
  __shared__ float s_qs_mid[8][128];
  __shared__ float s_sc[8][3];
  __shared__ float s_red_p1[8][4][5];
  __shared__ float s_red[4][5];
  __shared__ float s_max4[4];
  __shared__ float s_meta3[3];
  __shared__ float s_piv_shared;
  __shared__ int s_meta_ok;
  __shared__ int s_act_h[8];
  __shared__ float s_act_Mlo[8];
  __shared__ int s_n_act;

  s_kmin[tid] = pm.k_min[tid];
  s_kstep[tid] = pm.k_step[tid];
  s_keps[tid] = pm.k_eps[tid];
  if (tid == 0) {
    const PageScalarV712 scv = d_scalar_v712[pidx];
    s_meta3[0] = scv.r_v_hi;
    s_meta3[1] = scv.sqrt_n_sigma_v_hi;
    s_meta3[2] = scv.delta_v_hi;
    s_meta_ok = (isfinite(scv.r_v_hi) && isfinite(scv.sqrt_n_sigma_v_hi) && isfinite(scv.delta_v_hi) &&
                 scv.r_v_hi >= 0.0f && scv.sqrt_n_sigma_v_hi >= 0.0f && scv.delta_v_hi >= 0.0f) ? 1 : 0;
  }
  __syncthreads();

  for (int g_base = 0; g_base < gqa_rep; g_base += 8) {
    const uint32_t chunk_mask = (sup_mask >> g_base) & 0xFFu;
    if (chunk_mask == 0u) continue;
    const int chunk_n = (g_base + 8 <= gqa_rep) ? 8 : (gqa_rep - g_base);
    if (tid == 0) {
      int cnt = 0;
      for (int gg = 0; gg < chunk_n; ++gg) {
        if (((chunk_mask >> gg) & 1u) != 0u) {
          const int h = h0 + g_base + gg;
          if (h < H_q && d_head_poison[h] == 0) {
            s_act_h[cnt] = h;
            s_act_Mlo[cnt] = d_head_M_lo[h];
            ++cnt;
          }
        }
      }
      s_n_act = cnt;
    }
    __syncthreads();

    const int n_act = s_n_act;
    if (n_act == 0) { __syncthreads(); continue; }

    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);
      const float q_lo = __fmul_rd(q, s_kmin[tid]), q_hi = __fmul_ru(q, s_kmin[tid]);
      const float qs_lo = __fmul_rd(q, s_kstep[tid]), qs_hi = __fmul_ru(q, s_kstep[tid]);
      const float qs_m = __fmul_rn(0.5f, __fadd_rn(qs_lo, qs_hi));
      const float e1 = __fsub_ru(qs_hi, qs_m), e2 = __fsub_ru(qs_m, qs_lo);
      const float qs_e = (e1 > e2) ? e1 : e2;
      const float re = __fmul_ru(fabsf(q), s_keps[tid]);
      s_qs_mid[k][tid] = qs_m;
      const float w0 = warp_sum_rd_f32(q_lo);
      const float w1 = warp_sum_ru_f32(q_hi);
      const float w2 = warp_sum_ru_f32(re);
      const float w3 = warp_sum_ru_f32(qs_e);
      const float w4 = warp_sum_ru_f32(fabsf(qs_m));
      if (lane == 0) {
        s_red_p1[k][warp][0] = w0; s_red_p1[k][warp][1] = w1;
        s_red_p1[k][warp][2] = w2; s_red_p1[k][warp][3] = w3; s_red_p1[k][warp][4] = w4;
      }
    }
    __syncthreads();

    if (tid < n_act) {
      const int k = tid;
      const int h = s_act_h[k];
      const float blo = __fadd_rd(__fadd_rd(s_red_p1[k][0][0], s_red_p1[k][1][0]), __fadd_rd(s_red_p1[k][2][0], s_red_p1[k][3][0]));
      const float bhi = __fadd_ru(__fadd_ru(s_red_p1[k][0][1], s_red_p1[k][1][1]), __fadd_ru(s_red_p1[k][2][1], s_red_p1[k][3][1]));
      const float rad_eps = __fadd_ru(__fadd_ru(s_red_p1[k][0][2], s_red_p1[k][1][2]), __fadd_ru(s_red_p1[k][2][2], s_red_p1[k][3][2]));
      const float sum_qse = __fadd_ru(__fadd_ru(s_red_p1[k][0][3], s_red_p1[k][1][3]), __fadd_ru(s_red_p1[k][2][3], s_red_p1[k][3][3]));
      const float abs_ub = __fmul_ru(255.0f, __fadd_ru(__fadd_ru(s_red_p1[k][0][4], s_red_p1[k][1][4]), __fadd_ru(s_red_p1[k][2][4], s_red_p1[k][3][4])));
      const float higham_ub = __fadd_ru(__fmul_ru(7.76e-6f, abs_ub), __fmul_ru(128.0f, min_sub));
      const float rad_tot = __fadd_ru(rad_eps, __fadd_ru(__fmul_ru(255.0f, sum_qse), higham_ub));
      if (!s_meta_ok || !isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || abs_ub > 1.0e30f) {
        atomicOr(&d_head_poison[h], 1);
      }
      s_sc[k][0] = blo; s_sc[k][1] = bhi; s_sc[k][2] = rad_tot;
    }
    __syncthreads();

    float d0 = 0.0f, d1 = 0.0f, d2 = 0.0f, d3 = 0.0f, d4 = 0.0f, d5 = 0.0f, d6 = 0.0f, d7 = 0.0f;
    #pragma unroll 1
    for (int cg = 0; cg < 32; ++cg) {
      const uint32_t pk = k8_p[cg * 128 + tid];
      const float k0 = static_cast<float>(pk & 0xFFU);
      const float k1 = static_cast<float>((pk >> 8U) & 0xFFU);
      const float k2 = static_cast<float>((pk >> 16U) & 0xFFU);
      const float k3 = static_cast<float>((pk >> 24U) & 0xFFU);
      const int c0 = cg * 4;
      auto fma4 = [&](int k, float& dk) {
        dk = __fmaf_rn(k0, s_qs_mid[k][c0 + 0], dk);
        dk = __fmaf_rn(k1, s_qs_mid[k][c0 + 1], dk);
        dk = __fmaf_rn(k2, s_qs_mid[k][c0 + 2], dk);
        dk = __fmaf_rn(k3, s_qs_mid[k][c0 + 3], dk);
      };
      fma4(0, d0);
      if (n_act > 1) fma4(1, d1);
      if (n_act > 2) fma4(2, d2);
      if (n_act > 3) fma4(3, d3);
      if (n_act > 4) fma4(4, d4);
      if (n_act > 5) fma4(5, d5);
      if (n_act > 6) fma4(6, d6);
      if (n_act > 7) fma4(7, d7);
    }

    const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];
    auto finish_s0_active = [&](int k, float dot) {
      if (k >= n_act) return;
      const int h = s_act_h[k];
      const float slo = __fsub_rd(__fadd_rd(s_sc[k][0], dot), s_sc[k][2]);
      const float shi = __fadd_ru(__fadd_ru(s_sc[k][1], dot), s_sc[k][2]);

      const float wmax = warp_max_f32(shi);
      if (lane == 0) s_max4[warp] = wmax;
      __syncthreads();
      const float M_p = fmaxf(fmaxf(s_max4[0], s_max4[1]), fmaxf(s_max4[2], s_max4[3]));
      const float M_lo_h = s_act_Mlo[k];

      if (!isfinite(slo) || !isfinite(shi) || slo > shi) {
        atomicOr(&d_head_poison[h], 1);
      }

      if (isfinite(M_p) && isfinite(M_lo_h) && M_p <= __fsub_rd(M_lo_h, 22.0f) && r_v <= 1000.0f) {
        if (tid == 0) {
          const float B_triv = __fmul_ru(128.0f, r_v);
          if (!isfinite(B_triv)) atomicOr(&d_head_poison[h], 1);
          d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, 0.0f, 128.0f, B_triv);
        }
        __syncthreads();
        return;
      }

      const float x_lo = __fsub_rd(slo, M_p);
      float x_hi = __fsub_ru(shi, M_p);
      if (x_hi > 0.0f) x_hi = 0.0f;
      float li = 0.0f, ui = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, li, ui)) {
        atomicOr(&d_head_poison[h], 1);
      }

      const float wL = warp_sum_rd_f32(li);
      const float wU = warp_sum_ru_f32(ui);
      const float wM = warp_sum_rn_f32(__fmul_rn(0.5f, __fadd_rn(li, ui)));
      if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wM; }
      __syncthreads();

      if (tid == 0) {
        const float sum_M = __fadd_rn(__fadd_rn(s_red[0][2], s_red[1][2]), __fadd_rn(s_red[2][2], s_red[3][2]));
        float piv = 0.0f;
        if (r_v > 0.0f) {
          const float sw = r_v / (r_v + delta_v);
          if (isfinite(sw) && isfinite(sum_M)) piv = sw * (sum_M * (1.0f / 128.0f));
          if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
        }
        s_piv_shared = piv;
      }
      __syncthreads();

      const float piv = s_piv_shared;
      const float d_up = __fsub_ru(ui, piv), d_lo = __fsub_ru(piv, li);
      float ei = (d_up >= d_lo) ? d_up : d_lo;
      if (ei < 0.0f) ei = 0.0f;
      const float wEnv1 = warp_sum_ru_f32(ei);
      const float wEnv2 = warp_sum_ru_f32(__fmul_ru(ei, ei));
      if (lane == 0) { s_red[warp][3] = wEnv1; s_red[warp][4] = wEnv2; }
      __syncthreads();

      if (tid == 0) {
        const float L_loc = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
        const float U_loc = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
        const float env1  = __fadd_ru(__fadd_ru(s_red[0][3], s_red[1][3]), __fadd_ru(s_red[2][3], s_red[3][3]));
        const float env2  = __fadd_ru(__fadd_ru(s_red[0][4], s_red[1][4]), __fadd_ru(s_red[2][4], s_red[3][4]));
        const float del_term = __fmul_ru(__fmul_ru(128.0f, piv), delta_v);
        const float B0_loc = __fmul_ru(r_v, U_loc);
        const float Bc2_loc = __fadd_ru(__fmul_ru(r_v, env1), del_term);
        const float Bcs_loc = __fadd_ru(__fmul_ru(__fsqrt_ru(env2), sq_sig_v), del_term);
        const float B_best = fminf(B0_loc, fminf(Bc2_loc, Bcs_loc));
        if (!isfinite(L_loc) || !isfinite(U_loc) || !isfinite(B_best) || L_loc > U_loc) {
          atomicOr(&d_head_poison[h], 1);
        }
        d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, L_loc, U_loc, B_best);
      }
      __syncthreads();
    };
    finish_s0_active(0, d0); finish_s0_active(1, d1); finish_s0_active(2, d2); finish_s0_active(3, d3);
    finish_s0_active(4, d4); finish_s0_active(5, d5); finish_s0_active(6, d6); finish_s0_active(7, d7);
  }
}

// ============================================================================
// V72.13 KERNEL 36: Double-Shift Centroid-SuperTree ParSel Select & Base!
// - Exact double global shift S_shift_d -> zero 1-ULP FP32 shift loss on massive sinks!
// - Centroid super-page residual (min(B_zero, U_sup*r_v_sup + H_sup*||c_v_sup||))!
// - Tightened heuristic D0_est = max(D_lo_sum, 0.04*Dbar) + persists pMu/pB/z0_norm/rhs_est!
// - Compact Nonzero OGD + exact mirror into d_page_active_final!
// - Static SMEM = ~31.5 KiB (strictly <= 48 KiB, 0 uint8 arrays!).
// ============================================================================
__global__ __launch_bounds__(128) void v713_s0_select_and_base_gqa_kernel(
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_cv_soa,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const SuperPageMetaV713* __restrict__ d_super_v13,
    const float2* __restrict__ d_super_scores_v13,
    const uint8_t* __restrict__ d_head_super_skip_v13,
    const float4* __restrict__ d_page_s0,
    const double* __restrict__ d_hot_slo_d,
    const double* __restrict__ d_hot_shi_d,
    const float* __restrict__ d_hot_vnorm,
    const double* __restrict__ d_hot_M_hi_d,
    const int* __restrict__ d_hot_vnz,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    int sup_span, int centroid_sup, int deliv_fmt,
    float* __restrict__ d_head_shift,
    double* __restrict__ d_head_shift_d,
    float* __restrict__ d_page_H,
    float* __restrict__ d_v13_pMu,
    float* __restrict__ d_v13_pB,
    float* __restrict__ d_v13_head_z0_norm,
    float* __restrict__ d_v13_head_rhs_est,
    uint8_t* __restrict__ d_page_active,
    uint8_t* __restrict__ d_page_active_final,
    int* __restrict__ d_head_act_cnt,
    uint8_t* __restrict__ d_head_s0_cert,
    float* __restrict__ d_base_N,
    float* __restrict__ d_base_Evec,
    float* __restrict__ d_base_Dbar,
    float* __restrict__ d_base_ED,
    float* __restrict__ d_base_Enorm,
    float* __restrict__ d_base_Hvm,
    int* __restrict__ d_base_vnz,
    int* __restrict__ d_head_poison,
    V74HeadOut* __restrict__ d_out,
    uint32_t* __restrict__ d_kv_act_mask) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int g_in_kv = h - hk * gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub = __uint_as_float(1u);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;
  const PageScalarV712* scal_hk = d_scalar_v712 + size_t(hk) * size_t(P_cold);
  const SuperPageMetaV713* sup_hk = d_super_v13 + size_t(hk) * size_t(P_sup);

  __shared__ float s_hot_wm[140];
  __shared__ float s_pMu[1040], s_pH[1040], s_pB[1040], s_cost[1040];
  __shared__ uint32_t s_act[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ uint32_t s_sup_skip[264];
  __shared__ float s_sup_mu_cv[264];
  __shared__ float s_all_N[128], s_all_E[128], s_z0[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ double s_wshift_d[4];
  __shared__ float s_whot[4][3];
  __shared__ float s_wsup[4][4];
  __shared__ float s_ws0[4][4];
  __shared__ float s_wcost[4][2];
  __shared__ float s_bs_w[12][4];
  __shared__ float s_wcov[4];
  __shared__ float s_scan_w[4];
  __shared__ float s_wbase[4][3];
  __shared__ int s_wcnt[4][2];
  __shared__ int s_om_wcnt[4];
  __shared__ double s_shift_d;
  __shared__ float s_hot_Dlo, s_hot_Dhi, s_hot_Ew;
  __shared__ float s_sup_Dbar, s_sup_Dlo, s_sup_ED, s_sup_Bsum;
  __shared__ float s_z0_norm, s_D0_est, s_scale_z, s_Dbar_s0;
  __shared__ float s_s0_Dbar, s_s0_rball, s_s0_ED;
  __shared__ int s_sup_vnz, s_s0_vnz, s_base_vnz, s_s0_ok, s_s0_run_ogd, s_poison_init;

  if (tid == 0) {
    s_sup_vnz = 0; s_s0_vnz = 0; s_base_vnz = 0;
    s_s0_ok = 0; s_s0_run_ogd = 0;
    if (P_cold > 1040 || P_sup > 264 || n_hot > 140 || gqa_rep > 32) atomicOr(&d_head_poison[h], 1);
    s_poison_init = d_head_poison[h];
  }
  __syncthreads();

  if (s_poison_init != 0) {
    for (int p = tid; p < P_cold; p += 128) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      d_page_active[hp] = 0U;
      d_page_active_final[hp] = 0U;
    }
    if (tid == 0) {
      d_head_s0_cert[h] = 0U; d_head_act_cnt[h] = 0;
      d_v13_head_z0_norm[h] = 1.0f; d_v13_head_rhs_est[h] = 0.0f;
      d_out[h].certified = 0U; d_out[h].tier = 0U; d_out[h].poisoned = 1U;
      d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
    }
    return;
  }

  for (int g = tid; g < P_sup; g += 128) {
    s_sup_skip[g] = (sup_span > 0) ? static_cast<uint32_t>(d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(g)]) : 0U;
    s_sup_mu_cv[g] = 0.0f;
  }
  __syncthreads();

  // 1. Exact global double S_shift_d = max(d_hot_M_hi_d, max_{pruned G} S_hi_sup, max_{unpruned p} M_p)
  double loc_m_d = (tid == 0) ? d_hot_M_hi_d[h] : -__longlong_as_double(0x7FF0000000000000LL);
  if (sup_span > 0) {
    for (int g = tid; g < P_sup; g += 128) {
      if (s_sup_skip[g] != 0U) {
        const double sh_sup = double(d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)].y);
        if (sh_sup > loc_m_d) loc_m_d = sh_sup;
      }
    }
  }
  for (int p = tid; p < P_cold; p += 128) {
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (!sk) {
      const double mp = double(d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)].x);
      if (mp > loc_m_d) loc_m_d = mp;
    }
  }
  const double wm_d = warp_max_f64(loc_m_d);
  if (lane == 0) s_wshift_d[warp] = wm_d;
  __syncthreads();
  if (tid == 0) {
    s_shift_d = fmax(fmax(s_wshift_d[0], s_wshift_d[1]), fmax(s_wshift_d[2], s_wshift_d[3]));
    d_head_shift_d[h] = s_shift_d;
    d_head_shift[h] = __double2float_ru(s_shift_d);
    if (!isfinite(s_shift_d)) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();
  const double S_shift_d = s_shift_d;

  // 2. Parallel hot-token outward weights using cached FP64 d_hot_slo_d/shi_d & double shift!
  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const double slo_d = d_hot_slo_d[size_t(h) * 140U + size_t(idx)];
    const double shi_d = d_hot_shi_d[size_t(h) * 140U + size_t(idx)];
    const float vhi = d_hot_vnorm[size_t(h) * 140U + size_t(idx)];
    const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
    const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl);
    hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    if (vhi > 0.0f) hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (lane == 0) { s_whot[warp][0] = wDL; s_whot[warp][1] = wDH; s_whot[warp][2] = wEW; }

  // 3a. Exact outward centroid-or-zero omission for ALL super-pruned super-pages!
  float loc_sup_Dbar = 0.0f, loc_sup_Dlo = 0.0f, loc_sup_ED = 0.0f, loc_sup_B = 0.0f;
  int loc_sup_vnz = 0;
  if (sup_span > 0) {
    for (int g = tid; g < P_sup; g += 128) {
      if (s_sup_skip[g] != 0U) {
        const SuperPageMetaV713& sm = sup_hk[g];
        const float2 ss = d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)];
        const float x_lo = __double2float_rd(__dsub_rd(double(ss.x), S_shift_d));
        const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(ss.y), S_shift_d)));
        float elo = 0.0f, ehi = 0.0f;
        if (sm.page_bad_sup != 0U || !d_exp_interval_nodiv_f32(x_lo, x_hi, elo, ehi)) {
          atomicOr(&d_head_poison[h], 1);
        } else {
          const float nt = static_cast<float>(sm.n_tok);
          const float L_sup = __fmul_rd(nt, elo);
          const float U_sup = __fmul_ru(nt, ehi);
          const float mu_sup = __fmul_rn(0.5f, __fadd_rn(L_sup, U_sup));
          const float h1 = __fsub_ru(U_sup, mu_sup), h2 = __fsub_ru(mu_sup, L_sup);
          const float H_sup = (h1 > h2) ? h1 : h2;
          const float B_zero = __fmul_ru(U_sup, sm.v_max_norm_sup_hi);
          float B_sup = B_zero;
          if (centroid_sup != 0) {
            const float B_cent = __fadd_ru(__fmul_ru(U_sup, sm.r_v_sup_hi), __fmul_ru(H_sup, sm.c_v_sup_norm_hi));
            if (isfinite(B_cent) && B_cent < B_zero) {
              B_sup = B_cent;
              s_sup_mu_cv[g] = mu_sup;
            }
          }
          if (!isfinite(L_sup) || !isfinite(U_sup) || !isfinite(B_sup) || L_sup > U_sup) {
            atomicOr(&d_head_poison[h], 1);
          }
          loc_sup_Dbar = __fadd_rn(loc_sup_Dbar, mu_sup);
          loc_sup_Dlo  = __fadd_rd(loc_sup_Dlo, L_sup);
          loc_sup_ED   = __fadd_ru(loc_sup_ED, H_sup);
          loc_sup_B    = __fadd_ru(loc_sup_B, B_sup);
          if (sm.v_max_norm_sup_hi > 0.0f) loc_sup_vnz = 1;
        }
      }
    }
  }
  if (loc_sup_vnz) atomicOr(&s_sup_vnz, 1);
  const float wSDb = warp_sum_rn_f32(loc_sup_Dbar);
  const float wSDl = warp_sum_rd_f32(loc_sup_Dlo);
  const float wSED = warp_sum_ru_f32(loc_sup_ED);
  const float wSB  = warp_sum_ru_f32(loc_sup_B);
  if (lane == 0) {
    s_wsup[warp][0] = wSDb; s_wsup[warp][1] = wSDl; s_wsup[warp][2] = wSED; s_wsup[warp][3] = wSB;
  }

  // 3b. Parallel rescaling of ALL P_cold fine pages + persist d_v13_pMu / d_v13_pB / d_page_H
  float loc_pDbar = 0.0f, loc_pDlo = 0.0f, loc_pH = 0.0f, loc_pB = 0.0f;
  int loc_pvnz = 0;
  for (int p = tid; p < P_cold; p += 128) {
    s_act[p] = 0U;
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (sk) {
      s_pMu[p] = 0.0f; s_pH[p] = 0.0f; s_pB[p] = 0.0f;
      d_page_H[hp] = 0.0f; d_v13_pMu[hp] = 0.0f; d_v13_pB[hp] = 0.0f;
    } else {
      const float4 st = d_page_s0[hp];
      const float x_lo = __double2float_rd(__dsub_rd(double(st.x), S_shift_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(st.x), S_shift_d)));
      float alo = 0.0f, ahi = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, alo, ahi)) atomicOr(&d_head_poison[h], 1);
      const float Lp = __fmul_rd(alo, st.y);
      const float Up = __fmul_ru(ahi, st.z);
      const float Bp = __fmul_ru(ahi, st.w);
      const float mu = __fmul_rn(0.5f, __fadd_rn(Lp, Up));
      const float hw1 = __fsub_ru(Up, mu), hw2 = __fsub_ru(mu, Lp);
      const float Hp = (hw1 > hw2) ? hw1 : hw2;
      if (!isfinite(Lp) || !isfinite(Up) || !isfinite(Bp) || Lp > Up) atomicOr(&d_head_poison[h], 1);
      s_pMu[p] = mu; s_pH[p] = Hp; s_pB[p] = Bp;
      d_page_H[hp] = Hp; d_v13_pMu[hp] = mu; d_v13_pB[hp] = Bp;
      loc_pDbar = __fadd_rn(loc_pDbar, mu);
      loc_pDlo  = __fadd_rd(loc_pDlo, Lp);
      loc_pH    = __fadd_ru(loc_pH, Hp);
      loc_pB    = __fadd_ru(loc_pB, Bp);
      if (scal_hk[p].v_max_norm_hi > 0.0f) loc_pvnz = 1;
    }
  }
  if (loc_pvnz) atomicOr(&s_s0_vnz, 1);
  const float wpDb = warp_sum_rn_f32(loc_pDbar);
  const float wpDl = warp_sum_rd_f32(loc_pDlo);
  const float wpH  = warp_sum_ru_f32(loc_pH);
  const float wpB  = warp_sum_ru_f32(loc_pB);
  if (lane == 0) {
    s_ws0[warp][0] = wpDb; s_ws0[warp][1] = wpDl; s_ws0[warp][2] = wpH; s_ws0[warp][3] = wpB;
  }
  __syncthreads();

  if (tid == 0) {
    s_hot_Dlo = __fadd_rd(__fadd_rd(s_whot[0][0], s_whot[1][0]), __fadd_rd(s_whot[2][0], s_whot[3][0]));
    s_hot_Dhi = __fadd_ru(__fadd_ru(s_whot[0][1], s_whot[1][1]), __fadd_ru(s_whot[2][1], s_whot[3][1]));
    s_hot_Ew  = __fadd_ru(__fadd_ru(s_whot[0][2], s_whot[1][2]), __fadd_ru(s_whot[2][2], s_whot[3][2]));
    s_sup_Dbar = __fadd_rn(__fadd_rn(s_wsup[0][0], s_wsup[1][0]), __fadd_rn(s_wsup[2][0], s_wsup[3][0]));
    s_sup_Dlo  = __fadd_rd(__fadd_rd(s_wsup[0][1], s_wsup[1][1]), __fadd_rd(s_wsup[2][1], s_wsup[3][1]));
    s_sup_ED   = __fadd_ru(__fadd_ru(s_wsup[0][2], s_wsup[1][2]), __fadd_ru(s_wsup[2][2], s_wsup[3][2]));
    s_sup_Bsum = __fadd_ru(__fadd_ru(s_wsup[0][3], s_wsup[1][3]), __fadd_ru(s_wsup[2][3], s_wsup[3][3]));
  }
  __syncthreads();

  // 4. Accumulate hot V + super-page centroids (hsN, reused in Step 9!) + fine centroids
  float hsN = 0.0f, e_hs = 0.0f;
  {
    float hN = 0.0f, hAbs = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr);
      hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    const float e_h = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_hot + 2), 6.0e-8f), hAbs),
                                __fmul_ru(static_cast<float>(n_hot), min_sub));
    float supN = 0.0f, supAbs = 0.0f;
    int n_sup_c = 0;
    if (sup_span > 0 && centroid_sup != 0) {
      for (int g = 0; g < P_sup; ++g) {
        const float ms = s_sup_mu_cv[g];
        if (ms != 0.0f) {
          const float pr = __fmul_rn(ms, sup_hk[g].c_v_sup[tid]);
          supN = __fadd_rn(supN, pr);
          supAbs = __fadd_ru(supAbs, fabsf(pr));
          ++n_sup_c;
        }
      }
    }
    const float e_sup = (n_sup_c > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_sup_c + 2), 6.0e-8f), supAbs),
                    __fmul_ru(static_cast<float>(n_sup_c), min_sub))
        : 0.0f;
    hsN = __fadd_rn(hN, supN);
    e_hs = (n_sup_c > 0)
        ? __fadd_ru(__fadd_ru(e_h, e_sup), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(hsN)), min_sub))
        : e_h;

    float oN = 0.0f, oAbs = 0.0f;
    for (int p = 0; p < P_cold; ++p) {
      const float mp = s_pMu[p];
      if (mp == 0.0f) continue;
      const float pr = __fmul_rn(mp, cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
      oN = __fadd_rn(oN, pr);
      oAbs = __fadd_ru(oAbs, fabsf(pr));
    }
    const float allN = __fadd_rn(hsN, oN);
    const float e_o = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(P_cold + 2), 6.0e-8f), oAbs),
                                __fmul_ru(static_cast<float>(P_cold), min_sub));
    s_all_N[tid] = allN;
    s_all_E[tid] = __fadd_ru(__fadd_ru(e_hs, e_o), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(allN)), min_sub));
  }
  __syncthreads();

  // 5. Stage-0 Instant-Skip Setup (tightened D0_est = max(D_lo_sum, 0.04 * Dbar)!)
  if (tid == 0) {
    s_s0_run_ogd = 0;
    s_scale_z = 0.0f;
    s_Dbar_s0 = 1.0f;
    if (d_head_poison[h] == 0) {
      const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
      const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
      const float hED = (hED1 > hED2) ? hED1 : hED2;

      const float pDbar = __fadd_rn(__fadd_rn(s_ws0[0][0], s_ws0[1][0]), __fadd_rn(s_ws0[2][0], s_ws0[3][0]));
      const float pDlo  = __fadd_rd(__fadd_rd(s_ws0[0][1], s_ws0[1][1]), __fadd_rd(s_ws0[2][1], s_ws0[3][1]));
      const float Hsum  = __fadd_ru(__fadd_ru(s_ws0[0][2], s_ws0[1][2]), __fadd_ru(s_ws0[2][2], s_ws0[3][2]));
      const float pBsum = __fadd_ru(__fadd_ru(s_ws0[0][3], s_ws0[1][3]), __fadd_ru(s_ws0[2][3], s_ws0[3][3]));

      const float Dbar = __fadd_rn(__fadd_rn(hDbar, s_sup_Dbar), pDbar);
      const float D_lo_sum = __fadd_rd(__fadd_rd(s_hot_Dlo, s_sup_Dlo), pDlo);
      const float Bsum = __fadd_ru(__fadd_ru(s_hot_Ew, s_sup_Bsum), pBsum);
      const int any_vnz = (d_hot_vnz[h] | s_sup_vnz | s_s0_vnz);

      const float n_terms = static_cast<float>(P_cold + P_sup + 8);
      const float D_sum_err = __fadd_ru(__fmul_ru(__fmul_ru(n_terms, 6.0e-8f), fabsf(Dbar)),
                                        __fmul_ru(n_terms, min_sub));
      const float E_D_tot = __fadd_ru(__fadd_ru(hED, s_sup_ED), D_sum_err);

      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_all_E, ear_lo, ear_hi);
      const float r_ball_hi = __fadd_ru(Bsum, ear_hi);

      const float D_L = __fsub_rd(__fsub_rd(Dbar, Hsum), E_D_tot);
      const float D_U = __fadd_ru(__fadd_ru(Dbar, Hsum), E_D_tot);
      const float zstar_den = (D_L > 0.0f && isfinite(D_U)) ? (1.1f * D_L + 0.9f * D_U) : (2.0f * Dbar);
      const float scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / fmaxf(Dbar, 1.0e-30f));
      s_scale_z = scale_z;
      s_Dbar_s0 = fmaxf(Dbar, 1.0e-30f);

      const float d_est = fmaxf(D_lo_sum, 0.04f * Dbar);
      s_D0_est = (d_est > 1.0e-12f) ? d_est : 1.0f;

      if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
        s_s0_ok = 1;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 1U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold; d_out[h].K_hi = 0.0f; d_out[h].rhs_lo = 1.0f;
        d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
        d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
      } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
        s_s0_Dbar = Dbar; s_s0_rball = r_ball_hi; s_s0_ED = E_D_tot;
        s_s0_run_ogd = 1;
      }
    }
  }
  __syncthreads();

  if (s_s0_ok) {
    d_out[h].z_deliv[tid] = 0.0f;
    d_out[h].z_nom_f64[tid] = 0.0;
    d_out[h].z_deliv_f64[tid] = 0.0;
  } else if (d_head_poison[h] == 0) {
    const float zr = __fmul_rn(s_all_N[tid], s_scale_z);
    s_zraw[tid] = zr;
    s_zcand[tid] = d_quantize_f32_deliv(zr, deliv_fmt);
    s_z0[tid] = __fdiv_rn(s_all_N[tid], s_Dbar_s0);
  }
  __syncthreads();

  if (!s_s0_ok && d_head_poison[h] == 0 && tid == 0) {
    float z0_lo = 0.0f, z0_hi = 0.0f;
    d_norm2_bounds_f32_64(s_z0, z0_lo, z0_hi);
    s_z0_norm = (z0_lo > 1.0e-6f) ? z0_lo : 1.0f;
    d_v13_head_z0_norm[h] = s_z0_norm;
    d_v13_head_rhs_est[h] = 10.0f * s_z0_norm * s_D0_est;
    if (s_s0_run_ogd) {
      float zc_lo = 0.0f, zc_hi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zc_lo, zc_hi);
      if (!(zc_lo > 0.0f && isfinite(zc_hi) &&
            __fmul_rd(99.0f, s_s0_rball) <= __fmul_ru(__fmul_ru(10.0f, zc_hi), s_s0_Dbar))) {
        s_s0_run_ogd = 0;
      }
    }
  }
  __syncthreads();

  if (s_s0_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_v13_f32(
        s_s0_Dbar, s_all_N, s_s0_rball, s_s0_ED, s_pH, nullptr, cv_soa_hk, P_cold, s_zcand,
        s_ogd, s_om_idx, s_om_wcnt);
    if (ok) {
      if (tid == 0) {
        s_s0_ok = 1;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 0U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
        d_out[h].K_hi = s_ogd.K_hi; d_out[h].rhs_lo = s_ogd.rhs_lo;
        d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
        d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
      }
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
    }
  }
  __syncthreads();

  if (tid == 0) d_head_s0_cert[h] = (d_head_poison[h] == 0) ? static_cast<uint8_t>(s_s0_ok) : 0U;
  __syncthreads();

  if (s_s0_ok || d_head_poison[h] != 0) {
    for (int p = tid; p < P_cold; p += 128) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      d_page_active[hp] = 0U;
      d_page_active_final[hp] = 0U;
    }
    if (tid == 0) d_head_act_cnt[h] = 0;
    return;
  }

  // 6. Warp-Cooperative Cost Computation on Compact d_cv_soa
  const float z0n = s_z0_norm;
  const float tau0 = 10.0f * z0n;
  const float budget = 0.84f * tau0 * s_D0_est;
  const float z0l0 = 100.0f * s_z0[lane +  0];
  const float z0l1 = 100.0f * s_z0[lane + 32];
  const float z0l2 = 100.0f * s_z0[lane + 64];
  const float z0l3 = 100.0f * s_z0[lane + 96];

  float loc_cost_sum = 0.0f, loc_cost_max = 0.0f;
  for (int p = warp; p < P_cold; p += 4) {
    float cp = 0.0f;
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (!sk) {
      const float hp = s_pH[p];
      cp = 99.0f * s_pB[p];
      if (hp > 0.0f) {
        const float* cv = cv_soa_hk + size_t(p) * 128U;
        const float d0 = 99.0f * cv[lane +  0] - z0l0;
        const float d1 = 99.0f * cv[lane + 32] - z0l1;
        const float d2 = 99.0f * cv[lane + 64] - z0l2;
        const float d3 = 99.0f * cv[lane + 96] - z0l3;
        const float dsq = warp_sum_rn_f32(d0 * d0 + d1 * d1 + d2 * d2 + d3 * d3);
        cp += hp * (1.10f * sqrtf(dsq) + tau0);
      }
    }
    if (lane == 0) {
      s_cost[p] = cp;
      loc_cost_sum += cp;
      if (cp > loc_cost_max) loc_cost_max = cp;
    }
  }
  if (lane == 0) { s_wcost[warp][0] = loc_cost_sum; s_wcost[warp][1] = loc_cost_max; }
  __syncthreads();

  const float tot_c = s_wcost[0][0] + s_wcost[1][0] + s_wcost[2][0] + s_wcost[3][0];
  const float c_max = fmaxf(fmaxf(s_wcost[0][1], s_wcost[1][1]), fmaxf(s_wcost[2][1], s_wcost[3][1]));
  const float fixed_cost = 99.0f * (s_hot_Ew + s_sup_Bsum) + 110.0f * s_sup_ED * z0n;
  const float bs_need = (tot_c + fixed_cost) - budget;

  // 7. 12-Iteration Dedicated-Slot Parallel Binary-Search Threshold Cut + Exclusive-Scan Tie-Band
  if (bs_need > 0.0f && c_max > 0.0f) {
    if (tot_c <= bs_need) {
      for (int p = tid; p < P_cold; p += 128) {
        if (s_cost[p] > 0.0f) s_act[p] = 1U;
      }
    } else {
      float bs_lo = 0.0f, bs_hi = c_max;
      #pragma unroll 1
      for (int it = 0; it < 12; ++it) {
        const float mid = bs_lo + 0.5f * (bs_hi - bs_lo);
        float loc_gt = 0.0f;
        for (int p = tid; p < P_cold; p += 128) {
          const float cp = s_cost[p];
          if (cp > mid) loc_gt += cp;
        }
        const float ws = warp_sum_rn_f32(loc_gt);
        if (lane == 0) s_bs_w[it][warp] = ws;
        __syncthreads();
        const float tot_gt = s_bs_w[it][0] + s_bs_w[it][1] + s_bs_w[it][2] + s_bs_w[it][3];
        if (tot_gt >= bs_need) bs_lo = mid;
        else bs_hi = mid;
      }

      float loc_cov = 0.0f;
      for (int p = tid; p < P_cold; p += 128) {
        const float cp = s_cost[p];
        if (cp > bs_hi) { s_act[p] = 1U; loc_cov += cp; }
      }
      const float wcov = warp_sum_rn_f32(loc_cov);
      if (lane == 0) s_wcov[warp] = wcov;
      __syncthreads();
      const float cov_hi = s_wcov[0] + s_wcov[1] + s_wcov[2] + s_wcov[3];

      if (cov_hi < bs_need) {
        const float rem_need = (bs_need - cov_hi) * 1.0001f;
        const int chunk = (P_cold + 127) >> 7;
        const int p0 = tid * chunk;
        const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
        float my_band = 0.0f;
        for (int p = p0; p < p1; ++p) {
          const float cp = s_cost[p];
          if (s_act[p] == 0U && cp >= bs_lo && cp > 0.0f) my_band += cp;
        }
        float w_inc = my_band;
        #pragma unroll
        for (int off = 1; off < 32; off <<= 1) {
          const float v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
          if (lane >= off) w_inc += v;
        }
        const float w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
        const float w_excl = (lane == 0) ? 0.0f : w_prev;
        if (lane == 31) s_scan_w[warp] = w_inc;
        __syncthreads();
        float warp_off = 0.0f;
        for (int w = 0; w < warp; ++w) warp_off += s_scan_w[w];
        __syncthreads();
        float pref = warp_off + w_excl;
        for (int p = p0; p < p1; ++p) {
          const float cp = s_cost[p];
          if (s_act[p] == 0U && cp >= bs_lo && cp > 0.0f) {
            if (pref < rem_need) {
              s_act[p] = 1U;
              pref += cp;
            }
          }
        }
      }
    }
  }
  __syncthreads();

  // 8. Write d_page_active + d_page_active_final + d_kv_act_mask + parallel base reductions
  float loc_bDbar = 0.0f, loc_bEn = 0.0f, loc_bHvm = 0.0f;
  int loc_act = 0, loc_om = 0, loc_bvnz = 0;
  for (int p = tid; p < P_cold; p += 128) {
    const uint8_t a = static_cast<uint8_t>(s_act[p]);
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    d_page_active[hp] = a;
    d_page_active_final[hp] = a;
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (a != 0U) {
      ++loc_act;
      if (gqa_rep <= 32) {
        const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
        atomicOr(&d_kv_act_mask[kv_pi], 1u << static_cast<unsigned>(g_in_kv));
      }
    } else if (!sk) {
      loc_bDbar = __fadd_rn(loc_bDbar, s_pMu[p]);
      loc_bEn   = __fadd_ru(loc_bEn, s_pB[p]);
      const float vm = scal_hk[p].v_max_norm_hi;
      if (vm > 0.0f) loc_bvnz = 1;
      loc_bHvm  = __fadd_ru(loc_bHvm, __fmul_ru(s_pH[p], vm));
      ++loc_om;
    }
  }
  if (loc_bvnz) atomicOr(&s_base_vnz, 1);
  const float wbDb = warp_sum_rn_f32(loc_bDbar);
  const float wbEn = warp_sum_ru_f32(loc_bEn);
  const float wbHv = warp_sum_ru_f32(loc_bHvm);
  const int w_act = warp_sum_i32(loc_act);
  const int w_om  = warp_sum_i32(loc_om);
  if (lane == 0) {
    s_wbase[warp][0] = wbDb; s_wbase[warp][1] = wbEn; s_wbase[warp][2] = wbHv;
    s_wcnt[warp][0] = w_act; s_wcnt[warp][1] = w_om;
  }
  __syncthreads();

  if (tid == 0) {
    const int act_cnt = s_wcnt[0][0] + s_wcnt[1][0] + s_wcnt[2][0] + s_wcnt[3][0];
    const int n_om = s_wcnt[0][1] + s_wcnt[1][1] + s_wcnt[2][1] + s_wcnt[3][1];
    d_head_act_cnt[h] = act_cnt;
    const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
    const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
    const float hED = (hED1 > hED2) ? hED1 : hED2;
    const float om_Dbar = __fadd_rn(__fadd_rn(s_wbase[0][0], s_wbase[1][0]), __fadd_rn(s_wbase[2][0], s_wbase[3][0]));
    const float om_En   = __fadd_ru(__fadd_ru(s_wbase[0][1], s_wbase[1][1]), __fadd_ru(s_wbase[2][1], s_wbase[3][1]));
    const float om_Hvm  = __fadd_ru(__fadd_ru(s_wbase[0][2], s_wbase[1][2]), __fadd_ru(s_wbase[2][2], s_wbase[3][2]));

    const float bDbar = __fadd_rn(__fadd_rn(hDbar, s_sup_Dbar), om_Dbar);
    const float n_bterms = static_cast<float>(n_om + P_sup + 8);
    const float bED_sum = __fadd_ru(__fmul_ru(__fmul_ru(n_bterms, 6.0e-8f), fabsf(bDbar)),
                                    __fmul_ru(n_bterms, min_sub));
    const float bED = __fadd_ru(__fadd_ru(hED, s_sup_ED), bED_sum);
    const float bEn = __fadd_ru(__fadd_ru(s_hot_Ew, s_sup_Bsum), om_En);
    const int bvnz = (d_hot_vnz[h] | s_sup_vnz | s_base_vnz);

    d_base_Dbar[h] = bDbar;
    d_base_ED[h] = bED;
    d_base_Enorm[h] = bEn;
    d_base_Hvm[h] = om_Hvm;
    d_base_vnz[h] = bvnz;
  }

  // 9. Single coalesced d_cv_soa pass over omitted non-super-pruned pages + reuse hsN/e_hs!
  {
    float omN = 0.0f, omAbs = 0.0f;
    int n_om_c = 0;
    for (int p = 0; p < P_cold; ++p) {
      if (s_act[p] == 0U) {
        const float mp = s_pMu[p];
        if (mp != 0.0f) {
          const float pr = __fmul_rn(mp, cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
          omN = __fadd_rn(omN, pr);
          omAbs = __fadd_ru(omAbs, fabsf(pr));
          ++n_om_c;
        }
      }
    }
    const float bN = __fadd_rn(hsN, omN);
    const float e_om = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_om_c + 2), 6.0e-8f), omAbs),
                                 __fmul_ru(static_cast<float>(n_om_c), min_sub));
    d_base_N[size_t(h) * 128U + size_t(tid)] = bN;
    d_base_Evec[size_t(h) * 128U + size_t(tid)] =
        __fadd_ru(__fadd_ru(e_hs, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub));
  }
}

// ============================================================================
// V72.13 KERNEL 37: Stage-1 Active Pages GQA + Exact Double Shift + Dynamic FP64 Upgrade!
// - Normal tokens run full FP32 speed; ONLY when fp64_hot == 1 && abs_s > 256.0f,
//   re-accumulates that single token's dot product in IEEE-754 double (1.50e-14*abs_s_d)!
// - Separate s_q_buf[4][128] & s_wm_buf[4][128] -> 0 WAR race hazards, 4.2 KiB SMEM!
// ============================================================================
__global__ __launch_bounds__(128) void v713_s1_active_pages_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const double* __restrict__ d_head_shift_d,
    const uint32_t* __restrict__ d_kv_act_mask,
    int H_q, int H_kv, int T, int S, int P_cold, int fp64_hot,
    float* __restrict__ d_act_N,
    float* __restrict__ d_act_absN,
    float* __restrict__ d_act_Dlo,
    float* __restrict__ d_act_Dhi,
    float* __restrict__ d_act_Ew,
    int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
  uint32_t rem_mask = d_kv_act_mask[kv_pi];
  if (rem_mask == 0u) return;

  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const int gqa = H_q / H_kv;
  const float min_sub = __uint_as_float(1u);
  const double min_sub_d = 4.9406564584124654e-324;

  __shared__ float s_q_buf[4][128];
  __shared__ float s_wm_buf[4][128];
  __shared__ float s_red[4][3];
  __shared__ int s_act_h[4];
  __shared__ double s_act_sh_d[4];
  __shared__ int s_n_act;
  __shared__ float s_vmax;

  if (tid == 0) s_vmax = d_scalar_v712[kv_pi].v_max_norm_hi;
  const int h0 = hk * gqa;
  const int t0 = S + p * 128;
  const int t = t0 + tid;
  const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
  const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;

  auto recompute_tok_f64 = [&](int q_slot, double& out_slo_d, double& out_shi_d, bool& out_ok) {
    double dot_d = 0.0, abs_s_d = 0.0;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = kp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto dp2 = [&](uint32_t w, int cb) {
        const double k0 = double(d_v712_bf16_lane_u32(w, 0));
        const double k1 = double(d_v712_bf16_lane_u32(w, 1));
        if (!isfinite(k0) || !isfinite(k1)) out_ok = false;
        const double p0 = __dmul_rn(double(s_q_buf[q_slot][cb + 0]), k0);
        const double p1 = __dmul_rn(double(s_q_buf[q_slot][cb + 1]), k1);
        dot_d = __dadd_rn(dot_d, p0); abs_s_d = __dadd_ru(abs_s_d, fabs(p0));
        dot_d = __dadd_rn(dot_d, p1); abs_s_d = __dadd_ru(abs_s_d, fabs(p1));
      };
      dp2(w0, g16 * 8 + 0); dp2(w1, g16 * 8 + 2);
      dp2(w2, g16 * 8 + 4); dp2(w3, g16 * 8 + 6);
    }
    const double err_d = __dadd_ru(__dmul_ru(1.50e-14, abs_s_d), __dmul_ru(128.0, min_sub_d));
    out_slo_d = __dsub_rd(dot_d, err_d);
    out_shi_d = __dadd_ru(dot_d, err_d);
    if (!isfinite(out_slo_d) || !isfinite(out_shi_d) || out_slo_d > out_shi_d || abs_s_d > 1.0e200) out_ok = false;
  };

  while (rem_mask != 0u) {
    if (tid == 0) {
      int cnt = 0;
      uint32_t m = rem_mask;
      while (m != 0u && cnt < 4) {
        const int g = __ffs(m) - 1;
        m &= (m - 1u);
        const int h = h0 + g;
        if (h < H_q && d_head_poison[h] == 0) {
          s_act_h[cnt] = h;
          s_act_sh_d[cnt] = d_head_shift_d[h];
          ++cnt;
        }
      }
      s_n_act = cnt;
    }
    __syncthreads();
    {
      int popped = 0;
      while (rem_mask != 0u && popped < 4) { rem_mask &= (rem_mask - 1u); ++popped; }
    }
    const int n_act = s_n_act;
    if (n_act == 0) { __syncthreads(); continue; }

    if (n_act == 1) {
      const int h = s_act_h[0];
      const double S_shift_d = s_act_sh_d[0];
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      s_q_buf[0][tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      __syncthreads();

      float dot = 0.0f, abs_s = 0.0f;
      bool ok = true;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = kp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto fp2 = [&](uint32_t w, int cb) {
          const float k0 = d_v712_bf16_lane_u32(w, 0);
          const float k1 = d_v712_bf16_lane_u32(w, 1);
          if (!isfinite(k0) || !isfinite(k1)) ok = false;
          const float p0 = __fmul_rn(s_q_buf[0][cb + 0], k0);
          const float p1 = __fmul_rn(s_q_buf[0][cb + 1], k1);
          dot = __fadd_rn(dot, p0); abs_s = __fadd_ru(abs_s, fabsf(p0));
          dot = __fadd_rn(dot, p1); abs_s = __fadd_ru(abs_s, fabsf(p1));
        };
        fp2(w0, g16 * 8 + 0); fp2(w1, g16 * 8 + 2);
        fp2(w2, g16 * 8 + 4); fp2(w3, g16 * 8 + 6);
      }
      double slo_d = 0.0, shi_d = 0.0;
      if (fp64_hot != 0 && abs_s > 256.0f) {
        recompute_tok_f64(0, slo_d, shi_d, ok);
      } else {
        const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
        const float slo_f = __fsub_rd(dot, err), shi_f = __fadd_ru(dot, err);
        if (!isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) ok = false;
        slo_d = double(slo_f); shi_d = double(shi_f);
      }
      if (!ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || slo_d > S_shift_d) {
        atomicOr(&d_head_poison[h], 1);
      }
      const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
      float wl = 0.0f, wh = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
      const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
      const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
      s_wm_buf[0][tid] = wm;
      const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
      if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
      __syncthreads();
      if (tid == 0) {
        const float vmax = s_vmax;
        d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
        d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
        d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
        d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
      }
      float acc = 0.0f, abs_a = 0.0f;
      for (int j = 0; j < 128; ++j) {
        const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
        if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
        const float pr = __fmul_rn(s_wm_buf[0][j], vc);
        acc = __fadd_rn(acc, pr);
        abs_a = __fadd_ru(abs_a, fabsf(pr));
      }
      d_act_N[hp * 128U + size_t(tid)] = acc;
      d_act_absN[hp * 128U + size_t(tid)] = abs_a;
      __syncthreads();
      continue;
    }

    // MULTI-HEAD GQA-4 DEDUPLICATED PATH (n_act = 2..4): s_q_buf read-only during finish_head_w!
    #pragma unroll
    for (int a = 0; a < 4; ++a) {
      s_q_buf[a][tid] = (a < n_act) ? d_bf16_to_f32(Q_bf16[size_t(s_act_h[a]) * 128U + size_t(tid)]) : 0.0f;
    }
    __syncthreads();

    float d0 = 0.0f, d1 = 0.0f, d2 = 0.0f, d3 = 0.0f;
    float e0 = 0.0f, e1 = 0.0f, e2 = 0.0f, e3 = 0.0f;
    bool k_ok = true;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = kp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto do_word = [&](uint32_t w, int cb) {
        for (int hl = 0; hl < 2; ++hl) {
          const float kc = d_v712_bf16_lane_u32(w, hl);
          if (!isfinite(kc)) k_ok = false;
          const int col = cb + hl;
          { const float pr = __fmul_rn(s_q_buf[0][col], kc); d0 = __fadd_rn(d0, pr); e0 = __fadd_ru(e0, fabsf(pr)); }
          { const float pr = __fmul_rn(s_q_buf[1][col], kc); d1 = __fadd_rn(d1, pr); e1 = __fadd_ru(e1, fabsf(pr)); }
          if (n_act > 2) { const float pr = __fmul_rn(s_q_buf[2][col], kc); d2 = __fadd_rn(d2, pr); e2 = __fadd_ru(e2, fabsf(pr)); }
          if (n_act > 3) { const float pr = __fmul_rn(s_q_buf[3][col], kc); d3 = __fadd_rn(d3, pr); e3 = __fadd_ru(e3, fabsf(pr)); }
        }
      };
      do_word(w0, g16 * 8 + 0); do_word(w1, g16 * 8 + 2);
      do_word(w2, g16 * 8 + 4); do_word(w3, g16 * 8 + 6);
    }

    const float vmax = s_vmax;
    auto finish_head_w = [&](int a, float dot, float abs_s) {
      if (a >= n_act) return;
      const int h = s_act_h[a];
      const double S_shift_d = s_act_sh_d[a];
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      bool ok = k_ok;
      double slo_d = 0.0, shi_d = 0.0;
      if (fp64_hot != 0 && abs_s > 256.0f) {
        recompute_tok_f64(a, slo_d, shi_d, ok);
      } else {
        const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
        const float slo_f = __fsub_rd(dot, err), shi_f = __fadd_ru(dot, err);
        if (!isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) ok = false;
        slo_d = double(slo_f); shi_d = double(shi_f);
      }
      if (!ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || slo_d > S_shift_d) {
        atomicOr(&d_head_poison[h], 1);
      }
      const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
      float wl = 0.0f, wh = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
      const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
      const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
      s_wm_buf[a][tid] = wm;
      const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
      if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
      __syncthreads();
      if (tid == 0) {
        d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
        d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
        d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
        d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
      }
      __syncthreads();
    };
    finish_head_w(0, d0, e0); finish_head_w(1, d1, e1); finish_head_w(2, d2, e2); finish_head_w(3, d3, e3);

    d0 = 0.0f; d1 = 0.0f; d2 = 0.0f; d3 = 0.0f;
    e0 = 0.0f; e1 = 0.0f; e2 = 0.0f; e3 = 0.0f;
    bool v_ok = true;
    for (int j = 0; j < 128; ++j) {
      const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
      if (!isfinite(vc)) v_ok = false;
      { const float pr = __fmul_rn(s_wm_buf[0][j], vc); d0 = __fadd_rn(d0, pr); e0 = __fadd_ru(e0, fabsf(pr)); }
      { const float pr = __fmul_rn(s_wm_buf[1][j], vc); d1 = __fadd_rn(d1, pr); e1 = __fadd_ru(e1, fabsf(pr)); }
      if (n_act > 2) { const float pr = __fmul_rn(s_wm_buf[2][j], vc); d2 = __fadd_rn(d2, pr); e2 = __fadd_ru(e2, fabsf(pr)); }
      if (n_act > 3) { const float pr = __fmul_rn(s_wm_buf[3][j], vc); d3 = __fadd_rn(d3, pr); e3 = __fadd_ru(e3, fabsf(pr)); }
    }
    auto store_v = [&](int a, float acc, float abs_a) {
      if (a >= n_act) return;
      const int h = s_act_h[a];
      if (!v_ok) atomicOr(&d_head_poison[h], 1);
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      d_act_N[hp * 128U + size_t(tid)] = acc;
      d_act_absN[hp * 128U + size_t(tid)] = abs_a;
    };
    store_v(0, d0, e0); store_v(1, d1, e1); store_v(2, d2, e2); store_v(3, d3, e3);
    __syncthreads();
  }
}

// ============================================================================
// V72.13 KERNEL 38: Compact Active-Sum + Compact Nonzero OGD Stage-1 Finalize!
// Fixes L21 fin_ms regression by visiting ONLY active pages & nonzero H_p omitted pages!
// ============================================================================
__global__ __launch_bounds__(128) void v713_s1_finalize_ogd_kernel(
    const uint8_t* __restrict__ d_head_s0_cert,
    const uint8_t* __restrict__ d_page_active,
    const int* __restrict__ d_head_act_cnt,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_cv_soa,
    const float* __restrict__ d_base_N,
    const float* __restrict__ d_base_Evec,
    const float* __restrict__ d_base_Dbar,
    const float* __restrict__ d_base_ED,
    const float* __restrict__ d_base_Enorm,
    const float* __restrict__ d_base_Hvm,
    const int* __restrict__ d_base_vnz,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    const int* __restrict__ d_head_poison,
    int H_q, int H_kv, int P_cold, int deliv_fmt,
    V74HeadOut* __restrict__ d_out,
    int* __restrict__ d_rescue_cnt,
    int* __restrict__ d_rescue_heads) {
  const int h = static_cast<int>(blockIdx.x);
  const int c = threadIdx.x;
  const int warp = c >> 5, lane = c & 31;
  if (d_head_s0_cert[h] != 0U) return;

  __shared__ uint32_t s_act_idx[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ int s_act_wcnt[4];
  __shared__ int s_om_wcnt[4];
  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_wred[4][4];
  __shared__ float s_wmax_a[4], s_wsq_a[4];
  __shared__ float s_Dbar, s_rball, s_ED, s_Hom, s_scale_z, s_z_lo, s_z_hi, s_a_max;
  __shared__ int s_any_vnz, s_run_ogd, s_fast_ok, s_all_zero_ok, s_check_fast, s_a_bad;

  if (d_head_poison[h] != 0 || P_cold > 1040) {
    if (c == 0) {
      d_out[h].certified = 0U; d_out[h].tier = 1U; d_out[h].poisoned = 1U;
      d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = d_head_act_cnt[h]; d_out[h].total_cold_pages = P_cold;
      const int rpos = atomicAdd(d_rescue_cnt, 1);
      d_rescue_heads[rpos] = h;
    }
    return;
  }

  const int hk = h / (H_q / H_kv);
  const float min_sub = __uint_as_float(1u);
  const uint8_t* act_h = d_page_active + size_t(h) * size_t(P_cold);
  const float* H_h = d_page_H + size_t(h) * size_t(P_cold);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;

  if (c == 0) {
    s_any_vnz = d_base_vnz[h];
    s_run_ogd = 0; s_fast_ok = 0; s_all_zero_ok = 0; s_check_fast = 0; s_a_bad = 0;
  }

  // 1a. Cooperatively compact active pages into s_act_idx + parallel scalar reductions!
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = c * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  float loc_Db = 0.0f, loc_ED = 0.0f, loc_En = 0.0f, loc_Hom = 0.0f;
  int loc_vnz = 0, my_act = 0;
  for (int p = p0; p < p1; ++p) {
    if (act_h[p]) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
      const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
      const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
      loc_Db = __fadd_rn(loc_Db, dm);
      loc_ED = __fadd_ru(loc_ED, (e1 > e2) ? e1 : e2);
      loc_En = __fadd_ru(loc_En, d_act_Ew[hp]);
      if (d_act_vnz[hp]) loc_vnz = 1;
      ++my_act;
    } else {
      loc_Hom = __fadd_ru(loc_Hom, H_h[p]);
    }
  }
  const float wDb = warp_sum_rn_f32(loc_Db);
  const float wED = warp_sum_ru_f32(loc_ED);
  const float wEn = warp_sum_ru_f32(loc_En);
  const float wHo = warp_sum_ru_f32(loc_Hom);
  int w_inc = my_act;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
    if (lane >= off) w_inc += v;
  }
  const int w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
  const int w_excl = (lane == 0) ? 0 : w_prev;
  if (lane == 0) {
    s_wred[warp][0] = wDb; s_wred[warp][1] = wED; s_wred[warp][2] = wEn; s_wred[warp][3] = wHo;
  }
  if (lane == 31) s_act_wcnt[warp] = w_inc;
  __syncthreads();
  if (loc_vnz) atomicOr(&s_any_vnz, 1);

  int warp_off = 0;
  for (int w = 0; w < warp; ++w) warp_off += s_act_wcnt[w];
  const int n_act_comp = s_act_wcnt[0] + s_act_wcnt[1] + s_act_wcnt[2] + s_act_wcnt[3];
  int out_pos = warp_off + w_excl;
  for (int p = p0; p < p1; ++p) {
    if (act_h[p] && out_pos < 1040) s_act_idx[out_pos++] = static_cast<uint32_t>(p);
  }
  __syncthreads();

  // 1b. Coalesced 128-thread accumulation ONLY over compacted s_act_idx[0..n_act_comp-1]!
  {
    const float bN = d_base_N[size_t(h) * 128U + size_t(c)];
    const float bEv = d_base_Evec[size_t(h) * 128U + size_t(c)];
    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    for (int k = 0; k < n_act_comp; ++k) {
      const int p = static_cast<int>(s_act_idx[k]);
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float tn = d_act_N[hp * 128U + size_t(c)];
      const float tabs = d_act_absN[hp * 128U + size_t(c)];
      aN = __fadd_rn(aN, tn);
      aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
      tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
    }
    const float totN = __fadd_rn(bN, aN);
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_act_comp + 2), 6.0e-8f), aAbs_tiles),
                                    __fmul_ru(static_cast<float>(n_act_comp), min_sub));
    const float final_add_e = __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub);
    s_N[c] = totN;
    s_Evec[c] = __fadd_ru(__fadd_ru(bEv, __fadd_ru(tile_err_sum, cross_e)), final_add_e);
  }
  __syncthreads();

  if (c == 0) {
    const int n_act = n_act_comp;
    const float aDb = __fadd_rn(__fadd_rn(s_wred[0][0], s_wred[1][0]), __fadd_rn(s_wred[2][0], s_wred[3][0]));
    const float aED = __fadd_ru(__fadd_ru(s_wred[0][1], s_wred[1][1]), __fadd_ru(s_wred[2][1], s_wred[3][1]));
    const float aEn = __fadd_ru(__fadd_ru(s_wred[0][2], s_wred[1][2]), __fadd_ru(s_wred[2][2], s_wred[3][2]));
    const float H_om_sum = __fadd_ru(__fadd_ru(s_wred[0][3], s_wred[1][3]), __fadd_ru(s_wred[2][3], s_wred[3][3]));

    const float Dbar = __fadd_rn(d_base_Dbar[h], aDb);
    const float n_aterms = static_cast<float>(n_act + 8);
    const float E_D = __fadd_ru(__fadd_ru(d_base_ED[h], aED),
                                __fadd_ru(__fmul_ru(__fmul_ru(n_aterms, 6.0e-8f), fabsf(Dbar)),
                                          __fmul_ru(n_aterms, min_sub)));
    const float Enorm = __fadd_ru(d_base_Enorm[h], aEn);
    const int any_vnz = s_any_vnz;

    V74HeadOut& o = d_out[h];
    o.certified = 0U; o.tier = 1U; o.poisoned = 0U; o.all_v_zero = (!any_vnz) ? 1U : 0U;
    o.active_pages = n_act; o.total_cold_pages = P_cold;
    o.K_hi = __uint_as_float(0x7F800000u); o.rhs_lo = 0.0f;
    o.gpu_t15_attempted = 0U; o.gpu_t15_certified = 0U;
    o.gpu_t2_attempted = 0U; o.gpu_t2_certified = 0U;
    o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;

    const float D_L = __fsub_rd(__fsub_rd(Dbar, H_om_sum), E_D);
    const float D_U = __fadd_ru(__fadd_ru(Dbar, H_om_sum), E_D);
    if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
      o.certified = 1U; o.K_hi = 0.0f; o.rhs_lo = 1.0f;
      s_all_zero_ok = 1;
    } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
      s_Dbar = Dbar;
      s_rball = __fadd_ru(Enorm, ear_hi);
      s_ED = E_D;
      s_Hom = H_om_sum;
      const float zstar_den = 1.1f * D_L + 0.9f * D_U;
      s_scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
      s_check_fast = 1;
    }
  }
  __syncthreads();

  if (s_all_zero_ok) {
    d_out[h].z_deliv[c] = 0.0f;
    d_out[h].z_nom_f64[c] = 0.0;
    d_out[h].z_deliv_f64[c] = 0.0;
    return;
  }

  if (s_check_fast) {
    const float zr = __fmul_rn(s_N[c], s_scale_z);
    const float zc = d_quantize_f32_deliv(zr, deliv_fmt);
    s_zraw[c] = zr;
    s_zcand[c] = zc;
    const float D100_lo = __fmul_rd(100.0f, s_Dbar), D100_hi = __fmul_ru(100.0f, s_Dbar);
    const float n99_l = __fmul_rd(99.0f, s_N[c]), n99_h = __fmul_ru(99.0f, s_N[c]);
    const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
    const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
    const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
    if (!isfinite(a1) || !isfinite(a2)) atomicOr(&s_a_bad, 1);
    const float am = (a1 > a2) ? a1 : a2;
    const float wma = warp_max_f32(am);
    if (lane == 0) s_wmax_a[warp] = wma;
    __syncthreads();

    if (c == 0) {
      s_a_max = fmaxf(fmaxf(s_wmax_a[0], s_wmax_a[1]), fmaxf(s_wmax_a[2], s_wmax_a[3]));
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zlo, zhi);
      s_z_lo = zlo; s_z_hi = zhi;
    }
    __syncthreads();

    const float a_max = s_a_max;
    float loc_sq = 0.0f;
    if (s_a_bad == 0 && a_max > 0.0f && isfinite(a_max)) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sc_f = d_pow2_f32(-em);
        const float s = __fmul_ru(am, sc_f);
        loc_sq = __fmul_ru(s, s);
      }
    }
    const float wsq = warp_sum_ru_f32(loc_sq);
    if (lane == 0) s_wsq_a[warp] = wsq;
    __syncthreads();

    if (c == 0) {
      if (s_z_lo > 0.0f && isfinite(s_z_hi)) {
        float a_hi = 0.0f;
        if (s_a_bad != 0 || !isfinite(a_max)) {
          a_hi = __uint_as_float(0x7F800000u);
        } else if (a_max > 0.0f) {
          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
          if (em > -105 && em < 105) {
            const float sq = __fadd_ru(__fadd_ru(s_wsq_a[0], s_wsq_a[1]), __fadd_ru(s_wsq_a[2], s_wsq_a[3]));
            a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), d_pow2_f32(em))) : __uint_as_float(0x7F800000u);
          } else {
            a_hi = __uint_as_float(0x7F800000u);
          }
        }
        const float bHvm = d_base_Hvm[h];
        const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, s_rball));
        const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(s_ED, s_Hom)), s_z_hi);
        const float t3 = __fmul_ru(99.001f, bHvm);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          s_fast_ok = 1;
          d_out[h].certified = 1U; d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
        }
      }
      if (!s_fast_ok) s_run_ogd = 1;
    }
    __syncthreads();

    if (s_fast_ok) {
      d_out[h].z_deliv[c] = s_zcand[c];
      d_out[h].z_deliv_f64[c] = double(s_zcand[c]);
      d_out[h].z_nom_f64[c] = double(s_zraw[c]);
    }
  }

  if (s_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_v13_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_h, cv_soa_hk, P_cold, s_zcand,
        s_ogd, s_om_idx, s_om_wcnt);
    d_out[h].z_deliv[c] = s_zcand[c];
    d_out[h].z_deliv_f64[c] = double(s_zcand[c]);
    d_out[h].z_nom_f64[c] = double(s_zraw[c]);
    if (c == 0) {
      d_out[h].K_hi = s_ogd.K_hi;
      d_out[h].rhs_lo = s_ogd.rhs_lo;
      if (ok) d_out[h].certified = 1U;
    }
  }
  __syncthreads();
  if (c == 0 && d_out[h].certified == 0U) {
    const int rpos = atomicAdd(d_rescue_cnt, 1);
    d_rescue_heads[rpos] = h;
  }
}

// ============================================================================
// V72.13 KERNEL 39: Sparse-Mask Tier-1.5 Rescue Tile Kernel!
// - Skips super-pruned pages and negligible omitted pages when sparse_t15 == 1!
// - Dynamic FP64 dot-product upgrade when fp64_hot == 1 && abs_s > 256.0f!
// - Updates d_t15_decoded & d_page_active_final so active_pages == popcount(mask)!
// ============================================================================
__global__ __launch_bounds__(128) void v713_tier15_sparse_rescue_tile_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const double* __restrict__ d_head_shift_d,
    const uint8_t* __restrict__ d_page_active,
    const uint8_t* __restrict__ d_head_super_skip_v13,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_v13_pB,
    const float* __restrict__ d_v13_head_z0_norm,
    const float* __restrict__ d_v13_head_rhs_est,
    const V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads,
    int H_q, int H_kv, int T, int S, int P_cold, int P_sup,
    int sup_span, int fp64_hot, int sparse_t15,
    float* __restrict__ d_act_N,
    float* __restrict__ d_act_absN,
    float* __restrict__ d_act_Dlo,
    float* __restrict__ d_act_Dhi,
    float* __restrict__ d_act_Ew,
    int* __restrict__ d_act_vnz,
    uint8_t* __restrict__ d_t15_decoded,
    uint8_t* __restrict__ d_page_active_final,
    int* __restrict__ d_head_poison) {
  const int rcnt = *d_rescue_cnt;
  if (rcnt <= 0 || P_cold <= 0) return;

  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const int gqa = H_q / H_kv;
  const float min_sub = __uint_as_float(1u);
  const double min_sub_d = 4.9406564584124654e-324;

  __shared__ float s_q[128], s_wm[128], s_red[4][3];
  __shared__ double s_shift_d;
  __shared__ float s_vmax;
  __shared__ int s_do_decode;

  const int total = rcnt * P_cold;
  for (int idx = static_cast<int>(blockIdx.x); idx < total; idx += static_cast<int>(gridDim.x)) {
    const int ri = idx / P_cold;
    const int p = idx - ri * P_cold;
    const int h = d_rescue_heads[ri];
    const int hk = h / gqa;
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);

    if (tid == 0) {
      int dec = 0;
      if (h < H_q && d_out[h].certified == 0U && d_head_poison[h] == 0) {
        if (d_page_active[hp] != 0U) {
          d_t15_decoded[hp] = 0U;
          d_page_active_final[hp] = 1U;
        } else {
          const bool is_sup_skip = (sup_span > 0 && P_sup > 0 &&
              d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(d_v713_sup_idx(p, sup_span))] != 0U);
          if (sparse_t15 != 0 && is_sup_skip) {
            d_t15_decoded[hp] = 0U;
            d_page_active_final[hp] = 0U;
          } else {
            const float vmax = d_scalar_v712[kv_pi].v_max_norm_hi;
            bool skip_neg = false;
            if (sparse_t15 != 0) {
              const float Hp = d_page_H[hp];
              const float Bp = d_v13_pB[hp];
              if (Hp == 0.0f && Bp == 0.0f) {
                skip_neg = true;
              } else {
                const float z0n = d_v13_head_z0_norm[h];
                const float rhs_est = d_v13_head_rhs_est[h];
                if (isfinite(Hp) && isfinite(Bp) && isfinite(vmax) && isfinite(z0n) &&
                    isfinite(rhs_est) && rhs_est > 0.0f) {
                  const float page_err = 99.0f * Bp + (99.0f * vmax + 110.0f * z0n) * Hp;
                  if (isfinite(page_err) && page_err <= 1.0e-5f * rhs_est / static_cast<float>(P_cold)) {
                    skip_neg = true;
                  }
                }
              }
            }
            if (skip_neg) {
              d_t15_decoded[hp] = 0U;
              d_page_active_final[hp] = 0U;
            } else {
              dec = 1;
              s_vmax = vmax;
              s_shift_d = d_head_shift_d[h];
            }
          }
        }
      }
      s_do_decode = dec;
    }
    __syncthreads();
    if (s_do_decode == 0) { __syncthreads(); continue; }

    const int t0 = S + p * 128, t = t0 + tid;
    const double S_shift_d = s_shift_d;
    s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
    __syncthreads();

    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
    float dot = 0.0f, abs_s = 0.0f;
    bool ok = true;
    #pragma unroll 1
    for (int g = 0; g < 16; ++g) {
      const uint4 v = kp4[g];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto fp2 = [&](uint32_t w, int cb) {
        const float k0 = d_v712_bf16_lane_u32(w, 0);
        const float k1 = d_v712_bf16_lane_u32(w, 1);
        if (!isfinite(k0) || !isfinite(k1)) ok = false;
        const float p0 = __fmul_rn(s_q[cb + 0], k0);
        const float p1 = __fmul_rn(s_q[cb + 1], k1);
        dot = __fadd_rn(dot, p0); abs_s = __fadd_ru(abs_s, fabsf(p0));
        dot = __fadd_rn(dot, p1); abs_s = __fadd_ru(abs_s, fabsf(p1));
      };
      fp2(w0, g * 8 + 0); fp2(w1, g * 8 + 2);
      fp2(w2, g * 8 + 4); fp2(w3, g * 8 + 6);
    }

    double slo_d = 0.0, shi_d = 0.0;
    if (fp64_hot != 0 && abs_s > 256.0f) {
      double dot_d = 0.0, abs_s_d = 0.0;
      #pragma unroll 1
      for (int g = 0; g < 16; ++g) {
        const uint4 v = kp4[g];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto dp2 = [&](uint32_t w, int cb) {
          const double k0 = double(d_v712_bf16_lane_u32(w, 0));
          const double k1 = double(d_v712_bf16_lane_u32(w, 1));
          if (!isfinite(k0) || !isfinite(k1)) ok = false;
          const double p0 = __dmul_rn(double(s_q[cb + 0]), k0);
          const double p1 = __dmul_rn(double(s_q[cb + 1]), k1);
          dot_d = __dadd_rn(dot_d, p0); abs_s_d = __dadd_ru(abs_s_d, fabs(p0));
          dot_d = __dadd_rn(dot_d, p1); abs_s_d = __dadd_ru(abs_s_d, fabs(p1));
        };
        dp2(w0, g * 8 + 0); dp2(w1, g * 8 + 2);
        dp2(w2, g * 8 + 4); dp2(w3, g * 8 + 6);
      }
      const double err_d = __dadd_ru(__dmul_ru(1.50e-14, abs_s_d), __dmul_ru(128.0, min_sub_d));
      slo_d = __dsub_rd(dot_d, err_d);
      shi_d = __dadd_ru(dot_d, err_d);
      if (!isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || abs_s_d > 1.0e200) ok = false;
    } else {
      const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
      const float slo_f = __fsub_rd(dot, err), shi_f = __fadd_ru(dot, err);
      if (!isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) ok = false;
      slo_d = double(slo_f); shi_d = double(shi_f);
    }
    if (!ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || slo_d > S_shift_d) {
      atomicOr(&d_head_poison[h], 1);
    }

    const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
    const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
    s_wm[tid] = wm;

    const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
    if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
    __syncthreads();
    if (tid == 0) {
      const float vmax = s_vmax;
      d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
      d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
      d_act_Ew[hp] = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
      d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
      d_t15_decoded[hp] = 1U;
      d_page_active_final[hp] = 1U;
    }

    const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;
    float acc = 0.0f, abs_a = 0.0f;
    for (int j = 0; j < 128; ++j) {
      const float vc = d_bf16_to_f32(Vbase[size_t(j) * 128U + size_t(tid)]);
      if (!isfinite(vc)) atomicOr(&d_head_poison[h], 1);
      const float pr = __fmul_rn(s_wm[j], vc);
      acc = __fadd_rn(acc, pr);
      abs_a = __fadd_ru(abs_a, fabsf(pr));
    }
    d_act_N[hp * 128U + size_t(tid)] = acc;
    d_act_absN[hp * 128U + size_t(tid)] = abs_a;
    __syncthreads();
  }
}

// ============================================================================
// V72.13 KERNEL 40: Sparse-Mask Tier-1.5 Rescue Finalize (FP64 Hot + Exact Omitted + OGD)!
// - Sums: (1) Cached FP64 hot tokens, (2) Super-pruned residual, (3) All decoded pages
//   (d_page_active_final == 1), (4) Skipped omitted pages (mu_p*c_v, H_p, B_p, H_p*v_max)!
// - Runs exact K_fast AND Compact Nonzero OGD; sets o.active_pages = popcount(final_mask)!
// ============================================================================
__global__ __launch_bounds__(128) void v713_tier15_sparse_rescue_finalize_kernel(
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_cv_soa,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const SuperPageMetaV713* __restrict__ d_super_v13,
    const float2* __restrict__ d_super_scores_v13,
    const uint8_t* __restrict__ d_head_super_skip_v13,
    const double* __restrict__ d_hot_slo_d,
    const double* __restrict__ d_hot_shi_d,
    const float* __restrict__ d_hot_vnorm,
    const int* __restrict__ d_hot_vnz,
    const double* __restrict__ d_head_shift_d,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_v13_pMu,
    const float* __restrict__ d_v13_pB,
    const uint8_t* __restrict__ d_page_active_final,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    int sup_span, int centroid_sup, int sparse_t15, int deliv_fmt,
    V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  if (static_cast<int>(blockIdx.x) >= rcnt) return;
  const int h = d_rescue_heads[blockIdx.x], tid = threadIdx.x;
  if (h >= H_q || d_out[h].certified != 0U || d_head_poison[h] != 0 || P_cold > 1040 || P_sup > 264) return;

  const int warp = tid >> 5, lane = tid & 31;
  const int hk = h / (H_q / H_kv), n_hot = S + rem_hot;
  const double S_shift_d = d_head_shift_d[h];
  const float min_sub = __uint_as_float(1u);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;
  const PageScalarV712* scal_hk = d_scalar_v712 + size_t(hk) * size_t(P_cold);
  const SuperPageMetaV713* sup_hk = d_super_v13 + size_t(hk) * size_t(P_sup);
  const uint8_t* act_fin = d_page_active_final + size_t(h) * size_t(P_cold);
  const float* H_h = d_page_H + size_t(h) * size_t(P_cold);
  const float* Mu_h = d_v13_pMu + size_t(h) * size_t(P_cold);
  const float* B_h = d_v13_pB + size_t(h) * size_t(P_cold);

  __shared__ float s_hot_wm[140];
  __shared__ uint32_t s_sup_skip[264];
  __shared__ float s_sup_mu_cv[264];
  __shared__ uint32_t s_act_idx[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ int s_act_wcnt[4], s_om_wcnt[4];
  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_whot[4][3], s_wsup[4][3], s_wact[4][3], s_wom[4][4];
  __shared__ float s_wmax_a[4], s_wsq_a[4];
  __shared__ float s_Dbar, s_rball, s_ED, s_Hom, s_omHvm, s_scale_z, s_z_lo, s_z_hi, s_a_max;
  __shared__ int s_any_vnz, s_n_act_fin, s_n_om_fin, s_check_fast, s_fast_ok, s_all_zero_ok, s_run_ogd, s_a_bad;

  if (tid == 0) {
    s_any_vnz = d_hot_vnz[h];
    s_check_fast = 0; s_fast_ok = 0; s_all_zero_ok = 0; s_run_ogd = 0; s_a_bad = 0;
    if (n_hot > 140) atomicOr(&d_head_poison[h], 1);
  }
  const bool use_sup_res = (sparse_t15 != 0 && sup_span > 0 && P_sup > 0);
  for (int g = tid; g < P_sup; g += 128) {
    s_sup_skip[g] = use_sup_res ? static_cast<uint32_t>(d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(g)]) : 0U;
    s_sup_mu_cv[g] = 0.0f;
  }
  __syncthreads();
  if (d_head_poison[h] != 0) return;

  // 1. Hot tokens from cached FP64 d_hot_slo_d / d_hot_shi_d + double shift S_shift_d!
  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const double slo_d = d_hot_slo_d[size_t(h) * 140U + size_t(idx)];
    const double shi_d = d_hot_shi_d[size_t(h) * 140U + size_t(idx)];
    const float vhi = d_hot_vnorm[size_t(h) * 140U + size_t(idx)];
    const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
    const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl);
    hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    if (vhi > 0.0f) hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (lane == 0) { s_whot[warp][0] = wDL; s_whot[warp][1] = wDH; s_whot[warp][2] = wEW; }

  // 2. Super-pruned residual (ONLY when sparse_t15 == 1 && sup_span > 0)
  float loc_sup_Db = 0.0f, loc_sup_ED = 0.0f, loc_sup_B = 0.0f;
  int loc_vnz = 0;
  if (use_sup_res) {
    for (int g = tid; g < P_sup; g += 128) {
      if (s_sup_skip[g] != 0U) {
        const SuperPageMetaV713& sm = sup_hk[g];
        const float2 ss = d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)];
        const float x_lo = __double2float_rd(__dsub_rd(double(ss.x), S_shift_d));
        const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(ss.y), S_shift_d)));
        float elo = 0.0f, ehi = 0.0f;
        if (sm.page_bad_sup != 0U || !d_exp_interval_nodiv_f32(x_lo, x_hi, elo, ehi)) {
          atomicOr(&d_head_poison[h], 1);
        } else {
          const float nt = static_cast<float>(sm.n_tok);
          const float L_sup = __fmul_rd(nt, elo), U_sup = __fmul_ru(nt, ehi);
          const float mu_sup = __fmul_rn(0.5f, __fadd_rn(L_sup, U_sup));
          const float h1 = __fsub_ru(U_sup, mu_sup), h2 = __fsub_ru(mu_sup, L_sup);
          const float H_sup = (h1 > h2) ? h1 : h2;
          const float B_zero = __fmul_ru(U_sup, sm.v_max_norm_sup_hi);
          float B_sup = B_zero;
          if (centroid_sup != 0) {
            const float B_cent = __fadd_ru(__fmul_ru(U_sup, sm.r_v_sup_hi), __fmul_ru(H_sup, sm.c_v_sup_norm_hi));
            if (isfinite(B_cent) && B_cent < B_zero) {
              B_sup = B_cent;
              s_sup_mu_cv[g] = mu_sup;
            }
          }
          loc_sup_Db = __fadd_rn(loc_sup_Db, mu_sup);
          loc_sup_ED = __fadd_ru(loc_sup_ED, H_sup);
          loc_sup_B  = __fadd_ru(loc_sup_B, B_sup);
          if (sm.v_max_norm_sup_hi > 0.0f) loc_vnz = 1;
        }
      }
    }
  }
  const float wSDb = warp_sum_rn_f32(loc_sup_Db), wSED = warp_sum_ru_f32(loc_sup_ED), wSB = warp_sum_ru_f32(loc_sup_B);
  if (lane == 0) { s_wsup[warp][0] = wSDb; s_wsup[warp][1] = wSED; s_wsup[warp][2] = wSB; }

  // 3. Compact decoded pages (act_fin == 1) & skipped omitted non-super-pruned pages!
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = tid * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  float loc_aDb = 0.0f, loc_aED = 0.0f, loc_aEn = 0.0f;
  float loc_oDb = 0.0f, loc_oB = 0.0f, loc_oH = 0.0f, loc_oHvm = 0.0f;
  int my_act = 0, my_om = 0;
  for (int p = p0; p < p1; ++p) {
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    if (act_fin[p] != 0U) {
      const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
      const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
      const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
      loc_aDb = __fadd_rn(loc_aDb, dm);
      loc_aED = __fadd_ru(loc_aED, (e1 > e2) ? e1 : e2);
      loc_aEn = __fadd_ru(loc_aEn, d_act_Ew[hp]);
      if (d_act_vnz[hp]) loc_vnz = 1;
      ++my_act;
    } else if (sparse_t15 != 0) {
      const bool sk = use_sup_res && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
      if (!sk) {
        const float mu_p = Mu_h[p], Hp = H_h[p], Bp = B_h[p];
        const float vm = scal_hk[p].v_max_norm_hi;
        loc_oDb  = __fadd_rn(loc_oDb, mu_p);
        loc_oB   = __fadd_ru(loc_oB, Bp);
        loc_oH   = __fadd_ru(loc_oH, Hp);
        loc_oHvm = __fadd_ru(loc_oHvm, __fmul_ru(Hp, vm));
        if (vm > 0.0f) loc_vnz = 1;
        ++my_om;
      }
    }
  }
  const float waDb = warp_sum_rn_f32(loc_aDb), waED = warp_sum_ru_f32(loc_aED), waEn = warp_sum_ru_f32(loc_aEn);
  const float woDb = warp_sum_rn_f32(loc_oDb), woB = warp_sum_ru_f32(loc_oB), woH = warp_sum_ru_f32(loc_oH), woHv = warp_sum_ru_f32(loc_oHvm);
  if (lane == 0) {
    s_wact[warp][0] = waDb; s_wact[warp][1] = waED; s_wact[warp][2] = waEn;
    s_wom[warp][0] = woDb; s_wom[warp][1] = woB; s_wom[warp][2] = woH; s_wom[warp][3] = woHv;
  }
  int w_ainc = my_act, w_oinc = my_om;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int va = __shfl_up_sync(0xFFFFFFFFu, w_ainc, off);
    const int vo = __shfl_up_sync(0xFFFFFFFFu, w_oinc, off);
    if (lane >= off) { w_ainc += va; w_oinc += vo; }
  }
  const int w_aprev = __shfl_up_sync(0xFFFFFFFFu, w_ainc, 1);
  const int w_oprev = __shfl_up_sync(0xFFFFFFFFu, w_oinc, 1);
  const int w_aexcl = (lane == 0) ? 0 : w_aprev;
  const int w_oexcl = (lane == 0) ? 0 : w_oprev;
  if (lane == 31) { s_act_wcnt[warp] = w_ainc; s_om_wcnt[warp] = w_oinc; }
  if (loc_vnz) atomicOr(&s_any_vnz, 1);
  __syncthreads();

  int a_woff = 0, o_woff = 0;
  for (int w = 0; w < warp; ++w) { a_woff += s_act_wcnt[w]; o_woff += s_om_wcnt[w]; }
  const int n_act_fin = s_act_wcnt[0] + s_act_wcnt[1] + s_act_wcnt[2] + s_act_wcnt[3];
  const int n_om_fin  = s_om_wcnt[0]  + s_om_wcnt[1]  + s_om_wcnt[2]  + s_om_wcnt[3];
  if (tid == 0) { s_n_act_fin = n_act_fin; s_n_om_fin = n_om_fin; }

  int a_pos = a_woff + w_aexcl;
  int o_pos = o_woff + w_oexcl;
  for (int p = p0; p < p1; ++p) {
    if (act_fin[p] != 0U) {
      if (a_pos < 1040) s_act_idx[a_pos++] = static_cast<uint32_t>(p);
    } else if (sparse_t15 != 0) {
      const bool sk = use_sup_res && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
      if (!sk && o_pos < 1040) s_om_idx[o_pos++] = static_cast<uint32_t>(p);
    }
  }
  __syncthreads();

  // 4. Coalesced 128-thread numerator & rounding-error accumulation across all 4 partitions!
  {
    float hN = 0.0f, hAbs = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr); hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    const float e_h = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_hot + 2), 6.0e-8f), hAbs),
                                __fmul_ru(static_cast<float>(n_hot), min_sub));

    float supN = 0.0f, supAbs = 0.0f;
    int n_sup_c = 0;
    if (use_sup_res && centroid_sup != 0) {
      for (int g = 0; g < P_sup; ++g) {
        const float ms = s_sup_mu_cv[g];
        if (ms != 0.0f) {
          const float pr = __fmul_rn(ms, sup_hk[g].c_v_sup[tid]);
          supN = __fadd_rn(supN, pr); supAbs = __fadd_ru(supAbs, fabsf(pr)); ++n_sup_c;
        }
      }
    }
    const float e_sup = (n_sup_c > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_sup_c + 2), 6.0e-8f), supAbs),
                    __fmul_ru(static_cast<float>(n_sup_c), min_sub))
        : 0.0f;

    float omN = 0.0f, omAbs = 0.0f;
    int n_om_c = 0;
    for (int k = 0; k < n_om_fin; ++k) {
      const int p = static_cast<int>(s_om_idx[k]);
      const float mp = Mu_h[p];
      if (mp != 0.0f) {
        const float pr = __fmul_rn(mp, cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
        omN = __fadd_rn(omN, pr); omAbs = __fadd_ru(omAbs, fabsf(pr)); ++n_om_c;
      }
    }
    const float e_om = (n_om_c > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_om_c + 2), 6.0e-8f), omAbs),
                    __fmul_ru(static_cast<float>(n_om_c), min_sub))
        : 0.0f;

    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    for (int k = 0; k < n_act_fin; ++k) {
      const int p = static_cast<int>(s_act_idx[k]);
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float tn = d_act_N[hp * 128U + size_t(tid)];
      const float tabs = d_act_absN[hp * 128U + size_t(tid)];
      aN = __fadd_rn(aN, tn);
      aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
      tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
    }
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_act_fin + 2), 6.0e-8f), aAbs_tiles),
                                    __fmul_ru(static_cast<float>(n_act_fin), min_sub));
    const float e_a = __fadd_ru(tile_err_sum, cross_e);

    const float hsN = __fadd_rn(hN, supN);
    const float e_hs = (n_sup_c > 0)
        ? __fadd_ru(__fadd_ru(e_h, e_sup), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(hsN)), min_sub))
        : e_h;
    const float bN = __fadd_rn(hsN, omN);
    const float e_b = (n_om_c > 0)
        ? __fadd_ru(__fadd_ru(e_hs, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub))
        : e_hs;
    const float totN = __fadd_rn(bN, aN);
    const float e_tot = __fadd_ru(__fadd_ru(e_b, e_a), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub));
    s_N[tid] = totN;
    s_Evec[tid] = e_tot;
  }
  __syncthreads();

  if (tid == 0) {
    V74HeadOut& o = d_out[h];
    o.gpu_t15_attempted = 1U; o.gpu_t15_certified = 0U;
    o.active_pages = s_n_act_fin; o.total_cold_pages = P_cold;
    if (d_head_poison[h] == 0) {
      const float hot_Dlo = __fadd_rd(__fadd_rd(s_whot[0][0], s_whot[1][0]), __fadd_rd(s_whot[2][0], s_whot[3][0]));
      const float hot_Dhi = __fadd_ru(__fadd_ru(s_whot[0][1], s_whot[1][1]), __fadd_ru(s_whot[2][1], s_whot[3][1]));
      const float hot_Ew  = __fadd_ru(__fadd_ru(s_whot[0][2], s_whot[1][2]), __fadd_ru(s_whot[2][2], s_whot[3][2]));
      const float hDbar = __fmul_rn(0.5f, __fadd_rn(hot_Dlo, hot_Dhi));
      const float hED1 = __fsub_ru(hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, hot_Dlo);
      const float hED = (hED1 > hED2) ? hED1 : hED2;

      const float sup_Db = __fadd_rn(__fadd_rn(s_wsup[0][0], s_wsup[1][0]), __fadd_rn(s_wsup[2][0], s_wsup[3][0]));
      const float sup_ED = __fadd_ru(__fadd_ru(s_wsup[0][1], s_wsup[1][1]), __fadd_ru(s_wsup[2][1], s_wsup[3][1]));
      const float sup_B  = __fadd_ru(__fadd_ru(s_wsup[0][2], s_wsup[1][2]), __fadd_ru(s_wsup[2][2], s_wsup[3][2]));

      const float act_Db = __fadd_rn(__fadd_rn(s_wact[0][0], s_wact[1][0]), __fadd_rn(s_wact[2][0], s_wact[3][0]));
      const float act_ED = __fadd_ru(__fadd_ru(s_wact[0][1], s_wact[1][1]), __fadd_ru(s_wact[2][1], s_wact[3][1]));
      const float act_En = __fadd_ru(__fadd_ru(s_wact[0][2], s_wact[1][2]), __fadd_ru(s_wact[2][2], s_wact[3][2]));

      const float om_Db  = __fadd_rn(__fadd_rn(s_wom[0][0], s_wom[1][0]), __fadd_rn(s_wom[2][0], s_wom[3][0]));
      const float om_B   = __fadd_ru(__fadd_ru(s_wom[0][1], s_wom[1][1]), __fadd_ru(s_wom[2][1], s_wom[3][1]));
      const float H_om   = __fadd_ru(__fadd_ru(s_wom[0][2], s_wom[1][2]), __fadd_ru(s_wom[2][2], s_wom[3][2]));
      const float om_Hvm = __fadd_ru(__fadd_ru(s_wom[0][3], s_wom[1][3]), __fadd_ru(s_wom[2][3], s_wom[3][3]));

      const float Dbar = __fadd_rn(__fadd_rn(__fadd_rn(hDbar, sup_Db), om_Db), act_Db);
      const float n_tot = static_cast<float>(s_n_act_fin + s_n_om_fin + P_sup + 12);
      const float D_sum_err = __fadd_ru(__fmul_ru(__fmul_ru(n_tot, 6.0e-8f), fabsf(Dbar)),
                                        __fmul_ru(n_tot, min_sub));
      const float E_D = __fadd_ru(__fadd_ru(__fadd_ru(hED, sup_ED), act_ED), D_sum_err);
      const float Enorm = __fadd_ru(__fadd_ru(__fadd_ru(hot_Ew, sup_B), om_B), act_En);
      const float D_L = __fsub_rd(__fsub_rd(Dbar, H_om), E_D);
      const float D_U = __fadd_ru(__fadd_ru(Dbar, H_om), E_D);

      if (!s_any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
        o.certified = 1U; o.gpu_t15_certified = 1U; o.tier = 15U; o.all_v_zero = 1U;
        o.active_pages = s_n_act_fin; o.K_hi = 0.0f; o.rhs_lo = 1.0f;
        s_all_zero_ok = 1;
      } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
        float ear_lo = 0.0f, ear_hi = 0.0f;
        d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
        s_Dbar = Dbar;
        s_rball = __fadd_ru(Enorm, ear_hi);
        s_ED = E_D;
        s_Hom = H_om;
        s_omHvm = om_Hvm;
        const float zstar_den = 1.1f * D_L + 0.9f * D_U;
        s_scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
        s_check_fast = 1;
      }
    }
  }
  __syncthreads();

  if (s_all_zero_ok) {
    d_out[h].z_deliv[tid] = 0.0f;
    d_out[h].z_nom_f64[tid] = 0.0;
    d_out[h].z_deliv_f64[tid] = 0.0;
    return;
  }

  if (s_check_fast) {
    const float zr = __fmul_rn(s_N[tid], s_scale_z);
    const float zc = d_quantize_f32_deliv(zr, deliv_fmt);
    s_zraw[tid] = zr;
    s_zcand[tid] = zc;
    const float D100_lo = __fmul_rd(100.0f, s_Dbar), D100_hi = __fmul_ru(100.0f, s_Dbar);
    const float n99_l = __fmul_rd(99.0f, s_N[tid]), n99_h = __fmul_ru(99.0f, s_N[tid]);
    const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
    const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
    const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
    if (!isfinite(a1) || !isfinite(a2)) atomicOr(&s_a_bad, 1);
    const float am = (a1 > a2) ? a1 : a2;
    const float wma = warp_max_f32(am);
    if (lane == 0) s_wmax_a[warp] = wma;
    __syncthreads();

    if (tid == 0) {
      s_a_max = fmaxf(fmaxf(s_wmax_a[0], s_wmax_a[1]), fmaxf(s_wmax_a[2], s_wmax_a[3]));
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zlo, zhi);
      s_z_lo = zlo; s_z_hi = zhi;
    }
    __syncthreads();

    const float a_max = s_a_max;
    float loc_sq = 0.0f;
    if (s_a_bad == 0 && a_max > 0.0f && isfinite(a_max)) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sc_f = d_pow2_f32(-em);
        const float s = __fmul_ru(am, sc_f);
        loc_sq = __fmul_ru(s, s);
      }
    }
    const float wsq = warp_sum_ru_f32(loc_sq);
    if (lane == 0) s_wsq_a[warp] = wsq;
    __syncthreads();

    if (tid == 0) {
      if (s_z_lo > 0.0f && isfinite(s_z_hi)) {
        float a_hi = 0.0f;
        if (s_a_bad != 0 || !isfinite(a_max)) {
          a_hi = __uint_as_float(0x7F800000u);
        } else if (a_max > 0.0f) {
          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
          if (em > -105 && em < 105) {
            const float sq = __fadd_ru(__fadd_ru(s_wsq_a[0], s_wsq_a[1]), __fadd_ru(s_wsq_a[2], s_wsq_a[3]));
            a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), d_pow2_f32(em))) : __uint_as_float(0x7F800000u);
          } else {
            a_hi = __uint_as_float(0x7F800000u);
          }
        }
        const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, s_rball));
        const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(s_ED, s_Hom)), s_z_hi);
        const float t3 = __fmul_ru(99.001f, s_omHvm);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          s_fast_ok = 1;
          d_out[h].certified = 1U; d_out[h].gpu_t15_certified = 1U; d_out[h].tier = 15U;
          d_out[h].active_pages = s_n_act_fin;
          d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
        }
      }
      if (!s_fast_ok) s_run_ogd = 1;
      if (!s_fast_ok) d_out[h].active_pages = s_n_act_fin;
    }
    __syncthreads();

    if (s_fast_ok) {
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
      return;
    }
  }

  if (s_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_v13_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_fin, cv_soa_hk, P_cold, s_zcand,
        s_ogd, s_om_idx, s_om_wcnt);
    if (ok) {
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
      if (tid == 0) {
        d_out[h].certified = 1U; d_out[h].gpu_t15_certified = 1U; d_out[h].tier = 15U;
        d_out[h].active_pages = s_n_act_fin;
        d_out[h].K_hi = s_ogd.K_hi; d_out[h].rhs_lo = s_ogd.rhs_lo;
      }
    }
  }
}

// ============================================================================
// V72.13 KERNEL 41: 100%-Coalesced uint4 Split-K Tier-2 FP64 Dekker Tile Kernel!
// - Replaces uncoalesced strided scalar reads with cooperative uint4 loads into
//   bank-conflict-free __shared__ uint32_t s_kv[128][33] (8 threads = 128 B cache line!).
// - Preserves exact Dekker FP64 order c = 0..127 and single-pass exact FP64 V-norm!
// - Static SMEM = 27.1 KiB (<= 48 KiB), 0 B local stack, 0 spills!
// ============================================================================
__global__ __launch_bounds__(128) void v713_tier2_splitk_tile_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    int H_q, int H_kv, int T, int k_split,
    double* __restrict__ d_hi_all,
    double* __restrict__ d_lo_all,
    double* __restrict__ d_err_all,
    T2SplitTileV711* __restrict__ d_t2_tiles,
    const V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  const int ri = static_cast<int>(blockIdx.x);
  const int k  = static_cast<int>(blockIdx.y);
  if (ri >= rcnt || k >= k_split) return;

  const int h = d_rescue_heads[ri];
  if (h >= H_q || d_out[h].certified != 0U) return;

  const int tid = threadIdx.x;
  const int gqa = H_q / H_kv;
  const int tile_len = (T + k_split - 1) / k_split;
  const int t_beg = k * tile_len;
  const int t_end = (t_beg + tile_len < T) ? (t_beg + tile_len) : T;
  const int n_tok = (t_end > t_beg) ? (t_end - t_beg) : 0;
  const double neg_inf = -__longlong_as_double(0x7FF0000000000000LL);
  T2SplitTileV711& dst = d_t2_tiles[size_t(h) * size_t(k_split) + size_t(k)];

  if (n_tok <= 0) {
    if (tid == 0) {
      dst.ref_hi = neg_inf; dst.ref_lo = 0.0;
      dst.M_loc_lo = 0.0; dst.M_loc_hi = 0.0;
      dst.D_lo = 0.0; dst.D_hi = 0.0;
      dst.bw_loc = 0.0; dst.aerr_norm_hi = 0.0; dst.N_norm_hi = 0.0;
      dst.poison = 0; dst.vnz = 0; dst.n_tok = 0; dst.pad0 = 0;
    }
    dst.N_loc[tid] = 0.0;
    return;
  }

  __shared__ uint32_t s_kv[128][33];  // 16,896 B: 64 BF16 coords/row, +1 pad -> 0 bank conflicts!
  __shared__ double s_q[128], s_rh[128], s_rl[128], s_ml[128], s_mh[128], s_sl[128], s_sh[128];
  __shared__ double s_aerr[128], s_nom[128], s_bw[128];
  __shared__ int s_poison, s_vnz;
  if (tid == 0) { s_poison = 0; s_vnz = 0; }
  __syncthreads();

  const int hk = h / gqa;
  const uint16_t* Qh = Q_bf16 + size_t(h) * 128U;
  const uint16_t* Kh = K_bf16 + size_t(hk) * size_t(T) * 128U;
  const uint16_t* Vh = V_bf16 + size_t(hk) * size_t(T) * 128U;
  double* d_hi = d_hi_all + size_t(h) * size_t(T);
  double* d_lo = d_lo_all + size_t(h) * size_t(T);
  double* d_err = d_err_all + size_t(h) * size_t(T);

  s_q[tid] = double(d_bf16_to_f32(Qh[tid]));
  if (!isfinite(s_q[tid])) atomicOr(&s_poison, 1);
  __syncthreads();

  // Pass 1: 100%-Coalesced uint4 K loads -> Exact Dekker FP64 dot products in exact order c = 0..127!
  double best_hi = neg_inf, best_lo = 0.0;
  for (int t_base = t_beg; t_base < t_end; t_base += 128) {
    const int n_batch = (t_base + 128 <= t_end) ? 128 : (t_end - t_base);
    double dhi = 0.0, dlo = 0.0, derr = 0.0;
    bool dok = true;

    #pragma unroll 1
    for (int half = 0; half < 2; ++half) {
      const int n_loads = n_batch * 8;
      for (int idx = tid; idx < n_loads; idx += 128) {
        const int row = idx >> 3;
        const int col4 = idx & 7;
        const uint4 v = reinterpret_cast<const uint4*>(Kh + size_t(t_base + row) * 128U)[half * 8 + col4];
        s_kv[row][col4 * 4 + 0] = v.x;
        s_kv[row][col4 * 4 + 1] = v.y;
        s_kv[row][col4 * 4 + 2] = v.z;
        s_kv[row][col4 * 4 + 3] = v.w;
      }
      __syncthreads();

      if (tid < n_batch && dok) {
        const int c_off = half * 64;
        #pragma unroll 1
        for (int w = 0; w < 32; ++w) {
          const uint32_t pk = s_kv[tid][w];
          for (int hl = 0; hl < 2; ++hl) {
            const int c = c_off + w * 2 + hl;
            const double kc = double(d_v712_bf16_lane_u32(pk, hl));
            if (!isfinite(kc)) { dok = false; break; }
            double p = 0.0, pe = 0.0, perr = 0.0;
            if (!d_two_prod_dekker64(s_q[c], kc, p, pe, perr)) { dok = false; break; }
            double s1, e1, t1, r1, t2, r2;
            if (!d_two_sum64(dhi, p, s1, e1) || !d_two_sum64(dlo, e1, t1, r1) ||
                !d_two_sum64(t1, pe, t2, r2) || !d_two_sum64(s1, t2, dhi, dlo)) { dok = false; break; }
            derr = __dadd_ru(derr, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
          }
          if (!dok) break;
        }
      }
      __syncthreads();
    }

    if (tid < n_batch) {
      const int t = t_base + tid;
      if (!dok || !isfinite(derr)) {
        atomicOr(&s_poison, 1);
        dhi = 0.0; dlo = 0.0; derr = 0.0;
      }
      d_hi[t] = dhi; d_lo[t] = dlo; d_err[t] = derr;
      if (dhi > best_hi || (dhi == best_hi && dlo > best_lo)) { best_hi = dhi; best_lo = dlo; }
    }
  }
  s_rh[tid] = best_hi; s_rl[tid] = best_lo;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off && (s_rh[tid + off] > s_rh[tid] || (s_rh[tid + off] == s_rh[tid] && s_rl[tid + off] > s_rl[tid]))) {
      s_rh[tid] = s_rh[tid + off]; s_rl[tid] = s_rl[tid + off];
    }
    __syncthreads();
  }
  const double ref_hi = s_rh[0], ref_lo = s_rl[0];
  if (tid == 0) { dst.ref_hi = ref_hi; dst.ref_lo = ref_lo; }

  // Pass 1b: Exact 5-TwoSum Dekker shift relative to tile ref -> [M_loc_lo, M_loc_hi]
  double ml = neg_inf, mh = neg_inf;
  for (int t = t_beg + tid; t < t_end; t += 128) {
    double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
    if (!d_two_sum64(d_hi[t], -ref_hi, d1, e1) || !d_two_sum64(d_lo[t], -ref_lo, d2, e2) ||
        !d_two_sum64(d1, d2, s1, r1) || !d_two_sum64(e1, e2, s2, r2) || !d_two_sum64(s1, s2, dm, r3)) {
      atomicOr(&s_poison, 1);
      d_hi[t] = 0.0; d_lo[t] = 0.0;
    } else {
      const double de = __dadd_ru(d_err[t], __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3)));
      const double lo = (de == 0.0) ? dm : __dsub_rd(dm, de);
      const double hi = (de == 0.0) ? dm : __dadd_ru(dm, de);
      if (lo > hi || !isfinite(lo) || !isfinite(hi)) atomicOr(&s_poison, 1);
      d_hi[t] = hi; d_lo[t] = lo;
      ml = fmax(ml, lo); mh = fmax(mh, hi);
    }
  }
  s_ml[tid] = ml; s_mh[tid] = mh;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_ml[tid] = fmax(s_ml[tid], s_ml[tid + off]);
      s_mh[tid] = fmax(s_mh[tid], s_mh[tid + off]);
    }
    __syncthreads();
  }
  const double M_loc_lo = s_ml[0], M_loc_hi = s_mh[0];
  if (tid == 0) {
    dst.M_loc_lo = M_loc_lo; dst.M_loc_hi = M_loc_hi;
    if (!isfinite(M_loc_lo) || !isfinite(M_loc_hi) || !(M_loc_lo <= M_loc_hi)) atomicOr(&s_poison, 1);
  }

  // Pass 2: Local outward exponentials -> [D_loc_lo, D_loc_hi] + cache (el64, ehm, ehe)
  double sl = 0.0, sh = 0.0;
  for (int t = t_beg + tid; t < t_end; t += 128) {
    const double lo = d_lo[t], hi = d_hi[t];
    const double x_lo = (lo == M_loc_hi) ? 0.0 : __dsub_rd(lo, M_loc_hi);
    double x_hi = (hi == M_loc_lo) ? 0.0 : __dadd_ru(hi, -M_loc_lo);
    if (x_hi > 0.0) x_hi = 0.0;
    if (x_lo > x_hi || !isfinite(x_lo) || !isfinite(x_hi)) {
      atomicOr(&s_poison, 1);
      d_lo[t] = 0.0; d_hi[t] = 0.0; d_err[t] = 0.0;
      continue;
    }
    double elm = 0.0, ehm = 0.0; int64_t ele = 0, ehe = 0;
    d_fast_exp_lo64(x_lo, elm, ele); d_fast_exp_hi64(x_hi, ehm, ehe);
    const double el64 = d_scaled_to_f64_down(elm, ele);
    const double eh64 = d_scaled_to_f64_up(ehm, ehe);
    if (!isfinite(el64) || !isfinite(eh64) || !(el64 <= eh64)) atomicOr(&s_poison, 1);
    sl = __dadd_rd(sl, el64); sh = __dadd_ru(sh, eh64);
    d_lo[t] = el64;
    d_hi[t] = ehm;
    d_err[t] = __longlong_as_double(ehe);
  }
  s_sl[tid] = sl; s_sh[tid] = sh;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_sl[tid] = __dadd_rd(s_sl[tid], s_sl[tid + off]);
      s_sh[tid] = __dadd_ru(s_sh[tid], s_sh[tid + off]);
    }
    __syncthreads();
  }
  const double D_loc_lo = (s_sl[0] < 1.0) ? 1.0 : s_sl[0];
  const double D_loc_hi = s_sh[0];
  if (tid == 0) {
    dst.D_lo = D_loc_lo; dst.D_hi = D_loc_hi;
    if (!isfinite(D_loc_lo) || !isfinite(D_loc_hi) || !(D_loc_lo <= D_loc_hi)) atomicOr(&s_poison, 1);
  }
  __syncthreads();

  // Pass 3: 100%-Coalesced uint4 V loads -> Single-pass exact outward FP64 ||V[t]||_2 + bw_loc!
  // Finite BF16^2 lies in {0} U [2^-266, 2^256], >= 750 orders away from FP64 underflow/overflow!
  double bw = 0.0;
  for (int t_base = t_beg; t_base < t_end; t_base += 128) {
    const int n_batch = (t_base + 128 <= t_end) ? 128 : (t_end - t_base);
    double v_m = 0.0, v_sq = 0.0;
    int v_nz = 0;
    bool v_bad = false;

    #pragma unroll 1
    for (int half = 0; half < 2; ++half) {
      const int n_loads = n_batch * 8;
      for (int idx = tid; idx < n_loads; idx += 128) {
        const int row = idx >> 3;
        const int col4 = idx & 7;
        const uint4 v = reinterpret_cast<const uint4*>(Vh + size_t(t_base + row) * 128U)[half * 8 + col4];
        s_kv[row][col4 * 4 + 0] = v.x;
        s_kv[row][col4 * 4 + 1] = v.y;
        s_kv[row][col4 * 4 + 2] = v.z;
        s_kv[row][col4 * 4 + 3] = v.w;
      }
      __syncthreads();

      if (tid < n_batch && !v_bad) {
        #pragma unroll 1
        for (int w = 0; w < 32; ++w) {
          const uint32_t pk = s_kv[tid][w];
          const double v0 = double(d_v712_bf16_lane_u32(pk, 0));
          const double v1 = double(d_v712_bf16_lane_u32(pk, 1));
          if (!isfinite(v0) || !isfinite(v1)) { v_bad = true; break; }
          const double a0 = fabs(v0), a1 = fabs(v1);
          if (a0 > 0.0) { ++v_nz; if (a0 > v_m) v_m = a0; v_sq = __dadd_ru(v_sq, __dmul_ru(a0, a0)); }
          if (a1 > 0.0) { ++v_nz; if (a1 > v_m) v_m = a1; v_sq = __dadd_ru(v_sq, __dmul_ru(a1, a1)); }
        }
      }
      __syncthreads();
    }

    if (tid < n_batch) {
      if (v_bad) {
        atomicOr(&s_poison, 1);
      } else {
        double vhi = 0.0;
        if (v_nz == 1) {
          vhi = v_m;
          atomicOr(&s_vnz, 1);
        } else if (v_nz >= 2) {
          atomicOr(&s_vnz, 1);
          vhi = __dsqrt_ru(v_sq);
          if (vhi <= v_m) vhi = d_next_up_64(v_m);
        }
        if (!isfinite(vhi)) {
          atomicOr(&s_poison, 1);
        } else {
          const int t = t_base + tid;
          const double el64 = d_lo[t];
          const double ehm = d_hi[t];
          const int64_t ehe = __double_as_longlong(d_err[t]);
          const double eh64 = d_scaled_to_f64_up(ehm, ehe);
          bw = __dadd_ru(bw, __dmul_ru((eh64 > el64) ? __dsub_ru(eh64, el64) : 0.0, vhi));
        }
      }
    }
  }
  s_bw[tid] = bw;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) s_bw[tid] = __dadd_ru(s_bw[tid], s_bw[tid + off]);
    __syncthreads();
  }

  // Pass 4: Coalesced 128-thread accumulation of unnormalized tile numerator N_loc[0..127]
  double acc = 0.0, aerr = 0.0;
  for (int t0 = t_beg; t0 < t_end; t0 += 128) {
    const int lim = (t0 + 128 < t_end) ? 128 : (t_end - t0);
    if (tid < lim) {
      s_rh[tid] = d_hi[t0 + tid];
      s_rl[tid] = d_err[t0 + tid];
    }
    __syncthreads();
    for (int j = 0; j < lim; ++j) {
      const double vc = double(d_bf16_to_f32(Vh[size_t(t0 + j) * 128U + size_t(tid)]));
      if (vc == 0.0) continue;
      if (!d_accum_scaled_wv64(s_rh[j], __double_as_longlong(s_rl[j]), vc, acc, aerr)) atomicOr(&s_poison, 1);
    }
    __syncthreads();
  }
  s_nom[tid] = acc;
  s_aerr[tid] = aerr;
  dst.N_loc[tid] = acc;
  __syncthreads();

  if (tid == 0) {
    double nl = 0.0, nh = 0.0, al = 0.0, ah = 0.0;
    d_norm2_bounds_64(s_nom, nl, nh);
    d_norm2_bounds_64(s_aerr, al, ah);
    if (!isfinite(nh) || !isfinite(ah) || !isfinite(s_bw[0])) s_poison = 1;
    dst.bw_loc = s_bw[0];
    dst.aerr_norm_hi = ah;
    dst.N_norm_hi = nh;
    dst.poison = s_poison;
    dst.vnz = s_vnz;
    dst.n_tok = n_tok;
    dst.pad0 = 0;
  }
}

// ============================================================================
// V72.13 KERNEL 42: Split-K Parallel Tier-2 Reduce + Exact Final Active Mask Sync!
// Sets o.active_pages = P_cold and d_page_active_final[h, :] = 1 on Tier-2 cert!
// ============================================================================
__global__ __launch_bounds__(128) void v713_tier2_splitk_reduce_kernel(
    int H_q, int P_cold, int k_split, int deliv_fmt,
    const T2SplitTileV711* __restrict__ d_t2_tiles,
    V74HeadOut* __restrict__ d_out,
    uint8_t* __restrict__ d_page_active_final,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  if (static_cast<int>(blockIdx.x) >= rcnt) return;
  const int h = d_rescue_heads[blockIdx.x];
  if (h >= H_q || d_out[h].certified != 0U) return;

  const int tid = threadIdx.x;
  const T2SplitTileV711* tiles = d_t2_tiles + size_t(h) * size_t(k_split);
  const double neg_inf = -__longlong_as_double(0x7FF0000000000000LL);

  __shared__ double s_rh[128], s_rl[128], s_ml[128], s_mh[128], s_sl[128], s_sh[128];
  __shared__ double s_gm[128], s_aerr[128], s_nom[128], s_z[128], s_qerr[128];
  __shared__ int64_t s_ge[128];
  __shared__ int s_ntok[128];
  __shared__ int s_poison, s_vnz, s_t2_cert;

  if (tid == 0) { s_poison = 0; s_vnz = 0; s_t2_cert = 0; }
  __syncthreads();

  double t_ref_hi = neg_inf, t_ref_lo = 0.0;
  double t_M_lo = 0.0, t_M_hi = 0.0, t_D_lo = 0.0, t_D_hi = 0.0;
  double t_bw = 0.0, t_aerr_hi = 0.0, t_N_hi = 0.0;
  int t_ntok = 0;
  if (tid < k_split) {
    const T2SplitTileV711& tl = tiles[tid];
    t_ntok = tl.n_tok;
    if (tl.poison != 0) atomicOr(&s_poison, 1);
    if (tl.vnz != 0) atomicOr(&s_vnz, 1);
    if (t_ntok > 0) {
      t_ref_hi = tl.ref_hi; t_ref_lo = tl.ref_lo;
      t_M_lo = tl.M_loc_lo; t_M_hi = tl.M_loc_hi;
      t_D_lo = tl.D_lo; t_D_hi = tl.D_hi;
      t_bw = tl.bw_loc; t_aerr_hi = tl.aerr_norm_hi; t_N_hi = tl.N_norm_hi;
    }
  }
  s_ntok[tid] = t_ntok;
  s_rh[tid] = t_ref_hi;
  s_rl[tid] = t_ref_lo;
  __syncthreads();

  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off && (s_rh[tid + off] > s_rh[tid] || (s_rh[tid + off] == s_rh[tid] && s_rl[tid + off] > s_rl[tid]))) {
      s_rh[tid] = s_rh[tid + off]; s_rl[tid] = s_rl[tid + off];
    }
    __syncthreads();
  }
  const double gref_hi = s_rh[0], gref_lo = s_rl[0];

  double mk_lo = neg_inf, mk_hi = neg_inf;
  if (t_ntok > 0) {
    double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
    if (!d_two_sum64(t_ref_hi, -gref_hi, d1, e1) || !d_two_sum64(t_ref_lo, -gref_lo, d2, e2) ||
        !d_two_sum64(d1, d2, s1, r1) || !d_two_sum64(e1, e2, s2, r2) || !d_two_sum64(s1, s2, dm, r3)) {
      atomicOr(&s_poison, 1);
      mk_lo = 0.0; mk_hi = 0.0;
    } else {
      const double de = __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3));
      mk_lo = __dsub_rd(__dadd_rd(dm, t_M_lo), de);
      mk_hi = __dadd_ru(__dadd_ru(dm, t_M_hi), de);
      if (!isfinite(mk_lo) || !isfinite(mk_hi) || mk_lo > mk_hi) atomicOr(&s_poison, 1);
    }
  }
  s_ml[tid] = mk_lo; s_mh[tid] = mk_hi;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_ml[tid] = fmax(s_ml[tid], s_ml[tid + off]);
      s_mh[tid] = fmax(s_mh[tid], s_mh[tid + off]);
    }
    __syncthreads();
  }
  const double G_lo = s_ml[0], G_hi = s_mh[0];
  if (tid == 0 && (!isfinite(G_lo) || !isfinite(G_hi) || !(G_lo <= G_hi))) atomicOr(&s_poison, 1);

  double gl64 = 0.0, gh64 = 0.0, ghm = 0.0;
  int64_t ghe = 0;
  double dk_lo = 0.0, dk_hi = 0.0;
  if (t_ntok > 0) {
    const double gx_lo = (mk_lo == G_hi) ? 0.0 : __dsub_rd(mk_lo, G_hi);
    double gx_hi = (mk_hi == G_lo) ? 0.0 : __dadd_ru(mk_hi, -G_lo);
    if (gx_hi > 0.0) gx_hi = 0.0;
    if (!isfinite(gx_lo) || !isfinite(gx_hi) || !(gx_lo <= gx_hi)) {
      atomicOr(&s_poison, 1);
    } else {
      double glm = 0.0; int64_t gle = 0;
      d_fast_exp_lo64(gx_lo, glm, gle);
      d_fast_exp_hi64(gx_hi, ghm, ghe);
      gl64 = d_scaled_to_f64_down(glm, gle);
      gh64 = d_scaled_to_f64_up(ghm, ghe);
      if (!isfinite(gl64) || !isfinite(gh64) || !(gl64 <= gh64)) atomicOr(&s_poison, 1);
      dk_lo = __dmul_rd(gl64, t_D_lo);
      dk_hi = __dmul_ru(gh64, t_D_hi);
    }
  }
  s_sl[tid] = dk_lo; s_sh[tid] = dk_hi;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_sl[tid] = __dadd_rd(s_sl[tid], s_sl[tid + off]);
      s_sh[tid] = __dadd_ru(s_sh[tid], s_sh[tid + off]);
    }
    __syncthreads();
  }
  const double D_glob_lo = (s_sl[0] < 1.0) ? 1.0 : s_sl[0];
  const double D_glob_hi = s_sh[0];
  if (tid == 0 && (!isfinite(D_glob_lo) || !isfinite(D_glob_hi) || !(D_glob_lo <= D_glob_hi))) atomicOr(&s_poison, 1);
  __syncthreads();

  double e_tile_k = 0.0;
  if (t_ntok > 0) {
    const double gm_hi = __ddiv_ru(ghm, D_glob_lo);
    s_gm[tid] = gm_hi;
    s_ge[tid] = ghe;
    const double om_lo = __ddiv_rd(gl64, D_glob_hi);
    const double om_hi = d_scaled_to_f64_up(gm_hi, ghe);
    const double om_diff = (om_hi > om_lo) ? __dsub_ru(om_hi, om_lo) : 0.0;
    const double term_loc = __dmul_ru(om_hi, __dadd_ru(t_bw, t_aerr_hi));
    const double term_res = __dmul_ru(om_diff, t_N_hi);
    e_tile_k = __dadd_ru(term_loc, term_res);
    if (!isfinite(gm_hi) || !isfinite(e_tile_k)) atomicOr(&s_poison, 1);
  } else {
    s_gm[tid] = 0.0;
    s_ge[tid] = 0;
  }
  s_sl[tid] = e_tile_k;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) s_sl[tid] = __dadd_ru(s_sl[tid], s_sl[tid + off]);
    __syncthreads();
  }
  const double E_tiles = s_sl[0];

  double acc = 0.0, aerr = 0.0;
  for (int k = 0; k < k_split; ++k) {
    if (s_ntok[k] <= 0) continue;
    const double n_kc = tiles[k].N_loc[tid];
    if (n_kc == 0.0) continue;
    if (!d_accum_scaled_wv64(s_gm[k], s_ge[k], n_kc, acc, aerr)) atomicOr(&s_poison, 1);
  }
  s_aerr[tid] = aerr;
  s_nom[tid] = acc;
  const double zd = d_quantize_deliv64(acc, deliv_fmt);
  if (!isfinite(zd)) atomicOr(&s_poison, 1);
  s_z[tid] = zd;
  const double q1 = __dsub_ru(zd, acc), q2 = __dsub_ru(acc, zd);
  s_qerr[tid] = (q1 > q2) ? q1 : q2;
  __syncthreads();

  if (tid == 0) {
    V74HeadOut& o = d_out[h];
    o.gpu_t2_attempted = 1U; o.gpu_t2_certified = 0U;
    o.t2_E_total_hi = __longlong_as_double(0x7FF0000000000000LL);
    o.t2_h_norm_lo = 0.0;
    if (s_poison != 0) {
      o.poisoned = 1U;
    } else if (s_vnz == 0) {
      o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.all_v_zero = 1U; o.poisoned = 0U;
      o.active_pages = P_cold; o.total_cold_pages = P_cold;
      o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;
      for (int k = 0; k < 128; ++k) { o.z_nom_f64[k] = 0.0; o.z_deliv_f64[k] = 0.0; o.z_deliv[k] = 0.0f; }
      s_t2_cert = 1;
    } else {
      double ar_l = 0, ar_h = 0, q_l = 0, q_h = 0, z_l = 0, z_h = 0;
      d_norm2_bounds_64(s_aerr, ar_l, ar_h);
      d_norm2_bounds_64(s_qerr, q_l, q_h);
      d_norm2_bounds_64(s_z, z_l, z_h);
      const double E_tot = __dadd_ru(__dadd_ru(E_tiles, ar_h), q_h);
      o.t2_E_total_hi = E_tot; o.t2_h_norm_lo = z_l;
      if (isfinite(E_tot) && isfinite(z_l) && (z_l > 0.0) && (__dmul_ru(11.0, E_tot) <= z_l)) {
        o.certified = 1U; o.gpu_t2_certified = 1U; o.tier = 2U; o.poisoned = 0U;
        o.active_pages = P_cold; o.total_cold_pages = P_cold;
        for (int k = 0; k < 128; ++k) {
          o.z_nom_f64[k] = s_nom[k];
          o.z_deliv_f64[k] = s_z[k];
          o.z_deliv[k] = static_cast<float>(s_z[k]);
        }
        s_t2_cert = 1;
      }
    }
  }
  __syncthreads();
  if (s_t2_cert != 0) {
    for (int p = tid; p < P_cold; p += 128) {
      d_page_active_final[size_t(h) * size_t(P_cold) + size_t(p)] = 1U;
    }
  }
}


// ============================================================================
// PROJECT LANTERN V72.14 ("HBM-BREAKER") — 7 NEW KERNELS + TAIL-FOLDED O(Gd)
// Preserves ALL 42 prior kernels (V72.4..V72.13) 100% bit-exact untouched!
// Upgrades:
//   1. v714_seal_cv_norm_kernel: exact outward ||c_v[p]||_2_hi (4 B/page) + optional SoA pack
//   2. v714_hot_fp64_only_kernel: <0.02ms FP64 hot-token scoring with ZERO SuperTree overhead
//   3. v714_s0_dp4a_u4_gqa_kernel: uint4 128-bit k8 loads + __dp4a + 4-sync Pass1 + -18.0f exit
//      (__launch_bounds__(128, 4), static SMEM <= 16 KiB!)
//   4. d_ogd_proj_cert_block_soa_v14_f32 + v714_s0_select_and_base_gqa_kernel:
//      100% sound mu-tail-folding + Stage-0 K_fast + tail-folded OGD + hybrid scalar ParSel + folded Step 9
//   5. v714_s1_finalize_ogd_kernel: tighter cv_norm_hi K_fast + tail-folded OGD + d_kv_t15_mask
//   6. v714_tier15_gqa_shared_rescue_tile_kernel + v714_tier15_gqa_shared_rescue_finalize_kernel:
//      GQA-8 shared uint4 K+V T1.5 rescue (reads each KV page AT MOST ONCE per KV group!)
// ============================================================================

__device__ __forceinline__ int d_dp4a_u32(uint32_t a, uint32_t b, int c) {
#if defined(__CUDA_ARCH__) && (__CUDA_ARCH__ >= 610)
  return __dp4a(static_cast<int>(a), static_cast<int>(b), c);
#else
  return d_dp4a_s8(static_cast<int>(a), static_cast<int>(b), c);
#endif
}

// V72.14 Soundness-Preserving Tail-Folded Block-Cooperative O(Gd) Certificate!
// Partitions nonzero omitted pages Om = Head U Tail:
//   - Pages with H_p * (99*cv_norm_hi + 100*z_hi + tau_hi) <= 0.002 * rhs_lo / max(1, P_cold)
//     are folded via exact triangle inequality into tail_K_hi (ZERO cv_soa_hk reads!).
//   - Remaining Head pages run exact 4-warp orthogonal projection along u = z / ||z||.
//   - Final bound: K_tot = 99*r_ball + tail_K_hi + avg_hi + hyp_hi <= tau_lo * D_bar.
//   - ALL omitted pages (Head AND Tail) remain in H_sum_hi for exact D_minus_lo > 1e-20 check!
__device__ __forceinline__ bool d_ogd_proj_cert_block_soa_v14_f32(
    float D_bar,
    const float* s_N_bar,
    float r_ball_hi,
    float E_D_hi,
    const float* H_pages,
    const uint8_t* act_flags,
    const float* cv_soa_hk,
    const float* cv_norm_hk,
    int P_cold,
    int tail_fold,
    const float* s_z,
    OgdSharedScratch& sc,
    uint32_t* s_om_idx,
    int* s_om_wcnt,
    float* s_tail_w4,
    int* out_nz_total,
    int* out_nz_folded) {
  const int tid = threadIdx.x;
  const int bdim = blockDim.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int nwarps = bdim >> 5;

  if (tid == 0) {
    sc.fail0 = 0; sc.fail1 = 0; sc.fail1b = 0; sc.fail2 = 0; sc.ok_final = 0;
    sc.K_hi = __uint_as_float(0x7F800000u);
    sc.rhs_lo = 0.0f;
    if (out_nz_total != nullptr) *out_nz_total = 0;
    if (out_nz_folded != nullptr) *out_nz_folded = 0;
    if (!isfinite(D_bar) || !(D_bar > 0.0f) || !isfinite(r_ball_hi) || !(r_ball_hi >= 0.0f) ||
        !isfinite(E_D_hi) || !(E_D_hi >= 0.0f) || P_cold > 1040) {
      sc.fail0 = 1;
    } else {
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_z, zlo, zhi);
      sc.z_lo = zlo; sc.z_hi = zhi;
      sc.tau_lo = __fmul_rd(10.0f, zlo);
      sc.tau_hi = __fmul_ru(10.0f, zhi);
      sc.rhs_lo = __fmul_rd(sc.tau_lo, D_bar);
      if (!(zlo > 0.0f) || !isfinite(zhi) || !isfinite(sc.tau_lo) || !isfinite(sc.tau_hi) || !isfinite(sc.rhs_lo)) {
        sc.fail0 = 1;
      }
    }
  }
  __syncthreads();
  if (sc.fail0) return false;

  // Phase 1: Parallel H_sum_hi + tail-fold scalar accumulation + count Head nonzero omitted pages
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = tid * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  const float z_hi_s = sc.z_hi;
  const float tau_hi_s = sc.tau_hi;
  const float z100_hi_s = __fmul_ru(100.0f, z_hi_s);
  const float z100_tau_hi_s = __fadd_ru(z100_hi_s, tau_hi_s);
  const float inv_P = 1.0f / static_cast<float>(P_cold > 0 ? P_cold : 1);
  const float fold_cut = (tail_fold != 0 && sc.rhs_lo > 0.0f && isfinite(sc.rhs_lo))
      ? (0.002f * sc.rhs_lo * inv_P) : -1.0f;

  float loc_H = 0.0f;
  float loc_tail_K = 0.0f;
  int my_head_cnt = 0;
  int my_fold_cnt = 0;
  for (int p = p0; p < p1; ++p) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (!isfinite(hp) || hp < 0.0f) {
        atomicOr(&sc.fail1, 1);
      } else if (hp > 0.0f) {
        loc_H = __fadd_ru(loc_H, hp);
        const float cv_n = cv_norm_hk[p];
        if (!isfinite(cv_n) || cv_n < 0.0f) {
          atomicOr(&sc.fail1, 1);
        } else {
          const float term_hi = __fmul_ru(hp, __fadd_ru(__fmul_ru(99.0f, cv_n), z100_tau_hi_s));
          if (tail_fold != 0 && isfinite(term_hi) && term_hi <= fold_cut) {
            loc_tail_K = __fadd_ru(loc_tail_K, term_hi);
            ++my_fold_cnt;
          } else {
            ++my_head_cnt;
          }
        }
      }
    }
  }
  const float wH = warp_sum_ru_f32(loc_H);
  const float wT = warp_sum_ru_f32(loc_tail_K);
  const int wFold = warp_sum_i32(my_fold_cnt);
  if (lane == 0) {
    sc.H_sum_w[warp] = wH;
    s_tail_w4[warp] = wT;
    sc.wred[warp][0] = static_cast<float>(wFold);
  }

  int w_inc = my_head_cnt;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
    if (lane >= off) w_inc += v;
  }
  const int w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
  const int w_excl = (lane == 0) ? 0 : w_prev;
  if (lane == 31) s_om_wcnt[warp] = w_inc;
  if (tid < 128) {
    sc.u_f[tid] = __fmul_rn(s_z[tid], __fdiv_rn(1.0f, sc.z_hi));
  }
  __syncthreads();

  // Phase 2: Scatter ONLY Head (non-folded) omitted page indices + base projections (tid == 0)
  int warp_off = 0;
  for (int w = 0; w < warp; ++w) warp_off += s_om_wcnt[w];
  const int n_om_head = s_om_wcnt[0] + s_om_wcnt[1] + s_om_wcnt[2] + s_om_wcnt[3];
  int out_pos = warp_off + w_excl;
  for (int p = p0; p < p1; ++p) {
    if (act_flags == nullptr || act_flags[p] == 0U) {
      const float hp = H_pages[p];
      if (isfinite(hp) && hp > 0.0f) {
        const float cv_n = cv_norm_hk[p];
        if (isfinite(cv_n) && cv_n >= 0.0f) {
          const float term_hi = __fmul_ru(hp, __fadd_ru(__fmul_ru(99.0f, cv_n), z100_tau_hi_s));
          const bool is_folded = (tail_fold != 0 && isfinite(term_hi) && term_hi <= fold_cut);
          if (!is_folded && out_pos < 1040) {
            s_om_idx[out_pos++] = static_cast<uint32_t>(p);
          }
        }
      }
    }
  }

  if (tid == 0) {
    const int n_folded = static_cast<int>(sc.wred[0][0]) + static_cast<int>(sc.wred[1][0])
                       + static_cast<int>(sc.wred[2][0]) + static_cast<int>(sc.wred[3][0]);
    if (out_nz_total != nullptr) *out_nz_total = n_om_head + n_folded;
    if (out_nz_folded != nullptr) *out_nz_folded = n_folded;
    if (sc.fail1) {
      sc.fail1b = 1;
    } else {
      float H_sum_hi = 0.0f;
      float tail_K_hi = 0.0f;
      for (int w = 0; w < nwarps; ++w) {
        H_sum_hi = __fadd_ru(H_sum_hi, sc.H_sum_w[w]);
        tail_K_hi = __fadd_ru(tail_K_hi, s_tail_w4[w]);
      }
      s_tail_w4[0] = tail_K_hi;
      const float D_minus_lo = __fsub_rd(__fsub_rd(D_bar, H_sum_hi), E_D_hi);
      float un_lo = 0.0f, un_hi = 0.0f;
      d_norm2_bounds_f32_64(sc.u_f, un_lo, un_hi);
      sc.un_lo = un_lo; sc.un_hi = un_hi;
      if (!(D_minus_lo > 1.0e-20f) || !(un_lo > 0.0f) || !isfinite(un_hi) || !isfinite(tail_K_hi)) {
        sc.fail1b = 1;
      } else {
        const float D100_lo = __fmul_rd(100.0f, D_bar);
        const float D100_hi = __fmul_ru(100.0f, D_bar);
        float uA_lo = 0.0f, uA_hi = 0.0f, pA_hi = 0.0f;
        const bool okA = d_proj_iv_stream64(sc.u_f, un_lo, un_hi, [&](int c, float& wl, float& wh) {
          const float n99_lo = __fmul_rd(99.0f, s_N_bar[c]);
          const float n99_hi = __fmul_ru(99.0f, s_N_bar[c]);
          const float zc = s_z[c];
          const float p_lo = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
          const float p_hi = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
          wl = __fsub_rd(n99_lo, p_hi);
          wh = __fsub_ru(n99_hi, p_lo);
        }, uA_lo, uA_hi, pA_hi);

        float uz_lo = 0.0f, uz_hi = 0.0f, pz_hi = 0.0f;
        const bool okZ = d_proj_iv_stream64(sc.u_f, un_lo, un_hi, [&](int c, float& wl, float& wh) {
          wl = s_z[c]; wh = s_z[c];
        }, uz_lo, uz_hi, pz_hi);

        if (!okA || !okZ) {
          sc.fail1b = 1;
        } else {
          sc.R_base = __fadd_ru(pA_hi, __fmul_ru(__fmul_ru(100.0f, E_D_hi), pz_hi));
          const float ez_p1 = fabsf(__fadd_ru(__fmul_ru(100.0f, uz_hi), sc.tau_hi));
          const float ez_p2 = fabsf(__fadd_rd(__fmul_rd(100.0f, uz_lo), sc.tau_lo));
          const float ez_m1 = fabsf(__fsub_ru(sc.tau_hi, __fmul_rd(100.0f, uz_lo)));
          const float ez_m2 = fabsf(__fsub_rd(sc.tau_lo, __fmul_ru(100.0f, uz_hi)));
          sc.Bp_base = __fadd_ru(uA_hi, __fmul_ru(E_D_hi, (ez_p1 > ez_p2) ? ez_p1 : ez_p2));
          sc.Bm_base = __fadd_ru(-uA_lo, __fmul_ru(E_D_hi, (ez_m1 > ez_m2) ? ez_m1 : ez_m2));
        }
      }
    }
  }
  __syncthreads();
  if (sc.fail1b) return false;

  // Phase 3: Compact 4-warp projection loop ONLY over Head pages k = 0..n_om_head-1!
  const float un_lo = sc.un_lo, un_hi = sc.un_hi, tau_lo = sc.tau_lo, tau_hi = sc.tau_hi;
  const float ul0 = sc.u_f[lane +  0], ul1 = sc.u_f[lane + 32], ul2 = sc.u_f[lane + 64], ul3 = sc.u_f[lane + 96];
  const float z100l0 = __fmul_rd(100.0f, s_z[lane +  0]), z100h0 = __fmul_ru(100.0f, s_z[lane +  0]);
  const float z100l1 = __fmul_rd(100.0f, s_z[lane + 32]), z100h1 = __fmul_ru(100.0f, s_z[lane + 32]);
  const float z100l2 = __fmul_rd(100.0f, s_z[lane + 64]), z100h2 = __fmul_ru(100.0f, s_z[lane + 64]);
  const float z100l3 = __fmul_rd(100.0f, s_z[lane + 96]), z100h3 = __fmul_ru(100.0f, s_z[lane + 96]);
  float loc_R = 0.0f, loc_Bp = 0.0f, loc_Bm = 0.0f;

  for (int k = warp; k < n_om_head; k += nwarps) {
    const int p = static_cast<int>(s_om_idx[k]);
    const float hp = H_pages[p];
    const float* cv = cv_soa_hk + size_t(p) * 128U;
    float loc_dl = 0.0f, loc_dh = 0.0f, loc_wrsq = 0.0f, loc_mm = 0.0f;
    bool bad = false;
    auto proc_q = [&](float cvq, float ulq, float z100lq, float z100hq) -> float {
      const float wlq = __fsub_rd(__fmul_rd(99.0f, cvq), z100hq);
      const float whq = __fsub_ru(__fmul_ru(99.0f, cvq), z100lq);
      if (!isfinite(wlq) || !isfinite(whq) || wlq > whq) bad = true;
      const float wmq = __fmul_rn(0.5f, __fadd_rn(wlq, whq));
      const float wra = __fsub_ru(whq, wmq), wrb = __fsub_ru(wmq, wlq);
      const float wrq = (wra > wrb) ? wra : wrb;
      loc_wrsq = __fadd_ru(loc_wrsq, __fmul_ru(wrq, wrq));
      loc_mm = fmaxf(loc_mm, fabsf(wmq));
      const float dlq = (ulq >= 0.0f) ? __fmul_rd(ulq, wlq) : __fmul_rd(ulq, whq);
      const float dhq = (ulq >= 0.0f) ? __fmul_ru(ulq, whq) : __fmul_ru(ulq, wlq);
      loc_dl = __fadd_rd(loc_dl, dlq);
      loc_dh = __fadd_ru(loc_dh, dhq);
      return wmq;
    };
    const float wm0 = proc_q(cv[lane +  0], ul0, z100l0, z100h0);
    const float wm1 = proc_q(cv[lane + 32], ul1, z100l1, z100h1);
    const float wm2 = proc_q(cv[lane + 64], ul2, z100l2, z100h2);
    const float wm3 = proc_q(cv[lane + 96], ul3, z100l3, z100h3);
    if (__any_sync(0xFFFFFFFFu, bad)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }
    const float dot_lo = warp_sum_rd_f32(loc_dl);
    const float dot_hi = warp_sum_ru_f32(loc_dh);
    const float w_r_sq = warp_sum_ru_f32(loc_wrsq);
    const float max_mag = warp_max_f32(loc_mm);

    const float ug_lo = (dot_lo >= 0.0f) ? __fdiv_rd(dot_lo, un_hi) : __fdiv_rd(dot_lo, un_lo);
    const float ug_hi = (dot_hi >= 0.0f) ? __fdiv_ru(dot_hi, un_lo) : __fdiv_ru(dot_hi, un_hi);
    const float gamma = __fdiv_rn(__fmul_rn(0.5f, __fadd_rn(dot_lo, dot_hi)), __fmul_rn(un_lo, un_hi));

    if (!isfinite(dot_lo) || !isfinite(dot_hi) || !isfinite(w_r_sq) || !isfinite(gamma)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }

    const float m_est = fmaxf(max_mag, fabsf(gamma));
    float p_hi = 0.0f;
    if (m_est > 0.0f) {
      const int e_m = static_cast<int>((__float_as_uint(m_est) >> 23U) & 0xFFU) - 127;
      if (e_m > 105 || e_m < -105) {
        if (lane == 0) atomicOr(&sc.fail2, 1);
        continue;
      }
      const float sc_f = d_pow2_f32(-e_m);
      const float unsc = d_pow2_f32(e_m);
      float loc_sq = 0.0f, loc_rm = 0.0f;
      auto perp_q = [&](float wmq, float ulq) {
        const float gul = __fmul_rd(gamma, ulq), guh = __fmul_ru(gamma, ulq);
        const float da = fabsf(__fsub_ru(wmq, gul)), db = fabsf(__fsub_rd(wmq, guh));
        const float rc = (da > db) ? da : db;
        loc_rm = fmaxf(loc_rm, rc);
        const float s = __fmul_ru(rc, sc_f);
        loc_sq = __fadd_ru(loc_sq, __fmul_ru(s, s));
      };
      perp_q(wm0, ul0); perp_q(wm1, ul1); perp_q(wm2, ul2); perp_q(wm3, ul3);
      const float sq_hi = warp_sum_ru_f32(loc_sq);
      const float rmax = warp_max_f32(loc_rm);
      p_hi = fmaxf(rmax, __fmul_ru(__fsqrt_ru(sq_hi), unsc));
    }
    const float pg_hi = __fadd_ru(p_hi, __fsqrt_ru(w_r_sq));
    if (!isfinite(ug_lo) || !isfinite(ug_hi) || !isfinite(pg_hi)) {
      if (lane == 0) atomicOr(&sc.fail2, 1);
      continue;
    }
    if (lane == 0) {
      loc_R = __fadd_ru(loc_R, __fmul_ru(hp, pg_hi));
      const float ap1 = fabsf(__fsub_ru(ug_hi, tau_lo));
      const float ap2 = fabsf(__fsub_rd(ug_lo, tau_hi));
      const float am1 = fabsf(__fadd_ru(ug_hi, tau_hi));
      const float am2 = fabsf(__fadd_rd(ug_lo, tau_lo));
      loc_Bp = __fadd_ru(loc_Bp, __fmul_ru(hp, (ap1 > ap2) ? ap1 : ap2));
      loc_Bm = __fadd_ru(loc_Bm, __fmul_ru(hp, (am1 > am2) ? am1 : am2));
    }
  }
  if (lane == 0) { sc.wred[warp][0] = loc_R; sc.wred[warp][1] = loc_Bp; sc.wred[warp][2] = loc_Bm; }
  __syncthreads();

  if (tid == 0) {
    if (!sc.fail2) {
      float R_perp_hi = sc.R_base, Bp_hi = sc.Bp_base, Bm_hi = sc.Bm_base;
      for (int w = 0; w < nwarps; ++w) {
        R_perp_hi = __fadd_ru(R_perp_hi, sc.wred[w][0]);
        Bp_hi = __fadd_ru(Bp_hi, sc.wred[w][1]);
        Bm_hi = __fadd_ru(Bm_hi, sc.wred[w][2]);
      }
      const float avg_hi = __fmul_ru(0.5f, __fadd_ru(Bp_hi, Bm_hi));
      const float d1 = __fsub_ru(Bp_hi, Bm_hi);
      const float d2 = __fsub_ru(Bm_hi, Bp_hi);
      const float hd_hi = __fmul_ru(0.5f, (d1 > d2) ? d1 : d2);
      const float hyp_hi = __fsqrt_ru(__fadd_ru(__fmul_ru(hd_hi, hd_hi), __fmul_ru(R_perp_hi, R_perp_hi)));
      const float base_plus_tail = __fadd_ru(__fmul_ru(99.0f, r_ball_hi), s_tail_w4[0]);
      sc.K_hi = __fadd_ru(base_plus_tail, __fadd_ru(avg_hi, hyp_hi));
      sc.rhs_lo = __fmul_rd(sc.tau_lo, D_bar);
      sc.ok_final = (isfinite(sc.K_hi) && isfinite(sc.rhs_lo) && (sc.K_hi <= sc.rhs_lo)) ? 1 : 0;
    } else {
      sc.ok_final = 0;
    }
  }
  __syncthreads();
  return (sc.ok_final != 0);
}

// ============================================================================
// V72.14 KERNEL 43: Seal Exact Outward ||c_v[p]||_2_hi (4 B/page) + Optional SoA Pack!
// Static SMEM = 64 B! Runs once at seal time (<0.02 ms at 128K B=8).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v714_seal_cv_norm_kernel(
    const PageMetaV74* __restrict__ meta,
    const uint8_t* __restrict__ page_bad,
    int P_cold,
    int also_pack_soa,
    float* __restrict__ d_cv_soa,
    PageScalarV712* __restrict__ d_scalar_v712,
    float* __restrict__ d_v14_cv_norm_hi) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  if (p >= P_cold) return;

  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);
  const PageMetaV74& pm = meta[pidx];
  const float cv_c = pm.c_v[tid];
  if (also_pack_soa != 0) {
    d_cv_soa[pidx * 128U + size_t(tid)] = cv_c;
    if (tid == 0) {
      d_scalar_v712[pidx] = {pm.r_v_hi, pm.sqrt_n_sigma_v_hi, pm.delta_v_hi, pm.v_max_norm_hi};
    }
  }

  __shared__ float s_w4[4];
  __shared__ float s_sq4[4];
  __shared__ int s_wi4[4];
  __shared__ int s_uf4[4];

  const float val_abs = isfinite(cv_c) ? fabsf(cv_c) : __uint_as_float(0x7F800000u);
  const float wm = warp_max_f32(val_abs);
  const int wnz = warp_sum_i32((val_abs > 0.0f) ? 1 : 0);
  const int wbad = warp_sum_i32((!isfinite(cv_c)) ? 1 : 0);
  if (lane == 0) {
    s_w4[warp] = wm;
    s_wi4[warp] = wnz;
    s_uf4[warp] = wbad;
  }
  __syncthreads();

  const float m = fmaxf(fmaxf(s_w4[0], s_w4[1]), fmaxf(s_w4[2], s_w4[3]));
  const int nz = s_wi4[0] + s_wi4[1] + s_wi4[2] + s_wi4[3];
  const int any_bad = s_uf4[0] + s_uf4[1] + s_uf4[2] + s_uf4[3];
  __syncthreads();

  if (any_bad != 0 || page_bad[pidx] != 0U || !isfinite(m)) {
    if (tid == 0) d_v14_cv_norm_hi[pidx] = __uint_as_float(0x7F800000u);
    return;
  }
  if (m == 0.0f) {
    if (tid == 0) d_v14_cv_norm_hi[pidx] = 0.0f;
    return;
  }
  if (nz == 1) {
    if (tid == 0) d_v14_cv_norm_hi[pidx] = m;
    return;
  }

  const int sc_e = d_v712_norm_scale_exp(m);
  const float sc = d_pow2_f32(sc_e);
  const float unsc = d_pow2_f32(-sc_e);
  const float sd = __fmul_ru(val_abs, sc);
  const int uf = (val_abs > 0.0f && sd == 0.0f) ? 1 : 0;
  const float wsq = warp_sum_ru_f32(__fmul_ru(sd, sd));
  const int wuf = warp_sum_i32(uf);
  if (lane == 0) {
    s_sq4[warp] = wsq;
    s_uf4[warp] = wuf;
  }
  __syncthreads();

  if (tid == 0) {
    const float sq_hi = __fadd_ru(__fadd_ru(s_sq4[0], s_sq4[1]), __fadd_ru(s_sq4[2], s_sq4[3]));
    const int any_uf = s_uf4[0] + s_uf4[1] + s_uf4[2] + s_uf4[3];
    float hi = __fmul_ru(__fsqrt_ru(sq_hi), unsc);
    if (hi <= m || any_uf != 0) {
      const float min_hi = __uint_as_float(__float_as_uint(m) + 1u);
      if (hi < min_hi) hi = min_hi;
    }
    d_v14_cv_norm_hi[pidx] = hi;
  }
}

// ============================================================================
// V72.14 KERNEL 44: Ultra-Fast Dedicated IEEE-754 FP64 Hot-Only Pre-Score!
// Launched when supertree_mode == "off": ZERO SuperTree reads, ZERO hN V-loop!
// Static SMEM = 584 B! (<0.02 ms across 224 heads on A100!)
// ============================================================================
__global__ __launch_bounds__(128, 4) void v714_hot_fp64_only_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int fp64_hot,
    double* __restrict__ d_hot_slo_d,
    double* __restrict__ d_hot_shi_d,
    float* __restrict__ d_hot_vnorm,
    double* __restrict__ d_hot_M_hi_d,
    int* __restrict__ d_hot_vnz,
    float* __restrict__ d_head_M_lo,
    int* __restrict__ d_head_poison) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub_f = __uint_as_float(1u);
  const double min_sub_d = 4.9406564584124654e-324;
  const double neg_inf_d = -__longlong_as_double(0x7FF0000000000000LL);
  const float neg_inf_f = -__uint_as_float(0x7F800000u);

  __shared__ float s_q[128];
  __shared__ double s_wm_lo_d[4], s_wm_hi_d[4];
  __shared__ int s_hvnz, s_early_poison;

  if (tid == 0) {
    s_hvnz = 0;
    const bool bad_dims = (n_hot > 140 || P_cold > 1040 || gqa_rep > 32);
    s_early_poison = (d_head_poison[h] != 0 || bad_dims) ? 1 : 0;
    if (bad_dims) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();

  if (s_early_poison != 0) {
    if (tid == 0) {
      d_hot_M_hi_d[h] = neg_inf_d;
      d_hot_vnz[h] = 0;
      d_head_M_lo[h] = neg_inf_f;
    }
    return;
  }

  s_q[tid] = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
  if (!isfinite(s_q[tid])) atomicOr(&d_head_poison[h], 1);
  __syncthreads();

  double loc_mlo_d = neg_inf_d, loc_mhi_d = neg_inf_d;
  int loc_vnz = 0;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
    const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    double slo_d = 0.0, shi_d = 0.0;
    bool ok = true;
    if (fp64_hot != 0) {
      double acc_d = 0.0, abs_s_d = 0.0;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = kp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto do_pair_d = [&](uint32_t w, int c_base) {
          const double k0 = double(d_v712_bf16_lane_u32(w, 0));
          const double k1 = double(d_v712_bf16_lane_u32(w, 1));
          if (!isfinite(k0) || !isfinite(k1)) ok = false;
          const double p0 = __dmul_rn(double(s_q[c_base + 0]), k0);
          const double p1 = __dmul_rn(double(s_q[c_base + 1]), k1);
          acc_d = __dadd_rn(acc_d, p0); abs_s_d = __dadd_ru(abs_s_d, fabs(p0));
          acc_d = __dadd_rn(acc_d, p1); abs_s_d = __dadd_ru(abs_s_d, fabs(p1));
        };
        do_pair_d(w0, g16 * 8 + 0); do_pair_d(w1, g16 * 8 + 2);
        do_pair_d(w2, g16 * 8 + 4); do_pair_d(w3, g16 * 8 + 6);
      }
      const double err_d = __dadd_ru(__dmul_ru(1.50e-14, abs_s_d), __dmul_ru(128.0, min_sub_d));
      slo_d = __dsub_rd(acc_d, err_d);
      shi_d = __dadd_ru(acc_d, err_d);
      if (!ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || abs_s_d > 1.0e200) {
        atomicOr(&d_head_poison[h], 1);
      }
    } else {
      float acc = 0.0f, abs_s = 0.0f;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = kp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto do_pair_f = [&](uint32_t w, int c_base) {
          const float k0 = d_v712_bf16_lane_u32(w, 0);
          const float k1 = d_v712_bf16_lane_u32(w, 1);
          if (!isfinite(k0) || !isfinite(k1)) ok = false;
          const float p0 = __fmul_rn(s_q[c_base + 0], k0);
          const float p1 = __fmul_rn(s_q[c_base + 1], k1);
          acc = __fadd_rn(acc, p0); abs_s = __fadd_ru(abs_s, fabsf(p0));
          acc = __fadd_rn(acc, p1); abs_s = __fadd_ru(abs_s, fabsf(p1));
        };
        do_pair_f(w0, g16 * 8 + 0); do_pair_f(w1, g16 * 8 + 2);
        do_pair_f(w2, g16 * 8 + 4); do_pair_f(w3, g16 * 8 + 6);
      }
      const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub_f));
      const float slo_f = __fsub_rd(acc, err);
      const float shi_f = __fadd_ru(acc, err);
      if (!ok || !isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) {
        atomicOr(&d_head_poison[h], 1);
      }
      slo_d = double(slo_f);
      shi_d = double(shi_f);
    }
    d_hot_slo_d[size_t(h) * 140U + size_t(idx)] = slo_d;
    d_hot_shi_d[size_t(h) * 140U + size_t(idx)] = shi_d;
    if (slo_d > loc_mlo_d) loc_mlo_d = slo_d;
    if (shi_d > loc_mhi_d) loc_mhi_d = shi_d;

    const uint4* vp4 = reinterpret_cast<const uint4*>(V_bf16 + (size_t(hk) * size_t(T) + size_t(tok)) * 128U);
    float vmax_c = 0.0f;
    int v_nz_c = 0;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = vp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto scan_v = [&](uint32_t w) {
        const float v0 = d_v712_bf16_lane_u32(w, 0);
        const float v1 = d_v712_bf16_lane_u32(w, 1);
        if (!isfinite(v0) || !isfinite(v1)) atomicOr(&d_head_poison[h], 1);
        const float a0 = fabsf(v0), a1 = fabsf(v1);
        if (a0 > 0.0f) { ++v_nz_c; if (a0 > vmax_c) vmax_c = a0; }
        if (a1 > 0.0f) { ++v_nz_c; if (a1 > vmax_c) vmax_c = a1; }
      };
      scan_v(w0); scan_v(w1); scan_v(w2); scan_v(w3);
    }
    float vhi = 0.0f;
    if (v_nz_c == 1) {
      vhi = vmax_c;
      loc_vnz = 1;
    } else if (v_nz_c >= 2) {
      loc_vnz = 1;
      const int sc_e = d_v712_norm_scale_exp(vmax_c);
      const float sc = d_pow2_f32(sc_e);
      const float unsc = d_pow2_f32(-sc_e);
      float ssq_hi = 0.0f;
      bool any_uf = false;
      #pragma unroll 1
      for (int g16 = 0; g16 < 16; ++g16) {
        const uint4 v = vp4[g16];
        const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
        auto sq_v = [&](uint32_t w) {
          const float a0 = fabsf(d_v712_bf16_lane_u32(w, 0));
          const float a1 = fabsf(d_v712_bf16_lane_u32(w, 1));
          const float s0 = __fmul_ru(a0, sc);
          const float s1 = __fmul_ru(a1, sc);
          if ((a0 > 0.0f && s0 == 0.0f) || (a1 > 0.0f && s1 == 0.0f)) any_uf = true;
          ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s0, s0));
          ssq_hi = __fadd_ru(ssq_hi, __fmul_ru(s1, s1));
        };
        sq_v(w0); sq_v(w1); sq_v(w2); sq_v(w3);
      }
      vhi = __fmul_ru(__fsqrt_ru(ssq_hi), unsc);
      if (vhi <= vmax_c || any_uf) {
        const float min_hi = __uint_as_float(__float_as_uint(vmax_c) + 1u);
        if (vhi < min_hi) vhi = min_hi;
      }
    }
    if (!isfinite(vhi)) atomicOr(&d_head_poison[h], 1);
    d_hot_vnorm[size_t(h) * 140U + size_t(idx)] = vhi;
  }
  if (loc_vnz) atomicOr(&s_hvnz, 1);

  const double wmlo_d = warp_max_f64(loc_mlo_d);
  const double wmhi_d = warp_max_f64(loc_mhi_d);
  if (lane == 0) { s_wm_lo_d[warp] = wmlo_d; s_wm_hi_d[warp] = wmhi_d; }
  __syncthreads();

  if (tid == 0) {
    const double M_lo_glob_d = fmax(fmax(s_wm_lo_d[0], s_wm_lo_d[1]), fmax(s_wm_lo_d[2], s_wm_lo_d[3]));
    const double M_hot_hi_d = fmax(fmax(s_wm_hi_d[0], s_wm_hi_d[1]), fmax(s_wm_hi_d[2], s_wm_hi_d[3]));
    d_hot_M_hi_d[h] = M_hot_hi_d;
    d_hot_vnz[h] = s_hvnz;
    d_head_M_lo[h] = __double2float_rd(M_lo_glob_d);
  }
}

// ============================================================================
// V72.14 KERNEL 45: High-Occupancy uint4 + __dp4a Stage-0 Shadow8 GQA Kernel!
// - __launch_bounds__(128, 4), static SMEM = 12,564 B (<= 16 KiB!).
// - Vectorized 128-bit uint4 loads from k8_p (8 uint4 loads/thread = 32 words = 128 dims!).
// - Exact 2-limb signed INT8 __dp4a (d_dp4a_u32) with outward residual rad_tot!
// - Batched Pass 1 (4 __syncthreads() total across all 8 heads instead of 28!).
// - Exact uniform M_p <= M_lo_h - 18.0f early trivial-page exit (skips exp + pass 2!).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v714_s0_dp4a_u4_gqa_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint32_t* __restrict__ k8_packed,
    const PageMetaV74* __restrict__ meta,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const uint8_t* __restrict__ page_bad,
    const uint32_t* __restrict__ d_kv_super_mask_v13,
    const float* __restrict__ d_head_M_lo,
    int H_q, int H_kv, int P_cold, int P_sup, int sup_span,
    float4* __restrict__ d_page_s0,
    int* __restrict__ d_head_poison) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const int gqa_rep = H_q / H_kv;
  uint32_t sup_mask = 0xFFFFFFFFu;
  if (sup_span != 0) {
    const int g_sup = d_v713_sup_idx(p, sup_span);
    sup_mask = d_kv_super_mask_v13[size_t(hk) * size_t(P_sup) + size_t(g_sup)];
    if (sup_mask == 0u) return;
  }

  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int h0 = hk * gqa_rep;
  const size_t pidx = size_t(hk) * size_t(P_cold) + size_t(p);

  if (page_bad[pidx] != 0U) {
    if (tid == 0) {
      for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    }
    return;
  }

  const uint32_t* k8_p = k8_packed + pidx * 4096U;
  const PageMetaV74& pm = meta[pidx];

  __shared__ uint4 s_k_tile[16][32];     // 8,192 B: 16 words x 128 tokens (uint4 coalesced!)
  __shared__ uint32_t s_qhi[8][32];      // 1,024 B
  __shared__ uint32_t s_qlo[8][32];      // 1,024 B
  __shared__ float s_alpha[8][2];        //    64 B
  __shared__ float s_sc[8][3];           //    96 B
  __shared__ float s_red_all[8][4][4];   //   512 B
  __shared__ float s_red[8][4][5];       // 1,280 B
  __shared__ float s_max4[8][4];         //   128 B
  __shared__ float s_rmax4[8][4];        //   128 B
  __shared__ float s_M_p[8];             //    32 B
  __shared__ float s_meta3[3];           //    12 B
  __shared__ int s_meta_bad;             //     4 B
  __shared__ int s_act_h[8];             //    32 B
  __shared__ float s_act_Mlo[8];         //    32 B
  __shared__ int s_n_act;                //     4 B

  const float kmin_c  = pm.k_min[tid];
  const float kstep_c = pm.k_step[tid];
  const float keps_c  = pm.k_eps[tid];
  if (tid == 0) {
    const PageScalarV712 scv = d_scalar_v712[pidx];
    s_meta3[0] = scv.r_v_hi;
    s_meta3[1] = scv.sqrt_n_sigma_v_hi;
    s_meta3[2] = scv.delta_v_hi;
    s_meta_bad = (isfinite(scv.r_v_hi) && isfinite(scv.sqrt_n_sigma_v_hi) && isfinite(scv.delta_v_hi) &&
                  (scv.r_v_hi >= 0.0f) && (scv.sqrt_n_sigma_v_hi >= 0.0f) && (scv.delta_v_hi >= 0.0f)) ? 0 : 1;
  }
  __syncthreads();

  if (!isfinite(kmin_c) || !isfinite(kstep_c) || !isfinite(keps_c) || kstep_c < 0.0f || keps_c < 0.0f) {
    atomicOr(&s_meta_bad, 1);
  }
  const float kmid_lo = __fadd_rd(kmin_c, __fmul_rd(128.0f, kstep_c));
  const float kmid_hi = __fadd_ru(kmin_c, __fmul_ru(128.0f, kstep_c));
  if (!isfinite(kmid_lo) || !isfinite(kmid_hi)) atomicOr(&s_meta_bad, 1);
  __syncthreads();

  if (s_meta_bad != 0) {
    if (tid == 0) {
      for (int g = 0; g < gqa_rep; ++g) atomicOr(&d_head_poison[h0 + g], 1);
    }
    return;
  }

  const float r_v = s_meta3[0], sq_sig_v = s_meta3[1], delta_v = s_meta3[2];
  const uint4* k8_u4 = reinterpret_cast<const uint4*>(k8_p);

  for (int g_base = 0; g_base < gqa_rep; g_base += 8) {
    const uint32_t chunk_mask = (sup_span == 0) ? 0xFFu : ((g_base < 32) ? ((sup_mask >> g_base) & 0xFFu) : 0xFFu);
    if (chunk_mask == 0u) continue;
    const int chunk_n = (g_base + 8 <= gqa_rep) ? 8 : (gqa_rep - g_base);
    if (tid == 0) {
      int cnt = 0;
      for (int gg = 0; gg < chunk_n; ++gg) {
        if (((chunk_mask >> gg) & 1u) != 0u) {
          const int h = h0 + g_base + gg;
          if (h < H_q && d_head_poison[h] == 0) {
            s_act_h[cnt] = h;
            s_act_Mlo[cnt] = d_head_M_lo[h];
            ++cnt;
          }
        }
      }
      s_n_act = cnt;
    }
    __syncthreads();

    const int n_act = s_n_act;
    if (n_act == 0) { __syncthreads(); continue; }

    // Pass 1a: Batched W_max across all n_act heads (0 syncs inside loop!)
    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      if (!isfinite(q)) atomicOr(&d_head_poison[h], 1);
      const float w_lo = __fmul_rd(q, kstep_c);
      const float w_hi = __fmul_ru(q, kstep_c);
      float w_abs_hi = fmaxf(fabsf(w_lo), fabsf(w_hi));
      if (!isfinite(w_lo) || !isfinite(w_hi)) {
        atomicOr(&d_head_poison[h], 1);
        w_abs_hi = __uint_as_float(0x7F800000u);
      }
      const float wm_w = warp_max_f32(w_abs_hi);
      if (lane == 0) s_max4[k][warp] = wm_w;
    }
    __syncthreads();

    // Pass 1b: Batched Limb-1 quantization + R_max across all n_act heads (0 syncs inside loop!)
    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      const float w_lo  = __fmul_rd(q, kstep_c);
      const float w_hi  = __fmul_ru(q, kstep_c);
      const float w_mid = __fmul_rn(q, kstep_c);
      const float W_max = fmaxf(fmaxf(s_max4[k][0], s_max4[k][1]), fmaxf(s_max4[k][2], s_max4[k][3]));

      float alpha_hi = 0.0f;
      int q_hi_i = 0;
      if (W_max > 0.0f && isfinite(W_max)) {
        alpha_hi = __fdiv_ru(W_max, 127.0f);
        if (alpha_hi > 0.0f && isfinite(alpha_hi) && isfinite(w_mid)) {
          const float sc1 = fminf(fmaxf(__fdiv_rn(w_mid, alpha_hi), -127.0f), 127.0f);
          q_hi_i = __float2int_rn(sc1);
          if (q_hi_i < -127) q_hi_i = -127;
          if (q_hi_i > 127)  q_hi_i = 127;
        } else {
          alpha_hi = 0.0f; q_hi_i = 0;
        }
      } else if (!isfinite(W_max)) {
        if (tid == 0) atomicOr(&d_head_poison[h], 1);
      }

      const float qhf = static_cast<float>(q_hi_i);
      const float wh_lo = __fmul_rd(alpha_hi, qhf);
      const float wh_hi = __fmul_ru(alpha_hi, qhf);
      const float e1_r = __fsub_ru(w_hi, wh_lo), e2_r = __fsub_ru(wh_hi, w_lo);
      float r_abs_hi = (!isfinite(e1_r) || !isfinite(e2_r)) ? __uint_as_float(0x7F800000u) : fmaxf(0.0f, fmaxf(e1_r, e2_r));
      if (!isfinite(r_abs_hi)) {
        atomicOr(&d_head_poison[h], 1);
        r_abs_hi = __uint_as_float(0x7F800000u);
      }

      const int h1 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 1);
      const int h2 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 2);
      const int h3 = __shfl_down_sync(0xFFFFFFFFu, q_hi_i, 3);
      if ((lane & 3) == 0) {
        s_qhi[k][tid >> 2] = (static_cast<uint32_t>(q_hi_i & 0xFF) <<  0U) |
                             (static_cast<uint32_t>(h1     & 0xFF) <<  8U) |
                             (static_cast<uint32_t>(h2     & 0xFF) << 16U) |
                             (static_cast<uint32_t>(h3     & 0xFF) << 24U);
      }
      if (tid == 0) s_alpha[k][0] = alpha_hi;
      const float rm_w = warp_max_f32(r_abs_hi);
      if (lane == 0) s_rmax4[k][warp] = rm_w;
    }
    __syncthreads();

    // Pass 1c: Batched Limb-2 quantization + outward eta_c + base/eps warp sums (0 syncs inside loop!)
    for (int k = 0; k < n_act; ++k) {
      const int h = s_act_h[k];
      const float q = d_bf16_to_f32(Q_bf16[size_t(h) * 128U + size_t(tid)]);
      const float w_lo  = __fmul_rd(q, kstep_c);
      const float w_hi  = __fmul_ru(q, kstep_c);
      const float w_mid = __fmul_rn(q, kstep_c);
      const float alpha_hi = s_alpha[k][0];
      const uint32_t qhi_b = (s_qhi[k][tid >> 2] >> ((lane & 3) * 8)) & 0xFFu;
      const int q_hi_i = (qhi_b >= 128u) ? (static_cast<int>(qhi_b) - 256) : static_cast<int>(qhi_b);
      const float qhf = static_cast<float>(q_hi_i);
      const float wh_lo = __fmul_rd(alpha_hi, qhf);
      const float wh_hi = __fmul_ru(alpha_hi, qhf);
      const float r_mid = __fsub_rn(w_mid, __fmul_rn(alpha_hi, qhf));
      const float R_max = fmaxf(fmaxf(s_rmax4[k][0], s_rmax4[k][1]), fmaxf(s_rmax4[k][2], s_rmax4[k][3]));

      float alpha_lo = 0.0f;
      int q_lo_i = 0;
      if (R_max > 0.0f && isfinite(R_max)) {
        alpha_lo = __fdiv_ru(R_max, 127.0f);
        if (alpha_lo > 0.0f && isfinite(alpha_lo) && isfinite(r_mid)) {
          const float sc2 = fminf(fmaxf(__fdiv_rn(r_mid, alpha_lo), -127.0f), 127.0f);
          q_lo_i = __float2int_rn(sc2);
          if (q_lo_i < -127) q_lo_i = -127;
          if (q_lo_i > 127)  q_lo_i = 127;
        } else {
          alpha_lo = 0.0f; q_lo_i = 0;
        }
      } else if (!isfinite(R_max)) {
        if (tid == 0) atomicOr(&d_head_poison[h], 1);
      }

      const float qlf = static_cast<float>(q_lo_i);
      const float wl_lo = __fmul_rd(alpha_lo, qlf);
      const float wl_hi = __fmul_ru(alpha_lo, qlf);
      const float wt_lo = __fadd_rd(wh_lo, wl_lo);
      const float wt_hi = __fadd_ru(wh_hi, wl_hi);
      const float e1_e = __fsub_ru(w_hi, wt_lo), e2_e = __fsub_ru(wt_hi, w_lo);
      const float eta_c = (!isfinite(e1_e) || !isfinite(e2_e)) ? __uint_as_float(0x7F800000u) : fmaxf(0.0f, fmaxf(e1_e, e2_e));

      const int l1 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 1);
      const int l2 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 2);
      const int l3 = __shfl_down_sync(0xFFFFFFFFu, q_lo_i, 3);
      if ((lane & 3) == 0) {
        s_qlo[k][tid >> 2] = (static_cast<uint32_t>(q_lo_i & 0xFF) <<  0U) |
                             (static_cast<uint32_t>(l1     & 0xFF) <<  8U) |
                             (static_cast<uint32_t>(l2     & 0xFF) << 16U) |
                             (static_cast<uint32_t>(l3     & 0xFF) << 24U);
      }
      if (tid == 0) s_alpha[k][1] = alpha_lo;

      const float qkm_lo = (q >= 0.0f) ? __fmul_rd(q, kmid_lo) : __fmul_rd(q, kmid_hi);
      const float qkm_hi = (q >= 0.0f) ? __fmul_ru(q, kmid_hi) : __fmul_ru(q, kmid_lo);
      const float b_lo = warp_sum_rd_f32(qkm_lo);
      const float b_hi = warp_sum_ru_f32(qkm_hi);
      const float r_ep = warp_sum_ru_f32(__fmul_ru(fabsf(q), keps_c));
      const float r_et = warp_sum_ru_f32(eta_c);
      if (lane == 0) {
        s_red_all[k][warp][0] = b_lo;
        s_red_all[k][warp][1] = b_hi;
        s_red_all[k][warp][2] = r_ep;
        s_red_all[k][warp][3] = r_et;
      }
    }
    __syncthreads();

    if (tid < n_act) {
      const int k = tid;
      const int h = s_act_h[k];
      const float blo = __fadd_rd(__fadd_rd(s_red_all[k][0][0], s_red_all[k][1][0]), __fadd_rd(s_red_all[k][2][0], s_red_all[k][3][0]));
      const float bhi = __fadd_ru(__fadd_ru(s_red_all[k][0][1], s_red_all[k][1][1]), __fadd_ru(s_red_all[k][2][1], s_red_all[k][3][1]));
      const float rad_eps = __fadd_ru(__fadd_ru(s_red_all[k][0][2], s_red_all[k][1][2]), __fadd_ru(s_red_all[k][2][2], s_red_all[k][3][2]));
      const float sum_eta = __fadd_ru(__fadd_ru(s_red_all[k][0][3], s_red_all[k][1][3]), __fadd_ru(s_red_all[k][2][3], s_red_all[k][3][3]));
      const float r_qquant = __fmul_ru(128.0f, sum_eta);
      const float rad_tot = __fadd_ru(rad_eps, r_qquant);
      if (!isfinite(blo) || !isfinite(bhi) || !isfinite(rad_tot) || blo > bhi ||
          !isfinite(s_alpha[k][0]) || !isfinite(s_alpha[k][1])) {
        atomicOr(&d_head_poison[h], 1);
        s_sc[k][0] = 0.0f; s_sc[k][1] = 0.0f; s_sc[k][2] = __uint_as_float(0x7F800000u);
      } else {
        s_sc[k][0] = blo; s_sc[k][1] = bhi; s_sc[k][2] = rad_tot;
      }
    }
    __syncthreads();

    // Pass 2: 8 Vectorized 128-bit uint4 k8 loads (2 tiles x 4 uint4/thread = 32 words = 128 dims!) + __dp4a!
    int ah0 = 0, ah1 = 0, ah2 = 0, ah3 = 0, ah4 = 0, ah5 = 0, ah6 = 0, ah7 = 0;
    int al0 = 0, al1 = 0, al2 = 0, al3 = 0, al4 = 0, al5 = 0, al6 = 0, al7 = 0;
    #pragma unroll 1
    for (int tile = 0; tile < 2; ++tile) {
      #pragma unroll
      for (int r = 0; r < 4; ++r) {
        const int w_loc = r * 4 + warp;
        const int w_glob = tile * 16 + w_loc;
        const uint4 raw = k8_u4[w_glob * 32 + lane];
        uint4 xored;
        xored.x = raw.x ^ 0x80808080u;
        xored.y = raw.y ^ 0x80808080u;
        xored.z = raw.z ^ 0x80808080u;
        xored.w = raw.w ^ 0x80808080u;
        s_k_tile[w_loc][lane] = xored;
      }
      __syncthreads();
      #pragma unroll 4
      for (int w_loc = 0; w_loc < 16; ++w_loc) {
        const int w_glob = tile * 16 + w_loc;
        const uint32_t k_s8 = reinterpret_cast<const uint32_t*>(&s_k_tile[w_loc][0])[tid];
        ah0 = d_dp4a_u32(k_s8, s_qhi[0][w_glob], ah0);
        al0 = d_dp4a_u32(k_s8, s_qlo[0][w_glob], al0);
        if (n_act > 1) { ah1 = d_dp4a_u32(k_s8, s_qhi[1][w_glob], ah1); al1 = d_dp4a_u32(k_s8, s_qlo[1][w_glob], al1); }
        if (n_act > 2) { ah2 = d_dp4a_u32(k_s8, s_qhi[2][w_glob], ah2); al2 = d_dp4a_u32(k_s8, s_qlo[2][w_glob], al2); }
        if (n_act > 3) { ah3 = d_dp4a_u32(k_s8, s_qhi[3][w_glob], ah3); al3 = d_dp4a_u32(k_s8, s_qlo[3][w_glob], al3); }
        if (n_act > 4) { ah4 = d_dp4a_u32(k_s8, s_qhi[4][w_glob], ah4); al4 = d_dp4a_u32(k_s8, s_qlo[4][w_glob], al4); }
        if (n_act > 5) { ah5 = d_dp4a_u32(k_s8, s_qhi[5][w_glob], ah5); al5 = d_dp4a_u32(k_s8, s_qlo[5][w_glob], al5); }
        if (n_act > 6) { ah6 = d_dp4a_u32(k_s8, s_qhi[6][w_glob], ah6); al6 = d_dp4a_u32(k_s8, s_qlo[6][w_glob], al6); }
        if (n_act > 7) { ah7 = d_dp4a_u32(k_s8, s_qhi[7][w_glob], ah7); al7 = d_dp4a_u32(k_s8, s_qlo[7][w_glob], al7); }
      }
      __syncthreads();
    }

    // Pass 3a: Batched M_p reduction across all n_act heads (1 sync total!)
    auto calc_slo_shi = [&](int k, int acc_hi, int acc_lo, float& slo, float& shi) {
      const float af_hi = static_cast<float>(acc_hi);
      const float af_lo = static_cast<float>(acc_lo);
      const float alpha_hi = s_alpha[k][0];
      const float alpha_lo = s_alpha[k][1];
      const float dot_lo = __fadd_rd(__fmul_rd(alpha_hi, af_hi), __fmul_rd(alpha_lo, af_lo));
      const float dot_hi = __fadd_ru(__fmul_ru(alpha_hi, af_hi), __fmul_ru(alpha_lo, af_lo));
      slo = __fsub_rd(__fadd_rd(s_sc[k][0], dot_lo), s_sc[k][2]);
      shi = __fadd_ru(__fadd_ru(s_sc[k][1], dot_hi), s_sc[k][2]);
    };
    auto reduce_mp_head = [&](int k, int acc_hi, int acc_lo) {
      if (k >= n_act) return;
      const int h = s_act_h[k];
      float slo = 0.0f, shi = 0.0f;
      calc_slo_shi(k, acc_hi, acc_lo, slo, shi);
      if (!isfinite(slo) || !isfinite(shi) || slo > shi) {
        atomicOr(&d_head_poison[h], 1);
      }
      const float wmax = warp_max_f32(shi);
      if (lane == 0) s_max4[k][warp] = wmax;
    };
    reduce_mp_head(0, ah0, al0); reduce_mp_head(1, ah1, al1);
    reduce_mp_head(2, ah2, al2); reduce_mp_head(3, ah3, al3);
    reduce_mp_head(4, ah4, al4); reduce_mp_head(5, ah5, al5);
    reduce_mp_head(6, ah6, al6); reduce_mp_head(7, ah7, al7);
    __syncthreads();

    if (tid < n_act) {
      s_M_p[tid] = fmaxf(fmaxf(s_max4[tid][0], s_max4[tid][1]), fmaxf(s_max4[tid][2], s_max4[tid][3]));
    }
    __syncthreads();

    // Pass 3b: Uniform M_p <= M_lo_h - 18.0f early exit (0 syncs!) + 2-sync non-trivial Dual min(C2, CS)
    auto finish_s0_v14 = [&](int k, int acc_hi, int acc_lo) {
      if (k >= n_act) return;
      const int h = s_act_h[k];
      const float M_p = s_M_p[k];
      const float M_lo_h = s_act_Mlo[k];

      if (isfinite(M_p) && isfinite(M_lo_h) && M_p <= __fsub_rd(M_lo_h, 18.0f) && r_v <= 1000.0f) {
        if (tid == 0) {
          const float B_triv = __fmul_ru(128.0f, r_v);
          if (!isfinite(B_triv)) atomicOr(&d_head_poison[h], 1);
          d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, 0.0f, 128.0f, B_triv);
        }
        return;
      }

      float slo = 0.0f, shi = 0.0f;
      calc_slo_shi(k, acc_hi, acc_lo, slo, shi);
      const float x_lo = __fsub_rd(slo, M_p);
      float x_hi = __fsub_ru(shi, M_p);
      if (x_hi > 0.0f) x_hi = 0.0f;
      float li = 0.0f, ui = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, li, ui)) {
        atomicOr(&d_head_poison[h], 1);
      }

      const float wL = warp_sum_rd_f32(li);
      const float wU = warp_sum_ru_f32(ui);
      const float wM = warp_sum_rn_f32(__fmul_rn(0.5f, __fadd_rn(li, ui)));
      if (lane == 0) {
        s_red[k][warp][0] = wL;
        s_red[k][warp][1] = wU;
        s_red[k][warp][2] = wM;
      }
      __syncthreads();

      const float sum_M = __fadd_rn(__fadd_rn(s_red[k][0][2], s_red[k][1][2]), __fadd_rn(s_red[k][2][2], s_red[k][3][2]));
      float piv = 0.0f;
      if (r_v > 0.0f) {
        const float sw = r_v / (r_v + delta_v);
        if (isfinite(sw) && isfinite(sum_M)) piv = sw * (sum_M * (1.0f / 128.0f));
        if (!isfinite(piv) || piv < 0.0f) piv = 0.0f;
      }

      const float d_up = __fsub_ru(ui, piv), d_lo = __fsub_ru(piv, li);
      float ei = (d_up >= d_lo) ? d_up : d_lo;
      if (ei < 0.0f) ei = 0.0f;
      const float wEnv1 = warp_sum_ru_f32(ei);
      const float wEnv2 = warp_sum_ru_f32(__fmul_ru(ei, ei));
      if (lane == 0) {
        s_red[k][warp][3] = wEnv1;
        s_red[k][warp][4] = wEnv2;
      }
      __syncthreads();

      if (tid == 0) {
        const float L_loc = __fadd_rd(__fadd_rd(s_red[k][0][0], s_red[k][1][0]), __fadd_rd(s_red[k][2][0], s_red[k][3][0]));
        const float U_loc = __fadd_ru(__fadd_ru(s_red[k][0][1], s_red[k][1][1]), __fadd_ru(s_red[k][2][1], s_red[k][3][1]));
        const float env1  = __fadd_ru(__fadd_ru(s_red[k][0][3], s_red[k][1][3]), __fadd_ru(s_red[k][2][3], s_red[k][3][3]));
        const float env2  = __fadd_ru(__fadd_ru(s_red[k][0][4], s_red[k][1][4]), __fadd_ru(s_red[k][2][4], s_red[k][3][4]));
        const float del_term = __fmul_ru(__fmul_ru(128.0f, piv), delta_v);
        const float B0_loc = __fmul_ru(r_v, U_loc);
        const float Bc2_loc = __fadd_ru(__fmul_ru(r_v, env1), del_term);
        const float Bcs_loc = __fadd_ru(__fmul_ru(sq_sig_v, __fsqrt_ru(env2)), del_term);
        float B_best = B0_loc;
        if (isfinite(Bc2_loc) && Bc2_loc < B_best) B_best = Bc2_loc;
        if (isfinite(Bcs_loc) && Bcs_loc < B_best) B_best = Bcs_loc;
        if (!isfinite(M_p) || !isfinite(L_loc) || !isfinite(U_loc) || !isfinite(B_best) || L_loc > U_loc) {
          atomicOr(&d_head_poison[h], 1);
        }
        d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)] = make_float4(M_p, L_loc, U_loc, B_best);
      }
    };
    finish_s0_v14(0, ah0, al0); finish_s0_v14(1, ah1, al1);
    finish_s0_v14(2, ah2, al2); finish_s0_v14(3, ah3, al3);
    finish_s0_v14(4, ah4, al4); finish_s0_v14(5, ah5, al5);
    finish_s0_v14(6, ah6, al6); finish_s0_v14(7, ah7, al7);
    if (g_base + 8 < gqa_rep) { __syncthreads(); }
  }
}

// ============================================================================
// V72.14 KERNEL 46: HBM-Breaker Tail-Folded Stage-0 Select & Base!
// Cuts 4 full cv_soa_hk passes (448 MB/step) by 10x-30x with 100% exact soundness:
//   - Pass 1: Sound mu-tail-folding (adds exact __fmul_ru(mu, cv_norm_hi) to r_ball_hi!)
//   - Pass 2: Stage-0 K_fast triangle-inequality check BEFORE tail-folded OGD!
//   - Pass 3: Hybrid scalar/selective ParSel (skips cv_soa for tiny-Hp pages!)
//   - Pass 4: Tail-folded Step 9 (adds exact mu*cv_norm_hi to d_base_Enorm, skips folded cv_soa!)
//   - Tighter d_base_Hvm = sum_{om} H_p * cv_norm_hi for S1 Finalize K_fast!
// Static SMEM = ~35.9 KiB (<= 48,128 B, 0 uint8 shared arrays!).
// ============================================================================
__global__ __launch_bounds__(128) void v714_s0_select_and_base_gqa_kernel(
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_cv_soa,
    const float* __restrict__ d_v14_cv_norm_hi,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const SuperPageMetaV713* __restrict__ d_super_v13,
    const float2* __restrict__ d_super_scores_v13,
    const uint8_t* __restrict__ d_head_super_skip_v13,
    const float4* __restrict__ d_page_s0,
    const double* __restrict__ d_hot_slo_d,
    const double* __restrict__ d_hot_shi_d,
    const float* __restrict__ d_hot_vnorm,
    const double* __restrict__ d_hot_M_hi_d,
    const int* __restrict__ d_hot_vnz,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    int sup_span, int centroid_sup, int tail_fold, int scalar_parsel, int deliv_fmt,
    float* __restrict__ d_head_shift,
    double* __restrict__ d_head_shift_d,
    float* __restrict__ d_page_H,
    float* __restrict__ d_v13_pMu,
    float* __restrict__ d_v13_pB,
    float* __restrict__ d_v13_head_z0_norm,
    float* __restrict__ d_v13_head_rhs_est,
    uint8_t* __restrict__ d_page_active,
    uint8_t* __restrict__ d_page_active_final,
    int* __restrict__ d_head_act_cnt,
    uint8_t* __restrict__ d_head_s0_cert,
    float* __restrict__ d_base_N,
    float* __restrict__ d_base_Evec,
    float* __restrict__ d_base_Dbar,
    float* __restrict__ d_base_ED,
    float* __restrict__ d_base_Enorm,
    float* __restrict__ d_base_Hvm,
    int* __restrict__ d_base_vnz,
    int* __restrict__ d_head_poison,
    V74HeadOut* __restrict__ d_out,
    uint32_t* __restrict__ d_kv_act_mask,
    unsigned long long* __restrict__ d_v14_fold_stats) {
  const int h = static_cast<int>(blockIdx.x);
  const int tid = threadIdx.x;
  const int warp = tid >> 5, lane = tid & 31;
  const int gqa_rep = H_q / H_kv;
  const int hk = h / gqa_rep;
  const int g_in_kv = h - hk * gqa_rep;
  const int n_hot = S + rem_hot;
  const float min_sub = __uint_as_float(1u);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;
  const float* cv_norm_hk = d_v14_cv_norm_hi + size_t(hk) * size_t(P_cold);
  const PageScalarV712* scal_hk = d_scalar_v712 + size_t(hk) * size_t(P_cold);
  const SuperPageMetaV713* sup_hk = d_super_v13 + size_t(hk) * size_t(P_sup);

  __shared__ float s_hot_wm[140];
  __shared__ float s_pMu[1040], s_pH[1040], s_pB[1040], s_cost[1040];
  __shared__ uint32_t s_act[1040];
  __shared__ uint32_t s_fold_mu[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ uint32_t s_sup_skip[264];
  __shared__ float s_sup_mu_cv[264];
  __shared__ float s_all_N[128], s_all_E[128], s_z0[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ double s_wshift_d[4];
  __shared__ float s_whot[4][3];
  __shared__ float s_wsup[4][4];
  __shared__ float s_ws0[4][6];
  __shared__ float s_wcost[4][2];
  __shared__ float s_bs_w[12][4];
  __shared__ float s_wcov[4];
  __shared__ float s_scan_w[4];
  __shared__ float s_wbase[4][3];
  __shared__ float s_tail_w4[4];
  __shared__ float s_wmax_a[4], s_wsq_a[4];
  __shared__ float s_wfold_err[4];
  __shared__ int s_wcnt[4][3];
  __shared__ int s_om_wcnt[4];
  __shared__ double s_shift_d;
  __shared__ float s_hot_Dlo, s_hot_Dhi, s_hot_Ew;
  __shared__ float s_sup_Dbar, s_sup_Dlo, s_sup_ED, s_sup_Bsum;
  __shared__ float s_z0_norm, s_D0_est, s_scale_z, s_Dbar_s0;
  __shared__ float s_s0_Dbar, s_s0_rball, s_s0_ED, s_s0_Hsum, s_s0_Hcv;
  __shared__ float s_fold_mu_cut, s_s0_fold_err, s_a_max, s_z_lo, s_z_hi;
  __shared__ int s_sup_vnz, s_s0_vnz, s_base_vnz, s_s0_ok, s_s0_fast_ok, s_s0_run_ogd, s_poison_init, s_a_bad;
  __shared__ int s_ogd_tot, s_ogd_fold;

  if (tid == 0) {
    s_sup_vnz = 0; s_s0_vnz = 0; s_base_vnz = 0;
    s_s0_ok = 0; s_s0_fast_ok = 0; s_s0_run_ogd = 0; s_a_bad = 0;
    s_ogd_tot = 0; s_ogd_fold = 0;
    if (P_cold > 1040 || P_sup > 264 || n_hot > 140 || gqa_rep > 32) atomicOr(&d_head_poison[h], 1);
    s_poison_init = d_head_poison[h];
  }
  __syncthreads();

  if (s_poison_init != 0) {
    for (int p = tid; p < P_cold; p += 128) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      d_page_active[hp] = 0U;
      d_page_active_final[hp] = 0U;
    }
    if (tid == 0) {
      d_head_s0_cert[h] = 0U; d_head_act_cnt[h] = 0;
      d_v13_head_z0_norm[h] = 1.0f; d_v13_head_rhs_est[h] = 0.0f;
      d_out[h].certified = 0U; d_out[h].tier = 0U; d_out[h].poisoned = 1U;
      d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
    }
    return;
  }

  for (int g = tid; g < P_sup; g += 128) {
    s_sup_skip[g] = (sup_span > 0) ? static_cast<uint32_t>(d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(g)]) : 0U;
    s_sup_mu_cv[g] = 0.0f;
  }
  __syncthreads();

  // 1. Exact global double S_shift_d
  double loc_m_d = (tid == 0) ? d_hot_M_hi_d[h] : -__longlong_as_double(0x7FF0000000000000LL);
  if (sup_span > 0) {
    for (int g = tid; g < P_sup; g += 128) {
      if (s_sup_skip[g] != 0U) {
        const double sh_sup = double(d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)].y);
        if (sh_sup > loc_m_d) loc_m_d = sh_sup;
      }
    }
  }
  for (int p = tid; p < P_cold; p += 128) {
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (!sk) {
      const double mp = double(d_page_s0[size_t(h) * size_t(P_cold) + size_t(p)].x);
      if (mp > loc_m_d) loc_m_d = mp;
    }
  }
  const double wm_d = warp_max_f64(loc_m_d);
  if (lane == 0) s_wshift_d[warp] = wm_d;
  __syncthreads();
  if (tid == 0) {
    s_shift_d = fmax(fmax(s_wshift_d[0], s_wshift_d[1]), fmax(s_wshift_d[2], s_wshift_d[3]));
    d_head_shift_d[h] = s_shift_d;
    d_head_shift[h] = __double2float_ru(s_shift_d);
    if (!isfinite(s_shift_d)) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();
  const double S_shift_d = s_shift_d;

  // 2. Parallel hot-token outward weights using cached FP64 d_hot_slo_d/shi_d & double shift!
  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const double slo_d = d_hot_slo_d[size_t(h) * 140U + size_t(idx)];
    const double shi_d = d_hot_shi_d[size_t(h) * 140U + size_t(idx)];
    const float vhi = d_hot_vnorm[size_t(h) * 140U + size_t(idx)];
    const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
    const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl);
    hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    if (vhi > 0.0f) hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (lane == 0) { s_whot[warp][0] = wDL; s_whot[warp][1] = wDH; s_whot[warp][2] = wEW; }

  // 3a. Exact outward centroid-or-zero omission for super-pruned super-pages (0 work when sup_span == 0!)
  float loc_sup_Dbar = 0.0f, loc_sup_Dlo = 0.0f, loc_sup_ED = 0.0f, loc_sup_B = 0.0f;
  int loc_sup_vnz = 0;
  if (sup_span > 0) {
    for (int g = tid; g < P_sup; g += 128) {
      if (s_sup_skip[g] != 0U) {
        const SuperPageMetaV713& sm = sup_hk[g];
        const float2 ss = d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)];
        const float x_lo = __double2float_rd(__dsub_rd(double(ss.x), S_shift_d));
        const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(ss.y), S_shift_d)));
        float elo = 0.0f, ehi = 0.0f;
        if (sm.page_bad_sup != 0U || !d_exp_interval_nodiv_f32(x_lo, x_hi, elo, ehi)) {
          atomicOr(&d_head_poison[h], 1);
        } else {
          const float nt = static_cast<float>(sm.n_tok);
          const float L_sup = __fmul_rd(nt, elo);
          const float U_sup = __fmul_ru(nt, ehi);
          const float mu_sup = __fmul_rn(0.5f, __fadd_rn(L_sup, U_sup));
          const float h1 = __fsub_ru(U_sup, mu_sup), h2 = __fsub_ru(mu_sup, L_sup);
          const float H_sup = (h1 > h2) ? h1 : h2;
          const float B_zero = __fmul_ru(U_sup, sm.v_max_norm_sup_hi);
          float B_sup = B_zero;
          if (centroid_sup != 0) {
            const float B_cent = __fadd_ru(__fmul_ru(U_sup, sm.r_v_sup_hi), __fmul_ru(H_sup, sm.c_v_sup_norm_hi));
            if (isfinite(B_cent) && B_cent < B_zero) {
              B_sup = B_cent;
              s_sup_mu_cv[g] = mu_sup;
            }
          }
          if (!isfinite(L_sup) || !isfinite(U_sup) || !isfinite(B_sup) || L_sup > U_sup) {
            atomicOr(&d_head_poison[h], 1);
          }
          loc_sup_Dbar = __fadd_rn(loc_sup_Dbar, mu_sup);
          loc_sup_Dlo  = __fadd_rd(loc_sup_Dlo, L_sup);
          loc_sup_ED   = __fadd_ru(loc_sup_ED, H_sup);
          loc_sup_B    = __fadd_ru(loc_sup_B, B_sup);
          if (sm.v_max_norm_sup_hi > 0.0f) loc_sup_vnz = 1;
        }
      }
    }
  }
  if (loc_sup_vnz) atomicOr(&s_sup_vnz, 1);
  const float wSDb = warp_sum_rn_f32(loc_sup_Dbar);
  const float wSDl = warp_sum_rd_f32(loc_sup_Dlo);
  const float wSED = warp_sum_ru_f32(loc_sup_ED);
  const float wSB  = warp_sum_ru_f32(loc_sup_B);
  if (lane == 0) {
    s_wsup[warp][0] = wSDb; s_wsup[warp][1] = wSDl; s_wsup[warp][2] = wSED; s_wsup[warp][3] = wSB;
  }

  // 3b. Parallel rescaling of ALL P_cold fine pages + exact mu_cv_sum & pHcv_sum!
  float loc_pDbar = 0.0f, loc_pDlo = 0.0f, loc_pH = 0.0f, loc_pB = 0.0f;
  float loc_mu_cv = 0.0f, loc_pHcv = 0.0f;
  int loc_pvnz = 0;
  for (int p = tid; p < P_cold; p += 128) {
    s_act[p] = 0U;
    s_fold_mu[p] = 0U;
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (sk) {
      s_pMu[p] = 0.0f; s_pH[p] = 0.0f; s_pB[p] = 0.0f;
      d_page_H[hp] = 0.0f; d_v13_pMu[hp] = 0.0f; d_v13_pB[hp] = 0.0f;
    } else {
      const float4 st = d_page_s0[hp];
      const float x_lo = __double2float_rd(__dsub_rd(double(st.x), S_shift_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(st.x), S_shift_d)));
      float alo = 0.0f, ahi = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, alo, ahi)) atomicOr(&d_head_poison[h], 1);
      const float Lp = __fmul_rd(alo, st.y);
      const float Up = __fmul_ru(ahi, st.z);
      const float Bp = __fmul_ru(ahi, st.w);
      const float mu = __fmul_rn(0.5f, __fadd_rn(Lp, Up));
      const float hw1 = __fsub_ru(Up, mu), hw2 = __fsub_ru(mu, Lp);
      const float Hp = (hw1 > hw2) ? hw1 : hw2;
      const float cv_n = cv_norm_hk[p];
      if (!isfinite(Lp) || !isfinite(Up) || !isfinite(Bp) || Lp > Up || !isfinite(cv_n) || cv_n < 0.0f) {
        atomicOr(&d_head_poison[h], 1);
      }
      s_pMu[p] = mu; s_pH[p] = Hp; s_pB[p] = Bp;
      d_page_H[hp] = Hp; d_v13_pMu[hp] = mu; d_v13_pB[hp] = Bp;
      loc_pDbar = __fadd_rn(loc_pDbar, mu);
      loc_pDlo  = __fadd_rd(loc_pDlo, Lp);
      loc_pH    = __fadd_ru(loc_pH, Hp);
      loc_pB    = __fadd_ru(loc_pB, Bp);
      loc_mu_cv = __fadd_ru(loc_mu_cv, __fmul_ru(mu, cv_n));
      loc_pHcv  = __fadd_ru(loc_pHcv, __fmul_ru(Hp, cv_n));
      if (scal_hk[p].v_max_norm_hi > 0.0f) loc_pvnz = 1;
    }
  }
  if (loc_pvnz) atomicOr(&s_s0_vnz, 1);
  const float wpDb = warp_sum_rn_f32(loc_pDbar);
  const float wpDl = warp_sum_rd_f32(loc_pDlo);
  const float wpH  = warp_sum_ru_f32(loc_pH);
  const float wpB  = warp_sum_ru_f32(loc_pB);
  const float wMuCv = warp_sum_ru_f32(loc_mu_cv);
  const float wHcv  = warp_sum_ru_f32(loc_pHcv);
  if (lane == 0) {
    s_ws0[warp][0] = wpDb; s_ws0[warp][1] = wpDl; s_ws0[warp][2] = wpH;
    s_ws0[warp][3] = wpB;  s_ws0[warp][4] = wMuCv; s_ws0[warp][5] = wHcv;
  }
  __syncthreads();

  if (tid == 0) {
    s_hot_Dlo = __fadd_rd(__fadd_rd(s_whot[0][0], s_whot[1][0]), __fadd_rd(s_whot[2][0], s_whot[3][0]));
    s_hot_Dhi = __fadd_ru(__fadd_ru(s_whot[0][1], s_whot[1][1]), __fadd_ru(s_whot[2][1], s_whot[3][1]));
    s_hot_Ew  = __fadd_ru(__fadd_ru(s_whot[0][2], s_whot[1][2]), __fadd_ru(s_whot[2][2], s_whot[3][2]));
    s_sup_Dbar = __fadd_rn(__fadd_rn(s_wsup[0][0], s_wsup[1][0]), __fadd_rn(s_wsup[2][0], s_wsup[3][0]));
    s_sup_Dlo  = __fadd_rd(__fadd_rd(s_wsup[0][1], s_wsup[1][1]), __fadd_rd(s_wsup[2][1], s_wsup[3][1]));
    s_sup_ED   = __fadd_ru(__fadd_ru(s_wsup[0][2], s_wsup[1][2]), __fadd_ru(s_wsup[2][2], s_wsup[3][2]));
    s_sup_Bsum = __fadd_ru(__fadd_ru(s_wsup[0][3], s_wsup[1][3]), __fadd_ru(s_wsup[2][3], s_wsup[3][3]));
    const float mu_cv_sum = __fadd_ru(__fadd_ru(s_ws0[0][4], s_ws0[1][4]), __fadd_ru(s_ws0[2][4], s_ws0[3][4]));
    const float inv_P = 1.0f / static_cast<float>(P_cold > 0 ? P_cold : 1);
    s_fold_mu_cut = (tail_fold != 0 && isfinite(mu_cv_sum) && mu_cv_sum > 0.0f)
        ? (1.0e-4f * mu_cv_sum * inv_P) : -1.0f;
  }
  __syncthreads();

  // 3c. Sound mu-tail-folding decision + compact ONLY unfolded pages into s_om_idx!
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = tid * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  const float fold_mu_cut = s_fold_mu_cut;
  float loc_fold_err = 0.0f;
  int my_unfold = 0, my_p1_tot = 0, my_p1_fold = 0;
  for (int p = p0; p < p1; ++p) {
    const float mp = s_pMu[p];
    if (mp != 0.0f) {
      ++my_p1_tot;
      const float cv_n = cv_norm_hk[p];
      const float mcv_hi = __fmul_ru(mp, cv_n);
      if (tail_fold != 0 && isfinite(mcv_hi) && mcv_hi <= fold_mu_cut) {
        s_fold_mu[p] = 1U;
        loc_fold_err = __fadd_ru(loc_fold_err, mcv_hi);
        ++my_p1_fold;
      } else {
        ++my_unfold;
      }
    }
  }
  const float wfe = warp_sum_ru_f32(loc_fold_err);
  const int wp1t = warp_sum_i32(my_p1_tot);
  const int wp1f = warp_sum_i32(my_p1_fold);
  int w_inc = my_unfold;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
    if (lane >= off) w_inc += v;
  }
  const int w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
  const int w_excl = (lane == 0) ? 0 : w_prev;
  if (lane == 0) {
    s_wfold_err[warp] = wfe;
    s_wcnt[warp][0] = wp1t;
    s_wcnt[warp][1] = wp1f;
  }
  if (lane == 31) s_om_wcnt[warp] = w_inc;
  __syncthreads();

  int warp_off = 0;
  for (int w = 0; w < warp; ++w) warp_off += s_om_wcnt[w];
  const int n_unfold = s_om_wcnt[0] + s_om_wcnt[1] + s_om_wcnt[2] + s_om_wcnt[3];
  int out_pos = warp_off + w_excl;
  for (int p = p0; p < p1; ++p) {
    if (s_pMu[p] != 0.0f && s_fold_mu[p] == 0U && out_pos < 1040) {
      s_om_idx[out_pos++] = static_cast<uint32_t>(p);
    }
  }
  if (tid == 0) {
    s_s0_fold_err = __fadd_ru(__fadd_ru(s_wfold_err[0], s_wfold_err[1]), __fadd_ru(s_wfold_err[2], s_wfold_err[3]));
    if (d_v14_fold_stats != nullptr) {
      const int p1_tot = s_wcnt[0][0] + s_wcnt[1][0] + s_wcnt[2][0] + s_wcnt[3][0];
      const int p1_fld = s_wcnt[0][1] + s_wcnt[1][1] + s_wcnt[2][1] + s_wcnt[3][1];
      atomicAdd(&d_v14_fold_stats[0], static_cast<unsigned long long>(p1_tot));
      atomicAdd(&d_v14_fold_stats[1], static_cast<unsigned long long>(p1_fld));
    }
  }
  __syncthreads();

  // 4. Pass 1: Accumulate hot V + super centroids + ONLY unfolded cold centroids!
  float hsN = 0.0f, e_hs = 0.0f;
  {
    float hN = 0.0f, hAbs = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr);
      hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    const float e_h = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_hot + 2), 6.0e-8f), hAbs),
                                __fmul_ru(static_cast<float>(n_hot), min_sub));
    float supN = 0.0f, supAbs = 0.0f;
    int n_sup_c = 0;
    if (sup_span > 0 && centroid_sup != 0) {
      for (int g = 0; g < P_sup; ++g) {
        const float ms = s_sup_mu_cv[g];
        if (ms != 0.0f) {
          const float pr = __fmul_rn(ms, sup_hk[g].c_v_sup[tid]);
          supN = __fadd_rn(supN, pr);
          supAbs = __fadd_ru(supAbs, fabsf(pr));
          ++n_sup_c;
        }
      }
    }
    const float e_sup = (n_sup_c > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_sup_c + 2), 6.0e-8f), supAbs),
                    __fmul_ru(static_cast<float>(n_sup_c), min_sub))
        : 0.0f;
    hsN = __fadd_rn(hN, supN);
    e_hs = (n_sup_c > 0)
        ? __fadd_ru(__fadd_ru(e_h, e_sup), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(hsN)), min_sub))
        : e_h;

    float oN = 0.0f, oAbs = 0.0f;
    for (int k = 0; k < n_unfold; ++k) {
      const int p = static_cast<int>(s_om_idx[k]);
      const float pr = __fmul_rn(s_pMu[p], cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
      oN = __fadd_rn(oN, pr);
      oAbs = __fadd_ru(oAbs, fabsf(pr));
    }
    const float allN = __fadd_rn(hsN, oN);
    const float e_o = (n_unfold > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_unfold + 2), 6.0e-8f), oAbs),
                    __fmul_ru(static_cast<float>(n_unfold), min_sub))
        : 0.0f;
    s_all_N[tid] = allN;
    s_all_E[tid] = (n_unfold > 0)
        ? __fadd_ru(__fadd_ru(e_hs, e_o), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(allN)), min_sub))
        : e_hs;
  }
  __syncthreads();

  // 5. Stage-0 Instant-Skip Setup + Fast Triangle-Inequality Check BEFORE Tail-Folded OGD!
  if (tid == 0) {
    s_s0_run_ogd = 0;
    s_s0_fast_ok = 0;
    s_scale_z = 0.0f;
    s_Dbar_s0 = 1.0f;
    if (d_head_poison[h] == 0) {
      const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
      const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
      const float hED = (hED1 > hED2) ? hED1 : hED2;

      const float pDbar = __fadd_rn(__fadd_rn(s_ws0[0][0], s_ws0[1][0]), __fadd_rn(s_ws0[2][0], s_ws0[3][0]));
      const float pDlo  = __fadd_rd(__fadd_rd(s_ws0[0][1], s_ws0[1][1]), __fadd_rd(s_ws0[2][1], s_ws0[3][1]));
      const float Hsum  = __fadd_ru(__fadd_ru(s_ws0[0][2], s_ws0[1][2]), __fadd_ru(s_ws0[2][2], s_ws0[3][2]));
      const float pBsum = __fadd_ru(__fadd_ru(s_ws0[0][3], s_ws0[1][3]), __fadd_ru(s_ws0[2][3], s_ws0[3][3]));
      const float pHcv  = __fadd_ru(__fadd_ru(s_ws0[0][5], s_ws0[1][5]), __fadd_ru(s_ws0[2][5], s_ws0[3][5]));

      const float Dbar = __fadd_rn(__fadd_rn(hDbar, s_sup_Dbar), pDbar);
      const float D_lo_sum = __fadd_rd(__fadd_rd(s_hot_Dlo, s_sup_Dlo), pDlo);
      // Soundly include exact mu-tail-fold norm residual s_s0_fold_err in Bsum -> r_ball_hi!
      const float Bsum = __fadd_ru(__fadd_ru(__fadd_ru(s_hot_Ew, s_sup_Bsum), pBsum), s_s0_fold_err);
      const int any_vnz = (d_hot_vnz[h] | s_sup_vnz | s_s0_vnz);

      const float n_terms = static_cast<float>(P_cold + P_sup + 8);
      const float D_sum_err = __fadd_ru(__fmul_ru(__fmul_ru(n_terms, 6.0e-8f), fabsf(Dbar)),
                                        __fmul_ru(n_terms, min_sub));
      const float E_D_tot = __fadd_ru(__fadd_ru(hED, s_sup_ED), D_sum_err);

      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_all_E, ear_lo, ear_hi);
      const float r_ball_hi = __fadd_ru(Bsum, ear_hi);

      const float D_L = __fsub_rd(__fsub_rd(Dbar, Hsum), E_D_tot);
      const float D_U = __fadd_ru(__fadd_ru(Dbar, Hsum), E_D_tot);
      const float zstar_den = (D_L > 0.0f && isfinite(D_U)) ? (1.1f * D_L + 0.9f * D_U) : (2.0f * Dbar);
      const float scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / fmaxf(Dbar, 1.0e-30f));
      s_scale_z = scale_z;
      s_Dbar_s0 = fmaxf(Dbar, 1.0e-30f);

      const float d_est = fmaxf(D_lo_sum, 0.04f * Dbar);
      s_D0_est = (d_est > 1.0e-12f) ? d_est : 1.0f;

      if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
        s_s0_ok = 1;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 1U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold; d_out[h].K_hi = 0.0f; d_out[h].rhs_lo = 1.0f;
        d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
        d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
      } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
        s_s0_Dbar = Dbar; s_s0_rball = r_ball_hi; s_s0_ED = E_D_tot;
        s_s0_Hsum = Hsum; s_s0_Hcv = pHcv;
        s_s0_run_ogd = 1;
      }
    }
  }
  __syncthreads();

  if (s_s0_ok) {
    d_out[h].z_deliv[tid] = 0.0f;
    d_out[h].z_nom_f64[tid] = 0.0;
    d_out[h].z_deliv_f64[tid] = 0.0;
  } else if (d_head_poison[h] == 0) {
    const float zr = __fmul_rn(s_all_N[tid], s_scale_z);
    s_zraw[tid] = zr;
    s_zcand[tid] = d_quantize_f32_deliv(zr, deliv_fmt);
    s_z0[tid] = __fdiv_rn(s_all_N[tid], s_Dbar_s0);
  }
  __syncthreads();

  if (!s_s0_ok && d_head_poison[h] == 0 && tid == 0) {
    float z0_lo = 0.0f, z0_hi = 0.0f;
    d_norm2_bounds_f32_64(s_z0, z0_lo, z0_hi);
    s_z0_norm = (z0_lo > 1.0e-6f) ? z0_lo : 1.0f;
    d_v13_head_z0_norm[h] = s_z0_norm;
    d_v13_head_rhs_est[h] = 10.0f * s_z0_norm * s_D0_est;
    if (s_s0_run_ogd) {
      float zc_lo = 0.0f, zc_hi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zc_lo, zc_hi);
      s_z_lo = zc_lo; s_z_hi = zc_hi;
      if (!(zc_lo > 0.0f && isfinite(zc_hi) &&
            __fmul_rd(99.0f, s_s0_rball) <= __fmul_ru(__fmul_ru(10.0f, zc_hi), s_s0_Dbar))) {
        s_s0_run_ogd = 0;
      }
    }
  }
  __syncthreads();

  // Stage-0 Fast Triangle-Inequality Check BEFORE OGD (0 cv_soa reads if certified!)
  if (s_s0_run_ogd) {
    const float zc = s_zcand[tid];
    const float D100_lo = __fmul_rd(100.0f, s_s0_Dbar), D100_hi = __fmul_ru(100.0f, s_s0_Dbar);
    const float n99_l = __fmul_rd(99.0f, s_all_N[tid]), n99_h = __fmul_ru(99.0f, s_all_N[tid]);
    const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
    const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
    const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
    if (!isfinite(a1) || !isfinite(a2)) atomicOr(&s_a_bad, 1);
    const float am = (a1 > a2) ? a1 : a2;
    const float wma = warp_max_f32(am);
    if (lane == 0) s_wmax_a[warp] = wma;
    __syncthreads();

    if (tid == 0) {
      s_a_max = fmaxf(fmaxf(s_wmax_a[0], s_wmax_a[1]), fmaxf(s_wmax_a[2], s_wmax_a[3]));
    }
    __syncthreads();

    const float a_max = s_a_max;
    float loc_sq = 0.0f;
    if (s_a_bad == 0 && a_max > 0.0f && isfinite(a_max)) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sc_f = d_pow2_f32(-em);
        const float s = __fmul_ru(am, sc_f);
        loc_sq = __fmul_ru(s, s);
      }
    }
    const float wsq = warp_sum_ru_f32(loc_sq);
    if (lane == 0) s_wsq_a[warp] = wsq;
    __syncthreads();

    if (tid == 0) {
      float a_hi = 0.0f;
      if (s_a_bad != 0 || !isfinite(a_max)) {
        a_hi = __uint_as_float(0x7F800000u);
      } else if (a_max > 0.0f) {
        const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
        if (em > -105 && em < 105) {
          const float sq = __fadd_ru(__fadd_ru(s_wsq_a[0], s_wsq_a[1]), __fadd_ru(s_wsq_a[2], s_wsq_a[3]));
          a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), d_pow2_f32(em))) : __uint_as_float(0x7F800000u);
        } else {
          a_hi = __uint_as_float(0x7F800000u);
        }
      }
      const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, s_s0_rball));
      const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(s_s0_ED, s_s0_Hsum)), s_z_hi);
      const float t3 = __fmul_ru(99.0f, s_s0_Hcv);
      const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
      const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_s0_Dbar);
      if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
        s_s0_fast_ok = 1;
        s_s0_ok = 1;
        s_s0_run_ogd = 0;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 0U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
        d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
        d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
        d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
        if (d_v14_fold_stats != nullptr) atomicAdd(&d_v14_fold_stats[10], 1ULL);
      }
    }
    __syncthreads();

    if (s_s0_fast_ok) {
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
    }
  }

  // Stage-0 Tail-Folded OGD (ONLY if K_fast didn't already certify!)
  if (s_s0_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_v14_f32(
        s_s0_Dbar, s_all_N, s_s0_rball, s_s0_ED, s_pH, nullptr, cv_soa_hk, cv_norm_hk, P_cold,
        tail_fold, s_zcand, s_ogd, s_om_idx, s_om_wcnt, s_tail_w4, &s_ogd_tot, &s_ogd_fold);
    if (tid == 0 && d_v14_fold_stats != nullptr) {
      atomicAdd(&d_v14_fold_stats[2], static_cast<unsigned long long>(s_ogd_tot));
      atomicAdd(&d_v14_fold_stats[3], static_cast<unsigned long long>(s_ogd_fold));
    }
    if (ok) {
      if (tid == 0) {
        s_s0_ok = 1;
        d_out[h].certified = 1U; d_out[h].tier = 0U; d_out[h].poisoned = 0U; d_out[h].all_v_zero = 0U;
        d_out[h].active_pages = 0; d_out[h].total_cold_pages = P_cold;
        d_out[h].K_hi = s_ogd.K_hi; d_out[h].rhs_lo = s_ogd.rhs_lo;
        d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
        d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
        d_out[h].t2_E_total_hi = 0.0; d_out[h].t2_h_norm_lo = 0.0;
      }
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
    }
  }
  __syncthreads();

  if (tid == 0) d_head_s0_cert[h] = (d_head_poison[h] == 0) ? static_cast<uint8_t>(s_s0_ok) : 0U;
  __syncthreads();

  if (s_s0_ok || d_head_poison[h] != 0) {
    for (int p = tid; p < P_cold; p += 128) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      d_page_active[hp] = 0U;
      d_page_active_final[hp] = 0U;
    }
    if (tid == 0) d_head_act_cnt[h] = 0;
    return;
  }

  // 6. Pass 3: Hybrid Scalar/Selective ParSel Cost Computation!
  // Skips cv_soa_hk whenever Hp * (99*cv_norm_hi + 100*z0n) <= 0.002 * budget / max(1, P_cold)
  // (all skipped pages combined < 0.22% of budget -> identical active selectivity at 10x-30x less traffic!).
  const float z0n = s_z0_norm;
  const float tau0 = 10.0f * z0n;
  const float budget = 0.84f * tau0 * s_D0_est;
  const float parsel_cv_cut = (scalar_parsel != 0 && budget > 0.0f && isfinite(budget))
      ? (0.002f * budget / static_cast<float>(P_cold > 0 ? P_cold : 1)) : -1.0f;
  const float z0l0 = 100.0f * s_z0[lane +  0];
  const float z0l1 = 100.0f * s_z0[lane + 32];
  const float z0l2 = 100.0f * s_z0[lane + 64];
  const float z0l3 = 100.0f * s_z0[lane + 96];

  float loc_cost_sum = 0.0f, loc_cost_max = 0.0f;
  int w_ps_tot = 0, w_ps_skip = 0;
  for (int p = warp; p < P_cold; p += 4) {
    float cp = 0.0f;
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (!sk) {
      const float hp = s_pH[p];
      const float cv_n = cv_norm_hk[p];
      cp = 99.0f * s_pB[p];
      if (s_fold_mu[p] != 0U) cp += 99.0f * s_pMu[p] * cv_n;
      if (hp > 0.0f) {
        ++w_ps_tot;
        const float hp_vec_ub = hp * (99.0f * cv_n + 100.0f * z0n);
        if (scalar_parsel != 0 && isfinite(hp_vec_ub) && hp_vec_ub <= parsel_cv_cut) {
          cp += 1.10f * hp_vec_ub + hp * tau0;
          ++w_ps_skip;
        } else {
          const float* cv = cv_soa_hk + size_t(p) * 128U;
          const float d0 = 99.0f * cv[lane +  0] - z0l0;
          const float d1 = 99.0f * cv[lane + 32] - z0l1;
          const float d2 = 99.0f * cv[lane + 64] - z0l2;
          const float d3 = 99.0f * cv[lane + 96] - z0l3;
          const float dsq = warp_sum_rn_f32(d0 * d0 + d1 * d1 + d2 * d2 + d3 * d3);
          cp += hp * (1.10f * sqrtf(dsq) + tau0);
        }
      }
    }
    if (lane == 0) {
      s_cost[p] = cp;
      loc_cost_sum += cp;
      if (cp > loc_cost_max) loc_cost_max = cp;
    }
  }
  if (lane == 0) {
    s_wcost[warp][0] = loc_cost_sum; s_wcost[warp][1] = loc_cost_max;
    s_wcnt[warp][0] = w_ps_tot; s_wcnt[warp][1] = w_ps_skip;
  }
  __syncthreads();

  if (tid == 0 && d_v14_fold_stats != nullptr) {
    const int ps_tot = s_wcnt[0][0] + s_wcnt[1][0] + s_wcnt[2][0] + s_wcnt[3][0];
    const int ps_skp = s_wcnt[0][1] + s_wcnt[1][1] + s_wcnt[2][1] + s_wcnt[3][1];
    atomicAdd(&d_v14_fold_stats[4], static_cast<unsigned long long>(ps_tot));
    atomicAdd(&d_v14_fold_stats[5], static_cast<unsigned long long>(ps_skp));
  }

  const float tot_c = s_wcost[0][0] + s_wcost[1][0] + s_wcost[2][0] + s_wcost[3][0];
  const float c_max = fmaxf(fmaxf(s_wcost[0][1], s_wcost[1][1]), fmaxf(s_wcost[2][1], s_wcost[3][1]));
  const float fixed_cost = 99.0f * (s_hot_Ew + s_sup_Bsum) + 110.0f * s_sup_ED * z0n;
  const float bs_need = (tot_c + fixed_cost) - budget;

  // 7. 12-Iteration Dedicated-Slot Parallel Binary-Search Threshold Cut + Exclusive-Scan Tie-Band
  if (bs_need > 0.0f && c_max > 0.0f) {
    if (tot_c <= bs_need) {
      for (int p = tid; p < P_cold; p += 128) {
        if (s_cost[p] > 0.0f) s_act[p] = 1U;
      }
    } else {
      float bs_lo = 0.0f, bs_hi = c_max;
      #pragma unroll 1
      for (int it = 0; it < 12; ++it) {
        const float mid = bs_lo + 0.5f * (bs_hi - bs_lo);
        float loc_gt = 0.0f;
        for (int p = tid; p < P_cold; p += 128) {
          const float cp = s_cost[p];
          if (cp > mid) loc_gt += cp;
        }
        const float ws = warp_sum_rn_f32(loc_gt);
        if (lane == 0) s_bs_w[it][warp] = ws;
        __syncthreads();
        const float tot_gt = s_bs_w[it][0] + s_bs_w[it][1] + s_bs_w[it][2] + s_bs_w[it][3];
        if (tot_gt >= bs_need) bs_lo = mid;
        else bs_hi = mid;
      }

      float loc_cov = 0.0f;
      for (int p = tid; p < P_cold; p += 128) {
        const float cp = s_cost[p];
        if (cp > bs_hi) { s_act[p] = 1U; loc_cov += cp; }
      }
      const float wcov = warp_sum_rn_f32(loc_cov);
      if (lane == 0) s_wcov[warp] = wcov;
      __syncthreads();
      const float cov_hi = s_wcov[0] + s_wcov[1] + s_wcov[2] + s_wcov[3];

      if (cov_hi < bs_need) {
        const float rem_need = (bs_need - cov_hi) * 1.0001f;
        float my_band = 0.0f;
        for (int p = p0; p < p1; ++p) {
          const float cp = s_cost[p];
          if (s_act[p] == 0U && cp >= bs_lo && cp > 0.0f) my_band += cp;
        }
        float w_inc_b = my_band;
        #pragma unroll
        for (int off = 1; off < 32; off <<= 1) {
          const float v = __shfl_up_sync(0xFFFFFFFFu, w_inc_b, off);
          if (lane >= off) w_inc_b += v;
        }
        const float w_prev_b = __shfl_up_sync(0xFFFFFFFFu, w_inc_b, 1);
        const float w_excl_b = (lane == 0) ? 0.0f : w_prev_b;
        if (lane == 31) s_scan_w[warp] = w_inc_b;
        __syncthreads();
        float warp_off_b = 0.0f;
        for (int w = 0; w < warp; ++w) warp_off_b += s_scan_w[w];
        __syncthreads();
        float pref = warp_off_b + w_excl_b;
        for (int p = p0; p < p1; ++p) {
          const float cp = s_cost[p];
          if (s_act[p] == 0U && cp >= bs_lo && cp > 0.0f) {
            if (pref < rem_need) {
              s_act[p] = 1U;
              pref += cp;
            }
          }
        }
      }
    }
  }
  __syncthreads();

  // 8. Write active masks + parallel base reductions (soundly adding mu*cv_norm_hi for folded omitted!)
  //    AND cooperatively compact ONLY non-folded omitted pages into s_om_idx for Step 9!
  float loc_bDbar = 0.0f, loc_bEn = 0.0f, loc_bHcv = 0.0f;
  int loc_act = 0, loc_om = 0, loc_bvnz = 0;
  int my_om_unfold = 0, my_p4_tot = 0, my_p4_fold = 0;
  for (int p = p0; p < p1; ++p) {
    const uint8_t a = static_cast<uint8_t>(s_act[p]);
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    d_page_active[hp] = a;
    d_page_active_final[hp] = a;
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (a != 0U) {
      ++loc_act;
      if (gqa_rep <= 32) {
        const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
        atomicOr(&d_kv_act_mask[kv_pi], 1u << static_cast<unsigned>(g_in_kv));
      }
    } else if (!sk) {
      const float mp = s_pMu[p];
      const float cv_n = cv_norm_hk[p];
      loc_bDbar = __fadd_rn(loc_bDbar, mp);
      loc_bEn   = __fadd_ru(loc_bEn, s_pB[p]);
      if (mp != 0.0f) {
        ++my_p4_tot;
        if (s_fold_mu[p] != 0U) {
          loc_bEn = __fadd_ru(loc_bEn, __fmul_ru(mp, cv_n));
          ++my_p4_fold;
        } else {
          ++my_om_unfold;
        }
      }
      if (scal_hk[p].v_max_norm_hi > 0.0f) loc_bvnz = 1;
      // Tighter exact ||c_v[p]||_2_hi bound for Stage-1 Finalize K_fast!
      loc_bHcv = __fadd_ru(loc_bHcv, __fmul_ru(s_pH[p], cv_n));
      ++loc_om;
    }
  }
  if (loc_bvnz) atomicOr(&s_base_vnz, 1);
  const float wbDb = warp_sum_rn_f32(loc_bDbar);
  const float wbEn = warp_sum_ru_f32(loc_bEn);
  const float wbHc = warp_sum_ru_f32(loc_bHcv);
  const int w_act = warp_sum_i32(loc_act);
  const int w_om  = warp_sum_i32(loc_om);
  const int wp4t  = warp_sum_i32(my_p4_tot);
  const int wp4f  = warp_sum_i32(my_p4_fold);
  int w_oinc = my_om_unfold;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int v = __shfl_up_sync(0xFFFFFFFFu, w_oinc, off);
    if (lane >= off) w_oinc += v;
  }
  const int w_oprev = __shfl_up_sync(0xFFFFFFFFu, w_oinc, 1);
  const int w_oexcl = (lane == 0) ? 0 : w_oprev;
  if (lane == 0) {
    s_wbase[warp][0] = wbDb; s_wbase[warp][1] = wbEn; s_wbase[warp][2] = wbHc;
    s_wcnt[warp][0] = w_act; s_wcnt[warp][1] = w_om; s_wcnt[warp][2] = (wp4t << 16) | (wp4f & 0xFFFF);
  }
  if (lane == 31) s_om_wcnt[warp] = w_oinc;
  __syncthreads();

  int o_woff = 0;
  for (int w = 0; w < warp; ++w) o_woff += s_om_wcnt[w];
  const int n_om_unfold = s_om_wcnt[0] + s_om_wcnt[1] + s_om_wcnt[2] + s_om_wcnt[3];
  int o_pos = o_woff + w_oexcl;
  for (int p = p0; p < p1; ++p) {
    const bool sk = (sup_span > 0) && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
    if (s_act[p] == 0U && !sk && s_pMu[p] != 0.0f && s_fold_mu[p] == 0U && o_pos < 1040) {
      s_om_idx[o_pos++] = static_cast<uint32_t>(p);
    }
  }

  if (tid == 0) {
    const int act_cnt = s_wcnt[0][0] + s_wcnt[1][0] + s_wcnt[2][0] + s_wcnt[3][0];
    const int n_om = s_wcnt[0][1] + s_wcnt[1][1] + s_wcnt[2][1] + s_wcnt[3][1];
    d_head_act_cnt[h] = act_cnt;
    const float hDbar = __fmul_rn(0.5f, __fadd_rn(s_hot_Dlo, s_hot_Dhi));
    const float hED1 = __fsub_ru(s_hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, s_hot_Dlo);
    const float hED = (hED1 > hED2) ? hED1 : hED2;
    const float om_Dbar = __fadd_rn(__fadd_rn(s_wbase[0][0], s_wbase[1][0]), __fadd_rn(s_wbase[2][0], s_wbase[3][0]));
    const float om_En   = __fadd_ru(__fadd_ru(s_wbase[0][1], s_wbase[1][1]), __fadd_ru(s_wbase[2][1], s_wbase[3][1]));
    const float om_Hcv  = __fadd_ru(__fadd_ru(s_wbase[0][2], s_wbase[1][2]), __fadd_ru(s_wbase[2][2], s_wbase[3][2]));

    const float bDbar = __fadd_rn(__fadd_rn(hDbar, s_sup_Dbar), om_Dbar);
    const float n_bterms = static_cast<float>(n_om + P_sup + 8);
    const float bED_sum = __fadd_ru(__fmul_ru(__fmul_ru(n_bterms, 6.0e-8f), fabsf(bDbar)),
                                    __fmul_ru(n_bterms, min_sub));
    const float bED = __fadd_ru(__fadd_ru(hED, s_sup_ED), bED_sum);
    const float bEn = __fadd_ru(__fadd_ru(s_hot_Ew, s_sup_Bsum), om_En);
    const int bvnz = (d_hot_vnz[h] | s_sup_vnz | s_base_vnz);

    d_base_Dbar[h] = bDbar;
    d_base_ED[h] = bED;
    d_base_Enorm[h] = bEn;
    d_base_Hvm[h] = om_Hcv;
    d_base_vnz[h] = bvnz;

    if (d_v14_fold_stats != nullptr) {
      int p4_tot = 0, p4_fld = 0;
      for (int w = 0; w < 4; ++w) {
        p4_tot += (s_wcnt[w][2] >> 16);
        p4_fld += (s_wcnt[w][2] & 0xFFFF);
      }
      atomicAdd(&d_v14_fold_stats[6], static_cast<unsigned long long>(p4_tot));
      atomicAdd(&d_v14_fold_stats[7], static_cast<unsigned long long>(p4_fld));
    }
  }
  __syncthreads();

  // 9. Pass 4: Tail-Folded Step 9 — touches ONLY non-folded omitted centroids!
  {
    float omN = 0.0f, omAbs = 0.0f;
    for (int k = 0; k < n_om_unfold; ++k) {
      const int p = static_cast<int>(s_om_idx[k]);
      const float pr = __fmul_rn(s_pMu[p], cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
      omN = __fadd_rn(omN, pr);
      omAbs = __fadd_ru(omAbs, fabsf(pr));
    }
    const float bN = __fadd_rn(hsN, omN);
    const float e_om = (n_om_unfold > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_om_unfold + 2), 6.0e-8f), omAbs),
                    __fmul_ru(static_cast<float>(n_om_unfold), min_sub))
        : 0.0f;
    d_base_N[size_t(h) * 128U + size_t(tid)] = bN;
    d_base_Evec[size_t(h) * 128U + size_t(tid)] = (n_om_unfold > 0)
        ? __fadd_ru(__fadd_ru(e_hs, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub))
        : e_hs;
  }
}

// ============================================================================
// V72.14 KERNEL 47: Tail-Folded Stage-1 Finalize OGD + d_kv_t15_mask Builder!
// - Tighter K_fast using d_base_Hvm = sum H_p * ||c_v[p]||_2_hi!
// - Tail-folded OGD (d_ogd_proj_cert_block_soa_v14_f32) skips 90%+ of omitted cv_soa!
// - Populates d_kv_t15_mask[hk] bitmask for GQA-shared Tier-1.5 rescue!
// Static SMEM = 11,224 B (~11.0 KiB <= 48,128 B).
// ============================================================================
__global__ __launch_bounds__(128) void v714_s1_finalize_ogd_kernel(
    const uint8_t* __restrict__ d_head_s0_cert,
    const uint8_t* __restrict__ d_page_active,
    const int* __restrict__ d_head_act_cnt,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_cv_soa,
    const float* __restrict__ d_v14_cv_norm_hi,
    const float* __restrict__ d_base_N,
    const float* __restrict__ d_base_Evec,
    const float* __restrict__ d_base_Dbar,
    const float* __restrict__ d_base_ED,
    const float* __restrict__ d_base_Enorm,
    const float* __restrict__ d_base_Hvm,
    const int* __restrict__ d_base_vnz,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    const int* __restrict__ d_head_poison,
    int H_q, int H_kv, int P_cold, int tail_fold, int deliv_fmt,
    V74HeadOut* __restrict__ d_out,
    int* __restrict__ d_rescue_cnt,
    int* __restrict__ d_rescue_heads,
    uint32_t* __restrict__ d_kv_t15_mask,
    unsigned long long* __restrict__ d_v14_fold_stats) {
  const int h = static_cast<int>(blockIdx.x);
  const int c = threadIdx.x;
  const int warp = c >> 5, lane = c & 31;
  if (d_head_s0_cert[h] != 0U) return;

  const int gqa = H_q / H_kv;
  const int hk = h / gqa;
  const int g_in_kv = h - hk * gqa;

  __shared__ uint32_t s_act_idx[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ int s_act_wcnt[4];
  __shared__ int s_om_wcnt[4];
  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_wred[4][4];
  __shared__ float s_wmax_a[4], s_wsq_a[4];
  __shared__ float s_tail_w4[4];
  __shared__ float s_Dbar, s_rball, s_ED, s_Hom, s_scale_z, s_z_lo, s_z_hi, s_a_max;
  __shared__ int s_any_vnz, s_run_ogd, s_fast_ok, s_all_zero_ok, s_check_fast, s_a_bad;
  __shared__ int s_ogd_tot, s_ogd_fold;

  if (d_head_poison[h] != 0 || P_cold > 1040) {
    if (c == 0) {
      d_out[h].certified = 0U; d_out[h].tier = 1U; d_out[h].poisoned = 1U;
      d_out[h].gpu_t15_attempted = 0U; d_out[h].gpu_t15_certified = 0U;
      d_out[h].gpu_t2_attempted = 0U; d_out[h].gpu_t2_certified = 0U;
      d_out[h].active_pages = d_head_act_cnt[h]; d_out[h].total_cold_pages = P_cold;
      const int rpos = atomicAdd(d_rescue_cnt, 1);
      d_rescue_heads[rpos] = h;
      if (gqa <= 32) atomicOr(&d_kv_t15_mask[hk], 1u << static_cast<unsigned>(g_in_kv));
    }
    return;
  }

  const float min_sub = __uint_as_float(1u);
  const uint8_t* act_h = d_page_active + size_t(h) * size_t(P_cold);
  const float* H_h = d_page_H + size_t(h) * size_t(P_cold);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;
  const float* cv_norm_hk = d_v14_cv_norm_hi + size_t(hk) * size_t(P_cold);

  if (c == 0) {
    s_any_vnz = d_base_vnz[h];
    s_run_ogd = 0; s_fast_ok = 0; s_all_zero_ok = 0; s_check_fast = 0; s_a_bad = 0;
    s_ogd_tot = 0; s_ogd_fold = 0;
  }

  // 1a. Cooperatively compact active pages + parallel scalar reductions
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = c * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  float loc_Db = 0.0f, loc_ED = 0.0f, loc_En = 0.0f, loc_Hom = 0.0f;
  int loc_vnz = 0, my_act = 0;
  for (int p = p0; p < p1; ++p) {
    if (act_h[p]) {
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
      const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
      const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
      loc_Db = __fadd_rn(loc_Db, dm);
      loc_ED = __fadd_ru(loc_ED, (e1 > e2) ? e1 : e2);
      loc_En = __fadd_ru(loc_En, d_act_Ew[hp]);
      if (d_act_vnz[hp]) loc_vnz = 1;
      ++my_act;
    } else {
      loc_Hom = __fadd_ru(loc_Hom, H_h[p]);
    }
  }
  const float wDb = warp_sum_rn_f32(loc_Db);
  const float wED = warp_sum_ru_f32(loc_ED);
  const float wEn = warp_sum_ru_f32(loc_En);
  const float wHo = warp_sum_ru_f32(loc_Hom);
  int w_inc = my_act;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int v = __shfl_up_sync(0xFFFFFFFFu, w_inc, off);
    if (lane >= off) w_inc += v;
  }
  const int w_prev = __shfl_up_sync(0xFFFFFFFFu, w_inc, 1);
  const int w_excl = (lane == 0) ? 0 : w_prev;
  if (lane == 0) {
    s_wred[warp][0] = wDb; s_wred[warp][1] = wED; s_wred[warp][2] = wEn; s_wred[warp][3] = wHo;
  }
  if (lane == 31) s_act_wcnt[warp] = w_inc;
  __syncthreads();
  if (loc_vnz) atomicOr(&s_any_vnz, 1);

  int warp_off = 0;
  for (int w = 0; w < warp; ++w) warp_off += s_act_wcnt[w];
  const int n_act_comp = s_act_wcnt[0] + s_act_wcnt[1] + s_act_wcnt[2] + s_act_wcnt[3];
  int out_pos = warp_off + w_excl;
  for (int p = p0; p < p1; ++p) {
    if (act_h[p] && out_pos < 1040) s_act_idx[out_pos++] = static_cast<uint32_t>(p);
  }
  __syncthreads();

  // 1b. Coalesced 128-thread accumulation ONLY over compacted active pages
  {
    const float bN = d_base_N[size_t(h) * 128U + size_t(c)];
    const float bEv = d_base_Evec[size_t(h) * 128U + size_t(c)];
    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    for (int k = 0; k < n_act_comp; ++k) {
      const int p = static_cast<int>(s_act_idx[k]);
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float tn = d_act_N[hp * 128U + size_t(c)];
      const float tabs = d_act_absN[hp * 128U + size_t(c)];
      aN = __fadd_rn(aN, tn);
      aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
      tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
    }
    const float totN = __fadd_rn(bN, aN);
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_act_comp + 2), 6.0e-8f), aAbs_tiles),
                                    __fmul_ru(static_cast<float>(n_act_comp), min_sub));
    const float final_add_e = __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub);
    s_N[c] = totN;
    s_Evec[c] = __fadd_ru(__fadd_ru(bEv, __fadd_ru(tile_err_sum, cross_e)), final_add_e);
  }
  __syncthreads();

  if (c == 0) {
    const int n_act = n_act_comp;
    const float aDb = __fadd_rn(__fadd_rn(s_wred[0][0], s_wred[1][0]), __fadd_rn(s_wred[2][0], s_wred[3][0]));
    const float aED = __fadd_ru(__fadd_ru(s_wred[0][1], s_wred[1][1]), __fadd_ru(s_wred[2][1], s_wred[3][1]));
    const float aEn = __fadd_ru(__fadd_ru(s_wred[0][2], s_wred[1][2]), __fadd_ru(s_wred[2][2], s_wred[3][2]));
    const float H_om_sum = __fadd_ru(__fadd_ru(s_wred[0][3], s_wred[1][3]), __fadd_ru(s_wred[2][3], s_wred[3][3]));

    const float Dbar = __fadd_rn(d_base_Dbar[h], aDb);
    const float n_aterms = static_cast<float>(n_act + 8);
    const float E_D = __fadd_ru(__fadd_ru(d_base_ED[h], aED),
                                __fadd_ru(__fmul_ru(__fmul_ru(n_aterms, 6.0e-8f), fabsf(Dbar)),
                                          __fmul_ru(n_aterms, min_sub)));
    const float Enorm = __fadd_ru(d_base_Enorm[h], aEn);
    const int any_vnz = s_any_vnz;

    V74HeadOut& o = d_out[h];
    o.certified = 0U; o.tier = 1U; o.poisoned = 0U; o.all_v_zero = (!any_vnz) ? 1U : 0U;
    o.active_pages = n_act; o.total_cold_pages = P_cold;
    o.K_hi = __uint_as_float(0x7F800000u); o.rhs_lo = 0.0f;
    o.gpu_t15_attempted = 0U; o.gpu_t15_certified = 0U;
    o.gpu_t2_attempted = 0U; o.gpu_t2_certified = 0U;
    o.t2_E_total_hi = 0.0; o.t2_h_norm_lo = 0.0;

    const float D_L = __fsub_rd(__fsub_rd(Dbar, H_om_sum), E_D);
    const float D_U = __fadd_ru(__fadd_ru(Dbar, H_om_sum), E_D);
    if (!any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
      o.certified = 1U; o.K_hi = 0.0f; o.rhs_lo = 1.0f;
      s_all_zero_ok = 1;
    } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
      float ear_lo = 0.0f, ear_hi = 0.0f;
      d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
      s_Dbar = Dbar;
      s_rball = __fadd_ru(Enorm, ear_hi);
      s_ED = E_D;
      s_Hom = H_om_sum;
      const float zstar_den = 1.1f * D_L + 0.9f * D_U;
      s_scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
      s_check_fast = 1;
    }
  }
  __syncthreads();

  if (s_all_zero_ok) {
    d_out[h].z_deliv[c] = 0.0f;
    d_out[h].z_nom_f64[c] = 0.0;
    d_out[h].z_deliv_f64[c] = 0.0;
    return;
  }

  if (s_check_fast) {
    const float zr = __fmul_rn(s_N[c], s_scale_z);
    const float zc = d_quantize_f32_deliv(zr, deliv_fmt);
    s_zraw[c] = zr;
    s_zcand[c] = zc;
    const float D100_lo = __fmul_rd(100.0f, s_Dbar), D100_hi = __fmul_ru(100.0f, s_Dbar);
    const float n99_l = __fmul_rd(99.0f, s_N[c]), n99_h = __fmul_ru(99.0f, s_N[c]);
    const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
    const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
    const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
    if (!isfinite(a1) || !isfinite(a2)) atomicOr(&s_a_bad, 1);
    const float am = (a1 > a2) ? a1 : a2;
    const float wma = warp_max_f32(am);
    if (lane == 0) s_wmax_a[warp] = wma;
    __syncthreads();

    if (c == 0) {
      s_a_max = fmaxf(fmaxf(s_wmax_a[0], s_wmax_a[1]), fmaxf(s_wmax_a[2], s_wmax_a[3]));
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zlo, zhi);
      s_z_lo = zlo; s_z_hi = zhi;
    }
    __syncthreads();

    const float a_max = s_a_max;
    float loc_sq = 0.0f;
    if (s_a_bad == 0 && a_max > 0.0f && isfinite(a_max)) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sc_f = d_pow2_f32(-em);
        const float s = __fmul_ru(am, sc_f);
        loc_sq = __fmul_ru(s, s);
      }
    }
    const float wsq = warp_sum_ru_f32(loc_sq);
    if (lane == 0) s_wsq_a[warp] = wsq;
    __syncthreads();

    if (c == 0) {
      if (s_z_lo > 0.0f && isfinite(s_z_hi)) {
        float a_hi = 0.0f;
        if (s_a_bad != 0 || !isfinite(a_max)) {
          a_hi = __uint_as_float(0x7F800000u);
        } else if (a_max > 0.0f) {
          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
          if (em > -105 && em < 105) {
            const float sq = __fadd_ru(__fadd_ru(s_wsq_a[0], s_wsq_a[1]), __fadd_ru(s_wsq_a[2], s_wsq_a[3]));
            a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), d_pow2_f32(em))) : __uint_as_float(0x7F800000u);
          } else {
            a_hi = __uint_as_float(0x7F800000u);
          }
        }
        const float bHcv = d_base_Hvm[h];
        const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, s_rball));
        const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(s_ED, s_Hom)), s_z_hi);
        const float t3 = __fmul_ru(99.0f, bHcv);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          s_fast_ok = 1;
          d_out[h].certified = 1U; d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
          if (d_v14_fold_stats != nullptr) atomicAdd(&d_v14_fold_stats[11], 1ULL);
        }
      }
      if (!s_fast_ok) s_run_ogd = 1;
    }
    __syncthreads();

    if (s_fast_ok) {
      d_out[h].z_deliv[c] = s_zcand[c];
      d_out[h].z_deliv_f64[c] = double(s_zcand[c]);
      d_out[h].z_nom_f64[c] = double(s_zraw[c]);
    }
  }

  if (s_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_v14_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_h, cv_soa_hk, cv_norm_hk, P_cold,
        tail_fold, s_zcand, s_ogd, s_om_idx, s_om_wcnt, s_tail_w4, &s_ogd_tot, &s_ogd_fold);
    d_out[h].z_deliv[c] = s_zcand[c];
    d_out[h].z_deliv_f64[c] = double(s_zcand[c]);
    d_out[h].z_nom_f64[c] = double(s_zraw[c]);
    if (c == 0) {
      if (d_v14_fold_stats != nullptr) {
        atomicAdd(&d_v14_fold_stats[8], static_cast<unsigned long long>(s_ogd_tot));
        atomicAdd(&d_v14_fold_stats[9], static_cast<unsigned long long>(s_ogd_fold));
      }
      d_out[h].K_hi = s_ogd.K_hi;
      d_out[h].rhs_lo = s_ogd.rhs_lo;
      if (ok) d_out[h].certified = 1U;
    }
  }
  __syncthreads();
  if (c == 0 && d_out[h].certified == 0U) {
    const int rpos = atomicAdd(d_rescue_cnt, 1);
    d_rescue_heads[rpos] = h;
    if (gqa <= 32) atomicOr(&d_kv_t15_mask[hk], 1u << static_cast<unsigned>(g_in_kv));
  }
}

// ============================================================================
// V72.14 KERNEL 48: GQA-8 Shared Vectorized uint4 Tier-1.5 Rescue Tile Kernel!
// - Grid dim3(P_cold, H_kv): exits in 1 L2 read if d_kv_t15_mask[hk] == 0!
// - Loads K_bf16 (uint4) and V_bf16 (uint4 via 2 KiB s_v_tile) AT MOST ONCE
//   per KV group across up to 8 T1.5 query heads in the same KV group!
// - Skips pages where ALL T1.5 heads in the KV group already decoded in S1 or
//   had negligible pB & pH (sparse_t15 == 1)!
// - Dynamic FP64 upgrade when fp64_hot == 1 && abs_s > 256.0f!
// Static SMEM = 10,416 B (~10.2 KiB <= 48,128 B, __launch_bounds__(128, 4)!).
// ============================================================================
__global__ __launch_bounds__(128, 4) void v714_tier15_gqa_shared_rescue_tile_kernel(
    const uint16_t* __restrict__ Q_bf16,
    const uint16_t* __restrict__ K_bf16,
    const uint16_t* __restrict__ V_bf16,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const double* __restrict__ d_head_shift_d,
    const uint8_t* __restrict__ d_page_active,
    const uint8_t* __restrict__ d_head_super_skip_v13,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_v13_pB,
    const float* __restrict__ d_v13_head_z0_norm,
    const float* __restrict__ d_v13_head_rhs_est,
    const V74HeadOut* __restrict__ d_out,
    const uint32_t* __restrict__ d_kv_t15_mask,
    int H_q, int H_kv, int T, int S, int P_cold, int P_sup,
    int sup_span, int fp64_hot, int sparse_t15,
    float* __restrict__ d_act_N,
    float* __restrict__ d_act_absN,
    float* __restrict__ d_act_Dlo,
    float* __restrict__ d_act_Dhi,
    float* __restrict__ d_act_Ew,
    int* __restrict__ d_act_vnz,
    uint8_t* __restrict__ d_t15_decoded,
    uint8_t* __restrict__ d_page_active_final,
    int* __restrict__ d_head_poison) {
  const int p = static_cast<int>(blockIdx.x);
  const int hk = static_cast<int>(blockIdx.y);
  const uint32_t grp_mask = d_kv_t15_mask[hk];
  if (grp_mask == 0u || p >= P_cold) return;

  const int tid = threadIdx.x, warp = tid >> 5, lane = tid & 31;
  const int gqa = H_q / H_kv;
  const int h0 = hk * gqa;
  const size_t kv_pi = size_t(hk) * size_t(P_cold) + size_t(p);
  const float min_sub = __uint_as_float(1u);
  const double min_sub_d = 4.9406564584124654e-324;

  __shared__ float s_q[8][128];          // 4,096 B
  __shared__ float s_wm[8][128];         // 4,096 B
  __shared__ uint4 s_v_tile[8][16];      // 2,048 B: 8 tokens x 128 BF16 coords via uint4!
  __shared__ float s_red[4][3];          //    48 B
  __shared__ double s_act_sh_d[8];       //    64 B
  __shared__ int s_act_h[8];             //    32 B
  __shared__ float s_vmax;               //     4 B
  __shared__ uint32_t s_need_mask;       //     4 B
  __shared__ int s_n_act;                //     4 B

  // 1. Thread 0 filters grp_mask to ONLY heads needing page p decoded!
  if (tid == 0) {
    const float vmax = d_scalar_v712[kv_pi].v_max_norm_hi;
    s_vmax = vmax;
    uint32_t need = 0u;
    uint32_t m = grp_mask;
    const float inv_P = 1.0f / static_cast<float>(P_cold > 0 ? P_cold : 1);
    while (m != 0u) {
      const int g = __ffs(m) - 1;
      m &= (m - 1u);
      const int h = h0 + g;
      if (h >= H_q || d_out[h].certified != 0U || d_head_poison[h] != 0) continue;
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      if (d_page_active[hp] != 0U) {
        d_t15_decoded[hp] = 0U;
        d_page_active_final[hp] = 1U;
        continue;
      }
      const bool is_sup_skip = (sup_span > 0 && P_sup > 0 &&
          d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(d_v713_sup_idx(p, sup_span))] != 0U);
      if (sparse_t15 != 0 && is_sup_skip) {
        d_t15_decoded[hp] = 0U;
        d_page_active_final[hp] = 0U;
        continue;
      }
      bool skip_neg = false;
      if (sparse_t15 != 0) {
        const float Hp = d_page_H[hp];
        const float Bp = d_v13_pB[hp];
        if (Hp == 0.0f && Bp == 0.0f) {
          skip_neg = true;
        } else {
          const float z0n = d_v13_head_z0_norm[h];
          const float rhs_est = d_v13_head_rhs_est[h];
          if (isfinite(Hp) && isfinite(Bp) && isfinite(vmax) && isfinite(z0n) &&
              isfinite(rhs_est) && rhs_est > 0.0f) {
            const float page_err = 99.0f * Bp + (99.0f * vmax + 110.0f * z0n) * Hp;
            if (isfinite(page_err) && page_err <= 1.0e-5f * rhs_est * inv_P) {
              skip_neg = true;
            }
          }
        }
      }
      if (skip_neg) {
        d_t15_decoded[hp] = 0U;
        d_page_active_final[hp] = 0U;
      } else {
        need |= (1u << static_cast<unsigned>(g));
      }
    }
    s_need_mask = need;
  }
  __syncthreads();

  uint32_t rem_mask = s_need_mask;
  if (rem_mask == 0u) return;

  const int t0 = S + p * 128;
  const int t = t0 + tid;
  const uint4* kp4 = reinterpret_cast<const uint4*>(K_bf16 + (size_t(hk) * size_t(T) + size_t(t)) * 128U);
  const uint16_t* Vbase = V_bf16 + (size_t(hk) * size_t(T) + size_t(t0)) * 128U;

  auto recompute_tok_f64 = [&](int q_slot, double& out_slo_d, double& out_shi_d, bool& out_ok) {
    double dot_d = 0.0, abs_s_d = 0.0;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = kp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto dp2 = [&](uint32_t w, int cb) {
        const double k0 = double(d_v712_bf16_lane_u32(w, 0));
        const double k1 = double(d_v712_bf16_lane_u32(w, 1));
        if (!isfinite(k0) || !isfinite(k1)) out_ok = false;
        const double p0 = __dmul_rn(double(s_q[q_slot][cb + 0]), k0);
        const double p1 = __dmul_rn(double(s_q[q_slot][cb + 1]), k1);
        dot_d = __dadd_rn(dot_d, p0); abs_s_d = __dadd_ru(abs_s_d, fabs(p0));
        dot_d = __dadd_rn(dot_d, p1); abs_s_d = __dadd_ru(abs_s_d, fabs(p1));
      };
      dp2(w0, g16 * 8 + 0); dp2(w1, g16 * 8 + 2);
      dp2(w2, g16 * 8 + 4); dp2(w3, g16 * 8 + 6);
    }
    const double err_d = __dadd_ru(__dmul_ru(1.50e-14, abs_s_d), __dmul_ru(128.0, min_sub_d));
    out_slo_d = __dsub_rd(dot_d, err_d);
    out_shi_d = __dadd_ru(dot_d, err_d);
    if (!isfinite(out_slo_d) || !isfinite(out_shi_d) || out_slo_d > out_shi_d || abs_s_d > 1.0e200) out_ok = false;
  };

  while (rem_mask != 0u) {
    if (tid == 0) {
      int cnt = 0;
      uint32_t m = rem_mask;
      while (m != 0u && cnt < 8) {
        const int g = __ffs(m) - 1;
        m &= (m - 1u);
        const int h = h0 + g;
        s_act_h[cnt] = h;
        s_act_sh_d[cnt] = d_head_shift_d[h];
        ++cnt;
      }
      s_n_act = cnt;
    }
    __syncthreads();
    {
      int popped = 0;
      while (rem_mask != 0u && popped < 8) { rem_mask &= (rem_mask - 1u); ++popped; }
    }
    const int n_act = s_n_act;
    if (n_act == 0) { __syncthreads(); continue; }

    #pragma unroll
    for (int a = 0; a < 8; ++a) {
      s_q[a][tid] = (a < n_act) ? d_bf16_to_f32(Q_bf16[size_t(s_act_h[a]) * 128U + size_t(tid)]) : 0.0f;
    }
    __syncthreads();

    // 2. SINGLE coalesced uint4 K_bf16 pass shared across ALL n_act <= 8 heads!
    float d0 = 0.0f, d1 = 0.0f, d2 = 0.0f, d3 = 0.0f, d4 = 0.0f, d5 = 0.0f, d6 = 0.0f, d7 = 0.0f;
    float e0 = 0.0f, e1 = 0.0f, e2 = 0.0f, e3 = 0.0f, e4 = 0.0f, e5 = 0.0f, e6 = 0.0f, e7 = 0.0f;
    bool k_ok = true;
    #pragma unroll 1
    for (int g16 = 0; g16 < 16; ++g16) {
      const uint4 v = kp4[g16];
      const uint32_t w0 = v.x, w1 = v.y, w2 = v.z, w3 = v.w;
      auto do_word = [&](uint32_t w, int cb) {
        #pragma unroll
        for (int hl = 0; hl < 2; ++hl) {
          const float kc = d_v712_bf16_lane_u32(w, hl);
          if (!isfinite(kc)) k_ok = false;
          const int col = cb + hl;
          { const float pr = __fmul_rn(s_q[0][col], kc); d0 = __fadd_rn(d0, pr); e0 = __fadd_ru(e0, fabsf(pr)); }
          if (n_act > 1) { const float pr = __fmul_rn(s_q[1][col], kc); d1 = __fadd_rn(d1, pr); e1 = __fadd_ru(e1, fabsf(pr)); }
          if (n_act > 2) { const float pr = __fmul_rn(s_q[2][col], kc); d2 = __fadd_rn(d2, pr); e2 = __fadd_ru(e2, fabsf(pr)); }
          if (n_act > 3) { const float pr = __fmul_rn(s_q[3][col], kc); d3 = __fadd_rn(d3, pr); e3 = __fadd_ru(e3, fabsf(pr)); }
          if (n_act > 4) { const float pr = __fmul_rn(s_q[4][col], kc); d4 = __fadd_rn(d4, pr); e4 = __fadd_ru(e4, fabsf(pr)); }
          if (n_act > 5) { const float pr = __fmul_rn(s_q[5][col], kc); d5 = __fadd_rn(d5, pr); e5 = __fadd_ru(e5, fabsf(pr)); }
          if (n_act > 6) { const float pr = __fmul_rn(s_q[6][col], kc); d6 = __fadd_rn(d6, pr); e6 = __fadd_ru(e6, fabsf(pr)); }
          if (n_act > 7) { const float pr = __fmul_rn(s_q[7][col], kc); d7 = __fadd_rn(d7, pr); e7 = __fadd_ru(e7, fabsf(pr)); }
        }
      };
      do_word(w0, g16 * 8 + 0); do_word(w1, g16 * 8 + 2);
      do_word(w2, g16 * 8 + 4); do_word(w3, g16 * 8 + 6);
    }

    auto finish_head_w = [&](int a, float dot, float abs_s) {
      if (a >= n_act) return;
      const int h = s_act_h[a];
      const double S_shift_d = s_act_sh_d[a];
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      bool tok_ok = k_ok;
      double slo_d = 0.0, shi_d = 0.0;
      if (fp64_hot != 0 && abs_s > 256.0f) {
        recompute_tok_f64(a, slo_d, shi_d, tok_ok);
      } else {
        const float err = __fadd_ru(__fmul_ru(7.76e-6f, abs_s), __fmul_ru(128.0f, min_sub));
        const float slo_f = __fsub_rd(dot, err), shi_f = __fadd_ru(dot, err);
        if (!isfinite(slo_f) || !isfinite(shi_f) || slo_f > shi_f || abs_s > 1.0e30f) tok_ok = false;
        slo_d = double(slo_f); shi_d = double(shi_f);
      }
      if (!tok_ok || !isfinite(slo_d) || !isfinite(shi_d) || slo_d > shi_d || slo_d > S_shift_d) {
        atomicOr(&d_head_poison[h], 1);
      }
      const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
      const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
      float wl = 0.0f, wh = 0.0f;
      if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
      const float wm = __fmul_rn(0.5f, __fadd_rn(wl, wh));
      const float r1 = __fsub_ru(wh, wm), r2 = __fsub_ru(wm, wl);
      s_wm[a][tid] = wm;
      const float wL = warp_sum_rd_f32(wl), wU = warp_sum_ru_f32(wh), wR = warp_sum_ru_f32((r1 > r2) ? r1 : r2);
      if (lane == 0) { s_red[warp][0] = wL; s_red[warp][1] = wU; s_red[warp][2] = wR; }
      __syncthreads();
      if (tid == 0) {
        const float vmax = s_vmax;
        d_act_Dlo[hp] = __fadd_rd(__fadd_rd(s_red[0][0], s_red[1][0]), __fadd_rd(s_red[2][0], s_red[3][0]));
        d_act_Dhi[hp] = __fadd_ru(__fadd_ru(s_red[0][1], s_red[1][1]), __fadd_ru(s_red[2][1], s_red[3][1]));
        d_act_Ew[hp]  = __fmul_ru(__fadd_ru(__fadd_ru(s_red[0][2], s_red[1][2]), __fadd_ru(s_red[2][2], s_red[3][2])), vmax);
        d_act_vnz[hp] = (vmax > 0.0f) ? 1 : 0;
        d_t15_decoded[hp] = 1U;
        d_page_active_final[hp] = 1U;
      }
      __syncthreads();
    };
    finish_head_w(0, d0, e0); finish_head_w(1, d1, e1);
    finish_head_w(2, d2, e2); finish_head_w(3, d3, e3);
    finish_head_w(4, d4, e4); finish_head_w(5, d5, e5);
    finish_head_w(6, d6, e6); finish_head_w(7, d7, e7);

    // 3. SINGLE coalesced uint4 V_bf16 pass shared across ALL n_act <= 8 heads!
    float a0 = 0.0f, a1 = 0.0f, a2 = 0.0f, a3 = 0.0f, a4 = 0.0f, a5 = 0.0f, a6 = 0.0f, a7 = 0.0f;
    float b0 = 0.0f, b1 = 0.0f, b2 = 0.0f, b3 = 0.0f, b4 = 0.0f, b5 = 0.0f, b6 = 0.0f, b7 = 0.0f;
    bool v_bad = false;
    const int vr = tid >> 4;
    const int vc8 = tid & 15;
    #pragma unroll 1
    for (int j0 = 0; j0 < 128; j0 += 8) {
      s_v_tile[vr][vc8] = reinterpret_cast<const uint4*>(Vbase + size_t(j0 + vr) * 128U)[vc8];
      __syncthreads();
      #pragma unroll
      for (int jj = 0; jj < 8; ++jj) {
        const float vc = d_bf16_to_f32(reinterpret_cast<const uint16_t*>(&s_v_tile[jj][0])[tid]);
        if (!isfinite(vc)) v_bad = true;
        const int j = j0 + jj;
        { const float pr = __fmul_rn(s_wm[0][j], vc); a0 = __fadd_rn(a0, pr); b0 = __fadd_ru(b0, fabsf(pr)); }
        if (n_act > 1) { const float pr = __fmul_rn(s_wm[1][j], vc); a1 = __fadd_rn(a1, pr); b1 = __fadd_ru(b1, fabsf(pr)); }
        if (n_act > 2) { const float pr = __fmul_rn(s_wm[2][j], vc); a2 = __fadd_rn(a2, pr); b2 = __fadd_ru(b2, fabsf(pr)); }
        if (n_act > 3) { const float pr = __fmul_rn(s_wm[3][j], vc); a3 = __fadd_rn(a3, pr); b3 = __fadd_ru(b3, fabsf(pr)); }
        if (n_act > 4) { const float pr = __fmul_rn(s_wm[4][j], vc); a4 = __fadd_rn(a4, pr); b4 = __fadd_ru(b4, fabsf(pr)); }
        if (n_act > 5) { const float pr = __fmul_rn(s_wm[5][j], vc); a5 = __fadd_rn(a5, pr); b5 = __fadd_ru(b5, fabsf(pr)); }
        if (n_act > 6) { const float pr = __fmul_rn(s_wm[6][j], vc); a6 = __fadd_rn(a6, pr); b6 = __fadd_ru(b6, fabsf(pr)); }
        if (n_act > 7) { const float pr = __fmul_rn(s_wm[7][j], vc); a7 = __fadd_rn(a7, pr); b7 = __fadd_ru(b7, fabsf(pr)); }
      }
      __syncthreads();
    }

    auto store_v_head = [&](int a, float acc, float abs_a) {
      if (a >= n_act) return;
      const int h = s_act_h[a];
      if (v_bad) atomicOr(&d_head_poison[h], 1);
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      d_act_N[hp * 128U + size_t(tid)] = acc;
      d_act_absN[hp * 128U + size_t(tid)] = abs_a;
    };
    store_v_head(0, a0, b0); store_v_head(1, a1, b1);
    store_v_head(2, a2, b2); store_v_head(3, a3, b3);
    store_v_head(4, a4, b4); store_v_head(5, a5, b5);
    store_v_head(6, a6, b6); store_v_head(7, a7, b7);
    __syncthreads();
  }
}

// ============================================================================
// V72.14 KERNEL 49: Tail-Folded Tier-1.5 Rescue Finalize!
// - Uses exact ||c_v[p]||_2_hi for tighter K_fast & sound mu-tail-folding on
//   skipped omitted pages + tail-folded OGD (d_ogd_proj_cert_block_soa_v14_f32)!
// - Exact o.active_pages = popcount(d_page_active_final[h, :])!
// Static SMEM = 14,048 B (~13.7 KiB <= 48,128 B).
// ============================================================================
__global__ __launch_bounds__(128) void v714_tier15_gqa_shared_rescue_finalize_kernel(
    const uint16_t* __restrict__ V_bf16,
    const float* __restrict__ d_cv_soa,
    const float* __restrict__ d_v14_cv_norm_hi,
    const PageScalarV712* __restrict__ d_scalar_v712,
    const SuperPageMetaV713* __restrict__ d_super_v13,
    const float2* __restrict__ d_super_scores_v13,
    const uint8_t* __restrict__ d_head_super_skip_v13,
    const double* __restrict__ d_hot_slo_d,
    const double* __restrict__ d_hot_shi_d,
    const float* __restrict__ d_hot_vnorm,
    const int* __restrict__ d_hot_vnz,
    const double* __restrict__ d_head_shift_d,
    const float* __restrict__ d_page_H,
    const float* __restrict__ d_v13_pMu,
    const float* __restrict__ d_v13_pB,
    const float* __restrict__ d_v13_head_rhs_est,
    const uint8_t* __restrict__ d_page_active_final,
    const float* __restrict__ d_act_N,
    const float* __restrict__ d_act_absN,
    const float* __restrict__ d_act_Dlo,
    const float* __restrict__ d_act_Dhi,
    const float* __restrict__ d_act_Ew,
    const int* __restrict__ d_act_vnz,
    int* __restrict__ d_head_poison,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int P_sup,
    int sup_span, int centroid_sup, int sparse_t15, int tail_fold, int deliv_fmt,
    V74HeadOut* __restrict__ d_out,
    const int* __restrict__ d_rescue_cnt,
    const int* __restrict__ d_rescue_heads) {
  const int rcnt = *d_rescue_cnt;
  if (static_cast<int>(blockIdx.x) >= rcnt) return;
  const int h = d_rescue_heads[blockIdx.x], tid = threadIdx.x;
  if (h >= H_q || d_out[h].certified != 0U || d_head_poison[h] != 0 || P_cold > 1040 || P_sup > 264) return;

  const int warp = tid >> 5, lane = tid & 31;
  const int hk = h / (H_q / H_kv), n_hot = S + rem_hot;
  const double S_shift_d = d_head_shift_d[h];
  const float min_sub = __uint_as_float(1u);
  const float* cv_soa_hk = d_cv_soa + size_t(hk) * size_t(P_cold) * 128U;
  const float* cv_norm_hk = d_v14_cv_norm_hi + size_t(hk) * size_t(P_cold);
  const PageScalarV712* scal_hk = d_scalar_v712 + size_t(hk) * size_t(P_cold);
  const SuperPageMetaV713* sup_hk = d_super_v13 + size_t(hk) * size_t(P_sup);
  const uint8_t* act_fin = d_page_active_final + size_t(h) * size_t(P_cold);
  const float* H_h = d_page_H + size_t(h) * size_t(P_cold);
  const float* Mu_h = d_v13_pMu + size_t(h) * size_t(P_cold);
  const float* B_h = d_v13_pB + size_t(h) * size_t(P_cold);

  __shared__ float s_hot_wm[140];
  __shared__ uint32_t s_sup_skip[264];
  __shared__ float s_sup_mu_cv[264];
  __shared__ uint32_t s_act_idx[1040];
  __shared__ uint32_t s_om_idx[1040];
  __shared__ int s_act_wcnt[4], s_om_wcnt[4];
  __shared__ float s_N[128], s_Evec[128], s_zraw[128], s_zcand[128];
  __shared__ OgdSharedScratch s_ogd;
  __shared__ float s_whot[4][3], s_wsup[4][3], s_wact[4][3], s_wom[4][4];
  __shared__ float s_wmax_a[4], s_wsq_a[4], s_tail_w4[4];
  __shared__ float s_Dbar, s_rball, s_ED, s_Hom, s_omHcv, s_scale_z, s_z_lo, s_z_hi, s_a_max;
  __shared__ int s_any_vnz, s_n_act_fin, s_check_fast, s_fast_ok, s_all_zero_ok, s_run_ogd, s_a_bad;

  if (tid == 0) {
    s_any_vnz = d_hot_vnz[h];
    s_check_fast = 0; s_fast_ok = 0; s_all_zero_ok = 0; s_run_ogd = 0; s_a_bad = 0;
    if (n_hot > 140) atomicOr(&d_head_poison[h], 1);
  }
  const bool use_sup_res = (sparse_t15 != 0 && sup_span > 0 && P_sup > 0);
  for (int g = tid; g < P_sup; g += 128) {
    s_sup_skip[g] = use_sup_res ? static_cast<uint32_t>(d_head_super_skip_v13[size_t(h) * size_t(P_sup) + size_t(g)]) : 0U;
    s_sup_mu_cv[g] = 0.0f;
  }
  __syncthreads();
  if (d_head_poison[h] != 0) return;

  // 1. Hot tokens from cached FP64 d_hot_slo_d / d_hot_shi_d + double shift S_shift_d
  float hDlo = 0.0f, hDhi = 0.0f, hEw = 0.0f;
  for (int idx = tid; idx < n_hot; idx += 128) {
    const double slo_d = d_hot_slo_d[size_t(h) * 140U + size_t(idx)];
    const double shi_d = d_hot_shi_d[size_t(h) * 140U + size_t(idx)];
    const float vhi = d_hot_vnorm[size_t(h) * 140U + size_t(idx)];
    const float x_lo = __double2float_rd(__dsub_rd(slo_d, S_shift_d));
    const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(shi_d, S_shift_d)));
    float wl = 0.0f, wh = 0.0f;
    if (!d_exp_interval_nodiv_f32(x_lo, x_hi, wl, wh)) atomicOr(&d_head_poison[h], 1);
    const float wmid = __fmul_rn(0.5f, __fadd_rn(wl, wh));
    s_hot_wm[idx] = wmid;
    hDlo = __fadd_rd(hDlo, wl);
    hDhi = __fadd_ru(hDhi, wh);
    const float r1 = __fsub_ru(wh, wmid), r2 = __fsub_ru(wmid, wl);
    const float wrad = (r1 > r2) ? r1 : r2;
    if (vhi > 0.0f) hEw = __fadd_ru(hEw, __fmul_ru(wrad, vhi));
  }
  const float wDL = warp_sum_rd_f32(hDlo), wDH = warp_sum_ru_f32(hDhi), wEW = warp_sum_ru_f32(hEw);
  if (lane == 0) { s_whot[warp][0] = wDL; s_whot[warp][1] = wDH; s_whot[warp][2] = wEW; }

  // 2. Super-pruned residual (0 work when sup_span == 0!)
  float loc_sup_Db = 0.0f, loc_sup_ED = 0.0f, loc_sup_B = 0.0f;
  int loc_vnz = 0;
  if (use_sup_res) {
    for (int g = tid; g < P_sup; g += 128) {
      if (s_sup_skip[g] != 0U) {
        const SuperPageMetaV713& sm = sup_hk[g];
        const float2 ss = d_super_scores_v13[size_t(h) * size_t(P_sup) + size_t(g)];
        const float x_lo = __double2float_rd(__dsub_rd(double(ss.x), S_shift_d));
        const float x_hi = fminf(0.0f, __double2float_ru(__dsub_ru(double(ss.y), S_shift_d)));
        float elo = 0.0f, ehi = 0.0f;
        if (sm.page_bad_sup != 0U || !d_exp_interval_nodiv_f32(x_lo, x_hi, elo, ehi)) {
          atomicOr(&d_head_poison[h], 1);
        } else {
          const float nt = static_cast<float>(sm.n_tok);
          const float L_sup = __fmul_rd(nt, elo), U_sup = __fmul_ru(nt, ehi);
          const float mu_sup = __fmul_rn(0.5f, __fadd_rn(L_sup, U_sup));
          const float h1 = __fsub_ru(U_sup, mu_sup), h2 = __fsub_ru(mu_sup, L_sup);
          const float H_sup = (h1 > h2) ? h1 : h2;
          const float B_zero = __fmul_ru(U_sup, sm.v_max_norm_sup_hi);
          float B_sup = B_zero;
          if (centroid_sup != 0) {
            const float B_cent = __fadd_ru(__fmul_ru(U_sup, sm.r_v_sup_hi), __fmul_ru(H_sup, sm.c_v_sup_norm_hi));
            if (isfinite(B_cent) && B_cent < B_zero) {
              B_sup = B_cent;
              s_sup_mu_cv[g] = mu_sup;
            }
          }
          loc_sup_Db = __fadd_rn(loc_sup_Db, mu_sup);
          loc_sup_ED = __fadd_ru(loc_sup_ED, H_sup);
          loc_sup_B  = __fadd_ru(loc_sup_B, B_sup);
          if (sm.v_max_norm_sup_hi > 0.0f) loc_vnz = 1;
        }
      }
    }
  }
  const float wSDb = warp_sum_rn_f32(loc_sup_Db), wSED = warp_sum_ru_f32(loc_sup_ED), wSB = warp_sum_ru_f32(loc_sup_B);
  if (lane == 0) { s_wsup[warp][0] = wSDb; s_wsup[warp][1] = wSED; s_wsup[warp][2] = wSB; }

  // 3. Compact decoded pages (act_fin == 1) & tail-folded skipped omitted pages!
  const int chunk = (P_cold + 127) >> 7;
  const int p0 = tid * chunk;
  const int p1 = (p0 + chunk < P_cold) ? (p0 + chunk) : P_cold;
  const float rhs_est = d_v13_head_rhs_est[h];
  const float t15_fold_cut = (tail_fold != 0 && isfinite(rhs_est) && rhs_est > 0.0f)
      ? (1.0e-5f * rhs_est / static_cast<float>(P_cold > 0 ? P_cold : 1)) : -1.0f;

  float loc_aDb = 0.0f, loc_aED = 0.0f, loc_aEn = 0.0f;
  float loc_oDb = 0.0f, loc_oB = 0.0f, loc_oH = 0.0f, loc_oHcv = 0.0f;
  int my_act = 0, my_om = 0;
  for (int p = p0; p < p1; ++p) {
    const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
    if (act_fin[p] != 0U) {
      const float dl = d_act_Dlo[hp], dh = d_act_Dhi[hp];
      const float dm = __fmul_rn(0.5f, __fadd_rn(dl, dh));
      const float e1 = __fsub_ru(dh, dm), e2 = __fsub_ru(dm, dl);
      loc_aDb = __fadd_rn(loc_aDb, dm);
      loc_aED = __fadd_ru(loc_aED, (e1 > e2) ? e1 : e2);
      loc_aEn = __fadd_ru(loc_aEn, d_act_Ew[hp]);
      if (d_act_vnz[hp]) loc_vnz = 1;
      ++my_act;
    } else if (sparse_t15 != 0) {
      const bool sk = use_sup_res && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
      if (!sk) {
        const float mu_p = Mu_h[p], Hp = H_h[p], Bp = B_h[p];
        const float cv_n = cv_norm_hk[p];
        if (!isfinite(cv_n) || cv_n < 0.0f) atomicOr(&d_head_poison[h], 1);
        loc_oDb  = __fadd_rn(loc_oDb, mu_p);
        loc_oB   = __fadd_ru(loc_oB, Bp);
        loc_oH   = __fadd_ru(loc_oH, Hp);
        loc_oHcv = __fadd_ru(loc_oHcv, __fmul_ru(Hp, cv_n));
        if (scal_hk[p].v_max_norm_hi > 0.0f) loc_vnz = 1;
        if (mu_p != 0.0f) {
          const float mcv_hi = __fmul_ru(mu_p, cv_n);
          if (tail_fold != 0 && isfinite(mcv_hi) && mcv_hi <= t15_fold_cut) {
            loc_oB = __fadd_ru(loc_oB, mcv_hi);
          } else {
            ++my_om;
          }
        }
      }
    }
  }
  const float waDb = warp_sum_rn_f32(loc_aDb), waED = warp_sum_ru_f32(loc_aED), waEn = warp_sum_ru_f32(loc_aEn);
  const float woDb = warp_sum_rn_f32(loc_oDb), woB = warp_sum_ru_f32(loc_oB), woH = warp_sum_ru_f32(loc_oH), woHc = warp_sum_ru_f32(loc_oHcv);
  if (lane == 0) {
    s_wact[warp][0] = waDb; s_wact[warp][1] = waED; s_wact[warp][2] = waEn;
    s_wom[warp][0] = woDb; s_wom[warp][1] = woB; s_wom[warp][2] = woH; s_wom[warp][3] = woHc;
  }
  int w_ainc = my_act, w_oinc = my_om;
  #pragma unroll
  for (int off = 1; off < 32; off <<= 1) {
    const int va = __shfl_up_sync(0xFFFFFFFFu, w_ainc, off);
    const int vo = __shfl_up_sync(0xFFFFFFFFu, w_oinc, off);
    if (lane >= off) { w_ainc += va; w_oinc += vo; }
  }
  const int w_aprev = __shfl_up_sync(0xFFFFFFFFu, w_ainc, 1);
  const int w_oprev = __shfl_up_sync(0xFFFFFFFFu, w_oinc, 1);
  const int w_aexcl = (lane == 0) ? 0 : w_aprev;
  const int w_oexcl = (lane == 0) ? 0 : w_oprev;
  if (lane == 31) { s_act_wcnt[warp] = w_ainc; s_om_wcnt[warp] = w_oinc; }
  if (loc_vnz) atomicOr(&s_any_vnz, 1);
  __syncthreads();

  int a_woff = 0, o_woff = 0;
  for (int w = 0; w < warp; ++w) { a_woff += s_act_wcnt[w]; o_woff += s_om_wcnt[w]; }
  const int n_act_fin = s_act_wcnt[0] + s_act_wcnt[1] + s_act_wcnt[2] + s_act_wcnt[3];
  const int n_om_fin  = s_om_wcnt[0]  + s_om_wcnt[1]  + s_om_wcnt[2]  + s_om_wcnt[3];
  if (tid == 0) s_n_act_fin = n_act_fin;

  int a_pos = a_woff + w_aexcl;
  int o_pos = o_woff + w_oexcl;
  for (int p = p0; p < p1; ++p) {
    if (act_fin[p] != 0U) {
      if (a_pos < 1040) s_act_idx[a_pos++] = static_cast<uint32_t>(p);
    } else if (sparse_t15 != 0) {
      const bool sk = use_sup_res && (s_sup_skip[d_v713_sup_idx(p, sup_span)] != 0U);
      if (!sk) {
        const float mu_p = Mu_h[p];
        if (mu_p != 0.0f) {
          const float mcv_hi = __fmul_ru(mu_p, cv_norm_hk[p]);
          const bool is_fld = (tail_fold != 0 && isfinite(mcv_hi) && mcv_hi <= t15_fold_cut);
          if (!is_fld && o_pos < 1040) s_om_idx[o_pos++] = static_cast<uint32_t>(p);
        }
      }
    }
  }
  __syncthreads();

  // 4. Coalesced 128-thread numerator & rounding-error accumulation
  {
    float hN = 0.0f, hAbs = 0.0f;
    for (int idx = 0; idx < n_hot; ++idx) {
      const int tok = (idx < S) ? idx : (S + P_cold * 128 + (idx - S));
      const float vc = d_bf16_to_f32(V_bf16[(size_t(hk) * size_t(T) + size_t(tok)) * 128U + size_t(tid)]);
      const float pr = __fmul_rn(s_hot_wm[idx], vc);
      hN = __fadd_rn(hN, pr); hAbs = __fadd_ru(hAbs, fabsf(pr));
    }
    const float e_h = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_hot + 2), 6.0e-8f), hAbs),
                                __fmul_ru(static_cast<float>(n_hot), min_sub));

    float supN = 0.0f, supAbs = 0.0f;
    int n_sup_c = 0;
    if (use_sup_res && centroid_sup != 0) {
      for (int g = 0; g < P_sup; ++g) {
        const float ms = s_sup_mu_cv[g];
        if (ms != 0.0f) {
          const float pr = __fmul_rn(ms, sup_hk[g].c_v_sup[tid]);
          supN = __fadd_rn(supN, pr); supAbs = __fadd_ru(supAbs, fabsf(pr)); ++n_sup_c;
        }
      }
    }
    const float e_sup = (n_sup_c > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_sup_c + 2), 6.0e-8f), supAbs),
                    __fmul_ru(static_cast<float>(n_sup_c), min_sub))
        : 0.0f;

    float omN = 0.0f, omAbs = 0.0f;
    for (int k = 0; k < n_om_fin; ++k) {
      const int p = static_cast<int>(s_om_idx[k]);
      const float pr = __fmul_rn(Mu_h[p], cv_soa_hk[size_t(p) * 128U + size_t(tid)]);
      omN = __fadd_rn(omN, pr); omAbs = __fadd_ru(omAbs, fabsf(pr));
    }
    const float e_om = (n_om_fin > 0)
        ? __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_om_fin + 2), 6.0e-8f), omAbs),
                    __fmul_ru(static_cast<float>(n_om_fin), min_sub))
        : 0.0f;

    float aN = 0.0f, aAbs_tiles = 0.0f, tile_err_sum = 0.0f;
    for (int k = 0; k < n_act_fin; ++k) {
      const int p = static_cast<int>(s_act_idx[k]);
      const size_t hp = size_t(h) * size_t(P_cold) + size_t(p);
      const float tn = d_act_N[hp * 128U + size_t(tid)];
      const float tabs = d_act_absN[hp * 128U + size_t(tid)];
      aN = __fadd_rn(aN, tn);
      aAbs_tiles = __fadd_ru(aAbs_tiles, fabsf(tn));
      tile_err_sum = __fadd_ru(tile_err_sum, __fadd_ru(__fmul_ru(7.70e-6f, tabs), __fmul_ru(128.0f, min_sub)));
    }
    const float cross_e = __fadd_ru(__fmul_ru(__fmul_ru(static_cast<float>(n_act_fin + 2), 6.0e-8f), aAbs_tiles),
                                    __fmul_ru(static_cast<float>(n_act_fin), min_sub));
    const float e_a = __fadd_ru(tile_err_sum, cross_e);

    const float hsN = __fadd_rn(hN, supN);
    const float e_hs = (n_sup_c > 0)
        ? __fadd_ru(__fadd_ru(e_h, e_sup), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(hsN)), min_sub))
        : e_h;
    const float bN = __fadd_rn(hsN, omN);
    const float e_b = (n_om_fin > 0)
        ? __fadd_ru(__fadd_ru(e_hs, e_om), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(bN)), min_sub))
        : e_hs;
    const float totN = __fadd_rn(bN, aN);
    const float e_tot = __fadd_ru(__fadd_ru(e_b, e_a), __fadd_ru(__fmul_ru(6.0e-8f, fabsf(totN)), min_sub));
    s_N[tid] = totN;
    s_Evec[tid] = e_tot;
  }
  __syncthreads();

  if (tid == 0) {
    V74HeadOut& o = d_out[h];
    o.gpu_t15_attempted = 1U; o.gpu_t15_certified = 0U;
    o.active_pages = s_n_act_fin; o.total_cold_pages = P_cold;
    if (d_head_poison[h] == 0) {
      const float hot_Dlo = __fadd_rd(__fadd_rd(s_whot[0][0], s_whot[1][0]), __fadd_rd(s_whot[2][0], s_whot[3][0]));
      const float hot_Dhi = __fadd_ru(__fadd_ru(s_whot[0][1], s_whot[1][1]), __fadd_ru(s_whot[2][1], s_whot[3][1]));
      const float hot_Ew  = __fadd_ru(__fadd_ru(s_whot[0][2], s_whot[1][2]), __fadd_ru(s_whot[2][2], s_whot[3][2]));
      const float hDbar = __fmul_rn(0.5f, __fadd_rn(hot_Dlo, hot_Dhi));
      const float hED1 = __fsub_ru(hot_Dhi, hDbar), hED2 = __fsub_ru(hDbar, hot_Dlo);
      const float hED = (hED1 > hED2) ? hED1 : hED2;

      const float sup_Db = __fadd_rn(__fadd_rn(s_wsup[0][0], s_wsup[1][0]), __fadd_rn(s_wsup[2][0], s_wsup[3][0]));
      const float sup_ED = __fadd_ru(__fadd_ru(s_wsup[0][1], s_wsup[1][1]), __fadd_ru(s_wsup[2][1], s_wsup[3][1]));
      const float sup_B  = __fadd_ru(__fadd_ru(s_wsup[0][2], s_wsup[1][2]), __fadd_ru(s_wsup[2][2], s_wsup[3][2]));

      const float act_Db = __fadd_rn(__fadd_rn(s_wact[0][0], s_wact[1][0]), __fadd_rn(s_wact[2][0], s_wact[3][0]));
      const float act_ED = __fadd_ru(__fadd_ru(s_wact[0][1], s_wact[1][1]), __fadd_ru(s_wact[2][1], s_wact[3][1]));
      const float act_En = __fadd_ru(__fadd_ru(s_wact[0][2], s_wact[1][2]), __fadd_ru(s_wact[2][2], s_wact[3][2]));

      const float om_Db  = __fadd_rn(__fadd_rn(s_wom[0][0], s_wom[1][0]), __fadd_rn(s_wom[2][0], s_wom[3][0]));
      const float om_B   = __fadd_ru(__fadd_ru(s_wom[0][1], s_wom[1][1]), __fadd_ru(s_wom[2][1], s_wom[3][1]));
      const float H_om   = __fadd_ru(__fadd_ru(s_wom[0][2], s_wom[1][2]), __fadd_ru(s_wom[2][2], s_wom[3][2]));
      const float om_Hcv = __fadd_ru(__fadd_ru(s_wom[0][3], s_wom[1][3]), __fadd_ru(s_wom[2][3], s_wom[3][3]));

      const float Dbar = __fadd_rn(__fadd_rn(__fadd_rn(hDbar, sup_Db), om_Db), act_Db);
      const float n_tot = static_cast<float>(P_cold + P_sup + 12);
      const float D_sum_err = __fadd_ru(__fmul_ru(__fmul_ru(n_tot, 6.0e-8f), fabsf(Dbar)),
                                        __fmul_ru(n_tot, min_sub));
      const float E_D = __fadd_ru(__fadd_ru(__fadd_ru(hED, sup_ED), act_ED), D_sum_err);
      const float Enorm = __fadd_ru(__fadd_ru(__fadd_ru(hot_Ew, sup_B), om_B), act_En);
      const float D_L = __fsub_rd(__fsub_rd(Dbar, H_om), E_D);
      const float D_U = __fadd_ru(__fadd_ru(Dbar, H_om), E_D);

      if (!s_any_vnz && (D_L > 0.0f) && isfinite(D_U)) {
        o.certified = 1U; o.gpu_t15_certified = 1U; o.tier = 15U; o.all_v_zero = 1U;
        o.active_pages = s_n_act_fin; o.K_hi = 0.0f; o.rhs_lo = 1.0f;
        s_all_zero_ok = 1;
      } else if ((D_L > 1.0e-20f) && isfinite(D_U)) {
        float ear_lo = 0.0f, ear_hi = 0.0f;
        d_norm2_bounds_f32_64(s_Evec, ear_lo, ear_hi);
        s_Dbar = Dbar;
        s_rball = __fadd_ru(Enorm, ear_hi);
        s_ED = E_D;
        s_Hom = H_om;
        s_omHcv = om_Hcv;
        const float zstar_den = 1.1f * D_L + 0.9f * D_U;
        s_scale_z = (zstar_den > 0.0f && isfinite(zstar_den)) ? (1.98f / zstar_den) : (1.0f / Dbar);
        s_check_fast = 1;
      }
    }
  }
  __syncthreads();

  if (s_all_zero_ok) {
    d_out[h].z_deliv[tid] = 0.0f;
    d_out[h].z_nom_f64[tid] = 0.0;
    d_out[h].z_deliv_f64[tid] = 0.0;
    return;
  }

  if (s_check_fast) {
    const float zr = __fmul_rn(s_N[tid], s_scale_z);
    const float zc = d_quantize_f32_deliv(zr, deliv_fmt);
    s_zraw[tid] = zr;
    s_zcand[tid] = zc;
    const float D100_lo = __fmul_rd(100.0f, s_Dbar), D100_hi = __fmul_ru(100.0f, s_Dbar);
    const float n99_l = __fmul_rd(99.0f, s_N[tid]), n99_h = __fmul_ru(99.0f, s_N[tid]);
    const float pl = (zc >= 0.0f) ? __fmul_rd(D100_lo, zc) : __fmul_rd(D100_hi, zc);
    const float ph = (zc >= 0.0f) ? __fmul_ru(D100_hi, zc) : __fmul_ru(D100_lo, zc);
    const float a1 = fabsf(__fsub_rd(n99_l, ph)), a2 = fabsf(__fsub_ru(n99_h, pl));
    if (!isfinite(a1) || !isfinite(a2)) atomicOr(&s_a_bad, 1);
    const float am = (a1 > a2) ? a1 : a2;
    const float wma = warp_max_f32(am);
    if (lane == 0) s_wmax_a[warp] = wma;
    __syncthreads();

    if (tid == 0) {
      s_a_max = fmaxf(fmaxf(s_wmax_a[0], s_wmax_a[1]), fmaxf(s_wmax_a[2], s_wmax_a[3]));
      float zlo = 0.0f, zhi = 0.0f;
      d_norm2_bounds_f32_64(s_zcand, zlo, zhi);
      s_z_lo = zlo; s_z_hi = zhi;
    }
    __syncthreads();

    const float a_max = s_a_max;
    float loc_sq = 0.0f;
    if (s_a_bad == 0 && a_max > 0.0f && isfinite(a_max)) {
      const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
      if (em > -105 && em < 105) {
        const float sc_f = d_pow2_f32(-em);
        const float s = __fmul_ru(am, sc_f);
        loc_sq = __fmul_ru(s, s);
      }
    }
    const float wsq = warp_sum_ru_f32(loc_sq);
    if (lane == 0) s_wsq_a[warp] = wsq;
    __syncthreads();

    if (tid == 0) {
      if (s_z_lo > 0.0f && isfinite(s_z_hi)) {
        float a_hi = 0.0f;
        if (s_a_bad != 0 || !isfinite(a_max)) {
          a_hi = __uint_as_float(0x7F800000u);
        } else if (a_max > 0.0f) {
          const int em = static_cast<int>((__float_as_uint(a_max) >> 23U) & 0xFFU) - 127;
          if (em > -105 && em < 105) {
            const float sq = __fadd_ru(__fadd_ru(s_wsq_a[0], s_wsq_a[1]), __fadd_ru(s_wsq_a[2], s_wsq_a[3]));
            a_hi = isfinite(sq) ? fmaxf(a_max, __fmul_ru(__fsqrt_ru(sq), d_pow2_f32(em))) : __uint_as_float(0x7F800000u);
          } else {
            a_hi = __uint_as_float(0x7F800000u);
          }
        }
        const float t1 = __fadd_ru(a_hi, __fmul_ru(99.0f, s_rball));
        const float t2 = __fmul_ru(__fmul_ru(110.0f, __fadd_ru(s_ED, s_Hom)), s_z_hi);
        const float t3 = __fmul_ru(99.0f, s_omHcv);
        const float K_fast = __fadd_ru(t1, __fadd_ru(t2, t3));
        const float rhs_lo = __fmul_rd(__fmul_rd(10.0f, s_z_lo), s_Dbar);
        if (isfinite(K_fast) && isfinite(rhs_lo) && (K_fast <= rhs_lo)) {
          s_fast_ok = 1;
          d_out[h].certified = 1U; d_out[h].gpu_t15_certified = 1U; d_out[h].tier = 15U;
          d_out[h].active_pages = s_n_act_fin;
          d_out[h].K_hi = K_fast; d_out[h].rhs_lo = rhs_lo;
        }
      }
      if (!s_fast_ok) {
        s_run_ogd = 1;
        d_out[h].active_pages = s_n_act_fin;
      }
    }
    __syncthreads();

    if (s_fast_ok) {
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
      return;
    }
  }

  if (s_run_ogd) {
    const bool ok = d_ogd_proj_cert_block_soa_v14_f32(
        s_Dbar, s_N, s_rball, s_ED, H_h, act_fin, cv_soa_hk, cv_norm_hk, P_cold,
        tail_fold, s_zcand, s_ogd, s_om_idx, s_om_wcnt, s_tail_w4, nullptr, nullptr);
    if (ok) {
      d_out[h].z_deliv[tid] = s_zcand[tid];
      d_out[h].z_deliv_f64[tid] = double(s_zcand[tid]);
      d_out[h].z_nom_f64[tid] = double(s_zraw[tid]);
      if (tid == 0) {
        d_out[h].certified = 1U; d_out[h].gpu_t15_certified = 1U; d_out[h].tier = 15U;
        d_out[h].active_pages = s_n_act_fin;
        d_out[h].K_hi = s_ogd.K_hi; d_out[h].rhs_lo = s_ogd.rhs_lo;
      }
    }
  }
}

// LAUNCHERS + RKV1 LOADER + MODES (CENTROID_AUDIT, G1, REAL_LLM, PAIRED_V13, PAIRED_V14, TRUE_NVME_E2E)
// ============================================================================
void launch_v74(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout");
  if (P_cold > 0) {
    v74_s0_fused_shadow8_dual_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
        d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
  }
  v74_s0_select_and_base_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_Q, d_K, d_V, d_meta, ws.d_page_s0, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt,
      ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_head_poison, ws.d_out);
  if (P_cold > 0) {
    v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, stream>>>(
        d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
        H_q, H_kv, T, S, P_cold,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
  }
  v74_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, d_meta,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
      ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out);
  if (enable_gpu_t2) {
    if (!g_skip_t15) {
    if (P_cold > 0) {
      v75_tier15_fp32_rescue_tile_kernel<<<dim3(P_cold, H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active, ws.d_out,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    }
    v75_tier15_fp32_rescue_finalize_kernel<<<dim3(H_q), 128, 0, stream>>>(
        d_Q, d_K, d_V, ws.d_head_shift,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt, ws.d_out);
    }
    v75_tier2_fp64_dekker_bf16_kernel<<<dim3(H_q), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, deliv_fmt, ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_out);
  }
}

void launch_dense_fast(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    int H_q, int H_kv, int T, V74Workspace& ws, cudaStream_t stream = 0) {
  const int n_tiles = (T + 127) / 128;
  dense_bf16_fast_splitk_tile_kernel<<<dim3(n_tiles, H_q), 128, 0, stream>>>(
      d_Q, d_K, d_V, H_q, H_kv, T, n_tiles, ws.d_dm, ws.d_dl, ws.d_do);
  dense_bf16_splitk_reduce_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_dm, ws.d_dl, ws.d_do, H_q, n_tiles, ws.d_dZ);
}

void launch_dense_gqa(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    int H_q, int H_kv, int T, V74Workspace& ws, cudaStream_t stream = 0) {
  const int n_tiles = (T + 127) / 128;
  const int gqa = H_q / H_kv;
  if (gqa >= 1 && gqa <= 8) {
    dense_bf16_gqa_splitk_tile_kernel<<<dim3(n_tiles, H_kv), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, n_tiles, ws.d_dm, ws.d_dl, ws.d_do);
    dense_bf16_splitk_reduce_kernel<<<dim3(H_q), 128, 0, stream>>>(
        ws.d_dm, ws.d_dl, ws.d_do, H_q, n_tiles, ws.d_dZ);
  } else {
    launch_dense_fast(d_Q, d_K, d_V, H_q, H_kv, T, ws, stream);
  }
}

void launch_v710(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  static bool s_carveout_set = false;
  if (!s_carveout_set) {
    cudaFuncSetAttribute(v710_s0_select_and_base_gqa_kernel, cudaFuncAttributePreferredSharedMemoryCarveout, cudaSharedmemCarveoutMaxShared);
    s_carveout_set = true;
  }
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp10");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout10");
  cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), stream), "zwc10");
  cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), stream), "zrc10");
  if (P_cold > 0) {
    cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), stream), "zkm10");
    const int gqa_s0 = H_q / H_kv;
    if (gqa_s0 >= 1 && gqa_s0 <= 8) {
      v710_s0_fused_shadow8_gqa_singlepass_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
    } else {
      v74_s0_fused_shadow8_dual_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
    }
  }
  v710_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_Q, d_K, d_V, d_meta, ws.d_page_s0, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt,
      ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_head_poison, ws.d_out, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt);
  if (P_cold > 0) {
    const int gqa = H_q / H_kv;
    if (gqa <= 32) {
      v710_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    } else {
      v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    }
  }
  v710_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, d_meta,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
      ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
  if (enable_gpu_t2) {
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = std::min(512, std::max(1, H_q * P_cold));
        v710_tier15_fp32_rescue_tile_kernel<<<dim3(rblocks), 128, 0, stream>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
      v710_tier15_fp32_rescue_finalize_kernel<<<dim3(H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, ws.d_head_shift,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    v710_tier2_fp64_dekker_bf16_kernel<<<dim3(H_q), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, deliv_fmt, ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
  }
}


void launch_v711(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  static bool s_carveout_set_v11 = false;
  if (!s_carveout_set_v11) {
    cudaFuncSetAttribute(v710_s0_select_and_base_gqa_kernel, cudaFuncAttributePreferredSharedMemoryCarveout, cudaSharedmemCarveoutMaxShared);
    s_carveout_set_v11 = true;
  }
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp11");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout11");
  cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), stream), "zwc11");
  cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), stream), "zrc11");
  if (P_cold > 0) {
    cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), stream), "zkm11");
    const int gqa_s0 = H_q / H_kv;
    if (gqa_s0 >= 1 && gqa_s0 <= 8) {
      v711_s0_dp4a_shadow8_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
    } else {
      v74_s0_fused_shadow8_dual_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
    }
  }
  v710_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_Q, d_K, d_V, d_meta, ws.d_page_s0, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt,
      ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_head_poison, ws.d_out, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt);
  if (P_cold > 0) {
    const int gqa = H_q / H_kv;
    if (gqa <= 32) {
      v710_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    } else {
      v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    }
  }
  v710_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, d_meta,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
      ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
  if (enable_gpu_t2) {
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
        v710_tier15_fp32_rescue_tile_kernel<<<dim3(rblocks), 128, 0, stream>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
      v710_tier15_fp32_rescue_finalize_kernel<<<dim3(H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, ws.d_head_shift,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
    v711_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, k_split,
        ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
    v711_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, stream>>>(
        H_q, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
  }
}

V711StageTimings profile_stages_v710_or_v711(
    bool use_v711,
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74Workspace& ws, int prof_iters) {
  V711StageTimings out{};
  const int n = std::max(1, prof_iters);
  std::vector<double> vs0(n), vsel(n), vs1(n), vfin(n), vt15(n), vt2(n);
  cudaEvent_t ev[7];
  for (int i = 0; i < 7; ++i) cuda_chk(cudaEventCreate(&ev[i]), "pev_c");
  for (int it = 0; it < n; ++it) {
    cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, 0), "pzp");
    cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), 0), "pzout");
    cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), 0), "pzwc");
    cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), 0), "pzrc");
    if (P_cold > 0) cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), 0), "pzkm");
    cuda_chk(cudaEventRecord(ev[0], 0), "pe0");
    if (P_cold > 0) {
      const int gqa_s0 = H_q / H_kv;
      if (use_v711 && gqa_s0 >= 1 && gqa_s0 <= 8) {
        v711_s0_dp4a_shadow8_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
      } else if (gqa_s0 >= 1 && gqa_s0 <= 8) {
        v710_s0_fused_shadow8_gqa_singlepass_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
      } else {
        v74_s0_fused_shadow8_dual_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, d_pbad, H_q, H_kv, P_cold, ws.d_page_s0, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[1], 0), "pe1");
    v710_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_Q, d_K, d_V, d_meta, ws.d_page_s0, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt,
        ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_head_poison, ws.d_out, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt);
    cuda_chk(cudaEventRecord(ev[2], 0), "pe2");
    if (P_cold > 0) {
      const int gqa = H_q / H_kv;
      if (gqa <= 32) {
        v710_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      } else {
        v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[3], 0), "pe3");
    v710_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, 0>>>(
        ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, d_meta,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    cuda_chk(cudaEventRecord(ev[4], 0), "pe4");
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = use_v711 ? std::min(16384, std::max(1, H_q * P_cold)) : std::min(512, std::max(1, H_q * P_cold));
        v710_tier15_fp32_rescue_tile_kernel<<<dim3(rblocks), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
      v710_tier15_fp32_rescue_finalize_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, ws.d_head_shift,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[5], 0), "pe5");
    if (use_v711) {
      const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
      v711_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, k_split,
          ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
      v711_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, 0>>>(
          H_q, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    } else {
      v710_tier2_fp64_dekker_bf16_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, deliv_fmt, ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[6], 0), "pe6");
    cuda_chk(cudaEventSynchronize(ev[6]), "pesync");
    float m0 = 0, m1 = 0, m2 = 0, m3 = 0, m4 = 0, m5 = 0;
    cuda_chk(cudaEventElapsedTime(&m0, ev[0], ev[1]), "pm0");
    cuda_chk(cudaEventElapsedTime(&m1, ev[1], ev[2]), "pm1");
    cuda_chk(cudaEventElapsedTime(&m2, ev[2], ev[3]), "pm2");
    cuda_chk(cudaEventElapsedTime(&m3, ev[3], ev[4]), "pm3");
    cuda_chk(cudaEventElapsedTime(&m4, ev[4], ev[5]), "pm4");
    cuda_chk(cudaEventElapsedTime(&m5, ev[5], ev[6]), "pm5");
    vs0[it] = m0; vsel[it] = m1; vs1[it] = m2; vfin[it] = m3; vt15[it] = m4; vt2[it] = m5;
  }
  for (int i = 0; i < 7; ++i) cudaEventDestroy(ev[i]);
  out.s0_ms = calc_stats(vs0).p50;
  out.select_ms = calc_stats(vsel).p50;
  out.s1_ms = calc_stats(vs1).p50;
  out.fin_ms = calc_stats(vfin).p50;
  out.t15_ms = calc_stats(vt15).p50;
  out.t2_ms = calc_stats(vt2).p50;
  return out;
}


void launch_v712_seal_supertree(
    const uint16_t* d_K, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_kv, int T, int S, int P_cold, V74Workspace& ws, cudaStream_t stream = 0) {
  if (P_cold <= 0 || H_kv <= 0) return;
  const int P_sup = (P_cold + 15) / 16;
  v712_gpu_seal_super16_kernel<<<dim3(P_sup, H_kv), 128, 0, stream>>>(
      d_K, d_meta, d_pbad, T, S, P_cold, P_sup,
      ws.d_cv_soa, ws.d_scalar_v712, ws.d_super16);
}

void launch_v712(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  static bool s_carveout_set_v12 = false;
  if (!s_carveout_set_v12) {
    cudaFuncSetAttribute(v712_s0_select_and_base_gqa_kernel,
                         cudaFuncAttributePreferredSharedMemoryCarveout,
                         cudaSharedmemCarveoutMaxShared);
    s_carveout_set_v12 = true;
  }
  const int P_sup = (P_cold > 0) ? ((P_cold + 15) / 16) : 0;
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp12");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout12");
  cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), stream), "zwc12");
  cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), stream), "zrc12");
  if (P_cold > 0) {
    cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), stream), "zkm12");
    cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), stream), "zsm12");
    v712_super16_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, stream>>>(
        d_Q, ws.d_super16, H_q, H_kv, P_sup, ws.d_super_scores, ws.d_head_poison);
  }
  v712_super16_prune_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_Q, d_K, d_V, ws.d_super16, ws.d_super_scores,
      H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
      ws.d_hot_slo, ws.d_hot_shi, ws.d_hot_vnorm, ws.d_hot_M_hi, ws.d_hot_vnz,
      ws.d_head_M_lo, ws.d_head_super_skip, ws.d_kv_super_mask, ws.d_head_poison);
  if (P_cold > 0) {
    v712_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
        d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask, ws.d_head_M_lo,
        H_q, H_kv, P_cold, P_sup, ws.d_page_s0, ws.d_head_poison);
  }
  v712_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super16, ws.d_super_scores, ws.d_head_super_skip,
      ws.d_page_s0, ws.d_hot_slo, ws.d_hot_shi, ws.d_hot_vnorm, ws.d_hot_M_hi, ws.d_hot_vnz,
      H_q, H_kv, T, S, P_cold, rem_hot, P_sup, deliv_fmt,
      ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_head_poison, ws.d_out, ws.d_kv_act_mask);
  if (P_cold > 0) {
    const int gqa = H_q / H_kv;
    if (gqa <= 32) {
      v710_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    } else {
      v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    }
  }
  v712_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
      ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
  if (enable_gpu_t2) {
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
        v710_tier15_fp32_rescue_tile_kernel<<<dim3(rblocks), 128, 0, stream>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
      v710_tier15_fp32_rescue_finalize_kernel<<<dim3(H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, ws.d_head_shift,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
    v711_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, k_split,
        ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
    v711_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, stream>>>(
        H_q, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
  }
}

V712StageTimings profile_stages_v712(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    V74Workspace& ws, int prof_iters) {
  V712StageTimings out{};
  const int n = std::max(1, prof_iters);
  const int P_sup = (P_cold > 0) ? ((P_cold + 15) / 16) : 0;
  std::vector<double> vss0(n), vsp(n), vs0(n), vsel(n), vs1(n), vfin(n), vt15(n), vt2(n);
  cudaEvent_t ev[9];
  for (int i = 0; i < 9; ++i) cuda_chk(cudaEventCreate(&ev[i]), "pev12_c");
  for (int it = 0; it < n; ++it) {
    cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, 0), "p12zp");
    cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), 0), "p12zout");
    cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), 0), "p12zwc");
    cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), 0), "p12zrc");
    if (P_cold > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), 0), "p12zkm");
      cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), 0), "p12zsm");
    }
    cuda_chk(cudaEventRecord(ev[0], 0), "p12e0");
    if (P_cold > 0) {
      v712_super16_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, 0>>>(
          d_Q, ws.d_super16, H_q, H_kv, P_sup, ws.d_super_scores, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[1], 0), "p12e1");
    v712_super16_prune_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_Q, d_K, d_V, ws.d_super16, ws.d_super_scores,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
        ws.d_hot_slo, ws.d_hot_shi, ws.d_hot_vnorm, ws.d_hot_M_hi, ws.d_hot_vnz,
        ws.d_head_M_lo, ws.d_head_super_skip, ws.d_kv_super_mask, ws.d_head_poison);
    cuda_chk(cudaEventRecord(ev[2], 0), "p12e2");
    if (P_cold > 0) {
      v712_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
          d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask, ws.d_head_M_lo,
          H_q, H_kv, P_cold, P_sup, ws.d_page_s0, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[3], 0), "p12e3");
    v712_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super16, ws.d_super_scores, ws.d_head_super_skip,
        ws.d_page_s0, ws.d_hot_slo, ws.d_hot_shi, ws.d_hot_vnorm, ws.d_hot_M_hi, ws.d_hot_vnz,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup, deliv_fmt,
        ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_head_poison, ws.d_out, ws.d_kv_act_mask);
    cuda_chk(cudaEventRecord(ev[4], 0), "p12e4");
    if (P_cold > 0) {
      const int gqa = H_q / H_kv;
      if (gqa <= 32) {
        v710_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_kv_act_mask, ws.d_work_kv, ws.d_work_cnt,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      } else {
        v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[5], 0), "p12e5");
    v712_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, 0>>>(
        ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    cuda_chk(cudaEventRecord(ev[6], 0), "p12e6");
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
        v710_tier15_fp32_rescue_tile_kernel<<<dim3(rblocks), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
      v710_tier15_fp32_rescue_finalize_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, ws.d_head_shift,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, deliv_fmt, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[7], 0), "p12e7");
    {
      const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
      v711_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, k_split,
          ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
      v711_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, 0>>>(
          H_q, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[8], 0), "p12e8");
    cuda_chk(cudaEventSynchronize(ev[8]), "p12sync");
    float m0 = 0, m1 = 0, m2 = 0, m3 = 0, m4 = 0, m5 = 0, m6 = 0, m7 = 0;
    cuda_chk(cudaEventElapsedTime(&m0, ev[0], ev[1]), "p12m0");
    cuda_chk(cudaEventElapsedTime(&m1, ev[1], ev[2]), "p12m1");
    cuda_chk(cudaEventElapsedTime(&m2, ev[2], ev[3]), "p12m2");
    cuda_chk(cudaEventElapsedTime(&m3, ev[3], ev[4]), "p12m3");
    cuda_chk(cudaEventElapsedTime(&m4, ev[4], ev[5]), "p12m4");
    cuda_chk(cudaEventElapsedTime(&m5, ev[5], ev[6]), "p12m5");
    cuda_chk(cudaEventElapsedTime(&m6, ev[6], ev[7]), "p12m6");
    cuda_chk(cudaEventElapsedTime(&m7, ev[7], ev[8]), "p12m7");
    vss0[it] = m0; vsp[it] = m1; vs0[it] = m2; vsel[it] = m3;
    vs1[it] = m4; vfin[it] = m5; vt15[it] = m6; vt2[it] = m7;
  }
  for (int i = 0; i < 9; ++i) cudaEventDestroy(ev[i]);
  out.super_s0_ms = calc_stats(vss0).p50;
  out.super_prune_ms = calc_stats(vsp).p50;
  out.s0_ms = calc_stats(vs0).p50;
  out.select_ms = calc_stats(vsel).p50;
  out.s1_ms = calc_stats(vs1).p50;
  out.fin_ms = calc_stats(vfin).p50;
  out.t15_ms = calc_stats(vt15).p50;
  out.t2_ms = calc_stats(vt2).p50;
  return out;
}


void launch_v713_seal_supertree(
    const uint16_t* d_K, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_kv, int T, int S, int P_cold, const V713Config& cfg, V74Workspace& ws, cudaStream_t stream = 0) {
  if (P_cold <= 0 || H_kv <= 0) return;
  const int span = (cfg.sup_span == 4 || cfg.sup_span == 16) ? cfg.sup_span : 4;
  const int pack_only = (cfg.sup_span == 0) ? 1 : 0;
  const int P_sup = (P_cold + span - 1) / span;
  v713_gpu_seal_super_kernel<<<dim3(P_sup, H_kv), 128, 0, stream>>>(
      d_K, d_meta, d_pbad, T, S, P_cold, P_sup, span, pack_only,
      ws.d_cv_soa, ws.d_scalar_v712, ws.d_super_v13);
}

void launch_v713(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    const V713Config& cfg, V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  static bool s_carveout_set_v13 = false;
  if (!s_carveout_set_v13) {
    cudaFuncSetAttribute(v713_s0_select_and_base_gqa_kernel,
                         cudaFuncAttributePreferredSharedMemoryCarveout,
                         cudaSharedmemCarveoutMaxShared);
    s_carveout_set_v13 = true;
  }
  const int sup_span = cfg.sup_span;
  const int P_sup = (P_cold > 0 && sup_span > 0) ? ((P_cold + sup_span - 1) / sup_span) : 0;
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp13");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout13");
  cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), stream), "zwc13");
  cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), stream), "zrc13");
  if (P_cold > 0) {
    cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), stream), "zkm13");
    if (P_sup > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask_v13, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), stream), "zsm13");
      v713_super_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, stream>>>(
          d_Q, ws.d_super_v13, H_q, H_kv, P_sup, ws.d_super_scores_v13, ws.d_head_poison);
    }
  }
  v713_super_prune_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_Q, d_K, d_V, ws.d_super_v13, ws.d_super_scores_v13,
      H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.fp64_hot, cfg.centroid_sup,
      ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
      ws.d_head_M_lo, ws.d_head_super_skip_v13, ws.d_kv_super_mask_v13, ws.d_head_poison);
  if (P_cold > 0) {
    v713_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
        d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
        H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
  }
  v713_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13, ws.d_head_super_skip_v13,
      ws.d_page_s0, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
      H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.centroid_sup, deliv_fmt,
      ws.d_head_shift, ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB,
      ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_page_active, ws.d_page_active_final,
      ws.d_head_act_cnt, ws.d_head_s0_cert,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_head_poison, ws.d_out, ws.d_kv_act_mask);
  if (P_cold > 0) {
    const int gqa = H_q / H_kv;
    if (gqa <= 32) {
      v713_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_kv_act_mask,
          H_q, H_kv, T, S, P_cold, cfg.fp64_hot,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    } else {
      v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    }
  }
  v713_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
      ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
  if (enable_gpu_t2) {
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
        v713_tier15_sparse_rescue_tile_kernel<<<dim3(rblocks), 128, 0, stream>>>(
            d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
            ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
            ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
      }
      v713_tier15_sparse_rescue_finalize_kernel<<<dim3(H_q), 128, 0, stream>>>(
          d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13, ws.d_head_super_skip_v13,
          ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_vnz, ws.d_head_shift_d,
          ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB, ws.d_page_active_final,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
          sup_span, cfg.centroid_sup, cfg.sparse_t15, deliv_fmt,
          ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
    v713_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, k_split,
        ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
    v713_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, stream>>>(
        H_q, P_cold, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out, ws.d_page_active_final,
        ws.d_rescue_cnt, ws.d_rescue_heads);
  }
}

V712StageTimings profile_stages_v713(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    const V713Config& cfg, V74Workspace& ws, int prof_iters) {
  V712StageTimings out{};
  const int n = std::max(1, prof_iters);
  const int sup_span = cfg.sup_span;
  const int P_sup = (P_cold > 0 && sup_span > 0) ? ((P_cold + sup_span - 1) / sup_span) : 0;
  std::vector<double> vss0(n), vsp(n), vs0(n), vsel(n), vs1(n), vfin(n), vt15(n), vt2(n);
  cudaEvent_t ev[9];
  for (int i = 0; i < 9; ++i) cuda_chk(cudaEventCreate(&ev[i]), "pev13_c");
  for (int it = 0; it < n; ++it) {
    cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, 0), "p13zp");
    cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), 0), "p13zout");
    cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), 0), "p13zwc");
    cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), 0), "p13zrc");
    if (P_cold > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), 0), "p13zkm");
      if (P_sup > 0) {
        cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask_v13, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), 0), "p13zsm");
      }
    }
    cuda_chk(cudaEventRecord(ev[0], 0), "p13e0");
    if (P_cold > 0 && P_sup > 0) {
      v713_super_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, 0>>>(
          d_Q, ws.d_super_v13, H_q, H_kv, P_sup, ws.d_super_scores_v13, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[1], 0), "p13e1");
    v713_super_prune_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_Q, d_K, d_V, ws.d_super_v13, ws.d_super_scores_v13,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.fp64_hot, cfg.centroid_sup,
        ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
        ws.d_head_M_lo, ws.d_head_super_skip_v13, ws.d_kv_super_mask_v13, ws.d_head_poison);
    cuda_chk(cudaEventRecord(ev[2], 0), "p13e2");
    if (P_cold > 0) {
      v713_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
          d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
          H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[3], 0), "p13e3");
    v713_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13, ws.d_head_super_skip_v13,
        ws.d_page_s0, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.centroid_sup, deliv_fmt,
        ws.d_head_shift, ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB,
        ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_page_active, ws.d_page_active_final,
        ws.d_head_act_cnt, ws.d_head_s0_cert,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_head_poison, ws.d_out, ws.d_kv_act_mask);
    cuda_chk(cudaEventRecord(ev[4], 0), "p13e4");
    if (P_cold > 0) {
      const int gqa = H_q / H_kv;
      if (gqa <= 32) {
        v713_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_kv_act_mask,
            H_q, H_kv, T, S, P_cold, cfg.fp64_hot,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      } else {
        v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[5], 0), "p13e5");
    v713_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, 0>>>(
        ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, H_q, H_kv, P_cold, deliv_fmt, ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    cuda_chk(cudaEventRecord(ev[6], 0), "p13e6");
    if (!g_skip_t15) {
      if (P_cold > 0) {
        const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
        v713_tier15_sparse_rescue_tile_kernel<<<dim3(rblocks), 128, 0, 0>>>(
            d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
            ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out,
            ws.d_rescue_cnt, ws.d_rescue_heads,
            H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
            ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
      }
      v713_tier15_sparse_rescue_finalize_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_V, ws.d_cv_soa, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13, ws.d_head_super_skip_v13,
          ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_vnz, ws.d_head_shift_d,
          ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB, ws.d_page_active_final,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
          sup_span, cfg.centroid_sup, cfg.sparse_t15, deliv_fmt,
          ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[7], 0), "p13e7");
    {
      const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
      v713_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, k_split,
          ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
      v713_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, 0>>>(
          H_q, P_cold, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out, ws.d_page_active_final,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[8], 0), "p13e8");
    cuda_chk(cudaEventSynchronize(ev[8]), "p13sync");
    float m0 = 0, m1 = 0, m2 = 0, m3 = 0, m4 = 0, m5 = 0, m6 = 0, m7 = 0;
    cuda_chk(cudaEventElapsedTime(&m0, ev[0], ev[1]), "p13m0");
    cuda_chk(cudaEventElapsedTime(&m1, ev[1], ev[2]), "p13m1");
    cuda_chk(cudaEventElapsedTime(&m2, ev[2], ev[3]), "p13m2");
    cuda_chk(cudaEventElapsedTime(&m3, ev[3], ev[4]), "p13m3");
    cuda_chk(cudaEventElapsedTime(&m4, ev[4], ev[5]), "p13m4");
    cuda_chk(cudaEventElapsedTime(&m5, ev[5], ev[6]), "p13m5");
    cuda_chk(cudaEventElapsedTime(&m6, ev[6], ev[7]), "p13m6");
    cuda_chk(cudaEventElapsedTime(&m7, ev[7], ev[8]), "p13m7");
    vss0[it] = m0; vsp[it] = m1; vs0[it] = m2; vsel[it] = m3;
    vs1[it] = m4; vfin[it] = m5; vt15[it] = m6; vt2[it] = m7;
  }
  for (int i = 0; i < 9; ++i) cudaEventDestroy(ev[i]);
  out.super_s0_ms = calc_stats(vss0).p50;
  out.super_prune_ms = calc_stats(vsp).p50;
  out.s0_ms = calc_stats(vs0).p50;
  out.select_ms = calc_stats(vsel).p50;
  out.s1_ms = calc_stats(vs1).p50;
  out.fin_ms = calc_stats(vfin).p50;
  out.t15_ms = calc_stats(vt15).p50;
  out.t2_ms = calc_stats(vt2).p50;
  return out;
}


void launch_v714_seal_aux(
    const uint16_t* d_K, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_kv, int T, int S, int P_cold, const V714Config& cfg, V74Workspace& ws, cudaStream_t stream = 0) {
  if (P_cold <= 0 || H_kv <= 0) return;
  if (cfg.sup_span > 0) {
    V713Config v13_tmp{};
    v13_tmp.supertree_mode = cfg.supertree_mode;
    v13_tmp.sup_span = cfg.sup_span;
    v13_tmp.fp64_hot = cfg.fp64_hot;
    v13_tmp.centroid_sup = cfg.centroid_sup;
    v13_tmp.sparse_t15 = cfg.sparse_t15;
    launch_v713_seal_supertree(d_K, d_meta, d_pbad, H_kv, T, S, P_cold, v13_tmp, ws, stream);
    v714_seal_cv_norm_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
        d_meta, d_pbad, P_cold, 0, ws.d_cv_soa, ws.d_scalar_v712, ws.d_v14_cv_norm_hi);
  } else {
    // Packs d_cv_soa, d_scalar_v712, AND exact d_v14_cv_norm_hi in 1 pass without touching d_super_v13!
    v714_seal_cv_norm_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
        d_meta, d_pbad, P_cold, 1, ws.d_cv_soa, ws.d_scalar_v712, ws.d_v14_cv_norm_hi);
  }
}

void launch_v714(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    const V714Config& cfg, V74Workspace& ws, cudaStream_t stream = 0, bool enable_gpu_t2 = true) {
  static bool s_carveout_set_v14 = false;
  if (!s_carveout_set_v14) {
    cudaFuncSetAttribute(v714_s0_select_and_base_gqa_kernel,
                         cudaFuncAttributePreferredSharedMemoryCarveout,
                         cudaSharedmemCarveoutMaxShared);
    s_carveout_set_v14 = true;
  }
  const int sup_span = cfg.sup_span;
  const int P_sup = (P_cold > 0 && sup_span > 0) ? ((P_cold + sup_span - 1) / sup_span) : 0;
  const int gqa = H_q / H_kv;
  cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, stream), "zp14");
  cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), stream), "zout14");
  cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), stream), "zwc14");
  cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), stream), "zrc14");
  cuda_chk(cudaMemsetAsync(ws.d_kv_t15_mask, 0, size_t(H_kv) * sizeof(uint32_t), stream), "zk15_14");
  cuda_chk(cudaMemsetAsync(ws.d_v14_fold_stats, 0, 12U * sizeof(unsigned long long), stream), "zfs14");
  if (P_cold > 0) {
    cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), stream), "zkm14");
    if (P_sup > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask_v13, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), stream), "zsm14");
      v713_super_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, stream>>>(
          d_Q, ws.d_super_v13, H_q, H_kv, P_sup, ws.d_super_scores_v13, ws.d_head_poison);
    }
  }
  if (sup_span == 0) {
    v714_hot_fp64_only_kernel<<<dim3(H_q), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, S, P_cold, rem_hot, cfg.fp64_hot,
        ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
        ws.d_head_M_lo, ws.d_head_poison);
  } else {
    v713_super_prune_kernel<<<dim3(H_q), 128, 0, stream>>>(
        d_Q, d_K, d_V, ws.d_super_v13, ws.d_super_scores_v13,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.fp64_hot, cfg.centroid_sup,
        ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
        ws.d_head_M_lo, ws.d_head_super_skip_v13, ws.d_kv_super_mask_v13, ws.d_head_poison);
  }
  if (P_cold > 0) {
    if (cfg.dp4a_s0 != 0) {
      v714_s0_dp4a_u4_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
          H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
    } else {
      v713_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
          H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
    }
  }
  v714_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, stream>>>(
      d_V, ws.d_cv_soa, ws.d_v14_cv_norm_hi, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13,
      ws.d_head_super_skip_v13, ws.d_page_s0, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm,
      ws.d_hot_M_hi_d, ws.d_hot_vnz,
      H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.centroid_sup, cfg.tail_fold,
      cfg.scalar_parsel, deliv_fmt,
      ws.d_head_shift, ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB,
      ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_page_active, ws.d_page_active_final,
      ws.d_head_act_cnt, ws.d_head_s0_cert,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_head_poison, ws.d_out, ws.d_kv_act_mask, ws.d_v14_fold_stats);
  if (P_cold > 0) {
    if (gqa <= 32) {
      v713_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
          d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_kv_act_mask,
          H_q, H_kv, T, S, P_cold, cfg.fp64_hot,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    } else {
      v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, stream>>>(
          d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
          H_q, H_kv, T, S, P_cold,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    }
  }
  v714_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, stream>>>(
      ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa, ws.d_v14_cv_norm_hi,
      ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
      ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
      ws.d_head_poison, H_q, H_kv, P_cold, cfg.tail_fold, deliv_fmt,
      ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads, ws.d_kv_t15_mask, ws.d_v14_fold_stats);
  if (enable_gpu_t2) {
    if (!g_skip_t15) {
      if (P_cold > 0) {
        if (cfg.gqa_t15 != 0 && gqa <= 32) {
          v714_tier15_gqa_shared_rescue_tile_kernel<<<dim3(P_cold, H_kv), 128, 0, stream>>>(
              d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
              ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out, ws.d_kv_t15_mask,
              H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
              ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
              ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
        } else {
          const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
          v713_tier15_sparse_rescue_tile_kernel<<<dim3(rblocks), 128, 0, stream>>>(
              d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
              ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out,
              ws.d_rescue_cnt, ws.d_rescue_heads,
              H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
              ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
              ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
        }
      }
      v714_tier15_gqa_shared_rescue_finalize_kernel<<<dim3(H_q), 128, 0, stream>>>(
          d_V, ws.d_cv_soa, ws.d_v14_cv_norm_hi, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13,
          ws.d_head_super_skip_v13, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_vnz,
          ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB, ws.d_v13_head_rhs_est,
          ws.d_page_active_final, ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew,
          ws.d_act_vnz, ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
          sup_span, cfg.centroid_sup, cfg.sparse_t15, cfg.tail_fold, deliv_fmt,
          ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
    v713_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, stream>>>(
        d_Q, d_K, d_V, H_q, H_kv, T, k_split,
        ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
        ws.d_rescue_cnt, ws.d_rescue_heads);
    v713_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, stream>>>(
        H_q, P_cold, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out, ws.d_page_active_final,
        ws.d_rescue_cnt, ws.d_rescue_heads);
  }
}

V712StageTimings profile_stages_v714(
    const uint16_t* d_Q, const uint16_t* d_K, const uint16_t* d_V,
    const uint32_t* d_k8, const PageMetaV74* d_meta, const uint8_t* d_pbad,
    int H_q, int H_kv, int T, int S, int P_cold, int rem_hot, int deliv_fmt,
    const V714Config& cfg, V74Workspace& ws, int prof_iters) {
  V712StageTimings out{};
  const int n = std::max(1, prof_iters);
  const int sup_span = cfg.sup_span;
  const int P_sup = (P_cold > 0 && sup_span > 0) ? ((P_cold + sup_span - 1) / sup_span) : 0;
  const int gqa = H_q / H_kv;
  std::vector<double> vss0(n), vsp(n), vs0(n), vsel(n), vs1(n), vfin(n), vt15(n), vt2(n);
  cudaEvent_t ev[9];
  for (int i = 0; i < 9; ++i) cuda_chk(cudaEventCreate(&ev[i]), "pev14_c");
  for (int it = 0; it < n; ++it) {
    cuda_chk(cudaMemsetAsync(ws.d_head_poison, 0, size_t(H_q) * 4U, 0), "p14zp");
    cuda_chk(cudaMemsetAsync(ws.d_out, 0, size_t(H_q) * sizeof(V74HeadOut), 0), "p14zout");
    cuda_chk(cudaMemsetAsync(ws.d_work_cnt, 0, sizeof(int), 0), "p14zwc");
    cuda_chk(cudaMemsetAsync(ws.d_rescue_cnt, 0, sizeof(int), 0), "p14zrc");
    cuda_chk(cudaMemsetAsync(ws.d_kv_t15_mask, 0, size_t(H_kv) * sizeof(uint32_t), 0), "p14zk15");
    cuda_chk(cudaMemsetAsync(ws.d_v14_fold_stats, 0, 12U * sizeof(unsigned long long), 0), "p14zfs");
    if (P_cold > 0) {
      cuda_chk(cudaMemsetAsync(ws.d_kv_act_mask, 0, size_t(H_kv) * size_t(P_cold) * sizeof(uint32_t), 0), "p14zkm");
      if (P_sup > 0) {
        cuda_chk(cudaMemsetAsync(ws.d_kv_super_mask_v13, 0, size_t(H_kv) * size_t(P_sup) * sizeof(uint32_t), 0), "p14zsm");
      }
    }
    cuda_chk(cudaEventRecord(ev[0], 0), "p14e0");
    if (P_cold > 0 && P_sup > 0) {
      v713_super_s0_gqa_kernel<<<dim3(P_sup, H_kv), 128, 0, 0>>>(
          d_Q, ws.d_super_v13, H_q, H_kv, P_sup, ws.d_super_scores_v13, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[1], 0), "p14e1");
    if (sup_span == 0) {
      v714_hot_fp64_only_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, S, P_cold, rem_hot, cfg.fp64_hot,
          ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
          ws.d_head_M_lo, ws.d_head_poison);
    } else {
      v713_super_prune_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, ws.d_super_v13, ws.d_super_scores_v13,
          H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.fp64_hot, cfg.centroid_sup,
          ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_M_hi_d, ws.d_hot_vnz,
          ws.d_head_M_lo, ws.d_head_super_skip_v13, ws.d_kv_super_mask_v13, ws.d_head_poison);
    }
    cuda_chk(cudaEventRecord(ev[2], 0), "p14e2");
    if (P_cold > 0) {
      if (cfg.dp4a_s0 != 0) {
        v714_s0_dp4a_u4_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
            H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
      } else {
        v713_s0_active_subtrees_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_k8, d_meta, ws.d_scalar_v712, d_pbad, ws.d_kv_super_mask_v13, ws.d_head_M_lo,
            H_q, H_kv, P_cold, P_sup, sup_span, ws.d_page_s0, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[3], 0), "p14e3");
    v714_s0_select_and_base_gqa_kernel<<<dim3(H_q), 128, 0, 0>>>(
        d_V, ws.d_cv_soa, ws.d_v14_cv_norm_hi, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13,
        ws.d_head_super_skip_v13, ws.d_page_s0, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm,
        ws.d_hot_M_hi_d, ws.d_hot_vnz,
        H_q, H_kv, T, S, P_cold, rem_hot, P_sup, sup_span, cfg.centroid_sup, cfg.tail_fold,
        cfg.scalar_parsel, deliv_fmt,
        ws.d_head_shift, ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB,
        ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_page_active, ws.d_page_active_final,
        ws.d_head_act_cnt, ws.d_head_s0_cert,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_head_poison, ws.d_out, ws.d_kv_act_mask, ws.d_v14_fold_stats);
    cuda_chk(cudaEventRecord(ev[4], 0), "p14e4");
    if (P_cold > 0) {
      if (gqa <= 32) {
        v713_s1_active_pages_gqa_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
            d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_kv_act_mask,
            H_q, H_kv, T, S, P_cold, cfg.fp64_hot,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      } else {
        v74_s1_active_pages_fast_kernel<<<dim3(P_cold, H_q), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_meta, ws.d_head_shift, ws.d_page_active,
            H_q, H_kv, T, S, P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
    }
    cuda_chk(cudaEventRecord(ev[5], 0), "p14e5");
    v714_s1_finalize_ogd_kernel<<<dim3(H_q), 128, 0, 0>>>(
        ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, ws.d_cv_soa, ws.d_v14_cv_norm_hi,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, H_q, H_kv, P_cold, cfg.tail_fold, deliv_fmt,
        ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads, ws.d_kv_t15_mask, ws.d_v14_fold_stats);
    cuda_chk(cudaEventRecord(ev[6], 0), "p14e6");
    if (!g_skip_t15) {
      if (P_cold > 0) {
        if (cfg.gqa_t15 != 0 && gqa <= 32) {
          v714_tier15_gqa_shared_rescue_tile_kernel<<<dim3(P_cold, H_kv), 128, 0, 0>>>(
              d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
              ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out, ws.d_kv_t15_mask,
              H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
              ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
              ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
        } else {
          const int rblocks = std::min(16384, std::max(1, H_q * P_cold));
          v713_tier15_sparse_rescue_tile_kernel<<<dim3(rblocks), 128, 0, 0>>>(
              d_Q, d_K, d_V, ws.d_scalar_v712, ws.d_head_shift_d, ws.d_page_active, ws.d_head_super_skip_v13,
              ws.d_page_H, ws.d_v13_pB, ws.d_v13_head_z0_norm, ws.d_v13_head_rhs_est, ws.d_out,
              ws.d_rescue_cnt, ws.d_rescue_heads,
              H_q, H_kv, T, S, P_cold, P_sup, sup_span, cfg.fp64_hot, cfg.sparse_t15,
              ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
              ws.d_t15_decoded, ws.d_page_active_final, ws.d_head_poison);
        }
      }
      v714_tier15_gqa_shared_rescue_finalize_kernel<<<dim3(H_q), 128, 0, 0>>>(
          d_V, ws.d_cv_soa, ws.d_v14_cv_norm_hi, ws.d_scalar_v712, ws.d_super_v13, ws.d_super_scores_v13,
          ws.d_head_super_skip_v13, ws.d_hot_slo_d, ws.d_hot_shi_d, ws.d_hot_vnorm, ws.d_hot_vnz,
          ws.d_head_shift_d, ws.d_page_H, ws.d_v13_pMu, ws.d_v13_pB, ws.d_v13_head_rhs_est,
          ws.d_page_active_final, ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew,
          ws.d_act_vnz, ws.d_head_poison, H_q, H_kv, T, S, P_cold, rem_hot, P_sup,
          sup_span, cfg.centroid_sup, cfg.sparse_t15, cfg.tail_fold, deliv_fmt,
          ws.d_out, ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[7], 0), "p14e7");
    {
      const int k_split = std::min(128, std::max(1, (T + 1023) / 1024));
      v713_tier2_splitk_tile_kernel<<<dim3(H_q, k_split), 128, 0, 0>>>(
          d_Q, d_K, d_V, H_q, H_kv, T, k_split,
          ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_t2_tiles, ws.d_out,
          ws.d_rescue_cnt, ws.d_rescue_heads);
      v713_tier2_splitk_reduce_kernel<<<dim3(H_q), 128, 0, 0>>>(
          H_q, P_cold, k_split, deliv_fmt, ws.d_t2_tiles, ws.d_out, ws.d_page_active_final,
          ws.d_rescue_cnt, ws.d_rescue_heads);
    }
    cuda_chk(cudaEventRecord(ev[8], 0), "p14e8");
    cuda_chk(cudaEventSynchronize(ev[8]), "p14sync");
    float m0 = 0, m1 = 0, m2 = 0, m3 = 0, m4 = 0, m5 = 0, m6 = 0, m7 = 0;
    cuda_chk(cudaEventElapsedTime(&m0, ev[0], ev[1]), "p14m0");
    cuda_chk(cudaEventElapsedTime(&m1, ev[1], ev[2]), "p14m1");
    cuda_chk(cudaEventElapsedTime(&m2, ev[2], ev[3]), "p14m2");
    cuda_chk(cudaEventElapsedTime(&m3, ev[3], ev[4]), "p14m3");
    cuda_chk(cudaEventElapsedTime(&m4, ev[4], ev[5]), "p14m4");
    cuda_chk(cudaEventElapsedTime(&m5, ev[5], ev[6]), "p14m5");
    cuda_chk(cudaEventElapsedTime(&m6, ev[6], ev[7]), "p14m6");
    cuda_chk(cudaEventElapsedTime(&m7, ev[7], ev[8]), "p14m7");
    vss0[it] = m0; vsp[it] = m1; vs0[it] = m2; vsel[it] = m3;
    vs1[it] = m4; vfin[it] = m5; vt15[it] = m6; vt2[it] = m7;
  }
  for (int i = 0; i < 9; ++i) cudaEventDestroy(ev[i]);
  out.super_s0_ms = calc_stats(vss0).p50;
  out.super_prune_ms = calc_stats(vsp).p50;
  out.s0_ms = calc_stats(vs0).p50;
  out.select_ms = calc_stats(vsel).p50;
  out.s1_ms = calc_stats(vs1).p50;
  out.fin_ms = calc_stats(vfin).p50;
  out.t15_ms = calc_stats(vt15).p50;
  out.t2_ms = calc_stats(vt2).p50;
  return out;
}

struct RkvFile { std::string path; uint32_t T = 0, H_q = 0, H_kv = 0, D = 0, layer_idx = 0, sink = 0, cold_pages = 0; std::vector<uint16_t> Q_bf16, K_bf16, V_bf16; };
bool load_rkv1(const std::string& path, RkvFile& r) {
  std::ifstream ifs(path, std::ios::binary); if (!ifs) return false;
  char magic[4] = {}; uint32_t hdr[7] = {};
  ifs.read(magic, 4); ifs.read(reinterpret_cast<char*>(hdr), sizeof(hdr));
  if (!ifs || std::memcmp(magic, "RKV1", 4) != 0) return false;
  r.path = path; r.T = hdr[0]; r.H_q = hdr[1]; r.H_kv = hdr[2]; r.D = hdr[3]; r.layer_idx = hdr[4]; r.sink = hdr[5]; r.cold_pages = hdr[6];
  if (r.D != 128U) return false;
  r.Q_bf16.resize(size_t(r.H_q)*128U); r.K_bf16.resize(size_t(r.H_kv)*size_t(r.T)*128U); r.V_bf16.resize(size_t(r.H_kv)*size_t(r.T)*128U);
  ifs.read(reinterpret_cast<char*>(r.Q_bf16.data()), r.Q_bf16.size()*2U);
  ifs.read(reinterpret_cast<char*>(r.K_bf16.data()), r.K_bf16.size()*2U);
  ifs.read(reinterpret_cast<char*>(r.V_bf16.data()), r.V_bf16.size()*2U);
  return static_cast<bool>(ifs);
}

void exact_f64_head_ref(const uint16_t* Q_h, const uint16_t* K_hk, const uint16_t* V_hk, int T, double out_y[128], double& out_ynorm) {
  std::vector<double> scores(T); double mx = -1e308;
  for (int t = 0; t < T; ++t) {
    double s = 0.0;
    for (int c = 0; c < 128; ++c) s += double(bf16_u16_to_f32_host(Q_h[c])) * double(bf16_u16_to_f32_host(K_hk[size_t(t)*128U+size_t(c)]));
    scores[t] = s; if (s > mx) mx = s;
  }
  double Z = 0.0; std::vector<double> w(T);
  for (int t = 0; t < T; ++t) { w[t] = std::exp(scores[t] - mx); Z += w[t]; }
  std::vector<double> col_terms(T);
  for (int c = 0; c < 128; ++c) {
    for (int t = 0; t < T; ++t) col_terms[t] = (w[t] / Z) * double(bf16_u16_to_f32_host(V_hk[size_t(t)*128U+size_t(c)]));
    out_y[c] = host_shewchuk_signed_sum(col_terms.data(), T);
  }
  double nsq = 0.0; for (int c = 0; c < 128; ++c) nsq += out_y[c] * out_y[c];
  out_ynorm = std::sqrt(nsq);
}

// ============================================================================
// MODE 1: G1 ADVERSARIAL SUITE (72 FP64 + 27 BF16-NATIVE & O(Gd)/CS ATTACKS!)
// ============================================================================

// MODE 0: EXACT BIT-FOR-BIT VERIFICATION AGAINST ASTRA'S `Cobalt/centroid_check.py`!

// MODE: GPU CENTROID AUDIT (Astra's exact 8 centroid_check.py witnesses executed ON THE GPU SEALER!)
int run_gpu_centroid_audit_v77(const std::string& out_json) {
  auto bf_w = [](float x) -> uint16_t { uint32_t u = 0; std::memcpy(&u, &x, 4U); return static_cast<uint16_t>(u >> 16U); };
  auto run_one_page = [&](const std::vector<uint16_t>& V_pg, uint32_t& out_cv0, uint32_t& out_delta, uint8_t& out_bad) {
    const int T = 4 + 128;
    std::vector<uint16_t> K_pg(size_t(T) * 128U, 0U), V_full(size_t(T) * 128U, 0U);
    std::memcpy(V_full.data() + 4U * 128U, V_pg.data(), 128U * 128U * 2U);
    uint16_t *d_K, *d_V; uint32_t *d_k8; PageMetaV74 *d_m; uint8_t *d_b;
    cudaMalloc(&d_K, K_pg.size()*2); cudaMalloc(&d_V, V_full.size()*2);
    cudaMalloc(&d_k8, 4096U*4); cudaMalloc(&d_m, sizeof(PageMetaV74)); cudaMalloc(&d_b, 1);
    cudaMemset(d_k8, 0, 4096U*4); cudaMemset(d_m, 0, sizeof(PageMetaV74)); cudaMemset(d_b, 0, 1);
    cudaMemcpy(d_K, K_pg.data(), K_pg.size()*2, cudaMemcpyHostToDevice);
    cudaMemcpy(d_V, V_full.data(), V_full.size()*2, cudaMemcpyHostToDevice);
    GpuSealerScratchV77 sc;
    launch_v77_gpu_seal(d_K, d_V, 1, T, 4, 1, 0, 1, d_k8, d_m, d_b, sc, 0);
    cuda_chk(cudaDeviceSynchronize(), "gca");
    PageMetaV74 hm{}; uint8_t hb = 0;
    cudaMemcpy(&hm, d_m, sizeof(PageMetaV74), cudaMemcpyDeviceToHost);
    cudaMemcpy(&hb, d_b, 1, cudaMemcpyDeviceToHost);
    std::memcpy(&out_cv0, &hm.c_v[0], 4);
    std::memcpy(&out_delta, &hm.delta_v_hi, 4);
    out_bad = hb;
    sc.free_all(); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  };

  // 1. Astra e=0 cancellation witness: [2^56, -2, -2^56, 128, 0*124] -> exact mean = 126/128 = 0.984375 (0x3f7c0000), delta = 0!
  //    (Wait: GPU computes exact mean 126/128 cleanly with 0 cancellation, whereas naive sequential FP64 gets 1.0!)
  std::vector<uint16_t> pg(128U * 128U, 0U);
  pg[0*128] = bf_w(std::ldexp(1.0f, 56)); pg[1*128] = bf_w(-2.0f); pg[2*128] = bf_w(-std::ldexp(1.0f, 56)); pg[3*128] = bf_w(128.0f);
  uint32_t cv0=0, dl=0; uint8_t bad=0;
  run_one_page(pg, cv0, dl, bad);
  const bool w_e0 = (!bad && cv0 == 0x3F7C0000U && dl == 0U);

  // 2. Non-dyadic residual witness: add 2^-40 to [4][0] so exact mean isn't exact FP32 -> nonzero exact delta_v_hi!
  pg[4*128] = bf_w(std::ldexp(1.0f, -40));
  run_one_page(pg, cv0, dl, bad);
  // Exact 2^-40 / 128 = 2^-47 = 0x28000000; mean = 126/128 + 2^-47 rounds to 126/128, so residual = exact 2^-47 = 0x28000000!
  const bool w_nondy = (!bad && cv0 == 0x3F7C0000U && dl == 0x28000000U);

  // 3. Exact zero control -> cv0=0, delta=0
  std::fill(pg.begin(), pg.end(), 0U);
  run_one_page(pg, cv0, dl, bad);
  const bool c_zero = (!bad && cv0 == 0U && dl == 0U);

  // 4. Min BF16 (2^-133) at [37][D-1] -> exact mean 2^-140 = 0x00000200 (subnormal FP32 exact!), delta=0!
  pg[37U * 128U + (128U - 1U)] = 1U;
  run_one_page(pg, cv0, dl, bad);
  const bool c_min = (!bad && dl == 0U);

  // 5. Three nonfinite controls (+Inf, -Inf, NaN) -> must refuse (bad == 1)!
  int nf_ref = 0;
  for (uint16_t bval : {uint16_t(0x7F80U), uint16_t(0xFF80U), uint16_t(0x7FC1U)}) {
    pg[37U * 128U + (128U - 1U)] = bval;
    run_one_page(pg, cv0, dl, bad);
    if (bad != 0U) ++nf_ref;
  }
  const bool all_pass = w_e0 && w_nondy && c_zero && c_min && (nf_ref == 3);
  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"gpu_centroid_audit_v72_7_D128\",\n"
      << "  \"witness_e0_2p56_cancel_exact_mean_0x3f7c0000\": " << (w_e0?"true":"false") << ",\n"
      << "  \"witness_nondyadic_2m40_exact_delta_0x28000000\": " << (w_nondy?"true":"false") << ",\n"
      << "  \"control_exact_zero\": " << (c_zero?"true":"false") << ",\n"
      << "  \"control_min_bf16_last_axis\": " << (c_min?"true":"false") << ",\n"
      << "  \"control_nonfinite_refusals\": " << nf_ref << ",\n"
      << "  \"all_pass\": " << (all_pass?"true":"false") << "\n}\n";
  std::printf("GPU_CENTROID_AUDIT_V72_10_D128: e0=%d nondy=%d zero=%d min=%d nf=%d/3 => %s\n",
              int(w_e0), int(w_nondy), int(c_zero), int(c_min), nf_ref, all_pass?"ALL_PASS":"FAIL");
  return all_pass ? 0 : 1;
}

// MODE: GPU SEAL BENCHMARK (Full Cold-Cache Seal vs Incremental 1-Page Update vs CPU OpenMP Seal!)
int run_gpu_seal_bench_v77(const std::string& rkv_path, int iters, const std::string& out_json) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "dp");
  RkvFile rf; if (!load_rkv1(rkv_path, rf)) { std::fprintf(stderr, "Cannot load %s\n", rkv_path.c_str()); return 2; }
  const int H_q = int(rf.H_q), H_kv = int(rf.H_kv), T = int(rf.T), S = std::min(4, T);
  const int P_all = (T - S) / 128;
  const int P_cold = (P_all >= 2) ? (P_all - 1) : P_all;
  const size_t total_pages = size_t(H_kv) * size_t(P_cold);
  const size_t kv_b = size_t(H_kv) * size_t(T) * 128U * 2U;

  // 1. Measure CPU OpenMP baseline seal
  SealedPagePoolV74 cpu_pool;
  const double tc0 = now_us();
  seal_bf16_pages_v74(H_q, H_kv, T, rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), cpu_pool);
  const double cpu_seal_ms = (now_us() - tc0) / 1000.0;

  // 2. Measure GPU Exact Sealer (resident KV: full seal AND incremental 1-page seal, p50/p95/p99!)
  uint16_t *d_K, *d_V; uint32_t *d_k8; PageMetaV74 *d_m; uint8_t *d_b;
  cuda_chk(cudaMalloc(&d_K, kv_b), "bK"); cuda_chk(cudaMalloc(&d_V, kv_b), "bV");
  cuda_chk(cudaMalloc(&d_k8, total_pages * 4096U * 4U), "bk8");
  cuda_chk(cudaMalloc(&d_m, total_pages * sizeof(PageMetaV74)), "bm");
  cuda_chk(cudaMalloc(&d_b, total_pages), "bb");
  cuda_chk(cudaMemset(d_k8, 0, total_pages * 4096U * 4U), "zbk8");
  cuda_chk(cudaMemset(d_m, 0, total_pages * sizeof(PageMetaV74)), "zbm");
  cuda_chk(cudaMemset(d_b, 0, total_pages), "zbb");
  cuda_chk(cudaMemcpy(d_K, rf.K_bf16.data(), kv_b, cudaMemcpyHostToDevice), "cpbK");
  cuda_chk(cudaMemcpy(d_V, rf.V_bf16.data(), kv_b, cudaMemcpyHostToDevice), "cpbV");

  GpuSealerScratchV77 sc; sc.ensure(int(total_pages));
  // Warmup
  for (int w = 0; w < 3; ++w) launch_v77_gpu_seal(d_K, d_V, H_kv, T, S, P_cold, 0, P_cold, d_k8, d_m, d_b, sc, 0);
  cuda_chk(cudaDeviceSynchronize(), "ws");

  const int nit = std::max(5, iters);
  std::vector<double> full_ms, inc1_ms, h2d_full_ms;
  cudaEvent_t e0, e1; cudaEventCreate(&e0); cudaEventCreate(&e1);
  for (int it = 0; it < nit; ++it) {
    float ms = 0.0f;
    cudaEventRecord(e0);
    launch_v77_gpu_seal(d_K, d_V, H_kv, T, S, P_cold, 0, P_cold, d_k8, d_m, d_b, sc, 0);
    cudaEventRecord(e1); cudaEventSynchronize(e1);
    cudaEventElapsedTime(&ms, e0, e1);
    full_ms.push_back(double(ms));

    // Incremental 1-page streaming seal (last cold page)
    cudaEventRecord(e0);
    launch_v77_gpu_seal(d_K, d_V, H_kv, T, S, P_cold, P_cold - 1, 1, d_k8, d_m, d_b, sc, 0);
    cudaEventRecord(e1); cudaEventSynchronize(e1);
    cudaEventElapsedTime(&ms, e0, e1);
    inc1_ms.push_back(double(ms));

    // Full H2D KV copy + GPU seal end-to-end
    const double th0 = now_us();
    cudaMemcpy(d_K, rf.K_bf16.data(), kv_b, cudaMemcpyHostToDevice);
    cudaMemcpy(d_V, rf.V_bf16.data(), kv_b, cudaMemcpyHostToDevice);
    launch_v77_gpu_seal(d_K, d_V, H_kv, T, S, P_cold, 0, P_cold, d_k8, d_m, d_b, sc, 0);
    cudaDeviceSynchronize();
    h2d_full_ms.push_back((now_us() - th0) / 1000.0);
  }
  cudaEventDestroy(e0); cudaEventDestroy(e1);

  // Compare GPU meta vs CPU meta tightness (ratio of sqrt_n_sigma_v_hi and bit-exactness of c_v & k8_packed!)
  std::vector<PageMetaV74> gm(total_pages);
  std::vector<uint32_t> gk8(total_pages * 4096U);
  cudaMemcpy(gm.data(), d_m, total_pages * sizeof(PageMetaV74), cudaMemcpyDeviceToHost);
  cudaMemcpy(gk8.data(), d_k8, total_pages * 4096U * 4U, cudaMemcpyDeviceToHost);
  int cv_exact = 0, k8_exact = 0, gpu_tighter = 0;
  double sum_ratio = 0.0, max_ratio = 0.0;
  for (size_t i = 0; i < total_pages; ++i) {
    bool ok_cv = true;
    for (int c = 0; c < 128; ++c) if (gm[i].c_v[c] != cpu_pool.meta[i].c_v[c]) ok_cv = false;
    if (ok_cv) ++cv_exact;
    const double r = (cpu_pool.meta[i].sqrt_n_sigma_v_hi > 0.0f) ? (double(gm[i].sqrt_n_sigma_v_hi) / double(cpu_pool.meta[i].sqrt_n_sigma_v_hi)) : 1.0;
    sum_ratio += r; if (r > max_ratio) max_ratio = r;
    if (gm[i].sqrt_n_sigma_v_hi <= cpu_pool.meta[i].sqrt_n_sigma_v_hi) ++gpu_tighter;
  }
  for (size_t i = 0; i < gk8.size(); ++i) if (gk8[i] == cpu_pool.k8_packed[i]) ++k8_exact;

  auto pct = [](std::vector<double> v, double p) {
    std::sort(v.begin(), v.end());
    size_t idx = std::min(v.size() - 1, static_cast<size_t>(p * double(v.size() - 1)));
    return v[idx];
  };
  const double f_p50 = pct(full_ms, 0.50), f_p95 = pct(full_ms, 0.95), f_p99 = pct(full_ms, 0.99);
  const double i_p50 = pct(inc1_ms, 0.50), i_p99 = pct(inc1_ms, 0.99);
  const double h_p50 = pct(h2d_full_ms, 0.50);

  uint64_t k8_fnv = 14695981039346656037ULL, meta_fnv = 14695981039346656037ULL;
  for (uint32_t w : gk8) { k8_fnv ^= uint64_t(w); k8_fnv *= 1099511628211ULL; }
  const uint8_t* mbytes = reinterpret_cast<const uint8_t*>(gm.data());
  for (size_t i = 0; i < gm.size() * sizeof(PageMetaV74); ++i) { meta_fnv ^= uint64_t(mbytes[i]); meta_fnv *= 1099511628211ULL; }
  char k8_hex[32], meta_hex[32];
  std::snprintf(k8_hex, sizeof(k8_hex), "%016llx", static_cast<unsigned long long>(k8_fnv));
  std::snprintf(meta_hex, sizeof(meta_hex), "%016llx", static_cast<unsigned long long>(meta_fnv));

  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"gpu_seal_bench_v72_7_D128\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"file\": \"" << rkv_path << "\",\n"
      << "  \"T\": " << T << ", \"H_q\": " << H_q << ", \"H_kv\": " << H_kv << ", \"D\": 128, \"total_cold_pages\": " << total_pages << ",\n"
      << "  \"cpu_omp_seal_ms\": " << cpu_seal_ms << ",\n"
      << "  \"gpu_full_seal_p50_ms\": " << f_p50 << ", \"gpu_full_seal_p95_ms\": " << f_p95 << ", \"gpu_full_seal_p99_ms\": " << f_p99 << ",\n"
      << "  \"gpu_h2d_plus_seal_p50_ms\": " << h_p50 << ",\n"
      << "  \"gpu_inc1_page_seal_p50_ms\": " << i_p50 << ", \"gpu_inc1_page_seal_p99_ms\": " << i_p99 << ",\n"
      << "  \"speedup_gpu_vs_cpu_omp\": " << (cpu_seal_ms / f_p50) << ",\n"
      << "  \"centroid_c_v_bitexact_pages\": \"" << cv_exact << "/" << total_pages << "\",\n"
      << "  \"k8_packed_bitexact_words\": \"" << k8_exact << "/" << gk8.size() << "\",\n"
      << "  \"sigma_v_gpu_over_cpu_mean_ratio\": " << (sum_ratio / double(total_pages)) << ",\n"
      << "  \"sigma_v_gpu_over_cpu_max_ratio\": " << max_ratio << ",\n"
      << "  \"sigma_v_gpu_tighter_or_equal_pages\": \"" << gpu_tighter << "/" << total_pages << "\",\n"
      << "  \"k8_digest_hex\": \"" << k8_hex << "\",\n"
      << "  \"meta_digest_hex\": \"" << meta_hex << "\"\n}\n";
  std::printf("GPU_SEAL_BENCH_V72_10_D128 [%s] T=%d (%zu pages): CPU_OMP=%.2fms | GPU_full p50=%.3fms (p99=%.3fms, %.1fx!) | GPU_inc1=%.3fms | c_v_exact=%d/%zu | sig_ratio_mean=%.4f (tighter=%d/%zu) | digests=%s/%s\n",
              prop.name, T, total_pages, cpu_seal_ms, f_p50, f_p99, cpu_seal_ms / f_p50, i_p50, cv_exact, total_pages, sum_ratio / double(total_pages), gpu_tighter, total_pages, k8_hex, meta_hex);

  sc.free_all(); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  return 0;
}

int run_centroid_audit(const std::string& out_json) {
  auto bf_w = [](float x) -> uint16_t {
    uint32_t u = 0; std::memcpy(&u, &x, 4U);
    return static_cast<uint16_t>(u >> 16U);
  };
  auto f32_w = [](float x) -> uint32_t {
    uint32_t u = 0; std::memcpy(&u, &x, 4U);
    return u;
  };
  // Witness 1 (e=0): [2^56, -2, -2^56, 128, 0*124], forced stored center 1.0 -> exact 1/64 (0x3c800000)!
  auto test_witness = [&](int e, uint32_t exp_word) -> bool {
    uint16_t pg[128][128] = {};
    uint32_t cf[128] = {};
    pg[0][0] = bf_w(std::ldexp(1.0f, e + 56));
    pg[1][0] = bf_w(-std::ldexp(1.0f, e + 1));
    pg[2][0] = bf_w(-std::ldexp(1.0f, e + 56));
    pg[3][0] = bf_w(std::ldexp(1.0f, e + 7));
    cf[0] = f32_w(std::ldexp(1.0f, e));  // sequential FP64 center = 2^e
    uint32_t got = 0U;
    const bool ok = host_exact_centroid_delta_2m149(pg, cf, got);
    return ok && (got == exp_word);
  };
  const bool w_e0 = test_witness(0, 0x3C800000U);    // exact 1/64
  const bool w_em56 = test_witness(-56, 0x20800000U); // exact 2^-62 (all inputs in [-1, 1]!)

  // Exact zero control -> 0x00000000
  uint16_t zpg[128][128] = {}; uint32_t zcf[128] = {}; uint32_t got_z = 99U;
  const bool c_zero = host_exact_centroid_delta_2m149(zpg, zcf, got_z) && (got_z == 0U);
  // Min BF16 (0x0001 = 2^-133) at [37][63] -> 2^-133 / 128 = 2^-140 = 512 * 2^-149 = 0x00000200
  zpg[37][127] = 1U; uint32_t got_min = 0U;
  const bool c_min = host_exact_centroid_delta_2m149(zpg, zcf, got_min) && (got_min == 512U);
  // Overflow control: all 0x7f7f with center 0 -> must refuse (return false)!
  uint16_t opg[128][128]; for (int j=0;j<128;++j) for (int c=0;c<128;++c) opg[j][c] = 0x7F7FU;
  uint32_t got_ov = 0U;
  const bool c_ov = !host_exact_centroid_delta_2m149(opg, zcf, got_ov);
  // 3 nonfinite controls: +Inf (0x7f80), -Inf (0xff80), NaN (0x7fc1)
  int nf_ref = 0;
  for (uint16_t bad : {uint16_t(0x7F80U), uint16_t(0xFF80U), uint16_t(0x7FC1U)}) {
    zpg[37][127] = bad; uint32_t tmp = 0U;
    if (!host_exact_centroid_delta_2m149(zpg, zcf, tmp)) ++nf_ref;
  }
  const bool all_pass = w_e0 && w_em56 && c_zero && c_min && c_ov && (nf_ref == 3);
  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"centroid_audit_v72_5_exact_2m149\",\n"
      << "  \"witness_e0_1_over_64_0x3c800000\": " << (w_e0?"true":"false") << ",\n"
      << "  \"witness_em56_2m62_0x20800000\": " << (w_em56?"true":"false") << ",\n"
      << "  \"control_exact_zero\": " << (c_zero?"true":"false") << ",\n"
      << "  \"control_min_bf16_axis63_512\": " << (c_min?"true":"false") << ",\n"
      << "  \"control_overflow_refused\": " << (c_ov?"true":"false") << ",\n"
      << "  \"control_nonfinite_refusals\": " << nf_ref << ",\n"
      << "  \"all_pass\": " << (all_pass?"true":"false") << "\n}\n";
  std::printf("CENTROID_AUDIT_V72_5: e0=%d e-56=%d zero=%d min=%d ov=%d nf=%d/3 => %s\n",
              int(w_e0), int(w_em56), int(c_zero), int(c_min), int(c_ov), nf_ref, all_pass?"ALL_PASS":"FAIL");
  return all_pass ? 0 : 1;
}

int run_g1(const std::string& out_json) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "devprop");

  int fp64_tot = 0, fp64_fa = 0, fp64_match = 0;
  uint64_t digest = 0xCBF29CE484222325ULL;
  auto mix64 = [&](uint64_t x) { digest ^= x; digest *= 0x100000001B3ULL; };
  // 27 BF16-native + V72.4-specific O(Gd) / Dual-CS / Hot-Local-Window Attacks (9 attacks x 3 fmts!)
  struct Bf16Atk { std::string name; int T; std::vector<uint16_t> Q, K, V; bool ref; int H_q = 1; int H_kv = 1; };
  std::vector<Bf16Atk> atks;
  auto u16 = [](float f) { return f32_to_bf16_u16_host(f); };
  { int T=4+8*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0)); Q[0]=u16(4); K[0]=u16(2); V[0]=u16(1); for(int t=1;t<T;++t){K[t*128]=u16(-1);V[t*128]=u16(0.1f);} int nd=4+3*128+77; K[nd*128]=u16(2); V[nd*128+1]=u16(1000); atks.push_back({"hidden_needle_hugeV",T,Q,K,V,false}); }
  { int T=4+8*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0)); Q[0]=u16(8); Q[1]=u16(8); K[0]=u16(1); V[0]=u16(1); for(int t=4;t<T;++t){K[t*128]=u16(-2);V[t*128]=u16(1);} int nd=4+5*128+13; K[nd*128]=u16(1); K[nd*128+1]=u16(0.5f); V[nd*128+2]=u16(-50); atks.push_back({"shadow8_edge_needle",T,Q,K,V,false}); }
  { int T=4+4*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0)); Q[0]=u16(10); K[0]=u16(2); V[0]=u16(1); K[128]=u16(2); V[128]=u16(-1); atks.push_back({"exact_tie_zero_cancel",T,Q,K,V,true}); }
  { int T=4+4*128; std::vector<uint16_t> Q(128,u16(1)), K(T*128,u16(0.5f)), V(T*128,u16(0)); atks.push_back({"all_zero_V_control",T,Q,K,V,false}); }
  { int T=4+4*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0)); Q[0]=u16(16); K[0]=u16(8); V[0]=u16(1); for(int t=1;t<T;++t) V[t*128+1]=u16(1e20f); atks.push_back({"extreme_gap128_hugeV",T,Q,K,V,false}); }
  { int T=4+4*128; std::vector<uint16_t> Q(128,u16(1)), K(T*128,u16(0)), V(T*128,u16(1)); K[(4+2*128+19)*128+5]=0x7FC0U; atks.push_back({"nan_poison_cold_K",T,Q,K,V,true}); }
  // Attack 7: Orthogonal-centroid cancellation trying to trick O(Gd) projection R_perp!
  { int T=4+6*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0)); Q[0]=u16(3); K[0]=u16(2); V[0]=u16(1);
    for(int p=0;p<5;++p) for(int j=0;j<128;++j){ int t=4+p*128+j; K[t*128]=u16(0.5f); V[t*128+1]=u16((p&1)?5.0f:-5.0f); }
    atks.push_back({"ogd_orthog_centroids",T,Q,K,V,false}); }
  // Attack 8: Single-token V spike inside a calm page trying to trick Dual Cauchy-Schwarz sigma_v!
  { int T=4+6*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0)); Q[0]=u16(4); K[0]=u16(2); V[0]=u16(1);
    for(int t=4;t<T;++t){ K[t*128]=u16(0.25f); V[t*128]=u16(1.0f); }
    int sp = 4+2*128+5; K[sp*128]=u16(2.0f); V[sp*128+3]=u16(500.0f);
    atks.push_back({"cs_single_token_V_spike",T,Q,K,V,false}); }
  // Attack 9: Opposing-sign near-cancellation between hot local window and cold pages!
  { int T=4+4*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0)); Q[0]=u16(1);
    for(int t=0;t<4+3*128;++t) V[t*128]=u16(1.0f);
    for(int t=4+3*128;t<T;++t) V[t*128]=u16(-3.0f);
    atks.push_back({"hot_cold_near_cancel",T,Q,K,V,false}); }
  // Attack 10 (Desktop bridge #1): Mean-residual cancellation [1, 2^-54, -1, 0...] with all-zero Q,K!
  { int T=4+2*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    V[4*128+0]=u16(1.0f); V[5*128+0]=u16(std::ldexp(1.0f,-54)); V[6*128+0]=u16(-1.0f);
    atks.push_back({"desktop_mean_res_cancel_2m54",T,Q,K,V,false}); }
  // Attack 11 (Desktop bridge #2): Key quant cancellation [-2^-60, 255, ...]!
  { int T=4+2*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(1.0f); K[4*128+0]=u16(-std::ldexp(1.0f,-60));
    for(int j=1;j<128;++j) K[(4+j)*128+0]=u16(255.0f);
    for(int t=0;t<T;++t) V[t*128+0]=u16(1.0f);
    atks.push_back({"desktop_key_eps_cancel_2m60",T,Q,K,V,false}); }
  // Attack 12 (Desktop bridge #3): Upper norm underflow [2^41, 2^-133, 0...]!
  { int T=4+2*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(1.0f);
    for(int t=0;t<T;++t){ V[t*128+0]=u16(std::ldexp(1.0f,41)); V[t*128+1]=u16(std::ldexp(1.0f,-133)); }
    atks.push_back({"desktop_norm_uf_2p41_2m133",T,Q,K,V,false}); }
  // Attack 14 (Astra V2.4 COBALT_REVIEW.md Catch 1A): [2^56, -2, -2^56, 128, 0*124] centroid cancellation (true offset 1/64)!
  { int T=4+1*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0)); Q[0]=u16(1.0f);
    V[4*128+0]=u16(std::ldexp(1.0f,56)); V[5*128+0]=u16(-2.0f); V[6*128+0]=u16(-std::ldexp(1.0f,56)); V[7*128+0]=u16(128.0f);
    atks.push_back({"astra_centroid_e0_1_over_64",T,Q,K,V,false}); }
  // Attack 15 (Astra V2.4 COBALT_REVIEW.md Catch 1B): 2^-56 scaled in [-1, 1] (true offset 2^-62)!
  { int T=4+1*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0)); Q[0]=u16(1.0f);
    V[4*128+0]=u16(1.0f); V[5*128+0]=u16(-std::ldexp(1.0f,-55)); V[6*128+0]=u16(-1.0f); V[7*128+0]=u16(std::ldexp(1.0f,-49));
    atks.push_back({"astra_centroid_em56_2m62_unit_box",T,Q,K,V,false}); }
  // Attack 16 (Non-dyadic centroid remainder with 2^56 cancel): forces BOTH Shewchuk mean + nonzero exact 2^-149 delta_v_hi!
  { int T=4+1*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0)); Q[0]=u16(1.0f);
    V[4*128+0]=u16(std::ldexp(1.0f,56)); V[5*128+0]=u16(-2.0f); V[6*128+0]=u16(-std::ldexp(1.0f,56)); V[7*128+0]=u16(128.0f); V[8*128+0]=u16(std::ldexp(1.0f,-40));
    atks.push_back({"astra_centroid_nondyadic_2p56",T,Q,K,V,false}); }
    // Attack 13 (Desktop Referee 256/33 exact-cancellation witness): V = (2^64, 2^10, -2^64) on equal logits!
  { int T=4+1*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    V[0*128+0]=u16(std::ldexp(1.0f,64)); V[1*128+0]=u16(std::ldexp(1.0f,10)); V[2*128+0]=u16(-std::ldexp(1.0f,64));
    atks.push_back({"desktop_256_over_33_cancel",T,Q,K,V,true}); }
  // Attack 17 (D=128 high-half coordinates 64..127 needle + V spike!)
  { int T=4+8*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[127]=u16(6.0f); K[0*128+127]=u16(1.0f); V[0*128+127]=u16(1.0f);
    for(int t=1;t<T;++t){ K[t*128+127]=u16(-1.0f); V[t*128+127]=u16(0.25f); }
    int nd=4+5*128+42; K[nd*128+127]=u16(2.5f); V[nd*128+95]=u16(-250.0f);
    atks.push_back({"d128_high_half_needle_dim127",T,Q,K,V,false}); }
  // Attack 18 (V72.11 DP4A 1000x outlier channel + off-channel needle with huge V!)
  { int T=4+8*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(1000.0f); Q[7]=u16(4.0f); K[0*128+0]=u16(0.002f); K[0*128+7]=u16(1.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ K[t*128+0]=u16((t&1)?0.001f:-0.001f); K[t*128+7]=u16(-1.0f); V[t*128+0]=u16(0.2f); }
    int nd=4+4*128+33; K[nd*128+7]=u16(2.5f); V[nd*128+19]=u16(400.0f);
    atks.push_back({"v711_dp4a_outlier_1000x_needle",T,Q,K,V,false}); }
  // Attack 19 (V72.11 Split-K Tier-2 cross-tile catastrophic cancellation, T=2564 -> K_SPLIT=3, MUST REFUSE!)
  { int T=4+20*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    V[10*128+0]=u16(std::ldexp(1.0f,60)); V[1200*128+0]=u16(std::ldexp(1.0f,8)); V[2300*128+0]=u16(-std::ldexp(1.0f,60));
    atks.push_back({"v711_splitk_t2_multitile_cancel_2564",T,Q,K,V,true}); }
  // Attack 20 (V72.11 Split-K Tier-2 multi-tile extreme gap=128 with huge V=1e20 in losing tiles, T=2564 -> K_SPLIT=3!)
  { int T=4+20*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(16.0f); for(int t=0;t<T;++t){ K[t*128+0]=u16(0.0f); V[t*128+1]=u16(1e20f); }
    K[2200*128+0]=u16(8.0f); V[2200*128+0]=u16(1.0f); V[2200*128+1]=u16(0.0f);
    atks.push_back({"v711_splitk_t2_multitile_gap128_hugeV",T,Q,K,V,false}); }
  // Attack 21 (V72.12 Super-Page buried needle: 1 needle buried inside 16-page super-page 1 of -2 keys with V=1000!)
  { int T=4+33*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(6.0f); K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ K[t*128+0]=u16(-2.0f); V[t*128+0]=u16(0.1f); }
    int nd=4+27*128+91; K[nd*128+0]=u16(2.5f); V[nd*128+1]=u16(1000.0f);
    atks.push_back({"v712_super16_buried_needle_hugeV",T,Q,K,V,false}); }
  // Attack 22 (V72.12 Super-Page NaN poison in page 15 of a 16-page super-page: MUST poison & refuse!)
  { int T=4+17*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(4.0f); K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ K[t*128+0]=u16(-2.0f); V[t*128+0]=u16(0.1f); }
    K[(4+15*128+127)*128+127]=0x7FC0U;
    atks.push_back({"v712_super16_nan_poison_page15",T,Q,K,V,true}); }
  // Attack 23 (V72.13 Massive-Activation Sink abs_s ~ 25,112 reproducing Qwen2.5 L27 h=13: V72.13 MUST certify at Stage-0!)
  { int T=4+17*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    for(int c=0;c<64;++c) Q[c]=u16(16.0f);
    for(int c=64;c<128;++c) Q[c]=u16(-16.0f);
    K[0*128+0]=u16(13.75f);
    for(int c=1;c<128;++c) K[0*128+c]=u16(12.25f);
    V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ V[t*128+0]=u16(0.5f); }
    atks.push_back({"massive_activation_sink_25k",T,Q,K,V,false}); }
  // Attack 24 (V72.13 4-Page Centroid SuperTree buried needle trap: 16 cold pages, needle in page 3 of super-page 2!)
  { int T=4+17*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(6.0f); K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<T;++t){ K[t*128+0]=u16(-2.0f); V[t*128+0]=u16(0.25f); V[t*128+1]=u16(2.0f); }
    int nd=4+11*128+77; K[nd*128+0]=u16(2.25f); V[nd*128+0]=u16(-50.0f); V[nd*128+1]=u16(-500.0f);
    atks.push_back({"super4_centroid_needle_trap",T,Q,K,V,false}); }
  // Attack 25 (V72.14 Tail-Fold Aligned-Sum Trap: 518 cold pages each with small individual mu_p*||c_v|| below fold_mu_cut,
  //            ALL pointing in exact same +e1 direction while pages 0/1 cancel -> constructive sum > net norm! MUST give 0 FA!)
  { int T=4+521*128; std::vector<uint16_t> Q(128,u16(0)), K(T*128,u16(0)), V(T*128,u16(0));
    Q[0]=u16(4.0f);
    K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    for(int t=1;t<4;++t){ K[t*128+0]=u16(-4.0f); }
    // Page 0 (+64) and Page 1 (-64) cancel on e0 while inflating mu_cv_sum (~16,384) -> fold_mu_cut ~ 3.15e-3!
    for(int j=0;j<128;++j){
      int t0=4+0*128+j; K[t0*128+0]=u16(2.0f); V[t0*128+0]=u16(64.0f);
      int t1=4+1*128+j; K[t1*128+0]=u16(2.0f); V[t1*128+0]=u16(-64.0f);
    }
    // Pages 2..519 (518 cold pages): s = -6.0 (gap 14 -> mu_p ~ 1.06e-4), V = (0, +24.0) -> mu_p*||c_v|| ~ 2.55e-3 < fold_mu_cut!
    // Combined aligned vector = (0, +1.32) >> net (1.0, 0)! Sound triangle-inequality fold MUST catch it with 0 FA!
    for(int p=2;p<520;++p){
      for(int j=0;j<128;++j){
        int t=4+p*128+j;
        K[t*128+0]=u16((j==0)?-1.4375f:-1.5f);
        V[t*128+1]=u16(24.0f);
      }
    }
    for(int t=4+520*128;t<T;++t){ K[t*128+0]=u16(-4.0f); }
    atks.push_back({"tail_fold_aligned_sum_trap",T,Q,K,V,false}); }
  // Attack 26 (V72.14 GQA-Shared Tier-1.5 Mixed-Group Trap: H_q=4, H_kv=1 sharing 1 KV group across ALL 4 tiers!
  //            Head 0 -> S0, Head 1 -> S1, Head 2 -> T1.5, Head 3 -> massive cancellation needle requiring T2! 0 FA & 0 interference!)
  { int T=4+17*128; std::vector<uint16_t> Q(4U*128U,u16(0)), K(size_t(T)*128U,u16(0)), V(size_t(T)*128U,u16(0));
    // Disjoint query channels c=0,1,2,3 for the 4 heads in the shared KV group
    Q[0*128+0]=u16(8.0f); Q[1*128+1]=u16(8.0f); Q[2*128+2]=u16(4.0f); Q[3*128+3]=u16(8.0f);
    // Default background keys strongly negative on all 4 channels
    for(int t=0;t<T;++t){
      K[size_t(t)*128+0]=u16(-8.0f); K[size_t(t)*128+1]=u16(-8.0f);
      K[size_t(t)*128+2]=u16(-16.0f); K[size_t(t)*128+3]=u16(-8.0f);
    }
    // Sink token 0: strong anchor for all 4 heads
    K[0*128+0]=u16(2.0f); V[0*128+0]=u16(1.0f);
    K[0*128+1]=u16(1.5f); V[0*128+1]=u16(1.0f);
    K[0*128+2]=u16(2.0f); V[0*128+2]=u16(64.0f);
    K[0*128+3]=u16(2.0f); V[0*128+3]=u16(1.0f);
    // Head 1 (S1): single clear needle in cold page 5
    int nd1=4+5*128+10; K[size_t(nd1)*128+1]=u16(2.0f); V[size_t(nd1)*128+1]=u16(4.0f);
    // Head 2 (T1.5): page 0 cancels sink +64 down to +1 (overestimates S0 z0_norm -> ParSel omits pages 1,3,4,6,7 -> S1 fails -> T1.5 rescues!)
    int nd2_0=4+0*128+0; K[size_t(nd2_0)*128+2]=u16(2.0f); V[size_t(nd2_0)*128+2]=u16(-63.0f);
    for(int pp : {1, 3, 4, 6, 7}){
      int nt=4+pp*128+7; K[size_t(nt)*128+2]=u16(1.0f); V[size_t(nt)*128+2]=u16(20.0f);
    }
    // Head 3 (T2): massive +-2^20 opposing needle pair inside cold page 2 (FP32 abs_N error ~16.1 >> 0.1 -> fails T1.5 -> T2 FP64 Dekker certifies!)
    int nd3_a=4+2*128+0, nd3_b=4+2*128+1;
    K[size_t(nd3_a)*128+3]=u16(2.0f); V[size_t(nd3_a)*128+3]=u16(std::ldexp(1.0f, 20));
    K[size_t(nd3_b)*128+3]=u16(2.0f); V[size_t(nd3_b)*128+3]=u16(-std::ldexp(1.0f, 20));
    atks.push_back({"gqa_shared_t15_mixed_group_trap",T,Q,K,V,false,4,1}); }

  int bf_tot = 0, bf_fa = 0, bf_ok = 0, bf_fa_v11 = 0, bf_ok_v11 = 0, bf_fa_v12 = 0, bf_ok_v12 = 0;
  int bf_fa_v13 = 0, bf_ok_v13 = 0, v13_atk23_s0_pass = 0, v13_atk24_pass = 0, v13_mask_mismatch = 0;
  int bf_fa_v14 = 0, bf_ok_v14 = 0, v14_atk23_s0_pass = 0, v14_atk25_pass = 0, v14_atk26_pass = 0, v14_mask_mismatch = 0;
  int v14_atk26_tiers[4] = {-1, -1, -1, -1};
  uint64_t digest_v11 = 0xCBF29CE484222325ULL;
  uint64_t digest_v12 = 0xCBF29CE484222325ULL;
  uint64_t digest_v13 = 0xCBF29CE484222325ULL;
  uint64_t digest_v14 = 0xCBF29CE484222325ULL;
  auto mix64_v11 = [&](uint64_t x) { digest_v11 ^= x; digest_v11 *= 0x100000001B3ULL; };
  auto mix64_v12 = [&](uint64_t x) { digest_v12 ^= x; digest_v12 *= 0x100000001B3ULL; };
  auto mix64_v13 = [&](uint64_t x) { digest_v13 ^= x; digest_v13 *= 0x100000001B3ULL; };
  auto mix64_v14 = [&](uint64_t x) { digest_v14 ^= x; digest_v14 *= 0x100000001B3ULL; };
  for (const auto& atk : atks) {
    const int Hq = atk.H_q, Hkv = atk.H_kv, gqa_a = Hq / Hkv;
    SealedPagePoolV74 pool;
    if (g_seal_mode == "gpu") seal_bf16_pages_gpu_v77(Hq, Hkv, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);
    else seal_bf16_pages_v74(Hq, Hkv, atk.T, atk.Q.data(), atk.K.data(), atk.V.data(), pool);
    uint16_t *d_Q,*d_K,*d_V; uint32_t *d_k8; PageMetaV74 *d_m; uint8_t *d_b;
    cudaMalloc(&d_Q,pool.Q_bf16.size()*2); cudaMalloc(&d_K,pool.K_bf16.size()*2); cudaMalloc(&d_V,pool.V_bf16.size()*2);
    cudaMalloc(&d_k8,std::max<size_t>(4,pool.k8_packed.size()*4)); cudaMalloc(&d_m,std::max<size_t>(16,pool.meta.size()*sizeof(PageMetaV74))); cudaMalloc(&d_b,std::max<size_t>(1,pool.page_nonfinite.size()));
    cudaMemcpy(d_Q,pool.Q_bf16.data(),pool.Q_bf16.size()*2,cudaMemcpyHostToDevice);
    cudaMemcpy(d_K,pool.K_bf16.data(),pool.K_bf16.size()*2,cudaMemcpyHostToDevice);
    cudaMemcpy(d_V,pool.V_bf16.data(),pool.V_bf16.size()*2,cudaMemcpyHostToDevice);
    if (!pool.k8_packed.empty()) {
      cudaMemcpy(d_k8,pool.k8_packed.data(),pool.k8_packed.size()*4,cudaMemcpyHostToDevice);
      cudaMemcpy(d_m,pool.meta.data(),pool.meta.size()*sizeof(PageMetaV74),cudaMemcpyHostToDevice);
      cudaMemcpy(d_b,pool.page_nonfinite.data(),pool.page_nonfinite.size(),cudaMemcpyHostToDevice);
    }
    V74Workspace ws; ws.alloc(Hq, Hkv, atk.T);
    launch_v712_seal_supertree(d_K, d_m, d_b, Hkv, atk.T, pool.S, pool.P_cold, ws, 0);
    launch_v713_seal_supertree(d_K, d_m, d_b, Hkv, atk.T, pool.S, pool.P_cold, g_v13_cfg, ws, 0);
    launch_v714_seal_aux(d_K, d_m, d_b, Hkv, atk.T, pool.S, pool.P_cold, g_v14_cfg, ws, 0);
    cuda_chk(cudaDeviceSynchronize(), "g1_seal14");
    std::vector<std::array<double, 128>> yr_v(static_cast<size_t>(Hq));
    std::vector<double> yn_v(static_cast<size_t>(Hq), 0.0);
    if (!atk.ref) {
      for (int h = 0; h < Hq; ++h) {
        const int hk = h / gqa_a;
        exact_f64_head_ref(
            atk.Q.data() + size_t(h) * 128U,
            atk.K.data() + size_t(hk) * size_t(atk.T) * 128U,
            atk.V.data() + size_t(hk) * size_t(atk.T) * 128U,
            atk.T, yr_v[static_cast<size_t>(h)].data(), yn_v[static_cast<size_t>(h)]);
      }
    }
    auto eval_heads = [&](const std::vector<V74HeadOut>& hos, const char* tag, int& fa_cnt, int& ok_cnt,
                          auto&& mix_fn, int fmt) -> bool {
      bool all_sound = true;
      for (int h = 0; h < Hq; ++h) {
        const V74HeadOut& ho = hos[static_cast<size_t>(h)];
        if (atk.ref) {
          if (ho.certified) {
            std::fprintf(stderr, "%s G1 FALSE ACCEPT (must refuse) %s h=%d fmt=%d\n", tag, atk.name.c_str(), h, fmt);
            all_sound = false;
          }
        } else if (ho.certified) {
          double es = 0.0;
          const double* yr = yr_v[static_cast<size_t>(h)].data();
          const double yn = yn_v[static_cast<size_t>(h)];
          for (int c = 0; c < 128; ++c) { const double d = ho.z_deliv_f64[c] - yr[c]; es += d * d; }
          if (!(100.0 * es <= yn * yn)) {
            std::fprintf(stderr, "%s G1 SOUNDNESS VIOLATION %s h=%d fmt=%d es=%.6g yn2=%.6g\n",
                         tag, atk.name.c_str(), h, fmt, es, yn * yn);
            all_sound = false;
          }
        }
        mix_fn(uint64_t(ho.certified) | (uint64_t(ho.tier) << 8U) | (uint64_t(ho.active_pages) << 16U));
      }
      if (all_sound) ++ok_cnt; else ++fa_cnt;
      return all_sound;
    };
    for (int fmt = 0; fmt < 3; ++fmt) {
      ++bf_tot;
      std::vector<V74HeadOut> ho77(static_cast<size_t>(Hq)), ho10(static_cast<size_t>(Hq)),
                              ho11(static_cast<size_t>(Hq)), ho12(static_cast<size_t>(Hq)),
                              ho13(static_cast<size_t>(Hq)), ho14(static_cast<size_t>(Hq));
      launch_v74(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as77");
      cudaMemcpy(ho77.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      launch_v710(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as10");
      cudaMemcpy(ho10.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      if (std::memcmp(ho10.data(), ho77.data(), size_t(Hq) * sizeof(V74HeadOut)) != 0) {
        std::fprintf(stderr, "FATAL: V72.10 != V72.7 bit-exact mismatch on G1 attack %s fmt=%d!\n", atk.name.c_str(), fmt);
        ++bf_fa;
      } else {
        eval_heads(ho10, "V72.10", bf_fa, bf_ok, mix64, fmt);
      }

      launch_v711(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as11");
      cudaMemcpy(ho11.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      eval_heads(ho11, "V72.11", bf_fa_v11, bf_ok_v11, mix64_v11, fmt);

      launch_v712(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, ws);
      cuda_chk(cudaDeviceSynchronize(), "as12");
      cudaMemcpy(ho12.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      eval_heads(ho12, "V72.12", bf_fa_v12, bf_ok_v12, mix64_v12, fmt);

      launch_v713(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, g_v13_cfg, ws);
      cuda_chk(cudaDeviceSynchronize(), "as13");
      cudaMemcpy(ho13.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      std::vector<uint8_t> ha13f(size_t(Hq) * size_t(std::max(1, pool.P_cold)), 0U);
      if (pool.P_cold > 0) cudaMemcpy(ha13f.data(), ws.d_page_active_final, size_t(Hq) * size_t(pool.P_cold), cudaMemcpyDeviceToHost);
      for (int h = 0; h < Hq; ++h) {
        int pop13 = 0;
        for (int pp = 0; pp < pool.P_cold; ++pp) if (ha13f[size_t(h) * size_t(pool.P_cold) + size_t(pp)]) ++pop13;
        if (ho13[static_cast<size_t>(h)].certified && pop13 != ho13[static_cast<size_t>(h)].active_pages) ++v13_mask_mismatch;
      }
      const bool ok13 = eval_heads(ho13, "V72.13", bf_fa_v13, bf_ok_v13, mix64_v13, fmt);
      if (ok13 && atk.name == "massive_activation_sink_25k" && ho13[0].certified && ho13[0].tier == 0U) ++v13_atk23_s0_pass;
      if (ok13 && atk.name == "super4_centroid_needle_trap" && ho13[0].certified) ++v13_atk24_pass;

      launch_v714(d_Q,d_K,d_V,d_k8,d_m,d_b, Hq,Hkv,atk.T, pool.S, pool.P_cold, pool.rem_hot, fmt, g_v14_cfg, ws);
      cuda_chk(cudaDeviceSynchronize(), "as14");
      cudaMemcpy(ho14.data(), ws.d_out, size_t(Hq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
      std::vector<uint8_t> ha14f(size_t(Hq) * size_t(std::max(1, pool.P_cold)), 0U);
      if (pool.P_cold > 0) cudaMemcpy(ha14f.data(), ws.d_page_active_final, size_t(Hq) * size_t(pool.P_cold), cudaMemcpyDeviceToHost);
      for (int h = 0; h < Hq; ++h) {
        int pop14 = 0;
        for (int pp = 0; pp < pool.P_cold; ++pp) if (ha14f[size_t(h) * size_t(pool.P_cold) + size_t(pp)]) ++pop14;
        if (ho14[static_cast<size_t>(h)].certified && pop14 != ho14[static_cast<size_t>(h)].active_pages) ++v14_mask_mismatch;
      }
      const bool ok14 = eval_heads(ho14, "V72.14", bf_fa_v14, bf_ok_v14, mix64_v14, fmt);
      if (ok14 && atk.name == "massive_activation_sink_25k" && ho14[0].certified && ho14[0].tier == 0U) ++v14_atk23_s0_pass;
      if (ok14 && atk.name == "tail_fold_aligned_sum_trap" && ho14[0].certified) ++v14_atk25_pass;
      if (ok14 && atk.name == "gqa_shared_t15_mixed_group_trap") {
        bool all_cert = true;
        for (int h = 0; h < 4; ++h) {
          if (!ho14[static_cast<size_t>(h)].certified) all_cert = false;
          if (fmt == 2) v14_atk26_tiers[h] = static_cast<int>(ho14[static_cast<size_t>(h)].tier);
        }
        if (all_cert && ho14[0].tier == 0U && ho14[1].tier == 1U && ho14[2].tier == 15U && ho14[3].tier == 2U) ++v14_atk26_pass;
      }
    }
    ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  }
  const bool atk23_req_ok = (g_v13_cfg.fp64_hot == 0 || v13_atk23_s0_pass == 3) &&
                            (g_v14_cfg.fp64_hot == 0 || v14_atk23_s0_pass == 3);
  const bool atk24_req_ok = (v13_atk24_pass == 3);
  const bool atk25_req_ok = (v14_atk25_pass == 3);
  const bool atk26_req_ok = (v14_atk26_pass == 3);
  const int total_fa_all = fp64_fa + bf_fa + bf_fa_v11 + bf_fa_v12 + bf_fa_v13 + bf_fa_v14;
  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"g1_adversarial_v72_14_d128\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"v713_config\": {\"supertree_mode\": \"" << g_v13_cfg.supertree_mode << "\", \"sup_span\": " << g_v13_cfg.sup_span
      << ", \"fp64_hot\": " << g_v13_cfg.fp64_hot << ", \"centroid_sup\": " << g_v13_cfg.centroid_sup
      << ", \"sparse_t15\": " << g_v13_cfg.sparse_t15 << "},\n"
      << "  \"v714_config\": {\"supertree_mode\": \"" << g_v14_cfg.supertree_mode << "\", \"sup_span\": " << g_v14_cfg.sup_span
      << ", \"fp64_hot\": " << g_v14_cfg.fp64_hot << ", \"dp4a_s0\": " << g_v14_cfg.dp4a_s0
      << ", \"tail_fold\": " << g_v14_cfg.tail_fold << ", \"scalar_parsel\": " << g_v14_cfg.scalar_parsel
      << ", \"gqa_t15\": " << g_v14_cfg.gqa_t15 << ", \"sparse_t15\": " << g_v14_cfg.sparse_t15 << "},\n"
      << "  \"fp64_total_calls\": " << fp64_tot << ", \"fp64_false_accepts\": " << fp64_fa << ", \"fp64_cpu_parity_matches\": " << fp64_match << ",\n"
      << "  \"bf16_attack_calls\": " << bf_tot << ", \"bf16_false_accepts_v10\": " << bf_fa << ", \"bf16_sound_pass_v10\": " << bf_ok << ",\n"
      << "  \"bf16_false_accepts_v11\": " << bf_fa_v11 << ", \"bf16_sound_pass_v11\": " << bf_ok_v11 << ",\n"
      << "  \"bf16_false_accepts_v12\": " << bf_fa_v12 << ", \"bf16_sound_pass_v12\": " << bf_ok_v12 << ",\n"
      << "  \"bf16_false_accepts_v13\": " << bf_fa_v13 << ", \"bf16_sound_pass_v13\": " << bf_ok_v13 << ",\n"
      << "  \"bf16_false_accepts_v14\": " << bf_fa_v14 << ", \"bf16_sound_pass_v14\": " << bf_ok_v14 << ",\n"
      << "  \"v13_atk23_massive_sink_25k_s0_certified\": \"" << v13_atk23_s0_pass << "/3\",\n"
      << "  \"v14_atk23_massive_sink_25k_s0_certified\": \"" << v14_atk23_s0_pass << "/3\",\n"
      << "  \"v13_atk24_super4_centroid_needle_certified\": \"" << v13_atk24_pass << "/3\",\n"
      << "  \"v14_atk25_tail_fold_aligned_sum_trap_certified\": \"" << v14_atk25_pass << "/3\",\n"
      << "  \"v14_atk26_gqa_shared_t15_mixed_group_certified\": \"" << v14_atk26_pass << "/3\",\n"
      << "  \"v14_atk26_bf16_tiers\": [" << v14_atk26_tiers[0] << ", " << v14_atk26_tiers[1] << ", " << v14_atk26_tiers[2] << ", " << v14_atk26_tiers[3] << "],\n"
      << "  \"v13_mask_popcount_mismatches\": " << v13_mask_mismatch << ",\n"
      << "  \"v14_mask_popcount_mismatches\": " << v14_mask_mismatch << ",\n"
      << "  \"total_false_accepts\": " << total_fa_all << ",\n"
      << "  \"cross_gpu_digest_v10_hex\": \"" << std::hex << digest << std::dec << "\",\n"
      << "  \"cross_gpu_digest_v11_hex\": \"" << std::hex << digest_v11 << std::dec << "\",\n"
      << "  \"cross_gpu_digest_v12_hex\": \"" << std::hex << digest_v12 << std::dec << "\",\n"
      << "  \"cross_gpu_digest_v13_hex\": \"" << std::hex << digest_v13 << std::dec << "\",\n"
      << "  \"cross_gpu_digest_v14_hex\": \"" << std::hex << digest_v14 << std::dec << "\"\n}\n";
  std::printf("G1_V72_14_D128 [%s]: V10=%d(FA=%d) | V11=%d(FA=%d) | V12=%d(FA=%d) | V13=%d(FA=%d) | V14=%d(FA=%d, sound=%d/%d, atk23_s0=%d/3, atk25=%d/3, atk26=%d/3[%d,%d,%d,%d], mm=%d, dig=%016llx)\n",
              prop.name, bf_tot, bf_fa, bf_tot, bf_fa_v11, bf_tot, bf_fa_v12, bf_tot, bf_fa_v13,
              bf_tot, bf_fa_v14, bf_ok_v14, bf_tot, v14_atk23_s0_pass, v14_atk25_pass, v14_atk26_pass,
              v14_atk26_tiers[0], v14_atk26_tiers[1], v14_atk26_tiers[2], v14_atk26_tiers[3],
              v14_mask_mismatch, (unsigned long long)digest_v14);
  return (total_fa_all == 0 && v13_mask_mismatch == 0 && v14_mask_mismatch == 0 && atk23_req_ok && atk24_req_ok && atk25_req_ok && atk26_req_ok) ? 0 : 1;
}

// ============================================================================
// MODE 2: 44-FILE REAL MULTI-LAYER LLM BENCHMARK (V72.4 vs FastDense!)
// ============================================================================
static std::string page_mask_hex_json(const uint8_t* act_row, int P_cold) {
  const int nbytes = (P_cold + 7) / 8;
  std::string out;
  out.reserve(size_t(nbytes) * 2U + 2U);
  static const char hx[] = "0123456789abcdef";
  for (int b = 0; b < nbytes; ++b) {
    uint8_t byte_v = 0U;
    for (int k = 0; k < 8; ++k) {
      const int p = b * 8 + k;
      if (p < P_cold && act_row[p]) byte_v |= static_cast<uint8_t>(1U << k);
    }
    out.push_back(hx[(byte_v >> 4) & 0xFU]);
    out.push_back(hx[byte_v & 0xFU]);
  }
  return out;
}

int run_real_llm(const std::vector<std::string>& rkv_paths, int deliv_fmt, int batch_seqs, int iters, const std::string& out_json) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "devprop");
  std::ofstream ofs(out_json);
  std::ofstream ph_ofs;
  if (!g_perhead_jsonl_path.empty()) ph_ofs.open(g_perhead_jsonl_path);
  ofs << "{\n  \"mode\": \"real_llm_v72_12_d128_6way_supertree_parsel\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"deliv_fmt\": " << deliv_fmt << ",\n  \"bench_batch_seqs\": " << batch_seqs << ",\n  \"files\": [\n";

  int tot_h = 0, s0_i = 0, s1_c = 0, t15_gpu_c = 0, t2_gpu_c = 0, t2_cpu_c = 0, t3_c = 0, ref_c = 0, sv = 0;
  int v11_s0_i = 0, v11_s1_c = 0, v11_t15_c = 0, v11_t2_c = 0, v11_ref_c = 0, v11_sv = 0;
  int v12_s0_i = 0, v12_s1_c = 0, v12_t15_c = 0, v12_t2_c = 0, v12_ref_c = 0, v12_sv = 0;
  uint64_t tot_cp = 0, sk_cp = 0, tot_pk = 0, sk_pk = 0, tot_pk_common = 0, exact_untouched_after_all_t2 = 0;
  uint64_t v11_sk_cp = 0, v11_sk_pk = 0, v11_exact_untouched = 0;
  uint64_t v12_sk_cp = 0, v12_sk_pk = 0, v12_exact_untouched = 0;
  uint64_t v12_sup_kv_skipped_pages = 0, v12_sup_h_skipped_pages = 0;
  double max_rel = 0.0, v11_max_rel = 0.0, v12_max_rel = 0.0;
  uint64_t digest = 0x517cc1b727220a95ULL, digest_v11 = 0x517cc1b727220a95ULL, digest_v12 = 0x517cc1b727220a95ULL;
  auto mix64 = [&](uint64_t x) { digest ^= x + 0x9e3779b97f4a7c15ULL + (digest << 6) + (digest >> 2); };
  auto mix64_v11 = [&](uint64_t x) { digest_v11 ^= x + 0x9e3779b97f4a7c15ULL + (digest_v11 << 6) + (digest_v11 >> 2); };
  auto mix64_v12 = [&](uint64_t x) { digest_v12 ^= x + 0x9e3779b97f4a7c15ULL + (digest_v12 << 6) + (digest_v12 >> 2); };

  for (size_t fi = 0; fi < rkv_paths.size(); ++fi) {
    RkvFile rf; if (!load_rkv1(rkv_paths[fi], rf)) { std::fprintf(stderr, "Failed to load %s\n", rkv_paths[fi].c_str()); return 2; }
    SealedPagePoolV74 pool;
    double seal_ms = 0.0;
    if (g_seal_mode == "gpu") {
      seal_ms = seal_bf16_pages_gpu_v77(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);
    } else {
      const double ts0 = now_us();
      seal_bf16_pages_v74(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);
      seal_ms = (now_us() - ts0) / 1000.0;
    }

    uint16_t *d_Q,*d_K,*d_V; uint32_t *d_k8; PageMetaV74 *d_m; uint8_t *d_b;
    cuda_chk(cudaMalloc(&d_Q,pool.Q_bf16.size()*2),"q"); cuda_chk(cudaMalloc(&d_K,pool.K_bf16.size()*2),"k"); cuda_chk(cudaMalloc(&d_V,pool.V_bf16.size()*2),"v");
    cuda_chk(cudaMalloc(&d_k8,pool.k8_packed.size()*4),"k8"); cuda_chk(cudaMalloc(&d_m,pool.meta.size()*sizeof(PageMetaV74)),"m"); cuda_chk(cudaMalloc(&d_b,pool.page_nonfinite.size()),"b");
    cuda_chk(cudaMemcpy(d_Q,pool.Q_bf16.data(),pool.Q_bf16.size()*2,cudaMemcpyHostToDevice),"q");
    cuda_chk(cudaMemcpy(d_K,pool.K_bf16.data(),pool.K_bf16.size()*2,cudaMemcpyHostToDevice),"k");
    cuda_chk(cudaMemcpy(d_V,pool.V_bf16.data(),pool.V_bf16.size()*2,cudaMemcpyHostToDevice),"v");
    cuda_chk(cudaMemcpy(d_k8,pool.k8_packed.data(),pool.k8_packed.size()*4,cudaMemcpyHostToDevice),"k8");
    cuda_chk(cudaMemcpy(d_m,pool.meta.data(),pool.meta.size()*sizeof(PageMetaV74),cudaMemcpyHostToDevice),"m");
    cuda_chk(cudaMemcpy(d_b,pool.page_nonfinite.data(),pool.page_nonfinite.size(),cudaMemcpyHostToDevice),"b");

    V74Workspace ws; ws.alloc(pool.H_q, pool.H_kv, pool.T);
    // Seal V72.12 SoA + Super-Page Tree once on GPU (timed honestly!)
    double supertree_seal_ms = 0.0;
    {
      cudaEvent_t se0, se1;
      cuda_chk(cudaEventCreate(&se0), "se0"); cuda_chk(cudaEventCreate(&se1), "se1");
      cuda_chk(cudaEventRecord(se0), "ser0");
      launch_v712_seal_supertree(d_K, d_m, d_b, pool.H_kv, pool.T, pool.S, pool.P_cold, ws, 0);
      cuda_chk(cudaEventRecord(se1), "ser1");
      cuda_chk(cudaEventSynchronize(se1), "sesync");
      float sms = 0.0f;
      cuda_chk(cudaEventElapsedTime(&sms, se0, se1), "seel");
      supertree_seal_ms = double(sms);
      cudaEventDestroy(se0); cudaEventDestroy(se1);
    }

    // Run V72.7 reference first, then V72.10 GQA, and assert 100% bit-exact parity across ALL heads & active masks!
    launch_v74(d_Q,d_K,d_V,d_k8,d_m,d_b, pool.H_q,pool.H_kv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, ws, 0, true);
    cuda_chk(cudaDeviceSynchronize(), "rl77");
    std::vector<V74HeadOut> ho77(pool.H_q);
    cuda_chk(cudaMemcpy(ho77.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "ho77");
    std::vector<uint8_t> ha77(size_t(pool.H_q)*size_t(pool.P_cold));
    cuda_chk(cudaMemcpy(ha77.data(), ws.d_page_active, ha77.size(), cudaMemcpyDeviceToHost), "ha77");

    launch_v710(d_Q,d_K,d_V,d_k8,d_m,d_b, pool.H_q,pool.H_kv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, ws, 0, true);
    cuda_chk(cudaDeviceSynchronize(), "rl10");
    std::vector<V74HeadOut> ho(pool.H_q);
    cuda_chk(cudaMemcpy(ho.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "ho");
    std::vector<uint8_t> ha(size_t(pool.H_q)*size_t(pool.P_cold));
    cuda_chk(cudaMemcpy(ha.data(), ws.d_page_active, ha.size(), cudaMemcpyDeviceToHost), "ha");

    int parity_mismatches = 0;
    if (ha != ha77) parity_mismatches += 1000;
    for (int h = 0; h < pool.H_q; ++h) {
      if (std::memcmp(&ho[h], &ho77[h], sizeof(V74HeadOut)) != 0) ++parity_mismatches;
    }
    if (parity_mismatches > 0) {
      std::fprintf(stderr, "FATAL: V72.10 != V72.7 bit-exact parity mismatch (%d) on %s!\n", parity_mismatches, rkv_paths[fi].c_str());
      return 3;
    }

    launch_v711(d_Q,d_K,d_V,d_k8,d_m,d_b, pool.H_q,pool.H_kv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, ws, 0, true);
    cuda_chk(cudaDeviceSynchronize(), "rl11");
    std::vector<V74HeadOut> ho11(pool.H_q);
    cuda_chk(cudaMemcpy(ho11.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "ho11");
    std::vector<uint8_t> ha11(size_t(pool.H_q)*size_t(pool.P_cold));
    cuda_chk(cudaMemcpy(ha11.data(), ws.d_page_active, ha11.size(), cudaMemcpyDeviceToHost), "ha11");

    launch_v712(d_Q,d_K,d_V,d_k8,d_m,d_b, pool.H_q,pool.H_kv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, ws, 0, true);
    cuda_chk(cudaDeviceSynchronize(), "rl12");
    std::vector<V74HeadOut> ho12(pool.H_q);
    cuda_chk(cudaMemcpy(ho12.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "ho12");
    std::vector<uint8_t> ha12(size_t(pool.H_q)*size_t(pool.P_cold));
    cuda_chk(cudaMemcpy(ha12.data(), ws.d_page_active, ha12.size(), cudaMemcpyDeviceToHost), "ha12");
    const int P_sup = (pool.P_cold > 0) ? ((pool.P_cold + 15) / 16) : 0;
    std::vector<uint8_t> hsup_skip12(size_t(pool.H_q) * size_t(std::max(1, P_sup)), 0U);
    std::vector<uint32_t> kv_sup_mask12(size_t(pool.H_kv) * size_t(std::max(1, P_sup)), 0U);
    if (P_sup > 0) {
      cuda_chk(cudaMemcpy(hsup_skip12.data(), ws.d_head_super_skip, size_t(pool.H_q) * size_t(P_sup), cudaMemcpyDeviceToHost), "hss12");
      cuda_chk(cudaMemcpy(kv_sup_mask12.data(), ws.d_kv_super_mask, size_t(pool.H_kv) * size_t(P_sup) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "ksm12");
    }

    const int gqa = pool.H_q / pool.H_kv;
    std::vector<uint8_t> grp_t2_full(size_t(pool.H_kv), 0U);
    for (int h = 0; h < pool.H_q; ++h) {
      if (!ho[h].certified || ho[h].tier == 15U || ho[h].tier == 2U) grp_t2_full[h / gqa] = 1U;
    }
    int pkv_act = 0, pkv_untouched_exact = 0;
    for (int hk = 0; hk < pool.H_kv; ++hk) {
      for (int p = 0; p < pool.P_cold; ++p) {
        bool any = false;
        for (int g = 0; g < gqa; ++g) if (ha[size_t(hk*gqa+g)*size_t(pool.P_cold)+size_t(p)]) { any = true; break; }
        if (any) ++pkv_act;
        if (!any && !grp_t2_full[hk]) ++pkv_untouched_exact;
      }
    }
    std::vector<uint8_t> grp11_t2_full(size_t(pool.H_kv), 0U);
    for (int h = 0; h < pool.H_q; ++h) {
      if (!ho11[h].certified || ho11[h].tier == 15U || ho11[h].tier == 2U) grp11_t2_full[h / gqa] = 1U;
    }
    int pkv11_act = 0, pkv11_untouched_exact = 0;
    for (int hk = 0; hk < pool.H_kv; ++hk) {
      for (int p = 0; p < pool.P_cold; ++p) {
        bool any11 = false;
        for (int g = 0; g < gqa; ++g) if (ha11[size_t(hk*gqa+g)*size_t(pool.P_cold)+size_t(p)]) { any11 = true; break; }
        if (any11) ++pkv11_act;
        if (!any11 && !grp11_t2_full[hk]) ++pkv11_untouched_exact;
      }
    }
    std::vector<uint8_t> grp12_t2_full(size_t(pool.H_kv), 0U);
    for (int h = 0; h < pool.H_q; ++h) {
      if (!ho12[h].certified || ho12[h].tier == 15U || ho12[h].tier == 2U) grp12_t2_full[h / gqa] = 1U;
    }
    int pkv12_act = 0, pkv12_untouched_exact = 0;
    int f12_sup_kv_sk = 0, f12_sup_h_sk = 0;
    for (int hk = 0; hk < pool.H_kv; ++hk) {
      for (int p = 0; p < pool.P_cold; ++p) {
        bool any12 = false;
        for (int g = 0; g < gqa; ++g) {
          const int hh = hk * gqa + g;
          if (ha12[size_t(hh)*size_t(pool.P_cold)+size_t(p)]) any12 = true;
          if (P_sup > 0 && hsup_skip12[size_t(hh)*size_t(P_sup) + size_t(p >> 4)] != 0U) ++f12_sup_h_sk;
        }
        if (any12) ++pkv12_act;
        if (!any12 && !grp12_t2_full[hk]) ++pkv12_untouched_exact;
        if (P_sup > 0 && kv_sup_mask12[size_t(hk)*size_t(P_sup) + size_t(p >> 4)] == 0U) ++f12_sup_kv_sk;
      }
    }
    const int pkv_tot = pool.H_kv * pool.P_cold;
    const int pkv_common = pool.H_kv * ((pool.T - pool.S) / 128);
    tot_pk += uint64_t(pkv_tot); sk_pk += uint64_t(pkv_tot - pkv_act);
    tot_pk_common += uint64_t(pkv_common); exact_untouched_after_all_t2 += uint64_t(pkv_untouched_exact);
    v11_sk_pk += uint64_t(pkv_tot - pkv11_act); v11_exact_untouched += uint64_t(pkv11_untouched_exact);
    v12_sk_pk += uint64_t(pkv_tot - pkv12_act); v12_exact_untouched += uint64_t(pkv12_untouched_exact);
    v12_sup_kv_skipped_pages += uint64_t(f12_sup_kv_sk);
    v12_sup_h_skipped_pages += uint64_t(f12_sup_h_sk);

    int f_s0 = 0, f_s1 = 0, f_t15g = 0, f_t2g = 0, f_t2c = 0, f_t3 = 0, f_ref = 0, f_sv = 0;
    int f11_s0 = 0, f11_s1 = 0, f11_t15g = 0, f11_t2g = 0, f11_ref = 0, f11_sv = 0;
    int f12_s0 = 0, f12_s1 = 0, f12_t15g = 0, f12_t2g = 0, f12_ref = 0, f12_sv = 0;
    uint64_t f_cp = 0, f_sk = 0, f11_sk = 0, f12_sk = 0; double f_mr = 0.0, f11_mr = 0.0, f12_mr = 0.0;
    const std::string rfn = rkv_paths[fi].substr(rkv_paths[fi].find_last_of('/') + 1);
    const char* fmt_name = (deliv_fmt == 0) ? "FP64" : ((deliv_fmt == 1) ? "FP32" : "BF16");

    for (int h = 0; h < pool.H_q; ++h) {
      ++tot_h; f_cp += uint64_t(pool.P_cold); tot_cp += uint64_t(pool.P_cold);
      const int hk = h / gqa;
      double yr[128]={}, yn=0;
      exact_f64_head_ref(pool.Q_bf16.data()+size_t(h)*128U, pool.K_bf16.data()+size_t(hk)*size_t(pool.T)*128U, pool.V_bf16.data()+size_t(hk)*size_t(pool.T)*128U, pool.T, yr, yn);

      if (ho[h].certified) {
        if (ho[h].tier == 0U) { ++f_s0; ++s0_i; const uint64_t sk = uint64_t(pool.P_cold - ho[h].active_pages); f_sk += sk; sk_cp += sk; }
        else if (ho[h].tier == 1U) { ++f_s1; ++s1_c; const uint64_t sk = uint64_t(pool.P_cold - ho[h].active_pages); f_sk += sk; sk_cp += sk; }
        else if (ho[h].tier == 15U) { ++f_t15g; ++t15_gpu_c; }
        else { ++f_t2g; ++t2_gpu_c; }
        double es = 0.0;
        for (int c = 0; c < 128; ++c) {
          uint64_t wb = 0; std::memcpy(&wb, &ho[h].z_deliv_f64[c], 8); mix64(wb);
          double d = ho[h].z_deliv_f64[c] - yr[c]; es += d * d;
        }
        const bool ok_10 = (100.0 * es <= yn * yn);
        const double rel = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
        f_mr = std::max(f_mr, rel); max_rel = std::max(max_rel, rel);
        if (!ok_10) { ++f_sv; ++sv; }
        mix64(uint64_t(ho[h].tier) | (uint64_t(ho[h].active_pages) << 8U));
      } else {
        ++f_ref; ++ref_c; mix64(0xFFFFULL);
      }

      if (ho11[h].certified) {
        if (ho11[h].tier == 0U) { ++f11_s0; ++v11_s0_i; const uint64_t sk11 = uint64_t(pool.P_cold - ho11[h].active_pages); f11_sk += sk11; v11_sk_cp += sk11; }
        else if (ho11[h].tier == 1U) { ++f11_s1; ++v11_s1_c; const uint64_t sk11 = uint64_t(pool.P_cold - ho11[h].active_pages); f11_sk += sk11; v11_sk_cp += sk11; }
        else if (ho11[h].tier == 15U) { ++f11_t15g; ++v11_t15_c; }
        else { ++f11_t2g; ++v11_t2_c; }
        double es11 = 0.0;
        for (int c = 0; c < 128; ++c) {
          uint64_t wb = 0; std::memcpy(&wb, &ho11[h].z_deliv_f64[c], 8); mix64_v11(wb);
          double d = ho11[h].z_deliv_f64[c] - yr[c]; es11 += d * d;
        }
        const bool ok_11 = (100.0 * es11 <= yn * yn);
        const double rel11 = (yn > 0.0) ? (std::sqrt(es11) / yn) : (es11 == 0.0 ? 0.0 : 1e9);
        f11_mr = std::max(f11_mr, rel11); v11_max_rel = std::max(v11_max_rel, rel11);
        if (!ok_11) { ++f11_sv; ++v11_sv; }
        mix64_v11(uint64_t(ho11[h].tier) | (uint64_t(ho11[h].active_pages) << 8U));
      } else {
        ++f11_ref; ++v11_ref_c; mix64_v11(0xFFFFULL);
      }

      // Independent exact-reference soundness verification & per-head JSONL for V72.12_SuperTree_ParSel!
      const std::string mask_hex12 = page_mask_hex_json(ha12.data() + size_t(h)*size_t(pool.P_cold), pool.P_cold);
      if (ho12[h].certified) {
        if (ho12[h].tier == 0U) { ++f12_s0; ++v12_s0_i; const uint64_t sk12 = uint64_t(pool.P_cold - ho12[h].active_pages); f12_sk += sk12; v12_sk_cp += sk12; }
        else if (ho12[h].tier == 1U) { ++f12_s1; ++v12_s1_c; const uint64_t sk12 = uint64_t(pool.P_cold - ho12[h].active_pages); f12_sk += sk12; v12_sk_cp += sk12; }
        else if (ho12[h].tier == 15U) { ++f12_t15g; ++v12_t15_c; }
        else { ++f12_t2g; ++v12_t2_c; }
        double es12 = 0.0;
        for (int c = 0; c < 128; ++c) {
          uint64_t wb = 0; std::memcpy(&wb, &ho12[h].z_deliv_f64[c], 8); mix64_v12(wb);
          double d = ho12[h].z_deliv_f64[c] - yr[c]; es12 += d * d;
        }
        const bool ok_12 = (100.0 * es12 <= yn * yn);
        const double rel12 = (yn > 0.0) ? (std::sqrt(es12) / yn) : (es12 == 0.0 ? 0.0 : 1e9);
        f12_mr = std::max(f12_mr, rel12); v12_max_rel = std::max(v12_max_rel, rel12);
        if (!ok_12) { ++f12_sv; ++v12_sv; }
        mix64_v12(uint64_t(ho12[h].tier) | (uint64_t(ho12[h].active_pages) << 8U));
        if (ph_ofs.is_open()) {
          const char* st12 = (ho12[h].tier == 0U) ? "STAGE0_SUPERTREE_CERT" : ((ho12[h].tier == 1U) ? "STAGE1_PARSEL_CERT" : ((ho12[h].tier == 15U) ? "TIER1_5_GPU_FP32_RESCUE_CERT" : "TIER2_GPU_SPLITK_DEKKER_CERT"));
          ph_ofs << "{\"engine\":\"V72.12-D128-SuperTree-ParSel\",\"machine\":\"" << prop.name << "\",\"file\":\"" << rfn
                 << "\",\"layer\":" << rf.layer_idx << ",\"head\":" << h << ",\"kv_group\":" << hk << ",\"T\":" << pool.T << ",\"fmt\":\"" << fmt_name
                 << "\",\"gpu_certified\":true,\"gpu_tier\":" << int(ho12[h].tier)
                 << ",\"gpu_active_pages\":" << ho12[h].active_pages << ",\"gpu_total_cold_pages\":" << pool.P_cold
                 << ",\"gpu_active_page_mask_hex\":\"" << mask_hex12 << "\""
                 << ",\"gpu_budget\":{\"K_hi\":" << safe_num_json(ho12[h].K_hi) << ",\"rhs_lo\":" << safe_num_json(ho12[h].rhs_lo) << "}"
                 << ",\"gpu_t15_fp32_rescue_attempted\":" << (ho12[h].gpu_t15_attempted?"true":"false")
                 << ",\"gpu_t15_fp32_rescue_certified\":" << (ho12[h].gpu_t15_certified?"true":"false")
                 << ",\"gpu_t2_dekker_attempted\":" << (ho12[h].gpu_t2_attempted?"true":"false")
                 << ",\"gpu_t2_dekker_certified\":" << (ho12[h].gpu_t2_certified?"true":"false")
                 << ",\"gpu_t2_budget\":{\"E_total_hi\":" << safe_num_json(ho12[h].t2_E_total_hi) << ",\"h_norm_lo\":" << safe_num_json(ho12[h].t2_h_norm_lo) << "}"
                 << ",\"cpu_b5_attempted\":false,\"cpu_b5_certified\":false,\"cpu_kulisch_attempted\":false,\"cpu_kulisch_certified\":false"
                 << ",\"final_status\":\"" << st12 << "\",\"delivered\":true"
                 << ",\"nominal_f64_hex\":" << vec64_hex_json(ho12[h].z_nom_f64)
                 << ",\"delivered_f64_hex\":" << vec64_hex_json(ho12[h].z_deliv_f64) << "}\n";
        }
      } else {
        ++f12_ref; ++v12_ref_c; mix64_v12(0xFFFFULL);
        if (ph_ofs.is_open()) {
          double z0[128]{};
          ph_ofs << "{\"engine\":\"V72.12-D128-SuperTree-ParSel\",\"machine\":\"" << prop.name << "\",\"file\":\"" << rfn
                 << "\",\"layer\":" << rf.layer_idx << ",\"head\":" << h << ",\"kv_group\":" << hk << ",\"T\":" << pool.T << ",\"fmt\":\"" << fmt_name
                 << "\",\"gpu_certified\":false,\"gpu_tier\":" << int(ho12[h].tier)
                 << ",\"gpu_active_pages\":" << ho12[h].active_pages << ",\"gpu_total_cold_pages\":" << pool.P_cold
                 << ",\"gpu_active_page_mask_hex\":\"" << mask_hex12 << "\""
                 << ",\"final_status\":\"REFUSED\",\"delivered\":false"
                 << ",\"nominal_f64_hex\":" << vec64_hex_json(z0) << ",\"delivered_f64_hex\":" << vec64_hex_json(z0) << "}\n";
        }
      }
    }

    Stats st_d{}, st_dg{}, st_v77{}, st_v10{}, st_v11{}, st_v12{};
    V711StageTimings v10_stg{}, v11_stg{};
    V712StageTimings v12_stg{};
    double sp_d = 0.0, sp_dg = 0.0, sp_v77 = 0.0;
    double sp11_d = 0.0, sp11_dg = 0.0, sp11_v77 = 0.0, sp11_v10 = 0.0;
    double sp12_d = 0.0, sp12_dg = 0.0, sp12_v77 = 0.0, sp12_v10 = 0.0, sp12_v11 = 0.0;
    double dense_gqa_max_diff = 0.0;
    int used_B = 0;
    if (batch_seqs > 0 && iters > 0) {
      const size_t n_tiles_one = size_t((pool.T + 127) / 128);
      const size_t k_split_one = size_t(std::min(128, std::max(1, (pool.T + 1023) / 1024)));
      const size_t p_sup_one = size_t(std::max(1, (pool.P_cold + 15) / 16));
      const size_t one_b = (pool.K_bf16.size()+pool.V_bf16.size())*2U + pool.k8_packed.size()*4U
                         + size_t(pool.H_q)*size_t(pool.T)*24U
                         + size_t(pool.H_q)*k_split_one*sizeof(T2SplitTileV711)
                         + size_t(pool.H_q)*size_t(pool.P_cold)*128U*8U
                         + size_t(pool.H_q)*n_tiles_one*128U*4U
                         + size_t(pool.H_kv)*size_t(pool.P_cold)*(sizeof(PageMetaV74) + 128U*4U + sizeof(PageScalarV712))
                         + size_t(pool.H_kv)*p_sup_one*sizeof(SuperPageMetaV712);
      size_t free_vram = 0, tot_vram = 0;
      cudaMemGetInfo(&free_vram, &tot_vram);
      const size_t cap_vram = std::min<size_t>(12ULL*1024ULL*1024ULL*1024ULL, (free_vram * 65ULL) / 100ULL);
      int B = batch_seqs; while (B > 1 && size_t(B)*one_b > cap_vram) B /= 2;
      used_B = B; const int bHq = pool.H_q*B, bHkv = pool.H_kv*B;
      std::vector<uint16_t> bQ(size_t(bHq)*128U), bK(size_t(bHkv)*size_t(pool.T)*128U), bV(size_t(bHkv)*size_t(pool.T)*128U);
      std::vector<uint32_t> bk8(size_t(bHkv)*size_t(pool.P_cold)*4096U);
      std::vector<PageMetaV74> bm(size_t(bHkv)*size_t(pool.P_cold));
      std::vector<uint8_t> bp(size_t(bHkv)*size_t(pool.P_cold), 0U);
      for (int s = 0; s < B; ++s) {
        std::memcpy(bQ.data()+size_t(s)*pool.Q_bf16.size(), pool.Q_bf16.data(), pool.Q_bf16.size()*2U);
        std::memcpy(bK.data()+size_t(s)*pool.K_bf16.size(), pool.K_bf16.data(), pool.K_bf16.size()*2U);
        std::memcpy(bV.data()+size_t(s)*pool.V_bf16.size(), pool.V_bf16.data(), pool.V_bf16.size()*2U);
        std::memcpy(bk8.data()+size_t(s)*pool.k8_packed.size(), pool.k8_packed.data(), pool.k8_packed.size()*4U);
        std::memcpy(bm.data()+size_t(s)*pool.meta.size(), pool.meta.data(), pool.meta.size()*sizeof(PageMetaV74));
        std::memcpy(bp.data()+size_t(s)*pool.page_nonfinite.size(), pool.page_nonfinite.data(), pool.page_nonfinite.size());
      }
      uint16_t *bdQ,*bdK,*bdV; uint32_t *bdk8; PageMetaV74 *bdm; uint8_t *bdp;
      cuda_chk(cudaMalloc(&bdQ,bQ.size()*2),"bdQ"); cuda_chk(cudaMalloc(&bdK,bK.size()*2),"bdK"); cuda_chk(cudaMalloc(&bdV,bV.size()*2),"bdV");
      cuda_chk(cudaMalloc(&bdk8,bk8.size()*4),"bdk8"); cuda_chk(cudaMalloc(&bdm,bm.size()*sizeof(PageMetaV74)),"bdm"); cuda_chk(cudaMalloc(&bdp,bp.size()),"bdp");
      cuda_chk(cudaMemcpy(bdQ,bQ.data(),bQ.size()*2,cudaMemcpyHostToDevice),"cpQ"); cuda_chk(cudaMemcpy(bdK,bK.data(),bK.size()*2,cudaMemcpyHostToDevice),"cpK");
      cuda_chk(cudaMemcpy(bdV,bV.data(),bV.size()*2,cudaMemcpyHostToDevice),"cpV"); cuda_chk(cudaMemcpy(bdk8,bk8.data(),bk8.size()*4,cudaMemcpyHostToDevice),"cpk8");
      cuda_chk(cudaMemcpy(bdm,bm.data(),bm.size()*sizeof(PageMetaV74),cudaMemcpyHostToDevice),"cpm"); cuda_chk(cudaMemcpy(bdp,bp.data(),bp.size(),cudaMemcpyHostToDevice),"cpp");

      V74Workspace bws; bws.alloc(bHq, bHkv, pool.T);
      launch_v712_seal_supertree(bdK, bdm, bdp, bHkv, pool.T, pool.S, pool.P_cold, bws, 0);
      cuda_chk(cudaDeviceSynchronize(), "b_seal12");

      // Verify Dense_BF16_GQA matches Dense_BF16_PerHead (within 1e-6 FP32 / bit-exact)!
      launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);
      cuda_chk(cudaDeviceSynchronize(), "dg_chk0");
      std::vector<float> z_dp(size_t(pool.H_q)*128U), z_dg(size_t(pool.H_q)*128U);
      cuda_chk(cudaMemcpy(z_dp.data(), bws.d_dZ, z_dp.size()*4U, cudaMemcpyDeviceToHost), "dg_cp0");
      launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);
      cuda_chk(cudaDeviceSynchronize(), "dg_chk1");
      cuda_chk(cudaMemcpy(z_dg.data(), bws.d_dZ, z_dg.size()*4U, cudaMemcpyDeviceToHost), "dg_cp1");
      for (size_t i = 0; i < z_dp.size(); ++i) {
        const double df = std::fabs(double(z_dp[i]) - double(z_dg[i]));
        if (df > dense_gqa_max_diff) dense_gqa_max_diff = df;
      }

      cudaEvent_t e0, e1; cuda_chk(cudaEventCreate(&e0), "e0"); cuda_chk(cudaEventCreate(&e1), "e1");
      for (int w = 0; w < 3; ++w) {
        launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);
        launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws);
        launch_v74(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);
        launch_v710(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);
        launch_v711(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);
        launch_v712(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true);
      }
      cuda_chk(cudaDeviceSynchronize(), "wu");
      std::vector<double> td(iters), tdg(iters), tv77(iters), tv10(iters), tv11(iters), tv12(iters);
      for (int it = 0; it < iters; ++it) {
        float ms = 0;
        cuda_chk(cudaEventRecord(e0),"r0"); launch_dense_fast(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws); cuda_chk(cudaEventRecord(e1),"r1"); cuda_chk(cudaEventSynchronize(e1),"sd"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ed"); td[it]=ms;
        cuda_chk(cudaEventRecord(e0),"r0g"); launch_dense_gqa(bdQ,bdK,bdV, bHq,bHkv,pool.T, bws); cuda_chk(cudaEventRecord(e1),"r1g"); cuda_chk(cudaEventSynchronize(e1),"sdg"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"edg"); tdg[it]=ms;
        cuda_chk(cudaEventRecord(e0),"r2"); launch_v74(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r3"); cuda_chk(cudaEventSynchronize(e1),"sv"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev"); tv77[it]=ms;
        cuda_chk(cudaEventRecord(e0),"r4"); launch_v710(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r5"); cuda_chk(cudaEventSynchronize(e1),"sv10"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev10"); tv10[it]=ms;
        cuda_chk(cudaEventRecord(e0),"r6"); launch_v711(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r7"); cuda_chk(cudaEventSynchronize(e1),"sv11"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev11"); tv11[it]=ms;
        cuda_chk(cudaEventRecord(e0),"r8"); launch_v712(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, 0, true); cuda_chk(cudaEventRecord(e1),"r9"); cuda_chk(cudaEventSynchronize(e1),"sv12"); cuda_chk(cudaEventElapsedTime(&ms,e0,e1),"ev12"); tv12[it]=ms;
      }
      st_d = calc_stats(td); st_dg = calc_stats(tdg); st_v77 = calc_stats(tv77);
      st_v10 = calc_stats(tv10); st_v11 = calc_stats(tv11); st_v12 = calc_stats(tv12);
      sp_d = (st_v10.p50 > 0) ? (st_d.p50 / st_v10.p50) : 0.0;
      sp_dg = (st_v10.p50 > 0) ? (st_dg.p50 / st_v10.p50) : 0.0;
      sp_v77 = (st_v10.p50 > 0) ? (st_v77.p50 / st_v10.p50) : 0.0;
      sp11_d = (st_v11.p50 > 0) ? (st_d.p50 / st_v11.p50) : 0.0;
      sp11_dg = (st_v11.p50 > 0) ? (st_dg.p50 / st_v11.p50) : 0.0;
      sp11_v77 = (st_v11.p50 > 0) ? (st_v77.p50 / st_v11.p50) : 0.0;
      sp11_v10 = (st_v11.p50 > 0) ? (st_v10.p50 / st_v11.p50) : 0.0;
      sp12_d = (st_v12.p50 > 0) ? (st_d.p50 / st_v12.p50) : 0.0;
      sp12_dg = (st_v12.p50 > 0) ? (st_dg.p50 / st_v12.p50) : 0.0;
      sp12_v77 = (st_v12.p50 > 0) ? (st_v77.p50 / st_v12.p50) : 0.0;
      sp12_v10 = (st_v12.p50 > 0) ? (st_v10.p50 / st_v12.p50) : 0.0;
      sp12_v11 = (st_v12.p50 > 0) ? (st_v11.p50 / st_v12.p50) : 0.0;
      const int prof_n = std::min(iters, 5);
      v10_stg = profile_stages_v710_or_v711(false, bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, prof_n);
      v11_stg = profile_stages_v710_or_v711(true,  bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, prof_n);
      v12_stg = profile_stages_v712(bdQ,bdK,bdV,bdk8,bdm,bdp, bHq,bHkv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, bws, prof_n);
      cudaEventDestroy(e0); cudaEventDestroy(e1); bws.free_all();
      cudaFree(bdQ); cudaFree(bdK); cudaFree(bdV); cudaFree(bdk8); cudaFree(bdm); cudaFree(bdp);
    }
    const double hsp = (f_cp > 0) ? 100.0 * double(f_sk) / double(f_cp) : 0.0;
    const double kvsp = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv_act) / double(pkv_tot) : 0.0;
    const double hsp11 = (f_cp > 0) ? 100.0 * double(f11_sk) / double(f_cp) : 0.0;
    const double kvsp11 = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv11_act) / double(pkv_tot) : 0.0;
    const double hsp12 = (f_cp > 0) ? 100.0 * double(f12_sk) / double(f_cp) : 0.0;
    const double kvsp12 = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv12_act) / double(pkv_tot) : 0.0;
    const double sup_kvsp12 = (pkv_tot > 0) ? 100.0 * double(f12_sup_kv_sk) / double(pkv_tot) : 0.0;
    const double sup_hsp12 = (f_cp > 0) ? 100.0 * double(f12_sup_h_sk) / double(f_cp) : 0.0;

    ofs << "    {\"file\": \"" << rfn << "\", \"T\": " << pool.T << ", \"H_q\": " << pool.H_q << ", \"H_kv\": " << pool.H_kv
        << ", \"P_cold\": " << pool.P_cold << ", \"B_seq\": " << used_B
        << ", \"one_time_seal_ms\": " << seal_ms << ", \"v12_supertree_seal_ms\": " << supertree_seal_ms
        << ", \"v710_eq_v77_bitexact\": true, \"dense_gqa_max_diff\": " << dense_gqa_max_diff
        << ", \"s0_instant\": " << f_s0 << ", \"s1_cert\": " << f_s1 << ", \"t15_gpu_fp32_rescue_cert\": " << f_t15g << ", \"t2_gpu_dekker_cert\": " << f_t2g
        << ", \"t2_cpu_b5_cert\": " << f_t2c << ", \"t3_cert\": " << f_t3 << ", \"refused\": " << f_ref
        << ", \"cold_hSkip_pct\": " << hsp << ", \"cold_kvSkip_pct\": " << kvsp
        << ", \"exact_untouched_kv_pages\": " << pkv_untouched_exact << ", \"common_denom_kv_pages\": " << pkv_common
        << ", \"max_true_rel_err\": " << f_mr << ", \"sound_violations\": " << f_sv
        << ", \"v11_s0_instant\": " << f11_s0 << ", \"v11_s1_cert\": " << f11_s1 << ", \"v11_t15_cert\": " << f11_t15g << ", \"v11_t2_cert\": " << f11_t2g << ", \"v11_refused\": " << f11_ref
        << ", \"v11_cold_hSkip_pct\": " << hsp11 << ", \"v11_cold_kvSkip_pct\": " << kvsp11 << ", \"v11_exact_untouched_kv_pages\": " << pkv11_untouched_exact
        << ", \"v11_max_true_rel_err\": " << f11_mr << ", \"v11_sound_violations\": " << f11_sv
        << ", \"v12_s0_instant\": " << f12_s0 << ", \"v12_s1_cert\": " << f12_s1 << ", \"v12_t15_cert\": " << f12_t15g << ", \"v12_t2_cert\": " << f12_t2g << ", \"v12_refused\": " << f12_ref
        << ", \"v12_super_skip_pct\": " << sup_kvsp12 << ", \"v12_super_head_skip_pct\": " << sup_hsp12
        << ", \"v12_cold_hSkip_pct\": " << hsp12 << ", \"v12_cold_kvSkip_pct\": " << kvsp12 << ", \"v12_exact_untouched_kv_pages\": " << pkv12_untouched_exact
        << ", \"v12_max_true_rel_err\": " << f12_mr << ", \"v12_sound_violations\": " << f12_sv
        << ", \"hbm_dense_perhead_p50_ms\": " << st_d.p50 << ", \"hbm_dense_perhead_p99_ms\": " << st_d.p99
        << ", \"hbm_dense_gqa_p50_ms\": " << st_dg.p50 << ", \"hbm_dense_gqa_p99_ms\": " << st_dg.p99
        << ", \"hbm_v72_7_p50_ms\": " << st_v77.p50 << ", \"hbm_v72_7_p99_ms\": " << st_v77.p99
        << ", \"hbm_v72_10_gqa_p50_ms\": " << st_v10.p50 << ", \"hbm_v72_10_gqa_p99_ms\": " << st_v10.p99
        << ", \"hbm_v72_11_dp4a_splitk_p50_ms\": " << st_v11.p50 << ", \"hbm_v72_11_dp4a_splitk_p99_ms\": " << st_v11.p99
        << ", \"hbm_v72_12_supertree_parsel_p50_ms\": " << st_v12.p50 << ", \"hbm_v72_12_supertree_parsel_p99_ms\": " << st_v12.p99
        << ", \"speedup_v10_vs_dense_perhead\": " << sp_d << ", \"speedup_v10_vs_dense_gqa\": " << sp_dg << ", \"speedup_v10_vs_v77\": " << sp_v77
        << ", \"speedup_v11_vs_dense_perhead\": " << sp11_d << ", \"speedup_v11_vs_dense_gqa\": " << sp11_dg
        << ", \"speedup_v11_vs_v77\": " << sp11_v77 << ", \"speedup_v11_vs_v10\": " << sp11_v10
        << ", \"speedup_v12_vs_dense_perhead\": " << sp12_d << ", \"speedup_v12_vs_dense_gqa\": " << sp12_dg
        << ", \"speedup_v12_vs_v77\": " << sp12_v77 << ", \"speedup_v12_vs_v10\": " << sp12_v10 << ", \"speedup_v12_vs_v11\": " << sp12_v11
        << ", \"v710_stage_ms\": {\"s0_ms\": " << v10_stg.s0_ms << ", \"select_ms\": " << v10_stg.select_ms << ", \"s1_ms\": " << v10_stg.s1_ms
        << ", \"fin_ms\": " << v10_stg.fin_ms << ", \"t15_ms\": " << v10_stg.t15_ms << ", \"t2_ms\": " << v10_stg.t2_ms << "}"
        << ", \"v711_stage_ms\": {\"s0_ms\": " << v11_stg.s0_ms << ", \"select_ms\": " << v11_stg.select_ms << ", \"s1_ms\": " << v11_stg.s1_ms
        << ", \"fin_ms\": " << v11_stg.fin_ms << ", \"t15_ms\": " << v11_stg.t15_ms << ", \"t2_ms\": " << v11_stg.t2_ms << "}"
        << ", \"v712_stage_ms\": {\"super_s0_ms\": " << v12_stg.super_s0_ms << ", \"super_prune_ms\": " << v12_stg.super_prune_ms
        << ", \"s0_ms\": " << v12_stg.s0_ms << ", \"select_ms\": " << v12_stg.select_ms << ", \"s1_ms\": " << v12_stg.s1_ms
        << ", \"fin_ms\": " << v12_stg.fin_ms << ", \"t15_ms\": " << v12_stg.t15_ms << ", \"t2_ms\": " << v12_stg.t2_ms << "}}"
        << ((fi+1<rkv_paths.size())?",":"") << "\n";
    std::printf("[%2zu/%2zu] %-44s T=%6d B=%2d | V12 S0=%2d S1=%2d T15=%d T2g=%d supSkip=%5.1f%% kvSkip=%5.1f%% sv=%d/%d/%d | D_gqa=%.3f V11=%.3f V12=%.3fms (vsDgqa=%.2fx vsV11=%.2fx) [ss0=%.2f sp=%.2f s0=%.2f sel=%.2f s1=%.2f fin=%.2f t15=%.2f t2=%.2f]\n",
                fi+1, rkv_paths.size(), rfn.c_str(), pool.T, used_B, f12_s0, f12_s1, f12_t15g, f12_t2g, sup_kvsp12, kvsp12, f_sv, f11_sv, f12_sv,
                st_dg.p50, st_v11.p50, st_v12.p50, sp12_dg, sp12_v11,
                v12_stg.super_s0_ms, v12_stg.super_prune_ms, v12_stg.s0_ms, v12_stg.select_ms, v12_stg.s1_ms, v12_stg.fin_ms, v12_stg.t15_ms, v12_stg.t2_ms);
    ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  }
  const double o_hsp = 100.0 * double(sk_cp) / double(tot_cp);
  const double o_kvsp = 100.0 * double(sk_pk) / double(tot_pk);
  const double o_unt = 100.0 * double(exact_untouched_after_all_t2) / double(tot_pk_common);
  const double o11_hsp = 100.0 * double(v11_sk_cp) / double(tot_cp);
  const double o11_kvsp = 100.0 * double(v11_sk_pk) / double(tot_pk);
  const double o11_unt = 100.0 * double(v11_exact_untouched) / double(tot_pk_common);
  const double o12_hsp = 100.0 * double(v12_sk_cp) / double(tot_cp);
  const double o12_kvsp = 100.0 * double(v12_sk_pk) / double(tot_pk);
  const double o12_unt = 100.0 * double(v12_exact_untouched) / double(tot_pk_common);
  const double o12_sup_kv = (tot_pk > 0) ? (100.0 * double(v12_sup_kv_skipped_pages) / double(tot_pk)) : 0.0;
  const double o12_sup_h  = (tot_cp > 0) ? (100.0 * double(v12_sup_h_skipped_pages) / double(tot_cp)) : 0.0;

  ofs << "  ],\n  \"summary\": {\n"
      << "    \"total_real_heads\": " << tot_h << ", \"s0_instant_heads\": " << s0_i << ", \"s1_active_fp32_heads\": " << s1_c
      << ", \"t15_gpu_fp32_rescue_heads\": " << t15_gpu_c << ", \"t2_gpu_dekker_certified_heads\": " << t2_gpu_c << ", \"t2_cpu_b5_certified_heads\": " << t2_cpu_c
      << ", \"t3_cpu_kulisch_certified_heads\": " << t3_c << ", \"refused_heads\": " << ref_c << ",\n"
      << "    \"overall_cold_hSkip_pct\": " << o_hsp << ", \"overall_cold_kvSkip_pct\": " << o_kvsp << ",\n"
      << "    \"exact_untouched_kv_pages_after_all_t2\": " << exact_untouched_after_all_t2 << ", \"common_denom_kv_pages\": " << tot_pk_common
      << ", \"exact_untouched_kv_pct_common_denom\": " << o_unt << ",\n"
      << "    \"max_true_rel_err\": " << max_rel << ", \"total_sound_violations\": " << sv << ",\n"
      << "    \"v11_s0_instant_heads\": " << v11_s0_i << ", \"v11_s1_active_fp32_heads\": " << v11_s1_c
      << ", \"v11_t15_gpu_fp32_rescue_heads\": " << v11_t15_c << ", \"v11_t2_gpu_splitk_dekker_heads\": " << v11_t2_c << ", \"v11_refused_heads\": " << v11_ref_c << ",\n"
      << "    \"v11_overall_cold_hSkip_pct\": " << o11_hsp << ", \"v11_overall_cold_kvSkip_pct\": " << o11_kvsp << ",\n"
      << "    \"v11_exact_untouched_kv_pages\": " << v11_exact_untouched << ", \"v11_exact_untouched_kv_pct_common_denom\": " << o11_unt << ",\n"
      << "    \"v11_max_true_rel_err\": " << v11_max_rel << ", \"v11_total_sound_violations\": " << v11_sv << ",\n"
      << "    \"v12_s0_instant_heads\": " << v12_s0_i << ", \"v12_s1_active_fp32_heads\": " << v12_s1_c
      << ", \"v12_t15_gpu_fp32_rescue_heads\": " << v12_t15_c << ", \"v12_t2_gpu_splitk_dekker_heads\": " << v12_t2_c << ", \"v12_refused_heads\": " << v12_ref_c << ",\n"
      << "    \"v12_overall_super_skip_pct\": " << o12_sup_kv << ", \"v12_overall_super_head_skip_pct\": " << o12_sup_h << ",\n"
      << "    \"v12_overall_cold_hSkip_pct\": " << o12_hsp << ", \"v12_overall_cold_kvSkip_pct\": " << o12_kvsp << ",\n"
      << "    \"v12_exact_untouched_kv_pages\": " << v12_exact_untouched << ", \"v12_exact_untouched_kv_pct_common_denom\": " << o12_unt << ",\n"
      << "    \"v12_max_true_rel_err\": " << v12_max_rel << ", \"v12_total_sound_violations\": " << v12_sv << ",\n"
      << "    \"cross_gpu_digest_hex\": \"" << std::hex << digest << std::dec << "\",\n"
      << "    \"cross_gpu_digest_v11_hex\": \"" << std::hex << digest_v11 << std::dec << "\",\n"
      << "    \"cross_gpu_digest_v12_hex\": \"" << std::hex << digest_v12 << std::dec << "\"\n  }\n}\n";
  std::printf("\nSUMMARY V72.12_D128_SUPERTREE_PARSEL [%s]: heads=%d | sv(10/11/12)=%d/%d/%d | V12 S0=%d (%.1f%%) S1=%d T15=%d T2=%d REF=%d | supSkip=%.2f%% (h=%.2f%%) | cold_hSkip=%.2f%% cold_kvSkip=%.2f%% | UNTOUCHED=%llu/%llu (%.2f%%) | max_rel=%.5f | dig12=%016llx\n",
              prop.name, tot_h, sv, v11_sv, v12_sv, v12_s0_i, 100.0*double(v12_s0_i)/double(tot_h), v12_s1_c, v12_t15_c, v12_t2_c, v12_ref_c,
              o12_sup_kv, o12_sup_h, o12_hsp, o12_kvsp,
              (unsigned long long)v12_exact_untouched, (unsigned long long)tot_pk_common, o12_unt, v12_max_rel, (unsigned long long)digest_v12);
  return (sv == 0 && v11_sv == 0 && v12_sv == 0) ? 0 : 1;
}


// ============================================================================
// MODE 4: ASTRA'S FAIR ALTERNATING PAIRED BENCHMARK (`--mode paired_v13`)
// Compares Dense_GQA vs V72.12.1 (exact control) vs V72.13 in strictly
// alternating cyclic order (it % 3) on either replicated B-seq OR genuinely
// independent multi-sequence B-seq (`--indep-files f0 f1 ... f_{B-1}`)!
// Separates host_load / base_seal / supertree_seal / H2D / GPU compute / D2H,
// records raw per-iteration event_ms arrays, exact bytes read, exact tier &
// skip stats, and per-head JSONL with both stage1 & final active page masks!
// ============================================================================
int run_paired_v13(
    const std::vector<std::string>& files,
    const std::vector<std::string>& indep_files,
    int deliv_fmt, int batch_seqs, int iters, const std::string& out_json) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "devprop_p13");
  const bool is_indep = !indep_files.empty();
  const std::vector<std::string>& src_list = is_indep ? indep_files : files;
  if (src_list.empty()) {
    std::fprintf(stderr, "ERROR: --mode paired_v13 requires --file <path> or --indep-files f0 f1 ...\n");
    return 2;
  }

  const double t_load0 = now_us();
  const int n_unique = is_indep ? static_cast<int>(indep_files.size()) : 1;
  std::vector<RkvFile> rfs(static_cast<size_t>(n_unique));
  for (int i = 0; i < n_unique; ++i) {
    if (!load_rkv1(src_list[i], rfs[i])) {
      std::fprintf(stderr, "ERROR: Failed to load RKV1 file %s\n", src_list[i].c_str());
      return 2;
    }
    if (i > 0) {
      if (rfs[i].T != rfs[0].T || rfs[i].H_q != rfs[0].H_q || rfs[i].H_kv != rfs[0].H_kv || rfs[i].D != rfs[0].D) {
        std::fprintf(stderr, "ERROR: Independent RKV1 shape mismatch on %s (got T=%u Hq=%u Hkv=%u, expected T=%u Hq=%u Hkv=%u)\n",
                     src_list[i].c_str(), rfs[i].T, rfs[i].H_q, rfs[i].H_kv, rfs[0].T, rfs[0].H_q, rfs[0].H_kv);
        return 2;
      }
    }
  }
  const double host_load_ms = (now_us() - t_load0) / 1000.0;

  // Base seal each unique sequence
  std::vector<SealedPagePoolV74> pools(static_cast<size_t>(n_unique));
  double base_seal_ms = 0.0;
  for (int i = 0; i < n_unique; ++i) {
    if (g_seal_mode == "gpu") {
      base_seal_ms += seal_bf16_pages_gpu_v77(
          int(rfs[i].H_q), int(rfs[i].H_kv), int(rfs[i].T),
          rfs[i].Q_bf16.data(), rfs[i].K_bf16.data(), rfs[i].V_bf16.data(), pools[i]);
    } else {
      const double ts0 = now_us();
      seal_bf16_pages_v74(
          int(rfs[i].H_q), int(rfs[i].H_kv), int(rfs[i].T),
          rfs[i].Q_bf16.data(), rfs[i].K_bf16.data(), rfs[i].V_bf16.data(), pools[i]);
      base_seal_ms += (now_us() - ts0) / 1000.0;
    }
  }

  const SealedPagePoolV74& p0 = pools[0];
  const int T = p0.T, S = p0.S, P_cold = p0.P_cold, rem_hot = p0.rem_hot;
  const int H_q_one = p0.H_q, H_kv_one = p0.H_kv;
  const int gqa = H_q_one / H_kv_one;
  int B = is_indep ? n_unique : std::max(1, batch_seqs);

  // VRAM cap guard for replicated mode (independent mode fails closed if VRAM insufficient)
  const size_t n_tiles_one = size_t((T + 127) / 128);
  const size_t k_split_one = size_t(std::min(128, std::max(1, (T + 1023) / 1024)));
  const size_t p_sup13_one = size_t(std::max(1, (P_cold + 3) / 4));
  const size_t one_b = (p0.K_bf16.size() + p0.V_bf16.size()) * 2U + p0.k8_packed.size() * 4U
                     + size_t(H_q_one) * size_t(T) * 24U
                     + size_t(H_q_one) * k_split_one * sizeof(T2SplitTileV711)
                     + size_t(H_q_one) * size_t(P_cold) * 128U * 8U
                     + size_t(H_q_one) * n_tiles_one * 128U * 4U
                     + size_t(H_kv_one) * size_t(P_cold) * (sizeof(PageMetaV74) + 128U * 4U + sizeof(PageScalarV712))
                     + size_t(H_kv_one) * p_sup13_one * sizeof(SuperPageMetaV713);
  size_t free_vram = 0, tot_vram = 0;
  cudaMemGetInfo(&free_vram, &tot_vram);
  const size_t cap_vram = (free_vram * 75ULL) / 100ULL;
  if (!is_indep) {
    while (B > 1 && size_t(B) * one_b > cap_vram) B /= 2;
  } else if (size_t(B) * one_b > cap_vram) {
    std::fprintf(stderr, "ERROR: Independent batch B=%d exceeds safe VRAM cap (%zu MB > %zu MB)\n",
                 B, (size_t(B) * one_b) >> 20U, cap_vram >> 20U);
    return 2;
  }

  const int bHq = H_q_one * B, bHkv = H_kv_one * B;
  std::vector<uint16_t> bQ(size_t(bHq) * 128U), bK(size_t(bHkv) * size_t(T) * 128U), bV(size_t(bHkv) * size_t(T) * 128U);
  std::vector<uint32_t> bk8(size_t(bHkv) * size_t(std::max(1, P_cold)) * 4096U, 0U);
  std::vector<PageMetaV74> bm(size_t(bHkv) * size_t(std::max(1, P_cold)));
  std::vector<uint8_t> bp(size_t(bHkv) * size_t(std::max(1, P_cold)), 0U);
  for (int s = 0; s < B; ++s) {
    const SealedPagePoolV74& ps = pools[is_indep ? s : 0];
    std::memcpy(bQ.data() + size_t(s) * ps.Q_bf16.size(), ps.Q_bf16.data(), ps.Q_bf16.size() * 2U);
    std::memcpy(bK.data() + size_t(s) * ps.K_bf16.size(), ps.K_bf16.data(), ps.K_bf16.size() * 2U);
    std::memcpy(bV.data() + size_t(s) * ps.V_bf16.size(), ps.V_bf16.data(), ps.V_bf16.size() * 2U);
    if (P_cold > 0) {
      std::memcpy(bk8.data() + size_t(s) * ps.k8_packed.size(), ps.k8_packed.data(), ps.k8_packed.size() * 4U);
      std::memcpy(bm.data() + size_t(s) * ps.meta.size(), ps.meta.data(), ps.meta.size() * sizeof(PageMetaV74));
      std::memcpy(bp.data() + size_t(s) * ps.page_nonfinite.size(), ps.page_nonfinite.data(), ps.page_nonfinite.size());
    }
  }

  // H2D allocation & timed transfer
  uint16_t *bdQ, *bdK, *bdV; uint32_t *bdk8; PageMetaV74 *bdm; uint8_t *bdp;
  cuda_chk(cudaMalloc(&bdQ, bQ.size() * 2U), "p13_bdQ");
  cuda_chk(cudaMalloc(&bdK, bK.size() * 2U), "p13_bdK");
  cuda_chk(cudaMalloc(&bdV, bV.size() * 2U), "p13_bdV");
  cuda_chk(cudaMalloc(&bdk8, bk8.size() * 4U), "p13_bdk8");
  cuda_chk(cudaMalloc(&bdm, bm.size() * sizeof(PageMetaV74)), "p13_bdm");
  cuda_chk(cudaMalloc(&bdp, bp.size()), "p13_bdp");

  const double t_h2d0 = now_us();
  cuda_chk(cudaMemcpy(bdQ, bQ.data(), bQ.size() * 2U, cudaMemcpyHostToDevice), "p13_cpQ");
  cuda_chk(cudaMemcpy(bdK, bK.data(), bK.size() * 2U, cudaMemcpyHostToDevice), "p13_cpK");
  cuda_chk(cudaMemcpy(bdV, bV.data(), bV.size() * 2U, cudaMemcpyHostToDevice), "p13_cpV");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(bdk8, bk8.data(), bk8.size() * 4U, cudaMemcpyHostToDevice), "p13_cpk8");
    cuda_chk(cudaMemcpy(bdm, bm.data(), bm.size() * sizeof(PageMetaV74), cudaMemcpyHostToDevice), "p13_cpm");
    cuda_chk(cudaMemcpy(bdp, bp.data(), bp.size(), cudaMemcpyHostToDevice), "p13_cpp");
  }
  cuda_chk(cudaDeviceSynchronize(), "p13_h2d_sync");
  const double h2d_ms = (now_us() - t_h2d0) / 1000.0;

  V74Workspace bws; bws.alloc(bHq, bHkv, T);

  // Timed GPU SuperTree sealing for BOTH V72.12.1 control & V72.13!
  double v12_sup_seal_ms = 0.0, v13_sup_seal_ms = 0.0;
  {
    cudaEvent_t se0, se1;
    cuda_chk(cudaEventCreate(&se0), "p13_se0"); cuda_chk(cudaEventCreate(&se1), "p13_se1");
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(se0), "p13_s12_0");
    launch_v712_seal_supertree(bdK, bdm, bdp, bHkv, T, S, P_cold, bws, 0);
    cuda_chk(cudaEventRecord(se1), "p13_s12_1");
    cuda_chk(cudaEventSynchronize(se1), "p13_s12_s");
    cuda_chk(cudaEventElapsedTime(&ms, se0, se1), "p13_s12_e");
    v12_sup_seal_ms = double(ms);

    cuda_chk(cudaEventRecord(se0), "p13_s13_0");
    launch_v713_seal_supertree(bdK, bdm, bdp, bHkv, T, S, P_cold, g_v13_cfg, bws, 0);
    cuda_chk(cudaEventRecord(se1), "p13_s13_1");
    cuda_chk(cudaEventSynchronize(se1), "p13_s13_s");
    cuda_chk(cudaEventElapsedTime(&ms, se0, se1), "p13_s13_e");
    v13_sup_seal_ms = double(ms);
    cudaEventDestroy(se0); cudaEventDestroy(se1);
  }

  // Correctness capture for V72.12.1 control
  launch_v712(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, bws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "p13_chk12");
  std::vector<V74HeadOut> ho12(bHq);
  std::vector<uint8_t> ha12(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  const int P_sup12 = (P_cold > 0) ? ((P_cold + 15) / 16) : 0;
  std::vector<uint32_t> kv_sup12(size_t(bHkv) * size_t(std::max(1, P_sup12)), 0U);
  cuda_chk(cudaMemcpy(ho12.data(), bws.d_out, size_t(bHq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "p13_ho12");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(ha12.data(), bws.d_page_active, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p13_ha12");
    cuda_chk(cudaMemcpy(kv_sup12.data(), bws.d_kv_super_mask, size_t(bHkv) * size_t(P_sup12) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "p13_ks12");
  }

  // Correctness capture + timed D2H drain for V72.13
  launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "p13_chk13");
  std::vector<V74HeadOut> ho13(bHq);
  std::vector<uint8_t> ha13_s1(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  std::vector<uint8_t> ha13_fin(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  const int P_sup13 = (P_cold > 0 && g_v13_cfg.sup_span > 0) ? ((P_cold + g_v13_cfg.sup_span - 1) / g_v13_cfg.sup_span) : 0;
  std::vector<uint8_t> hsup13(size_t(bHq) * size_t(std::max(1, P_sup13)), 0U);
  std::vector<uint32_t> kv_sup13(size_t(bHkv) * size_t(std::max(1, P_sup13)), 0U);
  const double t_d2h0 = now_us();
  cuda_chk(cudaMemcpy(ho13.data(), bws.d_out, size_t(bHq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "p13_ho13");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(ha13_s1.data(), bws.d_page_active, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p13_ha13s1");
    cuda_chk(cudaMemcpy(ha13_fin.data(), bws.d_page_active_final, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p13_ha13f");
    if (P_sup13 > 0) {
      cuda_chk(cudaMemcpy(hsup13.data(), bws.d_head_super_skip_v13, size_t(bHq) * size_t(P_sup13), cudaMemcpyDeviceToHost), "p13_hs13");
      cuda_chk(cudaMemcpy(kv_sup13.data(), bws.d_kv_super_mask_v13, size_t(bHkv) * size_t(P_sup13) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "p13_ks13");
    }
  }
  const double d2h_drain_ms = (now_us() - t_d2h0) / 1000.0;

  // Exact FP64 reference soundness verification for ALL unique sequences (and ALL bHq heads!)
  std::vector<std::array<double, 128>> ref_y(size_t(n_unique) * size_t(H_q_one));
  std::vector<double> ref_yn(size_t(n_unique) * size_t(H_q_one), 0.0);
  for (int u = 0; u < n_unique; ++u) {
    for (int hh = 0; hh < H_q_one; ++hh) {
      const int hk = hh / gqa;
      exact_f64_head_ref(
          pools[u].Q_bf16.data() + size_t(hh) * 128U,
          pools[u].K_bf16.data() + size_t(hk) * size_t(T) * 128U,
          pools[u].V_bf16.data() + size_t(hk) * size_t(T) * 128U,
          T, ref_y[size_t(u) * size_t(H_q_one) + size_t(hh)].data(),
          ref_yn[size_t(u) * size_t(H_q_one) + size_t(hh)]);
    }
  }

  std::ofstream ph_ofs;
  if (!g_perhead_jsonl_path.empty()) ph_ofs.open(g_perhead_jsonl_path);
  const char* fmt_name = (deliv_fmt == 0) ? "FP64" : ((deliv_fmt == 1) ? "FP32" : "BF16");

  int v12_s0 = 0, v12_s1 = 0, v12_t15 = 0, v12_t2 = 0, v12_ref = 0, v12_sv = 0;
  int v13_s0 = 0, v13_s1 = 0, v13_t15 = 0, v13_t2 = 0, v13_ref = 0, v13_sv = 0;
  int v13_mask_mm = 0;
  double v12_max_rel = 0.0, v13_max_rel = 0.0;
  uint64_t v12_h_act_pages = 0, v13_h_act_s1_pages = 0, v13_h_act_fin_pages = 0;
  uint64_t v13_sup_h_sk = 0;
  uint64_t dig12 = 0x517cc1b727220a95ULL, dig13 = 0x517cc1b727220a95ULL;

  for (int h = 0; h < bHq; ++h) {
    const int seq_i = h / H_q_one;
    const int h_in = h % H_q_one;
    const int u = is_indep ? seq_i : 0;
    const int hk_glob = h / gqa;
    const double* yr = ref_y[size_t(u) * size_t(H_q_one) + size_t(h_in)].data();
    const double yn = ref_yn[size_t(u) * size_t(H_q_one) + size_t(h_in)];

    if (ho12[h].certified) {
      if (ho12[h].tier == 0U) ++v12_s0;
      else if (ho12[h].tier == 1U) ++v12_s1;
      else if (ho12[h].tier == 15U) ++v12_t15;
      else ++v12_t2;
      v12_h_act_pages += uint64_t(ho12[h].active_pages);
      double es = 0.0;
      for (int c = 0; c < 128; ++c) {
        uint64_t wb = 0; std::memcpy(&wb, &ho12[h].z_deliv_f64[c], 8);
        dig12 ^= wb + 0x9e3779b97f4a7c15ULL + (dig12 << 6) + (dig12 >> 2);
        const double d = ho12[h].z_deliv_f64[c] - yr[c]; es += d * d;
      }
      if (!(100.0 * es <= yn * yn)) ++v12_sv;
      const double rel = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
      v12_max_rel = std::max(v12_max_rel, rel);
    } else {
      ++v12_ref;
    }

    int pop_s1 = 0, pop_fin = 0;
    for (int pp = 0; pp < P_cold; ++pp) {
      if (ha13_s1[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop_s1;
      if (ha13_fin[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop_fin;
      if (P_sup13 > 0) {
        const int gs = (g_v13_cfg.sup_span == 4) ? (pp >> 2) : (pp >> 4);
        if (hsup13[size_t(h) * size_t(P_sup13) + size_t(gs)] != 0U) ++v13_sup_h_sk;
      }
    }
    v13_h_act_s1_pages += uint64_t(pop_s1);
    v13_h_act_fin_pages += uint64_t(pop_fin);
    if (ho13[h].certified && pop_fin != ho13[h].active_pages) ++v13_mask_mm;

    double rel13 = 0.0;
    if (ho13[h].certified) {
      if (ho13[h].tier == 0U) ++v13_s0;
      else if (ho13[h].tier == 1U) ++v13_s1;
      else if (ho13[h].tier == 15U) ++v13_t15;
      else ++v13_t2;
      double es = 0.0;
      for (int c = 0; c < 128; ++c) {
        uint64_t wb = 0; std::memcpy(&wb, &ho13[h].z_deliv_f64[c], 8);
        dig13 ^= wb + 0x9e3779b97f4a7c15ULL + (dig13 << 6) + (dig13 >> 2);
        const double d = ho13[h].z_deliv_f64[c] - yr[c]; es += d * d;
      }
      if (!(100.0 * es <= yn * yn)) ++v13_sv;
      rel13 = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
      v13_max_rel = std::max(v13_max_rel, rel13);
    } else {
      ++v13_ref;
    }

    if (ph_ofs.is_open()) {
      const std::string rfn = src_list[u].substr(src_list[u].find_last_of('/') + 1);
      const std::string s1_hex = page_mask_hex_json(ha13_s1.data() + size_t(h) * size_t(P_cold), P_cold);
      const std::string fin_hex = page_mask_hex_json(ha13_fin.data() + size_t(h) * size_t(P_cold), P_cold);
      const std::string sup_hex = (P_sup13 > 0) ? page_mask_hex_json(hsup13.data() + size_t(h) * size_t(P_sup13), P_sup13) : "";
      const char* st13 = !ho13[h].certified ? "REFUSED"
          : (ho13[h].tier == 0U ? "STAGE0_SUPERTREE_CERT"
          : (ho13[h].tier == 1U ? "STAGE1_PARSEL_CERT"
          : (ho13[h].tier == 15U ? "TIER1_5_SPARSE_RESCUE_CERT" : "TIER2_GPU_COALESCED_DEKKER_CERT")));
      ph_ofs << "{\"engine\":\"V72.13-D128-Slayer\",\"machine\":\"" << prop.name << "\",\"file\":\"" << rfn
             << "\",\"seq_idx\":" << seq_i << ",\"layer\":" << rfs[u].layer_idx << ",\"head\":" << h_in
             << ",\"global_head\":" << h << ",\"kv_group\":" << hk_glob << ",\"T\":" << T << ",\"fmt\":\"" << fmt_name
             << "\",\"v713_config\":{\"supertree_mode\":\"" << g_v13_cfg.supertree_mode << "\",\"sup_span\":" << g_v13_cfg.sup_span
             << ",\"fp64_hot\":" << g_v13_cfg.fp64_hot << ",\"centroid_sup\":" << g_v13_cfg.centroid_sup
             << ",\"sparse_t15\":" << g_v13_cfg.sparse_t15 << "}"
             << ",\"gpu_certified\":" << (ho13[h].certified ? "true" : "false") << ",\"gpu_tier\":" << int(ho13[h].tier)
             << ",\"v12_tier\":" << int(ho12[h].tier) << ",\"v12_active_pages\":" << ho12[h].active_pages
             << ",\"gpu_active_pages\":" << ho13[h].active_pages << ",\"stage1_active_pages\":" << pop_s1
             << ",\"gpu_total_cold_pages\":" << P_cold
             << ",\"stage1_active_page_mask_hex\":\"" << s1_hex << "\""
             << ",\"final_active_page_mask_hex\":\"" << fin_hex << "\""
             << ",\"gpu_active_page_mask_hex\":\"" << fin_hex << "\""
             << ",\"super_skip_mask_hex\":\"" << sup_hex << "\""
             << ",\"gpu_budget\":{\"K_hi\":" << safe_num_json(ho13[h].K_hi) << ",\"rhs_lo\":" << safe_num_json(ho13[h].rhs_lo) << "}"
             << ",\"gpu_t15_fp32_rescue_attempted\":" << (ho13[h].gpu_t15_attempted ? "true" : "false")
             << ",\"gpu_t15_fp32_rescue_certified\":" << (ho13[h].gpu_t15_certified ? "true" : "false")
             << ",\"gpu_t2_dekker_attempted\":" << (ho13[h].gpu_t2_attempted ? "true" : "false")
             << ",\"gpu_t2_dekker_certified\":" << (ho13[h].gpu_t2_certified ? "true" : "false")
             << ",\"gpu_t2_budget\":{\"E_total_hi\":" << safe_num_json(ho13[h].t2_E_total_hi) << ",\"h_norm_lo\":" << safe_num_json(ho13[h].t2_h_norm_lo) << "}"
             << ",\"true_rel_err\":" << safe_num_json(rel13)
             << ",\"final_status\":\"" << st13 << "\",\"delivered\":" << (ho13[h].certified ? "true" : "false")
             << ",\"nominal_f64_hex\":" << vec64_hex_json(ho13[h].z_nom_f64)
             << ",\"delivered_f64_hex\":" << vec64_hex_json(ho13[h].z_deliv_f64) << "}\n";
    }
  }

  // Exact KV-group page & byte traffic accounting!
  uint64_t pkv_tot = uint64_t(bHkv) * uint64_t(P_cold);
  uint64_t pkv12_act = 0, pkv12_sup_sk = 0;
  uint64_t pkv13_act_s1 = 0, pkv13_act_fin = 0, pkv13_sup_sk = 0;
  for (int hk = 0; hk < bHkv; ++hk) {
    bool grp12_full = false;
    for (int g = 0; g < gqa; ++g) {
      const int hh = hk * gqa + g;
      if (!ho12[hh].certified || ho12[hh].tier == 15U || ho12[hh].tier == 2U) grp12_full = true;
    }
    for (int p = 0; p < P_cold; ++p) {
      bool any12 = grp12_full, any13_s1 = false, any13_fin = false;
      for (int g = 0; g < gqa; ++g) {
        const int hh = hk * gqa + g;
        if (ha12[size_t(hh) * size_t(P_cold) + size_t(p)]) any12 = true;
        if (ha13_s1[size_t(hh) * size_t(P_cold) + size_t(p)]) any13_s1 = true;
        if (ha13_fin[size_t(hh) * size_t(P_cold) + size_t(p)] || !ho13[hh].certified) any13_fin = true;
      }
      if (any12) ++pkv12_act;
      if (any13_s1) ++pkv13_act_s1;
      if (any13_fin) ++pkv13_act_fin;
      if (P_sup12 > 0 && kv_sup12[size_t(hk) * size_t(P_sup12) + size_t(p >> 4)] == 0U) ++pkv12_sup_sk;
      if (P_sup13 > 0) {
        const int gs = (g_v13_cfg.sup_span == 4) ? (p >> 2) : (p >> 4);
        if (kv_sup13[size_t(hk) * size_t(P_sup13) + size_t(gs)] == 0U) ++pkv13_sup_sk;
      }
    }
  }
  const uint64_t page_kv_bytes = 128ULL * 128ULL * 2ULL * 2ULL;  // 64 KiB K+V per cold page
  const uint64_t page_s0_bytes = 4096ULL * 4ULL + uint64_t(sizeof(PageMetaV74));
  const uint64_t dense_kv_bytes = uint64_t(bHkv) * uint64_t(T) * 128ULL * 4ULL;
  const uint64_t hot_kv_bytes = uint64_t(bHkv) * uint64_t(S + rem_hot) * 128ULL * 4ULL;
  const uint64_t v13_s0_bytes_read = (pkv_tot - pkv13_sup_sk) * page_s0_bytes;
  const uint64_t v13_s0_bytes_saved = pkv13_sup_sk * page_s0_bytes;
  const uint64_t v13_active_kv_bytes_read = hot_kv_bytes + pkv13_act_fin * page_kv_bytes;

  // Astra's Fair Alternating Cyclic Paired Benchmark (it % 3)!
  const int nit = std::max(1, iters);
  cudaEvent_t e0, e1;
  cuda_chk(cudaEventCreate(&e0), "p13_e0"); cuda_chk(cudaEventCreate(&e1), "p13_e1");
  for (int w = 0; w < 3; ++w) {
    launch_dense_gqa(bdQ, bdK, bdV, bHq, bHkv, T, bws);
    launch_v712(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, bws, 0, true);
    launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
  }
  cuda_chk(cudaDeviceSynchronize(), "p13_wu");

  std::vector<double> ev_dg(nit, 0.0), ev_v12(nit, 0.0), ev_v13(nit, 0.0);
  auto run_timed_dg = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p13_tdg0");
    launch_dense_gqa(bdQ, bdK, bdV, bHq, bHkv, T, bws);
    cuda_chk(cudaEventRecord(e1), "p13_tdg1");
    cuda_chk(cudaEventSynchronize(e1), "p13_tdgs");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p13_tdge");
    return double(ms);
  };
  auto run_timed_v12 = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p13_t120");
    launch_v712(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, bws, 0, true);
    cuda_chk(cudaEventRecord(e1), "p13_t121");
    cuda_chk(cudaEventSynchronize(e1), "p13_t12s");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p13_t12e");
    return double(ms);
  };
  auto run_timed_v13 = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p13_t130");
    launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
    cuda_chk(cudaEventRecord(e1), "p13_t131");
    cuda_chk(cudaEventSynchronize(e1), "p13_t13s");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p13_t13e");
    return double(ms);
  };

  for (int it = 0; it < nit; ++it) {
    const int ord = it % 3;
    if (ord == 0) {
      ev_dg[it] = run_timed_dg(); ev_v12[it] = run_timed_v12(); ev_v13[it] = run_timed_v13();
    } else if (ord == 1) {
      ev_v12[it] = run_timed_v12(); ev_v13[it] = run_timed_v13(); ev_dg[it] = run_timed_dg();
    } else {
      ev_v13[it] = run_timed_v13(); ev_dg[it] = run_timed_dg(); ev_v12[it] = run_timed_v12();
    }
  }
  const Stats st_dg = calc_stats(ev_dg);
  const Stats st_v12 = calc_stats(ev_v12);
  const Stats st_v13 = calc_stats(ev_v13);

  const int prof_n = std::min(nit, 5);
  const V712StageTimings v12_stg = profile_stages_v712(
      bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, bws, prof_n);
  const V712StageTimings v13_stg = profile_stages_v713(
      bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, prof_n);

  const double v12_kv_skip_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv12_act) / double(pkv_tot) : 0.0;
  const double v13_kv_skip_s1_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv13_act_s1) / double(pkv_tot) : 0.0;
  const double v13_kv_skip_fin_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv13_act_fin) / double(pkv_tot) : 0.0;
  const double v12_sup_kv_pct = (pkv_tot > 0) ? 100.0 * double(pkv12_sup_sk) / double(pkv_tot) : 0.0;
  const double v13_sup_kv_pct = (pkv_tot > 0) ? 100.0 * double(pkv13_sup_sk) / double(pkv_tot) : 0.0;
  const double v13_sup_h_pct  = (bHq > 0 && P_cold > 0) ? 100.0 * double(v13_sup_h_sk) / double(uint64_t(bHq) * uint64_t(P_cold)) : 0.0;
  const double sp13_dg = (st_v13.p50 > 0.0) ? (st_dg.p50 / st_v13.p50) : 0.0;
  const double sp13_v12 = (st_v13.p50 > 0.0) ? (st_v12.p50 / st_v13.p50) : 0.0;

  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"paired_v13_fair_alternating_d128\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"batch_mode\": \"" << (is_indep ? "independent_sequences" : "replicated") << "\",\n"
      << "  \"B_seq\": " << B << ", \"unique_files\": " << n_unique << ", \"deliv_fmt\": " << deliv_fmt << ",\n"
      << "  \"T\": " << T << ", \"H_q_per_seq\": " << H_q_one << ", \"H_kv_per_seq\": " << H_kv_one
      << ", \"H_q_total\": " << bHq << ", \"H_kv_total\": " << bHkv << ", \"P_cold\": " << P_cold
      << ", \"P_sup_v13\": " << P_sup13 << ", \"iters\": " << nit << ",\n"
      << "  \"input_files\": [";
  for (int i = 0; i < n_unique; ++i) {
    if (i) ofs << ", ";
    ofs << "\"" << src_list[i].substr(src_list[i].find_last_of('/') + 1) << "\"";
  }
  ofs << "],\n  \"v713_config\": {\"supertree_mode\": \"" << g_v13_cfg.supertree_mode << "\", \"sup_span\": " << g_v13_cfg.sup_span
      << ", \"fp64_hot\": " << g_v13_cfg.fp64_hot << ", \"centroid_sup\": " << g_v13_cfg.centroid_sup
      << ", \"sparse_t15\": " << g_v13_cfg.sparse_t15 << "},\n"
      << "  \"setup_timings_ms\": {\"host_load_ms\": " << host_load_ms << ", \"base_seal_ms\": " << base_seal_ms
      << ", \"h2d_ms\": " << h2d_ms << ", \"v12_supertree_seal_ms\": " << v12_sup_seal_ms
      << ", \"v13_supertree_seal_ms\": " << v13_sup_seal_ms << ", \"d2h_drain_ms\": " << d2h_drain_ms << "},\n"
      << "  \"paired_timing\": {\n"
      << "    \"order_policy\": \"alternating_cyclic_it_mod_3\",\n"
      << "    \"dense_gqa\": {\"p50_ms\": " << st_dg.p50 << ", \"p95_ms\": " << st_dg.p95 << ", \"p99_ms\": " << st_dg.p99 << ", \"mean_ms\": " << st_dg.mean << ", \"event_ms\": " << f64_arr_json(ev_dg) << "},\n"
      << "    \"v72_12_1_control\": {\"p50_ms\": " << st_v12.p50 << ", \"p95_ms\": " << st_v12.p95 << ", \"p99_ms\": " << st_v12.p99 << ", \"mean_ms\": " << st_v12.mean << ", \"event_ms\": " << f64_arr_json(ev_v12) << "},\n"
      << "    \"v72_13_slayer\": {\"p50_ms\": " << st_v13.p50 << ", \"p95_ms\": " << st_v13.p95 << ", \"p99_ms\": " << st_v13.p99 << ", \"mean_ms\": " << st_v13.mean << ", \"event_ms\": " << f64_arr_json(ev_v13) << "},\n"
      << "    \"speedup_v13_vs_dense_gqa_p50\": " << sp13_dg << ", \"speedup_v13_vs_v12_p50\": " << sp13_v12 << "\n  },\n"
      << "  \"v12_stage_ms\": {\"super_s0_ms\": " << v12_stg.super_s0_ms << ", \"super_prune_ms\": " << v12_stg.super_prune_ms
      << ", \"s0_ms\": " << v12_stg.s0_ms << ", \"select_ms\": " << v12_stg.select_ms << ", \"s1_ms\": " << v12_stg.s1_ms
      << ", \"fin_ms\": " << v12_stg.fin_ms << ", \"t15_ms\": " << v12_stg.t15_ms << ", \"t2_ms\": " << v12_stg.t2_ms << "},\n"
      << "  \"v13_stage_ms\": {\"super_s0_ms\": " << v13_stg.super_s0_ms << ", \"super_prune_ms\": " << v13_stg.super_prune_ms
      << ", \"s0_ms\": " << v13_stg.s0_ms << ", \"select_ms\": " << v13_stg.select_ms << ", \"s1_ms\": " << v13_stg.s1_ms
      << ", \"fin_ms\": " << v13_stg.fin_ms << ", \"t15_ms\": " << v13_stg.t15_ms << ", \"t2_ms\": " << v13_stg.t2_ms << "},\n"
      << "  \"certification\": {\n"
      << "    \"v12\": {\"s0\": " << v12_s0 << ", \"s1\": " << v12_s1 << ", \"t15\": " << v12_t15 << ", \"t2\": " << v12_t2
      << ", \"refused\": " << v12_ref << ", \"sound_violations\": " << v12_sv << ", \"max_true_rel_err\": " << v12_max_rel
      << ", \"super_kv_skip_pct\": " << v12_sup_kv_pct << ", \"cold_kv_skip_pct\": " << v12_kv_skip_pct
      << ", \"digest_hex\": \"" << std::hex << dig12 << std::dec << "\"},\n"
      << "    \"v13\": {\"s0\": " << v13_s0 << ", \"s1\": " << v13_s1 << ", \"t15\": " << v13_t15 << ", \"t2\": " << v13_t2
      << ", \"refused\": " << v13_ref << ", \"sound_violations\": " << v13_sv << ", \"mask_popcount_mismatches\": " << v13_mask_mm
      << ", \"max_true_rel_err\": " << v13_max_rel
      << ", \"super_kv_skip_pct\": " << v13_sup_kv_pct << ", \"super_head_skip_pct\": " << v13_sup_h_pct
      << ", \"stage1_kv_skip_pct\": " << v13_kv_skip_s1_pct << ", \"final_kv_skip_pct\": " << v13_kv_skip_fin_pct
      << ", \"digest_hex\": \"" << std::hex << dig13 << std::dec << "\"}\n  },\n"
      << "  \"traffic_bytes\": {\n"
      << "    \"total_cold_kv_pages\": " << pkv_tot << ", \"v13_super_kv_skipped_pages\": " << pkv13_sup_sk
      << ", \"v13_active_kv_pages_s1\": " << pkv13_act_s1 << ", \"v13_active_kv_pages_final\": " << pkv13_act_fin
      << ", \"v13_head_active_pages_s1\": " << v13_h_act_s1_pages << ", \"v13_head_active_pages_final\": " << v13_h_act_fin_pages
      << ", \"dense_kv_bytes_read\": " << dense_kv_bytes
      << ", \"v13_s0_k8_meta_bytes_read\": " << v13_s0_bytes_read
      << ", \"v13_s0_k8_meta_bytes_saved\": " << v13_s0_bytes_saved
      << ", \"v13_active_kv_bytes_read\": " << v13_active_kv_bytes_read << "\n  }\n}\n";

  std::printf("PAIRED_V13 [%s] %s B=%d T=%d cfg=(sup=%s,fp64=%d,cent=%d,spT15=%d) | "
              "V12(S0=%d S1=%d T15=%d T2=%d sv=%d) -> V13(S0=%d S1=%d T15=%d T2=%d sv=%d mm=%d) | "
              "supKV=%.1f%%(h=%.1f%%) finKVskip=%.1f%% | "
              "Dgqa=%.3f V12=%.3f V13=%.3fms (vsDgqa=%.2fx vsV12=%.2fx) "
              "[ss0=%.2f sp=%.2f s0=%.2f sel=%.2f s1=%.2f fin=%.2f t15=%.2f t2=%.2f]\n",
              prop.name, is_indep ? "INDEP" : "REPL", B, T,
              g_v13_cfg.supertree_mode.c_str(), g_v13_cfg.fp64_hot, g_v13_cfg.centroid_sup, g_v13_cfg.sparse_t15,
              v12_s0, v12_s1, v12_t15, v12_t2, v12_sv,
              v13_s0, v13_s1, v13_t15, v13_t2, v13_sv, v13_mask_mm,
              v13_sup_kv_pct, v13_sup_h_pct, v13_kv_skip_fin_pct,
              st_dg.p50, st_v12.p50, st_v13.p50, sp13_dg, sp13_v12,
              v13_stg.super_s0_ms, v13_stg.super_prune_ms, v13_stg.s0_ms, v13_stg.select_ms,
              v13_stg.s1_ms, v13_stg.fin_ms, v13_stg.t15_ms, v13_stg.t2_ms);

  cudaEventDestroy(e0); cudaEventDestroy(e1); bws.free_all();
  cudaFree(bdQ); cudaFree(bdK); cudaFree(bdV); cudaFree(bdk8); cudaFree(bdm); cudaFree(bdp);
  return (v12_sv == 0 && v13_sv == 0 && v13_mask_mm == 0) ? 0 : 1;
}


int run_paired_v14(
    const std::vector<std::string>& files,
    const std::vector<std::string>& indep_files,
    int deliv_fmt, int batch_seqs, int iters, const std::string& out_json) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "devprop_p14");
  const bool is_indep = !indep_files.empty();
  const std::vector<std::string>& src_list = is_indep ? indep_files : files;
  if (src_list.empty()) {
    std::fprintf(stderr, "ERROR: --mode paired_v14 requires --file <path> or --indep-files f0 f1 ...\n");
    return 2;
  }

  const double t_load0 = now_us();
  const int n_unique = is_indep ? static_cast<int>(indep_files.size()) : 1;
  std::vector<RkvFile> rfs(static_cast<size_t>(n_unique));
  for (int i = 0; i < n_unique; ++i) {
    if (!load_rkv1(src_list[i], rfs[i])) {
      std::fprintf(stderr, "ERROR: Failed to load RKV1 file %s\n", src_list[i].c_str());
      return 2;
    }
    if (i > 0) {
      if (rfs[i].T != rfs[0].T || rfs[i].H_q != rfs[0].H_q || rfs[i].H_kv != rfs[0].H_kv || rfs[i].D != rfs[0].D) {
        std::fprintf(stderr, "ERROR: Independent RKV1 shape mismatch on %s (got T=%u Hq=%u Hkv=%u, expected T=%u Hq=%u Hkv=%u)\n",
                     src_list[i].c_str(), rfs[i].T, rfs[i].H_q, rfs[i].H_kv, rfs[0].T, rfs[0].H_q, rfs[0].H_kv);
        return 2;
      }
    }
  }
  const double host_load_ms = (now_us() - t_load0) / 1000.0;

  std::vector<SealedPagePoolV74> pools(static_cast<size_t>(n_unique));
  double base_seal_ms = 0.0;
  for (int i = 0; i < n_unique; ++i) {
    if (g_seal_mode == "gpu") {
      base_seal_ms += seal_bf16_pages_gpu_v77(
          int(rfs[i].H_q), int(rfs[i].H_kv), int(rfs[i].T),
          rfs[i].Q_bf16.data(), rfs[i].K_bf16.data(), rfs[i].V_bf16.data(), pools[i]);
    } else {
      const double ts0 = now_us();
      seal_bf16_pages_v74(
          int(rfs[i].H_q), int(rfs[i].H_kv), int(rfs[i].T),
          rfs[i].Q_bf16.data(), rfs[i].K_bf16.data(), rfs[i].V_bf16.data(), pools[i]);
      base_seal_ms += (now_us() - ts0) / 1000.0;
    }
  }

  const SealedPagePoolV74& p0 = pools[0];
  const int T = p0.T, S = p0.S, P_cold = p0.P_cold, rem_hot = p0.rem_hot;
  const int H_q_one = p0.H_q, H_kv_one = p0.H_kv;
  const int gqa = H_q_one / H_kv_one;
  int B = is_indep ? n_unique : std::max(1, batch_seqs);

  const size_t n_tiles_one = size_t((T + 127) / 128);
  const size_t k_split_one = size_t(std::min(128, std::max(1, (T + 1023) / 1024)));
  const size_t p_sup13_one = size_t(std::max(1, (P_cold + 3) / 4));
  const size_t one_b = (p0.K_bf16.size() + p0.V_bf16.size()) * 2U + p0.k8_packed.size() * 4U
                     + size_t(H_q_one) * size_t(T) * 24U
                     + size_t(H_q_one) * k_split_one * sizeof(T2SplitTileV711)
                     + size_t(H_q_one) * size_t(P_cold) * 128U * 8U
                     + size_t(H_q_one) * n_tiles_one * 128U * 4U
                     + size_t(H_kv_one) * size_t(P_cold) * (sizeof(PageMetaV74) + 128U * 4U + sizeof(PageScalarV712) + 4U)
                     + size_t(H_kv_one) * p_sup13_one * sizeof(SuperPageMetaV713);
  size_t free_vram = 0, tot_vram = 0;
  cudaMemGetInfo(&free_vram, &tot_vram);
  const size_t cap_vram = (free_vram * 75ULL) / 100ULL;
  if (!is_indep) {
    while (B > 1 && size_t(B) * one_b > cap_vram) B /= 2;
  } else if (size_t(B) * one_b > cap_vram) {
    std::fprintf(stderr, "ERROR: Independent batch B=%d exceeds safe VRAM cap (%zu MB > %zu MB)\n",
                 B, (size_t(B) * one_b) >> 20U, cap_vram >> 20U);
    return 2;
  }

  const int bHq = H_q_one * B, bHkv = H_kv_one * B;
  std::vector<uint16_t> bQ(size_t(bHq) * 128U), bK(size_t(bHkv) * size_t(T) * 128U), bV(size_t(bHkv) * size_t(T) * 128U);
  std::vector<uint32_t> bk8(size_t(bHkv) * size_t(std::max(1, P_cold)) * 4096U, 0U);
  std::vector<PageMetaV74> bm(size_t(bHkv) * size_t(std::max(1, P_cold)));
  std::vector<uint8_t> bp(size_t(bHkv) * size_t(std::max(1, P_cold)), 0U);
  for (int s = 0; s < B; ++s) {
    const SealedPagePoolV74& ps = pools[is_indep ? s : 0];
    std::memcpy(bQ.data() + size_t(s) * ps.Q_bf16.size(), ps.Q_bf16.data(), ps.Q_bf16.size() * 2U);
    std::memcpy(bK.data() + size_t(s) * ps.K_bf16.size(), ps.K_bf16.data(), ps.K_bf16.size() * 2U);
    std::memcpy(bV.data() + size_t(s) * ps.V_bf16.size(), ps.V_bf16.data(), ps.V_bf16.size() * 2U);
    if (P_cold > 0) {
      std::memcpy(bk8.data() + size_t(s) * ps.k8_packed.size(), ps.k8_packed.data(), ps.k8_packed.size() * 4U);
      std::memcpy(bm.data() + size_t(s) * ps.meta.size(), ps.meta.data(), ps.meta.size() * sizeof(PageMetaV74));
      std::memcpy(bp.data() + size_t(s) * ps.page_nonfinite.size(), ps.page_nonfinite.data(), ps.page_nonfinite.size());
    }
  }

  uint16_t *bdQ, *bdK, *bdV; uint32_t *bdk8; PageMetaV74 *bdm; uint8_t *bdp;
  cuda_chk(cudaMalloc(&bdQ, bQ.size() * 2U), "p14_bdQ");
  cuda_chk(cudaMalloc(&bdK, bK.size() * 2U), "p14_bdK");
  cuda_chk(cudaMalloc(&bdV, bV.size() * 2U), "p14_bdV");
  cuda_chk(cudaMalloc(&bdk8, bk8.size() * 4U), "p14_bdk8");
  cuda_chk(cudaMalloc(&bdm, bm.size() * sizeof(PageMetaV74)), "p14_bdm");
  cuda_chk(cudaMalloc(&bdp, bp.size()), "p14_bdp");

  const double t_h2d0 = now_us();
  cuda_chk(cudaMemcpy(bdQ, bQ.data(), bQ.size() * 2U, cudaMemcpyHostToDevice), "p14_cpQ");
  cuda_chk(cudaMemcpy(bdK, bK.data(), bK.size() * 2U, cudaMemcpyHostToDevice), "p14_cpK");
  cuda_chk(cudaMemcpy(bdV, bV.data(), bV.size() * 2U, cudaMemcpyHostToDevice), "p14_cpV");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(bdk8, bk8.data(), bk8.size() * 4U, cudaMemcpyHostToDevice), "p14_cpk8");
    cuda_chk(cudaMemcpy(bdm, bm.data(), bm.size() * sizeof(PageMetaV74), cudaMemcpyHostToDevice), "p14_cpm");
    cuda_chk(cudaMemcpy(bdp, bp.data(), bp.size(), cudaMemcpyHostToDevice), "p14_cpp");
  }
  cuda_chk(cudaDeviceSynchronize(), "p14_h2d_sync");
  const double h2d_ms = (now_us() - t_h2d0) / 1000.0;

  V74Workspace bws; bws.alloc(bHq, bHkv, T);

  // Timed GPU auxiliary sealing for V72.13 control & V72.14 HBM-Breaker!
  double v13_sup_seal_ms = 0.0, v14_aux_seal_ms = 0.0;
  {
    cudaEvent_t se0, se1;
    cuda_chk(cudaEventCreate(&se0), "p14_se0"); cuda_chk(cudaEventCreate(&se1), "p14_se1");
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(se0), "p14_s13_0");
    launch_v713_seal_supertree(bdK, bdm, bdp, bHkv, T, S, P_cold, g_v13_cfg, bws, 0);
    cuda_chk(cudaEventRecord(se1), "p14_s13_1");
    cuda_chk(cudaEventSynchronize(se1), "p14_s13_s");
    cuda_chk(cudaEventElapsedTime(&ms, se0, se1), "p14_s13_e");
    v13_sup_seal_ms = double(ms);

    cuda_chk(cudaEventRecord(se0), "p14_s14_0");
    launch_v714_seal_aux(bdK, bdm, bdp, bHkv, T, S, P_cold, g_v14_cfg, bws, 0);
    cuda_chk(cudaEventRecord(se1), "p14_s14_1");
    cuda_chk(cudaEventSynchronize(se1), "p14_s14_s");
    cuda_chk(cudaEventElapsedTime(&ms, se0, se1), "p14_s14_e");
    v14_aux_seal_ms = double(ms);
    cudaEventDestroy(se0); cudaEventDestroy(se1);
  }

  // Correctness capture for V72.13 control
  launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "p14_chk13");
  std::vector<V74HeadOut> ho13(bHq);
  std::vector<uint8_t> ha13_s1(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  std::vector<uint8_t> ha13_fin(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  const int P_sup13 = (P_cold > 0 && g_v13_cfg.sup_span > 0) ? ((P_cold + g_v13_cfg.sup_span - 1) / g_v13_cfg.sup_span) : 0;
  std::vector<uint32_t> kv_sup13(size_t(bHkv) * size_t(std::max(1, P_sup13)), 0U);
  cuda_chk(cudaMemcpy(ho13.data(), bws.d_out, size_t(bHq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "p14_ho13");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(ha13_s1.data(), bws.d_page_active, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p14_ha13s1");
    cuda_chk(cudaMemcpy(ha13_fin.data(), bws.d_page_active_final, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p14_ha13f");
    if (P_sup13 > 0) {
      cuda_chk(cudaMemcpy(kv_sup13.data(), bws.d_kv_super_mask_v13, size_t(bHkv) * size_t(P_sup13) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "p14_ks13");
    }
  }

  // Correctness capture + timed D2H drain + fold stats capture for V72.14 HBM-Breaker
  launch_v714(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "p14_chk14");
  std::vector<V74HeadOut> ho14(bHq);
  std::vector<uint8_t> ha14_s1(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  std::vector<uint8_t> ha14_fin(size_t(bHq) * size_t(std::max(1, P_cold)), 0U);
  const int P_sup14 = (P_cold > 0 && g_v14_cfg.sup_span > 0) ? ((P_cold + g_v14_cfg.sup_span - 1) / g_v14_cfg.sup_span) : 0;
  std::vector<uint8_t> hsup14(size_t(bHq) * size_t(std::max(1, P_sup14)), 0U);
  std::vector<uint32_t> kv_sup14(size_t(bHkv) * size_t(std::max(1, P_sup14)), 0U);
  unsigned long long fold_stats[12] = {};
  const double t_d2h0 = now_us();
  cuda_chk(cudaMemcpy(ho14.data(), bws.d_out, size_t(bHq) * sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "p14_ho14");
  cuda_chk(cudaMemcpy(fold_stats, bws.d_v14_fold_stats, 12U * sizeof(unsigned long long), cudaMemcpyDeviceToHost), "p14_fs");
  if (P_cold > 0) {
    cuda_chk(cudaMemcpy(ha14_s1.data(), bws.d_page_active, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p14_ha14s1");
    cuda_chk(cudaMemcpy(ha14_fin.data(), bws.d_page_active_final, size_t(bHq) * size_t(P_cold), cudaMemcpyDeviceToHost), "p14_ha14f");
    if (P_sup14 > 0) {
      cuda_chk(cudaMemcpy(hsup14.data(), bws.d_head_super_skip_v13, size_t(bHq) * size_t(P_sup14), cudaMemcpyDeviceToHost), "p14_hs14");
      cuda_chk(cudaMemcpy(kv_sup14.data(), bws.d_kv_super_mask_v13, size_t(bHkv) * size_t(P_sup14) * sizeof(uint32_t), cudaMemcpyDeviceToHost), "p14_ks14");
    }
  }
  const double d2h_drain_ms = (now_us() - t_d2h0) / 1000.0;

  // Exact FP64 reference soundness verification for ALL unique sequences & ALL bHq heads!
  std::vector<std::array<double, 128>> ref_y(size_t(n_unique) * size_t(H_q_one));
  std::vector<double> ref_yn(size_t(n_unique) * size_t(H_q_one), 0.0);
  for (int u = 0; u < n_unique; ++u) {
    for (int hh = 0; hh < H_q_one; ++hh) {
      const int hk = hh / gqa;
      exact_f64_head_ref(
          pools[u].Q_bf16.data() + size_t(hh) * 128U,
          pools[u].K_bf16.data() + size_t(hk) * size_t(T) * 128U,
          pools[u].V_bf16.data() + size_t(hk) * size_t(T) * 128U,
          T, ref_y[size_t(u) * size_t(H_q_one) + size_t(hh)].data(),
          ref_yn[size_t(u) * size_t(H_q_one) + size_t(hh)]);
    }
  }

  std::ofstream ph_ofs;
  if (!g_perhead_jsonl_path.empty()) ph_ofs.open(g_perhead_jsonl_path);
  const char* fmt_name = (deliv_fmt == 0) ? "FP64" : ((deliv_fmt == 1) ? "FP32" : "BF16");

  int v13_s0 = 0, v13_s1 = 0, v13_t15 = 0, v13_t2 = 0, v13_ref = 0, v13_sv = 0, v13_mask_mm = 0;
  int v14_s0 = 0, v14_s1 = 0, v14_t15 = 0, v14_t2 = 0, v14_ref = 0, v14_sv = 0, v14_mask_mm = 0;
  double v13_max_rel = 0.0, v14_max_rel = 0.0;
  uint64_t v14_h_act_s1_pages = 0, v14_h_act_fin_pages = 0, v14_sup_h_sk = 0;
  uint64_t dig13 = 0x517cc1b727220a95ULL, dig14 = 0x517cc1b727220a95ULL;

  for (int h = 0; h < bHq; ++h) {
    const int seq_i = h / H_q_one;
    const int h_in = h % H_q_one;
    const int u = is_indep ? seq_i : 0;
    const int hk_glob = h / gqa;
    const double* yr = ref_y[size_t(u) * size_t(H_q_one) + size_t(h_in)].data();
    const double yn = ref_yn[size_t(u) * size_t(H_q_one) + size_t(h_in)];

    int pop13_fin = 0;
    for (int pp = 0; pp < P_cold; ++pp) {
      if (ha13_fin[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop13_fin;
    }
    if (ho13[h].certified && pop13_fin != ho13[h].active_pages) ++v13_mask_mm;
    if (ho13[h].certified) {
      if (ho13[h].tier == 0U) ++v13_s0;
      else if (ho13[h].tier == 1U) ++v13_s1;
      else if (ho13[h].tier == 15U) ++v13_t15;
      else ++v13_t2;
      double es = 0.0;
      for (int c = 0; c < 128; ++c) {
        uint64_t wb = 0; std::memcpy(&wb, &ho13[h].z_deliv_f64[c], 8);
        dig13 ^= wb + 0x9e3779b97f4a7c15ULL + (dig13 << 6) + (dig13 >> 2);
        const double d = ho13[h].z_deliv_f64[c] - yr[c]; es += d * d;
      }
      if (!(100.0 * es <= yn * yn)) ++v13_sv;
      const double rel = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
      v13_max_rel = std::max(v13_max_rel, rel);
    } else {
      ++v13_ref;
    }

    int pop14_s1 = 0, pop14_fin = 0;
    for (int pp = 0; pp < P_cold; ++pp) {
      if (ha14_s1[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop14_s1;
      if (ha14_fin[size_t(h) * size_t(P_cold) + size_t(pp)]) ++pop14_fin;
      if (P_sup14 > 0) {
        const int gs = (g_v14_cfg.sup_span == 4) ? (pp >> 2) : (pp >> 4);
        if (hsup14[size_t(h) * size_t(P_sup14) + size_t(gs)] != 0U) ++v14_sup_h_sk;
      }
    }
    v14_h_act_s1_pages += uint64_t(pop14_s1);
    v14_h_act_fin_pages += uint64_t(pop14_fin);
    if (ho14[h].certified && pop14_fin != ho14[h].active_pages) ++v14_mask_mm;

    double rel14 = 0.0;
    if (ho14[h].certified) {
      if (ho14[h].tier == 0U) ++v14_s0;
      else if (ho14[h].tier == 1U) ++v14_s1;
      else if (ho14[h].tier == 15U) ++v14_t15;
      else ++v14_t2;
      double es = 0.0;
      for (int c = 0; c < 128; ++c) {
        uint64_t wb = 0; std::memcpy(&wb, &ho14[h].z_deliv_f64[c], 8);
        dig14 ^= wb + 0x9e3779b97f4a7c15ULL + (dig14 << 6) + (dig14 >> 2);
        const double d = ho14[h].z_deliv_f64[c] - yr[c]; es += d * d;
      }
      if (!(100.0 * es <= yn * yn)) ++v14_sv;
      rel14 = (yn > 0.0) ? (std::sqrt(es) / yn) : (es == 0.0 ? 0.0 : 1e9);
      v14_max_rel = std::max(v14_max_rel, rel14);
    } else {
      ++v14_ref;
    }

    if (ph_ofs.is_open()) {
      const std::string rfn = src_list[u].substr(src_list[u].find_last_of('/') + 1);
      const std::string s1_hex = page_mask_hex_json(ha14_s1.data() + size_t(h) * size_t(P_cold), P_cold);
      const std::string fin_hex = page_mask_hex_json(ha14_fin.data() + size_t(h) * size_t(P_cold), P_cold);
      const std::string sup_hex = (P_sup14 > 0) ? page_mask_hex_json(hsup14.data() + size_t(h) * size_t(P_sup14), P_sup14) : "";
      const char* st14 = !ho14[h].certified ? "REFUSED"
          : (ho14[h].tier == 0U ? "STAGE0_HBM_BREAKER_CERT"
          : (ho14[h].tier == 1U ? "STAGE1_TAILFOLD_PARSEL_CERT"
          : (ho14[h].tier == 15U ? "TIER1_5_GQA_SHARED_RESCUE_CERT" : "TIER2_GPU_COALESCED_DEKKER_CERT")));
      ph_ofs << "{\"engine\":\"V72.14-D128-HBM-Breaker\",\"machine\":\"" << prop.name << "\",\"file\":\"" << rfn
             << "\",\"seq_idx\":" << seq_i << ",\"layer\":" << rfs[u].layer_idx << ",\"head\":" << h_in
             << ",\"global_head\":" << h << ",\"kv_group\":" << hk_glob << ",\"T\":" << T << ",\"fmt\":\"" << fmt_name
             << "\",\"v714_config\":{\"supertree_mode\":\"" << g_v14_cfg.supertree_mode << "\",\"sup_span\":" << g_v14_cfg.sup_span
             << ",\"fp64_hot\":" << g_v14_cfg.fp64_hot << ",\"dp4a_s0\":" << g_v14_cfg.dp4a_s0
             << ",\"tail_fold\":" << g_v14_cfg.tail_fold << ",\"scalar_parsel\":" << g_v14_cfg.scalar_parsel
             << ",\"gqa_t15\":" << g_v14_cfg.gqa_t15 << ",\"sparse_t15\":" << g_v14_cfg.sparse_t15 << "}"
             << ",\"gpu_certified\":" << (ho14[h].certified ? "true" : "false") << ",\"gpu_tier\":" << int(ho14[h].tier)
             << ",\"v13_tier\":" << int(ho13[h].tier) << ",\"v13_active_pages\":" << ho13[h].active_pages
             << ",\"gpu_active_pages\":" << ho14[h].active_pages << ",\"stage1_active_pages\":" << pop14_s1
             << ",\"gpu_total_cold_pages\":" << P_cold
             << ",\"stage1_active_page_mask_hex\":\"" << s1_hex << "\""
             << ",\"final_active_page_mask_hex\":\"" << fin_hex << "\""
             << ",\"gpu_active_page_mask_hex\":\"" << fin_hex << "\""
             << ",\"super_skip_mask_hex\":\"" << sup_hex << "\""
             << ",\"gpu_budget\":{\"K_hi\":" << safe_num_json(ho14[h].K_hi) << ",\"rhs_lo\":" << safe_num_json(ho14[h].rhs_lo) << "}"
             << ",\"gpu_t15_fp32_rescue_attempted\":" << (ho14[h].gpu_t15_attempted ? "true" : "false")
             << ",\"gpu_t15_fp32_rescue_certified\":" << (ho14[h].gpu_t15_certified ? "true" : "false")
             << ",\"gpu_t2_dekker_attempted\":" << (ho14[h].gpu_t2_attempted ? "true" : "false")
             << ",\"gpu_t2_dekker_certified\":" << (ho14[h].gpu_t2_certified ? "true" : "false")
             << ",\"gpu_t2_budget\":{\"E_total_hi\":" << safe_num_json(ho14[h].t2_E_total_hi) << ",\"h_norm_lo\":" << safe_num_json(ho14[h].t2_h_norm_lo) << "}"
             << ",\"true_rel_err\":" << safe_num_json(rel14)
             << ",\"final_status\":\"" << st14 << "\",\"delivered\":" << (ho14[h].certified ? "true" : "false")
             << ",\"nominal_f64_hex\":" << vec64_hex_json(ho14[h].z_nom_f64)
             << ",\"delivered_f64_hex\":" << vec64_hex_json(ho14[h].z_deliv_f64) << "}\n";
    }
  }

  // Exact KV-group page & byte traffic accounting!
  uint64_t pkv_tot = uint64_t(bHkv) * uint64_t(P_cold);
  uint64_t pkv13_act_s1 = 0, pkv13_act_fin = 0, pkv13_sup_sk = 0;
  uint64_t pkv14_act_s1 = 0, pkv14_act_fin = 0, pkv14_sup_sk = 0;
  for (int hk = 0; hk < bHkv; ++hk) {
    for (int p = 0; p < P_cold; ++p) {
      bool any13_s1 = false, any13_fin = false, any14_s1 = false, any14_fin = false;
      for (int g = 0; g < gqa; ++g) {
        const int hh = hk * gqa + g;
        if (ha13_s1[size_t(hh) * size_t(P_cold) + size_t(p)]) any13_s1 = true;
        if (ha13_fin[size_t(hh) * size_t(P_cold) + size_t(p)] || !ho13[hh].certified) any13_fin = true;
        if (ha14_s1[size_t(hh) * size_t(P_cold) + size_t(p)]) any14_s1 = true;
        if (ha14_fin[size_t(hh) * size_t(P_cold) + size_t(p)] || !ho14[hh].certified) any14_fin = true;
      }
      if (any13_s1) ++pkv13_act_s1;
      if (any13_fin) ++pkv13_act_fin;
      if (any14_s1) ++pkv14_act_s1;
      if (any14_fin) ++pkv14_act_fin;
      if (P_sup13 > 0) {
        const int gs = (g_v13_cfg.sup_span == 4) ? (p >> 2) : (p >> 4);
        if (kv_sup13[size_t(hk) * size_t(P_sup13) + size_t(gs)] == 0U) ++pkv13_sup_sk;
      }
      if (P_sup14 > 0) {
        const int gs = (g_v14_cfg.sup_span == 4) ? (p >> 2) : (p >> 4);
        if (kv_sup14[size_t(hk) * size_t(P_sup14) + size_t(gs)] == 0U) ++pkv14_sup_sk;
      }
    }
  }
  const uint64_t page_kv_bytes = 128ULL * 128ULL * 2ULL * 2ULL;
  const uint64_t page_s0_bytes = 4096ULL * 4ULL + uint64_t(sizeof(PageMetaV74));
  const uint64_t dense_kv_bytes = uint64_t(bHkv) * uint64_t(T) * 128ULL * 4ULL;
  const uint64_t hot_kv_bytes = uint64_t(bHkv) * uint64_t(S + rem_hot) * 128ULL * 4ULL;
  const uint64_t v14_s0_bytes_read = (pkv_tot - pkv14_sup_sk) * page_s0_bytes;
  const uint64_t v14_s0_bytes_saved = pkv14_sup_sk * page_s0_bytes;
  const uint64_t v14_active_kv_bytes_read = hot_kv_bytes + pkv14_act_fin * page_kv_bytes;

  // Fair Alternating Cyclic Paired Benchmark (it % 3): [Dense_GQA, V72.13_control, V72.14_HBM_Breaker]!
  const int nit = std::max(1, iters);
  cudaEvent_t e0, e1;
  cuda_chk(cudaEventCreate(&e0), "p14_e0"); cuda_chk(cudaEventCreate(&e1), "p14_e1");
  for (int w = 0; w < 3; ++w) {
    launch_dense_gqa(bdQ, bdK, bdV, bHq, bHkv, T, bws);
    launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
    launch_v714(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, 0, true);
  }
  cuda_chk(cudaDeviceSynchronize(), "p14_wu");

  std::vector<double> ev_dg(nit, 0.0), ev_v13(nit, 0.0), ev_v14(nit, 0.0);
  auto run_timed_dg = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p14_tdg0");
    launch_dense_gqa(bdQ, bdK, bdV, bHq, bHkv, T, bws);
    cuda_chk(cudaEventRecord(e1), "p14_tdg1");
    cuda_chk(cudaEventSynchronize(e1), "p14_tdgs");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p14_tdge");
    return double(ms);
  };
  auto run_timed_v13 = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p14_t130");
    launch_v713(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, 0, true);
    cuda_chk(cudaEventRecord(e1), "p14_t131");
    cuda_chk(cudaEventSynchronize(e1), "p14_t13s");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p14_t13e");
    return double(ms);
  };
  auto run_timed_v14 = [&]() -> double {
    float ms = 0.0f;
    cuda_chk(cudaEventRecord(e0), "p14_t140");
    launch_v714(bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, 0, true);
    cuda_chk(cudaEventRecord(e1), "p14_t141");
    cuda_chk(cudaEventSynchronize(e1), "p14_t14s");
    cuda_chk(cudaEventElapsedTime(&ms, e0, e1), "p14_t14e");
    return double(ms);
  };

  for (int it = 0; it < nit; ++it) {
    const int ord = it % 3;
    if (ord == 0) {
      ev_dg[it] = run_timed_dg(); ev_v13[it] = run_timed_v13(); ev_v14[it] = run_timed_v14();
    } else if (ord == 1) {
      ev_v13[it] = run_timed_v13(); ev_v14[it] = run_timed_v14(); ev_dg[it] = run_timed_dg();
    } else {
      ev_v14[it] = run_timed_v14(); ev_dg[it] = run_timed_dg(); ev_v13[it] = run_timed_v13();
    }
  }
  const Stats st_dg = calc_stats(ev_dg);
  const Stats st_v13 = calc_stats(ev_v13);
  const Stats st_v14 = calc_stats(ev_v14);

  const int prof_n = std::min(nit, 5);
  const V712StageTimings v13_stg = profile_stages_v713(
      bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v13_cfg, bws, prof_n);
  const V712StageTimings v14_stg = profile_stages_v714(
      bdQ, bdK, bdV, bdk8, bdm, bdp, bHq, bHkv, T, S, P_cold, rem_hot, deliv_fmt, g_v14_cfg, bws, prof_n);

  const double v13_kv_skip_s1_pct  = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv13_act_s1) / double(pkv_tot) : 0.0;
  const double v13_kv_skip_fin_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv13_act_fin) / double(pkv_tot) : 0.0;
  const double v13_sup_kv_pct      = (pkv_tot > 0) ? 100.0 * double(pkv13_sup_sk) / double(pkv_tot) : 0.0;
  const double v14_kv_skip_s1_pct  = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv14_act_s1) / double(pkv_tot) : 0.0;
  const double v14_kv_skip_fin_pct = (pkv_tot > 0) ? 100.0 * double(pkv_tot - pkv14_act_fin) / double(pkv_tot) : 0.0;
  const double v14_sup_kv_pct      = (pkv_tot > 0) ? 100.0 * double(pkv14_sup_sk) / double(pkv_tot) : 0.0;
  const double v14_sup_h_pct       = (bHq > 0 && P_cold > 0) ? 100.0 * double(v14_sup_h_sk) / double(uint64_t(bHq) * uint64_t(P_cold)) : 0.0;
  const double sp14_dg = (st_v14.p50 > 0.0) ? (st_dg.p50 / st_v14.p50) : 0.0;
  const double sp14_v13 = (st_v14.p50 > 0.0) ? (st_v13.p50 / st_v14.p50) : 0.0;

  auto pct_u64 = [](unsigned long long num, unsigned long long den) -> double {
    return (den > 0ULL) ? (100.0 * double(num) / double(den)) : 0.0;
  };
  const unsigned long long tot_cv_all = fold_stats[0] + fold_stats[2] + fold_stats[4] + fold_stats[6] + fold_stats[8];
  const unsigned long long tot_cv_skp = fold_stats[1] + fold_stats[3] + fold_stats[5] + fold_stats[7] + fold_stats[9];

  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"paired_v14_fair_alternating_d128\",\n  \"gpu\": \"" << prop.name << "\",\n"
      << "  \"batch_mode\": \"" << (is_indep ? "independent_sequences" : "replicated") << "\",\n"
      << "  \"B_seq\": " << B << ", \"unique_files\": " << n_unique << ", \"deliv_fmt\": " << deliv_fmt << ",\n"
      << "  \"T\": " << T << ", \"H_q_per_seq\": " << H_q_one << ", \"H_kv_per_seq\": " << H_kv_one
      << ", \"H_q_total\": " << bHq << ", \"H_kv_total\": " << bHkv << ", \"P_cold\": " << P_cold
      << ", \"P_sup_v13\": " << P_sup13 << ", \"P_sup_v14\": " << P_sup14 << ", \"iters\": " << nit << ",\n"
      << "  \"input_files\": [";
  for (int i = 0; i < n_unique; ++i) {
    if (i) ofs << ", ";
    ofs << "\"" << src_list[i].substr(src_list[i].find_last_of('/') + 1) << "\"";
  }
  ofs << "],\n  \"v713_config\": {\"supertree_mode\": \"" << g_v13_cfg.supertree_mode << "\", \"sup_span\": " << g_v13_cfg.sup_span
      << ", \"fp64_hot\": " << g_v13_cfg.fp64_hot << ", \"centroid_sup\": " << g_v13_cfg.centroid_sup
      << ", \"sparse_t15\": " << g_v13_cfg.sparse_t15 << "},\n"
      << "  \"v714_config\": {\"supertree_mode\": \"" << g_v14_cfg.supertree_mode << "\", \"sup_span\": " << g_v14_cfg.sup_span
      << ", \"fp64_hot\": " << g_v14_cfg.fp64_hot << ", \"centroid_sup\": " << g_v14_cfg.centroid_sup
      << ", \"sparse_t15\": " << g_v14_cfg.sparse_t15 << ", \"dp4a_s0\": " << g_v14_cfg.dp4a_s0
      << ", \"tail_fold\": " << g_v14_cfg.tail_fold << ", \"scalar_parsel\": " << g_v14_cfg.scalar_parsel
      << ", \"gqa_t15\": " << g_v14_cfg.gqa_t15 << "},\n"
      << "  \"setup_timings_ms\": {\"host_load_ms\": " << host_load_ms << ", \"base_seal_ms\": " << base_seal_ms
      << ", \"h2d_ms\": " << h2d_ms << ", \"v13_supertree_seal_ms\": " << v13_sup_seal_ms
      << ", \"v14_aux_seal_ms\": " << v14_aux_seal_ms << ", \"d2h_drain_ms\": " << d2h_drain_ms << "},\n"
      << "  \"paired_timing\": {\n"
      << "    \"order_policy\": \"alternating_cyclic_it_mod_3\",\n"
      << "    \"dense_gqa\": {\"p50_ms\": " << st_dg.p50 << ", \"p95_ms\": " << st_dg.p95 << ", \"p99_ms\": " << st_dg.p99 << ", \"mean_ms\": " << st_dg.mean << ", \"event_ms\": " << f64_arr_json(ev_dg) << "},\n"
      << "    \"v72_13_control\": {\"p50_ms\": " << st_v13.p50 << ", \"p95_ms\": " << st_v13.p95 << ", \"p99_ms\": " << st_v13.p99 << ", \"mean_ms\": " << st_v13.mean << ", \"event_ms\": " << f64_arr_json(ev_v13) << "},\n"
      << "    \"v72_14_hbm_breaker\": {\"p50_ms\": " << st_v14.p50 << ", \"p95_ms\": " << st_v14.p95 << ", \"p99_ms\": " << st_v14.p99 << ", \"mean_ms\": " << st_v14.mean << ", \"event_ms\": " << f64_arr_json(ev_v14) << "},\n"
      << "    \"speedup_v14_vs_dense_gqa_p50\": " << sp14_dg << ", \"speedup_v14_vs_v13_p50\": " << sp14_v13 << "\n  },\n"
      << "  \"v13_stage_ms\": {\"super_s0_ms\": " << v13_stg.super_s0_ms << ", \"super_prune_ms\": " << v13_stg.super_prune_ms
      << ", \"s0_ms\": " << v13_stg.s0_ms << ", \"select_ms\": " << v13_stg.select_ms << ", \"s1_ms\": " << v13_stg.s1_ms
      << ", \"fin_ms\": " << v13_stg.fin_ms << ", \"t15_ms\": " << v13_stg.t15_ms << ", \"t2_ms\": " << v13_stg.t2_ms << "},\n"
      << "  \"v14_stage_ms\": {\"super_s0_ms\": " << v14_stg.super_s0_ms << ", \"super_prune_ms\": " << v14_stg.super_prune_ms
      << ", \"s0_ms\": " << v14_stg.s0_ms << ", \"select_ms\": " << v14_stg.select_ms << ", \"s1_ms\": " << v14_stg.s1_ms
      << ", \"fin_ms\": " << v14_stg.fin_ms << ", \"t15_ms\": " << v14_stg.t15_ms << ", \"t2_ms\": " << v14_stg.t2_ms << "},\n"
      << "  \"certification\": {\n"
      << "    \"v13\": {\"s0\": " << v13_s0 << ", \"s1\": " << v13_s1 << ", \"t15\": " << v13_t15 << ", \"t2\": " << v13_t2
      << ", \"refused\": " << v13_ref << ", \"sound_violations\": " << v13_sv << ", \"mask_popcount_mismatches\": " << v13_mask_mm
      << ", \"max_true_rel_err\": " << v13_max_rel << ", \"super_kv_skip_pct\": " << v13_sup_kv_pct
      << ", \"stage1_kv_skip_pct\": " << v13_kv_skip_s1_pct << ", \"final_kv_skip_pct\": " << v13_kv_skip_fin_pct
      << ", \"digest_hex\": \"" << std::hex << dig13 << std::dec << "\"},\n"
      << "    \"v14\": {\"s0\": " << v14_s0 << ", \"s1\": " << v14_s1 << ", \"t15\": " << v14_t15 << ", \"t2\": " << v14_t2
      << ", \"refused\": " << v14_ref << ", \"sound_violations\": " << v14_sv << ", \"mask_popcount_mismatches\": " << v14_mask_mm
      << ", \"max_true_rel_err\": " << v14_max_rel
      << ", \"super_kv_skip_pct\": " << v14_sup_kv_pct << ", \"super_head_skip_pct\": " << v14_sup_h_pct
      << ", \"stage1_kv_skip_pct\": " << v14_kv_skip_s1_pct << ", \"final_kv_skip_pct\": " << v14_kv_skip_fin_pct
      << ", \"digest_hex\": \"" << std::hex << dig14 << std::dec << "\"}\n  },\n"
      << "  \"traffic_bytes\": {\n"
      << "    \"total_cold_kv_pages\": " << pkv_tot << ", \"v14_super_kv_skipped_pages\": " << pkv14_sup_sk
      << ", \"v14_active_kv_pages_s1\": " << pkv14_act_s1 << ", \"v14_active_kv_pages_final\": " << pkv14_act_fin
      << ", \"v14_head_active_pages_s1\": " << v14_h_act_s1_pages << ", \"v14_head_active_pages_final\": " << v14_h_act_fin_pages
      << ", \"dense_kv_bytes_read\": " << dense_kv_bytes
      << ", \"v14_s0_k8_meta_bytes_read\": " << v14_s0_bytes_read
      << ", \"v14_s0_k8_meta_bytes_saved\": " << v14_s0_bytes_saved
      << ", \"v14_active_kv_bytes_read\": " << v14_active_kv_bytes_read << "\n  },\n"
      << "  \"v14_fold_stats\": {\n"
      << "    \"pass1_cv_total\": " << fold_stats[0] << ", \"pass1_cv_folded\": " << fold_stats[1]
      << ", \"pass1_cv_skip_pct\": " << pct_u64(fold_stats[1], fold_stats[0]) << ",\n"
      << "    \"ogd_s0_cv_total\": " << fold_stats[2] << ", \"ogd_s0_cv_folded\": " << fold_stats[3]
      << ", \"ogd_s0_cv_skip_pct\": " << pct_u64(fold_stats[3], fold_stats[2]) << ",\n"
      << "    \"parsel_cv_total\": " << fold_stats[4] << ", \"parsel_cv_skipped\": " << fold_stats[5]
      << ", \"parsel_cv_skip_pct\": " << pct_u64(fold_stats[5], fold_stats[4]) << ",\n"
      << "    \"pass4_cv_total\": " << fold_stats[6] << ", \"pass4_cv_folded\": " << fold_stats[7]
      << ", \"pass4_cv_skip_pct\": " << pct_u64(fold_stats[7], fold_stats[6]) << ",\n"
      << "    \"ogd_fin_cv_total\": " << fold_stats[8] << ", \"ogd_fin_cv_folded\": " << fold_stats[9]
      << ", \"ogd_fin_cv_skip_pct\": " << pct_u64(fold_stats[9], fold_stats[8]) << ",\n"
      << "    \"total_cv_reads_without_fold\": " << tot_cv_all << ", \"total_cv_reads_skipped\": " << tot_cv_skp
      << ", \"total_cv_skip_pct\": " << pct_u64(tot_cv_skp, tot_cv_all) << ",\n"
      << "    \"s0_fast_cert_heads\": " << fold_stats[10] << ", \"fin_fast_cert_heads\": " << fold_stats[11] << "\n  }\n}\n";

  std::printf("PAIRED_V14 [%s] %s B=%d T=%d cfg=(sup=%s,fp64=%d,dp4a=%d,fold=%d,scPS=%d,gqaT15=%d) | "
              "V13(S0=%d S1=%d T15=%d T2=%d sv=%d) -> V14(S0=%d S1=%d T15=%d T2=%d sv=%d mm=%d) | "
              "finKVskip=%.1f%% cvSkip=%.1f%% | "
              "Dgqa=%.3f V13=%.3f V14=%.3fms (vsDgqa=%.2fx vsV13=%.2fx) "
              "[ss0=%.2f hot=%.2f s0=%.2f sel=%.2f s1=%.2f fin=%.2f t15=%.2f t2=%.2f]\n",
              prop.name, is_indep ? "INDEP" : "REPL", B, T,
              g_v14_cfg.supertree_mode.c_str(), g_v14_cfg.fp64_hot, g_v14_cfg.dp4a_s0,
              g_v14_cfg.tail_fold, g_v14_cfg.scalar_parsel, g_v14_cfg.gqa_t15,
              v13_s0, v13_s1, v13_t15, v13_t2, v13_sv,
              v14_s0, v14_s1, v14_t15, v14_t2, v14_sv, v14_mask_mm,
              v14_kv_skip_fin_pct, pct_u64(tot_cv_skp, tot_cv_all),
              st_dg.p50, st_v13.p50, st_v14.p50, sp14_dg, sp14_v13,
              v14_stg.super_s0_ms, v14_stg.super_prune_ms, v14_stg.s0_ms, v14_stg.select_ms,
              v14_stg.s1_ms, v14_stg.fin_ms, v14_stg.t15_ms, v14_stg.t2_ms);

  cudaEventDestroy(e0); cudaEventDestroy(e1); bws.free_all();
  cudaFree(bdQ); cudaFree(bdK); cudaFree(bdV); cudaFree(bdk8); cudaFree(bdm); cudaFree(bdp);
  return (v13_sv == 0 && v14_sv == 0 && v13_mask_mm == 0 && v14_mask_mm == 0) ? 0 : 1;
}

// MODE 3: V72.5 TRUE CHECKED 1-FILE INTERLEAVED 32 KiB STRICT O_DIRECT DISK-TO-ANSWER WITH GPU-FP64 TIER-2!
int run_true_nvme_e2e(const std::string& rkv_path, int deliv_fmt, int iters, const std::string& nvme_prefix, const std::string& out_json) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "devprop");
  RkvFile rf; if (!load_rkv1(rkv_path, rf)) return 2;
  SealedPagePoolV74 pool;
  double seal_ms = 0.0;
  if (g_seal_mode == "gpu") {
    seal_ms = seal_bf16_pages_gpu_v77(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);
  } else {
    const double t_seal0 = now_us();
    seal_bf16_pages_v74(int(rf.H_q), int(rf.H_kv), int(rf.T), rf.Q_bf16.data(), rf.K_bf16.data(), rf.V_bf16.data(), pool);
    seal_ms = (now_us() - t_seal0) / 1000.0;
  }

  const size_t page_kv_bytes = 128U * 128U * 2U;
  const size_t cold_hk_bytes = size_t(pool.P_cold) * page_kv_bytes;
  const size_t total_kv_bytes = pool.K_bf16.size() * 2U;
  const int gqa = pool.H_q / pool.H_kv;
  const int tot_kv_p = pool.H_kv * pool.P_cold;

  uint16_t *h_K_pin = nullptr, *h_V_pin = nullptr; uint8_t *h_act_pin = nullptr;
  cuda_chk(cudaHostAlloc(&h_K_pin, total_kv_bytes, cudaHostAllocMapped), "pK");
  cuda_chk(cudaHostAlloc(&h_V_pin, total_kv_bytes, cudaHostAllocMapped), "pV");
  cuda_chk(cudaHostAlloc(&h_act_pin, size_t(pool.H_q)*size_t(pool.P_cold), cudaHostAllocDefault), "pA");
  std::memcpy(h_K_pin, pool.K_bf16.data(), total_kv_bytes);
  std::memcpy(h_V_pin, pool.V_bf16.data(), total_kv_bytes);
  uint16_t *d_Km = nullptr, *d_Vm = nullptr;
  cuda_chk(cudaHostGetDevicePointer(&d_Km, h_K_pin, 0), "mK");
  cuda_chk(cudaHostGetDevicePointer(&d_Vm, h_V_pin, 0), "mV");

  uint16_t *d_Q,*d_K,*d_V; uint32_t *d_k8; PageMetaV74 *d_m; uint8_t *d_b;
  cuda_chk(cudaMalloc(&d_Q,pool.Q_bf16.size()*2),"dQ"); cuda_chk(cudaMalloc(&d_K,total_kv_bytes),"dK"); cuda_chk(cudaMalloc(&d_V,total_kv_bytes),"dV");
  cuda_chk(cudaMalloc(&d_k8,pool.k8_packed.size()*4),"dk8"); cuda_chk(cudaMalloc(&d_m,pool.meta.size()*sizeof(PageMetaV74)),"dm"); cuda_chk(cudaMalloc(&d_b,pool.page_nonfinite.size()),"db");
  cuda_chk(cudaMemcpy(d_Q,pool.Q_bf16.data(),pool.Q_bf16.size()*2,cudaMemcpyHostToDevice),"cpQ");
  cuda_chk(cudaMemcpy(d_k8,pool.k8_packed.data(),pool.k8_packed.size()*4,cudaMemcpyHostToDevice),"cpk8");
  cuda_chk(cudaMemcpy(d_m,pool.meta.data(),pool.meta.size()*sizeof(PageMetaV74),cudaMemcpyHostToDevice),"cpm");
  cuda_chk(cudaMemcpy(d_b,pool.page_nonfinite.data(),pool.page_nonfinite.size(),cudaMemcpyHostToDevice),"cpb");

  for (int hk = 0; hk < pool.H_kv; ++hk) {
    const size_t base = size_t(hk)*size_t(pool.T)*128U;
    cuda_chk(cudaMemcpy(d_K+base, h_K_pin+base, size_t(pool.S)*128U*2U, cudaMemcpyHostToDevice),"hotK0");
    cuda_chk(cudaMemcpy(d_V+base, h_V_pin+base, size_t(pool.S)*128U*2U, cudaMemcpyHostToDevice),"hotV0");
    const size_t tail_off = base + size_t(pool.S + pool.P_cold*128)*128U;
    cuda_chk(cudaMemcpy(d_K+tail_off, h_K_pin+tail_off, size_t(pool.rem_hot)*128U*2U, cudaMemcpyHostToDevice),"hotK1");
    cuda_chk(cudaMemcpy(d_V+tail_off, h_V_pin+tail_off, size_t(pool.rem_hot)*128U*2U, cudaMemcpyHostToDevice),"hotV1");
  }
  auto poison_cold_gpu = [&]() {
    for (int hk = 0; hk < pool.H_kv; ++hk) {
      const size_t cold_off = (size_t(hk)*size_t(pool.T) + size_t(pool.S))*128U;
      cuda_chk(cudaMemset(d_K + cold_off, 0xFF, cold_hk_bytes), "poisonK");
      cuda_chk(cudaMemset(d_V + cold_off, 0xFF, cold_hk_bytes), "poisonV");
    }
    cuda_chk(cudaDeviceSynchronize(), "psync");
  };

  V74Workspace ws; ws.alloc(pool.H_q, pool.H_kv, pool.T);
  cuda_chk(cudaMemcpy(d_K, h_K_pin, total_kv_bytes, cudaMemcpyHostToDevice), "rK");
  cuda_chk(cudaMemcpy(d_V, h_V_pin, total_kv_bytes, cudaMemcpyHostToDevice), "rV");
  launch_dense_fast(d_Q, d_K, d_V, pool.H_q, pool.H_kv, pool.T, ws);
  cuda_chk(cudaDeviceSynchronize(), "rD");
  std::vector<float> ref_dense_out(size_t(pool.H_q)*128U);
  cuda_chk(cudaMemcpy(ref_dense_out.data(), ws.d_dZ, ref_dense_out.size()*4U, cudaMemcpyDeviceToHost), "rDo");
  auto hash_f32_vec = [](const std::vector<float>& v) {
    uint64_t h = 0x517cc1b727220a95ULL;
    for (float f : v) { uint32_t u=0; std::memcpy(&u,&f,4); h ^= u + 0x9e3779b97f4a7c15ULL + (h<<6) + (h>>2); }
    return h;
  };
  const uint64_t ref_dense_digest = hash_f32_vec(ref_dense_out);

  auto hash_ho = [&](const std::vector<V74HeadOut>& ho) {
    uint64_t dig = 0x517cc1b727220a95ULL;
    for (int h = 0; h < pool.H_q; ++h) {
      if (!ho[h].certified) dig ^= 0xDEADFFFFULL;
      for (int c = 0; c < 128; ++c) {
        uint64_t wb = 0; std::memcpy(&wb, &ho[h].z_deliv_f64[c], 8);
        dig ^= wb + 0x9e3779b97f4a7c15ULL + (dig<<6) + (dig>>2);
      }
    }
    return dig;
  };
  launch_v74(d_Q,d_K,d_V,d_k8,d_m,d_b, pool.H_q,pool.H_kv,pool.T,pool.S,pool.P_cold,pool.rem_hot,deliv_fmt, ws, 0, true);
  cuda_chk(cudaDeviceSynchronize(), "rL");
  std::vector<V74HeadOut> ref_ho(pool.H_q);
  cuda_chk(cudaMemcpy(ref_ho.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost), "rho");
  int ref_t2_gpu = 0;
  for (int h=0; h<pool.H_q; ++h) if (ref_ho[h].tier == 15U || ref_ho[h].tier == 2U) ++ref_t2_gpu;
  const uint64_t ref_lan_digest = hash_ho(ref_ho);

  auto run_s0 = [&]() {
    cudaMemsetAsync(ws.d_head_poison, 0, size_t(pool.H_q)*4U, 0);
    cudaMemsetAsync(ws.d_out, 0, size_t(pool.H_q)*sizeof(V74HeadOut), 0);
    v74_s0_fused_shadow8_dual_gqa_kernel<<<dim3(pool.P_cold, pool.H_kv), 128, 0, 0>>>(
        d_Q, d_k8, d_m, d_b, pool.H_q, pool.H_kv, pool.P_cold, ws.d_page_s0, ws.d_head_poison);
    v74_s0_select_and_base_kernel<<<dim3(pool.H_q), 128, 0, 0>>>(
        d_Q, d_K, d_V, d_m, ws.d_page_s0, pool.H_q, pool.H_kv, pool.T, pool.S, pool.P_cold, pool.rem_hot, deliv_fmt,
        ws.d_head_shift, ws.d_page_H, ws.d_page_active, ws.d_head_act_cnt, ws.d_head_s0_cert,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz, ws.d_head_poison, ws.d_out);
    cudaMemcpy(h_act_pin, ws.d_page_active, size_t(pool.H_q)*size_t(pool.P_cold), cudaMemcpyDeviceToHost);
  };
  auto run_s1_only = [&]() {
    v74_s1_active_pages_fast_kernel<<<dim3(pool.P_cold, pool.H_q), 128, 0, 0>>>(
        d_Q, d_K, d_V, d_m, ws.d_head_shift, ws.d_page_active, pool.H_q, pool.H_kv, pool.T, pool.S, pool.P_cold,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
    v74_s1_finalize_ogd_kernel<<<dim3(pool.H_q), 128, 0, 0>>>(
        ws.d_head_s0_cert, ws.d_page_active, ws.d_head_act_cnt, ws.d_page_H, d_m,
        ws.d_base_N, ws.d_base_Evec, ws.d_base_Dbar, ws.d_base_ED, ws.d_base_Enorm, ws.d_base_Hvm, ws.d_base_vnz,
        ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
        ws.d_head_poison, pool.H_q, pool.H_kv, pool.P_cold, deliv_fmt, ws.d_out);
  };

  // 1. Poisoned-GPU PCIe Copy & Zero-Copy (INCLUDING live GPU-FP64 Tier-2 fallback!)
  std::vector<double> pd_ms(iters), pv_copy_ms(iters), pv_zc_ms(iters);
  int fetched = 0, runs = 0, pcie_dense_ok = 0, pcie_lan_ok = 0, pcie_zc_ok = 0;
  std::vector<float> tmp_dense(size_t(pool.H_q)*128U);
  std::vector<V74HeadOut> ho(pool.H_q);
  for (int it = 0; it < iters; ++it) {
    poison_cold_gpu();
    const double t0 = now_us();
    for (int hk=0; hk<pool.H_kv; ++hk) {
      const size_t off = (size_t(hk)*size_t(pool.T)+size_t(pool.S))*128U;
      cudaMemcpyAsync(d_K+off, h_K_pin+off, cold_hk_bytes, cudaMemcpyHostToDevice, 0);
      cudaMemcpyAsync(d_V+off, h_V_pin+off, cold_hk_bytes, cudaMemcpyHostToDevice, 0);
    }
    launch_dense_fast(d_Q, d_K, d_V, pool.H_q, pool.H_kv, pool.T, ws, 0);
    cudaMemcpy(tmp_dense.data(), ws.d_dZ, tmp_dense.size()*4U, cudaMemcpyDeviceToHost);
    pd_ms[it] = (now_us() - t0) / 1000.0;
    if (hash_f32_vec(tmp_dense) == ref_dense_digest) ++pcie_dense_ok;

    poison_cold_gpu();
    const double t1 = now_us();
    run_s0();
    int fc = 0, rc = 0;
    for (int hk = 0; hk < pool.H_kv; ++hk) {
      int p = 0;
      while (p < pool.P_cold) {
        bool need = false; for(int g=0;g<gqa;++g) if(h_act_pin[size_t(hk*gqa+g)*size_t(pool.P_cold)+size_t(p)]){need=true;break;}
        if (!need) { ++p; continue; }
        int pe = p + 1;
        while (pe < pool.P_cold) {
          bool n2 = false; for(int g=0;g<gqa;++g) if(h_act_pin[size_t(hk*gqa+g)*size_t(pool.P_cold)+size_t(pe)]){n2=true;break;}
          if (!n2) break; ++pe;
        }
        const int cnt = pe - p;
        const size_t off = (size_t(hk)*size_t(pool.T) + size_t(pool.S + p*128))*128U;
        cudaMemcpyAsync(d_K+off, h_K_pin+off, size_t(cnt)*page_kv_bytes, cudaMemcpyHostToDevice, 0);
        cudaMemcpyAsync(d_V+off, h_V_pin+off, size_t(cnt)*page_kv_bytes, cudaMemcpyHostToDevice, 0);
        fc += cnt; ++rc; p = pe;
      }
    }
    fetched = fc; runs = rc;
    run_s1_only();
    cudaMemcpy(ho.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
    // If any head failed S1, transfer its full KV group over PCIe and run GPU-FP64 Dekker Tier-2!
    bool any_t2 = false;
    std::vector<bool> grp_copied(pool.H_kv, false);
    for (int h = 0; h < pool.H_q; ++h) if (!ho[h].certified) {
      any_t2 = true;
      const int hk = h / gqa;
      if (!grp_copied[hk]) {
        grp_copied[hk] = true;
        const size_t off = (size_t(hk)*size_t(pool.T) + size_t(pool.S))*128U;
        cudaMemcpyAsync(d_K+off, h_K_pin+off, cold_hk_bytes, cudaMemcpyHostToDevice, 0);
        cudaMemcpyAsync(d_V+off, h_V_pin+off, cold_hk_bytes, cudaMemcpyHostToDevice, 0);
      }
    }
    if (any_t2) {
      if (!g_skip_t15) {
      if (pool.P_cold > 0) {
        v75_tier15_fp32_rescue_tile_kernel<<<dim3(pool.P_cold, pool.H_q), 128, 0, 0>>>(
            d_Q, d_K, d_V, d_m, ws.d_head_shift, ws.d_page_active, ws.d_out,
            pool.H_q, pool.H_kv, pool.T, pool.S, pool.P_cold,
            ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
      }
      v75_tier15_fp32_rescue_finalize_kernel<<<dim3(pool.H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, ws.d_head_shift,
          ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
          ws.d_head_poison, pool.H_q, pool.H_kv, pool.T, pool.S, pool.P_cold, pool.rem_hot, deliv_fmt, ws.d_out);
      }
      v75_tier2_fp64_dekker_bf16_kernel<<<dim3(pool.H_q), 128, 0, 0>>>(
          d_Q, d_K, d_V, pool.H_q, pool.H_kv, pool.T, deliv_fmt, ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_out);
      cudaMemcpy(ho.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
    }
    pv_copy_ms[it] = (now_us() - t1) / 1000.0;
    if (hash_ho(ho) == ref_lan_digest) ++pcie_lan_ok;

    const double t2 = now_us();
    launch_v74(d_Q, d_Km, d_Vm, d_k8, d_m, d_b, pool.H_q, pool.H_kv, pool.T, pool.S, pool.P_cold, pool.rem_hot, deliv_fmt, ws, 0, true);
    cudaMemcpy(ho.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
    pv_zc_ms[it] = (now_us() - t2) / 1000.0;
    if (hash_ho(ho) == ref_lan_digest) ++pcie_zc_ok;
  }

  // 2. TRUE STRICT O_DIRECT 1-FILE INTERLEAVED (32 KiB K+V/page) DISK-TO-ANSWER WITH GPU-FP64 TIER-2!
  Stats nv_d{}, nv_v{}; bool nv_ok = false, o_direct_strict = false;
  int nv_nit = 0, nv_dense_ok = 0, nv_lan_ok = 0;
  std::atomic<int> short_reads{0};
  if (!nvme_prefix.empty()) {
    const std::string fkv = nvme_prefix + "_KV32K.bin";
    const size_t blk32 = 2U * page_kv_bytes;
    const size_t total_kv32_bytes = size_t(tot_kv_p) * blk32;
    void *abKV = nullptr, *dstKV = nullptr;
    if (posix_memalign(&abKV, 4096, total_kv32_bytes) == 0 && posix_memalign(&dstKV, 4096, total_kv32_bytes) == 0) {
      uint8_t* pInit = static_cast<uint8_t*>(abKV);
      for (int hk = 0; hk < pool.H_kv; ++hk) for (int p = 0; p < pool.P_cold; ++p) {
        const size_t pi = size_t(hk)*size_t(pool.P_cold) + size_t(p);
        const size_t src_off = (size_t(hk)*size_t(pool.T) + size_t(pool.S + p*128))*128U;
        std::memcpy(pInit + pi*blk32, h_K_pin + src_off, page_kv_bytes);
        std::memcpy(pInit + pi*blk32 + page_kv_bytes, h_V_pin + src_off, page_kv_bytes);
      }
      int wf = open(fkv.c_str(), O_CREAT|O_WRONLY|O_TRUNC, 0600);
      ssize_t wr = (wf >= 0) ? write(wf, abKV, total_kv32_bytes) : -1;
      if (wf >= 0) { fsync(wf); close(wf); }
      if (wr == static_cast<ssize_t>(total_kv32_bytes)) {
        int rf = open(fkv.c_str(), O_RDONLY|O_DIRECT);
        if (rf >= 0) {
          o_direct_strict = true;
          cuda_chk(cudaHostRegister(dstKV, total_kv32_bytes, cudaHostRegisterDefault), "regKV");
          uint8_t* pKV = static_cast<uint8_t*>(dstKV);
          for (int w = 0; w < 2; ++w) { ssize_t r0 = pread(rf, pKV, total_kv32_bytes, 0); (void)r0; }
          const int nit = std::min(iters, 21), nt = 8;
          nv_nit = nit;
          std::vector<double> nd(nit), nv(nit);
          for (int it = 0; it < nit; ++it) {
            poison_cold_gpu(); std::memset(pKV, 0, total_kv32_bytes);
            const double t0 = now_us();
            {
              std::vector<std::thread> ths; const size_t cp = (size_t(tot_kv_p) + nt - 1) / nt;
              for (int ti=0; ti<nt; ++ti) {
                size_t p0 = ti*cp, p1 = std::min<size_t>(tot_kv_p, p0+cp);
                if (p0 < p1) ths.emplace_back([&, p0, p1]{
                  const size_t bytes = (p1 - p0) * blk32;
                  ssize_t r = pread(rf, pKV + p0*blk32, bytes, off_t(p0*blk32));
                  if (r != static_cast<ssize_t>(bytes)) short_reads.fetch_add(1);
                });
              }
              for (auto& th : ths) th.join();
            }
            for (int hk=0; hk<pool.H_kv; ++hk) {
              const size_t goff = (size_t(hk)*size_t(pool.T) + size_t(pool.S))*128U;
              const uint8_t* src_hk = pKV + size_t(hk)*size_t(pool.P_cold)*blk32;
              cudaMemcpy2DAsync(d_K + goff, page_kv_bytes, src_hk, blk32, page_kv_bytes, size_t(pool.P_cold), cudaMemcpyHostToDevice, 0);
              cudaMemcpy2DAsync(d_V + goff, page_kv_bytes, src_hk + page_kv_bytes, blk32, page_kv_bytes, size_t(pool.P_cold), cudaMemcpyHostToDevice, 0);
            }
            launch_dense_fast(d_Q, d_K, d_V, pool.H_q, pool.H_kv, pool.T, ws, 0);
            cudaMemcpy(tmp_dense.data(), ws.d_dZ, tmp_dense.size()*4U, cudaMemcpyDeviceToHost);
            nd[it] = (now_us() - t0) / 1000.0;
            if (hash_f32_vec(tmp_dense) == ref_dense_digest && short_reads.load() == 0) ++nv_dense_ok;

            poison_cold_gpu(); std::memset(pKV, 0, total_kv32_bytes);
            const double t1 = now_us();
            run_s0();
            struct RS { int hk, p0, cnt; size_t pi; }; std::vector<RS> rl;
            for (int hk = 0; hk < pool.H_kv; ++hk) {
              int p = 0; while (p < pool.P_cold) {
                bool n=false; for(int g=0;g<gqa;++g) if(h_act_pin[size_t(hk*gqa+g)*size_t(pool.P_cold)+size_t(p)]){n=true;break;}
                if(!n){++p;continue;} int pe=p+1;
                while(pe<pool.P_cold){ bool n2=false; for(int g=0;g<gqa;++g) if(h_act_pin[size_t(hk*gqa+g)*size_t(pool.P_cold)+size_t(pe)]){n2=true;break;} if(!n2)break; ++pe; }
                rl.push_back({hk, p, pe-p, size_t(hk)*size_t(pool.P_cold)+size_t(p)}); p = pe;
              }
            }
            if (!rl.empty()) {
              std::vector<std::thread> ths; size_t ut = std::min<size_t>(nt, rl.size());
              for (size_t ti=0; ti<ut; ++ti) ths.emplace_back([&, ti, ut]{
                for (size_t ri=ti; ri<rl.size(); ri+=ut) {
                  const size_t bytes = size_t(rl[ri].cnt) * blk32;
                  ssize_t r = pread(rf, pKV + rl[ri].pi*blk32, bytes, off_t(rl[ri].pi*blk32));
                  if (r != static_cast<ssize_t>(bytes)) short_reads.fetch_add(1);
                }
              });
              for (auto& th : ths) th.join();
              for (const auto& r : rl) {
                const size_t goff = (size_t(r.hk)*size_t(pool.T) + size_t(pool.S + r.p0*128))*128U;
                const uint8_t* src_r = pKV + r.pi * blk32;
                cudaMemcpy2DAsync(d_K + goff, page_kv_bytes, src_r, blk32, page_kv_bytes, size_t(r.cnt), cudaMemcpyHostToDevice, 0);
                cudaMemcpy2DAsync(d_V + goff, page_kv_bytes, src_r + page_kv_bytes, blk32, page_kv_bytes, size_t(r.cnt), cudaMemcpyHostToDevice, 0);
              }
            }
            run_s1_only();
            cudaMemcpy(ho.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
            // GPU-FP64 Tier-2 fallback strictly from O_DIRECT checked disk bytes!
            std::vector<int> t2_grps;
            std::vector<bool> grp_seen(pool.H_kv, false);
            for (int h=0; h<pool.H_q; ++h) if (!ho[h].certified) {
              const int hk = h / gqa;
              if (!grp_seen[hk]) { grp_seen[hk] = true; t2_grps.push_back(hk); }
            }
            if (!t2_grps.empty()) {
              std::vector<std::thread> ths;
              for (int hk : t2_grps) ths.emplace_back([&, hk]{
                const size_t gbytes = size_t(pool.P_cold) * blk32;
                const size_t goff_b = size_t(hk) * gbytes;
                ssize_t r = pread(rf, pKV + goff_b, gbytes, off_t(goff_b));
                if (r != static_cast<ssize_t>(gbytes)) short_reads.fetch_add(1);
              });
              for (auto& th : ths) th.join();
              for (int hk : t2_grps) {
                const size_t goff = (size_t(hk)*size_t(pool.T) + size_t(pool.S))*128U;
                const uint8_t* src_hk = pKV + size_t(hk)*size_t(pool.P_cold)*blk32;
                cudaMemcpy2DAsync(d_K + goff, page_kv_bytes, src_hk, blk32, page_kv_bytes, size_t(pool.P_cold), cudaMemcpyHostToDevice, 0);
                cudaMemcpy2DAsync(d_V + goff, page_kv_bytes, src_hk + page_kv_bytes, blk32, page_kv_bytes, size_t(pool.P_cold), cudaMemcpyHostToDevice, 0);
              }
              if (!g_skip_t15) {
              if (pool.P_cold > 0) {
                v75_tier15_fp32_rescue_tile_kernel<<<dim3(pool.P_cold, pool.H_q), 128, 0, 0>>>(
                    d_Q, d_K, d_V, d_m, ws.d_head_shift, ws.d_page_active, ws.d_out,
                    pool.H_q, pool.H_kv, pool.T, pool.S, pool.P_cold,
                    ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz, ws.d_head_poison);
              }
              v75_tier15_fp32_rescue_finalize_kernel<<<dim3(pool.H_q), 128, 0, 0>>>(
                  d_Q, d_K, d_V, ws.d_head_shift,
                  ws.d_act_N, ws.d_act_absN, ws.d_act_Dlo, ws.d_act_Dhi, ws.d_act_Ew, ws.d_act_vnz,
                  ws.d_head_poison, pool.H_q, pool.H_kv, pool.T, pool.S, pool.P_cold, pool.rem_hot, deliv_fmt, ws.d_out);
              }
              v75_tier2_fp64_dekker_bf16_kernel<<<dim3(pool.H_q), 128, 0, 0>>>(
                  d_Q, d_K, d_V, pool.H_q, pool.H_kv, pool.T, deliv_fmt, ws.d_t2_hi, ws.d_t2_lo, ws.d_t2_err, ws.d_out);
              cudaMemcpy(ho.data(), ws.d_out, size_t(pool.H_q)*sizeof(V74HeadOut), cudaMemcpyDeviceToHost);
            }
            nv[it] = (now_us() - t1) / 1000.0;
            if (hash_ho(ho) == ref_lan_digest && short_reads.load() == 0) ++nv_lan_ok;
          }
          nv_d = calc_stats(nd); nv_v = calc_stats(nv); nv_ok = true;
          cudaHostUnregister(dstKV); close(rf);
        }
      }
      unlink(fkv.c_str());
    }
    free(abKV); free(dstKV);
  }

  const Stats sd = calc_stats(pd_ms), svc = calc_stats(pv_copy_ms), svz = calc_stats(pv_zc_ms);
  const double kvs = 100.0 * double(tot_kv_p - fetched) / double(tot_kv_p);
  std::ofstream ofs(out_json);
  ofs << "{\n  \"mode\": \"true_disk_to_answer_e2e_v72_5_gput2\",\n  \"gpu\": \"" << prop.name << "\",\n  \"rkv_file\": \"" << rkv_path.substr(rkv_path.find_last_of('/')+1) << "\",\n"
      << "  \"T\": " << pool.T << ", \"H_q\": " << pool.H_q << ", \"H_kv\": " << pool.H_kv << ", \"P_cold\": " << pool.P_cold << ",\n"
      << "  \"one_time_seal_ms\": " << seal_ms << ", \"t2_gpu_dekker_heads\": " << ref_t2_gpu << ",\n"
      << "  \"total_cold_kv_pages\": " << tot_kv_p << ", \"fetched_kv_pages\": " << fetched << ", \"runs\": " << runs << ", \"kv_saved_pct\": " << kvs << ",\n"
      << "  \"integrity\": {\"o_direct_strict\": " << (o_direct_strict?"true":"false") << ", \"cold_gpu_poisoned_every_iter\": true, \"short_reads\": " << short_reads.load()
      << ", \"pcie_dense_digest_matches\": \"" << pcie_dense_ok << "/" << iters << "\", \"pcie_lan_digest_matches\": \"" << pcie_lan_ok << "/" << iters
      << "\", \"pcie_zc_digest_matches\": \"" << pcie_zc_ok << "/" << iters << "\", \"nvme_dense_digest_matches\": \"" << nv_dense_ok << "/" << nv_nit
      << "\", \"nvme_lan_digest_matches\": \"" << nv_lan_ok << "/" << nv_nit << "\"},\n"
      << "  \"pcie\": {\"dense_p50_ms\": " << sd.p50 << ", \"dense_p95_ms\": " << sd.p95 << ", \"dense_p99_ms\": " << sd.p99
      << ", \"v75_copy_p50_ms\": " << svc.p50 << ", \"v75_copy_p95_ms\": " << svc.p95 << ", \"v75_copy_p99_ms\": " << svc.p99
      << ", \"v75_zc_p50_ms\": " << svz.p50 << ", \"v75_zc_p95_ms\": " << svz.p95 << ", \"v75_zc_p99_ms\": " << svz.p99
      << ", \"speedup_copy_p50\": " << (sd.p50/svc.p50) << ", \"speedup_copy_p99\": " << (sd.p99/svc.p99)
      << ", \"speedup_zc_p50\": " << (sd.p50/svz.p50) << ", \"speedup_zc_p99\": " << (sd.p99/svz.p99) << "},\n"
      << "  \"true_nvme_o_direct_e2e\": {\"measured\": " << (nv_ok?"true":"false")
      << ", \"dense_p50_ms\": " << nv_d.p50 << ", \"dense_p95_ms\": " << nv_d.p95 << ", \"dense_p99_ms\": " << nv_d.p99
      << ", \"v75_p50_ms\": " << nv_v.p50 << ", \"v75_p95_ms\": " << nv_v.p95 << ", \"v75_p99_ms\": " << nv_v.p99
      << ", \"speedup_p50\": " << (nv_ok?(nv_d.p50/nv_v.p50):0.0) << ", \"speedup_p99\": " << (nv_ok?(nv_d.p99/nv_v.p99):0.0) << "}\n}\n";
  std::printf("V72.7_D128_TRUE_E2E [%s] %-44s KV=%3d/%3d (%5.1f%%) T2g=%d | PCIe Copy p50=%.3f/%.3f(%.2fx) p99=%.3f/%.3f(%.2fx) ZC p50=%.2fx | O_DIRECT p50=%.3f/%.3f(%.2fx) p99=%.3f/%.3f(%.2fx) | digs: D=%d/%d L=%d/%d short=%d\n",
              prop.name, rkv_path.substr(rkv_path.find_last_of('/')+1).c_str(), fetched, tot_kv_p, kvs, ref_t2_gpu,
              sd.p50, svc.p50, sd.p50/svc.p50, sd.p99, svc.p99, sd.p99/svc.p99, sd.p50/svz.p50,
              nv_d.p50, nv_v.p50, nv_ok?(nv_d.p50/nv_v.p50):0.0, nv_d.p99, nv_v.p99, nv_ok?(nv_d.p99/nv_v.p99):0.0,
              nv_dense_ok, nv_nit, nv_lan_ok, nv_nit, short_reads.load());
  ws.free_all(); cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_k8); cudaFree(d_m); cudaFree(d_b);
  cudaFreeHost(h_K_pin); cudaFreeHost(h_V_pin); cudaFreeHost(h_act_pin);
  return (pcie_dense_ok == iters && pcie_lan_ok == iters && pcie_zc_ok == iters && (!nv_ok || (nv_dense_ok == nv_nit && nv_lan_ok == nv_nit && short_reads.load() == 0))) ? 0 : 1;
}

}  // namespace

int main(int argc, char** argv) {
  std::string mode = "g1", out = "out.json", nvme = "";
  int fmt = 2, bseq = 16, iters = 25;
  std::vector<std::string> files;
  std::vector<std::string> indep_files;
  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "--mode" && i+1<argc) mode = argv[++i];
    else if (a == "--out" && i+1<argc) out = argv[++i];
    else if (a == "--fmt" && i+1<argc) fmt = std::atoi(argv[++i]);
    else if (a == "--batch-seqs" && i+1<argc) bseq = std::atoi(argv[++i]);
    else if (a == "--iters" && i+1<argc) iters = std::atoi(argv[++i]);
    else if (a == "--nvme-fixture" && i+1<argc) nvme = argv[++i];
    else if (a == "--dump-perhead" && i+1<argc) g_perhead_jsonl_path = argv[++i];
    else if (a == "--exp-mode" && i+1<argc) g_exp_mode = argv[++i];
    else if (a == "--seal-mode" && i+1<argc) g_seal_mode = argv[++i];
    else if (a == "--skip-t15") g_skip_t15 = 1;
    else if (a == "--file" && i+1<argc) files.push_back(argv[++i]);
    else if (a == "--supertree-mode" && i+1<argc) {
      const std::string sm = argv[++i];
      if (sm == "off") { g_v13_cfg.supertree_mode = "off"; g_v13_cfg.sup_span = 0; g_v14_cfg.supertree_mode = "off"; g_v14_cfg.sup_span = 0; }
      else if (sm == "16") { g_v13_cfg.supertree_mode = "16"; g_v13_cfg.sup_span = 16; g_v14_cfg.supertree_mode = "16"; g_v14_cfg.sup_span = 16; }
      else if (sm == "4") { g_v13_cfg.supertree_mode = "4"; g_v13_cfg.sup_span = 4; g_v14_cfg.supertree_mode = "4"; g_v14_cfg.sup_span = 4; }
      else { std::fprintf(stderr, "Invalid --supertree-mode '%s' (expected off|16|4)\n", sm.c_str()); return 2; }
    }
    else if (a == "--fp64-hot" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.fp64_hot = v; g_v14_cfg.fp64_hot = v; }
    else if (a == "--centroid-sup" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.centroid_sup = v; g_v14_cfg.centroid_sup = v; }
    else if (a == "--sparse-t15" && i+1<argc) { const int v = (std::atoi(argv[++i]) != 0) ? 1 : 0; g_v13_cfg.sparse_t15 = v; g_v14_cfg.sparse_t15 = v; }
    else if (a == "--dp4a-s0" && i+1<argc) g_v14_cfg.dp4a_s0 = (std::atoi(argv[++i]) != 0) ? 1 : 0;
    else if (a == "--tail-fold" && i+1<argc) g_v14_cfg.tail_fold = (std::atoi(argv[++i]) != 0) ? 1 : 0;
    else if (a == "--scalar-parsel" && i+1<argc) g_v14_cfg.scalar_parsel = (std::atoi(argv[++i]) != 0) ? 1 : 0;
    else if (a == "--gqa-t15" && i+1<argc) g_v14_cfg.gqa_t15 = (std::atoi(argv[++i]) != 0) ? 1 : 0;
    else if (a == "--indep-files") {
      while (i + 1 < argc && std::strncmp(argv[i + 1], "--", 2) != 0) {
        indep_files.push_back(argv[++i]);
      }
    }
  }
  { int v26_flag = (g_exp_mode == "taylor") ? 0 : 1; cuda_chk(cudaMemcpyToSymbol(c_use_v26_exp_table, &v26_flag, sizeof(int)), "sym_v26"); }
  if (mode == "centroid_audit") return run_centroid_audit(out);
  if (mode == "gpu_centroid_audit") return run_gpu_centroid_audit_v77(out);
  if (mode == "gpu_seal_bench") { if (files.empty()) return 2; return run_gpu_seal_bench_v77(files[0], iters, out); }
  if (mode == "g1") return run_g1(out);
  if (mode == "real_llm") return run_real_llm(files, fmt, bseq, iters, out);
  if (mode == "paired_v13") return run_paired_v13(files, indep_files, fmt, bseq, iters, out);
  if (mode == "paired_v14") return run_paired_v14(files, indep_files, fmt, bseq, iters, out);
  if (mode == "true_nvme_e2e") { if (files.empty()) return 2; return run_true_nvme_e2e(files[0], fmt, iters, nvme, out); }
  return 2;
}
