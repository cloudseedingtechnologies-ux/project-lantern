import json, runpy, sys
from math import factorial
from functools import lru_cache
from pathlib import Path
v = runpy.run_path(str(Path(__file__).resolve().with_name("verify.py")))
P = 1000000007

@lru_cache(None)
def derivative_table(d, p, kind, i):
    roots = list(range(d + 1)) * p
    if kind == "standard":
        roots.remove(i)
    else:
        roots.extend([6] * i)
    return [[factorial(r) * c % P for r, c in enumerate(v["expand"](roots, j))]
            for j in range(d + 1)]

def full_rank(a, k, d, p, omit):
    t = a * pow(2, -k, P) % P
    matrix = []
    for kind, i in v["basis"](d, omit):
        row = []
        for coefficients in derivative_table(d, p, kind, i):
            value = 0
            for c in coefficients:
                value = (value * t + c) % P
            row.append(value)
        matrix.append(row)
    for j in range(d + 1):
        pivot = next((i for i in range(j, d + 1) if matrix[i][j]), None)
        if pivot is None:
            return False
        matrix[j], matrix[pivot] = matrix[pivot], matrix[j]
        scale = pow(matrix[j][j], -1, P)
        for i in range(j + 1, d + 1):
            factor = matrix[i][j] * scale % P
            for h in range(j, d + 1):
                matrix[i][h] = (matrix[i][h] - factor * matrix[j][h]) % P
    return True

with open(sys.argv[1]) as f:
    proofs = json.load(f)["proofs"]
for a, k, p, omit in proofs:
    if not full_rank(a, k, 6, 4, []) or not full_rank(a, k, 12, p, omit):
        raise ArithmeticError((a,k,p,omit))
print(json.dumps(dict(prime=P,full_rank_matrices=2*len(proofs)),sort_keys=True))
