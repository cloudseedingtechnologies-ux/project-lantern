"""Independent integer check of represented mass on fixed synthetic model boxes."""
import hashlib
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

INPUT = {
    "model-frames.jsonl": "ec4af3f67ab02519a2344343631033977dadd1f21b886a12e3c76aa222245d5d",
    "scaled-weights.json": "f0a0248f438a9485f938b2631f13c6e3f76f7a30201ad65ec8dc19005848317d",
    "mass-summary.json": "54becee77f6de4e248d3d63c1101de603e354dd3b808f4cadbfde17789d6d0bf",
    "masses.jsonl": "e134e9d6c0ac10b44066edfddf3a7e18a12c2af247598c42f3a36eb932f762ae",
}
K = 94548 + 1074
ONE = 1 << K
MODES = ("public_direct", "public_radius", "scaled_direct", "scaled_radius")
VARIANTS = ("sequential", "grouped")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def units(bits, e=0):
    """Positive finite binary64 or zero times 2**e, in units of 2**-K."""
    b, m = divmod(int(bits, 16), 1 << 52)
    check(len(bits) == 16 and 0 <= b < 2047, "bad binary64 field")
    return ((1 << 52 if b else 0) + m) << (K + e - 1074 + max(b - 1, 0))


def represented(x, e=0):
    # The binary64 coefficient has at most 53 significant bits.
    return 0 <= x <= units("7fefffffffffffff", e) and x % (
        1 << max(K + e - 1074, x.bit_length() - 53)) == 0


def recorded(q, e=0):
    a, _, b = q.partition("/")
    value, remainder = divmod(int(a) << (K + e), int(b or 1))
    check(remainder == 0, "inexact rational conversion")
    return value


def pair(x):
    if x == 0:
        return ["0", 0]
    shift = (x & -x).bit_length() - 1
    return [str(x >> shift), shift - K]


def box(key, mode, classes, projections):
    scaled = mode.startswith("scaled")
    data = classes[key] if scaled else projections[key]
    e = data["scale_pow2"] if scaled else 0
    lo, hi, mid, rad = (units(data[s + ("_hex" if scaled else "")], e)
                        for s in ("lower", "upper", "mid", "radius"))
    if mode.endswith("radius"):
        lo, hi = max(0, mid - rad), min(ONE, mid + rad)
    check(0 <= lo <= mid <= hi <= ONE, "box or supplied center")
    return lo, hi, mid, e


def prove(keys, mode, classes, projections):
    (n, head), *tails = keys
    k = {1: 53, 2: 54, 131: 60}[n]
    step = ONE >> k
    lo, hi, mid, e = box(head, mode, classes, projections)
    check(e == 0 and lo >= step << 52, "winner spacing bound")
    a = b = 0
    mass = n * mid
    for count, key in tails:
        l, h, c, scale = box(key, mode, classes, projections)
        check(represented(l, scale) and represented(h, scale) and h > 0,
              "tail extrema must be representable with a positive upper bound")
        if mode.startswith("scaled"):
            check(l >= units("0010000000000000", scale), "scaled tail coefficient")
        a += count * l
        b += count * h
        mass += count * c
    check(0 <= a <= b and 2 * b < step, "tiny-tail inequality")
    # Strictly positive real witness with all ties preserved.
    check(n * lo <= ONE - b <= n * hi, "real witness")
    q, r = divmod(1 << k, n)
    x, y = q * step, (q + bool(r)) * step
    check(lo <= x <= y <= hi and represented(x) and represented(y), "winner witness")
    check((n - r) * x + r * y == ONE, "winner witness sum")
    if r:
        check((n, r) == (131, 45) and r * step - a < (n - r) * step + a,
              "winner tie residue")
        check(r * step - b > 0, "winner tie lower distance")
    check(abs(mass - ONE) >= a, "supplied residual bound")
    status = "above" if mass > ONE else "below" if mass < ONE else "equal"
    return mass, {"min_abs_error": pair(a), "tail_max": pair(b),
                  "supplied": status, "represented_unit": a == 0}


def run(src):
    data = {}
    for name, digest in INPUT.items():
        raw = (src / name).read_bytes()
        check(hashlib.sha256(raw).hexdigest() == digest, "digest mismatch " + name)
        data[name] = ([json.loads(s) for s in raw.splitlines()]
                      if name.endswith(".jsonl") else json.loads(raw))
    classes = data["scaled-weights.json"]["classes"]
    projections = data["mass-summary.json"]["projection_hex"]
    frames = data["model-frames.jsonl"]
    reports = {(s["variant"], s["index"]): s for s in data["masses.jsonl"]}
    check(len(frames) == 618 and len(reports) == len(data["masses.jsonl"]) == 1236,
          "input lengths")
    check(units("3ff0000000000000") == ONE and units("0000000000000001") == ONE >> 1074
          and units("0000000000000001", -94548) == 1, "decoder controls")
    check(represented(ONE) and not represented(ONE + (ONE >> 53))
          and represented(ONE + (ONE >> 52)), "spacing controls")
    groups = defaultdict(list)
    for i, frame in enumerate(frames):
        check(i == frame["index"], "frame index")
        for variant in VARIANTS:
            rows = frame[variant]["weight_keys"]
            check(rows[0][0] == "0" and sum(c for _, c, _ in rows) == 132, "head key")
            for j, (gap, c, key) in enumerate(rows):
                d = classes[key]
                check((gap == "0") == (j == 0) and c > 0 and gap == d["gap"]
                      and rows[0][1] == d["maxima"], "class mismatch")
            groups[variant, tuple((c, key) for _, c, key in rows)].append(i)
    cases = []
    summary = {v: {m: {s: 0 for s in ("real_positive_unit", "represented_unit",
               "represented_positive_unit", "supplied_above", "supplied_below",
               "supplied_equal")} for m in MODES} for v in VARIANTS}
    for (variant, keys), indices in groups.items():
        case = {"variant": variant, "indices": indices, "count_and_class": keys}
        for mode in MODES:
            mass, result = prove(keys, mode, classes, projections)
            case[mode] = result
            prefix = mode.split("_")[0]
            for i in indices:
                report = reports[variant, i]
                ref = (recorded(report["public_center"]) if prefix == "public" else
                       sum(recorded(q, e) for q, e in report["scaled_center"]))
                check(mass == ref and result["supplied"] == report[prefix + "_status"],
                      "supplied mass mismatch")
            counts = summary[variant][mode]
            counts["real_positive_unit"] += len(indices)
            counts["represented_unit"] += len(indices) * result["represented_unit"]
            # Each row has a tail. Strict positivity implies 0 < T < step.
            counts["supplied_" + result["supplied"]] += len(indices)
        cases.append(case)
    return summary, cases


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python3 -I -B check.py MODEL_DIR NEW_OUT")
    os.umask(0o077)
    source, out = map(Path, sys.argv[1:])
    result, records = run(source)
    out.mkdir(mode=0o700, exist_ok=False)
    with (out / "counts.json").open("x", encoding="utf-8") as f:
        print(json.dumps(result, sort_keys=True, indent=2), file=f)
    with (out / "certificates.jsonl").open("x", encoding="utf-8") as f:
        for record in records:
            print(json.dumps(record, sort_keys=True, separators=(",", ":")), file=f)
