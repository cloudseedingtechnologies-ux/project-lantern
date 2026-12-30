"""Rebuild equal-mass covariance threshold decisions and the selected terminal counts.
Provide CHECKER_DIR AUDIT_DIR PAIR_DIR ROUTE_JSONL CONTRAST_JSONL."""
import sys,json,collections,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[3]).resolve()))
from pair_terminal import cf,need,inner,decompose,normcap
rows=iter(map(json.loads,Path(sys.argv[4]).read_text().splitlines()))
paired=iter(map(json.loads,Path(sys.argv[5]).read_text().splitlines()))
labels=iter(map(json.loads,(Path(sys.argv[1])/'verdicts.jsonl').read_text().splitlines()))
jobs,_,_=cf.generate()
hist=collections.Counter()
prev=None
for key,job in jobs.items():
    if prev!=key[:3]:
        prev=key[:3]
        data=job[0][:key[2]]
        m=[256 if key[0]=='two_cell' and i<2 else 1 for i in range(len(data))]
        n=sum(m)
        cols=list(zip(*[v for a,b,v in data]))
        matrices=decompose([[n*t-inner(row,m) for t in row] for row in cols],n,m)
        plus,minus=map(normcap,matrices)
        switch=minus>0 and 100*plus<=minus
        hist['prefixes']+=1
        hist['switched_prefixes']+=int(switch)
    k,v,count,agg=next(rows)
    k2,z,n2,path,_=next(paired)
    ref=next(labels)
    need(k==k2==ref['key']==list(key) and agg['split_preferred']==switch and
        agg['lambda_minus']==minus and agg['lambda_plus']==plus and z==v and
        hashlib.sha256(bytes.fromhex(v)).hexdigest()==ref['d64_sha256'],'branch mismatch')
    hist['branches_checked']+=1
    chosen=path if switch else agg['mixed'][0]
    need(chosen[-1][2]==ref['accurate'] and not any(item[2] for item in chosen[:-1]),'stop')
    if ref['gate'] or not ref['accurate']:continue
    used=chosen[-1][0]
    hist['recovered']+=1
    hist['total_terms_on_recoveries']+=used
    hist['switched_recoveries']+=int(switch)
    hist['peak_terms_on_recoveries']=max(used,hist['peak_terms_on_recoveries'])
    for lim in (0,16,32,64,128,256,320,384):hist['cap_'+str(lim)]+=int(used<=lim)
need(all(next(f,None) is None for f in [rows,paired,labels]),'extra record')
print(json.dumps(hist,sort_keys=True,indent=2))
