// bench_desktop_native_cpp.cpp
// Native C++20 Zero-GMP Fixed-Width BigInt41 (2,624-bit, zero heap allocations!)
// Bit-Exact Implementation of Codex Desktop's `algebra.direct`, `algebra.lift` (h=3,4),
// and `integrated.first_term` (positive integral kernel sign test) on node-b CPU!

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

static inline void require_ok(bool c, const char* msg) {
    if (!c) throw std::runtime_error(std::string("Desktop C++ fail-closed: ") + msg);
}

// ============================================================================
// Fixed-Width Signed BigInt (42 x uint64_t = 2,688 bits, strictly > 2,559-bit guard)
// Zero dynamic allocations, zero GMP!
// ============================================================================
struct BigInt {
    static constexpr int N = 42;
    uint64_t w[N]{};
    bool neg = false;

    static BigInt zero() { return BigInt{}; }
    static BigInt from_i64(int64_t v) {
        BigInt r;
        if (v < 0) { r.neg = true; r.w[0] = uint64_t(-(v + 1)) + 1ULL; }
        else { r.w[0] = uint64_t(v); }
        return r;
    }
    static BigInt from_hex(const std::string& s) {
        BigInt r;
        if (s.empty() || s == "0" || s == "-0") return r;
        size_t pos = 0;
        if (s[0] == '-') { r.neg = true; pos = 1; }
        if (pos + 2 <= s.size() && s[pos] == '0' && (s[pos+1] == 'x' || s[pos+1] == 'X')) pos += 2;
        int bit = 0;
        for (size_t i = s.size(); i > pos; --i) {
            char c = s[i - 1];
            uint64_t d = (c >= '0' && c <= '9') ? uint64_t(c - '0')
                       : (c >= 'a' && c <= 'f') ? uint64_t(10 + c - 'a')
                       : uint64_t(10 + c - 'A');
            int limb = bit >> 6;
            int sh = bit & 63;
            require_ok(limb < N, "BigInt hex overflow");
            r.w[limb] |= (d << sh);
            bit += 4;
        }
        r.norm();
        return r;
    }
    inline void norm() {
        bool z = true;
        for (int i = 0; i < N; ++i) if (w[i]) { z = false; break; }
        if (z) neg = false;
    }
    inline bool is_zero() const {
        for (int i = 0; i < N; ++i) if (w[i]) return false;
        return true;
    }
    inline int top_limb() const {
        for (int i = N - 1; i >= 0; --i) if (w[i]) return i;
        return -1;
    }
    inline int bit_length() const {
        int t = top_limb();
        if (t < 0) return 0;
        return t * 64 + (64 - __builtin_clzll(w[t]));
    }
    static int cmp_mag(const BigInt& a, const BigInt& b) {
        for (int i = N - 1; i >= 0; --i) {
            if (a.w[i] != b.w[i]) return (a.w[i] < b.w[i]) ? -1 : 1;
        }
        return 0;
    }
    static BigInt add_mag(const BigInt& a, const BigInt& b) {
        BigInt r;
        unsigned __int128 c = 0;
        for (int i = 0; i < N; ++i) {
            unsigned __int128 s = c + a.w[i] + b.w[i];
            r.w[i] = uint64_t(s);
            c = s >> 64;
        }
        return r;
    }
    static BigInt sub_mag(const BigInt& a, const BigInt& b) { // requires |a| >= |b|
        BigInt r;
        using u128 = unsigned __int128;
        uint64_t borrow = 0;
        for (int i = 0; i < N; ++i) {
            u128 av = a.w[i];
            u128 bv = u128(b.w[i]) + borrow;
            if (av >= bv) { r.w[i] = uint64_t(av - bv); borrow = 0; }
            else { r.w[i] = uint64_t((u128(1) << 64) + av - bv); borrow = 1; }
        }
        return r;
    }
    static BigInt add(const BigInt& a, const BigInt& b) {
        if (a.neg == b.neg) {
            BigInt r = add_mag(a, b);
            r.neg = a.neg;
            r.norm();
            return r;
        }
        int c = cmp_mag(a, b);
        if (c == 0) return zero();
        if (c > 0) { BigInt r = sub_mag(a, b); r.neg = a.neg; r.norm(); return r; }
        BigInt r = sub_mag(b, a); r.neg = b.neg; r.norm(); return r;
    }
    static BigInt sub(const BigInt& a, const BigInt& b) {
        BigInt nb = b;
        if (!nb.is_zero()) nb.neg = !nb.neg;
        return add(a, nb);
    }
    static BigInt mul_u64(const BigInt& a, uint64_t m, bool m_neg = false) {
        BigInt r;
        if (m == 0 || a.is_zero()) return r;
        int ta = a.top_limb();
        using u128 = unsigned __int128;
        u128 c = 0;
        for (int i = 0; i <= ta; ++i) {
            u128 p = u128(a.w[i]) * m + c;
            r.w[i] = uint64_t(p);
            c = p >> 64;
        }
        if (c && ta + 1 < N) r.w[ta + 1] = uint64_t(c);
        r.neg = (a.neg != m_neg);
        r.norm();
        return r;
    }
    static BigInt mul(const BigInt& a, const BigInt& b) {
        BigInt r;
        int ta = a.top_limb(), tb = b.top_limb();
        if (ta < 0 || tb < 0) return r;
        using u128 = unsigned __int128;
        for (int i = 0; i <= ta; ++i) {
            u128 c = 0;
            uint64_t ai = a.w[i];
            if (!ai) continue;
            for (int j = 0; j <= tb && i + j < N; ++j) {
                u128 cur = u128(r.w[i + j]) + u128(ai) * b.w[j] + c;
                r.w[i + j] = uint64_t(cur);
                c = cur >> 64;
            }
            if (c && i + tb + 1 < N) r.w[i + tb + 1] += uint64_t(c);
        }
        r.neg = (a.neg != b.neg);
        r.norm();
        return r;
    }
    static BigInt shl(const BigInt& a, int k) {
        BigInt r;
        if (a.is_zero()) return r;
        int ls = k >> 6, bs = k & 63;
        int ta = a.top_limb();
        for (int i = 0; i <= ta; ++i) {
            int dst = i + ls;
            if (dst < N) r.w[dst] |= (a.w[i] << bs);
            if (bs && dst + 1 < N) r.w[dst + 1] |= (a.w[i] >> (64 - bs));
        }
        r.neg = a.neg;
        r.norm();
        return r;
    }
    static BigInt shr_mag(const BigInt& a, int k) {
        BigInt r;
        if (a.is_zero()) return r;
        int ls = k >> 6, bs = k & 63;
        int ta = a.top_limb();
        for (int i = ls; i <= ta; ++i) {
            int dst = i - ls;
            uint64_t lo = a.w[i] >> bs;
            uint64_t hi = (bs && i + 1 <= ta) ? (a.w[i + 1] << (64 - bs)) : 0ULL;
            r.w[dst] = lo | hi;
        }
        r.neg = false;
        r.norm();
        return r;
    }
    static BigInt abs_val(const BigInt& a) { BigInt r = a; r.neg = false; return r; }
    inline int sign() const { return is_zero() ? 0 : (neg ? -1 : 1); }
    static bool eq(const BigInt& a, const BigInt& b) {
        if (a.neg != b.neg) return false;
        for (int i = 0; i < N; ++i) if (a.w[i] != b.w[i]) return false;
        return true;
    }
};

// ============================================================================
// Exact Centered Transform Matrix (13x13) & Unpacked 6,058-Byte Lift Tables
// ============================================================================
struct LiftTables {
    int64_t trans12[13][13]{};
    // coeff3[r][i] (13 x 39), coeff4[r][i] (13 x 52) — stored as BigInt (<= 88-bit signed!)
    BigInt coeff3[13][39];
    BigInt coeff4[13][52];

    static BigInt decode_le_signed(const uint8_t* p, int width) {
        BigInt r;
        bool neg = (p[width - 1] & 0x80u) != 0;
        uint8_t tmp[16]{};
        if (!neg) {
            std::memcpy(tmp, p, width);
        } else {
            uint16_t carry = 1;
            for (int i = 0; i < width; ++i) {
                uint16_t v = uint16_t(uint8_t(~p[i])) + carry;
                tmp[i] = uint8_t(v & 0xFFu);
                carry = v >> 8;
            }
        }
        for (int i = 0; i < width; ++i) {
            r.w[i >> 3] |= (uint64_t(tmp[i]) << ((i & 7) * 8));
        }
        r.neg = neg;
        r.norm();
        return r;
    }

    void load(const std::string& bin_path, const std::string& trans_path) {
        std::ifstream tfs(trans_path);
        require_ok(bool(tfs), "open trans12");
        for (int r = 0; r < 13; ++r)
            for (int c = 0; c < 13; ++c) tfs >> trans12[r][c];
        std::ifstream bfs(bin_path, std::ios::binary);
        require_ok(bool(bfs), "open map6058");
        std::vector<uint8_t> buf(6058);
        bfs.read(reinterpret_cast<char*>(buf.data()), 6058);
        require_ok(bool(bfs), "read 6058");
        int off = 0;
        for (int r = 0; r < 13; ++r) {
            int first = (38 - r) & 1;
            for (int i = 0; i < 20; ++i) {
                BigInt v = decode_le_signed(&buf[off], 9);
                off += 9;
                if (2 * i + first < 39) coeff3[r][2 * i + first] = v;
            }
        }
        require_ok(off == 2340, "h=3 offset");
        for (int r = 0; r < 13; ++r) {
            int first = (51 - r) & 1;
            for (int i = 0; i < 26; ++i) {
                BigInt v = decode_le_signed(&buf[off], 11);
                off += 11;
                if (2 * i + first < 52) coeff4[r][2 * i + first] = v;
            }
        }
        require_ok(off == 6058, "h=4 offset");
    }
};

static inline int unanimous13(const BigInt c[13]) {
    bool pos = false, neg = false;
    for (int i = 0; i < 13; ++i) {
        int s = c[i].sign();
        if (s > 0) pos = true;
        else if (s < 0) neg = true;
    }
    if (pos && !neg) return 1;
    if (neg && !pos) return -1;
    return 0;
}

// 1. Exact Native C++20 `direct(f, T)` (Centered tanh transform + floored tail!)
static int desktop_direct_cpp(const LiftTables& tbl, const BigInt f[13], const BigInt& T, int T_bitlen_m1) {
    if (T.is_zero()) {
        BigInt s = BigInt::zero();
        for (int i = 0; i < 13; ++i) s = BigInt::add(s, f[i]);
        return s.sign();
    }
    bool any_nz = false;
    for (int i = 0; i < 13; ++i) if (!f[i].is_zero()) { any_nz = true; break; }
    if (!any_nz) return 0;
    int u = unanimous13(f);
    if (u) return u;
    BigInt c[13];
    for (int r = 0; r < 13; ++r) {
        BigInt acc = BigInt::zero();
        for (int j = 0; j < 13; ++j) {
            int64_t m = tbl.trans12[r][j];
            if (m != 0 && !f[j].is_zero()) {
                uint64_t am = (m < 0) ? uint64_t(-m) : uint64_t(m);
                acc = BigInt::add(acc, BigInt::mul_u64(f[j], am, m < 0));
            }
        }
        c[r] = acc;
    }
    u = unanimous13(c);
    if (u) return u;
    int r_sh = 150 - T_bitlen_m1;
    int first_nz = 0;
    while (first_nz < 13 && c[first_nz].is_zero()) ++first_nz;
    BigInt tail = BigInt::zero();
    for (int j = 12; j > first_nz; --j) {
        tail = BigInt::shr_mag(BigInt::add_mag(BigInt::abs_val(c[j]), tail), r_sh);
    }
    if (BigInt::cmp_mag(c[first_nz], tail) > 0) return c[first_nz].sign();
    return 0; // open
}

// 2. Exact Native C++20 `lift(f, T, h)` + `integrated.first_term(seq, T, h)` (2,559-bit guard!)
static int desktop_lift_and_integral_cpp(
    const LiftTables& tbl,
    const BigInt f[13],
    const BigInt& a,
    int k_exp,
    int r_sh,
    int h,
    bool use_integral,
    BigInt out_seq[13]
) {
    static constexpr int LIMIT = 2559;
    static constexpr uint64_t GCD13[13] = {1, 4, 2, 4, 3, 24, 4, 56, 5, 140, 6, 84, 1};
    const int L = 13 * h;

    auto chk = [&](int bits) -> bool { return bits <= LIMIT; };
    auto safe_add = [&](const BigInt& x, const BigInt& y, BigInt& out) -> bool {
        int bx = x.bit_length(), by = y.bit_length();
        int mb = std::max(bx, by) + ((bx && by) ? 1 : 0);
        if (!chk(mb)) return false;
        out = BigInt::add(x, y);
        return true;
    };
    auto safe_mul = [&](const BigInt& x, const BigInt& y, BigInt& out) -> bool {
        int bx = x.bit_length(), by = y.bit_length();
        if (bx && by && !chk(bx + by)) return false;
        out = BigInt::mul(x, y);
        return true;
    };

    BigInt strides[6], squares[6], even[6], odd[6];
    for (int j = 0; j < 6; ++j) {
        if (!safe_mul(a, BigInt::from_i64(j + 1), strides[j])) return 0;
        if (!safe_mul(strides[j], strides[j], squares[j])) return 0;
        if (!safe_add(f[6 + j + 1], f[6 - (j + 1)], even[j])) return 0;
        BigInt nf = f[6 - (j + 1)]; if (!nf.is_zero()) nf.neg = !nf.neg;
        BigInt diff;
        if (!safe_add(f[6 + j + 1], nf, diff)) return 0;
        if (!safe_mul(diff, strides[j], odd[j])) return 0;
    }
    const BigInt& a2 = squares[0];
    BigInt res[13];
    for (int r = 0; r < 13; ++r) res[r] = BigInt::zero();
    BigInt q = BigInt::zero();

    for (int i = 0; i < L; ++i) {
        BigInt* live = (i & 1) ? odd : even;
        if (i > 1) {
            for (int j = 0; j < 6; ++j) {
                BigInt tmp;
                if (!safe_mul(live[j], squares[j], tmp)) return 0;
                live[j] = tmp;
            }
        }
        BigInt t;
        if (i == 0) t = f[6];
        else if (!safe_mul(BigInt::from_i64(i), q, t)) return 0;
        for (int j = 0; j < 6; ++j) {
            BigInt tmp;
            if (!safe_add(t, live[j], tmp)) return 0;
            t = tmp;
        }
        int tb = t.bit_length();
        if (tb && !chk(tb + k_exp)) return 0;
        q = BigInt::shl(t, k_exp);

        for (int r = (L - 1 - i) & 1; r < 13; r += 2) {
            const BigInt& co = (h == 3) ? tbl.coeff3[r][i] : tbl.coeff4[r][i];
            BigInt p1, p2, s;
            if (!safe_mul(a2, res[r], p1)) return 0;
            if (!safe_mul(co, q, p2)) return 0;
            if (!safe_add(p1, p2, s)) return 0;
            res[r] = s;
        }
    }
    for (int r = 0; r < 13; ++r) out_seq[r] = res[r];
    int vote = unanimous13(res);
    if (vote != 0 || !use_integral) return vote;

    // Positive Integral Kernel `first_term(res, T, h)` (EXACT match to contact/integrated.py!)
    int j = -1;
    for (int i = 0; i < 13; ++i) if (!res[i].is_zero()) { j = i; break; }
    if (j < 0) return 0;

    auto coeff_i = [&](int i, BigInt& out) -> bool {
        BigInt g = BigInt::from_i64(int64_t(GCD13[i]));
        BigInt ab = BigInt::abs_val(res[i]);
        BigInt z;
        if (!safe_mul(g, ab, z)) return false;
        if (i & 1) return safe_mul(z, a, out);
        out = z;
        return true;
    };
    BigInt cj, left;
    if (!coeff_i(j, cj)) return 0;
    if (!safe_mul(BigInt::from_i64(L + 1 + j), cj, left)) return 0;
    BigInt right = BigInt::zero();
    BigInt mult = BigInt::from_i64(2 * (j + 1));
    for (int i = 12; i > j; --i) {
        BigInt ci, curr;
        if (!coeff_i(i, ci)) return 0;
        if (!safe_mul(mult, ci, curr)) return 0;
        int cb = curr.bit_length(), rb = right.bit_length();
        if (cb && rb && std::max(cb, rb) >= LIMIT) return 0;
        right = BigInt::shr_mag(BigInt::add_mag(right, curr), r_sh);
    }
    if (BigInt::cmp_mag(left, right) > 0) return res[j].sign();
    return 0;
}

struct CaseRec {
    std::string group;
    BigInt T, a;
    int k_exp = 0, r_sh = 0, T_blm1 = 0, h = 3;
    BigInt f[13];
    int exp_direct = 0, exp_lift = 0, exp_int = 0;
    BigInt exp_seq[13];
};

int main(int argc, char** argv) {
    require_ok(argc >= 5, "usage: bench_desktop_native <map6058> <trans12> <cases.txt> <out.json>");
    LiftTables tbl;
    tbl.load(argv[1], argv[2]);

    std::vector<CaseRec> cases;
    std::ifstream ifs(argv[3]);
    require_ok(bool(ifs), "open cases");
    std::string line;
    while (std::getline(ifs, line)) {
        if (line.empty()) continue;
        std::istringstream iss(line);
        CaseRec c;
        std::string th, ah;
        iss >> c.group >> th >> ah >> c.k_exp >> c.r_sh >> c.T_blm1 >> c.h >> c.exp_direct >> c.exp_lift >> c.exp_int;
        c.T = BigInt::from_hex(th);
        c.a = BigInt::from_hex(ah);
        for (int i = 0; i < 13; ++i) { std::string fh; iss >> fh; c.f[i] = BigInt::from_hex(fh); }
        for (int i = 0; i < 13; ++i) { std::string sh; iss >> sh; c.exp_seq[i] = BigInt::from_hex(sh); }
        cases.push_back(c);
    }
    require_ok(!cases.empty(), "no cases loaded");

    // 1. BIT-EXACT PARITY AUDIT AGAINST DESKTOP PYTHON ON EVERY SINGLE CASE!
    int n_direct_match = 0, n_lift_match = 0, n_int_match = 0, n_seq_exact = 0;
    for (const auto& c : cases) {
        int d_s = desktop_direct_cpp(tbl, c.f, c.T, c.T_blm1);
        require_ok(d_s == c.exp_direct, "direct parity mismatch");
        n_direct_match++;

        BigInt seq_out[13];
        int l_s = desktop_lift_and_integral_cpp(tbl, c.f, c.a, c.k_exp, c.r_sh, c.h, false, seq_out);
        require_ok(l_s == c.exp_lift, "lift parity mismatch");
        n_lift_match++;

        BigInt seq_out2[13];
        int i_s = desktop_lift_and_integral_cpp(tbl, c.f, c.a, c.k_exp, c.r_sh, c.h, true, seq_out2);
        require_ok(i_s == c.exp_int, "integral parity mismatch");
        n_int_match++;

        bool ok_seq = true;
        for (int i = 0; i < 13; ++i) if (!BigInt::eq(seq_out2[i], c.exp_seq[i])) ok_seq = false;
        require_ok(ok_seq, "exact 13-coeff lift sequence mismatch!");
        n_seq_exact++;
    }

    // 2. WARM NATIVE C++20 LATENCY BENCHMARK (median of 11 rotated runs x 50 reps = 550 reps/case!)
    auto bench_fn = [&](const std::string& grp, int mode) -> double {
        // mode 0 = direct (centered tanh), mode 1 = lift only, mode 2 = lift + integral first_term
        std::vector<const CaseRec*> sub;
        for (const auto& c : cases) if (c.group == grp) sub.push_back(&c);
        const int reps = 50;
        std::vector<double> samples;
        volatile int sink = 0;
        for (int run = 0; run < 11; ++run) {
            auto t0 = std::chrono::steady_clock::now();
            for (int r = 0; r < reps; ++r) {
                for (const CaseRec* cp : sub) {
                    if (mode == 0) {
                        sink += desktop_direct_cpp(tbl, cp->f, cp->T, cp->T_blm1);
                    } else {
                        BigInt seq[13];
                        sink += desktop_lift_and_integral_cpp(tbl, cp->f, cp->a, cp->k_exp, cp->r_sh, cp->h, mode == 2, seq);
                    }
                }
            }
            auto t1 = std::chrono::steady_clock::now();
            double us = std::chrono::duration<double, std::micro>(t1 - t0).count() / double(reps * sub.size());
            samples.push_back(us);
        }
        std::sort(samples.begin(), samples.end());
        return samples[samples.size() / 2];
    };

    double p_dir = bench_fn("pressure", 0);
    double p_lift = bench_fn("pressure", 1);
    double p_int = bench_fn("pressure", 2);
    double f_dir = bench_fn("panel_F", 0);
    double f_lift = bench_fn("panel_F", 1);
    double f_int = bench_fn("panel_F", 2);

    std::printf("=== NATIVE C++20 ZERO-GMP DESKTOP SIGN BENCHMARK (node-b CPU, BigInt42 2,688-bit) ===\n");
    std::printf("  Bit-Exact Parity vs Desktop Python: %d/%zu direct | %d/%zu lift | %d/%zu integral | %d/%zu exact 13-limb seq!\n",
                n_direct_match, cases.size(), n_lift_match, cases.size(), n_int_match, cases.size(), n_seq_exact, cases.size());
    std::printf("  Pressure (120 stress polys): direct=%.2f us | lift=%.2f us | lift+integral=%.2f us (integral delta=%.2f us!)\n",
                p_dir, p_lift, p_int, p_int - p_lift);
    std::printf("  Panel F  (256 real polys)  : direct=%.2f us | lift=%.2f us | lift+integral=%.2f us (integral delta=%.2f us!)\n",
                f_dir, f_lift, f_int, f_int - f_lift);

    std::ofstream ofs(argv[4]);
    ofs << std::fixed << std::setprecision(4)
        << "{\n"
        << "  \"benchmark\": \"Native C++20 Zero-GMP BigInt42 Benchmark of Codex Desktop Centered vs Integral Sign Kernels\",\n"
        << "  \"total_cases\": " << cases.size() << ",\n"
        << "  \"bit_exact_parity_direct\": " << n_direct_match << ",\n"
        << "  \"bit_exact_parity_lift\": " << n_lift_match << ",\n"
        << "  \"bit_exact_parity_integral\": " << n_int_match << ",\n"
        << "  \"bit_exact_parity_13coeff_seq\": " << n_seq_exact << ",\n"
        << "  \"native_cpp_median_us_per_call\": {\n"
        << "    \"pressure_120\": {\"direct_centered_us\": " << p_dir << ", \"lift_us\": " << p_lift << ", \"lift_plus_integral_us\": " << p_int << ", \"integral_first_term_overhead_us\": " << (p_int - p_lift) << "},\n"
        << "    \"panel_F_256\":  {\"direct_centered_us\": " << f_dir << ", \"lift_us\": " << f_lift << ", \"lift_plus_integral_us\": " << f_int << ", \"integral_first_term_overhead_us\": " << (f_int - f_lift) << "}\n"
        << "  }\n"
        << "}\n";
    return 0;
}
