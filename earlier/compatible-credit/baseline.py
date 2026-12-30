"""Pin, verify and replay the original executable evidence in a disposable private copy."""
import csv,hashlib,json,tempfile,subprocess,sys,zipfile,time
from pathlib import Path
def need(cond,err):
    if not cond:raise AssertionError(err)
def sha(b):return hashlib.sha256(b).hexdigest()
def verify():
    need(sha(Path('parent.zip').read_bytes())=='758e2a402b02ef5276fd9cf567cb50e01eb565af29cfb179addd1cf8b35be46c','pin')
    with zipfile.ZipFile('parent.zip') as z:
        files={p:z.read(p) for p in z.namelist()}
        need(len(files)==len(z.namelist())==54,'members')
    seen=set()
    for line in files['SHA256SUMS'].decode().splitlines():
        h,p=line.split('  ',1)
        need(p==Path(p).name and p not in seen and sha(files[p])==h,p);seen.add(p)
    need(seen==set(files)-{'SHA256SUMS'},'inventory')
    return files
def main():
    files=verify()
    with tempfile.TemporaryDirectory(prefix='lantern-v13-v12-') as tmp:
        for p,d in files.items():(Path(tmp)/p).write_bytes(d)
        log=subprocess.check_output([sys.executable,'-IBS','replay.py'],cwd=tmp)
        need(all((Path(tmp)/p).read_bytes()==d for p,d in files.items()),'mutation')
    return log
if __name__=='__main__':sys.stdout.buffer.write(main())
