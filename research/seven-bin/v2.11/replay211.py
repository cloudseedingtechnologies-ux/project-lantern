"""python3 -IBS replay211.py NEW_DIRECTORY [--quick]"""
from pathlib import Path
import sys,subprocess,lzma,hashlib
base=Path(__file__).resolve().parent
def check(b,n):
    if not b:raise ValueError(n)
def run(out,quick):
    if (base/'SHA256SUMS').exists():
        lines=(base/'SHA256SUMS').read_text().splitlines()
        for l in lines:
            h,f=l.split('  ',1)
            check(hashlib.sha256((base/f).read_bytes()).hexdigest()==h,f)
        print('hashes',len(lines),flush=True)
    out.mkdir(mode=0o700)
    def step(script,*args):
        subprocess.run([sys.executable,'-IBS',str(base/script),*map(str,args)],cwd=base,check=True)
    if not quick:
        step('capture211.py','past',out)
        step('capture211.py','fresh',out)
        step('oracle211.py',out,4)
    for name in ('input.jsonl','raw.jsonl','truth.jsonl','old.csv','RAW'):
        src=base/'evidence'/name
        data=src.read_bytes() if name=='RAW' else lzma.decompress(Path(str(src)+'.xz').read_bytes())
        if quick:(out/name).write_bytes(data)
        check((out/name).read_bytes()==data,name)
    step('score211.py',out)
    for name in ('details.csv','changes.csv','Lantern_v2_11_Results.csv'):
        src=base/'evidence'/name if name!='Lantern_v2_11_Results.csv' else base/name
        data=src.read_bytes() if name!='details.csv' else lzma.decompress(Path(str(src)+'.xz').read_bytes())
        check((out/name).read_bytes()==data,name)
    print('verified', 'score from saved inputs' if quick else 'full locked replay',flush=True)
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),'--quick' in sys.argv)
