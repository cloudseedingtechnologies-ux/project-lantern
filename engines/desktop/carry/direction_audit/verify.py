"""Offline receiver for the directional extension of a certified Band/Ridge packet.

layout() checks the entire packet against the prior and the physical rows.
third() checks only the additional arithmetic vote. Its Counter covers the
gate and any exclusion test. Scheduling, earlier votes and billing are external.
"""
from pathlib import Path
from runpy import run_path
from struct import unpack

ROOT = Path(__file__).resolve().parents[1]
PLUS = run_path(str(ROOT / "plus_review/audit.py"))
Q, G, T = PLUS["Q"], PLUS["G"], PLUS["T"]
need = Q["need"]

# Read the suffix store as one virtual byte array. A record can cross pages.
_STORE = tuple(range(15472, 15872)) + tuple(
    page * 512 + offset for page in range(30) for offset in range(504, 512)
)


def _restore(packet, restored, at, tag):
    raw = packet[at:at + 28]
    code = raw[26] >> 1
    need(1 <= code <= 96, "direction on a nonsuffix entry")
    n, index, F = (4, code - 1, 192) if code <= 32 else (2, code - 33, 172)
    pos = _STORE[5*n*index:5*n*(index+1)]
    suffix = bytes(packet[k] for k in pos)
    t, mask = 310 + raw[27] // 16, raw[27] % 16
    p = t - 125 + (tag - 506)
    need(310 <= t <= 321 and mask != 15, "ineligible direction")
    d = unpack("<4b", raw[5:9])
    s = max(range(4), key=lambda i: abs(d[i]))
    need(d[s] > 0 and -128 not in d, "invalid signed direction")
    delta = tuple((-1, 0, 1, -2)[(raw[9] >> (2*i)) & 3] for i in range(4))
    need(delta[s] == 0, "pivot correction")
    pivot = int.from_bytes(raw[10:15+n], "little", signed=True)
    M = tuple(pivot * x // d[s] + e for x, e in zip(d, delta, strict=True))
    m = int.from_bytes(suffix[:n] + raw[:5], "little")
    limit = 1 << (39 + 8*n)
    need(m >= limit and all(-limit <= x < limit for x in M), "extended field range")

    # Restore the four signed coarse fields and their unsigned remainders.
    # Mass, routing, metadata and all unused bytes must already match.
    for i, x in enumerate(M, 1):
        lohi = x.to_bytes(n + 5, "little", signed=True)
        restored[at+5*i:at+5*i+5] = lohi[n:]
        for addr, byte in zip(pos[n*i:n*(i+1)], lohi[:n], strict=True):
            restored[addr] = byte
    restored[at+25:at+27] = (p + 512*code).to_bytes(2, "little")

    residue = raw[15+n:25] + suffix[n:]
    modulus = 1 << (8 * len(residue))
    low = int.from_bytes(residue, "little")
    estimate = (pivot << (126 + F + p - t)) // (m * d[s])
    # Signed offset in [-modulus/2, modulus/2), including negative ties.
    A = estimate + (low - estimate + modulus//2) % modulus - modulus//2
    return dict(n=n, F=F, A=A, d=d, s=s, delta=delta, p=p, t=t, m=m, M=M, mask=mask)


def _box(data):
    D = 1 << (133 + data["F"])
    box = [(D, D)]
    for i, x in enumerate(data["d"]):
        center = data["A"] * x
        box.append((0, 0) if data["mask"] & (1 << i) else
                   (128 * (center - 128), 128 * (center + 128)))
    return box


def _physical(rows, q, data):
    groups = T["_project"](rows, q)
    truth = T["_prepared"](groups)
    mask = sum(1 << i for i in range(4) if all(v[i] == 0 for _, _, v in groups))
    need(mask == data["mask"], "zero witness")

    # Direct Q344 projection of each physical row, without applying the mask.
    weights = PLUS["_tables"]()[2]
    a, b = q
    mass = 0
    V = [0] * 4
    for x, y, *values in rows:
        w = weights[2048 + a*x + b*y]
        mass += w
        for i, value in enumerate(values):
            V[i] += value * w
    dl, dh = mass - (1 << 22), mass + (1 << 22)
    lo = tuple(x - (1 << 29) for x in V)
    hi = tuple(x + (1 << 29) for x in V)
    need(dl > 0 and truth.contains(dl, dh, lo, hi, Q["S"]), "Q344 containment")

    A, d, s = data["A"], data["d"], data["s"]
    scale = 1 << (126 + data["F"])
    need(A == (scale * V[s]) // (mass * d[s]), "wrong modular lift")
    for i, x in enumerate(d):
        for den in (dl, dh):
            need((A*x - 128) * den <= lo[i] * scale and
                 hi[i] * scale <= (A*x + 128) * den, "direction misses an endpoint")
    box = _box(data)
    lower, upper = zip(*box[1:])
    need(truth.contains_y(lower, upper, 128 * box[0][0]), "normalized containment")


def layout(rows, prior, packet):
    """Return a mapping from every modified query to its checked decoded fields."""
    need(type(rows) in (tuple, list) and len(rows) == 2048, "physical rows")
    need(all(type(b) in (bytes, bytearray) and len(b) == 15872 for b in (prior, packet)),
         "packet lengths or types")
    restored = bytearray(packet)
    info = {}
    for i, q in enumerate(Q["QUERIES"]):
        at = (i // 18) * 512 + (i % 18) * 28
        tag = int.from_bytes(packet[at+25:at+27], "little") % 512
        if tag >= 504:
            info[q] = _restore(packet, restored, at, tag)
    need(restored == prior, "did not recover the certified packet")
    for q, data in info.items():
        _physical(rows, q, data)
    return info


def third(rows, q, info):
    """Use the full mapping returned by layout() for these same physical rows."""
    need(q in info, "unmodified query")
    data = info[q]
    box = _box(data)
    words, ok, units = G["gate"](box)
    excluded = False
    if ok:
        need(T["reference"](rows, q).check(words)[0] == "PASS", "unsafe delivery")
    else:
        excluded = Q["_exclude"](box, words, data["mask"], units)
        if excluded:
            need(T["reference"](rows, q).feasibility == "IMPOSSIBLE", "unsafe exclusion")
    return box, words, ok, excluded, units
