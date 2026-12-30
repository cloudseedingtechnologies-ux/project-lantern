"""Commit the follow-up. Do not expose generator contents before the draw."""
import hashlib,os,json,sys,runpy
from pathlib import Path
from datetime import datetime,timezone
D=Path(__file__).resolve().parent
R=D.parent
P=runpy.run_path(str(R/'after13/lock14.py'))
need=P['need'];sha=P['sha'];digest=P['digest']
lock=D/'lock.json'
draw=D/'draw.json'
CASES={'breakwater_blind/deliver':('a94d6243ce9a46607908f736a95f53178b2035fb9d1c86a9e5f0d627763287e3','cadb259cc0a5a8034d938f54b017b7b9b274b2a6df929afc7d6e6e94212d7769'),
       'sky_referee':('5089ddf625dd34fca6d8a6c56f24e73f2b752e4e65aa30eeb42c8d10c08b2bd4',None),'stripe_study/deliver':('50996d9568301542ee6230752b03284ce57523f51a61c9b23067cfc605d8ca2c',None),
       'tide_audit':('5d95c617f2346d63c68c542e54aab0bc60f64abe17e5894f4f2290d7d9fd625d',None)}
def inventory():
    P['check']()
    files={}
    def put(p,h=None):
        k=p.relative_to(R).as_posix()
        need(p.is_file() and not p.is_symlink()and p.resolve().is_relative_to(R)and k not in files,'location')
        v=digest(p);need(h is None or v==h,'input pin')
        files[k]=v
    put(R/'after13/lock.json','72f87fed5a06c89b52edb803ee39f9296cb453de8f3df0f607d3ba27869fb4f3')
    put(R/'after13/draw.json','be5b1107fe628b979802579d4400a31192ed743184ed6ed6c49640bdd9f435a6')
    for n,(mh,gh)in CASES.items():
        d=R/n;m=d/'SHA256SUMS';put(m,mh)
        seen={m}
        for row in m.read_text().splitlines():
            h,k=row.split('  ',1)
            need(not Path(k).is_absolute()and '..'not in Path(k).parts,'path')
            put(d/k,h)
            seen.add(d/k)
        need(seen=={p for p in d.rglob('*')if p.is_file()}and (gh is None or digest(d/'generate.py')==gh),'manifest')
    for n in ['lock15.py','PROTOCOL.md','board.py','nohelper.py']:put(D/n)
    for n in ['anchor.py','harbor.py','harborcheck.py','attest.py','contact_check.py','controls.py','diagonal.py']:
        put(R/'after13'/n)
    for n in ['suite.py','turbocheck.py','sprintcheck.py']:put(R/'delivery10'/n)
    put(R/'horizon13/turbo.py')
    put(R/'meter_speed/deliver/sprint.py','3c8b46216691d02bf31074afa66dc7b0b16614b1d4b56d0304446c116583d95e')
    return files
def write(path,body):
    raw=(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),**body),sort_keys=True,indent=2)+'\n').encode('utf8')
    with path.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
    need(raw==path.read_bytes(),'closed bytes')
    fd=os.open(D,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def check():
    need(inventory()==json.loads(lock.read_bytes())['pins'],'commitment')
    z=json.loads(draw.read_bytes())
    seed=bytes.fromhex(z['breakwater'])
    need(len(seed)==32 and z['lock']==digest(lock),'draw')
    return z['breakwater']
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:]==['commit']:
        need(not lock.exists()and not draw.exists(),'prior commitment')
        write(lock,dict(pins=inventory()))
        need(inventory()==json.loads(lock.read_bytes())['pins'],'reopened')
        s=os.urandom(32)
        write(draw,dict(lock=digest(lock),breakwater=s.hex()))
    else:need(sys.argv[1:]==['check'],'option')
    print(check(),digest(lock),digest(draw))
