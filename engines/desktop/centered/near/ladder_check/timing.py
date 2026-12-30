"""Seven rotating process CPU rounds of sign kernels on both panels. Outside replay."""
import sys,json,os,time,platform,statistics,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit import compute,original,reconstruct,cases,need,canonical,TRIAL
NAMES=('Defer','Ladder','Plain54','Guard','Shared','Single','Double')
def clock(data):
    rows=[v for v in data if v['rule']=='series']
    digest=hashlib.sha256(b''.join(canonical(d)+b'\n'for d in data)).hexdigest()
    if len(data)==768:need(digest==TRIAL,'source')
    reference={k:[compute(k,d) for d in rows]for k in NAMES}
    for name,rows0 in reference.items():
        for d,r in zip(rows,rows0,strict=True):
            m=r[0][-1]
            need(m[3]==(1 if d['status']=='YES' else -1),'verdict')
    times={k:[]for k in NAMES}
    for j in range(len(NAMES)):
        for k in NAMES[j:]+NAMES[:j]:
            t=time.process_time_ns()
            out=[compute(k,d)for d in rows]
            elapsed=time.process_time_ns()-t
            need(out==reference[k],'timing')
            times[k].append(elapsed)
            del out
    return dict(input_sha256=digest,series=len(rows),rows=len(data),ns=times,
                median_ns={k:statistics.median(v)for k,v in times.items()})
if __name__=='__main__':
    src=original()
    main=clock(list(reconstruct(src)))
    other=clock(list(cases(src)))
    print(json.dumps(dict(platform=platform.system(),python=platform.python_version(),
               timer='process_time_ns',affinity=sorted(os.sched_getaffinity(0)),nice=os.getpriority(os.PRIO_PROCESS,0),
               study=main,matched=other),sort_keys=True,indent=2))
