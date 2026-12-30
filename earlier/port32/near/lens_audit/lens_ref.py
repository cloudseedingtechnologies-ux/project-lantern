"""Independent scalar checker for Lens32 protocol 1. Integer arithmetic only."""

from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

# Load only the previous independent checker, regardless of the caller's imports.
_spec = spec_from_file_location("_scalar_reference",
                                Path(__file__).resolve().parents[1] / "finite_audit" / "verify.py")
_scalar = module_from_spec(_spec)
_spec.loader.exec_module(_scalar)
vote = _scalar.vote

_Q = _scalar._QUERIES
_SCALE = 1 << 480
_WEIGHT_END = 69410
_INC_END = 69471


def _limited(value, bits=1023):
    if value.bit_length() > bits:
        raise ArithmeticError(f"magnitude exceeds {bits} bits")
    return value


def _mul(a, b):
    return _limited(_limited(a, 511) * _limited(b, 511))


def _increment():
    """Use the exact rational partial sum through degree 39."""
    a = d = 1
    for j in range(1, 40):
        a = _mul(a, j << 9) + 1
        d = _mul(d, j << 9)
    # The entire positive omitted tail is less than the last included term 1/d.
    low = _limited(a << 480) // d
    high = _limited((a + 1) << 480) // d
    if low != high:
        raise ArithmeticError("Taylor sum does not force the Q480 increment")
    return low


@lru_cache(maxsize=1)
def _rom_data(data):
    legacy = data[:_WEIGHT_END].ljust(69649, b"\x00")
    weights = _scalar._validated_weights(legacy)
    inc = int.from_bytes(data[_WEIGHT_END:_INC_END], "little")
    if inc != _increment():
        raise ValueError("incorrect Q480 increment")
    if any(data[_INC_END:]):
        raise ValueError("nonzero Lens32 ROM padding")
    return weights, inc


def verify_rom(rom):
    """Validate the rank table, all 1,913 Q250 weights, Q480 increment and padding."""
    _rom_data(_scalar._block(rom, 69649, "ROM"))
    return True


def _moments(weighted_rows):
    moments = [0] * 5
    for weight, row in weighted_rows:
        for j, coeff in enumerate(row):
            moments[j] = _limited(moments[j] + _mul(weight, coeff))
    return moments[0], tuple(moments[1:])


def _high_moments(q, groups, increment):
    """Walk projected occupied keys, applying the step also to empty bins."""
    step = _SCALE
    for _ in range(abs(q)):
        step = _mul(step, increment) >> 480
    ordered = sorted(groups, reverse=q < 0)
    prev = ordered[0]
    weight = _SCALE
    entries = []
    for key in ordered:
        for _ in range(abs(key - prev)):
            weight = _mul(weight, step) >> 480
        entries.append((weight, groups[key]))
        prev = key
    return _moments(entries)


def _geometry(active_count, marks):
    stride = (20 * active_count + 7) // 8
    width = (min(42, (477 - (32 - marks) * stride) // (active_count * marks))
             if marks else 0)
    return stride, width


def _ordinary(data, mass, vector, active, mask, q):
    fields = int.from_bytes(data, "little")
    centers = [0] * 4
    highest = 0
    for lane in active:
        field = fields & 0xFFFFF
        fields >>= 20
        v = vector[lane]
        m, rem = divmod(abs(v) << 130, mass)
        h = max(m.bit_length() - 12, 0)
        u = m >> h
        if rem or (u << h) != m:
            u |= 1
        expected = (int(v < 0) << 19) | (h << 12) | u
        if field != expected:
            raise ValueError(f"incorrect ordinary field for q={q}, lane={lane}")
        centers[lane] = (-u if v < 0 else u) << h
        highest = max(highest, h)
    if fields:
        raise ValueError(f"ordinary high padding bits set for q={q}")
    return tuple(centers), 4, 2 << highest, mask


def _marked(data, width, mass, vector, active, mask, q):
    frac = min(330, 8 * width - (5 if width <= 13 else 6))
    centers = [0] * 4
    for j, lane in enumerate(active):
        field = data[width * j:width * (j + 1)]
        center = int.from_bytes(field, "little", signed=True)
        expected = _limited(vector[lane] << (frac + 126)) // mass
        if center != expected:
            raise ValueError(f"incorrect marked field for q={q}, lane={lane}")
        centers[lane] = center
    return tuple(centers), frac, 2, mask


def layout(raw, packet, rom):
    """Validate all bytes and return a dictionary q -> (centers, F, radius, mask)."""
    groups = _scalar._group(_scalar._block(raw, 20480, "raw"))
    buf = _scalar._block(packet, 15872, "packet")
    weights, increment = _rom_data(_scalar._block(rom, 69649, "ROM"))
    table = dict(zip(_scalar._PRODUCTS, weights, strict=True))
    active = tuple(i for i in range(4) if any(g[i + 1] for g in groups.values()))
    mask = 15 ^ sum(1 << i for i in active)
    low, marks = {}, set()
    for q in _Q:
        mass, vector = _moments((table[q * k], g) for k, g in groups.items())
        low[q] = mass, vector
        peak = max(map(abs, vector)) << 126
        if (peak << 2) >= mass and peak < (mass << 4):
            marks.add(q)
    n = len(marks)
    stride, width = _geometry(len(active), n)
    if buf[:3] != bytes([n, width, mask]):
        raise ValueError("incorrect mark count, field width or global mask")
    split = 35 + (32 - n) * stride
    marked_size = width * len(active)
    end = split + n * marked_size
    if end > 512 or any(buf[end:]):
        raise ValueError("payload overflow or nonzero packet padding")
    ordinary_pos, marked_pos = 35, split
    regular_tag, special_tag = 0, 32
    result = {}
    for i, q in enumerate(_Q):
        if q in marks:
            if buf[3 + i] != special_tag:
                raise ValueError(f"incorrect marked tag for q={q}")
            mass, vector = (_high_moments(q, groups, increment)
                            if width >= 14 else low[q])
            field = buf[marked_pos:marked_pos + marked_size]
            result[q] = _marked(field, width, mass, vector, active, mask, q)
            marked_pos += marked_size
            special_tag += 1
        else:
            if buf[3 + i] != regular_tag:
                raise ValueError(f"incorrect ordinary tag for q={q}")
            mass, vector = low[q]
            field = buf[ordinary_pos:ordinary_pos + stride]
            result[q] = _ordinary(field, mass, vector, active, mask, q)
            ordinary_pos += stride
            regular_tag += 1
    return result
