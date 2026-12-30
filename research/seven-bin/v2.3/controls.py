"""Off-cohort signed parity, false certificate, representation and capacity controls."""
import sys,itertools,json
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sketch as s,certify as c,verify_adaptive as va
s.load(Path(sys.argv[1]))
def parity(col,sign,reverse):
    bank=s.Bank()
    points=list(itertools.product((-1,1),repeat=2))[::(-1 if reverse else 1)]
    for a,b in points:
        bank.append((0,)*3,(2*a,2*b)+(0,)*59,tuple(16*a*b*sign*int(k==col) for k in range(64)),1)
    r=(4,4)+(0,)*59
    z,v,p,R=bank.ask(bank.project(1,(0,0,0),r),16,r)
    s.need(not any(z) and s.moments(bank.Z[s.BASE])[1+col]==256*sign,'old/new distinction')
    cols=va.columns(bank)
    piv=[s.le.indices(6).index((0,0,0)),84,85,s.BASE]
    co=[round(F(sum(R[i]*q for i,q in cols[j]),sum(q*q for i,q in cols[j])<<35)) for j in piv]
    flags=[]
    for sigma in (0,sign,-sign):
        y=tuple(sigma*219*(s.S//1024)*int(k==col) for k in range(64))
        ctx,w,[(k,Z,res,target)]=c.context(bank,[(0,(y,v,p,R))])
        def test(length):
            return va.eval_one(ctx,w,bank,cols,Z,res,target,piv[:length],co[:length])[0]
        flags.extend([test(3),test(4)])
    s.need(flags==[0,0,0,1,0,0],'parity votes')
    return dict(column=col,sign=sign,reverse=reverse,votes=flags)
out=[parity(*q) for q in itertools.product((0,63),(1,-1),(False,True))]
z=s.Bank()
for k,a in zip(range(513),itertools.product(range(-8,9),repeat=3)):
    try:z.append(a,(0,)*61,(0,)*64,1)
    except ArithmeticError as e:
        s.need(k==512 and str(e)=='dictionary cap','unexpected capacity refusal')
        break
else:raise ArithmeticError('failed to stop')
s.need(len(z.hist)==z.cov.n==512,'state')
print(json.dumps(dict(parity=out,capacity_stop=513,successful_appends=z.cov.n),sort_keys=True,indent=2))
