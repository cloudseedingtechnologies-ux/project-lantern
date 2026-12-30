"""Reproduce a legal near-threshold pair using integer arithmetic."""

from fractions import Fraction
import hashlib
import os
import sys

import adaptive
import verify
from test_verify import ROM, packet, raw
from test_adaptive import pack


def _times_difference(poly, j):
    """Multiply a low-to-high coefficient tuple by z**j - 1."""
    pad = (0,) * j
    return tuple(x - y for x, y in zip(pad + poly, poly + pad))


def witness(case):
    """Return the 2,048 rows for case 0 (infeasible at q=1) or 1 (feasible)."""
    if case not in (0, 1):
        raise ValueError("case must be 0 or 1")
    shifts = [(64, -1), (-116, -1), (-119, 1), (-97, 1), (-68, -1),
              (-110, 1), (-13, 2), (-67, 1), (-84, 1), (-83, 1),
              (-66, 1), (-114, -1), (-60, -1), (-37 + case, 1)]
    factors = [j for n in range(1, 8) for j in range(n, 0, -1)]
    co = {k: 0 for k in range(-128, 128)}
    poly = (1,)
    for j in factors[:15]:
        poly = _times_difference(poly, j)
    for i, v in enumerate(poly):
        co[-49 + i] += 30 * v
    for idx, (offset, mult) in enumerate(shifts):
        for i, v in enumerate(poly):
            co[offset + i] += mult * v
            co[-128 + i] -= mult * v
        if idx + 15 < len(factors):
            poly = _times_difference(poly, factors[15 + idx])
    if max(map(abs, co.values())) > 1024:
        raise ArithmeticError("coefficient out of range")
    rows = []
    for k, value in co.items():
        tick, plus = divmod(value, 8)
        rows.extend((k, tick + (i < plus), 0, 0, 0) for i in range(8))
    return rows


def _signed_gap(rows):
    """Use only verified Q250 entries to certify X_1 - 10/11 for q=1."""
    verify.verify_rom(ROM)
    mass = total = 0
    for k, v, *_ in rows:
        i = 2 * (2048 + k)
        rank = int.from_bytes(ROM[i:i + 2], "little")
        start = 8194 + 32 * rank
        weight = int.from_bytes(ROM[start:start + 32], "little")
        mass += weight
        total += v * weight
    return Fraction(total << 126, mass) - Fraction(10, 11)


def _require(condition, text):
    if not condition:
        raise ArithmeticError(text)


def run():
    print("Python", sys.version.split()[0], "platform", sys.platform,
          "affinity", sorted(os.sched_getaffinity(0)), "nice", os.nice(0))
    checks = {}
    for case in (0, 1):
        rows = witness(case)
        source = raw(rows)
        print("case", case, "raw sha256", hashlib.sha256(source).hexdigest())
        diff = _signed_gap(rows)
        eps = Fraction(1, 1 << 115)
        _require(abs(diff) + eps < Fraction(1, 100), "outside nearest-one region")
        _require(diff < -eps if case == 0 else diff > eps, "uncertified sign")
        print("scaled Q250 gap floor", diff // eps, "units of 2^-115")
        for label in (4, 16, "adaptive"):
            if label == "adaptive":
                buf = pack(rows)
                boxes = adaptive.layout(source, buf, ROM)
                _require(buf[:3] == bytes([2, 14, 14]), "adaptive header mismatch")
            else:
                buf = packet(rows, label)
                boxes = verify.layout(source, buf, ROM, label)
            verdicts = {q: verify.vote(*box) for q, box in boxes.items()}
            _require(verdicts[1] == ((1, 0, 0, 0), "HOLD"), "unexpected q=1 vote")
            _require(all(s == "YES" for q, (_, s) in verdicts.items() if q != 1),
                     "another query did not certify")
            print("format", label, "other 31 queries all YES",
                  "packet sha256", hashlib.sha256(buf).hexdigest())
            if case == 0:
                checks[label] = buf, boxes
            else:
                old_buf, old_boxes = checks[label]
                _require(boxes[1] == old_boxes[1], "unequal q=1 boxes")
                _require((buf == old_buf) == (label != 16), "unexpected packet comparison")
                changes = [q for q in boxes if boxes[q] != old_boxes[q]]
                _require(changes == ([q for q in boxes if abs(q) > 1] if label == 16 else []),
                         "unexpected changes in boxes")
                print("q=1 box", boxes[1], "whole packet identical", buf == old_buf)
                print("other boxes differ at", changes)
    print("Pass")


if __name__ == "__main__":
    run()
