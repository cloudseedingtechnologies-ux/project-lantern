"""Two post hoc counterexamples to the retrospective J>=64 seal selector.

Replay from the kit directory with Bash:
    set -o pipefail && python3 -IBS audit31/support.py | cmp - audit31/support.json

Each of the J keys receives 2048/J identical rows with one constant tick
across all four lanes. Positive exponential weighting leaves that value
unchanged for every signed query. The exact outputs are all +0 or all +1.
Each arm is priced independently, without any selector overhead.
"""
import hashlib, json, runpy, struct, types
from pathlib import Path

def main():
    root=Path(__file__).resolve().parents[1]
    engine=runpy.run_path(str(root/'engine.py'))
    qlist=tuple(q for q in range(-16,17) if q)
    experiments=[]
    labels={}
    for J,tick,word in ((32,0,0),(64,128,0x3f80)):
        raw=b''.join(struct.pack('<5h',k,*([tick]*4))*(2048//J) for k in range(1,J+1))
        pin=hashlib.sha256(raw).hexdigest()
        labels[pin]={q:('YES',(word,)*4) for q in qlist}
        experiments.append(('posthoc','J'+str(J),pin,raw,qlist))
    # Substitute only the input feed and the closed-form answer oracle in a
    # private copy of the original function scope. All metering paths are intact.
    original=engine['tariff']
    env=dict(original.__globals__,inputs=lambda:iter(experiments),truth=lambda:labels)
    tariff=types.FunctionType(original.__code__,env)
    data=list(tariff())
    if len(data)!=128:raise ValueError('call count')
    results=[]
    branch,eager=engine['methods']
    for _,name,pin,_,_ in experiments:
        J=int(name[1:])
        record=dict(keys=J,copies=2048//J,raw_sha256=pin,tick=0 if J==32 else 128,
                    word='%04x'%labels[pin][1][1][0],forecast=eager if J>=64 else branch,arms={})
        for m in (branch,eager):
            rr=[r for r in data if r['raw']==pin and r['method']==m]
            if tuple(r['q'] for r in rr)!=qlist or any(r['result']!='YES' for r in rr):
                raise ValueError('coverage')
            if len({r['setup'] for r in rr})!=1 or len({r['total'] for r in rr})!=1:
                raise ValueError('unequal queries or setup')
            total=rr[0]['setup']+sum(r['total'] for r in rr)
            record['arms'][m]=dict(setup=rr[0]['setup'],each=rr[0]['total'],
                queries=len(rr),after_init=total,cold=1316+total,packet=rr[0]['packet'])
        delta=record['arms'][branch]['cold']-record['arms'][eager]['cold']
        record.update(branch_minus_eager=delta,winner=eager if delta>0 else branch)
        if delta==0 or record['winner']==record['forecast']:raise ValueError('counterexample')
        results.append(record)
    print(json.dumps(dict(scope='post hoc controls, not in either panel',init_per_arm=1316,
                    outcomes=results),indent=2,sort_keys=True))
if __name__=='__main__':main()
