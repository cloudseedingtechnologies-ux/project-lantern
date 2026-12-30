"""Replay validated controls. No network, writes, seed draw or setup changes."""
from pathlib import Path
import os,sys,hashlib,subprocess,argparse,json
ROOT=Path(__file__).resolve().parent
def need(ok,msg):
    if not ok:raise ArithmeticError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest(p):
    refs={}
    for line in p.read_text().splitlines():
        n,k=line.split('  ',1)
        a=p.parent/k
        need(a.resolve().is_relative_to(ROOT)and not a.is_symlink()and a.is_file(),k)
        a=a.resolve().relative_to(ROOT).as_posix()
        need(a not in refs and sha((ROOT/a).read_bytes())==n,k)
        refs[a]=n
    return refs
def main():
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__,'use -IBS')
    p=argparse.ArgumentParser()
    p.add_argument('--full',action='store_true')
    args=p.parse_args()
    refs=manifest(ROOT/'SHA256SUMS')
    need(all(not x.is_symlink() for x in ROOT.rglob('*')),'links')
    need({x.relative_to(ROOT).as_posix()for x in ROOT.rglob('*')if x.is_file()}==set(refs)|{'SHA256SUMS'},'inventory')
    need(manifest(ROOT/'transfer/SHA256SUMS').items()<=refs.items(),'transfer pins')
    jobs={'identity.py':'direct.json','higher/check.py':'higher/direct.json','geometry.py':'geometry.json',
          'apex/check.py':'apex/direct.json','apex/cells.py':'apex/cells.json','transfer/validate.py':'transfer/validation.txt'}
    if args.full:
        jobs.update({'verify_pair.py':'proof.json','higher/judge.py':'higher/results.json','apex/judge.py':'apex/results.json'})
    records={}
    for program,output in jobs.items():
        body=subprocess.check_output([sys.executable,'-IBS',str(ROOT/program)],cwd=ROOT)
        need(body==(ROOT/output).read_bytes(),output)
        records[program]=sha(body)
    need(manifest(ROOT/'SHA256SUMS')==refs,'changed')
    print(json.dumps(dict(status='PASS',scope='full'if args.full else'direct',direct_streams=8,
       method_events=2304 if args.full else 0,manifest=len(refs),replayed=records),sort_keys=True))
if __name__=='__main__':main()
