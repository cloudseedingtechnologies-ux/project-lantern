"""Verify a clean extraction. Optional rebuilds only create data in a temporary directory."""
from pathlib import Path
import sys,hashlib,subprocess, tempfile, argparse, json, lzma
base=Path(__file__).resolve().parent
def need(t,m):
    if not t:raise ValueError(m)
def inventory():
    paths=list(base.rglob('*'));need(all(not p.is_symlink() for p in paths),'links')
    actual={p.relative_to(base).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file() and p!=base/'SHA256SUMS'}
    lines=(base/'SHA256SUMS').read_text().splitlines()
    manifest={s[66:]:s[:64]for s in lines if s[64:66]=='  '}
    need(manifest==actual and len(manifest)==len(lines),'use a fresh unmodified extraction')
    return len(actual)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--full',action='store_true',help='rerun the corrected primary, stress and grouped experiments')
    p.add_argument('--trial',action='store_true',help='also reproduce the original three-argument max charge')
    opts=p.parse_args()
    n=inventory();matches=0
    parent=[sys.executable,'-IBS']+['-O']*int(bool(sys.flags.optimize))
    def cmd(*args):return subprocess.check_output([*parent,*args],cwd=base)
    for prog,out,args in [('controls.py','controls.json',[]),('check_storage.py','storage.json',[]),('proof_audit.py','audit.json',[]),('width_tariff.py','width_tariff.json',['.'])]+[('analyze_stress.py'if panel=='stress'else 'analyze.py',panel+'/results.json',[panel]) for panel in ['trial','primary','stress']]:
        need(cmd(prog,*args)==(base/out).read_bytes(),'mismatch '+out)
        print('checked',out,flush=True);matches+=1
    jobs=[]
    if opts.full:jobs=[('regulated.py','primary'),('stress.py','stress'),('group.py','group')]
    if opts.trial:jobs.append(('run.py','trial'))
    with tempfile.TemporaryDirectory() as scratch:
        for prog,name in jobs:
            new=Path(scratch)/name
            cmd(prog,str(new))
            outputs=['queries.csv','builds.csv','events.jsonl.xz'] if name=='group' else ['requests.csv','streams.csv','score.json','trace.jsonl.xz','dense.jsonl.xz']
            for output in outputs:
                a,b=[(x/output).read_bytes()for x in (new,base/name)]
                if output.endswith('.xz'):
                    a,b=lzma.decompress(a),lzma.decompress(b)
                need(a==b,'mismatch '+name+'/'+output);matches+=1
            print('reproduced',name,len(outputs),flush=True)
    need(n==inventory(),'changed release')
    print(json.dumps(dict(result='PASS',manifest=n,comparisons=matches,regenerated=[y for _,y in jobs])))
if __name__=='__main__':main()
