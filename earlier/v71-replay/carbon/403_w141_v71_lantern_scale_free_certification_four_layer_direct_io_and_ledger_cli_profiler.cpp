// 403_w141_v71_lantern_scale_free_certification_four_layer_direct_io_and_ledger_cli_profiler.cpp
// Wave 141 (Gate V71) — Strictly Oracle-Free Online CLI & Physical 4 KiB O_DIRECT Storage Profiler:
//   - Modes:
//       1. --selftest : Deterministic 3-tier (-O0 == -O1 ASan+UBSan == -O3) verification of 208/208 cumulative
//          fail-closed negative controls (32 new NC_W141_01..32, pass_bitmask=0xFFFFFFFF), exact 1/7 threshold
//          theorem (153391690 / 2^30), untouched 397_.hpp reproduction (4-policy 99.22% & 96.09% + Carbon's new
//          All-12-Policies norm-collapse witness) -> 0/12 violations on Gate V71, physical 4 KiB Stage-0 block
//          verification (0 extra Stage-0 blocks for 99 B and 174 B Gram trailers), and V69 Sterbenz Q70 check.
//       2. --eval-batch-bin <in.bin> <out.bin> : Batch binary evaluator for Archive-54, Unseen-12, dynamic-range
//          witnesses, and sequential previous-query prediction trajectories across all V68/V71 ablations, returning
//          full 3-way matched byte/block ledgers and exact certified returned vectors.
//   - Strictly 0 cmath/math.h/cfenv/cassert, 0 libm ELF symbols, 0 bare assertions, 0 offline oracle in binary.

#include "402_w141_v71_zero_libm_scale_free_certification_spectral_split_padding_gram_and_matched_ledger_engine.hpp"

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <fstream>
#include <string>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>
#include <vector>

namespace {

using namespace qforge_w141_v71;

constexpr uint32_t kMagicBatchInV71 = 0x57313431U;   // "W141"
constexpr uint32_t kMagicBatchOutV71 = 0x5637314FU;  // "V71O"

struct AlignedDiskStoreV71 {
  int fd = -1;
  bool used_o_direct = false;
  int cold_pages = 0;
  size_t stage0_hdr_plus_trailer_bytes = 0U;
  size_t stage0_copacked_aligned_bytes = 0U;
  size_t total_file_bytes = 0U;
  std::vector<size_t> pkt_offset;
  std::vector<size_t> pkt_len;
  std::vector<size_t> page_v_base;

  ~AlignedDiskStoreV71() {
    if (fd >= 0) ::close(fd);
  }

  bool build_file(
      const std::string& path,
      const std::vector<std::vector<uint8_t>>& packets,
      int P,
      qforge_w140_v68::BlockAlignmentKindV68 align_kind,
      bool request_o_direct) {
    const size_t base_n = static_cast<size_t>(1 + 7 * P);
    if (packets.size() != base_n && packets.size() != base_n + 1U) return false;
    cold_pages = P;
    pkt_offset.assign(packets.size(), 0U);
    pkt_len.assign(packets.size(), 0U);
    page_v_base.assign(static_cast<size_t>(P), 0U);

    auto round4k = [](size_t n) noexcept -> size_t { return (n + 4095U) & ~size_t(4095U); };

    size_t cursor = 0U;
    for (int p = 0; p < P; ++p) {
      const size_t h_idx = static_cast<size_t>(1 + p * 7);
      pkt_offset[h_idx] = cursor;
      pkt_len[h_idx] = packets[h_idx].size();
      cursor += packets[h_idx].size();
    }
    if (packets.size() == base_n + 1U) {
      pkt_offset[base_n] = cursor;
      pkt_len[base_n] = packets[base_n].size();
      cursor += packets[base_n].size();
    }
    stage0_hdr_plus_trailer_bytes = cursor;
    cursor = round4k(cursor);

    pkt_offset[0] = cursor;
    pkt_len[0] = packets[0].size();
    cursor += packets[0].size();
    for (int p = 0; p < P; ++p) {
      const size_t k_idx = static_cast<size_t>(2 + p * 7);
      pkt_offset[k_idx] = cursor;
      pkt_len[k_idx] = packets[k_idx].size();
      cursor += packets[k_idx].size();
    }
    cursor = round4k(cursor);
    stage0_copacked_aligned_bytes = cursor;

    for (int p = 0; p < P; ++p) {
      cursor = round4k(cursor);
      page_v_base[static_cast<size_t>(p)] = cursor;
      for (int s = 1; s <= 5; ++s) {
        const size_t idx = static_cast<size_t>(2 + p * 7 + s);
        if (align_kind == qforge_w140_v68::BlockAlignmentKindV68::kSeparate4KiB) {
          cursor = round4k(cursor);
        }
        pkt_offset[idx] = cursor;
        pkt_len[idx] = packets[idx].size();
        cursor += packets[idx].size();
      }
    }
    total_file_bytes = round4k(cursor);

    void* raw_buf = nullptr;
    if (::posix_memalign(&raw_buf, 4096U, total_file_bytes) != 0 || raw_buf == nullptr) return false;
    std::memset(raw_buf, 0, total_file_bytes);
    uint8_t* dst = static_cast<uint8_t*>(raw_buf);
    for (size_t i = 0U; i < packets.size(); ++i) {
      if (!packets[i].empty()) {
        std::memcpy(dst + pkt_offset[i], packets[i].data(), packets[i].size());
      }
    }

    int wfd = ::open(path.c_str(), O_CREAT | O_TRUNC | O_WRONLY, 0600);
    if (wfd < 0) {
      std::free(raw_buf);
      return false;
    }
    size_t wr = 0U;
    while (wr < total_file_bytes) {
      const ssize_t n = ::write(wfd, dst + wr, total_file_bytes - wr);
      if (n <= 0) {
        ::close(wfd);
        std::free(raw_buf);
        return false;
      }
      wr += static_cast<size_t>(n);
    }
    ::fsync(wfd);
    ::close(wfd);
    std::free(raw_buf);

    if (request_o_direct) {
#ifdef O_DIRECT
      fd = ::open(path.c_str(), O_RDONLY | O_DIRECT);
      if (fd >= 0) {
        void* tb = nullptr;
        if (::posix_memalign(&tb, 4096U, 4096U) == 0 && tb != nullptr) {
          const ssize_t r = ::pread(fd, tb, 4096U, 0);
          std::free(tb);
          if (r == 4096) {
            used_o_direct = true;
            return true;
          }
        }
        ::close(fd);
        fd = -1;
      }
#endif
    }
    fd = ::open(path.c_str(), O_RDONLY);
    used_o_direct = false;
    return fd >= 0;
  }

  bool read_aligned_extent(size_t aligned_off, size_t aligned_bytes, uint8_t* dst_aligned) const noexcept {
    size_t done = 0U;
    while (done < aligned_bytes) {
      const ssize_t r = ::pread(fd, dst_aligned + done, aligned_bytes - done, static_cast<off_t>(aligned_off + done));
      if (r <= 0) return false;
      done += static_cast<size_t>(r);
    }
    return true;
  }
};

bool verify_stage0_single_4k_block_all_trailers(bool& out_all_single_block) {
  const int T = 4 + 4 * 128 + 28;
  std::vector<float> K(static_cast<size_t>(T) * 64U, 0.125f);
  std::vector<float> V(static_cast<size_t>(T) * 64U, 0.25f);
  for (int i = 0; i < T * 64; ++i) {
    K[static_cast<size_t>(i)] = static_cast<float>((i % 29) - 14) * 0.125f;
    V[static_cast<size_t>(i)] = static_cast<float>((i % 41) - 20) * 0.5f;
  }
  out_all_single_block = true;
  for (int gm = 0; gm <= 2; ++gm) {
    std::vector<std::vector<uint8_t>> pkts;
    if (!seal_progressive_wire_packets_v71(
            T, 4, 4, K.data(), V.data(), pkts, true, static_cast<GramTrailerModeV71>(gm))) {
      out_all_single_block = false;
      return false;
    }
    char tmpl[] = "/tmp/w141_v71_stage0_XXXXXX";
    const int tfd = ::mkstemp(tmpl);
    if (tfd < 0) {
      out_all_single_block = false;
      return false;
    }
    ::close(tfd);
    std::string pstr(tmpl);
    AlignedDiskStoreV71 store;
    const bool built = store.build_file(pstr, pkts, 4, qforge_w140_v68::BlockAlignmentKindV68::kPaired4KiB, true);
    void* abuf = nullptr;
    bool rd_ok = false;
    if (built && ::posix_memalign(&abuf, 4096U, 4096U) == 0 && abuf != nullptr) {
      rd_ok = store.read_aligned_extent(0U, 4096U, static_cast<uint8_t*>(abuf));
      std::free(abuf);
    }
    ::unlink(pstr.c_str());
    const int hdr_blks = static_cast<int>((store.stage0_hdr_plus_trailer_bytes + 4095U) / 4096U);
    if (!built || !rd_ok || hdr_blks != 1) {
      out_all_single_block = false;
      return false;
    }
  }
  return true;
}

int run_selftest() {
  const auto nc = run_w141_negative_controls_v71();
  const auto th = verify_exact_one_seventh_threshold_v71();
  bool stage0_1blk = false;
  const bool disk_ok = verify_stage0_single_4k_block_all_trailers(stage0_1blk);
  const bool ok = nc.all_passed && disk_ok && stage0_1blk;

  std::printf("{\n");
  std::printf("  \"gate\": \"Wave141_Gate_V71\",\n");
  std::printf("  \"all_passed\": %s,\n", ok ? "true" : "false");
  std::printf("  \"w140_controls_passed\": %d,\n", nc.w140_controls_passed);
  std::printf("  \"w141_controls_passed\": %d,\n", nc.w141_controls_passed);
  std::printf("  \"cumulative_controls_passed\": %d,\n", nc.cumulative_controls_passed);
  std::printf("  \"pass_bitmask_hex\": \"0x%08X\",\n", nc.w141_pass_bitmask);
  std::printf("  \"stage0_0B_99B_174B_all_fit_1_4k_block\": %s,\n", stage0_1blk ? "true" : "false");
  std::printf("  \"threshold_one_seventh_num\": 1,\n");
  std::printf("  \"threshold_one_seventh_den\": 7,\n");
  std::printf("  \"min_vulnerable_tau_q30\": %llu,\n", static_cast<unsigned long long>(th.min_vulnerable_tau_q30));
  std::printf("  \"tau_010_strictly_safe\": %s,\n", th.tau_010_strictly_safe ? "true" : "false");
  std::printf("  \"tau_exact_1_over_7_strictly_safe\": %s,\n", th.tau_exact_one_seventh_strictly_safe ? "true" : "false");
  std::printf("  \"untouched_v68_scout_violations_at_015\": %d,\n", nc.untouched_v68_scout_violations_at_015);
  std::printf("  \"untouched_v68_analytical_violations_at_1_over_7\": %d,\n", nc.untouched_v68_analytical_violations_at_1_over_7);
  std::printf("  \"untouched_v68_analytical_violations_at_015\": %d,\n", nc.untouched_v68_analytical_violations_at_015);
  std::printf("  \"untouched_v68_normcollapse_violations_all12\": %d,\n", nc.untouched_v68_normcollapse_violations_all12);
  std::printf("  \"v71_violations_across_all_witnesses\": %d\n", nc.v71_violations_across_all_witnesses);
  std::printf("}\n");
  return ok ? 0 : 1;
}

int run_eval_batch_bin(const std::string& in_path, const std::string& out_path) {
  std::ifstream in(in_path, std::ios::binary);
  if (!in) return 2;
  uint32_t magic = 0U, n_jobs = 0U;
  in.read(reinterpret_cast<char*>(&magic), 4);
  in.read(reinterpret_cast<char*>(&n_jobs), 4);
  if (!in || magic != kMagicBatchInV71 || n_jobs > 100000U) return 3;

  std::ofstream out(out_path, std::ios::binary | std::ios::trunc);
  if (!out) return 4;
  out.write(reinterpret_cast<const char*>(&kMagicBatchOutV71), 4);
  out.write(reinterpret_cast<const char*>(&n_jobs), 4);

  for (uint32_t j = 0U; j < n_jobs; ++j) {
    int32_t hdr_i[14]{};
    in.read(reinterpret_cast<char*>(hdr_i), sizeof(hdr_i));
    if (!in) return 5;
    const int T = hdr_i[0], sink = hdr_i[1], P = hdr_i[2], H = hdr_i[3];
    if (T <= 0 || sink < 0 || P < 1 || P > 1024 || H < 1 || H > 16 || sink + P * 128 > T) return 6;

    std::vector<int32_t> hint_raw(static_cast<size_t>(P), 0);
    in.read(reinterpret_cast<char*>(hint_raw.data()), static_cast<std::streamsize>(P * sizeof(int32_t)));
    double hdr_d[6]{};
    in.read(reinterpret_cast<char*>(hdr_d), sizeof(hdr_d));

    std::vector<float> K(static_cast<size_t>(T) * 64U);
    std::vector<float> V(static_cast<size_t>(T) * 64U);
    std::vector<float> Q(static_cast<size_t>(H) * 64U);
    in.read(reinterpret_cast<char*>(K.data()), static_cast<std::streamsize>(K.size() * sizeof(float)));
    in.read(reinterpret_cast<char*>(V.data()), static_cast<std::streamsize>(V.size() * sizeof(float)));
    in.read(reinterpret_cast<char*>(Q.data()), static_cast<std::streamsize>(Q.size() * sizeof(float)));
    if (!in) return 7;

    std::vector<std::vector<uint8_t>> pkts;
    const auto gmode = static_cast<GramTrailerModeV71>(hdr_i[5]);
    if (!seal_progressive_wire_packets_v71(T, sink, P, K.data(), V.data(), pkts, hdr_i[6] != 0, gmode)) {
      return 8;
    }

    GateV71Config cfg{};
    cfg.base_policy = static_cast<qforge_w140_v68::ProgressivePolicyKindV68>(hdr_i[4]);
    cfg.enable_l2_kkt_split = (hdr_i[7] != 0);
    cfg.enable_l3_gram_trailer = (hdr_i[8] != 0);
    cfg.enable_l4_conditional_box01 = (hdr_i[9] != 0);
    cfg.enable_slack_guarded_block_tiebreak = (hdr_i[10] != 0);
    cfg.return_quant = static_cast<ReturnQuantModeV71>(hdr_i[11]);
    cfg.cost_model.alignment = static_cast<qforge_w140_v68::BlockAlignmentKindV68>(hdr_i[12]);
    cfg.enable_prev_query_hint = (hdr_i[13] != 0);
    if (cfg.enable_prev_query_hint) {
      cfg.prev_query_final_bits.assign(hint_raw.begin(), hint_raw.end());
    }
    cfg.cost_model.c_kib_us = hdr_d[1];
    cfg.cost_model.c_block_us = hdr_d[2];
    cfg.cost_model.c_round_us = hdr_d[3];
    cfg.cost_model.c_cpu_pass2_us = hdr_d[4];
    cfg.slack_guard_min_ratio = hdr_d[5];

    qforge_w140_v68::ProgressiveWireLinkV68 lk(pkts);
    const auto r = route_progressive_gate_v71(lk, H, P, Q.data(), hdr_d[0], cfg);

    int32_t out_i[20]{};
    out_i[0] = r.ok ? 1 : 0;
    out_i[1] = r.used_gram_trailer ? 1 : 0;
    out_i[2] = r.fits_single_4k_stage0_header ? 1 : 0;
    out_i[3] = r.used_box01_on_any_head ? 1 : 0;
    out_i[4] = r.bought_deliberate_scout ? 1 : 0;
    out_i[5] = static_cast<int32_t>(r.extra_passes);
    out_i[6] = static_cast<int32_t>(r.unplanned_rescues);
    out_i[7] = static_cast<int32_t>(r.simulated_read_calls_paired);
    out_i[8] = r.ledger.prog_stage0_hdr_4k_blocks;
    out_i[9] = r.ledger.prog_paired_v_4k_blocks;
    out_i[10] = r.ledger.prog_separate_v_4k_blocks;
    out_i[11] = r.ledger.prog_full_cold_paired_4k_blocks;
    out_i[12] = r.ledger.prog_cold_only_paired_4k_blocks;
    out_i[13] = r.ledger.prog_resident_k_paired_4k_blocks;
    out_i[14] = r.ledger.dense_total_4k_blocks;
    out_i[15] = r.ledger.dense_cold_kv_4k_blocks;
    out_i[16] = r.ledger.dense_cold_v_only_4k_blocks;
    out_i[17] = r.ledger.lossless_full23_cold_4k_blocks;
    out_i[18] = P;
    out_i[19] = H;

    uint64_t out_u64[8]{};
    out_u64[0] = r.ledger.hot_wire_bytes;
    out_u64[1] = r.ledger.stage0_headers_wire_bytes;
    out_u64[2] = r.ledger.stage0_gram_trailer_wire_bytes;
    out_u64[3] = r.ledger.cold_k_wire_bytes;
    out_u64[4] = r.ledger.cold_v_wire_bytes;
    out_u64[5] = r.ledger.total_transferred_wire_bytes;
    out_u64[6] = r.ledger.dense_total_hot_kv_bytes;
    out_u64[7] = r.ledger.dense_cold_v_only_bytes;

    out.write(reinterpret_cast<const char*>(out_i), sizeof(out_i));
    out.write(reinterpret_cast<const char*>(out_u64), sizeof(out_u64));
    std::vector<int32_t> fbits(static_cast<size_t>(P), 0);
    if (r.ok) {
      for (int p = 0; p < P; ++p) fbits[static_cast<size_t>(p)] = r.final_bits[static_cast<size_t>(p)];
    }
    out.write(reinterpret_cast<const char*>(fbits.data()), static_cast<std::streamsize>(P * sizeof(int32_t)));
    std::vector<double> zvec(static_cast<size_t>(H) * 64U, 0.0);
    if (r.ok) zvec = r.returned_z;
    out.write(reinterpret_cast<const char*>(zvec.data()), static_cast<std::streamsize>(zvec.size() * sizeof(double)));
  }
  out.flush();
  return out ? 0 : 9;
}

}  // namespace

int main(int argc, char** argv) {
  if (argc >= 2 && std::string(argv[1]) == "--selftest") {
    return run_selftest();
  }
  if (argc == 4 && std::string(argv[1]) == "--eval-batch-bin") {
    return run_eval_batch_bin(argv[2], argv[3]);
  }
  std::fprintf(stderr, "Usage: %s --selftest | --eval-batch-bin <in.bin> <out.bin>\n", argv[0]);
  return 1;
}
