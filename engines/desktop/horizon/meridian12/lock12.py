"""Commit the follow-up. Do not expose generator contents before the draw."""
import hashlib,os,json,sys,runpy
from pathlib import Path
from datetime import datetime,timezone
D=Path(__file__).resolve().parent
R=D.parent
P=runpy.run_path(str(R/'meridian11/pin.py'))
need=P['need'];sha=P['sha'];digest=P['digest']
lock=D/'lock.json'
draw=D/'draw.json'
CASES={
'dense_blind/deliver':('af116606a60d4115844c9d66379e23715eb37f121e1a0dbce95af008fc8b9b0a','da58d91569d3dacc7692e388eff367b0f6f5fbbacce2a01689d12c7d988d88a2'),
'arc_blind/deliver':('e2bb65a96f268a0f6afa24d01d3b03808bd56f27064f549cec10e8fd0e64b513','5da108dfd0b7c2bdf6dd2743afba0a1a0995570ea8bde5897c41d4f946fb9d20'),
'radial_audit/deliver':('307e0104953e48de1200be331ce3c2f1edbbbd4aec8860037b9e8184573e5b45',None),
'radial_audit/parallel':('e73c56b2eac429d8c7169086c4872a169490b34a91f77be61cad29579d1deaad',None),
'dense_accuracy/deliver':('58bf19b5af141d4cd27605d0918c5a70be5140f0d2ec277fe8e1b7170d5f50fb',None)}
def inventory():
    P['check']()
    files={}
    def put(p,h=None):
        k=p.relative_to(R).as_posix()
        need(p.is_file() and not p.is_symlink()and p.resolve().is_relative_to(R)and k not in files,'location')
        v=digest(p);need(h is None or v==h,'input pin')
        files[k]=v
    put(R/'meridian11/lock.json','9407a799b1685326dad9e22bcf5584b143cb676dba8e91071619365c070fc1df')
    put(R/'meridian11/draw.json','f42fe30ad7046dc7f585e1879c54d4bc597c5f6466e98db839b3ca35fe2b4201')
    for n,(mh,gh)in CASES.items():
        d=R/n;m=d/'SHA256SUMS';put(m,mh)
        seen={m}
        for row in m.read_text().splitlines():
            h,k=row.split('  ',1)
            need(not Path(k).is_absolute()and '..'not in Path(k).parts,'path')
            put(d/k,h)
            seen.add(d/k)
        need(seen=={p for p in d.rglob('*')if p.is_file()}and (gh is None or digest(d/'generate.py')==gh),'manifest')
    for n in ['lock12.py','PROTOCOL.md','measure.py','reader12.py','arc.py','sign12.py','affine.py']:put(D/n)
    put(R/'delivery10/address.py')
    return files
def write(path,body):
    raw=(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),**body),sort_keys=True,indent=2)+'\n').encode('utf8')
    with path.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
    need(raw==path.read_bytes(),'closed bytes')
    fd=os.open(D,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def sub(seed):return sha(b'Lantern / Horizon12 / arc / v1\0'+seed)
def check():
    need(inventory()==json.loads(lock.read_bytes())['pins'],'commitment')
    z=json.loads(draw.read_bytes())
    seed=bytes.fromhex(z['fog'])
    need(len(seed)==32 and sub(seed)==z['arcs']and z['lock']==digest(lock),'draw')
    return z['fog'],z['arcs']
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:]==['commit']:
        need(not lock.exists()and not draw.exists(),'prior commitment')
        write(lock,dict(pins=inventory()))
        need(inventory()==json.loads(lock.read_bytes())['pins'],'reopened')
        s=os.urandom(32)
        write(draw,dict(lock=digest(lock),fog=s.hex(),arcs=sub(s)))
    else:need(sys.argv[1:]==['check'],'option')
    print(*check(),digest(lock),digest(draw))
