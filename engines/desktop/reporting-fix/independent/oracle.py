"""Independent V72.3 reporting oracle for the pinned archived CPU population.

Usage: python3 -IBS oracle.py Lantern-Desktop-Exact-Referee.1.zip NEW
No submitted code is run. All grades derive from the original BF16 inputs and
actual widened return words. A mismatch or unresolved interval stops the run.
"""
import csv
import hashlib
import io
import json
import math
import os
import struct
import sys
import zipfile
from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path

OUTER = "6b13df177aa3444c7db0b6f6aa674562982a08ae9f4fabb64dd581ee2edd5a34"
RC2 = "53ce52df0005f512dd751f6daea23175defe4dfe3baaa435c2ea50a9b7f2a917"
PARENT = "1ce6408ca17d787ced2d14df8c85470f4105c0e30d0034298294f500b9090616"
GRID = "1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a"
RC1 = "bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279"
RAW = "8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66"
V73 = "66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90"
SOURCE = "d88cb24daf2d13e2aa6cab8ef7607140c6e1ac888e408b53c4b60d680bd834f7"
MODES = ("FP64", "FP32", "BF16")


def require(cond, why):
    if not cond:
        raise ValueError(why)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pinned(b, expected):
    require(sha(b) == expected, "wrong digest, expected " + expected)
    return b


def members(data, digest, root, count, wanted):
    """Read the selected data, hash every member and check the complete inventory."""
    with zipfile.ZipFile(io.BytesIO(pinned(data, digest))) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) == count, "member count")
        manifest = root + "SHA256SUMS"
        entries = z.read(manifest).decode("ascii").splitlines()
        refs = {root + s[66:]: s[:64] for s in entries if s[64:66] == "  "}
        require(len(entries) == len(refs) == count - 1, "inventory length")
        require(set(refs) | {manifest} == set(names), "inventory coverage")
        take = {}
        for k, expected in refs.items():
            b = pinned(z.read(k), expected)
            if k[len(root):] in wanted:
                take[k[len(root):]] = b
        return [take[k] for k in wanted]


def load(p):
    base, v73 = members(p.read_bytes(), OUTER, "Lantern-Desktop-Exact-Referee.1/", 108, [
        "inputs/Lantern-Desktop-rc2-Evidence.1.zip",
        "inputs/Lantern_V72_3_RealKV_FasterThanDense_Lean4_2026-12-28.zip"])
    cu, = members(v73, V73, "", 97, ["gpu_v72_3/lantern_v72_3_gpu.cu"])
    pinned(cu, SOURCE)
    sub, = members(base, RC2, "Lantern-Desktop-rc2-Evidence.1/", 189, [
        "inputs/Lantern-rc2-resume.1.zip"])
    grid, rc1 = members(sub, PARENT, "Lantern-rc2-resume.1/", 163, [
        "inputs/LanternInputs-20261227T193738Z-21105ae574e3ef96.zip",
        "inputs/Lantern-Evidence-Auditor-v1.3.0-rc1.zip"])
    dat, wire, ids = members(grid, GRID, "", 8, [
        "payload/inputs.dat", "payload/wire.bin", "payload/fixtures.csv"])
    raw, = members(rc1, RC1, "Lantern-Evidence-Auditor-v1.3.0-rc1/", 78, [
        "evidence/raw.txt"])
    return dat, wire, list(csv.DictReader(io.StringIO(ids.decode("ascii")))), pinned(raw, RAW)


def ceiling(x):
    return -(-x.numerator // x.denominator)


@lru_cache(None)
def exp_minus(g):
    """Outward rational interval for exp(-g). No floating exp or log."""
    require(g >= 0, "negative gap")
    if not g:
        return Q(1), Q(1)
    if g >= 1400:
        return Q(0), Q(1, 1 << 1400)   # e > 2
    x = g / 4096
    # Positive Taylor terms through power 36; next term and geometric tail.
    a = t = Q(1)
    for i in range(1, 37):
        t = t * x / i
        a += t
    b = a + (t * x / 37) / (1 - x / 38)
    d = 1 << 192
    lo, hi = (a * d) // 1, ceiling(b * d)
    for _ in range(12):
        lo = lo * lo // d
        hi = (hi * hi + d - 1) // d
    require(hi >= lo >= d, "exp order")
    return Q(d, hi), Q(d, lo)


@lru_cache(None)
def rn_exp(g):
    """Certify the binary64 rounded value by its open rounding cell."""
    lo, hi = exp_minus(Q(g))
    r = float(lo)
    left = (Q(math.nextafter(r, -math.inf)) + Q(r)) / 2
    right = (Q(math.nextafter(r, math.inf)) + Q(r)) / 2
    require(left < lo <= hi < right, "ambiguous binary64 exponential")
    return r


@lru_cache(None)
def bf16(bits):
    x = struct.unpack("<f", struct.pack("<I", bits << 16))[0]
    require(math.isfinite(x), "nonfinite BF16")
    return x


def reference(frame):
    a = tuple(map(bf16, struct.unpack("<16960H", frame)))
    q = [(i, Q(x), x) for i, x in enumerate(a[:64]) if x]
    k, v = a[64:64*133], a[64*133:]
    axes = sorted({i % 64 for i, x in enumerate(v) if x})
    real = []
    host = []
    # Each omitted product has a zero query and a finite key.
    for t in range(132):
        exact, serial = Q(0), 0.
        for j, x, f in q:
            y = k[64*t + j]
            exact += x * Q(y)
            serial += f * y
        real.append(exact)
        host.append(serial)

    m = max(real)
    weights = [exp_minus(m - s) for s in real]
    d0 = sum(w[0] for w in weights)
    d1 = sum(w[1] for w in weights)
    require(0 < d0 <= d1, "denominator")
    intervals = {}
    for j in axes:
        a0 = a1 = Q(0)
        for (w0, w1), x in zip(weights, v[j::64], strict=True):
            if x:
                a0 += (w0 if x > 0 else w1) * Q(x)
                a1 += (w1 if x > 0 else w0) * Q(x)
        endpoints = (a0/d0, a0/d1, a1/d0, a1/d1)
        intervals[j] = min(endpoints), max(endpoints)

    # Legacy model of the host calculation, not a native run. Preserve row order.
    m = max(host)
    w = [rn_exp(m - s) for s in host]
    denom = 0.
    for x in w:
        denom += x
    point = [0.] * 64
    for i, value in enumerate(w):
        p = value / denom
        for j in axes:
            point[j] += p * v[64*i+j]
    squares = 0.
    for x in point:
        squares += x*x
    return intervals, point, math.sqrt(squares)


def distance2(a, b):
    require(a <= b, "reversed coordinate")
    return max(0, a, -b)**2, max(abs(a), abs(b))**2


def exact_vote(z, intervals):
    # Coordinatewise square bounds. There is no epsilon, proxy or zero shortcut.
    lo_t = hi_t = lo_e = hi_e = Q(0)
    for j, f in enumerate(z):
        if j not in intervals and f == 0:
            continue
        a, b = intervals.get(j, (Q(0), Q(0)))
        u, v = distance2(a, b)
        lo_t += u
        hi_t += v
        u, v = distance2(Q(f)-b, Q(f)-a)
        lo_e += u
        hi_e += v
    if 100 * hi_e <= lo_t:
        return "PASS"
    if 100 * lo_e > hi_t:
        return "FAIL"
    raise ArithmeticError("uncertain vote")


def legacy_vote(z, point, norm):
    squares = 0.
    for actual, target in zip(z, point, strict=True):
        diff = actual - target
        squares += diff * diff
    e = math.sqrt(squares)
    return "PASS" if (e / norm if norm > 0 else e) <= (0.10 + 1e-12) else "FAIL"


def octets(field, size):
    v = bytes.fromhex(field.decode("ascii"))
    require(len(v) == size, "word length")
    return v


def call(line, i, mode, switch):
    fields = line.split()
    require(len(fields) == 21 and fields[0] == b"R", "return shape")
    require(list(map(int, fields[1:4])) == [i, mode, switch], "return key")
    ok, path = map(int, fields[4:6])
    require(path in (0, 1, 2, 3) and ok == int(path != 3), "status")
    require(list(map(int, fields[6:10])) == [int(j == path) for j in range(4)], "route")
    if not ok:
        require(fields[19:] == [b"-", b"-"], "refusal contains output")
        return None, None
    octets(fields[19], 512)
    b = octets(fields[20], 512)
    z = struct.unpack("<64d", b)
    for val in z:
        require(math.isfinite(val), "nonfinite output")
        if mode:
            f = struct.pack(">f", val)
            require(struct.unpack(">f", f)[0] == val and (mode == 1 or f[2:] == bytes(2)), "wrong precision")
    return z, sha(b)


def stream(dat, wire, ids, raw):
    require(len(dat) == 4 + 618 * 33920 and struct.unpack_from("<I", dat)[0] == len(ids) == 618, "inputs")
    offset = 0
    src = io.BytesIO(raw)
    for i in range(618):
        marker, index, query, stored = src.readline().split()
        require(marker == b"I" and int(index) == i, "frame order")
        frame = octets(stored, 33920)
        require(frame == dat[4+i*33920:4+(i+1)*33920], "data match")
        q = octets(query, 256)
        require(q == b"".join(b"\0\0"+frame[j:j+2] for j in range(0,128,2)), "query match")
        packets = bytearray()
        for t in range(8):
            marker, f, seq, size, data = src.readline().split()
            require(marker == b"P" and (int(f), int(seq)) == (i, t), "packet order")
            part = b"" if data == b"-" else octets(data, int(size))
            require(int(size) == len(part), "packet length")
            packets += struct.pack("<I", len(part)) + part
        require(wire[offset:offset+len(packets)] == packets, "wire match")
        record = dict(index=str(i), stored_sha256=sha(frame), query_sha256=sha(q),
                      wire_sha256=sha(packets), wire_offset=str(offset), wire_bytes=str(len(packets)))
        require(ids[i] == record, "fixture identity")
        offset += len(packets)
        intervals, point, norm = reference(frame)
        for mode in range(3):
            for switch in (1,0):
                line = src.readline()
                z, zsha = call(line, i, mode, switch)
                exact = legacy = "REFUSAL"
                cause = None
                if z is not None:
                    exact = exact_vote(z, intervals)
                    legacy = legacy_vote(z, point, norm)
                    if exact == "FAIL" and legacy == "PASS":
                        tiny = Q(1, 1 << 540)
                        if (not any(z) and norm == 0
                            and any(a > 0 or b < 0 for a,b in intervals.values())
                            and all(-tiny < a <= b < tiny for a,b in intervals.values())):
                            cause = "squares_zero" if any(point) else "reference_zero"
                        else:
                            cause = "other"
                yield dict(index=i, mode=MODES[mode], fallback=switch,
                           stored_sha256=record["stored_sha256"], raw_sha256=sha(line),
                           z_sha256=zsha, exact=exact, legacy=legacy, miss_cause=cause,
                           query_sha256=record["query_sha256"], wire_sha256=record["wire_sha256"])
        for tag in (b"W", b"U", b"U", b"U"):
            meta = src.readline().split()
            require(meta[0] == tag and int(meta[1]) == i, "frame boundary")
    require(not src.read(1) and offset == len(wire), "wire or capture trailing bytes")


def write(p, data):
    with p.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    require(p.read_bytes() == data, "write verification")


def summary(rows, ledger):
    require(len(rows) == len({r["raw_sha256"] for r in rows})
            == len({(r["index"],r["mode"],r["fallback"]) for r in rows}) == 3708, "scope")
    misses = [r for r in rows if (r["exact"], r["legacy"]) == ("FAIL", "PASS")]
    concat = b"".join(bytes.fromhex(r["raw_sha256"]) for r in misses)
    return dict(original_zip_sha256=OUTER, capture_sha256=RAW, source_sha256=SOURCE,
                oracle_sha256=sha(ledger), calls=len(rows),
                exact_counts=dict(Counter(r["exact"] for r in rows)),
                exact_then_legacy=dict(Counter(r["exact"]+"/"+r["legacy"] for r in rows)),
                miss_count=len(misses), miss_indices=len({r["index"] for r in misses}),
                missed_settings=len({(r["stored_sha256"],r["mode"],r["fallback"]) for r in misses}),
                miss_causes=dict(Counter(r["miss_cause"] for r in misses)),
                misses_by_mode_switch=dict(Counter(r["mode"]+"/"+str(r["fallback"]) for r in misses)),
                ordered_missed_raw_hashes_sha256=sha(concat), candidate_executions=0,
                interpretation="Serial host reporting model on archived rc1 returns, independent exact references")


def main(src, out):
    require(sys.float_info.mant_dig == 53 and sys.float_info.rounds == 1, "requires nearest binary64")
    require(not out.exists() and not out.is_symlink(), "use an absent output directory")
    rows = list(stream(*load(src)))
    ledger = b"".join((json.dumps(r, sort_keys=True, separators=(",",":"))+"\n").encode() for r in rows)
    out.mkdir(mode=0o700)
    write(out/"oracle.jsonl", ledger)
    write(out/"summary.json", (json.dumps(summary(rows, ledger), indent=2, sort_keys=True)+"\n").encode())


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: oracle.py VERIFIED_INPUT_ZIP NEW")
    os.umask(0o077)
    main(*map(Path, sys.argv[1:]))

