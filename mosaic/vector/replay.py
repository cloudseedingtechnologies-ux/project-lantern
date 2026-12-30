"""Run in CPython. Receipts are compared byte-for-byte; timings are observations."""
import subprocess,sys,json,csv
from pathlib import Path
from hashlib import sha256
base=Path(__file__).resolve().parent
def need(b,n):
    if not b: raise RuntimeError(n)
def sha(p):return sha256(p.read_bytes()).hexdigest()
manifest=(base/"SHA256SUMS").read_text().splitlines()
for line in manifest:
    d,n=line.split("  ")
    need(sha(base/n)==d,n)
# Source export checks the pinned parent files instead of a duplicate ZIP.
for line in (base/'original'/'SHA256SUMS').read_text().splitlines():
    h,name=line.split('  ',1)
    need(h==sha(base/'original'/name),name)
def run(name,*args):
    return subprocess.check_output([sys.executable,'-IBS',str(base/name),*args],cwd=base)
need(run('original/check.py')==(base/'original/check.json').read_bytes(),'parent replay')
out=Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=False)
run('run.py',str(out/'results'))
data=base/'results'
names=lambda p:sorted(s.relative_to(p) for s in p.rglob('*') if s.is_file())
need(names(data)==names(out/'results'),'inventory')
for s in names(data):
    need(sha(data/s)==sha(out/'results'/s),s)
large=run('scale.py')
need(large==(base/'scale.json').read_bytes(),'large planar controls')
(out/'scale.json').write_bytes(large)
timings=json.loads((base/'timing/timing.json').read_text())['sets']
from statistics import median
obs=list(csv.DictReader((base/'timing/timing.csv').open()))
need(len(obs)==75,'timing observations')
for a,trials in timings.items():
    for k,t in trials.items():
        r=[i for i in obs if i['cohort']==a and i['method']==k]
        need(len(r)==5 and all(int(i['pass'])==t['passes'] for i in r),[a,k])
        for typ in ('cpu','wall'):
            need(median(int(i[typ+'_ns'])/1e6 for i in r)==t[typ+'_ms'],[a,k,typ])
raw=list(csv.DictReader((out/'results/decisions.csv').open()))
need(len(raw)==30356,'row count')
for row in raw:
    staged=int(row['exact'] if row['fast_stage']=='unresolved' else row['fast'])
    need(int(row['old'])<=staged==int(row['oracle'])==int(row['exact']),row['id'])
print(json.dumps(dict(result='PASS',internal_hashes=len(manifest),decisions=len(raw),replayed_files=1+len(names(data)),gains=sha(out/'results/recovered.csv'),historical_clock_records=len(obs),new_gpu_measurements=0),indent=2))
