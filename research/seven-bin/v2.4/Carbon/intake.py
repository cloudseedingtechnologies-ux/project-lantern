"""Verify and unpack only the pinned Carbon ZIP into an unused folder."""
import hashlib, zipfile, sys
from pathlib import Path
pin='d53b3933ee9448319974df8ed5890d2d33c6c80824113875b61a4dc5443c93ff'
source,out=map(Path,sys.argv[1:])
def check(v,msg):
    if not v:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
check(sha(source.read_bytes())==pin,'release digest')
with zipfile.ZipFile(source) as z:
    check(len(z.namelist())==len(set(z.namelist()))==11 and z.testzip()==None,'members')
    table={s[66:]:s[:64] for s in z.read('SHA256SUMS').decode().splitlines()}
    check(len(table)==10 and set(table)==set(z.namelist())-{'SHA256SUMS'},'manifest coverage')
    for k,v in table.items(): check(sha(z.read(k))==v,k)
    out.mkdir()
    for k in z.namelist():
        check(not Path(k).is_absolute() and '..' not in Path(k).parts,k)
        (out/k).parent.mkdir(exist_ok=True)
        (out/k).write_bytes(z.read(k))
print('11 members, 10 manifest hashes verified')
