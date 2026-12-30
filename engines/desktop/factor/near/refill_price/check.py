"""Manifest check and offline numerical reproduction from an initialized source tree."""
from pathlib import Path
from hashlib import sha256
import argparse,json,subprocess,sys

HERE=Path(__file__).resolve().parent

def need(test,error):
    if not test:raise ValueError(error)

def read_manifest(name,base):
    found=set()
    for line in (HERE/name).read_text().splitlines():
        h,k=line.split('  ',1)
        x=base/k
        need(k not in found and not x.is_symlink()and x.resolve().is_relative_to(base),'path')
        need(sha256(x.read_bytes()).hexdigest()==h,k)
        found.add(k)
    if name=='SHA256SUMS':
        need(found=={f.name for f in HERE.iterdir() if f.name!=name},'local coverage')
    return len(found)

def main():
    need(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,'use -IBS')
    cli=argparse.ArgumentParser()
    cli.add_argument('--full',action='store_true',help='also run all 480 maximum-tail controls')
    cli.add_argument('streams',nargs='*',type=Path,help='optional adApex and adHigher streams.xz, in that order')
    options=cli.parse_args()
    need(len(options.streams) in (0,2),'expected two optional files, or neither')
    n=read_manifest('SHA256SUMS',HERE)+read_manifest('inputs.sha256',HERE.parents[1])
    args=[str(p.resolve())for p in options.streams]
    steps=[('audit','first' if args else 'constructed',args)]
    if args:
        steps.append(('negative','negative',args))
    if options.full:
        steps.append(('coverage','coverage',[]))
    out={}
    for script,name,params in steps:
        b=subprocess.check_output([sys.executable,'-IBS',str(HERE/(script+'.py')),*params],cwd=HERE)
        need(b==(HERE/(name+'.json')).read_bytes(),name+' replay')
        d=json.loads(b)
        need(d['status']=='PASS',name+' status')
        out[name]=sha256(b).hexdigest()
    return dict(status='PASS',hashes=n,full=options.full,archived_pairs=bool(args),comparisons=out)
if __name__=='__main__':print(json.dumps(main(),sort_keys=True))
