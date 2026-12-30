"""Run taskset -c 1 python3 -IBS structural.py. Public-seed checks only."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from math import gcd
from pathlib import Path
import os
import sys

assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
assert os.sched_getaffinity(0)=={1}
src=Path(__file__).with_name("generator.py")
spec=spec_from_file_location("rp",src)
rp=module_from_spec(spec)
spec.loader.exec_module(rp)
SEED=b'public replicate structural v1'


def grouped(rows):
    result=defaultdict(lambda:[0]*5)
    for x,y,*v in rows:
        rec=result[x,y]
        rec[0]+=1
        for j,c in enumerate(v,1):
            rec[j]+=c
    return dict(result)


def sizes(rows):
    return len({row[:2] for row in rows})


def directions(family,table):
    # Pack lanes without aliasing. For degree j <= 17 every absolute
    # projected moment is at most 2^18 * 2048^17 = 2^205.
    sites=[(x,y,sum(w<<(208*j) for j,w in enumerate(v)))
           for (x,y),(m,*v) in table.items() if any(v)]
    exact={"spread":(1,1),"dense":(1,1),"branches":(1,0),"combination":(1,-1)}
    ordinary={"spread":12,"dense":12,"branches":10,"combination":16}
    observed=Counter()
    for a in range(17):
        for b in range(-16,17):
            n=a+abs(b)
            if n>16 or gcd(a,b)!=1 or (a==0 and b<0):
                continue
            bins=defaultdict(int)
            for x,y,v in sites:
                bins[a*x+b*y]+=v
            if (a,b)==exact[family]:
                assert all(c==0 for c in bins.values()),(family,a,b)
                observed[None]+=1
                continue
            order=17 if n<=(3 if family=="branches" else 4) else ordinary[family]
            values=[(k,v) for k,v in bins.items() if v]
            for j in range(order+1):
                assert bool(sum(v for _,v in values))==(j==order),(family,a,b,j,order)
                values=[(k,v*k) for k,v in values]
            observed[order]+=1
    assert sum(observed.values())==160 and observed[None]==1
    return observed


def main():
    items=list(rp.generate(SEED))
    assert len(items)==len({n for n,f,p in items})==8
    assert items==list(rp.generate(SEED))
    for i,(n,f,p) in enumerate(items):
        assert n==f"s{i:02d}_{f}" and f.isalpha() and f.isascii()
        assert type(p)==tuple and len(p)==2048
        assert all(type(row)==tuple and len(row)==6 and
                   all(type(k)==int and -128<=k<=128 for k in row) for row in p)
    for (_,f,p),(_,g,q) in zip(items[::2],items[1::2]):
        A=grouped(p)
        assert f==g and A==grouped(q)
        changed=sum((Counter(p)-Counter(q)).values())
        assert changed>0
        seen=directions(f,A)
        print(f,sizes(p),changed,dict(seen))
    assert Counter(row[2:] for row in items[0][2])==Counter(row[2:] for row in items[2][2])
    assert sizes(items[0][2])>sizes(items[2][2])
    print("PASS exact pairs, different payloads, directions, replay")
    print(sha256(src.read_bytes()).hexdigest())


if __name__=='__main__':
    main()
