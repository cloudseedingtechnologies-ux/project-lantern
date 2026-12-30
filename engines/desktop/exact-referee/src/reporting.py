"""Serial binary64 counterfactual on stored rc1 records. No engine runs.
No new grade is assigned to a missing answer. The native observation count is zero.
"""
import io,struct,json,math,sys,os
from collections import Counter
from pathlib import Path
from functools import lru_cache
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parent))
from referee import sha,store,need,bound,SCORE
from synthetic import jsonbytes
from cross import MAIN,V73,PARENT,RC1,OLD,HIST,SAVED,archive,pin,output
@lru_cache(65536)
def f32(w):return struct.unpack('<f',struct.pack('<I',w<<16))[0]
@lru_cache(64)
def exp_rn(g):
    # Software interval test for rounding to nearest binary64.
    v=F(g)*SCORE
    need(v>=0 and v.denominator==1,'exact host gap grid')
    for k in (128,256,512,1024,2048,4096):
        l,h=bound(int(v),k)
        a,b=float(F(l,1<<k)),float(F(h,1<<k))
        if a==b:return a
    raise ValueError('exponential rounding not resolved')
def reference(b,exps,checks):
    words=struct.unpack('<16960H',b)
    q=list(map(f32,words[:64]))
    scores=[]
    for i in range(132):
        d=0.0
        for j in range(64):d+=q[j]*f32(words[64+i*64+j])
        scores.append(d)
    m=max(scores);w=[];Z=0.0
    for s in scores:
        gap=m-s;t=exp_rn(gap)
        exps[gap.hex()]=t.hex()
        Z+=t;w.append(t)
    y=[0.0]*64
    for i,x in enumerate(w):
        p=x/Z
        for j in range(64):
            v=f32(words[64*133+64*i+j])
            y[j]+=p*v
    norm2=0.0
    for a in y:norm2+=a*a
    checks['zero_ref' if not any(y) else 'nonzero_ref']+=1
    if any(y) and norm2==0:checks['nonzero_ref_zero_square']+=1
    return y,math.sqrt(norm2)
def run(bundle,new,ledger,out):
    m=archive(bundle.read_bytes(),MAIN)
    z=archive(new.read_bytes(),V73)
    pin(z.read('gpu_v72_3/lantern_v72_3_gpu.cu'),'d88cb24daf2d13e2aa6cab8ef7607140c6e1ac888e408b53c4b60d680bd834f7')
    p=archive(m.read(SAVED+'inputs/Lantern-rc2-resume.1.zip'),PARENT)
    rc=archive(p.read(OLD+'inputs/'+HIST[:-1]+'.zip'),RC1)
    raw=pin(rc.read(HIST+'evidence/raw.txt'),'8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66')
    record=raw.splitlines(keepends=True)
    votes=[json.loads(l) for l in (ledger/'history.jsonl').read_bytes().splitlines()]
    need(len(votes)==3708,'record count')
    out.mkdir(mode=0o700)
    rows=[];exps={};counts=Counter();checks=Counter();zeros=Counter();indices=set()
    for i in range(618):
        lines=record[i*19:i*19+19]
        src=bytes.fromhex(lines[0].split()[-1].decode())
        ref,norm=reference(src,exps,checks)
        for line in lines[9:15]:
            row=votes[len(rows)];f=line.split()
            need(row['raw_sha256']==sha(line) and row['stored_sha256']==sha(src) and row['index']==i,'identity')
            result=dict(index=i,raw_sha256=sha(line),format=row['format'],fallback=row['fallback'],exact=row['status'],
                        host_norm=norm.hex(),host_reference=[(j,v.hex()) for j,v in enumerate(ref) if v])
            if f[4]==b'0':
                need(row['status']=='REFUSAL' and f[-1]==b'-','refusal')
                result.update(host='NO DELIVERY')
            else:
                data=bytes.fromhex(f[-1].decode())
                need(sha(data)==row['widened_sha256'],'final words')
                v=struct.unpack('<64d',data)
                e2=0.0
                for a,b in zip(v,ref,strict=True):
                    d=a-b;e2+=d*d
                error=math.sqrt(e2)
                ratio=error/norm if norm>0 else error
                result.update(host='PASS' if ratio<=0.10+1e-12 else 'FAIL',serial_error=error.hex(),
                    relative_or_absolute=ratio.hex(),no_slack='PASS' if ratio<=0.10 else 'FAIL')
                if row['status']=='FAIL' and result['host']=='PASS':
                    need(row['reporting_squares_collapse'] and not any(v) and error==norm==0,'unexpected mismatch type')
                    k='reference_nonzero' if any(ref) else 'reference_zero'
                    zeros[k]+=1;indices.add(i)
            rows.append(result);counts[row['status']+' / '+result['host']]+=1
    need(len(rows)==3708,'call total')
    output(out/'serial.jsonl',rows)
    obs=dict(exponential_RN=exps,reference_frames=dict(checks),exact_then_serial=dict(counts),
             missed_errors_by_reference=dict(zeros),distinct_missed_indices=len(indices),
             sensitivity_to_removing_slack=sum(r['host']!=r['no_slack'] for r in rows if 'no_slack' in r),
             original_engine_runs=0,v73_native_runs=0,rule='lines 1802-1829 and 2088-2091, serial nearest-even and gradual underflow')
    store(out/'summary.json',jsonbytes(obs))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=5:raise SystemExit('usage: reporting.py MAIN_ZIP V73_ZIP CROSS_OUTPUT NEW')
    run(*map(Path,sys.argv[1:]))
