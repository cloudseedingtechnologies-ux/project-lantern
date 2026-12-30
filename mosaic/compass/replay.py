"""Read a pinned input ZIP or a freshly extracted Desktop root. Never alter the input."""
from pathlib import Path
import argparse,concurrent.futures,csv,hashlib,json,subprocess,sys,zipfile
K=Path(__file__).resolve().parent
PIN="9409d6ab5538601ef877e11f03439115c6fb25c37ed91b6f210bf5929724de8e"
MAN="f7d704e7012d30964d9cf932acf9c32a7cdf6be510905c29c5792e13057a3724"
def check(b,s):
    if not b:raise ValueError(str(s))
def same(a,b):
    check(a.read_bytes()==b.read_bytes(),str(a)+' disagrees with '+str(b))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def verify(d):
    files=(d/'SHA256SUMS').read_text().splitlines()
    for l in files:
        h,p=l.split('  ',1)
        check(len(h)==64 and d in (d/p).resolve().parents and sha(d/p)==h,p)
    return len(files)
def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('desktop',type=Path);arg.add_argument('new',type=Path)
    arg.add_argument('--all',action='store_true',help='rerun all comparators, sensitivity, census and 544-direction sweep')
    arg.add_argument('--jobs',type=int,default=1,choices=range(1,5))
    a=arg.parse_args();root=a.desktop.resolve();out=a.new.resolve()
    if (K/'SHA256SUMS').exists():print('Reviewed files',verify(K),flush=True)
    out.mkdir(mode=0o700,exist_ok=False)
    if root.is_file():
        check(sha(root)==PIN,'Desktop archive SHA256')
        with zipfile.ZipFile(root)as z:
            check(len(z.infolist())==1256,'Desktop member count')
            z.extractall(out/'source')
        root=out/'source/Lantern-Desktop-Horizon-v1.3.1'
    check(sha(root/'SHA256SUMS')==MAN and verify(root)==1255,'Desktop files')
    check({str(t.relative_to(root))for t in root.rglob('*')if t.is_file()}==
          {'SHA256SUMS'}|{l.split('  ',1)[1] for l in (root/'SHA256SUMS').read_text().splitlines()},'unlisted source')
    def run(script,*args,log):
        print('Checking',log,flush=True)
        with (out/log).open('xb') as f:
            subprocess.run([sys.executable,'-IBS',str(K/script),*map(str,args)],stdout=f,check=True)
    def compared(d,s):
        for file in (K/s).iterdir():
            if file.is_file() and not file.name.endswith('.gz'):same(file,out/d/file.name)
    def panel(p):
        run('study.py',root,out/p,p,*(() if a.all else ('Compass',)),log=p+'.log')
        if a.all:compared(p,p)
        else:
            same(K/p/'oracle.json',out/p/'oracle.json')
            for name in ('prep','summary'):
                def read(d):
                    data=json.loads((d/p/(name+'.json')).read_bytes())
                    return data['results']['Compass'] if name=='summary' else {k:r['Compass']for k,r in data.items()}
                check(read(out)==read(K),name)
            def records(d):return list(csv.DictReader(open(d/p/'requests.csv')))
            for r,v in zip(records(out),records(K),strict=True):
                check(all(v[k]==w for k,w in r.items()),'row')
    def repair():
        run('mend_test.py',root,out/'repair',log='mend.log')
        compared('repair','repair')
        if a.all:
            run('move_site.py',root,out/'relocated',log='move.log')
            compared('relocated','relocated')
    def proof():
        run('referee.py',root,out/'independent',log='ref.log')
        compared('independent','independent')
        run('rays.py',root,K,log='rays.json');same(out/'rays.json',K/'rays.json')
        run('fold_controls.py',log='controls.json');same(out/'controls.json',K/'review/controls.json')
        if a.all:
            run('sensitivity.py',root,out/'sensitivity.csv',log='sensitivity.log')
            same(out/'sensitivity.csv',K/'sensitivity.csv')
            run('fold_audit.py',root,out/'standalone',log='standalone.log')
            compared('standalone','standalone')
            run('census/audit.py',root,log='census.json');same(out/'census.json',K/'census/summary.json')
    def sweep():
        run('sweep/sweep.py',root,K,out/'sweep','--referee',K/'referee.py','--workers',1,log='sweep.log')
        run('sweep/contrasts.py',root,K/'referee.py',out/'sweep',log='sweep/contrasts.json')
        compared('sweep','sweep/results')
    steps=[lambda:panel('original'),lambda:panel('seeded'),repair,proof]+([sweep] if a.all else [])
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs)as pool:
        futures=[pool.submit(x) for x in steps]
        for fut in futures:fut.result()
    print('PASS',sys.version.split()[0],'all' if a.all else 'core')
if __name__=='__main__':main()
