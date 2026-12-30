"""Freeze all readers, the reference, the comparison and a no-redraw protocol."""
import sys,os,json,hashlib
from pathlib import Path
from datetime import datetime,timezone
HOME=Path(__file__).resolve().parents[1]
FILES=['MISSION.md','PREREG.md','challenge/blind.py','challenge/design.md','referee/truth.py',
       'input/old/SHA256SUMS','input/astra/SHA256SUMS','input/cobalt/SHA256SUMS']
METHODS=['G','GTight','HStack','HTight','HScaled','HSafe','P','X','S23','S31','E0','E23','E31','D128','D344','A9','U9','G9','L9','A13','U13','Pack3','Mix','MixU','MixG','MixL','Tab32']
CORE='sources compare delta rom fast device projection arc_math pairing curved codec digits mix_numeric mix freeze'.split()
def digest(path):
    return hashlib.sha256((HOME/path).read_bytes()).hexdigest()
def body():
    keys=FILES+['study/'+p+'.py'for p in CORE]
    return dict(methods=METHODS,files={p:digest(p) for p in sorted(keys)})
def put(name,data):
    p=HOME/name
    with p.open('x')as f:
        f.write(json.dumps(data,sort_keys=True,indent=2)+'\n');f.flush();os.fsync(f.fileno())
    print(name,digest(p),flush=True)
def get(name):
    return json.loads((HOME/name).read_bytes())
def ts():return datetime.now(timezone.utc).isoformat()
def check(seed=True):
    contents=get('freeze.json')
    if contents['protocol']!=body():raise ValueError('source drift')
    if seed:
        d=get('seed.json')
        if d['freeze_sha256']!=digest('freeze.json')or len(bytes.fromhex(d['hex']))!=32:raise ValueError('binding')
def run():
    os.umask(0o077)
    if sys.argv[1]=='freeze':
        put('freeze.json',dict(protocol=body(),utc=ts()))
    elif sys.argv[1]=='draw':
        check(False)
        if (HOME/'seed.json').exists():raise ValueError('existing seed')
        put('seed.json',dict(utc=ts(),freeze_sha256=digest('freeze.json'),hex=os.urandom(32).hex()))
    elif sys.argv[1] in ('blind','dev'):
        check()
        sys.path.insert(0,str(HOME/'study'))
        import compare
        seed=bytes.fromhex(get('seed.json')['hex'])if sys.argv[1]=='blind' else None
        compare.run(Path(sys.argv[2]),sys.argv[1],tuple(METHODS),seed)
    elif sys.argv[1]=='check':check();print('PASS')
    else:raise ValueError('command')
if __name__=='__main__':run()
