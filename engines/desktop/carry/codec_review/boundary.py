"""Construct a synthetic, two-sided threshold test for the Mix split fallback."""
from bisect import bisect_right
from math import factorial, comb
from pathlib import Path
from struct import pack
import sys

Q = 1 << 320
KEYS = range(-128,129)
# Each of the 81 integer floors loses <1 unit. Since |k/512| <= 1/4
# the omitted tail is below 2 * 4^(-81) / 81! < 2^-320.
DEN = tuple(512**i * factorial(i) for i in range(81))
E = {k:sum((Q*k**i)//d for i,d in enumerate(DEN)) for k in KEYS}


def require(x):
    if not x:
        raise ArithmeticError("boundary fixture")


def choices():
    # Equal row counts on either side of each product
    # z^a (z^d-1) prod_{i=1}^{p-1} (z^i-1). All values are zero.
    opts = []
    for p in range(1,12):
        span = p*(p-1)//2
        for gap in range(1,257-span):
            c = [1]
            for shift in (*range(1,p),gap):
                c = [x-y for x,y in zip([0]*shift+c,c+[0]*shift)]
            a = -(span+gap)//2
            neg = tuple(a+i for i,x in enumerate(c) for _ in range(-x))
            pos = tuple(a+i for i,x in enumerate(c) for _ in range(x))
            delta = sum(E[k] for k in pos) - sum(E[k] for k in neg)
            require(len(neg)==len(pos) and delta>0)
            opts.append((delta,neg,pos))
    opts.sort()
    ds = [x[0] for x in opts]
    # Preserve a covering gap <= ds[0] by adding an option with step
    # no larger than the current total span plus the smallest step.
    chosen = []
    total = 0
    while total < Q//100:
        opt = opts[bisect_right(ds,total+ds[0])-1]
        total += opt[0]
        chosen.append(opt)
    return chosen


def fixture(steps, side):
    # N = 4*z^(-55)*(z-1)^13, all four axes identical. One subnormal
    # unit is within 10% precisely when 9*N*2^126 <= 10D <= 11*N*2^126.
    rows = []
    for j in range(14):
        v = 4*(-1)**(13-j)*comb(13,j)
        m = (abs(v)+127)//128
        x,r = divmod(v,m)
        rows += [(-55+j,x+(i<r)) for i in range(m)]
    N = sum(E[k]*v for k,v in rows)
    target = (11*(N << 126))//10 + side*(Q>>75)
    left = 2048-len(rows)-sum(len(neg) for _,neg,_ in steps)
    start = sum(E[k] for k,_ in rows)+sum(E[k] for _,neg,_ in steps for k in neg)
    k = max(i for i in KEYS if start+left*E[i]<=target)
    rem = target-start-left*E[k]
    count,rem = divmod(rem,E[k+1]-E[k])
    require(0<=count<=left and rem<sum(val for val,_,_ in steps))
    rows += [(k,0)]*(left-count) + [(k+1,0)]*count
    for val,neg,pos in reversed(steps):
        inc = rem>=val
        rows += [(i,0) for i in (pos if inc else neg)]
        rem -= val*inc
    require(0<=rem<steps[0][0] and len(rows)==2048)
    # Integer enclosures distinguish both sides without reading reader outputs.
    D = sum(E[k] for k,_ in rows)
    eD = 82*2048
    eN = 82*sum(abs(v) for _,v in rows)
    require(side*(10*D-11*(N<<126))>10*eD+11*(eN<<126))
    require(10*(D-eD)>9*((N+eN)<<126))
    require((N+eN)<<126 < D-eD)
    return b"".join(pack("<5h",k,v,v,v,v) for k,v in rows)


def main():
    steps = choices()
    pairs = [(side,fixture(steps,side)) for side in (-1,1)]
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here),str(here.parent/"study")]
    from verify import verify
    import device, mix
    tables = mix.make(["Mix","MixU","MixG","MixL"])
    for side,raw in pairs:
        for tag in sorted(tables):
            tree = device.build(tag,raw,7,tables[tag])
            require(verify(raw,tree[512:2048]) and tree[511]==3)
            result = device.read(tag,tables,1,7,tree)
            stages = [r["action"] for r in result["trace"]]
            print(side,tag,result["credits"],result["outcome"],stages)
            require(stages==["split","packed"] and result["visits"]==[1,2,3,4])
            require(result["outcome"]==("YES" if side<0 else "IMPOSSIBLE"))
            if side<0:
                require(result["words"]==(1,1,1,1))


if __name__=="__main__":
    main()
