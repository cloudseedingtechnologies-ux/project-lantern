"""Verify every input and extract only to an absent destination."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
import json,sys
B=Path(__file__).resolve().parent
S=B/'prior'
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
    out=out.resolve()
    out.mkdir()
    for base,n,h in [
        ('parent',126,'449943d29f5855ff11699305eab4d4b78a0ad7d7393eb531cf2fc34d09181946'),
        ('swarm',82,'b3cb5c3748c266aed115daa7d8b9f870a475ad1c344ae5067eddfdae85550f7e')]:
        path=S/(base+'.zip')
        need(pin(path)==h,'intake '+base)
        open_zip(path,out/base,n)
    return out
def boot(d):
    sys.path[:0]=list(map(str,[B,S/'scalar',S/'confirm',d/'parent']))
    saved=sys.argv
    sys.argv=['replay.py',str(d/'parent'),str(d/'swarm'),str(d/'unused')]
    import replay as old
    need(Path(old.__file__).resolve()==S/'scalar/replay.py','legacy path')
    sys.argv=saved
    return old
if __name__=='__main__':unpack(Path(sys.argv[1]))
