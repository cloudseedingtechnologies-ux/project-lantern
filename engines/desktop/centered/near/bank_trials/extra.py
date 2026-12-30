"""Append-only physical extension. Original sweep and all its positions remain unchanged."""
from pathlib import Path
from collections import Counter
import sys,os,argparse,json,hashlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from physical import read,schedule,config,checked_trio,expected,Z,signed,sha,js,route,order,need,Log
from spot import evidence
PIN="2ca2d4e16a0e40b7d4a7e8fcbf90fa54fcef869a873cfd90cf883024d2636b70"
COMBINED="7828f964a01ca7f72ed1b0256ec5592a06a3b10ea595059ea39910f68b584af6"
def group(o):
    d=o.extra.read_bytes()
    need(sha(d)==PIN and not o.extra.is_symlink(),'extension pin')
    obj=json.loads(d)
    rd,stream,ref,img,tab=read(o.base,o.intervals)
    slots,signed_ticks,earlier=schedule(rd,tab)
    extra=[]
    for a,k,*_ in obj['records']:
        need(type(a)==type(k)==int and a>0 and a%2==1 and 64<=k<=149,'parameters')
        t=a<<(149-k)
        need(t not in slots and route(t)==(a,k),'duplicate or route')
        extra.append(t)
    need(extra==sorted(set(extra)) and len(extra)==obj['positive_added']==31,'new count')
    union=sorted(set(slots)|set(extra))
    digest=sha(b''.join(t.to_bytes(19,'big')for t in union))
    need(digest==COMBINED and [t for t in union if t<=4397]==list(range(1,4397)),'new boundary')
    card=dict(positive=len(union),signed=2*len(union)+1,positive_sha256=digest,first_missing=4397)
    need(card==obj['combined'],'new inventory')
    return rd,stream,ref,img,earlier,card,extra
def check(o):
    rd,stream,ref,img,earlier,card,extra=group(o)
    cases=checked_trio(stream,ref)
    ledger=Log(o.rows)
    votes=Counter();rules=Counter();hist=Counter()
    combined=Counter()
    old=json.loads((HERE/'sweep.json').read_bytes())
    need(old['schedule']==earlier,'earlier receipt')
    combined.update(old['labels'])
    schedule_digest=hashlib.sha256()
    ticks=sorted(t*sg for t in extra for sg in (-1,1))
    for i,t in enumerate(ticks,earlier['signed']):
        delta=(-1,0,1)[i%3]
        b,raw,key=cases[delta]
        a,k=route(t)
        ell,m=order(a)
        need(rd.route(t)==(a,k) and rd.ORDERS[ell]==m,'lookup')
        truth=ref.solve(b,t)
        z=rd.decide(b,t,img)
        result=evidence(b,t,z,truth,ref)
        w,status,sig,near,lo,hi,f,bits,rule,pen,proof=z
        want='YES' if delta>=0 else 'NO'
        need(tuple(map(signed,Z))==w==tuple(truth['words']) and status==want and near,'words or verdict')
        need(f==expected(delta) and result==delta==proof[-1] and truth['equality']==(delta==0),'sign')
        votes[status]+=1;combined[status]+=1;rules[rule]+=1;hist[str(delta)]+=1
        ledger.add([t,a,k,m,delta,status,sig,rule,int(near),proof[-1],raw,key,sha(js(w)),sha(js(z)),sha(js(truth))])
    need(sum(votes.values())==62 and sum(combined.values())==59773,'append counts')
    return dict(status='PASS',extra_input_sha256=PIN,original_digest=earlier['positive_sha256'],combined=card,
       extra_positive=extra,extra_votes=votes,extra_rules=rules,extra_signs=hist,appended_votes=combined,
       record_fields=['tick','a','k','order','delta','status','interval','rule','near','series','raw','bank','words','vote','oracle'],
       records=ledger.close(),word_count=64*len(ticks),prior_sweep_decisions_sha256=old['decision_sha256'],
       interpretation='Only the additional 62 centered calls are executed here. Appended counts include the preserved sweep. This is a physical test, not a quotient proof check.')
def opts():
    p=argparse.ArgumentParser(description=__doc__);config(p)
    p.add_argument('--extra',type=Path,default=HERE.parent/'edge_more/extra.json')
    return p.parse_args()
if __name__=='__main__':
    os.umask(0o077)
    print(json.dumps(check(opts()),indent=2,sort_keys=True))
