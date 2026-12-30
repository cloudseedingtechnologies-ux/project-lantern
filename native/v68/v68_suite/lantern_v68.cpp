// Project Lantern V68 — Native C++17 Zero-GMP Single-Pass Sealer & Fused Reader
// Compiles cleanly under -O0, -O3 -march=haswell, and -O1 -fsanitize=address,undefined
// with -Wall -Wextra -Werror -std=c++17 -ffp-contract=off.
#include "lantern_v68.hpp"
#include <chrono>

extern "C" int rdecode(const uint8_t*, unsigned, uint16_t*);
extern "C" int unpack3(const uint8_t*, unsigned, uint16_t*);

namespace lantern68 {

// ============================================================================
// Exact Stack Mixed-Radix Codec (20 limbs = 1,280 bits, zero GMP, zero heap!)
// Matches V66 packet.py rankbytes() and native.cpp Page::exact() bit-for-bit!
// ============================================================================
struct BigRadix {
    u64 w[20];
    int nlimbs;

    void set_u64(u64 v) {
        w[0] = v;
        nlimbs = (v != 0) ? 1 : 0;
    }

    bool is_zero() const { return nlimbs == 0; }

    void mul_add(u32 base, u32 digit) {
        u64 carry = digit;
        for (int i = 0; i < nlimbs; ++i) {
            U128 cur = U128(w[i]) * base + carry;
            w[i] = u64(cur);
            carry = u64(cur >> 64);
        }
        if (carry) {
            guard(nlimbs < 20);
            w[nlimbs++] = carry;
        }
        while (nlimbs > 0 && w[nlimbs - 1] == 0) --nlimbs;
    }

    u32 div_mod(u32 base) {
        guard(base > 0);
        u64 rem = 0;
        for (int i = nlimbs - 1; i >= 0; --i) {
            U128 cur = (U128(rem) << 64) | w[i];
            w[i] = u64(cur / base);
            rem = u64(cur % base);
        }
        while (nlimbs > 0 && w[nlimbs - 1] == 0) --nlimbs;
        return u32(rem);
    }

    void sub_one() {
        guard(nlimbs > 0);
        for (int i = 0; i < nlimbs; ++i) {
            if (w[i] > 0) { --w[i]; break; }
            w[i] = ~u64(0);
        }
        while (nlimbs > 0 && w[nlimbs - 1] == 0) --nlimbs;
    }

    int bit_length() const {
        if (nlimbs == 0) return 0;
        return (nlimbs - 1) * 64 + bit_length_u64(w[nlimbs - 1]);
    }

    void export_le(u8* dst, unsigned nbytes) const {
        for (unsigned b = 0; b < nbytes; ++b) {
            int limb = int(b >> 3);
            int shift = int((b & 7) << 3);
            dst[b] = (limb < nlimbs) ? u8((w[limb] >> shift) & 0xFFu) : u8(0);
        }
    }

    void import_le(const u8* src, unsigned nbytes) {
        std::memset(w, 0, sizeof(w));
        guard(nbytes <= 20 * 8);
        for (unsigned b = 0; b < nbytes; ++b) {
            w[b >> 3] |= u64(src[b]) << ((b & 7) << 3);
        }
        nlimbs = int((nbytes + 7) >> 3);
        while (nlimbs > 0 && w[nlimbs - 1] == 0) --nlimbs;
    }
};

static inline i64 floor_rshift_i64(i64 x, int s) {
    if (s == 0) return x;
    if (x >= 0) return x >> s;
    i64 mask = (i64(1) << s) - 1;
    return -(((-x) + mask) >> s);
}

static inline i64 floor_div_pos_i64(i64 a, i64 b) {
    // Exact floor(a / b) for b > 0 (matches Python //)
    guard(b > 0);
    i64 q = a / b;
    i64 r = a % b;
    if (r < 0) --q;
    return q;
}

// ============================================================================
// 1. Single-Pass Native C++ V67/V68 Value Sealer (Zero GMP, Zero Double-Seal!)
//    Encodes 4x 436B page headers + 12x 4096B value blocks + compact pair bytes!
//    `v68_mode`:
//      0 -> V67\x00 (0 B, centered spectral)
//      2 -> V67\x02 (6 B, (1,1) maxima)
//      3 -> V67\x03 (24 B, (1,1) 2x2 matrices — exact V67 24B wire contract!)
//      4 -> V67\x04 (216 B or 54 B fallback, all 9 depth pairs)
//      5 -> V68\x05 (24 B hybrid: 12 B 4-bit {(0,0),(0,1),(1,0),(1,1)} maxima + 12 B 8-bit diag_uv)
//      6 -> V68\x06 (36 B: 24 B 8-bit {(0,0),(0,1),(1,0),(1,1)} maxima + 12 B 8-bit diag_uv)
// ============================================================================
static inline void encode_page_v68(
    const u16* v_words, // 128 x 64 BF16 words
    u8* page_hdr,       // 436 bytes
    u8* blk_a,          // 4096 bytes (depth 1 high nibbles)
    u8* blk_b,          // 4096 bytes (depth 2 low nibbles)
    u8* blk_c,          // 4096 bytes (depth 3 mixed-radix exact)
    ScaledMat out_sm[3],
    u64 sealed_caps[3][3],
    unsigned need_R_mask = 7u) // bitmask of depths needing factor64_exact (0..2)
{
    const auto& gt = grid_table();
    i64 x[128][64];
    i64 lo[64], hi[64], col_sum[64];
    u16 lo_w[64], hi_w[64];

    for (int j = 0; j < 64; ++j) {
        i64 v0 = bf_checked(v_words[j]);
        x[0][j] = v0;
        lo[j] = v0; hi[j] = v0;
        lo_w[j] = v_words[j]; hi_w[j] = v_words[j];
        col_sum[j] = v0;
    }
    for (int r = 1; r < 128; ++r) {
        const u16* row = v_words + r * 64;
        for (int j = 0; j < 64; ++j) {
            i64 v = bf_checked(row[j]);
            x[r][j] = v;
            col_sum[j] += v;
            if (v < lo[j]) { lo[j] = v; lo_w[j] = row[j]; }
            if (v > hi[j]) { hi[j] = v; hi_w[j] = row[j]; }
        }
    }

    i64 span[64];
    u64 max_abs_sum = 0;
    for (int j = 0; j < 64; ++j) {
        span[j] = hi[j] - lo[j];
        guard(span[j] >= 0);
        u64 av = (col_sum[j] < 0) ? u64(-col_sum[j]) : u64(col_sum[j]);
        if (av > max_abs_sum) max_abs_sum = av;
    }
    int bl_sum = bit_length_u64(max_abs_sum);
    int shift0 = (bl_sum > 14) ? (bl_sum - 14) : 0;
    guard(shift0 <= 30);

    int16_t mu0[64];
    i64 mu[64];
    i64 half0 = (shift0 > 0) ? (i64(1) << (shift0 - 1)) : 0;
    for (int j = 0; j < 64; ++j) {
        i64 m0 = floor_rshift_i64(col_sum[j] + half0, shift0);
        guard(m0 >= -32768 && m0 < 32768);
        mu0[j] = int16_t(m0);
        mu[j] = m0 * (i64(1) << (8 + shift0));
    }

    // Quantize 8-bit bins q[128][64], pack nibbles a (high) & b (low), and rankbytes c!
    u8 q8[128][64];
    i64 sum_q1[64] = {}, sum_q2[64] = {};
    std::memset(blk_c, 0, PAGE_BYTES);
    unsigned c_ofs = 0;

    for (int r = 0; r < 128; ++r) {
        BigRadix prod; prod.set_u64(1);
        BigRadix acc;  acc.set_u64(0);
        for (int j = 0; j < 64; ++j) {
            i64 w = span[j];
            u8 qv = 0;
            if (w > 0) {
                i64 num = 256LL * (x[r][j] - lo[j]);
                i64 qi = floor_div_pos_i64(num, w);
                if (qi > 255) qi = 255;
                if (qi < 0) qi = 0;
                qv = u8(qi);
            }
            q8[r][j] = qv;
            u8 hi4 = qv >> 4;
            u8 lo4 = qv & 15;
            sum_q1[j] += hi4;
            sum_q2[j] += qv;
            if ((j & 1) == 0) {
                blk_a[r * 32 + (j >> 1)] = u8(hi4 << 4);
                blk_b[r * 32 + (j >> 1)] = u8(lo4 << 4);
            } else {
                blk_a[r * 32 + (j >> 1)] |= hi4;
                blk_b[r * 32 + (j >> 1)] |= lo4;
            }
            // Mixed-radix bin lookup
            i64 L = lo[j] + floor_div_pos_i64(i64(qv) * w + 255, 256);
            i64 U = (qv == 255 || w == 0)
                    ? (hi[j] + 1)
                    : (lo[j] + floor_div_pos_i64(i64(qv + 1) * w + 255, 256));
            auto it_l = std::lower_bound(gt.sorted_grid.begin(), gt.sorted_grid.end(), L);
            auto it_u = std::lower_bound(it_l, gt.sorted_grid.end(), U);
            u32 left_idx = u32(it_l - gt.sorted_grid.begin());
            u32 base_cnt = u32(it_u - it_l);
            guard(base_cnt > 0);
            int rk = gt.word_rank[v_words[r * 64 + j]];
            guard(rk >= int(left_idx) && rk < int(left_idx + base_cnt));
            u32 digit = u32(rk) - left_idx;
            prod.mul_add(base_cnt, 0);
            acc.mul_add(base_cnt, digit);
        }
        unsigned row_sz = 0;
        if (!(prod.nlimbs == 1 && prod.w[0] == 1)) {
            prod.sub_one();
            row_sz = unsigned((prod.bit_length() + 7) >> 3);
        }
        guard(c_ofs + row_sz <= PAGE_BYTES);
        acc.export_le(blk_c + c_ofs, row_sz);
        c_ofs += row_sz;
    }

    // Build exact Q45 residuals for depths 0, 1, 2 ONCE and summarize!
    alignas(32) i64 err[128][64];
    u64 raw_caps[3][3];
    for (int d = 0; d < 3; ++d) {
        for (int r = 0; r < 128; ++r) {
            for (int j = 0; j < 64; ++j) {
                i64 est;
                if (d == 0) {
                    est = mu[j];
                } else if (d == 1) {
                    est = mu[j] + (128LL * i64(q8[r][j] >> 4) - sum_q1[j]) * span[j] * 16LL;
                } else {
                    est = mu[j] + (128LL * i64(q8[r][j]) - sum_q2[j]) * span[j];
                }
                err[r][j] = x[r][j] * 32768LL - est;
            }
        }
        summarize_page_depth(err, out_sm[d], ((need_R_mask >> d) & 1u) != 0);
        raw_caps[d][0] = out_sm[d].sp_cap;
        raw_caps[d][1] = out_sm[d].row_cap;
        raw_caps[d][2] = out_sm[d].leak_cap;
    }

    // Upward-quantize 9 caps into uint32 << shift (shift <= 30)
    u64 max_cap = 0;
    for (int d = 0; d < 3; ++d)
        for (int k = 0; k < 3; ++k)
            if (raw_caps[d][k] > max_cap) max_cap = raw_caps[d][k];
    int bl_cap = bit_length_u64(max_cap);
    int shift = (bl_cap > 32) ? (bl_cap - 32) : 0;
    if (max_cap > (u64(0xFFFFFFFFu) << shift)) ++shift;
    guard(shift <= 30);

    u32 T_caps[3][3];
    for (int d = 0; d < 3; ++d) {
        for (int k = 0; k < 3; ++k) {
            u64 v = (raw_caps[d][k] + ((u64(1) << shift) - 1)) >> shift;
            guard(v <= 0xFFFFFFFFULL);
            T_caps[d][k] = u32(v);
            sealed_caps[d][k] = v << shift;
        }
    }

    // Pack 436-byte page header (exact V66/V67 layout)
    std::memcpy(page_hdr + 0, lo_w, 128);
    std::memcpy(page_hdr + 128, hi_w, 128);
    std::memcpy(page_hdr + 256, mu0, 128);
    page_hdr[384] = u8(shift0);
    page_hdr[385] = u8(shift);
    store_le<u16>(page_hdr + 386, u16(c_ofs));
    store_le<u32>(page_hdr + 388, u32(crc32(0, blk_a, PAGE_BYTES)));
    store_le<u32>(page_hdr + 392, u32(crc32(0, blk_b, PAGE_BYTES)));
    store_le<u32>(page_hdr + 396, u32(crc32(0, blk_c, PAGE_BYTES)));
    for (int d = 0; d < 3; ++d)
        for (int k = 0; k < 3; ++k)
            store_le<u32>(page_hdr + 400 + 4 * (d * 3 + k), T_caps[d][k]);
}

static inline int seal_frame_v68(
    const u8* key_stream, unsigned key_len, unsigned key_mode, // key_mode: 1=rANS(11 blk), 2=palette(12 blk)
    const u16* v_words,   // 512 x 64 BF16 cold values
    int v68_mode,         // 0, 2, 3, 4 (V67), 5 (V68 24B hyb), 6 (V68 36B)
    u8* out_buf, unsigned out_cap)
{
    guard(key_mode == 1 || key_mode == 2);
    unsigned hdr_blks = 10 + key_mode;
    unsigned total_bytes = (hdr_blks + 12) * PAGE_BYTES;
    guard(out_cap >= total_bytes);
    unsigned hdr_end = hdr_blks * PAGE_BYTES - 4;
    guard(1752 + key_len <= hdr_end);
    unsigned free_bytes = hdr_end - (1752 + key_len);

    std::memset(out_buf, 0, hdr_blks * PAGE_BYTES);

    // Only compute factor64_exact R on depths actually needed by `v68_mode`!
    // mode 0 -> none (0); mode 2,3 -> depth 1 only (bit 1 = 2); mode 4,5,6 -> all 3 depths (7)
    unsigned need_R_mask = (v68_mode == 0) ? 0u : ((v68_mode == 2 || v68_mode == 3) ? 2u : 7u);
    ScaledMat sm[4][3];
    u64 caps[4][3][3];
    for (int p = 0; p < 4; ++p) {
        encode_page_v68(
            v_words + p * 128 * 64,
            out_buf + 8 + p * 436,
            out_buf + (hdr_blks + 3 * p + 0) * PAGE_BYTES,
            out_buf + (hdr_blks + 3 * p + 1) * PAGE_BYTES,
            out_buf + (hdr_blks + 3 * p + 2) * PAGE_BYTES,
            sm[p], caps[p], need_R_mask);
    }

    // Copy pre-encoded key stream
    store_le<u32>(out_buf + 4, key_len);
    std::memcpy(out_buf + 1752, key_stream, key_len);

    // Resolve actual wire format code & write compact pair/diag metadata into unused header tail!
    u8* tail_ptr = out_buf + 1752 + key_len;
    unsigned written = 0;
    if (v68_mode <= 4) {
        // Exact V67 wire compatibility (magic "V67" + width in {0,1,2,3,4})
        // Note: key_mode==2 uses magic "P67" so palette-key frames never collide with rANS "V67"!
        int width = 0;
        if (v68_mode == 0) width = 0;
        else if (v68_mode == 2) width = (free_bytes >= 6) ? 2 : 0;
        else if (v68_mode == 3) width = (free_bytes >= 24) ? 3 : ((free_bytes >= 6) ? 2 : 0);
        else if (v68_mode == 4) width = (free_bytes >= 216) ? 4 : ((free_bytes >= 54) ? 1 : 0);
        out_buf[0] = (key_mode == 1) ? 'V' : 'P';
        out_buf[1] = '6'; out_buf[2] = '7'; out_buf[3] = u8(width);
        if (width == 2 || width == 3) {
            for (int a = 0; a < 6; ++a) {
                int i = PAIR_I[a], j = PAIR_J[a];
                auto pr = coeff64_pair(sm[i][1], sm[j][1], caps[i][1][0], caps[i][1][1], caps[j][1][0], caps[j][1][1]);
                if (width == 3) {
                    for (int k = 0; k < 4; ++k) tail_ptr[written++] = pr[k];
                } else {
                    tail_ptr[written++] = std::max({pr[0], pr[1], pr[2], pr[3]});
                }
            }
        } else if (width == 1 || width == 4) {
            for (int a = 0; a < 6; ++a) {
                int i = PAIR_I[a], j = PAIR_J[a];
                for (int l = 0; l < 3; ++l) {
                    for (int r = 0; r < 3; ++r) {
                        auto pr = coeff64_pair(sm[i][l], sm[j][r], caps[i][l][0], caps[i][l][1], caps[j][r][0], caps[j][r][1]);
                        if (width == 4) {
                            for (int k = 0; k < 4; ++k) tail_ptr[written++] = pr[k];
                        } else {
                            tail_ptr[written++] = std::max({pr[0], pr[1], pr[2], pr[3]});
                        }
                    }
                }
            }
        }
    } else if (v68_mode == 5 || v68_mode == 6) {
        // V68 wire format: magic "V68" (rANS) or "P68" (palette) + code (5=24B hyb, 6=36B)
        int code = (v68_mode == 6 && free_bytes >= 36) ? 6 : ((free_bytes >= 24) ? 5 : 0);
        out_buf[0] = (key_mode == 1) ? 'V' : 'P';
        out_buf[1] = '6'; out_buf[2] = '8'; out_buf[3] = u8(code);
        if (code == 5 || code == 6) {
            // 1. Cross-page scalar maxima over {(0,0),(0,1),(1,0),(1,1)} for all 6 pairs (24 scalars)
            u8 cross24[24];
            int idx = 0;
            for (int a = 0; a < 6; ++a) {
                int i = PAIR_I[a], j = PAIR_J[a];
                for (int l = 0; l < 2; ++l) {
                    for (int r = 0; r < 2; ++r) {
                        auto pr = coeff64_pair(sm[i][l], sm[j][r], caps[i][l][0], caps[i][l][1], caps[j][r][0], caps[j][r][1]);
                        cross24[idx++] = std::max({pr[0], pr[1], pr[2], pr[3]});
                    }
                }
            }
            if (code == 5) {
                // Pack 24 scalars as 4-bit upward-rounded nibbles in units of 1/15 -> 12 bytes!
                for (int b = 0; b < 12; ++b) {
                    u8 n0 = u8(std::min<int>(15, (int(cross24[2 * b]) * 15 + 254) / 255));
                    u8 n1 = u8(std::min<int>(15, (int(cross24[2 * b + 1]) * 15 + 254) / 255));
                    tail_ptr[written++] = u8((n0 << 4) | n1);
                }
            } else {
                for (int b = 0; b < 24; ++b) tail_ptr[written++] = cross24[b];
            }
            // 2. Within-page diagonal u-v cosine for 4 pages x 3 depths = 12 bytes!
            for (int p = 0; p < 4; ++p) {
                for (int d = 0; d < 3; ++d) {
                    tail_ptr[written++] = diag_uv_exact(sm[p][d], caps[p][d][0], caps[p][d][1]);
                }
            }
        }
    } else {
        guard(false);
    }

    guard(written <= free_bytes);
    store_le<u32>(out_buf + hdr_end, u32(crc32(0, out_buf, hdr_end)));
    return int(total_bytes);
}

// ============================================================================
// 2. Fast Zero-GMP Native Fused V66/V67/V68 Reader
//    - Pre-decoded BF16 keys ONCE across all g GQA heads!
//    - Algebraic-fused Depth-1 & Depth-2 uint64 AVX2 accumulation (128x fewer I128 muls!)
//    - Zero-GMP exact UInt256/UInt512 accept()!
//    - Full support for PLAN_ORIG (0), PLAN_STAGED (1), PLAN_REQ_AWARE (2)!
//    - Prefetch-aware norm refresh when streaming striped blocks!
// ============================================================================
struct PageReader {
    i64 lo[64], span[64], mean[64];
    u64 c[4][3] = {};
    const u8* b = nullptr;
    const u8* header = nullptr;
    unsigned len = 0;
    unsigned seen = 0;

    void init(const u8* h, const u8* data) {
        b = data; header = h;
        guard(h[384] <= 30 && h[385] <= 30);
        len = load_le<u16>(h + 386);
        guard(len <= PAGE_BYTES);
        for (int j = 0; j < 64; ++j) {
            lo[j] = bf_checked(load_le<u16>(h + j * 2));
            span[j] = bf_checked(load_le<u16>(h + 128 + j * 2)) - lo[j];
            guard(span[j] >= 0);
            mean[j] = i64(load_le<int16_t>(h + 256 + j * 2)) * (i64(1) << (8 + h[384]));
        }
        for (int i = 0; i < 9; ++i)
            c[i / 3][i % 3] = u64(load_le<u32>(h + 400 + 4 * i)) << h[385];
        c[3][0] = c[3][1] = c[3][2] = 0;
        seen = 0;
    }

    void verify(unsigned s) {
        guard(s >= seen && s <= 3);
        for (; seen < s; ++seen)
            guard(crc32(0, b + PAGE_BYTES * seen, PAGE_BYTES) == load_le<u32>(header + 388 + 4 * seen));
    }

    // Algebraic-fused accumulation for Depth 1 (4-bit) and Depth 2 (8-bit):
    //   sum_r w[r] * (mean[j] + (128*q[r,j] - sum_q[j])*span[j]*mult)
    // Computes uint64 acc[g][64] = sum_r w[h, r] * q[r, j] directly (fits in u64 < 2^63!),
    // eliminating the 64 KiB data[8192] buffer and cutting 8,192 I128 muls down to 64!
    void accumulate_fused(unsigned depth, const u64* w_heads[3], const u64 sums_h[3], unsigned g, std::array<I128, 64> out_v[3]) const {
        if (depth == 0) {
            for (unsigned h = 0; h < g; ++h)
                for (int j = 0; j < 64; ++j)
                    out_v[h][j] += I128(sums_h[h]) * mean[j];
            return;
        }
        if (depth == 1 || depth == 2) {
            u64 sum_q[64] = {};
            alignas(32) u64 acc[3][64] = {};
            const u8* p0 = b;
            const u8* p1 = b + PAGE_BYTES;
            for (int r = 0; r < 128; ++r) {
                alignas(32) u32 qrow[64];
                const u8* row0 = p0 + r * 32;
                if (depth == 1) {
                    for (int jb = 0; jb < 32; ++jb) {
                        u8 byte = row0[jb];
                        u32 q0 = byte >> 4, q1 = byte & 15u;
                        qrow[2 * jb] = q0; qrow[2 * jb + 1] = q1;
                        sum_q[2 * jb] += q0; sum_q[2 * jb + 1] += q1;
                    }
                } else {
                    const u8* row1 = p1 + r * 32;
                    for (int jb = 0; jb < 32; ++jb) {
                        u8 b0 = row0[jb], b1 = row1[jb];
                        u32 q0 = ((b0 >> 4) << 4) | (b1 >> 4);
                        u32 q1 = ((b0 & 15u) << 4) | (b1 & 15u);
                        qrow[2 * jb] = q0; qrow[2 * jb + 1] = q1;
                        sum_q[2 * jb] += q0; sum_q[2 * jb + 1] += q1;
                    }
                }
                // AVX2 exact u64 accumulation: w_r <= 2^48 -> split into w_lo (32b) and w_hi (16b)
                // qrow[j] <= 255 -> w_r * qrow[j] = (w_lo * q) + ((w_hi * q) << 32) using _mm256_mul_epu32!
                for (unsigned h = 0; h < g; ++h) {
                    u64 wr = w_heads[h][r];
                    if (wr == 0) continue;
                    __m256i vw_lo = _mm256_set1_epi64x(i64(wr & 0xFFFFFFFFULL));
                    __m256i vw_hi = _mm256_set1_epi64x(i64(wr >> 32));
                    u64* dst = acc[h];
                    for (int j = 0; j < 64; j += 4) {
                        // Load 4x u32 qrow[j..j+3] zero-extended to 4x u64
                        __m128i q4 = _mm_loadu_si128(reinterpret_cast<const __m128i*>(qrow + j));
                        __m256i vq = _mm256_cvtepu32_epi64(q4);
                        __m256i p_lo = _mm256_mul_epu32(vw_lo, vq);
                        __m256i p_hi = _mm256_slli_epi64(_mm256_mul_epu32(vw_hi, vq), 32);
                        __m256i cur = _mm256_load_si256(reinterpret_cast<const __m256i*>(dst + j));
                        cur = _mm256_add_epi64(cur, _mm256_add_epi64(p_lo, p_hi));
                        _mm256_store_si256(reinterpret_cast<__m256i*>(dst + j), cur);
                    }
                }
            }
            const I128 mult = (depth == 1) ? 16 : 1;
            for (unsigned h = 0; h < g; ++h) {
                for (int j = 0; j < 64; ++j) {
                    I128 delta = I128(128) * I128(acc[h][j]) - I128(sums_h[h]) * I128(sum_q[j]);
                    out_v[h][j] += I128(sums_h[h]) * mean[j] + delta * I128(span[j]) * mult;
                }
            }
            return;
        }
        // Depth == 3: exact lossless mixed-radix decode (zero GMP!)
        const auto& gt = grid_table();
        const u8* ptr = b + 2 * PAGE_BYTES;
        unsigned ofs = 0;
        for (int r = 0; r < 128; ++r) {
            u32 left[64], base[64];
            BigRadix prod; prod.set_u64(1);
            for (int j = 0; j < 64; ++j) {
                int idx = 32 * r + (j >> 1);
                unsigned sh = (j & 1) ? 0u : 4u;
                u32 code = (((b[idx] >> sh) & 15u) << 4) | ((b[idx + PAGE_BYTES] >> sh) & 15u);
                guard(span[j] != 0 || code == 0);
                i64 low_v = lo[j] + floor_div_pos_i64(span[j] * i64(code) + 255, 256);
                i64 hi_v = (code == 255 || span[j] == 0)
                           ? (lo[j] + span[j] + 1)
                           : (lo[j] + floor_div_pos_i64(span[j] * i64(code + 1) + 255, 256));
                auto it = std::lower_bound(gt.sorted_grid.begin(), gt.sorted_grid.end(), low_v);
                left[j] = u32(it - gt.sorted_grid.begin());
                base[j] = u32(std::lower_bound(it, gt.sorted_grid.end(), hi_v) - it);
                guard(base[j] > 0);
                prod.mul_add(base[j], 0);
            }
            unsigned nbytes = 0;
            if (!(prod.nlimbs == 1 && prod.w[0] == 1)) {
                prod.sub_one();
                nbytes = unsigned((prod.bit_length() + 7) >> 3);
            }
            guard(ofs + nbytes <= len);
            BigRadix acc;
            acc.import_le(ptr + ofs, nbytes);
            ofs += nbytes;
            i64 row_val[64];
            for (int j = 63; j >= 0; --j) {
                u32 off = acc.div_mod(base[j]);
                row_val[j] = gt.sorted_grid[left[j] + off] * 32768LL;
            }
            guard(acc.is_zero());
            for (unsigned h = 0; h < g; ++h) {
                I128 wr = I128(w_heads[h][r]);
                for (int j = 0; j < 64; ++j) out_v[h][j] += wr * row_val[j];
            }
        }
        guard(ofs == len);
    }
};

// Precomputed 256-state ordering sorted by total block count sum(s) (matches V66/V67 states order!)
struct StateOrder {
    u8 s[256][4];
    u8 sum[256];
    u8 rev_idx[4][4][4][4];

    StateOrder() {
        int idx = 0;
        for (int tot = 0; tot <= 12; ++tot) {
            for (int a = 0; a < 4; ++a)
                for (int b = 0; b < 4; ++b)
                    for (int c = 0; c < 4; ++c) {
                        int d = tot - a - b - c;
                        if (d < 0 || d >= 4) continue;
                        s[idx][0] = u8(a); s[idx][1] = u8(b);
                        s[idx][2] = u8(c); s[idx][3] = u8(d);
                        sum[idx] = u8(tot);
                        rev_idx[a][b][c][d] = u8(idx);
                        ++idx;
                    }
        }
    }
};

static inline const StateOrder& state_order() {
    static const StateOrder so;
    return so;
}

// V66 legacy charge() for L66 compatibility
static inline U128 charge_v66(const u64 src[128], const PageReader& p, int depth) {
    u64 sp = p.c[depth][0], R = p.c[depth][1], leak = p.c[depth][2];
    if (!sp && !R && !leak) return 0;
    u64 w[128];
    std::memcpy(w, src, sizeof(w));
    std::sort(w, w + 128);
    u64 sum = 0, ab = 0;
    U128 ss = 0;
    for (u64 v : w) {
        sum += v; ss += U128(v) * v;
        ab += (v > w[64]) ? (v - w[64]) : (w[64] - v);
    }
    U128 best = U128(ab) * R + U128(w[64]) * leak;
    u64 t = sum; unsigned last = 0;
    for (unsigned n : {0u, 1u, 2u, 4u, 8u, 16u, 32u, 64u}) {
        for (unsigned i = last; i < n; ++i) {
            u64 v = w[127 - i];
            ss -= U128(v) * v; t -= v;
        }
        last = n;
        u64 a = w[127 - n], s = t + n * a;
        u64 d = ceil_isqrt_u128((U128(128) * (ss + U128(n) * a * a) - U128(s) * s) * 128);
        U128 cand = (U128(d) * sp + U128(s) * leak + 127) / 128 + U128(sum - s) * R;
        if (cand < best) best = cand;
    }
    return best;
}

struct CrossMeta {
    bool is_v66 = false;
    bool has_cross = false;
    bool has_diag = false;
    u8 links[6][4][4][2][2]; // default 255
    u8 diag_uv[4][4];        // default 255

    void set_defaults() {
        std::memset(links, 255, sizeof(links));
        std::memset(diag_uv, 255, sizeof(diag_uv));
        is_v66 = false; has_cross = false; has_diag = false;
    }
};

struct HeadState {
    u64 low = 0, high = 0;
    u64 w[512];
    u64 sums[4] = {};
    U128 gap = 0;
    std::array<I128, 64> hot{};
    std::array<I128, 64> v{};
    SplitCost sp[4][4];
    // Fast float planning table E_flt[256] + exact integer evaluation on demand (zero wasted UInt256 sqrts!)
    double E_flt[256];
    U128 E_exact_v66[256];
    bool use_exact_quad = false;
    UInt256 diag_sq[4][4];
    UInt256 pair_sq[6][4][4];

    U128 exact_bound(int idx) const {
        if (!use_exact_quad) return E_exact_v66[idx];
        const auto& so = state_order();
        u8 d0 = so.s[idx][0], d1 = so.s[idx][1], d2 = so.s[idx][2], d3 = so.s[idx][3];
        UInt256 sq = UInt256::add_checked(
            UInt256::add_checked(diag_sq[0][d0], diag_sq[1][d1]),
            UInt256::add_checked(diag_sq[2][d2], diag_sq[3][d3]));
        sq = UInt256::add_checked(sq, pair_sq[0][d0][d1]);
        sq = UInt256::add_checked(sq, pair_sq[1][d0][d2]);
        sq = UInt256::add_checked(sq, pair_sq[2][d0][d3]);
        sq = UInt256::add_checked(sq, pair_sq[3][d1][d2]);
        sq = UInt256::add_checked(sq, pair_sq[4][d1][d3]);
        sq = UInt256::add_checked(sq, pair_sq[5][d2][d3]);
        U128 cap = UInt256::ceil_sqrt(UInt256::ceildiv_u64(sq, 255ULL));
        cap += sp[0][d0].J + sp[1][d1].J + sp[2][d2].J + sp[3][d3].J + gap;
        return cap;
    }

    void compute_bounds_table(const PageReader p[4], const CrossMeta& cm) {
        const auto& so = state_order();
        use_exact_quad = false;
        if (cm.is_v66) {
            U128 Ec[4][4];
            for (int j = 0; j < 4; ++j)
                for (int l = 0; l < 4; ++l)
                    Ec[j][l] = charge_v66(w + j * 128, p[j], l);
            for (int idx = 0; idx < 256; ++idx) {
                U128 v_e = gap + Ec[0][so.s[idx][0]] + Ec[1][so.s[idx][1]]
                               + Ec[2][so.s[idx][2]] + Ec[3][so.s[idx][3]];
                E_exact_v66[idx] = v_e;
                E_flt[idx] = double(v_e);
            }
            return;
        }
        for (int j = 0; j < 4; ++j)
            for (int l = 0; l < 4; ++l)
                sp[j][l] = split_v68(w + j * 128, p[j].c[l][0], p[j].c[l][1], p[j].c[l][2]);

        if (!cm.has_cross && !cm.has_diag) {
            for (int idx = 0; idx < 256; ++idx) {
                U128 tot = gap;
                for (int j = 0; j < 4; ++j) {
                    const auto& c = sp[j][so.s[idx][j]];
                    tot += c.A + c.B + c.J;
                }
                E_exact_v66[idx] = tot;
                E_flt[idx] = double(tot);
            }
            return;
        }
        use_exact_quad = true;
        double d_flt[4][4];
        double p_flt[6][4][4];
        for (int j = 0; j < 4; ++j) {
            for (int l = 0; l < 4; ++l) {
                U128 A = sp[j][l].A, B = sp[j][l].B;
                u64 d_uv = cm.has_diag ? u64(cm.diag_uv[j][l]) : 255ULL;
                UInt256 aa = UInt256::mul_u64_checked(UInt256::mul_u128_u128(A, A), 255ULL);
                UInt256 bb = UInt256::mul_u64_checked(UInt256::mul_u128_u128(B, B), 255ULL);
                UInt256 ab = UInt256::mul_u64_checked(UInt256::mul_u128_u128(A, B), 2ULL * d_uv);
                diag_sq[j][l] = UInt256::add_checked(UInt256::add_checked(aa, bb), ab);
                double Af = double(A), Bf = double(B);
                d_flt[j][l] = (Af * Af + Bf * Bf) * 255.0 + 2.0 * double(d_uv) * Af * Bf;
            }
        }
        for (int a = 0; a < 6; ++a) {
            int j = PAIR_I[a], k = PAIR_J[a];
            for (int l = 0; l < 4; ++l) {
                U128 Aj = sp[j][l].A, Bj = sp[j][l].B;
                double Ajf = double(Aj), Bjf = double(Bj);
                for (int r = 0; r < 4; ++r) {
                    U128 Ak = sp[k][r].A, Bk = sp[k][r].B;
                    double Akf = double(Ak), Bkf = double(Bk);
                    const auto& L = cm.links[a][l][r];
                    UInt256 s = UInt256::zero();
                    if (Aj && Ak && L[0][0]) s = UInt256::add_checked(s, UInt256::mul_u64_checked(UInt256::mul_u128_u128(Aj, Ak), 2ULL * L[0][0]));
                    if (Aj && Bk && L[0][1]) s = UInt256::add_checked(s, UInt256::mul_u64_checked(UInt256::mul_u128_u128(Aj, Bk), 2ULL * L[0][1]));
                    if (Bj && Ak && L[1][0]) s = UInt256::add_checked(s, UInt256::mul_u64_checked(UInt256::mul_u128_u128(Bj, Ak), 2ULL * L[1][0]));
                    if (Bj && Bk && L[1][1]) s = UInt256::add_checked(s, UInt256::mul_u64_checked(UInt256::mul_u128_u128(Bj, Bk), 2ULL * L[1][1]));
                    pair_sq[a][l][r] = s;
                    p_flt[a][l][r] = 2.0 * (double(L[0][0]) * Ajf * Akf + double(L[0][1]) * Ajf * Bkf
                                          + double(L[1][0]) * Bjf * Akf + double(L[1][1]) * Bjf * Bkf);
                }
            }
        }
        double gap_f = double(gap);
        for (int idx = 0; idx < 256; ++idx) {
            u8 d0 = so.s[idx][0], d1 = so.s[idx][1], d2 = so.s[idx][2], d3 = so.s[idx][3];
            double sq = d_flt[0][d0] + d_flt[1][d1] + d_flt[2][d2] + d_flt[3][d3]
                      + p_flt[0][d0][d1] + p_flt[1][d0][d2] + p_flt[2][d0][d3]
                      + p_flt[3][d1][d2] + p_flt[4][d1][d3] + p_flt[5][d2][d3];
            E_flt[idx] = std::sqrt(sq / 255.0) + double(sp[0][d0].J) + double(sp[1][d1].J)
                       + double(sp[2][d2].J) + double(sp[3][d3].J) + gap_f;
        }
    }

    // Zero-GMP exact integer Q45 acceptance test (exact UInt256 / UInt512)!
    // Matches v67.py q45() & native.cpp accept() with zero heap allocations!
    bool accept_q45(unsigned t_pct, U128 cost, i64* out, bool adjust) const {
        // Reduce t_pct / 100
        u64 tn = t_pct, td = 100;
        u64 g_val = std::__gcd(tn, td);
        tn /= g_val; td /= g_val;
        u64 b = td * td;
        u64 n2_t = tn * tn;
        u64 a = b - n2_t;

        U128 z2 = 0;
        I128 mul = adjust ? I128(2 * a) : I128(2);
        I128 den = adjust ? I128(td) * (I128(td + tn) * I128(low) + I128(td - tn) * I128(high))
                          : (I128(low) + I128(high));
        guard(den > 0);
        I128 half_den = den / 2;
        for (int j = 0; j < 64; ++j) {
            // Exact floor((v[j]*mul + den//2) / den) matching Python //
            I128 num = v[j] * mul + half_den;
            I128 chosen = num / den;
            if ((num % den) < 0) --chosen;
            guard(chosen > -(I128(1) << 53) && chosen < (I128(1) << 53));
            out[j] = i64(chosen);
            u64 az = (out[j] < 0) ? u64(-out[j]) : u64(out[j]);
            z2 += U128(az) * U128(az);
        }
        if (z2 == 0) return false;

        // Y = (a * cost)^2 (UInt256)
        UInt256 aE = UInt256::mul_u64_checked(UInt256::from_u128(cost), a);
        guard(aE.w[2] == 0 && aE.w[3] == 0);
        U128 aE128 = (U128(aE.w[1]) << 64) | aE.w[0];
        UInt256 Y = UInt256::mul_u128_u128(aE128, aE128);

        u64 Ds[2] = {low, high};
        for (u64 D : Ds) {
            UInt256 X = UInt256::zero();
            for (int j = 0; j < 64; ++j) {
                // e = a * v[j] - b * D * out[j]
                Int256 t1 = Int256::from_i128(v[j]);
                t1.mag = UInt256::mul_u64_checked(t1.mag, a);
                I128 d_out = I128(D) * I128(out[j]);
                Int256 t2 = Int256::from_i128(d_out);
                t2.mag = UInt256::mul_u64_checked(t2.mag, b);
                Int256 diff = Int256::sub(t1, t2);
                if (diff.mag.w[2] != 0 || diff.mag.w[3] != 0) return false; // way too big to pass!
                U128 e128 = (U128(diff.mag.w[1]) << 64) | diff.mag.w[0];
                X = UInt256::add_checked(X, UInt256::mul_u128_u128(e128, e128));
            }
            // LHS_sq = n2_t * b * D^2 * z2
            UInt256 lhs = UInt256::mul_u128_u128(U128(D) * U128(D), z2);
            lhs = UInt256::mul_u64_checked(lhs, n2_t * b);
            UInt256 XY_sum = UInt256::add_checked(X, Y);
            UInt256 H{};
            if (!UInt256::sub_if_ge(lhs, XY_sum, H)) return false;
            // Check H^2 >= 4 * X * Y in exact UInt512!
            UInt512 HH = UInt512::mul_256(H, H);
            UInt512 XY4 = UInt512::mul_256(UInt256::mul_u64_checked(X, 4ULL), Y);
            if (!(HH >= XY4)) return false;
        }
        return true;
    }
};

// Fast pre-decoded key initialization shared across ALL g GQA heads!
static inline void init_heads_shared(
    unsigned n_hot, const u16* hk, const u16* hv, const u16* cold_k,
    const i64* q_all, unsigned g, const PageReader p[4], const CrossMeta& cm,
    HeadState heads[3])
{
    const unsigned N = n_hot + 512;
    alignas(32) i64 k_dec[576][64];
    alignas(32) i64 hv_dec[64][64];
    const auto& lut = bf_lut();
    for (unsigned i = 0; i < n_hot; ++i) {
        const u16* rk = hk + i * 64;
        const u16* rv = hv + i * 64;
        for (int j = 0; j < 64; ++j) {
            guard(lut.valid[rk[j]] && lut.valid[rv[j]]);
            k_dec[i][j] = lut.val[rk[j]];
            guard(lut.valid[rv[j]]);
            hv_dec[i][j] = lut.val[rv[j]] * 32768LL;
        }
    }
    for (unsigned i = 0; i < 512; ++i) {
        const u16* rk = cold_k + i * 64;
        for (int j = 0; j < 64; ++j) {
            guard(lut.valid[rk[j]]);
            k_dec[n_hot + i][j] = lut.val[rk[j]];
        }
    }

    for (unsigned h = 0; h < g; ++h) {
        const i64* q = q_all + h * 64;
        for (int j = 0; j < 64; ++j) guard(q[j] > -i64(S_SCALE) && q[j] < i64(S_SCALE));
    }

    I128 z[3][576];
    I128 mx[3];
    for (unsigned h = 0; h < g; ++h) mx[h] = -(I128(1) << 120);

    // Single pass over k_dec[N][64] serving ALL g heads (3x fewer memory loads!)
    for (unsigned i = 0; i < N; ++i) {
        const i64* kr = k_dec[i];
        for (unsigned h = 0; h < g; ++h) {
            const i64* q = q_all + h * 64;
            I128 s0 = 0, s1 = 0, s2 = 0, s3 = 0;
            for (int j = 0; j < 64; j += 4) {
                s0 += I128(kr[j + 0]) * q[j + 0];
                s1 += I128(kr[j + 1]) * q[j + 1];
                s2 += I128(kr[j + 2]) * q[j + 2];
                s3 += I128(kr[j + 3]) * q[j + 3];
            }
            I128 tot = (s0 + s1) + (s2 + s3);
            z[h][i] = tot;
            if (tot > mx[h]) mx[h] = tot;
        }
    }

    for (unsigned h = 0; h < g; ++h) {
        auto& hd = heads[h];
        hd.low = 0; hd.high = 0;
        hd.sums[0] = hd.sums[1] = hd.sums[2] = hd.sums[3] = 0;
        hd.hot.fill(0);
        for (unsigned i = 0; i < N; ++i) {
            auto ep = exp68(U128(mx[h] - z[h][i]));
            u64 b = ep.l;
            hd.low += b;
            hd.high += ep.h;
            if (i < n_hot) {
                if (b) {
                    const i64* hvr = hv_dec[i];
                    for (int j = 0; j < 64; ++j) hd.hot[j] += I128(b) * hvr[j];
                }
            } else {
                unsigned ci = i - n_hot;
                hd.w[ci] = b;
                hd.sums[ci >> 7] += b;
            }
        }
        guard(hd.low > 0 && hd.high >= hd.low);
        hd.gap = U128(hd.high - hd.low) * 256ULL * S_SCALE;
        hd.v = hd.hot;
        for (int pg = 0; pg < 4; ++pg)
            for (int j = 0; j < 64; ++j)
                hd.v[j] += I128(hd.sums[pg]) * p[pg].mean[j];
        hd.compute_bounds_table(p, cm);
    }
}

// Planner: supports PLAN_ORIG (0), PLAN_STAGED (1), PLAN_REQ_AWARE (2)
static inline int pick_state_v68(
    const HeadState heads[3], unsigned g, unsigned t_pct,
    const u8 cur[4], double alpha, int plan_mode, int pf)
{
    const auto& so = state_order();
    double limits[3];
    for (unsigned h = 0; h < g; ++h) {
        double r2 = 0.0;
        for (I128 x : heads[h].v) { double d = double(x); r2 += d * d; }
        limits[h] = std::sqrt(r2) * double(t_pct) * 0.01 * alpha;
    }
    int best_idx = 255;
    int best_sum = 13;
    double best_score = -1e30;
    for (int idx = 0; idx < 256; ++idx) {
        if (plan_mode == 0 && so.sum[idx] >= best_sum) break;
        if (plan_mode > 0 && so.sum[idx] > best_sum) break;
        bool ok = true;
        for (int k = 0; k < 4; ++k) if (so.s[idx][k] < cur[k]) { ok = false; break; }
        if (!ok) continue;
        double min_slack = 1e30;
        for (unsigned h = 0; h < g; ++h) {
            double e = heads[h].E_flt[idx];
            if (e > limits[h]) { ok = false; break; }
            double sl = (limits[h] > 0.0) ? ((limits[h] - e) / limits[h]) : 0.0;
            if (sl < min_slack) min_slack = sl;
        }
        if (!ok) continue;
        if (plan_mode == 0) {
            return idx; // exact V66/V67 first-match behavior
        }
        // Max-margin tie-breaking (+ request-aware tie-break in PLAN_REQ_AWARE!)
        double sc = min_slack;
        if (plan_mode == 2) {
            if (pf < 0) {
                // Page-major: prefer fewer newly touched pages (fewer pread calls!) among equal-block ties
                int new_pages = 0;
                for (int k = 0; k < 4; ++k) if (so.s[idx][k] > cur[k]) ++new_pages;
                sc -= 0.15 * double(new_pages);
            } else {
                // Striped: prefer smaller maximum striped prefix index (fewer extra striped blocks!)
                unsigned max_pos = 0;
                for (int k = 0; k < 4; ++k) if (so.s[idx][k]) max_pos = std::max(max_pos, 4u * so.s[idx][k] - unsigned(k));
                sc -= 0.02 * double(max_pos);
            }
        }
        if (so.sum[idx] < best_sum || sc > best_score) {
            best_sum = so.sum[idx];
            best_score = sc;
            best_idx = idx;
        }
    }
    return best_idx;
}

static inline int run_v68(
    const u8* buf, unsigned bytes,
    const u16* hk, const u16* hv, unsigned n_hot,
    const i64* q, unsigned g, unsigned t_pct,
    int plan_mode, // 0=orig, 1=staged, 2=req_aware
    i64* out, u32* report,
    int fd = -1, long offset = 0, int pf = -1)
{
    guard(n_hot <= 64 && g >= 1 && g <= 3 && t_pct > 0 && t_pct < 100);
    // Peek first 4 bytes to determine key_mode (11-blk rANS vs 12-blk palette) and wire version!
    unsigned hdr_blks = 0;
    unsigned key_mode = 0;

    // Optional striped plane-major file reader (matches V66 stream66 + prefetch-aware refresh!)
    unsigned filled = 0, calls = 0;
    u8* wbuf = const_cast<u8*>(buf);
    if (fd >= 0 && pf < 0) {
        // Read initial 11 blocks first; if palette magic ('P' or L66\x02), read 12th block!
        guard(pread(fd, wbuf, 11 * PAGE_BYTES, offset) == ssize_t(11 * PAGE_BYTES));
        calls = 1;
        bool is_pal = (wbuf[0] == 'P') || (std::memcmp(wbuf, "L66", 3) == 0 && wbuf[3] == 2);
        key_mode = is_pal ? 2 : 1;
        hdr_blks = 10 + key_mode;
        if (hdr_blks == 12) {
            guard(pread(fd, wbuf + 11 * PAGE_BYTES, PAGE_BYTES, offset + 11 * PAGE_BYTES) == ssize_t(PAGE_BYTES));
            ++calls;
        }
    } else if (fd >= 0 && pf >= 0) {
        // Probe header size from byte 0..3 using bytes arg: 23*4096 -> rANS (11), 24*4096 -> palette (12)
        guard(bytes == 23 * PAGE_BYTES || bytes == 24 * PAGE_BYTES);
        hdr_blks = (bytes == 24 * PAGE_BYTES) ? 12 : 11;
        key_mode = hdr_blks - 10;
    } else {
        guard(bytes == 23 * PAGE_BYTES || bytes == 24 * PAGE_BYTES);
        hdr_blks = (bytes == 24 * PAGE_BYTES) ? 12 : 11;
        key_mode = hdr_blks - 10;
    }
    guard(bytes == (hdr_blks + 12) * PAGE_BYTES);

    auto fill_striped = [&](unsigned target) {
        guard(fd >= 0 && target <= 12 && pf >= 0);
        if (calls && target <= filled) return;
        alignas(4096) u8 tmp[24 * PAGE_BYTES];
        unsigned start = calls ? (hdr_blks + filled) : 0;
        unsigned len_b = (hdr_blks + target - start) * PAGE_BYTES;
        guard(pread(fd, tmp, len_b, offset + long(start) * PAGE_BYTES) == ssize_t(len_b));
        if (!calls) std::memcpy(wbuf, tmp, hdr_blks * PAGE_BYTES);
        for (unsigned j = filled; j < target; ++j) {
            unsigned loc = 3 * (3 - (j % 4)) + (j / 4);
            std::memcpy(wbuf + PAGE_BYTES * (hdr_blks + loc),
                        tmp + PAGE_BYTES * (hdr_blks + j - start), PAGE_BYTES);
        }
        ++calls;
        filled = target;
    };
    if (fd >= 0 && pf >= 0) fill_striped(unsigned(pf));

    // Verify header CRC32 and parse magic + cross-page metadata!
    unsigned hdr_end = hdr_blks * PAGE_BYTES - 4;
    guard(crc32(0, buf, hdr_end) == load_le<u32>(buf + hdr_end));
    unsigned key_len = load_le<u32>(buf + 4);
    guard(1752 + key_len <= hdr_end);

    CrossMeta cm;
    cm.set_defaults();
    if (std::memcmp(buf, "L66", 3) == 0) {
        guard(buf[3] == key_mode);
        for (unsigned i = 1752 + key_len; i < hdr_end; ++i) guard(buf[i] == 0);
        cm.is_v66 = true;
    } else if ((buf[0] == 'V' && key_mode == 1) || (buf[0] == 'P' && key_mode == 2)) {
        if (buf[1] == '6' && buf[2] == '7') {
            u8 f = buf[3];
            guard(f <= 4);
            static constexpr unsigned lens[5] = {0, 54, 6, 24, 216};
            unsigned mlen = lens[f];
            guard(1752 + key_len + mlen <= hdr_end);
            const u8* mp = buf + 1752 + key_len;
            if (f == 2 || f == 3) {
                cm.has_cross = true;
                for (int a = 0; a < 6; ++a) {
                    if (f == 3) {
                        cm.links[a][1][1][0][0] = mp[4 * a + 0];
                        cm.links[a][1][1][0][1] = mp[4 * a + 1];
                        cm.links[a][1][1][1][0] = mp[4 * a + 2];
                        cm.links[a][1][1][1][1] = mp[4 * a + 3];
                    } else {
                        u8 v = mp[a];
                        cm.links[a][1][1][0][0] = v; cm.links[a][1][1][0][1] = v;
                        cm.links[a][1][1][1][0] = v; cm.links[a][1][1][1][1] = v;
                    }
                }
            } else if (f == 1 || f == 4) {
                cm.has_cross = true;
                int pos = 0;
                for (int a = 0; a < 6; ++a)
                    for (int l = 0; l < 3; ++l)
                        for (int r = 0; r < 3; ++r) {
                            if (f == 4) {
                                cm.links[a][l][r][0][0] = mp[pos++];
                                cm.links[a][l][r][0][1] = mp[pos++];
                                cm.links[a][l][r][1][0] = mp[pos++];
                                cm.links[a][l][r][1][1] = mp[pos++];
                            } else {
                                u8 v = mp[pos++];
                                cm.links[a][l][r][0][0] = v; cm.links[a][l][r][0][1] = v;
                                cm.links[a][l][r][1][0] = v; cm.links[a][l][r][1][1] = v;
                            }
                        }
            }
        } else if (buf[1] == '6' && buf[2] == '8') {
            u8 code = buf[3];
            guard(code == 0 || code == 5 || code == 6);
            unsigned mlen = (code == 5) ? 24 : ((code == 6) ? 36 : 0);
            guard(1752 + key_len + mlen <= hdr_end);
            const u8* mp = buf + 1752 + key_len;
            if (code == 5 || code == 6) {
                cm.has_cross = true;
                cm.has_diag = true;
                u8 cross24[24];
                if (code == 5) {
                    for (int b = 0; b < 12; ++b) {
                        u8 byte = mp[b];
                        cross24[2 * b + 0] = u8((byte >> 4) * 17u);
                        cross24[2 * b + 1] = u8((byte & 15u) * 17u);
                    }
                    mp += 12;
                } else {
                    std::memcpy(cross24, mp, 24);
                    mp += 24;
                }
                int idx = 0;
                for (int a = 0; a < 6; ++a)
                    for (int l = 0; l < 2; ++l)
                        for (int r = 0; r < 2; ++r) {
                            u8 v = cross24[idx++];
                            cm.links[a][l][r][0][0] = v; cm.links[a][l][r][0][1] = v;
                            cm.links[a][l][r][1][0] = v; cm.links[a][l][r][1][1] = v;
                        }
                for (int p = 0; p < 4; ++p)
                    for (int d = 0; d < 3; ++d)
                        cm.diag_uv[p][d] = *mp++;
            }
        } else {
            guard(false);
        }
    } else {
        guard(false);
    }

    // Decode exact BF16 keys
    alignas(64) u16 cold_k[32768];
    guard((key_mode == 1 ? rdecode : unpack3)(buf + 1752, key_len, cold_k) == 0);

    PageReader pages[4];
    for (int i = 0; i < 4; ++i)
        pages[i].init(buf + 8 + i * 436, buf + PAGE_BYTES * (hdr_blks + 3 * i));

    HeadState heads[3];
    init_heads_shared(n_hot, hk, hv, cold_k, q, g, pages, cm, heads);

    const auto& so = state_order();
    u8 cur[4] = {0, 0, 0, 0};

    // Prefetch-aware norm refresh (zero extra I/O!):
    // If striped prefetch already loaded depth-1 blocks (pf >= 4) and plan_mode >= 1,
    // immediately verify & evaluate those already-in-RAM depth-1 blocks so Y is accurate before planning depth 2!
    if (fd >= 0 && pf >= 4 && plan_mode >= 1) {
        u8 pf_st[4];
        for (int i = 0; i < 4; ++i) {
            // Striped block index for page i depth d (0-based d=0..2) is 4*d + (3 - i)
            unsigned avail = 0;
            for (unsigned d = 0; d < 3; ++d) {
                if (4u * d + unsigned(3 - i) < filled) avail = d + 1;
                else break;
            }
            pf_st[i] = u8(std::min<unsigned>(avail, 1u));
        }
        // Check if pf_st ALREADY passes Q45 (1-call fast exit!)
        for (unsigned h = 0; h < g; ++h) heads[h].v = heads[h].hot;
        for (int i = 0; i < 4; ++i) {
            pages[i].verify(pf_st[i]);
            const u64* wh[3] = {heads[0].w + i * 128, heads[1].w + i * 128, heads[2].w + i * 128};
            u64 sh[3] = {heads[0].sums[i], heads[1].sums[i], heads[2].sums[i]};
            std::array<I128, 64> tmpv[3] = {heads[0].v, heads[1].v, heads[2].v};
            pages[i].accumulate_fused(pf_st[i], wh, sh, g, tmpv);
            for (unsigned h = 0; h < g; ++h) heads[h].v = tmpv[h];
        }
        std::copy(pf_st, pf_st + 4, cur);
        int pf_idx = so.rev_idx[cur[0]][cur[1]][cur[2]][cur[3]];
        bool ok = true; unsigned moved = 0;
        for (unsigned h = 0; h < g; ++h) {
            U128 ec = heads[h].exact_bound(pf_idx);
            if (!heads[h].accept_q45(t_pct, ec, out + h * 64, false)) {
                if (!heads[h].accept_q45(t_pct, ec, out + h * 64, true)) { ok = false; break; }
                ++moved;
            }
        }
        if (ok) {
            for (int i = 0; i < 4; ++i) report[i] = cur[i];
            report[4] = 0; report[5] = moved;
            report[6] = hdr_blks + cur[0] + cur[1] + cur[2] + cur[3];
            report[7] = hdr_blks + filled; report[8] = calls;
            return 0;
        }
    }

    unsigned max_rounds = (plan_mode >= 1) ? 4u : 3u;
    for (unsigned round = 0; round < max_rounds; ++round) {
        double alpha = (round == 0) ? 0.96 : (plan_mode >= 1 ? 0.96 : 0.95);
        int idx = pick_state_v68(heads, g, t_pct, cur, alpha, plan_mode, pf);
        if (round == max_rounds - 1) idx = 255;
        else if (round > 0 && std::memcmp(so.s[idx], cur, 4) == 0) idx = 255;
        u8 target[4];
        std::memcpy(target, so.s[idx], 4);

        // Staged Depth-1 Norm Refresh (only if plan_mode >= 1 and cur == {0,0,0,0})
        if (plan_mode >= 1 && round == 0 && (cur[0] | cur[1] | cur[2] | cur[3]) == 0) {
            u8 max_d = std::max({target[0], target[1], target[2], target[3]});
            if (max_d >= 2) {
                bool uncertain = false;
                double thresh = (plan_mode == 2 && pf < 0) ? 0.20 : 0.15;
                for (unsigned h = 0; h < g; ++h) {
                    double r2 = 0.0;
                    for (I128 x : heads[h].v) { double d = double(x); r2 += d * d; }
                    if (heads[h].E_flt[0] >= thresh * std::sqrt(r2)) uncertain = true;
                }
                if (uncertain) {
                    u8 cap[4] = {
                        u8(std::min<u8>(target[0], 1)), u8(std::min<u8>(target[1], 1)),
                        u8(std::min<u8>(target[2], 1)), u8(std::min<u8>(target[3], 1))
                    };
                    if (std::memcmp(cap, target, 4) != 0 && (cap[0] | cap[1] | cap[2] | cap[3]) != 0) {
                        std::memcpy(target, cap, 4);
                        idx = so.rev_idx[target[0]][target[1]][target[2]][target[3]];
                    }
                }
            }
        } else if (plan_mode >= 1 && round <= 1) {
            u8 max_d = std::max({target[0], target[1], target[2], target[3]});
            if (max_d == 3) {
                u8 cap[4] = {
                    u8(std::min<u8>(target[0], 2)), u8(std::min<u8>(target[1], 2)),
                    u8(std::min<u8>(target[2], 2)), u8(std::min<u8>(target[3], 2))
                };
                if (std::memcmp(cap, target, 4) != 0 && std::memcmp(cap, cur, 4) != 0) {
                    int cap_idx = so.rev_idx[cap[0]][cap[1]][cap[2]][cap[3]];
                    int cur_idx = so.rev_idx[cur[0]][cur[1]][cur[2]][cur[3]];
                    bool poss = true;
                    for (unsigned h = 0; h < g; ++h) {
                        double r2 = 0.0;
                        for (I128 x : heads[h].v) { double d = double(x); r2 += d * d; }
                        double E_cap = heads[h].E_flt[cap_idx];
                        double E_cur = heads[h].E_flt[cur_idx];
                        if (E_cap > double(t_pct) * 0.01 * (std::sqrt(r2) + E_cur + E_cap)) poss = false;
                    }
                    if (poss) { std::memcpy(target, cap, 4); idx = cap_idx; }
                }
            }
        }

        if (fd >= 0 && pf >= 0) {
            unsigned prefix = 0;
            for (int i = 0; i < 4; ++i)
                if (target[i]) prefix = std::max(prefix, 4u * target[i] - unsigned(i));
            fill_striped(prefix);
        }
        for (unsigned h = 0; h < g; ++h) heads[h].v = heads[h].hot;
        for (int i = 0; i < 4; ++i) {
            if (fd >= 0 && pf < 0 && pages[i].seen < target[i]) {
                unsigned nbytes = PAGE_BYTES * (target[i] - pages[i].seen);
                long pos = long(PAGE_BYTES) * long(hdr_blks + i * 3 + pages[i].seen);
                guard(pread(fd, wbuf + pos, nbytes, offset + pos) == ssize_t(nbytes));
                ++calls;
            }
            pages[i].verify(target[i]);
            const u64* wh[3] = {heads[0].w + i * 128, heads[1].w + i * 128, heads[2].w + i * 128};
            u64 sh[3] = {heads[0].sums[i], heads[1].sums[i], heads[2].sums[i]};
            std::array<I128, 64> tmpv[3] = {heads[0].v, heads[1].v, heads[2].v};
            pages[i].accumulate_fused(target[i], wh, sh, g, tmpv);
            for (unsigned h = 0; h < g; ++h) heads[h].v = tmpv[h];
        }
        std::memcpy(cur, target, 4);

        bool accepted = true;
        unsigned moved = 0;
        for (unsigned h = 0; h < g; ++h) {
            U128 ec = heads[h].exact_bound(idx);
            if (!heads[h].accept_q45(t_pct, ec, out + h * 64, false)) {
                if (!heads[h].accept_q45(t_pct, ec, out + h * 64, true)) {
                    accepted = false; break;
                }
                ++moved;
            }
        }
        if (accepted) {
            for (int i = 0; i < 4; ++i) report[i] = cur[i];
            report[4] = round;
            report[5] = moved;
            report[6] = hdr_blks + cur[0] + cur[1] + cur[2] + cur[3];
            report[7] = (pf >= 0) ? (hdr_blks + filled) : report[6];
            report[8] = calls;
            return 0;
        }
    }
    return 1;
}

} // namespace lantern68

extern "C" {

int seal_frame68(const uint8_t* key_stream, unsigned key_len, unsigned key_mode,
                 const uint16_t* v_words, int v68_mode, uint8_t* out_buf, unsigned out_cap) {
    if (!key_stream || !v_words || !out_buf) return -1;
    try { return lantern68::seal_frame_v68(key_stream, key_len, key_mode, v_words, v68_mode, out_buf, out_cap); }
    catch (...) { return -1; }
}

int gate68(const uint8_t* buf, unsigned bytes,
           const uint16_t* hk, const uint16_t* hv, unsigned n_hot,
           const int64_t* q, unsigned g, unsigned t_pct, int plan_mode,
           int64_t* out, uint32_t* report) {
    if (!buf || !hk || !hv || !q || !out || !report) return -1;
    try { return lantern68::run_v68(buf, bytes, hk, hv, n_hot, q, g, t_pct, plan_mode, out, report); }
    catch (...) { return -1; }
}

int filegate68(int fd, long offset, unsigned bytes,
               const uint16_t* hk, const uint16_t* hv, unsigned n_hot,
               const int64_t* q, unsigned g, unsigned t_pct, int plan_mode,
               int64_t* out, uint32_t* report) {
    if (fd < 0 || offset < 0 || offset > (LONG_MAX - 1048576) || !hk || !hv || !q || !out || !report) return -1;
    alignas(4096) uint8_t buf[24 * 4096] = {};
    try { return lantern68::run_v68(buf, bytes, hk, hv, n_hot, q, g, t_pct, plan_mode, out, report, fd, offset, -1); }
    catch (...) { return -1; }
}

int stream68(int fd, long offset, unsigned bytes, unsigned pf,
             const uint16_t* hk, const uint16_t* hv, unsigned n_hot,
             const int64_t* q, unsigned g, unsigned t_pct, int plan_mode,
             int64_t* out, uint32_t* report) {
    if (fd < 0 || offset < 0 || offset > (LONG_MAX - 1048576) || pf > 12 || !hk || !hv || !q || !out || !report) return -1;
    alignas(4096) uint8_t buf[24 * 4096] = {};
    try { return lantern68::run_v68(buf, bytes, hk, hv, n_hot, q, g, t_pct, plan_mode, out, report, fd, offset, int(pf)); }
    catch (...) { return -1; }
}

// Native exact QUBO uncertain-mass verifier entry point
int mass_cert68(const int64_t* B, int64_t h, const int64_t* V_flat, const int64_t* g,
                int N, int D, int max_exact_k, int* out_tier, int* out_fixed, int* out_verts) {
    if (!B || !V_flat || !g) return -1;
    try {
        auto r = lantern68::mass_cert_exact(B, h, V_flat, g, N, D, max_exact_k);
        if (out_tier) *out_tier = r.tier;
        if (out_fixed) *out_fixed = r.fixed_count;
        if (out_verts) *out_verts = r.vertices_eval;
        return r.accepted ? 1 : 0;
    } catch (...) { return -1; }
}

// Self-contained incremental generation-keyed PairCache replacement & stale/mixed-gen rejection test!
int paircache_selftest68(const uint16_t* v512_a, const uint16_t* v512_b, int depth_mode, uint64_t* out_stats) {
    if (!v512_a || !v512_b || !out_stats) return -1;
    try {
        using namespace lantern68;
        PairCache pc;
        pc.init_empty(0xC0BA1768ULL);
        auto build_page_errs = [](const u16* v_page, i64 err_out[3][128][64], u64 caps_out[3][3]) {
            u8 hdr[436];
            alignas(64) u8 ba[4096], bb[4096], bc[4096];
            ScaledMat sm[3];
            encode_page_v68(v_page, hdr, ba, bb, bc, sm, caps_out);
            // Recompute exact residual arrays cleanly from page_hdr / v_page
            i64 x[128][64], lo[64], span[64], mu[64];
            for (int j = 0; j < 64; ++j) {
                lo[j] = bf_checked(load_le<u16>(hdr + j * 2));
                span[j] = bf_checked(load_le<u16>(hdr + 128 + j * 2)) - lo[j];
                mu[j] = i64(load_le<int16_t>(hdr + 256 + j * 2)) * (i64(1) << (8 + hdr[384]));
            }
            i64 sq1[64] = {}, sq2[64] = {};
            u8 q8[128][64];
            for (int r = 0; r < 128; ++r) {
                for (int j = 0; j < 64; ++j) {
                    x[r][j] = bf_checked(v_page[r * 64 + j]);
                    int idx = 32 * r + (j >> 1); unsigned sh = (j & 1) ? 0u : 4u;
                    u8 hi4 = (ba[idx] >> sh) & 15u, lo4 = (bb[idx] >> sh) & 15u;
                    q8[r][j] = u8((hi4 << 4) | lo4);
                    sq1[j] += hi4; sq2[j] += q8[r][j];
                }
            }
            for (int r = 0; r < 128; ++r) {
                for (int j = 0; j < 64; ++j) {
                    err_out[0][r][j] = x[r][j] * 32768LL - mu[j];
                    err_out[1][r][j] = x[r][j] * 32768LL - (mu[j] + (128LL * (q8[r][j] >> 4) - sq1[j]) * span[j] * 16LL);
                    err_out[2][r][j] = x[r][j] * 32768LL - (mu[j] + (128LL * q8[r][j] - sq2[j]) * span[j]);
                }
            }
        };
        // Populate 4 initial pages (gen=1)
        i64 err[3][128][64]; u64 caps[3][3];
        for (int p = 0; p < 4; ++p) {
            build_page_errs(v512_a + p * 128 * 64, err, caps);
            pc.replace_page(p, 1, err, caps, depth_mode);
        }
        u64 ops_init = pc.recompute_pair_ops;
        // Save non-incident pair (0, 1) before replacing page 2!
        std::array<u8, 4> before_01{}, after_01{}, fresh_23{};
        guard(pc.lookup_pair(0xC0BA1768ULL, 0, 1, 1, 1, 1, before_01));
        // Replace ONLY page 2 with v512_b page 2 at gen=2!
        build_page_errs(v512_b + 2 * 128 * 64, err, caps);
        auto t0 = std::chrono::steady_clock::now();
        pc.replace_page(2, 2, err, caps, depth_mode);
        auto t1 = std::chrono::steady_clock::now();
        u64 ops_replace = pc.recompute_pair_ops - ops_init;
        // Expect EXACTLY 3 incident pairs recomputed (x1 for depth_mode=0, x4 for depth_mode=1, x9 for depth_mode=2)!
        u64 expected_ops = (depth_mode == 0) ? 3ULL : ((depth_mode == 1) ? 12ULL : 27ULL);
        guard(ops_replace == expected_ops);
        // Non-incident pair (0,1) unchanged and valid at (gen 1, gen 1)
        guard(pc.lookup_pair(0xC0BA1768ULL, 0, 1, 1, 1, 1, after_01) && before_01 == after_01);
        // Incident pair (2,3) [a=5] valid at (gen 2, gen 1)
        guard(pc.lookup_pair(0xC0BA1768ULL, 5, 1, 1, 2, 1, fresh_23));
        // NEGATIVE CONTROLS (all MUST fail closed!):
        std::array<u8, 4> dummy{};
        guard(!pc.lookup_pair(0xC0BA1768ULL, 5, 1, 1, 1, 1, dummy)); // stale gen (1,1) rejected!
        guard(!pc.lookup_pair(0xC0BA1768ULL, 5, 1, 1, 2, 2, dummy)); // mixed/future gen (2,2) rejected!
        guard(!pc.lookup_pair(0xDEADBEEFULL, 5, 1, 1, 2, 1, dummy)); // wrong cache_id rejected!
        if (depth_mode == 0) guard(!pc.lookup_pair(0xC0BA1768ULL, 5, 0, 1, 2, 1, dummy)); // unpopulated depth rejected!
        // Rollback attempt (gen <= current gen 2) MUST fail closed!
        bool rollback_rejected = false;
        try { pc.replace_page(2, 2, err, caps, depth_mode); } catch (...) { rollback_rejected = true; }
        guard(rollback_rejected);
        out_stats[0] = ops_init;
        out_stats[1] = ops_replace;
        out_stats[2] = u64(std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count());
        return 0;
    } catch (...) { return -1; }
}

} // extern "C"
