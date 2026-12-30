"""Local manifest, exact source pins and fresh receipt equality. Use python3 -IBS."""
from pathlib import Path
from hashlib import sha256
import sys,subprocess,json
HERE=Path(__file__).resolve().parent

def run():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise ValueError('use -IBS')
    hashes=0
    for name,base in [('SHA256SUMS',HERE),('inputs.sha256',HERE.parents[1])]:
        seen=set()
        for line in (HERE/name).read_text().splitlines():
            h,k=line.split('  ',1)
            f=base/k
            if k in seen or f.is_symlink() or not f.resolve().is_relative_to(base) or sha256(f.read_bytes()).hexdigest()!=h:
                raise ValueError(k)
            seen.add(k)
        if base==HERE and seen|{name}!={p.name for p in HERE.iterdir()}:raise ValueError('scope')
        hashes+=len(seen)
    matched={}
    for script,receipt in [('exercise.py','results.json'),('rounding.py','rounding.json')]:
        b=subprocess.check_output([sys.executable,'-IBS',str(HERE/script)],cwd=HERE)
        if b!=(HERE/receipt).read_bytes() or json.loads(b)['status']!='PASS':raise ValueError(receipt)
        matched[receipt]=sha256(b).hexdigest()
    return dict(status='PASS',hashes=hashes,receipts=matched)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
