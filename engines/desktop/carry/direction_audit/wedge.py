"""Independent mixed-packet receiver for the pairwise residual bound.

The earlier packet must be certified for the same physical rows. For each new
entry, layout() also checks the old mass and tick intervals used by the minors.
vote() takes the suffix proposal. The caller handles prior decisions and costs.
All ratios in the vote are exact, including the scale 1/2 at c = -2.
"""
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
from runpy import run_path
from struct import unpack

MOMENTS = run_path(str(Path(__file__).resolve().with_name("moments.py")))
ORTHO, BASE = MOMENTS["ORTHO"], MOMENTS["BASE"]
T, Q, need = MOMENTS["T"], MOMENTS["Q"], MOMENTS["need"]


def _restore(packet, partial, at, tag):
    raw = packet[at:at+28]
    code = raw[26] >> 1
    need(1 <= code <= 96, "pairwise record needs a suffix")
    n, index, width, F = (4, code-1, 2, 136) if code <= 32 else (2, code-33, 3, 106)
    start = 5*n*index
    pos = BASE["_STORE"][start:start+5*n]
    suffix = bytes(packet[k] for k in pos)
    c = tag - 378
    t, mask = 310 + (raw[27] >> 4), raw[27] & 15
    p = t - 125 + c
    need(310 <= t <= 321 and mask != 15, "pairwise eligibility")
    d = unpack("<4b", raw[5:9])
    s = max(range(4), key=lambda i: abs(d[i]))
    need(d[s] > 0 and -128 not in d, "pairwise direction")
    pivot = int.from_bytes(raw[9:14+n], "little", signed=True)
    offset = 14+n
    delta = [0]*4
    for i in range(4):
        if i != s:
            delta[i] = int.from_bytes(raw[offset:offset+width], "little", signed=True)
            offset += width
    M = tuple(pivot*x // d[s] + e for x, e in zip(d, delta, strict=True))
    m = int.from_bytes(suffix[:n] + raw[:5], "little")
    limit = 1 << (39 + 8*n)
    need(m >= limit and all(-limit <= x < limit for x in M), "pairwise extended range")
    for i, z in enumerate(M, 1):
        high, low = divmod(z, 256**n)
        partial[at+5*i:at+5*i+5] = high.to_bytes(5, "little", signed=True)
        for addr, byte in zip(pos[n*i:n*(i+1)], low.to_bytes(n, "little"), strict=True):
            partial[addr] = byte
    partial[at+25:at+27] = (p + 512*code).to_bytes(2, "little")

    field = raw[offset:25] + suffix[n:]
    bits = 64 if n == 2 else 136
    need(8*len(field) == bits, "pairwise field length")
    norm2 = sum(x*x for x in d)
    dot = sum(x*y for x, y in zip(d, M, strict=True))
    estimate = (dot << (F+c+1)) // (norm2*m)
    offset = (int.from_bytes(field, "little") - estimate) % (1 << bits)
    if offset >= 1 << (bits-1):
        offset -= 1 << bits
    return dict(n=n, F=F, A=estimate+offset, d=d, s=s, delta=tuple(delta),
                p=p, t=t, m=m, M=M, mask=mask, wedge=True)


def _physical(rows, q, data):
    # The earlier endpoint routine uses a component radius 2^(-e-1).
    # Here e=19 specifies the fixed 2^-20 check, without adding a wire field.
    ORTHO["_projected"](rows, q, dict(data, e=19))
    bits = 8*data["n"]
    h, g = 1 << (data["p"]-bits), 1 << (data["t"]-bits)
    lo = tuple((x-2)*h for x in data["M"])
    hi = tuple((x+2)*h for x in data["M"])
    m = data["m"]
    need(T["reference"](rows, q).contains((m-2)*g, (m+2)*g, lo, hi, Q["S"]),
         "pairwise source intervals")


def layout(rows, prior, packet):
    """Check the entire packet, returning all modified entries in query order."""
    need(type(rows) in (tuple, list) and len(rows) == 2048, "physical rows")
    need(all(type(b) in (bytes, bytearray) and len(b) == 15872 for b in (prior, packet)),
         "packet lengths or types")
    partial = bytearray(packet)
    new = {}
    for i, q in enumerate(Q["QUERIES"]):
        at = 512*(i // 18) + 28*(i % 18)
        tag = int.from_bytes(packet[at+25:at+27], "little") & 511
        if 376 <= tag <= 383:
            new[q] = _restore(packet, partial, at, tag)
    info = MOMENTS["layout"](rows, prior, partial)
    for q, data in new.items():
        _physical(rows, q, data)
        info[q] = data
    return dict(sorted(info.items()))


def _squares(values):
    lo, hi = min(values), max(values)
    return (0 if lo <= 0 <= hi else min(lo*lo, hi*hi)), max(lo*lo, hi*hi)


def _minors(data):
    """Bound ||d||² times the orthogonal energy by six squared determinants."""
    M, m, d = data["M"], data["m"], data["d"]
    lower = upper = 0
    for i, j in combinations(range(4), 2):
        corners = [d[i]*(M[j]+u) - d[j]*(M[i]+v) for u, v in product((-2, 2), repeat=2)]
        least, most = _squares(corners)
        lower += least
        upper += most
    factor = Fraction(2) ** (126 + data["p"] - data["t"])
    return lower*(factor/(m+2))**2, upper*(factor/(m-2))**2


def vote(q, info, words):
    """Evaluate a pairwise vote using four signed subnormal counts."""
    need(q in info and info[q].get("wedge") is True, "requires a pairwise entry")
    need(type(words) is tuple and len(words) == 4 and
         all(type(w) is int and 0 <= w < 65536 for w in words), "BF16 words")
    if any(w % 32768 > 127 for w in words):
        return "HOLD", {"reason": "outside subnormals"}
    k = tuple(w if w < 32768 else 32768-w for w in words)
    data = info[q]
    d, s, A = data["d"], data["s"], data["A"]
    unit = 1 << data["F"]
    if any(x*k[s] != z*d[s] for x, z in zip(d, k, strict=True)):
        return "HOLD", {"reason": "not parallel"}
    if any(abs(x*A - unit*z) + (unit >> 20) > unit//2 for x, z in zip(d, k, strict=True)):
        return "HOLD", {"reason": "nearest unconfirmed"}

    # Multiply the full norm inequality by r = ||d||². Collinearity makes
    # the projected squared extrema simultaneous in all four coordinates.
    r = sum(x*x for x in d)
    zlo, zhi = _minors(data)
    lower, upper = 9801*zlo, 9801*zhi
    for x, z in zip(d, k, strict=True):
        ends = [Fraction(99*x*(A+u), unit) - 100*z for u in (-2, 2)]
        least, most = _squares(ends)
        lower += r*least
        upper += r*most
    threshold = 100*r*sum(z*z for z in k)
    if upper <= threshold:
        return "YES", {"reason": "upper bound"}
    if lower > threshold:
        return "IMPOSSIBLE", {"reason": "lower bound"}
    return "HOLD", {"reason": "overlap"}
