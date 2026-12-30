"""Read-only CPU replay after a verified extraction. No GPU commands or native builds. See README for scope and optional timing repeats."""
from pathlib import Path
import hashlib,sys,subprocess,os,concurrent.futures
R=Path(__file__).resolve().parent
def verify():
    lines=(R/'SHA256SUMS').read_text().splitlines()
    names={}
    for line in lines:
        h,rel=line.split('  ',1)
        if rel in names or Path(rel).is_absolute() or '..' in Path(rel).parts:raise ValueError(rel)
        names[rel]=h
    disk={p.relative_to(R).as_posix():p for p in R.rglob('*')if p.is_file() and p!=R/'SHA256SUMS'}
    if set(disk)!=set(names) or any(p.is_symlink()for p in R.rglob('*')):raise ValueError('membership')
    for k,p in disk.items():
        if hashlib.sha256(p.read_bytes()).hexdigest()!=names[k]:raise ValueError(k)
    print('manifest',len(disk),'PASS',flush=True)
def check(rel):
    p=R/rel
    log=subprocess.run([sys.executable,'-IBS',p.name],cwd=p.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if log.returncode:
        print(log.stdout.decode(errors='replace')[-1500:],file=sys.stderr);raise ValueError(rel)
    print('PASS',rel,flush=True)
def main():
    verify()
    jobs=['server.py','priority.py','fresh/replay.py','compare36.py','clock/replay.py','firefly/replay.py','priority_check/replay.py',
          'firefly/guard.py','firefly/audit.py','common.py','rapid/replay.py','shots/replay.py','guarded.py','rollup.py']
    if '--quick'in sys.argv:jobs=jobs[6:]
    if '--ancestry'in sys.argv:jobs.append('previous/replay.py')
    if '--serial'in sys.argv:
        for job in jobs:check(job)
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:list(pool.map(check,jobs))
    verify()
    print('PASS',len(jobs),'tasks. Recorded CPU samples are inputs to the repricing, not retimed.')
if __name__=='__main__':main()
