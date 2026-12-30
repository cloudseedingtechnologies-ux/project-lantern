// Build 5 synthetic-wire grid emitter for unmodified Codex Desktop native/verify_router.py --strict
#include "feature_e_build5_wire_bridge.hpp"

#include <bit>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

using namespace qforge_v72_2_b5;
using namespace qforge_w141_v71;
static_assert(std::endian::native == std::endian::little);

static void hex(const void* data, std::size_t size) {
  const auto b = static_cast<const unsigned char*>(data);
  static constexpr char alphabet[] = "0123456789abcdef";
  for (std::size_t i = 0; i < size; ++i) {
    std::putchar(alphabet[b[i] >> 4]);
    std::putchar(alphabet[b[i] & 15]);
  }
}

static float power(int e) {
  return std::bit_cast<float>(std::uint32_t(e + 127) << 23);
}

struct Case {
  const char* name;
  int tokens, pages, gap_k;
  float signal, paired;
  bool translate = false;
};

static constexpr Case cases[] = {
  {"near_pair", 544, 4, 120, 1.f, 0x1p65f},
  {"near_constant", 544, 4, 120, 1.f, 0.f},
  {"near_unit_pair", 544, 4, 120, 0x1p-48f, 1.f},
  {"near_translated", 544, 4, 120, 1.f, 0x1p65f, true},
  {"near_one_page", 132, 1, 120, 0x1p-48f, 1.f, true},
  {"first_carry", 544, 4, 113, 1.f, 0x1p65f},
  {"last_exact", 544, 4, 112, 1.f, 0x1p65f},
  {"at_threshold", 544, 4, 0, 1.f, 0x1p65f},
  {"divider_constant", 32804, 256, -1, 1.f, 0.f},
  {"divider_pair", 32804, 256, -1, 1.f, 0x1p65f},
  {"sum_constant", 65537, 511, -2, 1.f, 0.f},
  {"sum_pair", 65537, 511, -2, 1.f, 0x1p65f},
};

static int execute(const Case& c, bool grid) {
  const int T = c.tokens, pages = c.pages, sink = 4;
  std::vector<float> k(size_t(T) * 64, 0.f), v(size_t(T) * 64, 0.f), q(64, 0.f);
  for (int t = 0; t < T; ++t) v[size_t(t) * 64] = c.signal;
  v[1] = c.paired;
  if (c.paired != 0.f) v[65] = -c.paired;
  if (c.gap_k >= 0) {
    q[0] = 256.f;
    q[1] = 0x1p-56f;
    if (c.translate) k[0] = k[64] = 256.f;
    else for (int t = 2; t < T; ++t) k[size_t(t) * 64] = -256.f;
    if (c.gap_k > 0) k[129] = k[193] = power(56 - c.gap_k);
  } else {
    q[0] = 1.f;
    k[128] = (c.gap_k == -1) ? -1.f : -0x1p-120f;
  }
  for (const auto* x : {&k, &v, &q})
    for (float y : *x) if ((std::bit_cast<std::uint32_t>(y) & 65535U) != 0U) return 3;
  std::vector<std::vector<std::uint8_t>> packets;
  const bool trailer = (pages == 4);
  if (!seal_progressive_wire_packets_v71(T, sink, pages, k.data(), v.data(), packets, trailer,
                                         trailer ? GramTrailerModeV71::kGramTrailer174Bu8
                                                 : GramTrailerModeV71::kNoGramTrailer0B)) return 4;
  if (packets.size() != std::size_t(1 + 7 * pages + int(trailer))) return 5;
  for (int p = 1; p < pages; ++p)
    for (int j = 0; j < 7; ++j)
      if (packets[1 + 7 * p + j] != packets[1 + j]) return 6;
  std::printf("I %s %d %d %d ", c.name, T, pages, sink);
  hex(q.data(), sizeof(float) * 64);
  std::putchar('\n');
  if (grid) {
    for (int i = 0; i < 8 + int(trailer); ++i) {
      const auto& packet = (i == 8) ? packets.back() : packets[i];
      std::printf("P %d %zu ", i, packet.size());
      hex(packet.data(), packet.size());
      std::putchar('\n');
    }
  }
  for (int mode = 0; mode < (grid ? 3 : 1); ++mode) {
    for (int fallback = 1; fallback >= (grid ? 0 : 1); --fallback) {
      qforge_w140_v68::ProgressiveWireLinkV68 link(packets);
      const auto ans = route_synthetic_wire_build5(
          link, 1, pages, q.data(), 0.1,
          static_cast<DeliveryFormatB5>(mode), fallback != 0, B5_ALL_FEATURES);
      const auto& b = ans.budget;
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
  return 0;
}

int main(int argc, char** argv) {
  const bool grid = (argc == 2 && std::string(argv[1]) == "grid");
  if (argc != 1 && !grid) return 2;
  for (const Case& c : cases) {
    int rc = execute(c, grid);
    if (rc) return rc;
    if (!grid) break;
  }
  return 0;
}
