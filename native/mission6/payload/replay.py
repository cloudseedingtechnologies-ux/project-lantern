"""Offline, standard-library-only replay on CPython 3.12. No notebook or CUDA execution."""
from pathlib import Path
import sys,hashlib,subprocess,zipfile,tempfile
root=Path(__file__).resolve().parent
p=root/'inputs'
def check(ok,w):
    if not ok:raise ValueError(w)
def pin(f,d):
    check(hashlib.sha256(f.read_bytes()).hexdigest()==d,f.name)
def parent(f,d):
    m=f/'SHA256SUMS'
    pin(m,d)
    lookup={a[1]:a[0]for a in (line.split(None,1) for line in m.read_text().splitlines())}
    for x in f.rglob('*'):
        if x.is_file() and x!=m:pin(x,lookup[x.relative_to(f).as_posix()])
def call(name,*args):
    return subprocess.run([sys.executable,'-IBS',root/name,*args],check=True,stdout=subprocess.PIPE).stdout
def compare(b,f):
    check(b==(root/f).read_bytes(),f)
    print('PASS',f,flush=True)
def main():
    check(sys.argv[1:] in ([],['--cpu504']),'expected no arguments or --cpu504')
    a=p/'a25'
    s=p/'a26'
    parent(a,'f87c35723a5ec8c624c251ff091156f5cb9438fc81a7f0eda9015786a73350ba')
    parent(s,'7cd86287d0da252d4e1d209b4aa975aaf0ce325a224845c61ababce4ab2dcd38')
    z=p/'Lantern_V72_12_BreakDenseGQA_SuperTree_ParSel_2026-12-28.zip'
    pin(z,'7a123193f27a36b421488872051d13c72f4ab5f02b85d7bfc71b14944259078f')
    pin(z.with_suffix('.zip.sha256'),'37c41a29b0ac588c868c594e75d8e772491bb5d7bc5629b66db221725501cb01')
    with tempfile.TemporaryDirectory() as t:
        c=Path(t)/'cobalt'
        with zipfile.ZipFile(z) as bundle:
            ns=bundle.namelist()
            check(len(set(ns))==len(ns)==76 and bundle.testzip() is None,'members')
            check(all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in ns),'member name')
            bundle.extractall(c)
        ledger=Path(t)/'positive.csv'
        compare(call('audit.py',c,p/'mission.ipynb',a,ledger),'audit.json')
        compare(ledger.read_bytes(),'positive_ticks.csv')
        compare(call('scalar_compare.py',s,c),'scalar_check.json')
        compare(call('compare_fast.py',a/'ticks',c/'tick131_attack'),'check2.json')
        if '--cpu504' in sys.argv:
            b=call('cpu_replay.py',c,p/'lantern_v72_11_d128_gpu.cu')
            check(b.splitlines()[-2:]==(root/'cpu_replay.txt').read_bytes().splitlines()[-2:],'cpu504 receipt')
            print('PASS normalized CPU receipt')
if __name__=='__main__':main()
