"""Scalar Lantern H-Tight sealer. The only persistent histograms live in the arena.

Call seal(P, m, fill, emit). fill(index, page) supplies exactly one 128-row
little-endian page. emit(heapIndex, node) consumes the transient 512-byte
view immediately. Use root_only=True for a scale diagnostic with no tree.
Only powers of two through P=8192 are supported. No third-party packages.
"""
from struct import Struct, calcsize

ROW = Struct('<5h')
K, PAGE, NODE = 257, 128, 512
LIMIT = 65536


def check(ok, message):
    if not ok:
        raise ValueError(message)


def stride(h):
    # Occupancy is unsigned. Each signed sum must also represent +2**(14+h).
    return (8 + h + 4 * (16 + h) + 7) // 8


def layout(pages):
    check(type(pages) is int and 1 <= pages <= 8192 and pages & (pages-1) == 0,
          'power of two pages up to 8192 required')
    levels = pages.bit_length()-1
    parts = dict(carry=K*5*4, page=PAGE*ROW.size, node=NODE, accumulators=54*16,
                 registers=64*64, peaks=K*sum(stride(h) for h in range(levels)))
    check(sum(parts.values()) <= LIMIT, 'scratch exceeded')
    return parts


def store(peak, h, carry):
    """Write one count followed by four signed fields, little-endian by bin."""
    n, b, width = stride(h), 16+h, 1 << (7+h)
    mask = (1 << b)-1
    for i in range(K):
        j = 5*i
        count = carry[j]
        check(0 <= count <= width, 'count out of range')
        x = 0
        for k in range(j+4, j, -1):
            s = carry[k]
            check(-128*count <= s <= 128*count, 'sum out of range')
            x = (x << b) | (s & mask)
        x = (x << (8+h)) | count
        peak[i*n:(i+1)*n] = x.to_bytes(n, 'little')


def absorb(peak, h, carry):
    """Read directly into the live right child. No decoded left histogram."""
    n, b = stride(h), 16+h
    mask, sign = (1 << b)-1, 1 << (b-1)
    cmask = (1 << (8+h))-1
    for i in range(K):
        x = int.from_bytes(peak[i*n:(i+1)*n], 'little')
        if not x:
            continue
        j = 5*i
        carry[j] += x & cmask
        x >>= 8+h
        for k in range(j+1, j+5):
            carry[k] += ((x & mask) ^ sign)-sign
            x >>= b


def read128(acc, i):
    return int.from_bytes(acc[16*i:16*i+16], 'little', signed=True)


def write128(acc, i, x):
    acc[16*i:16*i+16] = x.to_bytes(16, 'little', signed=True)


def encode(carry, m, acc, node):
    """Directly produce the original H-Tight record, including padding."""
    for j in range(54):
        write128(acc, j, 0)
    lo, hi, vlo, vhi = 129, -129, 129, -129
    for i in range(K):
        j = 5*i
        if not carry[j]:
            continue
        key = i-128
        lo, hi = min(lo, key), key
        if carry[j+1] or carry[j+2] or carry[j+3] or carry[j+4]:
            vlo, vhi = min(vlo, key), key
        product = 1
        for r in range(m+1):
            for a in range(5):
                slot = 5*r+a
                write128(acc, slot, read128(acc, slot) + product*carry[j+a])
            product *= key - 16*(2*r-m)
        for a in range(5):
            val = product*carry[j+a]
            slot = 5*(m+1+(val < 0))+a
            write128(acc, slot, read128(acc, slot) + abs(val))
    size = 5*(m+3)
    for i, val in enumerate((lo, hi, vlo, vhi), start=size):
        write128(acc, i, val)
    start = 0
    for i in range(size+4):
        width = 8 if i < 25 else 12 if i < size else 2
        node[start:start+width] = read128(acc, i).to_bytes(width, 'little', signed=True)
        start += width
    check(start == (448 if m == 6 else 508), 'wrong payload size')
    for i in range(start, NODE):
        node[i] = 0


def seal(pages, m, fill, emit, *, root_only=False):
    check(type(m) is int and m in (6, 7), 'degree')
    check(calcsize('i') == 4, '32-bit carry lanes required')
    parts = layout(pages)
    arena = memoryview(bytearray(sum(parts.values())))
    pos = 0
    def reserve(length):
        nonlocal pos
        pos += length
        return arena[pos-length:pos]
    carry = reserve(parts['carry']).cast('i')
    page = reserve(parts['page'])
    node = reserve(parts['node'])
    acc = reserve(parts['accumulators'])
    reserve(parts['registers'])  # logical scalars and I/O control, see review
    peaks = [reserve(K*stride(h)) for h in range(pages.bit_length()-1)]
    check(pos == len(arena), 'arena layout')
    depth = 0
    for i in range(pages):
        for j in range(K*5):
            carry[j] = 0
        check(fill(i, page) == len(page), 'short input page')
        for key, a, b, c, d in ROW.iter_unpack(page):
            check(-128 <= key <= 128 and -128 <= a <= 128 and -128 <= b <= 128 and
                  -128 <= c <= 128 and -128 <= d <= 128, 'illegal tick')
            j = (key+128)*5
            carry[j] += 1
            carry[j+1] += a
            carry[j+2] += b
            carry[j+3] += c
            carry[j+4] += d
        # Before page i, bit h of i denotes the occupied peak of height h.
        h = 0
        while True:
            index = (pages+i) >> h
            if not root_only or index == 1:
                encode(carry, m, acc, node)
                emit(index, node.toreadonly())
            if not (i >> h) & 1:
                if index != 1:
                    store(peaks[h], h, carry)
                break
            absorb(peaks[h], h, carry)
            h += 1
        depth = max(depth, (i+1).bit_count())
    check(sum(carry[5*i] for i in range(K)) == pages*PAGE, 'root mass')
    return dict(pages=pages, peak_count=depth, parts=parts, bytes=len(arena),
                cap=LIMIT, headroom=LIMIT-len(arena), root_only=root_only)
