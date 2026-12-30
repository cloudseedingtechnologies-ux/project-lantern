"""No network, package installation, accelerator or notebook runtime required."""
from pathlib import Path
import sys,subprocess,json,gzip,hashlib
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import run as R,audit
def compare(D,E):
    files=['history/historical.json','history/prior.csv.gz','analysis/comparison.csv','analysis/bounds.csv','analysis/counterexample.json']
    for panel in ('new','edge'):
        files += [panel+'/'+n for n in ('decisions.csv','preparation.csv','proofs.jsonl.gz','ledger.pin')]
        def logical(X):
            d=X/panel
            return R.codec.decode((d/'ledger.msc').read_bytes(),(d/'ledger.pin').read_bytes())
        R.need(logical(D)==logical(E))
        def numerical(X):
            j=json.loads((X/panel/'summary.json').read_text())
            j.pop('codec')
            return j
        R.need(numerical(D)==numerical(E))
    def read(p):
        return gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes()
    for f in files:
        if read(E/f)!=read(D/f):raise ValueError(f)
    print('MATCH •',len(files),'deterministic files, 2 decoded ledgers and 2 numerical summaries')
def run(*args):
    subprocess.run([sys.executable,'-IBS',*map(str,args)],cwd=K,check=True)
def main():
    if len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2]!='--full'):raise ValueError('use replay.py NEW_OUTSIDE_DIRECTORY [--full]')
    dest=Path(sys.argv[1]).resolve()
    if dest.is_relative_to(K):raise ValueError('choose a new directory outside the kit')
    dest.mkdir(mode=0o700)
    E=K/'evidence'
    if (K/'SHA256SUMS').exists():
        L=(K/'SHA256SUMS').read_text().splitlines()
        for row in L:
            sha,n=row.split('  ',1)
            R.need((K/n).resolve().is_relative_to(K) and R.h((K/n).read_bytes())==sha)
        print(len(L),'release hashes verified')
    R.freeze()
    for row in (K/'extra.sha256').read_text().splitlines():
        sha,n=row.split('  ',1);R.need(R.h((K/n).read_bytes())==sha)
    run(K/'a100/check_preflight.py')
    print('Ledger controls',len(R.codec.controls()),'rounding',R.J.R.controls(),flush=True)
    if len(sys.argv)==3:
        run('run.py','historical',dest/'history','3')
        run('run.py','fresh',dest/'new','3')
        run('edge_run.py',dest/'edge','3')
        audit.run(dest,dest/'analysis')
        compare(dest,E)
    else:
        audit.run(E,dest/'analysis')
        for name in ('totals.json','comparison.csv','bounds.csv','counterexample.json'):
            R.need((dest/'analysis'/name).read_bytes()==(E/'analysis'/name).read_bytes())
        print('PASS • quick readback, cost bounds and separate loss example')
if __name__=='__main__':main()
