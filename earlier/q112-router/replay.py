"""Offline receiver and optional full compilation, only in private temporary directories."""
from pathlib import Path
import json,argparse,sys,tempfile,subprocess,platform,gzip
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from cases import freeze,wire,execute,sha,need
from variants import sources,compile_at
from reference import classify,check_controls
import width_check,extra,mass,trace
SHORT=['01_plain','02_null_key','03_bounded','04_pair','06_edge','07_edge','11_bf16','16_wrapped']
def verify_files():
    lines=[s.split(maxsplit=1) for s in (ROOT/'SHA256SUMS').read_text().splitlines()]
    need(len(lines)==len(set(name for _,name in lines)),'manifest duplicates')
    actual={str(p.relative_to(ROOT)) for p in ROOT.rglob('*') if p.is_file() and p!=ROOT/'SHA256SUMS' and '__pycache__' not in p.parts}
    need(actual=={name for _,name in lines},'unexpected file inventory')
    for h,n in lines:
        p=ROOT/n
        need(p.resolve().is_relative_to(ROOT) and not p.is_symlink() and sha(p.read_bytes())==h,'bad file '+n)
    print('Verified manifest entries',len(lines),flush=True)
def compare(src,dst):
    need(src.read_bytes()==dst.read_bytes(),f'mismatch: {src} vs {dst}')
def offline(td):
    obs=ROOT/'observed'
    jobs=freeze()
    need(json.loads((ROOT/'matrix.json').read_bytes())==jobs,'matrix')
    need(gzip.decompress((ROOT/'04_pair.bin.gz').read_bytes())==wire(jobs['04_pair']),'wire fixture')
    for name in ('original','wide','guard','divider','original0'):
        paths=obs/name
        files=set(k.stem for k in paths.glob('*.bin'))
        need(files==set(SHORT if name=='original0' else jobs),'incomplete captures')
        if name=='original0':
            for tag in SHORT:compare(paths/(tag+'.bin'),obs/'original'/(tag+'.bin'))
        else:
            d=sources(td/('review_'+name),name)
            if name!='original':compare(d/(name+'.diff'),ROOT/'changes'/(name+'.diff'))
            pins=json.loads((obs/(name+'.json')).read_bytes())['inputs_and_driver']
            for f in d.iterdir():
                if f.suffix in ('.hpp','.cpp'):need(pins[f.name]==sha(f.read_bytes()),'build inputs')
    check_controls()
    summary,rows=classify(obs,td/'new')
    for file in ('summary.json','decisions.csv','bounds.json'):compare(td/'new'/file,ROOT/'results'/file)
    for name in ('original','wide'):
        path=ROOT/'extra'/name
        need(extra.report(path)==json.loads((path/'extra.json').read_bytes()),'extension')
    need(mass.check(ROOT)==json.loads((ROOT/'results/mass.json').read_bytes()),'sum of weights')
    compare(obs/'upstream_selftest.json',obs/'wide_selftest.json')
    ind=ROOT/'independent'
    compare(ind/'threshold.O0.log',ind/'threshold.O3.log')
    checks=subprocess.check_output([sys.executable,'-IBS',str(ind/'oracle.py'),str(ind/'threshold.O3.log')])
    need(checks==(ind/'threshold.exact.txt').read_bytes(),'second API record')
    print('OFFLINE MATCH • counts are classified delivered or withheld heads')
    print(json.dumps(summary,indent=2))
    print('A match deliberately reproduces rejected scientific claims on the original build.')
def run(mode):
    verify_files()
    with tempfile.TemporaryDirectory(prefix='lantern_check_') as temp:
        td=Path(temp)
        offline(td)
        if mode=='offline':return
        jobs=freeze()
        if mode=='quick':
            folder=sources(td/'quick','original')
            exe=compile_at(folder,'0')
            execute(exe,{k:jobs[k] for k in ['01_plain','02_null_key','04_pair']},td/'quickrows')
            for p in (td/'quickrows').glob('*.bin'):compare(p,ROOT/'observed/original'/p.name)
            print('Public CLI quick check matched. 01 is correct, 02 and 04 are wrong.')
            return
        if mode=='trace':
            need(trace.main()==json.loads((ROOT/'observed/trace.json').read_bytes()),'trace mismatch')
            print('Trace matched all nine submissions.')
            return
        if mode=='width':
            need(width_check.run()==json.loads((ROOT/'observed/width.json').read_bytes()),'wide math')
            print('Width checks matched.')
            return
        if mode=='full':
            for name in ['original','original0','wide','guard','divider']:
                folder=sources(td/name,'original' if name=='original0' else name)
                exe=compile_at(folder,'0' if name=='original0' else '3',False)
                if name in ('original','wide'):
                    log=subprocess.check_output([str(exe),'--selftest'])
                    need(log==(ROOT/'observed/upstream_selftest.json').read_bytes(),'upstream selftest')
                    path=td/(name+'_extra')
                    extra.test(exe,path)
                    for p in path.glob('*.bin'):compare(p,ROOT/'extra'/name/p.name)
                captured=td/(name+'_captures')
                execute(exe,jobs if name!='original0' else {k:jobs[k] for k in SHORT},captured)
                for p in captured.glob('*.bin'):compare(p,ROOT/'observed'/name/p.name)
            need(width_check.run()==json.loads((ROOT/'observed/width.json').read_bytes()),'wide math')
            need(trace.main()==json.loads((ROOT/'observed/trace.json').read_bytes()),'trace mismatch')
            print('Full replay matched.')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',nargs='?',default='offline',choices=['offline','quick','full','trace','width'])
    run(ap.parse_args().mode)
