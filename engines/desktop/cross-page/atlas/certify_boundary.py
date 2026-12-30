"""Outward rational bounds on optimum BF16 error for the threshold controls."""
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
B = run_path(str(HERE/"bench.py"))
T = run_path(str(HERE.parent/"plane_truth"/"oracle.py"))
F = run_path(str(HERE/"boundary.py"))
SCALE = 10**20


def test(delta,buf):
    rows,estimate = F["boundary"](delta)
    dl = dh = nl = nh = 0
    for x,y,v,b,c,d in rows:
        if y or b or c or d:
            raise ArithmeticError("one-dimensional control expected")
        lo,hi = T["_weight"](x,384)
        dl += lo
        dh += hi
        nl += v*(lo if v>=0 else hi)
        nh += v*(hi if v>=0 else lo)
    ml,mh = Fraction(nl<<126,dh),Fraction(nh<<126,dl)
    if not Fraction(1,2)<ml<=mh<1:
        raise ArithmeticError("nearest word must be the least positive subnormal")
    # y in (1/2,1) minimum units gives eta = 1/y - 1.
    lower = (1/mh-Fraction(11,10))*SCALE
    upper = (1/ml-Fraction(11,10))*SCALE
    floor = lower.numerator//lower.denominator
    ceil = -((-upper.numerator)//upper.denominator)
    if not (floor*ceil>0 and ceil-floor<=1):
        raise ArithmeticError("inconclusive offset")
    tree,_ = B["build"](rows,buf)
    event = B["read"](tree,buf,(1,0))
    actual = "POSSIBLE" if ceil<0 else "IMPOSSIBLE"
    verdict = "YES" if actual=="POSSIBLE" else "IMPOSSIBLE"
    if event["outcome"] not in ("HOLD",verdict):
        raise ArithmeticError("incorrect classification")
    if min(abs(floor),abs(ceil)) >= SCALE//10**10 and event["outcome"]!=verdict:
        raise ArithmeticError("unexpected HOLD beyond the analytical separation")
    return dict(requested_offset=delta,lower_offset_units=floor,upper_offset_units=ceil,
                nearest_word=1,feasibility=actual,outcome=event["outcome"],
                record_digest=sha256(tree).hexdigest())


if __name__ == "__main__":
    table=B["make"]()
    inputs=("bench.py","kernel.py","boundary.py","certify_boundary.py","../referee/truth.py",
            "../plane_truth/oracle.py")
    result = [test(z,table) for z in ("-1.001e-6","-1e-10","-1e-13","0","1e-13","1e-10","1.001e-6")]
    print(json.dumps({"offset_units_per_one":SCALE,"cases":result,
                      "source_sha256":{x:sha256((HERE/x).read_bytes()).hexdigest() for x in inputs},
                      "cpu_affinity":sorted(os.sched_getaffinity(0))},indent=2,sort_keys=True))
