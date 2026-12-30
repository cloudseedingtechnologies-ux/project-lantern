"""Start from a clean extraction. Uses only local Python standard-library checks."""
import sys,hashlib,subprocess,concurrent.futures
from pathlib import Path
R=Path(__file__).resolve().parent
def need(ok,t):
    if not ok:raise ValueError(t)
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(root):
    h={}
    for line in (root/'SHA256SUMS').read_text().splitlines():
        digest,n=line.split('  ',1)
        need(n not in h and not Path(n).is_absolute() and '..'not in Path(n).parts,n)
        h[n]=digest
    actual={}
    for p in root.rglob('*'):
        need(not p.is_symlink(),p)
        if p.is_file() and p!=root/'SHA256SUMS':actual[p.relative_to(root).as_posix()]=sha(p.read_bytes())
    need(h==actual,(root,'manifest'))
    print('PASS',root.name,len(h),'bindings',flush=True)
def task(job):
    path,*params=job.split()
    file=R/path
    a=subprocess.run([sys.executable,'-IBS',file.name,*params],cwd=file.parent,
                     stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if a.returncode:
        print(a.stdout.decode(errors='replace')[-1500:],file=sys.stderr)
        raise ValueError(job)
    print('PASS',job,flush=True)
def main():
    for folder in (R,R/'base',R/'shots',R/'transfer'):verify(folder)
    need(sha((R/'Evidence_Engine_v3_6_Standby.py').read_bytes())=='a142f201b00e1d444bdb45f54188ca65594d29be3f06a4c538714ff67f56999c','standby')
    need((R/'lookup.py').read_bytes().split(b'    left = (end-start)')[1]==(R/'base/rapid/rapid.py').read_bytes().split(b'    left = (end-start)')[1],'reader')
    jobs=['fresh/replay.py','experiment.py','follow.py','firefly/replay.py','shots/replay.py',
          'rescue.py','previous35.py','stops.py','firefly/trim.py','lab.py','shots/bounds.py','transfer/replay.py','report.py']
    if '--quick' in sys.argv:jobs=['shots/replay.py --quick','shots/bounds.py','transfer/replay.py','report.py','lab.py','stops.py']
    if '--ancestry' in sys.argv:jobs+=['base/replay.py','Evidence_Engine_v3_6_Standby.py base']
    with concurrent.futures.ThreadPoolExecutor(max_workers=1 if '--serial' in sys.argv else 3) as pool:
        list(pool.map(task,jobs))
    verify(R)
    print('PASS',len(jobs),'tasks. CPU observations are retained, not regenerated.')
if __name__=='__main__':main()
