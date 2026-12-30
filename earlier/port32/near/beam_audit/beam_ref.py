"""Independent integer checkers for Beam32, Round32 and Shelf32."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from itertools import product

_spec = spec_from_file_location("_lens_reference",
                                Path(__file__).resolve().parents[1] / "lens_audit" / "lens_ref.py")
_lens = module_from_spec(_spec)
_spec.loader.exec_module(_lens)
_scalar = _lens._scalar
verify_rom = _lens.verify_rom
_Q = _lens._Q


def _squared(x):
    return _lens._mul(x, x)


def vote(centers, F, radius, mask):
    """Literal box gate with bounded products, also usable on the Lens32 boxes."""
    c = tuple(centers)
    if len(c) != 4 or any(type(a) is not int for a in (*c, F, radius, mask)):
        raise ValueError("expected four integer centers and integer metadata")
    if F < 1 or F > 330 or radius < 0 or not 0 <= mask < 16:
        raise ValueError("invalid scale, radius or mask")
    if any(a and mask & (1 << i) for i, a in enumerate(c)):
        raise ValueError("a masked lane has a nonzero center")
    words, points = zip(*(_scalar._nearest(a, F) for a in c), strict=True)
    active = tuple(i for i in range(4) if not mask & (1 << i))
    if not active:
        return words, "YES"
    if all(abs(c[i]) + radius <= 1 << (F - 1) for i in active):
        return words, "IMPOSSIBLE"
    lower = sum(_squared(_lens._mul(10, max(0, abs(c[i] - points[i]) - radius)))
                for i in active)
    upper = sum(_squared(abs(c[i]) + radius) for i in active)
    if _lens._limited(lower) > _lens._limited(upper):
        return words, "IMPOSSIBLE"
    for signs in product((-radius, radius), repeat=len(active)):
        lhs = rhs = 0
        for i, shift in zip(active, signs):
            z = c[i] + shift
            lhs = _lens._limited(lhs + _squared(_lens._mul(10, z - points[i])))
            rhs = _lens._limited(rhs + _squared(z))
        if lhs > rhs:
            return words, "HOLD"
    return words, "YES"


def _geometry(a, n):
    stride = 1 + a
    width = min(42, (505 - (32 - n) * stride) // (a * n)) if n else 0
    return stride, width


def _ordinary(block, active, mask, mass, vector, q, rounded):
    mags = tuple((abs(v) << 130) // mass for v in vector)
    h = max(0, max(mags).bit_length() - 7)
    if rounded and h and max(mags) >= (255 << (h - 1)):
        h += 1
    if block[0] != h:
        raise ValueError(f"incorrect ordinary shift at q={q}")
    centers = [0] * 4
    for lane, byte in zip(active, block[1:], strict=True):
        m = mags[lane] >> h
        if rounded and h:
            m += (mags[lane] >> (h - 1)) & 1
        if (byte & 127) != m or (byte >> 7) != int(vector[lane] < 0):
            raise ValueError(f"incorrect ordinary field at q={q}, lane={lane}")
        center = m << h
        if h and not rounded:
            center += 1 << (h - 1)
        centers[lane] = -center if byte & 128 else center
    radius = 1 + (1 << (h - 1)) if h else 2
    return tuple(centers), 4, radius, mask


def _beam(buf, active, mask, groups, inc, low, marks, rounded):
    a, n = len(active), len(marks)
    stride, width = _geometry(a, n)
    flags = sum(1 << i for i, q in enumerate(_Q) if q in marks)
    if buf[:3] != bytes([n, width, mask]) or int.from_bytes(buf[3:7], "little") != flags:
        raise ValueError("incorrect compact header or flags")
    split = 7 + (32 - n) * stride
    end = split + n * a * width
    if end > 512 or any(buf[end:]):
        raise ValueError("compact overflow or nonzero padding")
    boxes = {}
    for i, q in enumerate(_Q):
        special_before = (flags & ((1 << i) - 1)).bit_count()
        if q in marks:
            pos = split + special_before * a * width
            data = buf[pos:pos + a * width]
            mass, vector = (_lens._high_moments(q, groups, inc) if width >= 14 else low[q])
            boxes[q] = _lens._marked(data, width, mass, vector, active, mask, q)
        else:
            pos = 7 + (i - special_before) * stride
            mass, vector = low[q]
            boxes[q] = _ordinary(buf[pos:pos + stride], active, mask, mass, vector, q, rounded)
    return boxes


def _shelf(buf, mask, groups, inc, low, marks):
    boxes = {}
    for page in range(11):
        record = buf[512 * page:512 * (page + 1)]
        count = min(3, 32 - 3 * page)
        if any(record[count * 170:]):
            raise ValueError(f"nonzero Shelf32 record padding on page {page}")
        for slot in range(count):
            q = _Q[3 * page + slot]
            field = record[170 * slot:170 * (slot + 1)]
            marked = q in marks
            if field[0] != mask or field[1] != int(marked):
                raise ValueError(f"incorrect Shelf32 header at q={q}")
            mass, vector = (_lens._high_moments(q, groups, inc) if marked else low[q])
            frac = 330 if marked else 102
            centers = []
            for lane, v in enumerate(vector):
                pos = 2 + 42 * lane
                value = int.from_bytes(field[pos:pos + 42], "little", signed=True)
                if value != _lens._limited(v << (126 + frac)) // mass:
                    raise ValueError(f"incorrect Shelf32 field at q={q}, lane={lane}")
                centers.append(value)
            boxes[q] = tuple(centers), frac, 2, mask
    if any(buf[11 * 512:]):
        raise ValueError("nonzero Shelf32 trailing packet padding")
    return boxes


def layout(raw, packet, rom, label):
    """Validate every byte and return q -> (centers, F, radius, mask)."""
    if label not in ("Beam32", "Round32", "Shelf32"):
        raise ValueError("label must be Beam32, Round32 or Shelf32")
    groups = _scalar._group(_scalar._block(raw, 20480, "raw"))
    buf = _scalar._block(packet, 15872, "packet")
    weights, increment = _lens._rom_data(_scalar._block(rom, 69649, "ROM"))
    table = dict(zip(_scalar._PRODUCTS, weights, strict=True))
    active = tuple(i for i in range(4) if any(row[i + 1] for row in groups.values()))
    mask = 15 ^ sum(1 << i for i in active)
    low, marks = {}, set()
    for q in _Q:
        mass, vector = _lens._moments((table[q * k], row) for k, row in groups.items())
        low[q] = mass, vector
        peak = max(map(abs, vector))
        if mass <= (peak << 128) and (peak << 126) < (mass << 4):
            marks.add(q)
    if label in ("Beam32", "Round32"):
        return _beam(buf, active, mask, groups, increment, low, marks, label == "Round32")
    return _shelf(buf, mask, groups, increment, low, marks)
