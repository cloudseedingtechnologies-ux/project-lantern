"""Score submitted decisions independently using the pinned dense Walsh reader.
The CLI also compares order pairs by raw values, words and submitted proofs.
No imports of either candidate or of the proposal generator.
"""
import json,hashlib,gzip,random,sys
from pathlib import Path
from collections import Counter
def need(a,s):
    if not a:raise ValueError(s)
def sha(x):return hashlib.sha256(x).hexdigest()
def target(O,box):
    D,g,v,w=box
    low=[O.bf16(x-w,16*(D+g if x>=w else D)) for x in v]
    high=[O.bf16(x+w,16*(D if x>=-w else D+g)) for x in v]
    need(low==high and len(low)==64,'nearest oracle unavailable')
    return ''.join(low)
def counts(rr,tag):
    selected=[r[tag] for r in rr]
    good=[q for q in selected if q['action']=='replaced']
    return dict(actions=Counter(q['action'] for q in selected),nearest_replacements=sum(q['nearest'] for q in good),
        accurate_lost=sum(r['old']=='PASS' and r[tag]['action']!='kept' for r in rr),
        missed_wrong_originals=sum(r['old']=='FAIL' and r[tag]['action']!='replaced' for r in rr),
        attempted=sum(q['attempted'] for q in selected),peak=max(q['terms'] for q in selected),
        returned_terms=sum(q['terms'] for q in selected if q['action']!='HOLD'),
        worst_changed_upper_ppq=max((q['upper'] for q in good),default=None))
def run(root,folder):
    module=root/'independent/oracle.py'
    need(sha(module.read_bytes())=='796d2410e095e45bfdf0bdc3fcd7963eb9145c43e9cc9ae48e85aa5c052a5b1d','pinned reference')
    sys.path.insert(0,str(root/'independent'))
    import oracle as O
    pg=O.poly_grid(O.files_from(root/'drive')['v22/poly.json'])
    data=gzip.decompress((folder/'calls.jsonl.gz').read_bytes())
    need(json.loads((folder/'lock.json').read_bytes())==dict(builds=48,queries=576,uncompressed=sha(data)),'record lock')
    incoming=iter(map(O.parse,data.splitlines()))
    records=[];unique=set();matched={};ids=set();pairs=0
    for j in range(24):
        seed=7131800+j
        n=2**(7+j//8);k=(j%8)//2
        rng=random.Random(771302+j)
        m={0:128,1:128} if k==1 else {}
        if k>=2:
            m={i:rng.randint(2,5) for i in rng.sample(range(n),1 if k==2 else 12)}
        base=O.rows_for(seed,'paired',bool(k%2))[:n]
        rows=[(*r,m.get(i,1)) for i,r in enumerate(base)]
        full=O.densify(base,'initial')
        block=[(*row[:-1],m.get(i,1)) for i,row in enumerate(full)]
        identity=sha(O.record(sorted(rows)))
        indices=list(range(n));random.Random(914502+j).shuffle(indices)
        asks=[q for q in O.draws(478011+j,n) if q[2]==16]
        for label,order in (('original',range(n)),('permuted',indices)):
            doc=next(incoming);head=[label,seed,n]
            need(doc['stream']==head and len(asks)==12,'slot')
            proof={t[0]:t[1:] for t in doc['base_proof']}
            need(len(proof)==len(doc['base_proof']),'duplicated proof')
            for query,out,b,pk in zip(asks,doc['outputs'],doc['baseline'],doc['proof'],strict=True):
                key=head+list(query[:3])
                uid=pk[0]
                need(out['key']==b['key']==key and out['id']==uid==b['id'] and uid not in ids,'question')
                ids.add(uid)
                original,words=O.problem([block[i] for i in order],query,pg)
                need(words==b['old_hex']==out['old_hex'],'original mismatch')
                box=O.summed(original)
                old=O.judge(box,words);truth=old['status']
                need(truth in ('PASS','FAIL'),'no exact reference')
                rn=target(O,box)
                row=dict(key=key,regime=k,old=truth,old_ppq=[old['lower_ppq'],old['upper_ppq']])
                for tag,t in [('wide',b),('project',out)]:
                    h=t['hex'];o=t['original']
                    action='HOLD' if h is None else 'kept' if h==words else 'replaced'
                    need(o in ('HOLD','PASS' if truth=='PASS' else 'MISS'),'sign')
                    if tag=='project':need(t['status']==action,'decision')
                    else:need((t['method']=='HOLD')==(action=='HOLD'),'base method')
                    grade=O.judge(box,h) if h else {}
                    if h:
                        need(grade['status']=='PASS' and o!='HOLD' and (truth=='PASS')==(action=='kept'),'delivery')
                        if action=='replaced':
                            need(grade['upper_ppq']<=5*10**12,'replacement')
                            if tag=='project':need(h==rn,'wrong nearest')
                    row[tag]=dict(action=action,terms=t['terms'],attempted=t.get('attempted',t['terms']),
                        nearest=h==rn,lower=grade.get('lower_ppq'),upper=grade.get('upper_ppq'))
                row['words_equal']=b['hex']==out['hex']
                clean=lambda a:{i:v for i,v in a.items() if i not in ('id','key')}
                signature=sha(O.record([doc['meta'],clean(out),clean(b),pk[1:],proof.pop(uid,None),box,rn]))
                if label=='original':
                    marker=(identity,query[3],tuple(query[2]*q for q in query[4]))
                    unique.add(marker)
                    matched[tuple(key[1:])]=signature
                    records.append(row)
                else:
                    need(matched.pop(tuple(key[1:]))==signature,'order mismatch');pairs+=1
            need(not proof,'unused witness')
    need(next(incoming,None) is None and len(records)==pairs==288 and len(ids)==576 and not matched,'incomplete proof')
    def tally(rr):
        greater=less=stable=gain=loss=0
        for row in rr:
            b,t=row['wide'],row['project']
            if row['words_equal']:stable+=1
            elif b['action']=='HOLD':gain+=1
            elif t['action']=='HOLD':loss+=1
            elif t['lower']>b['upper']:greater+=1
            elif t['upper']<b['lower']:less+=1
            else:raise ValueError('indeterminate change')
        return dict(n=len(rr),wide=counts(rr,'wide'),project=counts(rr,'project'),
             same=stable,closer=less,farther=greater,delivery_gain=gain,delivery_loss=loss)
    return dict(order_pairs=pairs,numeric_inputs=len(unique),totals=tally(records),
        strata=[tally([x for x in records if x['regime']==j]) for j in range(4)],rows=records)
if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
