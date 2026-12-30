"""Check the compact ledgers and replay selected outputs, writing nothing to the source tree."""
from pathlib import Path
from hashlib import sha256
import argparse,json,gzip,lzma,subprocess,os,sys,runpy
HERE=Path(__file__).resolve().parent
def need(ok,detail):
    if not ok:raise ValueError(detail)
def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())
def manifest():
    pins={}
    for line in (HERE/'SHA256SUMS').read_text().splitlines():
        h,k=line.split('  ',1)
        need('/' not in k and k not in pins and k not in ('..','.'),'path')
        p=HERE/k
        need(p.is_file() and not p.is_symlink() and sha256(p.read_bytes()).hexdigest()==h,k)
        pins[k]=h
    return len(pins)
def records():
    counts={}
    for k in ('sweep','spot','paired','early','extra','edge_pairs'):
        x=read(k);want=x['records']
        h=sha256();n=0
        with gzip.open(HERE/(k+'.jsonl.gz'),'rb')as f:
            for line in f:
                json.loads(line)
                h.update(line);n+=1
        need(x['status']=='PASS'and n==want['count'] and h.hexdigest()==want['uncompressed_sha256'],k)
        counts[k]=n
    need(sha256(lzma.decompress((HERE/'raw.jsonl.xz').read_bytes())).hexdigest()==read('exact')['raw_uncompressed_sha256'],'raw')
    return counts
def main():
    os.umask(0o077)
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site and __debug__,'use -IBS')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--extra',type=Path,default=HERE.parent/'edge_more/extra.json')
    m=p.add_mutually_exclusive_group()
    m.add_argument('--full',action='store_true')
    m.add_argument('--manifest-only',action='store_true')
    arg=p.parse_args()
    files=manifest();ledgers=records()
    tests=[] if arg.manifest_only else ['fallback','extra','exact']
    if arg.full:tests+=['paired','spot','early','edge_pairs','sweep']
    outputs={}
    for name in tests:
        entry={'sweep':'physical'}.get(name,name)
        command=[sys.executable,'-IBS',str(HERE/(entry+'.py'))]
        if name in ('extra','edge_pairs'):command+=['--extra',str(arg.extra.resolve())]
        got=subprocess.check_output(command)
        need(got==(HERE/(name+'.json')).read_bytes(),'regeneration '+name)
        outputs[name]=sha256(got).hexdigest()
    if arg.full:
        h=sha256()
        for row in runpy.run_path(str(HERE/'emit.py'))['fixtures']():h.update(row)
        outputs['raw']=h.hexdigest()
        need(outputs['raw']==read('exact')['raw_uncompressed_sha256'],'raw regeneration')
    print(json.dumps(dict(status='PASS',manifest=files,records=ledgers,replayed=outputs),indent=2,sort_keys=True))
if __name__=='__main__':main()
