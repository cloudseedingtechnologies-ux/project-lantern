"""Open regression on the 10,034 already-public-to-crew v2.8 requests. 
Uses frozen generator only for input reconstruction, direct oracle for grading.
"""
import os,hashlib,sys,json,csv,lzma
from pathlib import Path
from collections import Counter,defaultdict
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import trial as base,trial2,judge3,judge,geometry,limbs
from intake import sha,dump,need,save
from truth import ref

def run(src,dst):
    dst.mkdir(mode=0o700)
    base.pin(here.parent/"LOCK2")
    base.pin(here.parent/"LOCK")
    rom=(here/"limbs.bin").read_bytes()
    need(rom==limbs.provision(),"ROM")
    base.bind(src)
    import confirm
    need(Path(confirm.__file__)==src/"frozen/confirm.py","origin")
    counts=defaultdict(Counter)
    cases=Counter()
    trans=Counter()
    oriented=Counter()
    rules=Counter()
    overall=Counter()
    errors=[]
    with lzma.open(src/"frozen/evidence/prefix.csv.xz","rt") as data,\
         lzma.open(src/"evidence/prior.csv.xz","rt") as old,\
         (dst/"legacy.csv").open("x",newline="") as out:
        p=csv.writer(out,lineterminator="\n")
        p.writerow("row key bank study family tick truth equal zero ties bits nearest_sha256 v28_pass v29 polar rule near different_words interval_bits record_sha256".split())
        for i,((study,fam,label,t,rows),a,b) in enumerate(zip(confirm.cases(),csv.DictReader(data),csv.DictReader(old),strict=True)):
            bank=base.stream.build(rows)
            k=base.key(t,rows)
            o=base.oriented(t,bank)
            need(k==a["key"]==b["key"] and study==a["study"]==b["study"] and
                a["pass"]==b["old_pass"] and a["truth"]==b["feasible"],"regression join")
            need(ref.make_bank(rows)==bank,"source bank")
            rr=trial2.report(geometry.decide(bank,t,rom))
            g=ref.solve(bank,t)
            digest=sha(bytes.fromhex(base.words(g["words"])))
            check=judge.assess((k,fam,i,t,bank,o),[k,o,g],[k,{"polar":rr}],("polar",),judge3.verify)["polar"]
            judge.totals(overall,k,check,g)
            if digest!=a["words_hash"] or int(a["truth"])!=g["feasible"] or check["contained"] is not True or any(
                    check[tag] for tag in ("wrong_yes","wrong_no","wrong_guard","wrong_sign")):
                errors.append([i,k,digest,check])
            verdict=rr[1]
            cases[k]+=1
            oriented[o]+=1
            counts[study][verdict]+=1
            trans[b["decision"]+"_"+verdict]+=1
            rules[rr[8]]+=1
            p.writerow((i,k,o,study,fam,t,int(g["feasible"]),int(g["equality"]),int(g["zero"]),
                       len(g["proof"]["ties"]),g["bits"],digest,a["pass"],b["decision"],verdict,
                       rr[8],rr[3],check["diff"],check["enclosure_bits"],sha(base.js(rr))))
    r=dict(total=sum(cases.values()),unique=len(cases),oriented=len(oriented),totals=overall,groups=counts,
           v29_to_polar=trans,rules=rules,errors=errors,ledger_sha256=sha((dst/"legacy.csv").read_bytes()))
    dump(dst/"legacy.json",r)
    print(r["total"],r["unique"],len(errors),r["ledger_sha256"])
    need(r["total"]==10034 and not errors,"legacy issue")
if __name__=="__main__":
    os.umask(0o077)
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
