"""Wider but finite verification of the first omitted seven-bin ticks.
No new reader logic. Keep the old intervals verbatim.
"""
from pathlib import Path
from collections import Counter
import sys,hashlib,json,runpy
BASE=Path(__file__).resolve().parents[1]
OLD=BASE/'centered_proof'
sys.path.insert(0,str(OLD))
import quotient as q
import extension as e
audit=runpy.run_path(str(BASE/'transfer_audit'/'check.py'))
def build(max_points=262144,limit=1000000,stop=5461):
    q.CAP=max_points
    intervals=json.loads((OLD/'result_v2/intervals.json').read_bytes())
    initial={a<<(149-k)for a,kmin in intervals for k in range(kmin,150)}
    e.check(e.digest(initial)=='fdb3067c081e90cdafc37298b04ac5ca8a82c68f4866aa69e6079a3567faf0d5')
    cases=[];signed=Counter();miss=[];records={};added=set();used=0
    for tick in range(4177,stop+1):
        if tick in initial:continue
        t=(tick&-tick).bit_length()-1
        a=tick>>t;k=149-t
        p,r=e.schedule(a,k);size=tests=0
        near,how=e.proof(a,k,6,p)
        if near is None:
            miss.append([tick,how]);break
        w,why=e.proof(a,k,12,r)
        if w is None:w,why,size,tests=q.attempt(a,k,12,r)
        if w is None:
            miss.append([tick,why,size,tests]);break
        if used+size>limit:
            miss.append([tick,'total_cap',size,tests]);break
        row=[a,k,p,near,r,w]
        y,info=audit['verify'](row,signed)
        e.check(y==tick and tick not in added)
        added.add(tick);used+=size;cases.append(row)
        if tick==4177:records[tick]=info
        print(tick,size,tests,file=sys.stderr,flush=True)
    return dict(caps=[max_points,limit,stop],records=cases,first_attempt=records,positive_added=len(added),
                combined=q.summary(initial|added),negative=miss,secondary=signed)
if __name__=='__main__':print(json.dumps(build(*map(int,sys.argv[1:])),indent=2,sort_keys=True))
