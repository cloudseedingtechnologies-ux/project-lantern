// ============================================================================
// feature_e_build5_wire_bridge.hpp — Synthetic Wire Bridge for V72.2 Build 5
//
// Reads unmodified 397/402 progressive wire packets and routes 100% through
// Build 5 (`feature_e_build5_engine.hpp`) — ZERO calls to quarantined 407!
// ============================================================================
#pragma once

#include "feature_e_build5_engine.hpp"
#include "397_w140_v68_zero_libm_project_lantern_causal_second_read_exact_four_page_window_and_incremental_delta_engine.hpp"
#include "402_w141_v71_zero_libm_scale_free_certification_spectral_split_padding_gram_and_matched_ledger_engine.hpp"

#include <cstring>
#include <vector>

namespace qforge_v72_2_b5 {

struct WireBridgeResultB5 {
  bool ok = false;
  int status = 3;  // 0=fast, 1=tier1a_uniform, 2=tier1b_refined, 3=refused
  u32 fast_heads = 0U;
  u32 tier1a_heads = 0U;
  u32 tier1b_heads = 0U;
  u32 refused_heads = 0U;
  CertBudgetB5 budget{};
  double h_pre[64]{};
  double z_deliv[64]{};
};

inline WireBridgeResultB5 route_synthetic_wire_build5(
    qforge_w140_v68::ProgressiveWireLinkV68& link,
    int H,
    int cold_pages,
    const float* Q_f32,
    double tau_rel,
    DeliveryFormatB5 fmt,
    bool enable_selective_refinement,
    u32 repair_mask = B5_ALL_FEATURES) noexcept {
  WireBridgeResultB5 out{};
  if (H != 1 || cold_pages < 1 || cold_pages > 4096 || Q_f32 == nullptr ||
      !is_finite_f64_b5(tau_rel) || !(tau_rel > 0.0 && tau_rel < 1.0)) {
    out.status = 3; out.refused_heads = 1U;
    return out;
  }
  double qd[64]{};
  for (int c = 0; c < 64; ++c) {
    if (!qforge_w140_v68::is_finite_f32_v68(Q_f32[c])) {
      out.status = 3; out.refused_heads = 1U;
      return out;
    }
    qd[c] = static_cast<double>(Q_f32[c]);
  }

  const size_t base_pkts = static_cast<size_t>(1 + 7 * cold_pages);
  if (link.packets.size() != base_pkts && link.packets.size() != base_pkts + 1U) {
    out.status = 3; out.refused_heads = 1U;
    return out;
  }

  const u8* pkt0_ptr = nullptr;
  size_t pkt0_len = 0U;
  if (!link.fetch_once(0U, pkt0_ptr, pkt0_len) || (pkt0_len % 256U) != 0U) {
    out.status = 3; out.refused_heads = 1U;
    return out;
  }
  const int hot_toks = static_cast<int>(pkt0_len / 256U);
  const int T = hot_toks + cold_pages * 128;

  std::vector<double> all_k(static_cast<size_t>(T) * 64U, 0.0);
  std::vector<double> all_v(static_cast<size_t>(T) * 64U, 0.0);
  const u16* p0 = reinterpret_cast<const u16*>(pkt0_ptr);
  for (int i = 0; i < hot_toks * 64; ++i) {
    const u16 kw = p0[i];
    const u16 vw = p0[hot_toks * 64 + i];
    if (!qforge_w140_v68::is_finite_bf16_word_v68(kw) || !qforge_w140_v68::is_finite_bf16_word_v68(vw)) {
      out.status = 3; out.refused_heads = 1U;
      return out;
    }
    all_k[static_cast<size_t>(i)] = static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(kw));
    all_v[static_cast<size_t>(i)] = static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(vw));
  }

  std::vector<u16> k_tmp(8192U, 0U);
  std::vector<u16> v_codes(8192U, 0U);
  std::vector<double> v_dec(8192U, 0.0);

  for (int p = 0; p < cold_pages; ++p) {
    const u8* hb = nullptr;
    size_t hlen = 0U;
    if (!link.fetch_once(static_cast<size_t>(1 + p * 7), hb, hlen) || hlen != 832U) {
      out.status = 3; out.refused_heads = 1U;
      return out;
    }
    u32 expected_hcrc = 0U;
    std::memcpy(&expected_hcrc, hb + 828, 4U);
    if (qforge_w140_v68::crc32_zlib_v68(hb, 828U) != expected_hcrc) {
      out.status = 3; out.refused_heads = 1U;
      return out;
    }
    const u8 top = hb[0];
    if (top == 255U) { out.status = 3; out.refused_heads = 1U; return out; }
    const u8 nexc = hb[1];
    if (!(nexc <= 8U || nexc == 255U)) { out.status = 3; out.refused_heads = 1U; return out; }
    u32 crc[6]{};
    for (int s = 0; s < 6; ++s) std::memcpy(&crc[s], hb + 2 + 4 * s, 4U);
    double mean[64]{}, lut[16]{};
    std::memcpy(mean, hb + 26, 64U * sizeof(double));
    std::memcpy(lut, hb + 26 + 512, 16U * sizeof(double));
    bool has_exc = (nexc != 255U);
    int n_exc = has_exc ? static_cast<int>(nexc) : 0;
    std::pair<u16, u8> exc[8]{};
    if (has_exc) {
      for (int k = 0; k < n_exc; ++k) {
        u16 j = 0U;
        std::memcpy(&j, hb + 786 + 3 * k, 2U);
        const u8 b = hb[786 + 3 * k + 2];
        if (j >= 8192U || b > 15U) { out.status = 3; out.refused_heads = 1U; return out; }
        exc[k] = {j, b};
      }
    }

    const u8* kp = nullptr;
    size_t klen = 0U;
    if (!link.fetch_once(static_cast<size_t>(2 + p * 7), kp, klen) ||
        qforge_w140_v68::crc32_zlib_v68(kp, klen) != crc[0] ||
        !qforge_w140_v68::decode_v63_offset_page_v68(kp, static_cast<int>(klen), k_tmp.data())) {
      out.status = 3; out.refused_heads = 1U;
      return out;
    }
    double* ck_dst = all_k.data() + static_cast<size_t>(hot_toks + p * 128) * 64U;
    for (int i = 0; i < 8192; ++i) {
      ck_dst[i] = static_cast<double>(qforge_w140_v68::bf16_word_to_f32_v68(k_tmp[static_cast<size_t>(i)]));
    }

    std::memset(v_codes.data(), 0, 8192U * sizeof(u16));
    for (int s = 1; s <= 5; ++s) {
      if (s == 5 && has_exc) continue;
      const u8* bp = nullptr;
      size_t blen = 0U;
      if (!link.fetch_once(static_cast<size_t>(2 + p * 7 + s), bp, blen) ||
          qforge_w140_v68::crc32_zlib_v68(bp, blen) != crc[s] ||
          !qforge_w140_v68::unpack_msb_bitplanes_fast_v68(
              bp, blen, qforge_w140_v68::kProgLevelsBitsV68[s - 1],
              qforge_w140_v68::kProgLevelsBitsV68[s], v_codes.data())) {
        out.status = 3; out.refused_heads = 1U;
        return out;
      }
    }
    qforge_w140_v68::decode_progressive_value_page_fast_v68(
        v_codes.data(), 16, mean, top, lut, has_exc, exc, n_exc, v_dec.data());
    std::memcpy(all_v.data() + static_cast<size_t>(hot_toks + p * 128) * 64U, v_dec.data(), 8192U * sizeof(double));
  }

  // Attempt 1: Build 5 Stage-1 Fast Path (Dot2 + scaled fast_exp_lo + scaled w*V + 11*E <= ||h||_2)
  CertBudgetB5 bgt_fast{};
  double h_fast[64]{}, z_fast[64]{};
  if (run_fast_certified_head_b5(T, qd, all_k.data(), all_v.data(), 1.0,
                                 0.0, 0.0, 0.0, 0.0, fmt, tau_rel,
                                 h_fast, z_fast, bgt_fast, repair_mask)) {
    out.ok = true;
    out.status = 0;
    out.fast_heads = 1U;
    out.budget = bgt_fast;
    std::memcpy(out.h_pre, h_fast, sizeof(h_fast));
    std::memcpy(out.z_deliv, z_fast, sizeof(z_fast));
    return out;
  }

  // Attempt 2: Verified 42-Word KulischWide Refinement (ONLY when selective refinement is enabled!)
  if (enable_selective_refinement && (repair_mask & FE_FIX_VERIFIED_REFINEMENT) != 0U) {
    double h_ref[64]{}, z_ref[64]{};
    double bw = 0.0, ba = 0.0, bo = 0.0;
    bool all_v_zero = false;
    if (run_verified_refinement_head_b5(T, qd, all_k.data(), all_v.data(), 1.0,
                                        fmt, h_ref, z_ref, bw, ba, bo, all_v_zero, repair_mask)) {
      CertBudgetB5 bgt_ref{};
      bgt_ref.b_repr_hi = 0.0;
      bgt_ref.b_weight_hi = bw;
      bgt_ref.b_prog_hi = 0.0;
      bgt_ref.b_arith_hi = ba;
      bgt_ref.b_output_hi = bo;
      bgt_ref.all_v_provably_zero = all_v_zero;
      if (certify_delivered_vector_b5(bgt_ref, h_ref, z_ref, tau_rel, repair_mask)) {
        out.ok = true;
        out.status = 2;
        out.tier1b_heads = 1U;
        out.budget = bgt_ref;
        std::memcpy(out.h_pre, h_ref, sizeof(h_ref));
        std::memcpy(out.z_deliv, z_ref, sizeof(z_ref));
        return out;
      }
      out.budget = bgt_ref;
    } else {
      out.budget = bgt_fast;
    }
  } else {
    out.budget = bgt_fast;
  }

  out.ok = false;
  out.status = 3;
  out.refused_heads = 1U;
  return out;
}

}  // namespace qforge_v72_2_b5
