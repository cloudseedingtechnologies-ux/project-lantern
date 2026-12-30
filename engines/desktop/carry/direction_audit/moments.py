"""Receiver for directional packets carrying a projected coefficient and residual.

The prior must be certified for the same rows. layout() checks every changed
address, including the two earlier formats. vote() takes the caller's suffix
proposal for a record with a j field. Scheduling and metering are external.
"""
from pathlib import Path
from runpy import run_path

ORTHO = run_path(str(Path(__file__).resolve().with_name("orthogonal.py")))
BASE, Q, T, need = ORTHO["BASE"], ORTHO["Q"], ORTHO["T"], ORTHO["need"]


def _restore(packet, partial, at, tag):
    # Restore the shared signed fields and all limbs. The original receiver's
    # inferred coefficient uses a different precision and is replaced below.
    data = BASE["_restore"](packet, partial, at, tag + 120)
    n = data["n"]
    code = packet[at+26] >> 1
    index = code - (1 if n == 4 else 33)
    start = 5*n*index
    pos = BASE["_STORE"][start+n:start+5*n]
    field = packet[at+15+n:at+25] + bytes(packet[k] for k in pos)
    bits, F = (88, 132) if n == 2 else (136, 164)
    need(len(field) * 8 == bits + 40, "moment field width")
    wire = int.from_bytes(field, "little")
    data["F"], data["j"] = F, wire >> bits
    s, m = data["s"], data["m"]
    estimate = (data["M"][s] << (126 + F + data["p"] - data["t"])) // (m * data["d"][s])
    # Pick the unique congruent value in [estimate - half, estimate + half).
    modulus = 1 << bits
    low = wire % modulus
    top = estimate + modulus//2 - 1
    data["A"] = low + ((top - low) // modulus) * modulus
    return data


def _physical(rows, q, data):
    groups = T["_project"](rows, q)
    mask = sum(1 << i for i in range(4) if all(v[i] == 0 for _, _, v in groups))
    need(mask == data["mask"], "moment zero witness")
    truth = T["_prepared"](groups)
    weights = BASE["PLUS"]["_tables"]()[2]
    mass = 0
    V = [0]*4
    a, b = q
    for x, y, *values in rows:
        weight = weights[2048 + a*x + b*y]
        mass += weight
        for i, z in enumerate(values):
            V[i] += weight*z
    dl, dh = mass - (1 << 22), mass + (1 << 22)
    lo = tuple(x - (1 << 29) for x in V)
    hi = tuple(x + (1 << 29) for x in V)
    need(dl > 0 and truth.contains(dl, dh, lo, hi, Q["S"]), "moment Q344 enclosure")

    d, A, j = data["d"], data["A"], data["j"]
    unit = 1 << data["F"]
    scale = unit << 126
    dot = sum(x*y for x, y in zip(d, V, strict=True))
    norm2 = sum(x*x for x in d)
    error = sum(map(abs, d)) << 29
    need(A == (dot*scale) // (norm2*mass), "moment coefficient or lift")
    X = tuple((z*scale) // mass for z in V)
    lower = tuple(x-2 for x in X)
    upper = tuple(x+2 for x in X)
    for den in (dl, dh):
        need((A-2)*norm2*den <= scale*(dot-error) and scale*(dot+error) <= (A+2)*norm2*den,
             "moment coefficient enclosure")
        for i in range(4):
            need(lower[i]*den <= scale*lo[i] and scale*hi[i] <= upper[i]*den,
                 "moment coordinate enclosure")
    need(truth.contains_y(lower, upper, unit << 133), "moment target enclosure")

    w = tuple(x-A*y for x, y in zip(X, d, strict=True))
    need(sum(x*x for x in w) // unit == j, "wrong squared residual")
    need(sum(512*abs(x) + 256**2 for x in w) <= unit, "residual error allowance")
    need(all(abs(x)+2 <= unit >> 44 for x in w), "component allowance")

    # Direct interval check of the second moment. If U is in subnormal units,
    # each unit*(U_i - alpha*d_i) differs from w_i by at most 2+2|d_i|.
    bounds = [(abs(x), 2 + 2*abs(y)) for x, y in zip(w, d, strict=True)]
    minimum = sum(max(0, center-radius)**2 for center, radius in bounds)
    maximum = sum((center+radius)**2 for center, radius in bounds)
    need(max(0, j-1)*unit <= minimum <= maximum <= (j+2)*unit, "residual interval")


def layout(rows, prior, packet):
    """Return the checked mapping for moment, projected and earlier entries."""
    need(type(rows) in (tuple, list) and len(rows) == 2048, "physical rows")
    need(all(type(b) in (bytes, bytearray) and len(b) == 15872 for b in (prior, packet)),
         "packet lengths or types")
    partial = bytearray(packet)
    new = {}
    for i, q in enumerate(Q["QUERIES"]):
        at = 512*(i // 18) + 28*(i % 18)
        tag = int.from_bytes(packet[at+25:at+27], "little") % 512
        if 384 <= tag <= 391:
            new[q] = _restore(packet, partial, at, tag)
    # Leave every other byte to the previous mixed checker. Its full-packet
    # equality test also checks all newly restored cells and their suffixes.
    info = ORTHO["layout"](rows, prior, partial)
    for q, data in new.items():
        _physical(rows, q, data)
        info[q] = data
    return dict(sorted(info.items()))


def vote(q, info, words):
    """Evaluate the four-coordinate norm bounds for one moment record."""
    need(q in info and "j" in info[q], "requires a moment entry")
    need(type(words) is tuple and len(words) == 4 and
         all(type(w) is int and 0 <= w < 65536 for w in words), "BF16 words")
    if any((w & 32767) > 127 for w in words):
        return "HOLD", {"reason": "outside subnormals"}
    k = tuple(BASE["G"]["_unit"](w) for w in words)
    data = info[q]
    d, A, j, s = data["d"], data["A"], data["j"], data["s"]
    unit = 1 << data["F"]
    if any(x*k[s] != z*d[s] for x, z in zip(d, k, strict=True)):
        return "HOLD", {"reason": "not parallel"}
    if any(abs(A*x-unit*z) + (unit >> 44) > unit//2 for x, z in zip(d, k, strict=True)):
        return "HOLD", {"reason": "nearest unconfirmed"}

    # Collinearity makes all nonzero coordinates reach their extrema together.
    # Sum their signed interval squares directly instead of using a pivot ratio.
    lower = 99**2 * max(0, j-1) * unit
    upper = 99**2 * (j+2) * unit
    threshold = 100 * unit**2 * sum(z*z for z in k)
    for x, z in zip(d, k, strict=True):
        left = 99*(A-2)*x - 100*unit*z
        right = 99*(A+2)*x - 100*unit*z
        upper += max(left*left, right*right)
        if left*right > 0:
            lower += min(left*left, right*right)
    if upper <= threshold:
        return "YES", {"reason": "upper bound"}
    if lower > threshold:
        return "IMPOSSIBLE", {"reason": "lower bound"}
    return "HOLD", {"reason": "overlap"}
