"""Offline deterministic QStride verifier. All inputs are read-only."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys

ROOT=Path(__file__).resolve().parent


def sha(x):
    return hashlib.sha256(x).hexdigest()


def need(t,msg):
    if not t:
        raise ValueError(msg)


def validate():
    for name in ['SHA256SUMS','inputs.sha256']:
        found=set()
        for line in (ROOT/name).read_text().splitlines():
            h,s=line.split('  ',1)
            p=ROOT/s
            need(s not in found and p.resolve().is_relative_to(ROOT.parent),'inventory')
            found.add(s)
            need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==h,s)
    return True


def main():
    need(__debug__ and sys.flags.no_site and sys.flags.dont_write_bytecode and sys.flags.isolated,'use -IBS')
    p=argparse.ArgumentParser()
    p.add_argument('records',type=Path)
    p.add_argument('--full',action='store_true')
    args=p.parse_args()
    rec=str(args.records.resolve())
    validate()
    checks={}
    def run(src,expect,*opts):
        out=subprocess.run([sys.executable,'-IBS',src,*opts],cwd=ROOT,check=True,stdout=subprocess.PIPE)
        data=(ROOT/expect).read_bytes()
        need(out.stdout==data,expect)
        checks[expect]=sha(data)
    run('finite.py','finite.json')
    run('design_cost.py','design_cost.json')
    run('controls.py','controls.json',rec)
    run('prefix.py','prefix.csv',rec)
    if args.full:
        run('assess.py','assess.json',rec,'--ledger','results.csv')
        run('check_common.py','common.json',rec,'--ledger','common.csv')
    else:
        out=subprocess.run([sys.executable,'-IBS','check_common.py'],cwd=ROOT,check=True,stdout=subprocess.PIPE)
        expected=json.loads((ROOT/'common.json').read_bytes())
        del expected['experiment']
        need(json.loads(out.stdout)==expected,'common geometry')
        checks['common_geometry']=sha(out.stdout)
    validate()
    print(json.dumps(dict(status='PASS',checks=checks,full=args.full),sort_keys=True,indent=2))


if __name__=='__main__':
    main()
