"""Read-only quick checks. With an absent output path, regenerate the complete study."""
import sys,subprocess,platform,concurrent.futures,io
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import capture
from raw_trial import frozen,pins,sha,guard,csv,lzma,json,engines
def execute(*args):
    b=subprocess.run([sys.executable,'-IBS',*map(str,args)],cwd=root,check=True,stdout=subprocess.PIPE)
    return b.stdout
def get(name):
    if name in ('decisions.csv','results.csv'):return (root/('Lantern_v2_9_'+name.capitalize())).read_bytes()
    if name in ('raw.jsonl','inputs.jsonl','prior.csv'):return lzma.decompress((root/'evidence'/(name+'.xz')).read_bytes())
    return (root/'evidence'/name).read_bytes()
def match(d,name):
    guard((d/name).read_bytes()==get(name),name)
    print('verified',name,flush=True,file=sys.stderr)
def main():
    guard(len(sys.argv) in (1,2),'arguments')
    frozen();engines()
    for name in ['PANEL','BEFORE_SEED','CAPTURE','DRAW']:pins(name)
    for line in get('RAW').decode().splitlines():
        sig,name=line.split('  ')
        guard(sha(get(name))==sig,name)
    exe=execute('review/selftest.py').decode().splitlines()
    sec=execute('-c',"import sys,runpy;sys.path.insert(0,'.');runpy.run_module('second.selftest',run_name='__main__')").decode().splitlines()
    guard(execute('post/midpoint.py')==get('midpoint.json'),'separate controls')
    def tab(name):return list(csv.DictReader(io.StringIO(get(name).decode())))
    r,old=tab('decisions.csv'),tab('prior.csv')
    a,b=set(t['key']for t in r),set(t['key']for t in old)
    guard(len(a)==len(r)==2400 and len(b)==len(old)==10034 and not (a&b),'disjointness')
    for rows,key in [(r,'shift'),(old,'decision')]:
        guard(all(t[key]==('YES' if int(t['feasible'])else 'NO')for t in rows),'classification')
    for t,ref in zip(r,get('raw.jsonl').splitlines(),strict=True):
        k,d=json.loads(ref);guard(t['key']==k and t['nearest']==d['shift'][0] and d['shift'][1]==t['shift'],'tie')
        guard(t['shift_sign']==t['shift_true_sign'] and all(int(t[x+'_error'])==0 for x in ('atlas','prefix','low','low_shift','wide','shift')),'judgement')
    manifest=['RAW','inputs.jsonl','raw.jsonl','decisions.csv','results.csv','stats.json','prior.csv']
    full=len(sys.argv)>1
    if full:
        dst=Path(sys.argv[1]).resolve();dst.mkdir()
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            oldjob=pool.submit(execute,'regression.py',dst/'prior.csv')
            execute('capture.py',dst)
            for name in manifest[:3]:match(dst,name)
            oldjob.result();match(dst,'prior.csv')
            execute('score.py',dst)
            for name in manifest[3:6]:match(dst,name)
    print(json.dumps(dict(python=platform.python_version(),status='PASS',scope='synthetic seven bins',tolerance='1/10',tests=exe+sec,
         prior=10034,fresh=2400,post=10,byte_replay={k:sha(get(k)) for k in manifest} if full else {},native=False),indent=2,sort_keys=True))
if __name__=='__main__':main()
