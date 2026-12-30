#ifndef QFORGE_W142_1R5_V29_ZERO_LIBM_FIXED_COST_SQUAREFREE_MOBIUS_HORNER_HPP
#define QFORGE_W142_1R5_V29_ZERO_LIBM_FIXED_COST_SQUAREFREE_MOBIUS_HORNER_HPP

// Wave 142.1r5 — Project Lantern Independent Audit of v2.8 & Carbon v2.9 Fixed-Cost Polynomial Sign Engine
// Strictly zero-libm, zero-floating-point, zero-<cmath>, zero-<cfenv>, zero-<cassert>, zero-GMP C++23 header.
// Preserves Real V72 = HOLD, archived 407_.hpp = QUARANTINED, #426 = PAUSED, 438_ = RESERVED, 397_-448_ = UNTOUCHED.

#include <algorithm>
#include <array>
#include <cstdint>
#include <iomanip>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

namespace qforge_w142_1r5 {

inline void require_invariant(bool cond, const char* msg) {
    if (!cond) {
        throw std::runtime_error(msg);
    }
}

// Deterministic arbitrary-precision signed integer with zero floating-point operations and zero UB.
class ZInt {
public:
    int sign_ = 0;                  // -1, 0, +1
    std::vector<uint64_t> limbs_;   // little-endian base 2^64

    ZInt() = default;

    ZInt(int64_t v) {
        if (v == 0) {
            sign_ = 0;
        } else if (v > 0) {
            sign_ = 1;
            limbs_.push_back(static_cast<uint64_t>(v));
        } else {
            sign_ = -1;
            uint64_t mag = (v == INT64_MIN)
                ? (static_cast<uint64_t>(INT64_MAX) + 1ULL)
                : static_cast<uint64_t>(-v);
            limbs_.push_back(mag);
        }
    }

    static ZInt from_u64(uint64_t v) {
        ZInt r;
        if (v != 0) {
            r.sign_ = 1;
            r.limbs_.push_back(v);
        }
        return r;
    }

    static ZInt pow2(size_t k) {
        ZInt r;
        r.sign_ = 1;
        r.limbs_.assign(k / 64 + 1, 0ULL);
        r.limbs_[k / 64] = 1ULL << (k % 64);
        return r;
    }

    static ZInt from_dec(const std::string& s) {
        require_invariant(!s.empty(), "empty decimal string");
        size_t idx = 0;
        int sgn = 1;
        if (s[0] == '-') {
            sgn = -1;
            idx = 1;
        } else if (s[0] == '+') {
            idx = 1;
        }
        require_invariant(idx < s.size(), "sign-only decimal string");
        ZInt acc(0);
        for (; idx < s.size(); ++idx) {
            char c = s[idx];
            require_invariant(c >= '0' && c <= '9', "invalid decimal digit");
            acc = acc.mul_u64(10ULL) + ZInt(static_cast<int64_t>(c - '0'));
        }
        if (!acc.is_zero()) {
            acc.sign_ = sgn;
        }
        return acc;
    }

    void normalize() {
        while (!limbs_.empty() && limbs_.back() == 0ULL) {
            limbs_.pop_back();
        }
        if (limbs_.empty()) {
            sign_ = 0;
        }
    }

    bool is_zero() const { return sign_ == 0; }
    bool is_pos() const { return sign_ > 0; }
    bool is_neg() const { return sign_ < 0; }
    bool is_odd() const { return sign_ != 0 && ((limbs_[0] & 1ULL) != 0ULL); }

    ZInt abs_val() const {
        ZInt r = *this;
        if (r.sign_ < 0) r.sign_ = 1;
        return r;
    }

    ZInt operator-() const {
        ZInt r = *this;
        r.sign_ = -r.sign_;
        return r;
    }

    size_t bit_length() const {
        if (sign_ == 0) return 0;
        uint64_t top = limbs_.back();
        size_t bits = (limbs_.size() - 1) * 64;
        while (top != 0ULL) {
            ++bits;
            top >>= 1;
        }
        return bits;
    }

    size_t count_trailing_zeros() const {
        require_invariant(sign_ != 0, "ctz on zero");
        size_t tz = 0;
        for (uint64_t w : limbs_) {
            if (w == 0ULL) {
                tz += 64;
            } else {
                while ((w & 1ULL) == 0ULL) {
                    ++tz;
                    w >>= 1;
                }
                break;
            }
        }
        return tz;
    }

    bool get_bit(size_t k) const {
        size_t wi = k / 64;
        if (wi >= limbs_.size()) return false;
        return ((limbs_[wi] >> (k % 64)) & 1ULL) != 0ULL;
    }

    uint64_t low_u64() const {
        return limbs_.empty() ? 0ULL : limbs_[0];
    }

    static int cmp_mag(const std::vector<uint64_t>& a, const std::vector<uint64_t>& b) {
        if (a.size() != b.size()) return (a.size() < b.size()) ? -1 : 1;
        for (size_t i = a.size(); i > 0; --i) {
            if (a[i - 1] != b[i - 1]) return (a[i - 1] < b[i - 1]) ? -1 : 1;
        }
        return 0;
    }

    static std::vector<uint64_t> add_mag(const std::vector<uint64_t>& a, const std::vector<uint64_t>& b) {
        size_t n = std::max(a.size(), b.size());
        std::vector<uint64_t> out(n, 0ULL);
        unsigned __int128 carry = 0;
        for (size_t i = 0; i < n; ++i) {
            unsigned __int128 s = carry;
            if (i < a.size()) s += a[i];
            if (i < b.size()) s += b[i];
            out[i] = static_cast<uint64_t>(s);
            carry = s >> 64;
        }
        if (carry != 0) out.push_back(static_cast<uint64_t>(carry));
        return out;
    }

    static std::vector<uint64_t> sub_mag(const std::vector<uint64_t>& a, const std::vector<uint64_t>& b) {
        // Assumes a >= b
        std::vector<uint64_t> out(a.size(), 0ULL);
        uint64_t borrow = 0;
        for (size_t i = 0; i < a.size(); ++i) {
            unsigned __int128 ai = a[i];
            unsigned __int128 bi = (i < b.size() ? b[i] : 0ULL);
            unsigned __int128 need = bi + borrow;
            if (ai >= need) {
                out[i] = static_cast<uint64_t>(ai - need);
                borrow = 0;
            } else {
                out[i] = static_cast<uint64_t>((static_cast<unsigned __int128>(1) << 64) + ai - need);
                borrow = 1;
            }
        }
        while (!out.empty() && out.back() == 0ULL) out.pop_back();
        return out;
    }

    int cmp(const ZInt& o) const {
        if (sign_ != o.sign_) return (sign_ < o.sign_) ? -1 : 1;
        if (sign_ == 0) return 0;
        int c = cmp_mag(limbs_, o.limbs_);
        return (sign_ > 0) ? c : -c;
    }

    bool operator==(const ZInt& o) const { return cmp(o) == 0; }
    bool operator!=(const ZInt& o) const { return cmp(o) != 0; }
    bool operator<(const ZInt& o) const { return cmp(o) < 0; }
    bool operator<=(const ZInt& o) const { return cmp(o) <= 0; }
    bool operator>(const ZInt& o) const { return cmp(o) > 0; }
    bool operator>=(const ZInt& o) const { return cmp(o) >= 0; }

    ZInt operator+(const ZInt& o) const {
        if (sign_ == 0) return o;
        if (o.sign_ == 0) return *this;
        ZInt r;
        if (sign_ == o.sign_) {
            r.sign_ = sign_;
            r.limbs_ = add_mag(limbs_, o.limbs_);
        } else {
            int c = cmp_mag(limbs_, o.limbs_);
            if (c == 0) {
                return ZInt(0);
            } else if (c > 0) {
                r.sign_ = sign_;
                r.limbs_ = sub_mag(limbs_, o.limbs_);
            } else {
                r.sign_ = o.sign_;
                r.limbs_ = sub_mag(o.limbs_, limbs_);
            }
        }
        r.normalize();
        return r;
    }

    ZInt operator-(const ZInt& o) const {
        return (*this) + (-o);
    }

    ZInt mul_u64(uint64_t m) const {
        if (sign_ == 0 || m == 0ULL) return ZInt(0);
        ZInt r;
        r.sign_ = sign_;
        r.limbs_.resize(limbs_.size(), 0ULL);
        unsigned __int128 carry = 0;
        for (size_t i = 0; i < limbs_.size(); ++i) {
            unsigned __int128 p = static_cast<unsigned __int128>(limbs_[i]) * m + carry;
            r.limbs_[i] = static_cast<uint64_t>(p);
            carry = p >> 64;
        }
        if (carry != 0) r.limbs_.push_back(static_cast<uint64_t>(carry));
        return r;
    }

    ZInt operator*(const ZInt& o) const {
        if (sign_ == 0 || o.sign_ == 0) return ZInt(0);
        ZInt r;
        r.sign_ = (sign_ == o.sign_) ? 1 : -1;
        r.limbs_.assign(limbs_.size() + o.limbs_.size(), 0ULL);
        for (size_t i = 0; i < limbs_.size(); ++i) {
            unsigned __int128 carry = 0;
            unsigned __int128 ai = limbs_[i];
            for (size_t j = 0; j < o.limbs_.size(); ++j) {
                unsigned __int128 cur = r.limbs_[i + j] + ai * o.limbs_[j] + carry;
                r.limbs_[i + j] = static_cast<uint64_t>(cur);
                carry = cur >> 64;
            }
            size_t idx = i + o.limbs_.size();
            while (carry != 0) {
                unsigned __int128 cur = r.limbs_[idx] + carry;
                r.limbs_[idx] = static_cast<uint64_t>(cur);
                carry = cur >> 64;
                ++idx;
            }
        }
        r.normalize();
        return r;
    }

    ZInt shl(size_t k) const {
        if (sign_ == 0 || k == 0) return *this;
        size_t word_shift = k / 64;
        size_t bit_shift = k % 64;
        ZInt r;
        r.sign_ = sign_;
        r.limbs_.assign(limbs_.size() + word_shift + (bit_shift ? 1 : 0), 0ULL);
        if (bit_shift == 0) {
            for (size_t i = 0; i < limbs_.size(); ++i) {
                r.limbs_[i + word_shift] = limbs_[i];
            }
        } else {
            uint64_t carry = 0;
            for (size_t i = 0; i < limbs_.size(); ++i) {
                uint64_t w = limbs_[i];
                r.limbs_[i + word_shift] = (w << bit_shift) | carry;
                carry = w >> (64 - bit_shift);
            }
            r.limbs_[limbs_.size() + word_shift] = carry;
        }
        r.normalize();
        return r;
    }

    ZInt shr_mag(size_t k) const {
        if (sign_ == 0) return ZInt(0);
        if (k == 0) return abs_val();
        size_t word_shift = k / 64;
        if (word_shift >= limbs_.size()) return ZInt(0);
        size_t bit_shift = k % 64;
        ZInt r;
        r.sign_ = 1;
        r.limbs_.assign(limbs_.size() - word_shift, 0ULL);
        if (bit_shift == 0) {
            for (size_t i = word_shift; i < limbs_.size(); ++i) {
                r.limbs_[i - word_shift] = limbs_[i];
            }
        } else {
            for (size_t i = word_shift; i < limbs_.size(); ++i) {
                uint64_t lo = limbs_[i] >> bit_shift;
                uint64_t hi = (i + 1 < limbs_.size()) ? (limbs_[i + 1] << (64 - bit_shift)) : 0ULL;
                r.limbs_[i - word_shift] = lo | hi;
            }
        }
        r.normalize();
        return r;
    }

    bool has_nonzero_low_bits(size_t k) const {
        if (sign_ == 0 || k == 0) return false;
        size_t full_words = k / 64;
        for (size_t i = 0; i < std::min(full_words, limbs_.size()); ++i) {
            if (limbs_[i] != 0ULL) return true;
        }
        size_t rem_bits = k % 64;
        if (rem_bits > 0 && full_words < limbs_.size()) {
            uint64_t mask = (1ULL << rem_bits) - 1ULL;
            if ((limbs_[full_words] & mask) != 0ULL) return true;
        }
        return false;
    }

    // Exact mathematical floor(this / 2^k), matching Python's (x >> k) for all signs.
    ZInt shr_floor(size_t k) const {
        if (sign_ == 0 || k == 0) return *this;
        ZInt q = shr_mag(k);
        if (sign_ > 0) return q;
        if (has_nonzero_low_bits(k)) {
            q = q + ZInt(1);
        }
        q.sign_ = q.is_zero() ? 0 : -1;
        return q;
    }

    // Exact mathematical ceil(this / 2^k), matching Python's -((-x) >> k).
    ZInt shr_ceil(size_t k) const {
        return -((-(*this)).shr_floor(k));
    }

    void shr1_inplace() {
        if (sign_ == 0) return;
        uint64_t carry = 0ULL;
        for (size_t i = limbs_.size(); i > 0; --i) {
            uint64_t w = limbs_[i - 1];
            limbs_[i - 1] = (w >> 1) | (carry << 63);
            carry = w & 1ULL;
        }
        normalize();
    }

    void sub_mag_inplace(const ZInt& b) {
        uint64_t borrow = 0ULL;
        for (size_t i = 0; i < limbs_.size(); ++i) {
            unsigned __int128 ai = limbs_[i];
            unsigned __int128 bi = (i < b.limbs_.size() ? b.limbs_[i] : 0ULL);
            unsigned __int128 need = bi + borrow;
            if (ai >= need) {
                limbs_[i] = static_cast<uint64_t>(ai - need);
                borrow = 0ULL;
            } else {
                limbs_[i] = static_cast<uint64_t>((static_cast<unsigned __int128>(1) << 64) + ai - need);
                borrow = 1ULL;
            }
        }
        normalize();
    }

    // Unsigned divmod(|this|, |d|) -> (q >= 0, 0 <= r < |d|)
    static std::pair<ZInt, ZInt> divmod_mag(const ZInt& a_in, const ZInt& b_in) {
        require_invariant(!b_in.is_zero(), "division by zero");
        ZInt a = a_in.abs_val();
        ZInt b = b_in.abs_val();
        if (cmp_mag(a.limbs_, b.limbs_) < 0) return {ZInt(0), a};
        size_t shift = a.bit_length() - b.bit_length();
        ZInt rem = std::move(a);
        ZInt b_shifted = b.shl(shift);
        ZInt q;
        q.sign_ = 1;
        q.limbs_.assign(shift / 64 + 1, 0ULL);
        for (size_t step = 0; step <= shift; ++step) {
            size_t bit_pos = shift - step;
            if (rem.sign_ != 0 && cmp_mag(rem.limbs_, b_shifted.limbs_) >= 0) {
                rem.sub_mag_inplace(b_shifted);
                q.limbs_[bit_pos / 64] |= (1ULL << (bit_pos % 64));
            }
            if (bit_pos > 0) {
                b_shifted.shr1_inplace();
            }
        }
        q.normalize();
        return {q, rem};
    }

    // Python floor divmod(n, d) for d > 0: n = q * d + r with 0 <= r < d.
    static std::pair<ZInt, ZInt> divmod_floor(const ZInt& n, const ZInt& d) {
        require_invariant(d.is_pos(), "divmod_floor requires d > 0");
        if (n.is_zero()) return {ZInt(0), ZInt(0)};
        auto [qm, rm] = divmod_mag(n, d);
        if (n.is_pos()) return {qm, rm};
        if (rm.is_zero()) return {-qm, ZInt(0)};
        return {-(qm + ZInt(1)), d - rm};
    }

    static ZInt gcd(ZInt a, ZInt b) {
        a = a.abs_val();
        b = b.abs_val();
        while (!b.is_zero()) {
            auto [q, r] = divmod_mag(a, b);
            (void)q;
            a = std::move(b);
            b = std::move(r);
        }
        return a;
    }

    std::string to_dec() const {
        if (sign_ == 0) return "0";
        ZInt cur = abs_val();
        ZInt base = ZInt::from_u64(1000000000000000000ULL); // 10^18
        std::vector<uint64_t> chunks;
        while (!cur.is_zero()) {
            auto [q, r] = divmod_mag(cur, base);
            chunks.push_back(r.low_u64());
            cur = std::move(q);
        }
        std::ostringstream oss;
        if (sign_ < 0) oss << '-';
        oss << chunks.back();
        for (size_t i = chunks.size() - 1; i > 0; --i) {
            oss << std::setw(18) << std::setfill('0') << chunks[i - 1];
        }
        return oss.str();
    }
};

// Round-to-nearest-even integer quotient rn(n, d) for d > 0.
inline ZInt rn_even(const ZInt& n, const ZInt& d) {
    auto [q, r] = ZInt::divmod_floor(n, d);
    ZInt two_r = r.shl(1);
    if (two_r > d || (two_r == d && q.is_odd())) {
        q = q + ZInt(1);
    }
    return q;
}

inline ZInt div_ceil(const ZInt& n, const ZInt& d) {
    auto [q, r] = ZInt::divmod_floor(n, d);
    return r.is_zero() ? q : (q + ZInt(1));
}

// --- Exact BF16 Codec in Minimum-Subnormal Units (2^-133) ---
static constexpr uint16_t kBf16UnitOne = 0x3f80U;
static constexpr size_t kProofLaneBitCap = 2549; // Strict v2.8 Page 4 proof-lane magnitude ceiling (< 2,560-bit lane)

inline ZInt decode_bf16_subnormal_units(uint16_t w) {
    require_invariant((w & 0x7fffU) <= kBf16UnitOne, "BF16 magnitude exceeds 1.0 or NaN/Inf");
    uint16_t mag_code = w & 0x7fffU;
    uint16_t exp_bits = mag_code >> 7;
    ZInt mag;
    if (exp_bits == 0) {
        mag = ZInt::from_u64(mag_code);
    } else {
        uint64_t mant = 128ULL + (mag_code & 0x7fU);
        mag = ZInt::from_u64(mant).shl(static_cast<size_t>(exp_bits - 1));
    }
    if ((w & 0x8000U) != 0 && !mag.is_zero()) {
        return -mag;
    }
    return mag;
}

inline std::pair<uint16_t, ZInt> round_nearest_even_bf16(const ZInt& x, const ZInt& d) {
    require_invariant(d.is_pos(), "BF16 round denominator must be positive");
    ZInt unit133 = ZInt::pow2(133);
    ZInt ax = x.abs_val();
    require_invariant(ax <= unit133 * d, "BF16 round domain exceeded 1.0");
    if (ax.is_zero()) {
        return {0U, ZInt(0)};
    }
    int64_t diff_bits = static_cast<int64_t>(ax.bit_length()) - static_cast<int64_t>(d.bit_length()) - 7;
    size_t s = (diff_bits > 0) ? static_cast<size_t>(diff_bits) : 0;
    if (s > 0 && d.shl(7 + s) > ax) {
        --s;
    }
    ZInt ds = d.shl(s);
    auto [m_z, r_z] = ZInt::divmod_mag(ax, ds);
    uint64_t m = m_z.low_u64();
    ZInt two_r = r_z.shl(1);
    if (two_r > ds || (two_r == ds && ((m & 1ULL) != 0ULL))) {
        ++m;
    }
    if (m == 256ULL) {
        m = 128ULL;
        ++s;
    }
    uint16_t code = static_cast<uint16_t>((s << 7) + m);
    require_invariant(code <= kBf16UnitOne, "BF16 rounded code overflow");
    bool neg = x.is_neg() && (m != 0ULL);
    uint16_t word = static_cast<uint16_t>(code + (neg ? 0x8000U : 0U));
    ZInt val = ZInt::from_u64(m).shl(s);
    if (neg) val = -val;
    return {word, val};
}

// --- Seven-Bin Input Row and Accumulated Bank ---
struct InputRow {
    int32_t j_exp = 0;                  // in [-144, 0]
    int32_t slope_b = 0;                // in [0, 6]
    std::array<uint16_t, 64> words{};   // BF16 in [-1, 1]^64
    uint32_t count = 1;                 // in [1, 65536]
};

struct SevenBinBank {
    std::array<ZInt, 7> D{};
    std::array<std::array<ZInt, 7>, 64> N{};
    uint64_t total_tokens = 0;
};

// Accumulates raw rows into unoriented 7-bin bank (orientation T < 0 applied by verifiers).
inline SevenBinBank accumulate_7bin_bank(const std::vector<InputRow>& rows) {
    require_invariant(!rows.empty(), "empty input row list");
    SevenBinBank bank;
    uint64_t total = 0;
    for (const auto& r : rows) {
        require_invariant(r.j_exp >= -144 && r.j_exp <= 0, "row exponent j out of [-144, 0]");
        require_invariant(r.slope_b >= 0 && r.slope_b <= 6, "row slope b out of [0, 6]");
        require_invariant(r.count >= 1 && r.count <= 65536, "row multiplicity out of [1, 65536]");
        total += r.count;
        require_invariant(total <= 65536ULL, "total multiplicity exceeds 65,536");
        ZInt w_scale = ZInt::from_u64(r.count).shl(static_cast<size_t>(144 + r.j_exp));
        size_t b = static_cast<size_t>(r.slope_b);
        bank.D[b] = bank.D[b] + w_scale;
        for (size_t c = 0; c < 64; ++c) {
            ZInt dv = decode_bf16_subnormal_units(r.words[c]);
            if (!dv.is_zero()) {
                bank.N[c][b] = bank.N[c][b] + w_scale * dv;
            }
        }
    }
    require_invariant(total >= 1ULL, "zero total tokens");
    ZInt sum_d(0);
    for (int b = 0; b < 7; ++b) sum_d = sum_d + bank.D[b];
    require_invariant(sum_d.is_pos() && sum_d <= ZInt::pow2(160), "bank mass out of (0, 2^160]");
    bank.total_tokens = total;
    return bank;
}

inline SevenBinBank orient_bank(const SevenBinBank& bank, const ZInt& T) {
    require_invariant(T.abs_val() <= ZInt::pow2(149), "query |T| exceeds 2^149");
    if (!T.is_neg()) return bank;
    SevenBinBank rev;
    rev.total_tokens = bank.total_tokens;
    for (int b = 0; b < 7; ++b) {
        rev.D[b] = bank.D[6 - b];
        for (size_t c = 0; c < 64; ++c) {
            rev.N[c][b] = bank.N[c][6 - b];
        }
    }
    return rev;
}

// --- Lantern v2.7 Q184 Front-End & Outward Projective Reader ---
struct Front184 {
    std::array<ZInt, 6> co{};
    std::array<std::array<ZInt, 64>, 5> digits{};
    ZInt root_index_L;

    static ZInt pin_entry(uint64_t a, uint64_t b) {
        ZInt Q = ZInt::pow2(184);
        if (a == 0ULL) return Q;
        ZInt c(1), h(1);
        for (uint64_t j = 64; j >= 1; --j) {
            uint64_t jb = j * b;
            c = h.mul_u64(jb) + c.mul_u64(a);
            h = h.mul_u64(jb);
        }
        ZInt y = rn_even(Q * c, h);
        return y;
    }

    Front184() {
        ZInt Q = ZInt::pow2(184);
        ZInt fac(1);
        for (size_t i = 0; i < 6; ++i) {
            if (i > 1) fac = fac.mul_u64(i);
            co[i] = rn_even(Q, fac);
        }
        for (size_t j = 1; j <= 5; ++j) {
            uint64_t b = 2ULL << (6 * j);
            for (size_t i = 0; i < 64; ++i) {
                uint64_t a = 2ULL * i + (j == 5 ? 1ULL : 0ULL);
                digits[j - 1][i] = pin_entry(a, b);
            }
        }
        root_index_L = ZInt::from_dec("494646357079911655827977834886132105266863720");
    }

    std::tuple<ZInt, ZInt, ZInt> trip(const ZInt& T) const {
        ZInt A = ZInt::pow2(149);
        ZInt Q = ZInt::pow2(184);
        require_invariant(T.abs_val() <= A, "Front184 query out of range");
        if (T.is_zero()) return {Q, Q, Q};
        ZInt t = T.abs_val().shl(35);
        ZInt idx_z = t.shr_floor(154);
        uint64_t cap = (1ULL << 30) - 1ULL;
        uint64_t i = (idx_z > ZInt::from_u64(cap)) ? cap : idx_z.low_u64();
        ZInt x = t - ZInt::from_u64(2ULL * i + 1ULL).shl(153);
        require_invariant(x.abs_val() <= ZInt::pow2(153), "Front184 cell offset");
        ZInt y = co[5];
        for (int k = 4; k >= 0; --k) {
            ZInt prod = y * x;
            require_invariant(prod.abs_val() < ZInt::pow2(383), "Front184 Horner mul");
            y = co[k] + rn_even(prod, Q);
        }
        for (size_t j = 0; j < 5; ++j) {
            size_t slot = (i >> (24 - 6 * j)) & 63ULL;
            ZInt prod = y * digits[j][slot];
            require_invariant(prod.is_pos() && prod < ZInt::pow2(383), "Front184 digit mul");
            y = rn_even(prod, Q);
        }
        ZInt three_Q = Q.mul_u64(3ULL);
        ZInt lo = (y - ZInt(11) > Q) ? (y - ZInt(11)) : Q;
        ZInt hi = (y + ZInt(11) < three_Q) ? (y + ZInt(11)) : three_Q;
        return {lo, y, hi};
    }
};

struct RationalPair {
    ZInt num;
    ZInt den;
};

inline std::tuple<RationalPair, RationalPair, int> farey_neighbors_q184(const ZInt& x) {
    ZInt scale = ZInt::pow2(184);
    ZInt limit = ZInt::pow2(160);
    ZInt n = x, d = scale;
    ZInt a(0), b(1), c(1), e(0);
    int steps = 0;
    while (!d.is_zero()) {
        auto [q, r] = ZInt::divmod_mag(n, d);
        ++steps;
        require_invariant(steps <= 233, "projective quotient count exceeded 233");
        if (b + q * e > limit) {
            auto [k, rem] = ZInt::divmod_mag(limit - b, e);
            (void)rem;
            a = a + k * c;
            b = b + k * e;
            if (a * e > c * b) {
                std::swap(a, c);
                std::swap(b, e);
            }
            require_invariant(a * scale < x * b && x * e < c * scale, "projective containment");
            require_invariant(c * b - a * e == ZInt(1), "projective unimodular adjacency");
            require_invariant(b + e > limit && b <= limit && e <= limit, "projective denominator cap");
            return {{a, b}, {c, e}, steps};
        }
        ZInt na = c, nb = e;
        c = a + q * c;
        e = b + q * e;
        a = std::move(na);
        b = std::move(nb);
        n = std::move(d);
        d = std::move(r);
    }
    require_invariant(x * e == c * scale && e <= limit, "exact convergent");
    return {{c, e}, {c, e}, steps};
}

// --- Lantern v2.8 Analytic Compilation: 4 Unique Farey(2^160) Pade Anchor Intervals ---
struct AnchorBracket {
    ZInt p, q, r, s; // p/q < exp(m/4) < r/s, r*q - p*s == 1, 0 < q, s <= 2^160 < q + s
};

inline ZInt pade_scaled_numerator(int n, int64_t x_num, uint64_t x_den) {
    auto fact = [](int m) {
        ZInt f(1);
        for (int i = 2; i <= m; ++i) f = f.mul_u64(static_cast<uint64_t>(i));
        return f;
    };
    ZInt sum(0);
    for (int j = 0; j <= n; ++j) {
        ZInt num_f = fact(2 * n - j);
        ZInt den_f = fact(j) * fact(n - j);
        auto [coeff, rem] = ZInt::divmod_mag(num_f, den_f);
        require_invariant(rem.is_zero(), "Pade factorial integrality");
        ZInt xp(1);
        for (int k = 0; k < j; ++k) xp = xp * ZInt(x_num);
        for (int k = 0; k < n - j; ++k) xp = xp.mul_u64(x_den);
        sum = sum + coeff * xp;
    }
    return sum;
}

inline AnchorBracket compile_quarter_anchor(int quarter_m) {
    require_invariant(quarter_m >= 1 && quarter_m <= 4, "quarter index out of {1..4}");
    int g = (quarter_m == 4) ? 4 : ((quarter_m == 2) ? 2 : 1);
    int64_t tn = quarter_m / g;
    uint64_t td = static_cast<uint64_t>(4 / g);
    ZInt u_lo = pade_scaled_numerator(40, tn, td);
    ZInt v_lo = pade_scaled_numerator(40, -tn, td);
    ZInt u_hi = pade_scaled_numerator(41, tn, td);
    ZInt v_hi = pade_scaled_numerator(41, -tn, td);
    require_invariant(v_lo.is_pos() && v_hi.is_pos() && u_lo * v_hi < u_hi * v_lo, "Pade ordering");

    ZInt limit = ZInt::pow2(160);
    ZInt a(0), b(1), c(1), d(0);
    ZInt n1 = u_lo, d1 = v_lo, n2 = u_hi, d2 = v_hi;
    while (!d1.is_zero() && !d2.is_zero()) {
        auto [q1, r1] = ZInt::divmod_mag(n1, d1);
        auto [q2, r2] = ZInt::divmod_mag(n2, d2);
        if (q1 != q2 || b + q1 * d > limit) {
            auto [k, rem] = ZInt::divmod_mag(limit - b, d);
            (void)rem;
            a = a + k * c;
            b = b + k * d;
            break;
        }
        ZInt na = c, nb = d;
        c = a + q1 * c;
        d = b + q1 * d;
        a = std::move(na);
        b = std::move(nb);
        n1 = std::move(d1);
        d1 = std::move(r1);
        n2 = std::move(d2);
        d2 = std::move(r2);
    }
    ZInt p = a, q = b, r = c, s = d;
    if (p * s > r * q) {
        std::swap(p, r);
        std::swap(q, s);
    }
    require_invariant(p * v_lo < q * u_lo && u_hi * s < v_hi * r, "strict Pade enclosure");
    require_invariant(r * q - p * s == ZInt(1), "anchor unimodular determinant");
    require_invariant(q.is_pos() && q <= limit && s.is_pos() && s <= limit && q + s > limit, "Farey(2^160) optimality");
    return {p, q, r, s};
}

struct MobiusColumns {
    std::array<ZInt, 7> nominal{};
    std::array<std::array<ZInt, 7>, 7> corners{}; // corners[k][j] = C_{kj}
};

inline MobiusColumns build_mobius_columns(const RationalPair& low, const RationalPair& center, const RationalPair& high) {
    MobiusColumns mc;
    std::array<ZInt, 7> yp{}, zp{};
    yp[0] = ZInt(1);
    zp[0] = ZInt(1);
    for (int i = 1; i <= 6; ++i) {
        yp[i] = yp[i - 1] * center.num;
        zp[i] = zp[i - 1] * center.den;
    }
    for (int j = 0; j < 7; ++j) {
        mc.nominal[j] = yp[j] * zp[6 - j];
        std::vector<ZInt> poly = {ZInt(1)};
        for (int i = 0; i < 6; ++i) {
            const ZInt& u = (i < j) ? low.num : low.den;
            const ZInt& v = (i < j) ? high.num : high.den;
            std::vector<ZInt> nxt(poly.size() + 1, ZInt(0));
            nxt[0] = poly[0] * u;
            for (size_t k = 1; k < poly.size(); ++k) {
                nxt[k] = poly[k] * u + poly[k - 1] * v;
            }
            nxt[poly.size()] = poly.back() * v;
            poly = std::move(nxt);
        }
        for (int k = 0; k < 7; ++k) {
            mc.corners[k][j] = poly[k];
        }
    }
    return mc;
}

struct AuditResult {
    std::array<uint16_t, 64> words{};
    bool certified_feasible = false;
    bool certified_infeasible = false;
    std::string verdict;
    std::string route;
    size_t peak_lane_bits = 0;
    int euclidean_steps = 0;
};

// --- Frozen Lantern v2.8 Policy 1: Symbolic 4-Anchor Atlas Verifier ---
class LanternV28Atlas {
public:
    Front184 front_;
    std::array<AnchorBracket, 4> anchors_;

    LanternV28Atlas() {
        for (int m = 1; m <= 4; ++m) {
            anchors_[m - 1] = compile_quarter_anchor(m);
        }
    }

    AuditResult evaluate(const SevenBinBank& raw_bank, const ZInt& T) const {
        SevenBinBank bank = orient_bank(raw_bank, T);
        AuditResult out;
        ZInt u = T.abs_val();

        if (u.is_zero()) {
            ZInt d(0);
            for (int b = 0; b < 7; ++b) d = d + bank.D[b];
            std::array<ZInt, 64> csum{};
            bool all_zero = true;
            for (size_t c = 0; c < 64; ++c) {
                for (int b = 0; b < 7; ++b) csum[c] = csum[c] + bank.N[c][b];
                if (!csum[c].is_zero()) all_zero = false;
            }
            if (all_zero) {
                out.words.fill(0U);
                out.certified_feasible = true;
                out.verdict = "CERTIFIED_FEASIBLE";
                out.route = "zero_shortcut";
                return out;
            }
            ZInt lhs(0), rhs(0);
            for (size_t c = 0; c < 64; ++c) {
                auto [w, zv] = round_nearest_even_bf16(csum[c], d);
                out.words[c] = w;
                ZInt diff = d * zv - csum[c];
                lhs = lhs + diff * diff;
                rhs = rhs + csum[c] * csum[c];
            }
            ZInt lhs100 = lhs.mul_u64(100ULL);
            out.peak_lane_bits = std::max(lhs100.bit_length(), rhs.bit_length());
            require_invariant(out.peak_lane_bits < kProofLaneBitCap, "Atlas T=0 lane cap");
            out.certified_feasible = (lhs100 <= rhs);
            out.verdict = out.certified_feasible ? "CERTIFIED_FEASIBLE" : "HOLD";
            out.route = out.certified_feasible ? "exact_t0" : "hold";
            return out;
        }

        bool all_zero = true;
        for (size_t c = 0; c < 64 && all_zero; ++c) {
            for (int b = 0; b < 7; ++b) {
                if (!bank.N[c][b].is_zero()) {
                    all_zero = false;
                    break;
                }
            }
        }
        if (all_zero) {
            out.words.fill(0U);
            out.certified_feasible = true;
            out.verdict = "CERTIFIED_FEASIBLE";
            out.route = "zero_shortcut";
            return out;
        }

        RationalPair low, center, high;
        int anchor_idx = -1;
        for (int m = 1; m <= 4; ++m) {
            if (u == ZInt::pow2(147).mul_u64(static_cast<uint64_t>(m))) {
                anchor_idx = m - 1;
                break;
            }
        }
        if (anchor_idx >= 0) {
            const auto& ab = anchors_[anchor_idx];
            low = {ab.p, ab.q};
            center = {ab.r, ab.s}; // Page 4: upper endpoint as proposal argument at anchor
            high = {ab.r, ab.s};
            out.euclidean_steps = 0;
        } else {
            auto [tl, tm, th] = front_.trip(T);
            auto [lo_n, ign1, k0] = farey_neighbors_q184(tl);
            (void)ign1;
            auto [mid_a, mid_c, k1] = farey_neighbors_q184(tm);
            auto [ign2, hi_n, k2] = farey_neighbors_q184(th);
            (void)ign2;
            ZInt S = ZInt::pow2(184);
            bool pick_a = (tm * mid_a.den - mid_a.num * S) * mid_c.den
                       <= (mid_c.num * S - tm * mid_c.den) * mid_a.den;
            low = lo_n;
            center = pick_a ? mid_a : mid_c;
            high = hi_n;
            out.euclidean_steps = k0 + k1 + k2;
            require_invariant(out.euclidean_steps <= 699, "Euclidean step cap 699");
        }

        MobiusColumns mc = build_mobius_columns(low, center, high);
        auto dot7 = [](const std::array<ZInt, 7>& a, const std::array<ZInt, 7>& b) {
            ZInt s(0);
            for (int i = 0; i < 7; ++i) {
                if (!a[i].is_zero() && !b[i].is_zero()) s = s + a[i] * b[i];
            }
            return s;
        };

        ZInt D_nom = dot7(bank.D, mc.nominal);
        std::array<ZInt, 64> z_vals{};
        for (size_t c = 0; c < 64; ++c) {
            auto [w, zv] = round_nearest_even_bf16(dot7(bank.N[c], mc.nominal), D_nom);
            out.words[c] = w;
            z_vals[c] = std::move(zv);
        }

        bool all_pass = true;
        for (int k = 0; k < 7; ++k) {
            ZInt D_c = dot7(bank.D, mc.corners[k]);
            require_invariant(D_c.is_pos() && D_c < ZInt::pow2(1134), "Atlas corner mass width");
            ZInt lhs(0), rhs(0);
            for (size_t c = 0; c < 64; ++c) {
                ZInt N_c = dot7(bank.N[c], mc.corners[k]);
                ZInt diff = D_c * z_vals[c] - N_c;
                lhs = lhs + diff * diff;
                rhs = rhs + N_c * N_c;
            }
            ZInt lhs100 = lhs.mul_u64(100ULL);
            size_t bits = std::max(lhs100.bit_length(), rhs.bit_length());
            require_invariant(bits < kProofLaneBitCap, "Atlas corner comparison exceeded 2549 bits");
            out.peak_lane_bits = std::max(out.peak_lane_bits, bits);
            if (lhs100 > rhs) {
                all_pass = false;
            }
        }
        out.certified_feasible = all_pass;
        out.verdict = all_pass ? "CERTIFIED_FEASIBLE" : "HOLD";
        out.route = all_pass ? (anchor_idx >= 0 ? "anchor_mobius7" : "projective_mobius7") : "hold";
        return out;
    }
};

// --- Shared S = 2^963 Downward Horner + 12-Squaring Weight Generator & 7x7 Gram Matrix ---
struct Weights963Generator {
    std::array<ZInt, 59> C{};

    Weights963Generator() {
        ZInt S = ZInt::pow2(963);
        ZInt denom(1);
        for (size_t k = 0; k <= 58; ++k) {
            if (k > 0) {
                denom = denom.shl(12).mul_u64(k); // 4096^k * k!
            }
            auto [q, r] = ZInt::divmod_mag(S, denom);
            (void)r;
            C[k] = std::move(q);
        }
    }

    std::pair<std::array<ZInt, 7>, ZInt> generate(const ZInt& u) const {
        ZInt S = ZInt::pow2(963);
        std::array<ZInt, 7> L{};
        if (u.is_zero()) {
            L.fill(S);
            return {L, ZInt(0)};
        }
        ZInt h = C[58];
        for (int k = 57; k >= 0; --k) {
            h = C[k] + (u * h).shr_floor(149);
        }
        for (int sq = 0; sq < 12; ++sq) {
            h = (h * h).shr_floor(963);
        }
        L[0] = S;
        L[1] = h;
        for (int j = 2; j <= 6; ++j) {
            L[j] = (L[j - 1] * h).shr_floor(963);
        }
        ZInt A = ZInt::pow2(149);
        ZInt d = (u.mul_u64(8ULL) <= A.mul_u64(5ULL)) ? ZInt::pow2(25) : ZInt::pow2(32);
        return {L, d};
    }
};

struct GramAndPoly12 {
    std::array<std::array<ZInt, 7>, 7> G{};
    std::array<ZInt, 13> f{};
};

inline GramAndPoly12 build_gram_and_poly12(
    const SevenBinBank& bank,
    const std::array<ZInt, 64>& z_vals
) {
    std::array<std::array<ZInt, 7>, 7> nn{};
    std::array<ZInt, 7> nz{};
    ZInt zz(0);
    for (size_t c = 0; c < 64; ++c) {
        zz = zz + z_vals[c] * z_vals[c];
        for (int i = 0; i < 7; ++i) {
            const ZInt& ci = bank.N[c][i];
            if (ci.is_zero()) continue;
            nz[i] = nz[i] + ci * z_vals[c];
            nn[i][i] = nn[i][i] + ci * ci;
            for (int j = i + 1; j < 7; ++j) {
                if (!bank.N[c][j].is_zero()) {
                    ZInt prod = ci * bank.N[c][j];
                    nn[i][j] = nn[i][j] + prod;
                    nn[j][i] = nn[j][i] + prod;
                }
            }
        }
    }
    std::array<ZInt, 7> u_vec{};
    for (int i = 0; i < 7; ++i) {
        u_vec[i] = nz[i].mul_u64(100ULL) - (bank.D[i] * zz).mul_u64(50ULL);
    }
    GramAndPoly12 out;
    for (int i = 0; i < 7; ++i) {
        for (int j = 0; j < 7; ++j) {
            ZInt gij = -(nn[i][j].mul_u64(99ULL)) + bank.D[i] * u_vec[j] + bank.D[j] * u_vec[i];
            out.G[i][j] = gij;
            out.f[i + j] = out.f[i + j] + gij;
        }
    }
    ZInt l1(0);
    for (int k = 0; k <= 12; ++k) l1 = l1 + out.f[k].abs_val();
    require_invariant(l1 < ZInt::pow2(601), "degree-12 margin polynomial height < 2^601");
    return out;
}

// --- Frozen Lantern v2.8 Policy 2: Experimental Polynomial Verifier (Simplex + [1, 3] Prefix + Identity) ---
class LanternV28ExperimentalPoly {
public:
    Weights963Generator wgen_;

    AuditResult evaluate(const SevenBinBank& raw_bank, const ZInt& T) const {
        SevenBinBank bank = orient_bank(raw_bank, T);
        AuditResult out;
        ZInt u = T.abs_val();

        if (u.is_zero()) {
            ZInt d(0);
            for (int b = 0; b < 7; ++b) d = d + bank.D[b];
            std::array<ZInt, 64> csum{};
            bool all_zero = true;
            for (size_t c = 0; c < 64; ++c) {
                for (int b = 0; b < 7; ++b) csum[c] = csum[c] + bank.N[c][b];
                if (!csum[c].is_zero()) all_zero = false;
            }
            if (all_zero) {
                out.words.fill(0U);
                out.certified_feasible = true;
                out.verdict = "CERTIFIED_FEASIBLE";
                out.route = "zero";
                return out;
            }
            ZInt lhs(0), rhs(0);
            for (size_t c = 0; c < 64; ++c) {
                auto [w, zv] = round_nearest_even_bf16(csum[c], d);
                out.words[c] = w;
                ZInt diff = d * zv - csum[c];
                lhs = lhs + diff * diff;
                rhs = rhs + csum[c] * csum[c];
            }
            out.certified_feasible = (lhs.mul_u64(100ULL) <= rhs);
            out.verdict = out.certified_feasible ? "CERTIFIED_FEASIBLE" : "HOLD";
            out.route = out.certified_feasible ? "exact0" : "hold";
            return out;
        }

        bool all_zero = true;
        for (size_t c = 0; c < 64 && all_zero; ++c) {
            for (int b = 0; b < 7; ++b) {
                if (!bank.N[c][b].is_zero()) {
                    all_zero = false;
                    break;
                }
            }
        }
        if (all_zero) {
            out.words.fill(0U);
            out.certified_feasible = true;
            out.verdict = "CERTIFIED_FEASIBLE";
            out.route = "zero";
            return out;
        }

        auto [L, d] = wgen_.generate(u);
        ZInt D_L(0);
        for (int j = 0; j < 7; ++j) D_L = D_L + L[j] * bank.D[j];
        std::array<ZInt, 64> z_vals{};
        for (size_t c = 0; c < 64; ++c) {
            ZInt N_L(0);
            for (int j = 0; j < 7; ++j) N_L = N_L + L[j] * bank.N[c][j];
            auto [w, zv] = round_nearest_even_bf16(N_L, D_L);
            out.words[c] = w;
            z_vals[c] = std::move(zv);
        }

        GramAndPoly12 gp = build_gram_and_poly12(bank, z_vals);
        bool ident_zero = true;
        for (int k = 0; k <= 12; ++k) {
            if (!gp.f[k].is_zero()) {
                ident_zero = false;
                break;
            }
        }
        if (ident_zero) {
            out.certified_feasible = true;
            out.verdict = "CERTIFIED_FEASIBLE";
            out.route = "identity";
            return out;
        }

        // [1, 3] Pascal shift + dyadic prefix test
        static constexpr uint64_t kComb[13][13] = {
            {1},
            {1,1},
            {1,2,1},
            {1,3,3,1},
            {1,4,6,4,1},
            {1,5,10,10,5,1},
            {1,6,15,20,15,6,1},
            {1,7,21,35,35,21,7,1},
            {1,8,28,56,70,56,28,8,1},
            {1,9,36,84,126,126,84,36,9,1},
            {1,10,45,120,210,252,210,120,45,10,1},
            {1,11,55,165,330,462,462,330,165,55,11,1},
            {1,12,66,220,495,792,924,792,495,220,66,12,1}
        };
        ZInt acc(0);
        bool prefix_ok = true;
        for (int j = 0; j <= 12; ++j) {
            ZInt bj(0);
            for (int k = j; k <= 12; ++k) {
                bj = bj + gp.f[k].mul_u64(kComb[k][j]);
            }
            acc = acc + bj.shl(static_cast<size_t>(j));
            if (acc.is_neg()) {
                prefix_ok = false;
            }
        }
        if (prefix_ok) {
            out.certified_feasible = true;
            out.verdict = "CERTIFIED_FEASIBLE";
            out.route = "prefix";
            return out;
        }

        // 7-vertex simplex margin C_triangle >= 0
        std::array<ZInt, 7> v{};
        ZInt m(0);
        for (int i = 0; i < 7; ++i) {
            for (int j = 0; j < 7; ++j) {
                v[i] = v[i] + gp.G[i][j] * L[j];
            }
            m = m + L[i] * v[i];
        }
        bool simplex_ok = !m.is_neg();
        ZInt d2 = d * d;
        for (int i = 1; i <= 6 && simplex_ok; ++i) {
            ZInt vert = m + (d * v[i]).shl(1) + d2 * gp.G[i][i];
            if (vert.is_neg()) simplex_ok = false;
        }
        out.certified_feasible = simplex_ok;
        out.verdict = simplex_ok ? "CERTIFIED_FEASIBLE" : "HOLD";
        out.route = simplex_ok ? "simplex" : "hold";
        return out;
    }
};

// --- Carbon Lantern v2.9: Fixed-Cost Square-Free + Localized Dyadic Mobius-Bernstein + Directed Horner + Nearest-Word Certifier ---
namespace poly_z {

using Poly = std::vector<ZInt>; // ascending degree: p[0] + p[1] x + ...

inline Poly trim(Poly p) {
    while (!p.empty() && p.back().is_zero()) p.pop_back();
    return p;
}

inline std::pair<ZInt, Poly> content_and_primitive(Poly p) {
    p = trim(std::move(p));
    if (p.empty()) return {ZInt(0), {}};
    ZInt g(0);
    for (const auto& c : p) {
        g = ZInt::gcd(g, c);
    }
    bool neg_lead = p.back().is_neg();
    for (auto& c : p) {
        auto [q, r] = ZInt::divmod_mag(c, g);
        require_invariant(r.is_zero(), "content exact division");
        int sgn = c.sign_ * (neg_lead ? -1 : 1);
        q.sign_ = q.is_zero() ? 0 : sgn;
        c = std::move(q);
    }
    if (neg_lead) g = -g;
    return {g, p};
}

inline Poly deriv(const Poly& p) {
    if (p.size() <= 1) return {};
    Poly out(p.size() - 1);
    for (size_t i = 1; i < p.size(); ++i) {
        out[i - 1] = p[i].mul_u64(static_cast<uint64_t>(i));
    }
    return trim(std::move(out));
}

inline Poly mul(const Poly& a, const Poly& b) {
    if (a.empty() || b.empty()) return {};
    Poly out(a.size() + b.size() - 1, ZInt(0));
    for (size_t i = 0; i < a.size(); ++i) {
        for (size_t j = 0; j < b.size(); ++j) {
            out[i + j] = out[i + j] + a[i] * b[j];
        }
    }
    return trim(std::move(out));
}

inline Poly pseudo_rem_prim(Poly a, Poly b) {
    a = trim(std::move(a));
    b = trim(std::move(b));
    require_invariant(!b.empty(), "pseudo_rem division by zero poly");
    size_t db = b.size() - 1;
    const ZInt& lead_b = b.back();
    while (!a.empty() && a.size() - 1 >= db) {
        size_t da = a.size() - 1;
        size_t shift = da - db;
        ZInt lead_a = a.back();
        ZInt g = ZInt::gcd(lead_a, lead_b);
        auto [ma_mag, r1] = ZInt::divmod_mag(lead_b, g);
        auto [mb_mag, r2] = ZInt::divmod_mag(lead_a, g);
        (void)r1;
        (void)r2;
        ZInt ma = ma_mag;
        ma.sign_ = ma.is_zero() ? 0 : lead_b.sign_;
        ZInt mb = mb_mag;
        mb.sign_ = mb.is_zero() ? 0 : lead_a.sign_;
        for (auto& x : a) x = x * ma;
        for (size_t j = 0; j <= db; ++j) {
            a[shift + j] = a[shift + j] - mb * b[j];
        }
        a = content_and_primitive(std::move(a)).second;
    }
    return a;
}

inline Poly gcd_prim(Poly a, Poly b) {
    a = content_and_primitive(std::move(a)).second;
    b = content_and_primitive(std::move(b)).second;
    int steps = 0;
    while (!b.empty()) {
        Poly r = pseudo_rem_prim(a, b);
        a = std::move(b);
        b = std::move(r);
        ++steps;
        require_invariant(steps <= 13, "poly gcd step cap 13");
    }
    return a;
}

inline Poly exact_div(Poly a, const Poly& b_in) {
    a = trim(std::move(a));
    Poly b = trim(b_in);
    require_invariant(!b.empty(), "poly exact_div by zero");
    if (a.empty()) return {};
    require_invariant(a.size() >= b.size(), "poly exact_div degree");
    size_t da = a.size() - 1;
    size_t db = b.size() - 1;
    Poly q(da - db + 1, ZInt(0));
    for (size_t step = 0; step <= da - db; ++step) {
        size_t k = (da - db) - step;
        const ZInt& num = a[k + db];
        const ZInt& den = b[db];
        auto [qmag, rmag] = ZInt::divmod_mag(num, den);
        require_invariant(rmag.is_zero(), "poly exact_div nonzero remainder");
        ZInt qk = qmag;
        qk.sign_ = qk.is_zero() ? 0 : (num.sign_ * den.sign_);
        q[k] = qk;
        for (size_t j = 0; j <= db; ++j) {
            a[k + j] = a[k + j] - qk * b[j];
        }
    }
    require_invariant(trim(std::move(a)).empty(), "poly exact_div residual");
    return trim(std::move(q));
}

// Yun square-free odd-multiplicity extraction over Z[x]:
// f(x) = sgn * c * F_even(x)^2 * G_odd(x), where G_odd is primitive square-free.
// For transcendental X = exp(|T|/2^149) (T != 0), F_even(X)^2 > 0 strictly by Lindemann-Weierstrass!
inline std::pair<int, Poly> odd_multiplicity_squarefree_core(const Poly& f_in) {
    Poly f = trim(f_in);
    if (f.empty()) return {0, {}};
    auto [cont, p] = content_and_primitive(std::move(f));
    int sgn = cont.is_pos() ? 1 : -1;
    Poly g = gcd_prim(p, deriv(p));
    if (g.size() <= 1) {
        return {sgn, p};
    }
    Poly w = exact_div(p, g);
    Poly odd_core = {ZInt(1)};
    int mult = 1;
    while (w.size() > 1) {
        Poly y = gcd_prim(w, g);
        Poly z = exact_div(w, y);
        if ((mult & 1) == 1 && z.size() > 1) {
            odd_core = content_and_primitive(mul(odd_core, z)).second;
        }
        w = std::move(y);
        g = exact_div(g, w);
        ++mult;
    }
    return {sgn, odd_core};
}

} // namespace poly_z

class LanternV29FixedCostVerifier {
public:
    Weights963Generator wgen_;

    // Localized Mobius-Bernstein sign check on [a / 2^156, b / 2^156] containing X:
    // Every intermediate integer stays strictly < 2^2525 < 2^2549 (< 2,560-bit proof lane!).
    static std::pair<int, size_t> localized_mobius_bernstein_sign_2560(
        const poly_z::Poly& poly_asc,
        const ZInt& L1_963
    ) {
        if (poly_asc.empty()) return {0, 0};
        size_t d = poly_asc.size() - 1;
        if (d == 0) {
            return {poly_asc[0].is_pos() ? 1 : -1, poly_asc[0].bit_length()};
        }
        constexpr size_t kShift = 963 - 156; // 807
        ZInt a = L1_963.shr_floor(kShift);
        ZInt b = (L1_963 + ZInt::pow2(21)).shr_floor(kShift) + ZInt(1);
        ZInt q = ZInt::pow2(156);

        std::vector<ZInt> B(d + 1, ZInt(0));
        size_t peak_bits = 0;
        for (size_t j = 0; j <= d; ++j) {
            if (poly_asc[j].is_zero()) continue;
            std::vector<ZInt> row = {poly_asc[j]};
            for (size_t i = 0; i < d; ++i) {
                const ZInt& u = (i < j) ? a : q;
                const ZInt& v = (i < j) ? b : q;
                std::vector<ZInt> nxt(row.size() + 1, ZInt(0));
                nxt[0] = row[0] * u;
                for (size_t k = 1; k < row.size(); ++k) {
                    nxt[k] = row[k] * u + row[k - 1] * v;
                }
                nxt[row.size()] = row.back() * v;
                row = std::move(nxt);
            }
            for (size_t k = 0; k <= d; ++k) {
                B[k] = B[k] + row[k];
                peak_bits = std::max({peak_bits, row[k].bit_length(), B[k].bit_length()});
            }
        }
        require_invariant(peak_bits < kProofLaneBitCap, "v2.9 Mobius-Bernstein exceeded 2549-bit lane cap");
        bool all_nonneg = true, has_pos = false;
        bool all_nonpos = true, has_neg = false;
        for (const auto& bk : B) {
            if (bk.is_neg()) { all_nonneg = false; has_neg = true; }
            if (bk.is_pos()) { all_nonpos = false; has_pos = true; }
        }
        if (all_nonneg && has_pos) return {1, peak_bits};
        if (all_nonpos && has_neg) return {-1, peak_bits};
        return {0, peak_bits}; // 0 means unresolved by Mobius-Bernstein
    }

    // Directed fixed-point interval Horner sign check at scale S_G = 2^(963 - shift_bits):
    // Every intermediate product stays strictly < 2^2535 < 2^2549 (< 2,560-bit proof lane!).
    static std::pair<int, size_t> directed_horner_sign_2560(
        const poly_z::Poly& poly_asc,
        const ZInt& L1_963,
        size_t shift_bits
    ) {
        if (poly_asc.empty()) return {0, 0};
        if (poly_asc.size() == 1) {
            return {poly_asc[0].is_pos() ? 1 : -1, poly_asc[0].bit_length()};
        }
        size_t p_scale = 963 - shift_bits;
        ZInt x_lo = L1_963.shr_floor(shift_bits);
        ZInt x_hi = (L1_963 + ZInt::pow2(21) + ZInt::pow2(shift_bits) - ZInt(1)).shr_floor(shift_bits);
        ZInt lo = poly_asc.back().shl(p_scale);
        ZInt hi = lo;
        size_t peak_bits = lo.bit_length();
        for (size_t idx = poly_asc.size() - 1; idx > 0; --idx) {
            const ZInt& c = poly_asc[idx - 1];
            ZInt p1 = lo * (!lo.is_neg() ? x_lo : x_hi);
            ZInt p2 = hi * (!hi.is_neg() ? x_hi : x_lo);
            peak_bits = std::max({peak_bits, p1.bit_length(), p2.bit_length()});
            require_invariant(peak_bits < kProofLaneBitCap, "v2.9 directed Horner exceeded 2549-bit lane cap");
            ZInt c_scaled = c.shl(p_scale);
            lo = c_scaled + p1.shr_floor(p_scale);
            hi = c_scaled + p2.shr_ceil(p_scale);
        }
        if (lo.is_pos()) return {1, peak_bits};
        if (hi.is_neg()) return {-1, peak_bits};
        return {0, peak_bits};
    }

    // Automatic 64-coordinate BF16 midpoint nearest-word verifier (< 2,235 bits < 2,549-bit cap):
    // Proves Z is the unique exact nearest-even BF16 vector to Y(X), turning P_Z(X) < 0 into CERTIFIED_INFEASIBLE!
    static std::pair<bool, size_t> certify_nearest_words_2560(
        const SevenBinBank& bank,
        const std::array<uint16_t, 64>& words,
        const std::array<ZInt, 64>& z_vals,
        const ZInt& L1_963
    ) {
        size_t peak_bits = 0;
        std::map<std::array<ZInt, 7>, size_t> unique_cols;
        for (size_t c = 0; c < 64; ++c) {
            unique_cols.emplace(bank.N[c], c);
        }
        for (const auto& [col, c_idx] : unique_cols) {
            uint16_t w_code = words[c_idx];
            const ZInt& z_val = z_vals[c_idx];
            int32_t level_idx = ((w_code & 0x8000U) != 0)
                ? -static_cast<int32_t>(w_code & 0x7fffU)
                : static_cast<int32_t>(w_code);
            for (int32_t side : {-1, 1}) {
                int32_t adj_idx = level_idx + side;
                if (std::abs(adj_idx) > static_cast<int32_t>(kBf16UnitOne)) continue;
                uint16_t adj_code = static_cast<uint16_t>(std::abs(adj_idx) + (adj_idx < 0 ? 0x8000U : 0U));
                ZInt adj_val = decode_bf16_subnormal_units(adj_code);
                ZInt sum_z = z_val + adj_val;
                poly_z::Poly mpoly(7);
                for (int j = 0; j < 7; ++j) {
                    ZInt term = sum_z * bank.D[j] - col[j].shl(1);
                    mpoly[j] = (side < 0) ? (-term) : term;
                }
                mpoly = poly_z::trim(std::move(mpoly));
                if (mpoly.empty()) {
                    if ((level_idx & 1) != 0) return {false, peak_bits};
                    continue;
                }
                auto [sgn, pb] = directed_horner_sign_2560(mpoly, L1_963, 7);
                peak_bits = std::max(peak_bits, pb);
                if (sgn != 1) return {false, peak_bits};
            }
        }
        return {true, peak_bits};
    }

    AuditResult evaluate(const SevenBinBank& raw_bank, const ZInt& T) const {
        SevenBinBank bank = orient_bank(raw_bank, T);
        AuditResult out;
        ZInt u = T.abs_val();

        if (u.is_zero()) {
            ZInt d(0);
            for (int b = 0; b < 7; ++b) d = d + bank.D[b];
            std::array<ZInt, 64> csum{};
            bool all_zero = true;
            for (size_t c = 0; c < 64; ++c) {
                for (int b = 0; b < 7; ++b) csum[c] = csum[c] + bank.N[c][b];
                if (!csum[c].is_zero()) all_zero = false;
            }
            if (all_zero) {
                out.words.fill(0U);
                out.certified_feasible = true;
                out.verdict = "CERTIFIED_FEASIBLE";
                out.route = "zero_shortcut";
                return out;
            }
            ZInt lhs(0), rhs(0);
            for (size_t c = 0; c < 64; ++c) {
                auto [w, zv] = round_nearest_even_bf16(csum[c], d);
                out.words[c] = w;
                ZInt diff = d * zv - csum[c];
                lhs = lhs + diff * diff;
                rhs = rhs + csum[c] * csum[c];
            }
            ZInt lhs100 = lhs.mul_u64(100ULL);
            out.peak_lane_bits = std::max(lhs100.bit_length(), rhs.bit_length());
            require_invariant(out.peak_lane_bits < kProofLaneBitCap, "v2.9 T=0 lane cap");
            if (lhs100 <= rhs) {
                out.certified_feasible = true;
                out.verdict = "CERTIFIED_FEASIBLE";
            } else {
                out.certified_infeasible = true;
                out.verdict = "CERTIFIED_INFEASIBLE";
            }
            out.route = "exact_t0";
            return out;
        }

        bool all_zero = true;
        for (size_t c = 0; c < 64 && all_zero; ++c) {
            for (int b = 0; b < 7; ++b) {
                if (!bank.N[c][b].is_zero()) {
                    all_zero = false;
                    break;
                }
            }
        }
        if (all_zero) {
            out.words.fill(0U);
            out.certified_feasible = true;
            out.verdict = "CERTIFIED_FEASIBLE";
            out.route = "zero_shortcut";
            return out;
        }

        auto [L, d_unused] = wgen_.generate(u);
        (void)d_unused;
        ZInt D_L(0);
        for (int j = 0; j < 7; ++j) D_L = D_L + L[j] * bank.D[j];
        std::array<ZInt, 64> z_vals{};
        for (size_t c = 0; c < 64; ++c) {
            ZInt N_L(0);
            for (int j = 0; j < 7; ++j) N_L = N_L + L[j] * bank.N[c][j];
            auto [w, zv] = round_nearest_even_bf16(N_L, D_L);
            out.words[c] = w;
            z_vals[c] = std::move(zv);
        }

        GramAndPoly12 gp = build_gram_and_poly12(bank, z_vals);
        poly_z::Poly f_poly(gp.f.begin(), gp.f.end());
        f_poly = poly_z::trim(std::move(f_poly));
        if (f_poly.empty()) {
            out.certified_feasible = true;
            out.verdict = "CERTIFIED_FEASIBLE";
            out.route = "exact_identity";
            return out;
        }

        auto [lead_sgn, g_odd] = poly_z::odd_multiplicity_squarefree_core(f_poly);
        poly_z::Poly g_signed = g_odd;
        if (lead_sgn < 0) {
            for (auto& c : g_signed) c = -c;
        }

        if (g_signed.size() == 1) {
            if (g_signed[0].is_pos()) {
                out.certified_feasible = true;
                out.verdict = "CERTIFIED_FEASIBLE";
                out.route = "pure_square_lindemann";
                out.peak_lane_bits = g_signed[0].bit_length();
                return out;
            }
            auto [near_ok, pb_n] = certify_nearest_words_2560(bank, out.words, z_vals, L[1]);
            out.peak_lane_bits = pb_n;
            out.certified_infeasible = near_ok;
            out.verdict = near_ok ? "CERTIFIED_INFEASIBLE" : "HOLD";
            out.route = "pure_neg_square_lindemann";
            return out;
        }

        auto [mb_sgn, pb_mb] = localized_mobius_bernstein_sign_2560(g_signed, L[1]);
        if (mb_sgn == 1) {
            out.certified_feasible = true;
            out.verdict = "CERTIFIED_FEASIBLE";
            out.route = "squarefree_localized_mobius";
            out.peak_lane_bits = pb_mb;
            return out;
        }
        if (mb_sgn == -1) {
            auto [near_ok, pb_n] = certify_nearest_words_2560(bank, out.words, z_vals, L[1]);
            out.peak_lane_bits = std::max(pb_mb, pb_n);
            out.certified_infeasible = near_ok;
            out.verdict = near_ok ? "CERTIFIED_INFEASIBLE" : "HOLD";
            out.route = "squarefree_localized_mobius_neg";
            return out;
        }

        auto [dh_sgn, pb_dh] = directed_horner_sign_2560(g_signed, L[1], 15);
        out.peak_lane_bits = std::max(pb_mb, pb_dh);
        if (dh_sgn == 1) {
            out.certified_feasible = true;
            out.verdict = "CERTIFIED_FEASIBLE";
            out.route = "squarefree_directed_horner";
            return out;
        }
        if (dh_sgn == -1) {
            auto [near_ok, pb_n] = certify_nearest_words_2560(bank, out.words, z_vals, L[1]);
            out.peak_lane_bits = std::max(out.peak_lane_bits, pb_n);
            out.certified_infeasible = near_ok;
            out.verdict = near_ok ? "CERTIFIED_INFEASIBLE" : "HOLD";
            out.route = "squarefree_directed_horner_neg";
            return out;
        }

        out.verdict = "HOLD";
        out.route = "hold_sub_942bit_root";
        return out;
    }
};

// --- Deterministic Bank Builders for Historical Pair, Page 8 Contacts, Unseen 96-Case Panel, and 7-Bin LLL Pair ---
inline uint16_t pow2_bf16_word(size_t k) {
    uint16_t w = (k < 8) ? static_cast<uint16_t>(1U << k) : static_cast<uint16_t>(128U * (k - 6));
    require_invariant(decode_bf16_subnormal_units(w) == ZInt::pow2(k), "pow2_bf16_word");
    return w;
}

inline std::vector<InputRow> build_historical_v27_pair_rows(const ZInt& K_val) {
    std::vector<InputRow> out;
    auto add_group = [&](int32_t j, int32_t b, uint16_t w) {
        std::array<uint16_t, 64> v1{}, v2{}, v3{};
        v1[63] = 10U;
        v2[63] = w;
        out.push_back({j, b, v1, 1U});
        out.push_back({j, b, v2, 1U});
        out.push_back({j, b, v3, 9U});
    };
    add_group(0, 1, pow2_bf16_word(56));
    size_t bl = K_val.bit_length();
    for (size_t i = 0; i < bl; ++i) {
        if (K_val.get_bit(i)) {
            int32_t j = std::min<int32_t>(0, static_cast<int32_t>(i) - 144);
            size_t p = (i > 144) ? (i - 144) : 0;
            add_group(j, 0, static_cast<uint16_t>(0x8000U + pow2_bf16_word(p)));
        }
    }
    return out;
}

inline std::vector<std::pair<int32_t, uint16_t>> encode_int_to_bf16_chunks(const ZInt& val, bool minimize_j_shift) {
    std::vector<std::pair<int32_t, uint16_t>> out;
    ZInt rem = val.abs_val();
    uint16_t sgn_bit = val.is_neg() ? 0x8000U : 0U;
    while (!rem.is_zero()) {
        size_t tz = rem.count_trailing_zeros();
        uint64_t chunk = rem.shr_mag(tz).low_u64() & 0xffULL;
        size_t top = 0;
        for (uint64_t tmp = chunk >> 1; tmp != 0ULL; tmp >>= 1) ++top;
        size_t j_shift = 0;
        size_t bf_tz = 0;
        if (minimize_j_shift) {
            size_t bf_tz_cap = 125 + (7 - top);
            bf_tz = std::min(tz, bf_tz_cap);
            j_shift = tz - bf_tz;
        } else {
            j_shift = std::min<size_t>(144, tz);
            bf_tz = tz - j_shift;
        }
        require_invariant(j_shift <= 144, "BF16 chunk j_shift > 144");
        int32_t j_exp = static_cast<int32_t>(j_shift) - 144;
        uint16_t w = 0;
        if (bf_tz + top < 7) {
            w = static_cast<uint16_t>(chunk << bf_tz);
        } else {
            size_t shift_up = 7 - top;
            uint64_t m_norm = chunk << shift_up;
            size_t exp_bf = (bf_tz - shift_up) + 1;
            require_invariant(exp_bf >= 1 && exp_bf <= 126, "BF16 chunk exp range");
            w = static_cast<uint16_t>((exp_bf << 7) + (m_norm - 128ULL));
        }
        uint16_t word = static_cast<uint16_t>(sgn_bit + w);
        out.push_back({j_exp, word});
        rem = rem - ZInt::from_u64(chunk).shl(tz);
    }
    return out;
}

inline std::vector<InputRow> poly_to_compact_binary_rows(
    const std::array<ZInt, 7>& D_poly,
    const std::array<ZInt, 7>& N1_poly,
    const std::array<ZInt, 7>& N2_poly,
    const ZInt& T_val
) {
    std::vector<InputRow> rows;
    for (int b = 0; b < 7; ++b) {
        const ZInt& db = D_poly[b];
        const ZInt& n1 = N1_poly[b];
        const ZInt& n2 = N2_poly[b];
        if (db.is_zero() && n1.is_zero() && n2.is_zero()) continue;
        ZInt mass_used(0);
        for (auto [coord, val] : {std::pair<size_t, ZInt>{62, n1}, std::pair<size_t, ZInt>{63, n2}}) {
            for (auto [j_exp, word] : encode_int_to_bf16_chunks(val, true)) {
                std::array<uint16_t, 64> v{};
                v[coord] = word;
                rows.push_back({j_exp, b, v, 1U});
                mass_used = mass_used + ZInt::pow2(static_cast<size_t>(144 + j_exp));
            }
        }
        require_invariant(mass_used <= db, "compact row mass_used exceeds D_b");
        ZInt rem_d = db - mass_used;
        ZInt high_chunks = rem_d.shr_mag(144);
        if (!high_chunks.is_zero()) {
            std::array<uint16_t, 64> v{};
            rows.push_back({0, b, v, static_cast<uint32_t>(high_chunks.low_u64())});
            rem_d = rem_d - high_chunks.shl(144);
        }
        while (!rem_d.is_zero()) {
            size_t tz = rem_d.count_trailing_zeros();
            std::array<uint16_t, 64> v{};
            rows.push_back({static_cast<int32_t>(tz) - 144, b, v, 1U});
            rem_d = rem_d - ZInt::pow2(tz);
        }
    }
    if (T_val.is_neg()) {
        for (auto& r : rows) r.slope_b = 6 - r.slope_b;
    }
    return rows;
}

inline std::array<ZInt, 7> lll_7bin_obstruction_coeffs() {
    return {
        ZInt::from_dec("8048106174130158653035580629729908057630882638670751234728494656"),
        ZInt::from_dec("-6607574673277453531065591247294509162316072031246638978695228069"),
        ZInt::from_dec("8666374385007878640877888070665081082239581490791845836454521140"),
        ZInt::from_dec("2533403350888980644797368277814525562349533461600422797933756005"),
        ZInt::from_dec("5356367344136499821962208581755452959575226425216083631508877413"),
        ZInt::from_dec("7358732150489851857256036068015717008360641879672858840339724326"),
        ZInt::from_dec("-3692320445191178279814725668945551083898776437506601687655931407")
    };
}

inline std::vector<InputRow> build_lll_7bin_request_rows(int sign_mult) {
    std::vector<InputRow> rows;
    std::array<uint16_t, 64> v10{}, v0{};
    v10[63] = 10U;
    rows.push_back({0, 0, v10, 1000U});
    rows.push_back({0, 0, v0, 10000U});
    auto coeffs = lll_7bin_obstruction_coeffs();
    for (int b = 0; b < 7; ++b) {
        ZInt c = (sign_mult >= 0) ? coeffs[b] : (-coeffs[b]);
        for (auto [j_exp, w] : encode_int_to_bf16_chunks(c, false)) {
            std::array<uint16_t, 64> vw{};
            vw[63] = w;
            rows.push_back({j_exp, b, v10, 1U});
            rows.push_back({j_exp, b, vw, 1U});
            rows.push_back({j_exp, b, v0, 9U});
        }
    }
    return rows;
}

struct BenchmarkCase {
    std::string cohort;
    std::string name;
    ZInt T;
    std::vector<InputRow> rows;
    bool expected_feasible = false;
};

inline std::vector<BenchmarkCase> build_c23_benchmark_cases() {
    std::vector<BenchmarkCase> cases;
    ZInt A = ZInt::pow2(149);

    // 1. Historical v2.7 disputed pair (2 cases)
    ZInt K_hist = ZInt::from_dec("4368110485168730244370696643561179479687259917244808728041127");
    cases.push_back({"pair_2", "v27_disputed_K_feasible", A, build_historical_v27_pair_rows(K_hist), true});
    cases.push_back({"pair_2", "v27_disputed_Kplus1_infeasible", A, build_historical_v27_pair_rows(K_hist + ZInt(1)), false});

    // 2. Astra Page 8 eighth-order contacts at T = 1 (4 cases, 25,344 tokens each in canonical form; compact-encoded here with identical bank!)
    {
        poly_z::Poly u = {ZInt(-1), ZInt(1)};
        poly_z::Poly u2 = poly_z::mul(u, u);
        poly_z::Poly u5 = {ZInt(1)};
        for (int i = 0; i < 5; ++i) u5 = poly_z::mul(u5, u);
        poly_z::Poly u6 = poly_z::mul(u5, u);
        poly_z::Poly g = {ZInt(2), ZInt(6), ZInt(6), ZInt(2)};
        poly_z::Poly g2 = poly_z::mul(g, g);
        poly_z::Poly neg_u6 = u6;
        for (auto& c : neg_u6) c = -c;
        poly_z::Poly w4 = poly_z::mul({ZInt(3), ZInt(-1)}, u5);

        std::vector<std::tuple<std::string, poly_z::Poly, bool>> specs = {
            {"page8_u6_feas", u6, true},
            {"page8_neg_u6_infeas", neg_u6, false},
            {"page8_zero_feas", {}, true},
            {"page8_3mx_u5_feas", w4, true}
        };
        for (const auto& [nm, wp, feas] : specs) {
            std::array<ZInt, 7> H{}, Fp{}, Jp{}, Dp{}, N1p{}, N2p{};
            for (size_t i = 0; i < u2.size(); ++i) H[i] = H[i] + u2[i];
            for (size_t i = 0; i < g2.size(); ++i) H[i] = H[i] + g2[i];
            for (size_t i = 0; i < wp.size(); ++i) H[i] = H[i] + wp[i];
            Fp = H;
            for (size_t i = 0; i < u2.size(); ++i) Fp[i] = Fp[i] - u2[i].shl(1);
            poly_z::Poly ug = poly_z::mul(u, g);
            for (size_t i = 0; i < ug.size(); ++i) Jp[i] = ug[i].shl(1);
            for (int i = 0; i < 7; ++i) {
                Dp[i] = H[i].mul_u64(99ULL);
                N1p[i] = H[i].mul_u64(100ULL) + Fp[i].mul_u64(10ULL);
                N2p[i] = Jp[i].mul_u64(10ULL);
            }
            cases.push_back({"page8_contact_4", nm, ZInt(1), poly_to_compact_binary_rows(Dp, N1p, N2p, ZInt(1)), feas});
        }
    }

    // 3. Astra Page 8 circular contacts & radial neighbors (72 cases: 24 ticks x 3 modes)
    {
        std::array<ZInt, 7> Db = {ZInt(99), ZInt(99), ZInt(99), ZInt(99), ZInt(0), ZInt(0), ZInt(0)};
        std::array<ZInt, 7> N1b = {ZInt(110), ZInt(110), ZInt(90), ZInt(90), ZInt(0), ZInt(0), ZInt(0)};
        std::array<ZInt, 7> N2b = {ZInt(0), ZInt(20), ZInt(20), ZInt(0), ZInt(0), ZInt(0), ZInt(0)};
        int idx = 0;
        for (uint64_t k = 1; k <= 12; ++k) {
            auto [tp, rem] = ZInt::divmod_mag(A.mul_u64(k), ZInt(13));
            (void)rem;
            for (ZInt tq : {tp, -tp}) {
                for (auto [mname, delta, feas] : {
                    std::tuple<const char*, int64_t, bool>{"contact", 0, true},
                    std::tuple<const char*, int64_t, bool>{"inward", +1, true},
                    std::tuple<const char*, int64_t, bool>{"outward", -1, false}
                }) {
                    auto N1p = N1b;
                    N1p[0] = N1p[0] + ZInt(delta);
                    cases.push_back({
                        "curve_72",
                        "curve_" + std::to_string(idx) + "_" + mname,
                        tq,
                        poly_to_compact_binary_rows(Db, N1p, N2b, tq),
                        feas
                    });
                }
                ++idx;
            }
        }
    }

    // 4. Unseen 96-Case Nonradial Interior High-Order Contact Panel (Families A, B, C)
    {
        struct RatRootSpec {
            int64_t p0;
            int64_t q0;
            const char* tick_dec;
        };
        const std::array<RatRootSpec, 8> rat_roots = {{
            {4, 3, "205296787069836555813952633423188500793555528"},
            {3, 2, "289349570010075100014025201462943604473308191"},
            {5, 3, "364537346447546473646968338443292243655747333"},
            {7, 4, "399355171066329884556897841584905007423637993"},
            {2, 1, "494646357079911655827977834886132105266863720"},
            {9, 4, "578699140020150200028050402925887208946616383"},
            {11, 5, "562661974188468071485107191996753259624500047"},
            {12, 5, "624755367712276838008987331328971966877980107"}
        }};
        for (const auto& rs : rat_roots) {
            ZInt t_low = ZInt::from_dec(rs.tick_dec);
            poly_z::Poly A_lin = {ZInt(-rs.p0), ZInt(rs.q0)};
            poly_z::Poly A2 = poly_z::mul(A_lin, A_lin);
            poly_z::Poly A5 = {ZInt(1)};
            for (int i = 0; i < 5; ++i) A5 = poly_z::mul(A5, A_lin);
            poly_z::Poly A6 = poly_z::mul(A5, A_lin);
            poly_z::Poly neg_A6 = A6;
            for (auto& c : neg_A6) c = -c;
            poly_z::Poly W_7th = poly_z::mul({ZInt(3), ZInt(-1)}, A5);
            int64_t p0 = rs.p0, q0 = rs.q0;
            poly_z::Poly B_poly = {
                ZInt(64 * p0 * p0 * p0),
                ZInt(64 * p0 * p0 * q0),
                ZInt(64 * p0 * q0 * q0),
                ZInt(64 * q0 * q0 * q0)
            };
            poly_z::Poly B2 = poly_z::mul(B_poly, B_poly);
            poly_z::Poly JB = poly_z::mul(A_lin, B_poly);

            for (const auto& [wtag, wp, feas] : {
                std::tuple<std::string, poly_z::Poly, bool>{"famA_8th_feas", A6, true},
                std::tuple<std::string, poly_z::Poly, bool>{"famA_8th_infeas", neg_A6, false}
            }) {
                std::array<ZInt, 7> H{}, Fp{}, Jp{}, Dp{}, N1p{}, N2p{};
                for (size_t i = 0; i < A2.size(); ++i) H[i] = H[i] + A2[i];
                for (size_t i = 0; i < B2.size(); ++i) H[i] = H[i] + B2[i];
                for (size_t i = 0; i < wp.size(); ++i) H[i] = H[i] + wp[i];
                Fp = H;
                for (size_t i = 0; i < A2.size(); ++i) Fp[i] = Fp[i] - A2[i].shl(1);
                for (size_t i = 0; i < JB.size(); ++i) Jp[i] = JB[i].shl(1);
                for (int i = 0; i < 7; ++i) {
                    Dp[i] = H[i].mul_u64(99ULL);
                    N1p[i] = H[i].mul_u64(100ULL) + Fp[i].mul_u64(10ULL);
                    N2p[i] = Jp[i].mul_u64(10ULL);
                }
                for (int orient : {1, -1}) {
                    ZInt Tq = (orient > 0) ? t_low : (-t_low);
                    std::string nm = "rat_" + std::to_string(p0) + "_" + std::to_string(q0) + "_" + wtag + "_s" + std::to_string(orient);
                    cases.push_back({"unseen_nonradial_96", nm, Tq, poly_to_compact_binary_rows(Dp, N1p, N2p, Tq), feas});
                }
            }

            // Family B: 7th-order sign-changing
            {
                std::array<ZInt, 7> H{}, Fp{}, Jp{}, Dp{}, N1p{}, N2p{};
                for (size_t i = 0; i < A2.size(); ++i) H[i] = H[i] + A2[i];
                for (size_t i = 0; i < B2.size(); ++i) H[i] = H[i] + B2[i];
                for (size_t i = 0; i < W_7th.size(); ++i) H[i] = H[i] + W_7th[i];
                Fp = H;
                for (size_t i = 0; i < A2.size(); ++i) Fp[i] = Fp[i] - A2[i].shl(1);
                for (size_t i = 0; i < JB.size(); ++i) Jp[i] = JB[i].shl(1);
                for (int i = 0; i < 7; ++i) {
                    Dp[i] = H[i].mul_u64(99ULL);
                    N1p[i] = H[i].mul_u64(100ULL) + Fp[i].mul_u64(10ULL);
                    N2p[i] = Jp[i].mul_u64(10ULL);
                }
                for (auto [toff, feas] : {std::pair<int, bool>{1, true}, std::pair<int, bool>{0, false}}) {
                    for (int orient : {1, -1}) {
                        ZInt base_t = t_low + ZInt(toff);
                        ZInt Tq = (orient > 0) ? base_t : (-base_t);
                        std::string nm = "rat_" + std::to_string(p0) + "_" + std::to_string(q0)
                            + "_famB_off" + std::to_string(toff) + "_s" + std::to_string(orient);
                        cases.push_back({"unseen_nonradial_96", nm, Tq, poly_to_compact_binary_rows(Dp, N1p, N2p, Tq), feas});
                    }
                }
            }
        }

        // Family C: Irrational cubic algebraic 4th-order contacts
        struct CubicSpec {
            uint64_t num_t;
            uint64_t den_t;
            std::array<int64_t, 4> c;
        };
        const std::array<CubicSpec, 4> cubics = {{
            {3, 10, {444183656473069103LL, 1371575798565909280LL, -4071572926945687269LL, 2082967055003239712LL}},
            {11, 20, {7307242530114288777LL, 2705228357647093336LL, -4199622325880677250LL, 119123749347614095LL}},
            {7, 10, {-362225894268098502LL, -1184304169846785714LL, 547767242969778133LL, 64389539143285523LL}},
            {17, 20, {1121879048254184947LL, -6861733988406663479LL, 1384922479448600336LL, 573991013667295399LL}}
        }};
        for (const auto& cs : cubics) {
            auto [t_tick, rem] = ZInt::divmod_mag(A.mul_u64(cs.num_t), ZInt::from_u64(cs.den_t));
            (void)rem;
            poly_z::Poly A_cub = {ZInt(cs.c[0]), ZInt(cs.c[1]), ZInt(cs.c[2]), ZInt(cs.c[3])};
            poly_z::Poly A2 = poly_z::mul(A_cub, A_cub);
            ZInt max_c(0);
            for (const auto& v : A_cub) {
                if (v.abs_val() > max_c) max_c = v.abs_val();
            }
            ZInt M_cap = max_c.shl(4);
            poly_z::Poly B_poly = {M_cap, M_cap, M_cap, M_cap};
            poly_z::Poly B2 = poly_z::mul(B_poly, B_poly);
            poly_z::Poly JB = poly_z::mul(A_cub, B_poly);
            for (const auto& [vtag, mult, feas] : {
                std::tuple<std::string, int64_t, bool>{"cub4_v1_feas", +1, true},
                std::tuple<std::string, int64_t, bool>{"cub4_v1_infeas", -1, false},
                std::tuple<std::string, int64_t, bool>{"cub4_v2_feas", +2, true},
                std::tuple<std::string, int64_t, bool>{"cub4_v2_infeas", -2, false}
            }) {
                std::array<ZInt, 7> H{}, Fp{}, Jp{}, Dp{}, N1p{}, N2p{};
                for (size_t i = 0; i < A2.size(); ++i) H[i] = H[i] + A2[i] + A2[i] * ZInt(mult);
                for (size_t i = 0; i < B2.size(); ++i) H[i] = H[i] + B2[i];
                Fp = H;
                for (size_t i = 0; i < A2.size(); ++i) Fp[i] = Fp[i] - A2[i].shl(1);
                for (size_t i = 0; i < JB.size(); ++i) Jp[i] = JB[i].shl(1);
                for (int i = 0; i < 7; ++i) {
                    Dp[i] = H[i].mul_u64(99ULL);
                    N1p[i] = H[i].mul_u64(100ULL) + Fp[i].mul_u64(10ULL);
                    N2p[i] = Jp[i].mul_u64(10ULL);
                }
                for (int orient : {1, -1}) {
                    ZInt Tq = (orient > 0) ? t_tick : (-t_tick);
                    std::string nm = "cub_" + std::to_string(cs.num_t) + "_" + std::to_string(cs.den_t)
                        + "_" + vtag + "_s" + std::to_string(orient);
                    cases.push_back({"unseen_nonradial_96", nm, Tq, poly_to_compact_binary_rows(Dp, N1p, N2p, Tq), feas});
                }
            }
        }
    }

    // 5. Constructive 12,826-Token 7-Bin LLL Same-Cell Obstruction Pair at T = 2^149 (2 cases)
    cases.push_back({"lll_7bin_obstruction_2", "LLL_PLUS_FEASIBLE", A, build_lll_7bin_request_rows(+1), true});
    cases.push_back({"lll_7bin_obstruction_2", "LLL_MINUS_IMPOSSIBLE", A, build_lll_7bin_request_rows(-1), false});

    return cases;
}

inline std::string words_to_hex(const std::array<uint16_t, 64>& w) {
    std::ostringstream oss;
    oss << std::hex << std::setfill('0');
    for (uint16_t x : w) {
        oss << std::setw(4) << x;
    }
    return oss.str();
}

// Self-contained zero-libm verification suite returning canonical JSON summary + per-case digest.
inline std::string run_w142_1r5_c23_verification_suite() {
    LanternV28Atlas atlas;
    LanternV28ExperimentalPoly v28_poly;
    LanternV29FixedCostVerifier v29;

    // 1. Verify Astra Page 3 exact 50-digit decimal constants & 314-bit dyadic settlement / 315-bit split at t = 1!
    const auto& anc1 = atlas.anchors_[3];
    require_invariant(anc1.p.to_dec() == "3719380331305866286216058739108733446369618362050", "Astra p mismatch");
    require_invariant(anc1.q.to_dec() == "1368283557784856088289715768754670004710413315681", "Astra q mismatch");
    require_invariant(anc1.r.to_dec() == "437348504594245859633526280153270150891066129171", "Astra r mismatch");
    require_invariant(anc1.s.to_dec() == "160891523467297141632514216552248655879527569849", "Astra s mismatch");
    for (size_t j = 0; j <= 314; ++j) {
        auto [fl_lo, rem_lo] = ZInt::divmod_mag(anc1.p.shl(j), anc1.q);
        (void)rem_lo;
        ZInt cl_hi = div_ceil(anc1.r.shl(j), anc1.s);
        require_invariant(fl_lo == cl_hi - ZInt(1), "314-bit dyadic settlement check");
    }
    {
        auto [fl_315, rem_315] = ZInt::divmod_mag(anc1.p.shl(315), anc1.q);
        (void)rem_315;
        ZInt cl_315 = div_ceil(anc1.r.shl(315), anc1.s);
        require_invariant(fl_315 == cl_315 - ZInt(2), "315-bit first dyadic split check");
    }

    // 2. Verify 2,048-bit directed Taylor interval enclosure proving 0 < sum_{j=0}^6 a_j e^j < 2^-1275 for LLL 7-bin witness!
    size_t lll_gap_bits = 0;
    {
        constexpr size_t kQBits = 2048;
        ZInt Q = ZInt::pow2(kQBits);
        std::array<ZInt, 7> e_lo{}, e_hi{};
        e_lo[0] = Q;
        e_hi[0] = Q;
        for (uint64_t j = 1; j <= 6; ++j) {
            ZInt term = Q.shl(64);
            ZInt tot = term;
            uint64_t m = 1;
            while (!term.is_zero()) {
                auto [q, r] = ZInt::divmod_mag(term.mul_u64(j), ZInt::from_u64(m));
                (void)r;
                term = std::move(q);
                tot = tot + term;
                ++m;
            }
            ZInt lo = tot.shr_mag(64);
            e_lo[j] = lo;
            e_hi[j] = lo + ZInt(2);
        }
        auto coeffs = lll_7bin_obstruction_coeffs();
        ZInt lo_sum(0), hi_sum(0);
        for (int j = 0; j < 7; ++j) {
            lo_sum = lo_sum + coeffs[j] * (coeffs[j].is_pos() ? e_lo[j] : e_hi[j]);
            hi_sum = hi_sum + coeffs[j] * (coeffs[j].is_pos() ? e_hi[j] : e_lo[j]);
        }
        require_invariant(lo_sum.is_pos() && hi_sum.is_pos(), "LLL 7-bin residual positivity");
        lll_gap_bits = kQBits - hi_sum.bit_length();
        require_invariant(lll_gap_bits >= 1275, "LLL 7-bin residual < 2^-1275");
    }

    // 3. Verify 16 malformed-input negative guard rejections
    int neg_guards_passed = 0;
    auto expect_throw = [&](auto&& fn) {
        bool threw = false;
        try {
            fn();
        } catch (const std::exception&) {
            threw = true;
        }
        require_invariant(threw, "malformed input was not rejected");
        ++neg_guards_passed;
    };
    std::array<uint16_t, 64> ok_v{};
    ok_v[63] = 1U;
    expect_throw([&]() { accumulate_7bin_bank({}); });
    expect_throw([&]() { accumulate_7bin_bank({{-145, 0, ok_v, 1U}}); });
    expect_throw([&]() { accumulate_7bin_bank({{1, 0, ok_v, 1U}}); });
    expect_throw([&]() { accumulate_7bin_bank({{0, -1, ok_v, 1U}}); });
    expect_throw([&]() { accumulate_7bin_bank({{0, 7, ok_v, 1U}}); });
    expect_throw([&]() { accumulate_7bin_bank({{0, 0, ok_v, 0U}}); });
    expect_throw([&]() { accumulate_7bin_bank({{0, 0, ok_v, 65537U}}); });
    expect_throw([&]() { accumulate_7bin_bank({{0, 0, ok_v, 40000U}, {0, 1, ok_v, 25537U}}); });
    for (uint16_t bad_w : {uint16_t(0x3f81U), uint16_t(0x7f80U), uint16_t(0x7fc0U), uint16_t(0xbf81U), uint16_t(0xff80U), uint16_t(0xffffU)}) {
        expect_throw([&, bad_w]() {
            auto bv = ok_v;
            bv[0] = bad_w;
            accumulate_7bin_bank({{0, 0, bv, 1U}});
        });
    }
    SevenBinBank unit_bank = accumulate_7bin_bank({{0, 0, ok_v, 1U}});
    expect_throw([&]() { atlas.evaluate(unit_bank, ZInt::pow2(149) + ZInt(1)); });
    expect_throw([&]() { v29.evaluate(unit_bank, -(ZInt::pow2(149) + ZInt(1))); });
    require_invariant(neg_guards_passed == 16, "16 negative guard controls");

    // 4. Evaluate all 174 deterministic benchmark cases across Atlas, v2.8 Poly, and Carbon v2.9!
    auto cases = build_c23_benchmark_cases();
    struct CohortSummary {
        int n = 0;
        int feas = 0;
        int infeas = 0;
        int atlas_feas = 0;
        int v28poly_feas = 0;
        int v29_feas = 0;
        int v29_cert_infeas = 0;
        size_t max_lane_bits = 0;
    };
    std::map<std::string, CohortSummary> summary;
    std::ostringstream case_lines;

    for (const auto& bc : cases) {
        SevenBinBank bank = accumulate_7bin_bank(bc.rows);
        AuditResult r_at = atlas.evaluate(bank, bc.T);
        AuditResult r_po = v28_poly.evaluate(bank, bc.T);
        AuditResult r_29 = v29.evaluate(bank, bc.T);

        // Zero false accepts across all 3 verifiers
        require_invariant(!r_at.certified_feasible || bc.expected_feasible, "Atlas false accept");
        require_invariant(!r_po.certified_feasible || bc.expected_feasible, "v2.8 Poly false accept");
        require_invariant(!r_29.certified_feasible || bc.expected_feasible, "v2.9 false accept");
        require_invariant(!r_29.certified_infeasible || !bc.expected_feasible, "v2.9 false infeasibility");
        require_invariant(r_29.words == r_po.words, "v2.9 vs v2.8 Poly word proposal parity");

        auto& st = summary[bc.cohort];
        ++st.n;
        if (bc.expected_feasible) {
            ++st.feas;
            if (r_at.certified_feasible) ++st.atlas_feas;
            if (r_po.certified_feasible) ++st.v28poly_feas;
            if (r_29.certified_feasible) ++st.v29_feas;
        } else {
            ++st.infeas;
            if (r_29.certified_infeasible) ++st.v29_cert_infeas;
        }
        st.max_lane_bits = std::max(st.max_lane_bits, r_29.peak_lane_bits);

        case_lines << bc.cohort << "|" << bc.name << "|" << static_cast<int>(r_at.certified_feasible)
                   << "|" << static_cast<int>(r_po.certified_feasible) << ":" << r_po.route
                   << "|" << r_29.verdict << ":" << r_29.route << ":" << r_29.peak_lane_bits
                   << "|" << words_to_hex(r_29.words) << "\n";
    }

    // Verify headline invariants directly in C++23!
    require_invariant(summary["pair_2"].atlas_feas == 1 && summary["pair_2"].v29_feas == 1 && summary["pair_2"].v29_cert_infeas == 1, "pair_2 invariant");
    require_invariant(summary["page8_contact_4"].atlas_feas == 0 && summary["page8_contact_4"].v28poly_feas == 3 && summary["page8_contact_4"].v29_feas == 3 && summary["page8_contact_4"].v29_cert_infeas == 1, "page8_contact_4 invariant");
    require_invariant(summary["curve_72"].atlas_feas == 24 && summary["curve_72"].v28poly_feas == 48 && summary["curve_72"].v29_feas == 48 && summary["curve_72"].v29_cert_infeas == 24, "curve_72 invariant");
    require_invariant(summary["unseen_nonradial_96"].atlas_feas == 0 && summary["unseen_nonradial_96"].v28poly_feas == 0 && summary["unseen_nonradial_96"].v29_feas == 48 && summary["unseen_nonradial_96"].v29_cert_infeas == 48, "unseen_nonradial_96 breakthrough invariant");
    require_invariant(summary["lll_7bin_obstruction_2"].atlas_feas == 0 && summary["lll_7bin_obstruction_2"].v28poly_feas == 0 && summary["lll_7bin_obstruction_2"].v29_feas == 0, "lll_7bin_obstruction_2 hold invariant");

    // Simple FNV-1a 64-bit transcript hash for cross-compiler / MXCSR parity check
    std::string transcript = case_lines.str();
    uint64_t fnv = 14695981039346656037ULL;
    for (unsigned char ch : transcript) {
        fnv ^= static_cast<uint64_t>(ch);
        fnv *= 1099511628211ULL;
    }
    std::ostringstream hex_fnv;
    hex_fnv << std::hex << std::setw(16) << std::setfill('0') << fnv;

    std::ostringstream js;
    js << "{\n"
       << "  \"status\": \"PASS\",\n"
       << "  \"real_v72\": \"HOLD\",\n"
       << "  \"archived_407_quarantined\": true,\n"
       << "  \"campaign_426_paused\": true,\n"
       << "  \"slot_438_reserved\": true,\n"
       << "  \"atlas_rom_bytes\": 8183,\n"
       << "  \"proof_lane_cap_bits\": " << kProofLaneBitCap << ",\n"
       << "  \"dyadic_settled_through_bit\": 314,\n"
       << "  \"dyadic_first_split_bit\": 315,\n"
       << "  \"lll_7bin_residual_neg_log2_bits\": " << lll_gap_bits << ",\n"
       << "  \"negative_guards_passed\": " << neg_guards_passed << ",\n"
       << "  \"total_c23_benchmark_cases\": " << cases.size() << ",\n"
       << "  \"transcript_fnv1a64\": \"" << hex_fnv.str() << "\",\n"
       << "  \"cohorts\": {\n";
    bool first = true;
    for (const auto& [k, v] : summary) {
        if (!first) js << ",\n";
        first = false;
        js << "    \"" << k << "\": {"
           << "\"n\": " << v.n << ", "
           << "\"feas\": " << v.feas << ", "
           << "\"infeas\": " << v.infeas << ", "
           << "\"atlas_feas\": " << v.atlas_feas << ", "
           << "\"v28poly_feas\": " << v.v28poly_feas << ", "
           << "\"v29_feas\": " << v.v29_feas << ", "
           << "\"v29_cert_infeas\": " << v.v29_cert_infeas << ", "
           << "\"max_lane_bits\": " << v.max_lane_bits << "}";
    }
    js << "\n  }\n}\n";
    return js.str();
}

} // namespace qforge_w142_1r5

#endif // QFORGE_W142_1R5_V29_ZERO_LIBM_FIXED_COST_SQUAREFREE_MOBIUS_HORNER_HPP
