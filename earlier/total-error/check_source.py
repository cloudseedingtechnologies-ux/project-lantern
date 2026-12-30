"""Read an independently pinned copy of the private Desktop guide, verifying before extraction."""
from pathlib import Path,PurePosixPath
from hashlib import sha256
from zipfile import ZipFile
import sys,stat
def require(ok,msg):
    if not ok: raise ValueError(msg)
p='OpenAI-Math-Crew-Guide-0364b3e0.zip'
base=Path(sys.argv[1]); zpath=base/p; dest=Path(sys.argv[2])
for f,n,pin in [(p,20834651,'e9d432286e57165dc40d4e5862275a72893f1ed407241bf7d6d99c4b6da58cb4'),(p+'.sha256',102,'d970e055ad84ac397b359195de07351d188b42c5215dc2b5d232687a9baf1007')]:
    data=(base/f).read_bytes()
    require(len(data)==n and sha256(data).hexdigest()==pin,f)
    print(f,n,pin)
require((base/(p+'.sha256')).read_text().split()==[sha256(zpath.read_bytes()).hexdigest(),p],'sidecar')
with ZipFile(zpath) as z:
    names=set(z.namelist())
    require(len(names)==len(z.infolist())==37 and sum(x.file_size for x in z.infolist())==53200805,'count')
    for i in z.infolist():
        path=PurePosixPath(i.filename)
        require(str(path)==i.filename and path.parts[0]=='math-guide' and '..' not in path.parts and chr(92) not in i.filename and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),'member')
    require(z.testzip() is None,'CRC')
    man='math-guide/SHA256SUMS';seen=set()
    for line in z.read(man).decode().splitlines():
        h,s=line.split('  ',1);s='math-guide/'+s.removeprefix('./')
        require(s not in seen and s in names and sha256(z.read(s)).hexdigest()==h,s)
        seen.add(s)
    require(len(seen)==36 and seen==names-{man},'inventory')
    dest.mkdir(mode=0o700)
    z.extractall(dest)
    for n in names:require(z.read(n)==(dest/n).read_bytes(),n)
    print('PASS CRC, 37 unique members, 36/36 SHA-256 and exact readback')
