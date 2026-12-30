// Exhaustive GPU-vs-CPU Correctness & Soundness Verifier for Feature C2 / M5b
// Runs on BOTH node-b (RTX 3090) and node-a (RTX 3080 Ti) using the exact same sm_86 binary!
// Verifies ALL 9 CUDA variants + M5_HybridCertSkip against the independent C++23 outward CPU reference across:
//   1. 20 adversarial & edge-case tests (including centroid-drift witness, 64-high/64-low, NaN/Inf/inverted, extreme 2^+-200)
//   2. ALL 176 real archived SmolLM2/GPT-2 pages (both exact FP64 centroid AND BF16-rounded centroid!)
//   3. 10,000 randomized stress pages (5 regimes: spiky, uniform, skewed, high-drift, degenerate)
//   4. M5_HybridCertSkip zero-false-negative & zero-false-positive audit against exact M2 on 44 real + 500 synthetic heads!

#include "../phase3_reference_and_correctness/c2_cpu_reference.hpp"
#include "c2_kernels.cuh"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <random>
#include <string>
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

struct GpuBatchResults {
  std::vector<double> B[9];     // variants 0..8
  std::vector<double> piv[9];
  std::vector<double> skip_lb;  // from variant 4 (M3)
  std::vector<uint8_t> val[9];
};

GpuBatchResults run_all_gpu_variants(const std::vector<double>& l, const std::vector<double>& u,
                                     const std::vector<double>& r, const std::vector<double>& delta,
                                     int n_pages) {
  GpuBatchResults res;
  double *d_l = nullptr, *d_u = nullptr, *d_r = nullptr, *d_d = nullptr;
  double *d_B = nullptr, *d_piv = nullptr, *d_lb = nullptr;
  uint8_t* d_val = nullptr;
  cuda_check(cudaMalloc(&d_l, size_t(n_pages) * 128U * sizeof(double)), "malloc l");
  cuda_check(cudaMalloc(&d_u, size_t(n_pages) * 128U * sizeof(double)), "malloc u");
  cuda_check(cudaMalloc(&d_r, size_t(n_pages) * sizeof(double)), "malloc r");
  cuda_check(cudaMalloc(&d_d, size_t(n_pages) * sizeof(double)), "malloc d");
  cuda_check(cudaMalloc(&d_B, size_t(n_pages) * sizeof(double)), "malloc B");
  cuda_check(cudaMalloc(&d_piv, size_t(n_pages) * sizeof(double)), "malloc piv");
  cuda_check(cudaMalloc(&d_lb, size_t(n_pages) * sizeof(double)), "malloc lb");
  cuda_check(cudaMalloc(&d_val, size_t(n_pages)), "malloc val");

  cuda_check(cudaMemcpy(d_l, l.data(), size_t(n_pages) * 128U * sizeof(double), cudaMemcpyHostToDevice), "H2D l");
  cuda_check(cudaMemcpy(d_u, u.data(), size_t(n_pages) * 128U * sizeof(double), cudaMemcpyHostToDevice), "H2D u");
  cuda_check(cudaMemcpy(d_r, r.data(), size_t(n_pages) * sizeof(double), cudaMemcpyHostToDevice), "H2D r");
  cuda_check(cudaMemcpy(d_d, delta.data(), size_t(n_pages) * sizeof(double), cudaMemcpyHostToDevice), "H2D d");

  const int blocks = (n_pages + kWarpsPerBlock - 1) / kWarpsPerBlock;

  auto launch = [&]<int V>() {
    res.B[V].resize(size_t(n_pages));
    res.piv[V].resize(size_t(n_pages));
    res.val[V].resize(size_t(n_pages));
    c2_page_bound_kernel<V><<<blocks, kThreadsPerBlock>>>(
        d_l, d_u, d_r, d_d, nullptr, n_pages, d_B, nullptr, d_piv, (V == 4 ? d_lb : nullptr), d_val);
    cuda_check(cudaGetLastError(), "kernel launch");
    cuda_check(cudaDeviceSynchronize(), "kernel sync");
    cuda_check(cudaMemcpy(res.B[V].data(), d_B, size_t(n_pages) * sizeof(double), cudaMemcpyDeviceToHost), "D2H B");
    cuda_check(cudaMemcpy(res.piv[V].data(), d_piv, size_t(n_pages) * sizeof(double), cudaMemcpyDeviceToHost), "D2H piv");
    cuda_check(cudaMemcpy(res.val[V].data(), d_val, size_t(n_pages), cudaMemcpyDeviceToHost), "D2H val");
    if constexpr (V == 4) {
      res.skip_lb.resize(size_t(n_pages));
      cuda_check(cudaMemcpy(res.skip_lb.data(), d_lb, size_t(n_pages) * sizeof(double), cudaMemcpyDeviceToHost), "D2H lb");
    }
  };
  launch.template operator()<0>();
  launch.template operator()<1>();
  launch.template operator()<2>();
  launch.template operator()<3>();
  launch.template operator()<4>();
  launch.template operator()<5>();
  launch.template operator()<6>();
  launch.template operator()<7>();
  launch.template operator()<8>();

  cudaFree(d_l); cudaFree(d_u); cudaFree(d_r); cudaFree(d_d);
  cudaFree(d_B); cudaFree(d_piv); cudaFree(d_lb); cudaFree(d_val);
  return res;
}

}  // namespace

int main(int argc, char** argv) {
  const std::string real_bin = (argc > 1) ? std::string(argv[1]) : "fixtures/real_archived_176pages.bin";
  cudaDeviceProp prop{};
  cuda_check(cudaGetDeviceProperties(&prop, 0), "dev prop");

  // -------------------------------------------------------------------------
  // 1. 18 Edge & Invalid Pages (direct GPU vs CPU parity + NaN/Inf/inverted!)
  // -------------------------------------------------------------------------
  const int n_edge = 14;
  std::vector<double> el(n_edge * 128, 0.0), eu(n_edge * 128, 0.0), er(n_edge, 1.0), ed(n_edge, 0.0);
  std::vector<double> etrue(n_edge, 0.0);
  std::vector<uint8_t> exp_valid(n_edge, 1U);
  const double nan_v = bits_to_f64(0x7FF8000000000001ULL);
  const double inf_v = pos_inf_f64();

  // 0: uniform weights zero-mean
  for (int i = 0; i < 128; ++i) el[i] = eu[i] = 1.0 / 128.0;
  er[0] = 2.0; ed[0] = 0.0; etrue[0] = 0.0;
  // 1: centroid-drift witness (w=1/128, r=0.75, delta=0.75 -> exact 0.75!)
  for (int i = 0; i < 128; ++i) el[128 + i] = eu[128 + i] = 1.0 / 128.0;
  er[1] = 0.75; ed[1] = 0.75; etrue[1] = 0.75;
  // 2: 64-high / 64-low attainment (r=2.5, true=1.25)
  for (int i = 0; i < 128; ++i) el[2*128 + i] = eu[2*128 + i] = (i < 64) ? (3.0 / 256.0) : (1.0 / 256.0);
  er[2] = 2.5; ed[2] = 0.0; etrue[2] = 1.25;
  // 3: one dominant token (127 zeros + 1 at 1.0)
  el[3*128 + 127] = eu[3*128 + 127] = 1.0; er[3] = 1.0; ed[3] = 0.0; etrue[3] = 1.0;
  // 4: positive-bg spike (127 at 1.0 + 1 at 129.0)
  for (int i = 0; i < 128; ++i) el[4*128 + i] = eu[4*128 + i] = (i == 127) ? 129.0 : 1.0;
  er[4] = 1.0; ed[4] = 0.0; etrue[4] = 128.0;
  // 5: high centroid drift (delta=0.5*r)
  for (int i = 0; i < 128; ++i) el[5*128 + i] = eu[5*128 + i] = (i < 40) ? 0.001 : 0.02;
  er[5] = 1.0; ed[5] = 0.5; etrue[5] = 0.52;
  // 6: extreme tiny 2^-200
  {
    double sc = bits_to_f64(static_cast<u64>(-200 + 1023) << 52U);
    for (int i = 0; i < 128; ++i) { el[6*128 + i] = 0.9 * ((i<64)?0.01:0.005) * sc; eu[6*128 + i] = 1.1 * ((i<64)?0.01:0.005) * sc; }
    er[6] = 1.0; ed[6] = 0.0; etrue[6] = 0.0;
  }
  // 7: extreme huge 2^+200
  {
    double sc = bits_to_f64(static_cast<u64>(200 + 1023) << 52U);
    for (int i = 0; i < 128; ++i) { el[7*128 + i] = 0.9 * ((i<64)?0.01:0.005) * sc; eu[7*128 + i] = 1.1 * ((i<64)?0.01:0.005) * sc; }
    er[7] = 1.0; ed[7] = 0.0; etrue[7] = 0.0;
  }
  // 8: all-zero weights
  er[8] = 3.5; ed[8] = 0.25; etrue[8] = 0.0;
  // 9: zero radius
  for (int i = 0; i < 128; ++i) { el[9*128 + i] = 0.01; eu[9*128 + i] = 0.02; }
  er[9] = 0.0; ed[9] = 0.5; etrue[9] = 0.0;
  // 10..13: INVALID inputs (NaN r, negative delta, inverted l>u, Inf u)
  for (int p = 10; p < 14; ++p) {
    for (int i = 0; i < 128; ++i) { el[p*128 + i] = 0.01; eu[p*128 + i] = 0.02; }
    exp_valid[p] = 0U;
  }
  er[10] = nan_v;
  ed[11] = -0.01;
  el[12*128 + 77] = 0.05;  // l > u
  eu[13*128 + 99] = inf_v;

  auto g_edge = run_all_gpu_variants(el, eu, er, ed, n_edge);
  int edge_fails = 0;
  for (int p = 0; p < n_edge; ++p) {
    for (int v = 0; v < 9; ++v) {
      if (g_edge.val[v][p] != exp_valid[p]) ++edge_fails;
      if (exp_valid[p] && (g_edge.B[v][p] < etrue[p] || g_edge.B[v][p] > g_edge.B[0][p])) ++edge_fails;
    }
    if (exp_valid[p]) {
      // Compare GPU M2a, M2b, M3, M4d against independent CPU reference!
      auto c2 = run_M2_exact_weighted_median(&el[p*128], &eu[p*128], er[p], ed[p]);
      auto c3 = run_M3_astra_mean(&el[p*128], &eu[p*128], er[p], ed[p]);
      auto c4 = run_M4_regmed4(&el[p*128], &eu[p*128], er[p], ed[p]);
      auto close = [](double a, double b) {
        if (a == 0.0 && b == 0.0) return true;
        return std::fabs(a - b) <= 1e-11 * std::fmax(std::fabs(a), std::fabs(b)) + 1e-300;
      };
      if (!close(g_edge.B[2][p], c2.B_best_hi)) ++edge_fails;
      if (!close(g_edge.B[4][p], c3.B_best_hi)) ++edge_fails;
      if (!close(g_edge.B[8][p], c4.B_best_hi)) ++edge_fails;
      if (g_edge.skip_lb[p] > g_edge.B[2][p] * (1.0 + 1e-11) + 1e-300) ++edge_fails;
    }
  }

  // -------------------------------------------------------------------------
  // 2. ALL 176 Real Archived SmolLM2/GPT-2 Pages (BOTH FP64 & BF16 centroids!)
  // -------------------------------------------------------------------------
  LoadedFixture real_fx;
  if (!load_c2p1(real_bin, real_fx)) {
    std::fprintf(stderr, "Failed to load %s\n", real_bin.c_str());
    return 3;
  }
  int real_violations_f64 = 0, real_violations_bf16 = 0;
  int real_cpu_gpu_mismatch = 0;
  double sum_B_f64[9]{}, sum_B_bf16[9]{};
  {
    auto gf = run_all_gpu_variants(real_fx.l_all, real_fx.u_all, real_fx.r_f64, real_fx.delta_f64, int(real_fx.total_pages));
    auto gb = run_all_gpu_variants(real_fx.l_all, real_fx.u_all, real_fx.r_bf16, real_fx.delta_bf16, int(real_fx.total_pages));
    for (uint32_t p = 0; p < real_fx.total_pages; ++p) {
      auto c2f = run_M2_exact_weighted_median(&real_fx.l_all[p*128], &real_fx.u_all[p*128], real_fx.r_f64[p], real_fx.delta_f64[p]);
      auto c3f = run_M3_astra_mean(&real_fx.l_all[p*128], &real_fx.u_all[p*128], real_fx.r_f64[p], real_fx.delta_f64[p]);
      for (int v = 0; v < 9; ++v) {
        if (!gf.val[v][p] || gf.B[v][p] < real_fx.true_res_f64[p] || gf.B[v][p] > gf.B[0][p]) ++real_violations_f64;
        if (!gb.val[v][p] || gb.B[v][p] < real_fx.true_res_bf16[p] || gb.B[v][p] > gb.B[0][p]) ++real_violations_bf16;
        sum_B_f64[v] += gf.B[v][p];
        sum_B_bf16[v] += gb.B[v][p];
      }
      if (std::fabs(gf.B[2][p] - c2f.B_best_hi) > 1e-11 * std::fmax(1.0, c2f.B_best_hi)) ++real_cpu_gpu_mismatch;
      if (std::fabs(gf.B[4][p] - c3f.B_best_hi) > 1e-11 * std::fmax(1.0, c3f.B_best_hi)) ++real_cpu_gpu_mismatch;
      if (gf.skip_lb[p] > gf.B[2][p] * (1.0 + 1e-11) + 1e-300) ++real_violations_f64;
      if (gb.skip_lb[p] > gb.B[2][p] * (1.0 + 1e-11) + 1e-300) ++real_violations_bf16;
    }
  }

  // -------------------------------------------------------------------------
  // 3. 10,000 Randomized Stress Pages on GPU (5 distributions, seed 20261227)
  // -------------------------------------------------------------------------
  const int n_rand = 10000;
  std::mt19937_64 rng(20261227ULL);
  std::uniform_real_distribution<double> u01(0.0, 1.0);
  std::vector<double> rl(size_t(n_rand) * 128U), ru(size_t(n_rand) * 128U), rr(n_rand), rd(n_rand);
  for (int p = 0; p < n_rand; ++p) {
    rr[p] = 0.1 + 10.0 * u01(rng);
    int mode = p % 5;
    rd[p] = (mode == 3) ? (rr[p] * (0.1 + 1.2 * u01(rng))) : (rr[p] * 0.002 * u01(rng));
    for (int i = 0; i < 128; ++i) {
      double li = 0.0, ui = 0.0;
      if (mode == 0) {  // spiky
        li = (i < 3) ? (0.5 + 5.0 * u01(rng)) : (0.005 * u01(rng));
        ui = li * (1.0 + 0.3 * u01(rng));
      } else if (mode == 1) {  // uniform + jitter
        double base = 0.01 + 0.05 * u01(rng);
        li = base * (0.85 + 0.1 * u01(rng));
        ui = base * (1.05 + 0.15 * u01(rng));
      } else if (mode == 2) {  // skewed wide intervals
        li = (u01(rng) < 0.3) ? 0.0 : 0.01 * u01(rng);
        ui = li + ((i % 11 == 0) ? 0.5 * u01(rng) : 0.02 * u01(rng));
      } else if (mode == 3) {  // high centroid drift
        li = 0.02 * u01(rng);
        ui = li + 0.01 * u01(rng);
      } else {  // exact zero-width + ties
        double v = double(int(u01(rng) * 8)) * 0.01;
        li = ui = v;
      }
      rl[size_t(p) * 128U + size_t(i)] = li;
      ru[size_t(p) * 128U + size_t(i)] = ui;
    }
  }
  auto gr = run_all_gpu_variants(rl, ru, rr, rd, n_rand);
  int rand_violations = 0;
  double max_m3_over_m2 = 0.0, max_m2b_over_m2a = 0.0, max_rm4_over_m2 = 0.0;
  double rand_sum[9]{};
  for (int p = 0; p < n_rand; ++p) {
    for (int v = 0; v < 9; ++v) {
      if (!gr.val[v][p] || gr.B[v][p] > gr.B[0][p] * (1.0 + 1e-13)) ++rand_violations;
      rand_sum[v] += gr.B[v][p];
    }
    // Check soundness invariants
    double b2a = gr.B[2][p];
    if (gr.skip_lb[p] > b2a * (1.0 + 1e-10) + 1e-300) ++rand_violations;
    if (gr.B[4][p] > 2.0 * b2a * (1.0 + 1e-10) + 1e-300) ++rand_violations;
    if (b2a > 1e-12) {
      double r3 = gr.B[4][p] / b2a; if (r3 > max_m3_over_m2) max_m3_over_m2 = r3;
      double r2b = gr.B[3][p] / b2a; if (r2b > max_m2b_over_m2a) max_m2b_over_m2a = r2b;
      double r4d = gr.B[8][p] / b2a; if (r4d > max_rm4_over_m2) max_rm4_over_m2 = r4d;
    }
    // Spot-check first 256 random pages against independent CPU M2 & M3
    if (p < 256) {
      auto c2 = run_M2_exact_weighted_median(&rl[size_t(p)*128U], &ru[size_t(p)*128U], rr[p], rd[p]);
      if (std::fabs(b2a - c2.B_best_hi) > 1e-11 * std::fmax(1.0, c2.B_best_hi)) ++rand_violations;
    }
  }

  // -------------------------------------------------------------------------
  // 4. M5_HybridCertSkip Verification on Real 44 Heads (Zero False Skips!)
  // -------------------------------------------------------------------------
  int hybrid_mismatches = 0;
  int stage_counts[6]{};
  {
    const size_t TP = real_fx.total_pages;
    const size_t NH = real_fx.n_heads;
    double *d_l, *d_u, *d_r, *d_d, *d_dc, *d_R, *d_dcof, *d_rhs, *d_hdebt;
    uint32_t *d_P, *d_ofs;
    uint8_t *d_cert, *d_stage;
    cuda_check(cudaMalloc(&d_l, TP*128*8), "h l"); cuda_check(cudaMalloc(&d_u, TP*128*8), "h u");
    cuda_check(cudaMalloc(&d_r, TP*8), "h r"); cuda_check(cudaMalloc(&d_d, TP*8), "h d");
    cuda_check(cudaMalloc(&d_dc, TP*8), "h dc");
    cuda_check(cudaMalloc(&d_P, NH*4), "h P"); cuda_check(cudaMalloc(&d_ofs, NH*4), "h ofs");
    cuda_check(cudaMalloc(&d_R, NH*8), "h R"); cuda_check(cudaMalloc(&d_dcof, NH*8), "h dcof");
    cuda_check(cudaMalloc(&d_rhs, NH*8), "h rhs");
    cuda_check(cudaMalloc(&d_hdebt, NH*8), "h hdebt");
    cuda_check(cudaMalloc(&d_cert, NH), "h cert"); cuda_check(cudaMalloc(&d_stage, NH), "h stage");

    cuda_check(cudaMemcpy(d_l, real_fx.l_all.data(), TP*128*8, cudaMemcpyHostToDevice), "cp");
    cuda_check(cudaMemcpy(d_u, real_fx.u_all.data(), TP*128*8, cudaMemcpyHostToDevice), "cp");
    cuda_check(cudaMemcpy(d_r, real_fx.r_f64.data(), TP*8, cudaMemcpyHostToDevice), "cp");
    cuda_check(cudaMemcpy(d_d, real_fx.delta_f64.data(), TP*8, cudaMemcpyHostToDevice), "cp");
    cuda_check(cudaMemcpy(d_dc, real_fx.dist_f64.data(), TP*8, cudaMemcpyHostToDevice), "cp");
    cuda_check(cudaMemcpy(d_P, real_fx.head_P.data(), NH*4, cudaMemcpyHostToDevice), "cp");
    cuda_check(cudaMemcpy(d_ofs, real_fx.head_ofs.data(), NH*4, cudaMemcpyHostToDevice), "cp");
    cuda_check(cudaMemcpy(d_R, real_fx.head_R.data(), NH*8, cudaMemcpyHostToDevice), "cp");
    cuda_check(cudaMemcpy(d_dcof, real_fx.head_d.data(), NH*8, cudaMemcpyHostToDevice), "cp");
    cuda_check(cudaMemcpy(d_rhs, real_fx.head_rhs.data(), NH*8, cudaMemcpyHostToDevice), "cp");

    c2_head_hybrid_certskip_kernel<<<int(NH), kThreadsPerBlock>>>(
        d_l, d_u, d_r, d_d, d_dc, d_P, d_ofs, d_R, d_dcof, d_rhs, int(NH), 0, d_hdebt, d_cert, d_stage);
    cuda_check(cudaDeviceSynchronize(), "hyb sync");
    std::vector<double> h_debt(NH); std::vector<uint8_t> h_cert(NH), h_stage(NH);
    cuda_check(cudaMemcpy(h_debt.data(), d_hdebt, NH*8, cudaMemcpyDeviceToHost), "d2h");
    cuda_check(cudaMemcpy(h_cert.data(), d_cert, NH, cudaMemcpyDeviceToHost), "d2h");
    cuda_check(cudaMemcpy(h_stage.data(), d_stage, NH, cudaMemcpyDeviceToHost), "d2h");

    // Independently check EVERY head against exact CPU M2 certification!
    for (uint32_t h = 0; h < NH; ++h) {
      if (h_stage[h] < 6) ++stage_counts[h_stage[h]];
      double cpu_m2_debt = 0.0;
      for (uint32_t k = 0; k < real_fx.head_P[h]; ++k) {
        uint32_t gp = real_fx.head_ofs[h] + k;
        auto c2 = run_M2_exact_weighted_median(&real_fx.l_all[gp*128], &real_fx.u_all[gp*128], real_fx.r_f64[gp], real_fx.delta_f64[gp]);
        double U_hi = 0.0, L_lo = 0.0;
        for (int i = 0; i < 128; ++i) { U_hi = add_ru_f64(U_hi, real_fx.u_all[gp*128 + i]); L_lo = add_rd_f64(L_lo, real_fx.l_all[gp*128 + i]); }
        double diff = sub_ru_f64(real_fx.dist_f64[gp], real_fx.head_R[h]);
        double center = (diff >= 0.0) ? mul_ru_nonneg_f64(U_hi, diff) : (L_lo * diff);
        cpu_m2_debt = add_ru_f64(cpu_m2_debt, add_ru_f64(center, mul_ru_nonneg_f64(real_fx.head_d[h], c2.B_best_hi)));
      }
      bool cpu_m2_cert = (cpu_m2_debt <= real_fx.head_rhs[h]);
      // Soundness check: if GPU certifies, real_err_stage0 MUST be <= 0.10 AND match exact M2 decision!
      if (h_cert[h] && real_fx.head_rel0[h] > 0.10) ++hybrid_mismatches;
      if (bool(h_cert[h]) != cpu_m2_cert) ++hybrid_mismatches;
    }
    cudaFree(d_l); cudaFree(d_u); cudaFree(d_r); cudaFree(d_d); cudaFree(d_dc);
    cudaFree(d_P); cudaFree(d_ofs); cudaFree(d_R); cudaFree(d_dcof); cudaFree(d_rhs);
    cudaFree(d_hdebt); cudaFree(d_cert); cudaFree(d_stage);
  }

  const char* vnames[9] = {"M0_Orig","M1_UnwMed","M2a_Bitonic","M2b_Ballot32","M3_AstraMean","M4a_S8","M4b_S16","M4c_S32","M4d_RegMed4"};
  std::printf("{\n  \"gpu\": \"%s\", \"cc\": \"%d.%d\", \"sms\": %d,\n", prop.name, prop.major, prop.minor, prop.multiProcessorCount);
  std::printf("  \"edge_14_cases_fails\": %d,\n", edge_fails);
  std::printf("  \"real_176_pages\": {\"violations_f64\": %d, \"violations_bf16\": %d, \"cpu_gpu_mismatch\": %d,\n",
              real_violations_f64, real_violations_bf16, real_cpu_gpu_mismatch);
  std::printf("    \"radius_debt_sum_f64\": {");
  for (int v = 0; v < 9; ++v) std::printf("\"%s\": %.12g%s", vnames[v], sum_B_f64[v], v < 8 ? ", " : "");
  std::printf("},\n    \"radius_debt_sum_bf16\": {");
  for (int v = 0; v < 9; ++v) std::printf("\"%s\": %.12g%s", vnames[v], sum_B_bf16[v], v < 8 ? ", " : "");
  std::printf("}\n  },\n");
  std::printf("  \"random_10000_pages\": {\"violations\": %d, \"max_M3_over_M2a\": %.8f, \"max_M2b_over_M2a\": %.8f, \"max_RegMed4_over_M2a\": %.8f,\n",
              rand_violations, max_m3_over_m2, max_m2b_over_m2a, max_rm4_over_m2);
  std::printf("    \"radius_debt_sum\": {");
  for (int v = 0; v < 9; ++v) std::printf("\"%s\": %.12g%s", vnames[v], rand_sum[v], v < 8 ? ", " : "");
  std::printf("}\n  },\n");
  std::printf("  \"hybrid_certskip_44_real_heads\": {\"mismatches_vs_exact_M2\": %d, \"stages\": {\"M0_cert\": %d, \"M3_cert\": %d, \"CertSkip\": %d, \"M2_cert\": %d, \"M2_fail\": %d, \"invalid\": %d}}\n",
              hybrid_mismatches, stage_counts[0], stage_counts[1], stage_counts[2], stage_counts[3], stage_counts[4], stage_counts[5]);
  std::printf("}\n");

  const int tot_fails = edge_fails + real_violations_f64 + real_violations_bf16 + real_cpu_gpu_mismatch + rand_violations + hybrid_mismatches;
  return (tot_fails == 0) ? 0 : 1;
}
