"""One optional threshold test. Costs n+1 rank trials, with an exact integer bound.
Post hoc after the prior 2,839 cases. Do not use a rank upper bound as a witness."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from solver import solve,load,validate,dot,need,digest
def root(x):
    validate(x)
    v=x['v0'];u=x['u'];a=x['a'];c=x['c'];n=len(c)
    d=dot(v,v)-a*a+sum(dot(r,r)-b*b for r,b in zip(u,c))
    H=sorted(2*(dot(v,r)-a*b) for r,b in zip(u,c))
    J=[2*(dot(u[i],u[j])-c[i]*c[j]) for i in range(n) for j in range(i)]
    # Any integer works, choose the nearest integer to the mean, ties up.
    m=len(J); t=(2*sum(J)+m)//(2*m) if m else 0
    err=sum(abs(e-t) for e in J)
    s=sum(H); best=s+t*m
    for i,f in enumerate(H,1):
        s-=2*f
        best=max(best,s+t*((n-2*i)**2-n)//2)
    return dict(upper=d+err+best,pivot=t,debit=err,rank_trials=n+1)

def screened(x,budget=256):
    validate(x); n=len(x['c']);need(type(budget) is int and budget>=n+1)
    test=root(x)
    used=n+1
    guard=x['a']-sum(abs(b) for b in x['c'])
    if guard<0:
        decision='FAIL';nodes=0;witness=None
    elif test['upper']<=0:
        decision='PASS';nodes=0;witness=None
    else:
        other=solve(x,limit=budget-used)
        decision=other['verdict'];nodes=other['nodes'];witness=other['bits']
    return dict(id=x['id'],input_sha256=digest(x),**test,nodes=nodes,
                charged_visits=nodes+used,verdict=decision,bits=witness)
if __name__=='__main__':
    with open(sys.argv[1]) as f:
        for row in f:print(json.dumps(screened(load(row)),sort_keys=True))
