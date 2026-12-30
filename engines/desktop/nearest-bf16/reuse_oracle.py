"""Validate the scan-only follow-up with the dense reader. No scan imports."""
import gzip,hashlib,json,sys
from pathlib import Path
from collections import Counter
from random import Random
def sha(b):return hashlib.sha256(b).hexdigest()
def check(root,path):
    def need(b):
        if not b:raise ValueError('pinned input')
    need(sha((root/'independent/oracle.py').read_bytes())=='796d2410e095e45bfdf0bdc3fcd7963eb9145c43e9cc9ae48e85aa5c052a5b1d')
    sys.path.insert(0,str(root/'independent'))
    import oracle as O
    raw=gzip.decompress((path/'records.jsonl.gz').read_bytes())
    need(sha(raw)==json.loads((path/'lock.json').read_bytes())['sha256']=='8a1c71cdcb354f446a80ce1ac7c01e7f80569bbb72874094a460d7e15df7eaa3')
    pg=O.poly_grid(O.files_from(root/'drive')['v22/poly.json'])
    data=iter(map(O.parse,raw.splitlines()));unique=set();prior=set()
    scores=[];categories=Counter();gains=Counter();nearest=0
    for j in range(24):
        n=128<<(j//8);variant=(j//2)%4
        seed=7131800+j;label=['reuse',seed,n]
        entry=next(data)
        O.need(entry['head']==label and len(entry['rows'])==72,'coverage')
        rnd=Random(771302+j)
        m={0:128,1:128} if variant==1 else {}
        if variant>=2:
            m={i:rnd.randint(2,5) for i in rnd.sample(range(n),1 if variant==2 else 12)}
        rows=O.rows_for(seed,'paired',bool(variant%2))[:n]
        physical=[(*v,m.get(i,1)) for i,v in enumerate(rows)]
        full=[(*v[:-1],m.get(i,1)) for i,v in enumerate(O.densify(rows,'initial'))]
        queries=list(O.draws(611710+j,n))
        canon=[[label+list(q[:3]),q[3],q[4]] for q in queries]
        O.need(sha(O.record([physical,canon])[:-1])==entry['commit'],'input identity')
        stream=sha(O.record(sorted(physical)))
        def identifier(q):return stream,q[3],tuple(x*q[2] for x in q[4])
        prior.update(identifier(q) for q in O.draws(478011+j,n) if q[2]==16)
        for query,claim in zip(queries,entry['rows'],strict=True):
            unique.add(identifier(query))
            key,before,sign,after=claim
            data0,old=O.problem(full,query,pg)
            O.need(key==label+list(query[:3]) and before==old,'question or original')
            box=O.summed(data0)
            first=O.judge(box,old)
            O.need(first['status'] in ('PASS','FAIL'),'reference unresolved')
            action='kept' if old==after else ('HOLD' if after is None else 'replaced')
            O.need(sign in ('HOLD','PASS' if first['status']=='PASS' else 'MISS'),'original classification')
            last=O.judge(box,after) if after else {}
            if after:
                O.need(sign!='HOLD' and (first['status']=='PASS')==(action=='kept') and last['status']=='PASS','retention')
                if action=='replaced':
                    den,w,H,B=box
                    for i,h in enumerate(H):
                        x=O.bf16(h-B,16*(den+w if h>=B else den))
                        y=O.bf16(h+B,16*(den if h>=-B else den+w))
                        O.need(x==y==after[4*i:4*i+4],'rounding')
                    O.need(last['upper_ppq']<=5000000000000,'quality')
                    nearest+=1;gains[query[2]]+=1
            categories[action]+=1
            scores.append([key,first['lower_ppq'],first['upper_ppq'],action,last.get('lower_ppq'),last.get('upper_ppq')])
    O.need(next(data,None) is None and len(scores)==1728,'population')
    return dict(calls=len(scores),numeric_inputs=len(unique),same_as_previous=len(prior&unique),
        nearest_replacements=nearest,actions=categories,corrected_by_gain=gains,
        worst_correction_ppq=max(q[-1] for q in scores if q[3]=='replaced'),
        columns=['key','before_lower_ppq','before_upper_ppq','action','after_lower_ppq','after_upper_ppq'],cases=scores)
if __name__=='__main__':print(json.dumps(check(*map(Path,sys.argv[1:])),sort_keys=True,separators=(',',':')))
