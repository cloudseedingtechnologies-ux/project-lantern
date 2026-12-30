"""Private offline verification. Invoke only after checking the outer ZIP checksum.
python3 -IBS verify_offline.py ../new-private-directory
The output directory must not exist and must be outside the extracted evidence tree.
"""
from pathlib import Path,PurePosixPath
import hashlib,sys,os,json,zipfile,stat,subprocess,platform,shutil
HERE=Path(__file__).resolve().parent
NAME='Lantern-Evidence-Auditor-v1.3.0-rc2-preflight.1'
KIT='d9c810b2a6c77dc72b07253abcdba6cbeb74d2b7903c4afda1e9787dacc65095'
ENGINE='237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47'
OLD_RECEIPT='87d233cfaabab7f31ad1d92b5f138a29bce9dfa01a6c93021973680e88423ee8'
RC1='bbfe4b110d8dafa657c6ab46c45e5fc9b75b53693a0380f530ba796f8fbde279'
GRID='1d9129571c160baef30e689b7ea9944ced40ca363664f4cc1650e2de78fdea0a'
STREAM='28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167'
H=lambda b:hashlib.sha256(b).hexdigest()
def need(t,msg):
    if not t:raise ValueError(msg)
def safe(s):
    return '\\' not in s and ':' not in s and s==PurePosixPath(s).as_posix() and all(q not in ('','.','..') for q in s.split('/'))
def inventory(root,expected=None,count=None):
    m=(root/'SHA256SUMS').read_bytes()
    if expected:need(H(m)==expected,'manifest '+str(root))
    paths=set()
    for l in m.decode('utf8').splitlines():
        h,k=l.split('  ',1)
        need(safe(k) and k not in paths,'manifest entry')
        v=root/k
        need(v.is_file() and not v.is_symlink() and H(v.read_bytes())==h,'digest '+k)
        paths.add(k)
    names=set()
    for p in root.rglob('*'):
        need(not p.is_symlink(),'link '+str(p))
        if not p.is_dir():names.add(p.relative_to(root).as_posix())
    need(names==paths|{'SHA256SUMS'},'closed tree '+str(root))
    if count is not None:need(len(paths)==count,'inventory count')
    return len(paths)
def put(p,b):
    p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,'readback '+str(p))
def copy_tree(src,dst):
    dst.mkdir(mode=0o700)
    for p in sorted(src.rglob('*')):
        if p.is_file():put(dst/p.relative_to(src),p.read_bytes())
def equal(src,dst):
    def paths(d):return sorted(p.relative_to(d) for p in d.rglob('*') if p.is_file())
    files=paths(src);need(files==paths(dst),'names '+str(dst))
    for p in files:need((src/p).read_bytes()==(dst/p).read_bytes(),'bytes '+str(p))
    return len(files)
def checkout(out):
    d=HERE/'preserved-reconstruction'
    inventory(d,count=4)
    p=d/(NAME+'.zip')
    need(p.stat().st_size==3209608 and H(p.read_bytes())==KIT,'archive pin')
    need((d/(p.name+'.sha256')).read_bytes()==(KIT+'  '+p.name+'\n').encode(),'archive checksum')
    need(H((d/'RECEIPT.json').read_bytes())==OLD_RECEIPT,'historic receipt')
    with zipfile.ZipFile(p) as z:
        need(len(z.namelist())==len(set(z.namelist()))==39 and z.testzip() is None,'preflight members')
        for i in z.infolist():
            need(i.filename.startswith(NAME+'/') and safe(i.filename) and stat.S_ISREG(i.external_attr>>16),'member')
            put(out/i.filename,z.read(i))
    root=out/NAME
    inventory(root,'7633783fab4d26cb2f59cc51ec876121146c3a884921e3a7b8984bf4960a8ddf',38)
    inventory(root/'checkpoints/rc2-preflight-000001','b457a6c6bbfb5cf3971e62b5f779e6a04dd2f1185aa058a149b3c8e5b0e855ec',6)
    need(H((root/'receiver.cjs').read_bytes())==ENGINE and H((root/'RECEIPT.json').read_bytes())==OLD_RECEIPT,'historical pins')
    return root
def main(work):
    os.umask(0o077);work=work.resolve()
    need(work!=HERE and HERE not in work.parents,'place the new directory outside the evidence')
    n=inventory(HERE)
    inventory(HERE/'pinned-intake','1d61fd94fb3fc402eda0211d86bd8b33b6cbc605b0a734dfea727867e300c7d7',19)
    work.mkdir(mode=0o700)
    logs=work/'run-log';logs.mkdir(mode=0o700)
    py=[sys.executable,'-IBS'];node=shutil.which('node')
    need(node,'requires Node.js')
    js=[node,'--v8-pool-size=1']
    env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',CUDA_VISIBLE_DEVICES='-1',UV_THREADPOOL_SIZE='1')
    for var in ['NODE_OPTIONS','NODE_PATH','NODE_COMPILE_CACHE','NODE_V8_COVERAGE']:env.pop(var,None)
    trials=[]
    def run(label,args,target=None,cwd=work,negative=None):
        print('Checking',label,flush=True)
        c=subprocess.run(list(map(str,args)),cwd=cwd,capture_output=True,env=env)
        put(logs/(label+'.stdout'),c.stdout)
        if c.stderr:put(logs/(label+'.stderr'),c.stderr)
        if negative is not None:
            need(c.returncode!=0 and negative in c.stderr+c.stdout,'expected control '+label)
        else:
            need(c.returncode==0,label+' failed, see run-log')
        if target:
            need(c.stdout==(HERE/target).read_bytes(),'report mismatch '+target)
        trials.append(dict(label=label,exit=c.returncode,expected_rejection=negative is not None,verified_report=target))
        return c.stdout
    def sub(label,script,*args,target=None):
        return run(label,py+[HERE/script,*args],target)
    froot=work/'fresh-rc2';froot.mkdir(mode=0o700)
    inner=checkout(froot)
    copy_tree(HERE/'inputs',work/'inputs')
    copy_tree(HERE/'pinned-intake',work/'pinned-intake')
    (work/'reports').mkdir(mode=0o700)
    inp=work/'inputs';grid=next(inp.glob('LanternInputs-*.zip'));rc1=next(inp.glob('*-rc1.zip'))
    for path,h in [(grid,GRID),(rc1,RC1)]:need(H(path.read_bytes())==h and Path(str(path)+'.sha256').read_bytes()==(h+'  '+path.name+'\n').encode(),'ZIP and sidecar '+path.name)
    # Independent gap calculation from stored words precedes loading any producer report.
    with zipfile.ZipFile(grid) as z:
        b=z.read('payload/inputs.dat');need(H(b)==STREAM,'input stream pin');put(work/'initial.dat',b)
    gaps=sub('stored-gaps','audit/stored_gaps.py','initial.dat',target='reports/stored-gaps.json')
    put(work/'reports/stored-gaps.json',gaps)
    sub('input-pins-and-archives','audit/inputs.py','inputs','verified',target='reports/inputs.json')
    need((work/'initial.dat').read_bytes()==(work/'verified/grid/payload/inputs.dat').read_bytes(),'stream reread')
    sub('zip-local-sizes','audit/zip_headers.py',target='reports/zip64.json')
    sub('example','audit/check_example.py',target='reports/example.json')
    run('reject-unrelated-build',py+[HERE/'audit/pin_guard.py','build4',rc1],negative=b'"status": "FAIL"')
    run('reject-unrelated-addendum',py+[HERE/'audit/pin_guard.py','addendum',rc1],negative=b'"status": "FAIL"')
    sub('guard-rc1','audit/pin_guard.py','rc1',rc1)
    sub('guard-413','audit/pin_guard.py','carbon413-header',next(inp.glob('413*.hpp')))
    engine=js+[inner/'receiver.cjs']
    run('sample28',js+[inner/'sample28.cjs'],'pinned-intake/examples.json')
    run('selftest',engine+['selftest','fresh-rc2/replay'],'reports/rc2-selftest.json')
    replay=froot/'replay'
    inventory(replay,'e513af655b7597c030a693a53764e3729d30e46fb4bb10ff498c2503d724d748',13)
    for p in replay.rglob('*'):
        if p.is_file() and p!=replay/'SHA256SUMS':need(p.read_bytes()==(inner/p.relative_to(replay)).read_bytes(),'regenerated '+str(p))
    sub('double-rounding','audit/rounding.py',target='reports/double-rounding.json')
    run('reverse-synthetic',engine+['stress'],'reports/rc2-stress.json')
    put(work/'reports/rc2-watch.json',run('watchlist',engine+['watch'],'reports/rc2-watch.json'))
    run('documented-local-zip64-rejection',engine+['sources','inputs'],negative=b'Error: ZIP local sizes')
    old=work/'verified/rc1'
    inventory(old,'068e2da0a859c6e757ead81353b30f03ac2262741dd28c82ae059dd4d8a3f56a',77)
    run('rc1-readonly',py+['replay.py'],'reports/rc1-replay.txt',cwd=old)
    run('compare-baseline',engine+['compare','inputs','original-scores'],'reports/frozen-compare.json')
    sub('identity-reconciliation','audit/key_join.py','reconciled')
    sub('direct-readback','audit/raw_recheck.py','raw-evidence')
    sub('weight-review','audit/weight_review.py',target='reports/weight-review.json')
    sub('route-holds','audit/routes.py','route-study')
    (work/'legacy-study').mkdir(mode=0o700)
    sub('lantern45','legacy-study/transcripts.py','legacy-study/evidence')
    totals={k:equal(HERE/k,work/k) for k in ['original-scores','reconciled','raw-evidence','route-study','legacy-study/evidence','inputs','pinned-intake']}
    inventory(inner,'7633783fab4d26cb2f59cc51ec876121146c3a884921e3a7b8984bf4960a8ddf',38)
    inventory(old,'068e2da0a859c6e757ead81353b30f03ac2262741dd28c82ae059dd4d8a3f56a',77)
    need(n==inventory(HERE),'sealed source change')
    r={'verified':'PASS','python':platform.python_version(),'node':subprocess.check_output(js+['-v'],env=env).decode().strip(),'pinned_files':n,'exact_tree_comparisons':totals,'checks':trials,'archive':KIT,'receiver':ENGINE,'historical_receipt':OLD_RECEIPT,'candidate_records':0,'V72':'HOLD','#426':'PAUSED','execution':'CPU readback only, no candidate or native capture, expected ZIP64 limitation documented'}
    put(work/'REPLAY-RECEIPT.json',(json.dumps(r,indent=2)+'\n').encode())
    print('PASS. Verified recovery, exact archived replay, separate route controls and Lantern45 baseline. V72 HOLD.')
    print('Receipt',work/'REPLAY-RECEIPT.json')
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: python3 -IBS verify_offline.py NEW_PRIVATE_DIRECTORY')
    main(Path(sys.argv[1]))
