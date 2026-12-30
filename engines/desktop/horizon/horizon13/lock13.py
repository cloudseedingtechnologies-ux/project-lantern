"""Commit the follow-up. Do not expose generator contents before the draw."""
import hashlib,os,json,sys,runpy
from pathlib import Path
from datetime import datetime,timezone
D=Path(__file__).resolve().parent
R=D.parent
P=runpy.run_path(str(R/'meridian12/lock12.py'))
need=P['need'];sha=P['sha'];digest=P['digest']
lock=D/'lock.json'
draw=D/'draw.json'
CASES={
'summit_blind/deliver':('d52d94996d6f4ed905719184ba552009ff0547fb7ef22871bfefb8c8c24095bb','0b7024cc7425c213dac451ce9958c47d3e5c8e25c2e216e244bf89c3a87ef063'),
'rapid_audit/deliver':('30b8b937216f09c135b9078e2ae7f8f675e5ae2c3e708f3ac093cc6b5aaa16cd',None),
'cell_lemma/deliver':('ddb3cccf4d308c2fcceaf19903786c38228c743b1cf6eb5abcfb7ea50c96291f',None)}
def inventory():
    P['check']()
    files={}
    def put(p,h=None):
        k=p.relative_to(R).as_posix()
        need(p.is_file() and not p.is_symlink()and p.resolve().is_relative_to(R)and k not in files,'location')
        v=digest(p);need(h is None or v==h,'input pin')
        files[k]=v
    put(R/'meridian12/lock.json','3eca7dd3c3b875ad7e788e1111dfa7fc8c0089e291757469399282f24408c8f4')
    put(R/'meridian12/draw.json','9c2c5f17de9b99a9d1ad5968bdd85076719494f08e98e78deb2ef56131b87686')
    put(R/'meridian12/fast.py','0b8a5f10e729b5698ea5f8f71d63c3586a30945059375a3c91aaa40534db9c75')
    for n,(mh,gh)in CASES.items():
        d=R/n;m=d/'SHA256SUMS';put(m,mh)
        seen={m}
        for row in m.read_text().splitlines():
            h,k=row.split('  ',1)
            need(not Path(k).is_absolute()and '..'not in Path(k).parts,'path')
            put(d/k,h)
            seen.add(d/k)
        need(seen=={p for p in d.rglob('*')if p.is_file()}and (gh is None or digest(d/'generate.py')==gh),'manifest')
    for n in ['lock13.py','PROTOCOL.md','trial.py','reader13.py','beam.py','shore.py','shorecheck.py','wave64.py','ripple.py','ripplecheck.py','TRAFFIC.md']:put(D/n)
    for n in ['blind12.py','gates.py','bulk_check.py']:put(R/'delivery10'/n)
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
    seed=bytes.fromhex(z['sky'])
    need(len(seed)==32 and z['lock']==digest(lock),'draw')
    return z['sky']
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:]==['commit']:
        need(not lock.exists()and not draw.exists(),'prior commitment')
        write(lock,dict(pins=inventory()))
        need(inventory()==json.loads(lock.read_bytes())['pins'],'reopened')
        s=os.urandom(32)
        write(draw,dict(lock=digest(lock),sky=s.hex()))
    else:need(sys.argv[1:]==['check'],'option')
    print(check(),digest(lock),digest(draw))
