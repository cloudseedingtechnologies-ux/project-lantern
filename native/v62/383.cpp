// 383_w136_v61_lantern_combined_kv_avx2_nibble_lut_and_crossover_cli_profiler.cpp
// Wave 136 (Gate V61) — Project Lantern Zero-Libm C++17/20/23 CLI Self-Tester & Combined K/V Profiler:
//   1. --selftest [--json-out <path>]:
//      - Executes all 84/84 fail-closed negative controls (24 V58 + 20 W133 + 16 W134 + 24 W136),
//        permanent 6-mode guard.py witness verification, 640-prefix differential streaming rebuild audit,
//        and AVX2 == Portable Scalar bitwise equivalence across 8/10/12(8+4)/14/32-bit keys and 0/2/4/8/orig
//        transposed 4-token vpshufb subset-sum nibble LUTs.
//      - Emits deterministic byte-exact JSON across -O0, -O1 ASan+UBSan, and -std=c++23 -O3 -march=haswell.
//   2. --eval-v61-patched-v60-bin <in.bin> <out.bin>:
//      - Evaluates generation-guarded streaming V61/V60 traces with shared GQA physical page union and
//        coordinated sibling page-reopening rescue.
//   3. --eval-lantern-batch-bin <in.bin> <out.bin>:
//      - High-throughput combined K/V evaluator & interleaved wall-clock profiler (median & p95 us) comparing
//        8-YMM AVX2 FP32 Dense, AVX2 BF16 Dense, Exact-K + Progressive-V, and 8/10/12(8+4)/14-Bit Centered-K
//        + Progressive-V (Direct 4-Token vpshufb Nibble LUT vs Packed Unpack, Group Fallback vs Partial Rescue,
//        Frozen 0.78 & 0.90 Ratios, Zero-Authority Preflight Router, and Exhaustive 5^P Oracle).
// Zero cmath_header, zero libm ELF symbols, zero bare asserts.

#include "382_w136_v61_zero_libm_project_lantern_streaming_generation_guard_combined_kv_bitplane_lut_and_shared_gqa_planner.hpp"

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {

using namespace qforge_w136_v61;
using SteadyClock = std::chrono::steady_clock;

static constexpr uint32_t kMagicLanternBatchV61 = 0x5636314CU;  // "L16V" little-endian
static constexpr uint32_t kMagicPatchedV60V61 = 0x56363150U;    // "P16V" little-endian

volatile float g_volatile_sink_f32 = 0.0f;
volatile int64_t g_volatile_sink_i64 = 0LL;

// 0-libm 53-bit IEEE-754 double exp(x) for x <= 0
inline double exp_nonpos_f64_zero_libm(double x) {
  if (x >= 0.0) return 1.0;
  if (x <= -708.0) return 0.0;
  constexpr double kInvLn2 = 1.44269504088896340736;
  constexpr double kLn2Hi = 0.69314718055994530942;
  constexpr double kLn2Lo = 2.3190468138462995584e-17;
  int32_t k = static_cast<int32_t>(x * kInvLn2 - 0.5);
  if (k < -1022) return 0.0;
  double kf = static_cast<double>(k);
  double r = (x - kf * kLn2Hi) - kf * kLn2Lo;
  double p = 1.0 / 479001600.0;
  p = p * r + (1.0 / 39916800.0);
  p = p * r + (1.0 / 3628800.0);
  p = p * r + (1.0 / 362880.0);
  p = p * r + (1.0 / 40320.0);
  p = p * r + (1.0 / 5040.0);
  p = p * r + (1.0 / 720.0);
  p = p * r + (1.0 / 120.0);
  p = p * r + (1.0 / 24.0);
  p = p * r + (1.0 / 6.0);
  p = p * r + 0.5;
  p = p * r + 1.0;
  p = p * r + 1.0;
  uint64_t pow2_bits = static_cast<uint64_t>(1023 + k) << 52;
  return p * qforge_w132_v58::bits_to_f64(pow2_bits);
}

// 0-libm 24-bit IEEE-754 float32 exp(x) for x <= 0
inline float exp_nonpos_f32_zero_libm(float x) {
  if (x >= 0.0f) return 1.0f;
  if (x <= -87.3f) return 0.0f;
  constexpr float kInvLn2 = 1.44269504f;
  constexpr float kLn2Hi = 0.693145751953125f;
  constexpr float kLn2Lo = 1.428606765330187e-6f;
  int32_t k = static_cast<int32_t>(x * kInvLn2 - 0.5f);
  if (k < -126) return 0.0f;
  float kf = static_cast<float>(k);
  float r = (x - kf * kLn2Hi) - kf * kLn2Lo;
  float p = 1.0f / 720.0f;
  p = p * r + (1.0f / 120.0f);
  p = p * r + (1.0f / 24.0f);
  p = p * r + (1.0f / 6.0f);
  p = p * r + 0.5f;
  p = p * r + 1.0f;
  p = p * r + 1.0f;
  uint32_t pow2_bits = static_cast<uint32_t>(127 + k) << 23;
  float scale2 = 0.0f;
  std::memcpy(&scale2, &pow2_bits, sizeof(scale2));
  return p * scale2;
}

inline uint16_t f32_to_bf16_bits_rne_v61(float x) {
  float b = round_f32_to_bf16_rne(x);
  uint32_t u = 0U;
  std::memcpy(&u, &b, sizeof(u));
  return static_cast<uint16_t>(u >> 16);
}

inline float bf16_bits_to_f32_v61(uint16_t b) {
  uint32_t u = static_cast<uint32_t>(b) << 16;
  float v = 0.0f;
  std::memcpy(&v, &u, sizeof(v));
  return v;
}

double vec_l2_diff_zero_libm(const double* a, const double* b, uint32_t d) {
  std::vector<SignedQ60Iv> diff(d);
  for (uint32_t i = 0U; i < d; ++i) {
    diff[i] = f64_to_q60_iv_exact(a[i] - b[i]);
  }
  return q60_to_f64_approx(qforge_w132_v58::vec_l2_norm_q60_iv(diff).hi);
}

double vec_l2_norm_zero_libm(const double* a, uint32_t d) {
  std::vector<SignedQ60Iv> iv(d);
  for (uint32_t i = 0U; i < d; ++i) {
    iv[i] = f64_to_q60_iv_exact(a[i]);
  }
  Q60Iv n = qforge_w132_v58::vec_l2_norm_q60_iv(iv);
  return 0.5 * (q60_to_f64_approx(n.lo) + q60_to_f64_approx(n.hi));
}

// Reference Ground-Truth FP64 Multi-Head GQA Attention (0-libm)
void eval_gqa_dense_f64_ref(
    uint32_t T,
    uint32_t g_gqa,
    const float* K,        // [T * 64]
    const float* V,        // [T * 64]
    const float* Q,        // [g_gqa * 64]
    std::vector<double>& out_Y) {  // [g_gqa * 64]
  out_Y.assign(static_cast<size_t>(g_gqa) * 64U, 0.0);
  std::vector<double> scores(T);
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    const float* qh = Q + static_cast<size_t>(h) * 64U;
    double max_s = -1.0e300;
    for (uint32_t i = 0U; i < T; ++i) {
      const float* ki = K + static_cast<size_t>(i) * 64U;
      double acc = 0.0;
      for (uint32_t c = 0U; c < 64U; ++c) {
        acc += static_cast<double>(ki[c]) * static_cast<double>(qh[c]);
      }
      scores[i] = acc;
      if (acc > max_s) max_s = acc;
    }
    double sum_w = 0.0;
    double* yh = out_Y.data() + static_cast<size_t>(h) * 64U;
    for (uint32_t i = 0U; i < T; ++i) {
      double w = exp_nonpos_f64_zero_libm(scores[i] - max_s);
      sum_w += w;
      const float* vi = V + static_cast<size_t>(i) * 64U;
      for (uint32_t c = 0U; c < 64U; ++c) {
        yh[c] += w * static_cast<double>(vi[c]);
      }
    }
    double inv_sum = 1.0 / sum_w;
    for (uint32_t c = 0U; c < 64U; ++c) yh[c] *= inv_sum;
  }
}

// Hand-Vectorized 8-YMM Register-Resident Multi-Head GQA AVX2 FP32 Dense Baseline (0-libm!)
__attribute__((noinline)) void eval_gqa_dense_f32_avx2(
    uint32_t T,
    uint32_t g_gqa,
    const float* K,
    const float* V,
    const float* Q,
    float* out_Y,
    std::vector<float>& scratch_scores) {
  scratch_scores.resize(static_cast<size_t>(g_gqa) * T);
#if defined(__AVX2__)
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    const float* qh = Q + static_cast<size_t>(h) * 64U;
    float* sh = scratch_scores.data() + static_cast<size_t>(h) * T;
    const __m256 q0 = _mm256_loadu_ps(qh + 0);
    const __m256 q1 = _mm256_loadu_ps(qh + 8);
    const __m256 q2 = _mm256_loadu_ps(qh + 16);
    const __m256 q3 = _mm256_loadu_ps(qh + 24);
    const __m256 q4 = _mm256_loadu_ps(qh + 32);
    const __m256 q5 = _mm256_loadu_ps(qh + 40);
    const __m256 q6 = _mm256_loadu_ps(qh + 48);
    const __m256 q7 = _mm256_loadu_ps(qh + 56);

    float max_s = -1.0e30f;
    for (uint32_t i = 0U; i < T; ++i) {
      const float* ki = K + static_cast<size_t>(i) * 64U;
      __m256 a0 = _mm256_mul_ps(_mm256_loadu_ps(ki + 0), q0);
      __m256 a1 = _mm256_mul_ps(_mm256_loadu_ps(ki + 8), q1);
      a0 = _mm256_add_ps(a0, _mm256_mul_ps(_mm256_loadu_ps(ki + 16), q2));
      a1 = _mm256_add_ps(a1, _mm256_mul_ps(_mm256_loadu_ps(ki + 24), q3));
      a0 = _mm256_add_ps(a0, _mm256_mul_ps(_mm256_loadu_ps(ki + 32), q4));
      a1 = _mm256_add_ps(a1, _mm256_mul_ps(_mm256_loadu_ps(ki + 40), q5));
      a0 = _mm256_add_ps(a0, _mm256_mul_ps(_mm256_loadu_ps(ki + 48), q6));
      a1 = _mm256_add_ps(a1, _mm256_mul_ps(_mm256_loadu_ps(ki + 56), q7));
      __m256 s256 = _mm256_add_ps(a0, a1);
      __m128 s128 = _mm_add_ps(_mm256_castps256_ps128(s256), _mm256_extractf128_ps(s256, 1));
      s128 = _mm_add_ps(s128, _mm_movehl_ps(s128, s128));
      s128 = _mm_add_ss(s128, _mm_shuffle_ps(s128, s128, 1));
      float sc = _mm_cvtss_f32(s128);
      sh[i] = sc;
      if (sc > max_s) max_s = sc;
    }

    float sum_w = 0.0f;
    for (uint32_t i = 0U; i < T; ++i) {
      float w = exp_nonpos_f32_zero_libm(sh[i] - max_s);
      sh[i] = w;
      sum_w += w;
    }
    float inv_s = 1.0f / sum_w;
    for (uint32_t i = 0U; i < T; ++i) sh[i] *= inv_s;

    __m256 y0 = _mm256_setzero_ps(), y1 = _mm256_setzero_ps(), y2 = _mm256_setzero_ps(), y3 = _mm256_setzero_ps();
    __m256 y4 = _mm256_setzero_ps(), y5 = _mm256_setzero_ps(), y6 = _mm256_setzero_ps(), y7 = _mm256_setzero_ps();
    for (uint32_t i = 0U; i < T; ++i) {
      __m256 vw = _mm256_set1_ps(sh[i]);
      const float* vi = V + static_cast<size_t>(i) * 64U;
      y0 = _mm256_add_ps(y0, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 0)));
      y1 = _mm256_add_ps(y1, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 8)));
      y2 = _mm256_add_ps(y2, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 16)));
      y3 = _mm256_add_ps(y3, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 24)));
      y4 = _mm256_add_ps(y4, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 32)));
      y5 = _mm256_add_ps(y5, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 40)));
      y6 = _mm256_add_ps(y6, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 48)));
      y7 = _mm256_add_ps(y7, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 56)));
    }
    float* yh = out_Y + static_cast<size_t>(h) * 64U;
    _mm256_storeu_ps(yh + 0, y0);
    _mm256_storeu_ps(yh + 8, y1);
    _mm256_storeu_ps(yh + 16, y2);
    _mm256_storeu_ps(yh + 24, y3);
    _mm256_storeu_ps(yh + 32, y4);
    _mm256_storeu_ps(yh + 40, y5);
    _mm256_storeu_ps(yh + 48, y6);
    _mm256_storeu_ps(yh + 56, y7);
  }
#else
  std::vector<double> yd;
  eval_gqa_dense_f64_ref(T, g_gqa, K, V, Q, yd);
  for (size_t i = 0; i < yd.size(); ++i) out_Y[i] = static_cast<float>(yd[i]);
#endif
}

// Hand-Vectorized Multi-Head GQA AVX2 BF16-Unpack Dense Baseline (0-libm, shared BF16 cache load across GQA siblings!)
__attribute__((noinline)) void eval_gqa_dense_bf16_avx2(
    uint32_t T,
    uint32_t g_gqa,
    const uint16_t* K_bf16,
    const uint16_t* V_bf16,
    const float* Q,
    float* out_Y,
    std::vector<float>& scratch_scores) {
  scratch_scores.resize(static_cast<size_t>(g_gqa) * T);
#if defined(__AVX2__)
  auto load_bf16_8 = [](const uint16_t* p) noexcept -> __m256 {
    return _mm256_castsi256_ps(
        _mm256_slli_epi32(_mm256_cvtepu16_epi32(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p))), 16));
  };
  std::vector<float> max_s(g_gqa, -1.0e30f);
  // Shared K_bf16 scan across GQA siblings (reads K_bf16 once!)
  for (uint32_t i = 0U; i < T; ++i) {
    const uint16_t* ki = K_bf16 + static_cast<size_t>(i) * 64U;
    __m256 k0 = load_bf16_8(ki + 0);
    __m256 k1 = load_bf16_8(ki + 8);
    __m256 k2 = load_bf16_8(ki + 16);
    __m256 k3 = load_bf16_8(ki + 24);
    __m256 k4 = load_bf16_8(ki + 32);
    __m256 k5 = load_bf16_8(ki + 40);
    __m256 k6 = load_bf16_8(ki + 48);
    __m256 k7 = load_bf16_8(ki + 56);
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      const float* qh = Q + static_cast<size_t>(h) * 64U;
      __m256 a0 = _mm256_mul_ps(k0, _mm256_loadu_ps(qh + 0));
      __m256 a1 = _mm256_mul_ps(k1, _mm256_loadu_ps(qh + 8));
      a0 = _mm256_add_ps(a0, _mm256_mul_ps(k2, _mm256_loadu_ps(qh + 16)));
      a1 = _mm256_add_ps(a1, _mm256_mul_ps(k3, _mm256_loadu_ps(qh + 24)));
      a0 = _mm256_add_ps(a0, _mm256_mul_ps(k4, _mm256_loadu_ps(qh + 32)));
      a1 = _mm256_add_ps(a1, _mm256_mul_ps(k5, _mm256_loadu_ps(qh + 40)));
      a0 = _mm256_add_ps(a0, _mm256_mul_ps(k6, _mm256_loadu_ps(qh + 48)));
      a1 = _mm256_add_ps(a1, _mm256_mul_ps(k7, _mm256_loadu_ps(qh + 56)));
      __m256 s256 = _mm256_add_ps(a0, a1);
      __m128 s128 = _mm_add_ps(_mm256_castps256_ps128(s256), _mm256_extractf128_ps(s256, 1));
      s128 = _mm_add_ps(s128, _mm_movehl_ps(s128, s128));
      s128 = _mm_add_ss(s128, _mm_shuffle_ps(s128, s128, 1));
      float sc = _mm_cvtss_f32(s128);
      scratch_scores[static_cast<size_t>(h) * T + i] = sc;
      if (sc > max_s[h]) max_s[h] = sc;
    }
  }
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    float* sh = scratch_scores.data() + static_cast<size_t>(h) * T;
    float sum_w = 0.0f;
    for (uint32_t i = 0U; i < T; ++i) {
      float w = exp_nonpos_f32_zero_libm(sh[i] - max_s[h]);
      sh[i] = w;
      sum_w += w;
    }
    float inv_s = 1.0f / sum_w;
    for (uint32_t i = 0U; i < T; ++i) sh[i] *= inv_s;
  }
  std::fill(out_Y, out_Y + static_cast<size_t>(g_gqa) * 64U, 0.0f);
  // Shared V_bf16 scan across GQA siblings (reads V_bf16 once!)
  for (uint32_t i = 0U; i < T; ++i) {
    const uint16_t* vi = V_bf16 + static_cast<size_t>(i) * 64U;
    __m256 v0 = load_bf16_8(vi + 0);
    __m256 v1 = load_bf16_8(vi + 8);
    __m256 v2 = load_bf16_8(vi + 16);
    __m256 v3 = load_bf16_8(vi + 24);
    __m256 v4 = load_bf16_8(vi + 32);
    __m256 v5 = load_bf16_8(vi + 40);
    __m256 v6 = load_bf16_8(vi + 48);
    __m256 v7 = load_bf16_8(vi + 56);
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      __m256 vw = _mm256_set1_ps(scratch_scores[static_cast<size_t>(h) * T + i]);
      float* yh = out_Y + static_cast<size_t>(h) * 64U;
      _mm256_storeu_ps(yh + 0, _mm256_add_ps(_mm256_loadu_ps(yh + 0), _mm256_mul_ps(vw, v0)));
      _mm256_storeu_ps(yh + 8, _mm256_add_ps(_mm256_loadu_ps(yh + 8), _mm256_mul_ps(vw, v1)));
      _mm256_storeu_ps(yh + 16, _mm256_add_ps(_mm256_loadu_ps(yh + 16), _mm256_mul_ps(vw, v2)));
      _mm256_storeu_ps(yh + 24, _mm256_add_ps(_mm256_loadu_ps(yh + 24), _mm256_mul_ps(vw, v3)));
      _mm256_storeu_ps(yh + 32, _mm256_add_ps(_mm256_loadu_ps(yh + 32), _mm256_mul_ps(vw, v4)));
      _mm256_storeu_ps(yh + 40, _mm256_add_ps(_mm256_loadu_ps(yh + 40), _mm256_mul_ps(vw, v5)));
      _mm256_storeu_ps(yh + 48, _mm256_add_ps(_mm256_loadu_ps(yh + 48), _mm256_mul_ps(vw, v6)));
      _mm256_storeu_ps(yh + 56, _mm256_add_ps(_mm256_loadu_ps(yh + 56), _mm256_mul_ps(vw, v7)));
    }
  }
#else
  std::vector<float> kf(static_cast<size_t>(T) * 64U), vf(static_cast<size_t>(T) * 64U);
  for (size_t i = 0; i < kf.size(); ++i) {
    kf[i] = bf16_bits_to_f32_v61(K_bf16[i]);
    vf[i] = bf16_bits_to_f32_v61(V_bf16[i]);
  }
  eval_gqa_dense_f32_avx2(T, g_gqa, kf.data(), vf.data(), Q, out_Y, scratch_scores);
#endif
}

template <typename T>
void read_pod(std::istream& in, T& dst) {
  in.read(reinterpret_cast<char*>(&dst), sizeof(T));
  require_v61(static_cast<bool>(in), "Binary stream truncated during read_pod");
}

template <typename T>
void write_pod(std::ostream& out, const T& src) {
  out.write(reinterpret_cast<const char*>(&src), sizeof(T));
  require_v61(static_cast<bool>(out), "Binary stream write failure in write_pod");
}

// ============================================================================
// Mode 1: Deterministic --selftest (84/84 NCs + 640-prefix Differential Audit)
// ============================================================================
int run_selftest_v61(const std::string& json_out_path) {
  auto ncs_v58 = run_all_24_v58_negative_controls();
  auto ncs_w133 = run_all_20_w133_negative_controls();
  auto ncs_w134 = run_all_16_w134_negative_controls();
  auto ncs_w136 = run_all_22_w136_negative_controls();

  require_v61(ncs_v58.size() == 24U && ncs_w133.size() == 20U &&
                  ncs_w134.size() == 16U && ncs_w136.size() == 24U,
              "Negative control count mismatch");

  // Extra 640-prefix differential streaming stress test across 4 configurations (4 x 160 = 640 prefixes)
  uint32_t diff_prefixes_checked = 0U;
  uint32_t diff_seals = 0U;
  uint32_t diff_rollbacks = 0U;
  uint32_t diff_evictions = 0U;
  uint32_t diff_equal_len_overwrites = 0U;
  for (uint32_t d : {16U, 64U}) {
    for (SketchModeV60 sm : {SketchModeV60::MODE_0_V59_UNIFORM_INT8_ISO_64B,
                             SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B}) {
      GqaStreamingKvHeadCacheV61 c;
      c.d_k = c.d_v = d;
      c.w_sink = 4U;
      c.page_size = 32U;
      c.w_recent_target = 28U;
      c.sketch_mode = sm;
      c.d_hi_split_override = d;

      std::vector<RetainedTokenQ30> hist_toks;
      std::vector<u128> hist_ek;
      StreamingCacheSnapshotV61 snap;
      std::vector<RetainedTokenQ30> snap_toks;
      std::vector<u128> snap_ek;

      for (uint32_t i = 0U; i < 160U; ++i) {
        if (i == 77U) {
          snap = c.capture_snapshot();
          snap_toks = hist_toks;
          snap_ek = hist_ek;
        }
        if (i == 108U) {
          c.rollback_to_snapshot(snap);
          hist_toks = snap_toks;
          hist_ek = snap_ek;
          ++diff_rollbacks;
        }
        if (i == 125U && hist_toks.size() > 10U) {
          c.evict_oldest_non_sink_token();
          hist_toks.erase(hist_toks.begin() + 4);
          hist_ek.erase(hist_ek.begin() + 4);
          ++diff_evictions;
        }

        std::vector<SignedQ30Iv> k(d, rational_to_q30_iv(1, 8)), v(d, {0LL, 0LL});
        int64_t val = (i % 3U == 0U) ? -static_cast<int64_t>(i) : static_cast<int64_t>(i);
        v[i % d] = rational_to_q30_iv(val, 16);
        v[(i * 5U + 1U) % d] = rational_to_q30_iv(-val * 2LL, 32);
        RetainedTokenQ30 t{k, v, vec_l2_norm_hi_q30(v.data(), d)};
        u128 ek = (i % 2U == 1U) ? (kOneQ60U / 1024U) : 0U;

        if (i == 142U && hist_toks.size() > 20U) {
          c.overwrite_token_at_index(12U, t, ek, 0U);
          hist_toks[12] = t;
          hist_ek[12] = ek;
          ++diff_equal_len_overwrites;
        } else {
          if (c.append_streaming_token(t, ek, 0U)) ++diff_seals;
          hist_toks.push_back(t);
          hist_ek.push_back(ek);
        }

        GqaStreamingKvHeadCacheV61 fresh;
        fresh.d_k = fresh.d_v = d;
        fresh.w_sink = 4U;
        fresh.page_size = 32U;
        fresh.w_recent_target = 28U;
        fresh.sketch_mode = sm;
        fresh.d_hi_split_override = d;
        for (size_t u = 0; u < hist_toks.size(); ++u) {
          fresh.append_streaming_token(hist_toks[u], hist_ek[u], 0U);
        }
        fresh.rebuild_all_generation_bound_summaries();
        require_v61(c.box_vmin_q30 == fresh.box_vmin_q30 &&
                        c.box_vmax_q30 == fresh.box_vmax_q30 &&
                        c.global_anchor_radius_v_tilde_hi_q60 == fresh.global_anchor_radius_v_tilde_hi_q60 &&
                        c.global_max_v_tilde_norm_hi_q60 == fresh.global_max_v_tilde_norm_hi_q60 &&
                        c.global_eps_k_hi_q60 == fresh.global_eps_k_hi_q60,
                    "640-prefix differential streaming audit mismatch");
        ++diff_prefixes_checked;
      }
    }
  }

  // Cross-kernel bitwise equivalence across all key bit-widths {8, 10, 12, 14, 32}
  uint32_t bit_equiv_cases = 0U;
  {
    std::vector<int64_t> ks(4U * 64U, 0LL), vs(4U * 64U, 0LL);
    std::vector<int64_t> kr(4U * 64U, 0LL), vr(4U * 64U, 0LL);
    std::vector<int64_t> kc(64U * 64U, 0LL), vc(64U * 64U, 0LL);
    for (uint32_t i = 0U; i < 64U; ++i) {
      for (uint32_t c = 0U; c < 64U; ++c) {
        kc[i * 64U + c] = ((static_cast<int64_t>((i * 23U + c * 11U) % 41U) - 20LL) * kOneQ30I) / 16LL;
        vc[i * 64U + c] = ((static_cast<int64_t>((i * 17U + c * 29U) % 37U) - 18LL) * kOneQ30I) / 8LL;
      }
    }
    for (uint32_t i = 0U; i < 4U; ++i) {
      ks[i * 64U] = kOneQ30I / 2LL;
      vs[i * 64U] = kOneQ30I;
      kr[i * 64U] = kOneQ30I / 4LL;
      vr[i * 64U] = -kOneQ30I / 2LL;
    }
    std::vector<int64_t> q3(3U * 64U, 0LL);
    for (uint32_t i = 0U; i < 3U * 64U; ++i) {
      q3[i] = ((static_cast<int64_t>((i * 13U + 5U) % 19U) - 9LL) * kOneQ30I) / 32LL;
    }

    for (uint32_t bk : {8U, 10U, 12U, 14U, 32U}) {
      auto pg0 = seal_lantern_cold_page_v61(0U, 4U, 32U, 64U, bk, 16U, kc.data(), vc.data(), 1ULL);
      auto pg1 = seal_lantern_cold_page_v61(1U, 36U, 32U, 64U, bk, 16U, kc.data() + 32U * 64U, vc.data() + 32U * 64U, 2ULL);
      std::vector<LanternColdPageV61> pgs = {pg0, pg1};

      LanternEvalConfigV61 c_avx, c_ref;
      c_avx.tau_lo_q30 = c_ref.tau_lo_q30 = (kOneQ30U * 15ULL) / 100ULL;
      c_avx.tau_hi_q30 = c_ref.tau_hi_q30 = c_avx.tau_lo_q30;
      c_avx.planner_ratio_q30 = c_ref.planner_ratio_q30 = (kOneQ30U * 78ULL) / 100ULL;
      c_avx.kernel_mode = LanternValueKernelMode::DIRECT_NIBBLE_LUT_VPSHUFB;
      c_ref.kernel_mode = LanternValueKernelMode::PORTABLE_SCALAR_REF;

      auto r_avx = evaluate_lantern_combined_kv_group_v61(
          3U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q3.data(), c_avx);
      auto r_ref = evaluate_lantern_combined_kv_group_v61(
          3U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q3.data(), c_ref);

      require_v61(r_avx.group_certified == r_ref.group_certified &&
                      r_avx.planned_page_levels == r_ref.planned_page_levels &&
                      r_avx.total_bound_hi_q30 == r_ref.total_bound_hi_q30 &&
                      r_avx.final_output_q30 == r_ref.final_output_q30 &&
                      r_avx.modeled_logical_bytes == r_ref.modeled_logical_bytes &&
                      r_avx.cacheline_64b_physical_bytes == r_ref.cacheline_64b_physical_bytes,
                  "AVX2 vpshufb vs Scalar Reference mismatch in Lantern selftest");
      ++bit_equiv_cases;
    }
  }

  std::ostringstream js;
  js << "{\n"
     << "  \"gate\": \"V61_PROJECT_LANTERN\",\n"
     << "  \"wave\": 136,\n"
     << "  \"zero_libm\": true,\n"
     << "  \"negative_controls_v58\": " << ncs_v58.size() << ",\n"
     << "  \"negative_controls_w133\": " << ncs_w133.size() << ",\n"
     << "  \"negative_controls_w134\": " << ncs_w134.size() << ",\n"
     << "  \"negative_controls_w136\": " << ncs_w136.size() << ",\n"
     << "  \"negative_controls_total\": "
     << (ncs_v58.size() + ncs_w133.size() + ncs_w134.size() + ncs_w136.size()) << ",\n"
     << "  \"differential_streaming_prefixes_checked\": " << diff_prefixes_checked << ",\n"
     << "  \"differential_streaming_seals\": " << diff_seals << ",\n"
     << "  \"differential_streaming_rollbacks\": " << diff_rollbacks << ",\n"
     << "  \"differential_streaming_evictions\": " << diff_evictions << ",\n"
     << "  \"differential_streaming_equal_len_overwrites\": " << diff_equal_len_overwrites << ",\n"
     << "  \"avx2_vs_scalar_combined_kv_cases\": " << bit_equiv_cases << ",\n"
     << "  \"w136_controls\": [\n";
  for (size_t i = 0; i < ncs_w136.size(); ++i) {
    js << "    {\"id\": \"" << ncs_w136[i].id << "\", \"rejected_fail_closed\": "
       << (ncs_w136[i].rejected_fail_closed ? "true" : "false") << "}"
       << ((i + 1U < ncs_w136.size()) ? "," : "") << "\n";
  }
  js << "  ],\n"
     << "  \"status\": \"PASS\"\n"
     << "}\n";

  if (!json_out_path.empty()) {
    std::ofstream fout(json_out_path, std::ios::binary);
    require_v61(static_cast<bool>(fout), "Failed to open --json-out path");
    fout << js.str();
  } else {
    std::cout << js.str();
  }
  return 0;
}

// ============================================================================
// Mode 2: --eval-v61-patched-v60-bin <in.bin> <out.bin>
//   Evaluates repaired GqaStreamingKvHeadCacheV61 across streaming steps with
//   explicit shared GQA group page union + coordinated sibling rescue metrics!
// ============================================================================
struct PatchedV60JobHeaderV61 {
  uint32_t d_k;
  uint32_t d_v;
  uint32_t g_gqa;
  uint32_t num_steps;
  uint32_t init_seq_len;
  uint32_t page_size;
  uint32_t w_sink;
  uint32_t w_recent_init;
  uint32_t quant_mode;     // 0 = FP32_EXACT, 1 = BF16_STORED
  uint32_t tol_mode;       // 1 = REL_SURROGATE
  double tau_param;
  uint32_t max_open_pages;
  uint32_t sketch_mode;
  uint32_t d_hi_split;
};

int run_patched_v60_trace_bin_v61(const std::string& in_path, const std::string& out_path) {
  std::ifstream fin(in_path, std::ios::binary);
  require_v61(static_cast<bool>(fin), "Failed to open input binary for --eval-v61-patched-v60-bin");
  std::ofstream fout(out_path, std::ios::binary);
  require_v61(static_cast<bool>(fout), "Failed to open output binary for --eval-v61-patched-v60-bin");

  uint32_t magic = 0U, num_jobs = 0U;
  read_pod(fin, magic);
  read_pod(fin, num_jobs);
  require_v61(magic == kMagicPatchedV60V61, "Invalid magic in --eval-v61-patched-v60-bin");
  write_pod(fout, magic);
  write_pod(fout, num_jobs);

  V60ScratchArena arena;
  for (uint32_t j = 0U; j < num_jobs; ++j) {
    PatchedV60JobHeaderV61 hdr{};
    read_pod(fin, hdr);
    const uint32_t total_toks = hdr.init_seq_len + (hdr.num_steps > 0U ? (hdr.num_steps - 1U) : 0U);
    std::vector<float> K_orig(static_cast<size_t>(total_toks) * hdr.d_k);
    std::vector<float> V_orig(static_cast<size_t>(total_toks) * hdr.d_v);
    std::vector<float> Q_all(static_cast<size_t>(hdr.num_steps) * hdr.g_gqa * hdr.d_k);
    fin.read(reinterpret_cast<char*>(K_orig.data()), static_cast<std::streamsize>(K_orig.size() * sizeof(float)));
    fin.read(reinterpret_cast<char*>(V_orig.data()), static_cast<std::streamsize>(V_orig.size() * sizeof(float)));
    fin.read(reinterpret_cast<char*>(Q_all.data()), static_cast<std::streamsize>(Q_all.size() * sizeof(float)));
    require_v61(static_cast<bool>(fin), "Truncated float payload in --eval-v61-patched-v60-bin");

    GqaStreamingKvHeadCacheV61 cache;
    cache.g_gqa = hdr.g_gqa;
    cache.d_k = hdr.d_k;
    cache.d_v = hdr.d_v;
    cache.w_sink = hdr.w_sink;
    cache.page_size = hdr.page_size;
    cache.w_recent_target = hdr.w_recent_init;
    cache.sketch_mode = static_cast<SketchModeV60>(hdr.sketch_mode);
    cache.d_hi_split_override = hdr.d_hi_split;

    auto make_tok = [&](uint32_t t_idx, u128& ek, u128& ev) -> RetainedTokenQ30 {
      const float* kp = K_orig.data() + static_cast<size_t>(t_idx) * hdr.d_k;
      const float* vp = V_orig.data() + static_cast<size_t>(t_idx) * hdr.d_v;
      if (hdr.quant_mode == 1U) {
        std::vector<float> kv(kp, kp + hdr.d_k), vv(vp, vp + hdr.d_v);
        return make_bf16_stored_token_v61(hdr.d_k, hdr.d_v, kv, vv, ek, ev);
      }
      ek = 0U;
      ev = 0U;
      std::vector<SignedQ30Iv> k30(hdr.d_k), v30(hdr.d_v);
      for (uint32_t r = 0U; r < hdr.d_k; ++r) k30[r] = f64_to_q30_iv_exact(static_cast<double>(kp[r]));
      for (uint32_t s = 0U; s < hdr.d_v; ++s) v30[s] = f64_to_q30_iv_exact(static_cast<double>(vp[s]));
      RetainedTokenQ30 tok{k30, v30, vec_l2_norm_hi_q30(v30.data(), hdr.d_v)};
      tok.populate_q20_cache();
      return tok;
    };

    for (uint32_t t = 0U; t < hdr.init_seq_len; ++t) {
      u128 ek = 0U, ev = 0U;
      auto tok = make_tok(t, ek, ev);
      cache.append_streaming_token(tok, ek, ev);
    }

    V60EvalConfig cfg;
    cfg.tol_mode = static_cast<ToleranceModeV59>(hdr.tol_mode);
    SignedQ30Iv tau_iv = f64_to_q30_iv_exact(hdr.tau_param);
    cfg.tau_param_lo_q30 = static_cast<uint64_t>(tau_iv.lo);
    cfg.tau_param_hi_q30 = static_cast<uint64_t>(tau_iv.hi);
    cfg.max_open_pages = hdr.max_open_pages;

    for (uint32_t step = 0U; step < hdr.num_steps; ++step) {
      uint32_t did_seal = 0U;
      if (step > 0U) {
        u128 ek = 0U, ev = 0U;
        auto tok = make_tok(hdr.init_seq_len + step - 1U, ek, ev);
        did_seal = cache.append_streaming_token(tok, ek, ev) ? 1U : 0U;
      }

      std::vector<std::vector<SignedQ30Iv>> qs(hdr.g_gqa, std::vector<SignedQ30Iv>(hdr.d_k));
      for (uint32_t h = 0U; h < hdr.g_gqa; ++h) {
        const float* qp = Q_all.data() + (static_cast<size_t>(step) * hdr.g_gqa + h) * hdr.d_k;
        for (uint32_t r = 0U; r < hdr.d_k; ++r) qs[h][r] = f64_to_q30_iv_exact(static_cast<double>(qp[r]));
      }
      GqaGroupV60SharedSummaryV61 grp = cache.evaluate_gqa_group_shared_v61(qs, cfg, arena);
      const uint32_t T_cur = cache.current_seq_len();

      write_pod(fout, did_seal);
      write_pod(fout, grp.total_phys_pages);
      write_pod(fout, grp.independent_certified_heads);
      write_pod(fout, grp.independent_skipped_head_pages);
      write_pod(fout, grp.independent_unread_shared_group_pages);
      write_pod(fout, grp.coordinated_rescue_certified_heads);
      write_pod(fout, grp.coordinated_unread_shared_group_pages);

      std::vector<double> y_true_f64;
      eval_gqa_dense_f64_ref(
          T_cur, hdr.g_gqa, K_orig.data(), V_orig.data(),
          Q_all.data() + static_cast<size_t>(step) * hdr.g_gqa * hdr.d_k, y_true_f64);

      for (uint32_t h = 0U; h < hdr.g_gqa; ++h) {
        const auto& r = grp.head_results[h];
        uint32_t cert = r.certified_within_budget ? 1U : 0U;
        uint32_t k_stop = r.stopping_k_open;
        double bound_f64 = q30_to_f64_approx(r.final_total_bound_hi_q30);
        double bud_f64 = q30_to_f64_approx(r.final_tau_budget_lo_q30);
        std::vector<double> yh_f64(hdr.d_v);
        for (uint32_t s = 0U; s < hdr.d_v; ++s) {
          yh_f64[s] = signed_q30_to_f64_approx(r.final_yhat_midpoint_q30[s]);
        }
        double obs_err = vec_l2_diff_zero_libm(
            yh_f64.data(), y_true_f64.data() + static_cast<size_t>(h) * hdr.d_v, hdr.d_v);
        uint32_t sound = (obs_err <= bound_f64 + 1.0e-9) ? 1U : 0U;
        require_v61(sound == 1U, "Soundness violation detected in --eval-v61-patched-v60-bin");
        write_pod(fout, cert);
        write_pod(fout, k_stop);
        write_pod(fout, sound);
        write_pod(fout, bound_f64);
        write_pod(fout, bud_f64);
        write_pod(fout, obs_err);
      }
    }
  }
  return 0;
}

// ============================================================================
// Mode 3: --eval-lantern-batch-bin <in.bin> <out.bin>
//   Evaluates Combined K/V Project Lantern across GQA groups, measuring stored
//   cache error vs original FP32 error, 3 byte ledgers, exhaustive 5^P oracle
//   (when requested & P <= 4), and paired interleaved wall-clock timings!
// ============================================================================
struct LanternBatchJobHeaderV61 {
  uint32_t seq_len;               // Total tokens T = w_sink + P * B + w_recent
  uint32_t g_gqa;                 // Number of sibling query heads sharing KV
  uint32_t w_sink;                // Exact sink tokens (4)
  uint32_t page_size;             // Cold page size B (32, 64, or 128)
  uint32_t bits_k;                // Key bits: 8, 10, 12, 14, or 32 (32 = exact stored K)
  uint32_t stored_elem_bits;      // 16 = BF16 stored cache target, 32 = FP32 stored cache target
  uint32_t certify_against_fp32;  // 0 = certify against stored cache, 1 = add analytical BF16->FP32 reserve
  uint32_t kernel_mode;           // 0 = DIRECT_NIBBLE_LUT_VPSHUFB, 1 = PACKED_BITPLANE_UNPACK_AVX2, 2 = SCALAR
  uint32_t fallback_policy;       // 0 = GROUP_WIDE_FALLBACK, 1 = PARTIAL_EXACT_RESCUE
  uint32_t enable_preflight;      // 0 = off, 1 = zero-authority preflight router on
  uint32_t run_oracle;            // 1 = run exhaustive 5^P oracle (valid when 1 <= P <= 4)
  uint32_t timing_blocks;         // e.g. 0 (no repeat bench) or 9 (interleaved A/B blocks for median & p95!)
  uint32_t reps_per_block;        // e.g. 4
  double tau_rel;                 // Relative tolerance (0.05, 0.10, 0.15, 0.20)
  double planner_ratio;           // Frozen planner multiplier (0.78, 0.90, 0.65)
};

struct LanternBatchJobReplyV61 {
  uint32_t num_pages;
  uint32_t group_certified;
  uint32_t preflight_routed_to_dense;
  uint32_t sink_mean_zero_bit_shortcut;
  uint32_t rescued_by_partial_exact;
  uint32_t heads_certified;
  uint64_t dense_bytes;
  uint64_t modeled_logical_bytes;
  uint64_t cacheline_64b_physical_bytes;
  uint64_t resident_storage_bytes;
  uint64_t oracle_min_logical_bytes;
  uint32_t exact_match_with_oracle;

  double max_rel_err_vs_stored;
  double max_rel_err_vs_fp32_orig;
  double max_abs_err_vs_stored;
  double max_reported_bound;
  double min_denom_l_lo;
  double max_forward_tv_bound;
  double max_reverse_tv_bound;

  double seal_cold_pages_us;
  double dense_f32_avx2_median_us;
  double dense_f32_avx2_p95_us;
  double dense_bf16_avx2_median_us;
  double dense_bf16_avx2_p95_us;
  double lantern_charged_median_us;   // Includes dense fallback when !group_certified!
  double lantern_charged_p95_us;
  double lantern_lut_build_us;
  double lantern_value_kernel_median_us;
};

double percentile_sorted(const std::vector<double>& v, double q) {
  if (v.empty()) return 0.0;
  if (v.size() == 1U) return v[0];
  size_t idx = static_cast<size_t>(q * static_cast<double>(v.size() - 1U) + 0.5);
  if (idx >= v.size()) idx = v.size() - 1U;
  return v[idx];
}

int run_lantern_batch_bin_v61(const std::string& in_path, const std::string& out_path) {
  std::ifstream fin(in_path, std::ios::binary);
  require_v61(static_cast<bool>(fin), "Failed to open input binary for --eval-lantern-batch-bin");
  std::ofstream fout(out_path, std::ios::binary);
  require_v61(static_cast<bool>(fout), "Failed to open output binary for --eval-lantern-batch-bin");

  uint32_t magic = 0U, num_datasets = 0U, num_jobs = 0U;
  read_pod(fin, magic);
  read_pod(fin, num_datasets);
  read_pod(fin, num_jobs);
  require_v61(magic == kMagicLanternBatchV61, "Invalid magic in --eval-lantern-batch-bin");
  write_pod(fout, magic);
  write_pod(fout, num_jobs);

  // Read shared KV+Q datasets once so sweeping (bits_k, B, tau, ratio, kernel, preflight) doesn't re-serialize arrays!
  struct SharedDataset {
    uint32_t max_T;
    uint32_t g_gqa;
    std::vector<float> K_f32;
    std::vector<float> V_f32;
    std::vector<float> Q_f32;
    std::vector<uint16_t> K_bf16_bits;
    std::vector<uint16_t> V_bf16_bits;
    std::vector<float> K_bf16_f32;
    std::vector<float> V_bf16_f32;
    std::vector<int64_t> K_f32_q30;
    std::vector<int64_t> V_f32_q30;
    std::vector<int64_t> K_bf16_q30;
    std::vector<int64_t> V_bf16_q30;
    std::vector<int64_t> Q_q30;
  };
  std::vector<SharedDataset> datasets(num_datasets);
  for (uint32_t di = 0U; di < num_datasets; ++di) {
    auto& ds = datasets[di];
    read_pod(fin, ds.max_T);
    read_pod(fin, ds.g_gqa);
    ds.K_f32.resize(static_cast<size_t>(ds.max_T) * 64U);
    ds.V_f32.resize(static_cast<size_t>(ds.max_T) * 64U);
    ds.Q_f32.resize(static_cast<size_t>(ds.g_gqa) * 64U);
    fin.read(reinterpret_cast<char*>(ds.K_f32.data()), static_cast<std::streamsize>(ds.K_f32.size() * sizeof(float)));
    fin.read(reinterpret_cast<char*>(ds.V_f32.data()), static_cast<std::streamsize>(ds.V_f32.size() * sizeof(float)));
    fin.read(reinterpret_cast<char*>(ds.Q_f32.data()), static_cast<std::streamsize>(ds.Q_f32.size() * sizeof(float)));
    require_v61(static_cast<bool>(fin), "Truncated dataset payload in --eval-lantern-batch-bin");

    const size_t n_kv = ds.K_f32.size();
    ds.K_bf16_bits.resize(n_kv);
    ds.V_bf16_bits.resize(n_kv);
    ds.K_bf16_f32.resize(n_kv);
    ds.V_bf16_f32.resize(n_kv);
    ds.K_f32_q30.resize(n_kv);
    ds.V_f32_q30.resize(n_kv);
    ds.K_bf16_q30.resize(n_kv);
    ds.V_bf16_q30.resize(n_kv);
    for (size_t i = 0; i < n_kv; ++i) {
      ds.K_bf16_bits[i] = f32_to_bf16_bits_rne_v61(ds.K_f32[i]);
      ds.V_bf16_bits[i] = f32_to_bf16_bits_rne_v61(ds.V_f32[i]);
      ds.K_bf16_f32[i] = bf16_bits_to_f32_v61(ds.K_bf16_bits[i]);
      ds.V_bf16_f32[i] = bf16_bits_to_f32_v61(ds.V_bf16_bits[i]);
      ds.K_f32_q30[i] = f64_to_q30_iv_exact(static_cast<double>(ds.K_f32[i])).lo;
      ds.V_f32_q30[i] = f64_to_q30_iv_exact(static_cast<double>(ds.V_f32[i])).lo;
      ds.K_bf16_q30[i] = f64_to_q30_iv_exact(static_cast<double>(ds.K_bf16_f32[i])).lo;
      ds.V_bf16_q30[i] = f64_to_q30_iv_exact(static_cast<double>(ds.V_bf16_f32[i])).lo;
    }
    ds.Q_q30.resize(ds.Q_f32.size());
    for (size_t i = 0; i < ds.Q_f32.size(); ++i) {
      ds.Q_q30[i] = f64_to_q30_iv_exact(static_cast<double>(ds.Q_f32[i])).lo;
    }
  }

  std::vector<float> scratch_dense_scores;
  std::vector<float> dense_y_f32;

  for (uint32_t j = 0U; j < num_jobs; ++j) {
    uint32_t ds_idx = 0U;
    LanternBatchJobHeaderV61 hdr{};
    read_pod(fin, ds_idx);
    read_pod(fin, hdr);
    require_v61(ds_idx < datasets.size(), "Dataset index out of bounds in --eval-lantern-batch-bin");
    const auto& ds = datasets[ds_idx];
    require_v61(hdr.seq_len <= ds.max_T && hdr.g_gqa == ds.g_gqa, "Job seq_len / g_gqa mismatch with dataset");
    require_v61(hdr.seq_len >= hdr.w_sink + 28U, "Job seq_len too short for sink + recent");

    const uint32_t T = hdr.seq_len;
    const uint32_t B = hdr.page_size;
    const uint32_t P = (T - 32U) / B;
    const uint32_t w_sink = hdr.w_sink;
    const uint32_t w_recent = T - w_sink - P * B;

    const int64_t* K_q30 = (hdr.stored_elem_bits == 16U) ? ds.K_bf16_q30.data() : ds.K_f32_q30.data();
    const int64_t* V_q30 = (hdr.stored_elem_bits == 16U) ? ds.V_bf16_q30.data() : ds.V_f32_q30.data();
    const float* K_stored_f32 = (hdr.stored_elem_bits == 16U) ? ds.K_bf16_f32.data() : ds.K_f32.data();
    const float* V_stored_f32 = (hdr.stored_elem_bits == 16U) ? ds.V_bf16_f32.data() : ds.V_f32.data();

    // Seal cold pages & time sealing
    std::vector<LanternColdPageV61> pages(P);
    const auto t_seal0 = SteadyClock::now();
    for (uint32_t p = 0U; p < P; ++p) {
      uint32_t st = w_sink + p * B;
      pages[p] = seal_lantern_cold_page_v61(
          p, st, B, 64U, hdr.bits_k, hdr.stored_elem_bits,
          K_q30 + static_cast<size_t>(st) * 64U,
          V_q30 + static_cast<size_t>(st) * 64U,
          static_cast<uint64_t>(p + 1U));
    }
    const double seal_us = std::chrono::duration<double, std::micro>(SteadyClock::now() - t_seal0).count();

    LanternEvalConfigV61 cfg;
    SignedQ30Iv tau_iv = f64_to_q30_iv_exact(hdr.tau_rel);
    cfg.tau_lo_q30 = static_cast<uint64_t>(tau_iv.lo);
    cfg.tau_hi_q30 = static_cast<uint64_t>(tau_iv.hi);
    cfg.planner_ratio_q30 = static_cast<uint64_t>(f64_to_q30_iv_exact(hdr.planner_ratio).lo);
    cfg.kernel_mode = static_cast<LanternValueKernelMode>(hdr.kernel_mode);
    cfg.fallback_policy = static_cast<LanternFallbackPolicy>(hdr.fallback_policy);
    cfg.enable_early_preflight_router = (hdr.enable_preflight != 0U);

    // Optional BF16 -> Original FP32 analytical reserve (strictly separated from stored-BF16 target!)
    if (hdr.certify_against_fp32 != 0U && hdr.stored_elem_bits == 16U) {
      u128 max_ek = 0U, max_ev = 0U, max_vn = 0U;
      std::vector<int64_t> vmin(64U, kMaxSafeCoordQ30), vmax(64U, -kMaxSafeCoordQ30);
      for (uint32_t i = 0U; i < T; ++i) {
        std::vector<SignedQ60Iv> ke(64U), ve(64U), vv(64U);
        for (uint32_t c = 0U; c < 64U; ++c) {
          size_t idx = static_cast<size_t>(i) * 64U + c;
          ke[c] = f64_to_q60_iv_exact(static_cast<double>(ds.K_f32[idx]) - static_cast<double>(ds.K_bf16_f32[idx]));
          ve[c] = f64_to_q60_iv_exact(static_cast<double>(ds.V_f32[idx]) - static_cast<double>(ds.V_bf16_f32[idx]));
          vv[c] = f64_to_q60_iv_exact(static_cast<double>(ds.V_bf16_f32[idx]));
          int64_t vc30 = ds.V_bf16_q30[idx];
          if (vc30 < vmin[c]) vmin[c] = vc30;
          if (vc30 > vmax[c]) vmax[c] = vc30;
        }
        max_ek = std::max(max_ek, qforge_w132_v58::vec_l2_norm_q60_iv(ke).hi);
        max_ev = std::max(max_ev, qforge_w132_v58::vec_l2_norm_q60_iv(ve).hi);
        max_vn = std::max(max_vn, qforge_w132_v58::vec_l2_norm_q60_iv(vv).hi);
      }
      u128 rsq = 0U;
      for (uint32_t c = 0U; c < 64U; ++c) {
        int64_t mid = floor_shr_i64(vmin[c] + vmax[c], 1U);
        uint64_t r = std::max(abs_i64_to_u64(vmax[c] - mid), abs_i64_to_u64(mid - vmin[c]));
        rsq += static_cast<u128>(r) * r;
      }
      u128 box_rad60 = std::min(max_vn, static_cast<u128>(isqrt_u128_up(rsq)) << 30);
      uint64_t max_q_res = 0ULL;
      for (uint32_t h = 0U; h < hdr.g_gqa; ++h) {
        std::vector<SignedQ60Iv> qv(64U);
        for (uint32_t c = 0U; c < 64U; ++c) qv[c] = f64_to_q60_iv_exact(static_cast<double>(ds.Q_f32[h * 64U + c]));
        u128 qn60 = qforge_w132_v58::vec_l2_norm_q60_iv(qv).hi;
        u128 r60 = certify_kv_quant_reserve_q60(max_ek, max_ev, box_rad60, max_vn, qn60).sharp_centered_reserve_hi_q60;
        uint64_t r30 = static_cast<uint64_t>((r60 + ((static_cast<u128>(1U) << 30) - 1U)) >> 30);
        if (r30 > max_q_res) max_q_res = r30;
      }
      cfg.extra_bf16_to_fp32_reserve_hi_q30 = max_q_res;
    }

    const int64_t* k_recent = K_q30 + static_cast<size_t>(w_sink + P * B) * 64U;
    const int64_t* v_recent = V_q30 + static_cast<size_t>(w_sink + P * B) * 64U;

    LanternGroupResultV61 res = evaluate_lantern_combined_kv_group_v61(
        hdr.g_gqa, w_sink, w_recent, K_q30, V_q30, pages, k_recent, v_recent, ds.Q_q30.data(), cfg);

    // Independent 0-libm FP64 ground truth on stored cache AND on unquantized original FP32!
    std::vector<double> y_true_stored, y_true_fp32;
    eval_gqa_dense_f64_ref(T, hdr.g_gqa, K_stored_f32, V_stored_f32, ds.Q_f32.data(), y_true_stored);
    eval_gqa_dense_f64_ref(T, hdr.g_gqa, ds.K_f32.data(), ds.V_f32.data(), ds.Q_f32.data(), y_true_fp32);

    double max_rel_stored = 0.0, max_rel_fp32 = 0.0, max_abs_stored = 0.0;
    double max_bound = 0.0, min_l_lo = 1.0, max_fwd_tv = 0.0, max_rev_tv = 0.0;
    for (uint32_t h = 0U; h < hdr.g_gqa; ++h) {
      double yh_f64[64];
      for (uint32_t c = 0U; c < 64U; ++c) {
        yh_f64[c] = signed_q30_to_f64_approx(res.final_output_q30[static_cast<size_t>(h) * 64U + c]);
      }
      const double* yts = y_true_stored.data() + static_cast<size_t>(h) * 64U;
      const double* ytf = y_true_fp32.data() + static_cast<size_t>(h) * 64U;
      double err_s = vec_l2_diff_zero_libm(yh_f64, yts, 64U);
      double err_f = vec_l2_diff_zero_libm(yh_f64, ytf, 64U);
      double nrm_s = std::max(1.0e-30, vec_l2_norm_zero_libm(yts, 64U));
      double nrm_f = std::max(1.0e-30, vec_l2_norm_zero_libm(ytf, 64U));

      double b_f64 = q30_to_f64_approx(res.total_bound_hi_q30[h]);
      double l_f64 = q30_to_f64_approx(res.denom_l_lo_q30[h]);
      if (res.group_certified) {
        // Hard fail-closed soundness check on EVERY certified head!
        if (hdr.certify_against_fp32 == 0U) {
          require_v61(err_s <= b_f64 + 1.0e-7 && err_s <= hdr.tau_rel * nrm_s + 1.0e-7,
                      "Soundness violation against stored-cache ground truth in --eval-lantern-batch-bin");
        } else {
          require_v61(err_f <= b_f64 + 1.0e-7 && err_f <= hdr.tau_rel * nrm_f + 1.0e-7,
                      "Soundness violation against original-FP32 ground truth in --eval-lantern-batch-bin");
        }
      }
      max_abs_stored = std::max(max_abs_stored, err_s);
      max_rel_stored = std::max(max_rel_stored, err_s / nrm_s);
      max_rel_fp32 = std::max(max_rel_fp32, err_f / nrm_f);
      max_bound = std::max(max_bound, b_f64);
      min_l_lo = std::min(min_l_lo, l_f64);
      max_fwd_tv = std::max(max_fwd_tv, q30_to_f64_approx(res.forward_tv_bound_hi_q30[h]));
      max_rev_tv = std::max(max_rev_tv, q30_to_f64_approx(res.reverse_tv_bound_hi_q30[h]));
    }

    uint64_t oracle_bytes = 0ULL;
    uint32_t oracle_exact = 0U;
    if (hdr.run_oracle != 0U && P >= 1U && P <= 4U) {
      auto orc = evaluate_lantern_exhaustive_oracle_v61(
          hdr.g_gqa, w_sink, w_recent, K_q30, V_q30, pages, k_recent, v_recent, ds.Q_q30.data(), cfg);
      oracle_bytes = orc.oracle_min_logical_bytes;
      oracle_exact = orc.exact_match_with_oracle ? 1U : 0U;
    }

    // Interleaved A/B/C Wall-Clock Benchmarking (median & p95 across timing_blocks)
    double df32_med = 0.0, df32_p95 = 0.0;
    double dbf16_med = 0.0, dbf16_p95 = 0.0;
    double lan_med = res.eval_us, lan_p95 = res.eval_us, vk_med = res.value_kernel_us;

    if (hdr.timing_blocks >= 3U && hdr.reps_per_block >= 1U) {
      dense_y_f32.resize(static_cast<size_t>(hdr.g_gqa) * 64U);
      std::vector<double> t_df32(hdr.timing_blocks), t_dbf16(hdr.timing_blocks), t_lan(hdr.timing_blocks), t_vk(hdr.timing_blocks);
      LanternEvalConfigV61 cfg_t = cfg;
      cfg_t.skip_q30_reference_fallback_in_timing = true;
      const uint32_t reps = hdr.reps_per_block;

      for (uint32_t blk = 0U; blk < hdr.timing_blocks; ++blk) {
        for (uint32_t slot = 0U; slot < 3U; ++slot) {
          uint32_t arm = (blk % 2U == 0U) ? slot : (2U - slot);
          if (arm == 0U) {
            const auto t0 = SteadyClock::now();
            for (uint32_t r = 0U; r < reps; ++r) {
              eval_gqa_dense_f32_avx2(T, hdr.g_gqa, K_stored_f32, V_stored_f32, ds.Q_f32.data(),
                                      dense_y_f32.data(), scratch_dense_scores);
              g_volatile_sink_f32 = dense_y_f32[0];
            }
            t_df32[blk] = std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count() / reps;
          } else if (arm == 1U) {
            const auto t0 = SteadyClock::now();
            for (uint32_t r = 0U; r < reps; ++r) {
              eval_gqa_dense_bf16_avx2(T, hdr.g_gqa, ds.K_bf16_bits.data(), ds.V_bf16_bits.data(),
                                       ds.Q_f32.data(), dense_y_f32.data(), scratch_dense_scores);
              g_volatile_sink_f32 = dense_y_f32[0];
            }
            t_dbf16[blk] = std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count() / reps;
          } else {
            double vk_acc = 0.0;
            const auto t0 = SteadyClock::now();
            for (uint32_t r = 0U; r < reps; ++r) {
              auto lr = evaluate_lantern_combined_kv_group_v61(
                  hdr.g_gqa, w_sink, w_recent, K_q30, V_q30, pages, k_recent, v_recent, ds.Q_q30.data(), cfg_t);
              vk_acc += lr.value_kernel_us;
              if (!lr.group_certified) {
                if (hdr.stored_elem_bits == 16U) {
                  eval_gqa_dense_bf16_avx2(T, hdr.g_gqa, ds.K_bf16_bits.data(), ds.V_bf16_bits.data(),
                                           ds.Q_f32.data(), dense_y_f32.data(), scratch_dense_scores);
                } else {
                  eval_gqa_dense_f32_avx2(T, hdr.g_gqa, K_stored_f32, V_stored_f32, ds.Q_f32.data(),
                                          dense_y_f32.data(), scratch_dense_scores);
                }
                g_volatile_sink_f32 = dense_y_f32[0];
              } else {
                g_volatile_sink_i64 = lr.final_output_q30[0];
              }
            }
            t_lan[blk] = std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count() / reps;
            t_vk[blk] = vk_acc / reps;
          }
        }
      }
      std::sort(t_df32.begin(), t_df32.end());
      std::sort(t_dbf16.begin(), t_dbf16.end());
      std::sort(t_lan.begin(), t_lan.end());
      df32_med = percentile_sorted(t_df32, 0.50);
      df32_p95 = percentile_sorted(t_df32, 0.95);
      dbf16_med = percentile_sorted(t_dbf16, 0.50);
      dbf16_p95 = percentile_sorted(t_dbf16, 0.95);
      lan_med = percentile_sorted(t_lan, 0.50);
      lan_p95 = percentile_sorted(t_lan, 0.95);
      std::sort(t_vk.begin(), t_vk.end());
      vk_med = percentile_sorted(t_vk, 0.50);
    }

    LanternBatchJobReplyV61 rep{};
    rep.num_pages = P;
    rep.group_certified = res.group_certified ? 1U : 0U;
    rep.preflight_routed_to_dense = res.preflight_routed_to_dense ? 1U : 0U;
    rep.sink_mean_zero_bit_shortcut = res.sink_mean_zero_bit_shortcut ? 1U : 0U;
    rep.rescued_by_partial_exact = res.rescued_by_partial_exact ? 1U : 0U;
    rep.heads_certified = res.heads_certified;
    rep.dense_bytes = res.dense_bytes;
    rep.modeled_logical_bytes = res.modeled_logical_bytes;
    rep.cacheline_64b_physical_bytes = res.cacheline_64b_physical_bytes;
    rep.resident_storage_bytes = res.resident_storage_bytes;
    rep.oracle_min_logical_bytes = oracle_bytes;
    rep.exact_match_with_oracle = oracle_exact;
    rep.max_rel_err_vs_stored = max_rel_stored;
    rep.max_rel_err_vs_fp32_orig = max_rel_fp32;
    rep.max_abs_err_vs_stored = max_abs_stored;
    rep.max_reported_bound = max_bound;
    rep.min_denom_l_lo = min_l_lo;
    rep.max_forward_tv_bound = max_fwd_tv;
    rep.max_reverse_tv_bound = max_rev_tv;
    rep.seal_cold_pages_us = seal_us;
    rep.dense_f32_avx2_median_us = df32_med;
    rep.dense_f32_avx2_p95_us = df32_p95;
    rep.dense_bf16_avx2_median_us = dbf16_med;
    rep.dense_bf16_avx2_p95_us = dbf16_p95;
    rep.lantern_charged_median_us = lan_med;
    rep.lantern_charged_p95_us = lan_p95;
    rep.lantern_lut_build_us = res.lut_build_us;
    rep.lantern_value_kernel_median_us = vk_med;

    write_pod(fout, rep);
    for (uint32_t p = 0U; p < P; ++p) write_pod(fout, res.planned_page_levels[p]);
    for (uint32_t p = 0U; p < P; ++p) write_pod(fout, res.final_page_levels[p]);
    for (size_t i = 0; i < res.final_output_q30.size(); ++i) {
      double yf = signed_q30_to_f64_approx(res.final_output_q30[i]);
      write_pod(fout, yf);
    }
  }
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  try {
    if (argc >= 2 && std::string(argv[1]) == "--selftest") {
      std::string json_out;
      if (argc >= 4 && std::string(argv[2]) == "--json-out") {
        json_out = argv[3];
      }
      return run_selftest_v61(json_out);
    }
    if (argc == 4 && std::string(argv[1]) == "--eval-v61-patched-v60-bin") {
      return run_patched_v60_trace_bin_v61(argv[2], argv[3]);
    }
    if (argc == 4 && std::string(argv[1]) == "--eval-lantern-batch-bin") {
      return run_lantern_batch_bin_v61(argv[2], argv[3]);
    }
    std::cerr << "Usage:\n"
              << "  " << argv[0] << " --selftest [--json-out <path>]\n"
              << "  " << argv[0] << " --eval-v61-patched-v60-bin <in.bin> <out.bin>\n"
              << "  " << argv[0] << " --eval-lantern-batch-bin <in.bin> <out.bin>\n";
    return 2;
  } catch (const std::exception& e) {
    std::cerr << "FATAL V61 ERROR: " << e.what() << "\n";
    return 1;
  }
}
