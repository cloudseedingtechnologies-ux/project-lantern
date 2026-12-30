"""Independent Port32 scalar packet and ROM validation, using integers only.

This is an offline witness checker. It accepts all 2,048 physical rows and
a full packet. It does not use a producer and does not consult trial data.
"""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_path = Path(__file__).resolve().parents[1] / "lens_audit" / "lens_ref.py"
_spec = spec_from_file_location("_port_lens_reference", _path)
_lens = module_from_spec(_spec)
_spec.loader.exec_module(_lens)
_scalar = _lens._scalar
_QUERIES = _scalar._QUERIES
verify_rom = _lens.verify_rom
vote = _scalar.vote
__all__ = ("layout", "verify_rom", "vote")


def _geometry(a, n):
    if not 0 <= a <= 4 or not 0 <= n <= 32 or (not a and n):
        raise ValueError("invalid active-lane or mark count")
    stride = (18 * a + 7) // 8
    remaining = 512 - 7 - (32 - n) * stride
    width = min(42, remaining // (a * n)) if n else 0
    if n and width < 3:
        raise ArithmeticError("insufficient packet capacity")
    return stride, width


def _is_marked(mass, nums):
    # 1/4 <= 2^126 max |V_i|/mass < 16.
    return mass <= (max(map(abs, nums)) << 128) < (mass << 6)


def _decode_field(field, mass, v):
    """Validate a jammed coordinate using its inverse image, without encoding it."""
    if not 0 <= field < (1 << 18) or (field >> 17) != int(v < 0):
        raise ValueError("invalid ordinary field or sign")
    h = (field >> 10) & 127
    m = field & 1023
    numerator = _lens._limited(abs(v) << 129)
    unit = _lens._limited(mass << h)
    if numerator >= (unit << 10) or (h and numerator < (unit << 9)):
        raise ValueError("noncanonical ordinary exponent")
    # An even integer is attained exactly. An odd integer m receives
    # every input strictly between its even neighbors m-1 and m+1.
    gap = numerator - _lens._mul(m, unit)
    valid = abs(gap) < unit if m & 1 else gap == 0
    if not valid:
        raise ValueError("incorrect jammed mantissa")
    return (-m if v < 0 else m) << h, h


def _ordinary(data, mass, nums, active, mask):
    fields = int.from_bytes(data, "little")
    centers = [0] * 4
    high = 0
    for lane in active:
        fields, code = divmod(fields, 1 << 18)
        centers[lane], h = _decode_field(code, mass, nums[lane])
        high = max(high, h)
    if fields:
        raise ValueError("nonzero unused ordinary bits")
    return tuple(centers), 3, 2 << high, mask


def _marked(data, width, mass, nums, active, mask):
    frac = 8 * width - 5 if width <= 13 else min(330, 8 * width - 6)
    centers = [0] * 4
    for pos, lane in enumerate(active):
        start = width * pos
        c = int.from_bytes(data[start:start+width], "little", signed=True)
        # Verify floor by its half-open defining interval, also for c < 0.
        lhs = _lens._limited(nums[lane] << (126 + frac))
        rem = _lens._limited(lhs - _lens._mul(c, mass))
        if not 0 <= rem < mass:
            raise ValueError("incorrect marked floor")
        centers[lane] = c
    return tuple(centers), frac, 2, mask


def layout(raw, packet, rom):
    """Return q -> ((c0,c1,c2,c3), F, radius, mask) in ascending query order.

    Coordinate units are 2**(-133-F). The common integer radius applies
    only to unmasked lanes. Mask bits force exact zero centers and radii.
    A byte mismatch raises ValueError. Arithmetic premises are checked.
    """
    groups = _scalar._group(_scalar._block(raw, 20480, "raw"))
    buf = _scalar._block(packet, 15872, "packet")
    weights, inc = _lens._rom_data(_scalar._block(rom, 69649, "ROM"))
    lookup = dict(zip(_scalar._PRODUCTS, weights, strict=True))
    mask = sum(1 << i for i in range(4)
               if all(g[i+1] == 0 for g in groups.values()))
    active = tuple(i for i in range(4) if not mask & (1 << i))
    moments = {}
    flags = 0
    for idx, q in enumerate(_QUERIES):
        moments[q] = _lens._moments((lookup[key*q], row) for key, row in groups.items())
        if _is_marked(*moments[q]):
            flags |= 1 << idx
    n = flags.bit_count()
    stride, width = _geometry(len(active), n)
    if tuple(buf[:3]) != (n, width, mask) or int.from_bytes(buf[3:7], "little") != flags:
        raise ValueError("incorrect count, width, mask or query flags")
    split = 7 + (32-n) * stride
    size = len(active) * width
    end = split + n * size
    if end > 512 or any(buf[end:]):
        raise ValueError("record overflow or nonzero packet padding")
    boxes = {}
    for idx, q in enumerate(_QUERIES):
        earlier = (flags & ((1 << idx) - 1)).bit_count()
        try:
            if flags & (1 << idx):
                off = split + size * earlier
                mass, nums = (_lens._high_moments(q, groups, inc) if width >= 14
                              else moments[q])
                boxes[q] = _marked(buf[off:off+size], width, mass, nums, active, mask)
            else:
                off = 7 + stride * (idx - earlier)
                boxes[q] = _ordinary(buf[off:off+stride], *moments[q], active, mask)
        except ValueError as exc:
            raise ValueError(f"q={q}: {exc}") from exc
    return boxes
