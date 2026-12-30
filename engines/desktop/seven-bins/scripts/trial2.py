"""Compare the frozen second candidate against the same first-trial readers.
All concatenation of wide numbers is offline report formatting.
"""
import sys,os,importlib.util,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
import trial as base
import limbs
from intake import save,sha,need

def flat(q):
    return (q[0]<<1680)+q[1]
def report(a):
    return base.encode(a[:4]+(flat(a[4]),flat(a[5]))+a[6:])
def duo(b,t,img):
    return {"limbs":report(limbs.test(b,t,img)),
            "no_geo":report(limbs.test(b,t,img,False))}
def generator(seed):
    spec=importlib.util.spec_from_file_location("locked_second",ROOT/"challenge2/blind.py")
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    yield from mod.cases(seed)
def go(source,which,dest):
    base.pin(ROOT/"LOCK")
    if which=="second":
        base.pin(ROOT/"LOCK2")
        base.pin(ROOT/"DRAW2")
        base.pin(ROOT/"challenge2/SHA256SUMS")
        seed=bytes.fromhex((ROOT/"SEED2").read_text())
        need(len(seed)==32,"seed")
    state=base.bind(source)
    img=(HERE/"limbs.bin").read_bytes()
    need(img==limbs.provision(),"provisioning")
    stream=generator(seed) if which=="second" else base.panel(which,source,state)
    dest.mkdir(mode=0o700)
    count=0
    with (dest/"inputs.jsonl").open("xb") as inp,(dest/"raw.jsonl").open("xb") as out:
        for fam,i,t,rows in stream:
            bank=base.stream.build(rows)
            k=base.key(t,rows)
            inp.write(base.js([k,fam,i,t,rows,base.oriented(t,bank)])+b"\n")
            a=base.run_one(bank,t,state)
            a.update(duo(bank,t,img))
            out.write(base.js([k,a])+b"\n")
            count+=1
        for f in (inp,out):
            f.flush()
            os.fsync(f.fileno())
    save(dest/"RAW","".join(sha((dest/f).read_bytes())+"  "+f+"\n"
                          for f in ("inputs.jsonl","raw.jsonl")).encode())
    base.pin(dest/"RAW")
    print(which,count,sha((dest/"RAW").read_bytes()))

if __name__=="__main__":
    os.umask(0o077)
    go(Path(sys.argv[1]).resolve(),sys.argv[2],Path(sys.argv[3]).resolve())
