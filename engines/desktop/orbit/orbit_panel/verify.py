"""Orbit v1 offline integer reference. See README.md for proof and JSON schema."""
from argparse import ArgumentParser
from bisect import bisect_left
from functools import lru_cache
from hashlib import sha256
from json import dumps
from pathlib import Path
from re import fullmatch
from struct import Struct


def _require(valid, message):
    if not valid:
        raise ValueError(message)


def inspect(rows):
    _require(type(rows) is tuple and len(rows)==2048, "stream length/type")
    for row in rows:
        _require(type(row) is tuple and len(row)==6 and
                 all(type(v) is int and -128 <= v <= 128 for v in row), "row domain")
    return len({row[:2] for row in rows})


def _buckets(rows, query):
    _require(type(query) is tuple and len(query)==2 and
             all(type(v) is int for v in query) and 1 <= sum(map(abs,query)) <= 16,
             "query domain")
    a,b = query
    groups = {}
    for x,y,u,v,w,t in rows:
        slot = groups.setdefault(a*x+b*y,[0,0,0,0,0])
        slot[0] += 1
        slot[1] += u
        slot[2] += v
        slot[3] += w
        slot[4] += t
    return groups


@lru_cache(None)
def _degree(bits):
    # Choose m=N+1 with 2*4^m/m! < 2^-bits, m>=8.
    factorial = 1
    m = 0
    while m < 8 or factorial <= (2 << (bits+2*m)):
        m += 1
        factorial *= m
    return m-1


@lru_cache(maxsize=16388)
def _exp(h,bits):
    _require(type(h) is int and -2048 <= h <= 2048, "weight domain")
    B = 1 << bits
    if h < 0:
        low, high = _exp(-h,bits)
        return B*B//high, -((-B*B)//low)
    if h == 0:
        return B,B
    num = den = 1
    for j in range(_degree(bits),0,-1):
        den *= 512*j
        num = den + h*num
    lo = (num << bits)//den
    return lo,lo+2


def _units(code):
    # Decode one nonnegative finite word in multiples of 2^-133.
    exp,frac = divmod(code,128)
    return ((128+frac) << (exp-1)) if exp else frac


_U = tuple(_units(w) for w in range(0x3f82))
_MID2 = tuple(x+y for x,y in zip(_U,_U[1:]))


def _nearest(n,d):
    """Return signed pattern and exact midpoint flag, for n/d in 2^-133 units."""
    _require(d>0, "nonpositive denominator")
    q,rem = divmod(2*abs(n),d)
    code = bisect_left(_MID2,q)
    _require(code<len(_MID2), "target outside covered range")
    tie = _MID2[code]==q and rem==0
    if _MID2[code]==q and (rem or code%2):
        code += 1
    return code | (0x8000 if n<0 else 0), tie


def _square(low,high):
    v,w = low*low, high*high
    return (0 if low<=0<=high else min(v,w)), max(v,w)


def _gate(bounds,words):
    # The denominator is shared. Subtract the squared target norm from 100
    # times the squared residual norm without division.
    d0,d1 = bounds[0]
    low = high = 0
    for (a,b),word in zip(bounds[1:],words,strict=True):
        u = _U[word & 0x7fff] * (-1 if word&0x8000 else 1)
        r0,r1 = _square(a-max(u*d0,u*d1), b-min(u*d0,u*d1))
        s0,s1 = _square(a,b)
        low += 100*r0-s1
        high += 100*r1-s0
    if high<=0:
        return "POSSIBLE"
    if low>0:
        return "IMPOSSIBLE"
    return None


def _identity(groups,words):
    # Exact Laurent-polynomial coefficient test for equality at the gate.
    # Called only for an ambiguous interval. No sign is inferred from a nonidentity.
    decoded = [_U[word&0x7fff]*(-1 if word&0x8000 else 1) for word in words]
    terms = []
    coeff = {}
    for h,(c,*sums) in groups.items():
        a = tuple(s<<126 for s in sums)
        r = tuple(w-u*c for w,u in zip(a,decoded))
        terms.append((h,a,r))
        for k,b,t in terms:
            cross = sum(100*x*y-u*v for x,y,u,v in zip(r,t,a,b))
            coeff[h+k] = coeff.get(h+k,0)+cross*(1 if h==k else 2)
    return not any(coeff.values())


def _bounds(groups,bits):
    lows, highs = [0]*5,[0]*5
    for h,values in groups.items():
        l,r = _exp(h,bits)
        for i,x in enumerate(values):
            lows[i] += x*(l if x>=0 else r)
            highs[i] += x*(r if x>=0 else l)
    intervals = [(l<<126,r<<126) if i else (l,r)
                 for i,(l,r) in enumerate(zip(lows,highs))]
    _require(intervals[0][0]>0, "mass")
    return intervals


def _certify(groups):
    first = next(iter(groups.values()))
    constant = [all(first[i]*v[0]==v[i]*first[0] for v in groups.values())
                for i in range(1,5)]
    zero = sum(1<<i for i,x in enumerate(first[1:]) if constant[i] and x==0)
    for bits in (448,896,1792,3584):
        intervals = _bounds(groups,bits)
        d0,d1 = intervals[0]
        words = []
        ties = 0
        for i,(l,r) in enumerate(intervals[1:]):
            if constant[i]:
                word,mid = _nearest(first[i+1]<<126,first[0])
                if mid:
                    ties |= 1<<i
            else:
                word,_ = _nearest(l,d1 if l>=0 else d0)
                right,_ = _nearest(r,d0 if r>=0 else d1)
                if word!=right:
                    break
            words.append(word)
        else:
            verdict = _gate(intervals,words)
            if verdict is None and _identity(groups,words):
                verdict = "POSSIBLE"
            if verdict is not None:
                return dict(words=words,ties=ties,zero=zero,verdict=verdict)
    raise ArithmeticError("interval precision exhausted")


def reference(rows,query):
    """Certify one raw tuple stream and query independently of the generator."""
    inspect(rows)
    return _certify(_buckets(rows,query))


def panel(seed,extensions=False):
    path = Path(__file__).resolve().with_name("generate.py")
    src = path.read_bytes()
    api = {"__name__":"orbit_v1", "__file__":str(path)}
    exec(compile(src,str(path),"exec"),api)
    report = dict(format="orbit-panel-v1",seed=seed.hex(),extensions=extensions,
                  generate_sha256=sha256(src).hexdigest(),rows=[])
    names,raws,sizes = set(),set(),[]
    pack = Struct("<6h").pack
    for name,family,rows,queries in api["extensions" if extensions else "cases"](seed):
        support = inspect(rows)
        sizes.append(support)
        raw = sha256(b"".join(pack(*row) for row in rows)).hexdigest()
        _require(type(name) is str and name not in names and raw not in raws,
                 "duplicate identity")
        names.add(name)
        raws.add(raw)
        _require(type(queries) is tuple and len(queries)==len(set(queries))==32,
                 "query count")
        for query in queries:
            result = _certify(_buckets(rows,query))
            report["rows"].append(dict(name=name,family=family,raw=raw,j=support,
                                       a=query[0],b=query[1],**result))
    _require(sizes==[258,513,1024,2048] if extensions else
             len(sizes)==32 and max(sizes)==257, "scope")
    return report


def main():
    parser = ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--seed",required=True,help="64 hexadecimal digits")
    parser.add_argument("--extensions",action="store_true",help="only the four larger streams")
    args = parser.parse_args()
    if not fullmatch(r"[0-9a-fA-F]{64}",args.seed):
        parser.error("seed must have exactly 64 hexadecimal digits")
    report = panel(bytes.fromhex(args.seed),args.extensions)
    print(dumps(report,ensure_ascii=True,separators=(",",":"),allow_nan=False))


if __name__ == "__main__":
    main()
