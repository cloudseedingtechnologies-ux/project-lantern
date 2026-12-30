"""Offline numerical references. Only runs on a committed complete capture."""
import sys
from pathlib import Path
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture211 import *
from second import reader
from parent.ref import full
reader._exp_bounds=lru_cache(None)(reader._exp_bounds.__wrapped__)
def pairs(out):
    require((base/'evidence/RAW').read_bytes()==(out/'RAW').read_bytes(),'committed rows')
    for row in (out/'RAW').read_text().splitlines():
        h,n=row.split('  ',1)
        require(sha((out/n).read_bytes())==h,'raw')
    with (out/'input.jsonl').open()as f,(out/'raw.jsonl').open()as g:
        for row,line in zip(f,g,strict=True):
            key,h,fam,label,t,r,u,v=json.loads(row)
            k,wide,zoom,new=json.loads(line)
            require(key==k==sha(canonical(t,r)),'binding')
            d,n=reader._bins(t,r);require(sha(code([abs(t),d,n]))==h,'bank')
            yield (key,h,fam,label,t,r,u,v,d,n,wide,zoom,new)
def evaluate(row):
    key,h,fam,label,t,r,u,v,d,n,wide,zoom,new=row
    w,y,pr=full.solve(r,t);proof={}
    for z in sorted({pack(w),wide[0],zoom[0],new[0]}):
        wr,yr,g,k,f=reader.check(t,r,unpack(z))
        require(w==wr and y==yr and (z!=pack(w)or g==y)and(not g or y),'readers')
        proof[z]=[int(g),k,f]
    return code([key,pack(w),int(y),pr,proof])+b'\n'
def oracle(out,jobs):
    from concurrent.futures import ProcessPoolExecutor
    check('DRAW','PRESEED')
    with ProcessPoolExecutor(max_workers=jobs)as ex,(out/'truth.jsonl').open('xb')as f:
        for i,line in enumerate(ex.map(evaluate,pairs(out),chunksize=16),1):
            f.write(line)
            if i%200==0:print(i,flush=True)
    print('independent grades',i,flush=True)
if __name__=='__main__':oracle(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 3)
