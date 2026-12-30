"""Offline independent review, optionally including two supplied adversarial pairs."""
from pathlib import Path
from hashlib import sha256
import argparse,sys,json,subprocess
HERE=Path(__file__).resolve().parent


def need(t,m):
    if not t:raise ValueError(m)


def verify(root,name):
    paths=set()
    for record in (root/name).read_text().splitlines():
        h,k=record.split('  ',1)
        p=root/k
        need(k not in paths and p.resolve().is_relative_to(HERE.parent) and not p.is_symlink(),k)
        need(sha256(p.read_bytes()).hexdigest()==h,k)
        paths.add(k)
    if name=='SHA256SUMS':
        need(paths=={p.name for p in root.iterdir() if p.name!=name},'inventory '+root.name)
    return len(paths)


def main():
    need(__debug__ and sys.flags.no_site and sys.flags.dont_write_bytecode and sys.flags.isolated,'use python3 -IBS')
    parser=argparse.ArgumentParser()
    parser.add_argument('--full',action='store_true',help='include six independent regression groups')
    parser.add_argument('streams',nargs='*',type=Path,help='optional adApex/streams.xz adHigher/streams.xz')
    opts=parser.parse_args()
    need(len(opts.streams) in (0,2),'supply zero or two files')
    roots=(HERE,HERE.parent/'trim_s_review',HERE.parent/'trim_safety')
    n=sum(verify(root,name)for root in roots for name in ('SHA256SUMS','inputs.sha256'))
    reviews=[('proof_cases.py','physical.json',[]),('lattice.py','lattice.json',[])]
    if opts.streams:
        reviews.append(('optional.py','optional.json',[str(p.resolve())for p in opts.streams]))
        reviews.append(('lattice.py','lattice_optional.json',[str(p.resolve())for p in opts.streams]))
    details={}
    for script,out,extra in reviews:
        got=subprocess.check_output([sys.executable,'-IBS',str(HERE/script),*extra],cwd=HERE)
        need(got==(HERE/out).read_bytes(),out)
        info=json.loads(got)
        need(info['verified'],out)
        details[out]=dict(sha256=sha256(got).hexdigest(),counts=info['counts'])
    if opts.full:
        subprocess.run([sys.executable,'-IBS',str(HERE/'test_reserve.py')],check=True,cwd=HERE)
    return dict(status='PASS',hashes=n,full=opts.full,compared=details,
                optional='replayed' if opts.streams else 'skipped')


if __name__=='__main__':print(json.dumps(main(),sort_keys=True))
