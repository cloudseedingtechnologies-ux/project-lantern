"""One-dimensional slice at q=(1,0), directed eta offsets and paired ambiguity."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import time

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
B = run_path(str(HERE/"bench.py"))
A = B["A"]
F = run_path(str(HOME/"atlas"/"boundary.py"))
T = run_path(str(HOME/"plane_truth"/"oracle.py"))
UNITS = 10**28
Q = (1,0)


def require(ok,why):
    if not ok:
        raise ArithmeticError(why)


def shifted(toward):
    # The original zero-offset fixture misses 10% by about -2.24e-15.
    # Modify only zero-valued key counts. Each mixed difference changes D
    # by exp(start/512)*prod(exp(step/512)-1) with all integer counts.
    source,_ = F["boundary"]("0")
    rows = [r for r in source if r[2]]
    zeros = Counter(r[0] for r in source if not r[2])
    adjust = [(60,(1,1,1,3,3)),(61,(1,1,1,2,3))]
    if toward=="below":
        adjust.append((60,(2,2,2,4,4)))
    elif toward=="above":
        adjust.append((62,(2,2,2,2,8)))
    else:
        raise ValueError(toward)
    for start,steps in adjust:
        move = Counter({start:1})
        for s in steps:
            p = Counter()
            for k,v in move.items():
                p[k+s] += v
                p[k] -= v
            move = p
        require(sum(move.values())==0,"difference mass")
        zeros.update(move)
    require(min(zeros.values())>=0,"negative count")
    for x,v in sorted(zeros.items()):
        rows.extend([(x,0,0,0,0,0)]*v)
    require(len(rows)==2048,"row count")
    return tuple(rows)


def offsets(rows):
    d,D,n,N=0,0,0,0
    for x,y,v,*tail in rows:
        require(not y and not any(tail),"scalar slice")
        l,h=T["_weight"](x,384)
        d+=l
        D+=h
        n+=min(l*v,h*v)
        N+=max(l*v,h*v)
    lo=Fraction(n<<126,D)
    hi=Fraction(N<<126,d)
    require(Fraction(1,2)<lo<=hi<1,"closest positive unit")
    # In least-subnormal units the target lies strictly between 1/2 and 1.
    # Its best relative error is 1/y-1. Enclose eta-1/10 by integer units.
    a=UNITS*(1/hi-Fraction(11,10))
    b=UNITS*(1/lo-Fraction(11,10))
    l=a.numerator//a.denominator
    h=-((-b.numerator)//b.denominator)
    require(l*h>0 and h-l<=1,"strict offset")
    return l,h


def controls():
    for delta in ("-1.001e-6","-1e-10","-1e-13","0","1e-13","1e-10","1.001e-6"):
        yield delta,F["boundary"](delta)[0]
    for direction in ("below","above"):
        yield direction,shifted(direction)


def run():
    started,wall=time.process_time(),time.monotonic()
    buf=B["make"]()
    results=[]
    records=[]
    previous=0
    for name,rows in controls():
        l,h=offsets(rows)
        truth="YES" if h<0 else "IMPOSSIBLE"
        answer=T["reference"](rows,Q)
        require(answer.feasibility==("POSSIBLE" if h<0 else "IMPOSSIBLE"),"referee")
        original,oldcost=A["build"](rows,buf)
        old=A["read"](original,buf,Q)
        tree,cost=B["build"](rows,buf)
        event=B["read"](tree,buf,Q)
        i=B["ALL"].index(Q)
        at=(i//18)*512+28*(i%18)
        record=tree[at:at+28]
        require(cost["all544_credits"]==oldcost["credits"],"frozen setup")
        require(event["outcome"] in ("HOLD",truth),"verdict")
        require(old["outcome"] in ("HOLD",truth),"base verdict")
        if event["words"]:
            require(event["words"]==(1,0,0,0) and answer.check(event["words"])[0]=="PASS","delivery")
        if name in ("below","above"):
            require((name=="below")== (h<0) and event["outcome"]=="HOLD","closer unresolved")
            records.append(record)
        else:
            require(event["outcome"]==truth,"unresolved original")
            if name in ("-1e-13","0","1e-13"):
                require(old["outcome"]=="HOLD","original near boundary")
                previous+=1
        results.append(dict(name=name,lower_units=l,upper_units=h,truth=truth,original=old["outcome"],
            refined=event["outcome"],words=event["words"],online_credits=event["credits"],
            setup_credits=cost["credits"],normalization_credits=cost["normalization_credits"],
            record_hex=record.hex(),tree_sha256=sha256(tree).hexdigest(),
            original_tree_sha256=sha256(original).hexdigest()))
    require(previous==3 and len(records)==2 and records[0]==records[1],"paired ambiguity")
    paths=["atlas_refine/"+s for s in ("bench.py","kernel.py","close.py")]
    paths.extend(("atlas/boundary.py","plane_truth/oracle.py","referee/truth.py"))
    pins={x:sha256((HOME/x).read_bytes()).hexdigest() for x in paths}
    print(json.dumps(dict(result="PASS",cases=results,offset_units_per_one=UNITS,
          resolved_original_holds=previous,opposite_truth_identical_record=True,
          source_sha256={**B["PINS"],**pins},
          runtime=dict(cpu_affinity=sorted(os.sched_getaffinity(0)),
          cpu_seconds=round(time.process_time()-started,6),wall_seconds=round(time.monotonic()-wall,6))),
          indent=2,sort_keys=True))


if __name__=="__main__":
    run()
