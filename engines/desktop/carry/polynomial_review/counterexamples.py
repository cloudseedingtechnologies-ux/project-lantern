"""Concrete projection-mode certificates for the two public polynomial ROMs."""
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
REF = run_path(str(HERE/"verify.py"))
FLOW = run_path(str(HERE.parent/"pairing_review"/"dual.py"))
sys.path.insert(0, str(HERE.parent/"study"))
import device


def example(d, tags, tables):
    _, A, B, _ = REF["_poly"](d)
    gains = [x+y-b for x,y,b in zip(A,A[1:],B)]
    slack = min(b-abs(x-y) for x,y,b in zip(A,A[1:],B))
    if slack < 0 or min(gains) < 0:
        raise ArithmeticError("price metric")
    gap, i = max((gains[j+1]-gains[j],j) for j in range(255) if gains[j] > 0)
    if gap <= 0:
        raise ArithmeticError("missing greedy counterexample")
    s = [0]*257
    s[i:i+3] = [1,-1,1]
    rows = [pack("<5h",j-128,s[j],0,0,0) for j in range(i,i+3)]
    rows += [pack("<5h",j,0,int(j<2),0,0) for j in range(11)]
    raw = b"".join(rows+[pack("<5h",0,0,0,0,0)]*(2048-len(rows)))
    costs = {p:REF["_price"](tuple(s),d,p) for p in "UAGL"}
    opt = FLOW["cost"](s,A,B)
    if opt != costs["A"] or costs["G"] != opt+gap:
        raise ArithmeticError("wrong flow price")
    for tag in tags:
        tree = device.build(tag,raw,7,tables[tag])
        REF["verify"](raw,tag,tree,tables[tag])
        if tag.startswith("Mix") and tree[511] != 2:
            raise ArithmeticError("not projection mode")
        policy = REF["_MIX"].get(tag,tag[0])
        if int.from_bytes(tree[21:25],"little") != costs[policy]:
            raise ArithmeticError("price field")
    return dict(keys=[i-128,i-127,i-126],tick_sums=[1,-1,1],occupied=14,active=5,
                prices=A[i:i+3],edges=B[i:i+2],costs=costs,checked_tags=tags,
                greedy_gap=gap,min_lipschitz_slack=slack,min_pair_gain=min(gains),
                raw_sha256=sha256(raw).hexdigest())


tags = {9:("U9","G9","A9","L9"), 13:("U13","A13","Mix","MixG","MixU","MixL")}
tables = device.tables(tags[9]+tags[13],None)
print(json.dumps({"cpu_affinity":sorted(os.sched_getaffinity(0)),
                  "source_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
                  "cases":{d:example(d,t,tables) for d,t in tags.items()}},indent=2))
