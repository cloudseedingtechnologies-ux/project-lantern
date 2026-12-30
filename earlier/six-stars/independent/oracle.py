#!/usr/bin/env python3
"""Exact integer sign-corner oracle, independent of the projected-state model.

Usage: python3 -IBS oracle.py cases.jsonl > truth.jsonl
Each record is {"id": "...", "a": int, "v0": int[d], "u": int[n][d], "c": int[n]}.
Here 1 <= d <= 64, 1 <= n <= 16. Bit i set means sign +1 on u[i], c[i].
This evaluates the squared gap over unconstrained signs only. If a nonnegative
credit is required by the upstream model, check a >= sum(abs(c_i)) separately.
No bound on a continuous domain is inferred by this enumeration alone.
"""
import json
import sys


def _check(x):
    def integer(k):
        return type(k) is int

    def vector(v, dim):
        return isinstance(v, list) and len(v) == dim and all(map(integer, v))

    if (not isinstance(x, dict) or not isinstance(x.get("id"), str)
            or not x["id"] or not integer(x.get("a"))
            or not isinstance(x.get("v0"), list) or not isinstance(x.get("c"), list)):
        raise ValueError("expected id, a, v0, u and c")
    d, n = len(x["v0"]), len(x["c"])
    if (not 1 <= d <= 64 or not 1 <= n <= 16 or not vector(x["v0"], d)
            or not vector(x["c"], n) or not isinstance(x.get("u"), list)
            or len(x["u"]) != n or not all(vector(row, d) for row in x["u"])):
        raise ValueError("invalid shapes or non-integer components")
    return d, n


def evaluate(case):
    """Return the maximum, breaking ties by the smallest nonnegative bit mask."""
    d, n = _check(case)
    a, v0, u, c = (case[key] for key in ("a", "v0", "u", "c"))
    # Start at the all-minus corner. Only physical axes and a scalar credit
    # are updated. No Gram matrix, projected states or merge bounds enter.
    v = [v0[k] - sum(row[k] for row in u) for k in range(d)]
    credit = a - sum(c)
    norm_sq = sum(z * z for z in v)
    best = norm_sq - credit * credit
    chosen = bits = 0
    steps = [[(k, 2 * z) for k, z in enumerate(row) if z] for row in u]
    for t in range(1, 1 << n):
        # Gray(t) and Gray(t-1) differ at exactly the least significant 1 of t.
        switch = t & -t
        i = switch.bit_length() - 1
        bits ^= switch
        if bits & switch:
            credit += 2 * c[i]
            for k, step in steps[i]:
                old = v[k]
                v[k] = new = old + step
                norm_sq += new * new - old * old
        else:
            credit -= 2 * c[i]
            for k, step in steps[i]:
                old = v[k]
                v[k] = new = old - step
                norm_sq += new * new - old * old
        gap = norm_sq - credit * credit
        if gap > best or (gap == best and bits < chosen):
            best, chosen = gap, bits
    # Rebuild the winning corner directly to catch convention or update errors.
    signs = [1 if chosen >> k & 1 else -1 for k in range(n)]
    actual = sum((v0[k] + sum(s * row[k] for s, row in zip(signs, u))) ** 2
                 for k in range(d))
    actual -= (a + sum(s * ci for s, ci in zip(signs, c))) ** 2
    if actual != best:
        raise ArithmeticError("direct witness mismatch")
    return {"id": case["id"], "best": best, "bits": chosen, "vertices": 1 << n}


def _unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate JSON field")
    return data


def main(path):
    count = 0
    with open(path, encoding="utf-8") as stream:
        for count, line in enumerate(stream, 1):
            try:
                record = evaluate(json.loads(line, object_pairs_hook=_unique))
            except (ValueError, ArithmeticError) as exc:
                raise ValueError(f"invalid row {count}: {exc}") from exc
            print(json.dumps(record, separators=(",", ":"), allow_nan=False))
    if not count:
        raise ValueError("empty input")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -IBS oracle.py cases.jsonl")
    main(sys.argv[1])
