"""Verify pinned reconstructed preflight archive, restore exclusively, and issue a separate custody receipt."""
import hashlib,zipfile,sys,os,json,stat,subprocess,datetime
from pathlib import Path
from pathlib import PurePosixPath as PP
root=Path.cwd()
pins=json.loads(Path('rescue/PRESERVATION-START.json').read_bytes())
def require(t,why):
    if not t:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def commit(path,b):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with path.open('xb') as f:
        f.write(b);f.flush();os.fsync(f.fileno())
    require(path.read_bytes()==b and path.stat().st_mode&0o077==0,'readback or privacy')
    fd=os.open(path.parent,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def verify(folder,pin,count):
    m=folder/'SHA256SUMS'
    require(sha(m.read_bytes())==pin,'manifest digest')
    names=set()
    for s in m.read_text().splitlines():
        digest,k=s.split('  ',1)
        require(k not in names and all(n not in ('','.','..') for n in k.split('/')),'manifest identity')
        p=folder/k
        require(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==digest,'file digest '+k)
        names.add(k)
    require(count==len(names) and names|{'SHA256SUMS'}=={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()},'closed inventory')
    subprocess.run(['sha256sum','--check','--strict','--quiet','SHA256SUMS'],cwd=folder,check=True)
    return {'files':len(names),'sha256':pin,'status':'PASS'}
def main():
    os.umask(0o077)
    original=next(Path(sys.argv[1]).glob('*.zip'))
    output=Path(sys.argv[2]);output.mkdir(mode=0o700)
    raw=original.read_bytes()
    require(len(raw)==pins['bytes'] and sha(raw)==pins['archive'],'ZIP pin')
    sidecar=Path(str(original)+'.sha256').read_bytes()
    require(sidecar==(pins['archive']+'  '+original.name+'\n').encode(),'detached checksum')
    dest=output/original.name
    commit(dest,raw);commit(Path(str(dest)+'.sha256'),sidecar)
    subprocess.run(['sha256sum','--check','--strict',dest.name+'.sha256'],cwd=output,check=True)
    require(subprocess.check_output(['openssl','dgst','-sha256',dest],text=True).strip().endswith(pins['archive']),'OpenSSL')
    extract=Path(sys.argv[3]);extract.mkdir(mode=0o700)
    with zipfile.ZipFile(dest) as z:
        names=z.namelist()
        require(len(names)==len(set(names))==pins['members'],'ZIP inventory')
        require(z.testzip() is None,'CRC')
        for f in z.infolist():
            n=f.filename
            require(n.startswith(original.stem+'/') and '\\' not in n and PP(n).as_posix()==n and '..' not in PP(n).parts and stat.S_ISREG(f.external_attr>>16),'unsafe member')
            data=z.read(f)
            require(data==(original.parent/n).read_bytes(),'reconstruction mismatch')
            commit(extract/n,data)
    d=extract/original.stem
    m=verify(d,pins['expectedManifest'],pins['internal'])
    c=verify(d/'checkpoints/rc2-preflight-000001',pins['expectedCheckpoint'],pins['checkpoint'])
    for k,s in [('receiver.cjs','receiver'),('RECEIPT.json','receipt')]:
        require(sha((d/k).read_bytes())==pins[s],s)
    commit(output/'RECEIPT.json',(d/'RECEIPT.json').read_bytes())
    r=dict(title='Lantern rc2 preflight.1 — verified reconstruction',stage='durable preservation before independent fresh-extraction replay',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),private_directory=str(output.resolve()),provenance='The original memory store was lost when the executor was replaced. Reassembled from transcribed same-thread source and verified original inputs. All user-supplied digests match. This is a reconstruction, not a claim of continuous custody.',name=original.name,bytes=dest.stat().st_size,sha256=sha(dest.read_bytes()),members=len(names),readback='PASS',zip_crc='PASS',comparison_to_assembly='all 39 files byte-equal',internal=m,checkpoint=c,receiver_sha256=pins['receiver'],historical_receipt_sha256=pins['receipt'],verified_by=['Python hashlib and zipfile','GNU sha256sum','OpenSSL dgst'],held=['real V72','archived 407 execution','candidate compilation','#426','external observer custody unresolved'],uploads=0)
    commit(output/'PRESERVATION-RECEIPT.json',(json.dumps(r,indent=2,ensure_ascii=False)+'\n').encode())
    commit(output/'SHA256SUMS',''.join(sha(f.read_bytes())+'  '+f.name+'\n' for f in sorted(output.iterdir())).encode())
    print(json.dumps(r))
if __name__=='__main__':main()
