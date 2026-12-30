"""Standalone audit of draws D and E from signed physical rows and raw proposals.
Read two pinned .xz streams per panel. No solver, referee, grades or prior proof data.
Use: python3 -IBS example/directed.py > ../directed.json
"""
from pathlib import Path
from collections import Counter
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
import json, lzma

ROOT = Path(__file__).resolve().parents[1] / "evidence"
PANELS = {
    "fourth": ("series", "wide",
               "508dfde398594d5bc56a0b90a8f749ce89244c9a727a150e31d0a5a6f31fd0b6",
               "08b9c19c5148b8948c5ec25ddf5f8bf5dec493f7299f5debdbb327d0ddc6f2d1"),
    "fifth": ("centered", "series",
              "942776e5658178dd45478b72b423b2ed519ef6812aa9e91170875a910e49a2b9",
              "0debaacb80b1da41c57d7ca4d726d40051bf05bff58386f7cd0507fb2c0e2206")
}
S = 1 << 6400
ONE = 0x3f80

def require(ok, error):
    if not ok:
        raise ValueError(error)

def hashed(v):
    return sha256(json.dumps(v, separators=(",", ":")).encode("ascii")).hexdigest()

# BF16 grid with an extra neighbor on either side. Index ORIGIN is canonical zero.
POS = [i if i < 128 else (128 + i % 128) << (i // 128 - 1) for i in range(ONE + 2)]
GRID = [-x for x in reversed(POS[1:])] + POS
ORIGIN = ONE + 1
TABLE = {i:x for i,x in enumerate(POS[:-1])}
TABLE.update({32768 + i:-x for i,x in enumerate(POS[:-1])})

@lru_cache(maxsize=128)
def exp_box(w):
    """Directed fixed-point Horner for exp(w / 2^149), with signed w."""
    if not w:
        return S, S
    steps = max(0, abs(w).bit_length() - 69)
    shift = 149 + steps
    require(abs(w) << 80 <= 1 << shift, "argument reduction")
    # |r| <= 2^-80. The absolute tail after term 80 is <= 2 |r|^81 < 1/S.
    lo = hi = S
    for i in range(80, 0, -1):
        d = i << shift
        u, v = (lo, hi) if w > 0 else (hi, lo)
        lo, hi = S + w*u//d, S - ((-w*v)//d)
    lo -= 1
    hi += 1
    for i in range(steps):
        require(0 < lo <= hi, "square order")
        lo, hi = lo*lo >> 6400, -((-hi*hi) >> 6400)
    require(0 < lo <= hi, "weight order")
    return lo, hi

def linear(coef, boxes):
    low = high = 0
    for v, (a,b) in zip(coef, boxes, strict=True):
        if v:
            low += v*(a if v > 0 else b)
            high += v*(b if v > 0 else a)
    return low, high

def squared(pair):
    a,b = pair
    if a >= 0:
        return a*a, b*b
    if b <= 0:
        return b*b, a*a
    return 0, max(-a,b)**2

def nearest(row, d, boxes, t, denom):
    if not any(row):
        return ORIGIN, 0
    # Use a point estimate only to pick two neighbors. Verify both outer boundaries too.
    a, b = linear(row, boxes)
    r = bisect_right(GRID, (a+b)//sum(denom))
    require(0 < r < len(GRID), "bracket")
    def side(index):
        m = GRID[index-1] + GRID[index]
        h = [2*x - m*y for x,y in zip(row,d)]
        if (not any(h)) or (t == 0 and sum(h) == 0):
            return 0
        low,high = linear(h,boxes)
        require(high < 0 or low > 0, "unresolved midpoint")
        return 1 if low > 0 else -1
    v = side(r)
    i = r if v > 0 or (v == 0 and (r-ORIGIN)%2 == 0) else r-1
    require(1 <= i <= 2*ONE+1, "BF16 range")
    left, right = side(i), side(i+1)
    require(left >= 0 and right <= 0 and (left*right != 0 or (i-ORIGIN)%2 == 0),
            "failed nearest-even check")
    return i, int(left*right == 0)

def solve(t, rows):
    require(type(t) is int and abs(t) <= 1<<149, "tick")
    d, n, total = [0]*7, [[0]*7 for _ in range(64)], 0
    for a,j,words,count in rows:
        require(type(a) is type(j) is type(count) is int and -144 <= a <= 0 and
                0 <= j <= 6 and 0 < count <= 65536 and len(words)==64, "row")
        mass = count << (a+144)
        total += count
        d[j] += mass
        for k,word in enumerate(words):
            if type(word) is not int or word not in TABLE:
                raise ValueError("illegal input word")
            if word:
                n[k][j] += mass * TABLE[word]
    require(0 < total <= 65536, "count")
    boxes = [exp_box(t*j) for j in range(7)]
    denom = linear(d,boxes)
    require(0 < denom[0] <= denom[1], "denominator")
    indices = [nearest(v,d,boxes,t,denom) for v in n]
    code = "".join("%04x" % (abs(i-ORIGIN) + (32768 if i<ORIGIN else 0)) for i,_ in indices)
    def margin(hexstr):
        require(len(hexstr)==256, "64 words")
        z = [TABLE[int(hexstr[i:i+4],16)] for i in range(0,256,4)]
        q0 = q1 = e0 = e1 = 0
        errors = []
        for v,w in zip(n,z,strict=True):
            diff = [x-w*y for x,y in zip(v,d)]
            errors.append(diff)
            l,h = squared(linear(v,boxes))
            a,b = squared(linear(diff,boxes))
            q0 += l
            q1 += h
            e0 += a
            e1 += b
        if 100*e1 < q0:
            decision = "strict"
        elif 100*e0 > q1:
            decision = "impossible_for_vector"
        else:
            # Degree <= 12. Thirteen roots suffice for identity. T=0 needs only X=1.
            for x in ([1] if t == 0 else range(-6,7)):
                def square_sum(matrix):
                    value = 0
                    for v in matrix:
                        accum = 0
                        for b in reversed(v):
                            accum = x*accum + b
                        value += accum*accum
                    return value
                require(square_sum(n) == 100*square_sum(errors), "unresolved sign")
            zero = all((not any(v)) if t else (sum(v)==0) for v in n)
            require(zero or q0 > 0, "unresolved target")
            decision = "zero" if zero else "equality"
        return decision, (e0,e1,q0,q1)
    verdict, data = margin(code)
    return code, sum(b for _,b in indices), verdict, data, margin

def bracket(data):
    """Smallest k with relative error strictly below 1/10 - 2^-k."""
    e0,e1,q0,q1 = data
    def lower(k):
        d = 1 << k
        return 100*d*d*e1 < (d-10)**2*q0
    a,b = 3,6400
    while b > a+1:
        mid = (a+b)//2
        if lower(mid):
            b = mid
        else:
            a = mid
    d = 1 << a
    require(a>=4 and lower(b) and 100*d*d*e0 > (d-10)**2*q1, "unresolved gap")
    return b

def lines(panel, name, digest):
    h = sha256()
    with lzma.open(ROOT/panel/(name+".jsonl.xz"),"rb") as stream:
        for line in stream:
            h.update(line)
            yield json.loads(line)
    require(h.hexdigest()==digest, "altered ledger "+name)

def read_panel(panel):
    new, old, ip, rp = PANELS[panel]
    original = lines(panel, "inputs", ip)
    outputs = lines(panel, "raw", rp)
    tally, paired, checks, gaps, independent = Counter(), Counter(), {}, {}, []
    for key,family,serial,t,rows,_ in original:
        require(hashed([t, sorted(rows)])==key, "input key")
        code,ties,result,data,margin = solve(t,rows)
        expected = "NO" if result=="impossible_for_vector" else "YES"
        independent.append([key, code, ties, result])
        key2, methods = next(outputs)
        require(key2 == key, "mispaired record")
        tally.update({expected:1, "ties":ties, "zero":int(result=="zero"),
                      "nonzero_exact":int(result=="equality")})
        require(methods[new][:2]==[code,expected], "outcome mismatch "+key)
        checked = {code:expected}
        for name,rec in methods.items():
            h, decision = rec[:2]
            require(decision in ("YES","NO","HOLD") and len(h)==256,"record shape")
            if decision=="YES" and h not in checked:
                checked[h] = "NO" if margin(h)[0]=="impossible_for_vector" else "YES"
            require(decision=="HOLD" or (decision==expected and
                    (decision=="NO" or checked[h]=="YES")), "incorrect outcome "+name+" "+key)
            checks.setdefault(name,Counter()).update({decision:1,
                "nonnearest_on_YES":int(h!=code and decision=="YES")})
        was = methods[old][1]
        paired[was+"_"+expected] += 1
        if was=="HOLD":
            require(code==methods[old][0],"changed recovery")
            if panel=="fifth":
                require(result=="strict", "recovered answer must be strict")
                gaps[key] = bracket(data)
    require(next(outputs,None) is None and len(independent)==len({r[0] for r in independent})==768,
            "ledger coverage")
    return dict(count=len(independent),referee_sha256=hashed(independent),counts=tally,
                from_method=old,to_method=new,paired=paired,methods=checks,gap_exponents=gaps)

if __name__ == "__main__":
    print(json.dumps({name:read_panel(name) for name in PANELS},indent=2,sort_keys=True))
