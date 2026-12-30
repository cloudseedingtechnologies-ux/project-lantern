"""Post hoc consequence of the pinned proof slack. No search or proposal generation."""
import hashlib, gzip, json, math, sys
from fractions import Fraction as F
from pathlib import Path

BASE=Path(__file__).resolve().parent
ROWS='605b091ed08fc155fe5d5bb0fc0921ff662fe8c1ffc7f7480fbe31ce7d874d53'
P=200
def require(x):
    if not x:raise ValueError('frozen slack check')
# A lower bound on every polynomial weight, independent of the observed inputs.
# e^3 < 27 and the absolute T30 floor/series error is at most E.
E=1+math.ceil(F((1<<85)*32*3**31,29*math.factorial(31)))
MIN=(1<<85)//27-E
require(MIN>E)
# floor(R0)/R <= 1 is not assumed. Bound this ratio from below.
# floor(R0)>=16*p*MIN for n,d>=1, ||Z||>=1.  R/R0<=1+E/MIN.
guard=F(16*P*MIN,16*P*MIN+1)*F(MIN,MIN+E)

def test(rows):
    count=0;best=None;seen={};digest=hashlib.sha256()
    for line in rows:
        digest.update(line)
        r=json.loads(line)
        if r['threshold_den']==10:continue
        require(r['threshold_den']==P and r['method'] in ('moment_mean','moment_tilted'))
        # All nonzero weighted certificates in recheck established a nonzero
        # radius before storing this margin. No dense error or label is used.
        m=r['quality_margin_ppq']
        require(type(m)==int and 0<=m<=10**15)
        s=F(m,10**15)*guard
        # Exact ratio r = ||y-z||/||y|| is at most 1/B.
        B=1+F(P*P-1,1)/(1+(1-s)*P)
        q=math.floor(B)
        # Cross-check the rescaling implication directly, then its sharpness
        # for the real-vector guarantee using only the retained proof radius.
        lam=F(q*q-1,P*P-1)
        require(q>=P and lam*(1-s)*P+lam-1<=q)
        y=F(P*P+(1-s)*P,P*P-1)
        require((P*P-1)*y-P*P==(1-s)*P and y/(y-1)==B)
        key=tuple(r['key'])
        identity=key[1:] if key[0] in ('original','permuted') else key
        if key[0]=='permuted':
            require(identity in seen and seen[identity]==B)
        else:
            require(identity not in seen)
            seen[identity]=B
        record=(B,key,m,s)
        best=record if best is None else min(best,record)
        count+=1
    require(digest.hexdigest()==ROWS and count==188 and len(seen)==119)
    B,key,m,s=best
    require(math.floor(B)==330)
    return dict(status='PASS',scope='Post hoc bound derived from retained slack only',
                distinct_replacements=len(seen),physical_records=count,nominal_denominator=P,
                nominal_margin_floor_ppq=m,conservative_margin_floor_ppq=math.floor(s*10**15),
                certified_denominator=math.floor(B),common_error_upper_ppq=math.ceil(10**15/B),
                limiting_key=key,rows_sha256=ROWS)

if __name__=='__main__':
    path=Path(sys.argv[1]) if len(sys.argv)>1 else BASE/'rows.jsonl.gz'
    with gzip.open(path,'rb') as f:print(json.dumps(test(f),sort_keys=True,indent=2))

