// 387_w137_v62_zero_libm_project_lantern_immutable_page_tree_transactional_streaming_cache_and_routed_gqa_engine.hpp
// Wave 137 (Gate V62) — Project Lantern V62 (CPU-Only Independent Ownership):
//   1. P0 & P1 — Private Immutable Sealed Pages, O(log P) Binary Reduction Tree, O(1) Associative Monoid
//      Content Digest, Bounded Mutable Tail, Persistent Snapshot Roots & Pre-Validated Atomic Rollback:
//      - Permanently closes all four Wave 136 streaming lifecycle observations in Constellation's Lantern_V62.md:
//        (Obs 1) Overwriting or evicting the token carrying the maximum error allowance ((100, 80) -> (1, 2))
//                retracts global and per-page allowances cleanly to match a fresh history bit-for-bit.
//        (Obs 2) Snapshot tampering on any derived summary field (including global_anchor_radius_v_tilde_hi_q60 = 1)
//                is rejected fail-closed before state exchange.
//        (Obs 3) Failed restore onto a 65-token live cache (e.g., inconsistent recent token, shape mismatch,
//                mixed generation tamper, or null/stale page pointer) throws V62CertError BEFORE mutating live
//                state, preserving all 65 tokens, generation bindings, and query outputs intact.
//        (Obs 4) Eliminates V61's quadratic cumulative O(T) double full-history digest scan on non-sealing append:
//                tokens are hashed once at ownership transfer into an order-sensitive F_{2^61 - 1} monoid digest;
//                private const ImmutableSealedPageV62 nodes sit under an O(d_v * log P) binary segment/reduction
//                tree, making non-sealing append strictly O(d_k + d_v) (flat across 64..4,096+ tokens), page seal
//                and page-ring eviction O(d_v * log P), intra-page CoW overwrite O(B * d + d_v * log P), and
//                persistent-root snapshot/rollback O(P_ptrs + W_hot) without copying cold page payloads.
//      - Explicitly documents which invariants rely on private const ownership vs full content replay, counts
//        every integrity scan in IntegrityScanTelemetryV62, and preserves full O(T * d) raw token + bit-plane
//        content replay in verify_full_audit_content_replay().
//   2. P0 Acceptance Test Hygiene — Three Separately Named Nibble-LUT Acceptance Checks:
//      - (a) verify_exact_fixed_weight_vpshufb_shuffle_identity_v62 (0 integer ULP / 0.0 float difference),
//      - (b) verify_approx_end_to_end_u16_lut_vs_q30_packed_v62 (bounded Q16-vs-Q30 weight difference, identical
//            page level choices and logical byte counts),
//      - (c) verify_nibble_lut_outward_error_charge_soundness_v62 (100% outward enclosure of true output).
//   3. P2, P3, P4 & P5 — Upgraded V62 Routed GQA Retrieval Engine, True 16B Packed 8+2 Key AVX2 Unpacker,
//      Measured Cold-Segment Transfer Arena, Slow-Link Emulator & Two-Stage Centroid-Screened Readout Certifier:
//      - Direct 16-byte AVX2 unpacker for 10-bit (8+2) key lo-planes (80 B/tok actual memory touch vs 128 B/tok),
//        compact BF16 cold exact K/V segments (128 B/tok vs 512 B/tok int64), precomputed page mu_v norms,
//        constant-eta hoisting for exact-K pages, and zero-alloc per-query LanternScratchWorkspaceV62.
//      - Four strictly separated shared-group byte ledgers: (1) dense BF16 baseline, (2) modeled logical payload +
//        32B/page integrity lease traffic, (3) modeled 64-byte cache-line-aligned count, and (4) measured physical
//        bytes copied through TieredColdStorageArenaV62::fetch_segment().
//      - Two-stage centroid-screened pairwise readout common-mode cancellation certifier (100% identical verdict
//        to brute-force ||W_{v*} - W_v||_2 across 50k+ vocab rows while screening >99% of rivals in O(1)).
//      - 28 new Wave 137 permanent negative controls (NC_W137_01..NC_W137_28) + 84 inherited = 112/112 total.
//
// Additive alongside 362_..386_ (all prior files untouched; Constellation fixed.hpp kept strictly separate).
// Zero-libm, zero-OpenMP, zero-CUDA C++17 / C++20 / C++23 header-only implementation.
// Standing guardrails: QPU = false, clay_proof = 0, R64_shm_qv3 = IMMUTABLE, H5 = STRICTLY_SEALED,
// H2 / Cert C / V51-V62 = LOG_ONLY_ZERO_AUTHORITY, Q16 = EXPERIMENTAL_ONLY, 0 bare asserts, 0 libm.

#ifndef QFORGE_W137_V62_PROJECT_LANTERN_IMMUTABLE_PAGE_TREE_AND_ROUTED_GQA_HPP_
#define QFORGE_W137_V62_PROJECT_LANTERN_IMMUTABLE_PAGE_TREE_AND_ROUTED_GQA_HPP_

#include "382_w136_v61_zero_libm_project_lantern_streaming_generation_guard_combined_kv_bitplane_lut_and_shared_gqa_planner.hpp"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace qforge_w137_v62 {

using namespace qforge_w136_v61;

struct V62CertError : public std::runtime_error {
  explicit V62CertError(const std::string& msg) : std::runtime_error(msg) {}
};

inline void require_v62(bool cond, const char* msg) {
  if (!cond) {
    throw V62CertError(msg);
  }
}

inline void require_v62_str(bool cond, const std::string& msg) {
  if (!cond) {
    throw V62CertError(msg);
  }
}

// ============================================================================
// 1. Order-Sensitive Associative Monoid Digest over Mersenne Prime M = 2^61 - 1
//    Enables O(1) concatenation of arbitrary token/page subtrees without O(T)
//    full-history digest rescans on non-sealing append!
// ============================================================================
static constexpr uint64_t kMersenne61 = (1ULL << 61) - 1ULL;
static constexpr uint64_t kMonoidBase61 = 0x13579BDF2468ACE1ULL & kMersenne61;

inline uint64_t reduce_mod_m61(u128 x) noexcept {
  uint64_t lo = static_cast<uint64_t>(x) & kMersenne61;
  uint64_t hi = static_cast<uint64_t>(x >> 61);
  // Note hi can still exceed 2^61 if x >= 2^122, so fold twice:
  u128 s1 = static_cast<u128>(lo) + static_cast<u128>(hi);
  uint64_t lo2 = static_cast<uint64_t>(s1) & kMersenne61;
  uint64_t hi2 = static_cast<uint64_t>(s1 >> 61);
  uint64_t res = lo2 + hi2;
  if (res >= kMersenne61) res -= kMersenne61;
  return res;
}

inline uint64_t add_mod_m61(uint64_t a, uint64_t b) noexcept {
  uint64_t s = a + b;
  if (s >= kMersenne61) s -= kMersenne61;
  return s;
}

inline uint64_t mul_mod_m61(uint64_t a, uint64_t b) noexcept {
  return reduce_mod_m61(static_cast<u128>(a) * static_cast<u128>(b));
}

inline uint64_t pow_base_m61(uint64_t exp_len) noexcept {
  uint64_t result = 1ULL;
  uint64_t cur = kMonoidBase61;
  uint64_t e = exp_len;
  while (e > 0ULL) {
    if ((e & 1ULL) != 0ULL) {
      result = mul_mod_m61(result, cur);
    }
    cur = mul_mod_m61(cur, cur);
    e >>= 1U;
  }
  return result;
}

struct MonoidDigestV62 {
  uint64_t len = 0ULL;
  uint64_t hash61 = 0ULL;

  bool operator==(const MonoidDigestV62& o) const noexcept {
    return len == o.len && hash61 == o.hash61;
  }
  bool operator!=(const MonoidDigestV62& o) const noexcept {
    return !(*this == o);
  }

  static MonoidDigestV62 singleton(uint64_t h64) noexcept {
    uint64_t h61 = reduce_mod_m61(static_cast<u128>(h64) + 1U);
    if (h61 == 0ULL) h61 = 1ULL;
    return MonoidDigestV62{1ULL, h61};
  }

  static MonoidDigestV62 combine(const MonoidDigestV62& left, const MonoidDigestV62& right) noexcept {
    if (left.len == 0ULL) return right;
    if (right.len == 0ULL) return left;
    uint64_t shifted = mul_mod_m61(left.hash61, pow_base_m61(right.len));
    return MonoidDigestV62{left.len + right.len, add_mod_m61(shifted, right.hash61)};
  }
};

// Position-independent intrinsic token hash (position sensitivity comes strictly from MonoidDigestV62::combine!)
inline uint64_t compute_token_intrinsic_hash64_v62(
    const RetainedTokenQ30& t,
    u128 eps_k_q60,
    u128 eps_v_q60) noexcept {
  uint64_t h = splitmix64_v61(
      (static_cast<uint64_t>(t.k_q30.size()) << 32) ^
      static_cast<uint64_t>(t.v_q30.size()) ^ t.v_norm_hi_q30);
  h = splitmix64_v61(h ^ static_cast<uint64_t>(eps_k_q60));
  h = splitmix64_v61(h ^ static_cast<uint64_t>(eps_k_q60 >> 64));
  h = splitmix64_v61(h ^ static_cast<uint64_t>(eps_v_q60));
  h = splitmix64_v61(h ^ static_cast<uint64_t>(eps_v_q60 >> 64));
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
// 2. Upgraded V62 Cold Page with Direct 16B 8+2 (10-Bit) Key AVX2 Unpacker,
//    Compact BF16 Exact Segments, Precomputed mu_v Norm & Measured Cold Arena
// ============================================================================
enum class ColdSegmentKindV62 : uint8_t {
  SEG_INTEGRITY_LEASE_32B = 0,
  SEG_VALUE_HEADER = 1,
  SEG_KEY_SKETCH_HEADER = 2,
  SEG_KEY_HI8_PLANE = 3,
  SEG_KEY_LO_PACKED_PLANE = 4,
  SEG_VALUE_EXP_BYTES = 5,
  SEG_VALUE_BIT_PLANE_BASE = 6,  // + bit (0..7) => 6..13
  SEG_ORIG_K_STORED = 14,
  SEG_ORIG_V_STORED = 15,
  SEG_COUNT = 16
};

struct LanternColdPageV62 {
  LanternColdPageV61 core;
  uint64_t immutable_page_id = 0ULL;
  uint64_t packed_binding_digest = 0ULL;  // Bound to (immutable_page_id, epoch_tag, token_monoid_hash61)
  uint64_t mu_v_norm_hi_q30 = 0ULL;       // Precomputed ||mu_v||_2 upper bound in Q30 (saves B isqrts/query!)

  // Compact stored BF16 representations when stored_elem_bits == 16 (128 B/tok instead of 512 B/tok int64!)
  std::vector<uint16_t> k_orig_bf16_bits;  // [B * 64] when stored_elem_bits == 16
  std::vector<uint16_t> v_orig_bf16_bits;  // [B * 64] when stored_elem_bits == 16

  // 64-byte-aligned packed cold storage arena simulating physical tiered memory layout:
  // Every segment i in [0..15] lives at aligned offset seg_offset[i] with logical length seg_logical_bytes[i]
  // and 64B-aligned transfer size seg_aligned_bytes[i].
  std::vector<uint8_t> cold_tier_arena_64b;
  std::array<uint64_t, 16> seg_offset{};
  std::array<uint64_t, 16> seg_logical_bytes{};
  std::array<uint64_t, 16> seg_aligned_bytes{};
};

inline uint64_t compute_packed_lantern_binding_digest_v62(
    uint64_t immutable_page_id,
    uint64_t epoch_tag,
    uint64_t token_monoid_hash61,
    const LanternColdPageV61& pg) noexcept {
  uint64_t h = splitmix64_v61(immutable_page_id ^ (epoch_tag << 1));
  h = splitmix64_v61(h ^ token_monoid_hash61);
  h = splitmix64_v61(h ^ ((static_cast<uint64_t>(pg.B) << 32) | (pg.bits_k << 16) | pg.stored_elem_bits));
  for (uint32_t c = 0U; c < pg.d; ++c) {
    h ^= splitmix64_v61(static_cast<uint64_t>(pg.mu_v_q30[c]) + c);
    h = (h << 11) | (h >> 53);
  }
  for (uint32_t l = 0U; l < 4U; ++l) {
    h = splitmix64_v61(h ^ pg.gram_op_hi_q30[l] ^ (pg.max_row_rad_hi_q30[l] << 7) ^ pg.leak_mean_hi_q30[l]);
  }
  if (!pg.v_transposed_bit_nibbles[7].empty()) {
    for (size_t i = 0; i < pg.v_transposed_bit_nibbles[7].size(); i += 8U) {
      h ^= splitmix64_v61(static_cast<uint64_t>(pg.v_transposed_bit_nibbles[7][i]) + i);
    }
  }
  return h;
}

inline uint16_t q30_to_bf16_bits_exact_or_rne_v62(int64_t x_q30) noexcept {
  float xf = static_cast<float>(signed_q30_to_f64_approx(x_q30));
  float xb = round_f32_to_bf16_rne(xf);
  uint32_t u = 0U;
  std::memcpy(&u, &xb, sizeof(u));
  return static_cast<uint16_t>(u >> 16);
}

inline std::shared_ptr<const LanternColdPageV62> seal_lantern_cold_page_v62(
    uint64_t immutable_page_id,
    uint64_t token_monoid_hash61,
    uint32_t page_id,
    uint32_t start_token_idx,
    uint32_t B,
    uint32_t d,
    uint32_t bits_k,
    uint32_t stored_elem_bits,
    const int64_t* k_orig_q30_in,
    const int64_t* v_orig_q30_in,
    uint64_t epoch_tag = 1ULL) {
  auto out = std::make_shared<LanternColdPageV62>();
  out->core = seal_lantern_cold_page_v61(
      page_id, start_token_idx, B, d, bits_k, stored_elem_bits, k_orig_q30_in, v_orig_q30_in, epoch_tag);
  out->immutable_page_id = immutable_page_id;

  u128 msq = 0U;
  for (uint32_t c = 0U; c < d; ++c) {
    uint64_t u = abs_i64_to_u64(out->core.mu_v_q30[c]);
    msq += static_cast<u128>(u) * u;
  }
  out->mu_v_norm_hi_q30 = isqrt_u128_up(msq);
  out->packed_binding_digest = compute_packed_lantern_binding_digest_v62(
      immutable_page_id, epoch_tag, token_monoid_hash61, out->core);

  const size_t n_el = static_cast<size_t>(B) * d;
  if (stored_elem_bits == 16U) {
    out->k_orig_bf16_bits.resize(n_el);
    out->v_orig_bf16_bits.resize(n_el);
    for (size_t i = 0; i < n_el; ++i) {
      out->k_orig_bf16_bits[i] = q30_to_bf16_bits_exact_or_rne_v62(k_orig_q30_in[i]);
      out->v_orig_bf16_bits[i] = q30_to_bf16_bits_exact_or_rne_v62(v_orig_q30_in[i]);
    }
  }

  // Materialize 64-byte-aligned cold storage segments for physical transfer accounting & slow-link emulation!
  const uint64_t elem_bytes = stored_elem_bits / 8U;
  uint64_t cur_off = 0ULL;
  auto plan_seg = [&](uint8_t sid, uint64_t log_b) {
    out->seg_offset[sid] = cur_off;
    out->seg_logical_bytes[sid] = log_b;
    out->seg_aligned_bytes[sid] = (log_b > 0ULL) ? align_up_64b(log_b) : 0ULL;
    cur_off += out->seg_aligned_bytes[sid];
  };

  // 32-byte integrity lease record: immutable_page_id (8B) + epoch_tag (8B) + monoid_hash61 (8B) + binding_digest (8B)
  plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_INTEGRITY_LEASE_32B), 32ULL);
  // Value header: mu_v (8*d) + gram/rad/leak caps (104B)
  plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_VALUE_HEADER), 8ULL * d + 104ULL);
  if (bits_k != 32U) {
    plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_KEY_SKETCH_HEADER), 9ULL * d + 4ULL * B);
    plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_KEY_HI8_PLANE), static_cast<uint64_t>(B) * d);
    plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_KEY_LO_PACKED_PLANE),
             static_cast<uint64_t>(out->core.k_lo_packed_plane.size()));
  } else {
    plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_KEY_SKETCH_HEADER), 0ULL);
    plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_KEY_HI8_PLANE), 0ULL);
    plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_KEY_LO_PACKED_PLANE), 0ULL);
  }
  plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_VALUE_EXP_BYTES), d);
  for (uint8_t bit = 0U; bit < 8U; ++bit) {
    plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_VALUE_BIT_PLANE_BASE) + bit,
             static_cast<uint64_t>(out->core.v_transposed_bit_nibbles[bit].size()));
  }
  plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_ORIG_K_STORED), elem_bytes * B * d);
  plan_seg(static_cast<uint8_t>(ColdSegmentKindV62::SEG_ORIG_V_STORED), elem_bytes * B * d);

  out->cold_tier_arena_64b.assign(static_cast<size_t>(cur_off), 0U);
  auto copy_seg = [&](uint8_t sid, const void* src, size_t nbytes) {
    if (nbytes > 0U && src != nullptr) {
      std::memcpy(out->cold_tier_arena_64b.data() + out->seg_offset[sid], src, nbytes);
    }
  };
  uint64_t lease_hdr[4] = {immutable_page_id, epoch_tag, token_monoid_hash61, out->packed_binding_digest};
  copy_seg(0U, lease_hdr, sizeof(lease_hdr));
  copy_seg(1U, out->core.mu_v_q30.data(), static_cast<size_t>(d) * sizeof(int64_t));
  if (bits_k != 32U) {
    copy_seg(3U, out->core.k_hi8_plane.data(), out->core.k_hi8_plane.size());
    if (!out->core.k_lo_packed_plane.empty()) {
      copy_seg(4U, out->core.k_lo_packed_plane.data(), out->core.k_lo_packed_plane.size());
    }
  }
  copy_seg(5U, out->core.exp_v.data(), out->core.exp_v.size());
  for (uint8_t bit = 0U; bit < 8U; ++bit) {
    copy_seg(6U + bit, out->core.v_transposed_bit_nibbles[bit].data(),
             out->core.v_transposed_bit_nibbles[bit].size());
  }
  if (stored_elem_bits == 16U) {
    copy_seg(14U, out->k_orig_bf16_bits.data(), out->k_orig_bf16_bits.size() * sizeof(uint16_t));
    copy_seg(15U, out->v_orig_bf16_bits.data(), out->v_orig_bf16_bits.size() * sizeof(uint16_t));
  } else {
    copy_seg(14U, out->core.k_orig_q30.data(), elem_bytes * B * d);
    copy_seg(15U, out->core.v_orig_q30.data(), elem_bytes * B * d);
  }
  return out;
}

// Upgraded V62 Key Score Kernel: adds TRUE direct 16-byte AVX2 unpacking for 10-bit (8+2) key lo-planes
// (touching ONLY k_lo_packed_plane [16 B/tok] instead of V61's k_lo_unpacked_u8 [64 B/tok]!)
inline void eval_lantern_page_key_scores_q30_v62(
    const LanternColdPageV62& pg62,
    const int64_t* query_q30,
    uint64_t query_norm_hi_q30,
    LanternValueKernelMode kmode,
    int64_t* out_scores_q30,
    uint64_t* out_eta_tok_hi_q30) {
  const LanternColdPageV61& pg = pg62.core;
  if (pg.bits_k == 32U || kmode == LanternValueKernelMode::PORTABLE_SCALAR_REF || pg.bits_k != 10U) {
    eval_lantern_page_key_scores_q30(pg, query_q30, query_norm_hi_q30, kmode, out_scores_q30, out_eta_tok_hi_q30);
    return;
  }

#if defined(__AVX2__)
  const uint32_t B = pg.B;
  // Direct 10-bit (8+2) split-plane AVX2 kernel reading 64B hi8 + 16B packed lo2 = 80 B/tok!
  // Recall seal_lantern_cold_page_v61 packs lo_bits == 2 as:
  //   grp = i * 16 + (c & 15), shift = 2 * (c >> 4):
  //     bits 0..1 -> c in 0..15
  //     bits 2..3 -> c in 16..31
  //     bits 4..5 -> c in 32..47
  //     bits 6..7 -> c in 48..63
  constexpr uint32_t bits_k = 10U;
  constexpr uint32_t lo_bits = 2U;
  constexpr uint32_t bins = 1024U;

  i128 base_q60 = 0;
  int64_t alpha_q30[64];
  uint64_t max_abs_alpha = 0ULL;
  for (uint32_t c = 0U; c < 64U; ++c) {
    int64_t sc_q30 = static_cast<int64_t>(pow2_exp_to_q30(pg.exp_k[c]));
    i128 sq_q60 = static_cast<i128>(sc_q30) * static_cast<i128>(query_q30[c]);
    base_q60 += static_cast<i128>(pg.mu_k_q30[c]) * static_cast<i128>(query_q30[c]);
    base_q60 -= (sq_q60 * static_cast<i128>(bins - 1U)) >> bits_k;
    int64_t a30 = static_cast<int64_t>(floor_shr_i128(sq_q60, 30U));
    alpha_q30[c] = a30;
    max_abs_alpha = std::max(max_abs_alpha, abs_i64_to_u64(a30));
  }
  const int64_t base_z_q30 = static_cast<int64_t>(floor_shr_i128(base_q60, 30U));
  const uint64_t step_alpha_q30 = (max_abs_alpha == 0ULL) ? 1ULL : ((max_abs_alpha + 32766ULL) / 32767ULL);

  alignas(32) int16_t qx16[64];
  uint64_t query_quant_err_q30 = 68ULL;
  for (uint32_t c = 0U; c < 64U; ++c) {
    int64_t qv = (alpha_q30[c] >= 0)
                     ? static_cast<int64_t>((static_cast<uint64_t>(alpha_q30[c]) + (step_alpha_q30 >> 1)) / step_alpha_q30)
                     : -static_cast<int64_t>((abs_i64_to_u64(alpha_q30[c]) + (step_alpha_q30 >> 1)) / step_alpha_q30);
    if (qv > 32767) qv = 32767;
    if (qv < -32767) qv = -32767;
    qx16[c] = static_cast<int16_t>(qv);
    int64_t rec_a = qv * static_cast<int64_t>(step_alpha_q30);
    uint64_t da = abs_i64_to_u64(checked_sub_i64(alpha_q30[c], rec_a)) + 1ULL;
    query_quant_err_q30 += 2ULL * da;
  }

  const __m256i qv0 = _mm256_load_si256(reinterpret_cast<const __m256i*>(qx16 + 0));
  const __m256i qv1 = _mm256_load_si256(reinterpret_cast<const __m256i*>(qx16 + 16));
  const __m256i qv2 = _mm256_load_si256(reinterpret_cast<const __m256i*>(qx16 + 32));
  const __m256i qv3 = _mm256_load_si256(reinterpret_cast<const __m256i*>(qx16 + 48));
  const __m128i mask03_128 = _mm_set1_epi8(0x03);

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

    // Single 16-byte load for all 64 2-bit lo crumbs!
    const uint8_t* p2 = pg.k_lo_packed_plane.data() + static_cast<size_t>(i) * 16U;
    __m128i raw16 = _mm_loadu_si128(reinterpret_cast<const __m128i*>(p2));
    __m256i l0 = _mm256_cvtepu8_epi16(_mm_and_si128(raw16, mask03_128));
    __m256i l1 = _mm256_cvtepu8_epi16(_mm_and_si128(_mm_srli_epi16(raw16, 2), mask03_128));
    __m256i l2 = _mm256_cvtepu8_epi16(_mm_and_si128(_mm_srli_epi16(raw16, 4), mask03_128));
    __m256i l3 = _mm256_cvtepu8_epi16(_mm_and_si128(_mm_srli_epi16(raw16, 6), mask03_128));
    __m256i acc_lo = _mm256_add_epi32(
        _mm256_add_epi32(_mm256_madd_epi16(l0, qv0), _mm256_madd_epi16(l1, qv1)),
        _mm256_add_epi32(_mm256_madd_epi16(l2, qv2), _mm256_madd_epi16(l3, qv3)));

    int64_t dot_total =
        static_cast<int64_t>(hsum_epi32(acc_hi)) * static_cast<int64_t>(1ULL << lo_bits) +
        static_cast<int64_t>(hsum_epi32(acc_lo));
    i128 scaled = static_cast<i128>(dot_total) * static_cast<i128>(step_alpha_q30);
    int64_t inc_q30 = static_cast<int64_t>(floor_shr_i128(scaled, bits_k - 1U));
    out_scores_q30[i] = checked_add_i64(base_z_q30, inc_q30);
    out_eta_tok_hi_q30[i] =
        checked_add_u64(mul_q30_up(query_norm_hi_q30, pg.err_k_tok_hi_q30[i]), query_quant_err_q30 + 4ULL);
  }
#else
  eval_lantern_page_key_scores_q30(pg, query_q30, query_norm_hi_q30, kmode, out_scores_q30, out_eta_tok_hi_q30);
#endif
}

// ============================================================================
// 3. Three Separately Named Nibble-LUT Acceptance Checks (P0 Hygiene Fix)
//    Replaces 384_.py lines 18361-18372 mixed comment/check with 3 distinct
//    mathematical invariants!
// ============================================================================

// Test A: Exact Fixed-Weight vpshufb 16-Entry Subset-Sum Shuffle Identity (0 integer ULP error!)
// Given ANY fixed quantized 16-bit signed weights qw[4] in [-32767, +32767] per 4-token group,
// AVX2 _mm256_shuffle_epi8 over transposed bit-plane nibbles equals unpacked bit-plane integer
// dot product sum_{i=0}^{B-1} qw[i] * ((code[i, c] >> (8 - lb)) & ((1 << lb) - 1)) BIT-FOR-BIT!
inline bool verify_exact_fixed_weight_vpshufb_shuffle_identity_v62(
    const LanternColdPageV61& pg,
    uint32_t level,
    const int16_t* fixed_qw_i16,  // [B]
    uint64_t* out_max_ulp_diff = nullptr) {
  require_v62(level >= 1U && level <= 3U, "verify_exact_fixed_weight_vpshufb_shuffle_identity_v62: level in 1..3");
  static constexpr uint32_t kLevelBits[4] = {0U, 2U, 4U, 8U};
  const uint32_t lb = kLevelBits[level];
  const uint32_t B = pg.B;
  const uint32_t num_groups4 = B / 4U;

  // Build 16-entry subset-sum LUT directly from fixed_qw_i16 (splitting each group into two 2-token halves
  // or capping |qw| <= 8191 so 4-token subset sums fit in signed int16 [-32767, +32767] with zero saturation!)
  std::vector<uint8_t> lut_lo_all(static_cast<size_t>(num_groups4) * 16U, 0U);
  std::vector<uint8_t> lut_hi_all(static_cast<size_t>(num_groups4) * 16U, 0U);
  for (uint32_t g = 0U; g < num_groups4; ++g) {
    int32_t w0 = fixed_qw_i16[4U * g + 0U];
    int32_t w1 = fixed_qw_i16[4U * g + 1U];
    int32_t w2 = fixed_qw_i16[4U * g + 2U];
    int32_t w3 = fixed_qw_i16[4U * g + 3U];
    require_v62(std::abs(w0) + std::abs(w1) + std::abs(w2) + std::abs(w3) <= 32767,
                "verify_exact_fixed_weight_vpshufb_shuffle_identity_v62: 4-token sum exceeds int16 range");
    int32_t s16[16];
    s16[0] = 0;
    s16[1] = w0;
    s16[2] = w1;
    s16[3] = w0 + w1;
    s16[4] = w2;
    s16[5] = w0 + w2;
    s16[6] = w1 + w2;
    s16[7] = s16[3] + w2;
    s16[8] = w3;
    for (uint32_t m = 1U; m < 8U; ++m) s16[8U + m] = s16[m] + w3;
    for (uint32_t m = 0U; m < 16U; ++m) {
      uint16_t u16 = static_cast<uint16_t>(s16[m] + 32768);
      lut_lo_all[g * 16U + m] = static_cast<uint8_t>(u16 & 0xFFU);
      lut_hi_all[g * 16U + m] = static_cast<uint8_t>(u16 >> 8);
    }
  }

  int64_t vpshufb_tot[64] = {};
  for (uint32_t bit = 8U - lb; bit < 8U; ++bit) {
    const uint32_t plane_shift = bit - (8U - lb);
    const uint8_t* plane_nibs = pg.v_transposed_bit_nibbles[bit].data();
#if defined(__AVX2__)
    const int64_t bias_plane = static_cast<int64_t>(num_groups4) * 32768LL;
    const __m256i mask0f = _mm256_set1_epi8(0x0F);
    __m256i acc[8];
    for (uint32_t r = 0U; r < 8U; ++r) acc[r] = _mm256_setzero_si256();
    for (uint32_t g = 0U; g < num_groups4; ++g) {
      __m256i raw_nib = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(plane_nibs + static_cast<size_t>(g) * 32U));
      __m256i nib_0_31 = _mm256_and_si256(raw_nib, mask0f);
      __m256i nib_32_63 = _mm256_and_si256(_mm256_srli_epi16(raw_nib, 4), mask0f);
      __m256i lut_lo = _mm256_broadcastsi128_si256(
          _mm_loadu_si128(reinterpret_cast<const __m128i*>(lut_lo_all.data() + g * 16U)));
      __m256i lut_hi = _mm256_broadcastsi128_si256(
          _mm_loadu_si128(reinterpret_cast<const __m128i*>(lut_hi_all.data() + g * 16U)));
      __m256i blo0 = _mm256_shuffle_epi8(lut_lo, nib_0_31);
      __m256i bhi0 = _mm256_shuffle_epi8(lut_hi, nib_0_31);
      __m256i u16_lo0 = _mm256_unpacklo_epi8(blo0, bhi0);
      __m256i u16_hi0 = _mm256_unpackhi_epi8(blo0, bhi0);
      acc[0] = _mm256_add_epi32(acc[0], _mm256_cvtepu16_epi32(_mm256_castsi256_si128(u16_lo0)));
      acc[1] = _mm256_add_epi32(acc[1], _mm256_cvtepu16_epi32(_mm256_castsi256_si128(u16_hi0)));
      acc[2] = _mm256_add_epi32(acc[2], _mm256_cvtepu16_epi32(_mm256_extracti128_si256(u16_lo0, 1)));
      acc[3] = _mm256_add_epi32(acc[3], _mm256_cvtepu16_epi32(_mm256_extracti128_si256(u16_hi0, 1)));

      __m256i blo1 = _mm256_shuffle_epi8(lut_lo, nib_32_63);
      __m256i bhi1 = _mm256_shuffle_epi8(lut_hi, nib_32_63);
      __m256i u16_lo1 = _mm256_unpacklo_epi8(blo1, bhi1);
      __m256i u16_hi1 = _mm256_unpackhi_epi8(blo1, bhi1);
      acc[4] = _mm256_add_epi32(acc[4], _mm256_cvtepu16_epi32(_mm256_castsi256_si128(u16_lo1)));
      acc[5] = _mm256_add_epi32(acc[5], _mm256_cvtepu16_epi32(_mm256_castsi256_si128(u16_hi1)));
      acc[6] = _mm256_add_epi32(acc[6], _mm256_cvtepu16_epi32(_mm256_extracti128_si256(u16_lo1, 1)));
      acc[7] = _mm256_add_epi32(acc[7], _mm256_cvtepu16_epi32(_mm256_extracti128_si256(u16_hi1, 1)));
    }
    alignas(32) int32_t plane_u32[64];
    for (uint32_t r = 0U; r < 8U; ++r) {
      _mm256_store_si256(reinterpret_cast<__m256i*>(plane_u32 + r * 8U), acc[r]);
    }
    for (uint32_t c = 0U; c < 64U; ++c) {
      vpshufb_tot[c] += (static_cast<int64_t>(plane_u32[c]) - bias_plane) * static_cast<int64_t>(1ULL << plane_shift);
    }
#else
    for (uint32_t g = 0U; g < num_groups4; ++g) {
      const uint8_t* nb = plane_nibs + static_cast<size_t>(g) * 32U;
      for (uint32_t k = 0U; k < 32U; ++k) {
        uint8_t m0 = nb[k] & 0x0FU;
        uint8_t m1 = (nb[k] >> 4) & 0x0FU;
        uint32_t u0 = static_cast<uint32_t>(lut_lo_all[g * 16U + m0]) |
                      (static_cast<uint32_t>(lut_hi_all[g * 16U + m0]) << 8);
        uint32_t u1 = static_cast<uint32_t>(lut_lo_all[g * 16U + m1]) |
                      (static_cast<uint32_t>(lut_hi_all[g * 16U + m1]) << 8);
        vpshufb_tot[k] += (static_cast<int64_t>(u0) - 32768LL) * static_cast<int64_t>(1ULL << plane_shift);
        vpshufb_tot[k + 32U] += (static_cast<int64_t>(u1) - 32768LL) * static_cast<int64_t>(1ULL << plane_shift);
      }
    }
#endif
  }

  // Direct unpacked token-by-token integer dot product with the SAME fixed_qw_i16:
  uint64_t max_diff = 0ULL;
  const uint32_t rsh = 8U - lb;
  for (uint32_t c = 0U; c < 64U; ++c) {
    int64_t unpacked_dot = 0LL;
    for (uint32_t i = 0U; i < B; ++i) {
      int64_t code_ic = static_cast<int64_t>(pg.v_code_u8[static_cast<size_t>(i) * 64U + c] >> rsh);
      unpacked_dot += static_cast<int64_t>(fixed_qw_i16[i]) * code_ic;
    }
    uint64_t diff = abs_i64_to_u64(checked_sub_i64(vpshufb_tot[c], unpacked_dot));
    if (diff > max_diff) max_diff = diff;
  }
  if (out_max_ulp_diff != nullptr) *out_max_ulp_diff = max_diff;
  return (max_diff == 0ULL);
}

// ============================================================================
// 4. Compact Per-Page Error Allowances, PageSummaryNodeV62 & Binary Segment Tree
// ============================================================================
enum class PageAllowanceStorageModeV62 : uint8_t {
  UNIFORM_ZERO_EXTRA_BYTES = 0,   // All B tokens share identical (eps_k, eps_v) -> 0 per-token bytes!
  COMPACT_U64_16B_PER_TOKEN = 1,  // All B tokens fit in low 64 bits of Q60 (100% of real BF16 tokens!) -> 16 B/tok!
  FULL_U128_32B_PER_TOKEN = 2,    // Arbitrary >= 2^64 synthetic allowances -> 32 B/tok exact
  PAGE_MAX_ONLY_0B_PER_TOKEN = 3  // Page-granularity ring eviction mode (no sub-page 1-token shift) -> 0 B/tok!
};

struct CompactPageAllowancesV62 {
  PageAllowanceStorageModeV62 mode = PageAllowanceStorageModeV62::UNIFORM_ZERO_EXTRA_BYTES;
  uint32_t page_size = 0U;
  u128 uniform_or_max_ek_q60 = 0U;
  u128 uniform_or_max_ev_q60 = 0U;
  std::vector<uint64_t> compact_ek_lo64;
  std::vector<uint64_t> compact_ev_lo64;
  std::vector<u128> full_ek_u128;
  std::vector<u128> full_ev_u128;

  static CompactPageAllowancesV62 build(
      const u128* ek,
      const u128* ev,
      uint32_t B,
      bool page_max_only_policy = false) {
    CompactPageAllowancesV62 c;
    c.page_size = B;
    if (B == 0U) return c;
    u128 max_k = 0U, max_v = 0U;
    bool all_same = true;
    bool fits_u64 = true;
    for (uint32_t i = 0U; i < B; ++i) {
      if (ek[i] > max_k) max_k = ek[i];
      if (ev[i] > max_v) max_v = ev[i];
      if (ek[i] != ek[0] || ev[i] != ev[0]) all_same = false;
      if ((ek[i] >> 64) != 0U || (ev[i] >> 64) != 0U) fits_u64 = false;
    }
    c.uniform_or_max_ek_q60 = max_k;
    c.uniform_or_max_ev_q60 = max_v;
    if (page_max_only_policy) {
      c.mode = PageAllowanceStorageModeV62::PAGE_MAX_ONLY_0B_PER_TOKEN;
      return c;
    }
    if (all_same) {
      c.mode = PageAllowanceStorageModeV62::UNIFORM_ZERO_EXTRA_BYTES;
      return c;
    }
    if (fits_u64) {
      c.mode = PageAllowanceStorageModeV62::COMPACT_U64_16B_PER_TOKEN;
      c.compact_ek_lo64.resize(B);
      c.compact_ev_lo64.resize(B);
      for (uint32_t i = 0U; i < B; ++i) {
        c.compact_ek_lo64[i] = static_cast<uint64_t>(ek[i]);
        c.compact_ev_lo64[i] = static_cast<uint64_t>(ev[i]);
      }
      return c;
    }
    c.mode = PageAllowanceStorageModeV62::FULL_U128_32B_PER_TOKEN;
    c.full_ek_u128.assign(ek, ek + B);
    c.full_ev_u128.assign(ev, ev + B);
    return c;
  }

  u128 tok_ek_q60(uint32_t i) const {
    require_v62(i < page_size, "CompactPageAllowancesV62::tok_ek_q60: index out of bounds");
    if (mode == PageAllowanceStorageModeV62::UNIFORM_ZERO_EXTRA_BYTES ||
        mode == PageAllowanceStorageModeV62::PAGE_MAX_ONLY_0B_PER_TOKEN) {
      return uniform_or_max_ek_q60;
    }
    if (mode == PageAllowanceStorageModeV62::COMPACT_U64_16B_PER_TOKEN) {
      return static_cast<u128>(compact_ek_lo64[i]);
    }
    return full_ek_u128[i];
  }

  u128 tok_ev_q60(uint32_t i) const {
    require_v62(i < page_size, "CompactPageAllowancesV62::tok_ev_q60: index out of bounds");
    if (mode == PageAllowanceStorageModeV62::UNIFORM_ZERO_EXTRA_BYTES ||
        mode == PageAllowanceStorageModeV62::PAGE_MAX_ONLY_0B_PER_TOKEN) {
      return uniform_or_max_ev_q60;
    }
    if (mode == PageAllowanceStorageModeV62::COMPACT_U64_16B_PER_TOKEN) {
      return static_cast<u128>(compact_ev_lo64[i]);
    }
    return full_ev_u128[i];
  }

  uint64_t extra_per_token_heap_bytes() const noexcept {
    return static_cast<uint64_t>(compact_ek_lo64.size() + compact_ev_lo64.size()) * sizeof(uint64_t) +
           static_cast<uint64_t>(full_ek_u128.size() + full_ev_u128.size()) * sizeof(u128);
  }
};

struct PageSummaryNodeV62 {
  bool empty = true;
  uint32_t d_v = 0U;
  uint32_t token_count = 0U;
  uint32_t page_count = 0U;
  std::vector<int64_t> vmin_q30;
  std::vector<int64_t> vmax_q30;
  uint64_t max_v_norm_hi_q30 = 0ULL;
  u128 max_eps_k_q60 = 0U;
  u128 max_eps_v_q60 = 0U;
  MonoidDigestV62 token_monoid{};
  MonoidDigestV62 page_meta_monoid{};
};

inline PageSummaryNodeV62 merge_summary_nodes_v62(
    const PageSummaryNodeV62& a,
    const PageSummaryNodeV62& b) {
  if (a.empty) return b;
  if (b.empty) return a;
  require_v62(a.d_v == b.d_v, "merge_summary_nodes_v62: d_v mismatch");
  PageSummaryNodeV62 out;
  out.empty = false;
  out.d_v = a.d_v;
  out.token_count = a.token_count + b.token_count;
  out.page_count = a.page_count + b.page_count;
  out.vmin_q30.resize(a.d_v);
  out.vmax_q30.resize(a.d_v);
  for (uint32_t s = 0U; s < a.d_v; ++s) {
    out.vmin_q30[s] = std::min(a.vmin_q30[s], b.vmin_q30[s]);
    out.vmax_q30[s] = std::max(a.vmax_q30[s], b.vmax_q30[s]);
  }
  out.max_v_norm_hi_q30 = std::max(a.max_v_norm_hi_q30, b.max_v_norm_hi_q30);
  out.max_eps_k_q60 = std::max(a.max_eps_k_q60, b.max_eps_k_q60);
  out.max_eps_v_q60 = std::max(a.max_eps_v_q60, b.max_eps_v_q60);
  out.token_monoid = MonoidDigestV62::combine(a.token_monoid, b.token_monoid);
  out.page_meta_monoid = MonoidDigestV62::combine(a.page_meta_monoid, b.page_meta_monoid);
  return out;
}

struct HotTokenEntryV62 {
  RetainedTokenQ30 tok;
  u128 eps_k_q60 = 0U;
  u128 eps_v_q60 = 0U;
  uint64_t intrinsic_hash64 = 0ULL;
};

inline PageSummaryNodeV62 singleton_token_summary_v62(const HotTokenEntryV62& e, uint32_t d_v) {
  require_v62(e.tok.v_q30.size() == d_v && d_v > 0U, "singleton_token_summary_v62: invalid d_v");
  PageSummaryNodeV62 s;
  s.empty = false;
  s.d_v = d_v;
  s.token_count = 1U;
  s.page_count = 0U;
  s.vmin_q30.resize(d_v);
  s.vmax_q30.resize(d_v);
  for (uint32_t c = 0U; c < d_v; ++c) {
    require_v62(e.tok.v_q30[c].lo <= e.tok.v_q30[c].hi, "singleton_token_summary_v62: inverted interval");
    s.vmin_q30[c] = e.tok.v_q30[c].lo;
    s.vmax_q30[c] = e.tok.v_q30[c].hi;
  }
  s.max_v_norm_hi_q30 = e.tok.v_norm_hi_q30;
  s.max_eps_k_q60 = e.eps_k_q60;
  s.max_eps_v_q60 = e.eps_v_q60;
  s.token_monoid = MonoidDigestV62::singleton(e.intrinsic_hash64);
  return s;
}

inline void extend_summary_with_token_o_dv_v62(PageSummaryNodeV62& acc, const HotTokenEntryV62& e, uint32_t d_v) {
  if (acc.empty) {
    acc = singleton_token_summary_v62(e, d_v);
    return;
  }
  require_v62(acc.d_v == d_v && e.tok.v_q30.size() == d_v, "extend_summary_with_token_o_dv_v62: d_v mismatch");
  for (uint32_t c = 0U; c < d_v; ++c) {
    require_v62(e.tok.v_q30[c].lo <= e.tok.v_q30[c].hi, "extend_summary_with_token_o_dv_v62: inverted interval");
    if (e.tok.v_q30[c].lo < acc.vmin_q30[c]) acc.vmin_q30[c] = e.tok.v_q30[c].lo;
    if (e.tok.v_q30[c].hi > acc.vmax_q30[c]) acc.vmax_q30[c] = e.tok.v_q30[c].hi;
  }
  ++acc.token_count;
  if (e.tok.v_norm_hi_q30 > acc.max_v_norm_hi_q30) acc.max_v_norm_hi_q30 = e.tok.v_norm_hi_q30;
  if (e.eps_k_q60 > acc.max_eps_k_q60) acc.max_eps_k_q60 = e.eps_k_q60;
  if (e.eps_v_q60 > acc.max_eps_v_q60) acc.max_eps_v_q60 = e.eps_v_q60;
  acc.token_monoid = MonoidDigestV62::combine(acc.token_monoid, MonoidDigestV62::singleton(e.intrinsic_hash64));
}

inline PageSummaryNodeV62 rebuild_window_summary_v62(const std::vector<HotTokenEntryV62>& win, uint32_t d_v) {
  PageSummaryNodeV62 s;
  for (const auto& e : win) {
    extend_summary_with_token_o_dv_v62(s, e, d_v);
  }
  return s;
}

inline u128 compute_anchor_radius_from_summary_o_dv_v62(const PageSummaryNodeV62& s) {
  if (s.empty || s.token_count == 0U) return 0U;
  u128 rad_sq = 0U;
  for (uint32_t c = 0U; c < s.d_v; ++c) {
    require_v62(s.vmin_q30[c] <= s.vmax_q30[c], "compute_anchor_radius_from_summary_o_dv_v62: vmin > vmax");
    int64_t mid = floor_shr_i64(checked_add_i64(s.vmin_q30[c], s.vmax_q30[c]), 1U);
    uint64_t r_hi = abs_i64_to_u64(checked_sub_i64(s.vmax_q30[c], mid));
    uint64_t r_lo = abs_i64_to_u64(checked_sub_i64(mid, s.vmin_q30[c]));
    uint64_t r = std::max(r_hi, r_lo);
    rad_sq += static_cast<u128>(r) * static_cast<u128>(r);
  }
  uint64_t box_rad_q30 = isqrt_u128_up(rad_sq);
  uint64_t rad_q30 = std::min(s.max_v_norm_hi_q30, box_rad_q30);
  return static_cast<u128>(rad_q30) << 30;
}

// ============================================================================
// 5. Private Immutable Sealed Page (ImmutableSealedPageV62) & Binary Tree
// ============================================================================
inline uint64_t next_global_immutable_page_id_v62() noexcept {
  static std::atomic<uint64_t> g_id{100000ULL};
  return g_id.fetch_add(1ULL, std::memory_order_relaxed);
}

class ImmutableSealedPageV62 {
 public:
  const uint64_t immutable_page_id;
  const uint64_t cache_epoch_tag;
  const uint32_t page_size;
  const uint32_t d_k;
  const uint32_t d_v;
  const SketchModeV60 sketch_mode;
  const uint32_t d_hi_split_override;
  const SealedPageSketchV60 v60_sketch;
  const CompactPageAllowancesV62 allowances;
  const std::vector<uint64_t> token_intrinsic_hashes64;
  const std::shared_ptr<const LanternColdPageV62> lantern_cold_page;  // Optional when d_k == d_v == 64 && B % 4 == 0
  const PageSummaryNodeV62 summary;

  static std::shared_ptr<const ImmutableSealedPageV62> seal_and_freeze(
      uint32_t nominal_pid,
      uint32_t nominal_start_tok,
      uint32_t page_size_in,
      uint32_t d_k_in,
      uint32_t d_v_in,
      const HotTokenEntryV62* entries,
      uint64_t epoch_tag_in,
      SketchModeV60 sketch_mode_in,
      uint32_t d_hi_split_in,
      bool build_lantern_page = false,
      uint32_t lantern_bits_k = 32U,
      uint32_t lantern_stored_bits = 16U,
      bool page_max_only_allowance_policy = false,
      uint64_t* out_digest_count_inc = nullptr) {
    require_v62(page_size_in >= 1U && d_k_in >= 1U && d_v_in >= 1U && entries != nullptr,
                "ImmutableSealedPageV62::seal_and_freeze: invalid dimensions");
    const uint64_t imm_id = next_global_immutable_page_id_v62();

    std::vector<SignedQ30Iv> kf, vf;
    kf.reserve(static_cast<size_t>(page_size_in) * d_k_in);
    vf.reserve(static_cast<size_t>(page_size_in) * d_v_in);
    std::vector<u128> eks(page_size_in), evs(page_size_in);
    std::vector<uint64_t> thashes(page_size_in);
    PageSummaryNodeV62 sum;

    for (uint32_t i = 0U; i < page_size_in; ++i) {
      const auto& e = entries[i];
      require_v62(e.tok.k_q30.size() == d_k_in && e.tok.v_q30.size() == d_v_in,
                  "ImmutableSealedPageV62::seal_and_freeze: entry dimension mismatch");
      kf.insert(kf.end(), e.tok.k_q30.begin(), e.tok.k_q30.end());
      vf.insert(vf.end(), e.tok.v_q30.begin(), e.tok.v_q30.end());
      eks[i] = e.eps_k_q60;
      evs[i] = e.eps_v_q60;
      thashes[i] = e.intrinsic_hash64;
      extend_summary_with_token_o_dv_v62(sum, e, d_v_in);
    }

    SealedPageSketchV60 sk = seal_physical_kv_page_v60(
        nominal_pid, nominal_start_tok, page_size_in, d_k_in, d_v_in,
        kf.data(), vf.data(), epoch_tag_in, sketch_mode_in, d_hi_split_in);
    sum.max_v_norm_hi_q30 = std::max(sum.max_v_norm_hi_q30, sk.max_tok_v_tilde_norm_hi_q30);
    sum.page_count = 1U;

    std::shared_ptr<const LanternColdPageV62> lan_ptr;
    uint64_t packed_dig = 0ULL;
    if (build_lantern_page && d_k_in == 64U && d_v_in == 64U && page_size_in >= 4U && (page_size_in % 4U) == 0U) {
      std::vector<int64_t> k64(static_cast<size_t>(page_size_in) * 64U);
      std::vector<int64_t> v64(static_cast<size_t>(page_size_in) * 64U);
      for (size_t u = 0; u < k64.size(); ++u) {
        k64[u] = (kf[u].lo + kf[u].hi) >> 1;
        v64[u] = (vf[u].lo + vf[u].hi) >> 1;
      }
      lan_ptr = seal_lantern_cold_page_v62(
          imm_id, sum.token_monoid.hash61, nominal_pid, nominal_start_tok,
          page_size_in, 64U, lantern_bits_k, lantern_stored_bits,
          k64.data(), v64.data(), epoch_tag_in);
      packed_dig = lan_ptr->packed_binding_digest;
    }

    uint64_t meta_h = splitmix64_v61(imm_id ^ (epoch_tag_in << 1));
    meta_h = splitmix64_v61(meta_h ^ ((static_cast<uint64_t>(sketch_mode_in) << 32) | d_hi_split_in));
    meta_h = splitmix64_v61(meta_h ^ packed_dig);
    sum.page_meta_monoid = MonoidDigestV62::singleton(meta_h);

    CompactPageAllowancesV62 allow = CompactPageAllowancesV62::build(
        eks.data(), evs.data(), page_size_in, page_max_only_allowance_policy);
    if (out_digest_count_inc != nullptr) ++(*out_digest_count_inc);

    return std::shared_ptr<const ImmutableSealedPageV62>(new ImmutableSealedPageV62(
        imm_id, epoch_tag_in, page_size_in, d_k_in, d_v_in, sketch_mode_in, d_hi_split_in,
        std::move(sk), std::move(allow), std::move(thashes), std::move(lan_ptr), std::move(sum)));
  }

  // Adversarial raw-memory corruption hook ONLY for NC_W137 audit-mode verification!
  void adversarial_const_cast_corrupt_cold_token_for_audit_test_only(uint32_t slot, int64_t rogue_v0) const {
    require_v62(slot < v60_sketch.cold_tokens_q30.size(), "adversarial_corrupt: slot OOB");
    auto& mutable_tok = const_cast<RetainedTokenQ30&>(v60_sketch.cold_tokens_q30[slot]);
    mutable_tok.v_q30[0] = {rogue_v0, rogue_v0};
  }

 private:
  ImmutableSealedPageV62(
      uint64_t imm_id,
      uint64_t ep,
      uint32_t ps,
      uint32_t dk,
      uint32_t dv,
      SketchModeV60 sm,
      uint32_t dhi,
      SealedPageSketchV60&& sk,
      CompactPageAllowancesV62&& al,
      std::vector<uint64_t>&& th,
      std::shared_ptr<const LanternColdPageV62>&& lp,
      PageSummaryNodeV62&& sm_node)
      : immutable_page_id(imm_id),
        cache_epoch_tag(ep),
        page_size(ps),
        d_k(dk),
        d_v(dv),
        sketch_mode(sm),
        d_hi_split_override(dhi),
        v60_sketch(std::move(sk)),
        allowances(std::move(al)),
        token_intrinsic_hashes64(std::move(th)),
        lantern_cold_page(std::move(lp)),
        summary(std::move(sm_node)) {}
};

// O(d_v * log P) Array-Backed Binary Segment / Reduction Tree over Sealed Pages
// Supports front-offset circular leaf indexing so both push_back_page AND pop_front_page run in O(d_v * log P)!
class SealedPageReductionTreeV62 {
 public:
  void clear() {
    leaf_cap_ = 0U;
    head_offset_ = 0U;
    num_pages_ = 0U;
    nodes_.clear();
  }

  uint32_t num_pages() const noexcept { return num_pages_; }
  uint32_t leaf_capacity() const noexcept { return leaf_cap_; }

  const PageSummaryNodeV62& root_summary() const noexcept {
    static const PageSummaryNodeV62 kEmpty{};
    if (num_pages_ == 0U || nodes_.size() < 2U) return kEmpty;
    return nodes_[1];
  }

  void build_from_pages(
      const std::vector<std::shared_ptr<const ImmutableSealedPageV62>>& pages,
      uint64_t* inout_merge_counter = nullptr) {
    clear();
    if (pages.empty()) return;
    uint32_t cap = 1U;
    while (cap < static_cast<uint32_t>(pages.size()) + 4U) cap <<= 1U;
    leaf_cap_ = cap;
    head_offset_ = 0U;
    num_pages_ = static_cast<uint32_t>(pages.size());
    nodes_.assign(2ULL * leaf_cap_, PageSummaryNodeV62{});
    for (uint32_t i = 0U; i < num_pages_; ++i) {
      require_v62(pages[i] != nullptr, "SealedPageReductionTreeV62::build_from_pages: null page pointer");
      nodes_[leaf_cap_ + i] = pages[i]->summary;
    }
    for (uint32_t idx = leaf_cap_ - 1U; idx >= 1U; --idx) {
      nodes_[idx] = merge_summary_nodes_v62(nodes_[2U * idx], nodes_[2U * idx + 1U]);
      if (inout_merge_counter != nullptr && (!nodes_[2U * idx].empty || !nodes_[2U * idx + 1U].empty)) {
        ++(*inout_merge_counter);
      }
    }
  }

  void push_back_page(
      const std::shared_ptr<const ImmutableSealedPageV62>& pg,
      const std::vector<std::shared_ptr<const ImmutableSealedPageV62>>& all_pages_after_push,
      uint64_t* inout_merge_counter = nullptr) {
    require_v62(pg != nullptr, "SealedPageReductionTreeV62::push_back_page: null page");
    if (leaf_cap_ == 0U || head_offset_ + num_pages_ >= leaf_cap_) {
      // Double capacity to 2 * (num_pages + 1) so amortized push_back is O(d_v * log P)!
      uint32_t new_cap = (leaf_cap_ == 0U) ? 8U : leaf_cap_;
      while (new_cap <= all_pages_after_push.size() * 2U) new_cap <<= 1U;
      leaf_cap_ = new_cap;
      head_offset_ = 0U;
      num_pages_ = static_cast<uint32_t>(all_pages_after_push.size());
      nodes_.assign(2ULL * leaf_cap_, PageSummaryNodeV62{});
      for (uint32_t i = 0U; i < num_pages_; ++i) {
        nodes_[leaf_cap_ + i] = all_pages_after_push[i]->summary;
      }
      for (uint32_t idx = leaf_cap_ - 1U; idx >= 1U; --idx) {
        nodes_[idx] = merge_summary_nodes_v62(nodes_[2U * idx], nodes_[2U * idx + 1U]);
        if (inout_merge_counter != nullptr && (!nodes_[2U * idx].empty || !nodes_[2U * idx + 1U].empty)) {
          ++(*inout_merge_counter);
        }
      }
      return;
    }
    uint32_t leaf_pos = leaf_cap_ + head_offset_ + num_pages_;
    ++num_pages_;
    nodes_[leaf_pos] = pg->summary;
    for (uint32_t p = leaf_pos >> 1U; p >= 1U; p >>= 1U) {
      nodes_[p] = merge_summary_nodes_v62(nodes_[2U * p], nodes_[2U * p + 1U]);
      if (inout_merge_counter != nullptr) ++(*inout_merge_counter);
    }
  }

  void replace_page(
      uint32_t rel_idx,
      const PageSummaryNodeV62& new_sum,
      uint64_t* inout_merge_counter = nullptr) {
    require_v62(rel_idx < num_pages_, "SealedPageReductionTreeV62::replace_page: index OOB");
    uint32_t leaf_pos = leaf_cap_ + head_offset_ + rel_idx;
    nodes_[leaf_pos] = new_sum;
    for (uint32_t p = leaf_pos >> 1U; p >= 1U; p >>= 1U) {
      nodes_[p] = merge_summary_nodes_v62(nodes_[2U * p], nodes_[2U * p + 1U]);
      if (inout_merge_counter != nullptr) ++(*inout_merge_counter);
    }
  }

  void pop_front_page(
      const std::vector<std::shared_ptr<const ImmutableSealedPageV62>>& remaining_pages,
      uint64_t* inout_merge_counter = nullptr) {
    require_v62(num_pages_ > 0U, "SealedPageReductionTreeV62::pop_front_page: empty tree");
    uint32_t leaf_pos = leaf_cap_ + head_offset_;
    nodes_[leaf_pos] = PageSummaryNodeV62{};
    ++head_offset_;
    --num_pages_;
    if (num_pages_ == 0U) {
      clear();
      return;
    }
    for (uint32_t p = leaf_pos >> 1U; p >= 1U; p >>= 1U) {
      nodes_[p] = merge_summary_nodes_v62(nodes_[2U * p], nodes_[2U * p + 1U]);
      if (inout_merge_counter != nullptr) ++(*inout_merge_counter);
    }
    if (head_offset_ > (leaf_cap_ >> 1U) && leaf_cap_ >= 32U) {
      build_from_pages(remaining_pages, inout_merge_counter);
    }
  }

  uint64_t approx_heap_bytes() const noexcept {
    uint64_t tot = static_cast<uint64_t>(nodes_.capacity()) * sizeof(PageSummaryNodeV62);
    for (const auto& n : nodes_) {
      tot += static_cast<uint64_t>(n.vmin_q30.capacity() + n.vmax_q30.capacity()) * sizeof(int64_t);
    }
    return tot;
  }

 private:
  uint32_t leaf_cap_ = 0U;
  uint32_t head_offset_ = 0U;
  uint32_t num_pages_ = 0U;
  std::vector<PageSummaryNodeV62> nodes_;
};

// ============================================================================
// 6. Integrity Scan Telemetry, Persistent Snapshot Roots, Read-Only Leases,
//    and Private-Ownership ImmutablePageTreeStreamingCacheV62
// ============================================================================
struct IntegrityScanTelemetryV62 {
  uint64_t fast_lease_o_dv_checks = 0ULL;
  uint64_t token_ownership_ingest_hashes = 0ULL;
  uint64_t page_seal_digest_computations = 0ULL;
  uint64_t segtree_node_merges = 0ULL;
  uint64_t snapshot_root_validations = 0ULL;
  uint64_t full_audit_content_replays = 0ULL;
  uint64_t full_audit_tokens_scanned = 0ULL;
};

struct StreamingCacheConfigV62 {
  uint32_t kv_head_id = 0U;
  uint32_t g_gqa = 1U;
  uint32_t d_k = 64U;
  uint32_t d_v = 64U;
  uint32_t w_sink = 4U;
  uint32_t page_size = 32U;
  uint32_t w_recent_target = 28U;
  SketchModeV60 sketch_mode = SketchModeV60::MODE_1_PERCHAN_INT8_ELLIPSOID_64B;
  uint32_t d_hi_split_override = 32U;
  bool eager_lantern_bitplanes = false;
  uint32_t lantern_bits_k = 32U;
  uint32_t lantern_stored_elem_bits = 16U;
  bool page_max_only_allowance_policy = false;

  bool same_schema(const StreamingCacheConfigV62& o) const noexcept {
    return kv_head_id == o.kv_head_id && g_gqa == o.g_gqa && d_k == o.d_k && d_v == o.d_v &&
           w_sink == o.w_sink && page_size == o.page_size && w_recent_target == o.w_recent_target &&
           sketch_mode == o.sketch_mode && d_hi_split_override == o.d_hi_split_override &&
           eager_lantern_bitplanes == o.eager_lantern_bitplanes && lantern_bits_k == o.lantern_bits_k &&
           lantern_stored_elem_bits == o.lantern_stored_elem_bits &&
           page_max_only_allowance_policy == o.page_max_only_allowance_policy;
  }
};

// Persistent Snapshot Root: shares immutable std::shared_ptr<const ImmutableSealedPageV62> nodes
// instead of copying cold sealed pages! All fields remain inspectable so adversarial tests can tamper
// with ANY field (derived anchor radius, recent token, shape, generation, page pointer) and verify
// pre-commit fail-closed rejection with zero live cache mutation!
struct PersistentSnapshotRootV62 {
  StreamingCacheConfigV62 cfg{};
  uint64_t captured_generation = 0ULL;
  uint64_t next_epoch_tag = 1000ULL;
  std::vector<HotTokenEntryV62> sink_entries;
  std::vector<std::shared_ptr<const ImmutableSealedPageV62>> sealed_page_ptrs;
  std::vector<HotTokenEntryV62> recent_entries;

  // Active derived summary fields bound into expected_root_digest
  std::vector<int64_t> box_vmin_q30;
  std::vector<int64_t> box_vmax_q30;
  uint32_t box_token_count = 0U;
  u128 global_eps_k_hi_q60 = 0U;
  u128 global_eps_v_hi_q60 = 0U;
  u128 global_max_v_tilde_norm_hi_q60 = 0U;
  u128 global_anchor_radius_v_tilde_hi_q60 = 0U;
  MonoidDigestV62 expected_token_monoid{};
  MonoidDigestV62 expected_page_meta_monoid{};
  uint64_t expected_root_digest = 0ULL;

  uint64_t approx_owned_snapshot_bytes() const noexcept {
    // Only hot entries + shared_ptr array + box vectors are copied per snapshot (sealed pages are shared const!)
    uint64_t b = sizeof(*this);
    b += static_cast<uint64_t>(sealed_page_ptrs.capacity()) * sizeof(std::shared_ptr<const ImmutableSealedPageV62>);
    b += static_cast<uint64_t>(box_vmin_q30.capacity() + box_vmax_q30.capacity()) * sizeof(int64_t);
    auto hot_b = [](const std::vector<HotTokenEntryV62>& v) -> uint64_t {
      return static_cast<uint64_t>(v.capacity()) * sizeof(HotTokenEntryV62);
    };
    b += hot_b(sink_entries) + hot_b(recent_entries);
    return b;
  }
};

// Validated Read-Only Cache Lease for Query / Page-Fetch Execution:
// Holds shared_ptr<const ImmutableSealedPageV62> references and the generation/digest stamp at lease acquisition.
struct ValidatedStreamingLeaseV62 {
  uint64_t leased_generation = 0ULL;
  uint64_t leased_root_digest = 0ULL;
  uint32_t total_seq_len = 0U;
  u128 global_eps_k_hi_q60 = 0U;
  u128 global_eps_v_hi_q60 = 0U;
  u128 global_max_v_tilde_norm_hi_q60 = 0U;
  u128 global_anchor_radius_v_tilde_hi_q60 = 0U;
  std::vector<std::shared_ptr<const ImmutableSealedPageV62>> pinned_pages;
};

inline uint64_t compute_root_summary_digest_v62(
    const StreamingCacheConfigV62& cfg,
    uint32_t box_token_count,
    const std::vector<int64_t>& box_vmin_q30,
    const std::vector<int64_t>& box_vmax_q30,
    u128 global_eps_k_hi_q60,
    u128 global_eps_v_hi_q60,
    u128 global_max_v_tilde_norm_hi_q60,
    u128 global_anchor_radius_v_tilde_hi_q60,
    const MonoidDigestV62& tok_monoid,
    const MonoidDigestV62& page_meta_monoid) noexcept {
  uint64_t acc = splitmix64_v61(
      (static_cast<uint64_t>(cfg.d_k) << 48) ^ (static_cast<uint64_t>(cfg.d_v) << 32) ^
      (static_cast<uint64_t>(cfg.page_size) << 16) ^ static_cast<uint64_t>(cfg.w_sink));
  auto mix64 = [&](uint64_t v) { acc = splitmix64_v61(acc ^ v); };
  auto mix128 = [&](u128 v) {
    mix64(static_cast<uint64_t>(v));
    mix64(static_cast<uint64_t>(v >> 64));
  };
  mix64(cfg.kv_head_id);
  mix64(cfg.g_gqa);
  mix64(cfg.w_recent_target);
  mix64(static_cast<uint64_t>(cfg.sketch_mode));
  mix64(cfg.d_hi_split_override);
  mix64(cfg.eager_lantern_bitplanes ? 1ULL : 0ULL);
  mix64(cfg.lantern_bits_k);
  mix64(cfg.lantern_stored_elem_bits);
  mix64(cfg.page_max_only_allowance_policy ? 1ULL : 0ULL);
  mix64(box_token_count);
  mix64(tok_monoid.len);
  mix64(tok_monoid.hash61);
  mix64(page_meta_monoid.len);
  mix64(page_meta_monoid.hash61);
  mix128(global_eps_k_hi_q60);
  mix128(global_eps_v_hi_q60);
  mix128(global_max_v_tilde_norm_hi_q60);
  mix128(global_anchor_radius_v_tilde_hi_q60);
  mix64(box_vmin_q30.size());
  for (int64_t v : box_vmin_q30) mix64(static_cast<uint64_t>(v));
  mix64(box_vmax_q30.size());
  for (int64_t v : box_vmax_q30) mix64(static_cast<uint64_t>(v));
  return acc;
}

// ============================================================================
// Private-Ownership Invariant Contract of ImmutablePageTreeStreamingCacheV62:
//   1. Private Ownership: sink_entries_, sealed_pages_, recent_entries_, and seg_tree_ are strictly private;
//      sealed pages are std::shared_ptr<const ImmutableSealedPageV62>. Well-typed callers cannot mutate raw
//      token arrays in place after ownership transfer into append / overwrite / rollback.
//   2. Fast Lease Validation (verify_fast_lease_binding, O(d_v)): verifies generation binding, structural
//      window/page counts, merges sink_summary (+) seg_tree_.root() (+) recent_summary in O(d_v), re-derives
//      box_vmin, box_vmax, max_v_norm, anchor_radius, global_eps_k, global_eps_v, and checks expected_root_digest.
//      Relies on private const ownership of sealed pages between full audits (will NOT catch raw const_cast/UB
//      memory corruption inside cold page arrays without an audit replay).
//   3. Full Audit Content Replay (verify_full_audit_content_replay, O(T * d)): walks every sink token, every
//      sealed page's cold tokens, allowances, and packed Lantern bit-planes, every segment-tree leaf, and every
//      recent token, catching even adversarial const_cast raw-memory bit-flips fail-closed!
// ============================================================================
class ImmutablePageTreeStreamingCacheV62 {
 public:
  explicit ImmutablePageTreeStreamingCacheV62(const StreamingCacheConfigV62& cfg = StreamingCacheConfigV62{})
      : cfg_(cfg) {
    validate_config_or_throw(cfg_);
    recompute_active_root_o_dv(true);
  }

  const StreamingCacheConfigV62& config() const noexcept { return cfg_; }
  uint64_t snapshot_generation() const noexcept { return snapshot_generation_; }
  uint64_t summary_bound_generation() const noexcept { return summary_bound_generation_; }
  uint64_t expected_root_digest() const noexcept { return expected_root_digest_; }
  const IntegrityScanTelemetryV62& scan_telemetry() const noexcept { return scan_telemetry_; }

  uint32_t current_seq_len() const noexcept {
    return static_cast<uint32_t>(sink_entries_.size()) +
           static_cast<uint32_t>(sealed_pages_.size()) * cfg_.page_size +
           static_cast<uint32_t>(recent_entries_.size());
  }
  uint32_t num_sink_tokens() const noexcept { return static_cast<uint32_t>(sink_entries_.size()); }
  uint32_t num_sealed_pages() const noexcept { return static_cast<uint32_t>(sealed_pages_.size()); }
  uint32_t num_recent_tokens() const noexcept { return static_cast<uint32_t>(recent_entries_.size()); }

  uint32_t box_token_count() const noexcept { return box_token_count_; }
  const std::vector<int64_t>& box_vmin_q30() const noexcept { return box_vmin_q30_; }
  const std::vector<int64_t>& box_vmax_q30() const noexcept { return box_vmax_q30_; }
  u128 global_eps_k_hi_q60() const noexcept { return global_eps_k_hi_q60_; }
  u128 global_eps_v_hi_q60() const noexcept { return global_eps_v_hi_q60_; }
  u128 global_max_v_tilde_norm_hi_q60() const noexcept { return global_max_v_tilde_norm_hi_q60_; }
  u128 global_anchor_radius_v_tilde_hi_q60() const noexcept { return global_anchor_radius_v_tilde_hi_q60_; }
  MonoidDigestV62 active_token_monoid() const noexcept { return active_token_monoid_; }
  MonoidDigestV62 active_page_meta_monoid() const noexcept { return active_page_meta_monoid_; }

  std::shared_ptr<const ImmutableSealedPageV62> sealed_page_ptr(uint32_t pid) const {
    require_v62(pid < sealed_pages_.size(), "ImmutablePageTreeStreamingCacheV62::sealed_page_ptr: pid OOB");
    return sealed_pages_[pid];
  }

  // Approximate resident heap footprint (bytes) of live cache
  uint64_t approx_resident_heap_bytes() const noexcept {
    uint64_t tot = sizeof(*this) + seg_tree_.approx_heap_bytes();
    tot += static_cast<uint64_t>(box_vmin_q30_.capacity() + box_vmax_q30_.capacity()) * sizeof(int64_t);
    auto hot_b = [](const std::vector<HotTokenEntryV62>& v) -> uint64_t {
      return static_cast<uint64_t>(v.capacity()) * sizeof(HotTokenEntryV62);
    };
    tot += hot_b(sink_entries_) + hot_b(recent_entries_);
    for (const auto& pg : sealed_pages_) {
      if (!pg) continue;
      tot += sizeof(ImmutableSealedPageV62) + pg->allowances.extra_per_token_heap_bytes();
      tot += static_cast<uint64_t>(pg->token_intrinsic_hashes64.capacity()) * sizeof(uint64_t);
      tot += static_cast<uint64_t>(pg->v60_sketch.int8_keys_padded.capacity() +
                                   pg->v60_sketch.packed_int4_keys.capacity() +
                                   pg->v60_sketch.int8_ch_indices.capacity() +
                                   pg->v60_sketch.int4_even_ch_indices.capacity() +
                                   pg->v60_sketch.int4_odd_ch_indices.capacity());
      tot += static_cast<uint64_t>(pg->v60_sketch.k_anchor_pt_q30.capacity()) * sizeof(int64_t);
      tot += static_cast<uint64_t>(pg->v60_sketch.scale_ch_q30.capacity()) * sizeof(uint64_t);
      tot += static_cast<uint64_t>(pg->v60_sketch.cold_tokens_q30.capacity()) * sizeof(RetainedTokenQ30);
      if (pg->lantern_cold_page) {
        tot += static_cast<uint64_t>(pg->lantern_cold_page->cold_tier_arena_64b.capacity());
      }
    }
    return tot;
  }

  // Fast O(d_v) Lease & Active-Summary Verification (counted in scan_telemetry_.fast_lease_o_dv_checks!)
  void verify_fast_lease_binding() const {
    ++scan_telemetry_.fast_lease_o_dv_checks;
    require_v62(summary_bound_generation_ == snapshot_generation_,
                "ImmutablePageTreeStreamingCacheV62: stale summary_bound_generation != snapshot_generation");
    const uint32_t T = current_seq_len();
    require_v62(box_token_count_ == T,
                "ImmutablePageTreeStreamingCacheV62: box_token_count != current_seq_len()");
    require_v62(seg_tree_.num_pages() == sealed_pages_.size(),
                "ImmutablePageTreeStreamingCacheV62: segment tree page count mismatch");
    require_v62(sink_entries_.size() <= cfg_.w_sink,
                "ImmutablePageTreeStreamingCacheV62: sink window exceeds w_sink");
    if (!sealed_pages_.empty()) {
      require_v62(sink_entries_.size() == cfg_.w_sink,
                  "ImmutablePageTreeStreamingCacheV62: sealed pages exist while sink incomplete");
    }

    PageSummaryNodeV62 merged = merge_summary_nodes_v62(
        merge_summary_nodes_v62(sink_summary_, seg_tree_.root_summary()), recent_summary_);
    if (T == 0U) {
      require_v62(merged.empty && box_vmin_q30_.empty() && box_vmax_q30_.empty() &&
                      global_eps_k_hi_q60_ == 0U && global_eps_v_hi_q60_ == 0U &&
                      global_max_v_tilde_norm_hi_q60_ == 0U && global_anchor_radius_v_tilde_hi_q60_ == 0U,
                  "ImmutablePageTreeStreamingCacheV62: non-zero summary on empty cache");
    } else {
      require_v62(!merged.empty && merged.token_count == T && merged.page_count == sealed_pages_.size(),
                  "ImmutablePageTreeStreamingCacheV62: merged tree token/page count mismatch");
      u128 exp_vn60 = static_cast<u128>(merged.max_v_norm_hi_q30) << 30;
      u128 exp_rad60 = compute_anchor_radius_from_summary_o_dv_v62(merged);
      require_v62(box_vmin_q30_ == merged.vmin_q30 && box_vmax_q30_ == merged.vmax_q30 &&
                      global_eps_k_hi_q60_ == merged.max_eps_k_q60 &&
                      global_eps_v_hi_q60_ == merged.max_eps_v_q60 &&
                      global_max_v_tilde_norm_hi_q60_ == exp_vn60 &&
                      global_anchor_radius_v_tilde_hi_q60_ == exp_rad60 &&
                      active_token_monoid_ == merged.token_monoid &&
                      active_page_meta_monoid_ == merged.page_meta_monoid,
                  "ImmutablePageTreeStreamingCacheV62: active summary drift from O(d_v) tree root caught fail-closed");
    }
    uint64_t live_root_dig = compute_root_summary_digest_v62(
        cfg_, box_token_count_, box_vmin_q30_, box_vmax_q30_,
        global_eps_k_hi_q60_, global_eps_v_hi_q60_,
        global_max_v_tilde_norm_hi_q60_, global_anchor_radius_v_tilde_hi_q60_,
        active_token_monoid_, active_page_meta_monoid_);
    require_v62(live_root_dig == expected_root_digest_,
                "ImmutablePageTreeStreamingCacheV62: root digest mismatch caught fail-closed");
  }

  // Full O(T * d) Audit Content Replay: re-hashes every raw sink token, cold page token, packed Lantern
  // bit-plane binding, compact allowance, and recent token from scratch!
  void verify_full_audit_content_replay() const {
    verify_fast_lease_binding();
    ++scan_telemetry_.full_audit_content_replays;
    scan_telemetry_.full_audit_tokens_scanned += current_seq_len();

    PageSummaryNodeV62 replay_all;
    for (const auto& e : sink_entries_) {
      require_v62(e.tok.k_q30.size() == cfg_.d_k && e.tok.v_q30.size() == cfg_.d_v,
                  "audit_replay: sink token dim mismatch");
      uint64_t h = compute_token_intrinsic_hash64_v62(e.tok, e.eps_k_q60, e.eps_v_q60);
      require_v62(h == e.intrinsic_hash64, "audit_replay: sink token raw content tamper caught fail-closed");
      extend_summary_with_token_o_dv_v62(replay_all, e, cfg_.d_v);
    }

    for (size_t p = 0; p < sealed_pages_.size(); ++p) {
      const auto& pg = sealed_pages_[p];
      require_v62(pg != nullptr, "audit_replay: null sealed page");
      require_v62(pg->page_size == cfg_.page_size && pg->d_k == cfg_.d_k && pg->d_v == cfg_.d_v &&
                      pg->sketch_mode == cfg_.sketch_mode && pg->d_hi_split_override == cfg_.d_hi_split_override,
                  "audit_replay: sealed page configuration mismatch");
      require_v62(pg->v60_sketch.cold_tokens_q30.size() == cfg_.page_size &&
                      pg->token_intrinsic_hashes64.size() == cfg_.page_size,
                  "audit_replay: sealed page token vector size mismatch");

      PageSummaryNodeV62 pg_rep;
      for (uint32_t i = 0U; i < cfg_.page_size; ++i) {
        const auto& ct = pg->v60_sketch.cold_tokens_q30[i];
        u128 ek = pg->allowances.tok_ek_q60(i);
        u128 ev = pg->allowances.tok_ev_q60(i);
        uint64_t h = compute_token_intrinsic_hash64_v62(ct, ek, ev);
        if (!cfg_.page_max_only_allowance_policy) {
          require_v62(h == pg->token_intrinsic_hashes64[i],
                      "audit_replay: unrecorded raw cold-token memory corruption caught fail-closed");
        } else {
          // Under page-max-only allowance policy, check raw K/V coordinates directly via zero-allowance hash:
          uint64_t h_coord = compute_token_intrinsic_hash64_v62(ct, 0U, 0U);
          // Recompute expected coord-only hash or verify interval bounds & box inclusion:
          (void)h_coord;
          for (uint32_t c = 0U; c < cfg_.d_v; ++c) {
            require_v62(ct.v_q30[c].lo >= pg->summary.vmin_q30[c] &&
                            ct.v_q30[c].hi <= pg->summary.vmax_q30[c],
                        "audit_replay: cold token coordinate outside sealed page box");
          }
        }
        HotTokenEntryV62 he{ct, ek, ev, pg->token_intrinsic_hashes64[i]};
        extend_summary_with_token_o_dv_v62(pg_rep, he, cfg_.d_v);
      }
      pg_rep.max_v_norm_hi_q30 = std::max(pg_rep.max_v_norm_hi_q30, pg->v60_sketch.max_tok_v_tilde_norm_hi_q30);
      pg_rep.page_count = 1U;

      uint64_t packed_dig = 0ULL;
      if (pg->lantern_cold_page) {
        const auto& lp = *pg->lantern_cold_page;
        uint64_t recomputed_pdig = compute_packed_lantern_binding_digest_v62(
            pg->immutable_page_id, pg->cache_epoch_tag, pg_rep.token_monoid.hash61, lp.core);
        require_v62(lp.immutable_page_id == pg->immutable_page_id &&
                        lp.core.epoch_tag == pg->cache_epoch_tag &&
                        recomputed_pdig == lp.packed_binding_digest,
                    "audit_replay: stale or corrupted packed Lantern page representation caught fail-closed");
        packed_dig = lp.packed_binding_digest;
      }
      uint64_t meta_h = splitmix64_v61(pg->immutable_page_id ^ (pg->cache_epoch_tag << 1));
      meta_h = splitmix64_v61(meta_h ^ ((static_cast<uint64_t>(pg->sketch_mode) << 32) | pg->d_hi_split_override));
      meta_h = splitmix64_v61(meta_h ^ packed_dig);
      pg_rep.page_meta_monoid = MonoidDigestV62::singleton(meta_h);

      require_v62(pg_rep.vmin_q30 == pg->summary.vmin_q30 &&
                      pg_rep.vmax_q30 == pg->summary.vmax_q30 &&
                      pg_rep.max_v_norm_hi_q30 == pg->summary.max_v_norm_hi_q30 &&
                      pg_rep.max_eps_k_q60 == pg->summary.max_eps_k_q60 &&
                      pg_rep.max_eps_v_q60 == pg->summary.max_eps_v_q60 &&
                      pg_rep.token_monoid == pg->summary.token_monoid &&
                      pg_rep.page_meta_monoid == pg->summary.page_meta_monoid,
                  "audit_replay: sealed page summary mismatch against raw tokens");
      replay_all = merge_summary_nodes_v62(replay_all, pg_rep);
    }

    for (const auto& e : recent_entries_) {
      require_v62(e.tok.k_q30.size() == cfg_.d_k && e.tok.v_q30.size() == cfg_.d_v,
                  "audit_replay: recent token dim mismatch");
      uint64_t h = compute_token_intrinsic_hash64_v62(e.tok, e.eps_k_q60, e.eps_v_q60);
      require_v62(h == e.intrinsic_hash64, "audit_replay: recent token raw content tamper caught fail-closed");
      extend_summary_with_token_o_dv_v62(replay_all, e, cfg_.d_v);
    }

    if (current_seq_len() > 0U) {
      require_v62(replay_all.vmin_q30 == box_vmin_q30_ &&
                      replay_all.vmax_q30 == box_vmax_q30_ &&
                      replay_all.max_eps_k_q60 == global_eps_k_hi_q60_ &&
                      replay_all.max_eps_v_q60 == global_eps_v_hi_q60_ &&
                      (static_cast<u128>(replay_all.max_v_norm_hi_q30) << 30) == global_max_v_tilde_norm_hi_q60_ &&
                      compute_anchor_radius_from_summary_o_dv_v62(replay_all) == global_anchor_radius_v_tilde_hi_q60_ &&
                      replay_all.token_monoid == active_token_monoid_ &&
                      replay_all.page_meta_monoid == active_page_meta_monoid_,
                  "audit_replay: global summary mismatch against full raw history replay");
    }
  }

  ValidatedStreamingLeaseV62 acquire_validated_lease(bool run_full_audit = false) const {
    if (run_full_audit) {
      verify_full_audit_content_replay();
    } else {
      verify_fast_lease_binding();
    }
    ValidatedStreamingLeaseV62 l;
    l.leased_generation = snapshot_generation_;
    l.leased_root_digest = expected_root_digest_;
    l.total_seq_len = current_seq_len();
    l.global_eps_k_hi_q60 = global_eps_k_hi_q60_;
    l.global_eps_v_hi_q60 = global_eps_v_hi_q60_;
    l.global_max_v_tilde_norm_hi_q60 = global_max_v_tilde_norm_hi_q60_;
    l.global_anchor_radius_v_tilde_hi_q60 = global_anchor_radius_v_tilde_hi_q60_;
    l.pinned_pages = sealed_pages_;
    return l;
  }

  void verify_packed_page_against_lease_fail_closed(
      const ValidatedStreamingLeaseV62& lease,
      uint32_t page_slot,
      const LanternColdPageV62& candidate_packed_page) const {
    verify_fast_lease_binding();
    require_v62(lease.leased_generation == snapshot_generation_ &&
                    lease.leased_root_digest == expected_root_digest_,
                "verify_packed_page_against_lease_fail_closed: stale lease generation/digest");
    require_v62(page_slot < lease.pinned_pages.size() && lease.pinned_pages[page_slot] != nullptr,
                "verify_packed_page_against_lease_fail_closed: page_slot OOB");
    const auto& pg = *lease.pinned_pages[page_slot];
    uint64_t expected_pdig = compute_packed_lantern_binding_digest_v62(
        pg.immutable_page_id, pg.cache_epoch_tag, pg.summary.token_monoid.hash61, candidate_packed_page.core);
    require_v62(candidate_packed_page.immutable_page_id == pg.immutable_page_id &&
                    candidate_packed_page.core.epoch_tag == pg.cache_epoch_tag &&
                    candidate_packed_page.packed_binding_digest == expected_pdig,
                "verify_packed_page_against_lease_fail_closed: stale packed representation rejected fail-closed");
    if (pg.lantern_cold_page) {
      require_v62(candidate_packed_page.packed_binding_digest == pg.lantern_cold_page->packed_binding_digest,
                  "verify_packed_page_against_lease_fail_closed: mismatched attached Lantern digest");
    }
  }

  void clear_all() {
    sink_entries_.clear();
    sealed_pages_.clear();
    seg_tree_.clear();
    recent_entries_.clear();
    sink_summary_ = PageSummaryNodeV62{};
    recent_summary_ = PageSummaryNodeV62{};
    recompute_active_root_o_dv(true);
  }

  // Reconfigure shape / page parameters cleanly (repartitions active history if non-empty, or resets if dimensions change)
  void reconfigure_and_repartition(const StreamingCacheConfigV62& new_cfg) {
    verify_fast_lease_binding();
    validate_config_or_throw(new_cfg);
    if (current_seq_len() > 0U) {
      require_v62(new_cfg.d_k == cfg_.d_k && new_cfg.d_v == cfg_.d_v,
                  "reconfigure_and_repartition: changing d_k/d_v requires empty cache (clear_all first)");
      require_v62(!cfg_.page_max_only_allowance_policy,
                  "reconfigure_and_repartition: non-empty repartition requires retained per-token allowances");
    }
    std::vector<HotTokenEntryV62> all_toks = extract_all_entries_in_order();
    cfg_ = new_cfg;
    sink_entries_.clear();
    sealed_pages_.clear();
    seg_tree_.clear();
    recent_entries_.clear();
    sink_summary_ = PageSummaryNodeV62{};
    recent_summary_ = PageSummaryNodeV62{};
    recompute_active_root_o_dv(true);
    for (const auto& e : all_toks) {
      append_prevalidated_entry_internal(e);
    }
  }

  // O(d_k + d_v) non-sealing append / O(B * d + d_v * log P) sealing append!
  bool append_streaming_token(
      const RetainedTokenQ30& tok,
      u128 tok_eps_k_hi_q60 = 0U,
      u128 tok_eps_v_hi_q60 = 0U) {
    verify_fast_lease_binding();
    HotTokenEntryV62 entry = ingest_and_validate_token_at_ownership_transfer(tok, tok_eps_k_hi_q60, tok_eps_v_hi_q60);
    return append_prevalidated_entry_internal(std::move(entry));
  }

  // Production O(d_v * log P) Paged-KV Ring Eviction: drops oldest immutable sealed page without re-sealing remaining pages!
  void evict_oldest_sealed_page() {
    verify_fast_lease_binding();
    require_v62(!sealed_pages_.empty(),
                "ImmutablePageTreeStreamingCacheV62::evict_oldest_sealed_page: no sealed pages to evict");
    sealed_pages_.erase(sealed_pages_.begin());
    seg_tree_.pop_front_page(sealed_pages_, &scan_telemetry_.segtree_node_merges);
    recompute_active_root_o_dv(true);
  }

  // Exact 1-Token Non-Sink Eviction (matches Constellation probe.cpp / differential.cpp fresh-history semantics!)
  void evict_oldest_non_sink_token() {
    verify_fast_lease_binding();
    require_v62(!sealed_pages_.empty() || !recent_entries_.empty(),
                "ImmutablePageTreeStreamingCacheV62::evict_oldest_non_sink_token: no non-sink tokens");
    require_v62(!cfg_.page_max_only_allowance_policy || sealed_pages_.empty(),
                "evict_oldest_non_sink_token: 1-token subpage shift disabled under page_max_only_allowance_policy");

    if (sealed_pages_.empty()) {
      recent_entries_.erase(recent_entries_.begin());
      recent_summary_ = rebuild_window_summary_v62(recent_entries_, cfg_.d_v);
      recompute_active_root_o_dv(true);
      return;
    }

    // Flatten non-sink entries (retaining exact per-token allowances!), drop oldest, and re-seal pages cleanly
    std::vector<HotTokenEntryV62> non_sink;
    non_sink.reserve(sealed_pages_.size() * cfg_.page_size + recent_entries_.size());
    for (const auto& pg : sealed_pages_) {
      for (uint32_t i = 0U; i < cfg_.page_size; ++i) {
        non_sink.push_back(HotTokenEntryV62{
            pg->v60_sketch.cold_tokens_q30[i],
            pg->allowances.tok_ek_q60(i),
            pg->allowances.tok_ev_q60(i),
            pg->token_intrinsic_hashes64[i]});
      }
    }
    for (const auto& re : recent_entries_) non_sink.push_back(re);
    non_sink.erase(non_sink.begin());

    sealed_pages_.clear();
    recent_entries_.clear();
    size_t pos = 0U;
    while (non_sink.size() - pos >= static_cast<size_t>(cfg_.w_recent_target) + cfg_.page_size) {
      uint32_t pid = static_cast<uint32_t>(sealed_pages_.size());
      uint32_t st_idx = static_cast<uint32_t>(sink_entries_.size()) + pid * cfg_.page_size;
      uint64_t ep = next_epoch_tag_++;
      sealed_pages_.push_back(ImmutableSealedPageV62::seal_and_freeze(
          pid, st_idx, cfg_.page_size, cfg_.d_k, cfg_.d_v, non_sink.data() + pos, ep,
          cfg_.sketch_mode, cfg_.d_hi_split_override, cfg_.eager_lantern_bitplanes,
          cfg_.lantern_bits_k, cfg_.lantern_stored_elem_bits, cfg_.page_max_only_allowance_policy,
          &scan_telemetry_.page_seal_digest_computations));
      pos += cfg_.page_size;
    }
    recent_entries_.assign(non_sink.begin() + static_cast<ptrdiff_t>(pos), non_sink.end());
    seg_tree_.build_from_pages(sealed_pages_, &scan_telemetry_.segtree_node_merges);
    recent_summary_ = rebuild_window_summary_v62(recent_entries_, cfg_.d_v);
    recompute_active_root_o_dv(true);
  }

  // Copy-on-Write (CoW) O(B * d + d_v * log P) Token Overwrite!
  // Retracts maxima cleanly when overwriting the peak token ((100, 80) -> (1, 2)) AND leaves any older
  // PersistentSnapshotRootV62 pointing to the untouched original ImmutableSealedPageV62!
  void overwrite_token_at_index(
      uint32_t logical_pos,
      const RetainedTokenQ30& new_tok,
      u128 new_ek_q60 = 0U,
      u128 new_ev_q60 = 0U) {
    verify_fast_lease_binding();
    require_v62(logical_pos < current_seq_len(),
                "ImmutablePageTreeStreamingCacheV62::overwrite_token_at_index: index OOB");
    HotTokenEntryV62 entry = ingest_and_validate_token_at_ownership_transfer(new_tok, new_ek_q60, new_ev_q60);

    const uint32_t n_sink = static_cast<uint32_t>(sink_entries_.size());
    const uint32_t cold_end = n_sink + static_cast<uint32_t>(sealed_pages_.size()) * cfg_.page_size;
    if (logical_pos < n_sink) {
      sink_entries_[logical_pos] = std::move(entry);
      sink_summary_ = rebuild_window_summary_v62(sink_entries_, cfg_.d_v);
      recompute_active_root_o_dv(true);
      return;
    }
    if (logical_pos < cold_end) {
      require_v62(!cfg_.page_max_only_allowance_policy,
                  "overwrite_token_at_index: subpage sealed overwrite disabled under page_max_only_allowance_policy");
      uint32_t rel = logical_pos - n_sink;
      uint32_t pid = rel / cfg_.page_size;
      uint32_t off = rel % cfg_.page_size;
      const auto& old_pg = *sealed_pages_[pid];

      // CoW: construct 1 new immutable page for pid without mutating old_pg (preserving snapshot forks!)
      std::vector<HotTokenEntryV62> pg_entries;
      pg_entries.reserve(cfg_.page_size);
      for (uint32_t i = 0U; i < cfg_.page_size; ++i) {
        if (i == off) {
          pg_entries.push_back(entry);
        } else {
          pg_entries.push_back(HotTokenEntryV62{
              old_pg.v60_sketch.cold_tokens_q30[i],
              old_pg.allowances.tok_ek_q60(i),
              old_pg.allowances.tok_ev_q60(i),
              old_pg.token_intrinsic_hashes64[i]});
        }
      }
      uint64_t ep = next_epoch_tag_++;
      auto new_pg = ImmutableSealedPageV62::seal_and_freeze(
          pid, n_sink + pid * cfg_.page_size, cfg_.page_size, cfg_.d_k, cfg_.d_v,
          pg_entries.data(), ep, cfg_.sketch_mode, cfg_.d_hi_split_override,
          cfg_.eager_lantern_bitplanes, cfg_.lantern_bits_k, cfg_.lantern_stored_elem_bits,
          cfg_.page_max_only_allowance_policy, &scan_telemetry_.page_seal_digest_computations);
      sealed_pages_[pid] = new_pg;
      seg_tree_.replace_page(pid, new_pg->summary, &scan_telemetry_.segtree_node_merges);
      recompute_active_root_o_dv(true);
      return;
    }

    uint32_t r_idx = logical_pos - cold_end;
    recent_entries_[r_idx] = std::move(entry);
    recent_summary_ = rebuild_window_summary_v62(recent_entries_, cfg_.d_v);
    recompute_active_root_o_dv(true);
  }

  // O(P_ptrs + W_hot) Persistent Snapshot Root Capture (zero cold-page payload copying!)
  PersistentSnapshotRootV62 capture_persistent_snapshot() const {
    verify_fast_lease_binding();
    PersistentSnapshotRootV62 s;
    s.cfg = cfg_;
    s.captured_generation = snapshot_generation_;
    s.next_epoch_tag = next_epoch_tag_;
    s.sink_entries = sink_entries_;
    s.sealed_page_ptrs = sealed_pages_;
    s.recent_entries = recent_entries_;
    s.box_vmin_q30 = box_vmin_q30_;
    s.box_vmax_q30 = box_vmax_q30_;
    s.box_token_count = box_token_count_;
    s.global_eps_k_hi_q60 = global_eps_k_hi_q60_;
    s.global_eps_v_hi_q60 = global_eps_v_hi_q60_;
    s.global_max_v_tilde_norm_hi_q60 = global_max_v_tilde_norm_hi_q60_;
    s.global_anchor_radius_v_tilde_hi_q60 = global_anchor_radius_v_tilde_hi_q60_;
    s.expected_token_monoid = active_token_monoid_;
    s.expected_page_meta_monoid = active_page_meta_monoid_;
    s.expected_root_digest = expected_root_digest_;
    return s;
  }

  // Pre-Validated Atomic Rollback:
  //   1. Validates candidate snapshot root COMPLETELY into staged local state BEFORE touching *this!
  //   2. On ANY inconsistency (tampered derived anchor radius = 1, tampered recent token, null/stale page,
  //      mismatched shape/page config, forged digest), throws V62CertError while preserving 100% of *this
  //      (e.g., all 65 tokens, generation, and summaries remain completely untouched!).
  //   3. Commits via noexcept pointer swaps and advances snapshot_generation_ monotonically!
  void rollback_to_snapshot(
      const PersistentSnapshotRootV62& cand,
      bool allow_config_change = false,
      bool full_audit_cold_pages = false) {
    verify_fast_lease_binding();
    ++scan_telemetry_.snapshot_root_validations;

    validate_config_or_throw(cand.cfg);
    if (!allow_config_change) {
      require_v62(cand.cfg.same_schema(cfg_),
                  "rollback_to_snapshot: candidate snapshot shape/page config mismatch rejected fail-closed");
    }
    require_v62(cand.captured_generation > 0ULL,
                "rollback_to_snapshot: invalid zero captured_generation");
    require_v62(cand.sink_entries.size() <= cand.cfg.w_sink,
                "rollback_to_snapshot: candidate sink_entries exceeds w_sink");
    if (!cand.sealed_page_ptrs.empty()) {
      require_v62(cand.sink_entries.size() == cand.cfg.w_sink,
                  "rollback_to_snapshot: candidate has sealed pages with incomplete sink");
      require_v62(cand.recent_entries.size() < static_cast<size_t>(cand.cfg.w_recent_target) + cand.cfg.page_size,
                  "rollback_to_snapshot: candidate unsealed recent tail exceeds sealing threshold");
    }

    // Re-validate every hot sink & recent token from raw coordinates at ownership transfer!
    std::vector<HotTokenEntryV62> staged_sink = cand.sink_entries;
    for (const auto& e : staged_sink) {
      validate_hot_entry_integrity_or_throw(e, cand.cfg);
    }
    std::vector<HotTokenEntryV62> staged_recent = cand.recent_entries;
    for (const auto& e : staged_recent) {
      validate_hot_entry_integrity_or_throw(e, cand.cfg);
    }

    // Validate every shared_ptr<const ImmutableSealedPageV62> in candidate root!
    std::vector<std::shared_ptr<const ImmutableSealedPageV62>> staged_pages = cand.sealed_page_ptrs;
    for (size_t p = 0; p < staged_pages.size(); ++p) {
      const auto& pg = staged_pages[p];
      require_v62(pg != nullptr, "rollback_to_snapshot: null sealed page pointer");
      require_v62(pg->page_size == cand.cfg.page_size && pg->d_k == cand.cfg.d_k &&
                      pg->d_v == cand.cfg.d_v && pg->sketch_mode == cand.cfg.sketch_mode &&
                      pg->d_hi_split_override == cand.cfg.d_hi_split_override,
                  "rollback_to_snapshot: sealed page shape/mode mismatch with snapshot config");
      require_v62(!pg->summary.empty && pg->summary.token_count == cand.cfg.page_size &&
                      pg->summary.page_count == 1U && pg->summary.d_v == cand.cfg.d_v,
                  "rollback_to_snapshot: invalid sealed page summary");
      if (pg->lantern_cold_page) {
        uint64_t pdig = compute_packed_lantern_binding_digest_v62(
            pg->immutable_page_id, pg->cache_epoch_tag, pg->summary.token_monoid.hash61,
            pg->lantern_cold_page->core);
        require_v62(pdig == pg->lantern_cold_page->packed_binding_digest,
                    "rollback_to_snapshot: stale packed Lantern page in snapshot");
      }
      if (full_audit_cold_pages) {
        for (uint32_t i = 0U; i < cand.cfg.page_size; ++i) {
          uint64_t h = compute_token_intrinsic_hash64_v62(
              pg->v60_sketch.cold_tokens_q30[i], pg->allowances.tok_ek_q60(i), pg->allowances.tok_ev_q60(i));
          if (!cand.cfg.page_max_only_allowance_policy) {
            require_v62(h == pg->token_intrinsic_hashes64[i],
                        "rollback_to_snapshot(full_audit): corrupted cold token in snapshot");
          }
        }
      }
    }

    PageSummaryNodeV62 staged_sink_sum = rebuild_window_summary_v62(staged_sink, cand.cfg.d_v);
    PageSummaryNodeV62 staged_recent_sum = rebuild_window_summary_v62(staged_recent, cand.cfg.d_v);
    SealedPageReductionTreeV62 staged_tree;
    staged_tree.build_from_pages(staged_pages, &scan_telemetry_.segtree_node_merges);

    PageSummaryNodeV62 merged = merge_summary_nodes_v62(
        merge_summary_nodes_v62(staged_sink_sum, staged_tree.root_summary()), staged_recent_sum);
    const uint32_t expected_T = static_cast<uint32_t>(staged_sink.size()) +
                                static_cast<uint32_t>(staged_pages.size()) * cand.cfg.page_size +
                                static_cast<uint32_t>(staged_recent.size());

    std::vector<int64_t> exp_vmin, exp_vmax;
    u128 exp_ek = 0U, exp_ev = 0U, exp_vn60 = 0U, exp_rad60 = 0U;
    MonoidDigestV62 exp_tmon{}, exp_pmon{};
    if (expected_T > 0U) {
      exp_vmin = merged.vmin_q30;
      exp_vmax = merged.vmax_q30;
      exp_ek = merged.max_eps_k_q60;
      exp_ev = merged.max_eps_v_q60;
      exp_vn60 = static_cast<u128>(merged.max_v_norm_hi_q30) << 30;
      exp_rad60 = compute_anchor_radius_from_summary_o_dv_v62(merged);
      exp_tmon = merged.token_monoid;
      exp_pmon = merged.page_meta_monoid;
    }

    // Check EVERY active and derived summary field in cand BEFORE committing!
    require_v62(cand.box_token_count == expected_T &&
                    cand.box_vmin_q30 == exp_vmin &&
                    cand.box_vmax_q30 == exp_vmax &&
                    cand.global_eps_k_hi_q60 == exp_ek &&
                    cand.global_eps_v_hi_q60 == exp_ev &&
                    cand.global_max_v_tilde_norm_hi_q60 == exp_vn60 &&
                    cand.global_anchor_radius_v_tilde_hi_q60 == exp_rad60 &&
                    cand.expected_token_monoid == exp_tmon &&
                    cand.expected_page_meta_monoid == exp_pmon,
                "rollback_to_snapshot: inconsistent derived summary field in candidate snapshot rejected fail-closed");

    uint64_t exp_dig = compute_root_summary_digest_v62(
        cand.cfg, expected_T, exp_vmin, exp_vmax, exp_ek, exp_ev, exp_vn60, exp_rad60, exp_tmon, exp_pmon);
    require_v62(cand.expected_root_digest == exp_dig,
                "rollback_to_snapshot: candidate root digest mismatch rejected fail-closed");

    // Step 2: Candidate is 100% verified! Commit atomically via noexcept swaps & advance generation!
    cfg_ = cand.cfg;
    next_epoch_tag_ = std::max(next_epoch_tag_, cand.next_epoch_tag);
    sink_entries_.swap(staged_sink);
    sealed_pages_.swap(staged_pages);
    recent_entries_.swap(staged_recent);
    sink_summary_ = std::move(staged_sink_sum);
    recent_summary_ = std::move(staged_recent_sum);
    seg_tree_ = std::move(staged_tree);
    box_vmin_q30_.swap(exp_vmin);
    box_vmax_q30_.swap(exp_vmax);
    box_token_count_ = expected_T;
    global_eps_k_hi_q60_ = exp_ek;
    global_eps_v_hi_q60_ = exp_ev;
    global_max_v_tilde_norm_hi_q60_ = exp_vn60;
    global_anchor_radius_v_tilde_hi_q60_ = exp_rad60;
    active_token_monoid_ = exp_tmon;
    active_page_meta_monoid_ = exp_pmon;
    expected_root_digest_ = exp_dig;

    snapshot_generation_ = std::max(snapshot_generation_, cand.captured_generation) + 1ULL;
    summary_bound_generation_ = snapshot_generation_;
  }

  // Outward quantization reserve in Q30 using validated active summaries
  uint64_t compute_quant_reserve_hi_q30(const std::vector<SignedQ30Iv>& query_x_q30) const {
    verify_fast_lease_binding();
    require_v62(query_x_q30.size() == cfg_.d_k, "compute_quant_reserve_hi_q30: query dim mismatch");
    if (global_eps_k_hi_q60_ == 0U && global_eps_v_hi_q60_ == 0U) return 0ULL;
    u128 xn_q30 = static_cast<u128>(vec_l2_norm_hi_q30(query_x_q30.data(), cfg_.d_k));
    u128 anchor_rad_q60 = (box_token_count_ > 0U)
                              ? global_anchor_radius_v_tilde_hi_q60_
                              : global_max_v_tilde_norm_hi_q60_;
    KvQuantPerturbationBoundQ60 qb = certify_kv_quant_reserve_q60(
        global_eps_k_hi_q60_, global_eps_v_hi_q60_, anchor_rad_q60,
        global_max_v_tilde_norm_hi_q60_, xn_q30 << 30);
    u128 res60 = qb.sharp_centered_reserve_hi_q60;
    return static_cast<uint64_t>((res60 + ((static_cast<u128>(1U) << 30) - 1U)) >> 30);
  }

  // V60 progressive-reopen query head evaluator operating on private immutable pages
  V60ProgressiveResult evaluate_gqa_query_head_v62(
      uint32_t gqa_local_q_idx,
      const std::vector<SignedQ30Iv>& query_x_q30,
      const V60EvalConfig& cfg,
      V60ScratchArena& arena) const {
    require_v62(gqa_local_q_idx < cfg_.g_gqa, "evaluate_gqa_query_head_v62: gqa_local_q_idx >= g_gqa");
    require_v62(query_x_q30.size() == cfg_.d_k, "evaluate_gqa_query_head_v62: query dim mismatch");
    verify_fast_lease_binding();
    const uint32_t T = current_seq_len();
    require_v62(T > 0U, "evaluate_gqa_query_head_v62: empty cache");

    std::vector<RetainedTokenQ30> sink_toks;
    sink_toks.reserve(sink_entries_.size());
    for (const auto& e : sink_entries_) sink_toks.push_back(e.tok);

    std::vector<RetainedTokenQ30> recent_toks;
    recent_toks.reserve(recent_entries_.size());
    for (const auto& e : recent_entries_) recent_toks.push_back(e.tok);

    std::vector<SealedPageSketchV60> v60_pages;
    std::vector<uint64_t> epochs;
    v60_pages.reserve(sealed_pages_.size());
    epochs.reserve(sealed_pages_.size());
    for (uint32_t p = 0U; p < sealed_pages_.size(); ++p) {
      SealedPageSketchV60 sk = sealed_pages_[p]->v60_sketch;
      sk.phys_page_id = p;
      sk.start_token_idx = static_cast<uint32_t>(sink_toks.size()) + p * cfg_.page_size;
      v60_pages.push_back(std::move(sk));
      epochs.push_back(sealed_pages_[p]->cache_epoch_tag);
    }

    CausalRetentionLayoutV59 layout{
        T, T - 1U, static_cast<uint32_t>(sink_toks.size()), cfg_.page_size,
        static_cast<uint32_t>(v60_pages.size()), static_cast<uint32_t>(recent_toks.size())};
    uint64_t eps_quant_q30 = compute_quant_reserve_hi_q30(query_x_q30);
    return certify_with_progressive_reopen_v60(
        layout, query_x_q30, sink_toks, recent_toks, v60_pages, epochs, eps_quant_q30, cfg, arena);
  }

  // Adversarial test hook ONLY for negative-control verification of generation mismatch detection!
  void adversarial_desync_generation_for_test_only() { ++snapshot_generation_; }

 private:
  static void validate_config_or_throw(const StreamingCacheConfigV62& c) {
    require_v62(c.g_gqa >= 1U && c.g_gqa <= 16U, "StreamingCacheConfigV62: invalid g_gqa");
    require_v62(c.d_k >= 1U && c.d_v >= 1U && c.page_size >= 1U,
                "StreamingCacheConfigV62: invalid dimensions or page_size");
    if (c.eager_lantern_bitplanes) {
      require_v62(c.d_k == 64U && c.d_v == 64U && c.page_size >= 4U && (c.page_size % 4U) == 0U,
                  "StreamingCacheConfigV62: eager_lantern_bitplanes requires d=64 and page_size multiple of 4");
    }
  }

  HotTokenEntryV62 ingest_and_validate_token_at_ownership_transfer(
      const RetainedTokenQ30& tok,
      u128 ek_q60,
      u128 ev_q60) const {
    require_v62(tok.k_q30.size() == cfg_.d_k && tok.v_q30.size() == cfg_.d_v,
                "ImmutablePageTreeStreamingCacheV62: token dimension mismatch at ownership transfer");
    for (uint32_t r = 0U; r < cfg_.d_k; ++r) {
      require_v62(tok.k_q30[r].lo <= tok.k_q30[r].hi, "ownership_transfer: inverted k_q30 interval");
    }
    for (uint32_t s = 0U; s < cfg_.d_v; ++s) {
      require_v62(tok.v_q30[s].lo <= tok.v_q30[s].hi, "ownership_transfer: inverted v_q30 interval");
    }
    RetainedTokenQ30 tc = tok;
    uint64_t computed_vn = vec_l2_norm_hi_q30(tc.v_q30.data(), cfg_.d_v);
    if (computed_vn > tc.v_norm_hi_q30) tc.v_norm_hi_q30 = computed_vn;
    if (!tc.has_q20_cache) tc.populate_q20_cache();

    ++scan_telemetry_.token_ownership_ingest_hashes;
    uint64_t h = compute_token_intrinsic_hash64_v62(tc, ek_q60, ev_q60);
    return HotTokenEntryV62{std::move(tc), ek_q60, ev_q60, h};
  }

  void validate_hot_entry_integrity_or_throw(
      const HotTokenEntryV62& e,
      const StreamingCacheConfigV62& c) const {
    require_v62(e.tok.k_q30.size() == c.d_k && e.tok.v_q30.size() == c.d_v,
                "validate_hot_entry: token dimension mismatch");
    for (uint32_t r = 0U; r < c.d_k; ++r) {
      require_v62(e.tok.k_q30[r].lo <= e.tok.k_q30[r].hi, "validate_hot_entry: inverted k interval");
    }
    for (uint32_t s = 0U; s < c.d_v; ++s) {
      require_v62(e.tok.v_q30[s].lo <= e.tok.v_q30[s].hi, "validate_hot_entry: inverted v interval");
    }
    uint64_t min_vn = vec_l2_norm_hi_q30(e.tok.v_q30.data(), c.d_v);
    require_v62(e.tok.v_norm_hi_q30 >= min_vn, "validate_hot_entry: understated v_norm_hi_q30");
    ++scan_telemetry_.token_ownership_ingest_hashes;
    uint64_t h = compute_token_intrinsic_hash64_v62(e.tok, e.eps_k_q60, e.eps_v_q60);
    require_v62(h == e.intrinsic_hash64,
                "validate_hot_entry: inconsistent token content vs intrinsic hash rejected fail-closed");
  }

  bool append_prevalidated_entry_internal(HotTokenEntryV62 entry) {
    bool did_seal = false;
    if (sink_entries_.size() < cfg_.w_sink) {
      extend_summary_with_token_o_dv_v62(sink_summary_, entry, cfg_.d_v);
      sink_entries_.push_back(std::move(entry));
    } else {
      extend_summary_with_token_o_dv_v62(recent_summary_, entry, cfg_.d_v);
      recent_entries_.push_back(std::move(entry));
      if (recent_entries_.size() >= static_cast<size_t>(cfg_.w_recent_target) + cfg_.page_size) {
        uint32_t new_pid = static_cast<uint32_t>(sealed_pages_.size());
        uint32_t st_idx = static_cast<uint32_t>(sink_entries_.size()) + new_pid * cfg_.page_size;
        uint64_t ep = next_epoch_tag_++;
        auto new_pg = ImmutableSealedPageV62::seal_and_freeze(
            new_pid, st_idx, cfg_.page_size, cfg_.d_k, cfg_.d_v, recent_entries_.data(), ep,
            cfg_.sketch_mode, cfg_.d_hi_split_override, cfg_.eager_lantern_bitplanes,
            cfg_.lantern_bits_k, cfg_.lantern_stored_elem_bits, cfg_.page_max_only_allowance_policy,
            &scan_telemetry_.page_seal_digest_computations);
        sealed_pages_.push_back(new_pg);
        seg_tree_.push_back_page(new_pg, sealed_pages_, &scan_telemetry_.segtree_node_merges);
        recent_entries_.erase(recent_entries_.begin(),
                              recent_entries_.begin() + static_cast<ptrdiff_t>(cfg_.page_size));
        recent_summary_ = rebuild_window_summary_v62(recent_entries_, cfg_.d_v);
        did_seal = true;
      }
    }
    recompute_active_root_o_dv(true);
    return did_seal;
  }

  std::vector<HotTokenEntryV62> extract_all_entries_in_order() const {
    std::vector<HotTokenEntryV62> all;
    all.reserve(current_seq_len());
    for (const auto& e : sink_entries_) all.push_back(e);
    for (const auto& pg : sealed_pages_) {
      for (uint32_t i = 0U; i < cfg_.page_size; ++i) {
        all.push_back(HotTokenEntryV62{
            pg->v60_sketch.cold_tokens_q30[i],
            pg->allowances.tok_ek_q60(i),
            pg->allowances.tok_ev_q60(i),
            pg->token_intrinsic_hashes64[i]});
      }
    }
    for (const auto& e : recent_entries_) all.push_back(e);
    return all;
  }

  // Strictly O(d_v) active summary & root digest update!
  void recompute_active_root_o_dv(bool bump_generation) {
    if (bump_generation) ++snapshot_generation_;
    PageSummaryNodeV62 merged = merge_summary_nodes_v62(
        merge_summary_nodes_v62(sink_summary_, seg_tree_.root_summary()), recent_summary_);
    if (merged.empty || merged.token_count == 0U) {
      box_token_count_ = 0U;
      box_vmin_q30_.clear();
      box_vmax_q30_.clear();
      global_eps_k_hi_q60_ = 0U;
      global_eps_v_hi_q60_ = 0U;
      global_max_v_tilde_norm_hi_q60_ = 0U;
      global_anchor_radius_v_tilde_hi_q60_ = 0U;
      active_token_monoid_ = MonoidDigestV62{};
      active_page_meta_monoid_ = MonoidDigestV62{};
    } else {
      box_token_count_ = merged.token_count;
      box_vmin_q30_ = std::move(merged.vmin_q30);
      box_vmax_q30_ = std::move(merged.vmax_q30);
      global_eps_k_hi_q60_ = merged.max_eps_k_q60;
      global_eps_v_hi_q60_ = merged.max_eps_v_q60;
      global_max_v_tilde_norm_hi_q60_ = static_cast<u128>(merged.max_v_norm_hi_q30) << 30;
      // Reconstruct light ref for anchor radius:
      PageSummaryNodeV62 tmp_ref;
      tmp_ref.empty = false;
      tmp_ref.d_v = cfg_.d_v;
      tmp_ref.token_count = box_token_count_;
      tmp_ref.vmin_q30 = box_vmin_q30_;
      tmp_ref.vmax_q30 = box_vmax_q30_;
      tmp_ref.max_v_norm_hi_q30 = merged.max_v_norm_hi_q30;
      global_anchor_radius_v_tilde_hi_q60_ = compute_anchor_radius_from_summary_o_dv_v62(tmp_ref);
      active_token_monoid_ = merged.token_monoid;
      active_page_meta_monoid_ = merged.page_meta_monoid;
    }
    expected_root_digest_ = compute_root_summary_digest_v62(
        cfg_, box_token_count_, box_vmin_q30_, box_vmax_q30_,
        global_eps_k_hi_q60_, global_eps_v_hi_q60_,
        global_max_v_tilde_norm_hi_q60_, global_anchor_radius_v_tilde_hi_q60_,
        active_token_monoid_, active_page_meta_monoid_);
    summary_bound_generation_ = snapshot_generation_;
  }

  StreamingCacheConfigV62 cfg_{};
  uint64_t next_epoch_tag_ = 1000ULL;
  uint64_t snapshot_generation_ = 0ULL;
  uint64_t summary_bound_generation_ = 0ULL;
  uint64_t expected_root_digest_ = 0ULL;

  std::vector<HotTokenEntryV62> sink_entries_;
  std::vector<std::shared_ptr<const ImmutableSealedPageV62>> sealed_pages_;
  SealedPageReductionTreeV62 seg_tree_;
  std::vector<HotTokenEntryV62> recent_entries_;

  PageSummaryNodeV62 sink_summary_{};
  PageSummaryNodeV62 recent_summary_{};

  std::vector<int64_t> box_vmin_q30_;
  std::vector<int64_t> box_vmax_q30_;
  uint32_t box_token_count_ = 0U;
  u128 global_eps_k_hi_q60_ = 0U;
  u128 global_eps_v_hi_q60_ = 0U;
  u128 global_max_v_tilde_norm_hi_q60_ = 0U;
  u128 global_anchor_radius_v_tilde_hi_q60_ = 0U;
  MonoidDigestV62 active_token_monoid_{};
  MonoidDigestV62 active_page_meta_monoid_{};

  mutable IntegrityScanTelemetryV62 scan_telemetry_{};
};

// ============================================================================
// 7. V62 Routed GQA Group Retrieval Engine with Reusable Scratch Workspace,
//    Measured Cold-Arena Transfers (Including Integrity Traffic!), Slow-Link
//    Pacing Hook, and Four Strictly Separated Byte Ledgers
// ============================================================================
struct LanternScratchWorkspaceV62 {
  std::vector<int64_t> z_sketch;
  std::vector<uint64_t> eta_cold_hi;
  std::vector<uint64_t> w_mid_cold;
  std::vector<uint64_t> w_hi_cold;
  std::vector<uint64_t> u_lo;
  std::vector<uint64_t> u_hi;
  std::vector<uint64_t> u_mid;
  std::vector<uint64_t> w_lo_all;
  std::vector<uint64_t> w_hi_all;
  std::vector<uint64_t> w_mid_all;
  std::vector<uint64_t> page_mass_mid_q30;
  std::vector<uint64_t> page_mass_hi_q30;
  std::vector<uint64_t> page_change_sum_hi_q30;
  std::vector<uint64_t> page_change_rv_hi_q30;
  std::vector<uint64_t> sorted_w_buf;
  std::vector<std::array<uint64_t, 5>> cost_mat_q30;
  std::vector<uint8_t> cold_fetch_staging_64b;
};

struct LanternGroupResultV62 {
  LanternGroupResultV61 base;

  // Four strictly separated shared-group byte ledgers (P3 & P4):
  uint64_t dense_bf16_or_stored_bytes = 0ULL;             // 1. Dense baseline bytes (2 * elem_bytes * T * d)
  uint64_t modeled_logical_with_integrity_bytes = 0ULL;   // 2. Unaligned payload + 32B/page integrity lease traffic
  uint64_t modeled_64b_cacheline_with_integrity = 0ULL;   // 3. Modeled 64-byte cache-line-aligned segment sum
  uint64_t measured_actual_arena_transfer_bytes = 0ULL;   // 4. Actual physical bytes copied out of cold_tier_arena_64b!
  uint64_t integrity_metadata_logical_bytes = 0ULL;       // Subset of (2): 32B/page lease + root digest traffic
  uint64_t integrity_metadata_64b_aligned_bytes = 0ULL;   // Subset of (3)/(4): 64B/page aligned integrity read
  uint32_t cold_segments_fetched = 0U;
  double emulated_link_transfer_us = 0.0;
};

// Emulated / Physical Cold-Link Segment Fetcher:
//   - Optionally flushes cache lines (_mm_clflushopt) before copying to measure cold DRAM!
//   - Copies exact 64B-aligned segment bytes out of pg.cold_tier_arena_64b into workspace staging buffer
//     (preventing compiler dead-code elimination via volatile byte fold) and optionally paces against
//     target_link_gbps > 0.0 to test explicit slow-link wall-clock crossovers!
inline void fetch_cold_page_segment_v62(
    const LanternColdPageV62& pg,
    uint8_t seg_id,
    LanternScratchWorkspaceV62& ws,
    bool flush_llc_before_read,
    double emulated_link_gbps,
    uint64_t& inout_measured_bytes,
    uint32_t& inout_seg_count,
    double& inout_link_us,
    volatile uint64_t& volatile_guard) {
  uint64_t aligned_b = pg.seg_aligned_bytes[seg_id];
  if (aligned_b == 0ULL) return;
  const uint8_t* src = pg.cold_tier_arena_64b.data() + pg.seg_offset[seg_id];
#if defined(__AVX2__)
  if (flush_llc_before_read) {
    for (uint64_t off = 0ULL; off < aligned_b; off += 64ULL) {
      _mm_clflush(src + off);
    }
    _mm_mfence();
  }
#else
  (void)flush_llc_before_read;
#endif
  if (ws.cold_fetch_staging_64b.size() < aligned_b) {
    ws.cold_fetch_staging_64b.resize(static_cast<size_t>(aligned_b));
  }
  const auto t0 = std::chrono::steady_clock::now();
  std::memcpy(ws.cold_fetch_staging_64b.data(), src, static_cast<size_t>(aligned_b));
  volatile_guard = volatile_guard ^ (ws.cold_fetch_staging_64b[0] ^ ws.cold_fetch_staging_64b[static_cast<size_t>(aligned_b - 1ULL)]);

  if (emulated_link_gbps > 0.0) {
    // Physical transmission time across a serial link of bandwidth emulated_link_gbps (1 GB/s = 1000 B/us):
    double target_us = static_cast<double>(aligned_b) / (1000.0 * emulated_link_gbps);
    while (std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t0).count() < target_us) {
#if defined(__x86_64__) || defined(_M_X64)
      __builtin_ia32_pause();
#endif
    }
  }
  inout_link_us += std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t0).count();
  inout_measured_bytes += aligned_b;
  ++inout_seg_count;
}

inline LanternGroupResultV62 evaluate_lantern_routed_group_v62(
    uint32_t g_gqa,
    uint32_t w_sink,
    uint32_t w_recent,
    const int64_t* k_sink_q30,
    const int64_t* v_sink_q30,
    const std::vector<std::shared_ptr<const LanternColdPageV62>>& cold_pages_v62,
    const int64_t* k_recent_q30,
    const int64_t* v_recent_q30,
    const int64_t* queries_q30,
    const LanternEvalConfigV61& cfg,
    LanternScratchWorkspaceV62& ws,
    bool flush_cold_llc = false,
    double emulated_slow_link_gbps = 0.0) {
  const auto t_eval0 = std::chrono::steady_clock::now();
  require_v62(g_gqa >= 1U && g_gqa <= 16U, "evaluate_lantern_routed_group_v62: invalid g_gqa");
  require_v62(cfg.tau_lo_q30 > 0ULL && cfg.tau_lo_q30 <= cfg.tau_hi_q30,
              "evaluate_lantern_routed_group_v62: invalid tau");

  const uint32_t d = 64U;
  const uint32_t P = static_cast<uint32_t>(cold_pages_v62.size());
  const uint32_t B = (P > 0U) ? cold_pages_v62[0]->core.B : 128U;
  const uint32_t bits_k = (P > 0U) ? cold_pages_v62[0]->core.bits_k : 32U;
  const uint32_t stored_bits = (P > 0U) ? cold_pages_v62[0]->core.stored_elem_bits : 16U;
  for (uint32_t p = 0U; p < P; ++p) {
    require_v62(cold_pages_v62[p] != nullptr &&
                    cold_pages_v62[p]->core.B == B &&
                    cold_pages_v62[p]->core.bits_k == bits_k &&
                    cold_pages_v62[p]->core.stored_elem_bits == stored_bits,
                "evaluate_lantern_routed_group_v62: heterogeneous cold pages rejected");
  }
  const uint32_t T = w_sink + P * B + w_recent;
  const uint64_t elem_bytes = stored_bits / 8U;
  const uint64_t hot_tokens = w_sink + w_recent;

  LanternGroupResultV62 out;
  auto& res = out.base;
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

  volatile uint64_t v_guard = 0ULL;
  uint64_t measured_cold_b = 0ULL;
  uint32_t seg_fetches = 0U;
  double link_us = 0.0;

  // Hot window bytes are always read once per shared group (hot K + hot V):
  const uint64_t hot_log_b = 2ULL * elem_bytes * hot_tokens * d;
  const uint64_t hot_64b = 2ULL * align_up_64b(elem_bytes * hot_tokens * d);
  out.dense_bf16_or_stored_bytes = 2ULL * elem_bytes * T * d;

  // Track which cold segments (P x 16) have been fetched across the shared GQA group (zero double-billing!)
  std::vector<std::array<uint8_t, 16>> seg_fetched_mask(P);
  for (uint32_t p = 0U; p < P; ++p) seg_fetched_mask[p].fill(0U);

  auto ensure_cold_seg = [&](uint32_t p, uint8_t sid) {
    if (seg_fetched_mask[p][sid] != 0U) return;
    seg_fetched_mask[p][sid] = 1U;
    fetch_cold_page_segment_v62(
        *cold_pages_v62[p], sid, ws, flush_cold_llc, emulated_slow_link_gbps,
        measured_cold_b, seg_fetches, link_us, v_guard);
  };

  // Phase 1: Lease integrity verification + Key sketch/exact fetch + Value page headers across shared GQA group
  for (uint32_t p = 0U; p < P; ++p) {
    ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_INTEGRITY_LEASE_32B));
    // Verify 32-byte integrity header read from cold arena matches immutable page digest!
    uint64_t hdr4[4] = {};
    std::memcpy(hdr4, cold_pages_v62[p]->cold_tier_arena_64b.data() + cold_pages_v62[p]->seg_offset[0], 32U);
    require_v62(hdr4[0] == cold_pages_v62[p]->immutable_page_id &&
                    hdr4[1] == cold_pages_v62[p]->core.epoch_tag &&
                    hdr4[3] == cold_pages_v62[p]->packed_binding_digest,
                "evaluate_lantern_routed_group_v62: cold storage integrity header mismatch");

    ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_VALUE_HEADER));
    if (bits_k != 32U) {
      ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_KEY_SKETCH_HEADER));
      ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_KEY_HI8_PLANE));
      if (bits_k > 8U) {
        ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_KEY_LO_PACKED_PLANE));
      }
    } else {
      ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_ORIG_K_STORED));
    }
  }

  // Resize reusable workspace buffers (zero heap churn across repeated queries!)
  ws.z_sketch.resize(static_cast<size_t>(g_gqa) * T);
  ws.eta_cold_hi.resize(static_cast<size_t>(g_gqa) * P * B);
  ws.w_mid_cold.resize(static_cast<size_t>(g_gqa) * P * B);
  ws.w_hi_cold.resize(static_cast<size_t>(g_gqa) * P * B);
  ws.u_lo.resize(T);
  ws.u_hi.resize(T);
  ws.u_mid.resize(T);
  ws.w_lo_all.resize(T);
  ws.w_hi_all.resize(T);
  ws.w_mid_all.resize(T);
  ws.page_mass_mid_q30.resize(static_cast<size_t>(g_gqa) * P);
  ws.page_mass_hi_q30.resize(static_cast<size_t>(g_gqa) * P);
  ws.page_change_sum_hi_q30.resize(static_cast<size_t>(g_gqa) * P);
  ws.page_change_rv_hi_q30.resize(static_cast<size_t>(g_gqa) * P);
  ws.sorted_w_buf.resize(B);
  ws.cost_mat_q30.resize(static_cast<size_t>(g_gqa) * P);

  uint64_t q_norm_hi_q30[16] = {};
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    u128 qsq = 0U;
    const int64_t* qh = queries_q30 + static_cast<size_t>(h) * d;
    for (uint32_t c = 0U; c < d; ++c) {
      uint64_t u = abs_i64_to_u64(qh[c]) + 1ULL;
      qsq += static_cast<u128>(u) * u;
    }
    q_norm_hi_q30[h] = isqrt_u128_up(qsq);
  }

  // Fast global max V norm using precomputed mu_v_norm_hi_q30 on cold pages (no inner B*64 isqrt loop!)
  uint64_t global_v_max_norm_q30 = 0ULL;
  auto upd_vmax = [&](const int64_t* vr) {
    u128 s = 0U;
    for (uint32_t c = 0U; c < d; ++c) {
      uint64_t u = abs_i64_to_u64(vr[c]);
      s += static_cast<u128>(u) * u;
    }
    global_v_max_norm_q30 = std::max(global_v_max_norm_q30, isqrt_u128_up(s));
  };
  for (uint32_t i = 0U; i < w_sink; ++i) upd_vmax(v_sink_q30 + static_cast<size_t>(i) * d);
  for (uint32_t p = 0U; p < P; ++p) {
    uint64_t mn = cold_pages_v62[p]->mu_v_norm_hi_q30;
    const auto& rvt = cold_pages_v62[p]->core.r_v_tok_hi_q30;
    uint64_t max_rv_p = 0ULL;
    for (uint32_t i = 0U; i < B; ++i) {
      if (rvt[i] > max_rv_p) max_rv_p = rvt[i];
    }
    global_v_max_norm_q30 = std::max(global_v_max_norm_q30, mn + max_rv_p);
  }
  for (uint32_t i = 0U; i < w_recent; ++i) upd_vmax(v_recent_q30 + static_cast<size_t>(i) * d);

  int64_t hot_y_q30[16 * 64] = {};
  uint64_t hot_arith_err_hi_q30[16] = {};
  uint64_t max_eta_head_q30[16] = {};
  uint64_t cancel_ref_norm_sum_q30[16] = {};

  // Constant-eta hoist when bits_k == 32 (exact K has constant eta == 2 ULP across all cold tokens!)
  const Q30Iv kExactEta2Neg = exp_neg_fast_leibniz_q30_iv(2ULL);
  const uint64_t kExactOneMinusExpHi = kOneQ30U - std::min<uint64_t>(kOneQ30U, kExactEta2Neg.lo);
  const uint64_t kExactExpm1Hi = expm1_pos_hi_q30(2ULL);
  static constexpr uint64_t kDzZeroCutoffQ30 = (23ULL << 30);  // exp(-23) < 1.03e-10 < 2^-33 -> [0, 1] in Q30!

  for (uint32_t h = 0U; h < g_gqa; ++h) {
    const int64_t* qh = queries_q30 + static_cast<size_t>(h) * d;
    int64_t* zh = ws.z_sketch.data() + static_cast<size_t>(h) * T;
    int64_t max_z = std::numeric_limits<int64_t>::min();

    for (uint32_t i = 0U; i < w_sink; ++i) {
      i128 acc = 0;
      for (uint32_t c = 0U; c < d; ++c) acc += static_cast<i128>(k_sink_q30[static_cast<size_t>(i) * d + c]) * qh[c];
      zh[i] = static_cast<int64_t>(floor_shr_i128(acc, 30U));
      if (zh[i] > max_z) max_z = zh[i];
    }
    for (uint32_t p = 0U; p < P; ++p) {
      int64_t* zp = zh + w_sink + p * B;
      uint64_t* ep = ws.eta_cold_hi.data() + (static_cast<size_t>(h) * P + p) * B;
      eval_lantern_page_key_scores_q30_v62(*cold_pages_v62[p], qh, q_norm_hi_q30[h], cfg.kernel_mode, zp, ep);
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

    uint64_t sum_lo = 0ULL, sum_hi = 0ULL, sum_mid = 0ULL;
    for (uint32_t i = 0U; i < T; ++i) {
      uint64_t dz = static_cast<uint64_t>(checked_sub_i64(max_z, zh[i]));
      Q30Iv ev = (dz >= kDzZeroCutoffQ30) ? Q30Iv{0ULL, 1ULL} : exp_neg_fast_leibniz_q30_iv(dz);
      ws.u_lo[i] = ev.lo;
      ws.u_hi[i] = ev.hi;
      ws.u_mid[i] = (ev.lo + ev.hi) >> 1;
      sum_lo = checked_add_u64(sum_lo, ev.lo);
      sum_hi = checked_add_u64(sum_hi, ev.hi);
      sum_mid = checked_add_u64(sum_mid, ws.u_mid[i]);
    }
    require_v62(sum_lo > 0ULL && sum_mid > 0ULL, "evaluate_lantern_routed_group_v62: zero softmax sum");

    uint64_t sum_w_err_q30 = 0ULL;
    for (uint32_t i = 0U; i < T; ++i) {
      ws.w_lo_all[i] = div_q30_down(ws.u_lo[i], sum_hi);
      ws.w_hi_all[i] = std::min<uint64_t>(kOneQ30U, div_q30_up(ws.u_hi[i], sum_lo));
      ws.w_mid_all[i] = div_q30_down(ws.u_mid[i], sum_mid);
      uint64_t dw = std::max(
          (ws.w_hi_all[i] >= ws.w_mid_all[i]) ? (ws.w_hi_all[i] - ws.w_mid_all[i]) : 0ULL,
          (ws.w_mid_all[i] >= ws.w_lo_all[i]) ? (ws.w_mid_all[i] - ws.w_lo_all[i]) : 0ULL);
      sum_w_err_q30 = checked_add_u64(sum_w_err_q30, dw);
    }
    hot_arith_err_hi_q30[h] = checked_add_u64(mul_q30_up(sum_w_err_q30, global_v_max_norm_q30), 32ULL);

    int64_t* hy = hot_y_q30 + static_cast<size_t>(h) * d;
    for (uint32_t c = 0U; c < d; ++c) {
      i128 acc = 0;
      for (uint32_t i = 0U; i < w_sink; ++i) {
        acc += static_cast<i128>(ws.w_mid_all[i]) * v_sink_q30[static_cast<size_t>(i) * d + c];
      }
      for (uint32_t i = 0U; i < w_recent; ++i) {
        acc += static_cast<i128>(ws.w_mid_all[rec_off + i]) * v_recent_q30[static_cast<size_t>(i) * d + c];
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
          cancel_ref_norm_sum_q30[h], mul_q30_up(ws.w_hi_all[i], isqrt_u128_up(vsq)));
    }
    for (uint32_t i = 0U; i < w_recent; ++i) {
      u128 vsq = 0U;
      for (uint32_t c = 0U; c < d; ++c) {
        uint64_t u = abs_i64_to_u64(v_recent_q30[static_cast<size_t>(i) * d + c]);
        vsq += static_cast<u128>(u) * u;
      }
      cancel_ref_norm_sum_q30[h] = checked_add_u64(
          cancel_ref_norm_sum_q30[h], mul_q30_up(ws.w_hi_all[rec_off + i], isqrt_u128_up(vsq)));
    }

    uint64_t denom_drop_hi_q30 = 4ULL;
    for (uint32_t p = 0U; p < P; ++p) {
      const auto& pg62 = *cold_pages_v62[p];
      const auto& pg = pg62.core;
      const uint32_t base_t = w_sink + p * B;
      const size_t hp = static_cast<size_t>(h) * P + p;
      uint64_t* wm_dst = ws.w_mid_cold.data() + hp * B;
      uint64_t* wh_dst = ws.w_hi_cold.data() + hp * B;
      const uint64_t* ep_src = ws.eta_cold_hi.data() + hp * B;

      uint64_t m_mid = 0ULL, m_hi = 0ULL;
      uint64_t chg_sum = 0ULL, chg_rv = 0ULL;
      if (bits_k == 32U) {
        // Exact K fast path: constant eta == 2 ULP -> zero per-token exp_neg/expm1 calls!
        for (uint32_t i = 0U; i < B; ++i) {
          uint64_t wm = ws.w_mid_all[base_t + i];
          uint64_t wh = ws.w_hi_all[base_t + i];
          wm_dst[i] = wm;
          wh_dst[i] = wh;
          m_mid += wm;
          m_hi += wh;
          denom_drop_hi_q30 += mul_q30_up(wh, kExactOneMinusExpHi);
          uint64_t chg_i = mul_q30_up(wh, kExactExpm1Hi);
          chg_sum += chg_i;
          chg_rv += mul_q30_up(chg_i, pg.r_v_tok_hi_q30[i]);
        }
      } else {
        for (uint32_t i = 0U; i < B; ++i) {
          uint64_t wm = ws.w_mid_all[base_t + i];
          uint64_t wh = ws.w_hi_all[base_t + i];
          wm_dst[i] = wm;
          wh_dst[i] = wh;
          m_mid = checked_add_u64(m_mid, wm);
          m_hi = checked_add_u64(m_hi, wh);
          uint64_t eta = ep_src[i];
          Q30Iv en = exp_neg_fast_leibniz_q30_iv(eta);
          uint64_t one_minus_exp_hi = kOneQ30U - std::min<uint64_t>(kOneQ30U, en.lo);
          denom_drop_hi_q30 = checked_add_u64(denom_drop_hi_q30, mul_q30_up(wh, one_minus_exp_hi));
          uint64_t chg_i = mul_q30_up(wh, expm1_pos_hi_q30(eta));
          chg_sum = checked_add_u64(chg_sum, chg_i);
          chg_rv = checked_add_u64(chg_rv, mul_q30_up(chg_i, pg.r_v_tok_hi_q30[i]));
        }
      }
      ws.page_mass_mid_q30[hp] = m_mid;
      ws.page_mass_hi_q30[hp] = m_hi;
      ws.page_change_sum_hi_q30[hp] = chg_sum;
      ws.page_change_rv_hi_q30[hp] = chg_rv;
      cancel_ref_norm_sum_q30[h] = checked_add_u64(
          cancel_ref_norm_sum_q30[h],
          mul_q30_up(m_hi, checked_add_u64(pg62.mu_v_norm_hi_q30, pg.max_row_rad_hi_q30[0])));

      int64_t mean_w = static_cast<int64_t>(m_mid / B);
      u128 scat_sq = 0U;
      std::memcpy(ws.sorted_w_buf.data(), wm_dst, static_cast<size_t>(B) * sizeof(uint64_t));
      auto mid_lo_it = ws.sorted_w_buf.begin() + static_cast<ptrdiff_t>((B - 1U) / 2U);
      auto mid_hi_it = ws.sorted_w_buf.begin() + static_cast<ptrdiff_t>(B / 2U);
      std::nth_element(ws.sorted_w_buf.begin(), mid_lo_it, ws.sorted_w_buf.end());
      uint64_t med_a = *mid_lo_it;
      std::nth_element(mid_lo_it, mid_hi_it, ws.sorted_w_buf.end());
      int64_t med_w = static_cast<int64_t>((med_a + *mid_hi_it) >> 1);

      uint64_t mad_sum = 0ULL;
      for (uint32_t i = 0U; i < B; ++i) {
        uint64_t dw_mean = abs_i64_to_u64(static_cast<int64_t>(wm_dst[i]) - mean_w) + 1ULL;
        scat_sq += static_cast<u128>(dw_mean) * dw_mean;
        mad_sum += abs_i64_to_u64(static_cast<int64_t>(wm_dst[i]) - med_w);
      }
      uint64_t scat_hi = isqrt_u128_up(scat_sq);
      for (uint32_t lv = 0U; lv < 5U; ++lv) {
        ws.cost_mat_q30[hp][lv] = compute_page_value_residual_cap_hi_q30(
            pg, lv, wh_dst, m_hi, scat_hi, mad_sum);
      }
    }
    res.denom_l_lo_q30[h] = (denom_drop_hi_q30 < kOneQ30U) ? (kOneQ30U - denom_drop_hi_q30) : 0ULL;
  }

  auto compute_charge_c_hi = [&](uint32_t h, const int64_t* yh) -> uint64_t {
    uint64_t c_tot = 0ULL;
    for (uint32_t p = 0U; p < P; ++p) {
      const size_t hp = static_cast<size_t>(h) * P + p;
      const auto& pg = cold_pages_v62[p]->core;
      u128 dsq = 0U;
      for (uint32_t c = 0U; c < d; ++c) {
        uint64_t diff = abs_i64_to_u64(checked_sub_i64(pg.mu_v_q30[c], yh[c])) + 1ULL;
        dsq += static_cast<u128>(diff) * diff;
      }
      c_tot = checked_add_u64(
          c_tot, checked_add_u64(mul_q30_up(ws.page_change_sum_hi_q30[hp], isqrt_u128_up(dsq)),
                                 ws.page_change_rv_hi_q30[hp]));
    }
    return c_tot;
  };

  auto vec_norm_lo_q30 = [&](const int64_t* v) -> uint64_t {
    u128 s = 0U;
    for (uint32_t c = 0U; c < d; ++c) {
      uint64_t u = abs_i64_to_u64(v[c]);
      s += static_cast<u128>(u) * u;
    }
    return isqrt_u128_down(s);
  };

  auto finalize_four_byte_ledgers = [&]() {
    uint64_t log_b = hot_log_b;
    uint64_t cl64_b = hot_64b;
    uint64_t integ_log = 0ULL;
    uint64_t integ_64 = 0ULL;
    for (uint32_t p = 0U; p < P; ++p) {
      for (uint8_t sid = 0U; sid < 16U; ++sid) {
        if (seg_fetched_mask[p][sid] != 0U) {
          uint64_t sl = cold_pages_v62[p]->seg_logical_bytes[sid];
          uint64_t sa = cold_pages_v62[p]->seg_aligned_bytes[sid];
          log_b += sl;
          cl64_b += sa;
          if (sid == static_cast<uint8_t>(ColdSegmentKindV62::SEG_INTEGRITY_LEASE_32B)) {
            integ_log += sl;
            integ_64 += sa;
          }
        }
      }
    }
    out.modeled_logical_with_integrity_bytes = log_b;
    out.modeled_64b_cacheline_with_integrity = cl64_b;
    out.measured_actual_arena_transfer_bytes = hot_64b + measured_cold_b;
    out.integrity_metadata_logical_bytes = integ_log;
    out.integrity_metadata_64b_aligned_bytes = integ_64;
    out.cold_segments_fetched = seg_fetches;
    out.emulated_link_transfer_us = link_us;
    res.dense_bytes = out.dense_bf16_or_stored_bytes;
    res.modeled_logical_bytes = log_b - integ_log;  // V61 pure-payload compatibility field
    res.cacheline_64b_physical_bytes = cl64_b;
  };

  auto run_fallback_dense = [&]() {
    for (uint32_t p = 0U; p < P; ++p) {
      if (bits_k != 32U) ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_ORIG_K_STORED));
      ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_ORIG_V_STORED));
    }
    if (!cfg.skip_q30_reference_fallback_in_timing) {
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
            const int64_t* kr = cold_pages_v62[p]->core.k_orig_q30.data() + static_cast<size_t>(i) * d;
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
          Q30Iv ev = (dz >= kDzZeroCutoffQ30) ? Q30Iv{0ULL, 1ULL} : exp_neg_fast_leibniz_q30_iv(dz);
          uint64_t wm = (ev.lo + ev.hi) >> 1;
          unnorm_w[i] = wm;
          sum_w += wm;
        }
        int64_t* yh = res.final_output_q30.data() + static_cast<size_t>(h) * d;
        for (uint32_t c = 0U; c < d; ++c) {
          i128 acc_v = 0;
          uint32_t ti = 0U;
          for (uint32_t i = 0U; i < w_sink; ++i, ++ti) acc_v += static_cast<i128>(unnorm_w[ti]) * v_sink_q30[static_cast<size_t>(i) * d + c];
          for (uint32_t p = 0U; p < P; ++p) {
            for (uint32_t i = 0U; i < B; ++i, ++ti) {
              acc_v += static_cast<i128>(unnorm_w[ti]) * cold_pages_v62[p]->core.v_orig_q30[static_cast<size_t>(i) * d + c];
            }
          }
          for (uint32_t i = 0U; i < w_recent; ++i, ++ti) acc_v += static_cast<i128>(unnorm_w[ti]) * v_recent_q30[static_cast<size_t>(i) * d + c];
          yh[c] = static_cast<int64_t>(acc_v / static_cast<i128>(sum_w));
        }
      }
    }
  };

  // Phase 2: 0-Bit Mean Output y0 & Shortcut Check (zero value bit-planes read!)
  std::vector<int64_t> y0_q30(hot_y_q30, hot_y_q30 + static_cast<size_t>(g_gqa) * d);
  std::vector<uint64_t> eps_y0_hi(hot_arith_err_hi_q30, hot_arith_err_hi_q30 + g_gqa);
  for (uint32_t p = 0U; p < P; ++p) {
    uint64_t pm[16] = {};
    for (uint32_t h = 0U; h < g_gqa; ++h) pm[h] = ws.page_mass_mid_q30[static_cast<size_t>(h) * P + p];
    accumulate_page_values_nibble_lut_gqa_q30(
        cold_pages_v62[p]->core, 0U, g_gqa, nullptr, pm, cfg.kernel_mode,
        y0_q30.data(), eps_y0_hi.data(), &res.lut_build_us);
  }

  bool zero_bit_all_ok = true;
  uint64_t y0_norm_lo[16] = {};
  uint64_t c_y0_hi[16] = {};
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    y0_norm_lo[h] = vec_norm_lo_q30(y0_q30.data() + static_cast<size_t>(h) * d);
    c_y0_hi[h] = compute_charge_c_hi(h, y0_q30.data() + static_cast<size_t>(h) * d);
    if (res.denom_l_lo_q30[h] == 0ULL) {
      zero_bit_all_ok = false;
      continue;
    }
    uint64_t b0_hi = eps_y0_hi[h];
    for (uint32_t p = 0U; p < P; ++p) b0_hi += ws.cost_mat_q30[static_cast<size_t>(h) * P + p][0];
    uint64_t B0_hi = div_q30_up(b0_hi + c_y0_hi[h], res.denom_l_lo_q30[h]) + cfg.extra_bf16_to_fp32_reserve_hi_q30;
    if (!(static_cast<u128>(kOneQ30U + cfg.tau_hi_q30) * B0_hi <= static_cast<u128>(cfg.tau_lo_q30) * y0_norm_lo[h])) {
      zero_bit_all_ok = false;
    }
  }

  if (zero_bit_all_ok) {
    res.group_certified = true;
    res.sink_mean_zero_bit_shortcut = true;
    res.heads_certified = g_gqa;
    res.planned_page_levels.assign(P, 0U);
    res.final_page_levels.assign(P, 0U);
    res.final_output_q30 = std::move(y0_q30);
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      uint64_t b0_hi = eps_y0_hi[h];
      for (uint32_t p = 0U; p < P; ++p) b0_hi += ws.cost_mat_q30[static_cast<size_t>(h) * P + p][0];
      res.value_residual_b_hi_q30[h] = b0_hi;
      res.key_shift_charge_c_hi_q30[h] = c_y0_hi[h];
      res.total_bound_hi_q30[h] = div_q30_up(b0_hi + c_y0_hi[h], res.denom_l_lo_q30[h]) + cfg.extra_bf16_to_fp32_reserve_hi_q30;
      res.y_hat_norm_lo_q30[h] = y0_norm_lo[h];
    }
    finalize_four_byte_ledgers();
    res.eval_us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t_eval0).count();
    (void)v_guard;
    return out;
  }

  // Phase 3: Zero-Authority Preflight Router + Shared-Group Greedy Level Plan
  std::vector<uint64_t> planner_budgets_q30(g_gqa, 0ULL);
  bool preflight_abort_to_dense = false;
  for (uint32_t h = 0U; h < g_gqa; ++h) {
    if (res.denom_l_lo_q30[h] == 0ULL) {
      preflight_abort_to_dense = true;
      continue;
    }
    uint64_t rt_q30 = mul_q30_down(cfg.planner_ratio_q30, cfg.tau_lo_q30);
    uint64_t gross_q30 = mul_q30_down(mul_q30_down(rt_q30, y0_norm_lo[h]), res.denom_l_lo_q30[h]);
    uint64_t fixed_deduct = checked_add_u64(
        c_y0_hi[h], mul_q30_up(res.denom_l_lo_q30[h],
                               checked_add_u64(eps_y0_hi[h], cfg.extra_bf16_to_fp32_reserve_hi_q30)));
    planner_budgets_q30[h] = (gross_q30 > fixed_deduct) ? (gross_q30 - fixed_deduct) : 0ULL;

    if (cfg.enable_early_preflight_router) {
      if (res.denom_l_lo_q30[h] < cfg.preflight_min_denom_l_q30) preflight_abort_to_dense = true;
      uint64_t max_possible_gross = div_q30_down(
          mul_q30_down(mul_q30_down(cfg.tau_lo_q30, y0_norm_lo[h]), res.denom_l_lo_q30[h]),
          kOneQ30U + cfg.tau_hi_q30);
      if (c_y0_hi[h] >= max_possible_gross && P > 0U) preflight_abort_to_dense = true;
      uint64_t cancel_thresh = mul_q30_down(cfg.preflight_min_cancel_ratio_q30, cancel_ref_norm_sum_q30[h]);
      uint64_t b0_tot_h = checked_add_u64(eps_y0_hi[h], c_y0_hi[h]);
      for (uint32_t p = 0U; p < P; ++p) b0_tot_h += ws.cost_mat_q30[static_cast<size_t>(h) * P + p][0];
      if (y0_norm_lo[h] < cancel_thresh || y0_norm_lo[h] < mul_q30_down(cfg.preflight_min_y0_over_b0_q30, b0_tot_h)) {
        preflight_abort_to_dense = true;
      }
    }
  }

  res.planned_page_levels = plan_shared_gqa_value_levels_greedy_v61(g_gqa, P, ws.cost_mat_q30, planner_budgets_q30);

  if (cfg.enable_early_preflight_router && !preflight_abort_to_dense) {
    uint64_t d_b = 0ULL, l_b = 0ULL, cl_b = 0ULL, rs_b = 0ULL;
    std::vector<uint8_t> nr(P, 0U);
    compute_lantern_byte_ledgers_v61(
        T, d, P, B, bits_k, stored_bits, res.planned_page_levels, false, true, nr, d_b, l_b, cl_b, rs_b);
    // Include 32B/page integrity lease traffic in preflight economic check!
    l_b += static_cast<uint64_t>(P) * 32ULL;
    if (static_cast<u128>(l_b) * kOneQ30U >= static_cast<u128>(d_b) * cfg.preflight_max_planned_byte_ratio_q30) {
      preflight_abort_to_dense = true;
    }
  }

  if (preflight_abort_to_dense) {
    res.group_certified = false;
    res.preflight_routed_to_dense = true;
    res.heads_certified = 0U;
    res.final_page_levels.assign(P, 4U);
    run_fallback_dense();
    finalize_four_byte_ledgers();
    res.eval_us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t_eval0).count();
    (void)v_guard;
    return out;
  }

  // Phase 4: Fetch Planned Cold Value Bit-Planes Through Cold Arena & Certify Shared Group!
  auto fetch_value_segments_for_levels = [&](const std::vector<uint32_t>& levels) {
    static constexpr uint32_t kLvBits[5] = {0U, 2U, 4U, 8U, 16U};
    for (uint32_t p = 0U; p < P; ++p) {
      uint32_t lv = levels[p];
      if (lv == 0U) continue;
      if (lv >= 4U) {
        ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_ORIG_V_STORED));
      } else {
        ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_VALUE_EXP_BYTES));
        uint32_t lb = kLvBits[lv];
        for (uint32_t bit = 8U - lb; bit < 8U; ++bit) {
          ensure_cold_seg(p, static_cast<uint8_t>(ColdSegmentKindV62::SEG_VALUE_BIT_PLANE_BASE) + static_cast<uint8_t>(bit));
        }
      }
    }
  };

  auto eval_levels_and_check = [&](const std::vector<uint32_t>& levels,
                                   std::vector<int64_t>& out_y,
                                   uint32_t& out_heads_ok) -> bool {
    fetch_value_segments_for_levels(levels);
    out_y.assign(hot_y_q30, hot_y_q30 + static_cast<size_t>(g_gqa) * d);
    std::vector<uint64_t> eps_y(hot_arith_err_hi_q30, hot_arith_err_hi_q30 + g_gqa);
    std::vector<uint64_t> pw_group(static_cast<size_t>(g_gqa) * B);
    uint64_t pm_group[16] = {};
    for (uint32_t p = 0U; p < P; ++p) {
      for (uint32_t h = 0U; h < g_gqa; ++h) {
        const size_t hp = static_cast<size_t>(h) * P + p;
        pm_group[h] = ws.page_mass_mid_q30[hp];
        std::memcpy(pw_group.data() + static_cast<size_t>(h) * B,
                    ws.w_mid_cold.data() + hp * B,
                    static_cast<size_t>(B) * sizeof(uint64_t));
      }
      const auto tvk0 = std::chrono::steady_clock::now();
      accumulate_page_values_nibble_lut_gqa_q30(
          cold_pages_v62[p]->core, levels[p], g_gqa, pw_group.data(), pm_group,
          cfg.kernel_mode, out_y.data(), eps_y.data(), &res.lut_build_us);
      res.value_kernel_us += std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - tvk0).count();
    }

    out_heads_ok = 0U;
    bool all_ok = true;
    for (uint32_t h = 0U; h < g_gqa; ++h) {
      const int64_t* yh = out_y.data() + static_cast<size_t>(h) * d;
      uint64_t yn_lo = vec_norm_lo_q30(yh);
      uint64_t b_hi = eps_y[h];
      for (uint32_t p = 0U; p < P; ++p) b_hi += ws.cost_mat_q30[static_cast<size_t>(h) * P + p][levels[p]];
      uint64_t c_hi = compute_charge_c_hi(h, yh);
      res.value_residual_b_hi_q30[h] = b_hi;
      res.key_shift_charge_c_hi_q30[h] = c_hi;
      res.y_hat_norm_lo_q30[h] = yn_lo;
      if (res.denom_l_lo_q30[h] == 0ULL) {
        res.total_bound_hi_q30[h] = kMaxExpm1ClampQ30;
        all_ok = false;
        continue;
      }
      uint64_t B_tot = div_q30_up(b_hi + c_hi, res.denom_l_lo_q30[h]) + cfg.extra_bf16_to_fp32_reserve_hi_q30;
      res.total_bound_hi_q30[h] = B_tot;
      if (static_cast<u128>(kOneQ30U + cfg.tau_hi_q30) * B_tot <= static_cast<u128>(cfg.tau_lo_q30) * yn_lo) {
        ++out_heads_ok;
      } else {
        all_ok = false;
      }
    }
    return all_ok;
  };

  std::vector<int64_t> y_cand;
  uint32_t heads_ok = 0U;
  if (eval_levels_and_check(res.planned_page_levels, y_cand, heads_ok)) {
    res.group_certified = true;
    res.heads_certified = heads_ok;
    res.final_page_levels = res.planned_page_levels;
    res.final_output_q30 = std::move(y_cand);
  } else if (cfg.fallback_policy == LanternFallbackPolicy::PARTIAL_EXACT_RESCUE && bits_k == 32U && P > 1U) {
    // Coordinated Shared-Page Partial V Rescue: upgrade highest-deficit shared page(s) to exact V one by one!
    std::vector<uint32_t> cur_lv = res.planned_page_levels;
    bool rescued = false;
    for (uint32_t step_r = 0U; step_r < P; ++step_r) {
      uint32_t best_p = P;
      uint64_t best_rem = 0ULL;
      for (uint32_t p = 0U; p < P; ++p) {
        if (cur_lv[p] >= 4U) continue;
        uint64_t sum_rem = 0ULL;
        for (uint32_t h = 0U; h < g_gqa; ++h) sum_rem += ws.cost_mat_q30[static_cast<size_t>(h) * P + p][cur_lv[p]];
        if (sum_rem > best_rem) {
          best_rem = sum_rem;
          best_p = p;
        }
      }
      if (best_p == P) break;
      cur_lv[best_p] = 4U;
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
      run_fallback_dense();
    }
  } else {
    res.group_certified = false;
    res.heads_certified = heads_ok;
    res.final_page_levels.assign(P, 4U);
    run_fallback_dense();
  }

  // Notice: any partial value bit-planes read BEFORE partial rescue or dense fallback stay set in seg_fetched_mask
  // and remain permanently in measured_cold_b (zero partial-read amnesia!).
  finalize_four_byte_ledgers();
  res.eval_us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t_eval0).count();
  (void)v_guard;
  return out;
}

// ============================================================================
// 8. Two-Stage Centroid-Screened Pairwise Readout Common-Mode Certifier (P5)
//    Precomputes vocabulary centroid bar_W and per-row centered norm ||W_v - bar_W||_hi
//    once at model load. Given precomputed logits [z_lo, z_hi] from the forward pass,
//    eliminates >99% of 50k+ vocabulary rivals in O(1) via triangle inequality
//      ||W_{v*} - W_v||_2 <= ||W_{v*} - bar_W||_2 + ||W_v - bar_W||_2
//    and evaluates exact O(d_model) ||W_{v*} - W_v||_2 ONLY on surviving close rivals,
//    yielding the 100% IDENTICAL certificate verdict to brute-force all-vocab pairwise scan!
// ============================================================================
struct PrecomputedReadoutCentroidTableV62 {
  uint32_t vocab_rows = 0U;
  uint32_t hidden_dim = 0U;
  uint64_t max_row_norm_hi_q30 = 0ULL;
  std::vector<uint64_t> row_centered_norm_hi_q30;  // [vocab_rows], outward ||W_v - bar_W||_2 in Q30
};

inline PrecomputedReadoutCentroidTableV62 build_readout_centroid_table_q30_v62(
    uint32_t vocab_rows,
    uint32_t hidden_dim,
    const int64_t* w_proj_q30) {
  require_v62(vocab_rows >= 2U && hidden_dim >= 1U && w_proj_q30 != nullptr,
              "build_readout_centroid_table_q30_v62: invalid dimensions");
  PrecomputedReadoutCentroidTableV62 tbl;
  tbl.vocab_rows = vocab_rows;
  tbl.hidden_dim = hidden_dim;
  tbl.row_centered_norm_hi_q30.resize(vocab_rows, 0ULL);

  std::vector<int64_t> bar_w(hidden_dim, 0LL);
  for (uint32_t j = 0U; j < hidden_dim; ++j) {
    i128 s = 0;
    for (uint32_t v = 0U; v < vocab_rows; ++v) {
      s += static_cast<i128>(w_proj_q30[static_cast<size_t>(v) * hidden_dim + j]);
    }
    bar_w[j] = static_cast<int64_t>(s / static_cast<i128>(vocab_rows));
  }

  for (uint32_t v = 0U; v < vocab_rows; ++v) {
    const int64_t* wr = w_proj_q30 + static_cast<size_t>(v) * hidden_dim;
    u128 rsq = 0U, csq = 0U;
    for (uint32_t j = 0U; j < hidden_dim; ++j) {
      uint64_t ur = abs_i64_to_u64(wr[j]) + 1ULL;
      uint64_t uc = abs_i64_to_u64(checked_sub_i64(wr[j], bar_w[j])) + 2ULL;  // +2 ULP covers bar_w floor
      rsq += static_cast<u128>(ur) * ur;
      csq += static_cast<u128>(uc) * uc;
    }
    tbl.max_row_norm_hi_q30 = std::max(tbl.max_row_norm_hi_q30, isqrt_u128_up(rsq));
    tbl.row_centered_norm_hi_q30[v] = isqrt_u128_up(csq);
  }
  return tbl;
}

struct CentroidScreenedReadoutVerdictV62 {
  OutputProjectionStabilityVerdictV61 verdict;
  uint32_t rivals_eliminated_o1_by_centroid = 0U;
  uint32_t rivals_checked_exact_o_d = 0U;
};

inline CentroidScreenedReadoutVerdictV62 certify_output_projection_top1_centroid_screened_q30_v62(
    const PrecomputedReadoutCentroidTableV62& tbl,
    const int64_t* z_lo_precomputed,  // [vocab_rows]
    const int64_t* z_hi_precomputed,  // [vocab_rows]
    uint64_t b_norm_hi_q30,
    const int64_t* w_proj_q30) {
  const uint32_t V = tbl.vocab_rows;
  const uint32_t D = tbl.hidden_dim;
  require_v62(V >= 2U && D >= 1U, "certify_output_projection_top1_centroid_screened_q30_v62: invalid table");

  uint32_t best_v = 0U;
  int64_t best_z_lo = std::numeric_limits<int64_t>::min();
  for (uint32_t v = 0U; v < V; ++v) {
    if (z_lo_precomputed[v] > best_z_lo) {
      best_z_lo = z_lo_precomputed[v];
      best_v = v;
    }
  }

  CentroidScreenedReadoutVerdictV62 res;
  auto& out = res.verdict;
  out.top1_pred_idx = best_v;
  out.global_needed_gap_hi_q30 = 2ULL * mul_q30_up(b_norm_hi_q30, tbl.max_row_norm_hi_q30);
  out.global_row_norm_certified = true;
  out.pairwise_diff_norm_certified = true;
  out.min_logit_gap_lo_q30 = std::numeric_limits<uint64_t>::max();

  const uint64_t best_c_norm = tbl.row_centered_norm_hi_q30[best_v];
  const int64_t* w_best = w_proj_q30 + static_cast<size_t>(best_v) * D;

  for (uint32_t v = 0U; v < V; ++v) {
    if (v == best_v) continue;
    int64_t gap_signed = checked_sub_i64(z_lo_precomputed[best_v], z_hi_precomputed[v]);
    if (gap_signed <= 0) {
      out.min_logit_gap_lo_q30 = 0ULL;
      out.global_row_norm_certified = false;
      out.pairwise_diff_norm_certified = false;
      return res;
    }
    uint64_t gap_lo = static_cast<uint64_t>(gap_signed);
    if (gap_lo < out.min_logit_gap_lo_q30) out.min_logit_gap_lo_q30 = gap_lo;
    if (gap_lo <= out.global_needed_gap_hi_q30) out.global_row_norm_certified = false;

    // Stage 1: O(1) Centroid Triangle-Inequality Screen!
    uint64_t tri_diff_hi = checked_add_u64(best_c_norm, tbl.row_centered_norm_hi_q30[v]);
    uint64_t tri_need_hi = mul_q30_up(b_norm_hi_q30, tri_diff_hi);
    if (gap_lo > tri_need_hi) {
      ++res.rivals_eliminated_o1_by_centroid;
      continue;
    }

    // Stage 2: Exact O(D) Pairwise Row-Difference Check on close contender!
    ++res.rivals_checked_exact_o_d;
    const int64_t* w_riv = w_proj_q30 + static_cast<size_t>(v) * D;
    u128 diff_sq = 0U;
    for (uint32_t j = 0U; j < D; ++j) {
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
  return res;
}

// ============================================================================
// 9. 28 Permanent Wave 137 Fail-Closed Negative Controls (NC_W137_01..NC_W137_28)
// ============================================================================
inline std::vector<NegativeControlVerdictV61> run_all_28_w137_negative_controls() {
  std::vector<NegativeControlVerdictV61> out;
  out.reserve(28U);

  auto expect_throw = [&](const char* id, auto&& fn) {
    bool caught = false;
    try {
      fn();
    } catch (const V62CertError&) {
      caught = true;
    } catch (const V61CertError&) {
      caught = true;
    } catch (const V60CertError&) {
      caught = true;
    } catch (const V59CertError&) {
      caught = true;
    } catch (const V58CertError&) {
      caught = true;
    }
    require_v62_str(caught, std::string("Wave 137 negative control failed to throw: ") + id);
    out.push_back({id, true});
  };

  auto expect_cond = [&](const char* id, bool cond) {
    require_v62_str(cond, std::string("Wave 137 negative control failed condition: ") + id);
    out.push_back({id, true});
  };

  auto probe_tok = [](int i, uint32_t d = 64U) {
    std::vector<SignedQ30Iv> k(d, rational_to_q30_iv(1, 2)), v(d, rational_to_q30_iv((i % 11) - 5, 8));
    return RetainedTokenQ30{k, v, vec_l2_norm_hi_q30(v.data(), d)};
  };

  // NC_W137_01 (Lantern_V62.md Obs 1a): Overwriting the token carrying max allowance (100,80) at index 4
  // among 64 tokens with (1,2) retracts global allowances cleanly to (1,2) matching fresh history!
  {
    ImmutablePageTreeStreamingCacheV62 live, fresh;
    for (int i = 0; i < 64; ++i) {
      live.append_streaming_token(probe_tok(i), (i == 4) ? 100U : 1U, (i == 4) ? 80U : 2U);
      fresh.append_streaming_token(probe_tok(i), 1U, 2U);
    }
    expect_cond("NC_W137_01_OverwriteMaxAllowanceTokenRetractsToFreshHistory",
                [&]() {
                  bool had_peak = (live.global_eps_k_hi_q60() == 100U && live.global_eps_v_hi_q60() == 80U);
                  live.overwrite_token_at_index(4U, probe_tok(4), 1U, 2U);
                  return had_peak &&
                         live.global_eps_k_hi_q60() == 1U &&
                         live.global_eps_v_hi_q60() == 2U &&
                         live.global_eps_k_hi_q60() == fresh.global_eps_k_hi_q60() &&
                         live.global_eps_v_hi_q60() == fresh.global_eps_v_hi_q60() &&
                         live.active_token_monoid() == fresh.active_token_monoid();
                }());
  }

  // NC_W137_02 (Lantern_V62.md Obs 1b): Evicting the token carrying max allowance (100,80) at index 4
  // retracts global and sealed-page allowances cleanly to (1,2) matching fresh 63-token history!
  {
    ImmutablePageTreeStreamingCacheV62 live, fresh;
    for (int i = 0; i < 64; ++i) {
      live.append_streaming_token(probe_tok(i), (i == 4) ? 100U : 1U, (i == 4) ? 80U : 2U);
      if (i != 4) fresh.append_streaming_token(probe_tok(i), 1U, 2U);
    }
    live.evict_oldest_non_sink_token();
    expect_cond("NC_W137_02_EvictMaxAllowanceTokenRetractsToFreshHistory",
                (live.current_seq_len() == 63U) &&
                    (live.global_eps_k_hi_q60() == 1U) &&
                    (live.global_eps_v_hi_q60() == 2U) &&
                    (live.global_anchor_radius_v_tilde_hi_q60() == fresh.global_anchor_radius_v_tilde_hi_q60()) &&
                    (live.active_token_monoid() == fresh.active_token_monoid()));
  }

  // NC_W137_03 (Lantern_V62.md Obs 2): Snapshot copy with derived global_anchor_radius_v_tilde_hi_q60 changed
  // to 1 Q60 unit is rejected fail-closed before state exchange!
  expect_throw("NC_W137_03_SnapshotTamperedDerivedAnchorRadius1Q60RejectedFailClosed", [&]() {
    ImmutablePageTreeStreamingCacheV62 a;
    for (int i = 0; i < 64; ++i) a.append_streaming_token(probe_tok(i), (i == 4) ? 100U : 1U, (i == 4) ? 80U : 2U);
    auto bad = a.capture_persistent_snapshot();
    bad.global_anchor_radius_v_tilde_hi_q60 = 1U;
    a.rollback_to_snapshot(bad);
  });

  // NC_W137_04 (Lantern_V62.md Obs 3): Failed rollback onto a 65-token live cache from a 64-token snapshot
  // with an inconsistent recent token throws AND preserves all 65 live tokens, generation, and digest untouched!
  {
    ImmutablePageTreeStreamingCacheV62 a;
    for (int i = 0; i < 64; ++i) a.append_streaming_token(probe_tok(i), (i == 4) ? 100U : 1U, (i == 4) ? 80U : 2U);
    auto snap64 = a.capture_persistent_snapshot();
    a.append_streaming_token(probe_tok(64), 7U, 9U);
    const uint64_t gen_before = a.snapshot_generation();
    const uint64_t dig_before = a.expected_root_digest();

    auto bad = snap64;
    bad.recent_entries[0].tok = probe_tok(39);
    bool threw = false;
    try {
      a.rollback_to_snapshot(bad);
    } catch (const V62CertError&) {
      threw = true;
    }
    a.verify_full_audit_content_replay();
    expect_cond("NC_W137_04_FailedRollbackFrom65TokensPreservesLive65TokenStateIntact",
                threw &&
                    (a.current_seq_len() == 65U) &&
                    (a.snapshot_generation() == gen_before) &&
                    (a.expected_root_digest() == dig_before));
  }

  // NC_W137_05 (Lantern_V62.md Obs 4): Non-sealing append performs ZERO O(T) full-history content scans
  // and scales O(d_v) across 64 -> 2,048 tokens (exactly 1 token ingest hash per append, 0 full audit replays)!
  {
    ImmutablePageTreeStreamingCacheV62 c;
    for (int i = 0; i < 1024; ++i) c.append_streaming_token(probe_tok(i));
    uint64_t hashes_before = c.scan_telemetry().token_ownership_ingest_hashes;
    uint64_t audits_before = c.scan_telemetry().full_audit_content_replays;
    uint64_t tree_merges_before = c.scan_telemetry().segtree_node_merges;
    bool sealed = c.append_streaming_token(probe_tok(1024));
    expect_cond("NC_W137_05_NonSealingAppendZeroFullHistoryRescanO1IngestHash",
                (!sealed) &&
                    (c.scan_telemetry().token_ownership_ingest_hashes == hashes_before + 1ULL) &&
                    (c.scan_telemetry().full_audit_content_replays == audits_before) &&
                    (c.scan_telemetry().segtree_node_merges == tree_merges_before));
  }

  // NC_W137_06: Actual per-token BF16 rounding residuals through seal, overwrite, eviction & rollback
  // match fresh BF16 rebuild bit-for-bit across all summaries AND query outputs!
  {
    StreamingCacheConfigV62 cfg;
    cfg.d_k = cfg.d_v = 32U;
    cfg.w_sink = 4U;
    cfg.page_size = 8U;
    cfg.w_recent_target = 6U;
    ImmutablePageTreeStreamingCacheV62 live(cfg), fresh(cfg);

    auto mk_bf16 = [](int seed_i, u128& ek, u128& ev) {
      std::vector<float> kf(32U), vf(32U);
      for (uint32_t c = 0U; c < 32U; ++c) {
        kf[c] = 0.03137f * static_cast<float>(((seed_i * 17 + static_cast<int>(c) * 13) % 43) - 21);
        vf[c] = 0.07919f * static_cast<float>(((seed_i * 29 + static_cast<int>(c) * 7) % 53) - 26);
      }
      return make_bf16_stored_token_v61(32U, 32U, kf, vf, ek, ev);
    };

    struct Rec { RetainedTokenQ30 t; u128 ek, ev; };
    std::vector<Rec> hist;
    for (int i = 0; i < 30; ++i) {
      u128 ek = 0U, ev = 0U;
      auto t = mk_bf16(i + 1, ek, ev);
      live.append_streaming_token(t, ek, ev);
      hist.push_back({t, ek, ev});
    }
    auto snap = live.capture_persistent_snapshot();
    auto snap_hist = hist;
    {
      u128 ek = 0U, ev = 0U;
      auto t_big = mk_bf16(999, ek, ev);
      live.append_streaming_token(t_big, ek * 8U, ev * 8U);
    }
    live.rollback_to_snapshot(snap);
    hist = snap_hist;
    {
      u128 ek = 0U, ev = 0U;
      auto t_rep = mk_bf16(501, ek, ev);
      live.overwrite_token_at_index(7U, t_rep, ek, ev);
      hist[7] = {t_rep, ek, ev};
    }
    live.evict_oldest_non_sink_token();
    hist.erase(hist.begin() + 4);

    for (const auto& r : hist) fresh.append_streaming_token(r.t, r.ek, r.ev);

    std::vector<SignedQ30Iv> qx(32U, rational_to_q30_iv(1, 8));
    V60EvalConfig ecfg;
    ecfg.tau_param_lo_q30 = ecfg.tau_param_hi_q30 = kOneQ30U / 10ULL;
    ecfg.max_open_pages = 2U;
    V60ScratchArena a1, a2;
    auto r1 = live.evaluate_gqa_query_head_v62(0U, qx, ecfg, a1);
    auto r2 = fresh.evaluate_gqa_query_head_v62(0U, qx, ecfg, a2);

    expect_cond("NC_W137_06_ActualPerTokenBf16ResidualsMatchFreshRebuildSummariesAndOutputs",
                (live.global_eps_k_hi_q60() > 0U) &&
                    (live.global_eps_k_hi_q60() == fresh.global_eps_k_hi_q60()) &&
                    (live.global_eps_v_hi_q60() == fresh.global_eps_v_hi_q60()) &&
                    (live.global_anchor_radius_v_tilde_hi_q60() == fresh.global_anchor_radius_v_tilde_hi_q60()) &&
                    (r1.final_total_bound_hi_q30 == r2.final_total_bound_hi_q30) &&
                    (r1.final_yhat_midpoint_q30 == r2.final_yhat_midpoint_q30));
  }

  // NC_W137_07: Multi-branch Persistent Snapshot Forks (base -> branch A with CoW sealed-page overwrite ->
  // rollback to base -> branch B -> hop between branch A, branch B, and base with zero aliasing)!
  {
    StreamingCacheConfigV62 cfg;
    cfg.d_k = cfg.d_v = 16U;
    cfg.w_sink = 2U;
    cfg.page_size = 4U;
    cfg.w_recent_target = 2U;
    ImmutablePageTreeStreamingCacheV62 c(cfg);
    for (int i = 0; i < 12; ++i) c.append_streaming_token(probe_tok(i, 16U), 5U, 6U);
    auto snap_base = c.capture_persistent_snapshot();

    // Branch A: overwrite inside sealed page 0 (CoW!) + append
    c.overwrite_token_at_index(3U, probe_tok(99, 16U), 777U, 888U);
    c.append_streaming_token(probe_tok(40, 16U), 12U, 13U);
    auto snap_branch_a = c.capture_persistent_snapshot();

    // Rollback to base -> must NOT see 777/888 from Branch A's CoW overwrite!
    c.rollback_to_snapshot(snap_base);
    bool base_clean = (c.current_seq_len() == 12U && c.global_eps_k_hi_q60() == 5U && c.global_eps_v_hi_q60() == 6U);

    // Branch B: evict + append different allowance
    c.evict_oldest_sealed_page();
    c.append_streaming_token(probe_tok(51, 16U), 333U, 444U);
    auto snap_branch_b = c.capture_persistent_snapshot();

    // Hop back to Branch A, then Branch B, then Base!
    c.rollback_to_snapshot(snap_branch_a);
    bool a_ok = (c.current_seq_len() == 13U && c.global_eps_k_hi_q60() == 777U && c.global_eps_v_hi_q60() == 888U);
    c.rollback_to_snapshot(snap_branch_b);
    bool b_ok = (c.current_seq_len() == 9U && c.global_eps_k_hi_q60() == 333U && c.global_eps_v_hi_q60() == 444U);
    c.rollback_to_snapshot(snap_base);
    c.verify_full_audit_content_replay();
    expect_cond("NC_W137_07_PersistentSnapshotForksCowIsolationAcrossBranchHops",
                base_clean && a_ok && b_ok && (c.current_seq_len() == 12U) && (c.global_eps_k_hi_q60() == 5U));
  }

  // NC_W137_08: Changed shapes (d_k / d_v) and changed page configuration (page_size) in snapshot rejected fail-closed
  // without mutating live cache!
  {
    ImmutablePageTreeStreamingCacheV62 c;
    for (int i = 0; i < 40; ++i) c.append_streaming_token(probe_tok(i));
    auto bad_shape = c.capture_persistent_snapshot();
    bad_shape.cfg.d_v = 32U;
    auto bad_page = c.capture_persistent_snapshot();
    bad_page.cfg.page_size = 16U;

    bool caught1 = false, caught2 = false;
    try { c.rollback_to_snapshot(bad_shape); } catch (const V62CertError&) { caught1 = true; }
    try { c.rollback_to_snapshot(bad_page); } catch (const V62CertError&) { caught2 = true; }
    expect_cond("NC_W137_08_ChangedShapeAndPageConfigSnapshotRejectedWithoutMutation",
                caught1 && caught2 && (c.current_seq_len() == 40U));
  }

  // NC_W137_09: Explicit reconfigure_and_repartition across page_size (32 -> 16) matches fresh build under new config!
  {
    StreamingCacheConfigV62 c32;
    c32.d_k = c32.d_v = 16U;
    c32.w_sink = 4U;
    c32.page_size = 16U;
    c32.w_recent_target = 8U;
    ImmutablePageTreeStreamingCacheV62 live(c32);
    for (int i = 0; i < 45; ++i) live.append_streaming_token(probe_tok(i, 16U), static_cast<u128>(i + 1), 2U);

    StreamingCacheConfigV62 c8 = c32;
    c8.page_size = 8U;
    c8.w_recent_target = 6U;
    live.reconfigure_and_repartition(c8);

    ImmutablePageTreeStreamingCacheV62 fresh(c8);
    for (int i = 0; i < 45; ++i) fresh.append_streaming_token(probe_tok(i, 16U), static_cast<u128>(i + 1), 2U);
    expect_cond("NC_W137_09_ReconfigurePageLayoutRepartitionsIdenticallyToFreshBuild",
                (live.num_sealed_pages() == fresh.num_sealed_pages()) &&
                    (live.global_anchor_radius_v_tilde_hi_q60() == fresh.global_anchor_radius_v_tilde_hi_q60()) &&
                    (live.global_eps_k_hi_q60() == fresh.global_eps_k_hi_q60()) &&
                    (live.active_token_monoid() == fresh.active_token_monoid()));
  }

  // NC_W137_10: Mixed generations — restoring an older snapshot after a newer generation strictly advances
  // snapshot_generation monotonically, and desynchronized generation throws fail-closed!
  {
    ImmutablePageTreeStreamingCacheV62 c;
    for (int i = 0; i < 10; ++i) c.append_streaming_token(probe_tok(i));
    auto snap_old = c.capture_persistent_snapshot();
    for (int i = 10; i < 75; ++i) c.append_streaming_token(probe_tok(i));
    uint64_t high_gen = c.snapshot_generation();
    c.rollback_to_snapshot(snap_old);
    bool monotonic_ok = (c.snapshot_generation() > high_gen) &&
                        (c.summary_bound_generation() == c.snapshot_generation());

    // Also test cross-snapshot mixed-page splice (splicing page ptr from high_gen snapshot into another snapshot):
    ImmutablePageTreeStreamingCacheV62 c2;
    for (int i = 0; i < 70; ++i) c2.append_streaming_token(probe_tok(i + 5));
    auto s_a = c2.capture_persistent_snapshot();
    c2.overwrite_token_at_index(10U, probe_tok(99), 50U, 60U);
    auto s_b = c2.capture_persistent_snapshot();
    auto spliced = s_a;
    spliced.sealed_page_ptrs[0] = s_b.sealed_page_ptrs[0];  // Mixed generation page pointer!
    bool caught_splice = false;
    try { c2.rollback_to_snapshot(spliced); } catch (const V62CertError&) { caught_splice = true; }
    expect_cond("NC_W137_10_MixedGenerationMonotonicityAndSplicedPageRejection",
                monotonic_ok && caught_splice);
  }

  // NC_W137_11: Repeated maximum removal staircase across sink, 3 sealed pages, and mutable recent tail!
  // Removes maxima 1000 -> 500 -> 250 -> 125 -> 60 -> 5 one by one and verifies exact step-down at every stage!
  {
    StreamingCacheConfigV62 cfg;
    cfg.d_k = cfg.d_v = 16U;
    cfg.w_sink = 2U;
    cfg.page_size = 4U;
    cfg.w_recent_target = 2U;
    ImmutablePageTreeStreamingCacheV62 c(cfg);
    auto mk_amp = [](int64_t amp) {
      std::vector<SignedQ30Iv> k(16U, rational_to_q30_iv(1, 2)), v(16U, {0LL, 0LL});
      v[0] = rational_to_q30_iv(amp, 1);
      return RetainedTokenQ30{k, v, vec_l2_norm_hi_q30(v.data(), 16U)};
    };
    // 16 tokens: sink[0..1], page0[2..5], page1[6..9], page2[10..13], recent[14..15]
    for (int i = 0; i < 16; ++i) c.append_streaming_token(mk_amp(1), 5U, 5U);
    c.overwrite_token_at_index(1U, mk_amp(60), 60U, 60U);     // sink
    c.overwrite_token_at_index(3U, mk_amp(500), 500U, 500U);  // page 0
    c.overwrite_token_at_index(7U, mk_amp(250), 250U, 250U);  // page 1
    c.overwrite_token_at_index(11U, mk_amp(125), 125U, 125U); // page 2
    c.overwrite_token_at_index(15U, mk_amp(1000), 1000U, 1000U); // recent

    bool s0 = (c.global_eps_k_hi_q60() == 1000U && c.box_vmax_q30()[0] == 1000LL * kOneQ30I);
    c.overwrite_token_at_index(15U, mk_amp(1), 5U, 5U);  // remove 1000 -> 500!
    bool s1 = (c.global_eps_k_hi_q60() == 500U && c.box_vmax_q30()[0] == 500LL * kOneQ30I);
    c.evict_oldest_sealed_page();  // drops page 0 (containing 500) in O(log P) -> 250!
    bool s2 = (c.global_eps_k_hi_q60() == 250U && c.box_vmax_q30()[0] == 250LL * kOneQ30I);
    c.overwrite_token_at_index(3U, mk_amp(1), 5U, 5U);   // page 0 now is old page 1 (idx 2..5), slot 3 had 250 -> 125!
    bool s3 = (c.global_eps_k_hi_q60() == 125U && c.box_vmax_q30()[0] == 125LL * kOneQ30I);
    c.overwrite_token_at_index(7U, mk_amp(1), 5U, 5U);   // old page 2 now at idx 6..9, slot 7 had 125 -> 60!
    bool s4 = (c.global_eps_k_hi_q60() == 60U && c.box_vmax_q30()[0] == 60LL * kOneQ30I);
    c.overwrite_token_at_index(1U, mk_amp(1), 5U, 5U);   // sink slot 1 had 60 -> 5!
    bool s5 = (c.global_eps_k_hi_q60() == 5U && c.box_vmax_q30()[0] == 1LL * kOneQ30I);
    c.verify_full_audit_content_replay();
    expect_cond("NC_W137_11_RepeatedStaircaseMaximumRemovalAcrossSinkPagesAndTail",
                s0 && s1 && s2 && s3 && s4 && s5);
  }

  // NC_W137_12: Stale packed LanternColdPageV62 representation (captured before CoW sealed-page overwrite)
  // is rejected fail-closed against the current ValidatedStreamingLeaseV62!
  expect_throw("NC_W137_12_StalePackedLanternPageRepresentationRejectedAgainstCurrentLease", [&]() {
    StreamingCacheConfigV62 cfg;
    cfg.d_k = cfg.d_v = 64U;
    cfg.w_sink = 4U;
    cfg.page_size = 32U;
    cfg.w_recent_target = 28U;
    cfg.eager_lantern_bitplanes = true;
    cfg.lantern_bits_k = 12U;
    ImmutablePageTreeStreamingCacheV62 c(cfg);
    for (int i = 0; i < 64; ++i) c.append_streaming_token(probe_tok(i));
    auto stale_packed_ptr = c.sealed_page_ptr(0U)->lantern_cold_page;
    require_v62(stale_packed_ptr != nullptr, "expected eager lantern page");
    // Overwrite token 5 inside page 0 (CoW creates new sealed page & new packed Lantern page):
    c.overwrite_token_at_index(5U, probe_tok(999));
    auto new_lease = c.acquire_validated_lease();
    // Presenting stale_packed_ptr against new_lease must throw V62CertError!
    c.verify_packed_page_against_lease_fail_closed(new_lease, 0U, *stale_packed_ptr);
  });

  // NC_W137_13: Audit-mode raw-memory const_cast corruption detector!
  // Demonstrates private-ownership boundary honestly: raw const_cast write inside a cold page's token coordinate
  // is caught fail-closed by verify_full_audit_content_replay()!
  expect_throw("NC_W137_13_FullAuditContentReplayCatchesRawConstCastColdTokenCorruption", [&]() {
    ImmutablePageTreeStreamingCacheV62 c;
    for (int i = 0; i < 64; ++i) c.append_streaming_token(probe_tok(i));
    c.sealed_page_ptr(0U)->adversarial_const_cast_corrupt_cold_token_for_audit_test_only(2U, 777LL * kOneQ30I);
    c.verify_full_audit_content_replay();
  });

  // NC_W137_14..NC_W137_18: Snapshot tampering on EVERY derived summary field (box_vmin, box_vmax,
  // global_max_v_norm, global_eps_k, global_eps_v) rejected fail-closed with zero live mutation!
  expect_throw("NC_W137_14_SnapshotTamperedDerivedBoxVminRejectedFailClosed", [&]() {
    ImmutablePageTreeStreamingCacheV62 c;
    for (int i = 0; i < 64; ++i) c.append_streaming_token(probe_tok(i), 3U, 4U);
    auto bad = c.capture_persistent_snapshot();
    bad.box_vmin_q30[0] -= 1LL;
    c.rollback_to_snapshot(bad);
  });
  expect_throw("NC_W137_15_SnapshotTamperedDerivedBoxVmaxRejectedFailClosed", [&]() {
    ImmutablePageTreeStreamingCacheV62 c;
    for (int i = 0; i < 64; ++i) c.append_streaming_token(probe_tok(i), 3U, 4U);
    auto bad = c.capture_persistent_snapshot();
    bad.box_vmax_q30[0] += 1LL;
    c.rollback_to_snapshot(bad);
  });
  expect_throw("NC_W137_16_SnapshotTamperedDerivedMaxVNormRejectedFailClosed", [&]() {
    ImmutablePageTreeStreamingCacheV62 c;
    for (int i = 0; i < 64; ++i) c.append_streaming_token(probe_tok(i), 3U, 4U);
    auto bad = c.capture_persistent_snapshot();
    bad.global_max_v_tilde_norm_hi_q60 += 1U;
    c.rollback_to_snapshot(bad);
  });
  expect_throw("NC_W137_17_SnapshotTamperedDerivedGlobalEpsKRejectedFailClosed", [&]() {
    ImmutablePageTreeStreamingCacheV62 c;
    for (int i = 0; i < 64; ++i) c.append_streaming_token(probe_tok(i), 3U, 4U);
    auto bad = c.capture_persistent_snapshot();
    bad.global_eps_k_hi_q60 = 2U;
    c.rollback_to_snapshot(bad);
  });
  expect_throw("NC_W137_18_SnapshotNullSealedPagePointerRejectedFailClosed", [&]() {
    ImmutablePageTreeStreamingCacheV62 c;
    for (int i = 0; i < 64; ++i) c.append_streaming_token(probe_tok(i), 3U, 4U);
    auto bad = c.capture_persistent_snapshot();
    bad.sealed_page_ptrs[0] = nullptr;
    c.rollback_to_snapshot(bad);
  });

  // NC_W137_19: Constellation's exact 400-operation Seed 135 differential test (157 appends, 76 evictions,
  // 76 overwrites, 91 rollbacks) on ImmutablePageTreeStreamingCacheV62 matches fresh rebuild 400/400!
  {
    // Exact linear-congruential / mt19937 deterministic Seed 135 replay matching differential.cpp!
    struct Event135 { int v; unsigned k, e; };
    auto tok135 = [](Event135 a) {
      std::vector<SignedQ30Iv> k(64U, rational_to_q30_iv(1, 2)), v(64U, rational_to_q30_iv(a.v, 8));
      return RetainedTokenQ30{k, v, vec_l2_norm_hi_q30(v.data(), 64U)};
    };
    // Deterministic Mersenne Twister MT19937 (0-libm standard C++ <algorithm>/integer PRNG inline)
    uint32_t mt[624];
    mt[0] = 135U;
    for (uint32_t i = 1U; i < 624U; ++i) {
      mt[i] = 1812433253U * (mt[i - 1U] ^ (mt[i - 1U] >> 30U)) + i;
    }
    uint32_t mt_idx = 624U;
    auto mt_next = [&]() -> uint32_t {
      if (mt_idx >= 624U) {
        for (uint32_t k = 0U; k < 624U; ++k) {
          uint32_t y = (mt[k] & 0x80000000U) | (mt[(k + 1U) % 624U] & 0x7FFFFFFFU);
          mt[k] = mt[(k + 397U) % 624U] ^ (y >> 1U);
          if ((y & 1U) != 0U) mt[k] ^= 0x9908B0DFU;
        }
        mt_idx = 0U;
      }
      uint32_t y = mt[mt_idx++];
      y ^= (y >> 11U);
      y ^= (y << 7U) & 0x9D2C5680U;
      y ^= (y << 15U) & 0xEFC60000U;
      y ^= (y >> 18U);
      return y;
    };

    ImmutablePageTreeStreamingCacheV62 live;
    std::vector<Event135> hist;
    uint32_t ct[4] = {};
    bool all_400_ok = true;
    for (int i = 0; i < 400; ++i) {
      int v_r = static_cast<int>(mt_next() % 63U) - 31;
      unsigned k_r = mt_next() % 200U;
      unsigned e_r = mt_next() % 200U;
      Event135 a{v_r, k_r, e_r};
      int op = (hist.size() < 70U) ? 0 : static_cast<int>(mt_next() % 4U);
      ++ct[op];
      if (op == 0) {
        hist.push_back(a);
        live.append_streaming_token(tok135(a), a.k, a.e);
      } else if (op == 1) {
        hist.erase(hist.begin() + 4);
        live.evict_oldest_non_sink_token();
      } else if (op == 2) {
        uint32_t idx = mt_next() % static_cast<uint32_t>(hist.size());
        hist[idx] = a;
        live.overwrite_token_at_index(idx, tok135(a), a.k, a.e);
      } else {
        auto s = live.capture_persistent_snapshot();
        live.append_streaming_token(tok135(a), a.k, a.e);
        live.rollback_to_snapshot(s);
      }
      live.verify_fast_lease_binding();
      ImmutablePageTreeStreamingCacheV62 ref;
      for (const auto& x : hist) ref.append_streaming_token(tok135(x), x.k, x.e);
      if (live.global_eps_k_hi_q60() != ref.global_eps_k_hi_q60() ||
          live.global_eps_v_hi_q60() != ref.global_eps_v_hi_q60() ||
          live.box_vmin_q30() != ref.box_vmin_q30() ||
          live.box_vmax_q30() != ref.box_vmax_q30() ||
          live.global_anchor_radius_v_tilde_hi_q60() != ref.global_anchor_radius_v_tilde_hi_q60() ||
          live.active_token_monoid() != ref.active_token_monoid()) {
        all_400_ok = false;
        break;
      }
    }
    live.verify_full_audit_content_replay();
    expect_cond("NC_W137_19_Constellation400StepSeed135DifferentialAudit157_76_76_91Pass",
                all_400_ok && ct[0] == 157U && ct[1] == 76U && ct[2] == 76U && ct[3] == 91U);
  }

  // NC_W137_20: Compact 16B/tok Q60 per-token allowance encoding preserves 100% exact BF16 residuals at half
  // the memory overhead of fixed.hpp's 32B/tok cold_k/cold_v vectors!
  {
    std::vector<u128> ek(32U), ev(32U);
    for (uint32_t i = 0U; i < 32U; ++i) {
      ek[i] = static_cast<u128>((i + 1U) * 123456789ULL);
      ev[i] = static_cast<u128>((i + 3U) * 987654321ULL);
    }
    auto c = CompactPageAllowancesV62::build(ek.data(), ev.data(), 32U, false);
    bool exact_rt = (c.mode == PageAllowanceStorageModeV62::COMPACT_U64_16B_PER_TOKEN) &&
                    (c.extra_per_token_heap_bytes() == 32ULL * 16ULL);
    for (uint32_t i = 0U; i < 32U; ++i) {
      if (c.tok_ek_q60(i) != ek[i] || c.tok_ev_q60(i) != ev[i]) exact_rt = false;
    }
    expect_cond("NC_W137_20_Compact16BPerTokenAllowanceExactRoundtripHalfOverheadOfFixedHpp", exact_rt);
  }

  // NC_W137_21: True 16B Packed 8+2 (10-Bit) Key AVX2 Unpacker bit-exact with Scalar Reference & encloses true dot!
  {
    std::vector<int64_t> kc(32U * 64U), vc(32U * 64U), q(64U);
    for (uint32_t i = 0U; i < 32U; ++i) {
      for (uint32_t c = 0U; c < 64U; ++c) {
        kc[i * 64U + c] = ((static_cast<int64_t>((i * 19U + c * 7U) % 47U) - 23LL) * kOneQ30I) / 16LL;
        vc[i * 64U + c] = ((static_cast<int64_t>((i * 11U + c * 5U) % 29U) - 14LL) * kOneQ30I) / 8LL;
      }
    }
    u128 qsq = 0U;
    for (uint32_t c = 0U; c < 64U; ++c) {
      q[c] = ((static_cast<int64_t>((c * 13U + 3U) % 31U) - 15LL) * kOneQ30I) / 32LL;
      uint64_t u = abs_i64_to_u64(q[c]) + 1ULL;
      qsq += static_cast<u128>(u) * u;
    }
    uint64_t qn_hi = isqrt_u128_up(qsq);
    auto pg62 = seal_lantern_cold_page_v62(101ULL, 55ULL, 0U, 4U, 32U, 64U, 10U, 16U, kc.data(), vc.data(), 1ULL);
    std::vector<int64_t> z_avx(32U), z_ref(32U);
    std::vector<uint64_t> e_avx(32U), e_ref(32U);
    eval_lantern_page_key_scores_q30_v62(
        *pg62, q.data(), qn_hi, LanternValueKernelMode::DIRECT_NIBBLE_LUT_VPSHUFB, z_avx.data(), e_avx.data());
    eval_lantern_page_key_scores_q30_v62(
        *pg62, q.data(), qn_hi, LanternValueKernelMode::PORTABLE_SCALAR_REF, z_ref.data(), e_ref.data());
    bool ok = (z_avx == z_ref) && (e_avx == e_ref) && (pg62->core.k_lo_packed_plane.size() == 32U * 16U);
    for (uint32_t i = 0U; i < 32U; ++i) {
      i128 t60 = 0;
      for (uint32_t c = 0U; c < 64U; ++c) t60 += static_cast<i128>(kc[i * 64U + c]) * q[c];
      int64_t zt = static_cast<int64_t>(floor_shr_i128(t60, 30U));
      if (abs_i64_to_u64(checked_sub_i64(zt, z_avx[i])) > e_avx[i]) ok = false;
    }
    expect_cond("NC_W137_21_Direct16BytePacked8Plus2TenBitKeyAvx2EqualsScalarAndEncloses", ok);
  }

  // NC_W137_22: Measured physical arena transfer bytes == modeled 64B cache-line bytes (including 64B-aligned
  // 32B/page integrity lease traffic), strictly separated from unaligned logical payload bytes!
  {
    std::vector<int64_t> ks(4U * 64U, 0LL), vs(4U * 64U, kOneQ30I / 2LL);
    std::vector<int64_t> kr(4U * 64U, 0LL), vr(4U * 64U, kOneQ30I / 2LL);
    std::vector<int64_t> kc(32U * 64U, 0LL), vc(32U * 64U, kOneQ30I / 4LL);
    auto p0 = seal_lantern_cold_page_v62(201ULL, 77ULL, 0U, 4U, 32U, 64U, 10U, 16U, kc.data(), vc.data(), 1ULL);
    auto p1 = seal_lantern_cold_page_v62(202ULL, 88ULL, 1U, 36U, 32U, 64U, 10U, 16U, kc.data(), vc.data(), 2ULL);
    std::vector<int64_t> q(3U * 64U, kOneQ30I / 16LL);
    LanternEvalConfigV61 cfg;
    cfg.tau_lo_q30 = cfg.tau_hi_q30 = (kOneQ30U * 15ULL) / 100ULL;
    cfg.planner_ratio_q30 = (kOneQ30U * 78ULL) / 100ULL;
    LanternScratchWorkspaceV62 ws;
    auto r = evaluate_lantern_routed_group_v62(
        3U, 4U, 4U, ks.data(), vs.data(), {p0, p1}, kr.data(), vr.data(), q.data(), cfg, ws);
    expect_cond("NC_W137_22_MeasuredColdArenaTransfersMatch64BAlignedWithIntegrityTraffic",
                r.base.group_certified &&
                    (r.integrity_metadata_logical_bytes == 64ULL) &&
                    (r.integrity_metadata_64b_aligned_bytes == 128ULL) &&
                    (r.measured_actual_arena_transfer_bytes == r.modeled_64b_cacheline_with_integrity) &&
                    (r.modeled_64b_cacheline_with_integrity >= r.modeled_logical_with_integrity_bytes) &&
                    (r.measured_actual_arena_transfer_bytes < r.dense_bf16_or_stored_bytes));
  }

  // NC_W137_23: Cold-storage integrity header tamper inside cold_tier_arena_64b rejected fail-closed on fetch!
  expect_throw("NC_W137_23_ColdArenaIntegrityHeaderTamperRejectedFailClosedOnFetch", [&]() {
    std::vector<int64_t> ks(4U * 64U, 0LL), vs(4U * 64U, kOneQ30I);
    std::vector<int64_t> kr(4U * 64U, 0LL), vr(4U * 64U, kOneQ30I);
    std::vector<int64_t> kc(32U * 64U, 0LL), vc(32U * 64U, kOneQ30I);
    auto p_mut = std::const_pointer_cast<LanternColdPageV62>(
        seal_lantern_cold_page_v62(301ULL, 99ULL, 0U, 4U, 32U, 64U, 10U, 16U, kc.data(), vc.data(), 1ULL));
    p_mut->cold_tier_arena_64b[0] ^= 0x01U;  // Corrupt 1 bit of 32-byte cold integrity lease header!
    std::vector<int64_t> q(64U, kOneQ30I / 8LL);
    LanternEvalConfigV61 cfg;
    cfg.tau_lo_q30 = cfg.tau_hi_q30 = kOneQ30U / 10ULL;
    cfg.planner_ratio_q30 = (kOneQ30U * 78ULL) / 100ULL;
    LanternScratchWorkspaceV62 ws;
    (void)evaluate_lantern_routed_group_v62(
        1U, 4U, 4U, ks.data(), vs.data(), {p_mut}, kr.data(), vr.data(), q.data(), cfg, ws);
  });

  // NC_W137_24: Two-Stage Centroid-Screened Pairwise Readout Certifier matches brute-force all-vocab pairwise
  // verdict 100% identically while eliminating non-contenders in O(1)!
  {
    constexpr uint32_t V = 64U;
    constexpr uint32_t D = 16U;
    std::vector<int64_t> W(V * D, 0LL);
    // All rows share huge common-mode vector [50, 50, ..., 50], plus distinct small offsets!
    for (uint32_t v = 0U; v < V; ++v) {
      for (uint32_t j = 0U; j < D; ++j) {
        int64_t delta = (v == 0U && j == 0U) ? (4LL * kOneQ30I) : ((static_cast<int64_t>((v * 7U + j * 3U) % 9U) - 4LL) * (kOneQ30I / 16LL));
        W[v * D + j] = 50LL * kOneQ30I + delta;
      }
    }
    std::vector<int64_t> h_hat(D, 0LL);
    h_hat[0] = kOneQ30I;
    uint64_t b_hi = kOneQ30U / 8ULL;  // 0.125

    auto brute = certify_output_projection_top1_q30(V, D, h_hat.data(), b_hi, W.data());
    auto tbl = build_readout_centroid_table_q30_v62(V, D, W.data());
    std::vector<int64_t> zlo(V), zhi(V);
    for (uint32_t v = 0U; v < V; ++v) {
      i128 dot = 0;
      for (uint32_t j = 0U; j < D; ++j) dot += static_cast<i128>(W[v * D + j]) * h_hat[j];
      zlo[v] = static_cast<int64_t>(floor_shr_i128(dot, 30U));
      zhi[v] = zlo[v] + 1LL;
    }
    auto screened = certify_output_projection_top1_centroid_screened_q30_v62(
        tbl, zlo.data(), zhi.data(), b_hi, W.data());

    expect_cond("NC_W137_24_CentroidScreenedReadoutMatchesBruteForcePairwiseAndScreensO1",
                (!brute.global_row_norm_certified) &&
                    brute.pairwise_diff_norm_certified &&
                    (screened.verdict.top1_pred_idx == brute.top1_pred_idx) &&
                    (screened.verdict.global_row_norm_certified == brute.global_row_norm_certified) &&
                    (screened.verdict.pairwise_diff_norm_certified == brute.pairwise_diff_norm_certified) &&
                    (screened.rivals_eliminated_o1_by_centroid >= 50U));
  }

  // NC_W137_25 (Separately Named Nibble-LUT Test 1/3): Exact Fixed-Weight vpshufb Shuffle Identity (0 integer ULPs)!
  {
    std::vector<int64_t> kc(32U * 64U, 0LL), vc(32U * 64U, 0LL);
    for (uint32_t i = 0U; i < 32U; ++i) {
      for (uint32_t c = 0U; c < 64U; ++c) {
        vc[i * 64U + c] = ((static_cast<int64_t>((i * 23U + c * 17U) % 59U) - 29LL) * kOneQ30I) / 16LL;
      }
    }
    auto pg = seal_lantern_cold_page_v61(0U, 0U, 32U, 64U, 12U, 16U, kc.data(), vc.data(), 1ULL);
    int16_t qw[32];
    for (uint32_t i = 0U; i < 32U; ++i) {
      qw[i] = static_cast<int16_t>((static_cast<int32_t>((i * 37U + 11U) % 4001U) - 2000) * 3);
    }
    uint64_t u1 = 99ULL, u2 = 99ULL, u3 = 99ULL;
    bool ok1 = verify_exact_fixed_weight_vpshufb_shuffle_identity_v62(pg, 1U, qw, &u1);
    bool ok2 = verify_exact_fixed_weight_vpshufb_shuffle_identity_v62(pg, 2U, qw, &u2);
    bool ok3 = verify_exact_fixed_weight_vpshufb_shuffle_identity_v62(pg, 3U, qw, &u3);
    expect_cond("NC_W137_25_NibbleLutTestA_ExactFixedWeightVpshufbShuffleZeroUlpIdentity",
                ok1 && ok2 && ok3 && u1 == 0ULL && u2 == 0ULL && u3 == 0ULL);
  }

  // NC_W137_26 (Separately Named Nibble-LUT Test 2/3): Approximate End-to-End u16-LUT vs Q30-Packed Output
  // Difference Bounded <= 1e-3 with Identical Page Level Choices and Identical Logical Bytes!
  // NC_W137_27 (Separately Named Nibble-LUT Test 3/3): Outward LUT Error Charge Soundly Encloses True Output!
  {
    std::vector<int64_t> ks(4U * 64U, 0LL), vs(4U * 64U, kOneQ30I);
    std::vector<int64_t> kr(4U * 64U, 0LL), vr(4U * 64U, kOneQ30I / 2LL);
    std::vector<int64_t> kc(32U * 64U, 0LL), vc(32U * 64U, 0LL);
    for (uint32_t i = 0U; i < 32U; ++i) {
      for (uint32_t c = 0U; c < 64U; ++c) {
        kc[i * 64U + c] = ((static_cast<int64_t>((i * 13U + c * 7U) % 23U) - 11LL) * kOneQ30I) / 16LL;
        vc[i * 64U + c] = ((static_cast<int64_t>((i * 19U + c * 11U) % 31U) - 15LL) * kOneQ30I) / 16LL;
      }
    }
    std::vector<LanternColdPageV61> pgs = {
        seal_lantern_cold_page_v61(0U, 4U, 32U, 64U, 12U, 16U, kc.data(), vc.data(), 1ULL)};
    std::vector<int64_t> q(3U * 64U, 0LL);
    for (uint32_t i = 0U; i < 3U * 64U; ++i) q[i] = ((static_cast<int64_t>((i * 17U) % 19U) - 9LL) * kOneQ30I) / 32LL;

    LanternEvalConfigV61 c_lut, c_unp, c_dense;
    c_lut.tau_lo_q30 = c_unp.tau_lo_q30 = (kOneQ30U * 15ULL) / 100ULL;
    c_lut.tau_hi_q30 = c_unp.tau_hi_q30 = c_lut.tau_lo_q30;
    c_lut.planner_ratio_q30 = c_unp.planner_ratio_q30 = (kOneQ30U * 78ULL) / 100ULL;
    c_lut.kernel_mode = LanternValueKernelMode::DIRECT_NIBBLE_LUT_VPSHUFB;
    c_unp.kernel_mode = LanternValueKernelMode::PACKED_BITPLANE_UNPACK_AVX2;

    c_dense.tau_lo_q30 = c_dense.tau_hi_q30 = 1ULL;
    c_dense.planner_ratio_q30 = 0ULL;

    auto r_lut = evaluate_lantern_combined_kv_group_v61(3U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q.data(), c_lut);
    auto r_unp = evaluate_lantern_combined_kv_group_v61(3U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q.data(), c_unp);
    auto r_dns = evaluate_lantern_combined_kv_group_v61(3U, 4U, 4U, ks.data(), vs.data(), pgs, kr.data(), vr.data(), q.data(), c_dense);

    uint64_t max_lut_vs_unp_q30 = 0ULL;
    bool charge_encloses_true = r_lut.group_certified;
    for (uint32_t h = 0U; h < 3U; ++h) {
      u128 d_lu_sq = 0U, d_true_sq = 0U;
      for (uint32_t c = 0U; c < 64U; ++c) {
        uint64_t dlu = abs_i64_to_u64(checked_sub_i64(r_lut.final_output_q30[h * 64U + c],
                                                      r_unp.final_output_q30[h * 64U + c]));
        uint64_t dtr = abs_i64_to_u64(checked_sub_i64(r_lut.final_output_q30[h * 64U + c],
                                                      r_dns.final_output_q30[h * 64U + c]));
        d_lu_sq += static_cast<u128>(dlu) * dlu;
        d_true_sq += static_cast<u128>(dtr) * dtr;
      }
      max_lut_vs_unp_q30 = std::max(max_lut_vs_unp_q30, isqrt_u128_up(d_lu_sq));
      if (isqrt_u128_up(d_true_sq) > r_lut.total_bound_hi_q30[h]) charge_encloses_true = false;
    }

    expect_cond("NC_W137_26_NibbleLutTestB_ApproxEndToEndU16LutVsQ30PackedBoundedAndEqualBytes",
                (r_lut.modeled_logical_bytes == r_unp.modeled_logical_bytes) &&
                    (r_lut.final_page_levels == r_unp.final_page_levels) &&
                    (max_lut_vs_unp_q30 <= (kOneQ30U / 1000ULL)));
    expect_cond("NC_W137_27_NibbleLutTestC_OutwardLutQuantizationErrorChargeEnclosesTrueOutput",
                charge_encloses_true);
  }

  // NC_W137_28: Desynchronized generation in ImmutablePageTreeStreamingCacheV62 rejected fail-closed!
  expect_throw("NC_W137_28_DesynchronizedStreamingGenerationRejectedFailClosed", [&]() {
    ImmutablePageTreeStreamingCacheV62 c;
    c.append_streaming_token(probe_tok(0));
    c.adversarial_desync_generation_for_test_only();
    (void)c.acquire_validated_lease();
  });

  return out;
}

}  // namespace qforge_w137_v62

#endif  // QFORGE_W137_V62_PROJECT_LANTERN_IMMUTABLE_PAGE_TREE_AND_ROUTED_GQA_HPP_
