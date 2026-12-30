"""Run the offline Lantern Evidence Auditor 1.1.0 qualification in a new directory."""
from pathlib import Path
import argparse, os, sys, tempfile
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'src'))
import suite
from audit import need, dump

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,help='new directory outside this release')
    p.add_argument('--upstream',action='store_true',help='also run the inspected original offline replay scripts')
    a=p.parse_args()
    need(__debug__ and sys.version_info[:2] in ((3,12),(3,13)) and sys.implementation.name=='cpython',
         'run CPython 3.12 or 3.13 with assertions enabled')
    os.umask(0o077)
    entries=suite.exact(R)
    if a.out:
        work=a.out.resolve()
        need(not work.is_relative_to(R),'use a new path outside the release')
        work.mkdir(mode=0o700)
    else:
        need(not Path(tempfile.gettempdir()).resolve().is_relative_to(R),'choose external scratch')
        work=Path(tempfile.mkdtemp(prefix='lantern-replay-')).resolve()
    print('Scratch',work,'CPython',sys.version.split()[0],flush=True)
    result=suite.build(work,a.upstream)
    fresh=suite.allfiles(result)
    need(fresh==suite.allfiles(R/'evidence/results'),'evidence differs, inspect fresh results')
    need(suite.allfiles(work/'example')==suite.allfiles(R/'example'),'example mismatch')
    import dashboard
    need(dashboard.render(result).encode()==(R/'dashboard.html').read_bytes(),'dashboard differs')
    need(entries==suite.exact(R),'release changed')
    dump(work/'verification.json',dict(release='1.1.0',python=sys.version.split()[0],entries=entries,
        results=fresh,exact_example=True,exact_dashboard=True,upstream=a.upstream,qualification='synthetic only'))
    print('PASS • exact evidence and dashboard replay. Real V72 remains HOLD.')

if __name__=='__main__':
    main()

