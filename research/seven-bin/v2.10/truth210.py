"""Grading only. Requires a committed capture. Does not make policy calls."""
import sys
from pathlib import Path
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture210 import *
from second import reader
from parent.ref import full
def calls(out):
    require((out/'RAW').read_bytes()==(root/'evidence/RAW').read_bytes(),'RAW')
    for s in (out/'RAW').read_text().splitlines():
        h,n=s.split('  ',1)
        require(sha((out/n).read_bytes())==h,'capture')
    with (out/'input.jsonl').open()as f,(out/'raw.jsonl').open()as g:
        for x,y in zip(f,g,strict=True):
            key,token,family,label,t,r,shared=json.loads(x)
            k,obs=json.loads(y)
            d,n=reader._bins(t,r)
            require(key==k==sha(canonical(t,r)) and token==sha(code([abs(t),d,n])) and set(obs)==set(arms),'binding')
            yield key,token,family,label,t,r,shared,d,n,obs
def grade(out):
    checkfreeze()
    reader._exp_bounds=lru_cache(None)(reader._exp_bounds.__wrapped__)
    with (out/'truth.jsonl').open('xb')as dst:
        for i,(key,token,family,label,t,r,shared,d,n,obs) in enumerate(calls(out)):
            w,y,prec=full.solve(r,t);proof={}
            for z in sorted(set(x[0]for x in obs.values())|{pack(w)}):
                wr,yr,g,k,f=reader.check(t,r,unpack(z))
                require(w==wr and y==yr and (z!=pack(w)or g==y) and (not g or y),'two oracles')
                proof[z]=[int(g),k,f]
            dst.write(code([key,pack(w),int(y),prec,proof])+b'\n')
            if i%200==0:print('oracle',i,flush=True)
    print('PASS',i+1,'independent nearest and feasibility')
if __name__=='__main__':grade(Path(sys.argv[1]))
