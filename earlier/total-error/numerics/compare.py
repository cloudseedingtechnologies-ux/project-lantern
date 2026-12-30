"""Independent high-precision point check. Uses only the common input recipe.
These point evaluations help catch regressions. The integer interval test carries the guarantee."""
from decimal import Decimal as D,localcontext
from pathlib import Path
import json,struct,sys
from receiver import fixture

def mean(s,v):
    a=[(D(x)/64).exp() for x in s]
    return [sum(D(x)*t for x,t in zip(column,a))/64/sum(a) for column in zip(*v)]
def norm(x):return sum(t*t for t in x).sqrt()
def dist(x,y):return norm([a-b for a,b in zip(x,y)])
def run(p):
    report=json.loads((p/'receipt.json').read_text())
    raw=(p/'returns.f32le').read_bytes()
    bad=pass_ct=0
    with localcontext() as ctx:
        ctx.prec=108
        for k,r in enumerate(report['proofs']):
            s,v,t,u=fixture(k)
            h=[D.from_float(f) for f in struct.unpack_from('<64f',raw,k*256)]
            y=mean(s,v);b=mean(t,u);a=mean(s[:8],v[:8]);c=mean(t,v[:8])
            measured=dict(score=dist(a,c),eta=dist(c,b),rho=dist(b,h),
                          omission=dist(y,a),total=dist(y,h))
            ceilings=r['upper_units']
            for label,x in measured.items():
                # The slack is solely for the point-comparison diagnostic.
                if x>D(ceilings[label])/(D(2)**149)+D('1e-97'):raise ArithmeticError((k,label))
            ok=10*dist(y,h)<=norm(y)
            if (r['direct']=='pass')!=ok or r['direct']=='hold':raise ArithmeticError(k)
            pass_ct+=ok
            bad+=int(k%7==0 and not ok)
    if len(report['proofs'])!=60 or bad!=9:raise ArithmeticError('coverage')
    print('60 heads, 3840 coordinates, 300 term checks. Pass',pass_ct,'fail',60-pass_ct,'including all',bad,'deliberate offsets.')
if __name__=='__main__':run(Path(sys.argv[1]))
