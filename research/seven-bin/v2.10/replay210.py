"""Standard library. Absent output directory. Use --full for numerical replay."""
from pathlib import Path
import hashlib,sys,lzma,subprocess
from concurrent.futures import ThreadPoolExecutor
base=Path(__file__).resolve().parent
def eq(a,b):
    if a!=b:raise ValueError('evidence mismatch')
def verify(root):
    count=0
    for f in ['LOCK','PLAN','FREEZE','PRESEED','DRAW','PRIMARY','POSTLOCK','DRAW2','ZOOMLOCK','DRAW3','v29/SHA256SUMS']:
        for line in (base/f).read_text().splitlines():
            h,n=line.split('  ',1)
            eq(h,hashlib.sha256((base/f).parent.joinpath(n).read_bytes()).hexdigest());count+=1
    print('commitment and predecessor checks',count,flush=True)
def launch(f,*args):
    subprocess.run([sys.executable,'-IBS',str(base/f),*map(str,args)],cwd=base,check=True)
def run(out,full):
    out.mkdir(mode=0o700)
    verify(out)
    launch('bounds210.py');launch('smallproof/check.py');launch('review/audit_tiny.py')
    dirs=['run1','run2','dev','confirm','zoom1','zoom2','zoom3']
    for s in dirs:(out/s).mkdir()
    if full:
        def third():
            launch('zoomcap.py',out/'zoom3',3)
            launch('zoomtruth.py',out/'zoom3')
        def controls():
            launch('regression210.py',out/'run2/past.csv')
            launch('postcapture.py',out/'dev','SEED')
            launch('zoomcap.py',out/'zoom1',1)
            launch('zoomcap.py',out/'zoom2',2)
        # Use only complete earlier input streams to compute overlap checks.
        with ThreadPoolExecutor(max_workers=4) as ex:
            c=ex.submit(controls)
            launch('capture210.py',out/'run1')
            a=ex.submit(launch,'truth210.py',out/'run1')
            launch('postcapture.py',out/'confirm','SEED2')
            b=ex.submit(launch,'posttruth.py',out/'confirm')
            d=ex.submit(third)
            a.result()
            launch('score210.py',out/'run1')
            for j in (c,b,d):j.result()
        launch('comparison.py',out)
        for n in ['Lantern_v2_10_Results.csv','Lantern_v2_10_Decisions.csv']:
            eq((out/'run1'/n).read_bytes(),(base/n).read_bytes())
        eq((out/'run1/transitions.csv').read_bytes(),(base/'evidence/transitions.csv').read_bytes())
        eq((out/'Lantern_v2_10_Confirmation.csv').read_bytes(),(base/'Lantern_v2_10_Confirmation.csv').read_bytes())
    files=sorted((base/'evidence').glob('*.xz'))
    eq(len(files),15)
    for f in files:
        path=out/f.stem.replace('-','/')
        buf=lzma.decompress(f.read_bytes())
        if full:eq(path.read_bytes(),buf)
        else:
            with path.open('xb')as dst:dst.write(buf)
    for i,directory in enumerate(['run1','dev','confirm','zoom1','zoom2','zoom3']):
        if not full:(out/directory/('POSTRAW' if i else 'RAW')).write_bytes((base/'evidence'/('POSTRAW'+str(i) if i else 'RAW')).read_bytes())
        for line in (base/'evidence'/('POSTRAW'+str(i) if i else 'RAW')).read_text().splitlines():
            h,n=line.split('  ',1)
            path=out/directory/n
            if not full and not path.exists():
                src=out/('run1' if i in (1,3) else 'confirm')
                if n=='input.jsonl':path.write_bytes((src/n).read_bytes())
                else:
                    import json
                    src=out/('dev' if i==3 else 'confirm')/'split.jsonl'
                    with path.open('x')as w:
                        for k,rec,_ in map(json.loads,src.read_text().splitlines()):
                            print(json.dumps([k,rec],separators=(',',':')),file=w)
            eq(hashlib.sha256(path.read_bytes()).hexdigest(),h)
    print('PASS', 'full regeneration, 15 compressed ledgers and four tables' if full else 'receipts, bounds, midpoint proof, archived captures (no new decisions)')
if __name__=='__main__':
    if len(sys.argv) not in (2,3) or len(sys.argv)==3 and sys.argv[2]!='--full':
        sys.exit('python3 -IBS replay210.py NEW_DIRECTORY [--full]')
    run(Path(sys.argv[1]).resolve(),len(sys.argv)==3)
