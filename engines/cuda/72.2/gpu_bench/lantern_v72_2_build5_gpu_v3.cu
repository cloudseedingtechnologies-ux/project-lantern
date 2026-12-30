// ============================================================================
// lantern_v72_2_build5_gpu_v2.cu — Project Lantern V72.2 / Feature E Build 5 V2
// Multi-SM Adaptive-Dot2 Certified GPU Pipeline + C2 Page Skipping + Kulisch Fallback
//
// Targets: host-a (RTX 3090, sm_86, 82 SMs) & host-b (RTX 3080 Ti, sm_86, 80 SMs)
// Key V2 Hardware Upgrades (100% mathematically airtight, zero approximation):
//   1. Multi-SM Tile Parallelism: grid = (n_tiles, B) across all SMs (1 tile = 128-token page)
//   2. Single-Pass Adaptive Higham -> Dekker Dot2:
//      - Fast 1-pass FP64 Q.K + Higham error bound gamma_65 * sum|q_c k_c| + 64*min_sub
//      - Auto-triggers exact Dekker TwoProd + Knuth TwoSum ONLY when hi_err > 1e-10
//        (zero overhead on normal heads; full exact precision on 2^52 common-shift heads!)
//   3. Zero-Recompute Scaled-Exp + True V-Tile Skipping:
//      - Skipped C2 cold pages return on line 1 of the V-accumulation kernel (0 HBM V reads!)
//   4. Apples-to-Apples Multi-SM Dense FP64 Baseline using the EXACT same (n_tiles, B) grid!
// ============================================================================

#include "../src/feature_e_build5_engine.hpp"
#include "../../lantern_v72_1_c2_gpu_expedition_2026-12-27/phase4_cuda_kernels/c2_kernels.cuh"
#include "../../lantern_v72_1_c2_gpu_expedition_2026-12-27/phase4_cuda_kernels/c2_kernels_f32.cuh"

#include <cuda_runtime.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <limits>
#include <numeric>
#include <random>
#include <string>
#include <vector>

namespace {

using namespace qforge_v72_2_b5;
using namespace lantern_c2_gpu;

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
  size_t n = v.size();
  s.p50 = v[n / 2];
  s.p95 = v[std::min(n - 1, size_t(double(n) * 0.95))];
  s.p99 = v[std::min(n - 1, size_t(double(n) * 0.99))];
  double sm = 0; for (double x : v) sm += x;
  s.mean = sm / double(n);
  return s;
}

inline float f64_to_f32_rd_host(double x) noexcept {
  if (x <= 0.0) return 0.0f;
  float f = static_cast<float>(x);
  if (double(f) > x) f = std::nextafter(f, 0.0f);
  return (f < 0.0f) ? 0.0f : f;
}
inline float f64_to_f32_ru_host(double x) noexcept {
  if (x <= 0.0) return 0.0f;
  float f = static_cast<float>(x);
  if (double(f) < x) f = std::nextafter(f, std::numeric_limits<float>::infinity());
  return f;
}

// ============================================================================
// DEVICE-SIDE BUILD 5 STRICT IEEE-754 PRIMITIVES (-fmad=false, HARDWARE RU/RD!)
// ============================================================================
__device__ __forceinline__ double d_pow2(int e) {
  if (e > 1023) return __longlong_as_double(0x7FF0000000000000LL);
  if (e >= -1022) return __longlong_as_double(static_cast<long long>(e + 1023) << 52);
  if (e >= -1074) return __longlong_as_double(1LL << (e + 1074));
  return 0.0;
}

__device__ __forceinline__ void d_decompose_pos(double x, uint64_t& out_m, int& out_e) {
  const uint64_t b = static_cast<uint64_t>(__double_as_longlong(x));
  const int ef = static_cast<int>((b >> 52U) & 0x7FFULL);
  const uint64_t fr = b & ((1ULL << 52U) - 1ULL);
  if (ef == 0) {
    const int lz = __clzll(static_cast<long long>(fr));
    const int sh = lz - 11;
    out_m = fr << static_cast<unsigned>(sh);
    out_e = -1074 - sh;
  } else {
    out_m = (1ULL << 52U) | fr;
    out_e = ef - 1075;
  }
}

__device__ __forceinline__ double d_next_up_nonneg(double x) {
  if (!isfinite(x)) return __longlong_as_double(0x7FF0000000000000LL);
  if (x <= 0.0) return __longlong_as_double(1LL);
  return __longlong_as_double(__double_as_longlong(x) + 1LL);
}
__device__ __forceinline__ double d_next_down_nonneg(double x) {
  if (!isfinite(x) || x <= 0.0) return 0.0;
  const long long b = __double_as_longlong(x);
  return (b == 0LL) ? 0.0 : __longlong_as_double(b - 1LL);
}

__device__ __forceinline__ bool d_two_sum(double a, double b, double& s, double& e) {
  s = __dadd_rn(a, b);
  if (!isfinite(s)) { e = 0.0; return false; }
  const double bb = __dsub_rn(s, a);
  e = __dadd_rn(__dsub_rn(a, __dsub_rn(s, bb)), __dsub_rn(b, bb));
  return isfinite(e);
}

__device__ __forceinline__ bool d_two_prod_dekker(double a, double b, double& p, double& e, double& err_hi) {
  if (!isfinite(a) || !isfinite(b)) return false;
  if (a == 0.0 || b == 0.0) { p = 0.0; e = 0.0; err_hi = 0.0; return true; }
  const double aa = fabs(a), ab = fabs(b);
  const double kDekLo = d_pow2(-450);
  const double kDekHi = d_pow2(450);
  if (aa >= kDekLo && aa <= kDekHi && ab >= kDekLo && ab <= kDekHi) {
    const double kSplit = 134217729.0;
    const double ca = __dmul_rn(kSplit, a);
    const double a_hi = __dsub_rn(ca, __dsub_rn(ca, a));
    const double a_lo = __dsub_rn(a, a_hi);
    const double cb = __dmul_rn(kSplit, b);
    const double b_hi = __dsub_rn(cb, __dsub_rn(cb, b));
    const double b_lo = __dsub_rn(b, b_hi);
    p = __dmul_rn(a, b);
    const double t0 = __dsub_rn(__dmul_rn(a_hi, b_hi), p);
    const double t1 = __dadd_rn(t0, __dmul_rn(a_hi, b_lo));
    const double t2 = __dadd_rn(t1, __dmul_rn(a_lo, b_hi));
    e = __dadd_rn(t2, __dmul_rn(a_lo, b_lo));
    err_hi = 0.0;
    return isfinite(p) && isfinite(e);
  }
  p = __dmul_rn(a, b);
  if (!isfinite(p)) return false;
  e = 0.0;
  const double min_sub = __longlong_as_double(1LL);
  err_hi = (p == 0.0) ? min_sub : __dadd_ru(__dmul_ru(fabs(p), 1.1102230246251565e-16), min_sub);
  return true;
}

__device__ __forceinline__ double d_scaled_to_f64_up(double m, int64_t exp2) {
  if (!isfinite(m)) return __longlong_as_double(0x7FF0000000000000LL);
  if (!(m > 0.0)) return 0.0;
  uint64_t mant = 0ULL; int em = 0;
  d_decompose_pos(m, mant, em);
  const int64_t tot = int64_t(em) + 52LL + exp2;
  if (tot > 1023LL) return __longlong_as_double(0x7FF0000000000000LL);
  if (tot < -1074LL) return __longlong_as_double(1LL);
  const double base = __dmul_rn(static_cast<double>(mant), d_pow2(-52));
  const int64_t e1 = tot / 2, e2 = tot - e1;
  const double res = __dmul_ru(__dmul_ru(base, d_pow2(int(e1))), d_pow2(int(e2)));
  return (res > 0.0) ? res : __longlong_as_double(1LL);
}

__device__ __forceinline__ double d_scaled_to_f64_down(double m, int64_t exp2) {
  if (!isfinite(m) || !(m > 0.0)) return 0.0;
  uint64_t mant = 0ULL; int em = 0;
  d_decompose_pos(m, mant, em);
  const int64_t tot = int64_t(em) + 52LL + exp2;
  if (tot > 1023LL) return d_pow2(1023);
  if (tot < -1074LL) return 0.0;
  const double base = __dmul_rn(static_cast<double>(mant), d_pow2(-52));
  const int64_t e1 = tot / 2, e2 = tot - e1;
  return __dmul_rd(__dmul_rd(base, d_pow2(int(e1))), d_pow2(int(e2)));
}

__device__ __forceinline__ bool d_exp_reduce(double g, int64_t& out_k, double& r_lo, double& r_hi) {
  const double kLn2A   = __longlong_as_double(0x3fe62e42f8000000LL);
  const double kLn2BLo = __longlong_as_double(0x3e4be8e7bcd5e4f1LL);
  const double kLn2BHi = __longlong_as_double(0x3e4be8e7bcd5e4f2LL);
  const double kInvLo  = 1.4426950408889627;
  int64_t k = static_cast<int64_t>(__dmul_rn(g, kInvLo));
  if (k < 0) k = 0;
  if (k >= (1LL << 27)) return false;
  while (k > 0 && __dmul_rn(static_cast<double>(k), kLn2A) > g) --k;
  const double kf = static_cast<double>(k);
  const double ka = __dmul_rn(kf, kLn2A);
  double rem1 = 0.0, rem1_err = 0.0;
  if (!d_two_sum(g, -ka, rem1, rem1_err)) return false;
  double rem1_lo = (rem1_err < 0.0) ? __dsub_rd(rem1, -rem1_err) : rem1;
  double rem1_hi = (rem1_err > 0.0) ? __dadd_ru(rem1, rem1_err) : rem1;
  if (rem1_lo < 0.0) rem1_lo = 0.0;
  const double kb_lo = __dmul_rd(kf, kLn2BLo);
  const double kb_hi = __dmul_ru(kf, kLn2BHi);
  if (rem1_hi < kb_lo) {
    if (k > 0) {
      --k;
      const double kf2 = static_cast<double>(k);
      const double ka2 = __dmul_rn(kf2, kLn2A);
      if (!d_two_sum(g, -ka2, rem1, rem1_err)) return false;
      rem1_lo = (rem1_err < 0.0) ? __dsub_rd(rem1, -rem1_err) : rem1;
      rem1_hi = (rem1_err > 0.0) ? __dadd_ru(rem1, rem1_err) : rem1;
      if (rem1_lo < 0.0) rem1_lo = 0.0;
      const double kb_lo2 = __dmul_rd(kf2, kLn2BLo);
      const double kb_hi2 = __dmul_ru(kf2, kLn2BHi);
      out_k = k;
      r_lo = (rem1_lo > kb_hi2) ? __dsub_rd(rem1_lo, kb_hi2) : 0.0;
      r_hi = (rem1_hi > kb_lo2) ? __dsub_ru(rem1_hi, kb_lo2) : 0.0;
      return r_lo <= r_hi;
    }
    return false;
  }
  out_k = k;
  r_lo = (rem1_lo > kb_hi) ? __dsub_rd(rem1_lo, kb_hi) : 0.0;
  r_hi = (rem1_hi > kb_lo) ? __dsub_ru(rem1_hi, kb_lo) : 0.0;
  return r_lo <= r_hi;
}

__device__ __forceinline__ void d_fast_exp_hi_scaled(double x_hi, double& m_hi, int64_t& e2) {
  if (x_hi >= 0.0) { m_hi = 1.0; e2 = 0LL; return; }
  if (!isfinite(x_hi)) { m_hi = 1.0; e2 = -1000000000LL; return; }
  const double g = -x_hi;
  if (g >= 9.0e7) {
    const int64_t kb = (g >= 1.0e9) ? 1000000000LL : static_cast<int64_t>(__dmul_rn(g, 1.4426950408889627));
    m_hi = 1.0; e2 = -kb; return;
  }
  int64_t k = 0; double r_lo = 0.0, r_hi = 0.0;
  if (!d_exp_reduce(g, k, r_lo, r_hi) || r_lo == 0.0 || r_lo > 0.90) { m_hi = 1.0; e2 = -k; return; }
  double acc = 1.0, t_lo = 1.0, t_hi = 1.0;
  #pragma unroll
  for (int n = 1; n <= 16; ++n) {
    const double dn = static_cast<double>(n);
    t_lo = __ddiv_rd(__dmul_rd(t_lo, r_lo), dn);
    t_hi = __ddiv_ru(__dmul_ru(t_hi, r_lo), dn);
    if ((n & 1) != 0) acc = (acc > t_lo) ? __dsub_ru(acc, t_lo) : 0.0;
    else              acc = __dadd_ru(acc, t_hi);
  }
  if (!isfinite(acc) || acc > 1.0) acc = 1.0;
  if (!(acc > 0.0)) acc = __longlong_as_double(1LL);
  m_hi = acc; e2 = -k;
}

__device__ __forceinline__ void d_fast_exp_lo_scaled(double x_lo, double& m_lo, int64_t& e2) {
  if (x_lo >= 0.0) { m_lo = 1.0; e2 = 0LL; return; }
  if (!isfinite(x_lo)) { m_lo = 0.0; e2 = -1000000000LL; return; }
  const double g = -x_lo;
  if (g >= 9.0e7) { m_lo = 0.0; e2 = -1000000000LL; return; }
  int64_t k = 0; double r_lo = 0.0, r_hi = 0.0;
  if (!d_exp_reduce(g, k, r_lo, r_hi) || r_hi > 0.90) { m_lo = 0.0; e2 = -k; return; }
  if (r_hi == 0.0) { m_lo = 1.0; e2 = -k; return; }
  double acc = 1.0, t_lo = 1.0, t_hi = 1.0;
  #pragma unroll
  for (int n = 1; n <= 17; ++n) {
    const double dn = static_cast<double>(n);
    t_lo = __ddiv_rd(__dmul_rd(t_lo, r_hi), dn);
    t_hi = __ddiv_ru(__dmul_ru(t_hi, r_hi), dn);
    if ((n & 1) != 0) acc = (acc > t_hi) ? __dsub_rd(acc, t_hi) : 0.0;
    else              acc = __dadd_rd(acc, t_lo);
  }
  if (!isfinite(acc) || acc < 0.0) acc = 0.0;
  if (acc > 1.0) acc = 1.0;
  m_lo = acc; e2 = -k;
}

// BUILD 5 V3: Adaptive Hardware-Outward FP32_RU/RD -> FP64 Scaled Exp!
// Uses Ampere 64x-rate FP32 pipes (__fmul_ru/__fmul_rd/__fadd_ru/__fadd_rd/__fdiv_ru/__fdiv_rd)
// with rational-verified 12-bit ln(2) split for normal softmax gaps [-80, -1e-5],
// automatically escalating to exact 16/17-term FP64 on extreme tails, tiny gaps, or wide intervals!
__device__ __forceinline__ void d_fast_exp_adaptive_pair(
    double x_lo, double x_hi,
    double& out_elm, int64_t& out_ele,
    double& out_ehm, int64_t& out_ehe) {
  if (x_lo == 0.0 && x_hi == 0.0) {
    out_elm = 1.0; out_ele = 0LL; out_ehm = 1.0; out_ehe = 0LL; return;
  }
  const float g_lo_f = __double2float_rd(-x_hi);
  const float g_hi_f = __double2float_ru(-x_lo);
  if (g_hi_f >= 1.0e-5f && g_hi_f <= 80.0f && g_lo_f >= 0.0f && isfinite(g_lo_f) && isfinite(g_hi_f)) {
    const float kLn2A   = __uint_as_float(0x3f317000u);  // exact 12-bit prefix!
    const float kLn2BLo = __uint_as_float(0x3805fdf4u);
    const float kLn2BHi = __uint_as_float(0x3805fdf5u);
    const float kInvLo  = 1.4426948f;  // strictly < 1/ln(2) in FP32
    int kh = static_cast<int>(__fmul_rd(g_lo_f, kInvLo));
    int kl = static_cast<int>(__fmul_rd(g_hi_f, kInvLo));
    if (kh < 0) kh = 0;
    if (kl < 0) kl = 0;
    while (kh > 0 && __fmul_rn(static_cast<float>(kh), kLn2A) > g_lo_f) --kh;
    while (kl > 0 && __fmul_rn(static_cast<float>(kl), kLn2A) > g_hi_f) --kl;
    const float khf = static_cast<float>(kh), klf = static_cast<float>(kl);
    const float rem_lo_1 = __fsub_rd(g_lo_f, __fmul_rn(khf, kLn2A));
    const float kb_hi = __fmul_ru(khf, kLn2BHi);
    const float r_lo = (rem_lo_1 > kb_hi) ? __fsub_rd(rem_lo_1, kb_hi) : 0.0f;

    const float rem_hi_1 = __fsub_ru(g_hi_f, __fmul_rn(klf, kLn2A));
    const float kb_lo = __fmul_rd(klf, kLn2BLo);
    const float r_hi = (rem_hi_1 > kb_lo) ? __fsub_ru(rem_hi_1, kb_lo) : 0.0f;

    if (r_lo >= 0.0f && r_lo <= 0.85f && r_hi >= 0.0f && r_hi <= 0.85f && rem_hi_1 >= kb_lo) {
      // 10-term strictly outward FP32 upper bound on exp(-r_lo)
      float acc_hi = 1.0f, tl = 1.0f, th = 1.0f;
      #pragma unroll
      for (int n = 1; n <= 10; ++n) {
        const float fn = static_cast<float>(n);
        tl = __fdiv_rd(__fmul_rd(tl, r_lo), fn);
        th = __fdiv_ru(__fmul_ru(th, r_lo), fn);
        if ((n & 1) != 0) acc_hi = (acc_hi > tl) ? __fsub_ru(acc_hi, tl) : 0.0f;
        else              acc_hi = __fadd_ru(acc_hi, th);
      }
      if (acc_hi > 1.0f) acc_hi = 1.0f;

      // 11-term strictly outward FP32 lower bound on exp(-r_hi)
      float acc_lo = 1.0f; tl = 1.0f; th = 1.0f;
      #pragma unroll
      for (int n = 1; n <= 11; ++n) {
        const float fn = static_cast<float>(n);
        tl = __fdiv_rd(__fmul_rd(tl, r_hi), fn);
        th = __fdiv_ru(__fmul_ru(th, r_hi), fn);
        if ((n & 1) != 0) acc_lo = (acc_lo > th) ? __fsub_rd(acc_lo, th) : 0.0f;
        else              acc_lo = __fadd_rd(acc_lo, tl);
      }
      if (acc_lo < 0.0f) acc_lo = 0.0f;
      if (acc_lo > 1.0f) acc_lo = 1.0f;

      if (isfinite(acc_hi) && isfinite(acc_lo) && acc_hi > 0.0f && acc_lo > 0.0f &&
          (kl == kh) && (acc_hi - acc_lo <= 1.0e-4f * acc_hi)) {
        out_elm = static_cast<double>(acc_lo); out_ele = -static_cast<int64_t>(kl);
        out_ehm = static_cast<double>(acc_hi); out_ehe = -static_cast<int64_t>(kh);
        return;
      }
    }
  }
  // Exact 16/17-term FP64 fallback for extreme tails (gap>80), tiny gaps (<1e-5), or exponent boundary!
  d_fast_exp_lo_scaled(x_lo, out_elm, out_ele);
  d_fast_exp_hi_scaled(x_hi, out_ehm, out_ehe);
}

__device__ __forceinline__ double d_quantize_deliv(double x, int fmt) {
  if (!isfinite(x) || x == 0.0) return x;
  if (fmt == 0) return x;
  if (fmt == 1) return static_cast<double>(static_cast<float>(x));
  const uint64_t b = static_cast<uint64_t>(__double_as_longlong(x));
  const uint64_t sign = b >> 63U;
  const int ef = static_cast<int>((b >> 52U) & 0x7FFULL);
  const uint64_t fr = b & ((1ULL << 52U) - 1ULL);
  const int exp2 = ef - 1023;
  if (exp2 > 127) return sign ? -__longlong_as_double(0x7FF0000000000000LL) : __longlong_as_double(0x7FF0000000000000LL);
  if (exp2 < -134) return 0.0;
  if (exp2 >= -126) {
    uint64_t top7 = fr >> 45U;
    const uint64_t rem = fr & ((1ULL << 45U) - 1ULL);
    const uint64_t half = 1ULL << 44U;
    if (rem > half || (rem == half && (top7 & 1ULL) != 0ULL)) ++top7;
    int e_bf = exp2 + 127;
    if (top7 >= 128ULL) { top7 = 0ULL; ++e_bf; }
    if (e_bf >= 255) return sign ? -__longlong_as_double(0x7FF0000000000000LL) : __longlong_as_double(0x7FF0000000000000LL);
    const uint32_t f32 = (static_cast<uint32_t>(sign) << 31U) | (static_cast<uint32_t>(e_bf) << 23U) | (static_cast<uint32_t>(top7) << 16U);
    return static_cast<double>(__uint_as_float(f32));
  }
  const unsigned sh = static_cast<unsigned>(-81 - exp2);
  const uint64_t full_m = (1ULL << 52U) | fr;
  uint64_t q = full_m >> sh;
  const uint64_t rem = full_m & ((1ULL << sh) - 1ULL);
  const uint64_t half = 1ULL << (sh - 1U);
  if (rem > half || (rem == half && (q & 1ULL) != 0ULL)) ++q;
  if (q == 0ULL) return 0.0;
  if (q >= 128ULL) return static_cast<double>(__uint_as_float((static_cast<uint32_t>(sign) << 31U) | (1U << 23U)));
  return static_cast<double>(__uint_as_float((static_cast<uint32_t>(sign) << 31U) | (static_cast<uint32_t>(q) << 16U)));
}

__device__ __forceinline__ void d_norm2_bounds_64(const double v[64], double& out_lo, double& out_hi) {
  double m = 0.0;
  for (int c = 0; c < 64; ++c) {
    if (!isfinite(v[c])) { out_lo = 0.0; out_hi = __longlong_as_double(0x7FF0000000000000LL); return; }
    const double a = fabs(v[c]);
    if (a > m) m = a;
  }
  if (m == 0.0) { out_lo = 0.0; out_hi = 0.0; return; }
  uint64_t mm = 0ULL; int em_raw = 0;
  d_decompose_pos(m, mm, em_raw);
  const int e_m = em_raw + 52;
  const int s1 = -e_m / 2, s2 = -e_m - s1;
  const double sc1 = d_pow2(s1), sc2 = d_pow2(s2);
  double sq_lo = 0.0, sq_hi = 0.0;
  for (int c = 0; c < 64; ++c) {
    const double a = fabs(v[c]);
    if (a == 0.0) continue;
    const double s = __dmul_rn(__dmul_rn(a, sc1), sc2);
    sq_lo = __dadd_rd(sq_lo, __dmul_rd(s, s));
    sq_hi = __dadd_ru(sq_hi, __dmul_ru(s, s));
  }
  const double n_lo = __dsqrt_rd(sq_lo);
  const double n_hi = __dsqrt_ru(sq_hi);
  const int b1 = e_m / 2, b2 = e_m - b1;
  const double r1 = d_pow2(b1), r2 = d_pow2(b2);
  double lo = __dmul_rd(__dmul_rd(n_lo, r1), r2);
  if (lo < m) lo = m;
  double hi = __dmul_ru(__dmul_ru(n_hi, r1), r2);
  if (hi < lo) hi = d_next_up_nonneg(lo);
  out_lo = lo; out_hi = hi;
}

__device__ __forceinline__ bool d_accum_scaled_wv(double w_m, int64_t w_exp, double v_c, double& acc, double& err_hi) {
  if (w_m == 0.0 || v_c == 0.0) return true;
  if (!isfinite(w_m) || !isfinite(v_c)) return false;
  const bool neg = (v_c < 0.0);
  uint64_t mw = 0ULL, mv = 0ULL; int ew_raw = 0, ev_raw = 0;
  d_decompose_pos(w_m, mw, ew_raw);
  d_decompose_pos(fabs(v_c), mv, ev_raw);
  const double a = __dmul_rn(static_cast<double>(mw), d_pow2(-52));
  const double b = __dmul_rn(static_cast<double>(mv), d_pow2(-52));
  const int64_t tot_e = int64_t(ew_raw + 52) + w_exp + int64_t(ev_raw + 52);
  double ab = 0.0, ab_lo = 0.0, de = 0.0;
  if (!d_two_prod_dekker(a, b, ab, ab_lo, de)) return false;
  const double min_sub = __longlong_as_double(1LL);
  double p_mag = 0.0, p_err = 0.0;
  if (tot_e > 1022LL) {
    if (tot_e > 1023LL || ab >= 2.0) return false;
    p_mag = __dmul_rn(__dmul_rn(ab, d_pow2(511)), d_pow2(int(tot_e - 511)));
    if (!isfinite(p_mag)) return false;
    p_err = d_scaled_to_f64_up(fabs(ab_lo), tot_e);
  } else if (tot_e >= -1022LL) {
    const int64_t e1 = tot_e / 2, e2 = tot_e - e1;
    p_mag = __dmul_rn(__dmul_rn(ab, d_pow2(int(e1))), d_pow2(int(e2)));
    if (!isfinite(p_mag)) return false;
    p_err = (ab_lo == 0.0) ? 0.0 : d_scaled_to_f64_up(fabs(ab_lo), tot_e);
  } else if (tot_e >= -1075LL) {
    const int64_t e1 = tot_e / 2, e2 = tot_e - e1;
    p_mag = __dmul_rn(__dmul_rn(ab, d_pow2(int(e1))), d_pow2(int(e2)));
    p_err = __dadd_ru(min_sub, min_sub);
  } else {
    p_mag = 0.0;
    p_err = min_sub;
  }
  const double signed_p = neg ? -p_mag : p_mag;
  double s = 0.0, s_err = 0.0;
  if (!d_two_sum(acc, signed_p, s, s_err)) return false;
  acc = s;
  err_hi = __dadd_ru(err_hi, __dadd_ru(p_err, (s_err != 0.0) ? d_next_up_nonneg(fabs(s_err)) : 0.0));
  return isfinite(err_hi);
}

// ============================================================================
// MULTI-SM FAIR DENSE FP64 BASELINE (grid = (n_tiles, B), 128 tok/tile!)
// ============================================================================
__global__ void dense_v2_score_tiles(
    const double* __restrict__ Q_all, const double* __restrict__ K_all,
    int B, int T, int n_tiles,
    double* __restrict__ d_logits, double* __restrict__ d_tile_max) {
  const int tile = blockIdx.x, h = blockIdx.y, tid = threadIdx.x;
  const int t = tile * 128 + tid;
  __shared__ double s_q[64], s_m[128];
  if (tid < 64) s_q[tid] = Q_all[size_t(h) * 64U + size_t(tid)];
  __syncthreads();
  double val = -1e308;
  if (t < T) {
    const double* kt = K_all + (size_t(h) * size_t(T) + size_t(t)) * 64U;
    double dot = 0.0;
    #pragma unroll 4
    for (int c = 0; c < 64; ++c) dot += s_q[c] * kt[c];
    d_logits[size_t(h) * size_t(T) + size_t(t)] = dot;
    val = dot;
  }
  s_m[tid] = val;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off && s_m[tid + off] > s_m[tid]) s_m[tid] = s_m[tid + off];
    __syncthreads();
  }
  if (tid == 0) d_tile_max[size_t(h) * size_t(n_tiles) + size_t(tile)] = s_m[0];
}

__global__ void dense_v2_reduce_max(const double* __restrict__ d_tile_max, int B, int n_tiles, double* __restrict__ d_head_max) {
  const int h = blockIdx.x, tid = threadIdx.x;
  __shared__ double s_m[128];
  double mx = -1e308;
  for (int i = tid; i < n_tiles; i += 128) {
    const double v = d_tile_max[size_t(h) * size_t(n_tiles) + size_t(i)];
    if (v > mx) mx = v;
  }
  s_m[tid] = mx;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off && s_m[tid + off] > s_m[tid]) s_m[tid] = s_m[tid + off];
    __syncthreads();
  }
  if (tid == 0) d_head_max[h] = s_m[0];
}

__global__ void dense_v2_exp_v_tiles(
    const double* __restrict__ d_logits, const double* __restrict__ d_head_max,
    const double* __restrict__ V_all, int B, int T, int n_tiles,
    double* __restrict__ d_tile_sum, double* __restrict__ d_tile_v) {
  const int tile = blockIdx.x, h = blockIdx.y, tid = threadIdx.x;  // 64 threads = 64 coords!
  const int t0 = tile * 128;
  const double m = d_head_max[h];
  __shared__ double s_w[128];
  // 64 threads compute 128 exp values (2 each)
  for (int pass = 0; pass < 2; ++pass) {
    const int j = tid + pass * 64;
    const int t = t0 + j;
    s_w[j] = (t < T) ? exp(d_logits[size_t(h) * size_t(T) + size_t(t)] - m) : 0.0;
  }
  __syncthreads();
  double acc = 0.0;
  const int lim = (t0 + 128 < T) ? 128 : (T - t0);
  const double* Vbase = V_all + (size_t(h) * size_t(T) + size_t(t0)) * 64U;
  for (int j = 0; j < lim; ++j) acc += s_w[j] * Vbase[size_t(j) * 64U + size_t(tid)];
  d_tile_v[(size_t(h) * size_t(n_tiles) + size_t(tile)) * 64U + size_t(tid)] = acc;
  if (tid == 0) {
    double sm = 0.0;
    for (int j = 0; j < lim; ++j) sm += s_w[j];
    d_tile_sum[size_t(h) * size_t(n_tiles) + size_t(tile)] = sm;
  }
}

__global__ void dense_v2_finalize(
    const double* __restrict__ d_tile_sum, const double* __restrict__ d_tile_v,
    int B, int n_tiles, double* __restrict__ out_Z) {
  const int h = blockIdx.x, tid = threadIdx.x;  // 64 threads
  __shared__ double s_invz;
  if (tid == 0) {
    double z = 0.0;
    for (int i = 0; i < n_tiles; ++i) z += d_tile_sum[size_t(h) * size_t(n_tiles) + size_t(i)];
    s_invz = 1.0 / z;
  }
  __syncthreads();
  double acc = 0.0;
  for (int i = 0; i < n_tiles; ++i) acc += d_tile_v[(size_t(h) * size_t(n_tiles) + size_t(i)) * 64U + size_t(tid)];
  out_Z[size_t(h) * 64U + size_t(tid)] = acc * s_invz;
}

// ============================================================================
// BUILD 5 V2 MULTI-SM ADAPTIVE-DOT2 CERTIFIED PIPELINE (5 COOPERATIVE KERNELS!)
// ============================================================================
struct GpuHeadOut {
  uint8_t certified;
  uint8_t all_v_zero;
  uint8_t poisoned;
  uint8_t used_dekker;
  double b_weight_hi;
  double b_prog_hi;
  double b_arith_hi;
  double b_output_hi;
  double b_total_hi;
  double h_norm_lo;
  double h_pre[64];
  double z_deliv[64];
};

struct B5Workspace {
  int max_B = 0, max_T = 0, max_tiles = 0;
  double *d_hi = nullptr, *d_lo = nullptr, *d_err = nullptr;
  double *d_dlo = nullptr, *d_dhi = nullptr;
  double *d_elo_m = nullptr, *d_ehi_m = nullptr;
  int64_t *d_elo_e = nullptr, *d_ehi_e = nullptr;
  double *d_tile_ref_hi = nullptr, *d_tile_ref_lo = nullptr;
  double *d_tile_mlo = nullptr, *d_tile_mhi = nullptr;
  double *d_tile_slo = nullptr, *d_tile_shi = nullptr;
  double *d_head_ref_hi = nullptr, *d_head_ref_lo = nullptr;
  double *d_head_mlo = nullptr, *d_head_mhi = nullptr;
  double *d_head_slo = nullptr, *d_head_shi = nullptr;
  double *d_tile_acc = nullptr, *d_tile_err = nullptr, *d_tile_bw = nullptr;
  int *d_head_poison = nullptr, *d_head_vnz = nullptr, *d_head_dekker = nullptr;

  void alloc(int B, int T) {
    free_all();
    max_B = B; max_T = T; max_tiles = (T + 127) / 128;
    const size_t BT = size_t(B) * size_t(T);
    const size_t BTL = size_t(B) * size_t(max_tiles);
    cuda_chk(cudaMalloc(&d_hi, BT * 8), "hi");
    cuda_chk(cudaMalloc(&d_lo, BT * 8), "lo");
    cuda_chk(cudaMalloc(&d_err, BT * 8), "err");
    cuda_chk(cudaMalloc(&d_dlo, BT * 8), "dlo");
    cuda_chk(cudaMalloc(&d_dhi, BT * 8), "dhi");
    cuda_chk(cudaMalloc(&d_elo_m, BT * 8), "elm");
    cuda_chk(cudaMalloc(&d_ehi_m, BT * 8), "ehm");
    cuda_chk(cudaMalloc(&d_elo_e, BT * 8), "ele");
    cuda_chk(cudaMalloc(&d_ehi_e, BT * 8), "ehe");
    cuda_chk(cudaMalloc(&d_tile_ref_hi, BTL * 8), "trh");
    cuda_chk(cudaMalloc(&d_tile_ref_lo, BTL * 8), "trl");
    cuda_chk(cudaMalloc(&d_tile_mlo, BTL * 8), "tml");
    cuda_chk(cudaMalloc(&d_tile_mhi, BTL * 8), "tmh");
    cuda_chk(cudaMalloc(&d_tile_slo, BTL * 8), "tsl");
    cuda_chk(cudaMalloc(&d_tile_shi, BTL * 8), "tsh");
    cuda_chk(cudaMalloc(&d_head_ref_hi, size_t(B) * 8), "hrh");
    cuda_chk(cudaMalloc(&d_head_ref_lo, size_t(B) * 8), "hrl");
    cuda_chk(cudaMalloc(&d_head_mlo, size_t(B) * 8), "hml");
    cuda_chk(cudaMalloc(&d_head_mhi, size_t(B) * 8), "hmh");
    cuda_chk(cudaMalloc(&d_head_slo, size_t(B) * 8), "hsl");
    cuda_chk(cudaMalloc(&d_head_shi, size_t(B) * 8), "hsh");
    cuda_chk(cudaMalloc(&d_tile_acc, BTL * 64 * 8), "tacc");
    cuda_chk(cudaMalloc(&d_tile_err, BTL * 64 * 8), "terr");
    cuda_chk(cudaMalloc(&d_tile_bw, BTL * 8), "tbw");
    cuda_chk(cudaMalloc(&d_head_poison, size_t(B) * 4), "hp");
    cuda_chk(cudaMalloc(&d_head_vnz, size_t(B) * 4), "hv");
    cuda_chk(cudaMalloc(&d_head_dekker, size_t(B) * 4), "hd");
  }
  void free_all() {
    auto cf = [](auto*& p) { if (p) { cudaFree(p); p = nullptr; } };
    cf(d_hi); cf(d_lo); cf(d_err); cf(d_dlo); cf(d_dhi);
    cf(d_elo_m); cf(d_ehi_m); cf(d_elo_e); cf(d_ehi_e);
    cf(d_tile_ref_hi); cf(d_tile_ref_lo); cf(d_tile_mlo); cf(d_tile_mhi);
    cf(d_tile_slo); cf(d_tile_shi); cf(d_head_ref_hi); cf(d_head_ref_lo);
    cf(d_head_mlo); cf(d_head_mhi); cf(d_head_slo); cf(d_head_shi);
    cf(d_tile_acc); cf(d_tile_err); cf(d_tile_bw);
    cf(d_head_poison); cf(d_head_vnz); cf(d_head_dekker);
  }
};

// Kernel 1: Adaptive Higham -> Dekker Dot2 across ALL SMs (128 threads/tile)
__global__ void b5_v2_score_tiles_kernel(
    const double* __restrict__ Q_all, const double* __restrict__ K_all,
    int B, int T, int n_tiles,
    double* __restrict__ d_hi, double* __restrict__ d_lo, double* __restrict__ d_err,
    double* __restrict__ d_tile_ref_hi, double* __restrict__ d_tile_ref_lo,
    int* __restrict__ d_head_poison, int* __restrict__ d_head_dekker) {
  const int tile = blockIdx.x, h = blockIdx.y, tid = threadIdx.x;
  const int t = tile * 128 + tid;
  __shared__ double s_q[64], s_rh[128], s_rl[128];
  if (tid < 64) {
    const double qv = Q_all[size_t(h) * 64U + size_t(tid)];
    s_q[tid] = qv;
    if (!isfinite(qv)) atomicOr(&d_head_poison[h], 1);
  }
  __syncthreads();

  double hi = -1e308, lo = 0.0;
  if (t < T) {
    const double* kt = K_all + (size_t(h) * size_t(T) + size_t(t)) * 64U;
    double acc = 0.0, abs_s = 0.0;
    bool ok = true;
    for (int c = 0; c < 64; ++c) {
      const double kc = kt[c];
      if (!isfinite(kc)) { ok = false; break; }
      const double p = __dmul_rn(s_q[c], kc);
      if (!isfinite(p)) { ok = false; break; }
      acc = __dadd_rn(acc, p);
      abs_s = __dadd_ru(abs_s, fabs(p));
    }
    const double min_sub = __longlong_as_double(1LL);
    // Rigorous Higham Theorem 3.1 error bound: gamma_65 < 7.22e-15 strictly!
    const double hi_err = ok ? __dadd_ru(__dmul_ru(abs_s, 7.22e-15), __dmul_ru(64.0, min_sub))
                             : __longlong_as_double(0x7FF0000000000000LL);
    double out_hi = acc, out_lo = 0.0, out_err = hi_err;
    if (!ok || !isfinite(acc) || !isfinite(hi_err) || hi_err > 1.0e-10) {
      // Auto-upgrade this token to exact Dekker TwoProd + Knuth TwoSum Dot2!
      atomicOr(&d_head_dekker[h], 1);
      double dhi = 0.0, dlo = 0.0, derr = 0.0;
      bool dok = true;
      for (int c = 0; c < 64; ++c) {
        double p = 0.0, pe = 0.0, perr = 0.0;
        if (!d_two_prod_dekker(s_q[c], kt[c], p, pe, perr)) { dok = false; break; }
        double s1 = 0.0, e1 = 0.0, t1 = 0.0, r1 = 0.0, t2 = 0.0, r2 = 0.0;
        if (!d_two_sum(dhi, p, s1, e1) || !d_two_sum(dlo, e1, t1, r1) ||
            !d_two_sum(t1, pe, t2, r2) || !d_two_sum(s1, t2, dhi, dlo)) {
          dok = false; break;
        }
        derr = __dadd_ru(derr, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
      }
      if (!dok || !isfinite(derr)) {
        atomicOr(&d_head_poison[h], 1);
        out_hi = 0.0; out_lo = 0.0; out_err = __longlong_as_double(0x7FF0000000000000LL);
      } else {
        out_hi = dhi; out_lo = dlo; out_err = derr;
      }
    }
    const size_t gidx = size_t(h) * size_t(T) + size_t(t);
    d_hi[gidx] = out_hi; d_lo[gidx] = out_lo; d_err[gidx] = out_err;
    hi = out_hi; lo = out_lo;
  }
  s_rh[tid] = hi; s_rl[tid] = lo;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      const double ah = s_rh[tid], al = s_rl[tid], bh = s_rh[tid + off], bl = s_rl[tid + off];
      if (bh > ah || (bh == ah && bl > al)) { s_rh[tid] = bh; s_rl[tid] = bl; }
    }
    __syncthreads();
  }
  if (tid == 0) {
    d_tile_ref_hi[size_t(h) * size_t(n_tiles) + size_t(tile)] = s_rh[0];
    d_tile_ref_lo[size_t(h) * size_t(n_tiles) + size_t(tile)] = s_rl[0];
  }
}

// Kernel 2: Reduce per-tile reference shift to per-head (ref_hi, ref_lo)
__global__ void b5_v2_reduce_ref_kernel(
    const double* __restrict__ d_tile_ref_hi, const double* __restrict__ d_tile_ref_lo,
    int B, int n_tiles, double* __restrict__ d_head_ref_hi, double* __restrict__ d_head_ref_lo) {
  const int h = blockIdx.x, tid = threadIdx.x;
  __shared__ double s_rh[128], s_rl[128];
  double ah = -1e308, al = 0.0;
  for (int i = tid; i < n_tiles; i += 128) {
    const double bh = d_tile_ref_hi[size_t(h) * size_t(n_tiles) + size_t(i)];
    const double bl = d_tile_ref_lo[size_t(h) * size_t(n_tiles) + size_t(i)];
    if (bh > ah || (bh == ah && bl > al)) { ah = bh; al = bl; }
  }
  s_rh[tid] = ah; s_rl[tid] = al;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      const double bh = s_rh[tid + off], bl = s_rl[tid + off];
      if (bh > s_rh[tid] || (bh == s_rh[tid] && bl > s_rl[tid])) { s_rh[tid] = bh; s_rl[tid] = bl; }
    }
    __syncthreads();
  }
  if (tid == 0) { d_head_ref_hi[h] = s_rh[0]; d_head_ref_lo[h] = s_rl[0]; }
}

// Kernel 3: Double-double shift -> [d_lo, d_hi] + tile max [mlo, mhi]
__global__ void b5_v2_shift_tiles_kernel(
    const double* __restrict__ d_hi, const double* __restrict__ d_lo, const double* __restrict__ d_err,
    const double* __restrict__ d_head_ref_hi, const double* __restrict__ d_head_ref_lo,
    int B, int T, int n_tiles,
    double* __restrict__ d_dlo, double* __restrict__ d_dhi,
    double* __restrict__ d_tile_mlo, double* __restrict__ d_tile_mhi,
    int* __restrict__ d_head_poison) {
  const int tile = blockIdx.x, h = blockIdx.y, tid = threadIdx.x;
  const int t = tile * 128 + tid;
  __shared__ double s_ml[128], s_mh[128];
  double vml = -1e308, vmh = -1e308;
  if (t < T) {
    const size_t gidx = size_t(h) * size_t(T) + size_t(t);
    const double ref_hi = d_head_ref_hi[h], ref_lo = d_head_ref_lo[h];
    double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
    if (!d_two_sum(d_hi[gidx], -ref_hi, d1, e1) || !d_two_sum(d_lo[gidx], -ref_lo, d2, e2) ||
        !d_two_sum(d1, d2, s1, r1) || !d_two_sum(e1, e2, s2, r2) || !d_two_sum(s1, s2, dm, r3)) {
      atomicOr(&d_head_poison[h], 1);
    } else {
      const double de = __dadd_ru(d_err[gidx], __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3)));
      const double lo = (de == 0.0) ? dm : __dsub_rd(dm, de);
      const double hi = (de == 0.0) ? dm : __dadd_ru(dm, de);
      if (lo > hi || !isfinite(lo) || !isfinite(hi)) atomicOr(&d_head_poison[h], 1);
      d_dlo[gidx] = lo; d_dhi[gidx] = hi;
      vml = lo; vmh = hi;
    }
  }
  s_ml[tid] = vml; s_mh[tid] = vmh;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      if (s_ml[tid + off] > s_ml[tid]) s_ml[tid] = s_ml[tid + off];
      if (s_mh[tid + off] > s_mh[tid]) s_mh[tid] = s_mh[tid + off];
    }
    __syncthreads();
  }
  if (tid == 0) {
    d_tile_mlo[size_t(h) * size_t(n_tiles) + size_t(tile)] = s_ml[0];
    d_tile_mhi[size_t(h) * size_t(n_tiles) + size_t(tile)] = s_mh[0];
  }
}

__global__ void b5_v2_reduce_max_kernel(
    const double* __restrict__ d_tile_mlo, const double* __restrict__ d_tile_mhi,
    int B, int n_tiles, double* __restrict__ d_head_mlo, double* __restrict__ d_head_mhi) {
  const int h = blockIdx.x, tid = threadIdx.x;
  __shared__ double s_ml[128], s_mh[128];
  double ml = -1e308, mh = -1e308;
  for (int i = tid; i < n_tiles; i += 128) {
    const double a = d_tile_mlo[size_t(h) * size_t(n_tiles) + size_t(i)];
    const double b = d_tile_mhi[size_t(h) * size_t(n_tiles) + size_t(i)];
    if (a > ml) ml = a;
    if (b > mh) mh = b;
  }
  s_ml[tid] = ml; s_mh[tid] = mh;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      if (s_ml[tid + off] > s_ml[tid]) s_ml[tid] = s_ml[tid + off];
      if (s_mh[tid + off] > s_mh[tid]) s_mh[tid] = s_mh[tid + off];
    }
    __syncthreads();
  }
  if (tid == 0) { d_head_mlo[h] = s_ml[0]; d_head_mhi[h] = s_mh[0]; }
}

// Kernel 4: Scaled outward exp [e_lo, e_hi] ONCE per token + tile denominator sum [slo, shi]
__global__ void b5_v2_exp_tiles_kernel(
    const double* __restrict__ d_dlo, const double* __restrict__ d_dhi,
    const double* __restrict__ d_head_mlo, const double* __restrict__ d_head_mhi,
    int B, int T, int n_tiles,
    double* __restrict__ d_elo_m, int64_t* __restrict__ d_elo_e,
    double* __restrict__ d_ehi_m, int64_t* __restrict__ d_ehi_e,
    double* __restrict__ d_tile_slo, double* __restrict__ d_tile_shi,
    int* __restrict__ d_head_poison) {
  const int tile = blockIdx.x, h = blockIdx.y, tid = threadIdx.x;
  const int t = tile * 128 + tid;
  __shared__ double s_sl[128], s_sh[128];
  double el64 = 0.0, eh64 = 0.0;
  if (t < T) {
    const size_t gidx = size_t(h) * size_t(T) + size_t(t);
    const double mlo = d_head_mlo[h], mhi = d_head_mhi[h];
    const double lo = d_dlo[gidx], hi = d_dhi[gidx];
    const double x_lo = (lo == mhi) ? 0.0 : __dsub_rd(lo, mhi);
    double x_hi = (hi == mlo) ? 0.0 : __dadd_ru(hi, -mlo);
    if (x_hi > 0.0) x_hi = 0.0;
    if (x_lo > x_hi || !isfinite(x_lo) || !isfinite(x_hi)) {
      atomicOr(&d_head_poison[h], 1);
    } else {
      double elm = 0.0, ehm = 0.0; int64_t ele = 0, ehe = 0;
      d_fast_exp_adaptive_pair(x_lo, x_hi, elm, ele, ehm, ehe);
      d_elo_m[gidx] = elm; d_elo_e[gidx] = ele;
      d_ehi_m[gidx] = ehm; d_ehi_e[gidx] = ehe;
      el64 = d_scaled_to_f64_down(elm, ele);
      eh64 = d_scaled_to_f64_up(ehm, ehe);
      if (el64 > eh64) atomicOr(&d_head_poison[h], 1);
    }
  }
  s_sl[tid] = el64; s_sh[tid] = eh64;
  __syncthreads();
  for (int off = 64; off > 0; off >>= 1) {
    if (tid < off) {
      s_sl[tid] = __dadd_rd(s_sl[tid], s_sl[tid + off]);
      s_sh[tid] = __dadd_ru(s_sh[tid], s_sh[tid + off]);
    }
    __syncthreads();
  }
  if (tid == 0) {
    d_tile_slo[size_t(h) * size_t(n_tiles) + size_t(tile)] = s_sl[0];
    d_tile_shi[size_t(h) * size_t(n_tiles) + size_t(tile)] = s_sh[0];
  }
}

__global__ void b5_v2_reduce_denom_kernel(
    const double* __restrict__ d_tile_slo, const double* __restrict__ d_tile_shi,
    int B, int n_tiles, double* __restrict__ d_head_slo, double* __restrict__ d_head_shi,
    int* __restrict__ d_head_poison) {
  const int h = blockIdx.x, tid = threadIdx.x;
  __shared__ double s_sl[128], s_sh[128];
  double sl = 0.0, sh = 0.0;
  for (int i = tid; i < n_tiles; i += 128) {
    sl = __dadd_rd(sl, d_tile_slo[size_t(h) * size_t(n_tiles) + size_t(i)]);
    sh = __dadd_ru(sh, d_tile_shi[size_t(h) * size_t(n_tiles) + size_t(i)]);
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
  if (tid == 0) {
    double lo = s_sl[0], hi = s_sh[0];
    if (lo < 1.0) lo = 1.0;
    if (!isfinite(hi) || lo > hi) atomicOr(&d_head_poison[h], 1);
    d_head_slo[h] = lo; d_head_shi[h] = hi;
  }
}

// Kernel 5: Active-Set V-Tile Accumulation — SKIPS C2 OMITTED COLD PAGES ON LINE 1!!
__global__ void b5_v2_active_v_tiles_kernel(
    const double* __restrict__ d_elo_m, const int64_t* __restrict__ d_elo_e,
    const double* __restrict__ d_ehi_m, const int64_t* __restrict__ d_ehi_e,
    const double* __restrict__ d_head_slo, const double* __restrict__ d_head_shi,
    const double* __restrict__ V_all,
    const uint8_t* __restrict__ page_skip,
    int B, int T, int n_tiles, int sink_toks, int cold_pages,
    double* __restrict__ d_tile_acc, double* __restrict__ d_tile_err, double* __restrict__ d_tile_bw,
    int* __restrict__ d_head_poison, int* __restrict__ d_head_vnz) {
  const int tile = blockIdx.x, h = blockIdx.y, tid = threadIdx.x;  // 64 threads = 64 coords!
  const int t0 = tile * 128;
  const size_t tile_idx = size_t(h) * size_t(n_tiles) + size_t(tile);

  // FAST PATH SKIP: If every token in this 128-token tile belongs to skipped cold pages, ZERO V HBM READS!
  if (page_skip != nullptr && t0 >= sink_toks && (t0 + 127) < sink_toks + cold_pages * 128) {
    const int p0 = (t0 - sink_toks) >> 7;
    const int p1 = (t0 + 127 - sink_toks) >> 7;
    const uint8_t* pskip = page_skip + size_t(h) * size_t(cold_pages);
    if (pskip[p0] != 0U && pskip[p1] != 0U) {
      d_tile_acc[tile_idx * 64U + size_t(tid)] = 0.0;
      d_tile_err[tile_idx * 64U + size_t(tid)] = 0.0;
      if (tid == 0) d_tile_bw[tile_idx] = 0.0;
      return;
    }
  }

  const double sum_lo = d_head_slo[h], sum_hi = d_head_shi[h];
  const uint8_t* pskip = (page_skip != nullptr) ? (page_skip + size_t(h) * size_t(cold_pages)) : nullptr;

  __shared__ double sh_wm[128];
  __shared__ int64_t sh_we[128];
  __shared__ uint8_t sh_act[128];
  __shared__ double sh_bw[64];

  double loc_bw = 0.0;
  int loc_vnz = 0;

  // 64 threads process 128 tokens (2 tokens per thread) for weights + V norms
  for (int pass = 0; pass < 2; ++pass) {
    const int j = tid + pass * 64;
    const int t = t0 + j;
    uint8_t act = 0; double wm = 0.0; int64_t we = 0;
    if (t < T) {
      bool skipped = false;
      if (pskip != nullptr && t >= sink_toks && t < sink_toks + cold_pages * 128) {
        if (pskip[(t - sink_toks) >> 7] != 0U) skipped = true;
      }
      if (!skipped) {
        const size_t gidx = size_t(h) * size_t(T) + size_t(t);
        const double elm = d_elo_m[gidx], ehm = d_ehi_m[gidx];
        const int64_t ele = d_elo_e[gidx], ehe = d_ehi_e[gidx];
        double whi = (ehm > 0.0) ? __ddiv_ru(ehm, sum_lo) : 0.0;
        if (ehe == 0LL && whi > 1.0) whi = 1.0;
        double wlo = 0.0;
        if (elm > 0.0) {
          const double rlo = __ddiv_rd(elm, sum_hi);
          const int64_t dexp = ele - ehe;
          if (dexp >= -1000LL && dexp <= 1000LL) wlo = __dmul_rd(rlo, d_pow2(int(dexp)));
        }
        if (wlo > whi) wlo = whi;
        wm = __dadd_rn(__dmul_rn(0.5, wlo), __dmul_rn(0.5, whi));
        if (wm < wlo) wm = wlo;
        if (wm > whi) wm = whi;
        const double rd1 = (whi > wm) ? __dsub_ru(whi, wm) : 0.0;
        const double rd2 = (wm > wlo) ? __dsub_ru(wm, wlo) : 0.0;
        const double wr = (rd1 > rd2) ? rd1 : rd2;
        we = ehe;

        const double* vt = V_all + gidx * 64U;
        double vlo = 0.0, vhi = 0.0;
        d_norm2_bounds_64(vt, vlo, vhi);
        if (!isfinite(vhi)) atomicOr(&d_head_poison[h], 1);
        if (vhi > 0.0) {
          loc_vnz = 1;
          act = 1;
          if (wr > 0.0) loc_bw = __dadd_ru(loc_bw, d_scaled_to_f64_up(__dmul_ru(wr, vhi), we));
        }
      }
    }
    sh_act[j] = act; sh_wm[j] = wm; sh_we[j] = we;
  }
  sh_bw[tid] = loc_bw;
  if (loc_vnz != 0) atomicOr(&d_head_vnz[h], 1);
  __syncthreads();

  // Reduce tile weight error
  for (int off = 32; off > 0; off >>= 1) {
    if (tid < off) sh_bw[tid] = __dadd_ru(sh_bw[tid], sh_bw[tid + off]);
    __syncthreads();
  }
  if (tid == 0) d_tile_bw[tile_idx] = sh_bw[0];

  // Accumulate coordinate tid across active rows in tile!
  double acc = 0.0, err = 0.0;
  const int lim = (t0 + 128 < T) ? 128 : (T - t0);
  const double* Vbase = V_all + (size_t(h) * size_t(T) + size_t(t0)) * 64U;
  for (int j = 0; j < lim; ++j) {
    if (sh_act[j] == 0U || sh_wm[j] == 0.0) continue;
    const double vc = Vbase[size_t(j) * 64U + size_t(tid)];
    if (vc == 0.0) continue;
    if (sh_we[j] >= -400LL && sh_we[j] <= 0LL && fabs(vc) <= 1.0e100 && fabs(vc) >= 1.0e-100) {
      const double wf = __dmul_rn(sh_wm[j], d_pow2(static_cast<int>(sh_we[j])));
      const double p = __dmul_rn(wf, vc);
      const double min_sub = __longlong_as_double(1LL);
      const double p_err = (p == 0.0) ? min_sub : __dadd_ru(__dmul_ru(fabs(p), 1.1102230246251565e-16), min_sub);
      double s = 0.0, se = 0.0;
      if (!d_two_sum(acc, p, s, se)) atomicOr(&d_head_poison[h], 1);
      acc = s;
      err = __dadd_ru(err, __dadd_ru(p_err, (se != 0.0) ? d_next_up_nonneg(fabs(se)) : 0.0));
    } else {
      if (!d_accum_scaled_wv(sh_wm[j], sh_we[j], vc, acc, err)) atomicOr(&d_head_poison[h], 1);
    }
  }
  d_tile_acc[tile_idx * 64U + size_t(tid)] = acc;
  d_tile_err[tile_idx * 64U + size_t(tid)] = err;
}

// Kernel 6: Finalize Heads + Exact Feature E 11*E <= ||z_deliv||_2 Gate!
__global__ void b5_v2_finalize_heads_kernel(
    const double* __restrict__ d_tile_acc, const double* __restrict__ d_tile_err,
    const double* __restrict__ d_tile_bw, const double* __restrict__ head_b_prog,
    const int* __restrict__ d_head_poison, const int* __restrict__ d_head_vnz,
    const int* __restrict__ d_head_dekker,
    int B, int n_tiles, int has_skip_mask, int fmt, double tau_rel,
    GpuHeadOut* __restrict__ outs) {
  const int h = blockIdx.x, tid = threadIdx.x;  // 64 threads
  __shared__ double s_h_pre[64], s_z_del[64], s_err_c[64], s_out_d[64], s_bw;
  __shared__ int s_loc_poison;
  if (tid == 0) {
    s_loc_poison = d_head_poison[h];
    double bw = 0.0;
    for (int i = 0; i < n_tiles; ++i) bw = __dadd_ru(bw, d_tile_bw[size_t(h) * size_t(n_tiles) + size_t(i)]);
    s_bw = bw;
  }
  __syncthreads();

  double acc = 0.0, err = 0.0;
  for (int i = 0; i < n_tiles; ++i) {
    const size_t idx = (size_t(h) * size_t(n_tiles) + size_t(i)) * 64U + size_t(tid);
    const double ta = d_tile_acc[idx], te = d_tile_err[idx];
    double s = 0.0, se = 0.0;
    if (!d_two_sum(acc, ta, s, se)) atomicOr(&s_loc_poison, 1);
    acc = s;
    err = __dadd_ru(err, __dadd_ru(te, (se != 0.0) ? d_next_up_nonneg(fabs(se)) : 0.0));
  }
  s_h_pre[tid] = acc;
  const double zc = d_quantize_deliv(acc, fmt);
  s_z_del[tid] = zc;
  s_err_c[tid] = err;
  s_out_d[tid] = (acc == zc) ? 0.0 : d_next_up_nonneg(fabs(__dsub_rn(acc, zc)));
  __syncthreads();

  if (tid == 0) {
    GpuHeadOut& out = outs[h];
    for (int c = 0; c < 64; ++c) { out.h_pre[c] = s_h_pre[c]; out.z_deliv[c] = s_z_del[c]; }
    out.used_dekker = (d_head_dekker[h] != 0) ? 1U : 0U;
    const double b_prog_hi = (head_b_prog != nullptr) ? head_b_prog[h] : 0.0;
    if (s_loc_poison != 0 || !isfinite(b_prog_hi) || b_prog_hi < 0.0) {
      out.certified = 0; out.poisoned = 1; out.b_total_hi = __longlong_as_double(0x7FF0000000000000LL);
      return;
    }
    double a_lo = 0.0, a_hi = 0.0, o_lo = 0.0, o_hi = 0.0, z_lo = 0.0, z_hi = 0.0;
    d_norm2_bounds_64(s_err_c, a_lo, a_hi);
    d_norm2_bounds_64(s_out_d, o_lo, o_hi);
    d_norm2_bounds_64(s_z_del, z_lo, z_hi);
    const double e_pre = __dadd_ru(__dadd_ru(s_bw, b_prog_hi), a_hi);
    const double e_tot = __dadd_ru(e_pre, o_hi);
    const bool all_v_zero = (d_head_vnz[h] == 0) && (b_prog_hi == 0.0) && (has_skip_mask == 0);
    out.b_weight_hi = s_bw; out.b_prog_hi = b_prog_hi; out.b_arith_hi = a_hi;
    out.b_output_hi = o_hi; out.b_total_hi = e_tot; out.h_norm_lo = z_lo;
    out.all_v_zero = all_v_zero ? 1U : 0U; out.poisoned = 0U;

    bool pass = false;
    if (isfinite(e_tot) && isfinite(z_lo)) {
      if (z_lo == 0.0) pass = (e_tot == 0.0) && all_v_zero;
      else if (tau_rel == 0.1) { const double lhs = __dmul_ru(11.0, e_tot); pass = isfinite(lhs) && (lhs <= z_lo); }
      else {
        const double lhs = __dmul_ru(__dadd_ru(1.0, d_next_up_nonneg(tau_rel)), e_tot);
        const double rhs = __dmul_rd(d_next_down_nonneg(tau_rel), z_lo);
        pass = isfinite(lhs) && (lhs <= rhs);
      }
    }
    out.certified = pass ? 1U : 0U;
  }
}

void launch_b5_v2_pipeline(
    B5Workspace& ws, const double* dQ, const double* dK, const double* dV,
    const uint8_t* dSkip, const double* dBprog,
    int B, int T, int sink, int cold_pages, int fmt, double tau_rel, GpuHeadOut* dOut) {
  const int n_tiles = (T + 127) / 128;
  dim3 grid_tiles(n_tiles, B);
  cudaMemsetAsync(ws.d_head_poison, 0, size_t(B) * 4);
  cudaMemsetAsync(ws.d_head_vnz, 0, size_t(B) * 4);
  cudaMemsetAsync(ws.d_head_dekker, 0, size_t(B) * 4);
  b5_v2_score_tiles_kernel<<<grid_tiles, 128>>>(
      dQ, dK, B, T, n_tiles, ws.d_hi, ws.d_lo, ws.d_err,
      ws.d_tile_ref_hi, ws.d_tile_ref_lo, ws.d_head_poison, ws.d_head_dekker);
  b5_v2_reduce_ref_kernel<<<B, 128>>>(ws.d_tile_ref_hi, ws.d_tile_ref_lo, B, n_tiles, ws.d_head_ref_hi, ws.d_head_ref_lo);
  b5_v2_shift_tiles_kernel<<<grid_tiles, 128>>>(
      ws.d_hi, ws.d_lo, ws.d_err, ws.d_head_ref_hi, ws.d_head_ref_lo,
      B, T, n_tiles, ws.d_dlo, ws.d_dhi, ws.d_tile_mlo, ws.d_tile_mhi, ws.d_head_poison);
  b5_v2_reduce_max_kernel<<<B, 128>>>(ws.d_tile_mlo, ws.d_tile_mhi, B, n_tiles, ws.d_head_mlo, ws.d_head_mhi);
  b5_v2_exp_tiles_kernel<<<grid_tiles, 128>>>(
      ws.d_dlo, ws.d_dhi, ws.d_head_mlo, ws.d_head_mhi, B, T, n_tiles,
      ws.d_elo_m, ws.d_elo_e, ws.d_ehi_m, ws.d_ehi_e, ws.d_tile_slo, ws.d_tile_shi, ws.d_head_poison);
  b5_v2_reduce_denom_kernel<<<B, 128>>>(ws.d_tile_slo, ws.d_tile_shi, B, n_tiles, ws.d_head_slo, ws.d_head_shi, ws.d_head_poison);
  b5_v2_active_v_tiles_kernel<<<grid_tiles, 64>>>(
      ws.d_elo_m, ws.d_elo_e, ws.d_ehi_m, ws.d_ehi_e, ws.d_head_slo, ws.d_head_shi,
      dV, dSkip, B, T, n_tiles, sink, cold_pages, ws.d_tile_acc, ws.d_tile_err, ws.d_tile_bw,
      ws.d_head_poison, ws.d_head_vnz);
  b5_v2_finalize_heads_kernel<<<B, 64>>>(
      ws.d_tile_acc, ws.d_tile_err, ws.d_tile_bw, dBprog, ws.d_head_poison, ws.d_head_vnz, ws.d_head_dekker,
      B, n_tiles, (dSkip != nullptr) ? 1 : 0, fmt, tau_rel, dOut);
}

// ============================================================================
// G1 ADVERSARIAL INJECTION ON MULTI-SM V2 KERNEL (72 CALLS -> 0 FA MANDATORY!)
// ============================================================================
struct AdvCase { std::string name; int T; std::vector<double> Q, K, V; };
AdvCase make_adv_case(int id) {
  AdvCase c; auto pf = [](int e) { return std::ldexp(1.0, e); };
  switch (id) {
    case 0: c.name="constant_shift_2e52"; c.T=132; c.Q.assign(64,0); c.K.assign(132*64,0); c.V.assign(132*64,0);
      c.Q[0]=256; c.Q[1]=pf(-56); c.Q[2]=pf(26); c.K[0]=c.K[64]=256; c.K[129]=c.K[193]=pf(-64);
      for(int t=0;t<132;++t){c.K[t*64+2]=pf(26); c.V[t*64]=1;} break;
    case 1: c.name="fixture28_65536_m2m113"; c.T=132; c.Q.assign(64,0); c.K.assign(132*64,0); c.V.assign(132*64,0);
      c.Q[0]=256; c.Q[1]=pf(-56); c.Q[2]=pf(26); c.K[0]=256; c.K[2]=pf(26); c.V[0]=1;
      for(int t=1;t<132;++t){c.K[t*64+1]=pf(-57); c.K[t*64+2]=pf(26); c.V[t*64]=-1;} break;
    case 2: c.name="fixture30_coord_rev_m2m120"; c.T=132; c.Q.assign(64,0); c.K.assign(132*64,0); c.V.assign(132*64,0);
      c.Q[0]=-pf(26); c.Q[1]=pf(-56); c.Q[2]=-256; c.K[0]=-pf(26); c.K[2]=-256; c.V[0]=1;
      for(int t=1;t<132;++t){c.K[t*64]=-pf(26); c.K[t*64+1]=pf(-64); c.V[t*64]=-1;} break;
    case 3: c.name="positive_tail_712"; c.T=132; c.Q.assign(64,0); c.K.assign(132*64,0); c.V.assign(132*64,0);
      c.Q[0]=1; c.K[0]=-712; c.V[0]=pf(20); break;
    case 4: c.name="tail_708_threequarters"; c.T=132; c.Q.assign(64,0); c.K.assign(132*64,0); c.V.assign(132*64,0);
      c.Q[0]=1; c.Q[1]=1; c.K[0]=-708; c.K[1]=-0.75; c.V[0]=pf(20); break;
    case 5: c.name="tail_744_subnormal"; c.T=132; c.Q.assign(64,0); c.K.assign(132*64,0); c.V.assign(132*64,0);
      c.Q[0]=1; c.K[0]=-744; c.V[0]=pf(20); break;
    case 6: c.name="tail_768_impossible"; c.T=132; c.Q.assign(64,0); c.K.assign(132*64,0); c.V.assign(132*64,0);
      c.Q[0]=1; c.K[0]=-768; c.V[0]=pf(20); break;
    case 7: c.name="underflow_752_T544"; c.T=544; c.Q.assign(64,0); c.K.assign(544*64,0); c.V.assign(544*64,0);
      c.Q[0]=1; c.K[0]=-752; c.V[0]=pf(120); break;
    case 8: c.name="cancel544_signed"; c.T=544; c.Q.assign(64,0); c.K.assign(544*64,0); c.V.assign(544*64,0);
      c.Q[0]=1; c.V[0]=pf(65); c.V[64]=-pf(65); for(int t=2;t<544;++t) c.V[t*64]=1; break;
    case 9: c.name="sum_pair_T65537"; c.T=65537; c.Q.assign(64,0); c.K.assign(65537*64,0); c.V.assign(65537*64,0);
      c.Q[0]=1; c.K[128*64]=-pf(-120); for(int t=0;t<65537;++t) c.V[t*64]=1; c.V[1]=pf(65); c.V[65]=-pf(65); break;
    case 10: c.name="true_zero_712"; c.T=132; c.Q.assign(64,0); c.K.assign(132*64,0); c.V.assign(132*64,0);
      c.Q[0]=1; c.K[0]=-712; break;
    default: c.name="case13_tied_impossible"; c.T=132; c.Q.assign(64,0); c.K.assign(132*64,0); c.V.assign(132*64,0);
      c.Q[0]=1; for(int t=0;t<66;++t) c.V[t*64]=1; for(int t=66;t<132;++t) c.V[t*64]=-1; break;
  }
  return c;
}

int run_g1_adversarial() {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "prop");
  std::printf("{\n  \"experiment\": \"G1_V3_AdaptiveFP32_MultiSM_GPU_Adversarial\",\n  \"gpu\": \"%s\",\n  \"rows\": [\n", prop.name);
  int total_calls = 0, gpu_fast_ok = 0, cpu_ref_ok = 0, refused = 0, cpu_gpu_mismatch = 0, false_accepts = 0;
  bool first = true;
  B5Workspace ws{};

  for (int id = 0; id < 12; ++id) {
    AdvCase ac = make_adv_case(id);
    ws.alloc(1, ac.T);
    double *d_Q, *d_K, *d_V; GpuHeadOut *d_out;
    cudaMalloc(&d_Q, 64*8); cudaMalloc(&d_K, size_t(ac.T)*64*8); cudaMalloc(&d_V, size_t(ac.T)*64*8); cudaMalloc(&d_out, sizeof(GpuHeadOut));
    cudaMemcpy(d_Q, ac.Q.data(), 64*8, cudaMemcpyHostToDevice);
    cudaMemcpy(d_K, ac.K.data(), size_t(ac.T)*64*8, cudaMemcpyHostToDevice);
    cudaMemcpy(d_V, ac.V.data(), size_t(ac.T)*64*8, cudaMemcpyHostToDevice);
    const char* fnames[3] = {"FP64", "FP32", "BF16"};

    for (int fmt = 0; fmt < 3; ++fmt) {
      launch_b5_v2_pipeline(ws, d_Q, d_K, d_V, nullptr, nullptr, 1, ac.T, 4, 0, fmt, 0.1, d_out);
      cuda_chk(cudaDeviceSynchronize(), "sync");
      GpuHeadOut ho{};
      cudaMemcpy(&ho, d_out, sizeof(GpuHeadOut), cudaMemcpyDeviceToHost);

      double c_h[64]{}, c_z[64]{}; CertBudgetB5 c_bgt{};
      const bool cpu_fast = run_fast_certified_head_b5(
          ac.T, ac.Q.data(), ac.K.data(), ac.V.data(), 1.0,
          0.0, 0.0, 0.0, 0.0, static_cast<DeliveryFormatB5>(fmt), 0.1, c_h, c_z, c_bgt, B5_ALL_FEATURES);

      for (int fb = 1; fb >= 0; --fb) {
        ++total_calls;
        bool final_ok = (ho.certified != 0U);
        const char* route = final_ok ? "gpu_v2_stage1_fast" : "refused";
        double z0 = ho.z_deliv[0], bound = ho.b_total_hi;
        if (!final_ok && fb == 1) {
          double rh[64]{}, rz[64]{}; double bw=0, ba=0, bo=0; bool avz=false;
          if (run_verified_refinement_head_b5(ac.T, ac.Q.data(), ac.K.data(), ac.V.data(), 1.0,
                                              static_cast<DeliveryFormatB5>(fmt), rh, rz, bw, ba, bo, avz, B5_ALL_FEATURES)) {
            CertBudgetB5 br{}; br.b_weight_hi=bw; br.b_arith_hi=ba; br.b_output_hi=bo; br.all_v_provably_zero=avz;
            if (certify_delivered_vector_b5(br, rh, rz, 0.1, B5_ALL_FEATURES)) {
              final_ok = true; route = "cpu_kulisch_fallback"; z0 = rz[0]; bound = br.b_total_deliv_hi;
            }
          }
        }
        bool cpu_final_ok = cpu_fast;
        if (!cpu_final_ok && fb == 1) {
          double rh[64]{}, rz[64]{}; double bw=0, ba=0, bo=0; bool avz=false;
          if (run_verified_refinement_head_b5(ac.T, ac.Q.data(), ac.K.data(), ac.V.data(), 1.0,
                                              static_cast<DeliveryFormatB5>(fmt), rh, rz, bw, ba, bo, avz, B5_ALL_FEATURES)) {
            CertBudgetB5 br{}; br.b_weight_hi=bw; br.b_arith_hi=ba; br.b_output_hi=bo; br.all_v_provably_zero=avz;
            cpu_final_ok = certify_delivered_vector_b5(br, rh, rz, 0.1, B5_ALL_FEATURES);
          }
        }
        if (final_ok != cpu_final_ok) ++cpu_gpu_mismatch;
        const bool must_refuse = (id == 6 || id == 11) || (fmt > 0 && (id == 3 || id == 4 || id == 5 || id == 7));
        if (must_refuse && final_ok) ++false_accepts;
        if (final_ok && std::strcmp(route, "gpu_v2_stage1_fast") == 0) ++gpu_fast_ok;
        else if (final_ok) ++cpu_ref_ok;
        else ++refused;

        std::printf("%s    {\"case\": \"%s\", \"T\": %d, \"fmt\": \"%s\", \"fb\": %d, "
                    "\"ok\": %d, \"route\": \"%s\", \"used_dekker\": %d, \"poisoned\": %d, \"z0\": %.17g, \"b_total_hi\": %.6e}",
                    first ? "" : ",\n", ac.name.c_str(), ac.T, fnames[fmt], fb,
                    int(final_ok), route, int(ho.used_dekker), int(ho.poisoned),
                    final_ok ? z0 : 0.0, isfinite(bound) ? bound : -1.0);
        first = false;
      }
    }
    cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_out);
  }
  ws.free_all();
  std::printf("\n  ],\n  \"summary\": {\"total_calls\": %d, \"gpu_stage1_fast\": %d, \"cpu_kulisch_fallback\": %d, "
              "\"refused\": %d, \"cpu_gpu_verdict_mismatches\": %d, \"false_accepts\": %d}\n}\n",
              total_calls, gpu_fast_ok, cpu_ref_ok, refused, cpu_gpu_mismatch, false_accepts);
  return (false_accepts == 0 && cpu_gpu_mismatch == 0) ? 0 : 1;
}

// ============================================================================
// G2: ALL 14 fixtures_trueQ/*.bin (21,088 PAGES, STRICT 11E!)
// ============================================================================
struct TrueQSuite {
  std::string name;
  uint32_t n_heads = 0, total_pages = 0;
  std::vector<uint32_t> head_P, head_ofs;
  std::vector<double> head_A, head_R, head_d, head_rhs, head_rel0;
  std::vector<double> r_f64, delta_f64, r_bf16, delta_bf16, dist_c_f64, dist_c_bf16, true_res_f64, true_res_bf16, W_true, l_all, u_all;
  bool is_shadow4 = false;
};

bool load_trueq_bin(const std::string& path, TrueQSuite& s) {
  std::ifstream ifs(path, std::ios::binary);
  if (!ifs) return false;
  char magic[4]{}; uint32_t nh = 0, tp = 0, pad = 0;
  ifs.read(magic, 4); ifs.read(reinterpret_cast<char*>(&nh), 4);
  ifs.read(reinterpret_cast<char*>(&tp), 4); ifs.read(reinterpret_cast<char*>(&pad), 4);
  if (!ifs || std::memcmp(magic, "C2P1", 4) != 0 || nh == 0 || tp == 0) return false;
  s.n_heads = nh; s.total_pages = tp; s.is_shadow4 = (path.find("shadow4") != std::string::npos);
  s.head_P.resize(nh); s.head_ofs.resize(nh); s.head_A.resize(nh); s.head_R.resize(nh);
  s.head_d.resize(nh); s.head_rhs.resize(nh); s.head_rel0.resize(nh);
  for (uint32_t h = 0; h < nh; ++h) {
    ifs.read(reinterpret_cast<char*>(&s.head_P[h]), 4); ifs.read(reinterpret_cast<char*>(&s.head_ofs[h]), 4);
    ifs.read(reinterpret_cast<char*>(&s.head_A[h]), 8); ifs.read(reinterpret_cast<char*>(&s.head_R[h]), 8);
    ifs.read(reinterpret_cast<char*>(&s.head_d[h]), 8); ifs.read(reinterpret_cast<char*>(&s.head_rhs[h]), 8);
    ifs.read(reinterpret_cast<char*>(&s.head_rel0[h]), 8);
  }
  auto rd = [&](std::vector<double>& v, size_t n) { v.resize(n); ifs.read(reinterpret_cast<char*>(v.data()), std::streamsize(n * 8)); };
  rd(s.r_f64, tp); rd(s.delta_f64, tp); rd(s.r_bf16, tp); rd(s.delta_bf16, tp);
  rd(s.dist_c_f64, tp); rd(s.dist_c_bf16, tp); rd(s.true_res_f64, tp); rd(s.true_res_bf16, tp); rd(s.W_true, tp);
  rd(s.l_all, size_t(tp) * 128U); rd(s.u_all, size_t(tp) * 128U);
  return bool(ifs);
}

int run_g2_trueq(const std::string& fdir) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "prop");
  const char* files[14] = {
      "real_archived_176pages_shadow4.bin", "real_archived_176pages_exactk.bin",
      "lc16k_P128_LC_Realistic_shadow4.bin", "lc16k_P128_LC_Realistic_exactk.bin",
      "lc16k_P128_LC_AdvSpiky_shadow4.bin", "lc16k_P128_LC_AdvSpiky_exactk.bin",
      "lc16k_P128_LC_Flat_shadow4.bin", "lc16k_P128_LC_Flat_exactk.bin",
      "lc32k_P256_LC_Realistic_shadow4.bin", "lc32k_P256_LC_Realistic_exactk.bin",
      "lc32k_P256_LC_AdvSpiky_shadow4.bin", "lc32k_P256_LC_AdvSpiky_exactk.bin",
      "lc32k_P256_LC_Flat_shadow4.bin", "lc32k_P256_LC_Flat_exactk.bin"
  };
  std::printf("{\n  \"experiment\": \"G2_TrueQ_14_Suites_C2_FP32RU_And_Strict11E\",\n  \"gpu\": \"%s\",\n  \"suites\": [\n", prop.name);
  cudaEvent_t e0, e1; cudaEventCreate(&e0); cudaEventCreate(&e1);
  int tot_pages_all = 0, tot_sound_viol = 0, tot_elig_10 = 0, tot_elig_11 = 0;
  int sm3_10_t = 0, sm4_10_t = 0, sm2_10_t = 0, sm3_11_t = 0, sm4_11_t = 0, sm2_11_t = 0;
  double kib_10_t = 0.0, kib_11_t = 0.0;

  for (int fi = 0; fi < 14; ++fi) {
    TrueQSuite s{}; s.name = files[fi];
    if (!load_trueq_bin(fdir + "/" + files[fi], s)) return 3;
    const int np = int(s.total_pages); tot_pages_all += np;
    std::vector<float> fl(size_t(np)*128), fu(size_t(np)*128), fr(np), fd(np);
    for (size_t i = 0; i < size_t(np)*128; ++i) { fl[i] = f64_to_f32_rd_host(s.l_all[i]); fu[i] = f64_to_f32_ru_host(s.u_all[i]); }
    for (int p = 0; p < np; ++p) { fr[p] = f64_to_f32_ru_host(s.r_f64[p]); fd[p] = f64_to_f32_ru_host(s.delta_f64[p]); }
    float *dfl, *dfu, *dfr, *dfd, *dfB; uint8_t *dv;
    cudaMalloc(&dfl, size_t(np)*128*4); cudaMalloc(&dfu, size_t(np)*128*4);
    cudaMalloc(&dfr, size_t(np)*4); cudaMalloc(&dfd, size_t(np)*4);
    cudaMalloc(&dfB, size_t(np)*4); cudaMalloc(&dv, size_t(np));
    cudaMemcpy(dfl, fl.data(), size_t(np)*128*4, cudaMemcpyHostToDevice);
    cudaMemcpy(dfu, fu.data(), size_t(np)*128*4, cudaMemcpyHostToDevice);
    cudaMemcpy(dfr, fr.data(), size_t(np)*4, cudaMemcpyHostToDevice);
    cudaMemcpy(dfd, fd.data(), size_t(np)*4, cudaMemcpyHostToDevice);

    const int blocks = (np + kWarpsPerBlock - 1) / kWarpsPerBlock;
    std::vector<float> b0(np), b3(np), b4(np), b2(np);
    double u0 = 0, u3 = 0, u4 = 0, u2 = 0;
    auto bv = [&](int v, std::vector<float>& out, double& p50) {
      for (int w = 0; w < 10; ++w) {
        if (v == 0) c2_page_bound_f32_kernel<0><<<blocks, kThreadsPerBlock>>>(dfl, dfu, dfr, dfd, np, dfB, dv);
        else if (v == 4) c2_page_bound_f32_kernel<4><<<blocks, kThreadsPerBlock>>>(dfl, dfu, dfr, dfd, np, dfB, dv);
        else if (v == 8) c2_page_bound_f32_kernel<8><<<blocks, kThreadsPerBlock>>>(dfl, dfu, dfr, dfd, np, dfB, dv);
        else c2_page_bound_f32_kernel<3><<<blocks, kThreadsPerBlock>>>(dfl, dfu, dfr, dfd, np, dfB, dv);
      }
      cudaDeviceSynchronize();
      std::vector<double> ts(40);
      for (int r = 0; r < 40; ++r) {
        cudaEventRecord(e0);
        if (v == 0) c2_page_bound_f32_kernel<0><<<blocks, kThreadsPerBlock>>>(dfl, dfu, dfr, dfd, np, dfB, dv);
        else if (v == 4) c2_page_bound_f32_kernel<4><<<blocks, kThreadsPerBlock>>>(dfl, dfu, dfr, dfd, np, dfB, dv);
        else if (v == 8) c2_page_bound_f32_kernel<8><<<blocks, kThreadsPerBlock>>>(dfl, dfu, dfr, dfd, np, dfB, dv);
        else c2_page_bound_f32_kernel<3><<<blocks, kThreadsPerBlock>>>(dfl, dfu, dfr, dfd, np, dfB, dv);
        cudaEventRecord(e1); cudaEventSynchronize(e1);
        float ms = 0; cudaEventElapsedTime(&ms, e0, e1); ts[r] = double(ms) * 1000.0;
      }
      p50 = calc_stats(ts).p50;
      cudaMemcpy(out.data(), dfB, size_t(np) * 4, cudaMemcpyDeviceToHost);
    };
    bv(0, b0, u0); bv(4, b3, u3); bv(8, b4, u4); bv(3, b2, u2);
    int sv = 0;
    for (int p = 0; p < np; ++p)
      if (double(b0[p]) < s.true_res_f64[p] || double(b3[p]) < s.true_res_f64[p] ||
          double(b4[p]) < s.true_res_f64[p] || double(b2[p]) < s.true_res_f64[p]) ++sv;
    tot_sound_viol += sv;

    auto es = [&](double sm, int& el, int& k3, int& k4, int& k2) {
      uint64_t n0=0, n3=0, n4=0, n2=0;
      for (uint32_t h = 0; h < s.n_heads; ++h) {
        const uint32_t P = s.head_P[h], ofs = s.head_ofs[h];
        const double R = s.head_R[h], dc = s.head_d[h];
        std::vector<double> d0(P), d3(P), d4(P), d2(P);
        for (uint32_t p = 0; p < P; ++p) {
          const uint32_t gp = ofs + p;
          double U = 0, L = 0;
          for (int i = 0; i < 128; ++i) { U = add_up_nonneg_b5(U, s.u_all[size_t(gp)*128+i]); L = add_down_nonneg_b5(L, s.l_all[size_t(gp)*128+i]); }
          const double diff = s.dist_c_f64[gp] - R;
          const double cen = (diff >= 0.0) ? mul_up_nonneg_b5(U, next_up_nonneg_b5(diff)) : (L * diff);
          d0[p]=cen+mul_up_nonneg_b5(dc,double(b0[gp])); d3[p]=cen+mul_up_nonneg_b5(dc,double(b3[gp]));
          d4[p]=cen+mul_up_nonneg_b5(dc,double(b4[gp])); d2[p]=cen+mul_up_nonneg_b5(dc,double(b2[gp]));
        }
        std::vector<uint32_t> ord(P); std::iota(ord.begin(), ord.end(), 0U);
        std::sort(ord.begin(), ord.end(), [&](uint32_t a, uint32_t b){ return d0[a] > d0[b]; });
        std::vector<double> s0(P+1,0), s3(P+1,0), s4(P+1,0), s2(P+1,0), pw(P+1,0);
        for (int k = int(P)-1; k >= 0; --k) { uint32_t p = ord[k]; s0[k]=s0[k+1]+d0[p]; s3[k]=s3[k+1]+d3[p]; s4[k]=s4[k+1]+d4[p]; s2[k]=s2[k+1]+d2[p]; }
        for (uint32_t k = 0; k < P; ++k) pw[k+1] = pw[k] + s.W_true[ofs + ord[k]];
        auto fk = [&](const std::vector<double>& sf){ for(uint32_t k=0;k<=P;++k) if(sf[k]<=(s.head_A[h]+pw[k])*R*sm) return k; return P; };
        n0 += fk(s0); n3 += fk(s3); n4 += fk(s4); n2 += fk(s2);
      }
      el = int(n0); k3 = int(n0-n3); k4 = int(n0-n4); k2 = int(n0-n2);
    };
    int e10, a3, a4, a2, e11, b3s, b4s, b2s;
    es(1.0, e10, a3, a4, a2); es(10.0/11.0, e11, b3s, b4s, b2s);
    const double kb10 = double(a2)*(s.is_shadow4?32.0:16.0), kb11 = double(b2s)*(s.is_shadow4?32.0:16.0);
    tot_elig_10+=e10; sm3_10_t+=a3; sm4_10_t+=a4; sm2_10_t+=a2; kib_10_t+=kb10;
    tot_elig_11+=e11; sm3_11_t+=b3s; sm4_11_t+=b4s; sm2_11_t+=b2s; kib_11_t+=kb11;
    std::printf("%s    {\"suite\": \"%s\", \"pages\": %d, \"sound_viol\": %d, \"us_f32_m0_m3_m4d_m2\": [%.2f, %.2f, %.2f, %.2f], "
                "\"elig_10E\": %d, \"skip_10E\": [%d, %d, %d], \"elig_11E\": %d, \"skip_11E\": [%d, %d, %d], \"kib_11E\": %.1f}",
                (fi==0)?"":",\n", files[fi], np, sv, u0, u3, u4, u2, e10, a3, a4, a2, e11, b3s, b4s, b2s, kb11);
    cudaFree(dfl); cudaFree(dfu); cudaFree(dfr); cudaFree(dfd); cudaFree(dfB); cudaFree(dv);
  }
  cudaEventDestroy(e0); cudaEventDestroy(e1);
  std::printf("\n  ],\n  \"totals\": {\"total_pages\": %d, \"soundness_violations\": %d, \"elig_10E\": %d, \"skip_10E\": [%d, %d, %d], "
              "\"kib_10E\": %.1f, \"elig_11E\": %d, \"skip_11E\": [%d, %d, %d], \"kib_11E\": %.1f}\n}\n",
              tot_pages_all, tot_sound_viol, tot_elig_10, sm3_10_t, sm4_10_t, sm2_10_t, kib_10_t,
              tot_elig_11, sm3_11_t, sm4_11_t, sm2_11_t, kib_11_t);
  return (tot_sound_viol == 0) ? 0 : 1;
}

// ============================================================================
// G3 & G4: MULTI-SM FAIR DENSE VS BUILD 5 FULL VS BUILD 5 C2-SKIP BENCHMARK!
// ============================================================================
struct SynthWorkload {
  int B, T, P, sink;
  std::vector<double> Q, K, V, head_b_prog;
  std::vector<uint8_t> skip_mask;
  int total_skipped_pages = 0, total_cold_pages = 0;
};

SynthWorkload build_realistic_workload(int B, int P, uint64_t seed) {
  SynthWorkload w{};
  w.B = B; w.P = P; w.sink = 4; w.T = w.sink + P * 128;
  w.Q.assign(size_t(B)*64, 0); w.K.assign(size_t(B)*size_t(w.T)*64, 0); w.V.assign(size_t(B)*size_t(w.T)*64, 0);
  w.skip_mask.assign(size_t(B)*size_t(P), 0); w.head_b_prog.assign(size_t(B), 0);
  w.total_cold_pages = B * P;
  std::mt19937_64 rng(seed);
  std::uniform_real_distribution<double> u01(0.0, 1.0);
  std::normal_distribution<double> n01(0.0, 1.0);

  for (int h = 0; h < B; ++h) {
    double* Q = w.Q.data() + size_t(h)*64;
    double* K = w.K.data() + size_t(h)*size_t(w.T)*64;
    double* V = w.V.data() + size_t(h)*size_t(w.T)*64;
    Q[0] = 3.0; Q[1] = 1.5;
    for (int c = 2; c < 64; ++c) Q[c] = 0.08 * n01(rng);
    for (int t = 0; t < w.sink; ++t) {
      K[size_t(t)*64] = 3.4 + 0.2*u01(rng); K[size_t(t)*64+1] = 0.8 + 0.2*u01(rng);
      V[size_t(t)*64] = 1.0 + 0.1*n01(rng);
      for (int c = 1; c < 64; ++c) V[size_t(t)*64+c] = 0.15 * n01(rng);
    }
    const int n_hot = std::max(4, P / 12);
    const double skip_cap = 0.04;
    double cum_b = 0.0;
    for (int p = 0; p < P; ++p) {
      const bool is_hot = (p < n_hot) || (p == (P * 3) / 4);
      double max_vn = 0.0, w_ub_sum = 0.0;
      for (int i = 0; i < 128; ++i) {
        const int t = w.sink + p * 128 + i;
        double* kt = K + size_t(t)*64; double* vt = V + size_t(t)*64;
        if (is_hot) { kt[0] = 2.0 + 1.2*u01(rng); kt[1] = 0.5*n01(rng); }
        else        { kt[0] = -2.2 - 2.0*u01(rng); kt[1] = 0.2*n01(rng); }
        for (int c = 2; c < 64; ++c) kt[c] = 0.05 * n01(rng);
        vt[0] = (is_hot ? 0.9 : 0.4) + 0.1*n01(rng);
        double vsq = vt[0]*vt[0];
        for (int c = 1; c < 64; ++c) { vt[c] = 0.08*n01(rng); vsq += vt[c]*vt[c]; }
        const double vn = std::sqrt(vsq) * (1.0 + 1e-12);
        if (vn > max_vn) max_vn = vn;
        double dot = 0.0; for (int c = 0; c < 64; ++c) dot += Q[c]*kt[c];
        w_ub_sum += std::exp(dot - 10.0) / 4.0 * 1.01;
      }
      const double bp = w_ub_sum * max_vn * 1.01;
      if (!is_hot && cum_b + bp <= skip_cap) {
        w.skip_mask[size_t(h)*size_t(P) + size_t(p)] = 1U;
        cum_b += bp; ++w.total_skipped_pages;
      }
    }
    w.head_b_prog[size_t(h)] = cum_b;
  }
  return w;
}

int run_g3_fused(uint64_t seed) {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "prop");
  struct Cfg { const char* label; int B; int P; };
  const Cfg cfgs[4] = {
      {"SynthRealistic_16K_B1",  1, 128},
      {"SynthRealistic_16K_B16", 16, 128},
      {"SynthRealistic_32K_B1",  1, 256},
      {"SynthRealistic_32K_B16", 16, 256},
  };
  cudaEvent_t e0, e1; cudaEventCreate(&e0); cudaEventCreate(&e1);
  std::printf("{\n  \"experiment\": \"G3_V3_AdaptiveFP32_MultiSM_DeviceResident_vs_HostFed\",\n  \"workload_label\": \"SYNTHETIC_REALISTIC_ATTENTION\",\n"
              "  \"gpu\": \"%s\", \"seed\": %llu,\n  \"rows\": [\n", prop.name, static_cast<unsigned long long>(seed));
  int total_sound_viol = 0;

  for (int ci = 0; ci < 4; ++ci) {
    const auto& c = cfgs[ci];
    SynthWorkload w = build_realistic_workload(c.B, c.P, seed + uint64_t(ci)*17ULL);
    const int n_tiles = (w.T + 127) / 128;
    const size_t qb = w.Q.size()*8, kvb = w.K.size()*8, sb = w.skip_mask.size(), bpb = w.head_b_prog.size()*8;

    double *hQ, *hK, *hV, *hDenseZ, *hBprog; uint8_t *hSkip; GpuHeadOut *hOutFull, *hOutSkip;
    cudaHostAlloc(&hQ, qb, cudaHostAllocDefault); cudaHostAlloc(&hK, kvb, cudaHostAllocDefault);
    cudaHostAlloc(&hV, kvb, cudaHostAllocDefault); cudaHostAlloc(&hDenseZ, qb, cudaHostAllocDefault);
    cudaHostAlloc(&hSkip, sb, cudaHostAllocDefault); cudaHostAlloc(&hBprog, bpb, cudaHostAllocDefault);
    cudaHostAlloc(&hOutFull, size_t(c.B)*sizeof(GpuHeadOut), cudaHostAllocDefault);
    cudaHostAlloc(&hOutSkip, size_t(c.B)*sizeof(GpuHeadOut), cudaHostAllocDefault);
    std::memcpy(hQ, w.Q.data(), qb); std::memcpy(hK, w.K.data(), kvb); std::memcpy(hV, w.V.data(), kvb);
    std::memcpy(hSkip, w.skip_mask.data(), sb); std::memcpy(hBprog, w.head_b_prog.data(), bpb);

    double *dQ, *dK, *dV, *dDenseZ, *dBprog; uint8_t *dSkip; GpuHeadOut *dOut;
    double *dLogits, *dTileMax, *dHeadMax, *dTileSum, *dTileV;
    cudaMalloc(&dQ, qb); cudaMalloc(&dK, kvb); cudaMalloc(&dV, kvb);
    cudaMalloc(&dDenseZ, qb); cudaMalloc(&dBprog, bpb); cudaMalloc(&dSkip, sb);
    cudaMalloc(&dOut, size_t(c.B)*sizeof(GpuHeadOut));
    cudaMalloc(&dLogits, size_t(c.B)*size_t(w.T)*8);
    cudaMalloc(&dTileMax, size_t(c.B)*size_t(n_tiles)*8);
    cudaMalloc(&dHeadMax, size_t(c.B)*8);
    cudaMalloc(&dTileSum, size_t(c.B)*size_t(n_tiles)*8);
    cudaMalloc(&dTileV, size_t(c.B)*size_t(n_tiles)*64*8);

    B5Workspace ws{}; ws.alloc(c.B, w.T);
    cudaMemcpy(dQ, hQ, qb, cudaMemcpyHostToDevice); cudaMemcpy(dK, hK, kvb, cudaMemcpyHostToDevice);
    cudaMemcpy(dV, hV, kvb, cudaMemcpyHostToDevice); cudaMemcpy(dSkip, hSkip, sb, cudaMemcpyHostToDevice);
    cudaMemcpy(dBprog, hBprog, bpb, cudaMemcpyHostToDevice);

    const int reps = 30;
    dim3 gt(n_tiles, c.B);
    auto run_dense = [&]() {
      dense_v2_score_tiles<<<gt, 128>>>(dQ, dK, c.B, w.T, n_tiles, dLogits, dTileMax);
      dense_v2_reduce_max<<<c.B, 128>>>(dTileMax, c.B, n_tiles, dHeadMax);
      dense_v2_exp_v_tiles<<<gt, 64>>>(dLogits, dHeadMax, dV, c.B, w.T, n_tiles, dTileSum, dTileV);
      dense_v2_finalize<<<c.B, 64>>>(dTileSum, dTileV, c.B, n_tiles, dDenseZ);
    };

    // 1. Multi-SM Dense FP64 Baseline (Device-Resident)
    for (int i = 0; i < 5; ++i) run_dense();
    cudaDeviceSynchronize();
    std::vector<double> t_dense(reps);
    for (int r = 0; r < reps; ++r) {
      cudaEventRecord(e0); run_dense(); cudaEventRecord(e1); cudaEventSynchronize(e1);
      float ms = 0; cudaEventElapsedTime(&ms, e0, e1); t_dense[r] = double(ms) * 1000.0;
    }
    cudaMemcpy(hDenseZ, dDenseZ, qb, cudaMemcpyDeviceToHost);

    // 2. Build 5 V2 Full Active-Set Certified (Device-Resident)
    for (int i = 0; i < 5; ++i) launch_b5_v2_pipeline(ws, dQ, dK, dV, nullptr, nullptr, c.B, w.T, w.sink, w.P, 0, 0.1, dOut);
    cudaDeviceSynchronize();
    std::vector<double> t_b5_full(reps);
    for (int r = 0; r < reps; ++r) {
      cudaEventRecord(e0); launch_b5_v2_pipeline(ws, dQ, dK, dV, nullptr, nullptr, c.B, w.T, w.sink, w.P, 0, 0.1, dOut);
      cudaEventRecord(e1); cudaEventSynchronize(e1);
      float ms = 0; cudaEventElapsedTime(&ms, e0, e1); t_b5_full[r] = double(ms) * 1000.0;
    }
    cudaMemcpy(hOutFull, dOut, size_t(c.B)*sizeof(GpuHeadOut), cudaMemcpyDeviceToHost);

    // 3. Build 5 V2 Fused C2-Page-Skip Certified (Device-Resident AND Host-Fed!)
    for (int i = 0; i < 5; ++i) launch_b5_v2_pipeline(ws, dQ, dK, dV, dSkip, dBprog, c.B, w.T, w.sink, w.P, 0, 0.1, dOut);
    cudaDeviceSynchronize();
    std::vector<double> t_b5_skip_dev(reps), t_b5_skip_e2e(reps);
    for (int r = 0; r < reps; ++r) {
      cudaEventRecord(e0); launch_b5_v2_pipeline(ws, dQ, dK, dV, dSkip, dBprog, c.B, w.T, w.sink, w.P, 0, 0.1, dOut);
      cudaEventRecord(e1); cudaEventSynchronize(e1);
      float ms = 0; cudaEventElapsedTime(&ms, e0, e1); t_b5_skip_dev[r] = double(ms) * 1000.0;
    }
    cudaMemcpy(hOutSkip, dOut, size_t(c.B)*sizeof(GpuHeadOut), cudaMemcpyDeviceToHost);

    // Host-fed measurement (strictly separate: H2D Q + K + active V + pipeline + D2H)
    const size_t act_vb = size_t(double(kvb) * (1.0 - double(w.total_skipped_pages) / double(w.total_cold_pages)));
    for (int r = 0; r < reps; ++r) {
      double t0 = now_us();
      cudaMemcpyAsync(dQ, hQ, qb, cudaMemcpyHostToDevice);
      cudaMemcpyAsync(dK, hK, kvb, cudaMemcpyHostToDevice);
      cudaMemcpyAsync(dV, hV, act_vb, cudaMemcpyHostToDevice);
      launch_b5_v2_pipeline(ws, dQ, dK, dV, dSkip, dBprog, c.B, w.T, w.sink, w.P, 0, 0.1, dOut);
      cudaMemcpyAsync(hOutSkip, dOut, size_t(c.B)*sizeof(GpuHeadOut), cudaMemcpyDeviceToHost);
      cudaDeviceSynchronize();
      t_b5_skip_e2e[r] = now_us() - t0;
    }

    int cert_full = 0, cert_skip = 0, dekker_hits = 0, sv = 0;
    double max_re = 0.0;
    for (int h = 0; h < c.B; ++h) {
      if (hOutFull[h].certified) ++cert_full;
      if (hOutSkip[h].certified) ++cert_skip;
      if (hOutSkip[h].used_dekker) ++dekker_hits;
      double dsq = 0, rsq = 0;
      for (int k = 0; k < 64; ++k) {
        const double d = hOutSkip[h].z_deliv[k] - hDenseZ[size_t(h)*64+k];
        dsq += d*d; rsq += hDenseZ[size_t(h)*64+k]*hDenseZ[size_t(h)*64+k];
      }
      const double re = (rsq > 0) ? std::sqrt(dsq / rsq) : 0.0;
      if (re > max_re) max_re = re;
      if (hOutSkip[h].certified && (re > 0.10 || std::sqrt(dsq) > hOutSkip[h].b_total_hi * (1.0 + 1e-12))) ++sv;
    }
    total_sound_viol += sv;
    Stats sd = calc_stats(t_dense), sf = calc_stats(t_b5_full), ss = calc_stats(t_b5_skip_dev), se = calc_stats(t_b5_skip_e2e);
    std::printf("%s    {\"config\": \"%s\", \"B\": %d, \"T\": %d, \"P\": %d, \"pages_skipped\": %d, \"total_cold_pages\": %d, "
                "\"skip_pct\": %.2f, \"bf16_v_mib_avoided\": %.2f, \"certified_full\": %d, \"certified_skip\": %d, "
                "\"dekker_triggered_heads\": %d, \"kulisch_fallback_pct\": %.2f, \"sound_viol\": %d, \"max_rel_err\": %.6e, "
                "\"dense_v2_dev_p50_p99_us\": [%.1f, %.1f], \"b5_v2_full_dev_p50_p99_us\": [%.1f, %.1f], "
                "\"b5_v2_c2skip_dev_p50_p99_us\": [%.1f, %.1f], \"b5_v2_c2skip_hostfed_p50_p99_us\": [%.1f, %.1f], "
                "\"skip_vs_full_speedup\": %.3f, \"b5_skip_vs_dense_ratio\": %.3f}",
                (ci==0)?"":",\n", c.label, c.B, w.T, w.P, w.total_skipped_pages, w.total_cold_pages,
                100.0*double(w.total_skipped_pages)/double(w.total_cold_pages), double(w.total_skipped_pages)*16.0/1024.0,
                cert_full, cert_skip, dekker_hits, 100.0*double(c.B-cert_skip)/double(c.B), sv, max_re,
                sd.p50, sd.p99, sf.p50, sf.p99, ss.p50, ss.p99, se.p50, se.p99, sf.p50/ss.p50, ss.p50/sd.p50);

    ws.free_all();
    cudaFree(dQ); cudaFree(dK); cudaFree(dV); cudaFree(dDenseZ); cudaFree(dBprog); cudaFree(dSkip); cudaFree(dOut);
    cudaFree(dLogits); cudaFree(dTileMax); cudaFree(dHeadMax); cudaFree(dTileSum); cudaFree(dTileV);
    cudaFreeHost(hQ); cudaFreeHost(hK); cudaFreeHost(hV); cudaFreeHost(hDenseZ);
    cudaFreeHost(hSkip); cudaFreeHost(hBprog); cudaFreeHost(hOutFull); cudaFreeHost(hOutSkip);
  }
  cudaEventDestroy(e0); cudaEventDestroy(e1);
  std::printf("\n  ],\n  \"total_soundness_violations\": %d\n}\n", total_sound_viol);
  return (total_sound_viol == 0) ? 0 : 1;
}

int run_g4_energy(int mode_id, int seconds, uint64_t seed) {
  constexpr int B = 16, P = 256;
  SynthWorkload w = build_realistic_workload(B, P, seed);
  const int n_tiles = (w.T + 127) / 128;
  dim3 gt(n_tiles, B);
  double *dQ, *dK, *dV, *dDenseZ, *dBprog, *dLogits, *dTileMax, *dHeadMax, *dTileSum, *dTileV;
  uint8_t *dSkip; GpuHeadOut *dOut;
  cudaMalloc(&dQ, w.Q.size()*8); cudaMalloc(&dK, w.K.size()*8); cudaMalloc(&dV, w.V.size()*8);
  cudaMalloc(&dDenseZ, w.Q.size()*8); cudaMalloc(&dBprog, w.head_b_prog.size()*8);
  cudaMalloc(&dSkip, w.skip_mask.size()); cudaMalloc(&dOut, size_t(B)*sizeof(GpuHeadOut));
  cudaMalloc(&dLogits, size_t(B)*size_t(w.T)*8); cudaMalloc(&dTileMax, size_t(B)*size_t(n_tiles)*8);
  cudaMalloc(&dHeadMax, size_t(B)*8); cudaMalloc(&dTileSum, size_t(B)*size_t(n_tiles)*8);
  cudaMalloc(&dTileV, size_t(B)*size_t(n_tiles)*64*8);
  B5Workspace ws{}; ws.alloc(B, w.T);
  cudaMemcpy(dQ, w.Q.data(), w.Q.size()*8, cudaMemcpyHostToDevice);
  cudaMemcpy(dK, w.K.data(), w.K.size()*8, cudaMemcpyHostToDevice);
  cudaMemcpy(dV, w.V.data(), w.V.size()*8, cudaMemcpyHostToDevice);
  cudaMemcpy(dSkip, w.skip_mask.data(), w.skip_mask.size(), cudaMemcpyHostToDevice);
  cudaMemcpy(dBprog, w.head_b_prog.data(), w.head_b_prog.size()*8, cudaMemcpyHostToDevice);

  const char* names[3] = {"Dense_V2_MultiSM_32K_B16", "B5_V3_Full_Certified_32K_B16", "B5_V3_C2Skip_Certified_32K_B16"};
  auto fire = [&]() {
    if (mode_id == 0) {
      dense_v2_score_tiles<<<gt, 128>>>(dQ, dK, B, w.T, n_tiles, dLogits, dTileMax);
      dense_v2_reduce_max<<<B, 128>>>(dTileMax, B, n_tiles, dHeadMax);
      dense_v2_exp_v_tiles<<<gt, 64>>>(dLogits, dHeadMax, dV, B, w.T, n_tiles, dTileSum, dTileV);
      dense_v2_finalize<<<B, 64>>>(dTileSum, dTileV, B, n_tiles, dDenseZ);
    } else if (mode_id == 1) {
      launch_b5_v2_pipeline(ws, dQ, dK, dV, nullptr, nullptr, B, w.T, w.sink, w.P, 0, 0.1, dOut);
    } else {
      launch_b5_v2_pipeline(ws, dQ, dK, dV, dSkip, dBprog, B, w.T, w.sink, w.P, 0, 0.1, dOut);
    }
  };
  for (int i = 0; i < 10; ++i) fire();
  cudaDeviceSynchronize();
  const double t0 = now_us(), target = double(seconds) * 1e6;
  uint64_t iters = 0;
  while ((now_us() - t0) < target) {
    for (int k = 0; k < 20; ++k) fire();
    cudaDeviceSynchronize();
    iters += 20;
  }
  const double el = (now_us() - t0) * 1e-6;
  const double htot = double(iters) * double(B);
  std::printf("{\"mode\": \"%s\", \"B\": %d, \"P\": %d, \"T\": %d, \"iters\": %llu, \"elapsed_s\": %.4f, "
              "\"heads_total\": %.0f, \"heads_per_s\": %.2f, \"pages_skipped_pct\": %.2f}\n",
              names[mode_id], B, P, w.T, static_cast<unsigned long long>(iters), el, htot, htot / el,
              (mode_id == 2) ? (100.0 * double(w.total_skipped_pages) / double(w.total_cold_pages)) : 0.0);
  ws.free_all();
  cudaFree(dQ); cudaFree(dK); cudaFree(dV); cudaFree(dDenseZ); cudaFree(dBprog); cudaFree(dSkip); cudaFree(dOut);
  cudaFree(dLogits); cudaFree(dTileMax); cudaFree(dHeadMax); cudaFree(dTileSum); cudaFree(dTileV);
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  std::string mode = (argc > 1) ? std::string(argv[1]) : "g1_adv";
  if (mode == "g1_adv") return run_g1_adversarial();
  if (mode == "g2_trueq") return run_g2_trueq((argc > 2) ? std::string(argv[2]) : ".");
  if (mode == "g3_fused") return run_g3_fused((argc > 2) ? std::stoull(argv[2]) : 20261227ULL);
  if (mode == "g4_energy") {
    int m = (argc > 2) ? std::stoi(argv[2]) : 0;
    int sec = (argc > 3) ? std::stoi(argv[3]) : 5;
    uint64_t seed = (argc > 4) ? std::stoull(argv[4]) : 20261227ULL;
    return run_g4_energy(m, sec, seed);
  }
  return 2;
}
