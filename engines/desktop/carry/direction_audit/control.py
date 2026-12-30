"""Deterministic positive and negative controls for the offline receiver."""
from collections import Counter
from hashlib import sha256
from json import dumps
from math import comb
from pathlib import Path
from runpy import run_path
from struct import pack

HERE = Path(__file__).resolve().parent
CHECK = run_path(str(HERE / "verify.py"))
Q, layout, third = CHECK["Q"], CHECK["layout"], CHECK["third"]
ROM, AXIS, WEIGHTS = CHECK["PLUS"]["_tables"]()
SINGLE = (1, 0)
DIRECTION = (2, -2, -1, 0)


def check(condition, reason):
    if not condition:
        raise AssertionError(reason)


def rows_for(d, slope, sign=1, off_line=False):
    # Split each binomial coefficient into legal physical rows.
    rows = []
    for j in range(14):
        left = comb(13, j)
        while left:
            chunk = min(left, 128 // max(map(abs, d)))
            left -= chunk
            coeff = sign * (-1)**(13-j) * chunk
            rows.append((j, slope*j, *(coeff*x for x in d)))
    rows.extend([(0, 0, 0, 0, 0, 0)] * (2048 - len(rows)))
    if off_line:
        rows[-1] = (0, 1, 0, 0, 0, 0)
    return rows


def record(q):
    page, index = divmod(Q["INDEX"][q], 18)
    return 512*page + 28*index


def positions(code):
    n = 4 if code < 33 else 2
    start = 5*n*(code - (1 if n == 4 else 33))
    addrs = [15472 + k if k < 400 else 512*((k-400)//8) + 504 + (k-400)%8
             for k in range(start, start + 5*n)]
    return n, addrs


def isolated_prior(rows, code, d):
    # Populate a single ordinary record and its five exact Band limbs.
    # Surrounding cells are inert bytes, so this is a wire fixture only.
    n, pos = positions(code)
    totals = [0]*5
    for x, y, *values in rows:
        for i, z in enumerate((1, *values)):
            totals[i] += z * AXIS[2048+x] * AXIS[2048]
    mass, *nums = [x >> 124 for x in totals]
    t = mass.bit_length() - 40
    p = max(map(abs, nums)).bit_length() - 39
    mask = sum(1 << i for i, z in enumerate(d) if not z)
    at = record(SINGLE)
    old = bytearray(15872)
    for j, z in enumerate([mass, *nums]):
        shift = p if j else t
        high = z >> shift
        low = (z >> (shift - 8*n)) % (256**n)
        old[at+5*j:at+5*j+5] = high.to_bytes(5, "little", signed=j > 0)
        addr = pos[n*j]
        old[addr:addr+n] = low.to_bytes(n, "little")
    old[at+25:at+28] = bytes((p, 2*code, 16*(t-310) + mask))
    return bytes(old)


def encode_controls(rows, old, d):
    """Encode the prescribed direction for each selected fixture address."""
    new = bytearray(old)
    expected = {}
    s = d.index(max(map(abs, d)))
    for q in Q["QUERIES"]:
        at = record(q)
        code = old[at+26] >> 1
        if not code:
            continue
        check(code <= 96, "fixture needs Band suffixes")
        n, pos = positions(code)
        F, width = (172, 16) if n == 2 else (192, 22)
        p, t = old[at+25], 310 + (old[at+27] >> 4)
        c = p - t + 125
        check(-2 <= c <= 5, "fixture tag")
        fields = []
        for i in range(5):
            high = int.from_bytes(old[at+5*i:at+5*i+5], "little", signed=i > 0)
            limb = int.from_bytes(old[pos[i*n]:pos[i*n]+n], "little")
            fields.append(high * 256**n + limb)
        m, *M = fields
        delta = tuple(x - M[s]*y//d[s] for x, y in zip(M, d, strict=True))
        check(all(-2 <= e <= 1 for e in delta), "fixture correction")
        mass = pivot = 0
        for x, y, *values in rows:
            w = WEIGHTS[2048 + q[0]*x + q[1]*y]
            mass += w
            pivot += w * values[s]
        A = (pivot << (126 + F)) // (mass * d[s])
        residue = (A % (256**width)).to_bytes(width, "little")
        new[at+5:at+9] = pack("4b", *d)
        new[at+9] = sum(((e+1) % 4) << (2*i) for i, e in enumerate(delta))
        new[at+10:at+15+n] = M[s].to_bytes(n+5, "little", signed=True)
        new[at+15+n:at+25] = residue[:10-n]
        for k, byte in zip(pos[n:], residue[10-n:], strict=True):
            new[k] = byte
        new[at+25:at+27] = (506 + c + 512*code).to_bytes(2, "little")
        expected[q] = dict(n=n, F=F, A=A, d=d, s=s, delta=delta, p=p, t=t,
                           m=m, M=tuple(M), mask=old[at+27] & 15)
    check(layout(rows, old, old) == {}, "unchanged layout")
    checked = layout(rows, old, new)
    check(checked == expected, "receiver fields")
    return bytes(new), checked


def votes(rows, info):
    counts = Counter()
    for q, data in info.items():
        box, words, ok, bad, units = third(rows, q, info)
        check(type(units) is Counter and len(words) == 4 and not (ok and bad), "vote")
        check(box[0] == (2**(133 + data["F"]),)*2, "normalized denominator")
        counts["YES" if ok else "IMPOSSIBLE" if bad else "HOLD"] += 1
    return dict(counts)


def full_controls():
    # Only the full controls use the previous Band builder as a source.
    band = run_path(str(HERE.parent / "band/layers.py"))
    result = {}
    for d, slope, expected in ((DIRECTION, 0, {"IMPOSSIBLE": 62}),
                               ((0, 12, 4, -8), 2, {"YES": 22})):
        rows = rows_for(d, slope, off_line=True)
        old, meta = band["build"](rows, ROM)
        new, info = encode_controls(rows, old, d)
        check(len(info) == meta["covered"] and votes(rows, info) == expected, "Band control")
        result[meta["kind"]] = dict(old=sha256(old).hexdigest(), new=sha256(new).hexdigest(),
                                    extra_votes=expected)
    return result


def reject(rows, old, new):
    try:
        layout(rows, old, new)
    except ValueError as exc:
        return str(exc)
    raise AssertionError("accepted corrupt fixture")


def bit_flips(rows, old, new, code):
    at = record(SINGLE)
    _, pos = positions(code)
    altered = bytearray(new)
    reasons = Counter()
    locations = [*range(at, at+28), *pos, 0, 15472, 15871]
    check(len(set(locations)) == len(locations), "repeated test address")
    for addr in locations:
        for bit in range(8):
            altered[addr] ^= 1 << bit
            reasons[reject(rows, old, altered)] += 1
            altered[addr] ^= 1 << bit
    check(sum(reasons.values()) == 8 * len(locations), "mutation count")
    return dict(reasons)


def special_controls(rows, old, new, info):
    # Only the nonpivot changes. The direct modular coefficient stays fixed.
    for last, reason in [((0, 0, 0, 0, 1, 0), "direction misses an endpoint"),
                         ((0, 0, 0, 0, 0, 1), "zero witness")]:
        check(reject(rows[:-1] + [last], old, new) == reason, "physical-row perturbation")
    # Test all two-bit correction values on hypothetical prior integers.
    at = record(SINGLE)
    n, pos = positions(22)
    for correction in (-2, -1, 0, 1):
        prior = bytearray(old)
        altered = bytearray(new)
        z = -info[SINGLE]["M"][0] + correction
        prior[at+10:at+15] = (z >> (8*n)).to_bytes(5, "little", signed=True)
        for addr, byte in zip(pos[2*n:3*n], (z % (256**n)).to_bytes(n, "little"), strict=True):
            prior[addr] = byte
        altered[at+9] = (altered[at+9] & ~12) | (((correction+1) % 4) << 2)
        decoded = layout(rows, prior, altered)[SINGLE]
        check(decoded["delta"][1] == correction and decoded["M"][1] == z, "cyclic correction")
    # Bypass layout deliberately to exercise the arithmetic HOLD branch only.
    for F in (172, 192):
        dummy = {SINGLE: dict(F=F, A=(10 << F)//11, d=(1, 0, 0, 0), mask=14)}
        check(votes(rows, dummy) == {"HOLD": 1}, "boundary arithmetic")


def main():
    result = dict(full=full_controls(), isolated=0, rejections={})
    for code in (96, 22, 33, 1):
        for d, sign, outcome in ((DIRECTION, 1, "IMPOSSIBLE"), ((0, 8, -4, 8), -1, "YES"),
                                 ((16, 0, 8, -4), 1, "YES"), ((0, 0, 0, 1), -1, "IMPOSSIBLE")):
            rows = rows_for(d, 0, sign)
            old = isolated_prior(rows, code, d)
            new, info = encode_controls(rows, old, d)
            check(votes(rows, info) == {outcome: 1}, "single entry")
            result["isolated"] += 1
            if code in (96, 22) and d == DIRECTION:
                result["rejections"][code] = bit_flips(rows, old, new, code)
                if code == 22:
                    special_controls(rows, old, new, info)
    result["rejected_bits"] = sum(sum(c.values()) for c in result["rejections"].values())
    check(result["rejected_bits"] == 736, "total rejections")
    print(dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
