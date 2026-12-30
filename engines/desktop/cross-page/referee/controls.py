"""Deterministic independent controls. Run with python3 -IBS [ -O ] controls.py."""
import bisect
import collections
import decimal
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import struct
import sys
import time

HERE = Path(__file__).resolve().parent
D = decimal.Decimal
ONE = 1 << 133
ZERO = (0,) * 4
N = 2048
ROW = struct.Struct("<5h")
passed = collections.Counter()


def load_module():
    spec = importlib.util.spec_from_file_location("referee_under_test", HERE / "truth.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m = load_module()


def require(group, condition, detail=None):
    if not condition:
        raise RuntimeError((group, detail))
    passed[group] += 1


def rejects(func, *args, exc=ValueError):
    try:
        func(*args)
    except exc:
        passed["reject_" + exc.__name__] += 1
        return
    raise RuntimeError(("expected exception", exc, func, repr(args)[:100]))


def pack(*groups):
    raw = b"".join(ROW.pack(*row) * count for count, row in groups)
    if len(raw) != 20480:
        raise RuntimeError("incorrect test construction")
    return raw


def bound(value, scale):
    n, d = value.as_integer_ratio()
    return n * scale // d, -((-n * scale) // d)


def f32(word):
    return struct.unpack(">f", struct.pack(">I", word << 16))[0]


def units(word):
    n, d = f32(word).as_integer_ratio()
    return n * ONE // d


grid = tuple(units(word) for word in range(0x3F81))


def nearest(x):
    n, d = x.as_integer_ratio()
    u = abs(n) * ONE
    i = bisect.bisect_left(grid, (u + d - 1) // d)
    indices = [k for k in (i - 1, i) if 0 <= k < len(grid)]
    word = min(indices, key=lambda k: (abs(u - d * grid[k]), k & 1))
    return word | (0x8000 if n < 0 else 0)


def format_checks():
    for word in range(1 << 16):
        if math.isfinite(f32(word)):
            require("decode_finite", m._decode(word) == units(word), word)
        else:
            rejects(m._decode, word)
    for i, (a, b) in enumerate(zip(grid, grid[1:])):
        for s, sign in ((1, 0), (-1, 0x8000)):
            for numerator, expected in ((3*a+b, i), (2*a+2*b, i+(i&1)), (a+3*b, i+1)):
                require("round_below_at_above_midpoint",
                        m._round_word(s * numerator, 4 * ONE) == (expected | sign),
                        (i, s, numerator))
    for a, b in ((1, 100), (1, 3), (0, 8), (1, 1 << 4096), (1 << 4096, 1),
                 ((1 << 105) - 1, 1 << 105), (1, 1 << 2148)):
        u = m._upper_sqrt(a, b)
        if math.isinf(u):
            require("error_bound", a > (1 << 2048) * b)
        else:
            n, d = u.as_integer_ratio()
            require("error_bound", n * n * b >= a * d * d)


def weight_checks():
    # Cross-check every integer code at first precision and selected extreme
    # arguments at every refinement. Decimal.exp is a numerical test oracle.
    with decimal.localcontext() as ctx:
        for bits in m._PRECISIONS:
            ctx.prec = bits // 3 + 48
            codes = range(-2048, 2049) if bits == 192 else (-2048, -1, 0, 1, 2048)
            for h in codes:
                lo, hi = m._weight(h, bits)
                true = (D(h) / 512).exp()
                a, b = true.as_integer_ratio()
                require("decimal_exp_enclosure",
                        0 <= hi-lo <= 2 and lo*b <= a << bits <= hi*b, (bits, h))
                ml, mh = m._weight(-h, bits)
                require("reciprocal_interval", lo*ml <= 1 << (2*bits) <= hi*mh)


def exact_controls():
    raw = pack((N, (0, -128, 0, 1, 100)))
    t = m.reference(raw, 16)
    n = [-128*N, 0, N, 100*N]
    require("exact_sums", t.contains(N, N, n, tuple(n), 1))
    require("exact_sums", not t.contains(N+1, N+3, n, n, 1))
    require("exact_sums", not t.contains(N+1, N, n, n, 1))
    for j in range(4):
        wrong = n.copy()
        wrong[j] -= 1
        require("exact_sums", not t.contains(N, N, wrong, wrong, 1))
    y = [-128, 0, 1, 100]
    require("exact_y", t.contains_y(y, tuple(y), 128))
    require("exact_y", not t.contains_y_at(0, -127, 0, 128))
    require("exact_y", not t.contains_y_at(3, 110, 90, 128))
    require("exact_y", t.closest == (0xBF80, 0, 0x3C00, 0x3F48))
    require("exact_y", t.check(list(t.closest)) == ("PASS", 0.0))
    require("delivery", t.verify("PASS", t.closest) == "PASS")
    require("delivery", t.verify("PASS", ZERO) == "FAIL")
    require("delivery", t.verify("HOLD") == "HOLD")
    for sign, neg in ((1, 0), (-1, 0x8000)):
        t = m.reference(pack((N, (-128, 0, 0, 0, sign*100))), 16)
        for word, expect in ((0x3F33, "FAIL"), (0x3F34, "PASS"),
                             (0x3F35, "PASS"), (0x3F5C, "PASS"), (0x3F5D, "FAIL")):
            verdict, upper = t.check([0, 0, 0, word | neg])
            require("constant_boundary", verdict == expect)
            if word in (0x3F34, 0x3F5C):
                require("constant_boundary", upper == 0.1)
    # A = 32, B = 16(1+t), P = A²-B², R = 2AB, D = A²+B². Varying
    # tick target (100 + 10P/D, 10R/D) stays on the 99-tick boundary.
    moving = [(1280, (-128, 106, 8, 0, 0)), (512, (0, 90, 20, 0, 0)),
              (256, (128, 90, 0, 0, 0))]
    for q in range(-16, 17):
        if q:
            t = m.reference(pack(*moving), q)
            require("moving_boundary", t.check((0x3F46, 0, 0, 0)) == ("PASS", 0.1))
            require("moving_boundary", t.contains_y_at(3, 0, 0))
            require("permutation", m.reference(pack(*moving[::-1]), q).closest == t.closest)
            if abs(q) == 16:
                for step in (-1, 1):
                    expected = "PASS" if step * q < 0 else "FAIL"
                    require("moving_boundary", t.verify("PASS", (0x3F46+step, 0, 0, 0)) == expected)
    tie = pack(*[(256, (k, 100 + (i == 0), 100 + (i != 0),
                        -100 - (i == 0), 127 + (i != 0)))
                 for k in (-128, 128) for i in range(4)])
    t = m.reference(tie, -16)
    require("exact_halfway", t.closest == (0x3F48, 0x3F4A, 0xBF48, 0x3F80))
    require("exact_halfway", t.contains_y((401, 403, -401, 511), (401, 403, -401, 511), 512))
    cancelling = pack(*[(512, (k, s*128, -s, 0, 7*s))
                        for k in (-128, 128) for s in (-1, 1)])
    t = m.reference(cancelling, 16)
    require("cancelled", t.closest == ZERO and t.feasibility == "POSSIBLE")
    require("cancelled", t.check([0x8000] * 4) == ("PASS", 0.0))
    require("cancelled", t.contains(1, 200000, ZERO, ZERO, 1))
    require("cancelled", t.contains_y(ZERO, ZERO))
    for j in range(4):
        words = [0] * 4
        words[j] = 1
        require("cancelled", t.check(words) == ("FAIL", None))
    require("cancelled", t.verify("PASS", [0x7F7F, 0, 0, 0]) == "FAIL")


def difference(order, amplitude):
    # N = amplitude * (exp(q/512) - 1)^order, with exact signed cancellation.
    groups = []
    for i in range(order + 1):
        sign = (-1) ** (order - i)
        n, r = divmod(amplitude * math.comb(order, i), 128)
        groups.append((n, (i, 128*sign, 0, 0, 0)))
        if r:
            groups.append((1, (i, r*sign, 0, 0, 0)))
    groups.append((N-sum(n for n, _ in groups), (0, 0, 0, 0, 0)))
    return pack(*groups)


def tiny_checks():
    for order, a, expected, feasible in ((13, 1, 0, "IMPOSSIBLE"), (13, 2, 1, "IMPOSSIBLE"),
                                         (13, 4, 1, "POSSIBLE"), (17, 1, 0, "IMPOSSIBLE")):
        for q in (-1, 1):
            t = m.reference(difference(order, a), q)
            # For a=2 the two query signs give approximately -0.494 and
            # +0.506 subnormal units, on opposite sides of the midpoint.
            magnitude = 0 if (a == 2 and q < 0) else expected
            closest = (magnitude | (0x8000 if q < 0 else 0), 0, 0, 0)
            require("subnormal", t.closest == closest, (q, order, a))
            require("subnormal", t.feasibility == feasible)
            require("subnormal", t.verify("PASS", ZERO) == "FAIL")
            require("subnormal", t.verify("PASS", closest) == ("PASS" if feasible == "POSSIBLE" else "FAIL"))
            require("subnormal", t.contains_y_at(0, min(0, 2*q), max(0, 2*q), ONE))
            require("subnormal", not t.contains_y_at(0, 0, 0, ONE))
    # Deliberately reduce the cap only on a separate instance of this module.
    limited = load_module()
    limited._PRECISIONS = (24,)
    t = limited.reference(difference(13, 1), 1)
    require("limited_precision", t.closest is None and t.feasibility == "UNDECIDED")
    require("limited_precision", t.check(ZERO) == ("UNCERTAIN", None))
    rejects(t.contains_y_at, 0, 0, 0, exc=ArithmeticError)
    with decimal.localcontext() as ctx:
        ctx.prec = 1500
        t = m.reference(pack((N, (128, 0, 0, 0, 0))), 16)
        for bits in (350, 4608):
            scale = 1 << bits
            lo, hi = bound(D(4).exp() * N, scale)
            if bits == 350:
                require("refined_interval", t.contains(lo, hi, ZERO, ZERO, scale))
                require("refined_interval", not t.contains(0, lo, ZERO, ZERO, scale))
            else:
                rejects(t.contains, lo, hi, ZERO, ZERO, scale, exc=ArithmeticError)
                require("refined_interval", not t.contains(lo, hi, (1,)*4, (2,)*4, scale))


def malformed():
    raw = pack((N, (0, -128, 0, 1, 100)))
    t = m.reference(raw, 1)
    for bad in (raw[1:], raw+b"\0", None, bytearray(raw), memoryview(raw), "x"*20480):
        rejects(m.reference, bad, 1)
    for j in range(5):
        for x in (-129, 129):
            row = [0]*5
            row[j] = x
            rejects(m.reference, raw[:-10]+ROW.pack(*row), 1)
    for bad in (-17, 17, 0, None, True, 1.0, "1"):
        rejects(m.reference, raw, bad)
    for bad in (None, 1, b"1234", "1234", (), ZERO[:3], ZERO+(0,), range(4)):
        rejects(t.check, bad)
        rejects(t.verify, "PASS", bad)
        rejects(t.contains, 0, 1, ZERO, bad, 1)
        rejects(t.contains_y, bad, ZERO)
    for bad in (True, -1, 65536, 1.0, "2", None, 0x7F80, 0x7F81, 0xFF80, 0xFFFF):
        rejects(t.check, [0, 0, 0, bad])
    for bad in (True, 1.0, "1", None):
        rejects(t.contains, bad, 0, ZERO, ZERO, 1)
        rejects(t.contains_y_at, 3, 0, bad)
    for bad in (0, -1, False, 1.0, None):
        rejects(t.contains, 0, 1, ZERO, ZERO, bad)
        rejects(t.contains_y, ZERO, ZERO, bad)
    for bad in (-1, 4, True, "1", 1.0):
        rejects(t.contains_y_at, bad, -1, 1)
    for status, words in (("PASS", None), ("HOLD", ZERO), ("FAIL", ZERO), ("hold", None), (0, ZERO)):
        rejects(t.verify, status, words)


def dense_decimal():
    # Direct row traversal at a separate precision. No key pooling.
    rng = random.Random(170153)
    scale = 1 << 119
    with decimal.localcontext() as ctx:
        ctx.prec = 120
        for q in range(-16, 17):
            if q == 0:
                continue
            raw = b"".join(ROW.pack(*(rng.randrange(-128, 129) for _ in range(5))) for _ in range(N))
            t = m.reference(raw, q)
            weights = {k: (D(k*q)/512).exp() for k in range(-128, 129)}
            d = D(0)
            n = [D(0)]*4
            for k, *v in ROW.iter_unpack(raw):
                w = weights[k]
                d += w
                for j in range(4):
                    n[j] += w*v[j]
            y = tuple(x/(128*d) for x in n)
            nearest_words = tuple(nearest(x) for x in y)
            require("dense_closest", nearest_words == t.closest, q)
            require("dense_possible", t.feasibility == "POSSIBLE", q)
            dl, dh = bound(d, scale)
            nl, nh = zip(*(bound(v, scale) for v in n))
            yl, yh = zip(*(bound(v, scale) for v in y))
            require("dense_sums", t.contains(dl, dh, nl, nh, scale), q)
            require("dense_sums", not t.contains(dl-1, dl, nl, nh, scale), q)
            require("dense_y", t.contains_y(yl, yh, scale), q)
            for j in range(4):
                require("dense_y", t.contains_y_at(j, yl[j], yh[j], scale))
                require("dense_y", not t.contains_y_at(j, yh[j], yh[j]+1, scale))
                bad = list(nh)
                bad[j] -= 1
                require("dense_sums", not t.contains(dl, dh, nl, bad, scale))
            for factor in ("-1", "0", ".89", ".90", ".91", "1", "1.09", "1.10", "1.11"):
                words = tuple(nearest(D(factor)*x) for x in y)
                err2 = sum((D(units(w))/ONE-x)**2 for w,x in zip(words,y))/sum(x*x for x in y)
                verdict, upper = t.check(words)
                expected = "PASS" if 100*err2 <= 1 else "FAIL"
                require("dense_gate", verdict == expected, (q,factor))
                require("dense_upper", D.from_float(upper)**2 >= err2, (q, factor, upper))


def run():
    if os.sched_getaffinity(0) != {1}:
        raise RuntimeError("run the controls with taskset -c 1")
    start = time.process_time()
    for fn in (format_checks, weight_checks, exact_controls, tiny_checks, malformed, dense_decimal):
        fn()
    receipt = {
        "result": "PASS",
        "checks": dict(passed),
        "total": sum(passed.values()),
        "synthetic": True,
        "source_sha256": {name:hashlib.sha256((HERE/name).read_bytes()).hexdigest()
                          for name in ("truth.py", "controls.py")},
        "runtime": {"python": sys.version, "linux": os.uname().release, "machine": os.uname().machine,
                    "cpu_affinity": sorted(os.sched_getaffinity(0)), "isolated": sys.flags.isolated,
                    "optimize": sys.flags.optimize, "no_site": sys.flags.no_site,
                    "dont_write_bytecode": sys.flags.dont_write_bytecode,
                    "cpu_seconds": round(time.process_time()-start, 6)}
    }
    print(json.dumps(receipt, indent=2, sort_keys=True))


def throughput():
    """Single-worker sizing diagnostic, including cache initialization."""
    started = time.process_time()
    rng = random.Random(2057)
    raws = [b"".join(ROW.pack(*(rng.randrange(-128, 129) for _ in range(5)))
                    for _ in range(N)) for _ in range(64)]
    setup = time.process_time() - started
    timings = []
    checksums = []
    for strategy in ("regroup_per_request", "default", "default_plus_immediate_recheck"):
        for cache in (m._reference, m._weight, m._grouped):
            cache.cache_clear()
        digest = hashlib.sha256()
        started = time.process_time()
        wall = time.monotonic()
        hits = 0
        for raw in raws:
            for q in range(-16, 17):
                if q == 0:
                    continue
                if strategy == "regroup_per_request":
                    m._grouped.cache_clear()
                t = m.reference(raw, q)
                words = t.closest
                if t.feasibility != "POSSIBLE" or t.verify("PASS", words) != "PASS":
                    raise RuntimeError("unexpected outcome in sizing diagnostic")
                if strategy == "default_plus_immediate_recheck":
                    other = m.reference(raw, q)
                    if other.verify("PASS", words) != "PASS":
                        raise RuntimeError("inconsistent recheck")
                    hits += 1
                digest.update(struct.pack("<4H", *words))
        timings.append(dict(strategy=strategy, queries=2048, rechecks=hits,
                            cpu_seconds=round(time.process_time()-started, 6),
                            wall_seconds=round(time.monotonic()-wall, 6),
                            grouped_cache_hits=m._grouped.cache_info().hits,
                            reference_cache_hits=m._reference.cache_info().hits,
                            weight_cache_misses=m._weight.cache_info().misses))
        checksums.append(digest.hexdigest())
    if len(set(checksums)) != 1:
        raise RuntimeError("sizing diagnostic checksum mismatch")
    print(json.dumps(dict(timings=timings, closest_sha256=checksums[0],
                          data_setup_cpu_seconds=round(setup, 6),
                          affinity=sorted(os.sched_getaffinity(0)), python=sys.version,
                          source_sha256={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest()
                                         for name in ("truth.py", "controls.py")}),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    if sys.argv[1:] == ["--throughput"]:
        throughput()
    elif sys.argv[1:]:
        raise SystemExit("usage: controls.py [--throughput]")
    else:
        run()
