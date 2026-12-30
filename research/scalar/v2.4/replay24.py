"""Read-only numerical replay, stdlib, CPython 3.12.16. All new outputs use fresh temporary paths."""
import argparse,os,sys,json,subprocess,tempfile,zipfile,lzma
from pathlib import Path
from hashlib import sha256
B=Path(__file__).resolve().parent
def need(x,why):
    if not x:raise RuntimeError(why)
def manifest(s,read):
    names=set()
    for line in s.decode().splitlines():
        h,k=line.split('  ',1)
        need(k not in names and not Path(k).is_absolute() and '..' not in Path(k).parts,k)
        names.add(k)
        need(sha256(read(k)).hexdigest()==h,k)
    return names
def main():
    a=argparse.ArgumentParser()
    a.add_argument('--quick',action='store_true',help='physical audit, finite differences and tick proof only')
    a.add_argument('--cobalt',action='store_true',help='also regenerate the original 4,608-call receipt')
    o=a.parse_args()
    def get(k):return (B/k).read_bytes()
    n=manifest(get('SHA256SUMS'),get)
    manifest(get('translation.lock'),get)
    need(sha256(get('cobalt.zip')).hexdigest()=='af965ed2bf024beb5d4597f2540ffa1d31932747011bb53cd703271be927cc0c','parent')
    with zipfile.ZipFile(B/'cobalt.zip')as z:
        v=manifest(z.read('SHA256SUMS'),z.read)
        need(len(v)==42 and len(z.namelist())==43 and v|{'SHA256SUMS'}==set(z.namelist()),'inner')
    print('PASS',len(n),'manifest entries and 42 Cobalt files',flush=True)
    def run(module,*args):
        return subprocess.check_output([sys.executable,'-IBS',module+'.py',*args],cwd=B,env=dict(os.environ,ASTRA_V22_DIR=str(B/'old')))
    def eq(k,x):
        y=get(k)
        if k.endswith('.xz'):x,y=map(lzma.decompress,(x,y))
        if k.endswith('.json'):x,y=map(json.loads,(x,y))
        need(x==y,k)
        print('PASS',k,flush=True)
    seed=json.loads(get('draw24.json'))['seed']
    eq('independent24.json',run('independent24'))
    eq('difference.json',run('difference',seed))
    eq('desktop_result.json',run('desktop_check'))
    with tempfile.TemporaryDirectory(prefix='lantern24-')as d:
        p=Path(d)
        if not o.quick:
            m=p/'measured'
            run('compare',m)
            run('summary',m)
            for k in ['ledger.csv','builds.csv','controls.json','supplement.bin','proofs.xz','summary.json','join34.csv']:
                eq('measured/'+k,(m/k).read_bytes())
            for f,g in [('translation','translation.csv'),('translated_review','local.csv')]:
                run(f,p/g);eq(g,(p/g).read_bytes())
            eq('packing.json',run('packing'))
        if o.cobalt:
            run('run_v2_3_crosspage',p/'ablation.json')
            need(get('v2_3_crosspage_ablation_and_prospective_receipt.json')==(p/'ablation.json').read_bytes(),'Cobalt')
            print('PASS original Cobalt byte replay')
    print('PASS quick' if o.quick else 'PASS full numerical comparison')
if __name__=='__main__':main()
