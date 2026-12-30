"""Independent offline Trim32 checker against raw rows and the ordinary Lens/Port ROM.

No candidate implementations imported. See README.md for integration and tests.
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_path = Path(__file__).resolve().parents[1] / "port_audit" / "port_ref.py"
_spec = spec_from_file_location("_trim_port", _path)
_port = module_from_spec(_spec)
_spec.loader.exec_module(_port)
_lens = _port._lens
_scalar = _port._scalar
_queries = _port._QUERIES
verify_rom = _port.verify_rom
vote = _port.vote
__all__ = ("layout", "verify_rom", "vote", "original")


def _check(condition, detail):
    if not condition:
        raise ValueError(detail)


def _signed(data):
    return int.from_bytes(data, "little", signed=True)


def _minimal(data):
    """Remove only redundant most significant sign-extension bytes."""
    width = len(data)
    while width > 1 and data[width - 1] == (255 if data[width - 2] & 128 else 0):
        width -= 1
    return width


def _growth(width, split, lengths):
    """Return the greatest positive legal extension, or 0 if there is none."""
    if not lengths:
        return 0
    branch_limit = 42 if width >= 14 else 13
    for d in range(15, 0, -1):
        if width + d <= branch_limit and split + sum(1+b+d for b in lengths) <= 512:
            return d
    return 0


def _peel(buf):
    n, w, meta = buf[:3]
    d, mask = divmod(meta, 16)
    flags = int.from_bytes(buf[3:7], "little")
    _check(n == flags.bit_count(), "inconsistent mark count")
    active = [j for j in range(4) if not (mask & (1 << j))]
    stride, expected = _port._geometry(len(active), n)
    _check(w == expected, "invalid Port width")
    split = 7 + (32-n)*stride
    count = len(active)*n
    cursor = split
    head = bytearray(buf[:split])
    head[2] = mask
    lengths = []
    extra = {}
    if d:
        _check(count and w + d <= (42 if w >= 14 else 13), "invalid extension")
        cursor += count
    for index, q in enumerate(_queries):
        if flags & (1 << index):
            tails = [0]*4
            for i in active:
                b = buf[split+len(lengths)] if d else w
                _check(1 <= b <= w and cursor+b+d <= 512, "field overflow")
                low = buf[cursor:cursor+d]
                top = buf[cursor+d:cursor+d+b]
                minimum = _minimal(top)
                _check(not d or b == minimum, "unnecessary sign bytes")
                lengths.append(minimum)
                x = _signed(top)
                y = _signed(low+top)
                _check(y // (1 << (8*d)) == x, "inconsistent truncation")
                head.extend(x.to_bytes(w, "little", signed=True))
                tails[i] = int.from_bytes(low, "little")
                cursor += d+b
            if d:
                extra[q] = tails
    _check(len(lengths) == count and d == _growth(w, split, lengths),
           "noncanonical length allocation")
    _check(cursor <= 512 and not any(buf[cursor:]), "nonzero padding")
    return bytes(head).ljust(15872, b"\0"), d, active, extra


def original(packet):
    """Recover the old packet for diagnostics. The caller must still run layout()."""
    return _peel(_scalar._block(packet, 15872, "packet"))[0]


def _tail(c, numerator, mass, base, d):
    """Verify one base floor, then compute only its low extension digits."""
    rem = _lens._limited((numerator << (126+base)) - _lens._mul(c, mass))
    _check(0 <= rem < mass, "base remainder")
    return _lens._limited(rem << (8*d)) // mass


def layout(raw, packet, rom):
    """Verify every byte and return {q: [(tuple(centers), F, radius, mask), ...]}.

    The first box is the exact Port32 box. A second box is available only for
    an extended marked query. Gate radius is zero on masked lanes. The offline
    checker uses the original 69,649-byte ROM even for a paired implementation.
    """
    data = _scalar._block(raw, 20480, "raw")
    table = _scalar._block(rom, 69649, "ROM")
    prior, d, active, extra = _peel(_scalar._block(packet, 15872, "packet"))
    boxes = {q: [box] for q, box in _port.layout(data, prior, table).items()}
    if not d:
        return boxes
    groups = _scalar._group(data)
    weights, inc = _lens._rom_data(table)
    lookup = dict(zip(_scalar._PRODUCTS, weights, strict=True))
    for q, tails in extra.items():
        values, base, radius, mask = boxes[q][0]
        if prior[1] >= 14:
            mass, nums = _lens._high_moments(q, groups, inc)
        else:
            mass, nums = _lens._moments((lookup[k*q], row) for k, row in groups.items())
        extended = [0]*4
        for j in active:
            if _tail(values[j], nums[j], mass, base, d) != tails[j]:
                raise ValueError(f"incorrect residual at q={q}, lane {j}")
            extended[j] = _lens._limited((values[j] << (8*d)) + tails[j], 511)
        boxes[q].append((tuple(extended), base+8*d, radius, mask))
    return boxes
