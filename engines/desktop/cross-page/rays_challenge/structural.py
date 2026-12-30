"""Exact public checks for projections, input bounds and replay. No scoring."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from math import gcd
import os
from pathlib import Path
import sys

assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site
assert os.sched_getaffinity(0) == {2}
src=Path(__file__).with_name("generator.py")
spec=spec_from_file_location("sealed_rays",src)
g=module_from_spec(spec)
spec.loader.exec_module(g)
SEED=b'rays structural public v1'


def canonical(q):
    a,b=q
    k=gcd(a,b)
    if a<0 or (a==0 and b<0):
        k=-k
    return a//k,b//k


def order(family,q):
    a,b=q
    n=a+abs(b)
    if family=="mixed":
        return 0
    if family=="mosaic":
        return 18 if n<=4 else 12
    if family=="nulls":
        return None if n<=5 else 20
    if family=="switches":
        return 16 if q in ((1,-1),(2,-1),(1,0)) else 3
    if family=="braid":
        return 18 if q in ((1,2),(1,-1)) else 2
    if family=="matched":
        return 16 if q==(1,0) else 1
    if family=="resonance":
        return 12 if q in ((1,-2),(1,-5),(1,4)) else 3
    if family=="coupling":
        return 18 if b==0 else 17 if a==0 else 2
    raise ValueError(family)


def pack(rows):
    # |sum(v*k^j)| <= 2^18 * 2048^20 = 2^238. Base 2^240 is larger
    # than twice that bound. The packed moment is zero iff every lane is zero.
    for x,y,*v in rows:
        yield x,y,sum(c<<(240*j) for j,c in enumerate(v))


def check_directions(family,physical,reps):
    rows=list(pack(physical))
    for q in reps:
        a,b=q
        expected=order(family,q)
        bins=defaultdict(int)
        for x,y,c in rows:
            bins[a*x+b*y]+=c
        if expected is None:
            assert not any(bins.values()),(family,q)
            continue
        values=[(k,c) for k,c in bins.items() if c]
        assert values,(family,q)
        for m in range(expected+1):
            nonzero=bool(sum(c for k,c in values))
            assert nonzero==(m==expected),(family,q,m,expected)
            if not nonzero:
                values=[(k,k*c) for k,c in values]


def fingerprint(item):
    return sha256(repr(item).encode("ascii")).digest()


def main():
    allowed=[(a,b) for a in range(-16,17) for b in range(-16,17) if 1<=abs(a)+abs(b)<=16]
    multiplicities=Counter(map(canonical,allowed))
    assert len(allowed)==544 and len(multiplicities)==160
    assert all(v==2*(16//(q[0]+abs(q[1]))) for q,v in multiplicities.items())
    names=set()
    fps=[]
    for i,item in enumerate(g.generate(SEED)):
        n,f,p=item
        assert n==f"r{i:02d}_{f}" and n not in names and f.isascii() and f.isalpha()
        names.add(n)
        assert type(p)==tuple and len(p)==2048
        assert all(type(row)==tuple and len(row)==6 and
                   all(type(z)==int and -128<=z<=128 for z in row) for row in p)
        check_directions(f,p,multiplicities)
        fps.append(fingerprint(item))
    assert len(names)==8 and fps==[fingerprint(item) for item in g.generate(SEED)]
    print("PASS eight inputs, 160 primitive directions each, 544 queries by scaling, replay")
    print(sha256(src.read_bytes()).hexdigest())


if __name__=="__main__":
    main()
