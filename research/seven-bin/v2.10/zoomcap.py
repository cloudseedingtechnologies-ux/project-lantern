import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from postcapture import *
import postcapture,zoom210,fresh
def zoom(bank,t,image):
    prior=postcapture.sp
    try:
        postcapture.sp=zoom210.route(t)
        return raw(bank,t,image)
    finally:postcapture.sp=prior
def make(out,draw):
    checkfreeze()
    for f in ['PRIMARY','POSTLOCK','DRAW2','ZOOMLOCK','DRAW3']:pins(f)
    seed=bytes.fromhex((root/('SEED' if draw==1 else 'SEED'+str(draw))).read_text().strip())
    images=roms();seen=set();prev=oldids()
    for directory in ['run1','confirm'][:draw-1]:
        with (out.parent/directory/'input.jsonl').open()as f:prev.update(json.loads(l)[0] for l in f)
    with (out/'input.jsonl').open('xb')as x,(out/'split.jsonl').open('xb')as y,(out/'base.jsonl').open('xb')as z:
        for fam,label,t,r in fresh.cases(seed):
            key=sha(canonical(t,r));bank,d,n=data(r,t)
            require(key not in seen,'duplicate')
            seen.add(key)
            record=zoom(bank,t,images['wide'])
            x.write(code([key,sha(code([abs(t),d,n])),fam,label,t,r,int(key in prev)])+b'\n')
            y.write(code([key,record,measure('wide',bank,t,images['wide'])])+b'\n')
            z.write(code([key,raw(bank,t,images['wide'])])+b'\n')
    with (out/'POSTRAW').open('x')as f:
        for n in ('input.jsonl','split.jsonl','base.jsonl'):print(sha((out/n).read_bytes()),' '+n,file=f)
    print('draw',draw,'count',len(seen),'overlap',len(seen&prev),flush=True)
if __name__=='__main__':make(Path(sys.argv[1]),int(sys.argv[2]))
