"""Deterministic ZIP and closed-file recheck of a small private evidence tree."""
import hashlib, stat, sys, zipfile, os, json, pathlib, re
from pathlib import Path
def need(x,m):
    if not x: raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def put(p,b):
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,'reread mismatch')
def allowed(k):
    return all(re.fullmatch(r'[A-Za-z0-9_.-]+',s) and s not in ('.','..') for s in k.split('/'))
def verify(p,expected,where):
    b=p.read_bytes();need(sha(b)==expected,'zip pin')
    where.mkdir(mode=0o700)
    with zipfile.ZipFile(p) as z:
        names=z.namelist();need(len(names)==len(set(k.casefold() for k in names)),'colliding names')
        need(all(allowed(k) and k.startswith(p.stem+'/') for k in names),'paths')
        need(all((i.external_attr>>16)==0o100600 and not i.flag_bits&1 for i in z.infolist()),'members')
        need(z.testzip() is None,'CRC')
        lines=z.read(p.stem+'/SHA256SUMS').decode().splitlines()
        refs={s[66:]:s[:64] for s in lines}
        need(len(refs)==len(lines)==len(names)-1 and {p.stem+'/'+k for k in refs}|{p.stem+'/SHA256SUMS'}==set(names),'inventory')
        for k in names:
            data=z.read(k)
            if k!=p.stem+'/SHA256SUMS':need(sha(data)==refs[k.split('/',1)[1]],'digest '+k)
            d=where/k;d.parent.mkdir(exist_ok=True,parents=True,mode=0o700);put(d,data)
        return dict(archive=p.name,size=len(b),sha256=expected,members=len(names),verified_internal_hashes=len(refs),
                    manifest_sha256=sha(z.read(p.stem+'/SHA256SUMS')),crc='PASS',reopened_and_extracted='PASS')
def seal(tree,out):
    need(not tree.is_symlink() and tree.is_dir() and allowed(tree.name),'input')
    out.mkdir(mode=0o700,exist_ok=False)
    items={}
    for p in sorted(tree.rglob('*')):
        need(not p.is_symlink(),'symlink')
        if p.is_dir():continue
        k=p.relative_to(tree).as_posix()
        need(p.is_file() and allowed(k) and k!='SHA256SUMS','input path')
        items[k]=p.read_bytes()
    items['SHA256SUMS']=''.join(sha(v)+'  '+k+'\n' for k,v in sorted(items.items())).encode()
    path=out/(tree.name+'.zip')
    with path.open('xb') as f:
        with zipfile.ZipFile(f,'w') as z:
            for k,v in sorted(items.items()):
                i=zipfile.ZipInfo(tree.name+'/'+k,(2026,12,28,0,0,0))
                i.create_system=3;i.external_attr=0o100600<<16;i.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(i,v,compresslevel=9)
        f.flush();os.fsync(f.fileno())
    h=sha(path.read_bytes());put(out/(path.name+'.sha256'),(h+'  '+path.name+'\n').encode())
    r=verify(path,h,out/'reread');put(out/'transport-local.json',(json.dumps(r,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(r))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=3:raise SystemExit('usage: python3 -IBS seal.py TREE NEW_RELEASE')
    seal(*map(Path,sys.argv[1:]))
