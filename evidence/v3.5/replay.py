"""Read-only CPU replay after a verified extraction. No GPU commands or native builds. CPython 3.12 and zlib as documented."""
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
    jobs=['fresh/replay.py','parent/paired/replay.py','serve.py','parent/paired/audit.py','targets/replay.py','targets/new.py',
        'compact/replay.py','compact/reverse.py','targets/clock.py','targets/tight.py','paid.py','paid_review/clock.py',
        'paid_review/threshold.py','paid_review/compare.py','ff_check/replay.py','score.py','boundary.py']
    with concurrent.futures.ThreadPoolExecutor(max_workers=1 if '--serial' in sys.argv else 2)as pool:
        list(pool.map(check,jobs))
    verify()
    print('PASS',len(jobs),'tasks. Optional Orbit owner replay and new timing measurements are separate.')
if __name__=='__main__':main()
