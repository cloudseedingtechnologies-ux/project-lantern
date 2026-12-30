"""Independent truth records for the second draw."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from truth210 import *
def pairs(out,draw):
    require((out/'POSTRAW').read_bytes()==(root/'evidence'/('POSTRAW'+str(draw))).read_bytes(),'capture not committed')
    for s in (out/'POSTRAW').read_text().splitlines():
        h,n=s.split('  ',1);require(sha((out/n).read_bytes())==h,'postraw')
    with (out/'input.jsonl').open()as f,(out/'split.jsonl').open()as g:
        for x,y in zip(f,g,strict=True):
            key,token,family,label,t,r,shared=json.loads(x)
            k,split,wide=json.loads(y)
            d,n=reader._bins(t,r)
            require(key==k==sha(canonical(t,r)) and token==sha(code([abs(t),d,n])),'binding')
            yield key,token,family,label,t,r,shared,d,n,split,wide
def grade3(out):
    pins("ZOOMLOCK");pins("DRAW3")
    with (out/"base.jsonl").open()as b:baselines=dict(map(json.loads,b))
    checkfreeze();pins('POSTLOCK');pins('DRAW2')
    reader._exp_bounds=lru_cache(None)(reader._exp_bounds.__wrapped__)
    with (out/'truth.jsonl').open('xb')as dst:
        for i,(key,token,family,label,t,r,shared,d,n,split,wide) in enumerate(pairs(out,5)):
            w,y,prec=full.solve(r,t);proof={}
            for z in sorted({split[0],wide[0],baselines[key][0],pack(w)}):
                wr,yr,g,k,f=reader.check(t,r,unpack(z))
                require(w==wr and y==yr and (z!=pack(w)or g==y) and (not g or y),'two oracles')
                proof[z]=[int(g),k,f]
            dst.write(code([key,pack(w),int(y),prec,proof])+b'\n')
            if i%400==0:print('oracle',i,flush=True)
    print('PASS',i+1,'independent nearest and feasibility')
if __name__=='__main__':grade3(Path(sys.argv[1]))
