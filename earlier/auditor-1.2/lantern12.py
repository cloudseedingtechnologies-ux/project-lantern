"""Offline Lantern Evidence Auditor 1.2.0. One assessment, one new destination."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests'),str(ROOT/'native')]
import audit
import sources
import references
import w142
import check_gap
import verify_router
import verify_defaults

SCENARIOS=('clean','missing-conflict','proved-conflict','known-wrong','equality','timing-conflict')


def native():
    result=w142.evaluate(ROOT)
    w142.transcript(ROOT/'evidence/gap',ROOT/'native/gap.cpp')
    result['two_token']=check_gap.run(ROOT/'evidence/gap')
    return result


def router():
    return dict(scope='archived CPU simulator, synthetic A1 inputs',credit=False,
                production='HOLD',routes=verify_router.paired(ROOT/'evidence/routes'),
                defaults=verify_defaults.paired(ROOT/'evidence/defaults'))


def setup():
    audit.need(__debug__ and sys.implementation.name=='cpython' and
               sys.version_info[:2] in ((3,12),(3,13)), 'CPython 3.12 or 3.13, enable assertions')
    os.umask(0o077)


def target(path,*inputs):
    audit.need(not path.is_symlink() and not path.exists(),'choose a new output name')
    resolved=path.resolve()
    audit.need(not resolved.is_relative_to(ROOT) and
               not any(resolved.is_relative_to(p.resolve()) for p in inputs if p is not None),
               'output must be outside the release and submitted inputs')
    return resolved


def main():
    setup()
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    actions=parser.add_subparsers(dest='action',required=True)
    for name in ('example','audit','recover','w142','router','legacy'):
        p=actions.add_parser(name,allow_abbrev=False)
        p.add_argument('--out',type=Path,required=True,help='absent output path outside this release')
        if name=='example':
            p.add_argument('--case',choices=SCENARIOS,default='clean')
            p.add_argument('--v11',action='store_true',help='emit the original clean v1.1 example')
        if name=='recover':
            p.add_argument('partial',type=Path)
        if name in ('audit','recover','legacy'):
            p.add_argument('submission',type=Path)
            p.add_argument('--pins',type=Path,required=True,help='receiver-held JSON')
        if name in ('audit','recover'):
            p.add_argument('--require-certified',action='store_true',
                help='exit with code 3 if certified numerical acceptance is absent')
        if name=='router':
            p.add_argument('--strict',action='store_true',help='exit 3 for a refuted router result')
    a=parser.parse_args()
    out=target(a.out,getattr(a,'submission',None),getattr(a,'partial',None),getattr(a,'pins',None))
    if a.action=='example':
        audit.need(not a.v11 or a.case=='clean','historical example has one form')
        audit.store(out,audit.example(audit.V11) if a.v11 else references.fixtures(a.case))
        print('Created synthetic',a.case,'at',out)
        return 0
    if a.action=='w142':
        info=native()
        audit.dump(out,info)
        print('Saved direct W142 diagnostic results. Certification quarantined. Real V72 HOLD.')
        return 0
    if a.action=='router':
        info=router()
        audit.dump(out,info)
        failed=False
        for name in ('defaults','routes'):
            for variant,r in info[name].items():
                print(name,variant,r['status'],r['counts'])
                failed |= r['status']=='FAIL'
        print('Offline diagnostics only. No certification. Real V72 HOLD.')
        return 3 if a.strict and failed else 0
    if a.action=='legacy':
        # A compatibility read via the inspected, pinned v1.1.0 release.
        with tempfile.TemporaryDirectory(prefix='lantern-v1-compat-') as temp:
            work=Path(temp)
            audit.need(not work.resolve().is_relative_to(ROOT),'use external temporary storage')
            sources.unpack_checked(sources.BASELINE,(ROOT/'inputs'/sources.BASELINE).read_bytes(),extract=work)
            parent=work/sources.PINS[sources.BASELINE][1]
            subprocess.run([sys.executable,'-IBS',str(parent/'lantern11.py'),'legacy',str(a.submission.resolve()),
                            '--pins',str(a.pins.resolve()),'--out',str(out)],cwd=parent,check=True,timeout=120)
        return 0
    if a.action=='recover':
        report=audit.recover(a.partial,a.submission,a.pins,out)
    else:
        report=audit.audit(a.submission,a.pins)
        audit.dump(out,report)
    print(json.dumps(dict(verdicts=report['verdicts'],evidence=report.get('evidence'),
                          certified_numerical_acceptance=report['certified_numerical_acceptance']),indent=2))
    return 3 if a.require_certified and not report['certified_numerical_acceptance'] else 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print('Assessment stopped.',str(exc),file=sys.stderr)
        sys.exit(2)

