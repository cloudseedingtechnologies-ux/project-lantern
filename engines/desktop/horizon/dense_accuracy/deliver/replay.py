"""Verify a complete receipt from generated synthetic rows or source ledgers.
No writes. Run the parent archive's source verification before this routine.
"""
from pathlib import Path
import hashlib,sys,json,subprocess,argparse
D=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def need(z,msg):
    if not z:raise ValueError(msg)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--main',type=Path)
    p.add_argument('--angles',type=Path)
    p.add_argument('--history',nargs=3,type=Path)
    p.add_argument('--only',nargs='+')
    args=p.parse_args()
    manifest=(D/'SHA256SUMS').read_bytes()
    pins={k[66:]:k[:64]for k in manifest.decode().splitlines()}
    need(set(pins)=={x.name for x in D.iterdir() if x.is_file() and x.name!='SHA256SUMS'},'coverage')
    for k,v in pins.items():need(sha((D/k).read_bytes())==v,'source '+k)
    jobs={'seams':['seams.py'],'controls':['controls.py'],'wc':['paired_trial.py','controls','Wide'],
        'challenge':['challenge.py'],'pairchallenge':['paired_trial.py','challenge'],
        'switchbacks':['switchbacks.py','--line']}
    if args.main and args.angles:
        pair=[str(args.main),str(args.angles)]
        jobs.update(phase1=['study.py',*pair],pairmain=['paired_trial.py',*pair],linemain=['line.py',*pair])
        if args.history:
            all_paths=[*pair,*map(str,args.history)]
            jobs.update(phase2=['study.py',*all_paths[2:]],wide=['extra.py','Wide',*all_paths],
                        horner=['extra.py','Horner',*all_paths])
    result={}
    for name in (args.only or list(jobs)):
        need(name in jobs,'missing paths or unknown name '+name)
        script,*params=jobs[name]
        proc=subprocess.run([sys.executable,'-IBS',str(D/script),*params],stdout=subprocess.PIPE,check=True)
        need(proc.stdout==(D/(name+'.json')).read_bytes(),'different '+name)
        result[name]=sha(proc.stdout)
    print(json.dumps(dict(inventory=sha(manifest),matched=result),sort_keys=True,indent=2))
if __name__=='__main__':main()
