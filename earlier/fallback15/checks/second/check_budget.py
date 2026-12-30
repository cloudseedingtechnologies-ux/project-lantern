"""Independent arithmetic checks on two later V72.3-Audit JSONL streams.

Scope is the 15 nonzero, normal-range CPU fallback vectors per device.
No RKV data, producer binaries, device access or reference intervals are used.
Run with Python 3.10+ as check_budget.py [directory-containing-archives].
"""
import json
import math
import re
import struct
import sys
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

AUDIT = "Lantern_V72_4_1_Spectral_DesktopReferee_15FallbackAudit_2026-12-28.zip"
BUILD = "Lantern_V72_2_Build5_Unified_CPU_GPU_2026-12-27.zip"
PINS = {
    AUDIT: "34ae9ea70d2afa93277e950738d7db57e5f9e8da1815cf52bd36857d3fc8573c",
    BUILD: "8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b",
}
DEVICES = {"cth": "NVIDIA GeForce RTX 3080 Ti", "jag": "NVIDIA GeForce RTX 3090"}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verified(path):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == PINS[path.name], "archive digest")
    z = ZipFile(BytesIO(raw))
    entries = [s.split("  ", 1) for s in z.read("SHA256SUMS").decode().splitlines()]
    names = [n for _, n in entries] + ["SHA256SUMS"]
    check(len(names) == len(set(names)) and sorted(names) == sorted(z.namelist()), "inventory")
    for digest, name in entries:
        check(sha256(z.read(name)).hexdigest() == digest, "manifest " + name)
    return z


def decode(words):
    check(len(words) == 64 and all(re.fullmatch("[0-9a-f]{16}", w) for w in words), "words")
    return struct.unpack(">64d", bytes.fromhex("".join(words)))


def nearest_bf16(x):
    # Exact grid rounding, including ties to an even significand. No float32 step.
    check(math.isfinite(x) and 2.0**-126 <= abs(x) < 2.0**127, "outside sampled range")
    grid = F(2) ** (math.frexp(x)[1] - 8)
    return round(F(x) / grid) * grid


def step(x, sign):
    return math.nextafter(x, math.inf * sign)


def directed(x, sign):
    """Ceiling or floor of an exact rational in binary64."""
    y = float(x)
    return step(y, sign) if sign * (x - F(y)) > 0 else y


def norm_guard(values, sign):
    """Independently solve the Build 5 norm inequalities in the sampled range.

    Power-of-two scaling commutes with round-to-nearest and adjacent floats
    here because every nonzero intermediate stays normal. Search for the
    tightest root passing the guarded square test, without Newton iteration.
    """
    sq = 0.0
    for v in values:
        if v:
            check(2.0**-200 < abs(v) < 2.0**200, "norm range")
            sq = directed(F(sq) + F(step(v * v, sign)), sign)
    if not sq:
        return 0.0

    def allowed(t):
        return sign * (step(t * t, -sign) - sq) >= 0

    root = math.sqrt(sq)
    while not allowed(root):
        root = step(root, sign)
    while allowed(step(root, -sign)):
        root = step(root, -sign)
    # Two guarded multiplications by powers of two in upper rescaling.
    return step(step(root, 1), 1) if sign > 0 else max(root, max(map(abs, values)))


def evaluate(a):
    check(a["engine"] == "V72.3-Audit" and a["fmt"] == "BF16", "scope")
    check(a["gpu_certified"] is False and a["gpu_tier"] == 1 and
          a["gpu_poisoned"] is a["gpu_all_v_zero"] is False, "GPU flags")
    check(a["cpu_b5_attempted"] is a["cpu_b5_certified"] is a["delivered"] is True and
          a["final_status"] == "TIER2_CPU_B5_CERT" and all(
              a["cpu_kulisch_" + k] is False for k in ("attempted", "ran", "certified")), "CPU flags")
    g, b = a["gpu_budget"], a["cpu_b5_budget"]
    e, z_gpu = g["E_total_hi"], g["h_norm_lo"]
    w, r, o = (b["b_" + k + "_hi"] for k in ("weight", "arith", "output"))
    check(all(type(v) in (float, int) and math.isfinite(v) and v > 0 for v in (e, z_gpu, w, r, o))
          and b["all_v_zero"] is False, "sampled budget domain")
    check(all(struct.unpack(">f", struct.pack(">f", x))[0] == x for x in (e, z_gpu)), "GPU precision")
    # Strict failure even before rounding upward in GPU float32 multiplication.
    check(11 * F(e) > F(z_gpu), "GPU decline")
    h, z = map(decode, (a["nominal_f64_hex"], a["delivered_f64_hex"]))
    check(all(nearest_bf16(x) == y for x, y in zip(h, z)), "BF16 rounding")
    diff = [abs(F(x) - F(y)) for x, y in zip(h, z)]
    d2, z2 = sum(d*d for d in diff), sum(F(y)**2 for y in z)
    check(d2 <= F(o)**2, "exact output charge")
    # Audit call passes zero for representation and omission. Weight and
    # arithmetic charges are inputs to this check, not independently attested.
    exact_sum = F(w) + F(r) + F(o)
    check((11 * exact_sum)**2 <= z2, "exact threshold")
    widened = [step(float(d), 1) if d else 0.0 for d in diff]
    check(norm_guard(widened, 1) == o, "recomputed output charge")
    z_lo = norm_guard(z, -1)
    total = directed(F(directed(F(w) + F(r), 1)) + F(o), 1)
    lhs = step(11 * total, 1)
    check(11 * exact_sum <= 11 * F(total) <= F(lhs) <= F(z_lo) and F(z_lo)**2 <= z2,
          "outward threshold")
    # Approximate display only. The actual decisions above use exact comparisons.
    return {"gpu_11E_over_zlo": float(11 * F(e) / F(z_gpu)), "cpu_lhs_over_zlo": lhs / z_lo,
            "conversion_norm_over_delivered_norm": math.sqrt(float(d2 / z2)),
            "output_charge": o, "cpu_total_hi": total, "cpu_lhs": lhs, "cpu_zlo": z_lo}


def check_device(records, machine):
    check(len(records) == 626 and all(a["machine"] == machine for a in records), "device")
    selected = {}
    for a in records:
        if a["gpu_certified"] is True:
            continue
        key = a["file"], a["layer"], a["head"]
        check(key not in selected, "duplicate fallback")
        selected[key] = evaluate(a)
    check(len(selected) == 15, "fallback count")
    return selected


def run(folder):
    with verified(folder / BUILD) as build, verified(folder / AUDIT) as audit:
        header = build.read("src/feature_e_build5_engine.hpp")
        check(header == audit.read("gpu_v72_4_1/feature_e_build5_engine.hpp"), "header mismatch")
        results = {}
        for code, machine in DEVICES.items():
            data = audit.read(f"audit_results/{code}_v72_3_perhead_626.jsonl")
            results[code] = check_device([json.loads(s) for s in data.splitlines()], machine)
        check(results["cth"] == results["jag"], "device metrics differ")
        return {"scope": "Later V72.3-Audit fallback arithmetic only",
                "assumptions": "Logged weight and arithmetic charges, zero representation and omission",
                "excluded": "Original outcomes, actual Q/K/V, attention accuracy, referee intervals",
                "pins": PINS, "header_sha256": sha256(header).hexdigest(),
                "devices_checked": DEVICES, "coordinates_per_device": 15 * 64,
                "matching_metrics": [dict(file=k[0], layer=k[1], head=k[2], **v)
                                     for k, v in sorted(results["cth"].items())]}


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).resolve().parents[2] / "drive"
    print(json.dumps(run(root), indent=2, allow_nan=False))
