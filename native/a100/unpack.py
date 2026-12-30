"""Verify every input and extract only to an absent destination."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import json,sys
B=Path(__file__).resolve().parent
S=B/'sources'
def need(ok,why):
    if not ok:raise ValueError(why)
def pin(p):return sha256(p.read_bytes()).hexdigest()
def open_zip(p,out,n):
    with ZipFile(p)as z:
        paths=z.namelist();seen=set()
        need(len(set(paths))==len(paths)==n+1 and not z.testzip(),p)
        for h,k in [v.split('  ',1) for v in z.read('SHA256SUMS').decode().splitlines()]:
            need(k not in seen and '..' not in Path(k).parts and not Path(k).is_absolute() and sha256(z.read(k)).hexdigest()==h,k)
            seen.add(k)
        need(seen|{'SHA256SUMS'}==set(paths),p)
        out.mkdir();z.extractall(out)
        print(p.name,n,'PASS')
def unpack(out):
    out.mkdir()
    for r in json.loads((B/'intake.json').read_bytes()):
        f=r['local'];p=S/f
        if f.endswith('.md'):continue
        if f.endswith('ipynb'):p=S/'pinned.ipynb'
        need(pin(p)==r['expected_sha256'],f)
        if f.endswith('sha256'):need(p.read_text().split()[0]==pin(p.with_suffix('.zip')),f)
    need(pin(S/'parent.zip')=='449943d29f5855ff11699305eab4d4b78a0ad7d7393eb531cf2fc34d09181946','parent')
    for name,n in [('parent',126),('swarm',82),('sync',70),('M4',32),('M5',32)]:
        open_zip(S/(name+'.zip'),out/name,n)
    need(pin(S/'M5.json')==pin(next((out/'M5').glob('SUMMARY*json'))),'summary')
    for r in json.loads((B/'intake.json').read_bytes()):
        if r['local'].endswith('.md'):need(pin(next((out/Path(r['local']).stem).glob('00_*md')))==r['expected_sha256'],'report')
    return out
if __name__=='__main__':unpack(Path(sys.argv[1]))

