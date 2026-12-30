"""Offline replay in place, without writes. Run python3 -IBS check.py."""
from pathlib import Path
from hashlib import sha256
import sys, json, subprocess

HOME=Path(__file__).resolve().parent


def need(ok,label):
    if not ok: raise ValueError(label)


def verify(name,boundary):
    result={}
    for line in (HOME/name).read_text().splitlines():
        h,key=line.split('  ',1)
        path=HOME/key
        need(path.resolve().is_relative_to(boundary) and not path.is_symlink(),'scope')
        need(key not in result and sha256(path.read_bytes()).hexdigest()==h,key)
        result[key]=h
    return result


def run(name):
    return subprocess.run([sys.executable,'-IBS',str(HOME/name)],cwd=HOME,
                          check=True,stdout=subprocess.PIPE).stdout


def main():
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site and __debug__,'use -IBS')
    need(not sys.argv[1:],'no arguments')
    local=verify('SHA256SUMS',HOME)
    need(set(local)=={p.name for p in HOME.iterdir() if p.name!='SHA256SUMS'},'local inventory')
    siblings=verify('inputs.sha256',HOME.parent)
    entries={}
    for name,expected in [('witness.py','witness.json'),('low_marks.py','low_marks.txt'),
                          ('check_real.py','real_first.json')]:
        result=run(name)
        need(result==(HOME/expected).read_bytes(),expected)
        entries[name]=sha256(result).hexdigest()
    run('test_trim.py')
    return dict(status='PASS',local_files=len(local),other_files=len(siblings),regenerated=entries,
                counts=json.loads((HOME/'real_first.json').read_bytes())['counts'])


if __name__=='__main__':print(json.dumps(main(),sort_keys=True))
