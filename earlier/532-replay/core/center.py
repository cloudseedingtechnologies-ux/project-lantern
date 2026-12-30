"""Follow-up after the unchanged 25/60. Refine the active summary with
a second pass over eight exact active token rows from the archived fixture.
The same two omitted pages, actual output bytes and tolerance stay fixed."""
from pathlib import Path
import sys,json
from math import isqrt
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'core'),str(root/'heads')]
from gram import assess
import receiver as R

def investigate(raw,k):
    original=R.inspect(k,raw)
    z=R.f32vec(raw)
    s,V,t,U=R.casedata(k)
    w=R.weights(s)
    active=w[:8]
    low=sum(l for l,u in active);high=sum(u for l,u in active)
    den=low+high
    # Any chosen center is sound if the residual enclosure is reevaluated.
    center=[sum((l+u)*v[j] for (l,u),v in zip(active,V[:8]))//den for j in range(64)]
    def radius(c):
        _,u=R.box(active,[R.sub(x,c) for x in V[:8]])
        return R.ceildiv(R.upperroot(u),low)
    def check(c,r):
        p=[(low,high,c,r)]+[(l,u,x,0) for (l,u),x in zip(w[8:],V[8:])]
        vals=[(l,u,tuple(99*i-100*j for i,j in zip(x,z)),10*isqrt(R.n2(z))-99*rad) for l,u,x,rad in p]
        return R.split_gate(p,z)<=0,assess(vals)['verdict']=='PASS'
    centered=radius(center);same=radius(z)
    a,b=check(z,same);c,d=check(center,centered)
    direct=original['direct']=='pass'
    if any((a,b,c,d)) and not direct: raise ArithmeticError(k)
    return dict(id=k,returned_id=original['returned_id'],direct=direct,old=original['combined_centers'],
                same_split=a,same_gram=b,shift_split=c,shift_gram=d,
                original_radius=str(sum(int(original['upper_units'][q]) for q in ('rho','score','eta'))),
                same_radius=str(same),shift_radius=str(centered))
def main():
    data=(root/'heads'/'returns.f32le').read_bytes()
    rows=[investigate(data[k*256:k*256+256],k) for k in range(60)]
    counts={key:sum(row[key] for row in rows) for key in ('direct','old','same_split','same_gram','shift_split','shift_gram')}
    print(json.dumps(dict(counts=counts,rows=rows),indent=2,sort_keys=True))
if __name__=='__main__':main()
