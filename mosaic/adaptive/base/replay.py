"""Quick package readback or full cold rerun. Does not modify source."""
import sys,subprocess,hashlib,json,os,concurrent.futures,csv,gzip
from pathlib import Path
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
def verify(path):
    count=0
    for line in (K/path).read_text().splitlines():
        d,f=line.split('  ',1)
        if not (K/f).resolve().is_relative_to(K) or hashlib.sha256((K/f).read_bytes()).hexdigest()!=d:
            raise ValueError(f)
        count+=1
    print(path,count,'files match',flush=True)
def run(*args):
    subprocess.run([sys.executable,'-IBS',*map(str,args)],cwd=K,check=True)
def same(a,b):
    if a.name.endswith('.gz'):ok=gzip.decompress(a.read_bytes())==gzip.decompress(b.read_bytes())
    else:ok=a.read_bytes()==b.read_bytes()
    if not ok:raise ValueError(str(a))
def main():
    if (K/'SHA256SUMS').exists():verify('SHA256SUMS')
    verify('lock.sha256')
    if len(sys.argv) not in (2,3) or len(sys.argv)==3 and sys.argv[2]!='--full':
        raise ValueError('replay.py NEW_OUTPUT_DIRECTORY [--full]')
    dest=Path(sys.argv[1]).resolve()
    if dest.is_relative_to(K):raise ValueError('choose a new output path outside the package')
    dest.mkdir(mode=0o700)
    E=K/'evidence'
    import codec,fold,collect,referee
    fold.audit_bank()
    print('Frozen threshold + RNE controls',referee.controls(),flush=True)
    print('Archive controls',len(codec.controls()),flush=True)
    run('collect.py',E,dest/'readback')
    for n in ('totals.json','Mosaic_Recovered.csv','contrasts.csv'):
        same(E/'report'/n,dest/'readback'/n)
    if len(sys.argv)==2:
        print('PASS · ledger readback only');return
    seed=(K/'seed.txt').read_text().strip()
    # Distinct query and setup timings are measured again. They are not invariants.
    tasks=[('panel.py',n,seed,dest/n) for n in collect.names]+[('legacy.py',dest/'legacy','1')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(run,*t) for t in tasks]
        for j in jobs:j.result()
    run('collect.py',dest,dest/'report')
    pairs=0
    for n in collect.names:
        for f in ('decisions.csv','preparation.csv','ledger.pin','proofs.jsonl.gz'):
            same(dest/n/f,E/n/f);pairs+=1
        # Different zlib versions may produce different compressed bytes.
        def logical(p):return codec.decode((p/'ledger.msc').read_bytes(),(p/'ledger.pin').read_bytes())
        if logical(dest/n)!=logical(E/n):raise ValueError(n)
        a,b=(json.loads((p/n/'summary.json').read_text()) for p in (dest,E))
        for k in ('codec','proof_gz_bytes'):a.pop(k);b.pop(k)
        if a!=b:raise ValueError('numerical summary')
        pairs+=2
    for name in ('legacy/legacy.csv.gz','legacy/summary.json','report/Mosaic_Recovered.csv','report/contrasts.csv'):
        same(dest/name,E/name);pairs+=1
    print('PASS · full replay',pairs,'comparisons')
if __name__=='__main__':main()

