// Build 5 standalone CLI adapter for unmodified Astra Lantern_Short_Replay.py & 20 cases.py
#include "feature_e_build5_engine.hpp"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

using namespace qforge_v72_2_b5;

static bool read_all(const std::string& path, std::vector<u8>& out) {
  std::ifstream ifs(path, std::ios::binary | std::ios::ate);
  if (!ifs) return false;
  const std::streamsize sz = ifs.tellg();
  if (sz < 0) return false;
  out.resize(static_cast<size_t>(sz));
  ifs.seekg(0, std::ios::beg);
  return sz == 0 || bool(ifs.read(reinterpret_cast<char*>(out.data()), sz));
}

static bool write_all(const std::string& path, const std::vector<u8>& data) {
  std::ofstream ofs(path, std::ios::binary | std::ios::trunc);
  if (!ofs) return false;
  ofs.write(reinterpret_cast<const char*>(data.data()), static_cast<std::streamsize>(data.size()));
  return bool(ofs);
}

int main(int argc, char** argv) {
  if (argc != 4 || std::string(argv[1]) != "--eval-batch-v72") {
    std::fprintf(stderr, "Usage: %s --eval-batch-v72 <in> <out>\n", argv[0]);
    return 2;
  }
  std::vector<u8> in;
  if (!read_all(argv[2], in) || in.size() < 64U) return 3;

  u32 magic = 0U, n_jobs = 0U;
  std::memcpy(&magic, in.data(), 4U);
  std::memcpy(&n_jobs, in.data() + 4U, 4U);
  if (magic != 0x57313431U || n_jobs != 1U) return 4;

  i32 hdr14[14]{};
  std::memcpy(hdr14, in.data() + 8U, 56U);
  const int T = hdr14[0];
  const int P = hdr14[2];
  const int H = hdr14[3];
  const int fmt_i = hdr14[11];
  const bool sel_fb = (hdr14[10] != 0);
  if (T < 1 || P < 1 || H < 1 || H > 16 || fmt_i < 0 || fmt_i > 2) return 5;

  const size_t off_d = 64U + size_t(4 * P);
  if (in.size() < off_d + 48U) return 6;
  double d6[6]{};
  std::memcpy(d6, in.data() + off_d, 48U);
  const double tau_rel = d6[0];

  const size_t off_arr = off_d + 48U;
  const size_t expect_sz = off_arr + size_t(2 * T + H) * 256U;
  if (in.size() != expect_sz) return 7;

  const float* K_f32 = reinterpret_cast<const float*>(in.data() + off_arr);
  const float* V_f32 = K_f32 + size_t(T) * 64U;
  const float* Q_f32 = V_f32 + size_t(T) * 64U;

  std::vector<double> k_all(size_t(T) * 64U), v_all(size_t(T) * 64U);
  for (size_t i = 0; i < size_t(T) * 64U; ++i) {
    k_all[i] = static_cast<double>(K_f32[i]);
    v_all[i] = static_cast<double>(V_f32[i]);
  }

  const auto fmt = static_cast<DeliveryFormatB5>(fmt_i);
  std::vector<double> z_all(size_t(H) * 64U, 0.0);
  std::vector<i32> status_all(size_t(H), 3);
  std::vector<CertBudgetB5> bgt_all(static_cast<size_t>(H));
  i32 counters[4]{0, 0, 0, 0};
  bool all_ok = true;

  for (int h = 0; h < H; ++h) {
    double qd[64]{};
    for (int c = 0; c < 64; ++c) qd[c] = static_cast<double>(Q_f32[h * 64 + c]);
    double h_pre[64]{}, z_del[64]{};
    CertBudgetB5 bgt{};
    if (run_fast_certified_head_b5(T, qd, k_all.data(), v_all.data(), 1.0,
                                   0.0, 0.0, 0.0, 0.0, fmt, tau_rel, h_pre, z_del, bgt, B5_ALL_FEATURES)) {
      std::memcpy(z_all.data() + size_t(h) * 64U, z_del, 64U * sizeof(double));
      status_all[size_t(h)] = 0;
      bgt_all[size_t(h)] = bgt;
      ++counters[0];
    } else if (sel_fb) {
      double bw = 0.0, ba = 0.0, bo = 0.0;
      bool avz = false;
      if (run_verified_refinement_head_b5(T, qd, k_all.data(), v_all.data(), 1.0, fmt,
                                          h_pre, z_del, bw, ba, bo, avz, B5_ALL_FEATURES)) {
        CertBudgetB5 br{};
        br.b_weight_hi = bw; br.b_arith_hi = ba; br.b_output_hi = bo; br.all_v_provably_zero = avz;
        if (certify_delivered_vector_b5(br, h_pre, z_del, tau_rel, B5_ALL_FEATURES)) {
          std::memcpy(z_all.data() + size_t(h) * 64U, z_del, 64U * sizeof(double));
          status_all[size_t(h)] = 2;
          bgt_all[size_t(h)] = br;
          ++counters[2];
        } else {
          all_ok = false; status_all[size_t(h)] = 3; bgt_all[size_t(h)] = br; ++counters[3];
        }
      } else {
        all_ok = false; status_all[size_t(h)] = 3; bgt_all[size_t(h)] = bgt; ++counters[3];
      }
    } else {
      all_ok = false; status_all[size_t(h)] = 3; bgt_all[size_t(h)] = bgt; ++counters[3];
    }
  }

  const size_t base_off = 152U + size_t(4 * P);
  const size_t total_out = base_off + size_t(512 * H) + 16U + size_t(44 * H);
  std::vector<u8> out(total_out, 0U);
  const u32 out_magic = 0x5637324FU, out_nj = 1U;
  std::memcpy(out.data(), &out_magic, 4U);
  std::memcpy(out.data() + 4U, &out_nj, 4U);
  const i32 ok_i = all_ok ? 1 : 0;
  std::memcpy(out.data() + 8U, &ok_i, 4U);
  const i32 p_i = P, h_i = H;
  std::memcpy(out.data() + 80U, &p_i, 4U);
  std::memcpy(out.data() + 84U, &h_i, 4U);
  for (int p = 0; p < P; ++p) {
    const i32 b16 = 16;
    std::memcpy(out.data() + 152U + size_t(4 * p), &b16, 4U);
  }
  std::memcpy(out.data() + base_off, z_all.data(), size_t(H) * 512U);
  std::memcpy(out.data() + base_off + size_t(H) * 512U, counters, 16U);
  for (int h = 0; h < H; ++h) {
    const size_t pos = base_off + size_t(H) * 512U + 16U + size_t(44 * h);
    const i32 code = status_all[size_t(h)];
    const auto& b = bgt_all[size_t(h)];
    const double bd[5] = {b.b_repr_hi, b.b_weight_hi, b.b_prog_hi, b.b_arith_hi, b.b_output_hi};
    std::memcpy(out.data() + pos, &code, 4U);
    std::memcpy(out.data() + pos + 4U, bd, 40U);
  }
  return write_all(argv[3], out) ? 0 : 8;
}
