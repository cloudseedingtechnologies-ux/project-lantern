"""From the package directory run python3 -IBS replay.py. Optionally pass --quick or --desktop PATH."""
import argparse,sys,subprocess,tempfile,os
from pathlib import Path
root=Path(__file__).resolve().parent
def need(ok,path):
    if not ok:raise ArithmeticError(str(path))
def run(script,*args,expected=None):
    print('Running',script,flush=True)
    b=subprocess.run([sys.executable,'-IBS',root/script,*args],cwd=root,capture_output=False,
                       stdout=subprocess.PIPE,check=True).stdout
    if expected:need((root/expected).read_bytes()==b,expected)
def match(folder,prefix,items):
    for f in items:need((folder/f).read_bytes()==(root/prefix/f).read_bytes(),f)
def main():
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument('--quick',action='store_true',help='Only the A100 and selector parts')
    p.add_argument('--desktop',type=Path,help='Optional additional extracted Seven Bins v1.0.0, see ticks/TICKS.md')
    opt=p.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        t=Path(temp);d=t/'unpacked'
        run('unpack.py',d)
        run('lineage.py',d,expected='lineage.json')
        run('audit.py',d,t/'roll')
        match(t/'roll','measured',[x.name for x in (root/'measured').iterdir()])
        run('source/sourcecheck.py',root/'sources/M5.zip',expected='source/sourcecheck.txt')
        run('source/transforms.py',d/'swarm/gpu_v72_11/lantern_v72_11_d128_gpu.cu',root/'sources/pinned.ipynb',expected='source/transforms.txt')
        run('selector.py',d/'M5',expected='selector.json')
        if not opt.quick:
            run('ticks/ticks.py',expected='ticks/result.json')
            run('ticks/second.py',expected='ticks/second.json')
            if opt.desktop:run('ticks/physical.py',opt.desktop.resolve(),expected='ticks/physical.json')
            a=[d/'parent',d/'swarm',t/'first']
            run('scalar/replay.py',*a)
            outputs=['paired.csv','summary.json']
            match(a[-1],'scalar/observed',outputs)
            for name in ['words25','fold']:run('scalar/'+name+'.py',*a,expected='scalar/'+name+'.json')
            run('confirm/confirm.py',*a[:2],t/'confirm')
            match(t/'confirm','confirm/observed',outputs)
            run('confirm/physical.py',t/'confirm',expected='confirm/physical.json')
    print('PASS', 'A100 and selector only' if opt.quick else 'all bundled deterministic checks', 'optional Desktop physical replay included' if opt.desktop and not opt.quick else '')
if __name__=='__main__':main()
