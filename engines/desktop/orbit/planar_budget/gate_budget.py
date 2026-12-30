"""Independent gate arithmetic and test oracle on nonzero inputs."""
import itertools, json, random, runpy
from pathlib import Path

A = runpy.run_path(str(Path(__file__).with_name("assess.py")))
Meter, K, F, L, check, bf = (A[k] for k in ("Meter", "K", "F", "L", "check", "bf"))

def gate(ts):
    meter = Meter(1000)
    op = meter.op
    def add_square(pair, value):
        hi, lo = pair
        a = op("RShift", value, F // 2)
        b = op("BitAnd", value, L - 1)
        u = op("Mult", b, b)
        v = op("LShift", op("Mult", a, b), F // 2 + 1)
        core = op("Add", op("Add", u, v), lo)
        top = op("Add", op("Add", hi, op("Mult", a, a)), op("RShift", core, F))
        out = top, op("BitAnd", core, K - 1)
        check(out == divmod(hi * K + lo + value * value, K), "carry")
        return out

    def nearest(x, t, full):
        if full:
            p = op("max", 0, op("Sub", op("bit_length", x), F + 8))
            s = op("Add", p, F)
            unit = op("LShift", 1, s)
        else:
            s, unit = F, K
        q = op("RShift", x, s)
        twice = op("LShift", op("Sub", x, op("LShift", q, s)), 1)
        if op("Gt", twice, unit) or (op("Eq", twice, unit) and op("NotEq", op("BitAnd", q, 1), 0)):
            q = op("Add", q, 1)
        word = op("Add", op("LShift", p, 7), q) if full else q
        if op("Lt", t, 0):
            word = op("Add", word, 32768)
        check(word == bf(t, K), "encoding")
        return q

    xs = [op("abs", t) for t in ts]
    peak = op("max", *xs)
    if op("GtE", peak, 15*K):
        for x,t in zip(xs, ts):
            nearest(x, t, True)
        return "large", "YES", meter
    if op("LtE", op("Add", peak, 2), K // 2):
        return "tiny", "IMPOSSIBLE", meter
    left, bound, terms = (0, 0), 0, []
    for x, t in zip(xs, ts):
        k = nearest(x, t, False)
        terms.append((x, op("LShift", k, F)))
        y = op("Add", op("Add", op("LShift", x, 6), op("LShift", x, 5)), op("Add", op("LShift", x, 1), x))
        v = op("Sub", y, op("LShift", op("Mult", k, 100), F))
        left = add_square(left, op("Add", op("abs", v), 198))
        bound = op("Add", bound, op("Mult", 100, op("Mult", k, k)))
    top = op("LShift", bound, F)
    if op("Lt", left[0], top) or (op("Eq", left[0], top) and op("Eq", left[1], 0)):
        return "positive", "YES", meter
    a = b = (0, 0)
    for x, z in terms:
        m = op("max", 0, op("Sub", op("abs", op("Sub", x, z)), 2))
        u = op("Add", op("LShift", m, 3), op("LShift", m, 1))
        a = add_square(a, u)
        b = add_square(b, op("Add", x, 2))
    strict = op("Gt", a[0], b[0]) or (op("Eq", a[0], b[0]) and op("Gt", a[1], b[1]))
    return "strict", "IMPOSSIBLE" if strict else "HOLD", meter

def reference(ts):
    if max(map(abs, ts)) >= 15*K:
        return "YES"
    if max(map(abs, ts)) + 2 <= K // 2:
        return "IMPOSSIBLE"
    zs = [bf(abs(x), K) * K * (-1 if x < 0 else 1) for x in ts]
    corners = itertools.product(*((x-2,x+2) for x in ts))
    if all(100*sum((x-z)**2 for x,z in zip(c,zs)) <= sum(x*x for x in c) for c in corners):
        return "YES"
    lo = 100*sum(max(0, abs(x-z)-2)**2 for x,z in zip(ts,zs))
    hi = sum((abs(x)+2)**2 for x in ts)
    return "IMPOSSIBLE" if lo > hi else "HOLD"

def main():
    rng = random.Random(6255)
    cases = [(0,0,0,0), (-K//2,)*4, (-3*K//2,)*4, (2**133*K,-2**133*K,1,-1)]
    for d in (9,11):
        for i in range(-10, 11):
            cases.append((10*K//d+i,0,0,0))
    for _ in range(1024):
        cases.append(tuple(rng.randrange(-5*K,5*K) for i in range(4)))
    for _ in range(128):
        cases.append(tuple(rng.randrange(-K<<133, (K<<133)+1) for i in range(4)))
    result = {}
    for ts in cases:
        branch, outcome, m = gate(ts)
        check(outcome == reference(ts), ("reference",ts,outcome))
        check(m.credits <= 849 and m.width <= 1023 and m.mul_width <= 511, "gate bounds")
        item = result.setdefault(branch+"_"+outcome, dict(count=0, credits=0, peak=0, multiplier=0))
        item["count"] += 1
        item["credits"] = max(item["credits"], m.credits)
        item["peak"] = max(item["peak"], m.width)
        item["multiplier"] = max(item["multiplier"], m.mul_width)
    print(json.dumps(result, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
