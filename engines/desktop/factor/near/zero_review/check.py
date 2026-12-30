"""Verify source pins, local manifest and exact reproduction, using only the standard library."""
from pathlib import Path
from hashlib import sha256
import json,sys,subprocess

HERE=Path(__file__).resolve().parent

def run():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise ValueError('use -IBS')
    hashes=0
    for name,base in [('SHA256SUMS',HERE),('inputs.sha256',HERE.parents[1])]:
        files=set()
        for line in (HERE/name).read_text().splitlines():
            h,k=line.split('  ',1)
            f=base/k
            if k in files or f.is_symlink() or not f.resolve().is_relative_to(base) or sha256(f.read_bytes()).hexdigest()!=h:
                raise ValueError(k)
            files.add(k)
        if base==HERE and files|{name}!={p.name for p in HERE.iterdir()}:raise ValueError('scope')
        hashes+=len(files)
    matched={}
    for key,receipt in [('diagnostic.py','receipt.json'),('boundaries.py','boundaries.json')]:
        b=subprocess.check_output([sys.executable,'-IBS',str(HERE/key)],cwd=HERE)
        if b!=(HERE/receipt).read_bytes() or json.loads(b)['status']!='PASS':raise ValueError(receipt)
        matched[receipt]=sha256(b).hexdigest()
    return dict(status='PASS',hashes=hashes,receipts=matched)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
