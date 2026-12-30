from pathlib import Path
import os,sys,runpy
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/'demand6')]
import sealpin as lock,inputs
def main(dest):
    seed=bytes.fromhex(lock.check())
    cases=runpy.run_path(str(R/'strand_panel/generate.py'))['cases']
    x=list(cases(seed))
    inputs.need(len(x)==48 and x==list(cases(seed)) and all(len(q)==32 for n,f,b,q in x),'rebuild')
    inputs.write(dest,[(dict(scope='new',name=n,family=f,queries=q,raw=inputs.sha(b)),b)for n,f,b,q in x])
if __name__=='__main__':
    os.umask(0o077)
    main(Path(sys.argv[1]))
