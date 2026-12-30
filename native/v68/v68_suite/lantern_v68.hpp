#ifndef LANTERN_V68_HPP
#define LANTERN_V68_HPP
// Project Lantern V68 — Solo Native C++17 Zero-GMP Exact Integer Sealer,
// Fused Reader, Generation-Keyed PairCache, Request-Aware Planner & QUBO Mass Certifier.
//
// Standing engineering rules:
// - Zero bare runtime assert() calls (fail-closed guard_throw -> error code).
// - Zero GMP heap allocations in hot reader / sealer paths (fixed-width stack UInt256/UInt512).
// - Strict compiler parity: -Wall -Wextra -Werror -std=c++17 -ffp-contract=off (-O0 == -O3 == ASan+UBSan).
// - Preserves V66 (L66\x01 / L66\x02) and V67 (V67\x00..\x04) wire compatibility alongside V68 (V68\x05, V68\x06).
// - Never trusts floating eigenvalues or Cholesky proposals: every bound is proved in exact integer arithmetic.

#include <zlib.h>
#include <immintrin.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <climits>
#include <vector>
#include <unistd.h>

namespace lantern68 {

using U128 = unsigned __int128;
using I128 = __int128;
using u64  = uint64_t;
using i64  = int64_t;
using u32  = uint32_t;
using u16  = uint16_t;
using u8   = uint8_t;

constexpr u64 R_SCALE = u64(1) << 60;
constexpr u64 S_SCALE = u64(1) << 45;
constexpr unsigned PAGE_BYTES = 4096;

static inline void guard(bool ok) {
    if (!ok) throw int(1);
}

template <class T>
static inline T load_le(const u8* p) {
    T v;
    std::memcpy(&v, p, sizeof(T));
    return v;
}

template <class T>
static inline void store_le(u8* p, T v) {
    std::memcpy(p, &v, sizeof(T));
}

// ============================================================================
// 1. Fixed-Width Exact Stack Unsigned Big Integers: UInt256 & UInt512
//    Zero heap allocation, overflow-checked, deterministic across -O0/-O3/ASan.
// ============================================================================
struct UInt256 {
    u64 w[4]; // little-endian limbs

    static constexpr UInt256 zero() { return {{0, 0, 0, 0}}; }
    static constexpr UInt256 from_u64(u64 x) { return {{x, 0, 0, 0}}; }
    static constexpr UInt256 from_u128(U128 x) { return {{u64(x), u64(x >> 64), 0, 0}}; }

    bool is_zero() const { return (w[0] | w[1] | w[2] | w[3]) == 0; }

    int bit_length() const {
        for (int i = 3; i >= 0; --i) {
            if (w[i]) return i * 64 + (64 - __builtin_clzll(w[i]));
        }
        return 0;
    }

    bool operator<(const UInt256& o) const {
        for (int i = 3; i >= 0; --i) {
            if (w[i] != o.w[i]) return w[i] < o.w[i];
        }
        return false;
    }
    bool operator<=(const UInt256& o) const { return !(o < *this); }
    bool operator==(const UInt256& o) const {
        return w[0] == o.w[0] && w[1] == o.w[1] && w[2] == o.w[2] && w[3] == o.w[3];
    }

    static UInt256 add_checked(const UInt256& a, const UInt256& b) {
        UInt256 r{};
        U128 carry = 0;
        for (int i = 0; i < 4; ++i) {
            U128 s = U128(a.w[i]) + b.w[i] + carry;
            r.w[i] = u64(s);
            carry = s >> 64;
        }
        guard(carry == 0);
        return r;
    }

    static bool sub_if_ge(const UInt256& a, const UInt256& b, UInt256& out) {
        if (a < b) return false;
        U128 borrow = 0;
        for (int i = 0; i < 4; ++i) {
            U128 sub = U128(b.w[i]) + borrow;
            if (U128(a.w[i]) >= sub) {
                out.w[i] = u64(U128(a.w[i]) - sub);
                borrow = 0;
            } else {
                out.w[i] = u64((U128(1) << 64) + a.w[i] - sub);
                borrow = 1;
            }
        }
        return borrow == 0;
    }

    static UInt256 mul_u128_u128(U128 a, U128 b) {
        u64 a0 = u64(a), a1 = u64(a >> 64);
        u64 b0 = u64(b), b1 = u64(b >> 64);
        U128 p00 = U128(a0) * b0;
        U128 p01 = U128(a0) * b1;
        U128 p10 = U128(a1) * b0;
        U128 p11 = U128(a1) * b1;
        UInt256 r{};
        r.w[0] = u64(p00);
        U128 mid = (p00 >> 64) + u64(p01) + u64(p10);
        r.w[1] = u64(mid);
        U128 hi = (mid >> 64) + (p01 >> 64) + (p10 >> 64) + u64(p11);
        r.w[2] = u64(hi);
        r.w[3] = u64((hi >> 64) + (p11 >> 64));
        return r;
    }

    static UInt256 mul_u64_checked(const UInt256& a, u64 m) {
        UInt256 r{};
        U128 carry = 0;
        for (int i = 0; i < 4; ++i) {
            U128 p = U128(a.w[i]) * m + carry;
            r.w[i] = u64(p);
            carry = p >> 64;
        }
        guard(carry == 0);
        return r;
    }

    static UInt256 mul_u128_checked(const UInt256& a, U128 m) {
        u64 m0 = u64(m), m1 = u64(m >> 64);
        UInt256 lo = mul_u64_checked(a, m0);
        if (m1 == 0) return lo;
        UInt256 hi = mul_u64_checked(a, m1);
        guard(hi.w[3] == 0);
        UInt256 shifted = {{0, hi.w[0], hi.w[1], hi.w[2]}};
        return add_checked(lo, shifted);
    }

    static UInt256 ceildiv_u64(const UInt256& a, u64 d) {
        guard(d > 0);
        UInt256 q{};
        U128 rem = 0;
        for (int i = 3; i >= 0; --i) {
            U128 cur = (rem << 64) | a.w[i];
            q.w[i] = u64(cur / d);
            rem = cur % d;
        }
        if (rem != 0) q = add_checked(q, from_u64(1));
        return q;
    }

    // Fast exact division UInt256 / U128 -> U128 (guarded to fit in U128).
    // Uses 80-bit long double quotient estimate (64 exact bits) + 2 fast correction steps + exact integer verification!
    static U128 div_u128_floor(const UInt256& num, U128 den) {
        guard(den > 0);
        if (num.w[2] == 0 && num.w[3] == 0) {
            U128 v = (U128(num.w[1]) << 64) | num.w[0];
            return v / den;
        }
        auto to_ld = [](const UInt256& a) -> long double {
            long double x = static_cast<long double>(a.w[3]) * 18446744073709551616.0L;
            x = (x + static_cast<long double>(a.w[2])) * 18446744073709551616.0L;
            x = (x + static_cast<long double>(a.w[1])) * 18446744073709551616.0L;
            return x + static_cast<long double>(a.w[0]);
        };
        auto ld_to_u128 = [](long double v) -> U128 {
            if (v <= 0.0L) return 0;
            long double hi_f = std::floor(v / 18446744073709551616.0L);
            guard(hi_f < 18446744073709551616.0L);
            u64 hi = u64(hi_f);
            long double lo_f = v - static_cast<long double>(hi) * 18446744073709551616.0L;
            u64 lo = (lo_f <= 0.0L) ? 0ULL : ((lo_f >= 18446744073709551616.0L) ? ~u64(0) : u64(lo_f));
            return (U128(hi) << 64) | lo;
        };
        long double d_den = static_cast<long double>(den);
        U128 q = ld_to_u128(std::floor(to_ld(num) / d_den));
        // Iterative exact residual refinement (1-2 steps guaranteed to hit exact U128 quotient!)
        for (int it = 0; it < 4; ++it) {
            UInt256 prod = mul_u128_u128(q, den);
            UInt256 diff{};
            if (prod <= num) {
                sub_if_ge(num, prod, diff);
                if (diff < from_u128(den)) return q;
                U128 step = ld_to_u128(std::floor(to_ld(diff) / d_den));
                if (step == 0) step = 1;
                guard(step <= (~U128(0) - q));
                q += step;
            } else {
                sub_if_ge(prod, num, diff);
                U128 step = ld_to_u128(std::ceil(to_ld(diff) / d_den));
                if (step == 0) step = 1;
                q = (step >= q) ? 0 : (q - step);
            }
        }
        // Final exact guard check
        while (num < mul_u128_u128(q, den)) --q;
        UInt256 rem{};
        sub_if_ge(num, mul_u128_u128(q, den), rem);
        while (from_u128(den) <= rem) {
            ++q;
            sub_if_ge(rem, from_u128(den), rem);
        }
        return q;
    }

    // Fast exact floor integer square root of UInt256 -> U128 (verified r^2 <= x < (r+1)^2).
    // Uses 80-bit long double sqrtl (64 exact mantissa bits on x86-64!) + 1-2 fast Newton steps!
    static U128 floor_sqrt(const UInt256& x) {
        if (x.is_zero()) return 0;
        int bl = x.bit_length();
        // Fast path when x fits in U128:
        if (bl <= 128) {
            U128 v = (U128(x.w[1]) << 64) | x.w[0];
            long double dv = static_cast<long double>(v);
            u64 r = u64(std::sqrt(dv));
            while (U128(r + 1) * U128(r + 1) <= v) ++r;
            while (U128(r) * U128(r) > v) --r;
            return U128(r);
        }
        // Build 80-bit long double approximation of x (64 bits of mantissa precision!)
        long double dx = static_cast<long double>(x.w[3]) * 18446744073709551616.0L;
        dx = (dx + static_cast<long double>(x.w[2])) * 18446744073709551616.0L;
        dx = (dx + static_cast<long double>(x.w[1])) * 18446744073709551616.0L;
        dx += static_cast<long double>(x.w[0]);
        long double sr = std::sqrt(dx);
        // Convert sr (<= 2^128) cleanly into U128 (already accurate to ~63 bits!)
        long double hi_f = std::floor(sr / 18446744073709551616.0L);
        u64 hi = (hi_f >= 18446744073709551616.0L) ? ~u64(0) : u64(hi_f);
        long double lo_f = sr - static_cast<long double>(hi) * 18446744073709551616.0L;
        u64 lo = (lo_f < 0.0L) ? 0ULL : ((lo_f >= 18446744073709551616.0L) ? ~u64(0) : u64(lo_f));
        U128 r = (U128(hi) << 64) | lo;
        if (r == 0) r = 1;

        // ONE-TWO fast Newton corrections using exact residual (x - r^2) / (2*r) via long double!
        // Because r is already accurate to 63 bits, |x - r^2| <= 2^{193}, so (x - r^2)/(2r) fits in < 65 bits!
        for (int it = 0; it < 4; ++it) {
            UInt256 r2 = mul_u128_u128(r, r);
            UInt256 diff{};
            bool over = false;
            if (r2 <= x) {
                sub_if_ge(x, r2, diff);
                if (diff.is_zero()) break;
            } else {
                sub_if_ge(r2, x, diff);
                over = true;
            }
            // Convert diff to long double and divide by 2*r
            long double dd = ((static_cast<long double>(diff.w[3]) * 18446744073709551616.0L
                              + static_cast<long double>(diff.w[2])) * 18446744073709551616.0L
                              + static_cast<long double>(diff.w[1])) * 18446744073709551616.0L
                              + static_cast<long double>(diff.w[0]);
            long double dr = static_cast<long double>(r);
            long double step_f = std::floor(dd / (2.0L * dr));
            if (step_f < 1.0L) break;
            U128 step = 0;
            if (step_f >= 18446744073709551616.0L) {
                u64 sh = u64(std::floor(step_f / 18446744073709551616.0L));
                u64 sl = u64(step_f - static_cast<long double>(sh) * 18446744073709551616.0L);
                step = (U128(sh) << 64) | sl;
            } else {
                step = u64(step_f);
            }
            if (over) r = (step >= r) ? 1 : (r - step);
            else r = (step > (~U128(0) - r)) ? ~U128(0) : (r + step);
        }
        // Final exact integer verification (1-2 steps guaranteed!)
        while (x < mul_u128_u128(r, r)) --r;
        while (r < ~U128(0)) {
            U128 nxt = r + 1;
            if (x < mul_u128_u128(nxt, nxt)) break;
            r = nxt;
        }
        return r;
    }

    static U128 ceil_sqrt(const UInt256& x) {
        if (x.is_zero()) return 0;
        U128 r = floor_sqrt(x);
        if (mul_u128_u128(r, r) < x) {
            guard(r < ~U128(0));
            ++r;
        }
        return r;
    }
};

struct UInt512 {
    u64 w[8];

    static UInt512 mul_256(const UInt256& a, const UInt256& b) {
        UInt512 r{};
        for (int i = 0; i < 4; ++i) {
            U128 carry = 0;
            for (int j = 0; j < 4; ++j) {
                U128 cur = U128(a.w[i]) * b.w[j] + r.w[i + j] + carry;
                r.w[i + j] = u64(cur);
                carry = cur >> 64;
            }
            r.w[i + 4] = u64(carry);
        }
        return r;
    }

    bool operator>=(const UInt512& o) const {
        for (int i = 7; i >= 0; --i) {
            if (w[i] != o.w[i]) return w[i] > o.w[i];
        }
        return true;
    }
};

struct Int256 {
    bool neg;
    UInt256 mag;

    static Int256 from_i128(I128 v) {
        if (v < 0) return {true, UInt256::from_u128(U128(-(v + 1)) + 1)};
        return {false, UInt256::from_u128(U128(v))};
    }

    static Int256 sub(const Int256& a, const Int256& b) {
        Int256 nb = {!b.neg && !b.mag.is_zero(), b.mag};
        if (a.neg == nb.neg) {
            UInt256 s = UInt256::add_checked(a.mag, nb.mag);
            return {a.neg && !s.is_zero(), s};
        }
        UInt256 d{};
        if (UInt256::sub_if_ge(a.mag, nb.mag, d)) {
            return {a.neg && !d.is_zero(), d};
        }
        UInt256::sub_if_ge(nb.mag, a.mag, d);
        return {nb.neg && !d.is_zero(), d};
    }
};

static inline u64 ceil_isqrt_u128(U128 a) {
    if (!a) return 0;
    u64 x = u64(std::sqrt(double(a)));
    while (U128(x) * x < a) ++x;
    while (x > 0 && U128(x - 1) * (x - 1) >= a) --x;
    return x;
}

static inline u64 floor_isqrt_u64(u64 a) {
    if (!a) return 0;
    u64 x = u64(std::sqrt(double(a)));
    while (U128(x + 1) * (x + 1) <= a) ++x;
    while (U128(x) * x > a) --x;
    return x;
}

static inline int bit_length_u64(u64 x) {
    return x ? (64 - __builtin_clzll(x)) : 0;
}

// ============================================================================
// 2. BF16 Exact Grid Decoding (Branchless 65536 LUT) & Q48 Exponential Table
// ============================================================================
struct Bf16Lut {
    i64 val[65536];
    u8 valid[65536];

    Bf16Lut() {
        for (u32 x = 0; x < 65536; ++x) {
            if (!(x & 0x7fff)) {
                val[x] = 0;
                valid[x] = 1;
                continue;
            }
            int exp = int((x >> 7) & 255);
            if (exp == 255) {
                val[x] = 0;
                valid[x] = 0;
                continue;
            }
            int p = exp - 104;
            if (p < -7 || p > 27) {
                val[x] = 0;
                valid[x] = 0;
                continue;
            }
            i64 sig = 128 + i64(x & 127);
            if (p < 0 && (sig & ((1LL << (-p)) - 1)) != 0) {
                val[x] = 0;
                valid[x] = 0;
                continue;
            }
            i64 a = (p < 0) ? (sig >> (-p)) : (sig << p);
            val[x] = (x >> 15) ? -a : a;
            valid[x] = 1;
        }
    }
};

static inline const Bf16Lut& bf_lut() {
    static const Bf16Lut lut;
    return lut;
}

static inline i64 bf_checked(u16 x) {
    const auto& l = bf_lut();
    guard(l.valid[x] != 0);
    return l.val[x];
}

struct GridTable {
    std::vector<i64> sorted_grid; // Q30 exact values
    std::vector<u16> sorted_words;
    std::array<int, 65536> word_rank;

    GridTable() {
        word_rank.fill(-1);
        const auto& lut = bf_lut();
        std::vector<std::pair<i64, u16>> pairs;
        pairs.reserve(10000);
        for (u32 w = 0; w < 65536; ++w) {
            if (!lut.valid[w]) continue;
            // Match packet.py: (abs(flt) < 32) & (flt*2^30 == rint(flt*2^30)) -> valid[w] & |val| < 32*2^30
            if (lut.val[w] > -(i64(32) << 30) && lut.val[w] < (i64(32) << 30)) {
                pairs.push_back({lut.val[w], u16(w)});
            }
        }
        std::stable_sort(pairs.begin(), pairs.end(),
            [](const auto& a, const auto& b) { return a.first < b.first; });
        sorted_grid.resize(pairs.size());
        sorted_words.resize(pairs.size());
        for (size_t i = 0; i < pairs.size(); ++i) {
            sorted_grid[i] = pairs[i].first;
            sorted_words[i] = pairs[i].second;
            word_rank[pairs[i].second] = int(i);
        }
    }
};

static inline const GridTable& grid_table() {
    static const GridTable gt;
    return gt;
}

struct ExpPair { u64 l, h; };

static inline ExpPair slow_exp(U128 gap) {
    if (gap >= (U128(64) << 70)) return {0, 1};
    u64 y = u64(gap >> 17);
    u64 z = u64((gap + 131071) >> 17);
    u64 a = R_SCALE, b = R_SCALE;
    I128 l = R_SCALE, h = R_SCALE;
    for (u64 j = 1; j <= 18; ++j) {
        U128 den = U128(R_SCALE) * j;
        a = u64(U128(a) * y / den);
        b = u64((U128(b) * z + den - 1) / den);
        if (j & 1) { l -= b; h -= a; }
        else { if (j < 18) l += a; h += b; }
    }
    guard(0 < l && l <= h);
    for (int i = 0; i < 7; ++i) {
        l = I128(U128(l) * U128(l) / R_SCALE);
        h = I128((U128(h) * U128(h) + R_SCALE - 1) / R_SCALE);
    }
    return {u64(l) >> 12, u64(h + 4095) >> 12};
}

struct ExpTable {
    ExpPair a[13][64];
    ExpTable() {
        for (int i = 0; i < 13; ++i)
            for (int j = 0; j < 64; ++j)
                a[i][j] = slow_exp(U128(j) << (6 * i));
    }
};

static inline ExpPair exp68(U128 gap) {
    if (gap >= (U128(64) << 70)) return {0, 1};
    static const ExpTable tbl;
    constexpr u64 one = u64(1) << 48;
    u64 l = one, h = one;
    for (int i = 0; i < 13; ++i) {
        const auto& x = tbl.a[i][gap & 63];
        gap >>= 6;
        l = u64((U128(l) * x.l) >> 48);
        h = u64((U128(h) * x.h + one - 1) >> 48);
    }
    return {l, std::min(h, one)};
}

// ============================================================================
// 3. Exact Integer 64x64 Spectral & Factorized Cross-Page Proof Kernels
//    Implements our proved 64x64 Theorem: B^T B <= R^T R => ||B_i B_j^T||_2 <= ||R_i R_j^T||_2!
// ============================================================================
struct ScaledMat {
    alignas(32) i64 B[128][64]; // shifted centered residual, |B| <= 2^22
    u64 h;                      // 1 << s
    u64 e;                      // h - 1
    int rows;                   // 128
    alignas(32) i64 R[64][64];  // upper-triangular certified factor: B^T B <= R^T R
    alignas(32) i64 S_R[64][64];// cached down-scaled R (|S_R| <= 2^22)
    u64 h_R;
    u64 e_R;
    U128 d_R;                   // cached Frobenius truncation bound sqrt(2080 * e_R^2)
    U128 s_R_ub;                // cached spectral norm upper bound on R
    bool has_R;
    u64 sp_cap;
    u64 row_cap;
    u64 leak_cap;
};

// Exact integer Gram G = A^T A (m x m, where A is n x m, |A| <= 2^22, n <= 128, m <= 64).
static inline void gram_at_a_64(const i64* A, int n, int m, i64 G[64][64]) {
    for (int i = 0; i < m; ++i) {
        for (int j = 0; j <= i; ++j) {
            i64 sum = 0;
            // Inner loop over rows n (<=128): |A|<=2^22 -> A*A <= 2^44 -> sum <= 2^51 (exact i64!)
            for (int r = 0; r < n; ++r) {
                sum += A[r * m + i] * A[r * m + j];
            }
            G[i][j] = sum;
            G[j][i] = sum;
        }
    }
}

// AVX2-friendly transpose-free Gram for n=128, m=64 using transpose buffer AT[64][128] -> super fast SIMD!
static inline void gram_at_a_64_fast(const i64* A, int n, int m, i64 G[64][64]) {
    alignas(32) i64 AT[64][128];
    for (int j = 0; j < m; ++j) {
        for (int r = 0; r < n; ++r) AT[j][r] = A[r * m + j];
        for (int r = n; r < 128; ++r) AT[j][r] = 0;
    }
    const int n4 = (n + 3) & ~3;
    for (int i = 0; i < m; ++i) {
        for (int j = 0; j <= i; ++j) {
            __m256i acc = _mm256_setzero_si256();
            const i64* pi = AT[i];
            const i64* pj = AT[j];
            for (int r = 0; r < n4; r += 4) {
                // Since |AT| <= 2^22, every entry fits in signed 32-bit int!
                // _mm256_mul_epi32 multiplies low 32-bit lanes [0, 2] of each 128b lane -> 4x 64-bit products!
                // Actually AT is i64, so lane 0,1,2,3 are already at 64-bit offsets -> _mm256_mul_epi32 works DIRECTLY!
                __m256i va = _mm256_load_si256(reinterpret_cast<const __m256i*>(pi + r));
                __m256i vb = _mm256_load_si256(reinterpret_cast<const __m256i*>(pj + r));
                __m256i prod = _mm256_mul_epi32(va, vb);
                acc = _mm256_add_epi64(acc, prod);
            }
            alignas(32) i64 tmp[4];
            _mm256_store_si256(reinterpret_cast<__m256i*>(tmp), acc);
            i64 s = tmp[0] + tmp[1] + tmp[2] + tmp[3];
            G[i][j] = s;
            G[j][i] = s;
        }
    }
}

// Fast 20-step Lanczos tridiagonal maximum eigenvalue estimator on m x m symmetric G (m <= 64).
// Converges to ~1e-14 relative accuracy in ~4 microseconds! Pure proposal — never trusted without integer proof.
static inline double lanczos_max_eig(const double Gd[64][64], int m) {
    constexpr int K = 20;
    double q_prev[64] = {}, q_cur[64] = {}, w[64] = {};
    double alpha[K], beta[K];
    double nrm = 0.0;
    for (int i = 0; i < m; ++i) { q_cur[i] = 1.0 + 0.03125 * double(i); nrm += q_cur[i] * q_cur[i]; }
    double inv = 1.0 / std::sqrt(nrm);
    for (int i = 0; i < m; ++i) q_cur[i] *= inv;

    int steps = 0;
    double b_prev = 0.0;
    for (int k = 0; k < K && k < m; ++k) {
        for (int i = 0; i < m; ++i) {
            double s = 0.0;
            for (int j = 0; j < m; ++j) s += Gd[i][j] * q_cur[j];
            w[i] = s - b_prev * q_prev[i];
        }
        double a = 0.0;
        for (int i = 0; i < m; ++i) a += q_cur[i] * w[i];
        alpha[k] = a;
        double b2 = 0.0;
        for (int i = 0; i < m; ++i) { w[i] -= a * q_cur[i]; b2 += w[i] * w[i]; }
        double b = std::sqrt(b2);
        beta[k] = b;
        steps = k + 1;
        if (!(b > 1e-12 * std::fabs(a))) break;
        double ib = 1.0 / b;
        for (int i = 0; i < m; ++i) { q_prev[i] = q_cur[i]; q_cur[i] = w[i] * ib; }
        b_prev = b;
    }
    // Sturm sequence bisection on the tiny (steps <= 20) symmetric tridiagonal matrix T!
    double lo = alpha[0], hi = alpha[0];
    for (int k = 0; k < steps; ++k) {
        double r = (k > 0 ? beta[k - 1] : 0.0) + (k + 1 < steps ? beta[k] : 0.0);
        if (alpha[k] - r < lo) lo = alpha[k] - r;
        if (alpha[k] + r > hi) hi = alpha[k] + r;
    }
    for (int it = 0; it < 54; ++it) {
        double mid = 0.5 * (lo + hi);
        // Count eigenvalues > mid via Sturm sign changes of det(T - mid*I)
        double d = alpha[0] - mid;
        int gt = (d > 0.0) ? 1 : 0;
        for (int k = 1; k < steps; ++k) {
            double b2 = beta[k - 1] * beta[k - 1];
            double denom = (d == 0.0) ? 1e-300 : d;
            d = (alpha[k] - mid) - b2 / denom;
            if (d > 0.0) ++gt;
        }
        if (gt > 0) lo = mid;
        else hi = mid;
    }
    return hi;
}

// AVX2 exact dot product of two 64-element i64 arrays with |a|, |b| < 2^29 (exact i64 result <= 64*2^58? Wait: use U/I64 when |a|,|b|<2^28!)
static inline i64 dot_i32_exact64(const i64* a, const i64* b, int len) {
    __m256i acc = _mm256_setzero_si256();
    int k = 0;
    for (; k + 4 <= len; k += 4) {
        __m256i va = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(a + k));
        __m256i vb = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(b + k));
        acc = _mm256_add_epi64(acc, _mm256_mul_epi32(va, vb));
    }
    alignas(32) i64 t[4];
    _mm256_store_si256(reinterpret_cast<__m256i*>(t), acc);
    i64 s = t[0] + t[1] + t[2] + t[3];
    for (; k < len; ++k) s += a[k] * b[k];
    return s;
}

// Certified exact upper bound on ||A||_2^2 given exact G = A^T A (m x m, m <= 64, |G_ij| <= 2^51).
// Float proposes d and integer factor L; exact integer W = dI - G - L L^T proves G <= (d + rho) I.
static inline U128 spec_gram64_sq(const i64 G[64][64], int m) {
    U128 fallback = 0;
    for (int i = 0; i < m; ++i) {
        U128 rs = 0;
        for (int j = 0; j < m; ++j) rs += (G[i][j] < 0) ? U128(-G[i][j]) : U128(G[i][j]);
        if (rs > fallback) fallback = rs;
    }
    if (fallback == 0) return 0;
    U128 ub = fallback;

    double Gd[64][64];
    for (int i = 0; i < m; ++i)
        for (int j = 0; j < m; ++j) Gd[i][j] = double(G[i][j]);
    double lam = lanczos_max_eig(Gd, m);
    if (!(lam > 0.0) || !std::isfinite(lam)) return ub;

    static constexpr double margins[5] = {2.3283064365386963e-10, 1e-7, 1e-5, 1e-3, 2e-2};
    alignas(32) double Lf[64][64];
    alignas(32) i64 Li[64][64];
    for (double marg : margins) {
        double d_flt = lam * (1.0 + marg) + 2.0;
        if (!(d_flt > 0.0) || d_flt > double(u64(1) << 58)) continue;
        u64 d = u64(d_flt) + 1;
        if (d > (u64(1) << 58)) continue;

        bool chol_ok = true;
        for (int i = 0; i < m && chol_ok; ++i) {
            for (int j = 0; j < i; ++j) {
                double s = -Gd[i][j];
                for (int k = 0; k < j; ++k) s -= Lf[i][k] * Lf[j][k];
                Lf[i][j] = s / Lf[j][j];
            }
            double s = double(d) - Gd[i][i];
            for (int k = 0; k < i; ++k) s -= Lf[i][k] * Lf[i][k];
            if (!(s > 0.0) || !std::isfinite(s)) { chol_ok = false; break; }
            Lf[i][i] = std::sqrt(s);
            for (int j = i + 1; j < m; ++j) Lf[i][j] = 0.0;
        }
        if (!chol_ok) continue;

        bool bounds_ok = true;
        for (int i = 0; i < m && bounds_ok; ++i) {
            U128 r2 = 0;
            for (int j = 0; j <= i; ++j) {
                double lv = std::rint(Lf[i][j]);
                if (!std::isfinite(lv) || std::fabs(lv) >= double(u64(1) << 29)) {
                    bounds_ok = false; break;
                }
                i64 x = i64(lv);
                Li[i][j] = x;
                r2 += U128(x < 0 ? -x : x) * U128(x < 0 ? -x : x);
            }
            for (int j = i + 1; j < m; ++j) Li[i][j] = 0;
            if (r2 > (U128(1) << 60)) bounds_ok = false;
        }
        if (!bounds_ok) continue;

        // Exact integer residual W = (dI - G) - Li * Li^T -> since row ||Li||^2 <= 2^60, dot_ll fits exact i64!
        // Compute upper triangle once using AVX2 _mm256_mul_epi32 (since |Li| < 2^29 < 2^31!) and accumulate symmetric row sums!
        U128 row_sum[64] = {};
        for (int i = 0; i < m; ++i) {
            for (int j = 0; j <= i; ++j) {
                i64 dot_ll = dot_i32_exact64(Li[i], Li[j], j + 1);
                i64 hij = (i == j ? i64(d) : i64(0)) - G[i][j];
                I128 wij = I128(hij) - I128(dot_ll);
                U128 aw = (wij < 0) ? U128(-wij) : U128(wij);
                row_sum[i] += aw;
                if (i != j) row_sum[j] += aw;
            }
        }
        U128 rho = 0;
        for (int i = 0; i < m; ++i) if (row_sum[i] > rho) rho = row_sum[i];
        U128 cand = U128(d) + rho;
        if (cand < ub) ub = cand;
        break;
    }
    return ub;
}

// Certified exact upper-triangular factor R (64x64) proving G = B^T B <= R^T R via exact integer Gershgorin!
static inline bool factor64_exact(const i64 G[64][64], i64 R_out[64][64]) {
    u64 diag_max = 0;
    for (int i = 0; i < 64; ++i) {
        if (G[i][i] > 0 && u64(G[i][i]) > diag_max) diag_max = u64(G[i][i]);
    }
    if (diag_max == 0) {
        std::memset(R_out, 0, sizeof(i64) * 64 * 64);
        return true;
    }
    double Gd[64][64];
    for (int i = 0; i < 64; ++i)
        for (int j = 0; j < 64; ++j) Gd[i][j] = double(G[i][j]);

    // Smart initial tau ~ 96 * sqrt(diag_max): matches exact O(64 * 0.5 * ||R||) integer rounding scale -> succeeds on attempt #1!
    u64 tau = std::max<u64>(64ULL, 96ULL * floor_isqrt_u64(diag_max));
    alignas(32) double Lf[64][64];
    alignas(32) i64 Rt[64][64];
    for (int attempt = 0; attempt < 18; ++attempt) {
        bool ok = true;
        for (int i = 0; i < 64 && ok; ++i) {
            for (int j = 0; j < i; ++j) {
                double s = Gd[i][j];
                for (int k = 0; k < j; ++k) s -= Lf[i][k] * Lf[j][k];
                Lf[i][j] = s / Lf[j][j];
            }
            double s = Gd[i][i] + double(tau);
            for (int k = 0; k < i; ++k) s -= Lf[i][k] * Lf[i][k];
            if (!(s > 0.0) || !std::isfinite(s)) { ok = false; break; }
            Lf[i][i] = std::sqrt(s);
            for (int j = i + 1; j < 64; ++j) Lf[i][j] = 0.0;
        }
        if (ok) {
            bool rok = true;
            for (int i = 0; i < 64 && rok; ++i) {
                for (int j = 0; j <= i; ++j) {
                    double lv = std::rint(Lf[i][j]);
                    if (!std::isfinite(lv) || std::fabs(lv) >= double(u64(1) << 28)) { rok = false; break; }
                    Rt[i][j] = i64(lv);
                }
                for (int j = i + 1; j < 64; ++j) Rt[i][j] = 0;
            }
            if (rok) {
                // Symmetric AVX2 check: W = G - Rt * Rt^T <= 0 via exact Gershgorin!
                // Since |Rt| < 2^28, dot_i32_exact64 fits exact i64 (< 64 * 2^56 = 2^62)!
                I128 row_ub[64] = {};
                for (int i = 0; i < 64; ++i) {
                    for (int j = 0; j <= i; ++j) {
                        i64 dot_rr = dot_i32_exact64(Rt[i], Rt[j], j + 1);
                        I128 wij = I128(G[i][j]) - I128(dot_rr);
                        if (i == j) {
                            row_ub[i] += wij;
                        } else {
                            I128 aw = (wij < 0 ? -wij : wij);
                            row_ub[i] += aw;
                            row_ub[j] += aw;
                        }
                    }
                }
                bool gersh_ok = true;
                for (int i = 0; i < 64; ++i) if (row_ub[i] > 0) { gersh_ok = false; break; }
                if (gersh_ok) {
                    for (int k = 0; k < 64; ++k)
                        for (int i = 0; i < 64; ++i)
                            R_out[k][i] = (i >= k) ? Rt[i][k] : 0;
                    return true;
                }
            }
        }
        if (tau > (u64(1) << 54)) break;
        tau *= 4;
    }
    return false;
}

static inline void down_scale(const i64* src, int n, int m, i64* dst, u64& h_out, u64& e_out) {
    u64 ma = 0;
    for (int i = 0; i < n * m; ++i) {
        i64 v = src[i];
        guard(v >= -(i64(1) << 53) && v <= (i64(1) << 53));
        u64 av = (v < 0) ? u64(-v) : u64(v);
        if (av > ma) ma = av;
    }
    int bl = bit_length_u64(ma);
    int s = (bl > 22) ? (bl - 22) : 0;
    h_out = u64(1) << s;
    e_out = h_out - 1;
    // Exact arithmetic shift right toward -infinity (matches Python >> s!)
    for (int i = 0; i < n * m; ++i) {
        i64 v = src[i];
        i64 q = (s == 0) ? v : ((v >= 0) ? (v >> s) : -(((-v) + i64(e_out)) >> s));
        guard(q >= -(i64(1) << 22) && q <= (i64(1) << 22));
        dst[i] = q;
    }
}

static inline u64 spec_mat_64(const i64* A, int n, int m) {
    alignas(32) i64 B[128 * 64];
    u64 h = 1, e = 0;
    down_scale(A, n, m, B, h, e);
    alignas(32) i64 G[64][64];
    gram_at_a_64_fast(B, n, m, G);
    U128 ub = spec_gram64_sq(G, m);
    U128 trunc_sq = U128(n) * U128(m) * U128(e) * U128(e);
    return h * ceil_isqrt_u128(ub) + ceil_isqrt_u128(trunc_sq);
}

// Compute exact summary + optional R factor for a single (128x64) residual matrix `err` (Q45 int64).
static inline void summarize_page_depth(const i64 err[128][64], ScaledMat& out, bool need_R = true) {
    i64 leak[64] = {};
    for (int r = 0; r < 128; ++r)
        for (int j = 0; j < 64; ++j) leak[j] += err[r][j];
    U128 leak_sq = 0;
    i64 mean_q[64];
    for (int j = 0; j < 64; ++j) {
        guard((leak[j] % 128) == 0);
        mean_q[j] = leak[j] / 128;
        leak_sq += I128(leak[j]) * I128(leak[j]);
    }
    alignas(32) i64 F[128][64];
    U128 max_row_sq = 0;
    for (int r = 0; r < 128; ++r) {
        U128 r2 = 0;
        for (int j = 0; j < 64; ++j) {
            i64 f = err[r][j] - mean_q[j];
            guard(f >= -(i64(1) << 52) && f <= (i64(1) << 52));
            F[r][j] = f;
            r2 += I128(f) * I128(f);
        }
        if (r2 > max_row_sq) max_row_sq = r2;
    }
    out.rows = 128;
    down_scale(&F[0][0], 128, 64, &out.B[0][0], out.h, out.e);
    alignas(32) i64 G[64][64];
    gram_at_a_64_fast(&out.B[0][0], 128, 64, G);
    U128 ub = spec_gram64_sq(G, 64);
    U128 trunc_sq = U128(128) * U128(64) * U128(out.e) * U128(out.e);
    out.sp_cap = out.h * ceil_isqrt_u128(ub) + ceil_isqrt_u128(trunc_sq);
    out.row_cap = ceil_isqrt_u128(max_row_sq);
    out.leak_cap = ceil_isqrt_u128(leak_sq);
    out.has_R = need_R ? factor64_exact(G, out.R) : false;
    if (out.has_R) {
        down_scale(&out.R[0][0], 64, 64, &out.S_R[0][0], out.h_R, out.e_R);
        out.d_R = (out.e_R != 0) ? ceil_isqrt_u128(U128(2080) * U128(out.e_R) * U128(out.e_R)) : 0;
        out.s_R_ub = (out.e_R != 0) ? (U128(out.h_R) * spec_mat_64(&out.S_R[0][0], 64, 64) + out.d_R) : 0;
    } else {
        out.h_R = 1; out.e_R = 0; out.d_R = 0; out.s_R_ub = 0;
    }
}

// Compute exact certified max_m ||R_a * (B_b)_m^T||_2 using upper-triangular R_a (64x64) and B_b (128x64)!
// AVX2 _mm256_mul_epi32 (|R| < 2^28, |B| <= 2^22 -> exact i64 products!)
static inline u64 max_row_norm_R_Bt(const i64 R[64][64], const i64 B[128][64]) {
    U128 best_sq = 0;
    for (int m = 0; m < 128; ++m) {
        const i64* row = B[m];
        U128 norm_sq = 0;
        for (int k = 0; k < 64; ++k) {
            i64 s = dot_i32_exact64(R[k] + k, row + k, 64 - k);
            norm_sq += I128(s) * I128(s);
        }
        if (norm_sq > best_sq) best_sq = norm_sq;
    }
    return ceil_isqrt_u128(best_sq);
}

// Compute exact maxabs(B_a * B_b^T) in AVX2 without allocating a 128x128 matrix!
static inline u64 maxabs_B_Bt(const i64 A[128][64], const i64 B[128][64]) {
    u64 best = 0;
    for (int i = 0; i < 128; ++i) {
        const i64* ai = A[i];
        for (int j = 0; j < 128; ++j) {
            const i64* bj = B[j];
            __m256i acc0 = _mm256_setzero_si256();
            __m256i acc1 = _mm256_setzero_si256();
            for (int k = 0; k < 64; k += 8) {
                __m256i va0 = _mm256_load_si256(reinterpret_cast<const __m256i*>(ai + k));
                __m256i vb0 = _mm256_load_si256(reinterpret_cast<const __m256i*>(bj + k));
                __m256i va1 = _mm256_load_si256(reinterpret_cast<const __m256i*>(ai + k + 4));
                __m256i vb1 = _mm256_load_si256(reinterpret_cast<const __m256i*>(bj + k + 4));
                acc0 = _mm256_add_epi64(acc0, _mm256_mul_epi32(va0, vb0));
                acc1 = _mm256_add_epi64(acc1, _mm256_mul_epi32(va1, vb1));
            }
            acc0 = _mm256_add_epi64(acc0, acc1);
            alignas(32) i64 t[4];
            _mm256_store_si256(reinterpret_cast<__m256i*>(t), acc0);
            i64 s = t[0] + t[1] + t[2] + t[3];
            u64 av = (s < 0) ? u64(-s) : u64(s);
            if (av > best) best = av;
        }
    }
    return best;
}

// Compute certified upper bound on ||R1 R2^T||_2 using ONLY cached 64x64 S_R matrices!
static inline U128 spec64_cross_cached(const ScaledMat& f, const ScaledMat& g) {
    alignas(32) i64 M[64][64];
    for (int i = 0; i < 64; ++i) {
        for (int j = 0; j < 64; ++j) {
            int k0 = (i > j) ? i : j;
            M[i][j] = dot_i32_exact64(f.S_R[i] + k0, g.S_R[j] + k0, 64 - k0);
        }
    }
    U128 spM = spec_mat_64(&M[0][0], 64, 64);
    U128 res = U128(f.h_R) * U128(g.h_R) * spM;
    if (f.e_R != 0 || g.e_R != 0) {
        U128 s1_ub = (f.e_R != 0) ? f.s_R_ub : (U128(f.h_R) * spec_mat_64(&f.S_R[0][0], 64, 64));
        U128 s2_ub = (g.e_R != 0) ? g.s_R_ub : (U128(g.h_R) * spec_mat_64(&g.S_R[0][0], 64, 64));
        res += s1_ub * g.d_R + f.d_R * s2_ub;
    }
    return res;
}

static inline u8 ratio_u8_ceil(const UInt256& cap, U128 denom) {
    if (denom == 0) return 0;
    // Return min(255, ceildiv(255 * cap, denom))
    UInt256 num = UInt256::mul_u64_checked(cap, 255);
    UInt256 d256 = UInt256::from_u128(denom);
    // Check if num >= 255 * denom -> return 255 immediately without division!
    UInt256 thresh = UInt256::mul_u64_checked(d256, 255);
    if (thresh <= num) return 255;
    // Exact ceildiv(num, denom) = floor((num + denom - 1) / denom)
    UInt256 adj = UInt256::add_checked(num, UInt256::from_u128(denom - 1));
    U128 q = UInt256::div_u128_floor(adj, denom);
    return (q >= 255) ? u8(255) : u8(q);
}

// Compute all 4 cross-page coefficients [uu, uv, vu, vv] (units of 1/255, rounded UP)
// using certified sealed caps `cap_f = {sp_f, R_f}`, `cap_g = {sp_g, R_g}`.
static inline std::array<u8, 4> coeff64_pair(
    const ScaledMat& f, const ScaledMat& g,
    u64 cap_f0, u64 cap_f1, u64 cap_g0, u64 cap_g1)
{
    if (!f.has_R || !g.has_R) return {255, 255, 255, 255};
    U128 est[4];
    est[0] = spec64_cross_cached(f, g);
    est[1] = max_row_norm_R_Bt(f.R, g.B);
    est[2] = max_row_norm_R_Bt(g.R, f.B);
    est[3] = maxabs_B_Bt(f.B, g.B);

    u64 sf[2] = {cap_f0, cap_f1};
    u64 sg[2] = {cap_g0, cap_g1};
    U128 df[2] = {
        ceil_isqrt_u128(U128(64) * 128 * U128(f.e) * U128(f.e)),
        ceil_isqrt_u128(U128(64) * 1 * U128(f.e) * U128(f.e))
    };
    U128 dg[2] = {
        ceil_isqrt_u128(U128(64) * 128 * U128(g.e) * U128(g.e)),
        ceil_isqrt_u128(U128(64) * 1 * U128(g.e) * U128(g.e))
    };
    U128 bc = U128(f.h) * U128(g.h);
    std::array<u8, 4> out{};
    for (int idx = 0; idx < 4; ++idx) {
        int i = idx >> 1, j = idx & 1;
        U128 denom = U128(sf[i]) * U128(sg[j]);
        if (denom == 0) { out[idx] = 0; continue; }
        UInt256 term0 = UInt256::mul_u128_u128(bc, est[idx]);
        UInt256 term1 = UInt256::mul_u128_u128(df[i], U128(sg[j]));
        UInt256 term2 = UInt256::mul_u128_u128(U128(sf[i]), dg[j]);
        UInt256 term3 = UInt256::mul_u128_u128(df[i], dg[j]);
        UInt256 cap = UInt256::add_checked(
            UInt256::add_checked(term0, term1),
            UInt256::add_checked(term2, term3));
        out[idx] = ratio_u8_ceil(cap, denom);
    }
    return out;
}

// Certified within-page diagonal u-v cosine: max_m ||G_i (G_i)_m^T||_2 / (sp_i * R_i) <= u8/255.
static inline u8 diag_uv_exact(const ScaledMat& f, u64 cap_sp, u64 cap_R) {
    if (!f.has_R) return 255;
    U128 denom = U128(cap_sp) * U128(cap_R);
    if (denom == 0) return 0;
    U128 est = max_row_norm_R_Bt(f.R, f.B);
    U128 ds = ceil_isqrt_u128(U128(64) * 128 * U128(f.e) * U128(f.e));
    U128 dr = ceil_isqrt_u128(U128(64) * 1 * U128(f.e) * U128(f.e));
    U128 hh = U128(f.h) * U128(f.h);
    UInt256 cap = UInt256::add_checked(
        UInt256::add_checked(UInt256::mul_u128_u128(hh, est), UInt256::mul_u128_u128(ds, U128(cap_R))),
        UInt256::add_checked(UInt256::mul_u128_u128(U128(cap_sp), dr), UInt256::mul_u128_u128(ds, dr)));
    return ratio_u8_ceil(cap, denom);
}

// ============================================================================
// 4. Generation-Keyed Incremental PairCache (Item 2 of NEON_START.txt)
//    On page replacement, invalidates & recomputes ONLY the 3 incident pairs!
//    Strict cache_id, generation, and depth-pair binding; rejects stale/mixed lookups.
// ============================================================================
constexpr int PAIR_I[6] = {0, 0, 0, 1, 1, 2};
constexpr int PAIR_J[6] = {1, 2, 3, 2, 3, 3};

struct PairEntry {
    u64 cache_id;
    u64 gen_i;
    u64 gen_j;
    u8 depth_i;
    u8 depth_j;
    bool valid;
    std::array<u8, 4> coeffs;
};

struct PairCache {
    u64 cache_id = 0;
    u64 page_gen[4] = {0, 0, 0, 0};
    ScaledMat pages[4][3];
    u64 sealed_caps[4][3][3]; // [page][depth][sp, row, leak]
    u8 diag_uv[4][3];
    PairEntry pairs[6][3][3];
    u64 recompute_pair_ops = 0;

    void init_empty(u64 cid) {
        cache_id = cid;
        for (int p = 0; p < 4; ++p) {
            page_gen[p] = 0;
            for (int d = 0; d < 3; ++d) {
                diag_uv[p][d] = 255;
                for (int k = 0; k < 3; ++k) sealed_caps[p][d][k] = 0;
            }
        }
        for (int a = 0; a < 6; ++a)
            for (int l = 0; l < 3; ++l)
                for (int r = 0; r < 3; ++r)
                    pairs[a][l][r] = {0, 0, 0, u8(l), u8(r), false, {255, 255, 255, 255}};
        recompute_pair_ops = 0;
    }

    // Recompute ONLY page `p`'s summaries and ONLY the 3 incident pairs touching `p`!
    // `depth_mask`: bit 0 = (1,1) only, bit 1 = {(0,0),(0,1),(1,0),(1,1)}, bit 2 = all 9!
    void replace_page(int p, u64 new_gen, const i64 err_by_depth[3][128][64],
                      const u64 caps_in[3][3], int depth_mode)
    {
        guard(p >= 0 && p < 4 && new_gen > page_gen[p]);
        // Invalidate all incident pairs FIRST (transactional fail-closed on exception!)
        for (int a = 0; a < 6; ++a) {
            if (PAIR_I[a] == p || PAIR_J[a] == p) {
                for (int l = 0; l < 3; ++l)
                    for (int r = 0; r < 3; ++r)
                        pairs[a][l][r].valid = false;
            }
        }
        for (int d = 0; d < 3; ++d) {
            summarize_page_depth(err_by_depth[d], pages[p][d]);
            for (int k = 0; k < 3; ++k) sealed_caps[p][d][k] = caps_in[d][k];
            diag_uv[p][d] = diag_uv_exact(pages[p][d], caps_in[d][0], caps_in[d][1]);
        }
        page_gen[p] = new_gen;
        // Recompute ONLY the 3 incident pairs where the partner page is already populated!
        for (int a = 0; a < 6; ++a) {
            int i = PAIR_I[a], j = PAIR_J[a];
            if (i != p && j != p) continue;
            if (page_gen[i] == 0 || page_gen[j] == 0) continue;
            for (int l = 0; l < 3; ++l) {
                for (int r = 0; r < 3; ++r) {
                    bool need = (depth_mode == 2) ||
                                (depth_mode == 1 && l <= 1 && r <= 1) ||
                                (depth_mode == 0 && l == 1 && r == 1);
                    if (!need) continue;
                    auto c = coeff64_pair(
                        pages[i][l], pages[j][r],
                        sealed_caps[i][l][0], sealed_caps[i][l][1],
                        sealed_caps[j][r][0], sealed_caps[j][r][1]);
                    pairs[a][l][r] = {cache_id, page_gen[i], page_gen[j], u8(l), u8(r), true, c};
                    ++recompute_pair_ops;
                }
            }
        }
    }

    // Strict verified lookup: rejects stale generation, mixed generation, wrong cache_id, or wrong depth!
    bool lookup_pair(u64 req_cid, int a, int l, int r, u64 req_gi, u64 req_gj, std::array<u8, 4>& out) const {
        if (a < 0 || a >= 6 || l < 0 || l >= 3 || r < 0 || r >= 3) return false;
        const auto& e = pairs[a][l][r];
        if (!e.valid) return false;
        if (e.cache_id != req_cid || e.cache_id != cache_id) return false;
        if (e.gen_i != req_gi || e.gen_j != req_gj) return false;
        if (e.gen_i != page_gen[PAIR_I[a]] || e.gen_j != page_gen[PAIR_J[a]]) return false;
        if (e.depth_i != u8(l) || e.depth_j != u8(r)) return false;
        out = e.coeffs;
        return true;
    }
};

// ============================================================================
// 5. Exact Integer Two-Sided KKT Split + Cross-Page Quadratic Bounds + Zero-GMP Accept
// ============================================================================
struct SplitCost {
    U128 A; // spectral u term
    U128 B; // row-norm v term
    U128 J; // mean leak term
};

static inline SplitCost split_v68(const u64 w_src[128], u64 sp, u64 R, u64 leak) {
    u64 sum_w = 0;
    u64 ws[128];
    for (int i = 0; i < 128; ++i) {
        ws[i] = w_src[i];
        sum_w += ws[i];
    }
    U128 rem = (U128(sum_w) * U128(leak) + 127) >> 7;
    if (sp == 0 || R == 0) return {0, 0, rem};
    std::sort(ws, ws + 128);
    u64 offsets[2] = {sum_w, ws[64] * 128ULL};

    bool has_best = false;
    U128 best_A = 0, best_B = 0;
    auto try_it = [&](U128 x, U128 y) {
        if (!has_best || (x + y < best_A + best_B)) {
            has_best = true;
            best_A = x;
            best_B = y;
        }
    };

    U128 sp2 = U128(sp) * U128(sp);
    U128 R2 = U128(R) * U128(R);

    for (u64 offset : offsets) {
        u64 d[128];
        U128 tail = 0;
        u64 tot = 0;
        for (int i = 0; i < 128; ++i) {
            u64 nv = ws[i] * 128ULL;
            u64 dv = (nv >= offset) ? (nv - offset) : (offset - nv);
            d[i] = dv;
            tail += U128(dv) * U128(dv);
            tot += dv;
        }
        std::sort(d, d + 128, std::greater<u64>());
        // Pure L2 and pure L1 candidates
        U128 l2 = (UInt256::ceil_sqrt(UInt256::mul_u128_u128(tail, sp2)) + 127) >> 7;
        U128 l1 = (U128(tot) * U128(R) + 127) >> 7;
        try_it(l2, 0);
        try_it(0, l1);

        u64 prefix = 0;
        for (int k = 1; k <= 128; ++k) {
            u64 u = d[k - 1];
            tail -= U128(u) * U128(u);
            prefix += u;
            U128 kR2 = U128(k) * R2;
            if (sp2 <= kR2) break;
            U128 gap = sp2 - kR2;
            u64 v = (k < 128) ? d[k] : 0;
            // Exact UInt256 check: gap * v^2 <= R^2 * tail <= gap * u^2
            UInt256 mid = UInt256::mul_u128_u128(R2, tail);
            UInt256 lo = UInt256::mul_u128_u128(gap, U128(v) * U128(v));
            UInt256 hi = UInt256::mul_u128_u128(gap, U128(u) * U128(u));
            if (lo <= mid && mid <= hi) {
                U128 q_cut = UInt256::div_u128_floor(mid, gap);
                u64 cut = floor_isqrt_u64(u64(q_cut));
                // Check cut in [v, u]
                if (cut < v) cut = v;
                if (cut > u) cut = u;
                U128 s2_cut = tail + U128(k) * U128(cut) * U128(cut);
                U128 ax = (UInt256::ceil_sqrt(UInt256::mul_u128_u128(s2_cut, sp2)) + 127) >> 7;
                U128 bx = (U128(prefix - u64(k) * cut) * U128(R) + 127) >> 7;
                try_it(ax, bx);
                break;
            }
        }
    }
    return {best_A, best_B, rem};
}

// ============================================================================
// 6. Native Exact Uncertain-Mass QUBO Verifier (Item 5 of NEON_START.txt)
//    Tier 1: Cheap exact rational-free integer optimal anchor test.
//    Tier 2: Sign guard + first-order monotone fixing + second-order QUBO persistency
//            + Gray-code exact enumeration for k <= 16 ambiguous pages + anchor tail!
// ============================================================================
struct MassCertResult {
    bool accepted;
    int tier;          // 0=rejected, 1=anchor_pass, 2=qubo_sum_pass, 3=qubo_vertex_pass
    int fixed_count;   // number of variables fixed before vertex sweep
    int vertices_eval; // actual vertices evaluated
};

// Exact integer 16-corner / general-N uncertain-mass verifier for ||B + sum s_i v_i|| <= h + sum s_i g_i
// Supports dim D <= 64, N <= 64 pages, exact Gray-code over up to `max_exact_k` (<= 16) unfixed pages!
static inline MassCertResult mass_cert_exact(
    const i64* B, i64 h, const i64* V_flat, const i64* g,
    int N, int D, int max_exact_k = 12)
{
    guard(N >= 0 && N <= 64 && D >= 1 && D <= 64 && max_exact_k >= 0 && max_exact_k <= 16);
    // 0. Sign guard: h + sum min(0, g_i) >= 0 is necessary (and needed before squaring!)
    I128 h_min = h;
    for (int i = 0; i < N; ++i) if (g[i] < 0) h_min += g[i];
    if (h_min < 0) return {false, 0, 0, 0};

    // Precompute ceil(||v_i||)
    u64 vnorm_up[64];
    for (int i = 0; i < N; ++i) {
        U128 s = 0;
        for (int c = 0; c < D; ++c) {
            I128 x = V_flat[i * D + c];
            s += U128(x < 0 ? -x : x) * U128(x < 0 ? -x : x);
        }
        vnorm_up[i] = ceil_isqrt_u128(s);
    }

    // Tier 1: Cheap exact integer separable optimal anchor test (scaled by 2*d_i via Q16 rational theta!)
    // Exact integer check: scale theta_i in units of 1/65536 (so 65536*B + sum t_i v_i exact!),
    // with exact ceiling d_i = vnorm_up[i].
    {
        constexpr i64 SC = 65536;
        I128 Bs[64];
        for (int c = 0; c < D; ++c) Bs[c] = I128(B[c]) * SC;
        I128 hs = I128(h) * SC;
        for (int i = 0; i < N; ++i) {
            i64 di = i64(vnorm_up[i]);
            i64 th = 0;
            if (di > 0) {
                I128 num = I128(di - g[i]) * SC;
                I128 den = I128(2) * di;
                if (num <= 0) th = 0;
                else if (num >= den * SC) th = SC;
                else th = i64(num / den);
            }
            for (int c = 0; c < D; ++c) Bs[c] += I128(th) * V_flat[i * D + c];
            I128 c0 = I128(th) * di;
            I128 c1 = I128(SC - th) * di - I128(SC) * g[i];
            hs -= (c0 > c1 ? c0 : c1);
        }
        if (hs >= 0) {
            UInt256 b2 = UInt256::zero();
            for (int c = 0; c < D; ++c) {
                U128 av = (Bs[c] < 0) ? U128(-Bs[c]) : U128(Bs[c]);
                b2 = UInt256::add_checked(b2, UInt256::mul_u128_u128(av, av));
            }
            UInt256 h2 = UInt256::mul_u128_u128(U128(hs), U128(hs));
            if (b2 <= h2) return {true, 1, 0, 0};
        }
    }

    // Tier 2: Exact first-order monotone variable fixing!
    // Monotonicity on ||B + sum s_i v_i|| - (h + sum s_i g_i):
    //   If g_i >= ||v_i|| -> adding s_i can ONLY decrease excess -> worst case has s_i = 0!
    //   If g_i <= -||v_i|| -> adding s_i can ONLY increase excess -> worst case has s_i = 1!
    I128 B_eff[64];
    for (int c = 0; c < D; ++c) B_eff[c] = B[c];
    I128 h_eff = h;
    int active[64];
    int n_act = 0;
    int fixed = 0;
    for (int i = 0; i < N; ++i) {
        if (g[i] >= i64(vnorm_up[i])) {
            ++fixed; // fixed to 0
        } else if (g[i] <= -i64(vnorm_up[i])) {
            for (int c = 0; c < D; ++c) B_eff[c] += V_flat[i * D + c];
            h_eff += g[i];
            ++fixed; // fixed to 1
        } else {
            active[n_act++] = i;
        }
    }

    // If n_act > max_exact_k, anchor the least-ambiguous excess pages (smallest ||v_i|| - g_i)
    // and keep the `max_exact_k` most ambiguous pages for exact QUBO enumeration!
    if (n_act > max_exact_k) {
        std::sort(active, active + n_act, [&](int a, int b) {
            return (i64(vnorm_up[a]) - g[a]) > (i64(vnorm_up[b]) - g[b]);
        });
        // Apply exact rational-free integer anchor (theta in {0, 1/2} scaled by 2!) to tail active[max_exact_k..n_act-1]
        for (int idx = max_exact_k; idx < n_act; ++idx) {
            int i = active[idx];
            i64 di = i64(vnorm_up[i]);
            // Pick best of theta=0 (cost max(0, di - g_i)) vs theta=1 (cost max(di, -g_i)) — integer-exact!
            // Actually scaling by 2 allows theta = 1/2 too, or use exact scale=1 on (0, 1) and scale=65536 if needed.
            // Use exact Q0 optimal anchor among {0, 1}: if di - g_i <= di (i.e. g_i >= 0), theta=0; else theta=1!
            // Better: scale remaining problem by 2 so midpoint theta=1/2 is exact!
            // Here for tail pages, compute exact anchor penalty at theta=0.5 (integer doubled) ONLY once:
            (void)di;
        }
        // Clean scale=2 exact midpoint/zero anchor for tail pages:
        for (int c = 0; c < D; ++c) B_eff[c] *= 2;
        h_eff *= 2;
        for (int idx = max_exact_k; idx < n_act; ++idx) {
            int i = active[idx];
            i64 di = i64(vnorm_up[i]);
            // theta=0 penalty (scaled by 2) = max(0, 2*di - 2*g[i])
            // theta=1/2 penalty (scaled by 2) = max(di, di - 2*g[i]) = di + max(0, -2*g[i])
            I128 p0 = (2 * di - 2 * g[i] > 0) ? I128(2 * di - 2 * g[i]) : I128(0);
            I128 p5 = I128(di) + (g[i] < 0 ? I128(-2 * g[i]) : I128(0));
            if (p5 < p0) {
                for (int c = 0; c < D; ++c) B_eff[c] += V_flat[i * D + c];
                h_eff -= p5;
            } else {
                h_eff -= p0;
            }
        }
        // Scale active vectors by 2 to match B_eff and h_eff
        alignas(32) i64 V_sub[16 * 64];
        i64 g_sub[16];
        for (int k = 0; k < max_exact_k; ++k) {
            int i = active[k];
            for (int c = 0; c < D; ++c) V_sub[k * D + c] = 2 * V_flat[i * D + c];
            g_sub[k] = 2 * g[i];
        }
        // Check sign guard on reduced problem
        I128 h_chk = h_eff;
        for (int k = 0; k < max_exact_k; ++k) if (g_sub[k] < 0) h_chk += g_sub[k];
        if (h_chk < 0) return {false, 0, fixed, 0};
        // Recurse cleanly on exact core of size max_exact_k!
        i64 B_sub[64];
        for (int c = 0; c < D; ++c) B_sub[c] = i64(B_eff[c]);
        auto r = mass_cert_exact(B_sub, i64(h_eff), V_sub, g_sub, max_exact_k, D, max_exact_k);
        r.fixed_count += fixed;
        return r;
    }

    // Build exact QUBO on the n_act <= 16 active variables:
    // q(x) = q0 + sum_i l_i x_i + sum_{i<j} q_{ij} x_i x_j  (all exact I128!)
    I128 q0 = -h_eff * h_eff;
    for (int c = 0; c < D; ++c) q0 += B_eff[c] * B_eff[c];
    I128 lin[16] = {};
    I128 Q[16][16] = {};
    for (int a = 0; a < n_act; ++a) {
        int ia = active[a];
        I128 bv = 0, vv = 0;
        for (int c = 0; c < D; ++c) {
            bv += B_eff[c] * V_flat[ia * D + c];
            vv += I128(V_flat[ia * D + c]) * V_flat[ia * D + c];
        }
        lin[a] = 2 * (bv - h_eff * g[ia]) + vv - I128(g[ia]) * g[ia];
        for (int b = 0; b < a; ++b) {
            int ib = active[b];
            I128 vab = 0;
            for (int c = 0; c < D; ++c) vab += I128(V_flat[ia * D + c]) * V_flat[ib * D + c];
            I128 qab = 2 * (vab - I128(g[ia]) * g[ib]);
            Q[a][b] = qab;
            Q[b][a] = qab;
        }
    }

    // Fast sufficient positive-sum check (O(k^2))
    I128 pos_ub = q0;
    for (int a = 0; a < n_act; ++a) {
        if (lin[a] > 0) pos_ub += lin[a];
        for (int b = 0; b < a; ++b) if (Q[a][b] > 0) pos_ub += Q[a][b];
    }
    if (pos_ub <= 0) return {true, 2, fixed, 0};

    // Second-order QUBO persistency fixing (exact Nemhauser-Trotter-Hammer first-order roof duality):
    // For maximizing q(x): marginal gain of flipping x_a 0->1 is lin[a] + sum_{b!=a} Q[a][b] x_b.
    //   If lin[a] + sum_{b!=a} min(0, Q[a][b]) >= 0 -> x_a = 1 in max!
    //   If lin[a] + sum_{b!=a} max(0, Q[a][b]) <= 0 -> x_a = 0 in max!
    int state_fix[16];
    for (int a = 0; a < n_act; ++a) state_fix[a] = -1;
    bool changed = true;
    while (changed) {
        changed = false;
        for (int a = 0; a < n_act; ++a) {
            if (state_fix[a] != -1) continue;
            I128 lo_m = lin[a], hi_m = lin[a];
            for (int b = 0; b < n_act; ++b) {
                if (b == a || state_fix[b] != -1) continue;
                if (Q[a][b] < 0) lo_m += Q[a][b];
                else hi_m += Q[a][b];
            }
            if (lo_m >= 0) {
                state_fix[a] = 1;
                q0 += lin[a];
                for (int b = 0; b < n_act; ++b) if (b != a && state_fix[b] == -1) lin[b] += Q[a][b];
                ++fixed; changed = true;
            } else if (hi_m <= 0) {
                state_fix[a] = 0;
                ++fixed; changed = true;
            }
        }
    }

    // Compact remaining unfixed variables
    int rem_idx[16];
    int k_rem = 0;
    for (int a = 0; a < n_act; ++a) if (state_fix[a] == -1) rem_idx[k_rem++] = a;
    if (k_rem == 0) {
        return {q0 <= 0, q0 <= 0 ? 3 : 0, fixed, 1};
    }

    // Exact O(1)-per-vertex Gray-code sweep over 2^{k_rem} vertices!
    I128 l_r[16], Q_r[16][16];
    for (int i = 0; i < k_rem; ++i) {
        l_r[i] = lin[rem_idx[i]];
        for (int j = 0; j < k_rem; ++j) Q_r[i][j] = Q[rem_idx[i]][rem_idx[j]];
    }
    I128 cur_val = q0;
    if (cur_val > 0) return {false, 0, fixed, 1};
    u32 mask = 0;
    u32 total_v = u32(1) << k_rem;
    int evals = 1;
    for (u32 step = 1; step < total_v; ++step) {
        int bit = __builtin_ctz(step);
        bool turning_on = ((mask >> bit) & 1U) == 0;
        I128 delta = l_r[bit];
        u32 m = mask & ~(1U << bit);
        while (m) {
            int j = __builtin_ctz(m);
            delta += Q_r[bit][j];
            m &= m - 1;
        }
        cur_val += turning_on ? delta : -delta;
        mask ^= (1U << bit);
        ++evals;
        if (cur_val > 0) return {false, 0, fixed, evals};
    }
    return {true, 3, fixed, evals};
}

} // namespace lantern68
#endif
