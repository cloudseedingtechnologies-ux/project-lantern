"""Deterministic physical serialization of two same-numerator streams."""
from pathlib import Path
import struct,json
HERE=Path(__file__).resolve().parent
def physical(counts,sums):
    rows=bytearray()
    if len(counts)!=256 or len(sums)!=4 or any(len(c)!=256 for c in sums):raise ValueError('layout')
    for k,t in enumerate(counts):
        if t<1 or type(t)!=int:raise ValueError('count')
        c=[divmod(v[k],t) for v in sums]
        for i in range(t):
            row=[k-128]+[a+(i<r) for a,r in c]
            if not all(type(z)==int and -128<=z<=128 for z in row):raise ValueError('range')
            rows.extend(struct.pack('<5h',*row))
    if len(rows)!=20480:raise ValueError('row count')
    return bytes(rows)
def pair():
    d,e,v=json.loads((HERE/'candidate.json').read_bytes())
    return physical(d,v),physical(e,v)
