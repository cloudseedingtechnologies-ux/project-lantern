"""Public fixture integrity checks. Never evaluates an attention answer."""
import hashlib
import json
import math
from pathlib import Path
import runpy
import struct
import sys

BASE = Path(__file__).resolve().parent
G = runpy.run_path(str(BASE/"generate.py"))
SEED = bytes(range(32))


def physical(rows, query):
    wire = bytearray(20480)
    assert len(rows)==2048
    a,b = query
    sites = {}
    groups = {}
    for i,row in enumerate(rows):
        assert type(row) is tuple and len(row)==6
        assert all(type(v) is int and -128<=v<=128 for v in row)
        raw = sum((v+128) << (9*j) for j,v in enumerate(row))
        wire[7*i:7*i+7] = raw.to_bytes(7,"little")
        x,y = row[:2]
        for d,k in ((sites,(x,y)),(groups,a*x+b*y)):
            values = d.setdefault(k,[0]*5)
            values[0] += 1
            for j,val in enumerate(row[2:],1):
                values[j] += val
    assert not any(wire[14336:])
    for i,row in enumerate(rows):
        v = int.from_bytes(wire[7*i:7*i+7],"little")
        decoded = []
        for _ in range(6):
            decoded.append((v & 511)-128)
            v >>= 9
        assert v==0 and tuple(decoded)==row
    return hashlib.sha256(wire).digest(), sites, groups


def factor_test(poly, spec):
    # Strip an unknown exponent translation and divide from the low end.
    # Tests the actual integer score sums without using the generator product.
    profile,order,extras = spec[-3:]
    data = {s:v for s,v in poly.items() if v}
    cur = [data.get(i,0) for i in range(min(data),max(data)+1)]
    assert order>0 and len(G["STEPS"][profile])>=order
    for u,v,d in list(extras)+[(1,-1,d) for d in G["STEPS"][profile][:order]]:
        assert len(cur)>d
        quot = []
        for i in range(len(cur)-d):
            assert cur[i]%u==0
            q = cur[i]//u
            quot.append(q)
            cur[i+d] -= q*v
        assert not any(cur[-d:])
        cur = quot
    assert cur in ([1],[-1])


def structural(sites, groups, spec):
    family,g,p,j0,j1,mode,profile,order,extras = spec
    assert len(groups)==p
    if order:
        k = min(4,16//(g+1))
        d = G["STEPS"][profile][:order]
        assert math.prod(512-k*t for t in d) > (1<<215)*math.prod(k*t for t in d)
        assert len(extras)<=3 and all(k*m < 1024 and abs(u)<=2 and abs(v)<=2
                                     for u,v,m in extras)
    sums = [sum(values[i] for values in groups.values()) for i in range(1,5)]
    polys = []
    if mode in ("tie","near","two_ties"):
        target = [0,0,257,259] if mode=="two_ties" else [257,259,383,509]
        assert sorted(abs(4*s) for s in sums)==[2048*m for m in target]
        for i,s in enumerate(sums,1):
            assert any(2048*site[i]!=s*site[0] for site in sites.values())
            poly = {}
            for t,group in groups.items():
                assert group[0]%4==0 and s*group[0]%2048==0
                poly[t] = group[i]-s*group[0]//2048
            if mode=="near" and abs(s)*4==257*2048:
                polys.append(poly)
            else:
                assert not any(poly.values())
    elif mode=="zero":
        assert all(not any(group[1:]) for group in groups.values())
        assert all(any(site[i] for site in sites.values()) for i in range(1,5))
    else:
        polys = [{t:group[i] for t,group in groups.items()}
                 for i,s in enumerate(sums,1)
                 if s==0 and any(v[i] for v in groups.values())]
        assert len(polys)==(4 if mode=="tiny" else 1)
        constants = sum(all(v[i]==0 for v in groups.values()) for i in range(1,5))
        assert constants==(2 if mode=="sparse" else 0)
        if mode in ("mixed","sparse"):
            assert any(all(abs(v[i])==96*v[0] for v in groups.values())
                       for i in range(1,5))
        if family in ("full_cost","old_33","max_single"):
            assert all(all(v[1:]) for v in groups.values())
    assert bool(order)==bool(polys)
    for poly in polys:
        factor_test(poly,spec)


def check(seed):
    if not __debug__:
        raise RuntimeError("enable assertions")
    h = hashlib.sha256()
    wires = set()
    names = set()
    count = 0
    for i,(name,family,rows,queries) in enumerate(G["cases"](seed)):
        spec = G["PLAN"][i//2]
        assert name not in names and family==spec[0]
        names.add(name)
        assert len(set(queries))==len(queries)==12
        assert all(type(q) is tuple and len(q)==2 and all(type(t) is int for t in q)
                   and 1<=abs(q[0])+abs(q[1])<=16 for q in queries)
        assert all((-a,-b) in queries for a,b in queries)
        a,b = queries[0]
        assert sorted((abs(a),abs(b)))==[1,spec[1]]
        assert all((k*a,k*b) in queries and (-k*a,-k*b) in queries
                   for k in range(1,min(4,16//(spec[1]+1))+1))
        wire,sites,groups = physical(rows,queries[0])
        assert wire not in wires and len(sites)==spec[3+i%2]
        wires.add(wire)
        structural(sites,groups,spec)
        ordered = sorted((a*x+b*y,*v) for x,y,*v in rows)
        if i%2:
            assert (queries,ordered)==prior
        else:
            prior = queries,ordered
        h.update(name.encode()+b"\0"+family.encode()+b"\0"+wire)
        for q in queries:
            h.update(struct.pack("bb",*q))
        count += len(queries)
    assert len(wires)==32 and count==384
    return {"seed_hex":seed.hex(),"requests":count,"wires":len(wires),
            "input_digest":h.hexdigest()}


if __name__=="__main__":
    if sys.argv[1:]:
        raise SystemExit("usage: python3 -IBS selftest.py")
    actual = check(SEED)
    expected = json.loads((BASE/"expected.json").read_text(encoding="utf-8"))
    if actual!=expected:
        raise SystemExit("public fixture changed")
    print(json.dumps(actual,sort_keys=True))
