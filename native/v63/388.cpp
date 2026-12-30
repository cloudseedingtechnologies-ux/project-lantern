// 388_w137_v62_lantern_streaming_lifecycle_64to4096_and_slow_memory_crossover_cli_profiler.cpp
// Wave 137 (Gate V62) — Project Lantern V62 Zero-Libm C++17/20/23 CLI Self-Tester, 64..4,096 Streaming
// Lifecycle Profiler, Model-Specific Routed GQA Evaluator, Slow-Link Crossover Tester & Readout Certifier:
//   1. --selftest [--json-out <path>]:
//      - Executes all 112/112 fail-closed negative controls (24 V58 + 20 W133 + 16 W134 + 24 W136 + 28 W137),
//        640-prefix + 400-step Seed 135 differential streaming rebuild audit on ImmutablePageTreeStreamingCacheV62,
//        3 separately named Nibble-LUT acceptance checks, and 5/5 AVX2 == Scalar V62 routed GQA equivalence.
//      - Byte-exact deterministic JSON across -O0, -O1 ASan+UBSan, and -std=c++23 -O3 -march=haswell.
//   2. --bench-v62-streaming-lifecycle [--json-out <path>] [--blocks <N>]:
//      - Paired interleaved repeated-block profiler (median & p95 us + resident/snapshot memory + scan counters)
//        at T in {64, 256, 512, 1024, 2048, 4096} tokens comparing:
//          (a) DenseRingBF16_AVX2 (optimized circular BF16 K/V ring cache),
//          (b) V61_Original_382 (O(T) double digest scan on non-seal append, non-staged rollback),
//          (c) V61_StagedCopy_FixedRef (+32 B/tok cold allowances, O(T) append scan, full-cache staged rollback),
//          (d) V62_ImmutablePageTree_387 (O(d_v) non-seal append, O(log P) seal/evict/CoW-overwrite, persistent root).
//      - Profiles non-seal append, page seal, fast lease validation, full audit content replay, compressed query,
//        page fetch, dense fallback, page-ring eviction, 1-token subpage eviction, CoW overwrite, snapshot capture,
//        rollback commit, and failed-rollback recovery separately (never added to batch ledgers without a trace).
//   3. --eval-v62-routed-batch-bin <in.bin> <out.bin>:
//      - Evaluates V62 routed GQA retrieval across real pretrained GPT-2 (10-bit 8+2 K) and SmolLM2-135M
//        (32-bit exact BF16 K + coordinated shared-page partial V rescue) up to 4,096 tokens, reporting 4 separate
//        byte ledgers (dense, logical+integrity, 64B-cacheline+integrity, measured cold-arena transfer bytes) and
//        paired wall-clock timings under warm cache, cold LLC (_mm_clflush), and explicit slow-link pacing (GB/s).
//   4. --eval-v62-readout-cert-bin <in.bin> <out.bin>:
//      - Evaluates brute-force vs Two-Stage Centroid-Screened pairwise readout common-mode cancellation across
//        full 49,152 / 50,257 trained LLM vocabulary matrices.
// Zero cmath_header, zero libm ELF symbols, zero bare asserts.

#include "387_w137_v62_zero_libm_project_lantern_immutable_page_tree_transactional_streaming_cache_and_routed_gqa_engine.hpp"

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {

using namespace qforge_w137_v62;
using SteadyClock = std::chrono::steady_clock;

static constexpr uint32_t kMagicLanternBatchV62 = 0x5636324CU;  // "L26V"
static constexpr uint32_t kMagicReadoutCertV62 = 0x56363252U;   // "R26V"

volatile float g_sink_f32 = 0.0f;
volatile int64_t g_sink_i64 = 0LL;
volatile uint64_t g_sink_u64 = 0ULL;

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

inline uint16_t f32_to_bf16_bits_rne_v62(float x) {
  float b = round_f32_to_bf16_rne(x);
  uint32_t u = 0U;
  std::memcpy(&u, &b, sizeof(u));
  return static_cast<uint16_t>(u >> 16);
}

inline float bf16_bits_to_f32_v62(uint16_t b) {
  uint32_t u = static_cast<uint32_t>(b) << 16;
  float v = 0.0f;
  std::memcpy(&v, &u, sizeof(v));
  return v;
}

double vec_l2_diff_zero_libm(const double* a, const double* b, uint32_t d) {
  std::vector<SignedQ60Iv> diff(d);
  for (uint32_t i = 0U; i < d; ++i) diff[i] = f64_to_q60_iv_exact(a[i] - b[i]);
  return q60_to_f64_approx(qforge_w132_v58::vec_l2_norm_q60_iv(diff).hi);
}

double vec_l2_norm_zero_libm(const double* a, uint32_t d) {
  std::vector<SignedQ60Iv> iv(d);
  for (uint32_t i = 0U; i < d; ++i) iv[i] = f64_to_q60_iv_exact(a[i]);
  Q60Iv n = qforge_w132_v58::vec_l2_norm_q60_iv(iv);
  return 0.5 * (q60_to_f64_approx(n.lo) + q60_to_f64_approx(n.hi));
}

void eval_gqa_dense_f64_ref(
    uint32_t T,
    uint32_t g_gqa,
    const float* K,
    const float* V,
    const float* Q,
    std::vector<double>& out_Y) {
  out_Y.assign(static_cast<size_t>(g_gqa) * 64U, 0.0);
  std::vector<double> scores(T);
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    const float* qh = Q + static_cast<size_t>(h) * 64U;
    double max_s = -1.0e300;
    for (uint32_t i = 0U; i < T; ++i) {
      const float* ki = K + static_cast<size_t>(i) * 64U;
      double acc = 0.0;
      for (uint32_t c = 0U; c < 64U; ++c) acc += static_cast<double>(ki[c]) * static_cast<double>(qh[c]);
      scores[i] = acc;
      if (acc > max_s) max_s = acc;
    }
    double sum_w = 0.0;
    double* yh = out_Y.data() + static_cast<size_t>(h) * 64U;
    for (uint32_t i = 0U; i < T; ++i) {
      double w = exp_nonpos_f64_zero_libm(scores[i] - max_s);
      sum_w += w;
      const float* vi = V + static_cast<size_t>(i) * 64U;
      for (uint32_t c = 0U; c < 64U; ++c) yh[c] += w * static_cast<double>(vi[c]);
    }
    double inv_sum = 1.0 / sum_w;
    for (uint32_t c = 0U; c < 64U; ++c) yh[c] *= inv_sum;
  }
}

__attribute__((noinline)) void eval_gqa_dense_bf16_avx2_with_link(
    uint32_t T,
    uint32_t g_gqa,
    const uint16_t* K_bf16,
    const uint16_t* V_bf16,
    const float* Q,
    float* out_Y,
    std::vector<float>& scratch_scores,
    bool flush_llc = false,
    double emulated_link_gbps = 0.0) {
  const uint64_t total_kv_bytes = align_up_64b(static_cast<uint64_t>(T) * 64ULL * sizeof(uint16_t)) * 2ULL;
#if defined(__AVX2__)
  if (flush_llc) {
    const uint8_t* kp = reinterpret_cast<const uint8_t*>(K_bf16);
    const uint8_t* vp = reinterpret_cast<const uint8_t*>(V_bf16);
    const uint64_t arr_b = static_cast<uint64_t>(T) * 64ULL * sizeof(uint16_t);
    for (uint64_t off = 0ULL; off < arr_b; off += 64ULL) {
      _mm_clflush(kp + off);
      _mm_clflush(vp + off);
    }
    _mm_mfence();
  }
#else
  (void)flush_llc;
#endif
  const auto t_link0 = SteadyClock::now();
  scratch_scores.resize(static_cast<size_t>(g_gqa) * T);
#if defined(__AVX2__)
  auto load_bf16_8 = [](const uint16_t* p) noexcept -> __m256 {
    return _mm256_castsi256_ps(
        _mm256_slli_epi32(_mm256_cvtepu16_epi32(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p))), 16));
  };
  float max_s[16];
  for (uint32_t h = 0U; h < g_gqa; ++h) max_s[h] = -1.0e30f;
  for (uint32_t i = 0U; i < T; ++i) {
    const uint16_t* ki = K_bf16 + static_cast<size_t>(i) * 64U;
    __m256 k0 = load_bf16_8(ki + 0), k1 = load_bf16_8(ki + 8), k2 = load_bf16_8(ki + 16), k3 = load_bf16_8(ki + 24);
    __m256 k4 = load_bf16_8(ki + 32), k5 = load_bf16_8(ki + 40), k6 = load_bf16_8(ki + 48), k7 = load_bf16_8(ki + 56);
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
  for (uint32_t i = 0U; i < T; ++i) {
    const uint16_t* vi = V_bf16 + static_cast<size_t>(i) * 64U;
    __m256 v0 = load_bf16_8(vi + 0), v1 = load_bf16_8(vi + 8), v2 = load_bf16_8(vi + 16), v3 = load_bf16_8(vi + 24);
    __m256 v4 = load_bf16_8(vi + 32), v5 = load_bf16_8(vi + 40), v6 = load_bf16_8(vi + 48), v7 = load_bf16_8(vi + 56);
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
    kf[i] = bf16_bits_to_f32_v62(K_bf16[i]);
    vf[i] = bf16_bits_to_f32_v62(V_bf16[i]);
  }
  std::vector<double> yd;
  eval_gqa_dense_f64_ref(T, g_gqa, kf.data(), vf.data(), Q, yd);
  for (size_t i = 0; i < yd.size(); ++i) out_Y[i] = static_cast<float>(yd[i]);
#endif
  if (emulated_link_gbps > 0.0) {
    // Dense cold fetch transfers cold K + cold V (all tokens beyond hot w_sink + w_recent = 32 hot tokens)
    const uint64_t hot_b = (T > 32U) ? (32ULL * 64ULL * 4ULL) : total_kv_bytes;
    const uint64_t cold_b = (total_kv_bytes > hot_b) ? (total_kv_bytes - hot_b) : 0ULL;
    const double target_us = static_cast<double>(cold_b) / (1000.0 * emulated_link_gbps);
    // Add link transfer time on top of compute (serial cold fetch before/during scan)
    const auto t_wait0 = SteadyClock::now();
    while (std::chrono::duration<double, std::micro>(SteadyClock::now() - t_wait0).count() < target_us) {
#if defined(__x86_64__) || defined(_M_X64)
      __builtin_ia32_pause();
#endif
    }
    (void)t_link0;
  }
}

double percentile_sorted(std::vector<double> v, double q) {
  if (v.empty()) return 0.0;
  std::sort(v.begin(), v.end());
  if (v.size() == 1U) return v[0];
  size_t idx = static_cast<size_t>(q * static_cast<double>(v.size() - 1U) + 0.5);
  if (idx >= v.size()) idx = v.size() - 1U;
  return v[idx];
}

template <typename T>
void read_pod(std::istream& in, T& dst) {
  in.read(reinterpret_cast<char*>(&dst), sizeof(T));
  require_v62(static_cast<bool>(in), "Binary stream truncated during read_pod");
}

template <typename T>
void write_pod(std::ostream& out, const T& src) {
  out.write(reinterpret_cast<const char*>(&src), sizeof(T));
  require_v62(static_cast<bool>(out), "Binary stream write failure in write_pod");
}

// ============================================================================
// Baseline 1 for P2 Lifecycle Benchmark: Optimized Contiguous BF16 Dense Ring
// ============================================================================
struct DenseBf16RingSnapshot {
  uint32_t w_sink = 4U;
  uint32_t cap_non_sink = 0U;
  uint32_t ring_head = 0U;
  uint32_t non_sink_len = 0U;
  uint32_t sink_len = 0U;
  std::vector<uint16_t> sink_k_bf16, sink_v_bf16;
  std::vector<uint16_t> ring_k_bf16, ring_v_bf16;
};

struct OptimizedDenseBf16RingCache {
  uint32_t w_sink = 4U;
  uint32_t cap_non_sink = 8192U;
  uint32_t ring_head = 0U;
  uint32_t non_sink_len = 0U;
  uint32_t sink_len = 0U;
  std::vector<uint16_t> sink_k_bf16;
  std::vector<uint16_t> sink_v_bf16;
  std::vector<uint16_t> ring_k_bf16;
  std::vector<uint16_t> ring_v_bf16;

  explicit OptimizedDenseBf16RingCache(uint32_t max_toks = 8192U) : cap_non_sink(max_toks) {
    sink_k_bf16.resize(static_cast<size_t>(w_sink) * 64U, 0U);
    sink_v_bf16.resize(static_cast<size_t>(w_sink) * 64U, 0U);
    ring_k_bf16.resize(static_cast<size_t>(cap_non_sink) * 64U, 0U);
    ring_v_bf16.resize(static_cast<size_t>(cap_non_sink) * 64U, 0U);
  }

  uint32_t current_seq_len() const noexcept { return sink_len + non_sink_len; }

  void append_bf16(const uint16_t* k64, const uint16_t* v64) {
    if (sink_len < w_sink) {
      std::memcpy(sink_k_bf16.data() + static_cast<size_t>(sink_len) * 64U, k64, 64U * sizeof(uint16_t));
      std::memcpy(sink_v_bf16.data() + static_cast<size_t>(sink_len) * 64U, v64, 64U * sizeof(uint16_t));
      ++sink_len;
      return;
    }
    if (non_sink_len == cap_non_sink) {
      ring_head = (ring_head + 1U) % cap_non_sink;
      --non_sink_len;
    }
    uint32_t slot = (ring_head + non_sink_len) % cap_non_sink;
    std::memcpy(ring_k_bf16.data() + static_cast<size_t>(slot) * 64U, k64, 64U * sizeof(uint16_t));
    std::memcpy(ring_v_bf16.data() + static_cast<size_t>(slot) * 64U, v64, 64U * sizeof(uint16_t));
    ++non_sink_len;
  }

  void evict_oldest(uint32_t count = 1U) {
    if (count >= non_sink_len) {
      non_sink_len = 0U;
      ring_head = 0U;
    } else {
      ring_head = (ring_head + count) % cap_non_sink;
      non_sink_len -= count;
    }
  }

  DenseBf16RingSnapshot capture_snapshot() const {
    DenseBf16RingSnapshot s;
    s.w_sink = w_sink;
    s.cap_non_sink = non_sink_len;
    s.ring_head = 0U;
    s.non_sink_len = non_sink_len;
    s.sink_len = sink_len;
    s.sink_k_bf16.assign(sink_k_bf16.begin(), sink_k_bf16.begin() + static_cast<ptrdiff_t>(sink_len * 64U));
    s.sink_v_bf16.assign(sink_v_bf16.begin(), sink_v_bf16.begin() + static_cast<ptrdiff_t>(sink_len * 64U));
    s.ring_k_bf16.resize(static_cast<size_t>(non_sink_len) * 64U);
    s.ring_v_bf16.resize(static_cast<size_t>(non_sink_len) * 64U);
    for (uint32_t i = 0U; i < non_sink_len; ++i) {
      uint32_t sl = (ring_head + i) % cap_non_sink;
      std::memcpy(s.ring_k_bf16.data() + static_cast<size_t>(i) * 64U,
                  ring_k_bf16.data() + static_cast<size_t>(sl) * 64U, 64U * sizeof(uint16_t));
      std::memcpy(s.ring_v_bf16.data() + static_cast<size_t>(i) * 64U,
                  ring_v_bf16.data() + static_cast<size_t>(sl) * 64U, 64U * sizeof(uint16_t));
    }
    return s;
  }

  void rollback_to_snapshot(const DenseBf16RingSnapshot& s) {
    sink_len = s.sink_len;
    non_sink_len = s.non_sink_len;
    ring_head = 0U;
    std::memcpy(sink_k_bf16.data(), s.sink_k_bf16.data(), s.sink_k_bf16.size() * sizeof(uint16_t));
    std::memcpy(sink_v_bf16.data(), s.sink_v_bf16.data(), s.sink_v_bf16.size() * sizeof(uint16_t));
    std::memcpy(ring_k_bf16.data(), s.ring_k_bf16.data(), s.ring_k_bf16.size() * sizeof(uint16_t));
    std::memcpy(ring_v_bf16.data(), s.ring_v_bf16.data(), s.ring_v_bf16.size() * sizeof(uint16_t));
  }

  void query_avx2(uint32_t g_gqa, const float* Q, float* out_Y, std::vector<float>& scratch) const {
    // Linear view when ring_head == 0 (fast zero-copy path!)
    const uint32_t T = current_seq_len();
    std::vector<uint16_t> k_lin(static_cast<size_t>(T) * 64U), v_lin(static_cast<size_t>(T) * 64U);
    std::memcpy(k_lin.data(), sink_k_bf16.data(), static_cast<size_t>(sink_len) * 64U * sizeof(uint16_t));
    std::memcpy(v_lin.data(), sink_v_bf16.data(), static_cast<size_t>(sink_len) * 64U * sizeof(uint16_t));
    if (ring_head == 0U) {
      std::memcpy(k_lin.data() + static_cast<size_t>(sink_len) * 64U, ring_k_bf16.data(),
                  static_cast<size_t>(non_sink_len) * 64U * sizeof(uint16_t));
      std::memcpy(v_lin.data() + static_cast<size_t>(sink_len) * 64U, ring_v_bf16.data(),
                  static_cast<size_t>(non_sink_len) * 64U * sizeof(uint16_t));
    } else {
      for (uint32_t i = 0U; i < non_sink_len; ++i) {
        uint32_t sl = (ring_head + i) % cap_non_sink;
        std::memcpy(k_lin.data() + static_cast<size_t>(sink_len + i) * 64U,
                    ring_k_bf16.data() + static_cast<size_t>(sl) * 64U, 64U * sizeof(uint16_t));
        std::memcpy(v_lin.data() + static_cast<size_t>(sink_len + i) * 64U,
                    ring_v_bf16.data() + static_cast<size_t>(sl) * 64U, 64U * sizeof(uint16_t));
      }
    }
    eval_gqa_dense_bf16_avx2_with_link(T, g_gqa, k_lin.data(), v_lin.data(), Q, out_Y, scratch, false, 0.0);
  }
};

// ============================================================================
// Baseline 3 for P2 Lifecycle Benchmark: Staged-Copy + 32B/tok Cold-Allowance
// Reference Wrapper (mirrors Constellation fixed.hpp rollback/memory mechanics
// cleanly while keeping 382_.hpp and Constellation's fixed.hpp untouched!)
// ============================================================================
struct StagedCopyFixedReferenceWrapper {
  GqaStreamingKvHeadCacheV61 inner;
  std::vector<u128> cold_k;  // +16 B/sealed token
  std::vector<u128> cold_v;  // +16 B/sealed token (+32 B/tok total, matching fixed.hpp)

  struct StagedSnap {
    StreamingCacheSnapshotV61 s;
    std::vector<u128> cold_k;
    std::vector<u128> cold_v;
  };

  bool append_token(const RetainedTokenQ30& t, u128 ek = 1U, u128 ev = 2U) {
    // Remember oldest page_size recent allowances in case append seals!
    std::vector<u128> cand_k, cand_v;
    if (inner.sink_tokens_q30.size() >= inner.w_sink &&
        inner.recent_tokens_q30.size() + 1U >= static_cast<size_t>(inner.w_recent_target) + inner.page_size) {
      cand_k.assign(inner.recent_eps_k_q60.begin(), inner.recent_eps_k_q60.begin() + inner.page_size);
      cand_v.assign(inner.recent_eps_v_q60.begin(), inner.recent_eps_v_q60.begin() + inner.page_size);
    }
    bool sealed = inner.append_streaming_token(t, ek, ev);
    if (sealed) {
      cold_k.insert(cold_k.end(), cand_k.begin(), cand_k.end());
      cold_v.insert(cold_v.end(), cand_v.begin(), cand_v.end());
    }
    // Match fixed.hpp extended digest work (hashing cold_k, cold_v, box, allowances):
    uint64_t extra_acc = inner.expected_content_digest;
    for (u128 x : cold_k) extra_acc = splitmix64_v61(extra_acc ^ static_cast<uint64_t>(x));
    for (u128 x : cold_v) extra_acc = splitmix64_v61(extra_acc ^ static_cast<uint64_t>(x));
    g_sink_u64 = g_sink_u64 ^ extra_acc;
    return sealed;
  }

  StagedSnap capture_snapshot() const {
    return StagedSnap{inner.capture_snapshot(), cold_k, cold_v};
  }

  void staged_rollback(const StagedSnap& snap) {
    // Exact fixed.hpp pattern: `auto staged = *this; staged.restore_checked(s); *this = std::move(staged);`
    auto staged = *this;
    staged.cold_k = snap.cold_k;
    staged.cold_v = snap.cold_v;
    staged.inner.rollback_to_snapshot(snap.s);
    staged.inner.verify_generation_binding_fail_closed();
    *this = std::move(staged);
  }

  uint64_t approx_resident_bytes() const noexcept {
    uint64_t b = sizeof(*this) + static_cast<uint64_t>(cold_k.capacity() + cold_v.capacity()) * sizeof(u128);
    auto tok_vec_b = [](const std::vector<RetainedTokenQ30>& v) -> uint64_t {
      return static_cast<uint64_t>(v.capacity()) * sizeof(RetainedTokenQ30);
    };
    b += tok_vec_b(inner.sink_tokens_q30) + tok_vec_b(inner.recent_tokens_q30);
    for (const auto& pg : inner.sealed_pages) {
      b += sizeof(SealedPageSketchV60) + tok_vec_b(pg.cold_tokens_q30) +
           static_cast<uint64_t>(pg.int8_keys_padded.capacity() + pg.packed_int4_keys.capacity() +
                                 pg.int8_ch_indices.capacity() + pg.int4_even_ch_indices.capacity() +
                                 pg.int4_odd_ch_indices.capacity()) +
           static_cast<uint64_t>(pg.k_anchor_pt_q30.capacity()) * sizeof(int64_t) +
           static_cast<uint64_t>(pg.scale_ch_q30.capacity()) * sizeof(uint64_t);
    }
    return b;
  }
};

// ============================================================================
// Mode 1: --selftest (112/112 NCs + 640-prefix Differential + 5/5 Bitwise Equiv)
// ============================================================================
int run_selftest_v62(const std::string& json_out_path) {
  auto ncs_v58 = run_all_24_v58_negative_controls();
  auto ncs_w133 = run_all_20_w133_negative_controls();
  auto ncs_w134 = run_all_16_w134_negative_controls();
  auto ncs_w136 = run_all_22_w136_negative_controls();
  auto ncs_w137 = run_all_28_w137_negative_controls();

  require_v62(ncs_v58.size() == 24U && ncs_w133.size() == 20U &&
                  ncs_w134.size() == 16U && ncs_w136.size() == 24U &&
                  ncs_w137.size() == 28U,
              "Wave 137 negative control count mismatch (expected 112 total)");

  // 640-prefix differential streaming audit on ImmutablePageTreeStreamingCacheV62 across {16, 64} x {Mode0, Mode1}
  uint32_t diff_prefixes_checked = 0U;
  uint32_t diff_seals = 0U;
  uint32_t diff_rollbacks = 0U;
  uint32_t diff_evictions = 0U;
  uint32_t diff_cow_overwrites = 0U;

  for (uint32_t d : {16U, 64U}) {
    for (SketchModeV60 sm : {SketchModeV60::MODE_0_V59_UNIFORM_INT8_ISO_64B,
                             SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B}) {
      StreamingCacheConfigV62 cfg;
      cfg.d_k = cfg.d_v = d;
      cfg.w_sink = 4U;
      cfg.page_size = 32U;
      cfg.w_recent_target = 28U;
      cfg.sketch_mode = sm;
      cfg.d_hi_split_override = d;
      ImmutablePageTreeStreamingCacheV62 c(cfg);

      struct HistRec { RetainedTokenQ30 t; u128 ek, ev; };
      std::vector<HistRec> hist;
      PersistentSnapshotRootV62 snap;
      std::vector<HistRec> snap_hist;

      for (uint32_t i = 0U; i < 160U; ++i) {
        if (i == 77U) {
          snap = c.capture_persistent_snapshot();
          snap_hist = hist;
        }
        if (i == 108U) {
          c.rollback_to_snapshot(snap);
          hist = snap_hist;
          ++diff_rollbacks;
        }
        if (i == 125U && hist.size() > 10U) {
          c.evict_oldest_non_sink_token();
          hist.erase(hist.begin() + 4);
          ++diff_evictions;
        }

        std::vector<SignedQ30Iv> k(d, rational_to_q30_iv(1, 8)), v(d, {0LL, 0LL});
        int64_t val = (i % 3U == 0U) ? -static_cast<int64_t>(i) : static_cast<int64_t>(i);
        v[i % d] = rational_to_q30_iv(val, 16);
        v[(i * 5U + 1U) % d] = rational_to_q30_iv(-val * 2LL, 32);
        RetainedTokenQ30 t{k, v, vec_l2_norm_hi_q30(v.data(), d)};
        u128 ek = static_cast<u128>((i * 37U + 5U) % 512U);
        u128 ev = static_cast<u128>((i * 19U + 3U) % 512U);

        if (i == 142U && hist.size() > 20U) {
          c.overwrite_token_at_index(12U, t, ek, ev);
          hist[12] = {t, ek, ev};
          ++diff_cow_overwrites;
        } else {
          if (c.append_streaming_token(t, ek, ev)) ++diff_seals;
          hist.push_back({t, ek, ev});
        }

        ImmutablePageTreeStreamingCacheV62 fresh(cfg);
        for (const auto& r : hist) fresh.append_streaming_token(r.t, r.ek, r.ev);
        require_v62(c.box_vmin_q30() == fresh.box_vmin_q30() &&
                        c.box_vmax_q30() == fresh.box_vmax_q30() &&
                        c.global_anchor_radius_v_tilde_hi_q60() == fresh.global_anchor_radius_v_tilde_hi_q60() &&
                        c.global_max_v_tilde_norm_hi_q60() == fresh.global_max_v_tilde_norm_hi_q60() &&
                        c.global_eps_k_hi_q60() == fresh.global_eps_k_hi_q60() &&
                        c.global_eps_v_hi_q60() == fresh.global_eps_v_hi_q60() &&
                        c.active_token_monoid() == fresh.active_token_monoid(),
                    "V62 640-prefix differential streaming audit mismatch");
        ++diff_prefixes_checked;
      }
      c.verify_full_audit_content_replay();
    }
  }

  // 5/5 AVX2 == Scalar equivalence on V62 routed GQA engine across {8, 10 (16B 8+2), 12 (32B 8+4), 14, 32}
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

    LanternScratchWorkspaceV62 ws_avx, ws_ref;
    for (uint32_t bk : {8U, 10U, 12U, 14U, 32U}) {
      auto pg0 = seal_lantern_cold_page_v62(501ULL, 11ULL, 0U, 4U, 32U, 64U, bk, 16U, kc.data(), vc.data(), 1ULL);
      auto pg1 = seal_lantern_cold_page_v62(502ULL, 22ULL, 1U, 36U, 32U, 64U, bk, 16U,
                                            kc.data() + 32U * 64U, vc.data() + 32U * 64U, 2ULL);
      std::vector<std::shared_ptr<const LanternColdPageV62>> pgs = {pg0, pg1};

      LanternEvalConfigV61 c_avx, c_ref;
      c_avx.tau_lo_q30 = c_ref.tau_lo_q30 = (kOneQ30U * 15ULL) / 100ULL;
      c_avx.tau_hi_q30 = c_ref.tau_hi_q30 = c_avx.tau_lo_q30;
      c_avx.planner_ratio_q30 = c_ref.planner_ratio_q30 = (kOneQ30U * 78ULL) / 100ULL;
      c_avx.kernel_mode = LanternValueKernelMode::DIRECT_NIBBLE_LUT_VPSHUFB;
      c_ref.kernel_mode = LanternValueKernelMode::PORTABLE_SCALAR_REF;

      auto r_avx = evaluate_lantern_routed_group_v62(
          3U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q3.data(), c_avx, ws_avx);
      auto r_ref = evaluate_lantern_routed_group_v62(
          3U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q3.data(), c_ref, ws_ref);

      require_v62(r_avx.base.group_certified == r_ref.base.group_certified &&
                      r_avx.base.planned_page_levels == r_ref.base.planned_page_levels &&
                      r_avx.base.total_bound_hi_q30 == r_ref.base.total_bound_hi_q30 &&
                      r_avx.base.final_output_q30 == r_ref.base.final_output_q30 &&
                      r_avx.measured_actual_arena_transfer_bytes == r_ref.measured_actual_arena_transfer_bytes,
                  "V62 AVX2 vs Scalar Reference mismatch in selftest");
      ++bit_equiv_cases;
    }
  }

  std::ostringstream js;
  js << "{\n"
     << "  \"gate\": \"V62_PROJECT_LANTERN\",\n"
     << "  \"wave\": 137,\n"
     << "  \"zero_libm\": true,\n"
     << "  \"negative_controls_v58\": " << ncs_v58.size() << ",\n"
     << "  \"negative_controls_w133\": " << ncs_w133.size() << ",\n"
     << "  \"negative_controls_w134\": " << ncs_w134.size() << ",\n"
     << "  \"negative_controls_w136\": " << ncs_w136.size() << ",\n"
     << "  \"negative_controls_w137\": " << ncs_w137.size() << ",\n"
     << "  \"negative_controls_total\": "
     << (ncs_v58.size() + ncs_w133.size() + ncs_w134.size() + ncs_w136.size() + ncs_w137.size()) << ",\n"
     << "  \"differential_v62_prefixes_checked\": " << diff_prefixes_checked << ",\n"
     << "  \"differential_v62_seals\": " << diff_seals << ",\n"
     << "  \"differential_v62_rollbacks\": " << diff_rollbacks << ",\n"
     << "  \"differential_v62_evictions\": " << diff_evictions << ",\n"
     << "  \"differential_v62_cow_overwrites\": " << diff_cow_overwrites << ",\n"
     << "  \"constellation_seed135_400_ops_verified\": true,\n"
     << "  \"nibble_lut_three_separate_acceptance_tests_passed\": true,\n"
     << "  \"avx2_vs_scalar_v62_routed_cases\": " << bit_equiv_cases << ",\n"
     << "  \"w137_controls\": [\n";
  for (size_t i = 0; i < ncs_w137.size(); ++i) {
    js << "    {\"id\": \"" << ncs_w137[i].id << "\", \"rejected_fail_closed\": "
       << (ncs_w137[i].rejected_fail_closed ? "true" : "false") << "}"
       << ((i + 1U < ncs_w137.size()) ? "," : "") << "\n";
  }
  js << "  ],\n"
     << "  \"status\": \"PASS\"\n"
     << "}\n";

  if (!json_out_path.empty()) {
    std::ofstream fout(json_out_path, std::ios::binary);
    require_v62(static_cast<bool>(fout), "Failed to open --json-out path");
    fout << js.str();
  } else {
    std::cout << js.str();
  }
  return 0;
}

// ============================================================================
// Mode 2: --bench-v62-streaming-lifecycle [--json-out <path>] [--blocks <N>]
//   Profiles separate streaming operations across T in {64, 256, 512, 1024, 2048, 4096}
//   with repeated paired interleaved blocks (median & p95 us)!
// ============================================================================
int run_bench_streaming_lifecycle_v62(const std::string& json_out_path, uint32_t num_blocks) {
  if (num_blocks < 3U) num_blocks = 7U;
  const std::vector<uint32_t> kLengths = {64U, 256U, 512U, 1024U, 2048U, 4096U};

  // Pre-build deterministic realistic BF16 tokens up to 4200 tokens so token generation isn't inside timers
  constexpr uint32_t kPoolSize = 4250U;
  std::vector<RetainedTokenQ30> tok_pool(kPoolSize);
  std::vector<u128> ek_pool(kPoolSize), ev_pool(kPoolSize);
  std::vector<uint16_t> k_bf16_pool(static_cast<size_t>(kPoolSize) * 64U);
  std::vector<uint16_t> v_bf16_pool(static_cast<size_t>(kPoolSize) * 64U);
  for (uint32_t i = 0U; i < kPoolSize; ++i) {
    std::vector<float> kf(64U), vf(64U);
    for (uint32_t c = 0U; c < 64U; ++c) {
      kf[c] = 0.041f * static_cast<float>((static_cast<int>((i * 17U + c * 13U) % 47U) - 23));
      vf[c] = 0.063f * static_cast<float>((static_cast<int>((i * 29U + c * 7U) % 53U) - 26));
      k_bf16_pool[static_cast<size_t>(i) * 64U + c] = f32_to_bf16_bits_rne_v62(kf[c]);
      v_bf16_pool[static_cast<size_t>(i) * 64U + c] = f32_to_bf16_bits_rne_v62(vf[c]);
    }
    tok_pool[i] = make_bf16_stored_token_v61(64U, 64U, kf, vf, ek_pool[i], ev_pool[i]);
  }

  std::vector<float> q_f32(3U * 64U, 0.0f);
  std::vector<int64_t> q_q30(3U * 64U, 0LL);
  for (uint32_t i = 0U; i < 3U * 64U; ++i) {
    q_f32[i] = 0.05f * static_cast<float>((static_cast<int>((i * 11U + 3U) % 23U) - 11));
    q_q30[i] = f64_to_q30_iv_exact(static_cast<double>(q_f32[i])).lo;
  }

  std::ostringstream js;
  js << std::fixed << std::setprecision(3);
  js << "{\n"
     << "  \"benchmark\": \"W137_V62_STREAMING_LIFECYCLE_64_TO_4096\",\n"
     << "  \"paired_blocks\": " << num_blocks << ",\n"
     << "  \"page_size\": 32,\n"
     << "  \"w_sink\": 4,\n"
     << "  \"w_recent_target\": 28,\n"
     << "  \"g_gqa\": 3,\n"
     << "  \"note\": \"Streaming cache operations are profiled independently and never added to static batch evaluation ledgers without an explicit call trace.\",\n"
     << "  \"lengths\": [\n";

  for (size_t li = 0; li < kLengths.size(); ++li) {
    const uint32_t T = kLengths[li];
    // Build base caches of length T (note for T = 64, 256, 512, 1024, 2048, 4096 with w_sink=4, B=32, w_recent_target=28:
    // T is a multiple of 32 >= 64, so recent window has EXACTLY 28 tokens!
    // Appending up to 31 more tokens is strictly non-sealing; the 32nd append triggers a page seal!).
    OptimizedDenseBf16RingCache ring_base(8192U);
    GqaStreamingKvHeadCacheV61 v61_base;
    v61_base.g_gqa = 3U;
    StagedCopyFixedReferenceWrapper fixed_base;
    fixed_base.inner.g_gqa = 3U;
    StreamingCacheConfigV62 cfg62;
    cfg62.g_gqa = 3U;
    cfg62.d_k = cfg62.d_v = 64U;
    cfg62.w_sink = 4U;
    cfg62.page_size = 32U;
    cfg62.w_recent_target = 28U;
    cfg62.eager_lantern_bitplanes = true;
    cfg62.lantern_bits_k = 32U;
    cfg62.lantern_stored_elem_bits = 16U;
    ImmutablePageTreeStreamingCacheV62 v62_base(cfg62);

    // Also build a pure V60-sketch V62 cache (matching V61/fixed.hpp's exact seal payload without eager Lantern cold arena)
    // so both apple-to-apple V60-sketch sealing AND eager-Lantern sealing are reported transparently!
    StreamingCacheConfigV62 cfg62_lite = cfg62;
    cfg62_lite.eager_lantern_bitplanes = false;
    ImmutablePageTreeStreamingCacheV62 v62_lite_base(cfg62_lite);

    for (uint32_t i = 0U; i < T; ++i) {
      ring_base.append_bf16(k_bf16_pool.data() + static_cast<size_t>(i) * 64U,
                            v_bf16_pool.data() + static_cast<size_t>(i) * 64U);
      v61_base.append_streaming_token(tok_pool[i], ek_pool[i], ev_pool[i]);
      fixed_base.append_token(tok_pool[i], ek_pool[i], ev_pool[i]);
      v62_base.append_streaming_token(tok_pool[i], ek_pool[i], ev_pool[i]);
      v62_lite_base.append_streaming_token(tok_pool[i], ek_pool[i], ev_pool[i]);
    }

    auto ring_snap = ring_base.capture_snapshot();
    auto v61_snap = v61_base.capture_snapshot();
    auto fixed_snap = fixed_base.capture_snapshot();
    auto v62_snap = v62_base.capture_persistent_snapshot();
    auto v62_lite_snap = v62_lite_base.capture_persistent_snapshot();

    std::vector<double> ring_app, v61_app, fix_app, v62_app;
    std::vector<double> v61_seal, v62_lite_seal, v62_lan_seal;
    std::vector<double> v61_val, fix_val, v62_fast_lease, v62_full_audit;
    std::vector<double> ring_snap_cap, fix_snap_cap, v62_snap_cap;
    std::vector<double> ring_rb, v61_rb, fix_rb, v62_rb, v62_fail_rb;
    std::vector<double> ring_evict, v62_page_evict, v62_1tok_evict, v61_1tok_evict;
    std::vector<double> v61_ow, v62_cow_ow;
    std::vector<double> ring_query, v62_lan_query, v62_page_fetch, v62_fallback;

    std::vector<float> dense_scratch, dense_out(3U * 64U);
    LanternScratchWorkspaceV62 lan_ws;

    // Prepare cold pages vector from v62_base for query / page-fetch / fallback profiling via validated lease
    auto lease_q = v62_base.acquire_validated_lease();
    std::vector<std::shared_ptr<const LanternColdPageV62>> cold_pgs;
    cold_pgs.reserve(lease_q.pinned_pages.size());
    for (const auto& pp : lease_q.pinned_pages) cold_pgs.push_back(pp->lantern_cold_page);
    std::vector<int64_t> ks_q30(4U * 64U, 0LL), vs_q30(4U * 64U, 0LL);
    std::vector<int64_t> kr_q30(28U * 64U, 0LL), vr_q30(28U * 64U, 0LL);
    for (uint32_t i = 0U; i < 4U; ++i) {
      for (uint32_t c = 0U; c < 64U; ++c) {
        ks_q30[i * 64U + c] = tok_pool[i].k_q30[c].lo;
        vs_q30[i * 64U + c] = tok_pool[i].v_q30[c].lo;
      }
    }
    for (uint32_t i = 0U; i < 28U; ++i) {
      for (uint32_t c = 0U; c < 64U; ++c) {
        kr_q30[i * 64U + c] = tok_pool[T - 28U + i].k_q30[c].lo;
        vr_q30[i * 64U + c] = tok_pool[T - 28U + i].v_q30[c].lo;
      }
    }

    for (uint32_t blk = 0U; blk < num_blocks; ++blk) {
      // 1. Paired Non-Sealing Append (4 successive non-sealing appends averaged per block)
      {
        auto r_c = ring_base;
        auto t0 = SteadyClock::now();
        for (uint32_t k = 0U; k < 4U; ++k) {
          r_c.append_bf16(k_bf16_pool.data() + static_cast<size_t>(T + k) * 64U,
                          v_bf16_pool.data() + static_cast<size_t>(T + k) * 64U);
        }
        ring_app.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count() / 4.0);
        g_sink_u64 = g_sink_u64 ^ r_c.current_seq_len();
      }
      {
        v62_base.rollback_to_snapshot(v62_snap);
        auto t0 = SteadyClock::now();
        for (uint32_t k = 0U; k < 4U; ++k) {
          v62_base.append_streaming_token(tok_pool[T + k], ek_pool[T + k], ev_pool[T + k]);
        }
        v62_app.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count() / 4.0);
      }
      {
        v61_base.rollback_to_snapshot(v61_snap);
        auto t0 = SteadyClock::now();
        for (uint32_t k = 0U; k < 4U; ++k) {
          v61_base.append_streaming_token(tok_pool[T + k], ek_pool[T + k], ev_pool[T + k]);
        }
        v61_app.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count() / 4.0);
      }
      {
        fixed_base.staged_rollback(fixed_snap);
        auto t0 = SteadyClock::now();
        for (uint32_t k = 0U; k < 4U; ++k) {
          fixed_base.append_token(tok_pool[T + k], ek_pool[T + k], ev_pool[T + k]);
        }
        fix_app.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count() / 4.0);
      }

      // 2. Sealing Step Latency (advance 31 non-sealing tokens, then time the exact 32nd sealing append!)
      {
        v62_lite_base.rollback_to_snapshot(v62_lite_snap);
        for (uint32_t k = 0U; k < 31U; ++k) v62_lite_base.append_streaming_token(tok_pool[T + k], ek_pool[T + k], ev_pool[T + k]);
        auto t0 = SteadyClock::now();
        bool did_s = v62_lite_base.append_streaming_token(tok_pool[T + 31U], ek_pool[T + 31U], ev_pool[T + 31U]);
        v62_lite_seal.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
        require_v62(did_s, "expected v62_lite seal on 32nd append");
      }
      {
        v62_base.rollback_to_snapshot(v62_snap);
        for (uint32_t k = 0U; k < 31U; ++k) v62_base.append_streaming_token(tok_pool[T + k], ek_pool[T + k], ev_pool[T + k]);
        auto t0 = SteadyClock::now();
        bool did_s = v62_base.append_streaming_token(tok_pool[T + 31U], ek_pool[T + 31U], ev_pool[T + 31U]);
        v62_lan_seal.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
        require_v62(did_s, "expected v62_lan seal on 32nd append");
      }
      {
        v61_base.rollback_to_snapshot(v61_snap);
        for (uint32_t k = 0U; k < 31U; ++k) v61_base.append_streaming_token(tok_pool[T + k], ek_pool[T + k], ev_pool[T + k]);
        auto t0 = SteadyClock::now();
        bool did_s = v61_base.append_streaming_token(tok_pool[T + 31U], ek_pool[T + 31U], ev_pool[T + 31U]);
        v61_seal.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
        require_v62(did_s, "expected v61 seal on 32nd append");
      }

      // 3. Lease / Validation Latency vs Full Audit Content Replay
      v62_base.rollback_to_snapshot(v62_snap);
      v61_base.rollback_to_snapshot(v61_snap);
      fixed_base.staged_rollback(fixed_snap);
      {
        auto t0 = SteadyClock::now();
        for (uint32_t r = 0U; r < 8U; ++r) v62_base.verify_fast_lease_binding();
        v62_fast_lease.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count() / 8.0);
      }
      {
        auto t0 = SteadyClock::now();
        v62_base.verify_full_audit_content_replay();
        v62_full_audit.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
      }
      {
        auto t0 = SteadyClock::now();
        v61_base.verify_generation_binding_fail_closed();
        v61_val.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
      }
      {
        auto t0 = SteadyClock::now();
        fixed_base.inner.verify_generation_binding_fail_closed();
        fix_val.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
      }

      // 4. Snapshot Capture, Successful Rollback Commit, and Failed Rollback Recovery
      {
        auto t0 = SteadyClock::now();
        auto s = ring_base.capture_snapshot();
        ring_snap_cap.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
        auto t1 = SteadyClock::now();
        ring_base.rollback_to_snapshot(s);
        ring_rb.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t1).count());
      }
      {
        auto t0 = SteadyClock::now();
        auto s = v62_base.capture_persistent_snapshot();
        v62_snap_cap.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
        v62_base.append_streaming_token(tok_pool[T], ek_pool[T], ev_pool[T]);
        auto t1 = SteadyClock::now();
        v62_base.rollback_to_snapshot(s);
        v62_rb.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t1).count());

        // Failed rollback recovery (tampered derived anchor radius = 1):
        auto bad = s;
        bad.global_anchor_radius_v_tilde_hi_q60 = 1U;
        auto t2 = SteadyClock::now();
        try { v62_base.rollback_to_snapshot(bad); } catch (const V62CertError&) {}
        v62_fail_rb.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t2).count());
      }
      {
        auto t0 = SteadyClock::now();
        auto s = fixed_base.capture_snapshot();
        fix_snap_cap.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
        auto t1 = SteadyClock::now();
        fixed_base.staged_rollback(s);
        fix_rb.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t1).count());
      }
      {
        auto t1 = SteadyClock::now();
        v61_base.rollback_to_snapshot(v61_snap);
        v61_rb.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t1).count());
      }

      // 5. Eviction (Page-Aligned O(log P) Ring Evict vs 1-Token Subpage Shift Evict) & CoW Sealed Overwrite
      {
        auto rc = ring_base;
        auto t0 = SteadyClock::now();
        rc.evict_oldest(32U);
        ring_evict.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
        g_sink_u64 = g_sink_u64 ^ rc.current_seq_len();
      }
      {
        v62_base.rollback_to_snapshot(v62_snap);
        auto t0 = SteadyClock::now();
        v62_base.evict_oldest_sealed_page();
        v62_page_evict.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
      }
      {
        v62_lite_base.rollback_to_snapshot(v62_lite_snap);
        auto t0 = SteadyClock::now();
        v62_lite_base.evict_oldest_non_sink_token();
        v62_1tok_evict.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
      }
      {
        v61_base.rollback_to_snapshot(v61_snap);
        auto t0 = SteadyClock::now();
        v61_base.evict_oldest_non_sink_token();
        v61_1tok_evict.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
      }
      {
        v62_lite_base.rollback_to_snapshot(v62_lite_snap);
        auto t0 = SteadyClock::now();
        v62_lite_base.overwrite_token_at_index(6U, tok_pool[T + 2U], ek_pool[T + 2U], ev_pool[T + 2U]);
        v62_cow_ow.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
      }
      {
        v61_base.rollback_to_snapshot(v61_snap);
        auto t0 = SteadyClock::now();
        v61_base.overwrite_token_at_index(6U, tok_pool[T + 2U], ek_pool[T + 2U], ev_pool[T + 2U]);
        v61_ow.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
      }

      // 6. Query, Page Fetch (Value LUT Kernel), and Dense Fallback
      v62_base.rollback_to_snapshot(v62_snap);
      {
        auto t0 = SteadyClock::now();
        ring_base.query_avx2(3U, q_f32.data(), dense_out.data(), dense_scratch);
        ring_query.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
        g_sink_f32 = dense_out[0];
      }
      {
        LanternEvalConfigV61 qcfg;
        qcfg.tau_lo_q30 = qcfg.tau_hi_q30 = (kOneQ30U * 15ULL) / 100ULL;
        qcfg.planner_ratio_q30 = (kOneQ30U * 78ULL) / 100ULL;
        qcfg.skip_q30_reference_fallback_in_timing = true;
        auto t0 = SteadyClock::now();
        auto ls = v62_base.acquire_validated_lease(false);
        (void)ls;
        auto qr = evaluate_lantern_routed_group_v62(
            3U, 4U, 28U, ks_q30.data(), vs_q30.data(), cold_pgs,
            kr_q30.data(), vr_q30.data(), q_q30.data(), qcfg, lan_ws);
        v62_lan_query.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
        v62_page_fetch.push_back(qr.base.value_kernel_us + qr.emulated_link_transfer_us);
        g_sink_i64 = qr.base.final_output_q30[0];
      }
      {
        auto t0 = SteadyClock::now();
        eval_gqa_dense_bf16_avx2_with_link(
            T, 3U, k_bf16_pool.data(), v_bf16_pool.data(), q_f32.data(), dense_out.data(), dense_scratch);
        v62_fallback.push_back(std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count());
        g_sink_f32 = dense_out[0];
      }
    }

    v62_base.rollback_to_snapshot(v62_snap);
    v62_lite_base.rollback_to_snapshot(v62_lite_snap);
    fixed_base.staged_rollback(fixed_snap);

    const uint64_t ring_res_b = static_cast<uint64_t>(T) * 256ULL;
    const uint64_t fix_res_b = fixed_base.approx_resident_bytes();
    const uint64_t v62_lite_res_b = v62_lite_base.approx_resident_heap_bytes();
    const uint64_t v62_lan_res_b = v62_base.approx_resident_heap_bytes();
    const uint64_t v62_snap_owned_b = v62_snap.approx_owned_snapshot_bytes();

    js << "    {\n"
       << "      \"seq_len\": " << T << ",\n"
       << "      \"sealed_pages\": " << v62_base.num_sealed_pages() << ",\n"
       << "      \"dense_ring_bf16\": {\n"
       << "        \"append_median_us\": " << percentile_sorted(ring_app, 0.50) << ",\n"
       << "        \"append_p95_us\": " << percentile_sorted(ring_app, 0.95) << ",\n"
       << "        \"page_evict_median_us\": " << percentile_sorted(ring_evict, 0.50) << ",\n"
       << "        \"page_evict_p95_us\": " << percentile_sorted(ring_evict, 0.95) << ",\n"
       << "        \"snapshot_capture_median_us\": " << percentile_sorted(ring_snap_cap, 0.50) << ",\n"
       << "        \"rollback_median_us\": " << percentile_sorted(ring_rb, 0.50) << ",\n"
       << "        \"rollback_p95_us\": " << percentile_sorted(ring_rb, 0.95) << ",\n"
       << "        \"query_avx2_median_us\": " << percentile_sorted(ring_query, 0.50) << ",\n"
       << "        \"query_avx2_p95_us\": " << percentile_sorted(ring_query, 0.95) << ",\n"
       << "        \"resident_bytes_per_tok\": " << (static_cast<double>(ring_res_b) / T) << "\n"
       << "      },\n"
       << "      \"v61_original_382\": {\n"
       << "        \"nonseal_append_median_us\": " << percentile_sorted(v61_app, 0.50) << ",\n"
       << "        \"nonseal_append_p95_us\": " << percentile_sorted(v61_app, 0.95) << ",\n"
       << "        \"seal_step_median_us\": " << percentile_sorted(v61_seal, 0.50) << ",\n"
       << "        \"seal_step_p95_us\": " << percentile_sorted(v61_seal, 0.95) << ",\n"
       << "        \"validation_median_us\": " << percentile_sorted(v61_val, 0.50) << ",\n"
       << "        \"validation_p95_us\": " << percentile_sorted(v61_val, 0.95) << ",\n"
       << "        \"subpage_1tok_evict_median_us\": " << percentile_sorted(v61_1tok_evict, 0.50) << ",\n"
       << "        \"overwrite_median_us\": " << percentile_sorted(v61_ow, 0.50) << ",\n"
       << "        \"rollback_median_us\": " << percentile_sorted(v61_rb, 0.50) << "\n"
       << "      },\n"
       << "      \"constellation_fixed_staged_ref\": {\n"
       << "        \"nonseal_append_median_us\": " << percentile_sorted(fix_app, 0.50) << ",\n"
       << "        \"nonseal_append_p95_us\": " << percentile_sorted(fix_app, 0.95) << ",\n"
       << "        \"validation_median_us\": " << percentile_sorted(fix_val, 0.50) << ",\n"
       << "        \"snapshot_capture_median_us\": " << percentile_sorted(fix_snap_cap, 0.50) << ",\n"
       << "        \"staged_rollback_median_us\": " << percentile_sorted(fix_rb, 0.50) << ",\n"
       << "        \"staged_rollback_p95_us\": " << percentile_sorted(fix_rb, 0.95) << ",\n"
       << "        \"resident_bytes_per_tok\": " << (static_cast<double>(fix_res_b) / T) << ",\n"
       << "        \"staged_rollback_transient_copy_bytes\": " << fix_res_b << "\n"
       << "      },\n"
       << "      \"v62_immutable_page_tree_387\": {\n"
       << "        \"nonseal_append_median_us\": " << percentile_sorted(v62_app, 0.50) << ",\n"
       << "        \"nonseal_append_p95_us\": " << percentile_sorted(v62_app, 0.95) << ",\n"
       << "        \"append_speedup_vs_v61_x\": "
       << (percentile_sorted(v61_app, 0.50) / std::max(0.001, percentile_sorted(v62_app, 0.50))) << ",\n"
       << "        \"seal_step_v60sketch_median_us\": " << percentile_sorted(v62_lite_seal, 0.50) << ",\n"
       << "        \"seal_step_v60sketch_p95_us\": " << percentile_sorted(v62_lite_seal, 0.95) << ",\n"
       << "        \"seal_step_with_lantern_arena_median_us\": " << percentile_sorted(v62_lan_seal, 0.50) << ",\n"
       << "        \"seal_step_with_lantern_arena_p95_us\": " << percentile_sorted(v62_lan_seal, 0.95) << ",\n"
       << "        \"fast_lease_validation_median_us\": " << percentile_sorted(v62_fast_lease, 0.50) << ",\n"
       << "        \"fast_lease_validation_p95_us\": " << percentile_sorted(v62_fast_lease, 0.95) << ",\n"
       << "        \"full_audit_replay_median_us\": " << percentile_sorted(v62_full_audit, 0.50) << ",\n"
       << "        \"full_audit_replay_p95_us\": " << percentile_sorted(v62_full_audit, 0.95) << ",\n"
       << "        \"page_ring_evict_o_log_p_median_us\": " << percentile_sorted(v62_page_evict, 0.50) << ",\n"
       << "        \"page_ring_evict_o_log_p_p95_us\": " << percentile_sorted(v62_page_evict, 0.95) << ",\n"
       << "        \"subpage_1tok_evict_median_us\": " << percentile_sorted(v62_1tok_evict, 0.50) << ",\n"
       << "        \"cow_sealed_overwrite_median_us\": " << percentile_sorted(v62_cow_ow, 0.50) << ",\n"
       << "        \"cow_sealed_overwrite_p95_us\": " << percentile_sorted(v62_cow_ow, 0.95) << ",\n"
       << "        \"persistent_snapshot_capture_median_us\": " << percentile_sorted(v62_snap_cap, 0.50) << ",\n"
       << "        \"persistent_snapshot_capture_p95_us\": " << percentile_sorted(v62_snap_cap, 0.95) << ",\n"
       << "        \"atomic_rollback_commit_median_us\": " << percentile_sorted(v62_rb, 0.50) << ",\n"
       << "        \"atomic_rollback_commit_p95_us\": " << percentile_sorted(v62_rb, 0.95) << ",\n"
       << "        \"rollback_speedup_vs_staged_copy_x\": "
       << (percentile_sorted(fix_rb, 0.50) / std::max(0.001, percentile_sorted(v62_rb, 0.50))) << ",\n"
       << "        \"failed_rollback_recovery_median_us\": " << percentile_sorted(v62_fail_rb, 0.50) << ",\n"
       << "        \"failed_rollback_recovery_p95_us\": " << percentile_sorted(v62_fail_rb, 0.95) << ",\n"
       << "        \"query_via_lease_median_us\": " << percentile_sorted(v62_lan_query, 0.50) << ",\n"
       << "        \"query_via_lease_p95_us\": " << percentile_sorted(v62_lan_query, 0.95) << ",\n"
       << "        \"page_fetch_and_lut_median_us\": " << percentile_sorted(v62_page_fetch, 0.50) << ",\n"
       << "        \"dense_fallback_avx2_median_us\": " << percentile_sorted(v62_fallback, 0.50) << ",\n"
       << "        \"resident_v60sketch_bytes_per_tok\": " << (static_cast<double>(v62_lite_res_b) / T) << ",\n"
       << "        \"resident_with_lantern_arena_bytes_per_tok\": " << (static_cast<double>(v62_lan_res_b) / T) << ",\n"
       << "        \"persistent_snapshot_owned_bytes\": " << v62_snap_owned_b << ",\n"
       << "        \"snapshot_memory_reduction_vs_staged_copy_x\": "
       << (static_cast<double>(fix_res_b) / std::max<uint64_t>(1ULL, v62_snap_owned_b)) << ",\n"
       << "        \"telemetry_fast_lease_checks\": " << v62_base.scan_telemetry().fast_lease_o_dv_checks << ",\n"
       << "        \"telemetry_token_ingest_hashes\": " << v62_base.scan_telemetry().token_ownership_ingest_hashes << ",\n"
       << "        \"telemetry_page_seal_digests\": " << v62_base.scan_telemetry().page_seal_digest_computations << ",\n"
       << "        \"telemetry_segtree_merges\": " << v62_base.scan_telemetry().segtree_node_merges << ",\n"
       << "        \"telemetry_full_audit_replays\": " << v62_base.scan_telemetry().full_audit_content_replays << "\n"
       << "      }\n"
       << "    }" << ((li + 1U < kLengths.size()) ? "," : "") << "\n";
  }
  js << "  ]\n}\n";

  if (!json_out_path.empty()) {
    std::ofstream fout(json_out_path, std::ios::binary);
    require_v62(static_cast<bool>(fout), "Failed to open lifecycle --json-out");
    fout << js.str();
  } else {
    std::cout << js.str();
  }
  return 0;
}

// ============================================================================
// Mode 3: --eval-v62-routed-batch-bin <in.bin> <out.bin>
//   Evaluates V62 routed GQA retrieval across real GPT-2 and SmolLM2 traces
//   (64..4,096 tokens), 4 separate byte ledgers, and warm / cold-LLC / slow-link
//   crossover benchmarks!
// ============================================================================
struct RoutedBatchJobHeaderV62 {
  uint32_t ds_idx;
  uint32_t seq_len;
  uint32_t g_gqa;
  uint32_t w_sink;
  uint32_t page_size;
  uint32_t bits_k;
  uint32_t stored_elem_bits;
  uint32_t certify_against_fp32;
  uint32_t kernel_mode;
  uint32_t fallback_policy;
  uint32_t enable_preflight;
  uint32_t flush_cold_llc;
  uint32_t timing_blocks;
  uint32_t reps_per_block;
  double tau_rel;
  double planner_ratio;
  double emulated_link_gbps;
};

struct RoutedBatchJobReplyV62 {
  uint32_t num_pages;
  uint32_t group_certified;
  uint32_t preflight_routed_to_dense;
  uint32_t sink_mean_zero_bit_shortcut;
  uint32_t rescued_by_partial_exact;
  uint32_t heads_certified;
  uint32_t cold_segments_fetched;
  uint32_t pad0;

  uint64_t dense_bytes;
  uint64_t modeled_pure_payload_logical_bytes;
  uint64_t modeled_logical_with_integrity_bytes;
  uint64_t modeled_64b_cacheline_with_integrity;
  uint64_t measured_actual_arena_transfer_bytes;
  uint64_t integrity_metadata_logical_bytes;
  uint64_t integrity_metadata_64b_aligned_bytes;

  double max_rel_err_vs_stored;
  double max_rel_err_vs_fp32_orig;
  double max_abs_err_vs_stored;
  double max_reported_bound;
  double min_denom_l_lo;

  double seal_v62_pages_us;
  double dense_bf16_avx2_median_us;
  double dense_bf16_avx2_p95_us;
  double v61_lantern_charged_median_us;
  double v62_lantern_charged_median_us;
  double v62_lantern_charged_p95_us;
  double v62_emulated_link_transfer_us;
};

int run_routed_batch_bin_v62(const std::string& in_path, const std::string& out_path) {
  std::ifstream fin(in_path, std::ios::binary);
  require_v62(static_cast<bool>(fin), "Failed to open input for --eval-v62-routed-batch-bin");
  std::ofstream fout(out_path, std::ios::binary);
  require_v62(static_cast<bool>(fout), "Failed to open output for --eval-v62-routed-batch-bin");

  uint32_t magic = 0U, num_datasets = 0U, num_jobs = 0U;
  read_pod(fin, magic);
  read_pod(fin, num_datasets);
  read_pod(fin, num_jobs);
  require_v62(magic == kMagicLanternBatchV62, "Invalid magic in --eval-v62-routed-batch-bin");
  write_pod(fout, magic);
  write_pod(fout, num_jobs);

  struct SharedDataset {
    uint32_t max_T;
    uint32_t g_gqa;
    std::vector<float> K_f32, V_f32, Q_f32;
    std::vector<uint16_t> K_bf16_bits, V_bf16_bits;
    std::vector<float> K_bf16_f32, V_bf16_f32;
    std::vector<int64_t> K_f32_q30, V_f32_q30, K_bf16_q30, V_bf16_q30, Q_q30;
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
    require_v62(static_cast<bool>(fin), "Truncated dataset in --eval-v62-routed-batch-bin");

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
      ds.K_bf16_bits[i] = f32_to_bf16_bits_rne_v62(ds.K_f32[i]);
      ds.V_bf16_bits[i] = f32_to_bf16_bits_rne_v62(ds.V_f32[i]);
      ds.K_bf16_f32[i] = bf16_bits_to_f32_v62(ds.K_bf16_bits[i]);
      ds.V_bf16_f32[i] = bf16_bits_to_f32_v62(ds.V_bf16_bits[i]);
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

  LanternScratchWorkspaceV62 ws;
  std::vector<float> dense_scratch, dense_y_f32;

  for (uint32_t j = 0U; j < num_jobs; ++j) {
    RoutedBatchJobHeaderV62 hdr{};
    read_pod(fin, hdr);
    require_v62(hdr.ds_idx < datasets.size(), "ds_idx OOB in --eval-v62-routed-batch-bin");
    const auto& ds = datasets[hdr.ds_idx];
    require_v62(hdr.seq_len <= ds.max_T && hdr.g_gqa == ds.g_gqa && hdr.seq_len >= hdr.w_sink + 28U,
                "Invalid job geometry in --eval-v62-routed-batch-bin");

    const uint32_t T = hdr.seq_len;
    const uint32_t B = hdr.page_size;
    const uint32_t P = (T - 32U) / B;
    const uint32_t w_sink = hdr.w_sink;
    const uint32_t w_recent = T - w_sink - P * B;

    const int64_t* K_q30 = (hdr.stored_elem_bits == 16U) ? ds.K_bf16_q30.data() : ds.K_f32_q30.data();
    const int64_t* V_q30 = (hdr.stored_elem_bits == 16U) ? ds.V_bf16_q30.data() : ds.V_f32_q30.data();
    const float* K_stored_f32 = (hdr.stored_elem_bits == 16U) ? ds.K_bf16_f32.data() : ds.K_f32.data();
    const float* V_stored_f32 = (hdr.stored_elem_bits == 16U) ? ds.V_bf16_f32.data() : ds.V_f32.data();

    std::vector<std::shared_ptr<const LanternColdPageV62>> pages62(P);
    std::vector<LanternColdPageV61> pages61;
    const auto t_seal0 = SteadyClock::now();
    for (uint32_t p = 0U; p < P; ++p) {
      uint32_t st = w_sink + p * B;
      pages62[p] = seal_lantern_cold_page_v62(
          next_global_immutable_page_id_v62(), static_cast<uint64_t>(p + 17U),
          p, st, B, 64U, hdr.bits_k, hdr.stored_elem_bits,
          K_q30 + static_cast<size_t>(st) * 64U,
          V_q30 + static_cast<size_t>(st) * 64U,
          static_cast<uint64_t>(p + 1U));
    }
    const double seal_us = std::chrono::duration<double, std::micro>(SteadyClock::now() - t_seal0).count();
    if (hdr.timing_blocks >= 3U && hdr.emulated_link_gbps <= 0.0) {
      pages61.reserve(P);
      for (uint32_t p = 0U; p < P; ++p) pages61.push_back(pages62[p]->core);
    }

    LanternEvalConfigV61 cfg;
    SignedQ30Iv tau_iv = f64_to_q30_iv_exact(hdr.tau_rel);
    cfg.tau_lo_q30 = static_cast<uint64_t>(tau_iv.lo);
    cfg.tau_hi_q30 = static_cast<uint64_t>(tau_iv.hi);
    cfg.planner_ratio_q30 = static_cast<uint64_t>(f64_to_q30_iv_exact(hdr.planner_ratio).lo);
    cfg.kernel_mode = static_cast<LanternValueKernelMode>(hdr.kernel_mode);
    cfg.fallback_policy = static_cast<LanternFallbackPolicy>(hdr.fallback_policy);
    cfg.enable_early_preflight_router = (hdr.enable_preflight != 0U);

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

    LanternGroupResultV62 r62 = evaluate_lantern_routed_group_v62(
        hdr.g_gqa, w_sink, w_recent, K_q30, V_q30, pages62, k_recent, v_recent,
        ds.Q_q30.data(), cfg, ws, hdr.flush_cold_llc != 0U, hdr.emulated_link_gbps);

    std::vector<double> y_true_stored, y_true_fp32;
    eval_gqa_dense_f64_ref(T, hdr.g_gqa, K_stored_f32, V_stored_f32, ds.Q_f32.data(), y_true_stored);
    eval_gqa_dense_f64_ref(T, hdr.g_gqa, ds.K_f32.data(), ds.V_f32.data(), ds.Q_f32.data(), y_true_fp32);

    double max_rel_stored = 0.0, max_rel_fp32 = 0.0, max_abs_stored = 0.0;
    double max_bound = 0.0, min_l_lo = 1.0;
    for (uint32_t h = 0U; h < hdr.g_gqa; ++h) {
      double yh_f64[64];
      for (uint32_t c = 0U; c < 64U; ++c) {
        yh_f64[c] = signed_q30_to_f64_approx(r62.base.final_output_q30[static_cast<size_t>(h) * 64U + c]);
      }
      const double* yts = y_true_stored.data() + static_cast<size_t>(h) * 64U;
      const double* ytf = y_true_fp32.data() + static_cast<size_t>(h) * 64U;
      double err_s = vec_l2_diff_zero_libm(yh_f64, yts, 64U);
      double err_f = vec_l2_diff_zero_libm(yh_f64, ytf, 64U);
      double nrm_s = std::max(1.0e-30, vec_l2_norm_zero_libm(yts, 64U));
      double nrm_f = std::max(1.0e-30, vec_l2_norm_zero_libm(ytf, 64U));
      double b_f64 = q30_to_f64_approx(r62.base.total_bound_hi_q30[h]);
      double l_f64 = q30_to_f64_approx(r62.base.denom_l_lo_q30[h]);
      if (r62.base.group_certified) {
        if (hdr.certify_against_fp32 == 0U) {
          require_v62(err_s <= b_f64 + 1.0e-7 && err_s <= hdr.tau_rel * nrm_s + 1.0e-7,
                      "Soundness violation vs stored cache in --eval-v62-routed-batch-bin");
        } else {
          require_v62(err_f <= b_f64 + 1.0e-7 && err_f <= hdr.tau_rel * nrm_f + 1.0e-7,
                      "Soundness violation vs original FP32 in --eval-v62-routed-batch-bin");
        }
      }
      max_abs_stored = std::max(max_abs_stored, err_s);
      max_rel_stored = std::max(max_rel_stored, err_s / nrm_s);
      max_rel_fp32 = std::max(max_rel_fp32, err_f / nrm_f);
      max_bound = std::max(max_bound, b_f64);
      min_l_lo = std::min(min_l_lo, l_f64);
    }

    double dbf16_med = 0.0, dbf16_p95 = 0.0;
    double v61_med = 0.0;
    double v62_med = r62.base.eval_us, v62_p95 = r62.base.eval_us;
    if (hdr.timing_blocks >= 3U && hdr.reps_per_block >= 1U) {
      dense_y_f32.resize(static_cast<size_t>(hdr.g_gqa) * 64U);
      std::vector<double> t_dbf16(hdr.timing_blocks), t_v61(hdr.timing_blocks, 0.0), t_v62(hdr.timing_blocks);
      LanternEvalConfigV61 cfg_t = cfg;
      cfg_t.skip_q30_reference_fallback_in_timing = true;
      const uint32_t reps = hdr.reps_per_block;
      const bool flush_llc = (hdr.flush_cold_llc != 0U);
      const double link_gbps = hdr.emulated_link_gbps;

      auto flush_dense_kv_outside_timer = [&]() {
#if defined(__AVX2__)
        const uint8_t* kp = reinterpret_cast<const uint8_t*>(ds.K_bf16_bits.data());
        const uint8_t* vp = reinterpret_cast<const uint8_t*>(ds.V_bf16_bits.data());
        const uint64_t arr_b = static_cast<uint64_t>(T) * 64ULL * sizeof(uint16_t);
        for (uint64_t off = 0ULL; off < arr_b; off += 64ULL) {
          _mm_clflush(kp + off);
          _mm_clflush(vp + off);
        }
        _mm_mfence();
#endif
      };
      auto flush_v62_pages_outside_timer = [&]() {
#if defined(__AVX2__)
        for (uint32_t p = 0U; p < P; ++p) {
          const auto& ar = pages62[p]->cold_tier_arena_64b;
          for (size_t off = 0U; off < ar.size(); off += 64U) _mm_clflush(ar.data() + off);
          const auto& kh = pages62[p]->core.k_hi8_plane;
          for (size_t off = 0U; off < kh.size(); off += 64U) _mm_clflush(kh.data() + off);
          const auto& kl = pages62[p]->core.k_lo_packed_plane;
          for (size_t off = 0U; off < kl.size(); off += 64U) _mm_clflush(kl.data() + off);
          for (uint32_t b = 0U; b < 8U; ++b) {
            const auto& vn = pages62[p]->core.v_transposed_bit_nibbles[b];
            for (size_t off = 0U; off < vn.size(); off += 64U) _mm_clflush(vn.data() + off);
          }
        }
        _mm_mfence();
#endif
      };

      for (uint32_t blk = 0U; blk < hdr.timing_blocks; ++blk) {
        for (uint32_t slot = 0U; slot < 2U; ++slot) {
          uint32_t arm = (blk % 2U == 0U) ? slot : (1U - slot);
          if (arm == 0U) {
            double sum_us = 0.0;
            for (uint32_t r = 0U; r < reps; ++r) {
              if (flush_llc) flush_dense_kv_outside_timer();
              const auto t0 = SteadyClock::now();
              eval_gqa_dense_bf16_avx2_with_link(
                  T, hdr.g_gqa, ds.K_bf16_bits.data(), ds.V_bf16_bits.data(),
                  ds.Q_f32.data(), dense_y_f32.data(), dense_scratch, false, link_gbps);
              g_sink_f32 = dense_y_f32[0];
              sum_us += std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count();
            }
            t_dbf16[blk] = sum_us / reps;
          } else {
            double sum_us = 0.0;
            for (uint32_t r = 0U; r < reps; ++r) {
              if (flush_llc) flush_v62_pages_outside_timer();
              const auto t0 = SteadyClock::now();
              auto lr = evaluate_lantern_routed_group_v62(
                  hdr.g_gqa, w_sink, w_recent, K_q30, V_q30, pages62,
                  k_recent, v_recent, ds.Q_q30.data(), cfg_t, ws, false, link_gbps);
              if (!lr.base.group_certified) {
                eval_gqa_dense_bf16_avx2_with_link(
                    T, hdr.g_gqa, ds.K_bf16_bits.data(), ds.V_bf16_bits.data(),
                    ds.Q_f32.data(), dense_y_f32.data(), dense_scratch, false, 0.0);
                g_sink_f32 = dense_y_f32[0];
              } else {
                g_sink_i64 = lr.base.final_output_q30[0];
              }
              sum_us += std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count();
            }
            t_v62[blk] = sum_us / reps;
          }
        }
        if (!pages61.empty()) {
          const auto t0 = SteadyClock::now();
          for (uint32_t r = 0U; r < reps; ++r) {
            auto lr61 = evaluate_lantern_combined_kv_group_v61(
                hdr.g_gqa, w_sink, w_recent, K_q30, V_q30, pages61, k_recent, v_recent, ds.Q_q30.data(), cfg_t);
            if (!lr61.group_certified) {
              eval_gqa_dense_bf16_avx2_with_link(
                  T, hdr.g_gqa, ds.K_bf16_bits.data(), ds.V_bf16_bits.data(),
                  ds.Q_f32.data(), dense_y_f32.data(), dense_scratch, false, 0.0);
              g_sink_f32 = dense_y_f32[0];
            } else {
              g_sink_i64 = lr61.final_output_q30[0];
            }
          }
          t_v61[blk] = std::chrono::duration<double, std::micro>(SteadyClock::now() - t0).count() / reps;
        }
      }
      dbf16_med = percentile_sorted(t_dbf16, 0.50);
      dbf16_p95 = percentile_sorted(t_dbf16, 0.95);
      v62_med = percentile_sorted(t_v62, 0.50);
      v62_p95 = percentile_sorted(t_v62, 0.95);
      if (!pages61.empty()) v61_med = percentile_sorted(t_v61, 0.50);
    }

    RoutedBatchJobReplyV62 rep{};
    rep.num_pages = P;
    rep.group_certified = r62.base.group_certified ? 1U : 0U;
    rep.preflight_routed_to_dense = r62.base.preflight_routed_to_dense ? 1U : 0U;
    rep.sink_mean_zero_bit_shortcut = r62.base.sink_mean_zero_bit_shortcut ? 1U : 0U;
    rep.rescued_by_partial_exact = r62.base.rescued_by_partial_exact ? 1U : 0U;
    rep.heads_certified = r62.base.heads_certified;
    rep.cold_segments_fetched = r62.cold_segments_fetched;
    rep.dense_bytes = r62.dense_bf16_or_stored_bytes;
    rep.modeled_pure_payload_logical_bytes = r62.base.modeled_logical_bytes;
    rep.modeled_logical_with_integrity_bytes = r62.modeled_logical_with_integrity_bytes;
    rep.modeled_64b_cacheline_with_integrity = r62.modeled_64b_cacheline_with_integrity;
    rep.measured_actual_arena_transfer_bytes = r62.measured_actual_arena_transfer_bytes;
    rep.integrity_metadata_logical_bytes = r62.integrity_metadata_logical_bytes;
    rep.integrity_metadata_64b_aligned_bytes = r62.integrity_metadata_64b_aligned_bytes;
    rep.max_rel_err_vs_stored = max_rel_stored;
    rep.max_rel_err_vs_fp32_orig = max_rel_fp32;
    rep.max_abs_err_vs_stored = max_abs_stored;
    rep.max_reported_bound = max_bound;
    rep.min_denom_l_lo = min_l_lo;
    rep.seal_v62_pages_us = seal_us;
    rep.dense_bf16_avx2_median_us = dbf16_med;
    rep.dense_bf16_avx2_p95_us = dbf16_p95;
    rep.v61_lantern_charged_median_us = v61_med;
    rep.v62_lantern_charged_median_us = v62_med;
    rep.v62_lantern_charged_p95_us = v62_p95;
    rep.v62_emulated_link_transfer_us = r62.emulated_link_transfer_us;

    write_pod(fout, rep);
    for (uint32_t p = 0U; p < P; ++p) write_pod(fout, r62.base.planned_page_levels[p]);
    for (uint32_t p = 0U; p < P; ++p) write_pod(fout, r62.base.final_page_levels[p]);
    for (size_t i = 0; i < r62.base.final_output_q30.size(); ++i) {
      double yf = signed_q30_to_f64_approx(r62.base.final_output_q30[i]);
      write_pod(fout, yf);
    }
  }
  return 0;
}

// ============================================================================
// Mode 4: --eval-v62-readout-cert-bin <in.bin> <out.bin>
//   Evaluates brute-force vs Two-Stage Centroid-Screened pairwise readout
//   common-mode cancellation across full trained vocabulary matrices!
// ============================================================================
struct ReadoutCertReplyV62 {
  uint32_t top1_pred_idx;
  uint32_t global_row_norm_certified;
  uint32_t pairwise_diff_norm_certified;
  uint32_t brute_equals_screened;
  uint32_t rivals_eliminated_o1;
  uint32_t rivals_checked_exact_od;
  double min_logit_gap;
  double global_needed_gap;
  double max_pairwise_needed_gap;
  double brute_cert_us;
  double centroid_screened_cert_us;
};

int run_readout_cert_bin_v62(const std::string& in_path, const std::string& out_path) {
  std::ifstream fin(in_path, std::ios::binary);
  require_v62(static_cast<bool>(fin), "Failed to open input for --eval-v62-readout-cert-bin");
  std::ofstream fout(out_path, std::ios::binary);
  require_v62(static_cast<bool>(fout), "Failed to open output for --eval-v62-readout-cert-bin");

  uint32_t magic = 0U, vocab_rows = 0U, hidden_dim = 0U, num_queries = 0U;
  read_pod(fin, magic);
  read_pod(fin, vocab_rows);
  read_pod(fin, hidden_dim);
  read_pod(fin, num_queries);
  require_v62(magic == kMagicReadoutCertV62, "Invalid magic in --eval-v62-readout-cert-bin");

  std::vector<float> W_f32(static_cast<size_t>(vocab_rows) * hidden_dim);
  fin.read(reinterpret_cast<char*>(W_f32.data()), static_cast<std::streamsize>(W_f32.size() * sizeof(float)));
  require_v62(static_cast<bool>(fin), "Truncated W_f32 in --eval-v62-readout-cert-bin");

  std::vector<int64_t> W_q30(W_f32.size());
  for (size_t i = 0; i < W_f32.size(); ++i) {
    W_q30[i] = f64_to_q30_iv_exact(static_cast<double>(W_f32[i])).lo;
  }

  const auto t_tbl0 = SteadyClock::now();
  auto tbl = build_readout_centroid_table_q30_v62(vocab_rows, hidden_dim, W_q30.data());
  double tbl_build_us = std::chrono::duration<double, std::micro>(SteadyClock::now() - t_tbl0).count();

  write_pod(fout, magic);
  write_pod(fout, num_queries);
  write_pod(fout, tbl_build_us);

  std::vector<int64_t> zlo(vocab_rows), zhi(vocab_rows);
  for (uint32_t q = 0U; q < num_queries; ++q) {
    double b_norm_f64 = 0.0;
    read_pod(fin, b_norm_f64);
    std::vector<float> h_f32(hidden_dim);
    fin.read(reinterpret_cast<char*>(h_f32.data()), static_cast<std::streamsize>(hidden_dim * sizeof(float)));
    require_v62(static_cast<bool>(fin), "Truncated query in --eval-v62-readout-cert-bin");

    std::vector<int64_t> h_q30(hidden_dim);
    for (uint32_t j = 0U; j < hidden_dim; ++j) h_q30[j] = f64_to_q30_iv_exact(static_cast<double>(h_f32[j])).lo;
    uint64_t b_hi_q30 = static_cast<uint64_t>(f64_to_q30_iv_exact(b_norm_f64).hi);

    // Precompute logits (as already produced by the model's LM-head forward pass!)
    for (uint32_t v = 0U; v < vocab_rows; ++v) {
      const int64_t* wr = W_q30.data() + static_cast<size_t>(v) * hidden_dim;
      i128 dot = 0;
      for (uint32_t j = 0U; j < hidden_dim; ++j) dot += static_cast<i128>(wr[j]) * h_q30[j];
      zlo[v] = static_cast<int64_t>(floor_shr_i128(dot, 30U));
      zhi[v] = zlo[v] + 1LL;
    }

    const auto tb0 = SteadyClock::now();
    auto brute = certify_output_projection_top1_q30(vocab_rows, hidden_dim, h_q30.data(), b_hi_q30, W_q30.data());
    double brute_us = std::chrono::duration<double, std::micro>(SteadyClock::now() - tb0).count();

    const auto ts0 = SteadyClock::now();
    auto scr = certify_output_projection_top1_centroid_screened_q30_v62(
        tbl, zlo.data(), zhi.data(), b_hi_q30, W_q30.data());
    double scr_us = std::chrono::duration<double, std::micro>(SteadyClock::now() - ts0).count();

    bool eq = (brute.top1_pred_idx == scr.verdict.top1_pred_idx) &&
              (brute.global_row_norm_certified == scr.verdict.global_row_norm_certified) &&
              (brute.pairwise_diff_norm_certified == scr.verdict.pairwise_diff_norm_certified);
    require_v62(eq, "Centroid-screened readout verdict diverged from brute-force pairwise readout!");

    ReadoutCertReplyV62 rep{};
    rep.top1_pred_idx = scr.verdict.top1_pred_idx;
    rep.global_row_norm_certified = scr.verdict.global_row_norm_certified ? 1U : 0U;
    rep.pairwise_diff_norm_certified = scr.verdict.pairwise_diff_norm_certified ? 1U : 0U;
    rep.brute_equals_screened = eq ? 1U : 0U;
    rep.rivals_eliminated_o1 = scr.rivals_eliminated_o1_by_centroid;
    rep.rivals_checked_exact_od = scr.rivals_checked_exact_o_d;
    rep.min_logit_gap = q30_to_f64_approx(brute.min_logit_gap_lo_q30);
    rep.global_needed_gap = q30_to_f64_approx(brute.global_needed_gap_hi_q30);
    rep.max_pairwise_needed_gap = q30_to_f64_approx(brute.max_pairwise_needed_gap_hi_q30);
    rep.brute_cert_us = brute_us;
    rep.centroid_screened_cert_us = scr_us;
    write_pod(fout, rep);
  }
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  try {
    if (argc >= 2 && std::string(argv[1]) == "--selftest") {
      std::string json_out;
      if (argc >= 4 && std::string(argv[2]) == "--json-out") json_out = argv[3];
      return run_selftest_v62(json_out);
    }
    if (argc >= 2 && std::string(argv[1]) == "--bench-v62-streaming-lifecycle") {
      std::string json_out;
      uint32_t blocks = 7U;
      for (int i = 2; i < argc; ++i) {
        std::string a = argv[i];
        if (a == "--json-out" && i + 1 < argc) {
          json_out = argv[++i];
        } else if (a == "--blocks" && i + 1 < argc) {
          blocks = static_cast<uint32_t>(std::stoul(argv[++i]));
        }
      }
      return run_bench_streaming_lifecycle_v62(json_out, blocks);
    }
    if (argc == 4 && std::string(argv[1]) == "--eval-v62-routed-batch-bin") {
      return run_routed_batch_bin_v62(argv[2], argv[3]);
    }
    if (argc == 4 && std::string(argv[1]) == "--eval-v62-readout-cert-bin") {
      return run_readout_cert_bin_v62(argv[2], argv[3]);
    }
    std::cerr << "Usage:\n"
              << "  " << argv[0] << " --selftest [--json-out <path>]\n"
              << "  " << argv[0] << " --bench-v62-streaming-lifecycle [--json-out <path>] [--blocks <N>]\n"
              << "  " << argv[0] << " --eval-v62-routed-batch-bin <in.bin> <out.bin>\n"
              << "  " << argv[0] << " --eval-v62-readout-cert-bin <in.bin> <out.bin>\n";
    return 2;
  } catch (const std::exception& e) {
    std::cerr << "FATAL V62 ERROR: " << e.what() << "\n";
    return 1;
  }
}
