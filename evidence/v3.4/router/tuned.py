from decimal import Decimal,localcontext
from math import comb
def make_exp_cache():
    cache = {}

    def expD(t: int) -> Decimal:
        v = cache.get(t)
        if v is None:
            with localcontext() as ctx:
                ctx.prec = 80
                v = (Decimal(t) / Decimal(512)).exp()
            cache[t] = v
        return v

    return expD


def build_tuned_rescue_rows(
    expD,
    q: int,
    k_hi: int,
    u: int,
    target_p: float,
    dense_n: int,
    n_axes: int,
    pin_col0_18: bool,
    sign_u: int,
    mirror: int = 1,
    salt_key: int = 0,
) -> list[tuple[int, int, int, int, int]] | None:
    """Build a legal 2,048-row stream tuned to `target_p` in coefficient units using
    exact `(X - 1)^d` micrometer adjustments at keys 0..4."""
    with localcontext() as ctx:
        ctx.prec = 80
        X = expD(q)
        xm1 = X - Decimal(1)
        coeff: dict[int, int] = {k_hi: sign_u * u, -k_hi: 1}
        for s in range(5, min(abs(k_hi) - 2, 5 + dense_n // 2)):
            coeff[s] = coeff.get(s, 0) + 1
            coeff[-s] = coeff.get(-s, 0) - 1
        if salt_key != 0 and abs(salt_key) < abs(k_hi) - 2 and abs(salt_key) > 4:
            coeff[salt_key] = coeff.get(salt_key, 0) + 2
        cur = sum(Decimal(w) * expD(q * k) for k, w in coeff.items())
        v0 = int(cur.to_integral_value())
        l1_est = sum(abs(w) for w in coeff.values()) + abs(v0) + 250
        a_exp = (l1_est - 1).bit_length()
        target_val = Decimal(f"{target_p:.5f}") / Decimal(1 << (38 - a_exp))
        err = cur - target_val
        for deg in range(5):
            basis = xm1 ** deg
            c_deg = int((err / basis).to_integral_value())
            if deg >= 1:
                c_deg = max(-450, min(450, c_deg))
            for j in range(deg + 1):
                sgn = 1 if (deg - j) % 2 == 0 else -1
                coeff[j] = coeff.get(j, 0) - c_deg * sgn * comb(deg, j)
            err -= Decimal(c_deg) * basis
        rows: list[tuple[int, int, int, int, int]] = []
        for k, x in sorted(coeff.items()):
            while x != 0:
                step = max(-128, min(128, x))
                vals = [step if ax < n_axes else 0 for ax in range(4)]
                rows.append((mirror * k, vals[0], vals[1], vals[2], vals[3]))
                x -= step
        if len(rows) > 2048:
            return None
        if pin_col0_18:
            idx = 0
            while len(rows) < 2048:
                rows.append((128 if idx % 2 == 0 else -128, 0, 0, 0, 0))
                idx += 1
        else:
            while len(rows) < 2048:
                rows.append((0, 0, 0, 0, 0))
        return rows
