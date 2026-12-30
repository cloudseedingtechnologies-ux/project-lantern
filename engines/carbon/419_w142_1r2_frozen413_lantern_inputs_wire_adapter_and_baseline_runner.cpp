// 419_w142_1r2_frozen413_lantern_inputs_wire_adapter_and_baseline_runner.cpp
// Wave 142.1 Correction Branch — Step 1 Frozen Baseline Adapter & Runner for Unmodified 413_.hpp
//   - Links ONLY unmodified 413_w142_1_v72_1_repaired_u192_q112_divider_kulisch2304_and_joint_centroid_engine.hpp
//     (SHA-256 7bef69b52f1c8a549dd02a56779729d3908d7a20c4d4b3813173f6173c83b8fa).
//   - Strictly 0 <cmath>/<cfenv>/<cassert>, 0 libm.so / GMP ELF dependencies, 0 bare assertions.
//   - Does NOT execute archived 407_.hpp as a separate baseline; invokes only route_progressive_gate_v72_1.
//   - Verifies inputs.dat (618 x 33,920 B, SHA-256 28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167),
//     fixtures.csv, and wire.bin (8 length-prefixed packets/frame), decodes wire.bin packets back to stored
//     BF16 words and establishes exact 16-bit word equality across all 132 x 64 K and 132 x 64 V coordinates
//     before pairing, and evaluates all 3,708 (fixture, mode, selective_fallback) requests separately under
//     default quarantine (false) and extra quarantine (true), recording complete proof provenance, native
//     weight intervals/sums/carry decisions, nominal_y, actual returned_z raw bits + binary64 widening, and
//     separate pre-output vs output budget diagnostics.

#include "413_w142_1_v72_1_repaired_u192_q112_divider_kulisch2304_and_joint_centroid_engine.hpp"

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

namespace {

using qforge_w140_v68::ProgressiveWireLinkV68;
using qforge_w140_v68::bf16_word_to_f32_v68;
using qforge_w140_v68::decode_progressive_value_page_fast_v68;
using qforge_w140_v68::decode_v63_offset_page_v68;
using qforge_w140_v68::f32_to_bf16_rne_word_v68;
using qforge_w140_v68::f32_to_bits_v68;
using qforge_w140_v68::f64_to_bits_v68;
using qforge_w140_v68::kProgLevelsBitsV68;
using qforge_w140_v68::unpack_msb_bitplanes_fast_v68;
using qforge_w141_v71::ReturnQuantModeV71;
using qforge_w142_v72::f64_to_bf16_single_step_rne_word_v72;
using qforge_w142_v72::sha256_bytes_v72;
using qforge_w142_v72_1::CertStatusV72_1;
using qforge_w142_v72_1::GateV72_1Config;
using qforge_w142_v72_1::U128;
using qforge_w142_v72_1::U192V72_1;

struct FixtureMetaRow {
  int index = -1;
  std::string stored_sha256;
  std::string query_sha256;
  std::string wire_sha256;
  size_t wire_offset = 0U;
  size_t wire_bytes = 0U;
};

uint32_t read_u32_le(const uint8_t* p) noexcept {
  return static_cast<uint32_t>(p[0]) |
         (static_cast<uint32_t>(p[1]) << 8U) |
         (static_cast<uint32_t>(p[2]) << 16U) |
         (static_cast<uint32_t>(p[3]) << 24U);
}

uint16_t read_u16_le(const uint8_t* p) noexcept {
  return static_cast<uint16_t>(p[0]) | (static_cast<uint16_t>(p[1]) << 8U);
}

std::string hex_u64(uint64_t v) {
  char buf[17]{};
  std::snprintf(buf, sizeof(buf), "%016llx", static_cast<unsigned long long>(v));
  return std::string(buf);
}

std::string hex_u32(uint32_t v) {
  char buf[9]{};
  std::snprintf(buf, sizeof(buf), "%08x", static_cast<unsigned>(v));
  return std::string(buf);
}

std::string hex_u16(uint16_t v) {
  char buf[5]{};
  std::snprintf(buf, sizeof(buf), "%04x", static_cast<unsigned>(v));
  return std::string(buf);
}

std::string hex_u128(U128 v) {
  const uint64_t hi = static_cast<uint64_t>(v >> 64U);
  const uint64_t lo = static_cast<uint64_t>(v);
  return hex_u64(hi) + hex_u64(lo);
}

std::string hex_u192(const U192V72_1& v) {
  return hex_u64(v.hi) + hex_u128(v.lo);
}

bool read_file_bytes(const std::string& path, std::vector<uint8_t>& out) {
  std::ifstream ifs(path, std::ios::binary);
  if (!ifs) return false;
  ifs.seekg(0, std::ios::end);
  const std::streamoff sz = ifs.tellg();
  if (sz < 0) return false;
  ifs.seekg(0, std::ios::beg);
  out.resize(static_cast<size_t>(sz));
  if (sz > 0) ifs.read(reinterpret_cast<char*>(out.data()), sz);
  return static_cast<bool>(ifs);
}

bool parse_fixtures_csv(const std::string& path, std::vector<FixtureMetaRow>& rows) {
  std::ifstream ifs(path);
  if (!ifs) return false;
  std::string line;
  if (!std::getline(ifs, line)) return false;
  rows.clear();
  while (std::getline(ifs, line)) {
    if (line.empty()) continue;
    if (line.back() == '\r') line.pop_back();
    std::vector<std::string> cols;
    size_t start = 0U;
    while (true) {
      const size_t pos = line.find(',', start);
      if (pos == std::string::npos) {
        cols.push_back(line.substr(start));
        break;
      }
      cols.push_back(line.substr(start, pos - start));
      start = pos + 1U;
    }
    if (cols.size() != 6U) return false;
    FixtureMetaRow r{};
    r.index = std::stoi(cols[0]);
    r.stored_sha256 = cols[1];
    r.query_sha256 = cols[2];
    r.wire_sha256 = cols[3];
    r.wire_offset = static_cast<size_t>(std::stoull(cols[4]));
    r.wire_bytes = static_cast<size_t>(std::stoull(cols[5]));
    rows.push_back(r);
  }
  return rows.size() == 618U;
}

bool unpack_8_wire_packets_and_verify_stored_equality(
    const uint8_t* frame_ptr,
    size_t frame_len,
    const uint8_t* rec_ptr,
    std::vector<std::vector<uint8_t>>& out_pkts,
    bool& out_words_equal) {
  out_pkts.clear();
  out_words_equal = false;
  size_t pos = 0U;
  for (int i = 0; i < 8; ++i) {
    if (pos + 4U > frame_len) return false;
    const uint32_t plen = read_u32_le(frame_ptr + pos);
    pos += 4U;
    if (pos + static_cast<size_t>(plen) > frame_len) return false;
    out_pkts.emplace_back(frame_ptr + pos, frame_ptr + pos + static_cast<size_t>(plen));
    pos += static_cast<size_t>(plen);
  }
  if (pos != frame_len) return false;
  if (out_pkts[0].size() != 1024U || out_pkts[1].size() != 832U) return false;

  // Verify hot K (4*64 BF16) and hot V (4*64 BF16) in pkt0 against inputs.dat
  const uint8_t* in_k_bytes = rec_ptr + 128U;
  const uint8_t* in_v_bytes = rec_ptr + 128U + 132U * 128U;
  if (std::memcmp(out_pkts[0].data(), in_k_bytes, 512U) != 0) return true;
  if (std::memcmp(out_pkts[0].data() + 512U, in_v_bytes, 512U) != 0) return true;

  // Decode cold K (pkt2) to 8,192 BF16 words
  std::vector<uint16_t> dec_cold_k(8192U, 0U);
  if (!decode_v63_offset_page_v68(out_pkts[2].data(), static_cast<int>(out_pkts[2].size()), dec_cold_k.data())) {
    return true;
  }
  for (size_t i = 0U; i < 8192U; ++i) {
    if (dec_cold_k[i] != read_u16_le(in_k_bytes + 512U + 2U * i)) return true;
  }

  // Decode cold V (pkt1 + pkt3..7) to 8,192 BF16 words
  const uint8_t* hb = out_pkts[1].data();
  const uint8_t top = hb[0];
  const uint8_t nexc = hb[1];
  const bool has_exc = (nexc != 255U);
  const int n_exc = has_exc ? static_cast<int>(nexc) : 0;
  double mean[64]{}, lut[16]{};
  std::memcpy(mean, hb + 26, 64U * sizeof(double));
  std::memcpy(lut, hb + 26 + 512, 16U * sizeof(double));
  std::pair<uint16_t, uint8_t> exc[8]{};
  for (int k = 0; k < n_exc; ++k) {
    uint16_t j = 0U;
    std::memcpy(&j, hb + 786 + 3 * k, 2U);
    exc[k] = {j, hb[786 + 3 * k + 2]};
  }
  std::vector<uint16_t> codes_p(8192U, 0U);
  for (int s_idx = 1; s_idx <= 5; ++s_idx) {
    if (s_idx == 5 && has_exc) continue;
    if (!unpack_msb_bitplanes_fast_v68(
            out_pkts[static_cast<size_t>(2 + s_idx)].data(),
            out_pkts[static_cast<size_t>(2 + s_idx)].size(),
            kProgLevelsBitsV68[s_idx - 1],
            kProgLevelsBitsV68[s_idx],
            codes_p.data())) {
      return true;
    }
  }
  std::vector<double> dec_v_f64(8192U, 0.0);
  decode_progressive_value_page_fast_v68(codes_p.data(), 16, mean, top, lut, has_exc, exc, n_exc, dec_v_f64.data());
  for (size_t i = 0U; i < 8192U; ++i) {
    const uint16_t vw = f32_to_bf16_rne_word_v68(static_cast<float>(dec_v_f64[i]));
    if (vw != read_u16_le(in_v_bytes + 512U + 2U * i)) return true;
  }
  out_words_equal = true;
  return true;
}

const char* status_name_v72_1(CertStatusV72_1 s) noexcept {
  switch (s) {
    case CertStatusV72_1::kCertifiedFastPath: return "CertifiedFastPath";
    case CertStatusV72_1::kCertifiedUniformExactFallback: return "CertifiedUniformExactFallback";
    case CertStatusV72_1::kCertifiedRepairedKulischU192Q112: return "CertifiedRepairedKulischU192Q112";
    case CertStatusV72_1::kQuarantinedTier1BHold: return "QuarantinedTier1BHold";
    case CertStatusV72_1::kUncertifiedRefused: return "UncertifiedRefused";
    case CertStatusV72_1::kInvalidInput: return "InvalidInput";
  }
  return "Unknown";
}

const char* mode_name(ReturnQuantModeV71 m) noexcept {
  switch (m) {
    case ReturnQuantModeV71::kReturnFP64: return "FP64";
    case ReturnQuantModeV71::kReturnFP32: return "FP32";
    case ReturnQuantModeV71::kReturnBF16: return "BF16";
  }
  return "Unknown";
}

// Reconstruct native Frozen-413 weight-interval & carry provenance for audit logging without modifying 413_.hpp:
struct Frozen413WeightProvenance {
  std::string proof_semantics;
  std::string proof_digest_sha256;
  bool tier1b_nom_hi_u128_carry_wrapped = false;
  bool ordered_e_intervals = true;
  bool ordered_sum_interval = true;
  bool ordered_w_intervals = true;
  bool partition_of_unity_passed = false;
  std::string sum_lo_repr;
  std::string sum_hi_repr;
  std::string w0_lo_repr;
  std::string w0_hi_repr;
  std::string w0_mid_repr;
  std::string w0_rad_repr;
};

Frozen413WeightProvenance trace_frozen413_weight_provenance(
    CertStatusV72_1 st,
    bool fallback_on,
    bool quarantine_on,
    const float* q_f32,
    const uint16_t* k_bf16) {
  Frozen413WeightProvenance p{};
  constexpr int T = 132;
  double qd[64]{};
  for (int c = 0; c < 64; ++c) qd[c] = static_cast<double>(q_f32[c]);
  std::vector<double> all_k(static_cast<size_t>(T) * 64U, 0.0);
  for (int i = 0; i < T * 64; ++i) all_k[static_cast<size_t>(i)] = static_cast<double>(bf16_word_to_f32_v68(k_bf16[i]));

  if (st == CertStatusV72_1::kCertifiedFastPath) {
    p.proof_semantics = "frozen_413_fastpath_f64_interval";
    std::vector<double> wh, wr;
    bool unif = false;
    qforge_w142_v72::compute_outward_softmax_f64_v72(T, qd, all_k.data(), 1.0, 0.0, 0.0, wh, wr, unif);
    const double wl0 = (wh[0] > wr[0]) ? (wh[0] - wr[0]) : 0.0;
    const double wh0 = wh[0] + wr[0];
    p.w0_lo_repr = hex_u64(f64_to_bits_v68(wl0));
    p.w0_hi_repr = hex_u64(f64_to_bits_v68(wh0));
    p.w0_mid_repr = hex_u64(f64_to_bits_v68(wh[0]));
    p.w0_rad_repr = hex_u64(f64_to_bits_v68(wr[0]));
    double s_lo = 0.0, s_hi = 0.0;
    for (int t = 0; t < T; ++t) {
      const double lo_t = (wh[static_cast<size_t>(t)] > wr[static_cast<size_t>(t)])
                              ? (wh[static_cast<size_t>(t)] - wr[static_cast<size_t>(t)])
                              : 0.0;
      const double hi_t = wh[static_cast<size_t>(t)] + wr[static_cast<size_t>(t)];
      if (lo_t > hi_t) p.ordered_w_intervals = false;
      s_lo += lo_t;
      s_hi += hi_t;
    }
    p.sum_lo_repr = hex_u64(f64_to_bits_v68(s_lo));
    p.sum_hi_repr = hex_u64(f64_to_bits_v68(s_hi));
    p.ordered_sum_interval = (s_lo <= s_hi);
    p.partition_of_unity_passed = (s_lo <= 1.0 && 1.0 <= s_hi);
    std::vector<uint8_t> pbytes(static_cast<size_t>(T) * 16U, 0U);
    std::memcpy(pbytes.data(), wh.data(), static_cast<size_t>(T) * 8U);
    std::memcpy(pbytes.data() + static_cast<size_t>(T) * 8U, wr.data(), static_cast<size_t>(T) * 8U);
    p.proof_digest_sha256 = sha256_bytes_v72(pbytes.data(), pbytes.size()).hex();
    return p;
  }

  if (st == CertStatusV72_1::kCertifiedUniformExactFallback) {
    p.proof_semantics = "frozen_413_tier1a_uniform_bf16_320bit";
    p.sum_lo_repr = "132/132";
    p.sum_hi_repr = "132/132";
    p.w0_lo_repr = "1/132";
    p.w0_hi_repr = "1/132";
    p.w0_mid_repr = "1/132";
    p.w0_rad_repr = "0";
    p.partition_of_unity_passed = true;
    const char tag[] = "uniform_exact_1_over_132";
    p.proof_digest_sha256 = sha256_bytes_v72(reinterpret_cast<const uint8_t*>(tag), sizeof(tag) - 1U).hex();
    return p;
  }

  // Trace Tier-1B internal U192/Q112 state exactly as executed in 413_.hpp lines 329-456:
  if (fallback_on && !quarantine_on) {
    using qforge_w142_v72_1::Kulisch2304SuperaccV72_1;
    std::vector<Kulisch2304SuperaccV72_1> l_acc(static_cast<size_t>(T));
    int argmax_t = 0;
    for (int t = 0; t < T; ++t) {
      l_acc[static_cast<size_t>(t)].clear();
      for (int c = 0; c < 64; ++c) {
        l_acc[static_cast<size_t>(t)].add_f64_product(qd[c], all_k[static_cast<size_t>(t) * 64U + static_cast<size_t>(c)]);
      }
      if (t > 0) {
        Kulisch2304SuperaccV72_1 diff = l_acc[static_cast<size_t>(t)];
        const auto& ref = l_acc[static_cast<size_t>(argmax_t)];
        uint64_t carry = 1ULL;
        U128 c2 = 0U;
        for (size_t wi = 0U; wi < 36U; ++wi) {
          const U128 neg_w = U128(~ref.w[wi]) + U128(carry);
          carry = static_cast<uint64_t>(neg_w >> 64U);
          c2 = U128(diff.w[wi]) + U128(static_cast<uint64_t>(neg_w)) + (c2 >> 64U);
          diff.w[wi] = static_cast<uint64_t>(c2);
        }
        if (!diff.is_negative() && !diff.is_zero()) argmax_t = t;
      }
    }
    constexpr U128 kOneQ112 = (U128(1ULL) << 112U);
    std::vector<U128> e_lo(static_cast<size_t>(T), 0U), e_hi(static_cast<size_t>(T), 0U);
    U192V72_1 sum_lo{}, sum_hi{};
    const auto& l_max = l_acc[static_cast<size_t>(argmax_t)];
    for (int t = 0; t < T; ++t) {
      if (t == argmax_t) {
        e_lo[static_cast<size_t>(t)] = kOneQ112;
        e_hi[static_cast<size_t>(t)] = kOneQ112;
      } else {
        uint64_t gap_w[36]{};
        uint64_t carry = 1ULL;
        U128 c2 = 0U;
        for (size_t wi = 0U; wi < 36U; ++wi) {
          const U128 neg_w = U128(~l_acc[static_cast<size_t>(t)].w[wi]) + U128(carry);
          carry = static_cast<uint64_t>(neg_w >> 64U);
          c2 = U128(l_max.w[wi]) + U128(static_cast<uint64_t>(neg_w)) + (c2 >> 64U);
          gap_w[wi] = static_cast<uint64_t>(c2);
        }
        bool huge_gap = false;
        for (size_t wi = 20U; wi < 36U; ++wi) if (gap_w[wi] != 0ULL) huge_gap = true;
        if (!huge_gap && (gap_w[19] >> 16U) != 0ULL) huge_gap = true;
        if (huge_gap) {
          e_lo[static_cast<size_t>(t)] = 0U;
          e_hi[static_cast<size_t>(t)] = 1U;
        } else {
          bool low_nz = false;
          for (size_t wi = 0U; wi < 17U; ++wi) if (gap_w[wi] != 0ULL) low_nz = true;
          if ((gap_w[17] & 0xFFFFULL) != 0ULL) low_nz = true;
          const uint64_t g_lo64 = (gap_w[17] >> 16U) | (gap_w[18] << 48U);
          const uint64_t g_hi64 = (gap_w[18] >> 16U) | (gap_w[19] << 48U);
          const U128 nom_lo = (U128(g_hi64) << 64U) | U128(g_lo64);
          const U128 nom_hi = nom_lo + (low_nz ? 1U : 0U);
          if (low_nz && nom_hi == 0U) p.tier1b_nom_hi_u128_carry_wrapped = true;
          U128 d_hi = 0U, d_lo = 0U;
          qforge_w142_v72::exp_neg_q112_interval_v72(nom_hi, e_lo[static_cast<size_t>(t)], d_hi);
          qforge_w142_v72::exp_neg_q112_interval_v72(nom_lo, d_lo, e_hi[static_cast<size_t>(t)]);
        }
      }
      if (e_lo[static_cast<size_t>(t)] > e_hi[static_cast<size_t>(t)]) p.ordered_e_intervals = false;
      sum_lo.add_u128_checked(e_lo[static_cast<size_t>(t)]);
      sum_hi.add_u128_checked(e_hi[static_cast<size_t>(t)]);
    }
    p.ordered_sum_interval = (qforge_w142_v72_1::cmp_u192_v72_1(sum_lo, sum_hi) <= 0);
    p.sum_lo_repr = hex_u192(sum_lo);
    p.sum_hi_repr = hex_u192(sum_hi);
    std::vector<U128> wl(static_cast<size_t>(T), 0U), wh(static_cast<size_t>(T), 0U);
    for (int t = 0; t < T; ++t) {
      U128 fl_lo = 0U, cl_lo = 0U, fl_hi = 0U, cl_hi = 0U;
      bool ex_lo = false, ex_hi = false;
      qforge_w142_v72_1::div_q112_u192_floor_and_ceil_v72_1(e_lo[static_cast<size_t>(t)], sum_hi, fl_lo, cl_lo, ex_lo);
      if (qforge_w142_v72_1::cmp_u192_v72_1(U192V72_1::from_u128(e_hi[static_cast<size_t>(t)]), sum_lo) >= 0) {
        cl_hi = kOneQ112;
      } else {
        qforge_w142_v72_1::div_q112_u192_floor_and_ceil_v72_1(e_hi[static_cast<size_t>(t)], sum_lo, fl_hi, cl_hi, ex_hi);
      }
      wl[static_cast<size_t>(t)] = fl_lo;
      wh[static_cast<size_t>(t)] = cl_hi;
      if (fl_lo > cl_hi) p.ordered_w_intervals = false;
    }
    p.partition_of_unity_passed = qforge_w142_v72_1::verify_q112_partition_of_unity_v72_1(wl, wh);
    const U128 wm0 = (wl[0] >> 1U) + (wh[0] >> 1U) + ((wl[0] & wh[0]) & 1U);
    const U128 d_hi = (wh[0] > wm0) ? (wh[0] - wm0) : 0U;
    const U128 d_lo = (wm0 > wl[0]) ? (wm0 - wl[0]) : 0U;
    const U128 wr0 = (d_hi > d_lo) ? d_hi : d_lo;
    p.w0_lo_repr = hex_u128(wl[0]);
    p.w0_hi_repr = hex_u128(wh[0]);
    p.w0_mid_repr = hex_u128(wm0);
    p.w0_rad_repr = hex_u128(wr0);

    if (st == CertStatusV72_1::kCertifiedRepairedKulischU192Q112) {
      p.proof_semantics = "frozen_413_tier1b_kulisch2304_u192_q112";
      std::vector<uint8_t> pbytes(static_cast<size_t>(T) * 32U, 0U);
      std::memcpy(pbytes.data(), wl.data(), static_cast<size_t>(T) * 16U);
      std::memcpy(pbytes.data() + static_cast<size_t>(T) * 16U, wh.data(), static_cast<size_t>(T) * 16U);
      p.proof_digest_sha256 = sha256_bytes_v72(pbytes.data(), pbytes.size()).hex();
      return p;
    }
  }

  p.proof_semantics = (st == CertStatusV72_1::kQuarantinedTier1BHold)
                          ? "explicit_absence_quarantined_tier1b_hold"
                          : "explicit_absence_refused";
  p.proof_digest_sha256 = "";
  return p;
}

bool run_sweep(
    const std::string& payload_dir,
    bool quarantine_tier1b,
    const std::string& out_ndjson_path,
    const std::string& out_summary_path) {
  std::vector<uint8_t> inputs_dat, wire_bin;
  std::vector<FixtureMetaRow> fixtures;
  if (!read_file_bytes(payload_dir + "/inputs.dat", inputs_dat)) return false;
  if (!read_file_bytes(payload_dir + "/wire.bin", wire_bin)) return false;
  if (!parse_fixtures_csv(payload_dir + "/fixtures.csv", fixtures)) return false;

  const std::string inputs_sha = sha256_bytes_v72(inputs_dat.data(), inputs_dat.size()).hex();
  const std::string wire_all_sha = sha256_bytes_v72(wire_bin.data(), wire_bin.size()).hex();
  if (inputs_sha != "28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167") return false;
  if (wire_all_sha != "68698f5f223a1edf8e3dd478d31456a55a338ed1c8b17fc1f55f23cac20cfbdd") return false;
  if (inputs_dat.size() != 4U + 618U * 33920U || read_u32_le(inputs_dat.data()) != 618U) return false;

  std::ofstream ndj(out_ndjson_path, std::ios::binary);
  if (!ndj) return false;

  const ReturnQuantModeV71 modes[3] = {
      ReturnQuantModeV71::kReturnFP64,
      ReturnQuantModeV71::kReturnFP32,
      ReturnQuantModeV71::kReturnBF16};
  const bool switches[2] = {true, false};

  int total_requests = 0;
  int status_counts[6] = {0, 0, 0, 0, 0, 0};
  int box01_shrink_accepted = 0;
  int carry_wrap_declines = 0;
  int zero_returned_accepted = 0;

  for (size_t fi = 0U; fi < 618U; ++fi) {
    const FixtureMetaRow& fm = fixtures[fi];
    if (fm.index != static_cast<int>(fi)) return false;
    const uint8_t* rec_ptr = inputs_dat.data() + 4U + fi * 33920U;
    if (sha256_bytes_v72(rec_ptr, 33920U).hex() != fm.stored_sha256) return false;

    float q_f32[64]{};
    uint8_t q_le_bytes[256]{};
    for (int c = 0; c < 64; ++c) {
      const uint16_t qw = read_u16_le(rec_ptr + static_cast<size_t>(2 * c));
      const uint32_t qbits = static_cast<uint32_t>(qw) << 16U;
      std::memcpy(&q_f32[c], &qbits, 4U);
      q_le_bytes[4 * c + 0] = static_cast<uint8_t>(qbits & 0xFFU);
      q_le_bytes[4 * c + 1] = static_cast<uint8_t>((qbits >> 8U) & 0xFFU);
      q_le_bytes[4 * c + 2] = static_cast<uint8_t>((qbits >> 16U) & 0xFFU);
      q_le_bytes[4 * c + 3] = static_cast<uint8_t>((qbits >> 24U) & 0xFFU);
    }
    if (sha256_bytes_v72(q_le_bytes, 256U).hex() != fm.query_sha256) return false;

    if (fm.wire_offset + fm.wire_bytes > wire_bin.size()) return false;
    const uint8_t* wf_ptr = wire_bin.data() + fm.wire_offset;
    if (sha256_bytes_v72(wf_ptr, fm.wire_bytes).hex() != fm.wire_sha256) return false;

    std::vector<std::vector<uint8_t>> pkts;
    bool words_equal = false;
    if (!unpack_8_wire_packets_and_verify_stored_equality(wf_ptr, fm.wire_bytes, rec_ptr, pkts, words_equal) ||
        !words_equal) {
      return false;
    }

    uint16_t k_words[132 * 64]{};
    for (int i = 0; i < 132 * 64; ++i) k_words[i] = read_u16_le(rec_ptr + 128U + static_cast<size_t>(2 * i));

    for (int mi = 0; mi < 3; ++mi) {
      for (int si = 0; si < 2; ++si) {
        const ReturnQuantModeV71 qmode = modes[mi];
        const bool fb_on = switches[si];

        ProgressiveWireLinkV68 link(pkts);
        GateV72_1Config cfg{};
        cfg.v72.v71.return_quant = qmode;
        cfg.v72.v71.enable_l3_gram_trailer = false;
        cfg.v72.enable_tier1_selective_fallback = fb_on;
        cfg.quarantine_tier1b_hold = quarantine_tier1b;

        const auto route_res = qforge_w142_v72_1::route_progressive_gate_v72_1(link, 1, 1, q_f32, 0.1, cfg);
        const CertStatusV72_1 st = route_res.head_status_v72_1.empty()
                                       ? CertStatusV72_1::kInvalidInput
                                       : route_res.head_status_v72_1[0];
        const int st_i = static_cast<int>(st);
        if (st_i >= 0 && st_i < 6) ++status_counts[st_i];

        const bool ok = route_res.res72.base.ok;
        bool z_shrunk_from_rne_y = false;
        if (ok && route_res.res72.base.nominal_y.size() == 64U && route_res.res72.base.returned_z.size() == 64U) {
          for (int c = 0; c < 64; ++c) {
            const double y_rne = qforge_w142_v72::quantize_return_coord_single_step_v72(
                route_res.res72.base.nominal_y[static_cast<size_t>(c)], qmode);
            if (f64_to_bits_v68(y_rne) != f64_to_bits_v68(route_res.res72.base.returned_z[static_cast<size_t>(c)])) {
              z_shrunk_from_rne_y = true;
            }
          }
        }
        const bool used_box01_eff = route_res.res72.base.used_box01_on_any_head || z_shrunk_from_rne_y;
        if (ok && used_box01_eff) ++box01_shrink_accepted;

        const auto prov = trace_frozen413_weight_provenance(st, fb_on, quarantine_tier1b, q_f32, k_words);
        if (prov.tier1b_nom_hi_u128_carry_wrapped && !ok) ++carry_wrap_declines;

        const auto bgt = route_res.res72.head_budget.empty()
                             ? qforge_w142_v72::TelescopingErrorBudgetV72{}
                             : route_res.res72.head_budget[0];
        const double e_pre = bgt.total_pre_output_hi();

        std::string nom_hex, ret_f64_hex, ret_native_hex;
        bool all_z_zero = true;
        if (ok && route_res.res72.base.nominal_y.size() == 64U && route_res.res72.base.returned_z.size() == 64U) {
          for (int c = 0; c < 64; ++c) {
            const double yv = route_res.res72.base.nominal_y[static_cast<size_t>(c)];
            const double zv = route_res.res72.base.returned_z[static_cast<size_t>(c)];
            if (zv != 0.0) all_z_zero = false;
            nom_hex += hex_u64(f64_to_bits_v68(yv));
            ret_f64_hex += hex_u64(f64_to_bits_v68(zv));
            if (qmode == ReturnQuantModeV71::kReturnFP64) {
              ret_native_hex += hex_u64(f64_to_bits_v68(zv));
            } else if (qmode == ReturnQuantModeV71::kReturnFP32) {
              ret_native_hex += hex_u32(f32_to_bits_v68(static_cast<float>(zv)));
            } else {
              ret_native_hex += hex_u16(f64_to_bf16_single_step_rne_word_v72(zv));
            }
          }
          if (all_z_zero) ++zero_returned_accepted;
        }

        ndj << "{\"req_id\":" << total_requests
            << ",\"index\":" << fm.index
            << ",\"stored_sha256\":\"" << fm.stored_sha256 << "\""
            << ",\"query_sha256\":\"" << fm.query_sha256 << "\""
            << ",\"wire_sha256\":\"" << fm.wire_sha256 << "\""
            << ",\"wire_words_eq\":true"
            << ",\"mode\":\"" << mode_name(qmode) << "\""
            << ",\"fallback\":" << (fb_on ? "true" : "false")
            << ",\"quarantine_tier1b\":" << (quarantine_tier1b ? "true" : "false")
            << ",\"ok\":" << (ok ? "true" : "false")
            << ",\"status_code\":" << st_i
            << ",\"status\":\"" << status_name_v72_1(st) << "\""
            << ",\"used_box01\":" << (used_box01_eff ? "true" : "false")
            << ",\"first_bits\":" << (route_res.res72.base.first_bits.empty() ? -1 : route_res.res72.base.first_bits[0])
            << ",\"final_bits\":" << (route_res.res72.base.final_bits.empty() ? -1 : route_res.res72.base.final_bits[0])
            << ",\"b_repr_bits\":\"" << hex_u64(f64_to_bits_v68(bgt.b_repr_hi)) << "\""
            << ",\"b_weight_bits\":\"" << hex_u64(f64_to_bits_v68(bgt.b_weight_hi)) << "\""
            << ",\"b_prog_bits\":\"" << hex_u64(f64_to_bits_v68(bgt.b_prog_hi)) << "\""
            << ",\"b_arith_bits\":\"" << hex_u64(f64_to_bits_v68(bgt.b_arith_hi)) << "\""
            << ",\"e_pre_bits\":\"" << hex_u64(f64_to_bits_v68(e_pre)) << "\""
            << ",\"b_output_bits\":\"" << hex_u64(f64_to_bits_v68(bgt.b_output_hi)) << "\""
            << ",\"proof_semantics\":\"" << prov.proof_semantics << "\""
            << ",\"proof_sha256\":\"" << prov.proof_digest_sha256 << "\""
            << ",\"carry_wrap\":" << (prov.tier1b_nom_hi_u128_carry_wrapped ? "true" : "false")
            << ",\"ord_e\":" << (prov.ordered_e_intervals ? "true" : "false")
            << ",\"ord_sum\":" << (prov.ordered_sum_interval ? "true" : "false")
            << ",\"ord_w\":" << (prov.ordered_w_intervals ? "true" : "false")
            << ",\"pou_ok\":" << (prov.partition_of_unity_passed ? "true" : "false")
            << ",\"sum_lo\":\"" << prov.sum_lo_repr << "\""
            << ",\"sum_hi\":\"" << prov.sum_hi_repr << "\""
            << ",\"w0_lo\":\"" << prov.w0_lo_repr << "\""
            << ",\"w0_hi\":\"" << prov.w0_hi_repr << "\""
            << ",\"w0_mid\":\"" << prov.w0_mid_repr << "\""
            << ",\"w0_rad\":\"" << prov.w0_rad_repr << "\""
            << ",\"nominal_y_f64_hex\":\"" << nom_hex << "\""
            << ",\"returned_z_native_hex\":\"" << ret_native_hex << "\""
            << ",\"returned_z_f64_hex\":\"" << ret_f64_hex << "\"}\n";
        ++total_requests;
      }
    }
  }
  ndj.close();

  std::vector<uint8_t> ndj_bytes;
  if (!read_file_bytes(out_ndjson_path, ndj_bytes)) return false;
  const std::string ndj_sha = sha256_bytes_v72(ndj_bytes.data(), ndj_bytes.size()).hex();

  std::ofstream sumf(out_summary_path, std::ios::binary);
  if (!sumf) return false;
  sumf << "{\n"
       << "  \"branch\": \"frozen_413_original_candidate\",\n"
       << "  \"header_413_sha256\": \"7bef69b52f1c8a549dd02a56779729d3908d7a20c4d4b3813173f6173c83b8fa\",\n"
       << "  \"inputs_dat_sha256\": \"" << inputs_sha << "\",\n"
       << "  \"wire_bin_sha256\": \"" << wire_all_sha << "\",\n"
       << "  \"quarantine_tier1b_hold\": " << (quarantine_tier1b ? "true" : "false") << ",\n"
       << "  \"total_requests\": " << total_requests << ",\n"
       << "  \"certified_fast_path\": " << status_counts[0] << ",\n"
       << "  \"certified_tier1a_uniform\": " << status_counts[1] << ",\n"
       << "  \"certified_tier1b_kulisch\": " << status_counts[2] << ",\n"
       << "  \"quarantined_tier1b_hold_count\": " << status_counts[3] << ",\n"
       << "  \"uncertified_refused\": " << status_counts[4] << ",\n"
       << "  \"invalid_input\": " << status_counts[5] << ",\n"
       << "  \"box01_shrink_accepted\": " << box01_shrink_accepted << ",\n"
       << "  \"tier1b_nom_hi_carry_wrap_declines\": " << carry_wrap_declines << ",\n"
       << "  \"zero_vector_accepted\": " << zero_returned_accepted << ",\n"
       << "  \"ndjson_bytes\": " << ndj_bytes.size() << ",\n"
       << "  \"ndjson_sha256\": \"" << ndj_sha << "\",\n"
       << "  \"real_V72_qualification\": \"HOLD\"\n"
       << "}\n";
  return true;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc != 5) {
    std::fprintf(stderr, "Usage: %s <payload_dir> <quarantine:0|1> <out_ndjson> <out_summary_json>\n", argv[0]);
    return 2;
  }
  const std::string payload_dir = argv[1];
  const bool q_on = (std::strcmp(argv[2], "1") == 0);
  if (!q_on && std::strcmp(argv[2], "0") != 0) return 2;
  if (!run_sweep(payload_dir, q_on, argv[3], argv[4])) {
    std::fprintf(stderr, "Frozen-413 baseline sweep failed!\n");
    return 1;
  }
  return 0;
}
