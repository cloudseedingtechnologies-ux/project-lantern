#include "lantern_v72_io.hpp"
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <vector>

using namespace qforge_w142_v71;
using namespace qforge_v72;

static double pow2_i(int e) {
  return bits_to_f64(static_cast<uint64_t>(e + 1023) << 52U);
}

static void run_cobalt_v72(const char* tag, int T, int P, int sink,
                           const std::vector<float>& K, const std::vector<float>& V,
                           const std::vector<float>& Q, double exact_y0) {
  const std::string tmp = "/dev/shm/cobalt_w142_check_" + std::string(tag);
  std::error_code ec;
  std::filesystem::create_directories(tmp, ec);
  double y_ref[64]{};
  compute_exact_dense_f64_v72(T, 1, K.data(), V.data(), Q.data(), nullptr, y_ref);
  V72DiskStore ds;
  ds.build(tmp + "/ds", T, sink, P, K.data(), V.data(), false, false, true, true, true, V72_DEFAULT_FLAGS);
  const V72DiskStore* c[1] = {&ds};
  int qc[1] = {0}, qp[1] = {0};
  for (int res : {int(V72ResidencyMode::kHotKColdV), int(V72ResidencyMode::kHotShadowColdKV)}) {
    V72RunConfig cfg{};
    cfg.n_threads = 1; cfg.window_depth = 1; cfg.use_io_uring = 0; cfg.allow_fixed = 0;
    cfg.residency = res; cfg.tau_rel = 0.10; cfg.k_budget_frac = 0.35; cfg.v_safety_scale = 0.88;
    cfg.flags = V72_DEFAULT_FLAGS;
    double y_out[64]{};
    V72QueryTrace tr{};
    V72BenchResult br{};
    bool ok = run_v72_campaign(c, 1, Q.data(), 1, 1, qc, qp, nullptr, nullptr, 0, 1, false,
                               cfg, nullptr, y_out, &tr, br);
    bool within = (exact_y0 != 0.0) ? (fabs_v71(y_out[0] - exact_y0) <= 0.10 * fabs_v71(exact_y0)) : (y_out[0] == 0.0);
    std::printf("COBALT_V72 %-22s mode=%-9s ok=%d fb=%d y_ref=%.6e z0=%.6e exact=%.6e within_10pct=%d WRONG_ACCEPT=%d\n",
                tag, res == 0 ? "HotK" : "HotShadow", int(ok && tr.ok), int(tr.fell_back_dense),
                y_ref[0], y_out[0], exact_y0, int(within), int((ok && tr.ok) && !within));
  }
  std::filesystem::remove_all(tmp, ec);
}

int main() {
  // Note: Cobalt V72 takes pre-scaled Q directly (verified: Q[0]=8 gave 8x gap = 2.218e-16)!
  // 1) Astra 4-entry sign-flip at T=32804 (K[1,0]=-2^-40, V[0,0]=1, V[1,0]=-1)
  {
    int T = 32804, P = 256;
    std::vector<float> K(size_t(T)*64, 0.0f), V(size_t(T)*64, 0.0f), Q(64, 0.0f);
    Q[0] = 1.0f; K[64] = float(-pow2_i(-40)); V[0] = 1.0f; V[64] = -1.0f;
    run_cobalt_v72("four_entry_T32804", T, P, 4, K, V, Q, 2.7725115893565255e-17);
  }
  // 2) Gap = 65536 - 2^-113 at T=544
  {
    int T = 544, P = 4;
    std::vector<float> K(size_t(T)*64, 0.0f), V(size_t(T)*64, 0.0f), Q(64, 0.0f);
    Q[0] = 1.0f; Q[1] = float(pow2_i(-50));
    K[64] = -65536.0f; K[65] = float(pow2_i(-63));
    V[0] = 1.0f; V[64] = -1.0f; V[128] = -1.0f; V[192] = float(pow2_i(-60));
    run_cobalt_v72("gap_65536_T544", T, P, 4, K, V, Q, 1.5973512670136346e-21);
  }
  // 3) Underflow tail K[1,0]=-752, V[1,0]=2^120 at T=544
  {
    int T = 544, P = 4;
    std::vector<float> K(size_t(T)*64, 0.0f), V(size_t(T)*64, 0.0f), Q(64, 0.0f);
    Q[0] = 1.0f; K[64] = -752.0f; V[64] = float(pow2_i(120));
    run_cobalt_v72("underflow_752_T544", T, P, 4, K, V, Q, 6.300126342168944e-294);
  }
  return 0;
}
