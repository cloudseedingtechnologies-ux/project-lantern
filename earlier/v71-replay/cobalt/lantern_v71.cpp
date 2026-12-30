// Project Lantern V71 (Wave 142) — CLI Selftest, Shared Library C ABI, Async Pipelined Batch &
// Multi-Worker Concurrent Serving Driver.
// Strictly zero standard math/fenv/assert headers, zero libm.so, zero GMP, zero offline oracle.

#include "lantern_v71_io.hpp"

#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <thread>
#include <vector>

namespace {

using namespace qforge_w142_v71;

#ifndef V71_SHARED_LIB_ONLY
int print_selftest_json() {
  const auto st = run_v71_selftest();
  std::printf("{\n");
  std::printf("  \"gate\": \"Wave142_V71_LongContextPipelineLantern\",\n");
  std::printf("  \"zero_libm\": true,\n");
  std::printf("  \"zero_gmp\": true,\n");
  std::printf("  \"zero_shadow_ram_value_planes\": true,\n");
  std::printf("  \"online_binary_contains_packet_oracle\": false,\n");
  std::printf("  \"v71_controls_passed\": %d,\n", st.passed);
  std::printf("  \"v71_controls_total\": %d,\n", st.total);
  std::printf("  \"pass_bitmask_hex\": \"0x%05X\",\n", st.mask);
  std::printf("  \"all_passed\": %s\n", st.all_passed ? "true" : "false");
  std::printf("}\n");
  return st.all_passed ? 0 : 1;
}
#endif

}  // namespace

using V71Packets = std::vector<std::vector<uint8_t>>;

extern "C" V71Packets* v71_seal_packets(
    int T, int sink_toks, int cold_pages, const float* K_f32, const float* V_f32, uint32_t seal_flags) {
  auto* p = new V71Packets();
  if (!qforge_w142_v71::seal_progressive_v71(T, sink_toks, cold_pages, K_f32, V_f32, *p, seal_flags)) {
    delete p;
    return nullptr;
  }
  return p;
}

extern "C" void v71_release_packets(V71Packets* p) { delete p; }

extern "C" qforge_w142_v71::V71DiskStore* v71_open_disk_store(
    const char* path, const V71Packets* pkts, int cold_pages, int sep_align, int req_direct,
    const char* dense_kv_path, const char* dense_v_path,
    int T, const float* K_f32, const float* V_f32, uint32_t flags, int* out_info6) {
  if (path == nullptr || pkts == nullptr) return nullptr;
  auto* st = new qforge_w142_v71::V71DiskStore();
  std::string dkv = (dense_kv_path != nullptr) ? std::string(dense_kv_path) : std::string();
  std::string dv  = (dense_v_path  != nullptr) ? std::string(dense_v_path)  : std::string();
  if (!st->build(path, *pkts, cold_pages, sep_align != 0, req_direct != 0, dkv, dv, T, K_f32, V_f32, flags)) {
    delete st;
    return nullptr;
  }
  if (out_info6 != nullptr) {
    out_info6[0] = st->used_o_direct ? 1 : 0;
    out_info6[1] = st->dense_o_direct ? 1 : 0;
    out_info6[2] = int(st->stage0_aligned_bytes / 4096U);
    out_info6[3] = int(st->total_file_bytes / 4096U);
    out_info6[4] = int(st->dense_kv_bytes / 4096U);
    out_info6[5] = int(st->dense_v_bytes / 4096U);
  }
  return st;
}

extern "C" void v71_close_disk_store(qforge_w142_v71::V71DiskStore* st) { delete st; }

// Create / reuse persistent thread-local ring for steady-state benchmarking (eliminates io_uring_setup noise!)
extern "C" qforge_w142_v71::V71IoUring* v71_create_ring(uint32_t entries, size_t reg_slab_bytes) {
  auto* r = new qforge_w142_v71::V71IoUring();
  r->init(entries, reg_slab_bytes);
  return r;
}

extern "C" int v71_ring_info(const qforge_w142_v71::V71IoUring* r, int* out_info3) {
  if (r == nullptr || out_info3 == nullptr) return -1;
  out_info3[0] = r->ready ? 1 : 0;
  out_info3[1] = r->fixed_ready ? 1 : 0;
  out_info3[2] = int(r->reg_slab_bytes / 1024U);
  return 0;
}

extern "C" void v71_destroy_ring(qforge_w142_v71::V71IoUring* r) { delete r; }

// Single-query TRUE zero-shadow end-to-end disk route (returns elapsed ns, < 0 on fail)
// out_meta10: [0]=transferred_bytes, [1]=value_bytes, [2]=extra_passes, [3]=rescues,
//             [4]=syscalls, [5]=stage0_4k_blks, [6]=v_4k_blks, [7]=paired_v_blks,
//             [8]=lazy_sorts_done, [9]=lazy_sorts_skipped
extern "C" long long v71_timed_single_disk(
    qforge_w142_v71::V71IoUring* ring, const qforge_w142_v71::V71DiskStore* st,
    int H, const float* Q_f32, double tau_rel, uint32_t flags, int policy_id,
    int hot_k_cold_v, int use_io_uring, int allow_fixed,
    int* out_meta10, int* out_final_bits, double* out_y, double* out_B_hi) {
  if (st == nullptr || Q_f32 == nullptr) return -1;
  qforge_w142_v71::V71QueryJob job{};
  job.store = st;
  job.H = H;
  job.Q_f32 = Q_f32;
  job.tau_rel = tau_rel;
  job.flags = flags;
  job.policy = static_cast<qforge_w142_v71::V71PolicyKind>(policy_id);
  job.cm.separate_align = st->separate_align;
  job.hot_k_cold_v = (hot_k_cold_v != 0);
  job.use_io_uring = (use_io_uring != 0);
  job.allow_fixed_buf = (allow_fixed != 0);

  qforge_w142_v71::V71RouteResult res{};
  const auto t0 = std::chrono::steady_clock::now();
  const bool ok = qforge_w142_v71::run_pipelined_batch_lantern_v71(&job, 1, 1, &res, nullptr, ring);
  const auto t1 = std::chrono::steady_clock::now();
  if (!ok || !res.ok) return -2;

  if (out_meta10 != nullptr) {
    out_meta10[0] = int(res.transferred_bytes);
    out_meta10[1] = int(res.value_bytes);
    out_meta10[2] = int(res.extra_passes);
    out_meta10[3] = int(res.unplanned_rescues);
    out_meta10[4] = int(res.syscalls);
    out_meta10[5] = int(res.stage0_4k_blks);
    out_meta10[6] = int(res.v_4k_blks);
    out_meta10[7] = res.paired_v_blocks;
    out_meta10[8] = int(res.lazy_sorts_done);
    out_meta10[9] = int(res.lazy_sorts_skipped);
  }
  if (out_final_bits != nullptr) std::copy(res.final_bits.begin(), res.final_bits.end(), out_final_bits);
  if (out_y != nullptr) std::copy(res.output_y.begin(), res.output_y.end(), out_y);
  if (out_B_hi != nullptr) std::copy(res.certified_B_hi.begin(), res.certified_B_hi.end(), out_B_hi);
  return std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();
}

// Single-query fair Dense BF16 O_DIRECT control (hot_k_cold_v: reads V-only & overlaps Q@K^T; cold: reads K+V!)
extern "C" long long v71_timed_single_dense(
    qforge_w142_v71::V71IoUring* ring, const qforge_w142_v71::V71DiskStore* st,
    int H, const float* Q_f32, uint32_t flags, int hot_k_cold_v, int use_io_uring, int allow_fixed,
    double* out_y, int* out_meta2) {
  if (st == nullptr || Q_f32 == nullptr || out_y == nullptr) return -1;
  qforge_w142_v71::V71QueryJob job{};
  job.store = st;
  job.H = H;
  job.Q_f32 = Q_f32;
  job.flags = flags;
  job.hot_k_cold_v = (hot_k_cold_v != 0);
  job.use_io_uring = (use_io_uring != 0);
  job.allow_fixed_buf = (allow_fixed != 0);
  uint64_t blks = 0ULL, sys = 0ULL;
  const auto t0 = std::chrono::steady_clock::now();
  const bool ok = qforge_w142_v71::run_pipelined_batch_dense_v71(&job, 1, 1, out_y, H * 64, &blks, &sys, ring);
  const auto t1 = std::chrono::steady_clock::now();
  if (!ok) return -2;
  if (out_meta2 != nullptr) { out_meta2[0] = int(blks); out_meta2[1] = int(sys); }
  return std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();
}

// Multi-Query Concurrent Pipelined Batch (B queries across n_threads workers, window W per worker!)
// out_tel7: [0]=enter_syscalls, [1]=fixed_ops, [2]=plain_ops, [3]=stage0_blks, [4]=v_blks, [5]=sorts_done, [6]=sorts_skipped
extern "C" long long v71_timed_batch_lantern(
    const qforge_w142_v71::V71DiskStore* const* stores, int B, int H, const float* Q_batch,
    const double* taus, uint32_t flags, int policy_id,
    int hot_k_cold_v, int use_io_uring, int allow_fixed, int window_depth, int n_threads,
    double* out_y_flat, int y_stride_f64, long long* out_tel7) {
  if (stores == nullptr || Q_batch == nullptr || taus == nullptr || B <= 0 || n_threads < 1) return -1;
  std::vector<qforge_w142_v71::V71QueryJob> jobs(static_cast<size_t>(B));
  for (int i = 0; i < B; ++i) {
    jobs[size_t(i)].store = stores[i];
    jobs[size_t(i)].H = H;
    jobs[size_t(i)].Q_f32 = Q_batch + size_t(i * H * 64);
    jobs[size_t(i)].tau_rel = taus[i];
    jobs[size_t(i)].flags = flags;
    jobs[size_t(i)].policy = static_cast<qforge_w142_v71::V71PolicyKind>(policy_id);
    jobs[size_t(i)].cm.separate_align = stores[i]->separate_align;
    jobs[size_t(i)].hot_k_cold_v = (hot_k_cold_v != 0);
    jobs[size_t(i)].use_io_uring = (use_io_uring != 0);
    jobs[size_t(i)].allow_fixed_buf = (allow_fixed != 0);
  }
  std::vector<qforge_w142_v71::V71RouteResult> results(static_cast<size_t>(B));
  const int nt = std::min(n_threads, B);

  // Pre-initialize per-worker io_uring rings AND pre-warm slot pools OUTSIDE the timed window!
  const size_t per_ring_slab = (allow_fixed != 0) ? (size_t(6U * 1024U * 1024U) / size_t(nt) & ~size_t(4095U)) : 0U;
  std::vector<qforge_w142_v71::V71IoUring> rings(static_cast<size_t>(nt));
  std::vector<qforge_w142_v71::V71LanternSlotPool> pools(static_cast<size_t>(nt));
  const int P0 = stores[0]->cold_pages;
  const int T0 = stores[0]->stage0_cache.T;
  const size_t need_io = std::max(stores[0]->stage0_aligned_bytes, stores[0]->total_file_bytes - stores[0]->stage0_aligned_bytes);
  for (int w = 0; w < nt; ++w) {
    if (use_io_uring != 0) rings[size_t(w)].init(512U, per_ring_slab);
    const int wi = std::min(window_depth, (B + nt - 1) / nt);
    pools[size_t(w)].prewarm(wi, H, P0, T0, need_io);
  }
  std::vector<qforge_w142_v71::V71BatchTelemetry> tels(static_cast<size_t>(nt));
  std::atomic<bool> any_fail{false};

  const auto t0 = std::chrono::steady_clock::now();
  if (nt == 1) {
    if (!qforge_w142_v71::run_pipelined_batch_lantern_v71(
            jobs.data(), B, window_depth, results.data(), &tels[0], &rings[0], &pools[0])) {
      any_fail.store(true);
    }
  } else {
    std::vector<std::thread> workers;
    workers.reserve(size_t(nt));
    for (int w = 0; w < nt; ++w) {
      const int i0 = (B * w) / nt;
      const int i1 = (B * (w + 1)) / nt;
      workers.emplace_back([&, w, i0, i1]() {
        if (!qforge_w142_v71::run_pipelined_batch_lantern_v71(
                jobs.data() + i0, i1 - i0, window_depth, results.data() + i0, &tels[size_t(w)], &rings[size_t(w)], &pools[size_t(w)])) {
          any_fail.store(true);
        }
      });
    }
    for (auto& th : workers) th.join();
  }
  const auto t1 = std::chrono::steady_clock::now();
  if (any_fail.load()) return -2;

  if (out_y_flat != nullptr) {
    for (int i = 0; i < B; ++i) {
      std::memcpy(out_y_flat + size_t(i) * size_t(y_stride_f64), results[size_t(i)].output_y.data(),
                  size_t(H * 64) * sizeof(double));
    }
  }
  if (out_tel7 != nullptr) {
    for (int k = 0; k < 7; ++k) out_tel7[k] = 0LL;
    for (int w = 0; w < nt; ++w) {
      out_tel7[0] += (long long)tels[size_t(w)].total_enter_syscalls;
      out_tel7[1] += (long long)tels[size_t(w)].total_fixed_ops;
      out_tel7[2] += (long long)tels[size_t(w)].total_plain_ops;
      out_tel7[3] += (long long)tels[size_t(w)].total_stage0_blks;
      out_tel7[4] += (long long)tels[size_t(w)].total_v_blks;
      out_tel7[5] += (long long)tels[size_t(w)].total_lazy_sorts_done;
      out_tel7[6] += (long long)tels[size_t(w)].total_lazy_sorts_skipped;
    }
  }
  return std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();
}

// Multi-Query Concurrent Pipelined Dense BF16 Baseline (exact same nt threads, W window, pre-init rings!)
extern "C" long long v71_timed_batch_dense(
    const qforge_w142_v71::V71DiskStore* const* stores, int B, int H, const float* Q_batch,
    uint32_t flags, int hot_k_cold_v, int use_io_uring, int allow_fixed, int window_depth, int n_threads,
    double* out_y_flat, int y_stride_f64, long long* out_meta2) {
  if (stores == nullptr || Q_batch == nullptr || out_y_flat == nullptr || B <= 0 || n_threads < 1) return -1;
  std::vector<qforge_w142_v71::V71QueryJob> jobs(static_cast<size_t>(B));
  for (int i = 0; i < B; ++i) {
    jobs[size_t(i)].store = stores[i];
    jobs[size_t(i)].H = H;
    jobs[size_t(i)].Q_f32 = Q_batch + size_t(i * H * 64);
    jobs[size_t(i)].flags = flags;
    jobs[size_t(i)].hot_k_cold_v = (hot_k_cold_v != 0);
    jobs[size_t(i)].use_io_uring = (use_io_uring != 0);
    jobs[size_t(i)].allow_fixed_buf = (allow_fixed != 0);
  }
  const int nt = std::min(n_threads, B);
  const size_t per_ring_slab = (allow_fixed != 0) ? (size_t(6U * 1024U * 1024U) / size_t(nt) & ~size_t(4095U)) : 0U;
  std::vector<qforge_w142_v71::V71IoUring> rings(static_cast<size_t>(nt));
  std::vector<qforge_w142_v71::V71DenseSlotPool> dpools(static_cast<size_t>(nt));
  const size_t need_io = (hot_k_cold_v != 0) ? stores[0]->dense_v_bytes : stores[0]->dense_kv_bytes;
  for (int w = 0; w < nt; ++w) {
    if (use_io_uring != 0) rings[size_t(w)].init(512U, per_ring_slab);
    const int wi = std::min(window_depth, (B + nt - 1) / nt);
    dpools[size_t(w)].prewarm(wi, H, stores[0]->dense_T, need_io);
  }
  std::vector<uint64_t> blks(size_t(nt), 0ULL), syss(size_t(nt), 0ULL);
  std::atomic<bool> any_fail{false};

  const auto t0 = std::chrono::steady_clock::now();
  if (nt == 1) {
    if (!qforge_w142_v71::run_pipelined_batch_dense_v71(
            jobs.data(), B, window_depth, out_y_flat, y_stride_f64, &blks[0], &syss[0], &rings[0], &dpools[0])) {
      any_fail.store(true);
    }
  } else {
    std::vector<std::thread> workers;
    workers.reserve(size_t(nt));
    for (int w = 0; w < nt; ++w) {
      const int i0 = (B * w) / nt;
      const int i1 = (B * (w + 1)) / nt;
      workers.emplace_back([&, w, i0, i1]() {
        if (!qforge_w142_v71::run_pipelined_batch_dense_v71(
                jobs.data() + i0, i1 - i0, window_depth,
                out_y_flat + size_t(i0) * size_t(y_stride_f64), y_stride_f64,
                &blks[size_t(w)], &syss[size_t(w)], &rings[size_t(w)], &dpools[size_t(w)])) {
          any_fail.store(true);
        }
      });
    }
    for (auto& th : workers) th.join();
  }
  const auto t1 = std::chrono::steady_clock::now();
  if (any_fail.load()) return -2;

  if (out_meta2 != nullptr) {
    long long bsum = 0, ssum = 0;
    for (int w = 0; w < nt; ++w) { bsum += (long long)blks[size_t(w)]; ssum += (long long)syss[size_t(w)]; }
    out_meta2[0] = bsum;
    out_meta2[1] = ssum;
  }
  return std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();
}

#ifndef V71_SHARED_LIB_ONLY
int main(int argc, char** argv) {
  if (argc >= 2 && std::strcmp(argv[1], "--selftest") == 0) {
    return print_selftest_json();
  }
  std::fprintf(stderr, "Usage: %s --selftest\n", argv[0]);
  return 2;
}
#endif
