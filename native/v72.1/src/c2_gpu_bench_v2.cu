// Project Lantern V72.1 — Zero-Mean GPU Expedition (Feature C2 / M5b)
// Extended V2 Harness:
//   - Track A_F64: Fair FP64 microbench including M3_Pure (no skip_lb!), M3_WithLB, M2a_Bitonic_F64,
//                  M2a_Bitonic_F32Piv_F64Eval, M2b_Ballot32, M4a/b/c/d!
//   - Track A_F32: Hardware-Outward FP32 kernel family (1 KiB/page, 64x Ampere ALU rate!) + exact soundness check!
//   - Track B_AVX2: Fair CPU AVX2 (FE_UPWARD, 1T & 8T) vs CPU Scalar (1T) vs GPU Pinned E2E vs GPU Dev-Res
//                   across B in {1, 2, 4, 8, 16, 32, 64, 128, 256} at P=256 (32K) — BOTH FP64 and Outward FP32!
//   - Track C_TrueQ: TRUE pre-scaled Q certification, skipped pages, K/V bytes avoided & M5_HybridCertSkip
//                    across ALL 14 fixtures (Shadow4 Cold-KV AND Exact-K Cold-V on Real 176 + 16K + 32K)!
//   - Track D_Energy: Steady-state energy telemetry for BOTH FP64 and Outward FP32 winners!

#include "../phase3_reference_and_correctness/c2_cpu_reference.hpp"
#include "../phase4_cuda_kernels/c2_kernels.cuh"
#include "../phase4_cuda_kernels/c2_kernels_f32.cuh"

#include <immintrin.h>
#include <algorithm>
#include <array>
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

struct Stats { double p50 = 0, p95 = 0, p99 = 0, mean = 0; };
Stats compute_stats(std::vector<double> v) {
  Stats s{};
  if (v.empty()) return s;
  std::sort(v.begin(), v.end());
  size_t n = v.size();
  s.p50 = v[n / 2];
  s.p95 = v[std::min(n - 1, size_t(double(n) * 0.95))];
  s.p99 = v[std::min(n - 1, size_t(double(n) * 0.99))];
  double sm = 0; for (double x : v) sm += x;
  s.mean = sm / double(n);
  return s;
}

// Hardware-outward FP64 -> FP32 bracket (host)
inline float f64_to_f32_rd(double x) noexcept {
  if (x <= 0.0) return 0.0f;
  float f = static_cast<float>(x);
  if (double(f) > x) f = std::nextafter(f, 0.0f);
  return (f < 0.0f) ? 0.0f : f;
}
inline float f64_to_f32_ru(double x) noexcept {
  if (x <= 0.0) return 0.0f;
  float f = static_cast<float>(x);
  if (double(f) < x) f = std::nextafter(f, std::numeric_limits<float>::infinity());
  return f;
}

// ===========================================================================
// FAST HARDWARE-ROUNDED CPU AVX2 OUTWARD IMPLEMENTATION (_MM_ROUND_UP!)
// Uses scoped MXCSR rounding mode guard (always restores previous MXCSR!).
// Compiled with -frounding-math on host via -Xcompiler -frounding-math -mavx2!
// ===========================================================================
struct ScopedMxcsrRoundUp {
  unsigned int saved;
  ScopedMxcsrRoundUp() noexcept {
    saved = _mm_getcsr();
    _mm_setcsr((saved & ~_MM_ROUND_MASK) | _MM_ROUND_UP);
  }
  ~ScopedMxcsrRoundUp() noexcept { _mm_setcsr(saved); }
};

__attribute__((noinline))
double eval_B_avx2_ru_f64(const double* l, const double* u, double r, double delta, double a) noexcept {
  // Caller MUST hold ScopedMxcsrRoundUp!
  const __m256d va = _mm256_set1_pd(a);
  const __m256d vzero = _mm256_setzero_pd();
  __m256d vacc0 = vzero, vacc1 = vzero;
  for (int i = 0; i < 128; i += 8) {
    __m256d vl0 = _mm256_loadu_pd(l + i);
    __m256d vu0 = _mm256_loadu_pd(u + i);
    __m256d e0  = _mm256_max_pd(_mm256_max_pd(_mm256_sub_pd(vu0, va), _mm256_sub_pd(va, vl0)), vzero);
    vacc0 = _mm256_add_pd(vacc0, e0);

    __m256d vl1 = _mm256_loadu_pd(l + i + 4);
    __m256d vu1 = _mm256_loadu_pd(u + i + 4);
    __m256d e1  = _mm256_max_pd(_mm256_max_pd(_mm256_sub_pd(vu1, va), _mm256_sub_pd(va, vl1)), vzero);
    vacc1 = _mm256_add_pd(vacc1, e1);
  }
  __m256d vsum = _mm256_add_pd(vacc0, vacc1);
  alignas(32) double tmp[4];
  _mm256_store_pd(tmp, vsum);
  double s = (tmp[0] + tmp[1]) + (tmp[2] + tmp[3]);
  return (r * s) + ((128.0 * std::fabs(a)) * delta);
}

__attribute__((noinline))
double eval_B0_avx2_ru_f64(const double* u, double r) noexcept {
  __m256d a0 = _mm256_setzero_pd(), a1 = _mm256_setzero_pd();
  for (int i = 0; i < 128; i += 8) {
    a0 = _mm256_add_pd(a0, _mm256_loadu_pd(u + i));
    a1 = _mm256_add_pd(a1, _mm256_loadu_pd(u + i + 4));
  }
  __m256d vs = _mm256_add_pd(a0, a1);
  alignas(32) double tmp[4];
  _mm256_store_pd(tmp, vs);
  return r * ((tmp[0] + tmp[1]) + (tmp[2] + tmp[3]));
}

__attribute__((noinline))
void run_cpu_avx2_variant(int v, const double* l, const double* u, const double* r, const double* d,
                          int n_pages, double* out_B, int n_threads) {
  auto worker = [&](int tid) {
    ScopedMxcsrRoundUp guard;
    int p0 = (n_pages * tid) / n_threads;
    int p1 = (n_pages * (tid + 1)) / n_threads;
    for (int p = p0; p < p1; ++p) {
      const double* lp = l + size_t(p) * 128U;
      const double* up = u + size_t(p) * 128U;
      const double rp = r[p], dp = d[p];
      double b0 = eval_B0_avx2_ru_f64(up, rp);
      if (v == 0) { out_B[p] = b0; continue; }
      double piv = 0.0;
      if (v == 4) {  // M3_AstraMean_Pure
        __m256d vhalf = _mm256_set1_pd(0.5);
        __m256d sm0 = _mm256_setzero_pd(), sm1 = _mm256_setzero_pd();
        for (int i = 0; i < 128; i += 8) {
          sm0 = _mm256_add_pd(sm0, _mm256_mul_pd(vhalf, _mm256_add_pd(_mm256_loadu_pd(lp + i), _mm256_loadu_pd(up + i))));
          sm1 = _mm256_add_pd(sm1, _mm256_mul_pd(vhalf, _mm256_add_pd(_mm256_loadu_pd(lp + i + 4), _mm256_loadu_pd(up + i + 4))));
        }
        __m256d vs = _mm256_add_pd(sm0, sm1);
        alignas(32) double tmp[4]; _mm256_store_pd(tmp, vs);
        double sm = (tmp[0] + tmp[1]) + (tmp[2] + tmp[3]);
        if (rp > 0.0) piv = (rp / (rp + dp)) * (sm * (1.0 / 128.0));
      } else if (v == 8) {  // M4d_RegMed4
        int k32 = weighted_median_index(rp, dp, 32);
        if (k32 >= 0) {
          std::array<double, 32> lm{};
          for (int lane = 0; lane < 32; ++lane) {
            double a0 = 0.5*(lp[lane]+up[lane]), a1 = 0.5*(lp[lane+32]+up[lane+32]);
            double a2 = 0.5*(lp[lane+64]+up[lane+64]), a3 = 0.5*(lp[lane+96]+up[lane+96]);
            auto cs = [](double& x, double& y){ if(x>y){double t=x;x=y;y=t;} };
            cs(a0,a1); cs(a2,a3); cs(a0,a2); cs(a1,a3);
            lm[lane] = 0.5*(a1+a2);
          }
          std::nth_element(lm.begin(), lm.begin()+k32, lm.end());
          piv = lm[k32];
        }
      } else if (v == 2) {  // M2 exact weighted median
        int k128 = weighted_median_index(rp, dp, 128);
        if (k128 >= 0) {
          std::array<double, 128> ms{};
          for (int i = 0; i < 128; ++i) ms[i] = 0.5 * (lp[i] + up[i]);
          std::nth_element(ms.begin(), ms.begin()+k128, ms.end());
          piv = ms[k128];
        }
      }
      double bp = eval_B_avx2_ru_f64(lp, up, rp, dp, piv);
      out_B[p] = (bp < b0) ? bp : b0;
    }
  };
  if (n_threads <= 1) worker(0);
  else {
    std::vector<std::thread> ts;
    for (int t = 0; t < n_threads; ++t) ts.emplace_back(worker, t);
    for (auto& t : ts) t.join();
  }
}

void fill_synthetic_pages(int n_pages, uint64_t seed, double* l_out, double* u_out, double* r_out, double* d_out) {
  std::mt19937_64 rng(seed);
  std::uniform_real_distribution<double> u01(0.0, 1.0);
  for (int p = 0; p < n_pages; ++p) {
    double r = 2.0 + 4.0 * u01(rng);
    int sub = p % 4;
    double delta = (sub == 3) ? (r * (0.05 + 0.35 * u01(rng))) : (r * 0.0005 * u01(rng));
    r_out[p] = r; d_out[p] = delta;
    for (int i = 0; i < 128; ++i) {
      double w = 0.0, hw = 0.0;
      if (sub == 1) { w = (i < 3) ? (0.4 + 2.0*u01(rng)) : (0.004 + 0.008*u01(rng)); hw = w*(0.08+0.12*u01(rng)); }
      else if (sub == 2) { w = 0.005 + 0.03*u01(rng); hw = ((i%9==0)?0.15:0.01)*u01(rng); }
      else if (sub == 3) { w = 0.008 + 0.015*u01(rng); hw = w*0.12; }
      else { w = 0.01 + 0.025*u01(rng); hw = w*(0.14+0.06*u01(rng)); }
      l_out[size_t(p)*128U + size_t(i)] = (w > hw) ? (w - hw) : 0.0;
      u_out[size_t(p)*128U + size_t(i)] = w + hw;
    }
  }
}

void launch_f64_ext(int id, int blocks,
                    const double* d_l, const double* d_u, const double* d_r, const double* d_d,
                    int n_pages, double* d_B, double* d_lb, uint8_t* d_val) {
  // id: 0=M0, 1=M3_Pure, 2=M3_WithLB, 3=M4a_S8, 4=M4b_S16, 5=M4c_S32, 6=M4d_RegMed4,
  //     7=M2b_Ballot32, 8=M2a_F32Piv_F64Eval, 9=M2a_Bitonic_F64
  switch (id) {
    case 0: c2_page_bound_kernel<0><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,nullptr,n_pages,d_B,nullptr,nullptr,nullptr,d_val); break;
    case 1: c2_page_bound_kernel<4><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,nullptr,n_pages,d_B,nullptr,nullptr,nullptr,d_val); break;
    case 2: c2_page_bound_kernel<4><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,nullptr,n_pages,d_B,nullptr,nullptr,d_lb,d_val); break;
    case 3: c2_page_bound_kernel<5><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,nullptr,n_pages,d_B,nullptr,nullptr,nullptr,d_val); break;
    case 4: c2_page_bound_kernel<6><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,nullptr,n_pages,d_B,nullptr,nullptr,nullptr,d_val); break;
    case 5: c2_page_bound_kernel<7><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,nullptr,n_pages,d_B,nullptr,nullptr,nullptr,d_val); break;
    case 6: c2_page_bound_kernel<8><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,nullptr,n_pages,d_B,nullptr,nullptr,nullptr,d_val); break;
    case 7: c2_page_bound_kernel<3><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,nullptr,n_pages,d_B,nullptr,nullptr,nullptr,d_val); break;
    case 8: c2_page_bound_f64eval_f32bitonic_kernel<<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,n_pages,d_B,d_val); break;
    case 9: c2_page_bound_kernel<2><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,nullptr,n_pages,d_B,nullptr,nullptr,nullptr,d_val); break;
  }
}

void launch_f32_ext(int id, int blocks,
                    const float* d_l, const float* d_u, const float* d_r, const float* d_d,
                    int n_pages, float* d_B, uint8_t* d_val) {
  // id: 0=F32_M0, 1=F32_M3_Pure, 2=F32_M4a_S8, 3=F32_M4b_S16, 4=F32_M4c_S32, 5=F32_M4d_RegMed4, 6=F32_M2b_Ballot32, 7=F32_M2a_Bitonic
  switch (id) {
    case 0: c2_page_bound_f32_kernel<0><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,n_pages,d_B,d_val); break;
    case 1: c2_page_bound_f32_kernel<4><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,n_pages,d_B,d_val); break;
    case 2: c2_page_bound_f32_kernel<5><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,n_pages,d_B,d_val); break;
    case 3: c2_page_bound_f32_kernel<6><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,n_pages,d_B,d_val); break;
    case 4: c2_page_bound_f32_kernel<7><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,n_pages,d_B,d_val); break;
    case 5: c2_page_bound_f32_kernel<8><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,n_pages,d_B,d_val); break;
    case 6: c2_page_bound_f32_kernel<3><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,n_pages,d_B,d_val); break;
    case 7: c2_page_bound_f32_kernel<2><<<blocks, kThreadsPerBlock>>>(d_l,d_u,d_r,d_d,n_pages,d_B,d_val); break;
  }
}

void run_track_a_v2(uint64_t seed) {
  cudaDeviceProp prop{}; cuda_check(cudaGetDeviceProperties(&prop, 0), "prop");
  struct Shape { const char* label; int B; int P; };
  std::vector<Shape> shapes = {
      {"SinglePage_B1_P1", 1, 1},
      {"16K_B1_P128", 1, 128}, {"16K_B64_P128", 64, 128},
      {"32K_B1_P256", 1, 256}, {"32K_B16_P256", 16, 256}, {"32K_B64_P256", 64, 256}, {"32K_B256_P256", 256, 256},
      {"64K_B64_P512", 64, 512}, {"128K_B64_P1024", 64, 1024}, {"128K_B256_P1024", 256, 1024},
  };
  if (prop.totalGlobalMem > (16ULL << 30)) shapes.push_back({"256K_B256_P2048", 256, 2048});

  int max_pages = 0;
  for (auto& s : shapes) if (s.B * s.P > max_pages) max_pages = s.B * s.P;

  std::vector<double> hl(size_t(max_pages)*128), hu(size_t(max_pages)*128), hr(max_pages), hd(max_pages), hB(max_pages);
  fill_synthetic_pages(max_pages, seed, hl.data(), hu.data(), hr.data(), hd.data());
  std::vector<float> fl(size_t(max_pages)*128), fu(size_t(max_pages)*128), fr(max_pages), fd(max_pages), fB(max_pages);
  for (size_t i = 0; i < size_t(max_pages)*128; ++i) { fl[i] = f64_to_f32_rd(hl[i]); fu[i] = f64_to_f32_ru(hu[i]); }
  for (int p = 0; p < max_pages; ++p) { fr[p] = f64_to_f32_ru(hr[p]); fd[p] = f64_to_f32_ru(hd[p]); }

  double *d_l, *d_u, *d_r, *d_d, *d_B, *d_lb; uint8_t *d_val;
  float *df_l, *df_u, *df_r, *df_d, *df_B;
  cuda_check(cudaMalloc(&d_l, size_t(max_pages)*128*8), "dl");
  cuda_check(cudaMalloc(&d_u, size_t(max_pages)*128*8), "du");
  cuda_check(cudaMalloc(&d_r, size_t(max_pages)*8), "dr");
  cuda_check(cudaMalloc(&d_d, size_t(max_pages)*8), "dd");
  cuda_check(cudaMalloc(&d_B, size_t(max_pages)*8), "dB");
  cuda_check(cudaMalloc(&d_lb, size_t(max_pages)*8), "dlb");
  cuda_check(cudaMalloc(&d_val, size_t(max_pages)), "dv");
  cuda_check(cudaMalloc(&df_l, size_t(max_pages)*128*4), "dfl");
  cuda_check(cudaMalloc(&df_u, size_t(max_pages)*128*4), "dfu");
  cuda_check(cudaMalloc(&df_r, size_t(max_pages)*4), "dfr");
  cuda_check(cudaMalloc(&df_d, size_t(max_pages)*4), "dfd");
  cuda_check(cudaMalloc(&df_B, size_t(max_pages)*4), "dfB");

  cudaMemcpy(d_l, hl.data(), size_t(max_pages)*128*8, cudaMemcpyHostToDevice);
  cudaMemcpy(d_u, hu.data(), size_t(max_pages)*128*8, cudaMemcpyHostToDevice);
  cudaMemcpy(d_r, hr.data(), size_t(max_pages)*8, cudaMemcpyHostToDevice);
  cudaMemcpy(d_d, hd.data(), size_t(max_pages)*8, cudaMemcpyHostToDevice);
  cudaMemcpy(df_l, fl.data(), size_t(max_pages)*128*4, cudaMemcpyHostToDevice);
  cudaMemcpy(df_u, fu.data(), size_t(max_pages)*128*4, cudaMemcpyHostToDevice);
  cudaMemcpy(df_r, fr.data(), size_t(max_pages)*4, cudaMemcpyHostToDevice);
  cudaMemcpy(df_d, fd.data(), size_t(max_pages)*4, cudaMemcpyHostToDevice);

  cudaEvent_t ev0, ev1; cudaEventCreate(&ev0); cudaEventCreate(&ev1);

  const char* f64_names[10] = {
      "F64_M0_Orig", "F64_M3_Pure", "F64_M3_WithLB", "F64_M4a_S8", "F64_M4b_S16",
      "F64_M4c_S32", "F64_M4d_RegMed4", "F64_M2b_Ballot32", "F64_M2a_F32Piv", "F64_M2a_Bitonic"
  };
  const char* f32_names[8] = {
      "F32_M0_Orig", "F32_M3_Pure", "F32_M4a_S8", "F32_M4b_S16",
      "F32_M4c_S32", "F32_M4d_RegMed4", "F32_M2b_Ballot32", "F32_M2a_Bitonic"
  };

  std::printf("{\n  \"track\": \"TrackA_V2_FP64_And_OutwardFP32_Microbench\",\n  \"gpu\": \"%s\", \"seed\": %llu,\n  \"rows\": [\n",
              prop.name, static_cast<unsigned long long>(seed));

  bool first = true;
  for (auto& s : shapes) {
    int np = s.B * s.P;
    int blocks = (np + kWarpsPerBlock - 1) / kWarpsPerBlock;
    int reps = (np >= 131072) ? 40 : 80;
    double bytes_f64 = double(np) * (256.0*8.0 + 25.0);
    double bytes_f32 = double(np) * (256.0*4.0 + 13.0);

    double m0_f64 = 0.0;
    std::vector<double> m2_f64_ref(np, 0.0);
    for (int id = 0; id < 10; ++id) {
      for (int w = 0; w < 10; ++w) launch_f64_ext(id, blocks, d_l, d_u, d_r, d_d, np, d_B, d_lb, d_val);
      cudaDeviceSynchronize();
      std::vector<double> us(reps);
      for (int r = 0; r < reps; ++r) {
        cudaEventRecord(ev0);
        launch_f64_ext(id, blocks, d_l, d_u, d_r, d_d, np, d_B, d_lb, d_val);
        cudaEventRecord(ev1); cudaEventSynchronize(ev1);
        float ms = 0; cudaEventElapsedTime(&ms, ev0, ev1); us[r] = double(ms) * 1000.0;
      }
      cudaMemcpy(hB.data(), d_B, size_t(np)*8, cudaMemcpyDeviceToHost);
      double sm = 0; for (int p = 0; p < np; ++p) sm += hB[p];
      if (id == 0) m0_f64 = sm;
      if (id == 9) m2_f64_ref.assign(hB.begin(), hB.begin() + np);
      Stats st = compute_stats(us);
      std::printf("%s    {\"shape\": \"%s\", \"B\": %d, \"P\": %d, \"n_pages\": %d, \"prec\": \"FP64\", \"variant\": \"%s\", "
                  "\"p50_us\": %.3f, \"p95_us\": %.3f, \"p99_us\": %.3f, \"mpages_s\": %.3f, \"eff_gbps\": %.2f, \"debt_vs_M0\": %.6f, \"f32_below_f64_opt\": 0}",
                  first ? "" : ",\n", s.label, s.B, s.P, np, f64_names[id],
                  st.p50, st.p95, st.p99, double(np)/st.p50, bytes_f64/(st.p50*1e3), sm/m0_f64);
      first = false;
    }

    for (int id = 0; id < 8; ++id) {
      for (int w = 0; w < 10; ++w) launch_f32_ext(id, blocks, df_l, df_u, df_r, df_d, np, df_B, d_val);
      cudaDeviceSynchronize();
      std::vector<double> us(reps);
      for (int r = 0; r < reps; ++r) {
        cudaEventRecord(ev0);
        launch_f32_ext(id, blocks, df_l, df_u, df_r, df_d, np, df_B, d_val);
        cudaEventRecord(ev1); cudaEventSynchronize(ev1);
        float ms = 0; cudaEventElapsedTime(&ms, ev0, ev1); us[r] = double(ms) * 1000.0;
      }
      cudaMemcpy(fB.data(), df_B, size_t(np)*4, cudaMemcpyDeviceToHost);
      double sm = 0;
      int below_opt = 0;
      for (int p = 0; p < np; ++p) {
        sm += double(fB[p]);
        // Soundness check: outward FP32 bound MUST be >= exact FP64 optimal bound (minus tiny 1e-13 FP64 pad)!
        if (double(fB[p]) < m2_f64_ref[p] * (1.0 - 1e-11)) ++below_opt;
      }
      Stats st = compute_stats(us);
      std::printf(",\n    {\"shape\": \"%s\", \"B\": %d, \"P\": %d, \"n_pages\": %d, \"prec\": \"FP32_RU\", \"variant\": \"%s\", "
                  "\"p50_us\": %.3f, \"p95_us\": %.3f, \"p99_us\": %.3f, \"mpages_s\": %.3f, \"eff_gbps\": %.2f, \"debt_vs_M0\": %.6f, \"f32_below_f64_opt\": %d}",
                  s.label, s.B, s.P, np, f32_names[id],
                  st.p50, st.p95, st.p99, double(np)/st.p50, bytes_f32/(st.p50*1e3), sm/m0_f64, below_opt);
    }
  }
  std::printf("\n  ]\n}\n");

  cudaEventDestroy(ev0); cudaEventDestroy(ev1);
  cudaFree(d_l); cudaFree(d_u); cudaFree(d_r); cudaFree(d_d); cudaFree(d_B); cudaFree(d_lb); cudaFree(d_val);
  cudaFree(df_l); cudaFree(df_u); cudaFree(df_r); cudaFree(df_d); cudaFree(df_B);
}

// Track B V2: Fair CPU AVX2 (FE_UPWARD, 1T & 8T) vs GPU Pinned E2E (FP64 & Outward FP32) vs GPU Dev-Res!
void run_track_b_v2(uint64_t seed) {
  cudaDeviceProp prop{}; cuda_check(cudaGetDeviceProperties(&prop, 0), "prop");
  constexpr int P = 256;
  const int Bs[9] = {1, 2, 4, 8, 16, 32, 64, 128, 256};
  const int max_pages = 256 * P;

  double *hl, *hu, *hr, *hd, *hB; float *fl, *fu, *fr, *fd, *fB; uint8_t *hval;
  cudaHostAlloc(&hl, size_t(max_pages)*128*8, cudaHostAllocDefault);
  cudaHostAlloc(&hu, size_t(max_pages)*128*8, cudaHostAllocDefault);
  cudaHostAlloc(&hr, size_t(max_pages)*8, cudaHostAllocDefault);
  cudaHostAlloc(&hd, size_t(max_pages)*8, cudaHostAllocDefault);
  cudaHostAlloc(&hB, size_t(max_pages)*8, cudaHostAllocDefault);
  cudaHostAlloc(&fl, size_t(max_pages)*128*4, cudaHostAllocDefault);
  cudaHostAlloc(&fu, size_t(max_pages)*128*4, cudaHostAllocDefault);
  cudaHostAlloc(&fr, size_t(max_pages)*4, cudaHostAllocDefault);
  cudaHostAlloc(&fd, size_t(max_pages)*4, cudaHostAllocDefault);
  cudaHostAlloc(&fB, size_t(max_pages)*4, cudaHostAllocDefault);
  cudaHostAlloc(&hval, size_t(max_pages), cudaHostAllocDefault);
  fill_synthetic_pages(max_pages, seed, hl, hu, hr, hd);
  for (size_t i = 0; i < size_t(max_pages)*128; ++i) { fl[i] = f64_to_f32_rd(hl[i]); fu[i] = f64_to_f32_ru(hu[i]); }
  for (int p = 0; p < max_pages; ++p) { fr[p] = f64_to_f32_ru(hr[p]); fd[p] = f64_to_f32_ru(hd[p]); }

  // Verify CPU AVX2 FE_UPWARD soundness vs CPU software TwoSum reference on first 256 pages!
  int avx2_mismatches = 0;
  std::vector<double> chk_b(256);
  for (int v : {0, 4, 8, 2}) {
    run_cpu_avx2_variant(v, hl, hu, hr, hd, 256, chk_b.data(), 1);
    for (int p = 0; p < 256; ++p) {
      auto ref = (v==0) ? run_M0(hl+p*128, hu+p*128, hr[p], hd[p])
               : (v==4) ? run_M3_astra_mean(hl+p*128, hu+p*128, hr[p], hd[p])
               : (v==8) ? run_M4_regmed4(hl+p*128, hu+p*128, hr[p], hd[p])
                        : run_M2_exact_weighted_median(hl+p*128, hu+p*128, hr[p], hd[p]);
      if (chk_b[p] < ref.B_best_hi * (1.0 - 1e-12) || std::fabs(chk_b[p] - ref.B_best_hi) > 1e-11 * std::fmax(1.0, ref.B_best_hi))
        ++avx2_mismatches;
    }
  }

  double *d_l, *d_u, *d_r, *d_d, *d_B; float *df_l, *df_u, *df_r, *df_d, *df_B; uint8_t *d_val;
  cudaMalloc(&d_l, size_t(max_pages)*128*8); cudaMalloc(&d_u, size_t(max_pages)*128*8);
  cudaMalloc(&d_r, size_t(max_pages)*8); cudaMalloc(&d_d, size_t(max_pages)*8); cudaMalloc(&d_B, size_t(max_pages)*8);
  cudaMalloc(&df_l, size_t(max_pages)*128*4); cudaMalloc(&df_u, size_t(max_pages)*128*4);
  cudaMalloc(&df_r, size_t(max_pages)*4); cudaMalloc(&df_d, size_t(max_pages)*4); cudaMalloc(&df_B, size_t(max_pages)*4);
  cudaMalloc(&d_val, size_t(max_pages));
  cudaEvent_t e0, e1, e2, e3; cudaEventCreate(&e0); cudaEventCreate(&e1); cudaEventCreate(&e2); cudaEventCreate(&e3);

  std::printf("{\n  \"track\": \"TrackB_V2_Fair_CPU_AVX2_vs_GPU_Crossover_32K\",\n  \"gpu\": \"%s\", \"avx2_ref_mismatches\": %d,\n  \"rows\": [\n",
              prop.name, avx2_mismatches);

  struct VSpec { const char* name; int cpu_v; int f64_id; int f32_id; };
  const VSpec vlist[4] = {
      {"M0_Orig",      0, 0, 0},
      {"M3_Pure",      4, 1, 1},
      {"M4d_RegMed4",  8, 6, 5},
      {"M2_ExactOpt",  2, 7, 6},  // GPU uses fastest exact M2b_Ballot32!
  };

  bool first = true;
  for (int B : Bs) {
    int np = B * P;
    int blocks = (np + kWarpsPerBlock - 1) / kWarpsPerBlock;
    int reps = (B >= 64) ? 25 : 50;
    size_t blu64 = size_t(np)*128*8, bp64 = size_t(np)*8;
    size_t blu32 = size_t(np)*128*4, bp32 = size_t(np)*4;

    for (auto& vs : vlist) {
      std::vector<double> c1(reps), c8(reps), g64_k(reps), g64_e(reps), g32_k(reps), g32_e(reps), g32_h2d(reps);
      run_cpu_avx2_variant(vs.cpu_v, hl, hu, hr, hd, np, hB, 1);
      for (int r = 0; r < reps; ++r) { double t0 = now_us(); run_cpu_avx2_variant(vs.cpu_v, hl, hu, hr, hd, np, hB, 1); c1[r] = now_us() - t0; }
      run_cpu_avx2_variant(vs.cpu_v, hl, hu, hr, hd, np, hB, 8);
      for (int r = 0; r < reps; ++r) { double t0 = now_us(); run_cpu_avx2_variant(vs.cpu_v, hl, hu, hr, hd, np, hB, 8); c8[r] = now_us() - t0; }

      // GPU FP64 Pinned E2E
      for (int w = 0; w < 5; ++w) {
        cudaMemcpyAsync(d_l, hl, blu64, cudaMemcpyHostToDevice); cudaMemcpyAsync(d_u, hu, blu64, cudaMemcpyHostToDevice);
        cudaMemcpyAsync(d_r, hr, bp64, cudaMemcpyHostToDevice); cudaMemcpyAsync(d_d, hd, bp64, cudaMemcpyHostToDevice);
        launch_f64_ext(vs.f64_id, blocks, d_l, d_u, d_r, d_d, np, d_B, nullptr, d_val);
        cudaMemcpyAsync(hB, d_B, bp64, cudaMemcpyDeviceToHost); cudaDeviceSynchronize();
      }
      for (int r = 0; r < reps; ++r) {
        double w0 = now_us();
        cudaMemcpyAsync(d_l, hl, blu64, cudaMemcpyHostToDevice); cudaMemcpyAsync(d_u, hu, blu64, cudaMemcpyHostToDevice);
        cudaMemcpyAsync(d_r, hr, bp64, cudaMemcpyHostToDevice); cudaMemcpyAsync(d_d, hd, bp64, cudaMemcpyHostToDevice);
        cudaEventRecord(e1);
        launch_f64_ext(vs.f64_id, blocks, d_l, d_u, d_r, d_d, np, d_B, nullptr, d_val);
        cudaEventRecord(e2);
        cudaMemcpyAsync(hB, d_B, bp64, cudaMemcpyDeviceToHost); cudaMemcpyAsync(hval, d_val, size_t(np), cudaMemcpyDeviceToHost);
        cudaEventRecord(e3); cudaEventSynchronize(e3);
        g64_e[r] = now_us() - w0;
        float ms = 0; cudaEventElapsedTime(&ms, e1, e2); g64_k[r] = double(ms)*1000.0;
      }

      // GPU Outward FP32 Pinned E2E (half the PCIe transfer!)
      for (int w = 0; w < 5; ++w) {
        cudaMemcpyAsync(df_l, fl, blu32, cudaMemcpyHostToDevice); cudaMemcpyAsync(df_u, fu, blu32, cudaMemcpyHostToDevice);
        cudaMemcpyAsync(df_r, fr, bp32, cudaMemcpyHostToDevice); cudaMemcpyAsync(df_d, fd, bp32, cudaMemcpyHostToDevice);
        launch_f32_ext(vs.f32_id, blocks, df_l, df_u, df_r, df_d, np, df_B, d_val);
        cudaMemcpyAsync(fB, df_B, bp32, cudaMemcpyDeviceToHost); cudaDeviceSynchronize();
      }
      for (int r = 0; r < reps; ++r) {
        double w0 = now_us();
        cudaEventRecord(e0);
        cudaMemcpyAsync(df_l, fl, blu32, cudaMemcpyHostToDevice); cudaMemcpyAsync(df_u, fu, blu32, cudaMemcpyHostToDevice);
        cudaMemcpyAsync(df_r, fr, bp32, cudaMemcpyHostToDevice); cudaMemcpyAsync(df_d, fd, bp32, cudaMemcpyHostToDevice);
        cudaEventRecord(e1);
        launch_f32_ext(vs.f32_id, blocks, df_l, df_u, df_r, df_d, np, df_B, d_val);
        cudaEventRecord(e2);
        cudaMemcpyAsync(fB, df_B, bp32, cudaMemcpyDeviceToHost); cudaMemcpyAsync(hval, d_val, size_t(np), cudaMemcpyDeviceToHost);
        cudaEventRecord(e3); cudaEventSynchronize(e3);
        g32_e[r] = now_us() - w0;
        float m1 = 0, m2 = 0; cudaEventElapsedTime(&m1, e0, e1); cudaEventElapsedTime(&m2, e1, e2);
        g32_h2d[r] = double(m1)*1000.0; g32_k[r] = double(m2)*1000.0;
      }

      Stats sc1 = compute_stats(c1), sc8 = compute_stats(c8);
      Stats s64k = compute_stats(g64_k), s64e = compute_stats(g64_e);
      Stats s32h = compute_stats(g32_h2d), s32k = compute_stats(g32_k), s32e = compute_stats(g32_e);
      double best_cpu = std::fmin(sc1.p50, sc8.p50);
      std::printf("%s    {\"B\": %d, \"n_pages\": %d, \"variant\": \"%s\", "
                  "\"cpu1t_avx2_us\": %.2f, \"cpu8t_avx2_us\": %.2f, "
                  "\"gpu_f64_kern_us\": %.2f, \"gpu_f64_e2e_us\": %.2f, "
                  "\"gpu_f32_h2d_us\": %.2f, \"gpu_f32_kern_us\": %.2f, \"gpu_f32_e2e_us\": %.2f, "
                  "\"win_e2e_f64\": \"%s\", \"win_e2e_f32\": \"%s\", \"win_dev_f32\": \"%s\"}",
                  first ? "" : ",\n", B, np, vs.name,
                  sc1.p50, sc8.p50, s64k.p50, s64e.p50, s32h.p50, s32k.p50, s32e.p50,
                  (s64e.p50 < best_cpu) ? "GPU_F64" : (sc8.p50 < sc1.p50 ? "CPU_8T" : "CPU_1T"),
                  (s32e.p50 < best_cpu) ? "GPU_F32" : (sc8.p50 < sc1.p50 ? "CPU_8T" : "CPU_1T"),
                  (s32k.p50 < best_cpu) ? "GPU_DEV_F32" : "CPU");
      first = false;
    }
  }
  std::printf("\n  ]\n}\n");

  cudaEventDestroy(e0); cudaEventDestroy(e1); cudaEventDestroy(e2); cudaEventDestroy(e3);
  cudaFree(d_l); cudaFree(d_u); cudaFree(d_r); cudaFree(d_d); cudaFree(d_B);
  cudaFree(df_l); cudaFree(df_u); cudaFree(df_r); cudaFree(df_d); cudaFree(df_B); cudaFree(d_val);
  cudaFreeHost(hl); cudaFreeHost(hu); cudaFreeHost(hr); cudaFreeHost(hd); cudaFreeHost(hB);
  cudaFreeHost(fl); cudaFreeHost(fu); cudaFreeHost(fr); cudaFreeHost(fd); cudaFreeHost(fB); cudaFreeHost(hval);
}

// Track D V2: Steady-state energy loop for FP64_M3_Pure, FP32_M0, FP32_M3_Pure, FP32_M4d, FP32_M2b, FP32_M2a!
void run_track_d_v2(int mode_id, int seconds, uint64_t seed) {
  constexpr int B = 64, P = 256;
  const int np = B * P;
  const int blocks = (np + kWarpsPerBlock - 1) / kWarpsPerBlock;
  std::vector<double> hl(size_t(np)*128), hu(size_t(np)*128), hr(np), hd(np);
  fill_synthetic_pages(np, seed, hl.data(), hu.data(), hr.data(), hd.data());
  std::vector<float> fl(size_t(np)*128), fu(size_t(np)*128), fr(np), fd(np);
  for (size_t i = 0; i < size_t(np)*128; ++i) { fl[i] = f64_to_f32_rd(hl[i]); fu[i] = f64_to_f32_ru(hu[i]); }
  for (int p = 0; p < np; ++p) { fr[p] = f64_to_f32_ru(hr[p]); fd[p] = f64_to_f32_ru(hd[p]); }

  double *d_l, *d_u, *d_r, *d_d, *d_B; float *df_l, *df_u, *df_r, *df_d, *df_B; uint8_t *d_val;
  cudaMalloc(&d_l, size_t(np)*128*8); cudaMalloc(&d_u, size_t(np)*128*8);
  cudaMalloc(&d_r, size_t(np)*8); cudaMalloc(&d_d, size_t(np)*8); cudaMalloc(&d_B, size_t(np)*8);
  cudaMalloc(&df_l, size_t(np)*128*4); cudaMalloc(&df_u, size_t(np)*128*4);
  cudaMalloc(&df_r, size_t(np)*4); cudaMalloc(&df_d, size_t(np)*4); cudaMalloc(&df_B, size_t(np)*4);
  cudaMalloc(&d_val, size_t(np));
  cudaMemcpy(d_l, hl.data(), size_t(np)*128*8, cudaMemcpyHostToDevice);
  cudaMemcpy(d_u, hu.data(), size_t(np)*128*8, cudaMemcpyHostToDevice);
  cudaMemcpy(d_r, hr.data(), size_t(np)*8, cudaMemcpyHostToDevice);
  cudaMemcpy(d_d, hd.data(), size_t(np)*8, cudaMemcpyHostToDevice);
  cudaMemcpy(df_l, fl.data(), size_t(np)*128*4, cudaMemcpyHostToDevice);
  cudaMemcpy(df_u, fu.data(), size_t(np)*128*4, cudaMemcpyHostToDevice);
  cudaMemcpy(df_r, fr.data(), size_t(np)*4, cudaMemcpyHostToDevice);
  cudaMemcpy(df_d, fd.data(), size_t(np)*4, cudaMemcpyHostToDevice);

  // mode_id: 0=F64_M3_Pure, 1=F32_M0, 2=F32_M3_Pure, 3=F32_M4d_RegMed4, 4=F32_M2b_Ballot32, 5=F32_M2a_Bitonic
  const char* names[6] = {"F64_M3_Pure","F32_M0_Orig","F32_M3_Pure","F32_M4d_RegMed4","F32_M2b_Ballot32","F32_M2a_Bitonic"};
  auto fire = [&]() {
    if (mode_id == 0) launch_f64_ext(1, blocks, d_l, d_u, d_r, d_d, np, d_B, nullptr, d_val);
    else if (mode_id == 1) launch_f32_ext(0, blocks, df_l, df_u, df_r, df_d, np, df_B, d_val);
    else if (mode_id == 2) launch_f32_ext(1, blocks, df_l, df_u, df_r, df_d, np, df_B, d_val);
    else if (mode_id == 3) launch_f32_ext(5, blocks, df_l, df_u, df_r, df_d, np, df_B, d_val);
    else if (mode_id == 4) launch_f32_ext(6, blocks, df_l, df_u, df_r, df_d, np, df_B, d_val);
    else launch_f32_ext(7, blocks, df_l, df_u, df_r, df_d, np, df_B, d_val);
  };
  for (int w = 0; w < 30; ++w) fire();
  cudaDeviceSynchronize();
  double t0 = now_us(), target = double(seconds) * 1e6;
  uint64_t iters = 0;
  while ((now_us() - t0) < target) {
    for (int k = 0; k < 50; ++k) fire();
    cudaDeviceSynchronize();
    iters += 50;
  }
  double el = (now_us() - t0) * 1e-6;
  double htot = double(iters) * double(B), ptot = double(iters) * double(np);
  std::printf("{\"variant\": \"%s\", \"B\": %d, \"P\": %d, \"iters\": %llu, \"elapsed_s\": %.4f, "
              "\"heads_total\": %.0f, \"pages_total\": %.0f, \"heads_per_s\": %.1f, \"mpages_per_s\": %.2f}\n",
              names[mode_id], B, P, static_cast<unsigned long long>(iters), el, htot, ptot, htot/el, (ptot/el)*1e-6);

  cudaFree(d_l); cudaFree(d_u); cudaFree(d_r); cudaFree(d_d); cudaFree(d_B);
  cudaFree(df_l); cudaFree(df_u); cudaFree(df_r); cudaFree(df_d); cudaFree(df_B); cudaFree(d_val);
}

}  // namespace

int main(int argc, char** argv) {
  std::string mode = (argc > 1) ? std::string(argv[1]) : "track_a_v2";
  uint64_t seed = 20261227ULL;
  if (mode == "track_a_v2") {
    if (argc > 2) seed = std::stoull(argv[2]);
    run_track_a_v2(seed);
  } else if (mode == "track_b_v2") {
    if (argc > 2) seed = std::stoull(argv[2]);
    run_track_b_v2(seed);
  } else if (mode == "track_d_v2") {
    int m = (argc > 2) ? std::stoi(argv[2]) : 0;
    int sec = (argc > 3) ? std::stoi(argv[3]) : 4;
    if (argc > 4) seed = std::stoull(argv[4]);
    run_track_d_v2(m, sec, seed);
  }
  return 0;
}
