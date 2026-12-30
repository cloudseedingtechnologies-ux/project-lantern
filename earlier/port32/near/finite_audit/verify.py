"""Independent scalar audit. Only integer arithmetic is used in the checker."""

from functools import lru_cache
from itertools import product
from struct import iter_unpack

_QUERIES = tuple(q for q in range(-16, 17) if q)
_PRODUCTS = tuple(sorted({q * k for q in _QUERIES for k in range(-128, 129)}))
_RANK_BYTES = 2 * 4097
_ROM_SIZE = 69649
_PACKET_SIZE = 15872
_ROWS = 2048


def _block(buf, size, label):
    view = memoryview(buf)
    if view.nbytes != size:
        raise ValueError(f"{label} has {view.nbytes} bytes, expected {size}")
    return view.tobytes()


def _weight(t):
    """Certify floor(2**250 exp(t/512)) by outward Taylor summation."""
    if t == 0:
        return 1 << 250
    scale = 320
    a = abs(t)
    lo = hi = term_lo = term_hi = 1 << scale
    for j in range(1, 113):
        den = 512 * j
        term_lo = (term_lo * a) // den
        term_hi = (term_hi * a + den - 1) // den
        if t < 0 and j % 2:
            lo -= term_hi
            hi -= term_lo
        else:
            lo += term_lo
            hi += term_hi
    # Absolute ratios following term 113 are at most 4/114 < 1/2.
    den = 512 * 113
    tail = 2 * ((term_hi * a + den - 1) // den)
    low_floor = (lo - tail) >> (scale - 250)
    high_floor = (hi + tail) >> (scale - 250)
    if low_floor != high_floor:
        raise ArithmeticError(f"ambiguous Taylor enclosure for t={t}")
    return low_floor


@lru_cache(maxsize=1)
def _validated_weights(data):
    """Cache only verified immutable bytes and the associated weight tuple."""
    ranks = {t: rank for rank, t in enumerate(_PRODUCTS)}
    for t, (index,) in enumerate(iter_unpack("<H", data[:_RANK_BYTES]), -2048):
        if index != ranks.get(t, 65535):
            raise ValueError(f"incorrect ROM rank for t={t}")
    weights = []
    offset = _RANK_BYTES
    for t in _PRODUCTS:
        value = int.from_bytes(data[offset:offset + 32], "little")
        if value != _weight(t):
            raise ValueError(f"incorrect ROM weight for t={t}")
        weights.append(value)
        offset += 32
    if any(data[offset:]):
        raise ValueError("nonzero ROM padding")
    return tuple(weights)


def verify_rom(rom):
    """Return True for an exact ROM. Raise ValueError on a byte mismatch."""
    _validated_weights(_block(rom, _ROM_SIZE, "ROM"))
    return True


def _group(raw):
    groups = {}
    for idx, (key, *values) in enumerate(iter_unpack("<5h", raw)):
        if abs(key) > 128 or any(abs(v) > 128 for v in values):
            raise ValueError(f"invalid tick in row {idx}")
        g = groups.setdefault(key, [0] * 5)
        g[0] += 1
        for i, v in enumerate(values, 1):
            g[i] += v
    return groups


def layout(raw, packet, rom, w):
    """Check the entire packet, returning q -> (centers, F, radius, mask).

    Each mask bit marks an exactly zero coordinate. The shared radius applies
    only to unmasked coordinates. All coordinates use the scale 2**F.
    """
    if type(w) is not int or w not in (4, 16):
        raise ValueError("lane width must be 4 or 16")
    F = 19 if w == 4 else 102
    bits = 8 * w - 9
    groups = _group(_block(raw, _ROWS * 10, "raw"))
    buf = _block(packet, _PACKET_SIZE, "packet")
    weights = _validated_weights(_block(rom, _ROM_SIZE, "ROM"))
    table = dict(zip(_PRODUCTS, weights, strict=True))
    mask = sum(1 << i for i in range(4)
               if all(g[i + 1] == 0 for g in groups.values()))
    result = {}
    pos = 0
    for q in _QUERIES:
        sums = [0] * 5
        for key, g in groups.items():
            wt = table[key * q]
            for i, value in enumerate(g):
                sums[i] += wt * value
        mass = sums[0]
        centers = []
        highest = 0
        for lane, v in enumerate(sums[1:]):
            encoded = int.from_bytes(buf[pos:pos + w - 1], "little")
            shift = buf[pos + w - 1]
            pos += w
            if mask & (1 << lane):
                if encoded or shift != 255:
                    raise ValueError(f"invalid zero encoding at q={q}, lane={lane}")
                centers.append(0)
                continue
            m, remainder = divmod(abs(v) << (126 + F), mass)
            h = max(0, m.bit_length() - bits)
            u = m >> h
            if remainder or (u << h) != m:
                u |= 1
            expected = u | (int(v < 0) << bits)
            if shift != h or encoded != expected:
                raise ValueError(f"invalid lane encoding at q={q}, lane={lane}")
            signed = -(encoded & ((1 << bits) - 1)) if v < 0 else encoded
            centers.append(signed << shift)
            highest = max(highest, shift)
        result[q] = (tuple(centers), F, 2 << highest, mask)
    if any(buf[pos:]):
        raise ValueError("nonzero packet padding")
    return result


def _units(word):
    """A finite nonnegative BF16 word in units of 2**(-133)."""
    exponent, fraction = divmod(word, 128)
    return fraction if exponent == 0 else (128 + fraction) << (exponent - 1)


def _nearest(c, F):
    """Binary search finite positive words, compare exact distances, then sign."""
    a = abs(c)
    lo, hi = 0, 0x7F7F
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if (_units(mid) << F) <= a:
            lo = mid
        else:
            hi = mid
    word = min((lo, hi), key=lambda b: (abs(a - (_units(b) << F)), b & 1))
    point = _units(word) << F
    if word and c < 0:
        return word | 0x8000, -point
    return word, point


def vote(centers, F, radius, mask):
    """Return ((word0, ..., word3), 'YES' | 'IMPOSSIBLE' | 'HOLD').

    Correctness as an attention certificate assumes the tuple came from layout.
    Nonempty unmasked sets imply a nonzero true vector under that hypothesis.
    """
    c = tuple(centers)
    if len(c) != 4 or any(type(a) is not int for a in (*c, F, radius, mask)):
        raise ValueError("expected four integer centers and integer metadata")
    if F < 1 or radius < 0 or not 0 <= mask < 16:
        raise ValueError("invalid scale, radius or mask")
    if any(a and mask & (1 << i) for i, a in enumerate(c)):
        raise ValueError("a masked lane has a nonzero center")
    words, points = zip(*(_nearest(a, F) for a in c), strict=True)
    active = tuple(i for i in range(4) if not (mask & (1 << i)))
    if not active:
        return words, "YES"
    if all(abs(c[i]) + radius <= 1 << (F - 1) for i in active):
        return words, "IMPOSSIBLE"
    if sum((10 * max(abs(c[i] - points[i]) - radius, 0)) ** 2
           for i in active) > sum((abs(c[i]) + radius) ** 2 for i in active):
        return words, "IMPOSSIBLE"
    # The objective is convex in each coordinate. Test every corner literally.
    ends = [(a - radius, a + radius) if i in active else (0,)
            for i, a in enumerate(c)]
    for z in product(*ends):
        error = sum((z[i] - points[i]) ** 2 for i in range(4))
        if 100 * error > sum(v * v for v in z):
            return words, "HOLD"
    return words, "YES"
