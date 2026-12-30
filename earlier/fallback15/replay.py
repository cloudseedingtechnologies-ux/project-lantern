"""Offline replay for Lantern Desktop Fallback15 Review.1. Standard library only."""
from pathlib import Path
import json,os,sys,subprocess,tempfile
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
from sealed import sha,need,dump
from results import run
from trial import trial
from bank import run_bank

def inventory(root):
    hashes=(root/'SHA256SUMS').read_text('utf-8').splitlines()
    pins={h[66:]:h[:64] for h in hashes if h[64:66]=='  '}
    need(len(pins)==len(hashes) and len(hashes)>0,'package manifest syntax or duplicates')
    for n,pin in pins.items():
        p=root/n
        need(p.resolve().is_relative_to(root) and not p.is_symlink() and p.is_file() and
             sha(p.read_bytes())==pin,'manifest '+n)
    return len(pins)

def python(*args,ok=0,cwd=ROOT):
    r=subprocess.run([sys.executable,'-IBS',*args],capture_output=True,cwd=cwd)
    need(r.returncode==ok,'failed '+args[0]+' '+r.stderr.decode()[-800:])
    return r

def main():
    os.umask(0o077)
    os.environ.update(CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    need(len(sys.argv)==1,'usage: python3 -IBS replay.py')
    n=inventory(ROOT)
    with tempfile.TemporaryDirectory(prefix='lantern-f15-review-') as tmp:
        work=Path(tmp)
        report=run(ROOT,work/'results')
        expected=ROOT/'expected'
        for written in (work/'results').iterdir():
            need(written.read_bytes()==(expected/written.name).read_bytes(),'report '+written.name)
        original,=sorted((ROOT/'original').glob('Lantern_V72_3*zip'))
        audit,=sorted((ROOT/'drive').glob('Lantern_V72_4_1*zip'))
        r=python('independent/verify.py',str(original),str(audit))
        need(r.stdout==(ROOT/'independent/receipt.json').read_bytes(),'ancestry review')
        r=python('checks/second/check_budget.py','drive')
        need(r.stdout==(ROOT/'checks/second/budget_receipt.json').read_bytes(),'arithmetic review')
        u=python('-m','unittest','discover','-s','checks/second')
        need(b'Ran 10 tests' in u.stderr and b'OK' in u.stderr,'unit tests')
        for fname,fn in [('bank.json',run_bank),('trial.json',trial)]:
            dump(work/fname,fn(ROOT))
            need((work/fname).read_bytes()==(expected/fname).read_bytes(),'control '+fname)
        empty=work/'empty';empty.mkdir()
        output=work/'absence.json'
        python(str(ROOT/'verify_five.py'),str(empty),str(output),ok=3,cwd=work)
        raw=output.read_bytes()
        absent=json.loads(raw)
        need(absent['state']=='HOLD' and len(absent['inputs_with_issues'])==5 and absent['rows']==[],'missing capture behavior')
        python(str(ROOT/'verify_five.py'),str(empty),str(output),ok=1,cwd=work)
        need(raw==output.read_bytes(),'receipt preservation')
    print(json.dumps(dict(evidence_replay='PASS',manifest_files=n,matching_replay_fallbacks=15,
        CPU_fast_per_device=15,refinement_attempts_per_device=0,refusals_per_device=0,
        archived_replay_words_checked_per_device=report['all_fallback_delivery_words_checked_per_device'],
        historical_returns_observed=0,independent_attention='HOLD_MISSING_FIVE_INPUTS',
        bank_controls=21,full_geometry_synthetic_heads=15,budget_unittests=10,real_V72='HOLD'),sort_keys=True))

if __name__=='__main__':main()
