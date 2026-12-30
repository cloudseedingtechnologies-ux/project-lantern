"""Verify component pins, close and reread before selecting the only held-out seed."""
from pathlib import Path
import hashlib,json,sys,os
from datetime import datetime,timezone
D=Path(__file__).resolve().parent
ROOT=D.parent
LOCK=D/'lock.json'
DRAW=D/'draw.json'
GEN='9ab280e6f8edbf14c87ee70ea16ef1e1773cec01f36e0cfe99fb13ffd9ad155a'
PANEL='92e3a66b250a69c3c3e5ec10e9fe436113c08e27ce22618db406405067e87b66'
SPLIT='7e5a413408761a114795d11ec549f9ff032fd2c3c76e82fee5bbd1203b2b7bbb'
def need(b,msg):
    if not b:raise ValueError(msg)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory():
    pins={}
    def bind(p,pin=None):
        h=digest(p)
        need(not p.is_symlink() and (not pin or pin==h),'pin '+p.name)
        k=str(p.relative_to(ROOT))
        need(k not in pins,k)
        pins[k]=h
    def bound(home,prior):
        manifest=home/'SHA256SUMS'
        bind(manifest,prior)
        for line in manifest.read_text().splitlines():
            h,k=line.split('  ',1)
            need('..'not in Path(k).parts and not Path(k).is_absolute(),'item')
            bind(home/k,h)
    bind(ROOT/'demand6/charge_gate.py','adb77d169b8234faecee1ed91d7c33cdc39b6101ce92c46ae1cda0c985b40b66')
    bind(ROOT/'referee/truth.py','f241e44e6ad646aa6822a0669454df0148212101ce11066a2261cedf6416b516')
    bind(ROOT/'plane_truth/oracle.py','be3a21709711ca9f2ebd06ea9d5a4dce30d1f8817e2856906d8cd353a17200eb')
    for key in ('reader.py','switch.py','kernel.py','powers.py','weights.py','assay.py','PROTOCOL.md','freeze.py'):
        bind(D/key)
    bound(ROOT/'orbit_split/deliver',SPLIT)
    bound(ROOT/'orbit_panel',PANEL)
    need(pins['orbit_panel/generate.py']==GEN,'generator')
    return pins
def get(p):return json.loads(p.read_bytes())
def store(p,**o):
    buf=(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),**o),sort_keys=True,indent=2)+'\n').encode()
    with p.open('xb')as f:
        f.write(buf);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==buf,'readback')
    fd=os.open(p.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def check():
    pins=inventory()
    need(get(LOCK)['pins']==pins,'changed inputs')
    r=get(DRAW)
    need(r['lock']==digest(LOCK) and len(bytes.fromhex(r['seed']))==32,'seed')
    return r['seed']
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:]==['commit']:
        need(not LOCK.exists()and not DRAW.exists(),'prior commitment')
        store(LOCK,pins=inventory())
        need(get(LOCK)['pins']==inventory(),'closed inventory')
        store(DRAW,lock=digest(LOCK),seed=os.urandom(32).hex())
    else:need(sys.argv[1:]==['check'],'usage')
    print(check(),digest(LOCK),digest(DRAW))
