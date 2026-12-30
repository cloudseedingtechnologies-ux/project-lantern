"""Project Lantern 1.1.0 • offline CPU evidence auditor."""
from pathlib import Path
import argparse, sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
import audit, legacy

def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    actions=parser.add_subparsers(dest='action',required=True)
    for name in ('example','audit','recover','legacy'):
        p=actions.add_parser(name)
        if name!='example':
            if name=='recover':
                p.add_argument('partial',type=Path)
            p.add_argument('submission',type=Path)
            p.add_argument('--pins',type=Path,required=True)
        p.add_argument('--out',type=Path,required=True)
    a=parser.parse_args()
    if a.action=='example':
        audit.store(a.out,audit.example())
        print('Created synthetic example',a.out)
        return 0
    if a.action=='recover':
        result=audit.recover(a.partial,a.submission,a.pins,a.out)
    else:
        f=legacy.evaluate if a.action=='legacy' else audit.audit
        result=f(a.submission,a.pins)
        audit.dump(a.out,result)
    print(*[k+'='+v for k,v in result['verdicts'].items()],sep='\n')
    # A zero exit reports that an assessment was written, never qualification.
    return 0

if __name__=='__main__':
    sys.exit(main())

