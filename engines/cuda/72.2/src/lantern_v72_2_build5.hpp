// ============================================================================
// lantern_v72_2_build5.hpp — Cobalt V72.2 / Feature E Build 5 Public Router
//
// Read-only include of Cobalt V72's `lantern_v72_io.hpp` (untouched!).
// Unifies:
//   - Upgrade 5A: Compensated Dot2 + double-double common-shift subtraction
//   - Upgrade 5B: Scaled-exponent fast_exp_lo + scaled w*V accumulation
//   - Upgrade 5C: End-to-end C2 omitted-page skipping on cold pages (skipping
//                 disk pread + bitplane decode for certified-omitted pages!)
//   - Fail-closed escalation to full active set + 42-word KulischWideB5!
// ============================================================================
#pragma once

#include "feature_e_build5_engine.hpp"
#include "lantern_v72_io.hpp"

#include <chrono>
#include <cstring>
#include <numeric>
#include <vector>

namespace qforge_v72_2_b5 {

struct CobaltV722ConfigB5 {
  DeliveryFormatB5 delivery_format = DeliveryFormatB5::kFP64;
  bool enable_selective_refinement = true;
  bool enable_c2_page_skipping = false;
  C2PivotModeB5 c2_mode = C2PivotModeB5::kM4d_RegMed4;
  double tau_rel = 0.10;
  double c2_budget_frac = 0.65;  // fraction of 1/11 budget allocated to C2 page skipping
  u32 v72_flags = qforge_v72::V72_DEFAULT_FLAGS;
  u32 repair_mask = B5_ALL_FEATURES;
};

struct CobaltV722ResultB5 {
  bool ok = false;
  RouteStatusB5 status = RouteStatusB5::kDeclinedUncertified;
  CertBudgetB5 budget{};
  double h_pre[64]{};
  double z_deliv[64]{};
  u32 attempts = 0U;
  u32 total_cold_pages = 0U;
  u32 pages_skipped = 0U;
  u32 pages_decoded = 0U;
  u64 bytes_avoided = 0ULL;
  bool used_c2_skip_fast_path = false;
  bool used_verified_refinement = false;
  i64 elapsed_ns = 0LL;
  const char* reason = "uninitialized";
};

// Decode a single cold V page losslessly from store.fd with CRC32 verification
inline bool decode_cold_v_page_b5(
    const qforge_v72::V72DiskStore& store,
    int p,
    u32 v72_flags,
    double* dst_8192) noexcept {
  using namespace qforge_w142_v71;
  const V71PageMeta& pm = store.pages[static_cast<size_t>(p)];
  std::vector<u8> raw_page;
  std::vector<u16> codes(8192U, 0U);
  for (int s = 1; s <= 5; ++s) {
    if (s == 5 && pm.has_exc) continue;
    const size_t idx = static_cast<size_t>(2 + p * 7 + s);
    const size_t ln = store.pkt_len[idx];
    if (ln == 0U) continue;
    const size_t off = store.pkt_offset[idx];
    raw_page.resize(ln);
    if (::pread(store.fd, raw_page.data(), ln, static_cast<off_t>(off)) != static_cast<ssize_t>(ln)) return false;
    if (crc32_v71(raw_page.data(), ln, v72_flags) != pm.crc[s]) return false;
    if (!unpack_msb_bitplanes_v71(raw_page.data(), ln, kProgLevelsBitsV71[s - 1], kProgLevelsBitsV71[s],
                                  codes.data(), v72_flags)) {
      return false;
    }
  }
  decode_value_page_scalar_v71(codes.data(), 16, pm.mean, pm.top, pm.lut,
                               pm.has_exc, pm.exc, pm.n_exc, dst_8192);
  return true;
}

inline CobaltV722ResultB5 route_cobalt_v72_2_build5(
    const qforge_v72::V72DiskStore& store,
    const float Q_f32[64],
    const CobaltV722ConfigB5& cfg = {}) noexcept {
  using namespace qforge_w142_v71;
  using namespace qforge_v72;

  const auto t0 = std::chrono::steady_clock::now();
  CobaltV722ResultB5 out{};
  if (Q_f32 == nullptr || !is_finite_f64_b5(cfg.tau_rel) || !(cfg.tau_rel > 0.0 && cfg.tau_rel < 1.0)) {
    out.status = RouteStatusB5::kInvalidInput;
    out.reason = "invalid_config_or_query";
    return out;
  }
  double qd[64]{};
  for (int c = 0; c < 64; ++c) {
    if (!is_finite_f32(Q_f32[c])) {
      out.status = RouteStatusB5::kInvalidInput;
      out.reason = "nonfinite_query";
      return out;
    }
    qd[c] = static_cast<double>(Q_f32[c]);
  }

  const int T = store.T;
  const int P = store.cold_pages;
  const int sink = store.sink_toks;
  const int hot_toks = store.hot_toks;
  const int tail_toks = hot_toks - sink;
  out.total_cold_pages = static_cast<u32>(P);

  // Load exact BF16 keys from DRAM & hot sink/tail values (never hits disk yet!)
  std::vector<double> k_all(static_cast<size_t>(T) * 64U, 0.0);
  for (int i = 0; i < T * 64; ++i) {
    k_all[static_cast<size_t>(i)] = static_cast<double>(bf16_to_f32(store.dense_k_dram[static_cast<size_t>(i)]));
  }
  std::vector<double> v_all(static_cast<size_t>(T) * 64U, 0.0);
  for (int r = 0; r < sink; ++r) {
    for (int c = 0; c < 64; ++c) {
      v_all[static_cast<size_t>(r * 64 + c)] =
          static_cast<double>(bf16_to_f32(store.hot_v[static_cast<size_t>(r * 64 + c)]));
    }
  }
  for (int r = 0; r < tail_toks; ++r) {
    const int dst_t = sink + P * 128 + r;
    for (int c = 0; c < 64; ++c) {
      v_all[static_cast<size_t>(dst_t * 64 + c)] =
          static_cast<double>(bf16_to_f32(store.hot_v[static_cast<size_t>((sink + r) * 64 + c)]));
    }
  }

  std::vector<u8> page_decoded(static_cast<size_t>(P), 0U);
  auto ensure_page_decoded = [&](int p) noexcept -> bool {
    if (page_decoded[static_cast<size_t>(p)] != 0U) return true;
    if (!decode_cold_v_page_b5(store, p, cfg.v72_flags,
                               v_all.data() + static_cast<size_t>(sink + p * 128) * 64U)) {
      return false;
    }
    page_decoded[static_cast<size_t>(p)] = 1U;
    ++out.pages_decoded;
    return true;
  };

  // Optional Upgrade 5C: Attempt C2 Omitted-Page Fast Path BEFORE reading skipped cold V pages from disk!
  if (cfg.enable_c2_page_skipping && (cfg.repair_mask & B5_UPGRADE_C2_PAGE_SKIP_BUDGET) != 0U && P > 0) {
    std::vector<ScaledWeightRowB5> w_sc;
    std::vector<double> wc, wr;
    bool all_eq = false;
    if (compute_scaled_outward_softmax_weights_b5(
            T, qd, k_all.data(), 1.0, 0.0, 0.0, w_sc, wc, wr, all_eq, cfg.repair_mask)) {
      // Compute rigorous per-page C2 omission bound using page mean & residual norm metadata:
      // For any cold page p, exact page sum ||sum_{i in p} w_i V_i||_2 <= ||sum w_i mean_p||_2 + ||sum w_i (V_i - mean_p)||_2.
      // Using C2 with zero-mean page residual (or total page norm bound r_p = max_i ||V_i - c_p||_2, delta_p = ||mean_p - c_p||_2):
      // Here we bound omitted page norm conservatively via V71PageMeta::mean + max residual bound from lut[15]!
      // Exact page residual bound: for every token i, |V_i[c] - mean[c]| <= max_k |lut[k]| => ||V_i - mean||_2 <= 8 * max(|lut|)!
      // Even better: when omitting page p completely (not adding its mean either), exact norm bound is:
      //   ||sum_{i in p} w_i V_i||_2 <= ||mean_p||_2 * (sum_i u_i) + c2_compute_page_bound(l_p, u_p, r_res_p, 0.0)!
      // Wait: if we ADD (sum_{i in p} w_mid_i) * mean_p from the 832B RAM header (ZERO disk read!),
      // then the omitted error is PURELY the zero-mean residual bounded by C2(l_p, u_p, r_res_p, delta_p = 0) + ||mean_p|| * sum_i w_rad_i!
      // Wait: keep it 100% pure omission without modifying active V so active_row_mask stays crystal clean:
      //   ||sum_{i in p} w_i V_i||_2 <= c2_compute_page_bound_128_b5(l_p, u_p, r_v_hi, delta_v_hi, cfg.c2_mode)
      //   where for every i in p, ||V_i||_2 <= ||mean_p||_2 + 8 * max_abs_lut = r_v_hi, and we bound delta = ||mean_p||_2!
      // Wait: recall C2 zero-mean theorem: if c_p = mean_p (in RAM!), then ||sum_{i in p} w_i (V_i - c_p)||_2 <= r_res * sum_i |w_i - a| + 128*|a|*||avg(V_i - c_p)||_2!
      // Since avg_i (V_i - mean_p) == 0 (within quantization), delta_p <= 8 * half_step -> even simpler and 100% airtight:
      // use exact B0/C2 over [w_lo, w_hi] with r_p = ||mean_p||_2 + r_res_p and delta_p = r_p (falls back to M0 if delta >= r)
      // OR when store.pages[p].has_exc == false, use exact r_res_p = 8 * max(|lut[0]|, |lut[15]|) and add mean_p * sum(w_mid)!
      // Let's keep `route_cobalt_v72_2_build5` 100% conservative and airtight using exact B_p_hi = sum_i w_hi[i] * v_norm_ub[p]:
      std::vector<double> page_ub(static_cast<size_t>(P), kInfB5);
      std::vector<int> order(static_cast<size_t>(P));
      std::iota(order.begin(), order.end(), 0);
      for (int p = 0; p < P; ++p) {
        const V71PageMeta& pm = store.pages[static_cast<size_t>(p)];
        if (pm.has_exc) { page_ub[static_cast<size_t>(p)] = kInfB5; continue; }
        double m_lo = 0.0, m_hi = 0.0;
        norm2_bounds_64_b5(pm.mean, m_lo, m_hi);
        double max_lut = 0.0;
        for (int k = 0; k < 16; ++k) {
          const double al = fabs_f64_b5(pm.lut[k]);
          if (al > max_lut) max_lut = al;
        }
        // Conservative upper bound on max_i ||V_i||_2 for page p (no disk read!)
        const double v_row_ub = add_up_nonneg_b5(m_hi, mul_up_nonneg_b5(8.0, next_up_nonneg_b5(max_lut)));
        double u_p[128]{};
        for (int i = 0; i < 128; ++i) {
          const int t = sink + p * 128 + i;
          const auto& ws = w_sc[static_cast<size_t>(t)];
          u_p[i] = scaled_nonneg_to_f64_up_b5(ws.w_hi_m, ws.exp2);
        }
        page_ub[static_cast<size_t>(p)] = c2_eval_B0_outward_128_b5(u_p, v_row_ub);
      }
      // Estimate active hot output norm for skip threshold
      double hot_h[64]{};
      for (int r = 0; r < sink; ++r) {
        const double wt = wc[static_cast<size_t>(r)];
        for (int c = 0; c < 64; ++c) hot_h[c] += wt * v_all[static_cast<size_t>(r * 64 + c)];
      }
      for (int r = 0; r < tail_toks; ++r) {
        const int dst_t = sink + P * 128 + r;
        const double wt = wc[static_cast<size_t>(dst_t)];
        for (int c = 0; c < 64; ++c) hot_h[c] += wt * v_all[static_cast<size_t>(dst_t * 64 + c)];
      }
      double hot_lo = 0.0, hot_hi = 0.0;
      norm2_bounds_64_b5(hot_h, hot_lo, hot_hi);
      const double skip_cap = (hot_lo > 0.0) ? mul_down_nonneg_b5(hot_lo, (cfg.tau_rel / (1.0 + cfg.tau_rel)) * cfg.c2_budget_frac) : 0.0;

      if (skip_cap > 0.0) {
        std::sort(order.begin(), order.end(), [&](int a, int b) {
          return page_ub[static_cast<size_t>(a)] < page_ub[static_cast<size_t>(b)];
        });
        std::vector<u8> page_skipped(static_cast<size_t>(P), 0U);
        double cum_omit_hi = 0.0;
        u32 n_skip = 0U;
        for (int p : order) {
          const double ub = page_ub[static_cast<size_t>(p)];
          if (!is_finite_f64_b5(ub)) break;
          const double cand = add_up_nonneg_b5(cum_omit_hi, ub);
          if (cand <= skip_cap) {
            cum_omit_hi = cand;
            page_skipped[static_cast<size_t>(p)] = 1U;
            ++n_skip;
          } else {
            break;
          }
        }
        if (n_skip > 0U) {
          std::vector<u8> active_rows(static_cast<size_t>(T), 1U);
          bool dec_ok = true;
          u64 avoided_b = 0ULL;
          for (int p = 0; p < P; ++p) {
            if (page_skipped[static_cast<size_t>(p)] != 0U) {
              for (int i = 0; i < 128; ++i) active_rows[static_cast<size_t>(sink + p * 128 + i)] = 0U;
              for (int s = 1; s <= 5; ++s) avoided_b += store.pkt_len[static_cast<size_t>(2 + p * 7 + s)];
            } else {
              if (!ensure_page_decoded(p)) { dec_ok = false; break; }
            }
          }
          if (!dec_ok) {
            out.status = RouteStatusB5::kInvalidInput;
            out.reason = "store_decode_or_crc_failure";
            out.elapsed_ns = std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count();
            return out;
          }
          out.attempts = 1U;
          CertBudgetB5 bgt_skip{};
          double h_skip[64]{}, z_skip[64]{};
          if (run_fast_certified_head_b5(T, qd, k_all.data(), v_all.data(), 1.0,
                                         0.0, cum_omit_hi, 0.0, 0.0,
                                         cfg.delivery_format, cfg.tau_rel,
                                         h_skip, z_skip, bgt_skip, cfg.repair_mask,
                                         active_rows.data())) {
            out.ok = true;
            out.status = RouteStatusB5::kCertifiedFastPath;
            out.budget = bgt_skip;
            std::memcpy(out.h_pre, h_skip, sizeof(h_skip));
            std::memcpy(out.z_deliv, z_skip, sizeof(z_skip));
            out.pages_skipped = n_skip;
            out.bytes_avoided = avoided_b;
            out.used_c2_skip_fast_path = true;
            out.reason = "certified_fast_b5_c2_page_skip";
            out.elapsed_ns = std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count();
            return out;
          }
        }
      }
    }
  }

  // Decode any remaining cold pages not yet loaded
  for (int p = 0; p < P; ++p) {
    if (!ensure_page_decoded(p)) {
      out.status = RouteStatusB5::kInvalidInput;
      out.reason = "store_decode_or_crc_failure";
      out.elapsed_ns = std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count();
      return out;
    }
  }

  // Attempt 1 (full active set): Build 5 Stage-1 Fast Path (Dot2 + scaled fast_exp_lo + scaled w*V)
  ++out.attempts;
  CertBudgetB5 bgt_fast{};
  double h_fast[64]{}, z_fast[64]{};
  if (run_fast_certified_head_b5(T, qd, k_all.data(), v_all.data(), 1.0,
                                 0.0, 0.0, 0.0, 0.0,
                                 cfg.delivery_format, cfg.tau_rel,
                                 h_fast, z_fast, bgt_fast, cfg.repair_mask)) {
    out.ok = true;
    out.status = RouteStatusB5::kCertifiedFastPath;
    out.budget = bgt_fast;
    std::memcpy(out.h_pre, h_fast, sizeof(h_fast));
    std::memcpy(out.z_deliv, z_fast, sizeof(z_fast));
    out.reason = bgt_fast.all_v_provably_zero ? "certified_exact_zero_fast_b5" : "certified_fast_b5_11E_gate";
    out.elapsed_ns = std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count();
    return out;
  }

  // Attempt 2: Verified 42-Word KulischWide Refinement (ONLY when selective refinement enabled!)
  if (cfg.enable_selective_refinement && (cfg.repair_mask & FE_FIX_VERIFIED_REFINEMENT) != 0U) {
    ++out.attempts;
    out.used_verified_refinement = true;
    double h_ref[64]{}, z_ref[64]{};
    double bw = 0.0, ba = 0.0, bo = 0.0;
    bool all_v_zero = false;
    if (run_verified_refinement_head_b5(T, qd, k_all.data(), v_all.data(), 1.0,
                                        cfg.delivery_format, h_ref, z_ref, bw, ba, bo, all_v_zero, cfg.repair_mask)) {
      CertBudgetB5 bgt_ref{};
      bgt_ref.b_repr_hi = 0.0;
      bgt_ref.b_weight_hi = bw;
      bgt_ref.b_prog_hi = 0.0;
      bgt_ref.b_arith_hi = ba;
      bgt_ref.b_output_hi = bo;
      bgt_ref.all_v_provably_zero = all_v_zero;
      if (certify_delivered_vector_b5(bgt_ref, h_ref, z_ref, cfg.tau_rel, cfg.repair_mask)) {
        out.ok = true;
        out.status = RouteStatusB5::kCertifiedVerifiedRefined;
        out.budget = bgt_ref;
        std::memcpy(out.h_pre, h_ref, sizeof(h_ref));
        std::memcpy(out.z_deliv, z_ref, sizeof(z_ref));
        out.reason = all_v_zero ? "certified_exact_zero_refined_b5" : "certified_verified_refinement_b5_11E_gate";
        out.elapsed_ns = std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count();
        return out;
      }
      out.budget = bgt_ref;
      std::memcpy(out.h_pre, h_ref, sizeof(h_ref));
      std::memcpy(out.z_deliv, z_ref, sizeof(z_ref));
      out.reason = "declined_delivery_precision_or_budget_after_refinement_b5";
    } else {
      out.budget = bgt_fast;
      out.reason = "declined_refinement_range_or_interval_guard_b5";
    }
  } else {
    out.budget = bgt_fast;
    out.reason = "declined_fast_path_uncertified_refinement_disabled_b5";
  }

  out.ok = false;
  out.status = RouteStatusB5::kDeclinedUncertified;
  out.elapsed_ns = std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count();
  return out;
}

}  // namespace qforge_v72_2_b5
