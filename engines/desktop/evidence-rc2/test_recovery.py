"""Small recovery checks on isolated copies. Writes under NEW only. Never modifies a saved package."""
from pathlib import Path
import subprocess,sys,os,json,hashlib,shutil,zipfile
def h(b):return hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x:raise RuntimeError(m)
def dump(p,b):
    with p.open('xb') as f:f.write(b)
    need(p.read_bytes()==b,'reread')
def hashes(p):return {f.relative_to(p).as_posix():h(f.read_bytes()) for f in p.rglob('*') if f.is_file()}
def main(root,out):
    root=root.resolve();out=out.resolve()
    need(not out.exists() and not out.is_relative_to(root),'use an absent folder outside the inputs')
    src=hashes(root)
    out.mkdir(mode=0o700);checks=[]
    def run(label,folder,dest,expect=None,extra=()):
        r=subprocess.run([sys.executable,'-IBS',str(folder/'replay.py'),'--inputs-only',*map(str,extra),str(dest)],
                        capture_output=True,cwd=out,stdin=subprocess.DEVNULL)
        if expect is None:need(r.returncode==0 and json.loads((dest/'replay-summary.json').read_bytes())['verified'],str(r.stderr[-400:]))
        else:need(r.returncode!=0 and expect.encode('ascii') in r.stderr,(label,r.returncode,r.stderr[-400:]))
        checks.append(label)
    fresh=out/'valid';run('package with optional image absent',root,fresh)
    v=json.loads((fresh/'replay-summary.json').read_bytes())
    need(not v['runs'] and v['historical_image'].startswith('HOLD'),'inputs only')
    before=hashes(fresh)
    run('existing output rejected',root,fresh,'refusing existing output')
    need(before==hashes(fresh),'prior run changed')
    run('nested output rejected',root,root/'unused-output','use a separate scratch directory')
    run('wrong static ZIP rejected',root,out/'wrong-static','SHA-256 changed',('--static-zip',root/'inputs/Lantern-rc2-resume.1.zip'))
    # Build incomplete and damaged data trees under fresh paths. No original is edited.
    for tag,rel in [('missing','receipts/PASS-07-verification.json'),('changed','notes/PLAN.md')]:
        scratch=out/tag;scratch.mkdir(mode=0o700)
        for key in src:
            d=scratch/key;d.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            if key==rel and tag=='missing':continue
            raw=(root/key).read_bytes()
            if key==rel:raw=raw[:-1]+bytes([raw[-1]^1])
            dump(d,raw)
        dest=out/('denied-'+tag)
        run(tag+' entry rejected',scratch,dest,'incomplete or changed')
        need(not dest.exists(),'no output before manifest verification')
    run('fresh recovery after interrupted copy',root,out/'resumed')
    need(before==hashes(out/'resumed') and hashes(root)==src,'resumed or original bytes differ')
    report={'environment':sys.version.split()[0],'checks':checks,'source_unchanged':True,'scope':'input recovery only',
            'recovered_files':len(before),'source_inventory_sha256':src['SHA256SUMS']}
    dump(out/'controls.json',(json.dumps(report,sort_keys=True,indent=2)+'\n').encode())
    print(json.dumps(report))
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)!=3:raise SystemExit('usage: python3 -IBS test_recovery.py PACKAGE_ROOT NEW')
    main(*map(Path,sys.argv[1:]))
