"""One publishable local commitment. The two challenge programs are only hashed here."""
import os,sys,hashlib,json
from pathlib import Path
from datetime import datetime,timezone
D=Path(__file__).resolve().parent
R=D.parent
LOCK=D/'lock.json'
DRAW=D/'draw.json'
ORBIT='ebaa2c8dc9f514872df0c295fafcc8048e3673aec23572cb063e5edafb5ca82d'
FAR='8af11fe9f906799bbf2035d414f9eb2635b6f93e5c26bcd08181715c5d99ad44'
FGEN='74be32579b7d63dae87177ba74076fcd631b0aaffb58e5ab0d2a25570a6e51e4'
FREF='ffdf4841358a5c12605593356963895fd88e0ffec1ce84f414664350d9f366de'
ANGLE='c1420d22e858e0bf0d4ac6692de62515f3c5f0463d7a1c1f83ae8b62c04d272c'
AGEN='2ae8a45e0a5e4b2218c9aa2b18b7f15f942e8c6232467a23023f03445c15bde9'
DENSE='b3c72f080854799514e87baa7f284123df4c6b2b9b9508f2eb7104a493a4a159'
SPLIT='7e5a413408761a114795d11ec549f9ff032fd2c3c76e82fee5bbd1203b2b7bbb'
BUDGET='1dda2a6f0508320fabed4390f3ff58fceb0533236609567edaddbd8088cda455'
def need(b,t):
    if not b:raise ValueError(t)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def proofs():
    out={}
    def bind(p,pin=None):
        k=p.relative_to(R).as_posix()
        need(p.is_file() and p.resolve().is_relative_to(R)and not p.is_symlink()and k not in out,'shape')
        out[k]=digest(p)
        need(pin is None or out[k]==pin,'prior pins')
    def scan(name,h):
        path=R/name
        m=path/'SHA256SUMS'
        bind(m,h)
        items=set()
        for row in m.read_text().splitlines():
            k,n=row.split('  ',1)
            need(not Path(n).is_absolute()and '..'not in Path(n).parts,'member')
            bind(path/n,k)
            items.add(path/n)
        need(items|{m}=={a for a in path.rglob('*')if a.is_file()},'full coverage')
    for d,h in (('far_hold/deliver',FAR),('direction_draw/deliver',ANGLE),('dense_design/deliver',DENSE),
                ('orbit_split/deliver',SPLIT),('budget480/deliver',BUDGET)):
        scan(d,h)
    need(out['far_hold/deliver/generate.py']==FGEN and out['far_hold/deliver/verify.py']==FREF
         and out['direction_draw/deliver/generate.py']==AGEN,'new generators')
    prior=R/'prior10/orbit.manifest'
    bind(prior,ORBIT)
    prev={s[66:]:s[:64]for s in prior.read_text().splitlines()}
    for n in ('orbit9/kernel.py','orbit9/weights.py','orbit9/reader.py','orbit9/switch.py','orbit9/assay.py',
        'orbit9/powers.py','delivery9/negative_zero.py','referee/truth.py','plane_truth/oracle.py',
        'orbit_prior/deliver/taylor.py','demand6/charge_gate.py'):
        bind(R/n,prev[n])
    for p in (R/'prior10/records').rglob('*'):
        if p.is_file():bind(p,prev[p.relative_to(R/'prior10').as_posix()])
    bind(R/'prior10/orbit.json')
    for key in ('PROTOCOL.md','compact.py','moment.py','tensor.py','scatter.py','repair.py','hybrid.py','reach.py',
                'spectrum.py','polar.py','inputs.py','grade.py','grid.py','pin.py'):bind(D/key)
    return out
def save(p,o):
    b=(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),**o),sort_keys=True,indent=2)+'\n').encode()
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,'closed write')
    fd=os.open(D,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def sub(b):return sha(b'lantern / horizon / directions / 1\0'+b)
def check():
    need(proofs()==json.loads(LOCK.read_bytes())['pins'],'lock')
    o=json.loads(DRAW.read_bytes())
    seed=bytes.fromhex(o['main'])
    need(o['lock']==digest(LOCK) and len(seed)==32 and sub(seed)==o['direction'],'draw')
    return o['main'],o['direction']
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:]==['commit']:
        need(not LOCK.exists()and not DRAW.exists(),'existing')
        save(LOCK,dict(pins=proofs()))
        need(proofs()==json.loads(LOCK.read_bytes())['pins'],'inventory')
        seed=os.urandom(32)
        save(DRAW,dict(lock=digest(LOCK),main=seed.hex(),direction=sub(seed)))
    else:need(sys.argv[1:]==['check'],'usage')
    print(*check(),digest(LOCK),digest(DRAW))
