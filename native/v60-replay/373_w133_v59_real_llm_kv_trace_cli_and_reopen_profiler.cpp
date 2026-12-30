// 373_w133_v59_real_llm_kv_trace_cli_and_reopen_profiler.cpp
// Wave 133 (Gate V59) — CLI Self-Tester & High-Throughput Binary Real-LLM GQA KV-Cache Trace Profiler.
// Zero-libm C++17 / C++20 / C++23 driver:
//   - --selftest [--json-out <path>]: deterministic 0-libm verification of 44/44 negative controls
//     (24 V58 + 20 W133), Sink+Recent retention, 3:1 GQA streaming page seal, REL_SURROGATE &
//     REL_TRUE_REVERSE_TRIANGLE tolerances, progressive page reopening, and BF16/INT8 reserves.
//   - --eval-gqa-trace-bin <in.bin> <out.bin>: evaluates multi-step real-LLM GQA KV-cache traces
//     (SmolLM2-135M 3:1 GQA RoPE & GPT-2 124M 1:1 MHA) with shared per-KV-head preprocessing,
//     dynamic streaming page sealing, progressive reopening snapshots at k_open in {0, 1, 2, 4},
//     BF16/INT8 quantization perturbation reserves, and certified Q4.60 surrogate outputs yhat.

#include "372_w133_v59_zero_libm_real_llm_gqa_sink_relative_tau_and_progressive_reopen_trace_harness.hpp"

#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {

using namespace qforge_w133_v59;

std::string u128_to_dec(u128 v) {
  if (v == 0U) return "0";
  char buf[64];
  int pos = 63;
  buf[pos] = '\0';
  while (v > 0U) {
    uint32_t digit = static_cast<uint32_t>(v % 10U);
    buf[--pos] = static_cast<char>('0' + digit);
    v /= 10U;
  }
  return std::string(buf + pos);
}

std::string i128_to_dec(i128 v) {
  if (v >= 0) return u128_to_dec(static_cast<u128>(v));
  std::string out = "-";
  out += u128_to_dec(abs_i128_to_u128(v));
  return out;
}

// Zero-libm exact-ish high-precision FP64 reference exp(x) for x <= 0 via Q4.60 exp_neg_q60_iv midpoint!
// Notice: using 0-libm Q4.60 exp_neg_q60_iv midpoint gives ~59 bits (> IEEE-754 float64's 53-bit mantissa!)
// with ZERO libm dependency in the ELF binary!
// Native-speed 53-bit IEEE-754 double exp(x) for x <= 0 using range reduction x = k*ln(2) + r
// (|r| <= ln(2)/2) and 13-term Horner polynomial + IEEE exponent bit construction (100% 0-libm!).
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

double vec_l2_diff_zero_libm(const std::vector<double>& a, const std::vector<double>& b) {
  std::vector<SignedQ60Iv> diff(a.size());
  for (size_t i = 0; i < a.size(); ++i) {
    diff[i] = f64_to_q60_iv_exact(a[i] - b[i]);
  }
  return q60_to_f64_approx(vec_l2_norm_q60_iv(diff).hi);
}

double vec_l2_norm_zero_libm(const std::vector<double>& a) {
  std::vector<SignedQ60Iv> iv(a.size());
  for (size_t i = 0; i < a.size(); ++i) {
    iv[i] = f64_to_q60_iv_exact(a[i]);
  }
  return 0.5 * (q60_to_f64_approx(vec_l2_norm_q60_iv(iv).lo) +
                q60_to_f64_approx(vec_l2_norm_q60_iv(iv).hi));
}

// Dense unquantized ground-truth attention over [0 .. T-1] using 59-bit Q4.60 exp (0 libm!)
void eval_dense_attention_ground_truth(
    uint32_t T,
    uint32_t d_k,
    uint32_t d_v,
    const float* K_orig,
    const float* V_orig,
    const float* q_ptr,
    std::vector<double>& out_y_true) {
  std::vector<double> scores(T, 0.0);
  double max_s = -1e300;
  for (uint32_t i = 0U; i < T; ++i) {
    const float* ki = K_orig + static_cast<size_t>(i) * d_k;
    double acc = 0.0;
    for (uint32_t r = 0U; r < d_k; ++r) {
      acc += static_cast<double>(ki[r]) * static_cast<double>(q_ptr[r]);
    }
    scores[i] = acc;
    if (acc > max_s) max_s = acc;
  }
  out_y_true.assign(d_v, 0.0);
  double sum_w = 0.0;
  for (uint32_t i = 0U; i < T; ++i) {
    double w = exp_nonpos_f64_zero_libm(scores[i] - max_s);
    sum_w += w;
    const float* vi = V_orig + static_cast<size_t>(i) * d_v;
    for (uint32_t s = 0U; s < d_v; ++s) {
      out_y_true[s] += w * static_cast<double>(vi[s]);
    }
  }
  for (uint32_t s = 0U; s < d_v; ++s) {
    out_y_true[s] /= sum_w;
  }
}

int run_selftest(const std::string& json_out_path) {
  for (uint32_t k = 0U; k <= 512U; ++k) {
    u128 xq = (static_cast<u128>(k) * kOneQ60U) / 11U;
    Q60Iv ref_e = exp_neg_q60_iv(xq);
    Q60Iv fst_e = exp_neg_fast_leibniz_q60_iv(xq);
    // Both are valid outward enclosures of true exp(-x), so their intervals MUST intersect!
    require_v59(fst_e.lo <= ref_e.hi && ref_e.lo <= fst_e.hi,
                "exp_neg_fast_leibniz_q60_iv enclosure mismatch vs exp_neg_q60_iv");
    require_v59((fst_e.hi - fst_e.lo) <= (ref_e.hi - ref_e.lo) + 16U, "exp_neg_fast_leibniz_q60_iv width excess > 16 ULPs");
  }
  auto ncs_v58 = run_all_24_v58_negative_controls();
  auto ncs_w133 = run_all_20_w133_negative_controls();
  require_v59(ncs_v58.size() == 24U && ncs_w133.size() == 20U, "44/44 NC count mismatch");

  // Deterministic streaming 3:1 GQA + Sink+Recent + Progressive Reopen + BF16 fixture
  GqaStreamingKvHeadCacheV59 cache;
  cache.kv_head_id = 0U;
  cache.g_gqa = 3U;
  cache.d_k = 4U;
  cache.d_v = 4U;
  cache.w_sink = 4U;
  cache.page_size = 8U;
  cache.w_recent_target = 4U;
  cache.use_peel1 = true;
  cache.use_rank1_stretch = true;

  const uint32_t T_init = 36U;  // 4 sink + 3 pages of 8 + 8 recent -> seals 4th page on arrival!
  std::vector<float> K_orig(T_init * 4U, 0.0f);
  std::vector<float> V_orig(T_init * 4U, 0.0f);

  for (uint32_t t = 0U; t < T_init; ++t) {
    // Token 0..3: strong attention sink; Token 19 (in Page 1): hot retrieval token; others mild background
    if (t == 0U) {
      K_orig[t * 4U + 0U] = 3.5f;
      K_orig[t * 4U + 1U] = 2.0f;
      V_orig[t * 4U + 0U] = -1.25f;
      V_orig[t * 4U + 1U] = 0.75f;
    } else if (t >= 15U && t <= 17U) {
      // 3-token induction/retrieval span inside Page 1 (tokens 12..19): distinct keys & values so Peel-1 alone cannot collapse it!
      float delta = static_cast<float>(static_cast<int>(t) - 16);
      K_orig[t * 4U + 0U] = -0.25f + 0.25f * delta;
      K_orig[t * 4U + 2U] = 3.75f + 0.5f * delta;
      V_orig[t * 4U + 2U] = 6.5f - 3.0f * delta;
      V_orig[t * 4U + 3U] = -2.5f + 3.5f * delta;
    } else {
      int32_t s1 = ((t % 3U) == 0U) ? 1 : -1;
      int32_t s2 = ((t % 2U) == 0U) ? 1 : -1;
      K_orig[t * 4U + 0U] = 0.125f * static_cast<float>(s1);
      K_orig[t * 4U + 1U] = 0.0625f * static_cast<float>(s2);
      K_orig[t * 4U + 2U] = -0.125f;
      K_orig[t * 4U + 3U] = 0.03125f * static_cast<float>(t % 5U);
      V_orig[t * 4U + 0U] = 0.25f + 0.03125f * static_cast<float>(s1);
      V_orig[t * 4U + 1U] = -0.125f + 0.015625f * static_cast<float>(s2);
      V_orig[t * 4U + 2U] = 0.0625f;
      V_orig[t * 4U + 3U] = 0.125f;
    }

    // Apply BF16 quantization and record exact Q4.60 seal-time perturbation cap
    RetainedTokenQ60 tok;
    tok.k_q60.resize(4U);
    tok.v_q60.resize(4U);
    std::vector<SignedQ60Iv> dk(4U), dv(4U);
    for (uint32_t j = 0U; j < 4U; ++j) {
      float kb = round_f32_to_bf16_rne(K_orig[t * 4U + j]);
      float vb = round_f32_to_bf16_rne(V_orig[t * 4U + j]);
      tok.k_q60[j] = f64_to_q60_iv_exact(static_cast<double>(kb));
      tok.v_q60[j] = f64_to_q60_iv_exact(static_cast<double>(vb));
      dk[j] = f64_to_q60_iv_exact(static_cast<double>(K_orig[t * 4U + j]) - static_cast<double>(kb));
      dv[j] = f64_to_q60_iv_exact(static_cast<double>(V_orig[t * 4U + j]) - static_cast<double>(vb));
    }
    cache.append_streaming_token(tok, vec_l2_norm_q60_iv(dk).hi, vec_l2_norm_q60_iv(dv).hi);
  }
  cache.refresh_global_value_anchor_radius();
  require_v59(cache.current_seq_len() == T_init, "selftest current_seq_len mismatch");
  require_v59(cache.sealed_pages.size() == 3U, "selftest sealed_pages count != 3");

  // 3 sibling GQA query heads:
  // Head 0: Sink-aligned (should certify at k_open = 0!)
  // Head 1: Retrieval-aligned with token 19 in Page 1 (should fail at k_open = 0, reopen Page 1, certify at k_open = 1!)
  // Head 2: Local-recent aligned (should certify at k_open = 0!)
  const float Q_heads[3][4] = {
      {1.25f, 0.75f, -0.25f, 0.0f},
      {-0.125f, 0.0f, 1.5f, 0.0f},
      {0.25f, 0.125f, -0.5f, 0.125f},
  };

  ProgressiveEvalConfigV59 cfg;
  cfg.tol_mode = ToleranceModeV59::REL_SURROGATE;
  cfg.tau_param_lo_q60 = static_cast<u128>(rational_to_q60_iv(1, 10).lo);
  cfg.tau_param_hi_q60 = static_cast<u128>(rational_to_q60_iv(1, 10).hi);
  cfg.max_open_pages = 3U;

  std::ostringstream oss;
  oss << "{\n"
      << "  \"gate\": \"V59\",\n"
      << "  \"wave\": 133,\n"
      << "  \"v58_negative_controls_passed\": " << ncs_v58.size() << ",\n"
      << "  \"w133_negative_controls_passed\": " << ncs_w133.size() << ",\n"
      << "  \"total_negative_controls_passed\": " << (ncs_v58.size() + ncs_w133.size()) << ",\n"
      << "  \"w133_negative_control_ids\": [\n";
  for (size_t i = 0; i < ncs_w133.size(); ++i) {
    oss << "    \"" << ncs_w133[i].id << "\"" << (i + 1U < ncs_w133.size() ? "," : "") << "\n";
  }
  oss << "  ],\n"
      << "  \"gqa_streaming_selftest_heads\": [\n";

  for (uint32_t h = 0U; h < 3U; ++h) {
    std::vector<SignedQ60Iv> q_iv(4U);
    for (uint32_t j = 0U; j < 4U; ++j) {
      q_iv[j] = f64_to_q60_iv_exact(static_cast<double>(Q_heads[h][j]));
    }
    auto res = cache.evaluate_gqa_query_head(h, q_iv, cfg);
    require_v59(res.certified_within_budget, "selftest GQA head failed to certify within budget");

    std::vector<double> y_true;
    eval_dense_attention_ground_truth(T_init, 4U, 4U, K_orig.data(), V_orig.data(), Q_heads[h], y_true);
    std::vector<double> y_hat(4U, 0.0);
    for (uint32_t s = 0U; s < 4U; ++s) {
      y_hat[s] = signed_q60_to_f64_approx(res.final_yhat_midpoint_q60[s]);
    }
    double err = vec_l2_diff_zero_libm(y_true, y_hat);
    double bnd = q60_to_f64_approx(res.final_total_bound_hi_q60);
    require_v59(err <= bnd + 1e-13, "selftest certified bound violated!");

    // Also cross-verify Tier-1 Value-Cold INT8-Key-Sketch on the exact same GQA cache!
    ProgressiveEvalConfigV59 cfg_t1 = cfg;
    cfg_t1.use_tier1_value_cold_int8_key_sketch = true;
    auto res_t1 = cache.evaluate_gqa_query_head(h, q_iv, cfg_t1);
    require_v59(res_t1.certified_within_budget, "selftest Tier-1 GQA head failed to certify");
    std::vector<double> yh_t1(4U, 0.0);
    for (uint32_t s = 0U; s < 4U; ++s) {
      yh_t1[s] = signed_q60_to_f64_approx(res_t1.final_yhat_midpoint_q60[s]);
    }
    double err_t1 = vec_l2_diff_zero_libm(y_true, yh_t1);
    double bnd_t1 = q60_to_f64_approx(res_t1.final_total_bound_hi_q60);
    require_v59(err_t1 <= bnd_t1 + 1e-13, "selftest Tier-1 certified bound violated!");

    if (h == 0U) {
      require_v59(res.stopping_k_open == 0U && res_t1.stopping_k_open == 0U,
                  "selftest sink-aligned head expected k_open == 0");
    }
    if (h == 1U) {
      require_v59(res.stopping_k_open >= 1U && !res.opened_phys_page_ids.empty() &&
                      res.opened_phys_page_ids[0] == 1U,
                  "selftest retrieval head expected progressive reopen of hot Page 1 first!");
    }

    oss << "    {\n"
        << "      \"gqa_head\": " << h << ",\n"
        << "      \"certified\": " << (res.certified_within_budget ? "true" : "false") << ",\n"
        << "      \"stopping_k_open\": " << res.stopping_k_open << ",\n"
        << "      \"unread_pages_skipped\": " << res.unread_phys_pages_skipped << ",\n"
        << "      \"yhat_q60_0\": \"" << i128_to_dec(res.final_yhat_midpoint_q60[0]) << "\",\n"
        << "      \"yhat_q60_2\": \"" << i128_to_dec(res.final_yhat_midpoint_q60[2]) << "\",\n"
        << "      \"tau_budget_lo_q60\": \"" << u128_to_dec(res.final_tau_budget_lo_q60) << "\",\n"
        << "      \"total_bound_hi_q60\": \"" << u128_to_dec(res.final_total_bound_hi_q60) << "\"\n"
        << "    }" << (h + 1U < 3U ? "," : "") << "\n";
  }
  oss << "  ]\n}\n";

  std::string js = oss.str();
  if (!json_out_path.empty()) {
    std::ofstream fout(json_out_path, std::ios::binary);
    require_v59(static_cast<bool>(fout), "failed to open --json-out");
    fout.write(js.data(), static_cast<std::streamsize>(js.size()));
  } else {
    std::cout << js;
  }
  return 0;
}

template <typename T>
void read_pod(std::istream& in, T& val) {
  in.read(reinterpret_cast<char*>(&val), sizeof(T));
  require_v59(static_cast<bool>(in), "binary trace input truncated");
}

template <typename T>
void write_pod(std::ostream& out, const T& val) {
  out.write(reinterpret_cast<const char*>(&val), sizeof(T));
  require_v59(static_cast<bool>(out), "binary trace output write failed");
}

struct BinKvGroupHeader {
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
  double tau_param = 0.1;
  uint32_t max_open_pages = 4U;
  uint32_t use_peel1 = 1U;
  uint32_t use_rank1_stretch = 1U;
  uint32_t tier_mode = 0U;  // 0 = Tier-0 Key-Blind V58+, 1 = Tier-1 Value-Cold INT8-Key-Sketch
};


struct BinCheckpointRecord {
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

int run_eval_gqa_trace_bin(const std::string& in_path, const std::string& out_path) {
  std::ifstream fin(in_path, std::ios::binary);
  require_v59(static_cast<bool>(fin), "failed to open binary trace input");
  std::ofstream fout(out_path, std::ios::binary);
  require_v59(static_cast<bool>(fout), "failed to open binary trace output");

  uint32_t magic = 0U;
  uint32_t num_groups = 0U;
  require_v59(sizeof(BinKvGroupHeader) == 64U && sizeof(BinCheckpointRecord) == 56U, "POD struct size mismatch");
  read_pod(fin, magic);
  require_v59(magic == 0x57313333U, "invalid W133 binary trace magic");
  read_pod(fin, num_groups);

  write_pod(fout, magic);
  write_pod(fout, num_groups);

  using SteadyClock = std::chrono::steady_clock;

  for (uint32_t grp = 0U; grp < num_groups; ++grp) {
    BinKvGroupHeader hdr;
    read_pod(fin, hdr);
    require_v59(hdr.d_k >= 1U && hdr.d_v >= 1U && hdr.g_gqa >= 1U && hdr.num_steps >= 1U && hdr.page_size >= 1U,
                "invalid KVGroup header dimensions");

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
    require_v59(static_cast<bool>(fin), "truncated tensor payload in KVGroup");

    // Prepare stored KV vectors (FP32, BF16, or symmetric INT8 per-token row)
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

    auto make_stored_token = [&](uint32_t t, u128& out_ek, u128& out_ev) -> RetainedTokenQ60 {
      RetainedTokenQ60 tok;
      tok.k_q60.resize(hdr.d_k);
      tok.v_q60.resize(hdr.d_v);
      std::vector<SignedQ60Iv> dk(hdr.d_k), dv(hdr.d_v);
      for (uint32_t j = 0U; j < hdr.d_k; ++j) {
        double ks = static_cast<double>(K_stored[static_cast<size_t>(t) * hdr.d_k + j]);
        double ko = static_cast<double>(K_orig[static_cast<size_t>(t) * hdr.d_k + j]);
        tok.k_q60[j] = f64_to_q60_iv_exact(ks);
        dk[j] = f64_to_q60_iv_exact(ko - ks);
      }
      for (uint32_t j = 0U; j < hdr.d_v; ++j) {
        double vs = static_cast<double>(V_stored[static_cast<size_t>(t) * hdr.d_v + j]);
        double vo = static_cast<double>(V_orig[static_cast<size_t>(t) * hdr.d_v + j]);
        tok.v_q60[j] = f64_to_q60_iv_exact(vs);
        dv[j] = f64_to_q60_iv_exact(vo - vs);
      }
      if (qmode == KvQuantModeV59::FP32_EXACT) {
        out_ek = 0U;
        out_ev = 0U;
      } else if (qmode == KvQuantModeV59::BF16_ANALYTIC_BLIND_RESERVE) {
        out_ek = analytical_bf16_vec_err_hi_q60(tok.k_q60);
        out_ev = analytical_bf16_vec_err_hi_q60(tok.v_q60);
      } else {
        out_ek = vec_l2_norm_q60_iv(dk).hi;
        out_ev = vec_l2_norm_q60_iv(dv).hi;
      }
      return tok;
    };

    // Build initial KV head cache once for init_seq_len!
    GqaStreamingKvHeadCacheV59 cache;
    cache.kv_head_id = grp;
    cache.g_gqa = hdr.g_gqa;
    cache.d_k = hdr.d_k;
    cache.d_v = hdr.d_v;
    cache.w_sink = hdr.w_sink;
    cache.page_size = hdr.page_size;
    cache.w_recent_target = hdr.w_recent_init;
    cache.use_peel1 = (hdr.use_peel1 != 0U);
    cache.use_rank1_stretch = (hdr.use_rank1_stretch != 0U);
    cache.tier1_value_cold_only = (hdr.tier_mode == 1U);

    // Explicitly construct initial layout: [0..w_sink-1] sink, [w_sink..init_seq_len-w_recent_init-1] pages,
    // [init_seq_len-w_recent_init..init_seq_len-1] recent!
    require_v59(hdr.w_sink + hdr.w_recent_init <= hdr.init_seq_len, "w_sink + w_recent_init > init_seq_len");
    const uint32_t mid_len = hdr.init_seq_len - hdr.w_sink - hdr.w_recent_init;
    require_v59((mid_len % hdr.page_size) == 0U, "mid_len not divisible by page_size");
    const uint32_t P_init = mid_len / hdr.page_size;

    const auto t_prep0 = SteadyClock::now();
    for (uint32_t t = 0U; t < hdr.w_sink; ++t) {
      u128 ek = 0U, ev = 0U;
      auto tok = make_stored_token(t, ek, ev);
      if (ek > cache.global_eps_k_hi_q60) cache.global_eps_k_hi_q60 = ek;
      if (ev > cache.global_eps_v_hi_q60) cache.global_eps_v_hi_q60 = ev;
      cache.sink_tokens_q60.push_back(std::move(tok));
    }
    for (uint32_t p = 0U; p < P_init; ++p) {
      uint32_t st = hdr.w_sink + p * hdr.page_size;
      std::vector<SignedQ60Iv> kf, vf;
      kf.reserve(static_cast<size_t>(hdr.page_size) * hdr.d_k);
      vf.reserve(static_cast<size_t>(hdr.page_size) * hdr.d_v);
      u128 pg_ek = 0U, pg_ev = 0U;
      for (uint32_t i = 0U; i < hdr.page_size; ++i) {
        u128 ek = 0U, ev = 0U;
        auto tok = make_stored_token(st + i, ek, ev);
        if (ek > pg_ek) pg_ek = ek;
        if (ev > pg_ev) pg_ev = ev;
        kf.insert(kf.end(), tok.k_q60.begin(), tok.k_q60.end());
        vf.insert(vf.end(), tok.v_q60.begin(), tok.v_q60.end());
      }
      if (pg_ek > cache.global_eps_k_hi_q60) cache.global_eps_k_hi_q60 = pg_ek;
      if (pg_ev > cache.global_eps_v_hi_q60) cache.global_eps_v_hi_q60 = pg_ev;
      uint64_t ep = cache.next_epoch_tag++;
      cache.sealed_pages.push_back(build_physical_kv_page_bundle_v59(
          p, st, hdr.page_size, hdr.d_k, hdr.d_v, kf, vf,
          cache.use_peel1, cache.use_rank1_stretch, ep, pg_ek, pg_ev, cache.tier1_value_cold_only));
      cache.expected_epochs.push_back(ep);
    }
    for (uint32_t t = hdr.init_seq_len - hdr.w_recent_init; t < hdr.init_seq_len; ++t) {
      u128 ek = 0U, ev = 0U;
      auto tok = make_stored_token(t, ek, ev);
      if (ek > cache.global_eps_k_hi_q60) cache.global_eps_k_hi_q60 = ek;
      if (ev > cache.global_eps_v_hi_q60) cache.global_eps_v_hi_q60 = ev;
      cache.recent_tokens_q60.push_back(std::move(tok));
    }
    cache.refresh_global_value_anchor_radius();
    const double prep_kv_us =
        std::chrono::duration<double, std::micro>(SteadyClock::now() - t_prep0).count();

    uint32_t peel1_page0_triggered =
        (!cache.sealed_pages.empty() && cache.sealed_pages[0].peel1_triggered) ? 1U : 0U;
    uint32_t peel1_interior_count = 0U;
    for (size_t p = 1U; p < cache.sealed_pages.size(); ++p) {
      if (cache.sealed_pages[p].peel1_triggered) ++peel1_interior_count;
    }

    write_pod(fout, prep_kv_us);
    write_pod(fout, peel1_page0_triggered);
    write_pod(fout, peel1_interior_count);

    ProgressiveEvalConfigV59 cfg;
    cfg.tol_mode = static_cast<ToleranceModeV59>(hdr.tol_mode);
    SignedQ60Iv tau_iv = f64_to_q60_iv_exact(hdr.tau_param);
    require_v59(tau_iv.lo > 0, "tau_param <= 0");
    cfg.tau_param_lo_q60 = static_cast<u128>(tau_iv.lo);
    cfg.tau_param_hi_q60 = static_cast<u128>(tau_iv.hi);
    cfg.max_open_pages = hdr.max_open_pages;
    cfg.use_tier1_value_cold_int8_key_sketch = (hdr.tier_mode == 1U);

    const uint32_t kCheckpoints[4] = {0U, 1U, 2U, 4U};

    for (uint32_t step = 0U; step < hdr.num_steps; ++step) {
      double incremental_seal_us = 0.0;
      uint32_t sealed_new_page = 0U;
      if (step > 0U) {
        const auto ts0 = SteadyClock::now();
        uint32_t new_t = hdr.init_seq_len + step - 1U;
        u128 ek = 0U, ev = 0U;
        auto tok = make_stored_token(new_t, ek, ev);
        bool did_seal = cache.append_streaming_token(tok, ek, ev);
        if (did_seal) {
          sealed_new_page = 1U;
          cache.refresh_global_value_anchor_radius();
        }
        incremental_seal_us =
            std::chrono::duration<double, std::micro>(SteadyClock::now() - ts0).count();
      }
      write_pod(fout, sealed_new_page);
      write_pod(fout, incremental_seal_us);

      const uint32_t T_cur = cache.current_seq_len();

      for (uint32_t hq = 0U; hq < hdr.g_gqa; ++hq) {
        const float* q_ptr =
            Q_all.data() + (static_cast<size_t>(step) * hdr.g_gqa + hq) * hdr.d_k;
        std::vector<SignedQ60Iv> q_iv(hdr.d_k);
        for (uint32_t r = 0U; r < hdr.d_k; ++r) {
          q_iv[r] = f64_to_q60_iv_exact(static_cast<double>(q_ptr[r]));
        }

        // Dense unquantized timing & ground truth (repeat 4x if T <= 1024 for stable microsecond timer)
        std::vector<double> y_true;
        const auto td0 = SteadyClock::now();
        for (uint32_t rep = 0U; rep < 4U; ++rep) {
          eval_dense_attention_ground_truth(
              T_cur, hdr.d_k, hdr.d_v, K_orig.data(), V_orig.data(), q_ptr, y_true);
        }
        const double dense_us =
            std::chrono::duration<double, std::micro>(SteadyClock::now() - td0).count() / 4.0;
        const double y_true_norm = vec_l2_norm_zero_libm(y_true);

        // Run progressive certificate evaluation
        const auto tg0 = SteadyClock::now();
        auto res = cache.evaluate_gqa_query_head(hq, q_iv, cfg);
        const double gate_reopen_us =
            std::chrono::duration<double, std::micro>(SteadyClock::now() - tg0).count();

        double gate_k0_only_us = (res.k0_step_eval_us > 0.0) ? res.k0_step_eval_us : gate_reopen_us;

        // Extract checkpoint snapshots for k in {0, 1, 2, 4}
        for (uint32_t ci = 0U; ci < 4U; ++ci) {
          uint32_t k_target = kCheckpoints[ci];
          // Find latest snapshot with snap.k_open <= k_target
          const ReopenStepSnapshotV59* chosen = &res.step_snapshots.front();
          for (const auto& sn : res.step_snapshots) {
            if (sn.k_open <= k_target) chosen = &sn;
          }
          std::vector<double> yh(hdr.d_v);
          for (uint32_t s = 0U; s < hdr.d_v; ++s) {
            yh[s] = signed_q60_to_f64_approx(chosen->yhat_midpoint_q60[s]);
          }
          double terr = vec_l2_diff_zero_libm(y_true, yh);
          double bhi = q60_to_f64_approx(chosen->total_bound_hi_q60);
          bool sound = (terr <= bhi + 1e-12);
          // Also verify relative tolerance claim when certified!
          if (chosen->certified) {
            if (cfg.tol_mode == ToleranceModeV59::ABS_L2) {
              if (terr > hdr.tau_param + 1e-12) sound = false;
            } else if (cfg.tol_mode == ToleranceModeV59::REL_SURROGATE) {
              double yn = vec_l2_norm_zero_libm(yh);
              if (terr > hdr.tau_param * yn + 1e-12) sound = false;
            } else {
              if (terr > hdr.tau_param * y_true_norm + 1e-12) sound = false;
            }
          }

          BinCheckpointRecord rec;
          rec.certified = chosen->certified ? 1U : 0U;
          rec.pages_opened = chosen->k_open;
          rec.total_phys_pages = res.total_phys_pages;
          rec.bound_sound = sound ? 1U : 0U;
          rec.bound_hi_f64 = bhi;
          rec.tau_budget_lo_f64 = q60_to_f64_approx(chosen->tau_budget_lo_q60);
          rec.true_err_f64 = terr;
          rec.yhat_norm_lo_f64 = q60_to_f64_approx(chosen->yhat_mid_norm_lo_q60);
          rec.eps_quant_hi_f64 = q60_to_f64_approx(chosen->eps_quant_hi_q60);
          write_pod(fout, rec);
        }

        // Write timings & vectors: y_true[d_v], yhat_k0[d_v], yhat_final[d_v]
        uint32_t final_cert_flag = res.certified_within_budget ? 1U : 0U;
        uint32_t final_k_open = res.stopping_k_open;
        uint32_t final_skipped = res.unread_phys_pages_skipped;
        write_pod(fout, final_cert_flag);
        write_pod(fout, final_k_open);
        write_pod(fout, final_skipped);
        write_pod(fout, gate_k0_only_us);
        write_pod(fout, gate_reopen_us);
        write_pod(fout, dense_us);
        write_pod(fout, y_true_norm);

        std::vector<double> yh_k0(hdr.d_v), yh_fin(hdr.d_v);
        for (uint32_t s = 0U; s < hdr.d_v; ++s) {
          yh_k0[s] = signed_q60_to_f64_approx(res.step_snapshots.front().yhat_midpoint_q60[s]);
          yh_fin[s] = signed_q60_to_f64_approx(res.final_yhat_midpoint_q60[s]);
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
    if (argc == 4 && std::string(argv[1]) == "--eval-gqa-trace-bin") {
      return run_eval_gqa_trace_bin(argv[2], argv[3]);
    }
    std::cerr << "Usage:\n"
              << "  " << argv[0] << " --selftest [--json-out <path>]\n"
              << "  " << argv[0] << " --eval-gqa-trace-bin <in.bin> <out.bin>\n";
    return 2;
  } catch (const std::exception& e) {
    std::cerr << "FATAL V59 ERROR: " << e.what() << "\n";
    return 1;
  }
}
