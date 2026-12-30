"""Separate raw-row, signed output and post-gate debit analysis for Zero102."""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from collections import Counter
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import zero_ref as z
from fixtures_signed import new_cases
spec=spec_from_file_location('_prior_side_exercise',HERE.parent/'side_review/exercise.py')
prior=module_from_spec(spec)
spec.loader.exec_module(prior)
vote,cases,sha=prior.vote,prior.cases,prior.sha

def packet(raw):
    buf,_,_,g=prior.build(raw)
    side=bytearray(buf)
    points={}
    for q in z.QUERIES:
        start=256*((abs(q)-1)*2+int(q>0))
        m,h=buf[start:start+2]
        x=[int.from_bytes(buf[j:j+63],'little',signed=True)for j in range(start+2,start+254,63)]
        before=(tuple(x),498 if h else 102,2,m)
        visit=[]
        if not h and m<15 and max(map(abs,x))>=15<<102:
            visit=[i for i,v in enumerate(x) if not m>>i&1 and abs(v)<=1]
        if visit:
            d,*nums=prior.moment(g,{k:prior.floor768(k*q)>>518 for k in g})
        high=None
        route=[]
        for i,v in enumerate(x):
            if m>>i&1:e='zero'
            elif abs(v)>1:e='away'
            elif i not in visit:e='unknown'
            elif abs(nums[i])<<126>d>>110:
                e='q250'
                x[i]=-1 if nums[i]<0 else 1
            else:
                if high is None:high=prior.marked(g,q)
                a=high[i+1]
                if abs(a)<<126>high[0]>>513:
                    x[i]=-1 if a<0 else 1
                    e='q656'
                else:e='unknown'
            route.append(e)
            p=start+2+63*i
            side[p:p+63]=x[i].to_bytes(63,'little',signed=True)
        points[q]=(before,(tuple(x),*before[1:]),tuple(route),high is not None)
    return bytes(side),buf,g,points

def post(box,event,additional):
    # Independent tariff simulation. Input is the full base gate event.
    words=event['words'].copy()
    charge=[]
    if words:
        for j,w in enumerate(words):
            charge.append('Compare')
            if w==0:
                charge.append('Compare')
                if box[0][j]<0:
                    charge.append('Add')
                    words[j]=32768
    denied=charge[additional] if additional<len(charge) else None
    return dict(words=[] if denied else words,denied=denied,paid=charge[:additional],
                result='HOLD' if denied else event['outcome'])

def truth(raw_values):
    numeric=[];signed=[]
    for n,d,err,w in raw_values:
        if n-err<=0<=n+err:assert n==err==0
        signed.append(32768 if w==0 and n+err<0 else w)
        numeric.append(w)
    return numeric,signed

def run():
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    rom=z.table()
    total=Counter();logs=[];witness=[];controls=Counter();denials=Counter()
    max_extra=0;max_cost=0
    def reject(name,raw,b,table):
        try:z.layout(raw,b,table)
        except ValueError:controls[name]+=1
        else:raise ArithmeticError(name)
    for name,raw in [*cases(),*new_cases()]:
        p,b,g,pts=packet(raw)
        layout=z.layout(raw,p,rom)
        signed=z.signed(raw,p,rom)
        certified=z.certified(raw,p,rom)
        assert certified==z.side.certified(raw,b,rom)
        evidence=z.routes(raw,p,rom)
        assert len(layout)==32
        stats=Counter()
        for q in z.QUERIES:
            before,box,path,walk=pts[q]
            assert (box,[abs(q)])==layout[q] and path==evidence[q]
            assert signed[q]==('unknown' not in path)
            old=vote.predict(before,abs(q))
            result=vote.predict(box,abs(q))
            assert (old['outcome'],old['words'])==(result['outcome'],result['words'])
            changed=sum((v<0)-(u<0) for u,v in zip(before[0],box[0]))
            expected=Counter(old['units'])
            expected['Compare']+=changed
            assert old['credits']+changed==result['credits'] and expected==Counter(result['units'])
            stats.update(old_gate=old['credits'],base_delta=changed,changes_in_base=int(changed!=0),
                         extra_base=max(0,changed),saved_base=max(0,-changed))
            vals=prior.truth(g,q)
            real,reference=truth(vals)
            for i,(n,d,eps,w) in enumerate(vals):
                h,f,r,m=box
                rad=0 if m>>i&1 else r
                assert abs(h[i]*d-(n<<f))+(eps<<f)<=rad*d
            stats.update(calls=1,sign_walks=int(walk),changed_fields=sum(h!=k for h,k in zip(before[0],box[0])),
                         sign_low=path.count('q250'),sign_high=path.count('q656'),base_cost=result['credits'])
            stats.update([result['outcome']])
            out=post(box,result,12)
            if not result['words']:
                assert not out['words'] and not out['paid'] and not out['denied']
                continue
            ws=result['words']
            oldsign=post(before,old,12)['words']
            nzero=ws.count(0)
            nz=sum(x==0 and y<0 for x,y in zip(ws,box[0]))
            fee=4+nzero+nz
            assert Counter(out['paid'])==Counter(Compare=4+nzero,Add=nz)
            assert fee<=10 and len(out['paid'])==fee and not out['denied']
            assert [0 if x==32768 else x for x in out['words']]==ws
            if certified[q]:assert ws==real
            if signed[q] and certified[q]:assert out['words']==reference
            for cap in range(fee):
                partial=post(box,result,cap)
                assert partial['denied']==out['paid'][cap] and partial['paid']==out['paid'][:cap]
                assert not partial['words'] and partial['result']=='HOLD'
                denials[partial['denied']]+=1
            assert post(box,result,fee)==out
            max_extra=max(max_extra,fee)
            max_cost=max(max_cost,result['credits']+fee)
            stats.update(sign_known=signed[q],nearest_known=certified[q],zero_words=nzero,
                         negative_zero_words=nz,canonical_signed_mismatch=ws!=reference,
                         center_only_mismatch=oldsign!=reference,numeric_mismatch=ws!=real,
                         corrected_mismatch=out['words']!=reference,extra=fee)
            if q==1 and name in ('combined','zero_triple','false_low_sign','marked_three','marked_cross','cancel'):
                witness.append(dict(name=name,prior=ws,center_only=oldsign,new=out['words'],truth=reference,
                                    shift=[a-c for a,c in zip(box[0],before[0])],fraction=box[1],
                                    paths=path,extra=fee,base_delta=changed))
        logs.append(dict(name=name,raw=sha(raw),packet=sha(p),ledger=dict(stats)))
        total.update(stats)
        if name=='false_low_sign':
            reject('uncorrected sign',raw,b,rom)
            for i in [0,1,64,254,255,256,257,258,321,384,447,511,8191,8192,15871]:
                tmp=bytearray(p);tmp[i]^=1
                reject('altered slot or padding',raw,tmp,rom)
            reject('wrong ROM',raw,p,rom[:-1]+b'x')
            reject('short packet',raw,p[:-1],rom)
            reject('long packet',raw,p+b'x',rom)
            reject('malformed raw',raw[:-1],p,rom)
    assert max_extra==10 and sum(denials.values())==total['extra']
    return dict(status='PASS',totals=total,highest_extra=max_extra,max_with_post=max_cost,
                witness=witness,records=logs,denials=denials,rejected=controls)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
