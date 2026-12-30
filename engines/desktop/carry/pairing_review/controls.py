"""Independent exhaustive enumeration, stress controls and CPU replay timing."""
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import json
import os
from pathlib import Path
from random import Random
from statistics import median
import sys
import time

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("sparse_dual", HERE / "dual.py")
solver = module_from_spec(spec)
spec.loader.exec_module(solver)
checks = Counter()


def require(label, ok, detail=None):
    if not ok:
        raise RuntimeError((label, detail))
    checks[label] += 1


def forms(s):
    # Cycle removal leaves path flows bounded by total positive supply,
    # including the extra site's supply.
    radius = max(sum(max(x, 0) for x in s), sum(max(-x, 0) for x in s))
    for h in product(range(-radius, radius + 1), repeat=len(s) - 1):
        f = (0, *h, 0)
        yield tuple(abs(x + f[i+1] - f[i]) for i, x in enumerate(s)) + tuple(map(abs, h))


def exhaustive():
    for n in (1, 2, 3, 4):
        prices = (0, 1, 2) if n < 4 else (0, 2)
        rows = tuple(product((-1, 0, 1), repeat=n))
        by_mass = {s: tuple(forms(s)) for s in rows}
        for rates in product(prices, repeat=2*n-1):
            a, b = rates[:n], rates[n:]
            potentials = tuple(z for z in product(*(range(-x, x+1) for x in a))
                               if all(abs(x-y) <= c for x,y,c in zip(z, z[1:], b)))
            for s in rows:
                primal = min(sum(p*c for p,c in zip(rates, f)) for f in by_mass[s])
                dual = max(sum(v*x for v,x in zip(s, z)) for z in potentials)
                actual = solver.cost(s, a, b)
                require("primal_dual_enumeration_n" + str(n), actual == primal == dual,
                        (s,a,b,actual,primal,dual))


def examples():
    require("empty", solver.certificate((), (), ()) == (0, (), ()))
    require("single", solver.cost([-7], [3], []) == 21)
    require("move_to_cheaper_site", solver.cost((7, 0), (10, 1), (2,)) == 21)
    args = ((1, -1, 1, -1), (4,)*4, (4, 1, 4))
    h = (-1, 0, -1)
    z = (4, 0, 0, -4)
    # The nearest opposite pair costs 1. The two remaining sites prefer
    # paying 4+4 locally to crossing the full path at price 4+1+4.
    greedy = 1 + min(4+1+4, 4+4)
    optimum = solver.cost(*args)
    require("greedy_gap", greedy == 9 and optimum == 8 and solver.verify(*args, (8,h,z)))
    require("left_to_right_gap", solver.cost((1,-1,1), (5,)*3, (7,1)) == 6 < 7+5)
    for bad in ((9, h, z), (8, (1,0,1), z), (8, (0,1,0), z),
                (8, h, (4, -1, 0, -3)), (8, h, (5, 1, 0, -4)),
                (8, h, (0, 0, 0, 0)), (8, h, z[:-1]), (8, h[:-1], z),
                (8.0, h, z), (8, h, (4, False, 0, -4)), None):
        require("reject_bad_witness", not solver.verify(*args, bad), bad)
    for bad in (([1], [], []), ([1], [2], [3]), ([1,2], [1,2], []),
                ([1], [-1], []), ([1,2], [1,2], [-1]), ([True], [1], []),
                ([1], [1.0], []), ([1], None, []), (b"\x01", [1], [])):
        try:
            solver.cost(*bad)
        except ValueError:
            checks["reject_bad_inputs"] += 1
        else:
            raise RuntimeError(("accepted malformed vectors", bad))
    mass, price = (1 << 521) + 29, (1 << 607) - 13
    big = tuple(tuple(v * (mass if i == 0 else price) for v in vector)
                for i, vector in enumerate(args))
    require("wide_exact", solver.cost(*big) == optimum * mass * price)


def stress():
    rng = Random(34101)
    for _ in range(5000):
        n = rng.randrange(1, 20)
        s = [rng.randrange(-150, 151) for _ in range(n)]
        a = [rng.randrange(0, 15) for _ in range(n)]
        b = [rng.randrange(0, 10) for _ in range(n-1)]
        proof = solver.certificate(s, a, b)
        require("seeded_stress", solver.verify(s, a, b, proof), (s, a, b, proof))


def sample_cases():
    rng = Random(271927)
    n = 257
    for _ in range(4):
        s = tuple(rng.randrange(-256, 257) for _ in range(n))
        a = tuple(rng.randrange(20, 200) for _ in range(n))
        b = tuple(rng.randrange(2, 50) for _ in range(n-1))
        yield "mixed", s, a, b, None
        yield "sparse", tuple(x if i % 10 == 0 else 0 for i,x in enumerate(s)), a, b, None
        yield "one_sign", tuple(map(abs, s)), a, b, None
        yield "free_edges", s, a, (0,)*(n-1), min(a) * abs(sum(s))
        yield "local", s, a, tuple(x+y for x,y in zip(a,a[1:])), sum(x*abs(y) for x,y in zip(a,s))
        balanced = (*s[:-1], -sum(s[:-1]))
        exact = sum(rate*abs(sum(balanced[:i+1])) for i,rate in enumerate(b))
        yield "balanced", balanced, (sum(b),)*n, b, exact
        yield "wide", tuple(x * ((1 << 127)+1) for x in s), tuple(
            rng.getrandbits(256) for _ in a), tuple(rng.getrandbits(252) for _ in b), None
        yield "zero_ties", s, tuple(rng.randrange(2) for _ in a), tuple(
            rng.randrange(2) for _ in b), None


def timed_samples():
    start = time.process_time()
    cases = list(sample_cases())
    setup = time.process_time() - start
    times = {}
    check_times = []
    results = sha256()
    for label, s, a, b, expected in cases:
        t = time.process_time()
        proof = solver.certificate(s, a, b)
        times.setdefault(label, []).append(time.process_time() - t)
        t = time.process_time()
        valid = solver.verify(s, a, b, proof)
        check_times.append(time.process_time() - t)
        results.update((str(proof[0]) + "\n").encode("ascii"))
        require("sample_witness", valid, label)
        if expected is not None:
            require("sample_known_optima", proof[0] == expected, label)
        require("sample_reverse", proof[0] == solver.cost(s[::-1], a[::-1], b[::-1]), label)
        require("sample_negation", proof[0] == solver.cost(tuple(-x for x in s), a, b), label)
    all_times = [t for series in times.values() for t in series]
    return {
        "n": 257, "draws": len(cases), "seed": 271927,
        "site_and_edge_pairs": 513, "directed_adjacencies": 1026,
        "ordered_costs_sha256": results.hexdigest(),
        "setup_cpu_seconds": round(setup, 6),
        "first_solve_cpu_seconds": round(sum(all_times), 6),
        "median_cpu_ms": round(1000*median(all_times), 4),
        "max_cpu_ms": round(1000*max(all_times), 4),
        "median_cpu_ms_by_case": {k: round(1000*median(v), 4) for k,v in times.items()},
        "median_verify_only_cpu_ms": round(1000*median(check_times), 4),
    }


def run():
    t = time.process_time()
    w = time.monotonic()
    examples()
    exhaustive()
    stress()
    timings = timed_samples()
    print(json.dumps({
        "result": "PASS", "checks": dict(checks), "total": sum(checks.values()),
        "source_sha256": {f: sha256((HERE/f).read_bytes()).hexdigest() for f in ("dual.py", "controls.py")},
        "sample": timings,
        "environment": {"python": sys.version, "machine": os.uname().machine, "linux": os.uname().release,
                        "affinity": sorted(os.sched_getaffinity(0)), "optimize": sys.flags.optimize,
                        "isolated": sys.flags.isolated, "no_site": sys.flags.no_site},
        "total_cpu_seconds": round(time.process_time()-t, 6),
        "total_wall_seconds": round(time.monotonic()-w, 6),
    }, sort_keys=True, indent=2))


if __name__ == "__main__":
    run()
