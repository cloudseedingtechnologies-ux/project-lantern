"""Lantern CrossPage Desktop. Offline integrity checks, isolated full and targeted replays."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import argparse,os,sys,json,hashlib,zipfile,csv,lzma,shutil,tempfile,subprocess,time,platform
from collections import Counter
ROOT=Path(__file__).resolve().parent
def need(x,label):
    if not x:raise ValueError(label)
def sha(data):return hashlib.sha256(data).hexdigest()
def write(p,j):
    with p.open('x',encoding='utf8') as f:
        json.dump(j,f,indent=2,sort_keys=True);f.write('\n')
        f.flush();os.fsync(f.fileno())
def files(root):
    out=set()
    for p in root.rglob('*'):
        need(not p.is_symlink(),('link',p))
        if p.is_dir():continue
        need(p.is_file(),('type',p))
        out.add(p.relative_to(root).as_posix())
    return out
def manifest(home):
    payload=files(home)
    rows=(home/'SHA256SUMS').read_text().splitlines()
    known={r[66:]:r[:64] for r in rows if r[64:66]=='  '}
    need(len(known)==len(rows)==len({s.casefold() for s in known}), 'duplicate or broken manifest')
    need(set(known)==payload-{'SHA256SUMS'},('coverage',sorted(set(known)^payload)[:6]))
    for k,v in known.items():need(sha((home/k).read_bytes())==v,'digest '+k)
    return {'manifest':sha((home/'SHA256SUMS').read_bytes()),'members':len(known)+1,'verified':len(known)}
def ledger_ref(folder):
    src=folder/'ledger.csv.xz'
    return lzma.open(src,'rt',encoding='utf8',newline='') if src.is_file()else (folder/'ledger.csv').open(newline='')
def series(d):
    n=0;by=Counter();outcomes=Counter();seen=set()
    with lzma.open(d/'events.jsonl.xz','rb')as h,ledger_ref(d)as f:
        for row,line in zip(csv.DictReader(f),h,strict=True):
            need(line.endswith(b'\n')and row['proof']==sha(line[:-1]),('hash',d.name,n))
            rec=json.loads(line)
            e=rec.pop('event')
            rec.pop('original',None)
            need(all(row[k]==(''if v is None else str(v))for k,v in rec.items()),('binding',d.name,n))
            need(int(row.get('credits',row.get('new_cost')))==e['credits']<=24576,('charge',d.name,n))
            ver=row.get('verdict',row.get('result',row.get('new')))
            words=row.get('words',row.get('actual'))
            need(ver in ('YES','HOLD','IMPOSSIBLE')and bool(words)==(ver=='YES'),('vote',d.name,n))
            need(ver==e.get('outcome',e.get('status')),('event vote',d.name,n))
            need(words==' '.join('%04x'%v for v in e['words']),('words',d.name,n))
            need(row['proof']not in seen,('repeat',d.name,n))
            seen.add(row['proof']);n+=1;outcomes[ver]+=1
            by[row.get('method',row.get('policy','')+row.get('d',''))]+=1
    need(n and len(set(by.values()))==1,('crossing',d.name))
    return dict(rows=n,methods=len(by),votes=outcomes)
def verify(home):
    info=manifest(home)
    sys.path.insert(0,str(home/'scripts'))
    from registry import CASES
    need(set(CASES)=={p.name for p in (home/'records').iterdir()},'panels')
    info['series']={name:series(home/'records'/name) for name in CASES}
    info['records']=sum(s['rows']for s in info['series'].values())
    info['checkpoints']={}
    last=None
    for p in sorted((home/'continuity').iterdir()):
        need(p.name==f"{len(info['checkpoints'])+1:06d}",'checkpoint sequence')
        lines=(p/'SHA256SUMS').read_bytes()
        r={a[66:]:a[:64] for a in lines.decode().splitlines() if a[64:66]=='  '}
        need(len(r)==len(lines.splitlines())and set(r)==files(p)-{'SHA256SUMS'},'checkpoint coverage')
        for k,h in r.items():need(sha((p/k).read_bytes())==h,'checkpoint hash')
        if last:need(last in (p/'CHECKPOINT.md').read_text(),'checkpoint chain')
        info['checkpoints'][p.name]=last=sha(lines)
    need(bool(last),'checkpoints')
    info['nested']={}
    for p in sorted((home/'input/archives').glob('*.zip')):
        h=sha(p.read_bytes())
        need((p.with_suffix('.zip.sha256')).read_text()==h+'  '+p.name+'\n','supplier checksum')
        with zipfile.ZipFile(p)as z:
            need(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),p.name)
            lines=z.read('SHA256SUMS').decode().splitlines()
            inv={v[66:]:v[:64] for v in lines}
            need(len(inv)==len(lines)and inv=={k:sha(z.read(k))for k in z.namelist()if k!='SHA256SUMS'},p.name)
            info['nested'][p.name]=len(inv)
    need(sum(info['nested'].values())==219,'upstream count')
    return info
def stage(dst):
    if dst is None:work=Path(tempfile.mkdtemp(prefix='lantern-cross-replay-'))
    else:
        work=Path(dst).resolve()
        need(not work.is_relative_to(ROOT),'scratch must be outside the extracted copy')
        work.mkdir(mode=0o700)
    for src in ROOT.iterdir():
        if src.name in ('records','timings','history','continuity','SHA256SUMS','input','output'):continue
        if src.is_dir():shutil.copytree(src,work/src.name)
        elif src.is_file():shutil.copyfile(src,work/src.name)
    shutil.copytree(ROOT/'input/archives',work/'input/archives')
    for sub in ('tmp','work','logs'): (work/sub).mkdir()
    return work
def compare(got,ref):
    data=ref.read_bytes()
    if ref.name.endswith('.csv.xz'):data=lzma.decompress(data)
    buf=got.read_bytes()
    need(buf==data,('byte comparison',str(got),sha(buf),sha(data)))
    return sha(buf)
def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--full',action='store_true',help='rebuild all panels and comparisons, excluding host timing')
    group.add_argument('--only',nargs='+',metavar='JOB',help='e.g. controls prospective twinrepeat')
    group.add_argument('--review',action='store_true',help='independent numerical audits using saved records')
    group.add_argument('--list',action='store_true',help='list available replays')
    parser.add_argument('--jobs',type=int,default=1,choices=range(1,5))
    parser.add_argument('--work',help='new, absent directory outside source tree')
    parser.add_argument('--timing',action='store_true',help='also rerun the serial timing studies after a full rebuild')
    opts=parser.parse_args()
    need(sys.flags.isolated and not sys.flags.optimize and sys.flags.no_site and sys.flags.dont_write_bytecode,'use python3 -IBS')
    need(not opts.timing or opts.full,'--timing needs --full')
    start=time.monotonic()
    info=verify(ROOT)
    from registry import CASES,ORDER,TIMES
    print('Verified',info['verified'],'files,',info['records'],'record-event pairs and',sum(info['nested'].values()),'source hashes.',flush=True)
    if opts.list:print(' '.join(ORDER));return
    if not (opts.only or opts.full or opts.review):return
    jobs=opts.only or ORDER
    need(len(jobs)==len(set(jobs))and set(jobs)<=set(ORDER),'unknown or duplicated jobs')
    work=stage(opts.work)
    print('Private replay',work,flush=True)
    env=dict(os.environ,TMPDIR=str(work/'tmp'),CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    env['PATH']=str(Path(sys.executable).parent)+os.pathsep+env.get('PATH','')
    def run(log,cmd):
        proc=([sys.executable,'-IBS',*cmd]if isinstance(cmd,list)else ['bash',cmd]if cmd.endswith('.sh')else[sys.executable,'-IBS',*cmd.split()])
        with (work/'logs'/(log+'.out')).open('xb')as o,(work/'logs'/(log+'.err')).open('xb')as e:
            r=subprocess.run(proc,cwd=work,stdout=o,stderr=e,env=env)
        need(r.returncode==0,(log,'exit',r.returncode,'see logs'))
    run('unpack','study/intake.py')
    for n in ('astra','old','cobalt'):compare(work/f'input/{n}.json',ROOT/f'input/{n}.json')
    run('check-scalar','study/freeze.py check')
    run('check-planar','lift/evaluate.py check')
    run('check-edges','ridge/cases.py check')
    run('check-claim','scripts/check_claim.py')
    compare(work/'logs/check-claim.out',ROOT/'evidence/claim.json')
    run('check-alias',['scripts/check_pair.py',str(ROOT/'records/ridge')])
    compare(work/'logs/check-alias.out',ROOT/'evidence/pair_readback.txt')
    def rebuild(k):
        t=time.monotonic();d={};audit=False
        if k=='sample':
            run(k,['scripts/sample.py',str(ROOT/'records')])
            d['sample']=compare(work/'logs/sample.out',ROOT/'evidence/sample.txt')
        elif k in ('upstream','controls'):
            run(k,'scripts/upstream.sh'if k=='upstream'else'scripts/controls.py')
            if k=='upstream':d['upstream']=compare(work/'logs/upstream.out',ROOT/'evidence/upstream-replays.txt')
        else:
            ref=ROOT/'records'/k;dest=work/'work'/k
            expect={p.name.removesuffix('.xz')if p.name.endswith('.csv.xz')else p.name:p for p in ref.iterdir()if not p.name.startswith('host.')}
            # The review option still regenerates finite-budget baselines and flex.
            audit=opts.review and len(CASES[k])>1
            if audit:
                dest.mkdir()
                for n,p in expect.items():
                    data=p.read_bytes()
                    if p.name.endswith('.csv.xz'):data=lzma.decompress(data)
                    with (dest/n).open('xb')as h:h.write(data)
            for i,cmd in enumerate(CASES[k]):
                if i==0 and audit:continue
                run(k+'-'+str(i),cmd)
                if i:
                    fn=cmd.split()[-1]
                    d[fn]=compare(work/fn,ROOT/'evidence'/Path(fn).name)
            need(set(expect)=={p.name for p in dest.iterdir()if not p.name.startswith('host.')},(k,'output inventory'))
            for n,p in sorted(expect.items()):d[n]=compare(dest/n,p)
        res=dict(job=k,source='archived'if audit else 'regenerated',matches=d,seconds=round(time.monotonic()-t,3))
        write(work/'logs'/(k+'.json'),res)
        print('PASS',k,len(d),res['seconds'],'s',flush=True)
        return res
    out={};errors={}
    with ThreadPoolExecutor(max_workers=opts.jobs)as pool:
        futs={pool.submit(rebuild,k):k for k in jobs}
        for f in as_completed(futs):
            k=futs[f]
            try:out[k]=f.result()
            except Exception as exc:
                errors[k]=str(exc);print('FAIL',k,str(exc),flush=True)
    tables={}
    if not errors and not opts.only:
        for name,script in [('scalar','study/summarize.py'),('planar','reports/planar.py'),('quartz','reports/quartz_summary.py'),('edges','reports/edges.py')]:
            run(name,script+' work tmp/'+name)
            current=work/'tmp'/name;expected=ROOT/'evidence'/name
            need(files(current)==files(expected),('tables',name))
            for n in files(expected):tables[name+'/'+n]=compare(current/n,expected/n)
        if opts.timing:
            for n,cmd in TIMES.items():run('time-'+n,cmd)
    need(manifest(ROOT)['manifest']==info['manifest'],'source change')
    receipt=dict(suite='full'if opts.full else 'review'if opts.review else 'selection',
        status='FAIL'if errors else'PASS',verified=info,jobs=out,errors=errors,summary_matches=tables,
        timings_regenerated=opts.timing and not errors,parallelism=opts.jobs,python=sys.version,platform=platform.platform(),
        elapsed_sec=round(time.monotonic()-start,3))
    write(work/'verification.json',receipt)
    print(receipt['status'],len(out),'jobs and',len(tables),'tables.',work/'verification.json',flush=True)
    need(not errors,errors)
if __name__=='__main__':main()
