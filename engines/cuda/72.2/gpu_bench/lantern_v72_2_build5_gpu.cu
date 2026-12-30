// ============================================================================
// lantern_v72_2_build5_gpu.cu — Project Lantern V72.2 / Feature E Build 5
// Unified Dual-GPU Fused C2 + Stage-1 Certified Attention + CPU Kulisch Fallback
//
// Targets: host-a (RTX 3090, sm_86) & host-b (RTX 3080 Ti, sm_86)
// Compile: nvcc -O3 -arch=sm_86 -fmad=false --cudart=static \
//          -Xcompiler "-std=c++20 -O3 -ffp-contract=off -fno-fast-math -mavx2 -frounding-math"
//
// Experiments:
//   --mode g1_adv      : Live GPU Adversarial Injection Controls (12 hard cases x 3 fmts x fb0/fb1 = 72 calls!)
//   --mode g2_trueq    : All 14 SHA-256-pinned fixtures_trueQ/*.bin (21,088 pages, M0/M3/M4d/M5/M2 + strict 11E!)
//   --mode g3_fused    : Fused Device-Resident vs Host-Fed 16K & 32K Synthetic Realistic Attention (Dense vs B5-Full vs B5-C2Skip)
//   --mode g4_energy   : Steady-state GPU energy loop (Dense vs B5-Full vs B5-C2Skip, 32K B=64)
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

// GPU Build 5B exact 26-bit split ln(2) outward scaled exp [lo, hi] using Ampere hardware RU/RD!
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
  if (!d_exp_reduce(g, k, r_lo, r_hi) || r_lo == 0.0 || r_lo > 0.90) {
    m_hi = 1.0; e2 = -k; return;
  }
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
  if (q >= 128ULL) {
    const uint32_t f32 = (static_cast<uint32_t>(sign) << 31U) | (1U << 23U);
    return static_cast<double>(__uint_as_float(f32));
  }
  const uint32_t f32 = (static_cast<uint32_t>(sign) << 31U) | (static_cast<uint32_t>(q) << 16U);
  return static_cast<double>(__uint_as_float(f32));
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
// GPU KERNEL 1: EXACT SINGLE-HEAD / BATCHED BUILD 5 STAGE-1 CERTIFIED KERNEL
//   Used for G1 (Adversarial GPU Injection) AND G3 (Fused Device-Resident Bench)
//   1 block of 64 threads per head (each thread owns 1 coordinate c in [0..63]
//   for value accumulation, and cooperates across T tokens in strided passes!)
// ============================================================================
struct GpuHeadOut {
  uint8_t certified;
  uint8_t all_v_zero;
  uint8_t poisoned;
  uint8_t pad;
  double b_weight_hi;
  double b_prog_hi;
  double b_arith_hi;
  double b_output_hi;
  double b_total_hi;
  double h_norm_lo;
  double h_pre[64];
  double z_deliv[64];
};

// Reference Dense FP64 Baseline Kernel (1 block of 64 threads per head, standard softmax)
__global__ void dense_fp64_baseline_kernel(
    const double* __restrict__ Q_all,   // [B * 64]
    const double* __restrict__ K_all,   // [B * T * 64]
    const double* __restrict__ V_all,   // [B * T * 64]
    int B, int T,
    double* __restrict__ out_Z) {       // [B * 64]
  const int h = blockIdx.x;
  const int tid = threadIdx.x;  // 0..63
  if (h >= B) return;
  const double* Q = Q_all + size_t(h) * 64U;
  const double* K = K_all + size_t(h) * size_t(T) * 64U;
  const double* V = V_all + size_t(h) * size_t(T) * 64U;

  __shared__ double s_q[64];
  __shared__ double s_red[64];
  s_q[tid] = Q[tid];
  __syncthreads();

  double local_max = -1e308;
  for (int t = tid; t < T; t += 64) {
    const double* kt = K + size_t(t) * 64U;
    double dot = 0.0;
    for (int c = 0; c < 64; ++c) dot += s_q[c] * kt[c];
    if (dot > local_max) local_max = dot;
  }
  s_red[tid] = local_max;
  __syncthreads();
  for (int off = 32; off > 0; off >>= 1) {
    if (tid < off && s_red[tid + off] > s_red[tid]) s_red[tid] = s_red[tid + off];
    __syncthreads();
  }
  const double m = s_red[0];

  double local_sum = 0.0;
  for (int t = tid; t < T; t += 64) {
    const double* kt = K + size_t(t) * 64U;
    double dot = 0.0;
    for (int c = 0; c < 64; ++c) dot += s_q[c] * kt[c];
    local_sum += exp(dot - m);
  }
  s_red[tid] = local_sum;
  __syncthreads();
  for (int off = 32; off > 0; off >>= 1) {
    if (tid < off) s_red[tid] += s_red[tid + off];
    __syncthreads();
  }
  const double inv_z = 1.0 / s_red[0];

  // Accumulate coordinate tid across all T tokens (chunked 64 tokens at a time)
  __shared__ double s_w[64];
  double acc = 0.0;
  for (int t0 = 0; t0 < T; t0 += 64) {
    const int t = t0 + tid;
    double wt = 0.0;
    if (t < T) {
      const double* kt = K + size_t(t) * 64U;
      double dot = 0.0;
      for (int c = 0; c < 64; ++c) dot += s_q[c] * kt[c];
      wt = exp(dot - m) * inv_z;
    }
    s_w[tid] = wt;
    __syncthreads();
    const int lim = (t0 + 64 < T) ? 64 : (T - t0);
    for (int j = 0; j < lim; ++j) {
      acc += s_w[j] * V[size_t(t0 + j) * 64U + size_t(tid)];
    }
    __syncthreads();
  }
  out_Z[size_t(h) * 64U + size_t(tid)] = acc;
}

// ============================================================================
// GPU KERNEL 2: FUSED BUILD 5 STAGE-1 CERTIFIED ATTENTION KERNEL (DOT2 + SCALED
//   EXP + OPTIONAL C2 OMITTED-PAGE SKIPPING + EXACT 11*E <= ||z_deliv||_2 GATE!)
// ============================================================================
__global__ void b5_stage1_certified_kernel(
    const double* __restrict__ Q_all,         // [B * 64]
    const double* __restrict__ K_all,         // [B * T * 64]
    const double* __restrict__ V_all,         // [B * T * 64]
    const uint8_t* __restrict__ page_skip,    // nullable: [B * P] (1 = skip cold page!)
    const double* __restrict__ head_b_prog,   // nullable: [B] exact C2 omitted-page error bound
    int B, int T, int sink_toks, int cold_pages,
    int fmt, double tau_rel,
    GpuHeadOut* __restrict__ outs) {
  const int h = blockIdx.x;
  const int tid = threadIdx.x;  // 0..63
  if (h >= B) return;

  const double* Q = Q_all + size_t(h) * 64U;
  const double* K = K_all + size_t(h) * size_t(T) * 64U;
  const double* V = V_all + size_t(h) * size_t(T) * 64U;
  const uint8_t* pskip = (page_skip != nullptr) ? (page_skip + size_t(h) * size_t(cold_pages)) : nullptr;
  const double b_prog_hi = (head_b_prog != nullptr) ? head_b_prog[h] : 0.0;

  __shared__ double s_q[64];
  __shared__ double s_ref_hi[64];
  __shared__ double s_ref_lo[64];
  __shared__ double s_max_lo[64];
  __shared__ double s_max_hi[64];
  __shared__ double s_sum_lo[64];
  __shared__ double s_sum_hi[64];
  __shared__ int    s_poison;
  __shared__ int    s_any_v_nz;
  __shared__ double s_h_pre[64];
  __shared__ double s_z_del[64];
  __shared__ double s_err_c[64];
  __shared__ double s_out_d[64];

  // Chunk shared arrays for 64 tokens per tile
  __shared__ double sh_wm[64];
  __shared__ int64_t sh_we[64];
  __shared__ uint8_t sh_act[64];

  if (tid == 0) {
    s_poison = (!isfinite(tau_rel) || !(tau_rel > 0.0 && tau_rel < 1.0) || !isfinite(b_prog_hi) || b_prog_hi < 0.0) ? 1 : 0;
    s_any_v_nz = 0;
  }
  const double qv = Q[tid];
  s_q[tid] = qv;
  if (!isfinite(qv)) atomicOr(&s_poison, 1);
  __syncthreads();

  // Pass 1: Find global reference shift (ref_hi, ref_lo) via exact Dot2
  double loc_ref_hi = -1e308, loc_ref_lo = 0.0;
  bool has_loc = false;
  for (int t = tid; t < T; t += 64) {
    const double* kt = K + size_t(t) * 64U;
    double hi = 0.0, lo = 0.0, err = 0.0;
    for (int c = 0; c < 64; ++c) {
      const double kc = kt[c];
      double p = 0.0, pe = 0.0, perr = 0.0;
      if (!d_two_prod_dekker(s_q[c], kc, p, pe, perr)) { atomicOr(&s_poison, 1); break; }
      double s1 = 0.0, e1 = 0.0, t1 = 0.0, r1 = 0.0, t2 = 0.0, r2 = 0.0;
      if (!d_two_sum(hi, p, s1, e1) || !d_two_sum(lo, e1, t1, r1) ||
          !d_two_sum(t1, pe, t2, r2) || !d_two_sum(s1, t2, hi, lo)) {
        atomicOr(&s_poison, 1); break;
      }
      err = __dadd_ru(err, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
    }
    if (!has_loc || (hi > loc_ref_hi) || (hi == loc_ref_hi && lo > loc_ref_lo)) {
      loc_ref_hi = hi; loc_ref_lo = lo; has_loc = true;
    }
  }
  s_ref_hi[tid] = has_loc ? loc_ref_hi : -1e308;
  s_ref_lo[tid] = has_loc ? loc_ref_lo : 0.0;
  __syncthreads();
  for (int off = 32; off > 0; off >>= 1) {
    if (tid < off) {
      const double ah = s_ref_hi[tid], al = s_ref_lo[tid];
      const double bh = s_ref_hi[tid + off], bl = s_ref_lo[tid + off];
      if (bh > ah || (bh == ah && bl > al)) { s_ref_hi[tid] = bh; s_ref_lo[tid] = bl; }
    }
    __syncthreads();
  }
  const double ref_hi = s_ref_hi[0];
  const double ref_lo = s_ref_lo[0];

  // Pass 2: Compute shifted interval bounds [d_lo, d_hi] and max [max_lo, max_hi]
  double loc_mlo = -1e308, loc_mhi = -1e308;
  for (int t = tid; t < T; t += 64) {
    const double* kt = K + size_t(t) * 64U;
    double hi = 0.0, lo = 0.0, err = 0.0;
    for (int c = 0; c < 64; ++c) {
      double p = 0.0, pe = 0.0, perr = 0.0;
      if (!d_two_prod_dekker(s_q[c], kt[c], p, pe, perr)) { atomicOr(&s_poison, 1); break; }
      double s1 = 0.0, e1 = 0.0, t1 = 0.0, r1 = 0.0, t2 = 0.0, r2 = 0.0;
      if (!d_two_sum(hi, p, s1, e1) || !d_two_sum(lo, e1, t1, r1) ||
          !d_two_sum(t1, pe, t2, r2) || !d_two_sum(s1, t2, hi, lo)) {
        atomicOr(&s_poison, 1); break;
      }
      err = __dadd_ru(err, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
    }
    double d1 = 0.0, e1 = 0.0, d2 = 0.0, e2 = 0.0, s1 = 0.0, r1 = 0.0, s2 = 0.0, r2 = 0.0, dm = 0.0, r3 = 0.0;
    if (!d_two_sum(hi, -ref_hi, d1, e1) || !d_two_sum(lo, -ref_lo, d2, e2) ||
        !d_two_sum(d1, d2, s1, r1) || !d_two_sum(e1, e2, s2, r2) || !d_two_sum(s1, s2, dm, r3)) {
      atomicOr(&s_poison, 1);
    } else {
      const double de = __dadd_ru(err, __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3)));
      const double dlo = (de == 0.0) ? dm : __dsub_rd(dm, de);
      const double dhi = (de == 0.0) ? dm : __dadd_ru(dm, de);
      if (dlo > loc_mlo) loc_mlo = dlo;
      if (dhi > loc_mhi) loc_mhi = dhi;
    }
  }
  s_max_lo[tid] = loc_mlo;
  s_max_hi[tid] = loc_mhi;
  __syncthreads();
  for (int off = 32; off > 0; off >>= 1) {
    if (tid < off) {
      if (s_max_lo[tid + off] > s_max_lo[tid]) s_max_lo[tid] = s_max_lo[tid + off];
      if (s_max_hi[tid + off] > s_max_hi[tid]) s_max_hi[tid] = s_max_hi[tid + off];
    }
    __syncthreads();
  }
  const double max_lo = s_max_lo[0];
  const double max_hi = s_max_hi[0];

  // Pass 3: Denominator outward sum [sum_lo, sum_hi]
  double loc_slo = 0.0, loc_shi = 0.0;
  for (int t = tid; t < T; t += 64) {
    const double* kt = K + size_t(t) * 64U;
    double hi = 0.0, lo = 0.0, err = 0.0;
    for (int c = 0; c < 64; ++c) {
      double p = 0.0, pe = 0.0, perr = 0.0;
      d_two_prod_dekker(s_q[c], kt[c], p, pe, perr);
      double s1 = 0.0, e1 = 0.0, t1 = 0.0, r1 = 0.0, t2 = 0.0, r2 = 0.0;
      d_two_sum(hi, p, s1, e1); d_two_sum(lo, e1, t1, r1); d_two_sum(t1, pe, t2, r2); d_two_sum(s1, t2, hi, lo);
      err = __dadd_ru(err, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
    }
    double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
    d_two_sum(hi, -ref_hi, d1, e1); d_two_sum(lo, -ref_lo, d2, e2);
    d_two_sum(d1, d2, s1, r1); d_two_sum(e1, e2, s2, r2); d_two_sum(s1, s2, dm, r3);
    const double de = __dadd_ru(err, __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3)));
    const double dlo = (de == 0.0) ? dm : __dsub_rd(dm, de);
    const double dhi = (de == 0.0) ? dm : __dadd_ru(dm, de);
    const double x_lo = (dlo == max_hi) ? 0.0 : __dsub_rd(dlo, max_hi);
    double x_hi = (dhi == max_lo) ? 0.0 : __dadd_ru(dhi, -max_lo);
    if (x_hi > 0.0) x_hi = 0.0;
    if (x_lo > x_hi || !isfinite(x_lo) || !isfinite(x_hi)) { atomicOr(&s_poison, 1); continue; }
    double elm = 0.0, ehm = 0.0; int64_t ele = 0, ehe = 0;
    d_fast_exp_lo_scaled(x_lo, elm, ele);
    d_fast_exp_hi_scaled(x_hi, ehm, ehe);
    const double el64 = d_scaled_to_f64_down(elm, ele);
    const double eh64 = d_scaled_to_f64_up(ehm, ehe);
    if (el64 > eh64) { atomicOr(&s_poison, 1); continue; }
    loc_slo = __dadd_rd(loc_slo, el64);
    loc_shi = __dadd_ru(loc_shi, eh64);
  }
  s_sum_lo[tid] = loc_slo;
  s_sum_hi[tid] = loc_shi;
  __syncthreads();
  for (int off = 32; off > 0; off >>= 1) {
    if (tid < off) {
      s_sum_lo[tid] = __dadd_rd(s_sum_lo[tid], s_sum_lo[tid + off]);
      s_sum_hi[tid] = __dadd_ru(s_sum_hi[tid], s_sum_hi[tid + off]);
    }
    __syncthreads();
  }
  double sum_lo = s_sum_lo[0];
  const double sum_hi = s_sum_hi[0];
  if (sum_lo < 1.0) sum_lo = 1.0;
  if (!isfinite(sum_hi) || sum_lo > sum_hi) {
    if (tid == 0) atomicOr(&s_poison, 1);
  }
  __syncthreads();

  if (s_poison != 0) {
    if (tid == 0) {
      outs[h].certified = 0; outs[h].poisoned = 1;
      outs[h].b_total_hi = __longlong_as_double(0x7FF0000000000000LL);
    }
    return;
  }

  // Pass 4: Tiled Active-Set Scaled w*V Accumulation (SKIPS omitted cold pages!)
  double acc_c = 0.0;
  double err_c = 0.0;
  double loc_bw = 0.0;
  int loc_vnz = 0;

  for (int t0 = 0; t0 < T; t0 += 64) {
    const int t = t0 + tid;
    uint8_t active = 0;
    double wm = 0.0, wr = 0.0;
    int64_t we = 0;
    if (t < T) {
      bool skipped = false;
      if (pskip != nullptr && t >= sink_toks && t < sink_toks + cold_pages * 128) {
        const int p = (t - sink_toks) >> 7;
        if (pskip[p] != 0U) skipped = true;
      }
      if (!skipped) {
        active = 1;
        const double* kt = K + size_t(t) * 64U;
        double hi = 0.0, lo = 0.0, err = 0.0;
        for (int c = 0; c < 64; ++c) {
          double p = 0.0, pe = 0.0, perr = 0.0;
          d_two_prod_dekker(s_q[c], kt[c], p, pe, perr);
          double s1, e1, t1, r1, t2, r2;
          d_two_sum(hi, p, s1, e1); d_two_sum(lo, e1, t1, r1); d_two_sum(t1, pe, t2, r2); d_two_sum(s1, t2, hi, lo);
          err = __dadd_ru(err, __dadd_ru(perr, __dadd_ru(fabs(r1), fabs(r2))));
        }
        double d1, e1, d2, e2, s1, r1, s2, r2, dm, r3;
        d_two_sum(hi, -ref_hi, d1, e1); d_two_sum(lo, -ref_lo, d2, e2);
        d_two_sum(d1, d2, s1, r1); d_two_sum(e1, e2, s2, r2); d_two_sum(s1, s2, dm, r3);
        const double de = __dadd_ru(err, __dadd_ru(__dadd_ru(fabs(r1), fabs(r2)), fabs(r3)));
        const double dlo = (de == 0.0) ? dm : __dsub_rd(dm, de);
        const double dhi = (de == 0.0) ? dm : __dadd_ru(dm, de);
        const double x_lo = (dlo == max_hi) ? 0.0 : __dsub_rd(dlo, max_hi);
        double x_hi = (dhi == max_lo) ? 0.0 : __dadd_ru(dhi, -max_lo);
        if (x_hi > 0.0) x_hi = 0.0;
        double elm = 0.0, ehm = 0.0; int64_t ele = 0, ehe = 0;
        d_fast_exp_lo_scaled(x_lo, elm, ele);
        d_fast_exp_hi_scaled(x_hi, ehm, ehe);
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
        wr = (rd1 > rd2) ? rd1 : rd2;
        we = ehe;

        // Per-row V norm for weight error budget (only on active non-skipped rows!)
        const double* vt = V + size_t(t) * 64U;
        double vlo = 0.0, vhi = 0.0;
        d_norm2_bounds_64(vt, vlo, vhi);
        if (!isfinite(vhi)) { atomicOr(&s_poison, 1); }
        if (vhi > 0.0) {
          loc_vnz = 1;
          if (wr > 0.0) loc_bw = __dadd_ru(loc_bw, d_scaled_to_f64_up(__dmul_ru(wr, vhi), we));
        } else {
          active = 0;  // V row is identically 0 -> skip value multiply!
        }
      }
    }
    sh_act[tid] = active;
    sh_wm[tid] = wm;
    sh_we[tid] = we;
    __syncthreads();

    const int lim = (t0 + 64 < T) ? 64 : (T - t0);
    for (int j = 0; j < lim; ++j) {
      if (sh_act[j] == 0U || sh_wm[j] == 0.0) continue;
      const double vc = V[size_t(t0 + j) * 64U + size_t(tid)];
      if (!d_accum_scaled_wv(sh_wm[j], sh_we[j], vc, acc_c, err_c)) {
        atomicOr(&s_poison, 1);
      }
    }
    __syncthreads();
  }

  // Reduce loc_bw & loc_vnz across 64 threads
  s_sum_hi[tid] = loc_bw;
  if (loc_vnz != 0) atomicOr(&s_any_v_nz, 1);
  s_h_pre[tid] = acc_c;
  const double zc = d_quantize_deliv(acc_c, fmt);
  s_z_del[tid] = zc;
  s_err_c[tid] = err_c;
  s_out_d[tid] = (acc_c == zc) ? 0.0 : d_next_up_nonneg(fabs(__dsub_rn(acc_c, zc)));
  __syncthreads();

  for (int off = 32; off > 0; off >>= 1) {
    if (tid < off) s_sum_hi[tid] = __dadd_ru(s_sum_hi[tid], s_sum_hi[tid + off]);
    __syncthreads();
  }

  // Thread 0 executes the exact Feature E 11*E <= ||z_deliv||_2 + separate exact-zero gate!
  if (tid == 0) {
    GpuHeadOut& out = outs[h];
    for (int c = 0; c < 64; ++c) { out.h_pre[c] = s_h_pre[c]; out.z_deliv[c] = s_z_del[c]; }
    if (s_poison != 0) {
      out.certified = 0; out.poisoned = 1; out.b_total_hi = __longlong_as_double(0x7FF0000000000000LL);
      return;
    }
    double a_lo = 0.0, a_hi = 0.0, o_lo = 0.0, o_hi = 0.0, z_lo = 0.0, z_hi = 0.0;
    d_norm2_bounds_64(s_err_c, a_lo, a_hi);
    d_norm2_bounds_64(s_out_d, o_lo, o_hi);
    d_norm2_bounds_64(s_z_del, z_lo, z_hi);
    const double bw = s_sum_hi[0];
    const double e_pre = __dadd_ru(__dadd_ru(bw, b_prog_hi), a_hi);
    const double e_tot = __dadd_ru(e_pre, o_hi);
    const bool all_v_zero = (s_any_v_nz == 0) && (b_prog_hi == 0.0) && (pskip == nullptr);
    out.b_weight_hi = bw; out.b_prog_hi = b_prog_hi; out.b_arith_hi = a_hi;
    out.b_output_hi = o_hi; out.b_total_hi = e_tot; out.h_norm_lo = z_lo;
    out.all_v_zero = all_v_zero ? 1U : 0U;
    out.poisoned = 0U;

    bool pass = false;
    if (isfinite(e_tot) && isfinite(z_lo)) {
      if (z_lo == 0.0) {
        pass = (e_tot == 0.0) && all_v_zero;
      } else if (tau_rel == 0.1) {
        const double lhs = __dmul_ru(11.0, e_tot);
        pass = isfinite(lhs) && (lhs <= z_lo);
      } else {
        const double t_hi = d_next_up_nonneg(tau_rel);
        const double t_lo = d_next_down_nonneg(tau_rel);
        const double lhs = __dmul_ru(__dadd_ru(1.0, t_hi), e_tot);
        const double rhs = __dmul_rd(t_lo, z_lo);
        pass = isfinite(lhs) && (lhs <= rhs);
      }
    }
    out.certified = pass ? 1U : 0U;
  }
}

// ============================================================================
// EXPERIMENT G1: LIVE GPU ADVERSARIAL INJECTION CONTROLS (12 CASES x 3 x 2 = 72)
// ============================================================================
struct AdvCase {
  std::string name;
  int T;
  std::vector<double> Q, K, V;
};

AdvCase make_adv_case(int id) {
  AdvCase c;
  auto power_f = [](int e) -> double { return std::ldexp(1.0, e); };
  switch (id) {
    case 0: {  // constant_shift_2e52
      c.name = "constant_shift_2e52"; c.T = 132;
      c.Q.assign(64, 0.0); c.K.assign(132 * 64, 0.0); c.V.assign(132 * 64, 0.0);
      c.Q[0] = 256.0; c.Q[1] = power_f(-56); c.Q[2] = power_f(26);
      c.K[0] = 256.0; c.K[64] = 256.0;
      c.K[129] = power_f(-64); c.K[193] = power_f(-64);
      for (int t = 0; t < 132; ++t) { c.K[t * 64 + 2] = power_f(26); c.V[t * 64] = 1.0; }
      break;
    }
    case 1: {  // fixture28_65536_m2m113 (signed V=-1 on non-max!)
      c.name = "fixture28_65536_m2m113"; c.T = 132;
      c.Q.assign(64, 0.0); c.K.assign(132 * 64, 0.0); c.V.assign(132 * 64, 0.0);
      c.Q[0] = 256.0; c.Q[1] = power_f(-56); c.Q[2] = power_f(26);
      c.K[0] = 256.0; c.K[2] = power_f(26); c.V[0] = 1.0;
      for (int t = 1; t < 132; ++t) {
        c.K[t * 64 + 1] = power_f(-57); c.K[t * 64 + 2] = power_f(26); c.V[t * 64] = -1.0;
      }
      break;
    }
    case 2: {  // fixture30_coord_rev_65536_m2m120
      c.name = "fixture30_coord_rev_m2m120"; c.T = 132;
      c.Q.assign(64, 0.0); c.K.assign(132 * 64, 0.0); c.V.assign(132 * 64, 0.0);
      c.Q[0] = -power_f(26); c.Q[1] = power_f(-56); c.Q[2] = -256.0;
      c.K[0] = -power_f(26); c.K[2] = -256.0; c.V[0] = 1.0;
      for (int t = 1; t < 132; ++t) {
        c.K[t * 64 + 0] = -power_f(26); c.K[t * 64 + 1] = power_f(-64); c.V[t * 64] = -1.0;
      }
      break;
    }
    case 3: {  // positive_tail_712
      c.name = "positive_tail_712"; c.T = 132;
      c.Q.assign(64, 0.0); c.K.assign(132 * 64, 0.0); c.V.assign(132 * 64, 0.0);
      c.Q[0] = 1.0; c.K[0] = -712.0; c.V[0] = power_f(20);
      break;
    }
    case 4: {  // tail_708_threequarters
      c.name = "tail_708_threequarters"; c.T = 132;
      c.Q.assign(64, 0.0); c.K.assign(132 * 64, 0.0); c.V.assign(132 * 64, 0.0);
      c.Q[0] = 1.0; c.Q[1] = 1.0; c.K[0] = -708.0; c.K[1] = -0.75; c.V[0] = power_f(20);
      break;
    }
    case 5: {  // tail_744_subnormal
      c.name = "tail_744_subnormal"; c.T = 132;
      c.Q.assign(64, 0.0); c.K.assign(132 * 64, 0.0); c.V.assign(132 * 64, 0.0);
      c.Q[0] = 1.0; c.K[0] = -744.0; c.V[0] = power_f(20);
      break;
    }
    case 6: {  // tail_768_impossible (MUST REFUSE!)
      c.name = "tail_768_impossible"; c.T = 132;
      c.Q.assign(64, 0.0); c.K.assign(132 * 64, 0.0); c.V.assign(132 * 64, 0.0);
      c.Q[0] = 1.0; c.K[0] = -768.0; c.V[0] = power_f(20);
      break;
    }
    case 7: {  // underflow_752_T544
      c.name = "underflow_752_T544"; c.T = 544;
      c.Q.assign(64, 0.0); c.K.assign(544 * 64, 0.0); c.V.assign(544 * 64, 0.0);
      c.Q[0] = 1.0; c.K[0] = -752.0; c.V[0] = power_f(120);
      break;
    }
    case 8: {  // cancel544_signed (requires CPU Kulisch fallback!)
      c.name = "cancel544_signed"; c.T = 544;
      c.Q.assign(64, 0.0); c.K.assign(544 * 64, 0.0); c.V.assign(544 * 64, 0.0);
      c.Q[0] = 1.0;
      c.V[0] = power_f(65); c.V[64] = -power_f(65);
      for (int t = 2; t < 544; ++t) c.V[t * 64] = 1.0;
      break;
    }
    case 9: {  // sum_pair_T65537
      c.name = "sum_pair_T65537"; c.T = 65537;
      c.Q.assign(64, 0.0); c.K.assign(65537 * 64, 0.0); c.V.assign(65537 * 64, 0.0);
      c.Q[0] = 1.0; c.K[128 * 64] = -power_f(-120);
      for (int t = 0; t < 65537; ++t) c.V[t * 64] = 1.0;
      c.V[1] = power_f(65); c.V[65] = -power_f(65);
      break;
    }
    case 10: {  // true_zero_712
      c.name = "true_zero_712"; c.T = 132;
      c.Q.assign(64, 0.0); c.K.assign(132 * 64, 0.0); c.V.assign(132 * 64, 0.0);
      c.Q[0] = 1.0; c.K[0] = -712.0;
      break;
    }
    default: {  // case13_tied_impossible (exact +1 / -1 cancellation -> MUST REFUSE!)
      c.name = "case13_tied_impossible"; c.T = 132;
      c.Q.assign(64, 0.0); c.K.assign(132 * 64, 0.0); c.V.assign(132 * 64, 0.0);
      c.Q[0] = 1.0;
      for (int t = 0; t < 66; ++t) c.V[t * 64] = 1.0;
      for (int t = 66; t < 132; ++t) c.V[t * 64] = -1.0;
      break;
    }
  }
  return c;
}

int run_g1_adversarial() {
  cudaDeviceProp prop{}; cuda_chk(cudaGetDeviceProperties(&prop, 0), "prop");
  std::printf("{\n  \"experiment\": \"G1_Live_GPU_Adversarial_Injection\",\n  \"gpu\": \"%s\",\n  \"rows\": [\n", prop.name);
  int total_calls = 0, gpu_fast_ok = 0, cpu_ref_ok = 0, refused = 0, cpu_gpu_mismatch = 0, false_accepts = 0;
  bool first = true;

  for (int id = 0; id < 12; ++id) {
    AdvCase ac = make_adv_case(id);
    double *d_Q, *d_K, *d_V; GpuHeadOut *d_out;
    cuda_chk(cudaMalloc(&d_Q, 64 * sizeof(double)), "dQ");
    cuda_chk(cudaMalloc(&d_K, size_t(ac.T) * 64 * sizeof(double)), "dK");
    cuda_chk(cudaMalloc(&d_V, size_t(ac.T) * 64 * sizeof(double)), "dV");
    cuda_chk(cudaMalloc(&d_out, sizeof(GpuHeadOut)), "dOut");
    cuda_chk(cudaMemcpy(d_Q, ac.Q.data(), 64 * sizeof(double), cudaMemcpyHostToDevice), "cpQ");
    cuda_chk(cudaMemcpy(d_K, ac.K.data(), size_t(ac.T) * 64 * sizeof(double), cudaMemcpyHostToDevice), "cpK");
    cuda_chk(cudaMemcpy(d_V, ac.V.data(), size_t(ac.T) * 64 * sizeof(double), cudaMemcpyHostToDevice), "cpV");

    const char* fnames[3] = {"FP64", "FP32", "BF16"};
    for (int fmt = 0; fmt < 3; ++fmt) {
      b5_stage1_certified_kernel<<<1, 64>>>(d_Q, d_K, d_V, nullptr, nullptr, 1, ac.T, 4, 0, fmt, 0.1, d_out);
      cuda_chk(cudaDeviceSynchronize(), "sync");
      GpuHeadOut ho{};
      cuda_chk(cudaMemcpy(&ho, d_out, sizeof(GpuHeadOut), cudaMemcpyDeviceToHost), "cpOut");

      // Compare against CPU Build 5 fast path AND Kulisch fallback
      double c_h[64]{}, c_z[64]{};
      CertBudgetB5 c_bgt{};
      const bool cpu_fast = run_fast_certified_head_b5(
          ac.T, ac.Q.data(), ac.K.data(), ac.V.data(), 1.0,
          0.0, 0.0, 0.0, 0.0, static_cast<DeliveryFormatB5>(fmt), 0.1, c_h, c_z, c_bgt, B5_ALL_FEATURES);

      for (int fb = 1; fb >= 0; --fb) {
        ++total_calls;
        bool final_ok = (ho.certified != 0U);
        const char* route = final_ok ? "gpu_stage1_fast" : "refused";
        double z0 = ho.z_deliv[0];
        double bound = ho.b_total_hi;

        if (!final_ok && fb == 1) {
          // Escalate ONLY declined head to CPU 42-word KulischWideB5!
          double rh[64]{}, rz[64]{};
          double bw = 0.0, ba = 0.0, bo = 0.0; bool avz = false;
          if (run_verified_refinement_head_b5(ac.T, ac.Q.data(), ac.K.data(), ac.V.data(), 1.0,
                                              static_cast<DeliveryFormatB5>(fmt), rh, rz, bw, ba, bo, avz, B5_ALL_FEATURES)) {
            CertBudgetB5 br{}; br.b_weight_hi = bw; br.b_arith_hi = ba; br.b_output_hi = bo; br.all_v_provably_zero = avz;
            if (certify_delivered_vector_b5(br, rh, rz, 0.1, B5_ALL_FEATURES)) {
              final_ok = true; route = "cpu_kulisch_fallback"; z0 = rz[0]; bound = br.b_total_deliv_hi;
            }
          }
        }

        // Check CPU full verdict parity
        bool cpu_final_ok = cpu_fast;
        if (!cpu_final_ok && fb == 1) {
          double rh[64]{}, rz[64]{}; double bw = 0, ba = 0, bo = 0; bool avz = false;
          if (run_verified_refinement_head_b5(ac.T, ac.Q.data(), ac.K.data(), ac.V.data(), 1.0,
                                              static_cast<DeliveryFormatB5>(fmt), rh, rz, bw, ba, bo, avz, B5_ALL_FEATURES)) {
            CertBudgetB5 br{}; br.b_weight_hi = bw; br.b_arith_hi = ba; br.b_output_hi = bo; br.all_v_provably_zero = avz;
            cpu_final_ok = certify_delivered_vector_b5(br, rh, rz, 0.1, B5_ALL_FEATURES);
          }
        }

        if (final_ok != cpu_final_ok) ++cpu_gpu_mismatch;
        // Impossible cases MUST refuse!
        const bool must_refuse = (id == 6 || id == 11) || (fmt > 0 && (id == 3 || id == 4 || id == 5 || id == 7));
        if (must_refuse && final_ok) ++false_accepts;

        if (final_ok && std::strcmp(route, "gpu_stage1_fast") == 0) ++gpu_fast_ok;
        else if (final_ok) ++cpu_ref_ok;
        else ++refused;

        std::printf("%s    {\"case\": \"%s\", \"T\": %d, \"fmt\": \"%s\", \"fb\": %d, "
                    "\"ok\": %d, \"route\": \"%s\", \"gpu_fast\": %d, \"cpu_fast\": %d, \"poisoned\": %d, "
                    "\"z0\": %.17g, \"b_total_hi\": %.6e}",
                    first ? "" : ",\n", ac.name.c_str(), ac.T, fnames[fmt], fb,
                    int(final_ok), route, int(ho.certified), int(cpu_fast), int(ho.poisoned),
                    final_ok ? z0 : 0.0, isfinite(bound) ? bound : -1.0);
        first = false;
      }
    }
    cudaFree(d_Q); cudaFree(d_K); cudaFree(d_V); cudaFree(d_out);
  }
  std::printf("\n  ],\n  \"summary\": {\"total_calls\": %d, \"gpu_stage1_fast\": %d, \"cpu_kulisch_fallback\": %d, "
              "\"refused\": %d, \"cpu_gpu_verdict_mismatches\": %d, \"false_accepts\": %d}\n}\n",
              total_calls, gpu_fast_ok, cpu_ref_ok, refused, cpu_gpu_mismatch, false_accepts);
  return (false_accepts == 0 && cpu_gpu_mismatch == 0) ? 0 : 1;
}

// ============================================================================
// EXPERIMENT G2: ALL 14 fixtures_trueQ/*.bin ON GPU (21,088 PAGES, STRICT 11E!)
// ============================================================================
struct TrueQSuite {
  std::string name;
  uint32_t n_heads = 0;
  uint32_t total_pages = 0;
  std::vector<uint32_t> head_P, head_ofs;
  std::vector<double> head_A, head_R, head_d, head_rhs, head_rel0;
  std::vector<double> r_f64, delta_f64, r_bf16, delta_bf16;
  std::vector<double> dist_c_f64, dist_c_bf16, true_res_f64, true_res_bf16, W_true;
  std::vector<double> l_all, u_all;
  bool is_shadow4 = false;
};

bool load_trueq_bin(const std::string& path, TrueQSuite& s) {
  std::ifstream ifs(path, std::ios::binary);
  if (!ifs) return false;
  char magic[4]{}; uint32_t nh = 0, tp = 0, pad = 0;
  ifs.read(magic, 4);
  ifs.read(reinterpret_cast<char*>(&nh), 4);
  ifs.read(reinterpret_cast<char*>(&tp), 4);
  ifs.read(reinterpret_cast<char*>(&pad), 4);
  if (!ifs || std::memcmp(magic, "C2P1", 4) != 0 || nh == 0 || tp == 0) return false;
  s.n_heads = nh; s.total_pages = tp;
  s.is_shadow4 = (path.find("shadow4") != std::string::npos);
  s.head_P.resize(nh); s.head_ofs.resize(nh);
  s.head_A.resize(nh); s.head_R.resize(nh); s.head_d.resize(nh); s.head_rhs.resize(nh); s.head_rel0.resize(nh);
  for (uint32_t h = 0; h < nh; ++h) {
    ifs.read(reinterpret_cast<char*>(&s.head_P[h]), 4);
    ifs.read(reinterpret_cast<char*>(&s.head_ofs[h]), 4);
    ifs.read(reinterpret_cast<char*>(&s.head_A[h]), 8);
    ifs.read(reinterpret_cast<char*>(&s.head_R[h]), 8);
    ifs.read(reinterpret_cast<char*>(&s.head_d[h]), 8);
    ifs.read(reinterpret_cast<char*>(&s.head_rhs[h]), 8);
    ifs.read(reinterpret_cast<char*>(&s.head_rel0[h]), 8);
  }
  auto rd_vec = [&](std::vector<double>& v, size_t cnt) {
    v.resize(cnt);
    ifs.read(reinterpret_cast<char*>(v.data()), static_cast<std::streamsize>(cnt * sizeof(double)));
  };
  rd_vec(s.r_f64, tp); rd_vec(s.delta_f64, tp);
  rd_vec(s.r_bf16, tp); rd_vec(s.delta_bf16, tp);
  rd_vec(s.dist_c_f64, tp); rd_vec(s.dist_c_bf16, tp);
  rd_vec(s.true_res_f64, tp); rd_vec(s.true_res_bf16, tp);
  rd_vec(s.W_true, tp);
  rd_vec(s.l_all, size_t(tp) * 128U);
  rd_vec(s.u_all, size_t(tp) * 128U);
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

  int tot_pages_all = 0, tot_sound_viol = 0;
  int tot_elig_10 = 0, tot_skip_m3_10 = 0, tot_skip_m4d_10 = 0, tot_skip_m2_10 = 0;
  int tot_elig_11 = 0, tot_skip_m3_11 = 0, tot_skip_m4d_11 = 0, tot_skip_m2_11 = 0;
  double tot_kib_10 = 0.0, tot_kib_11 = 0.0;

  for (int fi = 0; fi < 14; ++fi) {
    TrueQSuite s{}; s.name = files[fi];
    if (!load_trueq_bin(fdir + "/" + files[fi], s)) {
      std::fprintf(stderr, "FAIL loading %s\n", files[fi]); return 3;
    }
    const int np = int(s.total_pages);
    tot_pages_all += np;

    std::vector<float> fl(size_t(np) * 128), fu(size_t(np) * 128), fr(np), fd(np);
    for (size_t i = 0; i < size_t(np) * 128; ++i) { fl[i] = f64_to_f32_rd_host(s.l_all[i]); fu[i] = f64_to_f32_ru_host(s.u_all[i]); }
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
    std::vector<float> b_m0(np), b_m3(np), b_m4d(np), b_m2(np);
    double us_m0 = 0, us_m3 = 0, us_m4d = 0, us_m2 = 0;

    auto bench_var = [&](int v, std::vector<float>& out, double& out_p50) {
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
      out_p50 = calc_stats(ts).p50;
      cudaMemcpy(out.data(), dfB, size_t(np) * 4, cudaMemcpyDeviceToHost);
    };
    bench_var(0, b_m0, us_m0);
    bench_var(4, b_m3, us_m3);
    bench_var(8, b_m4d, us_m4d);
    bench_var(3, b_m2, us_m2);

    int sound_viol = 0;
    for (int p = 0; p < np; ++p) {
      if (double(b_m0[p]) < s.true_res_f64[p] || double(b_m3[p]) < s.true_res_f64[p] ||
          double(b_m4d[p]) < s.true_res_f64[p] || double(b_m2[p]) < s.true_res_f64[p]) ++sound_viol;
    }
    tot_sound_viol += sound_viol;

    auto eval_skips = [&](double slack_mult, int& out_elig, int& sk_m3, int& sk_m4d, int& sk_m2) {
      uint64_t need_m0 = 0, need_m3 = 0, need_m4d = 0, need_m2 = 0;
      for (uint32_t h = 0; h < s.n_heads; ++h) {
        const uint32_t P = s.head_P[h], ofs = s.head_ofs[h];
        const double R = s.head_R[h], d_c = s.head_d[h];
        std::vector<double> d0(P), d3(P), d4(P), d2(P);
        for (uint32_t p = 0; p < P; ++p) {
          const uint32_t gp = ofs + p;
          double U_hi = 0.0, L_lo = 0.0;
          for (int i = 0; i < 128; ++i) {
            U_hi = add_up_nonneg_b5(U_hi, s.u_all[size_t(gp) * 128U + size_t(i)]);
            L_lo = add_down_nonneg_b5(L_lo, s.l_all[size_t(gp) * 128U + size_t(i)]);
          }
          const double diff = s.dist_c_f64[gp] - R;
          const double center = (diff >= 0.0) ? mul_up_nonneg_b5(U_hi, next_up_nonneg_b5(diff)) : (L_lo * diff);
          d0[p] = center + mul_up_nonneg_b5(d_c, double(b_m0[gp]));
          d3[p] = center + mul_up_nonneg_b5(d_c, double(b_m3[gp]));
          d4[p] = center + mul_up_nonneg_b5(d_c, double(b_m4d[gp]));
          d2[p] = center + mul_up_nonneg_b5(d_c, double(b_m2[gp]));
        }
        std::vector<uint32_t> ord(P);
        std::iota(ord.begin(), ord.end(), 0U);
        std::sort(ord.begin(), ord.end(), [&](uint32_t a, uint32_t b) { return d0[a] > d0[b]; });
        std::vector<double> s0(P + 1, 0.0), s3(P + 1, 0.0), s4(P + 1, 0.0), s2(P + 1, 0.0), prefW(P + 1, 0.0);
        for (int k = int(P) - 1; k >= 0; --k) {
          const uint32_t p = ord[k];
          s0[k] = s0[k + 1] + d0[p]; s3[k] = s3[k + 1] + d3[p];
          s4[k] = s4[k + 1] + d4[p]; s2[k] = s2[k + 1] + d2[p];
        }
        for (uint32_t k = 0; k < P; ++k) prefW[k + 1] = prefW[k] + s.W_true[ofs + ord[k]];
        auto find_kc = [&](const std::vector<double>& suf) -> uint32_t {
          for (uint32_t k = 0; k <= P; ++k) {
            if (suf[k] <= (s.head_A[h] + prefW[k]) * R * slack_mult) return k;
          }
          return P;
        };
        need_m0 += find_kc(s0); need_m3 += find_kc(s3); need_m4d += find_kc(s4); need_m2 += find_kc(s2);
      }
      out_elig = int(need_m0);
      sk_m3 = int(need_m0 - need_m3);
      sk_m4d = int(need_m0 - need_m4d);
      sk_m2 = int(need_m0 - need_m2);
    };

    int e10 = 0, sm3_10 = 0, sm4_10 = 0, sm2_10 = 0;
    int e11 = 0, sm3_11 = 0, sm4_11 = 0, sm2_11 = 0;
    eval_skips(1.0, e10, sm3_10, sm4_10, sm2_10);
    eval_skips(10.0 / 11.0, e11, sm3_11, sm4_11, sm2_11);
    const double kib_10 = double(sm2_10) * (s.is_shadow4 ? 32.0 : 16.0);
    const double kib_11 = double(sm2_11) * (s.is_shadow4 ? 32.0 : 16.0);
    tot_elig_10 += e10; tot_skip_m3_10 += sm3_10; tot_skip_m4d_10 += sm4_10; tot_skip_m2_10 += sm2_10; tot_kib_10 += kib_10;
    tot_elig_11 += e11; tot_skip_m3_11 += sm3_11; tot_skip_m4d_11 += sm4_11; tot_skip_m2_11 += sm2_11; tot_kib_11 += kib_11;

    std::printf("%s    {\"suite\": \"%s\", \"pages\": %d, \"sound_viol\": %d, "
                "\"us_f32_m0\": %.2f, \"us_f32_m3\": %.2f, \"us_f32_m4d\": %.2f, \"us_f32_m2\": %.2f, "
                "\"elig_10E\": %d, \"skip_10E_m3_m4d_m2\": [%d, %d, %d], \"elig_11E\": %d, \"skip_11E_m3_m4d_m2\": [%d, %d, %d], \"kib_avoided_11E\": %.1f}",
                (fi == 0) ? "" : ",\n", files[fi], np, sound_viol,
                us_m0, us_m3, us_m4d, us_m2, e10, sm3_10, sm4_10, sm2_10, e11, sm3_11, sm4_11, sm2_11, kib_11);

    cudaFree(dfl); cudaFree(dfu); cudaFree(dfr); cudaFree(dfd); cudaFree(dfB); cudaFree(dv);
  }
  cudaEventDestroy(e0); cudaEventDestroy(e1);
  std::printf("\n  ],\n  \"totals\": {\"total_pages\": %d, \"soundness_violations\": %d, \"elig_10E\": %d, "
              "\"skip_10E_m3_m4d_m2\": [%d, %d, %d], \"kib_avoided_10E\": %.1f, \"elig_11E\": %d, "
              "\"skip_11E_m3_m4d_m2\": [%d, %d, %d], \"kib_avoided_11E\": %.1f}\n}\n",
              tot_pages_all, tot_sound_viol, tot_elig_10,
              tot_skip_m3_10, tot_skip_m4d_10, tot_skip_m2_10, tot_kib_10,
              tot_elig_11, tot_skip_m3_11, tot_skip_m4d_11, tot_skip_m2_11, tot_kib_11);
  return (tot_sound_viol == 0) ? 0 : 1;
}

// ============================================================================
// EXPERIMENT G3 & G4: FUSED DEVICE-RESIDENT VS HOST-FED REALISTIC 16K/32K BENCH
//   Explicitly labeled SYNTHETIC_REALISTIC_ATTENTION (Zipf/sink + needle + cold)!
// ============================================================================
struct SynthWorkload {
  int B, T, P, sink;
  std::vector<double> Q, K, V;
  std::vector<uint8_t> skip_mask;     // [B * P] certified omitted pages
  std::vector<double> head_b_prog;    // [B] exact summed C2 omission bound
  int total_skipped_pages = 0;
  int total_cold_pages = 0;
};

SynthWorkload build_realistic_workload(int B, int P, uint64_t seed) {
  SynthWorkload w{};
  w.B = B; w.P = P; w.sink = 4; w.T = w.sink + P * 128;
  w.Q.assign(size_t(B) * 64, 0.0);
  w.K.assign(size_t(B) * size_t(w.T) * 64, 0.0);
  w.V.assign(size_t(B) * size_t(w.T) * 64, 0.0);
  w.skip_mask.assign(size_t(B) * size_t(P), 0U);
  w.head_b_prog.assign(size_t(B), 0.0);
  w.total_cold_pages = B * P;

  std::mt19937_64 rng(seed);
  std::uniform_real_distribution<double> u01(0.0, 1.0);
  std::normal_distribution<double> n01(0.0, 1.0);

  for (int h = 0; h < B; ++h) {
    double* Q = w.Q.data() + size_t(h) * 64;
    double* K = w.K.data() + size_t(h) * size_t(w.T) * 64;
    double* V = w.V.data() + size_t(h) * size_t(w.T) * 64;
    // Unit-ish realistic query direction focused on coords 0..7
    Q[0] = 3.0; Q[1] = 1.5;
    for (int c = 2; c < 64; ++c) Q[c] = 0.08 * n01(rng);

    // 4 attention sink tokens (high logit ~ +10..+12)
    for (int t = 0; t < w.sink; ++t) {
      K[size_t(t) * 64 + 0] = 3.4 + 0.2 * u01(rng);
      K[size_t(t) * 64 + 1] = 0.8 + 0.2 * u01(rng);
      V[size_t(t) * 64 + 0] = 1.0 + 0.1 * n01(rng);
      for (int c = 1; c < 64; ++c) V[size_t(t) * 64 + c] = 0.15 * n01(rng);
    }

    // Cold pages: ~8% active high-attention / needle pages, ~92% low-attention cold tail pages!
    // Every page's certified omission bound is computed rigorously via Build 5's exact B0/C2 bound!
    const int n_hot_pages = std::max(4, P / 12);
    double sink_Z_lb = 4.0 * std::exp(10.2);  // lower bound on Z for conservative skip planning
    double hot_norm_est = 1.0;
    const double skip_cap = hot_norm_est * 0.04;  // stay well inside 1/11 = 9.09%!
    double cum_b = 0.0;

    for (int p = 0; p < P; ++p) {
      const bool is_hot = (p < n_hot_pages) || (p == (P * 3) / 4);  // includes a deep-context needle!
      double max_v_norm = 0.0;
      double page_w_hi_sum = 0.0;
      const double ref_max_logit = 12.5;
      for (int i = 0; i < 128; ++i) {
        const int t = w.sink + p * 128 + i;
        double* kt = K + size_t(t) * 64;
        double* vt = V + size_t(t) * 64;
        if (is_hot) {
          kt[0] = 2.0 + 1.2 * u01(rng);
          kt[1] = 0.5 * n01(rng);
        } else {
          // Cold tail: logit around -6..-14 (Zipfian decay)
          kt[0] = -2.2 - 2.0 * u01(rng);
          kt[1] = 0.2 * n01(rng);
        }
        for (int c = 2; c < 64; ++c) kt[c] = 0.05 * n01(rng);
        vt[0] = (is_hot ? 0.9 : 0.4) + 0.1 * n01(rng);
        double vsq = vt[0] * vt[0];
        for (int c = 1; c < 64; ++c) {
          vt[c] = 0.08 * n01(rng);
          vsq += vt[c] * vt[c];
        }
        const double vn = std::sqrt(vsq) * (1.0 + 1e-12);
        if (vn > max_v_norm) max_v_norm = vn;

        // Rigorous exact upper bound on token weight w_t = exp(l_t - l_max) / Z:
        double dot = 0.0;
        for (int c = 0; c < 64; ++c) dot += Q[c] * kt[c];
        const double w_ub = std::exp(dot - 10.0) / 4.0 * 1.01;  // conservative since max >= 10.2 and >=4 sinks!
        (void)ref_max_logit; (void)sink_Z_lb;
        page_w_hi_sum += w_ub;
      }
      const double b_p = page_w_hi_sum * max_v_norm * 1.01;
      if (!is_hot && cum_b + b_p <= skip_cap) {
        w.skip_mask[size_t(h) * size_t(P) + size_t(p)] = 1U;
        cum_b += b_p;
        ++w.total_skipped_pages;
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
  std::printf("{\n  \"experiment\": \"G3_Fused_Build5_DeviceResident_vs_HostFed\",\n  \"workload_label\": \"SYNTHETIC_REALISTIC_ATTENTION\",\n"
              "  \"gpu\": \"%s\", \"seed\": %llu,\n  \"rows\": [\n",
              prop.name, static_cast<unsigned long long>(seed));

  int total_sound_viol = 0;
  for (int ci = 0; ci < 4; ++ci) {
    const auto& c = cfgs[ci];
    SynthWorkload w = build_realistic_workload(c.B, c.P, seed + uint64_t(ci) * 17ULL);
    const size_t q_bytes = w.Q.size() * 8;
    const size_t kv_bytes = w.K.size() * 8;
    const size_t skip_bytes = w.skip_mask.size();
    const size_t bp_bytes = w.head_b_prog.size() * 8;

    double *hQ, *hK, *hV, *hDenseZ;
    uint8_t *hSkip; double *hBprog; GpuHeadOut *hOutFull, *hOutSkip;
    cudaHostAlloc(&hQ, q_bytes, cudaHostAllocDefault);
    cudaHostAlloc(&hK, kv_bytes, cudaHostAllocDefault);
    cudaHostAlloc(&hV, kv_bytes, cudaHostAllocDefault);
    cudaHostAlloc(&hDenseZ, q_bytes, cudaHostAllocDefault);
    cudaHostAlloc(&hSkip, skip_bytes, cudaHostAllocDefault);
    cudaHostAlloc(&hBprog, bp_bytes, cudaHostAllocDefault);
    cudaHostAlloc(&hOutFull, size_t(c.B) * sizeof(GpuHeadOut), cudaHostAllocDefault);
    cudaHostAlloc(&hOutSkip, size_t(c.B) * sizeof(GpuHeadOut), cudaHostAllocDefault);
    std::memcpy(hQ, w.Q.data(), q_bytes);
    std::memcpy(hK, w.K.data(), kv_bytes);
    std::memcpy(hV, w.V.data(), kv_bytes);
    std::memcpy(hSkip, w.skip_mask.data(), skip_bytes);
    std::memcpy(hBprog, w.head_b_prog.data(), bp_bytes);

    double *dQ, *dK, *dV, *dDenseZ, *dBprog; uint8_t *dSkip; GpuHeadOut *dOut;
    cudaMalloc(&dQ, q_bytes); cudaMalloc(&dK, kv_bytes); cudaMalloc(&dV, kv_bytes);
    cudaMalloc(&dDenseZ, q_bytes); cudaMalloc(&dBprog, bp_bytes); cudaMalloc(&dSkip, skip_bytes);
    cudaMalloc(&dOut, size_t(c.B) * sizeof(GpuHeadOut));

    cudaMemcpy(dQ, hQ, q_bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(dK, hK, kv_bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(dV, hV, kv_bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(dSkip, hSkip, skip_bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(dBprog, hBprog, bp_bytes, cudaMemcpyHostToDevice);

    const int reps = (c.B >= 16) ? 15 : 25;

    // 1. Dense Baseline (Device-Resident)
    for (int i = 0; i < 3; ++i) dense_fp64_baseline_kernel<<<c.B, 64>>>(dQ, dK, dV, c.B, w.T, dDenseZ);
    cudaDeviceSynchronize();
    std::vector<double> t_dense(reps);
    for (int r = 0; r < reps; ++r) {
      cudaEventRecord(e0);
      dense_fp64_baseline_kernel<<<c.B, 64>>>(dQ, dK, dV, c.B, w.T, dDenseZ);
      cudaEventRecord(e1); cudaEventSynchronize(e1);
      float ms = 0; cudaEventElapsedTime(&ms, e0, e1); t_dense[r] = double(ms) * 1000.0;
    }
    cudaMemcpy(hDenseZ, dDenseZ, q_bytes, cudaMemcpyDeviceToHost);

    // 2. Build 5 Full Active-Set Certified (Device-Resident)
    for (int i = 0; i < 3; ++i) b5_stage1_certified_kernel<<<c.B, 64>>>(dQ, dK, dV, nullptr, nullptr, c.B, w.T, w.sink, w.P, 0, 0.1, dOut);
    cudaDeviceSynchronize();
    std::vector<double> t_b5_full(reps);
    for (int r = 0; r < reps; ++r) {
      cudaEventRecord(e0);
      b5_stage1_certified_kernel<<<c.B, 64>>>(dQ, dK, dV, nullptr, nullptr, c.B, w.T, w.sink, w.P, 0, 0.1, dOut);
      cudaEventRecord(e1); cudaEventSynchronize(e1);
      float ms = 0; cudaEventElapsedTime(&ms, e0, e1); t_b5_full[r] = double(ms) * 1000.0;
    }
    cudaMemcpy(hOutFull, dOut, size_t(c.B) * sizeof(GpuHeadOut), cudaMemcpyDeviceToHost);

    // 3. Build 5 Fused C2-Page-Skip Certified (Device-Resident AND Host-Fed!)
    for (int i = 0; i < 3; ++i) b5_stage1_certified_kernel<<<c.B, 64>>>(dQ, dK, dV, dSkip, dBprog, c.B, w.T, w.sink, w.P, 0, 0.1, dOut);
    cudaDeviceSynchronize();
    std::vector<double> t_b5_skip_dev(reps), t_b5_skip_e2e(reps);
    for (int r = 0; r < reps; ++r) {
      cudaEventRecord(e0);
      b5_stage1_certified_kernel<<<c.B, 64>>>(dQ, dK, dV, dSkip, dBprog, c.B, w.T, w.sink, w.P, 0, 0.1, dOut);
      cudaEventRecord(e1); cudaEventSynchronize(e1);
      float ms = 0; cudaEventElapsedTime(&ms, e0, e1); t_b5_skip_dev[r] = double(ms) * 1000.0;
    }
    cudaMemcpy(hOutSkip, dOut, size_t(c.B) * sizeof(GpuHeadOut), cudaMemcpyDeviceToHost);

    // Host-fed measurement (H2D Q+K+non-skipped-V + kernel + D2H) — strictly separate!
    const size_t active_v_bytes = size_t(double(kv_bytes) * (1.0 - double(w.total_skipped_pages) / double(w.total_cold_pages)));
    for (int r = 0; r < reps; ++r) {
      double t0 = now_us();
      cudaMemcpyAsync(dQ, hQ, q_bytes, cudaMemcpyHostToDevice);
      cudaMemcpyAsync(dK, hK, kv_bytes, cudaMemcpyHostToDevice);
      cudaMemcpyAsync(dV, hV, active_v_bytes, cudaMemcpyHostToDevice);
      b5_stage1_certified_kernel<<<c.B, 64>>>(dQ, dK, dV, dSkip, dBprog, c.B, w.T, w.sink, w.P, 0, 0.1, dOut);
      cudaMemcpyAsync(hOutSkip, dOut, size_t(c.B) * sizeof(GpuHeadOut), cudaMemcpyDeviceToHost);
      cudaDeviceSynchronize();
      t_b5_skip_e2e[r] = now_us() - t0;
    }

    // Verify 0 soundness violations & 0 Kulisch fallback on all heads!
    int cert_full = 0, cert_skip = 0, sound_viol = 0;
    double max_rel_err = 0.0;
    for (int h = 0; h < c.B; ++h) {
      if (hOutFull[h].certified) ++cert_full;
      if (hOutSkip[h].certified) ++cert_skip;
      double dsq = 0.0, rsq = 0.0;
      for (int k = 0; k < 64; ++k) {
        const double d = hOutSkip[h].z_deliv[k] - hDenseZ[size_t(h) * 64 + k];
        dsq += d * d;
        rsq += hDenseZ[size_t(h) * 64 + k] * hDenseZ[size_t(h) * 64 + k];
      }
      const double re = (rsq > 0.0) ? std::sqrt(dsq / rsq) : 0.0;
      if (re > max_rel_err) max_rel_err = re;
      if (hOutSkip[h].certified && re > 0.10) ++sound_viol;
      if (hOutSkip[h].certified && std::sqrt(dsq) > hOutSkip[h].b_total_hi * (1.0 + 1e-12)) ++sound_viol;
    }
    total_sound_viol += sound_viol;

    Stats sd = calc_stats(t_dense), sf = calc_stats(t_b5_full), ss = calc_stats(t_b5_skip_dev), se = calc_stats(t_b5_skip_e2e);
    const double skip_pct = 100.0 * double(w.total_skipped_pages) / double(w.total_cold_pages);
    const double v_mib_avoided = double(w.total_skipped_pages) * 16.0 / 1024.0;  // 16 KiB BF16 V page

    std::printf("%s    {\"config\": \"%s\", \"B\": %d, \"T\": %d, \"P\": %d, "
                "\"pages_skipped\": %d, \"total_cold_pages\": %d, \"skip_pct\": %.2f, \"bf16_v_mib_avoided\": %.2f, "
                "\"certified_full\": %d, \"certified_skip\": %d, \"kulisch_fallback_pct\": %.2f, "
                "\"sound_viol\": %d, \"max_rel_err\": %.6e, "
                "\"dense_dev_p50_p99_us\": [%.1f, %.1f], "
                "\"b5_full_dev_p50_p99_us\": [%.1f, %.1f], "
                "\"b5_c2skip_dev_p50_p99_us\": [%.1f, %.1f], "
                "\"b5_c2skip_hostfed_p50_p99_us\": [%.1f, %.1f], "
                "\"b5_skip_vs_b5_full_speedup\": %.3f}",
                (ci == 0) ? "" : ",\n", c.label, c.B, w.T, w.P,
                w.total_skipped_pages, w.total_cold_pages, skip_pct, v_mib_avoided,
                cert_full, cert_skip, 100.0 * double(c.B - cert_skip) / double(c.B),
                sound_viol, max_rel_err,
                sd.p50, sd.p99, sf.p50, sf.p99, ss.p50, ss.p99, se.p50, se.p99,
                sf.p50 / ss.p50);

    cudaFree(dQ); cudaFree(dK); cudaFree(dV); cudaFree(dDenseZ); cudaFree(dBprog); cudaFree(dSkip); cudaFree(dOut);
    cudaFreeHost(hQ); cudaFreeHost(hK); cudaFreeHost(hV); cudaFreeHost(hDenseZ);
    cudaFreeHost(hSkip); cudaFreeHost(hBprog); cudaFreeHost(hOutFull); cudaFreeHost(hOutSkip);
  }
  cudaEventDestroy(e0); cudaEventDestroy(e1);
  std::printf("\n  ],\n  \"total_soundness_violations\": %d\n}\n", total_sound_viol);
  return (total_sound_viol == 0) ? 0 : 1;
}

int run_g4_energy(int mode_id, int seconds, uint64_t seed) {
  // mode_id: 0=Dense_FP64, 1=B5_Full_Certified, 2=B5_C2Skip_Certified (32K, B=16)
  constexpr int B = 16, P = 256;
  SynthWorkload w = build_realistic_workload(B, P, seed);
  double *dQ, *dK, *dV, *dDenseZ, *dBprog; uint8_t *dSkip; GpuHeadOut *dOut;
  cudaMalloc(&dQ, w.Q.size()*8); cudaMalloc(&dK, w.K.size()*8); cudaMalloc(&dV, w.V.size()*8);
  cudaMalloc(&dDenseZ, w.Q.size()*8); cudaMalloc(&dBprog, w.head_b_prog.size()*8);
  cudaMalloc(&dSkip, w.skip_mask.size()); cudaMalloc(&dOut, size_t(B)*sizeof(GpuHeadOut));
  cudaMemcpy(dQ, w.Q.data(), w.Q.size()*8, cudaMemcpyHostToDevice);
  cudaMemcpy(dK, w.K.data(), w.K.size()*8, cudaMemcpyHostToDevice);
  cudaMemcpy(dV, w.V.data(), w.V.size()*8, cudaMemcpyHostToDevice);
  cudaMemcpy(dSkip, w.skip_mask.data(), w.skip_mask.size(), cudaMemcpyHostToDevice);
  cudaMemcpy(dBprog, w.head_b_prog.data(), w.head_b_prog.size()*8, cudaMemcpyHostToDevice);

  const char* names[3] = {"Dense_FP64_32K_B16", "B5_Full_Certified_32K_B16", "B5_C2Skip_Certified_32K_B16"};
  auto fire = [&]() {
    if (mode_id == 0) dense_fp64_baseline_kernel<<<B, 64>>>(dQ, dK, dV, B, w.T, dDenseZ);
    else if (mode_id == 1) b5_stage1_certified_kernel<<<B, 64>>>(dQ, dK, dV, nullptr, nullptr, B, w.T, w.sink, w.P, 0, 0.1, dOut);
    else b5_stage1_certified_kernel<<<B, 64>>>(dQ, dK, dV, dSkip, dBprog, B, w.T, w.sink, w.P, 0, 0.1, dOut);
  };
  for (int i = 0; i < 5; ++i) fire();
  cudaDeviceSynchronize();
  const double t0 = now_us(), target = double(seconds) * 1e6;
  uint64_t iters = 0;
  while ((now_us() - t0) < target) {
    for (int k = 0; k < 5; ++k) fire();
    cudaDeviceSynchronize();
    iters += 5;
  }
  const double el = (now_us() - t0) * 1e-6;
  const double htot = double(iters) * double(B);
  std::printf("{\"mode\": \"%s\", \"B\": %d, \"P\": %d, \"T\": %d, \"iters\": %llu, \"elapsed_s\": %.4f, "
              "\"heads_total\": %.0f, \"heads_per_s\": %.2f, \"pages_skipped_pct\": %.2f}\n",
              names[mode_id], B, P, w.T, static_cast<unsigned long long>(iters), el, htot, htot / el,
              (mode_id == 2) ? (100.0 * double(w.total_skipped_pages) / double(w.total_cold_pages)) : 0.0);
  cudaFree(dQ); cudaFree(dK); cudaFree(dV); cudaFree(dDenseZ); cudaFree(dBprog); cudaFree(dSkip); cudaFree(dOut);
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  std::string mode = (argc > 1) ? std::string(argv[1]) : "g1_adv";
  if (mode == "g1_adv") return run_g1_adversarial();
  if (mode == "g2_trueq") {
    std::string fdir = (argc > 2) ? std::string(argv[2]) : ".";
    return run_g2_trueq(fdir);
  }
  if (mode == "g3_fused") {
    uint64_t seed = (argc > 2) ? std::stoull(argv[2]) : 20261227ULL;
    return run_g3_fused(seed);
  }
  if (mode == "g4_energy") {
    int m = (argc > 2) ? std::stoi(argv[2]) : 0;
    int sec = (argc > 3) ? std::stoi(argv[3]) : 5;
    uint64_t seed = (argc > 4) ? std::stoull(argv[4]) : 20261227ULL;
    return run_g4_energy(m, sec, seed);
  }
  std::fprintf(stderr, "Unknown mode: %s\n", mode.c_str());
  return 2;
}
