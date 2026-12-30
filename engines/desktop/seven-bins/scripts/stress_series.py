"""Independent small-only validation of all 20 post-study controls, including proof edits."""
import sys,gzip,hashlib,os,json
from pathlib import Path
from collections import Counter
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/'engineering')]
from truth import js,ref,sha,need,pin
import series_test as st,lean_cpu as lean
def main():
    pin(R/"POLICY4")
    pin(R/"stress/SHA256SUMS")
    rom=(H/"series.bin").read_bytes()
    need(rom==st.series.provision(),"ROM")
    h=hashlib.sha256()
    old=Counter()
    after=Counter()
    changed=Counter()
    mutation=Counter()
    words=0
    cases=[]
    for name,cert in (("requests","certificates"),("pairs","pair_certificates")):
        data=R/("stress/"+name+".jsonl.gz")
        stamps=json.loads((R/("stress/"+cert+".json")).read_bytes())
        for obj,claim in zip(map(json.loads,gzip.open(data)),stamps,strict=True):
            t,rows=obj["T"],obj["rows"]
            b=ref.make_bank(rows)
            key=st.trial.key(t,rows)
            need(obj["key"]==claim["key"]==key and lean.build(rows)==b,"physical")
            g=ref.solve(b,t)
            v=st.series.decide(b,t,rom)
            need(lean.decide(b,t,rom)==v,"same result")
            code=st.final_trial.report(v[:10])
            z=code[1]
            prev=obj["policy"]["status"]
            proof=v[-1]
            need(proof is not None and z==claim["exact"]==("YES" if g["feasible"] else "NO") and
                list(v[0])==g["words"] and v[3] and not g["equality"],"stress")
            s,bits=st.small_check(proof,code,t,b)
            need(s==("POS" if g["feasible"] else "NEG"),"sign")
            if not mutation:
                for i,tag in enumerate(("numerator","denom_bits","clipped_sum","tail","verdict")):
                    trial=list(proof)
                    trial[i]+=1
                    try:st.small_check(tuple(trial),code,t,b)
                    except ValueError:mutation[tag]+=1
                    else:raise ValueError("accepted altered "+tag)
            old[prev]+=1
            after[z]+=1
            changed[prev+":"+z]+=1
            words+=64
            h.update(js([key,code,proof])+b"\n")
            cases.append(dict(key=key,T=t,old=prev,new=z,bits=bits,interval=code[2],rule=code[8]))
    need(h.hexdigest()==sha((R/"evidence/series/stress.jsonl").read_bytes()),"complete signed record")
    print(json.dumps(dict(wide=old,series=after,transitions=changed,word_matches=words,edits_caught=mutation,
        signed_records=h.hexdigest(),cases=cases),indent=2,sort_keys=True))
if __name__=="__main__":main()
