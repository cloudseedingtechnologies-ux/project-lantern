"""Independent audit of the 512-byte adaptive payload and zero-padded packet."""

if __package__:
    from . import verify
else:
    import verify

vote = verify.vote


def _is_marked(mass, numerators):
    largest = max(map(abs, numerators))
    return mass <= (largest << 128) and (largest << 126) < 16 * mass


def _width(count):
    return min(14, (157 + 10 * count) // (4 * count)) if count else 0


def _ordinary(data, mass, numerators, mask, q):
    """Read four contiguous 20-bit fields, least significant first."""
    fields = int.from_bytes(data, "little")
    centers = []
    max_h = 0
    for lane, v in enumerate(numerators):
        field = (fields >> (20 * lane)) & 0xFFFFF
        if mask & (1 << lane):
            if field:
                raise ValueError(f"nonzero masked field at q={q}, lane={lane}")
            centers.append(0)
            continue
        top = abs(v) << 130
        shift = max(0, (top // mass).bit_length() - 12)
        mag, discarded = divmod(top, mass << shift)
        if discarded:
            mag |= 1
        if (field >> 19) != int(v < 0) or ((field >> 12) & 127) != shift or (
                field & 4095) != mag:
            raise ValueError(f"incorrect ordinary field at q={q}, lane={lane}")
        centers.append((-mag if v < 0 else mag) << shift)
        max_h = max(max_h, shift)
    return tuple(centers), 4, 2 << max_h, mask


def _marked(data, width, mass, numerators, mask, q):
    frac = min(102, 8 * width - 5)
    centers = []
    for lane, v in enumerate(numerators):
        block = data[lane * width:(lane + 1) * width]
        value = int.from_bytes(block, "little", signed=True)
        if value != (v << (126 + frac)) // mass:
            raise ValueError(f"incorrect marked field at q={q}, lane={lane}")
        centers.append(value)
    return tuple(centers), frac, 2, mask


def layout(raw, packet, rom):
    """Validate the adaptive encoding and return q -> (centers, F, radius, mask)."""
    buf = verify._block(packet, 15872, "packet")
    table = dict(zip(verify._PRODUCTS, verify._validated_weights(
        verify._block(rom, 69649, "ROM")), strict=True))
    groups = verify._group(verify._block(raw, 20480, "raw"))
    mask = sum(1 << i for i in range(4)
               if all(row[i + 1] == 0 for row in groups.values()))
    values = {}
    for q in verify._QUERIES:
        weighted = tuple(sum(table[q * k] * row[i] for k, row in groups.items())
                         for i in range(5))
        mass, numerators = weighted[0], weighted[1:]
        values[q] = (mass, numerators, _is_marked(mass, numerators))
    count = sum(marked for _, _, marked in values.values())
    width = _width(count)
    if buf[:3] != bytes([count, width, mask]):
        raise ValueError("incorrect count, width or global zero mask")
    start = 35 + (32 - count) * 10
    end = start + count * 4 * width
    if end > 512 or any(buf[end:]):
        raise ValueError("adaptive packet overflow or nonzero padding")
    result = {}
    normal = special = 0
    for i, (q, (mass, nums, marked)) in enumerate(values.items()):
        tag = 32 + special if marked else normal
        if buf[3 + i] != tag:
            raise ValueError(f"incorrect ordinal tag at q={q}")
        if marked:
            begin = start + 4 * width * special
            result[q] = _marked(buf[begin:begin + 4 * width], width, mass, nums, mask, q)
            special += 1
        else:
            begin = 35 + 10 * normal
            result[q] = _ordinary(buf[begin:begin + 10], mass, nums, mask, q)
            normal += 1
    return result
