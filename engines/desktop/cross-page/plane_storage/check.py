"""Offline integer checks. Run taskset -c 1 python3 -IBS check.py."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from math import comb, gcd
import os
import sys

assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
assert os.sched_getaffinity(0) == {1}
K = 257*257
TARGETS = (1024, 2048)


def widths(count):
    bits = (count-1).bit_length()
    assert 2**(bits-1) < count <= 2**bits
    raw = count.to_bytes((count.bit_length()+7)//8, "big")
    return dict(bits=bits, bytes=(bits+7)//8, sha256_unsigned_big_endian=sha256(raw).hexdigest())


def rational_counts(k, targets, tick=128):
    # h(z) = P(z) / (1-z)^5,  F(z) = P(z)^k / (1-z)^D
    p = [sum((-1)**j*comb(5,j)*(2*tick*(n-j)+1)**4 for j in range(n+1))
         for n in range(5)]
    B = [a-b for a,b in zip(p+[0], [0]+p)]
    assert B[0] == 1
    ans = {n:{} for n in targets}
    for kind,D in (("histograms",5*k),("signed",4*k+1)):
        A = [k*((i+1)*(p+[0])[i+1]-i*p[i])+D*p[i] for i in range(5)]
        window = [1,0,0,0,0]
        for n in range(1,max(targets)+1):
            numerator = sum((A[i-1]-(n-i)*B[i])*window[i-1] for i in range(1,6))
            term, remainder = divmod(numerator, n)
            assert remainder == 0 and term > 0
            window = [term]+window[:-1]
            if n in ans:
                ans[n][kind] = term
    return ans


def marked_counts(k, targets, tick=128):
    # Derive weights by assigning each of four lanes either a mark or absence.
    w = []
    for j in range(5):
        labels = set(range(1,j+1))
        total = 0
        for lanes in product(range(j+1), repeat=4):
            if labels.issubset(lanes):
                total += (2*tick)**sum(x!=0 for x in lanes)
        w.append(total)
    assert w[0]==1
    H = {n:comb(n+k-1,n) for n in targets}
    S = {n:1 for n in targets}
    placeH, placeS = H.copy(), S.copy()
    win = [1,0,0,0]
    for j in range(1,min(4*k,max(targets))+1):
        nL = sum(((k+1)*i-j)*w[i]*win[i-1] for i in range(1,5))
        L, rem = divmod(nL,j)
        assert rem==0 and L>0
        win = [L]+win[:-1]
        for n in targets:
            if j<=n:
                placeS[n], r = divmod(placeS[n]*(n-j+1), j)
                placeH[n], t = divmod(placeH[n]*(n-j+1), k+j-1)
                assert r==t==0
                S[n] += L*placeS[n]
                H[n] += L*placeH[n]
    return {n:dict(signed=S[n],histograms=H[n]) for n in targets}


def count_checks():
    x = rational_counts(K, TARGETS)
    assert x==marked_counts(K,TARGETS)
    out = {}
    for n,row in x.items():
        assert row["histograms"]>row["signed"]>257**(4*n)
        out[n] = {kind:widths(c) for kind,c in row.items()}
        out[n]["best_fixed_counts_bits"]=(257**(4*n)-1).bit_length()
        if "--hex" in sys.argv:
            out[n]["exact_hex"]={k:hex(v) for k,v in row.items()}
    return out


def brute_counts():
    records = list(product(range(2), product(range(-1,2),repeat=4)))
    h, s = set(), set()
    for (k,u),(j,v) in product(records,repeat=2):
        a = [0]*8
        for key,row in ((k,u),(j,v)):
            for ell,z in enumerate(row):
                a[4*key+ell] += z
        s.add(tuple(a))
        h.add((int(k==0)+int(j==0),tuple(a)))
    answer = {2:dict(histograms=len(h),signed=len(s))}
    assert rational_counts(2,(2,),1)==marked_counts(2,(2,),1)==answer
    return answer[2]


def queries(r):
    return [(a,b) for a in range(-r,r+1) for b in range(-r,r+1) if 0<abs(a)+abs(b)<=r]


def direction(q):
    a,b = q
    d = gcd(a,b)
    if a<0 or (a==0 and b<0):
        d = -d
    return a//d, b//d


def project(P,q):
    a,b = q
    d = defaultdict(int)
    for (x,y),c in P.items():
        d[a*x+b*y] += c
    return tuple(sorted((k,v) for k,v in d.items() if v))


def multiply(P,q):
    a,b = q
    out = P.copy()
    for (x,y),c in P.items():
        t = x-b,y+a
        out[t] = out.get(t,0)-c
    return {k:v for k,v in out.items() if v}


def cost(P):
    return sum((abs(v)+127)//128 for v in P.values())


def physical_difference(P):
    # Construct two prefixes realizing a difference in the first lane.
    # Each triple denotes x,y and that tick. The other three ticks are zero.
    assert cost(P)<=2048
    xmin = min(x for x,y in P)
    ymin = min(y for x,y in P)
    rows = []
    translated = {}
    for (x,y),c in P.items():
        x,y = x-xmin-128,y-ymin-128
        translated[x,y]=c
        m = (abs(c)+127)//128
        rows.extend((x,y,(c+i)//m) for i in range(m))
    assert len(rows)==cost(P) and all(-128<=u<=128 for row in rows for u in row)
    A = rows[::2]
    B = [(x,y,-c) for x,y,c in rows[1::2]]
    A += [(0,0,0)]*(1024-len(A))
    B += [(0,0,0)]*(1024-len(B))
    assert len(A)==len(B)==1024
    suffix = [(x,y,-c) for x,y,c in B]
    for prefix, expected in ((B,{}),(A,translated)):
        result = defaultdict(int)
        for x,y,c in prefix+suffix:
            result[x,y]+=c
        assert {k:c for k,c in result.items() if c} == expected
    return max(len(rows[::2]),len(rows[1::2]))


def width_checks():
    P = {(0,0):1}
    summary = {}
    old = set()
    W = 0
    for r in range(1,17):
        Q = queries(r)
        D = {direction(q) for q in Q}
        new = D-old
        phi = sum(gcd(i,r)==1 for i in range(1,r+1))
        W += r*phi
        assert len(Q)==2*r*(r+1) and len(new)==2*phi
        assert sum(abs(a) for a,b in D)==sum(abs(b) for a,b in D)==W
        rec = dict(queries=len(Q),directions=len(D),width=W)
        if W<=256:
            for q in sorted(new):
                P=multiply(P,q)
            assert P and all(max(k[j] for k in P)-min(k[j] for k in P)==W for j in (0,1))
            assert all(not project(P,q) for q in sorted(D))
            assert project(P,(1,r))
            rec.update(sites=len(P),largest=max(map(abs,P.values())),l1=sum(map(abs,P.values())),
                       minimum_rows=cost(P))
            if cost(P)<=2048:
                rec["max_nonzero_rows_per_prefix"]=physical_difference(P)
        old=D
        summary[r]=rec
    assert summary[10]["width"]==217 and summary[11]["width"]==327
    assert summary[16]==dict(queries=544,directions=160,width=863)
    high=sorted(D,reverse=True)
    assert sum(abs(a) for a,b in high[:20])==248
    assert sum(abs(a) for a,b in high[:21])==259
    assert sum(sorted((abs(b) for a,b in D),reverse=True)[:20])==248
    # One concrete fixed, non-axis-aligned, mixed-magnitude query batch.
    batch = ((8,8), (-3,7), (9,-7), (-11,-3))
    B={(0,0):1}
    for q in batch:
        B=multiply(B,direction(q))
    assert B and all(not project(B,q) for q in batch)
    assert project(B,(1,0))
    extra = dict(minimum_unrestricted_separating_subset=21, example=high[:21],
                 batch=batch, batch_prefix_rows=physical_difference(B))
    return summary,extra


def toy_checks():
    # Exact small midpoint equivalence classes, scalar payloads in {-1,0,1}.
    keys=list(product(range(2),repeat=2))
    prefixes=set()
    for (i,u),(j,v) in product(product(range(4),(-1,0,1)),repeat=2):
        a = [0]*4
        a[i]+=u
        a[j]+=v
        prefixes.add(tuple(a))
    ans={}
    for r in (1,2):
        dirs=sorted({direction(q) for q in queries(r)})
        groups=Counter(tuple(project(dict(zip(keys,x)),q) for q in dirs) for x in prefixes)
        ans[r] = dict(arrays=len(prefixes),classes=len(groups),
                      colliding_pairs=sum(comb(i,2) for i in groups.values()))
        assert (len(groups)<len(prefixes))==(r==1)
    return ans


def restricted_checks():
    # Different radius shells include all primitive norms dividing that shell.
    bands = {}
    for high in range(1,17):
        seen = set()
        smallest = None
        for low in range(high,0,-1):
            seen.update(direction(q) for q in queries(low) if sum(map(abs,q))==low)
            a = sum(abs(q[0]) for q in seen)
            b = sum(abs(q[1]) for q in seen)
            assert a==b
            if low==high:
                shell=a
            if a>256 and smallest is None:
                smallest=[low,high,a]
        bands[high]=dict(shell_width=shell,shortest_separating_band=smallest)
    assert max(b["shell_width"] for b in bands.values())==171
    fixed = {}
    for a,b in ((1,0),(1,1),(15,1)):
        levels=257*(a+b)-a*b
        assert levels==len({a*i+b*j for i in range(257) for j in range(257)})
        S=rational_counts(levels,(1024,))[1024]["signed"]
        fixed[f"{a},{b}"]=dict(projected_keys=levels,signed_bits=(S-1).bit_length())
    return dict(shells=bands,fixed_direction=fixed)


def static_checks():
    # Each subset whose axis loads both fit is realized exactly by its product
    # if aggregate coefficients are unbounded. The zero array is one more case.
    directions=sorted({direction(q) for q in queries(16)})
    dp=[[0]*257 for _ in range(257)]
    dp[0][0]=1
    for a,b in directions:
        a,b=abs(a),abs(b)
        for i in range(256,a-1,-1):
            row,src=dp[i],dp[i-a]
            for j in range(256,b-1,-1):
                row[j]+=src[j-b]
    upper=1+sum(map(sum,dp))
    lower=1+sum(comb(len(directions),i) for i in range(12))
    assert 0<lower<=upper<2**160
    return dict(physical_pattern_lower=lower,physical_bits_lower=(lower-1).bit_length(),
                unrestricted_patterns=upper,unrestricted_bits=(upper-1).bit_length())


def main():
    counts = count_checks()
    brute = brute_counts()
    summary,extra = width_checks()
    toy = toy_checks()
    print(json.dumps(dict(keys=K,counts=counts,two_key_brute=brute,radius=summary,
                          subsets=extra,toy=toy,restricted=restricted_checks(),static=static_checks()),indent=2))


if __name__=="__main__":
    main()
