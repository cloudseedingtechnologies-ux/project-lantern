// 372_w133_v59_zero_libm_real_llm_gqa_sink_relative_tau_and_progressive_reopen_trace_harness.hpp
// Wave 133 (Gate V59) — Project Firefly Attention, Fourth Generation:
//   Real-LLM KV-Cache Trace Harness on Pretrained Open-Weight Transformers
//   (SmolLM2-135M LlamaForCausalLM 3:1 GQA + RoPE BF16, and GPT-2 124M 1:1 MHA + Learned-Pos FP32):
//   1. Split Sink + Recent Causal Retention (R_sink_plus_recent vs naive R_recent_only)
//      with exact fail-closed disjoint token conservation (w_sink + sum_p n_p + w_recent == T).
//   2. Grouped-Query Attention (GQA) Shared-Summary Multi-Step Streaming Amortization
//      (preprocess once per KV head, reuse across all G_gqa query heads and consecutive decode steps,
//      with dynamic page sealing and monotonic cache_epoch_tag advance).
//   3. Certified Scale-Invariant Relative Tolerances in 0-Libm Q4.60:
//      - ABS_L2:                     ||y_true - yhat_mid||_2 <= tau_abs
//      - REL_SURROGATE:              ||y_true - yhat_mid||_2 <= tau_rel * ||yhat_mid||_2
//                                    via 128-step downward 256-bit integer sqrt (isqrt_u256_down)
//      - REL_TRUE_REVERSE_TRIANGLE:  ||y_true - yhat_mid||_2 <= tau_rel * ||y_true||_2
//                                    via reverse triangle inequality tau_rel / (1 + tau_rel) * ||yhat_mid||_2_lo.
//   4. Certificate-Guided Progressive Page Reopening (k_open = 0, 1, 2, 4, ... <= max_open_pages):
//      ranks unopened physical middle KV pages (including Peel-1 singleton+residual bundles) in pure
//      0-libm Q4.60 by marginal V58+ stopping excess, promotes hot retrieval/induction pages to exact
//      retained tokens, recomputes (shift_q, L_lo, yhat_mid, d_D), and halts as soon as certified.
//   5. Stored BF16 & Symmetric INT8 KV Quantization Perturbation Reserves in 0-Libm Q4.60:
//      exact outward tanh(eta) = (1 - exp(-2 eta)) / (1 + exp(-2 eta)) bounding softmax logit drift
//      against unquantized FP32 ground truth (both seal-time exact per-page residuals and analytical caps).
//   6. 20 Named Wave 133 Fail-Closed Negative Controls (NC_W133_01..NC_W133_20) + 24 V58 NCs = 44/44.
//
// Additive alongside 362_..371_ (V57 & V58 preserved untouched).
// Zero-libm, zero-OpenMP, zero-CUDA C++17 / C++20 / C++23 header-only implementation:
//   - Zero standard math headers, zero rounding-mode mutation, zero bare runtime assertions, zero libm ELF symbols.
// Standing guardrails: QPU = false, clay_proof = 0, R64_shm_qv3 = IMMUTABLE, H5 = STRICTLY_SEALED,
// H2 / Cert C / V51-V59 = LOG_ONLY_ZERO_AUTHORITY, Q16 = EXPERIMENTAL_ONLY, 0 bare asserts, 0 libm.

#ifndef QFORGE_W133_V59_ZERO_LIBM_REAL_LLM_KV_TRACE_HARNESS_HPP_
#define QFORGE_W133_V59_ZERO_LIBM_REAL_LLM_KV_TRACE_HARNESS_HPP_

#include "367_w132_v58_zero_libm_exact_centered_dynamically_rescaled_cross_gram_and_rank1_residual_attention_certificate.hpp"

namespace qforge_w133_v59 {

using qforge_w132_v58::abs_i128_to_u128;
using qforge_w132_v58::bit_width_u128;
using qforge_w132_v58::checked_add_i128;
using qforge_w132_v58::checked_add_u128;
using qforge_w132_v58::checked_mul_i128;
using qforge_w132_v58::checked_sub_i128;
using qforge_w132_v58::div_q60_down;
using qforge_w132_v58::div_q60_up;
using qforge_w132_v58::dot_q60_iv;
using qforge_w132_v58::exp_neg_q60_iv;
using qforge_w132_v58::exp_nonpos_q60_iv;
using qforge_w132_v58::exp_second_order_divided_diff_hi_q60;
using qforge_w132_v58::f64_to_bits;
using qforge_w132_v58::f64_to_q60_iv_exact;
using qforge_w132_v58::floor_shr_i128;
using qforge_w132_v58::HeadCertificateV58;
using qforge_w132_v58::HeadEvalConfigV58;
using qforge_w132_v58::i128;
using qforge_w132_v58::is_finite_f64;
using qforge_w132_v58::isqrt_u256_down;
using qforge_w132_v58::isqrt_u256_up;
using qforge_w132_v58::kMaxHeadDim;
using qforge_w132_v58::kMaxPageTokens;
using qforge_w132_v58::kOneQ60;
using qforge_w132_v58::kOneQ60I;
using qforge_w132_v58::kOneQ60U;
using qforge_w132_v58::mul_q60_down;
using qforge_w132_v58::mul_q60_up;
using qforge_w132_v58::mul_signed_q60_iv;
using qforge_w132_v58::mul_u128_to_u256;
using qforge_w132_v58::NegativeControlVerdictV58;
using qforge_w132_v58::power_to_level_idx;
using qforge_w132_v58::PreprocessedPageV58;
using qforge_w132_v58::preprocess_page_v58;
using qforge_w132_v58::preprocess_page_with_peel1_v58;
using qforge_w132_v58::q60_to_f64_approx;
using qforge_w132_v58::Q60Iv;
using qforge_w132_v58::rational_to_q60_iv;
using qforge_w132_v58::RetainedTokenQ60;
using qforge_w132_v58::run_all_24_v58_negative_controls;
using qforge_w132_v58::signed_q60_to_f64_approx;
using qforge_w132_v58::SignedQ60Iv;
using qforge_w132_v58::sqrt_q60_down;
using qforge_w132_v58::sqrt_q60_up;
using qforge_w132_v58::u128;
using qforge_w132_v58::UInt256;
using qforge_w132_v58::V58CertError;
using qforge_w132_v58::vec_l2_norm_q60_iv;
using qforge_w132_v58::vec_l2_sq_q60_iv;

struct V59CertError : public std::runtime_error {
  explicit V59CertError(const std::string& msg) : std::runtime_error(msg) {}
};

inline void require_v59(bool cond, const char* msg) {
  if (!cond) {
    throw V59CertError(msg);
  }
}

inline void require_v59_str(bool cond, const std::string& msg) {
  if (!cond) {
    throw V59CertError(msg);
  }
}

// ============================================================================
// 1. Zero-Libm Outward tanh(eta) & KV Quantization Perturbation Reserves
// ============================================================================
// For eta >= 0, tanh(eta) = (1 - exp(-2 * eta)) / (1 + exp(-2 * eta)).
// Since f(u) = (1 - u) / (1 + u) is strictly decreasing for u in [0, 1],
// plugging in u_lo <= exp(-2 * eta_hi) yields a certified 0-libm outward upper bound!
inline u128 tanh_nonneg_hi_q60(u128 eta_hi_q60) {
  if (eta_hi_q60 == 0U) return 0U;
  // Clamp overflow before 2 * eta_hi_q60: if eta >= 32 * ln(2), exp(-2 eta) <= 2^-64, so tanh <= 1.
  if ((eta_hi_q60 >> 66) != 0U) return kOneQ60U;
  u128 two_eta_hi = checked_add_u128(eta_hi_q60, eta_hi_q60);
  u128 e_lo = exp_neg_q60_iv(two_eta_hi).lo;
  if (e_lo == 0U) return kOneQ60U;
  if (e_lo >= kOneQ60U) return 0U;
  u128 num = kOneQ60U - e_lo;
  u128 den = checked_add_u128(kOneQ60U, e_lo);
  return std::min(kOneQ60U, div_q60_up(num, den));
}

struct KvQuantPerturbationBoundQ60 {
  u128 eps_k_hi_q60 = 0U;
  u128 eps_v_hi_q60 = 0U;
  u128 logit_sup_err_hi_q60 = 0U;        // eta >= max_i |<k_i - k_tilde_i, x>|
  u128 softmax_l1_shift_hi_q60 = 0U;     // ||p - p_tilde||_1 <= tanh(eta)
  u128 sharp_centered_reserve_hi_q60 = 0U; // eps_v + R_v_tilde * tanh(eta)
  u128 constellation_note_reserve_hi_q60 = 0U; // eps_v + 2 * (V_tilde_max + eps_v) * tanh(eta)
};

// Certified upper bound on ||y_fp32_dense - y_quant_dense||_2 when stored KV vectors
// satisfy ||k_i - k_tilde_i||_2 <= eps_k_hi and ||v_i - v_tilde_i||_2 <= eps_v_hi for all tokens i.
// Proof:
//   y - y_tilde = sum_i p_i (v_i - v_tilde_i) + sum_i (p_i - p_tilde_i) (v_tilde_i - v_anchor)
//   (using sum_i (p_i - p_tilde_i) = 0 for ANY anchor vector v_anchor in R^{d_v}).
//   1) ||sum_i p_i (v_i - v_tilde_i)||_2 <= sum_i p_i ||v_i - v_tilde_i||_2 <= eps_v_hi.
//   2) With eta = max_i |z_i - z_tilde_i| <= eps_k_hi * ||x||_2, max_{p_tilde, |delta|<=eta} ||p - p_tilde||_1
//      = 2 * max_{q in [0,1]} [ q e^eta / (q e^eta + (1-q) e^-eta) - q ] = tanh(eta).
//   3) Hence ||sum_i (p_i - p_tilde_i)(v_tilde_i - v_anchor)||_2 <= R_v_tilde * tanh(eta),
//      where R_v_tilde >= max_i ||v_tilde_i - v_anchor||_2 (e.g. v_anchor = 0 -> max_i ||v_tilde_i||_2,
//      or v_anchor = global value midpoint -> tighter DC-invariant radius!).
inline KvQuantPerturbationBoundQ60 certify_kv_quant_reserve_q60(
    u128 eps_k_hi_q60,
    u128 eps_v_hi_q60,
    u128 max_v_tilde_anchor_radius_hi_q60,
    u128 max_v_tilde_orig_norm_hi_q60,
    u128 x_norm_hi_q60) {
  KvQuantPerturbationBoundQ60 out;
  out.eps_k_hi_q60 = eps_k_hi_q60;
  out.eps_v_hi_q60 = eps_v_hi_q60;
  if (eps_k_hi_q60 == 0U && eps_v_hi_q60 == 0U) {
    return out;
  }
  // Let eta = ||z - z_tilde||_inf <= eps_k_hi * ||x||_2 (so osc(z - z_tilde) = delta_logit <= 2 * eta).
  // Maximizing TV(p, p_tilde) = (q e^eta)/(q e^eta + (1-q) e^-eta) - q over all priors q in [0, 1]
  // achieves its unique maximum at skewed prior q* = 1 / (e^eta + 1), where TV_max = tanh(eta / 2)
  // and ||p - p_tilde||_1 = 2 * TV_max = 2 * tanh(eta / 2) > tanh(eta)!
  // Note: tanh(eta / 2) = (1 - exp(-eta)) / (1 + exp(-eta)), evaluated in 0-libm Q4.60 via exp_neg_q60_iv(eta_hi)!
  u128 eta_hi = mul_q60_up(eps_k_hi_q60, x_norm_hi_q60);
  u128 th_half_hi = kOneQ60U;
  if ((eta_hi >> 66) == 0U) {
    u128 e_lo = exp_neg_q60_iv(eta_hi).lo;
    if (e_lo >= kOneQ60U) {
      th_half_hi = 0U;
    } else if (e_lo > 0U) {
      th_half_hi = std::min(kOneQ60U, div_q60_up(kOneQ60U - e_lo, checked_add_u128(kOneQ60U, e_lo)));
    }
  }
  u128 two_th_half_hi = checked_add_u128(th_half_hi, th_half_hi);
  u128 r_eff = std::min(max_v_tilde_anchor_radius_hi_q60, max_v_tilde_orig_norm_hi_q60);
  out.logit_sup_err_hi_q60 = eta_hi;
  out.softmax_l1_shift_hi_q60 = two_th_half_hi;
  out.sharp_centered_reserve_hi_q60 =
      checked_add_u128(eps_v_hi_q60, mul_q60_up(r_eff, two_th_half_hi));
  // Uncentered conservative formula using max ||v_orig||_2 <= max ||v_tilde||_2 + eps_v:
  u128 v_orig_hi = checked_add_u128(max_v_tilde_orig_norm_hi_q60, eps_v_hi_q60);
  out.constellation_note_reserve_hi_q60 =
      checked_add_u128(eps_v_hi_q60, mul_q60_up(v_orig_hi, two_th_half_hi));
  return out;
}

// Pure integer IEEE-754 float32 <-> BF16 round-to-nearest-even & Symmetric INT8 quantizers (0 libm!)
inline float round_f32_to_bf16_rne(float x) {
  uint32_t u = 0U;
  std::memcpy(&u, &x, sizeof(u));
  require_v59((u & 0x7F800000U) != 0x7F800000U, "round_f32_to_bf16_rne: non-finite float32 rejected");
  uint32_t lsb = (u >> 16) & 1U;
  uint32_t rounding_bias = 0x7FFFU + lsb;
  uint32_t rounded = u + rounding_bias;
  // Guard overflow into Inf on huge finite values (real LLM activations are O(1..100), well below 3.4e38)
  require_v59((rounded & 0x7F800000U) != 0x7F800000U, "round_f32_to_bf16_rne: BF16 overflow to Inf");
  uint32_t bf16_u32 = rounded & 0xFFFF0000U;
  float y = 0.0f;
  std::memcpy(&y, &bf16_u32, sizeof(y));
  return y;
}

// Deterministic symmetric per-row or per-block INT8 quantizer in pure integer/IEEE bit ops (0 libm!)
// scale = max_abs / 127.0; q_j = clamp(round_half_away_zero(x_j / scale), -127, 127); x_tilde_j = q_j * scale.
inline void quantize_block_sym_int8(
    const float* src,
    size_t len,
    std::vector<float>& dst_dequant,
    double& out_scale) {
  dst_dequant.resize(len, 0.0f);
  double max_abs = 0.0;
  for (size_t i = 0; i < len; ++i) {
    double v = static_cast<double>(src[i]);
    require_v59(is_finite_f64(v), "quantize_block_sym_int8: non-finite float rejected");
    double av = (v < 0.0) ? -v : v;
    if (av > max_abs) max_abs = av;
  }
  if (max_abs == 0.0) {
    out_scale = 0.0;
    return;
  }
  double scale = max_abs / 127.0;
  out_scale = scale;
  for (size_t i = 0; i < len; ++i) {
    double scaled = static_cast<double>(src[i]) / scale;
    int64_t q = (scaled >= 0.0) ? static_cast<int64_t>(scaled + 0.5)
                                : -static_cast<int64_t>(-scaled + 0.5);
    if (q > 127) q = 127;
    if (q < -127) q = -127;
    dst_dequant[i] = static_cast<float>(static_cast<double>(q) * scale);
  }
}

// Certified analytical worst-case BF16 L2 error upper bound from quantized BF16 vector x_tilde alone:
// In IEEE-754 BF16 (1 sign, 8 exp, 7 mantissa bits), if round_rne(x) = x_tilde != 0 with exponent e2,
// |x - x_tilde| <= 2^(e2 - 8) <= |x_tilde| * 2^-7 (and for normal min, + subnormal floor 2^-134).
// Thus ||x - x_tilde||_2 <= 2^-7 * ||x_tilde||_2 + sqrt(d) * 2^-60 (negligible subnormal guard in Q4.60).
inline u128 analytical_bf16_vec_err_hi_q60(const std::vector<SignedQ60Iv>& x_tilde_q60) {
  u128 n_hi = vec_l2_norm_q60_iv(x_tilde_q60).hi;
  // ceil(n_hi / 128) + d_guard (16 ULPs of Q4.60 easily dominates 2^-126 subnormal floor)
  u128 main_err = (n_hi + 127U) >> 7;
  return checked_add_u128(main_err, 16U);
}

// ============================================================================
// 2. Tolerance Modes, Split Sink + Recent Layout & Physical Page Bundles
// ============================================================================
enum class ToleranceModeV59 : uint32_t {
  ABS_L2 = 0U,                     // ||y_true - yhat_mid||_2 <= tau_param
  REL_SURROGATE = 1U,              // ||y_true - yhat_mid||_2 <= tau_param * ||yhat_mid||_2
  REL_TRUE_REVERSE_TRIANGLE = 2U   // ||y_true - yhat_mid||_2 <= tau_param * ||y_true||_2
};

enum class KvQuantModeV59 : uint32_t {
  FP32_EXACT = 0U,
  BF16_SEAL_EXACT_RESERVE = 1U,
  INT8_SEAL_EXACT_RESERVE = 2U,
  BF16_ANALYTIC_BLIND_RESERVE = 3U
};

struct CausalRetentionLayoutV59 {
  uint32_t total_seq_len = 0U;   // T = query_pos + 1
  uint32_t query_pos = 0U;       // Causal limit: every token idx must satisfy idx <= query_pos
  uint32_t w_sink = 0U;          // Prefix tokens [0 .. w_sink - 1] kept exact
  uint32_t page_size = 32U;      // Fixed physical page size n_page
  uint32_t num_phys_pages = 0U;  // Middle pages covering [w_sink .. w_sink + num_phys_pages * page_size - 1]
  uint32_t w_recent = 0U;        // Suffix tokens [total_seq_len - w_recent .. total_seq_len - 1] kept exact
};

inline void validate_causal_retention_layout_v59(const CausalRetentionLayoutV59& L) {
  require_v59(L.total_seq_len >= 1U, "validate_causal_retention_layout_v59: total_seq_len == 0");
  require_v59(L.total_seq_len - 1U <= L.query_pos,
              "validate_causal_retention_layout_v59: causal future token leakage (seq_len - 1 > query_pos)");
  require_v59(L.page_size >= 1U && L.page_size <= kMaxPageTokens,
              "validate_causal_retention_layout_v59: invalid page_size");
  uint64_t mid_tokens = static_cast<uint64_t>(L.num_phys_pages) * static_cast<uint64_t>(L.page_size);
  uint64_t sum_tokens = static_cast<uint64_t>(L.w_sink) + mid_tokens + static_cast<uint64_t>(L.w_recent);
  require_v59(sum_tokens == static_cast<uint64_t>(L.total_seq_len),
              "validate_causal_retention_layout_v59: token accounting mismatch (gap or overlap)");
}

// Physical middle KV page bundle: stores 1 summary (normal) or 2 sub-summaries (Peel-1 outlier + residual),
// plus exact Q4.60 token vectors in the cold KV tier (read ONLY when progressively reopened or dense fallback!).
struct PhysicalKvPageBundleV59 {
  uint32_t phys_page_id = 0U;
  uint32_t start_token_idx = 0U;
  uint32_t n_tokens = 0U;
  uint32_t d_k = 0U;
  uint32_t d_v = 0U;
  uint64_t cache_epoch_tag = 1ULL;
  bool peel1_triggered = false;

  // Compact always-resident summaries (shared across all G_gqa query heads!)
  std::vector<PreprocessedPageV58> sub_pages;

  // Cold KV tier payload (only touched if this physical page is reopened!)
  std::vector<RetainedTokenQ60> cold_tokens_q60;

  // Per-page quantization perturbation caps recorded at page-seal time (2 scalars!)
  u128 max_tok_eps_k_hi_q60 = 0U;
  u128 max_tok_eps_v_hi_q60 = 0U;
  u128 max_tok_v_tilde_norm_hi_q60 = 0U;

  // Wave 133 Tier-1 Value-Cold INT8-Key-Sketch Summary (keeps 100% of Value vectors V cold & unread!):
  // k_sketch_pt[i, r] = k_anchor_pt_q60[r] + int8_centered_keys[i * d_k + r] * int8_step_q60
  bool has_tier1_int8_key_sketch = false;
  std::vector<i128> k_anchor_pt_q60;          // length d_k (exact Q4.60 point anchor)
  u128 int8_step_q60 = 0U;                    // exact Q4.60 step size
  std::vector<int8_t> int8_centered_keys;     // length n_tokens * d_k (1 byte/coord!)
  u128 sketch_eps_k_hi_q60 = 0U;              // certified max_{i in D} ||k_true_i - k_sketch_pt_i||_2
  std::vector<SignedQ60Iv> whole_v_mean_q60;  // whole-page value mean enclosure
  u128 whole_v_scatter_S_hi_q60 = 0U;         // whole-page sum_{i in D} ||v_i - vbar_D||_2^2
  u128 whole_R_val_radius_hi_q60 = 0U;        // whole-page max_{i in D} ||v_i - vbar_D||_2
};

inline PhysicalKvPageBundleV59 build_physical_kv_page_bundle_v59(
    uint32_t phys_page_id,
    uint32_t start_token_idx,
    uint32_t n_tokens,
    uint32_t d_k,
    uint32_t d_v,
    const std::vector<SignedQ60Iv>& stored_keys_flat_q60,
    const std::vector<SignedQ60Iv>& stored_vals_flat_q60,
    bool use_peel1,
    bool compute_rank1_stretch,
    uint64_t cache_epoch_tag,
    u128 seal_eps_k_hi_q60 = 0U,
    u128 seal_eps_v_hi_q60 = 0U,
    bool tier1_value_cold_only = false) {
  require_v59(n_tokens >= 1U && n_tokens <= kMaxPageTokens, "invalid physical page n_tokens");
  require_v59(stored_keys_flat_q60.size() == static_cast<size_t>(n_tokens) * d_k, "keys_flat size mismatch");
  require_v59(stored_vals_flat_q60.size() == static_cast<size_t>(n_tokens) * d_v, "vals_flat size mismatch");
  require_v59(cache_epoch_tag >= 1ULL, "cache_epoch_tag must be >= 1");

  PhysicalKvPageBundleV59 B;
  B.phys_page_id = phys_page_id;
  B.start_token_idx = start_token_idx;
  B.n_tokens = n_tokens;
  B.d_k = d_k;
  B.d_v = d_v;
  B.cache_epoch_tag = cache_epoch_tag;

  // Build whole-page centered value stats + Tier-1 INT8 key sketch (O(n*(d_k + d_v)), ~15 us/page!)
  auto CK_whole = qforge_w132_v58::build_exact_n_centered_page_matrix(n_tokens, d_k, stored_keys_flat_q60);
  auto CV_whole = qforge_w132_v58::build_exact_n_centered_page_matrix(n_tokens, d_v, stored_vals_flat_q60);
  B.has_tier1_int8_key_sketch = true;
  B.whole_v_mean_q60 = CV_whole.mean_vec_q60;
  B.whole_v_scatter_S_hi_q60 = CV_whole.total_scatter_hi_q60;
  B.whole_R_val_radius_hi_q60 = CV_whole.max_row_radius_hi_q60;

  B.k_anchor_pt_q60.resize(d_k, 0);
  for (uint32_t r = 0U; r < d_k; ++r) {
    B.k_anchor_pt_q60[r] =
        floor_shr_i128(checked_add_i128(CK_whole.mean_vec_q60[r].lo, CK_whole.mean_vec_q60[r].hi), 1U);
  }
  u128 max_kc_abs = 0U;
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    for (uint32_t r = 0U; r < d_k; ++r) {
      const auto& kv = stored_keys_flat_q60[static_cast<size_t>(i) * d_k + r];
      i128 k_mid = floor_shr_i128(checked_add_i128(kv.lo, kv.hi), 1U);
      u128 diff_abs = abs_i128_to_u128(checked_sub_i128(k_mid, B.k_anchor_pt_q60[r]));
      if (diff_abs > max_kc_abs) max_kc_abs = diff_abs;
    }
  }
  B.int8_step_q60 = (max_kc_abs == 0U) ? 0U : ((max_kc_abs + 126U) / 127U);
  B.int8_centered_keys.assign(static_cast<size_t>(n_tokens) * d_k, 0);
  u128 max_sketch_err = 0U;
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    std::vector<SignedQ60Iv> err_vec(d_k);
    for (uint32_t r = 0U; r < d_k; ++r) {
      const auto& kv = stored_keys_flat_q60[static_cast<size_t>(i) * d_k + r];
      int8_t q8 = 0;
      if (B.int8_step_q60 > 0U) {
        i128 k_mid = floor_shr_i128(checked_add_i128(kv.lo, kv.hi), 1U);
        i128 d_mid = checked_sub_i128(k_mid, B.k_anchor_pt_q60[r]);
        bool neg = (d_mid < 0);
        u128 mag = abs_i128_to_u128(d_mid);
        u128 q_u = (mag + (B.int8_step_q60 >> 1)) / B.int8_step_q60;
        if (q_u > 127U) q_u = 127U;
        q8 = neg ? static_cast<int8_t>(-static_cast<int32_t>(q_u))
                 : static_cast<int8_t>(static_cast<int32_t>(q_u));
      }
      B.int8_centered_keys[static_cast<size_t>(i) * d_k + r] = q8;
      i128 recon_pt = checked_add_i128(
          B.k_anchor_pt_q60[r],
          checked_mul_i128(static_cast<i128>(q8), static_cast<i128>(B.int8_step_q60)));
      err_vec[r] = {checked_sub_i128(kv.lo, recon_pt), checked_sub_i128(kv.hi, recon_pt)};
    }
    u128 te = vec_l2_norm_q60_iv(err_vec).hi;
    if (te > max_sketch_err) max_sketch_err = te;
  }
  B.sketch_eps_k_hi_q60 = checked_add_u128(max_sketch_err, seal_eps_k_hi_q60);

  u128 max_vn = 0U;
  if (!tier1_value_cold_only) {
    if (use_peel1) {
      B.sub_pages = preprocess_page_with_peel1_v58(
          phys_page_id, n_tokens, d_k, d_v, stored_keys_flat_q60, stored_vals_flat_q60,
          4U, compute_rank1_stretch, 7ULL, 4ULL, cache_epoch_tag);
    } else {
      B.sub_pages = {preprocess_page_v58(
          phys_page_id, n_tokens, d_k, d_v, stored_keys_flat_q60, stored_vals_flat_q60,
          4U, compute_rank1_stretch, cache_epoch_tag)};
    }
    B.peel1_triggered = (B.sub_pages.size() > 1U);
    uint32_t sub_tok_sum = 0U;
    for (const auto& sp : B.sub_pages) {
      sub_tok_sum += sp.n_tokens;
      if (sp.v_max_orig_norm_hi_q60 > max_vn) max_vn = sp.v_max_orig_norm_hi_q60;
    }
    require_v59(sub_tok_sum == n_tokens, "Peel-1 sub_pages token sum mismatch");
  } else {
    for (uint32_t i = 0U; i < n_tokens; ++i) {
      std::vector<SignedQ60Iv> vrow(
          stored_vals_flat_q60.begin() + static_cast<size_t>(i) * d_v,
          stored_vals_flat_q60.begin() + static_cast<size_t>(i + 1U) * d_v);
      u128 vn = vec_l2_norm_q60_iv(vrow).hi;
      if (vn > max_vn) max_vn = vn;
    }
  }

  B.cold_tokens_q60.resize(n_tokens);
  for (uint32_t i = 0U; i < n_tokens; ++i) {
    B.cold_tokens_q60[i].k_q60.assign(
        stored_keys_flat_q60.begin() + static_cast<size_t>(i) * d_k,
        stored_keys_flat_q60.begin() + static_cast<size_t>(i + 1U) * d_k);
    B.cold_tokens_q60[i].v_q60.assign(
        stored_vals_flat_q60.begin() + static_cast<size_t>(i) * d_v,
        stored_vals_flat_q60.begin() + static_cast<size_t>(i + 1U) * d_v);
  }
  B.max_tok_eps_k_hi_q60 = seal_eps_k_hi_q60;
  B.max_tok_eps_v_hi_q60 = seal_eps_v_hi_q60;
  B.max_tok_v_tilde_norm_hi_q60 = max_vn;
  return B;
}

// ============================================================================
// 3. Certified Scale-Invariant Tolerance & Marginal Page Ranking in 0-Libm Q4.60
// ============================================================================
struct ProgressiveEvalConfigV59 {
  ToleranceModeV59 tol_mode = ToleranceModeV59::REL_SURROGATE;
  u128 tau_param_lo_q60 = (kOneQ60U / 10U);   // floor(tau * 2^60), default 0.10
  u128 tau_param_hi_q60 = (kOneQ60U / 10U) + 1U; // ceil(tau * 2^60), needed for 1 / (1 + tau)
  uint32_t max_open_pages = 4U;               // Progressive reopen cap (0 -> zero reopen!)
  bool use_tight_spectral_cap = true;
  bool use_cs_score_and_dd_rem = true;
  bool use_rank1_cross_stretch = true;
  bool use_sharp_centered_quant_reserve = true;
  bool use_tier1_value_cold_int8_key_sketch = false;
};

struct ReopenStepSnapshotV59 {
  uint32_t k_open = 0U;
  uint32_t pages_remaining = 0U;
  bool certified = false;
  u128 yhat_mid_norm_lo_q60 = 0U;
  u128 tau_budget_lo_q60 = 0U;
  u128 eps_yhat_hi_q60 = 0U;
  u128 eps_quant_hi_q60 = 0U;
  u128 total_bound_hi_q60 = 0U;
  std::vector<i128> yhat_midpoint_q60;
};

struct ProgressiveReopenResultV59 {
  bool certified_within_budget = false;
  uint32_t stopping_k_open = 0U;
  uint32_t total_phys_pages = 0U;
  uint32_t unread_phys_pages_skipped = 0U;
  std::vector<uint32_t> opened_phys_page_ids;

  // Certified output at stopping_k_open (or at max_open_pages if not certified within budget)
  std::vector<i128> final_yhat_midpoint_q60;
  u128 final_yhat_norm_lo_q60 = 0U;
  u128 final_tau_budget_lo_q60 = 0U;
  u128 final_total_bound_hi_q60 = 0U;
  u128 final_eps_quant_hi_q60 = 0U;
  double k0_step_eval_us = 0.0;

  // Snapshots at k_open = 0, 1, 2, ... up to stopping_k_open / max_open_pages
  std::vector<ReopenStepSnapshotV59> step_snapshots;
};

// Computes certified downward lower bound on tau budget from yhat_midpoint_q60 in 0-libm Q4.60:
// - ABS_L2:                     tau_param_lo_q60
// - REL_SURROGATE:              mul_q60_down(tau_param_lo_q60, ||yhat_mid||_2_lo)
// - REL_TRUE_REVERSE_TRIANGLE:  div_q60_down(mul_q60_down(tau_param_lo_q60, ||yhat_mid||_2_lo), 1 + tau_param_hi)
inline void compute_certified_tau_budget_lo_q60(
    const std::vector<i128>& yhat_midpoint_q60,
    const ProgressiveEvalConfigV59& cfg,
    u128& out_yhat_norm_lo_q60,
    u128& out_tau_budget_lo_q60) {
  require_v59(cfg.tau_param_lo_q60 > 0U && cfg.tau_param_lo_q60 <= cfg.tau_param_hi_q60,
              "compute_certified_tau_budget_lo_q60: invalid tau_param interval");
  std::vector<SignedQ60Iv> pt_iv(yhat_midpoint_q60.size());
  for (size_t s = 0; s < yhat_midpoint_q60.size(); ++s) {
    pt_iv[s] = {yhat_midpoint_q60[s], yhat_midpoint_q60[s]};
  }
  out_yhat_norm_lo_q60 = vec_l2_norm_q60_iv(pt_iv).lo;

  if (cfg.tol_mode == ToleranceModeV59::ABS_L2) {
    out_tau_budget_lo_q60 = cfg.tau_param_lo_q60;
    return;
  }
  u128 num_lo = mul_q60_down(cfg.tau_param_lo_q60, out_yhat_norm_lo_q60);
  if (cfg.tol_mode == ToleranceModeV59::REL_SURROGATE) {
    out_tau_budget_lo_q60 = num_lo;
    return;
  }
  // REL_TRUE_REVERSE_TRIANGLE: B <= (tau_rel / (1 + tau_rel)) * ||yhat_mid||_2_lo
  // => B <= tau_rel * (||yhat_mid||_2_lo - B) <= tau_rel * ||y_true||_2!
  u128 den_hi = checked_add_u128(kOneQ60U, cfg.tau_param_hi_q60);
  out_tau_budget_lo_q60 = div_q60_down(num_lo, den_hi);
}

// Leibniz-Certified 0-Libm Dyadic-1/256 Table + Degree-5 Alternating Polynomial Outward exp(-x):
// Decomposes x_q60 >= 0 EXACTLY into x = (idx * 2^-8) + r where idx = (x_q60 >> 52) and
// r_q60 = x_q60 & ((1 << 52) - 1) in [0, 2^-8) has ZERO argument-reduction rounding error!
// Table entries T[idx] = exp_neg_q60_iv(idx << 52) are certified 0-libm Q4.60 enclosures.
// By the alternating series theorem for 0 <= r < 1/256 < 1:
//   1 - r + r^2/2 - r^3/6 + r^4/24 - r^5/120 <= exp(-r) <= 1 - r + r^2/2 - r^3/6 + r^4/24.
// Eliminates 128-step software divisions at query time (~40x faster than 22-term Taylor + div_q60)!
inline const std::vector<Q60Iv>& get_exp_neg_dyadic256_table_q60() {
  static const std::vector<Q60Iv> kTable = []() {
    constexpr uint32_t kMaxIdx = 44U * 256U;  // covers [0, 44.0), beyond which exp(-x) < 2^-63
    std::vector<Q60Iv> tbl(kMaxIdx + 1U);
    for (uint32_t idx = 0U; idx <= kMaxIdx; ++idx) {
      tbl[idx] = exp_neg_q60_iv(static_cast<u128>(idx) << 52);
    }
    return tbl;
  }();
  return kTable;
}

inline Q60Iv exp_neg_fast_leibniz_q60_iv(u128 x_q60) {
  if (x_q60 == 0U) return {kOneQ60U, kOneQ60U};
  static constexpr u128 kCutoffQ60 = (static_cast<u128>(44U) << 60);
  if (x_q60 >= kCutoffQ60) return {0U, 1U};

  const uint32_t idx = static_cast<uint32_t>(x_q60 >> 52);
  const u128 r = x_q60 & ((static_cast<u128>(1) << 52) - 1U);
  const Q60Iv base = get_exp_neg_dyadic256_table_q60()[idx];
  if (r == 0U) return base;

  // Notice r < 2^52, so r * r < 2^104 fits in a single u128 WITHOUT u256!
  // Let's compute exact outward powers of r in Q4.60:
  const u128 r2_prod = r * r;  // exact 104-bit product (scale 2^120)
  const u128 r2_dn = r2_prod >> 60;
  const u128 r2_up = (r2_prod + ((static_cast<u128>(1) << 60) - 1U)) >> 60;

  // r2_up <= 2^44, r < 2^52 -> r2 * r < 2^96 fits in u128!
  const u128 r3_dn = (r2_dn * r) >> 60;
  const u128 r3_up = (r2_up * r + ((static_cast<u128>(1) << 60) - 1U)) >> 60;

  // r3_up <= 2^36, r < 2^52 -> r3 * r < 2^88 fits in u128!
  const u128 r4_dn = (r3_dn * r) >> 60;
  const u128 r4_up = (r3_up * r + ((static_cast<u128>(1) << 60) - 1U)) >> 60;

  // r4_up <= 2^28, r < 2^52 -> r4 * r < 2^80 fits in u128!
  const u128 r5_dn = (r4_dn * r) >> 60;
  const u128 r5_up = (r4_up * r + ((static_cast<u128>(1) << 60) - 1U)) >> 60;
  const u128 r6_up = (r5_up * r + ((static_cast<u128>(1) << 60) - 1U)) >> 60;

  const u128 t2_dn = r2_dn >> 1;
  const u128 t2_up = (r2_up + 1U) >> 1;
  const u128 t3_dn = r3_dn / 6U;
  const u128 t3_up = (r3_up + 5U) / 6U;
  const u128 t4_dn = r4_dn / 24U;
  const u128 t4_up = (r4_up + 23U) / 24U;
  const u128 t5_dn = r5_dn / 120U;
  const u128 t5_up = (r5_up + 119U) / 120U;
  const u128 t6_up = (r6_up + 719U) / 720U;

  const u128 er_lo = ((kOneQ60U - r) + t2_dn - t3_up) + t4_dn - t5_up;
  const u128 er_hi = (((kOneQ60U - r) + t2_up - t3_dn) + t4_up - t5_dn) + t6_up;

  const u128 out_lo = mul_q60_down(base.lo, er_lo);
  const u128 out_hi = mul_q60_up(base.hi, er_hi);
  return {std::min(out_lo, out_hi), out_hi};
}

inline Q60Iv exp_nonpos_fast_leibniz_q60_iv(SignedQ60Iv z) {
  require_v59(z.lo <= z.hi && z.hi <= 0, "exp_nonpos_fast_leibniz_q60_iv requires z <= 0");
  u128 lo_v = exp_neg_fast_leibniz_q60_iv(abs_i128_to_u128(z.lo)).lo;
  u128 hi_v = exp_neg_fast_leibniz_q60_iv(abs_i128_to_u128(z.hi)).hi;
  return {std::min(lo_v, hi_v), hi_v};
}

// Fast exact outward Q4.60 product of non-negative weight interval w >= 0 with signed interval v:
// Uses 2 u256 multiplies instead of 8 (or 1 when point intervals)!
inline SignedQ60Iv mul_nonneg_signed_q60_iv(Q60Iv w, SignedQ60Iv v) {
  auto mul_nonneg_pt = [](u128 wu, i128 vi, bool up) -> i128 {
    if (wu == 0U || vi == 0) return 0;
    if (vi > 0) {
      u128 mag = up ? mul_q60_up(wu, static_cast<u128>(vi))
                    : mul_q60_down(wu, static_cast<u128>(vi));
      return static_cast<i128>(mag);
    }
    u128 uv = abs_i128_to_u128(vi);
    u128 mag = up ? mul_q60_down(wu, uv) : mul_q60_up(wu, uv);
    return -static_cast<i128>(mag);
  };
  i128 lo_v = (v.lo >= 0) ? mul_nonneg_pt(w.lo, v.lo, false)
                          : mul_nonneg_pt(w.hi, v.lo, false);
  i128 hi_v = (v.hi >= 0) ? mul_nonneg_pt(w.hi, v.hi, true)
                          : mul_nonneg_pt(w.lo, v.hi, true);
  return {lo_v, hi_v};
}

// Allocation-free L2 norm upper bound of (a_iv - b_iv) for equal-length SignedQ60Iv vectors
inline u128 diff_l2_norm_hi_noalloc_q60(
    const SignedQ60Iv* a,
    const SignedQ60Iv* b,
    uint32_t dim) {
  uint32_t max_bw = 0U;
  for (uint32_t s = 0U; s < dim; ++s) {
    i128 dlo = checked_sub_i128(a[s].lo, b[s].hi);
    i128 dhi = checked_sub_i128(a[s].hi, b[s].lo);
    u128 mx = std::max(abs_i128_to_u128(dlo), abs_i128_to_u128(dhi));
    uint32_t bw = bit_width_u128(mx);
    if (bw > max_bw) max_bw = bw;
  }
  if (max_bw == 0U) return 0U;
  uint32_t pre_sh = (max_bw > 120U) ? (max_bw - 120U) : 0U;
  UInt256 sum_sq_hi = UInt256::zero();
  for (uint32_t s = 0U; s < dim; ++s) {
    i128 dlo = a[s].lo - b[s].hi;
    i128 dhi = a[s].hi - b[s].lo;
    u128 mx = std::max(abs_i128_to_u128(dlo), abs_i128_to_u128(dhi));
    u128 smx = (pre_sh > 0U) ? qforge_w132_v58::shr_u128_up(mx, pre_sh) : mx;
    sum_sq_hi = UInt256::add(sum_sq_hi, mul_u128_to_u256(smx, smx));
  }
  u128 r_hi = isqrt_u256_up(sum_sq_hi);
  if (pre_sh > 0U) {
    require_v59(bit_width_u128(r_hi) + pre_sh <= 128U, "diff_l2_norm_hi_noalloc_q60 overflow");
    r_hi <<= pre_sh;
  }
  return r_hi;
}

// Wave 133 Tier-1 Value-Cold INT8-Key-Sketch + Zero-Sum Value-Scatter/Radius Certificate (0-libm Q4.60):
// Overcomes the d=64 Cauchy-Schwarz sqrt(d) exponential barrier while keeping 100% of cold Value pages
// (and cold full-precision Key pages) completely unread, with zero inner-loop heap allocations!
inline void eval_tier1_value_cold_step_and_rank_v59(
    const std::vector<SignedQ60Iv>& query_x_q60,
    const std::vector<RetainedTokenQ60>& active_retained,
    const std::vector<PhysicalKvPageBundleV59>& phys_pages,
    const std::vector<uint8_t>& page_is_open,
    const std::vector<uint64_t>& expected_phys_epochs,
    u128 eps_v_only_reserve_hi_q60,
    const ProgressiveEvalConfigV59& cfg,
    ReopenStepSnapshotV59& out_snap,
    std::vector<std::pair<u128, uint32_t>>& out_ranked_unopened) {
  const uint32_t d_k = static_cast<uint32_t>(query_x_q60.size());
  require_v59(d_k >= 1U && d_k <= kMaxHeadDim, "Tier-1 invalid query d_k");
  require_v59(phys_pages.size() == page_is_open.size() &&
                  phys_pages.size() == expected_phys_epochs.size(),
              "Tier-1 page metadata vector size mismatch");

  uint32_t unopened_cnt = 0U;
  uint32_t total_unopened_toks = 0U;
  uint32_t d_v = !active_retained.empty() ? static_cast<uint32_t>(active_retained[0].v_q60.size()) : 0U;
  for (uint32_t p = 0U; p < static_cast<uint32_t>(phys_pages.size()); ++p) {
    require_v59(phys_pages[p].cache_epoch_tag == expected_phys_epochs[p],
                "Tier-1 stale physical KV page cache_epoch_tag rejected fail-closed");
    require_v59(phys_pages[p].d_k == d_k && phys_pages[p].has_tier1_int8_key_sketch,
                "Tier-1 physical page missing INT8 key sketch or d_k mismatch");
    if (d_v == 0U) d_v = phys_pages[p].d_v;
    require_v59(phys_pages[p].d_v == d_v, "Tier-1 d_v mismatch");
    if (page_is_open[p] == 0U) {
      ++unopened_cnt;
      total_unopened_toks += phys_pages[p].n_tokens;
    }
  }
  require_v59(d_v >= 1U && (!active_retained.empty() || unopened_cnt > 0U), "Tier-1 empty head");

  // Decompose query_x_q60 into midpoint x_mid[r] and radius x_rad[r] >= 0, verifying non-overflow
  // bound max_r |x_mid[r]| < 2^104 (since d_k <= 2^14 and |q_int8| <= 127 < 2^7, sum |q_r x_r| < 2^125 < 2^127!).
  std::vector<i128> x_mid(d_k);
  std::vector<u128> x_rad(d_k);
  bool x_is_exact_pt = true;
  for (uint32_t r = 0U; r < d_k; ++r) {
    i128 xm = floor_shr_i128(checked_add_i128(query_x_q60[r].lo, query_x_q60[r].hi), 1U);
    require_v59(bit_width_u128(abs_i128_to_u128(xm)) <= 104U, "Tier-1 query coordinate exceeds 2^44");
    u128 xr = std::max(abs_i128_to_u128(query_x_q60[r].hi - xm),
                       abs_i128_to_u128(xm - query_x_q60[r].lo));
    x_mid[r] = xm;
    x_rad[r] = xr;
    if (xr != 0U) x_is_exact_pt = false;
  }

  Q60Iv x_sq_iv = vec_l2_sq_q60_iv(query_x_q60);
  u128 x_norm_hi = sqrt_q60_up(x_sq_iv.hi);

  // Step 1: Retained scores & flat INT8-sketched cold token score intervals
  std::vector<SignedQ60Iv> ret_scores(active_retained.size());
  i128 s_shift = std::numeric_limits<i128>::min();
  for (size_t i = 0; i < active_retained.size(); ++i) {
    ret_scores[i] = dot_q60_iv(active_retained[i].k_q60, query_x_q60);
    if (ret_scores[i].hi > s_shift) s_shift = ret_scores[i].hi;
  }

  struct PageSliceMeta {
    uint32_t phys_idx = 0U;
    uint32_t offset = 0U;
    uint32_t n_tok = 0U;
    u128 rad_hi = 0U;
  };
  std::vector<PageSliceMeta> pg_meta;
  pg_meta.reserve(unopened_cnt);
  std::vector<i128> flat_z_mid(total_unopened_toks);
  std::vector<u128> flat_z_half(total_unopened_toks);  // [z_mid - z_half, z_mid + z_half]

  uint32_t cur_off = 0U;
  for (uint32_t p = 0U; p < static_cast<uint32_t>(phys_pages.size()); ++p) {
    if (page_is_open[p] != 0U) continue;
    const auto& B = phys_pages[p];
    // Anchor dot product <k_anchor_pt, query_x>
    i128 anc_mid_acc = 0;
    u128 anc_rad_acc = 0U;
    for (uint32_t r = 0U; r < d_k; ++r) {
      i128 ka = B.k_anchor_pt_q60[r];
      if (ka == 0) continue;
      bool neg = (ka < 0) != (x_mid[r] < 0);
      u128 uka = abs_i128_to_u128(ka);
      u128 uxm = abs_i128_to_u128(x_mid[r]);
      u128 pm = mul_q60_down(uka, uxm);
      anc_mid_acc += neg ? -static_cast<i128>(pm) : static_cast<i128>(pm);
      anc_rad_acc += 1U + (x_is_exact_pt ? 0U : mul_q60_up(uka, x_rad[r]));
    }
    u128 rad_sketch_hi = mul_q60_up(B.sketch_eps_k_hi_q60, x_norm_hi);
    u128 base_half_hi = checked_add_u128(rad_sketch_hi, anc_rad_acc);
    const u128 step_u = B.int8_step_q60;

    pg_meta.push_back({p, cur_off, B.n_tokens, base_half_hi});

    for (uint32_t i = 0U; i < B.n_tokens; ++i) {
      const int8_t* qrow = B.int8_centered_keys.data() + static_cast<size_t>(i) * d_k;
      i128 qdot_mid = 0;
      u128 q_abs_xrad = 0U;
      if (x_is_exact_pt) {
        // Fast branchless SIMD-friendly inner loop (proven |qdot_mid| < 2^125)!
        for (uint32_t r = 0U; r < d_k; ++r) {
          qdot_mid += static_cast<i128>(qrow[r]) * x_mid[r];
        }
      } else {
        for (uint32_t r = 0U; r < d_k; ++r) {
          int32_t qi = static_cast<int32_t>(qrow[r]);
          qdot_mid += static_cast<i128>(qi) * x_mid[r];
          u128 uq = static_cast<u128>((qi < 0) ? -qi : qi);
          q_abs_xrad += uq * x_rad[r];
        }
      }
      // Multiply qdot_mid by step_u in Q4.60 (+1 ULP outward half-width guard)
      i128 delta_mid = 0;
      if (qdot_mid != 0 && step_u != 0U) {
        bool neg = (qdot_mid < 0);
        u128 mag = mul_q60_down(abs_i128_to_u128(qdot_mid), step_u);
        delta_mid = neg ? -static_cast<i128>(mag) : static_cast<i128>(mag);
      }
      u128 extra_half = 1U + ((q_abs_xrad == 0U || step_u == 0U) ? 0U : mul_q60_up(q_abs_xrad, step_u));
      u128 z_half = checked_add_u128(base_half_hi, extra_half);
      i128 z_mid = checked_add_i128(anc_mid_acc, delta_mid);
      i128 z_hi = checked_add_i128(z_mid, static_cast<i128>(z_half));
      flat_z_mid[cur_off + i] = z_mid;
      flat_z_half[cur_off + i] = z_half;
      if (z_hi > s_shift) s_shift = z_hi;
    }
    cur_off += B.n_tokens;
  }

  // Step 2: Shifted weights & Value-Cold Surrogate yhat (1 fast Leibniz exp call per cold token!)
  std::vector<Q60Iv> w_ret(active_retained.size());
  u128 E_lo = 0U, E_hi = 0U;
  std::vector<SignedQ60Iv> num_vec(d_v, {0, 0});
  for (size_t i = 0; i < active_retained.size(); ++i) {
    w_ret[i] = exp_nonpos_fast_leibniz_q60_iv({checked_sub_i128(ret_scores[i].lo, s_shift),
                                               checked_sub_i128(ret_scores[i].hi, s_shift)});
    E_lo = checked_add_u128(E_lo, w_ret[i].lo);
    E_hi = checked_add_u128(E_hi, w_ret[i].hi);
    const auto* vp = active_retained[i].v_q60.data();
    for (uint32_t s = 0U; s < d_v; ++s) {
      SignedQ60Iv tm = mul_nonneg_signed_q60_iv(w_ret[i], vp[s]);
      num_vec[s].lo += tm.lo;
      num_vec[s].hi += tm.hi;
    }
  }

  std::vector<u128> flat_w_lo(total_unopened_toks);
  std::vector<u128> flat_w_hi(total_unopened_toks);
  struct PageAggW {
    u128 W_lo = 0U;
    u128 W_mid = 0U;
    u128 W_hi = 0U;
  };
  std::vector<PageAggW> pg_agg(pg_meta.size());
  u128 sum_W_lo = 0U;
  u128 sum_W_mid = 0U;

  for (size_t g = 0; g < pg_meta.size(); ++g) {
    const auto& pm = pg_meta[g];
    const auto& B = phys_pages[pm.phys_idx];
    auto& pa = pg_agg[g];
    // Notice z_lo = z_mid - z_half, z_hi = z_mid + z_half <= s_shift!
    // When x_is_exact_pt, z_half == pm.rad_hi + 1U is IDENTICAL for all 32 tokens in the page!
    // Compute e_neg_half = exp(-z_half_common) and e_neg_2half = exp(-2 * z_half_common) ONCE per page!
    const u128 common_half = pm.rad_hi + 1U;
    const u128 e_neg_half_lo = exp_neg_fast_leibniz_q60_iv(common_half).lo;
    const u128 e_neg_2half_lo = exp_neg_fast_leibniz_q60_iv(common_half << 1).lo;

    for (uint32_t i = 0U; i < pm.n_tok; ++i) {
      const uint32_t idx = pm.offset + i;
      const i128 zm = flat_z_mid[idx];
      const u128 zh = flat_z_half[idx];
      const i128 z_hi = zm + static_cast<i128>(zh);
      // s_shift - z_hi >= 0!
      const u128 neg_arg_hi = static_cast<u128>(s_shift - z_hi);
      // Fast skip for negligible weights exp(-44) < 2^-63!
      if (neg_arg_hi >= (static_cast<u128>(44U) << 60)) {
        flat_w_lo[idx] = 0U;
        flat_w_hi[idx] = 1U;
        pa.W_hi += 1U;
        continue;
      }
      const Q60Iv e_hi = exp_neg_fast_leibniz_q60_iv(neg_arg_hi);
      u128 whi = e_hi.hi;
      u128 wlo = 0U;
      u128 wmid = 0U;
      if (zh == common_half) {
        wlo = mul_q60_down(e_hi.lo, e_neg_2half_lo);
        wmid = mul_q60_down(e_hi.lo, e_neg_half_lo);
      } else {
        wlo = exp_neg_fast_leibniz_q60_iv(neg_arg_hi + (zh << 1)).lo;
        wmid = exp_neg_fast_leibniz_q60_iv(neg_arg_hi + zh).lo;
      }
      if (wmid < wlo) wmid = wlo;
      if (wmid > whi) wmid = whi;
      flat_w_lo[idx] = wlo;
      flat_w_hi[idx] = whi;
      pa.W_lo += wlo;
      pa.W_mid += wmid;
      pa.W_hi += whi;
    }
    sum_W_lo = checked_add_u128(sum_W_lo, pa.W_lo);
    sum_W_mid = checked_add_u128(sum_W_mid, pa.W_mid);
    if (pa.W_mid > 0U) {
      Q60Iv wm_iv{pa.W_mid, pa.W_mid};
      const auto* vmp = B.whole_v_mean_q60.data();
      for (uint32_t s = 0U; s < d_v; ++s) {
        SignedQ60Iv tm = mul_nonneg_signed_q60_iv(wm_iv, vmp[s]);
        num_vec[s].lo += tm.lo;
        num_vec[s].hi += tm.hi;
      }
    }
  }

  u128 L_tilde_lo = checked_add_u128(E_lo, sum_W_mid);
  u128 L_tilde_hi = checked_add_u128(E_hi, sum_W_mid);
  u128 L_true_lo = checked_add_u128(E_lo, sum_W_lo);
  require_v59(L_tilde_lo > 0U && L_true_lo > 0U, "Tier-1 denominator underflowed to zero");

  std::vector<SignedQ60Iv> yhat_box(d_v);
  std::vector<i128> yhat_mid(d_v);
  std::vector<SignedQ60Iv> mid_err_box(d_v);
  for (uint32_t s = 0U; s < d_v; ++s) {
    auto div_Lt = [&](i128 nv, bool up) -> i128 {
      if (nv == 0) return 0;
      if (nv > 0) {
        u128 mag = up ? div_q60_up(static_cast<u128>(nv), L_tilde_lo)
                      : div_q60_down(static_cast<u128>(nv), L_tilde_hi);
        return static_cast<i128>(mag);
      }
      u128 un = abs_i128_to_u128(nv);
      u128 mag = up ? div_q60_down(un, L_tilde_hi) : div_q60_up(un, L_tilde_lo);
      return -static_cast<i128>(mag);
    };
    i128 y_lo = div_Lt(num_vec[s].lo, false);
    i128 y_hi = div_Lt(num_vec[s].hi, true);
    yhat_box[s] = {y_lo, y_hi};
    i128 mid = floor_shr_i128(checked_add_i128(y_lo, y_hi), 1U);
    yhat_mid[s] = mid;
    u128 rad = std::max(abs_i128_to_u128(checked_sub_i128(mid, y_lo)),
                        abs_i128_to_u128(checked_sub_i128(y_hi, mid)));
    mid_err_box[s] = {0, static_cast<i128>(rad)};
  }
  u128 eps_yhat_hi = vec_l2_norm_q60_iv(mid_err_box).hi;
  u128 yhat_norm_lo = 0U;
  u128 tau_budget_lo = 0U;
  compute_certified_tau_budget_lo_q60(yhat_mid, cfg, yhat_norm_lo, tau_budget_lo);
  u128 tot_res = checked_add_u128(eps_yhat_hi, eps_v_only_reserve_hi_q60);
  bool budget_exhausted = (tot_res >= tau_budget_lo);

  if (pg_meta.empty()) {
    out_snap.pages_remaining = 0U;
    out_snap.certified = (!budget_exhausted);
    out_snap.yhat_mid_norm_lo_q60 = yhat_norm_lo;
    out_snap.tau_budget_lo_q60 = tau_budget_lo;
    out_snap.eps_yhat_hi_q60 = eps_yhat_hi;
    out_snap.eps_quant_hi_q60 = eps_v_only_reserve_hi_q60;
    out_snap.total_bound_hi_q60 = tot_res;
    out_snap.yhat_midpoint_q60 = std::move(yhat_mid);
    out_ranked_unopened.clear();
    return;
  }

  // Step 3: Allocation-free Zero-Sum Value-Scatter / Radius Upper Bound & Page Ranking
  u128 err_num_hi = 0U;
  for (size_t i = 0; i < active_retained.size(); ++i) {
    u128 dw_ret = (w_ret[i].hi > w_ret[i].lo) ? (w_ret[i].hi - w_ret[i].lo) : 0U;
    if (dw_ret == 0U) continue;
    u128 dn = diff_l2_norm_hi_noalloc_q60(active_retained[i].v_q60.data(), yhat_box.data(), d_v);
    err_num_hi = checked_add_u128(err_num_hi, mul_q60_up(dw_ret, dn));
  }

  out_ranked_unopened.clear();
  out_ranked_unopened.reserve(pg_meta.size());
  for (size_t g = 0; g < pg_meta.size(); ++g) {
    const auto& pm = pg_meta[g];
    const auto& pa = pg_agg[g];
    const auto& B = phys_pages[pm.phys_idx];
    if (pa.W_hi == 0U) {
      out_ranked_unopened.push_back({0U, pm.phys_idx});
      continue;
    }
    u128 d_mean_hi = diff_l2_norm_hi_noalloc_q60(B.whole_v_mean_q60.data(), yhat_box.data(), d_v);
    u128 dW_hi = std::max((pa.W_hi > pa.W_mid) ? (pa.W_hi - pa.W_mid) : 0U,
                          (pa.W_mid > pa.W_lo) ? (pa.W_mid - pa.W_lo) : 0U);
    u128 term_mass = mul_q60_up(dW_hi, d_mean_hi);

    u128 c0_w = pa.W_mid / pm.n_tok;
    u128 dev_l1_hi = 0U;
    u128 dev_sq_sum_hi = 0U;
    for (uint32_t i = 0U; i < pm.n_tok; ++i) {
      const uint32_t idx = pm.offset + i;
      u128 whi = flat_w_hi[idx];
      u128 wlo = flat_w_lo[idx];
      u128 d1 = (whi >= c0_w) ? (whi - c0_w) : (c0_w - whi);
      u128 d2 = (wlo >= c0_w) ? (wlo - c0_w) : (c0_w - wlo);
      u128 dv_i = std::max(d1, d2);
      dev_l1_hi += dv_i;
      dev_sq_sum_hi += mul_q60_up(dv_i, dv_i);
    }
    u128 cs_bnd = qforge_w132_v58::sqrt_prod_q60_up(B.whole_v_scatter_S_hi_q60, dev_sq_sum_hi);
    u128 l1_bnd = mul_q60_up(B.whole_R_val_radius_hi_q60, dev_l1_hi);
    u128 pg_contrib_hi = checked_add_u128(term_mass, std::min(cs_bnd, l1_bnd));
    err_num_hi = checked_add_u128(err_num_hi, pg_contrib_hi);
    out_ranked_unopened.push_back({pg_contrib_hi, pm.phys_idx});
  }

  u128 active_bound_hi = div_q60_up(err_num_hi, L_true_lo);
  u128 total_bound_hi = checked_add_u128(active_bound_hi, tot_res);
  bool certified = (!budget_exhausted) && (total_bound_hi <= tau_budget_lo);

  out_snap.pages_remaining = unopened_cnt;
  out_snap.certified = certified;
  out_snap.yhat_mid_norm_lo_q60 = yhat_norm_lo;
  out_snap.tau_budget_lo_q60 = tau_budget_lo;
  out_snap.eps_yhat_hi_q60 = eps_yhat_hi;
  out_snap.eps_quant_hi_q60 = eps_v_only_reserve_hi_q60;
  out_snap.total_bound_hi_q60 = total_bound_hi;
  out_snap.yhat_midpoint_q60 = std::move(yhat_mid);

  if (certified) {
    out_ranked_unopened.clear();
    return;
  }
  std::sort(out_ranked_unopened.begin(), out_ranked_unopened.end(),
            [](const auto& a, const auto& b) {
              return (a.first != b.first) ? (a.first > b.first) : (a.second < b.second);
            });
}

// Anchor-Normalized Zero-Underflow V59 Head Certificate & Marginal Page Ranker:
// Real d=64 pretrained transformers (SmolLM2-135M, GPT-2) exhibit key norms ||k_i||_2 ~ 25..60
// where the 64-D axis-aligned coordinate box h_box can exceed max(z_retained, m_page) by > 43 nats
// (especially when w_sink = 0 places the BOS attention sink inside Page 0!).
// Shifting L by h_box underflows L_lo to 0 in Q4.60 (2^-60 ~ exp(-41.59)).
// Instead, V59 shifts numerator & denominator by S_anchor = max(max_{i in R} z_i.hi, max_g m_g.hi):
//   1) Every z_i - S_anchor <= 0 and m_g - S_anchor <= 0, with at least one term ~ 0, so L_lo >= 0.99 * 2^60 NEVER underflows!
//   2) Every linear cross term M_g uses exp(m_g - S_anchor) <= 1, so M_tot NEVER overflows!
//   3) For quadratic excess G_g using tight score h_g = min(h_box_g, h_cs_g), if h_sh = h_g - S_anchor in (0, 28*ln 2],
//      we apply the exact identity Phi(m_sh, h_sh) = exp(h_sh) * Phi(m_sh - h_sh, 0) in 0-libm Q4.60.
//   4) If h_sh > 28*ln 2 (or G_g * (d_g + R_g) exceeds safe Q4.60 headroom), we relax 0 <= w_g <= G_g to
//      unconstrained 0 <= w_g < +infinity, whose exact analytical supremum over (N + w_g (d_g + R_g)) / (D + w_g)
//      is max(N / D, d_g + R_g), and prioritize that page for progressive reopening!
inline void eval_step_and_rank_unopened_pages_v59(
    const std::vector<SignedQ60Iv>& query_x_q60,
    const std::vector<RetainedTokenQ60>& active_retained,
    const std::vector<PhysicalKvPageBundleV59>& phys_pages,
    const std::vector<uint8_t>& page_is_open,
    const std::vector<uint64_t>& expected_phys_epochs,
    u128 global_eps_quant_hi_q60,
    const ProgressiveEvalConfigV59& cfg,
    ReopenStepSnapshotV59& out_snap,
    std::vector<std::pair<u128, uint32_t>>& out_ranked_unopened) {
  const uint32_t d_k = static_cast<uint32_t>(query_x_q60.size());
  require_v59(d_k >= 1U && d_k <= kMaxHeadDim, "invalid query d_k");
  require_v59(phys_pages.size() == page_is_open.size() &&
                  phys_pages.size() == expected_phys_epochs.size(),
              "eval_step_and_rank_unopened_pages_v59: page metadata vector size mismatch");

  std::vector<const PreprocessedPageV58*> flat_sub_pages;
  std::vector<uint32_t> sub_to_phys_idx;
  uint32_t unopened_cnt = 0U;

  for (uint32_t p = 0U; p < static_cast<uint32_t>(phys_pages.size()); ++p) {
    require_v59(phys_pages[p].cache_epoch_tag == expected_phys_epochs[p],
                "Stale physical KV page cache_epoch_tag rejected fail-closed");
    require_v59(phys_pages[p].d_k == d_k, "GQA query/KV d_k dimension mismatch");
    if (page_is_open[p] != 0U) continue;
    ++unopened_cnt;
    for (const auto& sp : phys_pages[p].sub_pages) {
      require_v59(sp.cache_epoch_tag == expected_phys_epochs[p],
                  "Stale sub-page cache_epoch_tag rejected fail-closed");
      flat_sub_pages.push_back(&sp);
      sub_to_phys_idx.push_back(p);
    }
  }
  require_v59(!active_retained.empty() || !flat_sub_pages.empty(),
              "head has neither retained tokens nor active pages");
  const uint32_t d_v = !active_retained.empty()
                           ? static_cast<uint32_t>(active_retained[0].v_q60.size())
                           : flat_sub_pages[0]->d_v;
  require_v59(d_v >= 1U && d_v <= kMaxHeadDim, "invalid d_v");

  Q60Iv x_sq_iv = vec_l2_sq_q60_iv(query_x_q60);
  u128 x_norm_hi = sqrt_q60_up(x_sq_iv.hi);

  // Step 1: Retained scores & sub-page scores + Decoupled Surrogate Anchor Shift S_anchor
  std::vector<SignedQ60Iv> ret_scores(active_retained.size());
  i128 s_anchor = std::numeric_limits<i128>::min();
  for (size_t i = 0; i < active_retained.size(); ++i) {
    require_v59(active_retained[i].k_q60.size() == d_k &&
                    active_retained[i].v_q60.size() == d_v,
                "retained token dimension mismatch");
    ret_scores[i] = dot_q60_iv(active_retained[i].k_q60, query_x_q60);
    if (ret_scores[i].hi > s_anchor) s_anchor = ret_scores[i].hi;
  }

  struct SubRawScore {
    SignedQ60Iv m_raw{};
    i128 h_box_hi = 0;
    i128 h_active_hi = 0;
    u128 k_hi = 0U;
    u128 c_hi = 0U;
  };
  std::vector<SubRawScore> sub_sc(flat_sub_pages.size());
  const uint32_t lvl = 2U;  // p = 4

  for (size_t g = 0; g < flat_sub_pages.size(); ++g) {
    const PreprocessedPageV58& pg = *flat_sub_pages[g];
    u128 k_hi = cfg.use_tight_spectral_cap ? pg.k_tight_hi_q60[lvl] : pg.k_row_inf_hi_q60[lvl];
    u128 c_hi = cfg.use_tight_spectral_cap ? pg.c_tight_hi_q60[lvl] : pg.c_row_inf_hi_q60[lvl];
    SignedQ60Iv m_r = dot_q60_iv(pg.k_mean_q60, query_x_q60);
    if (m_r.hi > s_anchor) s_anchor = m_r.hi;

    i128 h_box_hi = m_r.hi;
    i128 h_cs_hi = m_r.hi;
    if (pg.n_tokens > 1U) {
      i128 hb = 0;
      for (uint32_t r = 0U; r < d_k; ++r) {
        SignedQ60Iv p1 = mul_signed_q60_iv(pg.k_min_q60[r], query_x_q60[r]);
        SignedQ60Iv p2 = mul_signed_q60_iv(pg.k_max_q60[r], query_x_q60[r]);
        hb = checked_add_i128(hb, std::max(p1.hi, p2.hi));
      }
      if (hb > h_box_hi) h_box_hi = hb;

      u128 k_scaled = (static_cast<u128>(pg.n_tokens - 1U) * pg.k_tight_hi_q60[lvl] + pg.n_tokens - 1U) / pg.n_tokens;
      u128 rad_k = std::min(pg.R_key_radius_hi_q60, sqrt_q60_up(k_scaled));
      u128 t_cap_hi = mul_q60_up(rad_k, x_norm_hi);
      h_cs_hi = std::min(h_box_hi, checked_add_i128(m_r.hi, static_cast<i128>(t_cap_hi)));
      if (h_cs_hi < m_r.hi) h_cs_hi = m_r.hi;
    }
    i128 h_act = cfg.use_cs_score_and_dd_rem ? h_cs_hi : h_box_hi;
    sub_sc[g] = {m_r, h_box_hi, h_act, k_hi, c_hi};
  }

  // Step 2: Anchor-shifted surrogate denominator L in [L_lo, L_hi] (L_lo >= ~1.0 * 2^60 ALWAYS!) and yhat
  u128 E_lo = 0U, E_hi = 0U;
  std::vector<SignedQ60Iv> num_vec(d_v, {0, 0});
  for (size_t i = 0; i < active_retained.size(); ++i) {
    Q60Iv w = exp_nonpos_fast_leibniz_q60_iv({checked_sub_i128(ret_scores[i].lo, s_anchor),
                                              checked_sub_i128(ret_scores[i].hi, s_anchor)});
    E_lo = checked_add_u128(E_lo, w.lo);
    E_hi = checked_add_u128(E_hi, w.hi);
    SignedQ60Iv ws{static_cast<i128>(w.lo), static_cast<i128>(w.hi)};
    for (uint32_t s = 0U; s < d_v; ++s) {
      SignedQ60Iv tm = mul_signed_q60_iv(ws, active_retained[i].v_q60[s]);
      num_vec[s].lo = checked_add_i128(num_vec[s].lo, tm.lo);
      num_vec[s].hi = checked_add_i128(num_vec[s].hi, tm.hi);
    }
  }

  std::vector<Q60Iv> em_iv(flat_sub_pages.size());
  u128 sum_a_lo = 0U, sum_a_hi = 0U;
  for (size_t g = 0; g < flat_sub_pages.size(); ++g) {
    const PreprocessedPageV58& pg = *flat_sub_pages[g];
    em_iv[g] = exp_nonpos_fast_leibniz_q60_iv({checked_sub_i128(sub_sc[g].m_raw.lo, s_anchor),
                                               checked_sub_i128(sub_sc[g].m_raw.hi, s_anchor)});
    Q60Iv a_iv{static_cast<u128>(pg.n_tokens) * em_iv[g].lo,
               static_cast<u128>(pg.n_tokens) * em_iv[g].hi};
    sum_a_lo = checked_add_u128(sum_a_lo, a_iv.lo);
    sum_a_hi = checked_add_u128(sum_a_hi, a_iv.hi);
    SignedQ60Iv as{static_cast<i128>(a_iv.lo), static_cast<i128>(a_iv.hi)};
    for (uint32_t s = 0U; s < d_v; ++s) {
      SignedQ60Iv tm = mul_signed_q60_iv(as, pg.v_mean_q60[s]);
      num_vec[s].lo = checked_add_i128(num_vec[s].lo, tm.lo);
      num_vec[s].hi = checked_add_i128(num_vec[s].hi, tm.hi);
    }
  }

  u128 L_lo = checked_add_u128(E_lo, sum_a_lo);
  u128 L_hi = checked_add_u128(E_hi, sum_a_hi);
  require_v59(L_lo > 0U, "Anchor-shifted L_lo underflowed (impossible for finite scores)");

  std::vector<SignedQ60Iv> yhat_box(d_v);
  std::vector<i128> yhat_mid(d_v);
  std::vector<SignedQ60Iv> mid_err_box(d_v);
  for (uint32_t s = 0U; s < d_v; ++s) {
    auto div_L = [&](i128 nv, bool up) -> i128 {
      if (nv == 0) return 0;
      if (nv > 0) {
        u128 mag = up ? div_q60_up(static_cast<u128>(nv), L_lo)
                      : div_q60_down(static_cast<u128>(nv), L_hi);
        return static_cast<i128>(mag);
      }
      u128 un = abs_i128_to_u128(nv);
      u128 mag = up ? div_q60_down(un, L_hi) : div_q60_up(un, L_lo);
      return -static_cast<i128>(mag);
    };
    i128 y_lo = div_L(num_vec[s].lo, false);
    i128 y_hi = div_L(num_vec[s].hi, true);
    yhat_box[s] = {y_lo, y_hi};
    i128 mid = floor_shr_i128(checked_add_i128(y_lo, y_hi), 1U);
    yhat_mid[s] = mid;
    u128 rad = std::max(abs_i128_to_u128(checked_sub_i128(mid, y_lo)),
                        abs_i128_to_u128(checked_sub_i128(y_hi, mid)));
    mid_err_box[s] = {0, static_cast<i128>(rad)};
  }
  u128 eps_yhat_hi = vec_l2_norm_q60_iv(mid_err_box).hi;
  u128 yhat_norm_lo = 0U;
  u128 tau_budget_lo = 0U;
  compute_certified_tau_budget_lo_q60(yhat_mid, cfg, yhat_norm_lo, tau_budget_lo);

  u128 tot_res = checked_add_u128(eps_yhat_hi, global_eps_quant_hi_q60);
  bool budget_exhausted = (tot_res >= tau_budget_lo);
  u128 tau_eff = budget_exhausted ? 0U : (tau_budget_lo - tot_res);

  if (flat_sub_pages.empty()) {
    out_snap.pages_remaining = 0U;
    out_snap.certified = (!budget_exhausted);
    out_snap.yhat_mid_norm_lo_q60 = yhat_norm_lo;
    out_snap.tau_budget_lo_q60 = tau_budget_lo;
    out_snap.eps_yhat_hi_q60 = eps_yhat_hi;
    out_snap.eps_quant_hi_q60 = global_eps_quant_hi_q60;
    out_snap.total_bound_hi_q60 = tot_res;
    out_snap.yhat_midpoint_q60 = std::move(yhat_mid);
    out_ranked_unopened.clear();
    return;
  }

  // Step 3: Per-sub-page M_g, G_g (with exact G_g = +infinity relaxation when h_sh > 28 * ln(2))
  static constexpr i128 kMaxPosHShQ60 =
      static_cast<i128>(28ULL) * static_cast<i128>(qforge_w132_v58::kLn2LoQ60);

  std::vector<u128> dr_hi(flat_sub_pages.size(), 0U);
  std::vector<u128> M_scalar_hi(flat_sub_pages.size(), 0U);
  std::vector<u128> G_hi(flat_sub_pages.size(), 0U);
  std::vector<uint8_t> is_inf_G(flat_sub_pages.size(), 0U);
  std::vector<i128> h_sh_vec(flat_sub_pages.size(), 0);

  std::vector<SignedQ60Iv> stretch_vec_sum(d_v, {0, 0});
  u128 stretch_M_perp_sum_hi = 0U;
  u128 sum_M_plain_hi = 0U;

  // Convex-hull simplex value diameter cap: ||y_true - yhat_true||_2 <= max_all ||v_i - yhat_box||_2
  u128 simplex_diam_hi = 0U;
  for (const auto& rt : active_retained) {
    std::vector<SignedQ60Iv> dv(d_v);
    for (uint32_t s = 0U; s < d_v; ++s) {
      dv[s] = {checked_sub_i128(rt.v_q60[s].lo, yhat_box[s].hi),
               checked_sub_i128(rt.v_q60[s].hi, yhat_box[s].lo)};
    }
    u128 dn = vec_l2_norm_q60_iv(dv).hi;
    if (dn > simplex_diam_hi) simplex_diam_hi = dn;
  }

  for (size_t g = 0; g < flat_sub_pages.size(); ++g) {
    const PreprocessedPageV58& pg = *flat_sub_pages[g];
    std::vector<SignedQ60Iv> dv(d_v);
    for (uint32_t s = 0U; s < d_v; ++s) {
      dv[s] = {checked_sub_i128(pg.v_mean_q60[s].lo, yhat_box[s].hi),
               checked_sub_i128(pg.v_mean_q60[s].hi, yhat_box[s].lo)};
    }
    u128 d_g = vec_l2_norm_q60_iv(dv).hi;
    dr_hi[g] = checked_add_u128(d_g, pg.R_val_radius_hi_q60);
    if (dr_hi[g] > simplex_diam_hi) simplex_diam_hi = dr_hi[g];

    i128 m_sh_hi = checked_sub_i128(sub_sc[g].m_raw.hi, s_anchor);
    if (m_sh_hi > 0) m_sh_hi = 0;
    i128 h_sh_hi = checked_sub_i128(sub_sc[g].h_active_hi, s_anchor);
    if (h_sh_hi < m_sh_hi) h_sh_hi = m_sh_hi;
    h_sh_vec[g] = h_sh_hi;

    if (pg.n_tokens == 1U || (sub_sc[g].k_hi == 0U && sub_sc[g].c_hi == 0U)) {
      continue;
    }

    // Linear cross-interaction M (uses only em_iv[g] <= 1.0 -> zero overflow!)
    u128 m_plain = mul_q60_up(em_iv[g].hi, mul_q60_up(sub_sc[g].c_hi, x_norm_hi));
    sum_M_plain_hi = checked_add_u128(sum_M_plain_hi, m_plain);
    if (cfg.use_rank1_cross_stretch && pg.has_rank1_cross) {
      SignedQ60Iv qx = dot_q60_iv(pg.rank1_q_q60, query_x_q60);
      SignedQ60Iv em_s{static_cast<i128>(em_iv[g].lo), static_cast<i128>(em_iv[g].hi)};
      SignedQ60Iv coeff = mul_signed_q60_iv(em_s, qx);
      for (uint32_t s = 0U; s < d_v; ++s) {
        SignedQ60Iv tm = mul_signed_q60_iv(coeff, pg.rank1_u_q60[s]);
        stretch_vec_sum[s].lo = checked_add_i128(stretch_vec_sum[s].lo, tm.lo);
        stretch_vec_sum[s].hi = checked_add_i128(stretch_vec_sum[s].hi, tm.hi);
      }
      u128 perp_hi = mul_q60_up(em_iv[g].hi, mul_q60_up(pg.rank1_c_perp_hi_q60, x_norm_hi));
      stretch_M_perp_sum_hi = checked_add_u128(stretch_M_perp_sum_hi, perp_hi);
      u128 qx_abs = std::max(abs_i128_to_u128(qx.lo), abs_i128_to_u128(qx.hi));
      u128 r1_main = mul_q60_up(em_iv[g].hi, mul_q60_up(qx_abs, pg.rank1_u_norm_hi_q60));
      M_scalar_hi[g] = std::min(m_plain, checked_add_u128(r1_main, perp_hi));
    } else {
      stretch_M_perp_sum_hi = checked_add_u128(stretch_M_perp_sum_hi, m_plain);
      M_scalar_hi[g] = m_plain;
    }

    // Quadratic excess G_g (with exact G_g = +infinity relaxation if h_sh_hi > 28 * ln(2))
    u128 kx2_hi = mul_q60_up(sub_sc[g].k_hi, x_sq_iv.hi);
    if (h_sh_hi > kMaxPosHShQ60) {
      is_inf_G[g] = 1U;
    } else {
      u128 dd_hi = 0U;
      if (h_sh_hi <= 0) {
        dd_hi = exp_second_order_divided_diff_hi_q60(m_sh_hi, h_sh_hi);
      } else {
        // Exact identity: Phi(m_sh, h_sh) = exp(h_sh) * Phi(m_sh - h_sh, 0)
        u128 e_neg_lo = exp_neg_q60_iv(static_cast<u128>(h_sh_hi)).lo;
        if (e_neg_lo == 0U) {
          is_inf_G[g] = 1U;
        } else {
          u128 e_pos_hi = div_q60_up(kOneQ60U, e_neg_lo);
          u128 phi_rel = exp_second_order_divided_diff_hi_q60(checked_sub_i128(m_sh_hi, h_sh_hi), 0);
          dd_hi = mul_q60_up(e_pos_hi, phi_rel);
        }
      }
      if (is_inf_G[g] == 0U) {
        UInt256 p_gk = mul_u128_to_u256(dd_hi, kx2_hi);
        if ((p_gk.hi >> 54) != 0U) {
          is_inf_G[g] = 1U;
        } else {
          u128 g_cand = mul_q60_up(dd_hi, kx2_hi);
          UInt256 p_gdr = mul_u128_to_u256(g_cand, std::max(kOneQ60U, dr_hi[g]));
          if ((p_gdr.hi >> 54) != 0U) {
            is_inf_G[g] = 1U;
          } else {
            G_hi[g] = g_cand;
          }
        }
      }
    }
  }

  // Step 4: Exact Sorted Finite Supremum + Unconstrained Infinite-G Convex Limit
  u128 M_tot_hi = std::min(sum_M_plain_hi,
                           checked_add_u128(vec_l2_norm_q60_iv(stretch_vec_sum).hi, stretch_M_perp_sum_hi));

  std::vector<size_t> finite_ord;
  finite_ord.reserve(flat_sub_pages.size());
  u128 max_inf_dr_hi = 0U;
  for (size_t g = 0; g < flat_sub_pages.size(); ++g) {
    if (is_inf_G[g] != 0U) {
      if (dr_hi[g] > max_inf_dr_hi) max_inf_dr_hi = dr_hi[g];
    } else {
      finite_ord.push_back(g);
    }
  }
  std::sort(finite_ord.begin(), finite_ord.end(), [&](size_t a, size_t b) {
    return (dr_hi[a] != dr_hi[b]) ? (dr_hi[a] > dr_hi[b]) : (a < b);
  });

  u128 n_acc = M_tot_hi;
  u128 d_acc = L_lo;
  u128 best_finite_hi = div_q60_up(n_acc, d_acc);
  for (size_t idx : finite_ord) {
    n_acc = checked_add_u128(n_acc, mul_q60_up(G_hi[idx], dr_hi[idx]));
    d_acc = checked_add_u128(d_acc, G_hi[idx]);
    u128 r = div_q60_up(n_acc, d_acc);
    if (r > best_finite_hi) best_finite_hi = r;
  }

  u128 active_bound_hi = std::min(simplex_diam_hi, std::max(best_finite_hi, max_inf_dr_hi));
  u128 total_bound_hi = checked_add_u128(active_bound_hi, tot_res);

  // Certified intersection with full V58+V57 engine (two-neighbor G_v57 excess cap + Pinsker/BH KL cap)
  // whenever max_g h_box_hi - s_anchor <= 36 * ln(2) (~24.95 nats -> L_lo >= 2^24 in Q4.60, zero underflow!).
  i128 max_hbox_excess = 0;
  for (size_t g = 0; g < flat_sub_pages.size(); ++g) {
    i128 ex_hb = checked_sub_i128(sub_sc[g].h_box_hi, s_anchor);
    if (ex_hb > max_hbox_excess) max_hbox_excess = ex_hb;
  }
  static constexpr i128 kSafeV58BoxShiftQ60 =
      static_cast<i128>(36ULL) * static_cast<i128>(qforge_w132_v58::kLn2LoQ60);
  const bool anchor_already_cert = (!budget_exhausted) && (total_bound_hi <= tau_budget_lo);
  const bool v57_worth_checking =
      (flat_sub_pages.size() <= 6U) ||
      (tau_eff > 0U && (active_bound_hi >> 3) <= tau_eff);
  if (!anchor_already_cert && v57_worth_checking && max_hbox_excess <= kSafeV58BoxShiftQ60) {
    std::vector<PreprocessedPageV58> v58_pages;
    std::vector<uint64_t> v58_epochs;
    v58_pages.reserve(flat_sub_pages.size());
    v58_epochs.reserve(flat_sub_pages.size());
    for (size_t g = 0; g < flat_sub_pages.size(); ++g) {
      v58_pages.push_back(*flat_sub_pages[g]);
      v58_epochs.push_back(flat_sub_pages[g]->cache_epoch_tag);
    }
    HeadEvalConfigV58 hcfg;
    hcfg.spectral_power = 4U;
    hcfg.use_tight_spectral_cap = cfg.use_tight_spectral_cap;
    hcfg.use_cs_score_and_dd_rem = cfg.use_cs_score_and_dd_rem;
    hcfg.use_rank1_cross_stretch = cfg.use_rank1_cross_stretch;
    hcfg.use_v57_excess_cap = true;
    hcfg.tau_lo_q60 = (tau_budget_lo > 0U) ? tau_budget_lo : 1U;
    hcfg.eps_quant_reserve_q60 = global_eps_quant_hi_q60;
    HeadCertificateV58 c58 =
        qforge_w132_v58::certify_attention_head_v58(query_x_q60, active_retained, v58_pages, v58_epochs, hcfg);
    // Account for any tiny midpoint difference ||yhat_mid_anchor - yhat_mid_v58||_2 (typically 0 or 1 ULP)
    std::vector<SignedQ60Iv> mid_diff(d_v);
    for (uint32_t j = 0U; j < d_v; ++j) {
      i128 md = checked_sub_i128(yhat_mid[j], c58.yhat_midpoint_q60[j]);
      mid_diff[j] = {md, md};
    }
    u128 v58_adj_total_hi =
        checked_add_u128(c58.total_returned_vec_bound_hi_q60, vec_l2_norm_q60_iv(mid_diff).hi);
    if (v58_adj_total_hi < total_bound_hi) {
      total_bound_hi = v58_adj_total_hi;
    }
  }
  bool certified = (!budget_exhausted) && (total_bound_hi <= tau_budget_lo);

  out_snap.pages_remaining = unopened_cnt;
  out_snap.certified = certified;
  out_snap.yhat_mid_norm_lo_q60 = yhat_norm_lo;
  out_snap.tau_budget_lo_q60 = tau_budget_lo;
  out_snap.eps_yhat_hi_q60 = eps_yhat_hi;
  out_snap.eps_quant_hi_q60 = global_eps_quant_hi_q60;
  out_snap.total_bound_hi_q60 = total_bound_hi;
  out_snap.yhat_midpoint_q60 = std::move(yhat_mid);

  out_ranked_unopened.clear();
  if (certified || unopened_cnt == 0U) {
    return;
  }

  // Step 5: Rank unopened physical pages by exact marginal bound contribution
  static constexpr u128 kInfPriorityBase = (static_cast<u128>(1) << 116);
  std::vector<u128> phys_score_q60(phys_pages.size(), 0U);
  for (size_t g = 0; g < flat_sub_pages.size(); ++g) {
    const PreprocessedPageV58& pg = *flat_sub_pages[g];
    if (pg.n_tokens == 1U) continue;
    uint32_t p_idx = sub_to_phys_idx[g];
    if (is_inf_G[g] != 0U) {
      u128 h_excess = (h_sh_vec[g] > 0) ? static_cast<u128>(h_sh_vec[g]) : 0U;
      u128 inf_sc = kInfPriorityBase + (h_excess >> 8) + (dr_hi[g] >> 4);
      if (inf_sc > phys_score_q60[p_idx]) phys_score_q60[p_idx] = inf_sc;
    } else {
      u128 ex = (dr_hi[g] > tau_eff) ? (dr_hi[g] - tau_eff) : 0U;
      u128 marginal_lhs = checked_add_u128(M_scalar_hi[g], mul_q60_up(G_hi[g], ex));
      u128 total_num_c = checked_add_u128(M_scalar_hi[g], mul_q60_up(G_hi[g], dr_hi[g]));
      u128 rank_metric = checked_add_u128(marginal_lhs, total_num_c >> 2);
      if (phys_score_q60[p_idx] < kInfPriorityBase) {
        phys_score_q60[p_idx] = checked_add_u128(phys_score_q60[p_idx], rank_metric);
      }
    }
  }

  for (uint32_t p = 0U; p < static_cast<uint32_t>(phys_pages.size()); ++p) {
    if (page_is_open[p] == 0U) {
      out_ranked_unopened.push_back({phys_score_q60[p], p});
    }
  }
  std::sort(out_ranked_unopened.begin(), out_ranked_unopened.end(),
            [](const auto& a, const auto& b) {
              return (a.first != b.first) ? (a.first > b.first) : (a.second < b.second);
            });
}

// Progressive Reopening Driver:
// Evaluates k_open = 0, and if uncertified, opens unopened physical pages according to batch schedule
// (1 at a time up to k=2, then batch steps up to max_open_pages, or exact 1-by-1 up to max_open_pages
// when max_open_pages <= 8) so we record exact snapshots at every k_open = 0, 1, 2, ..., stopping_k!
inline ProgressiveReopenResultV59 certify_with_progressive_reopen_v59(
    const CausalRetentionLayoutV59& layout,
    const std::vector<SignedQ60Iv>& query_x_q60,
    const std::vector<RetainedTokenQ60>& base_sink_and_recent_tokens,
    const std::vector<PhysicalKvPageBundleV59>& phys_pages,
    const std::vector<uint64_t>& expected_phys_epochs,
    u128 eps_quant_hi_q60,
    const ProgressiveEvalConfigV59& cfg) {
  validate_causal_retention_layout_v59(layout);
  require_v59(phys_pages.size() == layout.num_phys_pages,
              "certify_with_progressive_reopen_v59: phys_pages count != layout.num_phys_pages");
  require_v59(base_sink_and_recent_tokens.size() ==
                  static_cast<size_t>(layout.w_sink) + static_cast<size_t>(layout.w_recent),
              "certify_with_progressive_reopen_v59: base retained size != w_sink + w_recent");

  for (uint32_t p = 0U; p < layout.num_phys_pages; ++p) {
    require_v59(phys_pages[p].n_tokens == layout.page_size,
                "certify_with_progressive_reopen_v59: physical page n_tokens != layout.page_size");
    require_v59(phys_pages[p].start_token_idx == layout.w_sink + p * layout.page_size,
                "certify_with_progressive_reopen_v59: physical page start_token_idx non-contiguous");
  }

  const uint32_t cap_open = std::min(cfg.max_open_pages, layout.num_phys_pages);
  std::vector<RetainedTokenQ60> active_retained = base_sink_and_recent_tokens;
  std::vector<uint8_t> page_is_open(layout.num_phys_pages, 0U);

  ProgressiveReopenResultV59 res;
  res.total_phys_pages = layout.num_phys_pages;

  uint32_t k_cur = 0U;
  while (true) {
    // Fail-closed token conservation invariant check on EVERY iteration!
    uint64_t unopened_toks = 0ULL;
    for (uint32_t p = 0U; p < layout.num_phys_pages; ++p) {
      if (page_is_open[p] == 0U) unopened_toks += phys_pages[p].n_tokens;
    }
    require_v59(active_retained.size() + unopened_toks == layout.total_seq_len,
                "Progressive reopen token-conservation invariant violated");

    ReopenStepSnapshotV59 snap;
    snap.k_open = k_cur;
    std::vector<std::pair<u128, uint32_t>> ranked;
    const auto tk_start = std::chrono::steady_clock::now();
    if (cfg.use_tier1_value_cold_int8_key_sketch) {
      eval_tier1_value_cold_step_and_rank_v59(
          query_x_q60, active_retained, phys_pages, page_is_open, expected_phys_epochs,
          eps_quant_hi_q60, cfg, snap, ranked);
    } else {
      eval_step_and_rank_unopened_pages_v59(
          query_x_q60, active_retained, phys_pages, page_is_open, expected_phys_epochs,
          eps_quant_hi_q60, cfg, snap, ranked);
    }
    if (k_cur == 0U) {
      res.k0_step_eval_us =
          std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - tk_start).count();
    }
    res.step_snapshots.push_back(snap);

    if (snap.certified) {
      res.certified_within_budget = true;
      res.stopping_k_open = k_cur;
      res.unread_phys_pages_skipped = layout.num_phys_pages - k_cur;
      res.final_yhat_midpoint_q60 = snap.yhat_midpoint_q60;
      res.final_yhat_norm_lo_q60 = snap.yhat_mid_norm_lo_q60;
      res.final_tau_budget_lo_q60 = snap.tau_budget_lo_q60;
      res.final_total_bound_hi_q60 = snap.total_bound_hi_q60;
      res.final_eps_quant_hi_q60 = eps_quant_hi_q60;
      return res;
    }

    if (k_cur >= cap_open || ranked.empty()) {
      res.certified_within_budget = false;
      res.stopping_k_open = k_cur;
      res.unread_phys_pages_skipped = 0U;  // Honest accounting: uncertified head must read full dense KV!
      res.final_yhat_midpoint_q60 = snap.yhat_midpoint_q60;
      res.final_yhat_norm_lo_q60 = snap.yhat_mid_norm_lo_q60;
      res.final_tau_budget_lo_q60 = snap.tau_budget_lo_q60;
      res.final_total_bound_hi_q60 = snap.total_bound_hi_q60;
      res.final_eps_quant_hi_q60 = eps_quant_hi_q60;
      return res;
    }

    // Choose batch step: 1-by-1 up to k=4 so k in {0, 1, 2, 3, 4} are all exact, then geometric 2x!
    uint32_t next_k = (k_cur < 4U) ? (k_cur + 1U) : std::min(cap_open, k_cur * 2U);
    uint32_t to_open = std::min<uint32_t>(next_k - k_cur, static_cast<uint32_t>(ranked.size()));
    for (uint32_t idx = 0U; idx < to_open; ++idx) {
      uint32_t pid = ranked[idx].second;
      require_v59(page_is_open[pid] == 0U, "Duplicate page reopen rejected fail-closed");
      page_is_open[pid] = 1U;
      res.opened_phys_page_ids.push_back(phys_pages[pid].phys_page_id);
      active_retained.insert(active_retained.end(),
                             phys_pages[pid].cold_tokens_q60.begin(),
                             phys_pages[pid].cold_tokens_q60.end());
      ++k_cur;
    }
  }
}

// ============================================================================
// 4. Grouped-Query Attention (GQA) Shared-Summary Streaming KV Cache
// ============================================================================
struct GqaStreamingKvHeadCacheV59 {
  uint32_t kv_head_id = 0U;
  uint32_t g_gqa = 1U;          // n_q_heads / n_kv_heads (e.g., 3 for SmolLM2-135M, 1 for GPT-2)
  uint32_t d_k = 64U;
  uint32_t d_v = 64U;
  uint32_t w_sink = 4U;
  uint32_t page_size = 32U;
  uint32_t w_recent_target = 28U;
  bool use_peel1 = true;
  bool use_rank1_stretch = true;
  bool tier1_value_cold_only = false;
  uint64_t next_epoch_tag = 100ULL;

  std::vector<RetainedTokenQ60> sink_tokens_q60;
  std::vector<PhysicalKvPageBundleV59> sealed_pages;
  std::vector<uint64_t> expected_epochs;
  std::vector<RetainedTokenQ60> recent_tokens_q60;

  // Quantization perturbation caps across all tokens (sink + pages + recent)
  u128 global_eps_k_hi_q60 = 0U;
  u128 global_eps_v_hi_q60 = 0U;
  u128 global_max_v_tilde_norm_hi_q60 = 0U;
  u128 global_anchor_radius_v_tilde_hi_q60 = 0U;

  uint32_t current_seq_len() const {
    return static_cast<uint32_t>(sink_tokens_q60.size()) +
           static_cast<uint32_t>(sealed_pages.size()) * page_size +
           static_cast<uint32_t>(recent_tokens_q60.size());
  }

  void refresh_global_value_anchor_radius() {
    // Use token-0 sink value (or 0 if empty) as O(1)-stored anchor vector, OR simple global box center!
    std::vector<SignedQ60Iv> vmin(d_v, {kMaxSafeCoordSentinel(), -kMaxSafeCoordSentinel()});
    std::vector<SignedQ60Iv> vmax(d_v, {-kMaxSafeCoordSentinel(), kMaxSafeCoordSentinel()});
    bool any = false;
    auto scan_tok = [&](const RetainedTokenQ60& t) {
      u128 vn = vec_l2_norm_q60_iv(t.v_q60).hi;
      if (vn > global_max_v_tilde_norm_hi_q60) global_max_v_tilde_norm_hi_q60 = vn;
      for (uint32_t s = 0U; s < d_v; ++s) {
        if (!any || t.v_q60[s].lo < vmin[s].lo) vmin[s].lo = t.v_q60[s].lo;
        if (!any || t.v_q60[s].hi > vmax[s].hi) vmax[s].hi = t.v_q60[s].hi;
      }
      any = true;
    };
    for (const auto& t : sink_tokens_q60) scan_tok(t);
    for (const auto& pg : sealed_pages) {
      if (pg.max_tok_v_tilde_norm_hi_q60 > global_max_v_tilde_norm_hi_q60) {
        global_max_v_tilde_norm_hi_q60 = pg.max_tok_v_tilde_norm_hi_q60;
      }
      for (const auto& t : pg.cold_tokens_q60) scan_tok(t);
    }
    for (const auto& t : recent_tokens_q60) scan_tok(t);
    if (!any) {
      global_anchor_radius_v_tilde_hi_q60 = 0U;
      return;
    }
    std::vector<SignedQ60Iv> half_span(d_v);
    for (uint32_t s = 0U; s < d_v; ++s) {
      i128 mid = floor_shr_i128(checked_add_i128(vmin[s].lo, vmax[s].hi), 1U);
      u128 rad = std::max(abs_i128_to_u128(checked_sub_i128(mid, vmin[s].lo)),
                          abs_i128_to_u128(checked_sub_i128(vmax[s].hi, mid)));
      half_span[s] = {0, static_cast<i128>(rad)};
    }
    global_anchor_radius_v_tilde_hi_q60 =
        std::min(global_max_v_tilde_norm_hi_q60, vec_l2_norm_q60_iv(half_span).hi);
  }

  static constexpr i128 kMaxSafeCoordSentinel() {
    return (static_cast<i128>(1) << 90);
  }

  // Appends one new autoregressive token to recent_tokens_q60; if recent_tokens_q60 reaches
  // w_recent_target + page_size, seals the oldest page_size recent tokens into a brand-new
  // preprocessed KV page with monotonically advancing cache_epoch_tag!
  bool append_streaming_token(
      const RetainedTokenQ60& tok,
      u128 tok_eps_k_hi_q60 = 0U,
      u128 tok_eps_v_hi_q60 = 0U) {
    require_v59(tok.k_q60.size() == d_k && tok.v_q60.size() == d_v,
                "append_streaming_token: dimension mismatch");
    if (tok_eps_k_hi_q60 > global_eps_k_hi_q60) global_eps_k_hi_q60 = tok_eps_k_hi_q60;
    if (tok_eps_v_hi_q60 > global_eps_v_hi_q60) global_eps_v_hi_q60 = tok_eps_v_hi_q60;
    u128 vn = vec_l2_norm_q60_iv(tok.v_q60).hi;
    if (vn > global_max_v_tilde_norm_hi_q60) global_max_v_tilde_norm_hi_q60 = vn;

    if (sink_tokens_q60.size() < w_sink) {
      sink_tokens_q60.push_back(tok);
      return false;
    }
    recent_tokens_q60.push_back(tok);
    if (recent_tokens_q60.size() >= static_cast<size_t>(w_recent_target) + page_size) {
      // Seal oldest page_size tokens of recent_tokens_q60 into a new PhysicalKvPageBundleV59!
      std::vector<SignedQ60Iv> k_flat;
      std::vector<SignedQ60Iv> v_flat;
      k_flat.reserve(static_cast<size_t>(page_size) * d_k);
      v_flat.reserve(static_cast<size_t>(page_size) * d_v);
      for (uint32_t i = 0U; i < page_size; ++i) {
        k_flat.insert(k_flat.end(),
                      recent_tokens_q60[i].k_q60.begin(),
                      recent_tokens_q60[i].k_q60.end());
        v_flat.insert(v_flat.end(),
                      recent_tokens_q60[i].v_q60.begin(),
                      recent_tokens_q60[i].v_q60.end());
      }
      uint32_t new_pid = static_cast<uint32_t>(sealed_pages.size());
      uint32_t start_idx = w_sink + new_pid * page_size;
      uint64_t ep = next_epoch_tag++;
      PhysicalKvPageBundleV59 bundle = build_physical_kv_page_bundle_v59(
          new_pid, start_idx, page_size, d_k, d_v, k_flat, v_flat,
          use_peel1, use_rank1_stretch, ep, global_eps_k_hi_q60, global_eps_v_hi_q60, tier1_value_cold_only);
      sealed_pages.push_back(std::move(bundle));
      expected_epochs.push_back(ep);
      recent_tokens_q60.erase(recent_tokens_q60.begin(),
                              recent_tokens_q60.begin() + static_cast<ptrdiff_t>(page_size));
      return true;
    }
    return false;
  }

  ProgressiveReopenResultV59 evaluate_gqa_query_head(
      uint32_t gqa_local_q_idx,
      const std::vector<SignedQ60Iv>& query_x_q60,
      const ProgressiveEvalConfigV59& cfg) const {
    require_v59(gqa_local_q_idx < g_gqa, "GQA local query head index >= g_gqa");
    require_v59(query_x_q60.size() == d_k, "GQA query dimension mismatch");
    const uint32_t T = current_seq_len();
    CausalRetentionLayoutV59 layout;
    layout.total_seq_len = T;
    layout.query_pos = T - 1U;
    layout.w_sink = static_cast<uint32_t>(sink_tokens_q60.size());
    layout.page_size = page_size;
    layout.num_phys_pages = static_cast<uint32_t>(sealed_pages.size());
    layout.w_recent = static_cast<uint32_t>(recent_tokens_q60.size());

    std::vector<RetainedTokenQ60> base_ret;
    base_ret.reserve(sink_tokens_q60.size() + recent_tokens_q60.size());
    base_ret.insert(base_ret.end(), sink_tokens_q60.begin(), sink_tokens_q60.end());
    base_ret.insert(base_ret.end(), recent_tokens_q60.begin(), recent_tokens_q60.end());

    u128 x_norm_hi = vec_l2_norm_q60_iv(query_x_q60).hi;
    KvQuantPerturbationBoundQ60 qb = certify_kv_quant_reserve_q60(
        global_eps_k_hi_q60,
        global_eps_v_hi_q60,
        (global_anchor_radius_v_tilde_hi_q60 > 0U)
            ? global_anchor_radius_v_tilde_hi_q60
            : global_max_v_tilde_norm_hi_q60,
        global_max_v_tilde_norm_hi_q60,
        x_norm_hi);
    u128 eps_quant = cfg.use_sharp_centered_quant_reserve
                         ? qb.sharp_centered_reserve_hi_q60
                         : qb.constellation_note_reserve_hi_q60;

    return certify_with_progressive_reopen_v59(
        layout, query_x_q60, base_ret, sealed_pages, expected_epochs, eps_quant, cfg);
  }
};

// ============================================================================
// 5. GQA Amortization Accounting Helper (Charging Failed Gates Full Fallback!)
// ============================================================================
struct GqaAmortizationMetricsV59 {
  double prep_per_kv_head_us = 0.0;
  double avg_gate_and_reopen_per_qhead_us = 0.0;
  double avg_dense_per_qhead_us = 0.0;
  double avg_charged_eval_per_qhead_us = 0.0;  // certified ? gate_reopen_us : (gate_reopen_us + dense_us)
  double net_saved_per_qhead_step_us = 0.0;    // dense_us - charged_eval_us
  double net_saved_per_kv_group_step_us = 0.0; // g_gqa * net_saved_per_qhead_step_us
  bool amortizes = false;
  double break_even_decode_steps = -1.0;       // prep_per_kv_head_us / (g_gqa * net_saved_per_qhead_step_us)
};

inline GqaAmortizationMetricsV59 compute_honest_gqa_amortization_v59(
    uint32_t n_q_heads,
    uint32_t n_kv_heads,
    double prep_per_kv_head_us,
    double avg_gate_and_reopen_per_qhead_us,
    double avg_dense_per_qhead_us,
    double certified_fraction) {
  require_v59(n_kv_heads >= 1U && n_q_heads >= n_kv_heads && (n_q_heads % n_kv_heads) == 0U,
              "compute_honest_gqa_amortization_v59: n_q_heads must be an exact multiple of n_kv_heads");
  require_v59(certified_fraction >= 0.0 && certified_fraction <= 1.0,
              "compute_honest_gqa_amortization_v59: certified_fraction outside [0, 1]");
  const uint32_t g_gqa = n_q_heads / n_kv_heads;
  GqaAmortizationMetricsV59 m;
  m.prep_per_kv_head_us = prep_per_kv_head_us;
  m.avg_gate_and_reopen_per_qhead_us = avg_gate_and_reopen_per_qhead_us;
  m.avg_dense_per_qhead_us = avg_dense_per_qhead_us;
  // Uncertified heads pay FULL gate + reopen + dense fallback latency!
  m.avg_charged_eval_per_qhead_us =
      avg_gate_and_reopen_per_qhead_us + (1.0 - certified_fraction) * avg_dense_per_qhead_us;
  m.net_saved_per_qhead_step_us = avg_dense_per_qhead_us - m.avg_charged_eval_per_qhead_us;
  m.net_saved_per_kv_group_step_us = static_cast<double>(g_gqa) * m.net_saved_per_qhead_step_us;
  if (m.net_saved_per_kv_group_step_us > 1e-9) {
    m.amortizes = true;
    m.break_even_decode_steps = prep_per_kv_head_us / m.net_saved_per_kv_group_step_us;
  } else {
    m.amortizes = false;
    m.break_even_decode_steps = -1.0;
  }
  return m;
}

// ============================================================================
// 6. 20 Wave 133 Named Fail-Closed Negative Controls (NC_W133_01..NC_W133_20)
// ============================================================================
struct NegativeControlVerdictV59 {
  std::string id;
  bool rejected_fail_closed = false;
};

inline std::vector<NegativeControlVerdictV59> run_all_20_w133_negative_controls() {
  std::vector<NegativeControlVerdictV59> out;
  out.reserve(20U);

  auto expect_throw = [&](const char* id, auto&& fn) {
    bool caught = false;
    try {
      fn();
    } catch (const V59CertError&) {
      caught = true;
    } catch (const V58CertError&) {
      caught = true;
    }
    require_v59_str(caught, std::string("Wave 133 negative control failed to throw: ") + id);
    out.push_back({id, true});
  };

  auto expect_false_cert = [&](const char* id, bool condition_rejected) {
    require_v59_str(condition_rejected,
                    std::string("Wave 133 negative control failed to reject: ") + id);
    out.push_back({id, true});
  };

  // Build a canonical 12-token miniature KV fixture (w_sink=2, 2 pages of 4 tokens, w_recent=2 -> T=12, d=2)
  auto make_tok = [](int64_t k0, int64_t k1, int64_t v0, int64_t v1) -> RetainedTokenQ60 {
    return {{rational_to_q60_iv(k0, 1), rational_to_q60_iv(k1, 1)},
            {rational_to_q60_iv(v0, 1), rational_to_q60_iv(v1, 1)}};
  };
  auto make_demo_bundle = [&](uint32_t pid, uint32_t start_idx, uint64_t ep, int64_t v_spread) {
    std::vector<SignedQ60Iv> kf(8), vf(8);
    for (uint32_t i = 0U; i < 4U; ++i) {
      int64_t sgn = (i % 2U == 0U) ? 1 : -1;
      kf[i * 2U + 0U] = rational_to_q60_iv(sgn * static_cast<int64_t>(i + 1U), 4);
      kf[i * 2U + 1U] = rational_to_q60_iv(-sgn, 4);
      vf[i * 2U + 0U] = rational_to_q60_iv(sgn * v_spread, 1);
      vf[i * 2U + 1U] = rational_to_q60_iv(1, 1);
    }
    return build_physical_kv_page_bundle_v59(pid, start_idx, 4U, 2U, 2U, kf, vf, true, true, ep);
  };

  // NC_W133_01: Token accounting gap (dropped middle tokens: 2 + 2*4 + 1 = 11 != 12)
  expect_throw("NC_W133_01_TokenAccountingGapRejected", [&]() {
    CausalRetentionLayoutV59 L{12U, 11U, 2U, 4U, 2U, 1U};
    validate_causal_retention_layout_v59(L);
  });

  // NC_W133_02: Sink + Recent overlap double-counting (6 + 2*4 + 6 = 20 != 12)
  expect_throw("NC_W133_02_SinkRecentOverlapDoubleCountRejected", [&]() {
    CausalRetentionLayoutV59 L{12U, 11U, 6U, 4U, 2U, 6U};
    validate_causal_retention_layout_v59(L);
  });

  // NC_W133_03: Causal future token leakage (total_seq_len - 1 > query_pos)
  expect_throw("NC_W133_03_CausalFutureTokenLeakageRejected", [&]() {
    CausalRetentionLayoutV59 L{12U, 10U, 2U, 4U, 2U, 2U};
    validate_causal_retention_layout_v59(L);
  });

  // NC_W133_04: GQA head ratio non-divisible (9 query heads / 4 KV heads)
  expect_throw("NC_W133_04_GqaHeadRatioNonDivisibleRejected", [&]() {
    (void)compute_honest_gqa_amortization_v59(9U, 4U, 500.0, 20.0, 80.0, 0.9);
  });

  // NC_W133_05: GQA cross-head shared KV summary epoch desync rejected fail-closed
  expect_throw("NC_W133_05_GqaCrossHeadEpochDesyncRejected", [&]() {
    CausalRetentionLayoutV59 L{12U, 11U, 2U, 4U, 2U, 2U};
    std::vector<RetainedTokenQ60> ret(4, make_tok(1, 0, 2, 0));
    std::vector<PhysicalKvPageBundleV59> pgs = {
        make_demo_bundle(0U, 2U, 10ULL, 1),
        make_demo_bundle(1U, 6U, 11ULL, 1),
    };
    std::vector<SignedQ60Iv> q = {rational_to_q60_iv(1, 2), rational_to_q60_iv(0, 1)};
    ProgressiveEvalConfigV59 cfg;
    (void)certify_with_progressive_reopen_v59(L, q, ret, pgs, {10ULL, 99ULL}, 0U, cfg);
  });

  // NC_W133_06: Streaming page seal overwrites or fails to advance epoch tag rejected
  expect_throw("NC_W133_06_StreamingPageSealWithoutEpochAdvanceRejected", [&]() {
    GqaStreamingKvHeadCacheV59 cache;
    cache.g_gqa = 3U;
    cache.d_k = 2U;
    cache.d_v = 2U;
    cache.w_sink = 2U;
    cache.page_size = 4U;
    cache.w_recent_target = 2U;
    for (int i = 0; i < 8; ++i) {
      cache.append_streaming_token(make_tok(i, 1, 2, 1));
    }
    // Tamper sealed page epoch tag back to stale epoch
    cache.sealed_pages[0].cache_epoch_tag -= 1ULL;
    std::vector<SignedQ60Iv> q = {rational_to_q60_iv(1, 2), rational_to_q60_iv(1, 4)};
    ProgressiveEvalConfigV59 cfg;
    (void)cache.evaluate_gqa_query_head(0U, q, cfg);
  });

  // NC_W133_07: Upward ||yhat||_2_hi inflation trap vs downward ||yhat||_2_lo
  {
    // Construct yhat = (1, 0) in Q4.60, tau_rel = 1/10 -> downward budget floor(0.1 * 2^60).
    // A total error bound 1 ULP above floor(0.1 * 2^60) MUST fail closed under downward budget!
    std::vector<i128> yhat = {kOneQ60I, 0};
    ProgressiveEvalConfigV59 cfg;
    cfg.tol_mode = ToleranceModeV59::REL_SURROGATE;
    cfg.tau_param_lo_q60 = static_cast<u128>(rational_to_q60_iv(1, 10).lo);
    cfg.tau_param_hi_q60 = static_cast<u128>(rational_to_q60_iv(1, 10).hi);
    u128 n_lo = 0U, b_lo = 0U;
    compute_certified_tau_budget_lo_q60(yhat, cfg, n_lo, b_lo);
    u128 inflated_up = mul_q60_up(cfg.tau_param_hi_q60, n_lo + 2U);
    expect_false_cert("NC_W133_07_RelativeTauUpwardNormInflationTrap",
                      (b_lo < inflated_up) && !(inflated_up <= b_lo));
  }

  // NC_W133_08: Zero surrogate norm ||yhat||_2 == 0 under relative tolerance fails closed!
  {
    CausalRetentionLayoutV59 L{6U, 5U, 1U, 4U, 1U, 1U};
    std::vector<RetainedTokenQ60> ret = {make_tok(0, 0, 0, 0), make_tok(0, 0, 0, 0)};
    // Balanced zero-mean values (+4, -4, +4, -4) -> yhat == (0, 0), but true output != 0!
    std::vector<SignedQ60Iv> kf(8), vf(8);
    for (uint32_t i = 0U; i < 4U; ++i) {
      int64_t s = (i % 2U == 0U) ? 1 : -1;
      kf[i * 2U] = rational_to_q60_iv(s, 1);
      kf[i * 2U + 1U] = rational_to_q60_iv(0, 1);
      vf[i * 2U] = rational_to_q60_iv(4 * s, 1);
      vf[i * 2U + 1U] = rational_to_q60_iv(0, 1);
    }
    auto pg = build_physical_kv_page_bundle_v59(0U, 1U, 4U, 2U, 2U, kf, vf, false, false, 5ULL);
    ProgressiveEvalConfigV59 cfg;
    cfg.tol_mode = ToleranceModeV59::REL_SURROGATE;
    cfg.max_open_pages = 0U;
    std::vector<SignedQ60Iv> q = {rational_to_q60_iv(1, 1), rational_to_q60_iv(0, 1)};
    auto r = certify_with_progressive_reopen_v59(L, q, ret, {pg}, {5ULL}, 0U, cfg);
    expect_false_cert("NC_W133_08_ZeroSurrogateNormRelativeTauFailsClosed",
                      (!r.certified_within_budget) && (r.final_tau_budget_lo_q60 == 0U));
  }

  // NC_W133_09: REL_TRUE_REVERSE_TRIANGLE rejects boundary error B = 0.19 * ||yhat||_2 at tau_rel = 0.20
  // because ||y_true||_2 could be as small as 0.81 * ||yhat||_2 -> 0.19 / 0.81 = 0.2346 > 0.20!
  {
    std::vector<i128> yhat = {10 * kOneQ60I, 0};  // ||yhat||_2 = 10
    ProgressiveEvalConfigV59 cfg_sur, cfg_true;
    cfg_sur.tol_mode = ToleranceModeV59::REL_SURROGATE;
    cfg_sur.tau_param_lo_q60 = static_cast<u128>(rational_to_q60_iv(1, 5).lo);  // 0.20
    cfg_sur.tau_param_hi_q60 = static_cast<u128>(rational_to_q60_iv(1, 5).hi);
    cfg_true = cfg_sur;
    cfg_true.tol_mode = ToleranceModeV59::REL_TRUE_REVERSE_TRIANGLE;
    u128 n1 = 0U, b_sur = 0U, n2 = 0U, b_true = 0U;
    compute_certified_tau_budget_lo_q60(yhat, cfg_sur, n1, b_sur);   // ~2.00
    compute_certified_tau_budget_lo_q60(yhat, cfg_true, n2, b_true); // ~10 * (0.2/1.2) = 1.6667
    u128 candidate_err = static_cast<u128>(rational_to_q60_iv(19, 10).lo);  // 1.90
    expect_false_cert("NC_W133_09_RelTrueWithoutReverseTriangleFactorTrap",
                      (candidate_err <= b_sur) && !(candidate_err <= b_true));
  }

  // NC_W133_10: Physical page non-contiguous start_token_idx / duplicate layout rejected
  expect_throw("NC_W133_10_ProgressiveReopenNonContiguousPageStartRejected", [&]() {
    CausalRetentionLayoutV59 L{12U, 11U, 2U, 4U, 2U, 2U};
    std::vector<RetainedTokenQ60> ret(4, make_tok(1, 0, 2, 0));
    std::vector<PhysicalKvPageBundleV59> pgs = {
        make_demo_bundle(0U, 2U, 10ULL, 1),
        make_demo_bundle(1U, 2U, 11ULL, 1),  // duplicate start_token_idx == 2!
    };
    std::vector<SignedQ60Iv> q = {rational_to_q60_iv(1, 2), rational_to_q60_iv(0, 1)};
    ProgressiveEvalConfigV59 cfg;
    (void)certify_with_progressive_reopen_v59(L, q, ret, pgs, {10ULL, 11ULL}, 0U, cfg);
  });

  // NC_W133_11: Base retained tokens size mismatching w_sink + w_recent (e.g. residual page left unremoved)
  expect_throw("NC_W133_11_ProgressiveReopenResidualPageLeftUnremovedRejected", [&]() {
    CausalRetentionLayoutV59 L{12U, 11U, 2U, 4U, 2U, 2U};
    std::vector<RetainedTokenQ60> ret(8, make_tok(1, 0, 2, 0));  // 8 != 2 + 2
    std::vector<PhysicalKvPageBundleV59> pgs = {
        make_demo_bundle(0U, 2U, 10ULL, 1),
        make_demo_bundle(1U, 6U, 11ULL, 1),
    };
    std::vector<SignedQ60Iv> q = {rational_to_q60_iv(1, 2), rational_to_q60_iv(0, 1)};
    ProgressiveEvalConfigV59 cfg;
    (void)certify_with_progressive_reopen_v59(L, q, ret, pgs, {10ULL, 11ULL}, 0U, cfg);
  });

  // NC_W133_12: Stale yhat / denominator verification — reopening a hot retrieval page MUST update yhat!
  {
    CausalRetentionLayoutV59 L{10U, 9U, 1U, 4U, 2U, 1U};
    std::vector<RetainedTokenQ60> ret = {make_tok(0, 0, 1, 0), make_tok(0, 0, 1, 0)};
    // Page 0 cold, Page 1 has one hot outlier key aligned with query (6, 0) & value (50, 0) vs others (-2, 0)
    auto pg0 = make_demo_bundle(0U, 1U, 21ULL, 1);
    std::vector<SignedQ60Iv> kf1 = {
        rational_to_q60_iv(6, 1), rational_to_q60_iv(0, 1),
        rational_to_q60_iv(-2, 1), rational_to_q60_iv(0, 1),
        rational_to_q60_iv(-2, 1), rational_to_q60_iv(0, 1),
        rational_to_q60_iv(-2, 1), rational_to_q60_iv(0, 1),
    };
    std::vector<SignedQ60Iv> vf1 = {
        rational_to_q60_iv(50, 1), rational_to_q60_iv(0, 1),
        rational_to_q60_iv(0, 1), rational_to_q60_iv(0, 1),
        rational_to_q60_iv(0, 1), rational_to_q60_iv(0, 1),
        rational_to_q60_iv(0, 1), rational_to_q60_iv(0, 1),
    };
    auto pg1 = build_physical_kv_page_bundle_v59(1U, 5U, 4U, 2U, 2U, kf1, vf1, false, true, 22ULL);
    std::vector<SignedQ60Iv> q = {rational_to_q60_iv(1, 1), rational_to_q60_iv(0, 1)};
    ProgressiveEvalConfigV59 cfg;
    cfg.tol_mode = ToleranceModeV59::REL_SURROGATE;
    cfg.max_open_pages = 2U;
    auto r = certify_with_progressive_reopen_v59(L, q, ret, {pg0, pg1}, {21ULL, 22ULL}, 0U, cfg);
    expect_false_cert("NC_W133_12_ProgressiveReopenHotRetrievalUpdatesSurrogate",
                      (!r.step_snapshots[0].certified) &&
                          r.certified_within_budget &&
                          (r.opened_phys_page_ids.front() == 1U) &&
                          (r.final_yhat_midpoint_q60[0] != r.step_snapshots[0].yhat_midpoint_q60[0]));
  }

  // NC_W133_13: Peel-1 sub-page token sum tamper (orphaned outlier sub-page) rejected fail-closed
  expect_throw("NC_W133_13_Peel1PartialSubpageCountMismatchRejected", [&]() {
    CausalRetentionLayoutV59 L{6U, 5U, 1U, 4U, 1U, 1U};
    std::vector<RetainedTokenQ60> ret = {make_tok(0, 0, 1, 0), make_tok(0, 0, 1, 0)};
    auto pg = make_demo_bundle(0U, 1U, 30ULL, 2);
    pg.n_tokens = 3U;  // Tampered physical token count != layout.page_size (4)
    std::vector<SignedQ60Iv> q = {rational_to_q60_iv(1, 2), rational_to_q60_iv(0, 1)};
    ProgressiveEvalConfigV59 cfg;
    (void)certify_with_progressive_reopen_v59(L, q, ret, {pg}, {30ULL}, 0U, cfg);
  });

  // NC_W133_14: Skewed-prior softmax L1 quantization trap (q* = 1 / (e^eta + 1), eta = 0.50, V = (+10, -10)):
  // Uniform-prior formula V * tanh(0.50) = 4.62117157 UNDERESTIMATES true skewed-prior shift
  // 2 * V * tanh(0.25) = 4.898373248! Verify certify_kv_quant_reserve_q60 rejects 4.62117 and encloses 4.898373248!
  {
    u128 eps_k = static_cast<u128>(rational_to_q60_iv(1, 2).hi);   // eta = 0.50
    u128 v_rad = static_cast<u128>(rational_to_q60_iv(10, 1).hi);  // R_v = 10
    u128 x_n = kOneQ60U;
    auto qb = certify_kv_quant_reserve_q60(eps_k, 0U, v_rad, v_rad, x_n);
    double uniform_prior_false_bnd = 4.621171572600098;   // 10 * tanh(0.50) -> UNSOUND!
    double skewed_prior_true_shift = 4.898373248074182;   // 20 * tanh(0.25) -> TRUE SUPREMUM!
    double cert_shift = q60_to_f64_approx(qb.sharp_centered_reserve_hi_q60);
    expect_false_cert("NC_W133_14_SkewedPriorSoftmaxQuantLogitTrap",
                      (uniform_prior_false_bnd < skewed_prior_true_shift) &&
                          (cert_shift >= skewed_prior_true_shift) &&
                          (cert_shift < skewed_prior_true_shift + 1e-12));
  }

  // NC_W133_15: Non-finite float32 in BF16 quantizer rejected fail-closed
  expect_throw("NC_W133_15_NonFiniteBf16InputRejected", [&]() {
    uint32_t nan_bits = 0x7FC00001U;
    float nan_f = 0.0f;
    std::memcpy(&nan_f, &nan_bits, sizeof(nan_f));
    (void)round_f32_to_bf16_rne(nan_f);
  });

  // NC_W133_16: Non-finite float32 in symmetric INT8 quantizer rejected fail-closed
  expect_throw("NC_W133_16_NonFiniteInt8InputRejected", [&]() {
    uint32_t inf_bits = 0x7F800000U;
    float inf_f = 0.0f;
    std::memcpy(&inf_f, &inf_bits, sizeof(inf_f));
    std::vector<float> dq;
    double sc = 0.0;
    quantize_block_sym_int8(&inf_f, 1U, dq, sc);
  });

  // NC_W133_17: GQA local query index >= g_gqa rejected fail-closed
  expect_throw("NC_W133_17_GqaLocalQueryHeadOutOfBoundsRejected", [&]() {
    GqaStreamingKvHeadCacheV59 cache;
    cache.g_gqa = 3U;
    cache.d_k = 2U;
    cache.d_v = 2U;
    cache.append_streaming_token(make_tok(1, 0, 1, 0));
    std::vector<SignedQ60Iv> q = {rational_to_q60_iv(1, 1), rational_to_q60_iv(0, 1)};
    ProgressiveEvalConfigV59 cfg;
    (void)cache.evaluate_gqa_query_head(3U, q, cfg);  // valid: 0, 1, 2
  });

  // NC_W133_18: GQA query dimension d_k mismatching KV cache d_k rejected fail-closed
  expect_throw("NC_W133_18_DimensionMismatchAcrossGqaQueryAndKvRejected", [&]() {
    GqaStreamingKvHeadCacheV59 cache;
    cache.g_gqa = 3U;
    cache.d_k = 2U;
    cache.d_v = 2U;
    cache.append_streaming_token(make_tok(1, 0, 1, 0));
    std::vector<SignedQ60Iv> q = {rational_to_q60_iv(1, 1)};  // len 1 != 2
    ProgressiveEvalConfigV59 cfg;
    (void)cache.evaluate_gqa_query_head(0U, q, cfg);
  });

  // NC_W133_19: Zero or inverted tau_param interval rejected fail-closed
  expect_throw("NC_W133_19_NegativeOrZeroRelativeTauRejected", [&]() {
    std::vector<i128> yhat = {kOneQ60I, 0};
    ProgressiveEvalConfigV59 cfg;
    cfg.tau_param_lo_q60 = 0U;
    u128 n_lo = 0U, b_lo = 0U;
    compute_certified_tau_budget_lo_q60(yhat, cfg, n_lo, b_lo);
  });

  // NC_W133_20: Uncertified head claiming skipped-page savings rejected (must pay full dense fallback!)
  {
    // certified_fraction = 0.10, gate = 25 us, dense = 100 us -> charged = 25 + 0.90 * 100 = 115 us > 100 us!
    auto m = compute_honest_gqa_amortization_v59(9U, 3U, 600.0, 25.0, 100.0, 0.10);
    CausalRetentionLayoutV59 L{6U, 5U, 1U, 4U, 1U, 1U};
    std::vector<RetainedTokenQ60> ret = {make_tok(0, 0, 1, 0), make_tok(0, 0, 1, 0)};
    auto pg = make_demo_bundle(0U, 1U, 40ULL, 30);
    ProgressiveEvalConfigV59 cfg;
    cfg.max_open_pages = 0U;
    std::vector<SignedQ60Iv> q = {rational_to_q60_iv(2, 1), rational_to_q60_iv(0, 1)};
    auto r = certify_with_progressive_reopen_v59(L, q, ret, {pg}, {40ULL}, 0U, cfg);
    expect_false_cert("NC_W133_20_UncertifiedHeadClaimingSkipSavingsRejected",
                      (!m.amortizes) && (m.break_even_decode_steps < 0.0) &&
                          (!r.certified_within_budget) && (r.unread_phys_pages_skipped == 0U));
  }

  return out;
}

}  // namespace qforge_w133_v59

#endif  // QFORGE_W133_V59_ZERO_LIBM_REAL_LLM_KV_TRACE_HARNESS_HPP_
