"""Deterministic control for the independent v2.6 interval-certificate reader."""
import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reread as m


def run():
    r = Random(628)
    for trial in range(400):
        T = r.randint(-m.A, m.A)
        L, H = m._exp_grid(abs(T))
        lo = r.randint(m.Q, L)
        hi = r.randint(H, 3 * m.Q)
        c = r.randint(lo, hi)
        center, basis = m._coefficients(lo, c, hi)
        for b in range(7):
            if center[b] != m.Q**(6-b) * c**b:
                raise ArithmeticError("center")
            for j in range(7):
                x = sum(comb(b, i) * comb(6-b, j-i) * lo**(b-i) * hi**i *
                        m.Q**(6-b) for i in range(max(0, j+b-6), min(j, b)+1))
                if basis[j][b] != x:
                    raise ArithmeticError("coefficient")
        records = [(r.randint(-144, 0), r.randint(0, 6),
                    tuple(r.randint(0, 0x3f80) + 32768*r.randint(0, 1)
                          for i in range(64)), r.randint(1, 128)) for b in range(7)]
        words, margins = m.reread(records, T, (lo, c, hi))
        for k in range(7):
            n = [0]*64
            d = 0
            for j, b, v, cnt in records:
                w = basis[k][b if T >= 0 else 6-b] * (cnt << (144+j))
                n = [v0 + m._value(v1)*w for v0, v1 in zip(n, v)]
                d += w
            if margins[k] != sum(v0**2 - 100*(v0 - d*m._value(v1))**2
                                 for v0, v1 in zip(n, words)):
                raise ArithmeticError("margin")
    print("400/400 random dense exact trials pass")


if __name__ == "__main__":
    run()
