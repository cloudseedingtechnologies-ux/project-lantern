"""Exact checks of the fourteen contact shapes in Lantern v1.0.0."""
import ast
import hashlib
import json
import math
from pathlib import Path
import sys

SOURCE = "challenge5/blind.py"
PIN = "0cd9c6e6035a2b3e1d7e35f86a6d44779738671f1d78a12fc030845fe3641238"


def load_shapes(base):
    raw = (base / SOURCE).read_bytes()
    manifest = (base / "SHA256SUMS").read_text(encoding="ascii").splitlines()
    if hashlib.sha256(raw).hexdigest() != PIN or f"{PIN}  {SOURCE}" not in manifest:
        raise ValueError("Source does not match the reviewed release")
    tree = ast.parse(raw)
    functions = {"check", "mul", "primitive", "moments", "hermite", "shaped"}
    tree.body = [n for n in tree.body if
                 (isinstance(n, ast.ImportFrom) and n.module in {"math", "fractions", "functools"})
                 or (isinstance(n, ast.Assign) and n.targets[0].id in {"FOUR", "FIVE"})
                 or (isinstance(n, ast.FunctionDef) and n.name in functions)]
    ns = {}
    exec(compile(tree, SOURCE, "exec"), ns)
    return ns["shaped"]


def step(p, a):
    # (D-a) applied independently to each p_j(t) exp(jt).
    return [[(j-a)*c + (h+1)*v for h, (c, v) in enumerate(zip(row, (*row[1:], 0)))]
            for j, row in enumerate(p)]


def chain(p, nodes):
    values = []
    for a in nodes:
        values.append(sum(row[0] for row in p))
        p = step(p, a)
    return values, p


def check_shape(p, m, i):
    order, sign = {4: (40, -1), 5: (54, 1)}[m]
    if len(p) != 13 or any(len(row) != m for row in p):
        raise ValueError("Shape dimensions")
    if any(p[12-j][h] != (-1)**h * v for j, row in enumerate(p)
           for h, v in enumerate(row)):
        raise ValueError("Reflection failure")
    derivatives, _ = chain(p, [0]*(order+1))
    initial, remainder = chain(p, (k//m for k in range(13*m)))
    if (any(derivatives[:order]) or any(initial[:order])
            or initial[order] != derivatives[order]
            or min(sign*v for v in initial[order:]) <= 0
            or any(any(row) for row in remainder)):
        raise ValueError("Contact or differential sign check failed")
    b = [row[0] for row in p]
    shifted = [sum(math.comb(j, k)*b[j] for j in range(k, 13)) for k in range(13)]
    if (min((-1)**j*v for j, v in enumerate(b)) <= 0
            or any(shifted[:2]) or min(shifted[2:]) <= 0):
        raise ValueError("Polynomial sign check failed")
    return dict(m=m, index=i, F_order=order, F_first_nonzero_derivative=derivatives[-1],
                G_at_zero_from_order=initial[order:], B=b, B_at_one_plus_y=shifted)


if __name__ == "__main__":
    shaped = load_shapes(Path(sys.argv[1]))
    results = [check_shape(shaped(m, i), m, i)
               for m, count in ((4, 8), (5, 6)) for i in range(count)]
    print(json.dumps(dict(source=SOURCE, sha256=PIN, shapes=results), indent=2))
