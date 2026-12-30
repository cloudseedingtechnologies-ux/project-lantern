from pathlib import Path
import sys,time
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'cap'),str(root/'integration')]
from orient_select import *
from assemble import portfolio
import json,gzip
d=[json.loads(r) for r in gzip.decompress((root/'integration/run/decisions.jsonl.gz').read_bytes()).splitlines()]
tasks={tuple(r['key']):r['terms'] for r in d if r['terms']>128 and r['key'][0]!='permuted'}
p=L.coeffs(root/'sources')
for name,series,_ in portfolio():
    for key,rs,qs in series:
        q=[u for u in qs if u[0] in tasks]
        if not q:continue
        st,_=L.seal(rs,p)
        for x in st.queries(q):
            t0=time.process_time()
            p0,w,out,stats=solve(st,x)
            print(x.key,st.arm,tasks[x.key],out['method'] if out else 'HOLD',len(stats),stats[-1],sorted(set(s[-1] for s in stats)),round(time.process_time()-t0,4),flush=True)
