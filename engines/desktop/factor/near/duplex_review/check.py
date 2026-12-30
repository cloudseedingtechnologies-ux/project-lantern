"""Fresh in-memory replay of both independent receipts. Use python3 -IBS."""
import sys,json,subprocess
from hashlib import sha256
from pathlib import Path
HERE=Path(__file__).resolve().parent

def run():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise ValueError('use -IBS')
    pins={}
    for line in (HERE/'SHA256SUMS').read_text().splitlines():
        h,k=line.split('  ',1)
        x=HERE/k
        if k in pins or x.is_symlink() or x.resolve().parent!=HERE or sha256(x.read_bytes()).hexdigest()!=h:
            raise ValueError(k)
        pins[k]=h
    if {x.name for x in HERE.iterdir()}!=set(pins)|{'SHA256SUMS'}:
        raise ValueError('scope')
    matched={}
    for script,name in [('exercise.py','cases.json'),('proof_checks.py','proof.json')]:
        data=subprocess.check_output([sys.executable,'-IBS',str(HERE/script)],cwd=HERE)
        if data!=(HERE/name).read_bytes() or json.loads(data)['status']!='PASS':
            raise ValueError(name)
        matched[name]=sha256(data).hexdigest()
    return dict(status='PASS',hashes=len(pins),receipts=matched)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
