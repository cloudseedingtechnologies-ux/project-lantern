"""Direct rational fixtures from the raw stream. Tests only, no reader imports."""
from pathlib import Path
from fractions import Fraction
from struct import iter_unpack
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"port_audit"), str(HERE.parent/"lens_audit")]
from test_port import fixture as port_bytes, geometry, polynomial_rows
from fixture import ROM, QUERIES, values_for, raw, random_rows, difference


def put(x, n):
    return x.to_bytes(n, "little", signed=True)


def narrow(x):
    return (max(x, ~x).bit_length()+8)//8


def build(data, force=None):
    """Direct row-wise maker of actual Trim32 bytes. 'force' is only for rejection controls."""
    rows = list(iter_unpack("<5h", data))
    original = port_bytes(rows)
    n, w, mask = original[:3]
    a = 4-mask.bit_count()
    stride, test_w = geometry(a,n)
    if w != test_w:
        raise ArithmeticError("Port geometry")
    if n == 0:
        return original, original
    flags = int.from_bytes(original[3:7],"little")
    split = 7 + stride*(32-n)
    f = 8*w-(6 if w>=14 else 5)
    keys, *cols = zip(*rows, strict=True)
    cols = [col for i,col in enumerate(cols) if not (mask & (1<<i))]
    scaled = []
    for i,q in enumerate(QUERIES):
        if flags & (1<<i):
            values = values_for(keys,cols,q,w>=14)
            scaled.extend(v*2**f for v in values)
    sizes = bytes(narrow(x//1) for x in scaled)
    m = len(sizes)
    d = max(0,min(15,(42 if w>=14 else 13)-w,(512-split-m-sum(sizes))//m))
    if force is not None:
        d = force
    if d == 0:
        return original, original
    out = bytearray(original[:split])
    out[2] |= d<<4
    out.extend(sizes)
    for b,v in zip(sizes,scaled,strict=True):
        out.extend(put(v*256**d//1,b+d))
    if len(out)>512:
        raise ArithmeticError("invalid byte budget")
    return original, bytes(out).ljust(15872,b"\0")
