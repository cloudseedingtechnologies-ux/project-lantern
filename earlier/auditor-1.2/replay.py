"""Replay Lantern Evidence Auditor 1.2.0 offline, in a new directory."""
from pathlib import Path
import argparse
import json
import re
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'src'),str(ROOT/'tests'),str(ROOT/'native')]
import sources
from audit import need, dump


def main():
    import lantern12
    lantern12.setup()
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--out',type=Path,help='new directory outside the extracted release')
    p.add_argument('--upstream',action='store_true',
                   help='also run the original v1.1 and two reviewed Astra scripts in fresh scratch')
    args=p.parse_args()
    before=sources.tree(ROOT)
    if args.out is None:
        need(not Path(tempfile.gettempdir()).resolve().is_relative_to(ROOT),'external scratch required')
        work=Path(tempfile.mkdtemp(prefix='lantern12-')).resolve()
    else:
        work=lantern12.target(args.out)
        work.mkdir(mode=0o700)
    print('Offline scratch',work,'CPython',sys.version.split()[0],flush=True)
    import qualification
    import dashboard12
    fresh=qualification.build(ROOT,work)
    data=sources.files(fresh)
    need(data==sources.files(ROOT/'evidence/results'),'fresh result mismatch, retain the report')
    need(sources.files(work/'examples')==sources.files(ROOT/'examples'),'example mismatch')
    page=dashboard12.render(fresh,work/'examples').encode('utf-8')
    need(page==(ROOT/'dashboard.html').read_bytes(),'dashboard mismatch')
    with (work/'dashboard.html').open('xb') as f:
        f.write(page)
    # Keep the offline links usable in the fresh work directory as well.
    for link in sorted(set(re.findall(r'href="([^"#]+)"',page.decode('utf-8')))):
        need(sources.valid_name(link),'non-local link')
        wanted=ROOT/link
        actual=(fresh/Path(link).name) if link.startswith('evidence/results/') else wanted
        need(wanted.is_file() and actual.read_bytes()==wanted.read_bytes(),'missing or different link target')
        dest=work/link
        if not dest.exists():
            dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with dest.open('xb') as f:
                f.write(actual.read_bytes())
        need(dest.read_bytes()==wanted.read_bytes(),'wrong dashboard target')
    upstream=sources.upstream(ROOT,work/'upstream') if args.upstream else None
    need(before==sources.tree(ROOT),'release changed during replay')
    summary=json.loads((fresh/'summary.json').read_bytes())
    dump(work/'verification.json',dict(release='1.2.0',python=sys.version.split()[0],
            manifest=before,results=data,examples=True,dashboard_sha256=sources.sha(page),upstream=upstream,
            controls=summary['named_controls'],matched=summary['matched'],scope=summary['scope'],
            native='captured evidence only',real_V72='HOLD'))
    print(f"PASS  {summary['matched']}/{summary['named_controls']} expected controls, 4,896 reference states, "
          "880 chronology checks and exact file replay. Real V72 HOLD.")


if __name__=='__main__':
    main()

