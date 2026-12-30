"""One decision per arm. Join first and second challenge caches only on replay.
For a full release replay generate everything, including A, B, the archive and post cases.
"""
import json,sys,os,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import trial2 as s
import trial as base
from intake import need,sha,save
import geometry,wide

def flat(x):
    return (((x[0]<<1600)+x[1])<<1600)+x[2]
def report(q):
    return base.encode(q[:4]+(flat(q[4]),flat(q[5]))+q[6:])
def generate(which):
    if which=="second":
        yield from s.generator(bytes.fromhex((ROOT/"SEED2").read_text()))
    else:
        need(which=="third","panel")
        path=ROOT/"challenge3/blind.py"
        spec=importlib.util.spec_from_file_location("locked_third",path)
        mod=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=mod
        spec.loader.exec_module(mod)
        seed=bytes.fromhex((ROOT/"SEED3").read_text())
        need(len(seed)==32,"seed")
        yield from mod.cases(seed)
def run(src,which,dest,old=None):
    for file in ("LOCK","DRAW","LOCK2","DRAW2"):
        base.pin(ROOT/file)
    if which=="third":
        need(old is None,"challenge must be fresh")
        for file in ("LOCK3","DRAW3","challenge3/SHA256SUMS"):
            base.pin(ROOT/file)
    if which=="second":
        base.pin(ROOT/"challenge2/SHA256SUMS")
    rom=(HERE/"wide.bin").read_bytes()
    previous=(HERE/"limbs.bin").read_bytes()
    need(rom==wide.provision() and previous==s.limbs.provision(),"images")
    state=base.bind(src)
    dest.mkdir(mode=0o700)
    if old is None:
        jobs=generate(which) if which in ("second","third") else base.panel(which,src,state)
    else:
        base.pin(old/"RAW")
        r=(old/"raw.jsonl").open('rb')
        f=(old/"inputs.jsonl").open('rb')
        jobs=(q[1:5] for q in map(json.loads,f))
    cnt=0
    with (dest/"inputs.jsonl").open("xb") as inputs,(dest/"raw.jsonl").open("xb") as out:
        for family,i,t,rows in jobs:
            b=base.stream.build(rows)
            k=base.key(t,rows)
            inputs.write(base.js([k,family,i,t,rows,base.oriented(t,b)])+b"\n")
            if old is None:
                res=base.run_one(b,t,state)
                res.update(s.duo(b,t,previous))
                res["polar"]=s.report(geometry.decide(b,t,previous))
            else:
                key,res=json.loads(next(r))
                need(key==k and "wide" not in res,"cache")
            res["wide"]=report(wide.decide(b,t,rom))
            out.write(base.js([k,res])+b"\n")
            cnt+=1
        for fz in (inputs,out):
            fz.flush()
            os.fsync(fz.fileno())
    if old:
        need(next(r,None) is None,"raw count")
        r.close()
        f.close()
        need((old/"inputs.jsonl").read_bytes()==(dest/"inputs.jsonl").read_bytes(),"record integrity")
    save(dest/"RAW","".join(sha((dest/f).read_bytes())+"  "+f+"\n" for f in ("inputs.jsonl","raw.jsonl")).encode())
    base.pin(dest/"RAW")
    print(which,cnt,sha((dest/"RAW").read_bytes()))

if __name__=="__main__":
    os.umask(0o077)
    run(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]).resolve(),
        Path(sys.argv[4]).resolve() if len(sys.argv)>4 else None)
