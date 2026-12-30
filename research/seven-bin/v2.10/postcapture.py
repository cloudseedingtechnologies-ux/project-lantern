"""Capture a standalone post-study method on a disjoint, newly drawn panel."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture210 import *
import split210 as sp
def raw(bank,t,image):
    main=Log();extra=Log()
    p.divmod=main;sp.divmod=extra
    try:w,v,n,l,h,flip,pick,sq,active=sp.split(bank,t,image)
    finally:del p.divmod,sp.divmod
    require(len(main.events)==64 and len(extra.events)==int(0<abs(t)<=sp.CUT),'count')
    return [pack(w),v,int(n),l,h,flip,pick,int(sq),active,main.record(),extra.record()]
def take(out,seedfile):
    import fresh
    checkfreeze();pins('PRIMARY');pins('POSTLOCK')
    images=roms();seen=set();prev=oldids()
    if seedfile=='SEED2':
        pins('DRAW2')
        with (out.parent/'run1'/'input.jsonl').open()as f:prev.update(json.loads(l)[0] for l in f)
    seed=bytes.fromhex((root/seedfile).read_text().strip())
    with (out/'input.jsonl').open('xb')as x,(out/'split.jsonl').open('xb')as y:
        for fam,label,t,r in fresh.cases(seed):
            key=sha(canonical(t,r));bank,d,n=data(r,t)
            require(key not in seen,'duplicate')
            seen.add(key)
            record=raw(bank,t,images['wide'])
            x.write(code([key,sha(code([abs(t),d,n])),fam,label,t,r,int(key in prev)])+b'\n')
            y.write(code([key,record,measure('wide',bank,t,images['wide'])])+b'\n')
    with (out/'POSTRAW').open('x')as f:
        for n in ('input.jsonl','split.jsonl'):print(sha((out/n).read_bytes()),' '+n,file=f)
    print(seedfile,len(seen),'overlap',len(seen&prev),flush=True)
if __name__=='__main__':take(Path(sys.argv[1]),sys.argv[2])
