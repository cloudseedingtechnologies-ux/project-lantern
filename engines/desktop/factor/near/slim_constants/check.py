"""Deterministic checks for the compact setup. No external package imports."""
from pathlib import Path
from hashlib import sha256
import sys,subprocess,json
HERE=Path(__file__).resolve().parent


def need(t,m):
    if not t:raise ValueError(m)


def verify(name):
    local=name=='SHA256SUMS'
    paths=set()
    for entry in (HERE/name).read_text().splitlines():
        h,k=entry.split('  ',1)
        f=HERE/k
        need(k not in paths and f.resolve().is_relative_to(HERE if local else HERE.parent)and not f.is_symlink(),k)
        need(sha256(f.read_bytes()).hexdigest()==h,k)
        paths.add(k)
    if local:need(paths=={p.name for p in HERE.iterdir()if p.name!=name},'inventory')
    return len(paths)


def main():
    need(__debug__ and sys.flags.no_site and sys.flags.isolated and sys.flags.dont_write_bytecode,'use -IBS')
    need(sys.argv[1:]in ([],['--sources']),'unknown option')
    n=verify('SHA256SUMS')
    sources=verify('inputs.sha256')if len(sys.argv)>1 else 0
    results={}
    for script,record in (('finite','finite'),('charges','charges'),('paircheck','pair'),('indexed_check','indexed')):
        got=subprocess.check_output([sys.executable,'-IBS',str(HERE/(script+'.py'))],cwd=HERE)
        need(got==(HERE/(record+'.json')).read_bytes(),record)
        results[record]=sha256(got).hexdigest()
    return dict(status='PASS',hashed=n,source_hashes=sources,compared=results)


if __name__=='__main__':print(json.dumps(main(),sort_keys=True))
