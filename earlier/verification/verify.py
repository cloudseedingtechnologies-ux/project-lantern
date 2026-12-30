"""Verify complete Lantern Audit 1.0.0 inventory from unmodified source files."""
from pathlib import Path,PurePosixPath
from zipfile import ZipFile
import sys,json,hashlib,stat
def test(x,m):
 if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
P='Lantern-Audit-v1.0.0'
pins={'.zip':'65b73926169e9a80991de438af45aef364cb1819a01d56753680ee76e2dcb232','.zip.sha256':'1e92bd62d16497ac34e26b7211ad31a492499506f4781023e2433ff109e317f9','.verification.json':'feaa43993462a54c29fccf240288b03c523eafccb751952b4d3fe4db56fbbdd7'}
def verify(src,dest):
 for ext,h in pins.items():
  name=P+ext; b=(src/name).read_bytes();test(sha(b)==h,name);print(name,len(b),h)
 zpath=src/(P+'.zip'); rec=json.loads((src/(P+'.verification.json')).read_text())
 test(zpath.stat().st_size==rec['size_bytes']==9493657 and pins['.zip']==rec['sha256'],'receipt')
 test((src/(P+'.zip.sha256')).read_text().split()==[pins['.zip'],P+'.zip'],'sidecar')
 with ZipFile(zpath) as z:
  names=set(z.namelist());test(len(names)==len(z.infolist())==rec['member_count']==441,'inventory')
  test(sum(i.file_size for i in z.infolist())<300*2**20,'footprint')
  for i in z.infolist():
   p=PurePosixPath(i.filename)
   test(str(p)==i.filename and p.parts[0]=='lantern-audit' and '..' not in p.parts and '\\' not in i.filename and not i.is_dir() and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),'member path or type')
  test(z.testzip() is None,'CRC')
  manifest='lantern-audit/SHA256SUMS';data=z.read(manifest)
  test(sha(data)==rec['manifest_sha256'],'manifest pin')
  seen=set()
  for line in data.decode().splitlines():
   h,n=line.split('  ',1); n='lantern-audit/'+n.removeprefix('./')
   test(n not in seen and n in names and sha(z.read(n))==h,n)
   seen.add(n)
  test(seen==names-{manifest} and len(seen)==rec['exact_manifest_entries']==440,'completeness')
  print('PASS sidecar, receipt, CRC and exact coverage',len(seen),'of',len(names),'including separate manifest',sha(data))
  if dest is not None:
   dest.mkdir(mode=0o700)
   z.extractall(dest)
   for n in names:test((dest/n).read_bytes()==z.read(n),'readback')
   print('PASS extracted bytes')
if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)
