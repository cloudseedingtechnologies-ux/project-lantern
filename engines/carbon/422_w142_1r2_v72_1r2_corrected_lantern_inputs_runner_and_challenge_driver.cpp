// 422_w142_1r2_v72_1r2_corrected_lantern_inputs_runner_and_challenge_driver.cpp
// Wave 142.1 Correction Branch (Gate V72.1r2) — Corrected Branch Runner & Hardware Rounding-Mode Driver
//   - Links ONLY 421_w142_1r2_v72_1r2_quarantined407_subnormal_exp_u192_gap_carry_shrunk_diag_and_centroid_engine.hpp
//     (archived 407_.hpp and frozen 413_.hpp are never included or compiled in this binary).
//   - Strictly 0 <cmath>, 0 <cfenv>, 0 <cassert>, 0 libm.so / GMP ELF symbols, 0 bare assertions.
//   - Modes:
//       1. `--selftest <out_json>`: Runs 28 fresh NC_W142_1R2_01..28 negative controls, verifies 100%
//          bit-identical routing & interval outputs across all 4 x86-64 MXCSR rounding modes (RNE, RDN,
//          RUP, RTZ) via inline MXCSR control without <cfenv>/libm, and emits Challenge-3 witness records.
//       2. `--tier1b-challenge2-audit <payload_dir> <out_json>`: Directly evaluates Repaired Tier-1B
//          `run_tier1b_kulisch2304_u192_gap_q112_head_v72_1r2` across all 384 near-65536 physical fixtures
//          in `payload/inputs.dat` x 3 output modes = 1,152 evaluations (including #24 [g = 65536],
//          #26 [g = 65536 - 2^-112], #28 [g = 65536 - 2^-113], #30 [g = 65536 - 2^-120], and all 288
//          previously-wrapped requests), proving 1,152/1,152 ordered intervals, Partition-of-Unity pass,
//          and exact recovery.
//       3. `<payload_dir> <quarantine:0|1> <out_ndjson> <out_summary_json>`: Evaluates all 3,708
//          LanternInputs requests (618 fixtures incl. 48 repeats x 3 formats FP64/FP32/BF16 x 2 fallback
//          switches) on the corrected V72.1r2 branch, keeping default (0) and extra quarantine (1) matrices
//          separate from each other and strictly separate from the Frozen-413 baseline records.

#include "421_w142_1r2_v72_1r2_quarantined407_subnormal_exp_u192_gap_carry_shrunk_diag_and_centroid_engine.hpp"

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

#if defined(__x86_64__) || defined(_M_X64)
#include <immintrin.h>
#endif

namespace {

using namespace qforge_w142_1r2;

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

std::string hex_bytes(const uint8_t* p, size_t n) {
  static constexpr char kHex[] = "0123456789abcdef";
  std::string s(2U * n, '0');
  for (size_t i = 0U; i < n; ++i) {
    s[2U * i] = kHex[(p[i] >> 4U) & 0xFU];
    s[2U * i + 1U] = kHex[p[i] & 0xFU];
  }
  return s;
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

  const uint8_t* in_k_bytes = rec_ptr + 128U;
  const uint8_t* in_v_bytes = rec_ptr + 128U + 132U * 128U;
  if (std::memcmp(out_pkts[0].data(), in_k_bytes, 512U) != 0) return true;
  if (std::memcmp(out_pkts[0].data() + 512U, in_v_bytes, 512U) != 0) return true;

  std::vector<uint16_t> dec_cold_k(8192U, 0U);
  if (!decode_v63_offset_page_v72_1r2(out_pkts[2].data(), static_cast<int>(out_pkts[2].size()), dec_cold_k.data())) {
    return true;
  }
  for (size_t i = 0U; i < 8192U; ++i) {
    if (dec_cold_k[i] != read_u16_le(in_k_bytes + 512U + 2U * i)) return true;
  }

  const uint8_t* hb = out_pkts[1].data();
  const uint8_t top = hb[0];
  const uint8_t nexc = hb[1];
  const bool has_exc = (nexc != 255U);
  const int n_exc = has_exc ? static_cast<int>(nexc) : 0;
  if (n_exc > 8) return true;
  double mean[64]{}, lut[16]{};
  std::memcpy(mean, hb + 26, 64U * sizeof(double));
  std::memcpy(lut, hb + 26 + 512, 16U * sizeof(double));
  std::pair<uint16_t, uint8_t> exc[8]{};
  for (int k = 0; k < n_exc; ++k) {
    const uint16_t j = read_u16_le(hb + 786 + 3 * k);
    exc[k] = {j, hb[786 + 3 * k + 2]};
  }
  std::vector<uint16_t> codes_p(8192U, 0U);
  for (int s_idx = 1; s_idx <= 5; ++s_idx) {
    if (s_idx == 5 && has_exc) continue;
    if (!unpack_msb_bitplanes_v72_1r2(
            out_pkts[static_cast<size_t>(2 + s_idx)].data(),
            out_pkts[static_cast<size_t>(2 + s_idx)].size(),
            kProgLevelsBitsV72_1R2[s_idx - 1],
            kProgLevelsBitsV72_1R2[s_idx],
            codes_p.data())) {
      return true;
    }
  }
  std::vector<double> dec_v_f64(8192U, 0.0);
  decode_progressive_value_page_v72_1r2(codes_p.data(), 16, mean, top, lut, has_exc, exc, n_exc, dec_v_f64.data());
  for (size_t i = 0U; i < 8192U; ++i) {
    const uint16_t vw = f64_to_bf16_single_step_rne_word_v72_1r2(dec_v_f64[i]);
    if (vw != read_u16_le(in_v_bytes + 512U + 2U * i)) return true;
  }
  out_words_equal = true;
  return true;
}

const char* status_name_v72_1r2(CertStatusV72_1R2 s) noexcept {
  switch (s) {
    case CertStatusV72_1R2::kCertifiedFastPathV72_1R2: return "CertifiedFastPathV72_1R2";
    case CertStatusV72_1R2::kCertifiedUniformExactFallbackV72_1R2: return "CertifiedUniformExactFallbackV72_1R2";
    case CertStatusV72_1R2::kCertifiedRepairedKulischU192Q112V72_1R2: return "CertifiedRepairedKulischU192Q112V72_1R2";
    case CertStatusV72_1R2::kQuarantinedTier1BHoldV72_1R2: return "QuarantinedTier1BHoldV72_1R2";
    case CertStatusV72_1R2::kUncertifiedRefusedV72_1R2: return "UncertifiedRefusedV72_1R2";
    case CertStatusV72_1R2::kInvalidInputV72_1R2: return "InvalidInputV72_1R2";
  }
  return "Unknown";
}

const char* mode_name_v72_1r2(ReturnQuantModeV72_1R2 m) noexcept {
  switch (m) {
    case ReturnQuantModeV72_1R2::kReturnFP64: return "FP64";
    case ReturnQuantModeV72_1R2::kReturnFP32: return "FP32";
    case ReturnQuantModeV72_1R2::kReturnBF16: return "BF16";
  }
  return "Unknown";
}

bool run_selftest_json(const std::string& out_path) {
  const auto nc = run_fresh_w142_1r2_negative_controls();
  if (!nc.all_fresh_w142_1r2_passed) return false;

  bool hw_rm_invariant = true;
#if defined(__x86_64__) || defined(_M_X64)
  {
    const unsigned int orig_mxcsr = _mm_getcsr();
    const unsigned int rm_flags[4] = {0x0000U, 0x2000U, 0x4000U, 0x6000U};
    std::string ref_digest[3];

    for (int rmi = 0; rmi < 4; ++rmi) {
      _mm_setcsr((orig_mxcsr & ~0x6000U) | rm_flags[rmi]);

      // Probe A: #64 subnormal FastPath
      std::vector<uint16_t> kA(132U * 64U, 0U), vA(132U * 64U, 0U);
      float qA[64]{}; qA[0] = 1.0f;
      kA[0] = f32_to_bf16_rne_word_v72_1r2(-712.0f);
      vA[0] = f32_to_bf16_rne_word_v72_1r2(1048576.0f);
      std::vector<std::vector<uint8_t>> pA;
      seal_stored_bf16_wire_packets_v72_1r2(4, 1, kA.data(), vA.data(), pA);
      ProgressiveWireLinkV72_1R2 lA(pA);
      GateV72_1R2Config cA{};
      const auto rA = route_progressive_gate_v72_1r2(lA, 1, 1, qA, 0.1, cA);

      // Probe B: #28 U192 carry Tier-1B witness (with +-2^60 V-cancellation forcing Tier-1B)
      std::vector<uint16_t> kB(132U * 64U, 0U), vB(132U * 64U, 0U);
      float qB[64]{};
      qB[0] = 256.0f;
      qB[1] = bits_to_f32_v72_1r2(static_cast<uint32_t>(-56 + 127) << 23U);
      qB[2] = bits_to_f32_v72_1r2(static_cast<uint32_t>(26 + 127) << 23U);
      const uint16_t w_256 = f32_to_bf16_rne_word_v72_1r2(256.0f);
      const uint16_t w_2p26 = f32_to_bf16_rne_word_v72_1r2(qB[2]);
      const uint16_t w_m57 = f32_to_bf16_rne_word_v72_1r2(bits_to_f32_v72_1r2(static_cast<uint32_t>(-57 + 127) << 23U));
      const uint16_t w_big60 = f32_to_bf16_rne_word_v72_1r2(bits_to_f32_v72_1r2(static_cast<uint32_t>(60 + 127) << 23U));
      const uint16_t w_one = f32_to_bf16_rne_word_v72_1r2(1.0f);
      for (int t = 0; t < 132; ++t) {
        kB[static_cast<size_t>(t) * 64U + 2] = w_2p26;
        vB[static_cast<size_t>(t) * 64U + 0] = w_one;
      }
      kB[0 * 64 + 0] = w_256; kB[1 * 64 + 0] = w_256; kB[4 * 64 + 0] = w_256;
      kB[2 * 64 + 1] = w_m57;
      vB[0 * 64 + 0] = w_big60;
      vB[1 * 64 + 0] = static_cast<uint16_t>(w_big60 | 0x8000U);
      vB[4 * 64 + 0] = f32_to_bf16_rne_word_v72_1r2(3.0f);
      std::vector<std::vector<uint8_t>> pB;
      seal_stored_bf16_wire_packets_v72_1r2(4, 1, kB.data(), vB.data(), pB);
      ProgressiveWireLinkV72_1R2 lB(pB);
      const auto rB = route_progressive_gate_v72_1r2(lB, 1, 1, qB, 0.1, cA);

      // Probe C: Challenge-3 BF16 shrunk retry witness
      std::vector<uint16_t> kC(132U * 64U, 0U), vC(132U * 64U, 0U);
      float qC[64]{}; qC[0] = 1.0f;
      kC[131 * 64] = f32_to_bf16_rne_word_v72_1r2(-1.0f);
      const uint16_t wp = 0x6e24U;
      vC[0] = wp; vC[64] = static_cast<uint16_t>(wp | 0x8000U);
      for (int t = 2; t < 132; ++t) {
        vC[static_cast<size_t>(t) * 64U] = f32_to_bf16_rne_word_v72_1r2(21.0f);
        for (int c = 1; c <= 15; ++c) vC[static_cast<size_t>(t) * 64U + static_cast<size_t>(c)] = f32_to_bf16_rne_word_v72_1r2(0.421875f);
      }
      std::vector<std::vector<uint8_t>> pC;
      seal_stored_bf16_wire_packets_v72_1r2(4, 1, kC.data(), vC.data(), pC);
      ProgressiveWireLinkV72_1R2 lC(pC);
      GateV72_1R2Config cC{}; cC.return_quant = ReturnQuantModeV72_1R2::kReturnBF16;
      const auto rC = route_progressive_gate_v72_1r2(lC, 1, 1, qC, 0.1, cC);

      auto summarize_res = [](const GateV72_1R2RouteResult& r) {
        return std::to_string(r.ok ? 1 : 0) + ":" +
               std::to_string(static_cast<int>(r.head_status[0])) + ":" +
               r.head_provenance[0].proof_sha256 + ":" +
               hex_u64_v72_1r2(f64_to_bits_v72_1r2(r.head_budget[0].b_weight_hi)) + ":" +
               hex_u64_v72_1r2(f64_to_bits_v72_1r2(r.head_budget[0].b_arith_hi)) + ":" +
               hex_u64_v72_1r2(f64_to_bits_v72_1r2(r.head_budget[0].b_output_hi)) + ":" +
               hex_bytes(r.returned_z_native_le_bytes[0].data(), r.returned_z_native_le_bytes[0].size());
      };

      const std::string dA = summarize_res(rA);
      const std::string dB = summarize_res(rB);
      const std::string dC = summarize_res(rC);
      if (rmi == 0) {
        ref_digest[0] = dA;
        ref_digest[1] = dB;
        ref_digest[2] = dC;
      } else {
        if (dA != ref_digest[0] || dB != ref_digest[1] || dC != ref_digest[2]) hw_rm_invariant = false;
      }
    }
    _mm_setcsr(orig_mxcsr);
  }
#endif
  if (!hw_rm_invariant) return false;

  std::vector<uint16_t> kC(132U * 64U, 0U), vC(132U * 64U, 0U);
  float qC[64]{}; qC[0] = 1.0f;
  kC[131 * 64] = f32_to_bf16_rne_word_v72_1r2(-1.0f);
  const uint16_t wp = 0x6e24U;
  vC[0] = wp; vC[64] = static_cast<uint16_t>(wp | 0x8000U);
  for (int t = 2; t < 132; ++t) {
    vC[static_cast<size_t>(t) * 64U] = f32_to_bf16_rne_word_v72_1r2(21.0f);
    for (int c = 1; c <= 15; ++c) vC[static_cast<size_t>(t) * 64U + static_cast<size_t>(c)] = f32_to_bf16_rne_word_v72_1r2(0.421875f);
  }
  std::vector<std::vector<uint8_t>> pC;
  seal_stored_bf16_wire_packets_v72_1r2(4, 1, kC.data(), vC.data(), pC);
  ProgressiveWireLinkV72_1R2 lC_no(pC), lC_yes(pC);
  GateV72_1R2Config cC_no{}, cC_yes{};
  cC_no.return_quant = ReturnQuantModeV72_1R2::kReturnBF16;
  cC_no.enable_l4_conditional_box01 = false;
  cC_yes.return_quant = ReturnQuantModeV72_1R2::kReturnBF16;
  cC_yes.enable_l4_conditional_box01 = true;
  const auto rC_no = route_progressive_gate_v72_1r2(lC_no, 1, 1, qC, 0.1, cC_no);
  const auto rC_yes = route_progressive_gate_v72_1r2(lC_yes, 1, 1, qC, 0.1, cC_yes);

  std::ofstream ofs(out_path, std::ios::binary);
  if (!ofs) return false;
  ofs << "{\n"
      << "  \"engine\": \"qforge_w142_1r2_v72_1r2\",\n"
      << "  \"archived_407_quarantined\": true,\n"
      << "  \"fresh_w142_1r2_controls_total\": " << nc.fresh_w142_1r2_controls_total << ",\n"
      << "  \"fresh_w142_1r2_controls_passed\": " << nc.fresh_w142_1r2_controls_passed << ",\n"
      << "  \"fresh_w142_1r2_pass_bitmask_hex\": \"0x" << hex_u64_v72_1r2(nc.fresh_w142_1r2_pass_bitmask) << "\",\n"
      << "  \"all_fresh_w142_1r2_passed\": " << (nc.all_fresh_w142_1r2_passed ? "true" : "false") << ",\n"
      << "  \"mxcsr_4_rounding_modes_bit_identical\": " << (hw_rm_invariant ? "true" : "false") << ",\n"
      << "  \"u192_max_universal_q112_terms_hex\": \"0x" << hex_u128_v72_1r2(kMaxUniversalU192Q112TermsV72_1R2) << "\",\n"
      << "  \"challenge3_bf16_retry_witness\": {\n"
      << "    \"unshrunk_ok\": " << (rC_no.ok ? "true" : "false") << ",\n"
      << "    \"shrunk_ok\": " << (rC_yes.ok ? "true" : "false") << ",\n"
      << "    \"used_box01_on_any_head\": " << (rC_yes.used_box01_on_any_head ? "true" : "false") << ",\n"
      << "    \"nominal_y0_bits\": \"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(rC_yes.nominal_y[0])) << "\",\n"
      << "    \"nominal_y1_bits\": \"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(rC_yes.nominal_y[1])) << "\",\n"
      << "    \"shrunk_z0_bits\": \"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(rC_yes.returned_z[0])) << "\",\n"
      << "    \"shrunk_z1_bits\": \"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(rC_yes.returned_z[1])) << "\",\n"
      << "    \"b_weight_bits\": \"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(rC_yes.head_budget[0].b_weight_hi)) << "\",\n"
      << "    \"b_arith_bits\": \"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(rC_yes.head_budget[0].b_arith_hi)) << "\",\n"
      << "    \"unshrunk_b_output_bits\": \"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(rC_no.head_budget[0].b_output_hi)) << "\",\n"
      << "    \"recomputed_shrunk_b_output_bits\": \"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(rC_yes.head_budget[0].b_output_hi)) << "\",\n"
      << "    \"returned_z_native_bf16_le_hex\": \"" << hex_bytes(rC_yes.returned_z_native_le_bytes[0].data(), rC_yes.returned_z_native_le_bytes[0].size()) << "\"\n"
      << "  },\n"
      << "  \"real_V72_qualification\": \"HOLD\"\n"
      << "}\n";
  return static_cast<bool>(ofs);
}

bool run_tier1b_direct_challenge2_audit(const std::string& payload_dir, const std::string& out_json_path) {
  std::vector<uint8_t> inputs_dat;
  if (!read_file_bytes(payload_dir + "/inputs.dat", inputs_dat)) return false;
  if (inputs_dat.size() != 4U + 618U * 33920U || read_u32_le(inputs_dat.data()) != 618U) return false;

  const ReturnQuantModeV72_1R2 modes[3] = {
      ReturnQuantModeV72_1R2::kReturnFP64,
      ReturnQuantModeV72_1R2::kReturnFP32,
      ReturnQuantModeV72_1R2::kReturnBF16};

  int near65536_total = 0;
  int near65536_certified = 0;
  int u192_carry_above_2p128_certified = 0;
  int qk_cancel_u192_carry_certified = 0;
  int all_intervals_ordered_and_pou = 0;
  std::string f24_sum_lo, f26_sum_lo, f28_sum_lo, f30_sum_lo;
  bool f24_ok = false, f26_ok = false, f28_ok = false, f30_ok = false;
  bool f28_carry = false, f30_carry = false;

  for (size_t fi = 0U; fi < 618U; ++fi) {
    const int core = static_cast<int>(fi % 103U);
    if (core >= 64) continue;
    const bool is_qk_cancel = ((core & 8) != 0);
    const uint8_t* rec_ptr = inputs_dat.data() + 4U + fi * 33920U;
    double q64[64]{};
    for (int c = 0; c < 64; ++c) q64[c] = bf16_word_to_f64_bits_v72_1r2(read_u16_le(rec_ptr + static_cast<size_t>(2 * c)));
    std::vector<double> k_rows(132U * 64U, 0.0), v_rows(132U * 64U, 0.0);
    for (int i = 0; i < 132 * 64; ++i) {
      k_rows[static_cast<size_t>(i)] = bf16_word_to_f64_bits_v72_1r2(read_u16_le(rec_ptr + 128U + static_cast<size_t>(2 * i)));
      v_rows[static_cast<size_t>(i)] = bf16_word_to_f64_bits_v72_1r2(read_u16_le(rec_ptr + 128U + 132U * 128U + static_cast<size_t>(2 * i)));
    }
    for (int mi = 0; mi < 3; ++mi) {
      ++near65536_total;
      double yh[64]{}, zh[64]{}, bw = 0.0, ba = 0.0;
      HeadWeightProvenanceV72_1R2 prov{};
      const bool ok = run_tier1b_kulisch2304_u192_gap_q112_head_v72_1r2(
          132, q64, k_rows.data(), v_rows.data(), 1.0, modes[mi], yh, zh, bw, ba, prov);
      TelescopingErrorBudgetV72_1R2 bgt{};
      bgt.b_weight_hi = bw;
      bgt.b_arith_hi = ba;
      const bool cert = ok && certify_returned_vector_scale_free_v72_1r2(bgt, yh, zh, 0.1);
      if (cert) ++near65536_certified;
      if (cert && prov.tier1b_u192_gap_carry_above_2p128) {
        ++u192_carry_above_2p128_certified;
        if (is_qk_cancel) ++qk_cancel_u192_carry_certified;
      }
      if (ok && prov.pre_use_gap_ordered && prov.pre_use_exp_ordered && prov.pre_use_sum_ordered &&
          prov.pre_use_weight_ordered && prov.pre_use_all_w_hi_pos && prov.partition_of_unity_passed) {
        ++all_intervals_ordered_and_pou;
      }
      if (mi == 0) {
        if (fi == 24U) { f24_ok = cert && (zh[0] == 1.0); f24_sum_lo = prov.sum_lo_repr; }
        if (fi == 26U) { f26_ok = cert && (zh[0] == 1.0); f26_sum_lo = prov.sum_lo_repr; }
        if (fi == 28U) { f28_ok = cert && (zh[0] == 1.0); f28_carry = prov.tier1b_u192_gap_carry_above_2p128; f28_sum_lo = prov.sum_lo_repr; }
        if (fi == 30U) { f30_ok = cert && (zh[0] == 1.0); f30_carry = prov.tier1b_u192_gap_carry_above_2p128; f30_sum_lo = prov.sum_lo_repr; }
      }
    }
  }

  std::ofstream ofs(out_json_path, std::ios::binary);
  if (!ofs) return false;
  ofs << "{\n"
      << "  \"near_65536_tier1b_direct_evals\": " << near65536_total << ",\n"
      << "  \"near_65536_tier1b_certified\": " << near65536_certified << ",\n"
      << "  \"u192_carry_above_2p128_evals_certified\": " << u192_carry_above_2p128_certified << ",\n"
      << "  \"frozen413_wrapped_288_recovered_in_tier1b\": " << qk_cancel_u192_carry_certified << ",\n"
      << "  \"all_intervals_ordered_and_pou_count\": " << all_intervals_ordered_and_pou << ",\n"
      << "  \"fixture_24_g_65536_ok\": " << (f24_ok ? "true" : "false") << ",\n"
      << "  \"fixture_26_g_65536_minus_2m112_ok\": " << (f26_ok ? "true" : "false") << ",\n"
      << "  \"fixture_28_g_65536_minus_2m113_ok\": " << (f28_ok ? "true" : "false") << ",\n"
      << "  \"fixture_28_u192_carry\": " << (f28_carry ? "true" : "false") << ",\n"
      << "  \"fixture_30_g_65536_minus_2m120_ok\": " << (f30_ok ? "true" : "false") << ",\n"
      << "  \"fixture_30_u192_carry\": " << (f30_carry ? "true" : "false") << ",\n"
      << "  \"fixture_24_sum_lo_u192\": \"" << f24_sum_lo << "\",\n"
      << "  \"fixture_26_sum_lo_u192\": \"" << f26_sum_lo << "\",\n"
      << "  \"fixture_28_sum_lo_u192\": \"" << f28_sum_lo << "\",\n"
      << "  \"fixture_30_sum_lo_u192\": \"" << f30_sum_lo << "\"\n"
      << "}\n";
  return (near65536_total == 1152 && near65536_certified == 1152 &&
          u192_carry_above_2p128_certified == 576 && qk_cancel_u192_carry_certified == 288 &&
          all_intervals_ordered_and_pou == 1152 &&
          f24_ok && f26_ok && f28_ok && f28_carry && f30_ok && f30_carry);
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

  const std::string inputs_sha = sha256_bytes_v72_1r2(inputs_dat.data(), inputs_dat.size()).hex();
  const std::string wire_all_sha = sha256_bytes_v72_1r2(wire_bin.data(), wire_bin.size()).hex();
  if (inputs_sha != "28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167") return false;
  if (wire_all_sha != "68698f5f223a1edf8e3dd478d31456a55a338ed1c8b17fc1f55f23cac20cfbdd") return false;
  if (inputs_dat.size() != 4U + 618U * 33920U || read_u32_le(inputs_dat.data()) != 618U) return false;

  std::ofstream ndj(out_ndjson_path, std::ios::binary);
  if (!ndj) return false;

  const ReturnQuantModeV72_1R2 modes[3] = {
      ReturnQuantModeV72_1R2::kReturnFP64,
      ReturnQuantModeV72_1R2::kReturnFP32,
      ReturnQuantModeV72_1R2::kReturnBF16};
  const bool switches[2] = {true, false};

  int total_requests = 0;
  int status_counts[6] = {0, 0, 0, 0, 0, 0};
  int box01_shrink_accepted = 0;
  int u192_gap_carry_recoveries = 0;
  int zero_returned_accepted = 0;
  int all_pre_use_gates_ok_on_accepted = 0;

  for (size_t fi = 0U; fi < 618U; ++fi) {
    const FixtureMetaRow& fm = fixtures[fi];
    if (fm.index != static_cast<int>(fi)) return false;
    const uint8_t* rec_ptr = inputs_dat.data() + 4U + fi * 33920U;
    if (sha256_bytes_v72_1r2(rec_ptr, 33920U).hex() != fm.stored_sha256) return false;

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
    if (sha256_bytes_v72_1r2(q_le_bytes, 256U).hex() != fm.query_sha256) return false;

    if (fm.wire_offset + fm.wire_bytes > wire_bin.size()) return false;
    const uint8_t* wf_ptr = wire_bin.data() + fm.wire_offset;
    if (sha256_bytes_v72_1r2(wf_ptr, fm.wire_bytes).hex() != fm.wire_sha256) return false;

    std::vector<std::vector<uint8_t>> pkts;
    bool words_equal = false;
    if (!unpack_8_wire_packets_and_verify_stored_equality(wf_ptr, fm.wire_bytes, rec_ptr, pkts, words_equal) ||
        !words_equal) {
      return false;
    }

    for (int mi = 0; mi < 3; ++mi) {
      for (int si = 0; si < 2; ++si) {
        const ReturnQuantModeV72_1R2 qmode = modes[mi];
        const bool fb_on = switches[si];

        ProgressiveWireLinkV72_1R2 link(pkts);
        GateV72_1R2Config cfg{};
        cfg.return_quant = qmode;
        cfg.enable_tier1_selective_fallback = fb_on;
        cfg.enable_l4_conditional_box01 = true;
        cfg.quarantine_tier1b_hold = quarantine_tier1b;

        const auto route_res = route_progressive_gate_v72_1r2(link, 1, 1, q_f32, 0.1, cfg);
        const CertStatusV72_1R2 st = route_res.head_status.empty()
                                         ? CertStatusV72_1R2::kInvalidInputV72_1R2
                                         : route_res.head_status[0];
        const int st_i = static_cast<int>(st);
        if (st_i >= 0 && st_i < 6) ++status_counts[st_i];

        const bool ok = route_res.ok;
        if (ok && route_res.used_box01_on_any_head) ++box01_shrink_accepted;

        const auto& prov = route_res.head_provenance[0];
        if (ok && prov.tier1b_u192_gap_carry_above_2p128) ++u192_gap_carry_recoveries;
        if (ok && prov.pre_use_gap_ordered && prov.pre_use_exp_ordered && prov.pre_use_sum_ordered &&
            prov.pre_use_weight_ordered && prov.pre_use_all_w_hi_pos && prov.partition_of_unity_passed) {
          ++all_pre_use_gates_ok_on_accepted;
        }

        const auto& bgt = route_res.head_budget[0];
        const double e_pre = bgt.total_pre_output_hi();

        std::string nom_hex, ret_f64_hex, ret_native_hex;
        bool all_z_zero = true;
        if (ok) {
          for (int c = 0; c < 64; ++c) {
            const double yv = route_res.nominal_y[static_cast<size_t>(c)];
            const double zv = route_res.returned_z[static_cast<size_t>(c)];
            if (zv != 0.0) all_z_zero = false;
            nom_hex += hex_u64_v72_1r2(f64_to_bits_v72_1r2(yv));
            ret_f64_hex += hex_u64_v72_1r2(f64_to_bits_v72_1r2(zv));
          }
          ret_native_hex = hex_bytes(
              route_res.returned_z_native_le_bytes[0].data(),
              route_res.returned_z_native_le_bytes[0].size());
          if (all_z_zero) ++zero_returned_accepted;
        }

        std::string min_whi_repr;
        if (!prov.fast_w_hi.empty()) {
          double mwh = prov.fast_w_hi[0];
          for (double v : prov.fast_w_hi) if (v < mwh) mwh = v;
          min_whi_repr = hex_u64_v72_1r2(f64_to_bits_v72_1r2(mwh));
        } else if (!prov.tier1b_w_hi_q112.empty()) {
          U128 mwh = prov.tier1b_w_hi_q112[0];
          for (U128 v : prov.tier1b_w_hi_q112) if (v < mwh) mwh = v;
          min_whi_repr = hex_u128_v72_1r2(mwh);
        }

        ndj << "{\"req_id\":" << total_requests
            << ",\"index\":" << fm.index
            << ",\"stored_sha256\":\"" << fm.stored_sha256 << "\""
            << ",\"query_sha256\":\"" << fm.query_sha256 << "\""
            << ",\"wire_sha256\":\"" << fm.wire_sha256 << "\""
            << ",\"wire_words_eq\":true"
            << ",\"archived_407_quarantined\":true"
            << ",\"mode\":\"" << mode_name_v72_1r2(qmode) << "\""
            << ",\"fallback\":" << (fb_on ? "true" : "false")
            << ",\"quarantine_tier1b\":" << (quarantine_tier1b ? "true" : "false")
            << ",\"ok\":" << (ok ? "true" : "false")
            << ",\"status_code\":" << st_i
            << ",\"status\":\"" << status_name_v72_1r2(st) << "\""
            << ",\"used_box01\":" << (route_res.used_box01_on_any_head ? "true" : "false")
            << ",\"first_bits\":" << route_res.first_bits[0]
            << ",\"final_bits\":" << route_res.final_bits[0]
            << ",\"b_repr_bits\":\"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(bgt.b_repr_hi)) << "\""
            << ",\"b_weight_bits\":\"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(bgt.b_weight_hi)) << "\""
            << ",\"b_prog_bits\":\"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(bgt.b_prog_hi)) << "\""
            << ",\"b_arith_bits\":\"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(bgt.b_arith_hi)) << "\""
            << ",\"e_pre_bits\":\"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(e_pre)) << "\""
            << ",\"b_output_bits\":\"" << hex_u64_v72_1r2(f64_to_bits_v72_1r2(bgt.b_output_hi)) << "\""
            << ",\"proof_semantics\":\"" << prov.proof_semantics << "\""
            << ",\"proof_sha256\":\"" << prov.proof_sha256 << "\""
            << ",\"u192_gap_carry\":" << (prov.tier1b_u192_gap_carry_above_2p128 ? "true" : "false")
            << ",\"ord_gap\":" << (prov.pre_use_gap_ordered ? "true" : "false")
            << ",\"ord_e\":" << (prov.pre_use_exp_ordered ? "true" : "false")
            << ",\"ord_sum\":" << (prov.pre_use_sum_ordered ? "true" : "false")
            << ",\"ord_w\":" << (prov.pre_use_weight_ordered ? "true" : "false")
            << ",\"all_whi_pos\":" << (prov.pre_use_all_w_hi_pos ? "true" : "false")
            << ",\"pou_ok\":" << (prov.partition_of_unity_passed ? "true" : "false")
            << ",\"sum_lo\":\"" << prov.sum_lo_repr << "\""
            << ",\"sum_hi\":\"" << prov.sum_hi_repr << "\""
            << ",\"w0_lo\":\"" << prov.w0_lo_repr << "\""
            << ",\"w0_hi\":\"" << prov.w0_hi_repr << "\""
            << ",\"w0_mid\":\"" << prov.w0_mid_repr << "\""
            << ",\"w0_rad\":\"" << prov.w0_rad_repr << "\""
            << ",\"min_whi\":\"" << min_whi_repr << "\""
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
  const std::string ndj_sha = sha256_bytes_v72_1r2(ndj_bytes.data(), ndj_bytes.size()).hex();

  std::ofstream sumf(out_summary_path, std::ios::binary);
  if (!sumf) return false;
  sumf << "{\n"
       << "  \"branch\": \"corrected_v72_1r2_candidate\",\n"
       << "  \"archived_407_quarantined\": true,\n"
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
       << "  \"tier1b_u192_gap_carry_recoveries\": " << u192_gap_carry_recoveries << ",\n"
       << "  \"zero_vector_accepted\": " << zero_returned_accepted << ",\n"
       << "  \"all_pre_use_gates_ok_on_accepted\": " << all_pre_use_gates_ok_on_accepted << ",\n"
       << "  \"ndjson_bytes\": " << ndj_bytes.size() << ",\n"
       << "  \"ndjson_sha256\": \"" << ndj_sha << "\",\n"
       << "  \"real_V72_qualification\": \"HOLD\"\n"
       << "}\n";
  return static_cast<bool>(sumf);
}


// Stdin protocol for live C++23 rational batch verification:
//   Each line begins with:
//     F m r_n r_d d_n d_d h_n h_d w0_n w0_d ... w{m-1}_n w{m-1}_d
//   or
//     I m r_n r_d d_n d_d h_n h_d wl0_n wl0_d wh0_n wh0_d ...
//   Outputs one line per query:
//     F: "<strict:0|1> <in_wedge:0|1> <drop_lo:0|1> <drop_eq:0|1> <drop_hi:0|1> <bound_f64_hex>"
//     I: "<fallback:0|1> <q_min> <q_max> <bound_f64_hex>"
bool run_centroid_batch_stdin() {
  char kind = 0;
  while (std::scanf(" %c", &kind) == 1) {
    int m = 0;
    RationalI64V72_1R2 r{}, d{}, h{};
    if (std::scanf("%d %lld %lld %lld %lld %lld %lld",
                   &m,
                   reinterpret_cast<long long*>(&r.num), reinterpret_cast<long long*>(&r.den),
                   reinterpret_cast<long long*>(&d.num), reinterpret_cast<long long*>(&d.den),
                   reinterpret_cast<long long*>(&h.num), reinterpret_cast<long long*>(&h.den)) != 7 || m < 1 || m > 256) {
      return false;
    }
    if (kind == 'F') {
      std::vector<RationalI64V72_1R2> w(static_cast<size_t>(m));
      for (int i = 0; i < m; ++i) {
        if (std::scanf("%lld %lld",
                       reinterpret_cast<long long*>(&w[static_cast<size_t>(i)].num),
                       reinterpret_cast<long long*>(&w[static_cast<size_t>(i)].den)) != 2) return false;
      }
      const auto st = classify_joint_centroid_strictness_exact_v72_1r2(m, w.data(), r, d, h);
      const auto ivl = compute_joint_centroid_interval_rational_outward_v72_1r2(m, w.data(), w.data(), r, d, h);
      if (!st.valid || !ivl.valid) return false;
      const std::string bh = hex_u64_v72_1r2(f64_to_bits_v72_1r2(ivl.bound_hi));
      std::printf("%d %d %d %d %d %s\n",
                  st.strict_improvement_over_both ? 1 : 0,
                  st.in_interior_wedge ? 1 : 0,
                  st.has_drop_below_c ? 1 : 0,
                  st.has_drop_at_c ? 1 : 0,
                  st.has_drop_above_c ? 1 : 0,
                  bh.c_str());
    } else if (kind == 'I') {
      std::vector<RationalI64V72_1R2> wl(static_cast<size_t>(m)), wh(static_cast<size_t>(m));
      for (int i = 0; i < m; ++i) {
        if (std::scanf("%lld %lld %lld %lld",
                       reinterpret_cast<long long*>(&wl[static_cast<size_t>(i)].num),
                       reinterpret_cast<long long*>(&wl[static_cast<size_t>(i)].den),
                       reinterpret_cast<long long*>(&wh[static_cast<size_t>(i)].num),
                       reinterpret_cast<long long*>(&wh[static_cast<size_t>(i)].den)) != 4) return false;
      }
      const auto ivl = compute_joint_centroid_interval_rational_outward_v72_1r2(m, wl.data(), wh.data(), r, d, h);
      if (!ivl.valid) return false;
      const std::string bh = hex_u64_v72_1r2(f64_to_bits_v72_1r2(ivl.bound_hi));
      std::printf("%d %d %d %s\n",
                  ivl.used_conservative_unresolved_fallback ? 1 : 0,
                  ivl.q_min,
                  ivl.q_max,
                  bh.c_str());
    } else {
      return false;
    }
  }
  return true;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc == 2 && std::strcmp(argv[1], "--centroid-batch-stdin") == 0) {
    return run_centroid_batch_stdin() ? 0 : 1;
  }
  if (argc == 4 && std::strcmp(argv[1], "--tier1b-challenge2-audit") == 0) {
    if (!run_tier1b_direct_challenge2_audit(argv[2], argv[3])) {
      std::fprintf(stderr, "Tier-1B Challenge-2 direct audit failed!\n");
      return 1;
    }
    return 0;
  }
  if (argc == 3 && std::strcmp(argv[1], "--selftest") == 0) {
    if (!run_selftest_json(argv[2])) {
      std::fprintf(stderr, "V72.1r2 selftest failed!\n");
      return 1;
    }
    return 0;
  }
  if (argc != 5) {
    std::fprintf(stderr,
                 "Usage:\n"
                 "  %s --selftest <out_json>\n"
                 "  %s --tier1b-challenge2-audit <payload_dir> <out_json>\n"
                 "  %s <payload_dir> <quarantine:0|1> <out_ndjson> <out_summary_json>\n",
                 argv[0], argv[0], argv[0]);
    return 2;
  }
  const bool q_on = (std::strcmp(argv[2], "1") == 0);
  if (!q_on && std::strcmp(argv[2], "0") != 0) return 2;
  if (!run_sweep(argv[1], q_on, argv[3], argv[4])) {
    std::fprintf(stderr, "Corrected V72.1r2 sweep failed!\n");
    return 1;
  }
  return 0;
}
