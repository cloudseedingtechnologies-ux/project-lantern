"""Check complete manifests and regenerate the independent Peak354 and Quick99 records."""
import sys,subprocess,json
from pathlib import Path
from hashlib import sha256
HOME=Path(__file__).resolve().parent


def need(g,m):
    if not g:raise ValueError(m)


def verify(name):
    files=set()
    for s in (HOME/name).read_text().splitlines():
        h,k=s.split('  ',1)
        p=HOME/k
        need(p.resolve().is_relative_to(HOME.parent) and not p.is_symlink() and k not in files,k)
        need(sha256(p.read_bytes()).hexdigest()==h,k)
        files.add(k)
    if name=='SHA256SUMS':
        need(files=={p.name for p in HOME.iterdir()if p.name!=name},'inventory')
    return len(files)


def main():
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__,'use -IBS')
    paths=[str(Path(v).resolve())for v in sys.argv[1:]]
    need(len(paths) in (0,2),'supply zero or two stream paths in Apex, Higher order')
    n=verify('SHA256SUMS')+verify('inputs.sha256')
    commands=[('probe.py','physical.json',[]),('low_search.py','low_initial.json',[]),
              ('low_mark.py','low.json',[]),('transfer.py','transfer.json',[])]
    if paths:commands.extend([('probe.py','adversarial.json',paths),
                              ('transfer.py','transfer_extra.json',paths)])
    details={}
    for script,expected,args in commands:
        out=subprocess.check_output([sys.executable,'-IBS',str(HOME/script),*args],cwd=HOME)
        need(out==(HOME/expected).read_bytes(),expected)
        result=json.loads(out)
        details[expected]=dict(digest=sha256(out).hexdigest(),counts=result.get('counts',{}))
    subprocess.run([sys.executable,'-IBS',str(HOME/'test_peak.py')],cwd=HOME,check=True)
    return dict(status='PASS',hash_checks=n,compared=details,optional='replayed'if paths else'skipped')


if __name__=='__main__':print(json.dumps(main(),sort_keys=True))
