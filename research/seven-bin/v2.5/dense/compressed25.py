"""Independent dense D64 review of the delivered early and compressed vectors."""
from pathlib import Path
from fractions import Fraction as Q
from math import factorial
from struct import unpack
from collections import defaultdict
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import dense25 as d
from dense25 import need,sha,code

def grid():
    weights={}
    for tick in range(-64,65):
        f=sum(Q(tick,64)**i/factorial(i) for i in range(19))
        w=1+((1<<17)*f)//1
        a,b=d.expt(tick)
        need(0<w and max(abs(w*d.S-a*(1<<17)),abs(w*d.S-b*(1<<17)))<=2*d.S,'lookup error')
        weights[tick]=w
    return weights

def input_wires(file):
    table={}
    raw=file.read_bytes()
    for i,b in enumerate(raw.splitlines(keepends=True),1):
        obj=json.loads(b,object_pairs_hook=d.unique)
        need(set(obj)=={'seed','n','L','R','z','upper_ppb'},'delivery fields')
        key=d.identify(dict(obj,F=24,status='PASS'))
        bound=obj['upper_ppb']
        need(type(bound)==int and 0<=bound<=100000000 and key not in table,'bad upper bound or duplicate')
        table[key]=(bytes.fromhex(obj['z']),bound,sha(b),i)
    need(set(table)==d.expected(),'delivery keys')
    return table,sha(raw)

def independent(keys):
    # Reconstruct via scalar row weights. No signed-lane packing, moments,
    # candidate lookup code or candidate output is used here.
    C=grid()
    results={}
    for seed in sorted({k[0] for k in keys}):
        stops=sorted({n for s,n,*_ in keys if s==seed})
        requests=sorted({(L,R) for s,n,L,F,R in keys if s==seed})
        agg={(L,R):[0]*65 for L,R in requests}
        warm={(L,R):[0]*65 for L,R in requests}
        for n,(k,v,ix,signs) in enumerate(d.stream(seed,stops[-1]),1):
            j=k[0]
            if j>=46:
                h=sum(signs)//2
                vec=[1]+v
                for L,R in requests:
                    delta=j*R[0]+sum(R[i]*k[i] for i in ix)
                    scale=1<<(j+L*h-42)
                    p=scale*(3200000+38309*delta)
                    row=agg[L,R]
                    for a,x in enumerate(vec):row[a]+=p*x
                    if n<=1024 and j>=48:
                        p=scale*C[delta]
                        row=warm[L,R]
                        for a,x in enumerate(vec):row[a]+=p*x
            if n in stops:
                for L,R in requests:
                    key=(seed,n,L,24,R)
                    results[key]=d.quotient((warm if n==1024 else agg)[L,R])
    return results

def stats(rows):
    worst=max(rows,key=lambda r:r['upper_ppq'])
    return dict(answers=len(rows),matched_words=64*len(rows),
                accurate=sum(r['accurate'] for r in rows),
                original_pass=sum(r['frozen_status']=='PASS' for r in rows),
                original_hold=sum(r['frozen_status']=='HOLD' for r in rows),
                byte_identical=sum(r['changed_words']==0 for r in rows),
                changed_answers=sum(r['changed_words']>0 for r in rows),
                changed_words=sum(r['changed_words'] for r in rows),
                max_observed_upper_ppq=worst['upper_ppq'],worst_source_line=worst['delivery_line'],
                max_claim_ppb=max(r['claim_ppb'] for r in rows),
                min_observed_slack_ppq=min(r['claim_ppb']*10**6-r['upper_ppq'] for r in rows))

def run(path,delivered,dest):
    need(not dest.exists(),'fresh output')
    frozen,fp=d.source(path);table,dp=input_wires(delivered)
    need(len(frozen)==len(table) and {k for k,*_ in frozen}==set(table),'frozen coverage')
    direct=independent(table)
    need(all(table[k][0]==w for k,w in direct.items()),'calculated wire')
    checks,streams=d.recompute(table)
    report=[]
    for idx,(k,b,status,fhash) in enumerate(frozen,1):
        s,n,L,F,R=k
        wire,claim,dh,i=table[k]
        need(checks[k]['A']==b and wire==direct[k],'direct word check')
        yes,a,c=d.relative(checks[k]['T'],wire)
        need(yes and c is not None and c<=claim*10**6,'incorrect or exceeds bound')
        diffs=sum(x!=y for x,y in zip(unpack('>64H',b),unpack('>64H',wire)))
        report.append(dict(seed=s,n=n,L=L,R=R,delivery_line=i,delivery_line_sha256=dh,
                           frozen_line=idx,frozen_line_sha256=fhash,frozen_status=status,
                           word_sha256=sha(wire),changed_words=diffs,accurate=yes,
                           lower_ppq=a,upper_ppq=c,claim_ppb=claim,
                           true_interval_sha256=checks[k]['true_interval_sha256']))
    blob=''.join(code(r)+'\n' for r in report).encode()
    receipt=dict(requests_sha256=fp,delivered_sha256=dp,verdicts_sha256=sha(blob),
                 fractional_bits=512,error_units='1e-15 relative',threshold='1/10',
                 all=stats(report),early=stats([r for r in report if r['n']==1024]),
                 mature=stats([r for r in report if r['n']>=4096]),
                 prefixes={str(n):stats([r for r in report if r['n']==n]) for n in sorted({r['n'] for r in report})},
                 seeds={str(s):stats([r for r in report if r['seed']==s]) for s in sorted({r['seed'] for r in report})},
                 stream_prefixes=streams)
    print(code({k:receipt[k] for k in ('all','early','mature')}))
    dest.mkdir(mode=0o700)
    (dest/'compressed_verdicts.jsonl').write_bytes(blob)
    (dest/'compressed_summary.json').write_text(json.dumps(receipt,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('usage: python3 -IBS compressed25.py FROZEN/requests.jsonl RESULT/delivered.jsonl NEW_DIR')
    run(*map(Path,sys.argv[1:]))
