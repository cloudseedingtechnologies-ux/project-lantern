"""Run from a fresh extraction. Standard library only. Original files stay read-only."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import sys,subprocess,lzma,json
B=Path(__file__).resolve().parent
def need(ok,name):
    if not ok:raise ValueError(name)
def run(*args):
    return subprocess.run([sys.executable,'-IBS',*args],cwd=B,stdout=subprocess.PIPE,check=True).stdout
def check():
    seen=set()
    for row in (B/'SHA256SUMS').read_text().splitlines():
        h,fn=row.split('  ',1);p=B/fn
        need(fn not in seen and p.resolve().is_relative_to(B) and not p.is_symlink() and sha256(p.read_bytes()).hexdigest()==h,fn)
        seen.add(fn)
    return len(seen)
if __name__=='__main__':
    n=check()
    with TemporaryDirectory() as tmp:
        out=Path(tmp)/'scored';s=Path(tmp)/'review.csv'
        print(run('study.py',out).decode(),end='',flush=True)
        files=0
        for name in ('ledger.csv','trees.csv','recovery50.csv','fresh.raw','control.json','events.jsonl.xz'):
            a,b=(B/'results'/name).read_bytes(),(out/name).read_bytes()
            if name.endswith('.xz'):a,b=lzma.decompress(a),lzma.decompress(b)
            need(a==b,name);files+=1
        run('sparse2.py',s)
        need(s.read_bytes()==(B/'sparse.csv').read_bytes(),'sparse');files+=1
        for name,args in [('summary',('analysis.py',out)),('targetcheck',('targetcheck.py',)),
                     ('cobalt',('cobalt.py','cobalt.zip')),('extension',('extension.py',))]:
            need(run(*args)==(B/(name+'.json')).read_bytes(),name);files+=1
    need(check()==n,'final')
    print(json.dumps(dict(replayed=files,manifest=n,verification='PASS',fresh=256,prior_confirm=128,target=50)))
