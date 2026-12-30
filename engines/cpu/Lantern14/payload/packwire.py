"""Synthetic dense packets solely for a full-depth round-trip test.

The query is supplied separately. Use all 16 V planes. This writer never
requests compression. Cold means are exact, and lookup entries are rounded
from exact bucket averages. Progressive caps are synthetic large finite
placeholders. Neither a partial-page policy nor an original sealer capture
is represented here. No partial decode is qualified.
"""
import struct
from fractions import Fraction
from zlib import crc32

PROFILE = 'synthetic-dense-full-16-only'
PROGRESSIVE_PLACEHOLDER = float(1 << 192)


def frame(raw):
    """Return the eight little-endian u32-sized packets, no outer length."""
    if type(raw) is not bytes or len(raw) != 33920:
        raise ValueError('expected a 64-wide stored BF16 query and 132 K/V rows')
    words = struct.unpack('<16960H', raw)
    if any((w & 0x7f80) == 0x7f80 for w in words):
        raise ValueError('nonfinite source')
    hot = raw[128:640] + raw[17024:17536]
    keys = raw[640:17024]
    values = words[-8192:]
    top = max((w >> 7) & 255 for w in values)
    totals, buckets, counts = [0]*64, [0]*16, [0]*16
    planes = bytearray(16384)
    for j, word in enumerate(values):
        exp = (word >> 7) & 255
        frac = word & 127
        delta = top - exp
        code = ((word & 32768) | ((delta & 7) << 12) | ((delta & 8) << 8)
                | (frac << 4) | (delta >> 4))
        # Integer units of 2^-133. Preserve all stored bits, including -0.
        x = ((128 + frac) << (exp - 1)) if exp else frac
        if word & 32768:
            x = -x
        totals[j % 64] += x
        buckets[code >> 12] += x
        counts[code >> 12] += 1
        mask = 128 >> (j % 8)
        while code:
            p = 16 - code.bit_length()
            planes[p*1024 + j//8] |= mask
            code ^= 1 << (15-p)
    mean = [Fraction(s, 1 << 140) for s in totals]
    if any(float(m) != m for m in mean):
        raise ValueError('cold mean not exactly representable as binary64')
    lut = [float(Fraction(s,n << 133)) if n else 0.0
           for s,n in zip(buckets,counts,strict=True)]
    offsets = (0,4096,6144,8192,12288,16384)
    parts = [keys] + [bytes(planes[a:b]) for a,b in zip(offsets,offsets[1:])]
    header = bytearray(832)
    struct.pack_into('<BB6I64d16d15d', header, 0, top, 255, *map(crc32,parts),
                     *mean, *lut, *([PROGRESSIVE_PLACEHOLDER]*15))
    struct.pack_into('<I',header,828,crc32(header[:828]))
    return b''.join(struct.pack('<I',len(part)) + part for part in [hot,bytes(header),*parts])
