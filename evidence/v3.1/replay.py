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
def main(parent):
    t=time.monotonic()
    audit()
    check('ref/replay_ref.py','ref/summary.json')
    check('ref/checks.py','ref/overlap.json',*parent)
    check('engine.py','charges.csv')
    check('boxes.py','boxes.json')
    with tempfile.TemporaryDirectory(prefix='ee31-') as root:
        dest=Path(root)/'new'
        child('study.py',str(dest))
        for f in ['archive.bin','binding.json','trace.csv.gz']:
            x,y=[(d/f).read_bytes() for d in [R,dest]]
            need((gzip.decompress(x)==gzip.decompress(y))if f.endswith('.gz')else x==y,f)
            print('PASS',f,flush=True)
    for p,f in [('controls','controls.json'),('audit31/check','audit31/result.json'),
                ('audit31/support','audit31/support.json'),('crossover/replay','crossover/summary.json'),
                ('atlas/probe','atlas/receipt.json'),('atlas/batch','atlas/batch.json'),
                ('summarize','costs.csv'),('flat','flat.csv'),('defer','defer.csv')]:
        check(p+'.py',f,*(parent if p=='controls'else []))
    for f in ['reconcile','pairtime','strand_cost','strand/check','choose']:
        check(f+'.py',{'pairtime':'paired.json','strand_cost':'strand_cost.csv','strand/check':'strand/result.json'}.get(f,f+'.json'))
    print('PASS EE3.1 | 3072 answers | 221184 schedule events | 5120 archived shots | 1536 additional Strand checks |',round(time.monotonic()-t,2),'s')
if __name__=='__main__':
    need(len(sys.argv)<=2,'optional Demand.zip path')
    main([str(Path(x).resolve())for x in sys.argv[1:]])
