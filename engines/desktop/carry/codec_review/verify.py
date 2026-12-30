"""Independent strict checker of a 1536-byte Pack3/Mix histogram against 2048 rows."""
from struct import iter_unpack


def _ranges():
    # Small-count buckets occupy whole 12-bit prefix intervals. Enumerate
    # every head, with no dependence on a producer table or its reciprocals.
    heads = [None] * 17
    for n in range(1, 41):
        length = (246 + 5 * n) // 6
        suffix = length - 12
        step = 1 << suffix
        size = (1 + 256 * n) ** 4
        for base in range(0, size, step):
            heads.append((n, suffix, base, size))
    if len(heads) > 4096:
        raise ValueError("12-bit prefix overflow")
    return tuple(heads)


_HEADS = _ranges()


def verify(raw: bytes, blob: bytes) -> bool:
    """Return True only for the unique canonical histogram of these rows."""
    if type(raw) is not bytes or len(raw) != 20480:
        raise ValueError("expected 2048 little-endian <5h rows")
    if type(blob) is not bytes or len(blob) != 1536:
        raise ValueError("expected exactly three 512-byte records")
    groups = [[0] * 5 for _ in range(257)]
    for k, a, b, c, d in iter_unpack("<5h", raw):
        if not all(-128 <= v <= 128 for v in (k, a, b, c, d)):
            raise ValueError("raw tick outside [-128,128]")
        row = groups[k + 128]
        row[0] += 1
        row[1] += a
        row[2] += b
        row[3] += c
        row[4] += d
    if blob[0] >= 16:
        raise ValueError("reserved header bits")
    payload = int.from_bytes(blob[1:], "big")
    left = 8 * (len(blob) - 1)

    def take(width):
        nonlocal left
        left -= width
        if left < 0:
            raise ValueError("truncated packet")
        return (payload >> left) % (1 << width)

    active = 0
    total = 0
    for key, target in enumerate(groups, -128):
        head = take(12)
        if head < 16:
            n = 41 + 128 * head + take(7)
            if n > 2048:
                raise ValueError("oversize escape count")
            width = (256 * n).bit_length()
            values = [take(width) - 128 * n for _ in range(4)]
        elif head == 16:
            n, values = 0, [0] * 4
        elif head < len(_HEADS):
            n, suffix, base, size = _HEADS[head]
            rank = base + take(suffix)
            if rank >= size:
                raise ValueError("noncanonical small-count tail")
            values = []
            for _ in range(4):
                rank, digit = divmod(rank, 256 * n + 1)
                values.insert(0, digit - 128 * n)
        else:
            raise ValueError("reserved prefix")
        total += n
        if total > 2048 or any(abs(x) > 128 * n for x in values):
            raise ValueError("count or sum out of range")
        if [n, *values] != target:
            raise ValueError(f"raw aggregate mismatch at key {key}")
        for i, x in enumerate(values):
            if x:
                active |= 1 << i
    if total != 2048 or active != blob[0]:
        raise ValueError("count or activity mismatch")
    if left < 37 or payload % (1 << left):
        raise ValueError("packet length or nonzero padding")
    return True


def verify_rom(blob: bytes) -> bool:
    """Check exactly the 16,744-byte prefix/reciprocal section, with no offset."""
    if type(blob) is not bytes or len(blob) != 16744:
        raise ValueError("expected 4096 uint32 entries and 40 uint72 reciprocals")
    for head, (entry,) in enumerate(iter_unpack("<I", blob[:16384])):
        if head < 16:
            good = entry == 63
        elif head == 16:
            good = entry == 16 * 8192 + 12 * 64
        elif head < len(_HEADS):
            n, suffix, base, _ = _HEADS[head]
            start, fields = divmod(entry, 8192)
            length, count = divmod(fields, 64)
            good = (count == n and length == 12 + suffix and
                    (head - start) * (1 << suffix) == base)
        else:
            good = entry == (1 << 32) - 1
        if not good:
            raise ValueError(f"invalid ROM entry at prefix {head}")
    scale = 1 << 72
    for n in range(1, 41):
        pos = 16384 + (n - 1) * 9
        inv = int.from_bytes(blob[pos:pos + 9], "little")
        radix = 256 * n + 1
        excess = inv * radix - scale
        if not 0 <= excess < radix or excess * (radix**4 - 1) >= scale:
            raise ValueError(f"bad reciprocal or insufficient precision at count {n}")
    return True
