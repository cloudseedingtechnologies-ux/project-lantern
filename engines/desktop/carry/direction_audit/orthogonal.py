"""Independent mixed-packet check and projected vote.

The prior must be certified for these physical rows. The caller supplies the
original suffix words and handles routing, prior outcomes and metering. Entries
with an e field use vote(). Earlier entries use the frozen receiver's third().

Measure U and k in least-subnormal units. The norm gate is equivalent to
||99 U - 100 k||² <= 100 ||k||². Orthogonal projection is at least as close
as A*d/2^F, so the four component bounds imply residual norm <= 2^-e.
When k is parallel to d, multiply the inequality by 2^(2F) d_s²/||d||².
The residual contribution is then nonnegative and at most (99*2^(F-e))².
"""
from pathlib import Path
from runpy import run_path

BASE = run_path(str(Path(__file__).resolve().with_name("verify.py")))
Q, T, need = BASE["Q"], BASE["T"], BASE["need"]


def _projected(rows, q, data):
    # Group only equal physical logits. All five sums use the direct Q344 table.
    groups = T["_project"](rows, q)
    truth = T["_prepared"](groups)
    weights = BASE["PLUS"]["_tables"]()[2]
    mass = sum(count * weights[h+2048] for h, count, _ in groups)
    V = tuple(sum(v[i] * weights[h+2048] for h, _, v in groups) for i in range(4))
    mask = sum(1 << i for i in range(4) if all(v[i] == 0 for _, _, v in groups))
    need(mask == data["mask"], "projected zero witness")
    dl, dh = mass - (1 << 22), mass + (1 << 22)
    low = tuple(x - (1 << 29) for x in V)
    high = tuple(x + (1 << 29) for x in V)
    need(dl > 0 and truth.contains(dl, dh, low, high, Q["S"]), "projected Q344 enclosure")

    A, d, F, e = data["A"], data["d"], data["F"], data["e"]
    scale = 1 << (126 + F)
    norm2 = sum(x*x for x in d)
    dot = sum(x*y for x, y in zip(d, V, strict=True))
    need(A*norm2*mass <= scale*dot < (A+1)*norm2*mass, "projected floor or lift")

    # Take the signed extrema of the whole numerator box in direction d.
    least = sum(min(x*l, x*h) for x, l, h in zip(d, low, high, strict=True))
    most = sum(max(x*l, x*h) for x, l, h in zip(d, low, high, strict=True))
    radius = 1 << (F - e - 1)
    lower = tuple(A*x - radius for x in d)
    upper = tuple(A*x + radius for x in d)
    for den in (dl, dh):
        need((A-2)*norm2*den <= scale*least and scale*most <= (A+2)*norm2*den,
             "projected coefficient enclosure")
        for i in range(4):
            need(lower[i]*den <= scale*low[i] and scale*high[i] <= upper[i]*den,
                 "projected component enclosure")
    need(truth.contains_y(lower, upper, 1 << (133 + F)), "projected target enclosure")


def layout(rows, prior, packet):
    """Restore every prior byte and check all changed queries of either kind."""
    need(type(rows) in (tuple, list) and len(rows) == 2048, "physical rows")
    need(all(type(b) in (bytes, bytearray) and len(b) == 15872 for b in (prior, packet)),
         "packet lengths or types")
    restored = bytearray(packet)
    info = {}
    for i, q in enumerate(Q["QUERIES"]):
        at = 512*(i // 18) + 28*(i % 18)
        tag = int.from_bytes(packet[at+25:at+27], "little") & 511
        if tag < 392:
            continue
        band = (511 - tag) // 8
        data = BASE["_restore"](packet, restored, at, tag + 8*band)
        if band:
            data["e"] = 48 + 8*band
        info[q] = data
    need(restored == prior, "did not recover the certified packet")
    for q, data in info.items():
        check = _projected if "e" in data else BASE["_physical"]
        check(rows, q, data)
    return info


def vote(q, info, words):
    """Check one projected entry using the four BF16 words from the prior suffix."""
    need(q in info and "e" in info[q], "requires a projected entry")
    need(type(words) is tuple and len(words) == 4 and
         all(type(w) is int and 0 <= w < 65536 for w in words), "BF16 words")
    if any(w % 32768 > 127 for w in words):
        return "HOLD", {"reason": "outside subnormals"}
    k = tuple(w if w < 32768 else 32768 - w for w in words)
    data = info[q]
    d, s, A = data["d"], data["s"], data["A"]
    unit = 1 << data["F"]
    residual = unit >> data["e"]
    for x, z in zip(d, k, strict=True):
        if z*d[s] != k[s]*x:
            return "HOLD", {"reason": "not parallel"}
        if 2*abs(x*A - unit*z) + residual > unit:
            return "HOLD", {"reason": "nearest unconfirmed"}

    # Evaluate the signed endpoints before bounding the square. A zero
    # crossing forces the squared minimum to zero, including exact ties.
    target = unit*k[s]
    left = 99*d[s]*(A-2) - 100*target
    right = 99*d[s]*(A+2) - 100*target
    lower = 0 if left <= 0 <= right else min(left*left, right*right)
    upper = max(left*left, right*right) + (99*residual)**2
    threshold = (10*target)**2
    if upper <= threshold:
        return "YES", {"reason": "upper bound"}
    if lower > threshold:
        return "IMPOSSIBLE", {"reason": "lower bound"}
    return "HOLD", {"reason": "overlap"}
