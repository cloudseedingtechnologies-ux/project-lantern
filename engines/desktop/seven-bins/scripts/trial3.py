"""Combined trial. Reuse sealed raw calls only for the three earlier panels.
With no cache all arms execute from immutable sources, including on the second challenge.
"""
from pathlib import Path
import sys,os,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import trial2 as s
import geometry
from trial import pin,bind,need,panel,stream,key,oriented,run_one,save,sha,js

def go(source,which,dest,previous=None):
    pin(ROOT/"LOCK")
    if which=="second":
        need(not previous,"no pre-scored records on challenge")
        pin(ROOT/"LOCK2")
        pin(ROOT/"DRAW2")
        pin(ROOT/"challenge2/SHA256SUMS")
        seed=bytes.fromhex((ROOT/"SEED2").read_text())
        need(len(seed)==32,"seed")
    img=(HERE/"limbs.bin").read_bytes()
    need(img==s.limbs.provision(),"provisioning")
    state=bind(source)
    dest.mkdir(mode=0o700)
    if previous:
        pin(previous/"RAW")
        old=(previous/"raw.jsonl").open("rb")
        raw_inputs=(previous/"inputs.jsonl").open("rb")
        jobs=(v[1:5] for v in map(json.loads,raw_inputs))
    else:
        jobs=s.generator(seed) if which=="second" else panel(which,source,state)
    cnt=0
    with (dest/"inputs.jsonl").open('xb') as inputs,(dest/"raw.jsonl").open('xb') as out:
        for fam,i,t,rows in jobs:
            b=stream.build(rows)
            k=key(t,rows)
            inputs.write(js([k,fam,i,t,rows,oriented(t,b)])+b"\n")
            if previous:
                k0,res=json.loads(next(old))
                need(k==k0 and "polar" not in res,"raw reuse")
            else:
                res=run_one(b,t,state)
                res.update(s.duo(b,t,img))
            res["polar"]=s.report(geometry.decide(b,t,img))
            out.write(js([k,res])+b"\n")
            cnt+=1
        for f in (inputs,out):
            f.flush()
            os.fsync(f.fileno())
    if previous:
        need(next(old,None) is None,"trailing records")
        old.close()
        raw_inputs.close()
        need((previous/"inputs.jsonl").read_bytes()==(dest/"inputs.jsonl").read_bytes(),"intake")
    save(dest/"RAW","".join(sha((dest/f).read_bytes())+"  "+f+"\n"
                          for f in ("inputs.jsonl","raw.jsonl")).encode())
    pin(dest/"RAW")
    print(which,cnt,sha((dest/"RAW").read_bytes()))
if __name__=="__main__":
    os.umask(0o077)
    go(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]).resolve(),
        Path(sys.argv[4]).resolve() if len(sys.argv)>4 else None)
