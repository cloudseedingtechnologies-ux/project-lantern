"""Rebuild and certify tiny-tick separation using only Python integers."""
from itertools import product
from math import factorial

A = 1 << 149
J = factorial(14) * A**14
S = 1 << 156
H = (1 << 294) + S
R = 1 << 292
U = (H*H + S*S)//2 + R*R


def require(condition):
    if not condition:
        raise ArithmeticError("certificate failed")


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def determinant(matrix):
    """Bareiss elimination, allowing row interchanges."""
    a = [list(row) for row in matrix]
    sign = last = 1
    for k in range(len(a)-1):
        if not a[k][k]:
            i = next(i for i in range(k+1, len(a)) if a[i][k])
            a[k], a[i] = a[i], a[k]
            sign = -sign
        pivot = a[k][k]
        for i in range(k+1, len(a)):
            for j in range(k+1, len(a)):
                value = a[i][j]*pivot - a[i][k]*a[k][j]
                a[i][j], rem = divmod(value, last)
                require(rem == 0)
        last = pivot
    return sign*a[-1][-1]


def gramdet(rows):
    return determinant([[dot(a,b) for a in rows] for b in rows])


def weights(m, degree):
    return [sum((factorial(degree)//factorial(i))*(j*m)**i*A**(degree-i)
                for i in range(degree+1)) for j in range(7)]


def verify(m, rows):
    w = weights(m, 14)
    require(len(rows) == 7 and all(len(v) == 8 for v in rows))
    require(all(v[7] == dot(v[:7], w) for v in rows))
    require(abs(determinant([v[:7] for v in rows])) == 1)
    D = gramdet(rows)
    require(D > 0)
    for i in range(7):
        cap = 2 if m == 32 and i < 5 else 1
        minor = gramdet(rows[:i]+rows[i+1:])
        require(0 < U*minor < cap*cap*D)
    if m == 32:
        for c in product((-1, 0, 1), repeat=5):
            if any(c):
                p = [dot(c, col) for col in zip(*rows[:5])]
                require(sum(map(abs, p[:7])) > H or abs(p[7]) > R)
        # Arbitrary l1 <= 2^295 alone does not suffice at tick 32.
        p = rows[0][:7]
        Q = factorial(20)*A**20
        err = 2 * 192**21  # 20th-degree remainder in Q units, rounded up
        require(0 < sum(map(abs, p)) < (1 << 295))
        z = abs(dot(p, weights(m, 20)))
        require(z > (err << 295) and ((z + (err << 295)) << 1895) < Q)


def discover(m):
    """Untrusted basis search. The checker above validates the output."""
    from pathlib import Path
    import sys
    path = str(Path(__file__).resolve().parent)
    if path not in sys.path:
        sys.path.insert(0, path)
    from search import basis, reduce_lattice
    b = basis(m, J.bit_length())
    w = weights(m, 14)
    for v in b:
        v[7] = dot(v[:7], w)
    reduce_lattice(b)
    return b


def main():
    require(2*192*(1 << 140) < A)
    require((2*192**15 << 36) < 15*A)
    require((1 << 155) + 1 < S)
    require(R < J and ((R - (1 << 259)) << 1831) > J)
    for m in range(1, 33):
        verify(m, discover(m))
    print("PASS 1..32 | 32 unimodular bases | 224 projections | 242 nonzero combinations at 32")
    print("All nonzero interior BF16 midpoint polynomials satisfy |p(X)| > 2^-1831.")
    print("Tick 32 also has an unrestricted l1 < 2^295 witness with 0 < |p(X)| < 2^-1895.")


if __name__ == "__main__":
    main()
