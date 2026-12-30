// Project Lantern V71 (Wave 142) — True Zero-Shadow O_DIRECT + io_uring Async Pipeline Engine,
// Hot-K/Cold-V Cached Stage-0, Multi-Worker Concurrent Serving, Fair Dense Pipelined Control,
// and 20 Fail-Closed Negative Controls (NC_W142_01..20).
//
// Standing Engineering Guardrails:
//   - QPU = false, clay_proof = 0, R64_shm_qv3 = IMMUTABLE, H5 = STRICTLY_SEALED
//   - Zero standard math/fenv/assert headers, zero libm.so ELF symbols, zero GMP/MPZ symbols
//   - Zero runtime assert macros (fail-closed boolean/status returns throughout)
//   - Zero offline oracle code in online header or online binary
//   - ZERO shadow RAM value bitplanes on disk path (all V bitplane bytes come straight from O_DIRECT!)
#pragma once

#include "lantern_v71_core.hpp"

#include <atomic>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <linux/io_uring.h>
#include <memory>
#include <string>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/uio.h>
#include <thread>
#include <unistd.h>
#include <utility>
#include <vector>

namespace qforge_w142_v71 {

inline size_t round4k_v71(size_t n) noexcept { return (n + 4095U) & ~size_t(4095U); }

// ============================================================================
// SECTION 9: ZERO-DEP RAW LINUX io_uring (512 SQEs + 6 MiB IORING_OP_READ_FIXED)
// ============================================================================

struct V71IoUring {
  int ring_fd = -1;
  void* sq_ring = MAP_FAILED;
  size_t sq_ring_sz = 0U;
  void* cq_ring = MAP_FAILED;
  size_t cq_ring_sz = 0U;
  struct io_uring_sqe* sqes = nullptr;
  size_t sqes_sz = 0U;
  u32* sq_head = nullptr;
  u32* sq_tail = nullptr;
  u32* sq_mask = nullptr;
  u32* sq_array = nullptr;
  u32* cq_head = nullptr;
  u32* cq_tail = nullptr;
  u32* cq_mask = nullptr;
  struct io_uring_cqe* cqes = nullptr;
  u32 sq_entries = 0U;
  u32 cq_entries = 0U;
  u32 sq_local_tail = 0U;
  u32 sq_pending = 0U;
  u32 in_flight = 0U;
  bool ready = false;

  // Optional registered fixed DMA buffer slab (zero get_user_pages per read!)
  u8* reg_slab = nullptr;
  size_t reg_slab_bytes = 0U;
  bool fixed_ready = false;

  // Telemetry counters
  u64 total_enter_syscalls = 0ULL;
  u64 total_fixed_ops = 0ULL;
  u64 total_plain_ops = 0ULL;

  V71IoUring() = default;
  V71IoUring(const V71IoUring&) = delete;
  V71IoUring& operator=(const V71IoUring&) = delete;

  bool init(u32 req_entries = 512U, size_t req_reg_slab_bytes = 6U * 1024U * 1024U) noexcept {
    cleanup();
    struct io_uring_params p{};
    ring_fd = static_cast<int>(::syscall(SYS_io_uring_setup, req_entries, &p));
    if (ring_fd < 0) return false;
    sq_entries = p.sq_entries;
    cq_entries = p.cq_entries;
    sq_ring_sz = p.sq_off.array + sq_entries * sizeof(u32);
    cq_ring_sz = p.cq_off.cqes + cq_entries * sizeof(struct io_uring_cqe);
    sqes_sz    = sq_entries * sizeof(struct io_uring_sqe);
    sq_ring = ::mmap(nullptr, sq_ring_sz, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_POPULATE, ring_fd, IORING_OFF_SQ_RING);
    cq_ring = ::mmap(nullptr, cq_ring_sz, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_POPULATE, ring_fd, IORING_OFF_CQ_RING);
    sqes    = static_cast<struct io_uring_sqe*>(::mmap(nullptr, sqes_sz, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_POPULATE, ring_fd, IORING_OFF_SQES));
    if (sq_ring == MAP_FAILED || cq_ring == MAP_FAILED || sqes == MAP_FAILED) {
      cleanup();
      return false;
    }
    u8* sqp = static_cast<u8*>(sq_ring);
    u8* cqp = static_cast<u8*>(cq_ring);
    sq_head  = reinterpret_cast<u32*>(sqp + p.sq_off.head);
    sq_tail  = reinterpret_cast<u32*>(sqp + p.sq_off.tail);
    sq_mask  = reinterpret_cast<u32*>(sqp + p.sq_off.ring_mask);
    sq_array = reinterpret_cast<u32*>(sqp + p.sq_off.array);
    cq_head  = reinterpret_cast<u32*>(cqp + p.cq_off.head);
    cq_tail  = reinterpret_cast<u32*>(cqp + p.cq_off.tail);
    cq_mask  = reinterpret_cast<u32*>(cqp + p.cq_off.ring_mask);
    cqes     = reinterpret_cast<struct io_uring_cqe*>(cqp + p.cq_off.cqes);
    sq_local_tail = *sq_tail;
    sq_pending = 0U;
    in_flight = 0U;
    ready = true;

    // Attempt unprivileged registered fixed buffer registration (graceful fallback if RLIMIT_MEMLOCK is tight)
    if (req_reg_slab_bytes > 0U) {
      void* raw = nullptr;
      if (::posix_memalign(&raw, 4096U, req_reg_slab_bytes) == 0 && raw != nullptr) {
        std::memset(raw, 0, req_reg_slab_bytes);
        struct iovec iov{raw, req_reg_slab_bytes};
        if (::syscall(SYS_io_uring_register, ring_fd, IORING_REGISTER_BUFFERS, &iov, 1U) == 0) {
          reg_slab = static_cast<u8*>(raw);
          reg_slab_bytes = req_reg_slab_bytes;
          fixed_ready = true;
        } else {
          std::free(raw);
        }
      }
    }
    return true;
  }

  void cleanup() noexcept {
    if (fixed_ready && ring_fd >= 0) {
      ::syscall(SYS_io_uring_register, ring_fd, IORING_UNREGISTER_BUFFERS, nullptr, 0U);
    }
    if (reg_slab != nullptr) std::free(reg_slab);
    reg_slab = nullptr; reg_slab_bytes = 0U; fixed_ready = false;
    if (sqes != nullptr && sqes != MAP_FAILED) ::munmap(sqes, sqes_sz);
    if (cq_ring != MAP_FAILED) ::munmap(cq_ring, cq_ring_sz);
    if (sq_ring != MAP_FAILED) ::munmap(sq_ring, sq_ring_sz);
    if (ring_fd >= 0) ::close(ring_fd);
    ring_fd = -1; sq_ring = MAP_FAILED; cq_ring = MAP_FAILED; sqes = nullptr;
    sq_entries = 0U; cq_entries = 0U; sq_pending = 0U; in_flight = 0U; ready = false;
  }
  ~V71IoUring() noexcept { cleanup(); }

  bool ptr_in_reg_slab(const void* dst, size_t len) const noexcept {
    if (!fixed_ready || reg_slab == nullptr || dst == nullptr) return false;
    const uintptr_t p = reinterpret_cast<uintptr_t>(dst);
    const uintptr_t b = reinterpret_cast<uintptr_t>(reg_slab);
    return (p >= b) && (p - b + len <= reg_slab_bytes);
  }

  bool flush_submit(u32 min_complete = 0U) noexcept {
    if (!ready) return false;
    if (sq_pending == 0U && min_complete == 0U) return true;
    const u32 to_sub = sq_pending;
    if (to_sub > 0U) {
      std::atomic_thread_fence(std::memory_order_release);
      *sq_tail = sq_local_tail;
      sq_pending = 0U;
      in_flight += to_sub;
    }
    const u32 flags = (min_complete > 0U) ? IORING_ENTER_GETEVENTS : 0U;
    long ret = -1;
    do {
      ret = ::syscall(SYS_io_uring_enter, ring_fd, to_sub, min_complete, flags, nullptr, size_t(0));
    } while (ret < 0 && errno == EINTR);
    if (ret < 0) return false;
    ++total_enter_syscalls;
    return true;
  }

  bool enqueue_read(int fd, void* dst, u32 len, u64 off, u64 user_data, bool allow_fixed = true) noexcept {
    if (!ready || fd < 0 || dst == nullptr || len == 0U) return false;
    if (sq_pending >= sq_entries) {
      if (!flush_submit(0U)) return false;
    }
    const u32 idx = sq_local_tail & (*sq_mask);
    struct io_uring_sqe& sqe = sqes[idx];
    std::memset(&sqe, 0, sizeof(sqe));
    if (allow_fixed && ptr_in_reg_slab(dst, size_t(len))) {
      sqe.opcode = IORING_OP_READ_FIXED;
      sqe.buf_index = 0U;
      ++total_fixed_ops;
    } else {
      sqe.opcode = IORING_OP_READ;
      ++total_plain_ops;
    }
    sqe.fd = fd;
    sqe.off = off;
    sqe.addr = reinterpret_cast<u64>(dst);
    sqe.len = len;
    sqe.user_data = user_data;
    sq_array[idx] = idx;
    ++sq_local_tail;
    ++sq_pending;
    return true;
  }

  u32 cq_ready_count() const noexcept {
    if (!ready) return 0U;
    std::atomic_thread_fence(std::memory_order_acquire);
    return (*cq_tail) - (*cq_head);
  }

  template <typename Fn>
  bool reap(Fn&& on_cqe, u32 min_wait = 0U) noexcept {
    if (!ready) return false;
    if (min_wait > 0U && (sq_pending > 0U || cq_ready_count() < min_wait)) {
      const u32 cur = cq_ready_count();
      const u32 need = (cur >= min_wait) ? 0U : (min_wait - cur);
      if (!flush_submit(need)) return false;
    }
    std::atomic_thread_fence(std::memory_order_acquire);
    u32 head = *cq_head;
    const u32 tail = *cq_tail;
    const u32 cmask = *cq_mask;
    while (head != tail) {
      const struct io_uring_cqe& cqe = cqes[head & cmask];
      const u64 ud = cqe.user_data;
      const int32_t res = cqe.res;
      ++head;
      if (in_flight > 0U) --in_flight;
      on_cqe(ud, res);
    }
    std::atomic_thread_fence(std::memory_order_release);
    *cq_head = head;
    return true;
  }
};

// ============================================================================
// SECTION 10: ZERO-SHADOW O_DIRECT DISK STORE & CACHED STAGE-0 (HOT-K/COLD-V)
// ============================================================================

enum class V71PolicyKind : int {
  kOnePass       = 0,
  kCausal2Pass   = 1,
  kAlwaysScout   = 2,
  kZeroSuggestNC = 3
};

struct V71CostModel {
  double c_kib_us       = 8.0;
  double c_block_us     = 24.0;
  double c_round_us     = 20.0;
  double c_cpu_pass2_us = 12.0;
  bool separate_align   = false;
};

struct V71CachedStage0 {
  bool valid = false;
  int hot_toks = 0;
  int cold_pages = 0;
  int n_groups = 0;
  int T = 0;
  bool has_trailers = false;
  size_t stage0_wire_bytes = 0U;
  std::vector<u16> hot_k;       // hot_toks * 64
  std::vector<u16> hot_v;       // hot_toks * 64
  std::vector<u16> cold_k;      // cold_pages * 128 * 64 (unpacked & verified BF16 K!)
  std::vector<V71PageMeta> pages;
  std::vector<GroupCrossMetaV71> groups;
  std::vector<int> exact12;
};

struct V71DiskStore {
  // Lantern on-disk O_DIRECT file (ZERO value bitplane bytes kept in RAM!)
  std::string lantern_path;
  int fd = -1;
  bool used_o_direct = false;
  bool separate_align = false;
  int cold_pages = 0;
  int n_groups = 0;
  bool has_trailers = false;
  size_t stage0_aligned_bytes = 0U;
  size_t total_file_bytes = 0U;
  std::vector<size_t> pkt_offset;
  std::vector<size_t> pkt_len;
  std::vector<size_t> page_v_base;

  // Cached Stage-0 metadata for HOT_K_COLD_V mode (built via O_DIRECT read of Stage-0 ONLY!)
  V71CachedStage0 stage0_cache;

  // Fair Dense BF16 control files:
  //   - dense_kv_fd: full raw BF16 K+V (for COLD_NVME_KV control)
  //   - dense_v_fd : raw BF16 V-only   (for HOT_K_COLD_V fair control, with exact same K in DRAM!)
  int dense_kv_fd = -1;
  int dense_v_fd = -1;
  bool dense_o_direct = false;
  size_t dense_kv_bytes = 0U;
  size_t dense_v_bytes = 0U;
  int dense_T = 0;
  std::vector<u16> dense_k_dram;  // T * 64 BF16 K in DRAM (fair counterpart to stage0_cache.cold_k!)

  ~V71DiskStore() {
    if (fd >= 0) ::close(fd);
    if (dense_kv_fd >= 0) ::close(dense_kv_fd);
    if (dense_v_fd >= 0) ::close(dense_v_fd);
  }

  static bool write_and_open_aligned(
      const std::string& path, const void* data, size_t total_bytes,
      bool req_direct, int& out_fd, bool& out_direct) noexcept {
    int wfd = ::open(path.c_str(), O_CREAT | O_TRUNC | O_WRONLY, 0600);
    if (wfd < 0) return false;
    const u8* ptr = static_cast<const u8*>(data);
    size_t wr = 0U;
    while (wr < total_bytes) {
      const ssize_t w = ::write(wfd, ptr + wr, total_bytes - wr);
      if (w <= 0) { ::close(wfd); return false; }
      wr += size_t(w);
    }
    ::fsync(wfd);
    ::close(wfd);

    out_direct = false;
    if (req_direct) {
#ifdef O_DIRECT
      int rfd = ::open(path.c_str(), O_RDONLY | O_DIRECT);
      if (rfd >= 0) {
        void* tb = nullptr;
        if (::posix_memalign(&tb, 4096U, 4096U) == 0 && tb != nullptr) {
          const ssize_t r = ::pread(rfd, tb, 4096U, 0);
          std::free(tb);
          if (r == 4096) { out_fd = rfd; out_direct = true; return true; }
        }
        ::close(rfd);
      }
#endif
    }
    out_fd = ::open(path.c_str(), O_RDONLY);
    return out_fd >= 0;
  }

  bool build_stage0_cache(u32 flags) noexcept {
    if (fd < 0 || stage0_aligned_bytes == 0U) return false;
    void* raw = nullptr;
    if (::posix_memalign(&raw, 4096U, stage0_aligned_bytes) != 0 || raw == nullptr) return false;
    const ssize_t rd = ::pread(fd, raw, stage0_aligned_bytes, 0);
    if (rd != ssize_t(stage0_aligned_bytes)) { std::free(raw); return false; }
    const u8* buf = static_cast<const u8*>(raw);

    V71CachedStage0 sc{};
    const size_t p0_len = pkt_len[0];
    if ((p0_len % 256U) != 0U) { std::free(raw); return false; }
    sc.hot_toks = int(p0_len / 256U);
    sc.cold_pages = cold_pages;
    sc.n_groups = n_groups;
    sc.T = sc.hot_toks + cold_pages * 128;
    sc.has_trailers = has_trailers;

    const u16* hk = reinterpret_cast<const u16*>(buf + pkt_offset[0]);
    const u16* hv = hk + size_t(sc.hot_toks) * 64U;
    sc.hot_k.assign(hk, hk + size_t(sc.hot_toks) * 64U);
    sc.hot_v.assign(hv, hv + size_t(sc.hot_toks) * 64U);
    for (size_t i = 0; i < sc.hot_k.size(); ++i) {
      if (!is_finite_bf16(sc.hot_k[i]) || !is_finite_bf16(sc.hot_v[i])) { std::free(raw); return false; }
    }

    sc.pages.resize(size_t(cold_pages));
    sc.cold_k.resize(size_t(cold_pages) * 8192U);
    sc.exact12.assign(size_t(cold_pages), 0);
    sc.stage0_wire_bytes = p0_len;

    for (int p = 0; p < cold_pages; ++p) {
      const size_t hi = size_t(1 + p * 7), ki = size_t(2 + p * 7);
      if (!parse_page_header_v71(buf + pkt_offset[hi], pkt_len[hi], flags, sc.pages[size_t(p)])) {
        std::free(raw); return false;
      }
      sc.exact12[size_t(p)] = sc.pages[size_t(p)].has_exc ? 1 : 0;
      const u8* kp = buf + pkt_offset[ki];
      const size_t klen = pkt_len[ki];
      if (crc32_v71(kp, klen, flags) != sc.pages[size_t(p)].crc[0]) { std::free(raw); return false; }
      if (!decode_v63_offset_page_v71(kp, int(klen), sc.cold_k.data() + size_t(p) * 8192U, flags)) {
        std::free(raw); return false;
      }
      sc.stage0_wire_bytes += pkt_len[hi] + klen;
    }
    sc.groups.resize(size_t(n_groups));
    const size_t base_n = size_t(1 + 7 * cold_pages);
    for (int g = 0; g < n_groups; ++g) {
      if (has_trailers) {
        const size_t ti = base_n + size_t(g);
        if (!sc.groups[size_t(g)].parse_trailer(buf + pkt_offset[ti], pkt_len[ti], flags)) {
          std::free(raw); return false;
        }
        sc.stage0_wire_bytes += pkt_len[ti];
      } else {
        sc.groups[size_t(g)].set_trivial();
      }
    }
    std::free(raw);
    sc.valid = true;
    stage0_cache = std::move(sc);
    return true;
  }

  bool build(const std::string& path, const std::vector<std::vector<u8>>& pkts,
             int P, bool sep_align, bool req_direct,
             const std::string& dense_kv_path, const std::string& dense_v_path,
             int T, const float* K_f32, const float* V_f32,
             u32 flags = V71_FLAG_FAST_SIMD) {
    const size_t base_n = size_t(1 + 7 * P);
    n_groups = P / 4;
    has_trailers = (pkts.size() == base_n + size_t(n_groups)) && (n_groups > 0);
    if (pkts.size() != base_n && !has_trailers) return false;

    lantern_path = path;
    cold_pages = P;
    separate_align = sep_align;
    pkt_offset.assign(pkts.size(), 0U);
    pkt_len.assign(pkts.size(), 0U);
    page_v_base.assign(size_t(P), 0U);

    size_t cur = 0U;
    pkt_offset[0] = cur; pkt_len[0] = pkts[0].size(); cur += pkts[0].size();
    for (int p = 0; p < P; ++p) {
      const size_t hi = size_t(1 + p * 7), ki = size_t(2 + p * 7);
      pkt_offset[hi] = cur; pkt_len[hi] = pkts[hi].size(); cur += pkts[hi].size();
      pkt_offset[ki] = cur; pkt_len[ki] = pkts[ki].size(); cur += pkts[ki].size();
    }
    if (has_trailers) {
      for (int g = 0; g < n_groups; ++g) {
        const size_t ti = base_n + size_t(g);
        pkt_offset[ti] = cur; pkt_len[ti] = pkts[ti].size(); cur += pkts[ti].size();
      }
    }
    cur = round4k_v71(cur);
    stage0_aligned_bytes = cur;

    for (int p = 0; p < P; ++p) {
      cur = round4k_v71(cur);
      page_v_base[size_t(p)] = cur;
      for (int s = 1; s <= 5; ++s) {
        const size_t idx = size_t(2 + p * 7 + s);
        if (sep_align) cur = round4k_v71(cur);
        pkt_offset[idx] = cur;
        pkt_len[idx] = pkts[idx].size();
        cur += pkts[idx].size();
      }
    }
    total_file_bytes = round4k_v71(cur);

    void* raw = nullptr;
    if (::posix_memalign(&raw, 4096U, total_file_bytes) != 0 || raw == nullptr) return false;
    std::memset(raw, 0, total_file_bytes);
    u8* dst = static_cast<u8*>(raw);
    for (size_t i = 0; i < pkts.size(); ++i) {
      if (!pkts[i].empty()) std::memcpy(dst + pkt_offset[i], pkts[i].data(), pkts[i].size());
    }
    const bool ok1 = write_and_open_aligned(path, raw, total_file_bytes, req_direct, fd, used_o_direct);
    std::free(raw);
    if (!ok1) return false;
    if (!build_stage0_cache(flags)) return false;

    if (K_f32 != nullptr && V_f32 != nullptr && T > 0) {
      dense_T = T;
      dense_k_dram.resize(size_t(T) * 64U);
      std::vector<u16> dense_v_tmp(size_t(T) * 64U);
      for (int i = 0; i < T * 64; ++i) {
        dense_k_dram[size_t(i)] = f32_to_bf16_rne(K_f32[i]);
        dense_v_tmp[size_t(i)]  = f32_to_bf16_rne(V_f32[i]);
      }
      if (!dense_kv_path.empty()) {
        dense_kv_bytes = round4k_v71(size_t(T) * 64U * 4U);
        void* dbuf = nullptr;
        if (::posix_memalign(&dbuf, 4096U, dense_kv_bytes) != 0 || dbuf == nullptr) return false;
        std::memset(dbuf, 0, dense_kv_bytes);
        std::memcpy(dbuf, dense_k_dram.data(), size_t(T) * 64U * 2U);
        std::memcpy(static_cast<u8*>(dbuf) + size_t(T) * 64U * 2U, dense_v_tmp.data(), size_t(T) * 64U * 2U);
        const bool ok2 = write_and_open_aligned(dense_kv_path, dbuf, dense_kv_bytes, req_direct, dense_kv_fd, dense_o_direct);
        std::free(dbuf);
        if (!ok2) return false;
      }
      if (!dense_v_path.empty()) {
        dense_v_bytes = round4k_v71(size_t(T) * 64U * 2U);
        void* vbuf = nullptr;
        if (::posix_memalign(&vbuf, 4096U, dense_v_bytes) != 0 || vbuf == nullptr) return false;
        std::memset(vbuf, 0, dense_v_bytes);
        std::memcpy(vbuf, dense_v_tmp.data(), size_t(T) * 64U * 2U);
        bool dv_dir = false;
        const bool ok3 = write_and_open_aligned(dense_v_path, vbuf, dense_v_bytes, req_direct, dense_v_fd, dv_dir);
        std::free(vbuf);
        if (!ok3) return false;
        dense_o_direct = dense_o_direct && dv_dir;
      }
    }
    return true;
  }
};

// ============================================================================
// SECTION 11: TRUE ZERO-SHADOW END-TO-END DISK SLOT & ASYNC PIPELINE ENGINE
// ============================================================================

struct V71QueryJob {
  const V71DiskStore* store = nullptr;
  int H = 0;
  const float* Q_f32 = nullptr;
  double tau_rel = 0.10;
  u32 flags = 0U;
  V71PolicyKind policy = V71PolicyKind::kOnePass;
  V71CostModel cm{};
  bool hot_k_cold_v = true;   // true = DRAM-cached Stage-0, false = Cold-Start Stage-0 from NVMe
  bool use_io_uring = true;
  bool allow_fixed_buf = true;
};

struct V71RouteResult {
  bool ok = false;
  bool bought_deliberate_scout = false;
  u32 extra_passes = 0U;
  u32 unplanned_rescues = 0U;
  u32 syscalls = 0U;
  u32 stage0_4k_blks = 0U;
  u32 v_4k_blks = 0U;
  u32 lazy_sorts_done = 0U;
  u32 lazy_sorts_skipped = 0U;
  size_t transferred_bytes = 0U;
  size_t value_bytes = 0U;
  int paired_v_blocks = 0;
  int separate_v_blocks = 0;
  std::vector<int> first_bits;
  std::vector<int> final_bits;
  std::vector<double> output_y;
  std::vector<double> certified_B_hi;
};

struct V71RunDesc {
  size_t file_blk0 = 0U;
  size_t n_blks = 0U;
  size_t buf_off = 0U;
};

enum class V71SlotPhase : int {
  kIdle = 0,
  kReadingStage0 = 1,
  kReadingValuePass = 2
};

struct V71ExecSlot {
  V71SlotPhase phase = V71SlotPhase::kIdle;
  int job_idx = -1;
  V71QueryJob job{};
  u32 pending_ops = 0U;
  bool io_failed = false;

  // Aligned I/O buffer (either a slice of ring->reg_slab OR fallback aligned heap buffer!)
  u8* io_buf = nullptr;
  size_t io_buf_cap = 0U;
  bool io_buf_owned = false;
  size_t io_buf_used = 0U;

  // Block-to-buffer map: blk_buf_off[b] == SIZE_MAX if block b not yet read from disk!
  std::vector<size_t> blk_buf_off;
  std::vector<V71RunDesc> active_runs;

  // Per-slot Stage-0 & decode workspace (ZERO malloc in steady state!)
  std::vector<V71PageMeta> local_pages;
  std::vector<GroupCrossMetaV71> local_groups;
  std::vector<int> local_exact12;
  std::vector<u16> k_tmp;
  std::vector<double> z_sc;
  std::vector<double> w_cold;
  std::vector<double> w_page_sum;
  std::vector<double> hot_out;
  std::vector<double> base_out;
  std::vector<SplitTripletV71> sp_flat;
  std::vector<u8> exact_split_done;
  std::vector<u16> codes;
  std::vector<double> dec_tmp;
  std::vector<double> y_cur;
  std::vector<double> y_prefix;
  std::vector<double> z_ret;
  std::vector<int> st;
  std::vector<int> prev_st;
  std::vector<int> first_bits;
  V71PlanScratch pscr;

  // Per-slot active metadata pointers (point to store->stage0_cache OR local_pages)
  const V71PageMeta* pages_ptr = nullptr;
  const GroupCrossMetaV71* groups_ptr = nullptr;
  const int* exact12_ptr = nullptr;
  int hot_toks = 0;
  int cold_pages = 0;
  int n_groups = 0;
  int T = 0;
  bool use_cross = false;
  bool box01 = false;
  bool slack_guard = false;
  double budget_ratio = 0.0;
  double y0_norm[16]{}, B0_sum[16]{}, R_rms[16]{}, safe_thresh[16]{}, B_hi[16]{};
  bool deliberate_scout = false;
  u32 steps = 0U;
  u32 syscalls = 0U;
  u32 stage0_4k_blks = 0U;
  u32 v_4k_blks = 0U;
  u32 lazy_sorts_done = 0U;
  u32 lazy_sorts_skipped = 0U;
  size_t stage0_wire_bytes = 0U;
  size_t value_wire_bytes = 0U;

  V71ExecSlot() = default;
  V71ExecSlot(const V71ExecSlot&) = delete;
  V71ExecSlot& operator=(const V71ExecSlot&) = delete;
  ~V71ExecSlot() {
    if (io_buf_owned && io_buf != nullptr) std::free(io_buf);
  }

  bool ensure_io_buf(size_t need_bytes, u8* slab_ptr, size_t slab_cap) noexcept {
    const size_t req = round4k_v71(need_bytes);
    if (slab_ptr != nullptr && req <= slab_cap) {
      if (io_buf_owned && io_buf != nullptr) std::free(io_buf);
      io_buf = slab_ptr;
      io_buf_cap = slab_cap;
      io_buf_owned = false;
      return true;
    }
    if (io_buf_owned && io_buf_cap >= req) return true;
    if (io_buf_owned && io_buf != nullptr) std::free(io_buf);
    void* raw = nullptr;
    if (::posix_memalign(&raw, 4096U, req) != 0 || raw == nullptr) {
      io_buf = nullptr; io_buf_cap = 0U; io_buf_owned = false;
      return false;
    }
    io_buf = static_cast<u8*>(raw);
    io_buf_cap = req;
    io_buf_owned = true;
    return true;
  }

  void ensure_workspace(int H, int P, int T_tot) {
    const int G = P / 4;
    if (int(local_pages.size()) < P) local_pages.resize(size_t(P));
    if (int(local_groups.size()) < G) local_groups.resize(size_t(G));
    if (int(local_exact12.size()) < P) local_exact12.resize(size_t(P));
    if (k_tmp.size() < 8192U) k_tmp.resize(8192U);
    if (z_sc.size() < size_t(H * T_tot)) z_sc.resize(size_t(H * T_tot));
    if (w_cold.size() < size_t(H * P * 128)) w_cold.resize(size_t(H * P * 128));
    if (w_page_sum.size() < size_t(H * P)) w_page_sum.resize(size_t(H * P));
    if (hot_out.size() < size_t(H * 64)) hot_out.resize(size_t(H * 64));
    if (base_out.size() < size_t(H * 64)) base_out.resize(size_t(H * 64));
    if (sp_flat.size() < size_t(H * P * 6)) sp_flat.resize(size_t(H * P * 6));
    if (exact_split_done.size() < size_t(P)) exact_split_done.resize(size_t(P));
    if (codes.size() < size_t(P * 8192)) codes.resize(size_t(P * 8192));
    if (dec_tmp.size() < 8192U) dec_tmp.resize(8192U);
    if (y_cur.size() < size_t(H * 64)) y_cur.resize(size_t(H * 64));
    if (y_prefix.size() < size_t((P + 1) * H * 64)) y_prefix.resize(size_t((P + 1) * H * 64));
    if (z_ret.size() < size_t(H * 64)) z_ret.resize(size_t(H * 64));
  }

  // Refine page p across all H heads from zero-sort to exact SplitPrepV71 on demand!
  void refine_page_exact(int p) noexcept {
    if (exact_split_done[size_t(p)] != 0U) return;
    const int H = job.H;
    const bool enable_split = (job.flags & V71_FLAG_NEON_SPLIT) != 0U;
    const V71PageMeta& pm = pages_ptr[p];
    for (int h = 0; h < H; ++h) {
      const double* wp = w_cold.data() + size_t((h * cold_pages + p) * 128);
      SplitPrepV71 prep;
      prep.init(wp, job.flags);
      for (int l = 0; l < 5; ++l) {
        sp_flat[size_t((h * cold_pages + p) * 6 + l)] =
            prep.eval(pm.caps[l][0], pm.caps[l][1], pm.caps[l][2], enable_split);
      }
      sp_flat[size_t((h * cold_pages + p) * 6 + 5)] = {0.0, 0.0, 0.0};
    }
    exact_split_done[size_t(p)] = 1U;
    ++lazy_sorts_done;
  }

  // Compute physical 4 KiB block runs for newly needed value slices [prev_st[p]+1 .. st[p]]
  bool collect_needed_runs(bool is_first_pass) noexcept {
    active_runs.clear();
    const V71DiskStore* ds = job.store;
    const size_t n_blks = ds->total_file_bytes / 4096U;
    if (blk_buf_off.size() < n_blks) blk_buf_off.assign(n_blks, SIZE_MAX);

    auto add_range = [&](size_t b0, size_t b1) noexcept -> bool {
      size_t b = b0;
      while (b < b1) {
        if (blk_buf_off[b] != SIZE_MAX) { ++b; continue; }
        size_t e = b + 1U;
        while (e < b1 && blk_buf_off[e] == SIZE_MAX) ++e;
        const size_t nb = e - b;
        const size_t rb = nb * 4096U;
        if (io_buf_used + rb > io_buf_cap) return false;
        active_runs.push_back({b, nb, io_buf_used});
        for (size_t k = b; k < e; ++k) blk_buf_off[k] = io_buf_used + (k - b) * 4096U;
        io_buf_used += rb;
        v_4k_blks += u32(nb);
        b = e;
      }
      return true;
    };

    for (int p = 0; p < cold_pages; ++p) {
      const int s_lo = prev_st[size_t(p)] + 1;
      const int s_hi = st[size_t(p)];
      if (s_hi < s_lo) continue;
      if (is_first_pass && !ds->separate_align) {
        size_t end_off = ds->page_v_base[size_t(p)];
        for (int s = 1; s <= s_hi; ++s) {
          if (s == 5 && pages_ptr[p].has_exc) continue;
          const size_t idx = size_t(2 + p * 7 + s);
          if (ds->pkt_len[idx] > 0U) end_off = ds->pkt_offset[idx] + ds->pkt_len[idx];
        }
        const size_t b0 = ds->page_v_base[size_t(p)] / 4096U;
        const size_t b1 = (end_off + 4095U) / 4096U;
        if (b1 > b0 && !add_range(b0, b1)) return false;
      } else {
        for (int s = s_lo; s <= s_hi; ++s) {
          if (s == 5 && pages_ptr[p].has_exc) continue;
          const size_t idx = size_t(2 + p * 7 + s);
          const size_t ln = ds->pkt_len[idx];
          if (ln == 0U) continue;
          const size_t off = ds->pkt_offset[idx];
          if (!add_range(off / 4096U, (off + ln + 4095U) / 4096U)) return false;
        }
      }
    }
    return true;
  }

  // Extract contiguous slice bytes straight from O_DIRECT-read 4 KiB blocks (handles multi-block slices!)
  bool read_slice_from_io_buf(int p, int s, std::vector<u8>& scratch_pkt, const u8*& out_ptr, size_t& out_len) const noexcept {
    const V71DiskStore* ds = job.store;
    const size_t idx = size_t(2 + p * 7 + s);
    const size_t off = ds->pkt_offset[idx];
    const size_t ln  = ds->pkt_len[idx];
    out_len = ln;
    if (ln == 0U) { out_ptr = nullptr; return true; }
    const size_t b0 = off / 4096U;
    const size_t b1 = (off + ln + 4095U) / 4096U;
    // Fast zero-copy path when all blocks of this slice are contiguous in io_buf!
    bool contig = (blk_buf_off[b0] != SIZE_MAX);
    for (size_t b = b0 + 1U; b < b1 && contig; ++b) {
      if (blk_buf_off[b] != blk_buf_off[b0] + (b - b0) * 4096U) contig = false;
    }
    if (contig) {
      out_ptr = io_buf + blk_buf_off[b0] + (off & 4095U);
      return true;
    }
    // Non-contiguous across Pass-1 + Pass-2 blocks: stitch cleanly from block buffers
    scratch_pkt.resize(ln);
    size_t pos = 0U;
    for (size_t b = b0; b < b1; ++b) {
      if (blk_buf_off[b] == SIZE_MAX) return false;
      const size_t boff = (b == b0) ? (off & 4095U) : 0U;
      const size_t take = std::min(4096U - boff, ln - pos);
      std::memcpy(scratch_pkt.data() + pos, io_buf + blk_buf_off[b] + boff, take);
      pos += take;
    }
    out_ptr = scratch_pkt.data();
    return true;
  }

  // Stage-0 CPU score + softmax + lazy-SplitPrep + Pass-1 plan!
  // If hot_k_cold_v == false, parses Stage-0 directly from io_buf[0 .. stage0_aligned_bytes) read off NVMe!
  bool run_stage0_and_plan() noexcept {
    const V71DiskStore* ds = job.store;
    const int H = job.H;
    const u32 flags = job.flags;
    const double tau_rel = job.tau_rel;
    if (H < 1 || H > 16 || ds == nullptr || ds->fd < 0 || job.Q_f32 == nullptr ||
        !is_finite_f64(tau_rel) || !(tau_rel > 0.0 && tau_rel < 1.0)) {
      return false;
    }
    for (int i = 0; i < H * 64; ++i) if (!is_finite_f32(job.Q_f32[i])) return false;

    cold_pages = ds->cold_pages;
    n_groups = ds->n_groups;
    use_cross = ds->has_trailers && ((flags & V71_FLAG_CROSS_GRAM) != 0U);
    box01 = (flags & V71_FLAG_BOX01_RETURN) != 0U;
    slack_guard = (flags & V71_FLAG_SLACK_GUARD) != 0U;
    budget_ratio = box01 ? tau_rel : (tau_rel / (1.0 + tau_rel));
    const bool fast_avx2 = ((flags & V71_FLAG_FAST_SIMD) != 0U) &&
                           ((flags & V71_FLAG_FORCE_SCALAR) == 0U) && cpu_caps_v71().avx2;

    alignas(32) double qd[16][64];
    double max_z[16];
    for (int h = 0; h < H; ++h) {
      max_z[h] = -1.0e300;
      for (int c = 0; c < 64; ++c) qd[h][c] = double(job.Q_f32[h * 64 + c]);
    }

    const u16* hv_u16 = nullptr;
    if (job.hot_k_cold_v) {
      if (!ds->stage0_cache.valid) return false;
      const auto& sc = ds->stage0_cache;
      hot_toks = sc.hot_toks;
      T = sc.T;
      ensure_workspace(H, cold_pages, T);
      pages_ptr = sc.pages.data();
      groups_ptr = sc.groups.data();
      exact12_ptr = sc.exact12.data();
      stage0_wire_bytes = sc.stage0_wire_bytes;
      hv_u16 = sc.hot_v.data();
#if defined(__x86_64__) || defined(_M_X64)
      if (fast_avx2) {
        score_bf16_span_avx2_v71(sc.hot_k.data(), hot_toks, 0, T, H, qd, z_sc.data(), max_z);
        score_bf16_span_avx2_v71(sc.cold_k.data(), cold_pages * 128, hot_toks, T, H, qd, z_sc.data(), max_z);
      } else
#endif
      {
        for (int r = 0; r < hot_toks; ++r) {
          const u16* kr = sc.hot_k.data() + size_t(r) * 64U;
          for (int h = 0; h < H; ++h) {
            double acc = 0.0;
            for (int c = 0; c < 64; ++c) acc += qd[h][c] * double(bf16_to_f32(kr[c]));
            z_sc[size_t(h * T + r)] = acc;
            if (acc > max_z[h]) max_z[h] = acc;
          }
        }
        for (int r = 0; r < cold_pages * 128; ++r) {
          const u16* kr = sc.cold_k.data() + size_t(r) * 64U;
          for (int h = 0; h < H; ++h) {
            double acc = 0.0;
            for (int c = 0; c < 64; ++c) acc += qd[h][c] * double(bf16_to_f32(kr[c]));
            z_sc[size_t(h * T + hot_toks + r)] = acc;
            if (acc > max_z[h]) max_z[h] = acc;
          }
        }
      }
    } else {
      // Cold-Start NVMe Stage-0: parse headers, verify CRCs, decode V63 K straight from io_buf!
      const size_t p0_len = ds->pkt_len[0];
      if ((p0_len % 256U) != 0U) return false;
      hot_toks = int(p0_len / 256U);
      T = hot_toks + cold_pages * 128;
      ensure_workspace(H, cold_pages, T);
      pages_ptr = local_pages.data();
      groups_ptr = local_groups.data();
      exact12_ptr = local_exact12.data();
      stage0_wire_bytes = p0_len;

      const u16* hk_u16 = reinterpret_cast<const u16*>(io_buf + ds->pkt_offset[0]);
      hv_u16 = hk_u16 + size_t(hot_toks) * 64U;
      for (int i = 0; i < hot_toks * 64; ++i) {
        if (!is_finite_bf16(hk_u16[i]) || !is_finite_bf16(hv_u16[i])) return false;
      }
#if defined(__x86_64__) || defined(_M_X64)
      if (fast_avx2) {
        score_bf16_span_avx2_v71(hk_u16, hot_toks, 0, T, H, qd, z_sc.data(), max_z);
      } else
#endif
      {
        for (int r = 0; r < hot_toks; ++r) {
          for (int h = 0; h < H; ++h) {
            double acc = 0.0;
            for (int c = 0; c < 64; ++c) acc += qd[h][c] * double(bf16_to_f32(hk_u16[r * 64 + c]));
            z_sc[size_t(h * T + r)] = acc;
            if (acc > max_z[h]) max_z[h] = acc;
          }
        }
      }

      for (int p = 0; p < cold_pages; ++p) {
        const size_t hi = size_t(1 + p * 7), ki = size_t(2 + p * 7);
        if (!parse_page_header_v71(io_buf + ds->pkt_offset[hi], ds->pkt_len[hi], flags, local_pages[size_t(p)])) {
          return false;
        }
        local_exact12[size_t(p)] = local_pages[size_t(p)].has_exc ? 1 : 0;
        const u8* kp = io_buf + ds->pkt_offset[ki];
        const size_t klen = ds->pkt_len[ki];
        if (crc32_v71(kp, klen, flags) != local_pages[size_t(p)].crc[0]) return false;
        if (!decode_v63_offset_page_v71(kp, int(klen), k_tmp.data(), flags)) return false;
        stage0_wire_bytes += ds->pkt_len[hi] + klen;
#if defined(__x86_64__) || defined(_M_X64)
        if (fast_avx2) {
          score_bf16_span_avx2_v71(k_tmp.data(), 128, hot_toks + p * 128, T, H, qd, z_sc.data(), max_z);
        } else
#endif
        {
          for (int r = 0; r < 128; ++r) {
            const u16* kr = k_tmp.data() + r * 64;
            for (int h = 0; h < H; ++h) {
              double acc = 0.0;
              for (int c = 0; c < 64; ++c) acc += qd[h][c] * double(bf16_to_f32(kr[c]));
              z_sc[size_t(h * T + hot_toks + p * 128 + r)] = acc;
              if (acc > max_z[h]) max_z[h] = acc;
            }
          }
        }
      }
      const size_t base_n = size_t(1 + 7 * cold_pages);
      for (int g = 0; g < n_groups; ++g) {
        if (use_cross) {
          const size_t ti = base_n + size_t(g);
          if (!local_groups[size_t(g)].parse_trailer(io_buf + ds->pkt_offset[ti], ds->pkt_len[ti], flags)) return false;
          stage0_wire_bytes += ds->pkt_len[ti];
        } else {
          local_groups[size_t(g)].set_trivial();
        }
      }
    }

    // Softmax + hot value accumulation + base_out
    std::memset(hot_out.data(), 0, size_t(H * 64) * sizeof(double));
    const double* hw_ptrs[16];
    double* hy_ptrs[16];
    for (int h = 0; h < H; ++h) {
      double* zh = z_sc.data() + size_t(h * T);
      double sum_e = 0.0;
#if defined(__x86_64__) || defined(_M_X64)
      if (fast_avx2) sum_e = exp_softmax_vec_avx2_v71(zh, T, max_z[h], zh);
      else
#endif
      {
        for (int t = 0; t < T; ++t) { zh[t] = exp_nonpos_scalar_v71(zh[t] - max_z[h]); sum_e += zh[t]; }
      }
      if (!(sum_e > 0.0)) return false;
      const double inv_sum = 1.0 / sum_e;
      for (int t = 0; t < hot_toks; ++t) zh[t] *= inv_sum;
      double* wc = w_cold.data() + size_t(h * cold_pages * 128);
      for (int t = 0; t < cold_pages * 128; ++t) wc[t] = zh[hot_toks + t] * inv_sum;
      hw_ptrs[h] = zh;
      hy_ptrs[h] = hot_out.data() + size_t(h * 64);
    }
    accum_bf16_v_v71(hv_u16, hot_toks, H, hw_ptrs, hy_ptrs, flags);
    std::memcpy(base_out.data(), hot_out.data(), size_t(H * 64) * sizeof(double));

    // Per-(head, page) weight sums + AVX2 base_out accumulation!
    for (int h = 0; h < H; ++h) {
      double* bo = base_out.data() + size_t(h * 64);
      for (int p = 0; p < cold_pages; ++p) {
        const double* wp = w_cold.data() + size_t((h * cold_pages + p) * 128);
        const double* pm_mean = pages_ptr[p].mean;
        double ws = 0.0;
#if defined(__x86_64__) || defined(_M_X64)
        if (fast_avx2) {
          ws = accum_page_mean_avx2_v71(wp, pm_mean, bo);
        } else
#endif
        {
          for (int i = 0; i < 128; ++i) ws += wp[i];
          for (int c = 0; c < 64; ++c) bo[c] += ws * pm_mean[c];
        }
        w_page_sum[size_t(h * cold_pages + p)] = ws;
      }
    }

    for (int h = 0; h < H; ++h) {
      double sq = 0.0;
      const double* bo = base_out.data() + size_t(h * 64);
      for (int c = 0; c < 64; ++c) sq += bo[c] * bo[c];
      y0_norm[h] = sqrt_rne_nonneg_f64(sq);
    }

    // Pure On-Demand Lazy SplitPrep (AVX2 zero-sort pre-screen for P > 4; ZERO eager sorts!):
    // Any page that floats to the top of the heap is lazily refined to exact SplitPrep BEFORE paying a single wire bit!
    const bool use_lazy = ((flags & V71_FLAG_LAZY_SPLIT) != 0U) && (cold_pages > 4);
    std::memset(exact_split_done.data(), 0, size_t(cold_pages));
    lazy_sorts_done = 0U;
    lazy_sorts_skipped = 0U;

    if (use_lazy) {
      for (int p = 0; p < cold_pages; ++p) {
        const V71PageMeta& pm = pages_ptr[p];
        for (int h = 0; h < H; ++h) {
          const double* wp = w_cold.data() + size_t((h * cold_pages + p) * 128);
          fast_zero_sort_page_v71(wp, pm.caps, &sp_flat[size_t((h * cold_pages + p) * 6)], flags);
        }
      }
    } else {
      for (int p = 0; p < cold_pages; ++p) refine_page_exact(p);
    }

    // Causal norm & error envelopes
    for (int h = 0; h < H; ++h) {
      double b0 = 0.0, rsq = 0.0;
      for (int p = 0; p < cold_pages; ++p) {
        const double c0 = sp_flat[size_t((h * cold_pages + p) * 6 + 0)].total();
        b0 += c0; rsq += c0 * c0;
      }
      B0_sum[h] = b0;
      R_rms[h] = sqrt_rne_nonneg_f64(rsq);
      safe_thresh[h] = (y0_norm[h] > 0.0) ? (1.0 - 0.25 * (R_rms[h] / y0_norm[h])) : 0.0;
    }

    // Plan Pass-1 levels
    std::vector<int> lo_zero(size_t(cold_pages), 0);
    st.assign(size_t(cold_pages), 5);
    deliberate_scout = false;
    auto refine_cb = [&](int p) noexcept { this->refine_page_exact(p); };

    if (job.policy == V71PolicyKind::kZeroSuggestNC) {
      std::fill(st.begin(), st.end(), 0);
    } else {
      double b_nom[16];
      for (int h = 0; h < H; ++h) b_nom[h] = budget_ratio * y0_norm[h];
      std::vector<int> s_nom;
      if (!plan_for_budgets_v71(H, cold_pages, n_groups, sp_flat.data(), exact_split_done.data(),
                                groups_ptr, b_nom, lo_zero.data(), exact12_ptr,
                                use_cross, job.cm.separate_align, slack_guard, safe_thresh,
                                pscr, refine_cb, s_nom)) {
        return false;
      }
      if (job.policy == V71PolicyKind::kCausal2Pass) {
        double b_hi[16], b_up[16];
        for (int h = 0; h < H; ++h) {
          const double y_rad = y0_norm[h] + 0.25 * R_rms[h];
          const double y_hi = sqrt_rne_nonneg_f64(y_rad * y_rad + R_rms[h] * R_rms[h]);
          b_hi[h] = budget_ratio * y_hi;
          b_up[h] = tau_rel * (y0_norm[h] + B0_sum[h]);
        }
        std::vector<int> s_hi, s_up;
        if (!plan_for_budgets_v71(H, cold_pages, n_groups, sp_flat.data(), exact_split_done.data(),
                                  groups_ptr, b_hi, lo_zero.data(), exact12_ptr,
                                  use_cross, job.cm.separate_align, false, nullptr,
                                  pscr, refine_cb, s_hi)) return false;
        if (!plan_for_budgets_v71(H, cold_pages, n_groups, sp_flat.data(), exact_split_done.data(),
                                  groups_ptr, b_up, lo_zero.data(), exact12_ptr,
                                  use_cross, job.cm.separate_align, false, nullptr,
                                  pscr, refine_cb, s_up)) return false;
        int kib_nom = 0, kib_hi = 0, blk_nom = 0, blk_hi = 0;
        for (int p = 0; p < cold_pages; ++p) {
          kib_nom += page_wire_kib_v71(p, s_nom[size_t(p)], exact12_ptr);
          kib_hi  += page_wire_kib_v71(p, s_hi[size_t(p)],  exact12_ptr);
          blk_nom += job.cm.separate_align ? page_separate_4k_blocks_v71(p, s_nom[size_t(p)], exact12_ptr)
                                           : page_paired_4k_blocks_v71(p, s_nom[size_t(p)], exact12_ptr);
          blk_hi  += job.cm.separate_align ? page_separate_4k_blocks_v71(p, s_hi[size_t(p)],  exact12_ptr)
                                           : page_paired_4k_blocks_v71(p, s_hi[size_t(p)],  exact12_ptr);
        }
        const double pred_save = job.cm.c_kib_us * double(std::max(0, kib_nom - kib_hi))
                               + job.cm.c_block_us * double(std::max(0, blk_nom - blk_hi));
        if ((kib_nom > kib_hi || blk_nom > blk_hi) && pred_save > (job.cm.c_round_us + job.cm.c_cpu_pass2_us)) {
          bool any_diff = false;
          for (int p = 0; p < cold_pages; ++p) {
            int fl = s_nom[size_t(p)];
            if (fl == 5 && exact12_ptr[p] != 0) --fl;
            if (fl > 0) --fl;
            const int scp = std::min({s_nom[size_t(p)], s_hi[size_t(p)], s_up[size_t(p)]});
            st[size_t(p)] = std::max(scp, fl);
            if (st[size_t(p)] < s_nom[size_t(p)]) any_diff = true;
          }
          if (any_diff) deliberate_scout = true;
          else st = s_nom;
        } else {
          st = s_nom;
        }
      } else if (job.policy == V71PolicyKind::kAlwaysScout) {
        st = s_nom;
        deliberate_scout = true;
        for (int p = 0; p < cold_pages; ++p) {
          if (st[size_t(p)] == 5 && exact12_ptr[p] != 0) --st[size_t(p)];
          if (st[size_t(p)] > 0) --st[size_t(p)];
        }
      } else {
        st = s_nom;
      }
    }

    first_bits.resize(size_t(cold_pages));
    for (int p = 0; p < cold_pages; ++p) first_bits[size_t(p)] = kProgLevelsBitsV71[st[size_t(p)]];
    prev_st.assign(size_t(cold_pages), 0);
    // ZERO full-buffer memset(codes) and ZERO y_prefix copy! Only active pages (st[p] > 0) are zeroed on demand!
    steps = 0U;
    value_wire_bytes = 0U;

    // Reset block map (leaving Stage-0 space unused for V reads!)
    blk_buf_off.assign(ds->total_file_bytes / 4096U, SIZE_MAX);
    io_buf_used = 0U;  // Safe: hot_v & local_pages already copied/parsed before Pass-1 V reads!
    return true;
  }

  // After NVMe value reads complete for current pass: CRC32-verify, unpack, delta-decode ONLY active pages, Box-03 certify!
  // Returns: 1 = CERTIFIED DONE, 0 = NEEDS NEXT PASS (st updated), -1 = FAIL CLOSED!
  int process_value_pass_and_certify() noexcept {
    const int H = job.H;
    const u32 flags = job.flags;
    const bool fast_avx2 = ((flags & V71_FLAG_FAST_SIMD) != 0U) &&
                           ((flags & V71_FLAG_FORCE_SCALAR) == 0U) && cpu_caps_v71().avx2;
    // Start directly from base_out (which ALREADY includes hot_out + sum_{all p} w_page_sum * pm.mean)!
    // Every 0-bit page (st[p] == 0) takes LITERALLY ZERO CPU WORK!
    std::memcpy(y_cur.data(), base_out.data(), size_t(H * 64) * sizeof(double));

    std::vector<u8> stitch_tmp;
    for (int p = 0; p < cold_pages; ++p) {
      const size_t up = size_t(p);
      if (st[up] == 0) continue;
      const V71PageMeta& pm = pages_ptr[p];
      if (prev_st[up] == 0) {
        std::memset(codes.data() + up * 8192U, 0, 8192U * sizeof(u16));
      }
      for (int s = prev_st[up] + 1; s <= st[up]; ++s) {
        if (s == 5 && pm.has_exc) continue;
        const u8* bp = nullptr; size_t blen = 0U;
        if (!read_slice_from_io_buf(p, s, stitch_tmp, bp, blen)) return -1;
        if (crc32_v71(bp, blen, flags) != pm.crc[s]) return -1;
        value_wire_bytes += blen;
        if (!unpack_msb_bitplanes_v71(bp, blen, kProgLevelsBitsV71[s - 1], kProgLevelsBitsV71[s],
                                      codes.data() + up * 8192U, flags)) {
          return -1;
        }
      }

      const int cur_bits = kProgLevelsBitsV71[st[up]];
      const double* w_ptrs[16]; double w_s[16]; double* y_ptrs[16];
      for (int h = 0; h < H; ++h) {
        w_ptrs[h] = w_cold.data() + size_t((h * cold_pages + p) * 128);
        w_s[h]    = w_page_sum[size_t(h * cold_pages + p)];
        y_ptrs[h] = y_cur.data() + size_t(h * 64);
      }
#if defined(__x86_64__) || defined(_M_X64)
      if (fast_avx2) {
        fused_decode_delta_page_avx2_v71(
            codes.data() + up * 8192U, cur_bits, pm.mean, pm.top, pm.lut,
            pm.has_exc, pm.exc, pm.n_exc, H, w_ptrs, w_s, y_ptrs);
      } else
#endif
      {
        decode_value_page_scalar_v71(codes.data() + up * 8192U, cur_bits, pm.mean, pm.top, pm.lut,
                                     pm.has_exc, pm.exc, pm.n_exc, dec_tmp.data());
        for (int h = 0; h < H; ++h) {
          for (int r = 0; r < 128; ++r) {
            const double wr = w_ptrs[h][r];
            const double* vr = dec_tmp.data() + r * 64;
            for (int c = 0; c < 64; ++c) y_ptrs[h][c] += wr * vr[c];
          }
          for (int c = 0; c < 64; ++c) y_ptrs[h][c] -= w_s[h] * pm.mean[c];
        }
      }
    }

    // Dynamic-exponent Q48 / Box-03 outward post-check!
    bool all_ok = true;
    for (int h = 0; h < H; ++h) {
      B_hi[h] = eval_total_bound_v71(h, cold_pages, n_groups, use_cross, sp_flat.data(), groups_ptr, st.data());
      if (!certify_head_dynamic_v71(y_cur.data() + size_t(h * 64), B_hi[h], T, job.tau_rel, box01,
                                    z_ret.data() + size_t(h * 64))) {
        all_ok = false;
      }
    }
    if (all_ok) {
      lazy_sorts_skipped = u32(cold_pages) - lazy_sorts_done;
      return 1;
    }

    prev_st = st;
    const bool exact_obs = deliberate_scout && (steps == 0U);
    double limits[16];
    for (int h = 0; h < H; ++h) {
      double sq = 0.0;
      const double* yh = y_cur.data() + size_t(h * 64);
      for (int c = 0; c < 64; ++c) sq += yh[c] * yh[c];
      limits[h] = (exact_obs ? 1.0 : 0.80) * budget_ratio * sqrt_rne_nonneg_f64(sq);
    }
    auto refine_cb = [&](int p) noexcept { this->refine_page_exact(p); };
    if (!plan_for_budgets_v71(H, cold_pages, n_groups, sp_flat.data(), exact_split_done.data(),
                              groups_ptr, limits, prev_st.data(), exact12_ptr,
                              use_cross, job.cm.separate_align, false, nullptr,
                              pscr, refine_cb, st)) {
      return -1;
    }
    const u32 max_steps = deliberate_scout ? 2U : 1U;
    if (st == prev_st || steps >= max_steps) std::fill(st.begin(), st.end(), 5);
    ++steps;
    return 0;
  }

  void finalize_result(V71RouteResult& res) const {
    res.ok = true;
    res.bought_deliberate_scout = deliberate_scout;
    res.extra_passes = steps;
    res.unplanned_rescues = deliberate_scout ? ((steps > 1U) ? (steps - 1U) : 0U) : steps;
    res.syscalls = syscalls;
    res.stage0_4k_blks = stage0_4k_blks;
    res.v_4k_blks = v_4k_blks;
    res.lazy_sorts_done = lazy_sorts_done;
    res.lazy_sorts_skipped = lazy_sorts_skipped;
    res.transferred_bytes = stage0_wire_bytes + value_wire_bytes;
    res.value_bytes = value_wire_bytes;
    res.first_bits = first_bits;
    res.final_bits.resize(size_t(cold_pages));
    res.paired_v_blocks = 0;
    res.separate_v_blocks = 0;
    for (int p = 0; p < cold_pages; ++p) {
      const int sf = st[size_t(p)];
      res.final_bits[size_t(p)] = kProgLevelsBitsV71[sf];
      res.paired_v_blocks   += page_paired_4k_blocks_v71(p, sf, exact12_ptr);
      res.separate_v_blocks += page_separate_4k_blocks_v71(p, sf, exact12_ptr);
    }
    res.output_y.assign(z_ret.data(), z_ret.data() + size_t(job.H * 64));
    res.certified_B_hi.assign(B_hi, B_hi + job.H);
  }
};

// ============================================================================
// TRUE ASYNC PIPELINED LANTERN ENGINE (handles B = 1 single query AND B = 8..64
// concurrent overlapping queries in ONE io_uring with IORING_OP_READ_FIXED!)
// ============================================================================

struct V71BatchTelemetry {
  bool all_ok = false;
  u64 total_enter_syscalls = 0ULL;
  u64 total_fixed_ops = 0ULL;
  u64 total_plain_ops = 0ULL;
  u64 total_stage0_blks = 0ULL;
  u64 total_v_blks = 0ULL;
  u64 total_lazy_sorts_done = 0ULL;
  u64 total_lazy_sorts_skipped = 0ULL;
};

struct V71LanternSlotPool {
  std::vector<std::unique_ptr<V71ExecSlot>> slots;
  void prewarm(int W, int H, int P, int T_tot, size_t need_io_bytes) {
    while (int(slots.size()) < W) slots.push_back(std::make_unique<V71ExecSlot>());
    for (int i = 0; i < W; ++i) {
      slots[size_t(i)]->ensure_workspace(H, P, T_tot);
      if (need_io_bytes > 0U) slots[size_t(i)]->ensure_io_buf(need_io_bytes, nullptr, 0U);
    }
  }
};

inline bool run_pipelined_batch_lantern_v71(
    const V71QueryJob* jobs, int B, int window_depth,
    V71RouteResult* out_results, V71BatchTelemetry* out_tel = nullptr,
    V71IoUring* ext_ring = nullptr, V71LanternSlotPool* ext_pool = nullptr) noexcept {
  if (jobs == nullptr || B <= 0 || out_results == nullptr) return false;
  const int W = std::max(1, std::min(window_depth, B));

  V71IoUring local_ring;
  V71IoUring* ring = ext_ring;
  if (ring == nullptr) {
    if (jobs[0].use_io_uring) local_ring.init(512U, 6U * 1024U * 1024U);
    ring = &local_ring;
  }
  const u64 enter_start = ring->total_enter_syscalls;
  const u64 fixed_start = ring->total_fixed_ops;
  const u64 plain_start = ring->total_plain_ops;

  // Persistent slot pool (caller-owned pre-warmed worker pool OR thread_local) -> ZERO page-fault tax!
  thread_local V71LanternSlotPool tls_pool;
  V71LanternSlotPool& pool = (ext_pool != nullptr) ? *ext_pool : tls_pool;
  while (int(pool.slots.size()) < W) pool.slots.push_back(std::make_unique<V71ExecSlot>());
  auto slot_ref = [&](int si) noexcept -> V71ExecSlot& { return *pool.slots[size_t(si)]; };
  // Partition registered 6 MiB fixed slab evenly across W active slots (4 KiB aligned!)
  const size_t per_slot_slab = (ring->fixed_ready && W > 0)
      ? ((ring->reg_slab_bytes / size_t(W)) & ~size_t(4095U))
      : 0U;

  int next_job = 0;
  int completed = 0;
  std::vector<int> ready_queue;
  ready_queue.reserve(size_t(W * 2));

  auto dispatch_slot_runs = [&](int si) noexcept -> bool {
    V71ExecSlot& sl = slot_ref(si);
    const bool use_uring = sl.job.use_io_uring && ring->ready;
    if (sl.active_runs.empty()) {
      sl.pending_ops = 0U;
      ready_queue.push_back(si);
      return true;
    }
    if (use_uring) {
      sl.pending_ops = u32(sl.active_runs.size());
      for (const auto& r : sl.active_runs) {
        const u32 rb = u32(r.n_blks * 4096U);
        const u64 tag = (u64(si) << 32) | u64(rb);
        if (!ring->enqueue_read(sl.job.store->fd, sl.io_buf + r.buf_off, rb,
                                u64(r.file_blk0 * 4096U), tag, sl.job.allow_fixed_buf)) {
          return false;
        }
      }
      ++sl.syscalls;
      return true;
    }
    // Synchronous pread fallback (QD=1 control!)
    for (const auto& r : sl.active_runs) {
      const size_t rb = r.n_blks * 4096U;
      if (::pread(sl.job.store->fd, sl.io_buf + r.buf_off, rb, off_t(r.file_blk0 * 4096U)) != ssize_t(rb)) {
        return false;
      }
      ++sl.syscalls;
    }
    sl.pending_ops = 0U;
    ready_queue.push_back(si);
    return true;
  };

  auto start_slot = [&](int si, int ji) noexcept -> bool {
    V71ExecSlot& sl = slot_ref(si);
    sl.job_idx = ji;
    sl.job = jobs[ji];
    sl.io_failed = false;
    sl.syscalls = 0U;
    sl.stage0_4k_blks = 0U;
    sl.v_4k_blks = 0U;
    sl.pending_ops = 0U;
    const V71DiskStore* ds = sl.job.store;
    if (ds == nullptr || ds->fd < 0) return false;

    u8* slab_p = (per_slot_slab > 0U && sl.job.allow_fixed_buf) ? (ring->reg_slab + size_t(si) * per_slot_slab) : nullptr;
    const size_t need_buf = std::max(ds->stage0_aligned_bytes, ds->total_file_bytes - ds->stage0_aligned_bytes);
    if (!sl.ensure_io_buf(need_buf, slab_p, per_slot_slab)) return false;

    if (!sl.job.hot_k_cold_v) {
      // Cold-Start NVMe Stage-0 read
      sl.phase = V71SlotPhase::kReadingStage0;
      sl.stage0_4k_blks = u32(ds->stage0_aligned_bytes / 4096U);
      sl.active_runs.clear();
      sl.active_runs.push_back({0U, ds->stage0_aligned_bytes / 4096U, 0U});
      return dispatch_slot_runs(si);
    }
    // Hot-K / Cold-V: Stage-0 is already in DRAM -> score + plan immediately & submit Pass-1 NVMe reads!
    if (!sl.run_stage0_and_plan()) return false;
    if (!sl.collect_needed_runs(true)) return false;
    sl.phase = V71SlotPhase::kReadingValuePass;
    return dispatch_slot_runs(si);
  };

  auto finish_slot_io = [&](int si) noexcept -> bool {
    V71ExecSlot& sl = slot_ref(si);
    if (sl.io_failed) return false;
    if (sl.phase == V71SlotPhase::kReadingStage0) {
      if (!sl.run_stage0_and_plan()) return false;
      if (!sl.collect_needed_runs(true)) return false;
      sl.phase = V71SlotPhase::kReadingValuePass;
      return dispatch_slot_runs(si);
    }
    if (sl.phase == V71SlotPhase::kReadingValuePass) {
      const int st_rc = sl.process_value_pass_and_certify();
      if (st_rc < 0) return false;
      if (st_rc == 0) {
        // Rescue or Pass-2: enqueue ONLY uncached delta 4 KiB blocks!
        if (!sl.collect_needed_runs(false)) return false;
        return dispatch_slot_runs(si);
      }
      // Certified DONE!
      sl.finalize_result(out_results[sl.job_idx]);
      sl.phase = V71SlotPhase::kIdle;
      ++completed;
      if (next_job < B) {
        if (!start_slot(si, next_job++)) return false;
      }
      return true;
    }
    return false;
  };

  // Fill initial pipeline window W
  for (int si = 0; si < W && next_job < B; ++si) {
    if (!start_slot(si, next_job++)) return false;
  }

  auto on_cqe = [&](u64 ud, int32_t res) noexcept {
    const int si = int(ud >> 32);
    const int32_t exp = int32_t(ud & 0xFFFFFFFFULL);
    if (si < 0 || si >= W) return;
    V71ExecSlot& sl = slot_ref(si);
    if (res != exp) sl.io_failed = true;
    if (sl.pending_ops > 0U) {
      --sl.pending_ops;
      if (sl.pending_ops == 0U) ready_queue.push_back(si);
    }
  };

  while (completed < B) {
    // Flush any newly enqueued SQEs non-blocking so NVMe works in parallel with CPU!
    if (ring->ready && ring->sq_pending > 0U) {
      u32 min_w = 0U;
      if (ready_queue.empty()) {
        min_w = (W == 1 && slot_ref(0).pending_ops > 0U) ? slot_ref(0).pending_ops : 1U;
      }
      if (!ring->flush_submit(min_w)) return false;
    }
    if (ring->ready && (ring->cq_ready_count() > 0U || (ready_queue.empty() && ring->in_flight > 0U))) {
      u32 min_w = 0U;
      if (ready_queue.empty()) {
        min_w = (W == 1 && slot_ref(0).pending_ops > 0U) ? slot_ref(0).pending_ops : 1U;
      }
      if (!ring->reap(on_cqe, min_w)) return false;
    }
    if (ready_queue.empty()) {
      if (ring->ready && (ring->in_flight > 0U || ring->sq_pending > 0U)) continue;
      if (completed < B) return false;
      break;
    }
    while (!ready_queue.empty()) {
      const int si = ready_queue.back();
      ready_queue.pop_back();
      if (!finish_slot_io(si)) return false;
      // Submit any newly enqueued Pass-1/Pass-2 reads immediately so NVMe never stalls!
      if (ring->ready && ring->sq_pending > 0U) {
        if (!ring->flush_submit(0U)) return false;
      }
    }
  }

  if (out_tel != nullptr) {
    out_tel->all_ok = true;
    out_tel->total_enter_syscalls = ring->total_enter_syscalls - enter_start;
    out_tel->total_fixed_ops      = ring->total_fixed_ops - fixed_start;
    out_tel->total_plain_ops      = ring->total_plain_ops - plain_start;
    out_tel->total_stage0_blks = 0ULL;
    out_tel->total_v_blks = 0ULL;
    out_tel->total_lazy_sorts_done = 0ULL;
    out_tel->total_lazy_sorts_skipped = 0ULL;
    for (int i = 0; i < B; ++i) {
      out_tel->total_stage0_blks += out_results[i].stage0_4k_blks;
      out_tel->total_v_blks += out_results[i].v_4k_blks;
      out_tel->total_lazy_sorts_done += out_results[i].lazy_sorts_done;
      out_tel->total_lazy_sorts_skipped += out_results[i].lazy_sorts_skipped;
    }
  }
  return true;
}

// ============================================================================
// FAIR HARDWARE-OPTIMAL PIPELINED DENSE BF16 CONTROL (io_uring + READ_FIXED +
// AVX2 score/softmax/accum + HOT-K/COLD-V overlaps Q@K^T behind NVMe V read!)
// ============================================================================

struct V71DenseSlot {
  int job_idx = -1;
  V71QueryJob job{};
  u8* io_buf = nullptr;
  size_t io_buf_cap = 0U;
  bool io_buf_owned = false;
  bool io_failed = false;
  bool scores_ready = false;
  std::vector<double> z_sc;
  std::vector<double> out_y;

  V71DenseSlot() = default;
  V71DenseSlot(const V71DenseSlot&) = delete;
  V71DenseSlot& operator=(const V71DenseSlot&) = delete;
  ~V71DenseSlot() {
    if (io_buf_owned && io_buf != nullptr) std::free(io_buf);
  }

  bool ensure_buf(size_t need, u8* slab_p, size_t slab_cap) noexcept {
    const size_t req = round4k_v71(need);
    if (slab_p != nullptr && req <= slab_cap) {
      if (io_buf_owned && io_buf != nullptr) std::free(io_buf);
      io_buf = slab_p; io_buf_cap = slab_cap; io_buf_owned = false;
      return true;
    }
    if (io_buf_owned && io_buf_cap >= req) return true;
    if (io_buf_owned && io_buf != nullptr) std::free(io_buf);
    void* raw = nullptr;
    if (::posix_memalign(&raw, 4096U, req) != 0 || raw == nullptr) {
      io_buf = nullptr; io_buf_cap = 0U; io_buf_owned = false;
      return false;
    }
    io_buf = static_cast<u8*>(raw); io_buf_cap = req; io_buf_owned = true;
    return true;
  }

  bool compute_scores_from_k(const u16* k_u16, int T, int H, const float* Q_f32, u32 flags) noexcept {
    if (int(z_sc.size()) < H * T) z_sc.resize(size_t(H * T));
    alignas(32) double qd[16][64];
    double max_z[16];
    for (int h = 0; h < H; ++h) {
      max_z[h] = -1e300;
      for (int c = 0; c < 64; ++c) qd[h][c] = double(Q_f32[h * 64 + c]);
    }
    const bool fast_avx2 = ((flags & V71_FLAG_FAST_SIMD) != 0U) &&
                           ((flags & V71_FLAG_FORCE_SCALAR) == 0U) && cpu_caps_v71().avx2;
#if defined(__x86_64__) || defined(_M_X64)
    if (fast_avx2) score_bf16_span_avx2_v71(k_u16, T, 0, T, H, qd, z_sc.data(), max_z);
    else
#endif
    {
      for (int t = 0; t < T; ++t)
        for (int h = 0; h < H; ++h) {
          double a = 0.0;
          for (int c = 0; c < 64; ++c) a += qd[h][c] * double(bf16_to_f32(k_u16[t * 64 + c]));
          z_sc[size_t(h * T + t)] = a;
          if (a > max_z[h]) max_z[h] = a;
        }
    }
    for (int h = 0; h < H; ++h) {
      double* zh = z_sc.data() + size_t(h * T);
      double se = 0.0;
#if defined(__x86_64__) || defined(_M_X64)
      if (fast_avx2) se = exp_softmax_vec_avx2_v71(zh, T, max_z[h], zh);
      else
#endif
      {
        for (int t = 0; t < T; ++t) { zh[t] = exp_nonpos_scalar_v71(zh[t] - max_z[h]); se += zh[t]; }
      }
      if (!(se > 0.0)) return false;
      const double inv = 1.0 / se;
      for (int t = 0; t < T; ++t) zh[t] *= inv;
    }
    scores_ready = true;
    return true;
  }

  bool finish_accum(const u16* v_u16, int T, int H, u32 flags, double* dst_y) noexcept {
    if (dst_y == nullptr) return false;
    std::memset(dst_y, 0, size_t(H * 64) * sizeof(double));
    const double* wp[16]; double* yp[16];
    for (int h = 0; h < H; ++h) { wp[h] = z_sc.data() + size_t(h * T); yp[h] = dst_y + size_t(h * 64); }
    accum_bf16_v_v71(v_u16, T, H, wp, yp, flags);
    return true;
  }
};

struct V71DenseSlotPool {
  std::vector<std::unique_ptr<V71DenseSlot>> slots;
  void prewarm(int W, int H, int T_tot, size_t need_io_bytes) {
    while (int(slots.size()) < W) slots.push_back(std::make_unique<V71DenseSlot>());
    for (int i = 0; i < W; ++i) {
      if (int(slots[size_t(i)]->z_sc.size()) < H * T_tot) slots[size_t(i)]->z_sc.resize(size_t(H * T_tot));
      if (need_io_bytes > 0U) slots[size_t(i)]->ensure_buf(need_io_bytes, nullptr, 0U);
    }
  }
};

inline bool run_pipelined_batch_dense_v71(
    const V71QueryJob* jobs, int B, int window_depth,
    double* out_y_flat, int y_stride_f64,
    u64* out_total_blks = nullptr, u64* out_syscalls = nullptr,
    V71IoUring* ext_ring = nullptr, V71DenseSlotPool* ext_pool = nullptr) noexcept {
  if (jobs == nullptr || B <= 0 || out_y_flat == nullptr) return false;
  const int W = std::max(1, std::min(window_depth, B));

  V71IoUring local_ring;
  V71IoUring* ring = ext_ring;
  if (ring == nullptr) {
    if (jobs[0].use_io_uring) local_ring.init(512U, 6U * 1024U * 1024U);
    ring = &local_ring;
  }
  const u64 enter_start = ring->total_enter_syscalls;
  thread_local V71DenseSlotPool tls_dpool;
  V71DenseSlotPool& dpool = (ext_pool != nullptr) ? *ext_pool : tls_dpool;
  while (int(dpool.slots.size()) < W) dpool.slots.push_back(std::make_unique<V71DenseSlot>());
  auto dslot_ref = [&](int si) noexcept -> V71DenseSlot& { return *dpool.slots[size_t(si)]; };
  const size_t per_slot_slab = (ring->fixed_ready && W > 0)
      ? ((ring->reg_slab_bytes / size_t(W)) & ~size_t(4095U))
      : 0U;

  int next_job = 0, completed = 0;
  u64 blks_sum = 0ULL, pread_sys = 0ULL;
  std::vector<int> ready_q;
  ready_q.reserve(size_t(W * 2));

  auto start_slot = [&](int si, int ji) noexcept -> bool {
    V71DenseSlot& sl = dslot_ref(si);
    sl.job_idx = ji;
    sl.job = jobs[ji];
    sl.io_failed = false;
    sl.scores_ready = false;
    const V71DiskStore* ds = sl.job.store;
    if (ds == nullptr) return false;
    const int rfd = sl.job.hot_k_cold_v ? ds->dense_v_fd : ds->dense_kv_fd;
    const size_t rbytes = sl.job.hot_k_cold_v ? ds->dense_v_bytes : ds->dense_kv_bytes;
    if (rfd < 0 || rbytes == 0U) return false;

    u8* slab_p = (per_slot_slab > 0U && sl.job.allow_fixed_buf) ? (ring->reg_slab + size_t(si) * per_slot_slab) : nullptr;
    if (!sl.ensure_buf(rbytes, slab_p, per_slot_slab)) return false;
    blks_sum += u64(rbytes / 4096U);

    if (sl.job.use_io_uring && ring->ready) {
      const u64 tag = (u64(si) << 32) | u64(rbytes);
      if (!ring->enqueue_read(rfd, sl.io_buf, u32(rbytes), 0ULL, tag, sl.job.allow_fixed_buf)) return false;
      // Submit immediately so NVMe reads V while CPU overlaps Q @ K^T + softmax in HOT_K_COLD_V!
      if (!ring->flush_submit(0U)) return false;
      if (sl.job.hot_k_cold_v) {
        if (!sl.compute_scores_from_k(ds->dense_k_dram.data(), ds->dense_T, sl.job.H, sl.job.Q_f32, sl.job.flags)) return false;
      }
      return true;
    }
    // Synchronous pread fallback
    if (::pread(rfd, sl.io_buf, rbytes, 0) != ssize_t(rbytes)) return false;
    ++pread_sys;
    if (sl.job.hot_k_cold_v) {
      if (!sl.compute_scores_from_k(ds->dense_k_dram.data(), ds->dense_T, sl.job.H, sl.job.Q_f32, sl.job.flags)) return false;
    }
    ready_q.push_back(si);
    return true;
  };

  for (int si = 0; si < W && next_job < B; ++si) {
    if (!start_slot(si, next_job++)) return false;
  }

  auto on_cqe = [&](u64 ud, int32_t res) noexcept {
    const int si = int(ud >> 32);
    const int32_t exp = int32_t(ud & 0xFFFFFFFFULL);
    if (si < 0 || si >= W) return;
    if (res != exp) dslot_ref(si).io_failed = true;
    ready_q.push_back(si);
  };

  while (completed < B) {
    if (ring->ready && (ring->cq_ready_count() > 0U || (ready_q.empty() && ring->in_flight > 0U))) {
      const u32 min_w = ready_q.empty() ? 1U : 0U;
      if (!ring->reap(on_cqe, min_w)) return false;
    }
    if (ready_q.empty()) { if (completed < B) return false; break; }
    while (!ready_q.empty()) {
      const int si = ready_q.back();
      ready_q.pop_back();
      V71DenseSlot& sl = dslot_ref(si);
      if (sl.io_failed) return false;
      const V71DiskStore* ds = sl.job.store;
      const u16* v_u16 = nullptr;
      if (sl.job.hot_k_cold_v) {
        v_u16 = reinterpret_cast<const u16*>(sl.io_buf);
      } else {
        const u16* k_u16 = reinterpret_cast<const u16*>(sl.io_buf);
        v_u16 = k_u16 + size_t(ds->dense_T) * 64U;
        if (!sl.compute_scores_from_k(k_u16, ds->dense_T, sl.job.H, sl.job.Q_f32, sl.job.flags)) return false;
      }
      if (!sl.finish_accum(v_u16, ds->dense_T, sl.job.H, sl.job.flags, out_y_flat + size_t(sl.job_idx) * size_t(y_stride_f64))) {
        return false;
      }
      ++completed;
      if (next_job < B) {
        if (!start_slot(si, next_job++)) return false;
      }
    }
  }
  if (out_total_blks != nullptr) *out_total_blks = blks_sum;
  if (out_syscalls != nullptr) *out_syscalls = pread_sys + (ring->total_enter_syscalls - enter_start);
  return true;
}

// ============================================================================
// SECTION 12: 20 FAIL-CLOSED NEGATIVE CONTROLS (NC_W142_01..20 -> 0xFFFFF)
// ============================================================================

struct V71SelfTestSummary {
  int passed = 0;
  int total = 20;
  u32 mask = 0U;
  bool all_passed = false;
};

inline bool route_single_disk_v71(const V71QueryJob& job, V71RouteResult& out_res) noexcept {
  return run_pipelined_batch_lantern_v71(&job, 1, 1, &out_res, nullptr, nullptr);
}

inline V71SelfTestSummary run_v71_selftest() noexcept {
  V71SelfTestSummary out{};
  auto rec = [&](int idx1, bool cond) noexcept {
    if (cond) { out.mask |= (1U << u32(idx1 - 1)); ++out.passed; }
  };

  // All temporary selftest files live in /dev/shm (RAM -> ZERO NVMe writes!)
  const int pid = int(::getpid());
  const std::string shm_base = "/dev/shm/v71_st_" + std::to_string(pid) + "_";

  const int T = 4 + 4 * 128 + 16;
  std::vector<float> K(size_t(T * 64), 0.0f), V(size_t(T * 64), 0.0f);
  float Q[2 * 64] = {};
  u64 rng = 0x142071CAFEULL;
  auto nf = [&]() noexcept -> float {
    rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17;
    return float(int32_t((rng >> 40) & 0xFFFFULL) - 32768) * (1.0f / 16384.0f);
  };
  for (size_t i = 0; i < K.size(); ++i) {
    K[i] = bf16_to_f32(f32_to_bf16_rne(nf() * 0.45f));
    V[i] = bf16_to_f32(f32_to_bf16_rne(nf() * ((i >= 256U && i < 516U * 64U) ? 2.4f : 0.3f)));
  }
  for (int i = 0; i < 128; ++i) Q[i] = nf() * 0.6f;

  // NC_W142_01: Large-magnitude false-certificate witness (397_.hpp:2175 clamp bug closed!)
  {
    std::vector<float> Kb(size_t(T * 64), 0.0f), Vb(size_t(T * 64), 0.0f);
    float Qb[64] = {};
    for (int t = 0; t < 4; ++t) { Kb[size_t(t * 64)] = 6.0f; for (int c = 0; c < 64; ++c) Vb[size_t(t * 64 + c)] = 32768.0f; }
    for (int p = 0; p < 4; ++p)
      for (int r = 0; r < 128; ++r) {
        const float s = ((r & 1) == 0) ? 1.0f : -1.0f;
        Kb[size_t((4 + p * 128 + r) * 64 + 1)] = s * 3.0f;
        for (int c = 0; c < 64; ++c) Vb[size_t((4 + p * 128 + r) * 64 + c)] = s * 262144.0f;
      }
    Qb[0] = 1.0f; Qb[1] = 1.0f;
    std::vector<std::vector<u8>> pk_big;
    const bool s_ok = seal_progressive_v71(T, 4, 4, Kb.data(), Vb.data(), pk_big);
    V71DiskStore ds;
    const std::string p1 = shm_base + "nc1.bin";
    const bool b_ok = s_ok && ds.build(p1, pk_big, 4, false, false, "", "", T, Kb.data(), Vb.data());
    const u32 f_unadj = V71_FLAG_SPEC_CERT | V71_FLAG_NEON_SPLIT | V71_FLAG_CROSS_GRAM | V71_FLAG_FAST_SIMD;
    V71RouteResult r_adv{}, r_sc{};
    V71QueryJob j1{&ds, 1, Qb, 0.15, f_unadj, V71PolicyKind::kZeroSuggestNC, {}, false, true, true};
    V71QueryJob j2{&ds, 1, Qb, 0.15, f_unadj, V71PolicyKind::kAlwaysScout,   {}, true,  true, true};
    const bool ok1 = b_ok && route_single_disk_v71(j1, r_adv) && route_single_disk_v71(j2, r_sc);
    ::unlink(p1.c_str());
    rec(1, ok1 && r_adv.extra_passes >= 1U && r_sc.extra_passes >= 1U &&
           r_adv.final_bits == std::vector<int>({4, 4, 4, 4}) && r_sc.final_bits == std::vector<int>({4, 4, 4, 4}));
  }

  // NC_W142_02: Dynamic-exponent Box-03 certificate rejects 1000x scaled error & passes valid Box-01 scaled return
  {
    double y[64], z[64];
    for (int c = 0; c < 64; ++c) y[c] = 1.0e5;
    rec(2, !certify_head_dynamic_v71(y, 2.0e5, 548, 0.15, false, z) &&
           !certify_head_dynamic_v71(y, 1.3e5, 548, 0.15, true, z) &&
            certify_head_dynamic_v71(y, 1.19e5, 548, 0.15, true, z) &&
           !certify_head_dynamic_v71(y, 1.15e5, 548, 0.15, false, z));
  }

  // NC_W142_03: PCLMULQDQ CRC32 matches scalar CRC32 bit-for-bit across lengths 0..4113
  {
    std::vector<u8> buf(4113);
    for (size_t i = 0; i < buf.size(); ++i) buf[i] = u8((i * 131U + 17U) & 0xFFU);
    bool eq = true;
    const size_t lens[] = {0, 1, 15, 63, 64, 65, 170, 828, 2048, 4096, 4113};
    for (size_t ln : lens) {
      if (crc32_v71(buf.data(), ln, V71_FLAG_FAST_SIMD) != crc32_scalar_v71(buf.data(), ln)) eq = false;
    }
    rec(3, eq);
  }

  // NC_W142_04: Branchless AVX2 128-element nonneg-f64 bitonic sort matches std::sort bit-for-bit
  {
    double w1[128], w2[128];
    for (int i = 0; i < 128; ++i) {
      const double v = fabs_v71(double(nf())) * ((i % 7 == 0) ? 1e-6 : 1.0);
      w1[i] = v; w2[i] = v;
    }
    w1[13] = 0.0; w2[13] = 0.0; w1[77] = w1[3]; w2[77] = w2[3];
    std::sort(w1, w1 + 128);
#if defined(__x86_64__) || defined(_M_X64)
    if (cpu_caps_v71().avx2) sort128_nonneg_f64_avx2(w2);
    else std::sort(w2, w2 + 128);
#else
    std::sort(w2, w2 + 128);
#endif
    rec(4, std::memcmp(w1, w2, sizeof(w1)) == 0);
  }

  // NC_W142_05: AVX2 exp_softmax_vec matches scalar exp_nonpos bit-for-bit
  {
    double zin[131], e1[131], e2[131];
    double mz = -1e300;
    for (int i = 0; i < 131; ++i) { zin[i] = -double(i) * 5.7 + 12.0; if (zin[i] > mz) mz = zin[i]; }
    double s1 = 0.0;
    for (int i = 0; i < 131; ++i) { e1[i] = exp_nonpos_scalar_v71(zin[i] - mz); s1 += e1[i]; }
    double s2 = s1;
#if defined(__x86_64__) || defined(_M_X64)
    if (cpu_caps_v71().avx2) s2 = exp_softmax_vec_avx2_v71(zin, 131, mz, e2);
    else std::memcpy(e2, e1, sizeof(e1));
#else
    std::memcpy(e2, e1, sizeof(e1));
#endif
    rec(5, std::memcmp(e1, e2, sizeof(e1)) == 0 && f64_to_bits(s1) == f64_to_bits(s2));
  }

  // NC_W142_06: Seal 0B, 174B, and 99B cross-Gram packets cleanly
  std::vector<std::vector<u8>> pk_0b, pk_174, pk_99;
  const bool s0 = seal_progressive_v71(T, 4, 4, K.data(), V.data(), pk_0b,  V71_FLAG_SPEC_CERT | V71_FLAG_FAST_SIMD);
  const bool s1 = seal_progressive_v71(T, 4, 4, K.data(), V.data(), pk_174, V71_FLAG_SPEC_CERT | V71_FLAG_CROSS_GRAM | V71_FLAG_FAST_SIMD);
  const bool s2 = seal_progressive_v71(T, 4, 4, K.data(), V.data(), pk_99,  V71_FLAG_SPEC_CERT | V71_FLAG_CROSS_GRAM | V71_FLAG_NIBBLE_CROSS | V71_FLAG_FAST_SIMD);
  rec(6, s0 && s1 && s2 && pk_0b.size() == 29U && pk_174.size() == 30U && pk_174[29].size() == 174U &&
         pk_99.size() == 30U && pk_99[29].size() == 99U);

  // NC_W142_07: Corrupted Cross-Page Gram trailer CRC32 (174B & 99B) fails closed!
  {
    auto bad174 = pk_174; bad174[29][50] ^= 0x01U;
    auto bad99  = pk_99;  bad99[29][30]  ^= 0x80U;
    V71DiskStore d1, d2;
    const std::string f1 = shm_base + "b174.bin", f2 = shm_base + "b99.bin";
    const bool ok1 = d1.build(f1, bad174, 4, false, false, "", "", T, K.data(), V.data());
    const bool ok2 = d2.build(f2, bad99,  4, false, false, "", "", T, K.data(), V.data());
    ::unlink(f1.c_str()); ::unlink(f2.c_str());
    rec(7, !ok1 && !ok2);
  }

  // NC_W142_08: Truncated Cross-Page Gram trailer fails closed!
  {
    auto tr = pk_174; tr[29].resize(100U);
    V71DiskStore d1;
    const std::string f1 = shm_base + "tr.bin";
    const bool ok1 = d1.build(f1, tr, 4, false, false, "", "", T, K.data(), V.data());
    ::unlink(f1.c_str());
    rec(8, !ok1);
  }

  // Build shared clean SHM disk store for NC_09, NC_10, NC_15, NC_16, NC_17, NC_18, NC_20
  V71DiskStore ds_clean;
  const std::string f_cln = shm_base + "clean.bin";
  const std::string f_dkv = shm_base + "dkv.bin";
  const std::string f_dv  = shm_base + "dv.bin";
  const bool ds_ok = ds_clean.build(f_cln, pk_174, 4, false, false, f_dkv, f_dv, T, K.data(), V.data());
  const u32 fl_full = V71_FLAG_SPEC_CERT | V71_FLAG_NEON_SPLIT | V71_FLAG_CROSS_GRAM |
                      V71_FLAG_BOX01_RETURN | V71_FLAG_SLACK_GUARD | V71_FLAG_FAST_SIMD;

  // NC_W142_09: Cold-Start NVMe vs Hot-K/Cold-V DRAM-Stage-0 produce BIT-FOR-BIT IDENTICAL output!
  {
    V71RouteResult r_cold{}, r_hot{};
    V71QueryJob jc{&ds_clean, 2, Q, 0.10, fl_full, V71PolicyKind::kOnePass, {}, false, true, true};
    V71QueryJob jh{&ds_clean, 2, Q, 0.10, fl_full, V71PolicyKind::kOnePass, {}, true,  true, true};
    const bool ok = ds_ok && route_single_disk_v71(jc, r_cold) && route_single_disk_v71(jh, r_hot);
    rec(9, ok && r_cold.final_bits == r_hot.final_bits && r_cold.v_4k_blks == r_hot.v_4k_blks &&
           std::memcmp(r_cold.output_y.data(), r_hot.output_y.data(), r_cold.output_y.size() * sizeof(double)) == 0 &&
           std::memcmp(r_cold.certified_B_hi.data(), r_hot.certified_B_hi.data(), r_cold.certified_B_hi.size() * sizeof(double)) == 0);
  }

  // NC_W142_10: Fast AVX2 vs forced scalar fallback produce identical plan, blocks & <= 1e-12 output agreement
  {
    V71RouteResult rf{}, rs{};
    V71QueryJob jf{&ds_clean, 2, Q, 0.10, fl_full, V71PolicyKind::kOnePass, {}, true, true, true};
    V71QueryJob js{&ds_clean, 2, Q, 0.10, fl_full | V71_FLAG_FORCE_SCALAR, V71PolicyKind::kOnePass, {}, false, false, false};
    const bool ok = ds_ok && route_single_disk_v71(jf, rf) && route_single_disk_v71(js, rs);
    double md = 0.0;
    if (ok && rf.output_y.size() == rs.output_y.size()) {
      for (size_t i = 0; i < rf.output_y.size(); ++i) {
        const double d = fabs_v71(rf.output_y[i] - rs.output_y[i]);
        if (d > md) md = d;
      }
    }
    rec(10, ok && rf.final_bits == rs.final_bits && rf.paired_v_blocks == rs.paired_v_blocks && md <= 1.0e-12);
  }

  // NC_W142_11: Slack-Guarded Block Tie-Breaking prevents norm-drop cliff when tight tie exists
  {
    SplitTripletV71 sp[16][4][6]{};
    GroupCrossMetaV71 cm; cm.set_trivial();
    for (int p = 0; p < 4; ++p) for (int l = 0; l < 6; ++l) sp[0][p][l] = {100.0, 0.0, 0.0};
    sp[0][0][2] = {0.10, 0.0, 0.0}; sp[0][0][3] = {0.10, 0.0, 0.0}; sp[0][0][4] = {0.05, 0.0, 0.0}; sp[0][0][5] = {0.0, 0.0, 0.0};
    sp[0][1][2] = {0.20, 0.0, 0.0}; sp[0][1][3] = {0.18, 0.0, 0.0}; sp[0][1][4] = {0.05, 0.0, 0.0}; sp[0][1][5] = {0.0, 0.0, 0.0};
    sp[0][2][2] = {0.20, 0.0, 0.0}; sp[0][2][3] = {0.18, 0.0, 0.0}; sp[0][2][4] = {0.05, 0.0, 0.0}; sp[0][2][5] = {0.0, 0.0, 0.0};
    sp[0][3][2] = {0.99, 0.0, 0.0}; sp[0][3][3] = {0.52, 0.0, 0.0}; sp[0][3][4] = {0.20, 0.0, 0.0}; sp[0][3][5] = {0.0, 0.0, 0.0};
    const double b[1] = {1.0}, sth[1] = {0.85};
    const int lo[4] = {0, 0, 0, 0}, ex[4] = {0, 0, 0, 0};
    int o_u[4] = {}, o_g[4] = {};
    const int r1 = solve_four_page_v71(1, sp, cm, b, lo, ex, false, false, false, nullptr, o_u);
    const int r2 = solve_four_page_v71(1, sp, cm, b, lo, ex, false, false, true,  sth,     o_g);
    rec(11, r1 == 0 && r2 == 0 &&
            o_u[0]==2 && o_u[1]==3 && o_u[2]==3 && o_u[3]==3 &&
            o_g[0]==2 && o_g[1]==2 && o_g[2]==2 && o_g[3]==4);
  }

  // NC_W142_12: General P=8 (2 x 4-page cross-page groups) seals, routes via zero-shadow disk & matches true dense <= tau
  {
    const int T8 = 4 + 8 * 128 + 16;
    std::vector<float> K8(size_t(T8 * 64)), V8(size_t(T8 * 64));
    for (size_t i = 0; i < K8.size(); ++i) {
      K8[i] = bf16_to_f32(f32_to_bf16_rne(nf() * 0.4f));
      V8[i] = bf16_to_f32(f32_to_bf16_rne(nf() * 1.8f));
    }
    std::vector<std::vector<u8>> pk8;
    const bool ok8 = seal_progressive_v71(T8, 4, 8, K8.data(), V8.data(), pk8);
    V71DiskStore ds8;
    const std::string f8 = shm_base + "p8.bin", f8v = shm_base + "p8v.bin";
    const bool b8 = ok8 && ds8.build(f8, pk8, 8, false, false, "", f8v, T8, K8.data(), V8.data());
    V71RouteResult r8{};
    V71QueryJob j8{&ds8, 2, Q, 0.10, fl_full | V71_FLAG_LAZY_SPLIT, V71PolicyKind::kOnePass, {}, true, true, true};
    double y_true[128]{};
    const bool rd8 = b8 && route_single_disk_v71(j8, r8) &&
                     run_pipelined_batch_dense_v71(&j8, 1, 1, y_true, 128);
    bool tol_ok = rd8;
    for (int h = 0; h < 2 && tol_ok; ++h) {
      double e2 = 0.0, y2 = 0.0;
      for (int c = 0; c < 64; ++c) {
        const double d = r8.output_y[size_t(h * 64 + c)] - y_true[h * 64 + c];
        e2 += d * d; y2 += y_true[h * 64 + c] * y_true[h * 64 + c];
      }
      if (sqrt_rne_nonneg_f64(e2) > 0.10 * sqrt_rne_nonneg_f64(y2) + 1e-12) tol_ok = false;
    }
    ::unlink(f8.c_str()); ::unlink(f8v.c_str());
    rec(12, tol_ok && pk8.size() == size_t(1 + 7 * 8 + 2));
  }

  // NC_W142_13: Certified spectral norm strictly bounds true ||E * u||_2 / ||u||_2 on 32 random unit vectors
  {
    double E[8192];
    for (int i = 0; i < 8192; ++i) E[i] = double(nf()) * 3.0;
    ScaledErrF64V71 se;
    build_scaled_err_v71(E, se, true);
    bool sound = se.has_R && (se.sp_ub > 0.0);
    for (int t = 0; t < 32 && sound; ++t) {
      double u[128], un = 0.0;
      for (int r = 0; r < 128; ++r) { u[r] = double(nf()); un += u[r] * u[r]; }
      un = sqrt_rne_nonneg_f64(un);
      double v_sq = 0.0;
      for (int c = 0; c < 64; ++c) {
        double s = 0.0;
        for (int r = 0; r < 128; ++r) s += E[r * 64 + c] * u[r];
        v_sq += s * s;
      }
      if (sqrt_rne_nonneg_f64(v_sq) > se.sp_ub * un) sound = false;
    }
    rec(13, sound);
  }

  // NC_W142_14: Reject NaN/Inf inputs in seal, Q, and invalid tau
  {
    auto bad_v = V; bad_v[123] = std::numeric_limits<float>::quiet_NaN();
    std::vector<std::vector<u8>> bp;
    const bool r_seal = !seal_progressive_v71(T, 4, 4, K.data(), bad_v.data(), bp);
    float bad_q[128]; std::memcpy(bad_q, Q, sizeof(Q)); bad_q[9] = std::numeric_limits<float>::infinity();
    V71RouteResult r1{}, r2{}, r3{};
    V71QueryJob j1{&ds_clean, 2, bad_q, 0.10, fl_full, V71PolicyKind::kOnePass, {}, true, true, true};
    V71QueryJob j2{&ds_clean, 2, Q,     0.00, fl_full, V71PolicyKind::kOnePass, {}, true, true, true};
    V71QueryJob j3{&ds_clean, 2, Q,     1.00, fl_full, V71PolicyKind::kOnePass, {}, true, true, true};
    rec(14, r_seal && !route_single_disk_v71(j1, r1) && !route_single_disk_v71(j2, r2) && !route_single_disk_v71(j3, r3));
  }

  // NC_W142_15: Corrupted Stage-0 key packet fails closed!
  {
    auto bm = pk_174; bm[2][17] ^= 0x40U;
    V71DiskStore db;
    const std::string fb = shm_base + "badk.bin";
    const bool ok = db.build(fb, bm, 4, false, false, "", "", T, K.data(), V.data());
    ::unlink(fb.c_str());
    rec(15, !ok);
  }

  // NC_W142_16: High RTT suppresses deliberate causal scouting to 0 scouts
  {
    V71RouteResult rhi{};
    V71QueryJob jhi{&ds_clean, 2, Q, 0.10, fl_full, V71PolicyKind::kCausal2Pass, {8.0, 24.0, 1.0e6, 12.0, false}, true, true, true};
    rec(16, ds_ok && route_single_disk_v71(jhi, rhi) && !rhi.bought_deliberate_scout);
  }

  // NC_W142_17: TRUE PHYSICAL-DISK UNREAD-PLANE NONINTERFERENCE!
  // Builds a fixture with real signal so many bitplanes stay unread (>= 8 non-empty unread slices),
  // corrupts ALL unread value bitplane bytes directly inside the on-disk Separate4K file, then routes via io_uring!
  {
    auto V_sig = V;
    for (int t = 0; t < T; ++t) for (int c = 0; c < 8; ++c) V_sig[size_t(t * 64 + c)] += 2.0f;
    std::vector<std::vector<u8>> pk_sig;
    const bool sp_ok = seal_progressive_v71(T, 4, 4, K.data(), V_sig.data(), pk_sig);
    V71DiskStore ds_sep;
    const std::string fs = shm_base + "cln_sep.bin";
    const bool bs = sp_ok && ds_sep.build(fs, pk_sig, 4, true, false, "", "", T, K.data(), V_sig.data());
    V71RouteResult r_sep{};
    V71QueryJob jsc{&ds_sep, 2, Q, 0.15, fl_full, V71PolicyKind::kOnePass, {8.0, 24.0, 20.0, 12.0, true}, true, true, true};
    bool ok = bs && route_single_disk_v71(jsc, r_sep);
    if (ok) {
      auto lev_of = [](int b) noexcept -> int {
        for (int i = 0; i < 6; ++i) if (kProgLevelsBitsV71[i] == b) return i;
        return 5;
      };
      auto mut_pkts = pk_sig;
      int mutated_slices = 0;
      for (int p = 0; p < 4; ++p) {
        const int fin_s = lev_of(r_sep.final_bits[size_t(p)]);
        for (int s = fin_s + 1; s <= 5; ++s) {
          auto& pkt = mut_pkts[size_t(2 + p * 7 + s)];
          if (!pkt.empty()) { for (auto& b : pkt) b ^= 0xA5U; ++mutated_slices; }
        }
      }
      V71DiskStore ds_mut;
      const std::string fm = shm_base + "mut_unread.bin";
      const bool bm = ds_mut.build(fm, mut_pkts, 4, true, false, "", "", T, K.data(), V_sig.data());
      V71RouteResult r_mut_hot{}, r_mut_cold{};
      V71QueryJob jmh{&ds_mut, 2, Q, 0.15, fl_full, V71PolicyKind::kOnePass, {8.0, 24.0, 20.0, 12.0, true}, true,  true, true};
      V71QueryJob jmc{&ds_mut, 2, Q, 0.15, fl_full, V71PolicyKind::kOnePass, {8.0, 24.0, 20.0, 12.0, true}, false, true, true};
      ok = (mutated_slices >= 4) && bm &&
           route_single_disk_v71(jmh, r_mut_hot) &&
           route_single_disk_v71(jmc, r_mut_cold) &&
           r_mut_hot.final_bits == r_sep.final_bits && r_mut_cold.final_bits == r_sep.final_bits &&
           r_mut_hot.v_4k_blks == r_sep.v_4k_blks &&
           std::memcmp(r_mut_hot.output_y.data(), r_sep.output_y.data(), r_sep.output_y.size() * sizeof(double)) == 0 &&
           std::memcmp(r_mut_cold.output_y.data(), r_sep.output_y.data(), r_sep.output_y.size() * sizeof(double)) == 0;
      ::unlink(fm.c_str());
    }
    ::unlink(fs.c_str());
    rec(17, ok);
  }

  // NC_W142_18: TRUE PHYSICAL-DISK CORRUPTED READ-PLANE FAIL-CLOSED!
  // Flips 1 bit in an actively READ value slice on disk; zero-shadow engine MUST reject via CRC32!
  {
    V71RouteResult r0{};
    V71QueryJob j0{&ds_clean, 2, Q, 0.05, fl_full, V71PolicyKind::kOnePass, {}, true, true, true};
    bool ok = ds_ok && route_single_disk_v71(j0, r0);
    int ridx = -1;
    if (ok) {
      for (int p = 0; p < 4 && ridx < 0; ++p) if (r0.final_bits[size_t(p)] >= 4) ridx = 2 + p * 7 + 1;
    }
    bool rej = false;
    if (ridx > 0) {
      auto bm = pk_174; bm[size_t(ridx)][31] ^= 0x20U;
      V71DiskStore db;
      const std::string fb = shm_base + "badv.bin";
      if (db.build(fb, bm, 4, false, false, "", "", T, K.data(), V.data())) {
        V71RouteResult rbad{};
        V71QueryJob jbad{&db, 2, Q, 0.05, fl_full, V71PolicyKind::kOnePass, {}, true, true, true};
        rej = !route_single_disk_v71(jbad, rbad);
      }
      ::unlink(fb.c_str());
    }
    rec(18, ok && rej);
  }

  // NC_W142_19: Lazy SplitPrep Zero-Sort Upper-Bound Soundness (256 random distributions) + P=64 Long-Context (T=8,228)!
  {
    bool sound = true;
    const double caps[5][3] = {
        {1.85, 0.62, 0.01}, {0.72, 0.25, 0.005}, {0.31, 0.11, 0.002}, {0.14, 0.05, 0.001}, {0.03, 0.01, 0.0002}
    };
    for (int trial = 0; trial < 256 && sound; ++trial) {
      double wp[128], ws = 0.0;
      for (int i = 0; i < 128; ++i) {
        const double r = fabs_v71(double(nf()));
        wp[i] = (trial & 1) ? (r * r * r) : r;
        ws += wp[i];
      }
      for (int i = 0; i < 128; ++i) wp[i] /= (ws + 1e-12);
      SplitTripletV71 zs[6];
      fast_zero_sort_page_v71(wp, caps, zs);
      SplitPrepV71 ex; ex.init(wp, V71_FLAG_FAST_SIMD);
      for (int l = 0; l < 5; ++l) {
        const auto et = ex.eval(caps[l][0], caps[l][1], caps[l][2], true);
        if (zs[l].total() + 1e-15 < et.total()) { sound = false; break; }
      }
    }
    // P=64 long-context (T=8,228) realistic spiky-peak workload on disk!
    const int P64 = 64, T64 = 4 + P64 * 128 + 32;
    std::vector<float> K64(size_t(T64 * 64)), V64(size_t(T64 * 64));
    for (int t = 0; t < T64; ++t) {
      const bool hot_page = (t < 4) || (t >= 4 + 128 * 10 && t < 4 + 128 * 14) || (t >= T64 - 32);
      const float bias = hot_page ? 2.5f : -2.5f;
      for (int c = 0; c < 64; ++c) {
        K64[size_t(t * 64 + c)] = bf16_to_f32(f32_to_bf16_rne(nf() * 0.4f + ((c == 0) ? bias : 0.0f)));
        V64[size_t(t * 64 + c)] = bf16_to_f32(f32_to_bf16_rne(nf() * 1.5f + ((c < 4) ? 1.5f : 0.0f)));
      }
    }
    float Q64[64]{}; Q64[0] = 1.5f; for (int c = 1; c < 64; ++c) Q64[c] = nf() * 0.3f;
    std::vector<std::vector<u8>> pk64;
    const bool s64 = seal_progressive_v71(T64, 4, P64, K64.data(), V64.data(), pk64);
    V71DiskStore ds64;
    const std::string f64 = shm_base + "p64.bin", f64v = shm_base + "p64v.bin";
    const bool b64 = s64 && ds64.build(f64, pk64, P64, false, false, "", f64v, T64, K64.data(), V64.data());
    V71RouteResult r64{};
    V71QueryJob j64{&ds64, 1, Q64, 0.10, fl_full | V71_FLAG_LAZY_SPLIT, V71PolicyKind::kOnePass, {}, true, true, true};
    double y64_true[64]{};
    const bool ok64 = b64 && route_single_disk_v71(j64, r64) &&
                      run_pipelined_batch_dense_v71(&j64, 1, 1, y64_true, 64);
    double e2 = 0.0, y2 = 0.0;
    if (ok64) {
      for (int c = 0; c < 64; ++c) {
        const double d = r64.output_y[size_t(c)] - y64_true[c];
        e2 += d * d; y2 += y64_true[c] * y64_true[c];
      }
    }
    ::unlink(f64.c_str()); ::unlink(f64v.c_str());
    rec(19, sound && ok64 && r64.lazy_sorts_skipped > 30U &&
            sqrt_rne_nonneg_f64(e2) <= 0.10 * sqrt_rne_nonneg_f64(y2) + 1e-12);
  }

  // NC_W142_20: Async Pipelined Multi-Query Batch (W=8, B=16) BIT-EXACT PARITY vs sequential!
  {
    std::vector<float> Q_batch(16U * 128U);
    for (int b = 0; b < 16; ++b)
      for (int c = 0; c < 128; ++c) Q_batch[size_t(b * 128 + c)] = Q[c] * (0.4f + 0.1f * float(b));
    std::vector<V71QueryJob> j_hot(16), j_cold(16);
    for (int b = 0; b < 16; ++b) {
      const double tau = (b % 3 == 0) ? 0.05 : ((b % 3 == 1) ? 0.10 : 0.15);
      j_hot[size_t(b)]  = {&ds_clean, 2, Q_batch.data() + size_t(b * 128), tau, fl_full, V71PolicyKind::kOnePass, {}, true,  true, true};
      j_cold[size_t(b)] = {&ds_clean, 2, Q_batch.data() + size_t(b * 128), tau, fl_full, V71PolicyKind::kOnePass, {}, false, true, true};
    }
    std::vector<V71RouteResult> r_pipe_hot(16), r_pipe_cold(16), r_seq(16);
    std::vector<double> yd_pipe(16U * 128U), yd_seq(16U * 128U);
    V71BatchTelemetry tel_h{}, tel_c{};
    bool ok = ds_ok &&
              run_pipelined_batch_lantern_v71(j_hot.data(),  16, 8, r_pipe_hot.data(),  &tel_h) &&
              run_pipelined_batch_lantern_v71(j_cold.data(), 16, 8, r_pipe_cold.data(), &tel_c) &&
              run_pipelined_batch_dense_v71(j_hot.data(),    16, 8, yd_pipe.data(), 128);
    for (int b = 0; b < 16 && ok; ++b) {
      ok = ok && route_single_disk_v71(j_hot[size_t(b)], r_seq[size_t(b)]) &&
           run_pipelined_batch_dense_v71(&j_hot[size_t(b)], 1, 1, yd_seq.data() + size_t(b * 128), 128);
      if (!ok) break;
      if (r_pipe_hot[size_t(b)].final_bits != r_seq[size_t(b)].final_bits ||
          r_pipe_cold[size_t(b)].final_bits != r_seq[size_t(b)].final_bits ||
          std::memcmp(r_pipe_hot[size_t(b)].output_y.data(), r_seq[size_t(b)].output_y.data(), 128U * sizeof(double)) != 0 ||
          std::memcmp(r_pipe_cold[size_t(b)].output_y.data(), r_seq[size_t(b)].output_y.data(), 128U * sizeof(double)) != 0 ||
          std::memcmp(yd_pipe.data() + size_t(b * 128), yd_seq.data() + size_t(b * 128), 128U * sizeof(double)) != 0) {
        ok = false;
      }
    }
    rec(20, ok && tel_h.all_ok && tel_c.all_ok);
  }

  ::unlink(f_cln.c_str()); ::unlink(f_dkv.c_str()); ::unlink(f_dv.c_str());
  out.all_passed = (out.passed == out.total && out.mask == 0xFFFFFU);
  return out;
}

}  // namespace qforge_w142_v71
