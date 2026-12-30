"""Independent reading of the 31 added proof records. No parent changes.
The only edit in the in-memory copy of the first verifier is a work limit.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys,runpy
HERE=Path(__file__).resolve().parent
PROOF=HERE.parent/'centered_proof'
REFERENCE=HERE.parent/'transfer_audit'
def need(v,msg):
    if not v:raise ArithmeticError(msg)
def sha(x):return sha256(x).hexdigest()
def digest(S):return sha(b''.join(t.to_bytes(19,'big')for t in sorted(S)))
def main():
    base=PROOF/'audit.py'
    blob=base.read_bytes()
    need(sha(blob)=='2cb7837128d4ff28338a4484df24b518223a1151455f2a9321b67cd23395c35c','first checker')
    old=b'require(count<=8192)'
    need(blob.count(old)==1,'limit')
    newblob=blob.replace(old,b'require(count<=4194304)')
    first={'__file__':str(base),'__name__':'extended_audit'}
    exec(compile(newblob,base.name,'exec'),first)
    extra=(HERE/'extra.json').read_bytes()
    need(sha(extra)=='2ca2d4e16a0e40b7d4a7e8fcbf90fa54fcef869a873cfd90cf883024d2636b70','witness file')
    d=json.loads(extra)
    family=json.loads((PROOF/'result_v2/intervals.json').read_bytes())
    before={a<<(149-k)for a,b in family for k in range(b,150)}
    need(len(before)==29855 and digest(before)==first['EXPECTED'][-1],'parent')
    new=set()
    count=Counter()
    for a,k,r,small,p,w in d['records']:
        t=a<<(149-k)
        need(type(a)==type(k)==int and a&1 and k==149 and 4177<=t<=4396 and t not in before|new,'tick')
        first['verify'](a,k,6,r,small,count)
        first['verify'](a,k,12,p,w,count)
        new.add(t)
    all0=before|new
    covered=d['combined']
    need(len(new)==31 and len(all0)==29886==covered['positive']and digest(all0)==covered['positive_sha256']and
         min(set(range(1,4398))-all0)==4397==covered['first_missing'],'coverage')
    need(count['quotient_box_points']==d['secondary']['quotient_rectangle']==10713911 and
         count['nonzero_candidates']==d['secondary']['quotient_inside_nonzero']==6805704,'rectangle')
    need(count['too_large']==count['nonzero_candidates']and count['incompatible']==0,'bounds')
    need(2*len(all0)+1==59773,'signed')
    print(json.dumps(dict(verified=True,extra=sorted(new),combined=covered,counts=count,
          verifier=sha(blob),extended_verifier=sha(newblob)),sort_keys=True))
if __name__=='__main__':main()
