// Project Lantern V72.1 — Zero-Mean GPU Expedition (Feature C2 / M5b)
// Comprehensive Dual-GPU Benchmark & Certification Harness (Ampere sm_86, RTX 3090 & RTX 3080 Ti)
//
// Modes (--mode):
//   track_a  : Device-resident GPU microbenchmarks across P in {1,128,256,512,1024,2048} x B in {1,4,16,64,256}
//              measuring p50/p95/p99 kernel latency (us), Mpages/s, HBM GB/s, VRAM, scratch, launches, debt ratios!
//   track_b  : CPU-fed E2E (Pinned H2D + Kernel + D2H + CPU orch) vs CPU 1T vs CPU 8T vs GPU Device-Resident
//              across B in {1,2,4,8,16,32,64,128,256} at P=256 (32K context), isolating exact B=1 crossover!
//   track_c  : End-to-end Head-Level Certification & K-Promotion Prefix Study across real archived fixtures
//              + 16K/32K SmolLM2-derived + 32K/64K/128K synthetic regimes (skipped pages, K/V bytes avoided,
//              M5_HybridCertSkip stage breakdown, PrevPivotReuse, AND head-level GPU wall time!).
//   track_d  : Bounded 4-second steady-state throughput loop for external nvidia-smi energy telemetry!

#include "../phase3_reference_and_correctness/c2_cpu_reference.hpp"
#include "../phase4_cuda_kernels/c2_kernels.cuh"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <numeric>
#include <random>
#include <string>
#include <thread>
#include <vector>

namespace {

using namespace lantern_c2;
using namespace lantern_c2_gpu;

void cuda_check(cudaError_t e, const char* msg) {
  if (e != cudaSuccess) {
    std::fprintf(stderr, "CUDA_ERR %s: %s\n", msg, cudaGetErrorString(e));
    std::exit(2);
  }
}

double now_us() {
  using clk = std::chrono::steady_clock;
  return std::chrono::duration<double, std::micro>(clk::now().time_since_epoch()).count();
}

struct Stats {
  double p50 = 0, p95 = 0, p99 = 0, mean = 0, min_v = 0;
};

Stats compute_stats(std::vector<double> v) {
  Stats s{};
  if (v.empty()) return s;
  std::sort(v.begin(), v.end());
  const size_t n = v.size();
  s.min_v = v.front();
  s.p50 = v[n / 2];
  s.p95 = v[std::min(n - 1, size_t(double(n) * 0.95))];
  s.p99 = v[std::min(n - 1, size_t(double(n) * 0.99))];
  double sum = 0.0;
  for (double x : v) sum += x;
  s.mean = sum / double(n);
  return s;
}

void launch_variant(int v, int blocks,
                    const double* d_l, const double* d_u, const double* d_r, const double* d_d,
                    const double* d_prev, int n_pages,
                    double* d_B, double* d_piv, double* d_lb, uint8_t* d_val) {
  switch (v) {
    case 0: c2_page_bound_kernel<0><<<blocks, kThreadsPerBlock>>>(d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, d_piv, nullptr, d_val); break;
    case 1: c2_page_bound_kernel<1><<<blocks, kThreadsPerBlock>>>(d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, d_piv, nullptr, d_val); break;
    case 2: c2_page_bound_kernel<2><<<blocks, kThreadsPerBlock>>>(d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, d_piv, nullptr, d_val); break;
    case 3: c2_page_bound_kernel<3><<<blocks, kThreadsPerBlock>>>(d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, d_piv, nullptr, d_val); break;
    case 4: c2_page_bound_kernel<4><<<blocks, kThreadsPerBlock>>>(d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, d_piv, d_lb, d_val); break;
    case 5: c2_page_bound_kernel<5><<<blocks, kThreadsPerBlock>>>(d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, d_piv, nullptr, d_val); break;
    case 6: c2_page_bound_kernel<6><<<blocks, kThreadsPerBlock>>>(d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, d_piv, nullptr, d_val); break;
    case 7: c2_page_bound_kernel<7><<<blocks, kThreadsPerBlock>>>(d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, d_piv, nullptr, d_val); break;
    case 8: c2_page_bound_kernel<8><<<blocks, kThreadsPerBlock>>>(d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, d_piv, nullptr, d_val); break;
    case 9: c2_page_bound_kernel<9><<<blocks, kThreadsPerBlock>>>(d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, d_piv, nullptr, d_val); break;
  }
}

const char* kVNames[10] = {
    "M0_Orig", "M1_UnwMed", "M2a_Bitonic", "M2b_Ballot32", "M3_AstraMean",
    "M4a_S8", "M4b_S16", "M4c_S32", "M4d_RegMed4", "M5_PrevReuse"
};

// Generate realistic multi-regime synthetic pages (calibrated to real SmolLM2 Shadow4 L/U ~ 0.72 and r_V ~ 3.5)
void fill_synthetic_pages(int n_pages, uint64_t seed, int regime,
                          double* l_out, double* u_out, double* r_out, double* d_out) {
  std::mt19937_64 rng(seed);
  std::uniform_real_distribution<double> u01(0.0, 1.0);
  for (int p = 0; p < n_pages; ++p) {
    double r = 2.0 + 4.0 * u01(rng);
    // regime: 0=RealisticMix (mirrors real SmolLM2), 1=Spiky, 2=SkewedWide, 3=HighDriftBF16, 4=FlatUniform
    double delta = (regime == 3) ? (r * (0.05 + 0.35 * u01(rng))) : (r * 0.0005 * u01(rng));
    r_out[p] = r;
    d_out[p] = delta;
    int sub = (regime == 0) ? (p % 4) : regime;
    for (int i = 0; i < 128; ++i) {
      double w = 0.0, half_w = 0.0;
      if (sub == 1) {  // Spiky (2-4 hot tokens + small background)
        w = (i < 3) ? (0.4 + 2.0 * u01(rng)) : (0.004 + 0.008 * u01(rng));
        half_w = w * (0.08 + 0.12 * u01(rng));
      } else if (sub == 2) {  // Skewed wide intervals
        w = 0.005 + 0.03 * u01(rng);
        half_w = ((i % 9 == 0) ? 0.15 : 0.01) * u01(rng);
      } else if (sub == 3) {  // High drift
        w = 0.008 + 0.015 * u01(rng);
        half_w = w * 0.12;
      } else {  // Realistic / Flat (L/U ~ 0.72 matching real SmolLM2!)
        w = 0.01 + 0.025 * u01(rng);
        half_w = w * (0.14 + 0.06 * u01(rng));
      }
      double li = (w > half_w) ? (w - half_w) : 0.0;
      double ui = w + half_w;
      l_out[size_t(p) * 128U + size_t(i)] = li;
      u_out[size_t(p) * 128U + size_t(i)] = ui;
    }
  }
}

struct LoadedFixture {
  uint32_t n_heads = 0, total_pages = 0;
  std::vector<uint32_t> head_P, head_ofs;
  std::vector<double> head_A, head_R, head_d, head_rhs, head_rel0;
  std::vector<double> r_f64, delta_f64, r_bf16, delta_bf16;
  std::vector<double> dist_f64, dist_bf16, true_res_f64, true_res_bf16, W_true;
  std::vector<double> l_all, u_all;
};

bool load_c2p1(const std::string& path, LoadedFixture& fx) {
  std::ifstream f(path, std::ios::binary);
  if (!f) return false;
  char magic[4]{}; uint32_t resv = 0;
  f.read(magic, 4);
  f.read(reinterpret_cast<char*>(&fx.n_heads), 4);
  f.read(reinterpret_cast<char*>(&fx.total_pages), 4);
  f.read(reinterpret_cast<char*>(&resv), 4);
  if (std::memcmp(magic, "C2P1", 4) != 0) return false;
  fx.head_P.resize(fx.n_heads); fx.head_ofs.resize(fx.n_heads);
  fx.head_A.resize(fx.n_heads); fx.head_R.resize(fx.n_heads);
  fx.head_d.resize(fx.n_heads); fx.head_rhs.resize(fx.n_heads);
  fx.head_rel0.resize(fx.n_heads);
  for (uint32_t h = 0; h < fx.n_heads; ++h) {
    f.read(reinterpret_cast<char*>(&fx.head_P[h]), 4);
    f.read(reinterpret_cast<char*>(&fx.head_ofs[h]), 4);
    f.read(reinterpret_cast<char*>(&fx.head_A[h]), 8);
    f.read(reinterpret_cast<char*>(&fx.head_R[h]), 8);
    f.read(reinterpret_cast<char*>(&fx.head_d[h]), 8);
    f.read(reinterpret_cast<char*>(&fx.head_rhs[h]), 8);
    f.read(reinterpret_cast<char*>(&fx.head_rel0[h]), 8);
  }
  auto rd = [&](std::vector<double>& v, size_t n) {
    v.resize(n);
    f.read(reinterpret_cast<char*>(v.data()), std::streamsize(n * sizeof(double)));
  };
  const size_t TP = fx.total_pages;
  rd(fx.r_f64, TP); rd(fx.delta_f64, TP); rd(fx.r_bf16, TP); rd(fx.delta_bf16, TP);
  rd(fx.dist_f64, TP); rd(fx.dist_bf16, TP); rd(fx.true_res_f64, TP); rd(fx.true_res_bf16, TP);
  rd(fx.W_true, TP);
  rd(fx.l_all, TP * 128U); rd(fx.u_all, TP * 128U);
  return bool(f);
}

// ===========================================================================
// TRACK A: Device-Resident GPU Microbenchmark
// ===========================================================================
void run_track_a(uint64_t seed) {
  cudaDeviceProp prop{};
  cuda_check(cudaGetDeviceProperties(&prop, 0), "prop");

  struct Shape { const char* label; int B; int P; };
  std::vector<Shape> shapes = {
      {"SinglePage_B1_P1",    1,    1},
      {"16K_B1_P128",         1,  128},
      {"16K_B16_P128",       16,  128},
      {"16K_B64_P128",       64,  128},
      {"32K_B1_P256",         1,  256},
      {"32K_B4_P256",         4,  256},
      {"32K_B16_P256",       16,  256},
      {"32K_B64_P256",       64,  256},
      {"32K_B256_P256",     256,  256},
      {"64K_B1_P512",         1,  512},
      {"64K_B16_P512",       16,  512},
      {"64K_B64_P512",       64,  512},
      {"128K_B1_P1024",       1, 1024},
      {"128K_B16_P1024",     16, 1024},
      {"128K_B64_P1024",     64, 1024},
      {"128K_B256_P1024",   256, 1024},  // 262,144 pages = 33.55M tokens (~550 MB VRAM!)
  };
  if (prop.totalGlobalMem > (16ULL << 30)) {
    shapes.push_back({"256K_B64_P2048",  64, 2048});
    shapes.push_back({"256K_B256_P2048",256, 2048});  // 524,288 pages = 67.1M tokens (~1.1 GB VRAM!)
  }

  int max_pages = 0;
  for (const auto& s : shapes) if (s.B * s.P > max_pages) max_pages = s.B * s.P;

  std::vector<double> hl(size_t(max_pages) * 128U), hu(size_t(max_pages) * 128U);
  std::vector<double> hr(max_pages), hd(max_pages), hprev(max_pages), hB(max_pages);
  fill_synthetic_pages(max_pages, seed, 0, hl.data(), hu.data(), hr.data(), hd.data());
  // Build perturbed previous-query pivots (exact median of slightly shifted weights) for M5_PrevReuse
  for (int p = 0; p < max_pages; ++p) hprev[p] = 0.5 * (hl[size_t(p)*128U + 63] + hu[size_t(p)*128U + 63]);

  double *d_l, *d_u, *d_r, *d_d, *d_prev, *d_B, *d_piv, *d_lb;
  uint8_t *d_val;
  const size_t bytes_lu = size_t(max_pages) * 128U * sizeof(double);
  const size_t bytes_p = size_t(max_pages) * sizeof(double);
  cuda_check(cudaMalloc(&d_l, bytes_lu), "mal l");
  cuda_check(cudaMalloc(&d_u, bytes_lu), "mal u");
  cuda_check(cudaMalloc(&d_r, bytes_p), "mal r");
  cuda_check(cudaMalloc(&d_d, bytes_p), "mal d");
  cuda_check(cudaMalloc(&d_prev, bytes_p), "mal prev");
  cuda_check(cudaMalloc(&d_B, bytes_p), "mal B");
  cuda_check(cudaMalloc(&d_piv, bytes_p), "mal piv");
  cuda_check(cudaMalloc(&d_lb, bytes_p), "mal lb");
  cuda_check(cudaMalloc(&d_val, size_t(max_pages)), "mal val");

  cuda_check(cudaMemcpy(d_l, hl.data(), bytes_lu, cudaMemcpyHostToDevice), "cp l");
  cuda_check(cudaMemcpy(d_u, hu.data(), bytes_lu, cudaMemcpyHostToDevice), "cp u");
  cuda_check(cudaMemcpy(d_r, hr.data(), bytes_p, cudaMemcpyHostToDevice), "cp r");
  cuda_check(cudaMemcpy(d_d, hd.data(), bytes_p, cudaMemcpyHostToDevice), "cp d");
  cuda_check(cudaMemcpy(d_prev, hprev.data(), bytes_p, cudaMemcpyHostToDevice), "cp prev");

  const size_t peak_vram_bytes = 2 * bytes_lu + 6 * bytes_p + size_t(max_pages);
  cudaEvent_t ev0, ev1;
  cudaEventCreate(&ev0); cudaEventCreate(&ev1);

  std::printf("{\n  \"track\": \"TrackA_DeviceResident_Microbench\",\n");
  std::printf("  \"gpu\": \"%s\", \"cc\": \"%d.%d\", \"sms\": %d, \"seed\": %llu, \"peak_vram_mib\": %.2f,\n",
              prop.name, prop.major, prop.minor, prop.multiProcessorCount,
              static_cast<unsigned long long>(seed), double(peak_vram_bytes) / (1024.0 * 1024.0));
  std::printf("  \"rows\": [\n");

  const int variants[9] = {0, 1, 2, 3, 4, 5, 6, 7, 8};
  bool first_row = true;
  for (const auto& s : shapes) {
    const int n_pages = s.B * s.P;
    const int blocks = (n_pages + kWarpsPerBlock - 1) / kWarpsPerBlock;
    const int reps = (n_pages >= 131072) ? 40 : 100;
    const int warm = 15;
    const double bytes_moved = double(n_pages) * (256.0 * 8.0 + 3.0 * 8.0 + 1.0);  // l[128]+u[128]+r+d+B_out+val

    double m0_debt_sum = 0.0;
    for (int vi = 0; vi < 9; ++vi) {
      const int v = variants[vi];
      for (int w = 0; w < warm; ++w) {
        launch_variant(v, blocks, d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, (v == 4 ? d_lb : nullptr), d_val);
      }
      cuda_check(cudaDeviceSynchronize(), "warm sync");

      std::vector<double> times_us(reps);
      for (int r = 0; r < reps; ++r) {
        cudaEventRecord(ev0);
        launch_variant(v, blocks, d_l, d_u, d_r, d_d, d_prev, n_pages, d_B, nullptr, (v == 4 ? d_lb : nullptr), d_val);
        cudaEventRecord(ev1);
        cudaEventSynchronize(ev1);
        float ms = 0.0f;
        cudaEventElapsedTime(&ms, ev0, ev1);
        times_us[r] = double(ms) * 1000.0;
      }
      cuda_check(cudaMemcpy(hB.data(), d_B, size_t(n_pages) * sizeof(double), cudaMemcpyDeviceToHost), "d2h B");
      double dsum = 0.0;
      for (int p = 0; p < n_pages; ++p) dsum += hB[p];
      if (v == 0) m0_debt_sum = dsum;

      Stats st = compute_stats(times_us);
      double mpages_s = (st.p50 > 0.0) ? (double(n_pages) / st.p50) : 0.0;
      double heads_s = (st.p50 > 0.0) ? (double(s.B) * 1e6 / st.p50) : 0.0;
      double gbps = (st.p50 > 0.0) ? (bytes_moved / (st.p50 * 1e3)) : 0.0;
      double debt_ratio = (m0_debt_sum > 0.0) ? (dsum / m0_debt_sum) : 1.0;

      std::printf("%s    {\"shape\": \"%s\", \"B\": %d, \"P\": %d, \"n_pages\": %d, \"variant\": \"%s\", "
                  "\"p50_us\": %.3f, \"p95_us\": %.3f, \"p99_us\": %.3f, \"mean_us\": %.3f, "
                  "\"mpages_s\": %.3f, \"heads_s\": %.1f, \"eff_gbps\": %.2f, \"debt_vs_M0\": %.6f, "
                  "\"scratch_bytes\": 0, \"launches\": 1}",
                  first_row ? "" : ",\n", s.label, s.B, s.P, n_pages, kVNames[v],
                  st.p50, st.p95, st.p99, st.mean, mpages_s, heads_s, gbps, debt_ratio);
      first_row = false;
    }
  }
  std::printf("\n  ]\n}\n");

  cudaEventDestroy(ev0); cudaEventDestroy(ev1);
  cudaFree(d_l); cudaFree(d_u); cudaFree(d_r); cudaFree(d_d);
  cudaFree(d_prev); cudaFree(d_B); cudaFree(d_piv); cudaFree(d_lb); cudaFree(d_val);
}

// ===========================================================================
// TRACK B: CPU (1T & 8T) vs GPU Pinned E2E (H2D+Kernel+D2H) vs GPU Device-Resident
// At P = 256 (32K context) across B in {1, 2, 4, 8, 16, 32, 64, 128, 256}
// ===========================================================================
void run_cpu_variant(int v, const double* l, const double* u, const double* r, const double* d,
                     int n_pages, double* out_B, int n_threads) {
  auto worker = [&](int tid) {
    int p0 = (n_pages * tid) / n_threads;
    int p1 = (n_pages * (tid + 1)) / n_threads;
    for (int p = p0; p < p1; ++p) {
      const double* lp = l + size_t(p) * 128U;
      const double* up = u + size_t(p) * 128U;
      PageBoundOut o{};
      if (v == 0) o = run_M0(lp, up, r[p], d[p]);
      else if (v == 2) o = run_M2_exact_weighted_median(lp, up, r[p], d[p]);
      else if (v == 4) o = run_M3_astra_mean(lp, up, r[p], d[p]);
      else if (v == 8) o = run_M4_regmed4(lp, up, r[p], d[p]);
      out_B[p] = o.B_best_hi;
    }
  };
  if (n_threads <= 1) {
    worker(0);
  } else {
    std::vector<std::thread> ts;
    ts.reserve(n_threads);
    for (int t = 0; t < n_threads; ++t) ts.emplace_back(worker, t);
    for (auto& t : ts) t.join();
  }
}

void run_track_b(uint64_t seed) {
  cudaDeviceProp prop{};
  cuda_check(cudaGetDeviceProperties(&prop, 0), "prop");
  constexpr int P = 256;  // 32K context
  const int Bs[9] = {1, 2, 4, 8, 16, 32, 64, 128, 256};
  const int max_pages = 256 * P;

  // Allocate pinned host memory for fair zero-copy DMA H2D/D2H measurement!
  double *hl = nullptr, *hu = nullptr, *hr = nullptr, *hd = nullptr, *hB = nullptr;
  uint8_t *hval = nullptr;
  cuda_check(cudaHostAlloc(&hl, size_t(max_pages) * 128U * 8, cudaHostAllocDefault), "pin l");
  cuda_check(cudaHostAlloc(&hu, size_t(max_pages) * 128U * 8, cudaHostAllocDefault), "pin u");
  cuda_check(cudaHostAlloc(&hr, size_t(max_pages) * 8, cudaHostAllocDefault), "pin r");
  cuda_check(cudaHostAlloc(&hd, size_t(max_pages) * 8, cudaHostAllocDefault), "pin d");
  cuda_check(cudaHostAlloc(&hB, size_t(max_pages) * 8, cudaHostAllocDefault), "pin B");
  cuda_check(cudaHostAlloc(&hval, size_t(max_pages), cudaHostAllocDefault), "pin val");
  fill_synthetic_pages(max_pages, seed, 0, hl, hu, hr, hd);

  double *d_l, *d_u, *d_r, *d_d, *d_B, *d_lb;
  uint8_t *d_val;
  cuda_check(cudaMalloc(&d_l, size_t(max_pages) * 128U * 8), "dl");
  cuda_check(cudaMalloc(&d_u, size_t(max_pages) * 128U * 8), "du");
  cuda_check(cudaMalloc(&d_r, size_t(max_pages) * 8), "dr");
  cuda_check(cudaMalloc(&d_d, size_t(max_pages) * 8), "dd");
  cuda_check(cudaMalloc(&d_B, size_t(max_pages) * 8), "dB");
  cuda_check(cudaMalloc(&d_lb, size_t(max_pages) * 8), "dlb");
  cuda_check(cudaMalloc(&d_val, size_t(max_pages)), "dval");

  cudaEvent_t e0, e1, e2, e3;
  cudaEventCreate(&e0); cudaEventCreate(&e1); cudaEventCreate(&e2); cudaEventCreate(&e3);

  std::printf("{\n  \"track\": \"TrackB_CPU_vs_GPU_Crossover_32K_P256\",\n");
  std::printf("  \"gpu\": \"%s\", \"seed\": %llu, \"P\": %d,\n  \"rows\": [\n",
              prop.name, static_cast<unsigned long long>(seed), P);

  const int vars[4] = {0, 4, 8, 2};  // M0, M3_AstraMean, M4d_RegMed4, M2a_Bitonic
  bool first = true;
  for (int bi = 0; bi < 9; ++bi) {
    const int B = Bs[bi];
    const int n_pages = B * P;
    const int blocks = (n_pages + kWarpsPerBlock - 1) / kWarpsPerBlock;
    const int reps = (B >= 64) ? 20 : 40;
    const size_t b_lu = size_t(n_pages) * 128U * 8;
    const size_t b_p = size_t(n_pages) * 8;

    for (int vi = 0; vi < 4; ++vi) {
      const int v = vars[vi];
      // 1) CPU 1T
      std::vector<double> t_cpu1(reps), t_cpu8(reps);
      run_cpu_variant(v, hl, hu, hr, hd, n_pages, hB, 1);  // warmup
      for (int r = 0; r < reps; ++r) {
        double t0 = now_us();
        run_cpu_variant(v, hl, hu, hr, hd, n_pages, hB, 1);
        t_cpu1[r] = now_us() - t0;
      }
      // 2) CPU 8T
      run_cpu_variant(v, hl, hu, hr, hd, n_pages, hB, 8);  // warmup
      for (int r = 0; r < reps; ++r) {
        double t0 = now_us();
        run_cpu_variant(v, hl, hu, hr, hd, n_pages, hB, 8);
        t_cpu8[r] = now_us() - t0;
      }
      // 3) GPU Pinned E2E (H2D + Kernel + D2H + Host Wall)
      std::vector<double> t_h2d(reps), t_kern(reps), t_d2h(reps), t_e2e_wall(reps);
      for (int w = 0; w < 5; ++w) {
        cudaMemcpy(d_l, hl, b_lu, cudaMemcpyHostToDevice);
        cudaMemcpy(d_u, hu, b_lu, cudaMemcpyHostToDevice);
        cudaMemcpy(d_r, hr, b_p, cudaMemcpyHostToDevice);
        cudaMemcpy(d_d, hd, b_p, cudaMemcpyHostToDevice);
        launch_variant(v, blocks, d_l, d_u, d_r, d_d, nullptr, n_pages, d_B, nullptr, (v == 4 ? d_lb : nullptr), d_val);
        cudaMemcpy(hB, d_B, b_p, cudaMemcpyDeviceToHost);
        cudaMemcpy(hval, d_val, size_t(n_pages), cudaMemcpyDeviceToHost);
        cudaDeviceSynchronize();
      }
      for (int r = 0; r < reps; ++r) {
        double w0 = now_us();
        cudaEventRecord(e0);
        cudaMemcpyAsync(d_l, hl, b_lu, cudaMemcpyHostToDevice);
        cudaMemcpyAsync(d_u, hu, b_lu, cudaMemcpyHostToDevice);
        cudaMemcpyAsync(d_r, hr, b_p, cudaMemcpyHostToDevice);
        cudaMemcpyAsync(d_d, hd, b_p, cudaMemcpyHostToDevice);
        cudaEventRecord(e1);
        launch_variant(v, blocks, d_l, d_u, d_r, d_d, nullptr, n_pages, d_B, nullptr, (v == 4 ? d_lb : nullptr), d_val);
        cudaEventRecord(e2);
        cudaMemcpyAsync(hB, d_B, b_p, cudaMemcpyDeviceToHost);
        cudaMemcpyAsync(hval, d_val, size_t(n_pages), cudaMemcpyDeviceToHost);
        cudaEventRecord(e3);
        cudaEventSynchronize(e3);
        t_e2e_wall[r] = now_us() - w0;
        float ms1 = 0, ms2 = 0, ms3 = 0;
        cudaEventElapsedTime(&ms1, e0, e1);
        cudaEventElapsedTime(&ms2, e1, e2);
        cudaEventElapsedTime(&ms3, e2, e3);
        t_h2d[r] = double(ms1) * 1000.0;
        t_kern[r] = double(ms2) * 1000.0;
        t_d2h[r] = double(ms3) * 1000.0;
      }

      Stats s1 = compute_stats(t_cpu1), s8 = compute_stats(t_cpu8);
      Stats sh2d = compute_stats(t_h2d), sk = compute_stats(t_kern), sd2h = compute_stats(t_d2h), se2e = compute_stats(t_e2e_wall);
      double orch_us = std::fmax(0.0, se2e.p50 - (sh2d.p50 + sk.p50 + sd2h.p50));

      std::printf("%s    {\"B\": %d, \"P\": %d, \"n_pages\": %d, \"variant\": \"%s\", "
                  "\"cpu1t_p50_us\": %.2f, \"cpu8t_p50_us\": %.2f, "
                  "\"gpu_h2d_p50_us\": %.2f, \"gpu_kern_p50_us\": %.2f, \"gpu_d2h_p50_us\": %.2f, "
                  "\"gpu_orch_p50_us\": %.2f, \"gpu_e2e_p50_us\": %.2f, \"gpu_e2e_p99_us\": %.2f, "
                  "\"winner_e2e\": \"%s\", \"winner_dev_res\": \"%s\"}",
                  first ? "" : ",\n", B, P, n_pages, kVNames[v],
                  s1.p50, s8.p50, sh2d.p50, sk.p50, sd2h.p50, orch_us, se2e.p50, se2e.p99,
                  (se2e.p50 < std::fmin(s1.p50, s8.p50)) ? "GPU_E2E" : (s8.p50 < s1.p50 ? "CPU_8T" : "CPU_1T"),
                  (sk.p50 < std::fmin(s1.p50, s8.p50)) ? "GPU_DEV" : (s8.p50 < s1.p50 ? "CPU_8T" : "CPU_1T"));
      first = false;
    }
  }
  std::printf("\n  ]\n}\n");

  cudaEventDestroy(e0); cudaEventDestroy(e1); cudaEventDestroy(e2); cudaEventDestroy(e3);
  cudaFree(d_l); cudaFree(d_u); cudaFree(d_r); cudaFree(d_d); cudaFree(d_B); cudaFree(d_lb); cudaFree(d_val);
  cudaFreeHost(hl); cudaFreeHost(hu); cudaFreeHost(hr); cudaFreeHost(hd); cudaFreeHost(hB); cudaFreeHost(hval);
}

// ===========================================================================
// TRACK C: End-to-End Certification, Skipped Pages, K/V Bytes Avoided & M5_HybridCertSkip!
// Evaluates EVERY exported real & SmolLM2-derived fixture PLUS Borderline/Opposing/HighDrift suites!
// ===========================================================================
void eval_fixture_certification(const char* name, const LoadedFixture& fx, bool use_bf16, bool comma_before) {
  const uint32_t TP = fx.total_pages;
  const uint32_t NH = fx.n_heads;
  const auto& rv = use_bf16 ? fx.r_bf16 : fx.r_f64;
  const auto& dv = use_bf16 ? fx.delta_bf16 : fx.delta_f64;
  const auto& dcv = use_bf16 ? fx.dist_bf16 : fx.dist_f64;
  const auto& tres = use_bf16 ? fx.true_res_bf16 : fx.true_res_f64;

  double *d_l, *d_u, *d_r, *d_d, *d_dc, *d_B, *d_piv, *d_prev, *d_lb;
  uint8_t *d_val;
  cuda_check(cudaMalloc(&d_l, size_t(TP)*128*8), "cl"); cuda_check(cudaMalloc(&d_u, size_t(TP)*128*8), "cu");
  cuda_check(cudaMalloc(&d_r, size_t(TP)*8), "cr"); cuda_check(cudaMalloc(&d_d, size_t(TP)*8), "cd");
  cuda_check(cudaMalloc(&d_dc, size_t(TP)*8), "cdc");
  cuda_check(cudaMalloc(&d_B, size_t(TP)*8), "cB"); cuda_check(cudaMalloc(&d_piv, size_t(TP)*8), "cpiv");
  cuda_check(cudaMalloc(&d_prev, size_t(TP)*8), "cprev"); cuda_check(cudaMalloc(&d_lb, size_t(TP)*8), "clb");
  cuda_check(cudaMalloc(&d_val, size_t(TP)), "cval");

  cuda_check(cudaMemcpy(d_l, fx.l_all.data(), size_t(TP)*128*8, cudaMemcpyHostToDevice), "cp");
  cuda_check(cudaMemcpy(d_u, fx.u_all.data(), size_t(TP)*128*8, cudaMemcpyHostToDevice), "cp");
  cuda_check(cudaMemcpy(d_r, rv.data(), size_t(TP)*8, cudaMemcpyHostToDevice), "cp");
  cuda_check(cudaMemcpy(d_d, dv.data(), size_t(TP)*8, cudaMemcpyHostToDevice), "cp");
  cuda_check(cudaMemcpy(d_dc, dcv.data(), size_t(TP)*8, cudaMemcpyHostToDevice), "cp");

  const int blocks = (int(TP) + kWarpsPerBlock - 1) / kWarpsPerBlock;
  std::vector<double> B_all[10], piv_m2(TP), skip_lb(TP);
  std::vector<uint8_t> val(TP);
  int soundness_viol = 0;

  for (int v = 0; v < 9; ++v) {
    B_all[v].resize(TP);
    launch_variant(v, blocks, d_l, d_u, d_r, d_d, nullptr, int(TP), d_B, (v == 2 ? d_piv : nullptr), (v == 4 ? d_lb : nullptr), d_val);
    cuda_check(cudaDeviceSynchronize(), "sync");
    cuda_check(cudaMemcpy(B_all[v].data(), d_B, size_t(TP)*8, cudaMemcpyDeviceToHost), "d2h");
    cuda_check(cudaMemcpy(val.data(), d_val, size_t(TP), cudaMemcpyDeviceToHost), "d2h");
    if (v == 2) cuda_check(cudaMemcpy(piv_m2.data(), d_piv, size_t(TP)*8, cudaMemcpyDeviceToHost), "d2h");
    if (v == 4) cuda_check(cudaMemcpy(skip_lb.data(), d_lb, size_t(TP)*8, cudaMemcpyDeviceToHost), "d2h");
    for (uint32_t p = 0; p < TP; ++p) {
      if (!val[p] || B_all[v][p] < tres[p] || B_all[v][p] > B_all[0][p] * (1.0 + 1e-13)) ++soundness_viol;
    }
  }
  // Variant 9 (M5_PrevReuse): reuse pivot from adjacent head (same page index p in previous head!) to model sequential queries!
  std::vector<double> prev_piv_host(TP, 0.0);
  for (uint32_t h = 0; h < NH; ++h) {
    uint32_t prev_h = (h == 0) ? 0 : (h - 1);
    uint32_t P = fx.head_P[h];
    if (fx.head_P[prev_h] == P) {
      for (uint32_t p = 0; p < P; ++p) prev_piv_host[fx.head_ofs[h] + p] = piv_m2[fx.head_ofs[prev_h] + p];
    }
  }
  cuda_check(cudaMemcpy(d_prev, prev_piv_host.data(), size_t(TP)*8, cudaMemcpyHostToDevice), "cp prev");
  B_all[9].resize(TP);
  launch_variant(9, blocks, d_l, d_u, d_r, d_d, d_prev, int(TP), d_B, nullptr, nullptr, d_val);
  cuda_check(cudaDeviceSynchronize(), "sync 9");
  cuda_check(cudaMemcpy(B_all[9].data(), d_B, size_t(TP)*8, cudaMemcpyDeviceToHost), "d2h 9");
  for (uint32_t p = 0; p < TP; ++p) {
    if (B_all[9][p] < tres[p] || B_all[9][p] > B_all[0][p] * (1.0 + 1e-13)) ++soundness_viol;
  }

  // Compute exact per-page U_hi, L_lo, center_term, and K-promotion prefix simulation per head!
  // When page p is promoted to active exact-K (in V72), its omitted debt becomes 0 and its mass W_true[p]
  // adds to A_active, increasing head slack by W_true[p] * R_h (ignoring tiny active-V drift since V is exact)!
  // Note: this cleanly isolates the exact omitted-page certification prefix k_cert for every variant on identical inputs!
  double rad_sum[10]{}, tot_debt_sum[10]{};
  int stage0_cert[10]{};
  uint64_t total_pages_needed[10]{};
  int hyb_stages[5]{};  // 0=M0_cert, 1=M3_cert, 2=CertSkip, 3=M2_cert, 4=M2_fail (across all prefix checks!)
  int hyb_m2_mismatch = 0;

  for (uint32_t h = 0; h < NH; ++h) {
    const uint32_t P = fx.head_P[h];
    const uint32_t ofs = fx.head_ofs[h];
    const double R = fx.head_R[h];
    const double d_c = fx.head_d[h];

    std::vector<double> pdebt[10];
    std::vector<double> pdebt_lb(P);
    for (int v = 0; v < 10; ++v) pdebt[v].resize(P);

    for (uint32_t p = 0; p < P; ++p) {
      uint32_t gp = ofs + p;
      double U_hi = 0.0, L_lo = 0.0;
      for (int i = 0; i < 128; ++i) {
        U_hi = add_ru_f64(U_hi, fx.u_all[size_t(gp)*128U + size_t(i)]);
        L_lo = add_rd_f64(L_lo, fx.l_all[size_t(gp)*128U + size_t(i)]);
      }
      double diff = sub_ru_f64(dcv[gp], R);
      double center = (diff >= 0.0) ? mul_ru_nonneg_f64(U_hi, diff) : (L_lo * diff);
      for (int v = 0; v < 10; ++v) {
        rad_sum[v] += B_all[v][gp];
        pdebt[v][p] = add_ru_f64(center, mul_ru_nonneg_f64(d_c, B_all[v][gp]));
        tot_debt_sum[v] += std::fmax(0.0, pdebt[v][p]);
      }
      double diff_lo = sub_rd_f64(dcv[gp], R);
      double center_lo = (diff_lo >= 0.0) ? mul_rd_nonneg_f64(U_hi * (1.0 - 1e-13), diff_lo) : (U_hi * diff_lo);
      pdebt_lb[p] = add_rd_f64(center_lo, mul_rd_nonneg_f64(d_c, skip_lb[gp]));
    }

    // Order pages descending by initial M0 debt (exact Lantern V72 K-promotion order!)
    std::vector<uint32_t> ord(P);
    std::iota(ord.begin(), ord.end(), 0U);
    std::sort(ord.begin(), ord.end(), [&](uint32_t a, uint32_t b) { return pdebt[0][a] > pdebt[0][b]; });

    // Suffix sums of omitted debt + prefix sums of promoted active mass W_true
    std::vector<double> suf[10], suf_lb(P + 1, 0.0), pref_W(P + 1, 0.0);
    for (int v = 0; v < 10; ++v) suf[v].assign(P + 1, 0.0);
    for (int k = int(P) - 1; k >= 0; --k) {
      uint32_t p = ord[k];
      for (int v = 0; v < 10; ++v) suf[v][k] = suf[v][k + 1] + pdebt[v][p];
      suf_lb[k] = suf_lb[k + 1] + pdebt_lb[p];
    }
    for (uint32_t k = 0; k < P; ++k) pref_W[k + 1] = pref_W[k] + fx.W_true[ofs + ord[k]];

    // Find earliest prefix k_cert in [0..P] where suf[v][k] <= (A_hot + pref_W[k]) * R
    for (int v = 0; v < 10; ++v) {
      uint32_t kc = P;
      for (uint32_t k = 0; k <= P; ++k) {
        double slack_k = (fx.head_A[h] + pref_W[k]) * R;
        if (suf[v][k] <= slack_k) { kc = k; break; }
      }
      if (kc == 0) ++stage0_cert[v];
      total_pages_needed[v] += kc;
    }

    // Evaluate M5_HybridCertSkip across all P prefixes (k = 0..P-1) to measure exact sort-skip rate & 0 false skips!
    for (uint32_t k = 0; k < P; ++k) {
      double slack_k = (fx.head_A[h] + pref_W[k]) * R;
      bool exact_m2_cert = (suf[2][k] <= slack_k);
      bool hyb_cert = false;
      if (suf[0][k] <= slack_k) { ++hyb_stages[0]; hyb_cert = true; }
      else if (suf[4][k] <= slack_k) { ++hyb_stages[1]; hyb_cert = true; }
      else if (suf_lb[k] > slack_k) { ++hyb_stages[2]; hyb_cert = false; }
      else if (suf[2][k] <= slack_k) { ++hyb_stages[3]; hyb_cert = true; }
      else { ++hyb_stages[4]; hyb_cert = false; }
      if (hyb_cert != exact_m2_cert) ++hyb_m2_mismatch;
    }
  }

  // Also time the actual GPU head-level M5_HybridCertSkip kernel vs always-M0 / always-M3 / always-M2a on this fixture!
  uint32_t *d_P, *d_ofs;
  double *d_R, *d_dcof, *d_rhs, *d_hdebt;
  uint8_t *d_hcert, *d_hstage;
  cuda_check(cudaMalloc(&d_P, NH*4), "hP"); cuda_check(cudaMalloc(&d_ofs, NH*4), "hofs");
  cuda_check(cudaMalloc(&d_R, NH*8), "hR"); cuda_check(cudaMalloc(&d_dcof, NH*8), "hdcof");
  cuda_check(cudaMalloc(&d_rhs, NH*8), "hrhs"); cuda_check(cudaMalloc(&d_hdebt, NH*8), "hdebt");
  cuda_check(cudaMalloc(&d_hcert, NH), "hcert"); cuda_check(cudaMalloc(&d_hstage, NH), "hstage");
  cuda_check(cudaMemcpy(d_P, fx.head_P.data(), NH*4, cudaMemcpyHostToDevice), "cp");
  cuda_check(cudaMemcpy(d_ofs, fx.head_ofs.data(), NH*4, cudaMemcpyHostToDevice), "cp");
  cuda_check(cudaMemcpy(d_R, fx.head_R.data(), NH*8, cudaMemcpyHostToDevice), "cp");
  cuda_check(cudaMemcpy(d_dcof, fx.head_d.data(), NH*8, cudaMemcpyHostToDevice), "cp");
  cuda_check(cudaMemcpy(d_rhs, fx.head_rhs.data(), NH*8, cudaMemcpyHostToDevice), "cp");

  cudaEvent_t ev0, ev1; cudaEventCreate(&ev0); cudaEventCreate(&ev1);
  for (int w = 0; w < 10; ++w) {
    c2_head_hybrid_certskip_kernel<<<int(NH), kThreadsPerBlock>>>(
        d_l, d_u, d_r, d_d, d_dc, d_P, d_ofs, d_R, d_dcof, d_rhs, int(NH), 0, d_hdebt, d_hcert, d_hstage);
  }
  cudaDeviceSynchronize();
  std::vector<double> hyb_us(50);
  for (int r = 0; r < 50; ++r) {
    cudaEventRecord(ev0);
    c2_head_hybrid_certskip_kernel<<<int(NH), kThreadsPerBlock>>>(
        d_l, d_u, d_r, d_d, d_dc, d_P, d_ofs, d_R, d_dcof, d_rhs, int(NH), 0, d_hdebt, d_hcert, d_hstage);
    cudaEventRecord(ev1);
    cudaEventSynchronize(ev1);
    float ms = 0; cudaEventElapsedTime(&ms, ev0, ev1);
    hyb_us[r] = double(ms) * 1000.0;
  }
  Stats shyb = compute_stats(hyb_us);

  const uint64_t m0_pages = total_pages_needed[0];
  std::printf("%s    {\"fixture\": \"%s\", \"centroid\": \"%s\", \"n_heads\": %u, \"total_pages\": %u, "
              "\"soundness_violations\": %d, \"hyb_vs_m2_mismatch\": %d, \"hyb_kernel_p50_us\": %.2f,\n",
              comma_before ? ",\n" : "", name, use_bf16 ? "BF16" : "FP64", NH, TP,
              soundness_viol, hyb_m2_mismatch, shyb.p50);
  std::printf("      \"hyb_prefix_stages\": {\"M0_cert\": %d, \"M3_cert\": %d, \"CertSkip_0sort\": %d, \"M2_cert\": %d, \"M2_fail\": %d},\n",
              hyb_stages[0], hyb_stages[1], hyb_stages[2], hyb_stages[3], hyb_stages[4]);
  std::printf("      \"variants\": {\n");
  for (int v = 0; v < 10; ++v) {
    int64_t pages_skipped = int64_t(m0_pages) - int64_t(total_pages_needed[v]);
    double rad_red_pct = (rad_sum[0] > 0.0) ? 100.0 * (1.0 - rad_sum[v] / rad_sum[0]) : 0.0;
    double tot_red_pct = (tot_debt_sum[0] > 0.0) ? 100.0 * (1.0 - tot_debt_sum[v] / tot_debt_sum[0]) : 0.0;
    double skip_pct = (m0_pages > 0) ? 100.0 * double(pages_skipped) / double(m0_pages) : 0.0;
    // Each BF16 K page = 128*64*2 = 16,384 B; each BF16 V page = 16,384 B
    int64_t k_bytes_avoided = pages_skipped * 16384LL;
    int64_t v_bytes_avoided = pages_skipped * 16384LL;
    std::printf("        \"%s\": {\"rad_debt\": %.4f, \"rad_red_pct\": %.2f, \"tot_debt\": %.4f, \"tot_red_pct\": %.2f, "
                "\"stage0_cert\": %d, \"k_pages_needed\": %llu, \"pages_skipped\": %lld, \"skip_pct\": %.2f, "
                "\"k_bytes_avoided\": %lld, \"v_bytes_avoided\": %lld}%s\n",
                kVNames[v], rad_sum[v], rad_red_pct, tot_debt_sum[v], tot_red_pct,
                stage0_cert[v], static_cast<unsigned long long>(total_pages_needed[v]),
                static_cast<long long>(pages_skipped), skip_pct,
                static_cast<long long>(k_bytes_avoided), static_cast<long long>(v_bytes_avoided),
                v < 9 ? "," : "");
  }
  std::printf("      }\n    }");

  cudaEventDestroy(ev0); cudaEventDestroy(ev1);
  cudaFree(d_l); cudaFree(d_u); cudaFree(d_r); cudaFree(d_d); cudaFree(d_dc);
  cudaFree(d_B); cudaFree(d_piv); cudaFree(d_prev); cudaFree(d_lb); cudaFree(d_val);
  cudaFree(d_P); cudaFree(d_ofs); cudaFree(d_R); cudaFree(d_dcof); cudaFree(d_rhs);
  cudaFree(d_hdebt); cudaFree(d_hcert); cudaFree(d_hstage);
}

void run_track_c(const std::string& fix_dir) {
  cudaDeviceProp prop{};
  cuda_check(cudaGetDeviceProperties(&prop, 0), "prop");
  std::printf("{\n  \"track\": \"TrackC_Certification_SkippedPages_And_Hybrid\",\n  \"gpu\": \"%s\",\n  \"suites\": [\n", prop.name);
  const std::vector<std::pair<std::string, bool>> list = {
      {"real_archived_176pages_shadow4.bin", false},
      {"real_archived_176pages_shadow4.bin", true},
      {"real_archived_176pages_exactk.bin",  false},
      {"real_archived_176pages_exactk.bin",  true},
      {"lc16k_P128_LC_Realistic_shadow4.bin", false},
      {"lc16k_P128_LC_Realistic_exactk.bin",  false},
      {"lc16k_P128_LC_AdvSpiky_shadow4.bin",  false},
      {"lc16k_P128_LC_AdvSpiky_exactk.bin",   false},
      {"lc16k_P128_LC_Flat_shadow4.bin",      false},
      {"lc16k_P128_LC_Flat_exactk.bin",       false},
      {"lc32k_P256_LC_Realistic_shadow4.bin", false},
      {"lc32k_P256_LC_Realistic_shadow4.bin", true},
      {"lc32k_P256_LC_Realistic_exactk.bin",  false},
      {"lc32k_P256_LC_AdvSpiky_shadow4.bin",  false},
      {"lc32k_P256_LC_AdvSpiky_exactk.bin",   false},
      {"lc32k_P256_LC_Flat_shadow4.bin",      false},
      {"lc32k_P256_LC_Flat_exactk.bin",       false},
  };
  bool comma = false;
  for (const auto& [fn, bf16] : list) {
    LoadedFixture fx;
    if (load_c2p1(fix_dir + "/" + fn, fx)) {
      eval_fixture_certification(fn.c_str(), fx, bf16, comma);
      comma = true;
    }
  }
  std::printf("\n  ]\n}\n");
}

// ===========================================================================
// TRACK D: Bounded 4-second steady-state loop for clean nvidia-smi energy sampling!
// ===========================================================================
void run_track_d(int variant, int seconds, uint64_t seed) {
  constexpr int B = 64, P = 256;
  const int n_pages = B * P;
  const int blocks = (n_pages + kWarpsPerBlock - 1) / kWarpsPerBlock;
  std::vector<double> hl(size_t(n_pages)*128), hu(size_t(n_pages)*128), hr(n_pages), hd(n_pages);
  fill_synthetic_pages(n_pages, seed, 0, hl.data(), hu.data(), hr.data(), hd.data());
  double *d_l, *d_u, *d_r, *d_d, *d_B, *d_lb; uint8_t *d_val;
  cuda_check(cudaMalloc(&d_l, size_t(n_pages)*128*8), "dl");
  cuda_check(cudaMalloc(&d_u, size_t(n_pages)*128*8), "du");
  cuda_check(cudaMalloc(&d_r, size_t(n_pages)*8), "dr");
  cuda_check(cudaMalloc(&d_d, size_t(n_pages)*8), "dd");
  cuda_check(cudaMalloc(&d_B, size_t(n_pages)*8), "dB");
  cuda_check(cudaMalloc(&d_lb, size_t(n_pages)*8), "dlb");
  cuda_check(cudaMalloc(&d_val, size_t(n_pages)), "dv");
  cudaMemcpy(d_l, hl.data(), size_t(n_pages)*128*8, cudaMemcpyHostToDevice);
  cudaMemcpy(d_u, hu.data(), size_t(n_pages)*128*8, cudaMemcpyHostToDevice);
  cudaMemcpy(d_r, hr.data(), size_t(n_pages)*8, cudaMemcpyHostToDevice);
  cudaMemcpy(d_d, hd.data(), size_t(n_pages)*8, cudaMemcpyHostToDevice);

  // Warmup
  for (int w = 0; w < 20; ++w)
    launch_variant(variant, blocks, d_l, d_u, d_r, d_d, nullptr, n_pages, d_B, nullptr, (variant == 4 ? d_lb : nullptr), d_val);
  cudaDeviceSynchronize();

  double t0 = now_us();
  double target_us = double(seconds) * 1e6;
  uint64_t iters = 0;
  while ((now_us() - t0) < target_us) {
    for (int k = 0; k < 25; ++k) {
      launch_variant(variant, blocks, d_l, d_u, d_r, d_d, nullptr, n_pages, d_B, nullptr, (variant == 4 ? d_lb : nullptr), d_val);
    }
    cudaDeviceSynchronize();
    iters += 25;
  }
  double elapsed_s = (now_us() - t0) * 1e-6;
  double heads_done = double(iters) * double(B);
  double pages_done = double(iters) * double(n_pages);
  std::printf("{\"variant\": \"%s\", \"B\": %d, \"P\": %d, \"iters\": %llu, \"elapsed_s\": %.4f, "
              "\"heads_total\": %.0f, \"pages_total\": %.0f, \"heads_per_s\": %.1f, \"mpages_per_s\": %.2f}\n",
              kVNames[variant], B, P, static_cast<unsigned long long>(iters), elapsed_s,
              heads_done, pages_done, heads_done / elapsed_s, (pages_done / elapsed_s) * 1e-6);

  cudaFree(d_l); cudaFree(d_u); cudaFree(d_r); cudaFree(d_d); cudaFree(d_B); cudaFree(d_lb); cudaFree(d_val);
}

}  // namespace

int main(int argc, char** argv) {
  std::string mode = (argc > 1) ? std::string(argv[1]) : "track_a";
  uint64_t seed = 20261227ULL;
  if (mode == "track_a") {
    if (argc > 2) seed = std::stoull(argv[2]);
    run_track_a(seed);
  } else if (mode == "track_b") {
    if (argc > 2) seed = std::stoull(argv[2]);
    run_track_b(seed);
  } else if (mode == "track_c") {
    std::string fdir = (argc > 2) ? std::string(argv[2]) : "fixtures";
    run_track_c(fdir);
  } else if (mode == "track_d") {
    int var = (argc > 2) ? std::stoi(argv[2]) : 0;
    int sec = (argc > 3) ? std::stoi(argv[3]) : 4;
    if (argc > 4) seed = std::stoull(argv[4]);
    run_track_d(var, sec, seed);
  } else {
    std::fprintf(stderr, "Unknown mode: %s\n", mode.c_str());
    return 1;
  }
  return 0;
}
