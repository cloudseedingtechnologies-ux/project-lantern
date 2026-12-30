"""Offline standard-library checker. Up to three CPU jobs by default. Files are read only."""
from pathlib import Path
import hashlib,sys,subprocess,concurrent.futures as cf,argparse,time,json
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256((R/p).read_bytes()).hexdigest()
def require(ok,tag):
    if not ok:raise ValueError(tag)
def audit():
    files=set()
    for s in (R/'SHA256SUMS').read_text().splitlines():
        d,p=s.split('  ',1)
        require(p not in files and (R/p).resolve().is_relative_to(R) and sha(p)==d,p)
        files.add(p)
    a=set()
    for p in R.rglob('*'):
        require(not p.is_symlink(),str(p))
        if p.is_file() and '__pycache__'not in p.parts:a.add(p.relative_to(R).as_posix())
    require(files|{'SHA256SUMS'}==a,'inventory')
    require(sha('parent/slots.py')=='906edf2014aa8603fa496a7fa34b9689872714222b4bae2ce006ad7f8dd58de9','digest slot')
    require(sha('parent/size_tree.py')==sha('lantern/size_tree.py')=='305523307824a184959c954c43fcc75aded5b66c5fd7027ceba8c70046a9b42c','size tree')
    require(sha('frozen.json')=='7d6162981c3cf1dd57e468bebcc13d35b60b92c7c70f18d200607b1d07c2c1e4','plan')
    print('PASS',len(files),'pinned files',flush=True)
def job(script):
    t=time.monotonic()
    f=R/script
    b=subprocess.check_output([sys.executable,'-IBS',str(f)],cwd=f.parent)
    compare={'parent/slots.py':'parent/slots.csv','cpu.py':'data/times.csv','summary.py':'summary.json'}
    if script in compare:require(b==(R/compare[script]).read_bytes(),script)
    print('PASS',script,round(time.monotonic()-t,1),'seconds',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--jobs',type=int,default=3,choices=(1,2,3))
    p.add_argument('--quick',action='store_true',help='Independent read accounting and wire checks only, skip numerical generation and primary schedule regeneration.')
    a=p.parse_args()
    started=time.monotonic()
    audit()
    jobs=['parent/slots.py','archive33.py','control/replay.py','control/service_check.py','cpu.py','summary.py']
    if not a.quick:jobs=['service.py','lantern/replay.py','bounded.py','duet/replay.py','reserve.py','combined.py']+jobs
    with cf.ThreadPoolExecutor(max_workers=a.jobs)as ex:list(ex.map(job,jobs))
    audit()
    print('PASS EE3.3','quick'if a.quick else 'full',round(time.monotonic()-started,1),'seconds',flush=True)
