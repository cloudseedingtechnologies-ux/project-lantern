"""Common implementation timing of only the certificate step on the sealed panel."""
from pathlib import Path
import json,sys,time,statistics,os,gzip,platform
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from early import cases,salt,route,POLICIES,prefix,DIRECT,need,read,bank,sha,js
def rows():
    near=HERE.parent
    rd,stream,ref,img,_=read(near/'desktop/base',near/'centered_proof/result_v2/intervals.json')
    with gzip.open(HERE/'early.jsonl.gz','rb') as records:
        for group,i,t,R in cases(near/'desktop/base',salt()):
            earlier=json.loads(next(records))
            frozen=rd.decide(bank(R,stream,ref),t,img)
            need(earlier[1]==i and earlier[11]==sha(js(frozen)),'source')
            if route(t):
                a,k=route(t)
                yield frozen[6],a,k,rd.ORDERS[(6*a).bit_length()],frozen[3],frozen[8],earlier[-1]
        need(not records.read(1),'extra')
def go():
    inputs=list(rows())
    readers=list(POLICIES)
    times={m:[]for m in readers}
    def point(label):
        horizons=POLICIES[label];allow=label!='Full'
        counts=[]
        a=time.process_time_ns()
        for f,num,k,m,near,rule,_ in inputs:
            if allow and rule in DIRECT:
                counts.append((0,0))
            else:
                state,order,n=prefix(f,num,k,m,near,horizons)
                counts.append((order,n))
        b=time.process_time_ns()
        need(counts==[tuple(r[-1][label][2:4])for r in inputs],'decision charges')
        return b-a
    for name in readers:point(name)
    for i in range(5):
        for key in readers[i:]+readers[:i]:times[key].append(point(key))
    return dict(clock='process CPU nanoseconds',rounds=5,affinity=sorted(os.sched_getaffinity(0)),python=platform.python_version(),
                 included='Only the integer certificate step for centered-route inputs, same shadow code for each policy. Skips as declared.',
                 excluded='Input generation, bank construction, earlier reader stages, oracle, omitted wide route, frozen lane checks and ledger validation.',
                 panel=sha((HERE/'draw.json').read_bytes()),calls=len(inputs),times=times,median_ns={k:statistics.median(v)for k,v in times.items()})
if __name__=='__main__':print(json.dumps(go(),sort_keys=True,indent=2))
