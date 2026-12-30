"""Which of the *listed* centered ticks does the same proof technique cover?
No extrapolation to omitted ticks. No model or candidate execution.
"""
import sys,runpy,math,json,hashlib
from fractions import Fraction as Q
from pathlib import Path
from collections import Counter
BASE=Path(sys.argv[1]).resolve()
def need(ok,msg):
    if not ok:raise ValueError(msg)
need(hashlib.sha256((BASE/'SHA256SUMS').read_bytes()).hexdigest()=='31835e96eb9ed44f665c82953f0bfaf1b3e7837d137623029978fdcd5166ed8d','base')
for s in (BASE/'SHA256SUMS').read_text().splitlines():
    h,k=s.split('  ',1)
    if k in ('review/short_proof/check.py','post/region.json'):
        need(hashlib.sha256((BASE/k).read_bytes()).hexdigest()==h,'proof pin')
short=runpy.run_path(str(BASE/'review/short_proof/check.py'))
data=json.loads((BASE/'post/region.json').read_bytes())
def const(d,p,a):
    rows=short['thresholds'](d,p,a)
    return [(2*A/short['C'],2*B/short['C']) for A,B in rows]
def ratio(rows,d,p,k,h):
    if any(u.numerator>=u.denominator<<(k*p) for u,v in rows):
        return Q(1)
    if any((v.numerator*h.numerator)<<(k*d*p)>=v.denominator*h.denominator for u,v in rows):
        return Q(1)
    return max(u/(1<<(k*p))+(v*h)*(1<<(k*d*p)) for u,v in rows)
def run():
    totals={s:[] for s in ('expanded','moment','shift_same_order','centered')}
    peak={z:Q(0) for z in totals}
    for part,(first,nominal,order) in data['ranges'].items():
        a=int(part)
        e=(6*a).bit_length()
        need(a&1 and (12*a).bit_length()<=20 and order==min(168,2*(820//e)),'orders')
        mid=const(6,4,a)
        policies={'expanded':(80,1<<(e+1),602),'moment':(80,12*a,602),
                  'shift_same_order':(80,1<<e,603),'centered':(order,1<<e,603)}
        rows={p:const(12,p,a) for p in range(1,15)}
        for k in range(first,150):
            t=a<<(149-k)
            need(0<t<=1<<85 and ratio(mid,6,4,k,Q(1,1<<4450))<1,'midpoint')
            for name,(m,l,b) in policies.items():
                h=Q((1<<b)*l**(m+1),math.factorial(m)<<((m+1)*k+m.bit_length()-1))
                hit=[(ratio(rows[p],12,p,k,h),p) for p in rows]
                lowest,p=min(hit)
                if name=='centered':
                    need(dict((q,r) for r,q in hit)[nominal]<1,'stored proof did not pass')
                if lowest<1:
                    totals[name].append([t,p])
                    peak[name]=max(peak[name],lowest)
    out={}
    for name,ts in totals.items():
        ticks={t for t,p in ts}
        need(len(ticks)==len(ts),'count')
        out[name]=dict(signed_including_zero=1+2*len(ts),positive=len(ts),
           first_missing_positive=next(x for x in range(1,10000) if x not in ticks),
           selected=Counter(p for t,p in ts),
           lhs_upper_millionths=math.ceil(peak[name]*10**6),
           tick_hash=hashlib.sha256(b''.join(t.to_bytes(19,'big') for t in sorted(ticks))).hexdigest())
    need(len(totals['centered'])==1254,'centered scope')
    return dict(scope='Sufficient uniform inequalities only on the original 1254 positive ticks. Multiplicities 1 through 14, midpoint 4. Absence is inconclusive.',policies=out)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
