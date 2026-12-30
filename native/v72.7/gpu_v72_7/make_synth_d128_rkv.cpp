// Deterministic SplitMix64 + Box-Muller generator for SYNTHETIC D=128 32K RKV1 geometries
// (Qwen2.5-3B: H_q=16, H_kv=2, T=32772 -> 510 cold pages;
//  Qwen2.5-7B: H_q=28, H_kv=4, T=32772 -> 1,020 cold pages).
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

static uint64_t splitmix64(uint64_t& x) {
  uint64_t z = (x += 0x9e3779b97f4a7c15ULL);
  z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
  z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
  return z ^ (z >> 31);
}
static double u01(uint64_t& s) {
  return (double(splitmix64(s) >> 11) + 0.5) * (1.0 / 9007199254740992.0);
}
static float next_norm(uint64_t& s, double sd) {
  double u1 = u01(s), u2 = u01(s);
  return float(sd * std::sqrt(-2.0 * std::log(u1)) * std::cos(6.28318530717958647692 * u2));
}
static uint16_t f32_to_bf16_rn(float x) {
  uint32_t u = 0; std::memcpy(&u, &x, 4);
  uint32_t rb = 0x7FFFU + ((u >> 16U) & 1U);
  return static_cast<uint16_t>((u + rb) >> 16U);
}

static void write_rkv1(const std::string& path, uint32_t H_q, uint32_t H_kv, uint32_t T, uint32_t D, uint64_t seed) {
  uint32_t S = (T < 4U) ? T : 4U;
  uint32_t P_all = (T - S) / 128U;
  uint32_t P_cold = (P_all >= 2U) ? (P_all - 1U) : P_all;
  std::vector<uint16_t> Q(size_t(H_q) * D), K(size_t(H_kv) * T * D), V(size_t(H_kv) * T * D);
  uint64_t st = seed;
  for (auto& w : Q) w = f32_to_bf16_rn(next_norm(st, 1.0));
  for (uint32_t hk = 0; hk < H_kv; ++hk) {
    for (uint32_t t = 0; t < T; ++t) {
      double k_sd = (t < 4U) ? 2.2 : 0.80;
      double v_sd = (t < 4U) ? 0.20 : 0.55;
      size_t off = (size_t(hk) * T + t) * D;
      for (uint32_t c = 0; c < D; ++c) {
        K[off + c] = f32_to_bf16_rn(next_norm(st, k_sd));
        V[off + c] = f32_to_bf16_rn(next_norm(st, v_sd));
      }
    }
  }
  std::ofstream ofs(path, std::ios::binary);
  ofs.write("RKV1", 4);
  uint32_t hdr[7] = {T, H_q, H_kv, D, 16U, S, P_cold};
  ofs.write(reinterpret_cast<const char*>(hdr), sizeof(hdr));
  ofs.write(reinterpret_cast<const char*>(Q.data()), Q.size() * 2);
  ofs.write(reinterpret_cast<const char*>(K.data()), K.size() * 2);
  ofs.write(reinterpret_cast<const char*>(V.data()), V.size() * 2);
  std::printf("Wrote %s (H_q=%u H_kv=%u T=%u D=%u P_cold=%u total_pages=%u)\n",
              path.c_str(), H_q, H_kv, T, D, P_cold, H_kv * P_cold);
}

int main(int argc, char** argv) {
  std::string dir = (argc > 1) ? argv[1] : ".";
  write_rkv1(dir + "/synth_qwen2_5_3b_geom_T32772_D128.rkv", 16, 2, 32772, 128, 2026122803ULL);
  write_rkv1(dir + "/synth_qwen2_5_7b_geom_T32772_D128.rkv", 28, 4, 32772, 128, 2026122807ULL);
  return 0;
}
