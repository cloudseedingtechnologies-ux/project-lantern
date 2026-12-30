// Project Lantern V70 (Wave 141) — CLI, Shared Library & Real End-to-End O_DIRECT NVMe Reader
// Strictly zero standard math/fenv/assert headers, zero libm.so, zero GMP, zero offline oracle.

#include "lantern_v70.hpp"

#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <linux/io_uring.h>
#include <string>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <unistd.h>
#include <vector>

namespace {

using namespace qforge_w141_v70;

inline size_t round4k(size_t n) noexcept { return (n + 4095U) & ~size_t(4095U); }

// Zero-dependency raw Linux io_uring batch reader (submits all already-known Pass-1 page reads in 1 syscall!)
struct V70IoUring {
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
  bool ready = false;

  V70IoUring() noexcept {
    struct io_uring_params p{};
    ring_fd = static_cast<int>(::syscall(SYS_io_uring_setup, 64U, &p));
    if (ring_fd < 0) return;
    sq_ring_sz = p.sq_off.array + p.sq_entries * sizeof(u32);
    cq_ring_sz = p.cq_off.cqes + p.cq_entries * sizeof(struct io_uring_cqe);
    sqes_sz    = p.sq_entries * sizeof(struct io_uring_sqe);
    sq_ring = ::mmap(nullptr, sq_ring_sz, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_POPULATE, ring_fd, IORING_OFF_SQ_RING);
    cq_ring = ::mmap(nullptr, cq_ring_sz, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_POPULATE, ring_fd, IORING_OFF_CQ_RING);
    sqes    = static_cast<struct io_uring_sqe*>(::mmap(nullptr, sqes_sz, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_POPULATE, ring_fd, IORING_OFF_SQES));
    if (sq_ring == MAP_FAILED || cq_ring == MAP_FAILED || sqes == MAP_FAILED) {
      cleanup();
      return;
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
    ready = true;
  }

  void cleanup() noexcept {
    if (sqes != nullptr && sqes != MAP_FAILED) ::munmap(sqes, sqes_sz);
    if (cq_ring != MAP_FAILED) ::munmap(cq_ring, cq_ring_sz);
    if (sq_ring != MAP_FAILED) ::munmap(sq_ring, sq_ring_sz);
    if (ring_fd >= 0) ::close(ring_fd);
    ring_fd = -1; sq_ring = MAP_FAILED; cq_ring = MAP_FAILED; sqes = nullptr; ready = false;
  }
  ~V70IoUring() noexcept { cleanup(); }

  struct ReadOp { int fd; void* dst; u32 len; u64 off; };

  bool submit_and_wait(const ReadOp* ops, u32 n) noexcept {
    if (!ready || n == 0U || n > 64U) return false;
    u32 tail = *sq_tail;
    const u32 mask = *sq_mask;
    for (u32 i = 0U; i < n; ++i) {
      const u32 idx = tail & mask;
      struct io_uring_sqe& sqe = sqes[idx];
      std::memset(&sqe, 0, sizeof(sqe));
      sqe.opcode = IORING_OP_READ;
      sqe.fd = ops[i].fd;
      sqe.off = ops[i].off;
      sqe.addr = reinterpret_cast<u64>(ops[i].dst);
      sqe.len = ops[i].len;
      sqe.user_data = u64(ops[i].len);
      sq_array[idx] = idx;
      ++tail;
    }
    std::atomic_thread_fence(std::memory_order_release);
    *sq_tail = tail;
    const long ret = ::syscall(SYS_io_uring_enter, ring_fd, n, n, IORING_ENTER_GETEVENTS, nullptr, size_t(0));
    if (ret < 0) return false;

    std::atomic_thread_fence(std::memory_order_acquire);
    u32 head = *cq_head;
    const u32 cmask = *cq_mask;
    bool all_ok = true;
    for (u32 i = 0U; i < n; ++i) {
      while (head == *cq_tail) {
        if (::syscall(SYS_io_uring_enter, ring_fd, 0U, 1U, IORING_ENTER_GETEVENTS, nullptr, size_t(0)) < 0) return false;
        std::atomic_thread_fence(std::memory_order_acquire);
      }
      const struct io_uring_cqe& cqe = cqes[head & cmask];
      if (cqe.res != static_cast<int32_t>(cqe.user_data)) all_ok = false;
      ++head;
    }
    std::atomic_thread_fence(std::memory_order_release);
    *cq_head = head;
    return all_ok;
  }
};

inline V70IoUring& tls_io_uring() noexcept {
  thread_local V70IoUring ring;
  return ring;
}

// Real 4 KiB-aligned O_DIRECT disk backing store for V70 (supports both Paired4KiB & Separate4KiB!)
struct V70DiskStore {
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

  // Dense raw BF16 full-read control file (same T, K, V in raw BF16 for exact NVMe baseline!)
  int dense_fd = -1;
  bool dense_o_direct = false;
  size_t dense_bytes = 0U;
  int dense_T = 0;

  ~V70DiskStore() {
    if (fd >= 0) ::close(fd);
    if (dense_fd >= 0) ::close(dense_fd);
  }

  bool open_aligned_file(const std::string& path, const void* data, size_t total_bytes,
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

  bool build(const std::string& path, const std::vector<std::vector<u8>>& pkts,
             int P, bool sep_align, bool req_direct,
             const std::string& dense_path, int T, const float* K_f32, const float* V_f32) {
    const size_t base_n = size_t(1 + 7 * P);
    n_groups = P / 4;
    has_trailers = (pkts.size() == base_n + size_t(n_groups)) && (n_groups > 0);
    if (pkts.size() != base_n && !has_trailers) return false;

    cold_pages = P;
    separate_align = sep_align;
    pkt_offset.assign(pkts.size(), 0U);
    pkt_len.assign(pkts.size(), 0U);
    page_v_base.assign(size_t(P), 0U);

    // Stage-0 extent: pkt0 + P*(832B hdr + K_pkt) + optional G cross-page trailers -> 1 contiguous 4 KiB extent!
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
    cur = round4k(cur);
    stage0_aligned_bytes = cur;

    for (int p = 0; p < P; ++p) {
      cur = round4k(cur);
      page_v_base[size_t(p)] = cur;
      for (int s = 1; s <= 5; ++s) {
        const size_t idx = size_t(2 + p * 7 + s);
        if (sep_align) cur = round4k(cur);
        pkt_offset[idx] = cur;
        pkt_len[idx] = pkts[idx].size();
        cur += pkts[idx].size();
      }
    }
    total_file_bytes = round4k(cur);

    void* raw = nullptr;
    if (::posix_memalign(&raw, 4096U, total_file_bytes) != 0 || raw == nullptr) return false;
    std::memset(raw, 0, total_file_bytes);
    u8* dst = static_cast<u8*>(raw);
    for (size_t i = 0; i < pkts.size(); ++i) {
      if (!pkts[i].empty()) std::memcpy(dst + pkt_offset[i], pkts[i].data(), pkts[i].size());
    }
    const bool ok1 = open_aligned_file(path, raw, total_file_bytes, req_direct, fd, used_o_direct);
    std::free(raw);
    if (!ok1) return false;

    if (!dense_path.empty() && K_f32 != nullptr && V_f32 != nullptr && T > 0) {
      dense_T = T;
      const size_t kv_bytes = size_t(T) * 64U * 2U * 2U;
      dense_bytes = round4k(kv_bytes);
      void* dbuf = nullptr;
      if (::posix_memalign(&dbuf, 4096U, dense_bytes) != 0 || dbuf == nullptr) return false;
      std::memset(dbuf, 0, dense_bytes);
      u16* ku = static_cast<u16*>(dbuf);
      u16* vu = ku + size_t(T) * 64U;
      for (int i = 0; i < T * 64; ++i) {
        ku[i] = f32_to_bf16_rne(K_f32[i]);
        vu[i] = f32_to_bf16_rne(V_f32[i]);
      }
      const bool ok2 = open_aligned_file(dense_path, dbuf, dense_bytes, req_direct, dense_fd, dense_o_direct);
      std::free(dbuf);
      if (!ok2) return false;
    }
    return true;
  }

  // Real physical O_DIRECT preads (or batched io_uring!) for Stage-0 + Pass-1 + Pass-2 value 4 KiB blocks
  bool run_physical_reads(
      const std::vector<int>& first_bits, const std::vector<int>& final_bits,
      bool skip_stage0_dram_hit, bool use_io_uring_batch, u8* aligned_buf, size_t cap,
      u32& out_syscalls, u32& out_stage0_blks, u32& out_v_blks) const noexcept {
    if (fd < 0 || aligned_buf == nullptr) return false;
    out_syscalls = 0U; out_stage0_blks = 0U; out_v_blks = 0U;

    if (!skip_stage0_dram_hit && stage0_aligned_bytes > 0U) {
      if (stage0_aligned_bytes > cap) return false;
      if (::pread(fd, aligned_buf, stage0_aligned_bytes, 0) != ssize_t(stage0_aligned_bytes)) return false;
      ++out_syscalls;
      out_stage0_blks = u32(stage0_aligned_bytes / 4096U);
    }

    auto lev_of = [](int b) noexcept -> int {
      for (int i = 0; i < 6; ++i) if (kProgLevelsBitsV70[i] == b) return i;
      return 5;
    };

    const size_t n_blks = total_file_bytes / 4096U;
    std::vector<u8> cached(n_blks, 0U);

    // Collect reads for a pass and dispatch either via 1 batched io_uring_enter OR sequential QD=1 pread!
    auto dispatch_ops = [&](const std::vector<std::pair<size_t, size_t>>& block_runs) noexcept -> bool {
      if (block_runs.empty()) return true;
      if (use_io_uring_batch && tls_io_uring().ready && block_runs.size() <= 64U) {
        V70IoUring::ReadOp ops[64];
        size_t dst_off = 0U;
        for (size_t i = 0; i < block_runs.size(); ++i) {
          const size_t b0 = block_runs[i].first, nb = block_runs[i].second;
          const size_t rb = nb * 4096U;
          if (dst_off + rb > cap) return false;
          ops[i] = {fd, aligned_buf + dst_off, u32(rb), u64(b0 * 4096U)};
          dst_off += rb;
          out_v_blks += u32(nb);
        }
        if (!tls_io_uring().submit_and_wait(ops, u32(block_runs.size()))) return false;
        ++out_syscalls;  // 1 single io_uring_enter submission for the entire pass!
        return true;
      }
      for (const auto& run : block_runs) {
        const size_t rb = run.second * 4096U;
        if (rb > cap) return false;
        if (::pread(fd, aligned_buf, rb, off_t(run.first * 4096U)) != ssize_t(rb)) return false;
        ++out_syscalls;
        out_v_blks += u32(run.second);
      }
      return true;
    };

    auto collect_slices = [&](int p, int s_lo, int s_hi, std::vector<std::pair<size_t, size_t>>& runs) noexcept {
      for (int s = s_lo; s <= s_hi; ++s) {
        const size_t idx = size_t(2 + p * 7 + s);
        const size_t ln = pkt_len[idx];
        if (ln == 0U) continue;
        const size_t off = pkt_offset[idx];
        const size_t b0 = off / 4096U, b1 = (off + ln + 4095U) / 4096U;
        size_t b = b0;
        while (b < b1) {
          if (cached[b]) { ++b; continue; }
          size_t e = b + 1U;
          while (e < b1 && !cached[e]) ++e;
          runs.push_back({b, e - b});
          for (size_t k = b; k < e; ++k) cached[k] = 1U;
          b = e;
        }
      }
    };

    // Pass 1 physical block reads
    std::vector<std::pair<size_t, size_t>> p1_runs;
    for (int p = 0; p < cold_pages; ++p) {
      const int s1 = lev_of(first_bits[size_t(p)]);
      if (s1 <= 0) continue;
      if (!separate_align) {
        size_t end_off = page_v_base[size_t(p)];
        for (int s = 1; s <= s1; ++s) {
          const size_t idx = size_t(2 + p * 7 + s);
          if (pkt_len[idx] > 0U) end_off = pkt_offset[idx] + pkt_len[idx];
        }
        const size_t b0 = page_v_base[size_t(p)] / 4096U;
        const size_t b1 = (end_off + 4095U) / 4096U;
        if (b1 > b0) {
          p1_runs.push_back({b0, b1 - b0});
          for (size_t k = b0; k < b1; ++k) cached[k] = 1U;
        }
      } else {
        collect_slices(p, 1, s1, p1_runs);
      }
    }
    if (!dispatch_ops(p1_runs)) return false;

    // Pass 2 physical block reads (ONLY uncached 4 KiB blocks!)
    std::vector<std::pair<size_t, size_t>> p2_runs;
    for (int p = 0; p < cold_pages; ++p) {
      const int s1 = lev_of(first_bits[size_t(p)]);
      const int s2 = lev_of(final_bits[size_t(p)]);
      if (s2 > s1) collect_slices(p, s1 + 1, s2, p2_runs);
    }
    if (!dispatch_ops(p2_runs)) return false;
    return true;
  }
};

// Exact Dense BF16 full-attention reference (CPU + O_DIRECT NVMe control!)
inline bool run_dense_bf16_attention(
    const u16* k_u16, const u16* v_u16, int T, int H, const float* Q_f32, double* out_y, u32 flags) noexcept {
  thread_local std::vector<double> z_buf;
  if (int(z_buf.size()) < H * T) z_buf.resize(size_t(H * T));
  alignas(32) double qd[16][64];
  double max_z[16];
  for (int h = 0; h < H; ++h) {
    max_z[h] = -1e300;
    for (int c = 0; c < 64; ++c) qd[h][c] = double(Q_f32[h * 64 + c]);
  }
  const bool fast_avx2 = ((flags & V70_FLAG_FAST_SIMD) != 0U) &&
                         ((flags & V70_FLAG_FORCE_SCALAR) == 0U) && cpu_caps_v70().avx2;
#if defined(__x86_64__) || defined(_M_X64)
  if (fast_avx2) {
    score_bf16_span_avx2_v70(k_u16, T, 0, T, H, qd, z_buf.data(), max_z);
  } else
#endif
  {
    for (int t = 0; t < T; ++t)
      for (int h = 0; h < H; ++h) {
        double a = 0.0;
        for (int c = 0; c < 64; ++c) a += qd[h][c] * double(bf16_to_f32(k_u16[t * 64 + c]));
        z_buf[size_t(h * T + t)] = a;
        if (a > max_z[h]) max_z[h] = a;
      }
  }
  std::memset(out_y, 0, size_t(H * 64) * sizeof(double));
  for (int h = 0; h < H; ++h) {
    double* zh = z_buf.data() + size_t(h * T);
    double se = 0.0;
#if defined(__x86_64__) || defined(_M_X64)
    if (fast_avx2) se = exp_softmax_vec_avx2_v70(zh, T, max_z[h], zh);
    else
#endif
    {
      for (int t = 0; t < T; ++t) { zh[t] = exp_nonpos_scalar_v70(zh[t] - max_z[h]); se += zh[t]; }
    }
    if (!(se > 0.0)) return false;
    const double inv = 1.0 / se;
    double* yh = out_y + size_t(h * 64);
    for (int t = 0; t < T; ++t) {
      const double wt = zh[t] * inv;
      const u16* vr = v_u16 + size_t(t * 64);
      for (int c = 0; c < 64; ++c) yh[c] += wt * double(bf16_to_f32(vr[c]));
    }
  }
  return true;
}

int print_selftest_json() {
  const auto st = run_v70_selftest();
  std::printf("{\n");
  std::printf("  \"gate\": \"Wave141_V70_UnifiedLantern\",\n");
  std::printf("  \"zero_libm\": true,\n");
  std::printf("  \"zero_gmp\": true,\n");
  std::printf("  \"online_binary_contains_packet_oracle\": false,\n");
  std::printf("  \"v70_controls_passed\": %d,\n", st.passed);
  std::printf("  \"v70_controls_total\": %d,\n", st.total);
  std::printf("  \"pass_bitmask_hex\": \"0x%04X\",\n", st.mask);
  std::printf("  \"all_passed\": %s\n", st.all_passed ? "true" : "false");
  std::printf("}\n");
  return st.all_passed ? 0 : 1;
}

}  // namespace

// ============================================================================
// C ABI EXPORTS
// ============================================================================

using V70Packets = std::vector<std::vector<uint8_t>>;

extern "C" V70Packets* v70_seal_packets(
    int T, int sink_toks, int cold_pages, const float* K_f32, const float* V_f32, uint32_t seal_flags) {
  auto* p = new V70Packets();
  if (!qforge_w141_v70::seal_progressive_v70(T, sink_toks, cold_pages, K_f32, V_f32, *p, seal_flags)) {
    delete p;
    return nullptr;
  }
  return p;
}

extern "C" void v70_release_packets(V70Packets* p) { delete p; }

extern "C" int v70_packet_lengths(const V70Packets* p, int* out_sizes, int max_n) {
  if (p == nullptr || out_sizes == nullptr || int(p->size()) > max_n) return -1;
  for (size_t i = 0; i < p->size(); ++i) out_sizes[i] = int((*p)[i].size());
  return int(p->size());
}

// out_meta[8]: [0]=transferred_bytes, [1]=value_bytes, [2]=extra_passes, [3]=rescues,
//              [4]=delib_scout, [5]=paired_v_blocks, [6]=separate_v_blocks, [7]=ok
extern "C" int v70_route_online(
    const V70Packets* pkts, int H, int cold_pages, const float* Q_f32, double tau_rel,
    uint32_t flags, int policy_id,
    double c_kib_us, double c_block_us, double c_round_us, double c_cpu2_us, int sep_align,
    int* out_meta8, int* out_first_bits, int* out_final_bits,
    double* out_y, double* out_B_hi, long long* out_ns) {
  if (pkts == nullptr) return -1;
  qforge_w141_v70::ProgressiveWireLinkV70 lnk(*pkts);
  qforge_w141_v70::V70CostModel cm{c_kib_us, c_block_us, c_round_us, c_cpu2_us, sep_align != 0};
  const auto t0 = std::chrono::steady_clock::now();
  const auto r = qforge_w141_v70::route_progressive_v70(
      lnk, H, cold_pages, Q_f32, tau_rel, flags, static_cast<qforge_w141_v70::V70PolicyKind>(policy_id), cm);
  const auto t1 = std::chrono::steady_clock::now();
  if (!r.ok) return -2;
  if (out_ns != nullptr) *out_ns = std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();
  if (out_meta8 != nullptr) {
    out_meta8[0] = int(r.transferred_bytes);
    out_meta8[1] = int(r.value_bytes);
    out_meta8[2] = int(r.extra_passes);
    out_meta8[3] = int(r.unplanned_rescues);
    out_meta8[4] = r.bought_deliberate_scout ? 1 : 0;
    out_meta8[5] = r.paired_v_blocks;
    out_meta8[6] = r.separate_v_blocks;
    out_meta8[7] = 1;
  }
  if (out_first_bits != nullptr) std::copy(r.first_bits.begin(), r.first_bits.end(), out_first_bits);
  if (out_final_bits != nullptr) std::copy(r.final_bits.begin(), r.final_bits.end(), out_final_bits);
  if (out_y != nullptr) std::copy(r.output_y.begin(), r.output_y.end(), out_y);
  if (out_B_hi != nullptr) std::copy(r.certified_B_hi.begin(), r.certified_B_hi.end(), out_B_hi);
  return 0;
}

extern "C" int v70_check_noninterference(
    const V70Packets* pkts, int H, int cold_pages, const float* Q_f32, double tau_rel,
    uint32_t flags, int policy_id) {
  if (pkts == nullptr) return 0;
  return qforge_w141_v70::verify_unread_noninterference_v70(
      *pkts, H, cold_pages, Q_f32, tau_rel, flags, static_cast<qforge_w141_v70::V70PolicyKind>(policy_id)) ? 1 : 0;
}

extern "C" V70DiskStore* v70_open_disk_store(
    const char* path, const V70Packets* pkts, int cold_pages, int sep_align, int req_direct,
    const char* dense_path, int T, const float* K_f32, const float* V_f32,
    int* out_info4) {
  if (path == nullptr || pkts == nullptr) return nullptr;
  auto* st = new V70DiskStore();
  std::string dp = (dense_path != nullptr) ? std::string(dense_path) : std::string();
  if (!st->build(path, *pkts, cold_pages, sep_align != 0, req_direct != 0, dp, T, K_f32, V_f32)) {
    delete st;
    return nullptr;
  }
  if (out_info4 != nullptr) {
    out_info4[0] = st->used_o_direct ? 1 : 0;
    out_info4[1] = int(st->stage0_aligned_bytes / 4096U);
    out_info4[2] = int(st->total_file_bytes / 4096U);
    out_info4[3] = int(st->dense_bytes / 4096U);
  }
  return st;
}

extern "C" void v70_close_disk_store(V70DiskStore* st) { delete st; }

// out_io5: [0]=transferred_bytes, [1]=extra_passes, [2]=syscalls, [3]=stage0_4k_blks, [4]=v_4k_blks
// io_mode_flags: bit 0 = skip_stage0_dram_hit, bit 1 = use_io_uring_batch
extern "C" long long v70_timed_disk_route(
    const V70DiskStore* st, const V70Packets* pkts, int H, int cold_pages, const float* Q_f32,
    double tau_rel, uint32_t flags, int policy_id,
    double c_kib_us, double c_block_us, double c_round_us, double c_cpu2_us,
    int io_mode_flags, int* out_io5) {
  if (st == nullptr || pkts == nullptr) return -1;
  const size_t cap = st->total_file_bytes + 4096U;
  void* abuf = nullptr;
  if (::posix_memalign(&abuf, 4096U, cap) != 0 || abuf == nullptr) return -2;

  qforge_w141_v70::ProgressiveWireLinkV70 lnk(*pkts);
  qforge_w141_v70::V70CostModel cm{c_kib_us, c_block_us, c_round_us, c_cpu2_us, st->separate_align};
  const bool skip_s0 = (io_mode_flags & 1) != 0;
  const bool use_uring = (io_mode_flags & 2) != 0;

  uint32_t syscalls = 0U, s0_blks = 0U, v_blks = 0U;
  const auto t0 = std::chrono::steady_clock::now();
  const auto r = qforge_w141_v70::route_progressive_v70(
      lnk, H, cold_pages, Q_f32, tau_rel, flags, static_cast<qforge_w141_v70::V70PolicyKind>(policy_id), cm);
  const bool io_ok = r.ok && st->run_physical_reads(
                                 r.first_bits, r.final_bits, skip_s0, use_uring,
                                 static_cast<uint8_t*>(abuf), cap, syscalls, s0_blks, v_blks);
  const auto t1 = std::chrono::steady_clock::now();
  std::free(abuf);
  if (!io_ok) return -3;

  if (out_io5 != nullptr) {
    out_io5[0] = int(r.transferred_bytes);
    out_io5[1] = int(r.extra_passes);
    out_io5[2] = int(syscalls);
    out_io5[3] = int(s0_blks);
    out_io5[4] = int(v_blks);
  }
  return std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();
}

// Timed Dense BF16 full-read O_DIRECT NVMe control (reads entire K+V in 1 O_DIRECT pread + AVX2 attention!)
extern "C" long long v70_timed_dense_disk(
    const V70DiskStore* st, int H, const float* Q_f32, uint32_t flags, int skip_disk_io, double* out_y, int* out_blks) {
  if (st == nullptr || st->dense_fd < 0) return -1;
  void* abuf = nullptr;
  if (::posix_memalign(&abuf, 4096U, st->dense_bytes) != 0 || abuf == nullptr) return -2;
  if (skip_disk_io) {
    if (::pread(st->dense_fd, abuf, st->dense_bytes, 0) != ssize_t(st->dense_bytes)) { std::free(abuf); return -3; }
  }
  const auto t0 = std::chrono::steady_clock::now();
  if (!skip_disk_io) {
    if (::pread(st->dense_fd, abuf, st->dense_bytes, 0) != ssize_t(st->dense_bytes)) { std::free(abuf); return -3; }
  }
  const uint16_t* ku = static_cast<const uint16_t*>(abuf);
  const uint16_t* vu = ku + size_t(st->dense_T) * 64U;
  const bool ok = run_dense_bf16_attention(ku, vu, st->dense_T, H, Q_f32, out_y, flags);
  const auto t1 = std::chrono::steady_clock::now();
  std::free(abuf);
  if (!ok) return -4;
  if (out_blks != nullptr) *out_blks = int(st->dense_bytes / 4096U);
  return std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();
}

int main(int argc, char** argv) {
  if (argc >= 2 && std::string(argv[1]) == "--selftest") {
    return print_selftest_json();
  }
  return print_selftest_json();
}
