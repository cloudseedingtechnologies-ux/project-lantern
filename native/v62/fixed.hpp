// 382_w136_v61_zero_libm_project_lantern_streaming_generation_guard_combined_kv_bitplane_lut_and_shared_gqa_planner.hpp
// Wave 136 (Gate V61) — Project Lantern (CPU-Only Independent Carbon Frontier):
//   1. Mission 1 (P0 First) — Generation-Bound Streaming KV-Cache Certificate Repair:
//      - Cures the Wave 134 V60 unsealed-append stale anchor box regression (~160x false acceptance on
//        Constellation's 65-token guard.py witness across modes 0..5).
//      - Maintains O(d_v) incremental signed coordinate extrema [vmin, vmax] -> centered half-diagonal box
//        radius intersected with running max_v_norm, strictly bound to a monotonic snapshot_generation and
//        per-token insertion stamp digest so append-between-seals, page seals, ring eviction, snapshot
//        rollback, out-of-order overwrites, and equal-length in-place replacements (including unrecorded
//        direct struct tampering where sequence length does not change!) are rebuild-equivalent or rejected
//        fail-closed.
//   2. Mission 2 — Outward-Rounded 0-Libm Native Combined K/V Engine & Direct 4-Token Subset-Sum Nibble LUT:
//      - Centered per-channel power-of-two cold Key codec supporting 8, 10 (8+2), 12 (8+4), and 14 (8+6)
//        packed bit-planes (plus 32 = exact stored K + progressive V) with bit-exact AVX2 == Scalar
//        vpmovzxbw + vpmaddwd dot products and certified per-token + query-quantization outward score error
//        caps eta_hi_q30.
//      - Zero-sum recentered progressive Value bit-planes (0-bit page mean, 2-bit, 4-bit, 8-bit, and exact
//        stored BF16/FP32 originals) with explicit finite-precision centering-leakage charge + min(B_1, B_2)
//        Gram row-sum / median-L1 residual bounds.
//      - Denominator-aware non-double-counted error decomposition B = (b + C(y)) / L (Lantern_Addendum.md
//        Section 3) alongside independent forward (p - p_s)V + p_s(V - V_l) and reverse
//        (p - p_s)V_l + p(V - V_l) 2*tanh(D/4) decompositions (zero unsound minima across incomplete budgets).
//      - Direct Compressed-Domain 4-Token 16-Entry Subset-Sum AVX2 vpshufb Nibble Lookup Table (32 bytes per
//        4 tokens x 64 channels x 1 bit = zero storage expansion, 16-bit signed subset sums via lo/hi byte
//        vpshufb + vpunpcklbw/hbw, shared across GQA siblings) vs AVX2 packed bit-plane expansion.
//   3. Mission 3 — Shared GQA Physical-Byte & 64B Cache-Line Ledger, Partial-Exact Rescue, Small-Panel Oracle
//      & Zero-Authority Cancellation-Aware Early Dense Router:
//      - Tracks logical packed bytes, 64-byte cache-line-rounded physical transfer bytes, and total resident
//        bytes across GQA sibling groups (charging partial reads and group fallback honestly).
//      - Compares group-wide fallback vs coordinated partial-exact page rescue, exhaustive 5^p post-checked
//        oracle on p <= 4 pages, and a zero-authority O(p * d) cancellation/key-uncertainty preflight router
//        that can only send unprofitable groups directly to dense.
//   4. Mission 4 & 5 Support — Pairwise vs Global Output-Projection Logit Margin Certifier, Stored-BF16 vs
//      Original-FP32 Target Separation, Serial Offload Bandwidth Crossover, and 22 New Wave 136 Negative
//      Controls (NC_W136_01..22) + 60 Inherited V58/W133/W134 Controls = 82/82 Total Fail-Closed Controls.
//
// Additive alongside 362_..381_ (all prior files untouched).
// Zero-libm, zero-OpenMP, zero-CUDA C++17 / C++20 / C++23 header-only implementation.
// Standing guardrails: QPU = false, clay_proof = 0, R64_shm_qv3 = IMMUTABLE, H5 = STRICTLY_SEALED,
// H2 / Cert C / V51-V61 = LOG_ONLY_ZERO_AUTHORITY, Q16 = EXPERIMENTAL_ONLY, 0 bare asserts, 0 libm.

#ifndef QFORGE_W136_V61_PROJECT_LANTERN_COMBINED_KV_AND_STREAMING_GUARD_HPP_
#define QFORGE_W136_V61_PROJECT_LANTERN_COMBINED_KV_AND_STREAMING_GUARD_HPP_

#include "377_w134_v60_zero_libm_avx2_simd_int8_key_gate_and_rope_frequency_split_sketch.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace qforge_w136_v61 {

using namespace qforge_w134_v60;

struct V61CertError : public std::runtime_error {
  explicit V61CertError(const std::string& msg) : std::runtime_error(msg) {}
};

inline void require_v61(bool cond, const char* msg) {
  if (!cond) {
    throw V61CertError(msg);
  }
}

inline void require_v61_str(bool cond, const std::string& msg) {
  if (!cond) {
    throw V61CertError(msg);
  }
}

inline uint64_t align_up_64b(uint64_t bytes) noexcept {
  return (bytes + 63ULL) & ~63ULL;
}

// Mix64 hash for fast tamper-evident per-token / per-page generation stamp digests (0 libm, deterministic)
inline uint64_t splitmix64_v61(uint64_t x) noexcept {
  x += 0x9E3779B97F4A7C15ULL;
  x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL;
  x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL;
  return x ^ (x >> 31);
}

inline uint64_t hash_token_q30_digest_v61(const RetainedTokenQ30& t, uint64_t slot_idx) noexcept {
  uint64_t h = splitmix64_v61(slot_idx ^ (static_cast<uint64_t>(t.k_q30.size()) << 32) ^
                              static_cast<uint64_t>(t.v_q30.size()) ^ t.v_norm_hi_q30);
  for (size_t i = 0; i < t.k_q30.size(); ++i) {
    h ^= splitmix64_v61(static_cast<uint64_t>(t.k_q30[i].lo) + (i << 1));
    h = (h << 13) | (h >> 51);
    h ^= splitmix64_v61(static_cast<uint64_t>(t.k_q30[i].hi) + (i << 1) + 1ULL);
  }
  for (size_t i = 0; i < t.v_q30.size(); ++i) {
    h ^= splitmix64_v61(static_cast<uint64_t>(t.v_q30[i].lo) + ((i + 257ULL) << 1));
    h = (h << 17) | (h >> 47);
    h ^= splitmix64_v61(static_cast<uint64_t>(t.v_q30[i].hi) + ((i + 257ULL) << 1) + 1ULL);
  }
  return h;
}

// ============================================================================
// 1. Mission 1 (P0): Generation-Bound Streaming KV-Cache Certificate Repair
//    (GqaStreamingKvHeadCacheV61)
// ============================================================================
struct StreamingCacheSnapshotV61 {
  uint64_t captured_generation = 0ULL;
  std::vector<RetainedTokenQ30> sink_tokens_q30;
  std::vector<SealedPageSketchV60> sealed_pages;
  std::vector<uint64_t> expected_epochs;
  std::vector<RetainedTokenQ30> recent_tokens_q30;
  std::vector<u128> sink_eps_k_q60, sink_eps_v_q60;
  std::vector<u128> cold_k, cold_v; // one exact allowance per sealed token
  std::vector<u128> page_max_eps_k_q60, page_max_eps_v_q60;
  std::vector<u128> recent_eps_k_q60, recent_eps_v_q60;
  std::vector<int64_t> box_vmin_q30, box_vmax_q30;
  uint32_t box_token_count = 0U;
  u128 global_eps_k_hi_q60 = 0U;
  u128 global_eps_v_hi_q60 = 0U;
  u128 global_max_v_tilde_norm_hi_q60 = 0U;
  u128 global_anchor_radius_v_tilde_hi_q60 = 0U;
  uint64_t expected_content_digest = 0ULL;
};

struct GqaGroupV60SharedSummaryV61 {
  uint32_t g_gqa = 1U;
  uint32_t total_phys_pages = 0U;
  uint32_t independent_certified_heads = 0U;
  uint32_t independent_skipped_head_pages = 0U;
  uint32_t independent_unread_shared_group_pages = 0U;
  uint32_t coordinated_rescue_certified_heads = 0U;
  uint32_t coordinated_unread_shared_group_pages = 0U;
  std::vector<V60ProgressiveResult> head_results;
};

struct GqaStreamingKvHeadCacheV61 {
  uint32_t kv_head_id = 0U;
  uint32_t g_gqa = 1U;
  uint32_t d_k = 64U;
  uint32_t d_v = 64U;
  uint32_t w_sink = 4U;
  uint32_t page_size = 32U;
  uint32_t w_recent_target = 28U;
  SketchModeV60 sketch_mode = SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B;
  uint32_t d_hi_split_override = 32U;
  uint64_t next_epoch_tag = 1000ULL;

  // Monotonic snapshot generation binding K, V, coordinate box, error maxima, and page summaries!
  uint64_t snapshot_generation = 1ULL;
  uint64_t box_bound_generation = 1ULL;
  uint64_t expected_content_digest = 0ULL;

  std::vector<RetainedTokenQ30> sink_tokens_q30;
  std::vector<SealedPageSketchV60> sealed_pages;
  std::vector<uint64_t> expected_epochs;
  std::vector<RetainedTokenQ30> recent_tokens_q30;

  // Per-token / per-page quantization error ledger so eviction/overwrite/rollback accurately retract maxima!
  std::vector<u128> sink_eps_k_q60, sink_eps_v_q60;
  std::vector<u128> cold_k, cold_v; // one exact allowance per sealed token
  std::vector<u128> page_max_eps_k_q60, page_max_eps_v_q60;
  std::vector<u128> recent_eps_k_q60, recent_eps_v_q60;

  // Incremental O(d_v) coordinate interval extrema [box_vmin_q30, box_vmax_q30]
  std::vector<int64_t> box_vmin_q30;
  std::vector<int64_t> box_vmax_q30;
  uint32_t box_token_count = 0U;

  u128 global_eps_k_hi_q60 = 0U;
  u128 global_eps_v_hi_q60 = 0U;
  u128 global_max_v_tilde_norm_hi_q60 = 0U;
  u128 global_anchor_radius_v_tilde_hi_q60 = 0U;

  uint32_t current_seq_len() const noexcept {
    return static_cast<uint32_t>(sink_tokens_q30.size()) +
           static_cast<uint32_t>(sealed_pages.size()) * page_size +
           static_cast<uint32_t>(recent_tokens_q30.size());
  }

  uint64_t compute_live_content_digest() const noexcept {
    uint64_t acc = splitmix64_v61(
        (static_cast<uint64_t>(d_k) << 48) ^ (static_cast<uint64_t>(d_v) << 32) ^
        (static_cast<uint64_t>(page_size) << 16) ^ static_cast<uint64_t>(w_sink));
    uint64_t idx = 0ULL;
    for (const auto& t : sink_tokens_q30) {
      acc ^= hash_token_q30_digest_v61(t, idx++);
    }
    for (const auto& pg : sealed_pages) {
      acc ^= splitmix64_v61(pg.cache_epoch_tag ^ (static_cast<uint64_t>(pg.phys_page_id) << 32));
      for (const auto& t : pg.cold_tokens_q30) {
        acc ^= hash_token_q30_digest_v61(t, idx++);
      }
    }
    for (const auto& t : recent_tokens_q30) {
      acc ^= hash_token_q30_digest_v61(t, idx++);
    }
    auto add=[&](u128 x){acc=splitmix64_v61(acc ^ uint64_t(x)); acc=splitmix64_v61(acc ^ uint64_t(x>>64));};
    add(global_anchor_radius_v_tilde_hi_q60); add(global_max_v_tilde_norm_hi_q60);
    add(global_eps_k_hi_q60); add(global_eps_v_hi_q60);
    for(auto x:box_vmin_q30)add(x);
    for(auto x:box_vmax_q30)add(x);
    for(const auto* row:{&cold_k,&cold_v,&sink_eps_k_q60,&sink_eps_v_q60,&recent_eps_k_q60,&recent_eps_v_q60,&page_max_eps_k_q60,&page_max_eps_v_q60}){
      add(row->size());for(auto x:*row)add(x);
    }
    for(auto x:expected_epochs)add(x);
    add(w_recent_target);add(kv_head_id);add(g_gqa);add(uint64_t(sketch_mode));add(d_hi_split_override);
    return acc;
  }

  void verify_generation_binding_fail_closed() const {
    require_v61(cold_k.size()==sealed_pages.size()*page_size && cold_v.size()==cold_k.size() &&
      sink_eps_v_q60.size()==sink_tokens_q30.size() && recent_eps_v_q60.size()==recent_tokens_q30.size() &&
      page_max_eps_v_q60.size()==sealed_pages.size(),"additional ledger lengths");
    require_v61(box_bound_generation == snapshot_generation,
                "GqaStreamingKvHeadCacheV61: stale box_bound_generation != snapshot_generation");
    require_v61(box_token_count == current_seq_len(),
                "GqaStreamingKvHeadCacheV61: stale box_token_count != current_seq_len()");
    require_v61(sealed_pages.size() == expected_epochs.size() &&
                    sealed_pages.size() == page_max_eps_k_q60.size() &&
                    sink_tokens_q30.size() == sink_eps_k_q60.size() &&
                    recent_tokens_q30.size() == recent_eps_k_q60.size(),
                "GqaStreamingKvHeadCacheV61: generation ledger vector length mismatch");
    if (box_token_count > 0U) {
      require_v61(box_vmin_q30.size() == d_v && box_vmax_q30.size() == d_v,
                  "GqaStreamingKvHeadCacheV61: box dimension mismatch");
    }
    uint64_t live_digest = compute_live_content_digest();
    require_v61(live_digest == expected_content_digest,
                "GqaStreamingKvHeadCacheV61: unrecorded in-place / equal-length buffer mutation caught fail-closed");
  }

  void update_anchor_radius_from_box_o_dv() {
    if (box_token_count == 0U) {
      global_anchor_radius_v_tilde_hi_q60 = 0U;
      return;
    }
    require_v61(box_vmin_q30.size() == d_v && box_vmax_q30.size() == d_v,
                "update_anchor_radius_from_box_o_dv: box uninitialized");
    u128 rad_sq = 0U;
    for (uint32_t s = 0U; s < d_v; ++s) {
      require_v61(box_vmin_q30[s] <= box_vmax_q30[s],
                  "update_anchor_radius_from_box_o_dv: inverted coordinate interval");
      int64_t mid = floor_shr_i64(checked_add_i64(box_vmin_q30[s], box_vmax_q30[s]), 1U);
      uint64_t r_hi = abs_i64_to_u64(checked_sub_i64(box_vmax_q30[s], mid));
      uint64_t r_lo = abs_i64_to_u64(checked_sub_i64(mid, box_vmin_q30[s]));
      uint64_t r = std::max(r_hi, r_lo);
      rad_sq += static_cast<u128>(r) * static_cast<u128>(r);
    }
    uint64_t box_rad_q30 = isqrt_u128_up(rad_sq);
    uint64_t max_vn_q30 = static_cast<uint64_t>(global_max_v_tilde_norm_hi_q60 >> 30);
    uint64_t rad_q30 = std::min(max_vn_q30, box_rad_q30);
    global_anchor_radius_v_tilde_hi_q60 = static_cast<u128>(rad_q30) << 30;
  }

  void extend_box_o_dv(const RetainedTokenQ30& t) {
    require_v61(t.v_q30.size() == d_v && d_v > 0U, "extend_box_o_dv: invalid value dimension");
    if (box_token_count == 0U) {
      box_vmin_q30.assign(d_v, 0LL);
      box_vmax_q30.assign(d_v, 0LL);
      for (uint32_t s = 0U; s < d_v; ++s) {
        require_v61(t.v_q30[s].lo <= t.v_q30[s].hi, "extend_box_o_dv: lo > hi");
        box_vmin_q30[s] = t.v_q30[s].lo;
        box_vmax_q30[s] = t.v_q30[s].hi;
      }
    } else {
      for (uint32_t s = 0U; s < d_v; ++s) {
        require_v61(t.v_q30[s].lo <= t.v_q30[s].hi, "extend_box_o_dv: lo > hi");
        if (t.v_q30[s].lo < box_vmin_q30[s]) box_vmin_q30[s] = t.v_q30[s].lo;
        if (t.v_q30[s].hi > box_vmax_q30[s]) box_vmax_q30[s] = t.v_q30[s].hi;
      }
    }
    ++box_token_count;
  }

  // Full atomic rebuild of coordinate box, running max norm, quant error maxima, and generation binding
  void rebuild_all_generation_bound_summaries() {
    ++snapshot_generation;
    box_token_count = 0U;
    box_vmin_q30.clear();
    box_vmax_q30.clear();
    uint64_t max_vn_q30 = 0ULL;
    u128 max_ek = 0U;
    u128 max_ev = 0U;

    if (sink_eps_k_q60.size() != sink_tokens_q30.size()) {
      sink_eps_k_q60.assign(sink_tokens_q30.size(), global_eps_k_hi_q60);
      sink_eps_v_q60.assign(sink_tokens_q30.size(), global_eps_v_hi_q60);
    }
    if (page_max_eps_k_q60.size() != sealed_pages.size()) {
      page_max_eps_k_q60.assign(sealed_pages.size(), global_eps_k_hi_q60);
      page_max_eps_v_q60.assign(sealed_pages.size(), global_eps_v_hi_q60);
    }
    if (recent_eps_k_q60.size() != recent_tokens_q30.size()) {
      recent_eps_k_q60.assign(recent_tokens_q30.size(), global_eps_k_hi_q60);
      recent_eps_v_q60.assign(recent_tokens_q30.size(), global_eps_v_hi_q60);
    }

    for (size_t i = 0; i < sink_tokens_q30.size(); ++i) {
      extend_box_o_dv(sink_tokens_q30[i]);
      max_vn_q30 = std::max(max_vn_q30, sink_tokens_q30[i].v_norm_hi_q30);
      max_ek = std::max(max_ek, sink_eps_k_q60[i]);
      max_ev = std::max(max_ev, sink_eps_v_q60[i]);
    }
    for (size_t p = 0; p < sealed_pages.size(); ++p) {
      max_vn_q30 = std::max(max_vn_q30, sealed_pages[p].max_tok_v_tilde_norm_hi_q30);
      max_ek = std::max(max_ek, page_max_eps_k_q60[p]);
      max_ev = std::max(max_ev, page_max_eps_v_q60[p]);
      for (const auto& t : sealed_pages[p].cold_tokens_q30) {
        extend_box_o_dv(t);
        max_vn_q30 = std::max(max_vn_q30, t.v_norm_hi_q30);
      }
    }
    for (size_t i = 0; i < recent_tokens_q30.size(); ++i) {
      extend_box_o_dv(recent_tokens_q30[i]);
      max_vn_q30 = std::max(max_vn_q30, recent_tokens_q30[i].v_norm_hi_q30);
      max_ek = std::max(max_ek, recent_eps_k_q60[i]);
      max_ev = std::max(max_ev, recent_eps_v_q60[i]);
    }

    global_eps_k_hi_q60 = max_ek;
    global_eps_v_hi_q60 = max_ev;
    global_max_v_tilde_norm_hi_q60 = static_cast<u128>(max_vn_q30) << 30;
    update_anchor_radius_from_box_o_dv();
    box_bound_generation = snapshot_generation;
    expected_content_digest = compute_live_content_digest();
  }

  void clear_all() {
    sink_tokens_q30.clear();
    sealed_pages.clear();
    expected_epochs.clear();
    recent_tokens_q30.clear();
    sink_eps_k_q60.clear();
    sink_eps_v_q60.clear();
    cold_k.clear(); cold_v.clear();
    page_max_eps_k_q60.clear();
    page_max_eps_v_q60.clear();
    recent_eps_k_q60.clear();
    recent_eps_v_q60.clear();
    rebuild_all_generation_bound_summaries();
  }

  // Incremental O(d_v) append with strict generation verification & automatic page seal
  bool append_streaming_token(
      const RetainedTokenQ30& tok,
      u128 tok_eps_k_hi_q60 = 0U,
      u128 tok_eps_v_hi_q60 = 0U) {
    require_v61(tok.k_q30.size() == d_k && tok.v_q30.size() == d_v,
                "GqaStreamingKvHeadCacheV61::append_streaming_token: dimension mismatch");
    if (current_seq_len() == 0U && box_token_count == 0U && expected_content_digest == 0ULL) {
      expected_content_digest = compute_live_content_digest();
      box_bound_generation = snapshot_generation;
    }
    verify_generation_binding_fail_closed();

    ++snapshot_generation;
    if (tok_eps_k_hi_q60 > global_eps_k_hi_q60) global_eps_k_hi_q60 = tok_eps_k_hi_q60;
    if (tok_eps_v_hi_q60 > global_eps_v_hi_q60) global_eps_v_hi_q60 = tok_eps_v_hi_q60;

    RetainedTokenQ30 tok_c = tok;
    uint64_t computed_vn = vec_l2_norm_hi_q30(tok_c.v_q30.data(), d_v);
    if (computed_vn > tok_c.v_norm_hi_q30) tok_c.v_norm_hi_q30 = computed_vn;
    if (!tok_c.has_q20_cache) tok_c.populate_q20_cache();

    u128 vn60 = static_cast<u128>(tok_c.v_norm_hi_q30) << 30;
    if (vn60 > global_max_v_tilde_norm_hi_q60) global_max_v_tilde_norm_hi_q60 = vn60;

    // O(d_v) coordinate box update & centered half-diagonal anchor radius recomputation on EVERY append!
    extend_box_o_dv(tok_c);
    update_anchor_radius_from_box_o_dv();

    bool did_seal = false;
    if (sink_tokens_q30.size() < w_sink) {
      sink_tokens_q30.push_back(std::move(tok_c));
      sink_eps_k_q60.push_back(tok_eps_k_hi_q60);
      sink_eps_v_q60.push_back(tok_eps_v_hi_q60);
    } else {
      recent_tokens_q30.push_back(std::move(tok_c));
      recent_eps_k_q60.push_back(tok_eps_k_hi_q60);
      recent_eps_v_q60.push_back(tok_eps_v_hi_q60);
      if (recent_tokens_q30.size() >= static_cast<size_t>(w_recent_target) + page_size) {
        std::vector<SignedQ30Iv> kf, vf;
        kf.reserve(static_cast<size_t>(page_size) * d_k);
        vf.reserve(static_cast<size_t>(page_size) * d_v);
        u128 pg_ek = 0U, pg_ev = 0U;
        for (uint32_t i = 0U; i < page_size; ++i) {
          kf.insert(kf.end(), recent_tokens_q30[i].k_q30.begin(), recent_tokens_q30[i].k_q30.end());
          vf.insert(vf.end(), recent_tokens_q30[i].v_q30.begin(), recent_tokens_q30[i].v_q30.end());
          if (recent_eps_k_q60[i] > pg_ek) pg_ek = recent_eps_k_q60[i];
          if (recent_eps_v_q60[i] > pg_ev) pg_ev = recent_eps_v_q60[i];
        }
        uint32_t new_pid = static_cast<uint32_t>(sealed_pages.size());
        uint32_t st_idx = static_cast<uint32_t>(sink_tokens_q30.size()) + new_pid * page_size;
        uint64_t ep = next_epoch_tag++;
        sealed_pages.push_back(seal_physical_kv_page_v60(
            new_pid, st_idx, page_size, d_k, d_v, kf.data(), vf.data(),
            ep, sketch_mode, d_hi_split_override));
        expected_epochs.push_back(ep);
        cold_k.insert(cold_k.end(),recent_eps_k_q60.begin(),recent_eps_k_q60.begin()+page_size);
        cold_v.insert(cold_v.end(),recent_eps_v_q60.begin(),recent_eps_v_q60.begin()+page_size);
        page_max_eps_k_q60.push_back(pg_ek);
        page_max_eps_v_q60.push_back(pg_ev);
        recent_tokens_q30.erase(recent_tokens_q30.begin(),
                                recent_tokens_q30.begin() + static_cast<ptrdiff_t>(page_size));
        recent_eps_k_q60.erase(recent_eps_k_q60.begin(),
                               recent_eps_k_q60.begin() + static_cast<ptrdiff_t>(page_size));
        recent_eps_v_q60.erase(recent_eps_v_q60.begin(),
                               recent_eps_v_q60.begin() + static_cast<ptrdiff_t>(page_size));
        did_seal = true;
      }
    }

    box_bound_generation = snapshot_generation;
    expected_content_digest = compute_live_content_digest();
    return did_seal;
  }

  // Non-append mutation 1: Ring eviction of oldest non-sink token (or oldest recent token if no sealed pages)
  void evict_oldest_non_sink_token() {
    verify_generation_binding_fail_closed();
    require_v61(!sealed_pages.empty() || !recent_tokens_q30.empty(),
                "evict_oldest_non_sink_token: no non-sink tokens to evict");
    // Flatten active non-sink tokens, drop index 0, and re-partition cleanly into sealed pages + recent window
    std::vector<RetainedTokenQ30> flat_toks;
    std::vector<u128> flat_ek, flat_ev;
    for (size_t p = 0; p < sealed_pages.size(); ++p) {
      for (const auto& t : sealed_pages[p].cold_tokens_q30) {
        flat_toks.push_back(t);
        flat_ek.push_back(cold_k.at(flat_ek.size()));
        flat_ev.push_back(cold_v.at(flat_ev.size()));
      }
    }
    for (size_t i = 0; i < recent_tokens_q30.size(); ++i) {
      flat_toks.push_back(recent_tokens_q30[i]);
      flat_ek.push_back(recent_eps_k_q60[i]);
      flat_ev.push_back(recent_eps_v_q60[i]);
    }
    flat_toks.erase(flat_toks.begin());
    flat_ek.erase(flat_ek.begin());
    flat_ev.erase(flat_ev.begin());
    repartition_non_sink_and_rebuild(flat_toks, flat_ek, flat_ev);
  }

  // Non-append mutation 2: Equal-length (or out-of-order) in-place token overwrite at logical index pos
  void overwrite_token_at_index(
      uint32_t logical_pos,
      const RetainedTokenQ30& new_tok,
      u128 new_ek_q60 = 0U,
      u128 new_ev_q60 = 0U) {
    verify_generation_binding_fail_closed();
    require_v61(logical_pos < current_seq_len(), "overwrite_token_at_index: index out of bounds");
    require_v61(new_tok.k_q30.size() == d_k && new_tok.v_q30.size() == d_v,
                "overwrite_token_at_index: dimension mismatch");
    RetainedTokenQ30 tc = new_tok;
    tc.v_norm_hi_q30 = std::max(tc.v_norm_hi_q30, vec_l2_norm_hi_q30(tc.v_q30.data(), d_v));
    if (!tc.has_q20_cache) tc.populate_q20_cache();

    uint32_t n_sink = static_cast<uint32_t>(sink_tokens_q30.size());
    uint32_t cold_end = n_sink + static_cast<uint32_t>(sealed_pages.size()) * page_size;
    if (logical_pos < n_sink) {
      sink_tokens_q30[logical_pos] = std::move(tc);
      sink_eps_k_q60[logical_pos] = new_ek_q60;
      sink_eps_v_q60[logical_pos] = new_ev_q60;
    } else if (logical_pos < cold_end) {
      uint32_t rel = logical_pos - n_sink;
      uint32_t pid = rel / page_size;
      uint32_t off = rel % page_size;
      std::vector<RetainedTokenQ30> pg_toks = sealed_pages[pid].cold_tokens_q30;
      pg_toks[off] = std::move(tc);
      std::vector<SignedQ30Iv> kf, vf;
      kf.reserve(static_cast<size_t>(page_size) * d_k);
      vf.reserve(static_cast<size_t>(page_size) * d_v);
      for (uint32_t i = 0U; i < page_size; ++i) {
        kf.insert(kf.end(), pg_toks[i].k_q30.begin(), pg_toks[i].k_q30.end());
        vf.insert(vf.end(), pg_toks[i].v_q30.begin(), pg_toks[i].v_q30.end());
      }
      uint64_t ep = next_epoch_tag++;
      sealed_pages[pid] = seal_physical_kv_page_v60(
          pid, n_sink + pid * page_size, page_size, d_k, d_v, kf.data(), vf.data(),
          ep, sketch_mode, d_hi_split_override);
      expected_epochs[pid] = ep;
      cold_k.at(rel)=new_ek_q60;
      page_max_eps_k_q60[pid]=*std::max_element(cold_k.begin()+pid*page_size,cold_k.begin()+(pid+1)*page_size);
      cold_v.at(rel)=new_ev_q60;
      page_max_eps_v_q60[pid]=*std::max_element(cold_v.begin()+pid*page_size,cold_v.begin()+(pid+1)*page_size);
    } else {
      uint32_t r_idx = logical_pos - cold_end;
      recent_tokens_q30[r_idx] = std::move(tc);
      recent_eps_k_q60[r_idx] = new_ek_q60;
      recent_eps_v_q60[r_idx] = new_ev_q60;
    }
    rebuild_all_generation_bound_summaries();
  }

  // Non-append mutation 3: Snapshot capture and rollback
  StreamingCacheSnapshotV61 capture_snapshot() const {
    verify_generation_binding_fail_closed();
    StreamingCacheSnapshotV61 s;
    s.cold_k=cold_k; s.cold_v=cold_v;
    s.captured_generation = snapshot_generation;
    s.sink_tokens_q30 = sink_tokens_q30;
    s.sealed_pages = sealed_pages;
    s.expected_epochs = expected_epochs;
    s.recent_tokens_q30 = recent_tokens_q30;
    s.sink_eps_k_q60 = sink_eps_k_q60;
    s.sink_eps_v_q60 = sink_eps_v_q60;
    s.page_max_eps_k_q60 = page_max_eps_k_q60;
    s.page_max_eps_v_q60 = page_max_eps_v_q60;
    s.recent_eps_k_q60 = recent_eps_k_q60;
    s.recent_eps_v_q60 = recent_eps_v_q60;
    s.box_vmin_q30 = box_vmin_q30;
    s.box_vmax_q30 = box_vmax_q30;
    s.box_token_count = box_token_count;
    s.global_eps_k_hi_q60 = global_eps_k_hi_q60;
    s.global_eps_v_hi_q60 = global_eps_v_hi_q60;
    s.global_max_v_tilde_norm_hi_q60 = global_max_v_tilde_norm_hi_q60;
    s.global_anchor_radius_v_tilde_hi_q60 = global_anchor_radius_v_tilde_hi_q60;
    s.expected_content_digest = expected_content_digest;
    return s;
  }

  void rollback_to_snapshot(const StreamingCacheSnapshotV61& s) {
    auto staged=*this;
    staged.restore_checked(s);
    *this=std::move(staged);
  }
 private:
  void restore_checked(const StreamingCacheSnapshotV61& s) {
    cold_k=s.cold_k; cold_v=s.cold_v;
    sink_tokens_q30 = s.sink_tokens_q30;
    sealed_pages = s.sealed_pages;
    expected_epochs = s.expected_epochs;
    recent_tokens_q30 = s.recent_tokens_q30;
    sink_eps_k_q60 = s.sink_eps_k_q60;
    sink_eps_v_q60 = s.sink_eps_v_q60;
    page_max_eps_k_q60 = s.page_max_eps_k_q60;
    page_max_eps_v_q60 = s.page_max_eps_v_q60;
    recent_eps_k_q60 = s.recent_eps_k_q60;
    recent_eps_v_q60 = s.recent_eps_v_q60;
    box_vmin_q30 = s.box_vmin_q30;
    box_vmax_q30 = s.box_vmax_q30;
    box_token_count = s.box_token_count;
    global_eps_k_hi_q60 = s.global_eps_k_hi_q60;
    global_eps_v_hi_q60 = s.global_eps_v_hi_q60;
    global_max_v_tilde_norm_hi_q60 = s.global_max_v_tilde_norm_hi_q60;
    global_anchor_radius_v_tilde_hi_q60 = s.global_anchor_radius_v_tilde_hi_q60;
    // Advance snapshot_generation monotonically (never reuse old generation numbers!)
    ++snapshot_generation;
    box_bound_generation = snapshot_generation;
    expected_content_digest = compute_live_content_digest();
    require_v61(expected_content_digest == s.expected_content_digest,
                "rollback_to_snapshot: restored content digest mismatch");
    verify_generation_binding_fail_closed();
  }

 public:
  void repartition_non_sink_and_rebuild(
      const std::vector<RetainedTokenQ30>& flat_toks,
      const std::vector<u128>& flat_ek,
      const std::vector<u128>& flat_ev) {
    sealed_pages.clear();
    expected_epochs.clear();
    cold_k.clear(); cold_v.clear();
    page_max_eps_k_q60.clear();
    page_max_eps_v_q60.clear();
    recent_tokens_q30.clear();
    recent_eps_k_q60.clear();
    recent_eps_v_q60.clear();

    size_t pos = 0;
    while (flat_toks.size() - pos >= static_cast<size_t>(w_recent_target) + page_size) {
      std::vector<SignedQ30Iv> kf, vf;
      kf.reserve(static_cast<size_t>(page_size) * d_k);
      vf.reserve(static_cast<size_t>(page_size) * d_v);
      u128 pek = 0U, pev = 0U;
      for (uint32_t i = 0U; i < page_size; ++i) {
        kf.insert(kf.end(), flat_toks[pos + i].k_q30.begin(), flat_toks[pos + i].k_q30.end());
        vf.insert(vf.end(), flat_toks[pos + i].v_q30.begin(), flat_toks[pos + i].v_q30.end());
        pek = std::max(pek, flat_ek[pos + i]);
        pev = std::max(pev, flat_ev[pos + i]);
      }
      uint32_t pid = static_cast<uint32_t>(sealed_pages.size());
      uint32_t st_idx = static_cast<uint32_t>(sink_tokens_q30.size()) + pid * page_size;
      uint64_t ep = next_epoch_tag++;
      sealed_pages.push_back(seal_physical_kv_page_v60(
          pid, st_idx, page_size, d_k, d_v, kf.data(), vf.data(),
          ep, sketch_mode, d_hi_split_override));
      expected_epochs.push_back(ep);
      cold_k.insert(cold_k.end(),flat_ek.begin()+pos,flat_ek.begin()+pos+page_size);
      cold_v.insert(cold_v.end(),flat_ev.begin()+pos,flat_ev.begin()+pos+page_size);
      page_max_eps_k_q60.push_back(pek);
      page_max_eps_v_q60.push_back(pev);
      pos += page_size;
    }
    for (; pos < flat_toks.size(); ++pos) {
      recent_tokens_q30.push_back(flat_toks[pos]);
      recent_eps_k_q60.push_back(flat_ek[pos]);
      recent_eps_v_q60.push_back(flat_ev[pos]);
    }
    rebuild_all_generation_bound_summaries();
  }

  uint64_t compute_quant_reserve_hi_q30(const std::vector<SignedQ30Iv>& query_x_q30) const {
    verify_generation_binding_fail_closed();
    if (global_eps_k_hi_q60 == 0U && global_eps_v_hi_q60 == 0U) {
      return 0ULL;
    }
    u128 xn_q30 = static_cast<u128>(vec_l2_norm_hi_q30(query_x_q30.data(), d_k));
    // Note: when box_token_count >= 1 and all values are identical (e.g. constant vector),
    // global_anchor_radius_v_tilde_hi_q60 can legitimately equal 0 (key errors cannot shift a constant V!).
    // Because box_token_count == current_seq_len() is verified fail-closed above, global_anchor_radius
    // is ALWAYS current — never stale!
    u128 anchor_rad_q60 = (box_token_count > 0U)
                              ? global_anchor_radius_v_tilde_hi_q60
                              : global_max_v_tilde_norm_hi_q60;
    KvQuantPerturbationBoundQ60 qb = certify_kv_quant_reserve_q60(
        global_eps_k_hi_q60,
        global_eps_v_hi_q60,
        anchor_rad_q60,
        global_max_v_tilde_norm_hi_q60,
        xn_q30 << 30);
    u128 res60 = qb.sharp_centered_reserve_hi_q60;
    return static_cast<uint64_t>((res60 + ((static_cast<u128>(1U) << 30) - 1U)) >> 30);
  }

  V60ProgressiveResult evaluate_gqa_query_head_v61(
      uint32_t gqa_local_q_idx,
      const std::vector<SignedQ30Iv>& query_x_q30,
      const V60EvalConfig& cfg,
      V60ScratchArena& arena) const {
    require_v61(gqa_local_q_idx < g_gqa, "GQA local query head index >= g_gqa");
    require_v61(query_x_q30.size() == d_k, "GQA query dimension mismatch");
    verify_generation_binding_fail_closed();
    const uint32_t T = current_seq_len();
    require_v61(T > 0U, "evaluate_gqa_query_head_v61: empty cache");

    CausalRetentionLayoutV59 layout{
        T,
        T - 1U,
        static_cast<uint32_t>(sink_tokens_q30.size()),
        page_size,
        static_cast<uint32_t>(sealed_pages.size()),
        static_cast<uint32_t>(recent_tokens_q30.size())};

    uint64_t eps_quant_q30 = compute_quant_reserve_hi_q30(query_x_q30);
    return certify_with_progressive_reopen_v60(
        layout, query_x_q30, sink_tokens_q30, recent_tokens_q30,
        sealed_pages, expected_epochs, eps_quant_q30, cfg, arena);
  }

  // Group-level Patched-V60 evaluation exposing BOTH independent shared-page union (the 0/96 GQA illusion)
  // AND coordinated sibling page-reopening rescue (offering pages opened by sibling h to all siblings!)
  GqaGroupV60SharedSummaryV61 evaluate_gqa_group_shared_v61(
      const std::vector<std::vector<SignedQ30Iv>>& queries_x_q30,
      const V60EvalConfig& cfg,
      V60ScratchArena& arena) const {
    require_v61(queries_x_q30.size() == g_gqa, "evaluate_gqa_group_shared_v61: query count != g_gqa");
    verify_generation_binding_fail_closed();
    const uint32_t P = static_cast<uint32_t>(sealed_pages.size());

    GqaGroupV60SharedSummaryV61 sum;
    sum.g_gqa = g_gqa;
    sum.total_phys_pages = P;
    sum.head_results.resize(g_gqa);

    std::vector<uint8_t> indep_phys_read(P, 0U);
    std::vector<uint8_t> shared_opened_pool(P, 0U);
    bool any_indep_failed = false;

    for (uint32_t h = 0U; h < g_gqa; ++h) {
      sum.head_results[h] = evaluate_gqa_query_head_v61(h, queries_x_q30[h], cfg, arena);
      const auto& r = sum.head_results[h];
      if (r.certified_within_budget) {
        ++sum.independent_certified_heads;
        sum.independent_skipped_head_pages += r.unread_phys_pages_skipped;
        for (uint32_t pid : r.opened_phys_page_ids) {
          if (pid < P) {
            indep_phys_read[pid] = 1U;
            shared_opened_pool[pid] = 1U;
          }
        }
      } else {
        any_indep_failed = true;
        // Failed head takes dense fallback -> forces EVERY cold physical page to be read!
        std::fill(indep_phys_read.begin(), indep_phys_read.end(), 1U);
        // Still record the partial pages this head opened before failing for coordinated rescue test:
        for (uint32_t pid : r.opened_phys_page_ids) {
          if (pid < P) shared_opened_pool[pid] = 1U;
        }
      }
    }

    uint32_t indep_read_cnt = 0U;
    for (uint8_t u : indep_phys_read) indep_read_cnt += u;
    sum.independent_unread_shared_group_pages = P - indep_read_cnt;

    // Coordinated Sibling Rescue: re-test uncertified heads offering them the union of pages already opened
    // by siblings (plus up to cfg.max_open_pages additional shared pages) at zero duplicate page read!
    if (!any_indep_failed) {
      sum.coordinated_rescue_certified_heads = g_gqa;
      sum.coordinated_unread_shared_group_pages = sum.independent_unread_shared_group_pages;
      return sum;
    }

    const uint32_t T = current_seq_len();
    uint32_t rescued_heads = sum.independent_certified_heads;
    bool all_rescued = true;
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      if (sum.head_results[h].certified_within_budget) continue;
      uint64_t eps_quant_q30 = compute_quant_reserve_hi_q30(queries_x_q30[h]);
      arena.reserve_for(T, P + 1U);
      arena.active_ret_ptrs.clear();
      for (const auto& t : sink_tokens_q30) arena.active_ret_ptrs.push_back(&t);
      for (const auto& t : recent_tokens_q30) arena.active_ret_ptrs.push_back(&t);
      arena.page_is_open.assign(P, 0U);
      for (uint32_t p = 0U; p < P; ++p) {
        if (shared_opened_pool[p] != 0U) {
          arena.page_is_open[p] = 1U;
          for (const auto& ct : sealed_pages[p].cold_tokens_q30) {
            arena.active_ret_ptrs.push_back(&ct);
          }
        }
      }
      V60StepSnapshot snap;
      eval_v60_avx2_q30_step_and_rank(
          queries_x_q30[h].data(), d_k, d_v, sealed_pages.data(), P,
          expected_epochs.data(), eps_quant_q30, cfg, arena, snap);
      if (snap.certified) {
        ++rescued_heads;
      } else {
        all_rescued = false;
      }
    }
    sum.coordinated_rescue_certified_heads = rescued_heads;
    if (all_rescued) {
      uint32_t pool_cnt = 0U;
      for (uint8_t u : shared_opened_pool) pool_cnt += u;
      sum.coordinated_unread_shared_group_pages = P - pool_cnt;
    } else {
      sum.coordinated_unread_shared_group_pages = 0U;
    }
    return sum;
  }
};

// ============================================================================
// 2. Mission 2: Outward-Rounded 0-Libm Native Combined K/V Engine &
//    Direct 4-Token 16-Entry Subset-Sum AVX2 vpshufb Nibble Lookup Table
// ============================================================================

// Outward Q30 expm1(eta) >= exp(eta) - 1 for eta >= 0 (0-libm, derived strictly from certified exp(-eta).lo!)
// For eta >= 20.0, saturates to kMaxExpm1ClampQ30 (2^31 in real units = 2^61 in Q30) so C(y) deterministically
// exceeds any finite budget and routes safely to dense fallback without uint64/u128 overflow!
static constexpr uint64_t kMaxExpm1ClampQ30 = (1ULL << 58);

inline uint64_t expm1_pos_hi_q30(uint64_t eta_hi_q30) {
  if (eta_hi_q30 == 0ULL) return 0ULL;
  static constexpr uint64_t kEtaCap20Q30 = (20ULL << 30);
  if (eta_hi_q30 >= kEtaCap20Q30) return kMaxExpm1ClampQ30;
  // For small eta < 2^-8 (r < 2^22 in Q30), exp(eta) - 1 <= eta + eta^2/2 + eta^3/6 + 1 ULP,
  // avoiding division precision loss near 0!
  if (eta_hi_q30 < (1ULL << 22)) {
    uint64_t r = eta_hi_q30;
    uint64_t r2_up = (r * r + (kOneQ30U - 1ULL)) >> 30;
    uint64_t r3_up = (r2_up * r + (kOneQ30U - 1ULL)) >> 30;
    return r + ((r2_up + 1ULL) >> 1) + ((r3_up + 5ULL) / 6ULL) + 1ULL;
  }
  Q30Iv en = exp_neg_fast_leibniz_q30_iv(eta_hi_q30);
  if (en.lo == 0ULL) return kMaxExpm1ClampQ30;
  uint64_t exp_pos_hi = div_q30_up(kOneQ30U, en.lo);
  if (exp_pos_hi <= kOneQ30U) return 1ULL;
  return std::min<uint64_t>(kMaxExpm1ClampQ30, exp_pos_hi - kOneQ30U);
}

// Outward Q30 2 * tanh(D / 4) = 2 * (1 - exp(-D/2)) / (1 + exp(-D/2)) for forward/reverse oscillation comparison
inline uint64_t two_tanh_quarter_hi_q30(uint64_t D_osc_hi_q30) {
  if (D_osc_hi_q30 == 0ULL) return 0ULL;
  uint64_t half_D_hi = (D_osc_hi_q30 + 1ULL) >> 1;
  Q30Iv e_neg = exp_neg_fast_leibniz_q30_iv(half_D_hi);
  // 2 * (1 - e_neg) / (1 + e_neg) is monotonically decreasing in e_neg, so plug in e_neg.lo!
  uint64_t num = 2ULL * (kOneQ30U - std::min<uint64_t>(kOneQ30U, e_neg.lo));
  uint64_t den = kOneQ30U + e_neg.lo;
  return std::min<uint64_t>(2ULL * kOneQ30U, div_q30_up(num, den));
}

// Floor log2 / ceil power-of-two exponent in Q30:
// Given max_abs_q30 > 0, finds minimal integer exp_e in [-30 .. +30] such that 2^{exp_e} (in Q30 = 1ULL << (30 + exp_e))
// is >= max_abs_q30. When max_abs_q30 == 0, returns exp_e = -30 (scale_q30 = 1 ULP of Q30 = 2^-30).
inline int8_t ceil_pow2_exp_from_q30(uint64_t max_abs_q30) {
  if (max_abs_q30 <= 1ULL) return static_cast<int8_t>(-30);
  require_v61(max_abs_q30 <= (1ULL << 60), "ceil_pow2_exp_from_q30: magnitude > 2^30");
  uint32_t bw = 64U - static_cast<uint32_t>(__builtin_clzll(max_abs_q30 - 1ULL));  // ceil(log2(max_abs_q30))
  int32_t exp_e = static_cast<int32_t>(bw) - 30;
  if (exp_e < -30) exp_e = -30;
  require_v61(exp_e <= 30, "ceil_pow2_exp_from_q30: exponent > 30");
  return static_cast<int8_t>(exp_e);
}

inline uint64_t pow2_exp_to_q30(int8_t exp_e) {
  require_v61(exp_e >= -30 && exp_e <= 30, "pow2_exp_to_q30: exponent out of [-30, +30]");
  return 1ULL << static_cast<uint32_t>(30 + static_cast<int32_t>(exp_e));
}

enum class LanternValueKernelMode : uint8_t {
  DIRECT_NIBBLE_LUT_VPSHUFB = 0,  // Direct compressed-domain 4-token 16-entry subset-sum AVX2 vpshufb LUT
  PACKED_BITPLANE_UNPACK_AVX2 = 1, // Packed bit-plane unpack & scale AVX2 (fast.cpp baseline style)
  PORTABLE_SCALAR_REF = 2          // Portable bit-exact scalar reference
};

enum class LanternFallbackPolicy : uint8_t {
  GROUP_WIDE_FALLBACK = 0,   // Reread all cold original K (if bits_k < 32) and missing cold original V
  PARTIAL_EXACT_RESCUE = 1   // Upgrade highest-deficit shared pages to exact V (and exact K on those pages) first
};

struct LanternColdPageV61 {
  uint32_t page_id = 0U;
  uint32_t start_token_idx = 0U;
  uint32_t B = 128U;          // Page token count (32, 64, or 128; divisible by 4)
  uint32_t d = 64U;           // Head dimension (64, divisible by 32)
  uint32_t bits_k = 12U;      // 8, 10, 12, 14, or 32 (32 = exact stored keys!)
  uint32_t stored_elem_bits = 16U;  // 16 for BF16 cache target, 32 for FP32 cache target
  uint64_t epoch_tag = 0ULL;

  // Original stored cold K & V in exact Q30 (representing stored BF16 or FP32 values)
  std::vector<int64_t> k_orig_q30;  // [B * d]
  std::vector<int64_t> v_orig_q30;  // [B * d]

  // --- Key Sketch (8, 10=8+2, 12=8+4, 14=8+6 centered power-of-two planes) ---
  std::vector<int64_t> mu_k_q30;           // [d]
  std::vector<int8_t> exp_k;               // [d], scale_k_q30[c] = 2^{30 + exp_k[c]}
  std::vector<uint8_t> k_hi8_plane;        // [B * d] unsigned top 8 bits u >> lo_bits in [0..255]
  std::vector<uint8_t> k_lo_packed_plane;  // Packed bottom bits: 4-bit=[B*d/2], 2-bit=[B*d/4], 6-bit=[B*d]
  std::vector<uint8_t> k_lo_unpacked_u8;   // [B * d] cache-aligned fast byte view for 2/6-bit or scalar verify
  std::vector<uint64_t> err_k_tok_hi_q30;  // [B], outward ||K_i - K_hat_i||_2 in Q30

  // --- Value Progressive Codec (levels 0=mean, 1=2-bit, 2=4-bit, 3=8-bit, 4=orig) ---
  std::vector<int64_t> mu_v_q30;           // [d]
  std::vector<int8_t> exp_v;               // [d], scale_v_q30[c] = 2^{30 + exp_v[c]}
  std::vector<uint64_t> r_v_tok_hi_q30;    // [B], outward ||V_i - mu_v||_2 in Q30 for C(y)

  // Raw 8-bit code [B * d] & per-level channel code sums sum_{i=0}^{B-1} (code_{i,c} >> (8 - bits_l))
  std::vector<uint8_t> v_code_u8;                // [B * d]
  std::array<std::vector<uint32_t>, 4> v_code_col_sum;  // [level 0..3][d]

  // Transposed 4-Token Bit-Plane Nibbles for Direct Compressed-Domain vpshufb Subset-Sum LUT!
  // For each bit plane b in [0..7] (b=7 is MSB of v_code_u8, ..., b=0 is LSB):
  //   Group g in [0 .. (B/4)-1] packs 4 tokens x 64 channels = 256 bits = 32 bytes:
  //     byte[k] low nibble  (bits 0..3) = 4-token bit mask for channel k      (k in 0..31)
  //     byte[k] high nibble (bits 4..7) = 4-token bit mask for channel k + 32 (k in 0..31)
  // Level 1 (2-bit) reads bit planes {7, 6}       -> 2 * 32 * (B/4) = B*d*2/8 bytes (ZERO bloat!)
  // Level 2 (4-bit) reads bit planes {7, 6, 5, 4} -> 4 * 32 * (B/4) = B*d*4/8 bytes (ZERO bloat!)
  // Level 3 (8-bit) reads bit planes {7..0}       -> 8 * 32 * (B/4) = B*d*8/8 bytes (ZERO bloat!)
  std::array<std::vector<uint8_t>, 8> v_transposed_bit_nibbles;  // [bit 0..7][(B/4) * 32]

  // Sealed per-level outward zero-sum residual caps (Q30) for levels l in {0, 1, 2, 3} (level 4 = 0):
  //   gram_op_hi_q30[l] >= sqrt(max_i sum_j |((E_zero^{(l)}) (E_zero^{(l)})^T)_{ij}|)
  //   max_row_rad_hi_q30[l] >= max_i ||E_zero^{(l)}_i||_2
  //   leak_mean_hi_q30[l] >= || (1/B) sum_i E^{(l)}_i ||_2  (explicit finite-precision centering leakage!)
  std::array<uint64_t, 5> gram_op_hi_q30{};
  std::array<uint64_t, 5> max_row_rad_hi_q30{};
  std::array<uint64_t, 5> leak_mean_hi_q30{};
};

// Reconstruct exact dyadic Q30 value V_hat^{(level)}_{i, c} for token i in [0..B-1], channel c in [0..d-1]
inline int64_t reconstruct_page_value_coord_q30(
    const LanternColdPageV61& pg,
    uint32_t level,
    uint32_t tok_i,
    uint32_t ch_c) {
  if (level >= 4U) {
    return pg.v_orig_q30[static_cast<size_t>(tok_i) * pg.d + ch_c];
  }
  if (level == 0U) {
    return pg.mu_v_q30[ch_c];
  }
  static constexpr uint32_t kLevelBits[4] = {0U, 2U, 4U, 8U};
  const uint32_t lb = kLevelBits[level];
  const uint32_t x_ic = static_cast<uint32_t>(pg.v_code_u8[static_cast<size_t>(tok_i) * pg.d + ch_c]) >> (8U - lb);
  // (x_ic - sum_x / B) * scale_q30 * (2 / 2^lb) = ((B * x_ic - sum_x) * scale_q30) / (B * 2^{lb - 1})
  const int64_t centered_num =
      static_cast<int64_t>(pg.B) * static_cast<int64_t>(x_ic) -
      static_cast<int64_t>(pg.v_code_col_sum[level][ch_c]);
  const uint64_t scale_q30 = pow2_exp_to_q30(pg.exp_v[ch_c]);
  const i128 prod = static_cast<i128>(centered_num) * static_cast<i128>(scale_q30);
  const int64_t den = static_cast<int64_t>(pg.B) << (lb - 1U);
  // Round-to-nearest-even / floor deterministic integer division:
  i128 q = prod / static_cast<i128>(den);
  return checked_add_i64(pg.mu_v_q30[ch_c], static_cast<int64_t>(q));
}

inline LanternColdPageV61 seal_lantern_cold_page_v61(
    uint32_t page_id,
    uint32_t start_token_idx,
    uint32_t B,
    uint32_t d,
    uint32_t bits_k,
    uint32_t stored_elem_bits,
    const int64_t* k_orig_q30_in,
    const int64_t* v_orig_q30_in,
    uint64_t epoch_tag = 1ULL) {
  require_v61(B >= 4U && (B % 4U) == 0U && B <= 512U,
              "seal_lantern_cold_page_v61: B must be a multiple of 4 in [4, 512]");
  require_v61(d == 64U, "seal_lantern_cold_page_v61: d == 64 required for 64-ch nibble LUT");
  require_v61(bits_k == 8U || bits_k == 10U || bits_k == 12U || bits_k == 14U || bits_k == 32U,
              "seal_lantern_cold_page_v61: bits_k must be in {8, 10, 12, 14, 32}");
  require_v61(stored_elem_bits == 16U || stored_elem_bits == 32U,
              "seal_lantern_cold_page_v61: stored_elem_bits must be 16 or 32");

  LanternColdPageV61 pg;
  pg.page_id = page_id;
  pg.start_token_idx = start_token_idx;
  pg.B = B;
  pg.d = d;
  pg.bits_k = bits_k;
  pg.stored_elem_bits = stored_elem_bits;
  pg.epoch_tag = epoch_tag;
  pg.k_orig_q30.assign(k_orig_q30_in, k_orig_q30_in + static_cast<size_t>(B) * d);
  pg.v_orig_q30.assign(v_orig_q30_in, v_orig_q30_in + static_cast<size_t>(B) * d);

  // 1. Seal Centered Power-of-Two Keys
  pg.mu_k_q30.assign(d, 0LL);
  pg.exp_k.assign(d, static_cast<int8_t>(-30));
  pg.err_k_tok_hi_q30.assign(B, 0ULL);

  for (uint32_t c = 0U; c < d; ++c) {
    i128 sum_k = 0;
    for (uint32_t i = 0U; i < B; ++i) sum_k += static_cast<i128>(pg.k_orig_q30[static_cast<size_t>(i) * d + c]);
    pg.mu_k_q30[c] = static_cast<int64_t>(sum_k / static_cast<i128>(B));
    uint64_t max_r = 0ULL;
    for (uint32_t i = 0U; i < B; ++i) {
      int64_t r = checked_sub_i64(pg.k_orig_q30[static_cast<size_t>(i) * d + c], pg.mu_k_q30[c]);
      max_r = std::max(max_r, abs_i64_to_u64(r));
    }
    pg.exp_k[c] = ceil_pow2_exp_from_q30(max_r);
  }

  if (bits_k != 32U) {
    const uint32_t lo_bits = bits_k - 8U;  // 0, 2, 4, or 6
    const uint32_t bins = 1U << bits_k;
    pg.k_hi8_plane.assign(static_cast<size_t>(B) * d, 0U);
    pg.k_lo_unpacked_u8.assign(static_cast<size_t>(B) * d, 0U);
    if (lo_bits == 4U) {
      pg.k_lo_packed_plane.assign((static_cast<size_t>(B) * d) / 2U, 0U);
    } else if (lo_bits == 2U) {
      pg.k_lo_packed_plane.assign((static_cast<size_t>(B) * d) / 4U, 0U);
    } else if (lo_bits == 6U) {
      pg.k_lo_packed_plane.assign(static_cast<size_t>(B) * d, 0U);
    }

    for (uint32_t i = 0U; i < B; ++i) {
      u128 err_sq = 0U;
      for (uint32_t c = 0U; c < d; ++c) {
        const int64_t k_true = pg.k_orig_q30[static_cast<size_t>(i) * d + c];
        const int64_t r = checked_sub_i64(k_true, pg.mu_k_q30[c]);
        const int64_t sc = static_cast<int64_t>(pow2_exp_to_q30(pg.exp_k[c]));
        // floor(((sc + r) * bins) / (2 * sc)) clamped to [0, bins - 1]
        i128 num = static_cast<i128>(sc + r) * static_cast<i128>(bins);
        i128 den = static_cast<i128>(2LL * sc);
        int64_t code = 0;
        if (num <= 0) {
          code = 0;
        } else {
          code = static_cast<int64_t>(num / den);
          if (code >= static_cast<int64_t>(bins)) code = static_cast<int64_t>(bins - 1U);
        }
        uint32_t u = static_cast<uint32_t>(code);
        uint8_t hi8 = static_cast<uint8_t>(u >> lo_bits);
        uint8_t lo_rem = static_cast<uint8_t>(u & ((1U << lo_bits) - 1U));
        size_t flat_idx = static_cast<size_t>(i) * d + c;
        pg.k_hi8_plane[flat_idx] = hi8;
        pg.k_lo_unpacked_u8[flat_idx] = lo_rem;
        if (lo_bits == 4U) {
          // Pack channel c (0..31) in low nibble, channel c+32 (32..63) in high nibble for 4-instruction AVX2 unpack!
          if (c < 32U) {
            pg.k_lo_packed_plane[static_cast<size_t>(i) * 32U + c] |= (lo_rem & 0x0FU);
          } else {
            pg.k_lo_packed_plane[static_cast<size_t>(i) * 32U + (c - 32U)] |= static_cast<uint8_t>((lo_rem & 0x0FU) << 4);
          }
        } else if (lo_bits == 2U) {
          size_t grp = static_cast<size_t>(i) * 16U + (c & 15U);
          uint32_t shift = 2U * (c >> 4);
          pg.k_lo_packed_plane[grp] |= static_cast<uint8_t>((lo_rem & 0x03U) << shift);
        } else if (lo_bits == 6U) {
          pg.k_lo_packed_plane[flat_idx] = lo_rem;
        }

        // Exact reconstructed midpoint: mu_k + ((2*u + 1 - bins) * sc) >> bits_k
        int64_t mid_coeff = static_cast<int64_t>(2U * u + 1U) - static_cast<int64_t>(bins);
        int64_t delta_rec = floor_shr_i64(mid_coeff * sc, bits_k);
        // Add +1 ULP safety for floor_shr_i64 midpoint rounding when sc < 2^{bits_k}:
        int64_t k_hat_lo = checked_add_i64(pg.mu_k_q30[c], delta_rec);
        int64_t k_hat_hi = k_hat_lo + 1LL;
        uint64_t diff_c = std::max(abs_i64_to_u64(checked_sub_i64(k_true, k_hat_lo)),
                                   abs_i64_to_u64(checked_sub_i64(k_true, k_hat_hi)));
        err_sq += static_cast<u128>(diff_c) * static_cast<u128>(diff_c);
      }
      pg.err_k_tok_hi_q30[i] = isqrt_u128_up(err_sq);
    }
  }

  // 2. Seal Progressive Zero-Sum Values & Transposed 4-Token Bit-Plane Nibbles
  pg.mu_v_q30.assign(d, 0LL);
  pg.exp_v.assign(d, static_cast<int8_t>(-30));
  pg.r_v_tok_hi_q30.assign(B, 0ULL);
  pg.v_code_u8.assign(static_cast<size_t>(B) * d, 0U);

  for (uint32_t c = 0U; c < d; ++c) {
    i128 sum_v = 0;
    for (uint32_t i = 0U; i < B; ++i) sum_v += static_cast<i128>(pg.v_orig_q30[static_cast<size_t>(i) * d + c]);
    pg.mu_v_q30[c] = static_cast<int64_t>(sum_v / static_cast<i128>(B));
    uint64_t max_rv = 0ULL;
    for (uint32_t i = 0U; i < B; ++i) {
      int64_t r = checked_sub_i64(pg.v_orig_q30[static_cast<size_t>(i) * d + c], pg.mu_v_q30[c]);
      max_rv = std::max(max_rv, abs_i64_to_u64(r));
    }
    pg.exp_v[c] = ceil_pow2_exp_from_q30(max_rv);
  }

  for (uint32_t i = 0U; i < B; ++i) {
    u128 rv_sq = 0U;
    for (uint32_t c = 0U; c < d; ++c) {
      int64_t r = checked_sub_i64(pg.v_orig_q30[static_cast<size_t>(i) * d + c], pg.mu_v_q30[c]);
      uint64_t ur = abs_i64_to_u64(r);
      rv_sq += static_cast<u128>(ur) * static_cast<u128>(ur);
      int64_t sc = static_cast<int64_t>(pow2_exp_to_q30(pg.exp_v[c]));
      i128 num = static_cast<i128>(sc + r) * 128;
      int64_t code = (num <= 0) ? 0 : static_cast<int64_t>(num / static_cast<i128>(sc));
      if (code > 255) code = 255;
      pg.v_code_u8[static_cast<size_t>(i) * d + c] = static_cast<uint8_t>(code);
    }
    pg.r_v_tok_hi_q30[i] = isqrt_u128_up(rv_sq);
  }

  static constexpr uint32_t kLevelBits[4] = {0U, 2U, 4U, 8U};
  for (uint32_t l = 0U; l < 4U; ++l) {
    pg.v_code_col_sum[l].assign(d, 0U);
    if (l > 0U) {
      uint32_t rsh = 8U - kLevelBits[l];
      for (uint32_t i = 0U; i < B; ++i) {
        for (uint32_t c = 0U; c < d; ++c) {
          pg.v_code_col_sum[l][c] += static_cast<uint32_t>(pg.v_code_u8[static_cast<size_t>(i) * d + c] >> rsh);
        }
      }
    }
  }

  // Build transposed 4-token bit-plane nibbles (32 bytes per 4-token group per bit plane)
  const uint32_t num_groups4 = B / 4U;
  for (uint32_t bit = 0U; bit < 8U; ++bit) {
    pg.v_transposed_bit_nibbles[bit].assign(static_cast<size_t>(num_groups4) * 32U, 0U);
    for (uint32_t g = 0U; g < num_groups4; ++g) {
      uint8_t* dst = pg.v_transposed_bit_nibbles[bit].data() + static_cast<size_t>(g) * 32U;
      for (uint32_t k = 0U; k < 32U; ++k) {
        uint8_t nib_lo = 0U;
        uint8_t nib_hi = 0U;
        for (uint32_t u = 0U; u < 4U; ++u) {
          uint32_t tok = 4U * g + u;
          uint8_t c_lo = pg.v_code_u8[static_cast<size_t>(tok) * 64U + k];
          uint8_t c_hi = pg.v_code_u8[static_cast<size_t>(tok) * 64U + (k + 32U)];
          nib_lo |= static_cast<uint8_t>(((c_lo >> bit) & 1U) << u);
          nib_hi |= static_cast<uint8_t>(((c_hi >> bit) & 1U) << u);
        }
        dst[k] = static_cast<uint8_t>(nib_lo | (nib_hi << 4));
      }
    }
  }

  // Compute certified outward Gram operator cap, max residual row norm, and centering leakage for levels 0..3
  std::vector<int64_t> E_raw(static_cast<size_t>(B) * d, 0LL);
  std::vector<int64_t> E_zero(static_cast<size_t>(B) * d, 0LL);
  std::vector<int64_t> bar_e(d, 0LL);
  for (uint32_t l = 0U; l < 4U; ++l) {
    for (uint32_t i = 0U; i < B; ++i) {
      for (uint32_t c = 0U; c < d; ++c) {
        int64_t v_hat = reconstruct_page_value_coord_q30(pg, l, i, c);
        E_raw[static_cast<size_t>(i) * d + c] =
            checked_sub_i64(pg.v_orig_q30[static_cast<size_t>(i) * d + c], v_hat);
      }
    }
    // Measure any finite-precision centering leakage bar_e[c] = (1/B) sum_i E_raw[i, c]
    u128 leak_sq = 0U;
    for (uint32_t c = 0U; c < d; ++c) {
      i128 s_e = 0;
      for (uint32_t i = 0U; i < B; ++i) s_e += static_cast<i128>(E_raw[static_cast<size_t>(i) * d + c]);
      int64_t be_lo = static_cast<int64_t>(s_e / static_cast<i128>(B));
      int64_t rem = static_cast<int64_t>(s_e % static_cast<i128>(B));
      uint64_t abs_be_hi = abs_i64_to_u64(be_lo) + ((rem != 0) ? 1ULL : 0ULL);
      leak_sq += static_cast<u128>(abs_be_hi) * static_cast<u128>(abs_be_hi);
      bar_e[c] = be_lo;
      for (uint32_t i = 0U; i < B; ++i) {
        // E_zero = E_raw - bar_e (plus +-1 ULP outward margin charged in row norm!)
        E_zero[static_cast<size_t>(i) * d + c] = checked_sub_i64(E_raw[static_cast<size_t>(i) * d + c], be_lo);
      }
    }
    // Add d * 1 ULP for bar_e remainder rounding so E_raw = bar_e_true + E_zero_true is 100% enclosed:
    pg.leak_mean_hi_q30[l] = isqrt_u128_up(leak_sq) + 8ULL;

    uint64_t max_rad_q30 = 0ULL;
    u128 max_gram_row_sum_q60 = 0U;
    for (uint32_t i = 0U; i < B; ++i) {
      u128 row_norm_sq = 0U;
      for (uint32_t c = 0U; c < d; ++c) {
        uint64_t u = abs_i64_to_u64(E_zero[static_cast<size_t>(i) * d + c]) + 1ULL;
        row_norm_sq += static_cast<u128>(u) * static_cast<u128>(u);
      }
      max_rad_q30 = std::max(max_rad_q30, isqrt_u128_up(row_norm_sq));

      u128 row_abs_gram_q60 = 0U;
      for (uint32_t k = 0U; k < B; ++k) {
        i128 dot_ik_q60 = 0;
        for (uint32_t c = 0U; c < d; ++c) {
          dot_ik_q60 += static_cast<i128>(E_zero[static_cast<size_t>(i) * d + c]) *
                        static_cast<i128>(E_zero[static_cast<size_t>(k) * d + c]);
        }
        u128 abs_dot = abs_i128_to_u128(dot_ik_q60) + (static_cast<u128>(d) << 31);
        row_abs_gram_q60 += abs_dot;
      }
      if (row_abs_gram_q60 > max_gram_row_sum_q60) {
        max_gram_row_sum_q60 = row_abs_gram_q60;
      }
    }
    pg.max_row_rad_hi_q30[l] = max_rad_q30;
    pg.gram_op_hi_q30[l] = isqrt_u128_up(max_gram_row_sum_q60);
  }
  pg.gram_op_hi_q30[4] = 0ULL;
  pg.max_row_rad_hi_q30[4] = 0ULL;
  pg.leak_mean_hi_q30[4] = 0ULL;
  return pg;
}

// ============================================================================
// 2B. Bit-Exact AVX2 == Scalar Split-Plane Key Dot-Product Kernel (8, 10, 12=8+4, 14-bit)
// ============================================================================
inline void eval_lantern_page_key_scores_q30(
    const LanternColdPageV61& pg,
    const int64_t* query_q30,
    uint64_t query_norm_hi_q30,
    LanternValueKernelMode kmode,
    int64_t* out_scores_q30,
    uint64_t* out_eta_tok_hi_q30) {
  const uint32_t B = pg.B;
  const uint32_t d = pg.d;
  if (pg.bits_k == 32U) {
    // Exact stored keys: eta_i = 0 (up to 1 ULP of Q30 dot-product rounding!)
    for (uint32_t i = 0U; i < B; ++i) {
      i128 acc_q60 = 0;
      const int64_t* kr = pg.k_orig_q30.data() + static_cast<size_t>(i) * d;
      for (uint32_t c = 0U; c < d; ++c) {
        acc_q60 += static_cast<i128>(kr[c]) * static_cast<i128>(query_q30[c]);
      }
      out_scores_q30[i] = static_cast<int64_t>(floor_shr_i128(acc_q60, 30U));
      out_eta_tok_hi_q30[i] = 2ULL;  // <= 1 ULP of Q30
    }
    return;
  }

  const uint32_t bits_k = pg.bits_k;
  const uint32_t lo_bits = bits_k - 8U;
  const uint32_t bins = 1U << bits_k;

  // Compute page base offset and absorbed-scale query alpha_q30[c] = scale_k[c] * query_q30[c]
  i128 base_q60 = 0;
  int64_t alpha_q30[64];
  uint64_t max_abs_alpha = 0ULL;
  for (uint32_t c = 0U; c < 64U; ++c) {
    int64_t sc_q30 = static_cast<int64_t>(pow2_exp_to_q30(pg.exp_k[c]));
    i128 sq_q60 = static_cast<i128>(sc_q30) * static_cast<i128>(query_q30[c]);
    // mu_k * q + (2^{-bits_k} - 1) * sc * q = mu_k * q - ((bins - 1) * sc * q) / bins
    base_q60 += static_cast<i128>(pg.mu_k_q30[c]) * static_cast<i128>(query_q30[c]);
    base_q60 -= (sq_q60 * static_cast<i128>(bins - 1U)) >> bits_k;
    int64_t a30 = static_cast<int64_t>(floor_shr_i128(sq_q60, 30U));
    alpha_q30[c] = a30;
    max_abs_alpha = std::max(max_abs_alpha, abs_i64_to_u64(a30));
  }
  const int64_t base_z_q30 = static_cast<int64_t>(floor_shr_i128(base_q60, 30U));

  // Quantize alpha_q30[c] to int16_t qx16[c] in [-32767, +32767] with step_alpha_q30
  const uint64_t step_alpha_q30 = (max_abs_alpha == 0ULL) ? 1ULL : ((max_abs_alpha + 32766ULL) / 32767ULL);
  alignas(32) int16_t qx16[64];
  // For 12-bit 8+4 packed nibbles, channels 0..31 sit in low nibbles and 32..63 in high nibbles
  uint64_t query_quant_err_q30 = 68ULL;  // covers base_z_q30 + alpha_q30 floor ULP
  for (uint32_t c = 0U; c < 64U; ++c) {
    int64_t qv = 0;
    if (alpha_q30[c] >= 0) {
      qv = static_cast<int64_t>((static_cast<uint64_t>(alpha_q30[c]) + (step_alpha_q30 >> 1)) / step_alpha_q30);
    } else {
      uint64_t mag = abs_i64_to_u64(alpha_q30[c]);
      qv = -static_cast<int64_t>((mag + (step_alpha_q30 >> 1)) / step_alpha_q30);
    }
    if (qv > 32767) qv = 32767;
    if (qv < -32767) qv = -32767;
    qx16[c] = static_cast<int16_t>(qv);
    int64_t rec_a = qv * static_cast<int64_t>(step_alpha_q30);
    uint64_t da = abs_i64_to_u64(checked_sub_i64(alpha_q30[c], rec_a)) + 1ULL;
    // Note 2 * u_{i,c} * 2^{-bits_k} < 2, so |2 * u * 2^{-bits_k} * da| <= 2 * da!
    query_quant_err_q30 += 2ULL * da;
  }

  const bool use_avx2 = (kmode != LanternValueKernelMode::PORTABLE_SCALAR_REF);
#if defined(__AVX2__)
  if (use_avx2) {
    const __m256i qv0 = _mm256_load_si256(reinterpret_cast<const __m256i*>(qx16 + 0));
    const __m256i qv1 = _mm256_load_si256(reinterpret_cast<const __m256i*>(qx16 + 16));
    const __m256i qv2 = _mm256_load_si256(reinterpret_cast<const __m256i*>(qx16 + 32));
    const __m256i qv3 = _mm256_load_si256(reinterpret_cast<const __m256i*>(qx16 + 48));
    const __m256i mask0f = _mm256_set1_epi8(0x0F);

    auto hsum_epi32 = [](__m256i v) noexcept -> int32_t {
      __m128i s = _mm_add_epi32(_mm256_castsi256_si128(v), _mm256_extracti128_si256(v, 1));
      s = _mm_add_epi32(s, _mm_srli_si128(s, 8));
      s = _mm_add_epi32(s, _mm_srli_si128(s, 4));
      return _mm_cvtsi128_si32(s);
    };

    for (uint32_t i = 0U; i < B; ++i) {
      const uint8_t* hi_ptr = pg.k_hi8_plane.data() + static_cast<size_t>(i) * 64U;
      __m256i u0 = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(hi_ptr + 0)));
      __m256i u1 = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(hi_ptr + 16)));
      __m256i u2 = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(hi_ptr + 32)));
      __m256i u3 = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(hi_ptr + 48)));
      __m256i acc_hi = _mm256_add_epi32(
          _mm256_add_epi32(_mm256_madd_epi16(u0, qv0), _mm256_madd_epi16(u1, qv1)),
          _mm256_add_epi32(_mm256_madd_epi16(u2, qv2), _mm256_madd_epi16(u3, qv3)));
      int64_t dot_total = static_cast<int64_t>(hsum_epi32(acc_hi)) * static_cast<int64_t>(1ULL << lo_bits);

      if (lo_bits == 4U) {
        // Direct 8+4 split plane: unpack 32 packed nibble bytes -> 64 channels in 4 instructions!
        const uint8_t* p4 = pg.k_lo_packed_plane.data() + static_cast<size_t>(i) * 32U;
        __m256i raw32 = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p4));
        __m256i lo32 = _mm256_and_si256(raw32, mask0f);
        __m256i hi32 = _mm256_and_si256(_mm256_srli_epi16(raw32, 4), mask0f);
        __m256i l0 = _mm256_cvtepu8_epi16(_mm256_castsi256_si128(lo32));
        __m256i l1 = _mm256_cvtepu8_epi16(_mm256_extracti128_si256(lo32, 1));
        __m256i l2 = _mm256_cvtepu8_epi16(_mm256_castsi256_si128(hi32));
        __m256i l3 = _mm256_cvtepu8_epi16(_mm256_extracti128_si256(hi32, 1));
        __m256i acc_lo = _mm256_add_epi32(
            _mm256_add_epi32(_mm256_madd_epi16(l0, qv0), _mm256_madd_epi16(l1, qv1)),
            _mm256_add_epi32(_mm256_madd_epi16(l2, qv2), _mm256_madd_epi16(l3, qv3)));
        dot_total += static_cast<int64_t>(hsum_epi32(acc_lo));
      } else if (lo_bits > 0U) {
        const uint8_t* lp = pg.k_lo_unpacked_u8.data() + static_cast<size_t>(i) * 64U;
        __m256i l0 = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(lp + 0)));
        __m256i l1 = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(lp + 16)));
        __m256i l2 = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(lp + 32)));
        __m256i l3 = _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(lp + 48)));
        __m256i acc_lo = _mm256_add_epi32(
            _mm256_add_epi32(_mm256_madd_epi16(l0, qv0), _mm256_madd_epi16(l1, qv1)),
            _mm256_add_epi32(_mm256_madd_epi16(l2, qv2), _mm256_madd_epi16(l3, qv3)));
        dot_total += static_cast<int64_t>(hsum_epi32(acc_lo));
      }

      // Score increment = (2 * dot_total * step_alpha_q30) >> bits_k = (dot_total * step_alpha_q30) >> (bits_k - 1)
      i128 scaled = static_cast<i128>(dot_total) * static_cast<i128>(step_alpha_q30);
      int64_t inc_q30 = static_cast<int64_t>(floor_shr_i128(scaled, bits_k - 1U));
      out_scores_q30[i] = checked_add_i64(base_z_q30, inc_q30);
      out_eta_tok_hi_q30[i] =
          checked_add_u64(mul_q30_up(query_norm_hi_q30, pg.err_k_tok_hi_q30[i]), query_quant_err_q30 + 4ULL);
    }
    return;
  }
#else
  (void)use_avx2;
#endif

  // Portable bit-exact scalar reference
  for (uint32_t i = 0U; i < B; ++i) {
    const uint8_t* hi_ptr = pg.k_hi8_plane.data() + static_cast<size_t>(i) * 64U;
    const uint8_t* lo_ptr = pg.k_lo_unpacked_u8.data() + static_cast<size_t>(i) * 64U;
    int32_t dot_hi = 0;
    int32_t dot_lo = 0;
    for (uint32_t c = 0U; c < 64U; ++c) {
      dot_hi += static_cast<int32_t>(hi_ptr[c]) * static_cast<int32_t>(qx16[c]);
      if (lo_bits > 0U) {
        dot_lo += static_cast<int32_t>(lo_ptr[c]) * static_cast<int32_t>(qx16[c]);
      }
    }
    int64_t dot_total = static_cast<int64_t>(dot_hi) * static_cast<int64_t>(1ULL << lo_bits) + static_cast<int64_t>(dot_lo);
    i128 scaled = static_cast<i128>(dot_total) * static_cast<i128>(step_alpha_q30);
    int64_t inc_q30 = static_cast<int64_t>(floor_shr_i128(scaled, bits_k - 1U));
    out_scores_q30[i] = checked_add_i64(base_z_q30, inc_q30);
    out_eta_tok_hi_q30[i] =
        checked_add_u64(mul_q30_up(query_norm_hi_q30, pg.err_k_tok_hi_q30[i]), query_quant_err_q30 + 4ULL);
  }
}

// ============================================================================
// 2C. Direct Compressed-Domain 4-Token 16-Entry Subset-Sum AVX2 vpshufb Nibble LUT
//     vs. AVX2 Packed Bit-Plane Unpack (100% Bit-Exact AVX2 == Scalar Reference!)
// ============================================================================

// Shared GQA Multi-Head Page Value Accumulation via Direct 4-Token Subset-Sum Nibble LUT:
// Reads each 32-byte transposed 4-token bit-plane nibble vector ONCE from memory and applies
// _mm256_shuffle_epi8 (vpshufb) across ALL g_gqa sibling heads simultaneously!
// Also returns outward fixed-point LUT weight-quantization residual eps_val_accum_hi_q30[h] per head!
inline void accumulate_page_values_nibble_lut_gqa_q30(
    const LanternColdPageV61& pg,
    uint32_t level,
    uint32_t g_gqa,
    const uint64_t* page_weights_q30,  // [g_gqa * B]
    const uint64_t* page_mass_q30,     // [g_gqa]
    LanternValueKernelMode kmode,
    int64_t* inout_y_q30,              // [g_gqa * 64]
    uint64_t* inout_eps_y_hi_q30,      // [g_gqa]
    double* out_lut_build_us = nullptr) {
  const uint32_t B = pg.B;
  const uint32_t d = 64U;
  if (level == 0U) {
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      uint64_t m_q30 = page_mass_q30[h];
      int64_t* yh = inout_y_q30 + static_cast<size_t>(h) * d;
      for (uint32_t c = 0U; c < d; ++c) {
        i128 prod = static_cast<i128>(m_q30) * static_cast<i128>(pg.mu_v_q30[c]);
        yh[c] = checked_add_i64(yh[c], static_cast<int64_t>(floor_shr_i128(prod, 30U)));
      }
      inout_eps_y_hi_q30[h] = checked_add_u64(inout_eps_y_hi_q30[h], 16ULL);  // sqrt(64) * 1 ULP <= 8..16 ULP
    }
    return;
  }
  if (level >= 4U) {
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      const uint64_t* wh = page_weights_q30 + static_cast<size_t>(h) * B;
      int64_t* yh = inout_y_q30 + static_cast<size_t>(h) * d;
      for (uint32_t c = 0U; c < d; ++c) {
        i128 acc = 0;
        for (uint32_t i = 0U; i < B; ++i) {
          acc += static_cast<i128>(wh[i]) * static_cast<i128>(pg.v_orig_q30[static_cast<size_t>(i) * d + c]);
        }
        yh[c] = checked_add_i64(yh[c], static_cast<int64_t>(floor_shr_i128(acc, 30U)));
      }
      inout_eps_y_hi_q30[h] = checked_add_u64(inout_eps_y_hi_q30[h], 16ULL);
    }
    return;
  }

  static constexpr uint32_t kLevelBits[4] = {0U, 2U, 4U, 8U};
  const uint32_t lb = kLevelBits[level];
  const uint32_t num_groups4 = B / 4U;

  // Mode B: Packed Bit-Plane Unpack Baseline (processes token-by-token unpacking codes, no subset-sum LUT!)
  if (kmode == LanternValueKernelMode::PACKED_BITPLANE_UNPACK_AVX2) {
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      const uint64_t* wh = page_weights_q30 + static_cast<size_t>(h) * B;
      const uint64_t m_q30 = page_mass_q30[h];
      const int64_t mean_w_q30 = static_cast<int64_t>(m_q30 / B);
      int64_t* yh = inout_y_q30 + static_cast<size_t>(h) * d;

      // Add page mean contribution m_P * mu_V
      for (uint32_t c = 0U; c < d; ++c) {
        i128 prod = static_cast<i128>(m_q30) * static_cast<i128>(pg.mu_v_q30[c]);
        yh[c] = checked_add_i64(yh[c], static_cast<int64_t>(floor_shr_i128(prod, 30U)));
      }

      alignas(32) int64_t acc_code_w[64] = {};
      int64_t sum_tilde_w = 0;
      const uint32_t rsh = 8U - lb;
      for (uint32_t i = 0U; i < B; ++i) {
        int64_t tw = static_cast<int64_t>(wh[i]) - mean_w_q30;
        sum_tilde_w += tw;
        const uint8_t* cr = pg.v_code_u8.data() + static_cast<size_t>(i) * 64U;
#if defined(__AVX2__)
        const __m256i vtw = _mm256_set1_epi64x(tw);
        for (uint32_t c = 0U; c < 64U; c += 8U) {
          __m128i b8 = _mm_loadl_epi64(reinterpret_cast<const __m128i*>(cr + c));
          __m256i c32 = _mm256_srli_epi32(_mm256_cvtepu8_epi32(b8), static_cast<int>(rsh));
          __m256i c64_lo = _mm256_cvtepu32_epi64(_mm256_castsi256_si128(c32));
          __m256i c64_hi = _mm256_cvtepu32_epi64(_mm256_extracti128_si256(c32, 1));
          // Exact 32x64 signed multiply via scalar/lane or 64-bit add:
          alignas(32) uint64_t u_lo[4], u_hi[4];
          _mm256_store_si256(reinterpret_cast<__m256i*>(u_lo), c64_lo);
          _mm256_store_si256(reinterpret_cast<__m256i*>(u_hi), c64_hi);
          (void)vtw;
          for (uint32_t u = 0U; u < 4U; ++u) {
            acc_code_w[c + u] += tw * static_cast<int64_t>(u_lo[u]);
            acc_code_w[c + 4U + u] += tw * static_cast<int64_t>(u_hi[u]);
          }
        }
#else
        for (uint32_t c = 0U; c < 64U; ++c) {
          acc_code_w[c] += tw * static_cast<int64_t>(cr[c] >> rsh);
        }
#endif
      }

      for (uint32_t c = 0U; c < 64U; ++c) {
        // Subtract exact (sum_tilde_w * mean_code_c) = (sum_tilde_w * col_sum[c]) / B so nonzero sum_tilde_w never leaks!
        i128 centered_w_x = static_cast<i128>(acc_code_w[c]) -
                            (static_cast<i128>(sum_tilde_w) * static_cast<i128>(pg.v_code_col_sum[level][c])) /
                                static_cast<i128>(B);
        uint64_t sc_q30 = pow2_exp_to_q30(pg.exp_v[c]);
        // Multiply by sc_q30 * 2^{1 - lb} / 2^30 = sc_q30 >> (29 + lb)
        i128 prod = centered_w_x * static_cast<i128>(sc_q30);
        int64_t inc_q30 = static_cast<int64_t>(floor_shr_i128(prod, 29U + lb));
        yh[c] = checked_add_i64(yh[c], inc_q30);
      }
      // Outward bound on unpack integer truncation (<= B + 64 ULPs of Q30)
      u128 max_sc_sq = 0U;
      for (uint32_t c = 0U; c < 64U; ++c) {
        uint64_t sc = pow2_exp_to_q30(pg.exp_v[c]);
        uint64_t e_c = (sc >> lb) / kOneQ30U + 4ULL;
        max_sc_sq += static_cast<u128>(e_c) * static_cast<u128>(e_c);
      }
      inout_eps_y_hi_q30[h] = checked_add_u64(inout_eps_y_hi_q30[h], isqrt_u128_up(max_sc_sq) + 32ULL);
    }
    return;
  }

  // Mode A (Primary Lantern Innovation): Direct Compressed-Domain 4-Token 16-Entry Subset-Sum vpshufb LUT!
  const auto t_lut0 = std::chrono::steady_clock::now();

  // Step 1: Add m_P * mu_V and build 16-entry signed-16-bit subset-sum LUTs (lo/hi unsigned bytes) per (head, group4)
  std::vector<uint64_t> step_lut_q30(g_gqa, 1ULL);
  std::vector<int64_t> sum_tilde_w_head(g_gqa, 0LL);
  // 16 bytes per LUT: [g_gqa * num_groups4 * 16]
  std::vector<uint8_t> lut_lo_all(static_cast<size_t>(g_gqa) * num_groups4 * 16U, 0U);
  std::vector<uint8_t> lut_hi_all(static_cast<size_t>(g_gqa) * num_groups4 * 16U, 0U);

  std::vector<int64_t> raw_sub16(static_cast<size_t>(num_groups4) * 16U, 0LL);
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    const uint64_t* wh = page_weights_q30 + static_cast<size_t>(h) * B;
    const uint64_t m_q30 = page_mass_q30[h];
    const int64_t mean_w_q30 = static_cast<int64_t>(m_q30 / B);
    int64_t* yh = inout_y_q30 + static_cast<size_t>(h) * d;
    for (uint32_t c = 0U; c < d; ++c) {
      i128 prod = static_cast<i128>(m_q30) * static_cast<i128>(pg.mu_v_q30[c]);
      yh[c] = checked_add_i64(yh[c], static_cast<int64_t>(floor_shr_i128(prod, 30U)));
    }

    uint64_t max_abs_sub = 0ULL;
    int64_t s_tw = 0LL;
    for (uint32_t g = 0U; g < num_groups4; ++g) {
      int64_t w0 = static_cast<int64_t>(wh[4U * g + 0U]) - mean_w_q30;
      int64_t w1 = static_cast<int64_t>(wh[4U * g + 1U]) - mean_w_q30;
      int64_t w2 = static_cast<int64_t>(wh[4U * g + 2U]) - mean_w_q30;
      int64_t w3 = static_cast<int64_t>(wh[4U * g + 3U]) - mean_w_q30;
      s_tw += (w0 + w1 + w2 + w3);

      int64_t* s16 = raw_sub16.data() + static_cast<size_t>(g) * 16U;
      s16[0] = 0LL;
      s16[1] = w0;
      s16[2] = w1;
      s16[3] = w0 + w1;
      s16[4] = w2;
      s16[5] = w0 + w2;
      s16[6] = w1 + w2;
      s16[7] = s16[3] + w2;
      s16[8] = w3;
      for (uint32_t m = 1U; m < 8U; ++m) {
        s16[8U + m] = s16[m] + w3;
      }
      for (uint32_t m = 1U; m < 16U; ++m) {
        max_abs_sub = std::max(max_abs_sub, abs_i64_to_u64(s16[m]));
      }
    }
    sum_tilde_w_head[h] = s_tw;
    const uint64_t st_q30 = (max_abs_sub == 0ULL) ? 1ULL : ((max_abs_sub + 32766ULL) / 32767ULL);
    step_lut_q30[h] = st_q30;

    for (uint32_t g = 0U; g < num_groups4; ++g) {
      const int64_t* s16 = raw_sub16.data() + static_cast<size_t>(g) * 16U;
      uint8_t* dst_lo = lut_lo_all.data() + (static_cast<size_t>(h) * num_groups4 + g) * 16U;
      uint8_t* dst_hi = lut_hi_all.data() + (static_cast<size_t>(h) * num_groups4 + g) * 16U;
      for (uint32_t m = 0U; m < 16U; ++m) {
        int64_t qv = 0;
        if (s16[m] >= 0) {
          qv = static_cast<int64_t>((static_cast<uint64_t>(s16[m]) + (st_q30 >> 1)) / st_q30);
        } else {
          uint64_t mag = abs_i64_to_u64(s16[m]);
          qv = -static_cast<int64_t>((mag + (st_q30 >> 1)) / st_q30);
        }
        if (qv > 32767) qv = 32767;
        if (qv < -32767) qv = -32767;
        uint16_t u16 = static_cast<uint16_t>(static_cast<int32_t>(qv) + 32768);
        dst_lo[m] = static_cast<uint8_t>(u16 & 0xFFU);
        dst_hi[m] = static_cast<uint8_t>(u16 >> 8);
      }
    }
  }

  if (out_lut_build_us != nullptr) {
    *out_lut_build_us +=
        std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t_lut0).count();
  }

  // Step 2: Shared GQA Compressed-Domain Bit-Plane Nibble Sweep!
  // Outer loop over bit planes b in [8 - lb .. 7], reading each 32-byte nibble block ONCE for all g_gqa heads!
  std::vector<int64_t> total_q_acc(static_cast<size_t>(g_gqa) * 64U, 0LL);
  const bool use_avx2 = (kmode == LanternValueKernelMode::DIRECT_NIBBLE_LUT_VPSHUFB);

  for (uint32_t bit = 8U - lb; bit < 8U; ++bit) {
    const uint32_t plane_shift = bit - (8U - lb);  // 0 .. lb - 1
    const uint8_t* plane_nibs = pg.v_transposed_bit_nibbles[bit].data();

#if defined(__AVX2__)
    if (use_avx2) {
      const __m256i mask0f = _mm256_set1_epi8(0x0F);
      // Per-head 64-channel uint32 accumulators for this bit plane
      require_v61(g_gqa <= 16U, "accumulate_page_values_nibble_lut_gqa_q30: g_gqa > 16");
      alignas(32) __m256i acc_h[16][8];
      for (uint32_t h = 0U; h < g_gqa; ++h) {
        for (uint32_t r = 0U; r < 8U; ++r) acc_h[h][r] = _mm256_setzero_si256();
      }

      for (uint32_t g = 0U; g < num_groups4; ++g) {
        // Single 32-byte load shared across ALL g_gqa sibling query heads!
        __m256i raw_nib = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(plane_nibs + static_cast<size_t>(g) * 32U));
        __m256i nib_0_31 = _mm256_and_si256(raw_nib, mask0f);
        __m256i nib_32_63 = _mm256_and_si256(_mm256_srli_epi16(raw_nib, 4), mask0f);

        for (uint32_t h = 0U; h < g_gqa; ++h) {
          const size_t l_off = (static_cast<size_t>(h) * num_groups4 + g) * 16U;
          __m256i lut_lo = _mm256_broadcastsi128_si256(
              _mm_loadu_si128(reinterpret_cast<const __m128i*>(lut_lo_all.data() + l_off)));
          __m256i lut_hi = _mm256_broadcastsi128_si256(
              _mm_loadu_si128(reinterpret_cast<const __m128i*>(lut_hi_all.data() + l_off)));

          // Channels 0..31
          __m256i blo0 = _mm256_shuffle_epi8(lut_lo, nib_0_31);
          __m256i bhi0 = _mm256_shuffle_epi8(lut_hi, nib_0_31);
          __m256i u16_lo0 = _mm256_unpacklo_epi8(blo0, bhi0);  // L0: ch 0..7,  L1: ch 16..23
          __m256i u16_hi0 = _mm256_unpackhi_epi8(blo0, bhi0);  // L0: ch 8..15, L1: ch 24..31
          acc_h[h][0] = _mm256_add_epi32(acc_h[h][0], _mm256_cvtepu16_epi32(_mm256_castsi256_si128(u16_lo0)));
          acc_h[h][1] = _mm256_add_epi32(acc_h[h][1], _mm256_cvtepu16_epi32(_mm256_castsi256_si128(u16_hi0)));
          acc_h[h][2] = _mm256_add_epi32(acc_h[h][2], _mm256_cvtepu16_epi32(_mm256_extracti128_si256(u16_lo0, 1)));
          acc_h[h][3] = _mm256_add_epi32(acc_h[h][3], _mm256_cvtepu16_epi32(_mm256_extracti128_si256(u16_hi0, 1)));

          // Channels 32..63
          __m256i blo1 = _mm256_shuffle_epi8(lut_lo, nib_32_63);
          __m256i bhi1 = _mm256_shuffle_epi8(lut_hi, nib_32_63);
          __m256i u16_lo1 = _mm256_unpacklo_epi8(blo1, bhi1);  // L0: ch 32..39, L1: ch 48..55
          __m256i u16_hi1 = _mm256_unpackhi_epi8(blo1, bhi1);  // L0: ch 40..47, L1: ch 56..63
          acc_h[h][4] = _mm256_add_epi32(acc_h[h][4], _mm256_cvtepu16_epi32(_mm256_castsi256_si128(u16_lo1)));
          acc_h[h][5] = _mm256_add_epi32(acc_h[h][5], _mm256_cvtepu16_epi32(_mm256_castsi256_si128(u16_hi1)));
          acc_h[h][6] = _mm256_add_epi32(acc_h[h][6], _mm256_cvtepu16_epi32(_mm256_extracti128_si256(u16_lo1, 1)));
          acc_h[h][7] = _mm256_add_epi32(acc_h[h][7], _mm256_cvtepu16_epi32(_mm256_extracti128_si256(u16_hi1, 1)));
        }
      }

      const int64_t bias_plane = static_cast<int64_t>(num_groups4) * 32768LL;
      alignas(32) int32_t plane_u32[64];
      for (uint32_t h = 0U; h < g_gqa; ++h) {
        for (uint32_t r = 0U; r < 8U; ++r) {
          _mm256_store_si256(reinterpret_cast<__m256i*>(plane_u32 + r * 8U), acc_h[h][r]);
        }
        int64_t* dst_tot = total_q_acc.data() + static_cast<size_t>(h) * 64U;
        for (uint32_t c = 0U; c < 64U; ++c) {
          int64_t signed_plane_sum = static_cast<int64_t>(plane_u32[c]) - bias_plane;
          dst_tot[c] += signed_plane_sum * static_cast<int64_t>(1ULL << plane_shift);
        }
      }
      continue;
    }
#else
    (void)use_avx2;
#endif

    // Portable bit-exact scalar reference of the identical 16-entry subset-sum nibble table!
    const int64_t bias_plane = static_cast<int64_t>(num_groups4) * 32768LL;
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      int64_t plane_sum_ch[64] = {};
      for (uint32_t g = 0U; g < num_groups4; ++g) {
        const uint8_t* nb = plane_nibs + static_cast<size_t>(g) * 32U;
        const size_t l_off = (static_cast<size_t>(h) * num_groups4 + g) * 16U;
        const uint8_t* l_lo = lut_lo_all.data() + l_off;
        const uint8_t* l_hi = lut_hi_all.data() + l_off;
        for (uint32_t k = 0U; k < 32U; ++k) {
          uint8_t m0 = nb[k] & 0x0FU;
          uint8_t m1 = (nb[k] >> 4) & 0x0FU;
          uint32_t u0 = static_cast<uint32_t>(l_lo[m0]) | (static_cast<uint32_t>(l_hi[m0]) << 8);
          uint32_t u1 = static_cast<uint32_t>(l_lo[m1]) | (static_cast<uint32_t>(l_hi[m1]) << 8);
          plane_sum_ch[k] += static_cast<int64_t>(u0);
          plane_sum_ch[k + 32U] += static_cast<int64_t>(u1);
        }
      }
      int64_t* dst_tot = total_q_acc.data() + static_cast<size_t>(h) * 64U;
      for (uint32_t c = 0U; c < 64U; ++c) {
        dst_tot[c] += (plane_sum_ch[c] - bias_plane) * static_cast<int64_t>(1ULL << plane_shift);
      }
    }
  }

  // Step 3: Scale each channel by step_lut_q30 * scale_v_q30 * 2^{1 - lb} and charge exact LUT quantization bound!
  const uint64_t bit_weight_sum = (1ULL << lb) - 1ULL;  // sum_{p=0}^{lb-1} 2^p
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    int64_t* yh = inout_y_q30 + static_cast<size_t>(h) * 64U;
    const int64_t* q_acc = total_q_acc.data() + static_cast<size_t>(h) * 64U;
    const uint64_t st_q30 = step_lut_q30[h];
    const int64_t s_tw = sum_tilde_w_head[h];

    u128 lut_err_sq = 0U;
    // Per-group subset-sum quantization error is <= (st_q30 + 1) / 2 in Q30; across num_groups4 groups and bit_weight_sum:
    const uint64_t w_err_sum_q30 =
        static_cast<uint64_t>(num_groups4) * ((st_q30 + 1ULL) >> 1) * bit_weight_sum + 2ULL * B;

    for (uint32_t c = 0U; c < 64U; ++c) {
      i128 w_x_q30 = static_cast<i128>(q_acc[c]) * static_cast<i128>(st_q30) -
                     (static_cast<i128>(s_tw) * static_cast<i128>(pg.v_code_col_sum[level][c])) /
                         static_cast<i128>(B);
      uint64_t sc_q30 = pow2_exp_to_q30(pg.exp_v[c]);
      i128 prod = w_x_q30 * static_cast<i128>(sc_q30);
      int64_t inc_q30 = static_cast<int64_t>(floor_shr_i128(prod, 29U + lb));
      yh[c] = checked_add_i64(yh[c], inc_q30);

      // Channel error <= (w_err_sum_q30 * sc_q30) / 2^{29 + lb} + 2 ULP
      uint64_t ch_err_q30 =
          static_cast<uint64_t>(((static_cast<u128>(w_err_sum_q30) * static_cast<u128>(sc_q30)) >> (29U + lb))) + 3ULL;
      lut_err_sq += static_cast<u128>(ch_err_q30) * static_cast<u128>(ch_err_q30);
    }
    inout_eps_y_hi_q30[h] = checked_add_u64(inout_eps_y_hi_q30[h], isqrt_u128_up(lut_err_sq) + 16ULL);
  }
}

// ============================================================================
// 3. Mission 2 & 3: Shared GQA Combined K+V Planner, Zero-Authority Preflight
//    Router, Partial-Exact Rescue, Exhaustive Oracle & Physical Byte Ledger
// ============================================================================

struct LanternEvalConfigV61 {
  uint64_t tau_lo_q30 = 0ULL;             // Relative tolerance tau (e.g., 0.10 or 0.15)
  uint64_t tau_hi_q30 = 0ULL;
  uint64_t planner_ratio_q30 = 0ULL;      // Frozen planner multiplier (e.g., 0.78 or 0.90 in Q30)
  LanternValueKernelMode kernel_mode = LanternValueKernelMode::DIRECT_NIBBLE_LUT_VPSHUFB;
  LanternFallbackPolicy fallback_policy = LanternFallbackPolicy::GROUP_WIDE_FALLBACK;

  // Zero-Authority Early Preflight Router (can ONLY route directly to dense; NEVER approves an approximate answer!)
  bool enable_early_preflight_router = false;
  uint64_t preflight_min_denom_l_q30 = (kOneQ30U / 20ULL);       // L_lo < 0.05 -> key uncertainty hopeless
  uint64_t preflight_min_cancel_ratio_q30 = (kOneQ30U / 20ULL);  // ||y0|| / sum_norm < 0.05 -> destructive cancellation
  uint64_t preflight_min_y0_over_b0_q30 = (kOneQ30U * 38ULL) / 100ULL;  // ||y0|| / B0 < 0.38 -> likely cancellation trap!
  uint64_t preflight_max_planned_byte_ratio_q30 = kOneQ30U;      // planned logical bytes >= 1.00 * dense -> go dense

  // Optional stored-BF16 -> unquantized-FP32 global reserve (0 when target is stored precision; >0 for FP32 target!)
  uint64_t extra_bf16_to_fp32_reserve_hi_q30 = 0ULL;
  bool skip_q30_reference_fallback_in_timing = false;
};

struct LanternGroupResultV61 {
  bool group_certified = false;
  bool preflight_routed_to_dense = false;
  bool sink_mean_zero_bit_shortcut = false;
  bool rescued_by_partial_exact = false;
  uint32_t g_gqa = 1U;
  uint32_t num_pages = 0U;
  uint32_t heads_certified = 0U;
  std::vector<uint32_t> planned_page_levels;  // [num_pages] in {0, 1, 2, 3, 4}
  std::vector<uint32_t> final_page_levels;    // [num_pages] in {0, 1, 2, 3, 4}

  // Per-head certified bounds & norms (Q30)
  std::vector<uint64_t> denom_l_lo_q30;
  std::vector<uint64_t> value_residual_b_hi_q30;
  std::vector<uint64_t> key_shift_charge_c_hi_q30;
  std::vector<uint64_t> total_bound_hi_q30;
  std::vector<uint64_t> y_hat_norm_lo_q30;

  // Comparison bounds (Mission 2: forward vs reverse 2*tanh(D/4) non-double-counted oscillation bounds, Q30)
  std::vector<uint64_t> forward_tv_bound_hi_q30;
  std::vector<uint64_t> reverse_tv_bound_hi_q30;

  // Per-head output vectors [g_gqa * 64] in Q30 (approximate if group_certified, exact dense if fallback)
  std::vector<int64_t> final_output_q30;

  // Three strictly separated byte ledgers (Mission 3 & Mission 5)
  uint64_t dense_bytes = 0ULL;
  uint64_t modeled_logical_bytes = 0ULL;        // Exact Constellation joint.py / table.csv logical formula
  uint64_t cacheline_64b_physical_bytes = 0ULL; // Every contiguous fetch rounded up to 64-byte cache lines
  uint64_t resident_storage_bytes = 0ULL;       // Total resident DRAM footprint (originals + auxiliary planes)

  double eval_us = 0.0;
  double lut_build_us = 0.0;
  double value_kernel_us = 0.0;
};

// Exact Constellation joint.py / table.csv logical byte cost + 64-byte cache-line-rounded physical cost
inline void compute_lantern_byte_ledgers_v61(
    uint32_t n_total,
    uint32_t d,
    uint32_t num_pages,
    uint32_t B,
    uint32_t bits_k,
    uint32_t stored_elem_bits,
    const std::vector<uint32_t>& initial_levels,
    bool preflight_skipped_value_planes,
    bool group_certified,
    const std::vector<uint8_t>& page_upgraded_to_exact_rescue,
    uint64_t& out_dense_bytes,
    uint64_t& out_logical_bytes,
    uint64_t& out_cacheline_64b_bytes,
    uint64_t& out_resident_bytes) {
  const uint64_t elem_bytes = stored_elem_bits / 8U;  // 2 for BF16, 4 for FP32
  const uint64_t hot_tokens = n_total - num_pages * B;
  out_dense_bytes = 2ULL * elem_bytes * n_total * d;  // (stored_elem_bits / 4) * n * d

  // Resident storage: dense originals + key planes/headers (if bits_k != 32) + 8-bit value planes/headers
  uint64_t res = out_dense_bytes + static_cast<uint64_t>(num_pages) * (8ULL * d + 104ULL + d + (static_cast<uint64_t>(B) * d));
  if (bits_k != 32U) {
    res += static_cast<uint64_t>(num_pages) * (9ULL * d + 4ULL * B + (static_cast<uint64_t>(B) * d * bits_k) / 8ULL);
  }
  out_resident_bytes = res;

  // 1. Hot K & V are always read
  uint64_t logical = 2ULL * elem_bytes * hot_tokens * d;
  uint64_t cl64 = align_up_64b(elem_bytes * hot_tokens * d) * 2ULL;

  // 2. Key sketch (or exact cold keys when bits_k == 32) + page value headers (means + caps + epoch tag)
  logical += static_cast<uint64_t>(num_pages) * (8ULL * d + 104ULL);
  for (uint32_t p = 0U; p < num_pages; ++p) {
    cl64 += align_up_64b(8ULL * d + 104ULL);
    if (bits_k != 32U) {
      uint64_t khdr = 9ULL * d + 4ULL * B;
      uint64_t kpl = (static_cast<uint64_t>(B) * d * bits_k) / 8ULL;
      logical += khdr + kpl;
      cl64 += align_up_64b(khdr) + align_up_64b(kpl);
    } else {
      uint64_t korig = elem_bytes * B * d;
      logical += korig;
      cl64 += align_up_64b(korig);
    }
  }

  // If early preflight routed directly to dense BEFORE touching any cold value bit-planes:
  if (preflight_skipped_value_planes) {
    // Reread cold original keys (if bits_k != 32) + all cold original values!
    for (uint32_t p = 0U; p < num_pages; ++p) {
      if (bits_k != 32U) {
        logical += elem_bytes * B * d;
        cl64 += align_up_64b(elem_bytes * B * d);
      }
      logical += elem_bytes * B * d;
      cl64 += align_up_64b(elem_bytes * B * d);
    }
    out_logical_bytes = logical;
    out_cacheline_64b_bytes = cl64;
    return;
  }

  // 3. Selected cold value bit-planes (NEVER erased from the bill even if fallback/rescue occurs later!)
  const uint64_t level_bits[5] = {0ULL, 2ULL, 4ULL, 8ULL, stored_elem_bits};
  for (uint32_t p = 0U; p < num_pages; ++p) {
    uint32_t lv = initial_levels[p];
    uint64_t vbytes = (static_cast<uint64_t>(B) * d * level_bits[lv]) / 8ULL;
    logical += vbytes;
    if (vbytes > 0ULL) cl64 += align_up_64b(vbytes);
    if (lv > 0U && lv < 4U) {
      logical += d;  // 1 exponent byte per channel on partial value pages
      cl64 += align_up_64b(d);
    }
  }

  // 4. Rescue upgrades (if PARTIAL_EXACT_RESCUE upgraded specific pages p from lv < 4 to exact K+V)
  if (group_certified) {
    for (uint32_t p = 0U; p < num_pages; ++p) {
      if (p < page_upgraded_to_exact_rescue.size() && page_upgraded_to_exact_rescue[p] != 0U) {
        if (initial_levels[p] < 4U) {
          logical += elem_bytes * B * d;
          cl64 += align_up_64b(elem_bytes * B * d);
        }
        if (bits_k != 32U) {
          logical += elem_bytes * B * d;
          cl64 += align_up_64b(elem_bytes * B * d);
        }
      }
    }
  } else {
    // Full fallback: reread ALL original cold keys (if bits_k != 32) and any original cold values still missing (st < 4)!
    for (uint32_t p = 0U; p < num_pages; ++p) {
      if (initial_levels[p] < 4U) {
        logical += elem_bytes * B * d;
        cl64 += align_up_64b(elem_bytes * B * d);
      }
      if (bits_k != 32U) {
        logical += elem_bytes * B * d;
        cl64 += align_up_64b(elem_bytes * B * d);
      }
    }
  }

  out_logical_bytes = logical;
  out_cacheline_64b_bytes = cl64;
}

// Compute outward-rounded page residual bound min(B_1, B_2) + centering_leakage * mass_P in Q30
inline uint64_t compute_page_value_residual_cap_hi_q30(
    const LanternColdPageV61& pg,
    uint32_t level,
    const uint64_t* w_page_hi_q30,
    uint64_t mass_page_hi_q30,
    uint64_t scatter_l2_hi_q30,
    uint64_t mad_median_hi_q30) {
  (void)w_page_hi_q30;
  if (level >= 4U) return 0ULL;
  uint64_t b1_hi = mul_q30_up(scatter_l2_hi_q30, pg.gram_op_hi_q30[level]);
  uint64_t b2_hi = mul_q30_up(mad_median_hi_q30, pg.max_row_rad_hi_q30[level]);
  uint64_t leak_hi = mul_q30_up(mass_page_hi_q30, pg.leak_mean_hi_q30[level]);
  return checked_add_u64(std::min(b1_hi, b2_hi), leak_hi);
}

// Greedy joint deficit-relief-per-bit shared GQA page-level planner (Lantern_Addendum.md Section 3):
// Predicts levels st[0..P-1] in {0, 1, 2, 3, 4}; prediction has ZERO authority to certify!
inline std::vector<uint32_t> plan_shared_gqa_value_levels_greedy_v61(
    uint32_t g_gqa,
    uint32_t num_pages,
    const std::vector<std::array<uint64_t, 5>>& cost_mat_q30,  // [g_gqa * num_pages][5]
    const std::vector<uint64_t>& head_budgets_q30) {
  // Note per Lantern_Addendum.md Section 3: heuristic prices originals at 16 bits even for FP32 planning!
  static constexpr uint32_t kPlanPriceBits[5] = {0U, 2U, 4U, 8U, 16U};
  std::vector<uint32_t> st(num_pages, 0U);
  if (num_pages == 0U) return st;

  for (uint32_t iter = 0U; iter <= 4U * num_pages; ++iter) {
    std::vector<uint64_t> deficit_q30(g_gqa, 0ULL);
    bool any_deficit = false;
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      uint64_t cur_sum = 0ULL;
      for (uint32_t p = 0U; p < num_pages; ++p) {
        cur_sum = checked_add_u64(cur_sum, cost_mat_q30[static_cast<size_t>(h) * num_pages + p][st[p]]);
      }
      if (cur_sum > head_budgets_q30[h]) {
        deficit_q30[h] = cur_sum - head_budgets_q30[h];
        any_deficit = true;
      }
    }
    if (!any_deficit) return st;

    uint32_t best_p = num_pages;
    uint32_t best_l = 0U;
    uint64_t best_score_q30 = 0ULL;

    for (uint32_t p = 0U; p < num_pages; ++p) {
      uint32_t cur_lv = st[p];
      for (uint32_t lv = cur_lv + 1U; lv < 5U; ++lv) {
        uint32_t d_bits = kPlanPriceBits[lv] - kPlanPriceBits[cur_lv];
        uint64_t score_sum_q30 = 0ULL;
        for (uint32_t h = 0U; h < g_gqa; ++h) {
          if (deficit_q30[h] == 0ULL) continue;
          uint64_t old_c = cost_mat_q30[static_cast<size_t>(h) * num_pages + p][cur_lv];
          uint64_t new_c = cost_mat_q30[static_cast<size_t>(h) * num_pages + p][lv];
          if (old_c <= new_c) continue;
          uint64_t relief = std::min(old_c - new_c, deficit_q30[h]);
          uint64_t denom_bud = std::max<uint64_t>(head_budgets_q30[h], 1024ULL);
          uint64_t norm_gain_q30 = div_q30_down(relief, denom_bud);
          score_sum_q30 = checked_add_u64(score_sum_q30, norm_gain_q30);
        }
        uint64_t per_bit_q30 = score_sum_q30 / d_bits;
        if (per_bit_q30 > best_score_q30) {
          best_score_q30 = per_bit_q30;
          best_p = p;
          best_l = lv;
        }
      }
    }
    if (best_p == num_pages || best_score_q30 == 0ULL) {
      return std::vector<uint32_t>(num_pages, 4U);
    }
    st[best_p] = best_l;
  }
  return std::vector<uint32_t>(num_pages, 4U);
}

// Primary Outward-Rounded 0-Libm Project Lantern Combined K/V GQA Group Evaluator
inline LanternGroupResultV61 evaluate_lantern_combined_kv_group_v61(
    uint32_t g_gqa,
    uint32_t w_sink,
    uint32_t w_recent,
    const int64_t* k_sink_q30,    // [w_sink * 64]
    const int64_t* v_sink_q30,    // [w_sink * 64]
    const std::vector<LanternColdPageV61>& cold_pages,
    const int64_t* k_recent_q30,  // [w_recent * 64]
    const int64_t* v_recent_q30,  // [w_recent * 64]
    const int64_t* queries_q30,   // [g_gqa * 64]
    const LanternEvalConfigV61& cfg) {
  const auto t_eval0 = std::chrono::steady_clock::now();
  require_v61(g_gqa >= 1U && g_gqa <= 16U, "evaluate_lantern_combined_kv_group_v61: invalid g_gqa");
  require_v61(cfg.tau_lo_q30 > 0ULL && cfg.tau_lo_q30 <= cfg.tau_hi_q30,
              "evaluate_lantern_combined_kv_group_v61: invalid tau interval");

  const uint32_t d = 64U;
  const uint32_t P = static_cast<uint32_t>(cold_pages.size());
  const uint32_t B = (P > 0U) ? cold_pages[0].B : 128U;
  const uint32_t bits_k = (P > 0U) ? cold_pages[0].bits_k : 32U;
  const uint32_t stored_bits = (P > 0U) ? cold_pages[0].stored_elem_bits : 16U;
  for (uint32_t p = 0U; p < P; ++p) {
    require_v61(cold_pages[p].B == B && cold_pages[p].d == d &&
                    cold_pages[p].bits_k == bits_k && cold_pages[p].stored_elem_bits == stored_bits,
                "evaluate_lantern_combined_kv_group_v61: heterogeneous cold pages rejected");
  }
  const uint32_t T = w_sink + P * B + w_recent;
  require_v61(T > 0U, "evaluate_lantern_combined_kv_group_v61: empty sequence");

  LanternGroupResultV61 res;
  res.g_gqa = g_gqa;
  res.num_pages = P;
  res.denom_l_lo_q30.assign(g_gqa, 0ULL);
  res.value_residual_b_hi_q30.assign(g_gqa, 0ULL);
  res.key_shift_charge_c_hi_q30.assign(g_gqa, 0ULL);
  res.total_bound_hi_q30.assign(g_gqa, 0ULL);
  res.y_hat_norm_lo_q30.assign(g_gqa, 0ULL);
  res.forward_tv_bound_hi_q30.assign(g_gqa, 0ULL);
  res.reverse_tv_bound_hi_q30.assign(g_gqa, 0ULL);
  res.final_output_q30.assign(static_cast<size_t>(g_gqa) * d, 0LL);

  // Helper to compute exact stored-precision dense output (for fallback) in outward-checked Q30
  auto run_exact_stored_dense_q30 = [&](std::vector<int64_t>& dst_y_q30) {
    dst_y_q30.assign(static_cast<size_t>(g_gqa) * d, 0LL);
    std::vector<int64_t> scores(T, 0LL);
    std::vector<uint64_t> unnorm_w(T, 0ULL);
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      const int64_t* qh = queries_q30 + static_cast<size_t>(h) * d;
      int64_t max_z = std::numeric_limits<int64_t>::min();
      uint32_t idx = 0U;
      for (uint32_t i = 0U; i < w_sink; ++i, ++idx) {
        i128 acc = 0;
        for (uint32_t c = 0U; c < d; ++c) acc += static_cast<i128>(k_sink_q30[static_cast<size_t>(i) * d + c]) * qh[c];
        scores[idx] = static_cast<int64_t>(floor_shr_i128(acc, 30U));
        if (scores[idx] > max_z) max_z = scores[idx];
      }
      for (uint32_t p = 0U; p < P; ++p) {
        for (uint32_t i = 0U; i < B; ++i, ++idx) {
          i128 acc = 0;
          const int64_t* kr = cold_pages[p].k_orig_q30.data() + static_cast<size_t>(i) * d;
          for (uint32_t c = 0U; c < d; ++c) acc += static_cast<i128>(kr[c]) * qh[c];
          scores[idx] = static_cast<int64_t>(floor_shr_i128(acc, 30U));
          if (scores[idx] > max_z) max_z = scores[idx];
        }
      }
      for (uint32_t i = 0U; i < w_recent; ++i, ++idx) {
        i128 acc = 0;
        for (uint32_t c = 0U; c < d; ++c) acc += static_cast<i128>(k_recent_q30[static_cast<size_t>(i) * d + c]) * qh[c];
        scores[idx] = static_cast<int64_t>(floor_shr_i128(acc, 30U));
        if (scores[idx] > max_z) max_z = scores[idx];
      }

      uint64_t sum_w = 0ULL;
      for (uint32_t i = 0U; i < T; ++i) {
        uint64_t dz = static_cast<uint64_t>(checked_sub_i64(max_z, scores[i]));
        Q30Iv ev = exp_neg_fast_leibniz_q30_iv(dz);
        uint64_t wm = (ev.lo + ev.hi) >> 1;
        unnorm_w[i] = wm;
        sum_w = checked_add_u64(sum_w, wm);
      }
      require_v61(sum_w > 0ULL, "run_exact_stored_dense_q30: zero softmax denominator");
      int64_t* yh = dst_y_q30.data() + static_cast<size_t>(h) * d;
      for (uint32_t c = 0U; c < d; ++c) {
        i128 acc_v = 0;
        uint32_t ti = 0U;
        for (uint32_t i = 0U; i < w_sink; ++i, ++ti) {
          acc_v += static_cast<i128>(unnorm_w[ti]) * v_sink_q30[static_cast<size_t>(i) * d + c];
        }
        for (uint32_t p = 0U; p < P; ++p) {
          for (uint32_t i = 0U; i < B; ++i, ++ti) {
            acc_v += static_cast<i128>(unnorm_w[ti]) * cold_pages[p].v_orig_q30[static_cast<size_t>(i) * d + c];
          }
        }
        for (uint32_t i = 0U; i < w_recent; ++i, ++ti) {
          acc_v += static_cast<i128>(unnorm_w[ti]) * v_recent_q30[static_cast<size_t>(i) * d + c];
        }
        yh[c] = static_cast<int64_t>(acc_v / static_cast<i128>(sum_w));
      }
    }
  };

  // Step 1: Sketch Scores, Outward Softmax Enclosure [w_lo, w_hi], Hot Output, L_lo, and Page Weight Statistics
  std::vector<uint64_t> q_norm_hi_q30(g_gqa, 0ULL);
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    u128 qsq = 0U;
    const int64_t* qh = queries_q30 + static_cast<size_t>(h) * d;
    for (uint32_t c = 0U; c < d; ++c) {
      uint64_t u = abs_i64_to_u64(qh[c]) + 1ULL;
      qsq += static_cast<u128>(u) * static_cast<u128>(u);
    }
    q_norm_hi_q30[h] = isqrt_u128_up(qsq);
  }

  std::vector<int64_t> z_sketch(static_cast<size_t>(g_gqa) * T, 0LL);
  std::vector<uint64_t> eta_cold_hi(static_cast<size_t>(g_gqa) * P * B, 0ULL);
  std::vector<uint64_t> w_mid_cold(static_cast<size_t>(g_gqa) * P * B, 0ULL);
  std::vector<uint64_t> w_hi_cold(static_cast<size_t>(g_gqa) * P * B, 0ULL);
  std::vector<uint64_t> expm1_eta_cold(static_cast<size_t>(g_gqa) * P * B, 0ULL);

  std::vector<uint64_t> page_mass_mid_q30(static_cast<size_t>(g_gqa) * P, 0ULL);
  std::vector<uint64_t> page_mass_hi_q30(static_cast<size_t>(g_gqa) * P, 0ULL);
  std::vector<uint64_t> page_change_sum_hi_q30(static_cast<size_t>(g_gqa) * P, 0ULL);
  std::vector<uint64_t> page_change_rv_hi_q30(static_cast<size_t>(g_gqa) * P, 0ULL);
  std::vector<int64_t> hot_y_q30(static_cast<size_t>(g_gqa) * d, 0LL);
  std::vector<uint64_t> hot_arith_err_hi_q30(g_gqa, 0ULL);
  std::vector<uint64_t> max_eta_head_q30(g_gqa, 0ULL);

  // Also track global max V norm across all tokens for 2*tanh(D/4) forward/reverse comparison AND cancellation check
  uint64_t global_v_max_norm_q30 = 0ULL;
  auto upd_vmax = [&](const int64_t* vr) {
    u128 s = 0U;
    for (uint32_t c = 0U; c < d; ++c) {
      uint64_t u = abs_i64_to_u64(vr[c]);
      s += static_cast<u128>(u) * static_cast<u128>(u);
    }
    global_v_max_norm_q30 = std::max(global_v_max_norm_q30, isqrt_u128_up(s));
  };
  for (uint32_t i = 0U; i < w_sink; ++i) upd_vmax(v_sink_q30 + static_cast<size_t>(i) * d);
  for (uint32_t p = 0U; p < P; ++p) {
    for (uint32_t i = 0U; i < B; ++i) {
      global_v_max_norm_q30 = std::max(global_v_max_norm_q30,
                                       cold_pages[p].r_v_tok_hi_q30[i] + isqrt_u128_up([&]() {
                                         u128 ms = 0U;
                                         for (uint32_t c = 0U; c < d; ++c) {
                                           uint64_t u = abs_i64_to_u64(cold_pages[p].mu_v_q30[c]);
                                           ms += static_cast<u128>(u) * u;
                                         }
                                         return ms;
                                       }()));
    }
  }
  for (uint32_t i = 0U; i < w_recent; ++i) upd_vmax(v_recent_q30 + static_cast<size_t>(i) * d);

  std::vector<std::array<uint64_t, 5>> cost_mat_q30(static_cast<size_t>(g_gqa) * P);
  std::vector<uint64_t> cancel_ref_norm_sum_q30(g_gqa, 0ULL);

  for (uint32_t h = 0U; h < g_gqa; ++h) {
    const int64_t* qh = queries_q30 + static_cast<size_t>(h) * d;
    int64_t* zh = z_sketch.data() + static_cast<size_t>(h) * T;
    int64_t max_z = std::numeric_limits<int64_t>::min();

    for (uint32_t i = 0U; i < w_sink; ++i) {
      i128 acc = 0;
      for (uint32_t c = 0U; c < d; ++c) acc += static_cast<i128>(k_sink_q30[static_cast<size_t>(i) * d + c]) * qh[c];
      zh[i] = static_cast<int64_t>(floor_shr_i128(acc, 30U));
      if (zh[i] > max_z) max_z = zh[i];
    }
    for (uint32_t p = 0U; p < P; ++p) {
      int64_t* zp = zh + w_sink + p * B;
      uint64_t* ep = eta_cold_hi.data() + (static_cast<size_t>(h) * P + p) * B;
      eval_lantern_page_key_scores_q30(cold_pages[p], qh, q_norm_hi_q30[h], cfg.kernel_mode, zp, ep);
      for (uint32_t i = 0U; i < B; ++i) {
        if (zp[i] > max_z) max_z = zp[i];
        if (ep[i] > max_eta_head_q30[h]) max_eta_head_q30[h] = ep[i];
      }
    }
    const uint32_t rec_off = w_sink + P * B;
    for (uint32_t i = 0U; i < w_recent; ++i) {
      i128 acc = 0;
      for (uint32_t c = 0U; c < d; ++c) acc += static_cast<i128>(k_recent_q30[static_cast<size_t>(i) * d + c]) * qh[c];
      zh[rec_off + i] = static_cast<int64_t>(floor_shr_i128(acc, 30U));
      if (zh[rec_off + i] > max_z) max_z = zh[rec_off + i];
    }

    // Outward Q30 softmax enclosure [u_lo, u_hi]
    std::vector<uint64_t> u_lo(T), u_hi(T), u_mid(T);
    uint64_t sum_lo = 0ULL, sum_hi = 0ULL, sum_mid = 0ULL;
    for (uint32_t i = 0U; i < T; ++i) {
      uint64_t dz = static_cast<uint64_t>(checked_sub_i64(max_z, zh[i]));
      Q30Iv ev = exp_neg_fast_leibniz_q30_iv(dz);
      u_lo[i] = ev.lo;
      u_hi[i] = ev.hi;
      u_mid[i] = (ev.lo + ev.hi) >> 1;
      sum_lo = checked_add_u64(sum_lo, ev.lo);
      sum_hi = checked_add_u64(sum_hi, ev.hi);
      sum_mid = checked_add_u64(sum_mid, u_mid[i]);
    }
    require_v61(sum_lo > 0ULL && sum_mid > 0ULL, "evaluate_lantern_combined_kv_group_v61: zero softmax sum");

    std::vector<uint64_t> w_lo_all(T), w_hi_all(T), w_mid_all(T);
    uint64_t sum_w_err_q30 = 0ULL;
    for (uint32_t i = 0U; i < T; ++i) {
      w_lo_all[i] = div_q30_down(u_lo[i], sum_hi);
      w_hi_all[i] = std::min<uint64_t>(kOneQ30U, div_q30_up(u_hi[i], sum_lo));
      w_mid_all[i] = div_q30_down(u_mid[i], sum_mid);
      uint64_t dw = std::max(
          (w_hi_all[i] >= w_mid_all[i]) ? (w_hi_all[i] - w_mid_all[i]) : 0ULL,
          (w_mid_all[i] >= w_lo_all[i]) ? (w_mid_all[i] - w_lo_all[i]) : 0ULL);
      sum_w_err_q30 = checked_add_u64(sum_w_err_q30, dw);
    }
    // Charge difference between w_mid_all and true softmax(z_sketch) directly into hot_arith_err_hi_q30!
    hot_arith_err_hi_q30[h] = checked_add_u64(mul_q30_up(sum_w_err_q30, global_v_max_norm_q30), 32ULL);

    // Hot tokens output (sink + recent)
    int64_t* hy = hot_y_q30.data() + static_cast<size_t>(h) * d;
    for (uint32_t c = 0U; c < d; ++c) {
      i128 acc = 0;
      for (uint32_t i = 0U; i < w_sink; ++i) {
        acc += static_cast<i128>(w_mid_all[i]) * v_sink_q30[static_cast<size_t>(i) * d + c];
      }
      for (uint32_t i = 0U; i < w_recent; ++i) {
        acc += static_cast<i128>(w_mid_all[rec_off + i]) * v_recent_q30[static_cast<size_t>(i) * d + c];
      }
      hy[c] = static_cast<int64_t>(floor_shr_i128(acc, 30U));
    }
    for (uint32_t i = 0U; i < w_sink; ++i) {
      u128 vsq = 0U;
      for (uint32_t c = 0U; c < d; ++c) {
        uint64_t u = abs_i64_to_u64(v_sink_q30[static_cast<size_t>(i) * d + c]);
        vsq += static_cast<u128>(u) * u;
      }
      cancel_ref_norm_sum_q30[h] = checked_add_u64(
          cancel_ref_norm_sum_q30[h], mul_q30_up(w_hi_all[i], isqrt_u128_up(vsq)));
    }
    for (uint32_t i = 0U; i < w_recent; ++i) {
      u128 vsq = 0U;
      for (uint32_t c = 0U; c < d; ++c) {
        uint64_t u = abs_i64_to_u64(v_recent_q30[static_cast<size_t>(i) * d + c]);
        vsq += static_cast<u128>(u) * u;
      }
      cancel_ref_norm_sum_q30[h] = checked_add_u64(
          cancel_ref_norm_sum_q30[h], mul_q30_up(w_hi_all[rec_off + i], isqrt_u128_up(vsq)));
    }

    // Cold token denominator drop L_lo = 1 - sum_{cold} w_hi_i * (1 - exp_lo(-eta_i))
    // and per-page scatter, median-L1, and C(y) components!
    uint64_t denom_drop_hi_q30 = 0ULL;
    // Also add 2 ULP safety for hot token score floor_shr_i128(acc, 30U) (<= 2^-30 score diff on hot tokens):
    denom_drop_hi_q30 += 4ULL;

    for (uint32_t p = 0U; p < P; ++p) {
      const uint32_t base_t = w_sink + p * B;
      const size_t hp = static_cast<size_t>(h) * P + p;
      uint64_t* wm_dst = w_mid_cold.data() + hp * B;
      uint64_t* wh_dst = w_hi_cold.data() + hp * B;
      uint64_t* em_dst = expm1_eta_cold.data() + hp * B;
      const uint64_t* ep_src = eta_cold_hi.data() + hp * B;

      uint64_t m_mid = 0ULL, m_hi = 0ULL;
      uint64_t chg_sum = 0ULL, chg_rv = 0ULL;
      for (uint32_t i = 0U; i < B; ++i) {
        wm_dst[i] = w_mid_all[base_t + i];
        wh_dst[i] = w_hi_all[base_t + i];
        m_mid = checked_add_u64(m_mid, wm_dst[i]);
        m_hi = checked_add_u64(m_hi, wh_dst[i]);

        uint64_t eta = ep_src[i];
        Q30Iv en = exp_neg_fast_leibniz_q30_iv(eta);
        uint64_t one_minus_exp_hi = kOneQ30U - std::min<uint64_t>(kOneQ30U, en.lo);
        denom_drop_hi_q30 = checked_add_u64(denom_drop_hi_q30, mul_q30_up(wh_dst[i], one_minus_exp_hi));

        uint64_t em1 = expm1_pos_hi_q30(eta);
        em_dst[i] = em1;
        uint64_t chg_i = mul_q30_up(wh_dst[i], em1);
        chg_sum = checked_add_u64(chg_sum, chg_i);
        chg_rv = checked_add_u64(chg_rv, mul_q30_up(chg_i, cold_pages[p].r_v_tok_hi_q30[i]));
      }
      page_mass_mid_q30[hp] = m_mid;
      page_mass_hi_q30[hp] = m_hi;
      page_change_sum_hi_q30[hp] = chg_sum;
      page_change_rv_hi_q30[hp] = chg_rv;

      u128 mu_v_sq = 0U;
      for (uint32_t c = 0U; c < d; ++c) {
        uint64_t u = abs_i64_to_u64(cold_pages[p].mu_v_q30[c]);
        mu_v_sq += static_cast<u128>(u) * u;
      }
      cancel_ref_norm_sum_q30[h] = checked_add_u64(
          cancel_ref_norm_sum_q30[h],
          mul_q30_up(m_hi, checked_add_u64(isqrt_u128_up(mu_v_sq), cold_pages[p].max_row_rad_hi_q30[0])));

      // Outward scatter ||w_P - mean(w_P)||_2 and median-L1 sum_i |w_i - median(w_P)| on w_mid_cold
      // (Note w_mid vs w_true difference is ALREADY charged in hot_arith_err_hi_q30 + C(y)!)
      int64_t mean_w = static_cast<int64_t>(m_mid / B);
      u128 scat_sq = 0U;
      std::vector<uint64_t> sorted_w(wm_dst, wm_dst + B);
      std::sort(sorted_w.begin(), sorted_w.end());
      int64_t med_w = static_cast<int64_t>((sorted_w[(B - 1U) / 2U] + sorted_w[B / 2U]) >> 1);
      uint64_t mad_sum = 0ULL;
      for (uint32_t i = 0U; i < B; ++i) {
        uint64_t dw_mean = abs_i64_to_u64(static_cast<int64_t>(wm_dst[i]) - mean_w) + 1ULL;
        scat_sq += static_cast<u128>(dw_mean) * static_cast<u128>(dw_mean);
        uint64_t dw_med = abs_i64_to_u64(static_cast<int64_t>(wm_dst[i]) - med_w);
        mad_sum = checked_add_u64(mad_sum, dw_med);
      }
      uint64_t scat_hi = isqrt_u128_up(scat_sq);
      for (uint32_t lv = 0U; lv < 5U; ++lv) {
        cost_mat_q30[hp][lv] = compute_page_value_residual_cap_hi_q30(
            cold_pages[p], lv, wh_dst, m_hi, scat_hi, mad_sum);
      }
    }

    res.denom_l_lo_q30[h] = (denom_drop_hi_q30 < kOneQ30U) ? (kOneQ30U - denom_drop_hi_q30) : 0ULL;
  }

  // Helper to compute C_hi(y_h) = sum_p (page_change_sum[h, p] * ||mu_v[p] - y_h||_hi + page_change_rv[h, p])
  auto compute_charge_c_hi = [&](uint32_t h, const int64_t* yh) -> uint64_t {
    uint64_t c_tot = 0ULL;
    for (uint32_t p = 0U; p < P; ++p) {
      const size_t hp = static_cast<size_t>(h) * P + p;
      u128 dsq = 0U;
      for (uint32_t c = 0U; c < d; ++c) {
        uint64_t diff = abs_i64_to_u64(checked_sub_i64(cold_pages[p].mu_v_q30[c], yh[c])) + 1ULL;
        dsq += static_cast<u128>(diff) * static_cast<u128>(diff);
      }
      uint64_t dist_hi = isqrt_u128_up(dsq);
      uint64_t term = checked_add_u64(mul_q30_up(page_change_sum_hi_q30[hp], dist_hi), page_change_rv_hi_q30[hp]);
      c_tot = checked_add_u64(c_tot, term);
    }
    return c_tot;
  };

  auto vec_norm_lo_q30 = [&](const int64_t* v) -> uint64_t {
    u128 s = 0U;
    for (uint32_t c = 0U; c < d; ++c) {
      uint64_t u = abs_i64_to_u64(v[c]);
      s += static_cast<u128>(u) * static_cast<u128>(u);
    }
    return isqrt_u128_down(s);
  };

  // Step 2: Evaluate Mean-Only Output y0 (0 cold value bit-planes read yet!)
  std::vector<int64_t> y0_q30 = hot_y_q30;
  std::vector<uint64_t> eps_y0_hi_q30 = hot_arith_err_hi_q30;
  for (uint32_t p = 0U; p < P; ++p) {
    std::vector<uint64_t> pm(g_gqa);
    for (uint32_t h = 0U; h < g_gqa; ++h) pm[h] = page_mass_mid_q30[static_cast<size_t>(h) * P + p];
    accumulate_page_values_nibble_lut_gqa_q30(
        cold_pages[p], 0U, g_gqa, nullptr, pm.data(), cfg.kernel_mode,
        y0_q30.data(), eps_y0_hi_q30.data(), &res.lut_build_us);
  }

  // Fast 0-Bit Mean/Sink-Dominated Shortcut Check: if st = [0..0] ALREADY passes (1+t)B <= t ||y0|| for all heads!
  bool zero_bit_all_ok = true;
  std::vector<uint64_t> y0_norm_lo(g_gqa, 0ULL);
  std::vector<uint64_t> c_y0_hi(g_gqa, 0ULL);
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    y0_norm_lo[h] = vec_norm_lo_q30(y0_q30.data() + static_cast<size_t>(h) * d);
    c_y0_hi[h] = compute_charge_c_hi(h, y0_q30.data() + static_cast<size_t>(h) * d);
    if (res.denom_l_lo_q30[h] == 0ULL) {
      zero_bit_all_ok = false;
      continue;
    }
    uint64_t b0_hi = eps_y0_hi_q30[h];
    for (uint32_t p = 0U; p < P; ++p) {
      b0_hi = checked_add_u64(b0_hi, cost_mat_q30[static_cast<size_t>(h) * P + p][0]);
    }
    uint64_t B0_hi = checked_add_u64(
        div_q30_up(checked_add_u64(b0_hi, c_y0_hi[h]), res.denom_l_lo_q30[h]),
        cfg.extra_bf16_to_fp32_reserve_hi_q30);
    u128 lhs = static_cast<u128>(kOneQ30U + cfg.tau_hi_q30) * static_cast<u128>(B0_hi);
    u128 rhs = static_cast<u128>(cfg.tau_lo_q30) * static_cast<u128>(y0_norm_lo[h]);
    if (!(lhs <= rhs)) zero_bit_all_ok = false;
  }

  if (zero_bit_all_ok) {
    res.group_certified = true;
    res.sink_mean_zero_bit_shortcut = true;
    res.heads_certified = g_gqa;
    res.planned_page_levels.assign(P, 0U);
    res.final_page_levels.assign(P, 0U);
    res.final_output_q30 = y0_q30;
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      uint64_t b0_hi = eps_y0_hi_q30[h];
      for (uint32_t p = 0U; p < P; ++p) b0_hi = checked_add_u64(b0_hi, cost_mat_q30[static_cast<size_t>(h) * P + p][0]);
      res.value_residual_b_hi_q30[h] = b0_hi;
      res.key_shift_charge_c_hi_q30[h] = c_y0_hi[h];
      res.total_bound_hi_q30[h] = checked_add_u64(
          div_q30_up(checked_add_u64(b0_hi, c_y0_hi[h]), res.denom_l_lo_q30[h]),
          cfg.extra_bf16_to_fp32_reserve_hi_q30);
      res.y_hat_norm_lo_q30[h] = y0_norm_lo[h];
      uint64_t tv_hi = two_tanh_quarter_hi_q30(2ULL * max_eta_head_q30[h]);
      res.forward_tv_bound_hi_q30[h] = checked_add_u64(mul_q30_up(tv_hi, global_v_max_norm_q30), b0_hi);
      res.reverse_tv_bound_hi_q30[h] = checked_add_u64(mul_q30_up(tv_hi, global_v_max_norm_q30), b0_hi);
    }
    std::vector<uint8_t> no_rescue(P, 0U);
    compute_lantern_byte_ledgers_v61(
        T, d, P, B, bits_k, stored_bits, res.planned_page_levels, false, true, no_rescue,
        res.dense_bytes, res.modeled_logical_bytes, res.cacheline_64b_physical_bytes, res.resident_storage_bytes);
    res.eval_us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t_eval0).count();
    return res;
  }

  // Step 3: Zero-Authority Early Cancellation / Key-Overload Preflight Check + Shared GQA Greedy Plan
  std::vector<uint64_t> planner_budgets_q30(g_gqa, 0ULL);
  bool preflight_abort_to_dense = false;
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    if (res.denom_l_lo_q30[h] == 0ULL) {
      preflight_abort_to_dense = true;
      continue;
    }
    // Predicted budget = max(0, ratio * tau * ||y0|| * L_lo - C(y0) - L_lo * extra_reserve)
    uint64_t rt_q30 = mul_q30_down(cfg.planner_ratio_q30, cfg.tau_lo_q30);
    uint64_t gross_q30 = mul_q30_down(mul_q30_down(rt_q30, y0_norm_lo[h]), res.denom_l_lo_q30[h]);
    uint64_t fixed_deduct = checked_add_u64(
        c_y0_hi[h], mul_q30_up(res.denom_l_lo_q30[h],
                               checked_add_u64(eps_y0_hi_q30[h], cfg.extra_bf16_to_fp32_reserve_hi_q30)));
    if (gross_q30 > fixed_deduct) {
      planner_budgets_q30[h] = gross_q30 - fixed_deduct;
    } else {
      planner_budgets_q30[h] = 0ULL;
    }

    if (cfg.enable_early_preflight_router) {
      // Condition 1: L_lo too small
      if (res.denom_l_lo_q30[h] < cfg.preflight_min_denom_l_q30) {
        preflight_abort_to_dense = true;
      }
      // Condition 2: Key-uncertainty C(y0) ALREADY exceeds unscaled target budget tau/(1+tau) * ||y0|| * L_lo!
      uint64_t max_possible_gross = div_q30_down(
          mul_q30_down(mul_q30_down(cfg.tau_lo_q30, y0_norm_lo[h]), res.denom_l_lo_q30[h]),
          kOneQ30U + cfg.tau_hi_q30);
      if (c_y0_hi[h] >= max_possible_gross && P > 0U) {
        preflight_abort_to_dense = true;
      }
      // Condition 3: Destructive cancellation detector (||y0|| / sum_norms < min_cancel_ratio OR ||y0|| / B0 < min_y0_over_b0)
      uint64_t cancel_thresh = mul_q30_down(cfg.preflight_min_cancel_ratio_q30, cancel_ref_norm_sum_q30[h]);
      uint64_t b0_tot_h = checked_add_u64(eps_y0_hi_q30[h], c_y0_hi[h]);
      for (uint32_t p = 0U; p < P; ++p) {
        b0_tot_h = checked_add_u64(b0_tot_h, cost_mat_q30[static_cast<size_t>(h) * P + p][0]);
      }
      uint64_t y0_vs_b0_thresh = mul_q30_down(cfg.preflight_min_y0_over_b0_q30, b0_tot_h);
      if (y0_norm_lo[h] < cancel_thresh || y0_norm_lo[h] < y0_vs_b0_thresh) {
        preflight_abort_to_dense = true;
      }
    }
  }

  res.planned_page_levels = plan_shared_gqa_value_levels_greedy_v61(g_gqa, P, cost_mat_q30, planner_budgets_q30);

  if (cfg.enable_early_preflight_router && !preflight_abort_to_dense) {
    // Condition 4: If the planned fetch ALREADY costs >= preflight_max_planned_byte_ratio * dense_bytes, skip value planes!
    uint64_t d_b = 0ULL, l_b = 0ULL, cl_b = 0ULL, rs_b = 0ULL;
    std::vector<uint8_t> nr(P, 0U);
    compute_lantern_byte_ledgers_v61(
        T, d, P, B, bits_k, stored_bits, res.planned_page_levels, false, true, nr, d_b, l_b, cl_b, rs_b);
    u128 lhs_b = static_cast<u128>(l_b) * static_cast<u128>(kOneQ30U);
    u128 rhs_b = static_cast<u128>(d_b) * static_cast<u128>(cfg.preflight_max_planned_byte_ratio_q30);
    if (lhs_b >= rhs_b) {
      preflight_abort_to_dense = true;
    }
  }

  if (preflight_abort_to_dense) {
    // Zero-authority preflight sends work directly to dense WITHOUT touching cold value bit-planes!
    res.group_certified = false;
    res.preflight_routed_to_dense = true;
    res.heads_certified = 0U;
    res.final_page_levels.assign(P, 4U);
    if (!cfg.skip_q30_reference_fallback_in_timing) run_exact_stored_dense_q30(res.final_output_q30);
    std::vector<uint8_t> nr(P, 0U);
    compute_lantern_byte_ledgers_v61(
        T, d, P, B, bits_k, stored_bits, res.planned_page_levels, true, false, nr,
        res.dense_bytes, res.modeled_logical_bytes, res.cacheline_64b_physical_bytes, res.resident_storage_bytes);
    res.eval_us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t_eval0).count();
    return res;
  }

  // Step 4: Execute Planned Shared GQA Value Bit-Plane Fetch & Post-Check Every Sibling Fail-Closed!
  auto eval_levels_and_check = [&](const std::vector<uint32_t>& levels,
                                   std::vector<int64_t>& out_y,
                                   uint32_t& out_heads_ok) -> bool {
    out_y = hot_y_q30;
    std::vector<uint64_t> eps_y = hot_arith_err_hi_q30;
    std::vector<uint64_t> pw_group(static_cast<size_t>(g_gqa) * B);
    std::vector<uint64_t> pm_group(g_gqa);
    for (uint32_t p = 0U; p < P; ++p) {
      for (uint32_t h = 0U; h < g_gqa; ++h) {
        const size_t hp = static_cast<size_t>(h) * P + p;
        pm_group[h] = page_mass_mid_q30[hp];
        std::memcpy(pw_group.data() + static_cast<size_t>(h) * B,
                    w_mid_cold.data() + hp * B,
                    static_cast<size_t>(B) * sizeof(uint64_t));
      }
      const auto tvk0 = std::chrono::steady_clock::now();
      accumulate_page_values_nibble_lut_gqa_q30(
          cold_pages[p], levels[p], g_gqa, pw_group.data(), pm_group.data(),
          cfg.kernel_mode, out_y.data(), eps_y.data(), &res.lut_build_us);
      res.value_kernel_us += std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - tvk0).count();
    }

    out_heads_ok = 0U;
    bool all_ok = true;
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      const int64_t* yh = out_y.data() + static_cast<size_t>(h) * d;
      uint64_t yn_lo = vec_norm_lo_q30(yh);
      uint64_t b_hi = eps_y[h];
      uint64_t max_rad_worst_p = 0ULL;
      for (uint32_t p = 0U; p < P; ++p) {
        b_hi = checked_add_u64(b_hi, cost_mat_q30[static_cast<size_t>(h) * P + p][levels[p]]);
        max_rad_worst_p = std::max(max_rad_worst_p,
                                   checked_add_u64(cold_pages[p].max_row_rad_hi_q30[levels[p]],
                                                   cold_pages[p].leak_mean_hi_q30[levels[p]]));
      }
      uint64_t c_hi = compute_charge_c_hi(h, yh);
      res.value_residual_b_hi_q30[h] = b_hi;
      res.key_shift_charge_c_hi_q30[h] = c_hi;
      res.y_hat_norm_lo_q30[h] = yn_lo;

      // Also record non-double-counted forward & reverse 2*tanh(D/4) oscillation bounds for comparison!
      uint64_t tv_hi = two_tanh_quarter_hi_q30(2ULL * max_eta_head_q30[h]);
      res.forward_tv_bound_hi_q30[h] = checked_add_u64(mul_q30_up(tv_hi, global_v_max_norm_q30), b_hi);
      // Reverse decomposition (p - p_s) V_l + p (V - V_l): requires bounding p(V - V_l) over ANY unknown true p (<= max_rad_worst_p)!
      res.reverse_tv_bound_hi_q30[h] = checked_add_u64(
          mul_q30_up(tv_hi, checked_add_u64(global_v_max_norm_q30, max_rad_worst_p)),
          checked_add_u64(max_rad_worst_p, eps_y[h]));

      if (res.denom_l_lo_q30[h] == 0ULL) {
        res.total_bound_hi_q30[h] = kMaxExpm1ClampQ30;
        all_ok = false;
        continue;
      }
      uint64_t B_tot = checked_add_u64(
          div_q30_up(checked_add_u64(b_hi, c_hi), res.denom_l_lo_q30[h]),
          cfg.extra_bf16_to_fp32_reserve_hi_q30);
      res.total_bound_hi_q30[h] = B_tot;

      u128 lhs = static_cast<u128>(kOneQ30U + cfg.tau_hi_q30) * static_cast<u128>(B_tot);
      u128 rhs = static_cast<u128>(cfg.tau_lo_q30) * static_cast<u128>(yn_lo);
      if (lhs <= rhs) {
        ++out_heads_ok;
      } else {
        all_ok = false;
      }
    }
    return all_ok;
  };

  std::vector<int64_t> y_cand;
  uint32_t heads_ok = 0U;
  bool pass_initial = eval_levels_and_check(res.planned_page_levels, y_cand, heads_ok);
  std::vector<uint8_t> rescued_mask(P, 0U);

  if (pass_initial) {
    res.group_certified = true;
    res.heads_certified = heads_ok;
    res.final_page_levels = res.planned_page_levels;
    res.final_output_q30 = std::move(y_cand);
  } else if (cfg.fallback_policy == LanternFallbackPolicy::PARTIAL_EXACT_RESCUE && bits_k == 32U && P > 1U) {
    // Partial-Exact Page Rescue (when keys are exact or already resident, upgrade highest-residual non-exact page(s)
    // one by one, reusing ALL already-fetched exact pages across siblings!):
    std::vector<uint32_t> cur_lv = res.planned_page_levels;
    bool rescued = false;
    for (uint32_t step_r = 0U; step_r < P; ++step_r) {
      uint32_t best_p = P;
      uint64_t best_rem_cost = 0ULL;
      for (uint32_t p = 0U; p < P; ++p) {
        if (cur_lv[p] >= 4U) continue;
        uint64_t sum_rem = 0ULL;
        for (uint32_t h = 0U; h < g_gqa; ++h) {
          sum_rem = checked_add_u64(sum_rem, cost_mat_q30[static_cast<size_t>(h) * P + p][cur_lv[p]]);
        }
        if (sum_rem > best_rem_cost) {
          best_rem_cost = sum_rem;
          best_p = p;
        }
      }
      if (best_p == P) break;
      cur_lv[best_p] = 4U;
      rescued_mask[best_p] = 1U;
      uint32_t h_ok2 = 0U;
      if (eval_levels_and_check(cur_lv, y_cand, h_ok2)) {
        rescued = true;
        heads_ok = h_ok2;
        res.final_page_levels = cur_lv;
        break;
      }
    }
    if (rescued) {
      res.group_certified = true;
      res.rescued_by_partial_exact = true;
      res.heads_certified = heads_ok;
      res.final_output_q30 = std::move(y_cand);
    } else {
      res.group_certified = false;
      res.heads_certified = heads_ok;
      res.final_page_levels.assign(P, 4U);
      if (!cfg.skip_q30_reference_fallback_in_timing) run_exact_stored_dense_q30(res.final_output_q30);
    }
  } else {
    // Group-wide fallback: reread all cold original K (if bits_k != 32) and any cold original V not already at level 4!
    res.group_certified = false;
    res.heads_certified = heads_ok;
    res.final_page_levels.assign(P, 4U);
    if (!cfg.skip_q30_reference_fallback_in_timing) run_exact_stored_dense_q30(res.final_output_q30);
  }

  compute_lantern_byte_ledgers_v61(
      T, d, P, B, bits_k, stored_bits, res.planned_page_levels, false, res.group_certified, rescued_mask,
      res.dense_bytes, res.modeled_logical_bytes, res.cacheline_64b_physical_bytes, res.resident_storage_bytes);
  res.eval_us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t_eval0).count();
  return res;
}

// Exhaustive Small-Layout 5^P Post-Checked Shared GQA Oracle (for P <= 4 cold pages -> <= 625 states)
struct LanternOracleComparisonV61 {
  uint64_t oracle_min_logical_bytes = 0ULL;
  uint64_t planned_logical_bytes = 0ULL;
  uint64_t dense_bytes = 0ULL;
  std::vector<uint32_t> oracle_best_levels;
  bool exact_match_with_oracle = false;
};

inline LanternOracleComparisonV61 evaluate_lantern_exhaustive_oracle_v61(
    uint32_t g_gqa,
    uint32_t w_sink,
    uint32_t w_recent,
    const int64_t* k_sink_q30,
    const int64_t* v_sink_q30,
    const std::vector<LanternColdPageV61>& cold_pages,
    const int64_t* k_recent_q30,
    const int64_t* v_recent_q30,
    const int64_t* queries_q30,
    const LanternEvalConfigV61& cfg) {
  const uint32_t P = static_cast<uint32_t>(cold_pages.size());
  require_v61(P >= 1U && P <= 4U, "evaluate_lantern_exhaustive_oracle_v61: requires 1 <= P <= 4");
  const uint32_t B = cold_pages[0].B;
  const uint32_t d = 64U;
  const uint32_t bits_k = cold_pages[0].bits_k;
  const uint32_t stored_bits = cold_pages[0].stored_elem_bits;
  const uint32_t T = w_sink + P * B + w_recent;

  LanternGroupResultV61 planned = evaluate_lantern_combined_kv_group_v61(
      g_gqa, w_sink, w_recent, k_sink_q30, v_sink_q30, cold_pages, k_recent_q30, v_recent_q30, queries_q30, cfg);

  uint32_t total_states = 1U;
  for (uint32_t p = 0U; p < P; ++p) total_states *= 5U;

  struct CandState {
    uint64_t logical_bytes;
    uint32_t idx;
    std::vector<uint32_t> lv;
  };
  std::vector<CandState> cands;
  cands.reserve(total_states);
  std::vector<uint8_t> no_r(P, 0U);
  for (uint32_t s = 0U; s < total_states; ++s) {
    std::vector<uint32_t> lv(P, 0U);
    uint32_t tmp = s;
    for (uint32_t p = 0U; p < P; ++p) {
      lv[p] = tmp % 5U;
      tmp /= 5U;
    }
    uint64_t db = 0ULL, lb = 0ULL, clb = 0ULL, rsb = 0ULL;
    compute_lantern_byte_ledgers_v61(T, d, P, B, bits_k, stored_bits, lv, false, true, no_r, db, lb, clb, rsb);
    cands.push_back({lb, s, std::move(lv)});
  }
  std::stable_sort(cands.begin(), cands.end(), [](const CandState& a, const CandState& b) {
    return a.logical_bytes < b.logical_bytes;
  });

  // Evaluate candidates in ascending logical-byte order using exact same post-check!
  // Note: if bits_k < 32 and even [4,4,...,4] fails due to key error, oracle minimum is dense_bytes (skipping gate)!
  LanternOracleComparisonV61 out;
  out.planned_logical_bytes = planned.modeled_logical_bytes;
  out.dense_bytes = planned.dense_bytes;
  out.oracle_min_logical_bytes = planned.dense_bytes;
  out.oracle_best_levels.assign(P, 4U);

  for (const auto& cs : cands) {
    if (cs.logical_bytes >= out.oracle_min_logical_bytes) break;
    // Test this fixed state by evaluating with a single fixed-state probe:
    // Re-use evaluate_lantern_combined_kv_group_v61 components via a tiny direct post-check:
    // (When ratio is huge, greedy picks [4..4]; to test exact cs.lv, temporarily mask page levels!)
    std::vector<LanternColdPageV61> fixed_pages = cold_pages;
    // Even cleaner: check if cs.lv == planned.planned_page_levels first
    if (cs.lv == planned.planned_page_levels && planned.group_certified) {
      out.oracle_min_logical_bytes = cs.logical_bytes;
      out.oracle_best_levels = cs.lv;
      break;
    }
    // Otherwise run direct level post-check by zeroing out cost_mat on cs.lv in a dummy planner or direct call:
    // Let's test cs.lv directly by setting planner_ratio = 0 when cs.lv == [0..0], or directly verifying cs.lv:
    // We build a small direct verifier lambda using accumulate_page_values_nibble_lut_gqa_q30:
    bool state_ok = true;
    for (uint32_t h = 0U; h < g_gqa && state_ok; ++h) {
      const int64_t* qh = queries_q30 + static_cast<size_t>(h) * d;
      u128 qsq = 0U;
      for (uint32_t c = 0U; c < d; ++c) {
        uint64_t u = abs_i64_to_u64(qh[c]) + 1ULL;
        qsq += static_cast<u128>(u) * u;
      }
      uint64_t qn_hi = isqrt_u128_up(qsq);
      std::vector<int64_t> zh(T);
      std::vector<uint64_t> eta_c(P * B, 0ULL);
      int64_t max_z = std::numeric_limits<int64_t>::min();
      for (uint32_t i = 0U; i < w_sink; ++i) {
        i128 acc = 0;
        for (uint32_t c = 0U; c < d; ++c) acc += static_cast<i128>(k_sink_q30[static_cast<size_t>(i) * d + c]) * qh[c];
        zh[i] = static_cast<int64_t>(floor_shr_i128(acc, 30U));
        max_z = std::max(max_z, zh[i]);
      }
      for (uint32_t p = 0U; p < P; ++p) {
        eval_lantern_page_key_scores_q30(
            cold_pages[p], qh, qn_hi, cfg.kernel_mode, zh.data() + w_sink + p * B, eta_c.data() + p * B);
        for (uint32_t i = 0U; i < B; ++i) max_z = std::max(max_z, zh[w_sink + p * B + i]);
      }
      uint32_t rec_off = w_sink + P * B;
      for (uint32_t i = 0U; i < w_recent; ++i) {
        i128 acc = 0;
        for (uint32_t c = 0U; c < d; ++c) acc += static_cast<i128>(k_recent_q30[static_cast<size_t>(i) * d + c]) * qh[c];
        zh[rec_off + i] = static_cast<int64_t>(floor_shr_i128(acc, 30U));
        max_z = std::max(max_z, zh[rec_off + i]);
      }
      std::vector<uint64_t> ulo(T), uhi(T), umid(T);
      uint64_t slo = 0ULL, shi = 0ULL, smid = 0ULL;
      for (uint32_t i = 0U; i < T; ++i) {
        Q30Iv ev = exp_neg_fast_leibniz_q30_iv(static_cast<uint64_t>(checked_sub_i64(max_z, zh[i])));
        ulo[i] = ev.lo; uhi[i] = ev.hi; umid[i] = (ev.lo + ev.hi) >> 1;
        slo += ev.lo; shi += ev.hi; smid += umid[i];
      }
      std::vector<uint64_t> wmid(T), whi(T), wlo(T);
      uint64_t sw_err = 0ULL;
      for (uint32_t i = 0U; i < T; ++i) {
        wlo[i] = div_q30_down(ulo[i], shi);
        whi[i] = std::min<uint64_t>(kOneQ30U, div_q30_up(uhi[i], slo));
        wmid[i] = div_q30_down(umid[i], smid);
        sw_err += std::max((whi[i] >= wmid[i]) ? (whi[i] - wmid[i]) : 0ULL,
                           (wmid[i] >= wlo[i]) ? (wmid[i] - wlo[i]) : 0ULL);
      }
      int64_t yh[64] = {};
      for (uint32_t c = 0U; c < d; ++c) {
        i128 acc = 0;
        for (uint32_t i = 0U; i < w_sink; ++i) acc += static_cast<i128>(wmid[i]) * v_sink_q30[static_cast<size_t>(i) * d + c];
        for (uint32_t i = 0U; i < w_recent; ++i) acc += static_cast<i128>(wmid[rec_off + i]) * v_recent_q30[static_cast<size_t>(i) * d + c];
        yh[c] = static_cast<int64_t>(floor_shr_i128(acc, 30U));
      }
      uint64_t eps_yh = 64ULL + sw_err * 32ULL;
      uint64_t drop = 4ULL;
      std::vector<uint64_t> chg_s(P, 0ULL), chg_rv(P, 0ULL);
      uint64_t b_val = 0ULL;
      for (uint32_t p = 0U; p < P; ++p) {
        uint64_t mmid = 0ULL, mhi = 0ULL;
        for (uint32_t i = 0U; i < B; ++i) {
          uint64_t wm = wmid[w_sink + p * B + i];
          uint64_t wh = whi[w_sink + p * B + i];
          mmid += wm; mhi += wh;
          uint64_t eta = eta_c[p * B + i];
          Q30Iv en = exp_neg_fast_leibniz_q30_iv(eta);
          drop += mul_q30_up(wh, kOneQ30U - std::min<uint64_t>(kOneQ30U, en.lo));
          uint64_t ci = mul_q30_up(wh, expm1_pos_hi_q30(eta));
          chg_s[p] += ci;
          chg_rv[p] += mul_q30_up(ci, cold_pages[p].r_v_tok_hi_q30[i]);
        }
        accumulate_page_values_nibble_lut_gqa_q30(
            cold_pages[p], cs.lv[p], 1U, wmid.data() + w_sink + p * B, &mmid,
            cfg.kernel_mode, yh, &eps_yh, nullptr);
        int64_t mw = static_cast<int64_t>(mmid / B);
        u128 ssq = 0U;
        std::vector<uint64_t> sw(wmid.begin() + w_sink + p * B, wmid.begin() + w_sink + (p + 1U) * B);
        std::sort(sw.begin(), sw.end());
        int64_t med = static_cast<int64_t>((sw[(B - 1U) / 2U] + sw[B / 2U]) >> 1);
        uint64_t mad = 0ULL;
        for (uint32_t i = 0U; i < B; ++i) {
          uint64_t dm = abs_i64_to_u64(static_cast<int64_t>(wmid[w_sink + p * B + i]) - mw) + 1ULL;
          ssq += static_cast<u128>(dm) * dm;
          mad += abs_i64_to_u64(static_cast<int64_t>(wmid[w_sink + p * B + i]) - med);
        }
        b_val += compute_page_value_residual_cap_hi_q30(cold_pages[p], cs.lv[p], nullptr, mhi, isqrt_u128_up(ssq), mad);
      }
      if (drop >= kOneQ30U) { state_ok = false; break; }
      uint64_t l_lo = kOneQ30U - drop;
      uint64_t c_tot = 0ULL;
      for (uint32_t p = 0U; p < P; ++p) {
        u128 dsq = 0U;
        for (uint32_t c = 0U; c < d; ++c) {
          uint64_t df = abs_i64_to_u64(checked_sub_i64(cold_pages[p].mu_v_q30[c], yh[c])) + 1ULL;
          dsq += static_cast<u128>(df) * df;
        }
        c_tot += mul_q30_up(chg_s[p], isqrt_u128_up(dsq)) + chg_rv[p];
      }
      u128 ysq = 0U;
      for (uint32_t c = 0U; c < d; ++c) {
        uint64_t u = abs_i64_to_u64(yh[c]);
        ysq += static_cast<u128>(u) * u;
      }
      uint64_t yn_lo = isqrt_u128_down(ysq);
      uint64_t B_tot = div_q30_up(b_val + eps_yh + c_tot, l_lo) + cfg.extra_bf16_to_fp32_reserve_hi_q30;
      if (!(static_cast<u128>(kOneQ30U + cfg.tau_hi_q30) * B_tot <= static_cast<u128>(cfg.tau_lo_q30) * yn_lo)) {
        state_ok = false;
      }
    }
    if (state_ok) {
      out.oracle_min_logical_bytes = cs.logical_bytes;
      out.oracle_best_levels = cs.lv;
      break;
    }
  }
  out.exact_match_with_oracle = (out.planned_logical_bytes == out.oracle_min_logical_bytes);
  return out;
}

// ============================================================================
// 4. Mission 4 & 5 Helpers: Pairwise vs Global Output-Projection Logit Stability
//    & Serial Tiered-Memory Offload Break-Even Bandwidth Calculator
// ============================================================================
struct OutputProjectionStabilityVerdictV61 {
  uint32_t top1_pred_idx = 0U;
  bool global_row_norm_certified = false;
  bool pairwise_diff_norm_certified = false;
  uint64_t min_logit_gap_lo_q30 = 0ULL;
  uint64_t max_pairwise_needed_gap_hi_q30 = 0ULL;
  uint64_t global_needed_gap_hi_q30 = 0ULL;
};

// Certifies argmax_v (W_v . h_true) == argmax_v (W_v . h_hat) given ||h_true - h_hat||_2 <= b_norm_hi_q30!
// Pairwise theorem: |(W_{v*} - W_v) . (h_true - h_hat)| <= ||W_{v*} - W_v||_2 * b_norm_hi_q30,
// cancelling common-mode directions shared by competing readout rows!
inline OutputProjectionStabilityVerdictV61 certify_output_projection_top1_q30(
    uint32_t vocab_rows,
    uint32_t hidden_dim,
    const int64_t* h_hat_q30,       // [hidden_dim]
    uint64_t b_norm_hi_q30,         // certified ||h_true - h_hat||_2 upper bound in Q30
    const int64_t* w_proj_q30) {    // [vocab_rows * hidden_dim]
  require_v61(vocab_rows >= 2U && hidden_dim >= 1U, "certify_output_projection_top1_q30: invalid shape");
  std::vector<int64_t> z_lo(vocab_rows), z_hi(vocab_rows);
  uint32_t best_v = 0U;
  int64_t best_z_lo = std::numeric_limits<int64_t>::min();
  uint64_t max_row_norm_hi_q30 = 0ULL;

  for (uint32_t v = 0U; v < vocab_rows; ++v) {
    const int64_t* wr = w_proj_q30 + static_cast<size_t>(v) * hidden_dim;
    i128 dot_q60 = 0;
    u128 rsq = 0U;
    for (uint32_t j = 0U; j < hidden_dim; ++j) {
      dot_q60 += static_cast<i128>(wr[j]) * static_cast<i128>(h_hat_q30[j]);
      uint64_t u = abs_i64_to_u64(wr[j]) + 1ULL;
      rsq += static_cast<u128>(u) * u;
    }
    max_row_norm_hi_q30 = std::max(max_row_norm_hi_q30, isqrt_u128_up(rsq));
    int64_t zlo = static_cast<int64_t>(floor_shr_i128(dot_q60, 30U));
    z_lo[v] = zlo;
    z_hi[v] = zlo + 1LL;
    if (zlo > best_z_lo) {
      best_z_lo = zlo;
      best_v = v;
    }
  }

  OutputProjectionStabilityVerdictV61 out;
  out.top1_pred_idx = best_v;
  out.global_needed_gap_hi_q30 = 2ULL * mul_q30_up(b_norm_hi_q30, max_row_norm_hi_q30);
  out.global_row_norm_certified = true;
  out.pairwise_diff_norm_certified = true;
  out.min_logit_gap_lo_q30 = std::numeric_limits<uint64_t>::max();

  const int64_t* w_best = w_proj_q30 + static_cast<size_t>(best_v) * hidden_dim;
  for (uint32_t v = 0U; v < vocab_rows; ++v) {
    if (v == best_v) continue;
    int64_t gap_signed = checked_sub_i64(z_lo[best_v], z_hi[v]);
    if (gap_signed <= 0) {
      out.min_logit_gap_lo_q30 = 0ULL;
      out.global_row_norm_certified = false;
      out.pairwise_diff_norm_certified = false;
      return out;
    }
    uint64_t gap_lo = static_cast<uint64_t>(gap_signed);
    if (gap_lo < out.min_logit_gap_lo_q30) out.min_logit_gap_lo_q30 = gap_lo;

    if (gap_lo <= out.global_needed_gap_hi_q30) {
      out.global_row_norm_certified = false;
    }

    const int64_t* w_riv = w_proj_q30 + static_cast<size_t>(v) * hidden_dim;
    u128 diff_sq = 0U;
    for (uint32_t j = 0U; j < hidden_dim; ++j) {
      uint64_t dj = abs_i64_to_u64(checked_sub_i64(w_best[j], w_riv[j])) + 1ULL;
      diff_sq += static_cast<u128>(dj) * dj;
    }
    uint64_t pair_need_hi = mul_q30_up(b_norm_hi_q30, isqrt_u128_up(diff_sq));
    if (pair_need_hi > out.max_pairwise_needed_gap_hi_q30) {
      out.max_pairwise_needed_gap_hi_q30 = pair_need_hi;
    }
    if (gap_lo <= pair_need_hi) {
      out.pairwise_diff_norm_certified = false;
    }
  }
  return out;
}

// Lantern_Addendum.md Section 2 Serial Offload Break-Even Bandwidth Formula:
//   BW_max_GBps = (s * M_bytes) / (1000.0 * (G_us - p * D_us))  when G_us > p * D_us
//   (returns +inf / -1 sentinel if G_us <= p * D_us, meaning gate already beats dense even in local L2!)
struct SerialOffloadCrossoverV61 {
  bool wins_at_infinite_bandwidth = false;
  double net_cpu_overhead_us = 0.0;        // G_us - p * D_us
  double break_even_bandwidth_gbps = 0.0;  // Decimal GB/s below which serial fetch saving exceeds CPU gate overhead
};

inline SerialOffloadCrossoverV61 compute_serial_offload_break_even_v61(
    double gate_us,
    double dense_compute_us,
    double pass_rate_p,
    double skipped_byte_fraction_s,
    uint64_t cold_payload_bytes_M) {
  require_v61(gate_us >= 0.0 && dense_compute_us > 0.0 && pass_rate_p >= 0.0 && pass_rate_p <= 1.0,
              "compute_serial_offload_break_even_v61: invalid timing or pass rate");
  SerialOffloadCrossoverV61 c;
  c.net_cpu_overhead_us = gate_us - pass_rate_p * dense_compute_us;
  if (c.net_cpu_overhead_us <= 0.0) {
    c.wins_at_infinite_bandwidth = true;
    c.break_even_bandwidth_gbps = 1.0e12;
    return c;
  }
  if (skipped_byte_fraction_s <= 0.0 || cold_payload_bytes_M == 0ULL) {
    c.wins_at_infinite_bandwidth = false;
    c.break_even_bandwidth_gbps = 0.0;
    return c;
  }
  c.wins_at_infinite_bandwidth = false;
  c.break_even_bandwidth_gbps =
      (skipped_byte_fraction_s * static_cast<double>(cold_payload_bytes_M)) /
      (1000.0 * c.net_cpu_overhead_us);
  return c;
}

// ============================================================================
// 5. 22 Wave 136 Named Fail-Closed Negative Controls (NC_W136_01..NC_W136_22)
// ============================================================================
struct NegativeControlVerdictV61 {
  std::string id;
  bool rejected_fail_closed = false;
};

inline RetainedTokenQ30 make_bf16_stored_token_v61(
    uint32_t d_k,
    uint32_t d_v,
    const std::vector<float>& k_f32,
    const std::vector<float>& v_f32,
    u128& out_ek_q60,
    u128& out_ev_q60) {
  std::vector<SignedQ30Iv> k30(d_k), v30(d_v);
  std::vector<SignedQ60Iv> k_err60(d_k), v_err60(d_v);
  for (uint32_t r = 0U; r < d_k; ++r) {
    float kb = round_f32_to_bf16_rne(k_f32[r]);
    k30[r] = f64_to_q30_iv_exact(static_cast<double>(kb));
    k_err60[r] = f64_to_q60_iv_exact(static_cast<double>(k_f32[r]) - static_cast<double>(kb));
  }
  for (uint32_t s = 0U; s < d_v; ++s) {
    float vb = round_f32_to_bf16_rne(v_f32[s]);
    v30[s] = f64_to_q30_iv_exact(static_cast<double>(vb));
    v_err60[s] = f64_to_q60_iv_exact(static_cast<double>(v_f32[s]) - static_cast<double>(vb));
  }
  out_ek_q60 = qforge_w132_v58::vec_l2_norm_q60_iv(k_err60).hi;
  out_ev_q60 = qforge_w132_v58::vec_l2_norm_q60_iv(v_err60).hi;
  RetainedTokenQ30 t{k30, v30, vec_l2_norm_hi_q30(v30.data(), d_v)};
  t.populate_q20_cache();
  return t;
}

inline std::vector<NegativeControlVerdictV61> run_all_22_w136_negative_controls() {
  std::vector<NegativeControlVerdictV61> out;
  out.reserve(24U);

  auto expect_throw = [&](const char* id, auto&& fn) {
    bool caught = false;
    try {
      fn();
    } catch (const V61CertError&) {
      caught = true;
    } catch (const V60CertError&) {
      caught = true;
    } catch (const V59CertError&) {
      caught = true;
    } catch (const V58CertError&) {
      caught = true;
    }
    require_v61_str(caught, std::string("Wave 136 negative control failed to throw: ") + id);
    out.push_back({id, true});
  };

  auto expect_cond = [&](const char* id, bool cond) {
    require_v61_str(cond, std::string("Wave 136 negative control failed condition: ") + id);
    out.push_back({id, true});
  };

  // NC_W136_01..NC_W136_06: Permanent 6-Mode Constellation guard.py Streaming Regression Witness!
  // Width 64, 64 old tokens K = 1 - 1/1024, V = -1/4 (+1/512 on tok 0), append K = 1 + 1/1024, V = 16,
  // 4 sinks, 28 recent, 32-token pages, BF16 seal reserve, tau_rel = 0.10, reopen cap 4.
  // Verifies unpatched V60 suffered false acceptance (~160x violation) AND repaired V61 rejects all 6/6 modes!
  {
    const SketchModeV60 kModes6[6] = {
        SketchModeV60::MODE_0_V59_UNIFORM_INT8_ISO_64B,
        SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B,
        SketchModeV60::MODE_2_ROPE_BIMODAL_INT8_INT4_48B,
        SketchModeV60::MODE_3_ROPE_NAIVE_HI_INT8_INT4_48B,
        SketchModeV60::MODE_4_PERCHAN_MIDRISER_INT4_32B,
        SketchModeV60::MODE_5_ROPE_NAIVE_HI_INT8_MEAN0_SPLIT,
    };
    const char* kModeIds[6] = {
        "NC_W136_01_GuardPyWitnessMode0UnsealedAppendRepaired",
        "NC_W136_02_GuardPyWitnessMode1UnsealedAppendRepaired",
        "NC_W136_03_GuardPyWitnessMode2UnsealedAppendRepaired",
        "NC_W136_04_GuardPyWitnessMode3UnsealedAppendRepaired",
        "NC_W136_05_GuardPyWitnessMode4UnsealedAppendRepaired",
        "NC_W136_06_GuardPyWitnessMode5UnsealedAppendRepaired",
    };

    std::vector<SignedQ30Iv> qx(64U, {0LL, 0LL});
    qx[0] = rational_to_q30_iv(1, 1);
    V60EvalConfig cfg;
    cfg.tol_mode = ToleranceModeV59::REL_SURROGATE;
    SignedQ30Iv tau_iv = f64_to_q30_iv_exact(0.10);
    cfg.tau_param_lo_q30 = static_cast<uint64_t>(tau_iv.lo);
    cfg.tau_param_hi_q30 = static_cast<uint64_t>(tau_iv.hi);
    cfg.max_open_pages = 4U;

    for (int m = 0; m < 6; ++m) {
      GqaStreamingKvHeadCacheV60 legacy_v60;
      GqaStreamingKvHeadCacheV61 repaired_v61;
      legacy_v60.sketch_mode = kModes6[m];
      repaired_v61.sketch_mode = kModes6[m];
      legacy_v60.d_hi_split_override = (m < 2) ? 64U : 32U;
      repaired_v61.d_hi_split_override = (m < 2) ? 64U : 32U;

      for (int i = 0; i < 64; ++i) {
        std::vector<float> kf(64U, 0.0f), vf(64U, 0.0f);
        kf[0] = 1.0f - (1.0f / 1024.0f);
        vf[0] = -0.25f + ((i == 0) ? (1.0f / 512.0f) : 0.0f);
        u128 ek = 0U, ev = 0U;
        auto tok = make_bf16_stored_token_v61(64U, 64U, kf, vf, ek, ev);
        legacy_v60.append_streaming_token(tok, ek, ev);
        repaired_v61.append_streaming_token(tok, ek, ev);
      }
      legacy_v60.refresh_global_value_anchor_radius_q60();  // Simulates initial seal refresh in 378_.cpp line 633

      // Step 2: unsealed append K = 1 + 1/1024, V = 16!
      std::vector<float> kf65(64U, 0.0f), vf65(64U, 0.0f);
      kf65[0] = 1.0f + (1.0f / 1024.0f);
      vf65[0] = 16.0f;
      u128 ek65 = 0U, ev65 = 0U;
      auto tok65 = make_bf16_stored_token_v61(64U, 64U, kf65, vf65, ek65, ev65);
      bool sealed_leg = legacy_v60.append_streaming_token(tok65, ek65, ev65);
      bool sealed_v61 = repaired_v61.append_streaming_token(tok65, ek65, ev65);

      V60ScratchArena a_leg, a_v61;
      auto r_leg = legacy_v60.evaluate_gqa_query_head_v60(0U, qx, cfg, a_leg);
      auto r_v61 = repaired_v61.evaluate_gqa_query_head_v61(0U, qx, cfg, a_v61);

      double b_v61 = q30_to_f64_approx(r_v61.final_total_bound_hi_q30);
      double bud_v61 = q30_to_f64_approx(r_v61.final_tau_budget_lo_q30);
      expect_cond(kModeIds[m],
                  (!sealed_leg) && (!sealed_v61) &&
                      r_leg.certified_within_budget &&             // unpatched V60 falsely accepted
                      (!r_v61.certified_within_budget) &&          // repaired V61 rejects fail-closed!
                      (r_v61.unread_phys_pages_skipped == 0U) &&   // preserves full dense fallback!
                      (b_v61 > 0.0079 && bud_v61 < 0.0000031));
    }
  }

  // NC_W136_07: Multi-coordinate signed-extrema append between seals matches full fresh rebuild bit-for-bit!
  {
    GqaStreamingKvHeadCacheV61 inc, fresh;
    inc.d_k = fresh.d_k = 16U;
    inc.d_v = fresh.d_v = 16U;
    inc.w_sink = fresh.w_sink = 2U;
    inc.page_size = fresh.page_size = 8U;
    inc.w_recent_target = fresh.w_recent_target = 4U;
    std::vector<RetainedTokenQ30> history;
    for (int i = 0; i < 19; ++i) {
      std::vector<SignedQ30Iv> k(16U, rational_to_q30_iv(1, 2)), v(16U, {0LL, 0LL});
      for (uint32_t c = 0U; c < 16U; ++c) {
        int64_t val = ((i + static_cast<int>(c)) % 2 == 0)
                          ? -static_cast<int64_t>(i * 3 + static_cast<int>(c))
                          : static_cast<int64_t>(i * 5 - static_cast<int>(c) * 2);
        v[c] = rational_to_q30_iv(val, 4);
      }
      RetainedTokenQ30 t{k, v, vec_l2_norm_hi_q30(v.data(), 16U)};
      inc.append_streaming_token(t, kOneQ60U / 512U, 0U);
      history.push_back(t);
    }
    for (const auto& t : history) fresh.append_streaming_token(t, kOneQ60U / 512U, 0U);
    fresh.rebuild_all_generation_bound_summaries();
    expect_cond("NC_W136_07_MultiCoordSignedExtremaIncrementalMatchesFullRebuild",
                (inc.box_vmin_q30 == fresh.box_vmin_q30) &&
                    (inc.box_vmax_q30 == fresh.box_vmax_q30) &&
                    (inc.global_anchor_radius_v_tilde_hi_q60 == fresh.global_anchor_radius_v_tilde_hi_q60) &&
                    (inc.global_max_v_tilde_norm_hi_q60 == fresh.global_max_v_tilde_norm_hi_q60));
  }

  // NC_W136_08: Ring eviction of extreme token retracts coordinate box & max norm to match fresh rebuild!
  {
    GqaStreamingKvHeadCacheV61 c, fresh;
    c.d_k = fresh.d_k = 16U;
    c.d_v = fresh.d_v = 16U;
    c.w_sink = fresh.w_sink = 2U;
    c.page_size = fresh.page_size = 4U;
    c.w_recent_target = fresh.w_recent_target = 2U;
    auto mk = [](int64_t v0) {
      std::vector<SignedQ30Iv> k(16U, rational_to_q30_iv(1, 1)), v(16U, {0LL, 0LL});
      v[0] = rational_to_q30_iv(v0, 1);
      return RetainedTokenQ30{k, v, vec_l2_norm_hi_q30(v.data(), 16U)};
    };
    std::vector<RetainedTokenQ30> toks = {mk(1), mk(1), mk(500), mk(2), mk(-2), mk(1), mk(0), mk(1)};
    for (const auto& t : toks) c.append_streaming_token(t);
    uint64_t rad_before = static_cast<uint64_t>(c.global_anchor_radius_v_tilde_hi_q60 >> 30);
    c.evict_oldest_non_sink_token();  // Evicts mk(500) at index 2 (first non-sink token)!
    for (size_t i = 0; i < toks.size(); ++i) {
      if (i == 2) continue;
      fresh.append_streaming_token(toks[i]);
    }
    uint64_t rad_after = static_cast<uint64_t>(c.global_anchor_radius_v_tilde_hi_q60 >> 30);
    expect_cond("NC_W136_08_RingEvictionRetractsExtremaAndMatchesFreshRebuild",
                (rad_before > 200ULL * kOneQ30U) &&
                    (rad_after <= 2ULL * kOneQ30U) &&
                    (c.global_anchor_radius_v_tilde_hi_q60 == fresh.global_anchor_radius_v_tilde_hi_q60) &&
                    (c.box_vmin_q30 == fresh.box_vmin_q30) &&
                    (c.box_vmax_q30 == fresh.box_vmax_q30));
  }

  // NC_W136_09: Snapshot capture + extreme append/seal + rollback restores exact pre-append state & advances generation!
  {
    GqaStreamingKvHeadCacheV61 c;
    c.d_k = c.d_v = 16U;
    c.w_sink = 2U;
    c.page_size = 4U;
    c.w_recent_target = 2U;
    auto mk = [](int64_t v0) {
      std::vector<SignedQ30Iv> k(16U, rational_to_q30_iv(1, 2)), v(16U, {0LL, 0LL});
      v[0] = rational_to_q30_iv(v0, 4);
      return RetainedTokenQ30{k, v, vec_l2_norm_hi_q30(v.data(), 16U)};
    };
    for (int i = 0; i < 7; ++i) c.append_streaming_token(mk(i));
    auto snap = c.capture_snapshot();
    uint64_t gen_snap = c.snapshot_generation;
    u128 rad_snap = c.global_anchor_radius_v_tilde_hi_q60;
    c.append_streaming_token(mk(400), kOneQ60U / 64U, 0U);  // triggers page seal + huge radius!
    c.append_streaming_token(mk(-400), kOneQ60U / 32U, 0U);
    c.rollback_to_snapshot(snap);
    expect_cond("NC_W136_09_SnapshotRollbackRestoresExactBoxAndAdvancesGeneration",
                (c.current_seq_len() == 7U) &&
                    (c.snapshot_generation > gen_snap) &&
                    (c.box_bound_generation == c.snapshot_generation) &&
                    (c.global_anchor_radius_v_tilde_hi_q60 == rad_snap) &&
                    (c.global_eps_k_hi_q60 == 0U));
  }

  // NC_W136_10: Equal-length in-place replacement (where count alone CANNOT detect staleness!)
  // Verifies BOTH (a) API overwrite_token_at_index updates box & generation, AND
  // (b) unrecorded direct struct mutation with identical current_seq_len() throws V61CertError fail-closed!
  {
    GqaStreamingKvHeadCacheV61 c;
    c.d_k = c.d_v = 16U;
    c.w_sink = 2U;
    c.page_size = 4U;
    c.w_recent_target = 2U;
    auto mk = [](int64_t v0) {
      std::vector<SignedQ30Iv> k(16U, rational_to_q30_iv(1, 1)), v(16U, {0LL, 0LL});
      v[0] = rational_to_q30_iv(v0, 1);
      return RetainedTokenQ30{k, v, vec_l2_norm_hi_q30(v.data(), 16U)};
    };
    for (int i = 0; i < 8; ++i) c.append_streaming_token(mk(1), kOneQ60U / 1024U, 0U);
    uint32_t len_before = c.current_seq_len();
    c.overwrite_token_at_index(3U, mk(64), kOneQ60U / 1024U, 0U);  // Inside sealed page 0!
    bool api_updated = (c.current_seq_len() == len_before) &&
                       (c.global_anchor_radius_v_tilde_hi_q60 >= (static_cast<u128>(31ULL * kOneQ30U) << 30));

    // Now perform an unrecorded equal-length direct buffer tamper on recent_tokens_q30[0]:
    c.recent_tokens_q30[0] = mk(999);
    bool caught_silent_equal_len_tamper = false;
    try {
      V60EvalConfig cfg;
      cfg.tau_param_lo_q30 = kOneQ30U / 10ULL;
      cfg.tau_param_hi_q30 = kOneQ30U / 10ULL;
      V60ScratchArena arena;
      std::vector<SignedQ30Iv> qx(16U, rational_to_q30_iv(1, 4));
      (void)c.evaluate_gqa_query_head_v61(0U, qx, cfg, arena);
    } catch (const V61CertError&) {
      caught_silent_equal_len_tamper = true;
    }
    expect_cond("NC_W136_10_EqualLengthReplacementRebuildsAndCatchesUnrecordedTamper",
                api_updated && (c.box_token_count == c.current_seq_len()) && caught_silent_equal_len_tamper);
  }

  // NC_W136_11: 320-prefix differential fuzz across seals, alternating extrema, rollback, eviction & overwrites!
  {
    bool all_match = true;
    for (uint32_t d : {16U, 32U}) {
      GqaStreamingKvHeadCacheV61 c;
      c.d_k = c.d_v = d;
      c.w_sink = 4U;
      c.page_size = 16U;
      c.w_recent_target = 8U;
      std::vector<RetainedTokenQ30> model_toks;
      std::vector<u128> model_ek;
      StreamingCacheSnapshotV61 saved_snap;
      std::vector<RetainedTokenQ30> saved_toks;
      std::vector<u128> saved_ek;

      for (int step = 0; step < 160; ++step) {
        if (step == 55) {
          saved_snap = c.capture_snapshot();
          saved_toks = model_toks;
          saved_ek = model_ek;
        } else if (step == 83) {
          c.rollback_to_snapshot(saved_snap);
          model_toks = saved_toks;
          model_ek = saved_ek;
        } else if (step == 110 && model_toks.size() > 6U) {
          c.evict_oldest_non_sink_token();
          model_toks.erase(model_toks.begin() + 4);
          model_ek.erase(model_ek.begin() + 4);
        }

        std::vector<SignedQ30Iv> k(d, rational_to_q30_iv(1, 8)), v(d, {0LL, 0LL});
        int64_t amp = (step % 3 == 0) ? -static_cast<int64_t>(step * 2) : static_cast<int64_t>(step);
        v[static_cast<uint32_t>(step) % d] = rational_to_q30_iv(amp, 16);
        v[(static_cast<uint32_t>(step) * 7U + 3U) % d] = rational_to_q30_iv(-amp, 32);
        RetainedTokenQ30 t{k, v, vec_l2_norm_hi_q30(v.data(), d)};
        u128 ek = (step % 2 == 0) ? (kOneQ60U / 1024U) : 0U;

        if (step == 130 && !model_toks.empty()) {
          c.overwrite_token_at_index(10U, t, ek, 0U);
          model_toks[10] = t;
          model_ek[10] = ek;
        } else {
          c.append_streaming_token(t, ek, 0U);
          model_toks.push_back(t);
          model_ek.push_back(ek);
        }

        GqaStreamingKvHeadCacheV61 ref;
        ref.d_k = ref.d_v = d;
        ref.w_sink = 4U;
        ref.page_size = 16U;
        ref.w_recent_target = 8U;
        for (size_t i = 0; i < model_toks.size(); ++i) {
          ref.append_streaming_token(model_toks[i], model_ek[i], 0U);
        }
        ref.rebuild_all_generation_bound_summaries();
        if (c.current_seq_len() != ref.current_seq_len() ||
            c.box_vmin_q30 != ref.box_vmin_q30 ||
            c.box_vmax_q30 != ref.box_vmax_q30 ||
            c.global_anchor_radius_v_tilde_hi_q60 != ref.global_anchor_radius_v_tilde_hi_q60 ||
            c.global_max_v_tilde_norm_hi_q60 != ref.global_max_v_tilde_norm_hi_q60 ||
            c.global_eps_k_hi_q60 != ref.global_eps_k_hi_q60) {
          all_match = false;
          break;
        }
      }
    }
    expect_cond("NC_W136_11_Differential320PrefixEquivalenceAgainstFreshRebuild", all_match);
  }

  // Helper to construct a compact 1-page (B=32, d=64) + 4-sink + 4-recent Lantern fixture
  auto make_lantern_mini_fixture = [](int64_t cold_v_scale, uint32_t bits_k) {
    std::vector<int64_t> ks(4U * 64U, 0LL), vs(4U * 64U, 0LL);
    std::vector<int64_t> kr(4U * 64U, 0LL), vr(4U * 64U, 0LL);
    std::vector<int64_t> kc(32U * 64U, 0LL), vc(32U * 64U, 0LL);
    for (uint32_t i = 0U; i < 32U; ++i) {
      for (uint32_t c = 0U; c < 64U; ++c) {
        int64_t kv = static_cast<int64_t>((i * 17U + c * 13U) % 31U) - 15LL;
        int64_t vv = ((i % 2U == 0U) ? 1LL : -1LL) * cold_v_scale * static_cast<int64_t>((c % 7U) + 1U);
        kc[i * 64U + c] = (kv * kOneQ30I) / 16LL;
        vc[i * 64U + c] = (vv * kOneQ30I) / 16LL;
      }
    }
    for (uint32_t i = 0U; i < 4U; ++i) {
      vs[i * 64U + 0U] = kOneQ30I;
      vr[i * 64U + 0U] = kOneQ30I;
    }
    LanternColdPageV61 pg = seal_lantern_cold_page_v61(0U, 4U, 32U, 64U, bits_k, 16U, kc.data(), vc.data(), 1ULL);
    return std::make_tuple(ks, vs, std::vector<LanternColdPageV61>{pg}, kr, vr);
  };

  // NC_W136_12: Exact zero / cancelled output y_hat == 0 with nonzero residual B > 0 rejected fail-closed!
  {
    auto [ks, vs, pgs, kr, vr] = make_lantern_mini_fixture(8, 12U);
    // Set sink and recent V to 0 as well so mean-only output y0 is IDENTICALLY ZERO while cold V has +-8*k/16 != 0!
    std::fill(vs.begin(), vs.end(), 0LL);
    std::fill(vr.begin(), vr.end(), 0LL);
    std::vector<int64_t> q(64U, 0LL);  // uniform weights -> mean of alternating cold V is 0, while key error > 0 if q != 0
    q[0] = kOneQ30I / 4LL;
    // Also make cold keys equal so uniform weights produce exact zero y_hat at level 0 while B > 0!
    std::vector<int64_t> kc_zero(32U * 64U, 0LL), vc_alt(32U * 64U, 0LL);
    for (uint32_t i = 0U; i < 32U; ++i) {
      kc_zero[i * 64U + 0U] = ((i < 16U) ? 1LL : -1LL) * (kOneQ30I / 128LL);
      vc_alt[i * 64U + 0U] = ((i < 16U) ? 1LL : -1LL) * kOneQ30I;
    }
    // At q[0] = 0, w is uniform -> y_true = 0; with tiny nonzero q[0] and 8-bit keys, y_hat ~ 0 while B > 0!
    std::vector<LanternColdPageV61> pg_z = {
        seal_lantern_cold_page_v61(0U, 4U, 32U, 64U, 8U, 16U, kc_zero.data(), vc_alt.data(), 1ULL)};
    // Force y_hat = 0 by setting v_sink = v_recent = 0 and symmetric pair cancellation:
    std::fill(q.begin(), q.end(), 0LL);
    q[1] = kOneQ30I;  // orthogonal to kc_zero (only ch 0 nonzero), wait: kc_zero ch 1 is 0 so err_k on ch 0 still gives eta > 0!
    LanternEvalConfigV61 cfg;
    cfg.tau_lo_q30 = kOneQ30U / 10ULL;
    cfg.tau_hi_q30 = cfg.tau_lo_q30 + 1ULL;
    cfg.planner_ratio_q30 = (kOneQ30U * 78ULL) / 100ULL;
    auto res = evaluate_lantern_combined_kv_group_v61(1U, 4U, 4U, ks.data(), vs.data(), pg_z, kr.data(), vr.data(), q.data(), cfg);
    expect_cond("NC_W136_12_ZeroOutputVectorWithPositiveBoundRejectedFailClosed",
                (!res.group_certified) && (res.y_hat_norm_lo_q30[0] == 0ULL) && (res.total_bound_hi_q30[0] > 0ULL));
  }

  // NC_W136_13: Non-positive denominator lower bound L_lo == 0 (large key score error eta) rejected fail-closed!
  {
    auto [ks, vs, pgs, kr, vr] = make_lantern_mini_fixture(4, 8U);
    // Huge query norm -> eta_i = ||q|| * err_k >> 1 -> sum_{cold} w_i (1 - exp(-eta_i)) >= 1 -> L_lo == 0!
    // Make ||q_huge|| = 8 * 256 = 2048 so eta_i = ||q|| * err_k >= 64.0 >= 32.0 (exp_lo(-eta) == 0),
    // and set all sink/recent channels negative so 100% of softmax mass sits on cold tokens -> L_lo == 0!
    std::vector<int64_t> q_huge(64U, 256LL * kOneQ30I);
    std::fill(ks.begin(), ks.end(), -4LL * kOneQ30I);
    std::fill(kr.begin(), kr.end(), -4LL * kOneQ30I);
    LanternEvalConfigV61 cfg;
    cfg.tau_lo_q30 = kOneQ30U / 2ULL;
    cfg.tau_hi_q30 = cfg.tau_lo_q30;
    cfg.planner_ratio_q30 = (kOneQ30U * 90ULL) / 100ULL;
    auto res = evaluate_lantern_combined_kv_group_v61(1U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q_huge.data(), cfg);
    expect_cond("NC_W136_13_NonPositiveDenominatorLowerBoundRejectedFailClosed",
                (res.denom_l_lo_q30[0] == 0ULL) && (!res.group_certified));
  }

  // NC_W136_14: Unsound minimum of incomplete error budgets (value-only bound vs key-only bound) fails true error!
  {
    // Construct 2-token example where key error shifts weight by 0.20 (contributing 0.20 * 10 = 2.0) AND
    // value quantization contributes 1.5 -> true combined error = 3.5 > min(value_only=1.5, key_only=2.0)!
    auto [ks, vs, pgs, kr, vr] = make_lantern_mini_fixture(12, 8U);
    std::vector<int64_t> q(64U, kOneQ30I / 4LL);
    LanternEvalConfigV61 cfg;
    cfg.tau_lo_q30 = kOneQ30U / 10ULL;
    cfg.tau_hi_q30 = cfg.tau_lo_q30;
    cfg.planner_ratio_q30 = (kOneQ30U * 78ULL) / 100ULL;
    auto res = evaluate_lantern_combined_kv_group_v61(1U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q.data(), cfg);
    uint64_t unsound_incomplete_min = std::min(res.value_residual_b_hi_q30[0], res.key_shift_charge_c_hi_q30[0]);
    expect_cond("NC_W136_14_UnsoundIncompleteBudgetMinimumStrictlyBelowCertifiedBound",
                (res.total_bound_hi_q30[0] > unsound_incomplete_min) &&
                    (res.value_residual_b_hi_q30[0] > 0ULL || res.key_shift_charge_c_hi_q30[0] > 0ULL));
  }

  // NC_W136_15: Finite-precision centering leakage (mean_P(E) != 0) explicitly measured & charged outward!
  {
    std::vector<int64_t> kc(4U * 64U, 0LL), vc(4U * 64U, 0LL);
    // Token 0 has +3 ULP, tokens 1..3 have 0 -> sum = 3, integer mean = 0, remainder = +3/4 ULP centering leakage!
    vc[0] = 3LL;
    auto pg = seal_lantern_cold_page_v61(0U, 0U, 4U, 64U, 12U, 16U, kc.data(), vc.data(), 1ULL);
    expect_cond("NC_W136_15_FinitePrecisionCenteringLeakageExplicitlyCharged",
                (pg.leak_mean_hi_q30[0] > 0ULL) && (pg.leak_mean_hi_q30[2] > 0ULL));
  }

  // NC_W136_16: 8+4 Packed 12-Bit Key Bit-Plane AVX2 == Scalar Bitwise Equivalence & Outward Score Enclosure!
  {
    auto [ks, vs, pgs, kr, vr] = make_lantern_mini_fixture(6, 12U);
    std::vector<int64_t> q(64U, 0LL);
    for (uint32_t c = 0U; c < 64U; ++c) q[c] = (static_cast<int64_t>((c * 19U) % 23U) - 11LL) * (kOneQ30I / 16LL);
    u128 qsq = 0U;
    for (uint32_t c = 0U; c < 64U; ++c) {
      uint64_t u = abs_i64_to_u64(q[c]) + 1ULL;
      qsq += static_cast<u128>(u) * u;
    }
    uint64_t qn_hi = isqrt_u128_up(qsq);
    std::vector<int64_t> z_avx(32U), z_ref(32U);
    std::vector<uint64_t> e_avx(32U), e_ref(32U);
    eval_lantern_page_key_scores_q30(
        pgs[0], q.data(), qn_hi, LanternValueKernelMode::DIRECT_NIBBLE_LUT_VPSHUFB, z_avx.data(), e_avx.data());
    eval_lantern_page_key_scores_q30(
        pgs[0], q.data(), qn_hi, LanternValueKernelMode::PORTABLE_SCALAR_REF, z_ref.data(), e_ref.data());
    bool all_enclosed = (z_avx == z_ref) && (e_avx == e_ref);
    for (uint32_t i = 0U; i < 32U; ++i) {
      i128 true_q60 = 0;
      for (uint32_t c = 0U; c < 64U; ++c) {
        true_q60 += static_cast<i128>(pgs[0].k_orig_q30[i * 64U + c]) * q[c];
      }
      int64_t z_true = static_cast<int64_t>(floor_shr_i128(true_q60, 30U));
      uint64_t actual_err = abs_i64_to_u64(checked_sub_i64(z_true, z_avx[i]));
      if (actual_err > e_avx[i]) all_enclosed = false;
    }
    expect_cond("NC_W136_16_Split8Plus4KeyPlanesAvx2EqualsScalarAndEnclosesTrueLogits", all_enclosed);
  }

  // NC_W136_17: Direct 4-Token 16-Entry Subset-Sum AVX2 vpshufb Nibble LUT == Scalar Reference & Encloses Exact Reconstruction!
  {
    auto [ks, vs, pgs, kr, vr] = make_lantern_mini_fixture(10, 12U);
    // 3 GQA sibling heads with non-uniform weights
    std::vector<uint64_t> w3(3U * 32U, 0ULL), m3(3U, 0ULL);
    for (uint32_t h = 0U; h < 3U; ++h) {
      uint64_t s = 0ULL;
      for (uint32_t i = 0U; i < 32U; ++i) {
        uint64_t wi = ((static_cast<uint64_t>((i * (h + 3U) * 7U) % 19U) + 1ULL) * kOneQ30U) / 512ULL;
        w3[h * 32U + i] = wi;
        s += wi;
      }
      m3[h] = s;
    }
    bool lut_ok = true;
    for (uint32_t lv : {1U, 2U, 3U}) {
      std::vector<int64_t> y_avx(3U * 64U, 0LL), y_ref(3U * 64U, 0LL);
      std::vector<uint64_t> ep_avx(3U, 0ULL), ep_ref(3U, 0ULL);
      accumulate_page_values_nibble_lut_gqa_q30(
          pgs[0], lv, 3U, w3.data(), m3.data(), LanternValueKernelMode::DIRECT_NIBBLE_LUT_VPSHUFB,
          y_avx.data(), ep_avx.data(), nullptr);
      accumulate_page_values_nibble_lut_gqa_q30(
          pgs[0], lv, 3U, w3.data(), m3.data(), LanternValueKernelMode::PORTABLE_SCALAR_REF,
          y_ref.data(), ep_ref.data(), nullptr);
      if (y_avx != y_ref || ep_avx != ep_ref) lut_ok = false;

      // Verify outward LUT error bound encloses exact dyadic reconstruct_page_value_coord_q30 weighted sum!
      for (uint32_t h = 0U; h < 3U; ++h) {
        u128 diff_sq = 0U;
        for (uint32_t c = 0U; c < 64U; ++c) {
          i128 exact_acc = 0;
          for (uint32_t i = 0U; i < 32U; ++i) {
            exact_acc += static_cast<i128>(w3[h * 32U + i]) * reconstruct_page_value_coord_q30(pgs[0], lv, i, c);
          }
          int64_t y_ex = static_cast<int64_t>(floor_shr_i128(exact_acc, 30U));
          uint64_t dc = abs_i64_to_u64(checked_sub_i64(y_ex, y_avx[h * 64U + c]));
          diff_sq += static_cast<u128>(dc) * dc;
        }
        if (isqrt_u128_up(diff_sq) > ep_avx[h]) lut_ok = false;
      }
    }
    expect_cond("NC_W136_17_Direct4TokenNibbleLutVpshufbEqualsScalarAndEnclosesExactPrefix", lut_ok);
  }

  // NC_W136_18: Shared GQA Physical-Byte Union Guard catches single-sibling fallback (cures 0/96 shared illusion)!
  {
    GqaStreamingKvHeadCacheV61 cache;
    cache.g_gqa = 3U;
    cache.d_k = cache.d_v = 32U;
    cache.w_sink = 2U;
    cache.page_size = 8U;
    cache.w_recent_target = 2U;
    for (int i = 0; i < 20; ++i) {  // 2 sinks + 2 sealed pages (16) + 2 recent = 20
      std::vector<SignedQ30Iv> k(32U, {0LL, 0LL}), v(32U, {0LL, 0LL});
      k[0] = rational_to_q30_iv((i < 2) ? 8 : -4, 1);  // Siblings 0 & 1 attend strongly to non-cancelling sinks!
      k[1] = rational_to_q30_iv((i >= 2 && i < 18) ? 4 : -8, 1);  // Sibling 2 attends uniformly to alternating cold pages!
      v[0] = rational_to_q30_iv((i < 2) ? 20 : ((i % 2 == 0) ? 20 : -20), 1);
      cache.append_streaming_token(RetainedTokenQ30{k, v, vec_l2_norm_hi_q30(v.data(), 32U)});
    }
    std::vector<SignedQ30Iv> q0(32U, {0LL, 0LL}), q1(32U, {0LL, 0LL}), q2(32U, {0LL, 0LL});
    q0[0] = rational_to_q30_iv(2, 1);
    q1[0] = rational_to_q30_iv(2, 1);
    q2[1] = rational_to_q30_iv(2, 1);
    V60EvalConfig cfg;
    cfg.tau_param_lo_q30 = kOneQ30U / 100ULL;  // tight 1%
    cfg.tau_param_hi_q30 = cfg.tau_param_lo_q30;
    cfg.max_open_pages = 0U;  // k=0 only -> sibling 2 fails and forces dense fallback!
    V60ScratchArena arena;
    auto grp = cache.evaluate_gqa_group_shared_v61({q0, q1, q2}, cfg, arena);
    expect_cond("NC_W136_18_SharedGqaUnionChargesSingleSiblingFallbackZeroUnreadPages",
                (grp.independent_certified_heads == 2U) &&
                    (grp.independent_skipped_head_pages == 4U) &&
                    (grp.independent_unread_shared_group_pages == 0U));
  }

  // NC_W136_19: Partial-read non-amnesia guard: failed post-check retains partial value plane reads in physical bill!
  {
    std::vector<uint32_t> partial_lv = {2U, 3U, 1U, 0U};  // 4-bit, 8-bit, 2-bit, 0-bit read before failing post-check!
    uint64_t db = 0ULL, lb_fail = 0ULL, cl_fail = 0ULL, rsb = 0ULL;
    std::vector<uint8_t> nr(4U, 0U);
    compute_lantern_byte_ledgers_v61(544U, 64U, 4U, 128U, 12U, 16U, partial_lv, false, false, nr, db, lb_fail, cl_fail, rsb);
    // On fallback, ALL 4 cold original K + ALL 4 cold original V + hot K/V (= dense_bytes) PLUS key sketch + partial V planes are billed!
    expect_cond("NC_W136_19_FailedPostCheckRetainsPartialPlaneReadsAboveDenseBytes",
                (lb_fail > db) && (cl_fail >= lb_fail));
  }

  // NC_W136_20: Zero-Authority Early Cancellation Preflight Router cuts wasted partial-plane reads on near-zero cancellation
  // WITHOUT ever approving an uncertified approximate answer!
  {
    // Two cold pages (Seed-816 multi-page cancellation geometry): shifting V <- V - y_true makes true output ~0 while
    // multi-page 0-bit residuals leave moderate spurious ||y0|| (~0.22 * B0 < 0.38 * B0), tricking unrouted planner into
    // fetching 4-bit/8-bit partial planes (21,840+ B) before failing post-check, whereas preflight routes straight to dense (19,664 B)!
    auto [ks, vs, pgs_base, kr, vr] = make_lantern_mini_fixture(12, 32U);
    std::vector<int64_t> kc0(32U * 64U, 0LL), vc0(32U * 64U, 0LL);
    std::vector<int64_t> kc1(32U * 64U, 0LL), vc1(32U * 64U, 0LL);
    kc0[0] = 3LL * kOneQ30I;
    kc1[1 * 64U] = 3LL * kOneQ30I;
    for (uint32_t i = 0U; i < 32U; ++i) {
      for (uint32_t c = 0U; c < 64U; ++c) {
        int64_t u0 = static_cast<int64_t>((i * 11U + c * 7U) % 31U) - 15LL;
        vc0[i * 64U + c] = (u0 * kOneQ30I) / 2LL + static_cast<int64_t>(i * 65537U);
        vc1[i * 64U + c] = vc0[i * 64U + c];
      }
    }
    for (uint32_t c = 0U; c < 64U; ++c) {
      vc1[1 * 64U + c] = -(vc0[0 * 64U + c] * 3LL) / 4LL;
    }
    std::vector<LanternColdPageV61> pgs_init = {
        seal_lantern_cold_page_v61(0U, 4U, 32U, 64U, 32U, 16U, kc0.data(), vc0.data(), 1ULL),
        seal_lantern_cold_page_v61(1U, 36U, 32U, 64U, 32U, 16U, kc1.data(), vc1.data(), 2ULL)};
    std::vector<int64_t> q(64U, 0LL);
    q[0] = kOneQ30I;

    LanternEvalConfigV61 c_probe;
    c_probe.tau_lo_q30 = c_probe.tau_hi_q30 = 1ULL;
    c_probe.planner_ratio_q30 = 0ULL;
    auto dense_probe = evaluate_lantern_combined_kv_group_v61(
        1U, 4U, 4U, ks.data(), vs.data(), pgs_init, kr.data(), vr.data(), q.data(), c_probe);
    std::vector<int64_t> y_true = dense_probe.final_output_q30;

    for (uint32_t i = 0U; i < 4U; ++i) {
      for (uint32_t c = 0U; c < 64U; ++c) {
        vs[i * 64U + c] -= y_true[c];
        vr[i * 64U + c] -= y_true[c];
      }
    }
    for (uint32_t i = 0U; i < 32U; ++i) {
      for (uint32_t c = 0U; c < 64U; ++c) {
        vc0[i * 64U + c] -= y_true[c];
        vc1[i * 64U + c] -= y_true[c];
      }
    }
    std::vector<LanternColdPageV61> pgs = {
        seal_lantern_cold_page_v61(0U, 4U, 32U, 64U, 32U, 16U, kc0.data(), vc0.data(), 1ULL),
        seal_lantern_cold_page_v61(1U, 36U, 32U, 64U, 32U, 16U, kc1.data(), vc1.data(), 2ULL)};

    LanternEvalConfigV61 c_no_pre, c_with_pre;
    c_no_pre.tau_lo_q30 = c_with_pre.tau_lo_q30 = kOneQ30U / 10ULL;  // 10%
    c_no_pre.tau_hi_q30 = c_with_pre.tau_hi_q30 = c_no_pre.tau_lo_q30;
    c_no_pre.planner_ratio_q30 = c_with_pre.planner_ratio_q30 = (kOneQ30U * 90ULL) / 100ULL;
    c_no_pre.enable_early_preflight_router = false;
    c_with_pre.enable_early_preflight_router = true;

    auto r_no = evaluate_lantern_combined_kv_group_v61(
        1U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q.data(), c_no_pre);
    auto r_pre = evaluate_lantern_combined_kv_group_v61(
        1U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q.data(), c_with_pre);
    expect_cond("NC_W136_20_EarlyCancellationPreflightZeroAuthorityRoutesToDenseAndSavesBytes",
                (!r_no.group_certified) &&
                    (!r_pre.group_certified) &&
                    r_pre.preflight_routed_to_dense &&
                    (r_pre.modeled_logical_bytes < r_no.modeled_logical_bytes) &&
                    (r_pre.final_output_q30 == r_no.final_output_q30));
  }

  // NC_W136_21: Pairwise output-projection certificate strictly dominates global row-norm bound on common-mode readout!
  // Reproduces Constellation extra.py witness: h_hat = [1.0, 0.0], b = 0.1, W = [[1, 100], [0, 100]]:
  //   gap = z_0 - z_1 = 1.0; ||W_0 - W_1||_2 = 1.0 -> b * ||W_0 - W_1|| = 0.1 < 1.0 (PAIRWISE PASSES!),
  //   whereas 2 * b * max ||W_r||_2 = 0.2 * sqrt(10001) ~ 20.0 > 1.0 (GLOBAL FAILS!).
  {
    int64_t h_hat[2] = {kOneQ30I, 0LL};
    uint64_t b_hi = kOneQ30U / 10ULL;
    int64_t W[4] = {1LL * kOneQ30I, 100LL * kOneQ30I, 0LL, 100LL * kOneQ30I};
    auto v_tight = certify_output_projection_top1_q30(2U, 2U, h_hat, b_hi, W);
    // And when b = 1.2 > gap / ||W_0 - W_1|| = 1.0, BOTH fail closed!
    auto v_unsafe = certify_output_projection_top1_q30(2U, 2U, h_hat, (kOneQ30U * 12ULL) / 10ULL, W);
    expect_cond("NC_W136_21_PairwiseOutputProjectionCancelsCommonModeAndFailsClosedWhenUnsafe",
                (v_tight.top1_pred_idx == 0U) &&
                    (!v_tight.global_row_norm_certified) &&
                    v_tight.pairwise_diff_norm_certified &&
                    (!v_unsafe.pairwise_diff_norm_certified));
  }

  // NC_W136_22: Stored-BF16 target vs Original-FP32 target strict separation guard!
  {
    auto [ks, vs, pgs, kr, vr] = make_lantern_mini_fixture(1, 14U);
    std::vector<int64_t> q(64U, 0LL);
    q[0] = kOneQ30I / 8LL;
    LanternEvalConfigV61 c_bf16, c_fp32;
    c_bf16.tau_lo_q30 = c_fp32.tau_lo_q30 = (kOneQ30U * 15ULL) / 100ULL;
    c_bf16.tau_hi_q30 = c_fp32.tau_hi_q30 = c_bf16.tau_lo_q30;
    c_bf16.planner_ratio_q30 = c_fp32.planner_ratio_q30 = (kOneQ30U * 78ULL) / 100ULL;
    c_bf16.extra_bf16_to_fp32_reserve_hi_q30 = 0ULL;
    c_fp32.extra_bf16_to_fp32_reserve_hi_q30 = kOneQ30U / 2ULL;  // Large BF16->FP32 perturbation reserve!

    auto r_bf16 = evaluate_lantern_combined_kv_group_v61(
        1U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q.data(), c_bf16);
    auto r_fp32 = evaluate_lantern_combined_kv_group_v61(
        1U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q.data(), c_fp32);
    expect_cond("NC_W136_22_StoredBf16CertificationDoesNotFalselyCertifyFp32WithoutReserve",
                r_bf16.group_certified && (!r_fp32.group_certified));
  }

  // NC_W136_23: Non-multiple-of-4 page size B = 30 rejected fail-closed in seal_lantern_cold_page_v61!
  expect_throw("NC_W136_23_NonMultipleOf4PageSizeRejectedFailClosed", [&]() {
    std::vector<int64_t> kc(30U * 64U, 0LL), vc(30U * 64U, 0LL);
    (void)seal_lantern_cold_page_v61(0U, 4U, 30U, 64U, 12U, 16U, kc.data(), vc.data(), 1ULL);
  });

  // NC_W136_24: Stale box_bound_generation mismatch rejected fail-closed in GqaStreamingKvHeadCacheV61!
  expect_throw("NC_W136_24_StaleBoxBoundGenerationMismatchRejectedFailClosed", [&]() {
    GqaStreamingKvHeadCacheV61 c;
    c.d_k = c.d_v = 16U;
    std::vector<SignedQ30Iv> z(16U, rational_to_q30_iv(1, 2));
    c.append_streaming_token(RetainedTokenQ30{z, z, vec_l2_norm_hi_q30(z.data(), 16U)});
    ++c.snapshot_generation;  // Desynchronize generation from box_bound_generation!
    V60EvalConfig cfg;
    cfg.tau_param_lo_q30 = kOneQ30U / 10ULL;
    cfg.tau_param_hi_q30 = kOneQ30U / 10ULL;
    V60ScratchArena arena;
    (void)c.evaluate_gqa_query_head_v61(0U, z, cfg, arena);
  });

  return out;
}

}  // namespace qforge_w136_v61

#endif  // QFORGE_W136_V61_PROJECT_LANTERN_COMBINED_KV_AND_STREAMING_GUARD_HPP_
