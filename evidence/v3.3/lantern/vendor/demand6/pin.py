"""One local precommit and one OS draw. Verification mode is read-only."""
import os,sys,json,hashlib
from pathlib import Path
from datetime import datetime, timezone
root=Path(__file__).resolve().parent.parent
home=root/'demand6'
pin=home/'lock.json'
draw=home/'draw.json'
PANEL='ca9b889c2f0252e129fb2cffeeb9266fefe6ea9cd542b7a55c9b4b9b961b2848'
GEN='36350dfcd855748156a2bbe623d4f69c2ba07c2bdb0a9b2329475a31c93d896d'
REF='1eedcd404278643a434d4233979e3b3ca95efd4488ec58a699289e4b5330c674'
EAGER='ac827f2f59f90a248f66da52e10dc908e9069339dda793150353f804c50a1326'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def need(v):
    if not v:raise ValueError('freeze mismatch')
def stamp():return datetime.now(timezone.utc).isoformat()
def save(f,x):
    b=(json.dumps(x,sort_keys=True,indent=2)+'\n').encode('ascii')
    with f.open('xb') as w:w.write(b);w.flush();os.fsync(w.fileno())
    need(f.read_bytes()==b)
def inputs():
    paths=[home/x for x in 'SPEC.md PROTOCOL.md branch.py choice.py pin.py bill.py charge_gate.py eager_bill.py swift_adapter.py oracle/physical.py'.split()]
    for tag in ('legacy','kit'):paths+=list((home/tag).glob('*.py'))
    for name,p in [('demand_panel',PANEL),('eager6',EAGER)]:
        base=root/name
        need(sha(base/'SHA256SUMS')==p)
        paths.append(base/'SHA256SUMS')
        for line in (base/'SHA256SUMS').read_text().splitlines():
            h,s=line.split('  ',1)
            f=(base/s)
            need(f.resolve().is_relative_to(base)and not f.is_symlink() and sha(f)==h)
            paths.append(f)
    paths.append(root/'demand_ref/ref.py')
    records={str(f.relative_to(root)):sha(f)for f in paths}
    need(records['demand_ref/ref.py']==REF and records['demand_panel/generate.py']==GEN)
    return records
def check():
    need(json.loads(pin.read_bytes())['files']==inputs())
    r=json.loads(draw.read_bytes())
    need(r['lock']==sha(pin) and len(bytes.fromhex(r['seed']))==32)
    return r['seed']
def main():
    os.umask(0o077)
    if sys.argv[1:]==['commit']:
        need(not pin.exists()and not draw.exists())
        save(pin,dict(utc=stamp(),files=inputs(),scope='local, blinded content until draw'))
        need(json.loads(pin.read_bytes())['files']==inputs())
        save(draw,dict(utc=stamp(),lock=sha(pin),seed=os.urandom(32).hex()))
    else:need(sys.argv[1:]==['check'])
    print(check(),sha(pin),sha(draw))
if __name__=='__main__':main()
