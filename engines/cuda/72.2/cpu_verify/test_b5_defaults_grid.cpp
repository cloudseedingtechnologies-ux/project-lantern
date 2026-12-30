// Build 5 synthetic-wire grid emitter for unmodified Codex Desktop native/verify_defaults.py --strict
#include "feature_e_build5_wire_bridge.hpp"

#include <bit>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

using namespace qforge_v72_2_b5;
using namespace qforge_w141_v71;
static_assert(std::endian::native == std::endian::little);

static void hex(const void* ptr, std::size_t size) {
  const auto data = static_cast<const unsigned char*>(ptr);
  static constexpr char a[] = "0123456789abcdef";
  for (std::size_t i = 0; i < size; ++i) {
    std::putchar(a[data[i] >> 4]);
    std::putchar(a[data[i] & 15]);
  }
}

struct Input {
  const char* name;
  bool constant;
  float key0, key1, amplitude;
};

static constexpr Input cases[] = {
  {"constant_shift", true, 0x1p26f, 0x1p-64f, 1.f},
  {"positive_tail", false, 712.f, 0.f, 0x1p20f},
  {"constant_neutral", true, 0.f, 0x1p-64f, 1.f},
  {"constant_23", true, 0x1p23f, 0x1p-64f, 1.f},
  {"constant_28", true, 0x1p28f, 0x1p-64f, 1.f},
  {"constant_edge", true, 0x1p26f, 0x1p-56f, 1.f},
  {"constant_threshold", true, 0x1p26f, 0.f, 1.f},
  {"uniform", false, 0.f, 0.f, 1.f},
  {"unit_tail", false, 712.f, 0.f, 1.f},
  {"true_zero", false, 712.f, 0.f, 0.f},
  {"tail_704", false, 704.f, 0.f, 0x1p20f},
  {"tail_708", false, 708.f, 0.f, 0x1p20f},
  {"tail_708_half", false, 708.f, 0.5f, 0x1p20f},
  {"tail_708_threequarters", false, 708.f, 0.75f, 0x1p20f},
  {"tail_709", false, 708.f, 1.f, 0x1p20f},
  {"tail_720", false, 720.f, 0.f, 0x1p20f},
  {"tail_744", false, 744.f, 0.f, 0x1p20f},
  {"tail_768", false, 768.f, 0.f, 0x1p20f},
};

int main(int argc, char** argv) {
  const bool grid = (argc == 2 && std::string(argv[1]) == "grid");
  if (argc != 1 && !grid) return 2;
  const int n = 132;
  int count = 0;
  for (const auto& c : cases) {
    if (!grid && count == 2) break;
    ++count;
    std::vector<float> K(64U * n, 0.f), V(64U * n, 0.f), Q(64U, 0.f);
    if (c.constant) {
      Q[0] = 256.f; Q[1] = 0x1p-56f; Q[2] = c.key0;
      K[0] = K[64] = 256.f;
      K[129] = K[193] = c.key1;
      for (int t = 0; t < n; ++t) {
        K[size_t(t) * 64 + 2] = c.key0;
        V[size_t(t) * 64] = 1.f;
      }
    } else {
      Q[0] = 1.f;
      if (c.key0 != 0.f) K[0] = -c.key0;
      if (c.key1 != 0.f) { Q[1] = 1.f; K[1] = -c.key1; }
      V[0] = c.amplitude;
    }
    std::vector<std::vector<std::uint8_t>> packets;
    if (!seal_progressive_wire_packets_v71(n, 4, 1, K.data(), V.data(), packets) || packets.size() != 8) return 3;
    if (grid) {
      std::printf("I %s 132 1 4 ", c.name);
      hex(Q.data(), 64 * sizeof(float));
      std::putchar('\n');
      for (std::size_t i = 0; i < packets.size(); ++i) {
        std::printf("P %zu %zu ", i, packets[i].size());
        hex(packets[i].data(), packets[i].size());
        std::putchar('\n');
      }
      std::vector<double> k(K.begin(), K.end()), q(Q.begin(), Q.end()), center, radius;
      bool uniform = false;
      if (!compute_outward_softmax_weights_b5(n, q.data(), k.data(), 1.0, 0.0, 0.0, center, radius, uniform)) return 4;
      std::printf("W %d ", int(uniform));
      hex(center.data(), n * sizeof(double));
      std::putchar(' ');
      hex(radius.data(), n * sizeof(double));
      std::putchar('\n');
    }
    for (int mode = 0; mode < (grid ? 3 : 1); ++mode) {
      for (int fallback = 1; fallback >= (grid ? 0 : 1); --fallback) {
        qforge_w140_v68::ProgressiveWireLinkV68 link(packets);
        const auto ans = route_synthetic_wire_build5(
            link, 1, 1, Q.data(), 0.1,
            static_cast<DeliveryFormatB5>(mode), fallback != 0, B5_ALL_FEATURES);
        const auto& b = ans.budget;
        if (!grid) {
          std::printf("%s ok=%d status=%d z0=%.17g pre_ceiling=%.17g\n",
                      c.name, int(ans.ok), ans.status, ans.z_deliv[0], b.b_total_pre_hi);
          continue;
        }
        std::printf("R %d %d %d %d %u %u %u %u ",
                    mode, fallback, int(ans.ok), ans.status,
                    ans.fast_heads, ans.tier1a_heads, ans.tier1b_heads, ans.refused_heads);
        const double terms[] = {b.b_repr_hi, b.b_weight_hi, b.b_prog_hi, b.b_arith_hi, b.b_output_hi, b.b_total_pre_hi};
        hex(terms, sizeof(terms));
        if (ans.ok) {
          std::putchar(' ');
          hex(ans.h_pre, 64 * sizeof(double));
          std::putchar(' ');
          hex(ans.z_deliv, 64 * sizeof(double));
        } else {
          std::printf(" - -");
        }
        std::putchar('\n');
      }
    }
    std::fflush(stdout);
  }
  return 0;
}
