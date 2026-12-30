"""Whole-release replay. No network, no extraction, no changes to the package."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import time,gzip,sys,tempfile
R=Path(__file__).resolve().parent
def need(v,msg):
    if not v:raise ValueError(msg)
def audit():
    names=set()
    for l in (R/'SHA256SUMS').read_text().splitlines():
        digest,name=l.split('  ',1)
        p=R/name
        need(name not in names and p.resolve().is_relative_to(R) and p.is_file() and not p.is_symlink(),'entry')
        need(sha256(p.read_bytes()).hexdigest()==digest,name)
        names.add(name)
    files={p.relative_to(R).as_posix() for p in R.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    need(names|{'SHA256SUMS'}==files,'inventory')
    print('manifest PASS',len(names),flush=True)
def child(file,*args):
    return check_output([sys.executable,'-IBS',str(R/file),*args],cwd=R)
def check(file,target,*args):
    t=time.monotonic()
    need(child(file,*args)==(R/target).read_bytes(),file)
    print('PASS',file,round(time.monotonic()-t,2),'s',flush=True)
def main():
    t=time.monotonic()
    audit()
    check('paired.py','paired.csv')
    check('windows.py','windows.csv')
    check('fresh/judge.py','fresh/summary.json','draw.json')
    for script in ['meter32.py','check/check.py','study32.py','inspect32.py','bench32.py','size_tree.py',
                   'firefly/replay.py','slots.py','small.py']:
        targets={'check/check.py':'check/result.json','inspect32.py':'independent.json',
                 'size_tree.py':'fold.json','slots.py':'slots.csv','small.py':'small.csv'}
        if script in targets:check(script,targets[script])
        else:print(child(script).decode().rstrip(),flush=True)
    audit()
    print('EE3.2 PASS',round(time.monotonic()-t,2),'s',flush=True)
if __name__=='__main__':main()
