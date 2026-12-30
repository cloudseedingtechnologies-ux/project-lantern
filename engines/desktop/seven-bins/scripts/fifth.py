"""Frozen fifth evaluation. One prediction per arm before separate truth construction."""
import os,sys,runpy
from pathlib import Path
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/"post")]
import trial as b,final_trial,series,centered
from intake import need,sha,save
def run(src,dst):
    for rel in ("LOCK","DRAW","LOCK2","DRAW2","LOCK3","DRAW3","POLICY4","LOCK4","DRAW4",
                "POLICY5","LOCK5","DRAW5","challenge5/SHA256SUMS"):
        b.pin(R/rel)
    old,rom,patch,*_=b.bind(src)
    seed=bytes.fromhex((R/"SEED5").read_text())
    need(len(seed)==32,"seed")
    cases=runpy.run_path(str(R/"challenge5/blind.py"))["cases"]
    wide=(H/"wide.bin").read_bytes()
    combined=(H/"series.bin").read_bytes()
    need(wide==series.wide.provision() and combined==series.provision()==centered.provision(),"image")
    dst.mkdir(mode=0o700)
    names=("inputs.jsonl","raw.jsonl","proofs.jsonl")
    n=0
    with (dst/names[0]).open("xb") as out,(dst/names[1]).open("xb") as raw,(dst/names[2]).open("xb") as pr:
        for family,i,t,rows in cases(seed):
            bank=b.stream.build(rows)
            k=b.key(t,rows)
            o=b.oriented(t,bank)
            out.write(b.js([k,family,i,t,rows,o])+b"\n")
            a=b.encode(old.decide(bank,t,rom)+(160,"original",0))
            p=a
            if 0<abs(t)<=16:
                w,v,near,l,u=patch.smallbank(bank,t)
                tag="ZERO" if l==u==0 else "POS" if l>0 else "NEG" if u<0 else "OPEN"
                p=b.encode((w,v,tag,near,l,u,None,160,"tiny",0))
            arms=dict(astra=a,patch=p,wide=final_trial.report(series.wide.decide(bank,t,wide)))
            side={}
            for name,mod in (("series",series),("centered",centered)):
                result=mod.decide(bank,t,combined)
                arms[name]=final_trial.report(result[:10])
                side[name]=result[-1]
            raw.write(b.js([k,arms])+b"\n")
            pr.write(b.js([k,o,side])+b"\n")
            n+=1
        for f in out,raw,pr:
            f.flush()
            os.fsync(f.fileno())
    save(dst/"RAW","".join(sha((dst/f).read_bytes())+"  "+f+"\n" for f in names).encode())
    b.pin(dst/"RAW")
    print("E",n,sha((dst/"RAW").read_bytes()))
if __name__=="__main__":
    os.umask(0o077)
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
