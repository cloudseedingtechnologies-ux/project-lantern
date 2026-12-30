"""Postscript study. The small series had no exposure to D before freeze.
One pass per arm, no grading here. Emits the additional certificate separately.
"""
import os,sys,runpy
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=HERE.parent
sys.path.insert(0,str(HERE))
import trial as base,final_trial as prev,series
from intake import save,need,sha

def candidate(src,dst):
    for file in ("LOCK","LOCK2","LOCK3","LOCK4","DRAW","DRAW2","DRAW3","DRAW4",
                 "challenge/SHA256SUMS","challenge2/SHA256SUMS","challenge3/SHA256SUMS","challenge4/SHA256SUMS"):
        base.pin(R/file)
    state=base.bind(src)
    seed=bytes.fromhex((R/"SEED4").read_text())
    need(len(seed)==32,"seed")
    generator=runpy.run_path(str(R/"challenge4/blind.py"))
    rom=(HERE/"wide.bin").read_bytes()
    previous=(HERE/"limbs.bin").read_bytes()
    combined=(HERE/"series.bin").read_bytes()
    need(rom==prev.wide.provision() and previous==prev.s.limbs.provision() and combined==series.provision(),"images")
    dst.mkdir(mode=0o700)
    n=0
    names=("inputs.jsonl","raw.jsonl","proofs.jsonl")
    with (dst/names[0]).open("xb") as inp,(dst/names[1]).open("xb") as out,(dst/names[2]).open("xb") as pr:
        for family,i,t,rows in generator["cases"](seed):
            b=base.stream.build(rows)
            k=base.key(t,rows)
            inp.write(base.js([k,family,i,t,rows,base.oriented(t,b)])+b"\n")
            x=series.decide(b,t,combined)
            report=prev.report(x[:10])
            pr.write(base.js([k,x[10]])+b"\n")
            res=base.run_one(b,t,state)
            res.update(prev.s.duo(b,t,previous))
            res["polar"]=prev.s.report(prev.geometry.decide(b,t,previous))
            res["wide"]=prev.report(prev.wide.decide(b,t,rom))
            res["series"]=report
            out.write(base.js([k,res])+b"\n")
            n+=1
        for f in (inp,out,pr):
            f.flush()
            os.fsync(f.fileno())
    save(dst/"RAW","".join(sha((dst/f).read_bytes())+"  "+f+"\n" for f in names).encode())
    base.pin(dst/"RAW")
    print("signed-series",n,sha((dst/"RAW").read_bytes()))
if __name__=="__main__":
    os.umask(0o077)
    candidate(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
