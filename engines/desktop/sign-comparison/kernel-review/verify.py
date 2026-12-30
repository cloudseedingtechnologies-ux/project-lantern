"""Rebuild private, synthetic degree-12 fixtures, then verify two pinned sources."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from math import comb, factorial, gcd, lcm
import os
from pathlib import Path
from random import Random
import sys
from types import ModuleType

POLICY = {
    "schema": "kernel-review-v1",
    "source_sha256": {
        "algebra.py": "ae46640bc1fa9b7bcace2614ec8c3b3fe8f931176575b4b1363ccc5450d44e64",
        "integrated.py": "29dc5a169052d7b5051fb8aabdd4c6c4d94e2c2f3a8dadaf792213c650b39ac5",
    },
    "pair_h_a_k": [[3, 3, 115], [4, 3, 80], [3, 1, 115], [4, 1, 64]],
    "node_h_a_k": [[3, 1, 115], [3, 3, 120], [4, 1, 64], [4, 3, 80]],
    "node_indices": [1, 6, 11],
    "taylor_degree": 84,
    "comparison_seed": 132,
    "comparison_ticks": [1, 2**85, 2**85-1, 2**85-75, 3 << 70, 366503875925 << 45],
    "magnitude_bits": 2559,
    "moment_norm_bound_exclusive": 2**601,
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(value):
    """Canonical JSON digest with no trailing newline."""
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def load_sources(directory):
    # Execute the same bytes we checked, without adding the directory to sys.path.
    sources = {}
    for name, expected in POLICY["source_sha256"].items():
        data = (directory / name).read_bytes()
        require(sha256(data).hexdigest() == expected, "source mismatch: " + name)
        sources[name] = data
    for name in ("algebra", "integrated"):
        path = str(directory / (name + ".py"))
        module = ModuleType(name)
        module.__file__ = path
        sys.modules[name] = module
        exec(compile(sources[name + ".py"], path, "exec"), module.__dict__)
    return sys.modules["algebra"], sys.modules["integrated"]


def power_row(j):
    """[z^r] (1+z)^j (1-z)^(12-j), in increasing degree."""
    return [sum((-1)**(r-u) * comb(j, u) * comb(12-j, r-u)
                for u in range(r+1)) for r in range(13)]


def check_tables(algebra, integrated):
    image = algebra.encode()
    tables = {}
    for h in (3, 4):
        # Build the whole monic polynomial, then use synthetic division for each root.
        w = [1]
        for x in list(range(-6, 7))*h:
            w = [a-x*b for a, b in zip([0]+w, w+[0])]
        cols = []
        for x in range(-6, 7):
            c = [1]
            for a in w[-2:0:-1]:
                c.insert(0, a+x*c[0])
            require(w[0]+x*c[0] == 0, "nonzero remainder")
            cols.append(c)
        table = algebra.unpack(image, h)
        for r in range(13):
            weights = [power_row(j)[r] for j in range(13)]
            raw = [sum(a*b for a, b in zip(weights, column)) for column in zip(*cols)]
            g = gcd(*raw)
            require(g == integrated.GCD[r], "row gcd")
            require(tuple(x//g for x in raw) == table[r], "matrix mismatch")
        tables[h] = table
    return tables, sha256(image).hexdigest()


def basis(h, t, node):
    """Polynomial coefficients at t of the inverse of 1/(W(x)(x-node+6))."""
    out = []
    for j in range(13):
        m = h + (j == node)
        # Regular factor at the pole x=j-6, expanded to order m-1.
        p = [1]+[0]*(m-1)
        for ell in range(13):
            if ell == j:
                continue
            g = h + (ell == node)
            c = [Fraction((-1)**v * comb(g-1+v, v), (j-ell)**(v+g)) for v in range(m)]
            p = [sum(p[u]*c[v-u] for u in range(v+1)) for v in range(m)]
        out.append(sum(p[m-1-v]*t**v/factorial(v) for v in range(m)))
    return out


def inverse_column(j):
    """[y^r] (y-1)^j (y+1)^(12-j)."""
    return [sum((-1)**(j-u) * comb(j, u) * comb(12-j, r-u)
                for u in range(min(r, j)+1)) for r in range(13)]


def recipes(h, a, k):
    if [h, a, k] in POLICY["pair_h_a_k"]:
        for j in range(12):
            yield "pair", j, 1, 1
        if a == 1:
            for delta in (-1, 0, 1):
                yield "threshold", 0, ((13*h+1) << k) + delta, 1 if delta < 0 else None
    if [h, a, k] in POLICY["node_h_a_k"]:
        for node in POLICY["node_indices"]:
            for sign in (1, -1):
                yield "node", node, sign, sign


def normalized_fixture(columns, group, index, parameter):
    if group == "node":
        weights = [parameter * (i == index) for i in range(13)]
        expected = [parameter * x for x in power_row(index)]
    else:
        weights = [x-parameter*y for x, y in zip(inverse_column(index), inverse_column(index+1))]
        expected = [0]*13
        expected[index:index+2] = [2**12, -parameter*2**12]
    values = [sum(x*y for x, y in zip(weights, row)) for row in zip(*columns)]
    den = lcm(*(x.denominator for x in values))
    nums = [int(x*den) for x in values]
    factor = gcd(*nums)
    return [x//factor for x in nums], Fraction(den, factor), expected


def taylor_enclosures(a, k):
    """Common positive denominator (n+1)! 2^(k(n+1)), for exp(j*a/2^k)."""
    n = POLICY["taylor_degree"]
    require(24*a < 1 << k, "Taylor remainder needs 12*t < 1/2")
    fac = factorial(n+1)
    terms = [(fac//factorial(r)) << (k*(n+1-r)) for r in range(n+1)]
    for j in range(13):
        center = sum(c*(j*a)**r for r, c in enumerate(terms))
        radius = 2*(j*a)**(n+1)  # exp(12*t) < 2 by comparison with a geometric series.
        yield center, radius


def sign_oracle(f, boxes):
    center = sum(v*x for v, (x, _) in zip(f, boxes))
    radius = sum(abs(v)*r for v, (_, r) in zip(f, boxes))
    require(abs(center) > radius, "Taylor enclosure includes zero")
    return 1 if center > 0 else -1


def polynomial_tests(integrated, tables):
    inputs, verdicts = [], []
    configurations = POLICY["pair_h_a_k"] + POLICY["node_h_a_k"]
    for h, a, k in sorted({tuple(c) for c in configurations}):
        tick = a << (149-k)
        require(0 < tick <= 2**85 and a % 2 == 1 and 6*a < 2**41, "tick")
        require(h == (3 if k >= 115 else 4), "height")
        columns = [basis(h, Fraction(a, 1 << k), i) for i in range(13)]
        boxes = list(taylor_enclosures(a, k))
        for group, index, parameter, expected_vote in recipes(h, a, k):
            f, scale, shape = normalized_fixture(columns, group, index, parameter)
            norm = sum(map(abs, f))
            require(norm < POLICY["moment_norm_bound_exclusive"], "norm")
            truth = sign_oracle(f, boxes)
            require(truth == (parameter if group == "node" else 1), "unexpected oracle sign")
            old, new = integrated.certificate(f, tick, h, tables[h])
            vote, state, peak, rows = old
            require(vote is None and state == "mixed", "expected mixed lift")
            require(peak <= POLICY["magnitude_bits"], "lift width")
            recovered = [h*v*integrated.GCD[i]*(a if i % 2 else 1) for i, v in enumerate(rows)]
            require(recovered == [scale*a**(13*h)*x for x in shape], "wrong scaled rows")
            expected_tag = "open" if expected_vote is None else "integrated"
            require(new[:3] == (expected_vote, expected_tag, 0 if group == "node" else index),
                    "unexpected verdict")
            require(new[0] is None or new[0] == truth, "incorrect certificate sign")
            item = dict(group=group, index=index, parameter=parameter, h=h, T=tick, f=f)
            inputs.append(item)
            verdicts.append(dict(input_sha256=digest(item), group=group, h=h, k=k, a=a,
                                 index=index, parameter=parameter, lift=state, refinement=new[1],
                                 oracle=truth, vote=new[0], lift_peak_bits=peak,
                                 norm_bits=norm.bit_length()))
    return inputs, verdicts


def comparison_tests(integrated):
    """Standalone row inputs. No assumption that any such row comes from a bank."""
    rng = Random(POLICY["comparison_seed"])
    counts, inputs = Counter(), []

    def run(group, seq, tick, h):
        inputs.append([group, seq, tick, h])
        result = integrated.first_term(seq, tick, h)
        counts[group+"_"+result[1]] += 1
        return result

    for h in (3, 4):
        for j in range(13):
            for tick in POLICY["comparison_ticks"]:
                a = tick//(tick & -tick)
                r = 150-(tick-1).bit_length()
                for sign in (-1, 1):
                    for _ in range(3):
                        seq = [0]*j + [sign*rng.randrange(1, 2**20)]
                        for i in range(j+1, 13):
                            m = 1 << ((i-j)*r+15)
                            seq.append(rng.randrange(-m, m))
                        c = [abs(x)*integrated.GCD[i]*(a if i % 2 else 1)
                             for i, x in enumerate(seq)]
                        lhs = (13*h+1+j)*c[j]
                        rhs = sum(Fraction(2*(j+1)*c[i], 1 << ((i-j)*r))
                                  for i in range(j+1, 13))
                        expected = ((sign, "integrated") if lhs > rhs else (None, "open"))
                        require(run("random", seq, tick, h) == expected + (j, lhs, int(rhs)),
                                "dyadic comparison mismatch")
        for tick in (1, 2**85):
            r = 150-(tick-1).bit_length()
            for delta in (-1, 0, 1):
                seq = [8, -((13*h+1) << r)+delta] + [0]*11
                expected = (1, "integrated") if delta > 0 else (None, "open")
                require(run("boundary", seq, tick, h)[:2] == expected, "boundary")
        require(run("all_zero", [0]*13, 1, h) == (None, "zero", None, None, None), "zero")
    for j in (0, 1, 11, 12):
        seq = [0]*13
        seq[j] = 1 << (POLICY["magnitude_bits"]-1)
        require(run("oversized", seq, 1, 4) == (None, "width", j, None, None), "guard")
    return inputs, dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contact", type=Path, help="directory containing both pinned Python sources")
    parser.add_argument("--inputs", action="store_true", help="print generated polynomial inputs only")
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site,
            "use python3 -IBS")
    if hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
        require(len(os.sched_getaffinity(0)) == 1, "CPU affinity")
    algebra, integrated = load_sources(args.contact)
    tables, table_hash = check_tables(algebra, integrated)
    inputs, verdicts = polynomial_tests(integrated, tables)
    if args.inputs:
        print(json.dumps(inputs, sort_keys=True, separators=(",", ":")))
        return
    rows, row_counts = comparison_tests(integrated)
    groups = Counter(v["group"] for v in verdicts)
    require(groups == {"pair": 48, "threshold": 6, "node": 24}, "incomplete fixtures")
    require(row_counts == {
        "random_integrated": 612, "random_open": 324, "boundary_integrated": 4,
        "boundary_open": 8, "oversized_width": 4, "all_zero_zero": 2,
    }, "incomplete comparison tests")
    votes = Counter(v["vote"] for v in verdicts)
    require(votes == {1: 62, -1: 12, None: 4}, "incomplete verdicts")
    report = {
        "policy": POLICY,
        "policy_sha256": digest(POLICY),
        "verifier_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "packed_table_sha256": table_hash,
        "python": sys.version.split()[0],
        "cpu_affinity_count": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        "scope": "Synthetic polynomial and row tests only. No bank, routing, rounding or grade validation.",
        "polynomial_tests": {
            "input_sha256": digest(inputs),
            "count": len(inputs),
            "groups": dict(groups),
            "lift": dict(Counter(v["lift"] for v in verdicts)),
            "refinement": dict(Counter(v["refinement"] for v in verdicts)),
            "verdicts": {"positive": votes[1], "negative": votes[-1], "unresolved": votes[None]},
            "oracle_positive": sum(v["oracle"] == 1 for v in verdicts),
            "oracle_negative": sum(v["oracle"] == -1 for v in verdicts),
            "wrong_sign": sum(v["vote"] is not None and v["vote"] != v["oracle"]
                              for v in verdicts),
            "max_lift_guard_bits": max(v["lift_peak_bits"] for v in verdicts),
            "max_norm_bits": max(v["norm_bits"] for v in verdicts),
            "cases": verdicts,
        },
        "row_tests": {"input_sha256": digest(rows), "count": len(rows), "counts": row_counts},
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
