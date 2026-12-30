"""Commit the follow-up. Do not expose generator contents before the draw."""
import hashlib,os,json,sys,runpy
from pathlib import Path
from datetime import datetime,timezone
D=Path(__file__).resolve().parent
R=D.parent
P=runpy.run_path(str(R/'horizon10/pin.py'))
need=P['need'];sha=P['sha'];digest=P['digest']
lock=D/'lock.json'
draw=D/'draw.json'
CASES={
'scoped_roll':('2ccdbdf0428c19d86df6ed776e0ad8c543c31066c8eb9883d3acaecdcb378a2b','584712f49290ec26408f74fb6482cf3758615c8757db7d9a7f71a2d7b646b9da'),
'radial_hold':('77624831968e718e6ec2d0206c4d8ac010953a456778663b4b201dc9609b92d5','5fc8bbf28af8465f0c2e688984578e1b681f4b9488f30dd47b6c9a28ea4827da')}
def inventory():
    P['check']()
    files={}
    def put(p,h=None):
        k=p.relative_to(R).as_posix()
        need(p.is_file() and not p.is_symlink()and p.resolve().is_relative_to(R)and k not in files,'location')
        v=digest(p);need(h is None or v==h,'input pin')
        files[k]=v
    put(R/'horizon10/lock.json','6c17aedbb76673a7755a1dc694580bf6944e6f87201dd9e98240bd2de96dacfd')
    put(R/'horizon10/draw.json','8df48356b9f405723add3e2970f77d1debc40efb0ad7e6a7326df349a7105b6c')
    for n,(mh,gh)in CASES.items():
        d=R/n/'deliver';m=d/'SHA256SUMS';put(m,mh)
        seen={m}
        for row in m.read_text().splitlines():
            h,k=row.split('  ',1)
            need(not Path(k).is_absolute()and '..'not in Path(k).parts,'path')
            put(d/k,h)
            seen.add(d/k)
        need(seen=={p for p in d.rglob('*')if p.is_file()}and digest(d/'generate.py')==gh,'manifest')
    for p in (R/'horizon_fix').glob('*.py'):put(p)
    for n in ['pin.py','PROTOCOL.md','reader11.py','trial.py','witness.py']:put(D/n)
    for n in ['frozen.py','independent.py','refcheck.py','pressure.py']:put(R/'delivery10'/n)
    return files
def write(path,body):
    raw=(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),**body),sort_keys=True,indent=2)+'\n').encode('utf8')
    with path.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
    need(raw==path.read_bytes(),'closed bytes')
    fd=os.open(D,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def sub(seed):return sha(b'Lantern / Meridian / bounded radial / v1\0'+seed)
def check():
    need(inventory()==json.loads(lock.read_bytes())['pins'],'commitment')
    z=json.loads(draw.read_bytes())
    seed=bytes.fromhex(z['reserve'])
    need(len(seed)==32 and sub(seed)==z['radial']and z['lock']==digest(lock),'draw')
    return z['reserve'],z['radial']
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:]==['commit']:
        need(not lock.exists()and not draw.exists(),'prior commitment')
        write(lock,dict(pins=inventory()))
        need(inventory()==json.loads(lock.read_bytes())['pins'],'reopened')
        s=os.urandom(32)
        write(draw,dict(lock=digest(lock),reserve=s.hex(),radial=sub(s)))
    else:need(sys.argv[1:]==['check'],'option')
    print(*check(),digest(lock),digest(draw))
