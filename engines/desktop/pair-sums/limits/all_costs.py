"""Recheck all earlier eligibility observations and record factorization coverage."""
import sys,os,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from coverage import portfolio,R,ROOT,need
import anchors as A
from anchors import E,K
import factor as F
import dictionary as D
from collections import Counter
def old(file):
    return {tuple(r['key']):r for r in json.loads((ROOT/'limits'/file).read_bytes())['raw' if file=='coverage.json' else 'records']}
def run(out,timing=None,final=None):
    inventory={tuple(x['key']):x for x in map(json.loads,(ROOT/'integration/run/states.jsonl').read_bytes().splitlines())}
    first=old('coverage.json');b=old('sparse_coverage.json')
    poly=R.coeffs(ROOT/'sources');data=[];ns=[];eligible=Counter();additional=[]
    for tag,series,_ in portfolio():
        for key,rs,qs in series:
            t0=time.process_time_ns()
            st,sealed=R.seal(rs,poly)
            t1=time.process_time_ns()
            need(inventory.pop(key)['seal']==sealed['seal'],'state')
            p=F.seal(rs,st)
            t2=time.process_time_ns()
            g,truth=F.exact(rs,st)
            forms=[F.S.encode(st,g,truth,t,float('inf')) for t in (1,2)]+[F.compact(truth)]
            best=min(forms,key=lambda z:(len(z),z))
            need((best if len(best)<=64 else b'\x00')==p,'factor binding')
            if final:
                td=time.process_time_ns()
                frame=D.seal(rs,st)
                te=time.process_time_ns()
                sized=D.encode(g,truth)
                width=min(len(best),len(sized)) if sized else len(best)
                need((frame!=b'\0')==(width<=64),'final cap')
                additional.append(dict(key=key,need=width,packet=frame.hex()))
            raw=b.pop(key)
            q=F.S.seal(rs,st)
            need(q.hex()==raw['packet'] and min(map(len,forms[:2]))==raw['need'],'sparse cost')
            rec=first.pop(key)
            same=[E.seal(rs,st),K.seal(rs,st),A.seal(rs,st)]
            need(rec['packets']==[u.hex() for u in same] and len(A.fixed(st))==rec['axis_slots'],'other budgets')
            data.append(dict(key=key,required=len(best),packet=p.hex(),alternatives=list(map(len,forms))))
            ns.append(dict(key=key,seal=t1-t0,extra=t2-t1))
            if final:ns[-1]['dictionary']=te-td
            for label,packet in zip(('endpoint','group','axis','sparse','factor'),[*same,q,p]):
                eligible[label]+=int(packet!=b'\0')
    need(not first and not inventory and not b,'stream count')
    vals=[z['required'] for z in data]
    summary=dict(eligible=dict(eligible),streams=len(data),required=[min(vals),max(vals)])
    R.dump(out,dict(summary=summary,streams=data))
    if timing and str(timing)!='-':R.dump(timing,dict(timing='one sequential CPU pass in ns, includes second sort',streams=ns))
    if final:
        counts=dict(eligible=sum(d['packet']!='00' for d in additional),streams=len(additional),
          required=[min(d['need'] for d in additional),max(d['need'] for d in additional)])
        R.dump(final,dict(summary=counts,streams=additional));print(counts)
    print(summary)
if __name__=='__main__':
    os.umask(0o077);run(*map(Path,sys.argv[1:]))
