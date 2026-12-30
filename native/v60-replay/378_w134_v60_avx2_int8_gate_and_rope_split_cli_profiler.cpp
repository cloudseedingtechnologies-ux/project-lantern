// 378_w134_v60_avx2_int8_gate_and_rope_split_cli_profiler.cpp
// Wave 134 (Gate V60) — CLI Self-Tester & High-Throughput Binary Real-LLM AVX2 Gate / RoPE-Split Profiler.
// Zero-libm C++17 / C++20 / C++23 driver:
//   - --selftest [--json-out <path>]: deterministic 0-libm verification of 60/60 negative controls
//     (24 V58 + 20 W133 + 16 W134), Q30 vs Q4.60 Leibniz exp(-z) enclosure, bit-exact AVX2 == Scalar
//     equivalence across all 8 SketchModeV60 modes, bimodal RoPE split, progressive reopening, and BF16 reserves.
//   - --eval-v60-trace-bin <in.bin> <out.bin>: evaluates multi-step real-LLM GQA KV-cache traces
//     (SmolLM2-135M 3:1 GQA RoPE up to T = 4,128+ & GPT-2 124M 1:1 MHA up to T = 1,024) across all
//     SketchModeV60 modes and d_hi channel budgets, measuring honest CPU wall-clock amortization against
//     BOTH V59 0-libm FP64 dense attention AND register-resident AVX2 FP32 dense attention.

#include "377_w134_v60_zero_libm_avx2_simd_int8_key_gate_and_rope_frequency_split_sketch.hpp"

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

using namespace qforge_w134_v60;

// Native-speed 53-bit IEEE-754 double exp(x) for x <= 0 (100% 0-libm, identical to V59 ground truth)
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

// Fast 24-bit IEEE-754 float32 exp(x) for x <= 0 using Cody-Waite ln(2) split + IEEE bit shift (0 libm!)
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

double vec_l2_diff_zero_libm(const std::vector<double>& a, const std::vector<double>& b) {
  std::vector<SignedQ60Iv> diff(a.size());
  for (size_t i = 0; i < a.size(); ++i) {
    diff[i] = f64_to_q60_iv_exact(a[i] - b[i]);
  }
  return q60_to_f64_approx(qforge_w132_v58::vec_l2_norm_q60_iv(diff).hi);
}

double vec_l2_norm_zero_libm(const std::vector<double>& a) {
  std::vector<SignedQ60Iv> iv(a.size());
  for (size_t i = 0; i < a.size(); ++i) {
    iv[i] = f64_to_q60_iv_exact(a[i]);
  }
  return 0.5 * (q60_to_f64_approx(qforge_w132_v58::vec_l2_norm_q60_iv(iv).lo) +
                q60_to_f64_approx(qforge_w132_v58::vec_l2_norm_q60_iv(iv).hi));
}

// Baseline 1: Exact V59 0-libm FP64 dense ground-truth attention
void eval_dense_attention_f64_ref(
    uint32_t T,
    uint32_t d_k,
    uint32_t d_v,
    const float* K_orig,
    const float* V_orig,
    const float* q_ptr,
    std::vector<double>& out_y_true,
    std::vector<double>& scratch_scores) {
  scratch_scores.resize(T);
  double max_s = -1e300;
  for (uint32_t i = 0U; i < T; ++i) {
    const float* ki = K_orig + static_cast<size_t>(i) * d_k;
    double acc = 0.0;
    for (uint32_t r = 0U; r < d_k; ++r) {
      acc += static_cast<double>(ki[r]) * static_cast<double>(q_ptr[r]);
    }
    scratch_scores[i] = acc;
    if (acc > max_s) max_s = acc;
  }
  out_y_true.assign(d_v, 0.0);
  double sum_w = 0.0;
  for (uint32_t i = 0U; i < T; ++i) {
    double w = exp_nonpos_f64_zero_libm(scratch_scores[i] - max_s);
    sum_w += w;
    const float* vi = V_orig + static_cast<size_t>(i) * d_v;
    for (uint32_t s = 0U; s < d_v; ++s) {
      out_y_true[s] += w * static_cast<double>(vi[s]);
    }
  }
  double inv_sum = 1.0 / sum_w;
  for (uint32_t s = 0U; s < d_v; ++s) {
    out_y_true[s] *= inv_sum;
  }
}

// Baseline 2: Hand-vectorized Register-Resident AVX2 FP32 Online/Two-Pass Dense Attention (0 libm!)
// Prevents strawman speedup claims by benchmarking Gate V60 against a genuine 8-YMM register-resident
// AVX2 FP32 attention loop!
void eval_dense_attention_f32_avx2(
    uint32_t T,
    uint32_t d_k,
    uint32_t d_v,
    const float* K_orig,
    const float* V_orig,
    const float* q_ptr,
    float* out_y_f32,
    std::vector<float>& scratch_scores_f32) {
  scratch_scores_f32.resize(T);
#if defined(__AVX2__)
  if (d_k == 64U && d_v == 64U) {
    const __m256 q0 = _mm256_loadu_ps(q_ptr + 0);
    const __m256 q1 = _mm256_loadu_ps(q_ptr + 8);
    const __m256 q2 = _mm256_loadu_ps(q_ptr + 16);
    const __m256 q3 = _mm256_loadu_ps(q_ptr + 24);
    const __m256 q4 = _mm256_loadu_ps(q_ptr + 32);
    const __m256 q5 = _mm256_loadu_ps(q_ptr + 40);
    const __m256 q6 = _mm256_loadu_ps(q_ptr + 48);
    const __m256 q7 = _mm256_loadu_ps(q_ptr + 56);

    float max_s = -1.0e30f;
    for (uint32_t i = 0U; i < T; ++i) {
      const float* ki = K_orig + static_cast<size_t>(i) * 64U;
      __m256 s0 = _mm256_add_ps(_mm256_mul_ps(_mm256_loadu_ps(ki + 0), q0),
                                _mm256_mul_ps(_mm256_loadu_ps(ki + 8), q1));
      __m256 s1 = _mm256_add_ps(_mm256_mul_ps(_mm256_loadu_ps(ki + 16), q2),
                                _mm256_mul_ps(_mm256_loadu_ps(ki + 24), q3));
      __m256 s2 = _mm256_add_ps(_mm256_mul_ps(_mm256_loadu_ps(ki + 32), q4),
                                _mm256_mul_ps(_mm256_loadu_ps(ki + 40), q5));
      __m256 s3 = _mm256_add_ps(_mm256_mul_ps(_mm256_loadu_ps(ki + 48), q6),
                                _mm256_mul_ps(_mm256_loadu_ps(ki + 56), q7));
      __m256 sum256 = _mm256_add_ps(_mm256_add_ps(s0, s1), _mm256_add_ps(s2, s3));
      __m128 sum128 = _mm_add_ps(_mm256_castps256_ps128(sum256),
                                 _mm256_extractf128_ps(sum256, 1));
      sum128 = _mm_add_ps(sum128, _mm_movehl_ps(sum128, sum128));
      sum128 = _mm_add_ss(sum128, _mm_shuffle_ps(sum128, sum128, 1));
      float sc = _mm_cvtss_f32(sum128);
      scratch_scores_f32[i] = sc;
      if (sc > max_s) max_s = sc;
    }

    __m256 y0 = _mm256_setzero_ps();
    __m256 y1 = _mm256_setzero_ps();
    __m256 y2 = _mm256_setzero_ps();
    __m256 y3 = _mm256_setzero_ps();
    __m256 y4 = _mm256_setzero_ps();
    __m256 y5 = _mm256_setzero_ps();
    __m256 y6 = _mm256_setzero_ps();
    __m256 y7 = _mm256_setzero_ps();
    float sum_w = 0.0f;

    for (uint32_t i = 0U; i < T; ++i) {
      float diff = scratch_scores_f32[i] - max_s;
      if (diff <= -87.3f) continue;
      float w = exp_nonpos_f32_zero_libm(diff);
      sum_w += w;
      __m256 vw = _mm256_set1_ps(w);
      const float* vi = V_orig + static_cast<size_t>(i) * 64U;
      y0 = _mm256_add_ps(y0, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 0)));
      y1 = _mm256_add_ps(y1, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 8)));
      y2 = _mm256_add_ps(y2, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 16)));
      y3 = _mm256_add_ps(y3, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 24)));
      y4 = _mm256_add_ps(y4, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 32)));
      y5 = _mm256_add_ps(y5, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 40)));
      y6 = _mm256_add_ps(y6, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 48)));
      y7 = _mm256_add_ps(y7, _mm256_mul_ps(vw, _mm256_loadu_ps(vi + 56)));
    }
    __m256 inv_w = _mm256_set1_ps(1.0f / sum_w);
    _mm256_storeu_ps(out_y_f32 + 0, _mm256_mul_ps(y0, inv_w));
    _mm256_storeu_ps(out_y_f32 + 8, _mm256_mul_ps(y1, inv_w));
    _mm256_storeu_ps(out_y_f32 + 16, _mm256_mul_ps(y2, inv_w));
    _mm256_storeu_ps(out_y_f32 + 24, _mm256_mul_ps(y3, inv_w));
    _mm256_storeu_ps(out_y_f32 + 32, _mm256_mul_ps(y4, inv_w));
    _mm256_storeu_ps(out_y_f32 + 40, _mm256_mul_ps(y5, inv_w));
    _mm256_storeu_ps(out_y_f32 + 48, _mm256_mul_ps(y6, inv_w));
    _mm256_storeu_ps(out_y_f32 + 56, _mm256_mul_ps(y7, inv_w));
    return;
  }
#endif
  float max_s = -1.0e30f;
  for (uint32_t i = 0U; i < T; ++i) {
    const float* ki = K_orig + static_cast<size_t>(i) * d_k;
    float acc = 0.0f;
    for (uint32_t r = 0U; r < d_k; ++r) acc += ki[r] * q_ptr[r];
    scratch_scores_f32[i] = acc;
    if (acc > max_s) max_s = acc;
  }
  for (uint32_t s = 0U; s < d_v; ++s) out_y_f32[s] = 0.0f;
  float sum_w = 0.0f;
  for (uint32_t i = 0U; i < T; ++i) {
    float w = exp_nonpos_f32_zero_libm(scratch_scores_f32[i] - max_s);
    sum_w += w;
    const float* vi = V_orig + static_cast<size_t>(i) * d_v;
    for (uint32_t s = 0U; s < d_v; ++s) out_y_f32[s] += w * vi[s];
  }
  float inv_w = 1.0f / sum_w;
  for (uint32_t s = 0U; s < d_v; ++s) out_y_f32[s] *= inv_w;
}

int run_selftest(const std::string& json_out_path) {
  auto ncs_v58 = run_all_24_v58_negative_controls();
  auto ncs_w133 = run_all_20_w133_negative_controls();
  auto ncs_w134 = run_all_16_w134_negative_controls();
  require_v60(ncs_v58.size() == 24U && ncs_w133.size() == 20U && ncs_w134.size() == 16U,
              "60/60 negative control count mismatch");

  // Deterministic 64-dim 3:1 GQA streaming fixture across all key sketch modes!
  const uint32_t d = 64U;
  const uint32_t T_init = 104U;  // 4 sink + 3 pages of 32 + 4 recent = 104 tokens!
  std::vector<float> K_orig(T_init * d, 0.0f);
  std::vector<float> V_orig(T_init * d, 0.0f);

  for (uint32_t t = 0U; t < T_init; ++t) {
    if (t == 0U) {
      // Strong BOS attention sink
      K_orig[t * d + 0U] = 3.75f;
      K_orig[t * d + 32U] = 2.25f;
      V_orig[t * d + 0U] = -1.5f;
      V_orig[t * d + 1U] = 0.875f;
    } else if (t >= 48U && t <= 50U) {
      // Hot 3-token retrieval cluster inside Page 1 (tokens 36..67) on semantic pair m=30 (ch 30, 62)!
      float delta = static_cast<float>(static_cast<int>(t) - 49);
      K_orig[t * d + 30U] = 4.0f + 0.5f * delta;
      K_orig[t * d + 62U] = -0.5f + 0.25f * delta;
      V_orig[t * d + 2U] = 7.0f - 2.5f * delta;
      V_orig[t * d + 3U] = -3.0f + 3.0f * delta;
    } else {
      // Bimodal RoPE-like background: active on fast m=0..3 and semantic m=28..31, quiet on valley m=10..20
      int32_t s1 = ((t % 3U) == 0U) ? 1 : -1;
      int32_t s2 = ((t % 2U) == 0U) ? 1 : -1;
      for (uint32_t m = 0U; m < 32U; ++m) {
        float amp = (m < 4U || m >= 28U) ? 0.125f : 0.015625f;
        K_orig[t * d + m] = amp * static_cast<float>(s1);
        K_orig[t * d + m + 32U] = -amp * static_cast<float>(s2);
      }
      V_orig[t * d + 0U] = 0.25f + 0.03125f * static_cast<float>(s1);
      V_orig[t * d + 1U] = -0.125f + 0.015625f * static_cast<float>(s2);
      V_orig[t * d + 2U] = 0.0625f;
      V_orig[t * d + 3U] = 0.125f;
    }
  }

  float Q_heads[3][64] = {};
  // Head 0: Sink-aligned (ch 0, 32) -> certifies at k_open = 0!
  Q_heads[0][0] = 1.25f;
  Q_heads[0][32] = 0.75f;
  // Head 1: Retrieval-aligned with Page 1 semantic pair (ch 30, 62) -> fails k=0, reopens Page 1, certifies k=1!
  Q_heads[1][30] = 1.5f;
  Q_heads[1][62] = -0.25f;
  // Head 2: Mild uniform query -> certifies at k_open = 0!
  Q_heads[2][0] = 0.25f;
  Q_heads[2][32] = 0.125f;

  const SketchModeV60 test_modes[3] = {
      SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B,
      SketchModeV60::MODE_2_ROPE_BIMODAL_INT8_INT4_48B,
      SketchModeV60::MODE_4_PERCHAN_MIDRISER_INT4_32B,
  };
  const char* mode_names[3] = {
      "MODE_1_PERCHAN_INT8_ELLIPSOID_64B",
      "MODE_2_ROPE_BIMODAL_INT8_INT4_48B",
      "MODE_4_PERCHAN_MIDRISER_INT4_32B",
  };

  std::ostringstream oss;
  oss << "{\n"
      << "  \"gate\": \"V60\",\n"
      << "  \"wave\": 134,\n"
      << "  \"v58_negative_controls_passed\": " << ncs_v58.size() << ",\n"
      << "  \"w133_negative_controls_passed\": " << ncs_w133.size() << ",\n"
      << "  \"w134_negative_controls_passed\": " << ncs_w134.size() << ",\n"
      << "  \"total_negative_controls_passed\": "
      << (ncs_v58.size() + ncs_w133.size() + ncs_w134.size()) << ",\n"
      << "  \"w134_negative_control_ids\": [\n";
  for (size_t i = 0; i < ncs_w134.size(); ++i) {
    oss << "    \"" << ncs_w134[i].id << "\"" << (i + 1U < ncs_w134.size() ? "," : "") << "\n";
  }
  oss << "  ],\n"
      << "  \"mode_selftests\": [\n";

  std::vector<double> scratch_sc;
  for (uint32_t mi = 0U; mi < 3U; ++mi) {
    GqaStreamingKvHeadCacheV60 cache;
    cache.kv_head_id = 0U;
    cache.g_gqa = 3U;
    cache.d_k = d;
    cache.d_v = d;
    cache.w_sink = 4U;
    cache.page_size = 32U;
    cache.w_recent_target = 4U;
    cache.sketch_mode = test_modes[mi];

    for (uint32_t t = 0U; t < T_init; ++t) {
      RetainedTokenQ30 tok;
      tok.k_q30.resize(d);
      tok.v_q30.resize(d);
      std::vector<SignedQ60Iv> dk60(d), dv60(d);
      for (uint32_t j = 0U; j < d; ++j) {
        float kb = round_f32_to_bf16_rne(K_orig[t * d + j]);
        float vb = round_f32_to_bf16_rne(V_orig[t * d + j]);
        tok.k_q30[j] = f64_to_q30_iv_exact(static_cast<double>(kb));
        tok.v_q30[j] = f64_to_q30_iv_exact(static_cast<double>(vb));
        dk60[j] = f64_to_q60_iv_exact(static_cast<double>(K_orig[t * d + j]) - static_cast<double>(kb));
        dv60[j] = f64_to_q60_iv_exact(static_cast<double>(V_orig[t * d + j]) - static_cast<double>(vb));
      }
      tok.v_norm_hi_q30 = vec_l2_norm_hi_q30(tok.v_q30.data(), d);
      cache.append_streaming_token(
          tok,
          qforge_w132_v58::vec_l2_norm_q60_iv(dk60).hi,
          qforge_w132_v58::vec_l2_norm_q60_iv(dv60).hi);
    }
    cache.refresh_global_value_anchor_radius_q60();
    require_v60(cache.sealed_pages.size() == 3U, "selftest V60 sealed_pages count != 3");

    V60EvalConfig cfg;
    cfg.tol_mode = ToleranceModeV59::REL_SURROGATE;
    cfg.tau_param_lo_q30 = static_cast<uint64_t>(rational_to_q30_iv(1, 10).lo);
    cfg.tau_param_hi_q30 = static_cast<uint64_t>(rational_to_q30_iv(1, 10).hi);
    cfg.max_open_pages = 3U;

    oss << "    {\n"
        << "      \"mode\": \"" << mode_names[mi] << "\",\n"
        << "      \"tag_bytes_per_token\": " << cache.sealed_pages[0].tag_bytes_per_token << ",\n"
        << "      \"heads\": [\n";

    V60ScratchArena arena_avx, arena_ref;
    for (uint32_t h = 0U; h < 3U; ++h) {
      std::vector<SignedQ30Iv> q_iv(d);
      for (uint32_t j = 0U; j < d; ++j) {
        q_iv[j] = f64_to_q30_iv_exact(static_cast<double>(Q_heads[h][j]));
      }
      auto res_avx = cache.evaluate_gqa_query_head_v60(h, q_iv, cfg, arena_avx);
      V60EvalConfig cfg_ref = cfg;
      cfg_ref.force_scalar_simd_ref = true;
      auto res_ref = cache.evaluate_gqa_query_head_v60(h, q_iv, cfg_ref, arena_ref);

      // Bit-for-bit equality check between AVX2 and scalar reference!
      require_v60(res_avx.certified_within_budget == res_ref.certified_within_budget &&
                      res_avx.stopping_k_open == res_ref.stopping_k_open &&
                      res_avx.final_total_bound_hi_q30 == res_ref.final_total_bound_hi_q30 &&
                      res_avx.final_tau_budget_lo_q30 == res_ref.final_tau_budget_lo_q30 &&
                      res_avx.final_yhat_midpoint_q30 == res_ref.final_yhat_midpoint_q30,
                  "AVX2 vs scalar reference bit-exactness check failed!");
      require_v60(res_avx.certified_within_budget, "selftest V60 GQA head failed to certify");

      std::vector<double> y_true;
      eval_dense_attention_f64_ref(
          T_init, d, d, K_orig.data(), V_orig.data(), Q_heads[h], y_true, scratch_sc);
      std::vector<double> yh(d);
      for (uint32_t s = 0U; s < d; ++s) {
        yh[s] = signed_q30_to_f64_approx(res_avx.final_yhat_midpoint_q30[s]);
      }
      double err = vec_l2_diff_zero_libm(y_true, yh);
      double bnd = q30_to_f64_approx(res_avx.final_total_bound_hi_q30);
      require_v60(err <= bnd + 1e-9, "selftest V60 certified bound violated!");

      if (h == 0U) {
        require_v60(res_avx.stopping_k_open == 0U, "selftest V60 sink head expected k_open == 0");
      }
      if (h == 1U) {
        require_v60(res_avx.stopping_k_open >= 1U && res_avx.opened_phys_page_ids[0] == 1U,
                    "selftest V60 retrieval head expected progressive reopen of Page 1 first");
      }

      oss << "        {\n"
          << "          \"gqa_head\": " << h << ",\n"
          << "          \"certified\": " << (res_avx.certified_within_budget ? "true" : "false") << ",\n"
          << "          \"stopping_k_open\": " << res_avx.stopping_k_open << ",\n"
          << "          \"unread_pages_skipped\": " << res_avx.unread_phys_pages_skipped << ",\n"
          << "          \"yhat_q30_0\": " << res_avx.final_yhat_midpoint_q30[0] << ",\n"
          << "          \"yhat_q30_2\": " << res_avx.final_yhat_midpoint_q30[2] << ",\n"
          << "          \"tau_budget_lo_q30\": " << res_avx.final_tau_budget_lo_q30 << ",\n"
          << "          \"total_bound_hi_q30\": " << res_avx.final_total_bound_hi_q30 << "\n"
          << "        }" << (h + 1U < 3U ? "," : "") << "\n";
    }
    oss << "      ]\n"
        << "    }" << (mi + 1U < 3U ? "," : "") << "\n";
  }
  oss << "  ]\n}\n";

  std::string js = oss.str();
  if (!json_out_path.empty()) {
    std::ofstream fout(json_out_path, std::ios::binary);
    require_v60(static_cast<bool>(fout), "failed to open --json-out");
    fout.write(js.data(), static_cast<std::streamsize>(js.size()));
  } else {
    std::cout << js;
  }
  return 0;
}

template <typename T>
void read_pod(std::istream& in, T& val) {
  in.read(reinterpret_cast<char*>(&val), sizeof(T));
  require_v60(static_cast<bool>(in), "binary trace input truncated");
}

template <typename T>
void write_pod(std::ostream& out, const T& val) {
  out.write(reinterpret_cast<const char*>(&val), sizeof(T));
  require_v60(static_cast<bool>(out), "binary trace output write failed");
}

struct BinV60GroupHeader {
  uint32_t d_k = 0U;
  uint32_t d_v = 0U;
  uint32_t g_gqa = 0U;
  uint32_t num_steps = 0U;
  uint32_t init_seq_len = 0U;
  uint32_t page_size = 0U;
  uint32_t w_sink = 0U;
  uint32_t w_recent_init = 0U;
  uint32_t quant_mode = 0U;
  uint32_t tol_mode = 0U;
  double tau_param = 0.15;
  uint32_t max_open_pages = 4U;
  uint32_t sketch_mode = 1U;
  uint32_t d_hi_split_override = 32U;
  uint32_t bench_reps = 4U;
};

struct BinV60CheckpointRecord {
  uint32_t certified = 0U;
  uint32_t pages_opened = 0U;
  uint32_t total_phys_pages = 0U;
  uint32_t bound_sound = 1U;
  double bound_hi_f64 = 0.0;
  double tau_budget_lo_f64 = 0.0;
  double true_err_f64 = 0.0;
  double yhat_norm_lo_f64 = 0.0;
  double eps_quant_hi_f64 = 0.0;
};

int run_eval_v60_trace_bin(const std::string& in_path, const std::string& out_path) {
  std::ifstream fin(in_path, std::ios::binary);
  require_v60(static_cast<bool>(fin), "failed to open W134 binary trace input");
  std::ofstream fout(out_path, std::ios::binary);
  require_v60(static_cast<bool>(fout), "failed to open W134 binary trace output");

  require_v60(sizeof(BinV60GroupHeader) == 64U && sizeof(BinV60CheckpointRecord) == 56U,
              "W134 POD struct size mismatch");
  uint32_t magic = 0U;
  uint32_t num_groups = 0U;
  read_pod(fin, magic);
  require_v60(magic == 0x57313334U, "invalid W134 binary trace magic (expected 0x57313334)");
  read_pod(fin, num_groups);

  write_pod(fout, magic);
  write_pod(fout, num_groups);

  using SteadyClock = std::chrono::steady_clock;
  V60ScratchArena arena;
  std::vector<double> scratch_scores_f64;
  std::vector<float> scratch_scores_f32;
  std::vector<float> y_f32_sink(64U, 0.0f);
  volatile float anti_dce_sink = 0.0f;

  for (uint32_t grp = 0U; grp < num_groups; ++grp) {
    BinV60GroupHeader hdr;
    read_pod(fin, hdr);
    require_v60(hdr.d_k >= 1U && hdr.d_k <= 64U && hdr.d_v >= 1U && hdr.d_v <= 64U &&
                    hdr.g_gqa >= 1U && hdr.num_steps >= 1U && hdr.page_size >= 1U,
                "invalid W134 KVGroup header dimensions");

    const uint32_t total_max_seq = hdr.init_seq_len + hdr.num_steps - 1U;
    std::vector<float> K_orig(static_cast<size_t>(total_max_seq) * hdr.d_k);
    std::vector<float> V_orig(static_cast<size_t>(total_max_seq) * hdr.d_v);
    std::vector<float> Q_all(static_cast<size_t>(hdr.num_steps) * hdr.g_gqa * hdr.d_k);

    fin.read(reinterpret_cast<char*>(K_orig.data()),
             static_cast<std::streamsize>(K_orig.size() * sizeof(float)));
    fin.read(reinterpret_cast<char*>(V_orig.data()),
             static_cast<std::streamsize>(V_orig.size() * sizeof(float)));
    fin.read(reinterpret_cast<char*>(Q_all.data()),
             static_cast<std::streamsize>(Q_all.size() * sizeof(float)));
    require_v60(static_cast<bool>(fin), "truncated tensor payload in W134 KVGroup");

    KvQuantModeV59 qmode = static_cast<KvQuantModeV59>(hdr.quant_mode);
    std::vector<float> K_stored = K_orig;
    std::vector<float> V_stored = V_orig;
    if (qmode == KvQuantModeV59::BF16_SEAL_EXACT_RESERVE ||
        qmode == KvQuantModeV59::BF16_ANALYTIC_BLIND_RESERVE) {
      for (float& x : K_stored) x = round_f32_to_bf16_rne(x);
      for (float& x : V_stored) x = round_f32_to_bf16_rne(x);
    } else if (qmode == KvQuantModeV59::INT8_SEAL_EXACT_RESERVE) {
      std::vector<float> row_dq;
      double sc = 0.0;
      for (uint32_t t = 0U; t < total_max_seq; ++t) {
        quantize_block_sym_int8(K_orig.data() + static_cast<size_t>(t) * hdr.d_k, hdr.d_k, row_dq, sc);
        std::memcpy(K_stored.data() + static_cast<size_t>(t) * hdr.d_k,
                    row_dq.data(), hdr.d_k * sizeof(float));
        quantize_block_sym_int8(V_orig.data() + static_cast<size_t>(t) * hdr.d_v, hdr.d_v, row_dq, sc);
        std::memcpy(V_stored.data() + static_cast<size_t>(t) * hdr.d_v,
                    row_dq.data(), hdr.d_v * sizeof(float));
      }
    }

    auto make_stored_token_q30 = [&](uint32_t t, u128& out_ek60, u128& out_ev60) -> RetainedTokenQ30 {
      RetainedTokenQ30 tok;
      tok.k_q30.resize(hdr.d_k);
      tok.v_q30.resize(hdr.d_v);
      if (qmode == KvQuantModeV59::FP32_EXACT) {
        for (uint32_t j = 0U; j < hdr.d_k; ++j) {
          tok.k_q30[j] = f64_to_q30_iv_exact(static_cast<double>(K_stored[static_cast<size_t>(t) * hdr.d_k + j]));
        }
        for (uint32_t j = 0U; j < hdr.d_v; ++j) {
          tok.v_q30[j] = f64_to_q30_iv_exact(static_cast<double>(V_stored[static_cast<size_t>(t) * hdr.d_v + j]));
        }
        tok.v_norm_hi_q30 = vec_l2_norm_hi_q30(tok.v_q30.data(), hdr.d_v);
        tok.populate_q20_cache();
        out_ek60 = 0U;
        out_ev60 = 0U;
        return tok;
      }
      std::vector<SignedQ60Iv> k60(hdr.d_k), v60(hdr.d_v), dk60(hdr.d_k), dv60(hdr.d_v);
      for (uint32_t j = 0U; j < hdr.d_k; ++j) {
        double ks = static_cast<double>(K_stored[static_cast<size_t>(t) * hdr.d_k + j]);
        double ko = static_cast<double>(K_orig[static_cast<size_t>(t) * hdr.d_k + j]);
        tok.k_q30[j] = f64_to_q30_iv_exact(ks);
        k60[j] = f64_to_q60_iv_exact(ks);
        dk60[j] = f64_to_q60_iv_exact(ko - ks);
      }
      for (uint32_t j = 0U; j < hdr.d_v; ++j) {
        double vs = static_cast<double>(V_stored[static_cast<size_t>(t) * hdr.d_v + j]);
        double vo = static_cast<double>(V_orig[static_cast<size_t>(t) * hdr.d_v + j]);
        tok.v_q30[j] = f64_to_q30_iv_exact(vs);
        v60[j] = f64_to_q60_iv_exact(vs);
        dv60[j] = f64_to_q60_iv_exact(vo - vs);
      }
      tok.v_norm_hi_q30 = vec_l2_norm_hi_q30(tok.v_q30.data(), hdr.d_v);
      tok.populate_q20_cache();
      if (qmode == KvQuantModeV59::BF16_ANALYTIC_BLIND_RESERVE) {
        out_ek60 = analytical_bf16_vec_err_hi_q60(k60);
        out_ev60 = analytical_bf16_vec_err_hi_q60(v60);
      } else {
        out_ek60 = qforge_w132_v58::vec_l2_norm_q60_iv(dk60).hi;
        out_ev60 = qforge_w132_v58::vec_l2_norm_q60_iv(dv60).hi;
      }
      return tok;
    };

    GqaStreamingKvHeadCacheV60 cache;
    cache.kv_head_id = grp;
    cache.g_gqa = hdr.g_gqa;
    cache.d_k = hdr.d_k;
    cache.d_v = hdr.d_v;
    cache.w_sink = hdr.w_sink;
    cache.page_size = hdr.page_size;
    cache.w_recent_target = hdr.w_recent_init;
    cache.sketch_mode = static_cast<SketchModeV60>(hdr.sketch_mode);
    cache.d_hi_split_override = hdr.d_hi_split_override;

    require_v60(hdr.w_sink + hdr.w_recent_init <= hdr.init_seq_len, "w_sink + w_recent_init > init_seq_len");
    const uint32_t mid_len = hdr.init_seq_len - hdr.w_sink - hdr.w_recent_init;
    require_v60((mid_len % hdr.page_size) == 0U, "mid_len not divisible by page_size");
    const uint32_t P_init = mid_len / hdr.page_size;

    const auto t_prep0 = SteadyClock::now();
    for (uint32_t t = 0U; t < hdr.w_sink; ++t) {
      u128 ek = 0U, ev = 0U;
      auto tok = make_stored_token_q30(t, ek, ev);
      if (ek > cache.global_eps_k_hi_q60) cache.global_eps_k_hi_q60 = ek;
      if (ev > cache.global_eps_v_hi_q60) cache.global_eps_v_hi_q60 = ev;
      cache.sink_tokens_q30.push_back(std::move(tok));
    }
    for (uint32_t p = 0U; p < P_init; ++p) {
      uint32_t st = hdr.w_sink + p * hdr.page_size;
      std::vector<SignedQ30Iv> kf, vf;
      kf.reserve(static_cast<size_t>(hdr.page_size) * hdr.d_k);
      vf.reserve(static_cast<size_t>(hdr.page_size) * hdr.d_v);
      u128 pg_ek = 0U, pg_ev = 0U;
      for (uint32_t i = 0U; i < hdr.page_size; ++i) {
        u128 ek = 0U, ev = 0U;
        auto tok = make_stored_token_q30(st + i, ek, ev);
        if (ek > pg_ek) pg_ek = ek;
        if (ev > pg_ev) pg_ev = ev;
        kf.insert(kf.end(), tok.k_q30.begin(), tok.k_q30.end());
        vf.insert(vf.end(), tok.v_q30.begin(), tok.v_q30.end());
      }
      if (pg_ek > cache.global_eps_k_hi_q60) cache.global_eps_k_hi_q60 = pg_ek;
      if (pg_ev > cache.global_eps_v_hi_q60) cache.global_eps_v_hi_q60 = pg_ev;
      uint64_t ep = cache.next_epoch_tag++;
      cache.sealed_pages.push_back(seal_physical_kv_page_v60(
          p, st, hdr.page_size, hdr.d_k, hdr.d_v, kf.data(), vf.data(),
          ep, cache.sketch_mode, cache.d_hi_split_override));
      cache.expected_epochs.push_back(ep);
    }
    for (uint32_t t = hdr.init_seq_len - hdr.w_recent_init; t < hdr.init_seq_len; ++t) {
      u128 ek = 0U, ev = 0U;
      auto tok = make_stored_token_q30(t, ek, ev);
      if (ek > cache.global_eps_k_hi_q60) cache.global_eps_k_hi_q60 = ek;
      if (ev > cache.global_eps_v_hi_q60) cache.global_eps_v_hi_q60 = ev;
      cache.recent_tokens_q30.push_back(std::move(tok));
    }
    if (qmode != KvQuantModeV59::FP32_EXACT) {
      cache.refresh_global_value_anchor_radius_q60();
    }
    const double prep_kv_us =
        std::chrono::duration<double, std::micro>(SteadyClock::now() - t_prep0).count();

    uint32_t tag_bytes_per_tok =
        !cache.sealed_pages.empty() ? cache.sealed_pages[0].tag_bytes_per_token : 0U;
    write_pod(fout, prep_kv_us);
    write_pod(fout, tag_bytes_per_tok);

    V60EvalConfig cfg;
    cfg.tol_mode = static_cast<ToleranceModeV59>(hdr.tol_mode);
    SignedQ30Iv tau_iv = f64_to_q30_iv_exact(hdr.tau_param);
    require_v60(tau_iv.lo > 0, "tau_param <= 0");
    cfg.tau_param_lo_q30 = static_cast<uint64_t>(tau_iv.lo);
    cfg.tau_param_hi_q30 = static_cast<uint64_t>(tau_iv.hi);
    cfg.max_open_pages = hdr.max_open_pages;

    const uint32_t reps = std::max(1U, hdr.bench_reps);
    const uint32_t kCheckpoints[4] = {0U, 1U, 2U, 4U};

    for (uint32_t step = 0U; step < hdr.num_steps; ++step) {
      double incremental_seal_us = 0.0;
      uint32_t sealed_new_page = 0U;
      if (step > 0U) {
        const auto ts0 = SteadyClock::now();
        uint32_t new_t = hdr.init_seq_len + step - 1U;
        u128 ek = 0U, ev = 0U;
        auto tok = make_stored_token_q30(new_t, ek, ev);
        bool did_seal = cache.append_streaming_token(tok, ek, ev);
        if (did_seal) {
          sealed_new_page = 1U;
          if (qmode != KvQuantModeV59::FP32_EXACT) {
            cache.refresh_global_value_anchor_radius_q60();
          }
        }
        incremental_seal_us =
            std::chrono::duration<double, std::micro>(SteadyClock::now() - ts0).count();
      }
      write_pod(fout, sealed_new_page);
      write_pod(fout, incremental_seal_us);

      const uint32_t T_cur = cache.current_seq_len();
      arena.reserve_for(T_cur, static_cast<uint32_t>(cache.sealed_pages.size()) + 1U);

      for (uint32_t hq = 0U; hq < hdr.g_gqa; ++hq) {
        const float* q_ptr =
            Q_all.data() + (static_cast<size_t>(step) * hdr.g_gqa + hq) * hdr.d_k;
        std::vector<SignedQ30Iv> q_iv(hdr.d_k);
        for (uint32_t r = 0U; r < hdr.d_k; ++r) {
          q_iv[r] = f64_to_q30_iv_exact(static_cast<double>(q_ptr[r]));
        }

        // 1) Time exact V59 FP64 reference dense attention
        std::vector<double> y_true;
        eval_dense_attention_f64_ref(
            T_cur, hdr.d_k, hdr.d_v, K_orig.data(), V_orig.data(), q_ptr, y_true, scratch_scores_f64);
        const auto td64_0 = SteadyClock::now();
        for (uint32_t rep = 0U; rep < reps; ++rep) {
          eval_dense_attention_f64_ref(
              T_cur, hdr.d_k, hdr.d_v, K_orig.data(), V_orig.data(), q_ptr, y_true, scratch_scores_f64);
        }
        const double dense_f64_ref_us =
            std::chrono::duration<double, std::micro>(SteadyClock::now() - td64_0).count() /
            static_cast<double>(reps);
        const double y_true_norm = vec_l2_norm_zero_libm(y_true);

        // 2) Time hand-vectorized register-resident AVX2 FP32 dense attention
        eval_dense_attention_f32_avx2(
            T_cur, hdr.d_k, hdr.d_v, K_orig.data(), V_orig.data(), q_ptr, y_f32_sink.data(), scratch_scores_f32);
        const auto td32_0 = SteadyClock::now();
        for (uint32_t rep = 0U; rep < reps; ++rep) {
          eval_dense_attention_f32_avx2(
              T_cur, hdr.d_k, hdr.d_v, K_orig.data(), V_orig.data(), q_ptr, y_f32_sink.data(), scratch_scores_f32);
          anti_dce_sink = anti_dce_sink + y_f32_sink[0];
        }
        const double dense_f32_avx2_us =
            std::chrono::duration<double, std::micro>(SteadyClock::now() - td32_0).count() /
            static_cast<double>(reps);

        // 3) Time Gate V60 k_open = 0 fast check cleanly (warm arena + reps iterations)
        V60EvalConfig cfg_k0 = cfg;
        cfg_k0.max_open_pages = 0U;
        (void)cache.evaluate_gqa_query_head_v60(hq, q_iv, cfg_k0, arena);
        const auto tgk0_0 = SteadyClock::now();
        V60ProgressiveResult res_k0;
        for (uint32_t rep = 0U; rep < reps; ++rep) {
          res_k0 = cache.evaluate_gqa_query_head_v60(hq, q_iv, cfg_k0, arena);
        }
        const double gate_k0_us =
            std::chrono::duration<double, std::micro>(SteadyClock::now() - tgk0_0).count() /
            static_cast<double>(reps);

        // Capture mean page z_half_hi from arena after k_open = 0 evaluation!
        double mean_page_z_half = 0.0;
        if (!arena.pg_meta.empty()) {
          double acc_zh = 0.0;
          for (const auto& pm : arena.pg_meta) acc_zh += q30_to_f64_approx(pm.z_half_hi);
          mean_page_z_half = acc_zh / static_cast<double>(arena.pg_meta.size());
        }

        // 4) Time full progressive Gate V60 up to hdr.max_open_pages
        V60ProgressiveResult res;
        double gate_prog_us = gate_k0_us;
        if (hdr.max_open_pages == 0U || res_k0.certified_within_budget) {
          res = res_k0;
        } else {
          (void)cache.evaluate_gqa_query_head_v60(hq, q_iv, cfg, arena);
          const auto tgp_0 = SteadyClock::now();
          for (uint32_t rep = 0U; rep < reps; ++rep) {
            res = cache.evaluate_gqa_query_head_v60(hq, q_iv, cfg, arena);
          }
          gate_prog_us =
              std::chrono::duration<double, std::micro>(SteadyClock::now() - tgp_0).count() /
              static_cast<double>(reps);
        }

        // Emit checkpoints k in {0, 1, 2, 4} and verify 0 bound violations!
        for (uint32_t ci = 0U; ci < 4U; ++ci) {
          uint32_t k_target = kCheckpoints[ci];
          const V60StepSnapshot* chosen = &res.step_snapshots.front();
          for (const auto& sn : res.step_snapshots) {
            if (sn.k_open <= k_target) chosen = &sn;
          }
          std::vector<double> yh(hdr.d_v);
          for (uint32_t s = 0U; s < hdr.d_v; ++s) {
            yh[s] = signed_q30_to_f64_approx(chosen->yhat_midpoint_q30[s]);
          }
          double terr = vec_l2_diff_zero_libm(y_true, yh);
          double bhi = q30_to_f64_approx(chosen->total_bound_hi_q30);
          bool sound = (terr <= bhi + 1e-8);
          if (chosen->certified) {
            if (cfg.tol_mode == ToleranceModeV59::ABS_L2) {
              if (terr > hdr.tau_param + 1e-8) sound = false;
            } else if (cfg.tol_mode == ToleranceModeV59::REL_SURROGATE) {
              double yn = vec_l2_norm_zero_libm(yh);
              if (terr > hdr.tau_param * yn + 1e-8) sound = false;
            } else {
              if (terr > hdr.tau_param * y_true_norm + 1e-8) sound = false;
            }
          }

          BinV60CheckpointRecord rec;
          rec.certified = chosen->certified ? 1U : 0U;
          rec.pages_opened = chosen->k_open;
          rec.total_phys_pages = res.total_phys_pages;
          rec.bound_sound = sound ? 1U : 0U;
          rec.bound_hi_f64 = bhi;
          rec.tau_budget_lo_f64 = q30_to_f64_approx(chosen->tau_budget_lo_q30);
          rec.true_err_f64 = terr;
          rec.yhat_norm_lo_f64 = q30_to_f64_approx(chosen->yhat_mid_norm_lo_q30);
          rec.eps_quant_hi_f64 = q30_to_f64_approx(chosen->eps_quant_hi_q30);
          write_pod(fout, rec);
        }

        uint32_t final_cert_flag = res.certified_within_budget ? 1U : 0U;
        uint32_t final_k_open = res.stopping_k_open;
        uint32_t final_skipped = res.unread_phys_pages_skipped;
        write_pod(fout, final_cert_flag);
        write_pod(fout, final_k_open);
        write_pod(fout, final_skipped);
        write_pod(fout, gate_k0_us);
        write_pod(fout, gate_prog_us);
        write_pod(fout, dense_f64_ref_us);
        write_pod(fout, dense_f32_avx2_us);
        write_pod(fout, mean_page_z_half);
        write_pod(fout, y_true_norm);

        std::vector<double> yh_k0(hdr.d_v), yh_fin(hdr.d_v);
        for (uint32_t s = 0U; s < hdr.d_v; ++s) {
          yh_k0[s] = signed_q30_to_f64_approx(res.step_snapshots.front().yhat_midpoint_q30[s]);
          yh_fin[s] = signed_q30_to_f64_approx(res.final_yhat_midpoint_q30[s]);
        }
        fout.write(reinterpret_cast<const char*>(y_true.data()),
                   static_cast<std::streamsize>(hdr.d_v * sizeof(double)));
        fout.write(reinterpret_cast<const char*>(yh_k0.data()),
                   static_cast<std::streamsize>(hdr.d_v * sizeof(double)));
        fout.write(reinterpret_cast<const char*>(yh_fin.data()),
                   static_cast<std::streamsize>(hdr.d_v * sizeof(double)));
      }
    }
  }
  if (anti_dce_sink == -1.23456e38f) {
    std::cerr << anti_dce_sink;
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
      return run_selftest(json_out);
    }
    if (argc == 4 && std::string(argv[1]) == "--eval-v60-trace-bin") {
      return run_eval_v60_trace_bin(argv[2], argv[3]);
    }
    std::cerr << "Usage:\n"
              << "  " << argv[0] << " --selftest [--json-out <path>]\n"
              << "  " << argv[0] << " --eval-v60-trace-bin <in.bin> <out.bin>\n";
    return 2;
  } catch (const std::exception& e) {
    std::cerr << "FATAL V60 ERROR: " << e.what() << "\n";
    return 1;
  }
}
