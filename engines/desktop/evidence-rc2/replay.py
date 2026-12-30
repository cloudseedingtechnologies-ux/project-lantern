"""Lantern Desktop rc2 Evidence.1. Offline, CPU, standard libraries and Node 24.
Use a NEW output directory outside this extracted package. Never run a native candidate.
"""
from pathlib import Path
import argparse,hashlib,json,os,platform,re,shutil,stat,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parent
PARENT='1ce6408ca17d787ced2d14df8c85470f4105c0e30d0034298294f500b9090616'
B5='8eea433ccb50058707c926f0caf407773152554623e68b6525f7800ee5391a3b'
STATIC='a3276c39d0eb2726fa66f5349aa5fe9a8a92766e1157401676f1b451c28dfab6'
FROZEN='237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47'
PRE='d9c810b2a6c77dc72b07253abcdba6cbeb74d2b7903c4afda1e9787dacc65095'
PROBE='eb34bd71ec5be95c64962766d6c1c8f154f012fce29e2ed98c087e6bd4156975'
def check(ok,message):
    if not ok:raise ValueError(str(message))
def h(b):return hashlib.sha256(b).hexdigest()
def get(p,d=None):
    check(p.is_file() and not p.is_symlink(),p)
    b=p.read_bytes()
    if d:check(h(b)==d,'SHA-256 changed '+str(p))
    return b
def save(p,b):
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    check(get(p)==b,'write '+str(p))
def files(base):
    check(base.is_dir() and not base.is_symlink(),base)
    entries={}
    for p in sorted(base.rglob('*')):
        check(not p.is_symlink(),'link '+str(p))
        if p.is_dir():continue
        entries[p.relative_to(base).as_posix()]=h(get(p))
    return entries
def manifest(root,key='SHA256SUMS',closed=True,pin=None):
    ls=get(root/key,pin).decode('ascii').splitlines()
    ref={}
    for s in ls:
        check(re.fullmatch(r'[0-9a-f]{64}  [A-Za-z0-9_./-]+',s),'invalid inventory '+key)
        n=s[66:];check(all(c not in ('','.','..') for c in n.split('/')) and n not in ref,'path or duplicate')
        ref[n]=s[:64]
    if closed:
        d=files(root);d.pop(key)
        check(ref==d,'incomplete or changed '+str(root))
    else:
        for n,v in ref.items():get(root/n,v)
    return len(ref)
def zipper(p,d,size,count):
    b=get(p,d)
    if size:check(len(b)==size,'size')
    check(get(p.with_name(p.name+'.sha256'))==(d+'  '+p.name+'\n').encode(),'sidecar')
    with zipfile.ZipFile(p) as z:
        check(len(set(x.casefold() for x in z.namelist()))==len(z.infolist())==count and z.testzip() is None,'CRC or member count')
    return d
def verify_model_zip(b5):
    with zipfile.ZipFile(b5) as z:
        allh={n:h(z.read(n)) for n in z.namelist()};result={}
        for n in sorted(allh):
            if not n.endswith('SHA256SUMS'):continue
            sub=n[:-10];lst=z.read(n).decode('ascii').splitlines()
            entries={sub+x[66:]:x[:64] for x in lst}
            check(all(x[64:66]=='  ' for x in lst) and len(entries)==len(lst) and
                  entries=={k:v for k,v in allh.items() if k.startswith(sub) and k!=n},'Build 5 manifest')
            result[n]=len(entries)
    check(result['SHA256SUMS']==112 and len(result)==11 and sum(result.values())==162,'Build 5 checks')
    return result

def execute(opt):
    os.umask(0o077)
    out=opt.destination.absolute()
    check(not out.resolve().is_relative_to(ROOT) and not out.is_symlink(),'use a separate scratch directory')
    check(not out.exists(),'refusing existing output')
    m=manifest(ROOT)
    sys.path.insert(0,str(ROOT/'study'))
    from seal import verify
    independent=manifest(ROOT,'notes/INDEPENDENT.sha256',False,'0e4b52e3e474c18cdac5ca70ea9a680df8e8ad212cef65cf6b5825844ebbf044')
    manifest(ROOT/'challenge/release','SOURCE.sha256',False,'b8d7e96c8b924c49bec6452ddbbba582c5608797ba9a148b7b93a8bd3f23ad1f')
    cp=ROOT/'.astralis/lantern-desktop-order'
    checkpoints={p.name:manifest(p) for p in sorted(cp.iterdir())}
    check(list(checkpoints)==['%06d'%i for i in range(1,6)],'checkpoint count')
    for i in range(2,6):
        p=cp/('%06d'%i);prev=cp/('%06d'%(i-1))
        check(h(get(prev/'SHA256SUMS')) in get(p/'CHECKPOINT.md').decode(),'checkpoint predecessor')
    source=ROOT/'inputs'
    a=source/'Lantern-rc2-resume.1.zip'
    b=source/'Lantern_V72_2_Build5_Unified_CPU_GPU_2026-12-27.zip'
    zipper(a,PARENT,8978074,163);zipper(b,B5,402652,113)
    receipt=json.loads(get(source/'Lantern-rc2-resume.1-verification.json','4c0c5ee72350028fa16d3ec76ea7df6872811406e745d0439a03da3f23452a36'))
    check(receipt['archive']==a.name and receipt['bytes']==a.stat().st_size,'parent receipt')
    out.mkdir(mode=0o700)
    info=dict(replay='inputs-only' if opt.inputs_only else 'offline CPU',package_internal_hashes=m,
              package_manifest_sha256=h(get(ROOT/'SHA256SUMS')),early_seal=independent,checkpoints=checkpoints,
              python=platform.python_version(),machine=platform.machine(),system=platform.system(),
              complete_native_observations=0,external_observer='UNRESOLVED',real_V72='HOLD',runs=[],compared={})
    info['parent']=verify(a,PARENT,out/'parent')
    old=out/'parent'/a.stem
    manifest(old,pin='1ff2837cc839ee2fd2528cd5113e692f0588e1d2422ff456adccfe95a305c2c0')
    p=old/'preserved-reconstruction/Lantern-Evidence-Auditor-v1.3.0-rc2-preflight.1.zip'
    get(p.parent/'RECEIPT.json','87d233cfaabab7f31ad1d92b5f138a29bce9dfa01a6c93021973680e88423ee8')
    info['preflight']=verify(p,PRE,out/'preflight')
    pre=out/'preflight'/p.stem
    check(info['preflight']['size']==3209608 and manifest(pre)==38 and manifest(pre/'checkpoints/rc2-preflight-000001')==6,'preflight')
    for q in [pre/'receiver.cjs',old/'pinned-intake/receiver.cjs',old/'reconstruction/receiver.cjs']:get(q,FROZEN)
    info['frozen_receiver']=FROZEN
    info['build5']=dict(zip_sha256=B5,manifests=verify_model_zip(b))
    static_data=None
    info['historical_image']='HOLD / separate image absent, static checks not repeated'
    if opt.static_zip:
        static_name='Lantern-Desktop-rc2-Static-Evidence.1.zip'
        src=opt.static_zip.absolute();data=get(src,STATIC)
        check(len(data)==139756,'wrong static size')
        local=out/static_name;save(local,data)
        info['static_inventory']=verify(local,STATIC,out/'static')
        static_data=out/'static'/local.stem/'quarantine/probe-407-archived.elf.data'
        check(len(get(static_data,PROBE))==260448 and static_data.stat().st_mode&0o111==0,'inert data only')
        info['historical_image']='image digest matched, arithmetic not rerun'
    def finish():
        check(manifest(ROOT)==m and manifest(old)==162,'input inventory changed')
        if static_data:get(static_data,PROBE)
        info['byte_comparisons']=sum(info['compared'].values())
        info['verified']=True
        save(out/'replay-summary.json',(json.dumps(info,sort_keys=True,indent=2)+'\n').encode())
        print('VERIFIED',info['replay'],'|',len(info['runs']),'runs |',info['byte_comparisons'],'files |',info['historical_image'],'| V72 HOLD')
    if opt.inputs_only:return finish()
    env=dict(PATH=os.environ.get('PATH',os.defpath),LANG='C',LC_ALL='C',TZ='UTC',CUDA_VISIBLE_DEVICES='-1',
             OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',UV_THREADPOOL_SIZE='1')
    node=shutil.which('node')
    check(node is not None,'Node 24 required')
    info['node']=subprocess.check_output([node,'--version'],env=env,text=True).strip()
    if static_data:
        check(shutil.which('objdump'),'GNU objdump required for the separate static review')
        info['objdump']=subprocess.check_output(['objdump','--version'],env=env,text=True).splitlines()[0]
    def run(name,script,*args):
        print('Checking',name,flush=True)
        loc=ROOT/script
        if loc.suffix=='.py':cmd=[sys.executable,'-IBS',str(loc)]
        elif loc.suffix=='.cjs':cmd=[node,'--single-threaded','--v8-pool-size=1',str(loc)]
        else:raise ValueError('script type')
        p=subprocess.run(cmd+list(map(str,args)),cwd=out,stdin=subprocess.DEVNULL,capture_output=True,env=env)
        if p.returncode:
            save(out/(name+'.stderr'),p.stderr)
            raise RuntimeError(name+' failed, scratch retained\n'+p.stderr[-1500:].decode(errors='replace'))
        check(not p.stderr,name+' emitted diagnostics '+p.stderr[:300].decode(errors='replace'))
        info['runs'].append(name);return p.stdout
    def match(name,got,original,extra=False):
        ref=files(ROOT/original)
        if extra:check(all(h(get(got/k))==d for k,d in ref.items()),'difference '+name)
        else:check(files(got)==ref,'difference '+name)
        info['compared'][name]=len(ref)
    def group(label,script,args,expected):
        d=out/label;run(label,script,*args,d);match(label,d,expected);return d
    # First, read the physical 28–31 inputs for all layouts and preserve both rounding controls.
    with zipfile.ZipFile(old/'inputs/LanternInputs-20261227T193738Z-21105ae574e3ef96.zip') as z:
        stream=z.read('payload/inputs.dat')
    check(h(stream)=='28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167','stored words')
    save(out/'inputs.dat',stream)
    get(old/'audit/stored_gaps.py','81193def5130ca9b6c04f28ecb8e7d1c02d0d0a867c779a079bdc493e88ab377')
    get(old/'audit/rounding.py','8dfd3b371d555de30cd41bf4816714b1d8ffe64b84392f191f8e46bf5b02bbf1')
    tests=out/'fresh-rc2/replay/results';tests.mkdir(parents=True,mode=0o700)
    save(tests/'tests.json',get(pre/'results/tests.json'))
    for name,sc,args in [('stored-gaps','stored_gaps.py',[out/'inputs.dat']),('double-rounding','rounding.py',[])]:
        r=run(name,old/'audit'/sc,*args);save(out/(name+'.json'),r)
        check(r==get(old/'reports'/(name+'.json')),name);info['compared'][name]=1
    raw=group('from-bf16','recheck/from_inputs.py',[old],'recheck/regenerated')
    centers=group('centers','study/center_audit.py',[old],'checks/centers-b')
    group('challenge','challenge/release/mass.py',[old],'challenge/release/source-only')
    if static_data:
        group('emitted','study/emission.py',[old,static_data],'static/check-a')
        group('integer-check','challenge/release/check_static.py',[old,static_data],'challenge/release/static')
        info['historical_image']='PASS / both pinned static data checks. No native execution or custody claim.'
    route=out/'acquisition'
    run('acquisition','route-study/acquisition.py',old,route)
    save(route/'crosscheck.json',run('scope-crosscheck','route-study/crosscheck.cjs',old,route))
    match('acquisition',route,'route-study/expected')
    group('legacy180','addendum/compare.py',[old,b],'addendum/expected')
    group('unit','build5-math/check.py',[b],'build5-math/expected')
    group('norm','norm-review/norm.py',[b],'norm-review/expected')
    modeled=group('model','model/run.py',[old,b],'model/expected')
    group('placement','permutation-check/placement.py',[old,b],'permutation-check/expected')
    group('spacing','discrete-check/check.py',[modeled],'discrete-check/expected')
    group('positive','normalized/propose.py',[old,modeled],'normalized/expected')
    nearest=group('nearest','normalized/precision.py',[old,modeled],'normalized/nearest')
    for n in ('profiles-1093.json','proposal-1093.jsonl'):check(get(raw/n)==get(nearest/n),'two routes to normalized plan')
    info['compared']['normalized-crosscheck']=2
    group('historical-join','recheck/reconcile.py',[old,centers,raw],'recheck/expected')
    archive=out/'archives'
    run('local-zip64','zip-study/run.py',old,archive)
    match('archives',archive,'zip-study/evidence',True)
    for d in ('frozen-compare','zip-local.1-compare'):
        match(d,archive/d,old/'original-scores')
    group('link-comparison','link-check/cross.cjs',[old,modeled],'link-check/expected')
    group('normalized-frozen','normalized/verify.cjs',[old,raw],'normalized/frozen')
    finish()

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('destination',type=Path,help='New, absent directory outside the package')
    cli.add_argument('--inputs-only',action='store_true',help='Inventories and pins only. No scientific replay.')
    cli.add_argument('--static-zip',type=Path,help='Optional isolated static evidence ZIP, read only as data')
    execute(cli.parse_args())
