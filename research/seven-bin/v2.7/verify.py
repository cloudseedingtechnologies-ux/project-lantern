"""Python 3.12, no third-party libraries. Full replay takes a NEW path."""
from pathlib import Path
import sys,subprocess,concurrent.futures,os,platform
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from review import *
from join import merge
from signed import Front
from limit import witness
from split import try_split
from limit import rows,data,A
def run(script,*args):
    p=subprocess.run([sys.executable,'-IBS',str(base/script),*args],cwd=base,check=True,stdout=subprocess.PIPE)
    return p.stdout
def check():
    for pin in ('PRECOMMIT','FREEZE','STAGE','FOLLOWUP','POST'):
        for s in (base/pin).read_text().splitlines():
            h,f=s.split('  ',1);require(hashlib.sha256((base/f).read_bytes()).hexdigest()==h)
    evidence=base/'evidence'
    q=Front()
    require(q.rom==(evidence/'front.bin').read_bytes())
    require(run('ref/test_full.py')==(base/'ref/FULL_TEST.json').read_bytes())
    require(run('checks/projective.py')==(evidence/'projective.json').read_bytes())
    require(run('checks/stress.py')==(evidence/'shape.txt').read_bytes())
    require(run('population.py')==(evidence/'inputs.json').read_bytes())
    lim=witness()
    require(lim==json.loads((evidence/'limit.json').read_bytes()))
    for t in lim['witnesses']:
        _,d,n=data(rows(t['K']),A);require(try_split(d,n,A,q.trip(A))[1]=='?')
    allkeys=files+['rotation','rational']
    b={k:lzma.decompress((evidence/(k+'.csv.xz')).read_bytes())for k in allkeys}
    require(summarize(b)==((base/'Lantern_v2_7_Results.csv').read_bytes(),(evidence/'ledger.json').read_bytes()))
    require(merge(b,lim)==((base/'Lantern_v2_7_Comparison.csv').read_bytes(),(evidence/'join.json').read_bytes()))
    require(len(sys.argv) in (1,2))
    if len(sys.argv)==2:
        folder=Path(sys.argv[1]).resolve();folder.mkdir()
        def replay(k):
            path=folder/(k+'.csv')
            if k in ('parent','new','grid'):run('run.py',k,path)
            else:run(k+'.py',path)
            require(b[k]==path.read_bytes())
        with concurrent.futures.ThreadPoolExecutor(3) as exe:list(exe.map(replay,allkeys))
    print(json.dumps(dict(result='PASS',python=platform.python_version(),byte_replayed=allkeys if len(sys.argv)==2 else [],
        rom_sha256=hashlib.sha256(q.rom).hexdigest(),summary_sha256=hashlib.sha256((base/'Lantern_v2_7_Comparison.csv').read_bytes()).hexdigest(),
        main=8036,rotated=768,limits=2,limit='1/10',native=False),indent=2))
if __name__=='__main__':check()
