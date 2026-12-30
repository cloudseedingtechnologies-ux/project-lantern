"""Check captured source metadata and every archived payload without executing inputs."""
import json,sys,hashlib,zipfile,stat,io
from pathlib import Path
if not __debug__:raise SystemExit('checks require normal Python')
pin="b39cd25df54d70cda138747613eca3f9f8c6d9aa2fd1204a28ef14dc4e460c1e"
def sha(b):return hashlib.sha256(b).hexdigest()
root=Path(__file__).resolve().parent/'originals'
out=Path(sys.argv[1]) if len(sys.argv)>1 else None
facts=json.loads((root/'source.json').read_bytes())
assert len(facts)==8 and sha((root/'Lantern_V71_Frozen_2026-12-26.zip').read_bytes())==pin
report={}
for i,m in enumerate(facts):
 name=m['title']
 assert Path(name).name==name
 p=root/name
 data=p.read_bytes()
 assert sha(data)==m['sha256_checksum'] and len(data)==int(m['size'])
 r=report[name]=dict(sha256=sha(data),bytes=len(data))
 if name.endswith('.sha256'):
    other=name[:-7]
    assert data.decode().strip().split()==[sha((root/other).read_bytes()),other]
    r['sidecar_matches']=True
 if p.suffix!='.zip':continue
 z=zipfile.ZipFile(io.BytesIO(data));names=z.namelist()
 assert len(names)==len(set(names)) and sum(i.file_size for i in z.infolist())<20000000
 assert all(not {'','..','.'}.intersection(i.filename.split('/')) and '\\' not in i.filename and ':' not in i.filename and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG) for i in z.infolist())
 assert z.testzip() is None
 manifest,=[n for n in names if n.endswith('SHA256SUMS')]
 lines=z.read(manifest).decode().splitlines()
 base='' if i==2 else manifest[:-10]
 expected={base+line.split('  ',1)[1]:line[:64] for line in lines}
 actual={n:sha(z.read(n)) for n in names if n!=manifest}
 assert len(lines)==len(expected) and expected==actual,(expected.keys()-actual.keys(),actual.keys()-expected.keys())
 r.update(crc_ok=True,members=len(names),manifest_entries=len(lines),coverage='exact',files=actual)
 if out:
    dest=out/{2:'v71',4:'scoring',5:'clamp',7:'replay'}[i];dest.mkdir(parents=True)
    z.extractall(dest)
    assert all(sha((dest/n).read_bytes())==h for n,h in actual.items())
print(json.dumps(report,indent=2))
