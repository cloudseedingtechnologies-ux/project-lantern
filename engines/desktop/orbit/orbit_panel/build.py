"""Optional offline recipe construction, no external input. Output used as constants."""
from math import log, expm1
from random import Random
from decimal import Decimal, localcontext
from functools import lru_cache
from pathlib import Path
from runpy import run_path

def poly(steps):
    p = [1]
    for s in steps:
        p = [u-v for u, v in zip([0]*s+p, p+[0]*s)]
    return p


def words(steps):
    return ''.join(str(steps.count(j)) for j in range(1,max(steps)+1))


def pool():
    rng = Random(1606329)
    seen = set()
    # Draw triangular multiplicity profiles, then jitter up to three steps.
    for n in range(16, 51):
        for _ in range(410):
            length = rng.randint(11, min(26, 730//n+4))
            power = rng.uniform(.75,1.38)
            raw = [(1-i/length)**power for i in range(1,length)]
            a = rng.random()
            terms = []
            for i,v in enumerate(raw,1):
                a += n*v/sum(raw)
                terms.extend([i]*int(a))
                a %= 1.
            for _ in range(rng.randrange(4)):
                i = rng.randrange(len(terms))
                terms[i] = max(1, terms[i]+rng.choice([-2,-1,1,2]))
            d = sum(terms)
            if d > 254:
                continue
            terms = tuple(sorted(terms))
            if terms in seen:
                continue
            seen.add(terms)
            vec = poly(terms)
            cap = max(map(abs, vec))
            if cap > 644:
                continue
            lg = sum(log(expm1(j/512)) for j in terms) + 115*log(2)
            yield lg, d, cap, terms


def build():
    z = (Decimal(1)/512).exp()
    den = sum((4 if abs(j) == 128 else 8)*z**j for j in range(-128,129))
    correction = log(float(2048/den))
    data = list(pool())

    @lru_cache(None)
    def unit(terms):
        x = Decimal(1<<126)/den
        for i in terms:
            x *= z**i-1
        return x

    def term(w, height, terms):
        return (w, height, words(terms))

    def expand(t, error):
        approx = Decimal(0)
        recipe = []
        while abs(t-approx) > error:
            remain = t-approx
            target = log(float(abs(remain)))-correction
            ranks = []
            for lg, d, cap, terms in data:
                q = (target-lg)*512
                if q < -128 or q > 128-d:
                    continue
                height = round(q)
                delta = abs(q-height)
                score = delta*(cap+8)**2
                ranks.append((score, lg, d, cap, height, terms))
            if not ranks:
                raise ArithmeticError("no admissible term")
            _, _, _, _, height, terms = min(ranks)
            w = 1 if remain > 0 else -1
            approx += w*unit(terms)*z**height
            recipe.append(term(w,height,terms))
        return tuple(recipe)

    def tail(limit, cap):
        valid = [x for x in data if x[2] <= cap and
                 unit(x[3])*z**(-x[1]//2) >= limit]
        _,d,_,terms = min(valid, key=lambda x:(x[0]-x[1]/1024,x[2],x[3]))
        return (term(1,-d//2,terms),)

    t0 = (600 + (Decimal(3600)-Decimal(99**2)/4).sqrt())/99
    return {
        "_A": expand(Decimal(30)/11,Decimal("1e-52")),
        "_S": expand(Decimal(1)/2,Decimal("1e-48")),
        "_T": expand(t0,Decimal("1e-48")),
        "_E": tail(Decimal("2e-52"),320),
        "_F": tail(Decimal("2e-48"),145),
        "_U": tail(Decimal("2e-70"),555),
        "_V": tail(Decimal("2e-70"),320),
    }


if __name__ == "__main__":
    frozen = run_path(str(Path(__file__).with_name("generate.py")))
    with localcontext() as ctx:
        ctx.prec = 180
        for key,value in build().items():
            if value != frozen[key]:
                raise ArithmeticError("fit differs from frozen recipe " + key)
    print("PASS frozen recipes")
