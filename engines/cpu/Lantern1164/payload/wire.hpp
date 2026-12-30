#pragma once
// Lantern rc1 synthetic wire, one 128-row page plus four sink rows.
// Read the full value planes. No partial reconstruction or mean estimate.
#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <stdexcept>
#include <vector>

namespace lantern_wire {
namespace detail {
using Bytes = std::span<const std::uint8_t>;
inline void check(bool ok, const char* why) {
    if (!ok) throw std::invalid_argument(why);
}
inline std::uint16_t le16(Bytes a, std::size_t i) {
    return std::uint16_t(a[i] | (unsigned(a[i+1]) << 8));
}
inline std::uint32_t le32(Bytes a, std::size_t i) {
    return le16(a, i) | (std::uint32_t(le16(a, i+2)) << 16);
}
inline std::uint32_t crc(Bytes s) {
    std::uint32_t x = 0xffffffffu;
    for (auto value : s) {
        x ^= value;
        for (int k = 0; k < 8; ++k)
            x = (x >> 1) ^ ((x & 1u) ? 0xedb88320u : 0u);
    }
    return ~x;
}
// Sparse high nibbles of exponent deltas, in physical element order.
inline std::array<std::uint8_t,8192> high(Bytes source, std::size_t base, unsigned n) {
    std::array<std::uint8_t,8192> out{};
    for (unsigned k = 0; k < n; ++k) {
        auto j = le16(source, base + 3*k);
        auto h = source[base + 3*k + 2];
        check(j < out.size() && !out[j] && h >= 1 && h <= 15, "wire exception");
        out[j] = h;
    }
    return out;
}
} // namespace detail

inline std::vector<std::uint16_t> decode(const std::vector<std::uint8_t>& frame,
                                         const std::vector<std::uint16_t>& q) {
    using namespace detail;
    check(q.size() == 64, "query width");
    std::array<Bytes,8> packets;
    Bytes unread(frame);
    for (auto& p : packets) {
        check(unread.size() >= 4, "missing packet size");
        auto n = le32(unread, 0);
        unread = unread.subspan(4);
        check(n <= unread.size(), "short packet");
        p = unread.first(n);
        unread = unread.subspan(n);
    }
    check(unread.empty(), "trailing frame bytes");
    auto hot = packets[0], hdr = packets[1], key = packets[2];
    check(hot.size() == 1024 && hdr.size() == 832, "sink or header length");
    check(crc(hdr.first(828)) == le32(hdr,828), "header CRC");
    check(hdr[0] != 255 && (hdr[1] <= 8 || hdr[1] == 255), "value header");
    check(key.size() == 16384 || key.size() == 12352, "key length");
    const bool dense = hdr[1] == 255;
    const std::array<std::size_t,5> lens{4096,2048,2048,4096,dense ? 4096u : 0u};
    for (unsigned i = 0; i < 5; ++i)
        check(packets[3+i].size() == lens[i], "value packet length");
    for (unsigned i = 0; i < 6; ++i)
        check(crc(packets[2+i]) == le32(hdr,2+4*i), "part CRC");
    // Means, lookup entries and caps are unused. Reject nonfinite metadata.
    for (unsigned i = 26; i < 786; i += 8) {
        auto a = le32(hdr, i+4);
        check((a & 0x7ff00000u) != 0x7ff00000u, "nonfinite metadata");
        if (i >= 666)
            check(!(a >> 31) || (a == 0x80000000u && !le32(hdr,i)), "negative cap");
    }

    std::vector<std::uint16_t> out(q);
    out.reserve(16960);
    auto append = [&](Bytes s) {
        for (std::size_t i = 0; i < s.size(); i += 2) out.push_back(le16(s,i));
    };
    append(hot.first(512));
    if (key.size() == 16384) {
        append(key);
    } else {
        check(key[0] != 255 && key[1] <= 20, "compressed key header");
        auto hi = high(key,2,key[1]);
        for (unsigned j = 0; j < 8192; ++j) {
            auto sf = key[64+j];
            auto delta = 16u*hi[j] + ((key[8256+j/2] >> (4*(j%2))) & 15u);
            check(delta <= key[0], "key exponent");
            out.push_back(std::uint16_t(((sf & 128u) << 8) | ((key[0]-delta) << 7) | (sf & 127u)));
        }
    }
    append(hot.last(512));
    auto hi = high(hdr,786,dense ? 0u : hdr[1]);
    std::array<Bytes,16> planes{};
    unsigned used = 0;
    for (unsigned i = 3; i < 8; ++i)
        for (unsigned off = 0; off < packets[i].size(); off += 1024)
            planes[used++] = packets[i].subspan(off,1024);
    for (unsigned j = 0; j < 8192; ++j) {
        unsigned bits = 0;
        for (unsigned i = 0; i < used; ++i)
            bits = (bits << 1) | ((planes[i][j/8] >> (7-j%8)) & 1u);
        if (!dense) bits = (bits << 4) | hi[j];
        auto delta = ((bits & 15u) << 4) | ((bits >> 8) & 8u) | ((bits >> 12) & 7u);
        check(delta <= hdr[0], "value exponent");
        out.push_back(std::uint16_t((bits & 0x8000u) | ((hdr[0]-delta) << 7) | ((bits >> 4) & 127u)));
    }
    check(out.size() == 16960, "decoded shape");
    for (auto x : out) check((x & 0x7f80u) != 0x7f80u, "nonfinite BF16");
    return out;
}
} // namespace lantern_wire
