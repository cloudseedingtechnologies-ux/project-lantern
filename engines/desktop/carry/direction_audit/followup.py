"""Deterministic offline controls for orthogonal.py and moments.py."""
from collections import Counter
from json import dumps
from math import comb
from pathlib import Path
from random import Random
from runpy import run_path

HERE = Path(__file__).resolve().parent
MOMENTS = run_path(str(HERE / "moments.py"))
PROJECTED = MOMENTS["ORTHO"]
BASE = PROJECTED["BASE"]
CONTROL = run_path(str(HERE / "control.py"))
BAND = run_path(str(HERE.parent / "band/layers.py"))
ROM, W, check = CONTROL["ROM"], CONTROL["WEIGHTS"], CONTROL["check"]
Q, G, T = BASE["Q"], BASE["G"], BASE["T"]
QUERY = (1, 0)


def proposal(data):
    """Recover the original suffix proposal, irrespective of earlier verdicts."""
    def interval(x, p, error):
        step = 1 << (p - 8*data["n"])
        return x*step-error, (x+1)*step+error-1
    box = [interval(data["m"], data["t"], Q["DM"])]
    for i, x in enumerate(data["M"]):
        box.append((0, 0) if data["mask"] & (1 << i) else interval(x, data["p"], Q["DN"]))
    return G["gate"](box)[0]


def physical_vote(rows, q, info):
    words = proposal(info[q])
    receiver = MOMENTS if "j" in info[q] else PROJECTED
    verdict, _ = receiver["vote"](q, info, words)
    truth = T["reference"](rows, q)
    if verdict == "YES":
        check(truth.check(words)[0] == "PASS", "physical delivery")
    elif verdict == "IMPOSSIBLE":
        check(truth.feasibility == "IMPOSSIBLE", "physical exclusion")
    return verdict


def perturbation(slope, r, t):
    """At key (h, slope*h), add [z^h](z-1)^r(1+z)^t only in component 0."""
    rows = []
    for h in range(r+t+1):
        main = 4*(-1)**(13-h)*comb(13, h) if h <= 13 else 0
        extra = sum((-1)**(r-i)*comb(r, i)*comb(t, h-i)
                    for i in range(max(0, h-t), min(h, r)+1))
        x, y = main + extra, main
        while x or y:
            u, v = max(-128, min(128, x)), max(-128, min(128, y))
            rows.append((h, slope*h, u, v, 0, 0))
            x -= u
            y -= v
    check(len(rows) <= 2047, "fixture capacity")
    rows.extend([(0, 0, 0, 0, 0, 0)] * (2047 - len(rows)))
    rows.append((0, 1, 0, 0, 0, 0))
    return rows


def write_field(packet, at, positions, n, A, j=None):
    width = 10 + 3*n - (5 if j is not None else 0)
    field = (A % 256**width).to_bytes(width, "little")
    if j is not None:
        field += j.to_bytes(5, "little")
    packet[at+15+n:at+25] = field[:10-n]
    for addr, byte in zip(positions[n:], field[10-n:], strict=True):
        packet[addr] = byte


def reject(receiver, rows, prior, packet):
    try:
        receiver["layout"](rows, prior, packet)
    except ValueError:
        return
    raise AssertionError("accepted a damaged fixture")


def noncollinear(slope, r, t, expected_j):
    rows = perturbation(slope, r, t)
    prior, _ = BAND["build"](rows, ROM)
    at = CONTROL["record"](QUERY)
    code = prior[at+26] >> 1
    n, pos = CONTROL["positions"](code)
    check(1 <= code <= 96, "suffix needed")
    c = prior[at+25] - (310 + (prior[at+27] >> 4)) + 125
    pivot, second = (int.from_bytes(prior[pos[i*n]:pos[i*n]+n] +
                                     prior[at+5*i:at+5*i+5], "little", signed=True)
                     for i in (1, 2))
    correction = second - pivot
    check(-2 <= correction <= 1, "fixture correction")
    mass = sum(W[2048+row[0]] for row in rows)
    x, y = (sum(row[i]*W[2048+row[0]] for row in rows) for i in (2, 3))
    result = {}
    for receiver, mode, F in ((PROJECTED, 1, 172 if n == 2 else 192),
                              (MOMENTS, 15, 132 if n == 2 else 164)):
        scale = 1 << (126+F)
        A = ((x+y)*scale) // (2*mass)
        old_A = (x*scale) // mass
        check(A != old_A, "expected a nonzero orthogonal component")
        j = None
        if mode == 15:
            j = sum(((z*scale)//mass - A)**2 for z in (x, y)) // (1 << F)
            check(j == expected_j, "physical second moment")
        packet = bytearray(prior)
        packet[at+5:at+9] = bytes((1, 1, 0, 0))
        packet[at+9] = 1 + 4*((correction+1) % 4) + 16 + 64
        packet[at+10:at+15+n] = pivot.to_bytes(n+5, "little", signed=True)
        packet[at+25:at+27] = (506+c-8*mode+512*code).to_bytes(2, "little")
        write_field(packet, at, pos, n, A, j)
        info = receiver["layout"](rows, prior, packet)
        check(set(info) == {QUERY} and info[QUERY]["A"] == A, "projected coefficient")
        check(info[QUERY].get("j") == j and info[QUERY]["F"] == F, "stored moment")
        check(proposal(info[QUERY]) == (1, 1, 0, 0), "original proposal")
        check(physical_vote(rows, QUERY, info) == "YES", "expected physical YES")
        for wrong in (old_A, A+1):
            changed = packet.copy()
            write_field(changed, at, pos, n, wrong, j)
            reject(receiver, rows, prior, changed)
        changed = packet.copy()
        if j is None:
            changed[at+25:at+27] = (506+c-8*14+512*code).to_bytes(2, "little")
        else:
            write_field(changed, at, pos, n, A, j-1)
        reject(receiver, rows, prior, changed)
        locations = [*range(at, at+28), *pos, 0, 15472, 15871]
        check(len(locations) == len(set(locations)), "unique mutation addresses")
        for addr in locations:
            for bit in range(8):
                packet[addr] ^= 1 << bit
                reject(receiver, rows, prior, packet)
                packet[addr] ^= 1 << bit
        result["moments" if mode == 15 else "projected"] = len(locations)*8
    return dict(code=code, j=expected_j, rejected_bits=result)


def mixed(d, slope, modes):
    """Parallel controls have identical projection and pivot ratios."""
    rows = CONTROL["rows_for"](d, slope, off_line=True)
    prior, _ = BAND["build"](rows, ROM)
    legacy, expected = CONTROL["encode_controls"](rows, prior, d)
    packet = bytearray(legacy)
    for i, (q, data) in enumerate(expected.items()):
        band = i % modes
        at = CONTROL["record"](q)
        tag = int.from_bytes(legacy[at+25:at+27], "little")
        packet[at+25:at+27] = (tag - 8*band).to_bytes(2, "little")
        if band == 15:
            n, pos = CONTROL["positions"](legacy[at+26] >> 1)
            F = 132 if n == 2 else 164
            A = data["A"] >> (data["F"]-F)
            data.update(A=A, F=F, j=0)
            write_field(packet, at, pos, n, A, 0)
        elif band:
            data["e"] = 48 + 8*band
    receiver = MOMENTS if modes == 16 else PROJECTED
    check(receiver["layout"](rows, prior, prior) == {}, "unchanged packet")
    info = receiver["layout"](rows, prior, packet)
    check(info == expected and len(info) >= modes, "mixed packet fields")
    counts = Counter()
    for q, data in info.items():
        if "j" in data or "e" in data:
            counts[physical_vote(rows, q, info)] += 1
        else:
            BASE["third"](rows, q, info)
            counts["legacy"] += 1
    return dict(counts)


def pivot_rule(data, words):
    """Absolute-value formulas in the pivot coordinate."""
    d, s, A, F = (data[key] for key in ("d", "s", "A", "F"))
    if any(w % 32768 > 127 for w in words):
        return "HOLD"
    k = tuple(w if w < 32768 else 32768-w for w in words)
    if any(k[i]*d[s] != k[s]*d[i] for i in range(4)):
        return "HOLD"
    error = 1 << (F-44 if "j" in data else F-data["e"]-1)
    if any(abs(d[i]*A - (k[i] << F)) > (1 << (F-1)) - error for i in range(4)):
        return "HOLD"
    B = abs(99*A*d[s] - (100*k[s] << F))
    R = 198*d[s]
    threshold = (10*k[s] << F)**2
    upper, lower = (B+R)**2, max(0, B-R)**2
    if "j" in data:
        r = sum(x*x for x in d)
        j = data["j"]
        threshold *= r
        upper = upper*r + (9801*d[s]**2*(j+2) << F)
        lower = lower*r + (9801*d[s]**2*max(0, j-1) << F)
    else:
        upper += 9801 << (2*F-2*data["e"])
    return "YES" if upper <= threshold else "IMPOSSIBLE" if lower > threshold else "HOLD"


def synthetic(moments):
    receiver = MOMENTS if moments else PROJECTED
    rng = Random(41108 if moments else 41107)
    counts = Counter()
    fields = (0, 1, 2, 3, 32, 8509882, 1 << 39, (1 << 40)-1) if moments else range(56, 161, 8)
    for F in ((132, 164) if moments else (172, 192)):
        for value in fields:
            def compare(d, A, words):
                s = max(range(4), key=lambda i: abs(d[i]))
                data = dict(d=d, s=s, A=A, F=F)
                data["j" if moments else "e"] = value
                outcome, _ = receiver["vote"](QUERY, {QUERY: data}, words)
                check(outcome == pivot_rule(data, words), "pivot formula disagreement")
                counts[outcome] += 1

            # Exact zero-exclusion and nearest-cell boundaries, including signed zero.
            axis = (1, 0, 0, 0)
            edge = (1 << (F-1)) - (1 << (F-44 if moments else F-value-1))
            for a in (2, 3, edge, edge+1):
                compare(axis, a, (32768, 0, 0, 32768))
            for size in (127, 128):
                compare(axis, size << F, (size, 0, 32768, 0))
                compare(axis, -(size << F), (32768+size, 0, 32768, 0))
            for offset in (range(-10, 11) if moments else (0,)):
                compare(axis, (10 << F)//11 + offset, (1, 0, 0, 0))
                a = (10 << F)//9 + offset
                compare(axis, -a if moments else a, (32769 if moments else 1, 0, 0, 0))
            for _ in range(500 if moments else 200):
                ds = rng.randint(1, 15)
                d = (ds, *(rng.randint(-ds, ds) for _ in range(3)))
                k = rng.randint(-127//ds+1, 127//ds)
                A = (k << F) + rng.randint(-(1 << F)//ds, (1 << F)//ds)
                words = tuple(abs(z*k) + (32768 if z*k < 0 else 0) for z in d)
                compare(d, A, words)
                compare(d, A, words[:2]+(words[2]^1, words[3]))
    check(sum(counts.values()) == (16800 if moments else 11480), "arithmetic count")
    return dict(counts)


def main():
    cases = [((2, -2, -1, 0), 0), ((0, 12, 4, -8), 2),
             ((1, 0, 0, 0), 0), ((8, 4, -8, 0), 2)]
    results = dict(physical=[noncollinear(0, 20, 2, 32), noncollinear(2, 21, 4, 8509882)],
                   mixed={n: [mixed(d, slope, n) for d, slope in cases] for n in (15, 16)},
                   arithmetic=dict(projected=synthetic(False), moments=synthetic(True)))
    print(dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
