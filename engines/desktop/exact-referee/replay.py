"""Repeat the CPU-only numerical checks in fresh storage. Read submission ZIPs as data only."""
from pathlib import Path
import os,sys,io,zipfile,hashlib,subprocess,json,platform,re,argparse
ROOT=Path(__file__).resolve().parent
MAIN='Lantern-Desktop-rc2-Evidence.1'
V73='Lantern_V72_3_RealKV_FasterThanDense_Lean4_2026-12-28'
def need(b,m):
    if not b:raise ValueError(str(m))
def h(x):return hashlib.sha256(x).hexdigest()
def get(p):
    need(p.is_file() and not p.is_symlink(),p)
    return p.read_bytes()
def save(p,b):
    with p.open('xb') as f:
        f.write(b);f.flush();os.fsync(f.fileno())
    need(get(p)==b,p)
def files(d):
    need(d.is_dir() and not d.is_symlink(),d)
    out={}
    for p in sorted(d.rglob('*')):
        need(not p.is_symlink(),p)
        if not p.is_dir():out[p.relative_to(d).as_posix()]=h(get(p))
    return out
def check_hashes(data,ref):
    keys=data.decode('ascii').splitlines();d={}
    for k in keys:
        need(re.fullmatch('[0-9a-f]{64}  [A-Za-z0-9_./-]+',k) and k[66:] not in d,'manifest')
        d[k[66:]]=k[:64]
    need(d==ref,'manifest mismatch')
    return len(d)
def directory(d):
    v=files(d)
    v.pop('SHA256SUMS')
    return check_hashes(get(d/'SHA256SUMS'),v)
def archive(p,digest,stem,n):
    b=get(p)
    need(h(b)==digest and get(p.with_suffix('.zip.sha256'))==(digest+'  '+p.name+'\n').encode(),'detached input hashes')
    z=zipfile.ZipFile(io.BytesIO(b))
    need(len(z.infolist())==n and len(set(k.casefold() for k in z.namelist()))==n and z.testzip() is None,'member checks')
    need(all(k.startswith(stem) for k in z.namelist()),'common root')
    ref={k[len(stem):]:h(z.read(k)) for k in z.namelist() if k!=stem+'SHA256SUMS'}
    need(check_hashes(z.read(stem+'SHA256SUMS'),ref)==n-1,'inventory')
    return z
def inputs():
    local=directory(ROOT)
    cp=ROOT/'pass08/000006'
    need(directory(cp)==12,'checkpoint 6')
    a=ROOT/'inputs'/(MAIN+'.zip');b=ROOT/'inputs'/(V73+'.zip')
    z=archive(a,'53ce52df0005f512dd751f6daea23175defe4dfe3baaa435c2ea50a9b7f2a917',MAIN+'/',189)
    v=archive(b,'66f3a5f21b064d6cbe625d168780ca2d866acc7fc9ce5328732d0c122c235e90','',97)
    receipt=get(ROOT/'inputs'/(MAIN+'-verification.json'))
    need(h(receipt)=='260974c2f1ba860cb1f202392a50925ff143e6f61691059a00dda1f1d474550c' and json.loads(receipt)['sha256']==h(get(a)),'parent receipt')
    need(h(z.read(MAIN+'/.astralis/lantern-desktop-order/000005/SHA256SUMS')) in get(cp/'CHECKPOINT.md').decode(),'checkpoint chain')
    c=z.read(MAIN+'/inputs/Lantern_V72_2_Build5_Unified_CPU_GPU_2026-12-27.zip')
    need(h(c)=='8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b','earlier input')
    prior=zipfile.ZipFile(io.BytesIO(c));names=[s for s in prior.namelist() if s.startswith('.astralis/')]
    need(len(names)==60 and all(v.read(s)==prior.read(s) for s in names),'lineage')
    count=0
    for i in range(1,12):
        d='.astralis/lantern-v72-closure/%06d/'%i
        parts={k[len(d):]:h(v.read(k)) for k in v.namelist() if k.startswith(d) and k!=d+'SHA256SUMS'}
        count+=check_hashes(v.read(d+'SHA256SUMS'),parts)
    need(count==57,'checkpoint references')
    need(not any(n.lower().endswith('.rkv') for n in v.namelist()),'unexpected raw data')
    required=json.loads(z.read(MAIN+'/receipts/INDEX.json'))['missing']
    wanted={required['build4_archive'],*required['producer_reported_sha256'].values()}
    need(all(h(v.read(k)) not in wanted for k in v.namelist()),'new input available, re-evaluate')
    return dict(inventory=local,manifest_sha256=h(get(ROOT/'SHA256SUMS')),parent_members=189,parent_digests=188,
                v73_members=97,v73_digests=96,v73_checkpoint_digests=count,prior_checkpoint_files_equal=len(names),
                primary_campaign_files_found=0,raw_rkv_files=0)
def main(opt):
    os.umask(0o077)
    out=opt.new.absolute()
    need(not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(ROOT),'use a new directory outside the package')
    need(sys.version_info>=(3,11) and sys.float_info.mant_dig==53 and sys.float_info.rounds==1,'Python binary64 required')
    summary=inputs()
    out.mkdir(mode=0o700)
    env=dict(LANG='C',LC_ALL='C',TZ='UTC',CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
             MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',PATH=os.defpath)
    tests=[]
    def run(name,script,reference,*args):
        print('Checking',name,flush=True)
        dest=out/name;ref=ROOT/reference
        proc=subprocess.run([sys.executable,'-IBS',str(ROOT/script),*map(str,args),str(dest)],cwd=out,env=env,
                             stdin=subprocess.DEVNULL,capture_output=True)
        if proc.returncode or proc.stderr:
            save(out/(name+'.stderr'),proc.stderr)
            raise RuntimeError(name+' interrupted, keep scratch\n'+proc.stderr[-1000:].decode(errors='replace'))
        if ref.is_dir():
            outputs=files(dest);need(outputs==files(ref),'reproduction mismatch '+name);n=len(outputs)
        else:need(get(dest)==get(ref),'file mismatch '+name);n=1
        tests.append([name,n])
        return dest
    a=ROOT/'inputs'/(MAIN+'.zip');b=ROOT/'inputs'/(V73+'.zip')
    s=run('synthetic','src/synthetic.py','expected/synthetic')
    run('bridge','bridge/controls.py','bridge/expected',b)
    run('receipts','advisory/check.py','advisory/expected',b)
    run('integer','src/premises.py','expected/premises')
    if not opt.quick:
        c=run('historical','src/cross.py','expected/history',a,b)
        t=run('serial','src/reporting.py','expected/serial',a,b,c)
        j=run('independent.json','independent/second.py','independent/replay.json',a,b)
        run('stress.json','independent/edges.py','independent/stress.json',ROOT/'src/referee.py')
        run('linear','src/linear_trials.py','expected/linear',s)
        run('comparison','src/triage.py','expected/comparison',a,c,t,j)
    need(inputs()==summary,'changed input or package')
    summary.update(verified=True,scope='quick' if opt.quick else 'full',steps=tests,file_comparisons=sum(t[1] for t in tests),
                   python=platform.python_version(),machine=platform.machine(),platform=platform.system(),
                   native_executions=0,real_V72='HOLD',lean_replay=False,observer_custody='UNRESOLVED')
    save(out/'replay-summary.json',(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode())
    print('VERIFIED',summary['scope'],len(tests),'steps,',summary['file_comparisons'],'byte comparisons, real V72 HOLD')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('new',type=Path)
    ap.add_argument('--quick',action='store_true',help='Verify the two bundles and repeat small synthetic checks. Skip historical replay, stress and long-head trials.')
    main(ap.parse_args())
