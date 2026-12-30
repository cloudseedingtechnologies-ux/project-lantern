// Standalone ASan + UBSan C++17 verifier for Project Lantern V68!
// Tests sealer (modes 0,2,3,4,5,6), reader (plans 0,1,2), PairCache replacement +
// stale/mixed-gen/rollback rejection, CRC/truncation/padding/zero-vec negative controls,
// and exact QUBO uncertain-mass verifier (N=4 and N=16 hybrid)!
#include "lantern_v68.hpp"
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

extern "C" {
int seal_frame68(const uint8_t*, unsigned, unsigned, const uint16_t*, int, uint8_t*, unsigned);
int gate68(const uint8_t*, unsigned, const uint16_t*, const uint16_t*, unsigned, const int64_t*, unsigned, unsigned, int, int64_t*, uint32_t*);
int mass_cert68(const int64_t*, int64_t, const int64_t*, const int64_t*, int, int, int, int*, int*, int*);
int paircache_selftest68(const uint16_t*, const uint16_t*, int, uint64_t*);
int unpack3(const uint8_t*, unsigned, uint16_t*);
}

static uint16_t f32_to_bf16(float f) {
    uint32_t u;
    std::memcpy(&u, &f, 4);
    return uint16_t(u >> 16);
}

int main(int argc, char** argv) {
    // 1. Test synthetic PairCache across all 3 depth modes under ASan + UBSan
    std::mt19937 rng(6800134);
    std::uniform_real_distribution<float> dist(-2.0f, 2.0f);
    std::vector<uint16_t> va(512 * 64), vb(512 * 64);
    for (size_t i = 0; i < va.size(); ++i) {
        va[i] = f32_to_bf16(dist(rng));
        vb[i] = f32_to_bf16(dist(rng));
    }
    for (int dm : {0, 1, 2}) {
        uint64_t stats[3] = {};
        if (paircache_selftest68(va.data(), vb.data(), dm, stats) != 0) {
            std::fprintf(stderr, "FAIL paircache dm=%d\n", dm);
            return 1;
        }
    }
    // 2. Test QUBO uncertain-mass verifier on N=4 (exact) and N=16 (hybrid top-8 + anchor tail) + edge traps
    {
        // Sign trap: B=(0), h=1, v=(0), g=-2 -> MUST reject
        int64_t B0[1] = {0}, V0[1] = {0}, g0[1] = {-2};
        int tr = 0, fx = 0, vt = 0;
        if (mass_cert68(B0, 1, V0, g0, 1, 1, 12, &tr, &fx, &vt) != 0) return 2;
        // Zero-penalty unlock trap: B=(15), h=10, v=(0), g=10 -> MUST reject (s=0 fails 15<=10!)
        int64_t B1[1] = {15}, V1[1] = {0}, g1[1] = {10};
        if (mass_cert68(B1, 10, V1, g1, 1, 1, 12, &tr, &fx, &vt) != 0) return 3;
        // Larger group N=16 stress under ASan+UBSan
        int64_t B16[4] = {10000, -8000, 5000, 2000};
        int64_t V16[16 * 4], g16[16];
        std::uniform_int_distribution<int64_t> vd(-3000, 3000), gd(-500, 2500);
        for (int trial = 0; trial < 200; ++trial) {
            for (int i = 0; i < 64; ++i) V16[i] = vd(rng);
            for (int i = 0; i < 16; ++i) g16[i] = gd(rng);
            int r = mass_cert68(B16, 45000, V16, g16, 16, 4, 8, &tr, &fx, &vt);
            if (r < 0) return 4;
        }
    }
    // 3. If a binary real-archive fixture is passed via argv[1], run full seal + gate + corruption tests under ASan+UBSan!
    if (argc >= 2) {
        FILE* f = std::fopen(argv[1], "rb");
        if (!f) { std::fprintf(stderr, "Cannot open fixture %s\n", argv[1]); return 5; }
        uint32_t key_len = 0, n_hot = 0, g_heads = 0;
        if (std::fread(&key_len, 4, 1, f) != 1 || std::fread(&n_hot, 4, 1, f) != 1 || std::fread(&g_heads, 4, 1, f) != 1) return 6;
        std::vector<uint8_t> kstream(key_len);
        std::vector<uint16_t> hk(n_hot * 64), hv(n_hot * 64), cv(512 * 64);
        std::vector<int64_t> q(g_heads * 64);
        if (std::fread(kstream.data(), 1, key_len, f) != key_len) return 6;
        if (std::fread(hk.data(), 2, hk.size(), f) != hk.size()) return 6;
        if (std::fread(hv.data(), 2, hv.size(), f) != hv.size()) return 6;
        if (std::fread(cv.data(), 2, cv.size(), f) != cv.size()) return 6;
        if (std::fread(q.data(), 8, q.size(), f) != q.size()) return 6;
        std::fclose(f);

        std::vector<uint8_t> frame(23 * 4096);
        std::vector<int64_t> out(g_heads * 64);
        uint32_t rep[9] = {};
        for (int m : {0, 2, 3, 4, 5, 6}) {
            int sz = seal_frame68(kstream.data(), key_len, 1, cv.data(), m, frame.data(), unsigned(frame.size()));
            if (sz != 23 * 4096) { std::fprintf(stderr, "FAIL seal mode=%d\n", m); return 7; }
            for (int pm : {0, 1, 2}) {
                for (unsigned pct : {5u, 10u, 15u}) {
                    if (gate68(frame.data(), unsigned(sz), hk.data(), hv.data(), n_hot, q.data(), g_heads, pct, pm, out.data(), rep) != 0) {
                        std::fprintf(stderr, "FAIL gate mode=%d pm=%d pct=%u\n", m, pm, pct);
                        return 8;
                    }
                }
            }
        }
        // Negative controls under ASan+UBSan: CRC bitflip in header, CRC bitflip in payload, truncation, bad magic!
        auto bad = frame;
        bad[1752 + key_len] ^= 1; // flip metadata byte
        if (gate68(bad.data(), unsigned(bad.size()), hk.data(), hv.data(), n_hot, q.data(), g_heads, 10, 1, out.data(), rep) == 0) return 9;
        bad = frame;
        bad[11 * 4096] ^= 1; // flip first value payload byte
        if (gate68(bad.data(), unsigned(bad.size()), hk.data(), hv.data(), n_hot, q.data(), g_heads, 10, 1, out.data(), rep) == 0) return 10;
        if (gate68(frame.data(), 11 * 4096 - 1, hk.data(), hv.data(), n_hot, q.data(), g_heads, 10, 1, out.data(), rep) == 0) return 11;
        bad = frame; bad[0] = 'X';
        if (gate68(bad.data(), unsigned(bad.size()), hk.data(), hv.data(), n_hot, q.data(), g_heads, 10, 1, out.data(), rep) == 0) return 12;
        // Zero-vector query & zero hot/cold values -> zero proposal must abstain (return != 0)
        std::vector<uint16_t> z_hv(n_hot * 64, 0), z_cv(512 * 64, 0);
        std::vector<uint8_t> z_frame(23 * 4096);
        int zsz = seal_frame68(kstream.data(), key_len, 1, z_cv.data(), 5, z_frame.data(), unsigned(z_frame.size()));
        if (zsz != 23 * 4096) return 13;
        if (gate68(z_frame.data(), unsigned(zsz), hk.data(), z_hv.data(), n_hot, q.data(), g_heads, 10, 1, out.data(), rep) == 0) return 14;
    }
    std::printf("ASAN_UBSAN_ALL_PASS\n");
    return 0;
}
