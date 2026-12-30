"""Lantern Desktop Carry. Offline replay from a verified private copy.
Use a NEW output directory outside this package. Does not reroll any seeds.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from collections import Counter
import sys,os,shutil,time,argparse,tempfile,subprocess,zipfile,lzma,platform,hashlib,json
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import inspect_records as audit
from inspect_records import need,sha
PARENT='f9628a93f2f7df196afc032d164d85b300840cc316366750ee4d099af04dba96'
EXTRAS=('hwitness2','dirpairs','hadjudicate','qpairs')
GROUPS={
'history':['dirhistory','hhistory','chistory','shistory'],
'controls':['dircontrols','hdev','cdev','sdev'],
'first':['dirfresh','dirpairs','hfresh','cfresh','sfresh','guardfresh'],
'second':['hblind','hadjudicate','cblind','sblind','guardblind'],
'witness':['hwitness2','cwitness','switness'],
'third':['cquest','qpairs','squest']}
JOBS={
 'dirhistory':'direction/campaign.py history @','dircontrols':'direction/campaign.py controls @',
 'dirfresh':'direction/campaign.py fresh @','dirpairs':'halo/recheck_direction.py work/dirfresh @',
 'hhistory':'halo/panel.py history @ work/dirhistory','hdev':'halo/panel.py controls @ work/dircontrols',
 'hfresh':'halo/panel.py fresh @ work/dirfresh','hblind':'halo/panel.py blind @',
 'guardblind':'halo/guard_suite.py blind work/hblind @','guardfresh':'halo/guard_suite.py fresh work/hfresh @',
 'hwitness2':'halo/witness.py @','hadjudicate':'carry/adjudicate.py work/hblind @',
 'qpairs':'carry/quest_truth.py work/cquest @','cwitness':'carry/trial.py witness @','cquest':'carry/trial.py quest @'}
for k,p in (('history','history'),('dev','controls'),('fresh','fresh'),('blind','blind')):
    JOBS['c'+k]='carry/trial.py '+p+' @ work/h'+k
for k in ('history','dev','fresh','blind','witness','quest'):
    JOBS['s'+k]='split/survey.py work/c'+k+' @'
def write(p,data):
    with p.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
def files(home):
    a=set()
    for p in home.rglob('*'):
        need(not p.is_symlink(),'link')
        if p.is_dir():continue
        need(p.is_file(),'special member')
        a.add(p.relative_to(home).as_posix())
    return a
def refs(m):
    lines=m.decode().splitlines()
    idx={r[66:]:r[:64]for r in lines if r[64:66]=='  '}
    need(len(idx)==len(lines)==len({k.casefold()for k in idx}), 'manifest entries')
    return idx
def manifest(home):
    m=(home/'SHA256SUMS').read_bytes()
    idx=refs(m)
    need(set(idx)==files(home)-{'SHA256SUMS'},'manifest coverage')
    for k,h in idx.items():need(sha((home/k).read_bytes())==h,k)
    return dict(files=len(idx),digest=sha(m))
def base():
    root=manifest(ROOT)
    m=(ROOT/'origin/MANIFEST.rc1').read_bytes()
    need(sha(m)==PARENT,'origin')
    c=0
    for k,h in refs(m).items():
        if k.split('/')[0]in ('records','output','history','evidence','timings'):continue
        t=ROOT/('origin/'+k if k in ('CLAIM.json','HISTORY.md','README.md','HANDOFF.md','replay.py')else k)
        need(sha(t.read_bytes())==h,'parent '+k);c+=1
    checkpoints={}
    last=None
    for p in sorted((ROOT/'continuity').iterdir()):
        need(p.name==f"{len(checkpoints)+1:06d}",'sequence')
        if last:need(last in (p/'CHECKPOINT.md').read_text(),'chain')
        checkpoints[p.name]=last=manifest(p)['digest']
    root.update(parent_matches=c,checkpoints=checkpoints)
    need(set(JOBS)=={x.name for x in (ROOT/'records').iterdir()},'runs')
    return root
def stage(out):
    if out:
        dest=out.resolve()
        need(not dest.is_relative_to(ROOT),'choose a new location outside the package')
        dest.mkdir(mode=0o700)
    else:dest=Path(tempfile.mkdtemp(prefix='lantern-carry-'))
    for p in ROOT.iterdir():
        if p.name in ('output','records','controls','tables','origin','continuity','SHA256SUMS','input'):continue
        if p.is_dir():shutil.copytree(p,dest/p.name)
        else:shutil.copyfile(p,dest/p.name)
    shutil.copytree(ROOT/'input/archives',dest/'input/archives')
    for sub in ('work','tmp','logs'):(dest/sub).mkdir()
    return dest
def compare(dst,src):
    x=files(dst);y=files(src)
    actual={k[:-3] if k.endswith(('.csv.xz','.jsonl.xz'))and k!='events.jsonl.xz'else k:k for k in y}
    need(set(actual)==x,('coverage',src.name,sorted(set(actual)^x)[:5]))
    for k,z in actual.items():
        p=(src/z).read_bytes()
        if z!=k:p=lzma.decompress(p)
        a=(dst/k).read_bytes()
        need(a==p,('difference',dst.name,k,sha(a),sha(p)))
    return len(x)
def main():
    os.umask(0o077)
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site and __debug__,'use -IBS')
    a=argparse.ArgumentParser(description=__doc__)
    mode=a.add_mutually_exclusive_group()
    mode.add_argument('--panel',choices=GROUPS)
    mode.add_argument('--full',action='store_true')
    mode.add_argument('--manifest-only',action='store_true')
    a.add_argument('--out',type=Path)
    a.add_argument('--jobs',choices=(1,2,3),type=int,default=1)
    cfg=a.parse_args()
    start=time.monotonic()
    data=base()
    print('PASS manifest, parent and checkpoint chain',data['files'],flush=True)
    if cfg.manifest_only:return
    dest=stage(cfg.out);print('Private scratch',dest,flush=True)
    env=dict(os.environ,CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
             MKL_NUM_THREADS='1',TMPDIR=str(dest/'tmp'))
    env.pop('ASTRA_V22_DIR',None)
    steps={}
    def launch(k,args,expect=None):
        t=time.monotonic()
        task=[sys.executable,'-IBS',*map(str,args)]
        r=subprocess.run(task,cwd=dest,env=env,capture_output=True)
        write(dest/('logs/'+k+'.out'),r.stdout);write(dest/('logs/'+k+'.err'),r.stderr)
        need(r.returncode==0,(k,'see logs',r.stderr[-200:]))
        if expect:
            saved=(ROOT/expect).read_bytes()
            if k in ('direction_math','halo_math','carry_math'):
                v,w=map(json.loads,(r.stdout,saved))
                field=dict(direction_math='runtime',halo_math='environment',carry_math='host')[k]
                v.pop(field);w.pop(field);need(v==w,k)
            else:need(saved==r.stdout,'stdout '+k)
        steps[k]=dict(command=list(map(str,args)),wall_s=round(time.monotonic()-t,3),
                bytes_verified=1 if expect else 0,log_sha256=sha(r.stdout))
    def recalc(key):
        launch(key,JOBS[key].replace('@','work/'+key).split())
        steps[key]['bytes_verified']=compare(dest/'work'/key,ROOT/'records'/key)
        print('PASS replay',key,steps[key]['bytes_verified'],flush=True)
    def chain(g):
        for k in GROUPS[g]:recalc(k)
    launch('intake',['study/intake.py'])
    for k,src in [('dirlock','direction/campaign.py'),('halolock','halo/binding.py'),('carrylock','carry/commit_reader.py')]:
        launch(k,[src,'check'])
    print('PASS three archive manifests, ancestor checks and three draws',flush=True)
    for k in ('direction_math','halo_math','carry_math','halo_review','prism_review','rayguard_review','carry_review','split_review'):
        launch(k,[k+('/check.py'if k.endswith('_math')else'/checks.py')],k+'/results.json')
    for k,src in [('wedcheck','direction/testcases.py'),('halocontrol2','halo/controls.py'),('ctest2','carry/control_run.py'),('splitsmoke2','split/smoke.py')]:
        launch(k,[src],'controls/'+k+'.out')
    print('PASS proof and numerical controls',flush=True)
    groups=list(GROUPS)if cfg.full else [cfg.panel]if cfg.panel else []
    if groups:
        with ThreadPoolExecutor(max_workers=cfg.jobs)as pool:
            for task in as_completed(pool.submit(chain,g)for g in groups):task.result()
    reports={}
    for k in sorted(set(JOBS)-set(EXTRAS)):
        reports[k]=audit.audit(ROOT/'records'/k)
    print('PASS ledger / event / packet audit',len(reports),flush=True)
    launch('tables',['tables.py',ROOT/'records',ROOT/'controls',dest/'tables'])
    tables=compare(dest/'tables',ROOT/'tables')
    total=sum(v['stored_decisions']for v in reports.values())
    receipt=dict(status='PASS',scope=groups or ['stored checks and controls'],manifest=data,python=platform.python_version(),
       platform=platform.system(),elapsed_s=round(time.monotonic()-start,3),jobs=cfg.jobs,steps=steps,
       records=reports,stored_decisions=total,table_matches=tables,artifacts=sum(x['bytes_verified']for x in steps.values()))
    write(dest/'verification.json',(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode())
    print('PASS',total,'stored decisions',len(steps),'commands',dest/'verification.json')
if __name__=='__main__':main()
