"""Independent design checks. No stream reader, future data, or packet input."""
from pathlib import Path
from runpy import run_path
import hashlib, json, operator, random

T = run_path(str(Path(__file__).resolve().parents[1] / "demand6" / "charge_gate.py"))
T["OPS"]["FloorDiv"] = operator.floordiv
Meter = T["Meter"]
Q = 672
M = 1 << Q
F = 532
K = 1 << F
B = 1 << 336
L = 1 << 266
def check(condition, detail):
    if not condition:
        raise ArithmeticError(detail)

def rational_bounds(s, degree=208):
    # Independent interval from exact Taylor evaluation. Omitted terms
    # have ratio at most 4/(degree+2) in absolute value.
    num = den = 1
    for i in range(degree, 0, -1):
        den *= (512 * i)
        num = den + s * num
    next_factor = 512 * (degree + 1)
    c = num * next_factor
    r = 2 * pow(abs(s), degree + 1)
    return c - r, c + r, den * next_factor

def public():
    # Candidate process start. All arithmetic explicitly metered.
    m = Meter(100000)
    op = m.op
    mask = op("Sub", op("LShift", 1, 352), 1)
    unit = op("LShift", 1, 704)
    def seed(neg):
        y = unit
        for j in range(64, 0, -1):
            factor = op("LShift", j, 9)
            if neg:
                factor = op("USub", factor)
            y = op("Add", unit, op("FloorDiv", y, factor))
        return y
    def split(v):
        return op("RShift", v, 352), op("BitAnd", v, mask)
    def step(a, b, c, d):
        low = op("RShift", op("Mult", b, d), 352)
        cross = op("Add", op("Mult", a, d), op("Mult", b, c))
        return op("Add", op("Mult", a, c), op("RShift", op("Add", cross, low), 352))
    table = {0: unit}
    for sign in (1, -1):  # fixed topology, 63 multiplies or six squares
        x = seed(sign < 0)
        if sign > 0:
            table[1] = x
            p = split(x)
            for t in range(2, 65):
                x = step(*split(x), *p)
                table[t] = x
        else:
            for i in range(6):
                p = split(x)
                x = step(*p, *p)
            table[-64] = x
        p = split(x)
        for h in range(2, 33):
            x = step(*split(x), *p)
            table[sign * 64 * h] = x
    floors = {key: op("RShift", t, 32) for key, t in table.items()}
    for i, t in floors.items():
        lo, hi, den = rational_bounds(i)
        check((lo << Q) // den == t == (hi << Q) // den, ("floor", i))
    check(len(floors) == 128, "table")
    # Storing 0 twice simplifies the 129 fixed 85-byte fields.
    rom = [floors[h * 64].to_bytes(85, "little") for h in range(-32, 33)]
    rom += [floors[t].to_bytes(85, "little") for t in range(64)]
    blob = b"".join(row[2:] for row in rom) + b"".join(row[:2] for row in rom)
    check(len(blob) == 10965, "bytes")
    return floors, dict(physical_items=len(rom), bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(),
                        credits=m.credits, peak=m.width, multiplier=m.mul_width, units=dict(m.units))

def weight(table, s):
    m = Meter(100)
    op = m.op
    h, t = op("RShift", s, 6), op("BitAnd", s, 63)
    a, b = divmod(table[h * 64], 1 << 424)  # separate ROM fields
    c, d = divmod(table[t], 1 << 248)
    top = op("Mult", a, c)
    hi = op("RShift", top, 336)
    lo = op("BitAnd", top, B - 1)
    lo = op("Add", lo, op("RShift", op("Mult", a, d), 248))
    lo = op("Add", lo, op("RShift", op("Mult", c, b), 424))
    check(lo.bit_length() <= 426 and hi.bit_length() <= 342 and m.credits <= 24, ("product", s))
    return hi * B + lo, m

def all_scores(table):
    peak = {k:0 for k in ("credits", "width", "mul_width")}
    weights, ulps, used = {}, [], 0
    for s in range(-2048, 2049):
        z, m = weight(table, s)
        for k in peak:
            peak[k] = max(peak[k], getattr(m, k))
        lower, upper, den = rational_bounds(s)
        check(0 < z * den <= lower * M, ("positive lower", s))
        cap = M - z * den // upper
        check(cap <= 220, ("relative", s, cap))
        weights[s] = z
        ulps.append((cap, s))
        used += m.credits == 24
    cap, s = max(ulps)
    return weights, dict(count=len(weights), highest_relative_error_upper_numerator=cap,
                         denominator_power=Q, example_score=s, scores_at_full_price=used, **peak)

def center(n, d):
    # Meter a single lane. D is split once outside this operation.
    m = Meter(1000)
    op = m.op
    a, b = divmod(d, B)
    def digit(x, bits):
        p = op("LShift", x, bits)
        q = op("FloorDiv", p, d)
        dz = op("Add", op("LShift", op("Mult", a, q), 336), op("Mult", b, q))
        rem = op("Sub", p, dz)
        check(0 <= rem < d, "division")
        return q, rem
    q, r = digit(n, 327)
    l, s = digit(r, 331)
    v = op("Add", op("LShift", q, 331), l)
    if op("NotEq", s, 0) and op("Eq", op("BitAnd", l, 1), 0):
        v = op("Add", v, 1)
    check(m.credits <= 72, m.credits)
    return v, m

def bf(n, d):
    # Independent nearest-even BF16 for n/d in subnormal units.
    x = abs(n)
    p = max(0, (x // d).bit_length() - 8)
    a, b = divmod(x, d << p)
    if 2 * b > d << p or (2 * b == d << p and a % 2 == 1):
        a += 1
    return (32768 if n < 0 else 0) + 128 * p + a

def probes(weights):
    peak = {k:0 for k in ("credits", "width", "mul_width")}
    rng = random.Random(628132)
    den = 2048 * weights[2048]
    cases = [(i * den, den) for i in (-128, -1, 0, 1, 128)]
    # Arithmetic probes include deliberately off-physical near-midpoints.
    for p in (0, 1, 7, 122, 125):
        for k in (0, 1, 2, 127, 128, 129, 254, 255):
            d = (den >> 127) << 127
            for sign in (-1, 1):
                for j in (-1, 0, 1):
                    n = sign * (((d >> 127) * (2*k + 1) << p) + j)
                    if abs(n) <= 128*d:
                        cases.append((n, d))
    for i in range(1024):
        d = 2048 * weights[rng.randrange(-2048, 2049)]
        cases.append((rng.randrange(-128*d, 128*d+1), d))
    for n, d in cases:
        v, m = center(n, d)
        for k in peak:
            peak[k] = max(peak[k], getattr(m, k))
        target = n << 126
        diff = abs(target*K - v*d)
        check(diff < d and (diff == 0 or v % 2 == 1), "jam")
        check(bf(target,d) == bf(v,K), "word")
    return dict(center_cases=len(cases), **peak)

def main():
    _, e4, d = rational_bounds(2048)
    check(4*e4 < 219*d, "analytic upper bound")
    table, public_result = public()
    w, grid = all_scores(table)
    # Also price initialization of query masks and scaled thresholds.
    init = Meter(100)
    use = init.op
    for n in (336, 266, 532):
        use("Sub", use("LShift", 1, n), 1)
    use("LShift", 1, 531)
    use("LShift", 15, 532)
    res = dict(process_start=public_result, grid=grid, arithmetic=probes(w),
               query_constant_credits=init.credits, start_total_credits=public_result["credits"]+init.credits)
    limits = []
    for j,p in ((257,257), (381,381), (484,337), (558,341)):
        scratch = 4097*12 + 2*j + 10965 + 4096
        packet = 2+(110*j+7)//8
        credits = 11*j+49*p+1696
        check(packet<=15*512 and credits<=24576 and scratch<=65536, (j,p))
        limits.append(dict(sites=j,scores=p,scratch=scratch,used=packet,pages=(packet+511)//512,credits=credits))
    res["arithmetic_limits"] = limits
    print(json.dumps(res, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
