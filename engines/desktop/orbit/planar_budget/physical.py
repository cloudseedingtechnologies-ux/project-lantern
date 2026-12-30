"""Small hand-constructed raw-row arithmetic checks, with no packet or reader."""
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
import json, runpy

A = runpy.run_path(str(Path(__file__).with_name("assess.py")))
check, K = A["check"], A["K"]
table, _ = A["public"]()

@lru_cache(None)
def weights(s):
    z, _ = A["weight"](table, s)
    return (z, *A["rational_bounds"](s))

def case(rows, q):
    check(len(rows) == 2048 and 1 <= sum(map(abs, q)) <= 16, "contract")
    a, b = q
    sites = set()
    score = defaultdict(lambda: [0, 0, 0, 0, 0])
    den_lo = den_hi = 0
    num_lo = [0]*4
    num_hi = [0]*4
    common = None
    for x,y,*vec in rows:
        check(len(vec) == 4 and max(map(abs, (x,y,*vec))) <= 128, "ticks")
        sites.add((x,y))
        s = a*x + b*y
        _, lo, hi, d = weights(s)
        if common is None:
            common = d
        check(common == d, "Taylor denominator")
        den_lo += lo
        den_hi += hi
        t = score[s]
        t[0] += 1
        for j,k in enumerate(vec):
            t[j+1] += k
            num_lo[j] += min(k*lo, k*hi)
            num_hi[j] += max(k*lo, k*hi)
    dots = [sum(v[j]*weights(s)[0] for s,v in score.items()) for j in range(5)]
    centers = [A["center"](n, dots[0])[0] for n in dots[1:]]
    for i,x in enumerate(centers):
        check(max((x-2)*den_lo,(x-2)*den_hi) < (K*num_lo[i]<<126), "lower")
        check(min((x+2)*den_lo,(x+2)*den_hi) > (K*num_hi[i]<<126), "upper")
    zero = all(not any(t[1:]) for t in score.values())
    words = [format(A["bf"](x,K),"04x") for x in centers]
    return dict(sites=len(sites), scores=len(score), vector_zero=zero,
                denominator_only=sum(not any(t[1:]) for t in score.values()), nearest_hex=words)

def main():
    out = {}
    z = [(0,0,128,-1,2,-3), (1,1,-128,1,-2,3), (0,1,1,2,3,4), (1,2,-1,-2,-3,-4)] * 512
    out["colliding_zero"] = case(z, (1,-1))
    check(out["colliding_zero"]["vector_zero"], "collision")
    ties = []
    for y in (0,1):
        ties += [(0,y,64,-64,65,-65)]*768 + [(1,y+1,65,-65,64,-64)]*256
    out["projected_midpoints"] = case(ties,(1,-1))
    check(out["projected_midpoints"]["nearest_hex"] == ["3f00","bf00","3f02","bf02"], "tie")
    off = [(-128,0,128,64,-64,-128)]*1024+[(128,0,0,0,0,0)]*1024
    out["denominator_only"] = case(off,(16,0))
    check(out["denominator_only"]["denominator_only"] == 1, "count")
    points = [(i%257 - 128, i//257) for i in range(381)]
    rows = [(*points[i%381], *( ((i*41+v*i*i)%257)-128 for v in range(1,5))) for i in range(2048)]
    out["distinct_381"] = case(rows,(15,1))
    check(out["distinct_381"]["scores"] == 381, "scores")
    print(json.dumps(out,sort_keys=True,indent=2))

if __name__ == "__main__":
    main()
