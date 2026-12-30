"""Two-dimensional referee controls on deterministic synthetic inputs only."""
from bisect import bisect_left
from collections import Counter
from hashlib import sha256
import json
from math import comb, factorial
import os
from pathlib import Path
from random import Random
from runpy import run_path
from statistics import median
import struct
import sys
import time

HERE = Path(__file__).resolve().parent
M = run_path(str(HERE/"oracle.py"))
reference = M["reference"]
U = 1 << 133
Q = 1 << 320
ZERO = (0,0,0,0)
checks = Counter()


def require(label, condition, detail=None):
    if not condition:
        raise RuntimeError((label, detail))
    checks[label] += 1


def reject(*args):
    try:
        reference(*args)
    except ValueError:
        checks["malformed_rejected"] += 1
        return
    raise RuntimeError(("malformed input accepted",str(args)[:100]))


def taylor(h):
    # Independent exact rational Horner sum through degree 160 at |h|/512.
    # Tail < 2*4^161/161! by the geometric ratio test.
    if h == 0:
        return Q,Q
    n = d = 1
    for j in range(160,0,-1):
        d *= j*512
        n = d + abs(h)*n
    lo = n*Q//d
    hi = lo+2
    if h > 0:
        return lo,hi
    return Q*Q//hi, -((-Q*Q)//lo)


def all_weights():
    require("tail", 2*4**161*Q < factorial(161))
    centers = []
    for h in range(-2048,2049):
        lo,hi = taylor(h)
        pl,ph = M["_weight"](h,384)
        require("Taylor_Pade", 0 <= hi-lo <= 4 and lo << 64 <= pl <= ph <= hi << 64, h)
        centers.append(lo+hi)
    return tuple(centers)


def decode(w):
    x = struct.unpack(">f", struct.pack(">I",w << 16))[0]
    n,d = x.as_integer_ratio()
    return n*U//d


GRID = tuple(decode(w) for w in range(0x3F81))


def rounded(n,d):
    # n/d is in units of 2^-133. Exhaustive positive grid through one.
    i = bisect_left(GRID, (abs(n)+d-1)//d)
    allowed = [j for j in (i-1,i) if 0 <= j < len(GRID)]
    w = min(allowed, key=lambda j: (abs(abs(n)-d*GRID[j]), j%2))
    return w | (0x8000 if n < 0 else 0)


def direct(rows,q,centers):
    # Direct row traversal at scale 2Q, no grouping or query preprocessing.
    a,b = q
    d = n0 = n1 = n2 = n3 = 0
    e0 = e1 = e2 = e3 = 0
    for x,y,v0,v1,v2,v3 in rows:
        w = centers[2048+x*a+y*b]
        d += w
        n0 += w*v0
        n1 += w*v1
        n2 += w*v2
        n3 += w*v3
        e0 += abs(v0)
        e1 += abs(v1)
        e2 += abs(v2)
        e3 += abs(v3)
    delta = 4*2048
    dl,dh = d-delta,d+delta
    num,err = (n0,n1,n2,n3),(e0,e1,e2,e3)
    nl = tuple(x-4*e for x,e in zip(num,err))
    nh = tuple(x+4*e for x,e in zip(num,err))
    # Common denominator for physical components in BF16 minimum units.
    den = dl*dh
    left = tuple((x*(dl if x >= 0 else dh)) << 126 for x in nl)
    right = tuple((x*(dh if x >= 0 else dl)) << 126 for x in nh)
    return dl,dh,nl,nh,left,right,den


def error_range(left,right,den,words):
    lower = upper = 0
    for lo,hi,word in zip(left,right,words):
        center = decode(word)*den
        lower += max(0,lo-center,center-hi)**2
        upper += max(abs(lo-center),abs(hi-center))**2
    return lower,upper


def audit(rows,q,centers,t):
    dl,dh,nl,nh,left,right,den = direct(rows,q,centers)
    require("Taylor_sums", t.contains(dl,dh,nl,nh,2*Q), q)
    require("Taylor_sums_false", not t.contains(0,dl-1,nl,nh,2*Q), q)
    require("Taylor_physical", t.contains_y(left,right,den*U), q)
    w = tuple(rounded(x,den) for x in left)
    require("Taylor_rounding", w == t.closest == tuple(rounded(x,den) for x in right), (q,w,t.closest))
    norm_lo,norm_hi = error_range(left,right,den,ZERO)
    for words in (w,ZERO,tuple(0x8000^x for x in w)):
        err_lo,err_hi = error_range(left,right,den,words)
        if 100*err_hi <= norm_lo:
            expected = "PASS"
        elif 100*err_lo > norm_hi:
            expected = "FAIL"
        else:
            raise ArithmeticError(("independent test ambiguity",q,words))
        verdict,upper = t.check(words)
        require("Taylor_gate", verdict == expected, (q,words,expected,verdict))
        if words == w:
            feasible = "POSSIBLE" if expected == "PASS" else "IMPOSSIBLE"
            require("Taylor_feasibility", t.feasibility == feasible)
        up,down = upper.as_integer_ratio()
        if all(decode(x) == 0 for x in words):
            require("Taylor_error_bound", up >= down, q)
        else:
            require("Taylor_error_bound", up*up*norm_lo >= down*down*err_hi, q)


def malformed():
    row = (0,0,0,0,0,0)
    rows = [row]*2048
    q = (1,-1)
    for bad in ((0,0), (16,1), (17,0), (-8,-9), (1,False), (1.0,1),
                [1,1], None, (), (1,), (1,2,3), "12"):
        reject(rows,bad)
    for bad in (None, bytes(20480), rows[:-1], rows+[row], iter(rows[:-1]),
                (row for _ in range(2049)), set(rows), {row:1}):
        reject(bad,q)
    for bad in (list(row),row[:-1],row+(0,),None):
        reject(rows[:-1]+[bad],q)
    for j in range(6):
        for invalid in (-129,129,False,1.0,"1"):
            reject([row[:j]+(invalid,)+row[j+1:]]+rows[1:],q)


def cancellations(centers):
    # Different locations separated by (5,7) share the same dot product
    # with (7,-5). There is no cancellation at identical key pairs.
    values = (128,-128,11,-7)
    rows = []
    for x,y in ((-111,-119),(-80,51),(68,35),(111,-19)):
        rows.extend([(x,y,*values)]*256)
        rows.extend([(x+5,y+7,*(-v for v in values))]*256)
    t = reference(rows,(7,-5))
    require("distinct_pair_zero", len(M["_project"](rows,(7,-5))) == 4)
    require("distinct_pair_zero", t.closest == ZERO and t.feasibility == "POSSIBLE")
    require("distinct_pair_zero", t.check([0x8000]*4) == ("PASS",0.0))
    require("distinct_pair_zero", t.check((0,0,0,1)) == ("FAIL",None))
    require("distinct_pair_zero", t.contains(1,200000,ZERO,ZERO,1))
    require("distinct_pair_zero", t.contains_y(ZERO,ZERO))
    alt = reference(rows,(7,-4))
    require("rotated_nonzero", alt.verify("PASS",ZERO) == "FAIL")
    audit(rows,(7,-4),centers,alt)
    # Linear projection collisions also handle zero logits exactly.
    line = [(5,7,-128,128,0,100)]*1024 + [(-10,-14,128,128,0,100)]*1024
    t = reference(line,(7,-5))
    n = (0,128*2048,0,100*2048)
    require("zero_logits", t.contains(2048,2048,n,n,1))
    require("zero_logits", t.closest == (0,0x3F80,0,0x3F48))
    require("zero_logits", t.check(t.closest) == ("PASS",0.0))


def boundary():
    # Three non-collinear keys have projected logits (-128,0,128).
    rows = ([(-14,6,106,8,0,0)]*1280 + [(5,7,90,20,0,0)]*512
            + [(14,-6,90,0,0,0)]*256)
    for q in ((7,-5),(-7,5)):
        t = reference(rows,q)
        require("exact_10_percent", t.check((0x3F46,0,0,0)) == ("PASS",0.1))
        require("boundary_sign", t.verify("HOLD") == "HOLD")
    ties = [(k,k,100+int(i==0),100+int(i!=0),-100-int(i==0),127+int(i!=0))
            for k in (-128,128) for i in range(4)]*256
    t = reference(ties,(9,7))
    require("exact_halfway", t.closest == (0x3F48,0x3F4A,0xBF48,0x3F80))
    require("exact_halfway", t.contains_y_at(2,-401,-401,512))


def difference(order,amplitude):
    # q=(7,-5) projects these non-collinear sites to 455+i. The translated
    # exponential difference is exactly amplitude * exp(455/512) *
    # (exp(1/512)-1)^order. Reversing q reverses both exponents.
    rows = []
    for i in range(order+1):
        shift = (i*i+3*i)%9-4
        x,y = 40+3*i+5*shift, -35+4*i+7*shift
        magnitude = amplitude*comb(order,i)
        for start in range(0,magnitude,128):
            tick = (-1)**(order-i)*min(128,magnitude-start)
            rows.append((x,y,tick,0,0,0))
    return rows + [(45,-28,0,0,0,0)]*(2048-len(rows))


def tiny(centers):
    for order,a in ((13,1),(13,2),(13,4),(17,1)):
        rows = difference(order,a)
        for sign in (1,-1):
            q = (7*sign,-5*sign)
            t = reference(rows,q)
            word = int(a == 4 or (a == 2 and sign == 1)) | (0x8000 if sign < 0 else 0)
            require("subnormal", t.closest == (word,0,0,0), (order,a,q,t.closest))
            require("subnormal", t.feasibility == ("POSSIBLE" if a == 4 else "IMPOSSIBLE"))
            require("subnormal", t.check(ZERO)[0] == "FAIL")
            require("subnormal", not t.contains_y_at(0,0,0))
            audit(rows,q,centers,t)


def sweep(centers):
    rng = Random(856221)
    rows = [(x,y,39,-68,110,0) for x in (-128,128) for y in (-128,128)]
    rows.extend(tuple(rng.randrange(-128,129) for _ in range(6)) for _ in range(2044))
    queries = [(a,b) for a in range(-16,17) for b in range(-16,17) if 1 <= abs(a)+abs(b) <= 16]
    require("query_count", len(queries) == 544)
    durations = []
    digest = sha256()
    for q in queries:
        t0 = time.process_time()
        t = reference(rows,q)
        w = t.closest
        durations.append(time.process_time()-t0)
        audit(rows,q,centers,t)
        digest.update(struct.pack("<2b4H",*q,*w))
    for a,b in ((7,-5),(-16,0),(0,16),(5,6)):
        t = reference(rows,(a,b))
        require("order_invariance", reference(reversed(rows),(a,b)).closest == t.closest)
        swapped = ((y,x,*v) for x,y,*v in rows)
        require("axis_swap", reference(swapped,(b,a)).closest == t.closest)
        negated = ((-x,-y,*v) for x,y,*v in rows)
        require("simultaneous_negation", reference(negated,(-a,-b)).closest == t.closest)
        if a*b == 0:
            raw = b"".join(struct.pack("<5h", x if a else y, *v) for x,y,*v in rows)
            scalar = run_path(str(HERE.parent/"referee"/"truth.py"))["reference"](raw,a+b)
            require("axis_scalar", (scalar.closest,scalar.feasibility) == (t.closest,t.feasibility))
    return {"seed":856221, "queries":len(queries), "rows":len(rows),
            "closest_sha256":digest.hexdigest(), "reference_median_cpu_ms":round(1000*median(durations),5),
            "reference_total_cpu_seconds":round(sum(durations),6)}


def run():
    cpu = time.process_time()
    wall = time.monotonic()
    centers = all_weights()
    malformed()
    cancellations(centers)
    boundary()
    tiny(centers)
    summary = sweep(centers)
    print(json.dumps({
        "result":"PASS", "checks":dict(checks), "total":sum(checks.values()),
        "synthetic_sweep":summary,
        "source_sha256":{"controls.py":sha256(Path(__file__).read_bytes()).hexdigest(),
                         "oracle.py":sha256((HERE/"oracle.py").read_bytes()).hexdigest(),
                         "../referee/truth.py":M["BACKEND_SHA256"]},
        "runtime":{"python":sys.version, "linux":os.uname().release, "machine":os.uname().machine,
                   "affinity":sorted(os.sched_getaffinity(0)), "isolated":sys.flags.isolated,
                   "optimize":sys.flags.optimize, "no_site":sys.flags.no_site,
                   "cpu_seconds":round(time.process_time()-cpu,6),
                   "wall_seconds":round(time.monotonic()-wall,6)}
    },indent=2,sort_keys=True))


if __name__ == "__main__":
    run()
