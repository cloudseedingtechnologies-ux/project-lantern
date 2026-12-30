"""Verify every positive tick using forward products and Fractions from the separate short proof.
No table-generation code imported. No candidate query.
"""
from pathlib import Path
import json,sys,runpy,hashlib
from fractions import Fraction as Q
from math import factorial
H=Path(__file__).resolve().parent
R=H.parent
short=runpy.run_path(str(R/"review/short_proof/check.py"))
def need(t,why):
    if not t:raise ValueError(why)

def validate(a,k,end,p,m):
    d=end
    j=(6*a).bit_length()
    need(m==2*min(84,820//j) and j<=41 and (a<<64)<=1<<k,"route")
    h=Q(1,1<<4450) if d==6 else Q(1<<603,(factorial(m)*(1<<(m.bit_length()-1)))<<((m+1)*(k-j)))
    # thresholds uses 2^64/(2^64-12). Use the looser factor two here to
    # recover the exact conditions checked by the independent range search.
    C=short["C"]
    z=0
    for E,U in cached(d,p,a):
        bound=2*(E/(1<<(p*k))+h*U*(1<<(d*p*k)))/C
        need(bound<1,"insufficient separation")
        z=max(z,bound)
    return z

from functools import lru_cache
cached=lru_cache(None)(short['thresholds'])
def main():
    file=H/"region.json"
    data=json.loads(file.read_bytes())
    need(hashlib.sha256((H/"centered.py").read_bytes()).hexdigest()==data["policy_sha256"],"policy")
    ticks=set()
    peak={6:0,12:0}
    for v,(kmin,p,m) in data["ranges"].items():
        a=int(v)
        need(1<=a<=1023 and a&1 and 64<=kmin<=149 and p in (12,13),"index")
        for k in range(kmin,150):
            t=a<<(149-k)
            need(0<t<=1<<85 and t not in ticks,"tick")
            ticks.add(t)
            for d,r in [(6,4),(12,p)]:
                peak[d]=max(peak[d],validate(a,k,d,r,m))
    need(len(ticks)==data["positive"] and 2*len(ticks)+1==data["signed_including_zero"],"count")
    stop=next(q for q in range(1,65536) if q not in ticks)
    need(stop==101 and data["contiguous_radius"]==100 and data["positive"]==1254,"range")
    need(max(ticks)==data["maximum_tick"] and all(a<<(149-k) in ticks
        for a,k0 in short["EXPECTED"].items() for k in range(k0,150)),"subset")
    print(json.dumps(dict(status="PASS",positive_ticks=len(ticks),includes_all_small_145=True,
        tick_digest=hashlib.sha256(b''.join(x.to_bytes(19,"big") for x in sorted(ticks))).hexdigest(),
        range_digest=hashlib.sha256(file.read_bytes()).hexdigest(),
        max_lhs_upper_millionths={d:-(-r.numerator*1000000//r.denominator) for d,r in peak.items()}),
        sort_keys=True,indent=2))
if __name__=="__main__":main()
