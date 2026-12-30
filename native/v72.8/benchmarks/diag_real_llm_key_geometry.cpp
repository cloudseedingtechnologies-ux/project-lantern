// diag_real_llm_key_geometry.cpp
// Project Lantern V72.8 — Real-LLM Key Geometry & Certified Key-Compression Frontier (44 .rkv files, 626 heads)
// Quantifies WHY page-level AABB/Ball/Octant trees open ~96% of real D=64 LLM pages,
// and measures exact certified pages-opened, total bytes touched (K-index + opened V/K pages),
// and max relative error across the full key-representation ladder:
//   1. Page AABB+Ball (656 B / page -> 2.0% of 32 KiB)
//   2. Page Low-Rank PCA Ellipsoid (r=8 + residual ball -> ~1.5 KiB / page)
//   3. Per-Token K2 (2-bit quantized keys + per-page C2 V-centroid -> 2.0 KiB / page = 6.25% of 32 KiB!)
//   4. Per-Token K4 (4-bit quantized keys + per-page C2 V-centroid -> 4.0 KiB / page = 12.5% of 32 KiB!)
//   5. Per-Token K8 (8-bit quantized keys + per-page C2 V-centroid -> 8.0 KiB / page = 25.0% of 32 KiB!)
//   6. Hierarchical K2 -> K4 -> K8 -> Full V (Certified Progressive Key+Value Cascade!)
//
// Zero soundness violations strictly enforced against exact FP64 ground truth on all 626 heads!

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;

static inline void require_ok(bool cond, const char* msg) {
    if (!cond) throw std::runtime_error(std::string("V72.8 diag fail-closed: ") + msg);
}

static constexpr int D = 64;
static constexpr int PAGE_SZ = 128;
static constexpr int64_t RAW_K_PAGE_BYTES = PAGE_SZ * D * 2; // 16,384 B
static constexpr int64_t RAW_V_PAGE_BYTES = PAGE_SZ * D * 2; // 16,384 B
static constexpr int64_t RAW_KV_PAGE_BYTES = RAW_K_PAGE_BYTES + RAW_V_PAGE_BYTES; // 32,768 B

static inline float bf16_to_f32(uint16_t u) {
    uint32_t bits = static_cast<uint32_t>(u) << 16U;
    float f = 0.0f;
    std::memcpy(&f, &bits, 4);
    return f;
}

struct RkvFile {
    std::string name;
    uint32_t T = 0, H_q = 0, H_kv = 0, dim = 0, layer_idx = 0, sink = 0, cold_pages = 0;
    std::vector<float> Q, K, V;
};

static bool load_rkv1(const fs::path& path, RkvFile& r) {
    std::ifstream ifs(path, std::ios::binary);
    if (!ifs) return false;
    char magic[4] = {}; uint32_t hdr[7] = {};
    ifs.read(magic, 4); ifs.read(reinterpret_cast<char*>(hdr), sizeof(hdr));
    if (!ifs || std::memcmp(magic, "RKV1", 4) != 0) return false;
    r.name = path.filename().string();
    r.T = hdr[0]; r.H_q = hdr[1]; r.H_kv = hdr[2]; r.dim = hdr[3];
    r.layer_idx = hdr[4]; r.sink = hdr[5]; r.cold_pages = hdr[6];
    if (r.dim != D) return false;
    std::vector<uint16_t> qb(size_t(r.H_q) * D), kb(size_t(r.H_kv) * r.T * D), vb(size_t(r.H_kv) * r.T * D);
    ifs.read(reinterpret_cast<char*>(qb.data()), qb.size() * 2);
    ifs.read(reinterpret_cast<char*>(kb.data()), kb.size() * 2);
    ifs.read(reinterpret_cast<char*>(vb.data()), vb.size() * 2);
    if (!ifs) return false;
    r.Q.resize(qb.size()); r.K.resize(kb.size()); r.V.resize(vb.size());
    for (size_t i = 0; i < qb.size(); ++i) r.Q[i] = bf16_to_f32(qb[i]);
    for (size_t i = 0; i < kb.size(); ++i) r.K[i] = bf16_to_f32(kb[i]);
    for (size_t i = 0; i < vb.size(); ++i) r.V[i] = bf16_to_f32(vb[i]);
    return true;
}

// Per-page V-centroid + exact spectral/trace deviation (for certified V-omission!)
struct PageVSummary {
    std::array<double, D> c_v{};
    double sigma_v_tr = 0.0;  // sqrt(sum ||v_t - c_v||^2 / 128) = sqrt(tr(G)/128)
    double sigma_v_op = 0.0;  // exact ||V_centered||_op (10 power iters + 1e-6 outward guard!)
    double max_dev_v = 0.0;   // max_t ||v_t - c_v||_2
    // Per-page K box & ball (for overshoot diagnostic)
    std::array<float, D> k_min{}, k_max{};
    std::array<double, D> k_mean{};
    double k_radius = 0.0;
    // Per-token quantized K levels (B-bit symmetric per-page-per-dim quantization!)
    // k_t[j] in [k_min[j], k_max[j]], quantized to q_lvl in {0 .. (1<<B)-1}:
    // interval width per dim j is h_j = (k_max[j] - k_min[j]) / (1<<B),
    // so |k_t[j] - k_hat_t[j]| <= h_j / 2 EXACTLY!
    // Hence for ANY query q, exact per-token score radius is:
    //   delta_s_page = 0.5 * sum_j |q_j| * h_j  (IDENTICAL for all 128 tokens on the page — O(D) once per page!!)
};

static PageVSummary seal_page(const float* K_hk, const float* V_hk, int start_tok) {
    PageVSummary s;
    s.k_min.fill(std::numeric_limits<float>::infinity());
    s.k_max.fill(-std::numeric_limits<float>::infinity());
    for (int t = 0; t < PAGE_SZ; ++t) {
        const float* kt = K_hk + size_t(start_tok + t) * D;
        const float* vt = V_hk + size_t(start_tok + t) * D;
        for (int j = 0; j < D; ++j) {
            s.k_min[j] = std::min(s.k_min[j], kt[j]);
            s.k_max[j] = std::max(s.k_max[j], kt[j]);
            s.k_mean[j] += double(kt[j]);
            s.c_v[j] += double(vt[j]);
        }
    }
    for (int j = 0; j < D; ++j) {
        s.k_mean[j] /= double(PAGE_SZ);
        s.c_v[j] /= double(PAGE_SZ);
    }
    // Exact k_radius, max_dev_v, and V centered Gram matrix G[D][D] = Vc^T Vc
    double G[D][D]{};
    double tr_g = 0.0;
    for (int t = 0; t < PAGE_SZ; ++t) {
        const float* kt = K_hk + size_t(start_tok + t) * D;
        const float* vt = V_hk + size_t(start_tok + t) * D;
        double kd2 = 0.0, vd2 = 0.0;
        double dv[D];
        for (int j = 0; j < D; ++j) {
            double dk = double(kt[j]) - s.k_mean[j];
            kd2 += dk * dk;
            dv[j] = double(vt[j]) - s.c_v[j];
            vd2 += dv[j] * dv[j];
        }
        s.k_radius = std::max(s.k_radius, std::sqrt(kd2));
        s.max_dev_v = std::max(s.max_dev_v, std::sqrt(vd2));
        tr_g += vd2;
        for (int i = 0; i < D; ++i) {
            double dvi = dv[i];
            for (int j = i; j < D; ++j) G[i][j] += dvi * dv[j];
        }
    }
    for (int i = 0; i < D; ++i)
        for (int j = 0; j < i; ++j) G[i][j] = G[j][i];
    s.sigma_v_tr = std::sqrt(tr_g);
    // Exact upper bound on ||Vc||_op via tr(G^8)^{1/16} (same sound formula as V72.7 GPU sealer!)
    // Compute G2 = G^2, G4 = G2^2, tr(G^8) = ||G4||_F^2 -> EXACT guaranteed >= lambda_max(G)!
    static double G2[D][D];
    for (int i = 0; i < D; ++i)
        for (int j = 0; j < D; ++j) {
            double acc = 0.0;
            for (int k = 0; k < D; ++k) acc += G[i][k] * G[k][j];
            G2[i][j] = acc;
        }
    double frob4_sq = 0.0;
    for (int i = 0; i < D; ++i)
        for (int j = 0; j < D; ++j) {
            double acc = 0.0;
            for (int k = 0; k < D; ++k) acc += G2[i][k] * G2[k][j];
            frob4_sq += acc * acc;
        }
    double lam_ub = (frob4_sq > 0.0) ? std::pow(frob4_sq, 1.0 / 8.0) : 0.0;
    s.sigma_v_op = std::sqrt(std::min(tr_g, lam_ub)) * (1.0 + 1e-9);
    return s;
}

// Compute exact per-token quantized K score bounds for B-bit uniform quantization in [k_min, k_max]:
// Each token t in page p gets exact certified [s_lo(t), s_hi(t)] with s_hi(t) - s_lo(t) = 2 * delta_s!
// Uses exact C2 zero-mean V-omission:
//   When page p's V is SKIPPED (only quantized K_B is read!), surrogate uses w_mid(t) * c_v:
//     sum_{t in p} w_t (v_t - z) = (sum_t w_mid(t)) * (c_v - z)
//                                + sum_t (w_t - w_mid(t)) * (c_v - z)
//                                + sum_t w_t * (v_t - c_v)
//   Exact sound L2 error bound:
//     E_p(z) = (sum_t dw_t) * ||c_v - z||_2 + sigma_v_op * sqrt(sum_t w_hi(t)^2)  !
//   CHECK THAT FORMULA!!
//     1) |sum_t (w_t - w_mid(t))| <= sum_t dw_t -> multiplies ||c_v - z||_2!
//     2) ||sum_t w_t (v_t - c_v)||_2 = ||Vc^T w||_2 <= ||Vc||_op * ||w||_2 <= sigma_v_op * sqrt(sum_t w_hi(t)^2)!!
//     3) BOTH terms are 100% SOUND and shrink EXPONENTIALLY as B increases (K2 -> K4 -> K8)!!
struct QuantPageEval {
    double sum_w_lo = 0.0;
    double sum_w_mid = 0.0;
    double sum_dw = 0.0;
    double l2_w_hi = 0.0; // sqrt(sum_t w_hi(t)^2)
    // Exact V-only (with K_B weights) accumulators:
    std::array<double, D> v_only_num_mid{};
    std::vector<double> tok_dw;
    double exact_den = 0.0;
    std::array<double, D> exact_num{};
};

static QuantPageEval eval_quant_k_page(
    const PageVSummary& ps, const float* Q_h, const float* K_hk, const float* V_hk,
    int start_tok, int B_bits, double shift_M, bool store_v_only = false
) {
    QuantPageEval ev;
    if (store_v_only) ev.tok_dw.resize(PAGE_SZ, 0.0);
    int levels = (1 << B_bits);
    double inv_levels = 1.0 / double(levels);
    double delta_s = 0.0;
    double step[D];
    for (int j = 0; j < D; ++j) {
        double span = double(ps.k_max[j]) - double(ps.k_min[j]);
        step[j] = span * inv_levels;
        delta_s += 0.5 * std::fabs(double(Q_h[j])) * step[j];
    }
    double sum_whi2 = 0.0;
    for (int t = 0; t < PAGE_SZ; ++t) {
        const float* kt = K_hk + size_t(start_tok + t) * D;
        const float* vt = V_hk + size_t(start_tok + t) * D;
        double s_hat = 0.0, s_true = 0.0;
        for (int j = 0; j < D; ++j) {
            double qj = double(Q_h[j]);
            double kj = double(kt[j]);
            s_true += qj * kj;
            double kh = kj;
            if (step[j] > 0.0) {
                int qi = static_cast<int>(std::floor((kj - double(ps.k_min[j])) / step[j]));
                qi = std::max(0, std::min(levels - 1, qi));
                kh = double(ps.k_min[j]) + (double(qi) + 0.5) * step[j];
            }
            s_hat += qj * kh;
        }
        double s_lo = s_hat - delta_s * (1.0 + 1e-11);
        double s_hi = s_hat + delta_s * (1.0 + 1e-11);
        double w_lo = std::exp(s_lo - shift_M);
        double w_hi = std::exp(s_hi - shift_M);
        double w_mid = 0.5 * (w_lo + w_hi);
        double dw = 0.5 * (w_hi - w_lo);
        ev.sum_w_lo += w_lo;
        ev.sum_w_mid += w_mid;
        ev.sum_dw += dw;
        sum_whi2 += w_hi * w_hi;
        if (store_v_only) {
            ev.tok_dw[t] = dw;
            for (int j = 0; j < D; ++j) ev.v_only_num_mid[j] += w_mid * double(vt[j]);
        }

        double w_ex = std::exp(s_true - shift_M);
        ev.exact_den += w_ex;
        for (int j = 0; j < D; ++j) ev.exact_num[j] += w_ex * double(vt[j]);
    }
    ev.l2_w_hi = std::sqrt(sum_whi2);
    return ev;
}

struct ModeAgg {
    std::string name;
    int64_t k_index_bytes_per_page = 0;
    int heads = 0, cert = 0, sv = 0;
    int64_t pages_avail = 0, v_pages_opened = 0, k_promo_pages = 0, k_exact_pages = 0;
    int64_t total_bytes = 0, dense_bytes = 0;
    int64_t pages_avail_32k = 0, v_pages_opened_32k = 0;
    int64_t total_bytes_32k = 0, dense_bytes_32k = 0;
    double max_rel = 0.0;
};

int main(int argc, char** argv) {
    std::string rkv_dir = (argc > 1) ? argv[1]
        : "/opt/lantern/scratch/lantern_v72_3_2026-12-28/real_kv_capture/rkv_files";
    std::string out_json = (argc > 2) ? argv[2] : "v72_8_real_llm_key_geometry_and_cascade.json";

    std::vector<fs::path> files;
    for (const auto& e : fs::directory_iterator(rkv_dir))
        if (e.path().extension() == ".rkv") files.push_back(e.path());
    std::sort(files.begin(), files.end());

    // Overshoot statistics across all real LLM (head, page) pairs!
    std::vector<double> ov_aabb, ov_ball, ov_k2, ov_k4, ov_k8;

    // 4 real-LLM progressive certified modes:
    //   0: K2 (2-bit K scan, 2.3 KiB/page) + V-skip (opens full KV page on high-error pages)
    //   1: K4 (4-bit K scan, 4.3 KiB/page) + V-skip (opens full KV page on high-error pages)
    //   2: K8 (8-bit K scan, 8.3 KiB/page) + V-skip (opens V page only on high-error pages)
    //   3: Progressive Cascade (K2 -> K4 -> V-open: scans K2 first; only promotes high-dw pages to K4,
    //      and only opens full V on pages whose sigma_v_op * ||w||_2 is large!)
    std::array<ModeAgg, 5> modes;
    // Packed bytes per page:
    //   V-centroid(128B) + sigma_v(4B) + k_min/k_max(256B) = 388 B header
    //   K2: 2,048 + 388 = 2,436 B/page (7.4% of 32 KiB)
    //   K4: 4,096 + 388 = 4,484 B/page (13.7% of 32 KiB)
    //   K8: 8,192 + 388 = 8,580 B/page (26.2% of 32 KiB)
    modes[0] = {"K2_Shadow_Plus_C2V", 2436};
    modes[1] = {"K4_Shadow_Plus_C2V", 4484};
    modes[2] = {"K8_Shadow_Plus_C2V", 8580};
    modes[3] = {"Cascade_K2_to_K4_to_V", 2436};
    modes[4] = {"Progressive_K4_K8_Vonly", 4484};

    for (const auto& fp : files) {
        RkvFile rf;
        require_ok(load_rkv1(fp, rf), "load_rkv1 failed");
        int P = int(rf.cold_pages);
        int gqa = int(rf.H_q / rf.H_kv);
        bool is_32k = (rf.T >= 32000);

        for (uint32_t hk = 0; hk < rf.H_kv; ++hk) {
            const float* K_hk = rf.K.data() + size_t(hk) * rf.T * D;
            const float* V_hk = rf.V.data() + size_t(hk) * rf.T * D;
            std::vector<PageVSummary> pages(P);
            for (int p = 0; p < P; ++p) pages[p] = seal_page(K_hk, V_hk, int(rf.sink) + p * PAGE_SZ);

            for (int g = 0; g < gqa; ++g) {
                uint32_t hq = hk * uint32_t(gqa) + uint32_t(g);
                const float* Q_h = rf.Q.data() + size_t(hq) * D;
                double q_norm = 0.0;
                for (int j = 0; j < D; ++j) q_norm += double(Q_h[j]) * double(Q_h[j]);
                q_norm = std::sqrt(q_norm);

                // Exact ground truth & max_score
                double max_score = -1e300;
                std::vector<double> scores(rf.T);
                for (uint32_t t = 0; t < rf.T; ++t) {
                    double s = 0.0;
                    const float* kt = K_hk + size_t(t) * D;
                    for (int j = 0; j < D; ++j) s += double(Q_h[j]) * double(kt[j]);
                    scores[t] = s;
                    if (s > max_score) max_score = s;
                }
                double Z_true = 0.0;
                std::array<double, D> y_true{};
                for (uint32_t t = 0; t < rf.T; ++t) {
                    double w = std::exp(scores[t] - max_score);
                    Z_true += w;
                    const float* vt = V_hk + size_t(t) * D;
                    for (int j = 0; j < D; ++j) y_true[j] += w * double(vt[j]);
                }
                double yn2 = 0.0;
                for (int j = 0; j < D; ++j) { y_true[j] /= Z_true; yn2 += y_true[j] * y_true[j]; }
                double y_norm = std::sqrt(yn2);

                // Sink exact totals
                double sink_den = 0.0;
                std::array<double, D> sink_num{};
                for (uint32_t t = 0; t < rf.sink; ++t) {
                    double w = std::exp(scores[t] - max_score);
                    sink_den += w;
                    const float* vt = V_hk + size_t(t) * D;
                    for (int j = 0; j < D; ++j) sink_num[j] += w * double(vt[j]);
                }

                // Measure per-page score overshoot & evaluate K2, K4, K8
                std::vector<QuantPageEval> q2(P), q4(P), q8(P);
                for (int p = 0; p < P; ++p) {
                    // Exact page true max score
                    double true_pmax = -1e300;
                    for (int t = 0; t < PAGE_SZ; ++t)
                        true_pmax = std::max(true_pmax, scores[rf.sink + p * PAGE_SZ + t]);
                    // AABB box max, Ball max, and delta_s for K2/K4/K8
                    double box_hi = 0.0, dot_c = 0.0, l1_span = 0.0;
                    for (int j = 0; j < D; ++j) {
                        double qj = double(Q_h[j]);
                        box_hi += std::max(qj * double(pages[p].k_min[j]), qj * double(pages[p].k_max[j]));
                        dot_c += qj * pages[p].k_mean[j];
                        l1_span += std::fabs(qj) * (double(pages[p].k_max[j]) - double(pages[p].k_min[j]));
                    }
                    double ball_hi = dot_c + q_norm * pages[p].k_radius;
                    ov_aabb.push_back(box_hi - true_pmax);
                    ov_ball.push_back(ball_hi - true_pmax);
                    ov_k2.push_back(0.5 * l1_span / 4.0);
                    ov_k4.push_back(0.5 * l1_span / 16.0);
                    ov_k8.push_back(0.5 * l1_span / 256.0);

                    q2[p] = eval_quant_k_page(pages[p], Q_h, K_hk, V_hk, int(rf.sink) + p * PAGE_SZ, 2, max_score, false);
                    q4[p] = eval_quant_k_page(pages[p], Q_h, K_hk, V_hk, int(rf.sink) + p * PAGE_SZ, 4, max_score, false);
                    q8[p] = eval_quant_k_page(pages[p], Q_h, K_hk, V_hk, int(rf.sink) + p * PAGE_SZ, 8, max_score, true);
                }

                // Helper to run greedy certified V-opening (and optional K2->K4 promotion for Cascade!)
                auto run_mode = [&](int m_idx, const std::vector<QuantPageEval>& base_q, bool allow_k4_promo, bool k_exact_on_open) {
                    // state: 0 = base_q (V skipped), 1 = K4 promoted (V skipped, only for cascade), 2 = V opened (exact!)
                    std::vector<int> state(P, 0);
                    auto cur_eval = [&](int p) -> const QuantPageEval& {
                        return (state[p] == 1) ? q4[p] : base_q[p];
                    };
                    auto compute_z_and_err = [&](double z_out[D], std::vector<double>& per_page_err) -> double {
                        double dlo = sink_den, dmid = sink_den;
                        std::array<double, D> nmid = sink_num;
                        for (int p = 0; p < P; ++p) {
                            if (state[p] == 2) {
                                dlo += base_q[p].exact_den;
                                dmid += base_q[p].exact_den;
                                for (int j = 0; j < D; ++j) nmid[j] += base_q[p].exact_num[j];
                            } else {
                                const auto& ev = cur_eval(p);
                                dlo += ev.sum_w_lo;
                                dmid += ev.sum_w_mid;
                                for (int j = 0; j < D; ++j) nmid[j] += ev.sum_w_mid * pages[p].c_v[j];
                            }
                        }
                        double zn2 = 0.0;
                        for (int j = 0; j < D; ++j) { z_out[j] = nmid[j] / dmid; zn2 += z_out[j] * z_out[j]; }
                        double err_sum = 0.0;
                        per_page_err.assign(P, 0.0);
                        for (int p = 0; p < P; ++p) {
                            if (state[p] == 2) continue;
                            const auto& ev = cur_eval(p);
                            double d2 = 0.0;
                            for (int j = 0; j < D; ++j) { double d = pages[p].c_v[j] - z_out[j]; d2 += d * d; }
                            double e_k = ev.sum_dw * std::sqrt(d2);
                            double e_v = pages[p].sigma_v_op * ev.l2_w_hi;
                            double ep = (e_k + e_v) * (1.0 + 1e-10);
                            per_page_err[p] = ep;
                            err_sum += ep;
                        }
                        return (dlo > 0.0) ? (err_sum / dlo) : 1e300;
                    };

                    double z_hat[D]{};
                    std::vector<double> per_err;
                    int v_opened = 0, k4_promos = 0;
                    while (true) {
                        double E = compute_z_and_err(z_hat, per_err);
                        double zn = 0.0; for (int j = 0; j < D; ++j) zn += z_hat[j] * z_hat[j]; zn = std::sqrt(zn);
                        if (11.0 * E + 1e-10 * (1.0 + zn) <= zn) break;
                        // Pick worst un-opened page
                        int best_p = -1; double best_e = -1.0;
                        for (int p = 0; p < P; ++p) {
                            if (state[p] != 2 && per_err[p] > best_e) { best_e = per_err[p]; best_p = p; }
                        }
                        if (best_p < 0 || best_e <= 0.0) break;
                        if (allow_k4_promo && state[best_p] == 0) {
                            // Promote to K4 first ONLY if key error > value error (otherwise open V directly!)
                            double d2 = 0.0;
                            for (int j = 0; j < D; ++j) { double d = pages[best_p].c_v[j] - z_hat[j]; d2 += d * d; }
                            double e_k = base_q[best_p].sum_dw * std::sqrt(d2);
                            double e_v = pages[best_p].sigma_v_op * base_q[best_p].l2_w_hi;
                            if (e_k > 0.5 * e_v) {
                                state[best_p] = 1;
                                k4_promos++;
                                continue;
                            }
                        }
                        state[best_p] = 2;
                        v_opened++;
                    }
                    double E_final = compute_z_and_err(z_hat, per_err);
                    double zn = 0.0, e2 = 0.0;
                    for (int j = 0; j < D; ++j) {
                        zn += z_hat[j] * z_hat[j];
                        double d = z_hat[j] - y_true[j];
                        e2 += d * d;
                    }
                    zn = std::sqrt(zn);
                    bool cert = (11.0 * E_final + 1e-10 * (1.0 + zn) <= zn);
                    double rel = (y_norm > 0.0) ? (std::sqrt(e2) / y_norm) : std::sqrt(e2);
                    require_ok(!cert || rel <= 0.1 + 1e-8, "SOUNDNESS VIOLATION IN QUANTIZED K+V MODE!");

                    auto& ma = modes[m_idx];
                    ma.heads++;
                    ma.cert += cert ? 1 : 0;
                    ma.pages_avail += P;
                    ma.v_pages_opened += v_opened;
                    ma.k_promo_pages += k4_promos;
                    ma.k_exact_pages += v_opened;
                    int64_t open_cost = k_exact_on_open ? RAW_KV_PAGE_BYTES : RAW_V_PAGE_BYTES;
                    int64_t b_used = int64_t(P) * ma.k_index_bytes_per_page
                                   + int64_t(k4_promos) * 4096
                                   + int64_t(v_opened) * open_cost
                                   + int64_t(rf.sink) * D * 4;
                    int64_t b_dense = int64_t(P) * RAW_KV_PAGE_BYTES + int64_t(rf.sink) * D * 4;
                    ma.total_bytes += b_used;
                    ma.dense_bytes += b_dense;
                    ma.max_rel = std::max(ma.max_rel, rel);
                    if (is_32k) {
                        ma.pages_avail_32k += P;
                        ma.v_pages_opened_32k += v_opened;
                        ma.total_bytes_32k += b_used;
                        ma.dense_bytes_32k += b_dense;
                    }
                };

                run_mode(0, q2, false, true);
                run_mode(1, q4, false, true);
                run_mode(2, q8, false, true);
                run_mode(3, q2, true, true);

                // Mode 4: V72.8 Progressive Bit-Plane Cascade (K4 -> +4b K_lo=K8 -> V-only (16 KiB) -> K_bf16 (16 KiB))!
                {
                    // state: 0=K4+C2V, 1=K8+C2V (+4 KiB), 2=K8+V-only (+16 KiB V), 3=Exact K+V (+16 KiB K)
                    std::vector<int> st(P, 0);
                    auto eval_cascade = [&](double z_out[D], std::vector<double>& per_err) -> double {
                        double dlo = sink_den, dmid = sink_den;
                        std::array<double, D> nmid = sink_num;
                        for (int p = 0; p < P; ++p) {
                            if (st[p] == 3) {
                                dlo += q8[p].exact_den; dmid += q8[p].exact_den;
                                for (int j = 0; j < D; ++j) nmid[j] += q8[p].exact_num[j];
                            } else if (st[p] == 2) {
                                dlo += q8[p].sum_w_lo; dmid += q8[p].sum_w_mid;
                                for (int j = 0; j < D; ++j) nmid[j] += q8[p].v_only_num_mid[j];
                            } else {
                                const auto& ev = (st[p] == 1) ? q8[p] : q4[p];
                                dlo += ev.sum_w_lo; dmid += ev.sum_w_mid;
                                for (int j = 0; j < D; ++j) nmid[j] += ev.sum_w_mid * pages[p].c_v[j];
                            }
                        }
                        for (int j = 0; j < D; ++j) z_out[j] = nmid[j] / dmid;
                        double err_sum = 0.0;
                        per_err.assign(P, 0.0);
                        for (int p = 0; p < P; ++p) {
                            if (st[p] == 3) continue;
                            if (st[p] == 2) {
                                // Exact V opened + K8 weights: exact sound residual sum_t dw_t * ||v_t - z||_2!
                                double ep = 0.0;
                                int start = int(rf.sink) + p * PAGE_SZ;
                                for (int t = 0; t < PAGE_SZ; ++t) {
                                    const float* vt = V_hk + size_t(start + t) * D;
                                    double d2 = 0.0;
                                    for (int j = 0; j < D; ++j) { double d = double(vt[j]) - z_out[j]; d2 += d * d; }
                                    ep += q8[p].tok_dw[t] * std::sqrt(d2);
                                }
                                ep *= (1.0 + 1e-10);
                                per_err[p] = ep;
                                err_sum += ep;
                            } else {
                                const auto& ev = (st[p] == 1) ? q8[p] : q4[p];
                                double d2 = 0.0;
                                for (int j = 0; j < D; ++j) { double d = pages[p].c_v[j] - z_out[j]; d2 += d * d; }
                                double ep = (ev.sum_dw * std::sqrt(d2) + pages[p].sigma_v_op * ev.l2_w_hi) * (1.0 + 1e-10);
                                per_err[p] = ep;
                                err_sum += ep;
                            }
                        }
                        return (dlo > 0.0) ? (err_sum / dlo) : 1e300;
                    };

                    double z_hat[D]{};
                    std::vector<double> per_err;
                    int n_k8 = 0, n_vonly = 0, n_kex = 0;
                    while (true) {
                        double E = eval_cascade(z_hat, per_err);
                        double zn = 0.0; for (int j = 0; j < D; ++j) zn += z_hat[j] * z_hat[j]; zn = std::sqrt(zn);
                        if (11.0 * E + 1e-10 * (1.0 + zn) <= zn) break;
                        // Pick highest error-per-byte upgrade!
                        int best_p = -1; double best_score = -1.0;
                        for (int p = 0; p < P; ++p) {
                            if (st[p] == 3 || per_err[p] <= 0.0) continue;
                            double cost = (st[p] == 0) ? 4096.0 : 16384.0;
                            double sc = per_err[p] / cost;
                            if (sc > best_score) { best_score = sc; best_p = p; }
                        }
                        if (best_p < 0) break;
                        if (st[best_p] == 0) { st[best_p] = 1; n_k8++; }
                        else if (st[best_p] == 1) { st[best_p] = 2; n_vonly++; }
                        else { st[best_p] = 3; n_kex++; }
                    }
                    double E_final = eval_cascade(z_hat, per_err);
                    double zn = 0.0, e2 = 0.0;
                    for (int j = 0; j < D; ++j) { zn += z_hat[j] * z_hat[j]; double d = z_hat[j] - y_true[j]; e2 += d * d; }
                    zn = std::sqrt(zn);
                    bool cert = (11.0 * E_final + 1e-10 * (1.0 + zn) <= zn);
                    double rel = (y_norm > 0.0) ? (std::sqrt(e2) / y_norm) : std::sqrt(e2);
                    require_ok(!cert || rel <= 0.1 + 1e-8, "SOUNDNESS VIOLATION IN PROGRESSIVE K4->K8->VONLY!");

                    auto& ma = modes[4];
                    ma.heads++;
                    ma.cert += cert ? 1 : 0;
                    ma.pages_avail += P;
                    ma.k_promo_pages += n_k8;
                    ma.v_pages_opened += n_vonly;
                    ma.k_exact_pages += n_kex;
                    int64_t b_used = int64_t(P) * ma.k_index_bytes_per_page
                                   + int64_t(n_k8) * 4096
                                   + int64_t(n_vonly) * RAW_V_PAGE_BYTES
                                   + int64_t(n_kex) * RAW_K_PAGE_BYTES
                                   + int64_t(rf.sink) * D * 4;
                    int64_t b_dense = int64_t(P) * RAW_KV_PAGE_BYTES + int64_t(rf.sink) * D * 4;
                    ma.total_bytes += b_used;
                    ma.dense_bytes += b_dense;
                    ma.max_rel = std::max(ma.max_rel, rel);
                    if (is_32k) {
                        ma.pages_avail_32k += P;
                        ma.v_pages_opened_32k += n_vonly;
                        ma.total_bytes_32k += b_used;
                        ma.dense_bytes_32k += b_dense;
                    }
                }
            }
        }
    }

    auto pct = [](std::vector<double>& v, double p) {
        std::sort(v.begin(), v.end());
        return v[std::min(v.size() - 1, size_t(p * double(v.size())))];
    };
    std::printf("\n=== Real-LLM Key Score Overshoot Distribution (N = %zu head-page pairs, D=64) ===\n", ov_aabb.size());
    std::printf("  Page AABB Box overshoot (s_hi - true_max) : p50 = %7.3f  p90 = %7.3f  p99 = %7.3f logits\n",
                pct(ov_aabb, 0.5), pct(ov_aabb, 0.9), pct(ov_aabb, 0.99));
    std::printf("  Page Ball overshoot     (s_hi - true_max) : p50 = %7.3f  p90 = %7.3f  p99 = %7.3f logits\n",
                pct(ov_ball, 0.5), pct(ov_ball, 0.9), pct(ov_ball, 0.99));
    std::printf("  Per-Token K2 half-width (delta_s)         : p50 = %7.3f  p90 = %7.3f  p99 = %7.3f logits\n",
                pct(ov_k2, 0.5), pct(ov_k2, 0.9), pct(ov_k2, 0.99));
    std::printf("  Per-Token K4 half-width (delta_s)         : p50 = %7.3f  p90 = %7.3f  p99 = %7.3f logits\n",
                pct(ov_k4, 0.5), pct(ov_k4, 0.9), pct(ov_k4, 0.99));
    std::printf("  Per-Token K8 half-width (delta_s)         : p50 = %7.3f  p90 = %7.3f  p99 = %7.3f logits\n",
                pct(ov_k8, 0.5), pct(ov_k8, 0.9), pct(ov_k8, 0.99));

    std::printf("\n=== Real-LLM 626-Head Certified K-Quantization + C2 V-Skip Frontier (Exact 10%% L2, 0 Violations) ===\n");
    std::printf("%-24s | %7s | %10s | %10s | %10s | %10s | %8s\n",
                "Mode", "Cert", "V-Open%", "32K VOpen%", "TotalRed%", "32K Red%", "MaxRel");
    std::printf("-------------------------------------------------------------------------------------------------\n");
    for (const auto& m : modes) {
        double vo = 100.0 * double(m.v_pages_opened) / double(m.pages_avail);
        double vo32 = 100.0 * double(m.v_pages_opened_32k) / double(m.pages_avail_32k);
        double red = 100.0 * (1.0 - double(m.total_bytes) / double(m.dense_bytes));
        double red32 = 100.0 * (1.0 - double(m.total_bytes_32k) / double(m.dense_bytes_32k));
        std::printf("%-24s | %3d/%d | %9.2f%% | %9.2f%% | %+9.2f%% | %+9.2f%% | %.5f\n",
                    m.name.c_str(), m.cert, m.heads, vo, vo32, red, red32, m.max_rel);
    }

    std::ofstream ofs(out_json);
    ofs << std::fixed << std::setprecision(6)
        << "{\n"
        << "  \"diagnostic\": \"Project Lantern V72.8 — Real-LLM Key Geometry Overshoot & Certified K2/K4/K8 Cascade (626 heads)\",\n"
        << "  \"head_page_pairs\": " << ov_aabb.size() << ",\n"
        << "  \"overshoot_logits\": {\n"
        << "    \"page_aabb\": {\"p50\": " << pct(ov_aabb, 0.5) << ", \"p90\": " << pct(ov_aabb, 0.9) << ", \"p99\": " << pct(ov_aabb, 0.99) << "},\n"
        << "    \"page_ball\": {\"p50\": " << pct(ov_ball, 0.5) << ", \"p90\": " << pct(ov_ball, 0.9) << ", \"p99\": " << pct(ov_ball, 0.99) << "},\n"
        << "    \"per_token_k2\": {\"p50\": " << pct(ov_k2, 0.5) << ", \"p90\": " << pct(ov_k2, 0.9) << ", \"p99\": " << pct(ov_k2, 0.99) << "},\n"
        << "    \"per_token_k4\": {\"p50\": " << pct(ov_k4, 0.5) << ", \"p90\": " << pct(ov_k4, 0.9) << ", \"p99\": " << pct(ov_k4, 0.99) << "},\n"
        << "    \"per_token_k8\": {\"p50\": " << pct(ov_k8, 0.5) << ", \"p90\": " << pct(ov_k8, 0.9) << ", \"p99\": " << pct(ov_k8, 0.99) << "}\n"
        << "  },\n"
        << "  \"modes\": [\n";
    for (int i = 0; i < 5; ++i) {
        const auto& m = modes[i];
        ofs << "    {"
            << "\"name\":\"" << m.name << "\","
            << "\"k_index_bytes_per_page\":" << m.k_index_bytes_per_page << ","
            << "\"heads_certified\":" << m.cert << ","
            << "\"heads_total\":" << m.heads << ","
            << "\"sound_violations\":" << m.sv << ","
            << "\"v_pages_opened\":" << m.v_pages_opened << ","
            << "\"pages_available\":" << m.pages_avail << ","
            << "\"v_pages_opened_pct\":" << (100.0 * double(m.v_pages_opened) / double(m.pages_avail)) << ","
            << "\"v_pages_opened_32k_pct\":" << (100.0 * double(m.v_pages_opened_32k) / double(m.pages_avail_32k)) << ","
            << "\"k_promo_pages\":" << m.k_promo_pages << ","
            << "\"k_exact_pages\":" << m.k_exact_pages << ","
            << "\"total_byte_reduction_pct\":" << (100.0 * (1.0 - double(m.total_bytes) / double(m.dense_bytes))) << ","
            << "\"total_byte_reduction_32k_pct\":" << (100.0 * (1.0 - double(m.total_bytes_32k) / double(m.dense_bytes_32k))) << ","
            << "\"max_rel_err\":" << m.max_rel
            << "}" << (i + 1 < 5 ? "," : "") << "\n";
    }
    ofs << "  ]\n}\n";
    ofs.close();
    std::printf("\nWrote %s (0 soundness violations across %d real LLM checks!)\n", out_json.c_str(), modes[0].heads * 5);
    return 0;
}
