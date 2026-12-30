"""Quantization geometry only. These higher precision cells are mathematical diagnostics."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'higher')]
import identity
from identity import need,quant
from check import check
def extremes(c,f):
    s=1<<f
    # For every point of this closed cell, first coordinate is in (1/2,1]
    # and all three others are in [0,1/2). The slack is increasing in the
    # first coordinate and weakly decreasing in the three others.
    need(2*c[0]>s and c[0]+1<=s and all(a>=0 and 2*(a+1)<s for a in c[1:]),'cell')
    def slack(x):return s*(200*x[0]-100*s)-99*sum(t*t for t in x)
    return slack([c[0]]+[a+1 for a in c[1:]]),slack([c[0]+1]+c[1:])
def conservative(c,f):
    # At these fractional lengths Y0 is in (1/2,1] on the complete
    # radius-2 box. This is a diagnostic of the original two sufficient tests.
    s=1<<f
    need(c[0]-2>s//2 and c[0]+2<=s and max(c[1:])+2<s//2,'geometry')
    lowest=200*(c[0]-2)*s-100*s*s-99*((c[0]-2)**2+sum((a+2)**2 for a in c[1:]))
    if lowest>=0:return 'YES'
    dist=[max(0,s-c[0]-2)]+[max(0,t-2)for t in c[1:]]
    if 100*sum(t*t for t in dist)>sum((t+2)**2 for t in c):return 'IMPOSSIBLE'
    return 'HOLD'
def certify(rec,F):
    data=quant(rec,F)
    a,b=extremes(data,F)
    need(a<0<b,'both signs in ideal cell')
    first=None;accepted=[]
    for n in range(6,361):
        c=quant(rec,n)
        lo,hi=extremes(c,n)
        if lo>=0 or hi<0:
            need(('YES'if lo>=0 else'IMPOSSIBLE')==rec['verdict'],'cell answer')
            if first is None:first=n
        else:need(first is None,'refinement')
        v=conservative(c,n)
        if v!='HOLD':
            need(v==rec['verdict'],'diagnostic')
            accepted.append(n)
    need(first and accepted and accepted==list(range(accepted[0],361)),'range')
    return dict(bits=F,integer_lower=a,integer_upper=b,denominator=1<<(2*F),first_closed_cell=first,
                first_conservative=accepted[0],through=360,verdict=rec['verdict'])
def main():
    out={}
    for name,case in identity.run().items():
        if name=='ideal_q1_floor':continue
        out[name]=certify(case['exact'],226)
    for i in range(2):
        r=check((HERE/'higher'/f'input{i}.raw').read_bytes())
        out[f'high{i}']=certify(r,330)
    return out
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
