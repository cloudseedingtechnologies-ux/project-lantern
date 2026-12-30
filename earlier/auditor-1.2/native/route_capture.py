"""Optional synthetic 407 reference-router capture on an offline CPU. No actual I/O workload."""
import argparse
from pathlib import Path
import json
import platform
import subprocess
import sys
import tempfile
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from reproduce import digest, vetted, require, PIN, VARIANTS, OLD, NEW


def collect(source,out,compare,defaults=False):
    src='defaults.cpp' if defaults else 'router.cpp'
    headers=vetted(source)
    out.mkdir(mode=0o700)
    driver=(HERE/src).read_bytes()
    log=dict(archive=PIN,driver=digest(driver),commands=[],headers={k:digest(x) for k,x in headers.items()},
             python=platform.python_version(),arch=platform.machine(),transcripts={},
             compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
             run=['./router','grid'])
    matches={}
    with tempfile.TemporaryDirectory(prefix='lantern-407-') as tmp:
        work=Path(tmp)
        for filename,raw in headers.items():
            (work/filename).write_bytes(raw)
        (work/src).write_bytes(driver)
        header=next(work.glob('407_*.hpp'))
        for variant in VARIANTS:
            if variant=='isolated_change':
                before=header.read_text()
                require(before.count(OLD)==1,'unexpected divider')
                header.write_text(before.replace(OLD,NEW))
                log['experimental_407']=digest(header.read_bytes())
            for opt in ('-O3','-O0'):
                cmd=['g++','-std=c++23',opt,'-ffp-contract=off','-fno-fast-math',src,'-o','router']
                name=variant+opt+'.txt'
                print('Starting',name,flush=True)
                log['commands'].append([variant,cmd])
                subprocess.run(cmd,cwd=work,check=True,timeout=240)
                with (out/name).open('xb') as f:
                    subprocess.run(log['run'],cwd=work,stdout=f,check=True,timeout=1800)
                data=(out/name).read_bytes()
                log['transcripts'][name]=digest(data)
                if compare:
                    matches[name]=data==(compare/name).read_bytes()
                print('Completed',name,log['transcripts'][name],flush=True)
    log['optimization_agrees']=all((out/(v+'-O0.txt')).read_bytes()==(out/(v+'-O3.txt')).read_bytes()
                                   for v in VARIANTS)
    if matches:
        log['matches_capture']=matches
    with (out/'native.json').open('x') as f:
        json.dump(log,f,indent=2,sort_keys=True)
        f.write('\n')
    require(log['optimization_agrees'] and all(matches.values()),'different results, preserve raw captures')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('bundle',type=Path)
    ap.add_argument('--out',required=True,type=Path,help='new directory in scratch')
    ap.add_argument('--compare',type=Path,help='expected raw records')
    ap.add_argument('--defaults',action='store_true',help='new constant-row and underflow controls')
    a=ap.parse_args()
    collect(a.bundle,a.out,a.compare,a.defaults)

