"""Word60 v1. Four nearest BF16 words plus a decision per scalar query.

Caller binds input identity, contract, order and payload. This is a codec for
adjudicated records. It cannot infer feasibility from a nearest answer.
"""
SLOTS = 32
BITS = 60
SIZE = 240
WORD_MAX = 0x3f80       # BF16 magnitude of 1
NO_TAG = 0x3fff         # unused first lane
HOLD_TAG = 0x3ffe       # unused first lane
MASK = (1 << BITS) - 1


def _slot(verdict, words):
    if verdict == "HOLD":
        if words is not None:
            raise ValueError("HOLD carries no candidate")
        return HOLD_TAG
    if verdict not in ("YES", "IMPOSSIBLE"):
        raise ValueError("unknown verdict")
    if not isinstance(words, (tuple, list)) or len(words) != 4:
        raise ValueError("four BF16 words required")
    negative = verdict == "IMPOSSIBLE"
    code = NO_TAG if negative else 0
    for j, w in enumerate(words):
        if type(w) is not int or not 0 <= w <= 65535:
            raise ValueError("uint16 words required")
        mag = w & 0x7fff
        if negative:
            if mag > 10:
                raise ValueError("impossible word exceeds small grid")
            code |= (mag | ((w >> 15) << 4)) << (15 + 5 * j)
        else:
            if mag > WORD_MAX:
                raise ValueError("answer outside unit domain")
            code |= (mag | ((w >> 15) << 14)) << (15 * j)
    return code


def _read(code):
    tag = code & 0x7fff
    if tag == HOLD_TAG:
        if code != HOLD_TAG:
            raise ValueError("noncanonical HOLD")
        return "HOLD", None
    if tag == NO_TAG:
        if code >> 35:
            raise ValueError("nonzero reserve")
        words = []
        for j in range(4):
            x = (code >> (15 + 5 * j)) & 31
            if (x & 15) > 10:
                raise ValueError("invalid small word")
            words.append((x & 15) | ((x & 16) << 11))
        return "IMPOSSIBLE", tuple(words)
    words = []
    for j in range(4):
        x = (code >> (15 * j)) & 0x7fff
        if (x & 0x3fff) > WORD_MAX:
            raise ValueError("invalid unit word")
        words.append((x & 0x3fff) | ((x & 0x4000) << 1))
    return "YES", tuple(words)


def pack(rows):
    """Encode exactly 32 (verdict, words) pairs in caller-specified order."""
    if len(rows) != SLOTS:
        raise ValueError("expected 32 decisions")
    out = bytearray(SIZE)
    for j in range(0, SLOTS, 2):
        a = _slot(*rows[j])
        b = _slot(*rows[j + 1])
        start = (j >> 1) * 15
        out[start:start + 15] = (a | (b << BITS)).to_bytes(15, "little")
    return bytes(out)


def get(packet, index):
    """Read and validate one slot only, from eight consecutive payload bytes."""
    if type(packet) is not bytes or len(packet) != SIZE:
        raise ValueError("expected 240 bytes")
    if type(index) is not int or not 0 <= index < SLOTS:
        raise ValueError("index must be an integer from 0 through 31")
    start = (index * 15) >> 1
    x = int.from_bytes(packet[start:start + 8], "little")
    return _read((x >> ((index & 1) << 2)) & MASK)


def unpack(packet):
    """Check all slots and return a list in the original order."""
    return [get(packet, i) for i in range(SLOTS)]
