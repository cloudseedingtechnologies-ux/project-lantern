#include "407_w142_v72_zero_libm_certified_arithmetic_kulisch_rounded_centroid_and_hidden_geometry_engine.hpp"
#include <cstdio>
#include <cstring>
#include <vector>

using namespace qforge_w142_v72;

static double pow2_i(int e) {
  uint64_t b = static_cast<uint64_t>(e + 1023) << 52U;
  double d = 0.0;
  std::memcpy(&d, &b, sizeof(d));
  return d;
}

static void run_w142_router(const char* tag, int T, int P, int sink,
                            const std::vector<float>& K, const std::vector<float>& V,
                            const std::vector<float>& Q) {
  std::vector<std::vector<uint8_t>> pkts;
  const uint32_t flags = qforge_w141_v71::V71_FLAG_SPEC_CERT;
  bool ok_seal = qforge_w141_v71::seal_progressive_wire_packets_v71(T, sink, P, K.data(), V.data(), pkts, flags);
  qforge_w140_v68::ProgressiveWireLinkV68 link(pkts);
  std::vector<double> qd(64);
  for (int i = 0; i < 64; ++i) qd[i] = double(Q[i]);
  RouterV72Config cfg{};
  cfg.tau_rel = 0.1;
  cfg.return_mode = qforge_w141_v71::ReturnQuantModeV71::kReturnFP64;
  RouterV72Result res{};
  bool ok_route = ok_seal && route_progressive_gate_v72(link, T, sink, P, 1, qd.data(), cfg, res);
  double z0 = (res.z_ret.size() >= 64) ? res.z_ret[0] : 0.0;
  int st = res.head_status.empty() ? -1 : int(res.head_status[0]);
  double bw = res.head_budgets.empty() ? -1.0 : res.head_budgets[0].b_weight_hi;
  double ba = res.head_budgets.empty() ? -1.0 : res.head_budgets[0].b_arith_hi;
  double br = res.head_budgets.empty() ? -1.0 : res.head_budgets[0].b_repr_hi;
  std::printf("CARBON_W142 %-24s T=%d P=%d ok=%d status=%d z0=%.17g bw=%.6g ba=%.6g br=%.6g\n",
              tag, T, P, int(ok_route), st, z0, bw, ba, br);
}

int main() {
  // Check exact value of kUnderflowTail expression from 407:876!
  const double raw_min_norm = qforge_w140_v68::bits_to_f64_v68(1ULL << 52U);
  const double buggy_tail = raw_min_norm * 1.0e-308;
  std::printf("LINE876_CHECK min_norm=%.17g buggy_kUnderflowTail=%.17g is_zero=%d\n",
              raw_min_norm, buggy_tail, int(buggy_tail == 0.0));

  // Case A: T=544, P=4 gap = 65536 - 2^-113
  for (auto [T, P] : std::vector<std::pair<int,int>>{{544, 4}, {132, 1}}) {
    std::vector<float> K(size_t(T)*64, 0.0f), V(size_t(T)*64, 0.0f), Q(64, 0.0f);
    Q[0] = 1.0f; Q[1] = float(pow2_i(-50));
    K[64 + 0] = -65536.0f; K[64 + 1] = float(pow2_i(-63));
    V[0] = 1.0f; V[64] = -1.0f; V[128] = -1.0f; V[192] = float(pow2_i(-60));
    run_w142_router(T == 544 ? "gap_65536_T544" : "gap_65536_T132", T, P, 4, K, V, Q);
  }

  // Case B: T=544, P=4 kUnderflowTail K[1,0]=-752, V[1,0]=2^120
  {
    int T = 544, P = 4;
    std::vector<float> K(size_t(T)*64, 0.0f), V(size_t(T)*64, 0.0f), Q(64, 0.0f);
    Q[0] = 1.0f;
    K[64 + 0] = -752.0f;
    V[64 + 0] = float(pow2_i(120));
    run_w142_router("underflow_752_T544", T, P, 4, K, V, Q);
  }
  return 0;
}
