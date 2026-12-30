"""Commit the follow-up. Do not expose generator contents before the draw."""
import hashlib,os,json,sys,runpy
from pathlib import Path
from datetime import datetime,timezone
D=Path(__file__).resolve().parent
R=D.parent
P=runpy.run_path(str(R/'horizon13/lock13.py'))
need=P['need'];sha=P['sha'];digest=P['digest']
lock=D/'lock.json'
draw=D/'draw.json'
CASES={'valley_blind/deliver':('51e51e5b2a83219424d572ad7695c2b3d4b72caf3365d1396c08008375e36353','d1868802d6af758ba52b9b0fe041bdd20cb3cb7e166d858642613a116b397844')}
def inventory():
    P['check']()
    files={}
    def put(p,h=None):
        k=p.relative_to(R).as_posix()
        need(p.is_file() and not p.is_symlink()and p.resolve().is_relative_to(R)and k not in files,'location')
        v=digest(p);need(h is None or v==h,'input pin')
        files[k]=v
    put(R/'horizon13/lock.json','54ad79d0baf12666f31fc6441c4aaf31e887693b93f103a4383938b5da62c8e5')
    put(R/'horizon13/draw.json','9793f9b24f4cb6a4889a60274f1dcf080ea7c19ed072f99925a296b811a4acb5')
    put(R/'stripe_study/deliver/stripe.py','6c8871b0154cde368f77ea157dcf97b8bd22a1a7e7d4446ae52ea1522bdc308d')
    put(R/'stripe_study/deliver/stripe_core.py','26a5a13ff59f7e1023597e3a02029789764875a331f8f6abd5c472cbe1aee64e')
    for n,(mh,gh)in CASES.items():
        d=R/n;m=d/'SHA256SUMS';put(m,mh)
        seen={m}
        for row in m.read_text().splitlines():
            h,k=row.split('  ',1)
            need(not Path(k).is_absolute()and '..'not in Path(k).parts,'path')
            put(d/k,h)
            seen.add(d/k)
        need(seen=={p for p in d.rglob('*')if p.is_file()}and (gh is None or digest(d/'generate.py')==gh),'manifest')
    for n in ['lock14.py','PROTOCOL.md','crest.py','seam.py','grade14.py','tide.py','slope.py','tidesign.py','tidetest.py']:put(D/n)
    for n in ['align.py','tables.py','summit.py']:put(R/'delivery10'/n)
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
    seed=bytes.fromhex(z['valley'])
    need(len(seed)==32 and z['lock']==digest(lock),'draw')
    return z['valley']
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:]==['commit']:
        need(not lock.exists()and not draw.exists(),'prior commitment')
        write(lock,dict(pins=inventory()))
        need(inventory()==json.loads(lock.read_bytes())['pins'],'reopened')
        s=os.urandom(32)
        write(draw,dict(lock=digest(lock),valley=s.hex()))
    else:need(sys.argv[1:]==['check'],'option')
    print(check(),digest(lock),digest(draw))
