"""Disentangle final reductions from reference errors. Independent linear replay."""
from pathlib import Path
import sys,os,math,struct,json
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from referee import group,sha,store,need,decode
from linear import vote
from synthetic import array,jsonbytes
from cross import MAIN,PARENT,RC1,OLD,HIST,SAVED,archive,pin,output
def read(p):return list(map(json.loads,p.read_bytes().splitlines()))
def check(g,b,m,result,when_none='REFUSAL'):
    v=vote(g,b,m)
    if b is None:
        need(v['status']=='REFUSAL','absent output')
        v['status']=when_none
    need(result['status']==v['status'] and result['widened_sha256']==(sha(b) if b else None),'independent comparison')
    return v
def reduced(v,y):
    # Exact 10% test against the *serial host reference only*, with no information about true y.
    u=decode(array({j:float.fromhex(x) for j,x in y}),'FP64')
    z=decode(v,'FP64')
    a=sum(i*i for i in u)
    b=sum((i-j)**2 for i,j in zip(u,z,strict=True))
    return ('PASS' if 100*b<=a else 'FAIL'),not a
def main(zfile,scores,model,extra,out):
    m=archive(zfile.read_bytes(),MAIN)
    h=archive(m.read(SAVED+'inputs/Lantern-rc2-resume.1.zip'),PARENT)
    a=archive(h.read(OLD+'inputs/'+HIST[:-1]+'.zip'),RC1)
    raw=pin(a.read(HIST+'evidence/raw.txt'),'8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66').splitlines(keepends=True)
    plan=list(map(json.loads,m.read(SAVED+'recheck/regenerated/proposal-1093.jsonl').splitlines()))
    hist=read(scores/'history.jsonl');proposals=read(scores/'proposals.jsonl');serial=read(model/'serial.jsonl')
    rows=[];corrected=Counter();guarded=Counter();original=Counter()
    ids=[];decimals=[];count=Counter();unique=set()
    for i in range(618):
        src=bytes.fromhex(raw[i*19].split()[-1].decode());g=group(src)
        for key in range(i*6,i*6+6):
            x,y,r=hist[key],proposals[key],serial[key]
            w=raw[i*19+9+key%6];mode=x['format'];p=plan[i]
            need(r['raw_sha256']==sha(w)==x['raw_sha256'] and x['stored_sha256']==p['stored']==sha(src),'binding')
            need((x['index'],mode,x['fallback'])==(y['index'],y['format'],y['fallback'])==(r['index'],r['format'],r['fallback']),'selection')
            z=None if w.split()[-1]==b'-' else bytes.fromhex(w.split()[-1].decode())
            test=p['modes'][mode]
            b=bytes(8*p['axis'])+bytes.fromhex(test['z'])+bytes(8*(63-p['axis'])) if test['deliver'] else None
            v=check(g,z,mode,x);v2=check(g,b,mode,y,'WITHHELD')
            for t in (v,v2):count[t['status']+'/'+str(t.get('bits','-'))]+=1
            s=x['status'];need(s==r['exact'],'exact label');decimals.append([sha(w),s,r['host']])
            if z is None:stable=zero_hold='NO DELIVERY'
            else:
                stable,zero=reduced(z,r['host_reference'])
                zero_hold='HOLD' if zero else stable
            original[s+' / '+r['host']]+=1;corrected[s+' / '+stable]+=1;guarded[s+' / '+zero_hold]+=1
            if (s,r['host'])==('FAIL','PASS'):
                ids.append(bytes.fromhex(sha(w)));unique.add((x['stored_sha256'],mode,x['fallback']))
            rows.append(dict(raw_sha256=sha(w),initial=r['host'],integer_reduction=stable,zero_abstain=zero_hold,
                             linear=v,linear_proposal=v2))
    alt=json.loads(extra.read_bytes())
    need(len(rows)==len(serial)==len(hist)==len(proposals)==3708,'identity count')
    need(alt['raw_votes_sha256']==sha(json.dumps(decimals,separators=(',',':')).encode()) and
         alt['ordered_raw_hashes_sha256']==sha(b''.join(ids)) and alt['counts']==dict(original),'independent decisions')
    out.mkdir(mode=0o700)
    output(out/'rows.jsonl',rows)
    store(out/'summary.json',jsonbytes(dict(calls=3708,independent_exact_and_serial_match=3708,unique_missed_settings=len(unique),
        original=dict(original),exact_reduction_only=dict(corrected),exact_reduction_and_abstain_on_zero=dict(guarded),
        arithmetic_precision_linear=dict(count),observed_producer_execution=False)))
if __name__=='__main__':
    os.umask(0o077)
    main(*map(Path,sys.argv[1:]))
